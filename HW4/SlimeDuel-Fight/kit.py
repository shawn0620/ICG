"""Geometry helpers shared by the lake battle."""

from slime import *
from math import tau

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


def boom(g, t, p, start, colors=(CYAN, MOON), s=1.0, n=60):
    age = t - start
    if not 0 <= age < 0.87:
        return
    fall = smooth(0.87, 0.09, age)
    for j in range(n):
        a = 2.399963 * j
        v = V(cos(a), sin(a) + 0.3, 0.84 * cos(j * 5.67)) * s * (1.7 + 6.32 * (j * 0.6762 % 1))
        g.launch(p, v, age, (0.02 + 0.033 * (j * 0.37 % 1)) * s, colors[j % len(colors)], 1.57 * fall, 5)
    g.spark(p, (0.49 + age * 2.7) * s, colors[0], 1.28 * fall)
    for i in range(2):
        ring(
            g,
            p,
            (0.08 + age * (4.0 + i)) * s * fall,
            colors[i % len(colors)],
            Y(0.23 + i * 0.95) @ X(0.24),
        )


def poof(g, p, t, size=1):
    if not 0 <= t < 0.74:
        return
    for j in range(19):
        a = j * 2.4
        h = smooth(0.73, 0.08, t)
        q = p + V(cos(a), 0.66 * sin(a) + 0.62 * t, 0.68 * sin(3 * a)) * (0.37 + t * 1.6) * size
        g.spark(
            q, size * (0.29 + 0.104 * (j % 4) + 0.46 * t), "dbf5ff" if j % 2 else "9ac8f8", 0.96 * h, 6
        )
    boom(g, t, p, 0.0, (WHITE, CYAN), 0.6 * size, 29)


def light(g, p, power, ice=0):
    g.star = p
    g.glow = power
    g.flashlight = ice


def blade(g, t, p, H, size, frac=1, broken=False):
    """Guard, silk binding, blade and reflected bevels share a wrist pivot."""
    h = Rig(g, p, H @ S(size))
    h.add((0, 0, 0), (0.075, 0.35, 0.075), "2b184c", 3, m="log")
    for i in range(7):
        h.add(
            (0, -0.28 + i * 0.09, 0),
            (0.079, 0.023, 0.078),
            "ffaf43" if i % 3 == 0 else "c63870",
            3,
            Z(-0.18),
            "gem",
        )
    h.add((0, -0.356, 0), (0.09, 0.12, 0.09), GOLD, 3, m="shard")
    h.add((0, 0.345, 0), (0.37, 0.064, 0.149), "ffc351", 3, m="gem")
    for sign in (-1, 1):
        h.add((0.285 * sign, 0.417, 0), (0.081, 0.182, 0.065), "fbd667", 3, Z(-sign * 0.64), "thorn")
    h.add((0, 0.343, 0.138), (0.101, 0.11, 0.075), "53fff4" if broken else ROSE, 8, m="shard")
    if frac < 0.006:
        return
    length = (1.03 if broken else 2.13) * frac
    width = 0.188 if broken else 0.103
    h.add(
        (0, 0.39 + 0.5 * length, 0),
        (width, 0.5 * length, 0.045),
        "a89cf9" if broken else "ffe6ec",
        3,
        m="log",
    )
    h.add((width * 0.83, 0.39 + length * 0.5, 0.014), (0.029, length * 0.51, 0.029), WHITE, 7, m="log")
    h.add(
        (0, 0.39 + length * 0.5, 0.04), (0.019, 0.5 * length, 0.014), CYAN if broken else ROSE, 7, m="log"
    )
    h.add((0.027, 0.39 + length, 0), (width * 0.8, 0.165, 0.039), WHITE, 7, Z(-0.27), "shard")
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
    r = Rig(g, o, fit(d) @ Y(spin) @ S(s))
    r.add((0, 0, 0), (0.45, 0.51, 0.395), "9b1026", 91, m="orb")
    for k in range(4):
        x = (k - 1.5) * 0.204
        r.add((x, 0.292 - 0.042 * abs(x), 0.073), (0.146, 0.27, 0.304), "c91a24", 91, Z(-x * 0.37), "orb")
        r.add((x, 0.30, -0.163), (0.084, 0.157, 0.096), "ff3627", 7, m="gem")
    r.add((-0.21, 0.036, 0.327), (0.189, 0.331, 0.172), "d91929", 91, Z(-0.987), "orb")
    for y, c in ((-0.33, GOLD), (-0.43, FIRE)):
        ring(g, r.world((0, y, 0)), 0.327 * s, c, r.r @ X(1.571) / s)
    g.spark(o, 0.95 * s, FIRE, 0.58)
