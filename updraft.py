"""Geyser, airborne tumble and recovery over the observatory.

The public API takes original story keys. Local splines use screen_time
before the final playback retime, so the actor and the spray stay in phase.
"""
import sys
from math import atan2, cos, exp, pi, sin

import numpy as np


def _engine():
    # The renderer may be either an imported module or the running script.
    main = sys.modules['__main__']
    if hasattr(main, 'tidal_seal') and hasattr(main, 'jelly'):
        return main
    import slime
    return slime


def _curve(keys):
    """Cubic Hermite with monotone tangents; stop at local extrema."""
    xs = np.array([row[0] for row in keys])
    p = np.array([row[1:] for row in keys], dtype=float)
    h = np.diff(xs)
    vel = np.diff(p, axis=0)/h[:, None]
    tangent = np.zeros_like(p)
    a, b = vel[:-1], vel[1:]
    np.divide(2*a*b, a+b, out=tangent[1:-1], where=a*b>0)

    def sample(s):
        if s <= xs[0]:
            return p[0].copy()
        if s >= xs[-1]:
            return p[-1].copy()
        j = xs.searchsorted(s)-1
        f = (s-xs[j])/h[j]
        k = f*f*(3.-2.*f)
        return (p[j]*(1-k)+p[j+1]*k +
                f*(1-f)*h[j]*((1-f)*tangent[j]-f*tangent[j+1]))
    return sample


# The water impulse is predominantly vertical. Only after clearing the spray
# does the current carry the duellist over the two ledges. The last velocity
# is zero at the precise hover point shared with the meteor shot.
_flight = _curve([
    (6.22,   .203, 1.508982, .0),
    (6.257,  .201, 1.551, -.004),
    (6.342,  .144, 3.577, -.106),
    (6.495, -.296, 6.359, -.293),
    (6.701,-1.769, 8.945, -.528),
    (7.035,-5.951,11.514, -.741),
    (7.404,-10.47,12.437, -.419),
    (7.871,-15.25,11.953,  .176),
    # First burn at 7.54 playback. Speed drops but the seal cannot hold.
    (8.024,-16.65,11.645,  .291),
    (8.204,-17.93,11.264,  .394),
    (8.422,-18.975,10.994, .416),
    (8.559,-19.47,10.844, .395),
    # Slip past the mark, arrest at 8.28, rebound into a stable hover.
    (8.753,-20.418,10.541, .287),
    (8.932,-20.951,10.343, .164),
    (9.042,-21.025,10.311, .098),
    (9.203,-20.747,10.269, .031),
    (9.413,-19.909,10.237, .012),
    (9.565,-19.663,10.213, .003),
    (9.730,-19.60,10.200,  .0)])

# Yaw, pitch, unwrapped roll, vertical scale. Squash precedes the impulse,
# then a tight tumble, a second broader rotation and a damped counter-roll.
_motion = _curve([
    (6.22,.78,-.183,-.091,.673),
    (6.27,.78,-.285,-.132,.648),
    (6.39,.674,-.328,.026,1.351),
    (6.55,.512,-.076,.918,1.163),
    (6.87,.124,.215,3.362,.945),
    (7.26,-.431,.028,6.429,1.091),
    (7.52,-.303,-.239,8.401,1.155),
    (7.799,.179,.144,11.278,1.031),
    (7.949,.299,.119,12.321,.834),
    (8.026,.131,.097,12.758,.799),
    (8.151,-.067,-.083,12.967,1.222),
    (8.283,.014,-.063,12.829,1.091),
    (8.441,.071,-.022,12.874,1.173),
    (8.567,.283,-.118,12.378,.873),
    (8.660,.379,-.217,12.206,.764),
    (8.755,.124,-.071,12.654,.961),
    (8.860,.021,.028,12.994,1.317),
    (8.978,.035,-.046,12.874,1.184),
    (9.063,.033,.017,12.986,1.256),
    (9.226,.183,-.069,12.712,1.133),
    (9.401,.415,.092,12.327,.814),
    (9.545,.305,-.047,12.647,1.093),
    (9.649,.387,.012,12.541,.977),
    (9.73,.363,0,4*pi,1.)])


def red_path(t):
    """World-space centre of the red jelly, including the pre-hit hop."""
    d = _engine()
    s = d.screen_time(t)
    if s >= 6.22:
        return d.V(*_flight(s))
    hop = d.smooth(5.84, 6.97, t)
    stretch = 1.+.13*d.window(t,5.82,6.34,6.61,6.94)-.327*d.smooth(6.158,6.22,s)
    return d.V(-2.24+2.443*hop, .734*stretch+.98*4*hop*(1-hop)+1.015*hop,
               -.57*sin(pi*hop))


def _shock(g,d,t,age):
    """Two annular pressure fronts, a fractured crown and ballistic spray."""
    if not 0.<age<1.446:
        return
    V, origin = d.V, d.POOL
    decay = d.smooth(1.42,.62,age)
    g.flash = max(g.flash,.332*d.window(age,0.,.026,.052,.162))
    for j,lag in enumerate((0.,.084)):
        u=age-lag
        if not 0.<u<.695:
            continue
        k=d.window(u,0.,.046,.241,.69)
        radius=.58+11.4*u-4.2*u*u
        centre=origin+V(0,.145+u*(3.13-4.41*u),0)
        g.ripple(origin,u,1.32-.41*j)
        for n in range(76):
            a=2*pi*n/76
            bend=.067*sin(a*8+u*8)
            q=centre+V(cos(a)*radius,bend,sin(a)*radius)
            g.spark(q,.065+.051*k,d.MOON if j else 'fbffff',k,3,-a,2.25)
        if k>.005:
            g.geom('crown',origin,V(radius,.662*k*(1-.41*j),radius),
                   '79eeff' if j else '2cb7ff',63,d.Y(-2*u))
            d.ring(g,centre,.918*radius,'e5ffff',d.X(pi/2))
    # Split the curling front into distinct fans of beads as it expands.
    for j in range(19):
        a=2.39996*j-.411
        u=age-.025-.093*(j*.3159%1)
        if not 0.<u<.75:
            continue
        power=d.window(u,0.,.065,.31,.749)
        v=8.2+3.6*(j*.647%1)
        h=6.37+4.8*(j*.357%1)
        for n in range(8):
            arc=a+.086*sin(n*2.3999+j)
            r=.879+v*u*(1.-.058*n)
            height=.15+u*(h-.426*n-12.1*u)
            if height<0.:continue
            q=origin+V(cos(arc)*r,height,sin(arc)*r)
            w=power*(.074-.0054*n)
            g.geom('drop',q,V(.54,1.971,.54)*w,'a7efff',44,
                   d.fit(V(v*cos(arc),h-.426*n-24.2*u,v*sin(arc))))
            g.spark(q,w*1.53,'efffff',power*.766)
    # Thin radial jets split at the apex into a slower, heavier sheet and
    # a cloud of small, fast drops. Exclude the centre of the rising face.
    for j in range(21):
        a=2.39996*j
        u=age-.103*((j*.811)%1)
        if not 0.<u<.732:
            continue
        gain=d.window(u,0.,.068,.35,.73)
        speed=4.9+4.5*(j*.413%1)
        vertical=6.01+6.92*(j*.676%1)
        if sin(a)>.19:
            vertical*=.59
        pts=[]
        for h in range(8):
            k=u*(1.-h*.089)
            r=.558+speed*k
            phi=a+.186*k
            pts.append(origin+V(r*cos(phi)-.79*k*k,.29+k*(vertical-10.1*k),r*sin(phi)))
        if pts[0][1]>.14:
            d.streak(g,t,pts,.078*gain,'41bdfa' if j%3 else 'afffff',d.MOON,True)
            g.geom('drop',pts[0],V(.071,.18,.071)*gain,'53d9ff',44,d.fit(pts[0]-pts[1]))
    for j in range(537):
        birth=.354*(j*.371%1)**2
        u=age-birth
        if u<0.:
            continue
        a=j*2.399963
        speed=2.54+8.613*(j*.5813%1)
        fall=6.6+10.19*(j*.7139%1)
        if sin(a)>.43 and abs(cos(a))<.51:
            fall*=.51
        p=origin+V(.637*cos(a),.17+birth*(10.2 if j%4 else 2.),.637*sin(a))
        v=V(speed*cos(a)-1.3,fall,speed*sin(a))
        w=.019+.053*(j*.2167%1)**2
        g.launch(p,v,u,w,('2bafff',d.CYAN,d.MOON,'eeffff')[j%4],1.17*decay,4)
        if not j%5:
            q=p+v*((1-exp(-.84*u))/.84)-V(0,5.54*u*u,0)
            if q[1]>.075:
                g.geom('drop',q,V(.88,2.48,.88)*w*decay,'52deff',44,
                       d.fit(v-V(0,11.08*u,0)))


def _isles(g,d,t,s):
    """Raised ledges close enough for their canopies to catch the wake."""
    V=d.V
    for k,(x,h,z,scale,passing) in enumerate(((-6.31,8.61,1.18,1.21,7.07),
                                             (-14.08,9.01,.116,1.03,7.741))):
        o=V(x,h,z)
        g.geom('stone',o-V(0,1.17,0)*scale,V(1.53,1.29,1.22)*scale,'5c506f',6,d.Y(.43+k))
        g.geom('stone',o-V(0,.24,0)*scale,V(1.67,.326,1.353)*scale,'456667',6,d.Y(.41+k))
        for j in range(19):
            angle=2.4*j
            r=.56+.44*sin(2.76*j)**2
            p=o+V(1.26*cos(angle),-.16,.948*sin(angle))*scale
            g.geom('stone',p-V(0,.643*r,0)*scale,V(.469,1.151*r,.41)*scale,
                   ('80637d','705774','635770')[j%3],6,d.Y(angle)@d.Z(.21*cos(angle)))
            g.geom('stone',p,V(.525,.234,.428)*scale,'93ae78' if j%4 else '42796c',6,d.Y(angle))
            if j%6==0:
                # Hanging crystalline spurs mark the low edge of each isle.
                g.geom('shard',p-V(0,1.604*r,0)*scale,V(.123,.606,.143)*scale,'6bd2d9',8,d.Z(.141))
                g.spark(p-V(0,1.93*r,0)*scale,.184,d.CYAN,.61)
            for n in range(4):
                a=angle+n*1.86
                age=max(0.,s-passing+.131-.134*(1.+cos(a))+.048*sin(j))
                q=p+V(.197*cos(a),.149,.186*sin(a))*scale
                if n:
                    q+=V(-3.16-1.741*sin(a),2.987+2.6*cos(angle*3+n),1.47*sin(a))*age
                    q-=V(0,4.85*age**2,0)
                if q[1]>.05:
                    g.geom('leaf',q,V(.078,.176,.079)*scale,
                           ('71bc83','ffe495','fcb2ae')[j%3],5,d.Z(a+age*9)@d.Y(angle+age*11))
        # The paired small stone gates read in silhouette as the camera banks.
        for side in (-1,1):
            base=o+V(side*.57,0,-.34)*scale
            g.geom('stone',base+V(0,.301,0)*scale,V(.145,.562,.15)*scale,'94829b',6)
            g.geom('gem',base+V(0,.774,0)*scale,V(.184,.058,.187)*scale,d.GOLD,3)
            g.geom('shard',base+V(0,1.041,0)*scale,V(.088,.202,.096)*scale,d.MOON,8)
            g.spark(base+V(0,1.058,0)*scale,.231,d.GOLD,.93,1)


def _slipstream(g,d,t,s,pos):
    """Water sheds from earlier positions while the dry wake grows longer."""
    V=d.V
    gain=d.window(s,6.337,6.665,8.194,8.827)
    if gain<=0.:
        return
    along=d.unit(_flight(s+.013)-_flight(s-.013))
    across=d.unit(V(-along[1],along[0],0))
    reach=min(.667,s-6.245)
    samples=[_flight(s-reach*j/16) for j in range(17)]
    wet=d.smooth(7.857,6.766,s)
    for side in (-1,1):
        for lane in range(3):
            pts=[]
            for n,q in enumerate(samples):
                f=n/16
                phase=7.8*s-5.6*f+lane*1.73
                bend=.622+.223*lane+(.124+.42*f)*sin(phase)
                offset=across*(side*bend)+V(0,-f*f*.67*wet,.47*cos(phase)-.31)
                pts.append(q+offset-along*.381)
            width=(.033 if lane else .061)*gain*(.63+.44*wet)
            dry=d.smooth(7.318,8.008,s)
            blue=d.rgb(('51bff7','a8efff','f5fbff')[lane])
            hot=d.rgb(('ffae56','fff6bd','fff9ef')[lane])
            hue=''.join('%02x'%round(255*d.blend(a,b,dry)) for a,b in zip(blue,hot))
            if width>.003:
                d.streak(g,t,pts,width,hue,d.MOON,lane==0 and wet>.273)
    # Ship long ribbons of air past the camera, leaving the face unobstructed.
    for j in range(64):
        u=(.371*j+s*(.753+.09*(j%4)))%1
        side=1 if j%2 else -1
        q=pos+along*(7.-15.*u)+across*(side*(1.396+2.52*(j*.782%1)))
        q+=V(0,0,-2.69+4.464*(j*.1981%1))
        k=gain*sin(pi*u)
        g.spark(q,.017+.027*(j*.561%1),'b7f5ff',.78*k,3,atan2(along[1],along[0]),14.1)
        if j%5==0 and k>.18:
            d.line(g,q,q+along*(.72+1.57*(j*.347%1)),.0091*k,'aaf6ff',7,'fine')


def _effort(d,u):
    """Two distinct burns in playback seconds. The first one sputters out."""
    return (d.window(u,7.514,7.581,7.805,7.93),
            d.window(u,8.037,8.104,8.321,8.517))


def _brake(g,d,u,pos,first,second):
    """A forward-facing brake sigil channels thrust away from the face."""
    V=d.V
    thrust=first+second
    charge=d.window(u,7.424,7.54,7.785,7.949)
    surge=d.window(u,7.946,8.081,8.356,8.539)
    if charge+surge<.001 and not 8.28<u<8.639:
        return
    # The small initial sigil buckles, then locks inside a counter-rotating ring.
    slope=.314+.047*sin(19*u)+.042*second
    origin=pos+V(-1.304-.17*surge,-.217,.031)
    rim=d.Z(slope)@d.Y(1.205)
    size=.739*charge+1.087*surge
    d.seal(g,4.71*u,origin,size,True,rim,8)
    if surge>.025:
        collar=origin+V(.258,.041,0)
        d.ring(g,collar,.756*surge,d.GOLD,rim)
        for j in range(8):
            a=j*pi/4-4.42*u
            q=rim@V(cos(a),sin(a),0)*surge
            d.line(g,collar+.756*q,origin+.699*q,.018*surge,'ffd157')
            g.spark(collar+.756*q,.133*surge,'ffd792',.87*surge,1,a)
    if thrust>.003:
        # Feed only from the leading edge. A hot core and petals of cooler
        # flame expand downstream, always on the left of the moving character.
        for side in (-1,1):
            root=pos+V(-.692,.038+.222*side,-.093)
            tip=origin+V(.031,.173*side,0)
            curve=[d.blend(root,tip,q)+V(0,.17*side*sin(pi*q),0)
                   for q in (0.,.25,.5,.75,1.)]
            d.streak(g,u,curve,.074*thrust,'ff7e18','fff29e')
        length=(2.816*first+3.677*second)*(1.+.084*sin(46*u))
        radius=(.498*first+.702*second)*(1.+.064*sin(71*u))
        axis=V(-1.,-slope,-.048)
        for j in range(14):
            a=2.4*j+u*4.88
            wave=sin(26*u+j)
            spread=V(-slope*cos(a),cos(a),.345*sin(a))*radius
            stem=origin+spread*.347
            tongue=axis*(length*(.526+.281*wave))+(1.12+.312*wave)*spread
            width=radius*(.33+.058*(j%3))
            size=V(width,np.linalg.norm(tongue)*.548,width)
            hue=('ed2d1b','ff6218','ff9615')[j%3]
            g.geom('drop',stem+tongue*.493,size,hue,7,d.fit(tongue))
        for j,(depth,width,reach,c) in enumerate(((.29,.916,.98,'ff5214'),
              (.667,.633,.89,'ffae13'),(.906,.434,.694,'fff1a9'))):
            plume=axis*(length*reach)+V(0,.087*thrust*sin(28*u+j),0)
            w=radius*width
            g.geom('drop',origin+.472*plume+V(0,0,depth*radius),
                   V(w,np.linalg.norm(plume)*.537,w),c,7,d.fit(plume))
        g.spark(origin,.802*thrust,'ffaf44',1.51*thrust)
        g.spark(origin,.43*thrust,'fff6c1',1.1*thrust,1,slope)
        for j in range(69):
            q=(u*(2.43+.43*(j%4))+.3719*j)%1
            a=j*2.398
            bend=.916*q+.521
            p=origin+axis*(4.54*q)+V(0,bend*sin(a),bend*cos(a))*radius*1.62
            g.spark(p,.037+.061*(1-q),d.GOLD if j%3 else 'ff7141',
                    thrust*(1.-q),3,slope-.34*sin(a),4.69)
            if j%2==0:
                w=radius*(.055+.026*sin(j))*(1-q)
                g.geom('drop',p,V(w,w*4.72,w),'ff9e21',7,d.fit(axis+V(0,.25*sin(a),0)))
    # Armature stays with the caster. Pressure rings and hot fragments
    # propagate in world space, marking the instant of reversal.
    for event in (7.54,8.07,8.28):
        age=u-event
        if not 0.<age<.359:
            continue
        o=_flight(d.track_time(event))+V(-1.43-4.8*age,-.22-1.31*age,0)
        r=.47+4.77*age
        power=d.window(age,0,.044,.121,.359)
        for j in range(56):
            a=j*pi/28
            q=o+rim@V(cos(a),sin(a),0)*r
            g.spark(q,.073,'ffe198',power*.78,3,slope,1.74)


def _grit(d,body,t,u):
    """Clenched teeth and a bead of sweat follow the deformed gel surface."""
    hold=d.window(u,7.997,8.054,8.309,8.406)
    if hold>.015:
        y=-.197
        f=(.5+.5*y)**1.7
        wobble=sin(6.45*t+y*4.+40)*f
        jaw=body.joint((.046*wobble,y+.037*sin(6*t)*f,1.032+.029*wobble))
        jaw.add(d.O,(.157*hold,.059,.022),'411435',1)
        jaw.add((0,.003,.016),(.132*hold,.038,.014),'fff9df',1)
        jaw.add((0,.001,.029),(.115*hold,.006,.004),'8e4154',1)
    if 8.048<u<8.335:
        # Little furrows turn the closed eyelid into a tight squeeze.
        pressure=d.window(u,8.048,8.103,8.284,8.335)
        for side in (-1,1):
            a=body.joint((side*.466,.035,.906),d.Y(.469*side))
            a.span((0.,0.,0.),(.087*side,.073,-.008),.014*pressure,'421432')
            a.span((.026*side,-.035,0.),(.113*side,-.022,-.004),.011*pressure,'421432')
    for side,lag in ((1,0.),(-1,.13)):
        phase=d.smooth(7.752+lag,8.349+lag,u)
        scale=d.window(u,7.723+lag,7.857+lag,8.212+lag,8.408+lag)
        if scale>.025:
            y=.268-.411*phase
            drop=body.joint((side*(.584+.127*phase),y,.708+.069*phase),d.Z(-side*.287))
            drop.add(d.O,d.V(.047,.094,.05)*scale,'8ce5ff',8,m='drop')
            drop.add((0,-.022*scale,.048*scale),.014*scale,'fffce7',7)


def _camera(d,s,p):
    V=d.V
    if s<6.242:
        pull=d.smooth(5.596,5.914,s)
        tilt=d.smooth(5.992,6.242,s)
        at=V(1.352+.398*pull,1.548-.824*pull+.496*tilt,0)
        eye=at+V(-.531+.546*pull,6.39+2.271*pull-4.138*tilt,6.793-1.271*pull+3.06*tilt)
        return eye,at,40.46,-.019+.026*pull
    shake=d.window(s,6.242,6.274,6.313,6.519)
    lift=d.smooth(6.242,6.783,s)
    catch=d.smooth(6.525,7.105,s)
    pan=d.smooth(6.915,8.691,s)
    u=d.output_time(s)
    first,second=_effort(d,u)
    close=d.smooth(7.128,7.619,u)
    settle=d.smooth(8.361,8.78,u)
    # Roll up with the geyser, then sweep across the two ledges, keeping
    # enough sky on the leading side for the second tumble.
    lead=V(-.88+.838*pan,-1.188+.642*pan,0)
    rise=V(1.75,1.22,0)+.653*(p-_flight(6.242))
    at=d.blend(rise,p+lead,catch)+V(.091*cos(99*s),.123*sin(107*s),0)*shake
    distance=d.blend(V(.015-1.492*lift,4.523-5.17*lift,8.582+6.872*lift),
                     V(-3.812+8.218*pan,1.187+2.49*sin(pi*pan),11.094-1.611*pan),catch)
    drift=d.smooth(7.559,8.268,u)
    bounce=d.window(u,8.241,8.456,8.567,8.718)
    jolt=(d.window(u,7.535,7.569,7.608,7.733)+
          d.window(u,8.064,8.094,8.134,8.285))
    shake=V(.032*cos(79*u),.049*sin(92*u),0)*jolt
    # Let her slide left through the frame even as the camera follows.
    at=d.blend(at,p+V(-1.252+.625*drift-.419*bounce,.043,0)+shake,close)
    distance=d.blend(distance,V(1.614-.773*drift,.29-.58*drift,5.522-.88*drift+.42*second),close)
    at=d.blend(at,p+V(.22,-.136,0),settle)
    distance=d.blend(distance,V(2.312,-.7,5.92),settle)
    lens=d.blend(40.46+3.858*lift,39.5-3.5*close,catch)
    bank=d.blend(.007-.117*lift,-.116+.245*pan,catch)
    bank=d.blend(bank,.041-.122*first-.171*second+.078*bounce,close)*(1.-settle)
    return at+distance,at,lens,bank


def skirmish(g,t):
    d=_engine()
    s=d.screen_time(t)
    p=red_path(t)
    if s<=6.22:
        leap=d.window(t,5.82,6.34,6.61,6.94)
        hit=d.smooth(6.158,6.22,s)
        yaw,tilt,roll=.78,.234*leap-.183*hit,-.091+.119*leap
        stretch=1.+.13*leap-.327*hit
    else:
        yaw,tilt,roll,stretch=_motion(s)
        roll-=4*pi
    impact=d.window(s,6.175,6.22,6.345,6.54)
    u=d.output_time(s)
    first,second=_effort(d,u)
    brace=d.smooth(7.236,7.486,u)
    gasp=d.window(u,7.789,7.916,7.977,8.052)
    grit=d.window(u,7.973,8.049,8.304,8.419)
    recover=d.smooth(8.343,8.693,u)
    strain=first+second
    roll+=.025*strain*sin(107*u)
    stretch+=.029*strain*sin(84*u)
    eyes=max(.99*impact,d.blink(s,7.315),.675*first,grit)
    mood=(eyes,d.blend(.78+.209*brace-.983*gasp,.21,recover),
          d.blend(.598+.238*impact-.41*brace+.389*first+.932*gasp-.144*grit,.117,recover),
          .94-.89*brace)
    gaze=(d.blend(.129-.371*brace,.198,recover),
          .093-.204*d.window(s,5.914,6.168,6.615,7.227)-.275*gasp,
          d.blend(1.-.451*impact-.37*brace-.22*gasp,.74,recover),0.)
    actor=d.jelly(g,t,0,p,yaw,tilt,roll,stretch,1.,mood,gaze,
                  .43+.58*strain-.254*gasp,impact+.72*strain)
    _grit(d,actor,t,u)
    if t<8.2:
        duck=d.window(t,5.784,6.066,6.28,6.626)
        crack=d.window(t,6.903,7.04,7.106,7.32)
        d.body(g,t,1,d.caster_x(t),.28*crack,0.,-1.01+.437*duck,-.106*crack,-.076+.204*crack,
               1.-.616*duck+.148*crack,1.,(max(d.blink(t,5.166),.97*duck),.72,.081+.38*crack,.4),
               (-.143,.041,.92,.0),.264+.659*crack,duck)
    if 6.16<t<8.063:
        d.fountain(g,t)
    _shock(g,d,t,s-6.22)
    if s>6.34:
        _isles(g,d,t,s)
        _slipstream(g,d,t,s,p)
        _brake(g,d,u,p,first,second)
    return _camera(d,s,p)
