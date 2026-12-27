"""Release, propagation, line of sight, resistance and recovery."""
from power import *

def release(g,k):
    g.setting='black'
    u=ease(0,21,k)
    cast=player(g,k,1,V(0,1,0),yaw=.27,tilt=.09,cast=.52+.48*u,smile=.23,hand=-1)
    p=cast['palm']+V(.15,.048,.354)
    d=V(.4,-.1,.93)
    r=.082+.173*u+.43*ease(19,25,k)
    p+=d*(ease(20,27,k)**3)*1.63
    ball(g,k,p,r,P,-.79)
    for i in range(7):
        a=i*2.4+.054*k
        bolt(g,k/30,p,p+V(cos(a),sin(a),-.31)*(.51+.26*u),P,.014,.09,i)
    g.flash=.85*ease(22.5,25,k)
    return aim(blend(cast['face'],p,.47),V(.55-.49*u,.22-.52*u,2.55-.32*u),33.,-.13+.17*u)

def rooftop(g,k,x):
    g.setting='air'
    g.geom('block',V(0,-2.6,0),V(14.,2.6,6.),'2a3144',131)
    for i in range(-8,9):
        g.geom('block',V(1.6*i,-.061,0),V(.795,.074,5.96),'4d5064',132)
    for d in (-1,1):
        g.geom('block',V(0,.116,5.91*d),V(14,.21,.085),'7b839a',1)
        for i in range(10):
            g.geom('block',V(-9.+i*1.75,.414,-5.91),V(.03,.62,.03),'4e5666',1)
    g.geom('block',V(-1,1.03,-5.91),V(8.08,.022,.019),'888593',1)
    if x<=-3.:return
    for z in (-.23,.23):
        g.geom('block',V((x-3.)*.5,.026,z),V(.5*(x+3.),.008,.107),'161019',1)
        for i in range(int((x+3.)*5.8)):
            y=.014+.109*sin(i*7.48)**2
            p=V(-3.+i*.172,y,z*1.484)
            g.geom('stone',p,V(.111,y,.098),'48455c',1,Z(i+.43))
            if i%4==1:
                d=V(.184*sin(i),0,.159+.37*cos(i)**2)
                line(g,p+V(0,.018,0),p+V(0,.02,0)+d*(1 if z>0 else -1),.018,'211925',1,'log')

def defend(g,k):
    a=ease(117,137,k)
    recoil=ease(146,152,k)
    drag=phase(k,146,217)
    skid=.36*recoil+7.32*(drag**1.25)
    snap=ease(216,239,k)
    heal=ease(257,280,k)
    guard=a*(1.-ease(216,233,k))
    pos=V(-3.+skid+3.32*snap,.99-.087*guard+.68*sin(pi*snap),0)
    rooftop(g,k,pos[0])
    lost=ease(217,223,k)*(1-heal)
    yaw=-1.23+.53*(1-a)+.891*ease(223,257,k)-.34*heal
    red=player(g,k,0,pos,yaw=yaw,guard=guard,hand=1,lost=lost,
          tilt=.18*a-.321*recoil+.27*snap-.14*heal,roll=-.131*guard-.463*sin(pi*snap),
          hurt=.27*recoil+.58*sin(pi*snap),shut=bell(k,148,2.1)+bell(k,225,6),
          smile=.38*heal,stride=.571*guard+.41*snap)
    palm=blend(*red['guards'],.5)
    if k<127:
        u=ease(109,127,k)
        p=red['face']+V(-.586,.031,1.12)
        n.light(g,p,2.)
        glint=red['face']+Y(yaw)@V(.128,.037,.038)
        g.spark(glint,.032+.079*u,P,.91)
        g.spark(glint,.017+.019*u,W,.82,3,0,6.)
        g.flash=.068*u
        return aim(blend(red['face'],palm,.18*u),V(-.358+.27*u,.042,1.53-.344*u),34.,.061-.13*u)
    radius=1.94+.319*recoil+.196*sin(.14*k)+.97*ease(201,222,k)
    age=k-146
    if k<227:
        gap=10.3*(1-ease(124,146,k))**.66
        origin=palm+V(-radius-gap+.104*recoil,.13,-.145)
        ball(g,k,origin,radius,P)
        for j in range(27):
            a1=j*2.4+.026*k
            d=V(0,cos(a1),sin(a1))
            start=origin+d*radius*(.37+.72*sin(8.75*j)**2)
            end=start-R*(2.7+sin(.83*k+j*3))
            line(g,start,end,.024+.02*sin(j)**2,P if j%3 else W,108,'log')
        for i in range(6):
            ang=i*1.047+.047*k
            v=V(-.07,cos(ang),sin(ang))
            bolt(g,k/30,origin+v*radius*.81,origin+v*(radius+1.73)-R,P,.034,.183,i)
        if age>=0:
            g.spark(palm,.839,P,1.221)
            g.spark(palm,.281,W,1.301,3,.13,10.3)
            for i in range(9):
                a1=i*2.4+.131*k
                d=V(-.24,cos(a1),sin(a1))
                bolt(g,k/30,palm,palm+d*(.613+.711*sin(i*.64)**2),P if i%3 else W,.019,.124,i)
            for i in range(30):
                a1=i*2.39996
                u=(.07*k+i*.618)%1.
                q=pos+V(.41+1.47*u,.04+u*(.57+sin(i)**2)-.61*u*u,sin(a1)*(.36+u))
                g.geom('stone',q,V(.052,.099,.074),'4e3f51',1,Z(i+u*8))
                g.spark(q,.146,'ff6849',.51*(1-u))
            cloud(g,k,pos+R*.647,(age%16)+3,.512,v=R*2.13)
            impact(g,k,146,palm,P,.73)
        g.flash=max(g.flash,.806*ease(215,225,k))
    if k<146:
        u=ease(127,146,k)
        return aim(pos+V(-2.466+.84*u,.717,0.),V(3.16-3.86*u,1.14-.22*u,8.53-1.26*u),45.,.091)
    if k<175:
        u=ease(146,175,k)
        return aim(blend(palm,red['face'],.49),V(-.28+1.24*u,.239-.48*u,3.+.814*u),35.,.044-.154*u)
    if k<227:
        u=ease(175,218,k)
        return aim(pos+V(-.86,.453,0.),V(1.331+.73*u,1.47+.73*u,6.26+3.33*u),43.,-.096+.157*u)
    g.flash=.823*(1-ease(227,232,k))
    n.splinters(g,k/30,227/30,pos-UP*.128,1.35,'9e6ee2',72)
    for j in range(4):
        cloud(g,k,pos+V(-1.46+.68*j,.214,-.56),k-224-1.51*j,1.034)
    if k<244:
        return aim(pos+V(-.53,.024,0),V(-1.17,1.33,7.317-1.35*snap),39.,-.131)
    wound=blend(red['elbow'],red['fist'],heal)
    if k<282:
        c='98273b' if k<257 else '53ffd3'
        g.geom('orb',wound,max(.018,.104*(1-heal)),c,140)
        for i in range(17):
            v=V(.194*cos(i*2.4+k*.113),-.35*(i*.738%1),.167*sin(i*2.4+k*.113))
            g.spark(wound+v*(1-heal),.096,c,.69)
        g.spark(wound,.52,'55ffd9',.46*sin(pi*heal))
    return aim(blend(red['face'],wound,.44-.13*heal),V(-.65,.086+.24*heal,3.11-.38*heal),37.,.064*(1-heal))

def draw(g,k):
    if k<25:return release(g,k)
    if k<109:
        import breach19
        return breach19.draw(g,1092.+(k-25)*20./84.)
    return defend(g,k)
