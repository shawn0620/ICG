"""Character rigs, shrine geometry and character material setup."""
from math import sin, cos, pi, sqrt
import slime as s
import night as n
import wardrobe
from night import bell, V, O, I, X, Y, Z, smooth, window, EMBER, ICE, PEARL
S=s.S
GOLD='ffc15a'
original_geo=n.geometry


def geo(name):
    if name.startswith('robe_'):return wardrobe.mesh(name)
    if name=='lock':
        import quills
        return quills.mesh()
    if name.startswith('general_'):
        import general
        return general.geometry(name)
    return original_geo(name)


def charge(t):
    return 1.-window(t,16.002,16.438,17.501,18.683)


def crest(joint,t,a,size=1.,macro=False):
    base=joint.joint(O,S(size))
    base.add(O,(.951,.951,.163),'151d49',1,m='gem')
    base.add((0,0,.084),(.791,.791,.143),'254489' if a>.5 else '39283f',1,m='gem')
    for i in range(3):
        level=smooth(i*.289,i*.289+.406,a)
        col='60faff' if level>.27 else '6e435e'
        d=(i*2-1)*pi/3+.126+(.99-level)*(.41 if i==1 else -.52)
        arm=base.joint((0,0,.201),Z(d))
        arm.add((0,.454,0),(.138,.428,.071),col,108 if level>.27 else 1,m='shard')
        arm.add((0,.846,.012),.098,PEARL if level>.4 else 'ed4552',7 if level>.35 else 3,m='bead')
        if macro:
            for k in range(8):
                phi=(k-3.5)*.185
                arm.add((sin(phi)*.918,cos(phi)*.918,0.),(.027,.097,.024),col,108,Z(-phi),m='block')
    base.add((0,0,.24),(.216,.216,.09),'e1ffff' if a>.63 else 'ff4656',7,m='gem')
    if a>.1:joint.g.spark(base.world((0,0,.41)),.17*a*size,'5deeff',.751*a,1)


def cast(g,t,j,p,*,stretch=1.,yaw=None,roll=0.,tilt=0.,shut=0.,anger=.91,mouth=.16,smile=None,look=.94,hands=.88,flap=0.,scale=1.,up=.0):
    t=g.clock
    sign=1 if j else -1
    if yaw is None:yaw=sign*.703
    if smile is None:smile=.05 if j else .921
    stretch=max(.36,stretch)
    sx=.912*scale/sqrt(stretch);sy=.792*scale*stretch
    root=s.Rig(g,p,Y(yaw)@Z(roll)@X(tilt))
    b=root.joint(O,S(sx,sy,.953*sx))
    g.mood[j]=V(shut,anger,mouth,smile)
    g.gaze[j]=V(.082*sign,up,look,.0)
    g.actors.append(p)
    if j:g.ice=p
    else:g.flame=p
    b.add(O,1.,'2856ed' if j else 'eb1844',40+j,m='jelly')
    wardrobe.dress(b,j,'upper' if j and t>=42.47 else 'whole')
    pause=.082*sin(5.68*t)+.184*flap+.289*(stretch-1)
    head=root.joint((0.,.779*sy,0.),X(-.127+pause*.52)@Z(pause*.331)@S(scale))
    import quills
    quills.crown(head,t,j,pause)
    if j:
        for side in (-1,1):
            for i in range(3):
                a=b.joint((side*(.743+.08*i),.315-.139*i,.048),Z(-side*(1.03+.412*i+pause)))
                a.add((0,.179,0),(.099,.329-i*.054,.119),('c3f6ff','749bff','384394')[i],8,m='shard')
            for i in range(4):
                b.add((side*(.217+.087*i),.516+.023*i,.791-.049*i),(.031,.043,.031),ICE,3,m='gem')
        jewel=b.joint((.0,.531,.849),X(-.456))
        crest(jewel,t,charge(t),.182,16.25<t<18.962)
        g.glyph=jewel.world((0,0,.032))
    for side in (-1,1):
        lift=hands*(1. if (side>0)==(j==0) else .44)
        arm=root.joint((side*(.847-.244*lift)*sx,sy*(-.307+.769*lift+.046*sin(5.81*t+side)),sx*(.578+.187*lift)),Z(-side*(.97+lift*1.15)))
        arm.add(O,V(.162,.207,.161)*scale,'ff5163' if not j else '60bfff',44,m='drop')
        arm.add((0,.078*scale,0),V(.146,.028,.145)*scale,'2a2252' if not j else 'e5ffff',3,m='gem')
    return b
SURFACE=r"""
    if(k>=117 && k<=119){
        float rim=pow(1.-abs(dot(n,v)),3.);
        h=C*(.66+.34*sh+.27*max(n.y,0.));
        h+=vec3(.124,.148,.241)*rim;
        if(k==119)h+=vec3(.87,.71,.44)*pow(spec,23.);
        fog*=.31;
    }
    if(k==111){
        vec2 plane=q.xy*vec2(1.74,1.);
        float a=atan(plane.y,plane.x);
        float radius=length(plane);
        float roll=a-.62*t-3.63/(radius+.23);
        float spiral=fb(vec2(cos(roll),sin(roll))*(4.81+radius*4.2)+radius*3.81+t*.13);
        float petals=pow(abs(sin(roll*3.+spiral*3.23)),4.);
        float dusk=.5+.5*cos(roll*.0+a*2.4+.48*t);
        h=mix(vec3(.003,.004,.029),vec3(.16,.034,.278),spiral*spiral);
        h+=mix(vec3(.058,.229,.82),vec3(.507,.136,.736),dusk)*spiral*petals;
        h+=vec3(.665,.888,1.122)*exp(-abs(radius-.279-.016*sin(3.*a+2.3*t))*39.);
        float dust=hash(floor(plane*350.));
        h+=vec3(.71,.82,1.)*smoothstep(.992,1.,dust);
        float disk=abs(plane.y+.193*plane.x-.089*sin(plane.x*3.21+t*.4));
        h+=vec3(.223,.394,.832)*exp(-14.*disk)*(.68+.42*sin(radius*80.+t*5.));
        h*=smoothstep(.213,.276,radius);
        fog=.0;
    }
    if(k==112){
        float facing=abs(dot(n,v));
        float edge=1.-smoothstep(.057,.343,facing);
        float seam=abs(fract((q.y+.108*q.x)*4.)-.5);
        float crack=exp(-122.*abs(fb(q.xy*2.84+q.z*1.62)-.487))*smoothstep(15.14,16.08,t);
        if(edge<.018 && seam>.013 && crack<.11)discard;
        h=C*(.32+edge*1.33)+crack*vec3(2.4,1.4,1.8);
        fog=.0;
    }
    if(k==113){
        float streak=abs(sin(q.y*3.14159));
        h=C*(1.1+.62*streak)+vec3(.73,.32,.34)*pow(f,2.2);
        fog*=.15;
    }
    if(t>9.28 && t<20.879 && (k==61||k==12||(k>=90&&k<=99))){
        float voided=smoothstep(9.28,10.46,t)*(1.-smoothstep(11.91,12.45,t));
        float dark=smoothstep(11.95,12.65,t)*(1.-smoothstep(20.41,20.879,t));
        h=mix(h,h*vec3(.14,.19,.33),voided);
        h=mix(h,h*vec3(.33,.107,.181)+vec3(.112,.004,.015),dark);
        if(k==12){
            float r=length(P.xz-vec2(3.58,-1.7));
            h+=dark*vec3(.767,.017,.043)*pow(max(0.,sin(r*3.18-t*6.4+fb(P.xz*3.47))),29.);
        }
    }
"""
MARKS=r"""
    if(who==0){
        // Chevron, axial mark, temple ticks and narrow bridge bar on the gel.
        vec3 dye=vec3(.017,.004,.032);
        float mid=a.y-.331;
        float stem=hairline(a.x,.014)*(1.-smoothstep(.102,.139,abs(mid)));
        float wing=hairline(a.x-.066-.42*mid,.016)*(1.-smoothstep(.060,.106,abs(mid-.01)));
        float hook=hairline(a.x-.101+.43*(mid-.103),.014)*(1.-smoothstep(.015,.053,abs(mid-.122)));
        float bridge=hairline(a.y+.041-.067*a.x,.018)*(1.-smoothstep(.083,.148,a.x));
        float cheek1=hairline(a.y+.215-.415*(a.x-.435),.024)*(1.-smoothstep(.132,.183,abs(a.x-.453)));
        float cheek2=hairline(a.y+.293-.54*(a.x-.453),.016)*(1.-smoothstep(.062,.116,abs(a.x-.505)));
        float chin=hairline(a.x-.058+.146*(a.y+.41),.015)*(1.-smoothstep(.052,.089,abs(a.y+.42)));
        float temple=hairline(a.x-.664+.191*a.y,.017)*(1.-smoothstep(.078,.166,abs(a.y-.024)));
        col=mix(col,dye,max(max(max(wing,stem),max(hook,cheek1)),max(max(bridge,temple),max(cheek2,chin))));
    }else{
        float lower=exp(-abs(a.y+.236-.528*(a.x-.415))*137.)*smoothstep(.394,.478,a.x)*(1.-smoothstep(.537,.738,a.x));
        col=mix(col,vec3(.811,.931,1.),lower);
    }
"""


def install():
    n.install()
    s.geometry=geo
    f=s.FRAG
    for a,b in [('playhead>=27.47','playhead>=42.47'),('t-23.815','t-38.815'),('t>23.845','t>38.845'),
        ('t>27.47','t>42.47'),('27.58,29.681','42.58,44.681'),('t>13.047','t>16.047'),
        ('13.047,13.15','16.047,16.15'),('playhead>19.099','playhead>59.099'),('playhead>22.5','playhead>62.5'),
        ('13.925','53.925'),('19.672,20.249','18.481,18.764'),('16.068,16.411','16.068,16.455'),
        ('k==41&&t>36.02','k==41&&t>66.02'),('playhead>11.49','playhead>61.49'),
        ('23.25','38.25'),('23.32','38.32'),('24.12','39.12'),('24.27','39.27'),
        ('vec3(.195,.854,1.)','vec3(.114,.421,.958)'),('vec3(.999,.42,.104)','vec3(.969,.193,.043)')]:
        f=f.replace(a,b)
    f=f.replace('float eyeH=who==1?.185:.214;',MARKS+'float eyeH=who==1?.163:.133;')
    f=f.replace('float smile=m.w;','float smile=who==1?m.w+.14:m.w*.99;')
    f=f.replace('vec2 sc=vec2(.147,irisH);','vec2 sc=vec2(.158,irisH);')
    f=f.replace('lens+=white*disc(e-vec2(-.254*side,.351),.26);',r"""
        if(who==1){
            float irisAngle=atan(off.y,off.x);
            float detail=.52+.48*sin(18.*irisAngle+11.*rad);
            float blinkEnergy=1.-smoothstep(16.08,16.59,t)*(1.-smoothstep(18.51,18.749,t));
            float power=blinkEnergy*(.63+.3*cos(t*4.2));
            lens+=vec3(.014,.69,1.52)*power*(.48+.57*detail)*exp(-abs(rad-.684)*8.);
            lens+=vec3(.28,1.23,1.5)*pow(max(0.,1.-abs(rad-.58)*13.),2.)*power;
            lens+=vec3(.63,.879,1.27)*smoothstep(.72,.87,rad)*(1.-smoothstep(.91,1.,rad));
        }
        lens+=white*disc(e-vec2(-.254*side,.351),.229);""")
    f=f.replace('if(k==62)fog*=.21;',SURFACE+'\n    if(k==62)fog*=.21;')
    s.FRAG=f.replace('k==103||k==104)discard','k==103||k==104||k==111||k==112)discard')


def shrine(g,t):
    # A freestanding timber pavilion. The slashes have no containing shell.
    k=smooth(12.07,13.33,t)*(1.-smooth(20.407,20.93,t))
    if k<.001:return
    shrine=s.Rig(g,V(3.47,-6.94*(1.-k)+.136*bell(t,13.278,.105),-2.31),Y(-.157))
    def box(p,sz,c,tag=109,r=I):
        shrine.add(p,sz,c,tag,r,m='block')
    for i in range(4):
        box((0,i*.226,0),(3.31-.204*i,.122,2.224-.116*i),'241426')
        box((0,i*.226+.098,0),(3.322-.204*i,.021,2.23-.116*i),'d42d37',108)
    box((0,2.398,-.453),(1.952,1.601,.81),'18091e')
    for side in (-1,1):
        for z in (-1.,1.071):
            x=side*2.061
            shrine.add((x,2.55,z),(.231,1.768,.246),'971227',1,m='log')
            for h in (.947,1.29,3.84,4.046):
                shrine.add((x,h,z),(.293,.107,.298),'f7b646',3,m='log')
        for j in range(4):
            h=2.11+.427*j
            box((side*2.04,h,-.035),(.083,.043,1.22),'cf283e')
        for j in range(6):
            q=V(side*(2.52+.177*j),1.+.124*j+.046*j*j,1.36-.173*j)
            shrine.add(q,(.41-.061*j,.715-.067*j,.287),'d1afa0',1,Z(-side*(.81-.15*j)),m='bud')
        for j in range(3):
            u=side*(2.194+.292*j)
            box((u,3.712-.196*j,1.419),(.02,.541+.146*j,.021),'ffc584',3)
            shrine.add((u,3.229-.329*j,1.419),(.109,.296,.11),'e72624',108,m='gem')
    # Splayed roof beams, layered tiles and gilded upswept corners.
    for tier in range(2):
        span=3.68-1.21*tier
        for k1 in range(-13,14):
            u=k1/13.
            h=4.32+1.152*tier+.71*u**4
            r=Z(.64*u**3)
            box((span*u,h,-.06),(span*.045,.172,2.079-.27*tier),'21162e',109,r)
            box((span*u,h+.279,-.25),(span*.05,.127,1.455-.16*tier),'46283f',109,r)
            box((span*u,h+.085,2.017-.27*tier),(span*.048,.051,.064),'ff8a4f',108,r)
            box((span*u,h-.117,1.992-.27*tier),(span*.045,.089,.084),'841025',1,r)
            shrine.add((span*u,h+.113,2.031-.27*tier),(.093,.104,.091),GOLD,3,m='bead')
        box((0,4.91+tier*1.12,-.23),(2.19-.837*tier,.629,1.036),'701329')
        for side in (-1,1):
            shrine.add((side*span,h+.127,1.98-.27*tier),(.211,.59,.165),'ffdfb4',3,Z(-side*.41),m='bud')
    # Massive maw, with an inner layer of teeth.
    for h in (2.433,):
        shrine.add((0,h,.65),(1.876,1.781,.493),'a52a34',1)
        shrine.add((0,h,.782),(1.701,1.554,.523),'150517',109)
        shrine.add((0,h-.849,.981),(1.227,.391,.328),'c52248',1)
        for side in (-1,1):
            for i in range(-7,8):
                a=i/7.
                amp=.138+.075*(i%3)+.237*(abs(i)==5)
                y=h+side*(1.291-.519*a*a)
                shrine.add((1.48*a,y,1.27),(.107+.023*(i%2),amp,.128),'ffdfbf',1,
                           Z(pi*(side>0)-side*.316*a),m='bud')
    for i in range(99):
        a=i*2.4
        f=(i*.651+t*.517)%1.
        g.spark(shrine.world((cos(a)*(3.7+.819*f),f*5.7,sin(a)*2.81)),.033+.085*(1.-f),EMBER,.95,3,.14,3.81)
