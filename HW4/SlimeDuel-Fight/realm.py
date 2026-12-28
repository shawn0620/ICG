"""Evening at the floating observatory. Coordinates are in the lake's frame."""

from math import cos, sin, pi, tau, atan2, hypot

# The armillary centres and the suspension points are shared by both passes.
_SPHERES = ((-6.58, 4.02, -10.24, 1.62, -0.34), (5.54, 3.17, -8.86, 1.31, 0.46))
_OUTCROPS = (
    (-20.54, 3.63, -6.84, 0.8),
    (-11.31, 3.08, -6.66, 0.93),
    (-2.93, 4.07, -6.57, 0.68),
    (8.95, 2.46, -6.47, 0.75),
)
_GOLD, _BRONZE, _LIGHT = "d49852", "a46740", "ffc979"
_JADE, _ROOF, _SLATE = "466780", "253758", "4a5375"
_CLIFF = ("384261", "334a60", "57567a", "554d6d", "445e73")
_VIOLET = ("8e68c4", "a681d7", "c895de", "e3b3e2")


def _band(r, radius, width, colour, n, start=0.0, sweep=tau, tag=3):
    """Arc in the local XY plane. Adjacent links lap over their ends."""
    a = start
    last = (radius * cos(a), radius * sin(a), 0)
    for j in range(1, n + 1):
        a = start + sweep * j / n
        p = (radius * cos(a), radius * sin(a), 0)
        r.span(last, p, width, colour, tag, "log", 1.065)
        last = p


def scenery(g, Rig, V, X, Y, Z, S):
    """Build the three stationary depth layers once at scene creation."""

    def disk(r, y, radius, half, colour, tag=6):
        r.add((0, y, 0), (radius, half, radius), colour, tag, m="gem")

    def flower_chain(root, length, phase):
        # A tapering, offset raceme with scattered petals under its leaves.
        root.span((0, 0, 0), (0.032, -0.86 * length, 0.02), 0.012, "455265", 6, "bead", 1.17)
        for j in range(4):
            u = (j + 0.44) / 4.42
            w = (0.112 - 0.062 * u) * (0.69 + 0.42 * length)
            a = phase + j * 2.4
            root.add(
                (0.022 + w * 0.35 * cos(a), -length * u, 0.023 + w * 0.36 * sin(a)),
                (w, 0.19 * length, w * 0.88),
                _VIOLET[j],
                9,
                Z(0.18 * cos(a)),
                "bead",
            )
        for d in (-1, 1):
            root.add((0.11 * d, -0.018, 0.019), (0.1, 0.17, 0.12), "448274", 5, Z(1.19 * d), "leaf")

    def tendril(root, length, phase):
        last = V(0, 0, 0)
        for j in range(6):
            t = (j + 1) / 6
            p = V(0.113 * (sin(4.4 * t + phase) - sin(phase)), -length * t, 0.091 * sin(pi * t))
            root.span(last, p, 0.016, "37655c", 6, "bead", 1.2)
            root.add(
                p + V(0.068 * (-1) ** j, -0.069, 0.006),
                (0.078, 0.148 - 0.062 * t, 0.093),
                ("509474", "3b756a")[j % 2],
                5,
                Z(2.33 * (-1) ** j),
                "leaf",
            )
            last = p

    def perch(x, y, z, scale, seed, small=False):
        # Tapered columnar stone, stepped turf and glints of ore underneath.
        root = Rig(g, V(x, y, z), S(scale))
        root.add((0, -0.42, 0), (0.96, 0.446, 0.706), "343c58", 6, m="stone")
        root.add((0.026, -0.56, 0), (0.66, 0.654, 0.574), "343957", 6, Z(0.19), "shard")
        count = 8 if small else 13
        for j in range(count):
            a = tau * j / count + 0.05 * seed
            rock = root.joint((0.709 * sin(a), -0.124, 0.481 * cos(a)), Y(a))
            h = 0.337 + 0.266 * (0.5 + 0.5 * cos(j * 4.05 + seed))
            rock.add(
                (0, -0.66 * h, 0),
                (0.348, h, 0.274),
                _CLIFF[(j + seed) % 5],
                6,
                X(0.235) @ Z(0.12 * sin(j)),
                "shard",
            )
            rock.add(
                (0, -0.01, 0.022),
                (0.364, 0.202, 0.276),
                _CLIFF[(j + seed + 1) % 5],
                6,
                Z(0.23 * sin(a)),
                "stone",
            )
            rock.add(
                (0, 0.069, 0.023),
                (0.366, 0.144, 0.284),
                ("396765", "497869", "365c65")[j % 3],
                6,
                Z(0.17 * sin(a)),
                "stone",
            )
            if j % 4 == 0:
                rock.add((0.12, -0.32, 0.156), (0.052, 0.274, 0.047), _BRONZE, 3, Z(0.14), "shard")
            if not small and cos(a) > 0.09:
                # Lichens and trailing leaves interrupt the hard stone silhouette.
                for k in range(4):
                    rock.add(
                        (k * 0.103 - 0.153, -0.004 + 0.039 * cos(j * 2 + k), 0.297),
                        (0.065, 0.114 + 0.059 * sin(k * 3.3 + j), 0.063),
                        ("75966e", "528377", "678579", "40556b")[k],
                        5,
                        X(0.254) @ Z(pi + 0.24 * k - 0.39),
                        "leaf",
                    )
                rock.add(
                    (-0.057, -0.159, 0.308),
                    (0.045, 0.078, 0.047),
                    _VIOLET[(j + seed) % 4],
                    9,
                    Z(0.21),
                    "bead",
                )
                rock.add((-0.048, -0.252, 0.298), (0.029, 0.064, 0.039), "ddb4dc", 9, Z(-0.16), "bead")
        root.add((0, -0.037, 0), (0.923, 0.172, 0.71), "46726d", 6, m="stone")
        return root

    def bower(x, y, z, size, side):
        # Twisted, reaching limbs spread the wisteria horizontally.
        r = Rig(g, V(x, y, z), S(size))
        base = V(0, 0, 0)
        for j, (u, h) in enumerate(
            ((0.082, 0.46), (0.29, 0.75), (0.616, 0.91), (1.012, 0.95), (1.33, 1.068))
        ):
            p = V(side * u, h, -0.044 * cos(j * 2.26))
            r.span(base, p, 0.108 - 0.016 * j, "50394d", 4, "log", 1.19)
            if j:
                for d in (-1, 1):
                    q = p + V(0.155 * d, 0.153 + 0.06 * sin(3 * j + d), 0.131 * d)
                    r.span(p, q, 0.037, "654153", 4, "log", 1.12)
                    r.add(q, (0.328, 0.173, 0.238), ("625580", "80649a")[j % 2], 6, Z(d * 0.36), "stone")
                    flower_chain(r.joint(q + V(0.07 * d, 0, 0.103)), 0.48 + 0.28 * cos(j * 3.03 + d), j)
            base = p
        # A smaller lower fork balances the long flowering branch.
        p = V(0.084 * side, 0.437, 0)
        for j in range(3):
            q = V(-side * (0.183 + j * 0.294), 0.651 + 0.114 * sin(j * 1.85), -0.077 + j * 0.107)
            r.span(p, q, 0.061 - 0.012 * j, "543c52", 4, "log", 1.17)
            r.add(q, (0.349, 0.193, 0.244), "655482", 6, Z(0.18 * sin(j)), "stone")
            flower_chain(r.joint(q + V(-0.07 * side, -0.027, 0.132)), 0.414 + 0.208 * cos(j * 2.44), j)
            p = q

    def balustrade(root, radius, level):
        # Two shallow crescent balustrades with an opening on the central axis.
        for sign in (-1, 1):
            prev = None
            for j in range(7):
                a = sign * (0.246 + j * 0.208)
                u, v = radius * sin(a), radius * cos(a)
                top = V(u, level + 0.194 + 0.062 * cos(j * pi / 3), v)
                root.span((u, level - 0.061, v), top, 0.026, _BRONZE, 3, "log")
                root.add(top, 0.037, _LIGHT if j % 3 == 0 else _GOLD, 7 if j % 3 == 0 else 3, m="bead")
                if prev is not None:
                    root.span(prev, top, 0.018, _GOLD, 3, "log")
                prev = top
            post = root.joint((sign * 0.243 * radius, level, 0.968 * radius))
            post.add((0, 0.351, 0), (0.044, 0.103, 0.044), _GOLD, 23, m="shard")

    def eaves(r, y, radius, rise, ribs):
        # Broad concave tiled cone, with bronze seams rising at each corner.
        r.add((0, y + rise * 0.5, 0), (radius, rise * 0.5, radius), _ROOF, 6, m="thorn")
        disk(r, y - 0.013, radius, 0.061, _JADE)
        disk(r, y - 0.061, radius * 0.94, 0.038, _BRONZE, 3)
        for j in range(ribs):
            rib = r.joint((0, y, 0), Y(tau * j / ribs))
            rib.span((0, rise * 0.88, 0.16 * radius), (0, 0.007, radius), 0.022 * radius, _GOLD, 3, "log")
            rib.span(
                (0, 0.009, radius * 0.868),
                (0, radius * 0.137, radius * 1.108),
                0.042 * radius,
                _BRONZE,
                3,
                "thorn",
            )
            if j % 2 == 0:
                rib.add((0, 0.134 * radius, 1.087 * radius), 0.043 * radius, _LIGHT, 7, m="bead")

    def tower(x, y, z, scale, high, ornament=False):
        r = Rig(g, V(x, y, z), S(scale))
        r.add((0, 0.487 * high, 0), (0.549, 0.548 * high, 0.549), _SLATE, 6, m="log")
        disk(r, 0.135, 0.693, 0.172, _JADE)
        disk(r, high - 0.12, 0.586, 0.135, _JADE)
        disk(r, high - 0.05, 0.612, 0.049, _GOLD, 3)
        r.add((0, high + 0.294, 0), (0.379, 0.357, 0.379), "3d355f", 6, m="log")
        for j in range(7):
            wall = r.joint((0, high, 0), Y(tau * j / 7))
            wall.add((0, 0.25, 0.365), (0.085, 0.218, 0.044), "ffc082", 7, m="shard")
            if ornament:
                wall.add((0, 0.296, 0.47), (0.035, 0.349, 0.035), _BRONZE, 3, m="log")
                wall.add((0, -0.69, 0.476), (0.089, 0.313, 0.038), "c6826a", 7, m="shard")
        if ornament:
            eaves(r, high - 0.31, 0.791, 0.355, 8)
        eaves(r, high + 0.563, 0.729, 1.31, 8 if ornament else 0)
        disk(r, high + 1.714, 0.148, 0.162, _BRONZE, 3)
        r.add((0, high + 2.016, 0), (0.089, 0.388, 0.089), _GOLD, 23, m="thorn")

    def gallery(x, z, y, length, dz, bend, bays):
        # Lay the footings along a curved plan. Join subsequent endpoints in
        # their own vertical planes so the arches remain continuous in yaw.
        def station(u):
            return V(x + length * u, y, z + dz * u + bend * sin(pi * u))

        for j in range(bays + 1):
            foot = station(j / bays)
            r = Rig(g, foot)
            r.add((0, -0.534 * y, 0), (0.228, 0.59 * y, 0.228), "586984", 6, m="log")
            disk(r, 0.095 - y, 0.456, 0.315, _SLATE)
            disk(r, -0.945, 0.307, 0.115, _JADE)
            disk(r, -0.907, 0.308, 0.047, _GOLD, 3)
            r.add((0, 0.22, 0), (0.113, 0.384, 0.113), "52617c", 6, m="log")
            r.add((0, 0.634, 0), (0.095, 0.159, 0.095), _GOLD, 3, m="shard")
            if j == bays:
                break
            end = station((j + 1) / bays)
            dx, _, depth = end - foot
            width = hypot(dx, depth)
            beam = Rig(g, (foot + end) * 0.5, Y(-atan2(depth, dx)))
            for offset, height, thick, c, tag in (
                (0, -0.066, 0.215, "586783", 6),
                (0.167, -0.167, 0.042, _BRONZE, 3),
                (0.089, 0.385, 0.047, "8c775e", 3),
            ):
                beam.span(
                    (-width * 0.5, height, offset),
                    (width * 0.5, height, offset),
                    thick,
                    c,
                    tag,
                    "log",
                    1.035,
                )
            arch = beam.joint((0, -1.31, 0), S(0.5 * width, 1.122, 1.0))
            _band(arch, 1, 0.138, "617189", 10, 0, pi, 6)
            _band(arch.joint((0, 0, 0.116)), 1.0, 0.026, _BRONZE, 10, 0, pi)
            beam.add((0, -0.28, 0.148), (0.142, 0.251, 0.106), "9a795e", 3, m="shard")
            for sign in (-1, 1):
                for k in range(2):
                    beam.add(
                        (sign * width * (0.317 + 0.082 * k), -0.29 - 0.102 * k, 0.008),
                        (0.182, 0.31 + 0.135 * k, 0.106),
                        "526480",
                        6,
                        m="shard",
                    )
            if j % 2 == 0:
                beam.span((0, -0.328, 0), (0, -0.812, 0), 0.011, _GOLD, 3, "log")
                beam.add((0, -0.811, 0), (0.058, 0.148, 0.058), _LIGHT, 7, m="shard")

    # The rear skyline drops towards the centre, leaving a break at sunset.
    for j, (x, z, y, s, h) in enumerate(
        (
            (-20.16, -17.94, 3.59, 0.76, 3.62),
            (-15.84, -18.29, 2.77, 0.53, 3.02),
            (-10.65, -16.94, 3.75, 0.81, 3.96),
            (-3.41, -18.18, 2.51, 0.61, 2.49),
            (3.73, -18.29, 3.51, 0.79, 3.46),
            (9.61, -17.11, 2.8, 0.88, 3.83),
        )
    ):
        perch(x, y, z, 1.56 * s, j, True)
        tower(x, y, z, s, h)
        tower(x + (-1) ** j * 0.874 * s, y - 0.26 * s, z + 0.38 * s, s * 0.54, h - 0.24)
    gallery(-20.25, -12.61, 2.12, 9.73, -2.36, -0.41, 4)
    gallery(-10.52, -14.97, 2.72, 8.34, -1.18, -1.21, 3)
    gallery(2.32, -15.29, 2.41, 8.01, 2.95, -0.57, 3)
    tower(-10.52, -0.23, -14.97, 1.08, 3.61, True)
    tower(-2.18, -0.22, -16.15, 0.767, 3.92)
    tower(2.32, -0.31, -15.29, 0.912, 3.04)

    # The western hall. A domed library with a split gallery and lantern.
    perch(-18.32, 1.44, -9.18, 2.25, 2)
    hall = Rig(g, V(-18.32, 1.44, -9.18))
    for h, radius, half, c in (
        (0, 1.682, 0.232, _SLATE),
        (0.145, 1.551, 0.117, _JADE),
        (1.439, 1.483, 0.14, _JADE),
        (1.52, 1.5, 0.041, _GOLD),
    ):
        disk(hall, h, radius, half, c, 3 if c == _GOLD else 6)
    hall.add((0, 0.771, 0), (0.948, 0.714, 0.948), "323651", 6, m="log")
    for j in range(14):
        panel = hall.joint((0, 0, 0), Y(tau * j / 14))
        panel.add((0, 0.857, 1.182), (0.074, 0.697, 0.074), "779095", 6, m="log")
        panel.add((0.223, 0.887, 0.918), (0.117, 0.432, 0.085), "f9b270", 7, m="shard")
        panel.add((0, 1.328, 1.182), (0.116, 0.116, 0.116), _BRONZE, 3, m="gem")
        for d in (-1, 1):
            panel.span((0, 1.058, 1.182), (d * 0.246, 1.437, 1.121), 0.046, _JADE, 6, "log")
    eaves(hall, 1.627, 1.75, 0.462, 14)
    balustrade(hall, 1.416, 0.208)
    hall.add((0, 1.818, 0), (1.277, 1.203, 1.277), "316379", 6, m="orb")
    for j in range(10):
        rib = hall.joint((0, 1.818, 0), Y(tau * j / 10) @ S(1.295, 1.216, 1.295))
        _band(rib, 1.0, 0.022, _GOLD, 7, 0, pi / 2)
    tower(-18.32, 4.36, -9.18, 0.638, 0.374, True)
    tower(-19.84, 1.48, -9.14, 0.69, 2.773, True)
    bower(-17.26, 1.481, -8.53, 0.926, 1)
    for j in range(5):
        tendril(
            hall.joint((-0.92 + j * 0.451, -0.014, 1.41 - 0.039 * (j - 2) ** 2)),
            0.64 + 0.31 * sin(j * 4),
            j,
        )

    # Two open courts. Rings are suspended in bronze forks over stone drums.
    for i, (x, y, z, size, lean) in enumerate(_SPHERES):
        base = y - 1.54 * size
        side = 2 * i - 1
        perch(x, base, z, 1.455 * size, i + 3)
        dais = Rig(g, V(x, base, z), S(size))
        disk(dais, 0.003, 1.221, 0.227, _JADE)
        disk(dais, 0.117, 1.126, 0.114, "89765d", 3)
        disk(dais, 0.203, 0.968, 0.102, "536580")
        disk(dais, 0.356, 0.391, 0.182, _BRONZE, 3)
        balustrade(dais, 1.016, 0.148)
        tower(x + 1.12 * side * size, base, z - 0.334 * size, 0.493 * size, 2.523, True)
        bower(x - 0.766 * side * size, base + 0.046, z + 0.24 * size, size * 0.694, -side)
        dial = Rig(g, V(x, y, z), Y(lean) @ S(size))
        _band(dial, 1.099, 0.081, _JADE, 20, pi - 0.094, pi + 0.188, 6)
        _band(dial.joint((0, 0, 0.076)), 1.101, 0.025, _GOLD, 20, pi - 0.094, pi + 0.188)
        _band(dial, 1.0, 0.045, _BRONZE, 36)
        _band(dial.joint((0, 0, 0), Z(lean) @ X(1.234)), 0.944, 0.032, _GOLD, 32)
        _band(dial.joint((0, 0, 0), Z(-0.52) @ Y(1.09)), 0.879, 0.026, _BRONZE, 30)
        for j in range(24):
            hour = dial.joint((0, 0, 0), Z(j * tau / 24))
            if j % 6 == 0:
                hour.add((0, 1.018, 0), (0.067, 0.139, 0.062), _GOLD, 23, m="shard")
            else:
                hour.add((0, 0.975, 0.016), (0.021, 0.067 if j % 2 else 0.089, 0.023), _GOLD, 3, m="shard")
        for sign in (-1, 1):
            dial.add((sign * 1.072, 0, 0), 0.116, _BRONZE, 3, m="gem")
            dial.add((sign * 1.072, 0, 0.069), 0.061, _LIGHT, 7, m="gem")
            dial.span((sign * 0.923, -0.037, 0), (sign * 1.032, -1.343, 0), 0.058, _JADE, 6, "log")
        dial.add((0, 0, 0), 0.218, "d78952", 7, m="gem")
        dial.span((-0.812, -0.411, 0), (0.812, 0.411, 0), 0.014, _GOLD, 3, "log")
        for j in range(4):
            vine = dais.joint((-0.934 + 0.6 * j, 0.006, 0.963 - 0.102 * (j - 1.5) ** 2))
            if j % 2:
                tendril(vine, 0.545 + 0.181 * sin(j + i), j)
            else:
                flower_chain(vine, 0.362 + 0.043 * j, i)

    # Near pockets of colour slide across the stone galleries during the chase.
    for i, (x, y, z, s) in enumerate(_OUTCROPS):
        r = perch(x, y, z, s, i + 7, True)
        bower(x + 0.232 * s, y, z, 0.76 * s, (-1) ** i)
        tendril(r.joint((-0.56, 0.032, 0.54)), 1.256, i * 0.34)
        flower_chain(r.joint((0.41, -0.041, 0.645)), 0.693, i * 1.18)
        disk(r, 0.075, 0.458, 0.083, _BRONZE, 3)
        r.add((-0.25, 0.345, 0), (0.116, 0.417, 0.116), _JADE, 6, m="shard")
        r.add((-0.25, 0.704, 0), (0.08, 0.152, 0.08), _LIGHT, 7, m="shard")


def drift(g, t, Rig, V, X, Y, Z, S):
    """Only the moving ecliptics, planets, hanging stars and dust need updates."""
    for i, (x, y, z, size, lean) in enumerate(_SPHERES):
        spin = (1 - 2 * i) * t * 0.252 + 0.6 * i
        ring = Rig(g, V(x, y, z), Y(lean) @ Z(-0.412) @ Y(spin) @ X(0.54) @ S(size))
        _band(ring, 0.723, 0.026, "bb8050", 24)
        for j, (r, phase) in enumerate(((0.106, 0.0), (0.068, 2.318), (0.044, 4.621))):
            a = t * 0.421 + phase
            planet = ring.joint((0.723 * cos(a), 0.723 * sin(a), 0))
            planet.add((0, 0, 0), r, ("c17666", "48a59d", "d7a363")[j], 3, m="gem")
            planet.add((0, 0, 0), (1.5 * r, 0.134 * r, 1.5 * r), _GOLD, 3, Z(0.456), "gem")
        g.spark(V(x, y, z + 0.24 * size), 0.594 * size, "ff964e", 0.31 + 0.061 * sin(t + i))
    for i, (x, y, z, size) in enumerate(_OUTCROPS):
        for j in range(2):
            u = t * (1.204 + 0.126 * j) + 1.431 * i + 0.516 * j
            hinge = Rig(
                g,
                V(x + size * (0.293 * j - 0.193), y - 0.041 * size, z + 0.687 * size),
                Z(0.155 * sin(u)) @ S(size),
            )
            h = 1.231 + 0.289 * sin(i * 5.13) + 0.487 * j
            hinge.span((0, 0, 0), (0, -h, 0), 0.012, _BRONZE, 3, "log")
            hinge.add((0, -0.688 * h, 0), 0.046, _GOLD, 3, m="bead")
            star = hinge.joint((0, -h, 0), Y(0.514 * sin(u * 0.91)) @ Z(0.153 * cos(u)))
            star.add((0, 0, 0), (0.105, 0.211, 0.086), "eaa562", 23, m="shard")
            star.add((0, 0, 0), (0.064, 0.16, 0.061), _LIGHT, 7, Z(pi / 2), "shard")
            star.add((0, 0, 0.031), 0.053, "ffe6a8", 7, m="bead")
            g.spark(star.world((0, 0, 0.097)), 0.238 * size, "ffc066", 0.51, 1)
    for j in range(66):
        u = (j * 0.618034 + t * (0.035 + 0.009 * (j % 4))) % 1
        a = 2.4 * j + 0.49 * t
        p = V(
            -21.36 + 32.47 * ((j * 0.3821) % 1) + 0.267 * sin(a),
            0.164 + 5.43 * u,
            -6.78 - 5.7 * ((j * 0.7393) % 1) + 0.281 * cos(a),
        )
        g.spark(
            p,
            0.075 + 0.024 * (j % 4),
            "efb9f1" if j % 5 == 0 else "ffd99c",
            (0.27 + 0.21 * cos(a * 1.78)) * sin(pi * u) ** 2,
            1 if j % 11 == 0 else 0,
        )
