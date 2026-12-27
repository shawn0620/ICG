"""Floating clockwork seals, evaluated entirely in the 3D scene."""
from math import sin,cos,pi
import slime as s

V,X,Y,Z=s.V,s.X,s.Y,s.Z
TAU=2*pi
CYAN,ICE,INDIGO='27cfff','a3fcff','617bff'
FIRE,SUN,ROSE='ff365d','ffd88b','ff6c46'


def install():
    """Uses the stock instanced meshes and materials."""


def _p(r,a,z=0.):
    return V(r*cos(a),r*sin(a),z)


def _curve(r,pts,w,c):
    for a,b in zip(pts,pts[1:]):
        s.line(r.g,r.world(a),r.world(b),w,c,7,'log')


def _arc(r,radius,a,b,z,w,c,n=16):
    _curve(r,[_p(radius,a+(b-a)*i/n,z) for i in range(n+1)],w,c)


def _jewel(r,p,size,tint,angle=0.):
    r.add(p,(size*.61,size,size*.38),'ffe198',3,Z(angle),'shard')
    r.add(p+V(0,0,size*.24),(size*.426,size*.746,size*.31),tint,7,Z(angle),'shard')


def _disc(g,t,p,blue,dt,move):
    pale,bright,accent=(ICE,CYAN,INDIGO) if blue else (SUN,FIRE,ROSE)
    d=-1 if blue else 1
    u=s.smooth(-.027,.173,dt)
    scale=.817+.183*u+.038*sin(12*dt)*s.window(dt,.08,.17,.205,.294)
    r=s.Rig(g,p,Y(d*(-.254+.284*move))@X(-.096+.144*move)@Z(-d*.049)*scale)
    # A shallow enamel backing keeps the thin lines legible over lit shop signs.
    r.add(V(0,0,-.051),(.434,.434,.035),'0c1640' if blue else '380f28',0,m='orb')
    for rad,z,c in ((.448,-.042,accent),(.423,-.019,pale),(.366,.0,bright),(.288,.018,accent)):
        r.add((0,0,z),rad,c,7,m='halo')
    dial=r.joint((0,0,.017),Z(d*(.45*move+.34*dt)))
    for j in range(48):
        a=TAU*j/48
        if j%6:
            dial.add(_p(.395,a),(.004,.009 if j%3 else .018,.005),pale if j%3 else bright,7,Z(a-pi*.5),'shard')
        else:
            _jewel(dial,_p(.449,a),.048,bright,a-pi*.5)
            _arc(dial,.474,a+.086,a+.699,-.03,.004,pale,11)
            _curve(dial,[_p(.364,a-.061),_p(.324,a,.008),_p(.364,a+.061)],.005,pale)
            _curve(dial,[_p(.306,a+.16),_p(.331,a+.16),_p(.331,a+.293),_p(.307,a+.293)],.004,bright)
    for j in range(4):
        a=pi*j*.5-d*.57*move
        _jewel(r,_p(.303,a,.029),.031,pale,a-pi*.5)
    if blue:
        # Two curved paths advance in opposite directions and cross at depth.
        for side in (-1,1):
            progress=s.smooth(-.052+.023*side,.153+.023*side,dt)
            pts=[]
            for i in range(24):
                v=2.*i/23*progress-1.
                pts.append(V(.216*v,.194*side*v+.023*sin(v*pi),.067+side*.023))
            _curve(r,pts,.019,INDIGO if side<0 else CYAN)
            _curve(r,[q+V(0,0,.017) for q in pts],.0075,pale)
            for j in (0,-1):_jewel(r,pts[j],.042,ICE,-side*.805)
            g.spark(r.world(pts[-1]),.073,ICE,.72,1,d*t)
        if u>.5:
            r.add((0,0,.107),.059*u,ICE,7,Z(.62*move),'halo')
            _jewel(r,V(0,0,.126),.029,ICE)
    else:
        # Counter-rotating curved keys surround a tiny amber core.
        for side in (-1,1):
            key=r.joint((side*(.137-.123*u),0,.066+side*.015),
                        Z((pi if side<0 else 0.)+side*(1-u)*1.19))
            _arc(key,.242,-1.272,1.245,.0,.014,ROSE,30)
            _arc(key,.217,-.898,1.023,.0,.006,SUN,20)
            pts=[_p(.242,1.245),V(.0,.202,.007),V(-.103,.129,.023),
                 V(-.108,.062,.036),V(.0,-.034,.043),V(.091,-.091,.039),V(.104,-.143,.021),_p(.242,-1.272)]
            _curve(key,pts,.016,FIRE)
            _curve(key,[q+V(0,0,.014) for q in pts],.006,SUN)
            _jewel(key,V(.14,.034,.016),.061,SUN,.348)
            _jewel(key,pts[0],.029,SUN)
        _jewel(r,V(0,0,.141),.062*u+.003,SUN)
    flash=s.window(dt,.117,.173,.201,.319)
    if flash:
        r.add((0,0,.115),.509*s.smooth(.114,.32,dt),pale,7,m='halo')
        g.spark(r.world(V(0,0,.163)),.167,pale,.865*flash,1,t*.61)
    for j in range(19):
        a=j*2.4+t*.667*d
        v=(j*.754+t*1.54)%1
        spot=_p(.497+.147*v,a,.09+.116*v)
        if spot[0]*d>-.321:
            g.spark(r.world(spot),.016+.023*(1-v),pale,.85*(1-v),1,a)


def domain(g,t):
    import eventide as e
    blue=t<12.6666666667
    p=V(-3.486,.926+.084*sin(6*t),.092) if blue else V(3.512,.96+.068*cos(4*t),-.018)
    dt=t-(12.1666666667 if blue else 12.6666666667)
    move=s.smooth(-.04,.505,dt)
    d=-1 if blue else 1
    g.boundary=V(-.017,2.157,0)
    g.shell_r=g.open_r=0.
    e.cast(g,t,int(blue),p,yaw=-d*.102,tilt=.024,roll=-.045 if blue else -.061,
           anger=.914,look=.765,shut=.33*s.window(dt,.015,.083,.11,.173) if blue else 0.,
           smile=.068 if blue else .961,mouth=.098 if blue else .339)
    for key in ('drop','gem'):
        del g.parts[key][-2:]
        if not g.parts[key]:del g.parts[key]
    _disc(g,t,p+V(d*(.951-.052*move),.042+.047*move,.824),blue,dt,move)
    at=p+V(d*.328,.067,.655)
    eye=p+V(d*(.456-.233*move),.147,3.39-.214*move)
    return e.aim(at,eye-at,34.,d*.018,2.33)


def raise_red(g,t,b):
    """A small red star emerges from the forehead crest and follows an arc."""
    if not 38.565<=t<40.35:return
    import eventide as e
    u=s.window(t,38.565,38.709,39.655,40.32)
    for key in ('drop','gem'):
        buf=g.parts[key]
        for i in (-2,-1):
            part=list(buf[i])
            part[:9]=[v*(1-.695*u) for v in part[:9]]
            buf[i]=tuple(part)
    fade=s.window(t,38.565,38.76,39.083,39.476)
    if fade<.001:return
    origin=b+V(.095,.561,.826)
    frame=s.Rig(g,origin,Y(.123)@X(-.215)@Z(2.*t)*fade)
    for radius,col in ((.2,FIRE),(.163,SUN)):
        frame.add((0,0,0),radius,col,7,m='halo')
    for j in range(8):
        a=j*pi/4
        _jewel(frame,_p(.19,a,.014),.036,ROSE,a-pi*.5)
    ball=e.small_red(t)
    for d in (-1,1):
        points=[]
        for i in range(13):
            v=i/12
            arc=.073*sin(v*pi)
            points.append(s.blend(origin,ball,v)+V(0,d*arc,.067*sin(2*pi*v)))
        for a,c in zip(points,points[1:]):
            s.line(g,a,c,.006*fade,FIRE if d>0 else SUN,7,'log')
    g.spark(origin,.196,'ff6778',.431*fade)
