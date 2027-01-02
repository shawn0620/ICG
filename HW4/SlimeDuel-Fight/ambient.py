"""The small living things that give a background its air, all built by geometry shaders from single points.

Falling leaves and motes of dust drift around the camera (their places are fixed in the world, so the
camera moves through them), birds circle far out over the gorge, and clumps of shrubs ring the arena,
outside the ground the fighters use.
"""
import numpy as np
from slime import gl
import fx, ground

LEAF, MOTE, BIRD, BUSH = 0, 1, 2, 3


def points(kind, n, seed):
    rng = np.random.default_rng(seed)
    a = rng.uniform(0., 1., (n, 4)).astype('f4')
    return np.hstack([a, np.full((n, 1), kind, 'f4')]).astype('f4')


def bushes(seed=5, n=110):
    """Shrubs in loose groups round the rim of the island, in island coordinates."""
    rng = np.random.default_rng(seed); out = []
    while len(out) < n:
        a = rng.uniform(0, 2 * np.pi); r = rng.uniform(.80, .95)
        x, z = np.cos(a) * r * ground.AXES[0], np.sin(a) * r * ground.AXES[1]
        if np.sin(a * 5.3 + 1.) + .6 * np.sin(a * 11.7) < -.1: continue          # gaps between the groups
        if ground.edge_radius(x, z, (0., 0., 0.)) > .955: continue
        out.append((x / ground.AXES[0], rng.uniform(), z / ground.AXES[1], rng.uniform(), BUSH))
    return np.array(out, 'f4')


VS = """#version 330
in vec4 seed;in float kind;out vec4 S;out float K;
void main(){S=seed;K=kind;gl_Position=vec4(0,0,0,1);}"""

GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=56) out;
in vec4 S[];in float K[];uniform mat4 vp;uniform vec3 eye,off,centre,hero_a,hero_b;uniform vec2 axes;uniform float t,calm,flip;
out vec3 P,C,N;out vec2 uv;out float Kd;vec3 nrm=vec3(0,1,0);
float rnd(float a){return fract(sin(a*127.1+311.7)*43758.5453);}
void put(vec3 p,vec2 q,vec3 c){P=p;uv=q;C=c;N=nrm;Kd=K[0];gl_Position=vp*vec4(p.x,p.y*flip,p.z,1);EmitVertex();}
void quad(vec3 c,vec3 a,vec3 b,vec3 col){
 put(c-a-b,vec2(-1,-1),col);put(c+a-b,vec2(1,-1),col);put(c-a+b,vec2(-1,1),col);put(c+a+b,vec2(1,1),col);EndPrimitive();}
// does this point sit between the lens and one of the fighters?
float blocks(vec3 p,vec3 hero){vec3 ab=hero-eye;float u=clamp(dot(p-eye,ab)/max(dot(ab,ab),1e-4),0.,1.);
 return (u<.96&&distance(p,eye+ab*u)<.55+u*.9)?1.:0.;}
// a place fixed in the world, wrapped into a box that travels with the camera
vec3 wrapped(vec3 s,vec3 box,vec3 drift){vec3 w=s*box+drift*t,e=eye+off;return mod(w-e+box*.5,box)-box*.5+e-off;}
void main(){
 vec4 s=S[0];int k=int(K[0]+.5);
 vec3 view0=normalize(vec3(1,0,0));
 if(k==0){                                                              // a leaf, tumbling as it falls
  if(s.w>calm)return;
  vec3 p=wrapped(s.xyz,vec3(34.,13.,34.),vec3(.9+.7*rnd(s.w),-.55-.5*rnd(s.x),.35));
  p+=vec3(sin(t*1.7+s.w*40.),.3*sin(t*2.3+s.x*30.),cos(t*1.3+s.y*40.))*.45;
  if(distance(p,eye)<2.4||blocks(p,hero_a)+blocks(p,hero_b)>0.)return;
  float a=t*(1.6+2.*rnd(s.y))+s.w*20.;
  vec3 ax=normalize(vec3(cos(a),.5*sin(a*.7),sin(a))),ay=normalize(cross(ax,vec3(sin(a*.6),cos(a*.9),.4)));
  float g=rnd(s.z*7.);
  vec3 col=g<.4?vec3(.82,.33,.06):(g<.7?vec3(.80,.55,.10):(g<.86?vec3(.58,.15,.07):vec3(.27,.38,.09)));
  float R=.062+.034*rnd(s.x*3.);
  vec3 n=cross(ax,ay);
  float curl=.38*(rnd(s.z*13.)-.35),fold=.20+.35*rnd(s.y*9.);
  for(int side=0;side<2;side++){                                       // two curved halves joined on the midrib
   float h=side==0?-1.:1.;
   for(int i=0;i<=6;i++){
    float u=float(i)/6.,x=u*2.-1.;
    float w=R*.40*pow(max(sin(3.14159*u),0.),.95)*(1.30-.62*u);   // slender, pointed at both ends
    vec3 mid=p+ax*R*1.18*x+n*R*curl*(x*x-.33);
    nrm=normalize(n-ax*curl*2.*x);put(mid,vec2(x,0.),col);
    nrm=normalize(n-ax*curl*2.*x-ay*h*fold*1.6);put(mid+ay*h*w+n*w*fold,vec2(x,h),col);
   }
   EndPrimitive();
  }
  vec3 foot=p-ax*R*1.18+n*R*curl*.67,end=foot-ax*R*.62+n*R*.14,half_=ay*R*.055;   // the stalk
  nrm=n;put(foot-half_,vec2(0.),col*.6);put(foot+half_,vec2(0.),col*.6);put(end-half_*.6,vec2(0.),col*.6);put(end+half_*.6,vec2(0.),col*.6);EndPrimitive();
 }else if(k==1){                                                        // dust caught in the light
  if(s.w>.35+.65*calm)return;
  vec3 p=wrapped(s.xyz,vec3(30.,11.,30.),vec3(.22,.07,.12));
  p+=vec3(sin(t*.7+s.w*40.),sin(t*.9+s.x*30.),cos(t*.6+s.y*40.))*.5;
  float d=distance(p,eye);if(d<1.6)return;
  vec3 f=normalize(p-eye),a=normalize(cross(f,vec3(0,1,0))),b=cross(a,f);
  float tw=pow(.5+.5*sin(t*(2.+3.*rnd(s.y))+s.w*50.),3.);
  float R=min(.018+.030*rnd(s.z*5.),.0028*d);                          // never a solid-looking ball close to the lens
  quad(p,a*R,b*R,vec3(1.7,1.12,.55)*(.25+.75*tw)*(.35+.65*smoothstep(1.6,6.,d))*(.4+.6*calm));
 }else if(k==2){                                                        // a bird far out, beating its wings
  float flock=floor(s.x*3.);
  float R=62.+flock*17.+9.*s.y,w=(.055+.012*flock)*(flock==1.?-1.:1.);
  float a=flock*2.3+w*t*1.6+s.z*.55;
  vec3 p=centre+vec3(cos(a)*R,13.+flock*5.+4.*s.w+.8*sin(t*.9+s.w*20.),sin(a)*R);
  vec3 fw=normalize(vec3(-sin(a),0,cos(a)))*sign(w),side=normalize(cross(fw,vec3(0,1,0)));
  float beat=sin(t*(7.+2.*s.y)+s.w*30.),glide=smoothstep(-.2,.5,sin(t*.7+s.z*17.));
  float lift=mix(.12,beat*.75,glide);
  float Z=.85+.45*s.y;vec3 up=vec3(0,1,0);
  vec3 ink=vec3(.10,.06,.14);
  for(float e=-1.;e<=1.;e+=2.){
   vec3 root=p+fw*.22*Z,back=p-fw*.20*Z,mid=p+side*e*.75*Z+up*lift*.6*Z,tip=p+side*e*1.55*Z+up*lift*Z*1.15-fw*.38*Z;
   put(back,vec2(0),ink);put(root,vec2(0),ink);put(mid-fw*.14*Z,vec2(0),ink);put(mid+fw*.20*Z,vec2(0),ink);put(tip,vec2(0),ink);EndPrimitive();}
  quad(p,fw*.36*Z,up*.09*Z,ink);
 }else{                                                                 // a shrub: a mound of leaf clusters
  vec3 root=centre+vec3(s.x*axes.x,0.,s.z*axes.y);
  float size=.34+.50*s.y*s.y;
  // a shrub against the lens is only a few huge flat blades: it draws back as the camera comes up to it
  size*=smoothstep(3.2,8.5,distance(root+vec3(0.,.5,0.),eye));
  if(size<.04)return;
  int n=13;
  for(int i=0;i<n;i++){
   float fi=float(i),r1=rnd(s.w*91.+fi),r2=rnd(s.w*37.+fi*3.),r3=rnd(s.y*59.+fi*7.);
   float an=fi*2.39996+s.w*6.,up_=sqrt((fi+.5)/float(n));
   vec3 q=root+vec3(cos(an)*up_*size*1.15,(1.-up_*up_)*size*1.05+.10*size+.12*(r1-.5),sin(an)*up_*size*1.15);
   q.x+=.035*sin(t*2.2+r2*30.)*(1.-up_);
   vec3 f=normalize(q-eye),a=normalize(cross(f,vec3(0,1,0))),b=cross(a,f);
   float R=size*(.40+.22*r3);
   float high=(q.y-root.y)/(size*1.2);
   vec3 col=mix(vec3(.018,.050,.045),mix(vec3(.12,.21,.06),vec3(.34,.25,.05),step(.72,s.y)),clamp(high+.25*(r2-.5),0.,1.));
   quad(q,a*R,b*R,col);
  }
 }
}"""

FS = """#version 330
in vec3 P,C,N;in vec2 uv;in float Kd;out vec4 o;uniform vec3 eye,sun;uniform float dark,t;
""" + fx.NOISE + """
void main(){
 int k=int(Kd+.5);vec3 col=C;
 vec3 view=normalize(eye-P);float back=pow(max(dot(-view,sun),0.),3.);
 if(k==0){                                                   // a leaf: veins, blotches, light through the blade
  vec3 n=normalize(N);if(dot(n,view)<0.)n=-n;
  float rib=1.-smoothstep(.02,.10,abs(uv.y));
  float vein=(1.-smoothstep(.04,.16,abs(fract(uv.x*2.6-abs(uv.y)*1.35)-.5)))*(1.-smoothstep(.55,.95,abs(uv.y)));
  float h=fract(sin(dot(floor(uv*vec2(7.,4.))+C.rg*91.,vec2(12.9898,78.233)))*43758.5453);
  float brown=smoothstep(.55,1.,abs(uv.y)*.7+abs(uv.x)*.35+h*.25);
  vec3 base=mix(C,C*vec3(.52,.36,.30),brown*.75)*(.90+.20*h);
  float dif=max(dot(n,sun),0.),thru=max(dot(-n,sun),0.)*(.35+back);
  col=base*(vec3(.42,.36,.58)+vec3(1.05,.86,.66)*dif)+base*base*vec3(2.4,1.7,.9)*thru;
  col+=vec3(.30,.19,.42)*(.25+pow(1.-abs(dot(n,view)),2.));   // sky light on the blade, so it never reads as a black hole
  col*=1.-.22*vein;col+=base*rib*.22;
  col+=vec3(.9,.75,.6)*pow(max(dot(reflect(-sun,n),view),0.),20.)*.35;
 }else if(k==1){
  float a=exp(-dot(uv,uv)*4.)-.018;if(a<=0.)discard;
  o=vec4(col*a*(1.+2.*back)*(1.-.8*dark),0.);return;
 }else if(k==3){                                             // the cluster is a spray of pointed leaves
  float id=fract(C.g*613.7+C.r*131.3),tone=-1.,along=0.,side_=0.;
  for(int i=0;i<11;i++){float fi=float(i),h=fract(sin(fi*91.7+id*47.3)*43758.5);
   float an=fi*2.39996+id*6.3;vec2 d=vec2(cos(an),sin(an)),c=d*(i<3?.16:.55+.14*h),q=uv-c;
   vec2 l=vec2(dot(q,d),dot(q,vec2(-d.y,d.x)));
   float x=l.x/.42;if(abs(x)<1.&&abs(l.y)<.21*(1.-x*x)){tone=h;along=x;side_=l.y;}}
  if(tone<0.)discard;
  col*=(.62+.80*tone)*(.86+.24*step(0.,side_))*(.88+.18*along);
  col+=vec3(1.1,.62,.20)*smoothstep(-.1,.9,uv.y)*smoothstep(.45,.9,tone)*(.18+.70*back);
  col*=vec3(.90,.88,1.10)+vec3(.45,.18,-.08)*max(uv.y,0.);
 }
 col*=mix(1.,.62,dark);
 float fog=1.-exp(-max(distance(eye,P)-12.,0.)*(k==2?.0050:.0075));
 o=vec4(mix(col,mix(vec3(.72,.46,.62),vec3(.13,.07,.24),dark),fog*.9),1.);}"""


class Ambient:
    def __init__(self, ctx, make_program):
        self.gl = ctx
        self.prog = make_program(VS, FS, GS)
        def bind(data):
            return ctx.vertex_array(self.prog, [(ctx.buffer(data.tobytes()), '4f 1f', 'seed', 'kind')]), len(data)
        self.leaves = bind(points(LEAF, 150, 1))
        self.motes = bind(points(MOTE, 420, 2))
        self.birds = bind(points(BIRD, 27, 3))
        self.shrubs = bind(bushes())

    def _set(self, mat, **values):
        p = self.prog
        p['vp'].write(mat.T.astype('f4').tobytes())
        for name, value in values.items():
            if name in p: p[name] = value

    def scenery(self, mat, eye, off, centre, t, sun, dark, flip=1.):
        """Shrubs round one island; drawn with the landscape, so they take its light and reflect."""
        self._set(mat, eye=eye, off=off, centre=centre, axes=(float(ground.AXES[0]), float(ground.AXES[1])),
                  t=t, sun=sun, dark=dark, flip=flip, calm=1.)
        self.shrubs[0].render(gl.POINTS)

    def solids(self, mat, eye, off, centre, t, sun, dark, calm, heroes):
        """Birds and leaves as solid shapes; drawn with the landscape so they get no drawn outline."""
        self._set(mat, eye=eye, off=off, centre=centre, t=t, sun=sun, dark=dark, calm=calm, flip=1.,
                  hero_a=heroes[0], hero_b=heroes[1])
        self.birds[0].render(gl.POINTS)
        self.leaves[0].render(gl.POINTS)

    def motes_light(self, mat, eye, off, centre, t, sun, dark, calm, heroes, target):
        """The motes of dust, as light added on top."""
        self._set(mat, eye=eye, off=off, centre=centre, t=t, sun=sun, dark=dark, calm=calm, flip=1.,
                  hero_a=heroes[0], hero_b=heroes[1])
        g = self.gl
        g.enable(gl.BLEND); g.blend_func = gl.ONE, gl.ONE, gl.ZERO, gl.ONE
        target.depth_mask = False
        self.motes[0].render(gl.POINTS)
        target.depth_mask = True
        g.disable(gl.BLEND)
