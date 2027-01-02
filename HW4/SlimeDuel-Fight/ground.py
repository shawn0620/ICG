"""The battleground: a stone island in the lake that the fight tears up.

GROUND_GS is where the damage happens. The CPU only sends flat slabs; for every
crater in CRATERS the geometry shader sinks them into a bowl, throws up the rim,
tilts and pulls apart the slabs around it, hurls the innermost ones into the air
and adds the slab sides and the dark bedrock that show through the cracks.
"""
import numpy as np
from math import pi
from fx import NOISE, AERIAL
import world

# x, z (relative to the duel centre), radius, depth, time of impact
CRATERS = [(0.0, 0.0, 4.4, .8, 2.62), (9.2, -.6, 3.8, 1.5, 6.86), (-10.0, .5, 3.4, 1.4, 9.60),
           (-5.3, .25, 3.8, 1.7, 17.31), (-12.3, .4, 3.6, 1.5, 99.), (15.6, -2.8, 4.4, 1.8, 99.),
           (1.0, .5, 10.5, 2.7, 35.23)]
DEEPEST = 3.3
SOLID_UNTIL = 3.449             # story time of the cut that ends the first clash
AXES = (22.5, 13.5)                  # half axes of the island

def edge_radius(x, z, centre):
    dx, dz = (x - centre[0]) / AXES[0], (z - centre[2]) / AXES[1]
    a = np.arctan2(dz, dx)
    return np.hypot(dx, dz) + .05 * np.sin(5 * a + 1.3) + .035 * np.sin(11 * a + .7)

def height(x, z, t, centre):
    """Smooth part of the surface at a world position; used to drop the fighters into the holes."""
    y = 0.
    fx_, fz_, fR, _, ft = CRATERS[-1]
    here = world.place(t)
    for i, (cx, cz, R, deep, t0) in enumerate(CRATERS):
        a = t - t0
        if a <= 0 or world.place(t0) != here: continue
        g = 1 - np.exp(-a * 18)
        if i < len(CRATERS) - 1 and t > ft:
            u = min(max((np.hypot(x - centre[0] - fx_, z - centre[2] - fz_) / fR - .5) / .5, 0.), 1.)
            g *= 1 - (1 - u * u * (3 - 2 * u)) * (1 - np.exp(-(t - ft) * 18))
        d = np.hypot(x - centre[0] - cx, z - centre[2] - cz)
        if d < R: y -= deep * (1 - (d / R) ** 2) * g
        y += deep * .34 * np.exp(-((d - R * 1.08) / (R * .2)) ** 2) * g
    return max(y, -DEEPEST)

def slabs(centre):
    """Triangles of the island: position, centre of the slab they belong to, random id."""
    rng = np.random.default_rng(3)
    step = .46
    xs = np.arange(-AXES[0] * 1.15, AXES[0] * 1.15, step); zs = np.arange(-AXES[1] * 1.15, AXES[1] * 1.15, step)
    X, Z = np.meshgrid(xs + centre[0], zs + centre[2])
    X = X + rng.uniform(-.16, .16, X.shape); Z = Z + rng.uniform(-.16, .16, Z.shape)
    r = edge_radius(X, Z, centre)
    u = np.clip((r - .92) / .12, 0, 1)
    Y = .045 + .025 * np.sin(X * 1.9) * np.sin(Z * 2.3) - .7 * u * u * (3 - 2 * u)
    cell = 1.85
    sx = np.arange(-AXES[0] * 1.2, AXES[0] * 1.2, cell); sz = np.arange(-AXES[1] * 1.2, AXES[1] * 1.2, cell)
    SX, SZ = np.meshgrid(sx + centre[0], sz + centre[2])
    SX = SX + rng.uniform(-.8, .8, SX.shape); SZ = SZ + rng.uniform(-.8, .8, SZ.shape)
    ids = rng.uniform(0, 1, SX.shape)
    def seed(x, z):
        i = int((x - centre[0] + AXES[0] * 1.2) / cell); j = int((z - centre[2] + AXES[1] * 1.2) / cell)
        best = None
        for a in range(max(j - 2, 0), min(j + 3, len(sz))):
            for b in range(max(i - 2, 0), min(i + 3, len(sx))):
                d = (SX[a, b] - x) ** 2 + (SZ[a, b] - z) ** 2
                if best is None or d < best[0]: best = (d, SX[a, b], SZ[a, b], ids[a, b])
        return best[1:]
    out = []
    P = np.stack([X, Y, Z], -1)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            a, b, c, d = P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]
            for tri in ((a, c, b), (a, d, c)):
                m = sum(tri) / 3
                if edge_radius(m[0], m[2], centre) > 1.035: continue
                cx, cz, s = seed(m[0], m[2])
                for q in tri: out.append((*q, cx, cz, s))
    return np.array(out, 'f4')

def grass(centre):
    """Tufts scattered over the island; the grass shader removes the ones inside a crater."""
    rng = np.random.default_rng(11); out = []
    heads = rng.uniform((-AXES[0], -AXES[1]), (AXES[0], AXES[1]), (1500, 2))
    for hx, hz in heads:
        x, z = centre[0] + hx, centre[2] + hz
        r = edge_radius(x, z, centre)
        if r > .93: continue
        near = np.sin(x * .55 + 1.7) * np.sin(z * .8 + .4) + .5 * np.sin(x * .23 - z * .31)
        if near < .25 and r < .72: continue
        for _ in range(int(rng.integers(5, 16))):
            out.append((x + rng.normal(0, .22), .03, z + rng.normal(0, .22), rng.uniform(0, 1)))
    return np.array(out, 'f4')

def uniforms(prog, centre, off=(0., 0., 0.), island=0):
    """Craters of one island, at the place where that island is being drawn."""
    c = np.array([(centre[0] + off[0] + x, centre[2] + off[2] + z, R, t0 if t0 < 99 and world.place(t0) == island else 1e9) for x, z, R, d, t0 in CRATERS], 'f4')
    prog['crat'].write(c.tobytes())
    if 'deep' in prog: prog['deep'].write(np.array([d for *_, d, t0 in CRATERS], 'f4').tobytes())

NC = len(CRATERS)
GROUND_VS = """#version 330
in vec3 pos;in vec2 plate;in float seed;out vec3 vP;out vec2 vC;out float vS;uniform vec3 off;
void main(){vP=pos+off;vC=plate+off.xz;vS=seed;}"""

GROUND_GS = ("""#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=75) out;
in vec3 vP[];in vec2 vC[];in float vS[];
uniform mat4 vp;uniform float t;uniform vec4 crat[%d];uniform float deep[%d];uniform vec3 lensA,lensB;
uniform vec4 peek;                                     // a low point the lens has to see over the rubble, and how strongly
out vec3 P,N;out float K,H;
#define DEEP_ """ + "%.2f" % DEEPEST + """
#define SOLID_ """ + "%.3f" % SOLID_UNTIL + """
""" + NOISE + """
// Rubble standing between the lens and that point settles below the sight line. The squeeze keeps heights in order,
// so the top of a piece stays above its underside, and it depends on the place alone, so shared edges stay joined.
vec3 lower_(vec3 p){
 if(peek.w<=0.)return p;
 vec2 d=peek.xz-lensA.xz;float u=dot(p.xz-lensA.xz,d)/max(dot(d,d),1e-3);
 if(u<.15||u>1.02)return p;
 float wide=.35+1.5*u,side_=distance(p.xz,lensA.xz+d*u);
 float ceil_=mix(lensA.y,peek.y,u),soft=.45,over=p.y-ceil_+soft;
 if(over<=0.)return p;
 float low=ceil_-soft+soft*(1.-exp(-over/soft));
 p.y=mix(p.y,low,peek.w*(1.-smoothstep(wide,wide+1.,side_))*smoothstep(.15,.35,u));
 return p;}
float loose_=0.;                    // set for a thrown piece: its broken faces are marked so no world-fixed beds are painted on it
void put(vec3 p,vec3 n,float k,float h){p=lower_(p);P=p;N=n;K=k>.5&&k<1.5?k+.25*loose_:k;H=h;gl_Position=vp*vec4(p,1);EmitVertex();}
// roughness of broken stone; it depends on the place alone, so faces that share an edge never come apart
vec3 rough_(vec3 p){
 return (vec3(vn(p*1.9),vn(p*1.9+23.),vn(p*1.9+51.))-.5)*.36+(vec3(vn(p*5.3+3.),vn(p*5.3+31.),vn(p*5.3+67.))-.5)*.14;}
vec3 up_(vec3 a,vec3 b,vec3 c){vec3 n=normalize(cross(b-a,c-a)+1e-7);return n.y<0.?-n:n;}
void tri(vec3 a,vec3 b,vec3 c,vec3 n,float k,float h){put(a,n,k,h);put(b,n,k,h);put(c,n,k,h);EndPrimitive();}
// one side of a piece: from the rim a-b down to the rim a2-b2, facing away from "inside"
void side(vec3 a,vec3 b,vec3 a2,vec3 b2,vec3 inside,float h){
 vec3 m=normalize(cross(b-a,a2-a)+1e-7);if(dot(m,(a+b)*.5-inside)<0.)m=-m;
 put(a,m,1.,h);put(b,m,1.,h);put(a2,m,1.,h);put(b2,m,1.,h);EndPrimitive();}
void main(){
 vec2 c=vC[0];float s=vS[0];
 float crack=0.,heat=0.,fly=0.;vec2 away=vec2(0);float power=0.;
 float sink[3];sink[0]=sink[1]=sink[2]=0.;float tilt=0.;vec2 tdir=vec2(0);
 vec3 q[3];q[0]=vP[0];q[1]=vP[1];q[2]=vP[2];
 float last=max(t-crat[%d].w,0.);float keep[3];
 for(int v=0;v<3;v++)keep[v]=1.-(1.-smoothstep(.5,1.,distance(vP[v].xz,crat[%d].xy)/crat[%d].z))*(1.-exp(-last*18.));
 for(int i=0;i<%d;i++){
  float a=t-crat[i].w;if(a<=0.)continue;
  vec2 o=crat[i].xy;float R=crat[i].z,D=deep[i];
  float g=1.-exp(-a*18.);float dc=distance(c,o);
  float zone=(1.-smoothstep(R*1.0,R*1.75,dc));
  vec2 radial=normalize(c-o+1e-3);
  for(int v=0;v<3;v++){
   float d=distance(vP[v].xz,o);
   float w=i<%d?keep[v]:1.;
   if(d<R)sink[v]-=D*(1.-pow(d/R,2.))*g*w;
   sink[v]+=D*.34*exp(-pow((d-R*1.08)/(R*.2),2.))*g*w;
   q[v].xz=mix(q[v].xz,c,.11*zone*g);
  }
  float amp=zone*g*min(D,1.6)*mix(.18,1.,smoothstep(.45,.95,dc/R));
  if(i<%d)amp*=keep[0];
  if(amp>tilt){tilt=amp;tdir=radial;}
  crack=max(crack,zone*g);
  float b=i==3?t-17.91:a;                                          // the roller only crushes until its fuel goes up
  if((i==3||i==6)&&b>0.)heat=max(heat,exp(-b*1.3)*zone);                  // only an explosion leaves stone glowing, not a blow
  if(dc<R*.8&&s>.74&&a<6.&&!(t>crat[%d].w&&distance(c,crat[%d].xy)<crat[%d].z*.5)){away=radial;power=R*(.55+s);fly=a;}
 }
 if(t>crat[3].w&&t<17.96){tilt*=smoothstep(.62,1.08,distance(c,crat[3].xy+vec2(0.,1.))/crat[3].z);if(distance(c,crat[3].xy)<crat[3].z){fly=0.;power=0.;}}
 if(t>crat[%d].w)tilt*=smoothstep(.28,.75,distance(c,crat[%d].xy)/crat[%d].z);
 for(int v=0;v<3;v++){q[v].y+=max(sink[v],-DEEP_);
  q[v].y+=(dot(vP[v].xz-c,tdir)*(s*1.3-.15)*.5+(s-.4)*.3)*tilt;}
 if(crack>=.04){vec3 r_[3];float k0=smoothstep(.04,.55,crack);
  for(int v=0;v<3;v++){r_[v]=vP[v];r_[v].y+=max(sink[v],-DEEP_)-.78;r_[v]+=rough_(vP[v]+5.)*vec3(.5,1.5,.5)*k0;}
  tri(r_[0],r_[1],r_[2],up_(r_[0],r_[1],r_[2]),2.,heat);}                  // broken rock at the bottom of the hole
 vec2 at_=(vP[0].xz+vP[1].xz+vP[2].xz)/3.;                    // every shard of a slab gets its own throw and spin:
 float own=fract(sin(dot(at_,vec2(12.9898,78.233)))*43758.5453);   // shards sharing one would hang there as a lattice
 float own2=fract(own*61.7),own3=fract(own*217.3);
 float v0=(4.+6.*fract(s*7.3))*(.78+.22*own);
 vec3 upv=vec3(0,1,0);                                          // which way the piece's top faces now
 bool solid=t<SOLID_;                           // first clash only: thrown rock stays whole and comes down fast
 float grav=solid?10.:7.;
 if(fly>0.){                                   // the slabs nearest the blow are thrown clear
  loose_=1.;
  float air=v0/grav;float u=min(fly/air,1.);
  vec3 mid=(q[0]+q[1]+q[2])/3.;
  // the floor is cut into long slivers, which would fly as sticks: once airborne each becomes a compact chunk
  float chunk=sqrt(length(cross(q[1]-q[0],q[2]-q[0]))*.5/1.3)*(.55+.55*own2);
  chunk=min(chunk,.36);
  if(solid)chunk*=own<.5?.42:1.22;                  // a few big stones among pebbles, not a crowd of one size
  for(int v=0;v<3;v++){float a_=own*6.2832+float(v)*2.0944+(fract(own*13.7+float(v)*.618)-.5)*.9;
   vec3 round_=mid+vec3(cos(a_),(fract(own2*7.3+float(v)*.37)-.5)*.7,sin(a_))*chunk;
   q[v]=mix(q[v],round_,smoothstep(0.,.12,u));}
  vec3 axis=normalize(vec3(own2-.5,own3-.5,own-.5)+1e-3);float ang=u*(3.+11.*own2);
  vec2 swerve=(vec2(own2,own3)-.5)*.9;
  vec3 lift=vec3((away.x*(.72+.33*own3)+swerve.x*.35)*power*u,max(v0*fly-grav*fly*fly,0.)+.15*u,(away.y*(.72+.33*own3)+swerve.y*.35)*power*u);
  for(int v=0;v<3;v++){vec3 r=q[v]-mid;r=r*cos(ang)+cross(axis,r)*sin(ang)+axis*dot(axis,r)*(1.-cos(ang));q[v]=mid+r+lift;}
  upv=upv*cos(ang)+cross(axis,upv)*sin(ang)+axis*axis.y*(1.-cos(ang));
  vec3 ab=lensB-lensA;vec3 m2=mid+lift;float k=clamp(dot(m2-lensA,ab)/dot(ab,ab),0.,1.);
  if(k<.9&&distance(m2,lensA+ab*k)<2.4+1.4*u||distance(m2,lensA)<6.2*u)return;   // none may tumble right past the lens
 }
 if(crack<.04){vec3 n=loose_>0.?upv:up_(q[0],q[1],q[2]);tri(q[0],q[1],q[2],n,0.,heat);return;}
 float near_=1.-smoothstep(3.6,5.8,distance((q[0]+q[1]+q[2])/3.,lensA));   // a slab right at the lens would fill the frame as one flat wall,
 for(int v=0;v<3;v++)q[v].y-=near_*2.6;                                   // so it settles lower as the camera closes in
 float k=smoothstep(.04,.55,crack);
 float thick=mix(.34+.34*s,min(length(q[1]-q[0])*.62,.42),loose_);      // a thrown piece is a chunk with depth, not a flake
 if(solid&&fly>0.)thick=min(length(q[1]-q[0])*.85,.55);
 // corners and edge middles of the broken piece, each pushed about by the same noise for every face that meets there
 vec3 T[6];vec3 B[6];
 for(int v=0;v<3;v++){int w=v==2?0:v+1;vec3 m0=(vP[v]+vP[w])*.5;
  T[v]=q[v]+rough_(vP[v])*vec3(.62,.12,.62)*k*(1.-.25*loose_);
  T[v+3]=(q[v]+q[w])*.5+rough_(m0)*vec3(.80,.16,.80)*k*(1.-.25*loose_);
  B[v]=T[v]-upv*thick+rough_(vP[v]+11.)*vec3(.9,.7,.9)*k*(1.-.25*loose_);
  B[v+3]=T[v+3]-upv*thick*1.15+rough_(m0+11.)*vec3(1.1,.8,1.1)*k*(1.-.25*loose_);}
 if(solid&&fly>0.){                              // round the outline and hump the top so it reads as a stone
  vec3 ct=(T[0]+T[1]+T[2])/3.,cb=(B[0]+B[1]+B[2])/3.;
  for(int v=0;v<3;v++){float r1=fract(own*7.31+float(v)*.371);
   T[v+3]+=(T[v+3]-ct)*(.50+.45*r1)+upv*thick*(.08+.34*r1);
   B[v+3]+=(B[v+3]-cb)*(.25+.35*r1);
   B[v]=mix(B[v],cb,.16);}}
 vec3 mid=(T[0]+T[1]+T[2])/3.-upv*thick*.5;
 float air=v0/grav;
 float brk=fly>0.&&!solid?clamp((fly/air-.42)/.58,0.,2.2):0.;          // thrown slabs come apart again on the way down
 if(brk<=0.){
  int ids[12]=int[12](0,3,5, 3,1,4, 5,4,2, 3,4,5);
  vec3 pn=loose_>0.?upv:up_(q[0],q[1],q[2]);
  for(int f=0;f<4;f++){vec3 a_=T[ids[f*3]],b_=T[ids[f*3+1]],c_=T[ids[f*3+2]],fn=pn;
   if(loose_>0.){fn=normalize(cross(b_-a_,c_-a_)+1e-7);if(dot(fn,upv)<0.)fn=-fn;}       // each broken facet catches its own light
   tri(a_,b_,c_,fn,loose_>0.?1.:0.,heat);}
  for(int e=0;e<3;e++){int w=e==2?0:e+1;
   vec3 m=normalize(cross(T[w]-T[e],-upv)+1e-4);if(dot(m,T[e+3]-mid)<0.)m=-m;
   put(T[e],m,1.,heat);put(B[e],m,1.,heat);put(T[e+3],m,1.,heat);put(B[e+3],m,1.,heat);put(T[w],m,1.,heat);put(B[w],m,1.,heat);EndPrimitive();}
  if(fly>0.)tri(B[0],B[2],B[1],-upv,1.,heat);
  return;}
 int ids[12]=int[12](0,3,5, 3,1,4, 5,4,2, 3,4,5);
 for(int f=0;f<4;f++){
  int i0=ids[f*3],i1=ids[f*3+1],i2=ids[f*3+2];
  vec3 c0=(T[i0]+T[i1]+T[i2]+B[i0]+B[i1]+B[i2])/6.;
  float r1=fract(s*17.3+float(f)*.371),r2=fract(s*29.1+float(f)*.613);
  vec3 ax=normalize(vec3(r1-.5,r2-.5,fract(r1*7.+r2)-.5)+1e-3);float ang=brk*(2.+7.*r2);
  vec3 go=(c0-mid)*brk*(1.3+1.6*r1)+vec3(0,brk*(.35-.55*brk)*(.4+r2),0);
  vec3 v_[6];
  for(int j=0;j<6;j++){int id=j==0||j==3?i0:(j==1||j==4?i1:i2);
   vec3 base=j<3?T[id]:mix(B[id],c0-upv*thick*1.6,.42);                   // a wedge: narrow and deep underneath
   vec3 r=(base+rough_(base*2.3+float(f))*1.1-c0)*.90;
   r=r*cos(ang)+cross(ax,r)*sin(ang)+ax*dot(ax,r)*(1.-cos(ang));
   vec3 p=c0+r+go;p.y=max(p.y,-DEEP_-.5);v_[j]=p;}
  vec3 in_=(v_[0]+v_[1]+v_[2]+v_[3]+v_[4]+v_[5])/6.;
  vec3 n=normalize(cross(v_[1]-v_[0],v_[2]-v_[0])+1e-7);if(dot(n,v_[0]-in_)<0.)n=-n;
  tri(v_[0],v_[1],v_[2],n,1.,heat);
  side(v_[0],v_[1],v_[3],v_[4],in_,heat);side(v_[1],v_[2],v_[4],v_[5],in_,heat);side(v_[2],v_[0],v_[5],v_[3],in_,heat);
  tri(v_[3],v_[5],v_[4],-n,2.,heat);}
}""") % (NC, NC, NC - 1, NC - 1, NC - 1, NC, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1)

GROUND_FS = """#version 330
in vec3 P,N;in float K,H;out vec4 o;
uniform vec3 eye,sun,glowc;uniform vec4 glow;uniform float dark,t;uniform mat4 sunmap;uniform sampler2D shade,mirror;
uniform vec2 res;uniform vec4 crat[%d];uniform vec3 bodies[2];uniform vec3 off;uniform int kind;uniform sampler2D rockn;
in vec3 O,M;                                 // position and normal in the stone's own frame, so detail rides with flying pieces
""" % NC + NOISE + AERIAL + """
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
// jointed stone: x = distance to the nearest joint, y = random tone of the slab, zw = direction out of the slab
vec4 slabs(vec2 p){
 vec2 i=floor(p),f=fract(p);vec2 mg=vec2(0),mr=vec2(0);float md=8.;
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),r=g+h22(i+g)-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
 float ed=8.;vec2 en=vec2(1,0);
 for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){vec2 g=mg+vec2(x,y),r=g+h22(i+g)-f;vec2 df=r-mr;
  if(dot(df,df)>1e-4){float d=dot(.5*(mr+r),normalize(df));if(d<ed){ed=d;en=normalize(df);}}}
 return vec4(ed,h22(i+mg+7.3).x,en);}

// distance to the nearest fracture minus its half width: negative inside a crack
float hs_(float n){return fract(sin(n*127.1)*43758.5453);}
float fracture(vec2 p){
 float best=1.;
 for(int i=0;i<7;i++){float a=t-crat[i].w;if(a<=0.)continue;
  vec2 r=p-crat[i].xy;float R=crat[i].z,d=length(r);
  float grown=R*2.7*(1.-exp(-a*11.));                                  // the fractures race outward from the blow
  if(d>grown)continue;
  float ang=atan(r.y,r.x),seed=float(i)*13.7;
  float N_=floor(7.+R);
  float cell=floor((ang/6.28318+.5)*N_);
  for(int j=-1;j<=1;j++){
   float id=mod(cell+float(j),N_);float h=hs_(id+seed);
   float a0=((id+.5+(h-.5)*.8)/N_-.5)*6.28318;
   float wob=(vn(vec3(d*1.25,id,seed))-.5)*.85+(vn(vec3(d*4.1,id+7.,seed))-.5)*.30+(vn(vec3(d*13.,id+3.,seed))-.5)*.09;
   float da=mod(ang-a0-wob/(1.+d*.35)+3.14159,6.28318)-3.14159;
   float len=R*(.9+1.7*fract(h*7.3));
   float w=(.020+.008*R)*(1.-smoothstep(len*.15,len,d))*(.45+1.1*vn(vec3(d*2.7,id,seed+1.)))*smoothstep(grown,grown-.9,d);
   if(w>.004)best=min(best,abs(da)*d-w);
   // a branch leaving it
   float bd=R*(.4+.7*fract(h*3.1));
   if(d>bd){float turn=(h>.5?1.:-1.)*(.45+.5*fract(h*11.))*(d-bd)/d;
    float db=mod(ang-a0-wob/(1.+d*.35)-turn+3.14159,6.28318)-3.14159;
    float w2=(.018+.006*R)*(1.-smoothstep(bd,bd+R*.8,d))*smoothstep(grown,grown-.9,d);
    if(w2>.003)best=min(best,abs(db)*d*.85-w2);}}
  // broken rings where the ground folded
  vec2 u=r/max(d,1e-3);
  for(int k=0;k<2;k++){
   float rr=R*(k==0?.52:1.10)+(vn(vec3(u*2.4,seed+float(k)*5.))-.5)*R*.34+(vn(vec3(u*9.,seed+float(k)))-.5)*R*.09
          +(vn(vec3(p*3.5,2.))-.5)*.20;
   float gate=smoothstep(.46,.68,vn(vec3(u*1.9,seed+float(k)*11.)));
   float w=(.014+.005*R)*gate*smoothstep(grown,grown-.9,d);
   if(w>.003)best=min(best,abs(d-rr)-w);}}
 return best;}
uniform vec4 wash;
// three-way projection of the rock normal map over one face (whiteout blend); returns the bent normal
vec3 rockbend(vec3 p,vec3 n,float sc,float k,inout float cav){
 vec3 w=pow(abs(n),vec3(4.));w/=w.x+w.y+w.z;
 vec3 a=texture(rockn,p.zy*sc).xyz*2.-1.,b=texture(rockn,p.xz*sc+.37).xyz*2.-1.,c=texture(rockn,p.xy*sc+.71).xyz*2.-1.;
 cav+=a.z*w.x+b.z*w.y+c.z*w.z;
 a=vec3(a.xy*k+n.zy,abs(a.z)*n.x);b=vec3(b.xy*k+n.xz,abs(b.z)*n.y);c=vec3(c.xy*k+n.xy,abs(c.z)*n.z);
 return normalize(a.zyx*w.x+b.xzy*w.y+c.xyz*w.z);}
// a bend measured in the stone's frame, carried over to the world across the screen derivatives
vec3 carried(vec3 d){
 vec3 ox=dFdx(O),oy=dFdy(O),px=dFdx(P),py=dFdy(P);
 float a=dot(px,px),b=dot(px,py),c=dot(py,py),det=a*c-b*b;
 if(det<=1e-14)return vec3(0);
 float u=dot(d,ox),v=dot(d,oy);
 return (px*(c*u-b*v)+py*(a*v-b*u))/det;}
// while a technique holds the sky, its colour replaces the sunset as the key light
vec3 keyed(vec3 sunlight){return mix(sunlight,wash.rgb*1.45+vec3(.16),wash.a*.88);}
// how far a point is from the border between two neighbouring plates of a cracked surface
float cells_(vec2 p){vec2 c=floor(p),f=p-c;float a=8.,b=8.;
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),h=fract(sin(vec2(dot(c+g,vec2(127.1,311.7)),dot(c+g,vec2(269.5,183.3))))*43758.5453);
  float d=length(g+h-f);if(d<a){b=a;a=d;}else b=min(b,d);}
 return b-a;}
void main(){
 vec3 n=normalize(N);vec3 view=normalize(eye-P);if(dot(n,view)<0.)n=-n;
 vec3 Q=P-off;
 // the meadow follows the same pattern the grass tufts are scattered by
 float meadow=sin(Q.x*.55+1.7)*sin(Q.z*.8+.4)+.5*sin(Q.x*.23-Q.z*.31);
 Q.xz+=float(kind)*37.;float b=fbm(vec3(Q.xz*.9,Q.y*2.));float e=.06;
 meadow=smoothstep(.05,.55,meadow+(vn(vec3(Q.xz*2.3,1.))-.5)*.7+(vn(vec3(Q.xz*7.,3.))-.5)*.35)*(kind==2?0.:1.);
 float top=step(K,.5);
 float px=max(length(fwidth(Q.xz)),1e-4);                                   // size of one pixel on the ground
 vec2 warp=vec2(fbm(vec3(Q.xz*.8,2.)),fbm(vec3(Q.xz*.8,8.)))-.5;
 vec4 big=slabs(Q.xz*.62+warp*.75);                                          // flagstones about a stride wide
 vec4 small_=slabs(Q.xz*1.9+warp*1.6+19.);
 float open_=top*(1.-meadow)*smoothstep(.72,.95,abs(normalize(N).y));
 float wbig=.022+.050*smoothstep(.35,.8,vn(vec3(Q.xz*1.1,5.)));
 float joint=(1.-smoothstep(wbig,wbig+px*.9,big.x))*open_;
 float hair=(1.-smoothstep(.015,.015+px*2.4,small_.x))*smoothstep(.55,.7,vn(vec3(Q.xz*.6,9.)))*open_*(1.-smoothstep(.04,.12,px));
 float bevel=(1.-smoothstep(wbig,wbig+.11,big.x))*open_;
 // grain and relief
 n=normalize(n-vec3(fbm(vec3((Q.xz+vec2(e,0))*.9,Q.y*2.))-b,0.,fbm(vec3((Q.xz+vec2(0,e))*.9,Q.y*2.))-b)*3.4);
 vec2 tiltv=vec2(fract(big.y*7.31),fract(big.y*13.7))-.5;
 n=normalize(n+vec3(tiltv.x,0.,tiltv.y)*.34*open_);                        // every slab settled a little differently
 n=normalize(n+vec3(big.z,0.,big.w)*bevel*.75);                              // rounded shoulders along the joints
 // colour: cool shadowed stone, warm worn faces, soil in the joints
 vec3 dk=vec3(.20,.14,.17),lt=vec3(.50,.36,.31);
 if(kind==1){dk=vec3(.10,.11,.14);lt=vec3(.31,.28,.30);}                     // dark river stone
 if(kind==2){dk=vec3(.34,.13,.08);lt=vec3(.74,.41,.22);}                     // red sandstone
 float tone=clamp((big.y-.5)*.75+(b-.5)*1.3+.5,0.,1.);
 vec3 alb=mix(dk,lt,tone);
 alb=mix(alb,alb*vec3(1.18,.98,.82),smoothstep(.45,.75,fbm(vec3(Q.xz*.23,6.))));
 alb*=.86+.28*vn(vec3(Q.xz*9.,P.y*9.));
 alb*=1.-.20*smoothstep(.62,.8,vn(vec3(Q.xz*3.3,4.)));                       // weather stains
 alb*=1.-.50*joint-.28*hair;
 float lip=smoothstep(wbig,wbig+px*1.5,big.x)*(1.-smoothstep(wbig+.035,wbig+.035+px*1.5,big.x))*open_;
 alb*=1.+.55*lip*max(dot(vec2(big.z,big.w),normalize(sun.xz+1e-4)),0.);      // lit edge of each slab
 // loose pebbles collected in places
 float gravel=smoothstep(.55,.72,vn(vec3(Q.xz*.75,12.)))*top;
 vec2 pc=floor(Q.xz*5.5),pf=fract(Q.xz*5.5);vec2 pr=h22(pc);vec2 pd=pf-.25-.5*pr;float rad=.12+.16*h22(pc+3.).x;
 float peb=(1.-smoothstep(rad-px*5.,rad+px*5.,length(pd)))*gravel*step(.45,pr.y)*(1.-smoothstep(.05,.11,px));
 float psh=(1.-smoothstep(rad*.8,rad*1.5,length(pd+normalize(sun.xz+1e-4)*rad*.6)))*gravel*step(.45,pr.y)*(1.-peb)*(1.-smoothstep(.05,.11,px));
 alb=mix(alb,mix(dk,lt,h22(pc+9.).x)*1.18,peb);alb*=1.-.45*psh;
 n=normalize(mix(n,normalize(vec3(pd.x/rad,.75,pd.y/rad)),peb));
 // chipped, sagging lips along the fractures
 float sdf=1.;vec2 sg=vec2(0);
 if(top>.5){sdf=fracture(P.xz);
  if(sdf<.14){sg=vec2(fracture(P.xz+vec2(.02,0))-sdf,fracture(P.xz+vec2(0,.02))-sdf);sg/=max(length(sg),1e-5);
   float lipw=(1.-smoothstep(.0,.12,sdf));
   n=normalize(n-vec3(sg.x,0.,sg.y)*lipw*(.55+.5*vn(vec3(P.xz*11.,3.))));}}
 float broke=K>.5?1.:.18*smoothstep(.004,.06,1.-abs(N.y)/max(length(N),1e-4));      // tilted pieces show raw stone
 if(broke>0.){vec3 g3=vec3(vn(Q*3.3),vn(Q*3.3+17.),vn(Q*3.3+43.))-.5;vec3 g4=vec3(vn(Q*9.),vn(Q*9.+9.),vn(Q*9.+29.))-.5;
  vec3 g5=vec3(vn(Q*27.),vn(Q*27.+5.),vn(Q*27.+61.))-.5;
  n=normalize(n+(g3*.80+g4*.60+g5*.40*(1.-smoothstep(.02,.06,px)))*broke);}
 // the broken surface of real rock: two scales of the normal map, stronger on raw breaks
 float cav=0.;vec3 m0=normalize(M);
 vec3 bend=(rockbend(O,m0,K>.5?.85:.30,K>.5?1.15:.85,cav)-m0)+(rockbend(O,m0,K>.5?3.1:1.55,.80,cav)-m0)*.75*(1.-smoothstep(.03,.09,px));
 n=normalize(n+carried(bend)*(1.-meadow*top*.8));
 alb*=mix(.66,1.10,smoothstep(.62,.97,cav*.5));                               // crevices hold shadow, worn faces catch light
 // earth and a low cover of leaves under the meadow
 vec3 earth=mix(vec3(.075,.055,.052),vec3(.14,.105,.080),vn(vec3(Q.xz*5.,2.)));
 vec3 cover=mix(vec3(.055,.105,.065),vec3(.20,.24,.075),smoothstep(.35,.7,fbm(vec3(Q.xz*2.6,3.))));
 cover=mix(cover,vec3(.21,.19,.07),smoothstep(.62,.8,vn(vec3(Q.xz*.5,14.))));
 cover*=.7+.6*vn(vec3(Q.xz*14.,1.));
 alb=mix(alb,mix(earth,cover,smoothstep(.3,.75,vn(vec3(Q.xz*4.,7.))+meadow*.35)),meadow*top);
 float moss=smoothstep(.50,.64,fbm(vec3(Q.xz*.55,4.)))*(kind==2?0.:1.)*top;
 alb=mix(alb,vec3(.15,.23,.09)*(.6+b),moss*smoothstep(.16,.02,big.x)*smoothstep(-.35,-.02,P.y));   // moss creeps along the joints
 float loose=step(1.1,K)*step(K,1.4);             // a flying piece cannot wear beds that stay put while it moves
 if(K>.5){float bed=mix(fract(P.y*3.2+b*1.4),.6,loose);float gr_=vn(Q*23.);alb=mix(mix(dk,lt,.62),lt*vec3(1.16,1.05,.92),smoothstep(.45,.75,fbm(Q*2.2)));   // fresh breaks are paler
   alb*=(.82+.30*smoothstep(.3,.7,bed))*(.70+.60*gr_)*(1.-.28*smoothstep(.85,1.,bed));
   alb=mix(alb,dk*.7,(1.-smoothstep(.0,.03,abs(vn(O*4.3)-.5)))*.22);}                                       // faint seams through the block
 float solid_=loose*step(t,SOLID_);
 alb*=mix(1.,.78,loose*(1.-solid_));                                           // thrown pieces keep the floor's own tone
 if(K>1.5)alb=mix(dk,lt,.18)*(.55+.5*vn(Q*7.));
 float steep=(1.-smoothstep(.45,.82,abs(normalize(N).y)))*(1.-loose);                     // a standing face shows its beds and rain grooves
 if(steep>0.){float bed=P.y*2.6+fbm(vec3(P.xz*.55,8.))*2.6,f=fract(bed),layer=vn(vec3(floor(bed)*3.7,.5,.5));
  float groove=smoothstep(.56,.74,vn(vec3((P.x+P.z)*3.4,P.y*.55,(P.x-P.z)*3.4)));
  alb*=mix(1.,mix(.62,1.42,layer)*(1.-.55*smoothstep(.84,.97,f))*(1.+.3*(1.-smoothstep(.02,.14,f)))*(1.-.4*groove),steep);
  n=normalize(n+vec3(0.,(smoothstep(.0,.25,f)-smoothstep(.7,1.,f)-.5)*-.9,0.)*steep+vec3(1.,0.,-1.)*(groove-.3)*.35*steep);}
 float nl=max(dot(n,sun),0.);vec3 sp=(sunmap*vec4(P+n*.3,1)).xyz*.5+.5;float lit=1.;
 if(all(lessThan(abs(sp.xy-.5),vec2(.49)))){lit=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
   lit+=step(sp.z-.0007,texture(shade,sp.xy+vec2(x,y)/1500.).r)/9.;}
 float dif=(smoothstep(.03,.12,nl)*.42+smoothstep(.40,.52,nl)*.40+nl*.30)*(.30+.70*lit);
 vec3 col=alb*(keyed(vec3(1.95,1.12,.70))*dif+vec3(.42,.36,.76)*(.55+.45*n.y)+vec3(.13,.09,.10));
 col+=alb*vec3(.95,.55,.40)*max(dot(n,normalize(vec3(-sun.x,.45,-sun.z))),0.)*(K>.5?.85:.28);   // warm light bounced off the far wall
 col*=1.-.35*joint;                                                          // occlusion deep in the joints
 col*=1.+.1*loose;                                                           // in the open air sky light reaches every side
 for(int i=0;i<2;i++){vec3 d=P-bodies[i];float h=max(-d.y-.7,0.),r2=dot(d.xz,d.xz);   // soft ambient shade, dark where they touch
  float wide=exp(-r2*.55/(1.+h*1.1))*exp(-h*.45),core=exp(-r2*1.7/(1.+h*2.2))*exp(-h*1.5);
  col*=1.-min(.50*wide+.45*core,.80)*(1.-smoothstep(-.65,-.30,d.y));}   // only what lies under the body
 for(int i=0;i<%d;i++){float a=t-crat[i].w;if(a<=0.)continue;          // ground pulverised round the blow
  float d=length(P.xz-crat[i].xy)/crat[i].z;
  float ragged=d+(vn(vec3(P.xz*2.3,1.))-.5)*.55+(vn(vec3(P.xz*7.,4.))-.5)*.22;
  float soot=1.-smoothstep(.05,.62,ragged);col*=1.-.24*soot;
  float powder=smoothstep(.45,.80,ragged)*(1.-smoothstep(1.05,1.75,ragged))*step(-.2,N.y/max(length(N),1e-4)-.5);
  float streaks=smoothstep(.35,.75,vn(vec3(atan(P.z-crat[i].xy.y,P.x-crat[i].xy.x)*11.,d*1.6,3.)));
  col=mix(col,(dot(col,vec3(.3,.55,.15))*.6+.11)*vec3(1.35,1.02,.82)*(.75+.5*vn(vec3(P.xz*19.,2.))),powder*streaks*.62);}
 col*=mix(.68,1.,smoothstep(-1.35,.02,P.y-off.y-(kind>0?-22.:0.)));
 if(K>1.5)col*=.80;                                                    // the sun barely reaches the bottom
 if(K>.5){                                                             // embers glow along the cracks, not as blotches
  col*=.72+.56*(vn(Q*5.3)*.6+vn(Q*17.)*.4);                            // pitted stone, so a broad face never reads flat
  float vein=cells_(Q.xz*2.1+(vec2(vn(Q*3.1),vn(Q*3.1+9.))-.5)*1.1+Q.y*.9)*.45,crack=1.-smoothstep(.003,.018+.055*vn(Q*2.7+2.),vein);   // broken plates
  float seg=smoothstep(.34,.70,vn(Q*4.3+5.)*.65+vn(Q*13.)*.35);   // each fissure burns in broken stretches
  float hot=1.-smoothstep(.000,.016,vein),patch_=.35+.65*smoothstep(.25,.6,vn(Q*1.4+17.));       // some cracks glow, some have cooled
  col*=1.-.45*H*(1.-smoothstep(.02,.09,vein));                        // charred lips either side of a glowing crack
  col+=H*H*H*patch_*(vec3(2.4,.48,.06)*crack*(.06+1.5*seg)*(.45+1.3*vn(Q*9.))+vec3(3.4,2.1,.65)*hot*seg*seg*(.8+1.6*vn(Q*21.))+vec3(.34,.06,.015)*(1.-smoothstep(.01,.13,vein))*vn(Q*13.));}
 for(int i=0;i<2;i++){vec3 d=P-bodies[i];                              // at rest after the fight: a firm shadow where each one sits
  col*=1.-.74*smoothstep(35.9,36.6,t)*exp(-dot(d.xz*vec2(.8,1.),d.xz*vec2(.8,1.))*.48)*(1.-smoothstep(-.65,-.30,d.y));}
 if(K<.5){                                                             // rain pools mirror the fight
  float lo=kind==0?.61:(kind==1?.47:.55);
  float pool=fbm(vec3(Q.xz*(kind==2?.16:.34),9.))+(vn(vec3(Q.xz*3.,9.))-.5)*.035;
  float wet=smoothstep(lo,lo+.018,pool)*(1.-meadow*.85)*smoothstep(.96,.99,N.y/max(length(N),1e-4))*step(-.12,P.y);
  float damp=smoothstep(lo-.10,lo+.02,fbm(vec3(Q.xz*(kind==2?.16:.34),9.)));
  col*=1.-.28*damp;                                                    // soaked stone is darker
  float bank=smoothstep(lo-.012,lo,pool)*(1.-smoothstep(lo+.004,lo+.016,pool))*step(-.12,P.y)*top*(1.-meadow);
  float f=.20+.80*pow(1.-max(dot(n,view),0.),3.);
  vec2 uv=gl_FragCoord.xy/res;uv.y=1.-uv.y;
  vec2 rip=vec2(vn(vec3(Q.xz*5.,t*.9)),vn(vec3(Q.xz*5.+7.,t*.9)))-.5;
  vec3 ref=texture(mirror,uv+vec2(sin(Q.x*7.+t*3.),cos(Q.z*8.+t*2.))*.0025+rip*.022).rgb;
  float deep=smoothstep(lo,lo+.085,pool);                              // the stones show through the shallow rim
  ref=mix(ref,vec3(dot(ref,vec3(.3,.55,.15))),.35);                  // wet stone takes a muted reflection
  vec3 water_=mix(col*.62,col*.24,deep)+ref*(.05+.17*deep+.55*f)*vec3(.82,.90,1.12);
  col=mix(col,water_,wet*.92);
  col+=(vec3(.34,.20,.16)+ref*.25)*bank*(.5+.5*lit)*.45;
  col+=vec3(3.0,1.7,.8)*pow(max(dot(reflect(-view,vec3(0,1,0)),sun),0.),300.)*wet*lit;}
 if(top>.5&&sdf<.0){
  vec2 slide=view.xz/max(view.y,.22);float h=0.;
  for(int i=1;i<=7;i++){float hh=float(i)*.065;
   if(fracture(P.xz-slide*hh)>-hh*.10)break;h=hh;}
  vec2 wn=-sg;                                                        // the wall we see faces into the crack
  float wl=max(dot(normalize(vec3(wn.x,.25,wn.y)),sun),0.)*lit;
  float grain=.6+.8*vn(vec3(P.xz*14.,h*30.));
  vec3 wall=alb*.75*grain*(vec3(.46,.36,.56)*.80+vec3(1.9,1.05,.62)*wl*exp(-h*4.))*exp(-h*3.0);
  float cover=(1.-smoothstep(-px*1.2,0.,sdf))*smoothstep(.78,.95,abs(normalize(N).y));   // on slopes a crack would smear into an ink line
  float warm=0.;for(int i=0;i<%d;i++){float a=t-crat[i].w;float b=i==3?t-17.91:a;if(a>0.&&b>0.&&(i==3||i==6))warm=max(warm,exp(-b*3.2)*(1.-smoothstep(.2,1.1,length(P.xz-crat[i].xy)/crat[i].z)));}
  wall+=vec3(2.6,.72,.12)*warm*smoothstep(.12,.42,h);                 // heat left deep in the rock for a moment
  col=mix(col,wall,cover);}
 vec3 l=glow.xyz-P;float d=length(l);
 col+=alb*glowc*glow.w*max(dot(n,l/d),0.)*14./(2.+d*d*.25);
 col*=mix(1.,.42,dark);
 o=vec4(aerial(col,eye,P,P.y-off.y-22.*float(kind>0),sun,dark),1);}""".replace('%d', str(NC))


# the slabs never leave the world frame, so their shader reads it directly (the slab geometry shader has no room for more)
GROUND_FS = GROUND_FS.replace("#version 330\n", "#version 330\n#define SOLID_ %.3f\n" % SOLID_UNTIL, 1)
RUBBLE_FS = GROUND_FS
GROUND_FS = GROUND_FS.replace("in vec3 O,M;", "#define O P\n#define M N\n//")


def rubble(centre):
    """Stones thrown out of every crater: where each starts, where it comes to rest, its size and which blow threw it."""
    rng = np.random.default_rng(23); out = []
    for i, (cx, cz, R, deep, t0) in enumerate(CRATERS):
        if t0 >= 99: continue
        for _ in range(int(R * R * 10)):
            ang = rng.uniform(0, 2 * pi)
            far = R * rng.uniform(0, 1) ** .62 * (1.0 if rng.uniform() < .72 else 1.9)
            x, z = centre[0] + cx + np.cos(ang) * far, centre[2] + cz + np.sin(ang) * far
            if edge_radius(x, z, centre) > .97: continue
            size = .04 + .13 * rng.uniform() ** 2.6 + (.26 if rng.uniform() < .05 else 0.)
            a0 = ang + rng.uniform(-.4, .4); r0 = R * .35 * rng.uniform()
            y = height(x, z, t0 + 2.5, centre) + size * .45
            out.append((centre[0] + cx + np.cos(a0) * r0, centre[2] + cz + np.sin(a0) * r0, x, y, z,
                        size, rng.uniform(0, 1), float(i), .5 + 3.8 * rng.uniform() * max(1 - far / (R * 2.), .12)))
    return np.array(out, 'f4')

RUBBLE_VS = """#version 330
in vec3 mp;                                             // one corner of a broken-rock model
in vec2 from_;in vec3 rest;in float size,seed,which,apex;out vec3 W,O_,E_,E;flat out int gone;uniform vec3 off;
uniform vec3 lensA,lensB;                              // camera and what it looks at
uniform vec3 bodyA,bodyB;                              // where the two fighters are
uniform vec4 clear_[26];                               // others whose faces no stone may cross: place and radius
uniform float t;uniform vec4 crat[%d];
void main(){
 float s=seed;int i=int(which+.5);float a=t-crat[i].w;
 vec3 A=vec3(from_.x,0.,from_.y)+off,B=rest+off;
 gone=(a<=0.||(i<%d&&t>crat[%d].w&&distance(B.xz,crat[%d].xy)<crat[%d].z))?1:0;     // not thrown yet, or swept away
 float T=.30+.36*sqrt(apex);float u=clamp(a/T,0.,1.);
 vec3 c=mix(vec3(A.x,B.y+.2,A.z),B,1.-pow(1.-u,1.6));
 c.y+=4.*apex*u*(1.-u)+(u>=1.?max(0.,sin((a-T)*11.))*exp(-(a-T)*7.)*apex*.12:0.);    // lands, hops once, settles
 float room=1.;                                                            // stones shrink away, never pop
 for(int k=0;k<2;k++){vec3 h=c-(k==0?bodyA:bodyB);                       // they do not come to rest on a fighter
  float near_=smoothstep(1.8+size,2.5+size,length(h.xz));
  room*=max(near_,max(1.-smoothstep(-.8,-.55,h.y),smoothstep(2.4,2.8,h.y)));}
 vec3 q=c-lensA,v=lensB-lensA;float ql=length(q);
 if(dot(q,v)>0.){float perp=length(cross(q,normalize(v)))-(ql*.24+size);      // no boulder across a close-up
  room*=max(smoothstep(0.,.6,perp),max(smoothstep(7.,9.,ql),smoothstep(.90,1.02,ql/max(length(v),1e-3))));}
 for(int k=0;k<26;k++){if(clear_[k].w<=0.)continue;
  vec3 to=clear_[k].xyz-lensA;float d=max(length(to),1e-3);vec3 dir=to/d,h=c-lensA;float along=dot(h,dir);
  if(along<=0.||along>d+1.)continue;
  float perp=length(h-dir*along)-clear_[k].w*min(along/d,1.);
  room*=smoothstep(size*1.2,size*1.2+.5,perp);}
 if(room<.04) gone=1;
 vec3 ax=normalize(vec3(fract(s*3.1)-.5,fract(s*9.7)-.5,fract(s*5.3)-.5)+1e-3);
 float ang=s*6.28+(1.-u)*(6.+14.*fract(s*11.));
 // every stone its own proportions and lumps, from the one model
 vec3 m=mp*(1.+.30*sin(mp.yzx*2.6+vec3(s*40.,s*71.,s*23.)));
 vec3 shape=vec3(1.30,.70,.95)*(.65+.75*vec3(fract(s*71.),fract(s*83.),fract(s*97.)));
 vec3 r=m*shape*size*room;
 vec3 e=normalize(m/(shape*shape));                                          // rounded direction of the stone here
 O_=r+vec3(s*13.,s*29.,s*47.);E_=e;
 r=r*cos(ang)+cross(ax,r)*sin(ang)+ax*dot(ax,r)*(1.-cos(ang));
 E=e*cos(ang)+cross(ax,e)*sin(ang)+ax*dot(ax,e)*(1.-cos(ang));
 W=c+r;gl_Position=vec4(W,1.);}"""
RUBBLE_GS = """#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=3) out;
in vec3 W[],O_[],E_[],E[];flat in int gone[];uniform mat4 vp;
out vec3 P,N,O,M;out float K,H;
void main(){
 if(gone[0]==1)return;
 vec3 n=normalize(cross(W[1]-W[0],W[2]-W[0])+1e-9);
 vec3 m=normalize(cross(O_[1]-O_[0],O_[2]-O_[0])+1e-9);
 for(int k=0;k<3;k++){P=W[k];O=O_[k];
  N=normalize(mix(n,dot(E[k],n)<0.?-E[k]:E[k],.28));M=normalize(mix(m,dot(E_[k],m)<0.?-E_[k]:E_[k],.28));
  K=1.;H=0.;gl_Position=vp*vec4(P,1.);EmitVertex();}
 EndPrimitive();}"""
RUBBLE_VS = RUBBLE_VS % (NC, NC - 1, NC - 1, NC - 1, NC - 1)
