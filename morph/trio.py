"""The three specified models. Everything in units of the body height H = 1, +z is the front.
A  gel creature (outline fitted to the 44 control points by fit_a.py)   B  round swallower   C  round-headed robot cat
Each is the same list of 14 blended ellipsoids (x y z blend rx ry rz yaw), so A flows into B or C by moving the ellipsoids."""
from functools import lru_cache
import numpy as np
from pathlib import Path
def hexl(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return tuple(np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).round(4))
R_ = lambda *r: np.array([(*q, 0.)[:8] if len(q) == 7 else q for q in r], 'f8')
P2 = np.load(Path(__file__).parent / 'form_a.npy')
ZD = np.load(Path(__file__).parent / 'form_a_depth.npy'); ZC = np.zeros(14)
A = np.stack([P2[:, 0], P2[:, 1], ZC, P2[:, 2], P2[:, 3], P2[:, 4], ZD, np.zeros(14)], 1); A[:, 1] -= .018                      # rests on the ground with a broad flat foot
T = np.radians(21.)
B = R_((0, .565, 0, .1, .42, .43, .415), (0, .50, 0, .10, .36, .33, .36), (0, .66, 0, .10, .33, .30, .33), (.13, .66, 0, .10, .24, .24, .24), (-.13, .66, 0, .10, .24, .24, .24), (-.262, .127, .165, .03, .190, .125, .165, -T), (.262, .127, .165, .03, .190, .125, .165, T), (.15, .52, 0, .10, .24, .26, .24), (-.15, .52, 0, .10, .24, .26, .24), (0, .72, 0, .10, .25, .24, .25), (.235, .132, .08, .025, .2025, .1325, .245, T), (-.235, .132, .08, .025, .2025, .1325, .245, -T), (-.41, .53, 0, .055, .1175, .1475, .1125), (.41, .53, 0, .055, .1175, .1475, .1125))
C = R_((0, .248, 0, .1, .2225, .1825, .185), (0, .21, 0, .06, .205, .125, .165), (0, .706, 0, .035, .345, .294, .315), (.10, .74, 0, .10, .20, .20, .20), (-.10, .74, 0, .10, .20, .20, .20), (-.108, .115, 0, .045, .092, .085, .115), (.108, .115, 0, .045, .092, .085, .115), (0, .418, 0, .03, .200, .050, .172), (0, .25, .022, .08, .185, .15, .178), (0, .78, 0, .10, .20, .18, .20), (.115, .042, .030, .018, .110, .039, .135), (-.115, .042, .030, .018, .110, .039, .135), (-.160, .345, 0, .04, .055, .055, .065), (.160, .345, 0, .04, .055, .055, .065))
# halfway shapes: A drawn together (on the way to B), A drawn up tall (on the way to C)
MB = A.copy(); MB[:, :3] *= (.80, .95, .95); MB[:, 4:7] *= (.95, .98, 1.08); MB[[3, 4, 9, 12, 13], :3] = (.16, .62, 0), (-.18, .62, 0), (-.03, .66, 0), (-.28, .52, 0), (.28, .52, 0); MB[[3, 4, 9, 12, 13], 4:7] = (.20, .22, .22), (.18, .20, .20), (.20, .20, .22), (.13, .14, .14), (.13, .14, .14); MB[:, 3] = np.maximum(MB[:, 3], .16)
MC = A.copy(); MC[:, :3] *= (.62, 1.10, .85); MC[:, 4:7] *= (.68, 1.10, .86); MC[[3, 4, 9, 12, 13], :3] = (.10, .92, 0), (-.13, .90, 0), (-.02, .98, 0), (-.22, .50, 0), (.22, .48, 0); MC[[3, 4, 9, 12, 13], 4:7] = (.17, .17, .19), (.16, .16, .18), (.17, .16, .19), (.09, .10, .10), (.09, .10, .10); MC[:, 3] = np.maximum(MC[:, 3], .16)
BLUE, PINK, PURPLE = (0.1, 0.37, 0.98), (0.97, 0.26, 0.52), (0.48, 0.205, 0.9)              # what the gel has to be so that it ends up at #72BDF2, #F29BC8, #BC90E3 on screen
BALL, CAT = (.98,.27,.39), hexl('#079AD9')
def sm(x, a, b): x = min(max((x - a) / (b - a), 0.), 1.); return x * x * x * (x * (6 * x - 15) + 10)
def over(x, a, b): x = min(max((x - a) / (b - a), 0.), 1.); return 1 - np.exp(-6 * x) * np.cos(x * 8) * (1 - x) if x < 1 else 1.
mix = lambda a, b, k: np.asarray(a, 'f8') * (1 - k) + np.asarray(b, 'f8') * k


def ab(k):
    """A -> B: draw together, bumps melt in, inflate, arms, feet split off, blush. k 0..1 -> arguments for an Actor"""
    m = mix(A, MB, sm(k, 0, .30)); w = np.full(14, sm(k, .20, .62)); w[[12, 13]] = over(k, .46, .80); w[[10, 11]] = over(k, .50, .86); w[[5, 6]] = over(k, .54, .88); q = m * (1 - w[:, None]) + B * w[:, None]; b = sm(k, .25, .70)
    return dict(form=q, fid=2, totem=sm(k, .58, .88), style=(b, 0.), eye=(.747 - .002 * b - .05 * np.sin(np.pi * sm(k, 0, .55)), 0.), blush=sm(k, .72, .98), col=mix(PINK, BALL, b), squash=1 - .13 * np.sin(np.pi * sm(k, 0, .30)) + .10 * np.sin(np.pi * sm(k, .28, .60)), skin=(.012 * (1 - b), 0, 0, .3))


REST = ((-.165, .350, .0), (-.335, .245, .045)), ((.165, .350, .0), (.335, .245, .045))
def cat_arm(sg, hand=None, amount=1.):
    from actors import arm
    a, b = REST[0 if sg < 0 else 1]; b = b if hand is None else hand; return arm(a, b, .050, .046, .0565, -1., amount, bend=(sg * .02, -.012, .012))


def ac(k, left=None, right=None, pocket=0., bell=0.):
    """A -> C, in the thirteen steps of the specification"""
    m = mix(A, MC, sm(k, 0, .24)); w = np.full(14, sm(k, .30, .58)); w[[2, 3, 4, 9]] = over(k, .18, .52); w[[10, 11, 5, 6]] = sm(k, .38, .66); q = m * (1 - w[:, None]) + C * w[:, None]; e = sm(k, .32, .56)
    y = .747 + .13 * sm(k, 0, .24) * (1 - e) + .018 * e; s = dict(eyes=0., nose=0., whisk=sm(k, .62, .80), collar=over(k, .58, .76), bell=over(k, .72, .90), pocket=sm(k, .70, .88)); am = sm(k, .40, .72)
    return dict(form=q, fid=3, totem=k, style=(0., e), eye=(y, 0.), col=mix(BLUE, CAT, sm(k, .30, .62)), squash=1 + .10 * np.sin(np.pi * sm(k, .0, .34)) - .06 * np.sin(np.pi * sm(k, .34, .60)), skin=(.012 * (1 - e), 0, 0, .3), arms=(cat_arm(-1, left, am), cat_arm(1, right, am)), wear=[('cat', 1, cat_parts(*(round(float(s[n]), 3) for n in ('eyes', 'nose', 'whisk', 'collar', 'bell', 'pocket')), round(pocket, 3), round(bell, 3)))] if k > .46 else [])


def zs(x, y, F=C):
    from actors import cast
    x, y = np.broadcast_arrays(np.asarray(x, 'f8'), np.asarray(y, 'f8')); o = np.stack([x, y, x * 0], -1); return cast(F, o, np.broadcast_to([0., 0, 1.], o.shape), 60)


@lru_cache(1)
def _base():
    import actors as W; P = {}
    r = np.sin(np.linspace(0, np.pi / 2, 16)); r[0] = .01; a = np.linspace(0, 2 * np.pi, 49); RR, AA = np.meshgrid(r, a, indexing='ij'); u, v = RR * np.cos(AA), RR * np.sin(AA); P['eyes'] = []
    for sg in (-1, 1):
        x, y = sg * .0695 + .070 * u, .832 + .083 * v; z = zs(x, y) + .024 * np.sqrt(np.clip(1 - RR ** 2, 0, 1)) - .0025; P['eyes'].append(W.surf(np.stack([x, y, z], -1), 85, np.stack([x, y, u * 0 + sg], -1), closed=(False, True)).outward((0, .7, 0)))
    t = np.linspace(0, np.pi, 30); b = lambda r, m: W.lathe([(max(r * np.sin(q), 1e-5), -r * np.cos(q)) for q in t], m, 48, 'y').outward((0, 0, 0))
    P['nose'] = [b(.044, 81).moved(t=(0, .758, float(zs(0., .758)) + .013))]
    P['whisk'] = []
    for p, q in (((.115, .704), (.247, .755)), ((.126, .664), (.283, .670)), ((.118, .622), (.263, .568))):
        for sg in (-1, 1): s = np.linspace(0, 1, 18); x, y = sg * (p[0] + (q[0] - p[0]) * s), p[1] + (q[1] - p[1]) * s; P['whisk'].append((W.sweep(np.stack([x, y, zs(x, y) + .0012], 1), .0026 * np.clip(np.minimum(s, 1 - s) * 14 + .35, 0, 1), 84, 8), np.array([x[0], y[0], float(zs(x[0], y[0]))])))
    a = np.linspace(0, 2 * np.pi, 97); f = np.linspace(0, 2 * np.pi, 25); FF, AA = np.meshgrid(f, a, indexing='ij'); n = np.stack([np.sin(AA), AA * 0, np.cos(AA)], -1); g = n * (.2165, 0, .194) + n * (.021 * np.cos(FF))[..., None]; g[..., 1] += .424 + .0215 * np.sin(FF); P['collar'] = [W.surf(g, 82, closed=(True, True))]; c = P['collar'][0]; ctr = np.stack([c.P[:, 0], np.full(len(c.P), .424), c.P[:, 2]], 1); L = np.sqrt((ctr[:, 0] / .2165) ** 2 + (ctr[:, 2] / .194) ** 2); core = np.stack([ctr[:, 0] / L, ctr[:, 1], ctr[:, 2] / L], 1); s = np.sign(((c.P - core) * c.N).sum(1).mean()); c.N *= s
    B_ = b(.055, 83); B_.Q = B_.P / .055; tor = lambda r, k, y: W.lathe([(r + k * np.cos(q), y + k * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 17)], 86, 56, 'y')
    tr = tor(.0545, .0042, .010); tr2 = tor(.0530, .0036, .0185); lp = W.lathe([(.011 + .0042 * np.cos(q), .0042 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 13)], 86, 24, 'z').moved(t=(0, .056, -.006)); P['bell'] = [x.moved(t=(0, .372, .232)) for x in (B_, W.join([tr, tr2, lp]))]
    return P


@lru_cache(8)
def _pocket(o):
    """half disc with a real opening: outer face, lip, dark inside. o: how far the lip is pushed out"""
    import actors as W
    s = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 41)); v = np.r_[np.linspace(0, .12, 5), np.linspace(.18, 1, 18)]; S, V = np.meshgrid(s, v, indexing='ij'); H = .122 * np.sqrt(np.clip(1 - S ** 2, 1e-5, 1)); x = .126 * S; y = .265 - H * V; z = zs(x, y); edge = np.minimum(np.clip((1 - V) * H / .020, 0, 1), np.clip((1 - np.abs(S)) * .126 / .010, 0, 1)); e = np.sqrt(1 - (1 - edge) ** 2)
    out = (.0030 + .0125 * e) + o * .062 * (1 - S ** 2) * np.exp(-(V * H / .055) ** 2); inn = np.maximum(out - .0055, -.004); g = np.stack([x, y, z + out - .002], -1); i = np.stack([x, y, z + inn - .002], -1); q = np.stack([edge, V, S], -1); r = np.linspace(0, np.pi, 7)
    m = (out[:, 0] + inn[:, 0]) / 2; h = (out[:, 0] - inn[:, 0]) / 2; lip = np.stack([np.stack([x[:, 0], y[:, 0] + h * np.sin(a), z[:, 0] - .002 + m + h * np.cos(a)], -1) for a in r], 1); f = np.array([0, .25, .1])
    a = W.surf(g, 87, q).outward((0, .25, 0)); b = W.surf(i, 88, q); b.N *= -np.sign((b.N * [0, 0, 1]).sum(1).mean()); c = W.surf(lip, 87, np.ones(lip.shape)); c.N *= np.sign((c.N * [0, 1, 0]).sum(1).mean()); return [a, b, c]


@lru_cache(96)
def cat_parts(eyes=1., nose=1., whisk=1., collar=1., bell=1., pocket=1., open_=0., swing=0.):
    from actors import Part, rot, join
    P = _base(); out = []; at = lambda p, c, s: Part(np.asarray(c) + (p.P - c) * s, p.N, p.Q, p.mat, 0., p.name)
    if eyes > .02:
        for p, sg in zip(P['eyes'], (-1, 1)):
            c = np.array([sg * .0695, .832]); q = p.P.copy(); s = min(eyes, 1.08); xy = c + (q[:, :2] - c) * s; zz = zs(q[:, 0], q[:, 1]); q[:, 2] = (zs(xy[:, 0], xy[:, 1]) if s != 1 else zz) + (q[:, 2] - zz) * s; q[:, :2] = xy; Q = p.Q.copy(); Q[:, :2] = xy; out.append(Part(q, p.N, Q, p.mat))
    if nose > .02: out += [at(p, (0, .758, p.c[2] - .03), nose) for p in P['nose']]
    if whisk > .02: out += [at(p, c, whisk) for p, c in P['whisk']]
    if collar > .02: out += [Part((p.P - (0, .424, 0)) * (.80 + .20 * collar, .2 + .8 * collar, .80 + .20 * collar) + (0, .424, 0), p.N, p.Q, p.mat) for p in P['collar']]
    if bell > .02: M = rot(0, 0, swing); h = np.array([0, .424, .215]); out += [Part((p.P - h) * bell @ M.T + h, p.N @ M.T, p.Q, p.mat) for p in P['bell']]
    if pocket > .02: out += [Part(p.P - (0, 0, .018 * (1 - pocket)), p.N, p.Q, p.mat) for p in _pocket(open_)]
    d = {}
    for p in out: d.setdefault(p.mat, []).append(p)
    return [join(v) for v in d.values()]


# ---- the three characters as they are used in the film ----------------------------------------------------------------
def ballform(reach=0., lift=0.):
    """B with its two stub hands lifted, or drawn in because arms take their place"""
    q = B.copy(); q[[12, 13], 1] += lift; q[[12, 13], 0] *= 1 - .38 * reach; q[[12, 13], 4:7] *= 1 - .45 * reach; return q
def ball(hands=None, lift=0., **kw):
    """arguments of B; hands: two points to reach for"""
    from actors import arm
    d = ab(1.); d['form'] = ballform(float(hands is not None), lift)
    if hands is not None: d['arms'] = tuple(arm((sg * .34, .53, .02), h, .115, .092, .125, -1., bend=(0, -.02, .02)) for sg, h in zip((-1, 1), hands))
    d.update(kw); return d
def cat(left=None, right=None, pocket=0., bell=0., k=1., wear=(), squash=1., **kw):
    d = ac(k, left, right, pocket, bell); d['wear'] = list(wear) + d['wear']; d['squash'] *= squash; d.update(kw); return d
def jelly(t, *hits, amp=.030):
    """A with its top bumps trembling after the body: every bump a little later than the one before"""
    q = A.copy(); f = lambda x, t0: 0. if x < t0 else np.exp(-3.2 * (x - t0)) * np.sin(2 * np.pi * 2.6 * (x - t0))
    for j, r in enumerate((4, 12, 9, 3, 13)): u = t - .035 * j; k = (1., .8, .8, .6, 1.)[j]; q[r, 0] += k * amp * (sum(f(u, h) for h in hits) + .16 * np.sin(u * 2.7)); q[r, 1] += .6 * k * amp * (sum(f(u - .06, h) for h in hits) + .14 * np.sin(u * 3.3 + 1))
    return q
