"""Camera, impact, lighting and geometry helpers for the stage."""
import math
from math import pi, sin, cos, exp, sqrt
import numpy as np
import slime as s
from slime import V, O, I, X, Y, Z, fit, unit, blend, smooth, window, line, seal, arc, ring, bolt
import metro
AQUA='53efff'
ICE='cdefff'
BOLT='908bff'
EMBER='ff3052'
SUN='ffab39'
PEARL='ffffed'
MAGENTA='f55bff'
L=V(-1,0,0)
R=-L
UP=V(0,1,0)
F=V(0,0,1)
BASE_GEOM=s.geometry


def geometry(name):
    if name=='block':return metro.geometry()
    return BASE_GEOM(name)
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


def install():
    # Keep the library untouched on disk. Bind one new stage and clock to
    # this process; the imported geometry, puppet and three render passes
    # are shared with the earlier film.
    s.geometry=geometry
    s.track_time=s.output_time=s.story_time=lambda x:x
    s.PULSE_START=99999
    s.TRAVEL=()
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
