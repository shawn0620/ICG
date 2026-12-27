"""Shared OpenGL geometry, passes, instancing and particles. Call stage.init() first."""
import vortex
import numpy as np, moderngl as gl
from math import pi, cos, sin, sqrt, radians
V=lambda *p:np.array(p,dtype='f')
S=lambda *p:np.diag(p if len(p)==3 else (p[0],)*3).astype('f')
I=S(1.)
O=V(0,0,0)
PULSE_STEP = 5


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
uniform float t;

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
uniform float t,shock,flare,blue,playhead;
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
        float s=dot(world,tangent), h=dot(world,normal)+.16*z;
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
    // A neutral, downturned lid is independent of the smiling blink in the coda.
    col=mix(col,vec3(.054,.193,.467),.267*focus*smoothstep(-.114,.454,uv.y));
    vec2 cheek=(a-vec2(.487,-.258))*vec2(5.7,9.9);
    col=mix(col,vec3(1.,.233,.361),.81*(1.-.855*focus)*exp(-dot(cheek,cheek)));
    col+=(1.-focus)*vec3(.37,.23,.18)*ellipse(cheek-vec2(.12,.06),vec2(.447,.19));
    col+=.36*(1.-focus)*disc(a-vec2(.619,-.244),.022);
    vec2 xy=a-vec2(.333,.017);
    float eyeH=who==1?.185:.214;
    float blink=m.x;
    float smile=m.w;
    float upper=xy.y+m.y*(-.94*xy.x-.093)+focus*(.09+.115*xy.x);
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
        lens=mix(lens,vec3(.044,.014,.096),1.-smoothstep(.574*g.z,.65*g.z,rad));
        lens=mix(ink,lens,1.-smoothstep(.786,.998,length(e)));
        lens=mix(lens,mix(vec3(1.12,2.71,3.07),vec3(.005,.104,.448),smoothstep(.52,.969,rad)),g.w);
        lens+=white*disc(e-vec2(-.254*side,.351),.26);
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
            lens+=reflection*shine;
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
    col=mix(col,ink,hairline(brow,.013+.006*focus)*(1.-smoothstep(.083,.134,abs(xy.x)))*(.17+.77*abs(m.y)));
    if(who==0 && playhead>21.064 && playhead<22.52){
        vec2 nick=uv-vec2(.48,-.235);
        float line=abs(nick.y-.46*nick.x);
        float slash=(1.-smoothstep(.081,.16,abs(nick.x)))*smoothstep(21.064,21.113,playhead);
        col=mix(col,vec3(.67,.08,.119),slash*(1.-smoothstep(.006,.024,line)));
        col+=vec3(.24,.37,.46)*slash*(1.-smoothstep(.008,.018,abs(nick.y-.46*nick.x+.022)));
    }
    vec2 mouth=uv+vec2(0.,.18);
    float width=.055+.108*smile+.047*held;
    // An asymmetric corner lifts just before the cast.
    mouth.y-=.046*uv.x*smile*float(who==0);
    float curved=mouth.y-.07*smile*pow(min(1.1,a.x/width),2.);
    curved+=.018*held*pow(min(1.08,a.x/width),2.);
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
        inner=mix(inner,white,fang);
    }
    if(who<2 && playhead>23.25 && playhead<24.27){
        float bite=smoothstep(23.25,23.32,playhead)*(1.-smoothstep(24.12,24.27,playhead));
        float band=(1.-smoothstep(.48,.79,abs(lips.y)))*(1.-smoothstep(.78,.92,abs(lips.x)));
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
VERT=VERT.replace('    if(k==68){',vortex.VERTEX+'\n    if(k==68){',1)
FRAG=FRAG.replace('    if(k==69){',vortex.SURFACE+'\n    if(k==69){',1)


class Render:
    def __init__(self,width,two_beat=False):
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
        from grade import EXTRACT
        self.filter=g.program(vertex_shader=QUAD,fragment_shader=EXTRACT)
        self.filter['scene']=0
        self.maskquad=g.vertex_array(self.filter,[])
        self.bright=g.texture((width//2,width*9//32),4,dtype='f2')
        self.bright.repeat_x=self.bright.repeat_y=False
        self.glowbuf=g.framebuffer([self.bright])
        self.post['bloom']=4
        self.col=g.texture(self.size,4,dtype='f2')
        self.col.repeat_x=self.col.repeat_y=False
        self.dep=g.depth_texture(self.size);self.dep.compare_func=''
        self.dep.repeat_x=self.dep.repeat_y=False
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
        t=track_time(t)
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
        g.copy_framebuffer(self.scene,self.aa)
        g.enable_only(0)
        self.col.build_mipmaps(0,5)
        self.glowbuf.use()
        self.col.use(0)
        self.maskquad.render(gl.TRIANGLES,vertices=3)
        self.bright.build_mipmaps(0,5)
        self.bright.use(4)
        self.output.use()
        self.col.use(0);self.dep.use(1)
        self.mask.use(2)
        self.post['sunDepth']=2
        self.post['fromClip'].write((light@np.linalg.inv(view)).T.astype('f').copy())
        self.post['focal']=np.linalg.norm(eye-at)*focus;self.post['aperture']=ap
        self.post['time']=t
        self.post['play']=output_time(seconds)
        self.post['beat']=beat
        self.post['flash']=scene.flash
        self.post['shutter']=ramp
        self.post['handoff']=phase
        self.previous.use(3)
        self.quad.render(vertices=3)
        data=None if phase==1 else self.output.read(components=3,alignment=1)
        err=g.error
        if err!='GL_NO_ERROR':raise RuntimeError(err)
        return data,count
FIRE='ff481b';GOLD='ffbc3e';CYAN='18d7ff';MOON='a2faff';PINK='f95dff'
FIRE='ff481b';GOLD='ffbc3e';CYAN='18d7ff';MOON='a2faff';PINK='f95dff'
FIRE='ff481b';GOLD='ffbc3e';CYAN='18d7ff';MOON='a2faff';PINK='f95dff'
FIRE='ff481b';GOLD='ffbc3e';CYAN='18d7ff';MOON='a2faff';PINK='f95dff'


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


def bolt(g,t,a,b,c=CYAN,w=.018,amp=.16,seed=0):
    prev=a;step=int(t*21)*5.74+seed
    for j in range(1,12):
        f=j/11
        p=blend(a,b,f)+V(sin(26.23*j+step),cos(j*36.1+step),.48*cos(24*j+step))*(amp*sin(f*pi))
        line(g,prev,p,w,c)
        line(g,prev+V(0,0,w),p+V(0,0,w),w*.56,'efffff')
        g.spark(p,.145 if t<23.2 else .086,c,1.27 if t<23.2 else .73)
        prev=p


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
