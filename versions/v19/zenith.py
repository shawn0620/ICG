"""The last eight beats of the aerial exchange. k is the 30 Hz edit clock."""
from math import sin, cos, pi, exp
import fighters as ch
import general
import slime as s
import night as n
from power import B, H, P, W, player, ball, wake, impact, cloud
from slime import V, O, X, Y, Z, blend, line, smooth as ease, window
from night import UP, R, F, aim, bell

SOURCE=V(-1.25,1.04,.25)
BLUE=V(0.,6.18,-.7)
UPPER=V(1.272,5.322,.354)
BURST=UPPER+UP*1.98
SKIN=ch.SKIN[1]


def _reach(r,d,elbow,wrist):
    shoulder=V(.263*d,.434,0.)
    r.add(shoulder,(.115,.113,.121),ch.TOP[1],150)
    r.add(elbow,(.086,.09,.087),SKIN,147,m='gem')
    cuff=blend(shoulder,elbow,.589)
    ch._bar(r,blend(shoulder,elbow,.381),elbow,.088,.088,SKIN,147,'orb',1.49)
    ch._bar(r,cuff,shoulder,.121,.119,ch.TOP[1],150,'log',1.063)
    ch._bar(r,cuff,blend(cuff,shoulder,.073),.124,.122,ch.HEM[1],150,'log',1.71)
    ch._bar(r,elbow,wrist,.085,.077,SKIN,147,'orb',1.42)


def _actor(g,k,hip,lift=None,spread=0.):
    """Reuse the same character mesh, with bespoke shoulder and finger poses."""
    launch=lift is not None
    t=k/30.
    aim_up=.152*(1-lift) if launch else -.083
    root=s.Rig(g,hip,Y(-.087 if launch else .009))
    g.actors.append(hip)
    g.ice=hip
    smile=.21 if launch else .16+.822*ease(1113,1127,k)
    g.mood[1]=V(.914*bell(k,1110,2.2),smile,.701 if launch else .127,0.)
    ch._torso(root,1,.11)
    head=root.joint((0,.941,.013),X(aim_up)@Y(.086 if launch else .201*(1.-ease(1105,1123,k))))
    ch._head(head,t,1,0.,.68,smile,0.)
    for d in (-1,1):ch._leg(root,1,d,.174*d if launch else .0,0.)
    if launch:
        ch._arm(root,1,1,False,0.,0.,.772,0.,0.,0.,0.)
        wrist=blend(V(-.401,.318,.376),V(-.415,1.049,.221),lift)
        elbow=ch._bend(V(-.263,.434,0),wrist,V(-1.,-.79,.6),.354)
        _reach(root,-1,elbow,wrist)
        joint=root.joint(wrist,X(.218*(1-lift))@Y(-.577)@Z(.075-.11*lift))
        joint.add((0,.08,0),(.093,.112,.064),SKIN,147)
        for j in range(3):
            sub=joint.joint((-.016-j*.043,.159,.0),X(1.21-.113*j))
            for i in range(3):
                sub.add((0,.019,.0),(.022,.045-i*.006,.024),SKIN,147,m='gem')
                sub=sub.joint((0,.048-i*.008,0),X(1.31))
        joint.add((.04,.127,.059),(.032,.072,.031),SKIN,147,Z(.593)@X(.436),m='gem')
        joint.add((.039,.184,-.005),(.031,.085,.032),SKIN,147,m='orb')
        joint.add((.038,.264,.0),(.024,.058,.023),SKIN,147,X(.029),m='orb')
        return joint.world((.038,.322,.003))
    for d in (-1,1):
        wrist=blend(V(.398*d,-.111,.141),V(.871*d,.155,.049),spread)
        elbow=ch._bend(V(.263*d,.434,0),wrist,V(0.,-1.,-.476),.346)
        _reach(root,d,elbow,wrist)
        ch._hand(root.joint(wrist+V(.074*d,.005,.02),Z(-d*1.447)@Y(-.993*d)),1,d,1.,0.,0.)
    return head.world((0.,-.048,.322))


def _red(k):
    u=ease(1017,1057,k)
    v=ease(1042,1110,k)
    return blend(V(-1.649,2.532,.431),V(-1.65,6.879,-.184),u)+V(4.18*v,.375*sin(pi*v),.367*v)


def _release(g,k):
    g.setting='sky'
    lift=ease(973,1003,k)
    tip=_actor(g,k,SOURCE,lift)
    point=tip+.128*UP
    if k>=1017:
        point=_red(k)
        wake(g,k,point,UP,H,.212)
    power=ease(971,981,k)
    if 973<=k<991:
        for i in range(15):
            u=(k*.077+i*.618)%1
            d=V(cos(i*2.4),sin(i*2.4),.314*cos(i))
            q=point+d*(.103+.581*u)
            line(g,q,q+d*.117,.009,H,108,'log')
    ball(g,k,point,.115*power,H,1)
    ball(g,k,BLUE,.384,B,-1,False)
    impact(g,k,1017,tip,H,.406)
    if k<982:
        return aim(blend(SOURCE+V(-.15,.771,.18),point,.368),
                   V(-.383+.111*lift,.163,1.947+.488*lift),36.4,.124-.051*lift,.36)
    u=ease(982,1016,k)
    pull=ease(1017,1029,k)
    return aim(SOURCE+V(-.168,.924+.174*u+.539*pull,.134),
               V(-.349+.542*u,-.548-.554*u-1.245*pull,2.309+.74*u+.346*pull),
               34.6,.084-.08*u,.43)


def _watch(g,k):
    g.setting='air'
    u=ease(1029,1046,k)
    head=player(g,k,0,V(4.17,1.114,.401),yaw=-.543-.303*u,tilt=-.096-.194*u,
                smile=.54*(1-u),guard=.42)
    eye=head['face']+Y(-.543-.303*u)@V(.139,.024,.0)
    g.spark(eye+F*.022,.043,H,.39,1)
    return aim(eye,V(.194-.202*u,.096-.094*u,.292+.338*u),37.6,.184-.109*u,.123)


def _flight(g,k):
    g.setting='street'
    g.geom('block',V(0,-.218,0),V(26,.112,37),'4c4751',132)
    run=ease(1047,1079,k)
    kick=ease(1080,1102,k)
    # The guardian rises from screen right. A second launch, from the left,
    # puts the fist against the jaw while the two spheres are still apart.
    giant=V(5.778-3.757*run+5.191*kick,.032+2.929*run-2.66*kick,
            -.84+1.118*run-2.95*kick)
    joint=general.draw(g,k/30.,giant,yaw=-1.198+.35*kick,scale=.825,
                       stride=k*.245,slash=.174+.377*run+.44*kick,guard=.36*run,
                       turn=1.471*run,hurt=ease(1080,1087,k))
    if k<1065:
        cloud(g,k,V(5.718,.157,-.76),k-1047,1.21)
        for i in range(42):
            a=i*2.4
            dt=(k-1047)/30
            p=V(5.78,.13,-.84)+V(3*cos(a),3.7+.17*(i%11),3*sin(a))*dt-UP*7.3*dt*dt
            g.geom('stone',p,.083,'464053',1,X(a))
    if k<1083:wake(g,k,giant+UP*1.49,V(-.584,1.,0.),'c5c6d9',1.11)
    rise=ease(1059,1080,k)
    contact=joint['face']+V(-.897,-.601,.178)
    blue=blend(SOURCE,contact,rise)
    blue=blend(blue,UPPER,kick)+V(-.98*sin(pi*rise),.435*sin(pi*kick),.0)
    fist=window(k,1071,1080,1084,1096)
    act=player(g,k,1,blue,yaw=1.571-1.573*kick,tilt=-.194*sin(pi*rise),
               stride=.63*sin(pi*rise),punch=fist,guard=.313*(1.-fist),hand=1,smile=.131+.48*kick)
    if 1060<=k<1080:wake(g,k,blue,V(.64,1.,0.),B,.653)
    if 1075<k<1086:
        g.spark(act['fist'],.232,B,.754)
    impact(g,k,1080,act['fist'],B,1.513)
    if k<1095:ball(g,k,_red(k),.139,H,1,False)
    ball(g,k,BLUE,.401,B,-1,False)
    if k<1057:
        u=ease(1047,1057,k)
        return aim(joint['face']-.53*UP,V(-.51-.716*u,1.85-2.32*u,3.541+1.516*u),45.3,.22-.324*u,.51)
    if k<1074:
        u=ease(1057,1074,k)
        return aim(V(.681,4.598+.513*u,-.214),V(.193-1.384*u,-3.724+.785*u,8.314-1.822*u),48.,.076-.186*u,.22)
    if k<1094:
        u=ease(1074,1080,k)
        focus=blend(act['fist'],joint['face'],.392)
        return aim(focus+V(.056,-.274,.0),V(.836-.877*u,2.412-.915*u,4.523-1.816*u+5.29*kick),
                   43.9,-.17+.311*u-.26*kick,.29)
    u=ease(1094,1107,k)
    challenger=player(g,k,0,V(5.841,4.563+1.14*sin(pi*u),-1.758),
                      yaw=-1.24,guard=.657,cast=.452,roll=.17,stride=1.)
    ball(g,k,_red(k),.137,H,1,False)
    return aim(blend(joint['face'],challenger['face'],.522),V(-2.34+1.86*u,2.61,5.687+1.29*u),42.,.113,.51)

def _pair(k):
    sweep=ease(1135,1158,k)
    rise=ease(1148,1161,k)
    close=ease(1156,1162,k)
    theta=3.24*sweep+.213*sweep*rise
    reach=(1.284-.479*rise)*(1.-close)
    delta=V(reach*cos(theta),.107*sin(theta*2),.597*sin(theta)*reach)
    # Both paths clear the eyes as they cross the plane of the face.
    center=UPPER+UP*(.342+1.638*rise+1.228*sin(pi*sweep)**2)
    return center-delta,center+delta


def _merge(g,k):
    g.setting='sky'
    spread=ease(1111,1136,k)
    face=_actor(g,k,UPPER,spread=spread)
    pull=ease(1122,1138,k)
    tilt=ease(1141,1162,k)
    b,h=_pair(k)
    b=blend(BLUE,b,ease(1107,1129,k))
    h=blend(_red(1107),h,ease(1107,1129,k))
    ball(g,k,b,.336-.051*tilt,B,-1,False)
    ball(g,k,h,.131+.022*tilt,H,1,False)
    if k<1128:
        eye=face+V(.147,.008,.007)
        g.spark(eye,.04,B,.71,1)
        g.spark(eye,.012,'4ffbff',.67,3,0.,11.)
    if 1136<k<1162:
        for j in range(7):
            u=k-j*.391
            if u<1135:continue
            old=_pair(u-.391)
            new=_pair(u)
            for i,c in enumerate((B,H)):
                line(g,new[i],old[i],.031*(1-j/8),c,108,'log')
    if k>1158:
        n.bolt(g,k/30.,b,h,'ea89ff',.014,.102,2)
    g.overhead=b
    drift=ease(1107,1118,k)
    height=.646+.324*tilt+.211*sin(pi*ease(1135,1158,k))**2
    target=blend(face+UP*(.352*(1.-drift)+.025),UPPER+UP*height,pull)
    return aim(target,V(.19*(1-drift),-.176-.866*pull,1.777-.421*drift+2.791*pull+.434*tilt),
               36.6,-.074*(1.-drift),.271+1.1*(1.-drift))


def _falling_city(g,k,age):
    # Buildings break into independent slabs starting at the exposed storey.
    g.geom('block',V(0,-.14,0),V(29,.14,31),'292939',132)
    for side in (-1,1):
        for i in range(10):
            z=6.231-4.248*i
            x=BURST[0]+side*(6.043+1.462*cos(i*2.6)+.463*i)
            base=V(x,0,z)
            u=s.unit(base-BURST)
            floors=6+(i*59+(side+1)*3)%10
            dt=age-(.033*abs(z)+.023*abs(x-BURST[0]))
            for floor in range(floors):
                y=.56+floor*1.122
                frac=max(.0,dt-.048*abs(y-6.5))
                p=base+UP*y
                sideforce=frac*frac*(2.58+4.47*abs(sin(i*9.71+floor)))
                p+=V(side,.44*sin(floor*8.5),u[2]*1.69)*sideforce
                p[1]-=min(y-.19,frac*frac*4.62)
                angle=-side*frac*(.68+.61*cos(i*3.1+floor*.6))
                rig=s.Rig(g,p,Z(angle)@Y(.144*i+.471*frac)@X(.29*frac))
                rig.add(O,(1.75,.465,1.847),'484954' if i%2 else '373748',131,m='block')
                rig.add((0,.496,0),(1.861,.075,1.9),'524960',1,m='block')
                for d in (-1,1):
                    rig.add((1.728*d,.0,1.834),(.112,.55,.112),'77728b',1,m='block')
                if .036<frac<.698:
                    for j in range(3):
                        d=V(-side,1.01*j-1,1.32*sin(floor+j))
                        q=p+d*(1.839+.3*j+3.79*frac)
                        g.geom('stone',q,V(.12,.281,.149),'4c4261',1,Z(floor+1.1*j+frac*7.))
                        g.spark(q,.179,'f86bff',.393,3,angle,1.761)
    for i in range(28):
        x=i*1.87-24
        h=2.81+3.68*(.52+.47*cos(i*5.74))
        g.geom('block',V(x,h,-14-abs(sin(i))*4),V(.948,h,1.41),'51456a',131)


def _eruption(g,k):
    g.setting='sky'
    age=(k-1162)/30.
    u=ease(1163,1199,k)
    core=.341+5.94*(1-exp(-age*1.71))
    if k<1169:
        _actor(g,k,UPPER,spread=1.)
        for group in g.parts.values():
            for i,v in enumerate(group):
                group[i]=(*v[:12],.062,.002,.104,133)
    if k>=1167:_falling_city(g,k,age)
    if k<1167:
        g.geom('block',BURST-F*2,V(25,18,.12),'fff4ff',133)
        g.spark(BURST,.161,P,1.4,3,.0,34.)
    ball(g,k,BURST,core,P,flow=0)
    g.spark(BURST,core*2.74,'e75eff',.736)
    if k>=1165:
        # A hot expanding front overtakes the first implosion and peels the
        # facades apart. Leave an irregular violet corona visible at the edge.
        g.geom('orb',BURST+F*(core*.307),core*.782,'ffd2ff',133,Z(age*1.42))
        for j in range(23):
            theta=2.4*j+age*.41
            d=V(cos(theta),sin(theta),.0)
            p=BURST+core*(d*(.67+.18*sin(4.87*j+age*3.11))+F*.342)
            g.geom('stone',p,core*V(.276,.37+.173*sin(j),.315),
                   'fd56ff' if j%3 else 'fcddff',106,Z(theta-pi/2))
            g.spark(p+F*core*.511,core*.62,'ffafff',.83)
        radius=core+.3+5.15*age
        for j in range(3):
            rot=X(1.466+.088*j)@Z(.04*j+age)
            n.ring(g,BURST-UP*(j*.39),radius*(1.-.051*j),
                   'fff3ff' if not j else 'db5bff',rot,108)
    # The radial fireball grows through the surrounding buildings. Its rim and
    # the shock on the ground propagate separately, with a brief white flash.
    for i in range(66):
        a=i*2.4
        d=V(cos(a),sin(a),.46*sin(i*9.36))
        q=BURST+d*core*(.867+.122*sin(2.45*i+age*7.44))
        g.geom('orb',q,core*(.083+.089*abs(cos(i*6.83))),P if i%3 else 'ffa0fb',106,X(a+age))
        g.spark(q,core*.433,'e051ff',.61)
        if i%6==0 and k>=1165:
            n.bolt(g,k/30.,q,q+d*(.608+2.613*u),'f1b5ff',.032+.032*u,.39+u,i)
    for i in range(86):
        a=i*2.4
        d=V(cos(a),.568*sin(i*8.4),sin(a))
        r=core+(.19+age*8.61)*(.151+(i*.582)%1)
        q=BURST+d*r-UP*(3.24*age*age)
        line(g,q,q+d*(.081+1.96*age),.017+age*.024,P if i%3 else W,108,'log')
        if i%2:
            g.geom('stone',q,V(.14,.18,.362)*min(1,age*2.74),'191222',1,Z(a+age*9))
        g.spark(q,.085+age*.34,'eeacff',.63,1)
    if k>=1168:
        for i in range(68):
            a=i*2.4
            q=BURST+V(cos(a),0.,sin(a))*(age*9.71+.842*sin(i*4.3))
            q[1]=.35+age*.571
            g.spark(q,age*1.61,'ae89c7' if i%3 else '624075',.67,6,a)
    g.flash=.237*bell(k,1162,2.1)+.711*bell(k,1167,1.637)
    if k<1167:
        return aim(UPPER+UP*(.997+.139*age),V(0.,-1.,4.767+.281*age),36.6,.0,.27)
    target=BURST-UP*(.157+1.61*u)
    return aim(target,V(-1.812+4.172*u,3.318+4.278*u,6.173+15.55*u),51.3,-.089+.141*u,.263)


def draw(g,k):
    if k<1029:return _release(g,k)
    if k<1047:return _watch(g,k)
    if k<1107:return _flight(g,k)
    if k<1162:return _merge(g,k)
    return _eruption(g,k)
