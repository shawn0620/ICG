"""Meshes modelled as distance fields: the clenched fist and the rubber hose its arm is bent from."""
import numpy as np


def _capsule(p, a, b, ra, rb=None):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4')
    ab = b - a
    h = np.clip(((p - a) @ ab) / (ab @ ab), 0., 1.)
    return np.linalg.norm(p - a - h[..., None] * ab, axis=-1) - (ra if rb is None else ra + (rb - ra) * h)


def _box(p, centre, half, round_):
    q = np.abs(p - np.asarray(centre, 'f4')) - np.asarray(half, 'f4') + round_
    return np.linalg.norm(np.maximum(q, 0.), axis=-1) + np.minimum(q.max(-1), 0.) - round_


def _blend(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0., 1.)
    return b + (a - b) * h - k * h * (1. - h)


def _fist_field(p):
    """Knuckles point along +y, the fingers fold down over the palm on +z, the thumb wraps across them."""
    body = _box(p, (.02, -.03, -.02), (.40, .33, .22), .15)
    body = _blend(body, _capsule(p, (0, -.24, -.02), (0, -.52, -.02), .27, .24), .10)
    fingers = None
    for i in range(4):
        x = (i - 1.5) * .205
        drop = .035 * (i - 1.5) ** 2                              # the knuckles sit on an arc
        r = .112 - .008 * abs(i - 1.2)
        knuckle = (x, .36 - drop, -.11)
        joint = (x, .42 - drop, .16)
        nail = (x * .96, .17 - drop * .6, .27)
        f = _capsule(p, (x * .8, .02, -.14), knuckle, r * 1.02)
        f = _blend(f, _capsule(p, knuckle, joint, r, r * .96), .035)
        f = _blend(f, _capsule(p, joint, nail, r * .96, r * .86), .035)
        f = _blend(f, _capsule(p, nail, (x * .9, .02, .17), r * .84, r * .7), .03)
        fingers = f if fingers is None else _blend(fingers, f, .016)      # small: creases stay between them
    hand = _blend(body, fingers, .06)
    thumb = _blend(_capsule(p, (-.37, -.17, .02), (-.34, .05, .27), .155, .125),
                   _capsule(p, (-.34, .05, .27), (.06, .075, .385), .125, .09), .05)
    return _blend(hand, thumb, .045)


def _surface_nets(field, lo, hi, cell):
    n = np.ceil((np.asarray(hi) - lo) / cell).astype(int) + 1
    axes = [(lo[k] + np.arange(n[k]) * cell).astype('f4') for k in range(3)]
    pts = np.stack(np.meshgrid(*axes, indexing='ij'), -1)
    f = field(pts)
    cells = tuple(n - 1)
    acc = np.zeros(cells + (3,)); cnt = np.zeros(cells)
    quads = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        low = [slice(None)] * 3; high = [slice(None)] * 3
        low[a] = slice(0, -1); high[a] = slice(1, None)
        f0, f1 = f[tuple(low)], f[tuple(high)]
        at = np.argwhere((f0 < 0) != (f1 < 0))
        u = f0[tuple(at.T)]; u = u / (u - f1[tuple(at.T)])
        p = pts[tuple(at.T)].astype('f8'); p[:, a] += u * cell
        for db in (0, -1):                                        # the four cells around this edge
            for dc in (0, -1):
                i = at.copy(); i[:, b] += db; i[:, c] += dc
                ok = np.all((i >= 0) & (i < np.array(cells)), 1)
                np.add.at(acc, tuple(i[ok].T), p[ok]); np.add.at(cnt, tuple(i[ok].T), 1)
        inner = (at[:, b] > 0) & (at[:, b] < n[b] - 1) & (at[:, c] > 0) & (at[:, c] < n[c] - 1)
        quads.append((at[inner], a, b, c, f0[tuple(at[inner].T)] < 0))
    used = cnt > 0
    number = -np.ones(cells, int); number[used] = np.arange(used.sum())
    verts = acc[used] / cnt[used][:, None]
    idx = []
    for at, a, b, c, out in quads:
        def cell_at(db, dc):
            i = at.copy(); i[:, b] += db; i[:, c] += dc
            return number[tuple(i.T)]
        q = np.stack([cell_at(-1, -1), cell_at(0, -1), cell_at(0, 0), cell_at(-1, 0)], 1)
        q = np.where(out[:, None], q, q[:, ::-1])
        idx.append(q[:, (0, 1, 2, 0, 2, 3)].reshape(-1))
    e = cell * .5
    normals = np.stack([field((verts + d).astype('f4')) - field((verts - d).astype('f4'))
                        for d in np.eye(3) * e], 1)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    return np.hstack([verts, normals]).astype('f4'), np.concatenate(idx).astype('i4')


def fist_mesh():
    return _surface_nets(_fist_field, np.array((-.66, -.84, -.42)), np.array((.62, .66, .60)), .018)


def hose_mesh(along=72, around=28):
    """A grid the vertex shader bends along a curve: x runs 0..1 along it, y and z go round."""
    u, a = np.meshgrid(np.linspace(0, 1, along + 1), np.linspace(0, 2 * np.pi, around + 1), indexing='ij')
    p = np.stack([u, np.cos(a), np.sin(a)], -1)
    n = np.zeros_like(p); n[..., 1] = 1.
    k = (np.arange(along)[:, None] * (around + 1) + np.arange(around)).reshape(-1, 1)
    idx = k + np.array((0, around + 1, 1, 1, around + 1, around + 2))
    return np.concatenate([p, n], -1).astype('f4').reshape(-1, 6), idx.astype('i4').reshape(-1)


def _faces(tris, centre_of):
    """Flat shaded triangles, each normal turned away from the middle of the part it belongs to."""
    verts = []
    for tri in tris:
        p = [np.asarray(q, 'f8') for q in tri]
        n = np.cross(p[1] - p[0], p[2] - p[0]); length = np.linalg.norm(n)
        if length < 1e-10:
            continue
        n /= length
        mid = sum(p) / 3
        if np.dot(n, mid - centre_of(mid)) < 0:
            n = -n
        verts.extend((*q, *n) for q in p)
    return np.array(verts, 'f4'), np.arange(len(verts), dtype='i4')


def _loft(rings):
    tris = []
    for a, b in zip(rings[:-1], rings[1:]):
        m = len(a)
        for k in range(m):
            tris += [(a[k], a[(k + 1) % m], b[(k + 1) % m]), (a[k], b[(k + 1) % m], b[k])]
    return tris


def sword_blade_mesh():
    """A double edged long sword: flat diamond section with a fuller down the middle and a spear point. y from -1 to 1."""
    rings = []
    for u in np.concatenate([np.linspace(0, .84, 30), np.linspace(.84, 1, 12)[1:]]):
        tip = max(0., (u - .84) / .16)
        w = (1. - .12 * u) * (1. - tip ** 1.7) + .012
        t = (1. - .35 * u) * (1. - .8 * tip)
        fuller = .55 if .03 < u < .72 else 1.0          # the groove that lightens the blade
        y = 2 * u - 1
        rings.append([(w, y, 0.), (w * .55, y, .78 * t), (w * .22, y, t), (0., y, t * fuller),
                      (-w * .22, y, t), (-w * .55, y, .78 * t), (-w, y, 0.), (-w * .55, y, -.78 * t),
                      (-w * .22, y, -t), (0., y, -t * fuller), (w * .22, y, -t), (w * .55, y, -.78 * t)])
    return _faces(_loft(rings), lambda m: np.array((0., m[1], 0.)))


def sword_guard_mesh():
    """A winged cross guard: thick at the middle, sweeping up to two points. x from -1 to 1."""
    rings = []
    for u in np.linspace(-1, 1, 97):
        a = abs(u)
        half = .50 * (1 - a) ** .8 + .13 * (1 - a * a) + .035 + .10 * np.exp(-((a - .82) / .09) ** 2)
        deep = .85 * (1 - a) ** .7 + .18 * (1 - a * a) + .06
        lift = .62 * a ** 2.6
        rings.append([(u, lift + half, 0.), (u, lift + half * .45, deep), (u, lift - half * .45, deep),
                      (u, lift - half, 0.), (u, lift - half * .45, -deep), (u, lift + half * .45, -deep)])
    # Six bevelled sides with hard edges between them, each shaded smoothly along its length so that
    # a close-up shows no steps.
    pts = np.array(rings, 'f8')
    n, m = pts.shape[:2]
    along = np.gradient(pts, axis=0)
    core = np.stack([pts[:, 0, 0], .62 * np.abs(pts[:, 0, 0]) ** 2.6, np.zeros(n)], axis=1)
    verts, idx = [], []
    for k in range(m):
        a, b = pts[:, k], pts[:, (k + 1) % m]
        normals = []
        for corner, tangent in ((a, along[:, k]), (b, along[:, (k + 1) % m])):
            nr = np.cross(b - a, tangent)
            nr /= np.maximum(np.linalg.norm(nr, axis=1)[:, None], 1e-12)
            nr[np.sum(nr * ((a + b) * .5 - core), axis=1) < 0] *= -1
            normals.append(nr)
        base = len(verts)
        for i in range(n):
            verts.append((*a[i], *normals[0][i])); verts.append((*b[i], *normals[1][i]))
        for i in range(n - 1):
            p = base + 2 * i
            idx += [p, p + 1, p + 3, p, p + 3, p + 2]
    return np.array(verts, 'f4'), np.array(idx, 'i4')


def _smooth(rings):
    """Quads between successive rings with normals averaged at every shared point, so it shades round."""
    pts = np.array(rings, 'f8')
    n, m = pts.shape[:2]
    along = np.gradient(pts, axis=0)
    around = np.roll(pts, -1, axis=1) - np.roll(pts, 1, axis=1)
    normal = np.cross(around, along)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
    out = pts.copy(); out[..., 1] = 0.
    normal[np.sum(normal * out, axis=2) < 0] *= -1
    normal[0] = (0, -1, 0); normal[-1] = (0, 1, 0)
    idx = []
    for i in range(n - 1):
        for k in range(m):
            a, b, c, d = i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k
            idx += [a, b, c, a, c, d]
    return (np.concatenate([pts, normal], axis=2).reshape(-1, 6).astype('f4'), np.array(idx, 'i4'))


def sword_grip_mesh():
    """A waisted handle bound with two crossing cords, ending in a rounded pommel. y from -1 to 1."""
    profile = [(-1.0, .02), (-.995, .66), (-.975, .88), (-.93, .98), (-.86, 1.02), (-.73, 1.00), (-.70, .90), (-.66, .84)]
    bound = [(y, .80 + .18 * ((y - .155) / .775) ** 2) for y in np.linspace(-.62, .93, 110)]
    profile += bound + [(.945, 1.10), (.96, 1.16), (.99, 1.14), (1.0, .02)]
    seg = 64
    rings = []
    for y, r in profile:
        ring = []
        for k in range(seg):
            a = 2 * np.pi * k / seg
            q = r
            if -.62 <= y <= .93:                     # two flat cords crossing, leaving diamond shaped gaps
                q = r * (1. + .17 * max(abs(np.sin(y * 9. + a * 2.)), abs(np.sin(y * 9. - a * 2.))) ** .45 - .08)
            ring.append((q * np.cos(a), y, q * np.sin(a)))
        rings.append(ring)
    return _smooth(rings)


def tsuba_mesh():
    """A katana's hand guard: a four lobed disc with a raised rim and a sunk face. Thickness along y."""
    profile = [(-.55, .02), (-.55, .70), (-.30, .78), (-1.0, .86), (-.85, .98), (-.45, 1.02),
               (.45, 1.02), (.85, .98), (1.0, .86), (.30, .78), (.55, .70), (.55, .02)]
    seg = 56
    rings = []
    for y, r in profile:
        ring = []
        for k in range(seg):
            a = 2 * np.pi * k / seg
            q = r * (1 + .085 * np.cos(4 * a) * (r > .5))
            ring.append((q * np.cos(a), y, q * np.sin(a)))
        rings.append(ring)
    return _faces(_loft(rings), lambda m: np.array((m[0] * .9, 0., m[2] * .9)))
