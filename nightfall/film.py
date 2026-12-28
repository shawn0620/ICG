"""The 40-second film: camera rigs, energy, realms, destruction and the scene description consumed by engine.Renderer.
Cue times are film seconds. The finale (29-40) is written on its own clock c = FC(t); wc() turns such a cue into story time.
One function per travelling cause: front of the blue realm (realm_r), of the violet sphere (reach), of the last shock wave
(front). Materials, debris, light, camera and sound all read them, so nothing changes before its cause has arrived."""
from math import sin, cos, pi, exp, atan, degrees
import numpy as np
import acts, city, relics, titan
from acts import warp, V, BASE, N, FC
from rig import Rig, Curve

TEAL, EMBER = np.array([.12, 1.1, 1.35]), np.array([1.6, .48, .08])
BLUE, RED, VIOLET = np.array([.10, .55, 2.2]), np.array([2.4, .16, .08]), np.array([1.15, .22, 2.6])
U_ = lambda x: min(max(x, 0.), 1.)
sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(U_((t - a) / (b - a)))
mix = lambda a, b, u: a + (b - a) * u
unit = lambda v: np.asarray(v, 'f8') / max(np.linalg.norm(v), 1e-9)
mm = lambda f: 2 * degrees(atan(10.125 / f))                         # focal length on a 36 mm wide frame -> vertical angle
wc = lambda c: warp(N(c))
ip = lambda t, *k: float(np.interp(t, k[::2], k[1::2]))

# --- cues ----------------------------------------------------------------------------------------------------
T_HIT, T_MELT, T_WALL, T_AIR, T_CUT = 4.0, 5.30, 6.12, 6.51, 7.28
T_STILL, T_OPEN, T_FULL, T_RIFT, T_OUT, T_BREAK, T_SHARD, T_HEAL = 9.05, 9.98, 12.0, 13.95, 16.00, 16.62, 17.72, 17.0
T_FIST = 18.70
T_THROWN = ((18.86, V(10.1, 1.25, -21.8)), (19.00, V(17.5, 1.35, -21.8)), (19.09, V(24.5, 1.25, -21.8)), (19.155, V(29.88, 1.2, -21.8)))
T_POOL, T_ORB1, T_PULL, T_CRASH, T_ORB2, T_HOLD, T_CRUSH, T_GRAB, T_FREE, T_CORNER = 19.89, 23.20, 23.45, 23.70, 24.86, 25.04, 25.16, 25.55, 27.60, 28.20
T_JOIN, T_DARK, T_SPARK, T_FIRE, T_POV, T_BOOM = 31.25, 31.75, 31.75, 33.50, 34.50, 35.04      # finale clock
T_SOUND, T_ARRIVE = 35.56, 36.24                                     # light first, then sound, then the wave itself
T_FAR = 35.95                                                        # film clock again: a quarter second of untouched city before the light
REALM, REALM_R = V(0, 0, -14), 112.                                  # the blue realm's shell, in the same world as the street
ALTAR = V(0, 0, 40)
ORIGIN, DIR, SIDE = V(0, 0, -10), V(0, 0, 1), V(1, 0, 0)
BOOM, VANTAGE = V(0, 0, 128), V(250, 215, 1420)
ORBX = V(21, 17, -45)                                                # where the pulling sphere opens, inside a building


def body(t):
    P = acts.pose(warp(t))
    return P[0], P[1]


bc = lambda c: body(N(c))


def smooth_pos(t, w, width=.16):
    """Camera target: averaged so the lens glides instead of copying every hit."""
    return np.mean([acts.pose(warp(min(max(t + d, 0), 39.99)))[w, 0, :3] for d in np.linspace(-width, width, 5)], 0)


A_ = lambda t: body(t)[0][0, :3]
B_ = lambda t: body(t)[1][0, :3]
N0 = (.0, None)


# --- the two realms: closed volumes inside the street's own coordinates ---------------------------------------
def realm_r(t):
    """Radius of the liquid mirror that rewrites the city. It keeps running after the shell has stopped at REALM_R."""
    return ip(t, T_OPEN, 0., 10.30, 5., 10.70, 24., 11.10, 75., 11.5, 160., 12.4, 420.) if t >= T_OPEN else 0.


heal = lambda t: sm(T_HEAL, 18.05, t)                                 # how much of the city has condensed again
red_r = lambda t: ip(t, T_RIFT, 0., 14.15, 3., 14.6, 24., 15.1, 41., 16.0, 47., 16.6, 47., 17.35, 8., 17.6, 0.) if T_RIFT < t < 17.6 else 0.


def shard(t):
    """One piece of the sky, ten metres long, that the camera rides to the road: centre and rotation."""
    u = U_((t - 16.86) / (T_SHARD - 16.86)); p = V(mix(9, -2.6, u), 1.2 + 62 * (1 - u ** 1.7), mix(-2, -15.5, u))
    return p, city.rot(.4 + 2.2 * u, 1.25 - 1.3 * u + .25 * sin(u * 9), 2.6 * u)


def sphere(t):
    """The realm's shell as a mesh: seen whole from outside, then failing panel by panel."""
    if not T_OUT - .06 <= t < 19.4: return None
    return REALM, REALM_R, warp(T_BREAK)


# --- energy: the two spheres, their collapse into one drop, its flight ----------------------------------------
_rt, _rk = (33.50, 33.66, 33.80, 34.55, 34.80, 35.04), (0., 1., 10., 76., 108., 138.)
reach = lambda c: float(np.interp(c, _rt, _rk)) if c > 33.6 else 0.
arrive = lambda k: float(np.interp(k, _rk, _rt))
T_BOOM_F = N(T_BOOM)
front = lambda t: ip(t - T_BOOM_F, .08, 0., .30, 40., .60, 115., .90, 240., 1.15, 430., 1.35, 820., 1.50, 1420., 1.75, 2600., 3., 6000.) if t > T_BOOM_F else 0.          # slow while it is still climbing out of the streets
shell = lambda g: 5. + 600. * max(g, 0.) ** 1.35 / (max(g, 0.) ** 1.35 + .95)
ALONG = lambda k, side=0., y=0.: ORIGIN + DIR * k + SIDE * side + V(0, y, 0)


def tip(P, w, hand, out=.30):
    """Point just beyond a pseudopod's fingers."""
    a = 5 + 3 * hand; e, h = P[w, a, :3], P[w, a + 1, :3]
    return h + unit(h - e) * out


def core(c):
    """Centre of the violet drop (finale clock): between the palms, at the fingertips, then down to the avenue and along it."""
    P = acts.pose(wc(min(c, T_FIRE))); m = (P[0, 6, :3] + P[0, 9, :3]) / 2 + P[0, 3, :3] * .40 + V(0, mix(.10, -.04, sm(31.50, T_SPARK, c)), 0)
    p = mix(m, tip(P, 0, 1, .62), sm(33.05, 33.42, c))
    if c > T_FIRE: return p + V(0, 1.5, 38) * ((c - T_FIRE) / .26) ** 1.6 if c < 33.76 else ALONG(max(reach(c), 0), 0, 4.)
    return p


def charge(P, hand, c):
    """Where the blue (hand 1) or red (hand 0) sphere floats. Just before contact they shove each other away once, then give in."""
    h = P[0, 6 + 3 * hand, :3]; sg = 1 if hand == 0 else -1; k = sm(30.7, T_JOIN, c); push = .34 * exp(-((c - 31.02) / .085) ** 2)
    return mix(h + V(0, .38, 0) + P[0, 3, :3] * .10 + P[0, 1, :3] * .12 * sg, core(T_JOIN) + P[0, 1, :3] * .20 * sg, k) + P[0, 1, :3] * sg * push


FLAT, UPRIGHT = (V(1, 0, 0), V(0, 0, -1)), (V(1, 0, 0), V(0, 1, 0))


fused = lambda c: sm(T_JOIN + .06, T_SPARK - .06, c)                    # how much of the two has become the third


def orbs(t, c, P):
    """(centre, radius, kind, power, spin, shell[, axes]) for every body of energy alive. Nothing violet exists between T_FAR and the flash."""
    o = []; hand = lambda: tip(P, 0, 1, .42)
    if T_ORB1 - .55 < t < T_PULL + .75:                               # first pull: thrown past the guardian, opens inside the block and drags it there
        k = U_((t - T_ORB1) / (T_PULL - T_ORB1)); f = 1 - sm(T_PULL + .45, T_PULL + .75, t); o.append((mix(hand(), ORBX, k), (.24 * sm(T_ORB1 - .55, T_ORB1 - .05, t) + 2.6 * k ** 2) * f + .01, 0, 1.15, t * 9, 0.))
    if T_ORB2 - .16 < t < T_CRUSH + .12:                              # second pull: the hand simply closes around it
        k = U_((t - T_ORB2) / (T_HOLD - T_ORB2)); T = titan.pose(warp(t)); q = T[7, :3] * 6 + unit(T[7, :3] - T[6, :3]) * 2.6 if T is not None else ORBX; g = U_((t - T_CRUSH) / .12); sq = 1 - .55 * sm(T_HOLD, T_CRUSH, t)
        o.append((mix(hand(), q, k), (.24 * sm(T_ORB2 - .16, T_ORB2 - .03, t) + 1.9 * k ** 2) * sq + 5 * g, 0, 1.15 * (1 - g), t * (9 + 20 * k), 0.))
    if 26.95 < t < 27.62: g = sm(26.95, 27.25, t); [o.append((P[0, 0, :3] + P[0, 1, :3] * sg * .50 + P[0, 3, :3] * .52 + V(0, .06 * sin(t * 9), 0), .085 * g, k, 1., t * 9, 0.)) for sg, k in ((-1, 0), (1, 1))]      # the idea, in miniature
    if 28.34 < c < T_JOIN:
        w = 1 + .05 * sin(c * 23) + .16 * sm(30.8, T_JOIN, c) * sin(c * 71)
        for h, k, t0 in ((1, 0, 28.34), (0, 1, 28.64)):
            if c > t0: o.append((charge(P, h, c), .27 * sm(t0, t0 + .4, c) * w, k, 1., c * (7 + 5 * sm(30, 31, c)), 0.))
    elif T_JOIN <= c < T_DARK:
        e = (c - T_JOIN) / (T_DARK - T_JOIN); 
        # the two media wind round each other; violet grows out of the seam between them until nothing else is left, and the whole is pressed into a drop
        o.append((core(c), (.32 + .05 * sin(c * 57) * (1 - e) ** 2 + .07 * sin(pi * e)) * (1 - .78 * sm(.55, 1., e)), 2, mix(.95, .80, fused(c)) + .25 * sm(.8, 1., e), c * (14 + 8 * e), fused(c)))
        for t0 in (31.42, 31.60): g = (c - t0) / .26; (0 < g < 1) and o.append((core(c), .10 + .62 * g ** .7, 5, .40 * (1 - g) ** 1.5, 0., 0., UPRIGHT))
    if T_SPARK <= c < T_BOOM and t < T_FAR:
        k = reach(c); r = mix(.040, .33, sm(T_SPARK + .02, 32.95, c)) * (1 + .03 * sin(c * 31)) * mix(1, .62, sm(33.12, 33.46, c)) + 2.6 * sm(0, 14, k)      # swells in front of the chest, is pressed together, then let go
        if c > 32.55: o.append((V(0, P[0, 0, 1] + .8, P[0, 0, 2] - 8.), 3.9 * sm(32.55, 33.2, c) + .01, 4, 1.0 * sm(32.55, 33.1, c) * sm(33.75, 33.6, c), -c * 1.6, 0.))
        if c > T_FIRE and c < 33.72: r += 6.5 * ((c - T_FIRE) / .22) ** 2.2
        o.append((core(c), r, 3, 1.05, c * 9, mix(.35, 1., sm(T_FIRE - .5, T_FIRE, c)) * sm(32.1, 32.7, c)))
        if 33.8 < c: o += [(ALONG(reach(t0) - 1, 0, 4.), (1.4 + 3.4 * g ** .6), 5, .7 * (1 - g) ** 1.3, 0., 0., UPRIGHT) for t0 in (33.80 + i * .125 for i in range(9)) for g in ((c - t0) / .34,) if 0 < g < 1]
    return o


_az = Curve([(28.0, 222), (28.55, 262), (29.2, 330), (29.7, 385), (30.0, 414)])


def _rise(c):
    """Out from behind a neighbouring tower, around A's back and in: half a circle that ends level with the two suns."""
    a = float(_az(c)[0]) * pi / 180; u = (c - 28) / 2; r = float(Curve([(0, 21.), (.3, 15.), (.7, 8.4), (1, 6.3)])(u)[0]); h = float(Curve([(0, 3.4), (.45, 1.0), (.75, -.9), (1, .9)])(u)[0])
    p = smooth_pos(max(N(c), N(28.12)), 0, .1)
    return p + V(sin(a) * r, h, cos(a) * r), p + V(0, mix(-.6, .15, sm(0, .6, u)), 0), mix(mm(20), mm(24), u), mix(-.14, .05, u), N0


def _fuse(c):
    a = bc(30.5)[0][0, :3]; q = core(max(c, T_JOIN))
    eye = Curve([(30.0, 5.1, 1.05, 3.7), (30.45, 1.6, .55, 5.4), (31.0, .2, .35, 4.6), (31.25, .10, .32, 3.5), (31.45, .05, .31, 3.15), (31.75, .02, .28, 2.35)])(c) + a
    return eye, mix(a + V(0, .15, 0), q, sm(30.6, 31.2, c)), float(Curve([(30, 46), (30.5, 40), (31.2, 38), (31.75, 31)])(c)[0]), .25 * sm(31.2, 31.75, c), N0


_oa, _or, _oh = Curve([(31.75, -74), (32.3, -40), (32.9, 8), (33.12, 20), (33.40, 10), (33.76, 2)]), Curve([(31.75, 1.05), (32.3, 1.75), (32.9, 2.35), (33.12, 3.6), (33.40, 8.4), (33.52, 8.8), (33.62, 13.), (33.76, 23.)]), Curve([(31.75, .10), (32.3, .26), (32.9, -.12), (33.40, -1.3), (33.52, -1.2), (33.76, .5)])


def _orbit(c):
    """One take around the violet sphere: born beside the lens, it swells between lens and face, then the lens falls back until it is let go."""
    a = bc(min(c, 33.3))[0][0, :3]; q = core(min(c, 33.0)); k = sm(33.0, 33.4, c); o = mix(q, a, k); an = float(_oa(c)[0]) * pi / 180; r = float(_or(c)[0])
    return o + V(sin(an) * r, float(_oh(c)[0]), cos(an) * r), mix(mix(q, a + V(0, .05, .2), .42 * sm(31.9, 32.6, c)), a + V(0, .5, 0), k), float(Curve([(31.75, mm(50)), (32.4, mm(40)), (33.0, mm(32)), (33.4, mm(20)), (33.52, mm(21)), (33.76, 66)])(c)[0]), mix(-.10, .05, sm(31.75, 33.2, c)), N0


_px = Curve([(33.76, 2.6, 6.8, -9.5), (33.95, -2.6, 5.7, -7.6), (34.14, -5.3, 4.2, -.4), (34.30, -3.4, 2.7, 7.8), (34.42, -.6, 1.9, 12.6)])


def _chase(c):
    """The same sphere at full speed, one take: from behind it, round its side, to the road in front of it, and back between the two who are waiting for it."""
    z = ALONG(reach(c))[2]; x, y, d = _px(min(c, 34.42)); k = sm(34.38, 34.78, c)
    e = mix(V(x, y, z + d), V(.75, 1.05, 142.5 + 1.2 * sm(34.7, 35.04, c)), k)
    return e, V(mix(-.3, .3, k), mix(3.9, 4.3, k), min(z + mix(1.0, 0., sm(33.8, 34.1, c)), 118.)), mix(70, 56, k), .16 * sin((c - 33.76) * 8.) * (1 - k), N0


_far = Rig(eye=[(T_BOOM, *VANTAGE), (37.0, *(VANTAGE + V(-28, -14, -95)))], at=[(T_BOOM, 0, 150, 0), (37.0, 0, 205, 0)], fov=[(T_BOOM, mm(34)), (37.0, mm(31))])
_last = Rig(eye=[(37.0, 9.6, 3.1, 166.5), (40.0, 7.9, 3.5, 160.5)], at=[(37.0, 2.6, 7.0, 128), (40.0, 2.1, 7.2, 128)], fov=[(37.0, mm(62)), (40.0, mm(62))])      # from the ruins: whoever is still standing


_fold_rng = np.random.default_rng(8).normal(size=(40, 9, 5))


def folds(t, c):
    rows = []
    def tear(i, u, p, n, r, bend, glow):
        e = min(u * 7, 1.) * (1 - u) ** 1.2
        for q in _fold_rng[i % 40][:5]: rows.append([*(p + q[:3] * V(.5, .45, .5) * r), r * (.4 + .3 * abs(q[3])), *(n + .35 * V(*q[2:5])), 1.6 * bend * e, glow * e, (i * 9.1 + q[4] * 5) % 50])
    for i in range(5):
        u = (c - T_JOIN - .06 * i) / .24
        if 0 < u < 1: tear(20 + i, u, core(T_JOIN), V(0, 0, 1), .40, .06, .05)
    for i in range(7):
        t0 = 33.84 + .10 * i; u = (c - t0) / .22
        if 0 < u < 1 and c < T_POV: tear(i, u, ALONG(reach(t0) - 2, 0, 4.), SIDE, 2.4, .05, .02)
    return np.array(rows, 'f4').reshape(-1, 10)



# --- smoke columns, ash --------------------------------------------------------------------------------
_sm = np.random.default_rng(41).random((330, 6)); _snow = np.random.default_rng(42).random((900, 4))


def aftermath(c):
    """Standing smoke columns and violet ash that settles like snow."""
    if c < 36.99: return []
    t = c
    out = []; q = _sm; i = np.arange(len(q)) % 6
    cx, cz = np.array([-34, 38, 6, -58, 66, -10.])[i], np.array([150, 128, 196, 96, 178, 118.])[i]
    h = (q[:, 0] + (t - 37) * .022) % 1; y = 6 + 470 * h; w = 8 + 40 * h
    p = np.stack([cx + (q[:, 1] - .5) * w + 46 * h ** 1.5, y, cz + (q[:, 2] - .5) * w - 26 * h], 1)
    size = (12 + 40 * h) * (.7 + .6 * q[:, 3]); a = .46 * np.minimum(h * 9, 1) * (1 - h) ** .6
    if t >= 39.0: a = a * .55
    out.append(np.c_[p, size, np.tile((.30, .28, .31), (len(q), 1)) * (.7 + .5 * q[:, 4:5]), a, q[:, 4:6] * 3, np.zeros(len(q)), np.full(len(q), 2.)])
    q = _snow; far = np.arange(len(q)) % 3 == 0; box = np.where(far[:, None], (150, 260, 170), (24, 11, 74)); c = np.where(far[:, None], (0, 130, 100), (2, 5.5, 60))
    p = (q[:, :3] - .5) * box + c; p[:, 1] = (p[:, 1] - 1.1 * t * (1 + q[:, 3])) % box[:, 1]; p[:, 0] += .6 * np.sin(t * 1.3 + q[:, 3] * 40)
    out.append(np.c_[p, np.where(far, .42, .035) * (.6 + q[:, 3]), np.tile((1.9, .5, 3.6), (len(q), 1)), np.full(len(q), .9), np.zeros((len(q), 3)), np.zeros(len(q))])
    return out





# --- cameras: 18 mm for scale, 24 for speed, 35 for contact, 50 for faces, 85-100 for eyes and water ----------
RD = (0, 1, 0)
_dive = Rig(eye=[(0, 170, 600, 760), (.55, 128, 575, 690), (.95, 74, 470, 480), (1.25, 28, 335, 210), (1.50, 7.4, 226, 96), (1.80, 6.6, 126, 89), (2.10, 6.4, 50, 87), (2.32, 5.6, 14, 83),
                 (2.48, 3.6, 2.2, 73), (2.68, 1.6, .55, 42), (2.90, .29, .60, 8.5)],
            at=[(0, -60, 400, -300), (.45, -40, 300, -160), (.85, 6, 0, 20), (1.25, 9, 0, 78), (1.8, 9.6, 0, 70), (2.12, 9.0, 0, 62), (2.36, 4.5, 1.5, 36), (2.55, .4, 1.2, 0), (2.88, 0, 1.0, 0)],
            fov=[(0, 50), (.7, mm(18)), (1.5, 72), (2.3, 74), (2.9, 66)], roll=[(0, .05), (.6, .02), (1.3, -.18), (2.0, .10), (2.5, -.12), (2.88, 0)],
            up=[(0, *RD), (.40, *RD), (.9, 0, .15, -1), (2.05, 0, .15, -1), (2.42, *RD)])
dive_clock = lambda t: ip(t, 0., 0., .36, .58, 1.20, 1.50, 1.62, 2.06, 1.95, 2.36, 2.80, 2.90)
DROP = lambda t: V(0, ip(t, 2.70, .25, 2.86, .86, 3.985, 1.03), 0)
_ph, _rd = Curve([(2.80, 2), (3.05, -13), (3.5, 0), (3.985, 9)]), Curve([(2.80, 8.5), (2.93, 4.2), (3.10, 1.95), (3.985, 1.86)])


def _macro(t):
    """Crash from 18 mm across the junction to a 100 mm macro of one drop, then an orbit that never quite stops."""
    a = float(_ph(t)[0]) * pi / 180; r = float(_rd(t)[0]); d = DROP(t); k = sm(2.80, 3.06, t)
    e = d * k + V(0, .55, 0) * (1 - k) + V(sin(a) * r, .02 + .05 * sin((t - 3) * 1.4) * k, cos(a) * r)
    return e, mix(V(0, 1., 0), d, k), 2 * degrees(atan(mix(10.125 / 18, 10.125 / 100, sm(2.82, 3.12, t)))), .05 * (1 - k), (sm(3.0, 3.16, t) * 1., r)


_impact = Rig(eye=[(4.0, .05, 1.06, 1.42), (4.07, .05, 1.06, 1.38), (4.22, .9, 1.7, 5.2), (4.50, 4.6, 6.6, 17.5), (5.00, 6.4, 9.2, 23.5)], at=[(4.0, .02, 1.02, 0), (4.3, 0, 1.1, 0), (5.00, 0, 1.4, -1)], fov=[(4.0, mm(50)), (4.22, mm(26)), (4.5, mm(18)), (5.00, mm(18))], roll=[(4.0, 0), (4.4, -.07), (5.00, -.02)])
_melee = Rig(eye=[(5.00, .4, .8, 8.4), (5.30, -.6, 1.2, 5.6), (5.66, -.2, 1.2, 5.0), (5.92, .3, 1.2, 5.0), (6.12, -1.2, 1.7, 4.7), (6.34, -3.2, 2.1, 4.3), (6.55, -3.9, 2.3, 4.7), (6.97, -3.4, 1.2, 7.4)],
             at=[(5.00, 0, 1.1, -.6), (5.30, -.6, 1.0, -.5), (5.66, -.3, .95, -.3), (5.915, .8, 1.0, -.6), (6.03, -7, 3.6, -5.2), (6.12, -12.6, 5.7, -8.6), (6.33, -12.2, 6.9, -8.2), (6.50, -4.4, 8.0, -3.8), (6.62, -3.8, 8.0, -3.8), (6.97, -.3, 1.4, -1.6)],
             fov=[(5.00, mm(20)), (5.40, mm(28)), (5.9, mm(28)), (6.2, mm(23)), (6.97, mm(22))], roll=[(5.00, .04), (5.6, -.03), (6.1, -.10), (6.5, -.05), (6.97, 0)])
_sever = Rig(eye=[(6.97, 2.7, 1.7, 10.4), (7.29, 2.1, 1.9, 9.6), (7.6, 1.6, 2.7, 8.7), (8.00, 1.0, 3.6, 6.6)], at=[(6.97, .1, 1.0, 1), (7.26, .1, 1.2, 0), (7.44, .1, 3.6, -14), (7.66, -2.0, 14.0, -44), (8.00, -2.5, 15.5, -46)], fov=[(6.97, mm(28)), (7.29, mm(24)), (8.00, mm(24))], roll=[(6.97, .04), (7.29, -.05), (8.00, 0)])
_near = Rig(eye=[(8.00, 1.6, -.35, 4.8), (8.6, 1.0, -.35, 4.1), (9.25, .0, -.08, 3.2), (T_OPEN, -.22, .05, 2.45)], at=[(8.00, -.1, .34, 0), (9.25, -.04, .12, 0), (T_OPEN, -.08, .06, .2)], fov=[(8.00, mm(24)), (9.25, mm(36)), (T_OPEN, mm(40))], roll=[(8.00, .10), (8.8, .0)], anchor=lambda t: smooth_pos(t, 0, .05))
_swallow = Rig(eye=[(T_OPEN, *(A_(T_OPEN) + V(-.22, .05, 2.45))), (10.30, .0, 1.0, -26.9), (10.7, 1.0, 1.6, -22.5), (11.1, 2.6, 2.5, -10.), (11.5, 3.3, 2.9, 4.), (11.9, 3.1, 2.7, 11.5), (12.60, 2.5, 2.4, 13.4)],
               at=[(T_OPEN, *(A_(T_OPEN) + V(-.08, .06, .2))), (10.7, 0, 1.2, -30), (11.3, 0, 3.0, -30), (11.9, 0, 5.6, -30), (12.60, 0, 6.0, -30)], fov=[(T_OPEN, mm(40)), (10.6, mm(26)), (11.2, mm(20)), (12.60, mm(24))], roll=[(T_OPEN, .0), (11.0, -.05), (12.0, .0)], stop=False)
_defy = Rig(eye=[(12.60, -1.15, .16, -3.9), (13.30, -.55, .02, -3.2), (14.12, .20, -.05, -2.85)], at=[(12.60, 0, .05, 0), (14.12, 0, .06, 0)], fov=[(12.60, mm(45)), (14.12, mm(45))], roll=[(12.60, .11), (13.6, .0)], anchor=B_)
_rise_red = Rig(eye=[(14.12, -1.8, 1.3, -6.4), (14.6, -2.4, 1.6, -11.), (15.30, -2.9, 2.6, -16.5)], at=[(14.12, .3, 2.6, 6), (14.5, .3, 7., 34), (15.30, .2, 13.5, 40)], fov=[(14.12, mm(26)), (14.6, mm(20)), (15.30, mm(20))], roll=[(14.12, .04), (15.0, .0)])
_both = Rig(eye=[(15.30, 80, 13, -12), (15.62, 74, 17, -10), (15.88, 68, 34, 2), (16.02, 57, 84, 42), (16.14, 46, 128, 118), (16.34, 35, 162, 232), (16.62, 33, 168, 260)], at=[(15.30, 0, 15, 2), (15.88, 0, 17, 0), (16.1, 0, 30, -5), (16.62, 0, 44, -10)],
            fov=[(15.30, mm(18)), (15.9, mm(18)), (16.3, mm(20)), (16.62, mm(24))], roll=[(15.30, .02), (16.0, -.16), (16.4, .0)], stop=False)
_failing = Rig(eye=[(16.62, 6.2, 1.1, -7.0), (17.2, 5.8, 1.5, -7.6), (17.80, 5.2, 1.3, -8.6), (17.98, 5.0, 1.25, -9.4)], at=[(16.62, -2, 9.5, -38), (17.0, .5, 19, -27), (17.40, -.5, 15, -20), (17.66, -2.3, 3.4, -16), (17.80, -2.5, 1.5, -17.5), (17.98, -1.4, 1.2, -23.)], fov=[(16.62, mm(18)), (17.80, mm(22))], roll=[(16.62, -.06), (17.2, .03), (17.80, 0)])


HUB = V(.10, 1.0, -21.72)
_phi, _rad = Curve([(17.80, -79), (18.10, -70), (18.24, -52), (18.42, -6), (18.60, 40), (18.70, 58), (18.95, 63)]), Curve([(17.80, 5.6), (18.10, 4.9), (18.24, 3.2), (18.42, 2.75), (18.62, 2.7), (18.75, 3.4), (18.95, 3.7)])
_hgt, _aim = Curve([(17.80, .0), (18.10, .1), (18.26, -.30), (18.44, .10), (18.70, .30)]), Curve([(17.80, 0), (18.79, 0), (18.86, 1.05), (18.90, 1.0)])


def _bullet(t):
    """The lens keeps normal speed while the world runs at 5%: around the fist and between two hanging panes."""
    a = float(_phi(t)[0]) * pi / 180; r = float(_rad(t)[0]); e = HUB + V(sin(a) * r, float(_hgt(t)[0]), cos(a) * r); k = float(_aim(t)[0])
    P = body(t); c = mix((P[0][0, :3] + P[1][0, :3]) / 2, HUB + V(.12, 0, 0), sm(17.99, 18.14, t))          # both of them in frame while they close in
    return e, mix(c, V(11, 1.5, -22.2), k), mix(mix(mm(17), mm(24), sm(17.85, 18.12, t)), mm(28), sm(18.2, 18.6, t)), .10 * sin((t - 18.1) * 5) + .14 * sm(18.78, 18.86, t), N0


_walls = Rig(eye=[(19.00, 27.6, 1.0, -24.9), (19.16, 27.2, .95, -24.7), (19.5, 26.5, 1.25, -24.3), (T_POOL, 25.7, .85, -23.6)], at=[(19.00, 13, 1.4, -21.8), (19.05, 20, 1.3, -21.8), (19.17, 29.0, 1.1, -21.6), (19.5, 28.3, .65, -21.6), (T_POOL, 27.4, .80, -21.75)], fov=[(19.00, mm(20)), (19.5, mm(28)), (T_POOL, mm(38))], roll=[(19.00, -.08), (19.15, .08), (19.5, .0)])
_summon = Rig(eye=[(T_POOL, -3.4, .42, 13.4), (20.3, -3.3, .52, 12.9), (21.2, -4.2, .50, 14.8), (22.2, -4.6, .45, 18.6), (23.0, -4.7, .42, 21.)], at=[(T_POOL, 1.2, .8, -1.0), (20.12, 1.4, 4.2, 1.6), (20.28, 1.3, 2.4, 2.8), (20.6, 1.0, 4.5, -3), (20.98, .3, 9., -10), (21.26, .3, 6., -10), (21.6, 0, 9., -10), (22.5, 0, 18.5, -9.5), (23.0, 0, 19.5, -9.5)],
              fov=[(T_POOL, mm(24)), (21.0, mm(20)), (23.0, mm(22))], roll=[(T_POOL, .03), (20.3, -.04), (21.2, .02), (22.6, 0)])      # hand, soles, trunk, wheel: one retreating take from behind A
_drag = Rig(eye=[(23.00, -4.9, 1.45, 8.9), (23.30, -4.7, 1.6, 8.5), (23.60, -5.4, 2.6, 7.4), (24.06, -6.2, 4.4, 2.6)], at=[(23.00, -1.2, 5.6, -4), (23.30, -.2, 7.5, -8), (23.52, 1.5, 10., -16), (23.80, 6.5, 12, -32), (24.06, 8., 10.5, -37)], fov=[(23.00, mm(24)), (24.06, mm(26))], roll=[(23.00, .05), (23.6, -.05), (24.06, .02)])


def _tick(t):
    """The wheel moves one tooth; the lens falls from it to the eyes underneath."""
    T = titan.pose(warp(t)) * 6.; w = T[2, :3] + T[18, :3] / 6 * 1.5 + V(0, 5.8, 0); k = sm(24.42, 24.66, t); u = sm(24.06, 24.4, t)
    a = mix(w, T[2, :3] + V(0, .3, 0), k); f = unit(T[3, :3])
    return a + f * mix(15.5, 11.5, k) + V(mix(-7, -4.6, u), mix(-3.2, .6, k), 2), a, mix(mm(35), mm(60), k), mix(.14, -.04, u), N0


_lunge = Rig(eye=[(24.76, -6.2, 1.25, 8.8), (25.10, -5.9, 1.4, 8.4), (25.40, -5.5, 1.0, 9.6), (25.66, -5.3, 1.3, 10.4)], at=[(24.76, .8, 6.8, -16), (25.05, 3.2, 8.2, -30), (25.26, 3.0, 7.6, -24), (25.46, -.6, 5.6, -5), (25.58, -2.6, 2.4, 3.4), (25.66, -2.6, 2.6, 3.0)], fov=[(24.76, mm(24)), (25.06, mm(30)), (25.4, mm(20)), (25.66, mm(20))], roll=[(24.76, -.05), (25.55, .08), (25.66, .06)])


def _grab(t):
    """The second pull, the wheel's answer and the hand: the lens stays beside A until A is lifted out of the frame's floor."""
    p, q, f, r, _ = _lunge(min(t, 25.66))[:5]; k = sm(25.58, 25.86, t)
    if k <= 0: return p, q, f, r, N0
    a = smooth_pos(t, 0, .04); u = sm(25.66, 26.2, t); return mix(p, a + V(mix(-3.5, -5.5, u), mix(3.2, 2.6, u), mix(8.5, 13.5, u)), k), mix(q, a + V(0, .2, 0), k), mix(f, mm(24), k), mix(r, .03, k), N0


def _held(t):
    """Shock turning into a decision, without looking away."""
    U = body(t)[0]; a, f, r = smooth_pos(t, 0, .03), U[3, :3], U[1, :3]; u = sm(26.2, 27.5, t)
    return a + f * mix(3.3, 2.3, u) + r * mix(.38, -.28, u) + V(0, mix(.30, .10, u), 0), a + V(0, .07, 0), mm(50), mix(.12, -.05, u), N0, tuple(U[2, :3])                # upright to the face, not to the horizon


_long = Rig(eye=[(27.58, -6.5, 24.5, 11.), (27.72, -15.0, 25.0, 6.5), (27.88, -21.5, 24.0, -3.4), (28.10, -20.6, 34.0, -4.0), (28.40, -21.0, 50.5, -4.2), (28.60, -20.0, 59.5, -2.2), (28.80, -14.5, 73.5, 1.5), (29.0, -8.0, 88., -8.)],
            at=[(27.58, 1.0, .8, 0), (27.88, .2, 2.0, 0), (28.1, 0, 3.2, 0), (28.5, 0, 2.4, 0), (29.0, 0, .5, 0)], fov=[(27.58, mm(24)), (27.9, mm(18)), (28.5, mm(18)), (29.0, mm(24))], anchor_at=lambda t: smooth_pos(min(t, 28.93), 0, .05), anchor=None,
            up=[(27.66, 0, 1, 0), (27.90, -.25, .55, .8), (28.12, 0, .15, 1), (28.42, .5, .1, .9), (28.62, .8, .5, .3), (28.82, .2, 1, 0), (29.0, 0, 1, 0)])


def _front_shots():
    return [(0, 2.80, lambda t: _dive(dive_clock(t))), (2.80, T_HIT, _macro), (T_HIT, 5.00, _impact), (5.00, 6.97, _melee), (6.97, 8.00, _sever), (8.00, T_OPEN, _near), (T_OPEN, 12.60, _swallow), (12.60, 14.12, _defy), (14.12, 15.30, _rise_red), (15.30, 16.62, _both),
            (16.62, 17.98, _failing), (17.98, 19.00, _bullet), (19.00, T_POOL, _walls), (T_POOL, 23.00, _summon), (23.00, 24.06, _drag), (24.06, 24.76, _tick), (24.76, 26.2, _grab), (26.2, 27.58, _held), (27.58, 29.0, _long)]


fin = lambda f: lambda t: f(min(FC(t), 35.0399) if t < T_BOOM_F else FC(t))
SHOTS = _front_shots() + [(N(28.0), N(30.0), fin(_rise)), (N(30.0), N(T_SPARK), fin(_fuse)), (N(T_SPARK), N(33.76), fin(_orbit)), (N(33.76), T_FAR, fin(_chase)), (T_FAR, N(37.0), lambda t: _far(max(FC(t), T_BOOM))), (N(37.0), 40.01, fin(_last))]
SEAMLESS = (2.80, T_OPEN, N(30.0))                                    # the lens is in the same place on both sides of these
# contact, camera kick, impact-frame style (1 = two flat frames, 4 = drawn frames, 5 = silhouette, inverse with speed lines, white core)
HITS = [(T_HIT, 2.2, 5), (5.90, 1.2, 0), (T_WALL, 1.5, 0), (T_AIR, 1.4, 1), (6.98, .8, 0), (T_CUT, .9, 0), (16.45, .5, 0), (T_SHARD, 1.0, 0), (T_FIST, 1.8, 4), (18.86, .8, 0), (19.00, .8, 0), (19.09, .9, 0), (19.155, 1.5, 0), (titan.SLAM, 2.0, 0), (titan.LAND, 2.2, 0),
        (T_PULL, .7, 0), (T_CRASH, 1.8, 0), (24.15, .5, 0), (T_CRUSH, 1.1, 0), (T_GRAB, 1.8, 0), (T_FREE, 1.3, 1), (T_CORNER, 1.0, 0), (N(T_JOIN), .5, 0), (N(T_FIRE), 2.2, 0), (N(34.28), .8, 0), (N(T_ARRIVE), 3.0, 0)]
HANDHELD = {_melee: .5, _walls: .7, _drag: .6}                         # only where somebody would be running with the camera


def camera(t, ref=None):
    for a, b, f in SHOTS:                                            # sub-frames never blend across a cut
        if a <= (t if ref is None else ref) < b: break
    t = min(max(t, a), b - 1e-4)
    eye, at, fov, roll, dof, *up = f(t)
    s = warp(t); d_ = np.linalg.norm(at - eye); hh = HANDHELD.get(f, 0.)
    if hh: at = at + V(sin(t * 7.1) + .5 * sin(t * 13.3 + 1), .8 * sin(t * 8.7 + 2), 0) * .0045 * hh * min(d_, 14); roll += .006 * hh * sin(t * 6.3)
    for h, k, _ in HITS:
        d = min(s - warp(h), t - h) if h not in (T_FIST, T_HIT) else t - h
        if 0 <= d < .9 and h >= a - .02 and k:
            arr = h == N(T_ARRIVE); e = k * exp(-d * 9.) * min(d_, 16) * .009
            if arr: e = k * exp(-d * 3.6) * d_ * .0042
            at = at + V(sin(d * 74.) * .7, cos(d * 61.), 0) * e; roll += .008 * k * exp(-d * 9.) * sin(d * 66.)
    if N(33.76) < t < N(34.5): at = at + V(0, sin(t * 97) * .05, cos(t * 83) * .05)
    return eye, at, fov, roll, dof, up[0] if up else (0, 1, 0)


# --- cuts: thin blades of light that exist for a few frames ---------------------------------------------------
def blades():
    r = np.random.default_rng(5); L = []                             # start, life, centre, half vector, width, velocity, on the shell
    for i in range(6): L.append((T_CUT + .008 * i, .30, V((-1) ** i * 1.2 * i / 3, 1.0 + .9 * i, 3.0), V(4.5 + 1.4 * i, (-1) ** i * (.25 + .25 * i), .2), .035 + .012 * i, V(0, 12 * i, -420), False))
    for i in range(26):                                              # each facade shows where it was opened
        z = -30 - 3.2 * i; sd = -1 if i % 3 else 1; L.append((T_CUT + .02 + (5 - z) / 420, .10, V(sd * 9.9, 17 + 3 * sin(i * 1.7), z), V(0, -.35 * 2.4, 2.4), .05, V(0, 0, 0), False))
    for i in range(150):                                             # from outside, everything converges on the shell
        t = 15.98 + .62 * (i / 150) ** .8; d = unit(V(r.normal(0, .7), abs(r.normal(.6, .4)), abs(r.normal(.8, .4)))); k = unit(np.cross(d, r.normal(size=3)))
        L.append((t, .07, d, k * r.uniform(.12, .42), r.uniform(.004, .009), V(0, 0, 0), True))
    return L


BLADES = blades()


def slashes(t):
    rows = []; D = sphere(t)
    for t0, d, c, h, w, v, far in BLADES:
        u = (t - t0) / d
        if 0 < u < 1:
            if far:
                if D is None or t > 16.62: continue
                c, h, w = D[0] + c * D[1] * 1.02, h * D[1], w * D[1]
            col = (3.4, .75, .55) if far else (3.4, 2.4, 2.2)
            rows.append([*(c + v * (t - t0) + h * (u - .5) * .3), w * (1 - .6 * u), *col, min(1, (1 - u) * 1.6), *(h * min(1, .35 + u * 2.2)), 4])
    if t < 1.35:                                                     # seen from the sky: two streaks closing on one junction
        P = body(t)
        for w, col in ((0, (.35, 2.4, 4.2)), (1, (4.4, .9, .35))):
            c = P[w][0, :3]; sg = -1 if w == 0 else 1; k = sm(1.35, .9, t)
            for j, (L_, a) in enumerate(((60, .35), (34, .7), (14, 1.))): rows.append([c[0] + sg * L_, 3.5, 0, 3.4 - .8 * j, *(np.array(col) * (1 + j)), a * k, sg * L_, 0, 0, 4])
    return np.array(rows, 'f4').reshape(-1, 12)


# --- debris (geometry shader 1): everything breaks because something touched it -------------------------------
def debris():
    d = city.Debris(); r = d.rng
    glass, conc, tar, soil = (.4, .5, .55), (.12, .118, .115), (.050, .052, .058), (.105, .092, .078)
    def chunk(c, q, t, thick, push, centre, col=conc, glow=0., spread=1., kind=1):
        """An irregular convex-ish flake; long and pointed when it is glass."""
        c = np.asarray(c, 'f8'); a = r.uniform(0, 6.28); ax, ay = unit(r.normal(size=3)), unit(r.normal(size=3)); sl = r.uniform(1.6, 3.2) if kind == 0 else r.uniform(.8, 1.5)
        d.tri([c + q * (ax * cos(a + k * 2.09 + r.normal(0, .3)) * sl + ay * sin(a + k * 2.09)) * r.uniform(.6, 1.15) for k in range(3)], t, kind, thick, push, centre, col, glow, spread)
    def scatter(c, n, t, push, centre, box, col=conc, sizes=((.62, .20), (.9, .08), (1., .03)), spread=1.4, kind=1, late=0.):
        """Three scales at once: slabs, chunks, grit."""
        for _ in range(n):
            u = r.random(); q = next(s for p_, s in ((.08, sizes[0][0]), (.40, sizes[1][1] * 2.4), (1.1, sizes[2][1] * 2.2)) if u < p_) * r.uniform(.6, 1.3)
            chunk(np.asarray(c) + r.normal(size=3) * box, q, t + r.uniform(0, late), min(q * r.uniform(.22, .5), .2), np.asarray(push) * (1.25 - .5 * min(q, 1)), centre, col, 0., spread, kind)
    # the two charges tear the road
    for sg in (-1, 1):
        for i, t in enumerate((.92, 1.47, 2.0, 2.39)): d.ground(sg * (226, 166, 106, 57)[i], 0, 1.6, warp(t), 5., n=8, thick=.05, glow=0., push=(-sg * -5, 0, 0))
        for i in range(60): x = sg * r.uniform(8, 60); chunk((x, .05, r.normal(0, 1.2)), r.uniform(.02, .10), warp(2.42 + .3 * (1 - abs(x) / 60)), .03, V(-sg * 5, 4, 0), (x, -.5, 0), tar)
    # 4.0: asphalt, sub-base, then the kerbs
    d.ground(0, 0, 6.2, warp(T_HIT), 8., n=26, thick=.07, glow=0., delay=.022, col=tar); d.ground(0, 0, 3.4, warp(T_HIT) + .02, 10., n=17, thick=.11, glow=0., delay=.02, col=soil)
    for i in range(30): a = i / 30 * 2 * pi; c = V(cos(a), .1, sin(a)) * r.uniform(4.4, 6.6); chunk(c, r.uniform(.35, .8), warp(T_HIT) + .05, .14, V(0, 5.5, 0) + c * .5, V(0, -1, 0), tar, 0., .7)
    for i in range(260):                                             # windows, near to far
        ax = r.integers(4); u = r.uniform(10.5, 58); p = [V(9.9, 0, u), V(-9.9, 0, -u), V(u, 0, -9.9), V(-u, 0, 9.9)][ax] * (1, 1, 1 if r.random() < .5 else -1); p[1] = 6 + 3.5 * r.integers(0, 6)
        for _ in range(3): chunk(p + r.normal(size=3) * (.5, .7, .5), r.uniform(.10, .42), warp(T_HIT) + np.hypot(p[0], p[2]) / 95, .005, -unit(p * (1, 0, 1)) * 3 + V(0, 1, 0), p * 1.04, glass, 0., 1., 0)
    d.ground(1.6, -.1, 1.2, warp(5.90), 4., n=8, thick=.045, glow=0., col=tar)
    scatter((-14, 6, -9.8), 210, warp(T_WALL), (0, 2, 11), (-14, 6, -11), (.9, .9, .1)); d.sheet(V(-16, 4.2, -9.9), V(4, 0, 0), V(0, 3.6, 0), 12, 11, warp(T_WALL), 0, .006, V(0, 1.5, 9), V(-14, 6, -11), glass, spread=1.5)
    d.ground(.3, -7.5, 1.7, warp(6.92), 4.4, n=9, thick=.05, glow=0., col=tar); d.ground(0, 5., 1.7, warp(6.94), 4.4, n=9, thick=.05, glow=0., col=tar)
    # 7.3: a row of buildings opened along one line
    for k in range(34): z = 3 - 2.6 * k; d.ground(1.0 * sin(k * .8), z, .7, warp(T_CUT + (5 - z) / 420), 5., n=5, thick=.05, glow=0., col=tar, push=(0, 0, -5))
    for (i, k), (j, h, a, b) in city.CUTS.items():
        if j == 0: continue
        for _ in range(150):
            z = k * 20 + r.uniform(-10, 10); q = r.choice((.06, .14, .3, .75), p=(.4, .3, .22, .08)) * r.uniform(.7, 1.3); chunk((i * 9.9 - i * 10 + np.sign(i) * 10, h + b * (z - k * 20) - a * np.sign(i) * 10 + r.normal(0, .35), z), q, sever_story(j) + .06 + r.uniform(0, .5), min(q * .4, .2), V(-np.sign(i) * 4, .8, 0), V(np.sign(i) * 11, h, z), spread=.8)
    for k in range(20): d.ground(.1 * sin(k), -11 - .9 * k, .55, warp(7.72 + .036 * k), 2.6, n=4, thick=.04, glow=0., col=tar, push=(0, 0, -5))
    # 17.7: the piece of sky lands
    d.ground(-2.6, -15.5, 2.2, warp(T_SHARD), 3.2, n=11, thick=.04, glow=0., col=tar)
    # frozen in the air around the fist: two large panes with a gap between them, and a cloud of splinters
    for R, y in ((1.86, 1.02), (3.66, 1.10)):
        a = 6 * pi / 180; c = HUB + V(sin(a) * R, y - 1. + .05, cos(a) * R); e1, e2 = V(sin(a), 0, cos(a)) * .56, V(.10, .74, .05)
        for tri in ((c - e1 - e2, c + e1 * .8 - e2 * .8, c + e1 * .5 + e2), (c - e1 - e2, c + e1 * .5 + e2, c - e1 * 1.1 + e2 * .6)): d.rows += [np.r_[q, warp(18.10), 0, 3.3, .008, .15, .35, .1, .4, .5, .55, 0] for q in tri]
    for i in range(330):
        a, R = r.uniform(-2.3, 2.6), r.uniform(1.0, 5.2); c = HUB + V(sin(a) * R, r.uniform(-.85, 2.0), cos(a) * R)
        if abs(R - 2.75) < .34 and c[1] > .3: continue
        chunk(c, r.uniform(.02, .09), warp(18.06) + r.uniform(0, .03), .005, V(-1.2, 1.4, .6), HUB, glass, 0., .8, 0)
    for i in range(110): a, R = r.uniform(0, 6.28), r.uniform(.9, 3.6); c = HUB + V(sin(a) * R, r.uniform(-.95, .5), cos(a) * R); chunk(c, r.uniform(.02, .08), warp(18.07), .03, V(0, 2.4, 0), HUB - V(0, 1., 0), tar, 0., .6)
    d.ground(-.4, -21.7, 1.7, warp(18.10), 2.4, n=10, thick=.05, glow=0., col=tar); d.ground(.4, -21.7, 2.2, warp(T_FIST), 5.5, n=13, thick=.06, glow=0., push=(3, 0, 0), col=tar)
    for k in range(14): d.ground(1.6 + k * .62, -21.8, .5, warp(18.72 + .01 * k), 3., n=4, thick=.05, glow=0., push=(4, 0, 0), col=tar)
    for (t, c), th in zip(T_THROWN, (.09, .07, .07, .08)):           # three walls and the one that holds
        d.sheet(c + V(0, -1.2, -1.5), V(0, 0, 3.), V(0, 2.8, 0), 12, 11, warp(t), 1, th, V(13, 2.2, 0) if c[0] < 20 else V(6, 1.4, 5) if c[0] < 29 else V(-1.5, .8, 3.5), c - V(.8, 0, 0), (.19, .18, .165), 0., 1.6); scatter(c, 70, warp(t), (11, 3, 0) if c[0] < 20 else (5, 2, 5) if c[0] < 29 else (-1.5, 1.5, 3.5), c - V(.6, 0, 0), (.1, .7, .7), sizes=((.62, .20), (.9, .08), (1., .03)) if c[0] < 20 else ((.16, .12), (.9, .045), (1., .02)), spread=2.)
    # the hand, then the soles
    H = V(1.9, 0, 3.7)
    for c, R, t in ((H, 3.9, titan.SLAM), (V(3.7, 0, -9.2), 3.3, titan.LAND), (V(-3.7, 0, -11.6), 3.3, titan.LAND + .02)):
        d.ground(c[0], c[2], R, warp(t), 6.5, n=20, thick=.10, glow=0., delay=.03, col=tar)
        for i in range(26): a = i / 26 * 2 * pi; q = c + V(cos(a), .1, sin(a)) * r.uniform(R * .85, R * 1.3); chunk(q, r.uniform(.3, .6), warp(t) + .03, .16, V(0, 5, 0), c - V(0, 1, 0), tar, 0., .8)
    # dragged through a building: glass skin, floor slabs, dust
    for i in range(330):
        c = V(9.9 + abs(r.normal(0, 1.6)), r.uniform(4, 25), r.uniform(-47, -29)); q = r.choice((.12, .3, .8, 1.6), p=(.4, .32, .2, .08)) * r.uniform(.6, 1.2); chunk(c, q, warp(T_CRASH) + r.uniform(0, .22), min(.3 * q, .22), V(-9, 4, 5), c + V(3, -1, -2), conc if r.random() < .7 else (.20, .17, .14), 0., 2.4)
    for i in range(210): c = V(9.8, r.uniform(4, 27), r.uniform(-48, -28)); chunk(c, r.uniform(.12, .6), warp(T_CRASH - .02) + r.uniform(0, .12), .006, V(-8, 3, 4), c + V(1.5, 0, 0), glass, 0., 2., 0)
    for k in range(16): d.ground(*((3.4 if k % 2 else 11.8), -34 + 2.1 * k), 1.5, warp(25.26 + .015 * k), 5., n=6, thick=.10, glow=0., push=(-1, 0, 6), col=tar)          # it comes back down the avenue
    d.ground(-3., 5.2, 2.6, warp(T_GRAB), 6., n=14, thick=.08, glow=0., col=tar)
    for i in range(380):                                             # the corner of the tower, sliced by the blade
        y = r.uniform(24, 62); x = -10 - (y - 30) / 2.6 if y > 30 else -10; c = V(min(x, -10), y, -10 - r.uniform(0, 5) * (r.random() < .5)); q = r.choice((.12, .35, .9), p=(.5, .35, .15)); chunk(c, q, warp(T_CORNER) + r.uniform(0, .40), min(q * .35, .2), V(4, 1.5, 6), c - V(0, 0, .8), spread=1.4)
    for i in range(12):                                              # A's steps up the wall
        u = (i + .5) / 12; c = V(-22, 27 + 34 * u ** 1.1, -9.95)
        for _ in range(9): chunk(c + r.normal(size=3) * (.5, .3, .02), r.uniform(.04, .14), warp(27.86 + .72 * u), .02, V(0, -3., 4.), c - V(0, 0, .5), glass if _ % 2 else conc, 0., 1.2, 0 if _ % 2 else 1)
    # ---- violet corridor: road first, then facades, each a breath after the sphere has passed
    for k in np.arange(4, 134, 1.7):
        t = arrive(k)
        for sd in (-1, 1):
            p = ALONG(k + r.uniform(-.5, .5), sd * r.uniform(1.4, 4.6)); d.ground(p[0], p[2], 1.35, wc(t + .015), 7.5, n=4, thick=.16, glow=-1., push=SIDE * sd * 6 + DIR * 9, col=tar)
            for _ in range(8): p = ALONG(k + r.uniform(-1, 1), sd * 9.9, r.uniform(1, 13)); q = r.uniform(.12, .85); chunk(p, q, wc(t + .05) + r.uniform(0, .06), q * .25, V(-sd * 7., 3.5, 14), p + V(sd * .8, 0, -1.5), (.13, .128, .13), -.8 if r.random() < .3 else 0., 2.)
            for _ in range(5): p = ALONG(k + r.uniform(-1, 1), sd * 9.8, r.uniform(2, 15)); chunk(p, r.uniform(.1, .5), wc(t + .03), .006, V(-sd * 9., 3, 10), p + V(sd, 0, 0), glass, 0., 2., 0)
    for i in range(150): c = V(r.uniform(-9.5, 9.5), r.uniform(8.6, 11), 62 + r.uniform(-5, 5)); chunk(c, r.uniform(.2, 1.), wc(arrive(72)) + .03 + r.uniform(0, .08), .22, V(0, 6, 15), c - V(0, 2, 2), (.15, .15, .155), -.6 if r.random() < .3 else 0., 2.)
    return d.array()


sever_t = lambda j: T_CORNER if j == 0 else T_CUT + .02 + (5 + 20 * abs({v[0]: k[1] for k, v in city.CUTS.items()}[j])) / 420
sever_story = lambda j: warp(sever_t(j))


def pane_rows():
    """Whole panes, drawn until their bay is broken."""
    out = []
    for i, (x0, x1) in enumerate(city.PANES):
        a, b, c, e = V(x0, .05, -10), V(x1, .05, -10), V(x1, 4.7, -10), V(x0, 4.7, -10)
        for tri in ((a, b, c), (a, c, e)):
            for q in tri: out.append(np.r_[q, 0, 0, i, .004, 0, 0, 0, .4, .5, .55, 0])
    return np.array(out, 'f4').reshape(5, 6, 14)


# --- particles (geometry shader 3) ----------------------------------------------------------------------------
_rng = np.random.default_rng(12)


class Burst:
    """Closed-form particle burst: position is a function of age, so any sub-frame can be evaluated."""
    def __init__(self, film, pos, n, kind, speed, life, size, col, alpha, up=0., grow=0., drag=2.5, grav=0., box=.15, dirn=None, ring=False, rate=0., story=None):
        r = _rng
        self.t0 = (warp(film) if story is None else story) + (r.uniform(0, rate, n) if rate else 0.)
        a = r.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]
        if ring:
            h = r.uniform(0, 2 * pi, n); a = np.stack([np.cos(h), r.uniform(0, .22, n), np.sin(h)], 1)
        if dirn is not None:
            a = a * .45 + np.asarray(dirn)
        else:
            a[:, 1] = np.abs(a[:, 1]) if not ring else a[:, 1]
        self.v = a * speed * r.uniform(.35, 1.15, (n, 1)) + [0, up, 0]
        self.p = np.asarray(pos) + r.normal(0, box, (n, 3)) * [1, .5, 1]
        self.p[:, 1] = np.maximum(self.p[:, 1], .05)
        self.n, self.kind, self.life, self.grow, self.drag, self.grav = n, kind, life * r.uniform(.6, 1.2, n), grow, drag, grav
        self.size = size * r.uniform(.6, 1.35, n)
        self.col = np.asarray(col) * r.uniform(.75, 1.15, (n, 1)); self.a = alpha

    def rows(self, s):
        g = s - self.t0
        g = np.broadcast_to(g, (self.n,))
        on = (g > 0) & (g < self.life)
        if not on.any():
            return None
        g = g[on][:, None]
        k = np.exp(-self.drag * g)
        p = self.p[on] + self.v[on] * (1 - k) / self.drag - np.array([0, .5 * self.grav, 0]) * g * g
        v = self.v[on] * k - np.array([0, self.grav, 0]) * g
        if self.kind == 1:
            p[:, 1] = np.abs(p[:, 1]) * np.where(p[:, 1] < 0, .3, 1)
        u = g[:, 0] / self.life[on]
        a = self.a * (np.minimum(u * 9, 1) if self.kind == 2 else 1) * (1 - u) ** (1.4 if self.kind == 2 else .8)
        size = self.size[on] * (1 + self.grow * (1 - np.exp(-3 * u)))
        return np.c_[p, size, self.col[on], a, v, np.full(len(p), self.kind)]


GRIT, EMB, CY, VIO = (.42, .41, .40), (5., 1.5, .22), (.5, 3.6, 4.4), (3.4, .8, 6.5)
CYG, REG = (.13, .50, .68), (.76, .19, .125)                     # torn gel: kind 5



_papers = dict(p=_rng.uniform([-14, .05, -6], [16, 1.9, 13], (46, 3)), r=_rng.uniform(0, 6.28, (46, 2)), w=_rng.uniform(1., 3., 46))


def papers(t, s):
    p, w = _papers['p'], _papers['w']
    x = p[:, 0] + 1.35 * s + .5 * np.sin(s * w + p[:, 2])
    x = (x + 15) % 32 - 15
    y = .04 + np.abs(p[:, 1] * (.5 + .5 * np.sin(s * .8 * w + p[:, 0])))
    size = np.where(np.arange(46) % 3 == 0, .10, .045)
    far = (np.abs(p[:, 2]) < 1.6) & (t > 5)                          # keep the duel line clean
    return np.c_[x, y, p[:, 2], np.where(far, 0, size), np.tile((.62, .60, .56), (46, 1)), np.ones(46), _papers['r'][:, 0] + s * w, _papers['r'][:, 1] + s * w * .7, p[:, 0], np.full(46, 3.)]



_mote = np.random.default_rng(71).random((760, 5))


def motes(t, eye, fw):
    """Specks near the lens. In the realm they are the parallax that turns a sky into a space; around A they obey the two spheres."""
    out = []; k = sm(11.2, 12.2, t) * sm(17.6, 17.1, t); c = FC(t)
    if k > 0:
        q = _mote; B = V(46, 30, 46); p = q[:, :3] * B + V(.25, .18, -.2) * t * (1 + q[:, 3:4]); o = eye + fw * 14; p = (p - o + B / 2) % B - B / 2 + o; d = np.linalg.norm(p - eye, axis=1); ok = (p[:, 1] > .05) & (d > 1.2); n = len(q)
        red = np.clip((p[:, 2] + 12) / 10, 0, 1) * (red_r(t) > 20); col = (1 - red)[:, None] * (.35, .85, 1.7) + red[:, None] * (1.9, .42, .12)
        out.append(np.c_[p, np.where(q[:, 3] > .94, .035, .010) * (1 + d * .05), col, .8 * k * np.clip((26 - d) / 10, 0, 1), np.zeros((n, 3)), np.zeros(n)][ok].astype('f4'))
    if 28.5 < c < 31.6:                                              # glass and grit: drawn in on the blue side, blown away on the red
        P = acts.pose(warp(t)); q = _mote[:520]; g = sm(28.5, 29.2, c) * sm(31.6, 31.3, c)
        for hand, sg, col in ((1, -1, (.35, 1.1, 3.0)), (0, 1, (3.2, .75, .35))):
            h = charge(P, hand, c); u = (q[:, 0] + c * (.55 + .5 * q[:, 3])) % 1; r = (.35 + 4.6 * ((1 - u) if hand == 1 else u) ** 1.5); a = q[:, 1] * 6.283 + sg * 3.2 * np.log(r + .2) + c * 1.2 * sg; y = (q[:, 2] - .5) * 1.7 * r
            off = np.stack([np.cos(a) * r, y, np.sin(a) * r], 1); vel = -sg * -1 * off / r[:, None] * (3.5 / (r[:, None] + .4)) * (1 if hand == 0 else -1); keep = off @ P[0, 1, :3] * sg > -.3 * r
            out.append(np.c_[h + off, .004 + .010 * q[:, 4] ** 3, np.tile(col, (len(q), 1)) * (.25 + .75 * np.exp(-r))[:, None], .85 * g * np.minimum(u * 6, 1) * np.minimum((1 - u) * 6, 1), vel, np.ones(len(q))][keep].astype('f4'))
    return out





def bursts():
    B = []
    puff = lambda t, p, n, sp, size, a=.42, life=1.2, **k: B.append(Burst(t, p, n, 2, sp, life, size, k.pop('col', GRIT), a, grow=k.pop('grow', 2.4), drag=k.pop('drag', 3.4), **k))
    spark = lambda t, p, n, sp, col=EMB, life=.5, size=.011, **k: B.append(Burst(t, p, n, 1, sp, life, size, col, 1., drag=2., grav=k.pop('grav', 7.), **k))
    WET = (.55, .70, .85)
    for w, sg in ((0, -1), (1, 1)):                                  # spray and lifted grit behind each charge
        for t in np.arange(.4, 2.80, .035):
            p = acts.pose(warp(t))[w, 0, :3]; q = V(p[0] + sg * .5, .1, 0); near = t > 1.9; spark(t, q, 26 if near else 10, 7., WET, .45, .010 if near else .03, dirn=V(sg * .5, .7, 0), box=.25)
            if not near: puff(t, q, 5, 6., 1.1, .30, 1.6, box=.6)
    spark(3.0, V(0, .1, 0), 150, 2.2, WET, .6, .006, box=1.2, up=1.5, story=warp(2.84))
    # 4.0: water ring, dust wall, in that order
    spark(T_HIT, V(0, 1.02, 0), 220, 12., (3.4, 3.4, 4.), .35, .008, box=.05); spark(T_HIT, V(0, .1, 0), 900, 17., WET, .9, .016, ring=True, up=5.5, box=1.6); spark(T_HIT, V(0, .1, 0), 500, 26., WET, 1.0, .02, ring=True, up=3., box=2.)
    puff(T_HIT, V(0, .1, 0), 120, 11., .35, .34, 1.1, ring=True); puff(4.05, V(0, .3, 0), 230, 42., 1.3, .36, 2.0, ring=True, box=3., drag=1.9)
    for i in range(6):
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)): puff(4.16 + .07 * i, V(dx * (12 + 9 * i), 1.2, dz * (12 + 9 * i)), 26, 15., 2.0, .34, 2.2, box=2.6, dirn=V(dx * .9, .35, dz * .9), drag=1.6)
    for t in np.arange(4.12, 4.92, .05):
        P = acts.pose(warp(t))
        for w in (0, 1): puff(t, V(P[w, 0, 0], .08, 0), 7, 2., .20, .34, .8, dirn=V(0, .4, 0))
    # 5-7: gel strings and drops thrown off by fast limbs
    for t, c, d_, col in ((5.36, V(-1.05, 1.0, -.55), V(-1, .1, 0), CYG), (5.44, V(-1.3, 1.0, -.55), V(-1, .2, 0), CYG), (5.90, V(.9, 1., -.5), V(-.6, .2, -.5), CYG), (6.12, V(-14, 6, -9.2), V(0, .2, 1), REG), (6.51, V(-3.9, 8.1, -3.7), V(0, .3, 0), CYG), (6.52, V(-4, 8.1, -3.7), V(0, .3, 0), REG), (7.40, V(1.2, .9, -8.2), V(.5, .6, -.8), CYG)):
        B.append(Burst(t, c, 34, 5, 5., .9, .035, col, 1., drag=1.2, grav=8., box=.12, dirn=d_))
    spark(5.90, V(.5, 1.05, -.7), 140, 13., (4., 3.6, 3.2), .4); puff(5.90, V(.9, .2, -.5), 26, 6., .25, .3, ring=True)
    puff(T_WALL, V(-14, 6, -9.4), 90, 9., .45, .40, 1.8, dirn=V(0, .1, 1), box=.7); spark(T_AIR, V(-3.9, 8.1, -3.7), 320, 17., (4., 3.4, 3.4), .5); puff(T_AIR, V(-3.9, 8.1, -3.7), 34, 9., .3, .22)
    for t, x, z in ((6.93, .3, -7.5), (6.95, 0, 5.)): puff(t, V(x, .1, z), 60, 7., .3, .36, ring=True)
    for i in range(26): puff(T_CUT + .02 + .009 * i, V(0, .3, 3 - 3.8 * i), 9, 6., .5, .30, 1.3, box=1., up=1.)
    for (i, k), (j, h, a, b) in city.CUTS.items():
        if j: puff(sever_t(j) + .08, V(np.sign(i) * 9.6, h, k * 20.), 34, 5., 1.0, .30, 2.4, box=4., dirn=V(-np.sign(i) * .6, -.2, 0))
    for t in np.arange(7.74, 8.52, .03): p = acts.pose(warp(t))[0, 0, :3]; spark(t, V(p[0], .08, p[2] - .3), 26, 6., WET, .5, .010, dirn=V(0, .5, .8), box=.25); puff(t, V(p[0], .08, p[2]), 5, 2., .2, .28, .9, dirn=V(0, .4, .3))
    # 17-19: gravity, the shard turning back to water, the blow
    spark(T_SHARD, V(-2.6, .4, -15.5), 700, 11., (.35, .75, 1.6), .8, .016, ring=True, up=5., box=1.8); puff(17.5, V(0, .2, -20), 120, 5., .5, .22, 1.6, ring=True, box=8.)
    puff(18.10, HUB - V(0, .9, 0), 40, 3.2, .16, .22, 2., ring=True); spark(18.12, HUB, 110, 3.2, (2.4, 2.6, 3.), 1.0, .006, box=1.4)
    spark(T_FIST, HUB + V(.3, 0, 0), 340, 17., (4., 3.8, 4.4), .6); puff(T_FIST, HUB, 80, 9., .3, .42, ring=True)
    for k in range(9): puff(18.72 + .015 * k, V(1.4 + k, .15, -21.8), 12, 3., .24, .42, dirn=V(.6, .5, 0))
    for t, c in T_THROWN: puff(t, c, 54, 8., .34, .42, 1.6, dirn=V(.9 if c[0] < 29 else -.8, .15, 0), box=.5); spark(t, c, 60, 10., (3., 2.4, 1.6), .4, dirn=V(.8, .2, 0))
    puff(19.4, V(28., .4, -21.6), 26, 1.4, .5, .20, 2.4, box=.9)
    # guardian
    for c, t, k in ((V(1.9, .2, 3.7), titan.SLAM, 1.), (V(3.7, .2, -9.2), titan.LAND + .03, .8), (V(-3.7, .2, -11.6), titan.LAND + .05, .8)): puff(t, c, int(150 * k), 19., .6, .24, 1.8, ring=True, up=1.0, box=1.4); spark(t, c, int(300 * k), 15., WET, .8, .014, ring=True, up=5., box=1.6)
    for s_ in (-1, 1):
        for i in range(9): puff(23.47 + .035 * i, V(4 * s_ + 5 * i / 9, .3, -13 - 2.4 * i), 20, 7., .8, .34, 1.6, dirn=V(0, .5, .3), box=.8)
    puff(T_CRASH, V(9.5, 14, -38), 130, 13., 1.7, .38, 2.6, dirn=V(-.6, .1, .35), box=4.); puff(24.0, V(8, .5, -36), 120, 13., 1.0, .30, 2.2, ring=True, box=2.); spark(T_CRASH, V(9.8, 15, -38), 220, 20., (4., 3., 1.6), .7, .04, dirn=V(-.8, 0, .2))
    spark(T_CRUSH, V(11, 16, -28), 340, 26., CY, .7, .05); puff(T_CRUSH, V(11, 16, -28), 30, 9., 1.2, .22)
    for k in range(9): puff(25.28 + .025 * k, V(4 + (4 if k % 2 else -2), .3, -33 + 4 * k), 22, 8., .8, .34, 1.6, box=.9, dirn=V(0, .5, -.4))
    puff(T_GRAB, V(-3, .2, 5.2), 90, 11., .4, .30, 1.4, ring=True, box=1.)
    g = titan.grip(T_FREE - .02) + V(0, .8, 0); spark(T_FREE, g, 420, 24., (5., 1.1, .6), .5, .03); spark(T_FREE, g, 240, 16., CY, .5, .03); puff(T_FREE, g, 34, 9., .9, .22)
    for i in range(7): puff(T_CORNER + .04 * i, V(-10.5 - 1.6 * i, 31 + 4.4 * i, -9.5), 26, 5., 1.0, .36, 2.2, box=1.2, dirn=V(.5, 0, .6))
    for i in range(12): u = i / 12; puff(27.86 + .72 * u, V(-22, 27 + 34 * u ** 1.1, -9.7), 7, 2.4, .22, .30, dirn=V(0, -.5, .6))
    # finale
    c = core(T_JOIN); spark(N(T_JOIN), c, 260, 6., (5., 1., .8), .5, .007); spark(N(T_JOIN), c, 260, 6., (.8, 2., 6.), .5, .007)
    for i in range(7):                                               # particles torn from both spheres and wound around each other
        t = N(T_JOIN) + .04 * i; spark(t, c + V(.12, 0, 0), 50, 3.4, (5., .8, .5), .3, .006, box=.06, dirn=V(sin(i), cos(i), .2)); spark(t, c - V(.12, 0, 0), 50, 3.4, (.6, 1.8, 6.), .3, .006, box=.06, dirn=V(-sin(i), -cos(i), .2))
    a = bc(T_FIRE)[0][0, :3]; spark(N(T_FIRE), core(T_FIRE), 260, 22., VIO, .6, .02); puff(N(T_FIRE), a - V(0, .4, .3), 60, 11., .5, .3, 1.2, ring=True)
    for k in np.arange(4, 134, 1.5):                                 # dust: last of all, rolling outwards behind the debris
        t = N(arrive(k) + .06)
        for sd in (-1, 1): puff(t, ALONG(k, sd * 3.5, .6), 9, 9., 1.0, .40, 1.8, dirn=SIDE * sd * .6 + V(0, .8, .2), box=.9)
        spark(t - .04, ALONG(k, 0, .8), 9, 16., VIO, .5, .03, up=4.)
    r = np.random.default_rng(9)
    for i in range(24):                                              # roof dust lifts block by block as the wave goes over
        R = 170 + 34 * i; n = 34; a = r.uniform(0, 2 * pi, n); x, z = BOOM[0] + R * np.cos(a), BOOM[2] + R * np.sin(a); ok = np.hypot(x, z) < 900
        b = Burst(N(T_BOOM) + R / 1800., V(0, 0, 0), n, 2, 26., 2.0, 12., (.50, .48, .52), .46, grow=1.8, drag=1.6, up=14.); b.p = np.stack([x, 24 + 26 * r.random(n), z], 1); out = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); b.v = out * 42 + V(0, 16, 0) * r.uniform(.5, 1.4, (n, 1)); b.size = b.size * np.where(ok, 1, .01); B.append(b)
    for i in range(6): puff(N(T_ARRIVE) - .03 + .05 * i, VANTAGE + V(-22, -20, -85), 26, 60., 1.4, .19, 1.4, box=6., dirn=V(.15, .10, 1.), drag=1.)
    return B


def rain(t, st_eye, fwd):
    """Closed-form rain in a box that travels with the lens. Its own clock can slow down, stop and run backwards."""
    if t < .8 or t > N(33.7) or 12.0 < t < 16.9: return None
    c = _rainclock(t); r = _drops; hi = t > 28.8
    B = V(26, 18, 26) if not hi else V(18, 16, 18); fall = 11.; c0 = st_eye + fwd * 9; p = r[:, :3] * B - V(1.6, fall, .7) * c
    p = (p - c0 + B / 2) % B - B / 2 + c0; v = np.interp(t, _rt_, _rr_); keep = p[:, 1] > .02
    near = np.linalg.norm(p - st_eye, axis=1); keep &= near > .9
    if t < .9: keep &= p[:, 1] < 420
    p = p[keep]; near = near[keep]; n = len(p); vel = np.tile(V(-1.6, -fall, -.7) * max(abs(v), .004), (n, 1)); dim = np.clip(near / 3, .3, 1) * np.clip((14 - near) / 5, 0, 1) * (1 - sm(11.2, 12.0, t)) * (sm(16.9, 17.4, t) if t > 16 else 1)
    col = np.array([.50, .62, .85]) * (.42 if abs(v) > .3 else 1.0)
    return np.c_[p, np.full(n, .0045 + .0065 * (1 - min(abs(v), 1))), np.tile(col, (n, 1)), dim, vel * 1.6, np.ones(n)]


_drops = np.random.default_rng(77).random((1500, 3)); _g = np.arange(0, 41, 1 / 240)
_rk_ = Curve([(0, 1.), (2.76, 1.), (2.88, .015), (3.97, .015), (4.03, 1.), (5.26, 1.), (5.34, .2), (5.58, .2), (5.66, 1.), (8.8, 1.), (9.35, .0), (9.8, -.05), (10.6, -.12), (12, -.12), (17.0, 0.), (17.5, 1.), (18.10, 1.), (18.16, .05), (18.67, .05), (18.74, 1.), (N(32.5), 1.), (N(32.85), 0.), (N(33.48), 0.), (N(33.56), 1.), (41, 1.)])
_rt_, _rr_ = _g, np.array([_rk_(x)[0] for x in _g]); _rc = np.cumsum(_rr_) / 240
_rainclock = lambda t: float(np.interp(t, _g, _rc))


# --- moving props ---------------------------------------------------------------------------------------------
_stone = np.random.default_rng(21).uniform(0, 1, (120, 6)); _ruin = np.random.default_rng(31).uniform(0, 1, (520, 6)); _isle = np.random.default_rng(51).uniform(-1, 1, (150, 7)); _dew = np.random.default_rng(61).random((900, 6))
CARS = [(-13, -4.6, 0., (.30, .31, .33)), (16, 4.4, 3.14, (.10, .018, .016)), (4.6, 15, 1.57, (.045, .055, .07)), (-4.8, -16.5, -1.57, (.36, .35, .32)), (24, -4.6, .1, (.05, .05, .055)), (-25, 4.6, 3.0, (.05, .075, .13)), (4.8, 29, 1.6, (.24, .24, .25)), (-4.6, 38, 1.5, (.09, .09, .095)), (4.7, -47, -1.5, (.20, .035, .03)), (-4.7, -58, 1.6, (.28, .28, .29))]


def afloat(t, x, z, seed, high=4.):
    """Height of something loose: lifted when the mirror has passed under it, dropped when the shell fails, with one bounce."""
    R = np.hypot(x, z + 30); t0 = next((q for q in np.arange(T_OPEN, 12.6, .05) if realm_r(q) > R), 12.6) + .15
    if t < t0: return 0., 0.
    top = high * (.5 + seed); up = top * sm(t0, t0 + 3.2, t) + .3 * sin(t * .9 + seed * 9) * sm(t0, t0 + 1, t); g = t - 17.12 - .25 * seed
    if g <= 0: return up, sm(t0, t0 + 3, t)
    y = up - 13 * g * g; h = (top / 13) ** .5; b = g - h
    return (y if y > 0 else max(.5 * top * b * (.35 - b) * 4, 0) if b < .35 else 0.), max(1 - g * 1.6, 0.)


def car(b, i, t):
    x, z, yaw, col = CARS[i]; d = np.hypot(x, z); u = V(x, 0, z) / d; g = max(t - T_HIT - d / 95, 0); sl = 5.2 * (1 - exp(-g * 2.6)) * np.clip(1.4 - d / 45, .15, 1); y, k = afloat(t, x, z, i * .37 % 1, 6.)
    p = V(x, 0, z) + u * sl; a = yaw + (.8 * (-1) ** i) * sl / 5.2 + k * .5 * sin(i * 2.) ; hop = max(.55 * sin(min(g * 5, pi)), 0) * np.clip(1.4 - d / 40, 0, 1)
    R = city.rot(a, .5 * k * sin(i + t * .3), .7 * k * cos(i * 1.7 + t * .25) + .18 * (sl > 2.) * (i % 2)); O = p + V(0, y + hop, 0); q = lambda *v: O + R @ V(*v); D = (.012, .013, .015); dent = .82 if sl > 2 else 1.
    C_, G = city.CAR, (.02, .026, .032); b.add('carbody', q(0, .80, 0), C_, col, 2, R=R); b.add('carglass', q(0, .80 * dent, 0), C_ * (1, dent, 1), G, 9, R=R); b.add('carroof', q(0, .80 * dent, 0), C_ * (1, dent, 1), col, 2, R=R)
    for s in (-1, 1):
        for (xa, ya, za), (xb, yb, zb), w in (((1.0, .87, .79), (.29, 1.41, .66), .026), ((-.22, .88, .82), (-.22, 1.46, .645), .034), ((-1.58, .89, .78), (-1.10, 1.36, .67), .042)): relics.bar(b, q(xa, ya * dent, za * s), q(xb, yb * dent, zb * s), w, col, 2)      # pillars
        for x_ in (.84, -.24, -1.16): b.add('cube', q(x_, .62, s * .893), (.006, .25, .008), D, 1, R=R)                                                           # door gaps, sill, handles, mirror
        b.add('cube', q(0, .245, s * .885), (1.0, .05, .02), D, 1, R=R); [b.add('cube', q(x_, .78, s * .893), (.09, .014, .016), (.30, .31, .33), 2, R=R) for x_ in (.0, -.98)]; b.add('rock0', q(.80, .98, s * .93), (.07, .065, .11), col, 2, R=R)
        for x_ in (-1.32, 1.34): b.add('cyl', q(x_, .37, s * .872), (.42, .024, .42), D, 1, R=R @ city.rot(0, pi / 2, 0)); [b.add('cube', q(x_, .33, s * .905) + R @ V(cos(e * 1.257) * .1, sin(e * 1.257) * .1, 0), (.09, .022, .012), (.30, .31, .33), 2, R=R @ city.rot(0, 0, e * 1.257)) for e in range(5)]
    b.add('cube', q(2.13, .50, 0), (.05, .07, .42), D, 1, R=R); b.add('cube', q(-2.16, .56, 0), (.03, .06, .24), (.45, .45, .42), 1, R=R)
    for x_ in (-1.32, 1.34):
        for s in (-1, 1): b.add('cyl', q(x_, .33, s * .80), (.33, .105, .33), D, 1, R=R @ city.rot(0, pi / 2, 0)); b.add('cyl', q(x_, .33, s * .87), (.19, .03, .19), (.35, .36, .38), 2, R=R @ city.rot(0, pi / 2, 0))
    on = 1. if t < T_HIT + d / 95 else (.0 if i % 3 else .5 + .5 * (sin(t * 23) > 0)) if t < 28 else 0.
    for s in (-1, 1): b.add('cube', q(2.105, .60, s * .56), (.05, .05, .15), np.array((5., 4.6, 3.8)) * on + .02, 3, R=R); b.add('cube', q(-2.115, .72, s * .60), (.03, .05, .15), np.array((3., .12, .08)) * max(on, .02), 3, R=R)
    b.add('cube', q(2.10, .32, 0), (.06, .06, .66), D, 1, R=R); b.add('cube', q(-2.12, .32, 0), (.05, .07, .68), D, 1, R=R)


def street_lamp(b, x, z, t, i):
    """Four lamps at the junction: the first wave bends them and they stay bent."""
    g = max(t - T_HIT - .07, 0); u = unit(V(x, 0, z)); th = .17 * (1 - exp(-g * 14) * cos(g * 30)) * (g > 0) * (1 + .3 * sin(i * 3)); p = V(x, 0, z); y, k = V(0, 1, 0), 6
    for j in range(k): a = th * (j + .5) * .55; d_ = V(0, cos(a), 0) + u * sin(a); q = p + d_ * 1.15; relics.bar(b, p, q, .075, city.DARK, 2); p = q
    d_ = V(0, cos(th * 3.6), 0) * 0 - u * cos(th * 3.4) - V(0, sin(th * 3.4), 0) if False else -u; relics.bar(b, p, p + d_ * 1.7, .05, city.DARK, 2); on = 1. if g == 0 else (.0 if i % 2 else .55 * (sin(t * 31 + i) > -.3)) if t < T_OPEN else .7 * heal(t) * (i % 2 == 0)
    b.add('cube', p + d_ * 1.6 - V(0, .06, 0), (.36, .04, .16), np.array((5.5, 4.6, 3.3)) * on + .02, 3, yaw=float(np.arctan2(-u[2], u[0])))


def rows(p, half, col, mat):
    """Many spheres at once, as instance rows."""
    n = len(p); h = np.broadcast_to(np.asarray(half, 'f8').reshape(-1, 1) if np.ndim(half) == 1 else half, (n, 3)); o = np.zeros((n, 16), 'f4'); o[:, 0], o[:, 4], o[:, 8] = h[:, 0], h[:, 1], h[:, 2]; o[:, 9:12] = p; o[:, 12:15] = col; o[:, 15] = mat; return o


def merge(out, name, r):
    if len(r): out[name] = np.concatenate([out[name], r.astype('f4')]) if name in out else r.astype('f4')


def rock(b, q, z, a, col=(.12, .115, .11), k=0): b.add(f'rock{k % 7}', q, (z * 1.2, z * .85, z), col, 5, yaw=a, pitch=a * 1.3)


def ruins(_kept=[]):
    """What is left of the district: a few great pieces of floor with their steel hanging out, blocks between them, and gravel in every gap. Built once."""
    if _kept: return _kept[0]
    b = city.Batch(); r = np.random.default_rng(77); steel = (.10, .055, .04)
    def piece(p, z, i, flat, yaw, pitch, roll, col):
        R = city.rot(yaw, pitch, roll)
        if not flat: b.add(f'rock{i % 7}', p, (z * 1.15, z * .85, z), col, 5, R=R); return
        h = max(z * .16, .10); b.add(f'slab{i % 4}', p, (z * 1.5, h, z * 1.15), col, 5, R=R)
        for j in range(2 + int(z * 2.2)):                            # bars snapped and bent out of the torn edge
            if z < .5: break
            a = r.uniform(0, 6.28); q = p + R @ V(cos(a) * z * 1.15, 0, sin(a) * z * .9); d1 = R @ unit(V(cos(a), r.uniform(-.3, .3), sin(a))); q2 = q + d1 * r.uniform(.25, .6) * min(z, 1.6); q3 = q2 + unit(d1 + V(r.normal(0, .5), r.uniform(-.9, .5), r.normal(0, .5))) * r.uniform(.15, .55) * min(z, 1.6)
            relics.bar(b, q, q2, .014, steel, 2); relics.bar(b, q2, q3, .013, steel, 2)
    for i, o in enumerate(_ruin):
        a = o[0] * 2 * pi; R = 100 * o[1] ** .55; p = BOOM + V(cos(a) * R, 0, sin(a) * R); z = (.30 + 3.9 * o[2] ** 5) if i % 3 == 0 else .25 + 1.5 * o[2] ** 4
        if np.hypot(p[0], p[2] - 128) < 11 or (abs(p[0] - 4) < 7 and 128 < p[2] < 205): z = min(z, .55)
        if np.hypot(p[0] - 8.8, p[2] - 163.5) < 5.5: z = min(z, .30)
        f = i % 3 == 0; piece(p + V(0, z * (.30 if f else .22), 0), z, i, f, o[3] * 6, (o[4] - .5) * (1.1 if f else 5), (o[5] - .5) * (1. if f else 5), (.105, .102, .10) if f else (.085, .082, .080))
    for i in range(2600):                                            # gravel, thickest around the heap and in front of the lens
        near = r.random() < .6; a = r.uniform(0, 6.28); R = 13 * r.random() ** .5 if near else 60 * r.random() ** .6; p = V(R * cos(a), 0, 128 + R * sin(a)) if near else V(4 + r.normal(0, 9), 0, r.uniform(120, 172)); z = .035 + .26 * r.random() ** 3.5
        if np.hypot(p[0] - 8.8, p[2] - 163.5) < 2: continue
        g = np.hypot(p[0], p[2] - 128); y = max(3.1 * (1 - (g / 10.2) ** 1.4), 0) if g < 10.2 else 0; b.add(f'rock{i % 7}', p + V(0, y + z * .3, 0), (z * 1.2, z * .85, z), np.array((.10, .097, .093)) * r.uniform(.7, 1.35), 5, yaw=r.uniform(0, 6), pitch=r.uniform(0, 6))
    for i in range(420):                                             # the heap: great pieces below, small ones above
        o = r.random(5); a = o[0] * 2 * pi; R = 9.6 * o[1] ** .6; h = 3.1 * (1 - (R / 10.2) ** 1.4); z = (.20 + 1.25 * o[2] ** 2.4) * min(.45 + R / 6, 1); f = i % 4 == 0; col = np.array((.10, .097, .094)) * r.uniform(.75, 1.3)
        piece(V(R * cos(a), h - z * (.12 if f else .45), 128 + R * sin(a)), z, i, f, o[3] * 6, (o[4] - .5) * (.9 if f else 5), .5 * sin(i), col)
    b.add('slab1', (0, 3.12, 128), (1.75, .30, 1.6), city.CONC, 5, yaw=.4, roll=.04)
    for x, z, h, l in ((-5.2, 126.2, 5.2, .35), (4.6, 125.0, 6.4, -.28), (-2.6, 124.4, 4.4, -.5), (8.2, 131., 3.6, .6)):      # a column stripped to its cage
        for e in range(4): b.add('cyl', (x + .13 * (e % 2) - .06, h * .5 + .8 - .3 * (e * 7 % 3), z + .13 * (e // 2)), (.016, h * .6, .016), steel, 2, roll=l + .03 * (e - 1.5), pitch=.05 * (e % 3 - 1))
        for e in range(int(h / .5)): y = .5 * e; b.add('cube', (x + .0 - sin(l) * (y - h * .5 + .0), .9 + y, z + .06), (.10, .010, .10), steel, 2, roll=l)
    _kept.append(b.arrays()); return _kept[0]


def islands(b, t):
    """What the realm has not finished dissolving: slabs of road, storeys, stones. They give the emptiness its depth."""
    k = sm(11.5, 12.3, t); f = max(t - 17.15, 0)
    if k <= 0 or f > 1.6: return
    pull = sm(14.6, 16.0, t)
    for i, o in enumerate(_isle):
        if i % 3: continue
        q = 34 + 70 * abs(o[0]) ** 1.1; a = o[1] * pi; z = .22 + 3.6 * abs(o[3]) ** 3 * (q / 45); p = V(q * cos(a), 2.5 + 26 * abs(o[2]) * (q / 45) + 3 * k, -30 + q * sin(a))
        if abs(p[0]) < 5.5 + z and -44 < p[2] < 12: continue
        if p[2] > 6 and abs(p[0]) < 44: continue                               # the altar stands alone
        p = p + (V(0, 6, 34) - p) * .10 * pull * (p[2] > -6) + V(0, .5 * sin(t * .5 + i), 0) - V(0, 1, 0) * 14 * f * f
        if p[1] < z * .4: p[1] = z * .4
        R = city.rot(o[4] * 3 + t * .06, o[5] * 3 + t * .07 * o[6], o[6] * 3); z *= k
        if i % 4 == 0: b.add('cube', p, (z * 1.6, z * .22, z * 1.2), (.06, .062, .068), 1, R=R); b.add(f'rock{i % 7}', p - R @ V(0, z * .35, 0), (z * 1.4, z * .42, z), (.10, .088, .075), 5, R=R)          # road above, soil below
        elif i % 4 == 1: b.add('cube', p, (z, z * 1.7, z), (.13, .135, .15), 4, R=R)
        else: rock(b, p, z * .7, o[4] * 6 + t * .1, (.10, .10, .11), i)


def fluid(out, t, P):
    """Water that has forgotten which way is down: beads, threads and nested rings (material 13 refracts whatever surrounds it)."""
    if 2.72 < t < T_HIT:                                             # thrown up by the two bow waves
        q = _dew[:140]; g = warp(t) - warp(2.72); a = q[:, 0] * 2 * pi; R = .25 + 2.6 * q[:, 1] ** .7; p = np.stack([R * np.cos(a), .05 + (.4 + 1.6 * q[:, 2]) * (1 - np.exp(-g * 26)), R * np.sin(a)], 1)
        ok = (np.hypot(p[:, 0], p[:, 2]) > .3) & (np.abs(p[:, 0]) + (p[:, 2] < 0) * 1 > .22); merge(out, 'ball', rows(p[ok], .004 + .022 * q[ok, 3] ** 3, (.6, .7, .8), 13))
    if 5.32 < t < 5.66:                                              # strings between arm and body where the gel lets it through
        for i in range(5): u = sm(5.36, 5.5, t) * sm(5.68, 5.6, t); p = V(-.62 - .19 * i, 1. + .06 * sin(i * 2.1), -.58 + .12 * cos(i * 2.7)); merge(out, 'ball', rows(p[None], np.array([[.075, .010 + .004 * (i % 2), .010]]) * max(u, .01), (.13, .50, .68), 9))
    if 9.1 < t < 18.4:                                               # puddles come off the road, bead by bead
        q = _dew; t0 = 9.15 + .9 * q[:, 4]; g = np.maximum(t - t0, 0); f = max(t - 17.2, 0); R = .5 + 24 * q[:, 1] ** 1.3; a = q[:, 0] * 2 * pi
        y = .02 + (.35 + 2.2 * q[:, 2]) * (1 - np.exp(-g * .75)) + .10 * g * q[:, 5] * 3; y = y - 11 * f * f; p = np.stack([R * np.cos(a), y, -30 + R * np.sin(a)], 1); r = (.008 + .050 * q[:, 3] ** 3) * np.minimum(g * 3, 1)
        e = camera(t)[0]; ok = (g > 0) & (y > 0) & (np.linalg.norm(p - e, axis=1) > .35 + r * 6) & (np.hypot(p[:, 0], p[:, 2] + 30) > .75); w = .06 * np.sin(t * 5 + q[:, 0] * 30); h = np.stack([r * (1 - w), r * (1 + w), r * (1 - w)], 1); merge(out, 'ball', rows(p[ok], h[ok], (.6, .7, .8), 13))
    if 11.6 < t < 17.7:
        k = sm(11.6, 12.4, t) * sm(17.25, 16.85, t); b = city.Batch()
        for R, w_, sp in ((11.5, .16, .10), (15.5, .07, -.06)): b.add('ring', (0, 5.4, -36.5), (R * k + .01, R * k + .01, R * w_ * k + .01), (.5, .65, .8), 13, R=city.rot(.05 * sin(t * .7), .07 * sin(t * .5), t * sp))      # one upright halo behind A: the centre of the realm, readable from anywhere in it
        for n, v in b.arrays().items(): merge(out, n, v)
    if T_SHARD < t < 18.6:                                           # the landed piece of sky, now only water
        q = _dew[:260]; g = t - T_SHARD; a = q[:, 0] * 2 * pi; v = 2.2 + 6.5 * q[:, 1]; p = np.stack([-2.6 + (1.5 * q[:, 3] + v * g * .7) * np.cos(a), .2 + (3 + 6 * q[:, 2]) * g - 13 * g * g, -15.5 + (1.5 * q[:, 3] + v * g * .7) * np.sin(a)], 1); ok = p[:, 1] > .02; merge(out, 'ball', rows(p[ok], .02 + .07 * q[ok, 5] ** 2, (.6, .7, .8), 13))


ALT = relics.shrine()


def altar_y(t):
    if not T_RIFT + .15 < t < 17.6: return None
    return -38 * (1 - U_((t - 14.2) / 1.05)) ** 2.0 - 44 * U_((t - 16.75) / .8) ** 1.7


def props(t, s, P, lit):
    b = city.Batch(); c = FC(t); out = {}
    if t < 28.9:
        for i in range(len(CARS)):
            if not (i in (8, 9) and t > 23.4): car(b, i, t)
    if t < N(arrive(8)):
        for i, (x, z) in enumerate(((8.6, 13.2), (-8.6, 13.2), (8.6, -13.2), (-8.6, -13.2))): street_lamp(b, x, z, t, i)
    islands(b, t)
    if 7.4 < t < 7.95: g = t - 7.40; b.add('ball', V(1.75 + 2.2 * g, .95 + 2.4 * g - 4.9 * g * g, -8.4 - 3.2 * g), (.13, .10, .11), (.13, .50, .68), 9, yaw=g * 12)                  # what the cut took from A
    if 16.86 < t < T_SHARD:
        p, R = shard(t)
        for q, h, yw in ((V(0, 0, 0), (5.0, .16, 3.0), .0), (V(3.2, .02, 1.6), (3.0, .15, 2.4), .7), (V(-3.4, .01, -1.0), (2.6, .15, 2.0), -.5)): b.add('cube', p + R @ q, h, (0, 0, 0), 14, R=R @ city.rot(yw))
    if 28.2 < c < 33.8:                                              # A's surroundings lose their weight: masonry in, dust and rain out
        E = camera(t)[0]; a = P[0, 0, :3]; hold = min(c, 32.8) + .02 * max(c - 32.8, 0)
        for i, o in enumerate(_stone):
            t0 = 28.4 + 2.2 * o[0]; u = U_((c - t0) / 1.0)
            if u <= 0: continue
            sd = -1 if i % 5 else 1; ang = o[1] * 2 * pi + hold * (.35 + .5 * o[2]); R = 2.5 + 9 * o[3] ** 1.5
            q = a + V(sd * (.4 + 1.6 * o[4]), 0, -.8 * o[5]) + V(R * cos(ang), (o[4] - .5) * 7 - 13 * (1 - u) ** 2, R * sin(ang) - 2.2); z = .07 + .62 * o[5] ** 4
            if q[2] > a[2] + 1.0 and abs(q[0] - a[0]) < 2.8 and c < 33.0: q[2] = a[2] - 1.5 - o[3] * 4
            los = a - E; m = np.linalg.norm(los); los /= m; pr = (q - E) @ los; side = q - E - los * pr; w_ = np.linalg.norm(side); room = 1.25 * min(max(pr, .3) / m, 1.) + z * 1.4      # never drift between lens and face
            if -.5 < pr < m + .8 and w_ < room: q = q + side / max(w_, 1e-3) * (room - w_)
            if i % 4 == 0: b.add(f'slab{i // 4 % 4}', q, (z * 1.2, z * .28, z * 1.4), (.14, .138, .14), 5, yaw=o[2] * 6 + hold * .3, pitch=o[3] * 6 + hold * .2)
            else: rock(b, q, z, o[2] * 6 + hold * .4, k=i)
    if t > 37.0:                                                     # what remains: rubble field, and the heap A stands on
        for n, v in ruins().items(): merge(out, n, v)
    w = titan.wheel(s, t) if t >= 20.44 and not 29.0 <= t < N(33.76) else None
    if w is not None:
        g = [max((sm(k + .10 + .045 * i, k + .16 + .045 * i, t) * exp(-max(t - k - .8, 0) * 1.1) for k in titan.CLICKS), default=0.) for i in range(8)]; relics.wheel(b, w, titan.SC, g); lit['wheel'] = w[0]; lit['glyph'] = sum(g) / 8
    for n, v in b.arrays().items(): merge(out, n, v)
    fluid(out, t, P); y = altar_y(t)
    if y is not None:
        for n, v in relics.moved(ALT, ALTAR + V(.05 * sin(t * 60) * (y < -.05), y, 0), 2.4, pi).items(): merge(out, n, v)
    return out


HOLES = np.array([[-14, 6., -10.2, 1.9], [10.1, 1.25, -21.8, 1.35], [17.5, 1.35, -21.8, 1.3], [24.5, 1.25, -21.8, 1.3], [10.5, 14.5, -38, 9.2], [8.3, 24.5, -33, 8.6]])


def flash(t, *cues):
    """Lightning: a hard strike, a re-strike, a tail."""
    return max((k * (exp(-(t - c) * 16) + .8 * exp(-abs(t - c - .09) * 40) + .30 * exp(-(t - c) * 4)) for c, k in cues if t >= c), default=0.)


class Film:
    def __init__(self):
        self.debris, self.bursts, self.panes = debris(), bursts(), pane_rows(); w = warp
        self.crater = np.array([[0, 0, 8.5, w(T_HIT), 1, 0, 0, 0], [.3, -7.5, 2.4, w(6.92), 1, 0, 0, 0], [.2, -21.7, 4.2, w(T_FIST), 1, .1, 0, 0], [1.9, 3.7, 8.5, w(titan.SLAM), 1, 0, 0, 0],
                                [3.7, -9.2, 6.5, w(titan.LAND), 1, 0, 0, 0], [-3.7, -11.6, 6.5, w(titan.LAND + .02), 1, 0, 0, 0], [8, -36.5, 9., w(24.0), 1, 0, 0, 0], [-3., 5.2, 3.6, w(T_GRAB), 1, 0, 0, 0]])

    def world(self, t, c, s, bolt, eye, lit_=0.):
        """Uniforms describing everything that has been summoned, cut, lit or destroyed so far."""
        slip, plane = np.zeros((6, 4)), np.zeros((6, 4)) + [-99, 0, 0, 0]
        for (i, k), (j, h, a, b) in city.CUTS.items():
            plane[j, :3] = h - a * i * city.LOT - b * k * city.LOT, a, b
            g = max(t - sever_t(j) - .10, 0); d = V(-np.sign(a), -abs(a), 0); d /= np.linalg.norm(d); slip[j] = *d, min(7. * g * g, 9.) if j == 0 else min(3.2 * g ** 1.7, 4.6 + .9 * (j % 3))
        k = sm(19.36, 21.0, t); pool = (mix(1.2, 0, k), mix(0., -7.5, k), mix(.6, 12.5, sm(19.6, 20.5, t)) * mix(1, .02, sm(21.0, 21.8, t)), sm(19.6, 19.95, t) * sm(21.8, 21.3, t))
        boom = c >= T_BOOM and t >= N(T_BOOM); hc = heal(t); R = realm_r(t)
        if c >= 30.05: power = 1e6 if t >= T_FAR and not boom else max(1500 * (1 - U_((c - 30.05) / 1.1)) ** 1.6, .5) if c < 34 else 1. if not boom else -560.
        elif 10.4 < t < 18.3: power = -118. * (1 - sm(17.45, 18.15, t)) - .01 if t > 12.2 else -max(R, .01)
        else: power = 1e6
        tint = VIOLET * (.012 * U_((c - T_BOOM) * 4) * exp(-max(c - T_BOOM - .7, 0) * 1.6)) if boom else V(0, 0, 0)
        hush = t >= T_FAR and not boom; mesh = sphere(t) is not None; on = t >= T_OPEN and t < 18.2; rr = red_r(t)
        domK = (0. if mesh else sm(10.75, 11.65, t), float(on), hc, 0.); wet = sm(9.15, 9.6, t) * sm(10.6, 10.3, t)
        lane = 0. if hush else reach(min(c, T_BOOM))
        return dict(slip=slip, cutPlane=plane, pool=pool, lane=(ORIGIN[0], ORIGIN[2], DIR[0], DIR[2]), lane2=(lane, 3.1, exp(-max(c - 35.5, 0) * 1.1), 11.6), laneY=4.5,
                    hole=HOLES, holeT=np.array([warp(T_WALL), warp(18.86), warp(19.00), warp(19.09), warp(T_CRASH), warp(T_CRASH + .10)]), level=front(t) if boom else 0., scar=(*BOOM, 96.) if boom else (0, 0, 0, 0.), scarGlow=mix(1.6, .25, sm(37.0, 38.8, c)) if boom else 0.,
                    cityOn=power, wave=(1800, 720, .9, 0) if boom else (95, 210, .0 if hush else .62, 0), fogK=self.fog(t, c), bigMoon=self.moon(t, c), discDir=tuple(unit(V(-.07, .42, -1.))) if 28 <= c < 33.76 else tuple(unit(V(-.055, .235, -1.))),
                    bolt=bolt, skyTint=tuple(tint + V(.30, .36, .55) * lit_), veil=(*(V(.62, .72, 1.02) * lit_), 46. if lit_ > .01 else 0.),
                    domA=(*REALM, min(R, REALM_R)) if t < 12.4 else (*REALM, REALM_R), domW=(0, 0, -30, R if on else 0.), domB=(*V(0, 4, 30), rr if not (15.99 < t < 16.62 and np.linalg.norm(eye - REALM) > REALM_R) else 0.), domK=domK, envMix=(sm(10.7, 11.9, t) * (1 - hc), 0., 0., 0.), hush=wet, rainT=_rainclock(t), rainK=(1. if .8 <= t <= N(33.7) and not 12.0 < t < 16.9 else 0.) * float(np.interp(t, _rt_, np.maximum(_rr_, 0)) ** .3))

    @staticmethod
    def fog(t, c):
        if t < 1.7: return mix(.10, 1., sm(1.0, 1.7, t))
        if 11.4 < t < 17.2: return .30
        if 28 <= c < 33.76: return .35
        if T_FAR <= t < N(37.): return .075
        return mix(5., .42, sm(37.0, 38.3, c)) if c >= 37 else 1.

    @staticmethod
    def moon(t, c):
        return .175 if 28 <= c < 33.76 else .075 if N(33.76) <= t < T_FAR or 20.4 <= t < 28 else .11 if c >= 37 or t < 1. else .045 if T_FAR <= t < N(37) else .06 if t > 4 else 0.

    def cloud(self, t, c, bolt):
        q = dict(deck=(300., 430., .56, .30), clearing=(0, 0, 1., 0.), t=t, boltAt=(-500, 380, -1500), slices=26); f = dive_clock(t) if t < 2.8 else 9
        if f < 1.5: q.update(boltAt=(-900, 380, -1500), deck=(300., 430., mix(.50, .66, sm(.30, .95, f)), mix(.22, .58, sm(.35, .95, f))))
        elif 16.0 <= t < 16.62: q.update(deck=(250., 370., .64, .34), clearing=(0, -20, 200, 1.), slices=20)
        elif 21.0 <= t < 28.6: q.update(deck=(240., 360., .60, .30), slices=16, boltAt=(0, 300, -700))
        elif 28. <= c < 33.76: q.update(deck=(190., 330., .62, .34), slices=20, t=c * 9, clearing=(-25, -400, 330, 1.))
        elif T_FAR <= t < N(37): q.update(deck=(470., 640., .60, .34), clearing=(BOOM[0], BOOM[2], 40 + .55 * front(t), float(t >= N(T_BOOM))), slices=24)
        elif c >= 37: q.update(deck=(330., 470., .52, .24), clearing=(20, 170, 430, 1.), slices=16)
        else: return None
        return q

    def state(self, t, ref=None):
        rf = t if ref is None else ref
        for cut in (N(28.0), N(33.76), T_FAR, T_BOOM_F, N(37.0)):      # sub-frames never reach across these cuts, so no light leaks from one shot into the next
            t = max(t, cut) if rf >= cut else min(t, cut - 1e-4)
        s = warp(t); c = FC(t); boom = rf >= N(T_BOOM); far_ = T_FAR <= rf < N(37)
        P = acts.pose(s).copy(); eye, at, fov, roll, dof, up = camera(t, ref); O = orbs(t, c, P) if rf < N(37) and not (T_FAR <= rf < N(T_BOOM)) else []; a, b_ = P[0, 0, :3].copy(), P[1, 0, :3].copy(); T = titan.pose(s)
        if T is not None and 29.0 <= rf < N(33.76): T = None
        if T is not None and N(33.76) <= rf: T = T.copy(); T[17, 3] = 0.
        if 12.6 < t < 13.6:
            for i in [0, *range(4, 16), 21]: P[1, i, 0] += .006 * sin(t * 90) * sm(13.6, 13.4, t)          # a tremor is all it can manage
        # animation cheat: turn torso and face part of the way towards the lens so expressions read in profile
        if not (rf < 4.1 or 5.2 < rf < 5.7 or 8.7 < rf < 11 or 12.8 < rf < 14.2 or 25.5 < rf < 28.95 or N(32.2) < rf < N(33.8)):
            for w in (0, 1):
                v = np.array([(eye - P[w, 0, :3]) @ P[w, k, :3] for k in (1, 3)]); ang = np.arctan2(v[0], v[1]); q = np.clip(ang * .62, -.80, .80) * sm(2.7, 1.9, abs(ang))
                x, z = P[w, 1, :3].copy(), P[w, 3, :3].copy(); P[w, 1, :3], P[w, 3, :3] = x * cos(q) - z * sin(q), z * cos(q) + x * sin(q)
        lit = {}; pr = props(t, s, acts.pose(s), lit); fw = unit(at - eye)
        dust = [q for q in (b.rows(s) for b in self.bursts) if q is not None] + [slashes(t), *(aftermath(c)[1:] if len(aftermath(c)) > 1 else [])] + ([papers(t, s)] if t < 9 or 18 < t < 28 else []) + motes(t, eye, fw)
        if 10.6 < t < 16.9: dust = [q[q[:, 11] != 2] if 11.2 < t else q for q in dust]
        rn = rain(t, eye, fw)
        if rn is not None: dust.append(rn)
        bolt = flash(t, (.18, .9), (.50, 1.3), (21.1, .8), (22.62, 1.5), (N(28.9), .5), (N(30.4), .35)); backlit = 0.
        # --- light: ambience sinks while energy gathers, then the energy itself lights faces, stones, facades and clouds
        hush = sm(30.05, 31.2, c) if c < T_BOOM and t < T_FAR else 0.; far = np.linalg.norm(at - eye); near = min(far, 9); dark_r = sm(10.6, 11.8, t) * (1 - heal(t)); rr = red_r(t)
        fill = (7. + .50 * near ** 1.6) * (1 - .85 * hush) * (0. if t >= T_FAR or 15.95 < t < 16.62 else 1.) * (1 - .6 * dark_r)
        lamps = [(eye + V(-1.2, 2.4, 0) - fw * .5, 16, (.62, .80, 1.), fill)]; L = []
        for q in O:
            p, r, k, pw = q[:4]
            if k > 3: continue
            col = (BLUE, RED, VIOLET, VIOLET)[k]
            if k == 2: col = mix(mix(BLUE, RED, .5 + .5 * sin(c * 52)), VIOLET, fused(c))
            q_ = p + (eye - p) * min(.10, .5 / max(np.linalg.norm(eye - p), .1)); L.append((q_, 7 + 14 * min(r, 1.5) + 9 * max(r - 1, 0), col, pw * (9 if k < 2 else 6 if k == 2 else 13) * (r / .27) ** 1.25 if r < 1 else pw * 95 * min(r, 3.4) ** 1.5))
        if boom:                                  # the fireball is the only sun now: white for a tenth of a second, then violet, then gone
            g = t - T_BOOM_F; w = exp(-g * 4.2); r_ = shell(g); cool = (.004 + .085 * sm(.05, 1.0, g)) * exp(-max(g - 1.2, 0) * 1.2) * (1. if c < 37 else .02); col = mix(VIOLET, V(1.5, 1.35, 1.7), w); L += [(BOOM + V(0, 40 + .35 * r_, 0), 5200, col, 3.6e6 * cool), (BOOM + V(0, 30, 0), 260 + 2 * r_, col, 9e4 * (1 + 4 * U_(g)) * (1. if c < 37 else .0008))]
        if 28.3 < c < 33.76:                                         # the city below is divided between the two suns
            g = sm(28.4, 29.9, c); j = .8 * sm(T_JOIN + .1, T_DARK, c) + .2 * sm(31.75, 32.4, c); v_ = .30 * fused(c) + .70 * sm(31.75, 32.9, c)
            for sg, col in ((-1, BLUE), (1, RED)): L.append((a + V(sg * 34, -22, 26), 320, mix(col, VIOLET, v_), (4200 * g * (1 - j) + 3400 * v_) * (1 + 6 * sm(T_FIRE, T_FIRE + .1, c)))); L.append((a + V(sg * 34, -20, -60), 320, mix(col, VIOLET, v_), 4200 * g * (1 - j) + 3400 * v_))
        fire = lambda f, k, d: k * exp(-max(s - warp(f), 0) * d) * (t >= f)
        g = max(P[1, 17, 2], 0); L.append((b_ + V(-.3, .5, .6), 7, EMBER, 4.0 * g)); L.append((a + V(.2, .3, .6), 6, TEAL, 3.0 * max(P[0, 17, 2], 0)))
        if dark_r > .01 or rr > .1:                                  # blue comes from everywhere above A, red from the altar: faces carry both
            L.append((a + V(4, 9, -6), 60, (.16, .42, 1.2), 260 * dark_r)); L.append((a + V(-9, 5, 10), 46, (.10, .30, .9), 260 * dark_r)); L.append((V(-24, 26, -52), 150, (.12, .34, 1.1), 2300 * dark_r))
            if rr > .1: k = U_(rr / 30); L.append((V(0, 9, 22), 90, (1.5, .24, .09), 900 * k)); L.append((V(-16, 26, 34), 110, (1.4, .20, .08), 2600 * k)); L.append((V(18, 8, 16), 80, (1.5, .38, .13), 1300 * k))
        if t < 11 and 8.9 < t: L.append((a + V(-.9, .3, 2.0), 6, (.4, .75, 1.3), 5.5 * sm(9.3, 9.7, t)))
        if 'wheel' in lit: L.append((lit['wheel'] + V(-3, 2, 11), 34, (1., .80, .55), 210)); L.append((lit['wheel'] + V(0, 0, 3), 26, (1., .55, .16), 420 * lit['glyph']))
        if 20.4 < t < 29 and T is not None: ch = T[1, :3] * 6; L.append((ch + V(-15, 9, 20), 74, (.66, .82, 1.05), 850 * (.30 if 24.06 <= t < 24.76 else 1.))); L.append((ch + V(16, 2, -9), 60, (.95, .55, .28), 620 * (.5 if 24.06 <= t < 24.76 else 1.)))
        if bolt > .02: L.append((eye + V(-60, 90, -160) if t > 2 else V(-300, 700, 200), 900, (.75, .85, 1.3), 42000 * bolt))
        if 37 <= c: g = .3 * exp(-(c - 37) * .35); L.append((BOOM + V(0, 26, 0), 190, mix(VIOLET, V(.75, .72, .95), .45), 900 * g)); L.append((BOOM + V(0, 10, -60), 90, VIOLET, 260 * g)); L.append((V(-60, 90, 230), 500, (.55, .68, 1.), 5200))
        for h, p, r, col, k, d in ((T_HIT, V(0, 1.4, .8), 60, (1., .92, .95), 26, 11), (5.9, V(1, 1.6, .6), 12, (1., .9, .8), 26, 10), (T_AIR, V(-3.9, 8.3, -2.4), 40, (1., .9, .95), 240, 8), (T_CUT, V(0, 3, 1), 40, (1.3, .5, .4), 90, 8), (titan.SLAM, V(1.9, 3, 6), 40, (1., .7, .5), 90, 5),
                                   (T_PULL, V(12, 17, -30), 80, BLUE, 2600, 3), (T_CRASH, V(6, 15, -28), 50, (1., .7, .45), 420, 5), (T_CRUSH, V(9, 16, -24), 70, BLUE, 2200, 5), (T_FREE, titan.grip(min(max(t, 25.6), 34)) + V(0, 1, 2) if 27.5 < t < 28.5 else V(0, -99, 0), 40, (1.8, .5, .3), 900, 5), (T_FIST, HUB + V(.3, .4, .9), 12, (1., .95, 1.1), 60, 16)):
            if t >= h - .001: L.append((p, r, col, fire(h, k, d)))
        lamps += sorted((q for q in L if q[3] > .02), key=lambda q: -q[3] / (1 + (np.linalg.norm(np.asarray(q[0]) - mix(eye, at, .5 if far < 60 else 0)) / 9) ** 2) if t < 29 or N(33.7) < t < T_FAR else -q[3])[:6]
        ink = 0
        for h, _, style in HITS:                                     # impact frames, counted in output frames
            n = int(round((rf - h) * 60 + .01))
            if style == 1 and 0 <= n < 2: ink = 1 + n
            if style == 4 and 0 <= n < 3: ink = (4, 5, 6)[n]
            if style == 5 and 0 <= n < 3: ink = (4, 5, 7)[n]
        blast = None
        for h, k, p in ((T_HIT, .9, V(0, 1., 0)), (T_WALL, .5, V(-14, 6, -9)), (T_FIST, 1., HUB + V(.4, 0, 0)), (titan.SLAM, .5, V(1.9, 1, 3.7)), (T_FREE, .6, a), (N(T_FIRE), 1., core(T_FIRE)), (N(T_ARRIVE), .55, BOOM + V(0, 90, 0))):
            d = t - h
            if 0 <= d < .18: blast = (p, .09 * k * (1 - d / .18) ** 2)
        if N(33.76) < t < N(34.4): blast = (ALONG(reach(c) + 60, 0, 4.), .018)
        phantom = None; f = dive_clock(t) if t < 2.8 else 9
        if 1.50 < f < 2.06:                                          # both fighters slide past in the curtain wall
            phantom = P.copy(); d = mix(12.5, 6.2, (f - 1.50) / .50)
            for w, x0 in ((0, 7.4), (1, 5.0)):
                R0 = np.stack([P[w, i, :3] / np.linalg.norm(P[w, i, :3]) for i in (1, 2, 3)]); Q = np.stack([V(1, 0, 0), V(0, 0, -1), V(0, 1, 0)]).T @ R0; c0, c1 = P[w, 0, :3], V(x0, eye[1] - d, min(eye[2] - 2.2, 87.4))
                for i in [0, *range(4, 16), 21]: phantom[w, i, :3] = c1 + Q @ (P[w, i, :3] - c0)
                for i in (1, 2, 3): phantom[w, i, :3] = Q @ P[w, i, :3]
                phantom[w, 19, 3] = -900.
        D = sphere(t); dome = (*D, sm(16.02, 16.60, t)) if D else None; drop = None
        if 2.70 < t < T_HIT:                                         # both live reflections grow as the gap closes; at the end the air itself squeezes the water flat
            u = body(t); q = DROP(t); sq = sm(3.90, 3.945, t); r = .100 * sm(2.70, 2.95, t)
            drop = (q, r, .25 + .5 * sm(2.95, 2.75, t), tuple((V(0, 1.12, .34), u[w][0, :3] + V((1, -1)[w] * -.10, .12, 0)) for w in (0, 1)), sq, 0.)
        dark = 1. if T_DARK <= c < T_SPARK else 0.
        expo = 1.32 * (1 - .30 * hush) * (1. if not 10.6 < t < 17.5 else 1.12)
        expo *= mix(1., .60, sm(31.45, T_SPARK, c) * sm(32.3, T_SPARK, c)) if 31.4 < c < 32.4 else 1.          # the light is drawn in and given back, never switched off
        if N(T_POV) <= rf < T_FAR: expo *= 1.15
        if t < 1.1: expo *= 1.2
        if 15.98 < t < 16.62: expo *= 1.25
        if c >= 37: expo *= 1.45
        mirror = (-1., 0, 0, -10.) if 1.35 < (dive_clock(rf) if rf < 2.8 else 9) < 2.30 else None; gone = int(t >= 18.9)
        keep = [i for i in range(5) if not (i == 1 and gone) and t < N(T_BOOM)]; tt = c
        return dict(t=t, S=s, U=P, cam=(eye, at, fov, roll, None, up), dof=(.0, None), rack=(float(dof[0]) if dof[0] else 0., float(dof[1](t) if callable(dof[1]) else dof[1] or 1.)), crater=self.crater, lamps=lamps, props=pr, panes=self.panes[keep].reshape(-1, 14),
                    dust=np.concatenate(dust).astype('f4') if dust and not T_FAR <= rf < T_BOOM_F else np.zeros((0, 12), 'f4'), folds=folds(t, c), quake=(*BOOM, wc(T_BOOM)) if boom else (0, 0, 0, warp(T_HIT) if t >= T_HIT else 1e6), fuse=(0, 0, 0, 1e6),
                    titan=T, titan_scale=titan.SC, dome=dome, orbs=O, world=self.world(t, c, s, bolt, eye), dim=(1 - .985 * sm(30.05, 31.0, c)) * (1 - dark_r) * (1. if not far_ else 0.),
                    flash=.03 * exp(-(t - N(T_BOOM)) / .022) if 0 <= t - N(T_BOOM) < .3 else .16 * exp(-(t - T_HIT - .05) / .02) if .05 <= t - T_HIT < .2 else .5 * sm(33.69, 33.75, c) if 33.6 < c and rf < N(33.76) else .45 * exp(-(t - N(33.76)) / .011) if N(33.76) <= rf < N(33.9) else 0.,
                    ink=ink, blast=blast, black=dark, rays=(1 - .7 * hush) * (0. if t < 1.9 or 11.4 < t < 17.2 or T_FAR <= t < N(T_BOOM) else .25 if boom else 1.), exposure=expo, wash=sm(N(36.24) - .02, N(37.0) - .06, rf) if rf < N(37.0) else sm(N(37.0) + .85, N(37.0) + .02, rf), mirror=mirror, phantom=phantom, drop=drop, cloud=self.cloud(t, c, bolt), clean=T_FAR <= rf < T_BOOM_F, boom=(t - T_BOOM_F, front(t), tuple(BOOM)) if boom and t >= T_BOOM_F and rf < N(37) else None)
