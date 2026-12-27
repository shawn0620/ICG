"""Articulated ivory general. The origin is the ground between the feet.

Pass shape names starting with general_ to geometry() in the scene loader.
The wheel spins independently of the head and the blade follows the forearm.
"""
from math import pi, sin, cos, sqrt
import numpy as np
import slime as s

V, X, Y, Z, I = s.V, s.X, s.Y, s.Z, s.I
unit, smooth, lerp = s.unit, s.smooth, s.blend
ivory, skin, shadow, pearl = 'dadde6', 'c9cedc', '8287a7', 'fcf7e9'
black, cloth, hem, belt = '090715', '15142a', '2b2945', '504962'
steel, bronze, gold = '52516d', '864215', 'e5a440'

# Sections are height, two radii and a forward offset.
# Stations at the knee, elbow, wrist and collar deliberately overlap.
_profiles = {
 'body': [(-.15,.24,.19,0),(0,.386,.241,0),(.18,.399,.233,0),(.31,.41,.238,0),
          (.54,.505,.275,-.018),(.714,.593,.298,-.02),(.91,.65,.286,-.026),
          (1.02,.613,.229,-.047),(1.13,.43,.204,-.083),(1.26,.235,.184,-.046),(1.32,.09,.079,0)],
 'skull':[(-.345,.067,.09,.109),(-.31,.134,.135,.085),(-.227,.17,.19,.052),
          (-.164,.188,.205,.012),(-.077,.212,.219,-.001),(.03,.224,.23,-.009),
          (.133,.242,.253,-.031),(.219,.23,.241,-.061),(.308,.187,.188,-.094),
          (.383,.127,.152,-.126),(.446,.056,.096,-.164),(.50,.005,.009,-.212)],
 'skirt':[(.982,.782,.52,.04),(1.013,.798,.534,.04),(1.211,.795,.528,.032),
          (1.61,.694,.45,0),(2.02,.604,.347,0),(2.347,.502,.305,.012),
          (2.525,.417,.24,.01),(2.563,.345,.23,.006)],
 'calf':[(0,.079,.081,0),(.09,.102,.108,.0),(.27,.109,.112,-.024),
         (.475,.145,.14,-.049),(.638,.185,.18,-.075),(.799,.192,.2,-.089),
         (.938,.155,.146,-.031),(1,.108,.117,.006),(1.055,.042,.048,.01)],
 'arm': [(-.065,.031,.03,0),(.024,.122,.136,0),(.18,.156,.167,0),(.447,.193,.198,0),
         (.644,.212,.205,0),(.87,.187,.2,0),(1,.148,.156,0),(1.06,.06,.06,0)],
 'armlet':[(0,.105,.105,0),(.135,.114,.118,0),(.35,.144,.149,0),(.596,.187,.186,0),
           (.72,.189,.193,0),(.89,.159,.165,0),(1,.108,.12,0)],
 'wrap':[(-.012,.12,.125,0),(.05,.133,.137,0),(.21,.147,.158,0),(.483,.182,.182,0),
         (.656,.202,.207,0),(.68,.187,.184,0)],
 'quill':[(0,.026,.023,0),( .151,.74,.71,.031),(.395,1,1,.097),
          (.675,.726,.703,.19),(.839,.44,.46,.31),(1,.002,.003,.44)],
 'sash':[(0,.062,.036,0),(.118,.158,.057,.039),(.319,.139,.042,.099),
         (.564,.141,.056,.186),(.715,.186,.057,.226),(.938,.221,.058,.241),(1,.222,.058,.255)],
 'blade':[(0,.046,.029,0),(.061,.076,.034,0),(.17,.079,.035,0),
          (.762,.061,.026,.007),(.901,.04,.017,.015),(1,.001,.001,.027)],
}


def geometry(name):
    """Return one indexed mesh in the renderer's position/normal layout."""
    kind=name.removeprefix('general_')
    if kind=='hoop':
        a,b=np.meshgrid(np.arange(64)*pi/32,np.arange(13)*pi/6)
        pos=np.stack((np.cos(a)*(1+.065*np.cos(b)),.065*np.sin(b),np.sin(a)*(1+.065*np.cos(b))),-1)
        norm=np.stack((np.cos(a)*np.cos(b),np.sin(b),np.sin(a)*np.cos(b)),-1)
    else:
        sec=_profiles[kind]
        n={'body':48,'skirt':168,'sash':64,'skull':64,'blade':4,'quill':12}.get(kind,28)
        a,j=np.meshgrid(np.arange(n)*2*pi/n,np.arange(len(sec)))
        y,rx,rz,z0=np.array(sec).T[:,j]
        x,z=rx*np.cos(a),rz*np.sin(a)
        if kind=='skirt':
            u=(2.563-y)/1.58
            phase=16*a+.96*u+.321*np.sin(6*a)
            fold=(np.cos(phase)-.3*np.cos(2*phase))*(.038+.037*u)
            x*=1+fold
            z*=1+1.35*fold
            y-=u**4*(.052*np.cos(a)+.043*np.sin(5*a+1.)+.016*np.cos(2*phase))
        if kind=='sash':
            x-=.46*y*y-.085*np.sin(7*y)
            z+=.019*np.cos(3*pi*np.cos(a)+1.74*y)
            y-=.074*np.sin(5*np.cos(a))*y**4
        if kind=='skull':
            ridge=.009*np.sin(18*a+1.35*y)*np.maximum(0,np.sin(a))*(y>.01)
            z+=ridge
        if kind=='quill':
            x+=.13*y*y
        pos=np.stack((x,y,z+z0),-1)
        norm=np.cross(np.gradient(pos,axis=0),np.roll(pos,-1,axis=1)-np.roll(pos,1,axis=1))
        norm/=np.maximum(np.linalg.norm(norm,axis=2,keepdims=True),1e-9)
    m,n=pos.shape[:2]
    rows=np.arange(m-1)[:,None]*n
    i=rows+np.arange(n)
    j=rows+(np.arange(n)+1)%n
    idx=np.stack((i,i+n,j,j,i+n,j+n),-1)
    return np.dstack((pos,norm)).astype('f'),idx.astype('i')


def _hoop(r,p,radius,c=black,R=I,weight=1.,k=3):
    rx,rz=radius if isinstance(radius,tuple) else (radius,radius)
    r.add(p,(rx,rx*weight,rz),c,k,R,'general_hoop')


def _bar(r,a,b,w,z,c,k=0,shape='orb',length=1.1):
    a,b=V(*a),V(*b)
    d=b-a
    anchor=a if shape=='general_quill' else (a+b)/2
    r.add(anchor,(w,length*np.linalg.norm(d)*(1 if shape=='general_quill' else .5),z),c,k,s.fit(d),shape)


def _wheel(r,angle):
    # Slender raised beads on the two rims frame the eight collared handles.
    wheel=r.joint((0,0,0),X(-.287)@Y(angle))
    _hoop(wheel,(0,0,0),.538,bronze,weight=1.42)
    _hoop(wheel,(0,.032,0),.543,gold,weight=.39)
    _hoop(wheel,(0,-.028,0),.548,gold,weight=.48)
    wheel.add((0,0,0),(.108,.087,.108),bronze,3)
    wheel.add((0,-.025,0),(.085,.081,.085),gold,3)
    _hoop(wheel,(0,0,0),.132,gold)
    for j in range(8):
        spoke=wheel.joint((0,0,0),Y(j*pi/4)@Z(-pi/2))
        spoke.add((0,.348,0),(.027,.321,.027),bronze,3,m='log')
        spoke.add((0,.315,0),(.036,.198,.034),gold,3,m='gem')
        for y,w in ((.119,.044),(.49,.043),(.585,.048)):
            spoke.add((0,y,0),(w,.022,w),gold,3,m='gem')
        spoke.add((0,.658,0),.083,gold,3)
        _hoop(spoke,(0,.658,0),.082,bronze,weight=.81)


def _head(head,t,hurt):
    head.add((0,0,0),1,skin,0,m='general_skull')
    # Narrow, recessed mouth follows the arc of the jaw on both sides.
    head.add((0,-.168,.214),(.153,.084,.042),black,0)
    for i in range(-6,7):
        u=i/6
        x=.133*u
        y=-.177+.035*u*u
        z=.258-.028*u*u
        for sign in (-1,1):
            head.add((x,y+sign*(.024+.005*hurt),z),(.0109,.028-.007*abs(u),.009),pearl,0,Y(.37*u),'gem')
    head.add((0,-.273,.198),(.102,.055,.048),ivory,0)
    for d in (-1,1):
        _bar(head,(.043*d,-.263,.185),(.164*d,-.112,.157),.046,.038,ivory)
        _bar(head,(.175*d,-.105,.145),(.021*d,-.06,.219),.042,.038,shadow)
        _bar(head,(.037*d,-.087,.226),(.017*d,.028,.217),.018,.027,ivory)
        for j in range(5):
            _bar(head,(d*(.011+.015*j),-.012,.224),(.044*d*(j+1),.262-.018*j,.17-.039*j),
                 .013+.004*j,.017,ivory if j%2==0 else skin,shape='gem')
            a=V(d*(.021+.014*j),-.039,.232-.002*j)
            b=V(d*(.033+.027*j),.103-.009*j,.235-.009*j)
            _bar(head,a,b,.005,.008,shadow,shape='gem')
        # Two bone spars sprout from each eye. Separate vanes leave fine slots.
        for high in (False,True):
            lift=(.046+.017*cos(5*t))*(1 if high else -1)
            wing=head.joint((d*.082,.042 if high else -.051,.144),Y(d*.232)@Z(d*lift))
            end=.828 if high else .914
            h=.216 if high else .047
            spine=[]
            for i in range(7):
                u=i/6
                y=h*u+(.032 if high else -.052)*sin(pi*u)+.023*sin(2*pi*u)
                spine.append(V(d*end*u,y,-.048*u))
            for j,(a,b) in enumerate(zip(spine,spine[1:])):
                _bar(wing,a,b,.048-.004*j,.069-.005*j,skin,shape='orb',length=1.62)
            for i in range(11):
                u=.125+.875*i/10
                y=h*u+(.032 if high else -.052)*sin(pi*u)+.023*sin(2*pi*u)
                a=V(d*end*u,y-.013,-.057*u)
                b=a+V(d*(.046+.089*u),(.086+.221*u**2 if high else .075+.062*sin(pi*u)),-.042)
                _bar(wing,a,b,.034+.006*u,.042,ivory if i%2 else skin,shape='general_quill',length=1.)
                _bar(wing,a+V(.008*d,.023,.051),b+V(0,-.029,.031),.008,.006,pearl,shape='gem',length=.869)
                _bar(wing,a+V(-.003*d,.031,.038),b+V(-.016*d,-.025,.024),.009,.007,shadow,shape='gem',length=.94)
            _bar(wing,(-.046*d,-.015,.004),(.26*d,.068 if high else -.004,.067),.066,.061,ivory)
    # The rear crest streams behind the shoulders in three long curling locks.
    for strand in (-1,0,1):
        path=[]
        for i in range(13):
            u=i/12
            path.append(V(.06*strand+.42*sin(3.4*u+t*2+.4*strand)*u+.15*strand*u,
                          .223+.359*sin(u*4.45)-1.51*u*u+.112*strand*u,
                          -.125-1.23*u+.07*cos(6*u+t*3)*u))
        for i,(a,b) in enumerate(zip(path,path[1:])):
            w=(.091 if not strand else .054)*(1-.94*(i/12)**1.43)
            _bar(head,a,b,w,w*.79,skin if strand else ivory,shape='gem',length=1.52)


def _torso(r):
    r.add((0,0,0),1,skin,0,m='general_body')
    r.add((0,1.139,-.004),(.236,.284,.199),skin,0)
    for d in (-1,1):
        _bar(r,(.117*d,1.211,-.071),(.68*d,.907,-.099),.165,.197,skin,0)
        _bar(r,(.061*d,.944,.289),(.178*d,1.207,.093),.069,.061,ivory)
        r.add((d*.318,.818,.202),(.322,.204,.162),ivory,0,Z(d*.13)@Y(.183*d))
        r.add((d*.244,.924,.174),(.27,.113,.134),skin,0,Z(.193*d))
        for i in range(3):
            v=.528-.163*i
            r.add((d*(.137-.012*i),v,.227),(.143-.013*i,.105,.067),skin if i==2 else ivory,0,Z(.14*d))
            _bar(r,(d*(.246-.013*i),v-.104,.177),(d*(.47-.038*i),v+.086,.09),.065,.079,skin)
        _bar(r,(.336*d,.27,-.081),(.517*d,.91,-.08),.148,.238,skin)
        _bar(r,(.064*d,.262,-.216),(.22*d,1.034,-.247),.138,.094,skin)
        for i in range(5):
            u=i/4
            a=V(d*.296*u,.925+.111*u*u,.384-.05*u)
            b=V(d*(.296*u+.085),.925+.111*(u+.25)**2,.385-.064*u)
            _bar(r,a,b,.021,.025,black,3,shape='gem',length=1.56)
            if i in (1,3):
                r.add(a,(.043,.042,.036),steel,3,m='gem')
                _bar(r,a,a+V(.07*d,-.145,.02),.05,.026,black,3,'thorn',1.05)
                _bar(r,a+V(.05*d,-.093,.025),a+V(.121*d,-.151,.025),.028,.026,black,3,'thorn')
    r.add((0,.923,.39),(.061,.064,.043),black,3)
    _bar(r,(0,.921,.39),(0,.722,.385),.069,.042,black,3,'shard')


def _legs(r,t,stride,flow):
    step=sin(stride)
    for d in (-1,1):
        f=d*step
        lift=max(0.,d*sin(stride*2))*.113
        toe_roll=.192*max(0.,-f)
        # As the heel lifts, roll on the metatarsal instead of sinking the toes.
        heel=V(.358*d,.156+lift+.348*sin(toe_roll),.421*f)
        knee=V(.376*d,1.107+.049*lift,.156*f+.043)
        foot=r.joint(heel,Y(d*.142)@X(toe_roll))
        foot.add((0,-.038,.097),(.171,.108,.267),skin,0,X(.185))
        foot.add((0,.029,.04),(.129,.139,.132),skin,0)
        for j in range(5):
            x=d*(.063*j-.113)
            z=.411-.024*j
            w=.047-.004*j
            foot.add((x,-.09,z-.053),(w,.055,.115-.01*j),ivory,0,Y(d*(j-2)*.057),'gem')
            foot.add((x,-.051,z-.003),(w*.68,.011,w*.818),pearl,0,X(.27),'gem')
            _bar(foot,(x*.641,.023,.066),(x,-.054,z-.088),.024-.002*j,.022,ivory,shape='gem')
        shaft=knee-heel
        leg=r.joint(heel,s.fit(shaft))
        leg.add((0,0,0),(1,np.linalg.norm(shaft),1),skin,0,m='general_calf')
        _hoop(leg,(0,.096,0),.137,black,weight=2.17)
        _bar(leg,(0,.19,.075),(.035*d,.94,.116),.061,.072,ivory)
        _bar(leg,(.072*d,.38,-.07),(.126*d,.929,-.078),.091,.109,skin)
        # The thighs stay beneath the opaque pleated garment.
        _bar(r,knee,(.235*d,2.239,0),.152,.139,cloth)
    skirt=r.joint((0,2.468,0),X(-.039*step)@Z(.024*step))
    skirt.add((0,-2.468,0),(1,1,1+.114*abs(step)),cloth,0,m='general_skirt')
    for j in range(4):
        _hoop(r,(0,2.4+.055*j,0),(.465-.008*j,.322-.004*j),belt if j!=2 else hem,
              Z(.047*sin(j*2.6)),weight=1.39,k=0)
    r.add((0,2.501,.318),(.223,.128,.059),black,3,m='gem')
    for j in (-1,0,1):
        r.add((.079*j,2.435,.379),(.112,.139,.078),belt,0,Z(-.541+.126*j),'gem')
    sash=r.joint((.021,2.41,.414),X(.14+.095*flow)@Z(pi+.066*sin(4*t)))
    sash.add((0,0,0),(.962,.913,1),belt,0,m='general_sash')
    sash.add((-.013,0,-.065),(.453,.735,.54),hem,0,Y(.242)@Z(-.46),'general_sash')


def _digits(palm,d,opening):
    palm.add((0,.107,0),(.137,.167,.075),skin,0)
    for j in range(4):
        x=(1.5-j)*.065*d
        spread=(j-1.5)*.187*d*opening
        palm.add((x,.187,-.021),(.043,.071,.061),ivory,0,m='gem')
        _bar(palm,(x*.54,.03,-.043),(x,.189,-.049),.018,.02,ivory,shape='gem')
        knuckle=palm.joint((x,.176,0),Z(spread)@X((1-opening)*1.13+.064))
        for k,length in enumerate((.109,.082,.066)):
            h=length*(1.01-.095*abs(j-1)-.091*(j==3))
            w=.04-.004*k
            knuckle.add((0,h*.512,0),(w,h*.769,w),skin,0,m='gem')
            if k==2:knuckle.add((0,h*.571,-w*.881),(.021,h*.347,.007),pearl,0,m='gem')
            knuckle=knuckle.joint((0,h,0),X((1-opening)*1.29+.03))
    thumb=palm.joint((.087*d,.067,.04),Z(-1.02*d)@X(.62))
    thumb.add((0,.043,0),(.061,.091,.059),ivory,0,m='gem')
    thumb=thumb.joint((0,.087,0),Z(.54*d)@X(.59*(1-opening)))
    thumb.add((0,.045,0),(.045,.073,.047),skin,0,m='gem')
    thumb=thumb.joint((0,.096,0),Z((1-opening)*d*1.89)@X(.31))
    thumb.add((0,.034,0),(.039,.058,.041),ivory,0,m='gem')


def _swing(f):
    # Directions of the upper arm and forearm during a diagonal overhead cut.
    keys=[(0.,(-.39,-.88,.232),(.559,-.758,.428)),
          (.18,(-.98,-.24,.01),(-.56,.33,.53)),
          (.38,(-.872,.49,-.19),(.196,.902,-.34)),
          (.49,(-.73,.41,.712),(-.1,.87,.75)),
          (.558,(-.23,.151,.89),(.121,.18,1)),
          (.71,(.28,-.45,.866),(.534,-.63,.62)),
          (.837,(.26,-.723,.631),(.82,-.52,.293)),
          (1.,(-.39,-.88,.232),(.559,-.758,.428))]
    for (t,a,b),(t1,c,d) in zip(keys,keys[1:]):
        if f<=t1:
            u=(f-t)/(t1-t)
            if t<.38 or t>.71:u=smooth(0,1,u)
            return unit(lerp(V(*a),V(*c),u)),unit(lerp(V(*b),V(*d),u))
    return V(0,-1,0),V(0,-1,0)


def _frame(y,guide):
    x=unit(np.cross(y,guide))
    return np.column_stack((x,y,np.cross(x,y)))


def _arm(r,d,step,slash,guard):
    blade=d<0
    shoulder=V(.662*d,.896,-.006)
    if blade:
        upper,lower=_swing(slash)
        walk=.362*step*(1-s.window(slash,0,.22,.83,1.))
        upper=X(-walk)@upper
        lower=X(-walk)@lower
    else:
        motion=guard+.26*s.window(slash,.23,.38,.48,.64)
        upper=unit(lerp(X(.355*step)@V(.371,-.904,-.119),V(.287,-.22,.923),motion))
        lower=unit(lerp(X(.29*step)@V(-.13,-.912,.383),V(-.266,.356,.909),motion))
    elbow=shoulder+upper*.827
    wrist=elbow+lower*.773
    arm=r.joint(elbow,_frame(-upper,V(-.07,.39,1.)))
    arm.add((0,0,0),(1,.827,1),skin,0,m='general_arm')
    arm.add((0,.439,.098),(.151,.307,.131),ivory,0,X(-.072))
    arm.add((.04*d,.385,-.086),(.161,.286,.142),skin,0)
    arm.add((0,.718,0),(.263,.299,.269),ivory,0,Z(d*.205))
    _bar(r,shoulder+V(-d*.219,.063,-.084),shoulder+.25*upper,.186,.212,skin)
    r.add(elbow,(.158,.146,.143),skin,0)
    # The reference vector remains transverse as the blade sweeps through +Z.
    fore=r.joint(wrist,_frame(-lower,V(-.99,.2,.1)))
    fore.add((0,0,0),(1,.773,1),skin,0,m='general_armlet')
    _bar(fore,(.027,.198,.102),(.067,.681,.079),.082,.074,ivory)
    _hoop(fore,(0,.041,0),.14,black,weight=2.13)
    _hoop(fore,(0,.082,0),.143,steel,weight=1.21)
    if blade:
        fore.add((0,0,0),(1,.773,1),hem,0,m='general_wrap')
        for j in range(11):
            y=.057+.043*j
            radius=.124+.076*smooth(-.05,.464,y)
            _hoop(fore,(0,y,0),radius,steel if j%3 else belt,X(.094*sin(j*2.4))@Z(.084*cos(3*j)),1.38,0)
        _digits(fore.joint((0,-.01,0),X(pi)@Y(-1.41)),d,0.)
        sword=fore.joint((0,.118,.151),X(pi))
        sword.add((0,.058,0),(.102,.158,.054),black,3,m='gem')
        sword.add((0,.159,0),(.141,.034,.062),steel,3,m='gem')
        sword.add((0,.132,0),(1.15,1.535,1),steel,3,m='general_blade')
        _bar(sword,(-.087,.234,0),(-.067,1.28,.008),.008,.012,ivory,3,'gem',1.014)
        _bar(sword,(-.067,1.28,.008),(0,1.667,.027),.007,.009,ivory,3,'gem',1.024)
        return sword.world(V(0,1.667,.027))
    palm=r.joint(wrist,X(-pi*.67*(1-guard)-.08)@Y(-.95*(1-guard))@Z(-.067))
    _digits(palm,d,guard)
    return palm.world(V(0,.139,.077))


def draw(g,t,root,*,yaw=0.,scale=1.,stride=0.,slash=0.,guard=0.,turn=0.,hurt=0.):
    """Return world anchors. hand tracks the left palm, tip the right blade."""
    if scale<=0:
        return {name:V(*root) for name in ('face','wheel','tip','hand')}
    slash,guard,hurt=(min(1.,max(0.,a)) for a in (slash,guard,hurt))
    model=s.Rig(g,V(*root),Y(yaw)*scale)
    step=sin(stride)
    breathe=.013*sin(t*3.7)
    wind=s.window(slash,0,.38,.5,.68)
    hit=s.window(slash,.43,.724,.831,1.)
    _legs(model,t,stride,hit+guard)
    trunk=model.joint((0,2.46-.048*abs(step)+breathe,0),
                       Y(-.129*step-.386*wind+.52*hit-.18*guard)@
                       X(.065-.128*wind+.236*hit-.409*hurt)@Z(.079*hit-.108*hurt))
    _torso(trunk)
    tip=_arm(trunk,-1,step,slash,guard)
    hand=_arm(trunk,1,step,slash,guard)
    head=trunk.joint((0,1.412,.068),Y(.313*wind-.416*hit+.122*guard)@X(-.051-.102*hit-.213*hurt))
    _head(head,t,hurt)
    crown=model.joint((.075*hurt,4.745-.046*abs(step)+breathe-.131*hit-.117*hurt,
                       .055+.23*hit-.376*hurt),Z(-.091*hurt))
    _wheel(crown,turn)
    return dict(tip=tip,hand=hand,wheel=crown.p,face=head.world(V(0,0,.221)))
