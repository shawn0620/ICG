"""Starfruit. A self-contained OpenGL 3.3 film, Y up, characters look along local +Z."""
import garden, wavefield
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

def lathe_fur(head):
    """Short, combed triangular tufts rooted on a parametric coat."""
    r=np.random.default_rng(319 if head else 481)
    n=21300 if head else 8000
    a,b=r.uniform(0,2*pi,n),r.uniform(-1,1,n)
    h=np.sqrt(1-b*b)
    pos=np.stack([h*np.cos(a),b,h*np.sin(a)],axis=1)
    normal=pos.copy()
    if head:
        pos[:,0]*=1+.137*np.exp(-((b+.32)/.435)**2)
        pos[:,2]*=1+.062*np.exp(-((b+.22)/.45)**2)
    side=np.stack([-np.sin(a),np.zeros(n),np.cos(a)],axis=1)
    comb=np.cross(normal,side)
    side*=r.uniform(.003,.009,(n,1))
    length=r.uniform(.016,.077,(n,1))
    if head:
        # Keep the muzzle smooth, with longer, swept cheek fur below the ears.
        length*=np.clip((.925-pos[:,2:3])*1.78,.028,1.)
        length*=1+.56*np.exp(-((b[:,None]+.34)/.25)**2)
    foot=pos-normal*.0031
    tip=pos+(normal+comb*.78)*length
    root=np.stack([foot-side,foot+side,tip],axis=1)
    norms=np.stack([normal-.16*comb,normal+.12*comb,normal],axis=1)
    return np.concatenate((root,norms),axis=2).astype('f'),np.arange(3*n,dtype='i')

def web():
    # Refine the continuous wing patch along both parameter directions.
    def samples(steps):
        a=np.array([0.,1/3,2/3,1.])
        for _ in range(steps):a=np.sort(np.r_[a,(a[1:]+a[:-1])*.5])
        return a
    u,v=np.meshgrid(samples(4),samples(3))
    fold=np.sin(3*pi*u)**2
    upper=.09+.69*np.sin(u*pi*.81)+.092*u
    lower=.017+.31*u+.086*fold
    p=np.stack([.045+1.012*u,(1-v)*lower+v*upper,-.02-.28*u+.123*fold*np.sin(pi*v)],-1)
    dv,du=np.gradient(p,axis=(0,1))
    normal=np.cross(du,dv)
    normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),.00001)
    w=p.shape[1]
    idx=(np.arange(p.shape[0]-1)[:,None]*w+np.arange(w-1)).reshape(-1,1)+np.array([0,1,w,w,1,w+1])
    return np.dstack([p,normal]).astype('f'),idx.astype('i')

def fracture_cells():
    # Clip a hexagon against the perpendicular bisectors of the seed pairs.
    r=np.random.default_rng(71)
    sites=[np.zeros(2)]
    for radius,count in ((.24,6),(.58,10),(.91,15)):
        for j in range(count):
            a=(j+r.uniform(-.19,.19))*2*pi/count
            sites.append(V(cos(a),sin(a))*radius)
    cells=[]
    for i,c in enumerate(sites):
        p=[V(cos(a*pi/3),sin(a*pi/3)) for a in range(6)]
        for j,q in enumerate(sites):
            if i==j:continue
            d=q-c;m=(q+c)*.5;new=[]
            for a,b in zip(p,p[1:]+p[:1]):
                x,y=(a-m)@d,(b-m)@d
                if x<=0:new.append(a)
                if (x>0)!=(y>0):new.append(a+x/(x-y)*(b-a))
            p=new
        assert len(p)>=3
        ctr=np.mean(p,axis=0)
        def pt(w,z):return V(z,*(w-ctr))
        verts=[]
        for a,b in zip(p,p[1:]+p[:1]):
            for side in [-1,1]:
                tri=[pt(ctr,side*.096),pt(a,side*.041),pt(b,side*.041)]
                n=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))*side
                verts.extend([(*p0,*n) for p0 in tri])
            a0,b0,a1,b1=pt(a,.041),pt(b,.041),pt(a,-.041),pt(b,-.041)
            n=unit(np.cross(a0-a1,b0-a0))
            verts.extend([(*w,*n) for w in (a0,b0,a1,b0,b1,a1)])
        cells.append((V(0,*ctr),np.array(verts,'f')))
    return cells
PANELS=fracture_cells()

def geometry(shape):
    if shape in ('mink','down'):return lathe_fur(shape=='mink')
    if shape=='sail':return web()
    if shape.startswith('cell_'):
        v=PANELS[int(shape[5:])][1]
        return v,np.arange(len(v),dtype='i')
    n,m={'bud':(32,24),'head':(96,64),'orb':(32,20),'gem':(14,10),'bead':(10,7),'fine':(54,40),'star':(110,28),'leaf':(16,12),'thorn':(20,9),'stone':(12,8),'shard':(6,3),'crown':(192,16),'water':(368,256),'petal':(26,18),'log':(17,5)}[shape]
    u,v=np.meshgrid(np.arange(n+1)/n,np.arange(m+1)/m)
    a=2*pi*u;b=pi*(v-.5);sn=np.sin;cs=np.cos
    x,y,z=cs(a)*cs(b),sn(b),sn(a)*cs(b)
    if shape=='head':
        x*=1+.137*np.exp(-((y+.32)/.435)**2)
        z*=1+.062*np.exp(-((y+.22)/.45)**2)
    if shape=='bud':
        # Rounded, slightly recurved horn. A broad base blends into the forehead.
        x*=1-.32*y
        z=z*(1-.32*y)-.51*y*y
    if shape=='water':x,y,z=2*u-1,v*0,2*v-1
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
    if shape not in ('thorn','shard','log','water','crown'):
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
        self.parts={};self.sparks=[];self.ripples=[];self.actors=[];self.paws={};self.gaze=[(0.,0.,1.),(0.,0.,1.)]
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
out vec3 P,N,C,q;
flat out int k;
uniform mat4 vp;
uniform float t;
uniform sampler2D field;
uniform vec3 furBend;
uniform vec4 waves[4];
void main(){
    mat3 m=mat3(col0,col1,col2);
    k=int(tint.w+.5);
    q=point;
    P=m*q+origin;
    N=normalize(transpose(inverse(m))*(normal+vec3(.0000001)));
    if(k==5)P.x+=.056*sin(origin.x*2.+origin.z+t*1.8)*(.5+q.y*.5);
    C=tint.rgb;
    if(k==12){
        vec2 here=(P.xz-vec2(16.45,0.))/6.4+.5;
        P.y+=textureLod(field,here,0.).r*.58;
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            float d=length(P.xz-w.xy)-w.z*2.8;
            P.y+=.074*w.w*exp(-4.*d*d-1.5*w.z)*sin(12.*d);
        }
    }
    if(k==20||k==21){
        float tip=step(1.5,mod(float(gl_VertexID),3.));
        float mask=k==20?1.-smoothstep(.55,.91,point.z):1.;
        vec3 wind=furBend+vec3(.004*sin(t*6.+point.y*14.),.003*cos(4.*t+point.x*8.),-.003);
        P+=mask*tip*(wind-.8*N*dot(wind,N));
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
in vec3 P,N,C,q;
flat in int k;
uniform mat4 lightspace;
uniform vec3 eye,sun,magic,red,ice,aim0,aim1,source0,source1;
uniform vec4 waves[4];
uniform float t,shock,flare,blue;
uniform int passid;
uniform vec2 resolution;
uniform sampler2D shadowTex,mirrorTex,field;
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
void main(){
    if((k==24||k==26)&&t>16.18&&t<17.706){
        float phi=-.669+.074*sin(7.*t);
        vec3 axis=vec3(cos(phi),0.,-sin(phi));
        if(dot(P-ice-vec3(.087,0.,0.),axis)>-.069)discard;
    }
    if(passid==0){pixel=vec4(0);return;}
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
    if(k==13||k==19){
        // Staggered rounded scales projected on the local sphere.
        vec2 tile=vec2(atan(q.z,q.x)*5.4,q.y*6.6);
        tile.x+=mod(floor(tile.y),2.)*.5;
        vec2 cell=fract(tile)-.5;
        float edge=cell.y+.18-.31*cell.x*cell.x*5.;
        float mask=k==13?smoothstep(.53,.82,abs(q.x)+max(q.y*.96,0.)*.95+max(-q.z,0.)):1.;
        float rib=exp(-110.*edge*edge);
        a=mix(a,a*vec3(1.,.78,.7)+vec3(.10,.092,.021)*rib+vec3(.017,.031,.014)*cell.y,mask);
    }
    if(k==14||k==20||k==21){
        float fibre=noise(vec2(atan(q.z,q.x)*151.+q.y*18.,q.y*56.));
        a*=.925+fibre*.127;
    }
    if(k==13||k==14||k==20){
        vec2 face=vec2(abs(q.x),q.y);
        if(k==14||k==20)a=mix(a,vec3(.565,.632,.746),.766*(1.-smoothstep(.79,1.03,length((face-vec2(.49,.045)-vec2(0.,.29*(face.x-.49)))*vec2(2.37,3.01))))*smoothstep(0.,.3,q.z));
        float blush=length((face-vec2(.607,-.454))*vec2(3.65,5.54));
        a=mix(a,k==13?vec3(1.,.39,.236):vec3(1.,.417,.506),.85*(1.-smoothstep(.03,1.,blush))*smoothstep(.11,.36,q.z));
    }
    if(k==1||k==2)a*=.98+.045*fleck+.05*q.y;
    vec3 h=a*(vec3(.46,.51,.67)+.115*n.y+vec3(.72,.58,.34)*sh*dif);
    h+=vec3(1.,.53,.24)*pow(f,2.6)*(.16+.74*sh*dif);
    if(k==1||k==2||k==13||k==14||k==19||k==20||k==21){
        h+=vec3(1.,.87,.72)*(.05*pow(spec,17.)+.22*pow(f,3.5));
        h+=vec3(.09,.022,.016)*max(-n.y,0.);
        h+=vec3(.15,.18,.28)*max(n.x*.9+n.y*.24,0.);
    }
    if(k==20||k==21){
        // Forward scattering along the silhouette, attenuated in the shadow map.
        float tr=pow(1.-abs(dot(n,v)),2.28)*(.22+.78*sh);
        h+=tr*vec3(.39,.225,.148)*(.45+.55*max(0.,dot(-l,v)));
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
    if(k>=100){
        float openEye=float(k-100)*.01;
        float lidCurve=(1.-openEye)*(.16-.51*q.x*q.x);
        if(abs(q.y-lidCurve)>openEye)discard;
    }
    if(k>=100){
        vec3 gaze=C.b>C.r?aim1:aim0;
        vec2 xy=q.xy-gaze.xy;
        float r=length(xy*vec2(.98,1.));
        float iris=(1.-smoothstep(.78,.97,r))*smoothstep(.555*gaze.z,.634*gaze.z,r);
        float spokes=sin(atan(xy.y,xy.x)*33.+r*6.)*sin(atan(xy.y,xy.x)*11.);
        h=vec3(.066,.033,.095)+iris*C*(.61-.47*q.y+.115*spokes);
        h+=vec3(.46,.39,.22)*iris*pow(max(0.,-xy.y),3.);
        h+=vec3(.27,.36,.43)*smoothstep(.84,1.10,r)*smoothstep(-.01,.47,abs(q.x));
        h+=vec3(.19,.245,.33)*smoothstep(.22,.88,q.y);
        h+=vec3(.95,1.,1.04)*(1.-smoothstep(.192,.226,length(q.xy-vec2(-.29,.385))));
        h+=vec3(.86,.98,1.)*(1.-smoothstep(.058,.088,length(q.xy-vec2(-.03,.57))));
        h+=vec3(.67,.82,.95)*(1.-smoothstep(.108,.128,length(q.xy-vec2(.41,-.418))));
        vec2 tw=abs(q.xy-vec2(-.35,-.55));
        h+=vec3(1.,.92,.64)*(1.-smoothstep(.066,.11,tw.x+tw.y*.64));
        h+=C*.37*smoothstep(.43,.84,-q.y)*(1.-smoothstep(.73,1.01,r));
        h+=vec3(.08,.035,.02)*pow(f,2.);
    }
    if(k==11)h=C;
    if(k==12){
        vec2 u=P.xz;
        float dist=length(u-magic.xz);
        float rip=cos(15.*dist-8.*t)*exp(-1.04*dist)*.37;
        vec3 wave=texture(field,(u-vec2(16.45,0.))/6.4+.5).rgb;
        vec2 tilt=-wave.gb*.74;
        float crest=0.;
        for(int i=0;i<4;i++){
            vec4 w=waves[i];
            vec2 delta=u-w.xy;
            float a=length(delta)-w.z*2.8;
            float env=exp(-4.6*a*a-1.9*w.z)*w.w;
            tilt+=delta/(length(delta)+.0001)*env*cos(11.*a);
            crest+=env*smoothstep(.50,.97,sin(16.*a));
        }
        float splash=max(0.,t-20.48);
        float ring=exp(-2.*pow(dist-splash*2.7,2.))*cos(22.*(dist-splash*2.7))*smoothstep(20.48,20.59,t);
        vec2 surf=vec2(noise(u*vec2(1.6,10.)+t*.62),noise(u*vec2(2.,7.)-t*.6))-.5;
        vec2 uv=gl_FragCoord.xy/resolution;
        uv.y=1.-uv.y;
        uv+=.026*tilt+surf*vec2(.023,.052)+vec2(0.,.011)*(rip+ring*2.);
        vec3 refl=texture(mirrorTex,clamp(uv,.001,.999)).rgb;
        vec3 dir=refract(-v,normalize(vec3(tilt.x*.27+surf.x*.12,1.,tilt.y*.27+surf.y*.12)),.75);
        vec2 bed=u+dir.xz*1.27/(-dir.y+.001);
        float caustic=pow(max(0.,1.-abs(noise(bed*3.2+surf*.17+t*.14)-.49)*8.),2.);
        vec3 floorCol=vec3(.052,.32,.368)*(.63+.33*sh+.31*noise(bed))+.067*caustic;
        h=mix(floorCol,refl,.384+.52*pow(f,2.5))+.215*vec3(.57,.94,1.)*crest+.23*vec3(.51,.94,.99)*max(0.,wave.r*4.);
        h+=vec3(.08,.23,.24)*max(0.,ring+.32*rip);
        h+=vec3(1.2,.91,.58)*smoothstep(.355,.5,surf.x)*smoothstep(.1,.37,surf.y);
        h+=vec3(.27,.66,.76)*pow(1.-min(1.,abs(dist-1.48-.15*sin(t))*10.),2.)*.25;
        n=vec3(0.,1.,0.);
    }
    if(k<100&&k!=11&&k!=15&&k!=9&&k!=7&&k!=18&&k!=24&&k!=25){
        h+=vec3(1.,.51,.13)*flare*fall(magic)*(.15+.45*max(0.,dot(n,normalize(magic-P))));
        h+=vec3(1.,.19,.034)*blue*fall(red)*(.24+.68*max(0.,dot(n,normalize(red-P))));
        h+=vec3(.07,.59,.96)*blue*fall(ice)*.58;
    }
    if(k==6||k==12||k==9||k==18||k==5){
        vec2 d1=(P-source0).xz,d2=(P-source1).xz;
        h*=1.-.44*exp(-dot(d1,d1)*3.6-1.53*max(0.,source0.y-P.y-.4))-.39*exp(-dot(d2,d2)*3.65-1.53*max(0.,source1.y-P.y-.4));
    }
    vec3 mist=mix(vec3(.19,.418,.47),vec3(.93,.754,.506),smoothstep(-.52,-.04,-v.y)*.62+.16);
    float fog=1.-exp(-.00196*pow(max(d-3.0,0.),2.));
    h=mix(h,mist,fog);
    h+=vec3(1,.72,.44)*.22*smoothstep(.1,.85,sin(P.x*1.43+P.y*.94+P.z*.64))*fog;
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
    if(meta.x>3.5){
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
    pixel=vec4(c.rgb*c.a*a,1.);
}
""".replace("smoothstep(1.,.8,r)","(1.-smoothstep(.8,1.,r))")
QUAD="""#version 330
out vec2 st;
void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,0,1);}
"""
POST="""#version 330
uniform sampler2D img,dep,sunDepth;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time;
in vec2 st;
out vec4 outp;
void main(){
    float z=texture(dep,st).x;
    float d=.07/(1.-z*.999);
    float blur=clamp(abs(1.-focal/d)*aperture-.42,0.,4.);
    vec3 r=textureLod(img,st,blur).rgb;
    vec3 b=textureLod(img,st,3.).rgb*.58+textureLod(img,st,5.).rgb*.42;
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
    r+=vec3(1.,.731,.403)*beam*.00154*farD;
    r=mix(r,vec3(dot(r,vec3(.299,.587,.114))),-.081);
    r*=1.018-.45*dot(st-.5,st-.5);
    r+=.004*(fract(sin(dot(gl_FragCoord.xy,vec2(12.3145,78.233)))*4337.)-.5);
    r=mix(r,vec3(1.,.937,.86),flash);
    outp=vec4(r,1.);
}
"""


class Render:
    def __init__(self,width):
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
        self.dummy=g.texture((2,2),4)
        self.sbuf=g.buffer(reserve=15*4*5400,dynamic=True)
        self.ss=g.vertex_array(self.particles,[(self.sbuf,"4f 4f 3f 4f","ps","tint","meta","motion")])
        self.field=g.texture((wavefield.N,wavefield.N),3,dtype='f2')
        self.field.repeat_x=self.field.repeat_y=False
        self.field.filter=(gl.LINEAR,gl.LINEAR)
        self.field_zero=bytes(wavefield.N*wavefield.N*6)
        self.mix['field']=3
        self.mix['shadowTex']=0;self.mix['mirrorTex']=1;self.mix['resolution']=self.size
        self.post['img']=0;self.post['dep']=1
        self.env=grove()
        self.upload(self.env,'bg')
    def upload(self,items,batch):
        for name,part in items.parts.items():
            key=batch+name
            if key not in self.grid:
                v,idx=geometry(name);g=self.ctx
                ib=g.buffer(reserve=4*16*max(128 if name.startswith("cell_") else 3000,len(part)),dynamic=True)
                vao=g.vertex_array(self.mix,[(g.buffer(v),'3f 3f','point','normal'),(ib,'3f 3f 3f 3f 4f /i','col0','col1','col2','origin','tint')],g.buffer(idx))
                self.grid[key]=ib,vao
            ib,vao=self.grid[key];ib.write(np.asarray(part,dtype='f'))
    def frame(self,t,effects=True,measure=False):
        scene,eye,at,lens,bank,focus,ap=animate(t)
        self.upload(scene,'fg')
        g=self.ctx;m=self.mix
        surface=wavefield.sample(t)
        self.field.write(surface if surface is not None else self.field_zero)
        self.field.use(3)
        m['furBend']=wavefield.bend(t)
        g.enable_only(gl.DEPTH_TEST)
        self.dummy.use(0);self.dummy.use(1)
        sun=V(-.58,1.,-.54)
        view=cam(eye,at,lens,bank)
        target=V(at[0],.55,at[2])
        light=cam(target+12*unit(sun),target,0,ortho=6.2)
        m['lightspace'].write(light.T.copy())
        m['sun']=tuple(sun);m['magic']=tuple(scene.star);m['flare']=scene.glow
        m['blue']=scene.flashlight;m['red']=tuple(scene.flame);m['ice']=tuple(scene.ice);m['t']=t
        for i in range(2):
            m['aim'+str(i)]=tuple(scene.gaze[i])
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
            for batch,collection in [('fg',scene),('bg',self.env)]:
                for name,parts in collection.parts.items():
                    if name=='water' and j!=2:continue
                    self.grid[batch+name][1].render(instances=len(parts))
        count=0
        if effects and scene.sparks:
            g.enable(gl.BLEND);g.blend_func=gl.ONE,gl.ONE;self.aa.depth_mask=False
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
        self.post['flash']=scene.flash
        self.quad.render(vertices=3)
        data=self.output.read(components=3,alignment=1)
        err=g.error
        if err!='GL_NO_ERROR':raise RuntimeError(err)
        return data,count

def grove():
    s=Scene()
    r=np.random.default_rng(56);u=r.uniform
    s.geom('water',V(8,0,0),V(29,1,22),'34647a',12)
    # Dense, parallaxed islands of cedar, willow, ferns and warm lantern fungi
    for i in range(98):
        x=u(-22,34);z=u(-25,-5) if i<86 else u(8,17)
        y=u(-.48,-.20);w=u(1.65,4.35)
        s.geom('stone',V(x,y,z),(w,1.18,w*.63),r.choice(['2a4148','364957','455663','355363']),6,Y(x))
        s.geom('stone',V(x,y+.24,z),(w*.99,1.04,w*.59),r.choice(['2c796a','429a77','579768']),6,Y(x))
        tree=Rig(s,V(x,.2,z),Z(u(-.23,.24))@Y(x))
        scale=u(.17,.8);h=u(5,13)
        tree.add((0,h*.48,0),(scale,h*.6,scale),r.choice(['352743','2a293d','533346','473549']),4,m='log')
        for a in range(3):
            limb=tree.joint((0,u(1.9,4.1),0),Y(2.09*a)@Z(u(.55,1.08)))
            limb.add((0,1.55,0),(scale*.5,1.95,scale*.44),'433348',4,m='log')
            for j in range(3):
                limb.add((u(-.9,.9),u(1.8,4.4),u(-1.2,1.2)),(1.35,u(.91,1.65),1.6),r.choice(['1d5054','116065','317667','508353','50856b','5a9966','255466']),6,X(x),m='stone')
    for x in np.arange(-7,25,1.35):
        for z in [-4.8,5.85]:
            if z>0:continue
            x1=x+u(-.32,.33);z+=u(-.57,.57)
            stone=Rig(s,V(x1,-.28,z),Y(x))
            w=u(.7,1.7)
            stone.add(O,(w,.88,w*.7),'38435c',6,m='stone')
            stone.add((0,.24,0),(w*.97,.75,w*.664),'56845a',6,m='stone')
            for i in range(14):
                sprig=stone.joint((u(-.6,.6),.54,u(-.4,.4)),Y(i))
                sprig.add((0,.28,0),(.11,u(.32,.82),.15),r.choice(['6bc383','c8d563','94cb6c','49ab88']),5,Z(u(-1.25,1.25)),m='leaf')
            for i in range(4):
                root=stone.joint((u(-.57,.57),.48,u(-.3,.6)),Z(u(-.28,.28)))
                f=u(.26,.62)
                root.add((0,f/2,0),(.042,f*.65,.042),'fbe4ad',1,m='bead')
                root.add((0,f,0),(.18,.13,.18),r.choice(['ff8b43','f14b39','ffb557']),7,m='gem')
    for i in range(126):
        x=u(-6,25);z=u(-4.4,-1.) if i<65 else u(1.55,5.2)
        if abs(x-16.5)<2 and z>0:continue
        a=Rig(s,V(x,.017,z),Y(x*4)@S(u(.4,1.3)))
        a.add(O,(.32,.022,.28),r.choice(['40987a','6aa363','2c7865']),1,m='gem')
        if i%3==0:
            for j in range(7):a.add(Y(.9*j)@V(.075,.059,0),(.095,.041,.053),'f6bdd2',1,Y(.9*j)@Z(.5),m='bead')
            a.add((0,.105,0),.044,'ffb936',7,m='bead')
    stump=Rig(s,V(0,0,0))
    stump.add((0,.04,0),(1.69,.49,1.26),'664052',4,m='log')
    stump.add((0,.52,0),(1.48,.115,1.08),'7cb856',6)
    for j in range(65):
        root=stump.joint((1.32*sin(j*1.6),.52,.89*cos(j*1.6)),Y(j))
        root.add((0,.05,0),(.125,u(.11,.27),.14),r.choice(['84ca53','d2d449','34a880']),5,Z(u(-1.4,1.4)),m='leaf')
        if j%2==0:
            for i in range(5):root.add(Y(i*1.256)@V(.06,.14,0),(.071,.041,.036),'fff3dc',1,Y(i*1.256),m='bead')
            root.add((0,.167,0),.04,'ffbe1a',7,m='bead')
    garden.scenery(s,Rig,V,X,Y,Z,S)
    return s


def pet(g,red,t,center,turn=0,roll=0,pitch=0,look=0,nod=0,reach=0,blink=0,roar=0,run=0,happy=0,scale=1,squash=0.,aim=(0.,0.),startle=0.,twitch=0.,gait=None):
    # Root is the belly of each creature. A separate skull pivot carries both eyes.
    g.actors.append(center)
    g.gaze[0 if red else 1]=(aim[0],aim[1],1.-.32*startle+.084*happy)
    stretch=1.+squash
    rig=Rig(g,center,Y(turn)@Z(roll)@X(pitch)@S(scale)@S(1/sqrt(stretch),stretch,1/sqrt(stretch)))
    col='ee3933' if red else 'f9eee4';belly='ffbe6c' if red else 'fff7e8'
    shade='9c1830' if red else '92c6d8';pink='ff8480' if red else 'ffafb2'
    trim='ffd577' if red else '43cce9'
    beat=sin(t*10+1.5+.42*sin(t*4.6));stride=sin(t*13.8+.5) if gait is None else gait
    if not red:
        rig.add((0,.075,-.32),(.345,.344,.741),col,1,X(.24))
        rig.add((0,.075,-.32),(.345,.344,.741),col,21,X(.24),'down')
        rig.add((0,.04,-.08),(.35,.465,.529),col,21,m='down')
    rig.add((0,.04,-.08),(.432 if red else .35,.465,.529),col,19 if red else 1,m='fine')
    rig.add((0,.005,.125),(.37 if red else .302,.39,.397),belly,16 if red else 1)

    tuck=window(t,7.55,7.865,10.35,10.97) if not red else 0.
    tail=rig.joint((0,.005,-(.415 if red else .695)),Y(-.933*tuck))
    pts=[V(0,0,0)]
    for j in range(1,13):
        f=j/12
        lag=sin(5.5*t-3.67*f)
        lagY=sin(t*8.-4*f)
        pts.append(V((.29*f*lag+.42*f*f)*(1 if red else -1),.26*f*f+.16*lagY*f+(.19*run*stride+.20*twitch)*f*f,-(1.07+run*.17)*f))
    tail.chain(pts,[.172-.132*j/12 if red else .135+.045*sin(j*.36)-.04*j/12 for j in range(13)],col)
    if red:
        for j in [1,3,5,7,9]:
            tail.add(pts[j]+V(0,.112-.006*j,0),(.069,.11,.07),'ff9d3f',1,X(-.49),m='thorn')
        tail.add(pts[-1],(.142,.2,.12),'ff7826',7,X(-.69),m='petal')
        g.spark(tail.world(pts[-1]),.48,'ff5816',.63)
    else:
        for j in (3,7,10):
            tail.add(pts[j],(.18,.18,.22),col,21,X(.21),'down')
        g.tail_tip=tail.world(pts[-1])
        tail.add(pts[-1],(.118,.114,.23),'afe3f8',1,X(.34))
    for s in (-1,1):
        rear=rig.joint((s*.25,-.155,-(.31 if red else .59)),X(.12-run*stride*.69))
        rear.add((s*.035,-.045,0),(.183,.209,.195),col)
        rear.add((s*.039,-.22,.084),(.143,.121,.20),shade if red else col)
        snag=window(t,7.1,7.43,7.67,7.93) if not red and s<0 else 0.
        angle=-.12-1.28*reach+run*stride*.71+.075*s*sin(5*t)
        if happy>0:
            inside=s==(1 if red else -1)
            angle-=happy*((.51 if inside else .18)+.18*sin(13*t+s))
        base=rig.joint((s*.291,.21,.135),X(blend(angle,-.806,snag))@Z(s*(.29+.13*reach)))
        g.paws[(red,s)]=base.world((0,-.269,.199))
        base.add((0,-.134,.057),(.114,.205,.123),col,1,X(-.32))
        base.add((0,-.276,.132),(.126,.116,.142),col)
        for j in [-1,0,1]:base.add((.064*j,-.313,.235-.017*abs(j)),(.032,.036,.058),belly if red else pink,m='bead')
        if red:
            # Bone traces the continuous leading edge. Three ribs tension the membrane.
            wing=rig.joint((s*.261,.244,-.238),Z(s*(.054+beat*(.244+run*.47)))@Y(-s*.15)@S(s,1.,1.))
            wing.add(O,1.,'fc5c30',22,m='sail')
            def edge(u):
                return V(.045+1.012*u,.09+.69*sin(u*pi*.81)+.092*u,-.02-.28*u)
            for j in range(12):
                wing.span(edge(j/12),edge((j+1)/12),.042-.0012*j,'bf2333',19,'gem',1.27)
            for j in (1,2,3):
                u=j/3
                tip=V(.045+1.012*u,.017+.31*u,-.02-.28*u)
                wing.span(edge(u),tip,.021,'c22c38',19)
                wing.add(tip,(.032,.065,.031),'ffd897',23,Z(-2.82),m='thorn')
            wing.add(edge(.66),(.049,.105,.041),'ffda92',23,Z(-.37),m='thorn')
    rig.add((0,.33,.128),(.4,.080,.401),'c32232' if red else '047d99')
    rig.add((0,.276,.524),(.104,.116,.066),'f2ac4b',3)
    rig.add((0,.28,.59),(.078,.078,.026),'ff6833' if red else '1498e5',7,Z(.11*sin(6*t)),m='star')
    if not red:
        for j in [0,1]:
            rig.add((-.32+j*.16,.32+.083*j,-.61),(.132,.625,.078),'008eb8' if j else '25c6d7',1,X(1.49+.21*sin(t*10+j))@Z(.21),m='petal')
    pout=window(t,7.31,7.56,7.76,8.06) if red else 0.
    proud=window(t,6.15,6.43,6.91,7.20) if not red else 0.
    wink=window(t,6.43,6.55,6.72,6.94) if not red else 0.
    giggle=happy*(.5+.5*sin(14.*t+(.1 if red else 1.78)))
    grin=max(happy,proud,0.52*window(t,3.43,3.96,5.05,5.44) if red else 0.)
    tilt=.066*sin(t*3.6)+.09*twitch-.125*proud+.12*pout+(.052 if red else -.047)*giggle
    skull=rig.joint((0,.757+.023*sin(t*4)+.022*startle+.037*giggle,.217),
                    Y(look+.125*proud)@X(nod-.045*grin-.063*giggle)@Z(tilt)@
                    S(1.042*stretch**.28,1.04*stretch**(-.61),1.04*stretch**.28))
    skull.add((0,0,0),(.575,.505,.51),col,13 if red else 14,m='head')
    if not red:skull.add((0,0,0),(.575,.505,.51),col,20,m='mink')
    for s in [-1,1]:
        flick=.23*twitch*sin(t*31+s)+.39*startle+.16*proud*s-.15*happy+.135*giggle
        if red:
            ear=skull.joint((s*.513,.12,-.07),Z(-s*(.97+.12*beat-flick)))
            ear.add((0,.114,0),(.148,.222,.078),'d62228',1,m='orb')
            ear.add((0,.118,.04),(.104,.16,.056),'ff9574',1,m='orb')
            horn=skull.joint((s*.312,.35,-.085),Z(-s*.391)@X(-.25))
            horn.add((0,.133,0),(.104,.182,.104),'ffdf9e',23,m='bud')
            horn.add((0,.048,0),(.129,.043,.131),'b32a32',19)
            horn.add((0,.086,0),(.114,.035,.114),'ffb72d',23)
            horn.add((0,.135,0),(.108,.014,.107),'ffe4a1',3)
            for j in range(3):skull.add((s*(.51+.014*j),.098-j*.10,.174-.035*j),(.045,.053,.078),'ff8941',1,Y(s*.64),m='gem')
        else:
            ear=skull.joint((s*.419,.36,-.048),Z(-s*(.63+.16*beat-flick)))
            ear.add((0,.075,0),(.216,.207,.112),col)
            ear.add((0,.085,.060),(.157,.144,.066),pink)

        # Wrap the eyes around the head. Fixed glints are drawn in eye coordinates.
        face=skull.joint((s*.258,-.049,.474),Y(s*.445)@Z(-s*.035)@S(1.122,1.092,1.))
        lid=max(blink,wink if s>0 else 0.)
        openeye=max(.001,1-lid)
        if lid<=.72:
            face.add((0,.006,0),(.124,.144,.034),'311e33',100+round(openeye*100),m='fine')
            face.add((0,-.005,.011),(.114,.133,.032),'ffc341' if red else '1ee3fa',100+round(openeye*100),m='fine')
        if lid>.72:
            for j in range(12):
                x=j/12-.5;y=(j+1)/12-.5
                face.span((x*.237,.036-.21*x*x,.054),(y*.237,.036-.21*y*y,.054),.011+.004*cos(pi*x),'372135',11,m='orb',l=1.72)

        if red:face.add((0,.188+.04*startle,-.045),(.083,.023,.031),'832134',1,Z(s*(.053+.42*roar-.42*startle-.22*grin)))
        else:face.add((0, .18+.034*startle+.031*wink*s,-.034),(.067,.017,.019),'7895aa',1,Z(s*(.27*roar-.31*twitch)))
        for j in range(3):
            face.add((s*(.006+.046*j),-.151-.021*(j%2),-.024),(.012,.012,.011),'fff0b8',11,m='bead')
    if red:
        for j in range(3):
            skull.add((0,.476-j*.058,.086-j*.203),(.106,.141-.012*j,.087),'fa811d',1,X(-.55),m='petal')
        skull.add((0,.262,.442),(.042,.074,.021),'ffbb39',3,X(-.487),m='shard')
    else:
        for j in range(3):
            skull.add((-.115+j*.078,.419,.128),(.108,.127+.047*(j%2),.11),col,1,Z(-.69),m='leaf')
    jaw=skull.joint((0,-.202,.446))
    roar=min(1.,roar+.15*grin+.21*giggle)
    jaw.add((0,-.04-.057*roar,.053),(.184,.085+.049*roar,.108),belly)
    jaw.add((0,-.043-.028*roar,.121),(.089+.035*grin-.034*pout,.023+.077*roar,.049),'532037',11)
    jaw.add((0,-.06-.064*roar,.141),(.061,.01+.038*roar,.026),'ff7781',11)
    for s in (-1,1):
        jaw.add((s*.077,.026,.063),(.124+.026*pout,.079+.008*grin,.106),belly)
        if red:jaw.add((s*.101,-.045,.141),(.023,.034,.024),'fff1c7',1,Z(pi),m='thorn')
        if grin>.01:
            for j in range(4):
                def lip(u):
                    return (s*(.019+.107*u),-.038+.039*u*u*grin,.164-.007*u*u)
                jaw.span(lip(j/4),lip((j+1)/4),.007*grin,'602236',11,'bead',1.34)
    if not red:
        jaw.add((0,.064,.177),(.057,.041,.041),'683349')
        jaw.add((-.009,.081,.213),(.019,.009,.007),'f7d6d6',11,m='bead')
        for s in [-1,1]:
            for j in [-1,1]:
                jaw.span((s*.14,-.003,.136),(s*.393,-.027+j*.039,.123),.0026,'d1b3ae',1,'gem')
    else:
        for s in (-1,1):jaw.add((s*.083,.051,.157),(.029,.026,.014),'7e2731')
    return jaw.world((0,-.074,.179))

def fruit(g,pos,t,r=.313,rot=0,spin=0):
    a=Rig(g,pos,Y(rot+.18*sin(t*2))@Z(spin+.13*sin(t*3))@S(r))
    a.add(O,1.0,'ffb512',15,m='star')
    a.add((0,.94,0),(.093,.23,.096),'a26426',1,Z(-.3),m='gem')
    for s in [-1,1]:
        a.add((s*.31,1.12,.058),(.182,.367,.186),'69da57' if s>0 else '1ea877',1,Z(-s*1.22),m='leaf')
    a.add((-.233,.18,.386),(.095,.121,.063),'fffad4',11)
    a.add((-.10,.27,.407),.038,'fffce7',11,m='bead')
    g.spark(pos,r*2.85,'ff941b',.39)
    g.spark(a.world((.52,.224,.37)),.29*r,'ffffbb',.85,1,t)


def arc(g,o,r,tone,amt,tilt=0,w=.04):
    for i in range(56):
        a=2*pi*(i/56)
        p=o+V(r*cos(a),r*sin(a)*sin(tilt),r*sin(a)*cos(tilt))
        g.spark(p,w,tone,amt,3,-sin(tilt)*cos(a),max(1.,r*.136/w))

def lily(g,base,t):
    f=smooth(21.,23.9,t)
    # Three nested whorls open from the outside in. The tip lags the root.
    for row in range(3):
        b=smooth(21.12+row*.37,23.62+row*.29,t)
        for i in range(14-row*3):
            a=2*pi*i/(14-row*3)+row*.785+.09*sin(t*1.4)
            axis=Y(a)@X((1.49-.39*row)*b+.06*sin(t*2+a))
            length=(1.-.15*row)*(.18+.82*f)*(1.-.32*row*smooth(24.36,27.84,t))
            stem=base+V(0,-.35*(1-f)+.20*row*f+.091+.056*sin(t*2+i*.4),0)
            tint=['e05280','fa92ac','ffc7ac'][row]
            root=Rig(g,stem,axis)
            root.add((0,length,0),(.439*length,length,.49*length),tint,9,m='petal')
            root.add((0,length*.93,-length*.046),(.036*length,length*.96,.31*length),'ffdc9a',9,m='petal')
            tip=root.world((0,1.94*length,0))
            if f>.13:g.spark(tip,.24,'ffa271',.54*f)
    g.geom('orb',base+V(0,.24*f,0),V(.72,.244,.72)*max(.01,f),'ffb526',7)
    for j in range(24):
        a=j*2.4
        p=base+V(.5*sin(a),.54+.17*sin(3*a+2*t),.5*cos(a))*f
        g.geom('bead',p,V(.055,.09,.055)*max(.01,f),'ffd547',7)
        g.spark(p,.24,'ffbe2c',.24)
    g.spark(base+V(0,.58,0),1.69,'ff9c52',.31*f)

def flying_spray(g,point,age,amplitude,seed,large=False):
    """Spawn positions and initial velocities only. PV integrates drag and gravity."""
    if age<0 or age>1.7:return
    g.ripple(point,age,amplitude)
    n=112 if large else 43
    for j in range(n):
        delay=.13*((j*.4183)%1)
        h=age-delay
        if not 0<h<1.32:continue
        a=j*2.4+seed
        s=.61+.39*sin(j*7.91+.13*seed)
        speed=amplitude*(1.2+1.72*s)
        v=V(cos(a)*speed-(0. if large else 1.41),amplitude*(1.7+2.64*(1-s)),sin(a)*speed)
        p=point+V(.09*cos(a),.005,.083*sin(a))
        g.launch(p,v,h,(.012+.017*s)*min(1.33,amplitude),'94deff',.598,4)
    if large and .005<age<.66:
        lift=age*(4.68-7.81*age)
        if lift>.002:
            d=.126+age*1.31
            g.geom('crown',point,V(d,lift*amplitude*.87,d),'60cae7',27,Y(.27*age))
            for k in range(11):
                a=2*pi*k/11
                for _ in range(3):a=(2*pi*k-.58*sin(5*a))/11
                r=d*(1.326+.105*sin(6*a))
                y=lift*amplitude*.87*(.62+.104*sin(7*a+.7)+.079*cos(3*a))
                q=point+Y(.27*age)@V(r*cos(a),y,r*sin(a))
                width=max(.003,.037*sin(pi*age/.61))
                g.geom('orb',q,V(width,width*1.3,width),'66aabd',25)
                g.spark(q+V(-.011,.017,0),width*.82,'cdfcff',.81,2)
        for j in range(16):
            a=j*2.4
            h=age-.014*(j%6)
            if h<0:continue
            d=.13+h*(.96+.38*sin(j*3.1))
            ht=.066+max(0.,h*((3.57+.98*sin(7.73*j))-7.75*h))
            p=point+V(cos(a)*d,ht*.5,sin(a)*d)
            g.geom('gem',p,V(.024,.51*ht,.024)*max(.021,smooth(.57,.19,h)),'52cce0',25,Y(-a)@Z(-.27))
            g.spark(p+V(0,ht*.5,0),.043,'83ffee',.44,2)

def break_ice(g,t,o):
    # Voronoi faces begin as a rigid disc. Each seam opens when the stress wave passes it.
    if not 16.025<t<19.9:return
    charge=smooth(16.02,16.55,t)
    rot=Y(-.669+.074*sin(7.*t))@X(.073*sin(t*6))
    shatter=max(0.,t-17.706)
    if shatter>0:rot=Y(-.669+.074*sin(7.*17.706))@X(.073*sin(17.706*6))
    stress=smooth(16.66,17.56,t)
    for j,(c,mesh) in enumerate(PANELS):
        d=np.linalg.norm(c)
        delay=d*.21
        k=max(.003,smooth(16.025+delay,16.394+delay,t))
        a=atan2(c[2],c[1])
        split=smooth(16.64+d*.62,16.84+d*.62,t)
        dt=max(0.,shatter-.09*d)
        origin=o+V(.087,0,0)+rot@c*(1.32*k)
        v=V(.37+2.87*sin(j*4.012),1.46+cos(a)*3.24,3.01*sin(a))
        ang=rot@Z(dt*(4.1+j%6))@Y(dt*(j%5-2.82))
        p=origin+v*dt-V(0,4.83*dt**2,0)
        scale=1.32*k*(1.-.073*split)*smooth(1.6,.45,dt)
        if p[1]<-.1 or scale<.01:continue
        g.geom('cell_'+str(j),p,scale,'46bed8' if j%2 else '238bd6',18,ang)
        if dt<.16 and split>0:
            # Trace the actual broken perimeter for this cell.
            for row in mesh[::12]:
                q=p+ang@(row[:3]*scale)
                g.spark(q,.061,'83f9ff',split*.49)
        if dt>0:
            g.spark(p,.13,'5ae2ff',1.45*smooth(1.,0.,dt),1,a+t)
        if p[1]<.29 and dt>0 and v[1]<9.66*dt:
            g.spark(V(p[0],.056,p[2]),.23,'9bf7ff',1.52,3,0,2.3)
    if shatter<.17:
        for j in range(6):
            q=rot@V(0,cos(j*pi/3),sin(j*pi/3));q2=rot@V(0,cos((j+1)*pi/3),sin((j+1)*pi/3))
            for i in range(16):
                p=o+V(.087,0,0)+1.32*charge*blend(q,q2,i/16)
                g.spark(p,.088,'48e9ff',.84*charge*smooth(.17,0.,shatter))
        for j in range(5):
            seed=.75+.13*sin(j*.42)
            start=o+rot@V(-.02,cos(j*1.257),sin(j*1.257))*1.19*charge
            for i in range(14):
                l=i/14
                q=blend(start,o,l)+V(-.084,.04*sin(18*l+j*6),.055*cos(17*l-j))
                if charge>.4:g.spark(q,.05,'7bedff',.64*smooth(16.81+.125*j,16.94+.125*j,t),1,l)
        g.spark(o,1.03,'1cbeff',.26*charge)
        for j in range(42):
            f=(j/42+t*1.77)%1
            g.spark(o+V(1.37*f,.67*sin(f*7.4+t*4),.57*cos(f*7.4+t*4)),.072,'5aceff',.63*charge)
    if 0.<shatter<.86:
        for j in range(99):
            a=j*2.396
            g.launch(o,V((-2.3+4.6*(j*.478%1)),5.7*sin(a)+.45,3.91*cos(a)),shatter,.029,'65dfff',1.6*smooth(.85,.31,shatter),5)

def firestorm(g,t,fire,center):
    if 14.38<t<18.17:
        strength=window(t,14.38,15.29,17.727,18.17)
        g.spark(fire,.68,'ff8019',1.04*strength)
        for j in range(48):
            u=(j*.618+1-t*1.57)%1
            a=2.399*j+5*t
            p=fire+V(.57+.41*cos(a),sin(a),cos(a))*u*.66
            g.spark(p,.105*(1.1-u),'ffb83d',strength*1.9,1,a)
    if 15.263<t<18.16:
        z=smooth(15.263,16.18,t)
        strength=window(t,15.263,15.48,17.726,18.16)
        # A hot core and separate, advected flame tongues with different lifetimes.
        for j in range(39):
            u=j/38
            l=u*z
            axis=blend(fire,center,l)+V(0,.105*sin(pi*l),0)
            k=strength*(.062+.191*l)*(.97+.119*sin(19*u-31*t))
            if k>.003:
                g.geom('bead',axis,V(.12,k*.847,k*.72),'ffb436',26)
                g.spark(axis,k*1.79,'ff4416',.314)
        for j in range(57):
            u=(j*.61803+t*(1.54+.19*sin(j*1.36)))%1.
            a=j*2.39996
            l=u*z
            core=blend(fire,center,l)
            k=strength*(.054+.324*l)*(.72+.22*sin(j*3.71)+.13*cos(j*7.35-u*13.))
            edge=k*(.66+.56*sin(j*1.21))
            p=core+V(0,.105*sin(pi*l)+sin(a)*edge,cos(a)*edge)
            width=k*(.44+.187*cos(j+3.64*u))
            if width<.005:continue
            slope=.155+.51*sin(a)*edge+.382*cos(j*2.84)
            g.geom('gem',p,V(.054+width*2.36,width,width*.88),'ff5213',24,Z(slope))
            g.spark(p,.125+width,'ff5410',.192*strength,3,slope,1.81)
        for j in range(82):
            f=(j*.618+t*2.06)%1.
            a=j*2.4
            p=blend(fire,center,f*z)+V(0,.142*sin(pi*f)+sin(a)*(.12+f*.38),cos(a)*(.1+f*.36))
            g.spark(p,.038,'ff9421',1.5*strength,3,.133+.3*sin(a),2.04)
    if 16.18<t<17.706:
        # Turn the core into thin streams traveling out along the hot face of the ice.
        wave=window(t,16.18,16.56,17.58,17.75)
        wall=Y(-.669+.074*sin(7.*t))
        for j in range(51):
            a=2.4*j+.23*cos(t*5.42+j)
            phase=(j*.411+t*(1.4+.5*sin(j)))%1.
            d=wave*(.178+.66*phase)
            p=center+V(.087,0,0)+wall@V(-.168-.047*sin(phase*pi),d*cos(a),d*sin(a))
            g.spark(p,.08,'ff872b',wave*(1.-phase)*1.53,3,a,1.86)
    break_ice(g,t,center)
    if 17.46<t<20.19:
        dt=max(0.,t-17.70)
        flash=window(t,17.46,17.678,17.726,18.49)
        g.spark(center,.83+dt*3.2,'ffe3a6',2.21*flash)
        g.spark(center,.163,'ffebba',1.86*flash,3,-.076,27.)
        if dt>0.:
            arc(g,center,.23+dt*6.3,'c7feff',1.3*flash,1.4,.095)
            arc(g,center,.22+dt*9.4,'ffac33',1.36*flash,.31,.15)
            for j in range(122):
                a=j*2.396
                v=V(6.44*cos(a),5.71*sin(a)+1.2,2.52*sin(3*a))*(.45+(.787*j)%1)
                g.launch(center,v,dt,.018+.022*(.463*j%1),'ff9e27',1.68*smooth(1.5,.3,dt),5)
                if j%4==0:
                    p=center+v*dt-V(0,4.8*dt*dt,0)
                    if p[1]>.03:
                        g.geom('shard',p,V(.034,.155,.046),'fe7626',24,Y(t*2+j)@Z(a))
        if t>=18.08:
            flying_spray(g,V(center[0],.012,0),t-18.08,1.56,11,True)
            # Blast sweeps a ring of lily petals from the water.
            h=t-18.08
            for j in range(28):
                a=j*2.4
                p=V(center[0]+(1.04+2.54*h)*cos(a),.05+max(0,h*(2.67+sin(3.*j))-3.*h*h),(1.21+2.12*h)*sin(a))
                g.geom('leaf',p,V(.061,.142,.071),'ffc7ae' if j%2 else 'ff92bf',9,Y(a+4*t)@X(7*h+j))

FOOT=(7.86,8.23,8.89,9.36,10.17,10.76,11.38,12.38)
def race_x(t):
    u=min(1.,max(0.,(t-7.86)/5.51))
    return 1.17+17.49*(1.16*u-.16*u*u)
def race_z(t):return .327*cos(t*4.)+.83*window(t,9.38,9.95,10.28,10.67)
def race(g,t,blink):
    u=(t-7.86)/5.51
    x=race_x(t)
    phase=int(np.clip(np.searchsorted(FOOT,t)-1,0,len(FOOT)-2))
    a,b=FOOT[phase],FOOT[phase+1]
    f=min(1,(t-a)/(b-a))
    high=(.74,.98,.566,.48,.92,.783,1.46)[phase]
    arcH=4*f*(1-f)
    slide=smooth(12.24,12.72,t)
    end=smooth(12.42,13.31,t)
    dive=window(t,9.46,10.12,10.24,10.88)
    squat=sum(window(t,q-.06,q+.009,q+.028,q+.121) for q in FOOT[1:])
    duck=window(t,9.66,9.93,10.16,10.42)
    y=.514+high*arcH-.054*squat+.69*smooth(8.23,7.86,t)+.086*slide
    snow=V(x,y,blend(race_z(t),.062,end))
    fake=window(t,8.54,8.93,9.06,9.48)
    behind=2.997-.57*fake-.711*dive+.253*smooth(10.04,10.51,t)+1.22*end
    drag=V(x-behind,1.415+.26*sin(t*5.46)-.33*fake+.68*window(t,9.06,9.42,9.51,9.79)-.91*dive-.17*end,blend(-.75+.28*cos(t*3.1)+1.72*window(t,10.57,11.05,12.37,12.77),0.,end))
    pet(g,True,t,drag,1.234,-.061+.36*dive,.184*cos(5*t)+.434*window(t,9.42,9.88,9.98,10.2)-.37*window(t,10.19,10.47,10.64,10.94),-.083,.11,.72,blink(8.66,10.19,11.36),.54+.29*dive,1.,squash=-.12*window(t,10.09,10.17,10.21,10.47),aim=(.14,-.11),startle=dive,twitch=fake)
    lookback=window(t,8.53,8.94,9.24,9.68)+window(t,10.65,11.11,11.66,12.24)
    pet(g,False,t,snow,1.21-2.29*end,.029-.21*slide+.18*end,
        -.245*sin(2*pi*f)+.083*duck-.15*slide,-.572*lookback,-.14-.248*duck,
        .67-.46*duck,blink(9.12,10.02,12.34),.226+.23*lookback,1.-slide,
        squash=.074*sin(2*pi*f)-.181*squat-.18*duck-.087*slide,
        aim=(.151-.39*lookback,.096),twitch=lookback+.32*duck,gait=cos(2*pi*f))
    g.star=snow+V(1.12-2.13*end,1.32+.19*cos(7*t)+.54*sin(pi*end)+.15*slide,.062-.13*lookback)
    for j in range(53):
        f=(t+j*.618)%1.
        a=2.4*j+f*3.
        for p,c in [(drag,'ff771a'),(snow,'20befe')]:
            g.spark(p+V(-.39-f*2.46,.147*sin(a)+.112,.23*cos(a)),.06*(1-f*.68),c,.74*(1-f),3,.07*sin(a),6.54)
    for j,q in enumerate(FOOT[1:]):
        flying_spray(g,V(race_x(q),.021,race_z(q)),t-q,.79 if j!=6 else 1.04,j)
    flying_spray(g,V(race_x(10.17)-1.53,.03,-.54),t-10.17,1.09,8,True)
    if t>11.3:
        for j in range(23):
            q=11.36+.061*j
            h=t-q
            k=window(h,-.046,.097,.63,1.046)
            if k<.01:continue
            p=V(race_x(q),.031+.071*k,race_z(q))
            g.geom('gem',p,V(.45,.122,.57)*k,'35aeda',18,Y(j))
            for w in (-1,1):
                g.geom('shard',p+V(0,.113,.41*w),V(.096,.273,.108)*k,'2da2da',8,Z(-.81))
                g.spark(p+V(0,.16,.41*w),.153,'87faff',.75,1,t+j)
    if t<9.49:
        at=V(x-1.21,1.48+.22*smooth(9.08,9.45,t),0)
        eye=at+V(1.035-1.06*u,.44+.41*sin(u*5),6.88);lens=36.;bank=.062*sin(u*8)
    elif t<10.64:
        at=V(x-1.07,1.65-.378*dive,.11)
        eye=at+V(-.43,1.24-.83*dive,6.53);lens=35.;bank=-.079*dive
    elif t<12.39:
        at=V(x-.371,1.63+.37*arcH,.11)
        eye=at+V(3.31,.31+.38*cos(t*4),3.91);lens=37.;bank=-.103
    else:
        at=V(x-1.63,1.36,0)
        eye=at+V(-1.01,2.43,6.38);lens=37.;bank=-.122*end
    return eye,at,lens,bank

def animate(t):
    g=Scene()
    garden.cascades(g,t,Rig,V,X,Y,Z,S)
    g.star=V(0,1.54+.11*sin(2.61*t),.08*window(t,3.3,4.1,4.6,5.5))
    g.glow=.49;g.flashlight=0.;g.flash=0.;g.flame=g.ice=O
    bank=0.;focus=1.;ap=4.1;rot=spin=0;radius=.312
    base=V(16.45,0,0);center=base+V(0,1.81,0)
    blink=lambda *when:max(window(t,v-.086,v-.018,v+.023,v+.115) for v in when)
    if t<7.86:
        step=smooth(1.93,3.56,t)
        lean=window(t,3.3,4.29,4.64,5.58)
        take=smooth(7.2,7.86,t)
        appear=smooth(5.41,5.94,t)
        pup=V(-4.42+step*3.34+.193*lean,1.04+.09*lean+.52*sin(pi*step),.08)
        pet(g,True,t,pup,.85,.041*sin(5*t),.14*lean,.12*step,.076+.14*lean,window(t,4.12,5.24,7.47,7.86),blink(3.68,4.36,6.25),smooth(7.14,7.57,t)*.61,aim=(.141-.05*lean,-.17+.106*take),startle=take,twitch=lean,squash=-.123*window(t,1.65,1.94,2.01,2.35)-.082*window(t,3.41,3.54,3.61,3.86))
        if appear>0:
            p=V(1.17-.51*sin(pi*take),-.96+appear*2.045+.13*sin(pi*appear)+.16*take,-.25+.57*take)
            pet(g,False,t,p,-.64+1.76*smooth(7.63,7.89,t),-.14+.27*take,-.13*take,-.19, .12-.37*take,.95*window(t,7.23,7.47,7.68,7.94),blink(6.07,7.41),.51*take,aim=(-.173+.36*smooth(7.65,7.86,t),-.142),twitch=window(t,6.39,6.54,6.67,6.86),squash=-.112*window(t,7.01,7.26,7.32,7.55))
        hold=smooth(7.32,7.455,t)
        toss=smooth(7.64,7.87,t)
        if hold>0:
            seat=g.paws[(False,-1)]+V(-.253,.085,.076)
            g.star=blend(g.star,seat,hold)
            g.star=blend(g.star,V(2.26,1.39,.67),toss)+V(0,1.213*smooth(.58,1.,toss),.57*sin(pi*toss))
        spin=.28*hold-.28*toss
        if t<2.87:
            v=smooth(-.45,3.42,t)
            at=V(-.014,1.57,.05)
            eye=V(1.68-2.62*v,1.08+1.05*v,2.26+.99*v)
            lens=30+5*v
            ap=5.2
        elif t<5.45:
            eye=V(.812-.36*lean,1.99,2.618+.34*(t-3))
            at=V(-.69+.08*lean,1.774,.12)
            lens=31.4
        elif t<7.26:
            eye=V(-.63+.287*(t-5.5),2.12,3.34)
            at=V(.726,1.73,0);lens=30.8
        else:
            follow=smooth(7.59,7.86,t)
            eye=V(.05+.64*follow,1.89,5.18+.64*follow)
            at=V(.64*follow,1.62+.17*follow,0);lens=29.+2.2*follow;bank=take*.049
        for j in range(26):
            a=j*2.4+2*t;d=.54+.21*sin(j*2)
            g.spark(g.star+V(d*sin(a),.5*cos(a*1.57+j),d*cos(a)),.073,'ffcf44',.97,1,a)
    elif t<13.37:
        eye,at,lens,bank=race(g,t,blink)
        spin=-(t-7.86)*1.21;rot=.83*window(t,10.45,11.1,12.36,12.94)
        ap=2.42;focus=.99
    else:
        inhale=window(t,13.54,15.12,15.17,15.49)
        shoot=window(t,15.24,15.47,17.75,18.46)
        shield=window(t,15.8,16.49,17.70,18.28)
        pose_t=t-min(.11,max(0.,t-17.59))*smooth(18.13,17.705,t)
        boom=1.-(1.-smooth(17.70,18.31,t))**2
        kick=window(t,17.707,18.13,18.22,18.79)
        brace=window(t,16.48,17.58,17.7,17.89)
        come=smooth(21.6,25.96,t)
        land=smooth(25.6,27.48,t)
        cuddle=window(t,27.01,28.01,30.5,31)
        red=base+V(-2.51-.48*inhale+.36*shoot-1.42*boom+2.51*come+.56*land+.115*cuddle,1.03+(.14-.084*land)*sin(pose_t*6)+.59*kick+.29*inhale+.35*boom-.53*come-.112*land+.038*cuddle,0.)
        white=base+V(2.21-.29*shield+1.36*boom-2.21*come-.49*land-.091*cuddle,.61+.06*sin(6.*pose_t)+.79*kick+.30*shield+.67*boom-.5*come-.069*land+.045*cuddle,.062)
        sit=smooth(20.3,22.7,t)
        if t<25.6:
            g.geom('orb',V(white[0],.014,white[2]),V(.835,.078,.61),'78af70',6)
        aim=window(t,18.2,18.97,19.64,20.72)
        joy=smooth(27.37,27.56,t)
        muzzle=pet(g,True,pose_t,red,1.03-.664*land,.052-.082*cuddle+.61*kick,-.35*inhale+.21*shoot+.23*boom*(1-come),.22*(1.-land),-.57*aim+.27*inhale-.12*shoot,.27+.48*shoot,max(blink(14.76,17.802,20.5,23.11),joy),shoot+.43*joy,.76*(1.-land),joy,aim=(.121-.17*aim,-.09+.27*aim),startle=kick,twitch=inhale+kick,squash=-.126*inhale+.06*shoot-.058*brace+.048*kick)
        pet(g,False,pose_t,white,-1.01+.719*land,-.16*shield+.13*cuddle-.68*kick,-.22*shield,-.18*(1.-land),-.63*aim-.142-.05*shield,.25+.72*shield,max(blink(14.,16.07,17.815,20.71,24.2),joy),.22*shield+.44*joy,.34*boom,joy,aim=(-.147+.143*aim,.027+.151*aim-.138*smooth(20.,21.,t)),startle=kick+.56*shield,twitch=shield+kick,squash=-.14*brace+.068*kick)
        if t>=25.4:
            for p in [red,white]:
                g.geom('orb',V(p[0],.28*land,p[2]),V(.868,.189,.742),'ee87a3',9)
        g.star=white+V(-.99,1.64+.11*sin(pose_t*3.6),.06)
        g.flame=muzzle;g.ice=center;g.flashlight=.64*shoot+.28*shield
        if t>=17.706:
            k=min(1.,(t-17.706)/2.794)
            g.star=base+V(.93*(1.-k),2.548*(1.-k)+3.17*4*k*(1.-k),.122*(1.-k)+.23*sin(pi*k))
            spin=4*pi*k
        if t>20.5:
            radius*=smooth(20.74,20.5,t)
            g.glow=.32+.49*window(t,20.5,21.73,23.49,25.2)
            if t<22.2:
                flying_spray(g,base+V(0,.012,0),t-20.5,1.34,3,True)
            if t>21.:
                lily(g,base-V(0,.27*land,0),t)
                for j in range(54):
                    k=((j*.618+.66*t)%1)
                    a=j*2.4+2.7*k
                    g.spark(base+V((.71+1.23*k)*cos(a),.44+2.8*k,(.71+1.23*k)*sin(a)),.111,'ffda72',1.01*(1-k)*smooth(27.,25.,t),1,a)
        if t>23.46:
            for j in range(12):
                k=smooth(23.46+.153*j,27.34+.177*j,t)
                a=j*2.4+2.17*k
                if k<=.001:continue
                pos=base+V(cos(a)*k*3,.777+k*(2.15+sin(a*2))+.21*sin(t*4+j),sin(a)*k*1.61)
                fruit(g,pos,t,.119*smooth(0,.35,k),.11,j+t*.8)
            radius=.216*smooth(25.27,26.63,t)
            g.star=base+V(.043*sin(t*4.9),1.075+.043*sin(t*4),.799)
            spin=.13*sin(t*3.2)
        if t<20.5:firestorm(g,t,muzzle,center)
        g.flash=.39*window(t,17.671,17.723,17.75,17.95)
        if t<15.26:
            at=red+V(.29,.68,.08);eye=at+V(2.038,.054-.61*inhale,2.82-.53*inhale);lens=32.5
            bank=.081*inhale
        elif t<16.08:
            at=base+V(-.24,1.68,0);eye=at+V(.75,.36,5.78);lens=36;bank=.105
        elif t<17.13:
            at=white+V(-.92,.64,.041)
            eye=at+V(.57,.11,4.8+.38*shield);lens=36.;bank=-.069
        elif t<18.58:
            shake=window(t,17.70,17.76,17.78,18.46)
            at=center+V(.102*sin(t*95)*shake,.092*sin(t*113)*shake,0)
            eye=at+V(-.294+boom*2.34,1.03+1.61*boom,6.82+2.65*boom);lens=35.6
            bank=.061*sin(18*t)*shake;ap=2.1
        elif t<20.57:
            at=g.star+V(-.006,-.14,0)
            eye=at+V(1.256*cos(t*1.28),.19+1.71*smooth(19.43,20.55,t),3.45-.81*sin(pi*(t-18.58)/2));lens=31.
        elif t<24.09:
            a=smooth(20.69,24.18,t)
            at=base+V(0,.29+.6*a,0);eye=at+V(-1.76+3.72*a,1.35+2.35*a,3.25+3.32*a);lens=37.7;ap=2.39
        elif t<26.73:
            at=base+V(.04,1.49,.11);eye=at+V(1.8-2.9*come,1.64,7.72-.76*(t-24.09));lens=36.78;ap=2.5
        else:
            at=base+V(0,1.38,.223);eye=at+V(.187*sin(t*1.7),.49,5.49-.73*cuddle);lens=30.12;ap=4.33
    if radius>.001:fruit(g,g.star,t,radius,rot,spin)
    # Fireflies drift through the volume. Foreground bokeh follows the camera.
    for j in range(220):
        a=j*2.398
        x=(j*1.61803+7-at[0]+sin(a+t*.52))%15-7.5
        pos=V(at[0]+x,.24+(j*.12463)%4.76+.171*cos(t+j),-6.8+(j*1.4726)%5.76)
        amp=.125+.58*(.5+.5*sin(j+t*3))
        g.spark(pos,.045+.038*sin(j*.7)**2,'ffdf6a' if j%3 else '90fff5',amp,2)
        if j%4==0:g.spark(pos,.33,'ffac2a',amp*.37)
    return g,eye,at,lens,bank,focus,ap


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--still',type=float,nargs='+')
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--out',default='visual.mp4')
    p.add_argument('--qa',action='store_true')
    arg=p.parse_args()
    app=Render(arg.width)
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
        enc=subprocess.Popen([iof.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','%dx%d'%app.size,'-framerate',str(arg.fps),'-i','pipe:0','-vf','vflip','-c:v','libx264','-threads','4','-preset','veryfast','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',arg.out],stdin=subprocess.PIPE)
        for j in range(30*arg.fps):
            enc.stdin.write(app.frame(j/arg.fps)[0])
            if j%arg.fps==0:print(j,flush=True)
        enc.stdin.close()
        assert enc.wait()==0
