"""Opening. All shots use a continuous 30 Hz edit clock with half-frame sampling."""
import fighters as ch
from power import *


def _reach(r,j,d,elbow,wrist,regen=1.):
    skin=ch.SKIN[j]
    shoulder=V(.263*d,.433,0)
    r.add(elbow,(.084,.081,.085),skin,147,m='gem')
    if j:
        cuff=blend(shoulder,elbow,.632)
        r.add(shoulder,(.115,.106,.118),ch.TOP[j],150)
        ch._bar(r,cuff,elbow,.092,.084,skin,147,'orb',1.651)
        ch._bar(r,cuff,shoulder,.12,.12,ch.TOP[j],150,'log')
    else:
        r.add((d*.202,.369,.003),(.064,.162,.156),ch.INK,150,Z(-d*.21))
        r.add((d*.184,.369,.005),(.062,.158,.161),ch.CREAM,150,Z(-d*.21))
        r.add(shoulder,(.112,.116,.119),skin,151)
        ch._bar(r,shoulder,elbow,.103,.102,'e9b199',151,'orb',1.348)
    if regen>.01:
        ch._bar(r,elbow,wrist,.085*regen**.5,.081*regen**.5,
                skin if j else 'e5b199',147 if j else 151,'orb',1.396)


def _palm(r,j,d,open_amount=1.,fire=0.):
    """The wrist is at local origin. Four rays fan from a curved knuckle line."""
    tone=ch.SKIN[j]
    r.add((0,.076,0),(.106,.127,.054),tone,147)
    r.add((-.056*d,.07,.016),(.058,.084,.046),tone,147,Z(.241*d))
    tips=[]
    for i in range(4):
        lift=open_amount
        if fire and i>1:lift*=.21
        spread=(-.34,-.084,.173,.475)[i]*lift
        q=r.joint(((i-1.5)*.049*d,.158-.008*abs(i-1.4),.006),
                  Z(-d*spread)@X(.995*(1-lift)-.08*lift))
        length=(.081,.088,.081,.069)[i]
        for nlink in range(3):
            w=.025-.0023*nlink
            q.add((0,.45*length,0),(w,.762*length,w),tone,147,m='gem')
            bend=(1.-lift)*(1.183 if nlink==0 else .796)+.082*lift
            q=q.joint((0,length,0),X(bend))
            length*=.792
        tips.append(q.p)
    thumb=r.joint((-.071*d,.063,.012),Z(d*(.25+.972*open_amount))@X(.68-.45*open_amount))
    thumb.add((0,.041,0),(.036,.066,.034),tone,147,m='gem')
    thumb.add((d*.011,.108,.006),(.029,.059,.028),tone,147,Z(-.246*d),m='gem')
    if not j:
        for i in (-1,1):
            ch._bar(r,(-.055,.105+.011*i,.051),(.04,.097+.011*i,.051),.002,.002,'9b594f',126)
    return r.world((0,.089,.057)),tips


def _body(g,k,j,p,rot,headrot,anger=1.,shut=0.,smile=0.,step=0.,hurt=0.):
    t=k/30.
    g.actors.append(p)
    if j:g.ice=p
    else:g.flame=p
    g.mood[j]=V(shut,smile,anger,hurt)
    root=s.Rig(g,p,rot)
    ch._torso(root,j,.18+.37*step)
    for d in (-1,1):ch._leg(root,j,d,d*step,0.)
    neck=root.joint((0,.941,.013),headrot)
    ch._head(neck,t,j,hurt,.54,smile,.46)
    return root,neck


def release(g,k):
    g.setting='black'
    u=ease(0,19,k)
    flick=ease(14,23,k)
    root,head=_body(g,k,1,V(0,1,0),Y(.465),Y(-.062*u)@X(.134-.14*u),.87)
    ch._arm(root,1,1,False,-.496,0.,0.,0.,0.,0.,0.)
    wrist=V(-.156,.476+.087*u,.536+.127*flick)
    elbow=ch._bend(V(-.263,.433,0),wrist,V(-.746,-1.,-.25),.351)
    _reach(root,1,-1,elbow,wrist)
    joint=root.joint(wrist,Y(.717)@Z(-.267-.541*flick))
    _,tips=_palm(joint,1,-1,.541+.459*flick,1.)
    p=blend(tips[0],tips[1],.51)+F*.092
    eye=head.world((-.144,-.042,.311))
    g.spark(eye,.036,B,.813,1)
    g.spark(eye,.007,B,.86,3,.06,13.)
    power=ease(7,22,k)
    p+=F*.36*ease(22,25,k)
    ball(g,k,p,.053*power+.224*ease(22,25,k),P,lit=False)
    if power:
        for i in range(9):
            a=i*2.4+.054*k
            d=V(cos(a),sin(a),-.47)
            q=p+d*(.112+.247*sin(i*3.4)**2)
            if i%3==1:bolt(g,k/30,p,q,P,.007*power,.054,i)
            g.spark(p,.019*power,P,.24*power,3,a,10.)
    for i in range(11):
        a=2.4*i
        d=V(cos(a),sin(a),0)
        line(g,V(0,1.6,-2.)+d*1.32,V(0,1.6,-3.5)+d*4.65,.022*u,'4e1abb',108)
    g.flash=.878*ease(22.4,24,k)
    return aim(blend(eye,p,.556*u),V(.012-.256*u,.042+.127*u,.314+1.612*u),
               34.2,-.185+.141*u,.121+.439*u)


def _sky(g,k):
    g.setting='black'
    g.geom('block',V(0,0,-4.),V(13,15,.081),'ad0011',125)
    for j in range(34):
        x=(j-16)*.261
        h=.51+.432*sin(j*13.46)**2+.189*cos(j*5.136)
        g.geom('block',V(x,h-1.081,-2.176),V(.133,h,.131),'0e0517',133)


def _reveal(g,k):
    _sky(g,k)
    u=ease(58,73,k)
    root,head=_body(g,k,0,V(0.,1.,0.),Y(-.073),X(.316-.342*u),1.,.74*(1-u))
    wrist=V(-.21,.682-.115*u,.496)
    _reach(root,0,-1,V(-.431,.475,.269),wrist)
    _palm(root.joint(wrist,Z(-1.392)@Y(2.788)@X(.21)),0,-1,.72)
    for d in [-1,1]:
        eye=head.world((d*.14,-.044,.315))
        g.spark(eye,.023,H,.64*u,3,0.,5.7)
    return aim(head.world((.01,-.082,.35)),V(-.059+.016*u,.044,.729+.074*u),33.2,.019,.177)


def _side(g,k):
    _sky(g,k)
    u=ease(74,87,k)
    for d in (-1,1):
        v=ease(73 if d==-1 else 77,86,k)
        wrist=V(.553-.578*v+.109*d,1.247-.142*d+.185*v-.029*d*v,.051-.112*d)
        elbow=wrist+V(.992,.348-.175*v,0.)
        ch._bar(s.Rig(g),wrist,wrist+(elbow-wrist)*.46,.089,.078,'e5b199',151,'orb',1.28)
        ch._bar(s.Rig(g),wrist+(elbow-wrist)*.28,elbow,.104,.091,ch.SKIN[0],147,'orb',1.25)
        _palm(s.Rig(g,wrist,Z(2.79-1.036*v)@Y(.196*d)),0,d,.053+.694*v)
    return aim(V(.048,1.377,.071),V(.046,.019,1.301+.163*u),34.6,-.063,.277)


def _brace(g,k,p,yaw,tilt,roll,stride,guard,flinch):
    front=k<136
    push=ease(109,129,k)
    rot=Y(yaw)@Z(roll)@X(tilt)
    root,head=_body(g,k,0,p,rot,X(.164-.112*push)@Y(.164-.152*push),
                    1.,bell(k,148,2.1),step=stride,hurt=.256*flinch)
    touches=[]
    for d in (-1,1):
        # In the contact shot local +Z points down the line of incoming fire.
        spread=.472-.037*push if front else .263
        centre=V(d*spread,.461+.061*push+.037*d,.429+.323*push-.134*flinch)
        orient=Z(-d*(.407 if front else .19))@Y(-d*.093)
        if not front:
            orient=rot.T@Y(-pi*.5)@Z(-d*.215)
            centre=rot.T@V(-.784+.137*flinch,.533+.058*d,.236*d)
        wrist=centre-orient@V(.0,.09,.057)
        elbow=ch._bend(V(.263*d,.433,0),wrist,V(.527*d,-.94,-.415),.35)
        regen=1.-ease(217,223,k) if d==1 else 1.
        wrist=blend(elbow,wrist,regen)
        _reach(root,0,d,elbow,wrist,regen)
        palm=root.world(elbow)
        if regen>.01:
            palm,_=_palm(root.joint(wrist,orient*(1.434 if front else 1.106)*regen),0,d,.705+.295*push)
        touches.append(palm)
    return dict(face=head.world((0.,-.048,.321)),guards=touches)


def _thrust(g,k):
    _sky(g,k)
    u=ease(109,135,k)
    pose=_brace(g,k,V(0.,1.,0.),-.291+.291*u,.042,.111-.069*u,.0,1.,0.)
    for q in pose['guards']:
        g.spark(q+UP*.074,.29,'ff3355',.123)
    target=blend(pose['face'],blend(*pose['guards'],.5),.527)
    return aim(target,V(-.325+.432*u,-.071-.019*u,1.952-.318*u),42.,.062-.089*u,.141)


def _damage(g,k,pos):
    u=ease(243,258,k)
    root,head=_body(g,k,0,pos,Y(-.67)@Z(-.295-.032*u)@X(.26+.071*u),
                    X(.012-.418*u)@Y(.105),.937,.42-.23*u,step=.29,hurt=.72)
    g.mood[0]=V(.4-.19*u,0.,.96,1.72)
    # One arm hangs. The other elbow rests against the fractured wall.
    _reach(root,0,-1,V(-.439,.176,.131),V(-.501,-.115,.259))
    _palm(root.joint((-.501,-.115,.259),Z(2.91)),0,-1,.26)
    _reach(root,0,1,V(.575,.562,-.078),V(.739,.29,.041))
    ch._hand(root.joint((.739,.29,.041),Z(-2.9)),0,1,0.,0.,0.)
    for j in range(9):
        a=V(-.184+.033*j,.287+.139*sin(j*5),.20)
        ch._bar(root,a,a+V(.076,.041,.003),.012,.008,'58232b',150,'log')
    return aim(pos+V(.021,.429+.077*u,.09),V(-1.601,1.808-.513*u,2.811-.337*u),37.,.16,.38)

def _wall(g,k):
    pos=V(8.,.99,0.)
    wall=pos+V(.746,.0,-.585)
    for y in range(-2,6):
        for x in range(-2,3):
            q=wall+V(.0,y*.64,x*.899)
            g.geom('block',q,V(.144,.314,.443),'4c3841',109)
    if k<236:return
    u=ease(236,258,k)
    for i in range(43):
        pt=wall+V(-.149,.398,.676)
        d=V(0.,sin(i*2.4),cos(i*2.4))
        for j in range(3):
            dest=pt+d*(.251+.16*sin(i*3+j))+UP*.078*sin(i*j)
            line(g,pt,dest,.012,'1d0d1b',133,'log')
            pt=dest
        size=.035+.164*sin(i*53.76)**4
        a=V(-1.16-.68*sin(i*5),-.98+size*.42,-1.824+2.75*sin(i*2.4))
        g.geom('block' if i%4 else 'stone',pos+a,V(size,.66*size,1.52*size),'4d4445' if i%3 else '6d6059',132,Z(i)@Y(2.41*i))
        g.geom('block',pos+V(a[0],-.966,a[2]),V(size*1.22,.003,1.78*size),'221c25',132,Y(2.41*i))
        g.spark(pos+a+UP*(.103+.891*((i*.671+.042*k)%1)),.053,'ffab45',.842,3,1.324,2.51)
    n.light(g,pos+V(-.809,1.44,-.754),1.92)
    g.spark(pos+V(-.637,1.406,-1.34),2.378,'ff9a45',1.03,1)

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
    heal=ease(241,253.5,k)
    guard=a*(1.-ease(216,233,k))
    pos=V(-3.+skid+3.32*snap,.99-.087*guard+.68*sin(pi*snap),0)
    rooftop(g,k,pos[0])
    lost=ease(217,223,k)*(1-heal)
    yaw=-1.23+.53*(1-a)+.891*ease(223,244,k)-.34*heal
    tilt=.18*a-.321*recoil+.27*snap-.14*heal
    roll=-.131*guard-.463*sin(pi*snap)
    stride=.571*guard+.41*snap
    if k<223:
        red=_brace(g,k,pos,yaw,tilt,roll,stride,guard,recoil)
    else:
        red=player(g,k,0,pos,yaw=yaw,guard=guard,hand=1,lost=lost,
          tilt=tilt,roll=roll,hurt=.27*recoil+.58*sin(pi*snap),shut=bell(k,225,6),
          smile=.38*heal,stride=stride)
    palm=blend(*red['guards'],.5)
    radius=1.94+.319*recoil+.196*sin(.14*k)+.97*ease(201,222,k)
    age=k-146
    if k<227:
        gap=2.63*(1-ease(135,146,k))**.66
        # The two open palms form a chord. Solve for the centre so the
        # animated ball surface meets both contact points as the radius changes.
        chord=red['guards'][0]-palm
        depth=max(.01,radius**2-float(chord@chord))**.5 if k<217 else radius-.012
        origin=palm-R*(depth+gap)
        if 146<=k<217:g.palm_gaps=tuple(abs(s.np.linalg.norm(h-origin)-radius) for h in red['guards'])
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
        u=ease(136,146,k)
        return aim(pos+V(-2.918+1.292*u,.717,0.),V(.68-1.38*u,1.14-.22*u,10.11-2.84*u),45.,.091)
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
    if k<240:
        return aim(pos+V(-.53,.024,0),V(-1.17,1.33,7.317-1.35*snap),39.,-.131)
    wound=blend(red['elbow'],red['fist'],heal)
    if k<254:
        c='98273b' if k<242 else '53ffd3'
        g.geom('orb',wound,max(.018,.104*(1-heal)),c,140)
        for i in range(17):
            v=V(.194*cos(i*2.4+k*.113),-.35*(i*.738%1),.167*sin(i*2.4+k*.113))
            g.spark(wound+v*(1-heal),.096,c,.69)
        g.spark(wound,.52,'55ffd9',.46*sin(pi*heal))
    return aim(blend(red['face'],wound,.44-.13*heal),V(-1.09+.44*heal,.566-.24*heal,3.11-.38*heal),37.,.064*(1-heal))

def aftermath(g,k):
    # Reverse angle after the aerial detonation. Only this shot uses the wall.
    pos=V(8.,.99,0.)
    u=k-1200.
    t=243.+.49*u
    rooftop(g,0,-3.)
    _wall(g,t)
    g.flash=.96*(1.-ease(1200,1208,k))
    for i in range(2):
        cloud(g,k,pos+V(-.83+.517*i,.34,.83-.68*i),1.84*u+7.+4.*i,.67,'957568',V(-1.,.68,-.33))
    return _damage(g,t,pos)

def draw(g,k):
    if k>=1200:return aftermath(g,k)
    if k<25:return release(g,k)
    if k<58:
        import breach19
        return breach19.draw(g,1092.+(k-25)*.36)
    if k<74:return _reveal(g,k)
    if k<88:return _side(g,k)
    if k<109:
        import breach19
        return breach19.draw(g,1103.88+(k-88)*(1112.-1103.88)/21.)
    if k<136:return _thrust(g,k)
    return defend(g,k)
