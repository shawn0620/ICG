"""Static world: unit meshes, WFC city, streets, the lobby and everything that can break."""
from math import sin, cos, pi
import numpy as np
import wfc

LOT = 20.
V = lambda *p: np.array(p, dtype='f8')


# --- unit meshes: interleaved position + normal ------------------------------
def cube():
    out = []
    for axis in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[axis] = s
            u, v = np.roll(np.eye(3), axis, 0)[1:] if False else (np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3])
            q = [n - u - v, n + u - v, n + u + v, n - u + v]
            for i in (0, 1, 2, 0, 2, 3):
                out.append(np.r_[q[i], n])
    return np.array(out, 'f4')


def cylinder(k=20):
    out = []
    for i in range(k):
        a, b = 2 * pi * i / k, 2 * pi * (i + 1) / k
        p, q = V(cos(a), 0, sin(a)), V(cos(b), 0, sin(b))
        up = V(0, 1, 0)
        for v, n in ((p - up, p), (q - up, q), (q + up, q), (p - up, p), (q + up, q), (p + up, p),
                     (up, up), (p + up, up), (q + up, up), (-up, -up), (p - up, -up), (q - up, -up)):
            out.append(np.r_[v, n])
    return np.array(out, 'f4')


def sphere(a=18, b=12):
    f = lambda i, j: V(sin(pi * j / b) * cos(2 * pi * i / a), cos(pi * j / b), sin(pi * j / b) * sin(2 * pi * i / a))
    out = []
    for i in range(a):
        for j in range(b):
            for p in (f(i, j), f(i + 1, j), f(i + 1, j + 1), f(i, j), f(i + 1, j + 1), f(i, j + 1)):
                out.append(np.r_[p, p])
    return np.array(out, 'f4')


def torus(k=48, m=10, r=.075):
    f = lambda i, j: (V(cos(2 * pi * i / k), sin(2 * pi * i / k), 0), 2 * pi * j / m)
    def v(i, j):
        d, b = f(i, j); n = d * cos(b) + V(0, 0, sin(b)); return np.r_[d + n * r, n]
    return np.array([v(*q) for i in range(k) for j in range(m) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1))], 'f4')


def globe(level=3):
    """Icosphere directions; dome.geom turns each face into a slab of black glass."""
    g = (1 + 5 ** .5) / 2
    p = [V(*q) / np.hypot(1, g) for q in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    T = [[p[i] for i in f] for f in F]
    n = lambda q: q / np.linalg.norm(q)
    for _ in range(level):
        T = [t for a, b, c in T for ab, bc, ca in [(n(a + b), n(b + c), n(c + a))] for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
    return np.array(T, 'f4').reshape(-1, 3)


def broken(seed, flat=False, _dir=[]):
    """A piece of something that broke: the space inside a handful of random fracture planes, its arrises crushed round, its faces rough.
    flat: a piece of floor slab, two cast faces and a ragged outline."""
    if not _dir: _dir.append(globe(4).astype('f8'))
    d, r = _dir[0], np.random.default_rng(seed + 40)
    if flat: a = np.sort(r.uniform(0, 2 * pi, 9)); N_ = [(cos(q), r.uniform(-.35, .35), sin(q)) for q in a]; D = list(r.uniform(.62, 1.0, 9)); N_ += [(0, 1, 0), (0, -1, 0)]; D += [.97, .97]
    else: N_ = list(r.normal(size=(13, 3))) + [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)]; D = list(r.uniform(.60, .95, 13)) + [.95] * 6
    N_ = np.array(N_, 'f8'); N_ /= np.linalg.norm(N_, axis=1)[:, None]; k = np.maximum(d @ N_.T, 1e-3) / np.array(D)
    rad = (k ** 26).sum(1) ** (-1 / 26)                                 # soft minimum over the planes: 26 decides how worn the edges are
    p = d * rad[:, None]
    for f, g in ((3.1, .045), (7.3, .026), (17., .012)):                # three sizes of roughness
        w, o = r.normal(size=(5, 3)) * f, r.uniform(0, 6.28, 5); p = p * (1 + g * (np.abs(np.sin(p @ w.T + o)).mean(1) - .6) * (1.6 if flat else 2.2))[:, None]
    t = p.reshape(-1, 3, 3); fn = np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0); fn *= np.sign((fn * d).sum(1))[:, None]
    _, inv = np.unique(np.round(d, 5), axis=0, return_inverse=True); inv = inv.ravel(); s = np.zeros((inv.max() + 1, 3)); np.add.at(s, inv, fn); n = s[inv]
    return np.c_[p, n / np.linalg.norm(n, axis=1)[:, None]].astype('f4')


CAR = V(2.2, .80, .90)                         # half size of the car the three meshes below are cut from


def loft(stations, arc=(0., 2 * pi), k=28, m=44, power=3.4):
    """Skin over cross sections (x, floor, top, half width, how much narrower at the top). Panels pressed from sheet, not boxes."""
    s = np.array(stations, 'f8'); u = np.linspace(0, 1, m); u = .5 - .5 * np.cos(pi * u); x = s[0, 0] + (s[-1, 0] - s[0, 0]) * u; f = [np.interp(x, s[:, 0], s[:, i]) for i in range(1, 5)]
    f = [np.convolve(np.pad(q, 2, 'edge'), (.1, .2, .4, .2, .1), 'valid') for q in f]; lo, hi, w, tp = (q[:, None] for q in f)
    a = np.linspace(*arc, k + 1)[None]; c, d = np.cos(a), np.sin(a); y = np.sign(d) * np.abs(d) ** (2 / power); z = np.sign(c) * np.abs(c) ** (2 / power)
    p = np.stack([np.broadcast_to(x[:, None], (m, k + 1)), (lo + hi) / 2 + (hi - lo) / 2 * y, w * z * (1 - tp * (y * .5 + .5))], -1) - (0, .80, 0); p /= CAR
    q = p * CAR; du, dv = np.gradient(q, axis=0), np.gradient(q, axis=1)
    if arc[1] - arc[0] > 6: dv[:, 0] = dv[:, -1] = q[:, 1] - q[:, -2]
    n = np.cross(dv, du); mid = q.mean((0, 1)); n *= np.sign(((q - mid) * n).sum(-1).sum()); n = n * CAR; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; v = np.concatenate([p, n], -1)
    out = [np.stack([v[:-1, :-1], v[1:, :-1], v[1:, 1:], v[:-1, :-1], v[1:, 1:], v[:-1, 1:]], 2).reshape(-1, 6)]
    if arc[1] - arc[0] > 6:
        for e, sx in ((0, -1), (-1, 1)): c_ = np.r_[p[e].mean(0), sx, 0, 0]; r = v[e].copy(); r[:, 3:] = sx, 0, 0; out.append(np.stack([np.broadcast_to(c_, r[1:].shape), r[:-1], r[1:]], 1).reshape(-1, 6))
    return np.concatenate(out).astype('f4')


SHELL = [(-2.16, .36, .60, .70, .02), (-2.08, .26, .80, .80, .05), (-1.75, .22, .90, .87, .08), (-1.3, .20, .92, .89, .08), (0, .20, .90, .90, .06), (.85, .20, .90, .89, .08), (1.3, .20, .85, .88, .10), (1.8, .22, .76, .85, .12), (2.08, .28, .64, .77, .10), (2.17, .38, .54, .66, .02)]
GLASS = [(-1.62, .70, .88, .78, .02), (-1.1, .70, 1.34, .82, .22), (-.6, .70, 1.455, .83, .25), (0, .70, 1.46, .83, .25), (.30, .70, 1.39, .83, .23), (1.02, .70, .86, .80, .04)]
MESH = dict(carbody=lambda: loft(SHELL), carglass=lambda: loft(GLASS, power=5.), carroof=lambda: loft([(-1.12, .70, 1.35, .83, .22), (-.6, .70, 1.475, .84, .25), (0, .70, 1.48, .84, .25), (.28, .70, 1.415, .84, .235)], (.80, pi - .80), power=5.), cube=cube, cyl=cylinder, ball=sphere, ring=torus, **{f'rock{i}': (lambda i=i: broken(i)) for i in range(7)}, **{f'slab{i}': (lambda i=i: broken(20 + i, True)) for i in range(4)})
FACES = {(1, 4): 236., (-1, 4): 128., (1, 6): 88., (-1, 2): 58., (1, 1): 66., (-1, 1): 44., (-1, -1): 80.}   # lots the camera travels along
# Buildings that get severed: index, y = h + a (x - cx) + b (z - cz). They are stored as two clipped halves; the top one can slide.
CUTS = {(-1, -1): (0, 56., -2.6, .0), (1, -2): (1, 19.0, .34, -.10), (-1, -3): (2, 21.5, -.36, .08), (1, -3): (3, 23., .30, -.08), (-1, -4): (4, 18.5, -.32, .10), (1, -5): (5, 24., .36, .06)}
lower, upper = lambda j: .1 * j + .03, lambda j: .1 * j + .08       # which half an instance belongs to travels in the fraction of its material id


class Batch:
    """Instances grouped by mesh. Each row: three scaled axes, origin, colour + material."""
    def __init__(self):
        self.rows = {}

    def add(self, mesh, pos, half, col, mat=1, yaw=0., pitch=0., roll=0., R=None):
        if R is None:
            R = rot(yaw, pitch, roll)
        A = (R * np.asarray(half, 'f8')).T
        if mesh == 'ball' and mat == 5: self.k = getattr(self, 'k', 0) + 1; mesh = f'rock{self.k * 5 % 7}'
        self.rows.setdefault(mesh, []).append(np.r_[A.ravel(), pos, col, mat])

    def arrays(self):
        return {k: np.array(v, 'f4') for k, v in self.rows.items()}


def rot(yaw=0., pitch=0., roll=0.):
    cy, sy, cp, sp, cr, sr = cos(yaw), sin(yaw), cos(pitch), sin(pitch), cos(roll), sin(roll)
    return (np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
            @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]))


STEEL, DARK, CONC = (.10, .11, .12), (.03, .033, .038), (.17, .17, .175)
SIGN = V(10.7, 7.6, -9.45)                      # the sign that falls in the last shot
PANES = [(10 + 4 * i, 14 + 4 * i) for i in range(5)]   # lobby glass bays along z = -10
TABLE = V(17.2, 0, -14.6)
SOFA = V(14.6, 0, -15.9)


HEIGHTS = {}


def build():
    rng = np.random.default_rng(77)
    b = Batch()
    b.add('cube', (0, -.5, 0), (1100, .5, 1100), (0, 0, 0), 20)
    plan = wfc.plan()
    c = plan.shape[0] // 2
    towers = []; HEIGHTS.clear()
    for j in range(plan.shape[0]):
        for i in range(plan.shape[1]):
            k = plan[j, i]
            if k < wfc.LOW:
                continue
            x, z = (i - c) * LOT, (j - c) * LOT
            h = {wfc.LOW: rng.uniform(9, 15), wfc.MID: rng.uniform(24, 40), wfc.TOWER: rng.uniform(52, 92)}[k]
            col = np.array([.115, .118, .125]) * rng.uniform(.55, 1.25) + rng.uniform(-.008, .012, 3)
            if (i - c, j - c) == (1, -1):          # hollow lobby below, offices above
                h = 5.2 + 3.5 * 8
                b.add('cube', (x, (h + 5.0) / 2, z), (10, (h - 5.0) / 2, 10), (.13, .135, .145), 4)
                continue
            w = 10 if max(abs(i - c), abs(j - c)) == 1 else rng.uniform(8.6, 9.9)
            cut = CUTS.get((i - c, j - c))
            if cut: h = max(h, cut[1] + 14); w = 10
            if (i - c, j - c) in FACES: h = FACES[i - c, j - c]; w = 10
            h = 5.2 + 3.5 * round((h - 5.2) / 3.5)
            top = upper(cut[0]) if cut else 0.; HEIGHTS[i - c, j - c] = h
            for m in ((4 + lower(cut[0]), 4 + top) if cut else (4,)):
                b.add('cube', (x, h / 2, z), (w, h / 2, w), col, m)
            if h > 45:                             # stepped crown
                b.add('cube', (x, h + 5.25, z), (w * .7, 5.25, w * .7), col * .9, 4 + top)
                towers.append((x, h + 10.5, z))
            for _ in range(3):                     # roof plant
                b.add('cube', (x + rng.uniform(-6, 6), h + .8, z + rng.uniform(-6, 6)), (rng.uniform(.6, 1.8), .9, rng.uniform(.6, 1.6)), DARK, 1 + top)
    for x, y, z in towers:                         # aircraft lights
        b.add('cyl', (x, y + 3, z), (.08, 3, .08), DARK, 2)
        b.add('ball', (x, y + 6.1, z), (.35, .35, .35), (5., .25, .12), 3)
    skyline(b, rng)
    overpass(b)
    dress(b, np.random.default_rng(404))
    street(b, rng)
    clutter(b, np.random.default_rng(1207))
    lobby(b)
    furniture(b, sofa=(SOFA, 0., 0.), chairs=[(V(15.9, 0, -13.3), .5, 0.), (V(18.6, 0, -15.6), 3.0, 0.), (V(16.0, 0, -15.9), 2.4, 0.)])
    return b


def dress(b, rng):
    """Everything people bolt onto buildings, on the faces that look at the two central streets."""
    PIPE, RUST, UNIT, RAIL = (.12, .12, .125), (.10, .065, .045), (.26, .265, .26), (.09, .092, .10)
    hues = [(.75, .16, .13), (.12, .34, .62), (.86, .80, .68), (.80, .48, .10), (.10, .42, .30), (.55, .12, .32), (.82, .82, .80), (.06, .07, .10)]
    faces = [((s, k), V(s * 10, 0, k * 20), V(-s, 0, 0)) for s in (-1, 1) for k in (*range(-5, 0), *range(1, 7))] + [((k, s), V(k * 20, 0, s * 10), V(0, 0, -s)) for s in (-1, 1) for k in (*range(-5, 0), *range(1, 6))]
    for lot, o, n in faces:
        H = HEIGHTS.get(lot)
        if H is None or lot == (1, -1) and n[2]: continue
        t = np.cross(V(0, 1, 0), n); R = np.stack([t, V(0, 1, 0), n], 1); cut = CUTS.get(lot); hero = lot == (-1, -1) and abs(n[2]) > .5; glass = lot == (1, 1) and abs(n[0]) > .5
        def put(mesh, u, y, d, half, col, mat, Q=None):
            p = o + t * u + n * d + V(0, y, 0); part = 0.
            if cut: j, h, ax, bz = cut; part = lower(j) if y < h + ax * (p[0] - lot[0] * LOT) + bz * (p[2] - lot[1] * LOT) else upper(j)
            b.add(mesh, p, half, col, mat + part, R=R if Q is None else R @ Q)
        for u in ((-9.7,) if hero else (-9.7, 9.6)):               # downpipes with brackets, in storey lengths
            for y in np.arange(1.7, min(H, 60) - 1.6, 3.5): put('cyl', u, y, .12, (.065, 1.72, .065), PIPE, 2); put('cube', u, y + 1.5, .08, (.12, .03, .09), RUST, 2)
        for y in np.arange(5.2, min(H, 75), 3.5 * rng.integers(2, 5)): put('cube', 0, y, .07, (9.98, .09, .13), np.array(CONC) * rng.uniform(.6, 1.1), 1)      # string courses: real shadow lines
        for u in np.arange(-8, 8.1, 16 / 3): put('cube', u, min(H, 60) / 2 + 2.6, .05, (.11, min(H, 60) / 2 - 2.6, .10), np.array(CONC) * .7, 2) if lot[0] % 2 and not hero else None
        if hero: continue
        lo = 9.5 if glass else 6.
        for _ in range(rng.integers(5, 12)):                       # condensers on brackets
            u, y = -7.8 + 2.6 * rng.integers(0, 7), lo + .55 + 3.5 * rng.integers(0, max(int((min(H, 42) - 8) / 3.5), 1))
            put('cube', u, y, .36, (.44, .31, .19), np.array(UNIT) * rng.uniform(.55, 1.), 1); put('cyl', u + .1, y, .56, (.23, .012, .23), (.03, .03, .032), 2, rot(0, pi / 2)); put('cube', u, y - .35, .3, (.40, .025, .27), RUST, 2); put('cyl', u - .36, y - 1.3, .08, (.022, 1.3, .022), PIPE, 1)
        for _ in range(rng.integers(1, 4)):                        # projecting signs: seen edge-on down the whole street
            u, h_, y = rng.choice([-8.9, -5.2, 5.4, 8.8]), rng.uniform(1.5, 3.6), rng.uniform(lo + 3, 17); d = .30 + rng.uniform(.55, .85)
            put('cube', u, y, d, (d - .25, h_, .13), hues[rng.integers(8)], 15, rot(pi / 2)); put('cube', u, y + h_ * .8, .2, (.03, .03, .25), RUST, 2); put('cube', u, y - h_ * .8, .2, (.03, .03, .25), RUST, 2)
        if not glass and rng.random() < .75:                      # shop fascia, awning, posters
            put('cube', rng.uniform(-3, 3), 4.55, .22, (rng.uniform(2.6, 5.), .42, .16), hues[rng.integers(8)], 15); u = rng.uniform(-6, 6); put('cube', u, 3.6, .75, (1.9, .03, .72), hues[rng.integers(6)], 7, rot(0, .32))
            for q in range(rng.integers(2, 6)): put('cube', 7.4 + .52 * (q % 3), 1.2 + .8 * (q // 3), .03, (.22, .32, .012), np.array(hues[rng.integers(8)]) * .5, 15.0, rot(0, 0, rng.normal(0, .05)))
        if rng.random() < .34 and H > 20 and not glass:              # steel fire escape: landings, rails, flights
            u = rng.choice([-4.2, 3.8])
            for q in range(int(min(H - 6, 30) / 3.5)):
                y = 5.4 + 3.5 * q; put('cube', u, y, .62, (1.7, .03, .55), RUST, 2); put('cube', u, y + 1., 1.15, (1.7, .02, .02), RAIL, 2); put('cube', u, y + .55, 1.15, (1.7, .014, .014), RAIL, 2)
                for x in (-1.68, -.56, .56, 1.68): put('cube', u + x, y + .5, 1.15, (.018, .5, .018), RAIL, 2)
                for d in (.35, .85): put('cube', u, y + 1.75, d, (2.1, .05, .02), RUST, 2, rot(0, 0, .82 * (-1) ** q))
                for x in np.arange(-1.2, 1.3, .3): put('cube', u + x, y + 1.75 + x * .93 * 1.07 * (-1) ** q, .6, (.12, .012, .26), RUST, 2)
        elif rng.random() < .5 and not glass:                      # maintenance gallery
            y = 5.3 + 3.5 * rng.integers(1, 5); put('cube', 0, y, .5, (9.4, .05, .48), np.array(CONC) * .8, 1); [put('cube', 0, y + k, .95, (9.4, .018, .018), RAIL, 2) for k in (.45, .95)]; [put('cube', x, y + .5, .95, (.018, .48, .018), RAIL, 2) for x in np.arange(-9.3, 9.4, 1.33)]
        for _ in range(3): put('cube', rng.uniform(-8, 8), rng.uniform(lo, min(H, 30)), .06, (.35, .22, .05), (.05, .05, .055), 1)                   # vents
        if H < 60:                                                # roof edge: rail, tank, ducts
            put('cube', 0, H + .45, -.15, (9.9, .45, .12), np.array(CONC) * .8, 1); [put('cube', x, H + 1.3, -.15, (.02, .42, .02), RAIL, 2) for x in np.arange(-9.6, 9.7, 1.6)]; put('cube', 0, H + 1.7, -.15, (9.7, .02, .02), RAIL, 2)
            u = rng.uniform(-6, 6); put('cyl', u, H + 2.6, -3., (1.2, 1.2, 1.2), (.20, .19, .17), 1); [put('cube', u + a, H + .7, -3 + c, (.05, .7, .05), RUST, 2) for a in (-.8, .8) for c in (-.8, .8)]; put('cube', u + 4, H + 1.1, -4, (.5, .4, 2.6), UNIT, 2)
    span = [V(-7.7, 0, z) for z in np.arange(15, 126, 18.5)]         # poles and sagging wires on the west pavement
    for p in span:
        b.add('cyl', p + V(0, 4.6, 0), (.13, 4.6, .13), (.15, .15, .148), 1); b.add('cube', p + V(0, 8.6, 0), (.95, .05, .05), RUST, 2); b.add('cube', p + V(0, 7.7, 0), (.7, .04, .04), RUST, 2); b.add('cyl', p + V(.42, 7.0, 0), (.24, .42, .24), (.17, .175, .18), 1)
    for p, q in zip(span, span[1:]):
        for dx, y in ((-.9, 8.7), (-.3, 8.7), (.9, 8.7), (.6, 7.8), (-.5, 7.4)):
            pts = [p + (q - p) * u + V(dx, y - 1.9 * u * (1 - u) * (1.2 + .3 * dx), 0) for u in np.linspace(0, 1, 8)]
            for a, c in zip(pts, pts[1:]):
                d = c - a; L = np.linalg.norm(d); b.add('cube', (a + c) / 2, (.013, .013, L / 2), (.012, .012, .013), 1, pitch=-float(np.arcsin(d[1] / L)))
    for x, z0, z1 in ((-7.05, 13, 60), (7.05, 34, 58), (-7.05, -62, -14), (7.05, 72, 120), (-7.05, 72, 120)):          # guard rails
        for z in np.arange(z0, z1, 2.): b.add('cyl', (x, .42, z), (.045, .42, .045), (.42, .42, .40), 2); [b.add('cube', (x, y, z + 1), (.02, .035, 1.), (.40, .40, .385), 2) for y in (.42, .78)]


def clutter(b, rng):
    """What collects on a pavement: bags, crates, cabinets, bins, bollards, cones, pallets, dishes, cable bundles, washing. Kept off the road, where the fight is."""
    BAG, RUST, WOOD, CARD = (.012, .013, .016), (.10, .055, .035), (.12, .085, .05), (.21, .15, .09)
    sides = [(lambda u, d, sg=sg: V(sg * d, 0, u), pi / 2, 1) for sg in (-1, 1)] + [(lambda u, d, sg=sg: V(u, 0, sg * d), 0., 0) for sg in (-1, 1)]
    for at, yaw, av in sides:
        for u in np.concatenate([np.arange(12.5, 124 if av else 86, 2.3), -np.arange(12.5, 96, 2.3)]):
            p = at(u + rng.uniform(-.7, .7), rng.uniform(9.0, 9.35)); k = rng.random(); a = yaw + rng.normal(0, .12)
            if 9.5 < p[0] < 31 and -31 < p[2] < -8.4: continue                            # the lobby front stays clear
            if k < .22:                                                                   # rubbish bags in a heap
                for _ in range(rng.integers(2, 7)): s = rng.uniform(.18, .34); b.add('ball', p + V(rng.normal(0, .38), s * .72, rng.normal(0, .30)), (s * 1.15, s * .85, s), BAG if rng.random() < .75 else (.10, .11, .12), 9, yaw=rng.uniform(0, 6), roll=rng.normal(0, .3))
            elif k < .36:                                                                 # cardboard and plastic crates
                y = 0.
                for q in range(rng.integers(1, 4)): h = rng.uniform(.13, .24); b.add('cube', p + V(rng.normal(0, .06), y + h, rng.normal(0, .06)), (rng.uniform(.24, .38), h, .24), CARD if rng.random() < .6 else (.05, .11, .19), 7, yaw=a + rng.normal(0, .2)); y += 2 * h
            elif k < .47:                                                                 # switch cabinet with vents and a plinth
                R = rot(a); b.add('cube', p + V(0, .06, 0), (.52, .06, .26), CONC, 1, R=R); b.add('cube', p + V(0, .78, 0), (.48, .68, .22), (.12, .15, .13), 1, R=R); [b.add('cube', p + R @ V(x, y, s * .225), (.15, .012, .012), DARK, 2, R=R) for x in (-.23, .23) for y in (1.12, 1.18, 1.24, 1.30) for s in (-1, 1)]; b.add('cube', p + V(0, 1.48, 0), (.51, .025, .25), (.10, .12, .11), 2, R=R)
            elif k < .55:                                                                 # wheeled bin
                R = rot(a); b.add('cube', p + V(0, .55, 0), (.27, .42, .30), (.035, .07, .05), 1, R=R @ rot(0, -.05)); b.add('cube', p + V(0, 1.0, 0), (.30, .035, .34), (.03, .06, .045), 1, R=R @ rot(0, .10)); [b.add('cyl', p + R @ V(s * .25, .10, -.24), (.10, .035, .10), DARK, 1, R=R @ rot(0, 0, pi / 2)) for s in (-1, 1)]
            elif k < .60:                                                                 # traffic cone
                b.add('cube', p + V(0, .02, 0), (.18, .02, .18), (.05, .05, .05), 1, yaw=a); [b.add('cyl', p + V(0, .10 + .12 * q, 0), (.125 - .021 * q, .06, .125 - .021 * q), (.62, .60, .56) if q in (2, 4) else (.55, .13, .03), 1) for q in range(6)]
            elif k < .67:                                                                 # pallets leaning on the wall
                R = rot(a, .16); [b.add('cube', p + R @ V(0, .10 + .15 * q, 0), (.58, .045, .012), WOOD, 6, R=R) for q in range(7)]; [b.add('cube', p + R @ V(x, .55, .05), (.045, .55, .045), WOOD, 6, R=R) for x in (-.5, 0, .5)]
            q = at(u, 7.35)
            if rng.random() < .30 and abs(u) > 14: b.add('cyl', q + V(0, .42, 0), (.055, .42, .055), (.30, .30, .29), 2); b.add('cyl', q + V(0, .70, 0), (.058, .035, .058), (.55, .50, .12), 1)          # bollards
    faces = [(V(s * 10, 0, 0), V(-s, 0, 0), 2) for s in (-1, 1)] + [(V(0, 0, s * 10), V(0, 0, -s), 0) for s in (-1, 1)]
    for o, n, ax in faces:                                                                # above: dishes, washing, slack cables along the walls
        t = np.cross(V(0, 1, 0), n); R = np.stack([t, V(0, 1, 0), n], 1)
        for _ in range(46):
            u = rng.uniform(12, 88) * rng.choice([-1, 1]); y = rng.uniform(6.2, 24); p = o + V(0, y, u) * (ax == 2) + V(u, y, 0) * (ax == 0); lot = (int(round((p[0] - n[0] * 10) / LOT)), int(round((p[2] - n[2] * 10) / LOT)))
            if lot in CUTS or y > HEIGHTS.get(lot, 0) - 2 or lot == (1, -1): continue
            if rng.random() < .45: Q = R @ rot(rng.uniform(-.6, .6), -.5); b.add('cube', p + n * .22, (.02, .02, .22), RUST, 2, R=R); b.add('ball', p + n * .46, (.34, .34, .07), (.42, .42, .40), 1, R=Q); b.add('cube', p + n * .46 + Q @ V(0, 0, .22), (.012, .012, .22), DARK, 2, R=Q)
            else:
                b.add('cyl', p + n * .75, (.014, 1.5, .014), (.35, .35, .34), 2, R=R @ rot(0, 0, pi / 2)); [b.add('cube', p + n * d + t * x, (.012, .012, .38), RUST, 2, R=R) for x in (-1.3, 1.3) for d in (.38,)]
                for x in np.arange(-1.2, 1.2, .5): h = rng.uniform(.28, .55); b.add('cube', p + n * .75 + t * (x + rng.uniform(-.05, .05)) - V(0, h, 0), (.20, h, .012), ((.42, .41, .38), (.10, .14, .24), (.30, .07, .06), (.05, .05, .055), (.24, .26, .16))[rng.integers(5)], 7, R=R @ rot(rng.normal(0, .12), rng.normal(0, .06)))
        for y in (5.5, 9.1, 12.4):
            for u in np.arange(-88, 88, 7.):
                if abs(u + 3.5) < 13: continue
                for j in range(4): z = u + 1.75 * j; m = -.16 * sin(pi * (j + .5) / 4); p = o + (V(0, y + m, z + .87) if ax == 2 else V(z + .87, y + m, 0)) + n * .10; b.add('cube', p, (.88, .018, .018), (.014, .014, .016), 1, R=R @ rot(0, 0, .10 * (1.5 - j) * -.67 * (1 if ax else 1)))


CLEAR = [(36, 262, 26), (-16, 262, 26)]          # rooftop vantage point: keep the view open


def skyline(b, rng):
    """Several thousand towers out to the foot of the mountains, tallest in a ring around the old centre."""
    n = 41
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = i * 28., j * 28.; r = np.hypot(x, z)
            if max(abs(x), abs(z)) < 163 or r > (edge := 800 + 150 * np.sin(2 * (a_ := np.arctan2(z, x)) + 1) + 90 * np.sin(3 * a_ + .5) + 50 * np.sin(7 * a_)) or rng.random() < .10 + .6 * max(r / edge - .72, 0) / .28: continue
            if (abs(x) < 15 and abs(z) < 520) or any(np.hypot(x - a, z - c) < q for a, c, q in CLEAR): continue
            if z > 160 and abs(x) < 70 and z < 420: h = rng.uniform(16, 46)          # low roofs under the rooftop shot
            else: h = rng.uniform(14, 48) + 215 * np.exp(-((r - 330) / 190) ** 2) * rng.random() ** 2.6 + 70 * rng.random() ** 9
            h = max(h * min(1, 1.25 - .55 * max(r / edge - .5, 0) / .5), 10)
            w, d = rng.uniform(8, 11.6), rng.uniform(8, 11.6); col = np.array([.070, .074, .084]) * rng.uniform(.6, 1.5)
            near = abs(x) < 40 and abs(z) < 330
            if abs(z) < 15 and abs(x) < 520: continue                 # the cross street runs on: that is where the two of them come from
            if near: x = np.sign(x) * (10 + w); h = 5.2 + 3.5 * round(max(h - 5.2, 8) / 3.5)
            b.add('cube', (x, h / 2 - 2, z), (w, h / 2 + 2, 14 if near else d), col * (1.6 if near else 1), 4 if near else 12)
            if h > 95:
                b.add('cube', (x, h + 7, z), (w * .62, 9, d * .62), col, 12)
                b.add('cyl', (x, h + 26, z), (.35, 12, .35), DARK, 2); b.add('ball', (x, h + 38, z), (1., 1., 1.), (6., .3, .15), 3)


def overpass(b):
    """Elevated road crossing the avenue at z = 62."""
    b.add('cube', (0, 9.6, 62), (10, .55, 5.2), (.15, .15, .155), 1)
    for s in (-1, 1):
        b.add('cube', (0, 10.6, 62 + s * 5.0), (10, .45, .16), (.19, .19, .19), 1); b.add('cube', (0, 8.75, 62 + s * 3.2), (10, .32, .35), (.12, .12, .125), 1)
        for x in (-8.6, 8.6): b.add('cyl', (x, 4.4, 62 + s * 3.2), (.62, 4.4, .62), CONC, 1)
    for x in (-6, 0, 6): b.add('cube', (x, 8.98, 62), (.9, .04, .12), (4.8, 4.2, 3.2), 3)


def street(b, rng):
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * 8.1, sz * 8.1              # signals at the four corners
            if (sx, sz) not in ((1, -1), (1, 1)):
                b.add('cyl', (x, 3, z), (.09, 3, .09), DARK, 2)
                b.add('cyl', (x - sx * 1.8, 5.8, z), (.06, 1.8, .06), DARK, 2, roll=pi / 2)
                b.add('cube', (x - sx * 3.3, 5.75, z), (.62, .2, .13), DARK, 1)
                for q in range(3):
                    lit = q == 1
                    b.add('ball', (x - sx * 3.3 + (q - 1) * .38, 5.75, z + .1), (.14, .14, .09),
                          (4.5, 1.6, .1) if lit else (.03, .03, .03), 3 if lit else 1)
    for sx, sz, lean in ((-1, -17, 0), (1, 27, 0), (-1, 27, 0), (1, -34, 0), (-1, -38, .14), (1, 48, 0), (-1, 48, 0), (1, 80, 0), (-1, 80, 0), (1, 104, 0), (-1, 104, 0), (1, 128, 0), (-1, 128, 0)):
        x = sx * 8.0                               # street lamps along the avenue
        b.add('cyl', (x + lean * 3, 3.6, sz), (.085, 3.6, .085), DARK, 2, roll=-lean)
        b.add('cyl', (x - sx * 1.1, 7.1, sz), (.05, 1.15, .05), DARK, 2, roll=pi / 2)
        b.add('cube', (x - sx * 2.1, 7.05, sz), (.42, .05, .13), (5.5, 4.6, 3.3), 3)
    for x, z in ((-22, -8), (-40, 8), (38, 8), (42, -8)):
        b.add('cyl', (x, 3.6, z), (.085, 3.6, .085), DARK, 2)
        b.add('cube', (x, 7.1, z - np.sign(z) * 1.1), (.05, .05, 1.2), DARK, 2)
        b.add('cube', (x, 7.05, z - np.sign(z) * 2.1), (.13, .05, .42), (5.5, 4.6, 3.3), 3)
    # billboards (material 8 animates and flickers)
    b.add('cube', (-15.6, 11.5, -9.72), (4.0, 2.4, .16), (.10, .62, .80), 8)
    b.add('cube', (-9.75, 15, -21), (3.3, 5.0, .18), (.75, .16, .30), 8, yaw=pi / 2)
    b.add('cube', (22, 13.4, -9.72), (5.2, 2.7, .16), (.85, .34, .10), 8)
    b.add('cube', (9.72, 20, -40), (4, 7, .2), (.12, .50, .85), 8, yaw=-pi / 2)
    b.add('cube', (-9.72, 17, -60), (4, 6, .2), (.85, .30, .12), 8, yaw=pi / 2)
    for x, y, z, w, h, c in ((9.72, 12, 88, 3.4, 5.6, (.95, .16, .42)), (9.72, 24, 73, 2.6, 6.5, (.10, .70, .95)), (9.72, 13, 38, 3., 5., (.95, .45, .10)), (9.72, 21, 22, 3.2, 6, (.2, .5, 1.)), (9.72, 38, 82, 5, 3.6, (.9, .5, .15))):
        b.add('cube', (x, y, z), (w, h, .2), c, 8, yaw=-pi / 2)
    for y, z, w, h, c in ((14, 34, 3.6, 6, (.15, .8, .7)), (22, 84, 4, 7, (.75, .16, .30)), (12, 104, 3, 5, (.3, .4, 1.))):
        b.add('cube', (-9.72, y, z), (w, h, .2), c, 8, yaw=pi / 2)
    for x, z, w in ((-12.6, -9.3, .5), (-13.9, -9.3, .5)):     # vending machines
        b.add('cube', (x, .95, z), (w, .95, .38), (.05, .06, .07), 1)
        b.add('cube', (x, 1.15, z + .385), (w * .84, .58, .01), (.30, .62, .74), 3)
    for k in range(9):                             # concrete barriers, some knocked over
        x = -9.0 - (k % 3) * 2.4
        z = 8.6 + .5 * (k // 3) if k < 3 else (-8.0 if k < 6 else 0)
        if k >= 6:
            continue
        b.add('cube', (x, .38, z), (.95, .38, .18), CONC, 1, yaw=rng.uniform(-.25, .25), roll=.35 * (k == 4))
        b.add('cube', (x, .06, z), (.95, .06, .33), CONC, 1, yaw=0)
    for k in range(150):                           # rubble from whatever happened before
        side = rng.choice([-1, 1])
        x, z = rng.uniform(-26, 9), side * (rng.uniform(5.5, 9.5))
        s = .035 + .24 * rng.uniform(0, 1) ** 2.6
        b.add('ball', (x, s * .5, z), (s * 1.2, s * .8, s), CONC, 5, yaw=rng.uniform(0, 6))
    for k in range(5):                             # a slab of fallen cornice on the left
        b.add('cube', (-13.5 + k * .9, .25 + .1 * (k % 2), 6.8 + .5 * sin(k * 3.)), (.7, .16, .5), CONC, 5,
              yaw=k * 1.1, pitch=.3 * cos(k), roll=.25)
    b.add('cube', (9.9, 7.6, -9.6), (.1, 1.4, .06), DARK, 2)   # bracket of the falling sign


def lobby(b):
    b.add('cube', (20, 2.6, -29.9), (10, 2.6, .12), (.16, .13, .11), 9)
    for x in (10.1, 29.9):
        b.add('cube', (x, 2.6, -20), (.12, 2.6, 10), (.12, .125, .13), 9)
    b.add('cube', (20, 5.1, -20), (10, .1, 10), (.20, .20, .205), 1)
    for x in (14, 20, 26):                         # columns and ceiling light panels
        for z in (-19.5, -25.5):
            b.add('cyl', (x, 2.55, z), (.36, 2.55, .36), (.20, .20, .21), 9)
        for z in (-12.6, -16.8, -22.5):
            b.add('cube', (x + 2.2, 4.97, z), (1.1, .03, .22), (5.2, 4.7, 3.9), 3)
    b.add('cube', (14.2, .58, -28.0), (2.9, .58, .42), (.10, .055, .030), 6)     # reception
    b.add('cube', (14.2, 1.2, -28.0), (3.05, .05, .56), (.17, .17, .18), 9)
    b.add('cube', (14.2, 2.9, -29.7), (3.2, .9, .05), (.20, .85, 1.0), 3)
    for x in (13.2, 15.4):                         # lift doors
        b.add('cube', (x, 1.35, -29.7), (.85, 1.35, .06), (.35, .36, .38), 2)
    for i in range(6):                             # mullions of the glass front
        b.add('cube', (10 + 4 * i, 2.5, -10), (.09, 2.5, .13), DARK, 2)
    b.add('cube', (20, 4.85, -10), (10, .2, .16), DARK, 2)
    for x in (17.5, 24.5):                         # partition walls B is thrown through
        b.add('cube', (x, 2.5, -24.75), (.13, 2.5, 5.1), (.30, .28, .26), 9)
    for x, z in ((26.5, -14),):                    # planters
        b.add('cyl', (x, .35, z), (.45, .35, .45), (.05, .05, .055), 1)
        for k in range(9):
            b.add('ball', (x + .3 * sin(k * 2.4), .9 + .11 * k, z + .3 * cos(k * 2.4)), (.30, .16, .22), (.03, .09, .045), 1, yaw=k, roll=.5)


def furniture(b, table=True, sofa=None, chairs=()):
    """Pieces the fighters destroy; drawn every frame until something hits them."""
    if table:
        b.add('cube', TABLE + V(0, .52, 0), (1.25, .045, .62), (.15, .085, .05), 6)
        for x in (-1, 1):
            b.add('cube', TABLE + V(x * .95, .24, 0), (.06, .24, .5), DARK, 2)
    if sofa is not None:
        p, y, r = sofa
        R = rot(y, 0, r)
        for q, h in (((0, .22, 0), (.62, .2, .42)), ((0, .56, -.34), (.62, .36, .12)),
                     ((-.6, .42, 0), (.1, .26, .42)), ((.6, .42, 0), (.1, .26, .42))):
            b.add('cube', p + R @ V(*q), h, (.085, .095, .11), 7, R=R)
    for p, y, r in chairs:
        R = rot(y, 0, r)
        b.add('cube', p + R @ V(0, .44, 0), (.26, .04, .26), (.12, .07, .045), 6, R=R)
        b.add('cube', p + R @ V(0, .80, -.25), (.26, .24, .03), (.12, .07, .045), 6, R=R)
        for x in (-.22, .22):
            for z in (-.22, .22):
                b.add('cube', p + R @ V(x, .21, z), (.02, .21, .02), DARK, 2, R=R)


# --- breakables: triangles consumed by shatter.geom --------------------------
class Debris:
    """Vertex rows: pos3, (start, kind, seed, half thickness), velocity3, (rgb, glow)."""
    def __init__(self):
        self.rows, self.rng = [], np.random.default_rng(3)

    def sheet(self, o, u, v, nx, ny, t0, kind, thick, push, centre, col, glow=0., spread=1., delay=0.):
        """Fracture a flat sheet (origin o, edges u,v) into jittered triangles pushed away from centre."""
        o, u, v, push, centre = map(np.asarray, (o, u, v, push, centre))
        r = self.rng
        g = np.stack(np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)), -1)
        j = r.uniform(-.38, .38, g.shape) / (nx, ny)
        j[:, [0, -1], 0] = 0; j[[0, -1], :, 1] = 0
        g = g + j
        p = o + g[..., :1] * u + g[..., 1:] * v
        for y in range(ny):
            for x in range(nx):
                a, b, c, d = p[y, x], p[y, x + 1], p[y + 1, x + 1], p[y + 1, x]
                for tri in ((a, b, c), (a, c, d)) if r.random() < .5 else ((a, b, d), (b, c, d)):
                    self.tri(tri, t0, kind, thick, push, centre, col, glow, spread, delay)

    def tri(self, tri, t0, kind, thick, push, centre, col, glow=0., spread=1., delay=0.):
        r = self.rng
        m = sum(tri) / 3
        away = m - centre
        dist = np.linalg.norm(away)
        fall = 1 / (1 + .35 * dist * dist)
        vel = push * fall * r.uniform(.55, 1.25) + spread * away / (dist + .15) * (1.4 + 2.6 * fall) * r.uniform(.3, 1.1) + r.normal(0, .35, 3)
        row = np.r_[t0 + dist * delay, kind, r.uniform(0, 90), thick, vel, np.asarray(col) * r.uniform(.7, 1.2), glow]
        for q in tri:
            self.rows.append(np.r_[q, row])

    def ground(self, x, z, radius, t0, up, col=(.075, .078, .085), glow=1., n=9, kind=1, thick=.045, push=(0, 0, 0), delay=.02):
        """Tear asphalt chunks out of a disc of road."""
        r = self.rng; own = np.random.default_rng(len(self.rows) + 7)              # sizes and crumbs draw from their own dice, so nothing else moves
        s = 2 * radius / n
        for i in range(n):
            for j in range(n):
                c = V(x - radius + (i + .5) * s, .02, z - radius + (j + .5) * s)
                d = np.hypot(c[0] - x, c[2] - z)
                if d > radius * r.uniform(.8, 1.05):
                    continue
                a0 = r.uniform(0, 6.28)
                big = .42 + 1.05 * own.random() ** 1.7
                tri = [c + s * big * r.uniform(.45, .85) * V(cos(a0 + k * 2.09), 0, sin(a0 + k * 2.09)) for k in range(3)]
                lift = V(0, up * (1 - .6 * d / radius) * r.uniform(.6, 1.2) * min(1, 1.12 - .38 * big), 0) + np.asarray(push)
                self.tri(tri, t0, kind, thick * r.uniform(.6, 1.7) * big, lift, V(x, -.3, z), col, glow, .55, delay)
        self.rng = own                                                             # what lies between the blocks: gravel and splinters, many more of the small than of the large
        for _ in range(int(26 * radius ** 1.3)):
            q = .022 + .16 * own.random() ** 3.2; a, R = own.uniform(0, 2 * pi), radius * own.random() ** .6 * 1.25; c = V(x + R * cos(a), .02, z + R * sin(a)); a0 = own.uniform(0, 6.28)
            self.tri([c + q * own.uniform(.5, 1.2) * V(cos(a0 + k * 2.09), own.uniform(-.3, .3), sin(a0 + k * 2.09)) for k in range(3)], t0, kind, q * own.uniform(.25, .6), V(0, up * own.uniform(.2, .85), 0) + np.asarray(push), V(x, -.3, z), col, glow * .5, .8, delay)
        self.rng = r

    def array(self):
        return np.array(self.rows, 'f4')
