"""Gold Egg: an edit of HsiehJiLin's 40s main, not the alternate Petalbreak scene."""
import replay as R
from replay import F,H,C,S,ground,world,np,root,ff
import time,sys,subprocess
from math import sin,cos,pi,exp
V,W,X,Y,Z=S.V,H.W,C.X,C.Y,C.Z
up=V(0,1,0)
def u(t,a,b):return min(1.,max(0.,(t-a)/(b-a)))
def e(t,a,b):
    f=u(t,a,b);return f*f*(3-2*f)
def gate(t,a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
def mix(a,b,f):return a+(b-a)*f
def look(p,x,y,z,lens=40,bank=0):
    return p+V(x,y,z),p,lens,bank
def circ(g,p,r,c,Q):
    if r>.02:C.ring(g,p,r,c,Q)
def glow(g,p,r,c,a):g.spark(p,r,c,a,1)
def egg(g,t,p,k=1.,crack=0):
    if k<.005:return
    M=Z(.19*sin(3*t)+.155*crack*sin(54*t))@Y(t*1.96)
    g.geom('orb',p,V(.431,.536,.431)*k,'ffbf38',44,M)
    for j in [-1,0,1]:g.geom('halo',p+M@V(0,j*.104,0)*k,(.436-.008*abs(j))*k,'fff1a5',7,M@X(pi/2))
    for j in range(8):
        Q=M@Y(j*pi/4)
        g.geom('gem',p+Q@V(0,0,.439)*k,V(.056,.104,.041)*k,'ff62a6' if j%2 else 'fff9da',7,Q)
    for j in range(15):
        h=t*2+j*2.4
        g.spark(p+V(.59*cos(h),1.16*((j*.37+t*.76)%1)-.53,.59*sin(h))*k,.055*k,'fff6a2',1.5)
    glow(g,p+V(0,0,.35)*k,.86*k,'ffc354',.48+.11*sin(9*t))
    g.lamps.append((p,k*3.55,V(1.,.45,.08)))
    if crack>0:
        for j in range(4):
            def tip(n):
                a=j*1.57+.33*(n%2);h=n*.216-1.1
                return p+Z(.19*sin(3*t)+.155*crack*sin(54*t))@V(.453*cos(h)*sin(a),.55*sin(h),.453*cos(h)*cos(a))*k
            for n in range(int(10*crack)):
                S.line(g,tip(n),tip(n+1),.033*k,'411431',0,'log')
def cast(g,t,i,p,yaw,tilt=0,roll=0,anger=.22,jaw=.37,shut=0,sq=1.):
    H.actor(g,t,i,p,yaw,tilt,roll,(shut,anger,jaw,.04),squash=sq,axis=up,hands=False)
def sky(t):
    if t<1.65:return W(.22*sin(3*t),10.8-8.52*u(t,.5,1.65)**1.61,.39)
    return W(.08*sin(t*5),2.0+.28*cos((t-1.65)*4.23),.46+1.02*e(t,3.02,3.76))
def start(g,t):
    p=sky(t);charge=e(t,2.94,3.755)
    for i in (0,1):
        s=1-2*i
        q=W(-s*(4.78-3.71*charge+.32*gate(t,2.42,2.88,2.96,3.28)),2.1+.11*sin(t*6+i),.03)
        cast(g,t,i,q,s*(.65+.62*charge),-.55*(1-e(t,1.1,1.93)),s*.08*sin(t*7),.89*e(t,2.03,2.74),.71-.57*e(t,2.1,2.74),S.blink(t,2.27+i*.12),1-.23*gate(t,2.45,2.9,3.12,3.75))
        if t>3.03:
            for j in range(16):
                r=q+V(-s*(1.1+j*.17),sin(2.4*j)*.73,cos(2.4*j)*.74)
                S.line(g,r,r-V(s*1.32,0,0),.021,('ff7a42','6edfff')[i])
    egg(g,t,p)
    if t<1.75:
        for j in range(1,18):glow(g,sky(max(.5,t-.009*j)),.38-.017*j,'ffd169',.23)
    if t<2.09:
        f=e(t,.61,2.12)
        return look(mix(p,W(0,2.02),f*f),-1.9+1.6*f,.29+2.33*f,3.24+8.52*f,34,-.17+.21*f)
    if t<2.97:
        i=int(t>2.53);s=1-2*i
        return look(W(-s*4.82,2.08),s*1.81,.22,3.04-.59*e(t,2.09+i*.44,2.53+i*.44),35,-s*.11)
    return look(W(0,2.19),mix(-.7,2.6,charge),.59,12.47-3*charge,36,.13*charge)
def catch(g,t):
    v=e(t,8.91,9.79);p=H.blue(7.19)
    q=p+V(-1.11,.17,.46)
    cast(g,t,0,H.red(7.2),.98,anger=.83)
    cast(g,t,1,p,-.54,-.25*(1-v),-.12*(1-v),.47+.41*v,.5-.46*v,S.blink(t,9.83),1-.08*sin(v*pi))
    pos=mix(p+V(-3.3,2.77,.6),q,v)+up*sin(pi*v)*.61
    size=1-.85*e(t,9.86,10.26)
    egg(g,t,mix(pos,p+V(0,.47,.77),e(t,9.83,10.29)),size)
    if t>9.8:
        circ(g,q,.3+(t-9.8)*4,'ffdf7b',Y(-.52))
        glow(g,q,.89,'ffcd48',1.2*(1-e(t,9.8,10.18)))
    return look(p+V(-.69,.44,.33),-2.6+1.2*v,.76,7.9-3.5*v,36,.17-.24*v)
# The actual twenty-four clones are reblocked between the spike and the original reveal.
# The spike lands in a crater. Build a ring facing the centre, then seal it from above.
targets=[]
for m,(n,r,y) in enumerate(((9,1.88,.86),(7,1.47,1.96),(5,1.02,3.02),(3,.6,4.02))):
    for j in range(n):
        a=j*2*pi/n+m*.42+2.43
        targets.append((m,a,V(sin(a)*r,y,cos(a)*r)))
def buried(g,t):
    a=H.red(9.73).copy();a[1]=.61
    p=W(-10.13,-.09,.34)
    b=H.blue(9.73)
    dark=gate(t,23.73,25.46,26.49,26.9)
    g.eclipse=dark*.79
    F.LOOK['world']=(.08,.065,.17,.65*dark)
    g.clock=t
    # The lower ring buckles, the front part splits to the sides, then the
    # top layer is ejected. Leave a clear centre line to match the sword shot.
    pop=u(t,26.46,26.79)
    jump=pop*pop
    a+=V(.12,.68,.19)*jump
    cast(g,t,0,a,.24,-.38+.39*jump,.02,.15+.69*jump,.86-.76*jump,e(t,21.72,22.74)*(1-e(t,26.59,26.78)),1-.22*e(t,21.85,22.82)+.38*jump)
    cast(g,t,1,b,-.66,0,0,.89,.1)
    for j,(m,angle,vec) in enumerate(targets):
        hit=22.34+j*.134
        v=u(t,hit-.91,hit);f=1-(1-v)**1.58
        start=H.crowd(9.73)[j]
        pos=mix(start,p+vec,f)+up*(sin(pi*v)*(2.4+.77*(j%3)))
        if t>hit:pos+=up*(.117*exp(-6*(t-hit))*sin((t-hit)*18))
        Q=Z((1-v)*sin(j*1.3)*1.79+.12*sin(j*2.7))@Y(.58*sin(angle))
        if pop:
            tau=u(t,26.46+.014*m,26.79)
            side=1 if vec[0]>0 else -1
            kick=tau*tau
            pos+=V(side*(1.96+abs(vec[0])),.21+1.26*m+.44*cos(4*j),vec[2]*.53)*kick
            Q=Z(-side*kick*2.55)@Q
        k=.71+.13*v
        g.geom('jelly',pos,V(.912,.802,.875)*k,'18b6fd',41,Q)
        for s in (-1,1):
            g.geom('orb',pos+Q@V(s*.43,.76,-.12)*k,V(.13,.33,.12)*k,'7adefc',44,Q@Z(-s*.45))
            g.geom('orb',pos+Q@V(s*.74,-.11,.426)*k,V(.19,.145,.18)*k,'65c8ff',44,Q)
        g.geom('gem',pos+Q@V(0,.484,.699)*k,V(.072,.122,.041)*k,'d1fcff',7,Q)
        if 0<t-hit<.23:
            glow(g,pos+up*.36,.8,'5dcfff',.7*(1-(t-hit)/.23))
            circ(g,pos,(t-hit)*6,'c8f8ff',X(1.36))
    v=e(t,25.64,26.48)
    if v:
        origin=p+V(0,1.53,0)
        for j in range(26):
            d=V(cos(j*2.4),sin(j*2.4),.96+.39*sin(j*6.1))
            q=origin+d*(1+v*1.58)
            S.line(g,origin,q,.029*v,'ff5895' if j%2 else 'ffd6dc')
            glow(g,q,.44*v,'ff89a8',v*.48)
        g.lamps.append((origin,5.,V(2.,.14,.51)*v))
        glow(g,origin+V(0,0,2.7),.91*v,'ff4184',.86*v)
    if pop:
        pulse=e(t,26.5,26.742)
        g.flash=.58*pulse**2
        for j in range(32):
            theta=j*2.4
            d=V(cos(theta),sin(theta),.22*sin(3*j))
            r0=(.24+.083*(j%7))+jump*(2.4+.64*(j%5))
            q=origin+d*r0+V(0,0,1.46)
            S.line(g,q,q+d*jump*.97,.014*pop,'ffcee9',7,'log')
            glow(g,q,.21,'ff96bb',.93*pop)
        glow(g,origin+V(0,.03,1.79),2.22*pulse,'ff77b6',1.55*pulse)
    if t<23.93:
        w=e(t,21.45,23.93)
        return look(p+up*(1.36+.57*w),-4.84+10.17*w,3.87-.67*w,10.85,39,-.12+.24*w)
    if t<25.81:
        w=e(t,23.93,25.81)
        return look(p+up*2.08,3.53-4.54*w,.18-.94*w,11.21-2.64*w,38,-.059)
    w=e(t,25.81,26.79)
    return look(p+V(0,1.53,1.62-1.04*jump),.66-.42*w-1.04*jump,.16+.27*jump,6.75-2.64*w+.98*jump,36,.132-.16*w)

def finale(g,t):
    # Bring back the guardian's own forward arm. Its wrist and the glove on
    # the other side are solved from one contact point, with different radii.
    f=gate(t,33.19,33.59,34.24,34.71);push=gate(t,33.57,33.91,34.08,34.29)
    age=t-34.28
    release=e(age,0,.56)
    p=W(-4.29-.54*e(t,31.24,32.93)+.69*f-1.1*release,1.7+.31*f+.82*release)
    b=W(4.53+.37*e(t,32,33.1)-.47*f+1.01*release,1.66+.47*f+.84*release)
    root=b+V(.73,.61,-1.68)
    red=gate(t,31.15,31.94,34.51,34.97)
    gold=gate(t,31.7,32.37,34.48,35.04)
    ct=W(.18*sin(t*24)*push,2.51,.59)
    cast(g,t,0,p,.56+.44*f,-.03,-.2*red,.95,.9,S.blink(t,31.15),1-.13*e(t,32.65,33.15)+.17*f)
    cast(g,t,1,b,-.61,-.1,.12*gold,.94,.76,S.blink(t,32.03))
    # Red's rubber fist from combat.py, including its dark lacquer and cuff.
    if red>.001:
        size=2.47*red
        a=p+V(.64,-.1,.33)
        fist=mix(p+V(2.45-.74*gate(t,32.73,33.06,33.16,33.53),.36,.58),ct-V(.501*size,0,0),f)
        C.line(g,a,fist,.39*red,'a51b37',94,'cyl')
        C.fist(g,6.04,fist,V(1,0,0),size,1.57+.59*f)
        for j in range(3):
            q=(t*2.1+j/3)%1
            circ(g,mix(a,fist,q),(.51+.31*q)*red,'ff8744',Y(pi/2))
    if gold>.01:
        size=2.05
        M=Y(-.74)@X(.14)
        rig=C.Rig(g,root,M@C.S(gold*size))
        def swing(_,elbow,wrist,along):
            q=mix(root+V(-2.52+.41*e(t,32.62,33.2),-.03,2.4),ct+V(.768*size*gold,0,0),f)
            joint=mix(root+V(-.69,-.36,2.12),q,.31)
            return joint,q,S.fit(q-joint),Z(pi/2)
        C.throw=swing
        C.armoured_slime(g,15.,rig,M,gold,size,p,.01,None)
    if t<34.32:
        f0=e(t,31,31.87)
        q=mix(b+V(-1.15,.08,.45),W(0,1.1,1.13),f0)+up*(1.52*sin(pi*f0)+.14*sin(t*6))
    else:
        v=u(t,34.32,36.06);q=W(.52*sin(v*6.28),1.1+10.71*v*(2-v),1.13-.31*v)
    egg(g,t,q,.96)
    if 33.55<t<34.92:
        for j in range(9):
            a=j*pi*2/9+.22*sin(int(t*22)*5+j)
            tip=ct+V(0,0,.54)
            for l in range(7):
                d=a+.36*sin(4.14*l+j+t*43)
                end=tip+V(cos(d)*.61,sin(d)*.61,.018)
                S.line(g,tip,end,(.029+.019*cos(t*31+j))*(1-release),'ffd670' if j%2 else 'ff72b2',7,'log')
                tip=end
        g.lamps.append((ct,7.,V(1.6,.65,.27)))
        glow(g,ct+V(0,0,1),1.31,'ffbe56',.97)
        for j in range(3):
            v=(t-33.55-.06*j)
            if v>0:circ(g,ct,.15+v*(4+j*1.8),'ffdd88',X(.5*j)@Y(j*.42))
    if age>0:
        for j in range(56):
            d=V(cos(j*2.4),.27+.54*sin(j*4.3),sin(j*2.4))
            c=ct+d*(1+age*(8+j%6))-up*age*age*5.6
            if c[1]>-.52:g.geom('crag',c,.057+.10*(j%4),'87484a',87,Y(12*age+j)@X(7*age))
        for j in range(15):
            a=j*pi*2/15;last=W(0,.095,.31)
            for l in range(9):
                d=a+.31*sin(3.61*l+4*j)
                end=last+V(cos(d),0,sin(d))*e(age,0,.28)
                S.line(g,last,end,.052,'ff8c33',7,'log');last=end
        g.flash=.71*(1-e(age,0,.23))
        for j in range(9):glow(g,q-up*(j*.24),.33,'ffda5e',.52*(1-j/10))
    if t<32:return look(p+V(.9,.12,0),-.86+.72*e(t,31,32),.42,6.76-1.4*e(t,31.11,31.94),35,-.11)
    if t<33.12:return look(b+V(-.49,.96,-.4),-2.42,.48,8.33-1.7*e(t,32,33.12),40,.11)
    if t<34.3:return look(ct-up*.27,1.63-2.18*f,1.48-.54*f,13.4-2.42*f,38,.033*sin(t*9))
    if t<35.12:
        v=e(t,34.28,35.12)
        return look(W(0,1.97+v*5.62),-4.24+3.68*v,7.84-7.03*v,14.4+1.1*v,43,-.13+.21*v)
    return look(q,.53,.04,5.44-2*e(t,35.12,36),36,.127-.33*e(t,35.12,36))
def hatch(g,t):
    # Hand the falling shell to the exact point where main gathers its last motes.
    v=u(t,36,37.41);p=H.little_path(37.22)
    q=p+up*(6.9*(1-v*v))+V(.47*sin(pi*v),0,0)
    for i,pt in enumerate([H.red(37.24),H.blue(37.24)]):
        cast(g,t,i,pt,.52*(-1)**i,-.67,(-1)**i*.12,.16,.75)
    egg(g,t,q,1-e(t,37.41,37.64),e(t,36.88,37.41))
    a=t-37.41
    if a>0:
        for j in range(17):
            d=V(cos(j*2.4),sin(j*2.4),cos(j*1.44))
            g.geom('splinter',p+d*(.33+4*a)-up*3*a*a,V(.16,.085,.121),'ffce6c',87,Y(j)@Z(a*14))
        glow(g,p,1.72,'ffe1ff',1.4)
        g.flash=.56*e(t,37.45,37.7)
    return look(q,.69-.51*v,.53,3.28+1.31*v,36,-.21+.23*v)
# Frame addresses in originalPicture are zero based. All unlisted frames are
# native 3-D inserts in main's actual renderer, lit and occluded with its terrain.
cuts=[(0,15,0),(155,266,74),(308,568,396),(568,644,186),(804,930,263),(1133,1200,1133)]
def copy_from(i):
    for lo,hi,a in cuts:
        if lo<=i<hi:return a+i-lo
    return None
def stage(t):
    g=C.newscene(t);g.clock=T;H.NOW_[0]=t
    F.LOOK.clear();F.LOOK.update(H.atmosphere(4.91))
    F.LOOK.update(dof=.16)
    if N<112:cam=start(g,T)
    elif N<155:
        g,*shot=H.stage(t);cam=shot[:4]
        v=u(N,112,154)
        p=W(6.65*v*v,1.93+4.16*sin(v*pi*.87),1.31-.65*v)
        egg(g,T,p)
    elif N<308:cam=catch(g,T)
    elif N<804:cam=buried(g,T)
    elif N<1080:cam=finale(g,T)
    else:cam=hatch(g,T)
    S.VIEW[0]=cam[0]
    return g,*cam,1.,1.
def when(i):
    if i<112:return 1.86+.17*i/112
    if i<155:return (i-81+31)/30
    if i<308:return 7.19+.015*(i-266)/42
    if i<804:return 9.738+.03*(i-644)/160
    if i<1080:return 35.23+(i/30-34.28)*.57
    return 36.18+(i-1080)/53*.67
def configure():
    C.stage=stage
    F.MAKE_WRECK=None;F.WRECK_TIME=lambda t:None
    F.WARP=lambda z:H.holds(z) if 112<=N<155 else z
    F.FILM=lambda z:z
    F.REACTIONS=lambda t:([],[],[])
    F.IMPACTS=[(35.23-.57*.69,(1.,.65,.16),1)]
    F.RUSH=[(2.03,.022),(35.23,.033)]
    F.SHOCKS=[(2.05,.037),(35.23-.57*.69,.036),(35.23,.071)]
    F.CALM=lambda t:.28 if N<112 or 644<=N<804 else 1.
    F.OCCLUDERS=[];F.SETTLE=[];F.BLASTS=[]
    F.WORLD_SPEED=lambda t:0.
    F.STILLNESS=lambda _:T
    old=F.Theatre.volumes
    F.Theatre.volumes=lambda self,t:old(self,0.)
    F.previous=lambda t:(None,*PREV,1.,1.)
    orig=C.stage
    def remember(t):
        global PREV,last
        out=orig(t)
        PREV=out[1:5] if N in (15,63,76,90,112,129,137,155,266,644,718,775,930,960,994,1029,1054,1080) or last is None else last
        last=out[1:5]
        return out
    C.stage=remember
    C.SHOUT[0]=lambda _:gate(T,32.66,33.52,34.25,34.67)
    # Each rendering pass still uses the original labels and masks. No other
    # battlefield is seen during the inserts.
    world.PANO_SIZE=(1792,560)
def render():
    global T,N,last
    last=None;T=0.;N=0;configure()
    m=time.time();app=F.Theatre()
    print('ready',time.time()-m,flush=True)
    path=root/'additions';path.mkdir(exist_ok=True)
    todo=[i for i in range(1200) if copy_from(i) is None]
    first=[24,58,72,84,100,114,130,279,298,664,709,758,795,949,978,1017,1037,1064,1097,1125]
    for i in first+todo:
        N=i;T=i/30
        if i in first:first_mark=True
        name=path/('%04d.png'%i)
        if name.exists() and i not in first:continue
        im=app.frame40(when(i))
        if i in first and not (path/('proof%04d.jpg'%i)).exists():
            im.resize((480,270)).save(path/('proof%04d.jpg'%i),quality=94)
            print('sample',i,round(time.time()-m,1),flush=True)
            last=None
            continue
        im.save(name,compress_level=1)
        if i%15==0:print(i,round(time.time()-m,1),flush=True)
    print('complete',time.time()-m)
if __name__=='__main__':render()
