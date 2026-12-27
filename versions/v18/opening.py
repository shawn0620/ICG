"""The launch, street exchange and structural cut, sampled on source frames."""
from math import cos,sin,pi,sqrt
import numpy as np
import axiom as a
import night as n
import slime as s
from night import V,X,Y,Z,F,R,UP,aim,blend,phase,bell,smooth,window,line,ring,arc,trail,bolt,impact,splinters,ICE,EMBER,AQUA,PEARL
B='3ee6ff';H='ff4119';PUR='b327ff'
def actor(g,f,j,p,**opts):
    opts.setdefault('hands',.12)
    opts.setdefault('mouth',.084)
    opts.setdefault('smile',.007 if j else .34)
    return a.cast(g,f/30.,j,p,**opts)

def smoke(g,p,t,v,mag=1):
    if not 0<t<1.33:return
    for i in range(86):
        u=(i*.0371)%1
        dt=t*(.46+u)
        r=.353+1.021*dt
        h=i*2.4
        q=p+mag*(v*dt+V(cos(h),.82+sin(h),sin(4.9*h))*r)
        g.spark(q,(.316+.641*dt)*mag,'384251' if i%4 else '737681',.83*(1.-smooth(.47,1.32,t)),6,h)

def speed(g,f,p,d,hue=ICE,span=1.):
    d=s.unit(d)
    for i in range(52):
        a=i*2.39
        r=(1.11+(i*.137%1.)*1.42)*span
        q=p+V(-d[1]*cos(a),d[0]*cos(a),sin(a))*r+d*((i*.731+f*.14)%1.-.57)*6.
        line(g,q,q-d*(.25+.83*(i*.399%1.)),.006*span,hue,108,'log')

def volley(g,f):
    t=f/30.
    if f<1092:
        g.setting='black'
        u=phase(f,1080,1092)
        b=V(-.547,.77,.08)
        p=V(.181,.528+.043*u,1.108)
        actor(g,f,1,b,yaw=.511,roll=.235,tilt=.021,look=.591)
        n.seed(g,t,p,.051+.212*u**3,PUR)
        n.light(g,p,1.62,True)
        for i in range(14):
            h=i*2.4+u*1.741
            q=p+V(cos(h),sin(h),-.38)*(.224+u*.49)
            line(g,p,q,.008 if i%3 else .014,'b66cff',108,'log')
        g.spark(p,.62+u*.3,'8426ff',1.14)
        g.spark(p,.139+u*.243,PEARL,1.4,3,0.,9.)
        g.flash=.386*smooth(1090.65,1092,f)
        g.eclipse=.849
        return aim(b+V(.331,-.091,.4),V(.335,.35,2.293+.848*u),34.3,-.166+.089*u)
    g.setting='air'
    g.geom('block',V(0,-4.16,0),V(25.,.18,26.),'241d36',132)
    for lane in range(-3,4):
        g.geom('block',V(lane*3.45+1.74,-3.97,0),V(.04,.013,22.),'d490fa',108)
        g.geom('block',V(0,-3.97,lane*4.328+2.16),V(25.,.013,.034),'9d81ea',108)
    u=phase(f,1092,1112)
    p=V(-6.+u*13.9,12.-u*4.,-13.34+23.*u)
    origin=V(-7.11,12.5,-15.)
    n.beam(g,t,origin,p,PUR,2.78)
    g.spark(p,3.63,PUR,1.63)
    n.seed(g,t,p,2.1+1.171*u,PUR)
    n.light(g,p,2.41,True)
    for i in range(10):
        ang=pi*.2*i
        far=p+V(7*cos(ang),4.17*sin(ang),3.18*sin(ang*3.))
        bolt(g,t,p,far,PUR,.081,.44,i)
    for i in range(7):
        q=blend(origin,p,(i+.49)/7.)
        arc(g,q,(1.211+1.34*u+.36*i),'c383ff',.928,Z(-.49)@Y(.569),48,.095)
    for j in range(-3,4):
        for k in range(-2,3):
            h=2.2+((j*7.512+k*3.11)%4)
            pos=V(3.45*j,h-3.,4.328*k)
            g.geom('block',pos,V(1.29,h,1.761),'50436c',131)
            g.geom('block',pos+UP*h,V(.658,.277,.81),'915b9d',1)
    g.flash=bell(f,1093,1.4)*.85
    splinters(g,t,36.42,p,1.25,'d984ff',87)
    return aim(p+V(1.26,-1.077,1.21),V(10.946-4.81*u,6.33+7.173*u,8.528+.78*u),51.,.113-.28*u)

def street(g,f):
    t=f/30.
    g.setting='cross'
    if f<1138:
        u=smooth(1111,1119.2,f)
        v=smooth(1118,1126,f)
        w=smooth(1126,1134,f)
        b=V(-5.317+4.73*u-1.157*v+.534*w,1.016+.342*sin(u*pi)+.52*w,.312+.456*v)
        r=V(4.012-2.83*u+.46*v-.817*w,1.178-.206*v,-.236)
        actor(g,f,1,b,yaw=1.18,roll=-.349+.33*v,stretch=1.19-.35*u+.138*v,flap=.8)
        actor(g,f,0,r,yaw=-.825,roll=.24-.468*v,stretch=1.-.316*bell(f,1119.5,1.9),shut=bell(f,1119.,1.67))
        p=blend(b,r,.54)+F*.502
        k=window(f,1114,1118,1132,1137)
        if k>.01:
            q=p+V(.127,.072+.511*sin(f*.56),.063)
            n.seed(g,t,q,.311*k,B)
            for j in range(7):
                y=j*.19
                bolt(g,t,b+V(.51,.1,.328),q+V(.36*sin(y+f),y-.433,.08),B,.027,.149,j)
        impact(g,t,1119/30.,V(.319,1.177,.096),B,1.093)
        if f<1121:
            speed(g,f,p,R)
            trail(g,t,b,R,ICE,1.68)
            return aim(p,V(.184,.037,7.271-3.342*u),42.,.014-.123*u)
        return aim((b+r)*.5+UP*.122,V(-2.477+2.87*w,-.33+.43*v,3.859+.228*v),38.7,.13-.27*w)
    if f<1165:
        g.setting='street'
        u=smooth(1139,1145,f)
        v=smooth(1154,1164,f)
        b=V(.691,1.472-.331*v,.071)
        r=V(-.39-.581*u-4.171*v,1.334+.124*u,-.087)
        actor(g,f,1,b,yaw=-.66,roll=-.12,tilt=.086,stretch=1.09)
        actor(g,f,0,r,yaw=.481,roll=-.35-1.055*u-1.671*v,stretch=1.-.174*u+.256*v,shut=.78*u)
        root=b+V(-.546,.055,.226)
        tip=r+V(.374,-.163,.348)
        n.beam(g,t,root,tip,H,.37)
        n.seed(g,t,tip,.321,H)
        n.light(g,tip,.986)
        if v>.02:trail(g,t,r,-R,EMBER,1.671)
        impact(g,t,38.513,r,ICE,.84)
        return aim((b+r)*.5,V(.714,-.435,.0)+F*(4.61+3.447*v),43.8,.116+.348*v)
    if f<1187:
        u=smooth(1166,1184,f)
        r=V(-5.04+6.547*u,.921+1.247*sin(pi*u),-.381+.689*u)
        actor(g,f,0,r,yaw=.668,roll=5.8*(1.-u),stretch=1.-.319*bell(f,1184,2.07),mouth=.215)
        trail(g,t,r,R,PEARL,1.076,.671)
        smoke(g,r-R*1.282,phase(f,1164,1187),-R*4.21,1.5)
        return aim(r+R*.441,V(.389,2.878-1.512*u,8.436-u*2.318),41.1,-.166+.209*u)
    if f<1210:
        u=smooth(1191,1205,f)
        r=V(1.426,.632-.27*bell(f,1200,3.)+2.36*u**3,-.1)
        actor(g,f,0,r,yaw=.072,stretch=.754-.28*bell(f,1199,2.82)+.526*u,roll=.148*u)
        n.crater(g,t,1.41,0.,1197/30,1.28)
        splinters(g,t,1198/30,V(1.427,.109,.031),.91,'9a8d7e',69)
        smoke(g,V(1.392,.111,0),max(0.,(f-1199)/25.),UP*.546,1.3)
        if f>=1202:
            speed(g,f,r,UP)
            return aim(r+UP*.515,V(-.496,-1.371,4.44+4.37*u),55.,.242)
        return aim(V(1.426,.296,0.),V(.263,.16,1.722+1.011*u),32.6,.116)
    g.setting='bridge'
    u=smooth(1210,1223,f)
    v=smooth(1222,1242,f)
    b=V(-.72,6.06-4.81*u+6.844*v,-7.357+6.426*u)
    r=V(.89,.881+3.6*v,-.116)
    actor(g,f,1,b,yaw=.409,roll=.39*(1.-u),stretch=1.-.363*bell(f,1223,2.338))
    actor(g,f,0,r,yaw=-.943,stretch=.923+.17*v,roll=-.345*v)
    n.crater(g,t,-.724,-.919,1222/30,1.642)
    splinters(g,t,1222/30,V(-.715,.129,-.913),1.558,'beb7a4',80)
    impact(g,t,1222/30,V(-.714,.117,-.89),ICE,1.477)
    for side in (-1,1):smoke(g,V(side*3.,.0,.112),max(0.,(f-1222)/28.),V(side*1.6,1.,.2),2.07)
    if f<1231:return aim(V(.0,1.91-.775*u,-2.),V(.16,-.617,7.774-2.39*u),54.,.046)
    return aim((b+r)*.5,V(-3.,-2.421,10.81+4.*v),48.,.183-.086*v)

def roof(g,f):
    t=f/30.
    g.setting='air'
    if f<1283:
        u=smooth(1264,1279,f)
        p=V(.789,12.5,0.)
        actor(g,f,1,p,yaw=-.819,tilt=.091,roll=-.471+.763*u)
        q=p+V(-2.26-7.61*u,.837-.513*u,-.516*u)
        rot=Z(.636+2.743*u)@Y(f*.074)
        g.geom('block',q,V(1.17,1.036,.819),'848890',132,rot)
        for i in range(13):
            v=V(cos(i*1.36),sin(i*1.36),sin(5.*i))
            g.geom('stone',q+rot@v*.983,V(.21,.37,.26),'616576',1,rot@Z(i))
        trail(g,t,q,-R,ICE,2.)
        return aim(p+V(-1.176,.249,.0),V(-1.25,-.641,5.741),44.,.11)
    if f<1305:
        u=smooth(1284,1300,f)
        p=V(3.8,14.,0.)
        g.geom('block',p-UP*8.,V(2.81,8.,3.4),'737887',131)
        q=p+V(-19.+17.*u,-.48,.738)
        g.geom('block',q,V(1.2,.99,.84),'4b5055',132,Y(f*.18))
        trail(g,t,q,R,ICE,2.41)
        impact(g,t,1298/30.,q,PEARL,1.62)
        splinters(g,t,1298/30.,q,1.41,'918d88',106)
        return aim(p+V(-2.315,-1.,0.),V(-1.346,-1.845,9.432),44.,-.18)
    if f<1321:
        u=smooth(1304,1315,f)
        r=V(-3.38+3.33*u,13.451,0)
        actor(g,f,0,r,roll=-.39+.42*u,yaw=.745,mouth=.213)
        trail(g,t,r,R,EMBER,1.72)
        return aim(V(0.,13.42,.0),V(.63,-.111,4.32-.979*u),39.,-.145)
    if f<1394:
        u=smooth(1322,1337,f)
        v=smooth(1354,1371,f)
        b=V(.66,13.,0.)
        r=V(-3.734+2.737*u,12.755,.228)
        if f<1359:actor(g,f,1,b,yaw=-.636,roll=-.052+.238*v,look=.511,tilt=.051,shut=.539*bell(f,1336,1.53))
        if f<1353:actor(g,f,0,r,yaw=1.318,roll=-.466,stretch=.871+.146*u)
        p=V(.0,13.179,.498)
        if f<1357:
            line(g,p-4.2*V(.91,.46,0.),p+4.2*V(.91,.46,0.),.021,PEARL,108,'log')
            arc(g,p,.718*max(u,.031),ICE,u,Y(-1.04),58,.062)
            impact(g,t,1336/30,p,ICE,.734)
        if f<1336:return aim(b+V(-.317,.013,.0),V(-.452,.06,3.318),37.2,.026)
        if f<1349:return aim(p,V(-1.738,.267,3.521),40.,-.165)
        if f<1359:return aim(b+V(-.463,.06,.498),V(-1.179,.137,1.327),32.3,.04)
        g.setting='sky'
        # A cut propagates across the facade before its upper floors tip sideways.
        for i in range(11):
            j=i-5
            h=2.522+((j*7.547)%3.1)
            g.geom('block',V(j*3.31,h-2.,-9.8),V(1.557,h,2.1),'4a5b69',131)
        g.geom('block',V(.0,5.8,0.),V(2.713,5.8,2.614),'394556',131)
        g.geom('block',V(1.12*v,15.54-1.773*v,-.148),V(2.713,3.923,2.614),'394556',131,Z(-.34*v))
        for side in (-1,1):
            p=V(2.537*side,10.131,2.1)
            splinters(g,t,45.27,p,1.76,'e9b65e',65)
            smoke(g,p,max(0.,(f-1358)/27),V(1.2*side,.73,0),1.49)
            g.spark(p,1.871,'ff611c',1.62*bell(f,1368,6.4))
        return aim(V(.146,12.53,0.),V(-.826,-6.413,14.34+2.817*v),45.,.011-.143*v)

def draw(g,f):
    if f<1112:return volley(g,f)
    if f<1250:return street(g,f)
    return roof(g,f)
