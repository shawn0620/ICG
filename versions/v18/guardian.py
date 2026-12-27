"""Guardian intercept. f is a fractional frame in the provided 30 Hz edit."""
from math import sin, cos, pi
import axiom as a
import general
import night as n
import slime as s
from night import V, O, X, Y, Z, F, UP, R, aim, blend, smooth, line

WHITE = 'f1fcff'
BLUE = '45ccff'
RED = 'ff1737'


class Bank:
    """Pitch the entire articulated rig about its hips, including anchors."""
    def __init__(self,g,center,rot):
        self.g,self.rot,self.center=g,rot,center

    def world(self,p):
        return self.center+self.rot@(p-UP*2.4)

    def geom(self,shape,p,size,c,tag=0,rot=s.I):
        self.g.geom(shape,self.world(p),size,c,tag,self.rot@rot)


def giant(g,f,hip,yaw,cut,lean=0.,bank=0.,hurt=0.,guard=0.):
    rig=Bank(g,hip,Z(bank)@Y(yaw)@X(lean))
    parts=general.draw(rig,f/30.,O,slash=cut,guard=guard,hurt=hurt,
                       stride=f*.19,turn=f*.047)
    return {k:rig.world(v) for k,v in parts.items()}


def blue(g,f,p,yaw=0.,roll=0.,tilt=0.,squash=1.,charge=0.):
    a.cast(g,f/30.,1,p,yaw=yaw,roll=roll,tilt=tilt,hands=.08,
           stretch=squash,up=.19,anger=.97,mouth=.09+.29*charge,look=.89,
           smile=.06+.27*charge,flap=charge)


def wake(g,p,v,f,color=WHITE,size=1.):
    # Tapered wind streaks travel in object space and follow the viewing angle.
    d=s.unit(v)
    for i in range(23):
        k=i*2.4
        u=(i*.639+f*.089)%1
        start=p+size*(V(cos(k),sin(k),cos(2*k))*.68-d*(u*1.79+.43))
        line(g,start,start-d*(.12+.82*u)*size,.012*(1.-u)*size,color,108)


def beast(g,f,p,yaw=0.,roll=0.):
    # A distinct pale beast with swept antlers, split mane and hooked forefeet.
    root=s.Rig(g,p,Y(yaw)@Z(roll))
    root.add((0,0,-.47),(.73,.65,1.04),'99a6d7',0,m='gem')
    skull=root.joint((0,.11,.26),X(.16))
    skull.add(O,(.52,.54,.66),'cad6f8',0,m='gem')
    skull.add((0,-.12,.441),(.38,.27,.47),'eeeaff',0,m='gem')
    skull.add((0,-.265,.763),(.271,.041,.129),'261737',0)
    for side in (-1,1):
        eye=skull.joint((.281*side,.072,.557),Z(.37*side))
        eye.add(O,(.178,.087,.084),'1b1038',0)
        eye.add((0,0,.04),(.134,.047,.083),'fe538f',108)
        skull.chain([(side*.34,.37,0),(side*.55,.69,-.32),(side*.49,.91,-.79)],
                    [.142,.104,.013],'f5ebf2',0)
        for i in range(6):
            h=.54-.176*i
            skull.span((side*.34,h,.178),(side*(.69+.11*sin(i)),h+.18,-.838),
                       .154,'eae3ff' if i%2 else 'abb7df',0)
        foot=V(side*(.89+.22*sin(f*.21)), -.51+.23*cos(.241*f),.874)
        root.span((side*.45,-.16,-.43),foot,.252,'c2c4ea',0)
        for k in range(3):
            q=foot+V((k-1)*.14,0,0)
            root.span(q,q+V(-side*.14,-.28,.424),.07,'fff5da',3)


def tower(g):
    # A facade rather than a horizontal floor. Y extends toward the sky.
    g.geom('block',V(0,27,-1),V(7,27,.94),'263249',109)
    for i in range(-6,7):
        x=i*1.03
        g.geom('block',V(x,27,.064),V(.031,27,.085),'becdda',3)
        for j in range(13):
            y=2+j*4.1
            g.geom('block',V(x+.506,y,.006),V(.467,1.99,.04),
                   ('304566','526481','2c3d60')[(i*9+j*7+i*j)%3],109)
    for j in range(13):
        g.geom('block',V(0,4.1*j,.067),V(6.83,.049,.045),'101827',109)


def draw(g,f):
    t=f/30.
    def u(a,b):
        return smooth(a,b,f)

    if f<2277:
        g.setting='black'
        p=V(0,3,0)
        general._wheel(s.Rig(g,p,X(1.858)),.307+pi/4*u(2268,2275))
        g.spark(p+UP*1.04,.774,WHITE,.85)
        n.light(g,p+UP*.683+F*.3,.72,True)
        for i in range(24):
            x=sin(i*3.11+1)*.18
            line(g,p+V(x,1.22,-.03),p+V(2.9*x,.48+.19*cos(i),-.19),.004,'617186',108)
        return aim(p,V(0,0,2.95-.13*u(2267,2277)),36.)
    if f<2299:
        k=u(2277,2289)
        v=u(2279,2295)
        p=V(-2.19,1.04,.26)
        blue(g,f,p,.845,-.27,-.045)
        hip=V(2.43-1.74*k,4.28-1.69*k,-.18)
        j=giant(g,f,hip,-.88,.386+.214*k,.18+.295*v,.19)
        # The actual blade axis is column 1 of the articulated blade mesh.
        axis=V(*g.parts['general_blade'][-1][3:6])
        edge=j['tip']+F*.063
        line(g,edge-axis*.918,edge,.017,'ffe3db',108)
        wake(g,j['tip'],V(-1,-1,.24),f,WHITE,.62)
        n.light(g,p+UP,.79)
        if f>2286:
            n.splinters(g,t,2286/30.,p+R*.55,.83,RED,32,.57)
        return aim(V(.17,2.38,.35),V(-.94,-1.71,7.37-1.16*v),45.,-.244+.093*k)
    if f<2311:
        k=u(2299,2310)
        j=giant(g,f,V(0,3,0),.02,.73,.34-.18*k)
        n.light(g,j['face']-F*.91+UP*.44,1.31,True)
        g.spark(j['wheel']-F*.71,2.49,WHITE,.79)
        return aim(j['face']+UP*(.028+.144*k),V(0,-.071,1.85+.51*k),36.,0.)
    if f<2323:
        k=u(2311,2321)
        p=V(0,1.26,0)
        blue(g,f,p,.09,.174,.011)
        q=p+V(-.31,.062,.817)
        g.spark(q,.097,BLUE,.82)
        n.light(g,q,.39,True)
        g.spark(p+V(.68,.55,.966),.76,WHITE,.71*k)
        return aim(q+R*(.22*k),V(-.085,.09,.754+.722*k),35.,-.144)
    if f<2341:
        k=u(2323,2338)
        p=V(-1.61+k,.986,-.7+1.3*k)
        blue(g,f,p,.61,-.172,.02,.973,.682)
        q=p+V(.871,.26,.716)
        n.seed(g,t,q,.196*u(2325,2332),RED)
        n.light(g,q,.552)
        if f>2332:
            dest=q+V(6.5,.31,-.716)*u(2332,2339)
            n.beam(g,t,q,dest,RED,.207)
            g.spark(dest,.292,RED,1.031)
        return aim(p+R*(.258+1.921*k*k),V(.884,2.37+2.1*k,2.056-.784*k),39.+7*k,.34)
    if f<2357:
        k=u(2341,2356)
        p=V(1.01+1.251*k,.98,.287)
        hip=V(-1.32-1.26*k,2.49,-.486)
        blue(g,f,p,-1.121,-.31,.212)
        j=giant(g,f,hip,1.16,.545+.254*k,.421,0,.512*k)
        n.trail(g,t,p,R,WHITE,.63,.29)
        n.splinters(g,t,2341/30.,j['tip'],.597,RED,21,.431)
        return aim(V(-.31,1.98,0),V(-1.934,8.328,3.021),44.,-.216)
    if f<2377:
        k=u(2362,2368)
        p=V(2.09,1.296,.478)
        blue(g,f,p,-1.1,.139,.093,1.-.133*k)
        hip=V(-1.341-.904*u(2367,2378),2.526,-.26)
        j=giant(g,f,hip,1.092,.754,.25,0,.897*k)
        q=p+V(-.721,.069,.114)
        n.seed(g,t,q,.184+.188*k,RED)
        if f>2365:
            tip=blend(q,j['face'],u(2365,2368))
            n.beam(g,t,q,tip,RED,.336)
            g.flash=.48*n.bell(f,2368,.763)
            n.splinters(g,t,2367/30.,j['face'],1.13,RED,49,.48)
            wake(g,j['face'],-R,f,RED,1.3)
        return aim(V(.06,2.56,.054),V(-1.31,-.217,7.523+.32*k),39.,.034)
    if f<2380:
        blue(g,f,V(0,1,0),3.12,.12,.08)
        return aim(V(0,1,0),V(.178,1.621,2.67),38.)

    if f<2425:
        k=u(2412,2425)
        j=giant(g,f,V(.217,6,0),-.261,.364+.203*k,-.152,.13)
        # Draw the moving glint on the real tip, not a screen overlay.
        g.spark(j['tip'],.261,WHITE,.89)
        target=blend(j['face'],j['tip'],.094+.041*k)
        return aim(target,V(-.414,-1.15,2.782+.614*k),38.,-.154)
    if f<2443:
        k=u(2425,2443)
        h=V(0,10.-4.467*k,0)
        p=h+V(-2.33,.18,1.37)
        blue(g,f,p,1.113,-.29,-.41)
        q=h+V(-1.134,1.182,-1.334)
        beast(g,f,q,.426,.27-.59*k)
        j=giant(g,f,h+V(2.01,.337,.167),-1.284,.421+.35*k,1.15,.342*k)
        wake(g,q,V(.6,-1,.1),f)
        wake(g,j['face'],V(-1,-.56,.09),f)
        return aim(h,V(.291,8.683-1.017*k,1.176),45.,-.179+.631*k)
    if f<2476:
        k=u(2443,2468)
        strike=u(2445,2455)
        evade=u(2444,2450)
        p=V(-.524+evade,1.021+.336*k,1.3+2.137*k)
        blue(g,f,p,-2.972+.592*k,.24-.577*evade,.22,1.09-.16*evade)
        hip=V(-1.541+.56*strike,5.827-3.42*evade,-.094+2.019*k)
        j=giant(g,f,hip,.581,.378+.401*strike,.339,.117)
        if f<2460:
            wake(g,j['tip'],V(.27,-1,.351),f)
            if f>=2448:
                n.splinters(g,t,2448/30.,V(-.638,.088,.95),1.181,WHITE,57,.532)
        speed=u(2458,2474)
        q=V(5.96-4.81*speed,2.061+.565*sin(pi*speed),-1.183+5.63*speed)
        if f>=2454:
            beast(g,f,q,-.791,-.66+.997*speed)
            wake(g,q,V(-1,0,1),f)
        if f>=2471:
            return aim(q,V(-2.318,.552,3.857),44.,-.353)
        return aim(blend(p,hip,.471)+R*.352*k,V(-.464,1.436-.772*k,7.418+.031*k),
                   46.,.139-.104*k)
    tower(g)
    h=10.+.411*(f-2476)
    p=V(1.812-.923*u(2483,2499),h,1.32)
    if f<2497:
        k=u(2476,2495)
        blue(g,f,p,-.371,.368,.742,1.19)
        wake(g,p,UP,f,BLUE,.873)
        q=p+V(-6.174+4.452*k,-1.583+.978*k,.135)
        if f>2481:
            beast(g,f,q,.623,-.584)
            wake(g,q,UP+R*.394,f)
        return aim(p+V(-1.18,.516,.143),V(-.517,-5.471,2.79+.467*k),45.8,.15)
    if f<2510:
        q=p+V(-1.51,.866,.381)
        beast(g,f,q,.724,.542)
        blue(g,f,p,-.421,.06,.368)
        wake(g,p,UP,f)
        return aim(p+V(-.808,.39,.286),V(.37,-1.963,3.332),42.,-.297)
    k=u(2510,2526)
    blow=u(2527,2537)
    p+=V(-1.176*blow,0,.51*blow)
    blue(g,f,p,.511-1.66*blow,-.294+.433*blow,-.179,1.019-.167*blow,k)
    q=p+V(1.019-2.131*blow,.788-.772*blow,.591)
    n.seed(g,t,q,(.118+.284*k)*u(2513,2518),BLUE,t)
    n.light(g,q,1.056*k,True)
    if f<2529:
        return aim(p+V(.327,.273,.068),V(1.042-.67*k,2.631-1.731*k,3.12-.353*k),43.1,-.343)
    beast(g,f,p+V(-2.196,.126,.171),1.27-.281*blow,-.31)
    if f>2530:
        n.impact(g,t,2531/30.,q,BLUE,.812)
    return aim(blend(p,q,.798),V(.18,1.846,4.113),42.,-.41)
