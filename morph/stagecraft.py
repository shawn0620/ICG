"""Turns a shot description (functions of time) into one frame: every function is asked twice, when the shutter opens and when it closes."""
import numpy as np
import actors as A
from actors import FORMS, EYE, FID, Frame, Body, rot, arm, dress, merged, wardrobe
from world import quads
import trio
BLUE, PINK, PURPLE, IVORY = trio.BLUE, trio.PINK, trio.PURPLE, (.96, .74, .54)
sat = lambda x: np.clip(x, 0., 1.)
def ease(x, a=0., b=1.): x = sat((x - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10)
def smooth(x, a=0., b=1.): x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x)
def pop(x, a, b, over=.22):
    """0 -> 1 with one soft overshoot"""
    x = sat((x - a) / (b - a)); return 1 - np.exp(-6.5 * x) * np.cos(x * 9.) * (1 - x) if x < 1 else 1.
def ring(t, t0, f=3.2, d=5.): return 0. if t < t0 else float(np.exp(-d * (t - t0)) * np.sin(2 * np.pi * f * (t - t0)))
def key(t, *k):
    """smooth curve through (time, value...) keys, monotone between them so nothing overshoots"""
    from scipy.interpolate import PchipInterpolator
    k = np.array([np.r_[a[0], np.ravel(a[1:])] for a in k], 'f8'); v = PchipInterpolator(k[:, 0], k[:, 1:])(np.clip(t, k[0, 0], k[-1, 0])); return v if v.size > 1 else float(v[0])
def lerp(a, b, k): return np.asarray(a, 'f8') * (1 - k) + np.asarray(b, 'f8') * k
def blend(a, b, k): return lerp(FORMS[a] if isinstance(a, str) else a, FORMS[b] if isinstance(b, str) else b, k)
def qrot(axis, ang):
    axis = np.atleast_2d(axis); axis = axis / (np.linalg.norm(axis, axis=1, keepdims=True) + 1e-9); ang = np.atleast_1d(ang).astype('f8'); n = max(len(axis), len(ang)); axis, ang = np.broadcast_to(axis, (n, 3)), np.broadcast_to(ang, (n,)); return np.concatenate([axis * np.sin(ang / 2)[:, None], np.cos(ang / 2)[:, None]], 1)


class Actor:
    """State of one soft character at one instant."""
    def __init__(s, form='slime', T=(0, 0, 0), yaw=0., size=1.5, col=BLUE, pitch=0., roll=0., squash=1., lean=(0, 0), belly=0., wob=(0, 0, 0), twist=0., arms=(), eye=None, eyes=1., smile=1., blush=0., look=0., mouth=(0, 0, 0, 0), wear=(), sway=(0, 0, 0), totem=0., wet=1., glow=(0, 0, 0), energy=0., mix=0., faces=None, fid=None, skin=None, hide=False, hand=(9, 9, 9), style=None):
        s.__dict__.update({k: v for k, v in locals().items() if k != 's'}); s.blobs = FORMS[form] if isinstance(form, str) else form; s.F = Frame(T, yaw, pitch, roll, size, squash, lean, belly, wob, twist)
        n = form if isinstance(form, str) else 'slime'; s.skin = skin or (dict(mochi=0., chrono=0., slime=.012, baby=.012, titan=.03, cupid=.03).get(n, .06), 0., 0., .3); s.style = style or dict(mochi=(1., 0.), chrono=(0., 1.)).get(n, (0., 0.)); s.eye = EYE[n] if eye is None else eye; s.fid = FID[n] if fid is None else fid
    def allfaces(s): return s.faces if s.faces is not None else [dict(at=(0, s.eye[0], 0), yaw=0., k=1., eyes=s.eyes, smile=s.smile, blush=s.blush, look=s.look, mouth=s.mouth)]
    def world(s, p): return s.F(np.asarray(p, 'f8'))
    def inv(s, p): return (np.asarray(p, 'f8') - s.F.T) @ s.F.R / s.F.size
    def with_arms(s, *a): s.arms = a; return s
    def lip(s, ry): return lerp(-(.10 + ry * .95), -(.200 + .55 * (ry - .026)), s.style[0])           # height of the mouth's centre below the eyes
    def lipz(s, f):
        if f['mouth'][1] < .004: return 0.
        c, n = np.cos(f['yaw']), np.sin(f['yaw']); o = np.asarray(f['at'], 'f8') + (0, s.lip(f['mouth'][1]) * f['k'], 0); return float(A.cast(s.blobs, o, np.array([n, 0, c]))) / f['k']
    def mouths(s):
        out = []
        for f in s.allfaces():
            rx, ry, rz, dz = f['mouth']; k = f['k']
            if ry < .004 or s.style[1] > .3: out.append((np.zeros(4), np.zeros(4))); continue
            dz = s.lipz(f); c, n = np.cos(f['yaw']), np.sin(f['yaw']); q = np.array([0, s.lip(ry), dz]) * k; q = np.array([c * q[0] + n * q[2], q[1], -n * q[0] + c * q[2]]); out.append((np.r_[np.asarray(f['at']) + q, f['yaw']], np.array([rx * k, ry * k, max(rz * k, 1e-3), 1. if ry > .03 else 0.])))
        return out


V3 = lambda *a: np.array(a, 'f8')


def impact(im, mask, eye, n, warp=(.5, .5)):
    """one drawn frame: speed lines, the fighters as cut-out silhouettes with a rim. n = 1 light, 2 dark"""
    from scipy.ndimage import gaussian_filter, zoom
    h, w = im.shape[:2]; m = zoom(mask[::-1], (h / mask.shape[0], w / mask.shape[1]), order=1)[:h, :w]; m = np.pad(m, ((0, h - m.shape[0]), (0, w - m.shape[1])), 'edge'); m = gaussian_filter(m, w / 900) > .5; f = im.astype('f8') / 255; l = gaussian_filter(f @ (.35, .45, .2), w / 700)
    Y, X = np.mgrid[0:h, 0:w]; x, y = (X / w - warp[0]) * 1.78, Y / h - warp[1]; a = np.arctan2(y, x); r = np.hypot(x, y); g = np.random.default_rng(n); k = 220; edge = np.sort(g.uniform(-np.pi, np.pi, k)); i = np.searchsorted(edge, a.ravel()).reshape(a.shape) % k; inner = g.uniform(.30, .95, k)[i]; on = g.uniform(size=k)[i] < .5; c = np.interp(a, edge, g.uniform(-1, 1, k)); ray = on & (r > inner + .10 * c)
    bg = np.where(ray[..., None], 0., 1.) * np.array([.96, .98, 1.]); s5 = gaussian_filter(f, (w / 200, w / 200, 0)); blue = s5[..., 2] > s5[..., 0]; col = np.where(blue[..., None], [.10, .42, .95], [.98, .10, .28]); l = gaussian_filter(f @ (.35, .45, .2), w / 330); hi, lo = np.ones_like(l), np.zeros_like(l)
    for q in (blue & m, ~blue & m):
        if q.sum() > 50: lo[q], hi[q] = np.percentile(l[q], (22, 78))
    dark = (f @ (.35, .45, .2)) < .10; l = np.where(dark, 0., l)
    fg = np.where((l > hi)[..., None], 1., np.where((l > lo)[..., None], col, .02)); rim = (gaussian_filter(m.astype('f4'), w / 260) > .06) & ~m; out = np.where(m[..., None], fg, np.where(rim[..., None], .0, bg))
    if n == 2: out = np.where(m[..., None], fg, 1 - np.where(rim[..., None], .0, bg))
    return (np.clip(gaussian_filter(out, (w / 2200, w / 2200, 0)), 0, 1) * 255).astype('u1')


class Scene:
    def __init__(s, t, h):
        s.t, s.h, s.n, s.parts, s.soft, s.rows = t, h, 0, [], [], dict(chunk=[], feather=[], tube=[], heart=[]); s.faceW = []; s.lights, s.puffs, s.orbs, s.lenses, s.faces, s.cracks = [], [], [], [], [], []
        s.U = dict(maxBounce=3, macroK=0., useCity=1, cityLight=.35, fogA=(.0011, 60., 0., 1.), fogB=(.40, .52, .66, 0.), pulse=(0., 0., 0., .8), gobo=(0, 0, 0, 0), deckA=(0, 0, 0, 0), deckB=(0, 0, 0, 0), beamA=(0, 0, 0, 0), beamB=(0, 0, 0, 0), beamC=(0, 0, 0, 0), eyeWet=0.)
        s.sky = dict(zenith=(.10, .26, .62), horizon=(.52, .68, .84), cloudLit=(1.25, 1.2, 1.12), cloudDark=(.42, .48, .58), glow=(.10, .12, .12), sunD=(.45, .62, .55, .02), sunCol=(1.6, 1.35, 1.), cover=.46, S=0.)
        s.look = dict(exposure=1., bloomK=.10, contrast=.25, saturation=1.05, vignette=.25, grain=.02, fade=1., chroma=0., frameN=0., impact=0., shadowTint=(1, 1, 1), lightTint=(1, 1, 1), flash=(0, 0, 0), warpC=(.5, .5), radial=0.)
        s.bc, s.bb, s.bk, s.bg, s.br = [np.zeros((8, 4)) for _ in range(4)] + [np.tile(np.eye(3), (8, 1, 1))]; s.bc[7, 3] = 1.5; s.stage = None; s.hp = np.zeros((16, 4))
    def both(s, f): return f(s.t), f(s.t + s.h)
    def sun(s, d, col, a=1., cone=.012): d = np.array(d, 'f8'); d /= np.linalg.norm(d); s.U['sunD'] = (*d, cone); s.U['sunC'] = (*col, a); s.sky['sunD'] = (*np.round(d, 3), cone); return s
    def cam(s, f):
        """f(t) -> eye, target, vertical fov in degrees[, aperture radius, focus distance, roll]"""
        out = []
        for q in s.both(f):
            e, a, fov, ap, foc, roll = (*q, 0., None, 0.)[:6] if len(q) == 3 else (*q, None, 0.)[:6] if len(q) == 4 else (*q, 0.)[:6]
            e, a = np.array(e, 'f8'), np.array(a, 'f8'); f_ = a - e; D = np.linalg.norm(f_); f_ /= D; r = np.cross(f_, (0, 1, 0)) if abs(f_[1]) < .999 else np.array([1., 0, 0]); r /= np.linalg.norm(r); u = np.cross(r, f_); r, u = r * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - r * np.sin(roll); out.append((e, r, u, f_, (np.tan(np.radians(fov) / 2), ap, foc or D)))
        for k, i in zip(('camE', 'camR', 'camU', 'camF', 'lensP'), range(5)): s.U[k] = np.array([out[0][i], out[1][i]], 'f4')
        s.eye = out[0]; return s
    def project(s, p):
        """pixel position 0..1 of a world point, for cards and checks"""
        e, r, u, f, l = s.eye; d = np.asarray(p, 'f8') - e; z = d @ f; return np.array([.5 + d @ r / z / l[0] * 9 / 32, .5 - d @ u / z / l[0] * .5]), z
    def light(s, p, r, col, k=1.): s.lights.append(np.r_[p, r, np.array(col, 'f8') * k, 0]); return s
    def puff(s, p, r, dens, seed=0., flat=1., dark=False): s.puffs.append(np.r_[p, r, dens, seed, -1. if dark else 0., flat]); return s
    def orb(s, p, r, kind, power, spin, tail=0., d=(1, 0, 0)): s.orbs.append(np.r_[p, r, kind, power, spin, tail, d, 0]); return s
    def lens(s, p, r, kind, k): s.lenses.append(np.r_[p, r, kind, k, 0, 0]); return s
    def beam(s, a, ra, b, rb, col, k): s.U.update(beamA=(*a, ra), beamB=(*b, rb), beamC=(*col, k)); return s
    def add(s, V, m): s.parts.append((V, m)); return s
    def actor(s, f, cell=.0145):
        """a soft character: skin + everything it wears"""
        a, b = s.both(f)
        if a.hide or b.hide: return a
        i = s.n; s.n += 1; s.soft.append((Body(i, [a.blobs, b.blobs], [a.F, b.F], arms=(a.arms, b.arms), mouth=(a.mouths(), b.mouths()), skin=a.skin), cell, i))
        s.bc[i] = *a.col, a.size; s.bb[i] = a.fid, a.totem, a.wet, 0; s.bk[i] = 0, 0, 0, a.mix; s.hp[i * 2:i * 2 + 2] = 0
        for j, (p, h) in enumerate(a.arms[:2] if a.fid == 3 else ()): s.hp[i * 2 + j] = *p[4, :3], h[0]
        s.bg[i] = *a.glow, a.energy; s.br[i] = a.F.R.T
        for q in a.allfaces(): s.faces.append(np.r_[q['at'], q['k'], q['yaw'], q['eyes'], q['smile'], q['blush'], q['mouth'][0], q['mouth'][1], i, q['look'], max(q['mouth'][2], 1e-3), a.lipz(q), *a.style])
        for w in a.wear:
            name, g, *extra = w; parts = extra[0] if extra else wardrobe(name)
            if g is None or (not callable(g) and g >= 1): parts = merged(parts) if not extra else parts; g = None
            elif not callable(g): k = g; g = lambda p, i_, k=k: k
            s.parts += dress(parts, (a.F, b.F), i, (a.sway, b.sway), g)
        a.id = i
        for q in a.allfaces(): y = q['yaw']; s.faceW.append(np.r_[a.world(np.asarray(q['at'], 'f8') + V3(.42 * np.sin(y), -.04, .42 * np.cos(y))), .46 * a.size])
        return a
    def prop(s, parts, f, body=0):
        """rigid object: f(t) -> 3x3 matrix, position, scale"""
        (M0, t0, k0), (M1, t1, k1) = s.both(f); out = []; ms = []
        for p in merged(parts): out.append(np.concatenate([p.P @ (M0 * k0).T + t0, p.P @ (M1 * k1).T + t1, p.N @ np.asarray(M0).T, p.Q], 1)); ms.append(np.full(len(p.P) // 3, p.mat + body * 100))
        s.parts.append((np.concatenate(out), np.concatenate(ms))); return s
    def chunks(s, f, shape, seed, fy, fz, mat, size):
        """f(t) -> positions (n,3), quaternions (n,4)"""
        (p, q), (p1, q1) = s.both(f); n = len(p); z = np.broadcast_to(size, (n,))[:, None]; s.rows['chunk'].append((np.concatenate([p, z, p1, z, q, q1, np.stack([np.broadcast_to(x, (n,)) for x in (shape, seed, fy, fz)], 1)], 1), mat)); return s
    def hearts(s, f, kind, seed, mat, size):
        (p, q), (p1, q1) = s.both(f); n = len(p); z = np.broadcast_to(size, (n,))[:, None]; s.rows['heart'].append((np.concatenate([p, z, p1, z, q, q1, np.stack([np.broadcast_to(kind, (n,)), np.broadcast_to(seed, (n,))], 1)], 1), mat)); return s
    def lines(s, P0, P1, r, col, mat=64):
        """P0, P1: (n, m, 3) polylines at both shutter ends"""
        P0, P1 = np.asarray(P0, 'f8'), np.asarray(P1, 'f8'); n, m, _ = P0.shape; r = np.broadcast_to(r, (n, m))[..., None]; c = np.broadcast_to(col, (n, m, 3)); R = np.concatenate([P0, r, P1, r, c], -1); s.rows['tube'].append((np.stack([R[:, :-1], R[:, 1:]], 2).reshape(-1, 11), mat)); return s
    def feathers(s, f, mat=58, body=0):
        """f(t) -> rows of actors.wings in world space"""
        a, b = s.both(f); s.rows['feather'].append((np.concatenate([a[:, :4], b[:, :4], a[:, 4:7], b[:, 4:7], a[:, 7:10], b[:, 7:10], a[:, 10:14]], 1), mat)); return s
    def uniforms(s):
        def pad(L, n, w): a = np.zeros((n, w)); L = np.array(L[:n]).reshape(-1, w); a[:len(L)] = L; return a
        s.lights = sorted(s.lights, key=lambda l: -max(l[4:7]))[:48]
        li, pu, ob, le, fa, cr = pad(s.lights, 48, 8), pad(s.puffs, 40, 8), pad(s.orbs, 4, 12), pad(s.lenses, 4, 8), pad(s.faces, 12, 16), pad(s.cracks, 4, 4); k = min
        return dict(s.U, clock_=s.t, S=s.t, nLight=k(len(s.lights), 48), lightP=li[:, :4], lightC=li[:, 4:], nPuff=k(len(s.puffs), 40), puffP=pu[:, :4], puffQ=pu[:, 4:], nOrb=len(s.orbs), orbP=ob[:, :4], orbQ=ob[:, 4:8], orbD=ob[:, 8:], nLens=len(s.lenses), lensA=le[:, :4], lensB=le[:, 4:], nFace=len(s.faces), faceA=fa[:, :4], faceB=fa[:, 4:8], faceC=fa[:, 8:12], faceD=fa[:, 12:], crack=cr, bodyCol=s.bc, bodyB=s.bb, bodyC=s.bk, handP=s.hp, bodyGlow=s.bg, bodyR=np.transpose(s.br, (0, 2, 1)).transpose(0, 2, 1))
    def clear(s, r, big=.075, face=.10):
        """keeps flying pieces from filling the lens or covering a face: those that would are drawn smaller"""
        r = np.array(r); e, R, U, F, l = s.eye; d = r[:, :3] - e; z = np.maximum(d @ F, 1e-4); ang = r[:, 3] / (z * l[0]); k = np.minimum(1, big / np.maximum(ang, 1e-6)); x, y = d @ R / z, d @ U / z
        for f in s.faceW:
            q = f[:3] - e; fz = q @ F
            if fz <= 0: continue
            rr = f[3] / fz; g = np.hypot(x - q @ R / fz, y - q @ U / fz) / rr; k *= 1 - (1 - face) * (z < fz) * np.clip((1.25 - g) / .45, 0, 1)
        r[:, 3] *= k; r[:, 7] *= k; return r
    def render(s, R, spp, frame=0, denoise=True, clock=None):
        import time; T = [time.time()]; P = list(s.parts)
        for b, cell, i in s.soft: P.append((R.body(b, cell), 30. + 100 * i))
        for k, L in s.rows.items():
            for r, m in L: r = s.clear(r) if k in ('chunk', 'heart') else r; r = r[r[:, 3] > 0] if k != 'tube' else r; P.append((R.grow(k, r), m)) if len(r) else 0
        P = [(np.array(v), m) for v, m in P if len(v)]; T.append(time.time()); s.tris = R.set_rich(4, P); T.append(time.time()); c = R.render(dict(s.uniforms(), frameId=frame), s.sky, spp, denoise); T.append(time.time()); k = int(s.look.get('impact', 0)); im = R.finish(c, dict(s.look, impact=0., frameN=float(frame))); im = impact(im, R.mask, s.eye, k) if k else im; T.append(time.time())
        if clock is not None: clock.append(np.diff(T))
        s.hdr = c; return im


# ---- ground of the avenue: a fine grid that can be dented, torn and strewn with rubble -------------------------------
def fbm(x, z, s=0.): return (np.sin(x * 1.7 + s) * np.cos(z * 2.1 + s * 1.3) + .5 * np.sin(x * 4.1 + z * 2.7 + s) + .25 * np.sin(x * 9.3 - z * 7.7 + s * 2)) / 1.75
def street(craters=(), grooves=(), x0=-72, x1=72, seed=0, fine=.16, focus=0.):
    """craters: (x, z, radius, depth, rim) grooves: (xa, xb, z, half width, depth). Vertices carry the damage in q.x"""
    u = np.linspace(-1, 1, 620); xs = focus + np.sign(u) * (np.abs(u) * 26 + 46 * np.abs(u) ** 5); xs = np.clip(xs, x0, x1); xs[0], xs[-1] = x0, x1; zs = np.linspace(-8, 8, 128); X, Z = np.meshgrid(xs, zs, indexing='ij'); Y = np.zeros_like(X); D = np.zeros_like(X) + .10
    for x, z, r, d, rim in craters:
        q = np.hypot(X - x, Z - z) / r * (1 + .16 * fbm(X * 1.3, Z * 1.3, x + seed)); a = np.arctan2(Z - z, X - x); sl = np.floor(q * 3.2 + .6 * np.sin(a * 5 + seed)); Y += -d * np.exp(-(q * 1.55) ** 4) + rim * np.exp(-((q - 1.02) * 4.2) ** 2) * (.45 + .55 * np.sin(a * 11 + sl * 2.4 + seed)) + (.05 * d) * fbm(X * 5, Z * 5, 2.) * (q < 1.1); D = np.maximum(D, 1.6 * np.exp(-(q * .92) ** 4) + .95 * np.exp(-(q * .52) ** 2))
    for xa, xb, z, w, d in grooves:
        if abs(xb - xa) < .1: continue
        lo, hi = min(xa, xb), max(xa, xb); e = np.clip(np.minimum(X - lo, hi - X) / 1.2, 0, 1); q = np.abs(Z - z + .25 * fbm(X * .5, X * .3)) / w; Y += e * (-d * np.exp(-(q * 1.4) ** 4) + .45 * d * np.exp(-((q - 1.15) * 4) ** 2) * (.6 + .6 * fbm(X * 3, Z * 3))); D = np.maximum(D, e * (1.5 * np.exp(-(q * .9) ** 4) + .8 * np.exp(-(q * .45) ** 2)))
    P = np.stack([X, Y, Z], -1); N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; N *= np.sign(N[..., 1:2]); N[np.abs(N).sum(-1) < .5] = 0, 1, 0; Q = np.stack([D, X * 0, X * 0], -1); f = lambda g: quads(g[:, ::-1]).reshape(-1, 3); return np.concatenate([f(P), f(P), f(N), f(Q)], 1).astype('f4'), 4.


def heightat(craters, x, z):
    y = 0.
    for cx, cz, r, d, rim in craters: q = np.hypot(x - cx, z - cz) / r; y = y - d * np.exp(-(q * 1.55) ** 4)
    return y


def solid(P, mat, seed=None):
    """plain flat shaded triangles for the stage"""
    P = np.asarray(P, 'f8').reshape(-1, 3, 3); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; p = P.reshape(-1, 3); m = np.broadcast_to(np.asarray(mat, 'f8'), (len(P),)) + (0 if seed is None else np.clip(seed, 0, .99)); return np.concatenate([p, p, np.repeat(n, 3, 0), p], 1).astype('f4'), m
