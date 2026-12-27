"""Twin ruby summons. All clocks here are physical playback seconds."""
from math import sin, cos, pi
import numpy as np
import slime as s

V,X,Y,Z = s.V,s.X,s.Y,s.Z
ease,pulse = s.smooth,s.window
INK, PLUM, BLACK = '211329','501332','100e1e'
RUBY, FIRE, GOLD, SUN, WHITE = 'b61636','ff3622','ffb635','ffcf49','fff5cb'


def _curve(points):
    """Monotonic Hermite interpolation keeps the two overshoots controlled."""
    keys = np.array(points)
    t,p = keys[:,0],keys[:,1:]
    slope = np.diff(p,axis=0) / np.diff(t)[:,None]
    a,b = slope[:-1],slope[1:]
    tangent = np.zeros_like(p)
    np.divide(2*a*b,a+b,out=tangent[1:-1],where=a*b>0)
    def sample(time):
        i = min(len(t)-2,max(0,np.searchsorted(t,time)-1))
        dt = t[i+1]-t[i]
        u = min(1.,max(0.,(time-t[i])/dt))
        return ((1-u)**2*((1+2*u)*p[i]+u*dt*tangent[i])+
                u*u*((3-2*u)*p[i+1]+(u-1)*dt*tangent[i+1])).astype('f')
    return sample


_hawk = _curve([
    (16.69,5.68,3.63,-.65),(17.05,5.19,3.69,-.64),(17.62,3.46,3.58,-.5),
    (17.88,3.8,3.82,-.48),(18.10,1.64,3.13,-.29),(18.245,-1,2.6,-.08),
    (18.38,-3.3,2,.16),(18.54,-5.5,1.91,.36),(18.72,-5.92,2.9,.41),
    (18.95,-3.39,4.25,-.53),(19.09,-1.57,4.18,-.66),(19.24,.37,3.87,-.67),
    (19.5,2.14,3.75,-.61),(19.84,1.94,3.55,-.47),(20.12,1.32,3.24,-.46),
    (20.24,1.71,3.51,-.39),(20.52,1.14,3.36,-.23),(20.84,.76,3.12,-.25)])
_wolf = _curve([
    (16.92,5.99,1.28,-.65),(17.18,5.37,1.15,-.63),(17.62,2.04,1.06,-.34),
    (17.99,1.59,1.15,-.29),(18.54,1.13,1.06,-.13),(18.89,1.98,.79,.1),
    (19.07,-.23,1.28,.29),(19.24,-3.3,1.4,.34),(19.37,-4.61,1.05,-.29),
    (19.50,-3.46,.84,-.7),(19.64,-1.22,1.18,-.61),(19.84,.85,1.045,-.22),
    (20.12,.21,1.06,.21),(20.25,.86,1.45,.11),(20.54,.59,1.27,.06),
    (20.84,.21,1.52,.06)])


def targets(t):
    """The net attaches to the two animated chests, even during recoil."""
    t = min(t,20.84)
    h,w = _hawk(t),_wolf(t)
    if t>20.12:
        jitter = V(sin(99*t),cos(84*t),sin(64*t)) * (.04*ease(20.12,20.19,t))
        h += jitter
        w -= jitter
    return h,w


def _blade(r,a,b,width,c,k=72,depth=.53,shape='shard'):
    a,b = V(*a),V(*b)
    d = b-a
    r.add((a+b)*.5,(width,.5*np.linalg.norm(d),width*depth),c,k,s.fit(d),shape)


def _eye(r,z,side):
    # Obsidian socket with a lit lower lid, ember iris and tiny catchlight.
    d = side
    r.add((-.135,.043,d*z),(.154,.103,.059),BLACK,1,Z(.37))
    r.add((-.16,.032,d*(z+.041)),(.099,.049,.031),SUN,7,Z(.36))
    r.add((-.19,.026,d*(z+.068)),(.018,.046,.013),INK,1,Z(.16))
    r.add((-.214,.049,d*(z+.078)),.014,WHITE,7,m='gem')
    _blade(r,(-.316,.037,d*(z+.01)),(.135,.229,d*(z+.056)),.056,GOLD,23)
    _blade(r,(-.07,.011,d*(z+.048)),(.23,.11,d*(z+.116)),.025,FIRE,7)


def _falcon(r,t,dive,shock):
    phase = (t-17.62)*10.7
    flap = (.33+.44*cos(phase))*(1-dive)+.17*dive
    r.add((.03,0,0),(.72,.385,.352),INK,72,Z(-.12))
    r.add((-.278,.022,0),(.435,.442,.394),RUBY,72)
    r.add((-.477,-.048,0),(.286,.341,.315),GOLD,23,Z(-.28),'gem')
    r.add((-.549,-.046,0),(.256,.315,.298),PLUM,72,Z(-.28),'gem')
    # A bifurcated crest and hooked bill mark the face even at profile scale.
    head = r.joint((-.646,.214+.05*cos(phase),0),Z(-.13*dive+.15*shock))
    head.add((0,0,0),(.353,.307,.318),RUBY,72)
    head.add((-.11,-.022,0),(.27,.254,.288),INK,72)
    head.add((-.383,-.064,0),(.244,.127,.198),GOLD,23,Z(.23),'gem')
    _blade(head,(-.534,-.054,0),(-.611,-.315,0),.101,GOLD,23,1.,'thorn')
    head.add((-.347,-.146,0),(.186,.047,.161),BLACK,1,Z(.32))
    head.add((-.327,-.20-.047*dive,0),(.181,.059,.135),GOLD,23,Z(.37+.24*dive))
    _blade(head,(-.27,.199,0),(.41,.641,.005),.169,GOLD,23,.78)
    _blade(head,(-.193,.26,0),(.521,.727,0),.126,FIRE,72,.77)
    for d in (-1,1):
        _eye(head,.246,d)
        _blade(head,(-.055,.18,.17*d),(.58,.458,.347*d),.107,RUBY)
        _blade(head,(.007,-.116,.248*d),(.46,.016,.339*d),.091,FIRE)
        _blade(r,(-.54,-.144,.289*d),(.154,-.39,.255*d),.115,RUBY)
        _blade(r,(-.51,-.222,.263*d),(-.05,-.409,.19*d),.039,GOLD,23)
        # Fold at the wrist before diving. The two wings bank at different angles.
        w = r.joint((-.18,.102,.218*d),X(-d*(.82*flap-.25+.13*d)))
        elbow = V(.244+.24*dive,.39+.17*flap,.56*d)
        wrist = elbow+V(-.03+.36*dive,.36+.08*flap,.46*d)
        w.span((0,0,0),elbow,.229,PLUM,72,l=1.49)
        w.span(elbow,wrist,.173,RUBY,72,l=1.37)
        _blade(w,(-.125,.026,0),elbow+V(0,.177,0),.062,GOLD,23)
        _blade(w,elbow+V(-.114,.049,0),wrist+V(0,.153,0),.051,GOLD,23)
        for i in range(4):
            base=elbow*(i/3.)+V(-.139,.049,.133*d)
            _blade(w,base,base+V(.483,.052+.052*i,.188*d),.124,RUBY if i%2 else PLUM)
            _blade(w,base+V(.019,.046,.051*d),base+V(.392,.122+.038*i,.191*d),.036,GOLD,23)
        for i in range(8):
            u=i/7
            base=wrist*(1-u)+V(.118,.114,.12*d)*u
            lift=.32*sin(phase-.58*u)*(1-dive)
            end=base+V(.372+1.16*u+.6*dive+.26*(1-d),(.73-1.34*u+lift)*(1-.61*dive),d*(.91-.79*u))
            end[1]=max(end[1],-.21)
            _blade(w,base,end,.182-.029*u,INK if i%3 else PLUM,72,.69)
            _blade(w,base+V(-.04,.044,.083*d),.44*base+.56*end+V(.03,.016,.067*d),.146,RUBY,72,.61)
            _blade(w,.46*base+.54*end+V(0,.017,.064*d),end+V(.044,.035,.024*d),.042,GOLD if i%3==0 else FIRE,23 if i%3==0 else 72)
        # Golden raptor feet extend forward as the wings pull back.
        knee=V(.076,-.318,.198*d)
        foot=V(-.032-.108*d-(.683+.08*d)*dive,-.554+.091*dive-.043*d,.26*d)
        r.span((.15,-.14,.166*d),knee,.13,INK,72,l=1.61)
        r.span(knee,foot,.072,GOLD,23,l=1.18)
        r.add(.66*knee+.34*foot,(.088,.081,.084),INK,72,s.fit(foot-knee),'gem')
        r.add(foot,(.115,.076,.107),GOLD,23,m='gem')
        for j in (-1,0,1):
            a=foot+V(-.144,-.006,j*.091)
            r.span(foot,a,.04,GOLD,23,l=1.44)
            _blade(r,a,a+V(-.062,-.12,.023*j),.046,WHITE,23,1,'thorn')
    for i in (-1,0,1):
        p=V(.33,-.045,.124*i)
        for j in range(4):
            u=(j+1)/4
            q=V(.33+(1.73-.39*abs(i))*u,-.084+.128*sin(phase-4*u)+u*(.365*i+.025),.39*i*u)
            r.span(p,q,.087-.038*u,INK if i==0 else RUBY,72,l=1.64)
            _blade(r,p-(q-p)*.32,q+(q-p)*.34,.134-.067*u,INK if i==0 else RUBY,72,.78)
            _blade(r,p+V(0,0,.078),q+V(0,0,.061),.024,GOLD if i else FIRE,7)
            p=q


def _hound(r,t,leap,shock):
    breath=sin(8.25*t)
    r.add((0,0,0),(.837,.327,.316),INK,72,Z(-.075))
    r.add((.535,-.024,0),(.381,.332,.325),PLUM,72)
    r.add((-.409,.034,0),(.45,.438,.394),RUBY,72)
    r.add((-.623,.139,0),(.339,.433,.341),INK,72,Z(.52))
    head=r.joint((-.889,.301-.164*leap+.035*breath,0),Z(.11-.115*leap-.35*shock))
    head.add((0,0,0),(.379,.36,.318),INK,72)
    head.add((-.291,-.088,0),(.32,.155,.212),PLUM,72,Z(.083))
    head.add((-.529,-.063,0),(.105,.101,.162),BLACK,3,m='gem')
    jaw=head.joint((-.096,-.134,0),Z(.147+.321*leap+.129*shock+.044*breath))
    jaw.add((-.18,-.045,0),(.273,.078,.171),BLACK,1)
    jaw.add((-.21,-.082,0),(.261,.089,.17),INK,72)
    jaw.add((-.23,.007,0),(.178,.049,.163),FIRE,72)
    for d in (-1,1):
        _eye(head,.252,d)
        for i in range(3):
            x=-.481+.089*i
            _blade(head,(x,-.137,.131*d),(x+.016,-.315+.042*i,.143*d),.046 if i==0 else .032,WHITE,1,.9,'thorn')
        _blade(jaw,(-.35,-.055,.12*d),(-.328,.061,.146*d),.039,WHITE,1,.9,'thorn')
        # Split ears, cheek ruff, backward sweeping forked crystal antlers.
        tip=V(.39+.126*d+.22*leap,.864-.11*d-.203*leap+.051*breath,.44*d)
        _blade(head,(-.041,.137,.104*d),tip,.211,BLACK,72,.79,'thorn')
        _blade(head,(.039,.243,.267*d),tip+V(0,-.041,.006*d),.113,RUBY,72,.65,'thorn')
        _blade(head,(.034,.278,.319*d),tip+V(0,-.165,0),.035,FIRE,7)
        a,b,c=V(-.19,.21,.115*d),V(-.086,.546,.182*d),V(.087+.133*d,.963-.18*leap,.29*d)
        s.horn_path(head,[a,b,c],[.083,.077,.008],GOLD,23)
        _blade(head,b,(-.234,.792-.088*leap,.187*d),.052,SUN,23,.85,'thorn')
        for i in range(3):
            k=.18*i
            _blade(head,(-.084,-.036-.42*k,.235*d),(.554-.33*k,.22-1.24*k,.424*d),.12,RUBY if i!=1 else GOLD,72 if i!=1 else 23)
        for i in range(4):
            k=i/3
            _blade(r,(-.71,.222-.33*k,.244*d),(.139-.33*k,.693-.983*k,.452*d),.17,RUBY if i<3 else INK)
            _blade(r,(-.48,.283-.42*k,.386*d),(.06-.33*k,.693-.98*k,.47*d),.032,GOLD,23)
        _blade(r,(-.102,.053,.283*d),(.72,.214,.28*d),.066,GOLD,23)
        _blade(r,(.082,-.022,.313*d),(.7,.104,.31*d),.042,RUBY)
        # Paired limbs compress into the crouch and splay during the leap.
        for back in (False,True):
            a=1 if back else -1
            lift=pulse(t,18.53,18.88,18.925,19.034)+pulse(t,19.24,19.5,19.52,19.61)
            run=pulse(t,17.17,17.36,17.56,17.76)+pulse(t,19.35,19.45,19.77,19.88)
            stride=sin(26*t+2.21*a)*run*d
            hip=V(a*.466,-.011,.201*d)
            paw=V(a*(.59+.69*leap+.185*d)-.066+.326*stride,-.949+.548*leap+.269*lift+.179*shock+.26*max(0.,stride)-.086*leap*d,.253*d)
            # Plant the toes against the actual ground plane through any bank.
            pad=.109*np.linalg.norm(r.r[:,1])+.253*max(0.,r.r[1,0])
            paw[1]+=max(0.,pad-r.world(paw)[1])/max(.01,r.r[1,1])
            knee=hip+V(a*(-.203+.426*leap)+.175*stride,-.381+.153*lift,.061*d)
            ankle=.61*paw+.39*knee+V(.145+.087*leap,.041,0)
            r.span(hip,knee,.203 if back else .18,INK,72,l=1.81)
            r.add(knee,.122,PLUM,72,m='gem')
            r.span(knee,ankle,.111,RUBY,72,l=1.41)
            r.span(ankle,paw,.086,INK,72,l=1.42)
            r.add(ankle,(.123,.078,.121),GOLD,23,s.fit(paw-ankle),'gem')
            r.add(paw,(.179,.1,.124),BLACK,72,Z(.21),'gem')
            for j in (-1,0,1):
                _blade(r,paw+V(-.096,0,.058*j),paw+V(-.252+.043*abs(j),-.084,.092*j),.044,SUN,23,.87,'thorn')
    for i in range(4):
        _blade(r,(-.46+i*.194,.191,0),(.13+i*.164,.627-.063*i,0),.132,PLUM)
    # A plume, its curled tip lagging the pelvis at each reversal.
    p=V(.617,.035,0)
    for j in range(9):
        u=(j+1)/9
        q=V(.617+1.421*u,.043+.589*sin(u*3.56-.212)*(.94-.69*leap)+.185*u*sin(t*9-5*u),.182*sin(u*5-t*7)*u)
        width=.093+.119*sin(u*pi)
        r.span(p,q,width,PLUM if j<6 else RUBY,72,l=2.18)
        if j>0:
            for d in (-1,1):
                _blade(r,p+V(-.068,.014,.056*d),q+V(.245,.214,.165*d),width*.69,FIRE if j>5 else RUBY)
                _blade(r,p+V(-.047,.023,width*d),q+V(.099,.078,width*d),.029,GOLD,23)
        p=q


def _gate(g,t,n):
    dt=t-(16.55+.196*n)
    size=(1.22-.239*n)*pulse(dt,0,.254,.861,1.32)
    if size<.02:return
    p=(_wolf if n else _hawk)(16.55)
    rot=Y(-.52)@Z((-1)**n*dt*1.81)
    g.geom('orb',p-V(0,0,.093),V(1.,1.,.048)*size,INK,72,rot)
    s.seal(g,dt,p,size,True,rot,9 if n else 7)
    for i in range(18):
        a=i*pi/9
        m=rot@Z(a)
        g.geom('shard',p+m@V(0,size*1.04,0),V(.038,.087 if i%3 else .233,.024)*size,GOLD,23,m)
        g.spark(p+m@V(0,size*(1+.68*((dt*1.9+.617*i)%1)),0),.074*size,SUN,1,1,a+dt)
    g.spark(p,size*1.34,FIRE,.48)


def _burst(g,t,n,p):
    dt=t-20.84
    glow=pulse(dt,-.12,0,.034,.25)
    if glow>0:
        g.spark(p,1.88,WHITE,1.47*glow)
        g.spark(p,.29,SUN,1.23*glow,3,0.,10.)
    if dt<0:return
    for i in range(77):
        a=i*2.39996+n
        v=V(cos(a),sin(a),.64*cos(i*13.7))*(2.4+6.5*((i*.718)%1))
        life=1-ease(.11+.113*((i*.562)%1),.449,dt)
        if life<=0:continue
        vel=v+V(0,1.6,0)
        q=p+vel*(.03+dt*.88)-V(0,5*dt*dt,0)
        if q[1]<.07:continue
        size=(.044+.102*((i*.389)%1))*life
        if i%4:
            g.geom('shard',q,(.43*size,1.74*size,.43*size),RUBY if i%2 else GOLD,72 if i%2 else 23,Z(a+dt*7)@Y(i))
        else:
            g.geom('star',q,size,SUN,7,Z(a+dt*4)@Y(.55*sin(dt*16+i)))
            g.spark(q,size*2.2,SUN,life*.66)
        g.spark(q,.11*life,WHITE if i%3 else FIRE,life,1,a+dt*6)
        g.launch(p,vel*1.22,dt,.032,SUN,life,5)


def draw(g,t):
    if not 16.55<=t<=21.30:return
    shock=ease(20.12,20.23,t)
    for n,p in enumerate(targets(t)):
        if t<18.1:_gate(g,t,n)
        if t>20.7:_burst(g,t,n,p)
        start=16.69+.23*n
        scale=pulse(t,start,start+.547,20.84,21.014)
        if scale<.006:continue
        if n:
            attack=pulse(t,18.917,19.107,19.244,19.385)
            yaw=.15+pi*(ease(19.251,19.414,t)+ease(19.657,19.945,t))
            bank=.02*sin(t*7)-.06*attack-.134*shock
            roll=.052*sin(13*t)
        else:
            attack=pulse(t,17.89,18.193,18.416,18.686)
            yaw=.163+pi*(ease(18.52,18.815,t)+ease(19.322,19.687,t))
            bank=.304*pulse(t,17.84,18.03,18.327,18.521)-.42*pulse(t,18.51,18.72,18.814,18.988)-.21*shock
            roll=.13*sin(t*5)+.48*pulse(t,18.47,18.64,18.76,18.99)
        bank+=shock*.059*sin(t*67)
        parts = s.Scene() if t>20.84 else g
        root=s.Rig(parts,p,Y(yaw)@Z(bank)@X(roll)*scale)
        (_hound if n else _falcon)(root,t,attack,shock)
        if attack>.08:
            curve=_wolf if n else _hawk
            for j in (-1,1):
                points=[curve(t-i*.017)+V(.48,.142*j+.052*sin(15*t+i*.85),-.3) for i in range(10)]
                s.streak(g,t,points,attack*.027,FIRE,SUN)
        if parts is not g:
            # Peel the crest, feathers, claws and armour apart about each chest.
            dt=t-20.84
            for shape,items in parts.parts.items():
                out=g.parts.setdefault(shape,[])
                for j,row in enumerate(items):
                    q = V(*row[9:12])
                    a = 2.4*j+len(shape)
                    q = p+(q-p)*(1+9*dt)+V(cos(a),sin(a),sin(17*a))*dt*3.3
                    if q[1]>.06:out.append((*row[:9],*q,*row[12:]))
