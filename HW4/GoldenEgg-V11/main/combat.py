from kit import *
import slime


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
BROKEN = ["4a2f38", "5e3b40", "704a42", "38232f", "55363c"]   # fresh breaks in the warm sandstone of the pillars


def rubble(g, p, t, k, scale=1):
    a = t - k
    if not 0 < a < 1.53:
        return
    for j in range(56):
        b = 2.4 * j
        q = p + scale * (V(cos(b), sin(b) + 0.26, sin(4 * b)) * a * (2 + j % 8) - UP * 6.3 * a * a)
        if q[1] < 0:
            continue
        r = (0.064 + 0.071 * (j % 5)) * (2.4 if j % 11 == 0 else 1.) * scale * smooth(1.53, 0.59, a)
        g.geom("stone", q, V(r, r * 0.71, r * 0.88), BROKEN[j % 5], 6, Z(b + 6 * a) @ Y(b - a * 5))
        if j % 3 == 0:
            g.spark(q, 0.6 * scale, "b8968c", 0.85 * smooth(1.13, 0.06, a), 9, j * 1.3)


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
            g.geom("crag", q, V(2.89, 9 + 6 * sin(j * 4), 3.21), ROCK[j % 5], 6, Z(0.18 * cos(j)) @ Y(j))
        for j in range(8):
            q = base + V(-1.1 + 0.21 * j, 0, 3.43)
            line(g, q, q + UP * (h - 1.48), 0.14, "83e8ff" if j % 3 else "d9ffff", 63, "log")
            a = (t * 1.39 + j * 0.61) % 1
            g.spark(q + UP * (h - 1.56) * a, 0.061, CYAN, 0.81, 3, 1.57, 5.6)
        for j in range(9):
            q = W(s * (4 + j * 1.42), 0, -12.4 - 1.48 * cos(j))
            g.geom("crag", q, V(1.72, 3.24 + 2.25 * cos(j * 2.2), 1.73), ROCK[j % 5], 6, Y(j))
    rubble(g, blue(29.91), t, 29.91, 1.14)


def speed(g, t, path, p, v, i):
    amp = smooth(3.4, 11, np.linalg.norm(v))
    if amp > 0.02:
        # seen from far off, several wavering flames plait themselves into something like a chain: there
        # they merge into one broad straight flame
        far = smooth(22, 45, np.linalg.norm(slime.VIEW[0] - p))
        for j in range(5):                  # flames of aura streaming off: each bends its own way, none runs straight
            keep = 1.0 + 0.7 * far if j == 0 else 1.0 - far
            if keep < 0.25:
                continue
            a = (0.3, 2.5, 4.4, 1.4, 5.5)[j] + 2.3 * i
            n = (22, 17, 19, 11, 9)[j]
            # flung almost straight up or down, long parallel flames pile into one pillar of light: keep them short and fanned
            plumb = smooth(0.75, 0.95, abs(v[1]) / max(np.linalg.norm(v), 1e-6))
            n = max(6, int(n * (1 - 0.55 * plumb)))
            wave, rate, reach = (0.33, 0.21, 0.27, 0.52, 0.61)[j], (13, 17, 11, 23, 29)[j], (0.035, 0.050, 0.020, 0.075, 0.062)[j]
            pts = [
                path(t - k * 0.016)
                + (0.16 + reach * k * (1 + 1.6 * plumb)) * V(plumb * sin(a * 1.7), cos(a + 0.05 * k) * (1 - plumb), 1.2 * sin(a + 0.05 * k))
                + 0.022 * k * (1.0 - 0.9 * far) * V(0.4 * sin(k * wave * 2 - t * rate), sin(k * wave - t * rate + a), cos(k * wave * 1.3 - t * rate * 0.8 + a))
                for k in range(n)
            ]
            streak(g, t, pts, (0.085, 0.055, 0.042, 0.030, 0.024)[j] * amp * keep, (CYAN if i else FIRE), WHITE if i else GOLD)
        close = 1.0 - smooth(14, 30, np.linalg.norm(slime.VIEW[0] - p))     # far off they only read as a dotted line
        for j in range(26 if close > 0.02 else 0):  # embers shed along the way: uneven in time, size and spread
            age = (j + 0.9 * ((j * 0.618034) % 1.0) - 0.45) / 26
            age = min(max(age, 0.0), 1.0)
            spread = (0.12 + 0.75 * age) * (0.35 + 1.3 * ((j * 0.754878) % 1.0))
            q = path(t - 0.36 * age) + V(0.6 * sin(j * 7.3), sin(j * 2.4), cos(j * 2.4)) * spread
            size = 0.052 * (1.0 - 0.65 * age) * (0.45 + 1.1 * ((j * 0.569840) % 1.0))
            g.spark(q, size, CYAN if i else GOLD, amp * close * (1.0 - 0.5 * age), 3, 0.11 * sin(j), 6)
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


def shoulder(g, A, offset):
    """The point on the red slime's skin in the direction of offset from its middle, and the normal there."""
    frame = getattr(g, "frames", {}).get(0)
    turn, centre = (frame.r, frame.p) if frame else (np.eye(3), A)
    radii = V(0.912, 0.792, 0.869)                       # the body mesh: a unit shell, wider low down, then scaled
    ray = unit((turn.T @ offset) / radii)
    lo, hi = 0.3, 1.7
    for _ in range(24):
        mid = (lo + hi) * 0.5
        x, y, z = ray * mid
        lo, hi = (mid, hi) if (x * x + z * z) / (1 - 0.208 * y) ** 2 + y * y < 1 else (lo, mid)
    x, y, z = ray * lo
    a = 1 - 0.208 * y
    slope = V(2 * x / a ** 2, 2 * y + 0.416 * (x * x + z * z) / a ** 3, 2 * z / a ** 2)
    return centre + turn @ (ray * lo * radii), unit(turn @ (slope / radii))


def knuckles(aim, lead):
    """Which way a rubber fist faces. It sits on the end of its arm, so the knuckles lead away from the wrist:
    drawn back it faces backwards, and it turns over towards the target as it is thrown."""
    n = float(np.linalg.norm(lead))
    if n < 0.15:
        return aim
    u = lead / n
    end = blend(u, aim, smooth(-0.3, 0.6, float(np.dot(u, aim))))
    w = smooth(0.15, 0.7, n)                             # still tucked in: the hand has not turned yet
    return unit(blend(aim, unit(end), w) + UP * 0.6 * sin(w * pi) * (1 - max(0.0, float(np.dot(u, aim)))))


def gatling(g, t, A, B):
    if not 2.66 < t < 7.12:
        return
    for j in range(64):                                  # steam boiling off her skin: it curls and breaks up as it climbs
        a = (t + j * 0.0172) % 1
        h = (j * 0.618) % 1
        curl = V(0.34 * sin(a * 9 + j * 2.1), 0.14 * sin(a * 13 + j), 0.42 * sin(a * 11 + j * 1.3)) * (0.3 + a)
        q = red(t - a * 0.49) + V(-1.5 * a * (0.25 + h) + 0.5 * cos(j * 2.4), 0.42 + (0.9 + 0.9 * h) * a, 0.62 * sin(j * 2.4)) + curl
        g.spark(q, 0.1 + 0.3 * a * (0.6 + h), "ffdfcf", 0.34 * (1 - a) * smooth(0.0, 0.14, a), 6, j * 1.7)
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
        r0 = 0.2 if opening_shot else 0.29               # slimmer in the close-up so the arms never bury the fists
        skin, normal = shoulder(g, A, root - A)
        root = skin - normal * 0.24                      # starts under the skin; the arm flares where it breaks through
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
            # a fist skims past the lens at a distance where its fingers still read; nearer, it is one red blur
            off = p - slime.VIEW[0]
            far = max(float(np.linalg.norm(off)), 1e-4)
            p = slime.VIEW[0] + off * (0.5 * (far + 1.9 + float(np.hypot(far - 1.9, 0.3))) / far)
        if size > 0.01:
            bend = root + (p - root) * 0.24 + out * 0.7 * q - UP * 0.2 * q      # out to the side first, then at him
            if opening_shot:
                # It leaves through her flank, on the outline as the lens sees her and a little to the far side:
                # coming out of the face turned to us, its near end showed as a round stump against her.
                view = A - slime.VIEW[0]
                view = unit(V(view[0], 0, view[2]))
                across = unit(np.cross(view, UP))
                lean = float(np.clip(np.dot(p - A, across) / 0.8, -1.0, 1.0))
                skin, normal = shoulder(g, A, across * lean * 0.9 - UP * 0.36 + view * (0.2 + 0.5 * (1 - abs(lean))))
                leave = unit(normal * 0.75 + unit(p - skin))
                lift = float(np.dot(leave, normal))
                if lift < 0.45:                                   # never so flat that it slides along inside the body
                    leave = unit(leave + normal * (0.45 - lift) * 1.6)
                root = skin - leave * 0.24
                bend = root + leave * 0.95
            else:
                bend = bend + normal * 0.4 * (1 - q)
            # one piece of rubber pulled out of the body: it flares where it leaves the skin, then runs to the fist
            thin = 0.7 if opening_shot else 1.0
            r1, waist = (0.31, 0.03) if opening_shot else (0.235, 0.045)     # as thick as the wrist it runs into
            if opening_shot:
                # The rubber has to run into the wrist from behind, along the line of the fist. Where its own
                # last turn is too short to do that, or would come in from the side, the bend is moved back.
                face = knuckles(d, p - root)
                back = p - face * min(0.75, 0.55 * float(np.linalg.norm(p - root)))
                bend = blend(bend, back, 1 - smooth(0.3, 0.8, float(np.dot(p - bend, face))))
            shape = np.column_stack([bend - root, p - root, V(r0 * min(1.0, size + 0.2), r1 * size, waist * size) * thin])
            g.geom("hose", root, 1.0, "ff3d3e", 99, shape)
            # In the close-up the arm ends in a very short turn, too short to say which way it was pulled,
            # so the whole reach from the body decides: drawn back behind her, the knuckles face back with it.
            face = knuckles(d, p - (root if opening_shot else bend))
            if opening_shot:                              # thrown at the lens, the hand keeps showing its knuckles to us
                close = 1 - smooth(2.6, 3.8, float(np.linalg.norm(p - slime.VIEW[0])))
                face = unit(blend(face, d, close * smooth(0.0, 0.6, float(np.dot(unit(p - root), d)))))
            fist(g, t, p, face, size, side * 2.04 + f * 2.25)
            if not opening_shot and q > 0.25:
                # the eye cannot keep up: each punch leaves fists hanging round it, and air torn off its knuckles
                u = unit(np.cross(d, UP)); w = np.cross(u, d)
                for e in range(2):
                    h1, h2, h3 = ((j * 7 + e) * 0.618) % 1, ((j * 5 + e) * 0.414) % 1, ((j * 3 + e) * 0.732) % 1
                    flick = (t * 17 + h1 * 9) % 1                                  # they blink from place to place
                    echo = p - d * (0.2 + 0.7 * flick) + (u * (h2 - 0.5) * 2.1 + w * (h3 - 0.5) * 1.7)
                    small = size * (0.68 - 0.22 * flick)
                    if small > 0.12 and np.linalg.norm(slime.VIEW[0] - echo) > 4.0:
                        # each on an arm of its own, never a loose lump in the air
                        elbow = root + (echo - root) * 0.28 + out * 0.6 * q - UP * 0.2 * q
                        thread = np.column_stack([elbow - root, echo - root, V(r0 * 0.7, 0.13 * small, 0.03 * small)])
                        g.geom("hose", root, 1.0, "e0303a", 99, thread)
                        g.geom("fist", echo, small, "b8142a", 91, fit(unit(echo - elbow)) @ Y(h1 * 0.9 - 0.45))
                for e in range(4):
                    o = u * (0.42 * cos(e * pi / 2 + j)) * size + w * (0.42 * sin(e * pi / 2 + j)) * size
                    g.launch(p + o - d * (0.9 + 0.3 * e) * size, d * ((11 + 3 * e) * size), 0.05, 0.028 * size, "ffd9cc", 0.9, 5)
            if -0.31 < f < 0.18:
                ring(g, p - d * 0.64, (1.15 + 1.92 * f) * size, WHITE, fit(d) @ X(1.57))
            if 0.0 <= f < 0.11 and clear > 0.5:             # knuckles meet: a star of light and the air thrown off the blow
                pop = (1 - f / 0.11) ** 1.5
                big = (1.0 + 0.4 * (j % 4 == 0)) * (0.75 + 4.0 * f)
                touch = aim + d * 0.55 * size                   # the face of the knuckles, where they sink into him
                hit = touch + unit(slime.VIEW[0] - touch) * 0.75   # drawn on the near side, so neither body hides it
                g.spark(hit, 0.9 * big, "fff6dc", 1.25 * pop, 1, j * 0.9)
                g.spark(hit, 0.54 * big, "ffd58a", 1.1 * pop, 1, j * 0.9 + pi / 4)
                g.spark(hit, 0.26 + 1.5 * f, "ffb050", 0.55 * pop)
                u = unit(np.cross(d, UP)); w = np.cross(u, d)
                for e in range(13):
                    h = ((j * 7 + e * 3) * 0.618) % 1
                    turn = e * 2 * pi / 13 + j * 1.7
                    v = (u * cos(turn) + w * sin(turn) - d * 0.15) * (9 + 11 * h)
                    g.launch(hit, v, f + 0.03, 0.04 + 0.035 * h, "fff0cc" if e % 2 else "ffa648", 2.3 * pop, 5)
        if j % 3 == 0:
            boom(g, t, aim, k, (GOLD, FIRE), 0.63, 26, flame=False)


def opening(g, t, A, B):
    for k in [1.05, 1.85]:
        p = (red(k) + blue(k)) * 0.5
        boom(g, t, p, k, (FIRE, CYAN, WHITE), 1.6 if k == 1.85 else 0.5, 87, flame=False)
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
            w = window(t, 22.6, 23.15, 35.18, 35.61)
            d = blend(d, hilt(t, s), w) - UP * .5 * sin(pi * w)      # swung low to the hilt, under the face, not across it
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
            R = Y(0.28 * s + 0.38 * sin(j * 1.9 + s)) @ Z(0.035 * sin(j * 2.3)) @ X(0.05 * sin(j * 3.7))
            h = h + 0.84 * f                        # bare blades rise straight out of the water, no hilts
            g.geom("katana", o + R @ (UP * h * 0.5), V(0.24, h * 0.5, 0.055), "ff8cc6", 95, R)
            glint = window(a, 0.30 + 0.011 * (j % 7), 0.38 + 0.011 * (j % 7), 0.42 + 0.011 * (j % 7), 0.56 + 0.011 * (j % 7))
            if glint > 0.01:                        # one flash as each point clears the water, not a lamp on every tip
                g.spark(o + R @ (UP * h), 0.34 * glint, "ffe6f2", 1.3 * glint, 1, a)
            ring(g, o, 0.27 + a * 0.52, ROSE, X(1.57))
            # the blade comes apart into petals from the point downward, and the wind takes them
            for n in range(14):
                born = 0.34 + 0.055 * n + 0.013 * ((j * 7 + n) % 9)
                z = a - born
                if not 0.0 < z < 0.85:
                    continue
                k = j * 2.39996 + n * 1.7 + s
                start = o + R @ (UP * h * (1.0 - 0.055 * n))
                drift = V(0.9 * z + 0.45 * sin(k + 5.0 * z) * z, 0.55 * z + 0.30 * sin(k * 1.3 + 6.0 * z) * z,
                          -s * 0.8 * z * z + 0.45 * cos(k + 4.0 * z) * z)
                size = (0.055 + 0.03 * (n % 3)) * smooth(0.0, 0.08, z) * (1.0 - smooth(0.55, 0.85, z))
                g.geom("petal", start + drift, V(size, size * 1.35, size), ("ff9cc8", "ffc8e0", "ff6fae")[n % 3], 8,
                       Z(k + 7.0 * z) @ X(k * 0.6 + 5.0 * z) @ Y(3.0 * z))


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


fist_roll = None     # set by the director: how a fist is turned about its own forearm, when that matters
holder = None        # set by the director: (rotation, wrists) while the guardian holds something


SHOUT = [lambda t: 0.0]        # how wide the guardian's mouth is open, set by the director


throw = None        # the director's hook for the arm that throws the finishing punch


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
        d = wrist - elbow
        along = (fist_roll and fist_roll(t, d)) if held else None
        if along is None:
            along = fit(d)
        hand = along
        shot = throw(t, elbow, wrist, along) if throw and side == 1 else None
        if shot:                                    # the same arm, drawn back and thrown as the finishing punch
            elbow, wrist, along, hand = shot
        stand_arm(g, shoulder, elbow, wrist, along, hand, f, G)


def stand_arm(g, shoulder, elbow, wrist, along, hand, f, G):
    """One of the guardian's arms: along turns the forearm, hand turns the fist."""
    gel, gold, pale, dark = "ffd21a", "c07c06", "ffd85a", "16281c"
    line(g, shoulder, elbow, 0.31 * f * G, gel, 44, "orb")
    d = wrist - elbow
    length = np.linalg.norm(d)
    g.geom("orb", elbow, V(0.34, 0.34, 0.34) * f * G, gold, 97, along)
    g.geom("log", elbow + d * 0.46, V(0.34 * f * G, length * 0.46, 0.34 * f * G), dark, 97, along)
    for at, w in ((0.28, 0.44), (0.56, 0.47)):
        for turn in (0.0, pi):
            q = along @ Y(turn)
            size = V(w * f * G, length * 0.17, w * f * G)
            g.geom("plate", elbow + d * at, size, gold, 97, q)
            g.geom("moulding", elbow + d * at, size, pale, 97, q)
    g.geom("halo", elbow + d * 0.80, 0.46 * f * G, pale, 7, along @ X(pi * 0.5))
    stand_fist(g, wrist, hand, f, G)


def stand_fist(g, wrist, n, f, G):
    """The guardian's round gauntlet: a gel fist in one gold shell with four bosses, no fingers."""
    gel, gold, pale = "ffd21a", "c07c06", "ffd85a"
    g.geom("orb", wrist + n @ V(0, 0.16, 0) * f * G, V(0.50, 0.52, 0.46) * f * G, gel, 44, n)
    back = n @ X(-pi * 0.5)
    g.geom("plate", wrist + n @ V(0, 0.22, 0) * f * G, V(0.56, 0.54, 0.54) * f * G, gold, 97, back)
    g.geom("moulding", wrist + n @ V(0, 0.22, 0) * f * G, V(0.56, 0.54, 0.54) * f * G, pale, 97, back)
    for m in range(4):
        g.geom("orb", wrist + n @ V((m - 1.5) * 0.21, 0.68, 0.10) * f * G, V(0.11, 0.13, 0.11) * f * G, pale, 97, n)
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
        time_clock(g, t, c, R, f)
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


_ROMAN = ('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')
_GLYPH = {'I': (.16, (((0, -.5), (0, .5)),)), 'V': (.46, (((-.5, .5), (0, -.5), (.5, .5)),)),
          'X': (.46, (((-.5, .5), (.5, -.5)), ((-.5, -.5), (.5, .5))))}


def time_clock(g, t, c, R, f):
    """The stopped clock: a face of engraved light with numerals, turning clockwork and two forged hands."""
    ex, ey = R @ SIDE, R @ UP
    normal = np.cross(ex, ey)

    def at(x, y):
        return c + (ex * x + ey * y) * f

    def polar(r, a):
        return (r * sin(a), r * cos(a))

    def stroke(pts, width, colour, alpha=1.0):
        pts = np.array(pts)
        side = np.cross(normal, np.gradient(pts, axis=0))
        side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-9)
        g.ribbon(pts, side, np.broadcast_to(np.asarray(width, 'f8') * f, (len(pts),)), colour, alpha * f, 600.0)

    def line_(p, q, width, colour, alpha=1.0):
        stroke([at(*p) + (at(*q) - at(*p)) * u for u in (0, .34, .67, 1)], width, colour, alpha)

    def circle(x, y, r, width, colour, alpha=1.0, n=72):
        stroke([at(x + r * sin(a), y + r * cos(a)) for a in np.linspace(0, 2 * pi, n)], width, colour, alpha)

    turn = world_time(t) - 14.77
    for r, width, alpha in ((3.69, .13, 1.0), (3.52, .045, .85), (2.86, .075, .9), (1.98, .035, .7), (.62, .05, .9)):
        circle(0, 0, r, width, GOLD, alpha)
    for k in range(60):
        a = k * pi / 30
        major = k % 5 == 0
        line_(polar(3.08 if major else 3.30, a), polar(3.49, a), .075 if major else .030, WHITE if not major else GOLD,
              1.0 if major else .65)
    for h, text in enumerate(_ROMAN):
        a = h * pi / 6
        right = (cos(a), -sin(a))
        up = (sin(a), cos(a))
        total = sum(_GLYPH[ch][0] for ch in text) + .09 * (len(text) - 1)
        squeeze = min(1.0, .98 / total)                       # the long numerals are set a little tighter
        x = -total / 2

        def place(u, v):
            return (up[0] * (2.42 + v) + right[0] * u, up[1] * (2.42 + v) + right[1] * u)

        for ch in text:
            wide, strokes = _GLYPH[ch]
            mid = x + wide / 2
            for line in strokes:
                for p, q in zip(line[:-1], line[1:]):
                    line_(place((mid + p[0] * wide) * squeeze, p[1] * .52), place((mid + q[0] * wide) * squeeze, q[1] * .52),
                          .052, WHITE)
            x += wide + .09
        for v in (-.285, .285):                               # the bars that tie a numeral together
            line_(place(-total * .56 * squeeze, v), place(total * .56 * squeeze, v), .026, GOLD, .9)
    for x, y, r, teeth, rate in ((-.78, -.55, .72, 14, 1.0), (.62, -.86, .46, 10, -1.55), (.86, .50, .58, 12, -1.25)):
        spin = turn * rate * 2.4
        rim = [at(x + r * (1.16 if i % 4 in (1, 2) else 1.0) * sin(spin + i * 2 * pi / (teeth * 4)),
                  y + r * (1.16 if i % 4 in (1, 2) else 1.0) * cos(spin + i * 2 * pi / (teeth * 4)))
               for i in range(teeth * 4 + 1)]
        stroke(rim, .026, GOLD, .55)
        circle(x, y, r * .72, .018, GOLD, .45, 40)
        circle(x, y, r * .20, .030, GOLD, .6, 20)
        for k in range(5):
            a = spin + k * 2 * pi / 5
            line_((x + r * .2 * sin(a), y + r * .2 * cos(a)), (x + r * .72 * sin(a), y + r * .72 * cos(a)), .030, GOLD, .5)
    for base, length, fat in ((2.3, 2.18, .20), (-.68, 3.02, .135), (3.9, 3.30, .030)):
        d = R @ Z(base + 8 * turn) @ UP
        u = np.linspace(-.24, 1, 48)
        if fat < .1:                                          # the thin seconds needle
            colour, width = 'ff6a3a', .030 * (1 - .7 * smooth_(u, .6, 1.0))
        else:                                                 # counterweight, slim shaft, a leaf shaped head, a point
            colour = WHITE
            tail = .045 + fat * .85 * np.exp(-((u + .16) / .05) ** 2)
            head = (.048 + fat * np.exp(-((u - .74) / .075) ** 2)) * (1 - smooth_(u, .80, 1.0)) + .002
            width = np.where(u < 0, tail, head)
        stroke([c + d * length * v * f for v in u], width, colour)
    g.spark(c, .95 * f, GOLD, 1.1 * f, 1)
    g.spark(c, 4.6 * f, GOLD, .16 * f, 1)


def smooth_(u, a, b):
    x = np.clip((u - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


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
    if t > CORE_CUT:                      # cloven: it stays where it was struck while she dashes on
        t = CORE_CUT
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
        clone(g, t, q, 0.81 * window(t, 19.18, 19.28, 20.74, 20.79), s)   # full size until the puff takes it
        poof(g, q, t - 19.19, 0.86, 2.4)
        poof(g, q, t - 20.73, 0.88, 2.4)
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
    f = window(t, 19.19, 21.21, CORE_BURST - 0.01, CORE_BURST + 0.07)
    r = (0.87 + 0.61 * smooth(21.47, 22.37, t)) * f * DISC_SIZE[0](t)
    if r < 0.009:
        return
    if HIDE_DISC[0](t):
        light(g, p, 1.19, 0.84)
        return
    R, a = disc_frame(t)
    # its halo is sized for the middle distance; rushing past the lens it must not bleach the whole frame
    near = 0.22 + 0.78 * smooth(2.0, 9.0, float(np.linalg.norm(slime.VIEW[0] - p)))
    for j in range(9 if t < CORE_CUT else 0):
        m = R @ Y(j * 0.69 + a * 0.4) @ X(j * 1.11 + a * 0.53)
        ring(g, p, r * (1.02 + 0.19 * (j % 4)), WHITE if j % 2 else CYAN, m)
    split = t - CORE_CUT
    parted = smooth(0.0, 0.05, split)
    g.spark(p, r * 1.7, CYAN, 0.18 * near * (1 - 0.8 * parted))
    across, apart = None, 0.0
    if split < 0:
        wind_core(g, t, p, r, near, 0)
    else:                                                    # cleft in two by the last stroke
        across = core_split(t)
        apart, share = core_halves(t)
        for side in (-1, 1):
            wind_core(g, t, p + across * side * apart, r * share, near, 0, across * side)
        cloven_air(g, t, p, r, near, across, apart)
    for j in range(4):
        since = t - STRIKES[j]
        length = vane_length(t) * window(t, 20.02, 21.99, 99.0, 100.0)
        if length <= 0.004 or since >= 0.45:
            continue
        if since >= 0:
            sever_blade(g, t, R, j, length, near)
            continue
        spin = a + j * pi * 0.5
        m = R @ Z(spin)
        wind_blade(g, p, m, length, near, 3000 + j)
        for k, (behind, strength) in enumerate(((0.13, 0.34), (0.27, 0.17))):     # the wheel's own after-image
            wind_blade(g, p, R @ Z(spin - behind), length * (1 - 0.04 * k), strength * near, 3100 + j + 10 * k)
        tip = V(1.93, 0.74, 0) * length
        reach = float(np.linalg.norm(tip)); lead = float(np.arctan2(tip[1], tip[0]))
        for k, (part, span, width) in enumerate(((1.0, 1.25, 0.034), (0.84, 0.95, 0.022), (0.66, 0.8, 0.016))):
            arc = [p + R @ Z(spin + lead - span + span * f_) @ V(reach * part, 0, 0) for f_ in np.linspace(0, 1, 24)]
            sweep(g, arc, width * length, CYAN if k else WHITE, (0.75 - 0.18 * k) * near, j * 3 + k)
        for k in range(9):                                   # droplets of torn air flung off the tip
            age = (t * 3.1 + k / 9 + j * 0.37) % 1.0
            at = spin + lead - 0.9 * age
            q = p + R @ Z(at) @ V(reach * (1.0 + 0.22 * age), 0, 0)
            g.spark(q, 0.10 * (1 - age) + 0.02, MOON, 1.3 * (1 - age) * near, 3, at + pi * 0.5, 3.0)
    for j in range(103):
        b = j * 2.4 + 9 * t
        q = p + R @ V(cos(b), sin(b), 0.4 * sin(3 * b)) * (1.36 + (j * 0.71 % 1)) * r
        if across is not None:                              # the grit in the air parts with it
            q = q + across * apart * (1.0 if float((q - p) @ across) >= 0 else -1.0)
        g.spark(q, 0.069, MOON, 0.99, 3, b, 2.7)
    wound = 1 - smooth(CORE_CUT - 0.004, CORE_CUT + 0.008, t)
    if t > 22.13 and wound > 0.01:
        # three smooth helices of wind that wind tighter and thin out behind the blade
        for j in range(3):
            pts = []
            for k in range(64):
                b = a + 2.094 * j - 0.105 * k
                reach = 1.22 * (1 - k / 82)
                pts.append(disc(max(22.13, t - 0.0064 * k)) + V(0, cos(b), sin(b)) * reach)
            streak(g, t, pts, 0.085 * f * wound, CYAN, WHITE)
        for j in range(8):
            start = 23.46 + j * 0.08
            spray(g, lake(disc(start)), t - start, 1.77, False, False, j, True)
    light(g, p, 1.19 * (1 - 0.85 * parted), 0.84 * (1 - 0.85 * parted))


CORE_CUT, CORE_BURST = 24.968, 25.125     # the blue sword cleaves the core, and only then does it go off


def core_halves(t):
    """Offset of each half from the cut and its radius as a share of the ball's. The blade is through before
    anything moves: for a few frames the ball still looks whole with a line across it, then the two sides part,
    never so far that they stop reading as one ball."""
    return 0.03 + 0.60 * smooth(0.014, 0.135, t - CORE_CUT), 1.0


def cloven_air(g, t, p, r, near, across, apart):
    """Air has no solid face to show when it is cut: the lines of flow are severed. Their loose ends whip out of
    the slit, the pressure inside squirts out of both ends of it, and one hairline stays where the edge passed."""
    split = t - CORE_CUT
    along = unit(np.cross(across, np.asarray(slime.VIEW[0], 'f8') - p))
    toward = unit(np.cross(along, across))
    grow = smooth(0.012, 0.070, split)
    fray = grow * (1 - 0.65 * smooth(0.095, 0.157, split))
    if fray > 0.01:
        for side in (-1, 1):
            for k in range(30):
                start = k * 2.39996 + side * 13 * split
                rad = r * (0.40 + 0.62 * ((k * 0.618) % 1))
                fling, drift = 0.35 + 1.25 * ((k * 0.37) % 1), (k * 0.77) % 1
                pts = [p + across * side * (apart + 0.04 + u_ * grow * 0.75 * drift)
                       + (along * cos(start - side * u_ * 1.7) + toward * sin(start - side * u_ * 1.7)) * rad * (1 + u_ * grow * fling)
                       for u_ in np.linspace(0.0, 1.0, 16)]
                sweep(g, pts, (0.014 + 0.018 * (k % 4 == 0)) * r, WHITE if k % 3 == 0 else CYAN, 0.9 * fray * near, k)
    jet = window(split, 0.006, 0.026, 0.085, 0.140)
    if jet > 0.01:
        for end in (-1, 1):
            for k in range(13):
                d = unit(along * end + toward * (((k * 0.618) % 1) - 0.5) * 0.9 + across * (((k * 0.414) % 1) - 0.5) * 0.22)
                r0 = r * 0.75 + (16 + 14 * ((k * 0.29) % 1)) * split
                length = 0.5 + 12 * split * (0.5 + ((k * 0.73) % 1))
                sweep(g, [p + d * x for x in np.linspace(r0, r0 + length, 9)], 0.020 + 0.026 * (k % 4 == 0),
                      WHITE if k % 2 else CYAN, jet * near, 60 + k)
    flare = 1 - smooth(0.012, 0.050, split)
    line = 1 - smooth(0.050, 0.120, split)
    if flare > 0 or line > 0:
        seam = [p + along * s_ for s_ in np.linspace(-4.6, 4.6, 40)]
        sweep(g, seam, 0.17 * flare + 0.034 * line + 0.001, WHITE, max(flare, 0.9 * line), 5)
        sweep(g, seam[9:31], 0.06 * line + 0.001, WHITE, line, 5)          # the stroke has weight where the blade went through
    g.spark(p, 1.2 * flare + 0.02, WHITE, 0.9 * flare)
    for k in range(18 if split < 0.05 else 0):
        d = unit(along * sin(k * 7.3) * 2.6 + across * cos(k * 2.9) + UP * sin(k * 4.1) * 0.6)
        g.spark(p + d * (split * (9 + k % 5 * 3)), 0.12, MOON, 1.6 * flare, 3, k * 2.4, 3.2)


def wind_release(g, t, p):
    """What is left of the cut ball lets go all at once. It is only air: no fire and no stone of its own, just
    the flow flung out in spirals, rings of bent air, and the grit it scours off the floor."""
    age = t - CORE_BURST
    if not 0 <= age < 0.80:
        return
    face = fit(unit(np.asarray(slime.VIEW[0], 'f8') - p)) @ X(1.5708)
    fade = 1 - smooth(0.16, 0.62, age)
    if age < 0.09:
        g.spark(p, 1.8 + 30 * age, "9fd4ff", 1.2 * (1 - age / 0.09), 1)
    for j, (delay, reach) in enumerate(((0.0, 8.5), (0.035, 6.6), (0.08, 5.0))):
        q = age - delay
        if 0 < q < 0.30:
            ring(g, p, 0.7 + reach * (1 - exp(-q * 7)), WHITE if j == 0 else CYAN, face)
    if fade > 0.01:
        for k in range(84):
            y = 1 - 2 * ((k + 0.5) / 84)
            rad = sqrt(max(0.0, 1 - y * y))
            far = 3.4 + 6.4 * ((k * 0.618) % 1)
            tail = max(age - 0.075 - 0.05 * ((k * 0.41) % 1), 0.0)
            pts = []
            for q in np.linspace(tail, max(age, tail + 0.012), 14):
                spread = 1 - exp(-q * 14)
                turn = k * 2.39996 + 3.4 * spread                  # still turning the way the ball turned
                pts.append(p + V(cos(turn) * rad, y * 0.55, sin(turn) * rad) * (0.45 + far * spread))
            sweep(g, pts, (0.040 + 0.085 * (k % 6 == 0)) * (1 - 0.5 * age), WHITE if k % 7 == 0 else CYAN if k % 2 else "3f8cff", fade, k)
    grit = smooth(0.02, 0.10, age) * (1 - smooth(0.30, 0.78, age))
    if grit > 0.01:
        for k in range(150):
            ang = k * 2.39996
            big = (k * 0.71) % 1
            r = 0.7 + 8.0 * (1 - exp(-age * 4.2)) * (0.55 + 0.55 * ((k * 0.618) % 1))
            size = (0.08 + 0.20 * big * big) * (1 + 0.9 * age)
            at = V(p[0] + cos(ang) * r, 0.10 + size * 0.35 + 1.1 * age * ((k * 0.37) % 1), p[2] + sin(ang) * r * 0.85)
            if float(np.linalg.norm(at - slime.VIEW[0])) < 6.0:            # a puff against the lens is just a brown blot
                continue
            g.spark(at, size, "e4c0a4" if k % 3 else "c29a88", 0.42 * grit, 9, k * 2.11, 1.45)
        for k in range(46):                                        # chips of stone skipping outward
            ang = k * 2.39996 + 0.7
            r = 0.6 + (5 + 7 * ((k * 0.618) % 1)) * (1 - exp(-age * 3.5))
            hop = max(0.0, (2.2 + 2.6 * ((k * 0.37) % 1)) * age - 6.5 * age * age)
            sz = 0.04 + 0.07 * ((k * 0.29) % 1) ** 2
            if age < 0.45:
                g.geom("stone", V(p[0] + cos(ang) * r, 0.06 + hop, p[2] + sin(ang) * r * 0.85),
                       V(sz, sz * 0.7, sz), ROCK[k % 5], 6, Z(k + 9 * age) @ Y(k * 2 + 7 * age))


def core_split(t):
    """The direction the two halves part in: square to the plane the blade swept, as the lens sees it. The cut
    line on screen is then the path of the stroke, not the line of the blade."""
    before, after = (blade_pose(CORE_CUT + q, 1)[1] @ UP for q in (-0.02, 0.02))
    swept = unit(np.cross(before, after))
    view = unit(np.asarray(slime.VIEW[0], 'f8') - disc(t))
    return unit(swept - view * float(swept @ view))


def core_face(t):
    """A frame facing the lens, for the pressure ring of the last stroke."""
    return fit(unit(np.asarray(slime.VIEW[0], 'f8') - disc(t))) @ X(1.5708)


def wind_blade(g, p, m, length, alpha, seed):
    """One vane of the shuriken: a curved sheet of rushing air, broad at the root and needle-sharp at the tip."""
    u = np.linspace(0.0, 1.0, 36)
    spine = np.stack((0.32 + 1.61 * u, (-0.12 + 0.91 * u * u - 0.31 * u) * 1.55, 0 * u), 1) * length
    pts = p + spine @ np.asarray(m).T
    along = np.gradient(pts, axis=0)
    side = np.cross(np.asarray(m)[:, 2][None], along)
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-6)
    side *= np.where(side @ np.asarray(m)[:, 1] < 0, -1.0, 1.0)[:, None]
    half = (0.36 * (1 - u) ** 0.85 * (0.72 + 0.28 * np.minimum(u * 7, 1)) * 1.55 + 0.02) * length
    g.ribbon(pts, side, half, "6fd8ff", alpha, float(seed), u)


def sever_blade(g, t, R, j, length, near):
    """The stroke parts the compressed air at the root: a hairline of light, a burst of pressure, and the whole
    vane comes undone into threads that wind away with the wheel's own turning."""
    k0 = STRIKES[j]
    since = t - k0
    hub = disc(k0) * 0.4 + disc(t) * 0.6                    # the threads keep some of the wheel's way
    spin = disc_frame(k0)[1] + j * pi * 0.5
    m = R @ Z(spin)
    n = np.asarray(m)[:, 2]
    root = vane_root(k0, j)
    root = root + hub - disc(k0)
    body = 1 - smooth(0.0, 0.12, since)
    if body > 0.01:
        wind_blade(g, hub, R @ Z(spin + 2.4 * since), length * (1 + 1.6 * since), body * near, 3200 + j)
    fade = (1 - smooth(0.12, 0.45, since)) * (1 - 0.85 * smooth(CORE_CUT - 0.005, CORE_CUT + 0.025, t))
    for k in range(52):
        u = (k * 0.618 + 0.1) % 1
        lane = (k * 0.381) % 1 - 0.5
        half = (0.36 * (1 - u) ** 0.85 * (0.72 + 0.28 * min(u * 7, 1)) * 1.55 + 0.02) * length
        start = np.asarray(m) @ (V(0.32 + 1.61 * u, (-0.12 + 0.91 * u * u - 0.31 * u) * 1.55, 0) * length
                                 + V(0, lane * half * 1.8, 0))
        flung = 0.6 + 2.4 * u + 1.4 * ((k * 0.723) % 1)
        turn = 3.5 + 7.0 * ((k * 0.917) % 1)
        lift = ((k * 0.277) % 1 - 0.5) * 6.0

        def at(q):
            w = turn * q
            swung = start * cos(w) + np.cross(n, start) * sin(w) + n * float(n @ start) * (1 - cos(w))
            curl = sin(q * 26 + k * 2.1) * q * 0.9
            return hub + swung * (1 + flung * q) + n * (lift * q + curl)

        tail = max(since - 0.06 - 0.07 * ((k * 0.541) % 1), 0.0)
        arc = [at(q) for q in np.linspace(tail, max(since, tail + 0.012), 12)]
        width = (0.011 + 0.030 * (k % 5 == 0)) * (1 - 0.6 * min(since / 0.45, 1))
        sweep(g, arc, width, WHITE if k % 3 == 0 else CYAN, fade * near, k)
    if since < 0.11:                                         # the cut itself
        o, H = blade_pose(k0, (-1) ** j)
        d = unit(H @ UP)
        f = 1 - since / 0.11
        sweep(g, [root + d * q for q in np.linspace(-1.7, 1.7, 18)], 0.13 * f + 0.012, WHITE, f, 9)
        g.spark(root, 1.2 * f, WHITE, 1.5 * f)
    if since < 0.24 and t < CORE_CUT:                        # the pressure let go all at once
        ring(g, root, 0.25 + 10.0 * since, CYAN, R)
    if since < 0.2 and t < CORE_CUT:                         # the stump spits air for a moment
        out = unit(root - hub)
        for k in range(9):
            d = unit(out + np.asarray(m) @ V(sin(k * 2.4) * 0.5, cos(k * 1.7) * 0.8, sin(k * 3.1) * 0.6))
            g.spark(root + d * (since * (3 + k % 3 * 2)), 0.10 * (1 - since / 0.2) + 0.02, MOON,
                    1.6 * (1 - since / 0.2) * near, 3, k * 0.7, 3.4)


def wind_core(g, t, p, r, near, salt, keep=None):
    """The ball at the hub: nothing but fast strokes of air round a white-hot heart. With keep (a direction) only
    the half lying that way is drawn: the same strokes, severed where the blade passed."""
    def stroke(arc, width, colour, alpha, seed):
        if keep is None:
            sweep(g, arc, width, colour, alpha, seed)
            return
        run = []
        for q in arc:
            if float((q - p) @ keep) >= 0:
                run.append(q)
            else:
                sweep(g, run, width, colour, alpha, seed); run = []
        sweep(g, run, width, colour, alpha, seed)

    if keep is None:
        g.spark(p, r * 0.55, WHITE, 0.95 * near)
    else:                                                    # the white-hot heart is split with the rest
        g.spark(p + keep * r * 0.20, r * 0.30, WHITE, 0.75 * near)
    for j in range(46):
        axis = unit(V(sin(j * 2.4 + salt), cos(j * 1.7), sin(j * 3.9 + 1)))
        e1 = unit(np.cross(axis, V(0.13, 1, 0.07))); e2 = np.cross(axis, e1)
        head = t * (17 + 3 * (j % 5)) * (1 if j % 2 else -1) + j * 1.9
        orbit = r * (0.30 + 0.60 * ((j * 0.618) % 1) ** 0.7)
        arc = [p + (e1 * cos(head + u) + e2 * sin(head + u)) * orbit * (1 + 0.07 * u / 2.4)
               for u in np.linspace(0.0, 2.4, 16)]
        stroke(arc, (0.016 + 0.020 * (j % 3 == 0)) * r, WHITE if j % 3 == 0 else CYAN, 0.8 * near, j)
    for j in range(7):                                       # longer streamers whipping outside the ball
        axis = unit(V(cos(j * 3.3), sin(j * 2.1 + salt), cos(j * 1.3 + 2)))
        e1 = unit(np.cross(axis, V(0.13, 1, 0.07))); e2 = np.cross(axis, e1)
        head = t * 12 * (1 if j % 2 else -1) + j * 2.3
        arc = [p + (e1 * cos(head + u) + e2 * sin(head + u)) * r * (0.95 + 0.22 * u)
               for u in np.linspace(0.0, 1.9, 20)]
        stroke(arc, 0.032 * r, CYAN, 0.65 * near, j + 40)


def vane_length(t):
    return (3.7 - 1.2 * smooth(23.41, 23.98, t)) * DISC_SIZE[0](t)


PLANE = [lambda t: None]                   # the plane the wheel must lie in (its normal), while it has one


def disc_frame(t):
    """Plane and spin of the shuriken. Its spin is timed so that each of the first four sword strokes finds the next
    vane pointing at the sword."""
    p = disc(t)
    R = Y(0.36 * sin(4 * t)) @ X(-0.98 + 0.31 * sin(t * 2) + 0.64 * smooth(22.71, 24.07, t))
    R = Y(0.33 * smooth(23.42, 24, t)) @ R
    # the wheel is never shown edge-on: it is tipped toward the lens until the four blades read as a star
    look = unit(np.asarray(slime.VIEW[0], 'f8') - p)
    axle = R @ V(0, 0, 1)
    facing = float(axle @ look)
    if abs(facing) < 0.72:
        toward = look if facing >= 0 else -look
        hinge = unit(np.cross(axle, toward))
        turn = float(np.arccos(abs(facing)) - np.arccos(0.72))
        K = np.array(((0, -hinge[2], hinge[1]), (hinge[2], 0, -hinge[0]), (-hinge[1], hinge[0], 0)))
        R = (np.eye(3) + sin(turn) * K + (1 - cos(turn)) * K @ K) @ R
    lie = PLANE[0](t)
    if lie is not None:                                      # while it saws, the wheel lies in the plane of its cut
        axle = R @ V(0, 0, 1)
        if float(axle @ lie) < 0:
            lie = -lie
        hinge = np.cross(axle, lie)
        size = float(np.linalg.norm(hinge))
        if size > 1e-6:
            hinge /= size
            turn = float(np.arctan2(size, axle @ lie))
            K = np.array(((0, -hinge[2], hinge[1]), (hinge[2], 0, -hinge[0]), (-hinge[1], hinge[0], 0)))
            R = (np.eye(3) + sin(turn) * K + (1 - cos(turn)) * K @ K) @ R
    a = 11.8 * (t - 24.08) + pi + SPIN[0](t)
    if t > 23.41:
        knots = []                                           # spin angle wanted at each of the four strokes
        for j in range(4):
            k = STRIKES[j]
            toward = R.T @ (hilt(k, (-1) ** j) - disc(k))
            want = float(np.arctan2(toward[1], toward[0])) - j * pi * 0.5 + 0.18
            last = knots[-1] if knots else 0.0
            knots.append(last + pi + (want - last - pi) % (2 * pi) if knots else
                         want + 2 * pi * round((pi + 0.35 - want) / (2 * pi)))
        if t < STRIKES[0]:
            wanted = knots[0] - 1.5 * pi * (STRIKES[0] - t) / 0.263
        elif t > STRIKES[3]:
            wanted = knots[3] + 1.5 * pi * (t - STRIKES[3]) / 0.263
        else:
            wanted = float(np.interp(t, STRIKES[:4], knots))
        a = blend(a, wanted, smooth(23.41, 24.04, t))
    return R, a


def vane_root(t, j):
    """The point where stroke j cuts vane j off the shuriken."""
    R, a = disc_frame(t)
    u = 0.12
    at = V(0.32 + 1.61 * u, (-0.12 + 0.91 * u * u - 0.31 * u) * 1.55, 0)
    return disc(t) + R @ Z(a + j * pi * 0.5) @ at * vane_length(t)


def hilt(t, s):
    a = sum(pulse(t, k, 0.146) for j, k in enumerate(STRIKES) if (-1) ** j == s)
    d = V(0.33 + 0.43 * a, -0.18 + 0.26 * cos(t * 6) * s, 0.76 * s * (1 - 0.76 * a))
    guard = window(t, 22.25, 22.45, 23.65, 23.9)                # both swords drawn, one on each side
    d = blend(d, V(0.45 if s > 0 else 1.1, -0.12, 1.3 * s), guard)
    d = blend(d, V(-0.79, -0.56, s * 0.69), window(t, 29.41, 30.07, 33.25, 33.82))
    d = blend(d, V(0.79, 0.05, 0.19 * s), smooth(33.66, 34.05, t))
    base = red(t) + d
    if s > 0:                                                  # drawn back, then driven straight in
        a = t - STRIKES[THRUST]
        if -0.24 < a < 0.3:
            back = smooth(-0.24, -0.12, a) * (1 - smooth(-0.075, -0.004, a))
            drive = smooth(-0.075, -0.004, a) * (1 - smooth(0.09, 0.26, a))
            base = base + unit(cutpoint(THRUST, STRIKES[THRUST]) - base) * (0.6 * drive - 0.95 * back)
    return base


def sweep(g, pts, width, colour, alpha=1.0, seed=0, out=None):
    """One smooth stroke of sword light through pts, swelling in the middle and pointed at both ends. With `out` (a
    centre) it is a broad crescent with its sharp edge facing away from that centre, otherwise a bright drawn line."""
    pts = np.array(pts)
    if len(pts) < 3 or np.linalg.norm(pts[-1] - pts[0]) < 0.12:
        return
    along = np.gradient(pts, axis=0)
    side = np.cross(along, slime.VIEW[0][None] - pts)
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-6)
    u = np.linspace(0.0, 1.0, len(pts))
    taper = np.clip(u * 5.0, 0, 1) ** 0.7 * np.clip((1.0 - u) * 4.0, 0, 1) ** 0.7 + 0.02
    if out is None:
        g.ribbon(pts, side, width * taper, colour, alpha, 700.0 + seed % 97, u)
        return
    side *= np.where(np.sum(side * (pts - out), axis=1) < 0, -1.0, 1.0)[:, None]
    g.ribbon(pts - side * (width * 0.5 * taper)[:, None], side, width * taper, colour, alpha, 3.0 + seed % 97, u)


def cutpoint(j, t):
    if j < 4:
        return vane_root(t, j)
    if j < 8:
        return red(STRIKES[j]) + V(2.35, 0.29 * (-1) ** j, 0.22)
    if j < 15:
        return blue(t) - SIDE * 0.67 + UP * 0.19 * (-1) ** j
    return red(t) + V(3.45, 0.1, 0)


ALONG_THE_BLOW = (6, 12, 13)
THRUST = 14


def blade_pose(t, s):
    o = hilt(t, s)
    j = min((j for j in range(16) if (-1) ** j == s), key=lambda j: abs(t - STRIKES[j]))
    delta = t - STRIKES[j]
    core = s > 0 and abs(t - CORE_CUT) < abs(delta)
    if core:
        j, delta = 3, t - CORE_CUT
    direction = unit((disc(t) if core else cutpoint(j, t)) - o)
    rate = 0.13 if core else 0.158 if j < 4 else 0.215
    angle = 1.49 * s * (1 - 2 * smooth(-rate, rate, delta))
    m = X(0.44 * sin(j * 2.4)) @ Z(angle) @ X(-0.44 * sin(j * 2.4)) @ fit(direction)
    if j == THRUST:
        m = fit(direction)
    if j in ALONG_THE_BLOW:                      # these strokes sweep the way their victim is knocked
        k = STRIKES[j]
        push = (blue(k + 0.10) - blue(k + 0.01)) / 0.09 - (blue(k - 0.01) - blue(k - 0.07)) / 0.06
        e = unit(push - direction * float(push @ direction))
        a = -1.49 * (1 - 2 * smooth(-rate, rate, delta))
        m = fit(direction * cos(a) + e * sin(a))
    rest = unit(V(-0.82, 0.52, 0.33 * s))
    rest = unit(blend(rest, unit(V(-0.2, 0.78, 0.62 * s)), window(t, 22.25, 22.45, 23.65, 23.9)))
    if 29.49 < t < 33.81:
        rest = unit(V(-1, -0.24, 0.18 * s))
    d = unit(blend(rest, m @ UP, smooth(0.42, 0.18, abs(delta))))
    if t > 33.36:
        k = smooth(33.52, 34.07, t)
        d = unit(blend(unit(V(-0.32, s * 0.95, 0.08 * s)), unit(cutpoint(15, t) - o), k))
    o, d = clear_of_body(red(t), o, d, s)
    need = (0.08 - float(o[1])) / 2.85                        # the points may rest on the ground, not go into it
    if d[1] < need:
        flat = unit(V(d[0], 0.0, d[2]))
        d = flat * sqrt(max(1 - need * need, 0.0)) + V(0.0, need, 0.0)
    return o, fit(d)


BODY = np.array((0.95, 0.78, 0.95))        # half sizes of a slime, a little generous


def clear_of_body(centre, o, d, s):
    """No sword goes through the one who holds it: hilt and blade are eased out to their own side of the body."""
    O = (o - centre) / BODY
    m = float(np.linalg.norm(O))
    if m < 1.08:
        O = O * (1.08 / max(m, 0.3))
    D = d / BODY
    for _ in range(8):
        h = min(max(-float(O @ D) / float(D @ D), 0.12), 2.9)
        q = O + D * h
        m = float(np.linalg.norm(q))
        if m >= 1.05:
            break
        n = unit(q / max(m, 0.3) + V(0.0, 0.15, 0.6 * s))
        D = D + n * ((1.08 - m) / h)
        D = unit(D * BODY) / BODY
    return centre + O * BODY, unit(D * BODY)


def longsword(h, s):
    """One of the two swords, hilt at the rig's origin and blade along +y: s < 0 is the black one, s > 0 the blue."""
    dark = s < 0
    edge = "a763ff" if dark else "46eeff"
    steel = "2a2140" if dark else "d7feff"
    h.add((0, -0.02, 0), (0.066, 0.36, 0.066), "1b1426" if dark else "24506e", 84, m="swordgrip")
    h.add((0, -0.415, 0), (0.042, 0.042, 0.042), edge, 8, m="shard")
    h.add((0, 0.36, 0), (0.46, 0.17, 0.085), steel, 101, m="swordguard")
    h.add((0, 0.37, 0.078), (0.062, 0.100, 0.040), edge, 8, m="shard")
    h.add((0, 0.37, -0.078), (0.062, 0.100, 0.040), edge, 8, m="shard")
    h.add((0, 1.61, 0), (0.122, 1.21, 0.034), edge, 89 if dark else 88, m="swordblade")


def blades(g, t):
    f = window(t, 22.35, 22.72, 35.46, 35.86)
    if f < 0.002 or 33.12 <= t < 33.66:          # nothing in front of her eyes in the close-up
        return
    for s in (-1, 1):
        if s < 0 and 32.50 <= t < 32.82:          # wholly behind her in this close-up: through the jelly its
            continue                              # guard only read as a spike stuck in her face
        o, R = blade_pose(t, s)
        reach = 1 - 0.51 * window(t, 26.74, 27.08, 29.31, 29.66) * max(
            pulse(t, k, 0.125) for k in STRIKES[8:15]
        )
        if s > 0:                                 # the blade's light runs out long for the stroke through the core
            reach += 0.5 * window(t, CORE_CUT - 0.09, CORE_CUT - 0.03, CORE_CUT + 0.05, CORE_CUT + 0.14)
        h = Rig(g, o, R @ S(f, f * reach, f))
        longsword(h, s)
        edge = "a763ff" if s < 0 else "46eeff"
        tip = h.world((0, 2.71, 0))
        g.spark(tip, 0.37 * f, edge, 1.73, 1, t)
        lance = t - STRIKES[THRUST]
        if s > 0 and -0.05 < lance < 0.16:                      # the air the thrust drives ahead of it
            ahead = R @ UP
            a = (1 - smooth(0.04, 0.16, lance)) * smooth(-0.05, -0.01, lance)
            far = 3.4 + 9 * max(lance, 0)
            sweep(g, [o + ahead * u for u in np.linspace(-0.6, far, 9)], 0.17 * a, edge, 0.75 * a, 14)
            sweep(g, [o + ahead * u for u in np.linspace(0.4, far - 0.3, 9)], 0.05 * a, "ffffff", a, 15)
        strength = max(
            [pulse(t, k + 0.063, 0.144) for j, k in enumerate(STRIKES)
             if (-1) ** j == s and j != THRUST]
            + [window(t, 33.61, 33.99, 34.16, 34.52)]
            + [0.6 * pulse(t, CORE_CUT + 0.02, 0.09) if s > 0 else 0.0]
        ) * (1 - 0.85 * window(t, CORE_CUT + 0.012, CORE_CUT + 0.035, CORE_BURST, CORE_BURST + 0.02))
        if strength > 0.01:
            history = [blade_pose(t - k * 0.008, s) for k in range(23, -1, -1)]      # oldest first
            tips = np.array([w + n @ (UP * (2.95 * f * reach)) for w, n in history])
            roots = np.array([w + n @ (UP * (0.75 * f * reach)) for w, n in history])
            jump = np.flatnonzero(np.linalg.norm(np.diff(tips, axis=0), axis=1) > 2.0)   # moved there between two shots:
            if len(jump):                                             # no light is drawn across the gap
                tips, roots = tips[jump[-1] + 1:], roots[jump[-1] + 1:]
            across = tips - roots
            half = np.linalg.norm(across, axis=1) * 0.5
            across = across / np.maximum(np.linalg.norm(across, axis=1)[:, None], 1e-6)
            age = np.linspace(0, 1, len(tips))
            wide = half * age ** 0.9
            if len(tips) > 2:
                g.ribbon(tips - across * wide[:, None], across, wide, edge, min(strength, 1.0) * 0.95, 3.7 * s)
    for j, k in enumerate(STRIKES):
        p = cutpoint(j, k)
        if False:
            g.geom("stone", p, V(0.47, 0.59, 0.42), ROCK[j % 5], 6, Z(t * 6))
        if j >= 4 and k <= t < k + 0.42:
            boom(g, t, p, k, (WHITE, CYAN if j % 2 else INDIGO, GOLD), 0.76, 47, flame=False)    # steel on a body: nothing burns
            if 4 <= j < 8:
                pass
            for n in range(14):
                a = n * 2.4
                g.spark(p + V(cos(a), sin(a), cos(3 * a)) * (t - k) * 8, 0.067, GOLD, 1.31, 3, a, 8)
    if t < 26:
        wind_release(g, t, disc(CORE_BURST))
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
    for k in [21.97, 23.56, 30.85, 32.45]:          # only where she skims the lake closely enough to tear water off it
        spray(g, lake(red(k)), t - k, 1.16)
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
            g.spark(q, r * 1.86, col, .34)
            for j in (0, 2):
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
                    0.011,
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
            path = []
            for k in range(73):
                angle = pi * k / 72 * smooth(34.07, 35.16, t)
                q = p + r * 1.009 * V(-cos(angle), sign * 0.58 * sin(angle), 0.815 * sin(angle))
                path.append(q)
                if k and k % 8 == 0:
                    tip = q + V(0.25 * sin(k), sign * 0.39, 0.42 * cos(k))
                    bolt(g, t, q, tip, WHITE, 0.013, 0.055, k)
            tint = "7fc4ff" if sign > 0 else "ff6fd8"
            sweep(g, path, 0.46, tint, 0.62, 11 + sign, out=p)
            sweep(g, path, 0.19 + 0.04 * sin(17 * t), tint, 1.0, 40 + sign)
            g.spark(path[-1], 0.5, tint, 1.1)
    g.spark(p, r * 2.23, "ba19ff", 0.34)
    for j in range(6):
        m = Y(0.46 * j + t * 2.91) @ X(j + 2.71 * t)
        if j % 3 == 0: ring(g, p, r * (1.04 + 0.049 * j), VIOLET if j % 2 else "ff87fa", m)
        q = p + m @ (SIDE * r * 1.07)
        bolt(g, t, q, q + m @ (SIDE * r * (0.61 + 0.39 * sin(j + t * 7))), PINK, 0.014, 0.07, j)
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
                    if j % 2 == (s > 0):                     # real water thrown up in two ragged walls, not glassy cones
                        slime.spray(g, bank, k + 0.01, 0.42 + 0.14 * h, seed=j * 2 + (s > 0), small=True)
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
        boom(g, t, cutpoint(15, 34.07), 34.07, (WHITE, CYAN, ROSE), 2.18, 122, flame=False)   # blade on energy: nothing burns
        for j in range(9):
            a = j * 2.4 + t * 1.72
            tangent = V(0, cos(a), sin(a))
            path = [touch]
            for k in range(1, 41):
                f = k / 40
                b = f * 2.133 * smooth(34.01, 34.74, t)
                q = p + r * 1.016 * (-SIDE * cos(b) + tangent * sin(b)) + V(
                    0.07 * sin(9.0 * f + j), 0.09 * sin(7.0 * f + 2 * j), 0.08 * cos(8.0 * f + j)) * f
                path.append(touch + (q - touch) * smooth(0.0, 0.2, f))
            sweep(g, path, 0.15 if j % 2 else 0.085, "dff0ff" if j % 2 else CYAN, 0.95 if j % 2 else 0.8, j)
        for j in range(3):
            ring(g, touch, (t - 34.07) * (0.92 + 2.36 * j), WHITE if j == 1 else VIOLET, Y(1.44))
    if t >= 35.21:
        boom(g, t, p, 35.21, (PINK, VIOLET, WHITE), 6.31, 256)
        shock = smooth(35.21, 35.92, t)
        for j in range(6):
            ring(g, p, (22 + j * 3) * shock, WHITE if j % 2 else PINK, X(1.21 + 0.11 * j))
        if shock > 0.001:
            g.spark(p, 9 * shock, "eacbff", 1.3)                 # the dome itself is ray traced with the volumes
        g.flash = 0.855 * smooth(35.56, 35.94, t)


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
