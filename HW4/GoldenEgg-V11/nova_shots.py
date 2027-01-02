"""Golden Egg II. Timings use the finished 30 Hz screen clock throughout."""
import goldcut as G
from goldcut import H,F,C,S,V,W,Y,X,Z,u,e,mix,gate,look,glow,up,np,sin,cos,pi,exp
def clock(i):
    if i<644:return G.when(i)
    if i<852:return 9.733+.02*u(i,644,852)
    return 36.52+.37*u(i,978,1133)
def scene(t):
    i=G.N;T=G.T;H.NOW_[0]=t
    F.LOOK.clear();F.LOOK.update(H.atmosphere(4.91));F.LOOK.update(dof=.115)
    g=C.newscene(t);g.clock=T
    if i<112:
        cam=G.start(g,T)
        F.LOOK['world']=(.18,.10,.24,.14*(1-e(i,21,64)))
    elif i<155:
        g,*shot=H.stage(t);cam=shot[:4]
        v=u(i,112,154)
        relic(g,T,W(6.65*v*v,1.93+4.16*sin(v*pi*.87),1.31-.65*v),.92)
    elif i<308:cam=G.catch(g,T)
    elif i<852:cam=siege(g,i)
    else:cam=aftermath(g,i)
    S.VIEW[0]=cam[0]
    return g,*cam,1.,1.
def relic(g,t,p,k=1.,fault=0,spread=0,power=0,split=0):
    if k<.005:return
    intro=1-e(t,1.48,2.94)
    # Two nested orrery arcs and eight ray finials fold into the gold when caught.
    shine=(.35+.65*intro)*(1-e(t,8.9,9.97))+.43*gate(t,32,32.53,33.55,33.82)
    M=Z(.085*sin(t*4.1))@Y(.66*t) if t<30 else Y(.26*(1-e(t,32.64,33.62)))
    radius=.518*k
    rgb=''.join('%02x'%int(255*min(1,max(0,q))) for q in (fault,spread,power))
    for sign in ([0] if split<=0 else [-1,1]):
        delta=V(-.4*sign*split,sign*.86*split-.37*split**2,-.19*split)*k
        g.geom('orb',p+delta,V(1,1.31,1)*radius,rgb,110 if not sign else (111 if sign>0 else 112),Z(-sign*split*.79)@M)
    if shine>.001:
        for ring in range(2):
            B=Z(.52-ring*1.26+t*.18)@X(.16+ring*.89+.45*sin(t*2))
            r=(.73+.11*ring)*k
            def point(v,scale=1):return p+B@V(r*cos(v)*scale,r*sin(v)*scale,0.)
            for j in range(68):
                a=2*pi*j/68+t*(.63-ring)
                if j%17<2:continue
                S.line(g,point(a),point(a+.095),.0115*k*shine,'ffdc76',7,'log')
                if j%17==9:
                    g.geom('gem',point(a),V(.052,.132,.034)*k*shine,'fff0a3',7,B@Z(a-pi/2))
                    glow(g,point(a),.19*k,'ffe799',.87*shine)
                elif j%2==0:S.line(g,point(a),point(a,1.045),.008*k*shine,'ffcf4f')
    for j in range(32):
        h=t*(1.1+j%3)+j*2.4
        q=p+V(.8*cos(h),1.91*((j*.37+t*.42)%1)-.955,.78*sin(h))*k
        g.spark(q,(.021+.018*(j%3))*k,'ffdd69',1.2+.9*sin(h*2))
    g.lamps.append((p,k*4.,V(1.,.42,.045)))
    glow(g,p+V(0,0,-.21),1.02*k,'ffab21',.16+.135*intro)
    for j in range(7):
        h=t*2.2+j*2.399
        glow(g,p+M@V(radius*.93*cos(h),radius*1.19*sin(h),.18*k),.12*k,'ffedad',.7+.63*cos(h))
    if t<1.97:
        f=gate(t,.54,.85,1.1,1.94)
        for j in range(48):
            a=j*2.4+t*.35
            ray=V(cos(a),sin(a),0)
            base=p+V(0,0,-.63)
            S.line(g,base+ray*.69,base+ray*(.86+(.22+.76*(j%5)/5)*f),.009*f,'ffdd70')
        glow(g,p+V(0,.14,-.8),2.32,'ffca56',.34*f)
G.egg=relic

def flash(g,q,w,sign):
    glow(g,q,.94,'ffab48',w)
    for j in range(19):
        a=j*2.4
        d=V(cos(a)*sign,sin(a),.27*sin(j*7))
        S.line(g,q+d*(.24+.9*(1-w)),q+d*(.32+.9*(1-w)+(.32+.24*(j%4))*w),.023*w,'fff1a6' if j%2 else 'ffa442')
def zap(g,p,d,energy,seed):
    q=p
    for j in range(1,12):
        f=j/11
        k=sin(seed*731+j*7.92)
        b=p+V(d*f*1.85,(.118*k+.066*sin(3.1*j+seed))*(.75+f)+.18*f,.042*f)
        S.line(g,q,b,.016*energy,'ff46a1',7,'log')
        S.line(g,q+V(0,0,.023),b+V(0,0,.023),.008*energy,'fff6fa',7,'log')
        if j in (2,5,8):
            r=b
            for h in range(3):
                v=r+V(d*.095,.126*k+.076*sin(h*2+j),.012)
                S.line(g,r,v,.012*energy,'ffc8fc',7,'log');r=v
        q=b
# Six touch first, then the lower ring, upper ring and cap fold over
# the last visible gap. The two rebounding attackers come round a second time.
slots=[]
for m,(n,r,y) in enumerate(((9,1.74,.71),(8,1.50,1.69),(6,1.09,2.68),(1,.0,3.33))):
    for j in range(n):
        a=2*pi*j/n+.13*(m%2)
        slots.append((m,a,V(sin(a)*r,y,cos(a)*r)))
priority=[3,6,4,5,11,15,2,7,12,14,19,21,13,20,10,16,18,22,1,8,9,17,0,23]
attackers=[6,10,4,17,1,2,14,12,22,20,9,15,7,23,11,5,19,3,16,13,21,0,8,18]
hits=[699,708,716,720,726,729,733,736,739,741,743,745,747,749,751,752,754,755,757,758,760,762,764,767]
def bluebody(g,p,k,M,sq):
    A=M@np.diag([k/sq**.5,k*sq,k])
    g.geom('jelly',p,V(.93,.8,.875),'18b6fd',41,A)
    for s in (-1,1):
        g.geom('orb',p+A@V(s*.43,.76,-.12),V(.14,.34,.13),'70d8ff',244,A@Z(-s*.42))
        g.geom('orb',p+A@V(s*.74,-.11,.426),V(.19,.145,.18),'65c8ff',244,A)
    g.geom('gem',p+A@V(0,.484,.699),V(.072,.122,.041),'d1fcff',207,A)
def siege(g,i):
    base=W(-10.35,0,.51)
    press=e(i,706,767);dark=e(i,743,779)*(1-e(i,829,852))
    g.eclipse=dark*.85
    F.LOOK['world']=(.115,.054,.19,dark*.71)
    t=i/30
    if i>=778:return inside(g,base,i)
    jolt=0
    x=0;bob=0
    for sign,at in [(-1,668),(1,689)]:
        a=i-at
        push=gate(a,-7,0,1,8)
        x+=sign*(.47*push-.24*gate(a,-13,-8,-7,-3))
        bob+=.29*push
        jolt+=.24*gate(a,-2,0,1,5)
    # Last heave lifts the first ring before it closes around her.
    heave=gate(i,721,728,730,737)
    bob+=.47*heave+.16*sin(i*.81)*gate(i,697,703,737,752)
    flinch=sum(exp(-(i-h)*.33) for h in hits[:10] if i>=h)
    p=base+V(x+.21*sin(i*.48)*flinch,.61+.41*e(i,644,655)+bob-.27*press,.09)
    k=.55+.47*e(i,644,654)-.20*gate(i,655,660,661,666)-.23*gate(i,675,681,683,688)+jolt-.26*press+.26*heave-.12*flinch
    H.actor(g,t,0,p,x*1.65,.01,-x*.39+.11*flinch*sin(i),(1-e(i,645,653)+.75*min(1,flinch),.96,.78,-.64 if i>700 else 0),squash=k,axis=up,hands=False)
    H.actor(g,t,1,H.blue(9.73),-1.04,0,0,(0,.78,.22,0),hands=False)
    crowd=H.crowd(9.73)
    for idx,(slot,j,hit) in enumerate(zip(priority,attackers,hits)):
        m,a,off=slots[slot]
        d=V(sin(a),0,cos(a))
        h=i-hit
        wind=18 if idx<8 else 13
        v=u(h,-wind,0)
        q=crowd[j]
        # Keep a corridor open to the camera. Blue closes from the flanks.
        margin=1 if q[0]>base[0] else -1
        park=base+V(margin*(3.3+.74*(j%4)),.94+.88*(j%3)+.18*sin(t*6+j),-1.1-(j%4)*.63)
        q=mix(q,park,e(i,644,662))
        roll=.12*sin(i*.22+j)
        if j in (6,10):
            sign,at=(-1,668) if j==6 else (1,689)
            windup=e(i,at-12,at)
            rebound=1-(1-u(i,at,at+12))**2
            q=mix(q,base+V(sign*2.12,1.27,.35),windup)
            q+=V(sign*3.75*rebound,1.89*sin(pi*.74*rebound),-1.44*rebound)
            roll+=sign*4.4*rebound
            if at-7<i<at+9:
                f=gate(i,at-7,at-1,at+1,at+9)
                tip=p+V(sign*(.8+.19*f),.04,.41)
                C.line(g,p+V(sign*.49,-.09,.32),tip,.18*f,'c80f41',94,'cyl')
                C.fist(g,6.04,tip,V(sign,0,0),.99*f,1.53)
                if i>=at:flash(g,tip+V(sign*.36,.06,.41),exp((at-i)*.32),sign)
        if h>-wind:
            q=mix(q,base+off,1-(1-v)**1.37)+up*((.64+.24*(j%3))*sin(pi*v))
            if h>=0:
                q+=d*(.19*exp(-h*.23)*sin(h*.7)+.65*heave)
                q+=up*(.18*exp(-h*.26)*sin(h*.49)+.22*heave)
                if h<5:glow(g,q-d*.41,.53,'92e6ff',.62*(1-h/5))
        if -9<h<-1:
            for b in range(3):
                r=q+V(.1,.24*(b-1),.23)
                S.line(g,r,r+S.unit(park-base)*1.33,.016,'98deff')
        yaw=mix(-margin*.85,-sin(a)*1.21,e(v,.2,1.))
        bluebody(g,q,.72+.107*v,Z(roll*(1-v)+.14*sin(j+i*.14))@Y(yaw),1-.24*gate(h,-2,0,1,6))
    f=e(i,644,657);orbit=e(i,667,749)
    ang=-.28+.58*orbit
    z=5.97+2.43*orbit-1.11*e(i,761,779)-3.92*u(i,770,778)**2
    aim=base+V(.22*x,1.26+.49*press,.16)
    eye=aim+V(z*sin(ang)+.08*jolt*sin(i*16),.67+2.42*orbit-2.31*u(i,770,778)**2,z*cos(ang))
    a0,a1,l,b=H.camera(9.73)
    return mix(a0,eye,f),mix(a1,aim,f),mix(l,36.,f),mix(b,-.055+.11*orbit+x*.16,f)

def inside(g,base,i):
    # Cut through the front of the mass into a narrow space beneath the cap.
    t=i/30; strain=gate(i,790,797,800,806)+.57*gate(i,809,813,814,819)
    pressure=e(i,778,821)
    spark=gate(i,820,824,847,850)
    lift=e(i,841,852)
    p=base+V(.032*sin(i*2.4)*(1-lift),1.17-.11*pressure+.09*strain+lift*.27,.15)
    k=.88-.34*pressure+.18*strain+.51*lift
    closed=gate(i,781,789,820,823)+e(i,848,851)
    H.actor(g,t,0,p,0.,.017,.038*sin(.71*i)*(1-spark),(closed,.92,.72-.56*closed,-.86 if closed>.1 else .0),squash=k,axis=up,hands=False)
    g.mood[1]=V(0,.82,.29,0)
    g.gaze[0,3]=1+spark if spark>0 else 0
    for j in range(7):
        a=j*2.4
        bluebody(g,p+V(1.76*cos(a),1.36*sin(a),-1.31),.94,Y(.34*sin(j)),1.)
    for s in (-1,1):
        spin=s*1.03*lift
        side=1.62-.19*pressure+.21*strain+lift*3.14
        bluebody(g,p+V(s*side,-.083+.043*sin(i*.47),.46),1.,Z(-s*.21+spin)@Y(-s*.69),.93)
        bluebody(g,p+V(s*1.21,1.17-.19*pressure+lift*3.2,.16),.87,Z(spin)@Y(-s*.55),.94)
        bluebody(g,p+V(s*1.18,-1.06+.15*pressure-2.1*lift,.71),.9,Z(-spin)@Y(-s*.52),.9)
    bluebody(g,p+V(0,1.42-.43*pressure+.17*strain+3.03*lift,-.08),.97,Z(.12+lift),.92)
    bluebody(g,p+V(0,-1.21+.33*pressure-.14*strain-1.76*lift,.59),.95,X(-.2),.89)
    if spark:
        for s in (-1,1):
            q=p+V(s*.304/k**.5,.018,.85/k**.5+.06)
            glow(g,q,.34,'ff4baa',spark*.86)
            zap(g,q,s,spark,17*s+i//2)
            if i%4==0:glow(g,q,.19,'fff6ff',spark*1.5)
        g.lamps.append((p+V(0,.11,1.54),2.23,V(.92,.083,.4)*spark))
    if lift:
        g.flash=.73*lift*(1-e(i,849,852))
        for j in range(31):
            a=j*2.4;v=V(cos(a),sin(a),.29)*lift
            q=p+V(0,0,.94)+v*(1+.38*(j%6))
            g.geom('petal',q,V(.047,.113,.036)*lift,'ffb0d9',92,Z(a)@Y(i*.39))
            S.line(g,q,q+v*.57,.019,'ff96d0')
    push=e(i,778,822)
    return look(p,.15*(1-push)-.83*lift,.078,4.55-1.44*push+1.58*lift,34.2,.053*(1-push)-.075*lift)

def aftermath(g,i):
    t=i/30.
    # Track the dropped prize after the last volley. A stray filament from the
    # same petal stream clips the shell along its rising diagonal.
    P=H.little_path(37.22)
    red=H.red(37.24);blue=H.blue(37.24)
    tossed=e(i,978,1013);move=e(i,978,1012)
    q=mix(blue+V(-.97,2.7,.29),P,tossed)+V(-.42*sin(pi*tossed),1.08*sin(pi*tossed),.08)
    hit=1018
    a=i-hit
    kick=0 if a<0 else exp(-.125*a)*sin(.6*a)
    q+=V(.12*kick,.095*kick+.08*sin(.096*i),0)
    q+=up*(-1.16*gate(i,1038,1068,1080,1115))
    if i<1010:blue=blue+V(.11,2.88*(1-e(i,979,1009)),0)
    F.LOOK['world']=(.24,.047,.17,.51*(1-e(i,980,1036)))
    F.LOOK['dof']=.19
    g.eclipse=.37*(1-e(i,979,1047))+.55*gate(i,1024,1053,1103,1129)
    for j,pt in enumerate([red,blue]):
        s=1-2*j
        reaction=e(i,1022,1047)
        hop=gate(i,1041,1052,1053,1063)
        p=pt+V(-s*(.2*hop+.05*reaction),.36*hop+.22*reaction,0)
        target=S.unit(q-p)
        yaw=np.arctan2(target[0],max(.8,target[2]))*.49
        H.actor(g,t,j,p,yaw,-.42-.06*reaction,s*.08,(S.blink(t,34.91+.11*j),.57*(1-reaction),.61+.31*hop,0),squash=1+.11*hop,hands=False)
    cut=e(i,1015,1020)
    grow=.08*cut+.19*e(i,1028,1033)+.28*e(i,1053,1059)+.45*e(i,1088,1104)
    shine=gate(i,1015,1018,1019,1025)+.39*gate(i,1028,1034,1036,1043)+.36*gate(i,1053,1056,1058,1067)+e(i,1088,1118)
    burst=u(i,1103,1124)**1.39
    size=1.16*(.38+.62*e(i,977,991))
    relic(g,t,q,size,cut,grow,shine,burst*(2.25+1.79*e(i,1117,1131)))
    if i<1042:
        # Blade petals leave an arc behind the body, followed by one narrow,
        # bright edge across its front. Retain screen direction through the hit.
        for j in range(62):
            age=(i-979-j*.25)*.037
            if age<=0 or age>1.4:continue
            pt=mix(blue+V(.74,2.2,0),P+V(-2.7,-1.55,-.63),age)+V(.18*sin(j),2.87*sin(pi*age)+.22*cos(j*4),.26*cos(j))
            g.geom('petal',pt,V(.074,.169,.045),'ffa4da' if j%2 else 'ff60ac',92,Z(j+.21*i)@Y(j))
        d=S.unit(V(1,.615,0));side=V(-d[1],d[0],0)
        pt=q+V(0,0,.665)
        for j in range(54):
            f=(i-1017)*.27-j*.068
            if abs(f)>4.95:continue
            dist=f*.17
            r=pt+d*f+side*(.029*f*f+(.025+j*.005)*sin(2.37*j+.22*i))
            g.geom('petal',r,V(.044+.035*(j%3),.099+.021*(j%5),.041),('ff70ba','ffd4ec','ec408c')[j%3],92,Z(-1+.45*sin(j))@Y(dist))
            if j%3==0:glow(g,r,.13,'ff75d2',.83)
        if -9<=a<13:
            head=-3.6+7.6*e(i,1009,1024)
            width=gate(i,1009,1016,1019,1029)
            for j in range(31):
                v=head-j*.15
                b=pt+d*v+side*(.015*v*v)
                c=pt+d*(v-.15)+side*(.015*(v-.15)**2)
                S.line(g,b,c,.032*width*(1-j/32),'ff60c3',7,'log')
                S.line(g,b+V(0,0,.028),c+V(0,0,.028),.012*width*(1-j/32),'fff7fe',7,'log')
                if j%3==0:glow(g,b,.32,'ff3ea2',width*.86)
        if 0<=a<=13:
            flash(g,pt,exp(-.21*a),1)
            g.flash=.28*exp(-.53*a)
            for j in range(20):
                r=q+V(.62*cos(j*2.4),.45*cos(j*2.4),.6)+V(.24*cos(j),.29*sin(j),.03)*a*.55-up*.008*a*a
                g.geom('splinter',r,V(.025,.068,.031),'ffe081',7,Z(j+a*.24))
    if i>1016:
        v=shine*.73+.1
        glow(g,q+V(0,0,.58),.56,'fd8fff',v*.51)
        g.lamps.append((q+V(0,-.7,.1),8.,V(1.46,.28,2.44)*v))
        for j in range(24):
            r=V(cos(j*2.4),sin(j*2.4),sin(j*7.4))
            pt=q+r*(.74+.78*((j*.361+i*.013)%1))
            g.spark(pt,.052,'ffd0ff',v)
    if i>=1111:
        born=e(i,1110,1118)
        H.actor(g,t,2,q+V(.01,.078,.23),.23*sin(i*.13),.05,.13*sin(i*.27),(1.,0.,.24,.91),size=.46*born,squash=.93+.06*sin(t*9),axis=up,hands=False)
    if i>=1105:
        origin=q+V(0,0,.24)
        glow(g,origin,1.08,'df77ff',1.46*gate(i,1104,1113,1114,1121)+.13)
        for j in range(47):
            ang=j*2.4+.21*burst
            d=V(cos(ang),sin(ang),.36*sin(j*.67))
            r=origin+d*(.46+burst*(1.7+(j%6)*.57))-up*(.89*burst**2)
            g.geom('splinter',r,V(.056,.12,.044)*e(i,1109,1116),'ffd64d',7,Y(j)@Z(j+burst*6))
            if j%3==0:S.line(g,origin+d*burst*1.2,origin+d*burst*6.4,.019*burst,'ffe7fb')
        g.flash=.97*e(i,1125,1133)
    if i<1013:
        aim=mix(blue+V(-.95,1.16,.27),q,e(i,978,995))
        return look(aim,1.16*(1-move)-.14*move,.19-.46*sin(pi*move),8.33-4.83*move,35,-.14*(1-move))
    # One continuous camera move: the crack, a brief reveal of both
    # witnesses and a return to the same diagonal as the shell splits.
    wide=gate(i,1039,1054,1074,1092)
    centre=mix((blue+red)*.5,q,.49)
    close=3.50-.59*e(i,1013,1038)+.21*kick+.26*e(i,1081,1107)+.89*burst
    return look(mix(q,centre,wide),-.14+.25*e(i,1013,1044)+.23*wide*cos((i-1054)*.12),.096*kick+.47*wide,
                mix(close,11.48-1.67*e(i,1053,1077),wide),36,.032*kick+.026*wide-.062*burst)
