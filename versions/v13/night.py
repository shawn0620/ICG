"""Shinjuku | Fault Line. New one-reel stage for the Aurora OpenGL renderer.
Positions are metres in the street set. One clock, in playback seconds.
"""
import math, argparse, subprocess, json
from pathlib import Path
from math import pi, sin, cos, exp, sqrt
import numpy as np
from PIL import Image
import slime as s
from slime import V, O, I, X, Y, Z, fit, unit, blend, smooth, window, line, seal, arc, ring, bolt
import imageio_ffmpeg
import metro, pack
ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
QA.mkdir(exist_ok=True)
AQUA='53efff'
ICE='cdefff'
BOLT='908bff'
EMBER='ff3052'
SUN='ffab39'
PEARL='ffffed'
MAGENTA='f55bff'
INK='130e2e'
L=V(-1,0,0)
R=-L
UP=V(0,1,0)
F=V(0,0,1)
BASE_GEOM=s.geometry

def geometry(name):
    if name=='block':return metro.geometry()
    return BASE_GEOM(name)

def city():
    g=s.Scene()
    g.geom('orb',V(0,3,0),V(55,48,55),'0a102a',61)
    g.geom('water',V(0,0,0),V(39,1,35),'25203b',12)
    metro.build(g)
    return g

# Rainwater is a shallow film on asphalt. Puddles, lane markings, the cut
# and both moving shadows are evaluated in street coordinates.
ROAD=r"""
    if(k>=90 && k<=99){
        // A spreading blackout runs across the shops after the shock front.
        float delay=length(P.xz-vec2(.31,-.37))*.023;
        float age=t-23.815-delay;
        float lamp=hash(floor(P.xy/vec2(3.7,2.01)));
        float blackout=smoothstep(.042,.264,age);
        float flicker=step(.74,hash(vec2(floor(19.*age),floor(P.x*.31))));
        h*=1.-blackout*(.586+.349*lamp-.197*flicker*(1.-smoothstep(.24,1.33,age)));
        h+=vec3(.634,.342,.789)*exp(-abs(age)*14.31);
        float push=length(P-vec3(0.,2.,0.));
        h+=mix(vec3(.039,.236,.64),vec3(.66,.081,.023),smoothstep(-.49,.49,P.x))*
             smoothstep(10.26,11.16,t)*(1.-smoothstep(12.81,13.64,t))*exp(-.094*push);
    }
    if(k==12){
        vec2 w=P.xz;
        vec2 g=gl_FragCoord.xy/resolution;
        vec2 grain=vec2(noise(w*23.21+t*.521),noise(w*vec2(4.,15.)-t*.52))-.5;
        float streak=noise(w*vec2(2.,21.)+grain*.135);
        float wet=smoothstep(.19,.78,fb(w*1.371));
        vec2 uv=vec2(g.x,1.-g.y)+grain*vec2(.006,.042)+vec2(.0,(streak-.45)*.032);
        vec3 ghost=texture(mirrorTex,clamp(uv,.001,.999)).rgb;
        vec3 asphalt=vec3(.023,.031,.073)*(.66+.31*streak+.53*grain.x);
        vec2 a=abs(w);
        float walk=(1.-smoothstep(2.51,2.576,a.x))*smoothstep(.31,.355,fract(.91*w.y+.3))*(1.-smoothstep(5.21,5.26,a.y));
        float lane=smoothstep(3.32,3.39,a.x)*(1.-smoothstep(.045,.075,abs(a.y-4.12)));
        lane+=smoothstep(3.11,3.21,a.x)*(1.-smoothstep(.057,.085,a.y))*smoothstep(.47,.52,fract(w.x*.33));
        asphalt+=vec3(.195,.22,.26)*walk*(.61+grain.y*.54);
        asphalt+=vec3(.37,.204,.054)*lane;
        float shade=1.;
        for(int i=0;i<2;i++){
            vec3 at=i==0?source0:source1;
            float d2=dot(w-at.xz,w-at.xz);
            float distance=length(P-at);
            shade*=1.-.836*exp(-d2/max(.31,at.y))*exp(-max(0.,at.y-.72));
            asphalt+=(i==0?vec3(.023,.153,.383):vec3(.394,.031,.079))*exp(-.77*distance);
        }
        h=(asphalt*(.56+.53*sh)+ghost*(.189+.436*wet+.126*pow(f,3.)))*shade;
        vec2 a0=w-magic.xz;
        h+=flare*(vec3(1.,.326,.304)*(.64-.62*blue)+vec3(.016,.282,.784)*blue)*fall(magic)*.991;
        for(int i=0;i<4;i++){
            vec4 rip=waves[i];
            float rh=length(w-rip.xy)-rip.z*4.68;
            h+=vec3(.195,.299,.419)*exp(-abs(rh)*14.)*rip.w*exp(-rip.z*2.44);
        }
        float rift=abs(w.y+.5+w.x*.214+.089*noise(w*3.91));
        if(t>27.47)h+=vec3(.814,.109,.147)*exp(-37.*rift)*(1.-smoothstep(27.58,29.681,t));
        fog*=.31;
    }
    if(k==12 && t>23.845){
        vec2 fissureP=P.xz-vec2(.31,-.736);
        float radius=length(fissureP)+.264*noise(1.86*fissureP);
        float theta=atan(fissureP.y,fissureP.x);
        float spot=1.-smoothstep(2.96,3.696,radius);
        float crack=abs(sin(9.*theta+.821*noise(4.*fissureP)));
        h*=1.-.336*spot;
        h+=vec3(.494,.03,.176)*spot*exp(-crack*14.5)*smoothstep(.434,1.83,radius);
    }
    if(k==103||k==104){
        // The pushing fronts refract like a stretched soap membrane.
        float grid=sin(P.y*7.4+t*1.65+sin(P.z*2.))*sin(P.x*5.+t);
        float bands=abs(fract(q.y*6.+.183*sin(t*3.+q.x*6.18))-.5);
        float fracture=exp(-78.*abs(fb(q.xy*4.6+q.z*2.1)-.493))*smoothstep(12.035,12.674,t);
        if(abs(dot(n,v))>.238 && bands>.011 && fracture<.25 && grid<.966)discard;
        h=C*(.921+.321*grid)+vec3(.444,.386,.536)*(pow(1.-abs(dot(n,v)),2.)+fracture);
        fog=.0;
    }
    if(k==67 && t<9.2)h=h.bgr*vec3(1.19,.55,.66);
    if(k==105){
        float rip=sin(37.*length(q.xz)+7.*t);
        float b=noise(12.*q.xz);
        float beads=smoothstep(.825,.96,b);
        h=mix(vec3(.017,.39,.734),vec3(.521,1.18,1.471),.28+.062*rip+.49*f+.4*beads);
        h+=vec3(.47,.74,.87)*smoothstep(.876,.989,length(q.xz));
    }
    if(k==106||k==107){
        vec2 p=q.xy*3.61+q.z*2.2;
        float lane=sin(13.*fb(p+t*.64)+q.y*6.7-t*4.4);
        h=C*(.339+1.42*pow(f,.76)+.389*lane)+vec3(.648,.711,.834)*pow(f,2.1);
        h+=vec3(1.239,.976,1.414)*smoothstep(.819,.994,lane)*pow(f,.33);
        if(k==107)h*=.41+.48*f;
    }
    if(k==108)h=C*(.98+.29*sin(t*14.19+q.y*11.))+vec3(.31,.28,.413)*pow(f,3.);
    if(k==109){
        h=C*(.81+.19*fleck)+vec3(.158,.046,.084)*pow(f,1.81);
    }
"""
NIGHT=r"""
vec3 atmosphere(vec3 ray){
    vec2 p=ray.xz/(.46+abs(ray.y));
    float storm=fb(p*4.3+t*.032);
    float rim=exp(-abs(ray.y)*4.21);
    vec3 sky=mix(vec3(.009,.013,.071),vec3(.096,.064,.228),storm);
    sky+=rim*mix(vec3(.06,.151,.31),vec3(.463,.057,.246),.5+.49*ray.x);
    vec3 lum=normalize(vec3(-.245,.398,-1.));
    float r=length(lum-ray);
    sky+=vec3(.743,.721,.926)*(.91*exp(-8.4*r)+1.-smoothstep(.061,.065,r))*(.91-.412*storm);
    sky+=vec3(.641,.28,1.)*smoothstep(23.13,23.831,t)*(1.-smoothstep(24.19,25.411,t));
    return sky;
}
"""
# Film pass. Per-scene impulse colours are triggered only at the intended
# contacts. Four different action phases share the same night palette.
GRADE=r"""
#version 330
uniform sampler2D img,dep,sunDepth,otherView;
uniform vec3 shutter;
uniform int handoff;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time,beat,play;
uniform bool twoBeat;
in vec2 st;
out vec4 outp;
float rand(vec2 v){return fract(sin(dot(v,vec2(55.121,31.18)))*43758.541);}
float pulse(float at,float width){return exp(-abs(play-at)*width);}
void main(){
    vec2 xy=st-.5;
    vec2 p=xy*vec2(1.7777778,1.);
    float r=length(p);
    float angle=atan(p.y,p.x);
    float z=texture(dep,st).x;
    float d=.07/(1.-z*.999);
    float blur=clamp(abs(1.-focal/d)*aperture-.563,.0,3.91);
    float shiver=pulse(2.752,9.)+pulse(3.361,7.)+pulse(7.42,10.)+pulse(13.05,9.)+pulse(15.72,9.)+pulse(20.84,7.)+pulse(23.897,5.);
    float sweep=pulse(4.35,9.)+pulse(4.96,11.)+pulse(5.60,12.)+pulse(6.32,13.)+pulse(6.94,12.)+pulse(14.05,11.)+pulse(14.91,11.);
    float rush=max(shiver,sweep)+.66*pulse(2.26,2.)+.441*pulse(18.23,6.)+.722*pulse(19.12,8.);
    float edge=smoothstep(.14,.734,r);
    vec2 uv=st-xy*(.083*shiver*edge);
    if(play>27.456&&play<27.878){
        float split=exp(-abs(play-27.52)*12.3);
        uv.x+=sign(p.y+.142-.029*p.x)*.0267*split;
    }
    vec3 hdr=textureLod(img,clamp(uv,.001,.999),blur).rgb;
    vec3 b=textureLod(img,uv,3.).rgb*.487+textureLod(img,uv,5.).rgb*.513;
    if(rush>.03){
        vec3 after=vec3(0.);
        for(int i=0;i<6;i++){
            vec2 at=uv-xy*(float(i)*.031*rush*edge);
            after+=textureLod(img,clamp(at,.001,.999),max(blur,.726)).rgb;
        }
        hdr=mix(hdr,after/6.,clamp(.77*edge*rush,0.,.87));
        vec2 n=vec2(angle*59.,r*2.-play*4.71);
        float lane=rand(floor(n.xx));
        float streak=(1.-smoothstep(.012,.146,abs(fract(n.x)-.5)))*step(.787,lane)*fract(n.y+lane);
        hdr+=vec3(.593,.716,.999)*edge*rush*streak;
        hdr.r+=edge*shiver*.157*textureLod(img,uv+xy*.035,1.).r;
    }
    vec3 c=hdr+.318*max(vec3(0.),b-.411)+.044*b*b;
    vec4 light=fromClip*vec4(st*2.-1.,2.*z-1.,1.);
    float shaft=texture(sunDepth,clamp(.5+.5*light.xy/light.w,.003,.997)).r;
    c+=vec3(.01,.021,.043)*min(1.,d*.054)*shaft;
    vec3 over=max(c-.746,vec3(0.));
    c=min(c,vec3(.746))+.254*(1.-exp(-over*3.92));
    c*=1.034-.257*dot(xy,xy);
    float grain=rand(floor(st*vec2(1741.,984.))+floor(play*24.));
    c+=.008*(grain-.5);
    float glow=clamp(flash,0.,.92);
    c=mix(c,vec3(.937,.924,1.),glow);
    float flashFrame=floor(play*60.+.002);
    if((flashFrame>=943.&&flashFrame<=949.) || (flashFrame>=1429.&&flashFrame<=1434.)){
        float luma=dot(hdr,vec3(.243,.661,.096));
        float j=mod(flashFrame,3.);
        float white=smoothstep(.51,.64,luma+.144*(grain-.5)+.05*sin(53.*angle+r*13.));
        float ink=smoothstep(.31,.48,luma)*(1.-white);
        vec3 sheet=mix(vec3(.013,.006,.064),vec3(.917,1.,1.),white);
        sheet=mix(sheet,vec3(.927,.025,.164),ink);
        if(j<.5)sheet=mix(sheet,1.-sheet,.67);
        c=mix(c,sheet,.862);
    }
    if(play>=27.456&&play<27.731){
        float a=play-27.471;
        float y=p.y+.142-.029*p.x-.013*a;
        float fine=.0021+.0016*sin(p.x*9.+tanh(a)*33.);
        float k=1.-smoothstep(.061,.228,a);
        float slit=exp(-abs(y)*103.)*k;
        c*=.26+.74*(1.-k);
        c+=vec3(.941,.047,.085)*slit*1.624;
        c+=vec3(1.)*k*(1.-smoothstep(fine,fine+.002,abs(y)));
    }
    if(handoff!=0){
        float u=shutter.x;
        float weight=sin(u*3.14159);
        vec2 lane=shutter.yz;
        vec2 delta=lane*vec2(.062,.097)*weight*weight;
        vec3 pan=vec3(0.);
        for(int i=-4;i<=4;i++)pan+=textureLod(img,clamp(st+float(i)*.27*delta,.001,.999),1.+weight*.994).rgb;
        c=mix(c,min(pan/9.,vec3(1.)),weight*weight*.779);
        if(handoff==2)c=mix(texture(otherView,st).rgb,c,clamp(u-1.4*u*(1.-u)*dot(lane,xy),0.,1.));
    }
    if(twoBeat&&beat>.1)c=mix(c,hdr,.01*time);
    outp=vec4(c,1.);
}
"""


def install():
    # Keep the library untouched on disk. Bind one new stage and clock to
    # this process; the imported geometry, puppet and three render passes
    # are shared with the earlier film.
    s.grove=city
    s.geometry=geometry
    s.animate=scene
    s.track_time=s.output_time=s.story_time=lambda x:x
    s.PULSE_START=99999
    s.INK_CUTS=(99998,99999)
    s.TRAVEL=()
    s.CUTS=tuple((frame/60,span,dx,dy) for frame,span,dx,dy in CUTS)
    s.POST=GRADE
    f=s.FRAG
    f=f[:f.index('vec3 atmosphere(')]+NIGHT+f[f.index('vec3 mascot('):]
    f=f.replace('if(playhead>2.39','if(playhead>32.39')
    f=f.replace('if(who==1 && playhead>13.925','if(who==1 && playhead>33.925')
    f=f.replace('if(who==0 && playhead>20.22','if(who==0 && playhead>30.22')
    f=f.replace('if(who==0 && playhead>21.064','if(who==0 && playhead>31.064')
    f=f.replace('if(k==41&&t>16.02&&t<19.833)','if(k==41&&t>36.02)')
    f=f.replace('if(k<43)h=mascot(h,q,k-40);','if(k<42)h=mascot(h,q,k-40);')
    f=f.replace('vec3 mist=mix(vec3(.313,.308,.558),vec3(1.01,.683,.593)','vec3 mist=mix(vec3(.092,.077,.229),vec3(.142,.109,.278)')
    f=f.replace('if(passid==0){if(k==61||k==85)',r"""
    // Cut in material space, then move both pieces independently. The cap
    // is its own lens mesh; the lower half has no second face.
    if(playhead>=27.47){
        if(k==41 && q.y<-.364)discard;
        if(k==42 && q.y>=-.364)discard;
    }
    if(passid==0){if(k==61||k==85||k==103||k==104)""")
    f=f.replace('if(k==62)fog*=.21;',ROAD+'\n'+metro.SURFACE+'\n    if(k==62)fog*=.21;')
    f=f.replace('if(k<42)h=mascot(h,q,k-40);',r"""
        if(k<42){
            if(t>13.047 && q.z>.4){
                vec2 bruise=q.xy-vec2(k==40?.587:-.58,-.173);
                float nick=abs(bruise.y-bruise.x*.54);
                float nicks=min(nick,abs(nick-.071));
                float abrasion=(1.-smoothstep(.005,.018,nicks))*(1.-smoothstep(.066,.156,abs(bruise.x)));
                h=mix(h,vec3(.018,.007,.056),.644*abrasion*smoothstep(13.047,13.15,t));
            }
            h=mascot(h,q,k-40);
        }
        """)
    s.FRAG=f
    s.VERT=s.VERT.replace('playhead>2.39','playhead>32.39')

def phase(t,a,b):return max(0.,min(1.,(t-a)/(b-a)))
def bell(t,at,width):return exp(-((t-at)/width)**2)
def aim(target,offset,lens=37.,bank=0.,iris=1.85):
    return target+offset,target,lens,bank,1.,iris

def rain(g,t,at,eye):
    # Fixed 3D rain lattice; looping drops slide through the frustum.
    hush=window(t,23.57,23.88,25.28,26.83)
    for j in range(224):
        depth=(j*.39171%1.)
        y=(j*.7193-.934*t)%1
        z=at[2]-4.75+depth*(4.75+.947*(eye[2]-at[2]))
        x=at[0]+((j*.618034+.089*y)%1.-.5)*19.
        p=V(x,at[1]+(y-.5)*11.4,z)
        if p[1]>.0:
            g.spark(p,.008+.006*depth,'88cfff',(.089+.237*depth)*(1.-.866*hush),3,1.446,11.72)
        elif -.21<p[1]<0.:
            g.spark(V(x,.017,z),.09,'99bdff',.393,3,0.,2.69)
    if t>7.42:
        for j in range(44):
            f=(t*.47+j*.6837)%1.
            q=at+V(8.*sin(2.4*j)+.77*cos(7.*f),5.72*f-1.8,5.*cos(j*9.2))
            g.spark(q,.012+.041*(j*.363%1.),SUN if j%3 else EMBER,.84*sin(pi*f),3,f,1.46)

def cast(g,t,j,p,*,stretch=1.,yaw=None,roll=0.,tilt=0.,shut=0.,anger=.91,mouth=.16,smile=None,look=.94,hands=.88,flap=0.,scale=1.,up=.0):
    # Blue starts on the left. Her expression stays collected until the cut.
    sign=1 if j else -1
    if yaw is None:yaw=sign*.783
    if smile is None:smile=.086 if j else .889
    return s.jelly(g,t,j,p,yaw,tilt,roll,max(.36,stretch),scale,(shut,anger,mouth,smile),
                   (.107*sign,up,look,0.),hands,flap)

def light(g,p,power=1.,blue=False):
    g.star=p;g.glow=power;g.flashlight=.936 if blue else .014

def trail(g,t,p,v,col,scale=1.,dim=.94):
    direct=unit(v)
    wing=unit(np.cross(direct,F))
    for j in range(65):
        f=(j*.61803+t*2.193)%1.
        a=j*2.4+f*2.814
        n=wing*cos(a)+F*sin(a)
        pin=p+(.792-.23*f)*n-f*scale*direct*3.76
        g.spark(pin,(.023+.052*(j*.341%1))*dim,col,dim*(1.-f)*1.52,3,math.atan2(v[1],v[0]),5.+13.*f)
    for j in range(5):
        a=j*2.3999
        n=wing*cos(a)+F*sin(a)
        length=(1.23+.574*sin(j*7.31+t*13.))*scale
        b=p+n*.717
        line(g,b,b-direct*length,.016*dim,col,108)
        line(g,b-direct*length,b-direct*length*1.66,.006*dim,PEARL,108)

def splinters(g,t,start,o,size=1.,tone=AQUA,spans=70,life=.91):
    dt=t-start
    if not 0<=dt<life:return
    p=smooth(life,life*.325,dt)
    for j in range(spans):
        a=j*2.39996
        v=V(cos(a),sin(a)+.43,.81*sin(2.14*a))*size*(3.7+8.41*(.271*j%1))
        q=o+v*dt-UP*dt*dt*7.21
        if q[1]<0:continue
        col=(tone,PEARL,'8f84f9',tone)[j%4]
        if j%3==0:
            r=.051*size*(.442+j*.147%1)*p
            if r>.002:g.geom('shard',q,V(.471,2.171,.818)*r,col,108,Z(a+8.42*dt)@Y(j+dt*5.2))
        g.spark(q,.069*size,col,1.023*p,3,a,2.91)
        g.spark(q-v*.046,.031*size,col,.722*p,3,a,5.31)

def impact(g,t,start,o,col=EMBER,size=1.):
    dt=t-start
    if not -.051<dt<.74:return
    snap=bell(t,start+.028,.077)
    if snap>.1:light(g,o,snap*1.117,col==AQUA)
    g.flash=max(g.flash,snap*.213)
    if dt>0:
        f=smooth(.41,.021,dt)
        if f>.003:
            g.spark(o,size*(.721+dt),col,f*1.45)
            for i in range(2):
                radius=(.204+dt*(8.+i*5.2))*size
                arc(g,o,radius,col if not i else PEARL,f,X(.728*i+t*.079),56,.073*f)
            for i in range(27):
                a=2.4*i
                d=V(cos(a),sin(a),sin(a*5.33)*.611)
                g.spark(o+d*(.183+dt*6.)*size,.076*size*f,col if i%2 else PEARL,1.32*f,3,a,3.1+5.42*i%4.)
        splinters(g,t,start,o,size*.807,col,49,.631)

def crater(g,t,x,z,start,size):
    age=t-start
    if age<0:return
    life=smooth(0.,.146,age)
    q=V(x,.029,z)
    g.ripple(q,age,1.34)
    for i in range(38):
        a=2.4*i
        d=V(cos(a),0,sin(a))
        p=q+d*(1.01+.398*(.133*i%1.))*size*life
        r=size*(.147+.143*(i*.728%1))
        p[1]+=.67*r*life
        if start>23 and p[2]>-.59:continue
        g.geom('stone',p,V(1.277,.817,.91)*r,'29243b',109,Y(-a)@Z(.843*life))
        if i%3==0:
            end=q+d*(1.4+2.69*(i*.723%1))*size*life
            mid=blend(p,end,.618)+V(.146*sin(a),0.,.24*cos(a))
            mid[1]=.035
            line(g,p,mid,.024*size,'fc3453',108)
            line(g,mid,end,.014*size,'fc3453',108)
        if age<1.72:
            v=(d*4.64+UP*(3.37+6.78*(i*.362%1.)))*sqrt(size)
            h=q+v*age-UP*age*age*7.74
            if h[1]>.01:
                g.geom('stone',h,V(.52,.41,.65)*r,'504464',109,Y(i+age*6.5)@Z(a+age*3.8))
            cloud=q+d*age*size*2.9
            cloud[1]=.226+.51*age
            g.spark(cloud,(.36+.76*age)*size,'a76d8b',.32*smooth(1.46,.067,age),6,a)

def seed(g,t,p,size,col,turn=0.,dark=False):
    if size<.011:return
    g.geom('orb',p,size,col,107 if dark else 106,Y(t*3.66+turn)@X(.54))
    for i in range(3):
        m=Z(turn+t*1.426+2.09*i)@X(1.154+.193*sin(i+t*3.))@Y(.24)
        ring(g,p,size*(1.18+.14*i),col if i%2 else PEARL,m)
        arc(g,p,size*(1.17+.14*i),col,.783,m,40,size*.057)
    g.spark(p,size*2.02,col,.683)
    for j in range(33):
        a=j*2.399+t*3.7
        d=V(cos(a),sin(a),sin(j*7.))
        f=(j*.618-t*1.26)%1.
        g.spark(p+size*(1.12+f)*d,size*.06,col,.873*(1.-f),3,a,3.09)

def beam(g,t,a,b,col,width=1.):
    v=b-a
    if np.linalg.norm(v)<.045:return
    line(g,a,b,width*.186,PEARL,108,'log')
    axis=unit(v)
    j=unit(np.cross(axis,F))
    for i in range(5):
        prev=a
        for h in range(1,38):
            f=h/37.
            angle=i*1.257-t*15.12+f*13.7
            p=a+f*v+(j*cos(angle)+F*sin(angle))*width*(.394+.142*sin(f*pi))*(sin(pi*f)**.47)
            line(g,prev,p,width*(.038+.018*sin(18.*f+t*11.)),col if i!=2 else ICE,108)
            g.spark(p,width*.205,col,.74)
            prev=p
    for j in range(9):
        f=(.111*j+2.16*t)%1.
        ring(g,a+f*v,width*(.642+.514*f),col,fit(v)@X(pi/2))
    g.spark(b,.634*width,PEARL,1.482)

def punch(g,t,j,body,target,factor,col):
    if factor<.014:return
    p=body+V(.547 if j else -.547,-.074,.408)
    end=blend(p,target,factor)
    line(g,p,end,.145*factor,col,44,'gem')
    g.geom('orb',end,V(.247,.228,.213)*factor,col,44)
    g.spark(end,.241*factor,col,.666)


def opening(g,t):
    charge=window(t,.055,1.611,1.755,2.16)
    recoil=bell(t,1.854,.241)
    guard=window(t,2.16,2.711,3.174,3.46)
    push=smooth(2.78,3.49,t)
    fly=smooth(3.341,4.35,t)
    blue=V(-9.61-.72*recoil+8.69*fly,.88+.113*sin(t*4.)+.459*charge+.32*fly,0)
    red=V(7.14+1.712*push-7.936*fly,1.011+.076*sin(4.*t)-.146*guard+.886*fly,0.)
    cast(g,t,1,blue,stretch=1.-.18*charge+.22*recoil,roll=-.102*charge+.226*recoil,yaw=.56+.46*recoil,
         mouth=.122+.486*recoil,hands=.26+1.059*charge,shut=bell(t,.721,.049),look=.77,flap=charge)
    cast(g,t,0,red,shut=.91*bell(t,2.821,.117),look=.92-.54*guard,stretch=1.-.25*guard,roll=.122-.318*guard,
         mouth=.54-.343*guard,yaw=-.687,smile=.886-.759*guard,flap=guard,hands=.284+guard)
    muzzle=V(-8.465,1.38,.384)
    shield=red+V(-1.036,.297,.092)
    if charge>.026:
        seed(g,t,muzzle,.583*charge,AQUA)
        for i in range(3):
            seal(g,t+3*i,muzzle+V(.26+i*1.328,0.,-.036),(.981+.42*i)*charge,False,Y(1.38),9)
        light(g,muzzle,charge,True)
    if 1.669<t<3.48:
        f=phase(t,1.684,2.75)
        head=blend(muzzle,shield,f**1.206)
        heat=window(t,1.674,1.878,3.116,3.479)
        beam(g,t,muzzle,head,AQUA,1.127*heat)
        if heat>.012:seed(g,t,head,.334*heat,AQUA)
        light(g,head,1.042*heat,True)
        for j in range(58):
            frac=(t*1.437+j*.679)%1.
            q=blend(muzzle,head,frac)+V(0,.81*cos(j*2.41),.893*sin(j*2.41))
            g.spark(q,.081*heat,ICE,1.121,3,0.,9.8)
    if guard>.016:
        seal(g,t,shield,1.816*guard,True,Y(-1.192),15)
        for j in range(6):
            a=1.0472*j+1.117*t
            ring(g,shield+Y(-1.192)@V(cos(a),sin(a),0.)*1.114*guard,.432*guard,SUN,Y(-1.192))
    impact(g,t,2.75,V(6.14,1.311,.27),AQUA,1.57)
    splinters(g,t,3.34,V(7.632,1.21,.066),1.47,EMBER,123)
    if t>3.341:
        trail(g,t,blue,R,AQUA,1.38)
        trail(g,t,red,L,EMBER,1.74)
    if t<45/60:
        target=V(-.76,1.571,0)
        return aim(target,V(-7.55+5.71*t,7.14-5.5*t,18.916-3.71*t),41.,.092-.137*t,1.34)
    if t<109/60:
        f=phase(t,.745,1.814)
        return aim(blue+V(.531,.102,.188),V(.871-1.186*f,.176-.421*f,4.564-.414*f),34.41,-.084+.142*f)
    if t<151/60:
        f=phase(t,1.814,2.514)
        target=blend(muzzle,shield,phase(t,1.684,2.75)**1.206)
        return aim(target,V(-3.47+.824*f,.15+.51*f,4.347-1.819*f),49.,-.127+.185*f)
    if t<207/60:
        return aim(red+V(-.547,.223,.0),V(-.615+1.864*guard,.467,5.376+.938*push),37.21,-.186*guard)
    return aim((blue+red)*.5,V(.735,2.517-1.783*fly,17.677-11.4*fly),40.,.109-.241*fly)

# Each key is the pair of centres seen in the same world space by both
# cameras. Hermite tangents are scaled down at actual contact frames.
FIGHTS=[
 (3.8,-5.58,1.13,5.67,1.37),(4.19,-2.441,1.52,2.45,1.27),
 (4.35,-.92,1.20,.92,1.32),(4.47,-.187,1.32,1.842,1.11),
 (4.795,.203,1.17,3.465,1.733),(4.96,.97,.99,2.704,1.12),
 (5.22,-2.517,1.68,1.116,.843),(5.436,-2.793,1.31,.337,1.111),
 (5.60,-1.794,1.18,-.09,.871),(5.828,-1.493,1.28,.742,2.89),
 (6.12,-1.14,1.31,.349,4.483),(6.32,-1.031,.922,.011,2.431),
 (6.518,-2.245,.64,1.253,2.235),(6.778,-2.12,2.751,1.145,2.08),
 (6.94,-.272,3.566,1.214,2.731),(7.212,1.795,5.128,3.269,2.773),
 (7.42,2.943,3.564,4.617,.575),(7.643,2.241,2.824,4.691,1.194),
 (7.963,.673,1.622,4.525,.846),(8.32,-.341,.745,4.677,1.077),
 (8.72,-2.641,2.762,4.184,1.13),(9.26,-3.51,.791,3.56,.816)]
DUEL2=[(13.47,-3.79,.9,3.855,.81),(13.83,-2.212,1.48,1.916,1.62),
       (14.05,-.878,1.186,.951,1.371),(14.303,-2.619,.788,.318,1.78),
       (14.63,-2.79,1.195,-.225,1.),(14.91,-1.33,1.296,.324,.861),
       (15.147,-2.035,.49,.694,1.428),(15.421,-1.55,.81,1.729,.964),
       (15.72,-.78,1.13,.928,1.07),(15.793,-.771,1.14,.928,1.07),
       (15.989,.562,1.23,3.982,2.81),(16.318,-1.35,.863,5.238,1.824),
       (16.556,-3.3,1.04,4.6,1.35)]
def fight_curve(keys,t):
    a=np.asarray(keys)
    i=int(np.clip(np.searchsorted(a[:,0],t)-1,0,len(keys)-2))
    f=phase(t,a[i,0],a[i+1,0])
    u=a[i,1:];v=a[i+1,1:]
    m=blend(u,v,f*.374+.626*f*f*(3.-2.*f))
    return V(m[0],m[1],.163*sin(t*6.9)),V(m[2],m[3],-.136*sin(t*6.9))

def melee(g,t,second=False):
    keys=DUEL2 if second else FIGHTS
    a,b=fight_curve(keys,t)
    attacks=[(14.05,0),(14.91,0),(15.72,1)] if second else [(4.35,1),(4.96,0),(5.60,1),(6.32,0),(6.94,1)]
    near=min(attacks,key=lambda hit:abs(t-hit[0]))
    stop=bell(t,near[0]+.026,.104)
    prep=bell(t,near[0]-.136,.107)
    crush=bell(t,7.42,.111)
    spring=window(t,15.04,15.25,15.445,15.788)
    for j,p in enumerate((b,a)):
        attack=j==near[1]
        tense=prep if attack else stop
        squash=(.24+.117*stop)*tense+(.258*crush if not j else .286*spring)
        tilt=(1 if j else -1)*(.164*prep-.18*stop)
        cast(g,t,j,p,roll=tilt,stretch=1.-squash+.129*bell(t,near[0]-.032,.086),yaw=(1 if j else -1)*(.762+.207*prep),
             shut=0. if attack else max(stop,.911*crush),mouth=(.328 if j else .6)+.253*tense,
             hands=.83+.39*prep,look=.798-.301*stop,flap=tense,up=.072)
        prior=fight_curve(keys,t-.052)[1-j]
        if np.linalg.norm(p-prior)>.152:
            trail(g,t,p,p-prior,AQUA if j else EMBER,min(1.526,np.linalg.norm(p-prior)*1.61),.861)
    for stamp,j in attacks:
        if abs(t-stamp)>.683:continue
        pa,pb=fight_curve(keys,stamp)
        contact=.5*(pa+pb)+F*.436
        c=AQUA if j else EMBER
        reach=window(t,stamp-.115,stamp-.006,stamp+.047,stamp+.192)
        punch(g,t,j,a if j else b,(a+b)*.5+F*.518,reach,c)
        impact(g,t,stamp,contact,c,1.742 if stamp==15.72 else .884)
        if reach>.18:
            arc(g,contact,.466+.42*reach,PEARL,reach,X(.941)@Y(.82),38,.047)
    at=(a+b)*.5
    if second:
        if t>15.19:
            h=window(t,15.192,15.649,15.794,16.057)
            p=a+V(.536,.113,.51)
            if h>.048:
                seed(g,t,p,.266*h,BOLT)
                for k in range(8):
                    r=k*2.4+t*3.11
                    bolt(g,t,p,p+V(cos(r),sin(r),.419*sin(r*2))*h*2.531,AQUA,.016,.24,k)
        if t<868/60:return aim(at,V(1.755,1.615,5.556),39.3,.107)
        if t<912/60:return aim(at,V(-1.176,-.316,4.753),41.6,-.13)
        if t<935/60:return aim(a+V(.181,.05,.175),V(1.29,.074,3.631),32.,.097)
        if t<954/60:return aim(at,V(-.437,.091,4.02),39.9,-.041)
        return aim(at,V(-1.426,.921,6.671+5.517*smooth(15.89,16.51,t)),38.,-.124)
    impact(g,t,7.42,V(4.61,.102,0),EMBER,1.743)
    if 8.166<t<9.055:
        f=phase(t,8.22,8.865)
        p=V(4.171-10.642*f,1.057-.337*f,.385)
        s.water_blade(g,t,p,L,1.18*window(t,8.166,8.292,8.76,9.055))
        trail(g,t,p,L,EMBER,1.145)
        g.ripple(V(p[0],.036,.284),.083,.872)
    if t<280/60:return aim(at,V(.929,-.317,5.221),38.6,-.118)
    if t<319/60:return aim(at,V(-1.363,.515,4.946),41.7,.146)
    if t<357/60:return aim(at,V(.669,1.573,5.233),41.7,-.224)
    if t<408/60:return aim(at,V(2.152,-.745,6.613),46.2,.091)
    if t<438/60:return aim(at,V(-2.456,2.112,5.712),37.,-.166)
    if t<475/60:
        return aim(V(4.413,1.057,.08),V(1.581,6.267-2.582*smooth(7.35,7.94,t),4.044),47.,.248)
    if t<504/60:return aim(b+V(-.176,.046,0),V(-1.341,.249,3.889),36.1,.07)
    return aim(at+UP*.458,V(1.757,.386,9.623),44.1,-.133)

def fields(g,t):
    left=V(-3.51,.973+.231*sin(4.1*t),0.)
    right=V(3.56,1.045+.214*cos(4.1*t),0.)
    collapse=smooth(12.407,13.134,t)
    force=window(t,11.147,11.5,12.794,13.122)
    dx=force*(.819*sin((t-11.154)*5.11)+.073*cos(79.*t))
    at=V(dx,1.749,0)
    for j,p in enumerate((right,left)):
        sign=1 if j else -1
        ready=window(t,9.008 if j else 9.736,9.569 if j else 10.296,12.741,13.366)
        press=force*max(0.,-dx*sign)
        p[1]+=.553*ready
        cast(g,t,j,p,yaw=sign*(.628+.186*force),roll=sign*(.038-.194*press),stretch=1.-.238*press,
             mouth=.153+.461*ready,smile=.074 if j else .978,look=.944-.296*ready,shut=.713*press+collapse*.527,
             hands=ready*1.19,flap=ready*.73)
        col=AQUA if j else EMBER
        if ready>.012:
            radius=(1.493+2.062*smooth(10.34,11.16,t)+.067*sin(35*t)*force)*ready
            radius*=1.-collapse*.588
            scale=V(radius+sign*dx,1.22*radius,1.053*radius)
            if scale[0]>.02:g.geom('orb',p,scale,col,104 if j else 103,Y(.0))
            seal(g,t*sign,p+V(.0,.241,-1.15),radius*.892,not j,Z(.187),12)
            seal(g,t*sign*.731,V(p[0],.07,.0),radius*.838,not j,X(pi/2),9)
            for k in range(12):
                angle=k*pi/6+sign*1.741*t
                q=p+V(.856*radius*cos(angle),.393*radius*sin(angle*2.5+t),.931*radius*sin(angle))
                g.geom('shard',q,V(.047,.345,.094)*ready,col,108,Y(angle)@Z(.473*sign))
    if force>.036:
        light(g,at,1.352,dx>0.)
        for j in range(7):
            a=j*2.399+t*.96
            bolt(g,t,at,at+V(.84*cos(a),4.86*sin(a),2.746*cos(3.*a))*force,PEARL,.023,.198,j)
        g.spark(at,1.511*force,MAGENTA,1.162)
    impact(g,t,11.15,V(.0,1.75,.0),MAGENTA,1.34)
    for j in (0,1):
        splinters(g,t,12.423+.09*j,V(-1.9+3.866*j,2.144,.03),1.371,EMBER if j else AQUA,139)
    s.blast(g,t,V(0,1.92,0),13.05,1.891)
    g.flash=.474*bell(t,13.083,.061)
    if t<587/60:return aim(left+UP*.102,V(1.047,-.162,4.83-.57*smooth(9.,9.75,t)),37.,-.147)
    if t<628/60:return aim(right+UP*.182,V(-1.063,.194,4.383),38.64,.119)
    if t<718/60:
        f=smooth(10.465,11.926,t)
        return aim(at+UP*.334,V(-5.532+9.441*f,6.316-5.878*f,14.296-1.977*f),43.17,.081-.156*f)
    if t<767/60:return aim(at+UP*.501,V(2.146,5.935,6.755),45.,-.129)
    return aim(V(0,1.703,0),V(.216,1.542,10.867+5.28*collapse),42.,.134*sin(21.*t)*force)


def ambush(g,t):
    flatten=window(t,18.105,18.328,18.494,18.781)
    jump=window(t,18.81,19.17,19.483,19.889)
    snare=window(t,19.785,20.112,20.781,21.105)
    blue=V(-3.3,1.04-.645*flatten+2.59*jump,.0)
    red=V(4.6,1.35+.11*sin(4.42*t),0.)
    cast(g,t,0,red,hands=.672+.484*snare,stretch=1.-.21*bell(t,20.9,.167),mouth=.845-.693*snare,
         yaw=-.682,look=.967-.61*snare,smile=.946-.84*snare)
    cast(g,t,1,blue,hands=.81+.311*snare,stretch=1.-.575*flatten+.217*jump-.138*snare,
         yaw=.642,roll=-.158*flatten+.243*jump-.188*snare,up=.29*flatten-.279*jump,
         mouth=.117+.379*snare,look=.976-.375*snare,shut=bell(t,18.352,.089))
    if 18.115<t<18.617:g.ripple(V(-3.3,.0,.0),t-18.115,.86)
    if 18.827<t<19.133:trail(g,t,blue,UP,AQUA,.741,.79)
    if 19.573<t<19.8:trail(g,t,blue,-UP,ICE,.712,.77)
    pack.draw(g,t)
    if snare>.001:
        p=blue+V(.72,.081,.32)
        seed(g,t,p,snare*.224,AQUA)
        light(g,p,1.027*snare,True)
        anchors=pack.targets(min(t,20.831))
        for j,root in enumerate(anchors):
            tension=smooth(19.962,20.128,t)
            for k in range(5):
                a=k*1.2566+3.497*t
                offset=V(.36*sin(a*3.),.939*cos(a),.874*sin(a))
                q=blend(p,root+offset,tension)
                bolt(g,t,p,q,ICE if k%2==0 else BOLT,.011,.088,j*5+k)
            if 20.105<t<20.888:
                for i in range(2):
                    ring(g,root,.974+.117*sin(16.*t+i),AQUA,X(.963*i)@Z(.697)@Y(-.763+.313*i))
        if t>20.127:
            bolt(g,t,anchors[0],anchors[1],BOLT,.026,.248,6)
    impact(g,t,20.84,V(.91,2.166,-.036),AQUA,1.894)
    if t<1031/60:return aim(red+V(-.163,.187,0),V(-1.267,-.192,3.89),36.,-.118)
    if t<1085/60:
        f=smooth(17.184,18.091,t)
        return aim(V(.97,2.632,0),V(1.913-2.561*f,1.576-2.141*f,11.341-1.483*f),40.9,.076-.111*f)
    if t<1125/60:return aim(V(-3.313,1.403,.0),V(-1.716,-.973,5.686),43.82,-.142)
    if t<1176/60:return aim(V(-3.181,2.23,.0),V(1.874,1.287,7.172),46.3,.138)
    if t<1234/60:return aim(V(-.951,2.107,-.033),V(-2.386,.399,8.873),42.7,-.048)
    return aim(V(.521,2.286,-.18),V(2.415,4.391,9.665),43.96,.109)

def nova(g,t):
    # Opposite poles orbit the empty intersection. Red launches a decoy
    # straight through the gap; Blue turns the orbit into a collapsing cage.
    launch=smooth(21.201,22.196,t)
    squeeze=smooth(22.585,23.208,t)
    fusion=window(t,23.019,23.281,23.838,24.141)
    burst=smooth(23.857,24.676,t)
    fall=smooth(24.274,25.431,t)
    centre=V(.31,3.176-.961*squeeze,-.36)
    blue=V(-3.3+.714*launch+1.074*burst,1.04+2.147*launch+.38*burst-2.581*fall,.04)
    red=V(4.6-.978*launch+4.872*burst,1.35+.815*launch+1.773*burst-3.085*fall,-.14-1.78*burst)
    cast(g,t,1,blue,stretch=1.-.193*fusion+.09*launch-.12*burst,tilt=-.128*launch,roll=.147*squeeze-.221*burst,
         hands=1.197*launch,shut=max(bell(t,21.676,.112),bell(t,23.935,.128)),mouth=.119+.623*fusion,look=.662)
    cast(g,t,0,red,stretch=1.-.236*burst,yaw=-.757,up=.192,tilt=-.207*launch,roll=-.66*burst,
         hands=.85+.303*burst,shut=bell(t,23.964,.164),smile=.82-.738*squeeze,mouth=.336+.356*squeeze,look=.98-.59*squeeze)
    size=window(t,21.255,21.921,23.067,23.327)
    if size>.01:
        theta=.43+(t-21.4)*1.866+squeeze*1.693
        radius=(2.214+.596*launch)*(1.-squeeze)
        for j in range(2):
            a=theta+pi*j
            p=centre+V(.98*cos(a),.72*sin(a),.692*sin(a*1.0+.29))*radius
            col=EMBER if j==0 else AQUA
            seed(g,t,p,size*(.64+.148*launch),col,theta+j)
            for k in range(3):
                prev=p
                for i in range(1,25):
                    b=a-.049*i
                    q=centre+V(.98*cos(b),.72*sin(b),.692*sin(b+.29))*radius+UP*(.083*k)
                    line(g,prev,q,.039*(1.-i/26.),col,108)
                    g.spark(q,.09,col,.822*(1.-i/26))
                    prev=q
            if j:light(g,p,1.039*size,True)
            if t>22.365:bolt(g,t,p,centre,col,.021,.11,j)
        if 22.078<t<23.168:
            q=blend(red,centre,smooth(22.078,22.858,t))
            beam(g,t,red+V(-.54,.037,.21),q,EMBER,.426)
    seal(g,t,blue+V(-.274,.192,-.711),1.454*window(t,21.324,21.915,22.831,23.231),False,Z(t))
    if fusion>.02:
        seed(g,t,centre,fusion*(1.128+.219*sin(t*27.)),MAGENTA,t)
        light(g,centre,1.797*fusion,True)
        for j in range(18):
            a=j*2.39996+t*2.
            p=centre+V(cos(a),.913*sin(a),sin(3.7*a))*(2.244+1.033*cos(t*8.7+j))
            bolt(g,t,centre,p,BOLT if j%2 else 'ffc6fd',.014,.226,j)
    if t>=23.849:
        dt=t-23.85
        s.blast(g,t,centre,23.85,2.796)
        splinters(g,t,23.85,centre,2.52,MAGENTA,151,1.594)
        light(g,centre,3.2*(1.-burst),True)
        wave=(1.-exp(-5.3*dt))*13.
        for j in range(5):
            arc(g,centre,wave*(.977-.113*j),ICE if j%2 else MAGENTA,1.024*(1.-fall),X(1.256+.062*j)@Y(.641*j),108,.221-.023*j)
        for j in range(97):
            a=j*2.4
            v=V(11.34*cos(a),4.39+8.21*sin(j*7.12),9.25*sin(a))
            p=centre+v*dt-UP*dt*dt*5.3
            if p[1]<0:continue
            mat=109 if j%3 else 108
            g.geom('block',p,V(.081,.44,.062)*(1.26+.293*cos(6.*j)),'48394c' if mat==109 else 'd887ff',mat,Z(a+dt*4.41)@Y(t+j))
            g.spark(p,.527,'c557ef',.462*(1.-fall))
        for j in range(66):
            a=2.4*j
            q=centre+V(cos(a),-.226+.553*sin(j*.19),sin(a))*wave*.593
            g.spark(q,1.47+dt*1.091,'736090' if j%3 else 'dd93f1',.714*(1.-fall),6,a)
        g.flash=.856*bell(t,23.942,.118)
    if t<22.:return aim(blue+V(.154,.227,0),V(1.662,-.321,4.61),36.3,-.111)
    if t<1377/60:
        phi=1.36*smooth(21.96,23.,t)-.7
        return aim(centre,V(sin(phi)*8.86,3.516*cos(phi*1.79),cos(phi)*9.52),45.7,phi*.187)
    if t<1415/60:
        return aim(centre,V(.639,.24,8.378-1.181*fusion),41.,.111)
    if t<1477/60:
        return aim(centre,V(-3.786,2.818+6.338*burst,11.81+7.218*burst),48.39,-.121+.174*burst)
    return aim(V(2.142,1.816,0),V(3.731,11.28-6.321*fall,13.417),43.,.041)

def split_actor(g,t,p):
    # A two-part solid. The severed surfaces are narrow ellipsoidal lenses.
    gap=smooth(27.678,28.49,t)
    slip=smooth(27.741,29.096,t)
    fall=smooth(28.58,29.14,t)
    hop=0. if t<29.14 else abs(sin((t-29.14)*12.44))*exp(-5.97*(t-29.14))
    compression=bell(t,29.158,.079)
    roll=.235*gap-.568*slip-.091*hop
    sy=.792*(1.-.192*compression+.066*hop)
    centre=p+V(-1.654*slip,.456*gap-.769*fall+.298*hop,.294*slip)
    shell=cast(g,t,1,centre,yaw=.171,roll=roll,tilt=-.045*gap,stretch=sy/.792,
               anger=.271,look=.338+.433*gap,hands=.184,mouth=.188+.236*gap,shut=.862*compression,smile=.027,up=.117)
    bottom=p+V(.986*slip,-.252*gap+.126*hop,-.112*slip)
    base=s.Rig(g,bottom,Y(.171)@Z(.054*gap)@s.S(.912+.079*gap,.792-.129*gap,.869+.069*gap))
    base.add(O,1.,'18b6fd',42,m='jelly')
    for obj in (shell,base):
        obj.add((0,-.364,0),(.998,.016+.047*gap,.998),'a2faff',105,m='orb')
        if .031<gap<.997:
            for i in range(16):
                a=i*2.399
                q=obj.world((.99*cos(a),-.363,.99*sin(a)))
                g.spark(q,.047,ICE,.72,1)
    if 27.68<t<28.911:
        for i in range(34):
            u=(i*.618+t*.926)%1.
            dt=t-27.68-.044*(i%11)
            if dt<0:continue
            a=i*2.399
            q=p+V(.651*cos(a),-.257,.679*sin(a))+V(1.344*cos(a)-.627,.32+1.395*u,1.335*sin(a))*dt-UP*3.01*dt*dt
            if q[1]>.025:
                r=.038+.052*u
                g.geom('drop',q,V(.88,1.312,.88)*r,ICE,44,Z(a))
    if t>=29.14:
        for q in (centre,bottom):
            g.ripple(q,t-29.14,1.295)
        splinters(g,t,29.14,V(centre[0],.025,.07),.313,AQUA,29,.562)

def ending(g,t):
    blue=V(-1.512,.876,.04)
    red=V(7.17,.934,-1.21)
    cue=smooth(26.27,26.92,t)
    shock=window(t,26.993,27.279,27.468,27.794)
    for j in range(87):
        a=j*2.4
        u=(t*.271+j*.415)%1.
        p=V(8.971*cos(a),.11+u*2.961,-3.91+2.129*sin(a))
        g.spark(p,1.016+u*1.472,'604561',.355*(1.-u),6,a)
    for j in range(100):
        a=j*2.39996
        q=V(10.67*cos(a),.091,.51+3.675*sin(j*.783))
        g.geom('block',q,V(.115,.086,.347)*(.618+.711*cos(j)**2),'463749',109,Y(j*.372)@Z(.213))
        if j%4==0:g.spark(q+UP*.182,.18,SUN,.673,1)
    cast(g,t,0,red,yaw=-.627,roll=.155-.086*cue,tilt=.169-.254*cue,stretch=.829+.161*cue,
         shut=1.-cue,anger=.724,look=.658,smile=.258+.707*cue,mouth=.217+.379*cue,hands=1.072*cue)
    if t<27.47:
        cast(g,t,1,blue,yaw=.171,roll=0.,stretch=1.,look=.986-.698*shock,anger=.922-.681*shock,
             hands=.184,mouth=.069+.175*shock,shut=bell(t,26.268,.084),smile=.412*(1.-cue))
    else:split_actor(g,t,blue)
    if 26.36<t<27.506:
        p=red+V(-1.02,-.413,.494)
        for i in range(3):
            w=window(t,26.361+.11*i,26.681+.092*i,27.379,27.5)
            extent=V(.831-.12*i,.017+.069*i,.096)*w
            pivot=p+V(0,.102*i,.041*i)
            line(g,pivot-extent,pivot+extent,.017,EMBER,108)
            g.spark(pivot,.211,EMBER,w,1)
        light(g,p,cue*.82)
    if 27.454<t<27.948:
        p=blue+V(0.,-.252,.09)
        for i in range(7):
            w=window(t,27.454,27.489,27.534,27.763+.026*i)
            d=V(15.6,.438+.089*i,-2.979)
            q=p+V(.0,.015*i-.028,.058*i)
            line(g,q-d,q+d,.017*w,PEARL if i==2 else EMBER,108)
        splinters(g,t,27.47,p,.562,PEARL,52,.427)
    if t<26.3:
        f=smooth(25.45,26.29,t)
        return aim(blue+V(.873,.331,0),V(2.35-1.431*f,.579,6.628-1.396*f),35.97,.032)
    if t<1619/60:return aim(red+V(-.32,.064,0.),V(-1.36,.191,3.86-.76*cue),35.4,.133)
    if t<1659/60:
        return aim(blue+V(.039,.032,.112),V(.627,.096,3.81-.557*shock),32.24,-.039+.075*shock)
    f=smooth(27.65,29.972,t)
    at=blue+V(-.23*f,.106-.159*f,.064)
    return aim(at,V(.813+.446*f,.756+1.217*f,4.217+1.742*f),37.1,.107-.137*f,1.915)


# A few cuts are instantaneous on physical contact. Others interpolate the
# two live cameras through short, directional handoffs.
CUTS=[(45,.087,.61,.082),(109,.075,.863,-.087),(151,.061,.67,.124),(207,.092,-.62,.18),
      (238,.065,.567,.03),(280,.051,-.72,.21),(319,.064,.64,.05),(357,.061,.07,.81),
      (408,.072,.837,.249),(438,.061,.096,-.94),(475,.072,.476,.24),(504,.054,-.84,.016),
      (550,.074,.588,.217),(587,.054,.876,.01),(628,.082,-.766,.212),(718,.089,.66,.41),
      (767,.075,-.43,.124),(810,.105,.66,.06),(868,.052,-.81,.148),(912,.063,.671,.11),
      (935,.053,.711,.143),(954,.057,.946,.08),(994,.081,-.812,.23),(1031,.079,.7,-.179),
      (1085,.059,-.936,-.132),(1125,.062,.167,-.706),(1176,.073,.37,.543),(1234,.06,-.413,.297),
      (1272,.067,.69,.263),(1320,.078,.167,.684),(1377,.09,.674,.083),(1415,.066,.776,.037),
      (1477,.128,.622,.481),(1527,.123,.712,.144),(1578,.092,.744,.112),(1619,.068,-.781,.203),
      (1659,.051,-.183,-.61)]
# Each boundary is snapped to the same frame as its camera to avoid interpolation
# into the far rig on fractions of a frame.
def scene(t):
    g=s.Scene()
    g.bore=0.;g.spine=None
    g.flame=g.ice=V(0,-99,0)
    g.star=V(0,0,0);g.glow=.0;g.flashlight=.0;g.flash=.0
    if t<238/60:rig=opening(g,t)
    elif t<550/60:rig=melee(g,t)
    elif t<13.5:rig=fields(g,t)
    elif t<994/60:rig=melee(g,t,True)
    elif t<21.2:rig=ambush(g,t)
    elif t<25.45:rig=nova(g,t)
    else:rig=ending(g,t)
    if t>=7.42:crater(g,t,4.61,.0,7.42,1.05)
    if t>=23.85:crater(g,t,.31,-.732,23.85,2.11)
    if 7.91<t<8.39:g.flashlight=.02
    eye,at,lens,bank,focal,ap=rig
    rain(g,t,at,eye)
    for when,power in [(2.75,.103),(3.36,.084),(4.35,.064),(4.96,.091),(5.6,.06),(6.32,.129),(6.94,.08),
                       (7.42,.217),(11.15,.111),(12.42,.069),(13.05,.21),(14.05,.062),(14.91,.066),(15.72,.164),
                       (18.38,.072),(19.24,.076),(20.84,.178),(23.85,.274),(27.47,.051),(29.14,.043)]:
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
    ap.add_argument('--crf',type=int,default=19)
    ap.add_argument('--first',type=int,default=0)
    ap.add_argument('--end',type=int,default=1800)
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
        '-preset','veryfast','-pix_fmt','yuv420p','-crf',str(args.crf),'-maxrate','26400k','-bufsize','32000k',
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
