from kit import *


def coda(t):
    h = 24.39 + (t - 36) * 1.4025
    g = newscene(h)
    g.clock = h
    eye, at, lens, bank = finale(g, h)
    pollen(g, h, at)
    g.flash = max(g.flash, 0.89 * smooth(36.28, 36, t))
    return g, eye, at, lens, bank, 1.0, 2.57


from bisect import bisect_right


class Path:
    """Cubic Hermite, limiting slopes at reversals to avoid overshooting the water."""

    def __init__(self, keys):
        self.times = [a[0] for a in keys]
        q = self.points = np.array([W(*k[1:]) for k in keys])
        s = np.diff(q, axis=0) / np.diff(self.times)[:, None]
        a, b = s[:-1], s[1:]
        self.m = np.zeros_like(q)
        self.m[1:-1] = np.where(a * b > 0, 2 * a * b / np.where(a * b > 0, a + b, 1), 0)

    def __call__(self, t):
        j = min(len(self.times) - 2, max(0, bisect_right(self.times, t) - 1))
        h = self.times[j + 1] - self.times[j]
        x = sat((t - self.times[j]) / h)
        return blend(self.points[j], self.points[j + 1], x * x * (3 - 2 * x)) + x * (1 - x) * h * (
            (1 - x) * self.m[j] - x * self.m[j + 1]
        )


def clone(g, t, p, scale, j):
    if scale < 0.005:
        return
    old = g.mood[1].copy(), g.gaze[1].copy(), g.ice
    jelly(
        g,
        t,
        1,
        p,
        -0.86,
        0.13,
        0.44 * sin(t * 6 + j),
        1 + 0.16 * sin(7 * t + j),
        scale,
        (0, 0.67, 0.31, 0.7),
        (0.06, 0, 1, 0),
        0.84,
        0.72,
    )
    g.mood[1], g.gaze[1], g.ice = old
    g.actors.pop()


CUTS = [
    (t, 0.057, x, y)
    for t, x, y in [
        (0.71, 0.86, -0.22),
        (1.79, -0.57, 0.33),
        (2.62, -0.9, 0.05),
        (3.88, 0.84, 0.16),
        (4.76, 0.83, 0),
        (5.53, 0.85, 0.17),
        (6.74, 0, 0.87),
        (7.94, 0, 0.84),
        (9.29, -0.82, -0.3),
        (10.52, 0.17, -0.92),
        (11.87, 0.91, 0.06),
        (13.07, 0.63, -0.2),
        (14.01, 0, 0),
        (15.45, -0.75, 0.05),
        (16.48, -0.73, 0.21),
        (17.96, -0.85, 0),
        (19.16, 0.16, 0.87),
        (20.78, -0.11, 0.91),
        (22.13, -0.86, 0.13),
        (23.41, -0.88, 0.17),
        (24.69, 0.76, 0),
        (25.86, 1, 0.23),
        (26.97, 0.79, -0.31),
        (28.35, 0.02, 0.84),
        (29.57, 0.9, -0.21),
        (30.92, 0, 0),
        (32.51, -0.9, 0.04),
        (33.42, 0.85, 0.17),
        (34.01, 0, 0),
        (34.48, 0.77, 0.33),
        (35.22, 0, 0),
    ]
]


def world_time(t):
    return t - min(3.19, max(0, t - 14.77))


def lake(p):
    return V(p[0], 0.025, p[2])


red = Path(
    [
        (0, -15, 8.7, -2),
        (0.33, -13, 9.42, -1.1),
        (0.75, -6, 2.53, 0.81),
        (0.96, -1.03, 1.04, 0.22),
        (1.06, -0.82, 1.07, 0.14),
        (1.21, -1.68, 1.46, -0.14),
        (1.36, -0.79, 1.96, 0.09),
        (1.59, -1.43, 2.83, 0.37),
        (1.78, -0.88, 2.62, 0.03),
        (1.88, -0.89, 2.54, 0.13),
        (2.35, -10.64, 0.64, 1.08),
        (2.9, -14.36, 1.11, 1.54),
        (3.42, -14.77, 0.64, 0.67),
        (3.94, -13.14, 1.25, -0.17),
        (4.49, -11.48, 2.43, -0.86),
        (5.24, -10.15, 0.69, 0.31),
        (6.51, -7.71, 1.5, 1.76),
        (7.31, -6.6, 0.66, -0.14),
        (8.64, -8.28, 2.1, 1.58),
        (9.44, -10.11, 0.67, 1.41),
        (9.87, -11.02, 3.65, 0.11),
        (10.21, -10.56, 3.84, -0.41),
        (10.73, -10.7, 0.64, -0.11),
        (11.41, -9.43, 1.51, 1.23),
        (12.25, -7.41, 3.54, 2.61),
        (12.99, -6.03, 0.63, 0.28),
        (13.89, -7.87, 1.88, -1.31),
        (14.77, -5.3, 2.51, 0.24),
        (17.96, -5.3, 2.51, 0.24),
        (18.06, -5.46, 2.51, 0.24),
        (18.53, -16.3, 4.34, -1.56),
        (18.8, -17.04, 4.22, -1.76),
        (19.38, -15.28, 0.68, 0.43),
        (20.74, -14.46, 1.46, 1.81),
        (21.97, -15.45, 0.57, 1.14),
        (22.78, -15.84, 1.26, 0.31),
        (23.56, -15.21, 0.62, 0.38),
        (24.08, -13.57, 2.51, 0.28),
        (24.83, -12.89, 2.73, 0.13),
        (25.6, -10.41, 2.37, 0.47),
        (26.18, -7.05, 0.63, 1.39),
        (26.7, -1.01, 2.67, 0.33),
        (27.13, 2.47, 1.81, 0.37),
        (27.46, 3.21, 2.35, 0.08),
        (27.79, 3.91, 3.22, -0.22),
        (28.15, 4.65, 4.78, -0.49),
        (28.53, 5.35, 6.64, -0.33),
        (28.88, 5.79, 7.57, 0.01),
        (29.27, 6.42, 8.5, 0.41),
        (29.71, 3.11, 7.51, 1.41),
        (30.28, -4.8, 2.22, 1.08),
        (30.85, -9.12, 0.63, 0.83),
        (31.86, -12.33, 1.32, 0.58),
        (32.45, -12.91, 0.58, 0.02),
        (33.12, -9.6, 1.24, 0.05),
        (33.62, -5.83, 2.99, 0),
        (34.07, -2.81, 3.55, 0),
        (34.21, -2.81, 3.55, 0),
        (34.93, -1.02, 3.68, 0.18),
        (35.31, -0.71, 3.75, 0.28),
        (35.98, -13, 1, 2),
    ]
)
blue = Path(
    [
        (0, 15, 9.6, -2),
        (0.41, 12, 8, -1),
        (0.76, 5.96, 1.85, -0.39),
        (0.96, 0.91, 1.07, 0.1),
        (1.06, 0.85, 1.12, 0.1),
        (1.22, 1.23, 1.71, 0.21),
        (1.36, 0.9, 1.96, 0.12),
        (1.6, 1.13, 2.9, 0.51),
        (1.78, 0.82, 2.63, 0.24),
        (1.88, 0.86, 2.53, 0.14),
        (2.27, 8.67, 0.68, -1.24),
        (3.53, 12.77, 2.14, 0.36),
        (4.11, 11.48, 0.68, 0.85),
        (4.78, 12.11, 2.72, 1.66),
        (5.12, 12.49, 1.44, 0.23),
        (5.79, 14.65, 3.43, -0.71),
        (6.17, 15.91, 2.93, -0.25),
        (6.65, 16.08, 6.38, 0.41),
        (7.08, 17.1, 10.68, -1.32),
        (7.53, 17.53, 9.69, -2.34),
        (8.05, 17.18, 10.24, -2.65),
        (9.1, 15.91, 10.39, -2.5),
        (10.11, 15.26, 9.98, -2.02),
        (11.67, 13.99, 11.66, -0.48),
        (12.4, 11.91, 6.54, 1.54),
        (13.23, 10.76, 2.56, -0.41),
        (13.64, 8.82, 0.64, 0.61),
        (14.77, 9.91, 2.53, 1.26),
        (15.64, 9.27, 3.26, 1.5),
        (16.41, 5.21, 1.16, 2.14),
        (17.89, 3.11, 3.68, 1.63),
        (18.69, 7.36, 2.65, 0.97),
        (19.65, 11.03, 5.06, 0.14),
        (20.47, 12.13, 4.81, -0.41),
        (21.37, 13.56, 8.62, -0.26),
        (22.19, 10.91, 8.23, 0.15),
        (23.21, 8.42, 2.25, 0.53),
        (24.41, 7.39, 0.71, 1.66),
        (25.55, 6.81, 2.94, 0.47),
        (26.62, 5.38, 0.67, -0.61),
        (27.13, 4.83, 1.91, 0.21),
        (27.46, 5.54, 2.51, 0.1),
        (27.79, 6.31, 3.46, -0.25),
        (28.15, 7.12, 4.87, -0.45),
        (28.53, 7.67, 6.73, -0.33),
        (28.88, 8.06, 7.93, 0.01),
        (29.27, 8.78, 8.33, 0.38),
        (29.39, 8.81, 8.33, 0.38),
        (29.93, 17.24, 7.4, -1.65),
        (30.16, 17.51, 7.38, -1.82),
        (30.73, 15.55, 5.76, 0.33),
        (31.37, 14.53, 6.53, 0.99),
        (32.51, 14.18, 5.61, 0.66),
        (32.91, 13.12, 5.19, 0.22),
        (33.56, 15.97, 4.5, 0.36),
        (34.94, 12.41, 3.41, 1),
        (35.97, 15, 2, 2),
    ]
)


def hero(t, i):
    return (red, blue)[i](t)


ROCK = ["3d3857", "555074", "716384", "847795", "584165"]


def rubble(g, p, t, k, scale=1):
    a = t - k
    if not 0 < a < 1.53:
        return
    for j in range(56):
        b = 2.4 * j
        q = p + scale * (V(cos(b), sin(b) + 0.26, sin(4 * b)) * a * (2 + j % 8) - UP * 6.3 * a * a)
        if q[1] < 0:
            continue
        r = (0.064 + 0.071 * (j % 5)) * scale * smooth(1.53, 0.59, a)
        g.geom("stone", q, V(r, r * 0.71, r * 0.88), ROCK[j % 5], 6, Z(b + 6 * a) @ Y(b - a * 5))
        if j % 3 == 0:
            g.spark(q, 0.68 * scale, "c6b4cc", 0.72 * smooth(1.13, 0.06, a), 6)


def peaks(g, t):
    # Basalt shelves behind each launch point. Broken blocks stay missing.
    for s in [-1, 1]:
        h = 9.02 if s == 1 else 7.84
        base = W(s * 18.9, 0, -4.85)
        for j in range(28):
            a = j * 2.4
            r = 3.6 * sqrt(j / 28)
            q = base + V(cos(a) * r, 0, sin(a) * r)
            top = h - (0.14 + j % 5 * 0.54 if j > 15 else 0.04 * cos(j))
            if j > 15 and q[2] > -3.9 and q[0] * s < -5 * s + 18.7:
                top -= 3.3 * smooth(6.02 if s > 0 else 18.43, 6.21 if s > 0 else 18.63, t)
            if s > 0 and t >= 29.86 and q[2] > -4.84:
                top -= 3.8 * smooth(29.86, 30.2, t)
            g.geom("log", q + UP * (top / 2), V(1.04, top / 2, 1.14), ROCK[j % 5], 6, Y(a))
            g.geom(
                "stone",
                q + UP * (top - 0.17),
                V(1.23, 0.33, 1.23),
                "448780" if j % 3 else "71b48a",
                5,
                Y(a),
            )
        for j in range(11):
            q = base + V(s * (j * 0.75 - 1), 0, -3.4 - 2.91 * cos(j))
            g.geom("shard", q, V(2.89, 9 + 6 * sin(j * 4), 3.21), ROCK[j % 5], 6, Z(0.18 * cos(j)) @ Y(j))
        for j in range(8):
            q = base + V(-1.1 + 0.21 * j, 0, 3.43)
            line(g, q, q + UP * (h - 1.48), 0.14, "83e8ff" if j % 3 else "d9ffff", 63, "log")
            a = (t * 1.39 + j * 0.61) % 1
            g.spark(q + UP * (h - 1.56) * a, 0.061, CYAN, 0.81, 3, 1.57, 5.6)
        for j in range(9):
            q = W(s * (4 + j * 1.42), 0, -12.4 - 1.48 * cos(j))
            g.geom("shard", q, V(1.72, 3.24 + 2.25 * cos(j * 2.2), 1.73), ROCK[j % 5], 6, Y(j))
    for k, path in [(6.03, blue), (18.49, red), (29.91, blue)]:
        rubble(g, path(k), t, k, 1.14)


def speed(g, t, path, p, v, i):
    amp = smooth(3.4, 11, np.linalg.norm(v))
    if amp > 0.02:
        for j in range(3):
            a = j * 2.094
            pts = [
                path(t - k * 0.021) + V(0, 0.42 * cos(a + k * 0.14), 0.56 * sin(a + k * 0.14))
                for k in range(15)
            ]
            streak(g, t, pts, (0.057 + 0.027 * j) * amp, (CYAN if i else FIRE), WHITE if i else GOLD)
        for j in range(26):
            q = path(t - 0.36 * (j / 26)) + V(0, sin(j * 2.4), cos(j * 2.4)) * (0.45 + 0.31 * cos(j))
            g.spark(q, 0.043, CYAN if i else GOLD, amp, 3, 0.11 * sin(j), 6)
    if p[1] < 2.41:
        g.ripple(lake(p), (t + 0.4 * i) % 1.3, 0.58)
        for j in range(18):
            a = (t + j * 0.028) % 0.5
            o = path(t - a)
            if o[1] < 1.36:
                for s in [-1, 1]:
                    g.launch(lake(o), V(cos(j), 1.32 + 0.51 * (j % 5), s * 2.4), a, 0.059, MOON, 1.12, 5)


def cast(g, t):
    for i, path in enumerate((red, blue)):
        h = 14.77 if not i and 14.77 < t < 17.96 else t
        p = path(h)
        v = (path(h + 0.035) - path(h - 0.035)) / 0.07
        s = 1 - 2 * i
        flip = sum(
            smooth(a, b, h)
            for a, b in (
                [
                    (1.89, 2.33),
                    (4.17, 4.99),
                    (6.36, 7.17),
                    (12.17, 13.29),
                    (18.04, 19.04),
                    (22.49, 23.88),
                    (29.42, 30.31),
                ]
                if i
                else [
                    (1.89, 2.39),
                    (9.34, 9.95),
                    (11.83, 12.91),
                    (18.09, 18.75),
                    (25.51, 26.41),
                    (29.61, 30.59),
                ]
            )
        )
        seal = window(h, 7.14, 7.48, 7.84, 8.11) if i else 0
        slash = window(t, 24, 24.2, 29.33, 29.64) * (1 - i)
        yaw = s * (0.83 + 0.24 * sin(3.47 * h)) * (1 - 0.82 * seal) + 0.51 * slash * sin(10.7 * t)
        tilt = 0.29 * sin(h * 4) + 0.2 * np.tanh(v[2] * 0.21)
        lean = -0.44 * np.tanh(v[0] * 0.19) + 0.12 * sin(h * 5 + i) - 0.32 * slash * sin(9 * t)
        roll = s * tau * flip + lean
        hit = max(
            pulse(h, k, 0.067)
            for k in (
                [
                    1,
                    1.36,
                    1.78,
                    5.12,
                    5.61,
                    6.02,
                    7.54,
                    27.13,
                    27.46,
                    27.79,
                    28.15,
                    28.53,
                    28.88,
                    29.27,
                    29.91,
                ]
                if i
                else [1, 1.36, 1.78, 9.43, 10.73, 18.03, 18.49, 19.39, 23.56, 26.18, 30.85, 32.45, 34.07]
            )
        )
        stretch = max(
            0.57,
            0.985
            + 0.23 * np.tanh(abs(v[1]) * 0.22)
            - 0.24 * smooth(0.96, 0.6, p[1])
            - 0.25 * hit
            + 0.066 * sin(10 * h),
        )
        cry = max(
            window(h, a, a + 0.11, b - 0.09, b)
            for a, b in (
                [
                    (6.46, 7.94),
                    (14.1, 15.27),
                    (15.44, 17.29),
                    (19.99, 22.16),
                    (30.22, 31.41),
                    (31.58, 32.74),
                ]
                if i
                else [
                    (2.69, 4.01),
                    (4.2, 5.81),
                    (9.43, 10.41),
                    (10.73, 13.87),
                    (22.94, 25.12),
                    (27.11, 29.32),
                    (33.15, 34.97),
                ]
            )
        )
        g.puppet = True
        jelly(
            g,
            h * 0.54 + 1,
            i,
            p,
            yaw,
            tilt,
            roll,
            stretch,
            1,
            (
                blink(
                    h, 1.02, 2.31, 3.45, 6.19, 7.29, 9.45, 10.72, 13.65, 18.49, 21.33, 26.18, 30.02, 32.47
                ),
                0.68 + 0.28 * cry,
                0.12 + 0.29 * hit + 0.74 * cry * (0.79 + 0.21 * sin(24 * h)),
                0.61 - 0.55 * cry,
            ),
            (0.12 * s, 0.04, 0.87, 0),
            0,
            lean,
        )
        g.puppet = False
        R = Y(yaw) @ Z(roll) @ X(tilt)
        for side in (-1, 1):
            o = p + R @ V(side * 0.61, -0.22, 0.26)
            d = p + R @ V(side * 0.98, -0.19 + side * 0.37 * sin(7 * h), 0.41) - unit(v) * 0.42
            if i:
                d = blend(d, p + Y(yaw) @ V(-side * 0.13, -0.22 + 0.13 * side, 0.95 + side * 0.083), seal)
            else:
                d = blend(
                    d,
                    p + V(-1.49 + 0.32 * side * sin(21 * h), 0.18 * side, 0.88 * side),
                    window(h, 2.84, 3.63, 3.91, 4.22),
                )
            if h > 9.35:
                d = hands(h, p, i, side, d)
            color = "67e4ff" if i else "ff7841"
            line(g, o, d, 0.145, color, 44, "orb")
            g.geom(
                "drop", d, V(0.2, 0.274, 0.19), color, 44, fit(d - o) if seal < 0.55 else Z(side * 1.01)
            )
        speed(g, h, path, p, v, i)
    return g.flame, g.ice


ARM_NEAR, ARM_FAR = "ff4a46", "8a1022"


def rgb_(c):
    return V(*[int(c[i : i + 2], 16) for i in (0, 2, 4)])


def gatling(g, t, A, B):
    if not 2.66 < t < 7.12:
        return
    for j in range(48):
        a = (t + j * 0.023) % 1
        q = red(t - a * 0.49) + V(-1.55 * a, 0.45 + 1.1 * a, 0.74 * cos(j * 2.4))
        g.spark(q, 0.22 + 0.29 * a, "ffdfcf", 0.47 * (1 - a), 6)
    for j in range(23):
        k = 4.29 + 0.062 * j
        f = t - k
        if not -0.52 < f < 0.62:
            continue
        side = (-1) ** j
        # each arm grows out of the hand on its own side of the body, low on the flank and behind the face
        paw = getattr(g, "paws", {}).get((0, -side), A + V(0.4, -0.2, side * 0.9))
        ahead = blue(t) - A
        ahead = unit(V(ahead[0], 0, ahead[2]))
        flank = V(-ahead[2], 0, ahead[0])
        out = flank * (1.0 if np.dot(paw - A, flank) >= 0 else -1.0)
        root = A + out * 1.02 - ahead * 0.16 - UP * 0.4
        opening_shot = t < 4.22      # the side-on close-up: fists fly from behind her, across the lens
        if opening_shot:
            root = A + V(0.17, -0.34, side * 0.66)
        aim = blue(k) + V(-0.98, 0.76 * sin(2.4 * j), 1.12 * cos(2.4 * j))
        if j % 4 == 0:
            aim = blue(k) - SIDE * 1.18
        d = unit(aim - root)
        q = window(f, -0.51, 0, 0.04, 0.51)
        p = blend(root + out * 0.6 - d * 0.4, aim, q) + V(0, 0.48 * sin(j), side * 1.76) * sin(q * pi)
        size = (0.84 + 0.43 * (j % 4 == 0)) * window(f, -0.52, -0.33, 0.29, 0.51) * (0.42 + 0.58 * smooth(0.0, 0.4, q))
        clear = 1 - smooth(5.72, 5.86, t)                # they snap back before the last, single fist
        size *= clear
        if opening_shot:
            p = blend(root - d * 1.8, aim, q) + V(0, 0.48 * sin(j), side * 1.76) * sin(q * pi)
            size = (0.84 + 0.43 * (j % 4 == 0)) * window(f, -0.52, -0.33, 0.29, 0.51)
        if size > 0.01:
            bend = root + (p - root) * 0.24 + out * 0.7 * q - UP * 0.2 * q      # out to the side first, then at him
            if opening_shot:
                bend = (root + p) * 0.5
            # one piece of rubber: the slime's own red at the shoulder, deepening into the glove's red
            thin = 0.7 if opening_shot else 1.0
            g.geom("orb", root, V(0.3, 0.26, 0.3) * min(1.0, size + 0.2) * thin, ARM_NEAR, 94)
            last = root
            segments = 48 if opening_shot else 20           # close to the lens the joins would show
            for n in range(1, segments + 1):
                u = n / segments
                q_ = root * (1 - u) ** 2 + bend * 2 * u * (1 - u) + p * u * u
                c = blend(rgb_(ARM_NEAR), rgb_(ARM_FAR), smooth(0.08, 0.9, u - 0.025))
                radius = (0.2 * min(1.0, size + 0.2) * (1 - u) + 0.17 * size * u - 0.03 * size * sin(u * pi)) * thin
                line(g, last - (q_ - last) * 0.04, q_, radius, "%02x%02x%02x" % tuple(int(x + 0.5) for x in c), 94, "cyl")
                last = q_
            fist(g, t, p, d, size, side * 2.04 + f * 2.25)
            if -0.31 < f < 0.18:
                ring(g, p - d * 0.64, (1.15 + 1.92 * f) * size, WHITE, fit(d) @ X(1.57))
        if j % 3 == 0:
            boom(g, t, aim, k, (GOLD, FIRE), 0.63, 26)


def opening(g, t, A, B):
    for k in [1.05, 1.85]:
        p = (red(k) + blue(k)) * 0.5
        boom(g, t, p, k, (FIRE, CYAN, WHITE), 1.6 if k == 1.85 else 0.5, 87)
        if k < t < k + 0.42 and k > 1.5:
            ring(g, p, (t - k) * 15, GOLD, Y(0.66) @ X(0.18))
            light(g, p, 1.23 * smooth(k + 0.42, k, t))
    for k, path in [
        (0.91, red),
        (2.35, red),
        (2.27, blue),
        (3.42, red),
        (4.11, blue),
        (5.24, red),
        (7.31, red),
    ]:
        spray(g, lake(path(k)), t - k, 1.73 if k < 3 else 0.91, False, k < 2, 2)
    gatling(g, t, A, B)


def lens(t, A, B):
    mid = (A + B) * 0.5
    if t < 0.71:
        f = u(t, 0, 0.71)
        return orbiter(mid, 30 - 14 * f, -0.31 + 0.48 * f, 4.8 - 2.23 * f, 42, 0.13 - 0.22 * f)
    if t < 1.79:
        f = u(t, 0.71, 1.79)
        return orbiter(
            mid,
            5.23 + 9.8 * (1 - smooth(0.71, 0.98, t)) + 0.9 * sin(7 * f),
            -0.98 + 1.92 * f,
            1.72 * cos(4 * f) + 0.71,
            42,
            0.26 * cos(6 * f),
        )
    if t < 2.62:
        f = smooth(1.82, 2.55, t)
        return orbiter(mid, 6.9 + 19 * f, 0.39 - 0.62 * f, 1.11 + 4.6 * f, 43, -0.18 + 0.29 * f)
    if t < 3.88:
        f = u(t, 2.62, 3.88)
        return orbiter(
            A + V(-0.19, 0.09, 0), 5.67 - 1.79 * f, 1.31 - 1.13 * f, 1.16 - f * 1.38, 39, 0.18 - 0.31 * f
        )
    if t < 4.76:
        f = u(t, 3.88, 4.76)
        return orbiter(
            blend(A, B, 0.03 + 0.87 * f),
            5.61 + 3.27 * sin(pi * f),
            -1.23 + 0.55 * f,
            1.47 + 2.25 * sin(f * pi),
            49,
            -0.27 + 0.46 * f,
        )
    if t < 5.53:
        f = u(t, 4.76, 5.53)
        return orbiter(mid, 25.94 - 2 * f, -0.65 + 0.98 * f, 6.81 - 4.13 * f, 44, 0.16 - 0.31 * f)
    if t < 6.74:
        f = u(t, 5.53, 6.74)
        return orbiter(
            B + V(-0.64, 0.08, 0.09),
            6.75 + 0.54 * sin(7 * f),
            -0.71 + 0.78 * f,
            1.13 - 0.91 * f,
            41,
            -0.16 + 0.32 * f,
        )
    return middle(t, A, B)


def stage(t):
    if t >= 36:
        return coda(t)
    tt = 1 + 0.53 * world_time(t)
    g = newscene(tt)
    g.clock = tt
    peaks(g, t)
    A, B = cast(g, t)
    if t < 8.8:
        opening(g, t, A, B)
    if t > 7.57:
        siege(g, t, A, B)
    if t > 14:
        stand(g, t, A, B)
    if t > 19:
        duel(g, t, A, B)
    eye, at, lensmm, bank = lens(t, A, B)
    for k in [
        0.99,
        1.36,
        1.79,
        2.35,
        4.29,
        5.12,
        5.61,
        6.02,
        7.81,
        9.43,
        10.58,
        11.67,
        14.77,
        16.81,
        17.22,
        17.96,
        18.49,
        22.13,
        24.08,
        24.34,
        24.61,
        24.87,
        25.6,
        27.13,
        27.46,
        27.79,
        28.15,
        28.53,
        28.88,
        29.27,
        29.91,
        32.83,
        34.07,
        35.28,
    ]:
        a = t - k
        if 0 <= a < 0.33:
            w = exp(-10 * a)
            at += V(0.018 * sin(98 * a), 0.016 * cos(114 * a), 0) * w * np.linalg.norm(eye - at)
            lensmm -= 2.74 * w
            bank += 0.047 * sin(a * 98) * w
            g.flash += 0.12 * w * w
    pollen(g, tt, at)
    return g, eye, at, lensmm, bank, 1.0, 1.64


def grip(t):
    return blend(red(t) + V(0.94, -0.06, 0.21), W(-9.41, -0.61, -0.11), smooth(10.16, 10.67, t))


def hands(t, p, i, s, d):
    if i:
        if 19 < t < 22.65:
            d = blend(
                d,
                disc(t) + V(0.12, -1.02, 0.31 * s),
                window(t, 19.3, 20.91, 21.97, 22.29) * (0.85 if s == 1 else 0.95),
            )
        if t > 30:
            held = V(-0.3, -0.38, 1.14 * s)                   # out to the side, below the eyes
            joined = V(-0.82, -0.44, 0.46 + 0.42 * s)         # both under the merged sphere
            q = p + blend(held, joined, smooth(31.76, 32.68, t)) - SIDE * 0.3 * smooth(32.36, 32.82, t)
            d = blend(d, q, window(t, 30.08, 30.57, 32.99, 33.51))
    else:
        if s == 1:
            d = blend(d, grip(min(10.16, t)), window(t, 9.39, 9.76, 10.16, 10.49))
        if t > 22.58:
            d = blend(d, hilt(t, s), window(t, 22.6, 23.15, 35.18, 35.61))
    return d


def twin(j, t):
    a = j * 2.4
    f = smooth(7.67 + 0.011 * j, 8.83 + 0.014 * j, t)
    arrive = 9.39 + 0.093 * j
    k = smooth(8.46 + 0.036 * j, arrive, t)
    home = blue(7.69)
    mount = W(13 - 2.22 * (j % 4), 3.2 + (j // 4) * 1.71, 6.3 * sin(a))
    q = blend(home, mount, f) + UP * ((2.7 + 1.4 * cos(a)) * sin(pi * f))
    radius = 1.44 + 1.48 * smooth(9.53, 10.08, t) if j < 2 else 3.74 + j % 4 * 1.52
    if j < 2:
        a = (1.85, -1.3)[j]  # strike from the sides, not between the lens and the target
    dest = red(min(11.37, t)) + V(cos(a) * radius, 0.18 + 0.71 * (j % 5), sin(a) * radius)
    return blend(q, dest, k) + UP * (sin(pi * k) * (2.21 + cos(a)))


HIDE_BLADE = [lambda o, t: False]          # the director clears blades out of a close-up
def bloom(g, t, A):
    if t < 10.67:
        f = smooth(9.39, 9.85, t)
        if f > 0.001:
            blade(g, t, grip(t), Z(1.02 + 2.12 * f) @ Y(0.13), 1.24 * f)
        if t > 10.13:
            for j in range(5):
                ring(
                    g,
                    lake(grip(t)),
                    0.12 + (t - 10.13) * (2.3 + j * 1.7),
                    SAKURA if j % 2 else WHITE,
                    X(1.57),
                )
    if t < 10.41:
        return
    for j in range(32):
        a = t - 10.42 - j * 0.027
        f = window(a, 0, 0.43, 1.01, 1.38)
        if f < 0.003:
            continue
        for s in [-1, 1]:
            o = W(-13.97 + j * 0.96, 0.018, (5.7 + 0.63 * sin(j * 0.35)) * s)
            if HIDE_BLADE[0](o, t):
                continue
            h = (6.81 + 1.06 * sin(j * 0.55)) * f
            R = Y(0.28 * s) @ Z(0.035 * sin(j * 2.3))
            h = h + 0.84 * f                        # bare blades rise straight out of the water, no hilts
            g.geom("katana", o + R @ (UP * h * 0.5), V(0.2, h * 0.5, 0.05), "ff8cc6", 95, R)
            g.spark(o + UP * h, 0.58, SAKURA, 1.54, 1, a)
            ring(g, o, 0.27 + a * 0.52, ROSE, X(1.57))


def siege(g, t, A, B):
    if t > 19.06:
        return
    if t < 13.87:
        for j in range(24):
            birth = 7.68 + 0.011 * j
            death = 11.92 + 0.064 * j
            if birth < t < death + 0.57:
                p = twin(j, min(t, death))
                clone(g, t, p, 0.717 * window(t, birth, birth + 0.27, death - 0.04, death + 0.11), j)
                if t < birth + 0.62:
                    for n in range(7):
                        a = n * 2.4
                        z = t - birth
                        g.spark(
                            twin(j, birth + 0.29) + V(cos(a), sin(a), sin(a + j)) * z * 2.62,
                            0.64 + 0.32 * z,
                            "ebf9ff",
                            0.77 * smooth(0.56, 0.14, z),
                            8,
                        )
                if t >= death:
                    poof(g, p, t - death, 0.93)
        for k in [9.39, 9.483]:
            boom(g, t, red(k) + SIDE * 0.65, k, (CYAN, WHITE), 0.75, 26)
    if 9.35 < t < 12.91:
        bloom(g, t, A)
    if t > 10.53:
        g.eclipse = 0.54 * window(t, 10.53, 11.7, 17.9, 19.06)
    if t < 11.21:
        return
    h = world_time(t)
    # Twenty-four moving targets, each fed by its own ribbon of blade fragments.
    for j in range(24):
        hit = 11.92 + 0.064 * j
        a = j * 2.4
        start = 11.21 + 0.026 * j
        if h < start:
            continue
        origin = W(-13.8 + 1.22 * j, 6 + 0.89 * sin(j), (-1) ** j * 5.67)
        target = twin(j, min(h, hit))
        angle = a + 0.93 * h
        track = blue(min(14.77, h)) + V(2.78 * cos(angle), 2.36 * sin(2.2 * angle), 2.91 * sin(angle))
        for m in range(9):
            delay = m * 0.041
            r = sat((h - start - delay) / (hit - start))
            k = smooth(hit + delay, 14.49 + delay, h)
            q = blend(origin, target, r) + V(0.46 * cos(a), 2.17, 2.51 * sin(a)) * sin(pi * r)
            q = blend(q, track, k) + V(sin(angle), sin(1.73 * angle), cos(angle)) * sin(pi * k) * 3
            q += V(cos(angle + m), 0.42 * sin(angle + m), sin(angle + m)) * (0.19 + k * 0.81)
            q += V(1.46 * cos(angle), 1.04 * sin(2.2 * angle), 1.25 * sin(angle)) * smooth(14.09, 14.76, h)
            q += V(-8, 6 * sin(a), 7 * cos(a)) * smooth(17.96, 19.11, t)
            size = (
                (1 - 0.45 * smooth(12.54, 13.44, h))
                * (1 - 0.28 * smooth(14.14, 14.78, h))
                * smooth(start + delay, start + delay + 0.27, h)
                * smooth(19.05, 18.03, t)
            )
            if size < 0.006:
                continue
            if m % 3 == 0:
                g.geom("petal", q, V(0.076, 0.17, 0.064) * size, SAKURA, 92, Z(angle + m + h) @ Y(m + h))
            for n in range(24):
                phi = n * 2.4 + m * 0.3 + h
                off = V(cos(phi), sin(phi), sin(2.11 * phi)) * (0.12 + 0.027 * n)
                g.spark(
                    q + off,
                    (0.041 + 0.022 * (n % 4)) * size,
                    (SAKURA, ROSE, "fff3fc", "d42875")[n % 4],
                    0.94,
                    7,
                    phi,
                    1.23,
                )
            g.spark(q, 0.21 * size, ROSE, 0.66, 1, h)


def middle(t, A, B):
    if t < 7.94:
        f = u(t, 6.74, 7.94)
        return orbiter(B, 6.22 - 2.57 * f, -1.17 + 0.98 * f, 1.05 - 0.68 * f, 40, 0.19 - 0.25 * f)
    if t < 9.29:
        f = u(t, 7.94, 9.29)
        return orbiter(
            blend(B, W(3, 5, 0.1), 0.22 + 0.73 * f),
            12.67 + 12.41 * f,
            -1.18 + 0.81 * f,
            5.26 + 4.53 * f,
            45,
            -0.22 + 0.39 * f,
        )
    if t < 10.52:
        f = u(t, 9.29, 10.52)
        return orbiter(
            A + V(0.61, -0.66, 0), 6.81 - 0.94 * f, 1.44 - 1.42 * f, 2.03 - 2.32 * f, 43, 0.18 - 0.29 * f
        )
    if t < 11.87:
        f = u(t, 10.52, 11.87)
        return orbiter(
            blend(A, W(0.75, 3.17), 0.22 + 0.68 * f),
            17 + 5 * f,
            1.61 - 1.09 * f,
            2.11 + 8 * f,
            45,
            -0.08 + 0.23 * f,
        )
    if t < 13.07:
        f = u(t, 11.87, 13.07)
        return orbiter(
            blend(A, W(1.21, 3), 0.26 + 0.53 * f) + UP * 1.24,
            14.31 + 4.49 * f,
            -0.45 + 0.93 * f,
            8.93 - 4.51 * f,
            46,
            0.26 - 0.41 * f,
        )
    if t < 14.01:
        f = u(t, 13.07, 14.01)
        return orbiter(
            B + V(-1.19, 0.44, 0), 12 - 4.11 * f, -0.65 + 1.01 * f, 3.91 - 3.24 * f, 43, 0.21 - 0.34 * f
        )
    return frozen_cam(t, A, B)


def sentinel(t):
    q = blue(t) + V(1.03, 1.62, -1.51)
    return blend(q, W(-1.73, 2.78, -0.23), smooth(15.38, 16.57, t)) + UP * 0.14 * sin(9 * t)


holder = None        # set by the director: (rotation, wrists) while the guardian holds something


SHOUT = [lambda t: 0.0]        # how wide the guardian's mouth is open, set by the director


def armoured_slime(g, t, r, rot, f, G, A, power, held):
    """The guardian: a great golden slime in gilded knight's armour, with gel arms and armoured fists."""
    gel, gold, pale, dark, gem = "ffd21a", "c07c06", "ffd85a", "16281c", "04702f"
    shout = SHOUT[0](t)
    g.mood[2] = V(0.0, 1.0, 0.10 + 0.80 * shout, 0.0)
    g.gaze[2] = V(0.0, 0.02, 0.92, 0.0)

    def plate(pos, size, R=I, col=gold, edge=pale):
        r.add(pos, size, col, 97, R, "plate")
        r.add(pos, size, edge, 97, R, "moulding")

    def jewel(pos, w, R=I):
        r.add(pos, (w * 1.45, w * 1.75, w * 0.7), pale, 97, R, "gem")
        r.add((pos[0], pos[1], pos[2] + w * 0.45), (w * 1.15, w * 1.45, w * 0.8), gem, 7, R, "gem")
        g.spark(r.world(V(pos[0], pos[1], pos[2] + w * 1.3)), w * f * G * 1.5, "4dff9a", 0.55)

    # the body is the same living jelly as the two fighters, face and all
    r.joint((0, 0.66, 0), S(1.16, 1.04, 1.06)).add(O, 1.0, gel, 42, m="jelly")
    # waist and a floating tail of gel
    r.add((0, -0.52, -0.02), (0.66, 0.46, 0.58), gel, 44)
    for k, (y, w) in enumerate(((-1.22, 0.42), (-1.66, 0.29), (-2.01, 0.17))):
        r.add((0.05 * sin(5 * t + k), y, -0.06 * k + 0.04 * sin(4 * t + k * 2)), (w, w * 1.2, w), gel, 44, m="drop")
    # breastplate below the chin, a belt and three hanging plates
    plate((0, -0.14, 0.02), (1.12, 0.52, 1.13))
    jewel((0, -0.20, 1.18), 0.16)
    plate((0, -0.66, 0.0), (0.82, 0.22, 0.74), col=dark)
    jewel((0, -0.68, 0.76), 0.09)
    plate((0, -1.00, 0.20), (0.36, 0.46, 0.50), X(-0.16))
    for side in [-1, 1]:
        plate((side * 0.52, -0.96, 0.02), (0.42, 0.50, 0.55), Z(side * 0.36) @ Y(side * 0.95), dark)
    # crowned helm: a brow band that stays above the eyes, cheek guards, a crest and two swept horns
    plate((0, 1.40, 0.02), (1.00, 0.30, 1.00), X(-0.10))
    jewel((0, 1.36, 1.02), 0.11, X(-0.12))
    for side in [-1, 1]:
        plate((side * 0.80, 0.62, 0.18), (0.36, 0.52, 0.50), Z(side * 0.12) @ Y(side * 1.28))
        r.add((side * 0.60, 1.88, -0.12), (0.13, 0.62, 0.16), pale, 97, Z(-side * 0.55) @ X(-0.45), "shard")
        r.add((side * 0.90, 1.62, -0.22), (0.10, 0.45, 0.13), dark, 97, Z(-side * 0.95) @ X(-0.55), "shard")
    r.add((0, 2.02, -0.12), (0.16, 0.66, 0.34), "f16f21", 97, X(-0.42), "shard")
    r.add((0, 1.84, -0.10), (0.21, 0.42, 0.24), pale, 97, X(-0.42), "shard")
    for side in [-1, 1]:
        # two layered shoulder guards with a spike
        plate((side * 1.30, 0.74, 0.02), (0.78, 0.66, 0.80), Z(side * 0.62) @ Y(side * 1.30))
        plate((side * 1.50, 0.34, 0.04), (0.60, 0.46, 0.64), Z(side * 0.30) @ Y(side * 1.30), dark)
        r.add((side * 1.72, 1.34, -0.04), (0.14, 0.60, 0.17), pale, 97, Z(-side * 0.70), "shard")
        jewel((side * 1.36, 0.76, 0.74), 0.11, Y(side * 0.55))
        # back blades, fanned behind the shoulders
        for k in range(5):
            r.add((side * (1.02 + 0.22 * k), 0.50 + 0.25 * k, -0.78), (0.17, 1.02 - 0.05 * k, 0.10),
                  pale if k % 2 else gold, 97, Z(-side * (1.55 - 0.22 * k)), "shard")
        # arms: gel from the shoulder, an armoured forearm and a great fist
        shoulder = r.world((side * 1.26, 0.42, 0.10))
        wrist = r.world((side * 1.42, -0.55, 1.06))
        if held:
            wrist = held[1][side]
        elbow = blend(shoulder, wrist, 0.46) + rot @ V(0.38 * side, -0.80, -0.19) * f
        line(g, shoulder, elbow, 0.31 * f * G, gel, 44, "orb")
        d = wrist - elbow
        length = np.linalg.norm(d)
        n = fit(d)
        g.geom("orb", elbow, V(0.34, 0.34, 0.34) * f * G, gold, 97, n)
        g.geom("log", elbow + d * 0.46, V(0.34 * f * G, length * 0.46, 0.34 * f * G), dark, 97, n)
        for k, (at, w) in enumerate(((0.28, 0.44), (0.56, 0.47))):
            for turn in (0.0, pi):
                q = n @ Y(turn)
                size = V(w * f * G, length * 0.17, w * f * G)
                g.geom("plate", elbow + d * at, size, gold, 97, q)
                g.geom("moulding", elbow + d * at, size, pale, 97, q)
        g.geom("halo", elbow + d * 0.80, 0.46 * f * G, pale, 7, n @ X(pi * 0.5))
        g.geom("orb", wrist + n @ V(0, 0.16, 0) * f * G, V(0.50, 0.52, 0.46) * f * G, gel, 44, n)
        back = n @ X(-pi * 0.5)
        g.geom("plate", wrist + n @ V(0, 0.22, 0) * f * G, V(0.56, 0.54, 0.54) * f * G, gold, 97, back)
        g.geom("moulding", wrist + n @ V(0, 0.22, 0) * f * G, V(0.56, 0.54, 0.54) * f * G, pale, 97, back)
        for m in range(4):
            g.geom("gem", wrist + n @ V((m - 1.5) * 0.21, 0.68, 0.10) * f * G, V(0.11, 0.13, 0.11) * f * G, pale, 97, n)
        g.geom("halo", wrist - n @ V(0, 0.16, 0) * f * G, 0.52 * f * G, GOLD, 7, n @ X(pi * 0.5))


def stand(g, t, A, B):
    if t > 19:
        return
    f = window(t, 14.13, 14.81, 18.50, 18.74)
    c = blue(14.77) + V(0.84, 1.03, -2.45)
    clock_ = window(t, 14.13, 14.81, 18.04, 18.40)
    if f > 0.01:
        f, keep_ = clock_, f
        R = Y(-0.34) @ Z(0.39)
        for rad in [3.69, 3.53, 2.74]:
            ring(g, c, rad * f, GOLD, R)
        for k in range(60):
            m = R @ Z(k * pi / 30)
            line(
                g,
                c + m @ (UP * (2.76 if k % 5 == 0 else 3.26) * f),
                c + m @ (UP * 3.49 * f),
                (0.056 if k % 5 == 0 else 0.019) * f,
                WHITE if k % 5 else GOLD,
                7,
                "log",
            )
        for k in [2.3, -0.68]:
            d = R @ Z(k + 8 * (world_time(t) - 14.77))
            line(g, c, c + d @ (UP * 3 * f), 0.058 * f, WHITE)
        f = keep_
        p = sentinel(t)
        power = 0.0        # no punches from a distance: the arms would stretch into long rods
        rot = Y(-0.54 - 0.62 * smooth(15.41, 16.39, t) + 0.19 * sin(36 * t) * power) @ X(
            0.13 + 0.32 * power
        )
        G = 2.5
        held = holder(t) if holder else None
        if held:
            rot, power = held[0], 0.0
        r = Rig(g, p, rot @ S(f * G))
        armoured_slime(g, t, r, rot, f, G, A, power, held)
        light(g, p, 0.97 * f)
    boom(g, t, c, 17.96, (WHITE, GOLD), 2.4, 103)
    boom(g, t, red(17.96), 17.96, (GOLD, FIRE, WHITE), 2.6, 144)
    if 17.96 < t < 18.6:
        for j in range(4):
            ring(g, red(17.96), (0.078 + t - 17.96) * (8 + j * 3), WHITE, Y(1.31))
    boom(g, t, red(18.49), 18.49, (FIRE, WHITE), 1.6, 89)


def frozen_cam(t, A, B):
    if t < 15.45:
        f = smooth(14.24, 15.39, t)
        return orbiter(
            B + V(0.61 * f, 0.95 * f, -0.42 * f),
            4.47 + 6.3 * f,
            -0.62 + 0.58 * f,
            0.89 - 1.5 * f,
            42,
            0.19 - 0.26 * f,
        )
    if t < 16.48:
        f = u(t, 15.45, 16.48)
        return orbiter(
            blend(sentinel(t), A, 0.36),
            14.87 - 6.02 * f,
            -0.38 + 0.72 * f,
            5.71 - 4.7 * f,
            44,
            -0.24 + 0.36 * f,
        )
    if t < 17.96:
        f = u(t, 16.48, 17.96)
        return orbiter(
            blend(A, sentinel(t), 0.42),
            7.36 - 1.63 * f,
            -0.26 + 0.81 * f,
            1.59 - 2.16 * f,
            46,
            -0.21 + 0.42 * f,
        )
    if t < 19.16:
        f = u(t, 17.96, 19.16)
        return orbiter(
            A + SIDE * (1.53 + 2.41 * sin(f * pi)),
            10.89 - 3.51 * f,
            0.84 - 0.57 * f,
            2.78 - 1.74 * f,
            46,
            0.26 - 0.47 * f,
        )
    return endcam(t, A, B)


STRIKES = (
    24.08,
    24.34,
    24.61,
    24.87,
    25.31,
    25.67,
    26.03,
    26.43,
    27.13,
    27.46,
    27.79,
    28.15,
    28.53,
    28.88,
    29.27,
    34.07,
)


def disc(t):
    if t <= 22.13:
        up = smooth(19.55, 21.09, t)
        throw = smooth(21.68, 22.17, t)
        return blue(t) + V(
            -1.07 + 0.55 * up - 2.76 * throw, 0.26 + 3.08 * up - 3.46 * throw, 0.54 - 0.55 * up
        )
    a = u(t, 22.13, 24.08)
    return blend(disc(22.13), red(t) + V(3.72, 0.11, -0.16), a) + V(0, -2.56, 2.21) * sin(pi * a)


CLONE_OFF = [lambda t, s: V(-0.92, 0.32 + 0.42 * sin(8 * t + s), s * 1.84)]
DISC_SIZE = [lambda t: 1.0]
SPIN = [lambda t: 0.]                   # extra turn of the blade while time is nearly stopped
HIDE_DISC = [lambda t: False]           # keeps its vanes from sweeping across a close-up
def cyclone(g, t, p):
    if not 19.07 < t < 25.37:
        return
    for s in [-1, 1]:
        q = blue(t) + CLONE_OFF[0](t, s)
        clone(g, t, q, 0.81 * window(t, 19.17, 19.59, 20.54, 20.93), s)
        poof(g, q, t - 19.19, 0.86)
        poof(g, q, t - 20.73, 0.88)
        if 19.42 < t < 20.88:
            for k in range(19):
                f = k / 19
                g.spark(
                    blend(q, p, f) + V(0.27 * cos(7 * t + 9 * f), 0.35 * sin(7 * t + 9 * f), 0),
                    0.067,
                    WHITE,
                    1.21,
                    3,
                    7 * t + 9 * f,
                    2,
                )
    f = window(t, 19.19, 21.21, 24.92, 25.31)
    r = (0.87 + 0.61 * smooth(21.47, 22.37, t)) * f * DISC_SIZE[0](t)
    if r < 0.009:
        return
    if HIDE_DISC[0](t):
        light(g, p, 1.19, 0.84)
        return
    a = 11.8 * (t - 24.08) + pi + SPIN[0](t)
    if t > 23.41:
        # Ease into the incoming edge. Each cut meets the root of the next vane.
        a = blend(a, pi + 0.35 - 1.5 * pi * (24.08 - t) / 0.263, smooth(23.41, 24.04, t))

    R = Y(0.36 * sin(4 * t)) @ X(-0.98 + 0.31 * sin(t * 2) + 0.64 * smooth(22.71, 24.07, t))
    R = Y(0.33 * smooth(23.42, 24, t)) @ R
    g.geom("fine", p, r, "038cff", 90, R @ Z(a))
    for j in range(9):
        m = R @ Y(j * 0.69 + a * 0.4) @ X(j * 1.11 + a * 0.53)
        ring(g, p, r * (1.02 + 0.19 * (j % 4)), WHITE if j % 2 else CYAN, m)
        g.spark(p + m @ (SIDE * r * 1.28), r * 0.73, MOON, 1.07, 1, j + t)
    g.spark(p, r * 2.46, CYAN, 0.69)
    for j in range(4):
        hit = STRIKES[j]
        length = (3.7 - 2.04 * smooth(23.41, 23.98, t)) * window(t, 20.02, 21.99, hit, hit + 0.15) * DISC_SIZE[0](t)
        if length <= 0.004:
            continue
        m = R @ Z(a + j * pi * 0.5)
        g.geom("windfin", p, length, "5de3ff", 8, m)
        g.geom("windfin", p + m @ V(0.024, -0.072, 0.082) * length, V(1, 0.86, 0.73) * length, WHITE, 7, m)
        for k in range(27):
            n = m @ Z(0.21 - k * 0.022)
            q = p + n @ V(1.963 - 0.009 * k, 0.14, 0.01) * length
            g.spark(q, length * (0.076 - 0.0021 * k), MOON, 1.32 - 0.044 * k)
    for j in range(103):
        b = j * 2.4 + 9 * t
        q = p + R @ V(cos(b), sin(b), 0.4 * sin(3 * b)) * (1.36 + (j * 0.71 % 1)) * r
        g.spark(q, 0.069, MOON, 0.99, 3, b, 2.7)
    if t > 22.13:
        for j in range(4):
            pts = [
                disc(max(22.13, t - 0.029 * k))
                + V(0, cos(a + 1.57 * j - 0.44 * k), sin(a + 1.57 * j - 0.44 * k)) * 1.17
                for k in range(14)
            ]
            streak(g, t, pts, 0.114 * f, CYAN, WHITE)
        for j in range(8):
            start = 23.46 + j * 0.08
            spray(g, lake(disc(start)), t - start, 1.77, False, False, j, True)
    light(g, p, 1.19, 0.84)


def hilt(t, s):
    a = sum(pulse(t, k, 0.146) for j, k in enumerate(STRIKES) if (-1) ** j == s)
    d = V(0.33 + 0.43 * a, -0.18 + 0.26 * cos(t * 6) * s, 0.76 * s * (1 - 0.76 * a))
    guard = window(t, 22.25, 22.45, 23.65, 23.9)                # both swords drawn, one on each side
    d = blend(d, V(0.45 if s > 0 else 1.1, -0.12, 1.3 * s), guard)
    d = blend(d, V(-0.79, -0.56, s * 0.69), window(t, 29.41, 30.07, 33.25, 33.82))
    d = blend(d, V(0.79, 0.05, 0.19 * s), smooth(33.66, 34.05, t))
    return red(t) + d


def cutpoint(j, t):
    if j < 4:
        return disc(t) - SIDE * 1.28 + UP * 0.18 * (-1) ** j
    if j < 8:
        return red(STRIKES[j]) + V(2.35, 0.29 * (-1) ** j, 0.22)
    if j < 15:
        return blue(t) - SIDE * 0.67 + UP * 0.19 * (-1) ** j
    return red(t) + V(3.45, 0.1, 0)


def blade_pose(t, s):
    o = hilt(t, s)
    j = min((j for j in range(16) if (-1) ** j == s), key=lambda j: abs(t - STRIKES[j]))
    delta = t - STRIKES[j]
    direction = unit(cutpoint(j, t) - o)
    rate = 0.158 if j < 4 else 0.215
    angle = 1.49 * s * (1 - 2 * smooth(-rate, rate, delta))
    m = X(0.44 * sin(j * 2.4)) @ Z(angle) @ X(-0.44 * sin(j * 2.4)) @ fit(direction)
    rest = unit(V(-0.82, 0.52, 0.33 * s))
    rest = unit(blend(rest, unit(V(-0.2, 0.78, 0.62 * s)), window(t, 22.25, 22.45, 23.65, 23.9)))
    if 29.49 < t < 33.81:
        rest = unit(V(-1, -0.24, 0.18 * s))
    d = unit(blend(rest, m @ UP, smooth(0.42, 0.18, abs(delta))))
    if t > 33.36:
        k = smooth(33.52, 34.07, t)
        d = unit(blend(unit(V(-0.32, s * 0.95, 0.08 * s)), unit(cutpoint(15, t) - o), k))
    return o, fit(d)


def blades(g, t):
    f = window(t, 22.35, 22.72, 35.46, 35.86)
    if f < 0.002 or 33.12 <= t < 33.66:          # nothing in front of her eyes in the close-up
        return
    for s in (-1, 1):
        o, R = blade_pose(t, s)
        reach = 1 - 0.51 * window(t, 26.74, 27.08, 29.31, 29.66) * max(
            pulse(t, k, 0.125) for k in STRIKES[8:15]
        )
        h = Rig(g, o, R @ S(f, f * reach, f))
        col = "191238" if s < 0 else "d7feff"
        edge = "a763ff" if s < 0 else "46eeff"
        h.add((0, 0, 0), (0.078, 0.41, 0.078), col, 3, m="log")
        h.add((0, 0.31, 0), (0.47, 0.086, 0.107), GOLD, 3, m="gem")
        h.add((0, 0.38, 0.091), (0.112, 0.216, 0.063), edge, 8, m="shard")
        h.add((0, 1.44, 0), (0.114, 1.09, 0.045), col, 3, m="log")
        h.add((0, 2.51, 0), (0.126, 0.28, 0.047), col, 3, m="shard")
        for i in [-1, 1]:
            h.add((0.106 * i, 1.43, 0), (0.019, 1.1, 0.038), edge, 7, m="log")
            h.add((0.29 * i, 0.48, 0), (0.081, 0.36, 0.096), col, 3, Z(-i * 0.83), "shard")
        tip = h.world((0, 2.71, 0))
        g.spark(tip, 0.37 * f, edge, 1.73, 1, t)
        strength = max(
            [pulse(t, k + 0.063, 0.144) for j, k in enumerate(STRIKES) if (-1) ** j == s]
            + [window(t, 33.61, 33.99, 34.16, 34.52)]
        )
        if strength > 0.01:
            history = [blade_pose(t - k * 0.008, s) for k in range(23, -1, -1)]      # oldest first
            tips = np.array([w + n @ (UP * (2.95 * f * reach)) for w, n in history])
            roots = np.array([w + n @ (UP * (0.75 * f * reach)) for w, n in history])
            across = tips - roots
            half = np.linalg.norm(across, axis=1) * 0.5
            across = across / np.maximum(np.linalg.norm(across, axis=1)[:, None], 1e-6)
            age = np.linspace(0, 1, len(history))
            wide = half * age ** 0.9
            g.ribbon(tips - across * wide[:, None], across, wide, edge, min(strength, 1.0) * 0.95, 3.7 * s)
    for j, k in enumerate(STRIKES):
        p = cutpoint(j, k)
        if False:
            g.geom("stone", p, V(0.47, 0.59, 0.42), ROCK[j % 5], 6, Z(t * 6))
        if k <= t < k + 0.42:
            boom(g, t, p, k, (WHITE, CYAN if j % 2 else INDIGO, GOLD), 1.15 if j < 4 else 0.76, 47)
            if 4 <= j < 8:
                pass
            for n in range(14):
                a = n * 2.4
                g.spark(p + V(cos(a), sin(a), cos(3 * a)) * (t - k) * 8, 0.067, GOLD, 1.31, 3, a, 8)
    if t < 26:
        boom(g, t, disc(24.94), 24.94, (WHITE, CYAN), 2.2, 129)
    for k in [30.85, 32.45]:
        if 0 < t - k < 1.37:
            for s in [-1, 1]:
                q = lake(red(t)) + V(-1.43, 0, 0.62 * s)
                spray(g, q, t - k, 1.03, True, False, s, True)


def duel(g, t, A, B):
    g.eclipse = max(
        g.eclipse,
        0.61 * window(t, 19.09, 20.97, 24.71, 25.48),
        0.39 * window(t, 26.67, 27.13, 29.12, 29.45),
    )
    cyclone(g, t, disc(t))
    blades(g, t)
    for k in [19.38, 21.97, 23.56, 26.18, 26.62, 30.85, 32.45]:
        spray(g, lake(red(k) if k != 26.62 else blue(k)), t - k, 1.16)
    if t >= 30:
        purple(g, t, A, B)


def endcam(t, A, B):
    p = disc(t)
    if t < 20.78:
        f = u(t, 19.16, 20.78)
        return orbiter(
            blend(B, p, 0.45), 7.56 + 1.1 * f, -1.33 + 1.5 * f, 3.24 - 2.71 * f, 42, 0.21 - 0.34 * f
        )
    if t < 22.13:
        f = u(t, 20.78, 22.13)
        return orbiter(
            blend(p, B, 0.37), 13.11 + 3.74 * f, -0.78 + 0.81 * f, 1.81 - 4.21 * f, 48, -0.25 + 0.34 * f
        )
    if t < 23.41:
        f = u(t, 22.13, 23.41)
        return orbiter(
            blend(p, A, 0.23), 17.5 - 2.41 * f, 0.88 - 0.56 * f, 9.68 - 5.81 * f, 49, -0.21 + 0.42 * f
        )
    if t < 24.69:
        f = u(t, 23.41, 24.69)
        return orbiter(
            A + V(1.67, 0.38, 0), 11.92 - 2.37 * f, 0.09 - 0.38 * f, 3.72 - 2.79 * f, 43, 0.21 - 0.39 * f
        )
    if t < 25.86:
        f = u(t, 24.69, 25.86)
        return orbiter(
            blend(A, p, 0.48), 12.1 - 4.73 * f, -0.68 + 1.43 * f, 4.61 - 3.75 * f, 45, -0.24 + 0.33 * f
        )
    if t < 26.97:
        f = u(t, 25.86, 26.97)
        return orbiter(A + SIDE * 1.23, 7.26, -1.24 + 1.21 * f, 0.77 + 2.62 * f, 43, 0.26 - 0.44 * f)
    if t < 28.35:
        f = u(t, 26.97, 28.35)
        return orbiter(
            blend(A, B, 0.46),
            6.88 - 0.94 * sin(f * pi),
            -0.79 + 1.53 * f,
            1.62 - 0.83 * f,
            44,
            0.18 * cos(6 * f),
        )
    if t < 29.57:
        f = u(t, 28.35, 29.57)
        return orbiter(
            blend(A, B, 0.51), 7.1 + 1.21 * f, 0.84 - 1.37 * f, 4.5 - 6.1 * f, 45, -0.28 + 0.41 * f
        )
    return lastcam(t, A, B)


VIOLET = "a23bfc"


def void_center(t):
    if t < 32.82:
        return blue(t) + V(-1.14, 0.14, 0.48)
    f = smooth(32.82, 34.07, t)
    return blend(blue(32.82) + V(-1.14, 0.14, 0.48), W(3.63, 3.65), f) + V(0, 0.52, 1.67) * sin(pi * f)


def orb_offset(t, s):
    """Blue orb (s=-1) and red orb (s=+1), held apart and then pressed together."""
    merge = smooth(31.67, 32.44, t)
    a = 1.81 * merge + 0.24 * sin(6 * t)
    return V(0.25 * sin(a), 0.35 + 0.35 * s * sin(a), 2.45 * s * cos(a)) * (1 - merge)


def void_swell(t):
    return 1 + 0.6 * window(t, 32.82, 33.15, 33.6, 34.02)


def purple(g, t, A, B):
    g.eclipse = max(g.eclipse, 0.84 * window(t, 30.04, 32.31, 35.27, 36.03) * (1 - 0.55 * window(t, 33.3, 33.42, 33.62, 33.72)))
    p = void_center(t)
    merge = smooth(31.67, 32.44, t)
    if t < 32.61:
        for s, col, birth in [(-1, "1075ff", 30.11), (1, "fe1433", 30.94)]:
            r = window(t, birth, birth + 0.54, 32.23, 32.54)
            if r < 0.003:
                continue
            q = p + orb_offset(t, s)
            g.geom("fine", q, 0.81 * r, col, 90, Y(6 * t * s))
            g.spark(q, r * 1.86, col, 1.04)
            for j in range(4):
                ring(
                    g, q, (1 + 0.17 * j) * r, col if j != 2 else WHITE, Y(j * 0.72 + t * s * 4) @ Z(t * 4)
                )
            for j in range(82):
                a = 2.4 * j + 4 * t
                u0 = (1.73 * t + j * 0.618) % 1
                x = u0 if s > 0 else 1 - u0
                w = V(cos(a), sin(a), 0.65 * cos(a * 2.7 + j))
                pos = q + w * r * (0.69 + 2.31 * x)
                g.spark(pos, (0.11 if not j % 5 else 0.067) * r, col, 1.62, 3, a, 4.13)   # glowing motes only: no solid chunks across its face
            if s > 0 and t < 31.74:
                ring(g, q, 2.92 * window(t, 30.98, 31.48, 31.52, 31.74), col, X(0.81))
        if merge > 0.03:
            for j in range(4):
                bolt(
                    g,
                    t,
                    p + V(cos(j * 1.57 + t * 6), sin(j * 1.57 + t * 6), 0) * 1.35,
                    p + V(cos(j * 1.57 + t * 6), sin(j * 1.57 + t * 6), 0) * 2.9,
                    VIOLET,
                    0.018,
                    0.19,
                    j,
                )
    f = window(t, 32.21, 32.69, 35.91, 36.22)
    if f < 0.004:
        return
    r = (0.96 + 2.03 * smooth(32.62, 33.45, t) + 0.38 * smooth(34.21, 35.11, t)) * f * void_swell(t)
    # Two incisions growing from the sword impact along the curved front.
    g.geom("fine", p, r, VIOLET, 93, Y(t * 2) @ Z(2.33 * t))
    if 34.07 < t < 35.51:
        for sign in [-1, 1]:
            last = p - SIDE * r
            for k in range(1, 49):
                angle = pi * k / 48 * smooth(34.07, 35.16, t)
                q = p + r * 1.009 * V(-cos(angle), sign * 0.58 * sin(angle), 0.815 * sin(angle))
                line(g, last, q, 0.051 + 0.024 * sin(17 * t), WHITE, 7, "log")
                g.spark(q, 0.33, MOON if sign > 0 else PINK, 1.02)
                if k % 5 == 0:
                    tip = q + V(0.25 * sin(k), sign * 0.39, 0.42 * cos(k))
                    bolt(g, t, q, tip, WHITE, 0.013, 0.055, k)
                last = q
    g.spark(p, r * 2.23, "ba19ff", 0.81)
    for j in range(6):
        m = Y(0.46 * j + t * 2.91) @ X(j + 2.71 * t)
        ring(g, p, r * (1.01 + 0.049 * j), VIOLET if j % 2 else "ff87fa", m)
        q = p + m @ (SIDE * r * 1.07)
        bolt(g, t, q, q + m @ (SIDE * r * (0.61 + 0.39 * sin(j + t * 7))), PINK, 0.028, 0.28, j)
    for j in range(159):
        a = j * 2.4 + 2 * t
        q = p + V(cos(a), sin(a), 0.77 * sin(1.63 * a + j)) * r * (1.04 + 0.69 * (j * 0.61 % 1))
        g.spark(q, 0.081, "efb1ff" if j % 3 else VIOLET, 1.33, 3, a, 3.7)
    light(g, p, 1.68, 1)
    if t >= 32.91:
        for j in range(16):
            a = 32.97 + 0.071 * j
            if t < a:
                continue
            q = lake(void_center(a))
            for s in [-1, 1]:
                k = t - a
                bank = q + V(0, 0.14, s * (1.51 + 3.47 * k))
                if k < 1.41:
                    h = sin(pi * k / 1.41) * (1.24 + 1.01 * sin(j * 0.87) ** 2)
                    g.geom("drop", bank, V(0.84, h + 0.11, 0.51), "94edff", 44, X(0.52 * s))
                    for n in range(7):
                        g.launch(
                            q + FRONT * s * 1.51,
                            V(0.68 * sin(n * 2), 3.82 + 0.61 * n, s * (2 + n * 0.36)),
                            k,
                            0.118,
                            MOON,
                            0.93,
                            5,
                        )
        for j in range(6):
            a = 33.05 + j * 0.24
            if a < t < a + 0.49:
                ring(g, void_center(a), 1.28 + (t - a) * 9.6, VIOLET, Y(1.4))
    if t >= 34.07:
        touch = cutpoint(15, t)
        boom(g, t, cutpoint(15, 34.07), 34.07, (WHITE, CYAN, ROSE), 2.18, 122)
        for j in range(9):
            a = j * 2.4 + t * 1.72
            tangent = V(0, cos(a), sin(a))
            last = touch
            for k in range(1, 10):
                b = k * 0.237 * smooth(34.01, 34.74, t)
                q = (
                    p
                    + r * 1.016 * (-SIDE * cos(b) + tangent * sin(b))
                    + V(0.092 * sin(k * j), 0.122 * sin(k * 13), 0.109 * cos(k * 7))
                )
                line(g, last, q, 0.043 if j % 2 else 0.022, WHITE if j % 2 else CYAN, 7, "log")
                last = q
        for j in range(3):
            ring(g, touch, (t - 34.07) * (0.92 + 2.36 * j), WHITE if j == 1 else VIOLET, Y(1.44))
    if t >= 35.21:
        boom(g, t, p, 35.21, (PINK, VIOLET, WHITE), 6.31, 256)
        shock = smooth(35.21, 35.92, t)
        for j in range(6):
            ring(g, p, (22 + j * 3) * shock, WHITE if j % 2 else PINK, X(1.21 + 0.11 * j))
        if shock > 0.001:
            g.geom("fine", p, V(19, 14, 17) * shock, "f7c9ff", 8)
            g.spark(p, 26 * shock, "eacbff", 2.12)
        g.flash = 0.855 * smooth(35.31, 35.94, t)


def lastcam(t, A, B):
    p = void_center(t)
    if t < 30.92:
        f = u(t, 29.57, 30.92)
        return orbiter(
            B + V(-0.72, 0.48, 0), 12.36 - 3.58 * f, -0.76 + 0.27 * f, 2.39 - 2 * f, 43, 0.21 - 0.29 * f
        )
    if t < 32.51:
        f = u(t, 30.92, 32.51)
        return orbiter(
            blend(B, p, 0.62), 10.13 - 3.53 * f, -0.54 + 0.67 * f, 1.74 - 2.5 * f, 42, -0.17 + 0.33 * f
        )
    if t < 33.42:
        f = u(t, 32.51, 33.42)
        return orbiter(
            blend(A, p, 0.52), 23.81 - 3.73 * f, -0.31 + 0.68 * f, 7.24 - 5.74 * f, 43, 0.18 - 0.33 * f
        )
    if t < 34.01:
        f = u(t, 33.42, 34.01)
        return orbiter(
            blend(A, p, 0.39), 10.27 - 1.57 * f, -1.27 + 0.86 * f, 1.35 + 0.86 * f, 47, -0.23 + 0.37 * f
        )
    if t < 34.48:
        f = u(t, 34.01, 34.48)
        return orbiter(
            cutpoint(15, t) - SIDE * 0.74,
            7.72 + 1.91 * f,
            -0.16 + 0.52 * f,
            1.34 - 0.61 * f,
            41,
            -0.18 + 0.18 * f,
        )
    if t < 35.22:
        f = u(t, 34.48, 35.22)
        return orbiter(
            blend(A, p, 0.56), 11.62 + 4.68 * f, 0.64 - 1.26 * f, 5.13 - 3.73 * f, 42, 0.18 - 0.29 * f
        )
    f = smooth(35.22, 35.93, t)
    return orbiter(p, 18 + 18 * f, -0.52 + 0.21 * f, 2 + 13 * f, 48, 0.06 - 0.13 * f)
