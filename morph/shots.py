"""The sixteen shots. Every function receives a Scene and describes it with functions of story time (timing.py turns film time into story time)."""
import numpy as np
import actors as A, trio
from stagecraft import *
from actors import Part
from world import ico
pi, D = np.pi, np.radians
from timing import CUTS, content
LENS = lambda mm: float(np.degrees(2 * np.arctan(12 / mm)))
GOLD, CYAN, RED, VIO = (1., .62, .22), (.12, .70, 1.), (1., .10, .07), (.50, .16, 1.)
V = lambda *a: np.array(a, 'f8')
polar = lambda c, r, a, y: V(c[0] + r * np.cos(a), y, c[2] + r * np.sin(a))
ballA = lambda **k: Actor(**trio.ball(**k)); catA = lambda **k: Actor(**trio.cat(**k)); jelly = trio.jelly; REST = [r[1] for r in trio.REST]
_memo = {}
def memo(k, f):
    if k not in _memo: _memo[k] = f()
    return _memo[k]


# ---- moods -----------------------------------------------------------------------------------------------------------
def mood(s, name, k=1.):
    U, y, L = s.U, s.sky, s.look
    if name == 'cold':
        s.sun((.62, .50, -.55), (1.9, 2.1, 2.5), 1.9, .02); y.update(zenith=(.060, .165, .43), horizon=(.36, .55, .80), cloudLit=(.80, .92, 1.10), cloudDark=(.10, .15, .24), glow=(.06, .10, .16), sunCol=(1.1, 1.2, 1.3), cover=.56); U.update(fogA=(.0013, 34., 0., 1.), fogB=(.30, .45, .68, 0), cityLight=.28, pulse=(*U['pulse'][:3], .95)); L.update(exposure=1.28, contrast=.36, saturation=1.20, shadowTint=(.86, .97, 1.16), lightTint=(.98, 1., 1.03), vignette=.32)
    if name == 'violet':
        s.sun((-.50, .42, .62), (2.9, 1.9, 2.3), 1.7, .02); y.update(zenith=(.10, .085, .30), horizon=(.62, .42, .66), cloudLit=(1.35, .92, 1.12), cloudDark=(.24, .16, .36), glow=(.22, .10, .18), sunCol=(1.5, 1., 1.1), cover=.60); U.update(fogA=(.0011, 34., 0., 1.), fogB=(.48, .36, .60, 0), cityLight=.25, pulse=(*U['pulse'][:3], .85)); L.update(exposure=1.20, contrast=.30, saturation=1.17, shadowTint=(.97, .92, 1.13), lightTint=(1.03, .985, 1.01), vignette=.28)
    if name == 'amber':
        s.sun((-.70, .26, -.52), (3.7, 1.75, .85), 1.7, .02); y.update(zenith=(.10, .055, .09), horizon=(.66, .27, .13), cloudLit=(1.5, .70, .40), cloudDark=(.17, .075, .085), glow=(.35, .13, .05), sunCol=(2., 1., .5), cover=.66); U.update(fogA=(.0024, 40., 0., 1.), fogB=(.50, .25, .16, 0), cityLight=.45, pulse=(*U['pulse'][:3], .6)); L.update(exposure=1.05, contrast=.34, saturation=1.08, shadowTint=(1.05, .93, .95), lightTint=(1.05, 1., .93), vignette=.32)
    if name == 'holy':
        s.sun((-.30, .80, .42), (3.6, 2.9, 1.9), 2.0, .02); y.update(zenith=(.13, .33, .80), horizon=(.98, .84, .62), cloudLit=(2.0, 1.72, 1.3), cloudDark=(.62, .56, .60), glow=(.5, .36, .18), sunCol=(2.4, 1.9, 1.2), cover=.42); U.update(fogA=(.0007, 70., 0., 1.), fogB=(.74, .64, .50, 0), cityLight=.1, pulse=(*U['pulse'][:3], .6)); L.update(exposure=.94, contrast=.30, saturation=1.14, shadowTint=(1.0, .97, 1.02), lightTint=(1.03, 1.01, .95), vignette=.22)
    if name == 'warm':
        s.sun((-.72, .40, -.55), (4.4, 2.7, 1.75), 1.75, .02); y.update(zenith=(.17, .36, .84), horizon=(1.10, .78, .70), cloudLit=(1.75, 1.15, 1.02), cloudDark=(.55, .38, .48), glow=(.5, .25, .16), sunCol=(2.2, 1.4, 1.), cover=.42); U.update(fogA=(.0008, 40., 0., 1.), fogB=(.84, .62, .60, 0), cityLight=.12, pulse=(*U['pulse'][:3], .55)); L.update(exposure=1.42, contrast=.22, saturation=1.14, shadowTint=(1.02, .96, 1.03), lightTint=(1.04, 1.0, .96), vignette=.24)
    if name == 'clean':
        s.sun((-.45, .70, .60), (3.2, 2.9, 2.5), 1.5, .03); y.update(zenith=(.20, .38, .74), horizon=(.86, .82, .82), cloudLit=(1.6, 1.45, 1.35), cloudDark=(.6, .55, .62), glow=(.3, .2, .15), sunCol=(2., 1.7, 1.4), cover=.42); U.update(fogA=(.0009, 40., 0., 1.), fogB=(.72, .66, .68, 0), cityLight=.2, pulse=(*U['pulse'][:3], .4)); L.update(exposure=1.0, contrast=.18, saturation=1.10, vignette=.18)


def mix_mood(s, a, b, k):
    mood(s, a); A0 = (dict(s.U), dict(s.sky), dict(s.look)); mood(s, b); f = lambda x, y: tuple(np.array(x, 'f8') * (1 - k) + np.array(y, 'f8') * k) if np.ndim(x) else x * (1 - k) + y * k
    for d, o in zip((s.U, s.sky, s.look), A0):
        for n in ('sunC', 'fogA', 'fogB', 'pulse', 'cityLight', 'zenith', 'horizon', 'cloudLit', 'cloudDark', 'glow', 'sunCol', 'cover', 'exposure', 'contrast', 'saturation', 'shadowTint', 'lightTint', 'vignette'):
            if n in d and n in o: d[n] = f(o[n], d[n])
    q = np.array(f(A0[0]['sunD'], s.U['sunD'])); q[:3] /= np.linalg.norm(q[:3]); s.U['sunD'] = tuple(q); s.sky['sunD'] = tuple(np.round(q, 3))


# ---- what lies on the street ------------------------------------------------------------------------------------------
CR1 = [(0, 0, 3.4, .62, .42)]
def stage(s, name, craters=(), grooves=(), rub=(), focus=0., aggregate=None):
    """static geometry of the shot, cached by name"""
    def make():
        P = [street(craters, grooves, focus=focus)]
        for i, (n, c, r, a, b) in enumerate(rub): T, m, sd = A.rubble(n, c, r, a, b, 7 + i); P.append(solid(T, m, sd))
        if aggregate is not None: P.append(aggregate())
        import world; r = np.random.default_rng(3)
        for row in world.build()[3]:                                                 # shop signs
            q = row[:12].reshape(4, 3); u0, v0, u1, v1 = row[12:]; uv = V((u0, v1, 1), (u1, v1, 1), (u1, v0, 1), (u0, v0, 1)).reshape(4, 3); t = [0, 1, 2, 0, 2, 3]; n = np.cross(q[1] - q[0], q[2] - q[0]); n /= np.linalg.norm(n); P.append((np.concatenate([q[t], q[t], np.repeat(n[None], 6, 0), uv[t]], 1).astype('f4'), np.full(2, 8.)))
        return P
    s.stage = (name, make)


# ---- things that fly --------------------------------------------------------------------------------------------------
class Shards:
    """Ballistic pieces: drag, one landing, one hop, friction. Heavy pieces fall and stop, light ones hang and drift."""
    KIND = dict(wreck=(0, .30, .75, .15, .25, 5, .7, .8, 10.), lump=(0, .10, .30, .35, .30, 9, .7, .85, 10.), asphalt=(2, .03, .11, .6, .28, 14, .6, .8, 10.2), glass=(1, .05, .20, 1.3, .10, 16, 1, 1, 65.), crumb=(2, .012, .035, .9, .35, 22, .8, .9, 10.3), metal=(3, .10, .28, .8, .30, 18, 1, 1, 52.3), dust=(2, .004, .010, 3.5, .0, 9, 1, 1, 10.5), mote=(2, .003, .007, 5., .0, 5, 1, 1, 67.))
    def __init__(s, kind, n, p, v, t0, seed=0, spread=1., up=0.):
        r = np.random.default_rng(seed); s.shape, a, b, s.k, s.e, spin, s.fy, s.fz, s.mat = s.KIND[kind]; s.n = n; s.size = a * (b / a) ** (r.uniform(size=n) ** 1.8); s.p = np.broadcast_to(p, (n, 3)).astype('f8'); s.v = np.broadcast_to(v, (n, 3)) * r.uniform(.45, 1.15, (n, 1)) + r.normal(0, 1, (n, 3)) * spread + V(0, 1, 0) * up * r.uniform(.2, 1.2, (n, 1)); s.t0 = np.broadcast_to(t0, (n,)); s.ax = r.normal(size=(n, 3)); s.w = r.normal(0, spin, n); s.a0 = r.uniform(0, 6, n); s.seed = r.uniform(size=n); s.fl = s.size * .28
    def y(s, q): k = s.k; e = 1 - np.exp(-k * q); return s.p[:, 1] + s.v[:, 1] * e / k - 9.8 * (q / k - e / k ** 2)
    def __call__(s, t):
        q = np.maximum(t - s.t0, 0.); hi = np.full(s.n, 9.); lo = np.zeros(s.n)
        for _ in range(18): m = (lo + hi) / 2; u = s.y(m) > s.fl; lo, hi = np.where(u, m, lo), np.where(u, hi, m)
        a = np.minimum(q, lo); f = (1 - np.exp(-s.k * a)) / s.k; P = s.p + s.v * f[:, None]; P[:, 1] = s.y(a); z = q - a; ve = np.exp(-s.k * lo); vy = np.abs(s.v[:, 1] * ve - 9.8 * (1 - ve) / s.k) * s.e; h = np.maximum(vy * z - 4.9 * z * z, 0); P[:, 1] = np.where(q > lo, s.fl + h, P[:, 1]); P[:, [0, 2]] += (s.v[:, [0, 2]] * (ve * .35 * (1 - np.exp(-5 * z)) / 5)[:, None]); ang = s.a0 + s.w * (a + .4 * (1 - np.exp(-4 * z)) / 4); return P, qrot(s.ax, ang)
    def add(s, S, k=1.): S.chunks(s, s.shape, s.seed, s.fy, s.fz, s.mat, s.size * k * (S.t >= s.t0 - S.h)); return s


def blast(S, key, p, t0, power=1., mix=(('lump', 40), ('asphalt', 130), ('crumb', 240), ('dust', 200)), up=6., ring_=5., seed=0, v=(0, 0, 0), r0=1.):
    def make():
        out = []; r = np.random.default_rng(seed)
        for i, (k, n) in enumerate(mix): a = r.uniform(0, 2 * pi, n); q = r.uniform(.2, 1, n) * r0; d = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); out.append(Shards(k, n, V(*p) + d * q[:, None] + V(0, .12, 0), d * ring_ * power + V(*v), t0, seed * 10 + i, .9 * power, up * power))
        return out
    for x in memo(key, make): x.add(S)


def dust_ring(S, c, t0, r0, v, n=14, dens=1.2, h=1.1, life=1.6, seed=0, size=1.6):
    q = S.t - t0
    if q < 0 or q > life: return
    r = np.random.default_rng(seed); R = r0 + v * (1 - np.exp(-2.6 * q)) / 2.6
    for i in range(n): a = 2 * pi * (i + r.uniform(-.3, .3)) / n; S.puff(V(c[0] + R * np.cos(a), .35 + h * (.3 + q * .7) * r.uniform(.6, 1.2), c[2] + R * np.sin(a)), size * (.55 + 1.3 * q ** .6) * r.uniform(.8, 1.2), dens * np.exp(-2.2 * q) * (1 - q / life), r.uniform())


def bolts(S, a, b, n, seed, r=.012, amp=.25, col=VIO, k=14., rate=24, m=19):
    """branching lightning between moving points; the path jumps `rate` times a second"""
    if n < 1: return
    st = int(S.t * rate); g = np.random.default_rng(seed * 1000 + st); P = []; W = []
    for i in range(n):
        p, q = [np.asarray(x(g) if callable(x) else x, 'f8') for x in (a, b)]; L = np.linalg.norm(q - p); w = np.zeros((m, 3))
        for o in (1, 2, 4, 8): kk = np.concatenate([[np.zeros(3)], g.normal(size=(o * 2 - 1, 3)), [np.zeros(3)]]); w += np.stack([np.interp(np.linspace(0, 1, m), np.linspace(0, 1, o * 2 + 1), kk[:, c]) for c in range(3)], 1) / o
        P.append(p + (q - p) * np.linspace(0, 1, m)[:, None] + w * amp * L * .5); W.append(.5 * r * (1 - .7 * np.linspace(0, 1, m)) * g.uniform(.4, 1.2))
    S.lines(P, P, np.array(W), np.array(col) * k)


def floating(S, key, c, n, rad, t0, t1=None, seed=0, sizes=(.03, .16), rise=1.4):
    """stones lifted by a field: slow turning, each at its own height"""
    def make(): r = np.random.default_rng(seed); a = r.uniform(0, 6.283, n); q = rad * np.sqrt(r.uniform(.06, 1, n)); return np.stack([np.cos(a) * q, r.uniform(.15, 1, n), np.sin(a) * q], 1), r.normal(size=(n, 3)), r.normal(0, .8, n), sizes[0] * (sizes[1] / sizes[0]) ** r.uniform(size=n) ** 2, r.uniform(size=n)
    p, ax, w, z, sd = memo(key, make)
    def f(t): u = ease(t, t0, t0 + 1.1); P = V(*c) + p * V(1, 0, 1); P[:, 1] = .03 + p[:, 1] * rise * u + .05 * np.sin(t * 2 + sd * 6) * u; return P, qrot(ax, w * (t - t0) + sd * 6)
    S.chunks(f, 0, sd, .7, .8, 10., z)


def petals(S, key, c, box, n, seed=0, size=(.02, .045), wind=(.35, -.35, .10), kind=1, mat=62.):
    def make(): r = np.random.default_rng(seed); return r.uniform(-1, 1, (n, 3)), r.normal(size=(n, 3)), r.uniform(1, 3, n), r.uniform(*size, n), r.uniform(size=n)
    p, ax, w, z, sd = memo(key, make); b = V(*box)
    def f(t): q = p + V(*wind) * t / b + .12 * np.stack([np.sin(t * 1.3 + sd * 9), 0 * sd, np.cos(t * 1.1 + sd * 7)], 1); q = (q + 1) % 2 - 1; return V(*c) + q * b, qrot(ax, w * t + sd * 6)
    S.hearts(f, kind, sd, mat, z)


def sparks(S, key, p0, p1, t0, t1, seed=0, size=.02, col=67., drift=(0, 1.2, 0), spread=.6, curl=.5):
    """gold dust: leaves p0 between t0 and t1, swirls, fades"""
    def make(): r = np.random.default_rng(seed); n = len(p0); return r.uniform(t0, t1, n), r.normal(0, spread, (n, 3)) + V(*drift), r.uniform(.5, 1.3, n), r.uniform(0, 6.3, n), r.normal(size=(n, 3)), r.uniform(size=n)
    b, v, life, ph, ax, sd = memo(key, make)
    def f(t): q = np.maximum(t - b, 0)[:, None]; return p0 + v * q * .8 + curl * q * np.stack([np.sin(q[:, 0] * 5 + ph), .3 * np.cos(q[:, 0] * 4 + ph), np.cos(q[:, 0] * 5 + ph)], 1) * .5, qrot(ax, ph + q[:, 0] * 6)
    u = (S.t - b) / life; k = np.where((u > 0) & (u < 1), np.sin(pi * np.clip(u, 0, 1)) ** .6, 0) * size * (.4 + sd); S.chunks(f, 2, sd, .8, .9, col, k)


# ---- the ball --------------------------------------------------------------------------------------------------------
def ball(S, p, r, power, spin, tail=0., d=(1, 0, 0), lamp=1., bend=.30):
    S.orb(p, r, 3, power, spin, tail, d); f = 1 + .18 * np.sin(S.t * 47) * np.sin(S.t * 31 + 1); S.light(p, r * .95, (.52, .20, 1.), 26 * r * r * lamp * f * power); S.lens(p, r * 2.3, 0, bend * min(power, 1))


# ======================================================================================================================
def wind_hair(t, k=1.): return V(-.10 + .05 * np.sin(t * 7.3), .02 * np.sin(t * 9), .05 * np.sin(t * 5.1)) * k


def shot01(S):
    t = S.t; mood(S, 'cold'); stage(S, 's01', [(-11, 1.5, 1.5, .2, .15), (13, -2, 1.8, .25, .2)], [], [(70, (-17, 0, 6), 1.6, .05, .5), (70, (20, 0, -6), 1.6, .05, .5)])
    pos = lambda t: key(t, (-.2, 13, 196, 214), (.45, 9, 160, 168), (.95, 5, 96, 112), (1.40, 2.5, 34, 64), (1.75, .9, 7.5, 33), (2.02, .3, .75, 17), (2.42, .0, .26, 9.2))
    at = lambda t: key(t, (-.2, 2, 60, 20), (.5, 2, 20, 0), (1.1, 0, 4, 0), (1.8, 0, 1.4, 0), (2.42, 0, 1.15, 0))
    S.cam(lambda t: (pos(t), at(t), key(t, (0, 67), (1.4, 74), (2.4, 58)), .0, None, .16 * np.sin(np.clip((t - .3) / 1.7, 0, 1) * 2 * pi)))
    x = lambda t: key(t, (0, 70), (1., 44), (1.9, 14), (2.4, 3.1))
    for sg, col, sd in ((-1, BLUE, 3), (1, PINK, 8)):
        c = CYAN if sg < 0 else (1., .22, .34); hop = lambda t: abs(np.sin(t * 9 + sd)); f = lambda t: Actor(jelly(t, .3, .9, 1.5, amp=.05), T=(sg * x(t), .05 + .28 * hop(t), 0), yaw=-sg * 1.15, col=col, squash=1 - .16 * (1 - hop(t)) + .10 * hop(t), lean=(-.0, .30), wob=(0, .05, t * 20))
        S.actor(f, .018); X = sg * x(t); S.light((X, 1.1, 0), .55, c, 60)
        def trail(t, sg=sg, sd=sd): r = np.random.default_rng(sd); u = np.linspace(0, 1, 26); return np.array([np.stack([sg * (x(t) + .7 + u * L), .5 + a + .22 * np.sin(u * 9 + a * 7 + t * 5) * u, b + .3 * np.sin(u * 7 + b * 9 - t * 6) * u], 1) for L, a, b in zip(r.uniform(6, 22, 16), r.uniform(-.3, .9, 16), r.uniform(-.55, .55, 16))])
        r = np.random.default_rng(sd); S.lines(trail(t), trail(t + S.h), (r.uniform(.010, .034, 16)[:, None] * (1 - np.linspace(0, 1, 26)) ** .7), np.array(c) * 9)
        for i in range(5): q = i * .16 + (t * 6 % 1) * .16; S.puff((X + sg * (1.5 + q * 13), .5 + q, .4 * np.sin(i * 2.3)), .8 + q * 2.2, .85 * (1 - q / .9), i * .13)
        mk = lambda sg=sg, sd=sd: (lambda n, r: [Shards(kk, n, np.stack([sg * r.uniform(4, 62, n), 0 * r.uniform(size=n) + .1, r.uniform(-1, 1, n)], 1), (0, 0, 0), 0., sd + i, 1.6, 5) for i, kk in enumerate(('lump', 'asphalt', 'crumb'))])(260, np.random.default_rng(sd))
        for z in memo(('s1', sg), mk): z.t0 = np.interp(np.abs(z.p[:, 0]), [3.1, 14, 44, 70], [2.4, 1.9, 1., 0]); z.v[:, 0] = np.abs(z.v[:, 0]) * sg + sg * 3; z.add(S)
    # glass and splinters in the air of the street canyon, passed at speed
    r = np.random.default_rng(1); mk = lambda: (r.uniform(0, 1, (520, 3)), r.normal(size=(520, 3)), r.normal(0, 4, 520), r.uniform(size=520)); u, ax, w, sd = memo('s1g', mk); P = np.stack([-13 + 28 * u[:, 0], 4 + 95 * u[:, 1] ** 1.3, 12 + 92 * u[:, 2]], 1)
    for m, sh, mt, zz in ((0, 1, 65., .30), (1, 3, 52.3, .32), (2, 0, 10., .26)): i = slice(m, None, 3); S.chunks(lambda t: (P[i] + V(0, -3.2, 0) * t + V(1, 0, 0) * np.sin(t + sd[i] * 9)[:, None] * .5, qrot(ax[i], w[i] * t)), sh, sd[i], .7, .8, mt, zz * (.3 + sd[i]))
    if t < 1.0:
        for i in range(11): r = np.random.default_rng(50 + i); S.puff((9 + r.normal(0, 17), 172 - i * 3.5 + r.normal(0, 5), 182 - i * 7 + r.normal(0, 6)), r.uniform(12, 24), .055, r.uniform(), .75)
    for i, (a, b, c) in enumerate(((-47, 6, -16), (24, 4, -17), (-36, 8, 17))): S.puff((a + t, b + 4, c), 6.5, .16, i * .3, .7, True)


def sphere_part(mat, n=4): b = memo(('ico', n), lambda: ico(n).reshape(-1, 3)); return Part(b, b, b, mat)


def swirl(S, c, R, H, u, col, n=9, seed=0, k=6., r=.013):
    """ribbons of light that wind up round a body while it changes; u(t) runs 0..1"""
    if not .01 < u(S.t) < .99: return
    g = np.random.default_rng(seed); ph, sp, q, sg = g.uniform(0, 2 * pi, n), g.uniform(1.5, 2.6, n), g.uniform(-.22, .22, n), g.uniform(.86, 1.22, n); s = np.linspace(0, 1, 30)
    def P(t):
        c_ = np.asarray(c(t) if callable(c) else c, 'f8'); w = u(t); out = []
        for i in range(n): h = np.clip(w * 1.5 + q[i] - .42 * s, 0, 1.12); a = ph[i] + sp[i] * 2 * pi * h; rr = R * sg[i] * (1.12 - .30 * h); out.append(np.stack([c_[0] + rr * np.cos(a), c_[1] + H * h, c_[2] + rr * np.sin(a)], 1))
        return np.array(out)
    S.lines(P(S.t), P(S.t + S.h), g.uniform(.5, 1, n)[:, None] * r * (np.sin(pi * np.clip(s * .94 + .06, 0, 1)) ** .6) * np.sin(pi * u(S.t)) ** .5, np.array(col) * k)


def shot02(S):
    """both change into their fighting forms in the middle of the charge (plays from 2.4 to 3.2)"""
    t = S.t; mood(S, 'cold'); S.look.update(exposure=1.45); stage(S, 's01', [(-11, 1.5, 1.5, .2, .15), (13, -2, 1.8, .25, .2)], [], [(70, (-17, 0, 6), 1.6, .05, .5), (70, (20, 0, -6), 1.6, .05, .5)])
    gb, gp = (lambda t: smooth(t, 2.46, 3.02)), (lambda t: smooth(t, 2.52, 3.08)); dx = lambda t: key(t, (2.3, 2.15), (2.4, 1.98), (2.9, 1.66), (3.2, 1.46)); y = lambda t: .10 + .16 * np.sin(pi * smooth(t, 2.38, 3.2)); sq = lambda t, a: 1 - .13 * np.sin(pi * smooth(t, a, a + .16)) + .15 * np.sin(pi * smooth(t, a + .14, a + .50))
    S.actor(lambda t: Actor(blend('slime', 'azure', gb(t)), T=(-dx(t), y(t), 0), yaw=.52 + .25 * smooth(t, 2.9, 3.2), col=BLUE, lean=(0, .16), squash=sq(t, 2.42), wear=[('azure', lambda p, i: ease(gb(t), .30, 1.))] if gb(t) > .25 else [], energy=1.4 * gb(t), glow=V(.01, .06, .14) * (gb(t) + .9 * np.sin(pi * gb(t))), eye=(.747 - .177 * gb(t), 0.), arms=(arm((-.36, .42, .1), (-.66, .40, .42), amount=ease(gb(t), .45, 1.)), arm((.36, .42, .1), (.55, .60, .46), amount=ease(gb(t), .45, 1.))), sway=wind_hair(t, 1.3)), .0125)
    S.actor(lambda t: Actor(blend('slime', 'tyrant', gp(t)), T=(dx(t), y(t), 0), yaw=-.52 - .25 * smooth(t, 2.9, 3.2), col=PINK, lean=(0, .16), fid=1, totem=ease(gp(t), .35, 1.), squash=sq(t, 2.48), wear=[('tyrant', lambda p, i: ease(gp(t), .28 + .03 * (i % 6), .85 + .025 * (i % 6)))] if gp(t) > .25 else [], glow=V(.16, .02, .03) * (.3 * gp(t) + .9 * np.sin(pi * gp(t))), eye=(.747 - .167 * gp(t), 0.), arms=(arm((-.40, .42, .1), (-.55, .60, .46), amount=ease(gp(t), .45, 1.)), arm((.40, .42, .1), (.68, .40, .42), amount=ease(gp(t), .45, 1.)))), .0125)
    for sg, g, c, sd in ((-1, gb, CYAN, 3), (1, gp, (1., .10, .10), 8)):
        k = np.sin(pi * g(t)); at = lambda t, sg=sg: V(sg * dx(t), 0, 0); swirl(S, at, .98, 1.75, lambda t, sg=sg: smooth(t, 2.42 + .03 * (sg > 0), 3.16), c, 6, sd, 2.6, .010); X = at(t)
        S.light(X + V(0, 2.1, 1.3), .4, c, 8 + 13 * k); S.light(X + V(-sg * .2, .35, -1.0), .3, c, 26 * k); S.lens(X + V(0, .7, 0), .5 + 5. * max(t - 2.70, 0), 1, .28 * np.exp(-6 * max(t - 2.70, 0)) * (t > 2.70)); S.cracks.append(V(X[0], 0, 1.8 + 2.4 * g(t), .9 * g(t)))
        for i in range(4): q = i * .2 + (t * 3 % 1) * .2; S.puff((X[0] + sg * (1.1 + q * 4), .35 + .5 * q, .3 * np.sin(i * 2.3 + sd)), .5 + q, .55 * (1 - q), i * .13)
    floating(S, 'f2', (0, 0, 0), 190, 2.40, 3.5, seed=6, sizes=(.02, .09), rise=2.6); S.light((0, 3.4, 4.6), .8, (.85, .92, 1.), 34)
    S.cam(lambda t: (key(t, (2.3, .25, .62, 6.5), (2.4, .2, .60, 6.1), (3.2, -.12, .52, 4.9)), key(t, (2.4, 0, .84, 0), (3.2, 0, .86, 0)), key(t, (2.4, 35), (2.85, 36.5), (3.2, 41)), .014, None, D(key(t, (2.4, -3), (3.2, 2))))); S.look['chroma'] = .02


HIT = 4.283
def shot03(S):
    t = S.t; mood(S, 'cold'); hit = t >= HIT - 1e-6; q = t - HIT; stage(S, 's03b' if hit else 's03a', CR1 if hit else [], [], [(130, (0, 0, 0), 4.2, .04, .42), (60, (1.5, 0, -5), 2.5, .04, .5)] if hit else [])
    bx = lambda t: -1.0 - .5 * max(HIT - t, 0) / .083 if t < HIT else -key(t, (HIT, 1.0), (HIT + .10, 1.3), (5.02, 7.0), (5.45, 8.2), (5.8, 8.5)); by = lambda t: .35 if t < HIT else max(0., .35 + 5.6 * (t - HIT) - 7.55 * (t - HIT) ** 2); fl = lambda t: -2 * pi * ease(t, HIT + .05, 4.98); land = 5.03
    S.actor(lambda t: Actor('azure', T=(bx(t), by(t), 0), yaw=1.15, pitch=fl(t), col=BLUE, squash=1 - .33 * np.exp(-9 * abs(t - land)) + .10 * ring(t, land + .08) - .28 * np.exp(-40 * abs(t - HIT)), wob=(0, .10 * ring(t, land, 2.6, 3.5), t * 9), wear=[('azure', 1)], energy=1., arms=(arm((-.36, .42, .1), (-.72, .34, .26)), arm((.36, .42, .1), key(t, (4.2, .28, .52, .62), (4.6, .66, .60, .10), (5.5, .52, .30, .44)))), sway=V(-.16 * smooth(t, HIT, HIT + .1) * (1 - smooth(t, 5., 5.3)) + .05 * np.sin(t * 9), .1 * ring(t, land), 0)))
    S.actor(lambda t: Actor('tyrant', T=(1.0 + .5 * max(HIT - t, 0) / .083 if t < HIT else key(t, (HIT, 1.), (4.7, 3.4), (5.8, 3.9)), .25 * (1 - smooth(t, HIT, 4.6)), 0), yaw=-1.05, col=PINK, totem=1., squash=1 - .24 * np.exp(-30 * abs(t - HIT)) + .08 * ring(t, HIT + .1), wear=[('tyrant', 1)], arms=(arm((-.40, .42, .1), key(t, (4.2, -.25, .54, .66), (4.7, -.76, .50, .22))), arm((.40, .42, .1), (.76, .34, .26)))))
    ang = lambda t: D(key(t, (4.2, 104), (HIT + .035, 101), (5.8, 30))); rad = lambda t: key(t, (4.2, 5.6), (HIT, 5.5), (HIT + .16, 6.4), (5.0, 6.0), (5.8, 5.0)); c = lambda t: key(t, (4.2, 0, 1.1, 0), (4.6, -.8, 1.3, 0), (5.1, -3.2, 1.0, 0), (5.8, -4.6, 1.0, 0))
    sh = lambda t: np.exp(-7 * max(t - HIT, 0)) * (t > HIT) * V(np.sin(t * 91), np.sin(t * 113 + 1), np.sin(t * 77 + 2)) * .16
    S.cam(lambda t: (polar(c(t), rad(t), ang(t), key(t, (4.2, .55), (HIT + .12, .95), (5.0, 1.05), (5.8, 1.0))) + sh(t), c(t) + sh(t) * .4, key(t, (4.2, 40), (4.5, 50), (5.8, 36)), .01, None, .10 * np.exp(-3 * max(t - HIT, 0)) * (t > HIT)))
    if hit:
        blast(S, 'b3', (0, .1, 0), HIT, 1.25, (('wreck', 16), ('lump', 90), ('asphalt', 300), ('crumb', 520), ('dust', 300)), 7.5, 8., 3, r0=2.4); dust_ring(S, (0, 0, 0), HIT, 1.2, 17, 18, 1.0, 1.3, 1.7, 2, 1.7); S.lens((0, .8, 0), 1. + 30 * q, 1, .55 * np.exp(-3.2 * q)); f = np.exp(-9 * q) * (S.frame > 258); S.light((0, 1.2, 0), .8, (.72, .74, 1.), 420 * f); S.light((-.6, 1.3, 1.2), .5, CYAN, 90 * np.exp(-5 * q) * (S.frame > 258)); S.light((.6, 1.3, 1.2), .5, RED, 90 * np.exp(-5 * q) * (S.frame > 258)); S.light((-4, 4, 5), .3, (1, 1, 1), 200 * (S.frame < 259)); S.cracks.append(V(0, 0, 9 * ease(q, 0, .25), .9 * np.exp(-1.7 * q)))
        for i in range(5): S.puff((4.4 + .5 * i * np.cos(i * 2.), .7 + .25 * i, -1.2 + .9 * np.sin(i * 1.9)), 1.5 + q * .5, .75 * smooth(q, .1, .5), i * .21, 1., i % 2 == 0)
        fr = S.frame - 257
        if 0 <= fr < 2: S.look.update(impact=1. if fr == 0 else 2., exposure=1.)
        S.look['radial'] = .5 * np.exp(-10 * q); S.look['chroma'] = .8 * np.exp(-8 * q)
        if q > .55: blast(S, 'b3l', (-6.8, .05, 0), land, .5, (('asphalt', 40), ('crumb', 120)), 4, 3., 6, (-2, 0, 0), .5); dust_ring(S, (-7.2, 0, 0), land, .4, 5, 7, .7, .5, .8, 4, .7)
    S.light((-3, 5, 7), .8, (.75, .85, 1.), 60); S.light((-8.5, 3, 4), .6, (.85, .92, 1.), 26 * smooth(t, 4.9, 5.3))


BX = -8.5
def shot04(S):
    t = S.t; mood(S, 'cold'); S.look['exposure'] = 1.28 - .30 * smooth(t, 7.3, 7.7); stage(S, 's03b', CR1, [], [(130, (0, 0, 0), 4.2, .04, .42), (60, (1.5, 0, -5), 2.5, .04, .5)]); th = lambda t: D(key(t, (5.8, 14), (6.2, 22), (8.2, 172))); yaw = lambda t: (pi / 2 - th(t)) * .80 + .10
    fz = lambda t: ease(t, 7.12, 7.78); arrive = lambda t: smooth(t, 5.95, 6.45)
    hL = lambda t: lerp((-.92, .62, .30), (-.30, 1.02, .58), fz(t)); hR = lambda t: lerp((.92, .62, .30), (.30, 1.02, .58), fz(t))
    ac = lambda t: Actor('azure', T=(BX, .03 * np.sin(t * 3), 0), yaw=yaw(t), col=BLUE, squash=1 + .05 * fz(t), wear=[('azure', 1)], energy=1 + 1.5 * fz(t), glow=V(.02, .05, .12) * (1 + fz(t)), arms=(arm((-.34, .46, .08), hL(t), .10, .052, .088, .9, arrive(t)), arm((.34, .46, .08), hR(t), .10, .052, .088, .9, arrive(t))), sway=V(.06 * np.sin(t * 6), .10 + .06 * np.sin(t * 8), .05 * np.cos(t * 5)))
    a = S.actor(ac); W = a.world; pL, pR = W(hL(t) + V(-.24, .14, .16) * (1 - fz(t))), W(hR(t) + V(.24, .14, .16) * (1 - fz(t))); mid = W((0, 1.32, .72)); k1, k2 = ease(t, 6.05, 6.5), ease(t, 6.45, 6.95); m = ease(t, 7.2, 7.72)
    if m < .98:
        w = 1 - ease(m, .5, 1.); s1, s2 = lerp(pL, mid, m), lerp(pR, mid, m); sw = m * (1 - m) * 1.3; s1 = s1 + V(0, np.sin(t * 16), np.cos(t * 16)) * sw; s2 = s2 - V(0, np.sin(t * 16), np.cos(t * 16)) * sw
        S.orb(s1, .40 * k1 + .001, 1, k1 * w, t * 2.2); S.orb(s2, .40 * k2 + .001, 2, k2 * w, t * 2.2); S.light(s1, .28, CYAN, 26 * k1 * w); S.light(s2, .28, RED, 24 * k2 * w); S.lens(s1, 1.1, 0, .45 * k1 * w)
        if m > .02: bolts(S, lambda g: s1 + g.normal(0, .06, 3), lambda g: s2 + g.normal(0, .06, 3), 7, 5, .011, .5, VIO, 26)
        else: bolts(S, lambda g: s2, lambda g: s2 + (lambda d: d / np.linalg.norm(d) * .75)(g.normal(size=3)), int(4 * k2), 6, .007, .5, (1., .2, .1), 20)
    if m > .3:
        k = pop(t, 7.42, 8.0); r = .62 * k; ball(S, mid, max(r, .02), ease(m, .3, .9), t * 2.6, lamp=1.35); bolts(S, lambda g: mid + (lambda d: d / np.linalg.norm(d) * r * .9)(g.normal(size=3)), lambda g: mid + (lambda d: d / np.linalg.norm(d) * r * 1.9)(g.normal(size=3) * V(1, .5, 1) + V(0, .5, 0)), 7, 9, .010, .55, VIO, 30); S.lens(mid, .6 + 9 * max(t - 7.70, 0), 1, .5 * np.exp(-5 * max(t - 7.70, 0)) * (t > 7.70))
    floating(S, 'f4', (BX, 0, 0), 260, 4.6, 5.9, seed=5, sizes=(.02, .11), rise=2.3); S.cracks.append(V(BX, 0, 5.5, .15 + 1.1 * m)); S.cracks.append(V(0, 0, 7, .5 * (1 - smooth(t, 5.8, 6.6))))
    R_ = lambda t: key(t, (5.8, 4.5), (6.35, 3.7), (7.2, 3.9), (7.8, 4.9), (8.2, 5.1)); y = lambda t: key(t, (5.8, .95), (6.1, .55), (6.5, .42), (8.2, .62)); at = lambda t: V(BX, 0, 0) + V(0, key(t, (5.8, .45), (6.3, 1.0), (7.3, 1.18), (7.8, 1.52), (8.2, 1.58)), 0)
    pan = lambda t: V(np.sin(th(t)), 0, -np.cos(th(t))) * .55 * smooth(t, 7.0, 7.4)                                  # leaves room for the calligraphy
    S.cam(lambda t: (polar((BX, 0, 0), R_(t), th(t), y(t)) + pan(t) * .6, at(t) + pan(t), key(t, (5.8, 50), (6.4, 44), (8.2, 46)), .016, None, D(-3)))
    S.light(polar((BX, 0, 0), 4, th(t) + 2.3, 3.6), .6, (.70, .82, 1.), 30); S.light(polar((BX, 0, 0), 4.2, th(t) - .7, 2.4), .7, (.75, .85, 1.), 11)


B0, P0 = -36., 30.
def ballx(t): return float(np.interp(t, [8.2, 8.40, 8.55, 8.8, 9.6, 10.15, 10.8], [-33.6, -33.5, -32.0, -26., -1.0, 14.6, 25.9]))
def ballx_s(t): return np.mean([ballx(t + d) for d in np.linspace(-.07, .07, 9)])
def bally(t): return key(t, (8.2, 1.95), (9.4, 1.75), (9.85, 2.9), (10.25, 2.9), (10.8, 1.55))


def houses_burst(S, x, t):
    """windows go one after another as the pressure front passes them"""
    def make():
        out = []; r = np.random.default_rng(11); ts = np.linspace(8.4, 10.8, 400); xs = np.array([ballx_s(q) for q in ts])
        for sg in (-1, 1):
            for x0 in np.arange(-31, 30, 3.1):
                if abs(x0) < 14: continue
                t0 = np.interp(x0, xs, ts) + r.uniform(0, .05); n = 26; p = np.stack([x0 + r.uniform(-1.3, 1.3, n), r.choice([1.8, 4.9], n) + r.uniform(-.7, .7, n), np.full(n, sg * 15.0)], 1); out.append(Shards('glass', n, p, (2.5, 0, -sg * 6.5), t0, int(x0 * 10) % 997 + (sg > 0) * 1000, 1.7, 2.))
        for i, x0 in enumerate(np.arange(-30, 28, 1.5)):
            t0 = np.interp(x0, xs, ts)
            for k, n in (('lump', 6), ('asphalt', 22), ('crumb', 40)): a = r.uniform(-1, 1, n); out.append(Shards(k, n, np.stack([x0 + r.uniform(-.7, .7, n), 0 * a + .1, a * .9], 1), np.stack([0 * a + 3, 0 * a, np.sign(a) * 4.5], 1), t0, i * 3 + n, 1.2, 5.))
        return out
    for z in memo('burst5', make):
        if -.05 < t - z.t0.min() < 1.7: z.add(S)


def shot05(S):
    t = S.t; mood(S, 'cold'); bx, by = ballx_s(t), bally(t); flying = t > 8.42; xb = min(bx - 1.0, 26.); S.sky['cover'] = .74
    # the trench follows the ball, so the street is rebuilt while it flies
    gx = np.round(xb * 2) / 2; stage(S, f's05{gx}' if flying else 's05', CR1, [(-32.5, gx, 0., 1.15, .34)] if flying else [], [(130, (0, 0, 0), 4.2, .04, .42)], focus=float(np.clip(np.round(bx / 8) * 8, -28, 28)))
    push = lambda t: ease(t, 8.26, 8.42); S.actor(lambda t: Actor('azure', T=(B0 - .35 * ease(t, 8.42, 8.7), 0, 0), yaw=pi / 2, col=BLUE, squash=1 - .10 * np.sin(pi * smooth(t, 8.2, 8.42)) + .05 * ring(t, 8.42), lean=(0, .22 * push(t) - .08), wear=[('azure', 1)], energy=2., arms=(arm((-.32, .46, .1), lerp((-.30, .95, .35), (-.22, .72, .86), push(t)), open_=.9), arm((.32, .46, .1), lerp((.30, .95, .35), (.22, .72, .86), push(t)), open_=.9)), sway=V(.0, .06, -.30 * push(t)) + wind_hair(t, .5))) if t < 9.0 else None
    pk = lambda t: Actor('tyrant', T=(P0, 0, 0), yaw=-pi / 2 + .12, col=PINK, totem=1., squash=1 + .02 * np.sin(t * 9), lean=(0, -.05 * smooth(t, 10.4, 10.8)), wear=[('tyrant', 1)], arms=(arm((-.42, .42, .05), (-.74, .30, .18), open_=.4), arm((.42, .42, .05), (.74, .30, .18), open_=.4)))
    if t > 9.0: S.actor(pk)
    p = V(bx, by, 0); r = .95 + .10 * ease(t, 8.4, 9.); r *= .66 + .34 * ease(t, 8.3, 8.6); ball(S, p, r, 1., t * 3.1, .72 * ease(t, 8.42, 8.75), (1, 0, 0), 1.7, .34)
    st = lambda g: p + (lambda d: d / np.linalg.norm(d) * r * .92)(g.normal(size=3))
    if flying: bolts(S, st, lambda g: V(bx + g.normal(-1., 1.6), .02, g.choice([-1, 1]) * g.uniform(1.2, 5.)), 5, 4, .010, .35, VIO, 34); bolts(S, st, lambda g: p + g.normal(0, 1.1, 3) * r * 1.6, 4, 5, .006, .6, (.72, .5, 1.), 30); S.cracks.append(V(bx - 2.5, 0, 6.5, 1.5)); S.lens(p + V(.5, 0, 0), 2.0 + 3.0 * ((t * 3.3) % 1), 1, .22 * (1 - (t * 3.3) % 1))
    houses_burst(S, bx, t)
    for i in range(7):                                                                                                # dust lifted from the trench, left behind
        q = i * .13 + (t % .13); xx = ballx_s(t - q)
        if xx > -32 and t - q > 8.45: S.puff((xx - .6, .55 + 1.1 * q, .9 * np.sin(i * 2.4 + int(t / .13) * 1.7)), .8 + 2.0 * q, .75 * (1 - q), (int(t / .13) - i) * .137 % 1, 1.)
    # camera: behind blue -> alongside -> ahead, flying backwards -> under it -> whip -> behind pink
    ph = lambda t: D(key(t, (8.2, 207), (8.5, 216), (8.85, 246), (9.25, 312), (9.6, 372), (9.85, 390))); rr = lambda t: key(t, (8.2, 5.2), (8.5, 5.0), (8.9, 6.0), (9.3, 6.0), (9.7, 6.0), (9.85, 6.6)); hy = lambda t: key(t, (8.2, 1.75), (8.5, 1.6), (9.0, 1.9), (9.4, 1.0), (9.75, .34), (10.2, .30))
    base = lambda t: V(ballx_s(t) if t > 8.5 else lerp(-33.9, ballx_s(8.5), smooth(t, 8.2, 8.5)), 0, 0); wh = 10.27
    def cam(t):
        if t < wh:
            tt = min(t, 9.80); e = base(tt) + V(rr(tt) * np.cos(ph(tt)), hy(t), rr(tt) * np.sin(ph(tt)))
            if t > 9.80: v = (base(9.80) - base(9.78))[0] / .02 * .85; q = t - 9.80; e = e + V(v * (1 - np.exp(-5 * q)) / 5, 0, 0)
            g = V(ballx_s(t), bally(t), 0); at = g + V(.5, -.15, 0) * (1 - smooth(t, 9.2, 9.6)); d = at - e; w = ease(t, 10.13, wh) * 1.6; d = V(d[0] * np.cos(w) - d[2] * np.sin(w), d[1], d[0] * np.sin(w) + d[2] * np.cos(w)); return e, e + d, key(t, (8.2, 38), (8.5, 42), (9.2, 50), (9.9, 60), (10.2, 60)), .0, np.linalg.norm(g - e), .10 * np.sin(smooth(t, 8.5, 9.6) * 2 * pi)
        e = V(P0 + 3.9, 1.55, 1.15); d = V(-1, -.03, -.17); w = -(1 - ease(t, wh, 10.44)) * 1.5; d = V(d[0] * np.cos(w) - d[2] * np.sin(w), d[1], d[0] * np.sin(w) + d[2] * np.cos(w)); return e + V(-.45, 0, 0) * smooth(t, 10.4, 10.8), e + d * 4, 40, .012, 4.2
    if (S.t < wh) != (S.t + S.h < wh): S.h = 0.
    S.cam(cam); S.light((B0 - 1, 3.6, -2.6), .6, (.7, .85, 1.), 20 if t < 9 else 0); S.look['radial'] = .35 * ease(t, 8.5, 9.) * (1 - ease(t, 9.7, 9.9)); S.look['bloomK'] = .13; S.look['exposure'] = .98


PM = 30.                    # where pink swallows the ball
def shot06(S):
    t = S.t; mix_mood(S, 'cold', 'violet', smooth(t, 11.9, 12.4)); stage(S, 's06', [], [(-32.5, 22, 0., 1.15, .34)], [(90, (24, 0, 2), 3, .04, .3)], focus=26.)
    if t < 11.05:                                                                                                    # over the shoulder: purple everywhere
        slow = 10.8 + (t - 10.8) * .55; bx = 25.9 + (slow - 10.8) * 7; p = V(bx, 1.55, 0); ball(S, p, 1.10, 1., t * 2.4, .8, (1, 0, 0), 1.5, .3); S.actor(lambda t: Actor('tyrant', T=(PM, 0, 0), yaw=-pi / 2 + .12, col=PINK, totem=1., wear=[('tyrant', 1)], arms=(arm((-.42, .42, .05), (-.74, .30, .18), open_=.4), arm((.42, .42, .05), (.74, .30, .18), open_=.4)))); bolts(S, lambda g: p, lambda g: p + g.normal(0, 1.7, 3), 9, 3, .012, .5, VIO, 26)
        S.cam(lambda t: (V(PM + 3.45 - .5 * (t - 10.8), 1.5, 1.15), V(PM - 1, 1.45, .3), 40, .012, 3.6)); S.look['exposure'] = .95; return
    if t < 11.34:                                                                                                    # one tiny eye, the whole ball in it
        a = S.actor(lambda t: Actor('tyrant', T=(PM, 0, 0), yaw=-pi / 2, col=PINK, totem=1., eyes=1 - .93 * np.exp(-((t - 11.17) / .034) ** 2), wear=[('tyrant', 1)]), .0085); e, _ = A.on_skin(FORMS['tyrant'], np.arctan2(.18, .42), .24); e = a.world(V(.122, .58, 0) + V(0, 0, 1) * (A.cast(FORMS['tyrant'], V(.122, .58, 0), V([0, 0, 1.]))[0])); S.U['eyeWet'] = 1.; p = V(PM - 3.6 + 1.0 * (t - 11.05), 1.25, .35); S.orb(p, 1.05, 3, 1., t * 2.4); S.light(p, .95, (.52, .20, 1.), 34); S.light(e + V(-.9, .7, 1.), .25, (.9, .85, 1.), 1.6)
        q = smooth(t, 11.05, 11.48); S.cam(lambda t: (e + V(-.52 + .10 * q, .035, .20), e + V(0, -.004, .005), 7.6, .0030, None)); S.look.update(exposure=1.12); return
    # from the side: he turns round, opens, and it goes in
    g = lambda t: float(np.clip((t - 11.345) / .272, 0, 1)); op = lambda t: ease(t, 11.60, 11.76) * (1 - ease(t, 11.93, 12.0)); suck = lambda t: ease(t, 11.66, 11.95); sw = lambda t: 1 + .45 * pop(t, 11.98, 12.22) * (1 - ease(t, 12.24, 12.56)); burp = lambda t: np.sin(pi * smooth(t, 12.20, 12.52)); yaw = lambda t: -pi / 2 + .42 + .62 * (1 - ease(t, 11.55, 11.70)) + .55 * ease(t, 12.0, 12.25)
    m = lambda t: (.235 * op(t) + .048 * burp(t), .255 * op(t) + .050 * burp(t), .34 * op(t) + .12 * burp(t), 0.)
    def pk(t):
        u = g(t); s = sw(t); d = trio.ab(.10 + .90 * u); w = ease(t, 11.34, 11.50); f = lerp(FORMS['tyrant'], d['form'], w); lift = .10 * op(t); f[[12, 13], 1] += lift * ease(u, .7, 1.); ey = .58 + (d['eye'][0] - .58) * w
        d.update(form=f, eye=(ey + .027 * op(t), 0.), squash=d['squash'] * (1 - .07 * (s - 1) / .45 + .05 * ring(t, 12.0, 4, 4) - .10 * np.sin(pi * smooth(t, 12.12, 12.24)) + .06 * burp(t)), blush=max(d['blush'], 0.))
        return Actor(T=(PM, 0, 0), yaw=yaw(t), pitch=-.07 * op(t), size=1.5 * (s ** .5 if s > 1 else 1), belly=.16 * (s - 1) / .45, smile=1. if op(t) < .02 and burp(t) < .03 else 0., eyes=1 - .82 * burp(t), mouth=m(t), wear=[('tyrant', lambda p, i: 1 - ease(t, 11.35 + .010 * (i % 6), 11.45 + .012 * (i % 6)))] * (t < 11.53), glow=V(.34, .10, .75) * np.exp(-((t - 12.12) / .14) ** 2) * 1.5 + V(.30, .07, .14) * np.sin(pi * g(t)) ** 2, **d)
    swirl(S, (PM, 0, 0), 1.0, 1.9, lambda t: smooth(t, 11.35, 11.62), (1., .20, .50), 6, 4, 2.8, .010); S.light((PM - .3, 2.3, 1.6), .4, (1., .45, .65), 20 * np.sin(pi * g(t)))
    a = S.actor(pk, .0125); mw = a.world((0, a.eye[0] + a.lip(max(m(t)[1], .03)), .36)); f = V(np.sin(yaw(t)), 0, np.cos(yaw(t)))
    if t < 11.965:
        k = suck(t); p = lerp(V(PM - 3.4 + 1.0 * (t - 11.34), 1.35, .25), mw - f * .15, k); d = mw - p; d = d / (np.linalg.norm(d) + 1e-6); ball(S, p, .98 * (1 - k) ** .75 + .12, 1., t * 3 + 7 * k, .25 + 1.1 * np.sin(pi * k) ** .7, d, 1.5, .3); bolts(S, lambda g: p, lambda g: p + g.normal(0, .9, 3), 6, 3, .010, .5, VIO, 24)
        r = np.random.default_rng(2); n = 70; b = r.uniform(size=n); u = (t * 2.6 + b) % 1; o = mw + f * 3.6 + r.normal(0, 1.25, (n, 3)); L = lambda t: np.stack([lerp(o, mw, (np.clip(u + d_, 0, 1) ** 2.)[:, None]) for d_ in (0, .02, .04)], 1); S.lines(L(t), L(t), (.0045 * op(t) * (u < .97))[:, None] * np.ones((1, 3)), V(.75, .6, 1.) * 5)
        mk = lambda: Shards('crumb', 10, V(0, 0, 0), (0, 0, 0), 0.)
    else: S.light(a.world((0, .5, 0)), .1, (.5, .2, 1.), 0.)
    if t > 12.24:
        q = t - 12.24
        for i in range(3): S.puff(mw + f * (.25 + (.9 - .2 * i) * (1 - np.exp(-3 * q))) + V(0, .10 * i + .35 * q, .05 * i), .12 + .32 * q ** .6 + .04 * i, 5. * np.exp(-3.4 * q), i * .3)
        S.light(mw + f * .6 + V(0, .2, 0), .12, VIO, 2.2 * np.exp(-3 * q))
    S.light((PM - 1.5, 4, 3.6), .7, (1., .86, .92), 26); S.light((PM + 3, 3, -2.4), .5, (.80, .75, 1.), 24)
    S.cam(lambda t: (key(t, (11.34, PM - 1.0, .85, 4.5), (11.60, PM - .7, .90, 3.9), (11.72, PM - 1.4, 1.0, 5.3), (11.95, PM - 1.1, 1.0, 5.2), (12.2, PM - 1.0, 1.05, 4.4), (12.7, PM - 1.0, 1.1, 4.1)), key(t, (11.34, PM - .55, .86, 0), (11.60, PM - .35, .84, 0), (11.72, PM - .95, 1.0, 0), (11.95, PM - .5, 1.0, 0), (12.2, PM, 1.05, 0), (12.7, PM, 1.05, 0)), key(t, (11.34, 38), (12.0, 36), (12.7, 32)), .018, None))


# ---- hammer time ------------------------------------------------------------------------------------------------------
GRIP = -1.32
def hpose(grip, axis, face, k):
    """grip point (world), direction grip -> head, direction the head faces -> matrix, position, scale"""
    y = np.asarray(axis, 'f8') / np.linalg.norm(axis); x = np.asarray(face, 'f8') - y * (np.asarray(face) @ y); x /= np.linalg.norm(x); return np.stack([x, y, np.cross(x, y)], 1), np.asarray(grip) - y * GRIP * k, k


PX, BX8 = 6.5, -5.5
def leap(t): return V(key(t, (14.10, PX), (14.45, 3.2), (14.70, 2.0), (15.2, -1.6), (18, -1.6)), key(t, (14.10, 0), (14.28, 3.0), (14.47, 5.9), (14.70, 6.15), (15.2, 4.4), (17.0, 3.75)), 0)
def pink7(t):
    cr = np.exp(-((t - 14.02) / .085) ** 2); return dict(T=leap(t), yaw=-pi / 2 + key(t, (12.7, .95), (13.7, .8), (14.1, .35), (18, .25)), squash=1 - .34 * cr + .16 * np.exp(-((t - 14.2) / .08) ** 2) + .04 * ring(t, 12.98), pitch=key(t, (14.1, 0), (14.4, -.22), (14.62, .10), (14.8, .42), (15.1, .46), (18, .42)))


def hammer7(t, a):
    """follows the hands: out from behind the back, over the shoulder, high above, then down"""
    k = 1.5 * (.16 + .84 * ease(t, 12.76, 13.16)); g = a.world(key(t, (12.7, .40, .50, -.42), (13.0, .52, .62, .02), (13.3, .30, .62, .56), (14.0, .30, .66, .50), (14.3, .18, 1.02, .30), (14.72, .40, 1.05, .10), (15.1, .42, .92, .40), (18, .42, .90, .44))); f = V(np.sin(a.yaw), 0, np.cos(a.yaw)); s = V(np.cos(a.yaw), 0, -np.sin(a.yaw)); an = key(t, (12.7, 3.0), (12.98, 1.5), (13.18, .42), (13.4, .55), (14.0, 1.00), (14.35, .55), (14.72, .72), (15.1, -.50), (15.5, -.72), (18, -.80)); ax = V(0, 1, 0) * np.cos(an) - f * np.sin(an) + s * key(t, (12.7, .5), (13.2, .55), (13.9, .35), (14.4, 0), (18, 0)); fc = V(0, 1, 0) * np.sin(an) + f * np.cos(an); return hpose(g, ax, fc, k)


def shot07(S):
    t = S.t; mood(S, 'violet'); C = [(PX, 0, 1.5, .18 * smooth(t, 13.95, 14.05), .12 * smooth(t, 13.95, 14.05))] if t > 13.95 else []; stage(S, 's07b' if t > 14.05 else 's07' if not C else f's07{t:.3f}', CR1 + C, [], [(90, (0, 0, 0), 4., .04, .36)], focus=3.)
    sp = lambda t: ease(t, 13.25, 13.45) * (1 - ease(t, 14.60, 14.72)); talk = lambda t: (.080 * sp(t) * (.55 + .45 * abs(np.sin(t * 15))), .10 * sp(t) * (.45 + .55 * abs(np.sin(t * 13 + 1))), .16, .40)
    def pk(t):
        d = pink7(t); d.update(mouth=talk(t), smile=1. if sp(t) < .05 else 0.); a = ballA(**d); M, p, k = hammer7(t, a); up = M[:, 1]; g = p + up * GRIP * k; return ballA(hands=(a.inv(g - up * .20 * k), a.inv(g + up * .16 * k)), **d)
    a = S.actor(pk); M, p, k = hammer7(t, a); S.prop(A.wardrobe('hammer'), lambda t: hammer7(t, ballA(**pink7(t)))); H = p; f = M[:, 0]
    if 14.03 < t: blast(S, 'b7', (PX, .05, 0), 14.08, .75, (('lump', 24), ('asphalt', 120), ('crumb', 200)), 4.5, 4.2, 8, r0=.9); dust_ring(S, (PX, 0, 0), 14.08, .6, 9, 12, .8, .7, 1.1, 5, 1.)
    if t > 14.72: S.actor(lambda t: Actor('azure', T=(BX8, 0, 0), yaw=pi / 2 - .5, col=BLUE, wear=[('azure', 1)], arms=(arm((-.34, .42, .1), (-.66, .30, .24)), arm((.34, .42, .1), (.66, .30, .24))), sway=wind_hair(t)))
    # wide -> along the handle to the carved heart -> out again -> up with him -> down with the head
    he = lambda t: hammer7(t, ballA(**pink7(t)))
    def cam(t):
        M, p, k = he(t); W = V(PX - 2.6, 1.05, 5.4), V(PX + .15, 1.35, 0), 40.
        b = p + M[:, 1] * -1.25 * k + M[:, 0] * .62 * k + V(-.35, .25, 1.0); c = p + M[:, 0] * 2.05 * k + V(-.05, .10, .75); h = p + M[:, 0] * .88 * k
        O = V(PX - 4.4, .42, 5.2), V(PX - .4, 1.2, 0), 46.; U = leap(t) + V(-3.3, -2.6, 3.7), leap(t) + V(.35, 1.75, 0), 52.; F = p + M[:, 0] * 2.7 * k + V(-1.0, .0, 2.6), p + V(.2, -.35, 0), 62.
        stops = [(12.7, W), (13.12, W), (13.38, (b, p + M[:, 1] * -.7 * k, 34.)), (13.66, (c, h, 32.)), (13.82, (c + V(-.1, 0, .1), h, 32.)), (14.02, O), (14.12, O), (14.44, U), (14.72, U), (14.98, F), (15.21, F)]
        ts = [q[0] for q in stops]; i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); q = ease(t, ts[i], ts[i + 1]); A_, B_ = stops[i][1], stops[i + 1][1]; e, at, fv = lerp(A_[0], B_[0], q), lerp(A_[1], B_[1], q), A_[2] * (1 - q) + B_[2] * q; e[1] = max(e[1], .2); return e, at, fv, .014 if 13.3 < t < 13.9 else .006, None, .10 * np.sin(smooth(t, 14.1, 15.) * pi)
    S.cam(cam); S.light((PX - 2, 4.6, 4.5), .8, (1., .86, .92), 34); S.light((PX + 3, 3.4, -3), .5, (.7, .65, 1.), 30); S.look['radial'] = .4 * ease(t, 14.72, 14.95)
    if t > 14.72: S.light(p + V(-1.5, 2, 3), .7, (1., .85, .9), 40); S.lens(p + f * 1.2, 2.6, 1, .16 * ease(t, 14.75, 15.))


def op_(t): return ease(t, 15.88, 15.98) * (1 - ease(t, 16.30, 16.46))
def hand8(t):
    """into the pocket, a short fumble, out again and up"""
    q = key(t, (15.80, *REST[1]), (15.92, .11, .345, .33), (16.00, .045, .245, .232), (16.13, .045, .240, .232), (16.24, .07, .36, .32), (16.42, .27, .43, .34), (16.74, .335, .455, .25), (19, .335, .455, .25)); f = ease(t, 15.98, 16.01) * (1 - ease(t, 16.13, 16.16)); return tuple(np.round(q + V(.022 * np.sin(t * 46), .008 * np.sin(t * 61), 0) * f, 4))


def lamp_pose(t, a):
    """from the pocket to the ready position; matrix, position, scale"""
    k = ease(t, 16.13, 16.42); up = ease(t, 16.36, 16.72); p = a.world(hand8(t)); aim = V(-1.6, 4.2, 0) + V(.1, .5, 0) - p; aim /= np.linalg.norm(aim); f = V(np.sin(a.yaw), .15, np.cos(a.yaw)); d = (V(0, 1, 0) + f * .35) * (1 - up) + aim * up; d /= np.linalg.norm(d); y = V(0, 1, 0) - d * d[1]; y /= np.linalg.norm(y); return np.stack([d, y, np.cross(d, y)], 1), p + d * .02, .95 * (.24 + .78 * k)


SHR0, SHR1 = 17.02, 17.52
def shrink(t): return float(np.exp(np.log(.036) * ease(t, SHR0, SHR1)))
TOCK = 17.78; TP = V(BX8 + 1.05, 0, .55)
def shot08(S):
    t = S.t; mood(S, 'violet'); stage(S, 's08', [(0, 0, 2.7, .62, .28)] + [(PX, 0, 1.5, .18, .12)], [], [(90, (0, 0, 0), 4., .04, .36)], focus=-3.); g = lambda t: ease(t, 15.42, 15.95); yw = lambda t: key(t, (15.2, 1.05), (16.4, .85), (17., .95), (17.75, .75), (18.2, .70))
    look = lambda t: 0.; disp = ease(t, 15.62, 15.9); S.U['pulse'] = (.4 + .8 * ease(t, 16.45, 17.), disp, 0, .85); lk = lambda t: ease(t, 17.55, 17.8)
    def bl(t):
        k = float(np.clip((t - 15.317) / .595, 0, 1)); w = ease(t, 15.30, 15.45); tk = ease(t, 16.10, 16.18) * (1 - ease(t, 16.74, 16.82)); d = trio.cat(right=hand8(t), pocket=op_(t), bell=.45 * ring(t, 15.86, 2.6, 3.) + .16 * ring(t, 16.24, 3., 4.) + .2 * ring(t, TOCK, 3., 4.), k=k)
        if t < 15.62: q = 1 - ease(t, 15.30, 15.46); d['arms'] = tuple(arm((sg * .34, .42, .1), (sg * .66, .30, .24), amount=q) for sg in (-1, 1)) if q > .02 else d['arms']
        d.update(form=lerp(FORMS['azure'], d['form'], w), eye=(.57 + (d['eye'][0] - .57) * w, 0.), squash=d['squash'] * (1 + .05 * ring(t, 15.92) + .02 * ring(t, TOCK)), glow=V(.02, .10, .20) * 1.2 * np.sin(pi * k) ** 2, wear=[('azure', lambda p, i: 1 - ease(t, 15.29, 15.46))] * (t < 15.5) + d['wear'])
        return Actor(T=(BX8, 0, 0), yaw=yw(t), pitch=.13 * ease(t, 15.84, 15.98) * (1 - ease(t, 16.22, 16.42)) - .13 * ease(t, 16.42, 16.7) * (1 - ease(t, 17.35, 17.6)), lean=(0, .10 * lk(t)), smile=1., mouth=(.046, .075 * tk * (.35 + .65 * abs(np.sin(t * 13))), .1, 0.), sway=wind_hair(t), **d)
    swirl(S, (BX8, 0, 0), .95, 2.0, lambda t: smooth(t, 15.32, 15.90), (.10, .55, 1.), 6, 5, 2.8, .010); S.light((BX8 + 1.2, 2.4, 1.8), .4, (.45, .8, 1.), 30 * np.sin(pi * smooth(t, 15.32, 15.90)))
    a = S.actor(bl, .0125); lamp_ = lambda t: lamp_pose(t, bl(t)); ch = ease(t, 16.55, 17.0); fire = ease(t, 16.98, 17.06) * (1 - ease(t, 17.52, 17.62)); M, p, k = lamp_(t)
    if t > 16.13: S.prop(A.lamp(t * 3 + 9 * ch * (t - 16.55), t > 16.6), lamp_)
    lens_ = p + M[:, 0] * .47 * k; tp = leap(15.2 + (t - 15.2) * .35) if t < SHR1 else None
    # pink above: hangs in slow time, caught by the light, dwindles, drops, taps
    s = lambda t: shrink(t)
    def pos(t): slow = 15.2 + (min(t, SHR0) - 15.2) * .42 + max(t - SHR0, 0) * .2; q = leap(slow); c = q + V(-.6, .9, 0) * (1 - s(t)); u = np.clip((t - 17.46) / (TOCK - 17.46), 0, 1); return lerp(c, TP + V(.075, 0, 0), u * u * (1.6 - .6 * u))
    def pk(t): d = pink7(15.12); d.update(T=pos(t), size=1.5 * s(t), pitch=.30 * (1 - ease(t, 17.5, TOCK)), yaw=-pi / 2 + .25); return ballA(**d)
    def hm(t): b = pk(t); e = 1.5 * s(t); an = key(t, (15.2, -.30), (17.0, -.62), (17.5, .3), (TOCK - .06, .75), (TOCK, -1.62), (17.86, -1.40), (17.93, -1.62), (18.3, -1.62)); f = V(np.sin(b.yaw), 0, np.cos(b.yaw)); g_ = b.world(key(t, (15.2, .42, .92, .40), (17.4, .42, .92, .40), (TOCK, .05, .52, .62))); return hpose(g_, V(0, 1, 0) * np.cos(an) - f * np.sin(an), V(0, 1, 0) * np.sin(an) + f * np.cos(an), e)
    def pk2(t): b = pk(t); M, q, k = hm(t); u = M[:, 1]; g_ = q + u * GRIP * k; b.blobs = trio.ballform(1.); return b.with_arms(*[arm((sg * .34, .53, .02), b.inv(g_ + u * o * k), .115, .092, .125, -1., bend=(0, -.02, .02)) for sg, o in ((-1, -.20), (1, .16))])
    S.actor(pk2, .0145 if t < 17.3 else .02); S.prop(A.wardrobe('hammer'), hm)
    if t > 16.55: S.light(lens_, .10, GOLD, 7 * ch * (1 + .2 * np.sin(t * 60)) + 26 * fire); S.U['pulse'] = (.4 + 1.2 * ch, disp, 0, .85)
    if fire > .01: c = pk(t).world((0, .7, 0)) + V(-.3, .5, 0) * s(t); d = c - lens_; L = np.linalg.norm(d); d /= L; S.beam(lens_, .26, c + d * 2.2 * s(t), max(3.4 * s(t), .30), (1., .74, .30), 1.6 * fire); S.light(c - d * 2.2 * s(t), .5, GOLD, 60 * fire * max(s(t), .1))
    if ch > .05 and fire < .6:
        r = np.random.default_rng(3); n = 60; u = (t * 1.7 + r.uniform(size=n)) % 1; dd = r.normal(size=(n, 3)); dd /= np.linalg.norm(dd, axis=1, keepdims=True); P = lens_ + M[:, 0] * .1 + dd * ((1 - u) ** 1.6 * .95 + .04)[:, None]; S.chunks(lambda t: (P, qrot(dd, 0.)), 2, u, .8, .9, 67., .011 * ch * np.sin(pi * u))
    if t > TOCK: blast(S, 'tock', TP - V(.02, 0, 0), TOCK, .12, (('dust', 40),), 4, 2.4, 4, r0=.02)
    if t < 15.40:                                                                                                    # the head sweeps past the lens and uncovers him
        k = ease(t, 15.08, 15.36); e0 = V(BX8 + 2.7, .62, 3.5); fw = V(BX8, 1.0, 0) - e0; fw /= np.linalg.norm(fw); S.prop(A.wardrobe('hammer'), lambda t: (rot(.75, 0, pi / 2), e0 + fw * 2.35 + V(0, 3.4 * ease(t, 15.08, 15.36) * -1 + .3, 0) + V(0, -.4, 0), 1.5))
    cp = lambda t: key(t, (15.2, BX8 + 2.7, .62, 3.5), (15.55, BX8 + 2.35, .70, 3.15), (15.9, BX8 + 2.2, .75, 2.9), (16.3, BX8 + 1.9, .62, 2.35), (16.62, BX8 + 2.2, .42, 3.3), (17.0, BX8 + 2.7, .26, 5.0), (17.5, BX8 + 2.4, .20, 3.6), (17.74, BX8 + 1.62, .12, 1.75), (18.2, BX8 + 1.55, .11, 1.62)); at = lambda t: key(t, (15.2, BX8, 1.0, 0), (15.9, BX8, .85, 0), (16.3, BX8 + .15, .58, .1), (16.62, BX8 + .2, 1.2, 0), (17.0, BX8 + 1.75, 2.95, 0), (17.35, BX8 + 1.55, 2.5, 0), (17.72, BX8 + .72, .50, .25), (18.2, BX8 + .74, .46, .28))
    S.cam(lambda t: (cp(t), at(t), key(t, (15.2, 40), (16.3, 34), (17.0, 66), (17.4, 60), (17.74, 46), (18.2, 43)), .008, None)); S.light((BX8 + 2, 3.6, 4), .7, (1., .9, .95), 24); S.light((BX8 - 2.6, 3., -2.4), .5, (.65, .75, 1.), 26)


# ---- a centimetre above the asphalt ------------------------------------------------------------------------------------
Z = .026; TX = V(1.2, 0, 0)
def aggregate():
    r = np.random.default_rng(9); T = []; s = []
    for i in range(3600):
        q = r.uniform(-1, 1, 2) * V(.30, .26); d = np.hypot(*q); z = r.uniform(.0022, .0052) * (1 if r.uniform() < .93 else 1.6)
        if d < .02: z *= .6
        L = A.lump(r, r.choice([.6, .8, 1.])) * z; Q, _ = np.linalg.qr(r.normal(size=(3, 3))); T.append(L @ Q.T + TX + V(q[0], -z * .60, q[1])); s.append(np.full(len(L), r.uniform()))
    return solid(np.concatenate(T), 18., np.concatenate(s))


BELT, BN = A.on_skin(FORMS['titan'], 0., D(-31.), .035)
def suit(t, t0, t1, n=76):
    """plates leave the belt side first, helmet last"""
    order = dict(suit=0, belt=0, chest=.12, side=.2, back=.25, shoulder=.35, pipe=.5, keel=.62, helm=.55, helm2=.5, visor=1., sensor=.8, feeler=.85); L = t1 - t0; return lambda p, i: ease(t, t1 - .09, t1 - .03) if p.name == 'visor' else ease(t, t0 + order.get(p.name, 0) * L * .72 + .003 * (i % 9), t0 + (order.get(p.name, 0) * .72 + .28) * L)


def core_parts(spin, lock, on): return [x.moved(A.frame(BN), BELT) for x in A.belt_core(spin, lock, on)]


def shot09(S):
    t = S.t; mix_mood(S, 'violet', 'amber', smooth(t, 18.2, 19.4)); S.U.update(macroK=1.); stage(S, 's09', [], [], [], aggregate=aggregate); T = TX + V(0, .0012, 0); yaw = lambda t: key(t, (18.2, .85), (18.48, .75), (18.72, -.30), (18.95, -.45), (19.15, -.50), (21.2, -.35)); up = lambda t: ease(t, 18.32, 18.55) * (1 - ease(t, 18.92, 19.1)); dn = lambda t: ease(t, 19.0, 19.14) * (1 - ease(t, 19.26, 19.4))
    un = suit(t, 19.30, 20.02); tk = lambda t: ease(t, 19.2, 19.35) * (1 - ease(t, 20.62, 20.75)); g = lambda t: ease(t, 19.15, 19.7)
    ins, lockr = ease(t, 20.52, 20.68), ease(t, 20.70, 20.86); on = t > 20.9; chg = ease(t, 20.88, 21.2); S.U['pulse'] = (.05 + 1.0 * chg, .9, 0, .85)
    # chip: out of the flank, across, lined up, in
    cq = lambda t: key(t, (20.0, .50, .30, .42), (20.18, .30, .34, .80), (20.38, BELT[0], BELT[1] + .02, BELT[2] + .19), (20.50, BELT[0], BELT[1], BELT[2] + .15), (20.68, BELT[0], BELT[1], BELT[2] + .055), (21.2, BELT[0], BELT[1], BELT[2] + .055)); cr = lambda t: key(t, (20.0, 1.4, .9), (20.2, .5, .35), (20.45, 0, 0), (21.2, 0, 0))
    def pk(t):
        a = Actor(lerp(trio.B, FORMS['titan'], g(t)), T=T, yaw=yaw(t), size=Z, col=lerp(trio.BALL, PINK, g(t)), style=(1 - g(t), 0.), blush=1 - ease(t, 19.15, 19.45), skin=(.03 * g(t), 0., 0., .3), fid=2 if g(t) < .5 else 0, totem=1 - 2 * g(t) if g(t) < .5 else 0., squash=1 + .04 * ring(t, 20.02), pitch=-.42 * up(t) + .30 * dn(t), eye=(.745 - .165 * g(t), 0.), mouth=(.075 * tk(t) * (.5 + .5 * abs(np.sin(t * 14))), .055 * tk(t) * (.4 + .6 * abs(np.sin(t * 12 + 1))), .12, .40), smile=0. if tk(t) > .05 and abs(np.sin(t * 12 + 1)) > .1 else 1., wear=([('titan', un)] if t > 19.28 else []) + ([('core', lambda p, i: ease(t, 19.3, 19.7), core_parts(.3 + 5.2 * lockr + 7 * chg * chg, lockr, ins > .9))] if t > 19.3 else []))
        h = cq(t) + V(.165, -.05, -.02); rest = V(.70, .36, .24); k = ease(t, 19.92, 20.06) * (1 - ease(t, 20.72, 20.86)); hr = lerp(rest, h, k); tw = ease(t, 20.68, 20.88); return a.with_arms(arm((-.40, .46, .08), lerp((-.70, .40, .22), (-.36, BELT[1] + .0, .62), ease(t, 20.70, 20.80) * (1 - ease(t, 20.9, 21.05))), .13, .08, .10, amount=ease(t, 19.2, 19.6)), arm((.40, .46, .08), hr, .13, .08, .10, amount=ease(t, 19.2, 19.6)))
    a = S.actor(pk, .0125)
    if t > 19.98:
        q = lambda t: (lambda b: (b.F.R @ A.frame(BN) @ rot(cr(t)[0], 0, cr(t)[1] + pi / 2 * 0), b.world(cq(t)), Z))(Actor('titan', T=T, yaw=yaw(t), size=Z)); S.prop(A.wardrobe('chip'), q)
    S.actor(lambda t: catA(T=(TX[0] - 1.75, 0, -.62), yaw=1.05, pitch=.06, lean=(0, .12)), .02)
    # a bead of rain as tall as he is
    dp = T + V(-.004, 0, -.040); b = memo(('ico', 5), lambda: ico(5).reshape(-1, 3)); P = b * V(1, .86, 1) * .0145 * (1 + .012 * np.sin(b[:, :1] * 5 + t * 6)); P[:, 1] = np.maximum(P[:, 1], -.0075); S.add(np.concatenate([P + dp + V(0, .0085, 0)] * 2 + [b, b], 1).astype('f4'), 60.)
    r = np.random.default_rng(12)
    for i in range(16): c = TX + V(r.uniform(-.16, .16), .002, r.uniform(-.18, .10)); z = r.uniform(.002, .006); b2 = memo(('ico', 3), lambda: ico(3).reshape(-1, 3)); S.add(np.concatenate([b2 * V(1, .7, 1) * z + c] * 2 + [b2, b2], 1).astype('f4'), 60.) if np.linalg.norm((c - T)[[0, 2]]) > .035 else None
    w = lambda p: a.world(p)
    S.light(T + V(.05, .085, .09), .02, (1., .86, .76), .034); S.light(T + V(-.09, .06, -.07), .015, (1., .60, .38), .020)
    if t > 20.85: S.light(w(BELT + V(0, 0, .12)), .003, (1., .5, .12), .0011 * chg)
    if t < 18.93: S.cam(lambda t: (key(t, (18.2, *(T + V(.082, .009, .050))), (18.93, *(T + V(.064, .0065, .032)))), key(t, (18.2, *(T + V(-.03, .016, -.006))), (18.5, *(T + V(-.05, .042, -.012))), (18.93, *(T + V(-.05, .047, -.012)))), 62, .00035, .075))
    elif t < 19.96: S.cam(lambda t: (T + key(t, (18.93, -.016, .020, .092), (19.96, -.034, .021, .078)), T + key(t, (18.93, 0, .013, 0), (19.96, 0, .015, 0)), 25, .0011, None))
    elif t < 20.90: c = a.world(BELT); f = a.F.R @ V(-.50, .30, 1.); S.cam(lambda t: (c + f / np.linalg.norm(f) * key(t, (19.96, .044), (20.5, .033), (20.9, .030)), c + V(0, .0015, 0) * (1 - ease(t, 20.2, 20.5)), 27, .0006, None))
    else: S.cam(lambda t: (T + V(-.030, .010, .062) + V(-.004, 0, .006) * (t - 20.9), T + V(0, .0150, 0), 32, .0007, None))


GX = 2.
def gsize(t): return float(np.exp(np.interp(ease(t, 21.45, 22.95) , [0, 1], np.log([Z, 18.]))))
def giant(t, **k):
    s = gsize(t); d = dict(T=(GX, 0, 0), yaw=-pi / 2 + .25, size=s, col=PINK, wear=[('titan', 1), ('core', 1, core_parts(.3 + 5.2 + 7 + (t - 21.2) * 5, 1., True))]); d.update(k); return Actor('titan', **d)


def shot10(S):
    t = S.t; mood(S, 'amber'); s = gsize(t); big = t > 22.0; cr = [(GX, 0, 10.5, .9, .8)] if t > 22.75 else []; stage(S, 's10b' if cr else 's10a', cr, [], [(260, (GX, 0, 0), 11, .06, 1.1)] if cr else [], focus=0.)
    fist = lambda t: ease(t, 23.75, 24.5); bow_ = lambda t: ease(t, 23.0, 23.4) * (1 - ease(t, 24.2, 24.6)); S.U['pulse'] = (.35 + .75 * (.5 + .5 * np.sin(t * 9)) * (t < 23) + .8 * ease(t, 23.6, 24.6), .95, 0, .6); S.U['macroK'] = 1. if s < .3 else 0.
    a = S.actor(lambda t: giant(t, squash=1 + .05 * ring(t, 22.95, 1.6, 2.6), pitch=.20 * bow_(t) - .10 * fist(t), lean=(0, .10 * bow_(t)), arms=(arm((-.42, .46, .06), (-.76, .34, .26), .13, .09, .115, .1), arm((.42, .46, .06), lerp((.76, .34, .26), (.60, 1.12, .06), fist(t)), .13, .09, .125, .0))), .0115)
    S.light(a.world(BELT + V(0, 0, .3)), .08 * s, (1., .5, .13), 1.5 * s * s * (.6 + .5 * np.sin(t * 9)) * (1 - .8 * smooth(t, 23.3, 24.2)))
    if t < 22.98:                                                                                                     # the camera flees while he fills the frame
        dis = lambda t: gsize(t) * key(t, (21.2, 2.9), (21.7, 2.6), (22.4, 1.75), (22.98, 1.50)); an = lambda t: D(key(t, (21.2, 118), (22.0, 128), (22.98, 146))); S.cam(lambda t: (V(GX, 0, 0) + V(np.cos(an(t)) * dis(t), max(gsize(t) * key(t, (21.2, .36), (22.0, .14), (22.98, .06)), .012), np.sin(an(t)) * dis(t)), V(GX, gsize(t) * key(t, (21.2, .52), (22.98, .62)), 0), key(t, (21.2, 30), (21.7, 34), (22.98, 66)), .0002, None, .05))
        L = a.world(V(0, 1.6, 2.2)); S.light(L, .3 * s, (1., .72, .5), 5.5 * s * s); S.light(a.world(V(-1.8, 1.2, -1.2)), .3 * s, (1., .45, .22), 6 * s * s)
    else:
        hu = lambda t, sg: tuple(np.round(lerp(REST[sg > 0], (sg * .40, .455, .16), ease(t, 23.7, 24.1)), 4)); bl = lambda t: catA(T=(-21, 0, 1.4), yaw=pi / 2 - .1, squash=1 - .08 * ease(t, 23.6, 24.), pitch=-.22, energy=2., left=hu(t, -1), right=hu(t, 1), bell=.35 * ring(t, 22.98, 2.4, 2.)); b = S.actor(bl)
        S.cam(lambda t: (key(t, (22.98, -25.6, .55, 3.3), (24.8, -24.3, .40, 2.9)) + V(np.sin(t * 40), np.sin(t * 47), 0) * .03 * np.exp(-4 * (t - 22.98)), key(t, (22.98, -8, 7.0, 0), (24.8, -8, 8.6, 0)), key(t, (22.98, 58), (24.8, 64)), .004, 24, D(3))); S.light((-23, 3.4, -2), .5, (1., .6, .4), 24); S.light((-10, 9, 12), 1.6, (1., .75, .55), 420); S.light(a.world(V(-1.2, 1.5, -1.)), 2., (1., .40, .18), 2600)
        ch = ease(t, 23.7, 24.7)
        if ch > .02:
            for sg in (-1, 1): p = b.world((sg * .60, .56, .22)); S.orb(p, .34 * ch, 1, ch, t * 2); S.light(p, .2, CYAN, 22 * ch)
            f = a.world((.62, 1.22, .10)); bolts(S, lambda g: f + g.normal(0, 1.2, 3), lambda g: f + g.normal(0, 4.2, 3), int(12 * ch), 8, .07, .5, (1., .42, .08), 26); S.light(f, 1.6, (1., .45, .10), 420 * ch)
            floating(S, 'f10', (-21, 0, 1.4), 150, 4, 23.7, seed=8, rise=1.8)
    if t > 22.1:
        q = t - 22.1; S.puffs += [];
        for i in range(16): u = 2 * pi * i / 16; r = 3 + 11 * smooth(t, 22.1, 23.); S.puff((GX + r * np.cos(u), 1.0 + .8 * q, r * np.sin(u) * .75), 2.2 + 1.6 * q, .32 * np.exp(-.9 * q), i * .17, .8)
        blast(S, 'b10', (GX, .1, 0), 22.35, 1.7, (('wreck', 60), ('lump', 200), ('asphalt', 320), ('glass', 200), ('metal', 60)), 7, 7.5, 12, r0=7.); blast(S, 'b10b', (GX, .1, 0), 22.92, 1.5, (('wreck', 30), ('lump', 160), ('asphalt', 200)), 8, 6, 13, r0=9.)
    cars(S, t); S.look['radial'] = .3 * ease(t, 21.8, 22.4) * (1 - ease(t, 22.8, 23.))


def car_mesh():
    """a small rounded hatchback, lofted from stations"""
    def make():
        n = 34; x = np.linspace(-1.75, 1.75, n); top = np.interp(x, [-1.75, -1.6, -1.0, -.35, .75, 1.35, 1.75], [.55, .82, .92, 1.42, 1.45, .98, .60]); wid = .82 - .10 * np.abs(x / 1.75) ** 4; P = []; a = np.linspace(-.5 * pi, 1.5 * pi, 41); c, sn = np.cos(a), np.sin(a); q = 3.2; X = np.stack([np.stack([np.full(41, xx), (tt + .28) / 2 + (tt - .28) / 2 * np.sign(sn) * np.abs(sn) ** (2 / q), w * np.sign(c) * np.abs(c) ** (2 / q) * (1 - .22 * np.clip((sn - .1), 0, 1) * (tt > 1))], 1) for xx, tt, w in zip(x, top, wid)]); body = A.surf(X, 13.6, closed=(False, True)).outward(V(0, .7, 0)); P.append(body); g = X.copy(); g[..., 1] += .004; k = (g[..., 1] > .96) & (np.abs(x[:, None]) < 1.15); T = body.P.reshape(-1, 3, 3); cc = T.mean(1); w = (cc[:, 1] > .98) & (cc[:, 1] < np.interp(cc[:, 0], x, top) - .07); m = np.repeat(w, 3); P = [Part(body.P[~m], body.N[~m], body.Q[~m], 13.6), Part(body.P[m], body.N[m], body.Q[m], 14.)]
        for sx in (-1.08, 1.08):
            for sz in (-.74, .74): P.append(A.lathe([(.0, -.10), (.30, -.10), (.33, -.06), (.33, .06), (.30, .10), (.20, .10), (.20, .10), (.18, .07), (0, .07)], 15, 28, 'z').moved(np.eye(3) if sz > 0 else rot(pi), (sx, .33, sz)))
        return P
    return memo('car', make)


def cars(S, t, t0=22.4):
    for i, (x, z, y) in enumerate(((-14.5, 6.2, .1), (-19.5, -6.3, 3.1), (15.5, 6.1, .05), (-27, -6.0, 3.2), (21, -6.2, 3.0))):
        def f(t, i=i, x=x, z=z, y=y): h = 0.; r = 0.
            # each jolt throws them a little
        def pose(t, i=i, x=x, z=z, y=y):
            h = 0; r = 0
            for j, (tj, v) in enumerate(((t0, 2.2), (t0 + .5, 4.6))): q = t - tj - .015 * i; h += max(v * q - 4.9 * q * q, 0) if q > 0 else 0; r += .10 * v * np.sin(np.clip(q * 9.8 / (2 * v), 0, 1) * pi) * (1 if (i + j) % 2 else -1) if q > 0 else 0
            return rot(y, r * .5, r), V(x, h, z), 1.15
        S.prop([Part(p.P, p.N, p.Q, (p.mat - .6 + (.1, .35, .6, .85, .1)[i]) if int(p.mat) == 13 else p.mat) for p in car_mesh()], pose)


# ---- from above -------------------------------------------------------------------------------------------------------
CP = V(-10., 236., 0.)
def cupid(t, **k): d = dict(T=CP + V(0, .5 * np.sin(t * 1.7), 0), yaw=.0, size=3.2, col=IVORY, blush=.9, wear=[('cupid', 1)]); d.update(k); return Actor('cupid', **d)
def wing_rows(a, fold, t, wind=1.):
    fl = .22 * np.sin(t * 3.4); r = A.wings(fold, fl, .22 * np.sin(t * 3.4 - .9), wind, t); r[:, :3] = a.F.rigid(r[:, :3]); r[:, 3] *= a.size
    for i in (4, 7): r[:, i:i + 3] = r[:, i:i + 3] @ a.F.R.T
    return r


def bow_pose(a, up=0.): return a.F.R @ rot(-.38, up, 0.), a.world((-.40, .50, .52)), a.size
def shot11(S):
    t = S.t; k = smooth(t, 24.8, 25.7); mix_mood(S, 'amber', 'holy', k); stage(S, 's10b', [(GX, 0, 10.5, .9, .8)], [], [(260, (GX, 0, 0), 11, .06, 1.1)]); rise = 25.72
    if t < rise:
        S.actor(lambda t: giant(t, pitch=-.10 - .06 * ease(t, 25.25, 25.6), arms=(arm((-.42, .46, .06), (-.76, .34, .26), .13, .09, .115, .1), arm((.42, .46, .06), lerp((.60, 1.12, .06), (.74, .50, .26), ease(t, 25.1, 25.65)), .13, .09, .125, .1))), .0125)
        S.actor(lambda t: catA(T=(-21, 0, 1.4), yaw=pi / 2 - .1 - .5 * ease(t, 25.1, 25.4), pitch=-.10 - .32 * ease(t, 25.25, 25.6), **{n: tuple(np.round(lerp((sg * .40, .455, .16), REST[sg > 0], ease(t, 25., 25.4)), 4)) for n, sg in (('left', -1), ('right', 1))})); S.U['pulse'] = (.6 * (1 - k) + .2, .95, 0, .6); cars(S, t)
        g = ease(t, 24.84, 25.05); S.beam((-15.6, 120, .6), .5, (-15.6, -1, .6), .5 + .7 * k, (1., .82, .46), .55 * g); S.light((-15.6, 2.2, .6), .8, (1., .82, .5), 60 * g); S.light((-10, 9, 12), 1.6, (1., .8, .6), 300); S.light((-23, 3.6, 5), .6, (1., .85, .65), 30)
        def fe(t): q = t - 24.8; p = V(-16.6 + .55 * np.sin(q * 3.6), 3.3 - 1.45 * q, 2.0 + .25 * np.cos(q * 2.4)); r = .75 * np.cos(q * 3.6); d = V(np.cos(r), np.sin(r) * .6, .25); d /= np.linalg.norm(d); sd = np.cross(d, V(.2, 1, .1)); sd /= np.linalg.norm(sd); return np.array([np.r_[p - d * .26, .52, d, sd, .24, -.12, .3, 1.]])
        S.feathers(fe)
        S.cam(lambda t: (V(-24.4, .85, 5.6) + V(.5, .25, -.4) * (t - 24.8), key(t, (24.8, -13, 3.4, 0), (25.35, -13, 3.6, 0), (rise, -12.5, 7.0, 0)), 56, .010, 8.8 + 6 * ease(t, 25.2, 25.5))); return
    # up through the hole in the clouds
    S.U.update(deckA=(150., 246., .055, .66), deckB=(CP[0], CP[2], 46., 0.)); S.sky.update(cover=.14, zenith=(.085, .27, .86), horizon=(.98, .84, .70)); S.sun((-.42, .52, .74), (3.8, 3.0, 2.0), 1.9, .02); op = lambda t: ease(t, 26.45, 27.15); reveal = 26.3; S.U['useCity'] = int(t < reveal)
    if t < reveal:
        S.cam(lambda t: (key(t, (rise, -13, 16, 46), (25.95, -13, 74, 44), (reveal, -12, 196, 38)), key(t, (rise, -11, 70, 6), (25.95, -10.5, 160, 2), (reveal, -10, 236, 0)), key(t, (rise, 72), (reveal, 58)), .0, None)); fold = .12
    else: th = lambda t: D(key(t, (reveal, 128), (27.8, 44))); S.cam(lambda t: (CP + V(np.cos(th(t)) * key(t, (reveal, 14.5), (27.8, 10.5)), key(t, (reveal, -3.4), (27.8, 1.6)), np.sin(th(t)) * key(t, (reveal, 14.5), (27.8, 10.5))), CP + V(0, 2.5, 0), key(t, (reveal, 44), (27.8, 40)), .0, None))
    fold_ = lambda t: .10 + .90 * op(t); ac = lambda t: cupid(t, yaw=.12 * np.sin(t), arms=(arm((-.30, .46, .10), (-.40, .50, .52), .085, .045, .066, .1), arm((.30, .46, .10), lerp((.46, .40, .36), (-.12, .54, .56), ease(t, 27.3, 27.8)), .085, .045, .066, .3))); a = S.actor(ac, .0125); S.feathers(lambda t: wing_rows(ac(t), fold_(t), t)); P, tip, nk = A.bow(0.); S.prop(P, lambda t: bow_pose(ac(t))); M, p, k = bow_pose(a); ends = [np.array([M @ tip[0] * k + p, M @ nk * k + p, M @ tip[1] * k + p])]; S.lines(ends, ends, .012, V(1., .85, .55) * 1.5)
    S.light(a.world((0, 1.24, -.03)), .5, (1., .78, .42), 22); S.light(a.world((.9, .9, 2.6)), 1.4, (1., .80, .56), 230); S.light(a.world((-1.4, 1.6, -1.8)), 1.2, (1., .82, .55), 260)
    sparks(S, 'cg', CP + np.random.default_rng(1).normal(0, 1, (420, 3)) * V(8, 5, 4), None, 25.9, 28.4, 3, .05, spread=.5); S.look['exposure'] = .82


REL, HB, HP = 29.32, 29.98, 30.16
def apath(u):
    """arrow path from the bow to blue and through pink, u 0..1..1.35"""
    from scipy.interpolate import CubicSpline
    f = memo('apath', lambda: CubicSpline([0, .25, .5, .74, .90, 1., 1.14, 1.35], [CP + V(-3.2, 1.6, 3), (-34, 176, 58), (-62, 84, 44), (-50, 20, 10), (-33, 3.0, 3.4), (-21, .95, 1.4), (-6, 5.6, .4), (34, 17, -1)])); return f(u)
def au(t): return float(np.interp(t, [REL, HB, HP, 31.2], [0, 1., 1.16, 1.21])) if t < 29.9 else key(t, (29.90, .885), (HB, 1.0), (30.05, 1.03), (HP, 1.13), (30.5, 1.19), (31.2, 1.215))


def shot12(S):
    t = S.t; mood(S, 'holy')
    if t < REL + .06:
        S.stage = None; stage(S, 's10b', [(GX, 0, 10.5, .9, .8)], [], [(260, (GX, 0, 0), 11, .06, 1.1)]); S.U.update(deckA=(150., 246., .055, .66), deckB=(CP[0], CP[2], 46., 0.)); S.sky.update(cover=.14, zenith=(.085, .27, .86), horizon=(.98, .84, .70)); S.sun((-.42, .52, .74), (3.8, 3.0, 2.0), 1.7, .02); S.look['exposure'] = .84; S.U['useCity'] = 0
        dr = lambda t: ease(t, 27.95, 28.95) * (1 - ease(t, REL, REL + .03)); tk = lambda t: ease(t, 27.92, 28.02) * (1 - ease(t, 29.2, 29.3))
        def ac(t):
            a = cupid(t, yaw=.0, mouth=(.060 * tk(t) * (.4 + .6 * abs(np.sin(t * 11))), .042 * tk(t) * (.4 + .6 * abs(np.sin(t * 9 + 1))), .10, .36), smile=0. if tk(t) > .05 and abs(np.sin(t * 9 + 1)) > .12 else 1.); M, p, k = bow_pose(a, .10); _, _, nk = A.bow(dr(t)); return a.with_arms(arm((-.30, .46, .10), a.inv(p - M @ V(0, 0, .06) * k), .085, .045, .066, .0), arm((.30, .46, .10), a.inv(M @ (nk + V(0, 0, -.02)) * k + p), .085, .045, .066, .05))
        a = S.actor(ac, .0095); S.feathers(lambda t: wing_rows(ac(t), 1., t)); P, tip, nk = A.bow(dr(t)); S.prop(P, lambda t: bow_pose(ac(t), .10)); M, p, k = bow_pose(a, .10); vib = .02 * ring(t, REL + .02, 30, 6); ends = [np.array([M @ tip[0] * k + p, M @ (nk + V(vib, 0, 0)) * k + p, M @ tip[1] * k + p])]; S.lines(ends, ends, .009, V(1., .86, .58) * 2.)
        if t < REL: S.prop(A.wardrobe('arrow'), lambda t: (lambda q: (q[0], q[1] + q[0] @ (A.bow(dr(t))[2]) * q[2], q[2]))(bow_pose(ac(t), .10)))
        gemp = M @ (nk + V(0, 0, 1.01)) * k + p; nockp = M @ nk * k + p; S.light(gemp + M @ V(.1, .25, .25) * k, .10, (1., .5, .62), 3.); S.light(a.world((1.0, 1.0, 2.4)), 1.2, (1., .80, .56), 190); S.light(a.world((-1.4, 1.6, -1.8)), 1.2, (1., .82, .55), 230)
        sd = M @ V(1, 0, 0); fw = M @ V(0, 0, 1)
        if t < 28.75: S.cam(lambda t: (a.world(key(t, (27.8, 1.75, .62, 2.35), (28.75, 1.25, .70, 2.15))), a.world((-.05, .58, .25)), key(t, (27.8, 33), (28.75, 30)), .035, None))
        else: S.cam(lambda t: (gemp + fw * key(t, (28.75, 2.9), (29.38, 2.2)) + sd * key(t, (28.75, 1.25), (29.38, .95)) + V(0, .15, 0), lerp(gemp, a.world((0, .62, .3)), .55), 38, .02, np.linalg.norm(gemp + fw * 2.5 - a.world((0, .66, .36)))))
        sparks(S, 'cg', CP + np.random.default_rng(1).normal(0, 1, (420, 3)) * V(8, 5, 4), None, 27.2, 29.3, 3, .05, spread=.5); return
    stage(S, 's10b', [(GX, 0, 10.5, .9, .8)], [], [(260, (GX, 0, 0), 11, .06, 1.1)]); U = au(t); p = apath(U); d = apath(U + .004) - apath(U - .004); d /= np.linalg.norm(d)
    dis = lambda t: ease(t, 30.42, 31.0); arrow_k = 3.2 * key(t, (REL, 1.), (29.9, .55), (31.2, .5))
    def ar(t): u = au(t); d = apath(u + .004) - apath(u - .004); d /= np.linalg.norm(d); x = np.cross((0, 1, 0), d); x /= np.linalg.norm(x); M = np.stack([x, np.cross(d, x), d], 1) @ rot(0, 0, t * 14); return M, apath(u) - d * .9 * arrow_k, arrow_k
    S.prop(A.wardrobe('arrow'), ar); S.light(p, .25, (1., .55, .55), 16); us = np.linspace(0, 1, 40)
    def tr(t):
        out = []
        for i in range(9): u = au(t) - .012 - us * (.007 if t < 29.86 else .09); c = apath(u); a = us * 26 + i * .7 + t * 9; out.append(c + np.stack([np.sin(a), np.cos(a), np.sin(a + 1)], 1) * (.10 + .65 * us)[:, None] * (.35 + .1 * i))
        return np.array(out)
    if t >= 29.86: T0, T1 = tr(t), tr(t + S.h); c = np.where(np.arange(9)[:, None, None] % 3 == 0, V(1., .42, .55), V(1., .74, .34)) * 7 * (1 - us)[None, :, None]; S.lines(T0, T1, .011 * (1 - us)[None] ** .8 * np.ones((9, 1)), np.broadcast_to(c, (9, 40, 3)))
    hitb, hitp = t - HB, t - HP; gs = lambda t: float(np.exp(np.interp(ease(t, 30.5, 31.12), [0, 1], np.log([18., 1.5])))); burn = lambda t, i: 1 - ease(t, 30.36 + .010 * (i % 37), 30.62 + .010 * (i % 37)); kb = lambda t: ease(t, 30.55, 30.95)
    S.U['pulse'] = (.5 * (1 - dis(t)), .95 * (1 - ease(t, 30.4, 30.7)), 0, .55)
    far = t < 29.80
    bl = lambda t: catA(k=1 - kb(t), T=(-21, 0, 1.4), yaw=pi / 2 - .5, pitch=-.20 * (1 - kb(t)), squash=1 + .10 * ring(t, HB, 3, 3), glow=V(.9, .4, .3) * np.exp(-((t - HB - .06) / .10) ** 2) * .5, bell=.5 * ring(t, HB, 2.6, 3.)); b = S.actor(bl, .0145 if not far else .03)
    gi = lambda t: Actor(blend('titan', 'slime', kb(t)), T=(GX, 0, 0), yaw=-pi / 2 + .25, size=gs(t), col=PINK, eye=(.58 + .167 * kb(t), 0.), pitch=-.20 * (1 - kb(t)), squash=1 + .07 * ring(t, HP, 2., 2.5), glow=V(.9, .3, .4) * np.exp(-((t - HP - .08) / .12) ** 2) * .4, wear=[('titan', lambda p, i: burn(t, i)), ('core', lambda p, i: burn(t, i + 9), core_parts(3., 1., True))], arms=(arm((-.42, .46, .06), (-.76, .34, .26), .13, .09, .115, .1, 1 - kb(t)), arm((.42, .46, .06), (.76, .34, .26), .13, .09, .125, .1, 1 - kb(t)))); g = S.actor(gi, .0145 if not far else .03)
    if t > 30.3:
        r = np.random.default_rng(5); u = r.normal(size=(1500, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); q0 = memo('gp', lambda: gi(30.3).F.rigid(u * V(.70, .55, .62) + V(0, .55, 0))); sparks(S, 'gd', q0, None, 30.36, 30.95, 5, .16, drift=(0, 2.4, 0), spread=1.7, curl=2.2); q1 = memo('bp', lambda: bl(30.3).F.rigid(u[:700] * V(.62, .56, .60) + V(0, .55, 0))); sparks(S, 'bd', q1, None, 30.36, 30.95, 6, .028, drift=(0, .9, 0), spread=.4, curl=.5)
    for q, c, r in ((hitb, V(-21, .95, 1.4), 1.), (hitp, apath(1.14), 5.)):
        if q > 0:
            S.lens(c, r * (.4 + 5 * q ** .7), 1, .22 * np.exp(-4.5 * q)); S.light(c, .4 * r, (1., .62, .50), 60 * r * r * np.exp(-5 * q)); a_ = np.linspace(0, 2 * pi, 65); n = apath(1.02) - apath(.99) if r < 2 else apath(1.16) - apath(1.12); n /= np.linalg.norm(n); x = np.cross(n, (0, 1, 0)); x /= np.linalg.norm(x); y = np.cross(n, x); ring_ = [c + (x * np.cos(a_)[:, None] + y * np.sin(a_)[:, None]) * r * (.25 + w * (1 - np.exp(-3 * q)))  for w in (1.0, 1.6, 2.4)]; S.lines(ring_, ring_, .0055 * r ** .7 * np.exp(-2.4 * q), np.array([(1., .72, .34), (1., .40, .52), (1., .80, .5)])[:, None] * np.ones((1, 65, 1)) * 7)
    S.light((-10, 9, 12), 1.6, (1., .86, .68), 330); S.light((-23, 3.6, 5.5), .6, (1., .88, .7), 26)
    if t < 29.86:
        def cam(t): u = au(t); p = apath(u); d = apath(u + .02) - p; d /= np.linalg.norm(d); sd = np.cross(d, (0, 1, 0)); sd /= np.linalg.norm(sd); return p - d * 4.6 + sd * 1.5 + V(0, .9, 0), p + d * 5, 62, .0, None, .35 * np.sin(u * 5)
        S.cam(cam); S.look['radial'] = .30; S.U.update(deckA=(158., 205., .022, .60), deckB=(CP[0], CP[2], 60., 0.)) if U < .35 else None
    else: S.cam(lambda t: (key(t, (29.86, -26.0, 1.0, 5.6), (30.2, -26.5, 1.2, 6.8), (31.2, -24.0, 1.5, 7.4)), key(t, (29.86, -20, 1.4, 1), (30.05, -17, 3.0, 0), (30.4, -11, 6.4, 0), (30.9, -9.5, 3.8, 0), (31.2, -9.5, 1.6, 0)), key(t, (29.86, 50), (30.3, 62), (31.2, 46)), .006, None))
    S.look['chroma'] = .05 * np.exp(-6 * abs(t - HB - .05)); S.look['exposure'] = .95


# ---- love -------------------------------------------------------------------------------------------------------------
LV = [(0, 0, 2.6, .10, .0)]
def lovelight(s, t): s.light((-3.2, 4.2, 4.6), .9, (1., .84, .74), 40); s.light((3.4, 3.4, -4.2), .7, (1., .62, .50), 46); s.light((-3.6, 2.4, -3.8), .6, (1., .70, .78), 30)
def shot13(S):
    t = S.t; mix_mood(S, 'cold', 'warm', .35 + .65 * smooth(t, 31.2, 32.2)); stage(S, 's13', [], [], [(26, (-5.4, 0, -4.6), 1.3, .03, .16), (26, (5.8, 0, -4.2), 1.3, .03, .16)]); d = lambda t: key(t, (31.2, 1.95), (33.2, 1.75), (34.0, 1.22)); hop = lambda t, p: .05 * abs(np.sin((t - 33.3) * 7 + p)) * smooth(t, 33.3, 33.45) * (1 - smooth(t, 33.85, 33.98)); bh = lambda t, p: .012 * np.sin(t * 2.4 + p)
    b = lambda t: Actor(jelly(t, 31.75, 33.35, 33.8), T=(-d(t), hop(t, 0), 0), yaw=1.0, col=BLUE, roll=-.17 * ease(t, 31.75, 32.15) * (1 - .6 * ease(t, 33.4, 33.8)), squash=1 + bh(t, 0) - .05 * hop(t, 1.5) * 10, eyes=1 - .92 * np.exp(-((t - 32.42) / .045) ** 2), wob=(.03 * ring(t, 32.1), 0, t * 6)); p = lambda t: Actor(jelly(t, 32.62, 33.4, 33.85), T=(d(t), hop(t, .8), 0), yaw=-1.0, col=PINK, roll=.17 * ease(t, 32.62, 33.0) * (1 - .6 * ease(t, 33.4, 33.8)), squash=1 + bh(t, 2), eyes=1 - .92 * np.exp(-((t - 33.12) / .045) ** 2), wob=(.03 * ring(t, 33.), 0, t * 6), skin=(.06, 0, 0, .8)); S.actor(b, .0125); S.actor(p, .0125)
    if t < 32.06: S.cam(lambda t: (V(-.35 + .30 * (t - 31.2), 1.02, 7.6 - .5 * (t - 31.2)), V(0, .80, 0), 27, .045, None))
    elif t < 32.72: S.cam(lambda t: (V(3.0, 1.22, 2.25) + V(-.10, 0, .10) * (t - 32.06), lerp(V(1.3, .85, .4), V(-1.6, .84, 0), 1), 19, .075, 2.7 + 2.25 * ease(t, 32.06, 32.3)))
    elif t < 33.36: S.cam(lambda t: (V(-3.0, 1.22, 2.25) + V(.10, 0, .10) * (t - 32.72), V(1.6, .84, 0), 19, .075, 2.7 + 2.25 * ease(t, 32.72, 32.95)))
    else: a = lambda t: D(90 + 9 - 22 * (t - 33.36)); S.cam(lambda t: (polar((0, 0, 0), 6.6, a(t), .55), V(0, .98, 0), 26, .05, None))
    lovelight(S, t); petals(S, 'pt', (0, 2, 0), (5, 2, 4), 170, 3)
    r = np.random.default_rng(8); n = 16; t0 = r.uniform(32.1, 33.8, n); sg = np.where(np.arange(n) % 2, 1, -1); sz = r.uniform(.05, .11, n); f = lambda t: (np.stack([sg * (1.7 + .35 * r_) + .12 * np.sin(3 * (t - t0) + t0), 1.55 + .55 * np.maximum(t - t0, 0), .2 + .3 * r_], 1), qrot(V(0, 1, 0), .5 * np.sin(2 * (t - t0) + t0 * 5))); r_ = np.random.default_rng(9).normal(size=n); u = (t - t0) / 1.4; S.hearts(f, 0, .5, 61., sz * np.where((u > 0) & (u < 1), np.sin(pi * np.clip(u, 0, 1)) ** .5, 0))


def two(t, d, k=1.):
    """both bodies in one field, facing each other; k<1 pulls them towards one round body"""
    c, n = np.cos(.95), np.sin(.95); out = []
    for sg in (-1, 1):
        b = FORMS['slime'].copy(); a = -sg * .95; x = b[:, 0] * np.cos(a) + b[:, 2] * np.sin(a); z = -b[:, 0] * np.sin(a) + b[:, 2] * np.cos(a); b[:, 0], b[:, 2] = x + sg * d, z; b[:, 7] = a; out.append(b)
    b = np.concatenate(out); b[14, 3] = .26; return b


ONE = FORMS['slime'] * V(1.16, 1.12, 1.16, 1.2, 1.18, 1.14, 1.2, 1)
def goo(S, f, **kw): return S.actor(f, .0175)
def shot14(S):
    t = S.t; mood(S, 'warm'); stage(S, 's13', [], [], [(26, (-5.4, 0, -4.6), 1.3, .03, .16), (26, (5.8, 0, -4.2), 1.3, .03, .16)]); d = lambda t: key(t, (34.0, .815), (34.35, .69), (34.9, .52), (35.5, .22), (36.1, .05), (36.8, .03)); one = lambda t: ease(t, 35.0, 36.1); m = lambda t: key(t, (34.1, .0), (34.6, .12), (35.3, .42), (35.9, .80), (36.3, 1.), (36.8, 1.)); rip = lambda t: .030 * np.sin(pi * smooth(t, 34.4, 36.7)); sw = lambda t: 1 + .16 * np.exp(-((t - 36.28) / .17) ** 2) - .07 * np.exp(-((t - 36.0) / .12) ** 2)
    def f(t):
        T2 = np.concatenate([ONE, ONE + V(.02, -.01, 0, 0, 0, 0, 0, 0)]); T2[:, 3] = np.maximum(T2[:, 3], .15); B = lerp(two(t, d(t)), T2, one(t)); a = 1.9 * one(t) * 1.0; fc = []
        for sg in (-1, 1): k = 1 - ease(t, 34.95, 35.35); fc.append(dict(at=(sg * d(t), .747, 0), yaw=-sg * .95 + sg * .6 * smooth(t, 34.3, 35.), k=.98, eyes=max(.10, 1 - .9 * ease(t, 34.25, 34.45)) * (k > .02), smile=1. * (k > .25), blush=0., look=0., mouth=(0, 0, 0, 0)))
        k2 = ease(t, 35.95, 36.25); fc += [dict(at=(0, .835, 0), yaw=0., k=1.08, eyes=k2 * (1 - .92 * np.exp(-((t - 36.55) / .045) ** 2)), smile=float(k2 > .5), blush=0., look=0., mouth=(0, 0, 0, 0))]; return Actor(B, T=(0, .02 * np.sin(t * 3), 0), size=1.5 * sw(t), col=PURPLE, mix=max(m(t), .012), faces=[q for q in fc if q['eyes'] > .05], twist=.9 * np.sin(pi * smooth(t, 34.8, 36.7)), squash=1 + .05 * np.sin(t * 5) * smooth(t, 34.4, 35) + .14 * np.sin(pi * smooth(t, 35.5, 36.6)), wob=(.05 * smooth(t, 34.5, 35.2), .04 * smooth(t, 34.5, 35.2), t * 6), skin=(.06, rip(t), t * 5.5, .3), glow=V(.85, .28, .55) * .30 * np.exp(-((t - 36.28) / .16) ** 2))
    a = goo(S, f); k = np.exp(-((t - 36.28) / .16) ** 2); S.light((0, 2.6, 1.8), .5, (1., .45, .75), 30 * k + 2)
    th = lambda t: D(key(t, (34.0, 85), (34.5, 74), (36.4, -240), (36.8, -270))); S.cam(lambda t: (polar((0, 0, 0), key(t, (34.0, 5.6), (35.2, 5.2), (36.1, 6.3), (36.4, 6.3), (36.8, 5.4)), th(t), key(t, (34, .95), (35.4, 1.35), (36.8, 1.05))), V(0, key(t, (34, .78), (35.6, .84), (36.2, .98), (36.8, .80)), 0), 30, .05, None)); lovelight(S, t); petals(S, 'pt', (0, 2, 0), (5, 2, 4), 230, 3, wind=(.8, -.2, .5))
    n = 34; r = np.random.default_rng(4); ph, h, rad, sz = r.uniform(0, 6.3, n), r.uniform(.2, 2.6, n), r.uniform(1.5, 2.7, n), r.uniform(.04, .10, n); g = lambda t: (np.stack([rad * np.cos(ph + 1.5 * t), h + .15 * np.sin(2 * t + ph), rad * np.sin(ph + 1.5 * t)], 1), qrot(V(0, 1, 0), -(ph + 1.5 * t))); S.hearts(g, 0, .5, 61., sz * smooth(t, 34.4, 35.1))
    sparks(S, 'lv', r.normal(0, 1, (320, 3)) * V(2., .9, 2.) + V(0, 1.1, 0), None, 33.8, 36.6, 7, .013, spread=.3)


BY = V(0, 0, .62)
def babypos(t): j = t - 37.62; return BY + V(0, max(1.9 * j - 4.9 * j * j, 0) if j > 0 else 0, 0)
def baby(t, **k):
    g = ease(t, 37.50, 37.72); p = dict(T=babypos(t), yaw=0., size=.57, col=PURPLE, squash=(.42 + .58 * g) * (1 + .22 * ring(t, 37.62, 3.4, 4.) + .16 * ring(t, 38.02, 3.4, 5.)), eyes=float(g > .4) * (1 - .93 * np.exp(-((t - 38.32) / .04) ** 2)), smile=float(g > .4)); p.update(k); return Actor(jelly(t, 37.62, 38.02), **p)


def shot15(S):
    t = S.t; mood(S, 'warm'); stage(S, 's13', [], [], [(26, (-5.4, 0, -4.6), 1.3, .03, .16), (26, (5.8, 0, -4.2), 1.3, .03, .16)]); sp = 37.36; d = lambda t: key(t, (36.8, .03), (36.95, .12), (37.2, .62), (sp, .86), (37.6, .98), (39.2, 1.0)); one = lambda t: 1 - ease(t, 36.8, 37.08); m = lambda t: key(t, (36.8, 1.), (36.95, .80), (37.15, .35), (sp, .02), (38, .012)); lk = lambda t: ease(t, 37.85, 38.05) * (1 - ease(t, 38.26, 38.42))
    def f(t):
        T2 = np.concatenate([ONE, ONE + V(.02, -.01, 0, 0, 0, 0, 0, 0)]); T2[:, 3] = np.maximum(T2[:, 3], .15); B = lerp(two(t, d(t)), T2, one(t)); u = 1 - ease(t, 37.3, sp + .22); B = np.concatenate([B, [[0, .16 * u, BY[2] / 1.5 * (1 - .6 * u), .22 * u + .02, .30 * u + .001, .20 * u + .001, .26 * u + .001, 0.]]]) if u > .02 else B; k = ease(t, 37.02, 37.3); return Actor(B, size=1.5, col=PURPLE, mix=max(m(t), .012), faces=[dict(at=(sg * d(t), .747, 0), yaw=-sg * (.95 - .55 * lk(t)), k=.98, eyes=k * (1 - .93 * np.exp(-((t - 38.16 - .1 * (sg > 0)) / .04) ** 2)), smile=1. * (k > .5), blush=0., look=0., mouth=(0, 0, 0, 0)) for sg in (-1, 1)] if k > .1 else [], squash=1 + .07 * ring(t, 37.2, 2.6, 3.), wob=(.06 * ring(t, sp, 2.6, 3.2), 0, 0), skin=(.06, .02 * one(t), t * 5, .3))
    if t < sp + .10: goo(S, f)
    else:
        for sg, c in ((-1, BLUE), (1, PINK)): S.actor(lambda t: Actor(jelly(t, sp + .03 * sg, 37.75), T=(sg * d(t) * 1.5, 0, 0), yaw=-sg * (.95 - .62 * lk(t)), col=c, pitch=.13 * lk(t), squash=1 + .07 * ring(t, 37.2, 2.6, 3.), eyes=1 - .93 * np.exp(-((t - 38.16 - .1 * (sg > 0)) / .04) ** 2), skin=(.06, 0, 0, .3 if sg < 0 else .8)))
    if t > sp + .02: S.actor(lambda t: baby(t, squash=(.42 + .58 * ease(t, 37.50, 37.72)) * (1 + .22 * ring(t, 37.62, 3.4, 4.) + .16 * ring(t, 38.02, 3.4, 5.) + .10 * ring(t, sp, 5, 4)), yaw=key(t, (37.6, .5), (38.5, .5), (38.72, 0), (39.2, 0))), .014)
    S.cam(lambda t: (lerp(polar((0, 0, 0), 5.4, D(90), 1.05), V(0, .50, 2.62), ease(t, 38.62, 39.10)), lerp(V(0, .72, 0), BY + V(0, .33, 0), ease(t, 37.6, 38.9)), key(t, (36.8, 30), (38.6, 29), (39.1, 27.5)), .032, None)); lovelight(S, t); petals(S, 'pt', (0, 2, 0), (5, 2, 4), 150, 3); S.light((.8, 1.6, 2.6), .3, (1., .92, .88), 3.2 * smooth(t, 38.4, 39.))


HOPS = ((39.14, .19, 1.55), (39.39, .19, 1.35), (39.64, .22, 1.85))
def shot16(S):
    t = S.t; mix_mood(S, 'warm', 'clean', smooth(t, 39.0, 39.2)); stage(S, 's13', [], [], [(26, (-5.4, 0, -4.6), 1.3, .03, .16), (26, (5.8, 0, -4.2), 1.3, .03, .16)])
    def y(t): return max([v * (t - a) - v / L * (t - a) ** 2 if 0 < t - a < L else 0. for a, L, v in HOPS])
    def sq(t): return 1 + sum(.13 * np.sin(pi * np.clip((t - a) / L, 0, 1)) - .20 * np.exp(-((t - a + .012) / .026) ** 2) - .17 * np.exp(-((t - a - L - .012) / .028) ** 2) for a, L, v in HOPS)
    def m(t): return max(np.exp(-((t - a - .085) / .060) ** 2) for a, L, v in HOPS)
    S.actor(lambda t: Actor(jelly(t, 39.14, 39.39, 39.64, amp=.05), T=BY + V(0, y(t), 0), size=.57, col=PURPLE, squash=sq(t), smile=1. if m(t) < .18 else 0., mouth=(.030 + .045 * m(t), .062 * m(t), .10, .455) if m(t) > .18 else (0, 0, 0, 0), wob=(.05 * ring(t, 39.33, 4, 5), 0, 0)), .0105)
    for sg, c in ((-1, BLUE), (1, PINK)): S.actor(lambda t: Actor(jelly(t, 39.0), T=(sg * 1.5, 0, 0), yaw=-sg * .33, col=c, pitch=.10, skin=(.06, 0, 0, .3 if sg < 0 else .8)), .018)
    S.cam(lambda t: (V(0, .50, 2.62 - .10 * (t - 39.1)), BY + V(0, .36, 0), 27.5, .032, 2.0 - .30)); lovelight(S, t); S.light((.8, 1.6, 2.6), .3, (1., .92, .88), 3.2); petals(S, 'pt', (0, 2, 0), (5, 2, 4), 90, 3); S.look['fade'] = 1. if t < 39.9 - 1e-6 else 0.


SHOTS = [shot01, shot02, shot03, shot04, shot05, shot06, shot07, shot08, shot09, shot10, shot11, shot12, shot13, shot14, shot15, shot16]
def build(frame, shutter=.5):
    c, k = content(frame); i = int(np.searchsorted(CUTS, c + 1e-6, 'right') - 1); s = Scene(c / 60, shutter / 60 * k); s.frame = int(round(c)); SHOTS[i](s); return s
