"""Theatrical render of the Zenith duel: same choreography and timing, new look.

python film40.py --still 4.5 27.5          PNG stills in qa/
python film40.py --range 0 20 --out a.mp4  silent segment
python film40.py --audio                   write mix.wav (voices/<sec>.wav override shouts)
"""
import os, sys, argparse, subprocess, shutil, wave
from pathlib import Path as FsPath
from math import sin, cos, pi, exp
ROOT = FsPath(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image
import combat, slime
from slime import gl, V, cam
import fx, ground, world, bglight, ambient, splashfx, volsmoke, pyro
from fx import v, norm

W0 = slime.MID                      # centre of the duel
WIDTH = int(os.environ.get('DUEL_WIDTH', 1920))          # 1920 = 1080p, 1280 = 720p
# layers left out of a test still, to find which one causes a fault: clouds, speed_lines, depth_of_field, smoke
OFF = frozenset(x for x in os.environ.get('DUEL_OFF', '').split(',') if x)
FPS = int(os.environ.get('DUEL_FPS', 60))
SIZE = (WIDTH, WIDTH * 9 // 16)


def sun_camera(centre, half, back=260., depth=520.):
    """Orthographic view from the sun. The depth range has to hold the whole lit stage, or everything reads as shadowed."""
    z = SUN / np.linalg.norm(SUN); x = np.cross(v(0, 1, 0), z); x /= np.linalg.norm(x); y = np.cross(z, x)
    eye_ = np.asarray(centre) + z * back
    view_ = np.eye(4); view_[:3, :3] = (x, y, z); view_[:3, 3] = -view_[:3, :3] @ eye_
    proj = np.diag((1. / half, 1. / half, -2. / depth, 1.)); proj[2, 3] = -1.
    return (proj @ view_).astype('f4')


DUMP_SHIFT = 0.                                              # fight.py sets this to where its picture starts

def drawing(time, when):
    """Which of the three hand-drawn impact pictures is up: each is held for 1/30 s at any frame rate."""
    held = np.floor(time * 30 + 1e-3) / 30
    return int(np.floor((held - when) * 30 + .5 + 1e-6)) - 1
def step(a, b, x):
    u = min(max((x - a) / (b - a), 0.), 1.); return u * u * (3 - 2 * u)

# ---------------- choreography fixes: the two bodies never overlap ----------------
_red, _blue, GAP = combat.red, combat.blue, 2.55
def _push(t):
    d = _blue(t) - _red(t); L = max(np.linalg.norm(d), 1e-4)
    want = (L ** 6 + GAP ** 6) ** (1 / 6)
    return d / L * (want - L) / 2
combat.red = lambda t: _red(t) - _push(t)
combat.blue = lambda t: _blue(t) + _push(t)
_twin = combat.twin
def _spread_twin(j, t):
    """Clones stop at the surface of the red slime instead of passing into it."""
    q = _twin(j, t); r = combat.red(t); d = q - r; L = np.linalg.norm(d); want = (L ** 6 + 2.5 ** 6) ** (1 / 6)
    return q if L < 1e-4 else r + d / L * want
combat.twin = _spread_twin
_stand = combat.stand
def _stand_outside(g, t, A, B):
    _stand(g, t, A + v(.45, 0, 0), B)     # gauntlets hit the skin, not the core
combat.stand = _stand_outside
_cut = combat.cutpoint
def _cut_surface(j, t):
    p = _cut(j, t)
    if 8 <= j < 15:                                        # blade tip stops on the body
        b = combat.blue(t); p = b + norm(combat.red(t) - b) * 1.05 + v(0, .19 * (-1) ** j, 0)
    return p
combat.cutpoint = _cut_surface
def _peaks(g, t):
    pass          # the launch blows land in mid air: nothing there to break, so no rubble
combat.peaks = _peaks
slime.realm.drift = lambda *a, **k: None          # stray floating props from the old set

# ---------------- battlefield ----------------
BREAKABLE = [(-8.4, -.9, .75, 4.4), (12.6, -2.4, 1.3, 10.5)]
CUT_AT, CUT_TIME, CUT_H = (36., -32.), 99., 17.
MOUNTAINS, BLASTS = (), []                         # set by the director
REACTIONS = lambda t: ([], [], [])                 # flashes, scorch marks and pressure waves felt by the scenery
STILLNESS = lambda t: t                            # the clock of drifting things, which halts when time is stopped
FILM = lambda t: t
OCCLUDERS = []      # (story time, x from the duel centre, z, radius, height), set by the director
MAKE_WRECK = None           # the pillar the wind blade cuts, built once the context exists; set by the director
WRECK_TIME = lambda t: None  # seconds since the blade went through it, or None while it is not on stage
MOUNDS = [(W0[0] + x, z, r) for x, z, r in ((-9, 11.5, 3), (3, 13, 3.4), (13, -11, 3), (-12, -12, 3.2), (1, -15, 4), (16, 10, 2.6))]
def terrain():
    rng = np.random.default_rng(7); data = []
    for s, h in ((-1, 7.84), (1, 9.02)):                    # the two launch peaks
        x = W0[0] + s * 18.9
        for dx, dz, r, hh in ((0, 0, 2.7, h), (s * 2.6, -1.8, 2.0, h * .72), (s * 1.4, 2.0, 1.4, h * .5), (s * 4.5, -4, 2.6, h * 1.5)):
            data += fx.pillar(rng, (x + dx, -4.85 + dz), r, hh)
    for x, z, r, h in ((-14, -14, 3, 11), (-5, -17, 2.2, 8), (6, -18, 2.8, 13), (15, -15, 2, 7), (-22, 9, 3, 9),
                       (-15, 16, 2, 6), (-3, 19, 1.6, 4), (11, 17, 2.4, 8), (23, 8, 3, 11), (25, -10, 3.4, 15), (-26, -8, 3.6, 16)):
        data += fx.pillar(rng, (W0[0] + x, z), r, h)
    for x, z, r, h in BREAKABLE:                          # pillars the fighters are thrown through
        data += fx.pillar(rng, (W0[0] + x, z), r, h)
    data += fx.pillar(rng, (W0[0] + CUT_AT[0], CUT_AT[1]), 10., 40., 1.0, 22)
    near = np.array(data, 'f4')
    near[:, 0:3] += world.LOCS[0]; near[:, 6:9] += world.LOCS[0]; near[:, 11:14] += world.LOCS[0]
    data = near.tolist()
    def stone(x, z, r, h, taper=.55, wipe=False, late=False, gone=False):          # a pillar standing at a world position
        rows = fx.pillar(rng, (x, z), r, h + 4., taper)
        a = np.array(rows, 'f4'); base = float(world.LOW) - 3.6 if (x + 5.) ** 2 / 1.5625 + z * z > 2300 else -3.6
        a[:, 1] += base; a[:, 7] += base; a[:, 12] += base
        if wipe: a[:, 10] = -1.
        if late: a[:, 10] = -2.
        if gone: a[:, 10] = -.8                            # leaves the stage at the next cut
        data.extend(a.tolist())
    for loc, red_ in ((1, False), (2, True)):              # rocks around the two lower battlefields
        c = W0 + world.LOCS[loc]
        for dx, dz, r, h in ((-27, -9, 3.4, 17), (-33, 6, 2.6, 10), (28, -12, 4.0, 22), (34, 3, 2.4, 9),
                             (-18, -21, 2.8, 13), (17, -23, 3.2, 15), (2, -30, 4.5, 25), (-31, 20, 2.0, 7)):
            stone(c[0] + dx * (1.1 if red_ else 1.), c[2] + dz, r * (1.15 if red_ else 1.), h * (1.35 if red_ else 1.), .35 if red_ else .55)
    for i in range(30):                                    # the forest of stone pillars the chase runs through
        x = rng.uniform(-120, -38); z = world.river_z(x) + (-1) ** i * rng.uniform(22, 42)
        if abs(x - (W0[0] + world.LOCS[2][0])) < 30 and z > 56: z = 140. - z
        stone(x, z, rng.uniform(1.8, 4.6), rng.uniform(8, 34), rng.uniform(.4, .75))
    for i, x in enumerate(np.arange(-44., 36., 6.5)):      # and lines the whole flight
        stone(x + rng.uniform(-2, 2), 70. - 13. - rng.uniform(0, 9), rng.uniform(1.4, 3.2), rng.uniform(10, 30), .4)
        if i % 2 == 0: stone(x, 70. + 17. + rng.uniform(0, 8), rng.uniform(1.2, 2.6), rng.uniform(8, 24), .45)
    c = W0 + world.LOCS[2]
    for x, z, r, h in MOUNTAINS:                           # the three peaks she is smashed through
        stone(c[0] + x, c[2] + z, r, h, .7, late=True)
    for t_, lx, lz, r, top in OCCLUDERS:                   # rocks that pass between the camera and the fighters
        o = world.offset(t_)
        stone(o[0] + W0[0] + lx, o[2] + lz, r, top + o[1] + 21.6, .3, wipe=True, gone=t_ == 20.78)   # top is measured where the fighters are
    return np.array(data, 'f4')
def meadow():
    rng = np.random.default_rng(11); out = []
    for x, z, r in MOUNDS:
        n = int(r * r * 200)
        d = np.sqrt(rng.uniform(0, 1, n)) * r * .82; a = rng.uniform(0, 2 * pi, n)
        out += [(x + cos(q) * p, .30 - .10 * p / r, z + sin(q) * p, s) for p, q, s in zip(d, a, rng.uniform(0, 1, n))]
    return np.array(out, 'f4')

SUN = norm(v(-.55, .34, -.76))
assert np.allclose(SUN, world.sun_direction())
IMPACTS = (1.79, 18.03, 34.07)
SHOCKS = ((.99, .02), (1.36, .022), (1.79, .045), (6.02, .025), (9.39, .02), (14.77, .05), (17.96, .05), (18.49, .03),
          (24.08, .02), (25.6, .025), (29.27, .03), (29.91, .03), (32.83, .045), (34.07, .06), (35.22, .06))

HOLDS, RUSH = [], []
SETTLE = []          # moments after which the lens stops smearing, so the fine detail of an aftermath can be read
NOW, LOOK = 0., {}
WARP = lambda t: t
WORLD_SPEED = lambda t: 0.
VORTEX = lambda t: None      # an orb drawing the cloud deck in: (centre, pull, cleared radius, turn)
CALM = lambda t: 1.          # how much screen shake and smear to keep (less while a flight is slowed)
def clear_faces(scene, eye, heroes):
    """Loose stones crossing in front of a fighter's face shrink out of the way, smoothly, so none sticks to it."""
    a, b = (np.asarray(h, 'f8') for h in heroes)
    if np.linalg.norm(a - b) < 2.5: heroes = (a, b, (a + b) / 2)       # locked together, their faces fill the gap between them
    for name in ('stone', 'splinter', 'crag'):
        kept = []
        for part in scene.parts.get(name, []):
            r = float(np.linalg.norm(part[0:3]))
            room = 1.
            if r < .6:
                for hero in heroes:                                       # nor may one sit inside a jelly body, showing through it
                    free = min(1., max(0., (float(np.linalg.norm(np.asarray(part[9:12], 'f8') - hero)) - r - .45) / .3))
                    room = min(room, free * free * (3. - 2. * free))
                rel = np.asarray(part[9:12], 'f8') - eye
                for hero in heroes:
                    ray = np.asarray(hero, 'f8') - eye
                    L = max(float(np.linalg.norm(ray)), 1e-3)
                    u = float(rel @ ray) / L                                    # how far along the line of sight
                    if u <= 0 or u >= L - .2: continue
                    off_ = float(np.linalg.norm(rel - ray * (u / L))) * L / u   # as seen at the fighter's distance
                    front = min(1., (L - .2 - u) / .3)
                    free = min(1., max(0., (off_ - r * L / u * .5 - .35) / .55))
                    room = min(room, 1. - front * (1. - free * free * (3. - 2. * free)))
            if room > .05:
                kept.append(part if room >= 1. else (*(np.asarray(part[0:9]) * room), *part[9:]))
        if name in scene.parts: scene.parts[name] = kept


class Theatre(slime.Render):
    def __init__(self):
        super().__init__(SIZE[0])
        g = self.ctx
        P = lambda vs, fs, gs=None: g.program(vertex_shader=vs, fragment_shader=fs, **({'geometry_shader': gs} if gs else {}))
        self.rock = P(fx.ROCK_VS, fx.ROCK_FS, fx.ROCK_GS)
        self.rocks = g.vertex_array(self.rock, [(g.buffer(terrain().tobytes()), '3f 3f 3f 1f 1f 4f', 'pos', 'nrm', 'chunk', 'seed', 'cap', 'axis')])
        self.sky = P(fx.SKY_VS, fx.SKY_FS); self.skyv = g.vertex_array(self.sky, [])
        self.puffs = g.texture3d((64, 64, 64), 2, fx.puff_noise(64))
        land_ = world.Land()
        self.terra = P(world.TERRAIN_VS, world.TERRAIN_FS)
        self.terrav = g.vertex_array(self.terra, [(g.buffer(land_.vertices.tobytes()), '3f 3f 1f 1f', 'pos', 'nrm', 'light', 'occ')],
                                     g.buffer(land_.indices.tobytes()))
        self.tree = P(world.TREE_VS, world.TREE_FS, world.TREE_GS)
        self.treev = g.vertex_array(self.tree, [(g.buffer(land_.trees().tobytes()), '3f 1f 1f 1f 1f', 'pos', 'size', 'seed', 'kind', 'light')])
        self.tex = {n: world.load_texture(g, f) for n, f in (('rockn', 'rockn.png'), ('grasst', 'grass.png'), ('sandt', 'sand.jpg'),
                                                              ('soilt', 'ground.jpg'), ('normals', 'waternormals.jpg'))}
        self.depthmap = g.texture(land_.grid.shape[::-1], 1, land_.grid.tobytes(), dtype='f4')
        self.depthmap.filter = gl.LINEAR, gl.LINEAR
        self.depthmap.repeat_x = self.depthmap.repeat_y = False
        self.mapbox = (land_.x0, land_.z0, land_.cell * land_.grid.shape[1], land_.cell * land_.grid.shape[0])
        self.water = P(world.WATER_VS, world.WATER_FS)
        ring = np.linspace(-1, 1, 41); qx, qz = np.meshgrid(ring, ring)
        tri = []
        for i in range(40):
            for j in range(40):
                a_, b_, c_, d_ = [(qx[y, x], qz[y, x]) for y, x in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
                tri += [a_, c_, b_, a_, d_, c_]
        self.sheet = g.vertex_array(self.water, [(g.buffer(np.array(tri, 'f4').tobytes()), '2f', 'xz')])
        # the sunset sky, ray marched once
        paint = P(fx.SKY_VS, world.PANO_FS); painter = g.vertex_array(paint, [])
        self.pano = g.texture(world.PANO_SIZE, 4, dtype='f2'); target = g.framebuffer([self.pano])
        target.use(); self.puffs.use(0); paint['puffs'] = 0; paint['sun'] = tuple(world.sun_direction())
        sd = world.sun_direction(); blobs, bounds, ranges = world.cloud_layout(float(np.arctan2(sd[2], sd[0])))
        paint['bounds'].write(bounds.tobytes())
        for name_, value_ in (('blobs', blobs), ('ranges', ranges)):
            if name_ in paint: paint[name_].write(value_.tobytes())
        voxels, shape, boxes = world.cloud_volumes(blobs, ranges, bounds)
        vapour = g.texture3d(shape, 1, voxels); vapour.filter = gl.LINEAR, gl.LINEAR
        vapour.repeat_x = vapour.repeat_y = vapour.repeat_z = False
        vapour.use(1); paint['clouds'] = 1; paint['boxes'].write(boxes.tobytes())
        self.heads = g.texture3d((96, 96, 96), 2, world.billow_noise(96)); self.heads.filter = gl.LINEAR, gl.LINEAR
        self.heads.use(2); paint['billows'] = 2
        pw, ph = world.PANO_SIZE                     # painted in tiles so no single draw runs long enough to trip the driver watchdog
        for ty in range(8):
            for tx in range(8):
                target.scissor = (tx * pw // 8, ty * ph // 8, pw // 8, ph // 8); painter.render(vertices=3); g.finish()
        target.scissor = None
        g.finish(); self.pano.build_mipmaps(); self.pano.filter = gl.LINEAR, gl.LINEAR
        self.pano.repeat_y = False
        self.grass = P(fx.GRASS_VS, fx.GRASS_FS, fx.GRASS_GS)
        self.blades_ = g.vertex_array(self.grass, [(g.buffer(ground.grass(W0).tobytes()), '3f 1f', 'pos', 'seed')])
        self.land = P(ground.GROUND_VS, ground.GROUND_FS, ground.GROUND_GS)
        self.lands = g.vertex_array(self.land, [(g.buffer(ground.slabs(W0).tobytes()), '3f 2f 1f', 'pos', 'plate', 'seed')])
        self.rubble = P(ground.RUBBLE_VS, ground.RUBBLE_FS, ground.RUBBLE_GS)
        thrown = ground.rubble(W0)
        model = slime.rock_mesh(11, 3)[0][:, :3].astype('f4')
        self.rubbles = g.vertex_array(self.rubble, [
            (g.buffer(model.tobytes()), '3f', 'mp'),
            (g.buffer(thrown.tobytes()), '2f 3f 1f 1f 1f 1f/i', 'from_', 'rest', 'size', 'seed', 'which', 'apex')])
        self.rubble_count = len(thrown)
        self.volp = P(fx.SKY_VS, fx.VOL_FS); self.volv = g.vertex_array(self.volp, [])
        half = (self.size[0] // 2, self.size[1] // 2)
        self.volt = g.texture(half, 4, dtype='f2'); self.volf = g.framebuffer([self.volt])
        self.fin = P(fx.SKY_VS, fx.post_source(OFF)); self.finv = g.vertex_array(self.fin, [])
        self.ribbon = g.program(vertex_shader=fx.RIBBON_VS, geometry_shader=fx.SLASH_GS, fragment_shader=fx.RIBBON_FS)
        self.ribbon_buf = g.buffer(reserve=1 << 20, dynamic=True)
        self.ribbon_va = g.vertex_array(self.ribbon, [(self.ribbon_buf, '3f 3f 3f 3f 4f 4f 1f', 'a', 'b', 'sa', 'sb', 'shape', 'tint', 'seed')])
        self.cloudp = P(fx.SKY_VS, fx.CLOUD_FS); self.cloudv = g.vertex_array(self.cloudp, [])
        self.cloudt = g.texture(self.size, 4, dtype='f2'); self.cloudf = g.framebuffer([self.cloudt])
        self.cloudt.repeat_x = self.cloudt.repeat_y = False
        self.frontt = g.texture((self.size[0] // 4, self.size[1] // 4), 4, dtype='f2'); self.frontf = g.framebuffer([self.frontt])
        self.frontt.repeat_x = self.frontt.repeat_y = False
        self.wreck = MAKE_WRECK(gl, g) if MAKE_WRECK else None
        self.sunt = g.depth_texture((4096, 4096)); self.sunt.compare_func = ''; self.sunf = g.framebuffer(depth_attachment=self.sunt)
        self.col.repeat_x = self.col.repeat_y = self.volt.repeat_x = self.volt.repeat_y = False
        self.bgp = P(fx.SKY_VS, bglight.FS); self.bgv = g.vertex_array(self.bgp, [])
        self.ambient = ambient.Ambient(g, P)
        self.smoke = volsmoke.VolumeSmoke(gl, g)
        self.landz = g.depth_texture(self.size); self.landz.compare_func = ''
        # read with offsets by the edge light and outlines: wrapping round would invent a silhouette at the frame's edge
        self.dep.repeat_x = self.dep.repeat_y = self.landz.repeat_x = self.landz.repeat_y = False
        self.landf = g.framebuffer([g.texture(self.size, 4, dtype='f2')], self.landz)
        self.splashes = splashfx.Splashes(g, P, self.size, fx.SKY_VS)
        self.fart = g.depth_texture((3072, 3072)); self.fart.compare_func = ''; self.farf = g.framebuffer(depth_attachment=self.fart)

    def volumes(self, t):
        ball = np.zeros((3, 4), 'f4'); tint = np.array(((.15, .65, 2.2), (1.55, .05, .16), (.8, .15, 2.0)), 'f4')
        boom, size = v(0, 0, 0, 0), 1.
        cleft = self.cleft = np.zeros((3, 4), 'f4')
        if 20.0 < t < max(25.0, combat.CORE_BURST):          # core of the wind shuriken
            f = combat.window(t, 19.19, 21.21, combat.CORE_CUT, combat.CORE_CUT + .004)
            r = .87 + .61 * step(21.47, 22.37, t)
            ball[0] = (*combat.disc(t), r * f * .60); tint[0] = (.09, .40, .80)
            if combat.CORE_CUT < t < combat.CORE_BURST:      # two bodies of light once it is cloven
                apart, share = combat.core_halves(t)
                across = combat.core_split(t)
                age = min((t - combat.CORE_CUT) / (combat.CORE_BURST - combat.CORE_CUT), 1.)
                for k, side in ((0, -1), (1, 1)):
                    ball[k] = (*(combat.disc(t) + across * side * apart), r * .60 * share)
                    cleft[k] = (*(across * side), 1. + age)          # which side it keeps, and how long ago it was cut
                    tint[k] = tint[0] if k == 0 else (.09, .40, .80)
                tint[0] = (.09, .40, .80)
        if 30.1 < t < 36.0:
            p = combat.void_center(t); merge = step(31.67, 32.44, t)
            if t < 32.61:
                for k, s, birth in ((0, -1, 30.11), (1, 1, 30.94)):
                    r = combat.window(t, birth, birth + .54, 32.23, 32.54)
                    ball[k] = (*(p + combat.orb_offset(t, s)), .9 * r)
            f = combat.window(t, 32.21, 32.69, 35.91, 36.22)
            if f > .004:
                ball[2] = (*p, (.96 + 1.5 * step(32.62, 33.45, t)) * f * (1 - step(35.0, 35.4, t)) * combat.void_swell(t))
                if t > 34.07: tint[2] *= .65
            if t >= 34.93: boom, size = v(*combat.void_center(34.93), t - 34.93 + 1e-3), .9
        return ball, tint, boom, size

    def dump(self, time):
        """Debugging: the pictures part way through a frame, beside the finished still in qa/."""
        for name, tex in (('scene', self.col), ('volume', self.volt), ('cloud_layer', self.cloudt)):
            a = np.frombuffer(tex.read(alignment=1), tex.dtype).reshape(tex.size[1], tex.size[0], tex.components)
            a = (np.clip(a[::-1, :, :3].astype('f4'), 0, 1) * 255 + .5).astype('u1')
            (ROOT / 'qa').mkdir(exist_ok=True)
            Image.fromarray(a).save(ROOT / 'qa' / ('t%05d%s_%s.png' % (round((time - DUMP_SHIFT) * 100), os.environ.get('DUEL_TAG', ''), name)))

    def frame40(self, time):
        global NOW
        NOW = time; t = WARP(time)
        scene, eye, at, lens, bank, _, _ = combat.stage(t)
        look = dict(LOOK)
        clock = scene.clock
        g, m = self.ctx, self.mix
        dark = min(1., scene.eclipse * 1.15)
        for name in list(scene.parts):                       # purple/blue/red shells become volumes
            if 30.0 < t < 36.0:
                scene.parts[name] = [p for p in scene.parts[name] if int(p[-1]) not in (90, 93)]
            if not scene.parts[name] or name == 'water': del scene.parts[name]
        pyro.stones(scene, lambda x, z: combat.Z(x) @ combat.X(z))
        clear_faces(scene, np.asarray(eye, 'f8'), (combat.red(t), combat.blue(t)))
        self.upload(scene, 'fg')
        ball, tint, boom, bsize = self.volumes(t)
        glow = v(0, 0, 0, 0); glowc = v(.75, .2, 1.6)
        for k in (2, 1, 0):
            if ball[k][3] > 0: glow = v(*ball[k][:3], 1.0 if k == 2 else .5); glowc = tint[k] * .75; break
        # the characters are lit by the sunset of the place they stand in and by the nearest orb
        light_ = dict(keyw=tuple(float(x) for x in SUN), fxl=tuple(float(x) for x in glow), fxc=tuple(float(x) for x in glowc * .55),
                      air=float((1 - min(1., scene.eclipse * 1.15)) * (1 - .6 * min(1., LOOK.get('domk', 0.)))))
        for name_, value_ in light_.items():
            if name_ in m: m[name_] = value_
        sunv = v(-.482, 1., .24); target = V(at[0], 0.55, at[2])
        light = cam(target + 12 * slime.unit(sunv), target, 0, ortho=6.2)
        sunmap = sun_camera(W0 + v(0, 3, 0), 64.)
        m['lightspace'].write(light.T.copy()); m['sun'] = tuple(sunv); m['magic'] = tuple(scene.star)
        m['flare'] = scene.glow; m['blue'] = scene.flashlight; m['red'] = tuple(scene.flame); m['ice'] = tuple(scene.ice)
        m['t'] = clock; m['eclipsed'] = scene.eclipse; m['playhead'] = 1.71
        for i in range(2): m['source%d' % i] = tuple(scene.actors[i] if i < len(scene.actors) else V(0, 50, 0))
        m['mood'].write(scene.mood); m['gaze'].write(scene.gaze); m['seen'] = float(getattr(scene, 'seen', 0.0)); m['pockets'].write(slime.gas_cells(clock))
        m['bore'] = scene.bore
        if scene.spine is not None: m['spine'].write(scene.spine)
        rip = (scene.ripples[-4:] + [(0.,) * 4] * 4)[:4]
        m['waves'].write(np.asarray(rip, dtype='f4'))
        blasts = np.array([(*combat.blue(6.86), 6.86), (0., 0., 0., 99.), (*(W0 + v(-41.5, 7.0, -1.6)), 18.96),
                           (*(W0 + v(3.63, .5, 0)), 34.07), (*(W0 + v(2, 1, 0)), 34.93),
                           (*(W0 + v(-8.4, 1.8, -.9)), 9.52), (0., 0., 0., 99.), (*(W0 + v(-5.3, 0, .24)), 17.40)]
                          + [(*b[:3], t - (FILM(t) - b[3])) for b, _ in BLASTS] + [(0., 0., 0., 99.)] * (6 - len(BLASTS)), 'f4')
        reach = np.array([4.0, 5.0, 6.0, 9., 30., 3.6, 6.5, 2.0] + [r for _, r in BLASTS] + [0.] * (6 - len(BLASTS)), 'f4')
        w = lambda prog, name, mat: prog[name].write(mat.T.astype('f4').tobytes())
        off = world.offset(t)
        here = [world.LOCS[i] - off for i in range(3)]              # each battlefield as seen from the action
        shifted = np.array(blasts)
        for i, b in enumerate(shifted):                             # a blast stays where in the world it happened
            if b[3] < 90: shifted[i, :3] += world.offset(float(b[3])) - off
        blasts = shifted.astype('f4')
        def setp(prog, **values):
            for name, value in values.items():
                if name in prog: prog[name] = value
        wash = (*(float(x) for x in look['domc']), float(min(1., look['domk'])))
        self.smoke.wash = wash
        if self.wreck and hasattr(self.wreck, 'smoke'):
            self.wreck.smoke.wash = wash
        for prog in (self.rock, self.terra, self.tree, self.grass, self.land, self.rubble):
            setp(prog, wash=wash)
        lights, scars, press = REACTIONS(t)
        for k in range(3):                                   # the orbs light the stone and water around them too
            if ball[k][3] > .05 and len(lights) < 6: lights.append((ball[k][:3], 3.0 + 3.2 * ball[k][3], np.array(tint[k]) * .30 * min(float(ball[k][3]), 1.5)))
        for p_, r_, c_ in sorted(scene.lamps, key=lambda lamp: -float(np.sum(lamp[2]))):
            if len(lights) >= 6: break
            lights.append((p_, r_, c_))
        lpos = np.zeros((6, 4), 'f4'); lcol = np.zeros((6, 4), 'f4'); scar = np.zeros((8, 4), 'f4'); push_ = np.zeros((4, 4), 'f4')
        for i, (p_, r_, c_) in enumerate(lights[:6]): lpos[i] = (*p_, r_); lcol[i] = (*c_, 0.)
        scar[:, 3] = -1.; push_[:, 2] = 1e3                    # an empty slot is a blow long past (x, z, age, strength)
        for i, (p_, a_) in enumerate(scars): scar[i] = (*p_, a_)
        for i, (p_, a_, s_) in enumerate(press): push_[i] = (p_[0], p_[2], a_, s_)
        units = {'rockn': 7, 'grasst': 8, 'sandt': 9, 'soilt': 10, 'normals': 11}
        for name, unit_ in units.items(): self.tex[name].use(unit_)
        self.pano.use(12); self.depthmap.use(13)
        def scenery(pos, aim, mat, flip):
            p = self.terra; w(p, 'vp', mat)
            setp(p, glowc=tuple(float(x) for x in glowc), off=tuple(off), eye=tuple(pos), sun=tuple(SUN), dark=dark, t=t, glow=tuple(glow),
                 rockn=7, grasst=8, sandt=9, soilt=10)
            self.terrav.render(gl.TRIANGLES)
            p = self.tree; w(p, 'vp', mat)
            setp(p, off=tuple(off), eye=tuple(pos), sun=tuple(SUN), dark=dark, t=t, glow=tuple(glow), flip=flip,
                 lensA=tuple(pos), lensB=tuple(aim))
            self.treev.render(gl.POINTS)

        def waters(mat):
            p = self.water; w(p, 'vp', mat)
            setp(p, off=tuple(off), eye=tuple(eye), sun=tuple(SUN), t=t, dark=dark, res=self.size, glow=tuple(glow), fwd=(float(at[0] - eye[0]), float(at[2] - eye[2])),
                 mirror=1, normals=11, pano=12, depthmap=13, map_=self.mapbox, wash=wash)
            for level, disc in ((0., (-5., 0., 56., 45.)), (world.LOW, (-40., 70., 420., 340.))):
                if level == 0. and off[1] < -18 and eye[1] + off[1] < 0: continue
                setp(p, level=level, disc=disc, planar=1. if abs(level - off[1]) < .5 else 0.,
                     arena=(float(W0[0] + here[0 if level == 0. else (1 if off[0] > -3 else 2)][0]),
                            float(W0[2] + here[0 if level == 0. else (1 if off[0] > -3 else 2)][2]), *ground.AXES))
                if 'rings' in p: p['rings'].write(rings.tobytes())
                self.sheet.render(gl.TRIANGLES)

        def rocks(pos, aim, mat, flip):
            r = self.rock
            w(r, 'vp', mat); r['eye'] = tuple(pos); r['flip'] = flip; r['t'] = t; r['sun'] = tuple(SUN)
            r['dark'] = dark; r['glow'] = tuple(glow); setp(r, glowc=tuple(float(x) for x in glowc)); r['blast'].write(blasts.tobytes()); r['reach_'].write(reach.tobytes())
            setp(r, off=tuple(off), rockn=7)
            r['lensA'] = tuple(pos); r['lensB'] = tuple(aim + (aim - pos) * .5 if 3.45 <= t < 4.22 else aim)    # the close-up also clears the pillar beside the puncher; w(r, 'sunmap', sunmap); r['shade'] = 4
            r['cutm'] = (float(W0[0] + CUT_AT[0] + here[0][0]), float(CUT_AT[1] + here[0][2]), 13., CUT_TIME); r['cuth'] = CUT_H
            self.rocks.render(gl.TRIANGLES)
            a = WRECK_TIME(t)
            if a is not None:
                self.wreck.solid(a, mat, flip, dict(eye=tuple(pos), sun=tuple(SUN), off=tuple(off), dark=dark, glow=tuple(glow), glowc=tuple(float(x) for x in glowc), rockn=7, wash=wash))

        def backdrop(pos, aim, mat):
            g.disable(gl.DEPTH_TEST)
            w(self.sky, 'inv', np.linalg.inv(mat)); s = self.sky
            s['eye'] = tuple(pos); s['sun'] = tuple(SUN); s['dark'] = dark; s['t'] = t
            s['domk'] = look['domk']; s['domc'] = look['domc']
            s['beams'] = 0. if look['domc'][1] > .5 and look['domc'][0] > .5 else 1.   # gold sky: no bright bars
            setp(s, pano=12)
            self.skyv.render(vertices=3)
            g.enable(gl.DEPTH_TEST)
            scenery(pos, aim, mat, 1.)
            self.sunt.use(4); rocks(pos, aim, mat, 1.)
            for island in (0, 2, 1):
                if island == 2 or np.linalg.norm(here[island]) > 75: continue
                gr = self.grass
                w(gr, 'vp', mat); gr['eye'] = tuple(pos); gr['flip'] = 1.; gr['t'] = t; gr['dark'] = dark
                gr['glow'] = tuple(glow); gr['blast'].write(blasts.tobytes()); ground.uniforms(gr, W0, here[island], island)
                if 'press' in gr: gr['press'].write(push_.tobytes())
                setp(gr, sun=tuple(SUN), shade=4)
                if 'sunmap' in gr: w(gr, 'sunmap', sunmap)
                setp(gr, off=tuple(here[island]))
                self.blades_.render(gl.POINTS)
                self.ambient.scenery(mat, tuple(pos), tuple(off), tuple(float(x) for x in W0 + here[island]), STILLNESS(t),
                                     tuple(SUN), dark)

        def draw(passid, pos, mat, soft, only=None, skip=()):
            m['eye'] = tuple(pos); m['passid'] = passid; m['vp'].write(mat.T.copy()); setp(m, rockn=7)
            if 'press' in m:                  # where the flattened one lies under the drum, and how flat she is pinned
                m['press'].value = tuple(float(x) for x in getattr(combat, 'PEEK', lambda t: (0, 0, 0, 0))(t))
            if 'cutpl' in m:
                planes = np.zeros((16, 4), 'f4'); made = getattr(scene, 'cuts', [])[:16]
                if made: planes[:len(made)] = made
                m['cutpl'].write(planes.tobytes())
            for name, parts in scene.parts.items():
                if (name in ('jelly', 'drop', 'bore', 'hose', 'fist')) != soft or name in skip or only and name not in only: continue
                self.grid['fg' + name][1].render(instances=len(parts))

        def land(pos, mat):
            for r, shape_ in ((self.land, self.lands), (self.rubble, self.rubbles)):
              w(r, 'vp', mat); setp(r, t=t)
              if 'eye' in r:
                  r['eye'] = tuple(pos); r['sun'] = tuple(SUN); r['glow'] = tuple(glow); r['dark'] = dark
                  w(r, 'sunmap', sunmap); r['shade'] = 4; r['mirror'] = 1; r['res'] = self.size
                  r['bodies'].write(np.array([combat.red(t), combat.blue(t)], 'f4').tobytes())
              setp(r, lensA=tuple(eye), lensB=tuple(at), glowc=tuple(float(x) for x in glowc), rockn=7)
              setp(r, bodyA=tuple(float(x) for x in combat.red(t)), bodyB=tuple(float(x) for x in combat.blue(t)))
              if 'peek' in r:
                r['peek'].value = tuple(float(x) for x in getattr(combat, 'SIGHT', lambda t: (0, 0, 0, 0))(t))
              if 'clear_' in r:
                  faces = np.zeros((26, 4), 'f4')
                  for i, (p_, size_) in enumerate(getattr(combat, 'KEEP_CLEAR', lambda t: [])(t)[:26]): faces[i] = (*p_, size_)
                  r['clear_'].write(faces.tobytes())
              for island in range(3):
                  if np.linalg.norm(here[island]) > 150: continue
                  ground.uniforms(r, W0, here[island], island)
                  setp(r, off=tuple(here[island]), kind=island)
                  if shape_ is self.lands: shape_.render(gl.TRIANGLES)
                  else: shape_.render(gl.TRIANGLES, instances=self.rubble_count)

        view = cam(eye, at, lens, bank)
        g.enable_only(gl.DEPTH_TEST)
        for unit in (0, 1, 3, 4): self.dummy.use(unit)
        sunwards = W0 + SUN * 260
        self.sunf.use(); self.sunf.clear(); rocks(sunwards, sunwards + v(0, .01, 0), sunmap, 1.)
        farmap = sun_camera(W0, 170., back=330., depth=700.)             # pillars and ranges, for the shafts of light
        self.farf.use(); self.farf.clear(); rocks(sunwards, sunwards + v(0, .01, 0), farmap, 1.)
        w(self.terra, 'vp', farmap); setp(self.terra, off=tuple(off)); self.terrav.render(gl.TRIANGLES)
        self.dummy.use(4); self.dummy.use(1); land(W0 + SUN * 90, sunmap)
        self.shadow.use(); self.shadow.clear()
        draw(0, eye, light, False); draw(0, eye, light, True)
        pos = eye * V(1, -1, 1); aim = at * V(1, -1, 1); mvp = cam(pos, aim, lens, -bank)
        self.mirror.use(); self.mirror.clear(); self.mask.use(0)
        for p_ in (self.rock, self.terra): setp(p_, mirrorcut=1.)
        backdrop(pos, aim, mvp)
        for p_ in (self.rock, self.terra): setp(p_, mirrorcut=0.)
        draw(1, pos, mvp, False); draw(1, pos, mvp, True)
        bolts = [r for r in scene.ribbons if r[-1] >= 1000]     # calm water mirrors the lightning too
        if bolts:
            g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA; self.mirror.depth_mask = False
            data = np.asarray(bolts, dtype='f4')
            data[:, 12:14] *= .6; data[:, 19] *= .34        # water returns only part of the light: thinner, dimmer
            self.ribbon_buf.orphan(data.nbytes); self.ribbon_buf.write(data.tobytes())
            self.ribbon['vp'].write(mvp.T.astype('f4').tobytes()); self.ribbon['t'] = t
            if 'eye' in self.ribbon: self.ribbon['eye'] = tuple(float(x) for x in pos)
            self.ribbon_va.render(gl.POINTS, vertices=len(data))
            self.mirror.depth_mask = True
        self.frontf.use(); self.frontf.clear(); volsmoke.FRONT = self.frontf
        self.aa.use(); self.aa.clear()
        backdrop(eye, at, view)
        rings = np.zeros((8, 4), 'f4'); rings[:, 3] = 1e3
        for i, (x, z, age, _) in enumerate(scene.ripples[-4:]): rings[i] = (x, 0, z, t - age)
        for i, (p_, a_, s_) in enumerate(press): rings[4 + i] = (p_[0], 0, p_[2], t - a_)
        self.rtt.use(1); waters(view)
        self.sunt.use(4); self.rtt.use(1); land(eye, view)
        # birds, leaves and dust: fewer while a blow is flashing, and never between the lens and a fighter
        burst_ = sum(float(np.max(c_)) for _, _, c_ in lights)
        adrift = (view, tuple(float(x) for x in eye), tuple(float(x) for x in off), tuple(float(x) for x in W0),
                  STILLNESS(t), tuple(SUN), dark, float(1. - .75 * min(1., burst_ * .8)),
                  (tuple(float(x) for x in combat.red(t)), tuple(float(x) for x in combat.blue(t))))
        self.ambient.solids(*adrift)
        rocky = ('stone', 'crag', 'splinter')                # broken stone is landscape too: no drawn outline round it
        self.rtt.use(1); self.mask.use(0); draw(2, eye, view, False, only=rocky)
        # light the landscape while nothing but landscape is in the frame
        g.copy_framebuffer(self.landf, self.aa)             # the depth of the landscape alone, kept for the outline pass
        g.copy_framebuffer(self.scene, self.aa); self.aa.use(); self.aa.depth_mask = False; g.disable(gl.DEPTH_TEST)
        self.col.use(14); self.dep.use(15); self.fart.use(6)
        side = np.cross(np.asarray(at, 'f8') - eye, (0, 1, 0)); side /= max(np.linalg.norm(side), 1e-6)
        upward = np.cross(side, np.asarray(at, 'f8') - eye); upward /= max(np.linalg.norm(upward), 1e-6)
        sunxy = np.array((np.dot(SUN, side), np.dot(SUN, upward) + .25)); sunxy /= max(np.linalg.norm(sunxy), 1e-6)
        b = self.bgp; w(b, 'vinv', np.linalg.inv(view)); w(b, 'farmap', farmap)
        setp(b, img=14, depth=15, farsun=6, veye=tuple(float(x) for x in eye), voff=tuple(float(x) for x in off),
             sun=tuple(float(x) for x in SUN), sunxy=tuple(float(x) for x in sunxy), px=(1. / self.size[0], 1. / self.size[1]),
             t=t, dark=dark, domk=float(look['domk']), domc=tuple(float(x) for x in look['domc']),
             air=float((1 - .75 * min(float(dark), 1.)) * (1 - .6 * min(1., scene.eclipse))))
        isles = np.array([(W0[0] + p[0], W0[2] + p[2], ground.AXES[0], ground.AXES[1]) for p in world.LOCS], 'f4')
        for name_, value_ in (('lpos', lpos), ('lcol', lcol), ('scar', scar), ('isle', isles)):
            if name_ in b: b[name_].write(value_.tobytes())
        self.bgv.render(vertices=3)
        self.aa.depth_mask = True; g.enable(gl.DEPTH_TEST)
        self.rtt.use(1); self.mask.use(0)
        if 'worn' in m: m['worn'] = 1
        draw(2, eye, view, False, skip=rocky)
        g.copy_framebuffer(self.back, self.aa); self.aa.use(); self.world.use(3)
        if 'worn' in m:
            m['worn'] = 2; draw(2, eye, view, False, skip=rocky); m['worn'] = 0
        draw(2, eye, view, True)
        if scene.ribbons:
            g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA; self.aa.depth_mask = False
            data = np.asarray(scene.ribbons, dtype='f4')
            self.ribbon_buf.orphan(data.nbytes); self.ribbon_buf.write(data.tobytes())
            self.ribbon['vp'].write(view.T.astype('f4').tobytes()); self.ribbon['t'] = t
            if 'eye' in self.ribbon: self.ribbon['eye'] = tuple(float(x) for x in eye)
            self.ribbon_va.render(gl.POINTS, vertices=len(data))
            self.aa.depth_mask = True
        self.ambient.motes_light(*adrift, self.aa)
        if self.wreck and WRECK_TIME(t) is not None:            # its dust, lit and ragged
            g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA   # alpha keeps how clear of smoke a pixel is
            self.wreck.dust(WRECK_TIME(t), view, eye, at, off, SUN, dark, self.aa)
        hot = pyro.puffs(scene.fires) if scene.fires else None
        if hot:                             # explosions: flame and smoke in one ray marched volume
            g.enable(gl.BLEND); self.aa.depth_mask = False
            g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA
            c_, r_, m_, h_, col_ = hot
            thin = np.ones(len(c_))
            for who in (combat.red(t), combat.blue(t)):      # thin out whatever stands between the lens and a fighter
                line = np.asarray(who, 'f8') + (0, .5, 0) - eye
                far = np.linalg.norm(line); line /= max(far, 1e-6)
                along = (c_ - eye) @ line
                aside = np.linalg.norm(c_ - eye - along[:, None] * line, axis=1)
                clear = np.clip((aside - .5) / (r_ + .2), 0, 1)
                thin = np.minimum(thin, np.where(along < far - .3, .35 + .65 * clear, 1.))
            self.smoke.render(c_, r_, m_ * thin, view, eye, off, SUN, dark, t, self.aa, colours=col_, thick=2.6, heats=h_)
            self.aa.depth_mask = True
        if scene.sparks:
            g.enable(gl.BLEND); self.aa.depth_mask = False
            data = np.asarray(scene.sparks, dtype='f4')
            fwd = np.asarray(at, 'f8') - eye; fwd /= np.linalg.norm(fwd)
            side = np.cross(fwd, (0, 1, 0)); side /= max(np.linalg.norm(side), 1e-6); up = np.cross(side, fwd)
            is_dust = data[:, 8] == 9
            clouds, rest = data[is_dust], data[~is_dust]
            self.particles['vp'].write(view.T.copy()); self.particles['zoom'] = 1 / np.tan(np.radians(lens / 2))
            self.particles['sunv'] = (float(SUN @ side), float(SUN @ up), float(-(SUN @ fwd)))
            self.landz.use(15); self.particles['landz'] = 15; self.particles['res'] = self.size; self.particles['soft'] = 1.
            if len(clouds):                 # smoke and dust: one ray marched volume, so puffs merge instead of showing as balls
                fill = np.clip(clouds[:, 7] * 1.5, 0, 1)
                seen = (fill > .02) & (clouds[:, 3] > .01)
                if seen.any():
                    c_ = clouds[seen]
                    g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA
                    tone = c_[:, 4:7]                       # impact dust is earth coloured and hugs the ground in one mass
                    grey = tone @ np.array((.3, .55, .15), 'f4')
                    warm = tone[:, 0] > tone[:, 2] * 1.15
                    tone = np.where(warm[:, None], grey[:, None] * np.array((.54, .47, .43), 'f4'), grey[:, None] * np.array((.40, .40, .46), 'f4'))
                    tone = np.where((grey > .88)[:, None], np.array((.66, .74, .96), 'f4'), tone)      # white vanishing smoke stays white
                    thin = np.ones(len(c_))                 # never let the dust hide a fighter from the lens
                    for who in (combat.red(t), combat.blue(t)):
                        line = np.asarray(who, 'f8') + (0, .5, 0) - eye
                        far = np.linalg.norm(line); line /= max(far, 1e-6)
                        along = (c_[:, :3] - eye) @ line
                        aside = np.linalg.norm(c_[:, :3] - eye - along[:, None] * line, axis=1)
                        clear = np.clip((aside - .55) / (c_[:, 3] * 1.5 + .2), 0, 1)
                        thin = np.minimum(thin, np.where(along < far + .2, .22 + .78 * clear, 1.))
                    # earth dust spreads wide and low, so neighbouring puffs run together instead of reading as balls
                    self.smoke.render(c_[:, :3], c_[:, 3] * np.where(warm, 1.95, 1.45), fill[seen] * np.where(warm, .50, .66) * thin,
                                      view, eye, off, SUN, dark, t, self.aa, colours=tone, thick=1.9, squash=np.where(warm, .60, 1.))
            for group, blend in ((rest, (gl.ONE, gl.ONE_MINUS_SRC_ALPHA)),):
                if not len(group): continue
                g.blend_func = blend
                self.sbuf.write(np.ascontiguousarray(group).tobytes())
                self.ss.render(gl.POINTS, vertices=len(group))
            self.aa.depth_mask = True
        self.splashes.curtain(splashfx.falls(STILLNESS(t), off, view), view, eye, lens, SUN, dark, self.aa,
                             splashfx.sheets(off, view), STILLNESS(t))
        wet = self.splashes.render(                           # thrown water goes over everything solid
            scene.splashes[-8:], view, eye, at, lens, SUN, dark, self.aa, self.scene, self.col, self.dep, flash=tuple(float(x) for x in scene.glint))
        if scene.steam:                     # water boiled off by the lightning, lit from inside by the flash
            g.enable_only(gl.BLEND | gl.DEPTH_TEST); self.aa.use(); self.aa.depth_mask = False
            g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA
            c_, r_, m_ = (np.array([s[i] for s in scene.steam]) for i in range(3))
            self.smoke.render(c_, r_, m_, view, eye, off, SUN, dark, t, self.aa, colours=(.80, .73, 1.08), thick=.55,
                              lamp=(*c_[-1], .30 * float(max(scene.glint))))
            self.aa.depth_mask = True; g.enable_only(gl.DEPTH_TEST)
        g.copy_framebuffer(self.scene, self.aa); g.enable_only(0)
        self.col.build_mipmaps(0, 6); self.col.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR
        self.volf.use(); self.dep.use(0); p = self.volp
        w(p, 'inv', np.linalg.inv(view)); p['eye'] = tuple(eye); p['depth'] = 0; p['t'] = t
        p['cleft'].write(self.cleft.tobytes())
        p['ball'].write(ball.tobytes()); p['tint'].write(tint.tobytes()); p['boom'] = tuple(boom); p['boomsize'] = bsize
        front = 1. - (1. - min((t - 35.21) / .71, 1.)) ** 1.7 if 35.21 <= t < 36.0 else 0.      # the last blast's shock shell
        p['dome'] = (*(float(x) for x in combat.void_center(t)), float(front)) if front > 0 else (0., 0., 0., 0.)
        self.volv.render(vertices=3)
        self.volt.build_mipmaps(0, 6); self.volt.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR

        def screen(q):
            c = view @ np.array((*q, 1.))
            return np.clip(c[:2] / c[3] * .5 + .5, .1, .9) if c[3] > .1 else np.array((.5, .5))
        focus = screen((scene.flame + scene.ice) / 2 if glow[3] == 0 else glow[:3])
        NOW = max(time - 1 / FPS, 0); _, e2, a2, l2, b2, _, _ = combat.stage(WARP(NOW)); NOW = time
        pv = cam(e2, a2, l2, b2)
        a = view @ np.array((*at, 1.)); b = pv @ np.array((*at, 1.))
        pan = np.clip((a[:2] / a[3] - b[:2] / b[3]) * .22, -.03, .03)
        travel = world.offset(t) - world.offset(WARP(max(time - 1 / FPS, 0)))
        smear = float(min(1., np.linalg.norm(travel) / .5))
        if any(abs(t - c[0]) < 1.2 / FPS for c in combat.CUTS): pan = pan * 0; pv = view
        shock = (0., 0., 0., 0.); shake = 0.
        for when, amp in SHOCKS:
            age = time - when
            if 0 <= age < .55:
                shock = (*screen(glow[:3] if glow[3] else (scene.flame + scene.ice) / 2), age * 1.9, min(.6 * amp, .022) * (1 - age / .55))
                shake = max(shake, amp * 14 * exp(-age * 5))
        impact, ink = 0, (1., 1., 1.)
        for when, colour, *held in IMPACTS:
            k = drawing(time, when)
            if 0 <= k < (held[0] if held else 3): impact, ink = 1 + (k == 1), colour
        slash = (0., 0., 0., 0.)                           # the drawing of the cleaving stroke shows its line
        if impact and abs(t - combat.CORE_CUT) < .06:
            p0 = combat.disc(t)
            d0 = np.cross(combat.core_split(t), eye - p0); d0 = d0 / max(np.linalg.norm(d0), 1e-6)
            c0, c1 = view @ np.array((*p0, 1.)), view @ np.array((*(p0 + d0), 1.))
            if c0[3] > .1 and c1[3] > .1:
                u0 = c0[:2] / c0[3] * .5 + .5; run = (c1[:2] / c1[3] * .5 + .5 - u0) * (16 / 9, 1.)
                run = run / max(np.linalg.norm(run), 1e-6)
                slash = (float(u0[0]), float(u0[1]), float(run[0]), float(run[1]))
        rush = max([a * exp(-abs(time - w) * (9 if time > w else 30)) for w, a in RUSH if -.08 < time - w < .4] + [0])
        speed = np.linalg.norm(combat.red(t + .02) - combat.red(t - .02)) / .04 + np.linalg.norm(combat.blue(t + .02) - combat.blue(t - .02)) / .04 + WORLD_SPEED(t)
        stop = step(14.77, 14.95, time) * (1 - .8 * step(16.55, 16.65, time)) * (1 - step(20.90, 20.98, time))
        cl, alt, thick, holes, tint_ = look['clouds']
        if cl > 0:                                           # the cloud layer, ray marched at full size
            self.cloudf.use(); self.dep.use(2); self.puffs.use(6); p = self.cloudp
            p['cinv'].write(np.linalg.inv(view).T.astype('f4').tobytes()); p['ceye'] = tuple(float(x) for x in eye)
            p['cbase'] = float(alt - thick / 2); p['ctop'] = float(alt + thick / 2); p['ctint'] = tint_
            p['holes'].write(np.asarray(holes, 'f4').tobytes()); p['t'] = t; p['sun'] = tuple(SUN)
            setp(p, drift=tuple(float(x) for x in off))
            p['depth'] = 2; p['puffs'] = 6
            self.frontt.use(4); setp(p, front=4)
            # a fighter knocked far down under the deck is out of the shot: parting the vapour for them only cuts a window in it
            partk = tuple(float(1. - step(28., 44., np.linalg.norm(np.asarray(h(t)) - eye)) * step(0., 2., alt - h(t)[1])) for h in (combat.red, combat.blue))
            setp(p, partk=partk, hero0=tuple(float(x) for x in combat.red(t)), hero1=tuple(float(x) for x in combat.blue(t)),
                 parting=1. if 2.0 <= t < 35.22 else 0.)          # not for the opening sea of clouds or the final dive
            pull = VORTEX(t)
            setp(p, vortex=(*(float(x) for x in pull[0]), float(pull[1])) if pull else (0., 0., 0., 0.),
                 vclear=float(pull[2]) if pull else 0., vspin=float(pull[3]) if pull else 0.)
            self.heads.use(7); p['heads'] = 7
            setp(p, night=float(dark), lamp=tuple(float(x) for x in glow), lampc=tuple(float(x) for x in glowc))
            self.cloudv.render(vertices=3)
        calm = CALM(time); shake *= calm; rush *= calm; pan = pan * calm
        hero = []
        for p_ in (combat.red(t), combat.blue(t)):
            q_ = view @ np.array((*p_, 1.))
            hero += [float(q_[0] / q_[3] * .5 + .5), float(q_[1] / q_[3] * .5 + .5)] if q_[3] > .5 else [-9., -9.]
        self.output.use(); self.col.use(0); self.volt.use(1); self.dep.use(2); self.cloudt.use(5); f = self.fin
        f['img'] = 0; f['vol'] = 1; f['depth'] = 2; f['t'] = time; f['flash'] = min(float(scene.flash), .8) * .5
        f['aberr'] = .0010 + .0024 * min(shake, 1); f['dark'] = max(step(30.0, 30.6, t) * (1 - step(35.4, 35.9, t)), 0)
        f['lines'] = 0. if stop > .5 else float(max(.8 * step(16, 34, speed), min(rush * 16, 1))) * calm
        if 'speed_lines' in OFF: f['lines'] = 0.
        setp(f, keep=tuple(hero))
        f['speed'] = min(.03 * min(shake, 1) + .012 * step(16, 40, speed) * calm + rush, .022)     # fast, but the fighters stay readable
        for at_ in SETTLE:      # the burst itself smears; the discharge that follows it must keep its branches
            f['speed'] = f['speed'].value * (1 - .75 * step(at_ + .06, at_ + .22, time) * (1 - step(at_ + 1.1, at_ + 1.3, time)))
        if impact: f['inkcol'] = ink
        setp(f, smoke=int(bool(scene.fires) or any(s_[8] == 9 for s_ in scene.sparks)
                          or (self.wreck is not None and WRECK_TIME(t) is not None)))
        f['shock'] = tuple(float(x) for x in shock); f['focus'] = tuple(focus); f['pan'] = tuple(pan)
        f['impact'] = impact; f['stop_'] = stop
        setp(f, slash_=slash)
        fronts = []                                         # each shock ring as an ellipse on screen
        for centre, a, b, radius, hue in scene.shocks:
            h = [view @ np.array((*p, 1.)) for p in (centre, centre + a, centre - a, centre + b, centre - b)]
            if min(q[3] for q in h) <= .3: continue
            uv = [q[:2] / q[3] * .5 + .5 for q in h]
            axes = np.column_stack([(uv[1] - uv[2]) / 2, (uv[3] - uv[4]) / 2])
            det = np.linalg.det(axes)
            if not 4e-4 < abs(det) < 1.: continue
            near = max(.1, float(np.linalg.norm(np.asarray(centre) - eye)) - radius * 1.1)
            narrow = float(np.linalg.svd(axes, compute_uv=False)[-1])          # the ring's shortest half axis on screen
            fronts.append((abs(det) ** .5, uv[0], np.linalg.inv(axes), min(.016 * min(1., 7. / max(radius, .1)), .022 * narrow), near, hue,
                           min(1., 3.2 / max(radius, .1) ** .7)))
        fronts.sort(key=lambda s: -s[0])
        sc, sm = np.zeros((6, 4), 'f4'), np.zeros((6, 4), 'f4')
        sk = np.zeros((6, 4), 'f4')
        for i, (_, c, inv, strength, near, hue, glow_) in enumerate(fronts[:6]):
            sc[i] = (c[0], c[1], strength, near); sm[i] = (inv[0, 0], inv[1, 0], inv[0, 1], inv[1, 1]); sk[i] = (*hue, glow_)
        if 'sk' in f: f['sk'].write(sk.tobytes())
        f['sc'].write(sc.tobytes()); f['sm'].write(sm.tobytes())
        sp = view @ np.array((*(eye + SUN * 100), 1.))
        f['sunpos'] = tuple(float(x) for x in (sp[:2] / sp[3] * .5 + .5)) if sp[3] > 1 else (.5, .5)
        f['shaft'] = float(step(5, 40, sp[3])) * (1 - .7 * dark) * .8
        def project(q):
            c = view @ np.array((*q, 1.))
            return (c[:3] / c[3] * .5 + .5), c[3]
        f['white'] = look['white']; f['world'] = look['world']
        f['clouds'] = 0. if 'clouds' in OFF else float(cl)
        # from the moment the red orb arrives until that shot ends, both orbs sit in front of the cloud deck
        f['orbs_'] = float(np.clip((time - 33.933) / .3, 0., 1.)) if time < 35.366 else 0.
        if cl > 0:
            f['cloudtex'] = 5; f['ceye'] = tuple(float(x) for x in eye); f['calt'] = float(alt)
            f['inside_k'] = 1. if t < 2.0 or t >= 35.22 else 0.; f['holes'].write(np.asarray(holes, 'f4').tobytes())
        fzc, cw = project(at)
        f['dof'] = look['dof'] if cw > .1 and 'depth_of_field' not in OFF else 0.; f['fz'] = float(max(1 - fzc[2], 1e-5))
        bc, br, bs = look['bubble']; bub = (0., 0., 1., 0.)
        if bs > 0:
            right = np.cross(at - eye, (0, 1, 0)); right = right / np.linalg.norm(right)
            c0, _ = project(bc); c1, _ = project(np.asarray(bc) + right * br)
            bub = (float(c0[0]), float(c0[1]), float(abs(c1[0] - c0[0]) * 16 / 9), float(bs))
        f['bubble'] = bub
        setp(f, crisp=float(look['world'][3] > 0 and t < 36), hero0w=tuple(float(x) for x in combat.red(t)),
             hero1w=tuple(float(x) for x in combat.blue(t)))
        f['smear'] = smear * calm
        self.landz.use(8); setp(f, landz=8)
        self.splashes.tex.use(9); setp(f, wet=9, wet_=1. if wet else 0.)
        setp(f, voff=tuple(float(x) for x in off), sunw=tuple(float(x) for x in SUN),
             airk=float(.55 * (1 - min(dark, 1)) * (1 - stop) * (1 - .5 * min(cl, 1))))
        f['vinv'].write(np.linalg.inv(view).T.astype('f4').tobytes()); f['veye'] = tuple(float(x) for x in eye)
        passing = any(abs(t - o[0]) < .4 for o in OCCLUDERS) and 'depth_of_field' not in OFF
        f['fgd'] = float(min([np.linalg.norm(eye - at) * .6] + [np.linalg.norm(eye - np.asarray(h(t))) - 2.2 for h in (combat.red, combat.blue)])) if passing else 0.
        if smear > 0:
            f['pvp'].write(pv.T.astype('f4').tobytes())
            f['travel'] = tuple(float(x) for x in travel)
            f['near_'] = float(np.linalg.norm(eye - at) + 6.)
        self.finv.render(vertices=3)
        if os.environ.get('DUEL_DUMP'): self.dump(time)
        data = self.output.read(components=3, alignment=1)
        err = g.error
        if err != 'GL_NO_ERROR': raise RuntimeError(err)
        return Image.frombytes('RGB', self.size, data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

def soundtrack():
    """Original Zenith mix; a file voices/<start second>.wav (48 kHz) replaces the shout there."""
    import foley
    clips = sorted((ROOT / 'voices').glob('*.wav'))
    if clips:
        orig = ROOT / 'shouts_original.wav'
        if not orig.exists(): shutil.copy(ROOT / 'shouts.wav', orig)
        with wave.open(str(orig)) as f: bus = np.frombuffer(f.readframes(f.getnframes()), '<i2').copy()
        for c in clips:
            with wave.open(str(c)) as f:
                assert f.getframerate() == 48000 and f.getsampwidth() == 2, 'use 48 kHz 16-bit wav'
                a = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, f.getnchannels()).mean(1)
            i = int(float(c.stem) * 48000); n = min(len(a), len(bus) - i)
            bus[i:i + n] = a[:n]
        with wave.open(str(ROOT / 'shouts.wav'), 'wb') as f:
            f.setparams((1, 2, 48000, len(bus), 'NONE', 'NONE')); f.writeframes(bus.tobytes())
    with wave.open(str(ROOT / 'mix.wav'), 'wb') as f:
        f.setparams((2, 2, foley.SR, foley.SR * 40, 'NONE', 'NONE')); f.writeframes(foley.mix().tobytes())

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--still', type=float, nargs='+'); ap.add_argument('--range', type=float, nargs=2)
    ap.add_argument('--out', default='theatre.mp4'); ap.add_argument('--audio', action='store_true')
    o = ap.parse_args()
    if o.audio:
        soundtrack(); sys.exit()
    app = Theatre()
    if o.still:
        (ROOT / 'qa').mkdir(exist_ok=True)
        for t in o.still: app.frame40(t).save(ROOT / 'qa' / ('t%05d.png' % round(t * 100)))
    else:
        from slime import iof
        a, b = o.range or (0, 40)
        cmd = [shutil.which('ffmpeg') or iof.get_ffmpeg_exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % SIZE,
               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', o.out]
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(round(a * FPS), round(b * FPS)):
            enc.stdin.write(app.frame40(i / FPS).tobytes())
            if i % 30 == 0: print(i, flush=True)
        enc.stdin.close(); assert enc.wait() == 0
