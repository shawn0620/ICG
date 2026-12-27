"""Slime Duel. A self-contained OpenGL 3.3 film, Y up, characters look along local +Z."""
import realm
import caldera
import updraft
import vortex
from timing import clash_frame, flow_offset
import numpy as np, moderngl as gl, imageio_ffmpeg as iof, subprocess, sys, os, argparse
from math import pi, cos, sin, atan2, sqrt, exp, radians, floor
from pathlib import Path
from PIL import Image
BASE=Path(__file__).resolve().parent
os.chdir(BASE)
Path('qa').mkdir(exist_ok=True)
V=lambda *p:np.array(p,dtype='f')
S=lambda *p:np.diag(p if len(p)==3 else (p[0],)*3).astype('f')
I=S(1.)
O=V(0,0,0)
# Original animation keys and their playback times. Render the entire scene
# (including the shader clock) at each pose, including both live views during a cut.
BEATS=np.array([[0,0],[1.5,1.5],[2.35,2.08],[3.67,3.13],[4.92,4.12],[7.18,6.38],[8.95,8.95],[9.73,9.73],[13.917,13.267],[19.61,18.96],[19.913,19.45],[20.23,20.23],[30,30]],dtype='f8')
def story_time(seconds):
    return float(np.interp(seconds,BEATS[:,1],BEATS[:,0]))
def screen_time(key):
    return float(np.interp(key,BEATS[:,0],BEATS[:,1]))

# Physical playback time -> time on the original camera tracks. The blade's
# acceleration and the particle simulation share that same source clock.
PULSE_START = 1152
PULSE_STEP = 5
IMPACTS = tuple(PULSE_START + PULSE_STEP*i for i in range(5))
RETIME = np.array([(0,0),(6.25,6.25),(9.73,8.78),(19.45,18.50),
                   (20.23,IMPACTS[0]/60),(20.516,IMPACTS[-1]/60),
                   (21.353,1213/60),(22.114,1349/60),
                   (23.97,23.97),(30,30)],dtype='f8')

def track_time(seconds):
    return float(np.interp(seconds,RETIME[:,1],RETIME[:,0]))

def output_time(seconds):
    return float(np.interp(seconds,RETIME[:,0],RETIME[:,1]))

def X(t):
    c,s=cos(t),sin(t)
    return V([1,0,0],[0,c,-s],[0,s,c])
def Y(t):
    c,s=cos(t),sin(t)
    return V([c,0,s],[0,1,0],[-s,0,c])
def Z(t):
    c,s=cos(t),sin(t)
    return V([c,-s,0],[s,c,0],[0,0,1])
def unit(q):return q/max(np.linalg.norm(q),1e-8)
def fit(q):
    y=unit(q)
    x=unit(np.cross(y,V(0,0,1) if abs(y[2])<.95 else V(1,0,0)))
    return np.array([x,y,np.cross(x,y)]).T
def smooth(a,b,t):
    k=min(1,max(0,(t-a)/(b-a)))
    return k*k*(3-2*k)
def window(t,a,b,c,d):return smooth(a,b,t)*smooth(d,c,t)
def blend(a,b,f):return a+(b-a)*f
def cam(eye,at,lens,bank=0,ortho=0):
    back=unit(eye-at);right=unit(np.cross(V(0,1,0),back))
    m=np.eye(4,dtype='f')
    m[:3,:3]=Z(bank)@np.array([right,np.cross(back,right),back])
    m[:3,3]=-m[:3,:3]@eye
    k=1/np.tan(radians(max(lens,1)/2))
    p=V([k*.5625,0,0,0],[0,k,0,0],[0,0,-1.002002,-.14014],[0,0,-1,0])
    if ortho:p=np.diag([1/ortho,1/ortho,-1/28,1]);p[2,3]=-.43
    return (p@m).astype('f')

def spell_mesh(shape):
    # Indexed, curved, two-sided maple lamina or a closed, lens-section water blade.
    n,m=(384,22) if shape=='maple' else (24,128)
    u,v=np.meshgrid(np.arange(n+1)/n,np.arange(m+1)/m)
    a=2*pi*u
    if shape=='maple':
        def radius(a):
            dr=np.abs((a+pi)%(2*pi)-pi)
            r=.194+.168*np.cos(a)
            for theta,width,reach in [(0.,.46,1.11),(.743,.441,.969),(1.513,.491,.745),(2.27,.435,.376)]:
                f=np.maximum(0.,1.-abs(dr-theta)/width)
                r=np.maximum(r,reach*(.234+.627*f**.88+.139*f**6.3))
            return r*(1.+.027*np.sin(41*a)+.019*np.cos(79*a))
        r=radius(a)*(.001+v*.999)
        x=r*np.sin(a)
        z=-r*np.cos(a)
        y=.14*x**2+.079*z**2+.07*x*z+.041*np.cos(8*a)*r+.012*np.sin(22*a)*r*r
    else:
        x=2.*v-1.
        f=np.maximum(.0001,1.-x*x)
        y=-.53*x*x + (.092*np.cos(a)-.065)*f**.81
        z=.047*np.sin(a)*f**.744
    p=np.stack([x,y,z],axis=-1)
    dv,du=np.gradient(p,axis=(0,1))
    du[:,0]=du[:,-1]=.5*(p[:,1]-p[:,-2])
    normal=np.cross(du,dv)
    if shape=='maple':normal*=-1
    normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1.e-9)
    idx=(np.arange(m)[:,None]*(n+1)+np.arange(n)).reshape(-1,1)+np.array([0,1,n+1,1,n+2,n+1])
    return np.dstack([p,normal]).astype('f'),idx.astype('i')


def geometry(shape):
    if shape in vortex.GEOMETRY:return vortex.geometry(shape)
    if shape in ('bore','spine'):
        # Orthogonal periodic coordinates, decoded by the shared vertex shader.
        n,m=(192,64) if shape=='bore' else (52,48)
        u,v=np.meshgrid(np.arange(n+1)*2*pi/n,np.arange(m+1))
        if shape=='bore':
            p=np.stack([np.cos(u),np.sin(u),2*pi*v/m],-1)
        else:
            p=np.stack([v,np.cos(u),np.sin(u)],-1)
        normals=np.zeros_like(p);normals[:,:,1]=1.
        idx=(np.arange(m)[:,None]*(n+1)+np.arange(n)).reshape(-1,1)+np.array([0,n+1,1,1,n+1,n+2])
        return np.dstack([p,normals]).astype('f'),idx.astype('i')
    if shape in ('maple','sickle'):return spell_mesh(shape)
    # Rings and surface patches are indexed. Slimes use a fuller, flatter base.
    if shape=='halo':
        u,v=np.meshgrid(np.arange(97)/96*2*pi,np.arange(9)/8*2*pi)
        ring=1.+.012*np.cos(v)
        verts=np.stack([np.cos(u)*ring,np.sin(u)*ring,.012*np.sin(v),
                        np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)],-1)
        idx=(np.arange(8)[:,None]*97+np.arange(96)).reshape(-1,1)+np.array([0,1,97,1,98,97])
        return verts.astype('f'),idx.astype('i')
    n,m={'comet':(54,34),'jelly':(100,72),'drop':(24,16),'bud':(32,24),'head':(96,64),'orb':(32,20),'gem':(14,10),'bead':(10,7),'fine':(54,40),'star':(110,28),'leaf':(16,12),'thorn':(20,9),'stone':(12,8),'shard':(6,3),'crown':(192,16),'geyser':(144,84),'water':(368,256),'petal':(26,18),'log':(17,5)}[shape]
    u,v=np.meshgrid(np.arange(n+1)/n,np.arange(m+1)/m)
    a=2*pi*u;b=pi*(v-.5);sn=np.sin;cs=np.cos
    x,y,z=cs(a)*cs(b),sn(b),sn(a)*cs(b)
    if shape=='jelly':
        a2=1.-.208*y+.054*cs(6*a)*np.exp(-((y+.64)/.254)**2)
        x*=a2;z*=a2
        y=np.where(y<-.42,-.42+.58*np.tanh((y+.42)*2.37),y)
    if shape=='comet':
        size=1+.061*sn(7*x+11*y)*cs(10*z-7*x)+.03*sn(18*x+13*z)+.045*cs(19*y-11*z)
        x*=size;y*=size;z*=size
    if shape=='drop':
        x*=.88-.47*y;z*=.88-.47*y
    if shape=='head':
        x*=1+.137*np.exp(-((y+.32)/.435)**2)
        z*=1+.062*np.exp(-((y+.22)/.45)**2)
    if shape=='bud':
        # Rounded, slightly recurved horn. A broad base blends into the forehead.
        x*=1-.32*y
        z=z*(1-.32*y)-.51*y*y
    if shape=='water':x,y,z=2*u-1,v*0,2*v-1
    if shape=='geyser':
        curl=a-3.26*v-.41*sn(6.*v)
        r=(.724+.711*(1-v)**5+.163*v**4+.194*cs(6*curl)+.072*sn(13*curl+9*v)+.096*cs(3*a+21*v))
        r*=1.-.982*np.maximum(0,(v-.934)/.066)**2
        x,z=cs(a)*r-.423*v*v,sn(a)*r
        y=v*(1+.074*v**4*sn(9*a+.718*sn(6*a)))
    if shape=='crown':
        # A continuous, irregular rim folds back onto the lake. Neighbours share vertices.
        lobes=(.5+.5*cs(11*a+.58*sn(5*a)))**1.72
        edge=.38+.24*lobes+.104*sn(7*a+.7)+.079*cs(3*a)
        r=.71+.126*v+.49*v*v+.105*sn(6*a)*v
        x,z=cs(a)*r,sn(a)*r
        y=v*edge+.054*sn(pi*v)*sn(5*a)
    if shape=='star':
        r=(.82+.21*cs(a*5-pi*.5)-.037*cs(a*10-pi))*(1-.35*sn(b)**2)*cs(b)
        x,y,z=r*cs(a),r*sn(a),sn(b)*.44
    if shape in ['leaf','petal']:
        x*=.83+.26*y
        z=z*.17+.31*y*y+.17*x*x
    if shape=='thorn':
        x=cs(a)*(1-v)**.82;z=sn(a)*(1-v)**.82;y=2*v-1
    if shape=='shard':
        r=np.array([0,1,.8,0])[:,None];x=cs(a)*r;z=sn(a)*r;y=2*v-1
    if shape=='log':
        r=(1+.08*cs(7*a)+.12*cs(4*a))*(1-v*.25)
        x=r*cs(a);z=r*sn(a);y=2*v-1
    if shape=='stone':
        r=1+.14*cs(a*3)*cs(b)*sn(5*b+a*2)
        x*=r;z*=r;y*=r
    p=np.stack([x,y,z],axis=-1)
    dv,du=np.gradient(p,axis=(0,1))
    if n>2:du[:,0]=du[:,-1]=.5*(p[:,1]-p[:,-2])
    normal=np.cross(dv,du)
    if shape not in ('thorn','shard','log','water','crown','geyser'):
        normal[0]=p[0]-p[m//2].mean(axis=0);normal[-1]=p[-1]-p[m//2].mean(axis=0)
    if shape=='star':normal[1:-1]*=-1
    if shape=='thorn':normal[-1]=[0,1,0]
    if shape=='shard':
        normal[0]=[0,-1,0];normal[-1]=[0,1,0]
    normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),.000001)
    idx=(np.arange(m)[:,None]*(n+1)+np.arange(n)).reshape(-1,1)+np.array([0,n+1,1,1,n+1,n+2])
    if shape in ('stone','shard'):
        q=p.reshape(-1,3)[idx.reshape(-1,3)]
        normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),.00001)
        return np.hstack([q.reshape(-1,3),np.repeat(normal,3,axis=0)]).astype('f'),np.arange(idx.size,dtype='i')
    return np.dstack([p,normal]).astype('f'),idx.astype('i')
pal={}
def rgb(c):
    if c not in pal:pal[c]=tuple(i/255 for i in bytes.fromhex(c))
    return pal[c]
class Scene:
    def __init__(self):
        self.parts={};self.sparks=[];self.ripples=[];self.actors=[];self.mood=np.zeros((3,4),'f');self.gaze=np.tile(V(0,0,1,0),(3,1));self.eclipse=0.
    def geom(self,shape,pos,size,c,tag=0,R=I):
        A=R*size
        self.parts.setdefault(shape,[]).append((*A[:,0],*A[:,1],*A[:,2],*pos,*rgb(c),tag))
    def spark(self,p,size,c,power=1,mode=0,angle=0,ratio=1):
        self.sparks.append((*p,size,*rgb(c),power,mode,angle,ratio,0.,0.,0.,0.))
    def launch(self,p,v,age,size,c,power,kind=4):
        self.sparks.append((*p,size,*rgb(c),power,kind,0.,1.,*v,age))
    def ripple(self,p,age,strength):
        if -.001<age<1.75:self.ripples.append((p[0],p[2],age,strength))
class Rig:
    def __init__(self,g,p=O,r=I):
        self.g=g;self.p=p;self.r=r
    def world(self,p):return self.p+self.r@p
    def joint(self,p,R=I):return Rig(self.g,self.world(p),self.r@R)
    def add(self,p,s,c,k=1,r=I,m='orb'):
        self.g.geom(m,self.world(p),s,c,k,self.r@r)
    def span(self,a,b,w,c,k=1,m='gem',l=1.05):
        a,b=V(*a),V(*b);d=b-a
        self.add((a+b)*.5,(w,l*.5*np.linalg.norm(d),w),c,k,fit(d),m)
    def chain(self,pts,width,c,k=1):
        for j,p in enumerate(pts):
            self.add(p,width[j],c,k,m='gem')
            if j:
                self.span(pts[j-1],p,(width[j]+width[j-1])*.5,c,k,l=1.45)


VERT="""#version 330
in vec3 point,normal,col0,col1,col2,origin;
in vec4 tint;
out vec3 P,N,C,q,localView;
uniform vec3 eye;
flat out int k;
uniform float bore,playhead;
uniform vec4 spine[49];
uniform mat4 vp;
uniform float t,flowTime;

uniform vec4 waves[4];
void main(){
    mat3 m=mat3(col0,col1,col2);
    k=int(tint.w+.5);
    q=point;
    P=m*q+origin;
    localView=(k>=40&&k<=42)?inverse(m)*(P-eye):vec3(.0,.0,-1.);
    N=normalize(transpose(inverse(m))*(normal+vec3(.0000001)));
    if(k==5)P.x+=.056*sin(origin.x*2.+origin.z+t*1.8)*(.5+q.y*.5);
    C=tint.rgb;
    if(k==12){
        if(playhead>2.39&&playhead<4.47){
            vec2 at=P.xz-spine[0].xz;
            float age=clamp(-at.x*.154,0.,1.);
            float wake=abs(at.y)-(.236+age*1.84);
            float force=exp(-age*2.2)*smoothstep(-.63,.716,-at.x)*(1.-smoothstep(.8,1.,age));
            force*=smoothstep(2.39,2.63,playhead)*(1.-smoothstep(4.217,4.47,playhead));
            P.y+=force*(.354*exp(-wake*wake*12.)-.171*exp(-at.y*at.y*1.72));
        }
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            float d=length(P.xz-w.xy)-w.z*2.8;
            P.y+=.074*w.w*exp(-4.*d*d-1.5*w.z)*sin(12.*d);
        }
    }
    if(k>=40&&k<=43){
        float f=pow(.5+.5*q.y,1.7);
        float w=sin(6.45*t+q.y*4.+float(k));
        P+=m*vec3(.046*w*f,.038*(1.-q.y*q.y)*sin(q.x*5.+t*6.)*f,.029*w*f);
    }
    if(k==40 && playhead>20.977 && playhead<21.227){
        // Pull just the lower right flank back from the blade plane.
        // Differentiate this displacement to bend highlights with the gel.
        vec3 up=vec3(-.43589,.9,0.);
        vec3 across=vec3(.9,.43589,0.);
        vec3 plane=up-vec3(0.,0.,.119);
        vec3 r=P-origin;
        float squeeze=smoothstep(20.995,21.037,playhead)*(1.-smoothstep(21.067,21.114,playhead));
        float returnTime=max(0.,playhead-21.104);
        squeeze-=.27*exp(-23.*returnTime)*sin(54.*returnTime)*(1.-smoothstep(21.177,21.227,playhead));
        float f=clamp((-dot(r,plane)-.242)/.559,0.,1.);
        float flank=f*f*(3.-2.*f);
        float a=dot(r,across)-.211;
        float wave=exp(-a*a/.124);
        float pull=.062+.226*wave;
        float k1=squeeze*pull;
        vec3 gradient=-k1*(6.*f*(1.-f)/.559)*plane
                     -squeeze*flank*(.452/.124)*a*wave*across;
        P+=up*(k1*flank);
        N=normalize(N-gradient*dot(up,N)/max(.16,1.+dot(up,gradient)));
        localView=inverse(m)*(P-eye);
    }
    if(k==47){
        // A closed, variable inner-radius torus. The opening is also present
        // in the depth and reflection passes. The local Z axis runs down the bore.
        float ca=point.x,sa=point.y,u=point.z;
        float inner=.002+.523*bore;
        float radius=inner+(.5+.5*cos(u))*(1.-inner);
        float z=sin(u);
        float ripple=.018*sin(7.*atan(sa,ca)-7.*t)+.012*cos(11.*atan(sa,ca)+9.*t);
        float width=1.-.079*sa+(.5+.5*cos(u))*ripple;
        vec3 surface=vec3(ca*radius*width,sa*radius,z);
        P=origin+m*surface;
        vec3 normalRing=vec3(ca*cos(u)/width,sa*cos(u),sin(u)*.5*(1.-inner));
        N=normalize(transpose(inverse(m))*normalRing);
        q=vec3(surface.x*(1.+.598*bore),(surface.y-.735*bore)*(1.+1.391*bore),z);
    }
    if(k==71){
        int i=int(point.x+.5);
        vec4 node=spine[i];
        vec3 tangent=normalize(spine[max(i-1,0)].xyz-spine[min(i+1,48)].xyz);
        vec3 side=normalize(cross(tangent,vec3(0.,1.,0.)));
        vec3 up=cross(side,tangent);
        vec3 normalTube=point.y*up+point.z*side;
        float r=node.w*(1.+.035*sin(2.68*float(i)-5.12*t));
        P=node.xyz+r*normalTube;
        N=normalTube;
        q=vec3(point.x/48.,point.yz);
    }
    if(k==68){
        // A tapered, twisting discharge. The tail contracts without a flat cap.
        float h=.5+.5*q.y;
        float turn=8.9*h-22.4*t;
        vec2 curl=vec2(cos(turn),sin(turn));
        vec2 jet=q.xz*(.577+.365*h+.16*sin(25.*h-t*34.))+.371*curl*sin(3.14159*h);
        P=m*vec3(jet.x,q.y,jet.y)+origin;
    }
    if(k==24){
        P.y+=.056*sin(P.x*14.-t*27.+4.*P.z)*(.91+.76*q.x);
        P.z+=.059*cos(P.x*13.-t*25.+4.*P.y);
    }
    if(k==17)P.x+=.024*sin(t*3.+point.y*5.);
    gl_Position=vp*vec4(P,1);
}
"""
FRAG="""#version 330
in vec3 P,N,C,q,localView;
uniform vec4 pockets[44];
flat in int k;
uniform mat4 lightspace;
uniform vec3 eye,sun,magic,red,ice,source0,source1;
uniform vec4 waves[4];
uniform float t,shock,flare,blue,playhead,flowTime;
uniform int passid;
uniform vec2 resolution;
uniform sampler2D shadowTex,mirrorTex;
out vec4 pixel;
float hash(vec2 p){vec3 q=fract(p.xyx*vec3(.11369,.1031,.13787));q+=dot(q,q.yzx+19.19);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float occ(vec3 n){
    vec3 u=(lightspace*vec4(P+.012*n,1)).xyz*.5+.5;
    if(any(greaterThan(abs(u.xy-.5),vec2(.496))))return 1.;
    float r=0.;
    for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
        r+=smoothstep(-.0008,.0008,texture(shadowTex,u.xy+vec2(x,y)*.00072).r-u.z+.00051);
    return .35+r*(.65/9.);
}
float fall(vec3 pos){return 1./(.7+dot(pos-P,pos-P));}

// Coordinates are local to each deforming mesh. Mood contains blink, brow,
// mouth opening and smile, while gaze contains aim, pupil radius and charge.
uniform vec4 mood[3],gaze[3];
uniform sampler2D behind;
uniform mat4 vp;
uniform float eclipsed;
float disc(vec2 uv,float rad){return 1.-smoothstep(rad-.008,rad+.008,length(uv));}
float ellipse(vec2 dp,vec2 radius){
    float d=length(dp/radius);
    return 1.-smoothstep(.967,1.033,d);
}
float hairline(float d,float w){return 1.-smoothstep(w,w+.009,abs(d));}
float fb(vec2 p){return noise(p)*.58+noise(p*2.06+1.31)*.27+noise(p*4.2)*.15;}
// Two independently advected cloud banks behind the aerial duel. Intersect the
// camera ray with world-space layers so the cut stays registered during a dolly.
vec3 dividedSky(vec3 ray){
    vec2 tangent=vec2(.9,.43589), normal=vec2(-.43589,.9);
    float sec=playhead;
    vec3 sky=mix(vec3(.045,.068,.27),vec3(.17,.47,.78),(1.-smoothstep(-.4,.5,ray.y)));
    float dt=sec-21.293;
    vec2 uv=ray.xy*146.;
    vec2 cell=floor(uv);
    sky+=vec3(.74,.86,1.)*step(.962,hash(cell))*exp(-72.*dot(fract(uv)-.5,fract(uv)-.5));
    for(int layer=2;layer>=0;--layer){
        float L=float(layer), z=-7.5-3.2*L;
        vec2 world=eye.xy+ray.xy*((eye.z-z)/max(.15,-ray.z))-vec2(-16.582,10.162);
        float s=dot(world,tangent), h=dot(world,normal)-.119*z+.011;
        float age=dt-.013*abs(s)-.035*L;
        float open=smoothstep(-.016,.37,age);
        float wake=exp(-abs(age)*18.);
        float gap=(1.42+.26*L+.22*cos(.57*s))*open+max(age,0.)*.52;
        float w=abs(h)-gap;
        vec2 drift=vec2(.51*s-1.3*dt+L*13.6,
                        .61*w+8.*sign(h)+4.63*L+.43*sec);
        vec2 curl=vec2(fb(drift*.57),fb(drift*.84+13.7));
        float body=fb(drift+curl*1.48);
        float detail=fb(3.27*drift+.58*curl);
        float cloud=body*.83+detail*.17;
        float contour=w+open*(cloud-.47)*1.17;
        float cover=mix(1.,smoothstep(-.09,.15,contour),smoothstep(.0,.055,age));
        float billow=smoothstep(.28,.75,cloud+.08*sin(h-.4*s));
        vec3 tint=mix(vec3(.285,.212,.46),vec3(1.,.635,.465),billow);
        tint+=vec3(.26,.22,.21)*smoothstep(.61,.817,cloud);
        float rim=exp(-2.53*abs(contour))*open;
        tint=mix(tint,vec3(.8,.93,1.),rim*.82);
        tint+=vec3(.37,.53,.71)*(rim*.54+wake*.55);
        sky=mix(sky,tint,cover*(layer==2?1.:.49+.48*billow));
        sky+=vec3(.21,.51,.78)*open*exp(-10.*abs(contour));
        sky+=vec3(.36,.91,1.3)*exp(-abs(h)*5.6)*wake;
    }
    return sky;
}
vec3 atmosphere(vec3 ray){
    vec2 uv=ray.xz/(.47+abs(ray.y));
    vec3 horizon=mix(vec3(1.,.65,.59),vec3(.985,.789,.61),smoothstep(-.79,.66,ray.x));
    vec3 base=mix(horizon,vec3(.46,.32,.65),smoothstep(-.035,.404,ray.y));
    base=mix(base,vec3(.044,.078,.285),smoothstep(.18,.78,ray.y));
    vec2 c=uv*4.+vec2(.014*t,.003*t);
    float patchy=fb(c+.53*noise(c*1.721));
    float cloud=smoothstep(.446,.72,patchy+.031*noise(c*16.));
    base=mix(base,mix(vec3(1.05,.81,.699),vec3(.65,.47,.72),smoothstep(.49,.78,patchy)),cloud*.87);
    float eclipse=eclipsed*smoothstep(-.1,.31,ray.y);
    if(playhead>9.41 && playhead<14.43 && ray.y>.018){
        vec2 pos=eye.xz+ray.xz*(max(1.2,15.766-eye.y)/ray.y)+vec2(16.245,3.99);
        float radius=length(pos);
        float theta=radius*.159-.937*playhead;
        vec2 curl=mat2(cos(theta),sin(theta),-sin(theta),cos(theta))*pos;
        float drift=fb(.371*curl+.061*playhead);
        float smoke=fb(.418*curl+drift*1.237);
        float outflow=smoothstep(10.22,11.37,playhead);
        float swell=radius-4.55*outflow-2.15*drift;
        float lip=exp(-abs(swell)*.379);
        vec3 cloudbank=mix(vec3(.112,.048,.19),vec3(.486,.163,.274),smoke);
        cloudbank+=vec3(1.788,.66,.16)*lip*(.31+drift);
        cloudbank+=vec3(.67,.227,.15)*smoothstep(.47,.83,smoke+.189*lip);
        float spread=smoothstep(9.41,10.263,playhead)*(1.-smoothstep(13.471,14.43,playhead));
        base=mix(base,cloudbank,spread*smoothstep(.029,.26,ray.y)*(1.-smoothstep(12.,77.,radius)));
        eclipse*=1.-.779*lip*spread;
    }
    base=mix(base,base*vec3(.33,.24,.44)+vec3(.17,.023,.08),eclipse);
    vec2 s=uv*51.;
    vec2 cell=floor(s);float f=hash(cell);
    vec2 d=fract(s)-.5;
    float star = 1.-smoothstep(.001,.024+.048*f,length(d));
    base+=vec3(.86,.89,1.)*star*step(.78,f)*(.75+.25*sin(t*3.+f*73.))*smoothstep(.05,.53,ray.y);
    float dusk=smoothstep(24.67,29.97,playhead);
    vec3 sunDir=normalize(mix(vec3(-.47,.314,-1.),vec3(-.305,.143,-1.),dusk));
    if(dusk>.001){
        vec3 evening=mix(vec3(1.38,.671,.264),vec3(.779,.243,.437),smoothstep(.0,.247,ray.y));
        evening=mix(evening,vec3(.201,.084,.415),smoothstep(.16,.42,ray.y));
        vec2 stream=vec2(uv.x*2.9,uv.y*19.5+.318*t);
        float glowBand=fb(stream+vec2(uv.y*2.,.114*sin(17.*uv.x)));
        base=mix(base,evening+vec3(.67,.394,.223)*smoothstep(.52,.8,glowBand),.847*dusk);
        base+=dusk*vec3(1.078,.363,.112)*exp(-5.81*length(ray-sunDir));
    }
    float r=distance(ray,sunDir);
    base+=vec3(1.2,.82,.52)*(.28*exp(-6.*r)+.85*(1.-smoothstep(.066,.069,r))+.29*hairline(r-.098,.0002));
    if(playhead>20.20 && playhead<22.52 && ray.z<-.2){
        float veil=smoothstep(20.20,20.38,playhead)*(1.-smoothstep(22.36,22.52,playhead));
        base=mix(base,dividedSky(ray),veil);
    }
    return base;
}
vec3 mascot(vec3 h,vec3 p,int who){
    vec4 m=mood[who], g=gaze[who];
    vec2 uv=p.xy;
    float side=sign(uv.x);
    vec2 a=vec2(abs(uv.x),uv.y);
    float fade=smoothstep(.22,.53,p.z);
    float reversePush=who==0?smoothstep(7.48,7.74,playhead)*(1.-smoothstep(8.34,8.68,playhead)):0.;
    uv.x-=reversePush*(.034+.019*sin(playhead*27.))*(1.-smoothstep(-.34,.15,uv.y));
    vec3 ink=vec3(.115,.038,.125);
    vec3 white=vec3(1.22,1.18,1.13);
    vec3 iris=who==0?vec3(1.,.407,.055):(who==1?vec3(.016,.68,1.):vec3(1.,.28,.68));
    vec3 col=h;
    // A translucent milk-coloured belly and warm cheek markings.
    col=mix(col,vec3(1.,.89,.74),.49*(1.-smoothstep(.86,1.05,length(vec2(uv.x*1.4,(uv.y+.76)*2.36)))));
    float focus=who==1?smoothstep(16.068,16.411,t)*(1.-smoothstep(19.672,20.249,t)):0.;
    float held=focus*(1.-smoothstep(.71,1.306,m.z));
    float duel=who<2 ? smoothstep(23.215,23.311,playhead)*(1.-smoothstep(24.18,24.38,playhead)) : 0.;
    // Cast a shadow across the brow while the skin bounces light from
    // the opponent. A hard edge on the iris catches the release.
    float strain=duel*(.51+.49*min(1.,m.x*1.7));
    col=mix(col,col*vec3(.54,.53,.73),strain*smoothstep(-.07,.30,uv.y+.117*a.x));
    col+=duel*(who==0?vec3(.018,.156,.236):vec3(.265,.071,.016))*
            smoothstep(.38,.86,(who==0?uv.x:-uv.x))*(1.-.62*uv.y);
    // A neutral, downturned lid is independent of the smiling blink in the coda.
    col=mix(col,vec3(.054,.193,.467),.267*focus*smoothstep(-.114,.454,uv.y));
    vec2 cheek=(a-vec2(.487,-.258))*vec2(5.7,9.9);
    col=mix(col,vec3(1.,.233,.361),.81*(1.-.855*focus)*(1.-.63*duel)*exp(-dot(cheek,cheek)));
    col+=(1.-focus)*vec3(.37,.23,.18)*ellipse(cheek-vec2(.12,.06),vec2(.447,.19));
    col+=.36*(1.-focus)*disc(a-vec2(.619,-.244),.022);
    vec2 xy=a-vec2(.333,.017);
    float eyeH=who==1?.185:.214;
    // Surprise comes from the lifted brows, gaze and open mouth.
    // Neither the eye contour nor the pupil contracts.
    float surprise=who==0?smoothstep(20.674,20.823,playhead)*(1.-smoothstep(21.31,21.622,playhead)):0.;
    float blink=m.x;
    float smile=m.w;
    float upper=xy.y+m.y*(-.94*xy.x-.093)+focus*(.09+.115*xy.x);
    upper+=duel*(.098-.126*xy.x)*(1.-blink);
    if(who==1 && playhead>19.099 && playhead<19.15)upper+=.196;
    if(blink<.86){
        float irisH=eyeH*(1.-.928*blink);
        vec2 sc=vec2(.147,irisH);
        vec2 e=xy/sc;
        float alive=ellipse(xy,sc);
        float lid=1.-smoothstep(.118,.138,upper);
        if(m.y>0.)alive*=mix(1.,lid,m.y);
        vec2 off=e-vec2(g.x*side,g.y);
        float rad=length(off);
        vec3 lens=mix(vec3(.129,.044,.218),iris,clamp(.43-.6*off.y,0.,1.));
        lens*=.73+.27*cos(4.2*rad);
        lens+=.32*iris*smoothstep(.31,.81,-off.y)*(1.-smoothstep(.7,1.,rad));
        if(who==0 && playhead>20.825 && playhead<21.2){
            float track=smoothstep(20.825,21.021,playhead)*(1.-smoothstep(21.10,21.2,playhead));
            float theta=atan(off.y,off.x+.00001);
            float fibre=.441+.22*cos(61.*theta+rad*3.+.57*sin(24.*rad-31.*theta))+.184*sin(102.*theta-4.*rad)+.087*cos(13.*theta-5.*rad);
            lens+=track*(vec3(.298,.124,.012)*(.41+fibre*.74)*
                (1.-smoothstep(.5,.9,rad))+.27*iris*exp(-abs(rad-.67*g.z)*29.));
        }
        lens=mix(lens,vec3(.044,.014,.096),1.-smoothstep(.581*g.z,.654*g.z,rad));
        lens=mix(ink,lens,1.-smoothstep(.786,.998,length(e)));
        lens=mix(lens,mix(vec3(1.12,2.71,3.07),vec3(.005,.104,.448),smoothstep(.52,.969,rad)),g.w*(1.-duel));
        if(duel>0.){
            float pulse=g.w*5.7;
            lens+=duel*(.14+pulse)*iris*(.61*exp(-18.*abs(rad-.74))
                     +.8*exp(-22.*abs(e.y+.366-.36*e.x))*(1.-smoothstep(.71,.93,rad)));
        }
        float close=who==0?smoothstep(21.008,21.051,playhead)*(1.-smoothstep(21.096,21.19,playhead)):0.;
        lens+=white*disc(e-vec2(-.254*side,.351+.041*close),.26-.043*close);
        lens+=white*disc(e-vec2(.135*side,.52),.102);
        lens+=white*.84*disc(e-vec2(.314*side,-.436),.121);
        vec2 gleam=abs(e-vec2(-.24*side,-.526));
        lens+=vec3(.95,.98,1.)*(1.-smoothstep(.116,.17,gleam.x+.52*gleam.y));
        if(who==1 && playhead>19.099 && playhead<19.15){
            float arc=abs(e.y+.36-.51*e.x+.34*e.x*e.x);
            lens=vec3(.021,.016,.056)+white*(1.-smoothstep(.039,.157,arc));
            lens+=white*disc(e-vec2(-.31,.066),.118);
        }
        if(who==1 && playhead>13.925 && playhead<14.643){
            float advance=smoothstep(13.94,14.491,playhead);
            vec2 rock=(e-vec2(.078*side,.436-.287*advance))/(.253+.427*advance);
            float edge=length(rock)-.073*noise(rock*6.1);
            float crust=fb(rock*3.41-advance*.46);
            vec3 fire=vec3(1.624,.335,.019)*(exp(-15.*abs(crust-.523))+.186);
            fire+=vec3(1.61,.743,.121)*exp(-abs(edge-.994)*12.);
            float gleam=smoothstep(13.929,14.062,playhead)*(1.-smoothstep(14.397,14.643,playhead));
            lens=mix(lens,fire,gleam*(1.-smoothstep(1.015,1.166,edge)));
            lens+=gleam*vec3(.923,.176,.03)*exp(-abs(edge-.959)*2.39);
        }
        if(who==0 && playhead>20.22 && playhead<21.12){
            // The same crescent reflected on the two convex irises. Keep its
            // handedness coherent across the midline of the face.
            float f=smoothstep(20.284,21.015,playhead);
            float size=.118+.51*f+.894*f*f*f;
            vec2 q=vec2(e.x*side,e.y);
            q*=1.+.18*dot(e,e);
            q-=vec2(.117*side*(1.-f),-.31+.41*f);
            vec2 uv=mat2(.9,-.43589,.43589,.9)*q/size;
            float u=uv.x, v=uv.y+.49*u*u;
            float inside=1.-smoothstep(.947,1.036,abs(u));
            float w=.135*max(0.,1.-u*u)+.012;
            float arc=inside*(1.-smoothstep(.0,w+.038,abs(v)));
            float crest=inside*(1.-smoothstep(.0,.038+.32*w,abs(v-.053)));
            float shine=smoothstep(20.25,20.39,playhead)*(1.-smoothstep(20.991,21.087,playhead));
            vec3 reflection=vec3(.03,1.,1.8)*arc+vec3(1.7,1.4,1.)*crest;
            reflection+=vec3(.024,.34,.58)*(exp(-abs(v)*3.6)*inside+.24*f);
            for(int i=1;i<=3;i++){
                float k=float(i);
                float drip=uv.y+.49*u*u+.16*k;
                reflection+=vec3(.11,.56,.83)*exp(-abs(drip)*43.)*
                      smoothstep(.33,.74,abs(u))*inside*(1.-.21*k);
            }
            float fade=smoothstep(21.015,21.046,playhead);
            lens+=reflection*shine*(1.-fade);
            float passTime=smoothstep(21.071,21.09,playhead);
            float slashY=q.y-.43*q.x+.14*q.x*q.x+mix(1.91,-1.91,passTime);
            float tail=exp(-abs(slashY-.19)*8.)+.53*exp(-abs(slashY-.446)*16.);
            float blade=exp(-abs(slashY)*21.)+.68*exp(-abs(slashY-.066)*10.);
            float hit=smoothstep(21.069,21.077,playhead)*(1.-smoothstep(21.085,21.098,playhead));
            lens+=hit*(vec3(1.12,1.87,2.24)*blade+vec3(.039,.655,1.01)*tail+
                       vec3(.035,.255,.39)*exp(-2.*abs(slashY)));
        }
        col=mix(col,ink,ellipse(xy-vec2(0.,.008),sc+vec2(.009,.012))*mix(1.,lid,m.y));
        col=mix(col,lens,alive);
        col+=g.w*vec3(.037,.26,.46)*exp(-.34*dot(e,e));
    }
    if(blink>=.8){
        float line=xy.y-(.024-3.83*xy.x*xy.x)*(smile>.1?1.:-.77);
        line=mix(line,xy.y+.046-.153*xy.x-1.46*xy.x*xy.x,focus);
        col=mix(col,ink,hairline(line,.012+.011*cos(9.*xy.x))*(1.-smoothstep(.126,.149,abs(xy.x))));
    }
    float brow=xy.y-.274-.045*(1.-m.y)-.036*blink-m.y*.389*xy.x+xy.x*xy.x*1.88;
    brow=mix(brow,xy.y-.196+.068*blink-.465*xy.x+1.69*xy.x*xy.x,focus);
    brow=mix(brow,xy.y-.182+.075*blink-.53*xy.x+1.52*xy.x*xy.x,duel);
    brow=mix(brow,xy.y-.332-.017*side+.182*xy.x+3.61*xy.x*xy.x,surprise);
    col=mix(col,ink,hairline(brow,.013+.006*focus+.009*duel)*(1.-smoothstep(.083,.134,abs(xy.x)))*(.17+.77*abs(m.y)));
    if(who==0 && playhead>21.052 && playhead<21.096){
        float sweep=smoothstep(21.072,21.092,playhead);
        float bd=uv.y-.56*uv.x+.579-.817*sweep;
        float br=smoothstep(21.068,21.077,playhead)*(1.-smoothstep(21.085,21.096,playhead));
        col+=br*vec3(.024,.372,.535)*exp(-abs(bd)*12.);
        col+=br*vec3(.045,.127,.16)*exp(-abs(bd+.027)*94.)*smoothstep(.12,.161,length(xy));
    }
    if(who==0 && playhead>21.064 && playhead<22.52){
        vec2 nick=uv-vec2(.508,-.21);
        float line=abs(nick.y-.46*nick.x);
        float slash=(1.-smoothstep(.081,.16,abs(nick.x)))*smoothstep(21.064,21.113,playhead);
        col=mix(col,vec3(.67,.08,.119),slash*(1.-smoothstep(.006,.024,line)));
        col+=vec3(.24,.37,.46)*slash*(1.-smoothstep(.008,.018,abs(nick.y-.46*nick.x+.022)));
    }
    vec2 mouth=uv+vec2(0.,.18);
    float width=mix(.055+.108*smile+.047*held,.072,surprise);
    width=mix(width,.121+.038*m.z+.009*float(who==0)+.039*smile,duel);
    // An asymmetric corner lifts just before the cast.
    mouth.y-=.046*uv.x*smile*float(who==0);
    float curved=mouth.y-.07*smile*pow(min(1.1,a.x/width),2.);
    curved+=.018*held*pow(min(1.08,a.x/width),2.);
    curved+=duel*(.027*pow(min(1.08,a.x/width),2.)+.018*uv.x);
    float halfH=.011+m.z*.094;
    vec2 lips=vec2(mouth.x/width,(curved+.38*halfH)/halfH);
    // While concentrating, a low, open jaw and gently lowered corners
    // stay visible independently of eyelid motion and the breath envelope.
    float rim=length(lips);
    float inside=1.-smoothstep(.91,1.04,rim);
    vec3 inner=mix(vec3(.19,.027,.113),vec3(1.,.328,.37),disc(lips+vec2(.02,1.24),.86));
    if(held>0.){
        float lower=1.-smoothstep(.71,.888,length(lips+vec2(.06,1.354)));
        vec3 cavity=mix(vec3(.068,.025,.103),vec3(.411,.111,.214),.34-.29*clamp(lips.y,-1.,1.));
        inner=mix(inner,mix(cavity,vec3(.946,.36,.409),lower*.93),held);
        col=mix(col,ink,held*(1.-smoothstep(.989,1.107,rim)));
    }
    if(who==0&&m.z>.37){
        float fang=1.-smoothstep(.143,.188,abs(abs(lips.x)-.57)+max(.0,.64-lips.y)*.31);
        inner=mix(inner,white,fang*(1.-surprise));
    }
    if(who<2 && playhead>23.25 && playhead<24.27){
        float bite=smoothstep(23.25,23.32,playhead)*(1.-smoothstep(24.12,24.27,playhead));
        float band=(1.-smoothstep(.58,.81,abs(lips.y)))*(1.-smoothstep(.78,.94,abs(lips.x)))*(1.-smoothstep(.69,.86,m.z));
        inner=mix(inner,vec3(.999,.941,.89),bite*band);
        inner=mix(inner,vec3(.52,.26,.35),bite*band*hairline(lips.y-.086*lips.x,.029));
    }
    col=mix(col,inner,inside);
    return mix(h,col,fade);
}
// The view ray is refracted into object space. Only the nearest gas pocket
// on the visible chord contributes, and all of them are behind the face.
vec3 carbonation(vec3 gel){
    vec3 ray=normalize(mix(normalize(localView),-normalize(q),.229));
    float nearest=8., radius=0.;
    vec3 centre=vec3(0.);
    for(int i=0;i<44;i++){
        vec3 d=pockets[i].xyz-q;
        float r=pockets[i].w;
        float eyeDist=dot(d,ray);
        float discr=r*r-dot(d,d)+eyeDist*eyeDist;
        if(discr>0. && eyeDist>0. && r>.001){
            float front=eyeDist-sqrt(discr);
            if(front>0.&&front<nearest){
                nearest=front;centre=pockets[i].xyz;radius=r;
            }
        }
    }
    if(nearest>3.) return gel;
    vec3 b=normalize(q+ray*nearest-centre);
    float fres=1.-clamp(-dot(ray,b),0.,1.);
    float bright=smoothstep(.67,.99,dot(b,normalize(vec3(-.48,.584,.677))));
    float glint=smoothstep(.93,.967,dot(b,normalize(vec3(-.32,.48,.82))));
    float attenuation=exp(-1.02*nearest)*smoothstep(.003,.027,radius);
    vec3 gas=mix(gel*.56+vec3(.016,.117,.239),vec3(.23,1.14,1.47),.51*pow(fres,.62));
    gas+=vec3(.54,.715,.84)*(1.-smoothstep(.048,.124,abs(fres-.52)));
    gas+=vec3(.42,.64,.78)*bright+.83*glint+.406*pow(max(0.,-b.y),3.);
    return mix(gel,gas,attenuation);
}

vec3 glassBody(vec3 n,vec3 v,float shadow){
    // Refract through an estimated chord of the soft body into the opaque scene.
    float nv=abs(dot(n,v));
    n=faceforward(n,-v,n);
    vec3 ray=refract(-v,n,.737);
    vec4 into=vp*vec4(P+ray*(.28+.95*nv),1.);
    vec2 grab=clamp(into.xy/into.w*.5+.5,.004,.996);
    vec3 behindColor=passid==2?texture(behind,grab).rgb:vec3(.376,.39,.655);
    float f=pow(clamp(1.-nv,0.,1.),2.4);
    vec3 tint=C;
    if(k==43||k==44||k==45||k==46){
        float phase=sin(7.*q.x+5.*q.y+t*3.4)+cos(5.*q.z-4.*q.y+t*2.);
        if(k==43)tint=mix(vec3(.093,.772,1.),vec3(1.,.154,.307),.54+.41*sin(phase+t*3.));
    }
    float rim=1.-smoothstep(.068,.138,abs(nv-.27));
    float caustic=pow(max(0.,dot(n,normalize(vec3(.09,-.931,.37)))),3.);
    vec3 absorption=exp(-vec3(.58)*(1.-tint)*(.55+1.2*nv));
    vec3 body=tint*(.727+.14*n.y+.113*shadow)+vec3(.05,.008,.099)*(.5-.43*n.y);
    vec3 h=mix(body,behindColor*absorption+.39*tint,k==46?.96:.344+.216*f);
    h+=caustic*(vec3(.161)+tint*.31);
    h+=rim*.114*(vec3(.3)+tint);
    h+=f*vec3(.437,.532,.628);
    vec3 r=reflect(-v,n);
    float gloss=max(0.,dot(r,normalize(vec3(-.598,.969,.05))));
    h+=vec3(1.,.97,.937)*(pow(gloss,29.)*.244+smoothstep(.977,.992,gloss)*.458);
    h+=vec3(.8,.98,1.)*.55*pow(max(dot(r,normalize(vec3(.61,.685,-.52))),0.),69.);
    h+=vec3(1.23,.811,.58)*.54*pow(max(dot(r,normalize(vec3(-.75,.41,-.88))),0.),9.);
    h+=vec3(.61,.523,.395)*smoothstep(.978,.997,dot(r,normalize(vec3(-.81,.656,.158))));
    if(k>=40&&k<=43){
        if(k<43){
            // Refracted chord through the unit shell. The local normal and
            // path length vary with view angle even on a stretched frame.
            vec3 rayIn=refract(normalize(localView),normalize(q),.754);
            float chord=max(.0,-2.*dot(rayIn,q));
            vec3 core=q+rayIn*chord*.468;
            vec2 flow=core.xy*2.84+core.z*vec2(.7,1.61);
            float shear=.15*cos(4.11*flow.y+2.1*t)+.081*sin(4.87*flow.x-1.7*t);
            float band=fb(flow+vec2(shear*2.71-t*.13,-t*.491));
            float foam=smoothstep(.488,.78,band);
            float lightPath=clamp(.47+.49*dot(-n,normalize(sun)),.0,1.);
            float scatter=lightPath*exp(-.764*chord)+.19*pow(1.-nv,1.6);
            vec3 syrup=k==40?vec3(.999,.42,.104):k==41?vec3(.195,.854,1.):vec3(1.,.38,.981);
            vec3 transmit=exp(-chord*(1.-tint)*.92);
            vec3 back=textureLod(behind,clamp(grab+.012*vec2(shear,band-.5),.002,.998),0.).rgb;
            if(passid!=2)back=behindColor;
            h*=.905+.127*band-.139*(1.-foam)*smoothstep(.27,.84,q.y);
            h=mix(h,back*transmit+.474*tint,.099+.099*foam);
            h+=syrup*(.46*scatter+.104*foam+.118*exp(-39.*abs(core.y+.49+shear)));
            h+=syrup*vec3(.713,.83,.93)*pow(1.-nv,3.35)*.5;
            h+=.141*vec3(.946,.922,1.)*smoothstep(.82,1.,pow(max(0.,dot(r,normalize(vec3(-.32,.37,-.55)))),5.));
            // Sparse internal pearls. Each has its own drift, lit cap and
            // curved dark underside. Keep the central facial features clear.
            float side=smoothstep(.36,.78,length(q.xy));
            for(int j=0;j<13;j++){
                float id=float(j+17*k);
                float y=fract(.618*id+t*(.164+.036*sin(4.*id)));
                vec3 bubble=vec3(.721*cos(id*3.83)+.067*sin(t*4.3+id),1.64*y-.82,.343*sin(id*8.4));
                float radius=(.023+.038*fract(.727*id))*smoothstep(.0,.17,y)*(1.-smoothstep(.821,1.,y));
                vec3 to=bubble-q;
                float along=dot(to,rayIn);
                if(radius<.009 || along<.056 || along>chord-.04 || dot(bubble,bubble)>.85) continue;
                vec3 d=(to-rayIn*along)/radius;
                float rho=length(d);
                float weight=side*(1.-smoothstep(.855,1.,rho));
                h+=weight*(vec3(.286,.38,.474)*smoothstep(.49,.96,rho)+
                    vec3(.871)*exp(-14.*dot(d.xy-vec2(.29,-.29),d.xy-vec2(.29,-.29)))-.111);
            }
            float warmth=clamp(flare*fall(magic)*1.45,0.,.477);
            h+=vec3(1.,.377,.066)*warmth*max(0.,dot(n,normalize(magic-P)));
            if(playhead>22.5 && playhead<24.6){
                h+=vec3(.771,.862,1.)*.315*pow(max(dot(normalize(magic-P),n),0.),2.)*flare;
            }
        }
        if(k==41&&t>16.02&&t<19.833)h=carbonation(h);
        if(k<43)h=mascot(h,q,k-40);
    }
    return h;
}

void main(){
    if(passid==0){if(k==61||k==85)discard;pixel=vec4(0);return;}
    if(k==61){pixel=vec4(atmosphere(normalize(P-eye)),1.);return;}
    if(passid==1&&P.y<.008)discard;
    vec3 n=normalize(N),v=normalize(eye-P),l=normalize(sun);
    float d=length(eye-P);
    float ndv=clamp(dot(n,v),0.,1.),f=1.-ndv;
    float sh=occ(n);
    float dif=dot(n,l)*.5+.5;
    float spec=clamp(dot(n,normalize(v+l)),0.,1.);
    vec3 a=C;
    float fleck=noise(P.xz*15.+P.yy*9.);
    if(k==4)a*=.65+.31*noise(P.xz*vec2(35,18)+P.y*.6)+.18*fleck;
    if(k==5||k==6)a*=.86+.21*q.y+.15*fleck;
    if(k==1||k==2)a*=.98+.045*fleck+.05*q.y;
    vec3 h=a*(vec3(.46,.51,.67)+.115*n.y+vec3(.72,.58,.34)*sh*dif);
    h+=vec3(1.,.53,.24)*pow(f,2.6)*(.16+.74*sh*dif);
    if(k==1||k==2||k==13||k==14||k==19||k==20||k==21){
        h+=vec3(1.,.87,.72)*(.05*pow(spec,17.)+.22*pow(f,3.5));
        h+=vec3(.09,.022,.016)*max(-n.y,0.);
        h+=vec3(.15,.18,.28)*max(n.x*.9+n.y*.24,0.);
    }
    if(k==17){
        float flow=noise(vec2(22.*q.x,q.y*2.4+t*5.8));
        float veil=noise(vec2(q.x*37.,q.y*.7+t*1.7));
        h=mix(vec3(.073,.47,.56),vec3(.44,.93,.99),.28+.62*flow);
        h+=.24*smoothstep(.56,.77,veil)+.26*pow(abs(q.y),7.);
    }
    if(k==18){
        float fissure=1.-smoothstep(.041,.05,abs(q.x));
        h=mix(C*vec3(.24,.54,.81),vec3(.45,.91,1.),.28*pow(f,1.36)+fissure*.22);
        h+=vec3(.12,.17,.21)*max(dot(n,vec3(.57,.91,.64)),0.)+.73*pow(spec,18.);
        h+=vec3(.57,.66,.64)*fissure*smoothstep(16.72,17.54,t);
    }
    if(k==22){
        float thin=sin(q.x*9.42);float gold=pow(abs(thin),3.);
        h=mix(vec3(.48,.052,.103),vec3(1.,.34,.13),.22+.48*q.y+.35*gold);
        h+=vec3(.22,.12,.052)*max(0.,-dot(l,n))+.055*fleck;
    }
    if(k==23){
        float band=.5+.5*cos(q.y*29.+q.x*1.21);
        h=mix(vec3(.89,.33,.051),vec3(1.,.898,.55),.53+.25*q.y+.17*band);
        h+=.4*pow(spec,33.)+.18*pow(f,3.);
    }
    if(k==24){
        vec2 flame=vec2(P.x*4.1-t*13.,P.y*5.2+P.z*1.08);
        float hot=noise(flame)+.22*noise(flame*2.3-t);
        float fuel=(.71+.34*hot-.58*f-.25*q.x);
        h=mix(vec3(.85,.038,.003),vec3(1.55,.57,.023),smoothstep(.14,.78,fuel));
        h+=vec3(.35,.39,.12)*smoothstep(.74,1.1,fuel);
    }
    if(k==27){
        if(dot(n,v)<0.)n=-n;
        float rim=pow(1.-abs(dot(v,n)),2.);
        vec2 at=gl_FragCoord.xy/resolution;
        vec3 lake=texture(mirrorTex,clamp(vec2(at.x,1.-at.y)+.021*n.xz,.01,.99)).rgb;
        float foam=pow(.5+.5*sin(13.*q.x+9.*q.z+t*6.),3.);
        h=mix(lake*.85,vec3(.033,.36,.442),.43)+vec3(.37,.68,.73)*rim;
        h+=vec3(.63,.87,.95)*pow(abs(dot(n,normalize(l+v))),24.);
        h+=vec3(.3,.55,.53)*smoothstep(.22,.61,q.y)*(.42+.58*foam)+.063*noise(vec2(q.x*46.,q.y*2.6-t*9.));
    }
    if(k==25)h=mix(vec3(.045,.375,.455),vec3(.65,.97,1.),.77*pow(f,2.)+.22*q.y+.14)+.77*pow(spec,20.);
    if(k==5)h+=vec3(.07,.14,.04)*sh;
    if(k==3)h+=pow(spec,38.)*vec3(1.4,1.,.75)+.24*abs(sin(n.y*7.))*a;
    if(k==16)h*=.91+.09*smoothstep(.0,.25,fract(q.y*2.75+.16*q.x*q.x));
    if(k==15)h=mix(vec3(.96,.27,.022),vec3(1.02,.777,.14),.51+.44*q.y+.18*q.x)+.18*max(0.,q.z)+.14*pow(f,3.);
    if(k==7||k==26)h=C*(1.+.46*pow(f,1.4))+vec3(.18,.08,.005)*max(n.y,0.);
    if(k==8)h=C*(1.15+.35*abs(n.y))+vec3(.36,.81,1.)*pow(f,1.25)+pow(spec,28.);
    if(k==9)h=C*(.86+.14*q.y)+vec3(.14,.04,.09)*pow(f,2.4)+.066*max(0.,n.y)+vec3(.077,.034,.0)*cos(17.*q.x)*(.5+.5*q.y);

    if(k==66){
        // Subsurface warm backlight, raised ribs and fine, branching veins.
        vec2 plane=vec2(abs(q.x),-q.z);
        float len=length(plane);
        float vein=0.;
        float branches=0.;
        for(int j=0;j<4;j++){
            float theta=j==0?0.:(j==1?.743:(j==2?1.513:2.27));
            vec2 axis=vec2(sin(theta),cos(theta));
            float u=dot(axis,plane),v=abs(plane.x*axis.y-plane.y*axis.x);
            float dist=abs(fract((u-.76*v)*10.8)-.5);
            if(u>0.){
                vein=max(vein,1.-smoothstep(.001,.014*(1.23-.77*u),v));
                branches=max(branches,(1.-smoothstep(.005,.066,dist))*(1.-smoothstep(.09,.24,v)));
            }
        }
        float speck=noise(plane*53.)*.154+fb(plane*6.194)*.29;
        float hot=clamp(.159+.764*len+speck-.237*q.x,0.,1.);
        h=mix(vec3(1.03,.341,.017),vec3(.748,.022,.009),smoothstep(.368,1.,hot));
        h+=vec3(.22,.107,.036)*(noise(q.xz*39.)-.26)+.137*abs(dot(n,l));
        h+=vec3(.128,.256,.082)*(vein+.334*branches);
        h+=vec3(.126,.087,.02)*pow(1.-abs(dot(n,v)),3.);
    }
    if(k==68){
        float along=q.y*6.-t*21.;
        float foam=noise(vec2(q.x*4.+q.z*2.,along))+.17*sin(q.x*7.+q.z*5.+along);
        h=mix(vec3(.008,.367,.95),vec3(.254,.94,1.08),smoothstep(.06,.86,foam));
        h+=vec3(.617,.78,1.)*(.84*pow(f,1.13)+.76*smoothstep(.807,.913,foam));
    }
    if(k==67){
        float u=q.x, section=max(.001,pow(max(0.,1.-u*u),.81));
        float along=(q.y+.53*u*u)/section;
        float swash=fb(vec2(abs(u)*11.-t*9.,along*7.+u*4.+.42*sin(t*8.+u*26.)));
        float crest=smoothstep(-.014,.022,along);
        float seam=1.-smoothstep(.008,.021,abs(along+.092-.015*sin(12.*u+9.*t)-swash*.024));
        float edge=smoothstep(.095,.154,-along);
        h=mix(vec3(.021,.128,.586),vec3(.016,.771,1.12),swash+.25);
        h+=vec3(.104,.29,.33)*smoothstep(.44,.641,swash);
        h+=vec3(.17,.35,.473)*pow(1.-abs(dot(n,v)),1.96);
        h=mix(h,vec3(1.37,1.83,2.1),crest);
        h+=vec3(.384,.816,.972)*(seam+.538*edge);
    }
    if(k==71){
        // Staggered scallops on a continuously bent spine, with a gold underside.
        vec2 tile=vec2(q.x*20.,atan(q.z,q.y)*1.909859);
        tile.x+=.5*mod(floor(tile.y),2.);
        vec2 scaleCell=fract(tile);
        float ridge=fract(scaleCell.x+.32*pow(2.*scaleCell.y-1.,2.));
        float glow=smoothstep(.79,1.,ridge);
        float gold=smoothstep(.65,.88,-q.y);
        h=mix(vec3(.523,.018,.037),vec3(1.19,.207,.025),.23+.46*ridge+.23*dif);
        h=mix(h,vec3(1.276,.694,.123),gold*.93);
        h+=vec3(.612,.371,.044)*glow+vec3(.53,.18,.012)*f*f;
    }
    if(k==72){
        h=C*(.72+.37*dif+.15*abs(n.y))+vec3(.36,.118,.018)*pow(f,2.)+.28*pow(spec,14.);
    }
    if(k==73){
        float tongue=fb(q.xy*vec2(2.5,1.29)+vec2(2.*q.z,t*4.6));
        float core=smoothstep(.131,.922,.62-.38*q.y+.49*(tongue-.5));
        h=mix(vec3(.992,.048,.012),C,core);
        h+=vec3(.723,.452,.013)*smoothstep(.38,.72,core)+vec3(.39,.19,.015)*pow(f,1.68);
    }
    if(k==69){
        // Fast, long blue channels under a second layer of aerated foam.
        vec2 radial=q.xz;
        float a=atan(radial.y,radial.x);
        float lift=P.y*1.27-17.6*t;
        float band=sin(7.*a+P.y*1.25-14.*t+.45*sin(3.*a+lift));
        float jet=fb(vec2(5.*a+.56*sin(lift),lift*.71));
        float bubbles=noise(vec2(19.*a,P.y*4.6-55.*t));
        float crest=smoothstep(.77,.979,q.y+.12*bubbles);
        float glint=smoothstep(.758,.902,jet*.58+.31*(band+1.));
        h=mix(vec3(.009,.092,.643),vec3(.011,.635,1.27),clamp(.95*jet+.35*band+.21,0.,1.));
        h+=vec3(.168,.603,.714)*pow(1.-abs(dot(n,v)),1.91);
        h+=vec3(.514,.68,.88)*(glint+smoothstep(.811,1.,bubbles)*.61);
        h=mix(h,vec3(.788,1.192,1.4),crest*.92);
    }
    if(k==63){
        float wave=sin(P.x*7.+P.y*5.+t*13.);
        h=C*(.88+.146*wave)+vec3(.153,.22,.35)*pow(f,1.3)+vec3(.18,.24,.32)*smoothstep(.51,.99,q.y);
    }
    if(k==64){
        float flame=fb(P.xy*vec2(1.48,.65)+vec2(P.z+t*1.55,-t*5.41));
        h=mix(vec3(.706,.04,.051),C,.43+.52*flame);
        h+=vec3(.75,.441,.067)*smoothstep(.33,.75,flame-.192*q.y);
        h+=vec3(.411,.165,.037)*pow(f,1.7);
    }
    if(k==65){
        vec2 p=vec2(P.x+P.z*.276,P.z+P.y*.772)+vec2(-t*.17,t*.27);
        float fogroll=fb(p*.96+.641*noise(p*1.43+1.91*t));
        float cover=fb(p*3.2+2.4*fogroll);
        float gaps=fb(p*7.-fogroll*1.877);
        float edge=clamp((f-.18)*.61,0.,.67);
        if(.54*fogroll+.32*cover+.14*gaps < .13+edge*.72)discard;
        float warmth=1.-smoothstep(.1,4.84,length(P-magic));
        float light=clamp(.215+.15*n.y+.559*fogroll+.53*(cover-.52)+.38*warmth,0.,1.);
        h=mix(vec3(.089,.032,.178),vec3(.924,.44,.362),smoothstep(.24,.81,light));
        h+=vec3(1.,.576,.235)*(warmth+.096)*smoothstep(.39,.82,light);
        h+=vec3(.94,.324,.167)*smoothstep(.56,.91,gaps+.41*warmth)*edge;
    }
    if(k==62){
        vec3 qq=q*1.79;
        float vein=fb(qq.xy*3.61+2.76*qq.z+vec2(.041,-.115)*t)+.43*noise(qq.zy*5.98);
        float magma=sin(7.36*qq.y+4.13*qq.z+t*4.51+vein*2.47);
        float lava=1.-smoothstep(.018,.077,abs(vein-.725));
        float cool=.26+.74*sh*dif;
        h=vec3(.143,.064,.149)*cool+.089*noise(q.xz*45.+q.y*34.);
        h+=vec3(1.86,.298,.012)*lava*(.84+.28*magma);
        h+=vec3(1.08,.595,.018)*pow(lava,4.)*smoothstep(-.7,.95,magma);
        h+=vec3(.436,.058,.019)*exp(-abs(vein-.725)*8.);
        h+=vec3(1.33,.173,.037)*pow(f,.9);
        h+=vec3(1.43,.42,.057)*pow(max(0.,-n.y),2.1);
        // The water edge reaches the near side before the two halves separate.
        if(t>20.166&&t<20.723){
            vec2 stepDir=vec2(-.57346,.81923);
            float x=dot(P.xy-magic.xy,stepDir.yx*vec2(1.,-1.));
            float y=dot(P.xy-magic.xy,stepDir);
            float f=smoothstep(20.196,20.449,t);
            float hit=smoothstep(.0,.074,t-20.166-.028*abs(x))*(1.-smoothstep(20.521,20.723,t));
            float cut=abs(y+.061*x*x+.074*noise(vec2(x*22.1,3.6))-.033);
            float gap=.852*smoothstep(20.361,20.498,t)*(1.-smoothstep(20.635,20.718,t));
            if(cut<gap) discard;
            cut-=gap;
            float soft=exp(-cut*5.77);
            h=mix(h,vec3(.05,.44,.99),.97*hit*soft);
            h+=hit*(vec3(.03,.641,1.32)*soft+vec3(.915,1.28,1.55)*(1.-smoothstep(.021,.056+.082*f,cut)));
        }
    }
    if(k==12){
        vec2 u=P.xz;
        float dist=length(u-magic.xz);
        float rip=cos(15.*dist-8.*t)*exp(-1.04*dist)*.37;
        vec3 wave=vec3(0.);
        vec2 tilt=-wave.gb*.74;
        float crest=0.;
        if(playhead>2.39 && playhead<4.47){
            crest=3.9*smoothstep(.07,.26,P.y)*(.48+.66*noise(12.*u+t));
            tilt.y+=crest*.413*sign(P.z);
        }
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            vec2 delta=u-w.xy;
            float a=length(delta)-w.z*2.8;
            float env=exp(-4.6*a*a-1.9*w.z)*w.w;
            tilt+=delta/(length(delta)+.0001)*env*cos(11.*a);
            crest+=env*smoothstep(.50,.97,sin(16.*a));
        }
        float splash=max(0.,t-18.346);
        float rho=dist-.153-splash*1.071;
        float ring=exp(-24.*rho*rho)*cos(47.*rho)*smoothstep(18.346,18.397,t)*(1.-smoothstep(18.596,19.295,t));
        if(t>18.346 && t<19.295){
            tilt+=.116*ring*(u-magic.xz)/(.001+dist);
        }
        vec2 surf=vec2(noise(u*vec2(1.6,10.)+t*.62),noise(u*vec2(2.,7.)-t*.6))-.5;
        vec2 uv=gl_FragCoord.xy/resolution;
        uv.y=1.-uv.y;
        uv+=.026*tilt+surf*vec2(.023,.052)+vec2(0.,.011)*(rip+ring*2.);
        vec3 refl=texture(mirrorTex,clamp(uv,.001,.999)).rgb;
        vec3 dir=refract(-v,normalize(vec3(tilt.x*.27+surf.x*.12,1.,tilt.y*.27+surf.y*.12)),.75);
        vec2 bed=u+dir.xz*1.27/(-dir.y+.001);
        float caustic=pow(max(0.,1.-abs(noise(bed*3.2+surf*.17+t*.14)-.49)*8.),2.);
        vec3 floorCol=vec3(.085,.215,.347)*(.63+.33*sh+.31*noise(bed))+.067*caustic;
        h=mix(floorCol,refl,.384+.52*pow(f,2.5))+.215*vec3(.57,.94,1.)*crest+.23*vec3(.51,.94,.99)*max(0.,wave.r*4.);
        h+=vec3(.08,.23,.24)*max(0.,ring+.32*rip);
        h+=vec3(.41,.528,.623)*pow(max(ring,0.),5.)+vec3(.144,.34,.438)*pow(max(-ring,0.),5.);
        h+=vec3(1.2,.91,.58)*smoothstep(.355,.5,surf.x)*smoothstep(.1,.37,surf.y);
        vec2 lab=u-vec2(-.15,.0);
        float a=atan(lab.y,lab.x);float s=length(lab);
        float filigree=hairline(s-3.54,.017)+hairline(s-3.64,.01)+hairline(s-3.15,.013);
        filigree+=hairline(s-3.35,.09)*step(.923,cos(72.*a))+.58*hairline(s-2.87-.325*cos(a*8.),.024);
        float macro=smoothstep(17.18,17.32,t)*(1.-smoothstep(18.76,18.89,t));
        h+=vec3(.84,.64,.312)*filigree*.71*(1.-.97*macro);
        h+=vec3(.03,.35,.61)*crest;
        h*=1.-.43*eclipsed;
        n=vec3(0.,1.,0.);
    }
    if(k<100&&k!=11&&k!=15&&k!=9&&k!=7&&k!=18&&k!=24&&k!=25){
        h+=vec3(1.,.51,.13)*flare*fall(magic)*(.15+.45*max(0.,dot(n,normalize(magic-P))));
        h+=vec3(1.,.19,.034)*blue*fall(red)*(.24+.68*max(0.,dot(n,normalize(red-P))));
        h+=vec3(.07,.59,.96)*blue*fall(ice)*.58;
    }
    if(k==12 && playhead>11.49 && playhead<14.887){
        vec2 umbra=P.xz-vec2(-13.+12.*smoothstep(11.49,14.21,playhead),-.1);
        float radius=1.+5.84*smoothstep(11.79,14.481,playhead);
        h*=1.-.519*(1.-smoothstep(radius,radius+1.371,length(umbra)))*(1.-smoothstep(14.12,14.887,playhead));
    }
    if(k==6||k==12||k==9||k==18||k==5){
        vec2 d1=(P-source0).xz,d2=(P-source1).xz;
        h*=1.-.44*exp(-dot(d1,d1)*3.6-1.53*max(0.,source0.y-P.y-.4))-.39*exp(-dot(d2,d2)*3.65-1.53*max(0.,source1.y-P.y-.4));
    }
    if(k>=40&&k<=47)h=glassBody(n,v,sh);
    if(k==40 && playhead>20.977 && playhead<21.114){
        // A narrow moving reflection, limited to the edge facing the blade.
        vec3 p=P-vec3(-16.582,10.162,0.);
        float normalDistance=dot(p,vec3(-.43589,.9,-.119))+.011;
        float timeGate=smoothstep(20.986,21.041,playhead)*(1.-smoothstep(21.076,21.11,playhead));
        float bounce=exp(-5.7*abs(normalDistance))*timeGate;
        h+=vec3(.023,.423,.641)*bounce*(.68+.51*pow(1.-abs(dot(n,v)),2.));
    }
    if(k==47){
        h+=vec3(.128,.347,.461)*pow(1.-abs(dot(n,v)),1.45);
        h=mascot(h,q,1);
    }
    vec3 mist=mix(vec3(.313,.308,.558),vec3(1.01,.683,.593),smoothstep(-.79,.01,-v.y)*.88+.05);
    float fog=1.-exp(-.00333*pow(max(d-5.,0.),2.));
    if(k==83){
        h=mix(vec3(.009,.004,.019),vec3(1.44,.016,.063),smoothstep(.21,.463,f));
        fog=0.;
    }
    if(playhead>25.14 && (k==5||k==6||k==17||k==18)){
        float dusk=smoothstep(25.14,29.87,playhead);
        h=mix(h,h*vec3(1.14,.832,.797)+vec3(.31,.101,.031)*pow(f,2.),.893*dusk);
    }
    if(k==85){
        // Only the grazing shell and caustic seams refract light into the lens.
        float facing=abs(dot(n,normalize(eye-P)));
        float ridge=sin(17.*q.y+7.*q.x+8.*t+2.7*sin(7.*q.z-t*5.));
        float silk=ridge*.127+facing;
        if(facing>.312 && (abs(silk-.406)>.009 || facing>.451)) discard;
        vec3 sheen=mix(vec3(1.25,.489,.176),vec3(.389,.86,1.43),smoothstep(-.74,.71,q.x));
        h=sheen*(1.04+.46*ridge)+vec3(.537,.264,.593)*pow(1.-facing,6.);
    }
    if(k==62)fog*=.21;
    if(k>=40&&k<=46)fog*=.41;
    if(k==11||k==7||k==24)fog*=.62;
    h*=1.-.53*eclipsed*float(k<=6||k==9||k==17);
    h=mix(h,mist*(1.-.64*eclipsed),fog);
    if(k==12&&d>12.)h=mix(h,atmosphere(normalize(P-eye)),smoothstep(12.,23.,d));
    pixel=vec4(h,1);
}
"""
PV="""#version 330
in vec4 ps,motion;
in vec4 tint;
in vec3 meta;
out vec4 col;
out vec3 info;
uniform mat4 vp;
void main(){
    vec3 x=ps.xyz;
    col=tint;info=meta;
    if(meta.x>3.5 && meta.x<5.5){
        float a=motion.w;
        vec3 vel=motion.xyz;
        float gravity=meta.x<4.5?12.8:7.2;
        float drag=meta.x<4.5?.95:.47;
        x+=vel*((1.-exp(-drag*a))/drag)-vec3(0.,.5*gravity*a*a,0.);
        vel=vel*exp(-drag*a)-vec3(0.,gravity*a,0.);
        vec4 v0=vp*vec4(x,1),v1=vp*vec4(vel,0);
        vec2 slope=(v1.xy*v0.w-v0.xy*v1.w)*vec2(1.7778,1.);
        info.y=atan(slope.y,slope.x);
        info.z=.96+min(3.9,.39*length(vel));
        if(x.y<.004){gl_Position=vec4(0.,0.,0.,-1.);return;}
    }
    gl_Position=vp*vec4(x,1);gl_PointSize=ps.w;
}
"""
PG="""#version 330
layout(points) in;
layout(triangle_strip,max_vertices=4) out;
in vec4 col[];
in vec3 info[];
out vec2 uv;
flat out vec4 c;
flat out int kind;
uniform float zoom;
void main(){
    vec4 p=gl_in[0].gl_Position;
    if(p.w<.08)return;
    float a=info[0].y;
    mat2 m=mat2(cos(a),sin(a),-sin(a),cos(a));
    for(int j=0;j<4;j++){
        uv=vec2((j&1)*2-1,(j>>1)*2-1);
        vec2 xy=m*(uv*vec2(info[0].z,1.))*gl_in[0].gl_PointSize*zoom;
        gl_Position=p+vec4(xy*vec2(.5625,1.),0,0);
        c=col[0];kind=int(info[0].x+.5);
        EmitVertex();
    }
    EndPrimitive();
}
"""
PF="""#version 330
in vec2 uv;
flat in vec4 c;
flat in int kind;
out vec4 pixel;
void main(){
    float r=length(uv);if(r>1.)discard;
    float a=exp(-5.*r*r)*(1.-r);
    if(kind==1)a+=2.*pow(max(1.-sqrt(abs(uv.x))-sqrt(abs(uv.y)),0.),1.8)+.44*exp(-68.*r*r);
    if(kind==2)a=.71*smoothstep(1.,.8,r)+.31*exp(-85.*(r-.83)*(r-.83));
    if(kind==3)a=exp(-90.*uv.y*uv.y)*(1.-abs(uv.x));
    if(kind==4){
        float rim=smoothstep(.5,.86,r);
        a=(.081+.5*rim+1.25*exp(-21.*dot(uv-vec2(.23,.42),uv-vec2(.23,.42))))*(1.-smoothstep(.86,.98,r));
    }
    if(kind==5)a=exp(-6.*uv.y*uv.y)*(1.-abs(uv.x));
    if(kind==6){
        float swirl=sin(uv.x*8.+cos(uv.y*7.1))*.069+.036*cos(12.3*uv.y+3.6*uv.x);
        float opacity=c.a*(1.-smoothstep(.098,.94,r+swirl))*(.613+.166*uv.y);
        pixel=vec4(c.rgb*opacity,opacity);
        return;
    }
    pixel=vec4(c.rgb*c.a*a,0.);
}
""".replace("smoothstep(1.,.8,r)","(1.-smoothstep(.8,1.,r))")
QUAD="""#version 330
out vec2 st;
void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,0,1);}
"""
POST="""#version 330
uniform sampler2D img,dep,sunDepth,otherView;
uniform vec3 shutter;
uniform int handoff;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time,beat,play;
uniform vec4 duress;
uniform bool twoBeat;
in vec2 st;
out vec4 outp;
float wavefront(float hit,float dist){
    float dt=play-hit;
    if(dt<.0||dt>.331)return 0.;
    float df=dist-.041-dt*2.97;
    return (1.-smoothstep(.064,.319,dt))*exp(-df*df*239.);
}
void main(){
    float z=texture(dep,st).x;
    float d=.07/(1.-z*.999);
    float blur=clamp(abs(1.-focal/d)*aperture-.42,0.,4.);
    vec2 lens=st-.5;
    float rr=length(lens*vec2(1.77778,1.));
    float pressure=wavefront(5.035,rr)+wavefront(6.234,rr)+wavefront(19.534,rr)
                  +.43*wavefront(23.26,rr)+wavefront(24.394,rr);
    float heat=smoothstep(2.431,2.833,play)*(1.-smoothstep(4.783,5.178,play))
              +.863*smoothstep(10.504,10.886,play)*(1.-smoothstep(13.385,13.937,play));
    vec2 uv=st-lens*pressure*.143;
    if(heat>.0){
        vec2 freq=vec2(42.,89.)*st+play*vec2(2.8,-15.);
        vec2 shimmer=vec2(sin(freq.y+2.4*sin(freq.x)),cos(freq.x+2.91*cos(freq.y)));
        uv+=heat*vec2(.00119,.00172)*shimmer*smoothstep(.21,.69,st.y)*smoothstep(1.2,4.7,d);
    }
    uv=clamp(uv,.001,.999);
    vec3 r=textureLod(img,uv,blur).rgb;
    float rush=smoothstep(4.168,4.43,play)*(1.-smoothstep(4.739,4.878,play))
              +smoothstep(6.27,6.49,play)*(1.-smoothstep(7.43,7.758,play))
              +.85*smoothstep(18.332,18.598,play)*(1.-smoothstep(18.969,19.099,play));
    if(rush>.01){
        float falloff=smoothstep(.236,.764,rr);
        vec2 motion=lens*rush*falloff;
        vec3 tail=vec3(0.);
        for(int j=1;j<=7;j++)tail+=textureLod(img,uv-motion*.027*float(j),max(.72,blur)).rgb;
        r=mix(r,tail/7.,.617*falloff*rush);
        float lane=atan(lens.y,lens.x)*69.;
        float tracer=fract(47.17*sin(floor(lane)*61.77));
        float run=fract(1.741*rr-play*6.481+tracer);
        float ink=(1.-smoothstep(.012,.152,abs(fract(lane)-.5)))*smoothstep(.774,1.,tracer);
        r+=vec3(.69,.831,1.)*ink*rush*falloff*run*run;
    }
    vec3 b=textureLod(img,uv,3.).rgb*.58+textureLod(img,uv,5.).rgb*.42;
    r+=.054*pressure*vec3(.855,.917,1.)+.033*max(vec3(0),b-.837);
    r+= .24*max(vec3(0),b-.71)+.037*b*b;
    vec3 shoulder=max(r-.82,vec3(0.));r=min(r,vec3(.82))+.18*(1.-exp(-shoulder*5.55));
    // Integrate sun visibility along a view ray, with a stratified per-pixel offset.
    float beam=0.,farD=min(15.,d);
    vec4 nearLS=fromClip*vec4(2.*st-1.,-1.,1.);
    vec4 farLS=fromClip*vec4(2.*st-1.,1.,1.);
    float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
    for(int j=0;j<10;j++){
        float s=.07+(float(j)+jitter)*farD*.1;
        vec3 uv=mix(nearLS.xyz/nearLS.w,farLS.xyz/farLS.w,(s-.07)/69.93)*.5+.5;
        if(max(abs(uv.x-.5),abs(uv.y-.5))<.499){
            float shine=smoothstep(uv.z-.004,uv.z+.004,texture(sunDepth,uv.xy).r);
            beam+=shine*(.32+.68*pow(.5+.5*sin(uv.x*37.+uv.y*21.),4.));
        }
    }
    r+=vec3(1.,.731,.403)*beam*(.00154+.00068*heat)*farD;
    r=mix(r,vec3(dot(r,vec3(.299,.587,.114))),-.081);
    r*=1.018-.45*dot(st-.5,st-.5);
    r+=.004*(fract(sin(dot(gl_FragCoord.xy,vec2(12.3145,78.233)))*4337.)-.5);
    float tense=smoothstep(19.316,19.462,time)*(1.-smoothstep(19.504,19.535,time));
    float kick=smoothstep(19.519,19.55,time)*(1.-smoothstep(19.55,19.71,time));
    float torn=smoothstep(19.906,19.973,time)*(1.-smoothstep(20.181,20.231,time));
    if(tense>0.) r*=mix(vec3(1.),vec3(.42,.601,.73),tense);
    if(kick+torn>.0001){
        // Short exposure centred on the launch, leaving the middle readable.
        vec2 source=mix(vec2(.397,.56),vec2(.411,.638),torn);
        vec2 v=st-source;
        float outer=smoothstep(.136,.543,length(v))*max(kick,torn);
        vec3 acc=vec3(0.);
        for(int j=1;j<=6;j++){
            vec2 samplePos=st-v*(float(j)*.027*outer);
            acc+=textureLod(img,clamp(samplePos,.002,.998),1.).rgb;
        }
        r=mix(r,acc/6.,.691*outer);
        float a=atan(v.y,v.x);
        float hash=fract(172.97*sin(floor(21.*a)*13.791));
        float edge=abs(fract(21.*a)-.5);
        float speed=(1.-smoothstep(.012,.047+min(.11,fwidth(edge)),edge))*step(.523,hash);
        r+=vec3(.103,.231,.3)*speed*outer*smoothstep(.192,.374+hash*.124,length(v));
    }
    float strike=smoothstep(20.207,20.238,time)*(1.-smoothstep(20.24,20.306,time));
    r+=vec3(.051,.167,.225)*strike;
    // The cut passes through the whole exposure. Ink in the shadows, invert
    // through the moving pressure front, then let the incandescent debris out.
    if(twoBeat && time>20.208 && time<20.564){
        float t=clamp((time-20.23)/.286,0.,1.);
        vec2 p=(st-.5)*vec2(1.77778,1.);
        vec2 dir=normalize(vec2(1.,.74));
        float u=dot(p,dir), v=dot(p,vec2(-dir.y,dir.x));
        float d=length(p),a=atan(p.y,p.x);
        float slice=v+.065*u*u+.014-.048*t;
        float rad=.018+1.1*pow(t,1.62);
        float front=rad-d+.013*sin(a*9.+d*16.)+.008*sin(a*19.);
        float wash=smoothstep(-.098,.067,front);
        float shock=exp(-abs(front)*32.)+.43*exp(-abs(front-.052)*112.);
        float reach=smoothstep(-.16,.064,t*2.56-.56-u);
        float width=.0025+.009*t+.052*smoothstep(.62,1.,t);
        float core=1.-smoothstep(.0,width,abs(slice));
        float halo=exp(-abs(slice)*19.)*(.33+.67*t);
        // Fine broken lines race across the face of the stone.
        float spoke=a*2.22817+.063*sin(d*48.+a*7.)+.016*sin(d*133.-a*11.);
        float fissure=abs(fract(spoke)-.5)*max(d,.02);
        float split=exp(-fissure*247.)*smoothstep(-.19,.019,front)*
                    (1.-smoothstep(.39,.72,d))*(.24+.76*shock);
        vec3 luma=vec3(.27,.61,.12);
        vec2 dx=vec2(.0011,0.),dy=vec2(0.,.00196);
        vec3 gx=textureLod(img,st+dx,1.).rgb-textureLod(img,st-dx,1.).rgb;
        vec3 gy=textureLod(img,st+dy,1.).rgb-textureLod(img,st-dy,1.).rgb;
        float edge=clamp(1.23*length(vec2(dot(gx,luma),dot(gy,luma))),0.,1.);
        float light=dot(clamp(r,0.,1.),luma);
        float ink=smoothstep(.27,.86,light);
        float ice=smoothstep(.13,.5,r.b-r.r+.12)*smoothstep(.52,.92,r.b);
        float tone=mix(.79*ink,.81*(1.-ink),wash);
        vec3 plate=mix(vec3(.019,.026,.105),vec3(.354,.747,1.),tone);
        plate+=vec3(.54,.74,.86)*(edge*.81+ice*.62);
        plate+=vec3(.217,.54,.82)*(shock*.64+split+halo*reach*1.78);
        plate+=vec3(.97,1.,1.)*core*reach;
        // Four beats, one continuous trajectory. Keep the slash white throughout.
        float paper=smoothstep(.19,.86,light);
        vec3 silver=vec3(.028+.77*paper+.41*edge+.44*ice);
        silver+=vec3(.8,.92,1.)*(core+.49*halo)*reach;
        vec3 printColor=mix(vec3(.045,.011,.104),vec3(1.,.922,.826),
                            1.-smoothstep(.18,.79,light));
        printColor+=vec3(.44,.12,.45)*edge+vec3(.38,.65,.92)*(shock+halo*reach+ice);
        printColor+=vec3(.91,.95,1.)*(split+core*reach);
        // Midway through a camera move a new material sweeps along the slash.
        // It changes hue and contour detail without adding another flash.
        vec3 glacier=plate;
        float ridge=clamp(edge+ice+core*reach,0.,1.);
        float offset=clamp(u,-.8,.8)*.13;
        float hatch=(.5+.5*sin(495.*(p.x-.47*p.y)))*(.09*(1.-paper));
        vec3 etched=mix(vec3(.032,.051,.17),vec3(.56,.767,.98),paper);
        etched+=vec3(.32,.64,.85)*ridge+vec3(.52,.77,.93)*(halo+core)*reach-hatch;
        vec3 teal=mix(vec3(.014,.061,.112),vec3(.08,.825,.727),tone);
        teal+=vec3(.58,.96,.93)*(ridge*.91+split+shock*.68+halo*reach);
        vec3 violet=mix(vec3(.056,.014,.19),vec3(.956,.672,.994),
                        1.-smoothstep(.19,.81,light));
        violet+=vec3(.22,.69,.93)*(ridge+.94*shock+split+halo*reach);
        violet+=vec3(.96,.22,.54)*edge*.42;
        silver=mix(silver,etched,smoothstep(.34,.66,beat-offset));
        plate=mix(plate,teal,smoothstep(1.36,1.64,beat+offset));
        printColor=mix(printColor,violet,smoothstep(2.33,2.66,beat-offset));
        plate=mix(silver,plate,smoothstep(.914,1.033,beat));
        plate=mix(plate,printColor,smoothstep(1.914,2.033,beat));
        float ignition=twoBeat?2.:3.;
        float heat=1.39*smoothstep(ignition-.114,ignition+.143,beat)-abs(slice)-.09*abs(u);
        vec3 ember=mix(vec3(.088,.012,.092),vec3(1.,.331,.041),ink);
        ember+=vec3(1.,.74,.25)*(.58*edge+halo+split+.55*shock);
        ember+=vec3(.93,.98,1.)*core;
        if(twoBeat){
            plate=glacier;
        }else{
            vec3 gold=mix(vec3(.138,.027,.06),vec3(1.,.702,.135),ink);
            gold+=vec3(1.,.81,.42)*(.77*edge+halo+split+shock*.72);
            gold+=vec3(.99,.99,1.)*core;
            ember=mix(ember,gold,smoothstep(3.24,3.67,beat-.34*abs(slice)));
        }
        plate=mix(plate,ember,smoothstep(-.044,.16,heat)*smoothstep(ignition-.094,ignition+.025,beat));
        if(beat>=0. && beat<4.){
            // A pressure ripple expands from the cut on each accent.
            float age=fract(twoBeat?.5*beat:beat);
            float wave=abs(d-.084-.843*(1.-pow(1.-age,2.)));
            float rim=exp(-wave*94.)+.26*exp(-wave*24.);
            vec3 hue=beat<1.?vec3(.93,.97,1.):beat<2.?vec3(.21,.82,1.):
                     beat<3.?vec3(.84,.54,1.):vec3(1.,.57,.18);
            if(twoBeat)hue=beat<2.?vec3(.26,.84,1.):vec3(1.,.67,.28);
            plate+=hue*(.52*rim*(1.-age)+.31*exp(-6.1*age-10.*abs(slice)));
        }
        // A short dark exposure at contact. Branches follow the opening,
        // with bright edges moving across the stone before the warm release.
        float stain=smoothstep(-.125,.08,beat)*(1.-smoothstep(.32,1.32,beat));
        float crawl=abs(fract(2.069*a+.063*sin(d*47.+3.*a)+.042*sin(d*84.-t*5.))-.5)*d;
        float fork=exp(-235.*crawl)*smoothstep(.01,.16,rad+.23-d);
        vec3 carbon=vec3(.032,.014,.079)+vec3(.38,.053,.067)*ink;
        carbon+=vec3(.92,.17,.058)*(edge*1.03+fork);
        carbon+=vec3(.87,.86,1.03)*(core*reach+.73*ice);
        plate=mix(plate,carbon,.91*stain);
        float returnColor=smoothstep(3.808,4.16,beat);
        float strength=smoothstep(-.21,.052,beat)*(1.-returnColor);
        r=mix(r,min(plate,vec3(1.)),strength);
    }
    // Each angle uses the same two-tone print. The geometry owns the
    // contour and colour boundaries. The grain stays finer than the blade.
    if(!twoBeat && beat>=-1.2001 && beat<3.9999){
        vec2 aspect=vec2(1.77778,1.);
        vec2 p=(st-.5)*aspect;
        float r0=length(p);
        float u=clamp((beat+1.2)/5.2,0.,1.);
        float phi=atan(p.y,p.x);
        vec3 weights=vec3(.238,.61,.152);
        float grain=fract(41.18*fract(dot(floor(st*vec2(766.,431.)),vec2(.11512,.09176))))-.5;
        vec2 nib=vec2(.00137,.00221);
        float scrape=sin(96.*phi+9.*r0)+.54*sin(153.*phi+29.*u+.65*sin(phi*64.));
        vec2 tip=clamp(st+nib*(.469*scrape+.835*grain),.001,.999);
        // Three short smears live on separate exposures of the moving cut.
        float exposure=floor(play*60.+.001);
        if(exposure==1155.||exposure==1156.||exposure==1165.){
            float mark=exposure==1155.?.29:(exposure==1156.?.135:-.216);
            float rake=p.y-.692*p.x;
            float drag=exp(-abs(rake)*5.37)*(.812+.19*sin(216.*rake+scrape));
            tip=clamp(tip-vec2(.787,.948)*mark*drag,.001,.999);
        }
        vec3 paint=textureLod(img,tip,.5).rgb;
        float key=dot(paint,weights);
        float blue=smoothstep(.179,.49,paint.b-paint.r)*smoothstep(.53,.95,paint.g);
        float low=dot(textureLod(img,st,3.67).rgb,weights);
        float g1=dot(textureLod(img,tip+nib.xy*vec2(1.,0.),1.).rgb-
                     textureLod(img,tip-nib.xy*vec2(1.,0.),1.).rgb,weights);
        float g2=dot(textureLod(img,tip+nib.xy*vec2(0.,1.),1.).rgb-
                     textureLod(img,tip-nib.xy*vec2(0.,1.),1.).rgb,weights);
        float line=length(vec2(g1,g2));
        float exposed=key+.82*(key-low)+.085*grain-.04*scrape*r0;
        float white=max(blue,smoothstep(.41,.482,exposed));
        float rim=smoothstep(.09,.33,line)*(1.-smoothstep(.34,.91,line));
        vec3 paper=vec3(.979,.955,.917)-.024*grain;
        vec3 black=vec3(.017,.008,.038)+.023*grain;
        vec3 crimson=vec3(.891,.034,.097);
        vec3 ink=mix(black,paper,white);
        ink=mix(ink,crimson,.64*rim*(1.-blue));
        // Broken dry-brush rays on the outer rim, never over the eye.
        float thrust=smoothstep(-.031,.058,beat)*smoothstep(.218,.787,r0);
        float fibre=(phi+3.1416)*33.+.093*scrape+.027*grain;
        float keyAngle=floor(fibre);
        float seed=fract(471.23*sin(keyAngle*7.417+floor(beat*1.7)));
        float ray=abs(fract(fibre+.146*sin(13.*r0+keyAngle))-.5);
        float streak=(1.-smoothstep(.023,.045+.148*seed,ray))*smoothstep(.38,.63,seed);
        ink=mix(ink,mix(paper,black,step(.5,seed)),thrust*streak);
        // A single sharp taper follows the last head-on reveal.
        if(beat>=3.2){
            float finish=clamp((beat-3.2)*1.25,0.,1.);
            vec2 dir=normalize(vec2(1.,.744));
            float xx=dot(p,dir),yy=dot(p,vec2(-dir.y,dir.x));
            float tooth=fract(151.79*sin(floor(xx*26.)*6.823));
            float cut=yy+.027*xx*xx;
            float chip=abs(cut);
            float width=(.008+.055*finish)*max(0.,1.-.894*abs(xx));
            float fringe=width*(1.36+tooth*.76)+.004*scrape;
            ink=mix(ink,black,1.-smoothstep(.003,.009,chip-fringe));
            ink=mix(ink,crimson,1.-smoothstep(.0,.006,chip-width*1.24));
            ink=mix(ink,paper,1.-smoothstep(.0,.005,chip-width));
            float shard=abs(cut+.134*xx-.086)*15.+abs(xx-.48);
            float skid=abs(cut-.086*xx-.067)*26.+abs(xx+.47);
            ink=mix(ink,paper,1.-smoothstep(.41,.47,min(shard,skid)));
        }
        r=ink;
    }
    // A brief rush back into the colour image carries the shock outwards.
    if(!twoBeat && time>=20.516 && time<21.272){
        float age=time-20.516;
        float rush=1.-smoothstep(.034,.215,age);
        vec2 d=st-.5;
        vec3 samples=vec3(0.);
        for(int j=0;j<6;j++)samples+=textureLod(img,st-d*.047*float(j)*rush,1.3).rgb;
        vec3 graded=mix(r,min(vec3(1.),samples/6.),.64*rush*smoothstep(.08,.493,length(d)));
        float hold=1.-smoothstep(.103,.557,age);
        graded.g*=1.-.52*hold;
        graded.b*=1.-.362*hold;
        r=graded;
    }
    if(duress.w>0.){
        // Keep faces and the advancing front legible. Colour the spill
        // from the winning element and let the lake darken as the core contracts.
        vec2 d=(st-.5)*vec2(1.52,1.);
        float rim=smoothstep(.185,.94,length(d));
        float pressure=duress.x;
        vec3 tint=pressure>0.?vec3(1.,.35,.066):vec3(.065,.56,1.);
        r*=1.-duress.w*(.204+.18*abs(pressure))*rim;
        r+=tint*abs(pressure)*.104*rim*(1.-r);
        float hit=duress.y;
        if(hit>.005){
            vec2 axis=st-vec2(.5+.15*pressure,.50);
            vec3 trail=vec3(0.);
            for(int j=1;j<=4;j++)
                trail+=textureLod(img,st-axis*(.021*float(j)*hit),1.).rgb;
            r=mix(r,min(vec3(1.),trail*.25),rim*hit*.48);
        }
        float pinch=duress.z;
        // Preserve a small luminous nucleus at the instant of compression.
        float shadow=pinch*smoothstep(.043,.355,length(d));
        r=mix(r,r*vec3(.454,.446,.69)+vec3(.022,.012,.041),shadow);
    }
    r=mix(r,vec3(1.,.937,.86),flash);
    // Expose each moving camera along the pan. The second pass composites
    // at a soft traveling edge, so two faces never linger on top of each other.
    if(handoff!=0){
        float u=shutter.x;
        float weight=sin(3.14159*u);
        vec2 lane=shutter.yz;
        vec2 offset=st-.5;
        bool iris=length(lane)<.01;
        float distance=iris ? length(offset*vec2(1.43,1.))-.394 : dot(offset,lane);
        vec2 vector=iris ? offset*.93 : lane;
        vec2 stride=vector*vec2(.082,.134)*weight*weight;
        vec3 streak=vec3(0.);
        for(int i=-5;i<=5;i++){
            vec2 point=st+stride*(float(i)/5.);
            streak+=textureLod(img,clamp(point,.002,.998),1.+1.36*weight).rgb*(6.-abs(float(i)));
        }
        r=mix(r,min(vec3(1.),streak/36.),.87*weight*weight);
        if(handoff==2){
            float edge=1.62*u-.81-.79*distance;
            float show=smoothstep(-.245,.245,edge);
            if(play>23.231 && play<23.88){
                // Hand the moving image across the field during the whip.
                float pan=u-u*(1.-u)*distance*1.31;
                show=clamp(pan,0.,1.);
            }
            vec3 prev=texture(otherView,st).rgb;
            r=mix(prev,r,show);
            if(iris) r+=vec3(.046,.103,.133)*weight*exp(-37.*abs(edge+.019));
        }
    }
    outp=vec4(r,1.);
}
"""


# Evaluate both funnels in the same vertex and material passes as the cast.
VERT=VERT.replace('    if(k==68){',vortex.VERTEX+'\n    if(k==68){',1)
FRAG=FRAG.replace('    if(k==69){',vortex.SURFACE+'\n    if(k==69){',1)


# The arc continues forward through all three angles. The map has slope 1
# at the outer handles so the live cameras either side keep their velocity.
SLOW=np.array([[1255.,1255.],[1260.,1258.7],[1279.,1261.76],[1298.,1263.14],
               [1320.,1265.72],[1330.,1270.]])
def original_frame(frame):
    frame=clash_frame(frame)
    if frame<=1255: return frame
    if frame>=1330: return frame-60
    x,y=SLOW.T
    slopes=(1.,.319,.098,.087,.191,1.)
    i=np.searchsorted(x,frame,side="right")-1
    d=x[i+1]-x[i]
    u=(frame-x[i])/d
    return (y[i]*(1.-u)**2*(1.+2.*u)+y[i+1]*u*u*(3.-2.*u)+
            d*u*(1-u)*(slopes[i]*(1.-u)-slopes[i+1]*u))

class Render:
    def __init__(self,width,two_beat=False):
        import foam
        foam.install()
        self.two_beat=two_beat
        self.ctx=g=gl.create_standalone_context(require=330)
        print(g.info['GL_RENDERER'],flush=True)
        self.size=(width,width*9//16)
        self.mix=g.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.particles=g.program(vertex_shader=PV,geometry_shader=PG,fragment_shader=PF)
        self.post=g.program(vertex_shader=QUAD,fragment_shader=POST)
        self.quad=g.vertex_array(self.post,[])
        self.grid={}
        self.mask=g.depth_texture((1536,1536));self.mask.compare_func=''
        self.shadow=g.framebuffer(depth_attachment=self.mask)
        self.rtt=g.texture((width//2,width*9//32),4,dtype='f2')
        self.mirror=g.framebuffer([self.rtt],g.depth_renderbuffer(self.rtt.size))
        self.col=g.texture(self.size,4,dtype='f2')
        self.dep=g.depth_texture(self.size);self.dep.compare_func=''
        self.scene=g.framebuffer([self.col],self.dep)
        self.aa=g.framebuffer([g.renderbuffer(self.size,4,samples=4,dtype='f2')],g.depth_renderbuffer(self.size,samples=4))
        self.output=g.simple_framebuffer(self.size)
        self.previous=g.texture(self.size,4)
        self.bridge=g.framebuffer([self.previous])
        self.post['otherView']=3
        self.post['twoBeat']=self.two_beat
        self.dummy=g.texture((2,2),4)
        self.sbuf=g.buffer(reserve=15*4*7500,dynamic=True)
        self.ss=g.vertex_array(self.particles,[(self.sbuf,"4f 4f 3f 4f","ps","tint","meta","motion")])
        self.world=g.texture(self.size,4,dtype='f2')
        self.back=g.framebuffer([self.world])
        self.mix['behind']=3
        self.mix['shadowTex']=0;self.mix['mirrorTex']=1;self.mix['resolution']=self.size
        self.post['img']=0;self.post['dep']=1
        self.env=grove()
        self.upload(self.env,'bg')
    def upload(self,items,batch):
        for name,part in items.parts.items():
            key=batch+name
            if key not in self.grid:
                v,idx=geometry(name);g=self.ctx
                ib=g.buffer(reserve=4*16*max(128 if name=='halo' else 3600,len(part)),dynamic=True)
                vao=g.vertex_array(self.mix,[(g.buffer(v),'3f 3f','point','normal'),(ib,'3f 3f 3f 3f 4f /i','col0','col1','col2','origin','tint')],g.buffer(idx))
                self.grid[key]=ib,vao
            ib,vao=self.grid[key];ib.write(np.asarray(part,dtype='f'))
    def frame(self,t,effects=True,measure=False):
        t=track_time(original_frame(t*60.)/60.)
        for cut,span,x,y in CUTS:
            if abs(t-cut)<span:
                # Sample both sides at playback speed on entry and exit, easing
                # each view to its own boundary. No dependency on the last frame.
                u=(t-cut+span)/(2.*span)
                before=cut-max(.00001,span*(1.-u)**2)
                after=cut+max(.00001,span*u*u)
                ramp=(u,x,y)
                _,a=self._view(before,effects,measure,1,ramp)
                self.ctx.copy_framebuffer(self.bridge,self.output)
                rgb,b=self._view(after,effects,measure,2,ramp)
                return rgb,a+b
        return self._view(t,effects,measure,0,(0.,0.,0.))
    def _view(self,seconds,effects,measure,phase,ramp):
        t=story_time(seconds)
        scene,eye,at,lens,bank,focus,ap=animate(t)
        eye,at,lens,bank=tracking(seconds,eye,at,lens,bank)
        beat=(output_time(seconds)*60-PULSE_START)/PULSE_STEP
        frame=output_time(seconds)*60
        if not self.two_beat and INK_CUTS[0]-1.e-5<=frame<INK_CUTS[-1]-1.e-5:
            eye,at,lens,bank=impact_camera(scene,t,frame)
        elif -.1<beat<4.:
            # Lens and roll kick into the next downbeat and settle under inertia.
            step=2 if self.two_beat else 1
            for j in range(0,4,step):
                age=(beat-j)/step
                kick=window(age,-.086,.076,.107,.88)
                lens-=kick*(.64+.125*j)
                bank+=kick*(.006,-.007,.008,-.009)[j]
        if phase:
            # Pan both real cameras through their outer handles. The departing
            # subject clears the centre just as the next subject enters it.
            u,x,y=ramp
            right=unit(np.cross(at-eye,V(0,1,0)))
            up=unit(np.cross(right,at-eye))
            pan=(right*x+up*y)*np.linalg.norm(at-eye)*np.tan(radians(lens*.5))
            at=at-pan*(u*u if phase==1 else -(1.-u)**2)*1.54
        self.upload(scene,'fg')
        g=self.ctx;m=self.mix
        self.dummy.use(3)
        m['eclipsed']=scene.eclipse
        m['playhead']=output_time(seconds)
        m['mood'].write(scene.mood)
        m['gaze'].write(scene.gaze)
        m['pockets'].write(gas_cells(t))
        m['bore']=scene.bore
        if scene.spine is not None:m['spine'].write(scene.spine)
        g.enable_only(gl.DEPTH_TEST)
        self.dummy.use(0);self.dummy.use(1)
        sun=V(-.482,1.,.24)
        view=cam(eye,at,lens,bank)
        target=V(at[0],.55,at[2])
        light=cam(target+12*unit(sun),target,0,ortho=6.2)
        m['lightspace'].write(light.T.copy())
        m['sun']=tuple(sun);m['magic']=tuple(scene.star);m['flare']=scene.glow
        m['blue']=scene.flashlight;m['red']=tuple(scene.flame);m['ice']=tuple(scene.ice);m['t']=t
        m['flowTime']=t+flow_offset(output_time(t))
        for i in range(2):
            m['source'+str(i)]=tuple(scene.actors[i] if i<len(scene.actors) else V(0,50,0))
        rip=(scene.ripples[-4:]+[(0.,0.,0.,0.)]*4)[:4]
        m['waves'].write(np.asarray(rip,dtype='f'))
        for j in (0,1,2):
            if j==0:
                self.shadow.use();self.shadow.clear()
                vp=light;pos=eye
            if j==1:
                self.mirror.use();self.mirror.clear(.98,.825,.655)
                self.mask.use(0)
                pos=eye*V(1,-1,1)
                vp=cam(pos,at*V(1,-1,1),lens,-bank)
            if j==2:
                self.aa.use();self.aa.clear(.98,.825,.655)
                self.rtt.use(1);vp=view;pos=eye
            m['eye']=tuple(pos);m['passid']=j;m['vp'].write(vp.T.copy())
            def draw(batch,collection,soft):
                for name,parts in collection.parts.items():
                    if (name in ('jelly','drop','bore'))!=soft:continue
                    if name=='water' and j!=2:continue
                    self.grid[batch+name][1].render(instances=len(parts))
            draw('bg',self.env,False)
            draw('fg',scene,False)
            if j==2:
                # Resolve just the opaque layers. Never sample the target being drawn into.
                g.copy_framebuffer(self.back,self.aa)
                self.aa.use();self.world.use(3)
            draw('fg',scene,True)
        count=0
        if effects and scene.sparks:
            g.enable(gl.BLEND);g.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA;self.aa.depth_mask=False
            self.sbuf.write(np.asarray(scene.sparks,dtype='f'))
            self.particles['vp'].write(view.T.copy());self.particles['zoom']=1/np.tan(radians(lens/2))
            if measure:
                qry=g.query(primitives=True)
                with qry:self.ss.render(gl.POINTS,vertices=len(scene.sparks))
                count=qry.primitives
            else:self.ss.render(gl.POINTS,vertices=len(scene.sparks))
            self.aa.depth_mask=True
        g.copy_framebuffer(self.scene,self.aa);self.output.use();g.enable_only(0);self.col.build_mipmaps(0,5)
        self.col.use(0);self.dep.use(1)
        self.mask.use(2)
        self.post['sunDepth']=2
        self.post['fromClip'].write((light@np.linalg.inv(view)).T.astype('f').copy())
        self.post['focal']=np.linalg.norm(eye-at)*focus;self.post['aperture']=ap
        self.post['time']=t
        self.post['play']=output_time(seconds)
        self.post['beat']=beat
        self.post['flash']=scene.flash
        self.post['duress']=getattr(scene,'duress',(0.,0.,0.,0.))
        self.post['shutter']=ramp
        self.post['handoff']=phase
        self.previous.use(3)
        self.quad.render(vertices=3)
        data=None if phase==1 else self.output.read(components=3,alignment=1)
        err=g.error
        if err!='GL_NO_ERROR':raise RuntimeError(err)
        return data,count


def grove():
    g=Scene()
    g.geom('orb',V(-6,4,0),V(46,41,47),'ffccb5',61)
    g.geom('water',V(-5.,0,0),V(31.,1,26.),'405399',12)
    realm.scenery(g,Rig,V,X,Y,Z,S)
    return g


def newscene(t):
    g=Scene()
    g.bore=0.
    g.spine=None
    realm.drift(g,t,Rig,V,X,Y,Z,S)
    g.star=V(0,0,0);g.glow=.014;g.flashlight=0.;g.flash=0.
    g.flame=g.ice=V(0,-99,0)
    return g


def blink(t,*times):
    return max([window(t,q-.085,q-.021,q+.031,q+.135) for q in times]+[0.])


def jelly(g,t,who,pos,yaw=0,tilt=0,roll=0,stretch=1.,size=1.,mood=(0,0,.12,.8),
          gaze=(0.,0.,1.,0.),hands=0.,flap=0.):
    # The determinant remains constant through squash, then the crown rocks on a delay.
    base=Rig(g,pos,Y(yaw)@Z(roll)@X(tilt))
    sx=.912*size/sqrt(stretch)
    sy=.792*size*stretch
    body=base.joint(O,S(sx,sy,.953*sx))
    color=('ff3d3e','18b6fd','bf60fd')[who]
    accent=('ffa527','82ebff','fff485')[who]
    g.mood[who]=V(*mood);g.gaze[who]=V(*gaze)
    if who<2:
        g.actors.append(pos)
        if who==0:g.flame=pos
        else:g.ice=pos
    body.add(O,1.,color,40+who,m='jelly')
    # The forehead token, ears and paws are separate meshes.
    # Fin and ornament lag, with damped responses to launch, braking and landing.
    lag=0.
    for tick,amplitude in (((7.065,.26),(8.88,-.19),(20.51,.19),(25.807,.29),(28.24,.36)) if who==0 else
                           ((7.02,-.23),(19.534,.29),(26.194,-.254),(28.24,.139))):
        if 0<t-tick<1.1:
            lag+=amplitude*sin((t-tick)*19.)*exp(-4.74*(t-tick))
    wobble=.111*sin(t*6.4+who)+.435*(stretch-1.)+.222*flap+lag
    bumped=smooth(28.18,28.29,t) if who==0 else 0.
    crown=base.joint((-.14*bumped*size,sy*.743,.007),Z(.071*sin(t*5.12+who)+lag+.261*bumped)@S(size))
    if who==0:
        for side in (-1,1):
            angle=.447+.13*side*sin(6*t-.3)+.1*flap
            horn=crown.joint((side*.444,-.085,-.012),Z(-side*angle)@X(-.49-wobble))
            horn.add((0,.211,0),(.138,.196,.138),'ffe281',23,m='bud')
            horn.add((0,.096,0),(.156,.064,.16),'c62336',3)
            horn.add((0,.139,0),(.145,.027,.147),'ffb745',7)
            horn.add((0,.207,0),(.144,.014,.145),'f29629',3)
            wing=base.joint((side*.762*size,.015,-.072),Z(-side*(.56+.29*sin(t*12)+wobble))@S(side*size,size,size))
            for i in range(3):
                feather=wing.joint((i*.078,-i*.069,-.09),Z(-.49-i*.52))
                feather.add((0,.186,0),(.087,.268-i*.031,.075),('ff952f','ff5726','e92347')[i],7,m='bud')
        # Openwork coronet with a ruby centre. The gold band and flame tilt
        # together when the little one bounces off it.
        circlet=crown.joint((-.021-.087*bumped,.124-.035*bumped,.051),Z(.121+.317*bumped+lag))
        for i in range(10):
            a=i*pi/5.
            point=V(.241*sin(a),.04+.162*(1.-i%2),.221*cos(a))
            rim=V(.241*sin(a),.029,.221*cos(a))
            next_rim=V(.241*sin(a+.62832),.029,.221*cos(a+.62832))
            rise=V(.241*sin(a+.62832),.04+.162*(i%2),.221*cos(a+.62832))
            circlet.span(point,rise,.024,'ffbd39',3,'log')
            circlet.span(rim,next_rim,.034,'ffc04e',3,'log')
            if not i%2:
                circlet.add(point,.036,'fff9a9',7,m='bead')
                circlet.add(rim+V(.0,.056,0.),(.036,.068,.037),'fa4c26' if i else 'ed1451',3,m='shard')
        tuft=crown.joint((.0,.166,-.025),X(-.27+wobble)@Z(-.35+.21*sin(5*t)+lag+.453*bumped))
        tuft.add((0,.166,0),(.136,.25,.152),'ff5718',7,m='drop')
        tuft.add((-.042,.112,.112),(.088,.176,.082),'ffcf38',7,m='drop')
        tuft.add((-.163,.115,0),(.054,.11,.063),'ff9427',7,Z(.43),m='drop')
        g.spark(tuft.world((0,.19,.06)),.35*size,'ff672d',.6)
        body.add((0,.526,.759),(.097,.106,.059),'ffb652',3,m='star')
    elif who==1:
        for side in (-1,1):
            tip=.51+.081*sin(t*7.5+side)-.3*flap+.29*(1.-stretch)
            ear=crown.joint((side*.375,-.02,-.053),Z(-side*tip)@X(-.31+wobble*.51))
            ear.add((0,.278,0),(.149,.408,.131),'cfedff',1,m='bud')
            ear.add((0,.308,.068),(.101,.319,.091),'65cfff',8,m='bud')
            ear.add((0,.299,.143),(.047,.214,.046),'a296f4',7,m='bud')
            ear.add((0,.097,.006),(.172,.04,.163),'ffe192',3,m='gem')
            for j in range(3):
                fin=body.joint((side*.873,.101-j*.108,-.092),Z(-side*(1.26+.35*j+.133*sin(6*t))))
                fin.add((0,.136,.02),(.088,.266,.09),'b3f5ff' if j!=1 else '6eb7ff',8,m='bud')
        # A tiny orbit of pearls and a sapphire.
        for i in range(-5,6):
            a=.14*i
            y=.578+.089*(1.-cos(3*a))
            body.add((.85*sin(a),y,.759*cos(a)),.034,'ecfbff',3,m='bead')
        body.add((0,.551,.796),(.114,.151,.058),'fff9b7',3,m='shard')
        body.add((0,.553,.835),(.085,.121,.049),'3faaff',8,m='shard')
    else:
        crown.add((0,.31,0),(.25,.25,.16),'ffd45b',7,Z(t*.4),m='star')
        for s in (-1,1):
            crown.add((s*.245,.183,.014),(.067,.136,.079),'fff08f',23,Z(-.57*s),m='bud')
    for side in (-1,1):
        lift=hands*(1. if (side>0)==(who==0) else .44)
        arm=base.joint((side*(.83-.244*lift)*sx,sy*(-.354+.789*lift+.046*sin(5.81*t+side)),sx*(.561+.191*lift)),Z(-side*(.97+lift*1.15)))
        arm.add(O,V(.158,.198,.157)*size,'ff7464' if who==0 else '76ebff' if who==1 else 'e3b5ff',44,m='drop')
    return body


def pollen(g,t,at):
    for j in range(162):
        a=2.399*j
        x=(j*1.61803+7.-at[0]+sin(a+t*.47))%15.-7.5
        pos=V(at[0]+x,.24+(j*.12463)%8.3+.27*cos(t+j),-5.5+(j*1.4726)%4.97)
        amp=.165+.64*(.5+.5*sin(j+t*3))
        g.spark(pos,.047+.053*sin(j*.7)**2,'ffdf78' if j%3 else '90fff5',amp,1)
        if j%4==0:g.spark(pos,.33,'ffac2a',amp*.37)

FIRE='ff481b';GOLD='ffbc3e';CYAN='18d7ff';MOON='a2faff';PINK='f95dff'
R0=V(-2.24,0.,0.);B0=V(2.24,0.,0.)
BLUE=V(-1.,0.,0.);MID=V(-5.,.0,0.);HIT=V(-8.92,8.29,.0)
def arc(g,p,r,c,power,rot=I,count=52,w=.048):
    for j in range(count):
        a=j*2*pi/count
        g.spark(p+rot@V(cos(a)*r,sin(a)*r,0),w,c,power,0)


def line(g,a,b,r,c,mat=7,mesh='gem'):
    d=b-a; length=np.linalg.norm(d)
    if r>.0008 and length>.0002:g.geom(mesh,(a+b)*.5,V(r,length*.521,r),c,mat,fit(d))


def ring(g,o,r,c,R=I,k=7):
    if r>.007:g.geom('halo',o,r,c,k,R)


def seal(g,t,o,r,warm,R=I,complexity=10):
    if r<.02:return
    a,b=(GOLD,FIRE) if warm else (MOON,CYAN)
    m=R@Z((.766 if warm else -.691)*t)
    for scale,c in [(1.,b),(.936,a),(.788,b),(.61,a),(.37,b)]:
        ring(g,o,r*scale,c,m)
    for j in range(complexity):
        rad=j*2*pi/complexity
        d=m@Z(rad)
        u=d@V(r*.863,0,.014)
        g.geom('shard',o+u,V(.024,.069,.032)*r,a,7,d@Z(1.571))
        g.spark(o+u,.11*r,b,.47,1,rad+t)
        line(g,o+d@V(r*.615,0,0),o+d@Z(pi*4/complexity)@V(r*.615,0,0),.006*r,a)
        for k in (1,2,3):
            f=d@Z(k*1.571/complexity)
            line(g,o+f@V(.892*r,0,.0),o+f@V(.92*r,0,0),.006*r,a)
    arc(g,o,r,b,.55,m,64,r*.082)


def streak(g,t,points,w,c,hot,fluid=False):
    # Tapers from a broad head to a pointed tail. End points are world positions.
    for j,(a,b) in enumerate(zip(points,points[1:])):
        u=j/len(points);width=w*(1-u)**.77
        line(g,a,b,width,c,63 if fluid else 7,'orb' if fluid else 'gem')
        g.geom('gem',a,width,c,63 if fluid else 7)
        g.spark(a,width*2.55,c,.298)
        if not fluid:
            line(g,a+V(0,0,width*.66),b+V(0,0,width*.66),width*.48,hot,7)
        if j%2==0:
            g.spark(a+V(0,width*.67,.021),.088,hot,.88,3,.16*sin(j+t),2.1)


def bolt(g,t,a,b,c=CYAN,w=.018,amp=.16,seed=0):
    prev=a;step=int(t*21)*5.74+seed
    for j in range(1,12):
        f=j/11
        p=blend(a,b,f)+V(sin(26.23*j+step),cos(j*36.1+step),.48*cos(24*j+step))*(amp*sin(f*pi))
        line(g,prev,p,w,c)
        line(g,prev+V(0,0,w),p+V(0,0,w),w*.56,'efffff')
        g.spark(p,.145 if t<23.2 else .086,c,1.27 if t<23.2 else .73)
        prev=p


def spray(g,p,dt,power,warm=False,both=False,seed=0,small=False):
    if not 0.<dt<1.68:return
    g.ripple(p,dt,power*.572)
    for j in range(54 if small else 123):
        d=dt-.112*(j*1.732%1)
        if d<0:continue
        a=2.39996*j+seed
        s=.41+.59*(j*.613%1.)
        size=.023+.024*(j*.181%1.)
        vel=V(cos(a)*(1.46+2.66*s),(1.4+4.57*(1-s)),sin(a)*(1.46+1.84*s))*power
        isfire=warm if not both else j%2
        c=('ff791c' if j%3 else 'ffe245') if isfire else ('74fcff' if j%3 else '45aaef')
        g.launch(p,vel,d,size*power,c,1.33*smooth(1.19,.47,d),5 if isfire else 4)
        if j%4==0 and not small:
            s1=p+vel*((1.-exp(-d*.84))/.84)-V(0,5.54*d*d,0.)
            if s1[1]>.028 and d<.95:
                g.geom('drop',s1,V(.85,1.84,.85)*(size*1.63*power),FIRE if isfire else CYAN,44,fit(vel-V(0,11.*d,0)))
    if not small and dt<.53:
        ht=power*dt*(4.21-7.87*dt)
        if ht>.002:
            r=.21+dt*power*1.62
            g.geom('crown',p,V(r,ht,r),FIRE if warm else CYAN,63,Y(dt*.76))


def blast(g,t,p,time,scale=1.,dual=True):
    age=t-time
    if age<=0 or age>1.49:return
    env=smooth(1.43,.14,age)
    g.spark(p,(.972+1.86*age)*scale,'ffebca',env*(.71+1.64*smooth(.606,.0,age)))
    for i in range(152):
        a=i*2.4
        s=.36+.96*(i*.618%1.)
        v=V(cos(a)*7.3,6.3*sin(a)+.41,sin(6.*a)*5.14)*s*scale
        col=CYAN if dual and i%2 else ('ff9022' if i%3 else 'ffcc53')
        g.launch(p,v,age,(.021+i%4*.017)*scale,col,1.46*env,5)
        if i%4==0:
            q=p+v*age-V(0,4.74*age*age,0)
            if q[1]>.023:
                w=(.122-.06*(i*.412%1))*env*scale
                g.geom('drop',q,V(.73,2.45,.73)*max(w,.004),col,44,fit(v-V(0,9.48*age,0)))
    for j in range(3):
        phase=age-.061*j
        if .002<phase<.74:
            r=scale*(.17+phase*(8.67+j*.74))
            R=X(.48+j*.48)@Y(.37*j)
            ring(g,p,r,(CYAN,GOLD,'ffedca')[j],R)
            arc(g,p,r,(GOLD,CYAN,MOON)[j],.76*env,R,88,.15*scale)


def meteor(g,t,p,size):
    if size<.016:return
    phase=Y(.69*t)@Z(-.281*t)
    g.geom('comet',p,size,'481f23',62,phase)
    g.spark(p,size*2.54,'ff430d',.93)
    for j in range(51):
        angle=j*2.4
        y=.97-1.94*j/50
        ux=sqrt(max(0.,1-y*y))
        r=.052+.167*((j*.731)%1.)
        v=phase@V(ux*sin(angle),y,ux*cos(angle))
        shear=V(-.574,.819,0)
        peel=smooth(20.351+.038*(j*.63%1),20.513,t)
        offset=shear*np.sign(np.dot(v,shear))*peel*(.86+.37*cos(j))
        g.geom('stone',p+size*v*(.99+.108*sin(t*4+j))+offset,V(.87,1.3,.95)*size*r,'352031',62,phase@X(j+peel))
        q=V(.734*cos(angle),.423,.697*sin(angle))
        q1=p+size*q
        length=size*(.741+1.245*sin(j*2.57+t*3.25)**2)
        g.geom('bud',q1+V(-.332*length,length*.58,0),V(.107*size,length*.764,.144*size),FIRE if j%2 else GOLD,64,Z(.43+.127*cos(t*3+j)))
        f=(t*1.633+j*.3889)%1.
        g.spark(q1+V(-.68,2.35,.073)*size*f,.188*size,'ff7521',1.34*(1.-f),3,1.92,3.2)
    for i in range(2):
        ring(g,p,size*(1.1+i*.09),('ff671e','ffbd57')[i],Z(t*.38)@X(1.423+i*.15+.781*window(t,12.06,12.77,12.93,13.61)))


def water_blade(g,t,q,d,extent):
    if extent<.012:return
    u=unit(V(d[1],-d[0],0))
    basis=np.stack([u,d,np.cross(u,d)],axis=1)
    g.geom('sickle',q,extent,'15d8ff',67,basis)
    for j in range(43):
        x=(j/42-.5)*2.
        p=q+extent*(u*x-d*.53*x*x)
        bright=.62+.36*cos(3.69*x+14.5*t)
        g.spark(p,extent*(.057+.072*(1.-x*x)),CYAN,.77*bright)
        if j%6==0:g.spark(p,.037*extent,'efffff',1.34,1,j+t)
        travel=(t*3.14+j*.3618)%1.
        spraywidth=extent*(.027+.011*sin(39.*x))*(1.-.79*travel)
        vec=-d*(.125+.419*travel)+u*travel*x*.225+V(0,0,.064*sin(3.13*j+3.77*t))
        if j%2:
            g.geom('drop',p+vec*extent,V(.72,1.85,.72)*spraywidth,'48dbff',44,fit(vec))
        g.spark(p+vec*extent,.055*extent,MOON,1.04*(1.-travel),3,2.16,2.71)


def breath_state(t):
    # Slow intake, a beat at full stretch, then a controlled release.
    return window(t,16.102,16.687,16.754,17.277)


def mouth_vapour(g,t,b):
    # One emitter at the positive local X corner, screen right in the focus shots.
    if not 16.098<t<20.2:return
    if t<19.742:
        # Emitter lives on the caster's clock across both sides of the leaf cut.
        # A live wisp remains at the lip until the instant the jet takes over.
        start,stop=16.098,SHOT
        zoom=smooth(18.363,18.737,t)
        life=.382-.065*zoom
        volume=(.965-.204*zoom)*(.958+.053*cos(7.4*t))
        pressure=.53+.47*smooth(16.138,16.68,t)
        pressure*=1.-smooth(SHOT,SHOT+.176,t)
    else:
        start,stop,life,volume=19.757,19.933,.23,.586
        pressure=1.
    opening=g.mood[1,2]
    held=window(t,16.068,16.411,19.672,20.249)*(1.-smooth(.71,1.306,opening))
    width=.055+.108*g.mood[1,3]+.047*held
    half_height=.011+.094*opening
    corner=b.world((.969*width,-.18-.38*half_height-.016*held,1.058))
    # Timed pool: enumerate only births still alive rather than a finite burst.
    first=max(0,int((t-life-start)/.012))
    last=int((min(t,stop)-start)/.012)+1
    for j in range(first,last):
        born=start+.012*j+.009
        a=(t-born)/life
        if not .0<a<1. or born>stop:continue
        env=pressure*smooth(start,start+.047,born)
        if start>SHOT:env*=smooth(stop,stop-.073,born)
        mass=env*(1.-a**1.52)*smooth(1.,.593,a)
        r=(.022+.156*a+.081*a*a)*(.978+.169*sin(j*1.861))*volume**.52
        outward=1.034*a-.156*a*a+.092*a*sin(10.97*a+1.52)
        climb=-.103*sin(pi*a)+.459*a**2+.081*a*sin(14.*a+1.)
        disp=b.r@V(outward,climb,.363*a+.154*sin(2.765*a))
        # As the head tilts up, let the escaping wisp drift below the eye.
        deflect=window(t,19.139,19.355,19.547,19.699)
        q=corner+disp*volume+V(.086,-.249,0.)*deflect*a
        mass*=1.-.213*deflect*a
        g.spark(q,r,'edfaff',1.097*mass,6,.44+sin(7.1*a+j*.113)*2.,1.34)
        if j%2:
            g.spark(q+b.r@V(.037*a,.061*a*sin(15.*a),.033*a),r*.81,
                    'ffffff',.841*mass,6,1.41*j+a,1.42)


SHOT=19.53
CONTACT=20.23


def pressure_pose(t):
    """The last push against the lake and the slide are anchored in world space."""
    shock=window(t,15.528,15.681,15.99,16.312)
    ready=window(t,16.084,16.677,19.458,19.545)
    take=window(t,19.457,19.531,19.568,19.738)
    load=window(t,19.183,19.442,19.479,19.533)
    dt=max(0.,t-SHOT)
    # Water drag slows the horizontal reaction impulse.
    slip=4.86*(1.-exp(-4.32*dt))
    squash=window(t,19.559,19.644,19.683,19.83)
    spring=window(t,19.703,19.791,19.809,19.931)
    bob=.108*sin(dt*28.)*exp(-dt*5.4)
    stretch=(1.+.135*shock-.172*ready+.019*sin(15.32*t)*ready
             -.243*load+.196*take-.414*squash+.116*spring+bob)
    breath=breath_state(t)
    stretch+=.212*breath
    yaw=-1.311+.709*ready+.174*shock-.238*load+.517*smooth(19.639,19.95,t)
    pitch=-.423+.481*ready-.19*shock-.166*load-.285*take+.473*squash+.292*smooth(19.68,20.2,t)-.128*breath+.113*window(t,16.771,17.271,18.713,18.956)
    bank=-.054*ready+.055*shock+.115*load-.186*take-.318*squash+.134*spring
    # A short lunge precedes the recoil. The feet of the jelly stay in the lake.
    x=-1.+.185*load-.386*take+slip
    pos=V(x,.734*stretch*(1.+.119*breath)-.109*squash+.079*spring,.058*sin(8.*dt))
    return pos,yaw,pitch,bank,stretch


def nozzle(t):
    pos,yaw,pitch,bank,stretch=pressure_pose(t)
    sx=.912/sqrt(stretch)
    return pos+(Y(yaw)@Z(bank)@X(pitch))@V(0.,-.219*.792*stretch,1.027*.953*sx)


ORIGIN=nozzle(SHOT)
CONTACT_POINT=HIT+V(.0,.0,2.62)
ATTACK=unit(HIT-ORIGIN)
CROSS=unit(V(ATTACK[1],-ATTACK[0],0.))
NORMAL=np.cross(CROSS,ATTACK)


def blade_path(t):
    # Fast release, a cutaway to the skidding caster, then a pass along the
    # near hemisphere. Avoid advancing the blade inside the rock before contact.
    age=max(0.,t-SHOT)
    # Cover the long middle in constant forward motion, with a brief pressure
    # impulse at release and a second acceleration as the crescent closes in.
    u=min(1.,max(0.,(screen_time(t)-screen_time(SHOT))/(screen_time(CONTACT)-screen_time(SHOT))))
    f=min(1.,.168*(1.-exp(-28.*u))+.367*u+.465*u**4.86)
    travel=blend(ORIGIN,HIT,f)
    travel+=V(0,0,2.62)*smooth(.425,.953,f)
    if t>=CONTACT:
        travel=blend(CONTACT_POINT,HIT,smooth(CONTACT,20.43,t))
        travel+=ATTACK*max(0.,t-20.43)*13.634*smooth(20.43,20.508,t)
    extent=.052+1.51*(1.-exp(-27.9*age))+1.961*smooth(.269,.708,age)
    return travel,extent


# Frame numbers in the final 60 Hz print. Every panel samples the same
# advancing simulation, including the eye insert and the backlit wide.
INK_CUTS=(1146,1149,1152,1155,1159,1162,1165,1168,1172)
def impact_camera(scene,t,frame):
    i=int(np.searchsorted(INK_CUTS,frame+1.e-5,side='right'))-1
    a=(frame-INK_CUTS[i])/(INK_CUTS[i+1]-INK_CUTS[i])
    if i==0:
        # The eye lives on the curved shell, not a screen-space cutout.
        pos,yaw,pitch,roll,stretch=pressure_pose(t)
        basis=Y(yaw)@Z(roll)@X(pitch)
        eye=scene.ice+basis@V(.205,.095,1.913-.21*a)
        at=pos+basis@V(.297,.016,.813)
        scene.mood[1]=V(.051,.998,.112,.0)
        scene.gaze[1]=V(-.18,.16,.81-.36*a,.0)
        return eye,at,31.1,-.155-.033*a
    if i==1:
        target=blade_path(t)[0]+V(-.08,.029,.015)
        return target+V(2.465,-2.87,1.58-.37*a),target,41.5,-.71
    if i==2:
        return HIT+V(.51,-.773,10.4-.83*a),HIT,42.7,.047
    if i==3:
        target=HIT+V(-.598+.827*a,-.533+.551*a,2.193)
        return target+V(-2.457,1.848,2.772-.381*a),target,34.7,.482
    if i==4:
        return HIT+V(.82,-6.15,13.81+.87*a),HIT,47.8,-.147+.099*a
    if i==5:
        target=HIT+V(1.091+.623*a,.674+.427*a,1.93)
        return target+V(2.22,-1.42,3.08-.27*a),target,39.04,-.33
    if i==6:
        return HIT+V(-5.341+.717*a,5.12,7.13-.72*a),HIT,42.16,.327-.056*a
    return HIT+V(.47,-1.15,5.761+1.562*a),HIT,42.11,-.125+.072*a

def pressure_wave(g,t):
    age=t-SHOT
    if not -.226<age<.568:return
    if age<0.:
        attract=smooth(-.226,-.034,age)
        front=nozzle(t)
        for j in range(38):
            a=j*2.39996
            d=V(cos(a),sin(a),.14*sin(a*4.))
            r=(1.-attract)*(.49+.731*(j*.681%1))+.039
            g.spark(front+d*r,.049,CYAN if j%3 else MOON,.99*attract,3,a,3.7)
        g.spark(front,.477*attract,MOON,.77*attract)
        return
    # Two separate pressure fronts leave the mouth normal to the aim.
    normal=np.stack([CROSS,NORMAL,ATTACK],axis=1)
    for j in range(2):
        dt=age-.057*j
        if .0<dt<.238:
            fade=smooth(.238,.046,dt)
            radius=.158+dt*(13.54-2.45*j)
            p=ORIGIN+ATTACK*(.059+dt*4.19)
            for k in range(76):
                a=2.*pi*k/76.
                u=normal@V(cos(a),sin(a),0)
                r=radius*(1.+.006*cos(13*a+age*22.))
                g.spark(p+u*r,(.062+.021*cos(5*a))*(1.+dt),MOON if j else CYAN,fade*1.424)
                if k%3==1:
                    g.spark(p+u*r*1.044,.049,'f7ffff',fade*1.17,3,a,2.6)
    flash=smooth(.209,.004,age)
    g.spark(ORIGIN,.505,MOON,flash*.89)
    for j in range(81):
        a=j*2.39996
        dt=age-.038*(j*.618%1)
        if dt<.0:continue
        d=CROSS*cos(a)+NORMAL*sin(a)
        vel=ATTACK*(3.98+10.1*(j*.352%1))+d*(1.42+4.65*(j*.817%1))
        g.launch(ORIGIN,vel,dt,.046+.016*sin(3.*a),'e2ffff' if j%4 else CYAN,.783*smooth(.306,.016,dt),5)


def skid_wake(g,t):
    # The stationary launch ring, staggered bow waves and final crest show
    # the distance travelled even when the view changes focal length.
    dt=t-SHOT
    if not .0<dt<.921:return
    pivot=V(-1.382,.018,0)
    spray(g,pivot,dt,1.048,seed=4)
    for j in range(4):
        when=(.035,.087,.162,.246)[j]
        d=dt-when
        if d<=0.:continue
        q=pressure_pose(SHOT+when)[0].copy()
        q[1]=.025
        power=(.614,.926,1.328,.869)[j]
        g.ripple(q,d,.34*power)
        for k in range(58):
            angle=2.4*k+j
            a=d-.059*(k*.412%1)
            if a<=0:continue
            speed=2.62+4.71*(k*.473%1)
            v=V(1.21+2.68*cos(angle),speed*.807+.447*cos(angle),3.86*sin(angle))*power
            col='78efff' if k%2 else 'd2fbff'
            g.launch(q,v,a,.023+.037*(k*.719%1),col,.963*smooth(.61,.06,a),4)
            if k%5==0:
                p=q+v*((1.-exp(-a*.95))/.95)-V(0.,6.4*a*a,0.)
                if p[1]>.042:
                    w=(.029+.021*sin(k*4.)**2)*power
                    g.geom('drop',p,V(w,w*2.17,w),'67dfff',44,fit(v-V(0.,12.8*a,0)))
        if d<.329:
            r=.139+2.12*d
            h=power*min(1.,d*11.)*smooth(.329,.088,d)
            if h>.008:
                g.geom('crown',q,V(.762*r,h*1.217,r),CYAN,63,Y(j*.59))
    # Sheets of water peel back from the trailing hemisphere.
    f=window(dt,.034,.148,.263,.482)
    if f>.017:
        point=pressure_pose(t)[0]
        for j in range(8):
            a=j/7.
            pts=[]
            for k in range(11):
                r=k/10.
                pts.append(V(point[0]+.476+r*(.469+.469*a),
                             .056+f*(.226+r*(.677+.658*sin(a*2.93))-.198*r**2),
                             -.64+1.03*a+r*(a-.38)*.88))
            streak(g,t,pts,.111*f,'46caff' if j%2 else '79efff',MOON,True)


def blade_wake(g,t,centre,extent):
    age=t-SHOT
    amp=window(age,.041,.152,.674,.722)
    if amp<.005:return
    # Water tears off at the two tips. Smaller streaks have their own phase.
    for j in range(43):
        k=(j*.616+t*2.74)%1.
        along=.62+.43*sin(j*2.4)
        u=(1 if j%2 else -1)*extent*along
        tail=ATTACK*(.53*extent*along**2+.119+2.676*k)
        pos=centre+CROSS*u-tail+NORMAL*(.184*sin(j*2.4))
        g.spark(pos,.056*amp,MOON,.98*(1.-k),3,2.26,7.69)
    for side in (-1,1):
        for i in range(3):
            u=.853-.168*i
            tip=centre+CROSS*(u*side*extent)-ATTACK*(.53*extent*u*u)
            length=(1.959-.188*i)*amp
            pts=[tip-ATTACK*length*v+CROSS*(.228*side*v*cos(t*24+v*5+i))+
                 NORMAL*(.062*sin(i+t*27+v*8)) for v in (0.,.125,.25,.375,.50,.625,.75,.875,1.)]
            streak(g,t,pts,(.043-.008*i)*amp,('75efff','168eea','a6f6ff')[i],MOON,True)


def jet(g,t,b):
    # Follow the transforming mouth until the stream breaks into a free crescent.
    age=t-19.53
    if not .0<age<1.497:return
    lip=b.world((0,-.219,1.027))
    detach=smooth(.103,.206,age)
    centre,extent=blade_path(t)
    d=unit(centre-lip) if age<.102 else ATTACK
    # The velocity after release is independent of the caster's backwards slide.
    water_blade(g,t,centre,ATTACK,extent)
    blade_wake(g,t,centre,extent)
    if age<.221:
        power=window(age,0.,.017,.117,.199)
        u=unit(V(d[1],-d[0],0.))
        fan=smooth(.011,.093,age)
        w=np.cross(u,d)
        plume=blend(lip,centre,detach)
        if power>.001:
            # Start at the lips. The flow fans out into the crescent and
            # breaks into separate filaments when the pressure drops.
            flow=centre-plume
            thick=.171*power*(1.-.98*detach)
            if thick>.001 and np.linalg.norm(flow)>.014:
                g.geom('fine',blend(plume,centre,.497),V(thick,.509*np.linalg.norm(flow),thick),
                       CYAN,68,fit(flow))
            for strand in range(5):
                points=[]
                for j in range(20):
                    v=j/19.
                    theta=2*pi*strand/5.+7.8*v+22.*t
                    r=power*(.027+.15*v+.085*sin(v*2.42)**2)*(.73+.27*fan)
                    offset=(u*cos(theta)+w*sin(theta))*r
                    offset+=u*(strand-2.)*.288*extent*v**2.46*(.096+.904*fan)
                    offset+=u*(.053*sin(v*7.+age*16.2)*sin(v*pi))
                    p=blend(plume,centre,v)+offset-d*(.032+.042*(strand-2.)**2)*v**3*extent*fan
                    points.append(p)
                    if strand==0 and j>0:
                        width=(.017+.028*sin(pi*v))*(1.-.68*detach)*power
                        line(g,last,p,width,'2bccff',63,'log')
                    last=p
                tint=('19afff','a7fbff','228bee','e4ffff','21dfff')[strand]
                for j,(a,p) in enumerate(zip(points,points[1:])):
                    width=(.016+.021*(1.-j/19.))*power*(1.-.596*detach)
                    line(g,a,p,width,tint,63,'log')
                    g.geom('bead',p,width*1.07,tint,63)
                    if j%2==0:g.spark(p,width*3.35,CYAN,.64)
            g.spark(lip,.183*power,CYAN,.574)
            for j in range(30):
                phase=(age*4.81+j*.618)%1.
                a=j*2.4+age*4.11+phase
                spread=(.076+.246*phase+.168*detach)*power
                p=blend(plume,centre,phase)+(u*sin(a)+w*cos(a))*spread*1.48
                r=(.012+.027*sin(j*7.38)**2)*power
                g.geom('drop',p,V(.83,2.16,.83)*r,'59dfff',44,fit(d+u*.271*sin(a)))
    if .0<age<.21:
        g.spark(lip,.24,CYAN,.447*smooth(.198,.059,age))


def bounce(t,when):
    a=t-when
    return 0. if a<0 else -.319*exp(-a*6.33)*cos(19*a)


def body(g,t,i,x,lift=0.,z=0.,yaw=0.,tilt=0.,roll=0.,stretch=1.,size=1.,mood=(0,0,.1,.6),gaze=(0.,0.,1.,0.),hands=0.,flap=0.):
    p=V(x,.734*stretch*size+lift,z)
    return jelly(g,t,i,p,yaw,tilt,roll,stretch,size,mood,gaze,hands,flap)








# Flame familiar, modelled along +X. Arc length offsets are world units.
STRIKE=4.88
PASSAGE=3.84
GATE=V(2.4,2.24,0.)
ROCK_FACE=V(17.8,5.16,-.55)
LENGTH=4.995

# One world-space velocity through the seal, the ring and the rock face.
# Keep the two contact cues fixed by moving the launch mark back up the lake.
RELEASE=2.184
DRAGON_SPEED=(float(ROCK_FACE[0])-float(GATE[0]))/(STRIKE-PASSAGE)
def snout_x(s):
    return float(GATE[0])+DRAGON_SPEED*(s-PASSAGE)

SEAL_X=snout_x(RELEASE)

def flight_point(x,s):
    curve=smooth(2.82,17.8,x)
    before=smooth(1.58,-2.98,x)
    # Keep the neck flexing at the original cadence on the longer flight.
    dx,dt=x-SEAL_X,s-RELEASE
    y=2.24+2.92*curve-before*(.412+.37*cos(dx*.782-dt*4.89))
    # The tail follows the same bank through the pass as the head.
    sweep=smooth(3.12,7.634,x)*smooth(17.52,11.314,x)
    y+=.73*sweep*sin((x-3.84)*.664)
    z=-.55*curve+.42*before*sin(dx*.74-dt*3.6)+1.96*sweep*sin(.589*(x-3.67))
    return V(x,y,z)

def dragon_frame(x,s):
    o=flight_point(x,s)
    tangent=unit(flight_point(x+.062,s)-flight_point(x-.062,s))
    wing=unit(np.cross(tangent,V(0.,1.,0.)))
    return o,np.stack([tangent,np.cross(wing,tangent),wing],axis=1)

def horn_path(root,points,radii,col,tag=72):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        a,b=V(*a),V(*b)
        diff=b-a
        r=radii[i]
        if i+2==len(points):
            root.add((a+b)*.5,(r,.565*np.linalg.norm(diff),r),col,tag,fit(diff),'thorn')
        else:
            root.span(a,b,r,col,tag,'orb',1.72)
            root.add(b,radii[i+1]*1.09,col,tag,m='orb')

def dragon_head(g,t,s,pos,frame,size):
    roll=.136*sin(7.7*s)
    skull=Rig(g,pos,frame@X(roll)@S(size))
    scarlet,coal,gold,cream='e32917','611429','ffac25','fff1a0'
    skull.add((-.043,.064,0.),(.531,.364,.363),scarlet,72,m='head')
    skull.add((.33,.053,0.),(.434,.208,.267),'ff5820',72,Z(-.079))
    skull.add((.665,.031,0.),(.19,.121,.263),'ff9322',72)
    gape=.091+.29*window(s,2.286,2.568,3.14,3.65)+.13*sin(s*6.)**2
    jaw=skull.joint((.026,-.126,0),Z(-gape))
    jaw.add((.312,0.,0.),(.445,.105,.236),'ffac3a',72)
    jaw.add((.371,.071,0),(.349,.059,.203),'741833',1)
    jaw.add((.395,.107,0.),(.298,.039,.169),'fd3c17',73)
    for side in (-1,1):
        z=side
        # Swept forked crown, two whiskers and a beard on each cheek.
        horn_path(skull,[(-.194,.275,.163*z),(-.392,.663,.251*z),(-.741,.811,.354*z),(-1.063,1.012,.387*z)],[.116,.09,.071,.006],'ffde8b')
        horn_path(skull,[(-.423,.651,.251*z),(-.431,.88,.309*z),(-.524,1.048,.321*z)],[.063,.046,.007],cream)
        skull.add((-.26,.341,.209*z),(.182,.093,.142),'a91720',72,Z(.465))
        skull.add((-.475,.28,.32*z),(.303,.109,.115),'ff5c12',72,Z(-.418),'bud')
        skull.add((-.006,-.063,.295*z),(.337,.178,.105),'da2119',72,Z(.31))
        skull.add((.158,.118,.316*z),(.187,.107,.056),'490d22',1,Z(-.43))
        skull.add((.178,.117,.345*z),(.138,.073,.046),'ffed38',7,Z(-.43))
        skull.add((.222,.108,.382*z),(.026,.057,.014),'61091b',1,Z(-.15))
        skull.add((.239,.139,.393*z),.014,'fffee8',7)
        skull.add((.112,.235,.327*z),(.271,.069,.082),'ffb520',72,Z(-.401))
        skull.add((.649,.103,.184*z),(.09,.034,.042),coal,1,Z(-.265))
        for i in range(5):
            x=.213+i*.095
            l=.086 if i in (1,4) else .051
            skull.add((x,-.104-.34*l,z*(.235-.021*i)),(.042,l,.039),cream,7,Z(pi-.144),'thorn')
            if i%2:
                jaw.add((x,.112,.197*z),(.033,.063,.038),cream,7,Z(.165),'thorn')
        for j in range(4):
            a=j/3.
            root=V(-.335,-.214+.57*a,z*(.267+.053*sin(pi*a)))
            d=V(-.629-.201*sin(j+s*12.),-.26+.49*a,.253*z)
            skull.add(root+.43*d,(.098+.053*a,.645*np.linalg.norm(d),.11),gold if j%2 else 'ff4413',73,fit(d),'bud')
        pts=[]
        for i in range(17):
            u=i/16
            pts.append(skull.world((.625-1.64*u,-.01-.209*sin(2.04*pi*u)+.12*sin(10*s+6*u)*u,z*(.227+.552*sin(2.046*u)))))
        streak(g,t,pts,.023*size,'ffeb74','fff7af')
    skull.add((.095,.376,.0),(.19,.084,.118),gold,72,Z(-.19),'shard')
    for j in range(5):
        v=V(-.54-.138*cos(j),.817-.061*j,.15*(j-2))
        skull.add(V(-.296,.149,.074*(j-2))+v*.367,(.171,.459,.147),'ff8a14',73,fit(v),'bud')
    if gape>.195:
        g.spark(skull.world((.48,-.167,0)),.451*size,'ff8134',.877,0)
        pulse=.109+.03*cos(41.*s)
        skull.add((.405,-.139,0),(.216,pulse,.127),'fff499',7)
        for i in range(15):
            a=(s*3.11+.618*i)%1
            p=(.368+.411*a,-.149-.074*a+.077*sin(i*9.2),.186*sin(i)*(.93-.32*a))
            g.spark(skull.world(p),size*.037,'ffdd87',1.31-a,3,.065,2.87)

def fire_dragon(g,t,s):
    if s<=RELEASE or s>=5.151:return
    head=snout_x(s)
    strength=window(s,RELEASE-.014,RELEASE+.077,4.809,4.978)
    size=(.894+.206*smooth(3.952,4.726,s))*strength
    x=head-.85*size
    pos,frame=dragon_frame(x,s)
    if size>.008:dragon_head(g,t,s,pos,frame,size)
    spine=[]
    body_strength=window(s,RELEASE+.032,RELEASE+.104,4.91,5.146)
    # Unspool the tail from the moving front. Never grow it back into the caster.
    length=min(LENGTH,max(.001,x-.19*size-SEAL_X))
    for k in range(49):
        u=k/48.
        at=x-.19*size-u*length
        p,rot=dragon_frame(at,s)
        w=.321*(1.-u**1.709)**.768*body_strength
        spine.append((*p,max(.0001,w)))
        if k%2==0 and w>.015:
            back=Rig(g,p,rot@S(w))
            fin=V(-1.19,.866+.32*cos(3.41*k+8.946*s),.061*sin(k))
            back.add((0,1.076,0),(.325,.873,.24),'ffb00a',73,fit(fin),'drop')
            for side in (-1,1):
                back.add((0.,.11,.943*side),(.42,.209,.113),'ff921a',72,Z(-.312),'shard')
                if k%4==0:
                    back.add((-.421,.504,.914*side),(.36,1.146,.34),'ff7b15',73,fit(V(-1.,.37,.294*side)),'bud')
            if k in (6,24):
                for side in (-1,1):
                    knee=V(-.441,-1.19,1.16*side)
                    foot=V(.177,-1.746,1.02*side)
                    back.span((0.,-.25,.38*side),knee,.34,'ee2d22',72,'orb',1.4)
                    back.span(knee,foot,.272,'ff6824',72,'orb',1.43)
                    for toe in range(-1,2):
                        back.add(foot+V(.156,-.021,.176*toe),(.352,.091,.084),'fff093',72,Z(-.292))
    if body_strength<.006:return
    g.spine=np.asarray(spine,dtype='f')
    g.geom('spine',O,1.,FIRE,71)
    # Wakes tear off behind the crest. Taper before entering the opening.
    for j in range(4):
        pts=[]
        for k in range(21):
            v=k/20
            b=np.array(spine[round(v*48)])
            a=j*2.41+v*5.57+1.71*sin(7.*v-7.*s)
            r=b[3]*(1.35+.53*sin(j+2*pi*v)**2)
            pts.append(V(b[0],b[1]+r*cos(a),b[2]+r*sin(a)))
        streak(g,t,pts,(.046 if j%2 else .026)*body_strength,'ff4d09' if j%2 else 'ffa91e','fff17d')
    # Strands of flame lift away from the scales, thinning near the gap.
    for j in range(53):
        u=(j*.618034+s*.874)%1.
        node=spine[round(46.*u)]
        near=smooth(1.14,2.866,abs(node[0]-GATE[0]))
        phase=j*2.39996+2.3*u+.32*sin(s*11.+j)
        up=.5+.5*cos(phase)
        feather=(.33+.55*near)*body_strength*(.91-.56*u)
        p=V(*node[:3])+V(0.,node[3]*cos(phase),node[3]*sin(phase))
        v=V(-.753-.443*sin(j*3.81)**2,.248+.485*up+.126*sin(u*17.9+s*7.),.321*sin(phase))*feather
        w=(.053+.073*up)*feather
        g.geom('drop',p+.37*v,V(w,.57*np.linalg.norm(v),.919*w),'ff7410',73,fit(v))
        g.spark(p+.785*v,.13*feather,'ff5a07',.758)
    for j in range(147):
        v=(.61803*j+s*.88)%1
        b=np.array(spine[min(48,round(48*v))])
        a=j*2.39996+3.31*v
        d=(.242+.376*(.5+.5*sin(j*13.))+.387*v)*body_strength
        q=V(b[0],b[1]+d*cos(a)+.219*v,b[2]+d*sin(a))
        g.spark(q,(.033+.037*cos(j)**2)*body_strength,('ff8b14','ff5517','ffea6a')[j%3],.987*(1.-v*.69),3,.188*sin(j),2.9)
    for i in range(5):
        n=spine[8+i*8]
        g.spark(V(*n[:3]),1.19*body_strength,'ff5921',.169)

def gate_pose(s):
    grow=window(s,3.191,3.696,4.767,5.503)
    bore=window(s,3.326,3.699,4.777,5.318)
    rebound=.132*sin((s-3.675)*22.)*exp(-5.*max(0.,s-3.675))*window(s,3.59,3.68,4.11,4.53)
    axes=V(.935+1.894*grow-rebound,.795+1.529*grow+rebound,.86-.236*grow)
    pos=V(2.4,axes[1]-.066,0)
    return pos,axes,bore

def blue_ring(g,t,s):
    pos,axes,bore=gate_pose(s)
    g.bore=bore
    g.ice=pos
    g.actors.append(pos)
    g.mood[1]=V(blink(s,3.337),.74,.131,.013)
    g.gaze[1]=V(.106,-.174,.706,0.)
    local=Rig(g,pos,Y(-pi/2))
    g.geom('bore',pos,axes,'138fff',47,local.r)
    # Keep the face on the top of the changing annulus. The opening is empty.
    sx,sy,sz=axes
    head=local.joint((0,sy*(.764+.151*bore),.018),S(1.+.309*bore))
    for side in (-1,1):
        tip=.458+.091*sin(9.*s+side)+.191*bore
        ear=head.joint((side*(.381+.303*bore),-.014,-.053),Z(-side*tip)@X(-.39))
        ear.add((0,.278,0),(.149,.408,.131),'cfedff',1,m='bud')
        ear.add((0,.308,.068),(.101,.319,.091),'65cfff',8,m='bud')
        ear.add((0,.299,.143),(.047,.214,.046),'a296f4',7,m='bud')
        ear.add((0,.097,.006),(.172,.04,.163),'ffe192',3,m='gem')
        wing=local.joint((side*.962*sx,.072*sy,-.048),S(1.+.647*bore))
        for j in range(3):
            wing.add((side*.06,.146-j*.156,0),(.104,.257,.106),'9ceaff',8,Z(-side*(1.26+.35*j)),'bud')
        local.add((side*.913*sx,-.216*sy,sz*.762),V(.184,.253,.16)*(1.+.427*bore),'82f6ff',44,Z(-side*.732),'drop')
    for i in range(-5,6):
        a=.14*i
        local.add((.69*sin(a)*(1.+1.03*bore),sy*(.557+.345*bore-.076*abs(a)),sz*(.842-.177*cos(a)*bore)),.036*(1.+bore*.54),'fdffff',3,m='bead')
    tiara=local.joint((0.,sy*(.561+.365*bore),sz*(.816-.17*bore)),S(1.+.524*bore))
    tiara.add(O,(.122,.156,.078),'ffed9b',3,m='shard')
    tiara.add((0.,.006,.057),(.089,.126,.057),'54dfff',8,m='shard')
    spray(g,V(2.4,0.,0.),s-3.257,1.156,seed=6)
    if bore>.03:
        for i in range(93):
            a=2.39996*i+1.725*s
            r=.56+.44*(i*.419%1)
            u=r+.057*sin(7.*s+4*a)
            d=(.626+.453*abs(sin(8.*i)))*bore
            v=.031+.037*sin(i*6.1)**2
            p=local.world((cos(a)*sx*u,sin(a)*sy*u,sz*d))
            if i%2:g.geom('orb',p,v,'7fe6ff',44)
            if i%3:g.spark(p,v*1.257,MOON,.818*bore,1,a)

def wyrm_shot(g,t,s):
    # Keep the lake in the same coordinate system throughout the tracking shot.
    if s>2.23:
        eruption=s if s<STRIKE else STRIKE+max(0.,s-5.016)*1.23
        caldera.draw(g,eruption,V,X,Y,Z,fit)
    if s<3.207:
        wind=window(s,1.643,2.158,2.253,2.461)
        leap=window(s,2.18,2.399,2.542,2.873)
        x=blend(-2.24,SEAL_X-1.225,smooth(1.63,RELEASE,s))
        turn=smooth(1.63,1.805,s)
        r=body(g,t,0,x,.316*leap,.046*sin(4*t)*(1.-turn),
               blend(.688+.073*sin(2.63*t),.657+.661*leap,turn),
               .017+.062*turn-.273*wind,blend(.084*sin(4*t),-.153+.272*wind,turn),
               1.-.327*wind+.165*leap+(.042*sin(5.2*t)+bounce(t,1.02))*(1.-turn),1.,
               (blink(s,1.73),.38+.436*turn,.26+.133*turn+.38*leap,.95-.023*turn),
               (.162-.005*turn,.012+.008*turn,1.-.041*turn,0.),.311+.619*leap,leap)
        if s<2.08:
            # Keep the defender and landing spray alive until the moving
            # camera has actually cleared them, including their reflections.
            intro(g,t,continuation=True)
        summoning=window(s,1.833,RELEASE,2.484,2.821)
        seal(g,t,V(x+1.225,1.448,0),1.218*summoning,True,Y(1.47))
        g.ripple(V(x,.017,.0),max(0.,s-1.689),.62)
        for j in range(57):
            a=2.4*j+s*3.
            u=(.48*j+s*.891)%1.
            d=summoning*(.278+u)
            g.spark(r.p+V(1.078,d*sin(a)+.38,d*cos(a)),.119*summoning,GOLD,.891*(1.-u),1,a)
    if s>=2.43 and s<4.774:
        blue_ring(g,t,s)
    fire_dragon(g,t,s)
    if RELEASE<s<4.643:
        # Lift two fans of water off the wave crests below the dragon.
        w=window(s,RELEASE,2.318,4.328,4.64)
        for j in range(108):
            age=(s*2.77+j*.618)%1*.358
            if s-age<RELEASE:continue
            p=flight_point(snout_x(s-age)-.36,s-age)
            side=1. if j%2 else -1.
            p[1]=.037
            p[2]+=.274*side
            g.launch(p,V(-.956,2.421+1.888*sin(j)**2,side*(1.257+.775*cos(j)**2)),age,
                     (.047+.015*sin(j*7.))*w,MOON,1.153*w*smooth(.358,.092,age),5)
    if 3.731<s<4.628:
        pos,axes,bore=gate_pose(s)
        heat=window(s,3.731,3.885,4.347,4.628)
        for j in range(68):
            u=(j*.61803+s*1.47)%1.
            a=2.39996*j+.186*s
            p=pos+V(.755+u*.781,(1.248+.39*u)*sin(a)+u*u*.571,(1.415+.271*u)*cos(a))
            g.spark(p,.138+.356*u,'fff0d3' if j%3 else 'b9eafa',.564*heat*(1.-u),6,a)
    if 4.873<s<5.198:
        # The surface lights along the fractures before any material is ejected.
        crack=window(s,4.873,4.992,5.051,5.198)
        g.star=ROCK_FACE+V(-1.22,.003,0.)
        g.glow=1.46*crack
        for j in range(11):
            a=2.39996*j
            extent=(1.21+.761*sin(j)**2)*crack
            prev=ROCK_FACE+V(-.954,0.,.183)
            for k in range(1,9):
                r=k/8.*extent
                ray=a+.087*cos(6.78*j+1.61*k)
                p=ROCK_FACE+V(-.954-.27*r,.788*r*sin(ray),r*cos(ray)+.183)
                line(g,prev,p,.041*crack,'ff5e11')
                line(g,prev+V(-.035,0,0),p+V(-.035,0,0),.015*crack,MOON)
                g.spark(p,.207*crack,'ffa229',.824*crack)
                if k==5:
                    line(g,p,p+V(-.036,.531*sin(a+.714),.621*cos(a+.714))*crack,.022*crack,GOLD)
                prev=p
    g.eclipse=.191*window(s,1.92,2.47,3.91,4.731)
    if s<3.196:
        f=(s-2.346)/(3.196-2.346)
        at=flight_point(snout_x(s),s)+V(-1.204-.731*f,.035,0)
        offset=V(.638+1.41*f,.106+.086*f,5.129+.421*f)
        lens,bank=37.7+4.013*f,-.139+.194*f
        if s<2.53:
            # Pick up the snout as it crosses the launch framing. A soft
            # maximum on X keeps the follow camera from racing past it.
            prep=smooth(1.632,2.346,s)
            anchor=r.p+V(.081+.682*prep,.138+.163*prep,0.)
            u=smooth(2.205,2.53,s)
            dx=at[0]-anchor[0]
            at=blend(anchor,at,u)
            width=.45
            at[0]=anchor[0]+max(0.,dx)+max(0.,width-abs(dx))**2/(4.*width)
            offset=blend(V(1.71-.756*prep,.336-.638*prep,4.18+.897*prep),offset,u)
            lens=blend(32.7+2.723*prep,lens,u)
            bank=blend(.033-.117*prep,bank,u)
        return at+offset,at,lens,bank
    if s<4.178:
        # Start three-quarters to see the emerging aperture. Track along the
        # side of the dragon, then yaw onto the axis through the opening.
        show=smooth(3.191,3.634,s)
        orbit=smooth(3.52,4.315,s)
        lift=smooth(3.743,4.26,s)
        at=V(2.4-.38*show+.373*orbit,1.024+1.547*show-.153*lift,.224*show*(1.-orbit))
        eye=V(-1.89-2.286*show+.961*orbit,1.162+1.889*show-.699*orbit,1.382+3.79*show-5.172*orbit)
        return eye,at,41.64+5.77*show+7.58*orbit,-.033+.044*show-.014*orbit
    if s<STRIKE:
        # Chase the tail through the same hole and follow the wyrm up the slope.
        u=(s-4.178)/(STRIKE-4.178)
        follow=smooth(4.178,STRIKE,s)
        start=V(-3.29,2.405,.405)
        eye=blend(start,V(8.,4.12,1.55),.921*u+.079*u*u)
        eye[2]=.405*(1.-smooth(4.178,4.438,s))+1.55*smooth(4.624,4.88,s)
        eye[1]=2.405-.164*smooth(4.178,4.41,s)+1.879*smooth(4.619,4.88,s)
        at=blend(V(snout_x(4.178),2.38,-.064),ROCK_FACE,follow)
        at[2]+=.51*sin(pi*u)*cos(8.*u)
        return eye,at,54.28-8.819*u,-.011-.087*sin(pi*u)
    dt=s-STRIKE
    shake=.295*window(dt,-.002,.024,.045,.119)+window(dt,.127,.163,.22,.683)
    back=smooth(0.,.695,dt)
    at=ROCK_FACE+V(.024,.411*back+.119*sin(108*dt)*shake,.122*cos(113*dt)*shake)
    eye=V(8.-3.472*back,4.12+1.46*back,1.55+1.671*back)
    g.flash=.178*window(dt,-.006,.021,.029,.076)+.468*window(dt,.126,.155,.181,.276)
    return eye,at,45.461+4.21*back,.039*sin(71.*dt)*shake


def intro(g,t,continuation=False):
    a=smooth(.252,1.02,t)
    b=smooth(.687,1.42,t)
    for i,step in enumerate((a,b)):
        side=1-2*i
        land=1.02+.4*i
        y=.77*4*step*(1-step)+3.49*(1-step)
        stretch=1.+bounce(t,land)+.042*sin(5.2*t+i*1.49)
        x=side*(-2.24-.84*(1.-step))
        yaw=.688+.073*sin(2.63*t+i) if not i else -.76
        mood=(blink(t,1.11),.38,.26,.95) if not i else (blink(t,1.49),.35,.05,.58)
        if not continuation or i==1:
            body(g,t,i,x,y,.046*sin(4*t+i),yaw,.017,.084*sin(4*t+i),stretch,1.,mood,(side*.162,.012,1.,0),.31,0.)
        spray(g,V(x,.01,0),t-land,.79,i==0,False,i,True)
    f=smooth(-.32,2.81,t)
    at=V(0,1.46-.49*f,0);eye=at+V(-2.47+3.46*f,3.85-2.82*f,11.8-2.41*f)
    return eye,at,33.,-.053*(1-f)


red_path=updraft.red_path

POOL=V(.203,.096,0.)
def caster_x(t):
    return 2.24+2.114*smooth(6.146,6.818,t)+.328*smooth(6.94,7.413,t)

def tidal_seal(g,t):
    # A small casting ring feeds three tethers. Two wheels turn in opposition
    # around the predicted landing point before the centre contracts.
    sec=screen_time(t)
    if sec<5.257 or sec>7.43:return
    power=window(sec,5.26,5.643,6.329,6.81)
    source=V(caster_x(t),.115,0.)
    seal(g,t*1.92,source,.997*power,False,X(pi/2),8)
    g.eclipse=.36*window(sec,5.55,5.931,6.485,6.999)
    g.flashlight=max(g.flashlight,.61*power)
    travel=smooth(5.44,5.718,sec)
    if 0.<travel and power>.004:
        for side in (-1,0,1):
            trail=[]
            for j in range(17):
                u=travel*j/16.
                trail.append(blend(source,POOL,u)+V(0,.021+.048*sin(pi*u),side*.29*sin(pi*u)))
            streak(g,t,trail[::-1],.027*power,'5aeaff',MOON)
    bloom=window(sec,5.607,5.892,6.414,7.113)
    if bloom<.012:return
    radius=2.015*bloom*(1.+.093*sin(pi*smooth(5.725,6.11,sec)))
    centre=POOL+V(0,.022+.14*smooth(5.816,6.145,sec),0.)
    outer=X(.5*pi)@Z(.82*sec)
    cold='168fff'
    pearl='a4fcff'
    for s,col in [(1.,cold),(.976,pearl),(.79,pearl),(.748,cold)]:
        ring(g,centre,s*radius,col,outer)
    arc(g,centre,radius,'22ccff',1.13,outer,128,.113*radius)
    count=16
    for i in range(count):
        a=i*2*pi/count
        R=outer@Z(a)
        root=centre+R@V(.884*radius,0.,0.)
        light=smooth(5.635+.012*i,5.727+.012*i,sec)
        if light<.02:continue
        g.geom('shard',root,V(.033,.077,.019)*radius*light,pearl if i%2 else CYAN,7,R@Z(.5*pi))
        if i%2==0:g.spark(root,.14*bloom,MOON,light,1,a)
        for j in [-1,1]:
            v=root+R@V(0.,.077*j*radius,0.)
            line(g,v,v+R@V(.039*radius*light,-.021*j*radius,0.),.015*bloom,pearl)
            line(g,v,v+R@V(-.039*radius*light,-.021*j*radius,0.),.015*bloom,'51edff')
    inner=radius*.741*smooth(5.718,5.918,sec)*(1.-.55*smooth(6.086,6.211,sec))
    if inner<.035:return
    for j in range(8):
        a=j*pi/4-1.92*(sec-6.)
        u=centre+V(cos(a)*inner,.016,sin(a)*inner)
        v=centre+V(cos(a+pi*.75)*inner,.016,sin(a+pi*.75)*inner)
        line(g,u,v,.016*bloom,pearl)
        ring(g,u,.093*inner,MOON,outer)
        g.spark(u,.238*bloom,'498eff',1.23,1,-a)
    ring(g,centre,inner*.515,CYAN,outer)
    ring(g,centre,inner*.453,pearl,outer)
    if sec<6.23:
        for j in range(66):
            k=(j*.38197+2.26*sec)%1.
            a=j*2.39996+1.13*k
            p=POOL+V(cos(a),.016,sin(a))*radius*(1.231-1.138*k)
            g.spark(p,.071,pearl,bloom*(.37+k),3,-a,4.57)
    g.ripple(POOL,sec-5.731,.32)
    g.ripple(POOL,sec-6.066,.384)

def fountain(g,t):
    tidal_seal(g,t)
    dt=screen_time(t)-6.22
    if not -.061<dt<1.24:return
    # The first crest touches the underside of the target. The flow keeps
    # rising behind it, then peels off into separate ballistic droplets.
    rise=smooth(-.061,.008,dt)
    alive=smooth(1.071,.553,dt)
    top=(1.048*rise+6.455*(1.-exp(-4.064*max(0.,dt-.04))))*alive
    if dt<.473:top=min(top,.971*red_path(t)[1]-.387*window(dt,.077,.216,.329,.468))
    width=rise*(.473+.518*smooth(.009,.295,dt))*alive
    g.flash=.229*window(dt,-.013,.016,.041,.167)
    g.star=POOL+V(0,.88*top,0.)
    g.glow=0.
    if width>.017:
        g.geom('geyser',POOL,V(width,top,width),'167aff',69,Y(-3.81*dt))
        for j in range(7):
            a=2.39996*j
            k=.564+.397*(j*.617%1.)
            h=top*k
            stem=POOL+V(.86*cos(a),0,.86*sin(a))*width
            lean=V(.542*cos(a)-.35,.0,.542*sin(a))*width
            q=stem+V(0,h,0)+lean
            line(g,stem,q,.125*width,CYAN,68,'fine')
            g.geom('drop',q,V(.052,.213,.052)*width,'089fff',44)
        for j in range(6):
            arc_pts=[]
            for i in range(21):
                p=1.-i/20.
                v=(.725+.268*sin(j*7.1)**2)*p
                a=j*pi/3+v*3.12-6.76*dt
                r=width*(.934+.62*(1.-v)**4+.19*v*v+.067*cos(a*3.))
                q=POOL+V(cos(a)*r-.413*v*v,top*v,sin(a)*r)
                arc_pts.append(q)
            streak(g,t,arc_pts,width*(.092 if j%2 else .064),('1785ff','5cffff','ccffff')[j%3],MOON,True)
        for delay in (0.,.134):
            age=dt-delay
            if 0.<age<.643:
                r=(.81+1.117*age)*width
                ring(g,POOL+V(-.057,top*(.116+age*.951),0),r,'7dfaff',X(pi*.5+.043*sin(age*12.)))
        lip=POOL+V(-.398*min(1.,top/6.),top*.898,0)
        g.geom('crown',lip,V(width*.787,width*.846,width*.787),MOON,63,Y(3.*dt))
        # Jets fan out at different heights. Short white strands curl over
        # the lip and split into beads instead of ending at a cylindrical cap.
        for j in range(13):
            angle=j*2.4+dt*1.63
            reach=(.631+.494*sin(j*3.78)**2)*width
            strand=[]
            for k in range(9):
                v=k/8.
                a=angle+v*.426
                r=width*.614+v*reach
                y=top*(.699+.129*sin(1.2*j+dt*7.66))+(1.53*v-1.338*v*v)*width
                strand.append(POOL+V(cos(a)*r-.19*width,y,sin(a)*r))
            streak(g,t,strand,width*.079,'45ceff' if j%2 else 'c5ffff',MOON,True)
            tip=strand[-1]+V(cos(a)*.153,-.139,sin(a)*.153)
            g.geom('drop',tip,V(.049,.106,.049)*width,CYAN,44,fit(tip-strand[-1]))
        for j in range(142):
            v=(j*.618+dt*(1.58+.9*(j%3)))%1.
            a=j*2.4+.853*v
            r=width*(.977+.631*(j*.313%1.))
            p=POOL+V(cos(a)*r-.386*v,top*v,sin(a)*r)
            g.spark(p,.028+.059*(j*.31%1.),CYAN if j%3 else MOON,.85*alive,3,1.57,1.74+4.7*v)
    if dt>0:
        spray(g,POOL,dt,1.546,seed=3)
        for j in range(97):
            birth=.02+.42*(j*.3769%1.)
            age=dt-birth
            if age<=0.:continue
            a=j*2.4
            v=V(3.48*cos(a)-1.39,2.12+3.59*(j*.89%1.),3.19*sin(a))
            p=POOL+V(.643*cos(a)-.353,1.+6.05*(1.-exp(-3.91*max(0.,birth-.04))),.643*sin(a))
            q=p+v*age-V(0,7.31*age*age,0)
            w=(.027+.069*(j*.13%1.))*smooth(1.21,.71,dt)
            if q[1]>.01 and w>.002:
                g.geom('drop',q,V(.76,1.936,.76)*w,CYAN,44,fit(v-V(0,14.62*age,0)))
                g.spark(q,w*1.236,MOON,.817,1,a)

skirmish=updraft.skirmish

def falling(t):
    if t<13.64:
        u=smooth(11.63,14.11,t)
        return blend(V(-17.27,17.82,-4.48),V(-10.476,10.273,-.602),u)
    # Continue along the line from the caster down towards the defender.
    u=min(1.,(t-13.64)/6.59)
    return blend(falling(13.63999),HIT,1.33*u-.33*u*u)





def gas_cells(t):
    # Positions in undeformed jelly coordinates. Closed-eye anticipation and
    # the flashback to the face share a single clock and fill/drain envelope.
    bubbles=np.zeros((44,4),dtype='f')
    if t<16.02 or t>19.833:return bubbles
    amount=window(t,16.02,16.673,19.515,19.832)
    gather=smooth(19.061,19.644,t)
    for j in range(len(bubbles)):
        speed=.485+.537*((j*.28179+.1862*cos(3.*j))%1)
        f=(j*.782712+.223*sin(j*1.737)+(t-16.012)*speed)%1.
        a=2.4*j+f*.682+t*.193+.39*cos(j*11.53)
        height=-.773+f*1.477
        spread=sqrt(1.-height**2)
        x=(.713*sin(a)+.084*cos(t*6+j))*spread
        z=(.179+.356*cos(a)+.051*sin(j*2.12+t*5))*spread
        r=(.026+.084*((j*.734)%1)**1.76)*amount*window(f,0.,.168,.851,1.)
        r*=min(1.,max(.0,.947-sqrt(x*x+height*height+z*z))/.136)
        bubbles[j,:3]=blend(V(x,height,z),V(.078*sin(a),-.214+.061*cos(a),.855),gather)
        bubbles[j,3]=r*(1.-.391*gather)
    return bubbles


LEAF_TOUCH=18.346
LEAF_POND=V(-2.324,0.,1.797)


LEAF_START=16.24
FOLLOW_LEAF=17.205


def drifting_maple(t):
    # Wind carries the maple into the same shot as the exhale. Give it two
    # shallow stalls, followed by more drag as it flattens above its reflection.
    dt=t-LEAF_TOUCH
    f=min(1.,max(0.,(t-LEAF_START)/(LEAF_TOUCH-LEAF_START)))
    a=2.*pi*f
    h=1.675*(.29*(1.-f)+.71*(1.-smooth(0.,1.,f)))+.074*sin(2*a)*sin(pi*f)
    x=-.942*(1.-smooth(.048,.894,f))+.199*sin(1.82*a-.23)*sin(pi*f)
    x+=.526*window(t,16.202,16.624,17.117,17.886)
    z=-.956*(1.-smooth(.141,1.,f))+.134*sin(1.5*a)*sin(pi*f)
    settle=smooth(17.854,18.336,t)
    drift=max(dt,0.)
    yaw=.576+1.477*(1.-f)+.194*sin(a*1.46)+.21*drift
    pitch=(.878+.19*sin(2*a+.734))*(1.-settle)
    roll=(.077+.385*cos(1.766*a))*(1.-settle)
    rock=.114*sin(24.8*drift)*exp(-7.56*drift)
    pos=LEAF_POND+V(x+.092*drift,.014+h+.009*sin(32.*drift)*exp(-6.58*drift),z-.12*drift)
    R=X(pitch+rock*.49)@Z(roll+rock)@Y(yaw)
    return pos,R


def autumn(g,t):
    dt=t-LEAF_TOUCH
    pos,R=drifting_maple(t)
    if LEAF_START<t<20.12:
        leaf=Rig(g,pos,R@S(.258*smooth(16.237,16.452,t)))
        leaf.add(O,1.,'ff7220',66,m='maple')
        leaf.chain([(.0,.019,.0),(.007,.021,.18),(.049,.034,.365),(.123,.062,.542)],[.016,.013,.011,.009],'b84e19',9)
    if 0.<dt<1.326:
        g.ripple(LEAF_POND,dt,.129)
    return pos


def fracture_arcs(g,t):
    # Ejecta drag a black core and a hot scarlet rim. Independent kinks
    # evolve on each branch as it runs outward from the actual impact.
    dt=t-20.516
    if not -.061<dt<.638:return
    power=window(dt,-.061,.031,.183,.632)
    for j in range(10):
        a=2.4*j+.47*sin(j*6.71)
        direction=V(cos(a),sin(a),.153*cos(j))
        cross=V(-sin(a),cos(a),.08)
        start=HIT+V(.0,.0,1.449)+direction*(.18+3.27*max(dt,.0))
        length=(2.61+3.59*(.675*j%1))*smooth(-.059,.11+.019*(j%4),dt)
        prev=start
        for i in range(1,15):
            f=i/14
            wobble=.072*sin(12.78*f+dt*14.2+j*5.29)+.047*sin(4.38*i+j*19.4+dt*43.)
            p=start+direction*length*f+cross*(length*wobble*sin(pi*f))+V(0,0,.439*sin(i+j))
            radius=(.041+.064*(j*.38%1))*power*(1.18-.86*f)
            line(g,prev,p,radius,'e40014',83,'log')
            g.spark(p,.176*(1.37-f),'ff1029',.573*power)
            if i in (5,9):
                branch=p+direction*.51+cross*(.62*cos(j*3.+i))
                line(g,p,branch,radius*.57,'d40026',83,'log')
                line(g,branch,branch+direction*.533-cross*.138,radius*.37,'e00422',83,'log')
            prev=p

def fragments(g,t):
    dt=t-20.545
    if not .0<dt<2.17:return
    for j in range(97):
        theta=2.4*j
        u=cos(j*4.612)
        d=V(cos(theta),sin(theta),u*.67)
        rad=(.131+.27*(.5+.5*sin(j*8.511)))*smooth(1.64,.89,dt)
        if j<6:rad*=1.97
        if rad<.012:continue
        # A visible gap follows the line of the cutting arc.
        side=1 if d[1]-.71*d[0]>0. else -1
        v=d*(2.17+4.46*(j*.671%1.))+V(-1.34*side,1.43+side*1.86,0)
        q=HIT+d*(.82+1.33*(j*.618%1))+v*dt-V(0,5.73*dt**2,0)
        if q[1]<.12:continue
        g.geom('stone',q,V(rad,rad*1.21,rad*.85),'472229',62,X(theta+dt*3.)@Y(j*.87-dt*4.53))
        g.spark(q,rad*1.94,'ff7327',.76)
        if j<49:
            for l in range(4):
                g.spark(q-v*(.046*l),(.094-.014*l)*1.44,'ffaf39',.99,1,l)


def invocation(g,t):
    # She arrests the flight with the same sigil that feeds the meteor.
    leap=smooth(9.73,10.91,t)
    rise=smooth(9.73,10.47,t)
    rz=V(-19.6+1.92*leap+1.098*smooth(10.941,12.879,t),
         10.2+.43*sin(pi*leap)+.135*sin(4.9*t)*leap,-.023*leap)
    call=window(t,10.277,11.34,12.53,13.17)
    bluepos=V(-1.,.734,0.)
    if t<13.917:
        if t<10.81:
            for j in range(42):
                f=(t*1.7+.618*j)%1
                p=rz+V(.49*sin(j*2.4),-3.25*f,.414*cos(j*2.4))
                g.spark(p,.105,GOLD,1.31*(1.-f)*window(t,9.73,9.9,10.38,10.81),3,1.56,6.26)
        if t<13.917:
            jelly(g,t,0,rz,.363+.809*rise-.655*call,.211*rise-.547*call,.09*rise*cos(t*6),1.+.19*sin(pi*leap),1.,
                  (blink(t,10.786),.21+.67*rise,.117+.493*smooth(9.73,10.03,t)+.061*rise+.222*call,.05+.95*rise),
                  (.198-.058*rise,.093-.184*rise+.38*call,.74+.19*rise,0.),.43+.09*rise+.86*call,call)
        sig=window(t,9.73,11.46,12.5,13.67)
        seal(g,t,rz+V(0,-.921,0),2.46*sig,True,X(1.571))
        seal(g,-t*.72,rz+V(-.63,.61,-1.27),2.87*sig,True,Y(.21),14)
        if t>10.25:
            for j in range(72):
                f=(j*.618+t*.763)%1.;a=2.4*j+2.37*f
                q=rz+V((1.77-f)*cos(a),-.91+f*2.71,(1.77-f)*sin(a))
                g.spark(q,.128,GOLD,1.13*(1-f)*sig,1,a)
    g.eclipse=window(t,10.065,11.981,20.58,21.52)
    appear=smooth(11.326,12.32,t)
    mp=falling(min(t,20.23))
    if 11.23<t<20.86:
        size=2.534*appear*smooth(20.642,20.497,t)*(1.+(.166+.435*smooth(13.98,15.6,t))*window(t,13.917,15.55,16.,18.22))
        if t<15.55 or t>=19.913:meteor(g,t,mp,size)
        g.star=mp;g.glow=1.73
    if 11.39<t<13.68:
        burst=smooth(11.886,12.72,t)
        for i in range(95):
            a=i*2.39996+.348*(t-11.39)+.226*burst
            r=.86+2.896*burst+2.038*(.5+.5*sin(i*7.))
            p=V(-16.245+cos(a)*r,15.766+.212*cos(i*7.51)+.27*sin(i+t),-3.99+r*sin(a))
            w=.46+.427*sin(i*.65)**2
            g.geom('orb',p,V(1.596,.745,1.594)*w,'927295' if i%2 else 'c4959e',65,Y(i))
            wind=.55+.43*sin(i*16.68+t*2.38)
            g.spark(p+V(.11,-.216,.21),1.68*w,'b75b68' if i%3 else 'ff953c',.667*wind,6,a)
            if i%3==0:
                g.spark(p+V(.01,-.298,.36),.056+.051*wind,'ffd057',wind*2.03,1,a)
        ring(g,V(-16.245,15.766,-3.99),3.73*burst,GOLD,X(1.571))
    if t<10.51:
        at=rz+V(.22,-.136,0);eye=at+V(2.312,-.7-1.86*leap,5.92)
        return eye,at,36.,.122*leap
    if t<11.764:
        at=rz+V(.081,.13,.02);eye=at+V(1.296-.37*call,-.651+.22*call,4.52-.187*call)
        return eye,at,32.2,-.062*call
    if t<12.954:
        macro=smooth(12.09,12.789,t)
        at=mp+V(.022+.42*macro,.45-.711*macro,.0)
        eye=at+V(-1.78+2.946*macro,-4.67+1.93*macro,10.26-4.586*macro)
        return eye,at,42.6-2.2*macro,.074-.151*macro
    if t<13.917:
        at=blend(rz,mp,.49)
        # Downward profile with a foreground mage and the projectile by its shoulder.
        eye=at+V(4.32,4.36,9.984)
        return eye,at,38.29,-.106
    shock=window(t,15.528,15.681,15.99,16.312)
    close=window(t,16.144,16.425,18.917,19.015)
    ready=window(t,16.084,16.623,19.457,19.555)
    light=window(t,18.961,19.069,19.737,20.231)
    take=window(t,19.442,19.533,19.639,19.949)
    mouth=window(t,19.431,19.526,19.677,19.837)
    resolve=window(t,16.077,16.47,19.462,19.524)
    pos,yaw,pitch,bank,stretch=pressure_pose(t)
    inhale=window(t,16.121,16.383,16.53,16.918)
    hold=window(t,15.852,16.012,19.452,19.526)
    aperture=max(.046*(1.-resolve)+.65*shock,
                 (.453+.197*inhale+.045*sin(4.4*(t-16.))) * hold)
    aperture=blend(aperture,1.516,mouth)
    b=jelly(g,t,1,pos,yaw,pitch,bank,stretch,1.+.119*breath_state(t),
            (close,.27+.707*ready-.16*shock,aperture,.104*(1.-resolve)+.461*mouth),
            (-.096,.19-.237*ready,1.-.61*shock+.124*light,light),
            .096+.129*ready+.623*take,.49*shock-.187*close+.622*take)
    mouth_vapour(g,t,b)
    leaf=autumn(g,t)
    if 13.917<=t<15.55:
        k=(t-13.917)/1.633
        for j in range(89):
            angle=2.39996*j+.58*k
            radius=1.38+.121*(j%31)
            h=(.18+1.93*(j*.438%1.))*k**1.8
            q=pos+V(radius*cos(angle),-.674+h+.067*sin(10.*k+j),radius*sin(angle))
            r=(.024+.038*(j*.637%1.))*smooth(.005,.411,k)
            if j%4==0 and r>.003:
                g.geom('stone',q,V(.834,1.67,1.)*r,'564155',6,X(j+1.73*k)@Z(j*4.3-3.9*k))
            else:g.spark(q,r,MOON if j%3 else GOLD,.868*k,5)
        at=V(-3.884,3.39+.2*k,0.)
        shake=.04*(.22+.78*k)
        eye=V(2.88-.68*k,.51+.17*k,1.084-.56*k)+V(0,shake*sin(97.*t),shake*cos(76*t))
        return eye,at,57.2-2.7*k,.012*sin(83.*t)
    if t<16.22:
        k=smooth(15.55,15.87,t)
        macro=window(t,15.662,15.953,16.081,16.291)
        at=b.p+V(-.17-.146*macro,.093+.113*macro,.026+.265*macro)
        eye=at+V(-1.34+.306*k,.719+.11*k,2.67-.301*k)*(1.-.335*macro)
        return eye,at,32.3-.617*k-1.78*macro,.068*shock
    if t<19.52:g.star=LEAF_POND
    if t<FOLLOW_LEAF:
        # The body fills the frame as the interior bubbles rise to the surface.
        f=smooth(16.22,17.406,t)
        at=b.p+V(-.076-.153*f-.253*smooth(16.257,17.198,t),.154-.131*f,.11+.354*f)
        eye=at+V(-1.309-.346*f,.342-.25*f,4.329-1.072*f+.294*breath_state(t))
        return eye,at,30.46-.934*f,-.04+.032*f
    if t<18.763:
        f=smooth(17.736,18.772,t)
        breeze=sin(pi*smooth(FOLLOW_LEAF,18.303,t))
        at=leaf+V(-.118*breeze*cos((t-17.45)*4.87),-.106*(1.-f)+.028*breeze,0.)
        eye=at+V(-.398-.331*f,.341+.777*f,1.413+.111*f)
        return eye,at,26.86+1.3*f,.032*cos(t*4.66)*(1.-f)
    if light>.003:
        for i in range(7 if t<19.49 else 2):
            a=i*2.4+3*t
            q=b.p+V(1.048*cos(a),.889*sin(a),-.201)
            bolt(g,t,q,q+V(.613*cos(a),.594*sin(a),.386*cos(4*a))*light,MOON,.009,.133,i)
        seal(g,t,b.p+V(.01,-.61,-.17),light*1.83,False,X(1.57))
    if t<19.376:
        at=b.p+V(-.431,-.022,.525);eye=at+V(-1.156,-.048,2.478-.399*light)
        return eye,at,28.68,-.041
    pressure_wave(g,t)
    skid_wake(g,t)
    jet(g,t,b)
    if 20.236<t<20.706:
        for j in range(7):
            a=j*2.41
            bolt(g,t,mp+V(0,0,2.84),mp+V(cos(a)*2.17,sin(a)*2.17,1.943),CYAN,.014,.114,j)
    fragments(g,t)
    fracture_arcs(g,t)
    blast(g,t,HIT,20.516,1.46)
    g.flash=.141*window(t,19.525,19.543,19.552,19.611)+.199*window(t,20.512,20.541,20.548,20.628)
    if t<19.913:
        dt=t-SHOT
        # Hold the camera on the launch site as the mage is sent skidding.
        brace=smooth(19.385,19.488,t)
        pull=smooth(-.012,.113,dt)
        follow=smooth(.092,.435,dt)
        jerk=max(0.,dt)
        shake=window(dt,-.006,.013,.019,.176)
        at=V(-1.341-.164*brace+.247*pull+3.77*follow,
              .821-.113*brace+.884*pull-.636*follow+.136*window(dt,-.015,.026,.045,.102),.145)
        at+=V(.146*cos(113.*jerk),.11*sin(131.*jerk),0)*shake
        off=V(-1.553+.906*pull+1.026*follow,.614-.281*pull+.285*follow,
              4.27-.44*brace+4.354*pull-1.776*follow)
        return at+off,at,34.7+5.67*pull-5.1*follow,-.072-.052*pull+.151*follow+.049*shake*sin(jerk*91.)
    if t<20.228:
        # Run with the blade, then whip in above it to reveal the approaching cut.
        f=smooth(19.913,20.228,t)
        blade,radius=blade_path(t)
        at=blend(blade,mp,.402-.307*f)
        at[1]+=.774*(1.-f)
        at=blend(at,HIT,smooth(20.135,20.23,t))
        eye=at+V(.496-2.157*(1.-f),-1.398+.796*(1.-f),10.68-1.002*f)
        return eye,at,52.2-9.9*f,-.173+.219*f
    # Carry the camera into the seam, then recoil before fragments overtake it.
    contact=window(t,20.228,20.25,20.265,20.343)
    press=smooth(20.228,20.51,t)
    release=smooth(20.487,20.787,t)
    recoil=window(t,20.507,20.553,20.578,21.211)
    quake=max(.61*contact,recoil)
    at=HIT+V(.136*quake*cos(94*t),.106*quake*sin(112*t),0)
    eye=at+V(.496-.932*press+.854*release,-1.398+.548*(press-release),
             9.678-1.51*press+2.627*release+3.629*smooth(20.55,21.272,t))
    if t>20.559:
        # One ballistic shard passes through the foreground on the right.
        age=t-20.559
        p=HIT+V(.806+1.262*age,1.399+.294*age-4.97*age*age,1.45+15.54*age)
        g.geom('stone',p,V(.471,.672,.422),'41202d',62,X(11.*age)@Y(-6.39*age))
        for i in range(25):
            a=2.4*i
            q=p+V(.406*cos(a),.502*sin(a),-.131-.076*i)
            g.spark(q,.133-.0034*i,'ffae3d',.81,3,a,1.71)
    return eye,at,42.3-2.3*press,.046-.128*press+.082*release+.049*sin(78*t)*quake

def counter(g,t):
    # Seconds on the screen. The camera starts on axis with the red slime,
    # rushes in to read both eyes, then pulls out along the departing blade.
    sec=output_time(t)
    origin=V(-16.582,10.162,0.)
    tangent=V(.90,.43589,0.)
    normal=V(-.43589,.90,0.)
    alarm=smooth(20.496,20.937,sec)
    evade=smooth(20.949,21.109,sec)
    bend=window(sec,20.991,21.099,21.14,21.461)
    launch=smooth(20.993,21.038,sec)
    slip=window(sec,20.944,21.158,21.72,22.491)*launch
    straighten=smooth(21.382,21.999,sec)
    # Keep the lids open until the trailing edge has passed.
    flinch=window(sec,21.097,21.122,21.139,21.231)
    grin=smooth(21.587,21.953,sec)
    laugh=window(sec,21.918,22.029,22.37,22.61)
    ha=sin(2*pi*(sec-21.963)*5.56)
    scale=1.+.078*alarm*(1.-evade)-.129*bend+.024*slip+.106*ha*laugh
    pinch=window(sec,20.977,21.037,21.067,21.114)*launch
    # Clear the cutting plane upwards and to screen left. Keep the
    # rebound on this side until the blade has passed through the clouds.
    pos=origin+V(-1.306*slip-.103*bend,.843*slip+.169*bend+.079*laugh*ha,
                 -.293*evade+.142*grin)-normal*(.087*pinch)
    yaw=-.04+.086*alarm-.219*bend+.316*slip*(1.-straighten)+.19*grin
    pitch=-.021+.082*bend+.049*slip-.19*laugh+.067*laugh*ha
    roll=.203*bend+.087*slip-.117*straighten+.075*laugh*cos(sec*27.)
    caught=window(sec,20.674,20.823,21.31,21.622)
    mood=(max(flinch,.957*laugh),.28+.46*alarm-.59*grin-1.511*caught,
          .096+.368*alarm-.351*flinch+.574*grin+laugh*(.251+.395*ha)+.349*caught*(1.-flinch),
          (.24-.222*alarm+.922*grin)*(1.-caught))
    look=.067+.103*slip-.196*smooth(21.055,21.097,sec)
    # The pupil has a fixed proportion of the eye throughout the dodge.
    gaze=(look,-.112+.16*alarm-.181*bend,.965,0.)
    actor=jelly(g,t,0,pos,yaw,pitch,roll,scale,1.,mood,gaze,.165+.791*bend+.633*grin,bend+.6*laugh)
    # Keep the cutting edge under the airborne caster through the pass.
    age=sec-21.067
    if -.115<age<.52:
        z=-33.*age-.317*window(sec,21.024,21.056,21.065,21.103)
        centre=origin+V(.005,-.010,z)+normal*(.119*z*smooth(1.69,-1.23,z))
        extent=1.96+4.32*smooth(.019,.342,age)
        sweep=unit(-normal*(.163-.044*smooth(.0,.19,age))+V(0.,0.,-1.))
        basis=np.stack([tangent,sweep,np.cross(tangent,sweep)],axis=1)
        g.geom('sickle',centre,extent,'15d8ff',67,basis)
        for j in range(53):
            u=j/26.-1.
            tip=centre+extent*(u*tangent-.53*u*u*sweep)
            g.spark(tip,extent*(.024+.061*(1.-u*u)),CYAN,.94)
            if j%3:continue
            length=(.29+.78*(j*.638%1))*(.13+.87*smooth(21.108,21.314,sec))
            drift=-sweep*length
            thin=.24+.76*smooth(21.108,21.314,sec)
            g.geom('drop',tip+drift*.49,V(.038*thin,.55*length,.033*thin),'a6ffff',44,fit(drift))
            g.spark(tip,.092,MOON,.93,1,j+t)
    if .198<age<1.052:
        # Curling spindrift on both edges of the opening conveys its depth.
        for i in range(120):
            x=(i*.61803399%1-.5)*18.
            q=age-.226-.013*abs(x)-.163*(i*.764%1)
            if q<=0:continue
            side=1. if i%2 else -1.
            gap=(1.63+.4*cos(.59*x))*smooth(.0,.322,q)+q*.99
            centre=origin+V(0.,0.,-7.5)+tangent*(x+q*.84*sin(i))+normal*(-.904+gap*side)
            g.spark(centre,.072+.096*(i*.29%1),MOON if i%3 else CYAN,
                    .93*smooth(.64,.124,q),1,sec*1.45+i)
    for j in range(23):
        a=j*2.4
        flight=age-.028*(j*.381%1.)
        if not 0.<flight<.46:continue
        v=V(3.42*cos(a)-.812,3.01*sin(a)-1.31,-1.1-4.26*(j*.16%1.))
        u=origin+V(-.411+.137*cos(a),-.197+.122*sin(a),-.071)
        g.launch(u,v,flight,.017+.009*sin(j),GOLD if j%2 else CYAN,.928*(1.-flight*1.7),5)
    # Flame spirals begin on the last laugh, carrying the cut into the duel.
    feed=smooth(22.157,22.518,sec)
    if feed>.002:
        seal(g,t,pos+V(.05,-.76,-.48),1.87*feed,True,X(1.36))
        for j in range(67):
            u=(sec*1.61+j*.618)%1
            a=j*2.4-u*2.26+sec
            p=pos+V(cos(a)*(1.04+.51*u),-.81+u*1.944,sin(a)*.8-.526)
            g.spark(p,.215*feed,GOLD if j%2 else FIRE,(1.-u)*feed*1.67,3,1.,2.87)
    g.flash=.126*flinch
    if 21.02933332<=sec<21.05233332:
        # Film from the sword side, looking past the real blade in the
        # foreground at the contact line on the receding caster.
        u=(sec-21.02933333)/.023
        at=origin+V(-.33+.204*u,.421-.108*u,.54-.339*u)
        eye=at+V(3.539,.986-.324*u,2.216+.261*u)
        return eye,at,35.52-.343*u,-.164+.033*u
    if 21.05233332<=sec<21.09533332:
        # Track the threatened cheek with room for the actual blade.
        u=(sec-21.05233333)/.043
        x=.333
        y=.017
        z=sqrt((1.-.208*y)**2*(1.-y*y)-x*x)
        f=(.5+.5*y)**1.7
        w=sin(6.45*t+y*4.+40.)*f
        q=V(x+.046*w,y+.038*(1.-y*y)*sin(5*x+6*t)*f,z+.029*w)
        pupil_pos=actor.world(q)
        at=blend(pupil_pos,pos+V(.359+.156*u,-.292-.063*u,.28),.513+.094*u)
        eye=at+V(.446+.069*u,.038+.391*u,2.305+.243*u)
        return eye,at,26.544+1.92*u,-.075+.043*u

    focus=smooth(20.24,20.839,sec)
    widen=smooth(20.893,21.398,sec)
    laughshot=smooth(21.718,22.008,sec)
    at=origin+V(-.577*slip,.492*slip+.057*widen,0)
    at=blend(at,pos+V(.037,.025,.082),.893*laughshot)
    at+=V(.063*cos(114.*age),.046*sin(104.*age),0)*flinch
    dist=4.118-1.665*focus+5.11*widen-3.781*laughshot+2.3*window(sec,21.01,21.092,21.134,21.357)
    eye=at+V(.071-.828*widen+1.292*laughshot,.114-.441*widen-.16*laughshot,dist)
    lens=32.8-8.81*focus+15.91*widen-6.78*laughshot
    bank=-.018+.066*bend+.051*flinch
    if 20.872<sec<21.02933332:
        u=smooth(20.872,20.991,sec)
        v=smooth(20.99,21.062,sec)
        at=blend(at,origin+V(.027*v,.047-.093*v,.063),u)
        eye=blend(eye,at+V(-.175-.241*v,.048+.313*v,4.731),u)
        lens=blend(lens,33.21,u)
        bank+=.041*u
    return eye,at,lens,bank



cyclone=vortex.cyclone


def poolburst(g,t,p):
    # The jets are swept volumes, their separated beads follow ballistic paths.
    dt=t-24.39
    if not .0<dt<1.8:return
    blast(g,t,p,24.39,1.134)
    for j in range(22):
        angle=j*2.39996
        delay=.125*((j*.618)%1)
        age=dt-delay
        if age<.003:continue
        rad=2.34+3.49*((j*.2718)%1.)
        v=V(cos(angle)*rad,2.796+4.17*(j*.717%1),sin(angle)*rad*.71)
        col=(FIRE,'46dfff',PINK,'ffac25',MOON)[j%5]
        head=p+v*age-V(0,6.97*age*age,0)
        if head[1]>.013:
            s=.084+.117*(j*.681%1)
            g.geom('drop',head,V(1,1.63,1)*s,col,44,fit(v-V(0,13.94*age,0)))
        if age<.73:
            width=(.16+.16*(j*.871%1))*smooth(.73,.12,age)
            if width<.018:continue
            pts=[]
            for k in range(11):
                u=age*(1.-k/11.)
                curve=V(-sin(angle),.0,cos(angle))*(.272*sin(u*10+j)*sin(u*4.9))
                pts.append(p+v*u-V(0,6.97*u*u,0)+curve)
            streak(g,t,pts,width,col,'ffeddd',True)
        for k in range(4):
            dv=V(1.17*sin(k*1.34),-.768*cos(k*j),.771*cos(k*2.39))
            g.launch(p,v+dv,age,.052+.017*k,col,1.05*smooth(1.12,.49,age),4)


def meadow(g,t):
    bud=smooth(24.56,25.809,t)
    if bud<.009:return
    g.geom('orb',MID+V(0,-.38+.161*bud,0),V(4.85*bud,.449,2.89*bud),'528f47',6)
    for j in range(209):
        a=2.39996*j
        f=.57+.408*((j*.7231)%1)
        x,z=4.53*f*cos(a),2.77*f*sin(a)
        if abs(x)<2.56 and z>-.94 and z<1.49:continue
        openflower=smooth(24.717+f*.661,25.878+f*.618,t)
        if openflower<.012:continue
        y=-.219+.432*sqrt(1.-f*f*.885)
        p=MID+V(x*bud,y,z*bud)
        w=(.133+.116*(j*.783%1))*openflower
        for k in range(3):
            g.geom('leaf',p+V(.067*cos(a*k),.4*w,.07*sin(a*k)),V(.35,.918,.231)*w,('59a354','83c64c','b1dd63')[k],5,Y(a+2.1*k)@Z(.38+.24*k))
        if j%3==0:continue
        c=('ff85b5','fff5c2','ffc357','9cdfff','ff80a8','ffe89b','df9bff')[j%7]
        o=p+V(.063*sin(a+2*t),w*.953,0)
        R=X(.71+.67*sin(a))@Z(.379*sin(t+a))
        for k in range(5):
            axis=R@Y(1.2566*k)
            g.geom('petal',o+axis@V(.312*w,0,0),V(.292,.128,.202)*w,c,9,axis)
        g.geom('bead',o+R@V(0,.075*w,0),w*.204,'ffae3f',7)
    for j in range(41):
        a=j*2.4
        q=MID+V(3.62*cos(a)+.167*sin(t),.2+((.56*j+.348*t)%2.1),1.28*sin(a)-.77)
        g.spark(q,.104,'ffe285',.76+.45*sin(j+4.5*t),1,a+t)

# Timings of the short impacts in the finished movie, separate from the
# slowed simulation. Positive X means that red is gaining ground.
CONTEST=(1482.,1568.,1672.,1720.)
def contest_frame(sec):
    return 60.*(sec+1.+flow_offset(sec)/.55)

# Each side gets a check and a second effort before the return to centre.
# Keys are in screen frames to keep reversals out of the facial inserts.
_FORCE=((1470,0.),(1482,0.),(1494,-.38),(1505,-.18),(1528,-.48),
        (1547,-.25),(1554,.26),(1568,2.16),(1576,1.76),(1594,2.34),
        (1604,2.21),(1621,2.31),(1648,1.78),(1656,1.12),(1672,-2.14),
        (1680,-1.66),(1693,-2.28),(1704,-2.16),(1710,-1.74),
        (1720,.50),(1726,-.37),(1732,.23),(1740,0.))
def pressure_centre(sec):
    k=contest_frame(sec)
    lock=window(k,1474,1482,1741,1755)
    dx=0.
    for (a,start),(b,end) in zip(_FORCE,_FORCE[1:]):
        if a<=k<b:
            dx=blend(start,end,smooth(a,b,k))
            break
    load=min(1.,abs(dx)/2.25)
    dx+=lock*(.048*sin(.68*k)+.024*sin(1.26*k))
    dy=lock*(.495-.539*load+.094*cos(.141*k)+.24*window(k,1710,1721,1728,1743))
    return MID+V(dx,1.976+dy,lock*(.168+.117*cos(.081*k)))

def backwash(g,k,p,weight):
    # A bow wave wraps the defending side of the barrier. Filaments are
    # anchored to the meeting point, trailing towards the pressed caster.
    if weight<.035:return
    side=1 if p[0]>MID[0] else -1
    tint='74edff' if side>0 else 'ff9430'
    for j in range(3):
        phase=(k*.036+j/3)%1.
        power=weight*sin(pi*phase)**.65
        level=.50+1.21*phase
        pts=[]
        for i in range(19):
            a=(i-9)*.145
            pts.append(p+V(side*(.18+level*(cos(a)-.58)),
                           level*sin(a),.51+.14*cos(a)))
        for i in range(18):
            w=.028*power*sin(pi*(i+.5)/18.)**.7
            line(g,pts[i],pts[i+1],w,tint,7)
            g.spark(pts[i],.127*power,tint,.44*power)
    for j in range(38):
        age=(k*.0407+j*.61803399)%1.
        sign=1. if j%2 else -1.
        q=p+V(side*(.196+.42*age+1.84*age*age),
              sign*(.19+(.87+.86*sin(45.*j)**2)*age**.63),
              -.37+.38*cos(j*2.4))
        power=weight*(1.-age)*sin(pi*age)**.52
        v=V(side*(.61+4.53*age),sign*(1.23+.33*cos(j)),.11)
        g.geom('drop',q,V(.034,.284,.033)*power,tint,7,fit(v))
        g.spark(q,.15*power,tint,.96*power)

def crossfire(g,sec,p):
    lock=window(sec,23.225,23.27,24.207,24.386)
    if lock<.001:return 0.
    k=contest_frame(sec)
    backwash(g,k,p,smooth(.96,2.18,abs(p[0]-MID[0])))
    punch=0.
    for i,hit in enumerate(CONTEST):
        dt=(k-hit)/60.
        if dt<0. or dt>.48:continue
        # Sparks inherit the position at impact, never the next reversal.
        centre=pressure_centre(clash_frame(hit)/60.-1.)
        power=(.87,1.12,1.29,1.36)[i]
        punch=max(punch,power*exp(-dt*9.8))
        color=('fffed1',GOLD,MOON,'ffc4ff')[i]
        a=smooth(.475,.072,dt)*power
        rim=.052+3.64*(1.-exp(-dt*6.24))
        if a>.069:
            arc(g,centre,rim,color,1.13*a,Y(.47+i*.162)@X(.24-.11*i),104,.055+.051*a)
            g.ripple(V(centre[0],0,.13),dt,1.46*a)
        for j in range(83):
            age=dt-.037*(.729*j%1.)
            if age<=0:continue
            theta=2.4*j+.687*i
            speed=4.1+11.52*(j*.4291%1)
            v=V(cos(theta),sin(theta)+.217,.417*sin(j*9.))*speed
            g.launch(centre,v,age,(.023+.041*(j*.287%1))*a,
                     color if j%3 else ('ffe49a' if v[0]<0 else MOON),1.98*a,5)
    g.star=p;g.glow=1.65+1.07*punch
    # The spark is attached to the contact in world space. Its brightest
    # point stays local, so both faces remain legible during a reversal.
    flow=sec+flow_offset(sec)
    # Pull the bloom back on the blue close-up. The contact is nearly
    # touching her cheek, and the arc should frame rather than cover it.
    near=window(k,1605,1611,1649,1655)
    focus=window(k,1735,1749,1757,1763)
    flash=lock*(.703+.153*sin(59.*flow)+.977*punch)*(1.-.47*near)*(1.-.88*focus)
    lock*=1.-.34*near-.68*focus
    spark=p+V(0.,0.,.375+.43*smooth(24.02,24.28,sec))
    g.spark(spark,.874*lock,'ffd4f8',.713*flash)
    g.spark(spark,.913*lock,'fff8f8',1.79*flash,1,sec*3.9)
    g.spark(spark,.137*lock,'fffad6',1.24*flash,3,.056*sin(41.*sec)+near*.714,14.+6.5*punch)
    g.spark(spark,.119*lock,'acefff',1.29*flash,3,1.35+.137*cos(34.*sec),9.13)
    # Forked electric arcs reach away from the contact instead of evenly
    # encircling it. Only evolve the path every few frames.
    tick=floor(23.*flow)
    for j in range(6):
        a=1.56+.95*sin(9.18*j+6.*flow)+(pi if j%2 else 0.)
        size=lock*(1.019+1.042*(.5+.5*cos(4.16*j+flow*12.))+1.049*punch)
        end=p+V(cos(a)*1.4,sin(a),.23*sin(j*3))*size
        tint=GOLD if j in (1,4) else MOON if j in (0,3) else 'dc84ff'
        bolt(g,flow,p,end,tint,.009+.006*flash,.126*size,7.6*j)
        if j%2==0:
            mid=blend(p,end,.51)
            bolt(g,flow,mid,mid+V(cos(a+.89),sin(a+.89),.052)*(.48*size),tint,.011,.11,j+tick)
    return punch

def finale(g,t):
    if t<22.114:return counter(g,t)
    melee=window(t,22.099,23.346,23.967,24.403)
    g.eclipse=window(t,22.119,23.218,24.326,25.386)*.756
    sec=output_time(t)
    reach=.256+.744*smooth(22.775,23.26,sec)
    catch=smooth(23.974,24.39,t)
    collide=pressure_centre(sec)
    k=contest_frame(sec)
    contest=window(k,1460,1488,1750,1763)
    dx=collide[0]-MID[0]
    drive=.50*dx
    pinch=window(k,1737,1752,1757,1763)
    g.eclipse+=contest*(.083+.134*pinch)
    age=t-24.39
    meadow(g,t)
    if melee>.001:
        for j in (0,1):
            cyclone(g,t,collide,j==0,melee,reach)
            spray(g,MID+V(2.967*(2*j-1),.022,.02),t-22.479,.915,j==0,seed=j)
    if 23.247<sec<24.603:
        r=(.138+.12*smooth(23.25,23.516,sec)+.817*smooth(23.914,24.21,sec)-.542*catch)*smooth(.208,.014,age)
        r*=smooth(23.247,23.285,sec)*(1.-.642*pinch)
        if r>.002:
            g.geom('jelly',collide,V(1.,1.1,1.)*r,'9118ff',43,Y(t*4.15))
            for j in range(4):
                R=Z(j*.872+t*.72)@X(1.29)
                ring(g,collide,1.35*r,CYAN if j%2 else GOLD,R)
                arc(g,collide,1.35*r,PINK if j%2 else MOON,.661,R,34,.18)
            g.spark(collide,r*1.87,PINK,.67)
            g.star=collide;g.glow=1.3
    size=window(sec,23.267,23.499,24.277,24.432)
    if size>.037:
        radius=size*(.733+.417*smooth(23.64,24.26,sec)+.083*sin(38.*sec))*(1.-.66*pinch)
        g.geom('orb',collide,V(1.-.153*abs(drive),1.03+.104*abs(drive),1.)*radius,'83efff',85,X(.814*sec))
    punch=crossfire(g,sec,collide)
    g.duress=(float(drive),min(1.,punch),pinch,contest)
    if pinch>.005:
        # Collapse the halo and spray inward before the lake blows open.
        g.glow*=1.-.83*pinch
        for h in range(83):
            u=(k*.053+.618*h)%1.
            a=2.39996*h
            d=V(cos(a),sin(a),.25*cos(8.31*h))
            q=collide+d*(.14+3.78*(1.-u)**1.7)
            weight=pinch*sin(pi*u)
            col=CYAN if h%2 else GOLD
            line(g,q,q+d*.627*weight,.017*weight,col,7)
            g.spark(q,.107*weight,col,.87*weight)
    poolburst(g,t,collide)
    nap=smooth(25.933,26.724,t)
    pop=smooth(26.744,27.414,t)
    joy=smooth(27.282,28.384,t)
    closer=smooth(27.163,28.624,t)
    trade=window(t,27.127,27.48,27.616,27.914)
    watch=window(t,27.54,27.928,28.591,28.928)
    bump=window(t,28.167,28.246,28.277,28.469)
    laugh=window(t,28.428,28.778,29.933,30.63)
    for j in (0,1):
        sign=2*j-1
        ybase=.734
        arrive=26.194 if j else 25.807
        descend=smooth(22.09,22.836,t)
        blastoff=max(0.,min(1.,age/(arrive-24.39)))
        par=4.*blastoff*(1.-blastoff)
        ease=1.-(1.-blastoff)**2
        gleeful=window(t,28.417+.434*j,28.696+.434*j,28.905+.434*j,29.223+.434*j)
        hug=smooth(28.28,29.59,t)
        tired=window(t,arrive-.191,arrive-.033,26.704+.128*j,26.973+.129*j)
        elated=window(t,28.012+.403*j,28.179+.403*j,28.449+.12*j,28.668+.12*j)
        final=window(t,29.052+.135*j,29.385+.135*j,30.,30.4)
        air=window(t,24.376,24.51,24.615,25.214)
        flinch=window(t,23.888,24.029,24.145,24.408)
        stretch=(1.+.042*sin(6*t+1.41*j)+.141*melee-.228*flinch-.27*air+
                 bounce(t,arrive)-.221*tired+.087*gleeful+.047*final)
        losing=max(0.,sign*drive)
        stretch+=.096*losing-.17*punch
        x=.456*drive-5.+sign*(2.937-.837*reach+1.46*par-.435*ease-.365*closer-.103*hug+1.25*melee)
        if not j:x-=8.045*(1.-descend)
        lift=(.671+.339*melee)*(1.-blastoff)+par*(1.879+.23*j)
        if j:
            lift*=descend
            x+=1.45*(1.-descend)
        else:lift+=4.82*(1.-descend)
        lift+=.176*ease+.232*gleeful+.186*losing+.094*punch
        zz=.212+.19*par-.052*ease-.191*closer
        roll=-sign*.23*melee-sign*2*pi*ease+sign*.139*nap+sign*.12*gleeful
        roll-=drive*.266
        tilt=.261*tired-.151*air+.065*pop-.246*final-.172*losing
        yaw=-sign*(.87-.314*par-.286*ease-.443*joy)
        opened=(max(tired,elated,final,.93*smooth(.781,1.08,losing),blink(t,22.71,24.059,27.962+.291*j)),
                .85-.72*ease,.363+.19*losing+.376*melee+.227*air-.272*tired+.331*joy-.348*j*(1.-tired),.157+.804*joy+.54*(1.-ease)*(1.-j))
        gaze=(-sign*(.103+.057*pop),.118*melee-.129*pop+.062*joy,.99-.37*air,0.)
        if sec<25.33:
            # The near caster turns her cheeks into the tracking camera.
            yaw+=.495*sign*window(sec,22.27 if not j else 23.48,
                                   22.49 if not j else 23.91,22.981 if not j else 24.85,
                                   23.31 if not j else 25.33)
        # Loading, resisting and releasing use different silhouettes. The
        # losing jelly recoils, braces low, then snaps forward over its seal.
        if contest>0.:
            brace=window(k,1603,1628,1635,1651) if j else max(
                  window(k,1510,1528,1534,1548),window(k,1684,1701,1706,1719))
            go=window(k,1635,1654,1674,1706) if j else max(
                  window(k,1532,1549,1575,1609),window(k,1706,1718,1723,1741))
            impact=1672. if not j else 1568.
            wait=k-impact
            recoil=0. if wait<0 else exp(-.063*wait)*sin(.285*wait)
            strain=smooth(.7,2.21,sign*dx)
            effort=max(go,.73*strain,brace)
            shiver=(.54*sin(.94*k)+.46*sin(1.559*k))*effort
            crush=window(k,1735,1750,1757,1763)
            # Cancel common drift, so the gap to the barrier really closes.
            x+=contest*(-.456*drive+sign*(.277*strain+.197*recoil-.566*go+
                        .132*brace-.199*crush+.029*shiver))
            stretch+=contest*(-.216*strain-.190*brace+.098*go-.142*recoil+
                              .022*shiver-.11*crush)
            stretch=max(.747,stretch)
            lift+=contest*(-.18*strain-.255*brace+.178*go+.139*recoil+.043*shiver)
            roll+=contest*sign*(.167*go-.071*strain-.217*recoil+.058*shiver)
            tilt+=contest*(.143*brace-.154*go-.057*shiver)
            # The close-ups start in shadow, then each caster drives through.
            turn=window(k,1601,1610,1650,1661) if j else window(k,1499,1509,1549,1560)
            yaw+=contest*sign*(.176*strain-.066*turn)
            lid=.035+.209*effort+.278*brace+.262*max(0.,recoil)-.136*go
            lid=min(.79,max(.015,lid))
            # Only one short involuntary blink on a hit.
            lid=max(lid,.97*window(k,impact-1,impact+1,impact+3,impact+7))
            charge=window(k,1633,1644,1651,1666) if j else window(k,1530,1541,1549,1562)
            grin=0. if j else .86*window(k,1511,1527,1534,1546)
            mood=V(lid,1.,.31+.16*strain+.56*go+.208*crush+.176*grin,.015+grin)
            opened=blend(V(*opened),mood,contest)
            gaze=blend(V(*gaze),V(-sign*(.206+.08*go),.045+.1*brace,.98,.35*charge),contest)
            # The skid leaves a fan moving away from the caster at water level.
            shove=max(strain,.86*go,crush)*contest
            if shove>.05:
                foot=V(x,.047,zz)
                for h in range(57):
                    u=(.035*k+h*.618)%1.
                    speed=.937+.775*sin(h*2.4)**2
                    q=foot+V(sign*(.32+speed*u),3.14*u*(1.-u)*(.32+.36*cos(h)**2),.67*sin(5.4*h)*u)
                    g.spark(q,(.051+.041*cos(h)**2)*shove,MOON,(1.-u)*shove,5,.5,1.5)
                g.ripple(foot,(k/60.+.27*j)%.92,.87*shove)
        if t>26.733:
            surprise=window(t,26.742,27.014,27.231,27.498)
            listen=window(t,27.126,27.396,28.308,28.67)
            yaw+=-sign*.429*trade+watch*(-.433 if j else .144)
            roll+=sign*.138*trade+(.107 if j else .281)*bump
            tilt-=.225*watch
            stretch+=.064*surprise+.044*trade+(.023 if j else -.241)*bump
            lift-=.153*gleeful
            if not j:
                lift+=.085*abs(sin(15.*t))*laugh
                stretch+=.062*cos(24.*t)*laugh
            eye=max(tired,blink(t,27.454+.263*j),bump if not j else .0,smooth(28.649+.514*j,28.91+.484*j,t))
            open_mouth=blend(.105+.181*surprise+.147*watch,.144 if j else 1.057+.22*sin(t*23.),laugh)
            smile=blend(.084+.15*trade,.762 if j else .998,laugh)
            blendin=smooth(26.733,27.015,t)
            opened=blend(V(*opened),V(eye,.18+.58*surprise,open_mouth,smile),blendin)
            gaze=(-sign*(.161+.19*trade)-.128*watch,.28*watch-.157*surprise,.978-.353*surprise,0.)
        b=body(g,t,j,x,lift,zz,yaw,tilt,roll,stretch,1.,opened,gaze,.24+.698*melee+.416*joy+.24*gleeful,tired+.38*air)
        if not j:cap_top=b.p[1]+.826*stretch
        if t<22.81 and not j:
            for k in range(51):
                u=k/51
                g.spark(b.p+V(-1.837*u,.677+1.4*u+.38*sin(k*3),.185*cos(k*2.4)),
                        .17,GOLD,1.364*(1.-u)*(1.-descend),3,2.39,4.32)
        if arrive<t<arrive+.943:
            spray(g,V(x,.138,zz),t-arrive,.729,not j,small=True,seed=j*3)
    # A remnant of the fused spell drips onto the grass, sleeps, then springs to life.
    if t>24.52:
        drop=smooth(24.59,26.381,t)
        speed=max(.0,min(1.,(t-26.768)/.718))
        hop=4.*speed*(1.-speed)
        # The little one crouches, leaps from the grass to the crown, then
        # takes a second, shorter arc back. Both feet inherit the moving parent.
        up=min(1.,max(.0,(t-27.642)/.596))
        down=min(1.,max(.0,(t-28.312)/.536))
        perch=up-down
        airpath=4.*(up*(1.-up)+down*(1.-down))
        prep=window(t,27.492,27.612,27.645,27.738)
        z=.347+.426*drop+.141*hop-.284*perch
        sx=blend(-5.,g.flame[0]+.219,perch)+.132*airpath
        size=.247*smooth(24.529,25.297,t)+.235*smooth(26.189,26.917,t)
        deform=1.-.522*window(t,26.119,26.491,26.707,26.978)+.184*hop+bounce(t,27.486)
        deform+=.197*airpath-.321*prep-.242*bump-.274*window(t,28.778,28.857,28.887,29.068)
        lift=.163+1.78*(1.-drop)+.867*hop
        lift=blend(lift,cap_top-.021,perch)+(1.103 if down==0. else .876)*airpath
        if size>.001:
            if t<26.77:
                g.geom('jelly',V(sx,lift+.358*deform,z),V(.474/sqrt(deform),.352*deform,.443/sqrt(deform))*size/.418,'e76cff',43,Y(t*3.41))
                for i in range(9):
                    a=i*2.4+4*t
                    q=V(sx,lift+.367*deform,z)+V(cos(a),.41*sin(a*3),sin(a))*(.51+1.43*(1.-drop))
                    g.spark(q,.142,PINK if i%2 else MOON,.96,1,t)
            else:
                body(g,t,2,sx,lift,z,.624*sin(4.1*t)*(1.-closer)-.434*prep,-.157+.166*airpath,-.298*sin(4.764*t)*(1.-closer*.75)+.287*airpath,
                     deform,size,(max(blink(t,27.496,28.348),smooth(29.344,29.628,t)),.02,.83,.998),(.02,.089,.94,0.),.84)
                if .0<t-28.231<.451:
                    dt=t-28.231
                    for j in range(18):
                        a=j*2.4
                        g.launch(V(g.flame[0],cap_top,.328),V(cos(a)*2.44,2.93+.72*sin(a),.526*sin(2.*a)),
                                 dt,.064+.012*cos(a),GOLD if j%2 else 'ffcf93',1.247*smooth(.437,.058,dt),5)
                burst=t-26.763
                if burst<.83:
                    for i in range(27):
                        a=i*2.4
                        g.launch(V(-5.,.401,.68),V(cos(a)*2.75,3.83+.562*sin(i*3),sin(a)*1.41),burst,.028+i%4*.012,
                                 GOLD if i%3 else PINK,1.42*smooth(.867,.242,burst),5)
    g.flash=.071*punch+.722*window(t,24.358,24.413,24.469,24.66)

    shake=window(t,24.346,24.419,24.488,24.938)
    camera=smooth(24.31,24.998,t)
    settle=smooth(24.988,26.742,t)
    at=V(-5.+.137*shake*cos(t*115),1.49+.521*melee+.861*camera-1.361*settle+.041*pop+.154*joy+.088*shake*sin(114*t),.337*settle)
    truck=smooth(22.798,24.287,t)
    offset=V(-2.34+4.21*truck-2.247*settle+.376*closer,.909-.724*truck+1.95*camera-1.125*settle+.166*joy,
             10.496-2.583*truck+5.466*camera-5.711*settle-.974*closer)
    enter=1.-smooth(22.114,22.95,t)
    at+=V(-3.9*enter,2.5*enter+.74*melee,0.)
    offset+=V(-1.6*enter,1.23*enter,5.8*enter+4.56*melee)
    at+=V(.27*drive+.087*punch*cos(sec*109.),.067*punch*sin(sec*154.),0.)
    offset[2]+=.391*punch-.693*window(sec,23.254,23.81,24.138,24.362)
    bank=.041*sin(87*t)*shake-.057*(1.-truck)+.126*enter+.05*drive-.021*punch
    if sec<25.57:
        # Stay on the same side of the action line for the full 120 degree pass.
        arc_angle=np.deg2rad(-60.+53.*smooth(22.51,23.308,sec)+
                            26.*smooth(23.26,23.91,sec)+41.*smooth(23.93,24.755,sec))
        pivot=(arc_angle-np.arctan2(offset[0],offset[2]))*smooth(25.57,24.755,sec)
        offset[2]+=2.415*window(sec,23.51,23.894,24.226,24.422)
        offset=Y(pivot)@offset
        offset[1]+=abs(sin(arc_angle))**2*2.87*smooth(25.33,24.23,sec)
        if 23.31<=sec<23.49 or 23.64<=sec<23.81:
            red=sec<23.6
            sign=1 if red else -1
            p=g.flame if red else g.ice
            phase=smooth(23.31,23.49,sec) if red else smooth(23.64,23.81,sec)
            # Push past each caster's shoulder line as the spell overtakes them.
            fire=smooth(.57,.98,phase)
            at=p+V(.086*sign,.058+.05*fire,.116)
            eye=p+V(sign*(2.14-.484*phase),.416-.697*phase,3.64-.757*phase+.2*fire)
            return eye,at,34.7-1.91*phase,-sign*(.056+.089*fire)
        if contest>0.:
            # Stay on the same side of the lake and keep both casters on
            # screen while the contact runs from one end to the other.
            snap=window(k,1725,1748,1756,1764)
            surge=window(k,1547,1567,1573,1597)+window(k,1648,1671,1676,1702)
            at+=contest*V(-.184*drive+.051*punch*sin(1.74*k),
                           -.047+.061*punch*sin(2.03*k),0.)
            offset*=1.-contest*(.064+.06*surge+.173*snap)
            offset[1]-=.51*contest
            bank+=contest*(.021*drive+.023*punch*cos(.87*k))
    if t>26.88:
        # Track the bounce before opening the frame over the island.
        pull=smooth(28.913,30.101,t)
        lift=window(t,27.595,27.98,28.575,28.909)
        at+=V(-.392*lift,.613*lift+.683*pull,-.264*pull)
        offset+=V(.411*lift-.889*pull,-.378*lift-1.314*pull,.868*lift+6.953*pull)
        bank+=.039*lift-.011*pull
        return at+offset,at,36.8-5.42*settle-2.14*closer+10.35*pull,bank
    return at+offset,at,36.8-5.42*settle-2.14*closer,bank


def animate(t):
    g=newscene(t)
    s=screen_time(t)
    if s<1.63:eye,at,lens,bank=intro(g,t)
    elif s<5.596:eye,at,lens,bank=wyrm_shot(g,t,s)
    elif t<9.73:
        eye,at,lens,bank=skirmish(g,t)
    elif t<21.353:eye,at,lens,bank=invocation(g,t)
    else:eye,at,lens,bank=finale(g,t)
    pollen(g,t,at)
    return g,eye,at,lens,bank,1.,2.72

# Continuations use one real 3D camera. Across cuts the actor and light stay
# on the original clock. The difference between the two camera rigs decays to
# zero before the next beat, including the brief eye-open and breath poses.
TRAVEL=((1.63,.208),(screen_time(10.51),.175),
        (screen_time(12.954),.22),(screen_time(16.22),.171),
        (screen_time(FOLLOW_LEAF),.221),(screen_time(19.376),.124))
# Different lines of sight use a pair of live cameras instead. Direction
# follows the subject, except for the water ripple expanding into the eye.
CUTS=((3.196,.106,.99,.08),(5.596,.137,.16,-.53),
      (screen_time(11.764),.146,-.08,-1.05),(screen_time(13.917),.115,.23,-.62),
      (screen_time(15.55),.126,-.73,-.38),(screen_time(18.763),.136,0.,0.),
      (screen_time(19.913),.103,-.83,.55),(21.353,.045,-.35,.26),
      (22.114,.091,.75,-.34),
      (track_time(23.31),.0045,.49,.12),(track_time(23.49),.0045,.63,-.16),
      (track_time(23.64),.0045,-.53,.11),(track_time(23.81),.0045,-.61,-.12))
_RIG_DELTA={}
def tracking(seconds,eye,at,lens,bank):
    for boundary,span in TRAVEL:
        if abs(seconds-boundary)>=span:continue
        if boundary not in _RIG_DELTA:
            a,b=[animate(story_time(boundary+offset))[1:5] for offset in (-.000001,.000001)]
            _RIG_DELTA[boundary]=tuple(y-x for x,y in zip(a,b))
        w=smooth(boundary-span,boundary+span,seconds)-float(seconds>=boundary)
        return tuple(x+w*delta for x,delta in zip((eye,at,lens,bank),_RIG_DELTA[boundary]))
    return eye,at,lens,bank

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--still',type=float,nargs='+')
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--two-beat',action='store_true',help='Use the longer ice and ember looks')
    p.add_argument('--out',default='visual.mp4')
    p.add_argument('--qa',action='store_true')
    arg=p.parse_args()
    app=Render(arg.width,arg.two_beat)
    if arg.still:
        for t in arg.still:
            data,n=app.frame(t,measure=True)
            frame=Image.frombytes('RGB',app.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            frame.save('qa/f%04d.jpg'%round(100*t),quality=96,subsampling=0)
            if arg.qa:
                original=app.frame(t,False)[0]
                delta=np.abs(np.frombuffer(data,np.uint8).astype('i2')-np.frombuffer(original,np.uint8)).reshape(-1,3)
                changed=int((delta.max(1)>8).sum())
                print(t,n,changed,flush=True)
                assert n>0 and changed>10
    else:
        enc=subprocess.Popen([iof.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','%dx%d'%app.size,'-framerate',str(arg.fps),'-i','pipe:0','-vf','vflip','-c:v','libx264','-threads','4','-preset','veryfast','-pix_fmt','yuv420p','-crf','18','-movflags','+faststart',arg.out],stdin=subprocess.PIPE)
        for j in range(35*arg.fps):
            enc.stdin.write(app.frame(j/arg.fps)[0])
            if j%arg.fps==0:print(j,flush=True)
        enc.stdin.close()
        assert enc.wait()==0
