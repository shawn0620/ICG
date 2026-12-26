"""Starfruit. A self-contained OpenGL 3.3 film, Y up, characters look along local +Z."""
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
def geometry(shape):
    n,m={'head':(64,48),'orb':(32,20),'gem':(14,10),'bead':(10,7),'fine':(54,40),'star':(110,28),'leaf':(16,12),'thorn':(20,9),'stone':(12,8),'shard':(6,3),'water':(1,1),'petal':(26,18),'log':(17,5)}[shape]
    u,v=np.meshgrid(np.arange(n+1)/n,np.arange(m+1)/m)
    a=2*pi*u;b=pi*(v-.5);sn=np.sin;cs=np.cos
    x,y,z=cs(a)*cs(b),sn(b),sn(a)*cs(b)
    if shape=='head':
        x*=1+.087*np.exp(-((y+.28)/.48)**2)
        z*=1+.062*np.exp(-((y+.22)/.45)**2)
    if shape=='water':x,y,z=2*u-1,v*0,2*v-1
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
    if shape not in ('thorn','shard','log','water'):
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
        self.parts={};self.sparks=[]
    def geom(self,shape,pos,size,c,tag=0,R=I):
        A=R*size
        self.parts.setdefault(shape,[]).append((*A[:,0],*A[:,1],*A[:,2],*pos,*rgb(c),tag))
    def spark(self,p,size,c,power=1,mode=0,angle=0,ratio=1):
        self.sparks.append((*p,size,*rgb(c),power,mode,angle,ratio))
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
void main(){
    mat3 m=mat3(col0,col1,col2);
    k=int(tint.w+.5);
    q=point;
    P=m*q+origin;
    N=normalize(transpose(inverse(m))*(normal+vec3(.0000001)));
    if(k==5)P.x+=.056*sin(origin.x*2.+origin.z+t*1.8)*(.5+q.y*.5);
    C=tint.rgb;
    gl_Position=vp*vec4(P,1);
}
"""
FRAG="""#version 330
in vec3 P,N,C,q;
flat in int k;
uniform mat4 lightspace;
uniform vec3 eye,sun,magic,red,ice;
uniform float t,shock,flare,blue;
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
void main(){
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
    if(k==13||k==14){
        vec2 face=vec2(abs(q.x),q.y);
        if(k==14)a=mix(a,vec3(.44,.60,.73),.86*(1.-smoothstep(.79,1.03,length((face-vec2(.49,.045)-vec2(0.,.29*(face.x-.49)))*vec2(2.37,3.01))))*smoothstep(0.,.3,q.z));
        a=mix(a,vec3(1.,.44,.46),.65*(1.-smoothstep(.21,1.,length((face-vec2(.588,-.384))*vec2(4.03,6.32))))*smoothstep(0.,.5,q.z));
    }
    if(k==1||k==2)a*=.98+.045*fleck+.05*q.y;
    vec3 h=a*(vec3(.46,.51,.67)+.115*n.y+vec3(.72,.58,.34)*sh*dif);
    h+=vec3(1.,.53,.24)*pow(f,2.6)*(.16+.74*sh*dif);
    if(k==1||k==2||k==13||k==14){
        h+=vec3(1.,.87,.72)*(.05*pow(spec,17.)+.22*pow(f,3.5));
        h+=vec3(.09,.022,.016)*max(-n.y,0.);
        h+=vec3(.15,.18,.28)*max(n.x*.9+n.y*.24,0.);
    }
    if(k==5)h+=vec3(.07,.14,.04)*sh;
    if(k==3)h+=pow(spec,38.)*vec3(1.4,1.,.75)+.24*abs(sin(n.y*7.))*a;
    if(k==16)h*=.91+.09*smoothstep(.0,.25,fract(q.y*2.75+.16*q.x*q.x));
    if(k==15)h=mix(vec3(.98,.32,.025),vec3(1.1,.85,.23),.51+.44*q.y+.18*q.x)+.18*max(0.,q.z)+.14*pow(f,3.);
    if(k==7)h=C*(1.+.46*pow(f,1.4))+vec3(.18,.08,.005)*max(n.y,0.);
    if(k==8)h=C*(1.15+.35*abs(n.y))+vec3(.36,.81,1.)*pow(f,1.25)+pow(spec,28.);
    if(k==9)h=C*(.86+.14*q.y)+vec3(.14,.04,.09)*pow(f,2.4)+.066*max(0.,n.y)+vec3(.077,.034,.0)*cos(17.*q.x)*(.5+.5*q.y);
    if(k>=100){
        float openEye=float(k-100)*.01;
        float lidCurve=(1.-openEye)*(.16-.51*q.x*q.x);
        if(abs(q.y-lidCurve)>openEye)discard;
    }
    if(k>=100){
        float r=length(q.xy*vec2(.98,1.));
        float iris=(1.-smoothstep(.80,.99,r))*smoothstep(.54,.62,r);
        h=vec3(.056,.032,.091)+iris*C*(.61-.54*q.y);
        h+=vec3(.19,.245,.33)*smoothstep(.22,.88,q.y);
        h+=vec3(.95,1.,1.04)*(1.-smoothstep(.15,.183,length(q.xy-vec2(-.28,.40))));
        h+=vec3(.86,.98,1.)*(1.-smoothstep(.058,.088,length(q.xy-vec2(-.03,.57))));
        h+=vec3(.56,.66,.72)*(1.-smoothstep(.071,.099,length(q.xy-vec2(.40,-.42))));
        h+=vec3(.08,.035,.02)*pow(f,2.);
    }
    if(k==11)h=C;
    if(k==12){
        vec2 u=P.xz;
        float dist=length(u-magic.xz);
        float rip=cos(20.*dist-8.*t)*exp(-.62*dist);
        float splash=max(0.,t-20.48);
        float ring=exp(-2.*pow(dist-splash*2.7,2.))*cos(22.*(dist-splash*2.7))*smoothstep(20.48,20.59,t);
        vec2 surf=vec2(noise(u*vec2(1.6,10.)+t*.62),noise(u*vec2(2.,7.)-t*.6))-.5;
        vec2 uv=gl_FragCoord.xy/resolution;
        uv.y=1.-uv.y;
        uv+=surf*vec2(.023,.052)+vec2(0.,.011)*(rip+ring*2.);
        vec3 refl=texture(mirrorTex,clamp(uv,.001,.999)).rgb;
        h=mix(vec3(.062,.295,.346)*(.69+.34*sh),refl,.43+.44*pow(f,2.5));
        h+=vec3(.13,.50,.53)*max(0.,ring+.32*rip);
        h+=vec3(1.2,.91,.58)*smoothstep(.355,.5,surf.x)*smoothstep(.1,.37,surf.y);
        h+=vec3(.27,.66,.76)*pow(1.-min(1.,abs(dist-1.48-.15*sin(t))*10.),2.)*.25;
        n=vec3(0.,1.,0.);
    }
    if(k<100&&k!=11&&k!=15&&k!=9&&k!=7){
        h+=vec3(1.,.51,.13)*flare*fall(magic)*(.15+.45*max(0.,dot(n,normalize(magic-P))));
        h+=vec3(1.,.19,.034)*blue*fall(red)*(.24+.68*max(0.,dot(n,normalize(red-P))));
        h+=vec3(.07,.59,.96)*blue*fall(ice)*.58;
    }
    vec3 mist=mix(vec3(.19,.418,.47),vec3(.93,.754,.506),smoothstep(-.52,-.04,-v.y)*.62+.16);
    float fog=1.-exp(-.00196*pow(max(d-3.0,0.),2.));
    h=mix(h,mist,fog);
    h+=vec3(1,.72,.44)*.22*smoothstep(.1,.85,sin(P.x*1.43+P.y*.94+P.z*.64))*fog;
    pixel=vec4(h,1);
}
"""
PV="""#version 330
in vec4 ps;
in vec4 tint;
in vec3 meta;
out vec4 col;
out vec3 info;
uniform mat4 vp;
void main(){gl_Position=vp*vec4(ps.xyz,1);col=tint;info=meta;gl_PointSize=ps.w;}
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
    pixel=vec4(c.rgb*c.a*a,1.);
}
""".replace("smoothstep(1.,.8,r)","(1.-smoothstep(.8,1.,r))")
QUAD="""#version 330
out vec2 st;
void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,0,1);}
"""
POST="""#version 330
uniform sampler2D img,dep;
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
        self.sbuf=g.buffer(reserve=11*4*4000,dynamic=True)
        self.ss=g.vertex_array(self.particles,[(self.sbuf,"4f 4f 3f","ps","tint","meta")])
        self.mix['shadowTex']=0;self.mix['mirrorTex']=1;self.mix['resolution']=self.size
        self.post['img']=0;self.post['dep']=1
        self.env=grove()
        self.upload(self.env,'bg')
    def upload(self,items,batch):
        for name,part in items.parts.items():
            key=batch+name
            if key not in self.grid:
                v,idx=geometry(name);g=self.ctx
                ib=g.buffer(reserve=4*16*max(2400,len(part)),dynamic=True)
                vao=g.vertex_array(self.mix,[(g.buffer(v),'3f 3f','point','normal'),(ib,'3f 3f 3f 3f 4f /i','col0','col1','col2','origin','tint')],g.buffer(idx))
                self.grid[key]=ib,vao
            ib,vao=self.grid[key];ib.write(np.asarray(part,dtype='f'))
    def frame(self,t,effects=True,measure=False):
        scene,eye,at,lens,bank,focus,ap=animate(t)
        self.upload(scene,'fg')
        g=self.ctx;m=self.mix
        g.enable_only(gl.DEPTH_TEST)
        self.dummy.use(0);self.dummy.use(1)
        sun=V(-.58,1.,-.54)
        view=cam(eye,at,lens,bank)
        target=V(at[0],.55,at[2])
        light=cam(target+12*unit(sun),target,0,ortho=6.2)
        m['lightspace'].write(light.T.copy())
        m['sun']=tuple(sun);m['magic']=tuple(scene.star);m['flare']=scene.glow
        m['blue']=scene.flashlight;m['red']=tuple(scene.flame);m['ice']=tuple(scene.ice);m['t']=t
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
    s.geom('water',V(6,0,0),V(46,1,38),'34647a',12)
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
    return s


def pet(g,red,t,center,turn=0,roll=0,pitch=0,look=0,nod=0,reach=0,blink=0,roar=0,run=0,happy=0,scale=1):
    # Root is the belly of each creature. A separate skull pivot carries both eyes.
    rig=Rig(g,center,Y(turn)@Z(roll)@X(pitch)@S(scale))
    col='ee3933' if red else 'f9eee4';belly='ffbe6c' if red else 'fff7e8'
    shade='9c1830' if red else '92c6d8';pink='ff8480' if red else 'ffafb2'
    trim='ffd577' if red else '43cce9'
    beat=sin(t*10+1.5);stride=sin(t*13.8+.5)
    if not red:
        rig.add((0,.075,-.32),(.345,.344,.741),col,1,X(.24))
    rig.add((0,.04,-.08),(.432 if red else .35,.465,.529),col,1,m='fine')
    rig.add((0,.005,.125),(.37 if red else .302,.39,.397),belly,16 if red else 1)

    tail=rig.joint((0,.005,-(.415 if red else .695)))
    pts=[V(0,0,0)]
    for j in range(1,13):
        f=j/12
        pts.append(V((.38*f*sin(t*4-f*3)+.46*f*f)*(1 if red else -1),.29*f*f+.16*sin(f*6-t*5)*f,-1.16*f))
    tail.chain(pts,[.172-.132*j/12 if red else .135+.045*sin(j*.36)-.04*j/12 for j in range(13)],col)
    if red:
        for j in [1,3,5,7,9]:
            tail.add(pts[j]+V(0,.112-.006*j,0),(.069,.11,.07),'ff9d3f',1,X(-.49),m='thorn')
        tail.add(pts[-1],(.142,.2,.12),'ff7826',7,X(-.69),m='petal')
        g.spark(tail.world(pts[-1]),.48,'ff5816',.63)
    else:tail.add(pts[-1],(.118,.114,.23),'afe3f8',1,X(.34))
    for s in (-1,1):
        rear=rig.joint((s*.25,-.155,-(.31 if red else .59)),X(.12-run*stride*.69))
        rear.add((s*.035,-.045,0),(.183,.209,.195),col)
        rear.add((s*.039,-.22,.084),(.143,.121,.20),shade if red else col)
        base=rig.joint((s*.291,.21,.135),X(-.12-.99*reach+run*stride*.74)@Z(s*(.29+.24*reach)))
        base.add((0,-.134,.057),(.114,.205,.123),col,1,X(-.32))
        base.add((0,-.276,.132),(.126,.116,.142),col)
        for j in [-1,0,1]:base.add((.064*j,-.313,.235-.017*abs(j)),(.032,.036,.058),belly if red else pink,m='bead')
        if red:
            wing=rig.joint((s*.26,.245,-.265),Z(s*(.178+beat*(.26+run*.48)))@Y(-s*.15))
            wing.add((s*.306,.253,-.016),(.285,.449,.054),'a21b39',1,Z(-s*.72),m='leaf')
            for j in range(3):
                arm=wing.joint((s*(.34+.165*j),.249+.075*j,-.02),Z(-s*(.40+j*.191)))
                arm.add((0,0,0),(.19,.354-.028*j,.06),'ff7a36',1,m='petal')
                arm.add((s*.075,.0,.06),(.034,.32,.035),'ae2131',1,m='gem')
            wing.span((0,0,.01),(s*.64,.66,0),.059,'d62b33')
            wing.add((s*.65,.671,0),(.053,.115,.051),'ffda92',3,Z(-s*.54),m='thorn')
    rig.add((0,.33,.128),(.403,.101,.404),'c32232' if red else '047d99')
    rig.add((0,.276,.524),(.104,.116,.066),'f2ac4b',3)
    rig.add((0,.28,.583),(.062,.066,.021),'ff5c28' if red else '169ae6',7)
    if not red:
        for j in [0,1]:
            rig.add((-.32+j*.16,.32+.083*j,-.61),(.132,.625,.078),'008eb8' if j else '25c6d7',1,X(1.49+.21*sin(t*10+j))@Z(.21),m='petal')
    skull=rig.joint((0,.745+.024*sin(t*4),.217),Y(look)@X(nod)@Z(.07*sin(t*3.6)))
    skull.add((0,0,0),(.575,.505,.51),col,13 if red else 14,m='head')
    for s in [-1,1]:

        if red:
            ear=skull.joint((s*.513,.12,-.07),Z(-s*(.97+.12*beat)))
            ear.add((0,.13,0),(.139,.242,.099),'d62228',1,m='leaf')
            ear.add((0,.123,.04),(.09,.165,.083),'ff9857',1,m='leaf')
            horn=skull.joint((s*.31,.291,-.074),Z(-s*.48)@X(-.45))
            horn.add((0,.16,0),(.118,.297,.124),'ffdb9c',3,m='thorn')
            horn.add((0,.02,0),(.139,.056,.14),'ad272c')
            horn.add((0,.071,0),(.11,.022,.113),'ffb727',3)
            for j in range(3):skull.add((s*(.51+.014*j),.098-j*.10,.174-.035*j),(.045,.053,.078),'ff8941',1,Y(s*.64),m='gem')
        else:
            ear=skull.joint((s*.396,.362,-.048),Z(-s*(.63+.18*beat)))
            ear.add((0,.075,0),(.19,.185,.103),col)
            ear.add((0,.085,.060),(.126,.117,.058),pink)

        # Wrap the eyes around the head. Fixed glints are drawn in eye coordinates.
        face=skull.joint((s*.259,-.037,.473),Y(s*.445)@Z(-s*.035))
        openeye=max(.001,1-blink)
        if openeye>.04:
            face.add((0,.006,0),(.123,.145,.043),'311e33',100+round(openeye*100),m='fine')
            face.add((0,-.005,.011),(.114,.134,.043),'ffc341' if red else '1ee3fa',100+round(openeye*100),m='fine')
        if blink>.72:
            for j in range(6):
                x=j/6-.5;y=(j+1)/6-.5
                face.span((x*.237,.036-.21*x*x,.054),(y*.237,.036-.21*y*y,.054),.015,'372135',11,m='bead',l=1.6)

        if red:face.add((0,.188,-.045),(.096,.027,.038),'8d1729',1,Z(s*(.14+.28*roar)))
        for j in range(3):
            face.add((s*(.025+.043*j),-.146-.025*(j%2),-.026),(.009,.01,.008),'fff4b7',11,m='bead')
    if red:
        for j in range(3):
            skull.add((0,.476-j*.058,.086-j*.203),(.119,.167-.012*j,.084),'fa811d',1,X(-.55),m='petal')
        skull.add((0,.262,.442),(.042,.074,.021),'ffbb39',3,X(-.487),m='shard')
    else:
        for j in range(3):
            skull.add((-.115+j*.078,.419,.128),(.108,.127+.047*(j%2),.11),col,1,Z(-.69),m='leaf')
    jaw=skull.joint((0,-.177,.436))
    jaw.add((0,-.04-.057*roar,.053),(.184,.085+.049*roar,.108),belly)
    jaw.add((0,-.043-.028*roar,.121),(.117,.022+.087*roar,.042),'532037',11)
    jaw.add((0,-.06-.064*roar,.141),(.063,.009+.032*roar,.021),'fc6570')
    for s in (-1,1):
        jaw.add((s*.077,.026,.063),(.127,.081,.108),belly)
        if red:jaw.add((s*.101,-.045,.141),(.027,.046,.024),'fff1c7',1,Z(pi),m='thorn')
    if not red:
        jaw.add((0,.064,.177),(.064,.042,.043),'553449')
        jaw.add((-.009,.081,.213),(.019,.009,.007),'f7d6d6',11,m='bead')
        for s in [-1,1]:
            for j in [-1,1]:
                jaw.span((s*.141,.008,.123),(s*.46,.019+j*.076,.116),.004,'edcabb',1,'gem')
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
    g.spark(a.world((.52,.224,.37)),.43*r,'ffffbb',1.6,1,t)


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
def collision(g,t,fire,center):
    rng=np.random.default_rng(353)
    rand=rng.random
    # The leading edge runs from the nostrils to a shield, with a tapered corkscrew wake.
    if 14.35<t<18.25:
        glow=window(t,14.35,15.25,17.74,18.25)
        g.spark(fire,.83,'ff7615',2.5*glow)
        for j in range(45):
            u=(rand()+t*1.62)%1
            a=j*2.4+t*4
            p=fire+V(.55+cos(a)*.42,sin(a),cos(a))*u*.62
            g.spark(p,.085*(1.1-u),'ffd054',glow*1.9,1,a)
    if 15.26<t<18.22:
        z=smooth(15.26,16.15,t)
        amp=window(t,15.26,15.55,17.76,18.22)
        for j in range(108):
            u=j/108
            l=z*u
            axis=blend(fire,center,l)+V(0,.15*sin(l*pi),0)
            k=amp*(.081+.36*l)*(.94+.16*sin(u*21-26*t)+.09*sin(u*37+17*t))
            a=u*18-t*16
            p=axis+V(0,sin(a),cos(a))*k*.6
            g.spark(p,k*1.85,'ff4414',.21)
            if j%2==0:
                g.geom('bead',axis,V(.165,.55*k,.55*k),'ffb132',7)
                g.geom('bead',p,V(.171,k*.4,k*.375),'ff5015',7)
            for q in range(2):
                u2=sin(a+q*pi)
                g.spark(axis+V(0,u2,cos(a+q*pi))*k*1.2,.096,'ff9726',.97*amp,3,u2*.43,1.72)
    if 16.08<t<18.49:
        rise=window(t,16.08,16.97,17.66,18.49)
        core=center+V(.086,0,0)
        for j in range(13):
            a=j*2*pi/13+t*.85
            z=max(.008,window(t,16.11+.021*j,16.63+.023*j,17.68,18.39))
            off=V(.07+.25*(1-z),cos(a),sin(a))
            g.geom('shard',core+off*(.71*z),V(.162,.733,.222)*z,'17ace4',8,X(a)@Z(-.23))
            g.spark(core+off*1.41*z,.291,'42d8ff',1.1*rise,1,a)
        for j in range(105):
            a=j*2*pi/105
            p=core+V(.135+.15*cos(a*5+t*3),sin(a),cos(a))*(1.48*rise)
            g.spark(p,.128,'61e5ff',.98*rise)
        g.spark(core,1.75,'35d9ff',rise*1.26)
        for j in range(46):
            l=(j/46.+t*2.25)%1
            g.spark(core+V(l*1.71,.91*cos(12*l+t*6),.84*sin(12*l+t*6)),.205,'42cbff',.83*rise)
    if 17.43<t<20.83:
        dt=max(0.,t-17.59);flash=window(t,17.43,17.63,17.69,18.87)
        g.spark(center,1.27+dt*3.3,'fff1bd',2.36*flash)
        g.spark(center,.402,'fff8da',1.85*flash,3,0,19.)
        if dt>0:
            arc(g,center,dt*5.33,'fff4be',1.4*flash,1.36,.105)
            arc(g,center,dt*7.54,'ffcd62',.85*flash,.37,.145)
        for j in range(184):
            a=rand()*2*pi
            velocity=V(5*cos(a),4*sin(a)+1.94,rand()*4.-1.83)*(.27+rand())
            p=center+dt*velocity-V(0,2.8*dt*dt,0)
            if p[1]<0:continue
            size=(.042+.104*rand())*smooth(20.8,19.,t)
            if j%3==0:g.geom('shard',p,V(.47,1.15,.45)*size,'2eb6eb' if j%2 else 'fa6516',8 if j%2 else 7,Y(t*j)@Z(a+t))
            g.spark(p,size*1.41,'44c9ff' if j%2 else 'ff9121',1.55,3,a,1.7+4.*flash)
def spray(g,t,o,k,scale=1):
    for j in range(42):
        dt=(j*.618+t*2.4)%1
        ang=j*2.41
        delta=V(1.66*cos(ang)*dt,dt*(1.-dt)*(.94+1.46*sin(j*11)**2),1.31*sin(ang)*dt)
        g.spark(o+delta*scale,.061*scale,'7edaff',k*(1.-dt)*1.71,2)
    arc(g,o,.55*scale,'a0fcff',.75*k,.01,.061)
def animate(t):
    g=Scene()
    g.star=V(0,1.54+.11*sin(2.61*t),0)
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
        pet(g,True,t,pup,.85,.041*sin(5*t),.14*lean,.12*step,.076+.14*lean,window(t,4.12,5.24,7.47,7.86),blink(3.68,4.36,6.25),smooth(7.14,7.57,t)*.61)
        if appear>0:
            p=V(1.17-.51*sin(pi*take),-.96+appear*2.045+.13*sin(pi*appear)+.16*take,-.25+.57*take)
            pet(g,False,t,p,-.64+1.76*smooth(7.52,7.87,t),-.14+.27*take,-.13*take,-.19, .12-.37*take,.95*window(t,7.23,7.47,7.68,7.94),blink(6.07,7.41),.51*take)
        grab=smooth(7.46,7.86,t)
        g.star=blend(g.star,V(1.96,2.23,.6),grab)
        g.star+=V(0,.45*sin(grab*pi),.91*sin(grab*pi))
        spin=-take*2*pi
        if t<2.87:
            v=smooth(-.45,3.42,t)
            at=V(-.014,1.57,.05)
            eye=V(1.68-2.62*v,1.08+1.05*v,2.26+.99*v)
            lens=30+5*v
            ap=5.2
        elif t<5.45:
            eye=V(.812-.36*lean,1.99,2.427+.33*(t-3))
            at=V(-.69+.08*lean,1.82,.12)
            lens=31.4
        elif t<7.26:
            eye=V(-.63+.287*(t-5.5),2.12,3.)
            at=V(.726,1.73,0);lens=30.8
        else:
            eye=V(.05,1.89,5.18)
            at=V(0,1.62,0);lens=29.;bank=take*.06
        for j in range(26):
            a=j*2.4+2*t;d=.54+.21*sin(j*2)
            g.spark(g.star+V(d*sin(a),.5*cos(a*1.57+j),d*cos(a)),.073,'ffcf44',.97,1,a)
    elif t<13.37:
        k=(t-7.86)/5.51
        speed=17.31*(1.13*k-.13*k*k)
        b=7.3*(t-7.86)
        y=.396+.68*abs(sin(b))
        end=smooth(12.32,13.37,t)
        x=1.+speed
        snow=V(x,y+.64*smooth(8.52,7.86,t)+.39*end,.41*cos(t*4))
        drag=V(x-2.54-.51*cos(6*t)-1.24*end,1.42+.48*sin(t*4.83),-.35+.41*cos(t*3))
        pet(g,True,t,drag,1.23,-.06,.23*cos(5*t),-.093,.11,.82,blink(8.66,11.26),.64,1.)
        pet(g,False,t,snow,1.27-2.34*end,.04,-.27*cos(b)*sin(b)*2,.0-.46*window(t,9.85,10.4,11.2,11.57),-.15,.68,blink(9.2,12.01),.23,1.)
        g.star=snow+V(1.06-2.11*end,1.36+.11*sin(t*7)+.45*sin(end*pi),.21)
        spin=-k*6.28;rot=.88*window(t,10.,10.45,12.42,12.81)
        for j in range(78):
            f=(t+j*.618)%1.
            a=2.4*j+f*3.
            for p,c in [(drag,'ff681f'),(snow,'26cdff')]:
                g.spark(p+V(-.39-f*2.46,.19*sin(a)+.12,.22*cos(a)),.098*(1-f*.68),c,.79*(1-f),3,.07*sin(a),6.54)
        spray(g,t,V(x-.05,.044,snow[2]),1.0-.93*abs(sin(b)),.92)
        if t<10.45:
            at=V(x-1.,1.53+.15*cos(b),0)
            eye=at+V(1.9-1.52*k,.19+.61*sin(k*5),5.9);lens=35.;bank=.08*sin(k*8)
        elif t<12.41:
            at=V(x-.21,1.63,.02)
            eye=at+V(3.62,.285+.36*cos(t*4),2.98);lens=36.;bank=-.097
        else:
            at=V(x-1.43,1.32,0)
            eye=at+V(-1.3,2.61,5.84);lens=38.;bank=-.106*end
        focus=.99;ap=2.68

    else:
        inhale=window(t,13.54,15.12,15.17,15.49)
        shoot=window(t,15.24,15.47,17.75,18.46)
        shield=window(t,15.8,16.49,17.61,18.28)
        boom=smooth(17.58,18.32,t)
        come=smooth(21.6,25.96,t)
        land=smooth(25.6,27.48,t)
        cuddle=window(t,27.01,28.01,30.5,31)
        red=base+V(-2.51-.48*inhale+.36*shoot-.92*boom+2.01*come+.56*land+.147*cuddle,1.03+.14*sin(t*6)+.29*inhale+.35*boom-.53*come-.112*land+.038*cuddle,0.)
        white=base+V(2.21-.29*shield+.97*boom-1.82*come-.49*land-.123*cuddle,.61+.06*sin(6.*t)+.30*shield+.67*boom-.5*come-.069*land+.045*cuddle,.062)
        sit=smooth(20.3,22.7,t)
        if t<25.6:
            g.geom('orb',V(white[0],.014,white[2]),V(.835,.078,.61),'78af70',6)
        aim=window(t,18.2,18.97,19.64,20.72)
        joy=smooth(27.37,27.55,t)
        muzzle=pet(g,True,t,red,1.03-.592*land,.052-.082*cuddle,-.35*inhale+.21*shoot+.23*boom*(1-come),.22*(1.-land),-.57*aim+.27*inhale-.12*shoot,.27+.48*shoot,max(blink(14.76,17.73,20.5,23.11),joy),shoot+.43*joy,.76*(1.-land),joy)
        pet(g,False,t,white,-1.01+.69*land,-.16*shield+.13*cuddle,-.22*shield,-.18*(1.-land),-.63*aim-.142-.05*shield,.25+.72*shield,max(blink(14.,16.07,17.67,20.71,24.2),joy),.22*shield+.44*joy,.34*boom,joy)
        if t>=25.4:
            for p in [red,white]:
                g.geom('orb',V(p[0],.28*land,p[2]),V(.868,.189,.742),'ee87a3',9)
        g.star=white+V(-.99,1.64+.11*sin(t*3.6),.06)
        g.flame=muzzle;g.ice=center;g.flashlight=.64*shoot+.28*shield
        if t>=17.58:
            k=min(1.,(t-17.58)/2.92)
            g.star=base+V(.93*(1.-k),2.51*(1.-k)+3.17*4*k*(1.-k),.23*sin(pi*k))
            spin=4*pi*k
        if t>20.5:
            radius*=smooth(20.86,20.5,t)
            g.glow=.32+.49*window(t,20.5,21.73,23.49,25.2)
            if t<21.9:
                spray(g,t,base+V(0,.056,0),smooth(21.9,20.54,t),1.24)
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
            g.star=base+V(0,1.07+.068*sin(t*4),.811)
            spin=.13*sin(t*3.2)
        if t<20.5:collision(g,t,muzzle,center)
        g.flash=.59*window(t,17.563,17.63,17.67,17.92)
        if t<15.26:
            at=red+V(.29,.68,.08);eye=at+V(2.038,.054-.61*inhale,2.79-.64*inhale);lens=31.2
            bank=.081*inhale
        elif t<16.08:
            at=base+V(-.24,1.68,0);eye=at+V(.75,.36,5.78);lens=36;bank=.105
        elif t<17.13:
            at=white+V(-.61,.64,.041)
            eye=at+V(-1.21,.11,3.73+.37*shield);lens=35.;bank=-.069
        elif t<18.58:
            shake=smooth(18.56,17.59,t)
            at=center+V(.102*sin(t*95)*shake,.092*sin(t*113)*shake,0)
            eye=at+V(-.711+boom*2.34,1.03+1.61*boom,6.82+2.65*boom);lens=35.6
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
            at=base+V(0,1.38,.223);eye=at+V(.187*sin(t*1.7),.49,5.28-.69*cuddle);lens=30.12;ap=4.33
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
    p.add_argument('--width',type=int,default=1600)
    p.add_argument('--still',type=float,nargs='+')
    p.add_argument('--fps',type=int,default=30)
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
        enc=subprocess.Popen([iof.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','%dx%d'%app.size,'-framerate',str(arg.fps),'-i','pipe:0','-vf','vflip','-c:v','libx264','-threads','4','-preset','veryfast','-pix_fmt','yuv420p','-crf','15',arg.out],stdin=subprocess.PIPE)
        for j in range(30*arg.fps):
            enc.stdin.write(app.frame(j/arg.fps)[0])
            if j%arg.fps==0:print(j,flush=True)
        enc.stdin.close()
        assert enc.wait()==0
