"""Explosions as volumes: each blast becomes a cluster of hot puffs, lumps of burning stone and the smoke they drag.

The puffs are splatted into voxels and ray marched with a temperature channel (see volsmoke), so a blast has a white-hot
heart, tongues of coloured flame and sooty smoke rolling over itself, instead of a flat glow."""
from math import exp

import numpy as np

UP = np.array((0., 1., 0.))


def _rgb(c):
    return np.array([int(c[i:i + 2], 16) / 255. for i in (0, 2, 4)])


def _sm(a, b, x):
    x = min(max((x - a) / (b - a), 0.), 1.)
    return x * x * (3 - 2 * x)


def life(size):
    return .80 + .16 * min(size, 3.)


def blast(g, p, age, size, col, edge=None, dirt=True):
    """Ask for one explosion: centre, seconds since it went off, size and its flame colours."""
    if 0. <= age < life(size) and size > .05:
        g.fires.append((np.asarray(p, 'f8').copy(), float(age), float(size), _rgb(col), _rgb(edge or col), bool(dirt)))


def puffs(fires):
    """Turn the requested blasts into balls for the voxel block: centres, radii, fill, temperature, flame colour."""
    c, r, m, h, col = [], [], [], [], []

    def add(p, radius, fill, heat, tint):
        if fill > .02 and radius > .03:
            c.append(p); r.append(radius); m.append(fill); h.append(heat); col.append(tint)

    for p, age, s, a_col, b_col, dirt in fires:
        end = life(s)
        seed = int(abs(p[0] * 131 + p[1] * 57 + p[2] * 211)) % 997
        rng = np.random.default_rng(seed)
        out = 1 - exp(-age * 7.5)                      # the shell races out, then hangs
        fade = 1 - _sm(end * .42, end, age)
        rise = UP * age * age * .9 * min(s, 2.)
        cool = exp(-age * (4.2 if s < 1.5 else 2.4))      # a fuel fire holds its heat longer than a small burst
        n = 7 if s < 1. else 11
        add(p + rise * .6, s * (.34 + .50 * out + .25 * age), .92 * fade, min(1., 1.25 * exp(-age * (5. if s < 1.5 else 2.8))), a_col)
        for i in range(n):                             # lobes thrown outward, each with its own speed
            y = 1 - 2 * (i + .5) / n
            rad = np.sqrt(max(0., 1 - y * y)); ang = i * 2.39996 + seed
            d = np.array((np.cos(ang) * rad, y * .8 + .18, np.sin(ang) * rad))
            sp, sz, heat_k = rng.uniform(.55, 1.25), rng.uniform(.24, .46), rng.uniform(.75, 1.3)
            q = p + d * s * 1.65 * out * sp + rise
            add(q, s * sz * (.55 + .75 * out + .55 * age), .84 * fade, min(1., 1.15 * cool ** heat_k), a_col if i % 3 else b_col)
            bridge = p + d * s * .9 * out * sp + rise + rng.normal(0, .16, 3) * s      # ties each lobe back to the heart
            add(bridge, s * sz * (.45 + .60 * out + .45 * age), .66 * fade, min(1., cool ** heat_k), a_col)
        for j in range(5 if s >= 1. else 3):           # fast tongues of flame that break the round outline
            d = rng.normal(0, 1, 3); d[1] = abs(d[1]) * .8 - .15; d /= np.linalg.norm(d)
            reach = s * rng.uniform(2.3, 3.3) * (1 - exp(-age * 9.))
            for k in range(4):
                u = 1 - k * .2
                add(p + d * reach * u + rise * u, s * (.09 + .055 * k) * (.7 + .8 * age), .85 * fade,
                    min(1., (1.1 - .1 * k) * exp(-age * 5.5)), b_col if j % 2 else a_col)
        if s >= .9 and dirt:                           # the smoke trails of the burning stones
            for pos, vel, size_ in chunks(p, age, s):
                for k in (1, 2, 3, 4):
                    back = age - k * .045
                    if back > 0:
                        add(_fly(p, vel, back) + UP * k * .03, size_ * (1.1 + .55 * k), .55 * fade * (1 - k * .16),
                            .42 * exp(-back * 3.) if k == 1 else 0., a_col)
    if not c:
        return None
    return (np.array(c), np.array(r), np.array(m), np.array(h), np.array(col))


def _fly(p, vel, t):
    drag = 1.3
    return p + vel * ((1 - exp(-drag * t)) / drag) - UP * 4.9 * t * t


def chunks(p, age, s):
    """Lumps of stone blown out of a blast: position, launch velocity and size of each."""
    seed = int(abs(p[0] * 131 + p[1] * 57 + p[2] * 211)) % 997
    rng = np.random.default_rng(seed + 1)
    out = []
    for _ in range(int(min(5 + 5 * s, 16))):
        d = rng.normal(0, 1, 3); d[1] = abs(d[1]) * .9 + .1; d /= np.linalg.norm(d)
        vel = d * s ** .6 * rng.uniform(6.5, 13.)
        out.append((_fly(p, vel, age), vel, (.05 + .10 * rng.uniform() ** 2) * s ** .5))
    return out


def stones(g, turn):
    """The burning stones themselves, as solid rock in the scene."""
    for p, age, s, a_col, b_col, dirt in g.fires:
        if s < .9 or not dirt:
            continue
        shrink = 1 - _sm(life(s) * .55, life(s) * .95, age)
        for n, (pos, vel, size) in enumerate(chunks(p, age, s)):
            if shrink > .02 and pos[1] > -1.:
                g.geom('stone', pos, np.array((size * 1.25, size * .8, size)) * shrink, ('3a2620', '4a2e22', '2c1f1f')[n % 3], 6,
                       turn(age * (7 + n % 5) + n, age * (5 + n % 3) - n))
