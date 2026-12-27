"""Evening at the floating observatory. Coordinates are in the lake's frame."""
from math import cos, sin, pi, tau, atan2, hypot

# The armillary centres and the suspension points are shared by both passes.
_SPHERES = ((-6.58, 4.02, -10.24, 1.62, -.34), (5.54, 3.17, -8.86, 1.31, .46))
_OUTCROPS = ((-20.54, 3.63, -6.84, .8), (-11.31, 3.08, -6.66, .93),
             (-2.93, 4.07, -6.57, .68), (8.95, 2.46, -6.47, .75))
_GOLD, _BRONZE, _LIGHT = 'd49852', 'a46740', 'ffc979'
_JADE, _ROOF, _SLATE = '466780', '253758', '4a5375'
_CLIFF = ('384261', '334a60', '57567a', '554d6d', '445e73')
_VIOLET = ('8e68c4', 'a681d7', 'c895de', 'e3b3e2')


def _band(r, radius, width, colour, n, start=0., sweep=tau, tag=3):
    """Arc in the local XY plane. Adjacent links lap over their ends."""
    a = start
    last = (radius*cos(a), radius*sin(a), 0)
    for j in range(1, n+1):
        a = start+sweep*j/n
        p = (radius*cos(a), radius*sin(a), 0)
        r.span(last, p, width, colour, tag, 'log', 1.065)
        last = p


def scenery(g, Rig, V, X, Y, Z, S):
    """Build the three stationary depth layers once at scene creation."""
    def disk(r, y, radius, half, colour, tag=6):
        r.add((0, y, 0), (radius, half, radius), colour, tag, m='gem')

    def flower_chain(root, length, phase):
        # A tapering, offset raceme with scattered petals under its leaves.
        root.span((0, 0, 0), (.032, -.86*length, .02), .012, '455265', 6, 'bead', 1.17)
        for j in range(4):
            u = (j+.44)/4.42
            w = (.112-.062*u)*(.69+.42*length)
            a = phase+j*2.4
            root.add((.022+w*.35*cos(a), -length*u, .023+w*.36*sin(a)),
                     (w, .19*length, w*.88), _VIOLET[j], 9, Z(.18*cos(a)), 'bead')
        for d in (-1, 1):
            root.add((.11*d, -.018, .019), (.1, .17, .12), '448274', 5, Z(1.19*d), 'leaf')

    def tendril(root, length, phase):
        last = V(0, 0, 0)
        for j in range(6):
            t = (j+1)/6
            p = V(.113*(sin(4.4*t+phase)-sin(phase)), -length*t, .091*sin(pi*t))
            root.span(last, p, .016, '37655c', 6, 'bead', 1.2)
            root.add(p+V(.068*(-1)**j, -.069, .006), (.078, .148-.062*t, .093),
                     ('509474', '3b756a')[j%2], 5, Z(2.33*(-1)**j), 'leaf')
            last = p

    def perch(x, y, z, scale, seed, small=False):
        # Tapered columnar stone, stepped turf and glints of ore underneath.
        root = Rig(g, V(x, y, z), S(scale))
        root.add((0, -.42, 0), (.96, .446, .706), '343c58', 6, m='stone')
        root.add((.026, -.56, 0), (.66, .654, .574), '343957', 6, Z(.19), 'shard')
        count = 8 if small else 13
        for j in range(count):
            a = tau*j/count+.05*seed
            rock = root.joint((.709*sin(a), -.124, .481*cos(a)), Y(a))
            h = .337+.266*(.5+.5*cos(j*4.05+seed))
            rock.add((0, -.66*h, 0), (.348, h, .274), _CLIFF[(j+seed)%5], 6,
                     X(.235)@Z(.12*sin(j)), 'shard')
            rock.add((0, -.01, .022), (.364, .202, .276), _CLIFF[(j+seed+1)%5], 6,
                     Z(.23*sin(a)), 'stone')
            rock.add((0, .069, .023), (.366, .144, .284),
                     ('396765', '497869', '365c65')[j%3], 6, Z(.17*sin(a)), 'stone')
            if j%4 == 0:
                rock.add((.12, -.32, .156), (.052, .274, .047), _BRONZE, 3, Z(.14), 'shard')
            if not small and cos(a)>.09:
                # Lichens and trailing leaves interrupt the hard stone silhouette.
                for k in range(4):
                    rock.add((k*.103-.153, -.004+.039*cos(j*2+k), .297),
                             (.065, .114+.059*sin(k*3.3+j), .063),
                             ('75966e', '528377', '678579', '40556b')[k],
                             5, X(.254)@Z(pi+.24*k-.39), 'leaf')
                rock.add((-.057, -.159, .308), (.045, .078, .047),
                         _VIOLET[(j+seed)%4], 9, Z(.21), 'bead')
                rock.add((-.048, -.252, .298), (.029, .064, .039),
                         'ddb4dc', 9, Z(-.16), 'bead')
        root.add((0, -.037, 0), (.923, .172, .71), '46726d', 6, m='stone')
        return root

    def bower(x, y, z, size, side):
        # Twisted, reaching limbs spread the wisteria horizontally.
        r = Rig(g, V(x, y, z), S(size))
        base = V(0, 0, 0)
        for j, (u, h) in enumerate(((.082,.46),(.29,.75),(.616,.91),(1.012,.95),(1.33,1.068))):
            p = V(side*u, h, -.044*cos(j*2.26))
            r.span(base, p, .108-.016*j, '50394d', 4, 'log', 1.19)
            if j:
                for d in (-1, 1):
                    q = p+V(.155*d, .153+.06*sin(3*j+d), .131*d)
                    r.span(p, q, .037, '654153', 4, 'log', 1.12)
                    r.add(q, (.328, .173, .238), ('625580', '80649a')[j%2], 6,
                          Z(d*.36), 'stone')
                    flower_chain(r.joint(q+V(.07*d, 0, .103)), .48+.28*cos(j*3.03+d), j)
            base = p
        # A smaller lower fork balances the long flowering branch.
        p = V(.084*side, .437, 0)
        for j in range(3):
            q = V(-side*(.183+j*.294), .651+.114*sin(j*1.85), -.077+j*.107)
            r.span(p, q, .061-.012*j, '543c52', 4, 'log', 1.17)
            r.add(q, (.349, .193, .244), '655482', 6, Z(.18*sin(j)), 'stone')
            flower_chain(r.joint(q+V(-.07*side, -.027, .132)), .414+.208*cos(j*2.44), j)
            p = q

    def balustrade(root, radius, level):
        # Two shallow crescent balustrades with an opening on the central axis.
        for sign in (-1, 1):
            prev = None
            for j in range(7):
                a = sign*(.246+j*.208)
                u, v = radius*sin(a), radius*cos(a)
                top = V(u, level+.194+.062*cos(j*pi/3), v)
                root.span((u, level-.061, v), top, .026, _BRONZE, 3, 'log')
                root.add(top, .037, _LIGHT if j%3==0 else _GOLD,
                         7 if j%3==0 else 3, m='bead')
                if prev is not None:
                    root.span(prev, top, .018, _GOLD, 3, 'log')
                prev = top
            post = root.joint((sign*.243*radius, level, .968*radius))
            post.add((0, .351, 0), (.044, .103, .044), _GOLD, 23, m='shard')

    def eaves(r, y, radius, rise, ribs):
        # Broad concave tiled cone, with bronze seams rising at each corner.
        r.add((0, y+rise*.5, 0), (radius, rise*.5, radius), _ROOF, 6, m='thorn')
        disk(r, y-.013, radius, .061, _JADE)
        disk(r, y-.061, radius*.94, .038, _BRONZE, 3)
        for j in range(ribs):
            rib = r.joint((0, y, 0), Y(tau*j/ribs))
            rib.span((0, rise*.88, .16*radius), (0, .007, radius),
                     .022*radius, _GOLD, 3, 'log')
            rib.span((0, .009, radius*.868), (0, radius*.137, radius*1.108),
                     .042*radius, _BRONZE, 3, 'thorn')
            if j%2 == 0:
                rib.add((0, .134*radius, 1.087*radius), .043*radius, _LIGHT, 7, m='bead')

    def tower(x, y, z, scale, high, ornament=False):
        r = Rig(g, V(x, y, z), S(scale))
        r.add((0, .487*high, 0), (.549, .548*high, .549), _SLATE, 6, m='log')
        disk(r, .135, .693, .172, _JADE)
        disk(r, high-.12, .586, .135, _JADE)
        disk(r, high-.05, .612, .049, _GOLD, 3)
        r.add((0, high+.294, 0), (.379, .357, .379), '3d355f', 6, m='log')
        for j in range(7):
            wall = r.joint((0, high, 0), Y(tau*j/7))
            wall.add((0, .25, .365), (.085, .218, .044), 'ffc082', 7, m='shard')
            if ornament:
                wall.add((0, .296, .47), (.035, .349, .035), _BRONZE, 3, m='log')
                wall.add((0, -.69, .476), (.089, .313, .038), 'c6826a', 7, m='shard')
        if ornament:
            eaves(r, high-.31, .791, .355, 8)
        eaves(r, high+.563, .729, 1.31, 8 if ornament else 0)
        disk(r, high+1.714, .148, .162, _BRONZE, 3)
        r.add((0, high+2.016, 0), (.089, .388, .089), _GOLD, 23, m='thorn')

    def gallery(x, z, y, length, dz, bend, bays):
        # Lay the footings along a curved plan. Join subsequent endpoints in
        # their own vertical planes so the arches remain continuous in yaw.
        def station(u):
            return V(x+length*u, y, z+dz*u+bend*sin(pi*u))
        for j in range(bays+1):
            foot = station(j/bays)
            r = Rig(g, foot)
            r.add((0, -.534*y, 0), (.228, .59*y, .228), '586984', 6, m='log')
            disk(r, .095-y, .456, .315, _SLATE)
            disk(r, -.945, .307, .115, _JADE)
            disk(r, -.907, .308, .047, _GOLD, 3)
            r.add((0, .22, 0), (.113, .384, .113), '52617c', 6, m='log')
            r.add((0, .634, 0), (.095, .159, .095), _GOLD, 3, m='shard')
            if j == bays:
                break
            end = station((j+1)/bays)
            dx, _, depth = end-foot
            width = hypot(dx, depth)
            beam = Rig(g, (foot+end)*.5, Y(-atan2(depth, dx)))
            for offset, height, thick, c, tag in ((0, -.066, .215, '586783', 6),
                                                   (.167, -.167, .042, _BRONZE, 3),
                                                   (.089, .385, .047, '8c775e', 3)):
                beam.span((-width*.5, height, offset), (width*.5, height, offset),
                          thick, c, tag, 'log', 1.035)
            arch = beam.joint((0, -1.31, 0), S(.5*width, 1.122, 1.))
            _band(arch, 1, .138, '617189', 10, 0, pi, 6)
            _band(arch.joint((0, 0, .116)), 1., .026, _BRONZE, 10, 0, pi)
            beam.add((0, -.28, .148), (.142, .251, .106), '9a795e', 3, m='shard')
            for sign in (-1, 1):
                for k in range(2):
                    beam.add((sign*width*(.317+.082*k), -.29-.102*k, .008),
                             (.182, .31+.135*k, .106), '526480', 6, m='shard')
            if j%2 == 0:
                beam.span((0, -.328, 0), (0, -.812, 0), .011, _GOLD, 3, 'log')
                beam.add((0, -.811, 0), (.058, .148, .058), _LIGHT, 7, m='shard')

    # The rear skyline drops towards the centre, leaving a break at sunset.
    for j, (x, z, y, s, h) in enumerate((
            (-20.16, -17.94, 3.59, .76, 3.62), (-15.84, -18.29, 2.77, .53, 3.02),
            (-10.65, -16.94, 3.75, .81, 3.96), (-3.41, -18.18, 2.51, .61, 2.49),
            (3.73, -18.29, 3.51, .79, 3.46), (9.61, -17.11, 2.8, .88, 3.83))):
        perch(x, y, z, 1.56*s, j, True)
        tower(x, y, z, s, h)
        tower(x+(-1)**j*.874*s, y-.26*s, z+.38*s, s*.54, h-.24)
    gallery(-20.25, -12.61, 2.12, 9.73, -2.36, -.41, 4)
    gallery(-10.52, -14.97, 2.72, 8.34, -1.18, -1.21, 3)
    gallery(2.32, -15.29, 2.41, 8.01, 2.95, -.57, 3)
    tower(-10.52, -.23, -14.97, 1.08, 3.61, True)
    tower(-2.18, -.22, -16.15, .767, 3.92)
    tower(2.32, -.31, -15.29, .912, 3.04)

    # The western hall. A domed library with a split gallery and lantern.
    perch(-18.32, 1.44, -9.18, 2.25, 2)
    hall = Rig(g, V(-18.32, 1.44, -9.18))
    for h, radius, half, c in ((0, 1.682, .232, _SLATE), (.145, 1.551, .117, _JADE),
                               (1.439, 1.483, .14, _JADE), (1.52, 1.5, .041, _GOLD)):
        disk(hall, h, radius, half, c, 3 if c == _GOLD else 6)
    hall.add((0, .771, 0), (.948, .714, .948), '323651', 6, m='log')
    for j in range(14):
        panel = hall.joint((0, 0, 0), Y(tau*j/14))
        panel.add((0, .857, 1.182), (.074, .697, .074), '779095', 6, m='log')
        panel.add((.223, .887, .918), (.117, .432, .085), 'f9b270', 7, m='shard')
        panel.add((0, 1.328, 1.182), (.116, .116, .116), _BRONZE, 3, m='gem')
        for d in (-1, 1):
            panel.span((0, 1.058, 1.182), (d*.246, 1.437, 1.121), .046, _JADE, 6, 'log')
    eaves(hall, 1.627, 1.75, .462, 14)
    balustrade(hall, 1.416, .208)
    hall.add((0, 1.818, 0), (1.277, 1.203, 1.277), '316379', 6, m='orb')
    for j in range(10):
        rib = hall.joint((0, 1.818, 0), Y(tau*j/10)@S(1.295, 1.216, 1.295))
        _band(rib, 1., .022, _GOLD, 7, 0, pi/2)
    tower(-18.32, 4.36, -9.18, .638, .374, True)
    tower(-19.84, 1.48, -9.14, .69, 2.773, True)
    bower(-17.26, 1.481, -8.53, .926, 1)
    for j in range(5):
        tendril(hall.joint((-.92+j*.451, -.014, 1.41-.039*(j-2)**2)), .64+.31*sin(j*4), j)

    # Two open courts. Rings are suspended in bronze forks over stone drums.
    for i, (x, y, z, size, lean) in enumerate(_SPHERES):
        base = y-1.54*size
        side = 2*i-1
        perch(x, base, z, 1.455*size, i+3)
        dais = Rig(g, V(x, base, z), S(size))
        disk(dais, .003, 1.221, .227, _JADE)
        disk(dais, .117, 1.126, .114, '89765d', 3)
        disk(dais, .203, .968, .102, '536580')
        disk(dais, .356, .391, .182, _BRONZE, 3)
        balustrade(dais, 1.016, .148)
        tower(x+1.12*side*size, base, z-.334*size, .493*size, 2.523, True)
        bower(x-.766*side*size, base+.046, z+.24*size, size*.694, -side)
        dial = Rig(g, V(x, y, z), Y(lean)@S(size))
        _band(dial, 1.099, .081, _JADE, 20, pi-.094, pi+.188, 6)
        _band(dial.joint((0, 0, .076)), 1.101, .025, _GOLD, 20, pi-.094, pi+.188)
        _band(dial, 1., .045, _BRONZE, 36)
        _band(dial.joint((0, 0, 0), Z(lean)@X(1.234)), .944, .032, _GOLD, 32)
        _band(dial.joint((0, 0, 0), Z(-.52)@Y(1.09)), .879, .026, _BRONZE, 30)
        for j in range(24):
            hour = dial.joint((0, 0, 0), Z(j*tau/24))
            if j%6 == 0:
                hour.add((0, 1.018, 0), (.067, .139, .062), _GOLD, 23, m='shard')
            else:
                hour.add((0, .975, .016), (.021, .067 if j%2 else .089, .023),
                         _GOLD, 3, m='shard')
        for sign in (-1, 1):
            dial.add((sign*1.072, 0, 0), .116, _BRONZE, 3, m='gem')
            dial.add((sign*1.072, 0, .069), .061, _LIGHT, 7, m='gem')
            dial.span((sign*.923, -.037, 0), (sign*1.032, -1.343, 0),
                      .058, _JADE, 6, 'log')
        dial.add((0, 0, 0), .218, 'd78952', 7, m='gem')
        dial.span((-.812, -.411, 0), (.812, .411, 0), .014, _GOLD, 3, 'log')
        for j in range(4):
            vine = dais.joint((-.934+.6*j, .006, .963-.102*(j-1.5)**2))
            if j%2:
                tendril(vine, .545+.181*sin(j+i), j)
            else:
                flower_chain(vine, .362+.043*j, i)

    # Near pockets of colour slide across the stone galleries during the chase.
    for i, (x, y, z, s) in enumerate(_OUTCROPS):
        r = perch(x, y, z, s, i+7, True)
        bower(x+.232*s, y, z, .76*s, (-1)**i)
        tendril(r.joint((-.56, .032, .54)), 1.256, i*.34)
        flower_chain(r.joint((.41, -.041, .645)), .693, i*1.18)
        disk(r, .075, .458, .083, _BRONZE, 3)
        r.add((-.25, .345, 0), (.116, .417, .116), _JADE, 6, m='shard')
        r.add((-.25, .704, 0), (.08, .152, .08), _LIGHT, 7, m='shard')


def drift(g, t, Rig, V, X, Y, Z, S):
    """Only the moving ecliptics, planets, hanging stars and dust need updates."""
    for i, (x, y, z, size, lean) in enumerate(_SPHERES):
        spin = (1-2*i)*t*.252+.6*i
        ring = Rig(g, V(x, y, z), Y(lean)@Z(-.412)@Y(spin)@X(.54)@S(size))
        _band(ring, .723, .026, 'bb8050', 24)
        for j, (r, phase) in enumerate(((.106, 0.), (.068, 2.318), (.044, 4.621))):
            a = t*.421+phase
            planet = ring.joint((.723*cos(a), .723*sin(a), 0))
            planet.add((0, 0, 0), r, ('c17666', '48a59d', 'd7a363')[j], 3, m='gem')
            planet.add((0, 0, 0), (1.5*r, .134*r, 1.5*r), _GOLD, 3, Z(.456), 'gem')
        g.spark(V(x, y, z+.24*size), .594*size, 'ff964e', .31+.061*sin(t+i))
    for i, (x, y, z, size) in enumerate(_OUTCROPS):
        for j in range(2):
            u = t*(1.204+.126*j)+1.431*i+.516*j
            hinge = Rig(g, V(x+size*(.293*j-.193), y-.041*size, z+.687*size),
                        Z(.155*sin(u))@S(size))
            h = 1.231+.289*sin(i*5.13)+.487*j
            hinge.span((0, 0, 0), (0, -h, 0), .012, _BRONZE, 3, 'log')
            hinge.add((0, -.688*h, 0), .046, _GOLD, 3, m='bead')
            star = hinge.joint((0, -h, 0), Y(.514*sin(u*.91))@Z(.153*cos(u)))
            star.add((0, 0, 0), (.105, .211, .086), 'eaa562', 23, m='shard')
            star.add((0, 0, 0), (.064, .16, .061), _LIGHT, 7, Z(pi/2), 'shard')
            star.add((0, 0, .031), .053, 'ffe6a8', 7, m='bead')
            g.spark(star.world((0, 0, .097)), .238*size, 'ffc066', .51, 1)
    for j in range(66):
        u = (j*.618034+t*(.035+.009*(j%4)))%1
        a = 2.4*j+.49*t
        p = V(-21.36+32.47*((j*.3821)%1)+.267*sin(a), .164+5.43*u,
              -6.78-5.7*((j*.7393)%1)+.281*cos(a))
        g.spark(p, .075+.024*(j%4), 'efb9f1' if j%5==0 else 'ffd99c',
                (.27+.21*cos(a*1.78))*sin(pi*u)**2, 1 if j%11==0 else 0)
