"""AXIOM | original 3D duel with an articulated, user-referenced general.
Time is in seconds, world positions in metres. +Y up, +Z faces camera.
"""
from math import sin,cos,pi,sqrt,exp
from pathlib import Path
import argparse, subprocess, json
from PIL import Image
import numpy as np
import imageio_ffmpeg
import slime as s
import night as n
from night import (aim, phase, bell, seed, impact, light, trail, beam, splinters,
                   V, O, L, R, UP, F, I, X, Y, Z, unit, fit, blend, smooth, window,
                   line, arc, bolt, ring, seal, EMBER, AQUA, ICE, SUN, MAGENTA, BOLT, PEARL)
QA=n.QA
S=s.S
VIOLET='a147ff'
GOLD='ffc15a'
INDIGO='201738'
original_geo=n.geometry

def geo(name):
    if name.startswith('general_'):
        import general
        return general.geometry(name)
    return original_geo(name)

# Luminous sigil has three independently latched sectors. Its colour and
# rotation are also used in the large macro of the exhausted circuit.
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
    pause=.082*sin(5.68*t)+.184*flap+.289*(stretch-1)
    head=root.joint((0.,.779*sy,0.),X(-.127+pause*.52)@Z(pause*.331)@S(scale))
    if j:
        # Crescent ice mantle, layered arctic quills and a hairline of snow.
        for i in range(-5,6):
            a=i*.233
            q=head.joint((.67*sin(a),.101-.27*abs(sin(a))**2,.293*cos(a)-.061),
                         Z(-a*.874+.104*sin(5*t+i))@X(-.726+.228*cos(i)+pause))
            length=.297+.069*cos(i*2.635)
            q.add((0,length*.436,0),(.127,length,.116),'74b9ff',3,m='bud')
            q.add((0,length*.513,.038),(.112,length*.937,.106),'c8d2fe',1,m='bud')
            q.add((-.034,length*.636,.12),(.025,.176,.014),'f7fbff',8,m='bud')
        for side in (-1,1):
            for i in range(3):
                a=b.joint((side*(.743+.08*i),.315-.139*i,.048),Z(-side*(1.03+.412*i+pause)))
                a.add((0,.179,0),(.099,.329-i*.054,.119),('c3f6ff','749bff','384394')[i],8,m='shard')
            for i in range(4):
                b.add((side*(.217+.087*i),.516+.023*i,.791-.049*i),(.031,.043,.031),ICE,3,m='gem')
        jewel=b.joint((.0,.531,.849),X(-.456))
        crest(jewel,t,charge(t),.182,16.25<t<18.962)
        g.glyph=jewel.world((0,0,.032))
    else:
        # Two backward lacquer horns. The paired bands repeat the cheek motif.
        for side in (-1,1):
            horn=head.joint((side*.553,-.069,.065),Z(-side*(.584+pause))@X(-.231))
            points=[V(0,0,0),V(0,.193,.0),V(-side*.037,.343,-.044),V(-side*.151,.569,-.111),V(-side*.314,.712,-.192)]
            radii=[.172,.139,.106,.065,.015]
            for k,(q,r) in enumerate(zip(points,radii)):
                horn.add(q,r,INDIGO if k<3 else 'fbad47',1 if k<3 else 3,m='gem')
                if k:
                    horn.span(points[k-1],q,(r+radii[k-1])*.526,INDIGO if k<4 else GOLD,1 if k<4 else 3,'log')
            for i in range(2):
                horn.add((0,.101+.097*i,0),(.18-.016*i,.03,.18-.016*i),GOLD,3,m='gem')
            for k in range(3):
                a=b.joint((side*.789,.087-k*.086,-.134),Z(-side*(.877+.436*k+pause)))
                a.add((0,.191,0),(.096,.324,.086),'3c1532',1,m='shard')
                a.add((0,.201,.067),(.058,.221,.049),'ff664a',7,m='shard')
        for i in range(-3,4):
            a=i*.354
            q=head.joint((.472*sin(a),.039,.327*cos(a)),Z(-a*.53-.227)@X(-.78+pause))
            q.add((0,.117,0),(.11,.261+.052*sin(i*7.),.1),'6d1234',1,m='bud')
            q.add((0,.149,.048),(.081,.21,.08),'ffa166' if not i else 'f9494b',7,m='bud')
    for side in (-1,1):
        lift=hands*(1. if (side>0)==(j==0) else .44)
        arm=root.joint((side*(.847-.244*lift)*sx,sy*(-.307+.769*lift+.046*sin(5.81*t+side)),sx*(.578+.187*lift)),Z(-side*(.97+lift*1.15)))
        arm.add(O,V(.162,.207,.161)*scale,'ff5163' if not j else '60bfff',44,m='drop')
        arm.add((0,.078*scale,0),V(.146,.028,.145)*scale,'2a2252' if not j else 'e5ffff',3,m='gem')
    return b


def abstract_lights(g,x,y,z,label,size,tint,vertical=False):
    # Replace lettered marquees in the original set with nonverbal neon art.
    for i in range(len(label)):
        u=(i-(len(label)-1)*.5)*size*1.076
        p=V(x+(0 if vertical else u),y-(u if vertical else 0),z)
        for j in range(2):
            a=(i*.434 if vertical else .785)+j*.782
            r=size*(.451-.191*j)
            for k in range(4):
                m=a+k*1.571
                d=Z(m)@V(r*.59,0,0)
                g.geom('block',p+d,V(.031*size,r*.641,.012),tint,108,Z(m))

SURFACE=r"""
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
        // Lacquered face markings and two smaller ember eyes under the lids.
        float slash=abs(a.y-.434+.63*abs(a.x-.267));
        float taper=1.-smoothstep(.166,.21,abs(a.x-.261));
        float fork=max(1.-smoothstep(.022,.038,slash),1.-smoothstep(.017,.029,abs(slash-.093)));
        col=mix(col,vec3(.081,.004,.061),fork*taper);
        vec2 ridge=a-vec2(.471,-.213);
        float edge=abs(ridge.y-.36*ridge.x);
        float eye=(1.-smoothstep(.016,.062,edge))*(1.-smoothstep(.079,.157,abs(ridge.x)));
        col=mix(col,vec3(.087,.0,.04),eye);
        col+=vec3(1.6,.577,.041)*ellipse(ridge,vec2(.033,.042))*(1.-m.x);
        float line=abs(a.x-.737-.14*a.y);
        col=mix(col,ink,(1.-smoothstep(.017,.031,line))*(1.-smoothstep(.123,.281,abs(a.y+.081))));
        col=mix(col,ink,ellipse(vec2(a.x,a.y-.491),vec2(.037,.122)));
    }else{
        float lower=exp(-abs(a.y+.236-.528*(a.x-.415))*137.)*smoothstep(.394,.478,a.x)*(1.-smoothstep(.537,.738,a.x));
        col=mix(col,vec3(.811,.931,1.),lower);
    }
"""
def install():
    n.install()
    n.metro._word=abstract_lights
    s.geometry=geo
    n.cast=cast
    s.animate=scene
    s.CUTS=tuple((i/60,r,dx,dy) for i,r,dx,dy in CUTS)
    f=s.FRAG
    for a,b in [('playhead>=27.47','playhead>=42.47'),('t-23.815','t-38.815'),('t>23.845','t>38.845'),
        ('t>27.47','t>42.47'),('27.58,29.681','42.58,44.681'),('t>13.047','t>16.047'),
        ('13.047,13.15','16.047,16.15'),('playhead>19.099','playhead>59.099'),('playhead>22.5','playhead>62.5'),
        ('13.925','53.925'),('19.672,20.249','18.481,18.764'),('16.068,16.411','16.068,16.455'),
        ('k==41&&t>36.02','k==41&&t>66.02'),('playhead>11.49','playhead>61.49'),
        ('23.25','38.25'),('23.32','38.32'),('24.12','39.12'),('24.27','39.27'),
        ('vec3(.195,.854,1.)','vec3(.114,.421,.958)'),('vec3(.999,.42,.104)','vec3(.969,.193,.043)')]:
        f=f.replace(a,b)
    f=f.replace('float eyeH=who==1?.185:.214;',MARKS+'float eyeH=who==1?.189:.204;')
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
    s.POST=n.GRADE
    for a,b in [('13.05','20.49'),('15.72','23.22'),('14.05','21.55'),('14.91','22.41'),
                ('20.84','32.41'),('23.897','38.897'),('18.23','26.74'),('19.12','30.61'),
                ('27.4','42.4'),('27.5','42.5'),('27.7','42.7'),('27.8','42.8'),
                ('943.','1393.'),('949.','1399.'),('1429.','2329.'),('1434.','2334.')]:
        s.POST=s.POST.replace(a,b)
    s.POST=s.POST.replace('pulse(2.752,9.)','pulse(2.752,9.)+pulse(16.08,8.)+pulse(25.53,8.)+pulse(29.55,7.)')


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

def event_horizon(g,t,p):
    f=window(t,9.492,10.608,11.986,12.291)
    if f<.009:return
    c=p+V(.21,1.722,-3.641)
    g.geom('block',c,V(12.32,7.776,.014)*f,'000021',111)
    for j in range(340):
        a=2.4*j+.139*t
        u=(j*.67193-t*(.231+.141*(j%3)))%1.
        radius=1.27+7.372*u
        q=c+V(cos(a)*radius,sin(a)*radius*.916,.201+7.276*u)
        g.spark(q,.018+.041*u,ICE if j%3 else BOLT,.961*f,3,a,1.98+13.*u*f)
    for j in range(4):
        rot=X(.151+.058*j)@Z(.17*t+.331*j)
        ring(g,c+F*.26,(1.711+.129*j)*f,('588bec','4a56ff','deecff','8eb8ff')[j],rot,108)
    for j in range(21):
        a=j*2.4+t*.4
        r=2.2+(j*.369%1.)*2.11
        q=c+V(r*cos(a),r*sin(a),.502+.713*cos(6*a))
        line(g,q,q+V(.72,.163,.13)*f,.015,ICE,108)

def domain(g,t):
    rise=smooth(9.208,10.697,t)
    crush=window(t,15.41,16.066,16.228,16.56)
    cool=window(t,16.025,16.56,18.415,18.791)
    flip=smooth(18.826,19.732,t)
    push=smooth(20.416,20.901,t)
    blue=V(-3.491+.409*rise-.381*crush+2.317*flip-3.02*push,.88+1.137*rise-1.267*cool-.891*push+.093*cos(t*6.),.0)
    red=V((28. if t<12. else 3.49)-.916*rise-1.938*flip+3.145*push,1.039+.742*rise-.866*push+.089*sin(t*4.),.061)
    cast(g,t,0,red,yaw=-.577+.381*window(t,11.91,12.18,13.019,13.88),
         stretch=1.-.171*bell(t,13.33,.159)-.194*push,roll=-.096+.321*push,
         hands=1.217*rise,shut=bell(t,12.375,.092)+.735*push,smile=.969-.916*flip,mouth=.47+.245*sin(t*4.17),look=.871-.442*flip)
    yaw=.649-.583*window(t,9.27,9.61,10.176,10.94)-.642*window(t,16.251,16.731,18.759,19.051)
    cast(g,t,1,blue,yaw=yaw,tilt=.143*cool-.139*rise+.12,roll=-.147*crush-.089*flip,
         stretch=1.-.226*crush-.129*cool+.089*bell(t,18.89,.132),
         shut=max(bell(t,9.714,.135),window(t,17.151,17.485,18.361,18.692),.771*crush),look=.731-.513*bell(t,16.674,.249),
         hands=.417+.746*rise-.936*cool,anger=.92-.566*bell(t,16.67,.19),mouth=.111+.242*crush+.219*cool,
         smile=.023+.438*window(t,18.381,18.653,19.718,19.927))
    event_horizon(g,t,blue)
    shrine(g,t)
    first=window(t,10.46,10.952,15.98,16.198)
    second=window(t,18.998,19.279,20.484,20.726)
    if first>.002 or second>.002:
        radius=(3.148-.229*crush)*first+(4.472-2.553*smooth(19.284,19.994,t))*second
        c=blend(blue,V(-.036,1.91,0.),second)
        g.geom('orb',c,radius,AQUA,112)
        for j in range(3+int(second*3.)):
            a=pi*j/3+.259*t
            ring(g,c,radius*(1.-.009*j),ICE if j%2 else '3864ff',Y(a)@X(.671*sin(t*.717+j)),108)
        for k in range(3):
            ang=pi*.21+.306*k
            arc(g,c,radius+.071,AQUA,.971,X(ang+t*.124)@Y(3*k),81,.026)
        if second>.1:
            for i in range(48):
                a=2.4*i+t*2.11
                q=c+V(cos(a),.713*sin(a*3.4),sin(a))*radius*.847
                g.geom('shard',q,V(.056,.246,.047),ICE,108,Y(a)@Z(.274))
    if 13.28<t<20.658:
        # Blade ends approach the shell from its outside, including from behind.
        for i in range(21):
            a=2.4*i+.07*t
            f=(i*.363+t*1.717)%1.
            if 16.14<t<19.1 and i%4:continue
            core=blue if t<19.1 else V(0,1.71,0.)
            rad=(3.114 if t<19.1 else 1.921)+5.152*(1.-f)**2
            p=core+V(cos(a)*rad,.72*rad*sin(a),.44*rad*sin(i*6.94))
            d=V(-sin(a),cos(a),.165*sin(t*3.+i))
            if 16.22<t<19.0:p[2]-=2.1
            w=.018+.017*f
            line(g,p-d*(1.98*f),p+d*(1.98*f),w,EMBER,113,'log')
            line(g,p-d*(1.41*f),p+d*(1.41*f),w*.59,PEARL,108,'log')
            g.spark(p,.128,EMBER,.85,3,a+pi/2,14.)
            if f>.857:g.spark(p,.38,PEARL,1.03,1)
    if t>15.04:
        for i in range(5):
            a=i*1.257
            p=blue+V(2.056*cos(a),1.722*sin(a),1.558)
            impact(g,t,15.427+.129*i,p,EMBER,.463)
        impact(g,t,16.08,blue,AQUA,1.623)
        for i in range(3):splinters(g,t,16.073+.024*i,blue+V(i-1.,.33,.187),1.32,AQUA,57,.896)
    if 16.29<t<18.935:
        p=g.glyph
        for i in range(62):
            a=i*2.3999+t*1.998
            u=(i*.617+.67*t)%1.
            f=u if t<17.35 else 1.-u
            q=p+V(.718*cos(a),.695*sin(a),.21*sin(3.*a))*(f+.222)
            g.spark(q,.006+.011*f,EMBER if t<17.34 else ICE,.252*(1.-f),3,a,2.424)
        heal=window(t,17.226,17.573,18.613,18.879)
        if heal>.01:
            for i in range(2):
                r=.163+.185*i*(1.-charge(t))+.057*sin(6.*t+.379*i)
                ring(g,p,r*heal,ICE if i==0 else '4dffdc',Z(t)@X(i*.72),108)
                for k in range(5):
                    a=7*t+2*i+k*1.2566
                    q=p+V(r*cos(a),r*sin(a),.05)
                    g.geom('shard',q,V(.008,.038,.009)*heal,'6dffc1',108,Z(a+.163))
        g.spark(p,.236,ICE,bell(t,18.683,.076)*.41,1)
    if t>19.861:
        impact(g,t,20.49,V(.05,1.948,.38),AQUA,2.21)
        splinters(g,t,20.473,V(.17,1.55,.061),2.07,EMBER,105)
        if push>.02:
            trail(g,t,red,R,EMBER,.816,.76)
            trail(g,t,blue,L,AQUA,.943,.82)
    if t<640/60:
        f=smooth(9.24,10.54,t)
        return aim(blue+UP*.126,V(1.69-1.721*f,.213-.376*f,4.231-1.123*f),39.3,-.129+.152*f)
    if t<12:
        f=smooth(10.668,11.986,t)
        return aim(blue+UP*(.21+.752*f),V(-.557+1.077*f,.097+.379*f,5.69+3.34*f),47.,-.033+.161*f)
    if t<773/60:return aim(red+UP*.135,V(-.916,-.16,4.129-.711*phase(t,12.,12.9)),38.7,.124)
    if t<14:
        f=smooth(12.88,13.906,t)
        return aim(V(3.279,2.782,-.17),V(-2.673+2.17*f,-1.74,8.97+.959*f),45.1,.085-.129*f)
    if t<15.25:
        f=smooth(14.013,15.248,t)
        return aim(V(.16,2.461,0),V(-4.19+6.52*f,4.431-3.87*f,14.994),42.,-.09+.092*f)
    if t<16.35:
        f=smooth(15.25,16.3,t)
        return aim(blue+V(.293,.301,0),V(1.934,.372,9.94-4.32*f),42.,-.11)
    if t<1064/60:
        f=smooth(16.371,17.74,t)
        return aim(blend(blue+UP*.07,g.glyph,.584*f),V(1.07*(1.-f),.211,4.91-2.82*f),35.86,-.035)
    if t<19.05:
        f=smooth(18.193,18.922,t)
        return aim(blend(g.glyph,blue+UP*.166,.919*f),V(.027,.183+.116*f,1.09+2.836*f),35.,.012)
    f=smooth(19.05,20.37,t)
    return aim(V(.221,2.041,.077),V(1.739-4.62*f,4.72-4.53*f,13.82-5.04*f+3.72*push),43.1,-.104+.119*f)


def wheel(t):
    # The wheel locks on one of eight detents before its bearer blocks Blue.
    return .785398*smooth(28.234,28.593,t)+.104*bell(t,28.589,.047)-.044*bell(t,28.692,.058)

def rise_orb(t):
    return blend(V(-1.86,3.813,.474),V(.18,6.012,-.279),smooth(30.242,31.958,t))

def draw_general(g,t,root,**kw):
    import general
    m=general.draw(g,t,root,**kw)
    g.guardian=m
    return m

def whirlwind(g,t,hit,root):
    # Sword arc from the shoulder to the pavement. The trail follows the
    # actual swept path of the tip, including its return toward the lens.
    import general
    if not hit-.145<t<hit+.295:return
    last=g.guardian['tip']
    for i in range(1,10):
        u=t-.016*i
        m=general.draw(s.Scene(),u,root,yaw=-1.26,slash=strike(u,hit))
        tip=m['tip']
        line(g,last,tip,(.092-.0086*i),PEARL if i<4 else EMBER,113,'log')
        for j in range(3):
            q=blend(last,root+UP*2.97,.077*j)
            g.spark(q,.137-.008*i,EMBER,.771,3,u,2.61)
        last=tip
    if t>hit+.061:
        impact(g,t,hit+.102,root+V(-1.79,.215,1.071),EMBER,1.11)
        g.ripple(root+L,t-hit-.061,1.)

def strike(t,k):
    return .374*smooth(k-.644,k-.179,t)+.416*smooth(k-.173,k+.098,t)+.21*smooth(k+.091,k+.34,t)

def adapt(g,t):
    summon=smooth(24.674,25.533,t)
    turn=smooth(25.773,26.439,t)
    duck=window(t,26.443,26.71,26.935,27.217)
    strike1=bell(t,27.719,.21)
    first=window(t,27.157,27.336,27.534,27.799)
    immune=smooth(28.498,28.731,t)
    guard=window(t,29.002,29.37,29.84,30.203)
    block=bell(t,29.594,.087)
    evade=window(t,30.292,30.573,30.801,31.322)
    pull=smooth(31.153,31.944,t)
    rush=smooth(32.019,32.421,t)
    recoil=smooth(32.41,32.946,t)
    hit=26.74 if t<29.7 else 30.61
    x=2.47-2.42*turn+.574*strike1-.373*evade+2.146*recoil
    red=V(4.6+.46*turn,1.297+.213*sin(4.38*t)+.924*turn,-.44)
    blue=V(-3.3-.68*duck-.273*guard-.777*evade+1.426*pull+.297*rush-.336*recoil,
           1.084+.097*sin(t*4.43)-.687*duck+.791*guard+.915*evade+4.061*pull-1.423*rush+.345*recoil,.323+.449*pull)
    cast(g,t,0,red,yaw=-.74+.271*(1.-turn),smile=.929-.73*pull,mouth=.318+.547*(1.-summon),
         hands=1.19-.61*turn,stretch=.96+.14*bell(t,24.622,.137),flap=.781,look=.748-.36*pull,up=.159)
    cast(g,t,1,blue,yaw=.827,stretch=1.-.566*duck+.187*pull-.291*bell(t,32.407,.084),
         tilt=-.311+.383*pull,shut=.843*duck+.74*bell(t,30.68,.065),mouth=.17+.487*first+.229*block,
         hands=.482+.721*max(first,guard,pull),look=.814-.473*block,smile=.073+.514*evade,
         roll=.103*duck+.256*pull-.303*rush-.141*evade,up=.276-.436*pull)
    root=V(x,3.25*(1.-summon)+.014,-.243+.217*turn)
    if summon>.005:
        angle=-.084-1.176*turn+.32*recoil
        scale=.536+.464*summon
        m=draw_general(g,t,root,yaw=angle,scale=scale,slash=strike(t,hit),stride=turn*6.281,
                       guard=guard,turn=wheel(t),hurt=.862*strike1+.911*recoil)
        if turn>.5:whirlwind(g,t,hit,root)
        if t>=28.14:
            w=m['wheel']
            q=bell(t,28.594,.103)
            for j in range(8):
                a=j*pi/4+wheel(t)
                pos=w+V(.918*cos(a),.11*sin(a),.918*sin(a))
                g.spark(pos,.106+.112*q,GOLD,(.144+.901*q)*immune,1)
                if q>.11:
                    g.spark(pos,.476*q,GOLD,.86*q,3,a,3.8)
            if q>.025:ring(g,w,1.094+.651*phase(t,28.421,28.805),GOLD,X(1.57),108)
    if t<26.48:
        p=V(2.491,.09,-.222)
        openfx=window(t,24.134,24.866,25.62,26.416)
        seal(g,t,p,2.698*openfx,True,X(pi/2),15)
        for i in range(64):
            a=i*2.4-t*.44
            u=(i*.372+.746*t)%1.
            q=p+V(cos(a)*2.19,4.71*u,sin(a)*2.12)
            g.spark(q,.076,EMBER,openfx*(1.-u),3,pi*.5,4.93)
        impact(g,t,25.53,p,EMBER,1.142)
        if t>25.53:g.ripple(p,t-25.53,1.611)
    if first>.003:
        dst=m['face']-UP*.59
        p=blend(blue+V(.588,.238,.049),dst,smooth(27.265,27.555,t))
        seed(g,t,p,.553*first,AQUA)
        trail(g,t,p,unit(dst-blue),AQUA,.588,.479)
    if 27.52<t<28.243:impact(g,t,27.55,m['face']-UP*.567,AQUA,1.251)
    if 28.944<t<30.49:
        p=blend(blue+V(.667,.321,.161),m['hand'],smooth(29.08,29.55,t))
        u=smooth(29.596,30.28,t)
        p=blend(p,rise_orb(t),u)
        p[1]+=sin(u*pi)*.47
        size=smooth(28.94,29.231,t)
        seed(g,t,p,.406*size,AQUA)
        if t>29.453:
            impact(g,t,29.555,m['hand'],GOLD,.77)
            ring(g,m['hand'],.576*guard,GOLD,Y(-.842),108)
    if t>30.49:
        p=rise_orb(t)
        seed(g,t,p,.407+.172*pull,AQUA,t)
        if 31.001<t<31.925:
            arc(g,p,.952+sin(6.*t)*.139,ICE,.726,Y(.617),63,.021)
            for i in range(65):
                f=(i*.63+1.98*t)%1.
                q=blend(blue,p,f)+V(.451*sin(i),.136*cos(i*2.),.427*cos(i))*(1.-f)
                g.spark(q,.041,ICE,.867,3,1.237,3.98)
            trail(g,t,blue,unit(p-blue),AQUA,.968,.761)
    if t>31.924:
        q=m['face']-V(.19,.143,-.054)
        if t<32.479:n.punch(g,t,1,blue,q,bell(t,32.388,.117),AQUA)
        if .01<rush<.999:trail(g,t,blue,unit(q-blue),AQUA,.825,.737)
        impact(g,t,32.41,V(-.536,3.752,.172),AQUA,1.316)
    if t<25.0:
        return aim(red+V(-.422,.124,0),V(-1.692,.043,4.8),37.,-.056)
    if t<26.2:
        f=smooth(25.,26.2,t)
        return aim(V(x,2.515+.734*(1.-summon),-.156),V(.72-.956*f,.761-1.167*f,8.493-.383*f),40.44,.021)
    if t<27.1:
        return aim(V(-1.361,2.794-.87*duck,.271),V(-2.076,-1.53,8.627),44.7,-.112)
    if t<1690/60:
        return aim(V(-1.158,2.625,.31),V(-1.894+.926*turn,1.064,8.437),43.9,.072)
    if t<29:
        a=smooth(28.16,28.999,t)
        return aim(blend(m['face'],m['wheel'],.46+.473*a),V(-3.132+1.209*a,1.763+.627*a,2.238-.765*a),36.,-.087+.185*a)
    if t<1804/60:return aim(V(-1.823,2.775,.579),V(-.983,.199,6.689-.661*guard),47.2,.057)
    if t<30.95:return aim(V(-1.728,2.993,.18),V(1.961,-1.31,9.928),42.,-.098)
    if t<31.95:return aim(V(-1.832,3.439,.216),V(-2.774+2.827*pull,.869-1.791*pull,9.386),46.,-.11+.218*pull)
    return aim(V(-.524,4.414,-.154),V(.358,-.921,7.21+2.127*recoil),41.67,-.116+.168*rush)


def detonate(g,t):
    # Red attempts to intercept the second charge. Blue bends the interference
    # into the still active attractor. Both slimes are caught in the detonation.
    rise=smooth(33.,34.25,t)
    drop=(.53*smooth(34.09,35.81,t)+.47*smooth(36.284,36.93,t))
    together=smooth(36.27,36.929,t)
    merge=window(t,36.846,37.147,38.83,39.091)
    pack=smooth(37.587,38.707,t)
    shock=smooth(38.849,39.547,t)
    after=smooth(39.371,40.442,t)
    forge=smooth(36.887,37.901,t)
    red=blend(V(5.06-.911*rise+.323*together,2.221+.518*rise,-.44),
              V(8.845,4.536,-2.534),shock)
    red=blend(red,V(7.17,.934,-1.21),after)
    blue=blend(V(-1.913-.447*rise,4.069-.576*rise,.77),V(-.904,2.589,.762),forge)
    blue=blend(blue,V(-3.342,3.217,.113),shock)
    blue=blend(blue,V(-1.512,.876,.04),after)
    centre=blend(rise_orb(t),V(.014,3.596,-.379),forge)
    # An outward, hooked firing path. Never hide which slime made the red shot.
    ball=blend(V(-1.138,4.314,.863),rise_orb(t),drop)
    ball+=V(2.772*sin(pi*drop),-.454*sin(2.*pi*drop),.101*sin(pi*drop))
    cast(g,t,1,blue,yaw=.639-.501*forge+.148*after,stretch=1.+.091*rise-.212*pack+.138*shock,
         roll=.104-.255*shock+.159*after,tilt=-.197+.154*forge,shut=max(bell(t,34.117,.096),bell(t,38.941,.175)),
         mouth=.131+.237*rise+.247*pack-.416*shock,hands=1.08-.86*shock,
         look=.786-.33*bell(t,38.513,.449),up=.24-.191*forge,smile=.181+.59*together-.517*shock)
    cast(g,t,0,red,yaw=-.783+.172*after,tilt=-.193+.239*shock,roll=-.717*shock+.854*after,
         stretch=1.-.19*shock,shut=max(bell(t,38.963,.203),after),
         hands=.811+.261*rise-.787*after,smile=.672-.581*together,mouth=.216+.461*forge-.452*after,
         look=.851-.41*together,up=.179)
    if t<39.118:
        m=draw_general(g,t,V(2.156+.841*rise+1.43*shock,.012,-1.178*rise),
            yaw=-1.001,guard=smooth(33.486,34.819,t),slash=0.,stride=rise*6.29,
            hurt=max(1.-smooth(32.999,33.65,t),shock),turn=wheel(t),scale=max(.015,1.-smooth(38.839,39.118,t)))
        if t>38.851:
            splinters(g,t,38.854,V(2.6,3.071,-1.178),1.36,PEARL,119)
            splinters(g,t,38.854,V(2.6,4.89,-1.178),.79,GOLD,53)
    if t<37.067:
        size=1.-smooth(36.862,37.042,t)
        seed(g,t,rise_orb(t),(.59+.226*bell(t,35.713,.163))*size,AQUA)
        seed(g,t,ball,.454*size*smooth(33.197,33.98,t),EMBER,1.426)
        if 33.211<t<34.17:
            seal(g,t,ball-F*.236,smooth(33.133,33.794,t)*.826,True,Y(.372),9)
        if drop>0 and drop<1:
            for i in range(36):
                u=max(.0,drop-i*.0061)
                q=blend(V(-1.138,4.314,.863),rise_orb(t),u)
                q+=V(2.772*sin(pi*u),-.454*sin(2*pi*u),.101*sin(pi*u))
                g.spark(q,.119,EMBER,.431*(1.-i/36.))
        if 34.704<t<36.718:
            # Pull the incoming needle away from Red's intended target.
            f=smooth(34.709,35.65,t)
            bend=smooth(35.451,36.264,t)
            tip=blend(red,ball+V(.417,.242,.18),f)
            point=blend(tip,rise_orb(t),bend)
            if t<35.973:beam(g,t,red+V(-.43,.081,.119),point,EMBER,.322*(1.-bend))
            for i in range(34):
                u=i/34
                p=blend(point,tip,u)+UP*(.652*sin(u*pi)*bend)
                g.spark(p,.046,EMBER,.792*(1.-u))
            if bend>.04:bolt(g,t,point,rise_orb(t),AQUA,.016,.072,33)
            light(g,rise_orb(t),.573+bell(t,35.734,.258),True)
        if t>36.461:bolt(g,t,ball,rise_orb(t),BOLT,.034,.213,8)
    if merge>.001:
        size=(.834+.367*forge-.626*pack+.046*cos(29.*t))*merge
        seed(g,t,centre,size,'c830ff',t)
        light(g,centre,1.811*merge,True)
        for j in range(79):
            u=(j*.614+t*.845)%1.
            a=j*2.4-t*1.412
            p=centre+V(cos(a),sin(a),.544*cos(5.33*a))*(size+3.212*(1.-u))
            g.spark(p,.081,ICE if j%2 else MAGENTA,merge*.994*(1.-u),3,a,4.91)
            if j<8 and p[1]>.34 and p[2]<.41:
                bolt(g,t,centre,p,VIOLET if j%2 else 'e0b5ff',.021,.181,j)
        if t>37.167:
            # Connect the glow to the caster. This is a mutual hit.
            for j in range(3):
                bolt(g,t,centre,blue+V(.182+.23*j,.264,.018),BOLT,.011,.107,j)
            for j in range(2):
                a=t*1.349+j*pi
                arc(g,centre,1.858+.073*cos(t*7.2),VIOLET,merge,X(.627)@Y(a),62,.046)
    if t>38.85:
        dt=t-38.85
        env=1.-smooth(39.38,40.432,t)
        # A pressure front surrounds the caster first, then the intersection.
        r=14.*(1.-exp(-4.19*dt))
        if dt<.48:
            g.geom('orb',centre,r,'ea7bff',112)
            seed(g,t,centre,(.47+5.618*dt)*(1.-smooth(.232,.48,dt)),VIOLET,t)
        # Voluminous core and a radial corona racing out of the violet.
        blaze=window(dt,.016,.093,.379,.864)
        if blaze>.001:
            g.spark(centre,7.246*blaze,'e149ff',1.176*blaze)
            g.spark(centre,4.721*blaze,'fbbdff',1.423*blaze,1)
            for k in range(14):
                a=2*pi*k/14.+.412*sin(4.*k)
                d=V(cos(a),.32+sin(k*2.97)*.67,sin(a))
                end=centre+d*r*(.684+.357*sin(k*.73))
                bolt(g,t,centre,end,'c054ff' if k%2 else 'b683ff',.031*blaze,.653*blaze,k)
                for j in range(8):
                    p=blend(centre,end,(j+.41)*.107)
                    g.spark(p,(1.723-.153*j)*blaze,'cb53ff',.419*blaze)
        light(g,centre,3.86*env,True)
        splinters(g,t,38.85,centre,2.376,'cb4aff',196,1.505)
        for j in range(6):
            arc(g,centre-UP*.357*j,r*(1.-.095*j),ICE if j==1 else MAGENTA,env,X(1.41+.033*j)@Y(j*.534),93,.237-.019*j)
        for i in range(211):
            a=2.39991*i
            v=V(13.31*cos(a),4.39+10.94*sin(i*7.12),11.835*sin(a))
            p=centre+v*dt-UP*dt*dt*6.477
            if p[1]<.01:continue
            if i%4==0:g.geom('block',p,V(.081,.444,.062)*(1.26+.293*cos(6.*i)),'402839',109,Z(a+dt*4.41)@Y(t+i))
            g.spark(p,.113,'f2ceff' if i%2 else 'b374ff',1.318*env,3,a,5.131)
        for i in range(89):
            a=i*2.4
            q=centre+V(cos(a),-.28+.321*sin(i*.19),sin(a))*r*.547
            g.spark(q,1.27+dt*.811,'574369' if i%3 else 'd991ff',.786*env,6,a)
        g.flash=.79*bell(t,38.946,.139)
    if t<34.4:
        return aim(blue+V(.577,.323,.13),V(.739,-.421,4.972+1.218*drop),39.7,-.088)
    if t<35.95:
        f=smooth(34.4,35.93,t)
        return aim(V(.762,4.087,-.221),V(-2.86+3.713*f,1.369-2.844*f,10.46),43.74,.099-.162*f)
    if t<36.95:
        f=smooth(35.95,36.913,t)
        return aim(blend(ball,centre,.5),V(-1.935+2.87*f,1.75-2.182*f,5.834-1.334*f),42.2,.134-.19*f)
    if t<2278/60:
        return aim(blend(centre,blue,.355),V(2.61-1.677*forge,-1.117,6.823-1.345*forge),43.7,.11)
    if t<2368/60:
        f=smooth(37.961,38.838,t)
        return aim(centre-UP*.355,V(-1.76+2.648*f,2.516+10.054*shock,9.342-1.62*f+19.136*shock),47.,-.094+.16*shock)
    return aim(V(1.819,1.781,-.219),V(3.614,12.437-6.56*after,14.316),44.6,.037)


CUTS=[k for k in n.CUTS if k[0]<=550]+[
    (640,.081,-.51,.104),(720,.093,.562,-.016),(773,.067,-.11,.54),
    (840,.107,.476,.125),(915,.056,-.23,.29),(981,.077,-.28,.071),
    (1064,.056,.096,.166),(1143,.103,.529,-.195),(1260,.104,-.465,.05)
]+[(k+450,a,x,y) for k,a,x,y in n.CUTS if 810<k<=994]+[
    (1500,.052,.069,-.44),(1572,.051,-.741,.21),(1626,.054,.291,-.087),
    (1690,.061,-.157,.469),(1740,.072,.271,-.361),(1804,.053,-.227,.065),
    (1857,.051,.217,-.263),(1917,.066,.537,.042),(1980,.068,.31,.06),
    (2064,.097,-.157,.409),(2157,.061,-.337,.064),(2217,.063,.123,.224),
    (2278,.072,.368,-.118),(2368,.088,.31,.135)
]+[(k+900,a,x,y) for k,a,x,y in n.CUTS if k>=1527]
KICKS=[(2.75,.103),(3.36,.084),(4.35,.064),(4.96,.091),(5.6,.06),(6.32,.129),(6.94,.08),(7.42,.217),
       (13.33,.102),(14.75,.041),(15.69,.09),(16.08,.168),(18.7,.029),(20.49,.188),(21.55,.072),
       (22.41,.066),(23.22,.168),(25.53,.115),(26.74,.07),(27.55,.088),(28.58,.044),(29.55,.115),
       (30.61,.091),(32.41,.158),(35.65,.048),(36.92,.103),(38.85,.303),(42.47,.051),(44.14,.044)]

def scene(t):
    g=s.Scene()
    g.clock=t
    g.bore=0.;g.spine=None
    g.flame=g.ice=V(0,-99,0)
    g.star=V(0,0,0);g.glow=.0;g.flashlight=.0;g.flash=.0
    if t<238/60:rig=n.opening(g,t)
    elif t<550/60:rig=n.melee(g,t)
    elif t<21:rig=domain(g,t)
    elif t<1444/60:rig=n.melee(g,t-7.5,True)
    elif t<33.:rig=adapt(g,t)
    elif t<40.45:rig=detonate(g,t)
    else:rig=n.ending(g,t-15.)
    if t>=7.42:n.crater(g,t,4.61,.0,7.42,1.05)
    if t>=38.85:n.crater(g,t,.31,-.732,38.85,2.11)
    if 7.91<t<8.39:g.flashlight=.02
    eye,at,lens,bank,focal,ap=rig
    if not 10.27<t<12.:n.rain(g,t if t<23.57 else t-15.,at,eye)
    for when,power in KICKS:
        dt=t-when
        if 0<=dt<.511:
            kick=power*exp(-dt*8.8)
            at+=V(sin(94*dt),cos(122*dt),.177)*kick
            bank+=.286*kick*sin(dt*87.)
            lens-=kick*12.6
    return g,eye,at,lens,bank,focal,ap

def render():
    ap=argparse.ArgumentParser()
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--still',type=float,nargs='+')
    ap.add_argument('--sheet',default='study')
    ap.add_argument('--out',default='visual.mp4')
    ap.add_argument('--crf',type=int,default=18)
    ap.add_argument('--first',type=int,default=0)
    ap.add_argument('--end',type=int,default=2700)
    args=ap.parse_args()
    install()
    app=s.Render(args.width)
    if args.still:
        out=Image.new('RGB',(4*352,198*((len(args.still)+3)//4)))
        for i,t in enumerate(args.still):
            raw,count=app.frame(t,measure=True)
            image=Image.frombytes('RGB',app.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(QA/('f%04d.jpg'%round(t*100)),quality=96)
            out.paste(image.resize((352,198),Image.Resampling.LANCZOS),(352*(i%4),198*(i//4)))
        out.save(QA/(args.sheet+'.jpg'),quality=94)
        print('Delivered',len(args.still),'renders')
        return
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','%dx%d'%app.size,'-framerate','60','-i','pipe:0','-vf','vflip','-c:v','libx264','-threads','5',
        '-preset','veryfast','-pix_fmt','yuv420p','-crf',str(args.crf),'-maxrate','16400k','-bufsize','20600k',
        '-movflags','+faststart',args.out]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for j in range(args.first,args.end):
            enc.stdin.write(app.frame(j/60.)[0])
            if j%60==0:print('Frame',j,flush=True)
    finally:
        enc.stdin.close()
        assert enc.wait()==0
if __name__=='__main__':render()
