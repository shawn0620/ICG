"""Closing insert. XY is the plane of the fallen street. Z is height.
All of the visible imagery is rasterised from geometry, including the ink pool.
"""
import numpy as np
from math import sin,cos,pi,exp
import moderngl as gl
import slime as s
from night import V,X,Y,Z,O

VS="""#version 330
in vec3 p,N,A,B,C,P;
in vec4 tint;
uniform mat4 vp;
out vec3 w,n,q,albedo;
flat out int tag;
void main(){
    tag=int(tint.w+.1);albedo=tint.rgb;
    mat3 m=mat3(A,B,C);
    vec3 at=p;
    if(tag==41 && p.y<-.49) at.y=-.49+(p.y+.49)*.39;
    w=P+m*at;
    n=normalize(transpose(inverse(m))*N);
    q=at;
    gl_Position=vp*vec4(w,1.);
}"""
FS="""#version 330
in vec3 w,n,q,albedo;
flat in int tag;
uniform float time;
out vec4 col;
float rnd(vec2 p){
    vec3 a=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    a+=dot(a,a.yzx+19.19);
    return fract((a.x+a.y)*a.z);
}
float noise(vec2 p){
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+1.),f.x),f.y);
}
float pen(float d,float r){float a=max(.0007,.45*fwidth(d));return 1.-smoothstep(max(0.,r-a),r+a,abs(d));}
float seg(vec2 p,vec2 a,vec2 b,float r){
    vec2 u=p-a,v=b-a;
    float k=clamp(dot(u,v)/dot(v,v),0.,1.);
    return pen(length(u-k*v),r*(1.-.68*k));
}
float gel(vec2 p,vec3 N,float d){
    float shade=.692+.285*d;
    float light=dot(N,normalize(vec3(-.61,.67,.37)));
    float halftone=.065*sin(504.*p.x+137.*p.y)*sin(504.*p.y-137.*p.x);
    float rim=1.-max(0.,N.z);
    shade+=.074*halftone+.116*light+.13*pow(rim,1.21);
    shade-=.187*smoothstep(.29,.79,p.y+.162*p.x);
    shade=mix(shade,1.,smoothstep(.84,.89,light));
    vec2 a=vec2(abs(p.x),p.y);
    float side=sign(p.x);
    float x=a.x-.334;
    // The eyelids descend in two stages and settle without a cut.
    float weary=smoothstep(.0,.836,time);
    float brow=.222+.12*x-1.74*x*x-.032*weary;
    shade=mix(shade,.147,pen(a.y-brow,.011)*(1.-smoothstep(.08,.143,abs(x))));
    float span=1.-smoothstep(.143,.176,abs(x));
    float k=1.-clamp(x*x/.028,0.,1.);
    float top=.009+(.044-.034*weary)*k+.076*x+.019*side;
    float bottom=top-(.086-.068*weary)*k;
    float e=smoothstep(bottom-.003,bottom+.002,p.y)*(1.-smoothstep(top-.002,top+.003,p.y))*span;
    shade=mix(shade,.934,e);
    shade=mix(shade,.021,e*pen(x+.021,.078));
    shade=mix(shade,.999,e*pen(x+.053,.016));
    shade=mix(shade,.023,span*max(pen(a.y-top,.008+.009*k),.84*pen(a.y-bottom,.004)));
    shade=mix(shade,.25,pen(a.y-bottom+.028+.15*x,.004)*span*.71);
    float h=abs(x+.017);
    float scr=pen(p.y+.131+.2*x,.047)*(1.-smoothstep(.055,.197,h));
    shade-=.32*scr*smoothstep(.54,.94,sin(363.*x+202.*p.y+noise(p*53.)*1.83));
    shade-=.185*noise(p*44.)*exp(-9.3*abs(p.y+.151)-h*6.);
    vec2 f=p;
    float bruise=seg(f,vec2(-.72,.143),vec2(-.47,.197),.009)+seg(f,vec2(-.671,.181),vec2(-.584,.245),.005)
        +seg(f,vec2(.52,-.359),vec2(.742,-.192),.009)+seg(f,vec2(.583,-.269),vec2(.721,-.173),.004)
        +seg(f,vec2(.118,.329),vec2(.297,.308),.006)+seg(f,vec2(-.519,-.332),vec2(-.659,-.409),.006);
    shade=mix(shade,.049,clamp(bruise,0.,1.));
    float bend=-.212+(.705+.65*weary)*p.x*p.x+.039*p.x;
    float m=1.-smoothstep(.131,.169,a.x);
    shade=mix(shade,.018,m*pen(p.y-bend,.012+.013*(1.-smoothstep(.061,.14,a.x))));
    // Two asymmetrical trails along the curved surface. No flat decal.
    for(int i=0;i<2;i++){
        float z=-p.y-.187;
        float root=i==0?.126:-.133;
        float dir=i==0?.29:-.454;
        float x=root+dir*z+.021*sin(18.*z+float(i));
        float w=(i==0?.021:.012)+.012*sin(z*30.)+.004*noise(p*61.);
        float stop=(i==0?.535:.25)+time*.042;
        float mask=smoothstep(-.012,.013,z)*(1.-smoothstep(stop-.03,stop,z));
        shade=mix(shade,.012+.16*pen(p.x-x-w*.41,.003),pen(p.x-x,max(w,.004))*mask);
    }
    return shade;
}
void main(){
    vec3 N=normalize(n);
    vec3 light=normalize(vec3(-.53,.64,.65));
    float d=dot(N,light);
    float lum=dot(albedo,vec3(.265,.65,.085));
    float a=.812+.183*d;
    float h=0.;
    if(tag==41){a=gel(q.xy,N,d);h=.21;}
    else if(tag==201 || tag==202){
        vec2 u=w.xy;
        float grain=noise(19.*u)+.365*noise(79.*u);
        float streak=noise(vec2(u.x+.79*u.y,u.y-.76*u.x)*vec2(4.,235.));
        float stain=smoothstep(.92,1.22,grain+.043*streak);
        a=.966-.38*stain*streak-.089*grain;
        if(tag==202)a=(.81+.15*lum)*(.87+.183*d)-.08*streak;
        a-=.411*smoothstep(.21,.0+1.21,length(N.xy));
        a-=.49*exp(-2.8*length((u-vec2(.57,-.08))*vec2(1.,1.21)));
        h=.52;
    }else if(tag==203){
        vec2 p=w.xy;
        float streak=noise(vec2(p.x-.5*p.y,p.y+.52*p.x)*vec2(5.,390.));
        a=.008+.052*streak+.418*smoothstep(.864,.994,streak);h=.71;
    }else if(tag==211){a=.119+.85*lum;h=.971;}
    else if(tag==44){a=.7+.247*d;h=.35;}
    else if(tag==1 && lum<.24){a=.022+.144*d;h=.88;}
    else if(tag==108||tag==7){a=.992;h=.76;}
    else {a=lum<.13?.072+.08*d:.86+.159*d;h=.28;}
    vec3 dusk=vec3(1.,.433,.156);
    vec3 c=vec3(a);
    float glow=.297+.145*noise(.914*w.xy+time*.074);
    float falloff=exp(-.47*length(w.xy+vec2(1.546,-.863)));
    vec3 glint=(dusk*.95+vec3(.03,.022,.025))*pow(max(0.,dot(N,normalize(vec3(-.96,.52,.42)))),7.);
    if(tag==41){
        float rim=1.-clamp(N.z,.0,1.);
        c=mix(vec3(.047,.113,.487),vec3(.347,.699,1.),smoothstep(-.487,.909,d));
        c+=.117*vec3(.32,.56,1.)*(1.-smoothstep(-.39,.32,q.y));
        c*=.431+.684*a;
        c=mix(c,vec3(.317,.753,1.),.246*rim);
        c+=.617*vec3(.541,.792,1.)*pow(rim,3.)+.316*glint;
        c+=.424*vec3(.769,.87,.996)*exp(-81.*length(vec2(q.x+.547,q.y-.065)*vec2(.38,1.)));
        c+=.531*vec3(.66,.84,.998)*exp(-136.*length(q.xy-vec2(.62,.293)));
        c=mix(c,vec3(.996,.862,.812),.74*smoothstep(.083,.0+1.00,light.x*N.x+light.y*N.y+.14*N.z)*pow(max(0.,d),9.));
        c=mix(vec3(.021,.028,.109),c,smoothstep(.014,.58,a));
        c+=vec3(.47,.756,1.)*smoothstep(.967,1.,a)*.47;
        float freckles=exp(-34.*dot((abs(q.x)-.484)*vec2(1,0)+vec2(0.,1.55*(q.y+.206)),vec2(abs(q.x)-.484,1.55*(q.y+.206))));
        c+=freckles*vec3(.337,.068,.133)*a;
    }else if(tag==201||tag==202){
        c=mix(vec3(.111,.094,.18),vec3(.413,.383,.51),a*a);
        c*=.53+.47*max(0.,d);
        c+=glint*glow+falloff*dusk*(a*.393+.08);
        c+=vec3(.09,.134,.23)*max(.0,N.x)*.37;
    }else if(tag==203){
        c=vec3(.012,.049,.164)+a*vec3(.21,.57,.76)+.03*vec3(.43,.67,1.)*noise(14.*w.xy);
        c+=.086*dusk*falloff+.078*vec3(.05,.46,1.)*sin(27.*length(w.xy)-4.*time)*exp(-1.4*length(w.xy));
    }else if(tag==211)c=mix(vec3(.125,.087,.148),vec3(1.6,.718,.224),a);
    else if(tag==44)c=vec3(.184,.546,.896)*(.556+.634*a)+glint;
    else if(tag==117)c=vec3(.052,.054,.109)+.054*d;
    else if(tag==119)c=vec3(1.,.65,.28)*a;
    else if(tag==1&&lum<.24)c=vec3(.081,.109,.25)+glint;
    else if(tag==108||tag==7)c=vec3(.535,.94,1.)*(1.-.57*smoothstep(.07,1.24,time));
    else c=mix(vec3(.426,.54,.787),vec3(1.,.987,1.),smoothstep(-.327,.874,d))+glint*.32;
    if(tag==203){
        float caustic=noise(vec2(w.x+w.y,w.x-w.y)*vec2(4.3,17.)+.074*time);
        c+=vec3(.042,.136,.278)*smoothstep(.4,.95,caustic);
        c*=.29+.71*smoothstep(.07,.65,length(w.xy-vec2(.374,.17))-.631);
    }
    c+=.073*dusk*falloff;
    col=vec4(c,gl_FragCoord.w);
}"""
OUTPUT="""#version 330
in vec2 st;
uniform sampler2D ink;
out vec4 f;
void main(){
    vec2 stepV=vec2(1.)/vec2(textureSize(ink,0));
    vec4 c=texture(ink,st);
    float line=0.;
    for(int i=0;i<4;i++){
        vec2 u=i==0?vec2(1,0):i==1?vec2(0,1):i==2?vec2(-1,0):vec2(0,-1);
        vec4 d=abs(texture(ink,st+stepV*u)-c);
        line=max(line,.84*smoothstep(.0011,.003,d.a));
    }
    vec3 tone=mix(c.rgb,vec3(.037,.024,.094),.78*line);
    tone*=1.-.438*dot(st-.5,st-.5);
    f=vec4(tone,1.);
}"""
def ground():
    rng=np.random.default_rng(7249)
    rows=[]
    def tri(a,b,c,tag):
        n=np.cross(np.subtract(b,a),np.subtract(c,a))
        n=n/max(1.e-10,np.linalg.norm(n))
        if n[2]<0:n=-n
        for p in (a,b,c):rows.append((*p,*n,tag))
    # Voronoi fracture polygons with independent tilt, gaps and broken risers.
    seeds=np.array([(i*.49+rng.uniform(-.2,.2),j*.476+rng.uniform(-.186,.186))
                    for i in range(-9,10) for j in range(-6,7)])
    for p in seeds:
        if abs(p[0])>3.6 or abs(p[1])>2.38: continue
        poly=[p+v for v in ((-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.))]
        delta=seeds-p
        for v in delta[np.argsort((delta**2).sum(1))[1:18]]:
            e=p+v*.5; clipped=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                x,y=np.dot(a-e,v),np.dot(b-e,v)
                if x<0:clipped.append(a)
                if (x<0)!=(y<0):clipped.append(a+x/(x-y)*(b-a))
            poly=clipped
        lean=rng.normal(0,.047,2)
        lift=rng.uniform(-.074,-.018)
        def point(x):
            return np.r_[p+.984*(x-p),lift+np.dot(x-p,lean)]
        pts=[point(x) for x in poly]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            tri(point(p),a,b,201)
            c,d=a-[0,0,.211],b-[0,0,.211]
            tri(a,b,d,202);tri(a,c,d,202)
    # Uneven puddle with a second lobe under the subject.
    for x,y,rx,ry,r in [(-.99,-.872,1.626,.776,-.44),(-.278,-.414,1.237,.785,-.508)]:
        mid=V(x,y,.016)
        pts=[]
        for i in range(233):
            t=i*2*pi/233;d=1.+.074*cos(11*t)+.037*sin(23*t)+.016*rng.normal()
            pts.append(mid+Z(r)@V(rx*d*cos(t),ry*d*sin(t),0.))
        for a,b in zip(pts,pts[1:]+pts[:1]):tri(mid,a,b,203)
    return np.array(rows,'f')

def boulder():
    rng=np.random.default_rng(419)
    vertices=[]
    sides=7
    rings=[]
    for z,h in ((-.81,.71),(.17,1.),(.72,.62)):
        rings.append([V(h*cos(2*pi*i/sides),h*sin(2*pi*i/sides),z)+rng.normal(0.,.113,3) for i in range(sides)])
    rings.append([V(.062,-.103,.957)]*sides)
    for a,b in zip(rings,rings[1:]):
        for j in range(sides):
            for tri in [(a[j-1],a[j],b[j]),(a[j-1],b[j],b[j-1])]:
                n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
                if np.linalg.norm(n)<.00001:continue
                n=n/np.linalg.norm(n)
                for p in tri:vertices.append([*p,*n])
    return np.array(vertices,'f'),np.arange(len(vertices),dtype='i')

def lens(eye,at,aspect,angle):
    f=at-eye; f/=np.linalg.norm(f)
    r=np.cross(f,V(0,1,0));r/=np.linalg.norm(r)
    b=np.eye(4);b[:3,:3]=(r,np.cross(r,f),-f);b[:3,3]=-b[:3,:3]@eye
    k=1/np.tan(np.deg2rad(angle*.5))
    a=np.array([[k/aspect,0,0,0],[0,k,0,0],[0,0,-1.0202,-.20202],[0,0,-1,0]])
    return np.asarray((a@b).T,'f').tobytes()

class Ink:
    def __init__(self,app,cast):
        self.app=app;self.cast=cast
        g=app.ctx
        self.prog=g.program(vertex_shader=VS,fragment_shader=FS)
        self.finish=g.program(vertex_shader=s.QUAD,fragment_shader=OUTPUT)
        self.quad=g.vertex_array(self.finish,[])
        self.vbo={}
        self.site=s.Scene()
        src=ground()
        for tag in (201,202,203):
            v=src[src[:,6]==tag,:6].copy()
            self.mesh('yard%d'%tag,(v,np.arange(len(v),dtype='i')))
            self.site.geom('yard%d'%tag,O,1.,'444444',tag)
        self.mesh('rock',boulder())
        rng=np.random.default_rng(5067)
        for i in range(1234):
            x,y=rng.uniform(-3.,3.),rng.uniform(-1.89,1.9)
            if ((x-.39)**2+1.36*(y-.116)**2)<.924:continue
            r=.008+.169*rng.random()**7
            if y<-.462*x-.24 and x<.8:
                if i%5:continue
                r*=.45
            self.site.geom('rock',V(x,y,.011+r*.45),V(r,r*.794,r*.767),'c5babb',202,
                           Z(rng.uniform(-pi,pi))@Y(rng.uniform(-1.,1.)))
    def mesh(self,name,data):
        v,index=data;g=self.app.ctx
        buf=g.buffer(reserve=64*2048,dynamic=True)
        vao=g.vertex_array(self.prog,[(g.buffer(v),'3f 3f','p','N'),(buf,'3f 3f 3f 3f 4f /i','A','B','C','P','tint')],g.buffer(index))
        self.vbo[name]=buf,vao
    def draw(self,name,rows):
        if name not in self.vbo:self.mesh(name,s.geometry(name))
        buf,vao=self.vbo[name]
        buf.write(np.ascontiguousarray(rows,dtype='f'))
        vao.render(instances=len(rows))
    def frame(self,t):
        app=self.app;g=app.ctx
        g.enable_only(gl.DEPTH_TEST)
        app.aa.use()
        app.aa.clear(.042,0.,0.,0.,depth=1.)
        f=1.-exp(-t*2.581)
        kick=.021*exp(-6.*t)*sin(39.*t)
        eye=V(-.71+.547*f,-1.223+.394*f,5.34-.631*f)
        at=V(-.09+.183*f,.041+kick,.154)
        self.prog['vp'].write(lens(eye,at,app.size[0]/app.size[1],29.37-.87*f))
        self.prog['time']=t
        for name,r in self.site.parts.items():self.draw(name,r)
        actor=s.Scene();actor.clock=44.+.134*t;actor.real=53.5
        self.cast(actor,actor.clock,1,O,yaw=-.015,roll=.0,tilt=.035,stretch=.983,
                  hands=.019,flap=-.063,shut=.8,mouth=.0,smile=.154)
        ar=Z(-.556+.026*f)@X(.046+.063*exp(-4.*t))@np.diag([1.01,1.,.598+.034*exp(-t*4.)])
        center=V(.434,.084+.022*f,.467+kick)
        for name,part in actor.parts.items():
            if not part or 117<=int(part[0][-1])<=119:continue
            r=np.array(part,'f')
            r[:,:9]=(r[:,:9].reshape(-1,3,3)@ar.T).reshape(-1,9)
            r[:,9:12]=r[:,9:12]@ar.T+center
            self.draw(name,r)
        ash=s.Scene()
        for i in range(92):
            age=t+(i*.37)%1.
            x=2.362*sin(i*8.571)+.154*age
            y=1.968*cos(i*6.988)-.303*age-.063*age*age
            z=1.467+.832*sin(i*2.31)-.343*age
            if z<.047 or ((x-.365)**2+1.31*y*y)<.778:continue
            r=.003+.022*(i*.171%1.)**5
            ash.geom('rock',V(x,y,z),V(r,r*.893,r*.468),'ffffff' if i%3 else '282838',211,
                     Y(age*1.727+i)@X(age*2.131+i))
        self.draw('rock',ash.parts['rock'])
        g.copy_framebuffer(app.scene,app.aa)
        app.output.use();g.disable(gl.DEPTH_TEST)
        app.col.use(0);self.quad.render(vertices=3)
        return app.output.read(components=3,alignment=1)
