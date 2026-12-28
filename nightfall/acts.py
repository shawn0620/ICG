"""Choreography. Every key is written in film seconds; warp() turns that into story time so hit
pauses and the slow-motion shot stretch motion, debris and sound cues together.

A = teal slime, charcoal short jacket, attraction and repulsion.   B = ember slime, dark red coat, cuts and summons.
Local hand/foot coordinates: (+x own left, +y up, +z forward) from the body centre, in metres.
"""
from math import sin, cos, pi, exp, atan2, hypot
import numpy as np
from rig import Curve

V = lambda *p: np.array(p, dtype='f8')
END = 40.
# The finale is choreographed on its own clock (28-40); N() places it in the film, FC() reads it back.
# 35.95-36.12 is the far shot before anything has happened: the finale clock stands still there.
_fc = np.array([28.0, 30.0, 31.25, 31.6, 31.75, 32.3, 33.0, 33.4, 33.5, 33.76, 34.5, 35.0399, 35.04, 35.56, 36.24, 37.0, 40.0])
_ff = np.array([29.0, 30.6, 31.32, 31.77, 31.97, 32.50, 33.15, 33.55, 33.65, 33.90, 35.20, 35.95, 36.12, 36.40, 37.62, 38.05, 40.0])
N = lambda c: float(np.interp(c, _fc, _ff)) if c >= 28 else c + 1.
FC = lambda t: float(np.interp(t, _ff, _fc)) if t >= 29 else t - 1.
# (film time, length, rate): brief holds on contact, then the speed ramps
HOLDS = [(4.00, .055, .05), (5.90, .04, .2), (6.52, .05, .15), (18.70, .05, .06), (23.45, .04, .2), (25.55, .05, .2)]
SLOWS = [(2.78, 3.985, .02, .13), (5.27, 5.62, .16, .07), (18.12, 18.68, .05, .08), (N(32.95), N(33.42), .10, .15)]      # start, end, rate, ramp length
_grid = np.arange(0, END + 1, 1 / 960)
_rate = np.ones_like(_grid)
for a, d, r in HOLDS:
    _rate[(_grid >= a) & (_grid < a + d)] = r
for a, b, r, w in SLOWS:                                   # speed ramps: normal -> almost frozen -> normal
    _u = np.clip((_grid - a) / w, 0, 1) * np.clip((b - _grid) / .03, 0, 1)
    _rate *= 1 - (1 - r) * _u * _u * (3 - 2 * _u)
_story = np.r_[0, np.cumsum(_rate)[:-1]] / 960
warp = lambda t: float(np.interp(t, _grid, _story))         # film -> story
unwarp = lambda s: float(np.interp(s, _story, _grid))       # story -> film

EASE = dict(io=lambda u: u * u * (3 - 2 * u), inn=lambda u: u ** 3, out=lambda u: 1 - (1 - u) ** 3, lin=lambda u: u, slow=lambda u: u * u * (3 - 2 * u),
            hit=lambda u: u ** 2.2 * (1.55 - .55 * u), hold=lambda u: float(u >= 1), arc=lambda u: u)


class Track:
    def __init__(self, **start):
        self.keys = {k: [(0., v, 'io')] for k, v in start.items()}

    def k(self, t, ease='io', **ch):
        s = warp(t)
        for name, v in ch.items():
            assert name in self.keys, name
            assert s >= self.keys[name][-1][0], (name, t)
            self.keys[name].append((s, v, ease))
        return self

    def at(self, name, s, world=None):
        ks = self.keys[name]
        i = len(ks) - 1
        while i > 0 and ks[i][0] > s:
            i -= 1
        fix = (lambda v: world(v)) if world else (lambda v: v)
        a = fix(ks[i][1])
        if i + 1 == len(ks):
            return a
        s1, b, e = ks[i + 1]
        s0 = ks[i][0]
        if e not in ('slow', 'lin'):                          # sparse keys hold, then move late
            s0 = max(s0, s1 - (.75 if name in 'xz' else .45))
        u = EASE[e](max(s - s0, 0.) / max(s1 - s0, 1e-6))
        return a + (fix(b) - a) * u


class W(tuple):
    """A hand or foot target fixed in the world instead of the body frame."""


BASE = (.80, .885)
FLAT = (.76, 1.)            # resting height factor: both slimes sit low and wide
ARM = (.36, .33)
LEG = (.30, .27)
GA = dict(hl=V(.31, .0, .50), hr=V(-.30, -.10, .38))
GB = dict(hl=V(.52, .02, .50), hr=V(-.54, -.06, .42))
RELAX = dict(hl=V(.50, -.42, .08), hr=V(-.50, -.42, .08))
RELB = dict(hl=V(.74, -.36, .10), hr=V(-.74, -.36, .10))


def fighters():
    com = dict(z=0., y=0., turn=0., pitch=0., roll=0., low=0., sq=1., kl=0., kr=0., fl=V(.2, -.4, .5), fr=V(-.2, -.4, .5),
               lid=.40, brow=.8, mouth=0., lx=0., ly=0., ol=.35, or_=.35, sl=0., sr=0., hurt=0., pull=0., vio=0., eyeball=0., wall=0., gy=0., melt=0.)
    A = Track(x=-330., glow=.8, **com, **RELAX)
    B = Track(x=330., glow=.8, **com, **RELB)
    # 0-4: already at full speed, on a collision course down the cross street. Every bound is squash, launch, stretch
    for T, sg, d in ((A, -1, 0.), (B, 1, .05)):
        T.k(.9, 'lin', x=sg * 226., pitch=.5, sq=1.15)
        for i, (t0, t1) in enumerate(((.9, 1.45), (1.45, 1.98), (1.98, 2.36), (2.36, 2.74))):
            x0, x1 = (226., 166., 106., 57., 9.)[i:i + 2]; xm = (x0 + x1) / 2; t0, t1 = t0 + d * (i > 0), t1 + d * (i < 3); tm = (t0 + t1) / 2
            T.k(t0 + .035, 'lin', sq=.66, low=.30, pitch=.25, y=0.).k(t0 + .10, 'out', sq=1.26, low=0., pitch=.75)
            T.k(tm, 'lin', x=sg * xm, y=(1.5, 1.7, 1.3, .55)[i]); T.k(t1, 'lin', x=sg * x1, y=0., sq=1.12)
    A.k(2.62, hl=GA['hl'], lid=.5, brow=1.).k(2.76, hl=V(.42, .0, -.40), turn=-.45, mouth=.3)
    B.k(2.62, hl=GB['hl'], lid=.5, brow=1.).k(2.76, hl=V(.60, .0, -.45), turn=-.45, mouth=.6)
    A.k(3.985, 'lin', x=-1.02, hl=W((-.17, 1.02, .0)), turn=.30, pitch=.42, mouth=.6, ol=0.); B.k(3.985, 'lin', x=1.12, hl=W((.21, 1.03, .0)), turn=.30, pitch=.38, mouth=.9, ol=0.)
    # 4: contact. Both bodies pancake against their own fists, then are thrown apart
    A.k(4.06, 'lin', sq=.62, x=-.92, pitch=.1).k(4.12, 'lin', sq=.58, x=-1.0).k(4.62, 'out', x=-9.5, y=0., sq=1.12, pitch=-.35, hl=GA['hl'], turn=0., mouth=.2).k(4.95, 'out', x=-11.5, sq=.94, low=.25, pitch=.3)
    B.k(4.06, 'lin', sq=.60, x=1.0, pitch=.1).k(4.12, 'lin', sq=.56, x=1.1).k(4.62, 'out', x=9.5, y=0., sq=1.12, pitch=-.35, hl=GB['hl'], turn=0., mouth=.2).k(4.95, 'out', x=11.5, sq=.92, low=.30, pitch=.3)
    # 5-6.9: B's straight arm goes through a body that has stopped being solid; A closes again behind it and answers from the side
    A.k(5.00, x=-11.4, low=.42, sq=.82).k(5.26, 'inn', x=-1.15, z=-.6, low=.05, sq=1.05, pitch=.1, lid=.42, mouth=0.)
    B.k(5.00, x=11.3, low=.42, sq=.82).k(5.10, hr=V(-.6, .1, -.5)).k(5.26, 'inn', x=1.05, z=-.9, low=0., sq=1.1, pitch=.45, turn=.35, mouth=.8)
    B.k(5.32, 'lin', hr=W((-.75, 1.0, -.62))).k(5.62, 'lin', hr=W((-2.35, 1.02, -.55)), x=.55)
    A.k(5.30, melt=0., lx=0.).k(5.36, 'out', melt=1.).k(5.58, 'lin', melt=1., x=-1.05, lid=.34, brow=.5).k(5.68, melt=0., sq=.62, z=.9, x=-.2, y=0.)
    A.k(5.80, 'lin', x=1.75, z=.55, sq=1.12, hr=V(-.45, -.05, -.35), turn=-.4, brow=1.).k(5.90, 'hit', hr=V(-.05, .10, 1.10), turn=.5, x=1.62, z=-.15, sq=1.).k(6.05, hr=GA['hr'], turn=0.)
    B.k(5.70, hr=GB['hr'], turn=0., z=-.9, x=.35).k(5.90, sq=1., y=0., roll=0.).k(5.95, 'out', sq=.62, mouth=1., lid=.05, hurt=.2).k(6.13, 'lin', x=-14., y=6., z=-9.25, sq=1.1, roll=-3.).k(6.135, 'hold', roll=0., wall=1.)
    B.k(6.18, 'out', sq=.55, lid=.5, brow=1., mouth=.5).k(6.30, sq=.6).k(6.34, 'out', sq=1.3, wall=.5).k(6.51, 'lin', x=-4.55, y=7.6, z=-4.1, wall=0., sq=1.05, pitch=.3, hr=V(-.1, .1, 1.05))
    A.k(6.15, y=0., z=-.15, x=1.6).k(6.24, 'out', low=.42, sq=.75, pitch=.3).k(6.30, 'lin', low=0., sq=1.25).k(6.51, 'lin', x=-3.0, y=7.2, z=-3.4, sq=1.05, hl=V(.1, .1, 1.05))
    A.k(6.56, 'out', sq=.70).k(6.90, 'inn', y=0., x=.3, z=-7.5, sq=1.1, hl=GA['hl']).k(6.98, 'out', sq=.78, low=.3).k(7.12, sq=1., low=.1, pitch=.1)
    B.k(6.56, 'out', sq=.68).k(6.92, 'inn', y=0., x=0., z=5.0, sq=1.1, hr=GB['hr'], pitch=0.).k(7.00, 'out', sq=.78, low=.32).k(7.12, sq=1., low=.18)
    # 7.1-7.8: the wide cut. It takes a row of buildings and one piece of A
    B.k(7.14, hl=V(.75, .35, -.2), hr=V(-.75, .35, -.2), glow=1.4, lid=.52, mouth=.4, ol=1., or_=1.).k(7.28, 'hit', hl=V(-.35, .0, .85), hr=V(.35, .12, .95), turn=.0, pitch=.35, sq=.95).k(7.6, hl=GB['hl'], hr=GB['hr'], pitch=.1, glow=.8)
    A.k(7.26, lx=0., roll=0.).k(7.38, 'out', x=1.5, z=-8.2, roll=-.85, sq=.72, low=.45, lid=.12, brow=.3).k(7.56, x=1.0, z=-9.5, roll=0., sq=1.05, low=.2, hurt=1.)
    # 8-10: a long slide, the smile goes out, two hands of gel find their shape
    A.k(7.70, z=-10., x=.9).k(8.55, 'out', z=-30., x=0., low=.30, pitch=.42, lid=.42, brow=.9, mouth=.12).k(8.85, low=.02, pitch=.0).k(9.2, 'slow', lid=.46, brow=.55, mouth=0.)
    A.k(8.95, hr=V(-.44, -.25, .36), or_=.2, sr=0., hl=RELAX['hl']).k(9.22, 'slow', hr=V(-.13, -.10, .62), sr=1.).k(9.44, 'slow', sr=2., glow=.9, lid=.52, brow=1.).k(10.1, 'slow', mouth=.0)
    B.k(8.0, x=0., z=5., low=.15).k(10.4, lid=.45, brow=.8).k(11.1, 'slow', z=4.4, lid=.20, brow=.2, mouth=.15)
    A.k(11.0, 'slow', y=.35, low=0.).k(12.4, 'slow', y=.9).k(13.0, hr=RELAX['hr'], sr=0.)
    # 12-14: weightless, B is pressed flat. The body stops obeying; the eyes still move. Then it smiles
    B.k(11.4, sq=1., y=0.).k(12.7, 'slow', sq=.64, pitch=.22, lid=.10, brow=.1, mouth=.35, y=.35)
    for i, q in enumerate(np.arange(12.72, 13.32, .06)): B.k(q, 'lin', lx=.34 * (-1) ** i, ly=.18 * sin(i * 2.3))
    B.k(13.30, hl=V(.62, -.36, .46), hr=V(-.62, -.36, .46), sl=-1., sr=-1., ol=.6, or_=.6).k(13.36, 'lin', lx=0., ly=0.).k(13.55, 'slow', lid=.40, brow=1., mouth=.12)
    B.k(13.75, 'slow', hl=V(.085, -.24, .84), hr=V(-.085, -.24, .84), sq=.90, glow=.62, lid=.52).k(14.3, 'slow', pitch=-.05, sq=1., y=.6)
    B.k(16.4, hl=RELB['hl'], hr=RELB['hr'], sl=0., sr=0.); A.k(16.2, lid=.46, brow=.9)
    # 17-19.4: gravity returns. A is moving before the last shard has landed
    A.k(17.2, y=.9, x=0., z=-30.).k(17.55, 'inn', y=0.).k(17.62, 'out', low=.42, sq=.78).k(17.82, sq=1.12, low=.1, pitch=.4, lid=.5)
    B.k(17.2, y=.6, x=0., z=4.4, glow=.8).k(17.52, 'inn', y=0.).k(17.60, 'out', low=.45, sq=.76, mouth=.5).k(17.80, sq=1.12, low=.1, pitch=.4, mouth=.7)
    A.k(17.84, 'lin', z=-29., x=-.6).k(18.12, 'lin', x=-1.42, z=-22.3, hl=V(.46, -.02, -.45), turn=-.4, low=.12).k(18.16, 'lin', x=-1.30, z=-21.78, hl=W((.02, 1.0, -21.72)), ol=0., turn=.35, pitch=.40, mouth=.5, lid=.52, sq=1.)
    A.k(18.67, 'lin', x=-1.18, hl=W((.30, 1.00, -21.72))).k(18.73, 'lin', x=-.95, hl=W((.95, 1.02, -21.72)), mouth=.7).k(18.95, 'out', x=-.55, hl=W((1.05, 1.0, -21.72)), pitch=.45).k(19.3, hl=GA['hl'], pitch=.05, turn=0., low=.06, mouth=0.)
    B.k(17.84, 'lin', z=2., x=.9).k(18.12, 'lin', x=1.35, z=-20.6, hr=V(-.60, .1, -.5), turn=-.4).k(18.16, 'lin', x=1.12, z=-21.74, hr=W((-1.15, 1.62, -21.05)), or_=0., turn=.38, pitch=.30, mouth=.7, lid=.40, low=0., sq=1.)
    B.k(18.67, 'lin', x=1.05, hr=W((-1.35, 1.64, -21.0)), roll=0., lid=.12, brow=.2).k(18.75, 'lin', sq=.62, x=1.35, pitch=-.45, mouth=1., lid=.02, hurt=.3, hr=V(-.8, .3, .3), hl=V(.8, .3, .3), y=.12)
    B.k(18.86, 'lin', x=10.1, y=.45, sq=1.18, roll=-1.2, z=-21.8).k(19.00, 'lin', x=17.5, y=.55, roll=-3.6).k(19.09, 'lin', x=24.5, y=.40, roll=-5.4).k(19.16, 'lin', x=29.05, y=.35, roll=-6.283, pitch=.1).k(19.162, 'hold', roll=0.)
    B.k(19.20, 'out', sq=.60).k(19.34, sq=1., x=28.6, y=0., low=.42, pitch=.5, mouth=.3, lid=.35).k(19.72, 'slow', x=27.4, low=.2, pitch=.3, lid=.52, brow=1., mouth=.45, glow=1.5, hl=V(.55, -.55, .60), hr=V(-.50, -.60, .50))
    # 19.8-23: B gives its own shadow a body
    B.k(19.885, x=27.4, z=-21.8).k(19.89, 'hold', x=1.6, z=-2.6, low=.16, pitch=.1, mouth=.1, hl=V(.50, -.60, .52), hr=V(-.50, -.60, .52), hurt=.4, sq=1.).k(20.8, 'slow', low=.05, pitch=-.05, mouth=.35, glow=1.3).k(21.6, hl=GB['hl'], hr=GB['hr'], glow=.6).k(22.4, mouth=0.)
    A.k(19.885, x=-.55, z=-21.78, low=.06).k(19.89, 'hold', x=-3.0, z=5.2, low=.05).k(20.3, ly=0., lid=.50, brow=1.).k(20.7, 'slow', ly=.45, lid=.18, brow=.3).k(22.6, lid=.40, brow=.8, ly=.5)
    # 23-25.5: the same technique twice. The second time it does not work
    for t in (23.20, 24.86):
        A.k(t - .16, sr=0., hr=GA['hr'], sq=1., pitch=0.).k(t - .03, hr=V(-.22, .42, .74), sr=1., lid=.5).k(t, sq=1.).k(t + .06, 'out', sq=.88, pitch=-.10, hr=V(-.22, .44, .62)).k(t + .17, sq=1.)
        A.k(t + .4, lid=.46, ly=.35, mouth=.10 if t < 24 else 0.)
    A.k(25.40, lid=.30, brow=.3, mouth=.0).k(25.50, 'out', lid=.02, brow=.0, mouth=.45, pitch=-.2)
    import titan
    q0 = titan.grip(25.56); A.k(25.545, x=-3.0, y=0., z=5.2).k(25.56, 'lin', x=q0[0], y=q0[1], z=q0[2], sq=.80)                     # caught: from here A goes where the hand goes
    for t in np.arange(25.60, 27.60, .04):
        q = titan.grip(t); A.k(t, 'lin', x=q[0], y=q[1], z=q[2])
    A.k(25.75, sq=.70, mouth=.55, hr=RELAX['hr']).k(26.3, lid=.0, brow=.0, mouth=.40, pitch=.0).k(26.75, 'slow', lid=.30, brow=.35, mouth=0.).k(27.15, 'slow', lid=.52, brow=1., ly=.0, sq=.74).k(27.45, sq=.60)
    q = titan.grip(27.56); A.k(27.585, x=q[0], y=q[1], z=q[2]).k(27.63, 'out', sq=1.3)
    A.k(27.86, 'lin', x=-22., y=27., z=-9.22, wall=1., pitch=0.)       # out of the fist, onto the facade, up and off the top
    for i in range(1, 7):
        u = i / 6; A.k(27.86 + .72 * u, 'lin', y=27 + 34 * u ** 1.1, sq=1.12 if i % 2 else .92, x=-22 + 1.4 * sin(u * 5))
    A.k(28.58, wall=1., z=-9.22).k(28.985, 'lin', y=96., z=-24., x=-14., wall=0., sq=1.2)
    B.k(22.9, x=1.6, z=-2.6).k(23.3, x=4.2, z=-1.).k(26.0, lid=.5, mouth=.0).k(26.6, 'slow', mouth=.25, ly=.4)
    # --- finale clock from here on: above the city, blue in the right hand, red in the left
    n = N; up, side = V(.92, .06, .42), V(-.92, .06, .42)
    A.k(n(27.99), low=0., lx=0.).k(n(28.0), 'hold', x=0., z=-30., y=88.5, sq=1.02, wall=0., roll=0., pitch=0., hl=RELAX['hl'], hr=RELAX['hr'], ol=.3, or_=.3, ly=0., turn=0., glow=0., hurt=0., lid=.5, mouth=0., brow=1.)
    B.k(n(27.99), y=0.).k(n(28.0), 'hold', x=2.6, y=0., z=126., roll=0., sq=1., mouth=0., lid=.5, brow=1., hurt=.45, pitch=0., glow=.3, ly=0.)
    A.k(n(28.30), 'out', hr=side, or_=1.).k(n(28.60), 'out', hl=up, ol=1.).k(n(29.2), 'slow', pull=1., lid=.50).k(n(29.9), 'slow', y=96.)
    A.k(n(30.0), hr=side, hl=up)
    for u in (.25, .5, .75, 1.):                                   # both hands sweep an arc: outwards-low to centre-front
        a = u * 1.17
        A.k(n(30.0 + 1.25 * u), 'lin', hl=V(.92 * cos(a) + .02, .06 + .16 * sin(pi * u), .42 + .42 * sin(a)), hr=V(-.92 * cos(a) - .02, .06 + .16 * sin(pi * u), .42 + .42 * sin(a)))
    A.k(n(31.25), pull=1.15, mouth=0., vio=0.).k(n(31.60), 'lin', hl=V(.46, .0, .80), hr=V(-.46, .0, .80), lid=.46, vio=.45).k(n(31.75), pull=.12, vio=.8, lid=.30, brow=.45).k(n(31.9), hl=V(.38, -.08, .78), hr=V(-.38, -.08, .78), vio=1.)
    A.k(n(32.28), eyeball=0., lid=.30).k(n(32.3), 'hold', eyeball=1.).k(n(33.0), lid=.34).k(n(33.3), 'slow', lid=.52, brow=1.)
    A.k(n(33.05), hr=V(-.38, -.08, .78), hl=V(.38, -.08, .78), sr=0., or_=1., turn=0.).k(n(33.34), 'slow', hr=V(-.34, .02, .52), hl=V(.46, -.25, .30), sr=1., turn=-.12).k(n(33.50), 'hit', hr=V(-.06, .14, 1.12), turn=.10, pitch=.12, eyeball=0.)
    A.k(n(33.58), 'out', sq=.82, pitch=-.12, z=-30.35).k(n(33.9), sq=1.02, pitch=.05)
    B.k(n(33.9), pitch=.0, lid=.50).k(n(34.52), pitch=-.05, lid=.34, brow=.5).k(n(34.70), 'out', pitch=-.20, lid=.0, brow=-.35, low=.10, mouth=.85)
    A.k(n(35.9), z=-30.35, y=96.).k(n(35.91), 'hold', x=0., z=128., y=0., gy=3.45, hl=RELAX['hl'], hr=RELAX['hr'], sr=0., turn=0., pull=0., low=.10, vio=.6, eyeball=0., lid=.42, brow=.5).k(n(39.0), 'slow', low=.24, vio=0., sq=.97, lid=.52)
    B.k(n(35.9), x=2.6, z=126., y=0.).k(n(35.91), 'hold', x=-13., z=121., hurt=1., low=.46, pitch=.4, roll=.2, sq=.94, lid=.62, mouth=.2, glow=0.)
    return A, B


RATE = 240
# Film-time windows in which each pseudopod is pushed out of the body; outside them it is fully absorbed.
REACH = {(0, 0): [(2.60, 4.5), (6.38, 6.62), (17.95, 19.1), (N(28.42), N(33.3))],
         (0, 1): [(5.74, 6.0), (8.95, 12.6), (23.05, 23.75), (24.7, 25.3), (N(28.08), N(34.6))],
         (1, 0): [(2.60, 4.5), (7.05, 7.5), (13.3, 16.2), (19.34, 21.2)],
         (1, 1): [(5.10, 5.66), (6.38, 6.62), (7.05, 7.5), (13.3, 16.2), (17.95, 18.8), (19.34, 21.2)]}


def extension(w, j, film):
    e = 0.
    for a, b in REACH[w, j]:
        u = min(np.clip((film - a) / .09 + .35, 0, 1), np.clip((b - film) / .20 + 1, 0, 1))
        e = max(e, u * u * (3 - 2 * u))
    return e


def rest(U, w, bottom, lean, wide=1., floor=0.):
    """Lower half of the droplet: an ellipsoid between the body centre and whatever it rests on."""
    C = U[0, :3]
    air = min(max(bottom, 0) / .3, 1.); bottom = bottom + floor
    h = np.clip((C[1] - bottom) * .52, .20, .46)
    down = V(0, -1, 0) * (1 - air) - U[2, :3] * air; down /= np.linalg.norm(down)
    B = C + down * max(C[1] - bottom - h * .66, .10) + V(lean[0], 0, lean[1]) * (1 - air)      # .66: underside pressed flat
    U[21] = *B, h
    U[20, 1] = (.635 if w == 0 else .660) * wide * (.40 / h) ** .45 * (1 - .14 * air)


def simulate():
    """Turn keys into packed uniforms at 240 Hz: smoothed facing, jelly springs, planted feet, IK."""
    T = fighters()
    n = int(warp(END) * RATE) + 4
    s = np.arange(n) / RATE
    ch = [{k: np.array([f.at(k, x) for x in s]) for k in f.keys if k not in ('hl', 'hr', 'fl', 'fr')} for f in T]
    out = np.zeros((n, 2, 22, 4))
    pos = [np.stack([c['x'], c['z']], 1) for c in ch]
    dt = 1 / RATE
    for w in (0, 1):
        c, base = ch[w], BASE[w]
        if w == 0:                                          # a shorter body crouches and leans less before the face distorts
            c['low'] = c['low'] * .55; c['pitch'] = np.where(c['y'] > .06, c['pitch'], c['pitch'] * .7)
        face = np.unwrap(np.arctan2(*(pos[1 - w] - pos[w]).T))
        for i in range(1, n):                               # low-pass the auto-facing direction
            face[i] = face[i - 1] + np.clip((face[i] - face[i - 1]) * .10, -.045, .045)
        yaw = face + c['turn']
        vel = np.gradient(pos[w], dt, axis=0)
        acc = np.gradient(vel, dt, axis=0)
        vy = np.gradient(c['y'] - c['low'], dt); ay = np.gradient(vy, dt)
        ay, acc = np.clip(ay, -70, 70), np.clip(acc, -90, 90)
        bend, bv, sq, sv, sway, wv = np.zeros(2), np.zeros(2), 0., 0., np.zeros(2), np.zeros(2)
        feet, hop = [], 0.
        stance = .20 if w == 0 else .29
        for side in (1, -1):
            r = V(cos(yaw[0]), -sin(yaw[0])) * stance * side + V(sin(yaw[0]), cos(yaw[0])) * (.16 * side)
            feet.append(dict(p=pos[w][0] + r, a=None, b=None, t=9., d=.15, yaw=yaw[0], y=0., pitch=0.))
        for i in range(n):
            t = s[i]
            film = unwarp(t)
            fw, rt = V(sin(yaw[i]), 0, cos(yaw[i])), V(cos(yaw[i]), 0, -sin(yaw[i]))
            la = V(acc[i] @ V(rt[0], rt[2]), acc[i] @ V(fw[0], fw[2]))
            bv += (-(la * .0085) * 190 - bend * 190 - bv * 15) * dt; bend += bv * dt      # horizontal jelly lag
            sv += (-ay[i] * .0040 * 230 - sq * 230 - sv * 13) * dt; sq += sv * dt         # vertical squash
            drag = np.clip(-V(vel[i] @ V(rt[0], rt[2]), vel[i] @ V(fw[0], fw[2])) * .055, -.55, .55)
            wv += ((drag - sway) * 70 - wv * 9) * dt; sway += wv * dt
            if t < dt * 3:
                bend[:] = 0; sq = 0
            breathe = .012 * sin(t * 2.3 + w) * (1. + 1.2 * (film > 37))
            squash = np.clip(c['sq'][i] * (1 + np.clip(sq, -.16, .16)) + breathe, .56, 1.34)
            v_ = np.linalg.norm(vel[i]); hop += v_ * dt * pi / 1.25                       # rhythmic surge instead of footsteps
            surge = min(v_ * .02, .085) * (c['y'][i] < .06)
            squash = np.clip(squash * (1 + surge * sin(2 * hop)), .54, 1.36)
            y = base + c['gy'][i] + c['y'][i] - c['low'][i] + surge * .8 * sin(hop) ** 2
            C = V(pos[w][i, 0], y, pos[w][i, 1])
            cp, sp, cr, sr = cos(c['pitch'][i]), sin(c['pitch'][i]), cos(c['roll'][i]), sin(c['roll'][i])
            up0, f2 = V(0, 1, 0) * cp + fw * sp, fw * cp - V(0, 1, 0) * sp                  # lean forward
            up, r2 = up0 * cr + rt * sr, rt * cr - up0 * sr
            if c['wall'][i] > 0:                                                          # clinging to a facade: its normal (+z) becomes up
                k = c['wall'][i]; up = up * (1 - k) + V(0, 0, 1) * k; up /= np.linalg.norm(up)
                f2 = f2 * (1 - k) + V(0, 1, 0) * k; f2 -= up * (f2 @ up); f2 /= np.linalg.norm(f2); r2 = np.cross(up, f2)
            R = np.stack([r2, up, f2], 1)
            world = lambda v: V(*v) if isinstance(v, W) else C + R @ v
            U = out[i, w]
            U[0] = *C, squash * FLAT[w]
            U[1], U[2], U[3] = [*r2, np.clip(bend[0], -.5, .5)], [*up, np.clip(bend[1], -.5, .5)], [*f2, c['melt'][i]]
            sh = V(.36, -.10, .06) if w == 0 else V(.54, -.06, .06)
            reach = 0.
            for j, (hand, op) in enumerate((('hl', 'ol'), ('hr', 'or_'))):
                sgn = 1 if j == 0 else -1
                S0 = C + R @ (sh * V(sgn, 1, 1) * V(squash ** -.5, squash, 1))
                H = T[w].at(hand, t, world)
                E = joint(S0, H, *ARM, (rt * sgn * .75 - V(0, 1, 0) * .75 - fw * .35))
                a = 4 + 3 * j
                e = extension(w, j, film); root = C + (S0 - C) * .45
                H, E = root + (H - root) * e, root + (E - root) * e
                U[a], U[a + 1, :3], U[a + 2] = [*(root + (S0 - root) * e), e], E, [*H, c[op][i]]
                U[a + 1, 3] = c['sl' if j == 0 else 'sr'][i]          # hand sign
                reach = max(reach, np.linalg.norm(H - C) + .42)
            airborne = c['y'][i] > .06
            speed = np.linalg.norm(vel[i])
            for j, F in enumerate(feet):
                sgn = 1 if j == 0 else -1
                kick = c['kl' if j == 0 else 'kr'][i]
                ideal = pos[w][i] + V(rt[0], rt[2]) * stance * sgn + V(fw[0], fw[2]) * (.15 * sgn if w == 0 else .18 * sgn)
                other = feet[1 - j]
                if airborne:
                    loc = C + R @ V(stance * sgn * .9, -(base - .28) + .10 * j, -.10 - .16 * j)
                    q = 1 - exp(-dt * 26)
                    F['p'] = F['p'] + (V(loc[0], loc[2]) - F['p']) * max(q, min(1, speed * dt * 4)); F['y'] += (max(loc[1] - .06, 0) - F['y']) * q
                    F['pitch'] += (.55 - F['pitch']) * q; F['t'] = 9.; F['yaw'] = yaw[i]
                    if np.linalg.norm(F['p'] - ideal) > .5:
                        F['p'] = ideal + (F['p'] - ideal) * .5 / np.linalg.norm(F['p'] - ideal)
                else:
                    if F['t'] < F['d']:                                                   # swing phase
                        F['t'] += dt
                        u = min(F['t'] / F['d'], 1.); e = u * u * (3 - 2 * u)
                        F['b'] = ideal + vel[i] * F['d'] * .55
                        F['p'] = F['a'] + (F['b'] - F['a']) * e
                        F['y'] = sin(pi * u) * min(.05 + speed * .028, .24)
                        F['pitch'] = (.7 * sin(2 * pi * u)) * min(speed * .16, 1.)
                        F['yaw'] += (yaw[i] + .12 * sgn - F['yaw']) * .12
                    else:
                        F['y'] *= .80; F['pitch'] *= .85
                        off = np.linalg.norm(F['p'] - ideal)
                        if off > 3.: F['p'] = ideal.copy(); off = 0.
                        braking = la @ V(0, 1) * np.sign(vel[i] @ V(fw[0], fw[2]) + 1e-9) < -4 or vel[i] @ V(fw[0], fw[2]) < -1.2
                        limit = .17 + min(speed * .030, .20)
                        if braking and speed > 1.:                                        # skid: soles stay down and slide
                            F['p'] += vel[i] * dt * .96
                            limit = .42
                        if off > limit and (other['t'] >= other['d'] or off > .62):
                            F.update(a=F['p'].copy(), t=0., d=float(np.clip(.19 - speed * .012, .085, .19)))
                P = V(F['p'][0], F['y'], F['p'][1])
                if kick > 0:
                    P = P + (world(T[w].at('fl' if j == 0 else 'fr', t)) - P) * kick
                hip = C + R @ V(stance * sgn * .5, -.30, 0)
                K = (hip + P) / 2 + (rt * sgn * .10 - V(0, .16, 0)) * sin(pi * min(kick, 1))     # tentacle sags, then snaps straight
                a = 10 + 3 * j
                U[a], U[a + 1, :3], U[a + 2, :3] = [*hip, kick], K, P
                reach = max(reach, np.linalg.norm(P - C) * min(kick * 9, 1) + .36)
            drag_ = (feet[0]['p'] + feet[1]['p']) / 2 - pos[w][i]                          # the base trails behind the core
            drag_ *= min(1., .24 / (np.linalg.norm(drag_) + 1e-6))
            rest(U, w, max(c['y'][i] - c['low'][i], 0) + min(c['y'][i], .3) * .5, drag_, squash ** -.5, c['gy'][i])
            blink = exp(-((film * .37 + w * .4) % 1 - .5) ** 2 * 9000) * (film < 28) * (not 1.9 < film < 8.6) * (not 9 < film < 13.4) * (not 25.4 < film < 27)
            U[16] = max(c['lid'][i], blink), c['brow'][i], c['mouth'][i], c['lx'][i]
            blood = np.clip((film - 7.5) / 1.2, 0, 1) * .5 if w == 0 else 0       # grazes from the duel in the air
            U[17] = c['ly'][i], float(w == 0), c['glow'][i], blood * .95
            U[18, :3] = sway[0], 0, sway[1]
            U[19] = c['vio'][i] if w == 0 else c['hurt'][i], c['pull'][i], c['eyeball'][i], c['gy'][i]
            U[20, 0] = max(reach + .22, 1.42 if w == 0 else 1.34)
    return s, out


def joint(a, b, l1, l2, bend):
    """Two-bone IK with a little slime stretch when the target is out of reach."""
    d = b - a; L = np.linalg.norm(d) + 1e-9
    k = max(1., L / ((l1 + l2) * .995))
    l1, l2 = l1 * k, l2 * k
    u = d / L
    x = np.clip((l1 * l1 - l2 * l2 + L * L) / (2 * L), -l1, l1)
    h = (max(l1 * l1 - x * x, 0)) ** .5
    q = bend - u * (bend @ u); q /= np.linalg.norm(q) + 1e-9
    return a + u * x + q * h


_cache = None


def pose(s):
    global _cache
    if _cache is None:
        _cache = simulate()[1]
    x = min(max(s * RATE, 0), len(_cache) - 1.001)
    i = int(x); f = x - i
    a, b = _cache[i], _cache[i + 1]
    U = a + (b - a) * f
    U[0, 17, 1], U[1, 17, 1] = a[0, 17, 1], 0
    return U


if __name__ == '__main__':
    import time
    q = time.time(); s, o = simulate()
    print('story length %.2f s, %d samples, %.1f s to solve' % (s[-1], len(s), time.time() - q))
    assert np.isfinite(o).all()
    for t in (.5, 2.1, 3.5, 3.98, 5.5, 6.2, 8.8, 13., 18.4, 25.9, 27.2, 28.3, 31.5, 33.5, 39):
        u = o[int(warp(t) * RATE)]
        print(t, 'A', u[0, 0].round(2), 'B', u[1, 0].round(2), 'reach', u[:, 20, 0].round(2))
