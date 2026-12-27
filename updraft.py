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
    (8.330,-18.74,11.014,  .308),
    (8.609,-19.39,10.493,  .176),
    (8.950,-19.55,10.303,  .083),
    (9.403,-19.59,10.217,  .016),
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
    (7.52,-.303,-.239,7.861,1.155),
    (7.95,.283,.219,10.891,1.034),
    (8.268,.598,-.118,12.218,.921),
    (8.446,.635,-.277,12.838,.769),
    (8.686,.491,.042,12.491,1.128),
    (8.981,.309,-.046,12.608,.957),
    (9.337,.384,.025,12.553,1.018),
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


def _brake(g,d,t,s,pos):
    """Two short forward jets kill lateral velocity and carry loose sparks."""
    V=d.V
    force=d.window(s,8.075,8.387,8.544,9.182)
    if force<.001:
        return
    for side in (-1,1):
        root=pos+V(-.482,-.247,side*.626)
        for n in range(3):
            arc=[]
            for j in range(16):
                u=j/15.
                a=12*s-8*u+1.22*n
                arc.append(root+V(-3.154*u,-.36*u-1.052*u*u+.19*u*sin(a),
                                 side*(.627*u+.435*u*cos(a)))*force)
            d.streak(g,t,arc,.128*force/(1+n*.73),('f94c31','ff9a21','fffbb5')[n],d.GOLD)
        g.spark(root,.468*force,'ff9d35',1.18*force)
        for j in range(42):
            u=(s*2.356+.3719*j)%1
            a=j*2.398
            q=root+V(-3.646*u,-1.782*u*u+u*.814*sin(a),side*u*(.512+.81*cos(a)))*force
            g.spark(q,.041+.074*(1-u),d.GOLD if j%3 else 'ff8254',
                    force*(1.-u),3,.245+.16*sin(a),3.59)
    for instant in (8.293,8.504):
        age=s-instant
        if not 0<age<.465:
            continue
        o=_flight(instant)+V(-.65+.91*age,-.24,0)
        r=.71+3.67*age
        power=d.window(age,0,.064,.136,.465)
        for j in range(72):
            a=j*pi/36
            q=o+V(-.124*cos(a),cos(a),sin(a))*r
            g.spark(q,.083,'ffe198',power*.83)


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
    close=d.smooth(8.096,8.985,s)
    settle=d.smooth(8.655,9.73,s)
    brake=d.window(s,8.268,8.38,8.49,8.812)
    # Roll up with the geyser, then sweep across the two ledges, keeping
    # enough sky on the leading side for the second tumble.
    lead=V(-.88+.838*pan,-1.188+.642*pan,0)
    rise=V(1.75,1.22,0)+.653*(p-_flight(6.242))
    at=d.blend(rise,p+lead,catch)+V(.091*cos(99*s),.123*sin(107*s),0)*shake
    distance=d.blend(V(.015-1.492*lift,4.523-5.17*lift,8.582+6.872*lift),
                     V(-3.812+8.218*pan,1.187+2.49*sin(pi*pan),11.094-1.611*pan),catch)
    distance=d.blend(distance,V(3.575,.356,6.947),close)
    at=d.blend(at,p+V(.22,-.136,0),settle)
    distance=d.blend(distance,V(2.312,-.7,5.92),settle)
    lens=d.blend(40.46+3.858*lift,39.5-3.5*close,catch)
    bank=d.blend(.007-.117*lift,-.116+.245*pan-.153*brake,catch)*(1.-settle)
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
    check=d.window(s,8.224,8.348,8.481,8.702)
    intent=d.smooth(8.163,9.282,s)
    eyes=max(.99*impact,.95*check,d.blink(s,7.315,9.197))
    mood=(eyes,.78-.57*intent,.598+.238*impact-.481*intent,.94-.89*intent)
    gaze=(.129+.069*intent,.093-.204*d.window(s,5.914,6.168,6.615,7.227),1.-.451*impact-.26*intent,0.)
    d.jelly(g,t,0,p,yaw,tilt,roll,stretch,1.,mood,gaze,.43+.469*check,impact+.66*check)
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
        _brake(g,d,t,s,p)
    return _camera(d,s,p)
