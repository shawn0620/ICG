"""The four-character street fight. k is a fractional, absolute 30 Hz tick."""
from math import sin, cos, pi
from functools import lru_cache
import agito
import general
import slime as s
from slime import V,O,X,Y,Z,blend,smooth as ease,window,line,ring
from night import aim,UP,F,bell
from power import player,ball,impact,cloud,wake,B,H,W

GOLD='ffbd50'
INK='080816'
GUARD=V(2.56,.005,-3.21)
TIGER=V(-2.34,1.5,-2.84)
KING=V(.0,.959,-2.09)
HERO=V(-.67,.967,3.18)
BLUE=V(0.,6.18,-.7)


def shadow(g,p,r=1.,mist=0.,t=0.):
    floor=V(p[0],.029,p[2])
    g.geom('orb',floor,V(r,.018,r*.77),INK,133)
    if mist<.002:return
    for i in range(37):
        a=i*2.4+t*.033
        d=V(cos(a),0.,sin(a)*.77)
        u=(.417*i+t*.051)%1.
        q=floor+d*r*(.85+.321*u)+UP*(.72*u*u*mist)
        g.spark(q,(.22+.32*u)*mist,INK,1.-u*.69,6,a)
        line(g,q,q+UP*mist*(.16+.29*sin(i)**2),mist*.054,INK,133)


def call(g,k):
    t=k/30.
    if k<665:
        # A single glint picks out each spoke as the wheel clicks into place.
        u=ease(635,660,k)
        if k<654:g.setting='black'
        point=GUARD+UP*(.87-.592*ease(648,665,k))
        shadow(g,GUARD,1.52,.65*ease(648,665,k),k)
        r=s.Rig(g,point,X(.29+.1*(1.-u))*.89)
        general._wheel(r,-2.356*(1.-u)+.136*bell(k,659,1.75))
        for i in range(8):
            a=i*pi/4-2.356*(1.-u)
            p=point+.589*V(cos(a),0.,sin(a))
            g.spark(p,.21,GOLD,bell(k,636+3*i,1.5)*1.85)
        g.spark(point,.138+u*.204,GOLD,.47+1.03*bell(k,660,1.23),3,.0,6.8)
        if k>=654:
            player(g,k,0,KING,yaw=.147,smile=.763,seal=.972)
            ring(g,point,.36+(k-654)*.144,GOLD,X(pi/2),108)
        return aim(point,V(.29+.81*u,2.17+1.31*u,.69+1.82*u),32.8,-.29+.392*u)
    alpha=ease(665,678,k)
    beta=ease(677,698,k)
    king=player(g,k,0,KING,yaw=-.079,seal=1.-ease(690,716,k),smile=.77,
                tilt=-.068+.097*ease(685,720,k))
    shadow(g,KING,.57)
    giant=GUARD-UP*(4.05*(1.-alpha))
    gd=general.draw(g,t,giant,scale=.89,yaw=-.376+.074*sin(t*3.1),
                    turn=.786*ease(671,681,k),guard=.47*(1.-ease(682,702,k)))
    shadow(g,GUARD,.82+.82*window(k,665,670,678,692),window(k,665,668,676,689),k)
    cloud(g,k,GUARD,k-675,1.55)
    if k>675:
        hip=TIGER-UP*(3.65*(1.-beta))
        ag=agito.draw(g,t,hip,yaw=.672-.43*beta,strike=.144*ease(704,734,k))
        shadow(g,TIGER,.68+.633*window(k,675,683,696,707),window(k,675,682,695,704),k)
        cloud(g,k,TIGER-UP*1.46,k-696,.89)
    if k<682:
        return aim(V(2.42,.84+2.09*alpha,-3.05),V(-1.89,-.38-1.2*alpha,5.57-.69*alpha),38.,-.138+.126*alpha)
    if k<707:
        u=ease(682,707,k)
        at=ag['face']-UP*.45
        at[1]=max(.73,at[1])
        return aim(at,V(1.44-.83*u,.77-1.31*u,5.64-1.37*u),36.,.097*(1.-u))
    # Keep the foreground fighter off the centre line: all three threats
    # remain readable as the camera clears his shoulder.
    u=ease(707,746,k)
    player(g,k,1,HERO,yaw=3.056,roll=.025,tilt=.015,guard=.31*ease(724,746,k))
    shadow(g,HERO,.58)
    g.trio=(gd['face'],king['face'],ag['face'])
    return aim(V(-.31,1.87,-1.71),V(4.55-.57*u,1.24-1.43*u,11.86-.47*u),33.3,.018)


def monster(g,k,hip,*,pin=None,weight=0.,**kw):
    """Translate the entire free-flying rig to its contact position."""
    layer=s.Scene()
    anchors=agito.draw(layer,k/30.,hip,**kw)
    shift=(pin-anchors['fist'])*weight if pin is not None else O
    for shape,parts in layer.parts.items():
        group=g.parts.setdefault(shape,[])
        for obj in parts:
            group.append((*obj[:9],*(obj[9:12]+shift),*obj[12:]))
    return {name:p+shift for name,p in anchors.items()}


def duel(g,k):
    t=k/30.
    charge=ease(770,800,k)
    bound=ease(800,814,k)
    flinch=bell(k,802,2.11)
    guard=window(k,778,799,803,815)
    arcstep=ease(746,782,k)
    blue=blend(HERO,V(1.859,1.026,1.22),arcstep)
    blue+=V(.68*bound,.28*guard+.064*flinch,.19*bound)
    bh=player(g,k,1,blue,yaw=3.06+1.91*arcstep,guard=guard,hand=1,
              roll=.117*guard,tilt=-.184*flinch,hurt=.16*flinch,
              shut=bell(k,801.3,1.72)*.7,stride=.292*(k-745)*(1.-guard))
    target=(bh['guard']+bh['other_guard'])*.5
    wind=ease(747,770,k)
    hip=blend(TIGER,V(-.316,1.5,1.26),charge)
    hip+=V(-.241*wind-.79*bound,.49*sin(pi*charge),-.3*wind+.41*bound)
    strike=.143+.218*wind+.339*ease(787,800,k)+.245*ease(803,815,k)
    ag=monster(g,k,hip,yaw=.245+1.171*ease(749,791,k),strike=strike,
               stride=.7*sin(k*.332)*(1-guard),bank=-.162*wind+.19*charge,
               pin=target,weight=window(k,790,799.75,802.8,814))
    shadow(g,blue,.52)
    shadow(g,hip,.67)
    player(g,k,0,KING,yaw=.264,guard=.377,smile=.798)
    general.draw(g,t,GUARD,yaw=-.379,scale=.89,turn=.786)
    g.block=(ag['fist'],target)
    impact(g,k,800,target,GOLD,.643)
    if 777<k<799:wake(g,k,hip+UP*.811,V(1,0,1),W,.917)
    if k<767:
        return aim(ag['face']-.167*UP,V(1.62,.56-.046*(k-746),4.12-.029*(k-746)),33.,-.085)
    if k<792:
        return aim(hip+V(.791,.433,.226),V(1.23,-.461,7.69-2.52*charge),40.,.116-.18*charge)
    # The hit stays in focus through guard compression, then tracks the slide.
    mid=blend(ag['fist'],target,.51)
    return aim(mid+V(-.028,.112,-.22),V(.458-.81*bound,.57,3.82-.57*guard+.761*bound),34.8,-.119+.083*bound)


def tower(g,k):
    # Hinged facade panels behind the sword, above the kerb.
    q=V(5.62,2.478,-2.38)
    u=ease(847,865,k)
    for high in (False,True):
        h=5.17 if high else 1.27
        r=s.Rig(g,q+(V(1.91,-.46,-.71)*u if high else O),Z(-.304*u if high else 0.))
        sign=1 if high else -1
        r.add((0,sign*(h+.017),0),(1.79,h,1.25),'273f59',131,m='block')
        for i in range(-2,3):
            r.add((.8*i,sign*(h+.015),1.26),(.032,h,.047),'707986',0,m='block')
        for i in range(8 if high else 2):
            r.add((0,sign*(.05+1.31*i),0),(1.839,.049,1.289),'505962',0,m='block')
        if k>=847:
            r.add((0,0,0),(1.82,.025,1.272),'ff8564' if k<855 else '2b2332',108 if k<855 else 0,m='block')
    if 847<=k<888:
        age=(k-847)/30.
        for i in range(53):
            v=V(-2.2-2.1*cos(i*4),2.1*sin(i*1.7)+1.15,3.184*sin(i*2.6))
            p=q+V(1.766*cos(i),0,1.22*sin(i))+age*(v-4.91*age*UP)
            if p[1]>.02:g.geom('stone',p,V(.073,.156,.087)*(1+sin(i)*.62),'718898',0,X(i+age*6)@Z(4*age))
        cloud(g,k,q+F,k-847,1.88)


def stroke(k):
    return .411*ease(811,827,k)+.37*ease(826,844,k)+.219*ease(846,858,k)


@lru_cache(maxsize=88)
def blade_tip(x):
    f=blend(GUARD,V(1.68,0.,-1.25),ease(814,836,x))
    return general.draw(s.Scene(),x/30.,f,yaw=-.4,scale=.89,slash=stroke(x),
                        stride=.21*sin(x*8/30.))['tip']


def slash(g,k):
    t=k/30.
    tower(g,k)
    rush=ease(814,836,k)
    evade=ease(828,842,k)
    foot=blend(GUARD,V(1.68,0.,-1.25),rush)
    blade=general.draw(g,t,foot,yaw=-.4,scale=.89,turn=.786,slash=stroke(k),stride=.21*sin(t*8))
    tip=blade['tip']
    shadow(g,foot,.87)
    blue=V(2.539-2.63*evade,1.036+.716*sin(pi*evade),1.41+1.09*evade)
    player(g,k,1,blue,yaw=4.69-1.41*rush,roll=.563*sin(pi*evade),
           tilt=-.37*sin(pi*evade),stride=1.1*sin(pi*evade),guard=.308)
    shadow(g,blue,.478)
    agito.draw(g,t,V(-1.353,1.502,1.41),yaw=1.24,strike=.945*(1-ease(814,839,k)))
    player(g,k,0,KING,yaw=.221,smile=.71)
    if 828<k<851:
        prev=tip
        for i in range(1,10):
            q=blade_tip(k-i*.5)
            line(g,prev,q,.062*(1-i*.091),W,108,'log')
            g.spark(q,.114,'b5eeff',.84)
            prev=q
    if 839<k<853:
        point=V(5.62,2.478,-1.12)
        q=blend(tip,point,ease(839,847,k))
        line(g,tip,q,.068,W,108,'log')
        line(g,tip+UP*.066,q+UP*.066,.025,H,108,'log')
        if k>=847:impact(g,k,847,point,W,1.)
    if k<829:
        return aim(foot+UP*(2.61+.55*rush),V(1.77,-.49,7.222-1.11*rush),40.4,-.099)
    if k<844:
        return aim(blue+UP*.65,V(-2.465,.92,5.821),39.4,.133-.32*evade)
    return aim(V(4.726,2.49+ease(849,860,k),-.812),V(-3.12,1.43,6.89),42.33,-.089)


def collapse(g,k):
    t=k/30.
    tower(g,k)
    reach=ease(884,911,k)
    grab=ease(911,932,k)
    crush=ease(928,941,k)
    ascend=ease(933,959,k)
    settle=ease(941,966,k)
    base=blend(V(-.091,1.037,2.5),V(.521,1.173,1.395),ease(860,888,k))
    base=blend(base,V(-1.25,1.04,.25),settle)
    hand=window(k,865,878,890,912)
    strike=window(k,892,905,931,945)
    h=player(g,k,1,base,yaw=-.713-.642*reach+1.56*settle,tilt=-.043+.198*reach-.898*settle,
             roll=-.133*strike,cast=hand,punch=strike,guard=.17,hand=-1,
             shut=.55*bell(k,932,1.44),smile=.536*settle,stride=.47*sin(k*.427)*(1-settle))
    shadow(g,base,.531)
    size=ease(870,885,k)*(.246+.676*reach+.145*grab-.681*ascend)
    core=blend(h['palm']+V(-.086,.167,.159),V(-1.361,1.931,1.25),reach)
    core=blend(core,BLUE,ascend)
    a0=V(-1.433-.616*reach,1.5,1.25)
    hip=blend(a0,core,crush)-UP*.17*grab
    if k<941:
        agito.draw(g,t,hip,yaw=1.31+.957*crush,scale=1.-crush,
                   strike=.42*ease(859,893,k),hurt=ease(903,916,k),
                   bank=.13+.39*grab+crush*1.55)
        shadow(g,hip,.61*(1-crush))
    close=window(k,907,913,927,931)
    ball(g,k,core,size,B,flow=(-1.3+.962*ascend)*(1.-close))
    g.overhead=core
    if k>=905:
        for j in range(61):
            u=(.618*j+.042*k)%1.
            a=j*2.4+u*2.34
            d=V(cos(a),sin(a),.743*sin(5*j))
            q=core+d*(size+(1-u)**1.9*3.23)
            radius=.117*(1-u)*window(k,905,922,934,949)*(1.-close)
            if radius>.003:
                g.geom('stone',q,V(1.,1.65,.71)*radius,('d9ebff','1e1a24','7e91b6')[j%3],0,Y(a)@Z(a))
                line(g,q,q+.418*d,.012,B,108,'log')
        impact(g,k,932,core,B,1.31)
    if k<886:
        u=ease(860,886,k)
        return aim(h['face']+V(-.082,-.145,0.),V(-2.33+.627*u,1.648-.623*u,2.615-.748*u),33.4,.179)
    if k<913:
        return aim(blend(h['face'],core,.62),V(.676,1.567-.667*reach,4.66-.74*reach),39.4,-.217)
    if k<927:
        return aim(h['face']-.131*UP,V(-1.52,.48,2.144),30.7,-.143+.17*grab)
    if k<950:
        return aim(core+.162*UP,V(1.194,1.44-2.37*ascend,6.216+1.65*ascend),39.,-.122)
    return aim(blend(h['face'],core,.348),V(2.62,-1.116,8.78),43.,.029)


def draw(g,k):
    if k<746:return call(g,k)
    if k<814:return duel(g,k)
    if k<860:return slash(g,k)
    return collapse(g,k)
