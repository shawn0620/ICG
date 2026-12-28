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
import fx, ground
from fx import v, norm

W0 = slime.MID                      # centre of the duel
FPS, SIZE = 30, (1280, 720)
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
    for k, path in [(6.03, combat.blue), (18.49, combat.red)]:
        combat.rubble(g, path(k), t, k, 1.14)
combat.peaks = _peaks
slime.realm.drift = lambda *a, **k: None          # stray floating props from the old set

# ---------------- battlefield ----------------
BREAKABLE = [(-8.4, -.9, .75, 4.4), (12.6, -2.4, 1.3, 10.5)]
CUT_AT, CUT_TIME, CUT_H = (36., -32.), 99., 17.
MOUNTAINS, BLASTS = (), []                         # set by the director
FILM = lambda t: t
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
    for i in range(58):
        a = 2 * pi * i / 58 + rng.uniform(-.04, .04); d = rng.uniform(46, 82)
        data += fx.pillar(rng, (W0[0] + cos(a) * d, sin(a) * d), rng.uniform(3, 7), rng.uniform(8, 30))
    for i in range(64):                                   # the range that rises through the cloud sea
        a = 2 * pi * i / 64 + rng.uniform(-.05, .05); d = rng.uniform(120, 330)
        data += fx.pillar(rng, (W0[0] + cos(a) * d, sin(a) * d), rng.uniform(14, 34), rng.uniform(26, 66) * (1 + (d > 230) * .6), 1.08, 9)
    for x, z, r, h in BREAKABLE:                          # pillars the fighters are thrown through
        data += fx.pillar(rng, (W0[0] + x, z), r, h)
    data += fx.pillar(rng, (W0[0] + CUT_AT[0], CUT_AT[1]), 10., 40., 1.0, 22)
    for x, z, r, h in MOUNTAINS:
        data += fx.pillar(rng, (W0[0] + x, z), r, h, .7)
    return np.array(data, 'f4')
def meadow():
    rng = np.random.default_rng(11); out = []
    for x, z, r in MOUNDS:
        n = int(r * r * 200)
        d = np.sqrt(rng.uniform(0, 1, n)) * r * .82; a = rng.uniform(0, 2 * pi, n)
        out += [(x + cos(q) * p, .30 - .10 * p / r, z + sin(q) * p, s) for p, q, s in zip(d, a, rng.uniform(0, 1, n))]
    return np.array(out, 'f4')

SUN = norm(v(-.55, .34, -.76))
IMPACTS = (1.79, 18.03, 34.07)
SHOCKS = ((.99, .02), (1.36, .022), (1.79, .045), (6.02, .025), (9.39, .02), (14.77, .05), (17.96, .05), (18.49, .03),
          (24.08, .02), (25.6, .025), (29.27, .03), (29.91, .03), (32.83, .045), (34.07, .06), (35.22, .06))

HOLDS, RUSH = [], []
NOW, LOOK = 0., {}
WARP = lambda t: t
class Theatre(slime.Render):
    def __init__(self):
        super().__init__(SIZE[0])
        g = self.ctx
        P = lambda vs, fs, gs=None: g.program(vertex_shader=vs, fragment_shader=fs, **({'geometry_shader': gs} if gs else {}))
        self.rock = P(fx.ROCK_VS, fx.ROCK_FS, fx.ROCK_GS)
        self.rocks = g.vertex_array(self.rock, [(g.buffer(terrain().tobytes()), '3f 3f 3f 1f 1f', 'pos', 'nrm', 'chunk', 'seed', 'cap')])
        self.sky = P(fx.SKY_VS, fx.SKY_FS); self.skyv = g.vertex_array(self.sky, [])
        self.water = P(fx.WATER_VS, fx.WATER_FS)
        q = np.array([-700, -700, 700, -700, -700, 700, 700, -700, 700, 700, -700, 700], 'f4')
        self.lake = g.vertex_array(self.water, [(g.buffer(q.tobytes()), '2f', 'xz')])
        self.grass = P(fx.GRASS_VS, fx.GRASS_FS, fx.GRASS_GS)
        self.blades_ = g.vertex_array(self.grass, [(g.buffer(ground.grass(W0).tobytes()), '3f 1f', 'pos', 'seed')])
        self.land = P(ground.GROUND_VS, ground.GROUND_FS, ground.GROUND_GS)
        self.lands = g.vertex_array(self.land, [(g.buffer(ground.slabs(W0).tobytes()), '3f 2f 1f', 'pos', 'plate', 'seed')])
        self.volp = P(fx.SKY_VS, fx.VOL_FS); self.volv = g.vertex_array(self.volp, [])
        self.volt = g.texture((640, 360), 4, dtype='f2'); self.volf = g.framebuffer([self.volt])
        self.fin = P(fx.SKY_VS, fx.POST_FS); self.finv = g.vertex_array(self.fin, [])
        self.sunt = g.depth_texture((2048, 2048)); self.sunt.compare_func = ''; self.sunf = g.framebuffer(depth_attachment=self.sunt)
        self.col.repeat_x = self.col.repeat_y = self.volt.repeat_x = self.volt.repeat_y = False

    def volumes(self, t):
        ball = np.zeros((3, 4), 'f4'); tint = np.array(((.15, .65, 2.2), (2.3, .12, .3), (.8, .15, 2.0)), 'f4')
        boom, size = v(0, 0, 0, 0), 1.
        if 20.0 < t < 25.0:                                  # core of the wind shuriken
            f = combat.window(t, 19.19, 21.21, 24.92, 25.31)
            ball[0] = (*combat.disc(t), (.87 + .61 * step(21.47, 22.37, t)) * f * .85); tint[0] = (.2, .9, 1.7)
        if 24.94 <= t < 26.2: boom, size = v(*combat.disc(24.94), t - 24.94 + 1e-3), .28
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
        self.upload(scene, 'fg')
        ball, tint, boom, bsize = self.volumes(t)
        glow = v(0, 0, 0, 0)
        for k in (2, 1, 0):
            if ball[k][3] > 0: glow = v(*ball[k][:3], 1.0 if k == 2 else .5); break
        sunv = v(-.482, 1., .24); target = V(at[0], 0.55, at[2])
        light = cam(target + 12 * slime.unit(sunv), target, 0, ortho=6.2)
        sunmap = cam(W0 + SUN * 90, W0 + v(0, 3, 0), 0, ortho=44)
        m['lightspace'].write(light.T.copy()); m['sun'] = tuple(sunv); m['magic'] = tuple(scene.star)
        m['flare'] = scene.glow; m['blue'] = scene.flashlight; m['red'] = tuple(scene.flame); m['ice'] = tuple(scene.ice)
        m['t'] = clock; m['eclipsed'] = scene.eclipse; m['playhead'] = 1.71
        for i in range(2): m['source%d' % i] = tuple(scene.actors[i] if i < len(scene.actors) else V(0, 50, 0))
        m['mood'].write(scene.mood); m['gaze'].write(scene.gaze); m['pockets'].write(slime.gas_cells(clock))
        m['bore'] = scene.bore
        if scene.spine is not None: m['spine'].write(scene.spine)
        rip = (scene.ripples[-4:] + [(0.,) * 4] * 4)[:4]
        m['waves'].write(np.asarray(rip, dtype='f4'))
        blasts = np.array([(*combat.blue(6.86), 6.86), (*combat.red(18.86), 18.86), (0., 0., 0., 99.),
                           (*(W0 + v(3.63, .5, 0)), 34.07), (*(W0 + v(2, 1, 0)), 34.93),
                           (*(W0 + v(-8.4, 1.8, -.9)), 9.52), (0., 0., 0., 99.), (*(W0 + v(-5.3, 0, .24)), 17.40)]
                          + [(*b[:3], t - (FILM(t) - b[3])) for b, _ in BLASTS] + [(0., 0., 0., 99.)] * (6 - len(BLASTS)), 'f4')
        reach = np.array([4.0, 5.0, 5.0, 9., 30., 3.6, 6.5, 2.0] + [r for _, r in BLASTS] + [0.] * (6 - len(BLASTS)), 'f4')
        w = lambda prog, name, mat: prog[name].write(mat.T.astype('f4').tobytes())

        def rocks(pos, aim, mat, flip):
            r = self.rock
            w(r, 'vp', mat); r['eye'] = tuple(pos); r['flip'] = flip; r['t'] = t; r['sun'] = tuple(SUN)
            r['dark'] = dark; r['glow'] = tuple(glow); r['blast'].write(blasts.tobytes()); r['reach_'].write(reach.tobytes())
            r['lensA'] = tuple(pos); r['lensB'] = tuple(aim); w(r, 'sunmap', sunmap); r['shade'] = 4
            r['cutm'] = (float(W0[0] + CUT_AT[0]), CUT_AT[1], 13., CUT_TIME); r['cuth'] = CUT_H
            self.rocks.render(gl.TRIANGLES)

        def backdrop(pos, aim, mat):
            g.disable(gl.DEPTH_TEST)
            w(self.sky, 'inv', np.linalg.inv(mat)); s = self.sky
            s['eye'] = tuple(pos); s['sun'] = tuple(SUN); s['dark'] = dark; s['t'] = t
            s['domk'] = look['domk']; s['domc'] = look['domc']
            self.skyv.render(vertices=3)
            g.enable(gl.DEPTH_TEST)
            self.sunt.use(4); rocks(pos, aim, mat, 1.)
            gr = self.grass
            w(gr, 'vp', mat); gr['eye'] = tuple(pos); gr['flip'] = 1.; gr['t'] = t; gr['dark'] = dark
            gr['glow'] = tuple(glow); gr['blast'].write(blasts.tobytes()); ground.uniforms(gr, W0)
            self.blades_.render(gl.POINTS)

        def draw(passid, pos, mat, soft):
            m['eye'] = tuple(pos); m['passid'] = passid; m['vp'].write(mat.T.copy())
            for name, parts in scene.parts.items():
                if (name in ('jelly', 'drop', 'bore')) != soft: continue
                self.grid['fg' + name][1].render(instances=len(parts))

        def land(pos, mat):
            r = self.land; w(r, 'vp', mat); ground.uniforms(r, W0); r['t'] = t
            if 'eye' in r:
                r['eye'] = tuple(pos); r['sun'] = tuple(SUN); r['glow'] = tuple(glow); r['dark'] = dark
                w(r, 'sunmap', sunmap); r['shade'] = 4; r['mirror'] = 1; r['res'] = self.size
                r['bodies'].write(np.array([combat.red(t), combat.blue(t)], 'f4').tobytes())
            r['lensA'] = tuple(eye); r['lensB'] = tuple(at); self.lands.render(gl.TRIANGLES)

        view = cam(eye, at, lens, bank)
        g.enable_only(gl.DEPTH_TEST)
        for unit in (0, 1, 3, 4): self.dummy.use(unit)
        self.sunf.use(); self.sunf.clear(); rocks(W0 + SUN * 90, W0, sunmap, 1.)
        self.dummy.use(4); self.dummy.use(1); land(W0 + SUN * 90, sunmap)
        self.shadow.use(); self.shadow.clear()
        draw(0, eye, light, False); draw(0, eye, light, True)
        pos = eye * V(1, -1, 1); aim = at * V(1, -1, 1); mvp = cam(pos, aim, lens, -bank)
        self.mirror.use(); self.mirror.clear(); self.mask.use(0)
        backdrop(pos, aim, mvp)
        draw(1, pos, mvp, False); draw(1, pos, mvp, True)
        self.aa.use(); self.aa.clear()
        backdrop(eye, at, view)
        rings = np.zeros((4, 4), 'f4'); rings[:, 3] = 1e3
        for i, (x, z, age, _) in enumerate(scene.ripples[-4:]): rings[i] = (x, 0, z, t - age)
        wp = self.water; self.rtt.use(1)
        w(wp, 'vp', view); wp['eye'] = tuple(eye); wp['sun'] = tuple(SUN); wp['t'] = t; wp['dark'] = dark
        wp['res'] = self.size; wp['mirror'] = 1; wp['rings'].write(rings.tobytes()); wp['glow'] = tuple(glow)
        wp['trench'] = (0, 0, 0, 0); wp['arena'] = (float(W0[0]), float(W0[2]), *ground.AXES)
        self.lake.render()
        self.sunt.use(4); self.rtt.use(1); land(eye, view)
        self.rtt.use(1); self.mask.use(0)
        draw(2, eye, view, False)
        g.copy_framebuffer(self.back, self.aa); self.aa.use(); self.world.use(3)
        draw(2, eye, view, True)
        if scene.sparks:
            g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA; self.aa.depth_mask = False
            self.sbuf.write(np.asarray(scene.sparks, dtype='f4'))
            self.particles['vp'].write(view.T.copy()); self.particles['zoom'] = 1 / np.tan(np.radians(lens / 2))
            self.ss.render(gl.POINTS, vertices=len(scene.sparks))
            self.aa.depth_mask = True
        g.copy_framebuffer(self.scene, self.aa); g.enable_only(0)
        self.col.build_mipmaps(0, 6); self.col.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR
        self.volf.use(); self.dep.use(0); p = self.volp
        w(p, 'inv', np.linalg.inv(view)); p['eye'] = tuple(eye); p['depth'] = 0; p['t'] = t
        p['ball'].write(ball.tobytes()); p['tint'].write(tint.tobytes()); p['boom'] = tuple(boom); p['boomsize'] = bsize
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
        if any(abs(t - c[0]) < 1.2 / FPS for c in combat.CUTS): pan = pan * 0
        shock = (0., 0., 0., 0.); shake = 0.
        for when, amp in SHOCKS:
            age = time - when
            if 0 <= age < .55:
                shock = (*screen(glow[:3] if glow[3] else (scene.flame + scene.ice) / 2), age * 1.9, amp * (1 - age / .55))
                shake = max(shake, amp * 14 * exp(-age * 5))
        impact, ink = 0, (1., 1., 1.)
        for when, colour in IMPACTS:
            k = int(np.floor((time - when) * FPS + .5)) - 1
            if 0 <= k < 3: impact, ink = 1 + (k == 1), colour
        rush = max([a * exp(-abs(time - w) * (9 if time > w else 30)) for w, a in RUSH if -.08 < time - w < .4] + [0])
        speed = np.linalg.norm(combat.red(t + .02) - combat.red(t - .02)) / .04 + np.linalg.norm(combat.blue(t + .02) - combat.blue(t - .02)) / .04
        stop = step(14.77, 14.95, time) * (1 - .8 * step(16.55, 16.65, time)) * (1 - step(20.10, 20.18, time))
        self.output.use(); self.col.use(0); self.volt.use(1); self.dep.use(2); f = self.fin
        f['img'] = 0; f['vol'] = 1; f['depth'] = 2; f['t'] = time; f['flash'] = min(float(scene.flash), .8) * .5
        f['aberr'] = .0015 + .01 * min(shake, 1); f['dark'] = max(step(30.0, 30.6, time) * (1 - step(35.4, 35.9, time)), 0)
        f['lines'] = 0. if stop > .5 else float(max(.8 * step(16, 34, speed), min(rush * 16, 1)))
        f['speed'] = .03 * min(shake, 1) + .012 * step(16, 40, speed) + rush
        if impact: f['inkcol'] = ink
        f['shock'] = tuple(float(x) for x in shock); f['focus'] = tuple(focus); f['pan'] = tuple(pan)
        f['impact'] = impact; f['stop_'] = stop
        sp = view @ np.array((*(eye + SUN * 100), 1.))
        f['sunpos'] = tuple(float(x) for x in (sp[:2] / sp[3] * .5 + .5)) if sp[3] > 1 else (.5, .5)
        f['shaft'] = float(step(5, 40, sp[3])) * (1 - .7 * dark) * .8
        def project(q):
            c = view @ np.array((*q, 1.))
            return (c[:3] / c[3] * .5 + .5), c[3]
        f['white'] = look['white']; f['world'] = look['world']
        cl, alt, holes, tint_ = look['clouds']
        f['clouds'] = float(cl)
        if cl > 0:
            f['cinv'].write(np.linalg.inv(view).T.astype('f4').tobytes()); f['ceye'] = tuple(float(x) for x in eye)
            f['calt'] = float(alt); f['ctint'] = tint_; f['holes'].write(np.asarray(holes, 'f4').tobytes())
        fzc, cw = project(at)
        f['dof'] = look['dof'] if cw > .1 else 0.; f['fz'] = float(max(1 - fzc[2], 1e-5))
        bc, br, bs = look['bubble']; bub = (0., 0., 1., 0.)
        if bs > 0:
            right = np.cross(at - eye, (0, 1, 0)); right = right / np.linalg.norm(right)
            c0, _ = project(bc); c1, _ = project(np.asarray(bc) + right * br)
            bub = (float(c0[0]), float(c0[1]), float(abs(c1[0] - c0[0]) * 16 / 9), float(bs))
        f['bubble'] = bub
        self.finv.render(vertices=3)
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
