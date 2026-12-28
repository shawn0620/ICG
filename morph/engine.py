"""Offline OpenGL 4.3 renderer.
geometry shaders (marching cubes, chunks, feathers, tubes, hearts) -> transform feedback -> BVH -> path tracing in a compute shader -> OIDN -> film finish"""
import os
os.environ.setdefault('SHIM_MCCOMPAT', '0x800000001')      # prefer the discrete GPU for this process only
import ctypes
from pathlib import Path
import numpy as np
import moderngl as gl

HERE = Path(__file__).resolve().parent
SH = HERE / 'shaders'
_dll = ctypes.CDLL(str(HERE / 'bvh.dll'))
_p = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def marching_table():
    """Derives the 256 cases instead of listing them: cut every face of the cube, join the cuts into loops, fan the loops."""
    K = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    E = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    edge = {frozenset(e): i for i, e in enumerate(E)}
    F = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4)]
    T = -np.ones((256, 16), 'i4')
    for k in range(256):
        link = {}
        def join(a, b): link.setdefault(a, []).append(b); link.setdefault(b, []).append(a)
        for f in F:
            ins = [k >> c & 1 for c in f]; e = [edge[frozenset((f[i], f[(i + 1) % 4]))] for i in range(4)]; cut = [i for i in range(4) if ins[i] != ins[(i + 1) % 4]]
            if len(cut) == 2: join(e[cut[0]], e[cut[1]])
            elif len(cut) == 4:
                for i in range(4):
                    if ins[i]: join(e[i - 1], e[i])                      # inside corners stay apart on an ambiguous face
        out = []; seen = set()
        for s in link:
            if s in seen: continue
            loop = [s]; seen.add(s)
            while True:
                n = [x for x in link[loop[-1]] if x not in seen]
                if not n: break
                loop.append(n[0]); seen.add(n[0])
            for i in range(1, len(loop) - 1): out += [loop[0], loop[i], loop[i + 1]]
        assert len(out) <= 15; T[k, :len(out)] = out
    return T


def noise_volume(n=128, seed=3):
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + np.fft.rfftfreq(n)[None, None] ** 2 * n * n); k[0, 0, 0] = 1
    def field(lo, slope, hi=40):
        w = np.fft.rfftn(r.normal(size=(n, n, n))) * k ** -slope * (k >= lo) * np.exp(-(k / hi) ** 2); x = np.fft.irfftn(w, s=(n, n, n), axes=(0, 1, 2)); return x / x.std()
    u = lambda x: np.clip(.5 + x * .18, 0, 1)
    a, b, c, d = field(2, 2.6), field(3, 2.2), field(2, 2.8), field(4, 2.4)
    ridged = 1 - np.clip(np.abs(b) * .62, 0, 1)
    # billow: the distance to scattered points, summed over three sizes, gives round tops
    from scipy.spatial import cKDTree
    g = (np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), -1).reshape(-1, 3) + .5) / n; bil = 0
    for m, w in ((7, .6), (15, .27), (30, .13)):
        cell = np.stack(np.meshgrid(*[np.arange(m)] * 3, indexing='ij'), -1).reshape(-1, 3); q = (cell + r.uniform(size=cell.shape)) / m
        dist, _ = cKDTree(q, boxsize=1.).query(g, workers=-1); bil = bil + w * (1 - np.clip(dist * m, 0, 1))
    bil = bil.reshape(n, n, n); bil = (bil - bil.min()) / (bil.max() - bil.min())
    return (np.stack([u(a), ridged, bil * .75 + .25 * u(c), u(d)], -1) * 65535).astype('u2')


class Renderer:
    def __init__(self, size=(1920, 1080), out=(1280, 720), cityless=False):
        self.g = g = gl.create_standalone_context(require=430); self.name = g.info['GL_RENDERER']; self.size, self.outsize = size, out
        read = lambda n: (SH / n).read_text(encoding='utf8')
        head = '#version 430\n' + read('common.glsl')
        V = ['p0', 'p1', 'nn', 'll']
        self.geo = {n: g.program(vertex_shader=head + read(n + '.vert'), geometry_shader=head + (read('deform.glsl') if n == 'march' else '') + read(n + '.geom'), varyings=V) for n in ('march', 'chunk', 'feather', 'tube', 'heart')}
        self.fieldp = g.compute_shader(head.replace('#version 430\n', '#version 430\n') + read('body.glsl') + read('field.comp'))
        self.trace = g.compute_shader(head + read('trace.glsl'))
        self.skyp = g.program(vertex_shader=head + read('quad.vert'), fragment_shader=head + read('sky.frag')); self.skyq = g.vertex_array(self.skyp, [])
        self.post = {n: g.program(vertex_shader=head + read('quad.vert'), fragment_shader=head + read(n + '.frag')) for n in ('down', 'finish')}; self.postq = {n: g.vertex_array(p, []) for n, p in self.post.items()}
        c = HERE / 'cache'; c.mkdir(exist_ok=True)
        if not (c / 'noise.npy').exists(): np.save(c / 'noise.npy', noise_volume())
        nz = np.load(c / 'noise.npy'); self.noise = g.texture3d((128,) * 3, 4, nz.tobytes(), dtype='nu2'); self.noise.filter = gl.LINEAR, gl.LINEAR
        t = np.load(HERE / 'textures' / 'pbr.npz'); self.pbr = []
        for k in 'ab': x = g.texture_array((1024, 1024, len(t[k])), 4, t[k].tobytes()); x.filter = gl.LINEAR, gl.LINEAR; self.pbr.append(x)
        self.sky = g.texture((2048, 1024), 4, dtype='f2'); self.sky.repeat_y = False; self.skyfb = g.framebuffer([self.sky]); self._sky = None
        self.sign = g.texture((4, 4), 4, b'\x80' * 64); self.table = g.buffer(marching_table().tobytes())
        self.acc = g.texture(size, 4, dtype='f4'); self.aa = g.texture(size, 4, dtype='f2'); self.an = g.texture(size, 4, dtype='f2')
        self.hdr = g.texture(size, 3, dtype='f4'); self.bloom = []
        w, h = size
        for i in range(6): w, h = max(w // 2, 4), max(h // 2, 4); x = g.texture((w, h), 4, dtype='f2'); x.repeat_x = x.repeat_y = False; self.bloom.append((x, g.framebuffer([x])))
        self.hdr.repeat_x = self.hdr.repeat_y = False
        self.outfb = g.framebuffer([g.texture(out, 3)]); self.fields = {}; self.tf = g.buffer(reserve=600000 * 3 * 48)
        self.node, self.tri, self.rich = [g.texture((4096, r), 4, dtype='f4') for r in (2560, 3200, 2300)]
        for t in (self.node, self.tri, self.rich): t.filter = gl.NEAREST, gl.NEAREST
        self.nN, self.nT = 1024, 12288; self.set_rich(2, []); self.set_rich(4, [])
        self.first = True; self.denoiser = None
        self.streams = {}

    @staticmethod
    def empty():
        n = np.zeros((1, 16), 'f4'); n[0, [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]] = 1e20; return n

    @staticmethod
    def put(p, **kw):
        for k, v in kw.items():
            if k in p:
                if isinstance(v, np.ndarray): p[k].write(v.astype('f4').tobytes())
                else: p[k].value = v

    @staticmethod
    def store(t, at, a):
        """write texels from index `at` on (always the start of a row)"""
        a = np.ascontiguousarray(a, 'f4').reshape(-1, 4); r = at // 4096; full = len(a) // 4096; assert r + full < t.size[1], 'geometry texture is full'
        if full: t.write(a[:full * 4096], viewport=(0, r, 4096, full))
        if len(a) % 4096: t.write(a[full * 4096:], viewport=(0, r + full, len(a) % 4096, 1))

    # ---- acceleration structures
    def set_city(self, P, M, S):
        n = len(P); nodes, tris = np.zeros((n, 16), 'f4'), np.zeros((n, 12), 'f4')
        k = _dll.build_static(n, _p(np.ascontiguousarray(P, 'f4')), _p(np.ascontiguousarray(M, 'f4')), _p(np.ascontiguousarray(S, 'f4')), _p(nodes), _p(tris)); self.store(self.node, 0, nodes[:k]); self.store(self.tri, 0, tris)
        up = lambda x, m: -(-x // m) * m; self.nN, self.nT = up(k, 1024), up(n, 12288); self.set_rich(2, []); self.set_rich(4, []); return n

    def set_rich(self, base, parts):
        """parts: [(vertices (3n, 12), materials (n,) or number)]"""
        parts = [(np.asarray(v, 'f4').reshape(-1, 12), m) for v, m in parts if len(v)]
        # room: the stage (2) owns the first part after the city, the actors (4) the rest; 12288 keeps every texture on a row start
        room = 368640; n0 = self.nN + (0 if base == 2 else room); t0 = self.nT + (0 if base == 2 else room)
        if not parts: self.store(self.node, n0 * 4, self.empty()); return 0
        V = np.concatenate([v for v, _ in parts]); M = np.concatenate([np.broadcast_to(np.asarray(m, 'f4'), (len(v) // 3,)) for v, m in parts]).astype('f4'); n = len(M); assert base == 4 or n <= room, n
        nodes, tris = np.zeros((n, 16), 'f4'), np.empty((n, 48), 'f4'); k = _dll.build_rich(n, _p(V), _p(M), _p(nodes), _p(tris)); nodes = nodes[:k]; I = nodes.view('i4')
        for c, m in ((3, 11), (7, 15)): I[:, c] += np.where(I[:, m] > 0, t0, n0)
        self.store(self.node, n0 * 4, nodes); self.store(self.tri, t0 * 3, tris[:, :12]); self.store(self.rich, (t0 - self.nT) * 9, tris[:, 12:]); return n

    # ---- geometry shader stages
    def body(self, b, cell=.0145):
        """b: a Body from actors.py. Returns skin triangles made by march.geom."""
        lo, hi = np.array(b.lo), np.array(b.hi); dim = np.clip(np.ceil((hi - lo) / cell).astype(int) + 1, 8, 230); dim = (dim + 3) // 4 * 4; key = tuple(int(x) for x in dim)
        if key not in self.fields:
            if len(self.fields) > 24: self.fields.pop(next(iter(self.fields))).release()
            t = self.g.texture3d(key, 2, dtype='f4'); t.filter = gl.LINEAR, gl.LINEAR; t.repeat_x = t.repeat_y = t.repeat_z = False; self.fields[key] = t
        t = self.fields[key]; self.noise.use(0); u = b.uniforms(); f = self.fieldp; self.put(f, noiseTex=0, lo=tuple(lo), hi=tuple(hi), dim=key, **u); t.bind_to_image(3, read=False, write=True)
        f.run(*(-(-d // 4) for d in key)); self.g.memory_barrier()
        m = self.geo['march']; t.use(1); self.table.bind_to_storage_buffer(7); self.put(m, fieldTex=1, noiseTex=0, lo=tuple(lo), hi=tuple(hi), dim=key, **u)
        if 'vm' not in self.streams: self.streams['vm'] = self.g.vertex_array(m, [])
        return self.feedback(self.streams['vm'], int(np.prod(dim - 1)))

    def feedback(self, vao, n, mode=gl.POINTS):
        q = self.g.query(primitives=True)
        with q: vao.transform(self.tf, mode, vertices=n)
        k = q.primitives; assert k <= 600000, 'geometry buffer is full'
        if k == 0: return np.zeros((0, 12), 'f4')
        return np.frombuffer(self.tf.read(k * 3 * 48), 'f4').reshape(-1, 12)

    LAY = dict(chunk=('4f 4f 4f 4f 4f', ('a0', 'a1', 'r0', 'r1', 'inf')), feather=('4f 4f 3f 3f 3f 3f 4f', ('a0', 'a1', 'd0', 'd1', 's0', 's1', 'inf')), tube=('4f 4f 3f', ('a0', 'a1', 'col')), heart=('4f 4f 4f 4f 2f', ('a0', 'a1', 'r0', 'r1', 'inf')))

    def grow(self, kind, rows):
        """Send points (or segment pairs, for tubes) through one of the geometry shaders."""
        rows = np.ascontiguousarray(rows, 'f4')
        if len(rows) == 0: return np.zeros((0, 12), 'f4')
        fmt, names = self.LAY[kind]; p = self.geo[kind]; keep = [i for i, n in enumerate(names) if n in p]; assert len(keep) == len(names), (kind, [n for n in names if n not in p])
        b = self.g.buffer(rows.tobytes()); v = self.g.vertex_array(p, [(b, fmt, *names)]); out = self.feedback(v, len(rows), gl.LINES if kind == 'tube' else gl.POINTS); v.release(); b.release(); return out

    # ---- picture
    def paint_sky(self, m):
        key = tuple(np.round(np.concatenate([np.ravel(v) for v in m.values()]), 3))
        if key != self._sky: self._sky = key; self.noise.use(0); self.put(self.skyp, noiseTex=0, **m); self.skyfb.use(); self.g.disable(gl.DEPTH_TEST); self.skyq.render(vertices=3)

    def render(self, u, sky, spp, denoise=True):
        """u: uniforms for trace.glsl. Returns linear HDR."""
        self.paint_sky(sky); p = self.trace; W, H = self.size
        for i, t in enumerate((self.noise, *self.pbr, self.sky, self.sign)): t.use(i)
        for i, t in enumerate((self.node, self.tri, self.rich)): t.use(8 + i)
        self.put(p, nodeT=8, triT=9, richT=10, rootS=self.nN, rootA=self.nN + 368640, firstS=self.nT, firstA=self.nT + 368640)
        self.put(p, noiseTex=0, pbrA=1, pbrB=2, skyTex=3, signTex=4, res=(W, H), sampleN=spp, **u)
        self.acc.bind_to_image(0); self.aa.bind_to_image(1); self.an.bind_to_image(2)
        for s in range(spp):
            self.put(p, sampleId=s); p.run(-(-W // 8), -(-H // 8)); self.g.memory_barrier(); 
            if s % 2: self.g.finish()
        A = np.frombuffer(self.acc.read(), 'f4').reshape(H, W, 4)
        c = A[..., :3] / spp; self.mask = A[..., 3] / spp
        if denoise: c = self.oidn(c, *(np.frombuffer(t.read(), 'f2').reshape(H, W, 4)[..., :3].astype('f4') / spp for t in (self.aa, self.an)))
        return c

    def oidn(self, c, a, n):
        import oidn_c
        if self.denoiser is None: self.denoiser = oidn_c.Denoiser(*self.size)
        return self.denoiser(c, a, n)

    def finish(self, c, look):
        """Bloom, exposure, filmic curve, grade, vignette, grain, and the reduction to the delivery size."""
        g = self.g; self.hdr.write(np.ascontiguousarray(c, 'f4')); g.disable(gl.DEPTH_TEST | gl.BLEND); src = self.hdr
        for i, (t, fb) in enumerate(self.bloom): fb.use(); src.use(0); self.put(self.post['down'], img=0, texel=(1 / src.size[0], 1 / src.size[1]), first=int(i == 0), exposure=float(look.get('exposure', 1.))); self.postq['down'].render(vertices=3); src = t
        self.outfb.use(); self.hdr.use(0)
        for i, (t, _) in enumerate(self.bloom): t.use(1 + i)
        self.put(self.post['finish'], img=0, **{f'b{i}': 1 + i for i in range(6)}, srcTexel=(1 / self.size[0], 1 / self.size[1]), ratio=self.size[0] / self.outsize[0], **look); self.postq['finish'].render(vertices=3)
        return np.frombuffer(self.outfb.read(components=3, alignment=1), 'u1').reshape(self.outsize[1], self.outsize[0], 3)[::-1]
