"""The town: an original, bright creature-battling town. Coloured tile roofs, round towers, a painted battle court where two avenues cross,
hedges and puffy trees, hills, snow peaks and a bay. Everything becomes plain triangles with a material number and a seed."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent
R = np.random.default_rng(26)
WALL, GLASS, METAL, GROUND, PAVE, PIPE, SIGN, LAMP, CONC, REBAR, FLOOR = 72, 2, 3, 4, 5, 7, 8, 9, 10, 11, 17
LEAF, GRASS, ROOF, BARK, LAND, SEA, WOOD, PAINT = 69, 70, 71, 73, 74, 75, 76, 77
CUBE = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], 'f8')
CI = np.array([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5])


def rot(yaw=0., pitch=0., roll=0.):
    c, s = np.cos, np.sin
    return np.array([[c(yaw), 0, s(yaw)], [0, 1, 0], [-s(yaw), 0, c(yaw)]]) @ np.array([[1, 0, 0], [0, c(pitch), -s(pitch)], [0, s(pitch), c(pitch)]]) @ np.array([[c(roll), -s(roll), 0], [s(roll), c(roll), 0], [0, 0, 1]])


def quads(g):
    """(n, m, 3) grid -> triangles"""
    a, b, c, d = g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]; return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def ico(n=1):
    t = (1 + 5 ** .5) / 2; v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], 'f8')
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    T = v[np.array(f)]; T /= np.linalg.norm(T, axis=-1, keepdims=True)
    for _ in range(n):
        a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, bc, ca = (a + b), (b + c), (c + a); T = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca))]); T /= np.linalg.norm(T, axis=-1, keepdims=True)
    return T


class Mesh:
    def __init__(self): self.P, self.M, self.S = [], [], []; self.bites = []

    def add(self, tri, mat, seed=0.):
        tri = np.asarray(tri, 'f4').reshape(-1, 3, 3); n = len(tri)
        self.P.append(tri); self.M.append(np.broadcast_to(np.asarray(mat, 'f4'), (n,)).copy()); self.S.append(np.broadcast_to(np.asarray(seed, 'f4'), (n,)).copy())

    def box(self, c, h, mat, seed=0., yaw=0., M=None):
        """many boxes at once: centres (n,3), half sizes (n,3)"""
        c, h = np.atleast_2d(np.asarray(c, 'f8')), np.atleast_2d(np.asarray(h, 'f8')); n = max(len(c), len(h)); c = np.broadcast_to(c, (n, 3)); h = np.broadcast_to(h, (n, 3))
        v = CUBE[None] * h[:, None]
        if M is not None: v = v @ np.asarray(M).T
        elif yaw: v = v @ rot(yaw).T
        self.add((v + c[:, None])[:, CI].reshape(-1, 3, 3), np.repeat(np.broadcast_to(mat, (n,)), 12), np.repeat(np.broadcast_to(seed, (n,)), 12))

    def lathe(self, c, prof, mat, seed=0., k=20, M=None):
        p = np.asarray(prof, 'f8'); a = np.linspace(0, 2 * np.pi, k + 1); g = np.stack([p[:, :1] * np.cos(a), np.broadcast_to(p[:, 1:2], (len(p), k + 1)), p[:, :1] * np.sin(a)], -1)
        if M is not None: g = g @ np.asarray(M).T
        self.add(quads(g + np.asarray(c)), mat, seed)

    def tube(self, pts, r, mat, seed=0., k=6):
        p = np.asarray(pts, 'f8'); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; u = np.where(np.abs(d[:, 1:2]) < .9, [[0, 1, 0]], [[1, 0, 0]]); x = np.cross(d, u); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(d, x)
        a = np.linspace(0, 2 * np.pi, k + 1)[None, :, None]; r = np.broadcast_to(r, (len(p),))[:, None, None]; self.add(quads(p[:, None] + r * (x[:, None] * np.cos(a) + y[:, None] * np.sin(a))), mat, seed)

    def place(self, other, M, t, bite=None):
        """merge another mesh after turning it; optional bite: remove whatever lies in noisy spheres"""
        for P, m, s in zip(other.P, other.M, other.S): self.P.append((P @ np.asarray(M, 'f4').T + np.asarray(t, 'f4')).astype('f4')); self.M.append(m); self.S.append(s)

    def arrays(self): return np.concatenate(self.P), np.concatenate(self.M), np.concatenate(self.S)


def bitten(P, spheres, seed=0):
    """True for triangles that survive. Pieces go by 0.8 m cells so walls break along masonry, not along a perfect curve."""
    c = P.mean(1); keep = np.ones(len(P), bool); cell = np.floor(c / .8).astype(int); h = np.abs(np.sin(cell @ np.array([12.9898, 78.233, 37.719]) + seed) * 43758.5453) % 1
    for x, y, z, r in spheres: keep &= np.linalg.norm(c - (x, y, z), axis=1) > r * (.72 + .5 * h)
    return keep


def house(w, d, floors, wall, roof, kind='gable', shop=False, sign=None):
    """Front faces +z at z = 0, body extends to -d. Plaster in panels, framed windows with sills, flower boxes, tiled roof with thickness."""
    m = Mesh(); H = floors * 3.1 + .3; nx, nz = int(w / 1.5), int(d / 1.5)
    # walls as panels
    ys = np.arange(0, H, 1.03) + .515; xs = (np.arange(nx) + .5) * w / nx - w / 2; zs = -(np.arange(nz) + .5) * d / nz
    for z in (0, -d): X, Y = np.meshgrid(xs, ys); m.box(np.stack([X.ravel(), Y.ravel(), np.full(X.size, z + (.0 if z else -.1))], 1), (w / nx / 2, .515, .1), WALL, wall)
    for x in (-w / 2 + .1, w / 2 - .1): Z, Y = np.meshgrid(zs, ys); m.box(np.stack([np.full(Z.size, x), Y.ravel(), Z.ravel()], 1), (.1, .515, d / nz / 2), WALL, wall)
    for f in range(floors + 1): m.box((0, f * 3.1 + .06, -d / 2), (w / 2 + (.10 if f else .16), .11 if f else .35, d / 2 + (.10 if f else .16)), WOOD if f else CONC, .1)
    def window(x, y, z, ww, hh, ax=0, s=1, box=True):
        q = Mesh(); sd = R.uniform()
        q.add(np.array([[[-ww, -hh, .03], [ww, -hh, .03], [ww, hh, .03]], [[-ww, -hh, .03], [ww, hh, .03], [-ww, hh, .03]]]), GLASS, sd)
        q.box([(-ww, 0, .05), (ww, 0, .05), (0, hh, .05), (0, -hh, .05)], [(.06, hh + .06, .08), (.06, hh + .06, .08), (ww + .06, .06, .08), (ww + .10, .07, .14)], WOOD, .05); q.box([(0, 0, .05), (0, hh * .25, .05)], [(.028, hh, .05), (ww, .028, .05)], WOOD, .05)
        if box and R.uniform() < .5:
            q.box((0, -hh - .20, .22), (ww + .05, .12, .14), PAINT, .07); n = 26; c = np.stack([R.uniform(-ww, ww, n), R.uniform(-hh - .1, -hh + .12, n), R.uniform(.10, .36, n)], 1); q.add((ico(0)[None] * R.uniform(.05, .09, (n, 1, 1, 1)) + c[:, None, None]).reshape(-1, 3, 3), np.repeat(np.where(R.uniform(size=n) < .45, LEAF, PAINT), 20), np.repeat(R.choice([.0, .14, .3, .95], n), 20))
        if ax: m.place(q, rot(np.pi / 2 * s), (x, y, z))
        else: m.place(q, np.eye(3) if s > 0 else rot(np.pi), (x, y, z))
    nw = max(int(w // 2.6), 1)
    for f in range(floors):
        y = f * 3.1 + 1.75
        for i in range(nw):
            x = (i + .5) * w / nw - w / 2
            if f == 0 and shop: continue
            if f == 0 and i == nw // 2: m.box((x, 1.12, .02), (.55, 1.1, .10), PAINT, .62); m.box((x, 2.3, .4), (.9, .05, .5), ROOF, roof); m.box((x + .4, 1.1, .14), (.03, .08, .04), METAL); continue
            window(x, y, 0, .62, .78)
        for i in range(max(int(d // 3.2), 1)):
            z = -(i + .5) * d / max(int(d // 3.2), 1); window(-w / 2, y, z, .55, .72, 1, -1, False); window(w / 2, y, z, .55, .72, 1, 1, False)
    if shop:
        a = w / 2 - .5; m.add([[[-a, .45, .04], [a, .45, .04], [a, 2.5, .04]], [[-a, .45, .04], [a, 2.5, .04], [-a, 2.5, .04]]], GLASS, .11); m.box([(x, 1.5, .06) for x in np.linspace(-a, a, 6)], (.05, 1.1, .07), WOOD, .05)
        n = int(w / .5)                                        # striped awning
        for i in range(n): x = (i + .5) * w / n - w / 2; m.box((x, 2.95, .75), (w / n / 2, .03, .85), PAINT, roof if i % 2 else .99, M=rot(0, .32))
        if sign is not None:
            u0, v0, u1, v1 = sign; m.box((0, 3.75, .16), (w * .36, .48, .10), WOOD, .1); m.sign = (np.array([[-w * .34, 3.33, .27], [w * .34, 3.33, .27], [w * .34, 4.17, .27], [-w * .34, 4.17, .27]]), sign)
    # roof: rows of tiles, each row a slightly raised step
    o = .75; rise = min(w, d) * .36; rows = 14
    if kind == 'gable':
        for s in (-1, 1):
            for i in range(rows):
                t0, t1 = i / rows, (i + 1.12) / rows; z0, z1 = [-d / 2 + s * (d / 2 + o) * (1 - t) for t in (t0, t1)]; y0, y1 = [H + rise * t for t in (t0, t1)]
                g = np.array([[[x, y0 + .16, z0], [x, y1 + .05, z1]] for x in np.linspace(-w / 2 - o, w / 2 + o, 12)]); m.add(quads(g), ROOF, roof); e = np.array([[[x, y0 + .16, z0], [x, y0 + .02, z0]] for x in np.linspace(-w / 2 - o, w / 2 + o, 12)]); m.add(quads(e), ROOF, roof)
        n = 9
        for x in (-w / 2 + .1, w / 2 - .1):
            for i in range(n): t = i / n; m.box((x, H + rise * (t + .5 / n), -d / 2), (.1, rise / n / 2, d / 2 * (1 - t) - .05), WALL, wall)
        m.tube([(-w / 2 - o, H + rise + .10, -d / 2), (w / 2 + o, H + rise + .10, -d / 2)], .16, ROOF, roof)
        for s in (-1, 1):
            for e in (-1, 1): p = np.array([[s * (w / 2 + o - .05), H, -d / 2 + e * (d / 2 + o)], [s * (w / 2 + o - .05), H + rise, -d / 2]]); m.tube(p, .10, WOOD, .05, 4)
    else:
        for s, (hw, hd) in enumerate(((w / 2 + o, d / 2 + o),)):
            for i in range(rows):
                t0, t1 = i / rows, min((i + 1.12) / rows, 1.); f = lambda t, y: np.array([(sx * (hw - hd * t if hw > hd else hw * (1 - t)), y, -d / 2 + sz * (hd * (1 - t) if hw > hd else hd - hw * t)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
                a, b, c = f(t0, H + rise * t0 + .16), f(t1, H + rise * t1 + .05), f(t0, H + rise * t0 + .02); m.add(quads(np.stack([a, b])), ROOF, roof); m.add(quads(np.stack([a, c])), ROOF, roof)
    if R.uniform() < .7: cx = w * .28; m.box((cx, H + rise * .9, -d * .62), (.35, rise * .55, .35), 6, .4); m.box((cx, H + rise * 1.46, -d * .62), (.43, .07, .43), CONC, .4)
    return m


def tower(r, floors, crown, tint, power=2.6, twist=0., taper=0., garden=True):
    """Round-cornered tower: white floor rims, recessed glass, slim fins, planted terraces, a coloured cap."""
    m = Mesh(); k = 28; a = np.linspace(0, 2 * np.pi, k + 1); fh = 3.5
    def ring(f, rr, y): t = f * twist; c, s = np.cos(a), np.sin(a); x = np.sign(c) * np.abs(c) ** (2 / power) * rr; z = np.sign(s) * np.abs(s) ** (2 / power) * rr * .82; return np.stack([x * np.cos(t) - z * np.sin(t), np.full_like(x, y), x * np.sin(t) + z * np.cos(t)], -1)
    rad = lambda f: r * (1 - taper * (f / floors) ** 1.5)
    for f in range(floors):
        y = f * fh; q = rad(f); g0, g1 = ring(f, q * .955, y + .55), ring(f, q * .955, y + fh); m.add(quads(np.stack([g0, g1])), GLASS, .3 + .02 * (tint % 4))
        rim = np.stack([ring(f, q * .955, y + 1.75), ring(f, q * 1.02, y + 1.75), ring(f, q * 1.03, y + .6), ring(f, q * 1.02, y - .25), ring(f, q * .9, y - .25)]); m.add(quads(rim), WALL if f % 4 else ROOF, (.05, .2, .35, .5, .65, .8)[tint % 6] if f % 4 else crown if crown < .9 else .31)
        for s, e in ((.55, .62), (.2, .0)): m.add(quads(np.stack([ring(f, q * .02, y + e), ring(f, q * .35, y + e), ring(f, q * .65, y + e), ring(f, q * .95, y + e)])), FLOOR if s > .3 else CONC, .5)
        fin = ring(f, q * .985, y + fh / 2 + .3)[:-1:2]; m.box(fin, (.05, fh / 2 - .3, .05), METAL)
        core = ring(f, q * .22, y + fh / 2)[:-1:7]; m.box(core, (.35, fh / 2, .35), CONC, .4)
    y = floors * fh; q = rad(floors); prof = [ring(floors, q * 1.04 * np.cos(t) ** .6 + .01, y + q * .52 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 9)] if tint % 2 else [ring(floors, q * a + .01, y + b * q) for a, b in ((.95, -.1), (1.16, -.06), (1.17, .0), (.80, .42), (.50, .85), (.22, 1.32), (0, 1.75))]; m.add(quads(np.stack(prof)), ROOF if crown < .9 else GLASS, crown)
    y2 = y + q * (.5 if tint % 2 else 1.7); m.tube([(0, y2, 0), (0, y2 + r * .5, 0)], [.22, .05], WOOD, .05); m.add(ico(2) * .7 + (0, y2 + r * .5, 0), PAINT, .2 if crown > .9 else crown)
    if garden:
        for f in range(4, floors, 5): p = ring(f, rad(f) * .99, f * fh + .75)[:-1]; n = len(p) * 3; c = np.repeat(p, 3, 0) + R.normal(0, .22, (n, 3)); m.add((ico(1)[None] * R.uniform(.25, .5, (n, 1, 1, 1)) + c[:, None, None]).reshape(-1, 3, 3), LEAF, np.repeat(R.uniform(.0, .4, n), 80))
    return m


def tree(kind, r):
    """Puffy crown: thousands of separate leaves on overlapping balls, darker inside, over a flared trunk."""
    m = Mesh(); h = r.uniform(2.2, 3.4); lean = r.normal(0, .15, 2); p = np.array([(0, 0, 0), (0, .35, 0), (lean[0] * .4, h * .5, lean[1] * .4), (lean[0], h, lean[1]), (lean[0] * 1.5, h * 1.5, lean[1] * 1.5)]); m.tube(p, [.34, .22, .17, .15, .07], BARK, .5, 9)
    if kind == 0: balls = [(0, h + 1.4, 0, 1.75)] + [(np.cos(a) * 1.25, h + r.uniform(.6, 1.5), np.sin(a) * 1.25, r.uniform(.95, 1.25)) for a in np.arange(5) * 1.257 + r.uniform(0, 6)] + [(0, h + 2.5, 0, 1.15)]
    else: balls = [(0, h * .75 + i * .95, 0, 1.75 * (1 - i / 6.2)) for i in range(6)]
    hue = r.uniform(0, .5) if kind == 0 else r.uniform(.5, .62)
    if kind == 2: hue = .75                                       # blossom
    for x, y, z, s in balls:
        n = int(210 * s * s); u = r.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); c = u * s * r.uniform(.82, 1.06, (n, 1)); c[:, 1] *= .82; t = np.cross(u, r.normal(size=(n, 3))); t /= np.linalg.norm(t, axis=1, keepdims=True); b = np.cross(u, t); L = r.uniform(.15, .26, (n, 1)); nrm = u * .5
        c += lean[0] * np.array([1, 0, 0]) + (x, y, z); tip = c + t * L + nrm * L * .5; m.add(np.stack([c - t * L - nrm * .1, c + b * L * .42, tip], 1), LEAF, hue + r.uniform(0, .12, n)); m.add(np.stack([c - t * L - nrm * .1, tip, c - b * L * .42], 1), LEAF, hue + r.uniform(0, .12, n))
        m.add(ico(1) * (s * .84, s * .68, s * .84) + (x + lean[0], y, z), LEAF, hue + .04)
    return m


def height(x, z):
    """Land around the town: flat in the middle, hills, then peaks to the north (-z); a bay to the east."""
    r = np.hypot(x, z); f = np.clip((r - 210) / 260, 0, 1); f = f * f * (3 - 2 * f); w = lambda a, b, s: np.sin(x * a + s) * np.cos(z * b + s * 1.7)
    h = 26 * f * (1.1 + w(.011, .013, 1.) + .5 * w(.027, .021, 2.)); m = np.clip((r - 620) / 900, 0, 1) ** 1.35; peak = np.abs(w(.0031, .0027, 3.)) * .55 + np.abs(w(.0067, .0059, 5.)) * .3 + np.abs(w(.017, .015, 1.)) * .12 + np.abs(w(.041, .037, 4.)) * .045
    side = np.clip(.55 - .6 * z / np.maximum(r, 1), .12, 1.15); h = h + m * 760 * (1 - peak) * side; sea = np.clip((x - 260 - .25 * np.abs(z)) / 240, 0, 1); return h * (1 - sea) - 14 * sea


SHAKES = [(47., 13., -21., 7.5), (-36., 9., 22., 6.), (-58., 30., -34., 10.), (71., 31., 30., 9.), (24., 7., -18., 3.4)]


def build():
    f = HERE / 'cache' / 'town.npz'
    if f.exists() and f.stat().st_mtime > Path(__file__).stat().st_mtime: d = np.load(f); return d['P'], d['M'], d['S'], d['signs']
    r = np.random.default_rng(7); m = Mesh(); signs = []; W = Mesh()
    # ---- first row along both avenues
    roofs = [.05, .18, .31, .44, .57, .70]; walls = [.05, .2, .35, .5, .65, .8]; k = 0
    def lot(x, z, face, depth_scale=1.):
        nonlocal k; k += 1; w = r.uniform(9, 13); d = r.uniform(8, 11); shop = r.uniform() < .45; s = (k * 7) % 12; sg = ((s % 4) / 4, (s // 4) / 4, (s % 4 + 1) / 4, (s // 4 + .5) / 4)
        h = house(w, d, r.integers(2, 4), walls[k % 6] + .02, roofs[(k * 5) % 6] + .02, 'gable' if k % 3 else 'hip', shop, sg if shop else None); M = rot(face); m.place(h, M, (x, .12, z))
        if hasattr(h, 'sign'): q, uv = h.sign; signs.append(np.r_[(q @ M.T + (x, .12, z)).ravel(), uv])
    for side in (-1, 1):
        for x in (-136, -121, -106, -91, -66, -51.5, -37, 37, 51.5, 66, 91, 106, 121, 136): lot(x + r.uniform(-.5, .5), side * 15.5, 0 if side < 0 else np.pi)
        for z in (-122, -107, -92, -66, -51, -37, 37, 51, 66, 92, 107): lot(side * 15.5, z + r.uniform(-.5, .5), np.pi / 2 if side < 0 else -np.pi / 2)
    # ---- the four corners of the crossing: healing house, shop hall, arena, clock tower
    c = (-24, .12, -24)                                          # healing house: cream drum, big red cap, white heart
    m.lathe(c, [(9.2, 0), (9.2, .5), (8.6, .55), (8.6, 4.4), (9.1, 4.5), (9.1, 4.9)], WALL, .05, 48); m.lathe(c, [(10.1, 4.9), (10.3, 5.1), (9.9, 6.0), (8.4, 7.6), (6.0, 8.9), (3., 9.6), (0, 9.8)], ROOF, .05, 48); m.lathe(c, [(8.64, 1.), (8.64, 3.7)], GLASS, .4, 48)
    a = np.linspace(0, 2 * np.pi, 25)[:-1]; m.box(np.stack([c[0] + 8.7 * np.cos(a), np.full(24, 2.35), c[2] + 8.7 * np.sin(a)], 1), (.10, 1.5, .10), WOOD, .05)
    c = (24, .12, -25); m.box((c[0], 3.6, c[2]), (9, 3.6, 7), WALL, .35); m.box([(c[0], 7.5, c[2]), (c[0], 8.1, c[2])], [(9.8, .35, 7.8), (7.6, .35, 5.6)], ROOF, .31); m.box((c[0], 2.2, c[2] + 7.03), (7.5, 1.7, .03), GLASS, .5); m.box([(c[0] + x, 2.2, c[2] + 7.08) for x in np.linspace(-7.5, 7.5, 9)], (.07, 1.8, .07), WOOD, .05); m.box((c[0], 5.6, c[2] + 7.1), (4.2, .85, .12), WOOD, .1); signs.append(np.r_[np.array([[c[0] - 4, 4.85, c[2] + 7.25], [c[0] + 4, 4.85, c[2] + 7.25], [c[0] + 4, 6.35, c[2] + 7.25], [c[0] - 4, 6.35, c[2] + 7.25]]).ravel(), 0, .75, .25, .875])
    c = (-29, .12, 30); m.lathe(c, [(12.5, 0), (12.5, 3.6), (13.1, 3.7), (13.1, 4.4), (12.3, 4.5)], WALL, .65, 56); m.lathe(c, [(12.3 * np.cos(t), 4.4 + 9.5 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 14)], ROOF, .31, 56)
    for t in np.linspace(0, np.pi, 9)[:-1]: q = np.linspace(0, np.pi, 40); m.tube(np.stack([c[0] + 12.45 * np.cos(q) * np.cos(t), 4.45 + 9.62 * np.sin(q), c[2] + 12.45 * np.cos(q) * np.sin(t)], 1), .20, WOOD, .05)
    c = (25, .12, 27); m.box([(c[0], 11, c[2]), (c[0], 23.4, c[2])], [(2.6, 11, 2.6), (3.0, 1.5, 3.0)], 6, .3); m.lathe((c[0], 24.9, c[2]), [(4.6, 0), (3.2, 2.2), (1.4, 5.2), (0, 8.4)], ROOF, .18, 4); m.lathe((c[0], 23.4, c[2] - 3.02), [(0, 0), (1.2, 0), (1.3, .12), (1.3, 0)], WOOD, .02, 36, rot(0, -np.pi / 2)); m.box([(c[0], 23.8, c[2] - 3.1), (c[0] + .35, 23.4, c[2] - 3.1)], [(.05, .5, .03), (.38, .05, .03)], METAL)
    # ---- towers, close enough to dive between
    for ti, (x, z, rr, fl, cr, tn, tw, tp) in enumerate( ((-58, -46, 11, 26, .31, 1, 0, .1), (52, -52, 10, 34, .05, 2, .035, .25), (72, 44, 12, 22, .57, 3, 0, 0), (-70, 48, 9.5, 30, .18, 1, 0, .35), (-108, -52, 13, 38, .95, 2, .02, .3), (116, -60, 12, 30, .44, 3, 0, .2), (18, -88, 12, 44, .95, 2, 0, .45), (-24, -96, 9, 28, .70, 1, .03, .1), (-20, 92, 11, 32, .31, 2, 0, .2), (120, 60, 10, 36, .18, 1, .02, .2), (-128, 58, 12, 26, .05, 3, 0, .1), (30, 100, 10, 24, .44, 1, 0, 0), (88, -110, 13, 42, .57, 2, .02, .35), (-88, -118, 12, 36, .31, 3, 0, .2))): m.place(tower(rr, max(int(fl * .56), 12), cr, ti, twist=tw, taper=tp), rot(r.uniform(0, 3)), (x, .1, z))
    # damage: spheres bitten out of whatever stands there, then slabs, rubble and steel left behind
    P, M, S = m.arrays(); keep = bitten(P, SHAKES); P, M, S = P[keep], M[keep], S[keep]; W.add(P, M, S)
    from actors import rubble
    for i, (x, y, z, q) in enumerate(SHAKES):
        W.add(*rubble(140, (x + (0), .1, z * .86), q * 1.0, .22, 1.5, 40 + i))
        for _ in range(26): a = r.uniform(0, 6.3); b = r.uniform(-1, 1); s = np.array([x + np.cos(a) * q * .85, y + b * q * .6, z + np.sin(a) * q * .85]); d = np.array([-np.cos(a), r.uniform(-.8, .3), -np.sin(a)]); W.tube([s, s + d * .7, s + d * 1.3 + r.normal(0, .3, 3), s + d * 1.6 + r.normal(0, .6, 3)], .028, REBAR, .5, 4)
    # ---- middle distance: simple houses with the right silhouettes
    base = [house(r.uniform(9, 13), r.uniform(8, 11), int(r.integers(2, 4)), walls[i % 6], roofs[i % 6] + .02, 'gable' if i % 2 else 'hip') for i in range(5)]
    for gx in range(-13, 14):
        for gz in range(-13, 14):
            x, z = gx * 17 + r.uniform(-2, 2), gz * 17 + r.uniform(-2, 2); q = np.hypot(x, z)
            if q > 215 or (abs(x) < 30 or abs(z) < 30) or min(abs(abs(x) - 84), 99) < 10 or r.uniform() < .28 or min(np.hypot(x - a, z - b) for a, b in ((-58, -46), (52, -52), (72, 44), (-70, 48), (-108, -52), (116, -60), (-29, 30), (88, -110), (-88, -118), (120, 60), (-128, 58), (30, 100), (-20, 92))) < 18: continue
            if q < 95: W.place(base[r.integers(5)], rot(r.integers(4) * np.pi / 2), (x, .1, z))
            else: w, d, h = r.uniform(4, 6.5), r.uniform(4, 6), r.uniform(3, 6); W.box((x, h, z), (w, h, d), WALL, r.choice(walls)); s = r.choice(roofs) + .02; o = .8; y = 2 * h; ry = r.uniform(2.5, 4); A = np.array([[-w - o, y, -d - o], [w + o, y, -d - o], [w + o, y, d + o], [-w - o, y, d + o], [-w * .5, y + ry, 0], [w * .5, y + ry, 0]]) + (x, 0, z); W.add(A[[[0, 4, 5], [0, 5, 1], [2, 5, 4], [2, 4, 3], [0, 3, 4], [1, 5, 2]]], ROOF, s)
    # ---- ground outside the stage strip, pavements, lawns
    def flat(x0, x1, z0, z1, y, mat, s=0.): W.add([[[x0, y, z0], [x1, y, z1], [x1, y, z0]], [[x0, y, z0], [x0, y, z1], [x1, y, z1]]], mat, s)
    flat(-230, -72, -8, 8, 0, GROUND); flat(72, 230, -8, 8, 0, GROUND); flat(-8, 8, -230, -8, 0, GROUND); flat(-8, 8, 8, 230, 0, GROUND)
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = sorted((sx * 8, sx * 230)); c_, d_ = sorted((sz * 8, sz * 230)); W.box([((a + b) / 2, .06, sz * 9.6)], [((b - a) / 2, .06, 1.6)], PAVE); W.box([(sx * 9.6, .06, (sz * 11.2 + sz * 230) / 2)], [(1.6, .06, 109.4)], PAVE); lo, hi = sorted((sx * 11.2, sx * 230)); l2, h2 = sorted((sz * 11.2, sz * 230)); flat(lo, hi, l2, h2, .10, GRASS, .5)
            W.box([((a + b) / 2, .07, sz * 8.09)], [((b - a) / 2, .075, .09)], CONC, .6); W.box([(sx * 8.09, .07, (sz * 8 + sz * 230) / 2)], [(.09, .075, 111)], CONC, .6)
    # ---- planting: hedges, flower beds, trees, grass blades
    trees = [tree(i % 3 if i % 3 != 1 else 0, r) for i in range(6)] + [tree(1, r), tree(1, r)]
    spots = [(x, s * 12.9) for s in (-1, 1) for x in np.r_[np.arange(-140, -20, 11.5), np.arange(26, 150, 11.5)]] + [(s * 12.9, z) for s in (-1, 1) for z in np.r_[np.arange(-130, -30, 11.5), np.arange(42, 130, 11.5)]]
    for x, z in spots: W.place(trees[r.integers(6)], rot(r.uniform(0, 6)) * r.uniform(.8, 1.2), (x + r.normal(0, .4), .1, z))
    for _ in range(170):
        x, z = r.uniform(-200, 200, 2)
        if min(abs(x), abs(z)) > 26: W.place(trees[r.integers(8)], rot(r.uniform(0, 6)) * r.uniform(1., 1.7), (x, .1, z))
    n = 90000; x = r.uniform(-75, 75, n); z = np.sign(r.uniform(-1, 1, n)) * (11.25 + 3.6 * r.uniform(0, 1, n) ** 1.3); ok = np.abs(x) > 11.2; x, z = x[ok], z[ok]; n = len(x); h = r.uniform(.07, .20, n) * (1 + 1.6 * (np.sin(x * .7) * np.sin(z * 1.9 + x * .3) > .45)); a = r.uniform(0, 6.3, n); w = .011 + h * .03
    b = np.stack([x, np.full(n, .10), z], 1); s = np.stack([np.cos(a) * w, 0 * a, np.sin(a) * w], 1); t = b + np.stack([r.normal(0, .35, n) * h, h, r.normal(0, .35, n) * h], 1); W.add(np.stack([b - s, b + s, t], 1), GRASS, r.uniform(0, 1, n))
    n = 2600; x = r.uniform(-75, 75, n); z = np.sign(r.uniform(-1, 1, n)) * r.uniform(11.4, 12.1, n); ok = (np.abs(x) > 12) & (np.sin(x * .45) > .2); x, z = x[ok], z[ok]; n = len(x); W.add((ico(0)[None] * np.array([1, .6, 1]) * r.uniform(.05, .085, (n, 1, 1, 1)) + np.stack([x, r.uniform(.22, .36, n), z], 1)[:, None, None]).reshape(-1, 3, 3), PAINT, np.repeat(r.choice([.0, .14, .3, .95], n), 20))
    # ---- street furniture
    for s in (-1, 1):
        for x in np.r_[-124, -96, -68, -40, -17, 17, 40, 68, 96, 124]:
            W.lathe((x, .12, s * 9.0), [(.16, 0), (.16, .25), (.07, .4), (.055, 3.6), (.10, 3.7), (.10, 3.8)], METAL, 0, 10); W.add(ico(2) * .27 + (x, 4.12, s * 9.0), LAMP, .0); W.lathe((x, 4.36, s * 9.), [(.30, 0), (.12, .12), (0, .16)], METAL, 0, 12)
            if abs(x) > 20: W.box([(x + 3, .52, s * 10.4), (x + 3, .85, s * 10.62)], [(.85, .035, .22), (.85, .20, .03)], BARK, .9); W.box([(x + 2.3, .3, s * 10.4), (x + 3.7, .3, s * 10.4)], (.04, .2, .2), METAL)
    for x in (-30, 30, -62, 62):                                    # strings of pennants across the avenue
        t = np.linspace(0, 1, 25); p = np.stack([np.full(25, x), 7.6 - 1.5 * np.sin(np.pi * t), -11.5 + 23 * t], 1); W.tube(p, .014, METAL, 0, 4)
        for i in range(1, 24): q = p[i]; W.add([[q + (0, 0, -.28), q + (0, 0, .28), q + (r.normal(0, .10), -.62, 0)]], PAINT, [.0, .14, .3, .55, .95][i % 5])
        for s in (-1, 1): W.tube([(x, .1, s * 11.5), (x, 7.7, s * 11.5)], .05, WOOD, .05)
    for x, z in ((-19.5, 9.3), (19.5, 9.3), (-19.5, -9.3), (19.5, -9.3)): W.box((x, .75, z), (.05, .65, .05), BARK, .9); W.box((x, 1.35, z), (.62, .30, .04), BARK, .8)
    for x, y, z, s, col in ((-90, 95, -160, 7, .0), (140, 120, -240, 8, .3), (40, 150, -330, 9, .14)):          # balloons
        t = np.linspace(-1.35, np.pi / 2, 18); W.lathe((x, y, z), [(s * np.cos(a) * (1 if a > 0 else 1 - .25 * a * a), s * (np.sin(a) if a > 0 else 1.35 * np.sin(a))) for a in t], PAINT, col, 32); W.box((x, y - s * 1.85, z), (s * .16, s * .13, s * .16), BARK, .9)
    # ---- country
    g = np.sign(np.linspace(-1, 1, 340)) * np.abs(np.linspace(-1, 1, 340)) ** 1.7 * 3000; X, Z = np.meshgrid(g, g, indexing='ij'); Y = height(X, Z); T = quads(np.stack([X, Y, Z], -1)[:, ::-1]); c = T.mean(1); W.add(T[(np.abs(c[:, :2:2]).max(1) > 222) | (np.abs(c[:, 2]) > 222)], LAND)
    flat(-4000, 6000, -5000, 5000, -3., SEA)
    n = 16000; a = r.uniform(0, 6.283, n); q = 215 + 900 * r.uniform(0, 1, n) ** 1.4; x, z = q * np.cos(a), q * np.sin(a); y = height(x, z); ok = (y > 0) & (y < 260); x, y, z = x[ok], y[ok], z[ok]; n = len(x); s = r.uniform(2.2, 5.5, n)[:, None, None, None]; W.add((ico(0)[None] * np.array([1, 1.25, 1]) * s + np.stack([x, y + s[:, 0, 0, 0] * .8, z], 1)[:, None, None]).reshape(-1, 3, 3), LEAF, np.repeat(r.uniform(.1, .6, n), 20))
    P, M, S = W.arrays(); signs = np.array(signs, 'f4'); np.savez(f, P=P.astype('f4'), M=M, S=S, signs=signs); return P, M, S, signs
