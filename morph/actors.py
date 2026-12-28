import numpy as np
from functools import lru_cache
from scipy.spatial import ConvexHull
def lump(r, flat=1.):
    """irregular broken stone: hull of scattered points, so every face, edge and size differs"""
    p = r.normal(size=(r.integers(9, 17), 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p *= r.uniform(.6, 1.1, (len(p), 1)) * (1, flat, r.uniform(.55, 1.)); h = ConvexHull(p); T = p[h.simplices]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T[(n * T.mean(1)).sum(1) < 0] = T[(n * T.mean(1)).sum(1) < 0][:, ::-1]; return T
def rubble(n, c, rad, s0, s1, seed):
    r = np.random.default_rng(seed); out = []; sd = []; M = []; c = np.asarray(c)
    for i in range(n):
        s = s0 * (s1 / s0) ** (r.uniform() ** 2.2); q = rad * r.uniform() ** .6 * 1.3; a = r.uniform(0, 6.3); T = lump(r, r.choice([.25, .6, .9])) * s; Q, _ = np.linalg.qr(r.normal(size=(3, 3))); y = max(0, 1 - q / rad) * rad * .28 * r.uniform(.2, 1.)
        out.append(T @ Q.T + c + (q * np.cos(a), y + s * .25, q * np.sin(a))); sd.append(np.full(len(T), r.uniform(.2, 1.)))
    return np.concatenate(out), 10., np.concatenate(sd)


# =====================================================================================================================
#  Soft bodies. Every form is a list of 12 blended ellipsoids, so one form can flow into another by moving the ellipsoids.
# =====================================================================================================================
from world import rot, ico
A_ = lambda *r: np.array(r, 'f8')
#        centre x y z, blend | radii
FORMS = dict(
    slime=A_((0, .40, 0, .1, .60, .41, .44), (0, .10, 0, .30, .665, .13, .50), (-.05, .66, 0, .34, .40, .25, .35), (.17, .76, -.02, .30, .22, .16, .22), (-.20, .79, .02, .28, .21, .15, .20), (-.62, .34, .02, .16, .12, .10, .11), (.63, .30, 0, .16, .12, .09, .11), (.38, .52, 0, .32, .22, .22, .28), (-.40, .49, -.02, .32, .22, .23, .28), (.00, .84, -.03, .28, .19, .12, .18), (.3, .05, .22, .15, .14, .05, .14), (-.34, .05, .20, .15, .14, .05, .14)),
    azure=A_((0, .44, 0, .1, .53, .46, .42), (0, .09, 0, .20, .61, .12, .47), (-.04, .74, 0, .25, .33, .22, .29), (.18, .82, -.04, .20, .15, .11, .15), (-.24, .81, -.02, .18, .14, .10, .14), (-.55, .38, .02, .16, .11, .09, .10), (.56, .34, 0, .16, .11, .08, .10), (.36, .56, 0, .2, .20, .21, .26), (-.37, .54, -.02, .2, .20, .22, .26), (0, .89, -.05, .16, .12, .09, .12), (.26, .05, .2, .15, .14, .05, .14), (-.28, .05, .18, .15, .14, .05, .14)),
    tyrant=A_((0, .42, 0, .1, .62, .44, .46), (0, .08, 0, .20, .72, .11, .54), (0, .70, -.02, .25, .36, .22, .30), (.22, .76, -.06, .20, .17, .13, .16), (-.24, .77, -.05, .18, .16, .13, .16), (-.62, .54, 0, .20, .19, .17, .17), (.62, .52, 0, .20, .19, .17, .17), (.42, .58, 0, .2, .22, .21, .27), (-.43, .58, -.02, .2, .22, .22, .27), (0, .86, -.05, .16, .13, .10, .13), (.36, .06, .24, .15, .18, .06, .17), (-.38, .06, .24, .15, .18, .06, .17)),
    mochi=A_((0, .54, 0, .1, .565, .47, .515), (0, .44, 0, .25, .54, .38, .50), (0, .66, 0, .25, .46, .34, .43), (.10, .70, -.02, .20, .32, .26, .32), (-.10, .70, -.02, .18, .32, .26, .32), (-.56, .50, .10, .10, .17, .125, .135), (.56, .50, .10, .10, .17, .125, .135), (.18, .54, 0, .2, .36, .36, .42), (-.18, .54, 0, .2, .36, .36, .42), (0, .80, 0, .16, .26, .20, .26), (.27, .085, .17, .035, .205, .10, .285), (-.27, .085, .17, .035, .205, .10, .285)),
    chrono=A_((0, .52, 0, .1, .535, .48, .50), (0, .30, 0, .25, .50, .28, .46), (0, .68, 0, .25, .42, .32, .40), (.10, .72, -.02, .20, .30, .25, .30), (-.10, .72, -.02, .18, .30, .25, .30), (-.46, .36, .02, .12, .12, .11, .12), (.46, .36, .02, .12, .12, .11, .12), (.18, .54, 0, .2, .34, .34, .40), (-.18, .54, 0, .2, .34, .34, .40), (0, .80, 0, .16, .24, .19, .24), (.24, .07, .10, .06, .19, .075, .24), (-.24, .07, .10, .06, .19, .075, .24)),
    titan=A_((0, .48, 0, .1, .55, .47, .47), (0, .12, 0, .20, .60, .14, .48), (0, .70, -.02, .25, .37, .24, .33), (.20, .74, -.05, .20, .17, .15, .17), (-.20, .74, -.05, .18, .17, .15, .17), (-.55, .50, 0, .20, .16, .15, .15), (.55, .50, 0, .20, .16, .15, .15), (.36, .56, 0, .2, .22, .22, .28), (-.36, .56, 0, .2, .22, .22, .28), (0, .85, -.04, .16, .15, .11, .15), (.30, .06, .20, .12, .18, .065, .19), (-.30, .06, .20, .12, .18, .065, .19)),
    cupid=A_((0, .48, 0, .1, .46, .45, .42), (0, .20, 0, .25, .42, .20, .38), (0, .66, 0, .25, .38, .30, .36), (.10, .74, 0, .20, .24, .20, .24), (-.10, .74, 0, .18, .24, .20, .24), (-.44, .44, .06, .12, .11, .09, .10), (.44, .44, .06, .12, .11, .09, .10), (.16, .50, 0, .2, .30, .32, .36), (-.16, .50, 0, .2, .30, .32, .36), (0, .82, 0, .16, .20, .15, .20), (.17, .05, .08, .06, .11, .06, .15), (-.17, .05, .08, .06, .11, .06, .15)),
    baby=A_((0, .42, 0, .1, .54, .41, .48), (0, .11, 0, .25, .58, .12, .52), (0, .62, 0, .25, .36, .26, .34), (.12, .74, 0, .20, .16, .13, .16), (-.10, .75, 0, .18, .16, .13, .16), (-.52, .30, .06, .14, .11, .085, .10), (.52, .30, .06, .14, .11, .085, .10), (.2, .46, 0, .2, .32, .30, .38), (-.2, .46, 0, .2, .32, .30, .38), (.03, .88, 0, .14, .09, .085, .09), (.22, .05, .2, .12, .13, .055, .13), (-.22, .05, .2, .12, .13, .055, .13)))
import trio
for _k, _v in list(FORMS.items()): FORMS[_k] = np.concatenate([np.c_[_v, np.zeros(12)], [[0, .45, 0, .02, .08, .08, .08, 0]] * 2])      # same length and columns for all, so any can flow into any
FORMS.update(slime=trio.A, baby=trio.A, mochi=trio.B, chrono=trio.C)
EYE = dict(slime=(.747, .40), azure=(.57, .40), tyrant=(.58, .42), mochi=(.745, .40), chrono=(.765, .50), titan=(.58, .42), cupid=(.66, .37), baby=(.747, .47))        # height and depth of the eye line
FID = dict(slime=0, azure=0, tyrant=1, mochi=2, chrono=3, titan=0, cupid=0, baby=0)


def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h ** 3 * k / 6


def field(B, p):
    d = None
    for c in B:
        q = p - c[:3]; r = c[4:7]
        if len(c) > 7 and c[7]: a, n = np.cos(c[7]), np.sin(c[7]); q = np.stack([a * q[..., 0] - n * q[..., 2], q[..., 1], n * q[..., 0] + a * q[..., 2]], -1)
        a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / r ** 2, axis=-1) + 1e-9; e = a * (a - 1) / b; d = e if d is None else smin(d, e, max(c[3], 1e-3))
    return d


def cast(B, o, dirs, n=48):
    """distance from o to the skin along dirs (from the inside out)"""
    t = np.full(dirs.shape[:-1], 1.8)
    for _ in range(n): t = t - np.maximum(field(B, o + dirs * t[..., None]), -.05) * .8
    return t


def az_el(a, e): return np.stack([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)], -1)


class Part:
    """Rigid or skin-following piece: positions, normals, local coordinates and a material (its fraction is the seed)."""
    def __init__(self, P, N, Q, mat, sway=0., name=''): self.P, self.N, self.Q, self.mat, self.sway, self.name = np.asarray(P, 'f8').reshape(-1, 3), np.asarray(N, 'f8').reshape(-1, 3), np.asarray(Q, 'f8').reshape(-1, 3), mat, sway, name; self.c = self.P.mean(0)

    def moved(self, M=np.eye(3), t=(0, 0, 0), s=1.): M = np.asarray(M); q = Part(self.P @ (M * s).T + t, self.N @ M.T, self.Q, self.mat, self.sway, self.name); return q


def surf(g, mat, q=None, flip=False, closed=(False, False), **k):
    """smooth grid -> Part"""
    g = np.asarray(g, 'f8'); a = np.gradient(g, axis=0); b = np.gradient(g, axis=1)
    if closed[1]: b[:, 0] = b[:, -1] = g[:, 1] - g[:, -2]
    if closed[0]: a[0] = a[-1] = g[1] - g[-2]
    n = np.cross(a, b); L = np.linalg.norm(n, axis=-1, keepdims=True); bad = L[..., 0] < 1e-12; n = n / np.maximum(L, 1e-12)
    if bad.any(): n[bad] = np.roll(n, 1, 0)[bad]
    if flip: n = -n
    q = g if q is None else q; f = lambda x: np.concatenate([np.stack([x[:-1, :-1], x[1:, :-1], x[1:, 1:]], 2).reshape(-1, 3), np.stack([x[:-1, :-1], x[1:, 1:], x[:-1, 1:]], 2).reshape(-1, 3)]); return Part(f(g), f(n), f(q), mat, **k)


def lathe(prof, mat, k=48, axis='x', **kw):
    """revolve (radius, position) around an axis; sharp corners by repeating a point"""
    p = np.asarray(prof, 'f8'); a = np.linspace(0, 2 * np.pi, k + 1); c, s = np.cos(a), np.sin(a); x = np.broadcast_to(p[:, 1:2], (len(p), k + 1)); y, z = p[:, :1] * c, p[:, :1] * s
    out = []; cuts = [0] + [i + 1 for i in range(len(p) - 1) if np.allclose(p[i], p[i + 1])] + [len(p)]; g = np.stack({'x': [x, y, z], 'y': [y, x, z], 'z': [y, z, x]}[axis], -1)
    parts = [surf(g[i:j], mat, closed=(False, True), flip=axis == 'x' or axis == 'z', **kw) for i, j in zip(cuts, cuts[1:]) if j - i > 1]; return join(parts)


def join(parts, mat=None): return Part(np.concatenate([p.P for p in parts]), np.concatenate([p.N for p in parts]), np.concatenate([p.Q for p in parts]), parts[0].mat if mat is None else mat, parts[0].sway, parts[0].name)


def sweep(c, r, mat, k=10, flat=1., up=(0, 1, 0), q=None, twist=0., **kw):
    c = np.asarray(c, 'f8'); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; x = np.cross(d, up); x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9; y = np.cross(d, x); a = np.linspace(0, 2 * np.pi, k + 1)[None, :, None] + np.linspace(0, twist, len(c))[:, None, None]; r = np.broadcast_to(np.asarray(r, 'f8'), (len(c),))[:, None, None]
    g = c[:, None] + r * (x[:, None] * np.cos(a) + y[:, None] * np.sin(a) * flat); Q = g if q is None else np.stack([np.broadcast_to(np.linspace(0, 1, k + 1)[None], (len(c), k + 1)), np.broadcast_to(np.linspace(0, 1, len(c))[:, None], (len(c), k + 1)), np.full((len(c), k + 1), q)], -1); return surf(g, mat, Q, True, (False, True), **kw)


def rbox(c, h, r, mat, n=5, M=None, **k):
    """box with rounded edges"""
    u = np.linspace(-1, 1, n); e = np.concatenate([[-1], np.linspace(-1, 1, n), [1]]); e = np.array([-1, -.97, -.9, .9, .97, 1.]); X, Y = np.meshgrid(e, e, indexing='ij'); O = np.ones_like(X); h = np.asarray(h, 'f8'); out = []
    for F in ((X, Y, O), (Y, X, -O), (O, X, Y), (-O, Y, X), (Y, O, X), (X, -O, Y)):
        v = np.stack(F, -1) * h; i = np.clip(v, -(h - r), h - r); d = v - i; L = np.linalg.norm(d, axis=-1, keepdims=True); m = d / np.maximum(L, 1e-9); out.append((i + m * r, m))
    f = lambda x: np.concatenate([np.stack([x[:-1, :-1], x[1:, :-1], x[1:, 1:]], 2).reshape(-1, 3), np.stack([x[:-1, :-1], x[1:, 1:], x[:-1, 1:]], 2).reshape(-1, 3)]); P = np.concatenate([f(a) for a, _ in out]); N = np.concatenate([f(b) for _, b in out])
    if M is not None: P, N = P @ M.T, N @ M.T
    return Part(P + c, N, P + c, mat, **k)


def shell(B, az, el, th, mat, nu=26, nv=14, o=(0, .46, 0), bulge=0., ridge=None, ends=True, disc=False, q=None, **k):
    """A plate grown out of the skin with real thickness and a bevelled rim. az, el: functions of (u, v) in 0..1"""
    E = np.array([0, .0, .012, .035]); eu = np.r_[E, np.linspace(.08, .92, nu), 1 - E[::-1]] if ends else np.linspace(0, 1, nu + 8); ev = np.r_[E, np.linspace(.08, .92, nv), 1 - E[::-1]]
    lift = lambda x: np.interp(np.arange(len(x)), [0, 1, 2, 3, len(x) - 4, len(x) - 3, len(x) - 2, len(x) - 1], [-.25, .55, .88, 1, 1, .88, .55, -.25]); lu = lift(eu) if ends else np.ones(len(eu)); lv = lift(ev)
    if disc: lv = np.where(np.arange(len(ev)) < len(ev) // 2, 1., lv)
    U, V = np.meshgrid(eu, ev, indexing='ij'); L = np.minimum(lu[:, None], lv[None]); d = az_el(az(U, V), el(U, V)); o = np.asarray(o, 'f8'); t = cast(B, o, d); t = t + th * L + bulge * np.sin(np.pi * U) * np.sin(np.pi * V) * (L > .9)
    if ridge is not None: t = t + ridge(U, V) * (L > .9)
    g = o + d * t[..., None]; return surf(g, mat, None if q is None else q(g, U, V), closed=(False, not True), flip=False, **k).outward(o)


def _outward(self, o):
    f = np.sign(((self.P - o) * self.N).sum(1).mean()); self.N *= f if f else 1; return self
Part.outward = _outward


def screw(p, n, r, mat=52):
    z = np.asarray(n, 'f8') / np.linalg.norm(n); x = np.cross(z, (.3, 1, .2)); x /= np.linalg.norm(x); y = np.cross(z, x); q = lathe([(r, -r * .6), (r, r * .35), (r, r * .35), (r * .82, r * .6), (r * .30, r * .62), (r * .30, r * .62), (r * .26, r * .2), (0, r * .2)], mat, 10, 'z'); M = np.stack([x, y, z], 1); return q.moved(M, p)


_skin = {}
def on_skin(B, a, e, up=0., o=(0, .46, 0)): d = az_el(np.array(a), np.array(e)); o = np.asarray(o, 'f8'); return o + d * (cast(B, o, d) + up), d


def gem(r, mat, squash=1.):
    a = np.linspace(0, 2 * np.pi, 9)[:-1]; ring = lambda rr, z, o=0.: np.stack([rr * np.cos(a + o), rr * np.sin(a + o) * squash, np.full(8, z)], -1); t = [ring(.55, .42), ring(.88, .22, np.pi / 8), ring(1., 0), ring(.0001, -.55)]; T = []
    for i in range(8): T.append([t[0][0], t[0][i], t[0][(i + 1) % 8]])
    for A, B in zip(t, t[1:]):
        for i in range(8): j = (i + 1) % 8; T += [[A[i], B[i], B[j]], [A[i], B[j], A[j]]]
    T = np.array(T) * r; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); T, n = T[L > 1e-12], n[L > 1e-12] / L[L > 1e-12, None]; n *= np.sign((n * T.mean(1)).sum(1))[:, None]; return Part(T, np.repeat(n, 3, 0), T, mat)


D = np.radians


# ---- the wardrobe: everything a form wears, in the rest space of that form -------------------------------------------
def wear_azure():
    r = np.random.default_rng(5); B = FORMS['azure']; P = []
    for i in range(300):                                        # strands: swept back, uneven in length and width, a few falling over the band
        a = r.uniform(-np.pi, np.pi); f = np.cos(a); e = np.arcsin(r.uniform(np.sin(D(44)), 1.)); p, d = on_skin(B, a, e, -.045); L = r.uniform(.26, .60) * (1.15 if f < .2 else .92) * (1.3 if r.uniform() < .12 else 1); w = r.uniform(.017, .043) * (1.25 if i % 3 == 0 else .8); back = np.array([.16 + .55 * np.sin(a), .30, -1.]); back /= np.linalg.norm(back); lift = .55 + .35 * np.sin(e)
        t = np.linspace(0, 1, 13)[:, None]; curl = r.uniform(-.20, .20); c = p + d * L * lift * (t - .55 * t * t) * 1.15 + back * L * t ** 1.45 * r.uniform(.75, 1.15) + np.cross(back, d) * curl * np.sin(t * 3.) * L + np.array([0, 1, 0]) * t ** 3 * L * r.uniform(-.28, .16)
        P.append(sweep(c, w * ((1 - t[:, 0] ** 1.7) ** .85 * (.75 + .45 * np.sin(np.pi * t[:, 0])) + .015), 31, 7, .38, d + (.01, 0, .02), q=r.uniform(), sway=1.))
    P = [join(P)]; el = lambda u, v: D(36) + D(7) * np.sin(u * 2 * np.pi + .9) + D(8.5 + 2 * np.sin(u * 9)) * (v - .5) + D(3) * np.cos(u * 2 * np.pi); P.append(shell(B, lambda u, v: u * 2 * np.pi, el, .020, 33, 72, 8, ends=False, ridge=lambda u, v: .004 * np.sin(v * 22)))
    p, d = on_skin(B, 0., D(36) + D(7) * np.sin(.9) + D(3), .022); M = np.stack([[1, 0, 0], np.cross(d, [1, 0, 0]), d], 1); P += [gem(.040, 32, 1.35).moved(M, p + d * .008), lathe([(.040, -.01), (.058, -.006), (.060, .008), (.050, .016), (.044, .010)], 52, 28, 'z').moved(M * [[1, 1.3, 1]], p)]
    for s in (-1, 1):                                            # loose ends of the band, tied at the back
        t = np.linspace(0, 1, 12)[:, None]; p, d = on_skin(B, np.pi + s * .12, D(33), .02); c = p + d * t * .16 + np.array([s * .13, -.05, -.30]) * t + np.array([0, -.16, 0]) * t * t; g = np.stack([c + np.array([0, .035, 0]) * k * (1 + .5 * t) for k in (-1, -.3, .3, 1)], 1); P.append(surf(g, 33, np.dstack([g, ])[..., :3], sway=.8))
    return P


def petal(L, w, cup, mat, n=(16, 9), curl=.5, thick=.014, **k):
    u = np.linspace(-1, 1, n[1]); v = np.linspace(0, 1, n[0]); V, U = np.meshgrid(v, u, indexing='ij'); W = w * np.sin(np.pi * np.clip(V * .90 + .08, 0, 1) ** .75) ** .8; tip = .04 * L * np.exp(-(U * 5) ** 2) * V ** 6
    g = np.stack([U * W, L * (V - .25 * curl * V ** 2) + tip, cup * W * U * U * 1.2 - curl * L * V ** 2 * .55 + .012 * np.sin(U * 9 + V * 5)], -1); a = surf(g, mat, np.stack([U * .5 + .5, V, U * 0], -1), **k); n_ = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1)); n_ /= np.linalg.norm(n_, axis=-1, keepdims=True) + 1e-9; T = thick * np.clip(np.minimum(1 - np.abs(U), 1 - V) * 6, 0, 1)[..., None]
    b = surf(g + n_ * T, mat, np.stack([U * .5 + .5, V, U * 0], -1)); a.N *= -1; return join([b, a])


def frame(d, up=(0, 1, 0)): d = np.asarray(d, 'f8') / np.linalg.norm(d); x = np.cross(up, d); x /= np.linalg.norm(x) + 1e-9; return np.stack([x, np.cross(d, x), d], 1)


def wear_tyrant():
    B = FORMS['tyrant']; P = []
    for a, e, L, w, tilt, roll in ((0, 74, .50, .150, .05, .0), (52, 60, .44, .135, .45, -.25), (-48, 62, .58, .145, .38, .3), (108, 56, .36, .12, .7, -.4), (-112, 57, .47, .125, .62, .4), (165, 58, .52, .15, .6, .0), (-160, 66, .40, .12, .4, .2), (24, 80, .33, .10, .1, .15), (-20, 82, .38, .10, .1, -.15)):
        p, d = on_skin(B, D(a), D(e), -.05); out = np.array([np.sin(D(a)), 0, np.cos(D(a))]); up = np.array([0, 1., 0]) * np.cos(tilt) + out * np.sin(tilt); z = np.cross(np.cross(up, -out), up); M = np.stack([np.cross(up, -out) / np.linalg.norm(np.cross(up, -out)), up, z / np.linalg.norm(z)], 1); P.append(petal(L, w, .9, 34, curl=.42).moved(M @ rot(0, 0, roll), p))
    for s in (-1, 1):                                            # horns, unequal, pointing back
        k = 1.12 if s > 0 else .9; p, d = on_skin(B, s * D(82), D(26), -.05); t = np.linspace(0, 1, 26)[:, None]; c = p + np.array([s * .34, .10, -.02]) * t * k + np.array([-s * .05, .30, -.34]) * t ** 2 * k; r = .098 * (1 - t[:, 0]) ** .8 * (1 + .07 * np.sin(t[:, 0] * 62)) + .002; h = sweep(c, r, 35, 14, .85, (0, 1, .2), q=.5); P.append(h); P.append(lathe([(.09, -.02), (.118, .0), (.122, .03), (.10, .045)], 41, 22, 'z').moved(frame(c[2] - c[0]), p + (c[1] - c[0]) * .8))
    return P


def wear_mochi():
    P = []
    for a, L, w in ((0, .40, .13), (32, .31, .10), (-32, .31, .10)): d = np.array([np.sin(D(a)), np.cos(D(a)), -.55]); M = np.stack([np.cross(d, [0, 0, 1.]), d, [0, 0, 1.]], 1); M /= np.linalg.norm(M, axis=0); P.append(petal(L, w, .5, 36, curl=.5, thick=.006).moved(M, (np.sin(D(a)) * .10, .72, -.44)))
    return P


def oval(cx, cy, rx, ry, p=2.): return (lambda u, v: D(cx) + D(rx) * v * np.sign(np.cos(u * 2 * np.pi)) * np.abs(np.cos(u * 2 * np.pi)) ** (2 / p)), (lambda u, v: D(cy) + D(ry) * v * np.sign(np.sin(u * 2 * np.pi)) * np.abs(np.sin(u * 2 * np.pi)) ** (2 / p))


def ringon(B, cx, cy, rx, ry, w, th, mat, p=2., n=64, **k): a, e = oval(cx, cy, rx, ry, p); return shell(B, lambda u, v: a(u, 1 + (v - .5) * w), lambda u, v: e(u, 1 + (v - .5) * w), th, mat, n, 6, ends=False, **k)


def wear_chrono():
    B = FORMS['chrono']; P = []; ex, ey = 54., 34.; yc = 13.
    a, e = oval(0, yc, ex, ey, 2.5); eye = EYE['chrono'][0]
    P.append(shell(B, lambda u, v: a(u, v), lambda u, v: e(u, v), .030, 45, 60, 14, ends=False, disc=True, q=lambda g, U, V: np.stack([g[..., 0], g[..., 1] - eye - .02, g[..., 2]], -1)))
    P.append(ringon(B, 0, yc, ex, ey, .11, .050, 46, 2.5)); P.append(ringon(B, 0, yc, ex * 1.075, ey * 1.085, .035, .040, 47.1, 2.5))
    # ceramic shell: the back and crown in four plates with gaps, all around the panel
    for a0, a1, e0, e1, m, th in ((63, 178, -8, 34, 44.2, .036), (-178, -63, -8, 34, 44.2, .036), (63, 178, 36, 60, 44.2, .040), (-178, -63, 36, 60, 44.2, .040), (-180, 180, 62, 89.5, 44.2, .044), (62, 178, -20, -10, 44.9, .030), (-178, -62, -20, -10, 44.9, .030)):
        P.append(shell(B, lambda u, v, a0=a0, a1=a1: D(a0 + (a1 - a0) * u), lambda u, v, e0=e0, e1=e1: D(e0 + (e1 - e0) * v), th, m, 34, 10, ends=a1 - a0 < 300))
        if a1 - a0 < 300:
            for u in (.05, .95):
                for v in (.12, .88): p, d = on_skin(B, D(a0 + (a1 - a0) * u), D(e0 + (e1 - e0) * v), th); P.append(screw(p, d, .0085))
    P.append(shell(B, lambda u, v: D(-60 + 120 * u), lambda u, v: D(51 + 9.5 * v + 3 * np.sin(np.pi * u)), .040, 44.2, 30, 8))
    for s in (-1, 1):                                            # communication discs: nested rings, glow, a short blade antenna
        p, d = on_skin(B, s * D(90), D(12), .03); M = frame((s, 0, 0)); q = [lathe([(.135, -.05), (.150, -.02), (.150, .030), (.150, .030), (.138, .044), (.118, .044)], 44.9, 44, 'z'), lathe([(.118, .044), (.116, .022), (.098, .022), (.098, .022), (.096, .034)], 46, 44, 'z'), lathe([(.096, .034), (.090, .040), (.080, .040), (.076, .034)], 47.1, 44, 'z'), lathe([(.076, .034), (.076, .052), (.076, .052), (.050, .060), (.044, .050), (.0, .052)], 52, 44, 'z')]
        q += [screw((.127 * np.cos(x), .127 * np.sin(x), .044), (0, 0, 1), .007) for x in np.arange(8) * np.pi / 4]; P += [x.moved(M, p) for x in q]; P.append(rbox((0, 0, 0), (.016, .13, .030), .008, 44.9).moved(rot(0, -.35), p + np.array([s * .035, .20, -.05]))); P.append(rbox((0, 0, 0), (.018, .012, .032), .006, 47.1).moved(rot(0, -.35), p + np.array([s * .035, .325, -.095])))
    # chest core below the display, and the pocket: rim, door, folded space inside
    P.append(ringon(B, 0, -30, 11, 6.5, .30, .045, 52)); a, e = oval(0, -30, 9.6, 5.4); P.append(shell(B, a, e, .034, 47.1, 24, 6, ends=False, disc=True)); a, e = oval(0, -30, 9.8, 5.6); P.append(shell(B, a, e, .050, 49, 24, 6, ends=False, disc=True, bulge=.0))
    return P


@lru_cache(64)
def pocket(open_):
    """open_: 0 closed .. 1. The half moon hatch on the belly; behind it a lit well that is deeper than the body."""
    B = FORMS['chrono']; e0, w, h = -39., 27., 17.
    half = lambda k: (lambda u, v: D(w * k) * v * np.cos(np.pi * (1 + u)), lambda u, v: D(e0) + D(h * k) * v * np.sin(np.pi * (1 + u)))
    P = []; a, e = half(1.); P.append(shell(B, lambda u, v: D(w) * (1 + .13 * (v - .5)) * np.cos(np.pi * (1 + u)), lambda u, v: D(e0) + D(h) * (1 + .13 * (v - .5)) * np.sin(np.pi * (1 + u)), .034, 44.9, 40, 6)); P.append(shell(B, lambda u, v: D(w * (2 * u - 1)), lambda u, v: D(e0 + 2.2 * (v - .5)), .036, 46, 24, 4))
    P.append(shell(B, a, e, .006, 78, 40, 10, ends=False, disc=True, q=lambda g, U, V: np.stack([g[..., 0] * 6, (g[..., 1] - .16) * 8, V], -1))); d = shell(B, *half(.94), .026, 44.9, 40, 8, ends=False, disc=True)
    p0, dd = on_skin(B, 0, D(e0 - h), .02); ang = open_ * 2.0; c, s = np.cos(ang), np.sin(ang); M = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); P.append(d.moved(M, p0 - M @ p0)); return P


def wear_titan():
    B = FORMS['titan']; P = []; add = lambda name, *p: [setattr(x, 'name', name) or P.append(x) for x in p]
    add('suit', shell(B, lambda u, v: u * 2 * np.pi, lambda u, v: D(-44 + 22 * v), .010, 54, 60, 8, ends=False, q=lambda g, U, V: np.stack([U * 3, V * .6, U * 0], -1)))
    # helmet: three overlapping shells like wing cases, a titanium keel between them
    add('helm', shell(B, lambda u, v: D(-4 - 112 * u), lambda u, v: D(38 + 5 * np.sin(np.pi * u) + (47 - 5 * np.sin(np.pi * u)) * v), .052, 50, 34, 14, ridge=lambda u, v: .010 * np.sin(v * np.pi * 3) ** 8)); add('helm', shell(B, lambda u, v: D(4 + 112 * u), lambda u, v: D(38 + 5 * np.sin(np.pi * u) + (47 - 5 * np.sin(np.pi * u)) * v), .052, 50, 34, 14, ridge=lambda u, v: .010 * np.sin(v * np.pi * 3) ** 8))
    add('helm2', shell(B, lambda u, v: D(105 + 150 * u), lambda u, v: D(30 + 48 * v), .074, 51, 36, 14, ridge=lambda u, v: .012 * np.exp(-((v - .5) * 9) ** 2)))
    s = np.linspace(D(40), D(140), 34); pts = []
    for q in s: d = np.array([0, np.sin(q), np.cos(q)]); o = np.array([0, .46, 0]); pts.append(o + d * (cast(B, o, d) + .075))
    add('keel', sweep(pts, .034 * np.sin(np.linspace(.25, np.pi - .2, 34)) ** .6, 52, 10, .75, (1, 0, 0))); add('keel', *[screw(np.array(pts[i]) + np.array([0, np.sin(s[i]), np.cos(s[i])]) * .028, (0, np.sin(s[i]), np.cos(s[i])), .009) for i in range(5, 32, 5)])
    for sg in (-1, 1):                                           # sensors and feelers
        p, d = on_skin(B, sg * D(72), D(24), .045); M = frame(d); add('sensor', *[x.moved(M, p) for x in (lathe([(.062, -.03), (.070, .0), (.066, .026), (.066, .026), (.050, .034)], 46, 28, 'z'), lathe([(.050, .034), (.046, .030), (.030, .040), (0, .044)], 53, 24, 'z'), lathe([(.074, .004), (.080, .010), (.074, .016)], 52, 28, 'z'))])
        p, d = on_skin(B, sg * D(20), D(58), .05); t = np.linspace(0, 1, 40)[:, None]; c = p + np.array([sg * .10, .34, .10]) * t + np.array([sg * .12, -.02, -.52]) * t ** 2; r = (.020 * (1 - .65 * t[:, 0])) * (1 + .30 * (np.sin(t[:, 0] * 70) > .5)); add('feeler', sweep(c, r, 50, 9, 1., (1, 0, .1), sway=.35), lathe([(.036, -.02), (.040, .01), (.028, .035)], 52, 20, 'z').moved(frame(c[1] - c[0]), p)); u = lathe([(.0, -.026), (.022, -.012), (.026, .006), (.012, .028), (0, .032)], 53, 14, 'z'); u.sway = .35; add('feeler', u.moved(frame(c[-1] - c[-2]), c[-1]))
    # visor over the face
    a, e = oval(0, 7, 47, 25, 2.4); add('visor', shell(B, a, e, .058, 49, 50, 12, ends=False, disc=True)); add('visor', ringon(B, 0, 7, 47.5, 25.5, .13, .070, 52, 2.4)); add('visor', ringon(B, 0, 7, 53, 29.5, .05, .050, 50, 2.4))
    # chest, shoulders, abdomen, back
    for i, (e0, e1, w, m) in enumerate(((-28, -21, 54, 51), (-49, -41, 40, 50), (-57, -50, 34, 51))): add('chest', shell(B, lambda u, v, w=w: D(w * (2 * u - 1)), lambda u, v, e0=e0, e1=e1: D(e0 + (e1 - e0) * v - 4 * np.sin(np.pi * u)), .046 - .006 * i, m, 26, 7, ridge=lambda u, v: .008 * np.exp(-((u - .5) * 14) ** 2)))
    for sg in (-1, 1):
        add('shoulder', shell(B, lambda u, v: sg * D(62 + 56 * u), lambda u, v: D(-6 + 27 * v), .062, 51, 20, 10, bulge=.045), shell(B, lambda u, v: sg * D(66 + 48 * u), lambda u, v: D(-15 + 10 * v), .046, 50, 20, 6), shell(B, lambda u, v: sg * D(62 + 56 * u), lambda u, v: D(19 + 4 * v), .080, 52, 20, 4))
        for u in (66, 114): p, d = on_skin(B, sg * D(u), D(0), .072); add('shoulder', screw(p, d, .012))
        for i in range(3): add('side', shell(B, lambda u, v: sg * D(60 + 62 * u), lambda u, v, i=i: D(-50 + 9 * i + 7.5 * v), .030, 50 if i % 2 else 51, 16, 5))
        q = [on_skin(B, sg * D(x), D(y), .062)[0] for x, y in ((14, -33), (30, -29), (47, -24), (56, -12), (60, 2), (68, 14))]; from scipy.interpolate import CubicSpline; c = CubicSpline(np.linspace(0, 1, 6), q)(np.linspace(0, 1, 30)); add('pipe', sweep(c, .0135, 53, 8), *[lathe([(.018, -.012), (.022, -.006), (.022, .006), (.018, .012)], 52, 12, 'z').moved(frame(c[i + 1] - c[i]), c[i]) for i in (2, 9, 16, 23)])
    add('back', shell(B, lambda u, v: D(140 + 80 * u), lambda u, v: D(-28 + 50 * v), .070, 46, 22, 10)); add('back', *[shell(B, lambda u, v, i=i: D(150 + 60 * u), lambda u, v, i=i: D(-22 + 8 * i + 3.2 * v), .105, 52 if i % 2 else 50, 14, 4) for i in range(5)]); add('back', *[shell(B, lambda u, v, i=i: D(152 + 56 * u), lambda u, v, i=i: D(-17.5 + 8 * i + 2. * v), .085, 53, 14, 4) for i in range(4)])
    # belt
    add('belt', shell(B, lambda u, v: u * 2 * np.pi, lambda u, v: D(-38 + 9.5 * v), .040, 46, 70, 6, ends=False)); add('belt', *[shell(B, lambda u, v, a=a: D(a - 6 + 12 * u), lambda u, v: D(-37 + 7.5 * v), .052, 52, 8, 5) for a in (45, 75, 105, 135, 165, 195, 225, 255, 285, 315)])
    return P


BELT_AT, BELT_N = None, None


@lru_cache(64)
def belt_core(spin, lock, slot_glow):
    """The controller on the belt: frame, two gear trains, turning disc with 24 marks, chip slot, cover. Its own frame faces +z."""
    k = 1.0; P = [lathe([(.125, -.03), (.150, -.02), (.158, .0), (.158, .030), (.158, .030), (.150, .042), (.128, .042), (.128, .042), (.124, .012)], 52, 64, 'z'), lathe([(.124, .012), (.0, .012)], 46, 48, 'z')]
    for r, n, s, z, m in ((.108, 28, 1, .017, 41), (.050, 12, -2.2, .026, 41)):
        a = np.linspace(0, 2 * np.pi, n * 6 + 1); w = r * (1 + .085 * np.clip(np.sin(a * n) * 2.2, -1, 1)); g = lambda zz, q: np.stack([w * q * np.cos(a), w * q * np.sin(a), np.full_like(a, zz)], -1); P.append(join([surf(np.stack([g(z - .008, 1), g(z + .006, 1)]), m, closed=(False, True), flip=True), surf(np.stack([g(z + .006, 1), g(z + .006, .62)]), m, closed=(False, True), flip=True)]).moved(rot(0, 0, spin * s)))
    d = [lathe([(.092, .020), (.092, .032), (.092, .032), (.086, .036), (.060, .036), (.060, .036), (.056, .031), (.0, .031)], 50, 56, 'z')]
    for i in range(24): a = i * np.pi / 12; d.append(rbox((0, .076, .0365), (.0016 if i % 6 else .003, .0075 if i % 6 else .011, .0018), .0008, 53).moved(rot(0, 0, a)))
    d += [rbox((0, .0, .036), (.040, .0105, .006), .003, 46), rbox((0, .0, .0425), (.036, .0066, .0010), .0004, 53 if slot_glow else 54), rbox((-.047, 0, .037), (.006, .014, .006), .002, 52), rbox((.047, 0, .037), (.006, .014, .006), .002, 52)]
    P += [x.moved(rot(0, 0, spin * .6)) for x in d]
    for i in range(4): a = i * np.pi / 2 + np.pi / 4; q = .136 - .020 * lock; P.append(rbox((0, 0, 0), (.020, .013, .012), .004, 51).moved(rot(0, 0, a), (q * np.cos(a), q * np.sin(a), .046))); P.append(screw((.142 * np.cos(a + .4), .142 * np.sin(a + .4), .041), (0, 0, 1), .0065))
    P += [rbox((.0, .143, .043), (.018, .006, .004), .002, 53)]; return P


def chip():
    """The growth chip: a machined cartridge 0.07 H wide."""
    P = [rbox((0, 0, 0), (.035, .040, .0062), .0025, 51), rbox((0, .010, .0062), (.024, .017, .0014), .0008, 46), rbox((0, .010, .0074), (.019, .0022, .0007), .0003, 53), rbox((0, .010, .0074), (.0022, .013, .0007), .0003, 53), rbox((0, .036, 0), (.037, .006, .0078), .002, 52), rbox((0, .010, -.0062), (.022, .020, .0010), .0006, 52)]
    P += [rbox((-.024 + i * .008, -.036, .0058), (.0026, .0065, .0012), .0004, 56) for i in range(7)] + [screw((x, .027, .0066), (0, 0, 1), .0032) for x in (-.029, .029)]; return P


def wear_cupid():
    r = np.random.default_rng(11); B = FORMS['cupid']; P = []
    fold = lambda u, v: .020 * np.sin(u * 2 * np.pi * 13 + 2.2 * np.sin(v * 3 + u * 7)) * (1.15 - v) + .012 * np.sin(u * 2 * np.pi * 29 + v * 4) * (1 - v)
    P.append(shell(B, lambda u, v: u * 2 * np.pi, lambda u, v: D(-72 + 54 * v + 5 * np.sin(u * 2 * np.pi + .6) * v), .050, 57, 220, 22, ends=False, ridge=fold))
    # sash from hip to shoulder, gathered in folds, then the hem band
    P.append(shell(B, lambda u, v: D(-150 + 300 * u), lambda u, v: D(-30 + 13 * np.sin(np.pi * (u - .5)) + 15 * (v - .5)), .072, 57, 90, 16, ridge=lambda u, v: .011 * np.sin(v * np.pi * 7 + u * 4) + .006 * np.sin(v * np.pi * 15))); P.append(shell(B, lambda u, v: u * 2 * np.pi, lambda u, v: D(-70 + 3.2 * v), .078, 56, 160, 4, ends=False, ridge=fold))
    p, d = on_skin(B, D(62), D(-19), .085); M = frame(d)
    for a, L in ((-70, .10), (-25, .12), (25, .12), (70, .10), (180, .07)): P.append(petal(L, .021, .3, 56, (10, 5), .15, .006).moved(M @ rot(0, 0, D(-a)), p))
    P.append(lathe([(.028, -.01), (.030, .010), (.020, .022), (0, .026)], 55, 20, 'z').moved(M, p))
    # curls: tapered locks wound round their own axis, growing outward and down from the crown
    for i in range(250):
        a = r.uniform(-np.pi, np.pi); f = np.cos(a); e = np.arcsin(r.uniform(np.sin(D(12 if f < .15 else 43 if f < .8 else 50)), 1.)); p, d = on_skin(B, a, e, -.015); n = 24; t = np.linspace(0, 1, n)[:, None]; L = r.uniform(.12, .24); turns = r.uniform(1.2, 2.2); rad = r.uniform(.026, .048); s = np.cross(d, r.normal(size=3)); s /= np.linalg.norm(s); y = np.cross(d, s); ph = t * turns * 2 * np.pi + r.uniform(0, 6.3); ax = d * np.sin(t * 1.7) * r.uniform(.08, .17) + np.array([np.sin(a) * .6, -.75, np.cos(a) * .4]) * L * t ** 1.5
        P.append(sweep(p + ax + (s * np.cos(ph) + y * np.sin(ph)) * rad * np.sin(np.pi * (.12 + .82 * t)) ** .7, r.uniform(.014, .024) * np.sin(np.pi * (.10 + .88 * t[:, 0])) ** .55, 79, 7, .8, (.2, 1, .1), q=r.uniform()))
    # halo: carved ring with leaves
    a = np.linspace(0, 2 * np.pi, 145)[:, None]; c = np.concatenate([.30 * np.cos(a), 0 * a, .30 * np.sin(a)], 1); H = [sweep(c, .021 + .0035 * np.sin(a[:, 0] * 36), 56, 10), sweep(c + (0, .013, 0), .006, 67, 6)]
    for i in range(24): q = i * np.pi / 12; H.append(petal(.075, .017, .4, 56, (8, 5), .2, .005).moved(rot(-q) @ rot(0, .5, -1.05), (.313 * np.cos(q), .0, .313 * np.sin(q))))
    P += [x.moved(rot(0, .16), (0, 1.24, -.03)) for x in H]; return P


@lru_cache(64)
def bow(draw):
    """Recurve bow, 1.65 H tall, in its own frame: grip at the origin, arrow flies to +z. The limbs bend with the draw."""
    n = 46; t = np.linspace(-1, 1, n); s = np.abs(t); y = t * .83 * (1 - .085 * draw * s); z = .10 * np.cos(np.pi * s * .5) - .20 * s ** 2 + .30 * np.clip(s - .70, 0, 1) ** 1.3 * 1.6 - draw * .24 * s ** 2.2 * (1 - .3 * s); c = np.stack([0 * t, y, z], 1); r = .034 * (1 - .74 * s ** 1.4) + .010 * np.exp(-(s * 9) ** 2)
    P = [sweep(c, r, 56, 14, .62, (1, 0, 0))]; tip = c[[2, -3]]; rest = (tip[0] + tip[1]) / 2; nock = np.array([0, 0, rest[2] - .02 - .50 * draw])
    for i in range(-9, 10):
        if i: j = n // 2 + int(i * 2.1); P.append(petal(.062 * (1 - .035 * abs(i)), .015, .4, 56, (8, 5), .3, .004).moved(frame(c[j + 1] - c[j], (1, 0, 0)) @ rot(0, .9 * (1), 0), c[j] + (0, 0, r[j] * .6)))
    a = np.linspace(-.085, .085, 18); P.append(sweep(np.stack([0 * a, a, np.interp(a, c[:, 1], c[:, 2])], 1), .0405, 55, 16, .85, (1, 0, 0)))
    for y0 in (-.10, .10): P.append(lathe([(.034, -.012), (.050, -.006), (.050, .006), (.034, .012)], 56, 24, 'y').moved(np.eye(3), (0, y0, np.interp(y0, c[:, 1], c[:, 2]))))
    for i in (6, 11, 34, 39): b = ico(2).reshape(-1, 3); P.append(Part(b * .016 + c[i] + (0, 0, r[i] * .6), b, b, 55))
    for i in (2, -3): q = c[i]; P.append(lathe([(.0, -.02), (.014, -.012), (.014, .012), (0, .02)], 56, 12, 'y').moved(np.eye(3), q))
    return P, tip, nock


def arrow():
    """flies along +z; origin at the nock, 1.02 H long; heart cut from a single stone inside a gold setting"""
    L = .93; P = [lathe([(.0088, .0), (.0105, .02), (.0095, L * .5), (.0095, L)], 56, 14, 'z')]
    for z in (.03, .25, L - .05): P.append(lathe([(.0095, z - .010), (.0155, z - .004), (.0155, z + .004), (.0095, z + .010)], 56, 16, 'z'))
    for i in range(3):
        u = np.linspace(0, 1, 14); h = .062 * np.sin(np.pi * np.clip(u * .9 + .06, 0, 1) ** .7) ** .8; g = np.stack([np.stack([0 * u, .008 + 0 * u, .045 + .19 * u], 1), np.stack([.003 * np.sin(u * 40), .008 + h, .030 + .18 * u], 1)], 1); q = np.stack([np.broadcast_to([0., .9], (14, 2)), np.repeat(u[:, None], 2, 1), np.ones((14, 2))], -1); P.append(surf(g, 58, q).moved(rot(0, 0, i * 2 * np.pi / 3)))
    a = np.linspace(0, 2 * np.pi, 29); hx, hy = np.sin(a) ** 3 * .95, .80 * np.cos(a) - .31 * np.cos(2 * a) - .12 * np.cos(3 * a) - .06 * np.cos(4 * a); R_ = .082; o = np.stack([hx, -hy], 1) * R_            # point of the heart leads the way
    lay = [(1., 0.), (.80, .024), (.46, .036), (0., .038)]; T = []
    for s in (-1, 1):
        for (k0, d0), (k1, d1) in zip(lay, lay[1:]):
            for i in range(28): j = i + 1; A, B_, C, E = [np.array([d * s, o[m, 0] * k, o[m, 1] * k]) for m, k, d in ((i, k0, d0), (j, k0, d0), (j, k1, d1), (i, k1, d1))]; T += [[A, B_, C], [A, C, E]]
    T = np.array(T); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L2 = np.linalg.norm(n, axis=1); T, n = T[L2 > 1e-12], n[L2 > 1e-12] / L2[L2 > 1e-12, None]; n *= np.where((n * T.mean(1)).sum(1) < 0, -1, 1)[:, None]; z0 = L + .078; P.append(Part(T + (0, 0, z0), np.repeat(n, 3, 0), T, 59))
    rim = np.stack([0 * a, o[:, 0] * 1.03, o[:, 1] * 1.03 + z0], 1); P.append(sweep(rim, .0062, 56, 8, 1., (1, 0, 0)))
    for s in (-1, 1): t = np.linspace(0, 1, 16)[:, None]; P.append(sweep(np.concatenate([.028 * np.sin(np.pi * t) * s, .030 * np.sin(t * 2 * np.pi) * 0 + .002 * t, L - .03 + .13 * t], 1), .0045 * (1.2 - t[:, 0]), 56, 6))
    return P


def hammer():
    """Head along x (1.75 long, 1.32 across), handle down -y (1.85). Barrel shaped walnut, iron hoops, brass rivets, raised hearts."""
    r = lambda x: .60 + .06 * (1 - (x / .875) ** 2); xs = np.linspace(-.80, .80, 34); P = [lathe([(r(-.875) - .06, -.875), (r(-.86) - .02, -.858), (r(-.83), -.825)] + [(r(x), x) for x in xs] + [(r(.83), .825), (r(.86) - .02, .858), (r(.875) - .06, .875)], 40, 72)]
    for s in (-1, 1):
        e = lathe([(r(.875) - .06, 0), (.40, .004), (.0, .006)], 40.9, 64); P.append(e.moved(np.eye(3) if s > 0 else rot(np.pi), (s * .875, 0, 0)))
        for x in (.70, .30): q = r(x) + .004; P.append(lathe([(q, -.055), (q + .030, -.048), (q + .034, -.040), (q + .034, .040), (q + .030, .048), (q, .055)], 42, 72).moved(np.eye(3), (s * x, 0, 0))); P += [screw((s * x, (q + .032) * np.cos(a), (q + .032) * np.sin(a)), (0, np.cos(a), np.sin(a)), .030, 41) for a in np.arange(12) * np.pi / 6]
        q = r(.86); P.append(lathe([(q - .03, .02), (q + .012, .015), (q + .016, -.01), (q + .004, -.035)], 42, 72).moved(np.eye(3) if s > 0 else rot(np.pi), (s * .868, 0, 0)))
        a = np.linspace(0, 2 * np.pi, 65); hx, hy = np.sin(a) ** 3 * .95, .80 * np.cos(a) - .31 * np.cos(2 * a) - .12 * np.cos(3 * a) - .06 * np.cos(4 * a); o = np.stack([hx, hy], 1) * .40; g = np.stack([np.stack([np.full(65, .875 + h), o[:, 1] * k + .03, -o[:, 0] * k], 1) for h, k in ((-.01, 1.), (.045, 1.), (.062, .965), (.066, .92), (.066, .92), (.052, .84), (.052, .84), (.085, .60), (.098, .30), (.10, 0.))]); P += [x.moved(np.eye(3) if s > 0 else rot(np.pi)) for x in (surf(g[:5], 41, closed=(False, True)).outward(np.array([.8, 0, 0])), surf(g[4:7], 41, closed=(False, True)).outward(np.array([.5, 0, 0])), surf(g[6:], 41, closed=(False, True)).outward(np.array([.5, 0, 0])))]
    y = np.linspace(.70, -1.85, 40); rad = .088 + .018 * np.cos((y + .5) * 2.2); P.append(sweep(np.stack([0 * y, y, 0 * y], 1), rad, 40, 18, 1.12, (1, 0, 0)));  P[-1].Q = P[-1].Q[:, [1, 0, 2]]
    for z in (.69, -.69): P.append(lathe([(.19, -.02), (.20, .0), (.17, .035), (.11, .05), (.11, .05), (.10, .02)], 42, 36, 'y').moved(np.eye(3) if z > 0 else rot(0, np.pi), (0, z * .945, 0)))
    n = 420; t = np.linspace(0, 1, n); a = t * 2 * np.pi * 15; yy = -1.02 - .62 * t; P.append(sweep(np.stack([.108 * np.cos(a), yy, .118 * np.sin(a)], 1), .024, 43, 6, .5, (0, 1, 0)))
    P += [lathe([(.10, .10), (.13, .09), (.135, .03), (.135, -.03), (.10, -.10), (.05, -.125), (0, -.13)], 42, 36, 'y').moved(np.eye(3), (0, -1.86, 0)), lathe([(.11, .03), (.128, .02), (.128, -.02), (.11, -.03)], 41, 32, 'y').moved(np.eye(3), (0, -.98, 0)), lathe([(.11, .03), (.128, .02), (.128, -.02), (.11, -.03)], 41, 32, 'y').moved(np.eye(3), (0, -1.68, 0))]
    return P


@lru_cache(64)
def lamp(spin, on):
    """The shrinking torch, 0.95 H. Lens towards +x, origin at the middle of the grip."""
    P = []; u = np.linspace(-.40, .06, 80); a = np.linspace(0, 2 * np.pi, 73); U, A = np.meshgrid(u, a, indexing='ij'); k = np.maximum(np.abs(np.sin(U * 78 + A * 9)), np.abs(np.sin(U * 78 - A * 9))); R_ = .090 + .0055 * (1 - k) * -1.6 + .004; P.append(surf(np.stack([U, R_ * np.cos(A), R_ * np.sin(A)], -1), 41, closed=(False, True), flip=True))
    P += [lathe([(0, -.475), (.055, -.472), (.080, -.455), (.098, -.43), (.098, -.43), (.098, -.40), (.090, -.395)], 52, 40), lathe([(.090, .06), (.106, .065), (.106, .10), (.106, .10), (.096, .105)], 52, 48)]
    for i in range(6): x = .112 + i * .020; q = .118 + .006 * i; P.append(lathe([(.090, x), (q, x + .001), (q + .002, x + .004), (q, x + .009), (.090, x + .010)], 46, 52))
    P.append(lathe([(.098, .23), (.125, .24), (.182, .315), (.196, .335), (.196, .335), (.206, .338), (.210, .350), (.210, .440), (.210, .440), (.204, .455), (.186, .458), (.186, .458), (.182, .44)], 41, 64)); q = np.linspace(.03, 1, 14); P.append(lathe([(.180 * x, .285 + .155 * x * x) for x in q], 52, 56)); b = ico(2).reshape(-1, 3); P.append(Part(b * .030 + (.325, 0, 0), b, b, 67 if on else 55))
    P.append(lathe([(.182 * np.sin(x), .438 + .030 * np.cos(x)) for x in np.linspace(np.pi / 2, 0, 9)], 49, 56))
    for x, n, s, m in ((.365, 16, 1, 52), (.405, 12, -1, 42)):      # counter-rotating focus rings
        P.append(lathe([(.205, x - .014), (.222, x - .012), (.222, x + .012), (.205, x + .014)], m, 60)); P += [rbox((0, 0, 0), (.0105, .009, .010), .003, 46 if m == 52 else 41).moved(rot(0, a_, 0), (x, .224 * np.cos(a_), .224 * np.sin(a_))) for a_ in np.arange(n) * 2 * np.pi / n + spin * s]
    P += [rbox((-.02, .098, 0), (.055, .012, .026), .006, 52), rbox((-.005 + .018 * on, .112, 0), (.020, .010, .017), .006, 51), rbox((-.052, .110, 0), (.005, .003, .005), .002, 53 if on else 54)]; P += [screw((x, .109 * np.cos(q), .109 * np.sin(q)), (0, np.cos(q), np.sin(q)), .007) for x in (.082,) for q in np.arange(6) * np.pi / 3]; P += [screw((-.415, .099 * np.cos(q), .099 * np.sin(q)), (0, np.cos(q), np.sin(q)), .006) for q in np.arange(4) * np.pi / 2]
    return P


# ---- wings: roots on an arm of three bones; each row says how many feathers and how long ------------------------------
def wings(fold, flap, tip, wind, t):
    """Rows for feather.geom, both sides, in cupid's rest space. fold 0 closed..1 spread; flap and tip are angles, tip arrives later."""
    r = np.random.default_rng(77); out = []
    for sd in (-1, 1):
        o = np.array([sd * .20, .62, -.30]); sp = .25 + .75 * fold; b = [(.50, flap + .55 * sp - .10), (.62, flap * 1.1 + .30 * sp), (.62, tip * 1.2 - .15 + .05 * sp)]; J = [o]; X = []
        for L, a in b: d = np.array([sd * np.cos(a) * (.30 + .70 * fold), np.sin(a) + (1 - fold) * .5, -.10 - .55 * (1 - fold)]); d /= np.linalg.norm(d); X.append(d); J.append(J[-1] + d * L)
        J = np.array(J); at = lambda s: np.array([np.interp(s, [0, 1, 2, 3], J[:, k]) for k in range(3)]); ax = lambda s: X[min(int(s), 2)]; down = np.array([sd * -.02, -1., -.16])
        def row(n, s0, s1, L0, L1, w, a0, a1, lift, kind, back=0.):
            for i in range(n):
                u = (i + .5) / n; s = s0 + (s1 - s0) * u; root = at(s); m = a0 + (a1 - a0) * u ** 1.15; d = down * np.cos(m) + ax(s) * np.sin(m); jit = r.normal(0, .025, 3); d = d + jit + wind * .05 * np.array([np.sin(t * 9 + i * 1.7 + n), .3 * np.cos(t * 7 + i), np.sin(t * 8 + i * .9)]); d /= np.linalg.norm(d); f = np.array([0, 0, 1.]) ; side = np.cross(d, f) * -sd; side /= np.linalg.norm(side); L = (L0 + (L1 - L0) * u) * r.uniform(.94, 1.06); out.append(np.r_[root + f * lift + d * back, L, d, side + f * (.10 + .04 * r.normal()), w * r.uniform(.92, 1.08), -.16 - .05 * r.normal(), r.uniform(), kind])
        row(12, 2.0, 3.0, .98, .80, .115, .15, 1.42, .0, 1); row(15, .45, 2.0, .60, .92, .135, -.12, .15, .012, 1); row(16, .3, 2.95, .42, .50, .19, -.10, 1.25, .035, 0); row(18, .15, 2.98, .28, .32, .24, -.10, 1.2, .055, 0); row(16, .05, 2.95, .18, .20, .32, -.1, 1.15, .072, 0); row(20, .0, 2.9, .11, .12, .45, .0, 1.2, .085, 0, -.04); row(10, .0, .9, .22, .26, .30, -.35, -.05, .06, 0)
    return np.array(out)


# =====================================================================================================================
#  Putting an actor into the world
# =====================================================================================================================
_cache = {}
def wardrobe(name):
    if name not in _cache: _cache[name] = {'azure': wear_azure, 'tyrant': wear_tyrant, 'mochi': wear_mochi, 'chrono': wear_chrono, 'titan': wear_titan, 'cupid': wear_cupid, 'hammer': hammer, 'arrow': arrow, 'chip': chip}[name]()
    return _cache[name]


class Frame:
    """scale, orientation, position + the soft deformation of deform.glsl"""
    def __init__(s, T=(0, 0, 0), yaw=0., pitch=0., roll=0., size=1., squash=1., lean=(0, 0), belly=0., wob=(0, 0, 0), twist=0., M=None): s.R = rot(yaw, pitch, roll) if M is None else np.asarray(M, 'f8'); s.T = np.asarray(T, 'f8'); s.size = size; s.q = np.array([squash, *lean, belly], 'f8'); s.w = np.array([*wob, twist], 'f8')
    def soft(s, v):
        v = np.array(v, 'f8'); h = v[..., 1].copy(); tw = s.w[3] * h; c, n = np.cos(tw), np.sin(tw); x, z = c * v[..., 0] - n * v[..., 2], n * v[..., 0] + c * v[..., 2]; k = s.q[0] ** -.5 * (1 + s.q[3] * np.exp(-h * 3.5)); a = np.sin(h * 4 - s.w[2]) * h
        return np.stack([x * k + s.q[1] * h * h + s.w[0] * a, h * s.q[0], z * k + s.q[2] * h * h + s.w[1] * a], -1)
    def __call__(s, v): return s.soft(v) @ (s.R * s.size).T + s.T
    def rigid(s, v): return np.asarray(v) @ (s.R * s.size).T + s.T
    def normal(s, v, n):
        e = 3e-3; a = s.soft(v); X, Y, Z = [s.soft(v + e * np.eye(3)[i]) - a for i in range(3)]; m = np.cross(Y, Z) * n[:, :1] + np.cross(Z, X) * n[:, 1:2] + np.cross(X, Y) * n[:, 2:]; m = m @ s.R.T; return m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-20)


def dress(parts, F, body, sway=(np.zeros(3), np.zeros(3)), grow=None, soft=True):
    """Parts that live on a body -> (vertices, materials). grow(part, i) -> (amount 0..1, direction out) unfolds pieces from the skin."""
    out = []; bym = {}
    for i, p in enumerate(parts):
        P = p.P
        if grow is not None:
            a = grow(p, i)
            if a <= .001: continue
            if a < .999: c = p.c; d = c - (0, .46, 0); d = d / (np.linalg.norm(d) + 1e-9); k = 1 - a; ang = k * 1.6; ax = np.cross(d, (0, 1, .1)); ax /= np.linalg.norm(ax) + 1e-9; v = (P - c) * (a ** .5); v = v * np.cos(ang) + np.cross(ax, v) * np.sin(ang) + ax * (v @ ax)[:, None] * (1 - np.cos(ang)); P = c - d * .10 * k + d * .34 * np.sin(np.pi * a) * k + v
        ps = []
        for j in (0, 1):
            Pj = P + (p.sway * np.asarray(sway[j]) * (p.Q[:, 1:2] ** 2 if p.sway >= .5 else np.clip(P[:, 1:2] - .9, 0, 1)) if p.sway else 0.); ps.append(F[j](Pj) if soft else F[j].rigid(Pj))
        N = F[0].normal(P, p.N) if soft else p.N @ F[0].R.T; out.append((np.concatenate([ps[0], ps[1], N, p.Q], 1), p.mat + body * 100))
    if not out: return []
    return [(np.concatenate([v for v, _ in out]), np.concatenate([np.full(len(v) // 3, m) for v, m in out]))]


def merged(parts):
    """fewer, larger parts for speed: same material and sway together"""
    d = {}
    for p in parts: d.setdefault((p.mat, p.sway), []).append(p)
    return [join(v) for v in d.values()]


class Body:
    """One soft body for march.geom, with both ends of the shutter."""
    def __init__(s, id, blobs, F, face=None, arms=((), ()), mouth=None, skin=(.02, 0., 0., .3), lo=None, hi=None):
        s.id, s.blobs, s.F, s.arms, s.skin, s.mouth = id, blobs, F, arms, skin, mouth; c = np.concatenate([np.concatenate([b[:, :3] - b[:, 4:7], b[:, :3] + b[:, 4:7]]) for b in blobs]); a = [q[:, :3] for x in arms for q, *_ in x]
        if a: c = np.concatenate([c] + [x + d for x in a for d in (-.24, .24)])
        s.lo = c.min(0) - .07 if lo is None else lo; s.hi = c.max(0) + .09 if hi is None else hi; s.lo[1] = max(s.lo[1], -.06)
    def uniforms(s):
        n = len(s.blobs[0]); C, R = np.zeros((64, 4)), np.zeros((64, 4)); A, H = np.zeros((40, 4)), np.zeros((8, 4)); MC, MR = np.zeros((8, 4)), np.zeros((8, 4))
        for j in (0, 1):
            b = s.blobs[j]; C[j * 32:j * 32 + n] = b[:, :4]; R[j * 32:j * 32 + n, :3] = b[:, 4:7]; R[j * 32:j * 32 + n, 3] = 1 + (b[:, 7] if b.shape[1] > 7 else 0)
            for i, (pts, h) in enumerate(s.arms[j]): A[j * 20 + i * 5:j * 20 + i * 5 + 5] = pts; H[j * 4 + i] = h
            for i, m in enumerate(s.mouth[j] if s.mouth else ()): MC[j * 4 + i], MR[j * 4 + i] = m
        g = lambda f: np.stack([f(F) for F in s.F]).astype('f4')
        return dict(nBlob=n, nArm=len(s.arms[0]), nMouth=len(s.mouth[0]) if s.mouth else 0, blobC=C, blobR=R, armP=A, armH=H, mouthC=MC, mouthR=MR, skin=tuple(s.skin), frameM=g(lambda F: (F.R * F.size).T), frameT=g(lambda F: F.T), squash=g(lambda F: F.q), wobble=g(lambda F: F.w))


def arm(root, hand, r0=.10, r1=.055, hr=.085, open_=.5, amount=1., bend=(0, -.1, .1), roll=0.):
    """five points from inside the body to the hand; amount 0..1 pulls it back into the skin"""
    a, b = np.asarray(root, 'f8'), np.asarray(hand, 'f8'); b = a + (b - a) * amount; t = np.linspace(0, 1, 5)[:, None]; m = np.asarray(bend) * amount; p = a + (b - a) * t + m * np.sin(np.pi * t); r = r0 + (r1 - r0) * np.sin(np.pi / 2 * t) ** .8 * (1. if amount > .2 else amount * 5); g = min(1, amount * 1.6); open_ = -1. if open_ == -1. else -2.; return np.concatenate([p, r * (.35 + .65 * g)], 1), np.array([hr * (.3 + .7 * g), open_, 1. if amount > .015 else 0., roll])
