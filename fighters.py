"""Waist-rooted, right handed rigs. Positive local Z is the attack direction."""
from math import pi, sin, cos, sqrt
import numpy as np
import slime as s

V, O, I, X, Y, Z = s.V, s.O, s.I, s.X, s.Y, s.Z
unit, mix, smooth = s.unit, s.blend, s.smooth
UP, FRONT, RIGHT = V(0,1,0), V(0,0,1), V(1,0,0)
INK='100f1e'
CREAM='fff4e0'
WHITE='ebeef6'
SHADE='c4c4d6'
SKIN=('edb199','ffcfb5')
FLESH=('b37265','db9081')
TOP=('f4e9d9','101222')
HEM=('352133','242435')

# Head-local coordinates are interpolated on the actual curved head. Eyelids,
# pupils, ink and expression travel with the model through arbitrary rotations.
FACE=r"""
float chibiEdge(float x,float w){
    float aa=max(fwidth(x)*.64,.0014);
    return 1.-smoothstep(w-aa,w+aa,abs(x));
}
float chibiLine(vec2 p,vec2 a,vec2 b,float w){
    vec2 d=b-a;
    return chibiEdge(length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.)),w);
}
vec3 chibiPaint(vec2 p,vec3 skin,bool white,vec4 pose){
    vec2 b=vec2(abs(p.x),p.y);
    vec3 ink=white?vec3(.027,.034,.081):vec3(.016,.004,.022);
    float blush=length((b-vec2(.54,-.329))*vec2(.59,1.));
    vec3 h=mix(skin,skin*vec3(1.,.63,.64),.32*(1.-smoothstep(.0,.164,blush)));
    float smile=pose.y;
    float angry=pose.z;
    float flinch=min(pose.w,1.);
    if(!white && pose.w>1.5){
        // Scorch and cuts in head space are exclusive to the last shot.
        float soot=smoothstep(-.21,.54,p.x+.29*p.y+.055*sin(38.*p.y));
        h*=mix(vec3(.89,.66,.58),vec3(.328,.18,.24),soot);
        float bruise=chibiLine(p,vec2(-.51,.358),vec2(-.403,-.345),.034);
        bruise=max(bruise,chibiLine(p,vec2(-.41,-.319),vec2(-.44,-.524),.016));
        bruise=max(bruise,chibiLine(p,vec2(-.108,-.612),vec2(-.156,-.903),.032));
        for(int i=0;i<6;i++){
            vec2 a=vec2(-.48+.039*float(i),-.526+.078*sin(32.*float(i)));
            bruise=max(bruise,chibiLine(p,a,a+vec2(.063,.072),.007));
        }
        h=mix(h,vec3(.176,.016,.026),bruise);
    }
    float u=(b.x-.428)/.286;
    float arch=sqrt(max(0.,1.-u*u));
    float lift=white?.052:.038;
    float tilt=(.033+.032*angry)*u;
    float base=-.128+tilt;
    float open=(1.-pose.x)*(1.-.21*flinch);
    float top=base+(.146+lift-.016*angry)*arch*open-.051*(1.-open)*arch;
    float bottom=base-(.107+lift)*arch*open-.051*(1.-open)*arch;
    float brow=.113+.054*u+.039*arch+.067*smile-.041*angry;
    float eyebrow=chibiEdge(p.y-brow,.007+.021*arch)*chibiEdge(u,1.08);
    h=mix(h,white?vec3(.271,.297,.434):ink,eyebrow);
    float edge=chibiEdge(u,1.);
    float aa=max(.002,fwidth(p.y));
    float sclera=smoothstep(bottom-aa,bottom+aa,p.y)*(1.-smoothstep(top-aa,top+aa,p.y))*edge;
    vec3 eye=mix(vec3(.619,.629,.78),vec3(1.,.985,1.),smoothstep(.0,.081,top-p.y));
    vec2 off=(b-vec2(.399,-.11+.038*flinch))/vec2(.127,.166);
    float rad=length(off);
    vec3 tint=white?vec3(.036,.709,1.33):vec3(1.28,.073,.101);
    float ray=.51+.49*cos(atan(off.y,off.x)*23.+rad*3.7);
    float glint=chibiEdge(rad-.651,.095)*(.36+.64*ray);
    vec3 gem=tint*(.38+.5*(1.-smoothstep(-.51,.67,off.y))+.35*glint);
    gem+=mix(vec3(.86,.018,.015),vec3(.076,.79,.98),float(white))*chibiEdge(rad-.832,.077);
    gem=mix(gem,ink,.95*chibiEdge(rad,.379));
    gem=mix(gem,ink,smoothstep(.881,.996,rad));
    gem+=vec3(1.39,1.42,1.55)*chibiEdge(length(off-vec2(-.32*sign(p.x),.385)),.205);
    gem+=vec3(.79,.85,.99)*chibiEdge(length(off-vec2(.37*sign(p.x),-.457)),.094);
    eye=mix(eye,gem,chibiEdge(rad,.996));
    h=mix(h,eye,sclera*min(1.,open*4.));
    h=mix(h,ink,chibiEdge(p.y-bottom,.009)*edge*.71);
    h=mix(h,ink,chibiEdge(p.y-top,.013+.014*arch+.007*u)*edge);
    h=mix(h,ink,chibiLine(b,vec2(.679,-.082+.074*open),vec2(.759,-.049+.06*open),.011));
    if(!white){
        float mask=chibiLine(b,vec2(.068,.282),vec2(.0,.215),.027);
        mask=max(mask,chibiLine(b,vec2(.087,.309),vec2(.06,.385),.022));
        mask=max(mask,chibiLine(b,vec2(.0,.213),vec2(.0,.322),.017));
        mask=max(mask,chibiLine(b,vec2(.422,-.345),vec2(.748,-.209),.026));
        mask=max(mask,chibiLine(b,vec2(.609,-.42),vec2(.872,-.314),.03));
        mask=max(mask,chibiLine(b,vec2(.809,-.393),vec2(.642,-.587),.025));
        mask=max(mask,chibiLine(b,vec2(.735,.103),vec2(.886,.191),.027));
        mask=max(mask,chibiLine(b,vec2(.071,-.726),vec2(.028,-.849),.025));
        mask=max(mask,chibiLine(b,vec2(.0,-.305),vec2(.089,-.325),.023));
        h=mix(h,ink,mask);
    }
    float width=.145+.081*smile;
    float w=b.x/width;
    float lip=-.541+(.011+.074*smile-.049*flinch)*w*w+.062*smile*p.x;
    float aperture=(.074*smile+.136*flinch)*max(0.,1.-w*w);
    float teeth=smoothstep(.09,.55,smile)*chibiEdge(p.y-lip+.022,.023);
    if(!white && pose.w>1.5)teeth=chibiEdge(p.y-lip+.026,.029);
    vec3 mouth=mix(vec3(.164,.028,.041),vec3(.972,.922,.863),teeth);
    float area=smoothstep(lip-aperture-aa,lip-aperture+aa,p.y)*(1.-smoothstep(lip-aa,lip+aa,p.y));
    h=mix(h,mouth,area*chibiEdge(w,1.));
    h=mix(h,ink,max(chibiEdge(p.y-lip,.012),chibiEdge(p.y-lip+aperture,.011))*chibiEdge(w,1.));
    return h;
}
"""
SURFACE=r"""
    if(k>=145 && k<=151){
        float sunlit=smoothstep(.015,.133,dot(n,normalize(vec3(-.51,.827,.573))));
        float lightMask=.48+.52*sh;
        float edgeRim=pow(1.-abs(dot(n,v)),3.6);
        vec3 lightTint=mix(vec3(.673,.56,.623),vec3(1.01,.997,1.),sunlit*lightMask);
        if(k==145||k==146||k==147){
            h=C*mix(lightTint,vec3(.862,.807,.828),.32)+vec3(.014,.018,.012)*edgeRim;
            if(k!=147 && q.z>.13)h=chibiPaint(q.xy,h,k==146,mood[k-145]);
        }
        if(k==148||k==149){
            bool icy=k==148;
            vec3 side=icy?vec3(.632,.716,.891):vec3(.52,.411,.724);
            h=C*mix(side,vec3(1.),sunlit*(.39+.61*sh))*(icy?.86:1.);
            float slice=smoothstep(.012,.11,abs(q.x-.14*q.y));
            h+=vec3(.087,.086,.107)*(1.-slice)*smoothstep(.145,.62,q.y);
            h+=edgeRim*(icy?vec3(.174,.213,.255):vec3(.127,.086,.152));
        }
        if(k==150){
            h=C*mix(vec3(.48,.451,.586),vec3(1.,.98,.968),(.12+.88*sunlit)*lightMask);
            h+=vec3(.041,.043,.069)*edgeRim;
        }
        if(k==151){
            h=C*(.8+.18*sunlit);
            if(C.r>.38){
                // Pigment sits on the skin of the shoulder, even in profile.
                float ring=chibiEdge(length(q.yz)-.565,.134);
                float tail=chibiEdge(abs(q.z)-.249,.087)*step(q.y,-.445);
                float mark=max(ring,tail)*smoothstep(.33,.51,abs(q.x));
                // Small changes in the material's red channel select different
                // ink patterns on shoulder, upper arm and forearm respectively.
                if(C.r<.922)mark=max(chibiEdge(q.y+.115,.064),chibiEdge(q.y-.112,.039));
                if(C.r<.905)mark=max(chibiEdge(q.y+.513,.043),
                    max(chibiEdge(q.y+.359,.037),chibiEdge(q.y-.448,.04)));
                h=mix(C*mix(lightTint,vec3(.862,.807,.828),.32),vec3(.018,.008,.024),mark);
            }
        }
        h+=vec3(1.,.41,.165)*flare*fall(magic)*(.03+.41*max(0.,dot(n,normalize(magic-P))));
    }
"""


def install():
    if 'chibiPaint' in s.FRAG:
        return
    mark='pixel=vec4(h,1);'
    assert mark in s.FRAG and 'void main()' in s.FRAG
    s.FRAG=s.FRAG.replace('void main()',FACE+'\nvoid main()',1).replace(mark,SURFACE+'\n    '+mark)


def _bar(r,a,b,rx,rz,col,kind=150,mesh='gem',full=1.12):
    a,b=V(*a),V(*b)
    delta=b-a
    r.add((a+b)*.5,(rx,.5*full*np.linalg.norm(delta),rz),col,kind,s.fit(delta),mesh)


def _hair(r,t,j,wind):
    kind=148 if j else 149
    back,mid,lit=('92a6d2','c1cff1','e7efff') if j else ('080815','15111f','262033')
    r.add((0,.131,-.084),(.381,.333,.351),back,kind)
    r.add((0,.242,-.044),(.371,.247,.368),mid,kind)
    # Three staggered swept layers. Each lock bends in the local -Z direction.
    for level,count in ((0,15),(1,12),(2,9)):
        for i in range(count):
            u=i-(count-1)*.5
            a=u*(.183,.197,.195)[level]
            phi=2.4*i+1.682*level
            x=(.338,.314,.286)[level]*sin(a)
            y=.144+.059*level-.116*abs(sin(a))+.008*cos(phi)
            z=(-.179,.035,.212)[level]-.067*abs(sin(a))
            theta=-a*.86-.088+.14*sin(phi)+.029*sin(t*4.1+phi)
            rot=Z(theta)@X((-.534,-.118,.043)[level]-.25*(1-j)-wind+.094*cos(phi))
            lock=r.joint((x,y,z),rot@Y(.264*sin(phi)))
            width=.084+.014*cos(phi*.71)
            height=(.351-.032*level)*(.964+.211*sin(phi*1.33))*(1. if j else 1.13)
            lock.add(O,(width,height,.1),(back,mid,lit if j else mid)[level],kind,m='lock')
            if level:
                lock.add((-.021,.032,.065),(.024,.769*height,.039),lit,kind,m='lock')
    if j:
        for i in range(9):
            x=(i-4)*.071
            u=abs(x)/.3
            height=.165+.061*sin(i*2.36)+.036*u
            r.add((x,.271-.033*u,.253-.103*u*u),(.062,height,.062),
                  lit if i%3 else mid,kind,Z(pi+.277*sin(i*3.17+1.4)+x*.65)@X(1.041),'lock')
    for d in (-1,1):
        for i in range(5):
            r.add((d*(.309-.019*i),.126-.042*i,.181-.081*i),
                  (.07,.236-.012*i,.066),mid if i<3 else back,kind,
                  Z(d*(2.951-.195*i))@X(-.469-.193*i),'lock')


def _head(r,t,j,hurt,cast,smile,punch):
    r.add(O,(.352,.375,.335),SKIN[j],145+j,m='head')
    r.add((0,-.127,.333),(.022,.019,.029),SKIN[j],147,X(.326),m='gem')
    for d in (-1,1):
        ear=r.joint((d*.377,-.059,-.027),Y(.45*d)@Z(-d*.446))
        ear.add(O,(.064,.097,.043),SKIN[j],147)
        ear.add((0,.007,.032),(.038,.061,.014),FLESH[j],147,m='gem')
        ear.add((-.016*d,-.028,.048),(.02,.028,.011),SKIN[j],147,m='gem')
    _hair(r,t,j,.146*hurt+.076*punch+.036*cast+.009*sin(t*4.4))


def _torso(root,j,wind):
    root.add((0,.522,0),(.114,.174,.116),SKIN[j],147)
    root.add((0,.225,0),(.239,.338,.168),TOP[j],150)
    root.add((0,.368,0),(.295,.166,.191),TOP[j],150)
    root.add((0,.102,0),(.245,.18,.168),TOP[j],150,m='log')
    if j:
        root.add((0,.482,0),(.164,.058,.146),'080916',150)
        root.add((0,.507,0),(.155,.026,.131),'252737',150)
        for d in [-1,1]:
            _bar(root,(d*.021,.416,.181),(d*.206,.411,.132),.014,.011,'262738')
            _bar(root,(d*.046,.179,.165),(d*.181,.223,.104),.009,.012,'272938')
    else:
        root.add((0,.443,.116),(.11,.081,.065),SKIN[j],147,m='orb')
        for d in (-1,1):
            a=V(.123*d,.528,.134)
            b=V(-d*.107,.148,.18+.016*d)
            _bar(root,a,b,.072,.031,HEM[j],150,'log',1.015)
            _bar(root,a+V(.018*d,0,.018),b+V(.022*d,0,.018),.055,.027,CREAM,150,'log',1.034)
    root.add((0,.014,0),(.267,.096,.195),HEM[j],150,m='log')
    for i in (-1,1):
        root.add((0,.039*i,.0),(.267,.013,.196),INK if j else '784052',150,Z(.036*i),m='log')
    root.add((.008,.0,.199),(.066,.061,.038),TOP[1],150,Z(.302),m='gem')
    for d in (-1,1):
        tip=V(d*(.139+.039*wind),-.182+.048*d,.197+.085*wind)
        _bar(root,(0,.03,.193),tip,.042,.021,HEM[j],150,'log',1.04)


def _bend(a,b,pole,reach):
    """Two equal links with the bend constrained to a rotating pole plane."""
    d=b-a
    u=unit(d)
    v=unit(pole-u*np.dot(pole,u))
    return (a+b)*.5+v*sqrt(max(.000015,reach*reach-.25*np.dot(d,d)))


def _hand(r,j,d,cast,seal,guard):
    skin=SKIN[j]
    r.add(O,(.095,.101,.068),skin,147)
    # Fingers pivot at the knuckle; the distal links curl in toward the palm.
    for i in range(4):
        finger=seal if i<2 else 0.
        open_hand=max(cast,finger)
        curl=1.-open_hand
        x=d*(i-1.5)*.041
        angle=-x*cast*2.47+d*seal*((-.387,.225,.0,.0)[i] if j else (.074,.26,0.,0.)[i])
        rot=Z(angle)@X(curl*1.147-.137*cast+finger*(.216 if i else -.156))
        link=r.joint((x,.054,.007),rot)
        length=(.057,.062,.057,.045)[i]
        for n in range(3):
            radius=.022-.0017*n
            link.add((0,length*.42,0),(radius,length*.797,radius),skin,147,m='gem')
            link=link.joint((0,length,0),X(curl*(1.315 if n==0 else 1.04)+.072*open_hand))
            length*=.758
    thumb=r.joint((-.075*d,-.017,.017),Z(d*(.946*cast-.22*seal))@X(.923*(1.-cast)))
    thumb.add((0,.023,0),(.035,.064,.031),skin,147,m='gem')
    thumb.add((d*.017*(1.-cast),.091,.015),(.028,.056,.027),skin,147,
              Z(-d*.841*(1.-cast))@X(.59*(1.-cast)),m='gem')
    if not j:
        _bar(r,(-.05,.014,-.057),(.051,.02,-.057),.009,.011,INK,151)
    return r.world((0,.056,.101)),r.world((0,.017,.068))


def _arm(root,j,d,active,swing,punch,guard,hurt,cast,seal,lost):
    skin=SKIN[j]
    use=1. if active else 0.
    shot=punch*use
    reach=cast*use
    fold=seal*(use if j else 1.)
    block=max(guard,.46*(1-use)*punch,.36*(1-use)*cast)
    shoulder=V(d*.263,.433+.045*shot,.039*shot)
    centre=V(d*(.401+.021*abs(swing)),-.194+.182*abs(swing),.161-.492*swing)
    centre=mix(centre,V(d*.372,.277,.398),hurt)
    centre=mix(centre,V(d*.156,.643+.044*use,.504-.018*use),block)
    centre=mix(centre,V(.247*d,.501,.774),shot)
    centre=mix(centre,V(.293*d,.449,.718),reach)
    centre=mix(centre,V(d*(.125 if j else .079),.577,.476+.023*d),fold)
    # Wrist behind the palm when driving a strike, underneath on a guard.
    wrist=centre+V(.02*d,-.081*(1.-shot),-.052-.051*shot)
    elbow=_bend(shoulder,wrist,V(.714*d,-1.,-.279),.321)
    root.add(elbow,(.084,.083,.086),skin,147,m='gem')
    if j:
        _bar(root,mix(shoulder,elbow,.471),elbow,.089,.087,skin,147,'orb',1.55)
        cuff=mix(shoulder,elbow,.61)
        root.add(shoulder,(.115,.107,.118),TOP[j],150)
        _bar(root,cuff,shoulder,.12,.12,TOP[j],150,'log',1.067)
        _bar(root,cuff,mix(cuff,shoulder,.071),.123,.123,HEM[j],150,'log',1.71)
    else:
        # The bound armholes stay attached to the robe while the bare arms lift.
        root.add((d*.202,.369,.003),(.064,.162,.156),INK,150,Z(-d*.21))
        root.add((d*.184,.369,.005),(.062,.158,.161),CREAM,150,Z(-d*.21))
        root.add(shoulder,(.112,.116,.119),skin,151)
        _bar(root,shoulder,elbow,.103,.102,'e9b199',151,'orb',1.348)
    regen=max(0.,1.-lost) if active else 1.
    palm=knuckle=root.world(elbow)
    if regen>.009:
        end=mix(elbow,wrist,regen)
        radius=sqrt(regen)
        _bar(root,elbow,end,.084*radius,.081*radius,skin if j else 'e5b199',
             147 if j else 151,'orb',1.404)
        handPos=mix(elbow,centre,regen)
        q=Y(d*(.664*(1.-shot)-.786*reach-(.787 if j else 1.655)*fold))@Z(d*(.143*block-.157*reach))
        rot=q@X(.148*shot+.686*(1.-max(fold,reach,shot,block)))
        knuckle,palm=_hand(root.joint(handPos,rot*regen),j,d,reach,fold,block)
    return knuckle,palm,root.world(elbow)


def _leg(root,j,d,swing,extension):
    hip=V(.142*d,-.047,0.)
    lift=max(0.,swing)
    ankle=V(d*.212,-.822+.229*lift,.287*swing+.187*lift)
    ankle=mix(ankle,V(d*.144,.314,.774),extension)
    knee=_bend(hip,ankle,V(.306*d,.81*extension,1.),.43)
    # Pleated cloth panels follow the thigh and lower leg separately.
    thigh=mix(knee,hip,.14)
    cloth=WHITE if j else CREAM
    root.add(hip,(.148,.135,.163),cloth,150)
    _bar(root,hip,knee,.184,.201,cloth,150,'orb',1.48)
    _bar(root,thigh,hip,.165,.174,cloth,150,'log',1.177)
    root.add(knee,(.154,.169,.162),cloth,150,m='gem')
    calf=mix(knee,ankle,.817)
    _bar(root,knee,calf,.149,.151,cloth,150,'orb',1.57)
    _bar(root,knee,calf,.143,.151,cloth,150,'log',1.085)
    axis=unit(knee-hip)
    side=unit(np.cross(axis,FRONT+UP*(.751*extension)))
    facing=unit(np.cross(side,axis))
    for i in (-1,0,1):
        offset=(facing*(.153-.021*abs(i))+side*.081*i)
        _bar(root,hip+offset*.742,mix(hip,knee,.794)+offset,.022,.023,
            SHADE if i else cloth,150,'gem',.98)
    _bar(root,calf,ankle,.097,.11,INK,150,'log',1.541)
    _bar(root,calf,mix(calf,ankle,.31),.111,.122,HEM[j],150,'log',1.174)
    shoe=root.joint(ankle,Y(.119*d*(1.-extension))@X(-1.099*extension+.25*swing))
    shoe.add((0,-.04,.053),(.109,.085,.191),INK,150,m='orb')
    shoe.add((0,-.107,.051),(.113,.031,.194),'272332',150,m='orb')
    shoe.add((0,-.073,.144),(.103,.027,.058),'423545' if j else '634542',150,m='gem')
    return shoe.world((0,-.074,.236))


def draw(g,t,j,p,*,yaw=0.,roll=0.,tilt=0.,scale=1.,stride=0.,punch=0.,guard=0.,
         kick=0.,hurt=0.,shut=0.,smile=0.,cast=0.,hand=1,seal=0.,lost=0.):
    """Coordinates are in world space, with the nominated side listed first."""
    j=int(j)
    hand=1 if hand>=0 else -1
    walk=sin(stride)*(1.-kick)
    root=s.Rig(g,V(*p),Y(yaw)@Z(roll)@X(tilt)*scale)
    # Resolve the limbs before projecting the contact markers to world space.
    torso=root.joint(O,X(-.319*hurt-.213*kick)@Y(-hand*.077*punch))
    _torso(torso,j,abs(walk)+hurt+.41*kick)
    neck=torso.joint((0,.941,.013),X(-.251*hurt+.091*punch+.136*kick)@Y(.094*hand*punch))
    _head(neck,t,j,hurt,cast,smile,punch)
    face=neck.world((0,-.048,.321))
    g.mood[j]=V(shut,smile,max(punch,kick,guard,cast*.772),hurt)
    g.actors.append(root.p)
    if j:g.ice=root.p
    else:g.flame=root.p
    selected=_arm(torso,j,hand,True,hand*walk,punch,guard,hurt,cast,seal,lost)
    opposite=_arm(torso,j,-hand,False,-hand*walk,punch,guard,hurt,cast,seal,lost)
    foot=_leg(root,j,hand,hand*walk,kick)
    _leg(root,j,-hand,-hand*walk,0.)
    return dict(face=face,fist=selected[0],palm=selected[1],foot=foot,elbow=selected[2],
                guard=selected[0],other_guard=opposite[0],guards=(selected[0],opposite[0]))
