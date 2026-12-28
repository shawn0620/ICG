"""moderngl renderer. Each output frame accumulates several jittered sub-frames, which gives
anti-aliasing, true motion blur and a little depth of field from a single mechanism."""
import os
os.environ.setdefault('SHIM_MCCOMPAT', '0x800000001')      # prefer the discrete GPU for this process only
from pathlib import Path
from math import tan, radians, cos, sin, pi
import numpy as np
import moderngl as gl
import city, terrain, wfc

HERE = Path(__file__).resolve().parent
SH = HERE / 'shaders'
MOON = np.array([-.055, .235, -1.]); MOON /= np.linalg.norm(MOON)
HAZE = (.020, .030, .050)


def look(eye, at, roll=0., up=(0, 1, 0)):
    f = at - eye; f = f / np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    r, u = r * cos(roll) + u * sin(roll), u * cos(roll) - r * sin(roll)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = r, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m, r, u


def perspective(fov, aspect, n=.05, f=16000.):
    k = 1 / tan(radians(fov) / 2)
    return np.array([[k / aspect, 0, 0, 0], [0, k, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


def ortho(w, h, n, f):
    return np.diag([1 / w, 1 / h, -2 / (f - n), 1.]) + np.array([[0] * 4, [0] * 4, [0, 0, 0, -(f + n) / (f - n)], [0] * 4])


REST = dict(slip=np.zeros((6, 4)), cutPlane=np.zeros((6, 4)) + [-99, 0, 0, 0], realm=(0, 0, 0, 0), cutT=1e6, pool=(0, 0, 0, 0),
            lane=(0, 0, 1, 0), lane2=(0, 1, 0, 0), carve=0., laneY=3., hole=np.zeros((6, 4)), holeT=np.zeros(6), scar=(0, 0, 0, 0), scarGlow=0., cityOn=1e6, wave=(130, 170, .6, 0), wall_=0.,
            mplane=(0, 1, 0, 0), fogK=1., veil=(0, 0, 0, 0), level=0., clearView=(0, 0, 0), bigMoon=0., discDir=tuple(MOON), skyCrack=0., bolt=0., crackAt=(0, .4, -.92), skyTint=(0, 0, 0), sc=1.,
            domA=(0, 0, 0, 1.), domW=(0, 0, 0, 0.), domB=(0, 0, 0, 0.), domK=(0, 0, 0, 0.), envMix=(0, 0, 0, 0.), hush=0., rainK=0., rainT=0.)      # nothing summoned, nothing destroyed


class Renderer:
    def __init__(self, width=1920):
        self.g = g = gl.create_standalone_context(require=330)
        self.name = g.info['GL_RENDERER']
        self.size = W, H = width, width * 9 // 16
        common = (SH / 'common.glsl').read_text(encoding='utf8')
        fighters = (SH / 'slime.glsl').read_text(encoding='utf8')
        titan = (SH / 'titan.glsl').read_text(encoding='utf8')

        def prog(v, f, geo=None, sdf=False):
            src = lambda n, extra='': common + extra + (SH / n).read_text(encoding='utf8')
            return g.program(vertex_shader=src(v), fragment_shader=src(f, sdf if isinstance(sdf, str) else fighters if sdf else ''),
                             **({'geometry_shader': src(geo)} if geo else {}))
        self.p = dict(
            scene=prog('scene.vert', 'scene.frag', sdf=True), slime=prog('slime.vert', 'slime.frag', sdf=True),
            shatter=prog('shatter.vert', 'shatter.frag', 'shatter.geom'), fold=prog('fold.vert', 'fold.frag', 'fold.geom'),
            dust=prog('dust.vert', 'dust.frag', 'dust.geom'), terrain=prog('terrain.vert', 'terrain.frag'),
            titan=prog('slime.vert', 'titan.frag', sdf=titan), dome=prog('dome.vert', 'dome.frag', 'dome.geom'),
            void=prog('quad.vert', 'void.frag'), orb=prog('orb.vert', 'orb.frag'), cloud=prog('cloud.vert', 'cloud.frag'), drop=prog('orb.vert', 'drop.frag'), cosmos=prog('quad.vert', 'cosmos.frag'), boom=prog('quad.vert', 'boom.frag'),
            sky=prog('quad.vert', 'sky.frag'), skyview=prog('quad.vert', 'skyview.frag'), pre=prog('quad.vert', 'prefilter.frag'),
            resolve=prog('quad.vert', 'resolve.frag'), down=prog('quad.vert', 'down.frag'), post=prog('quad.vert', 'post.frag'))
        self.quads = {k: g.vertex_array(self.p[k], []) for k in ('cosmos', 'boom', 'sky', 'skyview', 'void', 'orb', 'cloud', 'drop', 'pre', 'resolve', 'down', 'post')}
        self.unit = {k: i for i, k in enumerate(('envAtlas', 'shadowMap', 'mirrorTex', 'facadeMap', 'skyMap', 'heights',
                                                 'img', 'warp', 'dep', 'b0', 'b1', 'b2', 'b3', 'b4', 'viewA', 'viewB', 'envB', 'cosmosMap', 'infernoMap'))}
        for p in self.p.values():
            for k, i in self.unit.items():
                self.put(p, k, i)
        # targets
        tex = lambda s, c=4, t='f2': g.texture(s, c, dtype=t)
        self.color, self.depth = tex(self.size), g.depth_texture(self.size)
        self.depth.compare_func = ''
        self.main = g.framebuffer([self.color], self.depth)
        self.glassfb = g.framebuffer([self.color], self.depth)
        self.plainfb = g.framebuffer([self.color])            # colour alone, for media that read the depth buffer
        self.warp = tex(self.size)
        self.warpfb = g.framebuffer([self.warp], self.depth)
        self.mirror = tex((W // 2, H // 2)); self.mirror.repeat_x = self.mirror.repeat_y = False
        self.mirrorfb = g.framebuffer([self.mirror], g.depth_renderbuffer((W // 2, H // 2)))
        self.views = []
        for _ in range(2):                                  # what the raindrop sees on either side
            t = tex((640, 640)); t.repeat_x = t.repeat_y = False
            self.views.append((t, g.framebuffer([t], g.depth_renderbuffer((640, 640)))))
        self.sum = g.texture(self.size, 4, dtype='f4'); self.sum.repeat_x = self.sum.repeat_y = False
        self.sumfb = g.framebuffer([self.sum])
        self.shadow = g.depth_texture((3072, 3072)); self.shadow.compare_func = ''
        self.shadowfb = g.framebuffer(depth_attachment=self.shadow)
        self.bloom = []
        for i in range(5):
            t = tex((max(W >> (i + 1), 4), max(H >> (i + 1), 4))); t.repeat_x = t.repeat_y = False
            self.bloom.append((t, g.framebuffer([t])))
        for t in (self.color, self.warp):
            t.repeat_x = t.repeat_y = False
        self.out = g.framebuffer([g.texture(self.size, 3)])
        # geometry
        self.mesh = {k: g.buffer(f()) for k, f in city.MESH.items()}
        self.inst = {}
        self.static = city.build().arrays()
        self.slimebox = g.vertex_array(self.p['slime'], [(g.buffer(city.cube()[:, :3].copy()), '3f', 'point')])
        self.titanbox = g.vertex_array(self.p['titan'], [(g.buffer(city.cube()[:, :3].copy()), '3f', 'point')])
        self.shell = g.vertex_array(self.p['dome'], [(g.buffer(city.globe()), '3f', 'dir')])
        self.every(**REST)
        n = 64
        a = np.arange(-n, n + 1)
        grid = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2).astype('f4')
        w = 2 * n + 1
        i = (np.arange(w - 1)[:, None] * w + np.arange(w - 1)).ravel()
        full = np.stack([i, i + 1, i + w + 1, i, i + w + 1, i + w], 1)
        mid = grid[i] + .5
        hole = (np.abs(mid) < n / 2 - 1).all(1)             # finer level sits inside
        vb = g.buffer(grid)
        self.clip = [g.vertex_array(self.p['terrain'], [(vb, '2f', 'cell')], g.buffer(q.astype('i4'))) for q in (full, full[~hole])]
        self.gridN = n
        t = terrain.build()
        self.heights = g.texture((terrain.N, terrain.N), 4, t.tobytes(), dtype='f4')
        fm = np.uint8(wfc.facade())
        self.facade = g.texture(fm.shape[::-1], 1, fm.tobytes()); self.facade.filter = gl.NEAREST, gl.NEAREST
        self.stream = {}
        self.debris = self.panes = None
        self.bake()

    # --- helpers
    @staticmethod
    def put(p, k, v):
        if k in p:
            if isinstance(v, np.ndarray):
                p[k].write(v.astype('f4').tobytes())
            else:
                p[k].value = v

    def every(self, **kw):
        for p in self.p.values():
            for k, v in kw.items():
                self.put(p, k, v)

    def matrix(self, m, name='vp'):
        self.every(**{name: m.T.copy()})

    def instances(self, arrays, tag):
        for mesh, rows in arrays.items():
            key = tag, mesh
            if key not in self.inst or self.inst[key][0].size < rows.nbytes:
                b = self.g.buffer(reserve=max(rows.nbytes, 64 * 64 * 4), dynamic=True)
                self.inst[key] = b, self.g.vertex_array(self.p['scene'], [(self.mesh[mesh], '3f 3f', 'point', 'normal'),
                    (b, '3f 3f 3f 3f 4f /i', 'ax', 'ay', 'az', 'origin', 'tint')])
            b, vao = self.inst[key]
            b.write(rows)
            vao.render(instances=len(rows))

    def points(self, prog, rows, fmt, names):
        if len(rows) == 0:
            return
        rows = np.asarray(rows, 'f4')
        if prog not in self.stream or self.stream[prog][0].size < rows.nbytes:
            b = self.g.buffer(reserve=max(rows.nbytes * 2, 1 << 18), dynamic=True)
            self.stream[prog] = b, self.g.vertex_array(self.p[prog], [(b, fmt, *names)])
        b, vao = self.stream[prog]
        b.write(rows)
        vao.render(gl.POINTS, vertices=len(rows))

    def set_debris(self, rows):
        self.debris = self.g.vertex_array(self.p['shatter'], [(self.g.buffer(rows), '3f 4f 3f 4f', 'pos', 'info', 'vel', 'paint')])

    # --- one-time bakes: sky, then the image based lighting atlas
    def bake(self):
        g = self.g
        self.sky = g.texture((2048, 1024), 4, dtype='f2'); self.sky.repeat_y = False
        g.framebuffer([self.sky]).use()
        g.disable(gl.DEPTH_TEST)
        self.every(moon=tuple(MOON), hazeCol=HAZE, span=terrain.SPAN)
        self.quads['sky'].render(vertices=3)
        self.atlas = g.texture((512, 256 * 6), 4, dtype='f2'); self.atlas.repeat_y = False
        g.framebuffer([self.atlas]).clear(.02, .025, .035, 1)
        size, faces = 256, []
        dirs = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, -1)),
                ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]
        self.lamps([])
        for name, mode, wide in (('cosmosMap', 0, 4096), ('infernoMap', 1, 2048)):       # the two inner skies, once, in high precision
            t = g.texture((wide, wide // 2), 3, dtype='f2'); t.repeat_y = False; setattr(self, name, t); g.framebuffer([t]).use()
            self.put(self.p['cosmos'], 'mode', mode); self.put(self.p['cosmos'], 'cubeFace', 0); self.quads['cosmos'].render(vertices=3); t.use(self.unit[name])
        self.every(S=0., clock_=.3, quake=(0, 0, 0, 1e6), fuse=(0, 0, 0, 1e6), resolution=(size, size),
                   U=np.zeros((44, 4)) + [0, -90, 0, 1], crater=np.zeros((8, 4)), craterB=np.zeros((8, 4)))
        eye = np.array([1., 2.2, 0.])
        proj = perspective(90, 1.)
        for d, up in dirs:
            f, u = np.array(d, 'f8'), np.array(up, 'f8')
            r = np.cross(f, u)
            m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = r, u, -f; m[:3, 3] = -m[:3, :3] @ eye
            t = g.texture((size, size), 4, dtype='f2'); fb = g.framebuffer([t], g.depth_renderbuffer((size, size)))
            fb.use(); fb.clear(0, 0, 0, 1)
            self.world(proj @ m, eye, 3, None)
            t.build_mipmaps(); t.repeat_x = t.repeat_y = False
            faces.append(t)
        # texel orientation of each face is handled by sampling with the same basis
        self.faces = faces
        self.prefilter(self.atlas, faces); self.atlas.use(self.unit['envAtlas'])
        for t, (d, up) in zip(faces, dirs):                    # and again from inside the blue realm
            f, u = np.array(d, 'f8'), np.array(up, 'f8'); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = np.cross(f, u), u, -f
            g.framebuffer([t]).use(); g.disable(gl.DEPTH_TEST); self.every(eye=(0., 0., 0.)); self.matrix(np.linalg.inv(proj @ m), 'ivp'); self.put(self.p['cosmos'], 'mode', 0); self.put(self.p['cosmos'], 'cubeFace', 1)
            self.quads['cosmos'].render(vertices=3); t.build_mipmaps()
        self.envB = g.texture((512, 256 * 6), 4, dtype='f2'); self.envB.repeat_y = False; self.prefilter(self.envB, faces); self.envB.use(self.unit['envB'])

    def prefilter(self, target, faces):
        atlas = self.g.framebuffer([target]); atlas.use(); self.g.disable(gl.DEPTH_TEST)
        for i, t in enumerate(faces):
            t.use(26 + i); self.put(self.p['pre'], f'face{i}', 26 + i)
        for row in range(6):
            atlas.viewport = 0, row * 256, 512, 256
            self.put(self.p['pre'], 'roughness', max(row * .25, .02)); self.put(self.p['pre'], 'diffuse', int(row == 5))
            self.quads['pre'].render(vertices=3)

    def lamps(self, dynamic, dim=1.):
        base = [((-5.9, 6.9, -17), 22, (1., .80, .55), 26), ((-5.9, 6.9, 27), 22, (1., .80, .55), 18),
                ((-15., 9.5, -6.5), 26, (.16, .85, 1.1), 42), ((21, 11, -6.), 27, (1.1, .42, .12), 44),
                ((18, 4.3, -14.5), 15, (1., .86, .70), 46), ((23, 4.3, -22.), 15, (1., .86, .70), 40)]
        rows = (base + list(dynamic))[:12]
        a, b = np.zeros((12, 4)), np.zeros((12, 4))
        for i, (p, r, c, k) in enumerate(rows):
            a[i] = *p, r
            b[i, :3] = np.asarray(c) * k * (dim if i < len(base) else 1.)
        self.every(lamp=a, lampCol=b)

    def world(self, vp, eye, mode, st):
        """Opaque geometry for one view. mode matches pass_ in common.glsl."""
        g = self.g
        g.enable_only(gl.DEPTH_TEST)
        self.every(pass_=mode, eye=tuple(eye)); self.matrix(vp)
        for k in ('shadowMap', 'facadeMap', 'skyMap', 'heights', 'envAtlas', 'mirrorTex'):
            t = dict(shadowMap=self.shadow, facadeMap=self.facade, skyMap=self.sky, heights=self.heights, envAtlas=self.atlas, mirrorTex=self.mirror)[k]
            if (mode == 0 and k == 'shadowMap') or (mode == 1 and k == 'mirrorTex'):
                continue
            t.use(self.unit[k])
        self.put(self.p['scene'], 'carve', 1.); self.instances(self.static, 's'); self.put(self.p['scene'], 'carve', 0.)
        if st is not None:
            self.instances(st['props'], 'd%d' % mode)
            self.actors(st, mode)
            if st['titan'] is not None:
                p = self.p['titan']
                self.put(p, 'T', st['titan']); self.put(p, 'sc', st['titan_scale']); self.put(p, 'box', tuple(st['titan'][19] * st['titan_scale'])); self.put(p, 'ortho', float(mode == 0)); self.put(p, 'orthoDir', tuple(-MOON))
                self.titanbox.render()
            if st['dome']:
                c, r, brk, cr = st['dome']; p = self.p['dome']
                self.put(p, 'dome', (*c, r)); self.put(p, 'breakT', brk); self.put(p, 'cracked', cr)
                self.shell.render(gl.TRIANGLES)
            if self.debris and not st.get('clean'):
                self.put(self.p['shatter'], 'glassPass', 0)
                self.debris.render(gl.TRIANGLES)
        if mode == 0:
            return
        if mode != 1:
            for i in range(6):                              # geometry clipmap levels
                self.put(self.p['terrain'], 'unitSize', 8. * 2 ** i); self.put(self.p['terrain'], 'gridN', float(self.gridN))
                self.clip[1 if i else 0].render()
        g.depth_func = '<='
        self.matrix(np.linalg.inv(vp), 'ivp')
        self.quads['skyview'].render(vertices=3)
        g.depth_func = '<'

    def actors(self, st, mode):
        for who in (0, 1):
            U, p = st['U'][who], self.p['slime']
            self.put(p, 'who', who); self.put(p, 'box', (*U[0, :3], float(U[20, 0])))
            self.put(p, 'ortho', float(mode == 0)); self.put(p, 'orthoDir', tuple(-MOON))
            self.slimebox.render()

    def orbs(self, st, lens):
        p = self.p['orb']
        for pos, r, kind, power, spin, shell, *axes in st['orbs']:
            ax = axes[0] if axes else self.cam
            for k, v in dict(camR=tuple(ax[0]), camU=tuple(ax[1]), orb=(*pos, r), kind=kind, lens=lens, power=power, spin=spin, shellK=shell).items():
                self.put(p, k, v)
            self.quads['orb'].render(gl.TRIANGLE_STRIP, vertices=4)

    def clouds(self, st, eye, vp):
        g, c = self.g, st.get('cloud')
        if not c:
            return
        lo, hi = c['deck'][:2]; n = c.get('slices', 26); p = self.p['cloud']
        ys = lo + (hi - lo) * (np.arange(n) + self.dither) / n
        for k in ('deck', 'clearing', 'boltAt'): self.put(p, k, tuple(c[k]))
        self.put(p, 'cloudT', c['t'])
        g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        for y in ys[np.argsort(-np.abs(ys - eye[1]))]:
            self.put(p, 'layer', float(y)); self.quads['cloud'].render(gl.TRIANGLE_STRIP, vertices=4)

    def raindrop(self, st, vp, eye):
        g, d, p = self.g, st['drop'], self.p['drop']
        g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        for i, k in enumerate(('viewA', 'viewB')): self.views[i][0].use(self.unit[k])
        self.put(p, 'orb', (*d[0], d[1] / 1.25)); self.put(p, 'wob', d[2]); self.put(p, 'squash', float(d[4])); self.put(p, 'single', float(d[5]))
        fb = self.g.fbo; m = fb.depth_mask; fb.depth_mask = True; self.quads['drop'].render(gl.TRIANGLE_STRIP, vertices=4); fb.depth_mask = m      # it writes depth so the lens can focus on it

    def drop_views(self, st):
        for (t, fb), (e, a) in list(zip(self.views, st['drop'][3]))[:1 if st['drop'][5] else 2]:
            v, _, _ = look(np.asarray(e, 'f8'), np.asarray(a, 'f8'))
            fb.use(); fb.clear(0, 0, 0, 1)
            self.world(perspective(62 if st['drop'][5] else 40, 1.) @ v, np.asarray(e, 'f8'), 3, st)

    def subframe(self, st, jitter, lens, weight):
        g = self.g
        W, H = self.size
        eye0, at, fov, roll = st['cam'][:4]
        eye0, at = np.asarray(eye0, 'f8'), np.asarray(at, 'f8')
        up = st['cam'][5] if len(st['cam']) > 5 else (0, 1, 0)
        _, r, u = look(eye0, at, roll, up)
        ap, focus = st.get('dof', (.02, None))
        eye = eye0 + (r * lens[0] + u * lens[1]) * ap        # swing around the focal point
        f = (at - eye0) / np.linalg.norm(at - eye0)
        view, r, u = look(eye, eye0 + f * (focus or np.linalg.norm(at - eye0)), roll, up)
        self.cam = r, u
        proj = perspective(fov, W / H)
        shift = np.eye(4); shift[0, 3], shift[1, 3] = jitter[0] * 2 / W, jitter[1] * 2 / H
        vp = shift @ proj @ view
        self.every(S=st['S'], clock_=st['t'], quake=st['quake'], fuse=st['fuse'], U=st['U'].reshape(44, 4),
                   crater=st['crater'][:, :4], craterB=st['crater'][:, 4:], resolution=(W, H), camR=tuple(r), camU=tuple(u))
        self.every(**st['world'])
        self.lamps(st['lamps'], st.get('dim', 1.))
        void = st.get('void') is not None
        wide = float(np.clip(np.linalg.norm(at - eye) / 13, 1, 9))
        # shadow map around the action
        c = np.array([at[0] * .8 + eye[0] * .2, 0, at[2] * .8 + eye[2] * .2])
        lv, _, _ = look(c + MOON * 90 * wide, c)
        light = ortho(24 * wide, 16 * wide, 1, 170 * wide) @ lv
        self.matrix(light, 'lightVP')
        self.shadowfb.use(); self.shadowfb.clear(depth=1.)
        if void:                                             # A's realm: no street exists, only the two of them
            g.enable_only(gl.DEPTH_TEST); self.every(pass_=0, eye=tuple(eye)); self.actors(st, 0)
        else:
            self.world(light, eye, 0, st)
        # planar reflection
        m = np.array(st.get('mirror') or (0, 1, 0, 0), 'f8')      # the street, or a facade while a shot looks into its glass
        flip = np.eye(4); flip[:3, :3] -= 2 * np.outer(m[:3], m[:3]); flip[:3, 3] = 2 * m[3] * m[:3]
        eyem = flip[:3, :3] @ eye + flip[:3, 3]
        self.every(mplane=tuple(m), wall_=float(m[1] < .5))
        self.mirrorfb.use(); self.mirrorfb.clear(0, 0, 0, 1)
        self.put(self.p['scene'], 'resolution', (W // 2, H // 2))
        if not void:
            if eye[1] < 60 or m[1] < .5:
                ph = st.get('phantom')                              # figures staged for the glass alone
                if ph is not None: self.every(U=ph.reshape(44, 4))
                self.world(vp @ flip, eyem, 1, st if ph is None else dict(st, U=ph))
                if ph is not None: self.every(U=st['U'].reshape(44, 4))
                self.particles(st, vp @ flip, eyem, 1)
            self.mirror.build_mipmaps(0, 6)
        if st.get('drop') and not self.dropped:
            self.dropped = True; self.drop_views(st); self.matrix(light, 'lightVP')
        # main view
        self.main.use(); self.main.clear(0, 0, 0, 1)
        self.put(self.p['scene'], 'resolution', (W, H))
        if void:
            g.enable_only(gl.DEPTH_TEST); self.every(pass_=2, eye=tuple(eye)); self.matrix(vp)
            for k, t in (('shadowMap', self.shadow), ('envAtlas', self.atlas)):
                t.use(self.unit[k])
            self.actors(st, 2); self.instances(st['props'], 'void')
            g.depth_func = '<='; self.matrix(np.linalg.inv(vp), 'ivp'); self.put(self.p['void'], 'axis_', tuple(st['void']))
            self.quads['void'].render(vertices=3); g.depth_func = '<'
        else:
            self.world(vp, eye, 2, st)
        g.enable(gl.BLEND)
        self.main.depth_mask = False
        if self.debris and not void and not st.get('clean'):
            g.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
            self.put(self.p['shatter'], 'glassPass', 1)
            self.debris.render(gl.TRIANGLES)
        if not void:
            self.panes_draw(st)
        if not void:
            self.clouds(st, eye, vp)
        if st.get('boom'):                                     # volumetric explosion: needs the depth buffer as a texture
            self.plainfb.use(); g.disable(gl.DEPTH_TEST); g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA; self.depth.use(self.unit['dep']); p = self.p['boom']; self.matrix(np.linalg.inv(vp), 'ivp')
            for k, v in zip(('g', 'front_', 'boomC'), st['boom']): self.put(p, k, v)
            self.put(p, 'dith', float(self.dither)); self.quads['boom'].render(vertices=3); g.enable(gl.DEPTH_TEST); self.main.use()
        self.particles(st, vp, eye, 2)
        if st.get('drop'):
            self.raindrop(st, vp, eye)
        # distortion buffer (folded space, heat)
        self.warpfb.use(); self.warpfb.clear(0, 0, 0, 0, depth=None) if False else self.clear_warp()
        self.warpfb.depth_mask = False
        g.blend_func = gl.ONE, gl.ONE
        self.points('fold', st['folds'], '4f 4f 2f', ('pos', 'dir', 'life'))
        self.orbs(st, 1)
        self.main.depth_mask = self.warpfb.depth_mask = True
        # accumulate
        self.sumfb.use(); g.disable(gl.DEPTH_TEST)
        self.color.use(self.unit['img']); self.warp.use(self.unit['warp']); self.depth.use(self.unit['dep'])
        self.put(self.p['resolve'], 'weight', weight); self.put(self.p['resolve'], 'turn_', float(self.dither)); self.put(self.p['resolve'], 'aspect2', W / H); self.put(self.p['resolve'], 'tanF', tan(radians(fov) / 2)); self.put(self.p['resolve'], 'rack', tuple(st.get('rack', (0., 1.))))
        self.quads['resolve'].render(vertices=3)
        g.disable(gl.BLEND)
        return vp

    def clear_warp(self):
        if not hasattr(self, 'warponly'):
            self.warponly = self.g.framebuffer([self.warp])
        self.warponly.clear(0, 0, 0, 0); self.warpfb.use()

    def panes_draw(self, st):
        """Intact lobby glass: one thin sheet per bay, drawn as glass prisms that never launch."""
        if st['panes'] is None or not len(st['panes']):
            return
        self.g.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        key = len(st['panes']), float(st['panes'][0, 0])
        if self.panes is None or self.panes[0] != key:
            self.panes = key, self.g.vertex_array(self.p['shatter'], [(self.g.buffer(st['panes']), '3f 4f 3f 4f', 'pos', 'info', 'vel', 'paint')])
        self.put(self.p['shatter'], 'S', 1e-4)
        self.panes[1].render(gl.TRIANGLES)
        self.put(self.p['shatter'], 'S', st['S'])

    def particles(self, st, vp, eye, mode):
        g = self.g
        self.every(eye=tuple(eye), pass_=mode); self.matrix(vp)
        rows = st['dust']
        if not len(rows):
            g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.orbs(st, 0)
            return
        kind = rows[:, 11]
        solid, soft = rows[kind == 3], rows[kind != 3]
        fmt = '4f 4f 4f', ('pos', 'col', 'vel')
        g.disable(gl.BLEND)
        self.points('dust', solid, *fmt)
        g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        if len(soft):
            far = np.linalg.norm(soft[:, :3] - eye, axis=1)
            self.points('dust', soft[np.argsort(-far)], *fmt)
        self.orbs(st, 0)

    def frame(self, state, t, samples=8, shutter=.30, fps=60.):
        """state(t) -> scene description. Returns raw RGB rows (bottom first)."""
        g = self.g
        self.sumfb.clear(0, 0, 0, 0)
        self.dropped = False
        st = state(t)
        n = samples
        for i in range(n):
            h = lambda b, k: sum(((k // b ** j) % b) / b ** (j + 1) for j in range(8))
            tt = t + ((i + .5) / n - .5) * shutter / fps
            st = state(tt, t)
            a, r = i * 2.39996, ((i + .5) / n) ** .5
            self.dither = ((i * 7) % n + .5) / n
            vp = self.subframe(st, (h(2, i + 1) - .5, h(3, i + 1) - .5), (r * cos(a), r * sin(a)), 1. / n)
        st = state(t)
        g.disable(gl.DEPTH_TEST); g.disable(gl.BLEND)
        src = self.sum
        for i, (t_, fb) in enumerate(self.bloom):
            fb.use(); src.use(self.unit['img']); self.put(self.p['down'], 'first', int(i == 0))
            self.quads['down'].render(vertices=3); src = t_
            t_.use(self.unit['b%d' % i])
        eye = np.asarray(st['cam'][0], 'f8')
        q = vp @ np.r_[eye + MOON * 5000, 1.]
        rays = (q[0] / q[3] * .5 + .5, q[1] / q[3] * .5 + .5, 1.) if q[3] > 0 else (0, 0, 0.)
        b = st.get('blast')
        blast = (0, 0, 0, 0)
        if b:
            q = vp @ np.r_[b[0], 1.]
            if q[3] > 0:
                blast = (q[0] / q[3] * .5 + .5, q[1] / q[3] * .5 + .5, b[1], 0)
        elif st.get('ink'): blast = (.5, .5, 0, 0)
        P = self.p['post']
        for k, v in dict(rays=rays, rayGain=st.get('rays', 1.), ink=float(st.get('ink', 0)), flash=float(st.get('flash', 0)), black=float(st.get('black', 0)), wash=float(st.get('wash', 0)), washT=t % 100, seedf=(t * 60) % 97,
                         exposure=st.get('exposure', 1.), aspect=16 / 9, blast=blast).items():
            self.put(P, k, v)
        self.out.use(); self.sum.use(self.unit['img'])
        self.quads['post'].render(vertices=3)
        if g.error != 'GL_NO_ERROR':
            raise RuntimeError('OpenGL error')
        return self.out.read(components=3, alignment=1)
