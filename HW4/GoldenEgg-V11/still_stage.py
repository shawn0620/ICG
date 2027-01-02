"""A single GPU performance with a continuous chase coordinate system.
The choreography curves take local times, while screen time is never rewound."""
import goldcut as G
import sys
sys.path.insert(0,str(G.root))
import nova_shots as N
from goldcut import H,S,F,C,root,V,X,Y,Z,W,up,look,mix,u,e,gate,glow,sin,cos,exp,pi,np
from replay import world
def source(i):
    if i<81:return .04+.97*(i/81)**2.5
    if i<266:return (i-50)/30
    if i<313:return 7.185+.018*(i-266)/47
    if i<558:return (i+119)/30
    if i<588:return H.film(19.435+(i-557)*.033)
    if i<644:return (i-351)/30
    if i<842:return 9.734+.025*(i-644)/198
    if i<865:return 9.759+(i-842)*.02063
    if i<978:return (i-558)/30
    return 14.045+.0019*u(i,978,1199)
def warp(x):
    if 558<=G.N<588:return H.story(x)
    if 634<=G.N<=639:return 9.4+(G.N-633)/30
    if 644<=G.N<865:return x
    return H.warp(x)
def tween(a,b,v):return tuple(mix(x,y,v) for x,y in zip(a,b))
def reel(g,cam):
    cam=relay(g,cam,G.N)
    S.VIEW[0]=cam[0]
    return (g,*cam,1.,1.)
def streak(g,p,flight,r,c,k):
    if k<.001:return
    g.sparks.append((*p,r,*S.rgb(c),k,12.,0.,0.,*flight,0.))
def wake(g,p,velocity,r,col,strength,seed=0):
    if strength<.001:return
    d=S.unit(velocity)
    v=S.unit(np.cross(d,V(0,0,1)))
    w=S.unit(np.cross(v,d))
    for j in range(24):
        a=j*2.4+seed
        f=(j*.618+G.T*2.35)%1
        q=p+(v*cos(a)+w*sin(a))*r*(.82+.36*f)-velocity*(.28+2.42*f)
        streak(g,q,velocity*(1.+1.78*((j*17)%23)/23.),.021+.026*(j%3),col,strength*(1-f)*.8)
def begin(g,i):
    t=G.T
    if i<41:
        v=e(i,4,40)
        q=W(.16*sin(3*t),11.-8.88*v,.12)
        N.relic(g,t,q,1.)
        for j in range(34):
            b=j*2.399;t0=(j*.618+t*1.7)%1
            streak(g,q+V(cos(b)*.52,t0*3,sin(b)*.52),V(0,-.75,0),.02,'ffc55a',(.75-.75*t0)*gate(i,4,15,32,40))
        a=1.02-.88*v;z=3.48+2.1*v
        return look(q,-z*sin(a),-.61+2.1*v,z*cos(a),35,-.17+.21*v)
    who=int(i>=61)
    s=1-2*who
    f=i-41-20*who
    v=e(f,3,18)
    p=(H.red,H.blue)[who](source(i))
    p=p+V(-s*3.5*(1-(f/19)**2.7),.16*(1-v),0)
    H.actor(g,t,who,p,s*(.44+.74*v),-.15+.23*v,-s*.12*v,
        (.48*gate(f,3,5,5,7),.24+.74*e(f,3,10),.48-.42*e(f,3,9),.01),
        squash=1-.18*gate(f,5,9,10,17)-.115*e(f,12,19),axis=up,hands=False)
    wake(g,p,V(s*1.26,-.09,0),.89,('ff8032','72deff')[who],e(f,6,14))
    if who:F.LOOK['white']=.92*e(i,76,81)
    cam=look(p+V(s*(.36+.31*v-.98*e(f,14,21)),0,0),s*(2.1-1.7*v),.22-.37*v,3.3+1.5*v,39,s*(-.11+.22*v))
    # During tracking, the subject stays sharp and the background still streaks.
    runner=sys.modules['__main__']
    if getattr(runner,'last',None) is not None and hasattr(runner,'app'):
        runner.last=tween(cam,runner.last,.27+.36*e(f,14,19))
    return cam
def intercept(g,i):
    # Blue recoils and winds up the stop. Red still owns the prize.
    t=i/30
    d=i-265
    v=e(i,265,304)
    pos=H.blue(7.167)
    b=mix(pos,H.blue(14.4),v)+V(-.81*sin(pi*v),.45*sin(pi*v)+.28*sin(d*.37)*exp(-d*.081),0)
    red=mix(H.red(7.167),H.red(14.4),v)
    H.actor(g,t,0,red,.94,0,0,(0,.78,.26,0),hands=False)
    H.actor(g,t,1,b,-.81+.21*v,-.33+.29*v,.37*exp(-d*.066)*sin(d*.37),
            (1-e(i,267,274),.38+.58*e(i,283,297),.54-.42*v,0),
            squash=1+.19*exp(-d*.092)*cos(d*.37)-.17*gate(i,286,291,293,298),axis=up,hands=False)
    treasure(g,red+V(-.06,1.69,.02),.92,i)
    q=b+V(0,.05,-.31)
    if d<20:
        for j in range(72):
            a=j*2.4
            j0=d+8+j%4;pt=pos+V(cos(a)*j0*.18,-2.53+(.196+.037*(j%5))*j0-.014*j0*j0,sin(a)*j0*.16)
            g.geom('splinter',pt,V(.092,.16,.096),'ae725b',0,Z(a+t*5))
    if i>=289:
        age=(i-289)/24
        g.spark(q+V(0,0,.31),.32+age*1.68,'66cfff',.29*sin(pi*age),2)
        for j in range(24):
            a=j*pi/12
            n=V(cos(a),sin(a),0)
            streak(g,q+n*(1.6-age*.73),-n*.77,.032,'89edff',.81*sin(pi*age))
    env=e(i,265,312)
    aim=b+V(-.31*sin(env*pi)-.03*e(i,287,311),.14+.29*sin(env*pi),.02)
    cam=look(aim,-2.86,.39-.95*env,6.75-3.54*env,34,-.06-.13*env)
    return tween(H.camera(7.167),cam,e(i,265,279))

def canyon_geometry(i):
    # The last instances in film40.terrain are camera wipe columns for
    # the original chase. Exclude these props once we pass the last ridge.
    # Keep every terrain/river mesh and the 3D background in place.
    app=getattr(sys.modules['__main__'],'app',None)
    if app is None:return
    if i>=558:
        if not hasattr(app,'flight_rocks'):
            app.flight_rocks=app.rocks
            vertices=np.frombuffer(app.rocks._content[0][0].read(),dtype='f4').reshape(-1,15)
            visible=~np.isclose(vertices[:,10],-1.) & ~np.isclose(vertices[:,10],-.8)
            assert not visible.all() and visible.sum()%3==0
            buf=app.ctx.buffer(np.ascontiguousarray(vertices[visible]).tobytes())
            app.arena_rocks=app.ctx.vertex_array(app.rock,[(buf,'3f 3f 3f 1f 1f 4f','pos','nrm','chunk','seed','cap','axis')])
            print('3D foreground faces culled:',(~visible).sum()//3,flush=True)
        app.rocks=app.arena_rocks
    elif hasattr(app,'flight_rocks'):app.rocks=app.flight_rocks
def pose(t):
    canyon_geometry(G.N)
    i=G.N
    H.NOW_[0]=t
    if 81<=i<266 or 313<=i<558 or 588<=i<644 or 865<=i<978:
        data=stopped_scene(t,i)
        g=data[0];cam=data[1:5]
        if i<112:
            N.relic(g,G.T,W(0,2.12,.02),.92)
        elif i<235:
            cam=first_rebound(g,cam,i,t)
        if 232<i<256:
            wake(g,H.blue(t),V(1.22,-.21,.04),.82,'91ddff',gate(i,232,237,251,256))
        if 529<=i<558:
            wake(g,H.red(t),V(-1.21,.025,-.035),.79,'ff975c',e(i,529,533))
            wake(g,H.blue(t),V(-1.44,.01,.04),.81,'8bd8ff',e(i,537,551))
        if 589<=i<644:cam=tumbling(g,i,t,cam)
        if 588<=i<603:
            g.gaze[1,3]=1-e(i,588,601)
            wake(g,H.red(t),V(-.74,-.23,0),.83,'ffbb68',1-e(i,588,599))
        return reel(g,cam)
    g=C.newscene(t);g.clock=G.T
    F.LOOK.clear();F.LOOK.update(H.atmosphere(4.91));F.LOOK['dof']=.1
    if i<112:
        F.LOOK['white']=1-e(i,0,7)
        cam=begin(g,i)
    elif i<313:cam=intercept(g,i)
    elif i<588:cam=chase(g,i,t)
    elif i<865:cam=counter(g,i,t)
    else:cam=resolve(g,i)
    return reel(g,cam)

def chase(g,i,t):
    # The moving coordinate frame already advances down the valley. Red
    # starts with her incoming tangent, tumbles, drops and brakes on rock.
    f=u(i,557,588)
    f1=e(i,557,588)
    a0=H.red(19.435);b0=H.blue(19.435)
    a1=H.red(7.9);b1=H.blue(7.9)
    impact=583
    red=mix(a0,a1,f1)+V(-.43*sin(pi*f),1.68*sin(pi*f)-1.56*gate(i,576,583,583,591),-.84*sin(pi*f))
    blue=mix(b0,b1,f1)+V(-1.72*sin(pi*f),.74*sin(pi*f),.29*sin(pi*f))
    roll=pi*1.97*(1-(1-f)**2)+.31*gate(i,580,583,583,588)
    H.actor(g,t,0,red,.95*f,.26*(1-f),roll,(1-e(i,574,581),.87,.69,-.81),
        squash=1-.39*gate(i,580,583,583,588),axis=up,hands=False)
    H.actor(g,t,1,blue,-1.06,-.09,.25*sin(f*pi),(0,.97,.29,0),hands=False)
    g.gaze[1,3]=e(i,566,575)
    wake(g,red,V(-1.21,-.84*f,0),.79,'ff975c',1-.44*f)
    wake(g,blue,V(-1.44,-.32*f,0),.81,'8bd8ff',1-.32*f)
    if i>=570:
        C0=H.crowd(7.9)
        for j in range(24):
            # Peel off in flight. The group arrives in the team's attack formation.
            w=e(i,570+j*.41,588)
            if w<=.003:continue
            q=mix(blue,C0[j],w)+V(.14,.49,.33)*sin(pi*w)
            H.one_clone(g,7.9,j,q,.72*w*e(7.9,7.66+.012*j,7.86+.012*j),(1-w)*3.15)
            wake(g,q,V(-.66,0,.03),.48,'92f5ff',.28*w)
    if i>=impact:
        age=(i-impact)/30
        for j in range(53):
            a=j*2.4
            v=V(cos(a)*(3+j%9),3+j%5,sin(a)*5)
            r=red+V(cos(a)*.68,-.52,sin(a)*.5)+v*age-up*age*age*8
            g.geom('splinter',r,V(.072,.109,.048),'bc7859',0,Z(a+t*9))
            streak(g,r,v*.047,.047,'ffc667',.51)
        g.spark(red,.98+age*8,'ffb573',.74*exp(-13*age),2)
    target=mix(red,blue,.25+.36*sin(pi*f))
    aim=target+V(0,.19,0)
    mid=look(aim,.65,1.08,14.1-4.36*sin(pi*f),46,-.18*sin(f*pi))
    return tween(tween(H.camera(19.435),mid,e(i,557,570)),H.camera(7.9),e(i,570,588))


from nova_shots import flash,bluebody,zap,slots,hits,priority,attackers
def counter(g,i,t):
    if i<842:
        cam=siege(g,i)
        if i<658:
            strength=1-e(i,644,658)
            for j in range(28):
                a=j*2.4
                g.launch(H.red(9.73),V(cos(a)*6,4+j%5,sin(a)*6),(i-641)/30,.067,'f4aa66',strength*.91,5)
        return cam
    # Pressure breaks the front row first, then unseats the whole formation.
    base=W(-10.35,1.06,.66)
    v=e(i,841,863)
    lift=e(i,842,851)
    charge=gate(i,841,846,848,859)
    age=max(i-844,0)
    p=mix(base,H.red(t),v)+up*(1.03*sin(pi*v))
    H.actor(g,t,0,p,.55*v,0,.035*sin(i*.27),(.0,.95,.77-.65*v,.0),
            squash=.54+.47*lift+.26*gate(i,844,847,848,854),axis=up,hands=(i>=853))
    g.gaze[0,3]=1+1-e(i,851,863)
    H.actor(g,t,1,steal(i),-.8,0,-.47*charge,(charge,.81,.29,0),hands=False)
    g.eclipse=.85*(1-lift)
    F.LOOK['dof']=.04+.91*e(i,857,865)
    if i>852:C.bloom(g,t,p)
    if i<850:
        for s in (-1,1):zap(g,p+V(.37*s,0,.99),s,1-e(i,843,850),17*s+i//2)
    group=H.crowd(t)
    for j in range(24):
        end=group[j]
        rel=end-base
        axis=S.unit(V(rel[0],0,rel[2]))
        # Clear the sightline without moving a body through the camera.
        if axis[2]>.7:axis=S.unit(axis+V(.68 if axis[0]>0 else -.68,0,0))
        a=j*2.4
        near=base+axis*(1.46+.17*(j%4))+up*(.16+.75*(j%4))
        if axis[2]>.26:
            near[2]=min(near[2],base[2]+.34)
            near[0]=base[0]+(1 if axis[0]>0 else -1)*1.68
        if j<7:inside_point=base+V(1.76*cos(a),1.36*sin(a),-1.31)
        elif j<13:
            s=-1 if j<10 else 1
            inside_point=base+([V(s*1.43,-.083,.46),V(s*1.21,.98,.16),V(s*1.18,-.91,.71)][(j-7)%3])
        elif j<15:inside_point=base+(V(0, .99,-.08) if j==13 else V(0,-.88,.59))
        else:inside_point=base+V(cos(a)*1.5,1.26+sin(a),-1.9)
        near=mix(inside_point,near,e(i,842,848))
        start=844+.56*(j%4)
        f=u(i,start,864)
        radial=1-(1-f)**2.4
        q=mix(near,end,radial)
        q+=up*((1.26+.86*(j%5))*4*f*(1-f))
        q+=axis*((1.4+.55*(j%4))*sin(pi*f))
        if q[2]>base[2]+.3:
            margin=1.74+1.48*e(i,843,853)
            side=-1 if rel[0]<0 else 1
            q[0]=mix(q[0],base[0]+side*max(margin,abs(q[0]-base[0])),e(i,843,848))
        if q[2]>p[2]+.3:
            q[2]=mix(q[2],min(q[2],p[2]+.43),e(i,858,864))
        spin=(1 if j%2 else -1)*2*pi*radial
        bluebody(g,q,.86-.14*f,Z(spin+.1*sin(a))@Y(-axis[0]*.91),1.-.2*gate(i,start-2,start,start+1,start+4))
        flight=axis*1.18+up*(1.26-2.3*f)
        if 0<f<.76:wake(g,q,flight,.54,'92ddff',.57*gate(f,0,.1,.4,.76),j)
    blastfield(g,p,i)
    # Fast pull back as the pressure front expands. Stay wide for the debris arc.
    open_=e(i,842,851)
    aim=p+up*(1.31*open_)
    r=3.11+14.2*open_
    shake=exp(-.34*age)*charge
    cam=look(aim,-.045-3.55*open_+.32*sin(i*7)*shake,.078+4.8*open_+.52*shake*cos(i*3),r,34.2+4.8*open_,.065*sin(age*.33)*charge)
    return tween(cam,H.camera(t),e(i,856,865))

def blastfield(g,p,i):
    d=i-844
    k=gate(i,841,845,849,863)
    g.flash=.68*gate(i,842,845,845,848)
    if i<=843:return
    # Two irregular advancing shock fronts at distinct heights.
    floor=W(-10.35,.13,.66)
    g.lamps.append((p,10.5,V(1.,.086,.33)*k))
    glow(g,p,.88+.28*max(d,0),'ff3b92',.55*k)
    for j in range(31):
        a=j*2.4
        v=V(cos(a),.41+.16*(j%5),sin(a))
        r=.31+max(d,0)*(.55+.049*(j%8))
        streak(g,p+v*r,v*r*.76,.102,'ffe8a8' if j%4==0 else 'ff5da4',1.5*k)
    for n in range(2):
        age=d-2*n
        if age<0:continue
        fade=1-e(age,7,14)
        r=.73+age*(.92-.13*n)
        if fade<.01:continue
        last=None
        for j in range(81):
            a=j*pi/40
            offset=V(cos(a),0,sin(a))
            q=floor+offset*r*(1+.019*cos(11*a-d))+up*(.14+.19*(1+sin(5*a+d))+.67*n)
            if last is not None:
                S.line(g,last,q,(.054+.023*sin(a*4))*fade,'fff6d9' if n==0 else 'ff6cb4',7,'log')
                streak(g,q,offset*.91,.083,'ff7d96',1.26*fade)
            last=q
            if j%4==0:g.spark(q,.52+.08*age,'ff9372',.31*fade,9,0.)
    for j in range(94):
        a=j*2.4
        v=V(cos(a),.17+.132*(j%8),sin(a))
        travel=max(0,d-.43*(j%5))
        q=p+v*(.68+(.36+.082*(j%6))*travel)-up*.018*travel**2
        if travel>0:
            size=(.63+.21*(j%3))*k
            g.geom('petal',q,V(.093,.205,.071)*size,'ff8ac0' if j%3 else 'ffe3ea',92,Z(a)@Y(i*.54+a))
            streak(g,q,v*(1.+.54*(j%3)),.079,'ff76ad',1.17*k)
            if j%3==0:
                q=floor+v*(1+.74*travel)-up*.024*travel**2
                g.geom('splinter',q,V(.16,.23,.11)*size,'8a4948',0,Z(a+travel*.51))
    for j in range(9):
        a=j*2.4
        v=V(cos(a),.25+.15*(j%5),sin(a))
        last=p+v*.91
        for n in range(1,11):
            q=p+v*(.91+n*(.16+.093*d))+V(.26*sin(j*16+n*42+i//2),.34*cos(n*45+i//2+j),.05)
            S.line(g,last,q,.065*k,'ff3694',7,'log')
            S.line(g,last+V(0,0,.055),q+V(0,0,.055),.028*k,'fff4eb',7,'log')
            last=q
def siege(g,i):
    base=W(-10.35,0,.51)
    press=e(i,706,767);dark=e(i,743,779)*(1-e(i,829,852))
    g.eclipse=dark*.85
    F.LOOK['world']=(.115,.054,.19,dark*.71)
    t=i/30
    if i>=778:return inside(g,base,i)
    # The landing rebounds into a left hook, a right and a third intercept.
    # All impulses are local to the original canyon. The first clone returns at 699.
    blows=[(-1,655,6),(1,668,10),(-1,681,4),(1,691,17)]
    x=bob=jolt=0.
    for sign,at,_ in blows:
        a=i-at
        push=gate(a,-4,0,1,7)
        x+=sign*(.76*push-.31*gate(a,-10,-6,-5,-2))
        bob+=.4*push
        jolt+=.22*gate(a,-2,0,1,5)
    recoil=gate(i,644,648,649,656)
    bob+=.57*recoil
    x-=.38*recoil
    # Recoil is measured from each actual contact. Horizontal follow-through
    # reverses on the second body check, then a rising blow sets up the spike.
    heave=gate(i,721,728,730,737)
    offset=0.;lift=0.;shock=0.;tilt=0.;compress=0.;kick=0.
    for n,at in enumerate(hits):
        h=i-at
        if not 0<=h<13:continue
        side=1 if n%2==0 else -1
        strength=[1.,1.08,.87,1.25,.86,.83,.71,.69][n] if n<8 else .55 if n<14 else .35
        lag=exp(-h*.46)*strength
        wave=(1-(1-u(h,0,3))**2)* (1-e(h,3,9 if n<=1 else 6))
        offset+=side*wave*strength*(1.51 if n<2 else .56 if n<6 else .22)
        lift+=wave*strength*(.86 if n<2 else 1.86 if n==2 else -.54 if n==3 else .12)
        if n==3:lift-=1.1*gate(h,-1,0,1,3)
        tilt-=side*wave*strength*(.71 if n<3 else .28)
        shock+=lag
        compress+=lag*(.31 if n<8 else .16)
        kick+=side*lag
    bob+=.45*heave+.13*sin(i*.81)*gate(i,697,703,737,752)
    flinch=min(1.,shock)
    p=base+V(x+offset,max(.54,.61+.41*e(i,644,655)+bob+lift-.27*press-.22*flinch),.09+.26*lift)
    k=.55+.47*e(i,644,654)-.19*gate(i,649,651,652,654)-.21*gate(i,659,663,664,667)-.20*gate(i,671,675,676,680)+jolt-.26*press+.26*heave-compress
    k=max(.47,k)
    H.actor(g,t,0,p,x*1.65-.32*offset,.01,-x*.39+tilt+.22*kick,
            (max(1-e(i,645,653),flinch),.96,.78,-.64 if i>700 else 0),squash=k,axis=up,hands=False)
    if 699<=i<=718 and abs(offset)>.17:
        wake(g,p,V(.78*offset,.3,.02),.73,'ff8632',min(.78,abs(offset)*.64))
    H.actor(g,t,1,steal(i),-.87+.33*e(i,729,743),-.16,.22*sin(.25*i),(.08,.99,.39,-.44),hands=False)
    crowd=H.crowd(9.73)
    # Assign the closest open landing sockets to the two flanks.
    order=[1,0,3,2,5,4,7,6,9,8,11,10,12,13,15,14,17,16,19,18,20,21,22,23]
    for idx,(j,hit) in enumerate(zip(attackers,hits)):
        m,a,off=slots[priority[order[idx]]]
        d=V(sin(a),0,cos(a))
        h=i-hit
        side=-1 if idx%2==0 else 1
        margin=1 if crowd[j][0]>base[0] else -1
        # Keep the uncommitted pack running in the background. The next
        # attacker breaks off into a clear foreground lane before launching.
        park=base+V(margin*(4.7+1.04*(j%4)+.74*sin(i*.24+j)),1.16+.85*(j%3)+.6*sin(i*.21+j),
                   -2.36-.93*(j%4)+1.18*cos(i*.15+j))
        q=mix(crowd[j],park,e(i,644,658))
        roll=.12*sin(i*.22+j)
        speed=0.;squash=1.;yaw=-margin*.85
        for sign,at,actor in blows:
            if j!=actor:continue
            age=i-at
            approach=base+V(sign*5.84,1.82+.84*(j%2),-.24)
            q=mix(q,approach,e(age,-13,-5))
            meet=base+V(sign*2.33,1.37,.52)
            entry=u(age,-6,0)**1.86
            fly=1-(1-u(age,0,8))**2
            q=mix(q,meet,entry)+V(sign*4.57*fly,2.42*sin(pi*.79*fly),-1.55*fly)
            roll+=sign*4.4*fly
            if -6<=age<8:
                velocity=V(sign*(-1.47 if age<0 else 1.22),-.19 if age<0 else .49,-.06)
                wake(g,q,velocity,.6,'81e7ff',gate(age,-6,-3,3,8))
                squash+=.42*gate(age,-6,-3,-1,0)-.32*gate(age,-1,0,1,4)
                roll+=sign*1.36*gate(age,-6,-3,-1,0)
            if -5<age<7:
                f=gate(age,-5,0,1,7)
                tip=p+V(sign*(.62+.41*f),.04,.41)
                C.line(g,p+V(sign*.49,-.09,.32),tip,.18*f,'c80f41',94,'cyl')
                C.fist(g,6.04,tip,V(sign,0,0),1.01*f,1.53)
                if age>=0:
                    flash(g,tip+V(sign*.36,.06,.41),exp(-age*.5),sign)
                    g.lamps.append((tip,3.62,V(1.,.43,.08)*exp(-age*.78)))
                if age<0:wake(g,tip,V(sign*.65,.01,0),.33,'ffad54',.87*f)
        if h>=-13:
            # One continuous windup, dash, compression, carry, then settle.
            overhead=idx==3 or idx>=20
            start=base+V(side*(1.4 if overhead else 6.14+.31*(idx%3)),6.52 if overhead else (1.1 if idx==2 else 1.35+.71*(idx%5)),.24-.5*(idx%3))
            q=mix(q,start,e(h,-13,-6))
            travel=u(h,-6,0)**1.85
            settle=e(h,1,9)
            contact=base+V(side*1.32,1.24,.36)
            if idx==2:contact=base+V(-1.19,.79,.42)
            if idx==3:contact=base+V(.19,1.89,.28)
            if idx>=4:contact=mix(base+off,base+V(side*1.35,1.23,.26),.58 if idx<8 else .1)
            flight=S.unit(contact-start)
            q=mix(q,contact,travel)+up*(.31*sin(pi*travel))
            carry=gate(h,0,3,3,8)
            q=mix(q,base+off,settle)+V(offset*.82,lift*.75,.04)*carry
            q+=d*(.24*exp(-max(0,h)*.27)*sin(max(0,h)*.95)+.65*heave)*travel
            q+=up*(.18*exp(-max(0,h)*.26)*sin(max(0,h)*.49)+.22*heave)*travel
            speed=gate(h,-6,-3,-1,0)
            roll=mix(roll,-side*.92,e(h,-9,-4))+side*.28*sin(i*.33)*speed
            roll=mix(roll,.13*sin(j+i*.14),e(h,-1,5))
            yaw=mix(-side*.67,-sin(a)*1.21,settle)
            squash=1+.33*speed-.34*gate(h,-1,0,1,4)+.11*gate(h,2,4,4,7)
            if speed>.01:
                wake(g,q,flight*1.5,.57,'6ee8ff',1.15*speed,j)
                for n in range(4):
                    origin=q+V(0,.23*(n-1.5),.16)
                    streak(g,origin,flight*(2.1+.44*n),.076,'94fbff',speed*.96)
                if idx<8:
                    # White leading bow, shards of spray tracing the actual dash.
                    v0=S.unit(V(-flight[1],flight[0],0))
                    for r in range(-5,6):
                        theta=r*.25
                        front=q+flight*(.78*cos(theta))+v0*(.74*sin(theta))+V(0,0,.26)
                        streak(g,front,flight*(.16+.023*r*r),.071,'baffff',1.68*speed)
            if 0<=h<=4:
                strike(g,contact+flight*.48,flight,h,idx)
        else:travel=0.
        bluebody(g,q,.72+.107*travel,Z(roll)@Y(yaw),squash)
    f=e(i,644,654);orbit=e(i,667,749)
    ang=-.28+.58*orbit
    z=5.97+2.43*orbit-1.11*e(i,761,779)-3.92*u(i,770,778)**2
    speed=gate(i,644,652,689,707)
    z+=speed*(.49+.69*cos((i-646)*.48))
    ang+=speed*(.28*sin((i-644)*.136)+.11)
    aim=base+V(.22*x,1.26+.49*press+.75*recoil+.14*bob,.16)
    eye=aim+V(z*sin(ang)+.08*jolt*sin(i*16),.67+2.42*orbit-2.31*u(i,770,778)**2+.88*recoil,z*cos(ang))
    # The camera lags the victim, then catches up on the recoil.
    aim+=V(.42*offset,.32*lift+.48*gate(i,712,718,719,724),.15*flinch)
    eye+=V(.27*offset-.16*kick,.28*lift+.14*flinch*sin(i*7),.46*flinch+.81*gate(i,646,652,690,698)+.87*gate(i,689,697,716,730))
    a0,a1,l,b=H.camera(9.73)
    return mix(a0,eye,f),mix(a1,aim,f),mix(l,36.,f),mix(b,-.055+.11*orbit+x*.16+.056*kick+.045*offset,f)

def inside(g,base,i):
    # Cut through the front of the mass into a narrow space beneath the cap.
    t=i/30; strain=gate(i,790,797,800,806)+.57*gate(i,809,813,814,819)
    pressure=e(i,778,821)
    spark=gate(i,820,824,847,850)
    lift=e(i,841,852)
    p=base+V(.032*sin(i*2.4)*(1-lift),1.17-.11*pressure+.09*strain+lift*.27,.15)
    k=.88-.34*pressure+.18*strain+.51*lift
    closed=gate(i,783,791,820,823)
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
    if i>=820:
        surge=gate(i,820,833,838,842)
        glow(g,p+up*.08,1.61,'ff468c',surge*.22)
        for j in range(19):
            a=j*2.4; d=V(cos(a),sin(a),.33); r=1.81-((i+j*7)%13)*.076
            streak(g,p+d*r,-d*.37,.018,'ffbeda',surge*.9)
    push=e(i,778,822)
    return look(p,.15*(1-push)-.83*lift,.078,4.55-1.44*push+1.58*lift,34.2,.053*(1-push)-.075*lift)

relic=N.relic
def resolve(g,i):
    t=i/30.
    P=W(.27,4.72,.61)
    # Blue leaves the last slash airborne, with a large negative Y velocity.
    # Catch her fall and let the prize retain the rebound velocity she loses.
    b0=H.blue(13.96667)
    floor=1.04;dt=i-977
    b1=W(2.92,floor,.23);r1=W(-2.91,1.04,.27)
    blue=mix(b0,b1,1-(1-u(i,977,1044))**2)
    h=max(0.,b0[1]-floor-1.45*dt-.035*dt*dt)
    h+=1.72*4*u(i,981,996)*(1-u(i,981,996))+.44*4*u(i,996,1005)*(1-u(i,996,1005))
    blue[1]=floor+h
    red=mix(H.red(13.967),r1,e(i,978,1042))
    for tick in (981,996):
        age=(i-tick)/30
        if 0<=age<.65:
            pt=V(5.05 if tick==981 else 1.61,.17,.74)
            for j in range(42):
                a=j*2.4
                v=V(cos(a)*(4+j%6),3+j%5,sin(a)*4)
                r=pt+v*age-12*age*age*up
                g.geom('splinter',r,V(.053,.09,.044),'c48765',0,Z(a+t*9))
                streak(g,r,v*.046,.041,'ffbb6d',.53*exp(-age*4))
            g.spark(pt,.71+age*8,'ffd9ae',.78*exp(-9*age),2)
    wake(g,blue,V(-.12,-1.3,.025),.78,'ff86b9',1-e(i,978,984))
    released=1-(1-u(i,981,1014))**2
    q=mix(V(4.12,1.86,.94),P,released)+V(0,1.76*sin(pi*released),0)
    if i<981:q=blue+V(-1.44,.56,.27)
    a=i-1018
    age=i-1054
    kick=0 if a<0 else exp(-.139*a)*sin(.83*a)
    q+=V(.24*kick+.26*gate(a,0,4,6,17),.139*kick+.08*sin(.096*min(i,1054)),0)
    q-=up*(1.28*e(i,1030,1054))
    q+=V(.031*sin(3*i),.017*cos(4*i),0)*gate(i,1043,1051,1051,1054)
    F.LOOK['world']=(1.,.10,.36,.42*(1-e(i,977,1015))+.48*gate(i,1011,1017,1022,1037))
    F.LOOK['domk']=1-e(i,977,990);F.LOOK['domc']=(1.,.1,.36)
    F.LOOK['dof']=.15
    g.eclipse=.2*(1-e(i,977,1015))+.66*gate(i,1011,1018,1022,1030)+.55*gate(i,1036,1052,1054,1072)
    if not hasattr(F,'egg_normal_impacts'):F.egg_normal_impacts=F.IMPACTS
    # Match the timing of the drawn impact pair from the previous blow.
    if i in (1018,1019):
        F.IMPACTS=[(14.+(1018-i)/30,H.PINKINK)]
    else:F.IMPACTS=F.egg_normal_impacts
    # The newborn follows two parabolic arcs and compresses on each landing.
    first=u(i,1054,1114)
    jump=u(i,1119,1170)
    tap=gate(i,1111,1114,1115,1119)
    last=gate(i,1167,1170,1171,1175)
    child=mix(q+V(0,.04,.14),blue+V(0,1.02,.06),first)+V(.21,9.5,2.63)*first*(1-first)
    child=mix(child,red+V(.03,1.01,.08),jump)+V(.11,8.5,2.32)*jump*(1-jump)
    child[1]+=.22*gate(i,1170,1176,1177,1184)-.24*tap-.14*last
    pop=gate(i,1054,1059,1060,1074)
    for j,pt in enumerate([red,blue]):
        s=1-2*j
        reaction=e(i,1022,1042)
        hop=gate(i,1035,1041,1043,1051)
        bounce=tap if j else last
        p=pt+V(-s*(.2*hop+.49*pop),.32*hop+.46*pop-.12*bounce,0)
        target=S.unit(mix(q,child,e(i,1053,1059))-p)
        yaw=np.arctan2(target[0],max(.8,target[2]))*.72
        shut=max(gate(i,1053,1055,1058,1063),j*(1-e(i,985,996)),bounce)
        joyful=e(i,1116,1142)
        stretch=1+.1*hop+.18*pop-j*(.43*gate(i,979,981,982,986)+.24*gate(i,994,996,996,999))-.22*bounce
        H.actor(g,t,j,p,yaw,-.46+.32*e(i,1141,1179),s*(.08+.23*pop)+j*3.08*(1-e(i,977,987)),(shut,.71*(1-reaction),.49+.33*hop+.32*pop,.85*joyful),squash=stretch,axis=up,hands=False)
    cut=e(i,1016,1019)
    grow=.27*cut+.29*e(i,1023,1030)+.44*e(i,1039,1053)
    shine=gate(i,1015,1018,1019,1025)+.54*gate(i,1025,1031,1033,1039)+e(i,1041,1054)
    size=.91+.25*e(i,979,991)
    if i<1054:relic(g,t,q,size,cut,grow,shine,0)
    if i<1024:
        for j in range(62):
            age0=(i-979-j*.25)*.037
            if age0<=0 or age0>1.32:continue
            pt=mix(blue+V(.74,2.2,0),P+V(-2.7,-1.55,-.63),age0)+V(.18*sin(j),2.87*sin(pi*age0)+.22*cos(j*4),.26*cos(j))
            g.geom('petal',pt,V(.074,.169,.045),'ffa4da' if j%2 else 'ff60ac',92,Z(j+.21*i)@Y(j))
    if i in (1018,1019):g.flame=q.copy();g.ice=q.copy()
    stamp(g,i,q)
    if 1016<i<1054:
        v=shine*.73+.1
        glow(g,q+V(0,0,.58),.59,'fd8fff',v*.62)
        g.lamps.append((q+V(0,-.7,.1),8.,V(1.46,.28,2.44)*v))
        for j in range(24):
            r=V(cos(j*2.4),sin(j*2.4),sin(j*7.4))
            pt=q+r*(.74+.78*((j*.361+i*.013)%1))
            g.spark(pt,.052,'ffd0ff',v)
    if age>=0:
        shatter(g,q,i)
        H.actor(g,t,2,child,.27*sin(i*.103),.03,.12*sin(i*.27)-2*pi*e(i,1056,1085)+.24*sin(jump*pi),
                (1-gate(i,1076,1084,1180,1187),0.,.42,.91),size=.46,squash=1-.31*tap-.25*last+.17*pop+.046*sin(t*9),axis=up,hands=False)

    if i<1013:
        aim=mix(blue+V(-.67,.62,.02),q,e(i,981,1000))
        cam=look(aim,-.51+.42*released,.14-.64*sin(pi*released),8.32-4.88*e(i,983,1013),36,-.08*(1-released))
        entry=H.camera(13.967)
        track=(entry[0]-up*min(5.,dt*1.1),entry[1]-up*min(6.9,dt*1.47),entry[2],entry[3])
        return tween(track,cam,e(i,977,990))
    impact=exp(-.28*max(0,a))*gate(i,1017,1018,1026,1030)
    aim=q+V(.09*impact*sin(i*22),.06*impact*cos(i*9),0)
    close=3.45-.49*e(i,1013,1017)+.53*impact+.26*kick
    blade=look(aim,-.09+.24*e(i,1013,1036),.096*kick,close,36,.087*kick-.09*gate(i,1013,1018,1020,1032))
    pair=(red+blue)*.5
    wide=look(mix(pair,q,.56),.47,.89,10.53-.83*e(i,1043,1053),36,.029)
    prep=tween(blade,wide,e(i,1032,1045))
    # Dolly in with the fracture then recoil, settling on the baby at the top.
    ignition=look(q,.12,.13,3.88,36,-.057)
    prep=tween(prep,ignition,e(i,1046,1054))
    if i<1054:return prep
    shake=exp(-age*.34)
    popcam=look(child+V(0,-.14,0),.12+.65*sin(first*4)+.19*shake*sin(i*16),.13-.84*sin(pi*first)+.21*shake*cos(i*3),3.91+1.64*gate(i,1054,1059,1063,1078)-1.21*e(i,1070,1094),35.5,-.061+.14*sin(pi*first))
    land=look(mix(blue,child,.57),.72,.19,4.68,35,-.04)
    cam=tween(popcam,land,e(i,1093,1112))
    centre=pair+V(-.33,.66,0)
    end=look(centre+up*(1.1*sin(pi*jump)),-1.+1.53*e(i,1141,1199),1.52,10.36-2.45*e(i,1150,1199),35,.025)
    return tween(cam,end,e(i,1117,1135))

def stamp(g,i,q):
    # The same bowed ribbons and sharp leading edge as the canyon sword cuts.
    a=i-1018
    if not -16<=a<=16:return
    eye=q+V(0,0,3.65)
    d=S.unit(V(1,.603,.024))
    normal=V(-d[1],d[0],0)
    point=q+V(0,0,.682)
    # The stream narrows as the crest catches up with the egg.
    for j in range(78):
        s=(a+1.24)*.56-j*.088+.035*a*abs(a)
        if abs(s)>4.55:continue
        width=.071+.0042*j
        r=point+d*s+normal*(.077*s*s+width*sin(2.37*j+.254*i))+V(0,0,.095*cos(j))
        g.geom('petal',r,V(.057+.019*(j%3),.137+.023*(j%5),.039),
               ('ff70ba','ffd4ec','ec408c')[j%3],92,Z(-.96+.62*sin(j))@Y(.41*j+i*.26))
        if j%3==0:streak(g,r,d*.64,.056,'ff9bd7',.8)
    if -6<=a<=11:
        w=gate(a,-6,-1,2,11)
        for n,(r,width,bow,offs,col) in enumerate([(3.84,.38,.79,-.24,'ff398f'),
                (3.57,.153,.66,-.215,'fff5fc'),(3.04,.093,1.,-.57,'ff72ca'),
                (2.89,.067,.64,.043,'ffccee')]):
            head=e(a,-6+.34*n,2+.31*n)
            tail=.999*e(a,1.2+.5*n,10+.42*n)
            H.slash(g,eye,point+normal*offs+V(0,0,.027*n),d,normal,r,width,bow,
                    col,w*(.93 if n<2 else .73),13.+n*5.4,tail,head,42)
        if -1<=a<=5:
            power=gate(a,-2,0,1,6)
            H.needle(g,eye,point-d*5.,point+d*5.,.05*power,'fffaff',power)
            glow(g,point,.77,'ffccf3',power)
        g.lamps.append((point,4.1,V(1.97,.15,.68)*w))
    if 0<=a<=15:
        g.flash=.43*exp(-.51*a)
        for j in range(39):
            r=j*2.4
            v=d*(.061+.076*(j%6))+normal*(.15*sin(r))+V(0,0,.052*cos(j))
            pos=point+d*(.63*sin(j))+a*v-up*(.009*a*a)
            g.geom('splinter',pos,V(.024,.085,.04)*(1-e(a,6,15)),'ffcf73',7,Z(j+a*.49))
            streak(g,pos,v*2.4,.045,'ff98c6',1-e(a,2,14))
            if j%4==0:glow(g,pos,.16,'fff0db',1-e(a,0,12))

def shatter(g,q,i):
    # 24 sectors retain the original egg coordinates and the engraved gold.
    # Spin around each fragment's own pivot, translating ballistically.
    age=i-1054
    if not 0<=age<=61:return
    t=(age+.58)/30
    for j in range(24):
        row=j//6
        phi=2*pi*((j%6+.5)/6-.5-.076*row)
        h=(-.78,-.27,.27,.78)[row]
        y=np.clip(h+.34*sin(phi),-.948,.948)
        r=(1-y*y)**.5*(1-.145*y)
        pivot=V(.60*r*sin(phi),.79*y,.60*r*cos(phi))
        s=-1 if pivot[0]<0 else 1
        v=V(s*(3.4+2.1*abs(sin(phi))+.74*(j%4)),h*6.2+2.5*sin(j*7.1)+2.9,cos(phi)*3.1-1.3)
        c=q+pivot+v*t-up*9.81*t*t
        if c[1]<.19:
            hit=(v[1]+(v[1]**2+39.24*(q[1]+pivot[1]-.19))**.5)/19.62
            dt=t-hit
            c[1]=.19+max(0.,dt*(.31*(19.62*hit-v[1])-9.81*dt))
        turn=Z(s*(3.3+j%5)*t)@Y(t*(4.+j%3))@X(t*(j%7-3))
        k=1-e(age,35+j%11,61)
        if k>.01:g.geom('orb',c-turn@pivot*k,V(.60088,.78715,.60088)*k,'fffe66',150+j,turn)
    power=1-e(age,2,11)
    g.flash=.83*power*exp(-age*.23)
    g.lamps.append((q,8.,V(2.7,1.05,2.2)*power))
    glow(g,q,1.71,'fff3cc',power*1.19)
    # A pressure ring, fine gold spray and a few heavier, tumbling splinters.
    if age<14:
        fade=1-e(age,4,14)
        for j in range(60):
            a=j*pi/30
            d=V(cos(a),sin(a),.31*sin(2*a))
            b=q+d*(.54+(.31+.19*((j*.618)%1))*age)
            streak(g,b,d*(.28+.99*(j%7)/6),.092,'ffdf7d' if j%3 else 'ff9ee4',1.17*fade)
            if j%3==0:g.spark(b,.26,'fff1c5',.49*fade,1)
            if j%5==0:g.spark(b,.32+.067*age,'ffcb79',.44*fade,9,j*.47)
    for j in range(142):
        a=j*2.4
        v=V(cos(a),sin(a),.45*sin(j*3.6))*(3.22+1.31*(j%9))+V(.024,1.39,-.67)
        b=q+v*(t+.042)-up*(6.48*t*t)
        fade=1-e(age,12+j%17,42+j%18)
        if b[1]<.12 or fade<.02:continue
        if j%4==0:g.geom('splinter',b,V(.057,.108,.036)*fade,'ffc654',7,Y(a+5*t)@Z(a+7*t))
        else:g.spark(b,(.031+.013*(j%4))*fade,'ffe490' if j%3 else 'ffbbfb',1.44*fade)
        if age<10:streak(g,b,v*.054,.044,'ffe484',fade)


def tumbling(g,i,t,cam):
    # Follow the same attacking axis through every upward hit and the spike.
    p=H.red(t)
    weight=gate(i,589,605,634,644)
    h=e(i,603,632)
    fall=e(i,633,643)
    a=-.26+.68*h-.51*fall
    d=10.65-3.53*h+2.94*fall
    center=p+V(.52-.53*h,.45-.76*h-.56*fall,0)
    eye=V(d*sin(a),2.6-4.03*h+5.1*fall,d*cos(a))
    cam=tween(cam,look(center,*eye,43.,-.11+.24*h-.29*fall),weight)
    body_t=H.red(max(t-.028,8.02))
    velocity=p-body_t
    if np.linalg.norm(velocity)>.085:
        wake(g,p,velocity,.83,'ff993e',.62*weight)
    for j,at in enumerate([605,608,612,615,619,622,626,629,633]):
        if not at-2<=i<=at+3:continue
        r=H.crowd(t)[j]
        flight=r-H.crowd(t-.023)[j]
        if np.linalg.norm(flight)>.03:wake(g,r,flight,.48,'9ff6ff',.67)
        if i>=at:
            side=1 if r[0]>p[0] else -1
            cam=(cam[0]+V(.09*side,.075*(-1)**i,0)*exp((at-i)*.68),*cam[1:])
    if 634<=i<=640:
        for j in range(18):
            a=j*2.4
            q=p+V(cos(a)*1.12,.64+(j%6)*.48,sin(a)*.88)
            streak(g,q,V(-.4,-2.31,.42),.039,'ffaf7b',gate(i,633,636,639,641))
    return cam

# The dive clears a lane. Blow the front row aside so it cannot hide the rebound.
def landing_lane(t):
    group=H.original_group(t)
    w=gate(G.N,634,640,650,657)
    if w:
        for j,q in group.items():
            dx=q[0]+15.35
            if q[2]>1.2 and abs(dx)<3.8:
                side=-1 if dx<0 else 1
                q[0]+=side*(3.8-abs(dx))*w
                q[1]+=.59*w*(1-.8*abs(dx)/3.8)
    return group
if not hasattr(H,'original_group'):H.original_group=H.crowd
H.crowd=landing_lane


def strike(g,q,flight,h,n):
    power=(1.12 if n<4 else .84 if n<9 else .52 if n<17 else .31)
    decay=power*exp(-h*.64)
    q=q+V(0,.02,.61)
    glow(g,q,1.21,'72e9ff',1.18*decay)
    glow(g,q,.61,'fffafa',1.43*decay)
    if n<8:
        g.lamps.append((q,3.6,V(.12,.63,1.)*decay))
    for j in range(19 if n<9 else 9):
        a=j*2.4
        ray=V(cos(a),sin(a),.33*sin(j*3.1))
        direction=ray+flight*.49
        r=q+direction*(.23+.39*h+.11*(j%4))
        streak(g,r+direction*.59,direction*(.54+.24*(j%3)),.054,'fff6e3' if j%3==0 else '62e4ff',decay*1.64)
    if n<8:
        for j in range(14):
            a=j*2.4
            v=V(cos(a)*.53,.26+.097*(j%5),sin(a)*.46)
            point=q+V(0,.08-q[1],0)+v*(h+.6)-up*(.068*h*h)
            g.geom('splinter',point,V(.091,.155,.074)*power*(1-h/6),'aa6652',0,Z(a+h*.91))



def treasure(g,q,k,i,*beats,vel=None):
    # One physical object. The same shell carries its engraved gold pattern through the contest.
    N.relic(g,325/30 if 325<=i<=345 else G.T,q,k)
    if 298<i<965:
        i=min(i,325) if i<=345 else i
        B=Z(.36*sin(.084*i))@X(1.21+.2*cos(.11*i))
        def pt(a):return q+B@V(.81*k*cos(a),.81*k*sin(a),0.)
        for j in range(32):
            a=j*pi/16+.134*i
            if j%16<12:
                S.line(g,pt(a),pt(a+.202),.008+.009*(j%16)/12,'ffeb85',7,'log')
            if j%16==11:g.geom('gem',pt(a),V(.047,.098,.047),'fff6cf',7,B@Z(a))
    if vel is not None:
        for j in range(16):
            f=j/16
            r=q-vel*(.43+f*1.59)+V(.09*sin(3*j),.21*cos(5*j+i*.41),.18*sin(j))
            streak(g,r,vel*(.95-.49*f),.045*(1-f),'ffce43',1.34*(1-f))
    for beat in beats:
        h=i-beat
        if 0<=h<11:
            g.spark(q,.76+.16*h,'ffcb39',.61*exp(-h*.39),2)
            for j in range(14):
                a=j*2.4
                d=V(sin(a),cos(a),.23*cos(j))
                streak(g,q+d*(.47+.15*h),d*(.35+.23*sin(j)),.048,'fff3a5',1.78*(1-h/11)**2)
def relay(g,cam,i):
    if i<235 or 266<=i<313 or 376<=i<403 or 507<=i<515 or 778<=i<842 or 865<=i<951 or i>=978:return cam
    t=H.NOW_[0]
    r,b=H.red(t),H.blue(t)
    if i<266:
        treasure(g,g.actors[0]+V(-.06,1.69+.04*sin(.58*(i-156)),.02),.92,i)
        return cam
    if i<365:return take(g,i,t,cam)
    if 313<=i<558:
        # Blue keeps the prize on the roller. The counter breaks that grip.
        q=b+mix(V(-1.65,.32,.32),V(1.56,.41,1.04),e(i,324,351))+up*(.12*sin(.26*i)+1.53*sin(pi*e(i,324,351)))
        w=e(i,511,525)
        q=mix(q,r+V(-1.38,.31,.42),w)+V(-.84,1.62,1.52)*sin(pi*w)
        k=.87+.24*gate(i,313,326,455,473)+.2*gate(i,488,502,511,520)
        if b[1]<150 or w==1:
            treasure(g,q,k,i,429,525,vel=V(-.78,.41-.77*w,0) if 513<=i<=524 else (V(-.83,0,0) if i>=529 else None))

    elif i<778:
        red=g.actors[0]
        # The prize lags each abrupt reversal. Red covers it with its body
        # until the upward strike dislodges it, just before the final spike.
        v=e(i,565,584)
        q=red+mix(V(-1.38,.31,.42),V(-1.21,.78,.44),v)
        q+=up*(1.04*gate(i,578,584,584,595)+.12*sin(.26*i)*v)
        q+=V(-.24,.41,.08)*gate(i,603,610,628,634)
        q+=up*1.21*gate(i,633,641,641,651)
        if i>=644:
            anchor=W(-10.35,0,.51)
            s=e(i,644,655)
            q=mix(q,anchor+V(.57*(red[0]-anchor[0]),2.64+.13*sin(i*.42)+.35*gate(i,647,654,711,716),.9),s)
            q+=V(-.71,.45,0)*gate(i,699,703,703,711)+V(.58,.42,0)*gate(i,708,711,712,716)
            # Camera cranes with the stolen prize, then dives into the pile.
            eye,at,l,bank=cam
            pan=gate(i,709,728,754,776)
            cam=eye+V(.44,.19,1.04)*pan,at+V(.94,1.01,.06)*pan+up*.51*gate(i,646,651,710,723),l+3*pan+1.4*gate(i,646,653,712,720),bank
            fly=u(i,716,736)
            q=mix(q,steal(max(i,736))+V(1.31,.22,.53),fly)+up*(1.24*4*fly*(1-fly))
        vel=None
        if i<586:vel=V(-.85,-.5*v,0)
        if 716<i<736:vel=V(.52,.88-1.47*fly,0)
        treasure(g,q,.87-.08*gate(i,646,657,715,729),i,716,736,vel=vel)
    elif i<865:
        q=steal(i)+V(1.31,.22,.53)
        treasure(g,q,.87,i,849,vel=V(1.02,.19,0) if i>849 else None)
    else:
        b=H.blue(t)
        q=b+mix(V(-1.62,.39,-.77),V(-1.44,.56,.27),e(i,964,972))
        w=gate(i,950,952,962,967)
        eye,at,l,bank=cam
        cam=eye,at+V(-.77,.17,0)*w,l+4*w,bank
        treasure(g,q,.91,i,964,vel=V(.24,1.1-.19*(i-966),0) if i>=966 else None)
    return cam

def steal(i):
    # The original Blue (one actor, distinct from its smaller copies) closes
    # on Red when the attack starts. The blast carries it back to the ridge.
    base=W(-10.35,0,.51)
    q=base+V(3.18,3.51+.17*sin(i*.24),-.71)
    if i<842:
        return mix(H.blue(9.73),q,1-(1-u(i,702,736))**2)+V(0,.82,0)*gate(i,710,722,722,734)
    f=1-(1-u(i,847,864))**2
    return mix(q,H.blue(H.NOW_[0]),f)+up*3.65*sin(pi*f)

def first_rebound(g,cam,i,t):
    # The egg remains unclaimed until the two slimes bounce apart.
    r,b=H.red(t),H.blue(t)
    eye,at,l,bank=cam
    vel=None
    k=.92
    if i<128:
        f=u(i,111,127)
        q=W(-.21*f,2.12+2.01*(1-(1-f)**2),.02+.24*f)
        cam=eye,at+up*(1.02*e(i,111,125)),l+4*e(i,111,124),bank
    elif i<156:
        f=u(i,127,156)
        end=H.red(warp(source(156)))+V(-.05,1.69,.02)
        q=mix(W(-.21,4.13,.26),end,f)+up*(3.88*4*f*(1-f))
        vel=V(-.78,.96-2*f,0)
        # Follow the rebound left, then catch the falling egg over the crown.
        pull=e(i,138,152)
        center=mix((r*.55+q*.45),r+up*1.21,e(i,151,156))
        pad=1+.194*max(0.,q[1]-r[1]-2.22)
        approach=look(center,4.74*pad,.51*pad,5.07*pad,39.,.035)
        cam=tween((eye,at+up*1.2,l,bank),approach,pull)
    else:
        # One damped hop on the gold crown, followed by the punch windup.
        h=i-156
        hop=.39*4*u(h,0,8)*(1-u(h,0,8))
        kick=gate(i,166,171,173,179)
        q=r+V(-.05-.14*kick+.075*sin(.51*h),1.69+hop-.13*gate(h,-1,1,1,3)+.04*sin(.58*h),.02)
        if i<177:
            w=e(i,155,174)
            cam=tween(look(r+up*1.21,4.74,.51,5.07,39.,.035),
                      (eye+V(1.29,.29,1.29),at+up*.76,l+12.,bank),w)
        elif i<199 or 214<=i<223:
            # Close shot of Blue taking the punches. The prize is still on Red.
            return cam
        elif i<214:
            cam=eye,at+V(0,.69,0),l+8,bank
        elif i<230:
            cam=eye,at+V(.56,.49,0),l-3,bank
        elif i>=230:cam=eye,at+V(-1.2,.40,0),l+5,bank
    treasure(g,q,k,i,156,vel=vel)
    return cam

def robber(i,t):
    # Blue crosses the gap while the original world clock is frozen.
    red=H.red(t)
    home=H.blue(t)
    w=gate(i,334,345,358,365)
    near=red+V(2.6+.49*e(i,350,358),.26+.31*e(i,343,356),.83)
    return mix(home,near,w)+V(0,1.18,1.37)*sin(pi*w)

def stopped_scene(t,i):
    if not 334<=i<=364:return H.stage(t)
    # Preserve the team's clock, rig and guardian. Override only the moving
    # caster; the original time-stop still drives all of Red's pose channels.
    actor=H.actor
    def cast(g,h,who,p,*args,**kw):
        if who!=1:return actor(g,h,who,p,*args,**kw)
        k=gate(i,334,345,358,365)
        if k<.001:return actor(g,h,who,p,*args,**kw)
        return actor(g,h,1,robber(i,t),-.95+.42*k,.11-.23*k,.16*sin(i*.44),
                     (0,.88,.13,.38*e(i,346,354)),squash=1-.13*gate(i,337,342,342,346),axis=up,hands=False)
    H.actor=cast
    try:return H.stage(t)
    finally:H.actor=actor

def take(g,i,t,cam):
    r=H.red(t)
    b=robber(i,t)
    # Keep the artifact and its own orbital particles still until Blue touches it.
    start=r+V(-.06,1.69,.02)
    f=e(i,345,356)
    end=b+mix(V(0.,1.66,0.),V(1.56,.41+.12*sin(.26*i),1.04),e(i,357,365))
    q=mix(start,end,f)+V(0,0.71,.32)*sin(pi*f)
    if i<325:q+=up*.045*sin(.58*(i-156))*(1-e(i,313,325))
    k=.92+.19*e(i,357,365)
    treasure(g,q,k,i,356,vel=V(.61,.55-1.1*f,0) if 347<=i<355 else None)
    if 335<=i<=344 or 359<=i<=364:
        wake(g,b,V(-1.4 if i<350 else 1.34,.17,0),.82,'5ccaff',gate(i,334,337,341,345)+gate(i,358,360,362,365))
    if 340<=i<=357:
        # A thin stream of blue magic wraps around the shell before it moves.
        m=gate(i,340,345,352,357)
        tip=b+V(-.6,.51,.45)
        for j in range(24):
            v=j/23
            c=mix(tip,q,v*m)+V(0,.51*sin(pi*v*m),.52*sin(pi*v*m))
            g.spark(c,.073+.017*sin(i+j),'65eeff',m*(1.33+.35*cos(j*.4-i)))
        for j in range(14):
            a=j*.453+i*.51
            c=q+V(.64*cos(a),.17*sin(2*a),.64*sin(a))
            streak(g,c,V(-.31*sin(a),.035,.31*cos(a)),.044,'7ff8ff',1.32*m)
    if 333<=i<365:
        # Drift from the clock to a two-shot. Never cut away in mid transfer.
        F.LOOK['dof']=.05
        v=gate(i,333,344,358,365)
        pan=e(i,342,358)
        aim=r+V(1.16+.66*pan,1.18+.27*pan,.4)
        close=look(aim,1.38-2.11*pan,.42,7.82-.51*pan,38,-.03+.07*pan)
        if i>=359:return tween(cam if i>=361 else H.camera(16.),close,v)
        if i>=344:return close
        return tween(cam,close,v)
    return cam
