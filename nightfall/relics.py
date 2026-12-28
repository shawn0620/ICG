"""Set pieces built from instanced meshes: the shrine, the eight-spoked wheel, the severed lamp, the road sign."""
from math import sin, cos, pi, exp
import numpy as np
import city
from city import V, rot

BONE, WOOD, STONE, TILE, GOLD = (.66, .62, .52), (.16, .022, .018), (.045, .040, .042), (.040, .030, .036), (1., .66, .22)
SHRINE = V(0, 0, -25)


def frame(z, up=(0, 1, 0)):
    """Rotation whose local y axis points along z (used to lay cylinders between two points)."""
    y = z / np.linalg.norm(z); x = np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def bar(b, p, q, r, col, mat, mesh='cyl', r2=None):
    p, q = np.asarray(p, 'f8'), np.asarray(q, 'f8')
    b.add(mesh, (p + q) / 2, (r, np.linalg.norm(q - p) / 2, r2 or r), col, mat, R=frame(q - p))


def tusk(b, pts, r):
    """A bone horn: overlapping ellipsoids along a curve, tapering to a point."""
    pts = [np.asarray(p, 'f8') for p in pts]
    n = 9
    c = lambda u: (1 - u) ** 2 * pts[0] + 2 * u * (1 - u) * pts[1] + u * u * pts[2]
    for i in range(n):
        p, q = c(i / n), c((i + 1) / n)
        k = r * (1 - .88 * (i + .5) / n)
        b.add('ball', (p + q) / 2, (k, np.linalg.norm(q - p) * .95, k), BONE, 10, R=frame(q - p))


def roof(b, y0, wide, deep, high, lift):
    """Sagging roof: every tile strip follows a concave slope and the eaves sweep up towards the corners."""
    nx, nv = 16, 6
    f = lambda u, v, sz: V(u * wide * (.66 + .34 * v), y0 + high * (1 - v) ** 1.75 + lift * abs(u) ** 3 * v * v, sz * deep * v)
    for sz in (-1, 1):
        for i in range(nx):
            for j in range(nv):
                u0, u1, v0, v1 = -1 + 2 * i / nx, -1 + 2 * (i + 1) / nx, j / nv, (j + 1) / nv
                a, c, d, e = f(u0, v0, sz), f(u1, v0, sz), f(u0, v1, sz), f(u1, v1, sz)
                X, Z = (c + e - a - d) / 2, (d + e - a - c) / 2
                x = X / np.linalg.norm(X); y = np.cross(Z, x) * (1 if sz > 0 else 1); y /= np.linalg.norm(y); z = np.cross(x, y)
                b.add('cube', (a + c + d + e) / 4, (np.linalg.norm(X) * .52, .085, np.linalg.norm(Z) * .54), np.array(TILE) * (1. if i % 2 else 1.5) * (.6 + .8 * ((i * 7 + j * 13) % 5) / 5), 17, R=np.stack([x, y, z], 1))
                if i % 2 == 0:
                    bar(b, (a + d) / 2 * 0 + a + V(0, .10, 0), d + V(0, .10, 0), .075, TILE, 17)
                if j == nv - 1:                                   # bone edging under the eaves
                    bar(b, d + V(0, -.12, 0), e + V(0, -.12, 0), .085, (.05, .010, .008), 16)
        for sx in (-1, 1): p = f(sx, 1, sz); bar(b, p, p + V(sx * .5, .55, sz * .3), .14, (.05, .03, .02), 11)
    for sx in (-1, 1):                                            # closed gable ends
        for j in range(nv):
            v = (j + .5) / nv; p = f(sx, v, 1); h = p[1] - y0
            b.add('cube', (p[0] - sx * .25, y0 + h / 2 - .05, 0), (.06, max(h / 2 - .05, .05), deep * v), WOOD, 1)
    r = wide * .66
    for i in range(15):                                           # ridge tiles and corroded finials
        x = -r + 2 * r * i / 14; b.add('cube', (x, y0 + high + .12, 0), (r / 14 * .95, .16 + .05 * (i % 2), .20), TILE, 17)
    for sx in (-1, 1): bar(b, (sx * r, y0 + high, 0), (sx * (r + .3), y0 + high + .9, 0), .16, (.10, .055, .02), 11)


def shrine():
    """The red altar: four stacked storeys of rotten timber on a broken plinth, about 17 m wide and 24 m tall, faces +z."""
    b = city.Batch(); r = np.random.default_rng(1313); LACQ, ROT, ROCK, RUST, OLD = (.085, .012, .009), (.030, .017, .012), (.040, .035, .034), (.075, .034, .018), (.30, .19, .07)
    gone = lambda p: r.random() < p                                        # parts that fell off long ago
    for i, (w, d) in enumerate(((9.4, 7.4), (8.4, 6.4), (7.4, 5.4), (6.6, 4.7))):      # plinth of separate, shifted blocks
        n = int(w * 1.6)
        for q in range(n):
            x = -w + (q + .5) * 2 * w / n
            for z in (-d, d):
                if not gone(.06): b.add('cube', (x + r.normal(0, .03), .42 + .84 * i, z + r.normal(0, .07)), (w / n * .97, .42, .5), np.array(ROCK) * r.uniform(.6, 1.5), 17, yaw=r.normal(0, .02), roll=r.normal(0, .015))
        b.add('cube', (0, .40 + .84 * i, 0), (w - .1, .40, d - .1), ROCK, 17); b.add('cube', (0, .80 + .84 * i, d + .1), (w, .045, .5), RUST, 16)
    for i in range(11):                                                   # worn stairs, sunken in the middle
        for x in (-2.0, -.7, .7, 2.0): b.add('cube', (x, .15 + .31 * i - .05 * (abs(x) < 1), 10.2 - .30 * i), (.66, .16, .30), np.array(ROCK) * r.uniform(.8, 1.7), 17, roll=r.normal(0, .02))
    for sx in (-1, 1): b.add('cube', (sx * 2.95, 1.9, 8.7), (.26, .5, 2.2), ROCK, 17, pitch=-.80)
    y0 = 3.36
    for lv, (w, d, h, k) in enumerate(((5.6, 3.9, 5.2, 1.), (4.3, 3.0, 3.6, .80), (3.1, 2.2, 2.9, .62), (1.9, 1.4, 2.3, .44))):
        xs = np.linspace(-w, w, 6 if lv < 2 else 4)
        for x in xs:
            for z in (-d, d) if lv else (-d, 0, d):
                if z == 0 and abs(x) < w - .1: continue
                rad = .30 * k; b.add('cyl', (x, y0 + h / 2, z), (rad, h / 2, rad), np.array(LACQ) * r.uniform(.7, 1.5), 16, roll=r.normal(0, .008))
                for y in (.12, .5, h - .5, h - .15): b.add('cyl', (x, y0 + y, z), (rad * 1.16, .07 * k, rad * 1.16), OLD if y < .2 else RUST, 11)
                b.add('cube', (x, y0 + .06, z), (rad * 1.7, .14, rad * 1.7), ROCK, 17)
                for q in range(3):                                         # bracket sets under every eave
                    e = .34 * k + .26 * k * q; yy = y0 + h + .10 * k + .24 * k * q; b.add('cube', (x, yy, z), (e, .085 * k, .10 * k), ROT, 16); b.add('cube', (x, yy, z + np.sign(z) * .1 * q), (.10 * k, .085 * k, e), ROT, 16)
                    for s in (-1, 1): b.add('cube', (x + s * e * .9, yy + .12 * k, z), (.13 * k, .06 * k, .13 * k), LACQ, 16)
        for z in (-d, d):
            for y, t_ in ((h - .35, .20), (h - 1.0, .10), (.55, .08)):
                for a, c in zip(xs, xs[1:]):
                    if not gone(.10): b.add('cube', ((a + c) / 2, y0 + y, z), ((c - a) / 2, t_ * k, .11 * k), LACQ, 16, roll=r.normal(0, .012))
                    if t_ == .10: [b.add('cube', (a + (c - a) * u, y0 + h - .68, z), (.028, .26, .03), ROT, 16) for u in np.linspace(.1, .9, 7) if not gone(.22)]     # transom lattice
            for a, c in zip(xs, xs[1:]):
                if lv and not gone(.18): [b.add('cube', (a + (c - a) * u, y0 + .9 * k + .2, z), (.026, .55 * k, .026), ROT, 16) for u in np.linspace(.08, .92, 9) if not gone(.15)]
        for x in (-w, w): b.add('cube', (x, y0 + h - .35, 0), (.12 * k, .20 * k, d), LACQ, 16); b.add('cube', (x * .985, y0 + h * .45, -d * .5), (.05, h * .42, d * .46), ROT, 16)
        b.add('cube', (0, y0 + h * .46, -d * .9), (w * .96, h * .44, .08), ROT, 16); b.add('cube', (0, y0 + .04, 0), (w + .5 * k, .10, d + .5 * k), ROT, 16)
        roof(b, y0 + h + .75 * k, (w + 3.1 * k) * 1.02, d + 2.7 * k, 1.75 * k + (1.1 if lv == 3 else 0), 1.35 * k)
        for s in (-1, 1):                                                   # bells and chains at the corners
            p = V(s * (w + 3.0 * k), y0 + h + 1.35 * k, d + 2.5 * k); [b.add('ring', p - V(0, .16 * q, 0), (.07, .10, .10), RUST, 11, yaw=pi / 2 * (q % 2)) for q in range(5 + 4 * (s > 0))]; b.add('cyl', p - V(0, 1.1 + .6 * (s > 0), 0), (.17 * k + .06, .24 * k + .06, .17 * k + .06), OLD, 11)
        y0 += h + 1.55 * k
    for i in range(9):                                                    # hall: carved slab, offerings of broken blades, two coals that still glow
        b.add('cube', ((i - 4) * .55, 5.0 + .4 * sin(i * 1.3), -2.6), (.23, 1.5 + .3 * cos(i * 2.), .10), RUST, 11)
    for x in (-1.6, 1.6): b.add('cyl', (x, 4.0, 2.2), (.40, .55, .40), OLD, 11); b.add('ball', (x, 4.55, 2.2), (.30, .12, .30), (3.6, .55, .10), 3)
    for i in range(46):                                                   # black rock torn up with it, and blades standing in it
        a = r.uniform(0, 6.28); R = r.uniform(9.5, 17); z = r.uniform(.5, 2.4); p = V(cos(a) * R, -.2, sin(a) * R * .9)
        if p[2] > 6 and abs(p[0]) < 4.4: continue
        b.add('ball', p, (z, z * r.uniform(.5, 1.5), z), np.array(ROCK) * .5, 5, yaw=a, pitch=r.normal(0, .3))
        if i % 2: h = r.uniform(1.5, 4.2); b.add('cube', p + V(0, h * .6, 0), (.13, h, .028), (.16, .13, .12), 2, yaw=r.uniform(0, 3), roll=r.normal(0, .30)); b.add('cube', p + V(0, h * 1.35, 0), (.30, .04, .05), OLD, 11, yaw=a)
    return b.arrays()


def moved(arrays, off, scale=1., yaw=0.):
    """The same instances, turned about y, scaled about the origin and carried to `off`."""
    R = rot(yaw); out = {}
    for k, a in arrays.items():
        a = a.copy()
        for c in (0, 3, 6): a[:, c:c + 3] = a[:, c:c + 3] @ R.T * scale
        a[:, 9:12] = a[:, 9:12] @ R.T * scale + off; out[k] = a.astype('f4')
    return out


def wheel(b, w, k_=1., lit=()):
    """Eight-spoked wheel: nested rims of different depth and tilt-free bevels, collars, bolts, carved nodes (material 11/13 = engraved bronze/dark gold)."""
    c, r, u, n, a = w
    R = np.stack([r, u, n], 1); OLD, DEEP = (.62, .40, .15), (.34, .20, .085)
    for rad, thick, col in ((.92, 1.25, OLD), (.985, .62, DEEP), (.845, .62, DEEP), (.62, .50, OLD), (.50, .85, OLD), (.445, .45, DEEP), (.27, .95, OLD), (.20, .55, DEEP)):
        b.add('ring', c, (rad * k_, rad * k_, thick * k_), col, 11, R=R)
    for s in (-1, 1): b.add('ring', c + n * s * .062 * k_, (.90 * k_, .90 * k_, .30 * k_), DEEP, 11, R=R); b.add('ring', c + n * s * .05 * k_, (.965 * k_, .965 * k_, .22 * k_), OLD, 11, R=R)
    b.add('ball', c, (.155 * k_, .155 * k_, .19 * k_), OLD, 11, R=R); b.add('ball', c + n * .17 * k_, (.07 * k_, .07 * k_, .05 * k_), DEEP, 11, R=R)
    for i in range(8):
        k = a + i * pi / 4; d = (r * cos(k) + u * sin(k)); t = (u * cos(k) - r * sin(k)); g = lit[i] if len(lit) else 0.
        bar(b, c + d * .17 * k_, c + d * .90 * k_, .034 * k_, OLD, 11, r2=.048 * k_)
        for s in (-1, 1): bar(b, c + (d * .24 + t * s * .035) * k_, c + (d * .84 + t * s * .018) * k_, .011 * k_, DEEP, 11)       # fluted edges
        Q = np.stack([t, d, n], 1)
        for q, z in ((.30, .060), (.50, .078), (.66, .055), (.82, .070)): b.add('cube', c + d * q * k_, (z * k_, .016 * k_, z * .95 * k_), DEEP if q != .5 else OLD, 11, R=Q)   # collars
        m = 1.25 if i == 0 else 1.
        b.add('ball', c + d * 1.06 * k_, (.105 * m * k_, .125 * m * k_, .105 * m * k_), OLD, 11, R=Q); b.add('ring', c + d * 1.05 * k_, (.105 * m * k_, .105 * m * k_, .30 * k_), DEEP, 11, R=np.stack([t, n, d], 1))
        tusk_ = c + d * (1.06 + .115 * m) * k_; b.add('ball', tusk_, (.030 * k_, .085 * m * k_, .030 * k_), DEEP, 11, R=Q)
        b.add('cube', c + (d * .92) * k_ + n * .098 * k_, (.042 * k_, .030 * k_, .012 * k_), np.array((1., .52, .14)) * (.05 + 5.5 * g), 3, R=Q)       # glyph inlay: wakes in turn after a click
        for j in (1, 2, 3):
            e = k + j * pi / 16; q = r * cos(e) + u * sin(e); b.add('ball', c + q * .92 * k_ + n * .088 * k_, (.018 * k_,) * 3, DEEP, 11, R=R)      # studs


LAMP = V(-6.3, 0, -4.6)


def lamp(b, s, cut, land):
    """Street lamp beside A. After the cut the upper part slides, topples and stays where it fell."""
    D = city.DARK
    h = 1.45
    b.add('cyl', LAMP + V(0, .09, 0), (.26, .09, .26), city.CONC, 1)
    b.add('cyl', LAMP + V(0, h / 2, 0), (.085, h / 2, .085), D, 2)
    g = s - cut
    ang, drop, sl = 0., 0., 0.
    if g > 0:
        T = land - cut
        sl = .16 * min(g / .12, 1.); u = np.clip((g - .10) / (T - .10), 0, 1)
        ang = 1.50 * u ** 2.6
        if g > T: ang += .10 * exp(-(g - T) * 6) * abs(sin((g - T) * 16)) * -1
        drop = (h - .12) * u ** 2.2
    d = V(-.96, 0, -.28); d /= np.linalg.norm(d); ax = np.cross(V(0, 1, 0), d)
    c, q = cos(ang), sin(ang)
    R = np.array([[c + ax[0] ** 2 * (1 - c), -ax[2] * q, ax[0] * ax[2] * (1 - c)], [ax[2] * q, c, -ax[0] * q], [ax[0] * ax[2] * (1 - c), ax[0] * q, c + ax[2] ** 2 * (1 - c)]])
    O = LAMP + V(0, h - drop, 0) + d * sl
    p = lambda *v: O + R @ V(*v)
    b.add('cyl', p(0, 2.7, 0), (.085, 2.7, .085), D, 2, R=R)
    b.add('cube', p(.75, 5.35, 0), (.80, .045, .045), D, 2, R=R)
    if g <= 0 or (g < .5 and sin(g * 90) > 0): on = 1.
    else: on = .015
    b.add('cube', p(1.5, 5.28, 0), (.36, .05, .13), np.array([5.5, 4.6, 3.3]) * on, 3, R=R)
    return p(1.5, 5.1, 0), on


def sign(b, p, R):
    """Round road sign on its pole; p is the plate."""
    b.add('cyl', p, (.40, .02, .40), (.02, .16, .50), 1, R=R @ rot(0, pi / 2, 0))
    b.add('ring', p, (.40, .40, .5), (.7, .7, .7), 1, R=R)
    b.add('cube', p + R @ V(0, 0, .03), (.055, .22, .008), (.8, .8, .8), 1, R=R)
    b.add('cube', p + R @ V(.09, .13, .03), (.045, .13, .008), (.8, .8, .8), 1, R=R @ rot(0, 0, .75)); b.add('cube', p + R @ V(-.09, .13, .03), (.045, .13, .008), (.8, .8, .8), 1, R=R @ rot(0, 0, -.75))
    b.add('cyl', p - R @ V(0, 1.05, .04), (.03, 1.05, .03), city.STEEL, 2, R=R)
