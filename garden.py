"""Floating springs and flowers behind the Starfruit chase. World Y is up."""
from math import cos, sin, pi, tau


# Centre of each pool at its water line, radius, direction of the flowering spur.
_SPRINGS = (
    (-3.12, 2.44, -4.02, 1.02, -1),
    ( 5.48, 3.08, -4.27, 1.23,  1),
    (12.51, 2.28, -3.92,  .89, -1),
    (20.21, 2.87, -4.17, 1.15,  1),
)
_DRIFTERS = (
    (-1.78, 3.31, -4.66, .39),
    ( 3.73, 2.15, -4.02, .34),
    ( 7.22, 3.54, -4.16, .49),
    (11.14, 3.18, -4.54, .37),
    (18.72, 2.43, -4.83, .42),
)
_MOSS = ('378664', '47a377', '7db95f', '409b7c')
_ROCK = ('414262', '3d5068', '365768', '57516d', '47677a')
_PETAL = (('be395c', 'e75966', 'ff9b76'), ('a34172', 'dc6283', 'ffada0'),
          ('d65d48', 'f48355', 'ffc880'))


def scenery(g, Rig, V, X, Y, Z, S):
    """Add to the static scene once, after the wooded lake shore."""
    def bloom(root, colour, count):
        # +Z faces the viewer; slightly curled outer and inner whorls.
        dark, mid, light = _PETAL[colour]
        for j in range(count):
            a = tau*j/count
            r = root.joint((0, 0, 0), Z(a))
            r.add((0, .46, -.08), (.41, .58+.06*sin(j*9), .48),
                  dark if j%3 == 1 else mid, 9, X(-.28+.08*cos(3*j)), 'leaf')
            r = root.joint((0, 0, 0), Z(a+pi/count))
            r.add((0, .37, .083), (.265, .4, .42), light, 9, X(.33), 'leaf')
            r.span((0, .07, .12), (0, .26, .39), .019, 'eeb061', 6, 'bead', 1.15)
            r.add((0, .26, .39), (.054, .069, .061), 'ffcf63', 7, m='bead')
        root.add((0, 0, .16), (.222, .222, .146), 'f79746', 6, m='gem')
        root.add((0, 0, .245), (.129, .129, .121), 'ffdb6e', 7, m='bead')

    def blade(r, foot, rot, length, width, colour):
        # Pin the proximal tip of the arched leaf to its stem.
        r.add(V(*foot) + rot@V(0, length, -.31*width),
              (width, length, width), colour, 5, rot, 'leaf')

    def vine(r, x, y, z, length, phase):
        tip = V(x, y, z)
        for j in range(5):
            u = (j+1)/5
            p = V(x+.076*(sin(u*4.8+phase)-sin(phase)), y-length*u, z+.054*sin(u*pi))
            r.span(tip, p, .0165, '4d8565', 6, 'bead', 1.22)
            blade(r, p, Z((-1)**j*2.36), .119-.049*u, .074-.028*u, _MOSS[(j+1)%4])
            tip = p
        r.add(tip, (.045, .078, .045), 'ff9766', 7, m='bead')

    for i, (x, y, z, scale, side) in enumerate(_SPRINGS):
        r = Rig(g, V(x, y, z), S(scale))
        # Split basalt columns taper underneath the broader mossy shelf.
        r.add((0, -.49, 0), (.8, .74, .63), '393e5b', 6, Z(.13*side), 'shard')
        for j in range(10):
            a = tau*j/10+.18*i
            length = .42+.28*(.5+.5*sin(j*4.15+i))
            rock = r.joint((.59*sin(a), -.18, .39*cos(a)), Y(a)@X(.22))
            rock.add((0, -.64*length, 0), (.29, length, .284), _ROCK[j%5], 6,
                     Z(.08*cos(j)), 'shard')
            rock.add((0, -.047, .025), (.35, .243, .28), _ROCK[(j+3)%5], 6,
                     Z(.26*sin(a)), 'stone')
            rock.add((0, .075, .015), (.346, .167, .289), _MOSS[j%4], 6,
                     Z(.23*sin(a)), 'stone')
        r.add((0, -.09, -.028), (1.01, .22, .788), '256a64', 6, m='stone')
        r.add((0, .003, .016), (.702, .063, .579), '5cc4c6', 7, m='gem')
        r.add((0, .012, .504), (.302, .079, .32), '7ed8d7', 7, m='gem')
        # Leave a gap in the garden at the near edge for the spillway.
        for j in range(13):
            a = .55+(tau-1.1)*j/12
            sprig = r.joint((.794*sin(a), .031, .549*cos(a)), Y(a))
            blade(sprig, (0, 0, 0), X(.56)@Z(.34), .185+.069*sin(3*j+i),
                  .092, _MOSS[(j+2)%4])
            blade(sprig, (0, 0, 0), X(.93)@Z(-.77), .151, .071, '91c862')
            if j%3 == 1:
                sprig.add((.073, .158, .075), (.079, .092, .078), 'ee7769', 9, m='bead')
        vine(r, -.566, .058, .565, .96+.105*i, i)
        vine(r,  .696, .033, .49, .773+.19*sin(i), i+4)
        twig = r.joint((.514*side, .058, -.17), Z(-side*.42))
        twig.span((0, 0, 0), (0, .554, 0), .04, '358a6e', 6, 'log')
        bloom(twig.joint((0, .545, 0), Y(-side*.42)@X(-.44)@S(.385)), i%3, 5)

    # Outward-leaning flowers leave an open corridor above each lead character.
    flowers = (
        (-4.91, -3.72, 2.07, .63,  .21, 2), ( 2.04, -3.93, 2.89, .78,  .52, 1),
        ( 3.17, -3.65, 1.69, .43, -.24, 0), ( 7.56, -4.13, 2.13, .67,  .43, 0),
        ( 8.88, -5.03, 3.19, .57, -.29, 2), (14.05, -3.98, 2.91, .74, -.25, 1),
        (18.13, -4.05, 3.25, .59,  .23, 2), (21.94, -3.64, 2.04, .71, -.39, 0),
    )
    for i, (x, z, h, radius, lean, colour) in enumerate(flowers):
        plant = Rig(g, V(x, .21, z))
        base = V(0, 0, 0)
        for j in range(5):
            f = (j+1)*.2
            top = V(lean*(f-.53*sin(pi*f)), h*f, .163*sin(pi*f))
            plant.span(base, top, .061-.026*f, '37806b', 6, 'log', 1.095)
            if j<4:
                rot = Y(.52*sin(2*j+i))@Z((-1)**(i+j)*(.935+.18*sin(i+j)))
                blade(plant, top, rot, .49-.2*f, .207-.072*f, _MOSS[(j+i)%4])
            base = top
        orient = Y(.48*cos(i*5))@X(-.57+.22*sin(i*2))@Z(i*2.1)
        bloom(plant.joint(top, orient@S(radius)), colour, 6)

    # Arched fronds in silhouette. Branches grow in opposite directions.
    for i, (x, z, height, sign) in enumerate((
            (-1.9, -4.96, 1.56, -1), (3.79, -4.58, 1.32, 1),
            (6.97, -3.74, 1.64, -1), (10.48, -4.22, 1.55, 1),
            (14.89, -4.55, 1.76, -1), (18.7, -3.87, 1.63, 1))):
        fern = Rig(g, V(x, .38, z), Y(.36*cos(i*5))@S(height))
        p = V(0, 0, 0)
        for j in range(8):
            a = (j+1)*.237
            q = V(sign*.72*(1-cos(a)), sin(a), .136*sin(1.2*a))
            fern.span(p, q, .021-.0016*j, '498867', 6, 'log', 1.112)
            for d in (-1, 1):
                rot = Z(-sign*a)@Y(.43*d)@Z(d*.854)
                blade(fern, q, rot, .148-.011*j, .049-.0031*j,
                      ('51ae87', '7ec67c')[(j+i)%2])
            p = q


def cascades(g, t, Rig, V, X, Y, Z, S):
    """Add the moving layer after character animation and before uploading g."""
    for i, (x, y, z, scale, side) in enumerate(_SPRINGS):
        # Three narrow curtains at staggered depths. Unit log local Y runs
        # bottom to top. Their upper edges stay pinned as the heels wander.
        lip = z+.74*scale
        foot = lip+.253
        for j, (offset, width, depth) in enumerate(((0, .194, 0), (-.188, .061, .044),
                                                    (.199, .048, -.044))):
            u = t*2.19+i*1.7+j*2.42
            top = V(x+offset*scale, y+.044*scale, lip+depth)
            low = V(top[0]+.061*sin(u)+offset*.213, -.024, foot+depth+.046*cos(u))
            # Shear rather than rotate so the top and bottom remain level.
            frame = S(1.)
            frame[:, 1] = (top-low)*.5
            g.geom('log', (top+low)*.5, (width*scale*(1+.045*sin(u)), 1., .067),
                   ('49b9ce', '9adfe1', '6ecece')[j], 17, frame)
            g.geom('bead', top-V(0, .029, .038), (width*scale, .064, .113), '93ded8', 7)
        for j in range(6):
            a = j*2.4+i
            p = V(x+.284*scale*cos(a), .057+.017*sin(5*t+a), foot+.119*sin(a))
            g.geom('bead', p, (.165*scale, .076+.024*cos(t*6+j), .132),
                   '86d2cf' if j%2 else 'b4ebe4', 7)
        for j in range(41):
            a = i*4.13+j*2.4
            u = (t*(.49+.055*(j%4))+.618034*j+i*.29)%1.
            fade = sin(pi*u)
            if j<10:
                p = V(x+scale*(.29+.26*u)*cos(a), .12+.47*u, foot+.126*sin(a))
                g.spark(p, .25+.26*u, 'b0e8eb', .136*fade)
            elif j<27:
                u = (u*3)%1.
                p = V(x+(.177+.457*u)*cos(a), .063+(.83+.51*sin(a))*u*(1-u),
                      foot+.15*sin(a))
                g.spark(p, .046, 'c5faff', .83*sin(pi*u), 2, .42*cos(a), .628)
            else:
                h = u*(.54+.46*u)
                p = V(x+.18*scale*cos(a), y*(1-h), lip+.253*h+.107)
                g.spark(p, .076+h*.079, 'd2fbff', .64*fade, 3, pi*.5, .97)

    for i, (x, y, z, scale) in enumerate(_DRIFTERS):
        phase = .69*t+i*4.2
        p = V(x+.142*cos(phase), y+.107*sin(phase*1.17), z+.086*sin(phase))
        island = Rig(g, p, Z(.083*cos(phase))@Y(.305*sin(phase))@S(scale))
        island.add((0, -.456, 0), (.784, .957, .659), _ROCK[i], 6, m='shard')
        island.add((0, -.189, 0), (1, .38, .714), _ROCK[(i+2)%5], 6, m='stone')
        island.add((0, .017, 0), (.962, .28, .739), '56a977', 6, m='stone')
        for j in range(5):
            a = j*2.4+i
            sprig = island.joint((.5*sin(a), .157, .34*cos(a)), Y(a))
            sprig.add((0, .241, .134), (.146, .347, .109), _MOSS[j%4], 5,
                      X(.676+.426*sin(a)), 'leaf')
            sprig.add((.026, .212, .051), .093, 'ffae66', 7, m='bead')
        for j in range(3):
            island.add((.58*cos(j*2.4), -1.36-.39*j+.11*sin(j+phase), .29*sin(j*2.4)),
                       (.183-.036*j, .267-.05*j, .163-.023*j), _ROCK[j], 6,
                       Z(j+.12*phase), 'shard')
