"""Geometry helpers shared by the lake battle."""

from slime import *
from math import tau
import pyro

UP = V(0, 1, 0)
SIDE = V(1, 0, 0)
FRONT = V(0, 0, 1)
ROSE = "ff4699"
SAKURA = "ffb3d5"
WHITE = "f9ffff"
INDIGO = "6742fe"
INK = "2a0e37"


def W(x, y, z=0.0):
    return MID + V(x, y, z)


def sat(x):
    return max(0.0, min(1.0, x))


def u(t, a, b):
    return sat((t - a) / (b - a))


def pulse(t, k, w):
    return exp(-(((t - k) / w) ** 2))


def shot(at, off, lens=38, bank=0):
    return at + V(*off), at, lens, bank


def orbiter(at, dist, angle, ht, lens=38, bank=0):
    return shot(at, (dist * sin(angle), ht, dist * cos(angle)), lens, bank)


def boom(g, t, p, start, colors=(CYAN, MOON), s=1.0, n=60, flame=True):
    """flame: off where bodies or fists collide, since nothing there can burn: light, sparks and a shock ring only."""
    age = t - start
    if not 0 <= age < 0.87:
        return
    fall = smooth(0.87, 0.09, age)
    import slime                                                # for the camera
    near = min(1.0, max(0.2, (float(np.linalg.norm(slime.VIEW[0] - p)) - 2.5) / 5.0))     # a blast at arm's length must not fog the shot
    for j in range(n):
        a = 2.399963 * j
        v = V(cos(a), sin(a) + 0.3, 0.84 * cos(j * 5.67)) * s * (1.7 + 6.32 * (j * 0.6762 % 1))
        g.launch(p, v, age, (0.02 + 0.033 * (j * 0.37 % 1)) * s, colors[j % len(colors)], 1.57 * fall, 5)
    if flame:
        pyro.blast(g, p, age, s * 0.82 * near, colors[0], colors[1 % len(colors)])
    elif age < 0.16:                                            # the flash of the impact itself, and a second front
        g.spark(p, (0.9 + age * 6.0) * s, "fff4e0", 1.1 * (1 - age / 0.16) * near, 1, 0.4)
        ring(g, p, (0.2 + age * 11.0) * s, "ffffff", Y(1.2) @ X(0.3))
    if age < 0.1:
        g.spark(p, (0.5 + age * 5.0) * s, colors[0], 1.6 * (1 - age / 0.1) * near, 1)
    for i in range(1):
        ring(
            g,
            p,
            (0.08 + age * (4.0 + i)) * s * fall,
            colors[i % len(colors)],
            Y(0.23 + i * 0.95) @ X(0.24),
        )


def poof(g, p, t, size=1, dense=1):
    """A clone vanishing: one white cloud that bursts outwards, rolls and thins (ray marched with the other smoke)."""
    if not 0 <= t < 0.74:
        return
    fade = smooth(0.56, 0.08, t)
    out = 1 - 2.718 ** (-t * 8.5)
    for j in range(13):
        a = j * 2.39996
        y = 1 - 2 * (j + .5) / 13
        rad = (1 - y * y) ** .5
        d = V(cos(a) * rad, y * .75, sin(a) * rad)
        q = p + d * size * (0.22 + 1.05 * out + 0.80 * t * (j % 3) / 2) + UP * t * 0.55 * size
        g.spark(q, size * (0.14 + 0.05 * (j % 4) + 0.15 * out) * dense ** 0.5, "f2f8ff", 0.38 * fade * fade * dense, 9, j * 2.1)
    for j in range(17):
        a = 2.399963 * j
        v = V(cos(a), sin(a) + 0.3, 0.84 * cos(j * 5.67)) * size * (2.2 + 5.0 * (j * 0.6762 % 1))
        g.launch(p, v, t, (0.009 + 0.012 * (j * 0.37 % 1)) * size, WHITE if j % 2 else CYAN, 1.5 * fade, 5)
    if t < 0.1:
        g.spark(p, (0.4 + t * 4.0) * size, CYAN, 1.3 * (1 - t / 0.1), 1)


def light(g, p, power, ice=0):
    g.star = p
    g.glow = power
    g.flashlight = ice


def blade(g, t, p, H, size, frac=1, broken=False):
    """Guard, silk binding, blade and reflected bevels share a wrist pivot."""
    h = Rig(g, p, H @ S(size))
    h.add((0, -0.02, 0), (0.062, 0.37, 0.052), "231436", 84, m="swordgrip")          # cord wound handle and its cap
    for y in (-0.149, -0.02, 0.109, 0.238):                                          # ray skin in the gaps of the binding
        for side in (-1, 1):
            h.add((0, y, 0.040 * side), (0.009, 0.020, 0.004), "b9a58a", 3, m="gem")
    h.add((0, 0.345, 0), (0.205, 0.028, 0.165), "c99a3c", 3, m="tsuba")
    h.add((0, 0.385, 0), (0.092, 0.016, 0.066), "8a6a2a", 3, m="tsuba")              # spacer
    h.add((0, 0.445, 0), (0.105, 0.052, 0.050), "ffd878", 3, m="gem")                # the collar that holds the blade
    h.add((0, 0.345, 0.150), (0.030, 0.040, 0.030), "53fff4" if broken else ROSE, 8, m="shard")
    if frac < 0.006:
        return
    length = (1.03 if broken else 2.13) * frac
    width = 0.188 if broken else 0.103
    h.add((0, 0.39 + 0.5 * length, 0), (width * 1.15, 0.5 * length, 0.04), "a89cf9" if broken else "ffc4dd", 95, m="katana")
    if broken:
        for j in (-1, 1):
            h.add(
                (j * 0.128, 0.37 + length, 0),
                (0.055, 0.13 + 0.06 * j, 0.04),
                "eaefff",
                8,
                Z(-0.63 * j),
                "shard",
            )
    else:
        g.spark(h.world((0, 0.42 + length, 0)), 0.37, ROSE, 1.75, 1, t * 2)


def fist(g, t, o, d, s, spin):
    # A black lacquered glove, four knuckles, bent thumb and double cuff.
    R = fit(d) @ Y(spin)
    r = Rig(g, o, R @ S(s))
    g.geom("fist", o, s, "a80f24", 91, R)                              # one sculpted hand, knuckles forward
    r.add((0, -0.50, -0.02), (0.292, 0.085, 0.292), "ff3627", 91, m="orb")    # the cuff
    import slime                                                # for the camera: up close the glow would bleach the glove
    g.spark(o, 0.95 * s, FIRE, 0.4 * min(1.0, max(0.0, (float(np.linalg.norm(slime.VIEW[0] - o)) - 3.5) / 7.0)))
