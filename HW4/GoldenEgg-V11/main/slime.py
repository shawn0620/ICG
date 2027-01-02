"""Slime Duel. A self-contained OpenGL 3.3 film, Y up, characters look along local +Z."""

if __name__ == "__main__":
    from render import main

    main()
    raise SystemExit
from types import SimpleNamespace
import compat  # noqa: F401  (must come before any shader is compiled)
import realm
import numpy as np, moderngl as gl, imageio_ffmpeg as iof, subprocess, sys, os, argparse
from math import pi, cos, sin, atan2, sqrt, exp, radians, floor
import sculpt
from pathlib import Path
from PIL import Image

BASE = Path(__file__).resolve().parent
os.chdir(BASE)
Path("qa").mkdir(exist_ok=True)
V = lambda *p: np.array(p, dtype="f")
S = lambda *p: np.diag(p if len(p) == 3 else (p[0],) * 3).astype("f")
I = S(1.0)
O = V(0, 0, 0)

# Zenith. The last 5.61 s map onto the original V11 island take.
DRAFT = os.getenv("DUEL_DRAFT") == "1"


def output_time(t):
    return t


def X(t):
    c, s = cos(t), sin(t)
    return V([1, 0, 0], [0, c, -s], [0, s, c])


def Y(t):
    c, s = cos(t), sin(t)
    return V([c, 0, s], [0, 1, 0], [-s, 0, c])


def Z(t):
    c, s = cos(t), sin(t)
    return V([c, -s, 0], [s, c, 0], [0, 0, 1])


def unit(q):
    return q / max(np.linalg.norm(q), 1e-8)


def fit(q):
    y = unit(q)
    x = unit(np.cross(y, V(0, 0, 1) if abs(y[2]) < 0.95 else V(1, 0, 0)))
    return np.array([x, y, np.cross(x, y)]).T


def smooth(a, b, t):
    k = min(1, max(0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


def window(t, a, b, c, d):
    return smooth(a, b, t) * smooth(d, c, t)


def blend(a, b, f):
    return a + (b - a) * f


def cam(eye, at, lens, bank=0, ortho=0):
    back = unit(eye - at)
    right = unit(np.cross(V(0, 1, 0), back))
    m = np.eye(4, dtype="f")
    m[:3, :3] = Z(bank) @ np.array([right, np.cross(back, right), back])
    m[:3, 3] = -m[:3, :3] @ eye
    k = 1 / np.tan(radians(max(lens, 1) / 2))
    p = V([k * 0.5625, 0, 0, 0], [0, k, 0, 0], [0, 0, -1.002002, -0.14014], [0, 0, -1, 0])
    if ortho:
        p = np.diag([1 / ortho, 1 / ortho, -1 / 28, 1])
        p[2, 3] = -0.43
    return (p @ m).astype("f")


def spell_mesh(shape):
    # Indexed, curved, two-sided maple lamina or a closed, lens-section water blade.
    n, m = (384, 22) if shape == "maple" else (24, 128)
    if DRAFT:
        n, m = {
            "water": (104, 72),
            "jelly": (68, 42),
            "drop": (12, 8),
            "gem": (7, 5),
            "petal": (8, 6),
            "bead": (6, 4),
            "orb": (20, 14),
            "log": (6, 3),
            "thorn": (9, 4),
            "stone": (7, 5),
            "leaf": (6, 4),
            "bud": (14, 12),
        }.get(shape, (n, m))
    u, v = np.meshgrid(np.arange(n + 1) / n, np.arange(m + 1) / m)
    a = 2 * pi * u
    if shape == "maple":

        def radius(a):
            dr = np.abs((a + pi) % (2 * pi) - pi)
            r = 0.194 + 0.168 * np.cos(a)
            for theta, width, reach in [
                (0.0, 0.46, 1.11),
                (0.743, 0.441, 0.969),
                (1.513, 0.491, 0.745),
                (2.27, 0.435, 0.376),
            ]:
                f = np.maximum(0.0, 1.0 - abs(dr - theta) / width)
                r = np.maximum(r, reach * (0.234 + 0.627 * f**0.88 + 0.139 * f**6.3))
            return r * (1.0 + 0.027 * np.sin(41 * a) + 0.019 * np.cos(79 * a))

        r = radius(a) * (0.001 + v * 0.999)
        x = r * np.sin(a)
        z = -r * np.cos(a)
        y = (
            0.14 * x**2
            + 0.079 * z**2
            + 0.07 * x * z
            + 0.041 * np.cos(8 * a) * r
            + 0.012 * np.sin(22 * a) * r * r
        )
    else:
        x = 2.0 * v - 1.0
        f = np.maximum(0.0001, 1.0 - x * x)
        y = -0.53 * x * x + (0.092 * np.cos(a) - 0.065) * f**0.81
        z = 0.047 * np.sin(a) * f**0.744
    p = np.stack([x, y, z], axis=-1)
    dv, du = np.gradient(p, axis=(0, 1))
    du[:, 0] = du[:, -1] = 0.5 * (p[:, 1] - p[:, -2])
    normal = np.cross(du, dv)
    if shape == "maple":
        normal *= -1
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1.0e-9)
    idx = (np.arange(m)[:, None] * (n + 1) + np.arange(n)).reshape(-1, 1) + np.array(
        [0, 1, n + 1, 1, n + 2, n + 1]
    )
    return np.dstack([p, normal]).astype("f"), idx.astype("i")


def katana_mesh():
    # A curved, single-edged blade: spine, ridge line and edge, tapering into the point (kissaki).
    rows, verts = 48, []
    def section(s):
        w = 1.0 - 0.16 * s
        tip = max(0.0, (s - 0.87) / 0.13)
        edge = -w + 2.0 * w * np.sqrt(max(0.0, 1.0 - tip * tip))        # the edge sweeps up to the spine
        spine = -w
        ridge = spine + 0.42 * (edge - spine)
        bend = -1.6 * s * s                                             # sori
        thick = max(0.04, 1.0 - 0.75 * tip)
        y = 2.0 * s - 1.0
        return [(spine + bend, y, 0.65 * thick), (ridge + bend, y, thick), (edge + bend, y, 0.0),
                (ridge + bend, y, -thick), (spine + bend, y, -0.65 * thick)]
    stations = [section(s) for s in np.concatenate([np.linspace(0, 0.87, rows - 10), np.linspace(0.87, 1.0, 11)[1:]])]
    for a, b in zip(stations[:-1], stations[1:]):
        for k in range(5):
            quad = [np.array(a[k]), np.array(a[(k + 1) % 5]), np.array(b[(k + 1) % 5]), np.array(b[k])]
            for tri in ((0, 1, 2), (0, 2, 3)):
                p = [quad[i] for i in tri]
                n = np.cross(p[1] - p[0], p[2] - p[0])
                length = np.linalg.norm(n)
                if length < 1e-9:
                    continue
                n /= length
                mid = sum(p) / 3
                if np.dot(n, mid - np.array((-1.6 * ((mid[1] + 1) / 2) ** 2, mid[1], 0))) < 0:
                    n = -n
                verts.extend((*q, *n) for q in p)
    return np.array(verts, "f4"), np.arange(len(verts), dtype="i4")


def spire_mesh():
    # A weathered pillar of rock: stepped strata with a jagged outline, y in [-1, 1], flat shaded.
    rng = np.random.default_rng(12)
    rows, sides = 34, 13
    lump = rng.uniform(0.78, 1.16, (rows, sides))
    ledge = np.repeat(rng.uniform(0.80, 1.20, rows // 2), 2)          # strata that stick out in pairs
    pts = np.zeros((rows, sides, 3))
    for i in range(rows):
        s = i / (rows - 1)
        taper = (1.18 - 0.42 * s) * (1.0 if s < 0.95 else 0.55)
        for k in range(sides):
            a = 2 * np.pi * (k + 0.35 * rng.uniform(-1, 1)) / sides
            r = lump[i, k] * ledge[i] * taper
            pts[i, k] = (np.cos(a) * r, 2 * s - 1 + 0.02 * rng.uniform(-1, 1), np.sin(a) * r)
    verts = []
    def face(p):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= max(np.linalg.norm(n), 1e-9)
        mid = sum(p) / 3
        if np.dot(n, mid - np.array((0, mid[1] * 0.97, 0))) < 0:
            n = -n
        verts.extend((*q, *n) for q in p)
    for i in range(rows - 1):
        for k in range(sides):
            q = [pts[i, k], pts[i, (k + 1) % sides], pts[i + 1, (k + 1) % sides], pts[i + 1, k]]
            face([q[0], q[1], q[2]])
            face([q[0], q[2], q[3]])
    for k in range(sides):
        face([pts[-1, k], pts[-1, (k + 1) % sides], np.array((0.0, 1.06, 0.0))])
    return np.array(verts, "f4"), np.arange(len(verts), dtype="i4")


def plate_edge(u):
    """Lower and upper elevation of the armour shell at azimuth u (-1..1): a pointed lower lip, a gentle brow."""
    return -0.92 + 0.46 * np.abs(u) ** 1.3, 0.72 - 0.14 * u * u


def plate_mesh(border):
    """A curved, thick armour shell with a raised keel (or, with border=True, the round moulding along its edge)."""
    def point(u, v, r):
        lo, hi = plate_edge(u)
        th, ph = 1.2 * u, lo + (hi - lo) * (v + 1) * 0.5
        return np.stack([r * np.cos(ph) * np.sin(th), r * np.sin(ph), r * np.cos(ph) * np.cos(th)], -1)
    verts, idx = [], []
    def grid(p, flip=False):
        du, dv = np.gradient(p, axis=(0, 1))
        n = np.cross(du, dv)
        n /= np.maximum(1e-8, np.linalg.norm(n, axis=-1, keepdims=True))
        out = np.where(np.sum(n * p, -1, keepdims=True) < 0, -1.0, 1.0)
        n = n * out * (-1.0 if flip else 1.0)
        rows, cols = p.shape[:2]
        base = sum(len(a) for a in verts)
        verts.append(np.concatenate([p, n], -1).reshape(-1, 6))
        cell = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).reshape(-1, 1)
        idx.append(base + cell + np.array([0, cols, 1, 1, cols, cols + 1]))
    if not border:
        v, u = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 41))
        keel = 0.085 * np.maximum(0, 1 - np.abs(u) * 6) + 0.05 * np.maximum(0, 1 - np.abs(np.abs(u) - 0.56) * 14)
        grid(point(u, v, 1.0 + keel))
        grid(point(u, v, 0.9), True)
    else:
        a = np.linspace(-1, 1, 41)
        loop = [(x, -1) for x in a] + [(1, y) for y in a] + [(x, 1) for x in a[::-1]] + [(-1, y) for y in a[::-1]]
        uu, vv = np.array(loop).T
        centre = point(uu, vv, 0.98)
        tangent = np.gradient(centre, axis=0)
        tangent /= np.maximum(1e-8, np.linalg.norm(tangent, axis=1, keepdims=True))
        outward = centre / np.linalg.norm(centre, axis=1, keepdims=True)
        side = np.cross(tangent, outward)
        side /= np.maximum(1e-8, np.linalg.norm(side, axis=1, keepdims=True))
        ang = np.linspace(0, 2 * np.pi, 9)
        ring = centre[:, None] + 0.085 * (outward[:, None] * np.cos(ang)[None, :, None] + side[:, None] * np.sin(ang)[None, :, None])
        nrm = outward[:, None] * np.cos(ang)[None, :, None] + side[:, None] * np.sin(ang)[None, :, None]
        rows, cols = ring.shape[:2]
        verts.append(np.concatenate([ring, nrm], -1).reshape(-1, 6))
        cell = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).reshape(-1, 1)
        idx.append(cell + np.array([0, cols, 1, 1, cols, cols + 1]))
    return np.concatenate(verts).astype("f"), np.concatenate(idx).ravel().astype("i")


def rock_mesh(seed=5, levels=2):
    """A broken rock: a finely divided ball cut back by random fracture planes, then pitted."""
    t = (1 + 5 ** 0.5) / 2
    pts = [np.array(p, "f8") / np.linalg.norm(p) for p in
           ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
            (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
             (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
             (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    tris = [[pts[i] for i in f] for f in faces]
    for _ in range(levels):
        split = []
        for a, b, c in tris:
            ab, bc, ca = [(p + q) / np.linalg.norm(p + q) for p, q in ((a, b), (b, c), (c, a))]
            split += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        tris = split
    rng = np.random.default_rng(seed)
    p = np.array(tris).reshape(-1, 3)
    for _ in range(11):                                   # each cut leaves one flat broken face
        n = rng.normal(size=3); n /= np.linalg.norm(n)
        over = p @ n - rng.uniform(.52, .80)
        p = p - np.maximum(over, 0)[:, None] * n
    for freq, amp in ((3.1, .13), (7.3, .06)):            # pitting; a function of position, so no seams open
        wave = np.sin(p * freq + np.array((1.7, 4.2, 2.9))) * np.sin(p[:, [1, 2, 0]] * freq * 1.31 + .6)
        p = p * (1 + amp * wave.sum(1))[:, None]
    if levels > 2:                                        # a second round of chips and a gritty broken surface
        for _ in range(9):
            n = rng.normal(size=3); n /= np.linalg.norm(n)
            over = p @ n - rng.uniform(.72, .90)
            p = p - np.maximum(over, 0)[:, None] * n * .9
        for freq, amp in ((13.7, .035), (29.0, .018)):
            wave = np.sin(p * freq + np.array((.4, 2.2, 5.1))) * np.sin(p[:, [2, 0, 1]] * freq * .83 + 1.9)
            p = p * (1 + amp * wave.sum(1))[:, None]
    p *= 1.12
    q = p.reshape(-1, 3, 3)
    normal = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-8)
    normal *= np.where((normal * q.mean(1)).sum(1, keepdims=True) < 0, -1, 1)
    return (np.hstack([q.reshape(-1, 3), np.repeat(normal, 3, axis=0)]).astype("f"),
            np.arange(len(q) * 3, dtype="i"))


def torn_mesh(seed):
    """A panel ripped off a machine: thick sheet metal, crumpled, one corner curled back, with an uneven torn outline."""
    rng = np.random.default_rng(seed)
    v, u = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 15))
    u, v = u.copy(), v.copy()
    def tear(n):                     # a wandering line with one or two deep rips, never a row of even teeth
        line = np.interp(np.arange(n), np.linspace(0, n - 1, 4), rng.uniform(0, .22, 4)) + rng.uniform(0, .05, n)
        for at in rng.choice(np.arange(1, n - 1), 2, replace=False): line[at] += rng.uniform(.16, .40)
        return line
    u[0] += tear(11); u[-1] -= tear(11); v[:, 0] += tear(15); v[:, -1] -= tear(15)
    fold = rng.uniform(-.5, .5, 2)
    y = (.22 * u * u + .30 * np.abs(v - .30 * u - .1) - .24 + .22 * np.abs(u + .55 * v - fold[0]) - .10
         + .075 * np.sin(u * 5.3 + fold[1] * 9) * np.cos(v * 4.1 + u * 1.7) + .85 * np.maximum(u * .7 + v * .7 - .55, 0) ** 2)
    p = np.stack([u, y, v], -1)
    du, dv = np.gradient(p, axis=(0, 1))
    n = np.cross(dv, du)
    n /= np.maximum(1e-8, np.linalg.norm(n, axis=-1, keepdims=True))
    cell = (np.arange(14)[:, None] * 11 + np.arange(10)).reshape(-1, 1)
    top = cell + np.array([0, 1, 11, 11, 1, 12])
    low = p - n * .11
    verts = np.concatenate([np.concatenate([p, n], -1).reshape(-1, 6), np.concatenate([low, -n], -1).reshape(-1, 6)])
    idx = [top.ravel(), (top[:, [0, 2, 1, 3, 5, 4]] + 165).ravel()]
    rim = [j for j in range(11)] + [i * 11 + 10 for i in range(1, 15)] + [154 + j for j in range(9, -1, -1)] + [i * 11 for i in range(13, 0, -1)]
    edge = []
    for a, b in zip(rim, rim[1:] + rim[:1]):                 # the torn thickness, so no edge is paper thin
        pa, pb = verts[a, :3], verts[b, :3]; la, lb = verts[a + 165, :3], verts[b + 165, :3]
        out = np.cross(pb - pa, la - pa); out /= max(1e-8, np.linalg.norm(out))
        if out @ (pa + pb) < 0: out = -out
        base = len(verts) + len(edge)
        edge += [(*q, *out) for q in (pa, pb, lb, la)]
        idx.append(np.array([base, base + 1, base + 2, base, base + 2, base + 3]))
    return np.concatenate([verts, np.array(edge)]).astype("f"), np.concatenate(idx).astype("i")


def geometry(shape):
    if shape in ("torn", "torn2"):
        return torn_mesh(3 if shape == "torn" else 11)
    if shape == "fist":
        return sculpt.fist_mesh()
    if shape == "tsuba":
        return sculpt.tsuba_mesh()
    if shape in ("swordblade", "swordguard", "swordgrip"):
        return {"swordblade": sculpt.sword_blade_mesh, "swordguard": sculpt.sword_guard_mesh,
                "swordgrip": sculpt.sword_grip_mesh}[shape]()
    if shape == "hose":
        return sculpt.hose_mesh()
    if shape == "stone":
        return rock_mesh(5, 3)
    if shape in ("splinter", "crag"):
        return spall_mesh(shape == "crag")
    if shape in ("plate", "moulding"):
        return plate_mesh(shape == "moulding")
    if shape == "spire":
        return spire_mesh()
    if shape == "katana":
        return katana_mesh()
    if shape == "windfin":
        # Twisted crescent with double bevel, swept around the core in combat.py.
        v, u = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 45))
        w = 0.34 * (1 - u) ** 0.9 * (0.72 + 0.28 * np.minimum(u * 7, 1)) + 0.002      # broad at the root, a needle tip
        a = 0.32 + 1.61 * u
        b = -0.12 + 0.91 * u**2 - 0.31 * u
        p = np.stack([a, b + w * v, 0.103 * np.sin(4 * u) + 0.19 * w * (1 - v * v) + 0.31 * u * v * w], -1)
        du, dv = np.gradient(p, axis=(0, 1))
        normals = np.cross(du, dv)
        normals /= np.maximum(1.0e-8, np.linalg.norm(normals, axis=-1, keepdims=True))
        idx = (np.arange(44)[:, None] * 11 + np.arange(10)).reshape(-1, 1) + np.array(
            [0, 11, 1, 1, 11, 12]
        )
        return np.dstack([p, normals]).astype("f"), idx.astype("i")

    if shape in ("box", "cyl"):
        verts, idx = [], []
        def face(pts, ns):
            base = len(verts)
            verts.extend([(*p, *n) for p, n in zip(pts, ns)])
            for k in range(1, len(pts) - 1): idx.extend((base, base + k, base + k + 1))
        if shape == "box":
            for ax in range(3):
                for s in (-1, 1):
                    n = np.zeros(3); n[ax] = s
                    a, b = np.zeros(3), np.zeros(3); a[(ax + 1) % 3] = 1; b[(ax + 2) % 3] = s
                    face([n - a - b, n + a - b, n + a + b, n - a + b], [n] * 4)
        else:
            m = 40
            ring_ = [(np.cos(2 * pi * k / m), np.sin(2 * pi * k / m)) for k in range(m + 1)]
            for (c0, s0), (c1, s1) in zip(ring_[:-1], ring_[1:]):
                face([(c0, -1, s0), (c0, 1, s0), (c1, 1, s1), (c1, -1, s1)], [(c0, 0, s0), (c0, 0, s0), (c1, 0, s1), (c1, 0, s1)])
                for y in (-1, 1):
                    face([(0, y, 0), (c0, y, s0), (c1, y, s1)] if y < 0 else [(0, y, 0), (c1, y, s1), (c0, y, s0)], [(0, y, 0)] * 3)
        return np.array(verts, "f4"), np.array(idx, "i4")
    if shape in ("bore", "spine"):
        # Orthogonal periodic coordinates, decoded by the shared vertex shader.
        n, m = (192, 64) if shape == "bore" else (52, 48)
        u, v = np.meshgrid(np.arange(n + 1) * 2 * pi / n, np.arange(m + 1))
        if shape == "bore":
            p = np.stack([np.cos(u), np.sin(u), 2 * pi * v / m], -1)
        else:
            p = np.stack([v, np.cos(u), np.sin(u)], -1)
        normals = np.zeros_like(p)
        normals[:, :, 1] = 1.0
        idx = (np.arange(m)[:, None] * (n + 1) + np.arange(n)).reshape(-1, 1) + np.array(
            [0, n + 1, 1, 1, n + 1, n + 2]
        )
        return np.dstack([p, normals]).astype("f"), idx.astype("i")
    if shape in ("maple", "sickle"):
        return spell_mesh(shape)
    # Rings and surface patches are indexed. Slimes use a fuller, flatter base.
    if shape == "halo":
        u, v = np.meshgrid(np.arange(97) / 96 * 2 * pi, np.arange(9) / 8 * 2 * pi)
        brush = 0.10 + 1.30 * (0.5 + 0.5 * np.cos(u - 2.2)) ** 2.2 + 0.45 * (0.5 + 0.5 * np.cos(2 * u + 1.0)) ** 5
        ring = 1.0 + 0.012 * brush * np.cos(v)
        verts = np.stack(
            [
                np.cos(u) * ring,
                np.sin(u) * ring,
                0.012 * brush * np.sin(v),
                np.cos(u) * np.cos(v),
                np.sin(u) * np.cos(v),
                np.sin(v),
            ],
            -1,
        )
        idx = (np.arange(8)[:, None] * 97 + np.arange(96)).reshape(-1, 1) + np.array([0, 1, 97, 1, 98, 97])
        return verts.astype("f"), idx.astype("i")
    n, m = {
        "comet": (54, 34),
        "jelly": (100, 72),
        "drop": (24, 16),
        "bud": (32, 24),
        "head": (96, 64),
        "orb": (72, 44),
        "gem": (14, 10),
        "bead": (10, 7),
        "fine": (54, 40),
        "star": (110, 28),
        "leaf": (16, 12),
        "thorn": (20, 9),
        "stone": (12, 8),
        "shard": (6, 3),
        "crown": (192, 16),
        "geyser": (144, 84),
        "water": (368, 256),
        "petal": (26, 18),
        "log": (17, 5),
    }[shape]
    if DRAFT:
        n, m = {
            "water": (104, 72),
            "jelly": (68, 42),
            "drop": (12, 8),
            "gem": (7, 5),
            "petal": (8, 6),
            "bead": (6, 4),
            "orb": (20, 14),
            "log": (6, 3),
            "thorn": (9, 4),
            "stone": (7, 5),
            "leaf": (6, 4),
            "bud": (14, 12),
        }.get(shape, (n, m))
    u, v = np.meshgrid(np.arange(n + 1) / n, np.arange(m + 1) / m)
    a = 2 * pi * u
    b = pi * (v - 0.5)
    sn = np.sin
    cs = np.cos
    x, y, z = cs(a) * cs(b), sn(b), sn(a) * cs(b)
    if shape == "jelly":
        a2 = 1.0 - 0.208 * y + 0.054 * cs(6 * a) * np.exp(-(((y + 0.64) / 0.254) ** 2))
        x *= a2
        z *= a2
        y = np.where(y < -0.42, -0.42 + 0.58 * np.tanh((y + 0.42) * 2.37), y)
    if shape == "comet":
        size = (
            1
            + 0.061 * sn(7 * x + 11 * y) * cs(10 * z - 7 * x)
            + 0.03 * sn(18 * x + 13 * z)
            + 0.045 * cs(19 * y - 11 * z)
        )
        x *= size
        y *= size
        z *= size
    if shape == "drop":
        x *= 0.88 - 0.47 * y
        z *= 0.88 - 0.47 * y
    if shape == "head":
        x *= 1 + 0.137 * np.exp(-(((y + 0.32) / 0.435) ** 2))
        z *= 1 + 0.062 * np.exp(-(((y + 0.22) / 0.45) ** 2))
    if shape == "bud":
        # Rounded, slightly recurved horn. A broad base blends into the forehead.
        x *= 1 - 0.32 * y
        z = z * (1 - 0.32 * y) - 0.51 * y * y
    if shape == "water":
        x, y, z = 2 * u - 1, v * 0, 2 * v - 1
    if shape == "geyser":
        curl = a - 3.26 * v - 0.41 * sn(6.0 * v)
        r = (
            0.724
            + 0.711 * (1 - v) ** 5
            + 0.163 * v**4
            + 0.194 * cs(6 * curl)
            + 0.072 * sn(13 * curl + 9 * v)
            + 0.096 * cs(3 * a + 21 * v)
        )
        r *= 1.0 - 0.982 * np.maximum(0, (v - 0.934) / 0.066) ** 2
        x, z = cs(a) * r - 0.423 * v * v, sn(a) * r
        y = v * (1 + 0.074 * v**4 * sn(9 * a + 0.718 * sn(6 * a)))
    if shape == "crown":
        # A continuous, irregular rim folds back onto the lake. Neighbours share vertices.
        lobes = (0.5 + 0.5 * cs(11 * a + 0.58 * sn(5 * a))) ** 1.72
        edge = 0.38 + 0.24 * lobes + 0.104 * sn(7 * a + 0.7) + 0.079 * cs(3 * a)
        r = 0.71 + 0.126 * v + 0.49 * v * v + 0.105 * sn(6 * a) * v
        x, z = cs(a) * r, sn(a) * r
        y = v * edge + 0.054 * sn(pi * v) * sn(5 * a)
    if shape == "star":
        r = (
            (0.82 + 0.21 * cs(a * 5 - pi * 0.5) - 0.037 * cs(a * 10 - pi))
            * (1 - 0.35 * sn(b) ** 2)
            * cs(b)
        )
        x, y, z = r * cs(a), r * sn(a), sn(b) * 0.44
    if shape in ["leaf", "petal"]:
        x *= 0.83 + 0.26 * y
        z = z * 0.17 + 0.31 * y * y + 0.17 * x * x
    if shape == "petal":                                  # a blossom petal: narrow at the stalk, notched at the tip
        x *= 1.14 * (0.26 + 0.74 * np.clip((y + 1.0) / 1.35, 0.0, 1.0) ** 0.75)
        y = y - 0.30 * np.exp(-((x / 0.27) ** 2)) * np.clip((y - 0.30) / 0.65, 0.0, 1.0)
    if shape == "thorn":
        x = cs(a) * (1 - v) ** 0.82
        z = sn(a) * (1 - v) ** 0.82
        y = 2 * v - 1
    if shape == "shard":
        r = np.array([0, 1, 0.8, 0])[:, None]
        x = cs(a) * r
        z = sn(a) * r
        y = 2 * v - 1
    if shape == "log":
        r = (1 + 0.08 * cs(7 * a) + 0.12 * cs(4 * a)) * (1 - v * 0.25)
        x = r * cs(a)
        z = r * sn(a)
        y = 2 * v - 1
    if shape == "stone":
        r = 1 + 0.14 * cs(a * 3) * cs(b) * sn(5 * b + a * 2)
        x *= r
        z *= r
        y *= r
    p = np.stack([x, y, z], axis=-1)
    dv, du = np.gradient(p, axis=(0, 1))
    if n > 2:
        du[:, 0] = du[:, -1] = 0.5 * (p[:, 1] - p[:, -2])
    normal = np.cross(dv, du)
    if shape not in ("thorn", "shard", "log", "water", "crown", "geyser"):
        normal[0] = p[0] - p[m // 2].mean(axis=0)
        normal[-1] = p[-1] - p[m // 2].mean(axis=0)
    if shape == "star":
        normal[1:-1] *= -1
    if shape == "thorn":
        normal[-1] = [0, 1, 0]
    if shape == "shard":
        normal[0] = [0, -1, 0]
        normal[-1] = [0, 1, 0]
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 0.000001)
    idx = (np.arange(m)[:, None] * (n + 1) + np.arange(n)).reshape(-1, 1) + np.array(
        [0, n + 1, 1, 1, n + 1, n + 2]
    )
    if shape in ("stone", "shard"):
        q = p.reshape(-1, 3)[idx.reshape(-1, 3)]
        normal = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 0.00001)
        return np.hstack([q.reshape(-1, 3), np.repeat(normal, 3, axis=0)]).astype("f"), np.arange(
            idx.size, dtype="i"
        )
    return np.dstack([p, normal]).astype("f"), idx.astype("i")


def spall_mesh(tall=False):
    """A wedge of broken stone, thinning towards one end; the tall one is a weathered crag with ledges."""
    v, idx = rock_mesh(31 if tall else 23, 3)
    p = v[:, :3].astype("f8")
    h = np.clip((p[:, 1] + 1.15) / 2.3, 0, 1)
    taper = 1 - (0.62 if tall else 0.70) * h ** 1.3
    swell = [taper * (1 + 0.22 * np.sin(p[:, 1] * 3.7 + 1.0)), taper * (1 + 0.20 * np.sin(p[:, 1] * 2.9 + 4.0))]
    if tall:
        ledge = 1 + 0.09 * np.tanh(5 * np.sin(p[:, 1] * 9.0 + np.sin(p[:, 0] * 2.0)))
        swell = [s_ * ledge for s_ in swell]
    p[:, 0] *= swell[0]
    p[:, 2] *= swell[1]
    q = p.reshape(-1, 3, 3)
    normal = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-8)
    normal *= np.where((normal * q.mean(1)).sum(1, keepdims=True) < 0, -1, 1)
    return np.hstack([p, np.repeat(normal, 3, axis=0)]).astype("f"), idx


pal = {}


def rgb(c):
    if c not in pal:
        pal[c] = tuple(i / 255 for i in bytes.fromhex(c))
    return pal[c]


class Scene:
    def __init__(self):
        self.parts = {}
        self.sparks = []
        self.fires = []
        self.lamps = []
        self.ribbons = []
        self.ripples = []
        self.shocks = []
        self.splashes = []
        self.steam = []              # cold white vapour: (centre, radius, fill)
        self.glint = np.zeros(3)     # discharge light falling on thrown water and vapour
        self.actors = []
        self.ghosts = []             # (opacity, parts): see-through afterimages
        self.mood = np.zeros((3, 4), "f")
        self.gaze = np.tile(V(0, 0, 1, 0), (3, 1))
        self.eclipse = 0.0

    def geom(self, shape, pos, size, c, tag=0, R=I):
        A = R * size
        self.parts.setdefault(shape, []).append((*A[:, 0], *A[:, 1], *A[:, 2], *pos, *rgb(c), tag))

    def ghost(self, alpha, draw):
        """Whatever draw() models goes into its own see-through layer."""
        kept, self.parts = self.parts, {}
        draw()
        self.ghosts.append((alpha, self.parts))
        self.parts = kept

    def ribbon(self, pts, sides, widths, c, alpha=1.0, seed=0.0, u=None):
        """A strip of sword light along pts; sides point to its sharp edge, widths are half widths."""
        u = np.linspace(0, 1, len(pts)) if u is None else u
        col = rgb(c)
        for i in range(len(pts) - 1):
            self.ribbons.append((*pts[i], *pts[i + 1], *sides[i], *sides[i + 1],
                                 widths[i], widths[i + 1], u[i], u[i + 1], *col, alpha, seed))

    def spark(self, p, size, c, power=1, mode=0, angle=0, ratio=1):
        self.sparks.append((*p, size, *rgb(c), power, mode, angle, ratio, 0.0, 0.0, 0.0, 0.0))

    def launch(self, p, v, age, size, c, power, kind=4):
        self.sparks.append((*p, size, *rgb(c), power, kind, 0.0, 1.0, *v, age))

    def ripple(self, p, age, strength):
        if -0.001 < age < 1.75:
            self.ripples.append((p[0], p[2], age, strength))


class Rig:
    def __init__(self, g, p=O, r=I):
        self.g = g
        self.p = p
        self.r = r

    def world(self, p):
        return self.p + self.r @ p

    def joint(self, p, R=I):
        return Rig(self.g, self.world(p), self.r @ R)

    def add(self, p, s, c, k=1, r=I, m="orb"):
        self.g.geom(m, self.world(p), s, c, k, self.r @ r)

    def span(self, a, b, w, c, k=1, m="gem", l=1.05):
        a, b = V(*a), V(*b)
        d = b - a
        self.add((a + b) * 0.5, (w, l * 0.5 * np.linalg.norm(d), w), c, k, fit(d), m)

    def chain(self, pts, width, c, k=1):
        for j, p in enumerate(pts):
            self.add(p, width[j], c, k, m="gem")
            if j:
                self.span(pts[j - 1], p, (width[j] + width[j - 1]) * 0.5, c, k, l=1.45)


VERT = """#version 330
in vec3 point,normal,col0,col1,col2,origin;
in vec4 tint;
out vec3 P,N,C,q,localView;
uniform vec3 eye;
flat out int k;
flat out vec4 cut;                        // the plane a sliced body is cut by (none: all zero)
uniform vec4 cutpl[16];
uniform float bore,playhead;
uniform vec4 spine[49];
uniform mat4 vp;
uniform float t;
uniform int worn;                  // 1: leave out what the slimes wear, 2: draw only that

uniform vec4 waves[4];
void main(){
    mat3 m=mat3(col0,col1,col2);
    k=int(tint.w+.5);
    float half_=tint.w-float(k);          // a part of a sliced body carries the number of its plane after the point
    bool on_body=k>=200;
    if(on_body)k-=200;
    cut=half_>.004?cutpl[int(half_*100.+.5)-1]:vec4(0.);
    q=point;
    P=m*q+origin;
    localView=(k>=40&&k<=42)?inverse(m)*(P-eye):vec3(.0,.0,-1.);
    N=normalize(transpose(inverse(m))*(normal+vec3(.0000001)));
    if(k==5)P.x+=.056*sin(origin.x*2.+origin.z+t*1.8)*(.5+q.y*.5);
    C=tint.rgb;
    if(k==12){
        if(playhead>2.39&&playhead<4.47){
            vec2 at=P.xz-spine[0].xz;
            float age=clamp(-at.x*.154,0.,1.);
            float wake=abs(at.y)-(.236+age*1.84);
            float force=exp(-age*2.2)*smoothstep(-.63,.716,-at.x)*(1.-smoothstep(.8,1.,age));
            force*=smoothstep(2.39,2.63,playhead)*(1.-smoothstep(4.217,4.47,playhead));
            P.y+=force*(.354*exp(-wake*wake*12.)-.171*exp(-at.y*at.y*1.72));
        }
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            float d=length(P.xz-w.xy)-w.z*2.8;
            P.y+=.074*w.w*exp(-4.*d*d-1.5*w.z)*sin(12.*d);
        }
    }
    if(k>=40&&k<=43){
        float f=pow(.5+.5*q.y,1.7);
        float w=sin(6.45*t+q.y*4.+float(k));
        P+=m*vec3(.046*w*f,.038*(1.-q.y*q.y)*sin(q.x*5.+t*6.)*f,.029*w*f);
    }
    if(k==99){
        // one unbroken length of rubber bent along a curve: origin, col0 and col1 give the curve, col2 its thickness
        float u=point.x,iu=1.-u;
        vec3 P0=origin,P1=origin+col0,P2=origin+col1;
        vec3 at=P0*iu*iu+P1*2.*u*iu+P2*u*u;
        vec3 along=normalize((P1-P0)*iu+(P2-P1)*u+vec3(1e-5));
        vec3 side=normalize(cross(along,vec3(.13,1.,.07)));
        vec3 over=cross(side,along);
        float r=mix(col2.x,col2.y,u)-col2.z*sin(u*3.14159);
        r*=1.+.04*sin(u*38.-t*46.)*smoothstep(.2,.4,u)*(1.-smoothstep(.75,.96,u));      // ripples running down the stretch
        float s=u*2.*length(P1-P0)-.24;                                                  // distance out from the skin
        float flare=.8*exp(-max(s,0.)/.16);                                             // the skin drawn out into the arm
        float slope=s>0.?-r*flare/.16:0.;
        r*=(1.+flare)*smoothstep(-.24,.34,s);                                            // inside it thins to nothing: no end to see
        vec3 out_=side*point.y+over*point.z;
        P=at+out_*r;
        N=normalize(out_-along*slope);
        N=normalize(mix(N,normalize(P1-P0),.75*exp(-max(s,0.)/.14)));                   // no bright lip round the mouth
        // the body's own colour where it leaves the skin, then the arm's red, deepening into the glove's
        C=mix(tint.rgb,vec3(1.,.29,.275),smoothstep(.10,.30,u));
        C=mix(C,vec3(.541,.063,.133),smoothstep(.25,.92,u));
        k=81;
        q=vec3(u,point.yz);
    }
    if(k==47){
        // A closed, variable inner-radius torus. The opening is also present
        // in the depth and reflection passes. The local Z axis runs down the bore.
        float ca=point.x,sa=point.y,u=point.z;
        float inner=.002+.523*bore;
        float radius=inner+(.5+.5*cos(u))*(1.-inner);
        float z=sin(u);
        float ripple=.018*sin(7.*atan(sa,ca)-7.*t)+.012*cos(11.*atan(sa,ca)+9.*t);
        float width=1.-.079*sa+(.5+.5*cos(u))*ripple;
        vec3 surface=vec3(ca*radius*width,sa*radius,z);
        P=origin+m*surface;
        vec3 normalRing=vec3(ca*cos(u)/width,sa*cos(u),sin(u)*.5*(1.-inner));
        N=normalize(transpose(inverse(m))*normalRing);
        q=vec3(surface.x*(1.+.598*bore),(surface.y-.735*bore)*(1.+1.391*bore),z);
    }
    if(k==71){
        int i=int(point.x+.5);
        vec4 node=spine[i];
        vec3 tangent=normalize(spine[max(i-1,0)].xyz-spine[min(i+1,48)].xyz);
        vec3 side=normalize(cross(tangent,vec3(0.,1.,0.)));
        vec3 up=cross(side,tangent);
        vec3 normalTube=point.y*up+point.z*side;
        float r=node.w*(1.+.035*sin(2.68*float(i)-5.12*t));
        P=node.xyz+r*normalTube;
        N=normalTube;
        q=vec3(point.x/48.,point.yz);
    }
    if(k==68){
        // A tapered, twisting discharge. The tail contracts without a flat cap.
        float h=.5+.5*q.y;
        float turn=8.9*h-22.4*t;
        vec2 curl=vec2(cos(turn),sin(turn));
        vec2 jet=q.xz*(.577+.365*h+.16*sin(25.*h-t*34.))+.371*curl*sin(3.14159*h);
        P=m*vec3(jet.x,q.y,jet.y)+origin;
    }
    if(k==24){
        P.y+=.056*sin(P.x*14.-t*27.+4.*P.z)*(.91+.76*q.x);
        P.z+=.059*cos(P.x*13.-t*25.+4.*P.y);
    }
    if(k==17)P.x+=.024*sin(t*3.+point.y*5.);
    gl_Position=vp*vec4(P,1);
    if((worn==1&&on_body)||(worn==2&&!on_body))gl_Position=vec4(2.,2.,2.,1.);
}
"""
FRAG = """#version 330
in vec3 P,N,C,q,localView;
uniform vec4 pockets[44];
flat in int k;
flat in vec4 cut;
uniform mat4 lightspace;
uniform vec3 eye,sun,magic,red,ice,source0,source1;
uniform vec4 press;
uniform vec4 waves[4];
uniform float t,shock,flare,blue,playhead;
uniform vec3 keyw,fxc;uniform vec4 fxl;uniform float air;
uniform int passid;
uniform vec2 resolution;
uniform sampler2D shadowTex,mirrorTex;
out vec4 pixel;
float hash(vec2 p){vec3 q=fract(p.xyx*vec3(.11369,.1031,.13787));q+=dot(q,q.yzx+19.19);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float occ(vec3 n){
    vec3 u=(lightspace*vec4(P+.012*n,1)).xyz*.5+.5;
    if(any(greaterThan(abs(u.xy-.5),vec2(.496))))return 1.;
    float r=0.;
    for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
        r+=smoothstep(-.0008,.0008,texture(shadowTex,u.xy+vec2(x,y)*.00072).r-u.z+.00051);
    return .35+r*(.65/9.);
}
float fall(vec3 pos){return 1./(.7+dot(pos-P,pos-P));}

// Coordinates are local to each deforming mesh. Mood contains blink, brow,
// mouth opening and smile, while gaze contains aim, pupil radius and charge.
uniform vec4 mood[3],gaze[3];
uniform float seen;                 // how near the purple sphere is, as mirrored in the red one's eyes
uniform sampler2D behind;
uniform sampler2D rockn;
// three-way projection of the rock normal map over one face (whiteout blend)
vec3 rockbend(vec3 p,vec3 n,float sc,float k,inout float cav){
    vec3 w=pow(abs(n),vec3(4.));w/=w.x+w.y+w.z;
    vec3 a=texture(rockn,p.zy*sc).xyz*2.-1.,b=texture(rockn,p.xz*sc+.37).xyz*2.-1.,c=texture(rockn,p.xy*sc+.71).xyz*2.-1.;
    cav+=a.z*w.x+b.z*w.y+c.z*w.z;
    a=vec3(a.xy*k+n.zy,abs(a.z)*n.x);b=vec3(b.xy*k+n.xz,abs(b.z)*n.y);c=vec3(c.xy*k+n.xy,abs(c.z)*n.z);
    return normalize(a.zyx*w.x+b.xzy*w.y+c.xyz*w.z);
}
uniform mat4 vp;
uniform float eclipsed;
uniform float veil;                 // above zero while a see-through afterimage is drawn
float disc(vec2 uv,float rad){return 1.-smoothstep(rad-.008,rad+.008,length(uv));}
float ellipse(vec2 dp,vec2 radius){
    float d=length(dp/radius);
    return 1.-smoothstep(.967,1.033,d);
}
float hairline(float d,float w){return 1.-smoothstep(w,w+.009,abs(d));}
float fb(vec2 p){return noise(p)*.58+noise(p*2.06+1.31)*.27+noise(p*4.2)*.15;}
// Two independently advected cloud banks behind the aerial duel. Intersect the
// camera ray with world-space layers so the cut stays registered during a dolly.
vec3 dividedSky(vec3 ray){
    vec2 tangent=vec2(.9,.43589), normal=vec2(-.43589,.9);
    float sec=playhead;
    vec3 sky=mix(vec3(.045,.068,.27),vec3(.17,.47,.78),(1.-smoothstep(-.4,.5,ray.y)));
    float dt=sec-21.293;
    vec2 uv=ray.xy*146.;
    vec2 cell=floor(uv);
    sky+=vec3(.74,.86,1.)*step(.962,hash(cell))*exp(-72.*dot(fract(uv)-.5,fract(uv)-.5));
    for(int layer=2;layer>=0;--layer){
        float L=float(layer), z=-7.5-3.2*L;
        vec2 world=eye.xy+ray.xy*((eye.z-z)/max(.15,-ray.z))-vec2(-16.582,10.162);
        float s=dot(world,tangent), h=dot(world,normal)+.16*z;
        float age=dt-.013*abs(s)-.035*L;
        float open=smoothstep(-.016,.37,age);
        float wake=exp(-abs(age)*18.);
        float gap=(1.42+.26*L+.22*cos(.57*s))*open+max(age,0.)*.52;
        float w=abs(h)-gap;
        vec2 drift=vec2(.51*s-1.3*dt+L*13.6,
                        .61*w+8.*sign(h)+4.63*L+.43*sec);
        vec2 curl=vec2(fb(drift*.57),fb(drift*.84+13.7));
        float body=fb(drift+curl*1.48);
        float detail=fb(3.27*drift+.58*curl);
        float cloud=body*.83+detail*.17;
        float contour=w+open*(cloud-.47)*1.17;
        float cover=mix(1.,smoothstep(-.09,.15,contour),smoothstep(.0,.055,age));
        float billow=smoothstep(.28,.75,cloud+.08*sin(h-.4*s));
        vec3 tint=mix(vec3(.285,.212,.46),vec3(1.,.635,.465),billow);
        tint+=vec3(.26,.22,.21)*smoothstep(.61,.817,cloud);
        float rim=exp(-2.53*abs(contour))*open;
        tint=mix(tint,vec3(.8,.93,1.),rim*.82);
        tint+=vec3(.37,.53,.71)*(rim*.54+wake*.55);
        sky=mix(sky,tint,cover*(layer==2?1.:.49+.48*billow));
        sky+=vec3(.21,.51,.78)*open*exp(-10.*abs(contour));
        sky+=vec3(.36,.91,1.3)*exp(-abs(h)*5.6)*wake;
    }
    return sky;
}
vec3 atmosphere(vec3 ray){
    vec2 uv=ray.xz/(.47+abs(ray.y));
    vec3 horizon=mix(vec3(1.,.65,.59),vec3(.985,.789,.61),smoothstep(-.79,.66,ray.x));
    vec3 base=mix(horizon,vec3(.46,.32,.65),smoothstep(-.035,.404,ray.y));
    base=mix(base,vec3(.044,.078,.285),smoothstep(.18,.78,ray.y));
    vec2 c=uv*4.+vec2(.014*t,.003*t);
    float patchy=fb(c+.53*noise(c*1.721));
    float cloud=smoothstep(.446,.72,patchy+.031*noise(c*16.));
    base=mix(base,mix(vec3(1.05,.81,.699),vec3(.65,.47,.72),smoothstep(.49,.78,patchy)),cloud*.87);
    float eclipse=eclipsed*smoothstep(-.1,.31,ray.y);
    if(playhead>9.41 && playhead<14.43 && ray.y>.018){
        vec2 pos=eye.xz+ray.xz*(max(1.2,15.766-eye.y)/ray.y)+vec2(16.245,3.99);
        float radius=length(pos);
        float theta=radius*.159-.937*playhead;
        vec2 curl=mat2(cos(theta),sin(theta),-sin(theta),cos(theta))*pos;
        float drift=fb(.371*curl+.061*playhead);
        float smoke=fb(.418*curl+drift*1.237);
        float outflow=smoothstep(10.22,11.37,playhead);
        float swell=radius-4.55*outflow-2.15*drift;
        float lip=exp(-abs(swell)*.379);
        vec3 cloudbank=mix(vec3(.112,.048,.19),vec3(.486,.163,.274),smoke);
        cloudbank+=vec3(1.788,.66,.16)*lip*(.31+drift);
        cloudbank+=vec3(.67,.227,.15)*smoothstep(.47,.83,smoke+.189*lip);
        float spread=smoothstep(9.41,10.263,playhead)*(1.-smoothstep(13.471,14.43,playhead));
        base=mix(base,cloudbank,spread*smoothstep(.029,.26,ray.y)*(1.-smoothstep(12.,77.,radius)));
        eclipse*=1.-.779*lip*spread;
    }
    base=mix(base,base*vec3(.33,.24,.44)+vec3(.17,.023,.08),eclipse);
    vec2 s=uv*51.;
    vec2 cell=floor(s);float f=hash(cell);
    vec2 d=fract(s)-.5;
    float star = 1.-smoothstep(.001,.024+.048*f,length(d));
    base+=vec3(.86,.89,1.)*star*step(.78,f)*(.75+.25*sin(t*3.+f*73.))*smoothstep(.05,.53,ray.y);
    float dusk=smoothstep(24.67,29.97,playhead);
    vec3 sunDir=normalize(mix(vec3(-.47,.314,-1.),vec3(-.305,.143,-1.),dusk));
    if(dusk>.001){
        vec3 evening=mix(vec3(1.38,.671,.264),vec3(.779,.243,.437),smoothstep(.0,.247,ray.y));
        evening=mix(evening,vec3(.201,.084,.415),smoothstep(.16,.42,ray.y));
        vec2 stream=vec2(uv.x*2.9,uv.y*19.5+.318*t);
        float glowBand=fb(stream+vec2(uv.y*2.,.114*sin(17.*uv.x)));
        base=mix(base,evening+vec3(.67,.394,.223)*smoothstep(.52,.8,glowBand),.847*dusk);
        base+=dusk*vec3(1.078,.363,.112)*exp(-5.81*length(ray-sunDir));
    }
    float r=distance(ray,sunDir);
    base+=vec3(1.2,.82,.52)*(.28*exp(-6.*r)+.85*(1.-smoothstep(.066,.069,r))+.29*hairline(r-.098,.0002));
    if(playhead>20.20 && playhead<22.52 && ray.z<-.2){
        float veil=smoothstep(20.20,20.38,playhead)*(1.-smoothstep(22.36,22.52,playhead));
        base=mix(base,dividedSky(ray),veil);
    }
    return base;
}
vec3 mascot(vec3 h,vec3 p,int who){
    vec4 m=mood[who], g=gaze[who];
    vec2 uv=p.xy;
    float side=sign(uv.x);
    vec2 a=vec2(abs(uv.x),uv.y);
    float fade=smoothstep(.22,.53,p.z);
    float reversePush=who==0?smoothstep(7.48,7.74,playhead)*(1.-smoothstep(8.34,8.68,playhead)):0.;
    uv.x-=reversePush*(.034+.019*sin(playhead*27.))*(1.-smoothstep(-.34,.15,uv.y));
    vec3 ink=vec3(.115,.038,.125);
    vec3 white=vec3(1.22,1.18,1.13);
    vec3 iris=who==0?vec3(1.,.407,.055):(who==1?vec3(.016,.68,1.):C.b<.5?vec3(.06,.92,.42):vec3(1.,.28,.68));
    vec3 col=h;
    // A translucent milk-coloured belly and warm cheek markings.
    col=mix(col,vec3(1.,.89,.74),.49*(1.-smoothstep(.86,1.05,length(vec2(uv.x*1.4,(uv.y+.76)*2.36)))));
    float focus=who==1?smoothstep(16.068,16.411,t)*(1.-smoothstep(19.672,20.249,t)):0.;
    float held=focus*(1.-smoothstep(.71,1.306,m.z));
    // A neutral, downturned lid is independent of the smiling blink in the coda.
    col=mix(col,vec3(.054,.193,.467),.267*focus*smoothstep(-.114,.454,uv.y));
    vec2 cheek=(a-vec2(.487,-.258))*vec2(5.7,9.9);
    col=mix(col,vec3(1.,.233,.361),.81*(1.-.855*focus)*exp(-dot(cheek,cheek))*((who==2&&C.b<.5)?0.:1.));
    col+=(1.-focus)*vec3(.37,.23,.18)*ellipse(cheek-vec2(.12,.06),vec2(.447,.19));
    col+=.36*(1.-focus)*disc(a-vec2(.619,-.244),.022);
    bool titan=who==2&&C.b<.5;                       // the armoured guardian has small, narrow eyes
    vec2 xy=(a-(titan?vec2(.29,.05):vec2(.333,.017)))/(titan?.56:1.);
    float eyeH=who==1?.185:titan?.150:.214;
    float blink=m.x;
    float smile=max(m.w,0.);
    float pain=step(m.w,-.5);
    float upper=xy.y+m.y*(-.94*xy.x-.093)+focus*(.09+.115*xy.x);
    if(who==1 && playhead>19.099 && playhead<19.15)upper+=.196;
    if(blink<.86){
        float irisH=eyeH*(1.-.928*blink);
        vec2 sc=vec2(.147,irisH);
        vec2 e=xy/sc;
        float alive=ellipse(xy,sc);
        float lid=1.-smoothstep(.118,.138,upper);
        if(m.y>0.)alive*=mix(1.,lid,m.y);
        vec2 off=e-vec2(g.x*side,g.y);
        float rad=length(off);
        vec3 lens=mix(vec3(.129,.044,.218),iris,clamp(.43-.6*off.y,0.,1.));
        lens*=.73+.27*cos(4.2*rad);
        lens+=.32*iris*smoothstep(.31,.81,-off.y)*(1.-smoothstep(.7,1.,rad));
        lens=mix(lens,vec3(.044,.014,.096),1.-smoothstep(.574*g.z,.65*g.z,rad));
        lens=mix(ink,lens,1.-smoothstep(.786,.998,length(e)));
        lens=mix(lens,mix(vec3(1.12,2.71,3.07),vec3(.005,.104,.448),smoothstep(.52,.969,rad)),g.w);
        lens+=white*disc(e-vec2(-.254*side,.351),.26);
        lens+=white*disc(e-vec2(.135*side,.52),.102);
        lens+=white*.84*disc(e-vec2(.314*side,-.436),.121);
        vec2 gleam=abs(e-vec2(-.24*side,-.526));
        lens+=vec3(.95,.98,1.)*(1.-smoothstep(.116,.17,gleam.x+.52*gleam.y));
        if(who==1 && playhead>19.099 && playhead<19.15){
            float arc=abs(e.y+.36-.51*e.x+.34*e.x*e.x);
            lens=vec3(.021,.016,.056)+white*(1.-smoothstep(.039,.157,arc));
            lens+=white*disc(e-vec2(-.31,.066),.118);
        }
        if(who==1 && playhead>13.925 && playhead<14.643){
            float advance=smoothstep(13.94,14.491,playhead);
            vec2 rock=(e-vec2(.078*side,.436-.287*advance))/(.253+.427*advance);
            float edge=length(rock)-.073*noise(rock*6.1);
            float crust=fb(rock*3.41-advance*.46);
            vec3 fire=vec3(1.624,.335,.019)*(exp(-15.*abs(crust-.523))+.186);
            fire+=vec3(1.61,.743,.121)*exp(-abs(edge-.994)*12.);
            float gleam=smoothstep(13.929,14.062,playhead)*(1.-smoothstep(14.397,14.643,playhead));
            lens=mix(lens,fire,gleam*(1.-smoothstep(1.015,1.166,edge)));
            lens+=gleam*vec3(.923,.176,.03)*exp(-abs(edge-.959)*2.39);
        }
        if(who==0 && playhead>20.22 && playhead<21.12){
            // The same crescent reflected on the two convex irises. Keep its
            // handedness coherent across the midline of the face.
            float f=smoothstep(20.284,21.015,playhead);
            float size=.118+.51*f+.894*f*f*f;
            vec2 q=vec2(e.x*side,e.y);
            q*=1.+.18*dot(e,e);
            q-=vec2(.117*side*(1.-f),-.31+.41*f);
            vec2 uv=mat2(.9,-.43589,.43589,.9)*q/size;
            float u=uv.x, v=uv.y+.49*u*u;
            float inside=1.-smoothstep(.947,1.036,abs(u));
            float w=.135*max(0.,1.-u*u)+.012;
            float arc=inside*(1.-smoothstep(.0,w+.038,abs(v)));
            float crest=inside*(1.-smoothstep(.0,.038+.32*w,abs(v-.053)));
            float shine=smoothstep(20.25,20.39,playhead)*(1.-smoothstep(20.991,21.087,playhead));
            vec3 reflection=vec3(.03,1.,1.8)*arc+vec3(1.7,1.4,1.)*crest;
            reflection+=vec3(.024,.34,.58)*(exp(-abs(v)*3.6)*inside+.24*f);
            for(int i=1;i<=3;i++){
                float k=float(i);
                float drip=uv.y+.49*u*u+.16*k;
                reflection+=vec3(.11,.56,.83)*exp(-abs(drip)*43.)*
                      smoothstep(.33,.74,abs(u))*inside*(1.-.21*k);
            }
            lens+=reflection*shine;
        }
        if(who==0 && seen>0.){
            // the close-up: a deep wet eye, its iris fibred and lit from the side the technique is coming from,
            // and the purple sphere itself standing in the cornea
            vec2 m_=vec2(e.x*side,e.y);
            vec2 at_=mix(vec2(-.34,.20),vec2(0.,-.04),seen);
            float er=length(e);
            float pr=.34*g.z;                                       // the pupil has shrunk
            float ia=atan(off.y,off.x);vec2 iu=vec2(cos(ia),sin(ia));
            float fibre=noise(iu*19.+rad*2.3)*.62+noise(iu*47.-rad*5.1)*.38;
            float crypt=noise(off*13.+7.);
            float ring=smoothstep(pr-.02,pr+.07,rad)*(1.-smoothstep(.70,.86,rad));
            vec3 amber=mix(vec3(1.05,.46,.05),vec3(.46,.045,.03),smoothstep(pr,.82,rad));
            amber*=(.34+1.15*smoothstep(.28,.82,fibre))*(.78+.44*crypt);
            amber+=vec3(1.0,.62,.12)*exp(-pow((rad-pr-.075)/.035,2.))*(.35+.9*noise(iu*31.));   // the bright collar
            vec3 eyeball=mix(vec3(.030,.006,.026),vec3(.085,.015,.050),smoothstep(.9,.3,er));
            eyeball=mix(eyeball,amber*(.55+.75*smoothstep(.55,-.65,off.y)),ring);
            eyeball=mix(eyeball,vec3(.004,.0,.010),1.-smoothstep(pr-.025,pr+.012,rad+(noise(iu*9.)-.5)*.012));
            eyeball*=1.-.72*smoothstep(.68,.99,er);                 // the dark limbus
            eyeball*=1.-.45*smoothstep(.25,1.05,e.y);               // shade of the lid
            // what the cornea mirrors: a violet sky over the broken skyline
            vec2 w=m_*(1.+.35*dot(e,e));
            float ridge=-.34+.22*noise(vec2(w.x*5.,3.))+.16*step(.62,noise(vec2(w.x*11.,9.)))*noise(vec2(w.x*3.,1.));
            vec3 sky=mix(vec3(.55,.20,.95),vec3(.07,.03,.22),smoothstep(ridge,.85,w.y));
            float land=1.-smoothstep(ridge-.012,ridge+.012,w.y);
            eyeball+=mix(sky*.34,vec3(-.012),land)*(1.-.6*ring)*(1.-smoothstep(.82,1.,er));
            // the sphere: white-violet heart, boiling shell, lightning and matter dragged into it
            vec2 q=w-at_;
            float R=.08+.44*seen*seen;
            float d=length(q)/R, ang=atan(q.y,q.x);vec2 au=vec2(cos(ang),sin(ang));
            float tw=ang+3.4*(1.-min(d,1.))-seen*30.;vec2 tu=vec2(cos(tw),sin(tw));
            float boil=noise(tu*3.1+d*4.)*.55+noise(tu*7.3-d*9.+seen*20.)*.30+noise(q/R*11.+seen*33.)*.15;
            vec3 ball=mix(vec3(.10,.004,.36),vec3(.62,.07,1.55),smoothstep(.34,.72,boil));
            ball+=vec3(1.5,.55,2.3)*pow(smoothstep(.55,.86,boil),2.)*smoothstep(.2,.7,d);
            ball=mix(ball,vec3(3.4,2.7,4.2),exp(-d*d*9.));
            ball+=vec3(1.5,.7,2.7)*exp(-pow((d-.93)/.07,2.));
            float inside=1.-smoothstep(.97,1.05,d);
            eyeball=mix(eyeball,ball,inside);
            float out_=max(d-1.,0.);
            eyeball+=vec3(.42,.06,1.15)*exp(-out_*2.6)*(1.-inside)*(.6+.4*ring*fibre*2.);
            float zig=(noise(au*5.+d*3.+seen*47.)-.5)*.9+(noise(au*13.-d*9.+seen*61.)-.5)*.35;
            float arcs=exp(-abs(sin((ang+zig)*4.+seen*19.))*19.)+.6*exp(-abs(sin((ang-zig*1.4)*7.-seen*27.))*34.);
            eyeball+=vec3(1.35,.60,2.6)*arcs*smoothstep(.8,1.05,d)*exp(-out_*1.7)*smoothstep(.30,.60,noise(au*3.+seen*23.));
            float drawn=smoothstep(.80,.97,noise(au*26.+vec2(0.,d*.9+seen*55.)));
            eyeball+=vec3(.9,.55,2.0)*drawn*smoothstep(1.05,1.35,d)*(1.-smoothstep(1.6,2.9,d))*.85;
            // crisp highlights of a wet surface, and the meniscus along the lower lid
            vec2 h1=(e-vec2(-.34*side,.50))*vec2(1.,1.35);
            eyeball+=vec3(1.5,1.45,1.6)*(1.-smoothstep(.115,.165,length(h1)+.03*noise(e*9.)));
            eyeball+=vec3(1.2,1.1,1.5)*(1.-smoothstep(.030,.052,length(e-vec2(-.12*side,.36))));
            eyeball+=vec3(.75,.45,1.1)*exp(-pow((er-.90)/.035,2.))*smoothstep(-.35,-.85,e.y)*(.55+.45*noise(e*14.));
            lens=mix(lens,eyeball,smoothstep(.20,.34,seen));
        }
        col=mix(col,ink,ellipse(xy-vec2(0.,.008),sc+vec2(.009,.012))*mix(1.,lid,m.y));
        col=mix(col,lens,alive);
        col+=g.w*vec3(.037,.26,.46)*exp(-.34*dot(e,e));
        if(who==0 && seen>0.){                                     // the light of it spilling onto the skin round the eye
            float round_=max(length(e)-1.,0.);
            col+=vec3(.30,.05,.85)*seen*seen*exp(-round_*2.4)*(1.-alive)*.55;
            col+=vec3(1.,.55,.75)*exp(-pow((length(e*vec2(1.,.92)-vec2(0.,-.05))-1.17)/.045,2.))*smoothstep(-.2,-.9,e.y)*(1.-alive)*.22*smoothstep(.2,.34,seen);
        }
    }
    if(blink>=.8 && pain>.5){
        vec2 c=xy-vec2(0.,.0);
        float chevron=abs(abs(c.y)-(c.x+.085)*.62);
        col=mix(col,ink,hairline(chevron,.019)*(1.-smoothstep(.085,.105,abs(c.x))));
    }
    if(blink>=.8 && pain<.5){
        float line=xy.y-(.024-3.83*xy.x*xy.x)*(smile>.1?1.:-.77);
        line=mix(line,xy.y+.046-.153*xy.x-1.46*xy.x*xy.x,focus);
        col=mix(col,ink,hairline(line,.012+.011*cos(9.*xy.x))*(1.-smoothstep(.126,.149,abs(xy.x))));
    }
    float brow=xy.y-.274-.03*pain-.045*(1.-m.y)-.036*blink-m.y*.389*xy.x+xy.x*xy.x*1.88;
    brow=mix(brow,xy.y-.196+.068*blink-.465*xy.x+1.69*xy.x*xy.x,focus);
    float heavy=(who==2&&C.b<.5)?.020:0.;
    col=mix(col,ink,hairline(brow,.013+.006*focus+heavy)*(1.-smoothstep(.083+heavy*2.,.134+heavy*2.,abs(xy.x)))*(.17+.77*abs(m.y)));
    if(who==0 && playhead>21.064 && playhead<22.52){
        vec2 nick=uv-vec2(.48,-.235);
        float line=abs(nick.y-.46*nick.x);
        float slash=(1.-smoothstep(.081,.16,abs(nick.x)))*smoothstep(21.064,21.113,playhead);
        col=mix(col,vec3(.67,.08,.119),slash*(1.-smoothstep(.006,.024,line)));
        col+=vec3(.24,.37,.46)*slash*(1.-smoothstep(.008,.018,abs(nick.y-.46*nick.x+.022)));
    }
    vec2 mouth=uv+vec2(0.,.18);
    float width=.055+.108*smile+.047*held;
    // An asymmetric corner lifts just before the cast.
    mouth.y-=.046*uv.x*smile*float(who==0);
    float curved=mouth.y-.07*smile*pow(min(1.1,a.x/width),2.);
    curved+=.018*held*pow(min(1.08,a.x/width),2.);
    width+=.055*pain;
    float halfH=.011+m.z*(.094+.05*pain);
    curved+=.012*pain*sin(a.x*70.);
    vec2 lips=vec2(mouth.x/width,(curved+.38*halfH)/halfH);
    // While concentrating, a low, open jaw and gently lowered corners
    // stay visible independently of eyelid motion and the breath envelope.
    float rim=length(lips);
    float inside=1.-smoothstep(.91,1.04,rim);
    vec3 inner=mix(vec3(.19,.027,.113),vec3(1.,.328,.37),disc(lips+vec2(.02,1.24),.86));
    if(held>0.){
        float lower=1.-smoothstep(.71,.888,length(lips+vec2(.06,1.354)));
        vec3 cavity=mix(vec3(.068,.025,.103),vec3(.411,.111,.214),.34-.29*clamp(lips.y,-1.,1.));
        inner=mix(inner,mix(cavity,vec3(.946,.36,.409),lower*.93),held);
        col=mix(col,ink,held*(1.-smoothstep(.989,1.107,rim)));
    }
    if(who==0&&m.z>.37){
        float fang=1.-smoothstep(.143,.188,abs(abs(lips.x)-.57)+max(.0,.64-lips.y)*.31);
        inner=mix(inner,white,fang);
    }
    if(who<2 && playhead>23.25 && playhead<24.27){
        float bite=smoothstep(23.25,23.32,playhead)*(1.-smoothstep(24.12,24.27,playhead));
        float band=(1.-smoothstep(.48,.79,abs(lips.y)))*(1.-smoothstep(.78,.92,abs(lips.x)));
        inner=mix(inner,vec3(.999,.941,.89),bite*band);
        inner=mix(inner,vec3(.52,.26,.35),bite*band*hairline(lips.y-.086*lips.x,.029));
    }
    col=mix(col,inner,inside);
    return mix(h,col,fade);
}
// The view ray is refracted into object space. Only the nearest gas pocket
// on the visible chord contributes, and all of them are behind the face.
vec3 carbonation(vec3 gel){
    vec3 ray=normalize(mix(normalize(localView),-normalize(q),.229));
    float nearest=8., radius=0.;
    vec3 centre=vec3(0.);
    for(int i=0;i<44;i++){
        vec3 d=pockets[i].xyz-q;
        float r=pockets[i].w;
        float eyeDist=dot(d,ray);
        float discr=r*r-dot(d,d)+eyeDist*eyeDist;
        if(discr>0. && eyeDist>0. && r>.001){
            float front=eyeDist-sqrt(discr);
            if(front>0.&&front<nearest){
                nearest=front;centre=pockets[i].xyz;radius=r;
            }
        }
    }
    if(nearest>3.) return gel;
    vec3 b=normalize(q+ray*nearest-centre);
    float fres=1.-clamp(-dot(ray,b),0.,1.);
    float bright=smoothstep(.67,.99,dot(b,normalize(vec3(-.48,.584,.677))));
    float glint=smoothstep(.93,.967,dot(b,normalize(vec3(-.32,.48,.82))));
    float attenuation=exp(-1.02*nearest)*smoothstep(.003,.027,radius);
    vec3 gas=mix(gel*.56+vec3(.016,.117,.239),vec3(.23,1.14,1.47),.51*pow(fres,.62));
    gas+=vec3(.54,.715,.84)*(1.-smoothstep(.048,.124,abs(fres-.52)));
    gas+=vec3(.42,.64,.78)*bright+.83*glint+.406*pow(max(0.,-b.y),3.);
    return mix(gel,gas,attenuation);
}

// Stretched slime outside the body: light is absorbed through the thick middle, leaks through the thin rim and
// wraps through from behind (Barre-Brisebois translucency), under a wet coat that mirrors the sky.
vec3 jelly(vec3 base,vec3 n,vec3 v,float dense,float lit){
    n=faceforward(n,-v,n);
    float nv=clamp(dot(n,v),0.,1.);
    vec3 key=normalize(vec3(-.598,.969,.05));
    vec3 h=base*exp(-vec3(.10,1.25,1.0)*pow(nv,1.5)*.62*dense)*(.66+.34*lit+.10*n.y);
    h+=base*vec3(1.15,.95,.85)*pow(1.-nv,1.6)*.62;                                   // thin edges glow
    h+=base*vec3(1.2,.8,.6)*pow(clamp(dot(v,-normalize(key+n*.55)),0.,1.),3.)*.85;   // light coming through
    h+=base*.30*pow(clamp(dot(n,-key)*.5+.5,0.,1.),2.);                             // gathered on the far inner wall
    if(passid==2){
        // what stands behind shows through, bent by the curve of the surface and stained by the body
        vec4 into=vp*vec4(P+refract(-v,n,.78)*.35,1.);
        vec3 seen=texture(behind,clamp(into.xy/into.w*.5+.5,.004,.996)).rgb;
        h=mix(h,seen*exp(-(vec3(1.)-base)*(.5+1.1*nv)*dense)+base*.20,clamp(.62-.22*dense,0.,1.)*(.55+.45*nv));
    }
    vec3 r=reflect(-v,n);
    h=mix(h,atmosphere(r),.03+.40*pow(1.-nv,4.));
    float g=max(0.,dot(r,key));
    h+=vec3(1.,.97,.94)*(pow(g,26.)*.34+smoothstep(.972,.992,g)*.85);
    h+=vec3(.8,.95,1.)*pow(max(dot(r,normalize(vec3(.61,.685,-.52))),0.),60.)*.55;
    float bead=noise(P.xy*11.+P.z*6.3+vec2(0.,-t*.8))*noise(P.zy*9.-P.x*5.);
    h+=vec3(1.,.82,.78)*smoothstep(.56,.70,bead)*nv*.45;                             // air caught inside
    return h;
}

vec3 glassBody(vec3 n,vec3 v,float shadow){
    // Refract through an estimated chord of the soft body into the opaque scene.
    float nv=abs(dot(n,v));
    n=faceforward(n,-v,n);
    vec3 ray=refract(-v,n,.737);
    vec4 into=vp*vec4(P+ray*(.28+.95*nv),1.);
    vec2 grab=clamp(into.xy/into.w*.5+.5,.004,.996);
    vec3 behindColor=passid==2?texture(behind,grab).rgb:vec3(.376,.39,.655);
    float f=pow(clamp(1.-nv,0.,1.),2.4);
    vec3 tint=C;
    if(k==43||k==44||k==45||k==46){
        float phase=sin(7.*q.x+5.*q.y+t*3.4)+cos(5.*q.z-4.*q.y+t*2.);
        if(k==43)tint=mix(vec3(.093,.772,1.),vec3(1.,.154,.307),.54+.41*sin(phase+t*3.));
    }
    float rim=1.-smoothstep(.068,.138,abs(nv-.27));
    float caustic=pow(max(0.,dot(n,normalize(vec3(.09,-.931,.37)))),3.);
    vec3 absorption=exp(-vec3(.58)*(1.-tint)*(.55+1.2*nv));
    vec3 body=tint*(.727+.14*n.y+.113*shadow)+vec3(.05,.008,.099)*(.5-.43*n.y);
    vec3 h=mix(body,behindColor*absorption+.39*tint,k==46?.96:.344+.216*f);
    h+=caustic*(vec3(.161)+tint*.31);
    h+=rim*.114*(vec3(.3)+tint);
    h+=f*vec3(.437,.532,.628);
    vec3 r=reflect(-v,n);
    float gloss=max(0.,dot(r,normalize(vec3(-.598,.969,.05))));
    h+=vec3(1.,.97,.937)*(pow(gloss,29.)*.244+smoothstep(.977,.992,gloss)*.458);
    h+=vec3(.8,.98,1.)*.55*pow(max(dot(r,normalize(vec3(.61,.685,-.52))),0.),69.);
    h+=vec3(1.23,.811,.58)*.54*pow(max(dot(r,normalize(vec3(-.75,.41,-.88))),0.),9.);
    h+=vec3(.61,.523,.395)*smoothstep(.978,.997,dot(r,normalize(vec3(-.81,.656,.158))));
    if(k>=40&&k<=43){
        if(k<43){
            // Refracted chord through the unit shell. The local normal and
            // path length vary with view angle even on a stretched frame.
            vec3 rayIn=refract(normalize(localView),normalize(q),.754);
            float chord=max(.0,-2.*dot(rayIn,q));
            vec3 core=q+rayIn*chord*.468;
            vec2 flow=core.xy*2.84+core.z*vec2(.7,1.61);
            float shear=.15*cos(4.11*flow.y+2.1*t)+.081*sin(4.87*flow.x-1.7*t);
            float band=fb(flow+vec2(shear*2.71-t*.13,-t*.491));
            float foam=smoothstep(.488,.78,band);
            float lightPath=clamp(.47+.49*dot(-n,normalize(sun)),.0,1.);
            float scatter=lightPath*exp(-.764*chord)+.19*pow(1.-nv,1.6);
            vec3 syrup=k==40?vec3(.999,.42,.104):k==41?vec3(.195,.854,1.):C.b<.5?vec3(1.,.70,.16):vec3(1.,.38,.981);
            vec3 transmit=exp(-chord*(1.-tint)*.92);
            vec3 back=textureLod(behind,clamp(grab+.012*vec2(shear,band-.5),.002,.998),0.).rgb;
            if(passid!=2)back=behindColor;
            h*=.905+.127*band-.139*(1.-foam)*smoothstep(.27,.84,q.y);
            h=mix(h,back*transmit+.474*tint,.099+.099*foam);
            h+=syrup*(.46*scatter+.104*foam+.118*exp(-39.*abs(core.y+.49+shear)));
            h+=syrup*vec3(.713,.83,.93)*pow(1.-nv,3.35)*.5;
            h+=.141*vec3(.946,.922,1.)*smoothstep(.82,1.,pow(max(0.,dot(r,normalize(vec3(-.32,.37,-.55)))),5.));
            // Sparse internal pearls. Each has its own drift, lit cap and
            // curved dark underside. Keep the central facial features clear.
            float side=smoothstep(.36,.78,length(q.xy));
            for(int j=0;j<13;j++){
                float id=float(j+17*k);
                float y=fract(.618*id+t*(.164+.036*sin(4.*id)));
                vec3 bubble=vec3(.721*cos(id*3.83)+.067*sin(t*4.3+id),1.64*y-.82,.343*sin(id*8.4));
                float radius=(.023+.038*fract(.727*id))*smoothstep(.0,.17,y)*(1.-smoothstep(.821,1.,y));
                vec3 to=bubble-q;
                float along=dot(to,rayIn);
                if(radius<.009 || along<.056 || along>chord-.04 || dot(bubble,bubble)>.85) continue;
                vec3 d=(to-rayIn*along)/radius;
                float rho=length(d);
                float weight=side*(1.-smoothstep(.855,1.,rho));
                h+=weight*(vec3(.286,.38,.474)*smoothstep(.49,.96,rho)+
                    vec3(.871)*exp(-14.*dot(d.xy-vec2(.29,-.29),d.xy-vec2(.29,-.29)))-.111);
            }
            float warmth=clamp(flare*fall(magic)*1.45,0.,.477);
            h+=vec3(1.,.377,.066)*warmth*max(0.,dot(n,normalize(magic-P)));
            if(playhead>22.5 && playhead<24.6){
                h+=vec3(.771,.862,1.)*.315*pow(max(dot(normalize(magic-P),n),0.),2.)*flare;
            }
        }
        if(k==41&&t>16.02&&t<19.833)h=carbonation(h);
        if(k<43)h=mascot(h,q,k-40);
    }
    return h;
}

void main(){
    bool sliced=cut!=vec4(0.);
    if(sliced&&dot(P,cut.xyz)<cut.w)discard;
    if(passid==0){if(k==61||k==85)discard;pixel=vec4(0);return;}
    if(k==61){pixel=vec4(atmosphere(normalize(P-eye)),1.);return;}
    if(passid==1&&P.y<.008)discard;
    vec3 n=normalize(N),v=normalize(eye-P),l=normalize(sun);
    float grit=1.;
    if(k==6){
        vec3 ox=dFdx(q),oy=dFdy(q),px=dFdx(P),py=dFdy(P);
        vec3 m0=normalize(cross(ox,oy)+vec3(1e-9));
        float cav=0.;
        vec3 bend=(rockbend(q,m0,.80,1.25,cav)-m0)+(rockbend(q,m0,2.7,.85,cav)-m0)*.7;
        bend-=m0*dot(bend,m0);
        float a11=dot(px,px),a12=dot(px,py),a22=dot(py,py),det=a11*a22-a12*a12;
        float bu=dot(bend,ox),bv=dot(bend,oy);
        vec3 lifted=(px*(a22*bu-a12*bv)+py*(a11*bv-a12*bu))/max(det,1e-20);      // from the mesh's frame to the world
        if(dot(lifted,lifted)>1e-12)n=normalize(n+normalize(lifted)*length(bend));
        float mott=noise(q.xy*3.1+q.z*2.3)*.55+noise(q.yz*9.+q.x*7.)*.45;
        grit=(.62+.70*mott)*mix(.62,1.14,smoothstep(.62,.97,cav*.5));
    }
    float d=length(eye-P);
    float ndv=clamp(dot(n,v),0.,1.),f=1.-ndv;
    float sh=occ(n);
    float dif=dot(n,l)*.5+.5;
    float spec=clamp(dot(n,normalize(v+l)),0.,1.);
    vec3 a=C;
    float fleck=noise(P.xz*15.+P.yy*9.);
    if(k==4)a*=.65+.31*noise(P.xz*vec2(35,18)+P.y*.6)+.18*fleck;
    if(k==5||k==6)a*=.86+.21*q.y+.15*fleck;
    a*=grit;
    if(k==1||k==2)a*=.98+.045*fleck+.05*q.y;
    vec3 h=a*(vec3(.46,.51,.67)+.115*n.y+vec3(.72,.58,.34)*sh*dif);
    h+=vec3(1.,.53,.24)*pow(f,2.6)*(.16+.74*sh*dif);
    if(k==6)h+=a*vec3(.34,.27,.30)+vec3(.34,.24,.18)*pow(f,1.7)*grit;      // dust-laden air fills and rims flying stone
    if(k==1||k==2||k==13||k==14||k==19||k==20||k==21){
        h+=vec3(1.,.87,.72)*(.05*pow(spec,17.)+.22*pow(f,3.5));
        h+=vec3(.09,.022,.016)*max(-n.y,0.);
        h+=vec3(.15,.18,.28)*max(n.x*.9+n.y*.24,0.);
    }
    if(k==17){
        float flow=noise(vec2(22.*q.x,q.y*2.4+t*5.8));
        float veil=noise(vec2(q.x*37.,q.y*.7+t*1.7));
        h=mix(vec3(.073,.47,.56),vec3(.44,.93,.99),.28+.62*flow);
        h+=.24*smoothstep(.56,.77,veil)+.26*pow(abs(q.y),7.);
    }
    if(k==18){
        float fissure=1.-smoothstep(.041,.05,abs(q.x));
        h=mix(C*vec3(.24,.54,.81),vec3(.45,.91,1.),.28*pow(f,1.36)+fissure*.22);
        h+=vec3(.12,.17,.21)*max(dot(n,vec3(.57,.91,.64)),0.)+.73*pow(spec,18.);
        h+=vec3(.57,.66,.64)*fissure*smoothstep(16.72,17.54,t);
    }
    if(k==22){
        float thin=sin(q.x*9.42);float gold=pow(abs(thin),3.);
        h=mix(vec3(.48,.052,.103),vec3(1.,.34,.13),.22+.48*q.y+.35*gold);
        h+=vec3(.22,.12,.052)*max(0.,-dot(l,n))+.055*fleck;
    }
    if(k==23){
        float band=.5+.5*cos(q.y*29.+q.x*1.21);
        h=mix(vec3(.89,.33,.051),vec3(1.,.898,.55),.53+.25*q.y+.17*band);
        h+=.4*pow(spec,33.)+.18*pow(f,3.);
    }
    if(k==24){
        vec2 flame=vec2(P.x*4.1-t*13.,P.y*5.2+P.z*1.08);
        float hot=noise(flame)+.22*noise(flame*2.3-t);
        float fuel=(.71+.34*hot-.58*f-.25*q.x);
        h=mix(vec3(.85,.038,.003),vec3(1.55,.57,.023),smoothstep(.14,.78,fuel));
        h+=vec3(.35,.39,.12)*smoothstep(.74,1.1,fuel);
    }
    if(k==27){
        if(dot(n,v)<0.)n=-n;
        float rim=pow(1.-abs(dot(v,n)),2.);
        vec2 at=gl_FragCoord.xy/resolution;
        vec3 lake=texture(mirrorTex,clamp(vec2(at.x,1.-at.y)+.021*n.xz,.01,.99)).rgb;
        float foam=pow(.5+.5*sin(13.*q.x+9.*q.z+t*6.),3.);
        h=mix(lake*.85,vec3(.033,.36,.442),.43)+vec3(.37,.68,.73)*rim;
        h+=vec3(.63,.87,.95)*pow(abs(dot(n,normalize(l+v))),24.);
        h+=vec3(.3,.55,.53)*smoothstep(.22,.61,q.y)*(.42+.58*foam)+.063*noise(vec2(q.x*46.,q.y*2.6-t*9.));
    }
    if(k==25)h=mix(vec3(.045,.375,.455),vec3(.65,.97,1.),.77*pow(f,2.)+.22*q.y+.14)+.77*pow(spec,20.);
    if(k==5)h+=vec3(.07,.14,.04)*sh;
    if(k==3)h+=pow(spec,38.)*vec3(1.4,1.,.75)+.24*abs(sin(n.y*7.))*a;
    if(k==84){
        // a sword handle: silk cord crossed over pale ray skin, between a worked metal cap and collar
        float an=atan(q.z,q.x);
        float c1=abs(sin(q.y*9.+an*2.)),c2=abs(sin(q.y*9.-an*2.)),cord=max(c1,c2);
        float band=step(-.66,q.y)*step(q.y,.935);
        float bound=smoothstep(.56,.74,cord);
        float weave=.82+.18*sin((c1>c2?q.y*9.-an*2.:q.y*9.+an*2.)*11.);
        vec3 silk=C*(.55+.75*dif)*weave+mix(C,vec3(.55,.45,.85),.6)*pow(spec,7.)*.55+C*pow(f,2.)*1.4;
        float pebble=noise(vec2(an*11.,q.y*34.));
        vec3 skin=vec3(.86,.77,.62)*(.34+.62*dif)*(.72+.56*pebble)+vec3(1.,.95,.85)*pow(spec,30.)*step(.6,pebble);
        skin*=.55+.45*smoothstep(.56,.20,cord);                                   // shade under the cord's edge
        float brushed=noise(vec2(an*40.,q.y*5.));
        vec3 metal=vec3(.55,.38,.15)*(.30+.70*dif)*(.8+.4*brushed)+vec3(1.3,1.0,.55)*(pow(spec,18.)*.9+pow(f,3.)*.6)
            +vec3(.9,.7,.4)*smoothstep(.8,1.,abs(sin(an*6.)*sin(q.y*40.)))*.25;
        h=mix(metal,mix(skin,silk,bound),band);
    }
    if(k==16)h*=.91+.09*smoothstep(.0,.25,fract(q.y*2.75+.16*q.x*q.x));
    if(k==87||k==107){                                                              // 107: a ripped-off sheet of it
        // machinery paint: oily grime, chips down to the steel (mostly along edges), rust runs and a hard clear coat
        vec3 w=q*4.6+C*7.;
        float grime=noise(w.xy)*.45+noise(w.yz*2.3+3.)*.33+noise(w.zx*6.1+9.)*.22;
        vec3 aq=abs(q);
        float edge=smoothstep(.84,.99,max(min(aq.x,aq.y),max(min(aq.y,aq.z),min(aq.z,aq.x))));
        float speck=noise(w.zx*2.1+7.)*.7+noise(w.xy*5.2+1.)*.3;
        float chip=clamp(smoothstep(.77,.80,speck)+edge*smoothstep(.40,.55,speck),0.,1.);
        float run=smoothstep(.58,.82,noise(vec2((q.x+q.z)*11.+C.g*9.,q.y*1.3)))*smoothstep(.5,-.9,q.y)*float(k==87);
        float lamb=max(dot(n,l),0.)*sh;
        h*=.98-.26*smoothstep(.38,.82,grime);
        vec3 back=reflect(-v,n);                                                    // lacquered sheet metal mirrors sky and ground
        float sky_=smoothstep(-.25,.65,back.y);
        h*=.72+.46*sky_;
        h+=vec3(1.05,.78,.66)*pow(sky_,4.)*.22+vec3(1.4,1.1,.8)*pow(max(dot(back,l),0.),18.)*.55*sh;
        h=mix(h,vec3(.34,.31,.33)*(.30+.85*lamb)+vec3(1.5,1.2,.85)*pow(spec,46.),chip*.92);
        h=mix(h,vec3(.25,.095,.030)*(.45+.75*lamb),run*.62*(1.-chip*.5));
        h+=(vec3(1.35,1.15,.86)*pow(spec,90.)*1.1+vec3(.20,.26,.42)*pow(f,4.))*(1.-chip)*(1.-.6*run);
        if(k==107){                          // torn sheets tumble in the glow of the burning fuel: never a black cut-out
            float graze=pow(1.-abs(dot(n,v)),2.5);
            float burnt=smoothstep(.40,.66,noise(w.xy*.62+11.)*.62+grime*.38);        // soot in broad ragged patches
            float rim_=smoothstep(.62,.98,max(abs(q.x),max(abs(q.y),abs(q.z))));        // the torn edge still glows
            h*=1.-.80*burnt;
            h+=(C*.34+.035)*vec3(1.,.60,.34)*(.30+.95*max(-n.y,0.)+.40*abs(n.x))*(1.-.65*burnt);
            h+=vec3(1.,.50,.16)*graze*.42;
            h+=vec3(2.1,.62,.08)*rim_*smoothstep(.48,.74,noise(w.yz*2.4+5.))*1.15;
            float bare=smoothstep(.54,.60,noise(w.zx*.85+23.)*.7+noise(w.xy*2.7+4.)*.3);   // paint peeled off in sheets
            vec3 rb=reflect(-v,n);float sky2=smoothstep(-.35,.75,rb.y);
            vec3 steel=mix(vec3(.045,.035,.055),vec3(.42,.38,.46),sky2*sky2)+vec3(1.,.48,.14)*pow(max(-rb.y,0.),1.5)*.55
                       +mix(vec3(0),vec3(.05,.03,.16),smoothstep(.35,.75,noise(w.yx*1.9+31.)));   // temper colours from the fire
            h=mix(h,steel+vec3(1.9,1.6,1.25)*pow(max(dot(rb,l),0.),40.)*sh,bare);
            vec2 pl=q.xz;                                                              // on the sheet itself
            float seam=1.-smoothstep(.018,.040,min(abs(pl.x-.34-.04*pl.y),abs(pl.y+.28)));
            h*=1.-.62*seam;
            h+=vec3(.55,.42,.34)*(1.-smoothstep(.040,.060,min(abs(pl.x-.34-.04*pl.y),abs(pl.y+.28))))*(1.-seam)*.22;
            vec2 rv=vec2(pl.x-.34-.04*pl.y-.11,mod(pl.y+.1,.24)-.12),rw=vec2(mod(pl.x+.05,.24)-.12,pl.y+.28-.11);
            float rd=min(length(rv),length(rw));
            h*=1.-.55*(1.-smoothstep(.006,.014,abs(rd-.048)));
            h+=vec3(1.5,1.2,.9)*(1.-smoothstep(.008,.022,length(vec2(rd<length(rv)+1e-4&&length(rw)<length(rv)?rw:rv)-vec2(-.014,.014))))*.7;
            h+=vec3(1.6,1.35,1.05)*pow(spec,60.)*.8*(1.-burnt);
        }
    }
    if(k==15)h=mix(vec3(.96,.27,.022),vec3(1.02,.777,.14),.51+.44*q.y+.18*q.x)+.18*max(0.,q.z)+.14*pow(f,3.);
    if(k==90) {
        // a ball of wind held in place: white-hot heart, three shells of fine streamlines spinning on their own axes
        float face=abs(dot(n,normalize(eye-P)));
        vec3 d=normalize(q);
        float lines=0.;
        for(int i=0;i<3;i++){
            float fi=float(i);
            vec3 ax=normalize(vec3(sin(fi*2.1+1.),cos(fi*3.7),sin(fi*5.3+2.)));
            vec3 e1=normalize(cross(ax,vec3(0,1,.13))),e2=cross(ax,e1);
            float lon=atan(dot(d,e2),dot(d,e1))+t*(13.+4.*fi)*(i==1?-1.:1.),lat=dot(d,ax);
            // long arcs drawn round each axis, only slightly unsteady: the eye reads them as speed
            lat+=(noise(d.xy*3.2+d.z*2.1+vec2(t*4.,fi*5.))-.5)*.20+(noise(d.zx*7.5+vec2(-t*6.,fi))-.5)*.07;
            float band=noise(vec2(lat*(15.+5.*fi)+cos(lon)*.45+sin(lon)*.30,fi*9.+t*1.5));
            float dash=noise(vec2(cos(lon)*1.5+fi*4.,sin(lon)*1.5+lat*3.));
            lines+=smoothstep(.60,.78,band)*smoothstep(.30,.66,dash)*(1.-abs(lat)*.40);
        }
        // only the streamlines and a ragged white heart are solid: between them the eye sees into the whirl, so
        // the ball never reads as a painted shell or a ring
        float grain=noise(d.xy*11.+d.z*7.+vec2(t*11.,-t*6.));
        if(lines<.17+.17*grain) discard;
        float heart=pow(face,4.);                          // the strokes burn white where they cross the middle
        h=C*.75+C*lines*1.5+vec3(.75,.95,1.)*lines*lines*1.4;
        h=mix(h,vec3(2.5,3.0,3.3),heart*smoothstep(.15,.75,lines));
        h+=C*pow(1.-face,2.)*.35;
        h*=mix(.80,1.,smoothstep(2.,9.,length(eye-P)));
    }
    if(k==86) {
        // a blade of compressed wind: streaks drawn along it, a white leading edge, the trailing side torn into ribbons
        float u=clamp((q.x-.32)/1.61,0.,1.);
        float mid=-.12+.91*u*u-.31*u, half_=.34*pow(max(1.-u,0.),.9)*(.72+.28*min(u*7.,1.))+.002;
        float across=clamp((q.y-mid)/half_,-1.,1.);
        float flow=u*3.2-t*9.;
        float streak=noise(vec2(across*9.+noise(vec2(u*3.,across*2.))*1.5,flow))*.62+noise(vec2(across*23.,flow*2.3+7.))*.38;
        float tail=smoothstep(.05,-.95,across);
        // the silhouette stays whole and pointed; only the trailing lip is frayed by the wind
        if(across<-.62 && streak<smoothstep(-.62,-1.,across)*.60) discard;
        // drawn like a blade of an anime shuriken: a deep blue body, fine wind lines, a hard white cutting edge
        h=mix(C*vec3(.06,.16,.55),C*.72,smoothstep(.50,.86,streak));
        float lead=smoothstep(.50,.70,across);
        h=mix(h,vec3(2.3,2.8,3.1),lead);
        h=mix(h,C*1.5,exp(-pow((across+.80)*9.,2.)));                                     // thin lit trailing lip
        h+=vec3(.9,1.35,1.8)*exp(-pow((across-.02)*14.,2.))*(1.-u*.7);                  // the hard spine of the blade
        h+=vec3(.7,.95,1.)*smoothstep(.80,.94,streak)*(1.-lead)*.7;
        h+=C*pow(1.-abs(dot(n,normalize(eye-P))),3.)*.6;
    }
    if(k==93){
        // Violet core. Twisted magnetic filaments and a bright limb at grazing angles.
        float theta=atan(q.z,q.x);
        float u=sin(8.*q.y+4.*theta+7.*t+1.5*sin(theta*3.-7.*t));
        float vein=pow(1.-abs(sin(7.*theta+13.*q.y+u+10.*t)),5.);
        float whorl=sin(24.*q.y+8.*theta-17.*t+2.*u);
        h=mix(vec3(.062,.007,.18),vec3(.53,.018,.99),.53+.27*u+.18*whorl);
        h+=vec3(.84,.27,1.21)*vein+vec3(.91,.49,1.3)*pow(f,1.8);
        h+=vec3(.72,.19,.98)*exp(-9.*(1.-f)*(1.-f));
    }
    if(k==91) {
        h=jelly(C,n,v,1.55,dif);                                       // the same jelly, packed denser into a fist
        h+=(C.r>C.g*3.&&C.r>C.b*2.?vec3(1.,.09,.008):C*1.1)*pow(f,2.8)*.7;   // each fist is rimmed in its own colour
    }
    if(k==98) {
        // a shock front: ragged, broken arcs of compressed air with a white-hot leading edge
        float a=atan(q.y,q.x);vec2 d=vec2(cos(a),sin(a));
        float n=noise(d*7.+C.rg*19.+vec2(t*2.1,-t*1.7))*.65+noise(d*19.+C.gb*7.-t*3.)*.35;
        if(n<.50)discard;
        h=mix(C,vec3(1.),.35+.5*smoothstep(.62,.85,n))*(1.05+1.3*smoothstep(.55,.85,n));
    }
    if(k==94||k==81) {
        // stretched slime: the body's colour, lit like the jelly it grows out of
        h=jelly(C,n,v,1.,dif);
        // wet rubber under tension: a hard highlight along the top, a second softer one beneath and a lit rim
        h+=vec3(1.,.80,.74)*(pow(max(0.,dot(n,normalize(l+v))),42.)*1.15+pow(max(0.,dot(n,normalize(vec3(-.3,.9,.25)+v))),9.)*.22);
        h+=vec3(1.,.36,.26)*pow(1.-abs(dot(n,v)),2.6)*.55;
        // inside the stretched gel: streams running down the arm, tension creases and the bubbles it drags along
        float flow=noise(q.yz*2.6+vec2(q.x*4.-t*9.,q.x*2.3));
        float fine=noise(q.yz*7.+vec2(q.x*6.-t*15.,q.x*5.));
        h*=.91+.18*flow;
        h+=vec3(1.,.50,.40)*smoothstep(.62,.80,fine)*.10;
        h*=1.-.07*smoothstep(.58,.80,noise(vec2(q.x*26.+q.y*1.5,q.z*1.5)));
    }
    if(k==81){
        // near the mouth the arm is still body: shade it exactly as the skin it is drawn out of
        float light=clamp(.47+.49*dot(-n,normalize(sun)),0.,1.), away=1.-clamp(abs(dot(n,v)),0.,1.);
        vec3 syrup=vec3(.999,.42,.104);
        vec3 skin=glassBody(n,v,sh)+syrup*(.21*light+.09*pow(away,1.6)+.03)+syrup*vec3(.713,.83,.93)*pow(away,3.35)*.5;
        h=mix(skin,h,smoothstep(.02,.34,q.x));
    }
    if(k==92) {
        float vein=exp(-22.*abs(q.x+.04*sin(8.*q.y)));
        h=mix(C*.20+vec3(.98,.84,.88),C*(.82+.22*q.y),smoothstep(-.80,.45,q.y))*(.74+.36*dif)+vec3(.47,.23,.36)*(.62*f+.55*vein+pow(spec,11.));   // pale at the stalk, shaded so the flutter reads
    }
    if(k==95){
        // forged steel: a dark mirror with hard strip-light reflections, a frosted temper line and a razor of light
        float s=clamp(q.y*.5+.5,0.,1.), across=q.x+1.6*s*s;
        vec3 r=reflect(-v,n);
        vec3 env=mix(vec3(.040,.030,.075),vec3(.20,.165,.31),smoothstep(-.55,.15,r.y));
        env=mix(env,vec3(.46,.36,.52),smoothstep(.22,.75,r.y));
        env+=vec3(.85,.78,.95)*pow(max(0.,1.-abs(r.x*.8+r.y-.35)*5.),4.)+vec3(.9,.5,.6)*pow(max(0.,1.-abs(r.x*.6-r.z*.5+r.y+.30)*7.),4.);
        float wave=.26+.13*sin(s*41.+P.x*3.)+.07*sin(s*97.+2.)+.035*sin(s*233.);
        float temper=smoothstep(wave-.025,wave+.025,across);
        float grain=.86+.28*noise(vec2(across*9.+P.x*3.,s*190.));
        float along=.55+.45*sin(s*5.2-t*1.3+P.x*.7);                               // the reflection slides as it rises
        h=mix(env*mix(vec3(.80,.78,.90),C,.10)*grain*(.7+.6*along),(env*.5+vec3(.34,.31,.44))*grain*(.6+.8*along),temper);
        h+=vec3(.9,.85,1.)*exp(-pow((across-wave)*26.,2.))*.55;                    // the bright line of the temper
        h+=mix(C,vec3(1.),.35)*smoothstep(.90,.985,across)*2.3;                    // the honed edge
        h+=C*pow(f,4.)*.7;
        h+=vec3(1.,.93,.98)*pow(spec,90.)*3.5;
        h+=vec3(1.6,1.3,1.45)*exp(-pow((s-fract(t*.62+P.x*.47+P.z*.31))*48.,2.))*.6;
        h+=vec3(.45,.40,.55)*smoothstep(.05,.0,abs(across+.24));                   // ridge line
    }
    if(k==97){
        // gilded armour: a mirrored sunset in the gold, engraved scrollwork and a travelling glint
        vec3 rn=dot(n,v)<0.?-n:n;
        vec3 r=reflect(-v,rn);
        vec3 env=mix(vec3(.10,.045,.16),vec3(.55,.30,.34),smoothstep(-.6,.2,r.y));
        env=mix(env,vec3(1.35,1.06,.70),smoothstep(.10,.70,r.y));
        env+=vec3(1.2,.95,.65)*pow(max(0.,1.-abs(r.x*.7+r.y-.42)*3.),5.);
        float bw=max(fwidth(q.y),.004);
        float band=min(abs(abs(q.y)-.56),abs(abs(q.y)-.43)*1.7);
        float cut=1.-smoothstep(.016,.016+bw*1.5,band);
        h=C*(.22+.42*dif*sh+.62*env)+env*C*.35;
        h*=1.-.42*cut;
        h+=vec3(1.,.86,.55)*cut*pow(max(0.,r.y),2.)*.55;
        h+=vec3(1.,.93,.78)*pow(max(0.,dot(rn,normalize(l+v))),70.)*1.7;
        h+=vec3(.62,.50,1.)*pow(1.-abs(dot(rn,v)),3.)*.75;
        h+=vec3(1.3,1.05,.7)*exp(-pow((fract(q.x*.35+q.y*.22-t*.55)-.5)*14.,2.))*.35;
    }
    if(k==88||k==89){
        // sword steel: 89 is the black blade (dark mirror), 88 the pale crystal one; C is the colour of the light it holds
        float u=clamp(q.y*.5+.5,0.,1.), a=abs(q.x)/max(.05,(1.-.12*u));
        vec3 r=reflect(-v,n);
        vec3 env=mix(vec3(.05,.04,.09),vec3(.30,.24,.42),smoothstep(-.5,.2,r.y));
        env=mix(env,vec3(.85,.66,.80),smoothstep(.25,.8,r.y));
        env+=vec3(1.,.92,1.)*pow(max(0.,1.-abs(r.x*.7+r.y-.3)*4.),5.);
        float grain=.88+.24*noise(vec2(q.x*7.,u*170.));
        h=k==89? env*vec3(.22,.20,.30)*grain+vec3(.006,.004,.014)
               : mix(env*.75,vec3(.62,.84,1.),.45)*grain+C*.10;
        float fuller=1.-smoothstep(.10,.22,abs(q.x));
        h*=1.-.30*fuller;
        h+=C*fuller*(.20+.22*sin(u*38.-t*5.))*step(.03,u)*(1.-smoothstep(.62,.74,u));     // light running up the groove
        h+=C*smoothstep(.62,.99,a)*(1.5+.35*sin(u*21.+t*7.));                             // the glowing edges
        h+=C*pow(f,3.)*1.1+vec3(1.)*pow(spec,80.)*2.6;
        h+=vec3(1.3,1.15,1.35)*exp(-pow((u-fract(t*.55+P.x*.23))*34.,2.))*.7;             // a glint sliding along
    }
    if(k==101){
        // sword furniture: a winged cross guard in bevelled steel, engraved scrollwork inlaid with the blade's light
        float ax=min(abs(q.x),1.), lift=.62*pow(ax,2.6);
        float half_=.50*pow(1.-ax,.8)+.13*(1.-ax*ax)+.035+.10*exp(-pow((ax-.82)/.09,2.));
        float w_=(q.y-lift)/max(half_,.03);
        float black=1.-step(.5,C.r);
        vec3 inlay=mix(vec3(.25,.92,1.),vec3(.66,.36,1.),black);
        vec3 r=reflect(-v,n);
        vec3 env=mix(vec3(.06,.045,.10),vec3(.34,.27,.45),smoothstep(-.55,.15,r.y));
        env=mix(env,vec3(1.02,.80,.74),smoothstep(.15,.75,r.y));
        env+=vec3(1.,.94,.96)*pow(max(0.,1.-abs(r.x*.8+r.y-.35)*3.6),4.)*1.1;
        float brushed=.86+.28*noise(vec2(q.x*150.,w_*5.+q.z*4.));
        float pits=.90+.20*noise(vec2(q.x*31.,w_*17.+q.z*9.));
        vec3 steel=env*mix(vec3(.80,.86,.98),vec3(.24,.21,.32),black)*brushed*pits*(.66+.70*dif)+mix(vec3(.05,.07,.13),vec3(.02,.01,.04),black);
        vec3 gold=(dot(env,vec3(.3,.6,.1))*.85+.12)*vec3(1.38,.92,.30)*(.50+.80*dif)*(.85+.15*brushed)+vec3(.09,.04,.005);
        float bevel=smoothstep(.56,.66,abs(w_))+smoothstep(.80,.86,ax);
        float seam=exp(-pow((abs(w_)-.56)*16.,2.))+exp(-pow((ax-.80)*40.,2.));
        float swirl=sin(q.x*19.+2.4*sin(w_*5.5+q.x*6.))*sin(w_*6.5-2.0*sin(q.x*13.));
        float groove=(1.-smoothstep(.05,.17,abs(swirl)))*(1.-clamp(bevel,0.,1.))*smoothstep(.10,.20,ax);
        h=mix(steel,gold,clamp(bevel,0.,1.));
        h*=1.-.45*clamp(seam,0.,1.);
        h=mix(h,inlay*(.55+.35*sin(t*5.-ax*9.)),groove*.85);
        h+=inlay*exp(-ax*ax*9.)*smoothstep(-.3,1.,w_)*.55;                      // the blade's light spilling onto the throat
        h+=mix(vec3(1.),vec3(1.,.82,.5),clamp(bevel,0.,1.))*(pow(spec,70.)*2.2+pow(spec,12.)*.14);
        h+=mix(vec3(.55,.62,1.),inlay,.5)*pow(f,3.)*.75;
    }
    if(k==96){
        // silk-wrapped grip: dark braid with the pale diamonds showing through
        float a_=atan(q.z,q.x)/6.2831853;
        float u_=fract(q.y*4.5+a_*3.), w_=fract(q.y*4.5-a_*3.);
        float diamond=step(.62,u_)*step(.62,w_);
        h=mix(C*(.35+.45*dif),vec3(.86,.78,.70)*(.45+.6*dif),diamond)+pow(spec,30.)*.25+C*pow(f,2.)*.5;
    }
    if(k==7||k==26)h=C*(1.+.46*pow(f,1.4))+vec3(.18,.08,.005)*max(n.y,0.);
    if(k==8)h=C*(1.15+.35*abs(n.y))+vec3(.36,.81,1.)*pow(f,1.25)+pow(spec,28.);
    if(k==9)h=C*(.86+.14*q.y)+vec3(.14,.04,.09)*pow(f,2.4)+.066*max(0.,n.y)+vec3(.077,.034,.0)*cos(17.*q.x)*(.5+.5*q.y);

    if(k==66){
        // Subsurface warm backlight, raised ribs and fine, branching veins.
        vec2 plane=vec2(abs(q.x),-q.z);
        float len=length(plane);
        float vein=0.;
        float branches=0.;
        for(int j=0;j<4;j++){
            float theta=j==0?0.:(j==1?.743:(j==2?1.513:2.27));
            vec2 axis=vec2(sin(theta),cos(theta));
            float u=dot(axis,plane),v=abs(plane.x*axis.y-plane.y*axis.x);
            float dist=abs(fract((u-.76*v)*10.8)-.5);
            if(u>0.){
                vein=max(vein,1.-smoothstep(.001,.014*(1.23-.77*u),v));
                branches=max(branches,(1.-smoothstep(.005,.066,dist))*(1.-smoothstep(.09,.24,v)));
            }
        }
        float speck=noise(plane*53.)*.154+fb(plane*6.194)*.29;
        float hot=clamp(.159+.764*len+speck-.237*q.x,0.,1.);
        h=mix(vec3(1.03,.341,.017),vec3(.748,.022,.009),smoothstep(.368,1.,hot));
        h+=vec3(.22,.107,.036)*(noise(q.xz*39.)-.26)+.137*abs(dot(n,l));
        h+=vec3(.128,.256,.082)*(vein+.334*branches);
        h+=vec3(.126,.087,.02)*pow(1.-abs(dot(n,v)),3.);
    }
    if(k==68){
        float along=q.y*6.-t*21.;
        float foam=noise(vec2(q.x*4.+q.z*2.,along))+.17*sin(q.x*7.+q.z*5.+along);
        h=mix(vec3(.008,.367,.95),vec3(.254,.94,1.08),smoothstep(.06,.86,foam));
        h+=vec3(.617,.78,1.)*(.84*pow(f,1.13)+.76*smoothstep(.807,.913,foam));
    }
    if(k==67){
        float u=q.x, section=max(.001,pow(max(0.,1.-u*u),.81));
        float along=(q.y+.53*u*u)/section;
        float swash=fb(vec2(abs(u)*11.-t*9.,along*7.+u*4.+.42*sin(t*8.+u*26.)));
        float crest=smoothstep(-.014,.022,along);
        float seam=1.-smoothstep(.008,.021,abs(along+.092-.015*sin(12.*u+9.*t)-swash*.024));
        float edge=smoothstep(.095,.154,-along);
        h=mix(vec3(.021,.128,.586),vec3(.016,.771,1.12),swash+.25);
        h+=vec3(.104,.29,.33)*smoothstep(.44,.641,swash);
        h+=vec3(.17,.35,.473)*pow(1.-abs(dot(n,v)),1.96);
        h=mix(h,vec3(1.37,1.83,2.1),crest);
        h+=vec3(.384,.816,.972)*(seam+.538*edge);
    }
    if(k==71){
        // Staggered scallops on a continuously bent spine, with a gold underside.
        vec2 tile=vec2(q.x*20.,atan(q.z,q.y)*1.909859);
        tile.x+=.5*mod(floor(tile.y),2.);
        vec2 scaleCell=fract(tile);
        float ridge=fract(scaleCell.x+.32*pow(2.*scaleCell.y-1.,2.));
        float glow=smoothstep(.79,1.,ridge);
        float gold=smoothstep(.65,.88,-q.y);
        h=mix(vec3(.523,.018,.037),vec3(1.19,.207,.025),.23+.46*ridge+.23*dif);
        h=mix(h,vec3(1.276,.694,.123),gold*.93);
        h+=vec3(.612,.371,.044)*glow+vec3(.53,.18,.012)*f*f;
    }
    if(k==72){
        h=C*(.72+.37*dif+.15*abs(n.y))+vec3(.36,.118,.018)*pow(f,2.)+.28*pow(spec,14.);
    }
    if(k==73){
        float tongue=fb(q.xy*vec2(2.5,1.29)+vec2(2.*q.z,t*4.6));
        float core=smoothstep(.131,.922,.62-.38*q.y+.49*(tongue-.5));
        h=mix(vec3(.992,.048,.012),C,core);
        h+=vec3(.723,.452,.013)*smoothstep(.38,.72,core)+vec3(.39,.19,.015)*pow(f,1.68);
    }
    if(k==69){
        // Fast, long blue channels under a second layer of aerated foam.
        vec2 radial=q.xz;
        float a=atan(radial.y,radial.x);
        float lift=P.y*1.27-17.6*t;
        float band=sin(7.*a+P.y*1.25-14.*t+.45*sin(3.*a+lift));
        float jet=fb(vec2(5.*a+.56*sin(lift),lift*.71));
        float bubbles=noise(vec2(19.*a,P.y*4.6-55.*t));
        float crest=smoothstep(.77,.979,q.y+.12*bubbles);
        float glint=smoothstep(.758,.902,jet*.58+.31*(band+1.));
        h=mix(vec3(.009,.092,.643),vec3(.011,.635,1.27),clamp(.95*jet+.35*band+.21,0.,1.));
        h+=vec3(.168,.603,.714)*pow(1.-abs(dot(n,v)),1.91);
        h+=vec3(.514,.68,.88)*(glint+smoothstep(.811,1.,bubbles)*.61);
        h=mix(h,vec3(.788,1.192,1.4),crest*.92);
    }
    if(k==64){
        float flame=fb(P.xy*vec2(1.48,.65)+vec2(P.z+t*1.55,-t*5.41));
        h=mix(vec3(.706,.04,.051),C,.43+.52*flame);
        h+=vec3(.75,.441,.067)*smoothstep(.33,.75,flame-.192*q.y);
        h+=vec3(.411,.165,.037)*pow(f,1.7);
    }
    if(k==65){
        vec2 p=vec2(P.x+P.z*.276,P.z+P.y*.772)+vec2(-t*.17,t*.27);
        float fogroll=fb(p*.96+.641*noise(p*1.43+1.91*t));
        float cover=fb(p*3.2+2.4*fogroll);
        float gaps=fb(p*7.-fogroll*1.877);
        float edge=clamp((f-.18)*.61,0.,.67);
        if(.54*fogroll+.32*cover+.14*gaps < .13+edge*.72)discard;
        float warmth=1.-smoothstep(.1,4.84,length(P-magic));
        float light=clamp(.215+.15*n.y+.559*fogroll+.53*(cover-.52)+.38*warmth,0.,1.);
        h=mix(vec3(.089,.032,.178),vec3(.924,.44,.362),smoothstep(.24,.81,light));
        h+=vec3(1.,.576,.235)*(warmth+.096)*smoothstep(.39,.82,light);
        h+=vec3(.94,.324,.167)*smoothstep(.56,.91,gaps+.41*warmth)*edge;
    }
    if(k==62){
        vec3 qq=q*1.79;
        float vein=fb(qq.xy*3.61+2.76*qq.z+vec2(.041,-.115)*t)+.43*noise(qq.zy*5.98);
        float magma=sin(7.36*qq.y+4.13*qq.z+t*4.51+vein*2.47);
        float lava=1.-smoothstep(.018,.077,abs(vein-.725));
        float cool=.26+.74*sh*dif;
        h=vec3(.143,.064,.149)*cool+.089*noise(q.xz*45.+q.y*34.);
        h+=vec3(1.86,.298,.012)*lava*(.84+.28*magma);
        h+=vec3(1.08,.595,.018)*pow(lava,4.)*smoothstep(-.7,.95,magma);
        h+=vec3(.436,.058,.019)*exp(-abs(vein-.725)*8.);
        h+=vec3(1.33,.173,.037)*pow(f,.9);
        h+=vec3(1.43,.42,.057)*pow(max(0.,-n.y),2.1);
        // The water edge reaches the near side before the two halves separate.
        if(t>20.166&&t<20.723){
            vec2 stepDir=vec2(-.57346,.81923);
            float x=dot(P.xy-magic.xy,stepDir.yx*vec2(1.,-1.));
            float y=dot(P.xy-magic.xy,stepDir);
            float f=smoothstep(20.196,20.449,t);
            float hit=smoothstep(.0,.074,t-20.166-.028*abs(x))*(1.-smoothstep(20.521,20.723,t));
            float cut=abs(y+.061*x*x+.074*noise(vec2(x*22.1,3.6))-.033);
            float gap=.852*smoothstep(20.361,20.498,t)*(1.-smoothstep(20.635,20.718,t));
            if(cut<gap) discard;
            cut-=gap;
            float soft=exp(-cut*5.77);
            h=mix(h,vec3(.05,.44,.99),.97*hit*soft);
            h+=hit*(vec3(.03,.641,1.32)*soft+vec3(.915,1.28,1.55)*(1.-smoothstep(.021,.056+.082*f,cut)));
        }
    }
    if(k==12){
        vec2 u=P.xz;
        float dist=length(u-magic.xz);
        float rip=cos(15.*dist-8.*t)*exp(-1.04*dist)*.37;
        vec3 wave=vec3(0.);
        vec2 tilt=-wave.gb*.74;
        float crest=0.;
        if(playhead>2.39 && playhead<4.47){
            crest=3.9*smoothstep(.07,.26,P.y)*(.48+.66*noise(12.*u+t));
            tilt.y+=crest*.413*sign(P.z);
        }
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            vec2 delta=u-w.xy;
            float a=length(delta)-w.z*2.8;
            float env=exp(-4.6*a*a-1.9*w.z)*w.w;
            tilt+=delta/(length(delta)+.0001)*env*cos(11.*a);
            crest+=env*smoothstep(.50,.97,sin(16.*a));
        }
        float splash=max(0.,t-18.346);
        float rho=dist-.153-splash*1.071;
        float ring=exp(-24.*rho*rho)*cos(47.*rho)*smoothstep(18.346,18.397,t)*(1.-smoothstep(18.596,19.295,t));
        if(t>18.346 && t<19.295){
            tilt+=.116*ring*(u-magic.xz)/(.001+dist);
        }
        vec2 surf=vec2(noise(u*vec2(1.6,10.)+t*.62),noise(u*vec2(2.,7.)-t*.6))-.5;
        vec2 uv=gl_FragCoord.xy/resolution;
        uv.y=1.-uv.y;
        uv+=.026*tilt+surf*vec2(.023,.052)+vec2(0.,.011)*(rip+ring*2.);
        vec3 refl=texture(mirrorTex,clamp(uv,.001,.999)).rgb;
        vec3 dir=refract(-v,normalize(vec3(tilt.x*.27+surf.x*.12,1.,tilt.y*.27+surf.y*.12)),.75);
        vec2 bed=u+dir.xz*1.27/(-dir.y+.001);
        float caustic=pow(max(0.,1.-abs(noise(bed*3.2+surf*.17+t*.14)-.49)*8.),2.);
        vec3 floorCol=vec3(.085,.215,.347)*(.63+.33*sh+.31*noise(bed))+.067*caustic;
        h=mix(floorCol,refl,.384+.52*pow(f,2.5))+.215*vec3(.57,.94,1.)*crest+.23*vec3(.51,.94,.99)*max(0.,wave.r*4.);
        h+=vec3(.08,.23,.24)*max(0.,ring+.32*rip);
        h+=vec3(.41,.528,.623)*pow(max(ring,0.),5.)+vec3(.144,.34,.438)*pow(max(-ring,0.),5.);
        h+=vec3(1.2,.91,.58)*smoothstep(.355,.5,surf.x)*smoothstep(.1,.37,surf.y);
        vec2 lab=u-vec2(-.15,.0);
        float a=atan(lab.y,lab.x);float s=length(lab);
        float filigree=hairline(s-3.54,.017)+hairline(s-3.64,.01)+hairline(s-3.15,.013);
        filigree+=hairline(s-3.35,.09)*step(.923,cos(72.*a))+.58*hairline(s-2.87-.325*cos(a*8.),.024);
        float macro=smoothstep(17.18,17.32,t)*(1.-smoothstep(18.76,18.89,t));
        h+=vec3(.84,.64,.312)*filigree*.71*(1.-.97*macro);
        h+=vec3(.03,.35,.61)*crest;
        h*=1.-.43*eclipsed;
        n=vec3(0.,1.,0.);
    }
    if((k<100||k==107)&&k!=86&&k!=90&&k!=11&&k!=15&&k!=9&&k!=7&&k!=18&&k!=24&&k!=25){
        // loose stone takes a technique's light only on the faces turned to it, so its own colour and shadow stay
        float loose=k==6?1.:0.;
        h+=vec3(1.,.51,.13)*flare*fall(magic)*mix(.15+.45*max(0.,dot(n,normalize(magic-P))),.26*pow(max(0.,dot(n,normalize(magic-P))),3.),loose);
        h+=vec3(1.,.19,.034)*blue*fall(red)*mix(.24+.68*max(0.,dot(n,normalize(red-P))),.30*pow(max(0.,dot(n,normalize(red-P))),3.),loose);
        h+=vec3(.07,.59,.96)*blue*fall(ice)*mix(.58,.14,loose);
    }
    if(k==12 && playhead>11.49 && playhead<14.887){
        vec2 umbra=P.xz-vec2(-13.+12.*smoothstep(11.49,14.21,playhead),-.1);
        float radius=1.+5.84*smoothstep(11.79,14.481,playhead);
        h*=1.-.519*(1.-smoothstep(radius,radius+1.371,length(umbra)))*(1.-smoothstep(14.12,14.887,playhead));
    }
    if(k==6||k==12||k==9||k==18||k==5){
        vec2 d1=(P-source0).xz,d2=(P-source1).xz;
        h*=1.-.44*exp(-dot(d1,d1)*3.6-1.53*max(0.,source0.y-P.y-.4))-.39*exp(-dot(d2,d2)*3.65-1.53*max(0.,source1.y-P.y-.4));
    }
    if(k>=40&&k<=47)h=glassBody(n,v,sh);
    if(k==40&&press.w>0.){
        // squeezed under the drum: shaded where it meets the ground, dense where the weight sits, swollen and
        // glossy to either side, with folds in the skin running away from the load
        float off_=q.x+.15, load=exp(-off_*off_/.16), side_=smoothstep(.18,.34,abs(off_))*(1.-smoothstep(.55,.82,abs(off_)));
        float fold=pow(.5+.5*sin(abs(off_)*30.+q.y*6.),3.)*side_;
        float form=(.40+.56*smoothstep(-.45,.60,q.y))*(1.-.46*load)*(1.-.22*fold);
        h*=mix(1.,form,press.w);
        float crest=exp(-pow((q.y-.50)/.10,2.))*smoothstep(.34,.62,abs(off_))*(1.-smoothstep(.72,.92,abs(off_)));
        h+=vec3(1.,.72,.64)*crest*.42*press.w;
    }
    if(k==47){
        h+=vec3(.128,.347,.461)*pow(1.-abs(dot(n,v)),1.45);
        h=mascot(h,q,1);
    }
    vec3 mist=mix(vec3(.313,.308,.558),vec3(1.01,.683,.593),smoothstep(-.79,.01,-v.y)*.88+.05);
    float fog=1.-exp(-.00119*pow(max(d-7.,0.),2.));
    if(k==83){
        h=mix(vec3(.009,.004,.019),vec3(1.44,.016,.063),smoothstep(.21,.463,f));
        fog=0.;
    }
    if(playhead>25.14 && (k==5||k==6||k==17||k==18)){
        float dusk=smoothstep(25.14,29.87,playhead);
        h=mix(h,h*vec3(1.14,.832,.797)+vec3(.31,.101,.031)*pow(f,2.),.893*dusk);
    }
    if(k==85){
        // Only the grazing shell and caustic seams refract light into the lens.
        float facing=abs(dot(n,normalize(eye-P)));
        float ridge=sin(17.*q.y+7.*q.x+8.*t+2.7*sin(7.*q.z-t*5.));
        float silk=ridge*.127+facing;
        if(facing>.312 && (abs(silk-.406)>.009 || facing>.451)) discard;
        vec3 sheen=mix(vec3(1.25,.489,.176),vec3(.389,.86,1.43),smoothstep(-.74,.71,q.x));
        h=sheen*(1.04+.46*ridge)+vec3(.537,.264,.593)*pow(1.-facing,6.);
    }
    if(k==62)fog*=.21;
    if(k==81||k>=40&&k<=46)fog*=.41;
    if(k==11||k==7||k==24)fog*=.62;
    h*=1.-.53*eclipsed*float(k<=6||k==9||k==17||k==87||k==107);
    if(k==1||k==2||k==3||k==13||k==14||k==15||k==16||k==19||k==20||k==21||k==84||k==87||k==107||k==101||k==81||(k>=40&&k<=47)){
        float key=dot(n,keyw),edge=clamp(f,0.,1.);
        h*=mix(vec3(1.),mix(vec3(.73,.70,.93),vec3(1.04,1.01,.98),smoothstep(-.75,.45,n.y*.7+key*.55)),air);   // cool underside
        h+=vec3(1.45,.68,.28)*pow(edge,2.1)*smoothstep(-.30,.45,key)*1.2*air;        // sunset rim
        h+=vec3(.20,.32,.98)*pow(edge,2.4)*smoothstep(.0,-.7,key)*.40*air;          // sky filling the far side
        vec3 L=fxl.xyz-P;float ld=max(length(L),1e-3),face=dot(n,L/ld);
        h+=fxc*fxl.w*(.22*max(face,0.)+1.2*pow(edge,1.8)*max(face+.35,0.))*9./(3.+ld*ld*.5);
    }
    h=mix(h,mist*(1.-.64*eclipsed),fog);
    if(k==12&&d>12.)h=mix(h,atmosphere(normalize(P-eye)),smoothstep(24.,42.,d));
    if(any(isnan(h)) || any(isinf(h))) h=vec3(.24,.49,.71);
    if(sliced){
        float edge=exp(-(dot(P,cut.xyz)-cut.w)*17.);                       // the cut glows along its outline
        if(dot(N,eye-P)<0.)h=mix(vec3(.30,.62,1.05),vec3(.80,.95,1.15),edge)+edge*.9;      // and shows solid jelly inside
        else h+=vec3(.80,.95,1.2)*edge*3.4;
    }
    pixel=vec4(clamp(h,vec3(0.),vec3(36.)),1);
    if(veil>0.) pixel*=veil;
}
"""
PV = """#version 330
in vec4 ps,motion;
in vec4 tint;
in vec3 meta;
out vec4 col;
out vec3 info;
uniform mat4 vp;
void main(){
    vec3 x=ps.xyz;
    col=tint;info=meta;
    if(meta.x>3.5 && meta.x<5.5){
        float a=motion.w;
        vec3 vel=motion.xyz;
        float gravity=meta.x<4.5?12.8:7.2;
        float drag=meta.x<4.5?.95:.47;
        x+=vel*((1.-exp(-drag*a))/drag)-vec3(0.,.5*gravity*a*a,0.);
        vel=vel*exp(-drag*a)-vec3(0.,gravity*a,0.);
        vec4 v0=vp*vec4(x,1),v1=vp*vec4(vel,0);
        vec2 slope=(v1.xy*v0.w-v0.xy*v1.w)*vec2(1.7778,1.);
        info.y=atan(slope.y,slope.x);
        info.z=.96+min(3.9,.39*length(vel));
        if(x.y<.004){gl_Position=vec4(0.,0.,0.,-1.);return;}
    }
    gl_Position=vp*vec4(x,1);gl_PointSize=ps.w;
}
"""
PG = """#version 330
layout(points) in;
layout(triangle_strip,max_vertices=4) out;
in vec4 col[];
in vec3 info[];
out vec2 uv;
flat out vec4 c;
flat out int kind;
flat out float seed;
flat out float rad;
uniform float zoom;
void main(){
    vec4 p=gl_in[0].gl_Position;
    if(p.w<.08)return;
    int k9=int(info[0].x+.5);
    float sd=info[0].y,a=k9==9?0.:info[0].y;      // a dust cloud keeps its light side up; its angle is a shape seed
    mat2 m=mat2(cos(a),sin(a),-sin(a),cos(a));
    for(int j=0;j<4;j++){
        uv=vec2((j&1)*2-1,(j>>1)*2-1);
        vec2 xy=m*(uv*vec2(info[0].z,1.))*gl_in[0].gl_PointSize*zoom;
        gl_Position=p+vec4(xy*vec2(.5625,1.),0,0);
        c=col[0];kind=k9;seed=sd;rad=gl_in[0].gl_PointSize;
        EmitVertex();
    }
    EndPrimitive();
}
"""
PF = """#version 330
in vec2 uv;
flat in vec4 c;
flat in int kind;
flat in float seed;
uniform vec3 sunv;
out vec4 pixel;
float hs(float n){return fract(sin(n)*43758.5453);}
float vn2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float n=i.x+i.y*57.;
    return mix(mix(hs(n),hs(n+1.),f.x),mix(hs(n+57.),hs(n+58.),f.x),f.y);}
flat in float rad;
uniform sampler2D landz;uniform vec2 res;uniform float soft;
// Impact smoke ray marched through the sprite as a ball of turbulent vapour: it shades itself toward
// the sun, glows thin at its lit edges, and melts into the ground it meets.
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float n=i.x+i.y*57.+i.z*113.;
    return mix(mix(mix(hs(n),hs(n+1.),f.x),mix(hs(n+57.),hs(n+58.),f.x),f.y),
               mix(mix(hs(n+113.),hs(n+114.),f.x),mix(hs(n+170.),hs(n+171.),f.x),f.y),f.z);}
float vapour(vec3 p,vec3 so,float age,bool fine){
    float r=length(p);if(r>=1.)return 0.;
    vec3 q=p*2.3+so+vec3(0.,-age*1.2,age*.8);
    vec3 warp=vec3(n3(q*.8),n3(q*.8+5.2),n3(q*.8+9.7))-.5;
    q+=warp*1.7;
    float f=n3(q)*.56+n3(q*2.13+7.)*.29;
    f+=fine?n3(q*4.7+19.)*.15:.075;
    float body=1.-length(p+warp*.5)*1.15;
    return clamp((body+(f-.5)*2.5-age*.45)*2.6,0.,1.)*(1.-smoothstep(.80,1.,r));
}
vec4 dust(){
    float r2=dot(uv,uv);if(r2>=1.)discard;
    float age=1.-clamp(c.a,0.,1.),fade=clamp(c.a*1.5,0.,1.);
    if(soft>.5){                                                     // no hard seam where smoke meets stone
        float z=texture(landz,gl_FragCoord.xy/res).r;
        float gap=.07/(1.-z*.999)-.07/(1.-gl_FragCoord.z*.999);
        fade*=smoothstep(-rad*.55,rad*.35,gap);}
    if(fade<.01)discard;
    vec3 so=vec3(seed*19.7,seed*7.3,seed*13.1);
    vec3 L=normalize(sunv+vec3(0.,.8,.35));
    float half_=sqrt(1.-r2),dt=2.*half_/18.;
    float jit=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233))+seed)*43758.5453);
    vec3 shade=c.rgb*vec3(.20,.15,.23),lit=c.rgb*vec3(1.12,.90,.70),sum=vec3(0.);
    float T=1.;
    for(int i=0;i<18;i++){
        vec3 p=vec3(uv,half_-(float(i)+jit)*dt);
        float d=vapour(p,so,age,true);if(d<.004)continue;
        float od=vapour(p+L*.16,so,age,false)*.20+vapour(p+L*.44,so,age,false)*.34;
        float light=exp(-od*5.5);
        vec3 col=mix(shade,lit,light)*(.72+.28*(1.-exp(-d*5.)));
        col+=c.rgb*vec3(.05,.09,.20)*clamp(.5+.6*p.y,0.,1.);         // cool sky from above
        float a=1.-exp(-d*dt*6.5);
        sum+=T*a*col;T*=1.-a;if(T<.03)break;
    }
    float alpha=(1.-T)*fade*.96;
    if(alpha<.008)discard;
    sum*=fade*.96;
    sum+=c.rgb*vec3(.50,.32,.18)*T*alpha*(.35+.65*clamp(-sunv.z,0.,1.));   // light coming through the thin edge
    return vec4(sum,alpha);
}
void main(){
    if(kind==9){pixel=dust();return;}
    float r=length(uv);if(r>1.)discard;
    float a=exp(-5.*r*r)*(1.-r);
    if(kind==1){                                          // a glint: hot centre and four tapering needles of light
        float w=max(.028,fwidth(uv.y)*1.1),h=max(.028,fwidth(uv.x)*1.1);
        a+=1.25*(exp(-uv.y*uv.y/(w*w))*pow(max(1.-abs(uv.x),0.),2.6)+exp(-uv.x*uv.x/(h*h))*pow(max(1.-abs(uv.y),0.),2.6))
          +.44*exp(-68.*r*r)+.30*exp(-16.*r*r);
    }
    if(kind==2)a=.71*smoothstep(1.,.8,r)+.31*exp(-85.*(r-.83)*(r-.83));
    if(kind==3)a=exp(-90.*uv.y*uv.y)*(1.-abs(uv.x));
    if(kind==4){
        float rim=smoothstep(.5,.86,r);
        a=(.081+.5*rim+1.25*exp(-21.*dot(uv-vec2(.23,.42),uv-vec2(.23,.42))))*(1.-smoothstep(.86,.98,r));
    }
    if(kind==5)a=exp(-6.*uv.y*uv.y)*(1.-abs(uv.x));
    // Separate lobes and an incised tip for the small, distant petal blades.
    if(kind==8){
        float rim=1.-smoothstep(.75,.98,r);
        float f=.92+.08*sin(uv.x*11.+sin(uv.y*9.));
        float alpha=c.a*rim;
        pixel=vec4(c.rgb*(f-.34*max(0.,-uv.y))*alpha,alpha);
        return;
    }
    if(kind==7){
        vec2 q=uv;
        float d=length(vec2(q.x*(1.42-.37*q.y),q.y+.24*exp(-abs(q.x)*10.)));
        float alpha=c.a*(1.-smoothstep(.80,.96,d));
        pixel=vec4((c.rgb+vec3(.4,.42,.26)*pow(d,3.))*alpha,alpha*.86);return;
    }
    if(kind==6){
        float swirl=sin(uv.x*8.+cos(uv.y*7.1))*.069+.036*cos(12.3*uv.y+3.6*uv.x);
        float opacity=c.a*(1.-smoothstep(.098,.94,r+swirl))*(.613+.166*uv.y);
        pixel=vec4(c.rgb*opacity,opacity);
        return;
    }
    pixel=vec4(c.rgb*c.a*a,0.);
}
""".replace("smoothstep(1.,.8,r)", "(1.-smoothstep(.8,1.,r))")
QUAD = """#version 330
out vec2 st;
void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,0,1);}
"""
POST = """#version 330
uniform sampler2D img,dep,sunDepth,otherView;
uniform vec3 shutter;
uniform int handoff;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time,beat,play;
uniform bool twoBeat;
in vec2 st;
out vec4 outp;
float wavefront(float hit,float dist){
    float dt=play-hit;
    if(dt<.0||dt>.331)return 0.;
    float df=dist-.041-dt*2.97;
    return (1.-smoothstep(.064,.319,dt))*exp(-df*df*239.);
}
void main(){
    float z=texture(dep,st).x;
    float d=.07/(1.-z*.999);
    float blur=clamp(abs(1.-focal/d)*aperture-.42,0.,4.);
    vec2 lens=st-.5;
    float rr=length(lens*vec2(1.77778,1.));
    float pressure=wavefront(4.11,rr)+wavefront(8.63,rr)+wavefront(16.64,rr)
                  +.43*wavefront(29.85,rr)+wavefront(34.394,rr);
    float heat=smoothstep(2.431,2.833,play)*(1.-smoothstep(4.783,5.178,play))
              +.863*smoothstep(30.01,30.67,play)*(1.-smoothstep(34.31,34.96,play));
    vec2 uv=st-lens*pressure*.143;
    if(heat>.0){
        vec2 freq=vec2(13.,23.)*st+play*vec2(1.6,-7.);
        vec2 shimmer=vec2(sin(freq.y+2.4*sin(freq.x)),cos(freq.x+2.91*cos(freq.y)));
        uv+=heat*vec2(.00030,.00042)*shimmer*smoothstep(.21,.69,st.y)*smoothstep(1.2,4.7,d);
    }
    uv=clamp(uv,.001,.999);
    vec3 r=textureLod(img,uv,blur).rgb;
    float rush=
   0.97*smoothstep(0.21,0.63,play)*(1.-smoothstep(1.23,1.49,play))+
   0.86*smoothstep(1.61,1.87,play)*(1.-smoothstep(2.43,2.71,play))+
   0.95*smoothstep(3.56,3.99,play)*(1.-smoothstep(6.16,6.69,play))+
   0.81*smoothstep(8.34,8.79,play)*(1.-smoothstep(9.66,10.11,play))+
   0.67*smoothstep(12.1,12.48,play)*(1.-smoothstep(13.68,13.94,play))+
   0.87*smoothstep(15.33,15.63,play)*(1.-smoothstep(16.3,16.6,play))+
   1.1*smoothstep(17.92,18.11,play)*(1.-smoothstep(18.62,19.09,play))+
   0.97*smoothstep(21.89,22.21,play)*(1.-smoothstep(23.48,23.91,play))+
   0.78*smoothstep(24.44,24.98,play)*(1.-smoothstep(29.38,29.92,play))+
   1.13*smoothstep(32.46,33.14,play)*(1.-smoothstep(33.86,34.04,play));
    if(rush>.01){
        float falloff=smoothstep(.236,.764,rr);
        vec2 motion=lens*rush*falloff;
        vec3 tail=vec3(0.);
        for(int j=1;j<=7;j++)tail+=textureLod(img,uv-motion*.027*float(j),max(.72,blur)).rgb;
        r=mix(r,tail/7.,.617*falloff*rush);
        float lane=atan(lens.y,lens.x)*69.;
        float tracer=fract(47.17*sin(floor(lane)*61.77));
        float run=fract(1.741*rr-play*6.481+tracer);
        float ink=(1.-smoothstep(.012,.152,abs(fract(lane)-.5)))*smoothstep(.774,1.,tracer);
        r+=vec3(.69,.831,1.)*ink*rush*falloff*run*run;
    }
    vec3 b=textureLod(img,uv,3.).rgb*.58+textureLod(img,uv,5.).rgb*.42;
    if(any(isnan(b)) || any(isinf(b))) b=vec3(.5);
    r+=.054*pressure*vec3(.855,.917,1.)+.033*max(vec3(0),b-.837);
    r+= .24*max(vec3(0),b-.71)+.037*b*b;
    vec3 shoulder=max(r-.82,vec3(0.));r=min(r,vec3(.82))+.18*(1.-exp(-shoulder*5.55));
    // Integrate sun visibility along a view ray, with a stratified per-pixel offset.
    float beam=0.,farD=min(15.,d);
    vec4 nearLS=fromClip*vec4(2.*st-1.,-1.,1.);
    vec4 farLS=fromClip*vec4(2.*st-1.,1.,1.);
    float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
    for(int j=0;j<10;j++){
        float s=.07+(float(j)+jitter)*farD*.1;
        vec3 uv=mix(nearLS.xyz/nearLS.w,farLS.xyz/farLS.w,(s-.07)/69.93)*.5+.5;
        if(max(abs(uv.x-.5),abs(uv.y-.5))<.499){
            float shine=smoothstep(uv.z-.004,uv.z+.004,texture(sunDepth,uv.xy).r);
            beam+=shine*(.32+.68*pow(.5+.5*sin(uv.x*37.+uv.y*21.),4.));
        }
    }
    r+=vec3(1.,.731,.403)*beam*(.00154+.00068*heat)*farD;
    r=mix(r,vec3(dot(r,vec3(.299,.587,.114))),-.081);
    r*=1.018-.45*dot(st-.5,st-.5);
    r+=.004*(fract(sin(dot(gl_FragCoord.xy,vec2(12.3145,78.233)))*4337.)-.5);
    float tense=smoothstep(19.316,19.462,time)*(1.-smoothstep(19.504,19.535,time));
    float kick=smoothstep(19.519,19.55,time)*(1.-smoothstep(19.55,19.71,time));
    float torn=smoothstep(19.906,19.973,time)*(1.-smoothstep(20.181,20.231,time));
    if(tense>0.) r*=mix(vec3(1.),vec3(.78,.87,.92),tense);
    if(kick+torn>.0001){
        // Short exposure centred on the launch, leaving the middle readable.
        vec2 source=mix(vec2(.397,.56),vec2(.411,.638),torn);
        vec2 v=st-source;
        float outer=smoothstep(.136,.543,length(v))*max(kick,torn);
        vec3 acc=vec3(0.);
        for(int j=1;j<=6;j++){
            vec2 samplePos=st-v*(float(j)*.027*outer);
            acc+=textureLod(img,clamp(samplePos,.002,.998),1.).rgb;
        }
        r=mix(r,acc/6.,.691*outer);
        float a=atan(v.y,v.x);
        float hash=fract(172.97*sin(floor(21.*a)*13.791));
        float edge=abs(fract(21.*a)-.5);
        float speed=(1.-smoothstep(.012,.047+min(.11,fwidth(edge)),edge))*step(.523,hash);
        r+=vec3(.103,.231,.3)*speed*outer*smoothstep(.192,.374+hash*.124,length(v));
    }
    float strike=smoothstep(20.207,20.238,time)*(1.-smoothstep(20.24,20.306,time));
    r+=vec3(.051,.167,.225)*strike;
    // The cut passes through the whole exposure. Ink in the shadows, invert
    // through the moving pressure front, then let the incandescent debris out.
    if(twoBeat && time>20.208 && time<20.564){
        float t=clamp((time-20.23)/.286,0.,1.);
        vec2 p=(st-.5)*vec2(1.77778,1.);
        vec2 dir=normalize(vec2(1.,.74));
        float u=dot(p,dir), v=dot(p,vec2(-dir.y,dir.x));
        float d=length(p),a=atan(p.y,p.x);
        float slice=v+.065*u*u+.014-.048*t;
        float rad=.018+1.1*pow(t,1.62);
        float front=rad-d+.013*sin(a*9.+d*16.)+.008*sin(a*19.);
        float wash=smoothstep(-.098,.067,front);
        float shock=exp(-abs(front)*32.)+.43*exp(-abs(front-.052)*112.);
        float reach=smoothstep(-.16,.064,t*2.56-.56-u);
        float width=.0025+.009*t+.052*smoothstep(.62,1.,t);
        float core=1.-smoothstep(.0,width,abs(slice));
        float halo=exp(-abs(slice)*19.)*(.33+.67*t);
        // Fine broken lines race across the face of the stone.
        float spoke=a*2.22817+.063*sin(d*48.+a*7.)+.016*sin(d*133.-a*11.);
        float fissure=abs(fract(spoke)-.5)*max(d,.02);
        float split=exp(-fissure*247.)*smoothstep(-.19,.019,front)*
                    (1.-smoothstep(.39,.72,d))*(.24+.76*shock);
        vec3 luma=vec3(.27,.61,.12);
        vec2 dx=vec2(.0011,0.),dy=vec2(0.,.00196);
        vec3 gx=textureLod(img,st+dx,1.).rgb-textureLod(img,st-dx,1.).rgb;
        vec3 gy=textureLod(img,st+dy,1.).rgb-textureLod(img,st-dy,1.).rgb;
        float edge=clamp(1.23*length(vec2(dot(gx,luma),dot(gy,luma))),0.,1.);
        float light=dot(clamp(r,0.,1.),luma);
        float ink=smoothstep(.27,.86,light);
        float ice=smoothstep(.13,.5,r.b-r.r+.12)*smoothstep(.52,.92,r.b);
        float tone=mix(.79*ink,.81*(1.-ink),wash);
        vec3 plate=mix(vec3(.019,.026,.105),vec3(.354,.747,1.),tone);
        plate+=vec3(.54,.74,.86)*(edge*.81+ice*.62);
        plate+=vec3(.217,.54,.82)*(shock*.64+split+halo*reach*1.78);
        plate+=vec3(.97,1.,1.)*core*reach;
        // Four beats, one continuous trajectory. Keep the slash white throughout.
        float paper=smoothstep(.19,.86,light);
        vec3 silver=vec3(.028+.77*paper+.41*edge+.44*ice);
        silver+=vec3(.8,.92,1.)*(core+.49*halo)*reach;
        vec3 printColor=mix(vec3(.045,.011,.104),vec3(1.,.922,.826),
                            1.-smoothstep(.18,.79,light));
        printColor+=vec3(.44,.12,.45)*edge+vec3(.38,.65,.92)*(shock+halo*reach+ice);
        printColor+=vec3(.91,.95,1.)*(split+core*reach);
        // Midway through a camera move a new material sweeps along the slash.
        // It changes hue and contour detail without adding another flash.
        vec3 glacier=plate;
        float ridge=clamp(edge+ice+core*reach,0.,1.);
        float offset=clamp(u,-.8,.8)*.13;
        float hatch=(.5+.5*sin(495.*(p.x-.47*p.y)))*(.09*(1.-paper));
        vec3 etched=mix(vec3(.032,.051,.17),vec3(.56,.767,.98),paper);
        etched+=vec3(.32,.64,.85)*ridge+vec3(.52,.77,.93)*(halo+core)*reach-hatch;
        vec3 teal=mix(vec3(.014,.061,.112),vec3(.08,.825,.727),tone);
        teal+=vec3(.58,.96,.93)*(ridge*.91+split+shock*.68+halo*reach);
        vec3 violet=mix(vec3(.056,.014,.19),vec3(.956,.672,.994),
                        1.-smoothstep(.19,.81,light));
        violet+=vec3(.22,.69,.93)*(ridge+.94*shock+split+halo*reach);
        violet+=vec3(.96,.22,.54)*edge*.42;
        silver=mix(silver,etched,smoothstep(.34,.66,beat-offset));
        plate=mix(plate,teal,smoothstep(1.36,1.64,beat+offset));
        printColor=mix(printColor,violet,smoothstep(2.33,2.66,beat-offset));
        plate=mix(silver,plate,smoothstep(.914,1.033,beat));
        plate=mix(plate,printColor,smoothstep(1.914,2.033,beat));
        float ignition=twoBeat?2.:3.;
        float heat=1.39*smoothstep(ignition-.114,ignition+.143,beat)-abs(slice)-.09*abs(u);
        vec3 ember=mix(vec3(.088,.012,.092),vec3(1.,.331,.041),ink);
        ember+=vec3(1.,.74,.25)*(.58*edge+halo+split+.55*shock);
        ember+=vec3(.93,.98,1.)*core;
        if(twoBeat){
            plate=glacier;
        }else{
            vec3 gold=mix(vec3(.138,.027,.06),vec3(1.,.702,.135),ink);
            gold+=vec3(1.,.81,.42)*(.77*edge+halo+split+shock*.72);
            gold+=vec3(.99,.99,1.)*core;
            ember=mix(ember,gold,smoothstep(3.24,3.67,beat-.34*abs(slice)));
        }
        plate=mix(plate,ember,smoothstep(-.044,.16,heat)*smoothstep(ignition-.094,ignition+.025,beat));
        if(beat>=0. && beat<4.){
            // A pressure ripple expands from the cut on each accent.
            float age=fract(twoBeat?.5*beat:beat);
            float wave=abs(d-.084-.843*(1.-pow(1.-age,2.)));
            float rim=exp(-wave*94.)+.26*exp(-wave*24.);
            vec3 hue=beat<1.?vec3(.93,.97,1.):beat<2.?vec3(.21,.82,1.):
                     beat<3.?vec3(.84,.54,1.):vec3(1.,.57,.18);
            if(twoBeat)hue=beat<2.?vec3(.26,.84,1.):vec3(1.,.67,.28);
            plate+=hue*(.52*rim*(1.-age)+.31*exp(-6.1*age-10.*abs(slice)));
        }
        // A short dark exposure at contact. Branches follow the opening,
        // with bright edges moving across the stone before the warm release.
        float stain=smoothstep(-.125,.08,beat)*(1.-smoothstep(.32,1.32,beat));
        float crawl=abs(fract(2.069*a+.063*sin(d*47.+3.*a)+.042*sin(d*84.-t*5.))-.5)*d;
        float fork=exp(-235.*crawl)*smoothstep(.01,.16,rad+.23-d);
        vec3 carbon=vec3(.032,.014,.079)+vec3(.38,.053,.067)*ink;
        carbon+=vec3(.92,.17,.058)*(edge*1.03+fork);
        carbon+=vec3(.87,.86,1.03)*(core*reach+.73*ice);
        plate=mix(plate,carbon,.91*stain);
        float returnColor=smoothstep(3.808,4.16,beat);
        float strength=smoothstep(-.21,.052,beat)*(1.-returnColor);
        r=mix(r,min(plate,vec3(1.)),strength);
    }
    // Each angle uses the same two-tone print. The geometry owns the
    // contour and colour boundaries. The grain stays finer than the blade.
    if(!twoBeat && beat>=-1.2001 && beat<3.9999){
        vec2 aspect=vec2(1.77778,1.);
        vec2 p=(st-.5)*aspect;
        float r0=length(p);
        float u=clamp((beat+1.2)/5.2,0.,1.);
        float phi=atan(p.y,p.x);
        vec3 weights=vec3(.238,.61,.152);
        float grain=fract(41.18*fract(dot(floor(st*vec2(766.,431.)),vec2(.11512,.09176))))-.5;
        vec2 nib=vec2(.00137,.00221);
        float scrape=sin(96.*phi+9.*r0)+.54*sin(153.*phi+29.*u+.65*sin(phi*64.));
        vec2 tip=clamp(st+nib*(.469*scrape+.835*grain),.001,.999);
        // Three short smears live on separate exposures of the moving cut.
        float exposure=floor(play*60.+.001);
        if(exposure==1155.||exposure==1156.||exposure==1165.){
            float mark=exposure==1155.?.29:(exposure==1156.?.135:-.216);
            float rake=p.y-.692*p.x;
            float drag=exp(-abs(rake)*5.37)*(.812+.19*sin(216.*rake+scrape));
            tip=clamp(tip-vec2(.787,.948)*mark*drag,.001,.999);
        }
        vec3 paint=textureLod(img,tip,.5).rgb;
        float key=dot(paint,weights);
        float blue=smoothstep(.179,.49,paint.b-paint.r)*smoothstep(.53,.95,paint.g);
        float low=dot(textureLod(img,st,3.67).rgb,weights);
        float g1=dot(textureLod(img,tip+nib.xy*vec2(1.,0.),1.).rgb-
                     textureLod(img,tip-nib.xy*vec2(1.,0.),1.).rgb,weights);
        float g2=dot(textureLod(img,tip+nib.xy*vec2(0.,1.),1.).rgb-
                     textureLod(img,tip-nib.xy*vec2(0.,1.),1.).rgb,weights);
        float line=length(vec2(g1,g2));
        float exposed=key+.82*(key-low)+.085*grain-.04*scrape*r0;
        float white=max(blue,smoothstep(.41,.482,exposed));
        float rim=smoothstep(.09,.33,line)*(1.-smoothstep(.34,.91,line));
        vec3 paper=vec3(.979,.955,.917)-.024*grain;
        vec3 black=vec3(.017,.008,.038)+.023*grain;
        vec3 crimson=vec3(.891,.034,.097);
        vec3 ink=mix(black,paper,white);
        ink=mix(ink,crimson,.64*rim*(1.-blue));
        // Broken dry-brush rays on the outer rim, never over the eye.
        float thrust=smoothstep(-.031,.058,beat)*smoothstep(.218,.787,r0);
        float fibre=(phi+3.1416)*33.+.093*scrape+.027*grain;
        float keyAngle=floor(fibre);
        float seed=fract(471.23*sin(keyAngle*7.417+floor(beat*1.7)));
        float ray=abs(fract(fibre+.146*sin(13.*r0+keyAngle))-.5);
        float streak=(1.-smoothstep(.023,.045+.148*seed,ray))*smoothstep(.38,.63,seed);
        ink=mix(ink,mix(paper,black,step(.5,seed)),thrust*streak);
        // A single sharp taper follows the last head-on reveal.
        if(beat>=3.2){
            float finish=clamp((beat-3.2)*1.25,0.,1.);
            vec2 dir=normalize(vec2(1.,.744));
            float xx=dot(p,dir),yy=dot(p,vec2(-dir.y,dir.x));
            float tooth=fract(151.79*sin(floor(xx*26.)*6.823));
            float cut=yy+.027*xx*xx;
            float chip=abs(cut);
            float width=(.008+.055*finish)*max(0.,1.-.894*abs(xx));
            float fringe=width*(1.36+tooth*.76)+.004*scrape;
            ink=mix(ink,black,1.-smoothstep(.003,.009,chip-fringe));
            ink=mix(ink,crimson,1.-smoothstep(.0,.006,chip-width*1.24));
            ink=mix(ink,paper,1.-smoothstep(.0,.005,chip-width));
            float shard=abs(cut+.134*xx-.086)*15.+abs(xx-.48);
            float skid=abs(cut-.086*xx-.067)*26.+abs(xx+.47);
            ink=mix(ink,paper,1.-smoothstep(.41,.47,min(shard,skid)));
        }
        float cutPower=.34+.52*exp(-pow(abs(play-34.07)*9.,2.));
        r=mix(r,ink,cutPower);
    }
    // A brief rush back into the colour image carries the shock outwards.
    if(!twoBeat && time>=20.516 && time<21.272){
        float age=time-20.516;
        float rush=1.-smoothstep(.034,.215,age);
        vec2 d=st-.5;
        vec3 samples=vec3(0.);
        for(int j=0;j<6;j++)samples+=textureLod(img,st-d*.047*float(j)*rush,1.3).rgb;
        vec3 graded=mix(r,min(vec3(1.),samples/6.),.64*rush*smoothstep(.08,.493,length(d)));
        float hold=1.-smoothstep(.103,.557,age);
        graded.g*=1.-.52*hold;
        graded.b*=1.-.362*hold;
        r=graded;
    }
    r=mix(r,vec3(1.,.937,.86),flash);
    // Expose each moving camera along the pan. The second pass composites
    // at a soft traveling edge, so two faces never linger on top of each other.
    if(handoff!=0){
        float u=shutter.x;
        float weight=sin(3.14159*u);
        vec2 lane=shutter.yz;
        vec2 offset=st-.5;
        bool iris=length(lane)<.01;
        float distance=iris ? length(offset*vec2(1.43,1.))-.394 : dot(offset,lane);
        vec2 vector=iris ? offset*.93 : lane;
        vec2 stride=vector*vec2(.082,.134)*weight*weight;
        vec3 streak=vec3(0.);
        for(int i=-5;i<=5;i++){
            vec2 point=st+stride*(float(i)/5.);
            streak+=textureLod(img,clamp(point,.002,.998),1.+1.36*weight).rgb*(6.-abs(float(i)));
        }
        r=mix(r,min(vec3(1.),streak/36.),.87*weight*weight);
        if(handoff==2){
            float edge=1.62*u-.81-.79*distance;
            float show=smoothstep(-.245,.245,edge);
            if(play>23.231 && play<23.88){
                // Hand the moving image across the field during the whip.
                float pan=u-u*(1.-u)*distance*1.31;
                show=clamp(pan,0.,1.);
            }
            vec3 prev=texture(otherView,st).rgb;
            r=mix(prev,r,show);
            if(iris) r+=vec3(.046,.103,.133)*weight*exp(-37.*abs(edge+.019));
        }
    }
    // Stop time in a circular wave. Keep cyan and the petal tips in colour.
    float freeze=smoothstep(14.55,15.04,play)*(1.-smoothstep(17.65,18.21,play));
    float edge=freeze*1.36-rr-.13;
    float chroma=smoothstep(.08,.51,r.b-r.r)+.63*smoothstep(.25,.59,r.r-r.g);
    vec3 metal=mix(vec3(.028,.028,.12),vec3(.94,.85,.61),dot(r,vec3(.25,.61,.14)));
    r=mix(r,metal,.94*smoothstep(-.05,.07,edge)*(1.-clamp(chroma,0.,1.)));
    r+=vec3(.68,.49,.23)*exp(-38.*abs(edge))*freeze;
    // A travelling refraction front freezes the lake, then breaks in reverse.
    float phase=1.45*smoothstep(14.61,15.08,play)-rr-.07;
    float rim=exp(-abs(phase)*22.)*smoothstep(14.60,14.77,play);
    float release=1.33*smoothstep(17.74,18.16,play)-rr-.07;
    rim+=exp(-abs(release)*21.)*smoothstep(17.74,17.89,play);
    vec3 fc=mix(r, vec3(.33,.96,1.)-r*.67, .77*rim);
    r=mix(fc,vec3(1.-fc.g,1.-fc.b,1.-fc.r),.62*rim);
    r+=vec3(.47,.33,.21)*rim;
    outp=vec4(r,1.);
}
"""


class Render:
    def __init__(self, width, two_beat=False):
        self.two_beat = two_beat
        self.ctx = g = gl.create_standalone_context(
            require=330, **({"backend": "egl"} if sys.platform.startswith("linux") else {})
        )
        print(g.info["GL_RENDERER"], flush=True)
        self.size = (width, width * 9 // 16)
        self.mix = g.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.particles = g.program(vertex_shader=PV, geometry_shader=PG, fragment_shader=PF)
        # A low-contrast alternative keeps the same story time and disables the ink cut.
        post_source = POST
        if os.getenv("DUEL_SOFT") == "1":
            post_source = post_source.replace("r=mix(r,ink,cutPower);", "r=mix(r,ink,.14);")
            post_source = post_source.replace(",.86),flash);", ",.86),.29*flash);")
            post_source = post_source.replace("tense);", "tense*.28);")
        self.post = g.program(vertex_shader=QUAD, fragment_shader=post_source)
        self.quad = g.vertex_array(self.post, [])
        self.grid = {}
        self.mask = g.depth_texture(((512 if DRAFT else 1536), (512 if DRAFT else 1536)))
        self.mask.compare_func = ""
        self.shadow = g.framebuffer(depth_attachment=self.mask)
        self.rtt = g.texture((width // 2, width * 9 // 32), 4, dtype="f2")
        self.mirror = g.framebuffer([self.rtt], g.depth_renderbuffer(self.rtt.size))
        self.col = g.texture(self.size, 4, dtype="f2")
        self.dep = g.depth_texture(self.size)
        self.dep.compare_func = ""
        self.scene = g.framebuffer([self.col], self.dep)
        self.aa = g.framebuffer(
            [g.renderbuffer(self.size, 4, samples=0 if DRAFT else 4, dtype="f2")],
            g.depth_renderbuffer(self.size, samples=0 if DRAFT else 4),
        )
        self.output = g.simple_framebuffer(self.size)
        self.previous = g.texture(self.size, 4)
        self.bridge = g.framebuffer([self.previous])
        self.post["otherView"] = 3
        self.post["twoBeat"] = self.two_beat
        self.dummy = g.texture((2, 2), 4)
        self.sbuf = g.buffer(reserve=15 * 4 * 18000, dynamic=True)
        self.ss = g.vertex_array(
            self.particles, [(self.sbuf, "4f 4f 3f 4f", "ps", "tint", "meta", "motion")]
        )
        self.world = g.texture(self.size, 4, dtype="f2")
        self.back = g.framebuffer([self.world])
        self.mix["behind"] = 3
        self.mix["shadowTex"] = 0
        self.mix["mirrorTex"] = 1
        self.mix["resolution"] = self.size
        self.post["img"] = 0
        self.post["dep"] = 1
        self.env = grove()
        self.upload(self.env, "bg")

    def upload(self, items, batch):
        for name, part in items.parts.items():
            key = batch + name
            if key not in self.grid:
                v, idx = geometry(name)
                g = self.ctx
                ib = g.buffer(reserve=4 * 16 * max(10000, len(part)), dynamic=True)
                vao = g.vertex_array(
                    self.mix,
                    [
                        (g.buffer(v), "3f 3f", "point", "normal"),
                        (ib, "3f 3f 3f 3f 4f /i", "col0", "col1", "col2", "origin", "tint"),
                    ],
                    g.buffer(idx),
                )
                self.grid[key] = ib, vao
            ib, vao = self.grid[key]
            ib.write(np.asarray(part, dtype="f"))

    def frame(self, t, effects=True, measure=False):
        from combat import CUTS

        for cut, span, x, y in CUTS:
            if abs(t - cut) < span:
                # Sample both sides at playback speed on entry and exit, easing
                # each view to its own boundary. No dependency on the last frame.
                u = (t - cut + span) / (2.0 * span)
                before = cut - max(0.00001, span * (1.0 - u) ** 2)
                after = cut + max(0.00001, span * u * u)
                ramp = (u, x, y)
                _, a = self._view(before, effects, measure, 1, ramp)
                self.ctx.copy_framebuffer(self.bridge, self.output)
                rgb, b = self._view(after, effects, measure, 2, ramp)
                return rgb, a + b
        return self._view(t, effects, measure, 0, (0.0, 0.0, 0.0))

    def _view(self, seconds, effects, measure, phase, ramp):

        from combat import stage

        scene, eye, at, lens, bank, focus, ap = stage(seconds)
        t = scene.clock
        beat = (seconds - 34.07) * 10
        if phase:
            # Pan both real cameras through their outer handles. The departing
            # subject clears the centre just as the next subject enters it.
            u, x, y = ramp
            right = unit(np.cross(at - eye, V(0, 1, 0)))
            up = unit(np.cross(right, at - eye))
            pan = (right * x + up * y) * np.linalg.norm(at - eye) * np.tan(radians(lens * 0.5))
            at = at - pan * (u * u if phase == 1 else -((1.0 - u) ** 2)) * 1.54
        self.upload(scene, "fg")
        g = self.ctx
        m = self.mix
        self.dummy.use(3)
        m["eclipsed"] = scene.eclipse
        m["playhead"] = t if seconds >= 36.0 else 1.71
        m["mood"].write(scene.mood)
        m["gaze"].write(scene.gaze)
        m["seen"] = float(getattr(scene, "seen", 0.0))
        m["pockets"].write(gas_cells(t))
        m["bore"] = scene.bore
        if scene.spine is not None:
            m["spine"].write(scene.spine)
        g.enable_only(gl.DEPTH_TEST)
        self.dummy.use(0)
        self.dummy.use(1)
        sun = V(-0.482, 1.0, 0.24)
        view = cam(eye, at, lens, bank)
        target = V(at[0], 0.55, at[2])
        light = cam(target + 12 * unit(sun), target, 0, ortho=6.2)
        m["lightspace"].write(light.T.copy())
        m["sun"] = tuple(sun)
        m["magic"] = tuple(scene.star)
        m["flare"] = scene.glow
        m["blue"] = scene.flashlight
        m["red"] = tuple(scene.flame)
        m["ice"] = tuple(scene.ice)
        m["t"] = t
        for i in range(2):
            m["source" + str(i)] = tuple(scene.actors[i] if i < len(scene.actors) else V(0, 50, 0))
        rip = (scene.ripples[-4:] + [(0.0, 0.0, 0.0, 0.0)] * 4)[:4]
        m["waves"].write(np.asarray(rip, dtype="f"))
        for j in (0, 1, 2):
            if j == 0:
                self.shadow.use()
                self.shadow.clear()
                vp = light
                pos = eye
            if j == 1:
                self.mirror.use()
                self.mirror.clear(0.98, 0.825, 0.655)
                self.mask.use(0)
                pos = eye * V(1, -1, 1)
                vp = cam(pos, at * V(1, -1, 1), lens, -bank)
            if j == 2:
                self.aa.use()
                self.aa.clear(0.98, 0.825, 0.655)
                self.rtt.use(1)
                vp = view
                pos = eye
            m["eye"] = tuple(pos)
            m["passid"] = j
            m["vp"].write(vp.T.copy())

            def draw(batch, collection, soft):
                for name, parts in collection.parts.items():
                    if (name in ("jelly", "drop", "bore")) != soft:
                        continue
                    if name == "water" and j != 2:
                        continue
                    self.grid[batch + name][1].render(instances=len(parts))

            if j != 0 or not DRAFT:
                draw("bg", self.env, False)
            draw("fg", scene, False)
            if j == 2:
                # Resolve just the opaque layers. Never sample the target being drawn into.
                g.copy_framebuffer(self.back, self.aa)
                self.aa.use()
                self.world.use(3)
            draw("fg", scene, True)
            if j == 2 and scene.ghosts:
                # Each afterimage: its depth first, so only its near surface is blended, once.
                for i, (alpha, parts) in enumerate(scene.ghosts):
                    layer = SimpleNamespace(parts=parts)
                    self.upload(layer, "gh%d_" % i)
                    m["veil"] = float(alpha)
                    self.aa.color_mask = False, False, False, False
                    draw("gh%d_" % i, layer, False)
                    self.aa.color_mask = True, True, True, True
                    g.enable(gl.BLEND)
                    g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
                    g.depth_func = "<="
                    draw("gh%d_" % i, layer, False)
                    g.depth_func = "<"
                    g.disable(gl.BLEND)
                m["veil"] = 0.0
        count = 0
        if effects and scene.sparks:
            g.enable(gl.BLEND)
            g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.aa.depth_mask = False
            self.sbuf.write(np.asarray(scene.sparks, dtype="f"))
            self.particles["vp"].write(view.T.copy())
            self.particles["zoom"] = 1 / np.tan(radians(lens / 2))
            if measure:
                qry = g.query(primitives=True)
                with qry:
                    self.ss.render(gl.POINTS, vertices=len(scene.sparks))
                count = qry.primitives
            else:
                self.ss.render(gl.POINTS, vertices=len(scene.sparks))
            self.aa.depth_mask = True
        g.copy_framebuffer(self.scene, self.aa)
        self.output.use()
        g.enable_only(0)
        self.col.build_mipmaps(0, 5)
        self.col.use(0)
        self.dep.use(1)
        self.mask.use(2)
        self.post["sunDepth"] = 2
        self.post["fromClip"].write((light @ np.linalg.inv(view)).T.astype("f").copy())
        self.post["focal"] = np.linalg.norm(eye - at) * focus
        self.post["aperture"] = ap
        self.post["time"] = 20.23 + (seconds - 34.07) * 0.724
        self.post["play"] = seconds
        self.post["beat"] = beat
        self.post["flash"] = scene.flash
        self.post["shutter"] = ramp
        self.post["handoff"] = phase
        self.previous.use(3)
        self.quad.render(vertices=3)
        data = None if phase == 1 else self.output.read(components=3, alignment=1)
        err = g.error
        if err != "GL_NO_ERROR":
            raise RuntimeError(err)
        return data, count


def grove():
    g = Scene()
    g.geom("orb", V(-6, 4, 0), V(46, 41, 47), "ffccb5", 61)
    g.geom("water", V(-5.0, 0, 0), V(43.0, 1, 35.0), "405399", 12)
    realm.scenery(g, Rig, V, X, Y, Z, S)
    return g


def newscene(t):
    g = Scene()
    g.bore = 0.0
    g.spine = None
    realm.drift(g, t, Rig, V, X, Y, Z, S)
    g.star = V(0, 0, 0)
    g.glow = 0.014
    g.flashlight = 0.0
    g.flash = 0.0
    g.flame = g.ice = V(0, -99, 0)
    return g


def blink(t, *times):
    return max([window(t, q - 0.085, q - 0.021, q + 0.031, q + 0.135) for q in times] + [0.0])


def jelly(g, *a, **kw):
    """One slime. Its fins, ears and ornaments are marked as worn on the body (tag + 200), so that they can be left out
    of the picture other bodies are seen through: there they would float inside the jelly with no slime round them."""
    had = {name: len(parts) for name, parts in g.parts.items()}
    body = _slime(g, *a, **kw)
    for name, parts in g.parts.items():
        if name in ("jelly", "drop"):
            continue
        for i in range(had.get(name, 0), len(parts)):
            parts[i] = (*parts[i][:-1], parts[i][-1] + 200)
    return body


def _slime(
    g,
    t,
    who,
    pos,
    yaw=0,
    tilt=0,
    roll=0,
    stretch=1.0,
    size=1.0,
    mood=(0, 0, 0.12, 0.8),
    gaze=(0.0, 0.0, 1.0, 0.0),
    hands=0.0,
    flap=0.0,
    reach=None,
):
    # The determinant remains constant through squash, then the crown rocks on a delay.
    base = Rig(g, pos, Y(yaw) @ Z(roll) @ X(tilt))
    sx = 0.912 * size / sqrt(stretch)
    sy = 0.792 * size * stretch
    body = base.joint(O, S(sx, sy, 0.953 * sx))
    color = ("ff3d3e", "18b6fd", "bf60fd")[who]
    accent = ("ffa527", "82ebff", "fff485")[who]
    g.mood[who] = V(*mood)
    g.gaze[who] = V(*gaze)
    if who < 2:
        g.actors.append(pos)
        if who == 0:
            g.flame = pos
        else:
            g.ice = pos
    body.add(O, 1.0, color, 40 + who, m="jelly")
    # The forehead token, ears and paws are separate meshes.
    # Fin and ornament lag, with damped responses to launch, braking and landing.
    lag = 0.0
    for tick, amplitude in (
        ((7.065, 0.26), (8.88, -0.19), (20.51, 0.19), (25.807, 0.29), (28.24, 0.36))
        if who == 0
        else ((7.02, -0.23), (19.534, 0.29), (26.194, -0.254), (28.24, 0.139))
    ):
        if 0 < t - tick < 1.1:
            lag += amplitude * sin((t - tick) * 19.0) * exp(-4.74 * (t - tick))
    wobble = 0.111 * sin(t * 6.4 + who) + 0.435 * (stretch - 1.0) + 0.222 * flap + lag
    bumped = smooth(28.18, 28.29, t) if who == 0 else 0.0
    crown = base.joint(
        (-0.14 * bumped * size, sy * 0.743, 0.007),
        Z(0.071 * sin(t * 5.12 + who) + lag + 0.261 * bumped) @ S(size),
    )
    if who == 0:
        for side in (-1, 1):
            angle = 0.447 + 0.13 * side * sin(6 * t - 0.3) + 0.1 * flap
            horn = crown.joint((side * 0.444, -0.085, -0.012), Z(-side * angle) @ X(-0.49 - wobble))
            horn.add((0, 0.211, 0), (0.138, 0.196, 0.138), "ffe281", 23, m="bud")
            horn.add((0, 0.096, 0), (0.156, 0.064, 0.16), "c62336", 3)
            horn.add((0, 0.139, 0), (0.145, 0.027, 0.147), "ffb745", 7)
            horn.add((0, 0.207, 0), (0.144, 0.014, 0.145), "f29629", 3)
            wing = base.joint(
                (side * 0.762 * size, 0.015, -0.072),
                Z(-side * (0.56 + 0.29 * sin(t * 12) + wobble)) @ S(side * size, size, size),
            )
            for i in range(3):
                feather = wing.joint((i * 0.078, -i * 0.069, -0.09), Z(-0.49 - i * 0.52))
                feather.add(
                    (0, 0.186, 0),
                    (0.087, 0.268 - i * 0.031, 0.075),
                    ("ff952f", "ff5726", "e92347")[i],
                    7,
                    m="bud",
                )
        # Openwork coronet with a ruby centre. The gold band and flame tilt
        # together when the little one bounces off it.
        circlet = crown.joint(
            (-0.021 - 0.087 * bumped, 0.124 - 0.035 * bumped, 0.051), Z(0.121 + 0.317 * bumped + lag)
        )
        for i in range(10):
            a = i * pi / 5.0
            point = V(0.241 * sin(a), 0.04 + 0.162 * (1.0 - i % 2), 0.221 * cos(a))
            rim = V(0.241 * sin(a), 0.029, 0.221 * cos(a))
            next_rim = V(0.241 * sin(a + 0.62832), 0.029, 0.221 * cos(a + 0.62832))
            rise = V(0.241 * sin(a + 0.62832), 0.04 + 0.162 * (i % 2), 0.221 * cos(a + 0.62832))
            circlet.span(point, rise, 0.024, "ffbd39", 3, "log")
            circlet.span(rim, next_rim, 0.034, "ffc04e", 3, "log")
            if not i % 2:
                circlet.add(point, 0.036, "fff9a9", 7, m="bead")
                circlet.add(
                    rim + V(0.0, 0.056, 0.0),
                    (0.036, 0.068, 0.037),
                    "fa4c26" if i else "ed1451",
                    3,
                    m="shard",
                )
        tuft = crown.joint(
            (0.0, 0.166, -0.025), X(-0.27 + wobble) @ Z(-0.35 + 0.21 * sin(5 * t) + lag + 0.453 * bumped)
        )
        tuft.add((0, 0.166, 0), (0.136, 0.25, 0.152), "ff5718", 7, m="drop")
        tuft.add((-0.042, 0.112, 0.112), (0.088, 0.176, 0.082), "ffcf38", 7, m="drop")
        tuft.add((-0.163, 0.115, 0), (0.054, 0.11, 0.063), "ff9427", 7, Z(0.43), m="drop")
        if not getattr(g, "pressed", False):
            g.spark(tuft.world((0, 0.19, 0.06)), 0.35 * size, "ff672d", 0.6)
        body.add((0, 0.526, 0.759), (0.097, 0.106, 0.059), "ffb652", 3, m="star")
    elif who == 1:
        for side in (-1, 1):
            tip = 0.51 + 0.081 * sin(t * 7.5 + side) - 0.3 * flap + 0.29 * (1.0 - stretch)
            ear = crown.joint((side * 0.375, -0.02, -0.053), Z(-side * tip) @ X(-0.31 + wobble * 0.51))
            ear.add((0, 0.278, 0), (0.149, 0.408, 0.131), "cfedff", 1, m="bud")
            ear.add((0, 0.308, 0.068), (0.101, 0.319, 0.091), "65cfff", 8, m="bud")
            ear.add((0, 0.299, 0.143), (0.047, 0.214, 0.046), "a296f4", 7, m="bud")
            ear.add((0, 0.097, 0.006), (0.172, 0.04, 0.163), "ffe192", 3, m="gem")
            for j in range(3):
                fin = body.joint(
                    (side * 0.873, 0.101 - j * 0.108, -0.092),
                    Z(-side * (1.26 + 0.35 * j + 0.133 * sin(6 * t))),
                )
                fin.add(
                    (0, 0.136, 0.02), (0.088, 0.266, 0.09), "b3f5ff" if j != 1 else "6eb7ff", 8, m="bud"
                )
        # A tiny orbit of pearls and a sapphire.
        for i in range(-5, 6):
            a = 0.14 * i
            y = 0.578 + 0.089 * (1.0 - cos(3 * a))
            body.add((0.85 * sin(a), y, 0.759 * cos(a)), 0.034, "ecfbff", 3, m="bead")
        body.add((0, 0.551, 0.796), (0.114, 0.151, 0.058), "fff9b7", 3, m="shard")
        body.add((0, 0.553, 0.835), (0.085, 0.121, 0.049), "3faaff", 8, m="shard")
    else:
        crown.add((0, 0.31, 0), (0.25, 0.25, 0.16), "ffd45b", 7, Z(t * 0.4), m="star")
        for s in (-1, 1):
            crown.add(
                (s * 0.245, 0.183, 0.014), (0.067, 0.136, 0.079), "fff08f", 23, Z(-0.57 * s), m="bud"
            )
    if getattr(g, "puppet", False):
        return body
    for side in (-1, 1):
        lift = hands * (1.0 if (side > 0) == (who == 0) else 0.44)
        arm = base.joint(
            (
                side * (0.83 - 0.244 * lift) * sx,
                sy * (-0.354 + 0.789 * lift + 0.046 * sin(5.81 * t + side)),
                sx * (0.561 + 0.191 * lift),
            ),
            Z(-side * (0.97 + lift * 1.15)),
        )
        show = 1.0
        if reach:
            # the slime has two paws only: an action carries these ones, it never draws more
            target, weight, show = reach[side]
            arm.p = arm.p + (target - arm.p) * weight
        if show < 0.05:
            continue
        arm.add(
            O,
            V(0.158, 0.198, 0.157) * size * show,
            "ff7464" if who == 0 else "76ebff" if who == 1 else "e3b5ff",
            44,
            m="drop",
        )
    return body


def pollen(g, t, at):
    for j in range(162):
        a = 2.399 * j
        x = (j * 1.61803 + 7.0 - at[0] + sin(a + t * 0.47)) % 15.0 - 7.5
        pos = V(at[0] + x, 0.24 + (j * 0.12463) % 8.3 + 0.27 * cos(t + j), -5.5 + (j * 1.4726) % 4.97)
        amp = 0.165 + 0.64 * (0.5 + 0.5 * sin(j + t * 3))
        g.spark(pos, 0.047 + 0.053 * sin(j * 0.7) ** 2, "ffdf78" if j % 3 else "90fff5", amp, 1)
        if j % 4 == 0:
            g.spark(pos, 0.33, "ffac2a", amp * 0.37)


FIRE = "ff481b"
GOLD = "ffbc3e"
CYAN = "18d7ff"
MOON = "a2faff"
PINK = "f95dff"
R0 = V(-2.24, 0.0, 0.0)
B0 = V(2.24, 0.0, 0.0)
BLUE = V(-1.0, 0.0, 0.0)
MID = V(-5.0, 0.0, 0.0)
HIT = V(-8.92, 8.29, 0.0)


def arc(g, p, r, c, power, rot=I, count=52, w=0.048):
    for j in range(count):
        a = j * 2 * pi / count
        g.spark(p + rot @ V(cos(a) * r, sin(a) * r, 0), w, c, power, 0)


def line(g, a, b, r, c, mat=7, mesh="gem"):
    d = b - a
    length = np.linalg.norm(d)
    if r > 0.0008 and length > 0.0002:
        g.geom(mesh, (a + b) * 0.5, V(r, length * 0.521, r), c, mat, fit(d))


def ring(g, o, r, c, R=I, k=98):
    """A shock front (torn light that also bends the air behind it), or with k=7 a clean magic circle."""
    if r > 0.007:
        if k == 98:                       # no solid geometry: the film pass bends and lights the air itself
            g.shocks.append((np.asarray(o, "f8"), np.asarray(R, "f8")[:, 0] * r, np.asarray(R, "f8")[:, 1] * r, r,
                             rgb(c)))
        else:
            g.geom("halo", o, r, c, k, R)


def seal(g, t, o, r, warm, R=I, complexity=10):
    if r < 0.02:
        return
    a, b = (GOLD, FIRE) if warm else (MOON, CYAN)
    m = R @ Z((0.766 if warm else -0.691) * t)
    for scale, c in [(1.0, b), (0.936, a), (0.788, b), (0.61, a), (0.37, b)]:
        ring(g, o, r * scale, c, m, 7)
    for j in range(complexity):
        rad = j * 2 * pi / complexity
        d = m @ Z(rad)
        u = d @ V(r * 0.863, 0, 0.014)
        g.geom("shard", o + u, V(0.024, 0.069, 0.032) * r, a, 7, d @ Z(1.571))
        g.spark(o + u, 0.11 * r, b, 0.47, 1, rad + t)
        line(
            g,
            o + d @ V(r * 0.615, 0, 0),
            o + d @ Z(pi * 4 / complexity) @ V(r * 0.615, 0, 0),
            0.006 * r,
            a,
        )
        for k in (1, 2, 3):
            f = d @ Z(k * 1.571 / complexity)
            line(g, o + f @ V(0.892 * r, 0, 0.0), o + f @ V(0.92 * r, 0, 0), 0.006 * r, a)
    arc(g, o, r, b, 0.55, m, 64, r * 0.082)


VIEW = [np.array((0.0, 5.0, 20.0))]          # where the camera is, set by the director before the scene is built


def streak(g, t, points, w, c, hot, fluid=False):
    # Tapers from a broad head to a pointed tail. End points are world positions.
    # A jump in the path (a cut, where someone was moved off screen) ends the streak.
    for n in range(1, len(points)):
        if np.linalg.norm(points[n] - points[n - 1]) > 3.5:
            points = points[:n]
            break
    if len(points) < 3:
        return
    if not fluid:
        pts = np.array(points)
        for _ in range(3):                                    # round off the corners where the path turned sharply
            pts[1:-1] = 0.25 * pts[:-2] + 0.5 * pts[1:-1] + 0.25 * pts[2:]
        side = np.cross(np.gradient(pts, axis=0), VIEW[0][None] - pts)
        side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-6)
        u = np.linspace(0, 1, len(pts))
        wide = w * 1.9 * np.minimum(1, u * 7 + 0.08) * (1 - u) ** 0.8 + 0.001
        # a path running straight up or down would stack into one pillar of light: fade it and splay the strands
        run = pts[0] - pts[-1]
        plumb = smooth(0.75, 0.95, abs(run[1]) / max(np.linalg.norm(run), 1e-6))
        g.ribbon(pts, side, wide, c, 0.32 * (1 - 0.6 * plumb), float(pts[0][1]) * 3.1)
        # over the soft body, a few dry brush strokes fanned apart and of unequal length: one solid core would read as a cable
        fan = w * 2.6 * np.sin(np.pi * np.clip(0.08 + 0.92 * u, 0, 1)) ** 0.7
        for k, (off, thick, long) in enumerate(((-1.0, 0.34, 0.66), (-0.42, 0.20, 0.90), (0.10, 0.26, 1.0), (0.55, 0.17, 0.78), (1.1, 0.30, 0.52))):
            n = max(3, int(round(len(pts) * long)))
            n = max(3, int(n * (1 - 0.35 * plumb)))
            strand = pts[:n] + side[:n] * (off * (fan[:n] * (1 + 1.5 * plumb) + w * 9.0 * plumb * u[:n]))[:, None]
            # far away a hair thinner than a pixel would break into a row of dots: keep it about a pixel
            # wide and make it fainter instead
            thin = w * thick * (1.25 - 0.8 * u[:n]) + 0.001
            least = np.linalg.norm(VIEW[0][None] - strand, axis=1) * 0.0013
            cover = float(np.mean(np.minimum(1.0, thin / np.maximum(least, 1e-6))))
            g.ribbon(strand, np.zeros_like(strand), np.maximum(thin, least), hot if k == 2 else c,
                     (0.42 if k == 2 else 0.6) * (1 - 0.45 * plumb) * cover, 2000.0 + k * 13.7 + abs(float(pts[0][0])) % 9.0, np.linspace(1.0, 0.0, n))
        g.spark(pts[0], w * 3.0, c, 0.35)
        return
    for j, (a, b) in enumerate(zip(points, points[1:])):
        u = j / len(points)
        width = w * (1 - u) ** 0.77
        line(g, a, b, width, c, 63 if fluid else 7, "orb" if fluid else "gem")
        g.geom("gem", a, width, c, 63 if fluid else 7)
        g.spark(a, width * 2.55, c, 0.298)
        if not fluid:
            line(g, a + V(0, 0, width * 0.66), b + V(0, 0, width * 0.66), width * 0.48, hot, 7)
        if j % 2 == 0:
            g.spark(a + V(0, width * 0.67, 0.021), 0.088, hot, 0.88, 3, 0.16 * sin(j + t), 2.1)


def bolt(g, t, a, b, c=CYAN, w=0.018, amp=0.16, seed=0, flat=False):
    """A branching discharge: a fractal trunk refined by midpoint displacement, forks (and forks off those) that thin
    out as they leave it, a white-hot core inside a coloured glow, and light thrown on whatever stands near."""
    a, b = np.asarray(a, "f8"), np.asarray(b, "f8")
    length = np.linalg.norm(b - a)
    if length < 1e-4 or w < 0.0008:
        return
    rng = np.random.default_rng(int(t * 24) * 131 + int(abs(seed) * 977) % 100003)

    def path(p, q, spread, levels):
        pts = np.array([p, q])
        for _ in range(levels):
            out = np.empty((2 * len(pts) - 1, 3))
            out[0::2] = pts
            jolt = rng.normal(0.0, spread, (len(pts) - 1, 3))
            if flat: jolt[:, 1] = 0.0                          # crawling over water: it kinks sideways only
            out[1::2] = (pts[:-1] + pts[1:]) * 0.5 + jolt
            pts, spread = out, spread * 0.57                   # every halving smaller: long sweeps, fine crackle
        return pts

    def swell(n, lo, hi):                                      # width wanders smoothly, never an even wire
        knots = rng.uniform(lo, hi, n // 8 + 2)
        return np.interp(np.linspace(0.0, 1.0, n), np.linspace(0.0, 1.0, len(knots)), knots)

    trunk = path(a, b, max(amp, length * 0.11) * 0.72, 7)
    n = len(trunk)
    u = np.linspace(0.0, 1.0, n)
    g.ribbon(trunk, np.zeros_like(trunk), w * 4.4 * swell(n, 0.5, 1.4) * (1.0 - 0.80 * u ** 1.3), c, 1.0,
             1000.0 + seed % 97, u)
    for j in range(7):                                         # forks, each splitting once more
        k = int(rng.integers(n // 12, n - n // 6))
        ahead = trunk[min(k + n // 5, n - 1)] - trunk[k]
        reach = length * rng.uniform(0.10, 0.30) * (1.0 - 0.55 * k / n)
        d = ahead / max(np.linalg.norm(ahead), 1e-6) + rng.normal(0.0, 0.65, 3)
        if flat: d[1] = 0.0
        d /= max(np.linalg.norm(d), 1e-6)
        fork = path(trunk[k], trunk[k] + d * reach, reach * 0.12, 5)
        v = np.linspace(0.0, 1.0, len(fork))
        g.ribbon(fork, np.zeros_like(fork), w * 2.7 * (1.0 - 0.88 * v), c, 0.72, 1040.0 + j + seed % 57, v * 0.75)
        if j < 4:
            m = int(rng.integers(6, len(fork) - 8))
            d2 = d + rng.normal(0.0, 0.8, 3)
            if flat: d2[1] = 0.0
            d2 /= max(np.linalg.norm(d2), 1e-6)
            twig = path(fork[m], fork[m] + d2 * reach * 0.42, reach * 0.055, 4)
            v2 = np.linspace(0.0, 1.0, len(twig))
            g.ribbon(twig, np.zeros_like(twig), w * 1.5 * (1.0 - 0.85 * v2), c, 0.5, 1053.0 + j + seed % 41, v2 * 0.8)
    if flat:
        return
    for end in (a, b):
        g.spark(end, min(w * 9.0, 0.3), c, 0.75, 1)
    g.lamps.append(((a + b) * 0.5, min(2.0 + length * 0.5, 6.0), np.array(rgb(c)) * min(w * 14.0, 0.6)))


def spray(g, p, dt, power, warm=False, both=False, seed=0, small=False):
    """Something hits a lake: rings run out over the surface and the renderer throws the water up."""
    if not 0.0 < dt < 1.68:
        return
    g.ripple(p, dt, power * 0.572)
    g.splashes.append((np.array(p, "f8"), float(dt), float(power), int(seed), bool(small)))


def blast(g, t, p, time, scale=1.0, dual=True):
    age = t - time
    if age <= 0 or age > 1.49:
        return
    env = smooth(1.43, 0.14, age)
    g.spark(p, (0.972 + 1.86 * age) * scale, "ffebca", env * (0.71 + 1.64 * smooth(0.606, 0.0, age)))
    for i in range(152):
        a = i * 2.4
        s = 0.36 + 0.96 * (i * 0.618 % 1.0)
        v = V(cos(a) * 7.3, 6.3 * sin(a) + 0.41, sin(6.0 * a) * 5.14) * s * scale
        col = CYAN if dual and i % 2 else ("ff9022" if i % 3 else "ffcc53")
        g.launch(p, v, age, (0.021 + i % 4 * 0.017) * scale, col, 1.46 * env, 5)
        if i % 4 == 0:
            q = p + v * age - V(0, 4.74 * age * age, 0)
            if q[1] > 0.023:
                w = (0.122 - 0.06 * (i * 0.412 % 1)) * env * scale
                g.geom(
                    "drop", q, V(0.73, 2.45, 0.73) * max(w, 0.004), col, 44, fit(v - V(0, 9.48 * age, 0))
                )
    for j in range(3):
        phase = age - 0.061 * j
        if 0.002 < phase < 0.74:
            r = scale * (0.17 + phase * (8.67 + j * 0.74))
            R = X(0.48 + j * 0.48) @ Y(0.37 * j)
            ring(g, p, r, (CYAN, GOLD, "ffedca")[j], R, 7)
            arc(g, p, r, (GOLD, CYAN, MOON)[j], 0.76 * env, R, 88, 0.15 * scale)


def bounce(t, when):
    a = t - when
    return 0.0 if a < 0 else -0.319 * exp(-a * 6.33) * cos(19 * a)


def body(
    g,
    t,
    i,
    x,
    lift=0.0,
    z=0.0,
    yaw=0.0,
    tilt=0.0,
    roll=0.0,
    stretch=1.0,
    size=1.0,
    mood=(0, 0, 0.1, 0.6),
    gaze=(0.0, 0.0, 1.0, 0.0),
    hands=0.0,
    flap=0.0,
):
    p = V(x, 0.734 * stretch * size + lift, z)
    return jelly(g, t, i, p, yaw, tilt, roll, stretch, size, mood, gaze, hands, flap)


def gas_cells(t):
    # Positions in undeformed jelly coordinates. Closed-eye anticipation and
    # the flashback to the face share a single clock and fill/drain envelope.
    bubbles = np.zeros((44, 4), dtype="f")
    if t < 16.02 or t > 19.833:
        return bubbles
    amount = window(t, 16.02, 16.673, 19.515, 19.832)
    gather = smooth(19.061, 19.644, t)
    for j in range(len(bubbles)):
        speed = 0.485 + 0.537 * ((j * 0.28179 + 0.1862 * cos(3.0 * j)) % 1)
        f = (j * 0.782712 + 0.223 * sin(j * 1.737) + (t - 16.012) * speed) % 1.0
        a = 2.4 * j + f * 0.682 + t * 0.193 + 0.39 * cos(j * 11.53)
        height = -0.773 + f * 1.477
        spread = sqrt(1.0 - height**2)
        x = (0.713 * sin(a) + 0.084 * cos(t * 6 + j)) * spread
        z = (0.179 + 0.356 * cos(a) + 0.051 * sin(j * 2.12 + t * 5)) * spread
        r = (0.026 + 0.084 * ((j * 0.734) % 1) ** 1.76) * amount * window(f, 0.0, 0.168, 0.851, 1.0)
        r *= min(1.0, max(0.0, 0.947 - sqrt(x * x + height * height + z * z)) / 0.136)
        bubbles[j, :3] = blend(V(x, height, z), V(0.078 * sin(a), -0.214 + 0.061 * cos(a), 0.855), gather)
        bubbles[j, 3] = r * (1.0 - 0.391 * gather)
    return bubbles


def poolburst(g, t, p):
    # The jets are swept volumes, their separated beads follow ballistic paths.
    dt = t - 24.39
    if not 0.0 < dt < 1.8:
        return
    blast(g, t, p, 24.39, 1.134)
    for j in range(22):
        angle = j * 2.39996
        delay = 0.125 * ((j * 0.618) % 1)
        age = dt - delay
        if age < 0.003:
            continue
        rad = 2.34 + 3.49 * ((j * 0.2718) % 1.0)
        v = V(cos(angle) * rad, 2.796 + 4.17 * (j * 0.717 % 1), sin(angle) * rad * 0.71)
        col = (FIRE, "46dfff", PINK, "ffac25", MOON)[j % 5]
        head = p + v * age - V(0, 6.97 * age * age, 0)
        if head[1] > 0.013:
            s = 0.084 + 0.117 * (j * 0.681 % 1)
            g.geom("drop", head, V(1, 1.63, 1) * s, col, 44, fit(v - V(0, 13.94 * age, 0)))
        if age < 0.73:
            width = (0.16 + 0.16 * (j * 0.871 % 1)) * smooth(0.73, 0.12, age)
            if width < 0.018:
                continue
            pts = []
            for k in range(11):
                u = age * (1.0 - k / 11.0)
                curve = V(-sin(angle), 0.0, cos(angle)) * (0.272 * sin(u * 10 + j) * sin(u * 4.9))
                pts.append(p + v * u - V(0, 6.97 * u * u, 0) + curve)
            streak(g, t, pts, width, col, "ffeddd", True)
        for k in range(4):
            dv = V(1.17 * sin(k * 1.34), -0.768 * cos(k * j), 0.771 * cos(k * 2.39))
            g.launch(p, v + dv, age, 0.052 + 0.017 * k, col, 1.05 * smooth(1.12, 0.49, age), 4)


def meadow(g, t):
    bud = smooth(24.56, 25.809, t)
    if bud < 0.009:
        return
    g.geom("orb", MID + V(0, -0.38 + 0.161 * bud, 0), V(4.85 * bud, 0.449, 2.89 * bud), "528f47", 6)
    for j in range(209):
        a = 2.39996 * j
        f = 0.57 + 0.408 * ((j * 0.7231) % 1)
        x, z = 4.53 * f * cos(a), 2.77 * f * sin(a)
        if abs(x) < 2.56 and z > -0.94 and z < 1.49:
            continue
        openflower = smooth(24.717 + f * 0.661, 25.878 + f * 0.618, t)
        if openflower < 0.012:
            continue
        y = -0.219 + 0.432 * sqrt(1.0 - f * f * 0.885)
        p = MID + V(x * bud, y, z * bud)
        w = (0.133 + 0.116 * (j * 0.783 % 1)) * openflower
        for k in range(3):
            g.geom(
                "leaf",
                p + V(0.067 * cos(a * k), 0.4 * w, 0.07 * sin(a * k)),
                V(0.35, 0.918, 0.231) * w,
                ("59a354", "83c64c", "b1dd63")[k],
                5,
                Y(a + 2.1 * k) @ Z(0.38 + 0.24 * k),
            )
        if j % 3 == 0:
            continue
        c = ("ff85b5", "fff5c2", "ffc357", "9cdfff", "ff80a8", "ffe89b", "df9bff")[j % 7]
        o = p + V(0.063 * sin(a + 2 * t), w * 0.953, 0)
        R = X(0.71 + 0.67 * sin(a)) @ Z(0.379 * sin(t + a))
        for k in range(5):
            axis = R @ Y(1.2566 * k)
            g.geom("petal", o + axis @ V(0.312 * w, 0, 0), V(0.292, 0.128, 0.202) * w, c, 9, axis)
        g.geom("bead", o + R @ V(0, 0.075 * w, 0), w * 0.204, "ffae3f", 7)
    for j in range(41):
        a = j * 2.4
        q = MID + V(
            3.62 * cos(a) + 0.167 * sin(t), 0.2 + ((0.56 * j + 0.348 * t) % 2.1), 1.28 * sin(a) - 0.77
        )
        g.spark(q, 0.104, "ffe285", 0.76 + 0.45 * sin(j + 4.5 * t), 1, a + t)


# The roots stay planted on the lake. Each caster briefly forces the
# moving contact into the opponent's half, before it collapses at centre.
CONTEST = (23.26, 23.54, 23.86, 24.16)


def pressure_centre(sec):
    lock = window(sec, 23.218, 23.277, 24.231, 24.385)
    red = window(sec, 23.278, 23.546, 23.557, 23.755)
    blue = window(sec, 23.609, 23.84, 23.881, 24.112)
    fight = 1.017 * red - 1.073 * blue
    dx = fight + lock * (0.077 * sin(sec * 58.0) + 0.043 * sin(sec * 82.0))
    return MID + V(
        dx,
        1.976 + lock * (0.485 + 0.11 * cos(sec * 20.0) + 0.17 * fight),
        lock * (0.12 + 0.105 * cos(27.0 * sec)),
    )


def crossfire(g, sec, p):
    lock = window(sec, 23.225, 23.27, 24.207, 24.386)
    if lock < 0.001:
        return 0.0
    punch = 0.0
    # These short wave fronts expand from where the spells actually met.
    for i, hit in enumerate(CONTEST):
        dt = sec - hit
        if dt < 0.0 or dt > 0.366:
            continue
        centre = pressure_centre(hit)
        power = (1.0, 0.63, 0.83, 1.01)[i]
        punch = max(punch, power * exp(-dt * 14.0))
        color = ("fffed1", GOLD, MOON, "ffc4ff")[i]
        a = smooth(0.352, 0.057, dt) * power
        rim = 0.052 + 3.64 * (1.0 - exp(-dt * 7.61))
        if a > 0.069:
            arc(
                g,
                centre,
                rim,
                color,
                1.26 * a,
                Y(0.47 + i * 0.162) @ X(0.24 - 0.11 * i),
                104,
                0.055 + 0.051 * a,
            )
            g.ripple(V(centre[0], 0, 0.13), dt, 1.46 * a)
        for j in range(83):
            age = dt - 0.037 * (0.729 * j % 1.0)
            if age <= 0:
                continue
            theta = 2.4 * j + 0.687 * i
            speed = 4.1 + 11.52 * (j * 0.4291 % 1)
            v = V(cos(theta), sin(theta) + 0.217, 0.417 * sin(j * 9.0)) * speed
            g.launch(
                centre,
                v,
                age,
                (0.023 + 0.041 * (j * 0.287 % 1)) * a,
                color if j % 3 else ("ffe49a" if v[0] < 0 else MOON),
                1.98 * a,
                5,
            )
    g.star = p
    g.glow = 1.65 + 1.07 * punch
    # The spark is attached to the contact in world space. Its brightest
    # point stays local, so both faces remain legible during a reversal.
    flash = lock * (0.811 + 0.243 * sin(77.0 * sec) + 1.19 * punch)
    spark = p + V(0.0, 0.0, 0.375 + 0.43 * smooth(24.02, 24.28, sec))
    g.spark(spark, 0.874 * lock, "ffd4f8", 0.713 * flash)
    g.spark(spark, 0.913 * lock, "fff8f8", 1.79 * flash, 1, sec * 3.9)
    g.spark(spark, 0.137 * lock, "fffad6", 1.24 * flash, 3, 0.056 * sin(41.0 * sec), 18.0 + 7.5 * punch)
    g.spark(spark, 0.119 * lock, "acefff", 1.29 * flash, 3, 1.35 + 0.137 * cos(34.0 * sec), 9.13)
    # Forked electric arcs reach away from the contact instead of evenly
    # encircling it. Only evolve the path every few frames.
    tick = floor(23.0 * sec)
    for j in range(6):
        a = 1.56 + 0.95 * sin(9.18 * j + 6.0 * sec) + (pi if j % 2 else 0.0)
        size = lock * (1.019 + 1.042 * (0.5 + 0.5 * cos(4.16 * j + sec * 15.0)) + 1.049 * punch)
        end = p + V(cos(a) * 1.4, sin(a), 0.23 * sin(j * 3)) * size
        tint = GOLD if j in (1, 4) else MOON if j in (0, 3) else "dc84ff"
        bolt(g, sec, p, end, tint, 0.009 + 0.006 * flash, 0.126 * size, 7.6 * j)
        if j % 2 == 0:
            mid = blend(p, end, 0.51)
            bolt(
                g,
                sec,
                mid,
                mid + V(cos(a + 0.89), sin(a + 0.89), 0.052) * (0.48 * size),
                tint,
                0.011,
                0.11,
                j + tick,
            )
    return punch


def finale(g, t):
    assert t >= 24.38999
    melee = window(t, 22.099, 23.346, 23.967, 24.403)
    g.eclipse = window(t, 22.119, 23.218, 24.326, 25.386) * 0.756
    sec = output_time(t)
    reach = 0.256 + 0.744 * smooth(22.775, 23.26, sec)
    catch = smooth(23.974, 24.39, t)
    collide = pressure_centre(sec)
    drive = collide[0] - MID[0]
    age = t - 24.39
    meadow(g, t)
    if melee > 0.001:
        for j in (0, 1):
            pass
            spray(g, MID + V(2.967 * (2 * j - 1), 0.022, 0.02), t - 22.479, 0.915, j == 0, seed=j)
    if 23.247 < sec < 24.603:
        r = (
            0.138 + 0.12 * smooth(23.25, 23.516, sec) + 0.817 * smooth(23.914, 24.21, sec) - 0.542 * catch
        ) * smooth(0.208, 0.014, age)
        r *= smooth(23.247, 23.285, sec)
        if r > 0.002:
            g.geom("jelly", collide, V(1.0, 1.1, 1.0) * r, "9118ff", 43, Y(t * 4.15))
            for j in range(4):
                R = Z(j * 0.872 + t * 0.72) @ X(1.29)
                ring(g, collide, 1.35 * r, CYAN if j % 2 else GOLD, R, 7)
                arc(g, collide, 1.35 * r, PINK if j % 2 else MOON, 0.661, R, 34, 0.18)
            g.spark(collide, r * 1.87, PINK, 0.67)
            g.star = collide
            g.glow = 1.3
    size = window(sec, 23.267, 23.499, 24.277, 24.432)
    if size > 0.037:
        radius = size * (0.733 + 0.417 * smooth(23.64, 24.26, sec) + 0.083 * sin(38.0 * sec))
        g.geom(
            "orb",
            collide,
            V(1.0 - 0.153 * abs(drive), 1.03 + 0.104 * abs(drive), 1.0) * radius,
            "83efff",
            85,
            X(0.814 * sec),
        )
    punch = crossfire(g, sec, collide)
    poolburst(g, t, collide)
    nap = smooth(25.933, 26.724, t)
    pop = smooth(26.744, 27.414, t)
    joy = smooth(27.282, 28.384, t)
    closer = smooth(27.163, 28.624, t)
    trade = window(t, 27.127, 27.48, 27.616, 27.914)
    watch = window(t, 27.54, 27.928, 28.591, 28.928)
    bump = window(t, 28.167, 28.246, 28.277, 28.469)
    laugh = window(t, 28.428, 28.778, 29.933, 30.63)
    for j in (0, 1):
        sign = 2 * j - 1
        ybase = 0.734
        arrive = 26.194 if j else 25.807
        descend = smooth(22.09, 22.836, t)
        blastoff = max(0.0, min(1.0, age / (arrive - 24.39)))
        par = 4.0 * blastoff * (1.0 - blastoff)
        ease = 1.0 - (1.0 - blastoff) ** 2
        gleeful = window(t, 28.417 + 0.434 * j, 28.696 + 0.434 * j, 28.905 + 0.434 * j, 29.223 + 0.434 * j)
        hug = smooth(28.28, 29.59, t)
        tired = window(t, arrive - 0.191, arrive - 0.033, 26.704 + 0.128 * j, 26.973 + 0.129 * j)
        elated = window(t, 28.012 + 0.403 * j, 28.179 + 0.403 * j, 28.449 + 0.12 * j, 28.668 + 0.12 * j)
        final = window(t, 29.052 + 0.135 * j, 29.385 + 0.135 * j, 30.0, 30.4)
        air = window(t, 24.376, 24.51, 24.615, 25.214)
        flinch = window(t, 23.888, 24.029, 24.145, 24.408)
        stretch = (
            1.0
            + 0.042 * sin(6 * t + 1.41 * j)
            + 0.141 * melee
            - 0.228 * flinch
            - 0.27 * air
            + bounce(t, arrive)
            - 0.221 * tired
            + 0.087 * gleeful
            + 0.047 * final
        )
        losing = max(0.0, sign * drive)
        stretch += 0.096 * losing - 0.17 * punch
        x = (
            0.456 * drive
            - 5.0
            + sign
            * (
                2.937
                - 0.837 * reach
                + 1.46 * par
                - 0.435 * ease
                - 0.365 * closer
                - 0.103 * hug
                + 1.25 * melee
            )
        )
        if not j:
            x -= 8.045 * (1.0 - descend)
        lift = (0.671 + 0.339 * melee) * (1.0 - blastoff) + par * (1.879 + 0.23 * j)
        if j:
            lift *= descend
            x += 1.45 * (1.0 - descend)
        else:
            lift += 4.82 * (1.0 - descend)
        lift += 0.176 * ease + 0.232 * gleeful + 0.186 * losing + 0.094 * punch
        zz = 0.212 + 0.19 * par - 0.052 * ease - 0.191 * closer
        roll = -sign * 0.23 * melee - sign * 2 * pi * ease + sign * 0.139 * nap + sign * 0.12 * gleeful
        roll -= drive * 0.266
        tilt = 0.261 * tired - 0.151 * air + 0.065 * pop - 0.246 * final - 0.172 * losing
        yaw = -sign * (0.87 - 0.314 * par - 0.286 * ease - 0.443 * joy)
        opened = (
            max(
                tired,
                elated,
                final,
                0.93 * smooth(0.781, 1.08, losing),
                blink(t, 22.71, 24.059, 27.962 + 0.291 * j),
            ),
            0.85 - 0.72 * ease,
            0.363
            + 0.19 * losing
            + 0.376 * melee
            + 0.227 * air
            - 0.272 * tired
            + 0.331 * joy
            - 0.348 * j * (1.0 - tired),
            0.157 + 0.804 * joy + 0.54 * (1.0 - ease) * (1.0 - j),
        )
        gaze = (
            -sign * (0.103 + 0.057 * pop),
            0.118 * melee - 0.129 * pop + 0.062 * joy,
            0.99 - 0.37 * air,
            0.0,
        )
        if sec < 25.33:
            # The near caster turns her cheeks into the tracking camera.
            yaw += (
                0.495
                * sign
                * window(
                    sec,
                    22.27 if not j else 23.48,
                    22.49 if not j else 23.91,
                    22.981 if not j else 24.85,
                    23.31 if not j else 25.33,
                )
            )
        if t > 26.733:
            surprise = window(t, 26.742, 27.014, 27.231, 27.498)
            listen = window(t, 27.126, 27.396, 28.308, 28.67)
            yaw += -sign * 0.429 * trade + watch * (-0.433 if j else 0.144)
            roll += sign * 0.138 * trade + (0.107 if j else 0.281) * bump
            tilt -= 0.225 * watch
            stretch += 0.064 * surprise + 0.044 * trade + (0.023 if j else -0.241) * bump
            lift -= 0.153 * gleeful
            if not j:
                lift += 0.085 * abs(sin(15.0 * t)) * laugh
                stretch += 0.062 * cos(24.0 * t) * laugh
            eye = max(
                tired,
                blink(t, 27.454 + 0.263 * j),
                bump if not j else 0.0,
                smooth(28.649 + 0.514 * j, 28.91 + 0.484 * j, t),
            )
            open_mouth = blend(
                0.105 + 0.181 * surprise + 0.147 * watch,
                0.144 if j else 1.057 + 0.22 * sin(t * 23.0),
                laugh,
            )
            smile = blend(0.084 + 0.15 * trade, 0.762 if j else 0.998, laugh)
            blendin = smooth(26.733, 27.015, t)
            opened = blend(V(*opened), V(eye, 0.18 + 0.58 * surprise, open_mouth, smile), blendin)
            gaze = (
                -sign * (0.161 + 0.19 * trade) - 0.128 * watch,
                0.28 * watch - 0.157 * surprise,
                0.978 - 0.353 * surprise,
                0.0,
            )
        b = body(
            g,
            t,
            j,
            x,
            lift,
            zz,
            yaw,
            tilt,
            roll,
            stretch,
            1.0,
            opened,
            gaze,
            0.24 + 0.698 * melee + 0.416 * joy + 0.24 * gleeful,
            tired + 0.38 * air,
        )
        if not j:
            cap_top = b.p[1] + 0.826 * stretch
        if t < 22.81 and not j:
            for k in range(51):
                u = k / 51
                g.spark(
                    b.p + V(-1.837 * u, 0.677 + 1.4 * u + 0.38 * sin(k * 3), 0.185 * cos(k * 2.4)),
                    0.17,
                    GOLD,
                    1.364 * (1.0 - u) * (1.0 - descend),
                    3,
                    2.39,
                    4.32,
                )
        if arrive < t < arrive + 0.943:
            spray(g, V(x, 0.138, zz), t - arrive, 0.729, not j, small=True, seed=j * 3)
    # A remnant of the fused spell drips onto the grass, sleeps, then springs to life.
    if t > 24.52:
        drop = smooth(24.59, 26.381, t)
        speed = max(0.0, min(1.0, (t - 26.768) / 0.718))
        hop = 4.0 * speed * (1.0 - speed)
        # The little one crouches, leaps from the grass to the crown, then
        # takes a second, shorter arc back. Both feet inherit the moving parent.
        up = min(1.0, max(0.0, (t - 27.642) / 0.596))
        down = min(1.0, max(0.0, (t - 28.312) / 0.536))
        perch = up - down
        airpath = 4.0 * (up * (1.0 - up) + down * (1.0 - down))
        prep = window(t, 27.492, 27.612, 27.645, 27.738)
        z = 0.347 + 0.426 * drop + 0.141 * hop - 0.284 * perch
        sx = blend(-5.0, g.flame[0] + 0.219, perch) + 0.132 * airpath
        size = 0.247 * smooth(24.529, 25.297, t) + 0.235 * smooth(26.189, 26.917, t)
        deform = 1.0 - 0.522 * window(t, 26.119, 26.491, 26.707, 26.978) + 0.184 * hop + bounce(t, 27.486)
        deform += (
            0.197 * airpath
            - 0.321 * prep
            - 0.242 * bump
            - 0.274 * window(t, 28.778, 28.857, 28.887, 29.068)
        )
        lift = 0.163 + 1.78 * (1.0 - drop) + 0.867 * hop
        lift = blend(lift, cap_top - 0.021, perch) + (1.103 if down == 0.0 else 0.876) * airpath
        if size > 0.001:
            if t < 26.77:
                g.geom(
                    "jelly",
                    V(sx, lift + 0.358 * deform, z),
                    V(0.474 / sqrt(deform), 0.352 * deform, 0.443 / sqrt(deform)) * size / 0.418,
                    "e76cff",
                    43,
                    Y(t * 3.41),
                )
                for i in range(9):
                    a = i * 2.4 + 4 * t
                    q = V(sx, lift + 0.367 * deform, z) + V(cos(a), 0.41 * sin(a * 3), sin(a)) * (
                        0.51 + 1.43 * (1.0 - drop)
                    )
                    g.spark(q, 0.142, PINK if i % 2 else MOON, 0.96, 1, t)
            else:
                body(
                    g,
                    t,
                    2,
                    sx,
                    lift,
                    z,
                    0.624 * sin(4.1 * t) * (1.0 - closer) - 0.434 * prep,
                    -0.157 + 0.166 * airpath,
                    -0.298 * sin(4.764 * t) * (1.0 - closer * 0.75) + 0.287 * airpath,
                    deform,
                    size,
                    (max(blink(t, 27.496, 28.348), smooth(29.344, 29.628, t)), 0.02, 0.83, 0.998),
                    (0.02, 0.089, 0.94, 0.0),
                    0.84,
                )
                if 0.0 < t - 28.231 < 0.451:
                    dt = t - 28.231
                    for j in range(18):
                        a = j * 2.4
                        g.launch(
                            V(g.flame[0], cap_top, 0.328),
                            V(cos(a) * 2.44, 2.93 + 0.72 * sin(a), 0.526 * sin(2.0 * a)),
                            dt,
                            0.064 + 0.012 * cos(a),
                            GOLD if j % 2 else "ffcf93",
                            1.247 * smooth(0.437, 0.058, dt),
                            5,
                        )
                burst = t - 26.763
                if burst < 0.83:
                    for i in range(27):
                        a = i * 2.4
                        g.launch(
                            V(-5.0, 0.401, 0.68),
                            V(cos(a) * 2.75, 3.83 + 0.562 * sin(i * 3), sin(a) * 1.41),
                            burst,
                            0.028 + i % 4 * 0.012,
                            GOLD if i % 3 else PINK,
                            1.42 * smooth(0.867, 0.242, burst),
                            5,
                        )
    g.flash = 0.071 * punch + 0.722 * window(t, 24.358, 24.413, 24.469, 24.66)

    shake = window(t, 24.346, 24.419, 24.488, 24.938)
    camera = smooth(24.31, 24.998, t)
    settle = smooth(24.988, 26.742, t)
    at = V(
        -5.0 + 0.137 * shake * cos(t * 115),
        1.49
        + 0.521 * melee
        + 0.861 * camera
        - 1.361 * settle
        + 0.041 * pop
        + 0.154 * joy
        + 0.088 * shake * sin(114 * t),
        0.337 * settle,
    )
    truck = smooth(22.798, 24.287, t)
    offset = V(
        -2.34 + 4.21 * truck - 2.247 * settle + 0.376 * closer,
        0.909 - 0.724 * truck + 1.95 * camera - 1.125 * settle + 0.166 * joy,
        10.496 - 2.583 * truck + 5.466 * camera - 5.711 * settle - 0.974 * closer,
    )
    enter = 1.0 - smooth(22.114, 22.95, t)
    at += V(-3.9 * enter, 2.5 * enter + 0.74 * melee, 0.0)
    offset += V(-1.6 * enter, 1.23 * enter, 5.8 * enter + 4.56 * melee)
    at += V(0.27 * drive + 0.087 * punch * cos(sec * 109.0), 0.067 * punch * sin(sec * 154.0), 0.0)
    offset[2] += 0.391 * punch - 0.693 * window(sec, 23.254, 23.81, 24.138, 24.362)
    bank = (
        0.041 * sin(87 * t) * shake - 0.057 * (1.0 - truck) + 0.126 * enter + 0.05 * drive - 0.021 * punch
    )
    if sec < 25.57:
        # Stay on the same side of the action line for the full 120 degree pass.
        arc_angle = np.deg2rad(
            -60.0
            + 53.0 * smooth(22.51, 23.308, sec)
            + 26.0 * smooth(23.26, 23.91, sec)
            + 41.0 * smooth(23.93, 34.075, sec)
        )
        pivot = (arc_angle - np.arctan2(offset[0], offset[2])) * smooth(25.57, 34.075, sec)
        offset[2] += 2.415 * window(sec, 23.51, 23.894, 24.226, 24.422)
        offset = Y(pivot) @ offset
        offset[1] += abs(sin(arc_angle)) ** 2 * 2.87 * smooth(25.33, 24.23, sec)
        if 23.31 <= sec < 23.49 or 23.64 <= sec < 23.81:
            red = sec < 23.6
            sign = 1 if red else -1
            p = g.flame if red else g.ice
            phase = smooth(23.31, 23.49, sec) if red else smooth(23.64, 23.81, sec)
            at = p + V(0.134 * sign, 0.14, 0.123)
            eye = p + V(sign * (1.86 + 0.175 * phase), 0.184 + 0.369 * phase, 3.681 - 0.47 * phase)
            return eye, at, 35.1, -sign * 0.094
    if t > 26.88:
        # Track the bounce before opening the frame over the island.
        pull = smooth(28.913, 30.101, t)
        lift = window(t, 27.595, 27.98, 28.575, 28.909)
        at += V(-0.392 * lift, 0.613 * lift + 0.683 * pull, -0.264 * pull)
        offset += V(0.411 * lift - 0.889 * pull, -0.378 * lift - 1.314 * pull, 0.868 * lift + 6.953 * pull)
        bank += 0.039 * lift - 0.011 * pull
        return at + offset, at, 36.8 - 5.42 * settle - 2.14 * closer + 10.35 * pull, bank
    return at + offset, at, 36.8 - 5.42 * settle - 2.14 * closer, bank
