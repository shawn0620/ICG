import numpy as np
from math import sin,cos,pi
def v(*a): return np.array(a,'f8')
def norm(a): return a/max(np.linalg.norm(a),1e-8)
# ---------------------------------------------------------------- shaders
NOISE = """
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+1.),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s;}
"""
AERIAL = """
// Aerial perspective: blue-violet haze with distance, golden toward the sun, thicker in the low valleys.
vec3 aerial(vec3 col,vec3 eye,vec3 P,float worldY,vec3 sun,float dark){
 vec3 d=P-eye;float dist=length(d);vec3 dir=d/max(dist,1e-4);
 float low=exp(-max(worldY+22.,0.)*.13)+exp(-abs(worldY)*.45)*.25;
 float f=1.-exp(-max(dist-12.,0.)*(.0030+.0042*low));
 float s=max(dot(dir,sun),0.);
 vec3 haze=mix(vec3(.46,.40,.66),vec3(.86,.52,.55),smoothstep(-.1,.6,s));
 haze=mix(haze,vec3(1.45,.80,.40),pow(s,5.));
 haze=mix(haze,vec3(.13,.07,.24),dark);
 return mix(col,haze,f*.93);}
"""

# Rock: every input triangle becomes a closed prism, so a shattered pillar has
# solid chunks. All triangles of one chunk share a centre and fly together.
ROCK_VS = """#version 330
in vec3 pos,nrm,chunk;in float seed,cap;in vec4 axis;out vec3 vP,vN,vC;out float vS,vK;out vec4 vA;uniform vec3 off;
void main(){vP=pos-off;vN=nrm;vC=chunk-off;vS=seed;vK=cap;vA=vec4(axis.xyz-off,axis.w);}   // axis: x, top, z, radius of the column"""
ROCK_GS = """#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=72) out;
in vec3 vP[],vN[],vC[];in float vS[],vK[];in vec4 vA[];
uniform mat4 vp;uniform float t;uniform vec4 blast[14];uniform float reach_[14];uniform float flip;uniform vec3 lensA,lensB;uniform vec4 cutm;uniform float cuth;
uniform vec3 off;
out vec3 P,N;out float K,H,Hot;
""" + NOISE + """
// how far broken stone sticks out at a point: it depends on the place alone, so shared edges never open
vec3 rough_(vec3 p){vec3 q=p+off;
 vec3 d=(vec3(vn(q*.85),vn(q*.85+31.),vn(q*.85+57.))-.5)*.62+(vec3(vn(q*2.3+7.),vn(q*2.3+19.),vn(q*2.3+43.))-.5)*.20;
 d.y*=.30;return d;}
vec3 rot(vec3 p,vec3 a,float g){return p*cos(g)+cross(a,p)*sin(g)+a*dot(a,p)*(1.-cos(g));}
// a column close to the lens is cut much finer and carved: hard beds standing proud as broken shelves, upright
// fissures, knobs and chips. Like rough_ it depends on the place alone, and it fades out toward the rim of the cap
vec3 carve_(vec3 p){
 float keep=(1.-smoothstep(9.,19.,distance(p,lensA)))*smoothstep(0.,1.4,vA[0].y-p.y);
 if(keep<=0.)return vec3(0);
 vec3 q=p+off;vec2 radial=p.xz-vA[0].xz;vec3 dir=vec3(radial.x,0,radial.y)/max(length(radial),1e-3);
 float bed=q.y*1.25+vn(q*.7)*1.7+vn(q*2.3)*.45,f=fract(bed);
 float shelf=smoothstep(.40,.80,f)*(1.-smoothstep(.90,1.,f))*smoothstep(.25,.65,vn(q*.9+vec3(0.,floor(bed)*5.3,0.)));
 float fissure=1.-smoothstep(.0,.11,abs(vn(q*vec3(1.15,.14,1.15)+vec3(3.1,0.,7.7))-.5));
 // blocks: the face has broken away in steps, flat fronts with short steep sides between them
 float bk=vn(q*vec3(1.5,2.2,1.5)+5.)*5.;bk=(floor(bk)+smoothstep(.36,.64,fract(bk)))/5.-.5;
 float d=shelf*.20-.06-fissure*.30+bk*.55+abs(vn(q*5.3+9.)-.5)*.14;
 // one that sweeps past the lens is all outline: stacked shelves would read as saw teeth, so it gets uneven
 // boulders of several sizes with only a trace of the bedding
 if(vK[0]<-.6&&vK[0]>-1.5)d=shelf*.06-.04-fissure*.20+bk*.16+(vn(q*.55+2.)-.5)*.50+(vn(q*1.35+6.)-.5)*.24+abs(vn(q*3.1+9.)-.5)*.16;
 return dir*d*keep;}
vec3 out_[6];
void face(int a,int b,int c,float k){
 vec3 n=normalize(cross(out_[b]-out_[a],out_[c]-out_[a])+1e-6);
 int ids[3]=int[3](a,b,c);
 for(int i=0;i<3;i++){P=out_[ids[i]];N=n;K=k;gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
 EndPrimitive();}
void tri_(vec3 a,vec3 b,vec3 c,float k){vec3 n=normalize(cross(b-a,c-a)+1e-6);
 vec3 q[3]=vec3[3](a,b,c);
 for(int i=0;i<3;i++){P=q[i];N=n;K=k;gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
 EndPrimitive();}
vec3 h3(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx)-.5;}
void main(){
 vec3 c=vC[0];float s=vS[0];float age=0.;vec3 vel=vec3(0);Hot=0.;
 // a column standing between the camera and the fighters steps aside as a whole: cutting single blocks out of it
 // would leave square holes. -1: rocks meant to cross the lens
 vec3 ab=lensB-lensA;float u=clamp(dot(vA[0].xz-lensA.xz,ab.xz)/max(dot(ab.xz,ab.xz),1e-4),0.,.82);
 vec3 sight=lensA+ab*u;
 if((vK[0]>-.5||vK[0]<-1.5)&&distance(sight.xz,vA[0].xz)<vA[0].w*.95+1.1&&sight.y<vA[0].y+1.)return;
 if(vK[0]<-.6&&vK[0]>-.9&&t>=21.45)return;                                             // -.8: a passing rock, gone at the next cut so the wind wheel does not saw through it
 if(vK[0]<-1.5&&t<21.45)return;                                                        // -2: peaks that only stand once the chase has arrived
 for(int i=0;i<14;i++){
  float d=distance(c,blast[i].xyz);float reach=reach_[i];
  float a=t-blast[i].w-d/26.;
  if(a>0.&&d<max(reach*.86,reach-1.2)&&a>age){                      // the pieces at the very edge stay standing, to be broken off unevenly per pixelage=a;Hot=blast[i].w>33.9?1.:0.;          // only the energy techniques leave the stone burning
   vec3 dir=normalize(c-blast[i].xyz+vec3(0,.6,0));
   vel=dir*(16.*(1.-d/reach)+3.+5.*s)+vec3(0,4.*s,0);}}
 vec3 axis=normalize(vec3(s-.5,fract(s*7.)-.5,fract(s*13.)-.3));
 vec3 move=vel*(1.-exp(-1.6*age))/1.6+vec3(0,-4.5*age*age,0);
 float ang=age*(3.+9.*s);
 if(t>cutm.w&&distance(c.xz,cutm.xy)<cutm.z&&c.y>cuth+.38*(c.x-cutm.x)){  // the top half slides off
  float u=t-cutm.w;move+=normalize(vec3(-1,-.38,.3))*min(u*u*75.+u*16.,19.);H=max(.001,u*.5);}
 // a thrown block breaks up as it goes: it falls in on its own centre, and the finest of it is lost in the dust
  float crumb=mix(.80,.36,smoothstep(.0,.16,age))*(1.-smoothstep(.45,1.3,age));
  for(int i=0;i<3;i++){
  vec3 top=vP[i];vec3 back=vP[i]-vN[i]*(.25+.35*s);
  float shrink=age>0.?.92*crumb:1.;
  vec3 a0=rot((top-c)*shrink,axis,ang),a1=rot((back-c)*shrink,axis,ang);
  out_[i]=c+a0+move;
  out_[i+3]=c+a1+move;}
 H=age;
 if(age>0.){
  // a thrown piece is a stone of its own: a lumpy closed rock where the facet was, never a crumpled sheet. Its
  // outward face keeps the skin of the column (turf included); every other face is freshly broken stone
  vec3 fn=cross(vP[1]-vP[0],vP[2]-vP[0]);float span=sqrt(length(fn));fn=normalize(fn+1e-6);
  if(dot(fn,vN[0]+vN[1]+vN[2])<0.)fn=-fn;
  vec3 mid=(vP[0]+vP[1]+vP[2])/3.;
  float rad=span*.54*crumb;
  if(rad<.02)return;
  vec3 ex=normalize(cross(fn,abs(fn.y)<.9?vec3(0,1,0):vec3(1,0,0))),ey=cross(fn,ex);
  vec3 at=c+rot((mid-fn*span*.22-c)*.92*crumb,axis,ang)+move;
  vec3 q_[14];
  for(int v=0;v<14;v++){
   vec3 d=v<8?vec3((v&1)!=0?1.:-1.,(v&2)!=0?1.:-1.,(v&4)!=0?1.:-1.)*.64
      :vec3(v/2==4?1.:0.,v/2==5?1.:0.,v/2==6?1.:0.)*((v&1)!=0?.98:-.98);
   d+=h3(mid*3.1+float(v)*1.7)*.62;
   d*=vec3(1.18,1.,.72+.28*fract(s*5.+mid.x));
   q_[v]=at+rot((ex*d.x+ey*d.y+fn*d.z)*rad,axis,ang);}
  for(int f=0;f<6;f++){
   int ax=f/2,sg=f&1,b1=(ax+1)%3,b2=(ax+2)%3;
   int q0=sg<<ax,q1=q0|(1<<b1),q2=q1|(1<<b2),q3=q0|(1<<b2);
   int ids[4]=int[4](q0,q1,q2,q3);int hub=8+f;
   float k_=(ax==2&&sg==1)?vK[0]:2.;
   for(int e=0;e<4;e++){
    vec3 a_=q_[ids[e]],b_=q_[ids[(e+1)&3]],h_=q_[hub];
    vec3 n_=normalize(cross(a_-h_,b_-h_)+1e-6);
    if(dot(n_,h_-at)<0.)n_=-n_;
    vec3 tri3[3]=vec3[3](h_,a_,b_);
    for(int i=0;i<3;i++){P=tri3[i];N=n_;K=k_;gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
    EndPrimitive();}}
  return;}
 else{vec3 nf=normalize(cross(out_[1]-out_[0],out_[2]-out_[0])+1e-6);
  if(dot(nf,vN[0]+vN[1]+vN[2])<0.)nf=-nf;
  // every facet of one column is cut the same number of times, so neighbouring edges always meet
  int m=distance(lensA.xz,vA[0].xz)-vA[0].w<20.?7:3;
  vec3 t1=normalize(out_[1]-out_[0]+1e-6),t2=cross(nf,t1);
  vec3 q_[36];
  for(int r=0;r<=m;r++)for(int c_=0;c_<=m-r;c_++){
   float w2=float(r)/float(m),w1=float(c_)/float(m);vec3 p=out_[0]*(1.-w1-w2)+out_[1]*w1+out_[2]*w2;
   q_[r*(m+1)-r*(r-1)/2+c_]=p+rough_(p-move)+carve_(p-move);}
  for(int r=0;r<m;r++){int lo=r*(m+1)-r*(r-1)/2,hi=(r+1)*(m+1)-(r+1)*r/2,n_=m-r;
   for(int c_=0;c_<=n_;c_++){
    for(int k=0;k<(c_<n_?2:1);k++){
     float w2=float(r+k)/float(m),w1=float(c_)/float(m);
     P=q_[(k==0?lo:hi)+c_];
     // the smooth form of the column, roughened by the break of this small facet
     vec3 sn=normalize(vN[0]*(1.-w1-w2)+vN[1]*w1+vN[2]*w2);
     vec3 nn=normalize(mix(nf,sn,.62)+rough_(P-move+sn*.3)*.5-rough_(P-move-sn*.3)*.5);
     if(m>3){vec3 at=out_[0]*(1.-w1-w2)+out_[1]*w1+out_[2]*w2-move;float e=.07;
      float h1=dot(carve_(at+t1*e)-carve_(at-t1*e),nf),h2=dot(carve_(at+t2*e)-carve_(at-t2*e),nf);
      nn=normalize(nn-(t1*h1+t2*h2)*(.30/(2.*e)));}
     N=nn;K=vK[0];gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}}
   EndPrimitive();}}
}"""
# Chiselled rock: each cell of stone is a flat plane with its own slant, parted by thin dark joints.
CHISEL = """
vec3 hash33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
vec4 chisel(vec3 p){vec3 c=floor(p-.5);float f1=9.,f2=9.;vec3 tilt=vec3(0);
 for(int i=0;i<8;i++){vec3 g=c+vec3(i&1,(i>>1)&1,(i>>2)&1);vec3 r=g+.22+.56*hash33(g)-p;float d=dot(r,r);
  if(d<f1){f2=f1;f1=d;tilt=hash33(g+17.)-.5;}else if(d<f2)f2=d;}
 return vec4(tilt,sqrt(f2)-sqrt(f1));}
"""

# the grass on top of a pillar; rockbreak swaps this for its own broken stone
TURF = """ if(K>.5&&K<1.5){                                            // turf: tufts, blades, dry patches and torn soil
  float tuft=fbm(W*2.3),sharp=1.-smoothstep(.015,.09,px);
  float blade=vn(vec3(W.x*19.+vn(W*5.)*3.,W.y*4.,W.z*7.))*.55+vn(vec3(W.x*9.,W.y*6.,W.z*27.+vn(W*6.)*3.))*.45;
  vec3 turf=mix(vec3(.030,.070,.050),vec3(.17,.24,.085),smoothstep(.34,.66,tuft));
  turf=mix(turf,vec3(.34,.30,.12),smoothstep(.58,.82,vn(W*1.1+4.))*.7);
  turf*=mix(1.,.30+1.45*smoothstep(.25,.75,blade),sharp);
  float soil=smoothstep(.60,.74,vn(W*1.5+2.)*.75+vn(W*6.)*.25);
  alb=mix(turf,alb*(.75+.5*vn(W*13.)),soil);ao*=mix(1.,.55+.75*blade,sharp);}
"""
TORN = """
  // what is left standing round a blast ends in a broken rim, not in the straight edges and points of its big facets
  if(H<=0.)for(int i=0;i<14;i++){float d_=distance(P,blast[i].xyz);
    if(t-blast[i].w-d_/26.>0.&&d_<reach_[i]+.15+(vn(P*1.7+off)-.5)*1.3+(vn(P*5.+off)-.5)*.5)discard;}"""
ROCK_FS = """#version 330
in vec3 P,N;in float K,H;out vec4 o;in float Hot;uniform vec3 eye,sun;uniform vec4 glow;uniform vec3 glowc;uniform float dark;uniform mat4 sunmap;uniform sampler2D shade,rockn;uniform vec3 off;
uniform float t;uniform vec4 blast[14];uniform float reach_[14];
""" + NOISE + AERIAL + CHISEL + """
// height of weathered stone: ridged noise over five octaves, each dropped once it is finer than a pixel
float stone_(vec3 p,float px){vec3 q=p*vec3(1.,1.45,1.);float h=0.,a=.52,f=.62;
 for(int i=0;i<5;i++){float fade=1.-smoothstep(.16,.55,px*f);if(fade<=0.)break;
  float r=1.-abs(vn(q*f+float(i)*7.31)*2.-1.);h+=a*mix(.5,r*r,fade);a*=.55;f*=2.17;}
 return h;}
vec3 bumps(vec3 W,vec3 tw,float k){
 vec2 x=texture(rockn,W.zy*k).rg*2.-1.,y=texture(rockn,W.xz*k).rg*2.-1.,z=texture(rockn,W.xy*k).rg*2.-1.;
 return vec3(0.,x.y,x.x)*tw.x+vec3(y.x,0.,y.y)*tw.y+vec3(z.x,z.y,0.)*tw.z;}
uniform vec4 wash;
// while a technique holds the sky, its colour replaces the sunset as the key light
vec3 keyed(vec3 sunlight){return mix(sunlight,wash.rgb*1.45+vec3(.16),wash.a*.88);}
uniform float mirrorcut;             // set while the reflection is drawn: what is under the water must not hide what stands in it
void main(){""" + TORN + """
 if(mirrorcut>.5&&P.y<-.12)discard;
 vec3 n=normalize(N);vec3 view=normalize(eye-P);if(dot(n,view)<0.)n=-n;
 vec3 ng=n;vec3 W=P+off;float e=.04;float b=fbm(W*.8);
 vec3 fl=normalize(cross(dFdx(P),dFdy(P)));if(dot(fl,view)<0.)fl=-fl;       // the flat of the broken face itself
 float px=length(fwidth(W));e=max(px*.7,.025);
 vec3 tw=pow(abs(n),vec3(4.));tw/=tw.x+tw.y+tw.z;
 // relief: the slope of the height field, then photographed grain at two sizes
 float h0=stone_(W,px);
 vec3 grad=(vec3(stone_(W+vec3(e,0,0),px),stone_(W+vec3(0,e,0),px),stone_(W+vec3(0,0,e),px))-h0)/e;
 grad-=ng*dot(grad,ng);
 n=normalize(n-grad*.36);
 n=normalize(n+bumps(W,tw,.13)*.20+bumps(W,tw,.53)*.11*(1.-smoothstep(.02,.09,px)));
 float close_=1.-smoothstep(55.,130.,length(P-eye));
 // fractures: wandering, branching lines that start, thin out and die, never closing into tiles
 vec3 jw=W+(vec3(vn(W*1.7),vn(W*1.7+5.),vn(W*1.7+11.))-.5)*.9+(vec3(vn(W*5.),vn(W*5.+5.),vn(W*5.+11.))-.5)*.22;
 float f1=vn(jw*vec3(.95,.34,.95))*.75+vn(jw*vec3(2.4,1.1,2.4))*.25;
 float f2=vn(jw*vec3(2.1,1.0,2.1)+17.)*.72+vn(jw*vec3(5.5,3.2,5.5))*.28;
 float w1=max(fwidth(f1),1e-4),w2=max(fwidth(f2),1e-4);
 float joint=(1.-smoothstep(.004,.004+w1*1.3,abs(f1-.56)))*smoothstep(.46,.72,vn(W*.55+3.))*.80
   +(1.-smoothstep(.003,.003+w2*1.3,abs(f2-.44)))*smoothstep(.55,.78,vn(W*1.3+9.))*.42*close_;
 float ao=mix(.42,1.12,smoothstep(.18,.72,h0))*(1.-.35*joint);
 // broad beds of stone, a few units thick, each with its own tone, painted with soft brush edges
 float wy=W.y*.36+1.1*vn(W*.21)+.22*vn(W*1.3);float fw=clamp(fwidth(wy),1e-3,.5);
 float hb=fract(sin(floor(wy)*12.9898)*43758.5453),hn=fract(sin((floor(wy)+1.)*12.9898)*43758.5453);
 float strata=mix(hb,hn,smoothstep(.82-fw,1.,fract(wy)));
 float thin=(1.-smoothstep(.015,.015+fw,abs(fract(wy*2.7+.3*vn(W*.6))-.5)))*(1.-smoothstep(.1,.3,fw))*step(.5,vn(W*.5+3.));
 // vertical joints and the dark tongues rain has drawn down the face
 float cv=vn(vec3(W.x*.95,W.y*.09,W.z*.95)+(vn(W*2.2)-.5)*.34+(vn(W*6.1)-.5)*.10);float cw=fwidth(cv)*1.5;
 float crack=(1.-smoothstep(.014,.014+cw,abs(cv-.5)))*smoothstep(.3,.6,vn(W*.35+7.))*(1.-smoothstep(.55,.8,abs(ng.y)));
 crack*=smoothstep(.34,.56,vn(W*vec3(1.1,1.7,1.1)+21.));                       // each joint runs a short way, then dies
 float streak=smoothstep(.50,.80,vn(vec3(W.x*1.6,W.y*.11,W.z*1.6))*.7+vn(vec3(W.x*4.2,W.y*.3,W.z*4.2))*.3)*(1.-smoothstep(.4,.75,abs(ng.y)));
 float patch_=fbm(W*.27+11.);
 vec3 alb=mix(vec3(.17,.11,.15),vec3(.34,.22,.22),smoothstep(.15,.85,strata*.7+b*.3));
 alb=mix(alb,vec3(.40,.27,.21),smoothstep(.52,.68,patch_)*.7);
 float red=smoothstep(-38.,-52.,W.x);
 vec3 sand=mix(vec3(.36,.12,.085),vec3(.54,.21,.12),smoothstep(.2,.45,strata));
 sand=mix(sand,vec3(.66,.34,.19),smoothstep(.55,.75,strata));
 sand=mix(sand,vec3(.76,.51,.33),smoothstep(.86,.94,strata)*.8);
 alb=mix(alb,sand*(.90+.20*b),red);
 alb*=1.-.18*thin-.34*crack-.20*streak;
 alb*=(1.-.30*joint*(1.-smoothstep(.6,.9,abs(ng.y))))*(.90+.20*vn(W*1.9))*(.80+.40*vn(W*7.3));
 float level=length(vec2((W.x+5.)/1.25,W.z))<47.?0.:-22.;
 alb=mix(alb,vec3(.10,.17,.09),smoothstep(.55,.9,n.y)*smoothstep(.42,.62,fbm(W*.9))*(1.-red));
 alb*=mix(.42,1.,smoothstep(.05,1.3,W.y-level));
""" + TURF + """ if(K>1.5)alb*=.62;
 // a face that fills the frame: layered ledges with a lit lip and a shadowed underside, and pitted stone between them
 float shut=1.-smoothstep(8.,24.,length(P-eye));
 float calm_=K<-.5&&K>-1.5?.35:1.;
 if(shut>0.&&K<.5){
  float bed=W.y*1.25+vn(W*.7)*1.7+vn(W*2.3)*.45+(vn(W*7.5)-.5)*.26+(vn(W*19.)-.5)*.11;float f=fract(bed);
  float keep_=smoothstep(.28,.62,vn(W*.9+vec3(0.,floor(bed)*5.3,0.)))*(1.-smoothstep(.55,.8,abs(ng.y)));   // ledges break off, never full rings
  float lip=smoothstep(.66,.87,f)*(1.-smoothstep(.87,.89,f))*keep_,under=(1.-smoothstep(.0,.22,f))*keep_;
  float bed2=W.y*4.3+vn(W*1.9)*1.6+vn(W*5.5)*.6+(vn(W*17.)-.5)*.45,g=fract(bed2),keep2=smoothstep(.40,.66,vn(W*2.6+vec3(0.,floor(bed2)*3.1,0.)))*(1.-smoothstep(.55,.8,abs(ng.y)));
  float lip2=smoothstep(.62,.86,g)*(1.-smoothstep(.86,.90,g))*keep2,under2=(1.-smoothstep(.0,.20,g))*keep2;
  n=normalize(n+vec3(0.,1.,0.)*(lip*1.2+lip2*.6-under*.9-under2*.5)*shut);
  alb*=max(1.+(lip*.55-under*.60+lip2*.24-under2*.36)*shut,.2);
  float pit=vn(W*9.)*.6+vn(W*24.)*.4;alb*=mix(1.,.62+.76*pit,shut*.75*calm_);
  // the face that sweeps past the lens: flat broken planes meeting at sharp arrises, not soft swells
  n=normalize(mix(n,fl,.62*shut));
  vec3 wq=W+(vec3(vn(W*2.1),vn(W*2.1+5.),vn(W*2.1+11.))-.5)*.34;
  vec4 c0=chisel(wq*vec3(.55,.95,.55)+4.),c1=chisel(wq*vec3(1.5,2.5,1.5)),c2=chisel(wq*vec3(4.6,6.8,4.6)+9.);
  float e0=max(fwidth(c0.w),.004),e1=max(fwidth(c1.w),.006),near2=1.-smoothstep(.006,.022,px);
  n=normalize(n+(c0.xyz*.62+c1.xyz*.55+c2.xyz*.48*near2)*shut);
  float open0=smoothstep(.42,.62,vn(W*.9+2.)),open1=smoothstep(.50,.70,vn(W*2.2+8.));  // only some seams have opened
  alb*=1.-shut*(.40*(1.-smoothstep(.014,.014+e0*1.5,c0.w))*open0+.34*(1.-smoothstep(.012,.012+e1*1.5,c1.w))*open1);
  alb*=1.+shut*((vn(W*47.)-.5)*.62*near2+(vn(W*23.)-.5)*.34)*calm_;}
 float nl=max(dot(n,sun),0.);vec3 sp=(sunmap*vec4(P+ng*.55+sun*.35,1)).xyz*.5+.5;float lit=1.;
 if(all(lessThan(abs(sp.xy-.5),vec2(.49)))){lit=0.;for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++)
   lit+=step(sp.z-.0009,texture(shade,sp.xy+vec2(x,y)/2300.).r)/25.;}
 vec3 sunc=keyed(vec3(2.55,1.48,.84));
 float face=smoothstep(-.12,.30,dot(ng,sun));                                 // the large form, under the small relief
 float dif=nl*lit*face;float sky=.5+.5*n.y;
 vec3 col=alb*(sunc*dif*1.18+vec3(.40,.44,.96)*(.20+.80*sky*sky)*ao+vec3(.19,.12,.19)*ao);
 col+=alb*keyed(vec3(.62,.24,.10))*max(-n.y*.6+.42,0.)*ao*(1.-.7*dif);              // warm light bounced up from the ground
 col+=alb*keyed(vec3(.50,.17,.06))*lit*face*smoothstep(.45,.05,nl)*smoothstep(-.05,.1,dot(n,sun));   // warmth at the light's edge
 vec3 hv=normalize(sun+view);float fr=.04+.96*pow(1.-max(dot(view,hv),0.),5.);
 col+=sunc*pow(max(dot(n,hv),0.),12.)*(.05+.5*fr)*lit*face*.22*ao;            // a dull sheen off the flat of the stone
 col+=vec3(.030,.016,.052)*(1.-dif);
 if(shut>0.){vec3 side=normalize(cross(vec3(0,1,0),view)+vec3(0.,.65,0.)); // open sky to one side picks out the relief in shade
  col+=alb*vec3(.66,.44,.50)*pow(max(dot(n,side),0.),2.)*ao*shut*(1.-dif)*1.05;
  col+=alb*(vec3(.34,.24,.29)*max(n.y*.5+.5,0.)+vec3(.34,.15,.09)*max(-n.y,0.))*ao*shut*(1.-dif)*.55;
  float grain=dot(n-ng,normalize(side+vec3(0.,.5,0.)));                     // ledges and pits keep reading on the shaded side
  col*=1.+clamp(grain*.9,-.30,.45)*shut*(1.-dif);
  float layer=vn(vec3(W.x*.35,W.y*2.6+vn(W*.8)*1.8,W.z*.35))*.65+vn(vec3(W.x*1.1,W.y*7.5+vn(W*2.)*1.2,W.z*1.1))*.35;
  col*=mix(1.,(.86+.28*smoothstep(.36,.64,layer))*(1.-.6*crack-.45*joint),shut*(1.-dif));   // bedded stone, split by joints
  float grit=(vn(W*11.)-.5)*.75+(vn(W*29.)-.5)*.6+(vn(W*67.)-.5)*.4*(1.-smoothstep(.004,.012,px));
  col*=1.+clamp(grit,-.5,.6)*shut*(1.-dif)*calm_;                                  // rough, gritty face rather than a smooth one
  col*=1.-.14*shut*(1.-dif);                                               // in the foreground: in shade, with a lit edge
  col+=alb*keyed(vec3(1.7,.70,.36))*pow(1.-max(dot(ng,view),0.),3.)*shut*ao*.85;}   // the low sun wrapping round its edge
 col*=1.-.30*smoothstep(.10,.55,-ng.y);                                      // under the overhangs
 col+=alb*keyed(vec3(1.5,.92,.62))*smoothstep(.28,.6,n.y)*(.25+.75*lit)*.24;        // light catching the top of each ledge
 col+=keyed(vec3(1.,.45,.35))*pow(1.-max(dot(ng,view),0.),4.)*max(dot(-view,sun)+.6,0.)*.26*(.3+.7*ao);
 vec3 l=glow.xyz-P;float d=length(l);
 col+=alb*glowc*glow.w*max(dot(n,l/d),0.)*14./(2.+d*d*.25);
 if(H>0.){                                    // a piece in mid air is lit all round by the sky, not left a black cut-out
  col+=alb*keyed(vec3(1.25,.66,.44))*pow(max(dot(n,normalize(sun+vec3(0,1.3,0))),0.),1.5)*.75
     +alb*vec3(.30,.24,.42)*(.65+.35*n.y)
     +keyed(vec3(.80,.40,.28))*pow(1.-min(abs(dot(n,view)),1.),3.)*.20;}
 col*=mix(1.,.42,dark);
 if(H>0.&&K>1.5&&K<3.5){float vein=abs(vn(P*1.9)*.70+vn(P*5.7)*.30-.5);      // heat left in the fissures, never round blotches
  col+=Hot*exp(-H*4.5)*(vec3(2.4,.62,.13)*(1.-smoothstep(.006,.050,vein))*(.5+vn(P*8.))+vec3(.40,.07,.02)*(1.-smoothstep(.02,.18,vein)));}
 if(K>3.5)col+=vec3(.5,1.7,2.6)*exp(-H*6.)*(.35+smoothstep(.45,.8,vn(P*3.)));     // freshly cut by wind: a blue-white burn
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""
SKY_VS = """#version 330
out vec2 st;void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,0,1);}"""
SKY_FS = """#version 330
in vec2 st;out vec4 o;uniform mat4 inv;uniform vec3 eye,sun;uniform float dark,t,domk,beams;uniform vec3 domc;uniform sampler2D pano;
""" + NOISE + """
void main(){
 vec4 q=inv*vec4(st*2.-1.,1,1);vec3 d=normalize(q.xyz/q.w-eye);
 float h=max(d.y,0.);
 float el=asin(clamp(d.y,-.11,1.));float v_=pow(clamp((el+.12)/1.69,0.,1.),1./1.5);
 vec3 col=texture(pano,vec2(atan(d.z,d.x)/6.28318+.5,v_)).rgb;
 float s=max(dot(d,sun),0.);
 float open_=smoothstep(.55,1.15,col.b/max(col.r,.05)+.35);      // the disc hides behind the clouds
 col+=vec3(5.,3.2,1.7)*smoothstep(.9992,.9996,s)*open_+vec3(.55,.26,.10)*pow(s,90.);
 // shafts of light fanning out from the sun through the cloud gaps
 {vec3 sx=normalize(cross(sun,vec3(0,1,0))),sy=cross(sx,sun);
  vec2 rp=vec2(dot(d,sx),dot(d,sy));float ang_=atan(rp.y,rp.x);
  vec2 dir_=vec2(cos(ang_),sin(ang_));
  float ray=smoothstep(.45,.80,vn(vec3(dir_*5.5,t*.12)))*.65+smoothstep(.5,.85,vn(vec3(dir_*13.,t*.2+4.)))*.35;
  col+=vec3(.62,.32,.14)*ray*pow(s,7.)*smoothstep(.02,.16,length(rp))*.75;}
 float day_=dot(col,vec3(.30,.50,.20));                          // at night the bright clouds go slate and moonlit, not neon
 col*=mix(vec3(1),vec3(.30,.22,.55),dark);
 col=mix(col,vec3(.135,.150,.300)*pow(day_,2.),min(dark,1.)*smoothstep(.34,.80,day_)*.85);
 if(domk>0.){
  float ang=acos(clamp(dot(d,normalize(vec3(0,0,-1))),-1.,1.));float front=domk*3.5-ang;
  vec3 b=mix(domc*.34,vec3(.006,.004,.022),smoothstep(0.,.55,h));
  vec2 c=normalize(d.xz+vec2(1e-5));                       // around the horizon without a seam
  // stars
  {vec3 g=d*260.,i=floor(g);float n=h13(i);
   b+=vec3(.8,.85,1.)*step(.9965,n)*exp(-dot(fract(g)-.5,fract(g)-.5)*14.)*(.5+.5*sin(t*5.+n*90.))*smoothstep(.05,.3,d.y)*1.6;}
  // a storm deck overhead: thick rolling masses, shadowed bellies, the sides facing the technique's light catching it
  if(d.y>-.02){
   float lift=max(d.y,0.)+.20;
   vec2 p=d.xz/lift*1.15+vec2(t*.050,-t*.031);
   vec2 toward=sun.xz/(max(sun.y,0.)+.20)*1.15-d.xz/lift*1.15;
   toward/=max(length(toward),1e-3);
   vec2 w=vec2(fbm(vec3(p*.8,t*.045)),fbm(vec3(p*.8+5.2,t*.045)))-.5;
   vec2 q0=p+w*1.3;
   float n =fbm(vec3(q0*1.05,1.3))*.74+fbm(vec3(q0*4.3,4.1+t*.09))*.26;
   float n1=fbm(vec3((q0+toward*.14)*1.05,1.3))*.74+fbm(vec3((q0+toward*.14)*4.3,4.1+t*.09))*.26;
   float n2=fbm(vec3((q0+toward*.42)*1.05,1.3))*.74+fbm(vec3((q0+toward*.42)*4.3,4.1+t*.09))*.26;
   float fade=smoothstep(-.02,.13,d.y);
   float body=smoothstep(.40,.64,n)*fade;                              // coverage
   float thick=smoothstep(.46,.74,n);
   float shade=exp(-max(n1-.42,0.)*7.-max(n2-.42,0.)*4.);              // how much light gets through to this point
   float rim=clamp((n-n1)*7.,0.,1.);
   float near_=pow(max(dot(d,sun),0.),5.);
   vec3 belly=vec3(.010,.006,.028)+domc*.050;
   vec3 lit=domc*(.34+.85*near_)+vec3(.05,.03,.09);
   vec3 cl=mix(belly,lit,shade*(1.-.55*thick))+domc*rim*(.10+.95*near_)+vec3(1.)*rim*near_*near_*.25;
   b=mix(b,cl,body*.94);
   b+=domc*near_*.35*smoothstep(.30,.44,n)*(1.-body)*fade;            // thin veil glowing round the edges
  }
  // aurora: three folded curtains, bright along the hem, combed into fine vertical rays
  for(int k=0;k<3;k++){float fk=float(k);
   float fold=fbm(vec3(c*2.1+fk*5.3,t*.14+fk))-.5;
   float hem=.10+.15*fk+fold*.34+.035*sin(atan(c.y,c.x+1e-5)*(5.+fk)+t*.8+fk*2.);
   vec2 bend=c+vec2(fold,-fold)*.35+vec2(d.y*.05*sin(t*.5+fk),0);
   float y=d.y-hem;
   float sheet=smoothstep(-.016,.012,y)*exp(-max(y,0.)*(8.-fk*1.5));
   float ray=vn(vec3(bend*34.,t*.55+fk*7.))*.65+vn(vec3(bend*95.,t*1.3+fk))*.35;
   float here=smoothstep(.40,.66,fbm(vec3(c*1.6+fk*9.,t*.09)));
   vec3 hue=mix(domc,domc.brg*.8+domc*.2,smoothstep(0.,.20,y));
   b+=(hue*sheet*(.20+2.3*pow(ray,3.))+vec3(.5)*domc*exp(-pow(y*75.,2.)))*here*(1.5-.3*fk)*beams*smoothstep(-.03,.05,d.y);}
  float s=acos(clamp(dot(d,sun),-1.,1.));
  b*=smoothstep(.085,.097,s);b+=domc*3.*exp(-pow((s-.105)*55.,2.))+domc*.7*exp(-s*6.)*step(.097,s);
  col=mix(col,b,smoothstep(0.,.1,front));
  // the edge of the domain sweeping over the sky: a thin broken line of charge with a short coloured wake
  float bite=vn(vec3(d*23.+vec3(0.,-t*5.,0.))),fine=vn(vec3(d*71.+vec3(t*9.,0.,0.)));
  float jag=front+(bite-.5)*.075+(fine-.5)*.022;
  float line_=exp(-pow(jag*46.,2.))*(.35+.95*smoothstep(.25,.75,fine));
  float wake=exp(-max(jag,0.)*13.)*smoothstep(-.035,.0,jag)*(.25+.75*smoothstep(.35,.80,bite));
  col+=(mix(domc,vec3(1.),.55)*line_*1.05+domc*wake*.55)*step(domk,.995);}
 o=vec4(col,1);}"""
WATER_VS = """#version 330
in vec2 xz;uniform mat4 vp;out vec3 P;void main(){P=vec3(xz.x,0,xz.y);gl_Position=vp*vec4(P,1);}"""
WATER_FS = """#version 330
in vec3 P;out vec4 o;uniform vec3 eye,sun;uniform float t,dark;uniform vec2 res;uniform sampler2D mirror;
uniform vec4 rings[4],glow,trench,arena;
""" + NOISE + """
float height(vec2 p){
 float h=.035*vn(vec3(p*1.3,t*.9))+.014*vn(vec3(p*4.,t*1.7));
 for(int i=0;i<4;i++){float a=t-rings[i].w;if(a<0.)continue;
  float d=distance(p,rings[i].xz)-a*11.;h+=.32*exp(-d*d*1.4)*exp(-a*1.3)*(1.+.5*sin(d*7.));}
 return h;}
void main(){
 vec2 p=P.xz;float e=.05;float h=height(p);
 vec2 q_=(p-arena.xy)/arena.zw;float a_=atan(q_.y,q_.x);
 if(length(q_)+.05*sin(5.*a_+1.3)+.035*sin(11.*a_+.7)<.975)discard;
 vec3 n=normalize(vec3(h-height(p+vec2(e,0)),e,h-height(p+vec2(0,e))));
 vec3 view=normalize(eye-P);
 float f=.06+.94*pow(1.-max(dot(n,view),0.),5.);
 vec3 ref=texture(mirror,gl_FragCoord.xy/res+n.xz*.16).rgb;
 vec3 col=mix(vec3(.025,.035,.10),ref,clamp(f*1.25+.18,0.,1.));
 col+=vec3(3.,1.7,.8)*pow(max(dot(reflect(-view,n),sun),0.),260.)*(1.-dark*.7);
 vec2 l=glow.xz-p;col+=vec3(.6,.15,1.3)*glow.w*exp(-dot(l,l)*.07)*1.4;
 // furrow torn open by the purple sphere: x=start, y=current head, z=half width
 if(trench.y>trench.x){float u=clamp((-p.x+trench.x)/(trench.y-trench.x),0.,1.);
  float along=step(-p.x,trench.y)*step(trench.x,-p.x);float d=abs(p.y)-trench.z*(.5+.5*u);
  float foam=exp(-d*d*3.)*along*(.45+.9*fbm(vec3(p*2.3,t*3.)));
  col=mix(col,col*.25,along*smoothstep(.1,-.5,d));col+=vec3(.75,.55,1.2)*foam;}
 float crest=smoothstep(.09,.30,h);col+=vec3(.55,.5,.75)*crest;
 float fog=1.-exp(-distance(eye,P)*.012);
 o=vec4(mix(col,mix(vec3(.72,.40,.45),vec3(.13,.07,.24),dark),fog),1);}"""
# Spark points become velocity-stretched quads.
FX_VS = """#version 330
in vec3 pos,vel,col;in float size;out vec3 V_,C;out float S;
void main(){gl_Position=vec4(pos,1);V_=vel;C=col;S=size;}"""
SPARK_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=4) out;
in vec3 V_[],C[];in float S[];uniform mat4 vp;out vec3 col;out vec2 uv;
void main(){
 vec4 a=vp*gl_in[0].gl_Position,b=vp*vec4(gl_in[0].gl_Position.xyz-V_[0]*.035,1);
 if(a.w<.2||b.w<.2)return;
 vec2 d=(a.xy/a.w-b.xy/b.w)*vec2(16./9.,1);float len=length(d);
 vec2 dir=len>1e-5?d/len:vec2(1,0);vec2 side=vec2(-dir.y,dir.x);
 float w=S[0]*2.4/a.w;len=min(len,.45);
 for(int i=0;i<4;i++){float u=float(i/2),s=float(i%2)*2.-1.;
  vec2 off=(dir*(u*(len+2.*w)-len-w)+side*s*w)/vec2(16./9.,1);
  col=C[0];uv=vec2(u,s);gl_Position=vec4(a.xy+off*a.w,a.z,a.w);EmitVertex();}
 EndPrimitive();}"""
GLOW_FS = """#version 330
in vec3 col;in vec2 uv;out vec4 o;
void main(){float a=(1.-uv.y*uv.y)*smoothstep(0.,.5,uv.x);o=vec4(col*a*a,1);}"""
# One point per sword cut: the geometry shader builds the crescent blade trail.
SLASH_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=50) out;
in vec3 V_[],C[];in float S[];uniform mat4 vp;uniform vec3 eye;out vec3 col;out vec2 uv;
void main(){
 vec3 c=gl_in[0].gl_Position.xyz;float ang=V_[0].x,age=V_[0].y;
 vec3 f=normalize(eye-c),r=normalize(cross(vec3(0,1,0),f)),u=cross(f,r);
 vec3 a=r*cos(ang)+u*sin(ang),b=-r*sin(ang)+u*cos(ang);
 float head=min(age/.07,1.),tail=max((age-.05)/.16,0.);
 if(tail>=head)return;
 for(int i=0;i<25;i++){float s=mix(tail,head,float(i)/24.);float th=(s-.5)*3.6;
  float w=S[0]*.34*pow(max(sin(s*3.14159),0.),.8)+.004;
  vec3 dir=a*sin(th)+b*cos(th)*.45;
  for(int e=0;e<2;e++){vec3 p=c+dir*(S[0]+(e==0?-w:w));
   col=C[0]*(1.-age*3.);uv=vec2(1,float(e)*2.-1.);gl_Position=vp*vec4(p,1);EmitVertex();}}
 EndPrimitive();}"""
# Grass: the geometry shader grows one curved blade from every root point and
# flattens it while a shock front passes over.
GRASS_VS = """#version 330
in vec3 pos;in float seed;out float S;uniform vec3 off;void main(){S=seed;gl_Position=vec4(pos+off,1);}"""
GRASS_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=53) out;
in float S[];uniform mat4 vp;uniform vec3 eye;uniform float t,flip;uniform vec4 blast[14];uniform vec4 crat[7];uniform vec4 press[4];out vec3 P;out float H,T,G;out vec2 F;
float rnd(float a){return fract(sin(a*127.1+311.7)*43758.5453);}
void put(vec3 p,float h){P=p;H=h;F=vec2(0);gl_Position=vp*vec4(p.x,p.y*flip,p.z,1);EmitVertex();}
void main(){
 vec3 r=gl_in[0].gl_Position.xyz;float s=S[0];
 for(int i=0;i<7;i++){float a=t-crat[i].w;if(a>0.){if(distance(r.xz,crat[i].xy)<crat[i].z*1.55)return;}}
 // gusts travel across the island as visible waves
 float gust=smoothstep(.2,1.,sin(dot(r.xz,vec2(.55,.32))-t*3.1+1.6*sin(r.x*.17+r.z*.23)));
 vec3 wind=vec3(.07*sin(t*2.6+s*23.)+.17*gust,0,.05*cos(t*2.1+s*17.)+.09*gust);
 vec3 push=vec3(0);
 for(int i=0;i<14;i++){vec2 d=r.xz-blast[i].xz;float a=t-blast[i].w-length(d)/26.;
  if(a>0.&&a<2.)push.xz+=normalize(d+1e-3)*min(a*12.,1.)*exp(-a*2.2)*.6*(1.+.3*sin(a*22.+s*9.));}
 for(int i=0;i<4;i++){float a=press[i].z;if(a>1.5)continue;          // a blow flattens the meadow in a running ring
  vec2 d=r.xz-press[i].xy;float L=length(d),front=a*13.;
  float w=press[i].w*exp(-a*1.7)*(1.-smoothstep(front-.6,front+.6,L))*(.45+.55*exp(-pow((L-front+1.4)*.45,2.)))*(1.-smoothstep(7.,13.,L));
  push.xz+=d/max(L,1e-3)*w*1.7;}
 float clump=rnd(floor(r.x*1.3)*17.+floor(r.z*1.3));                    // neighbours share height and colour
 float far=(vp*vec4(r,1)).w;if(far<0.)far=0.;
 int blades=far<22.?5:(far<45.?3:2);
 float tall=step(.82,rnd(floor(r.x*.9)*7.+floor(r.z*.9)*3.));             // here and there a taller stand
 for(int j=0;j<blades;j++){
  float q=rnd(s*91.+float(j)*7.),q2=rnd(s*53.+float(j)*13.);
  float ang=q*6.2832;vec3 out_=vec3(cos(ang),0,sin(ang));
  vec3 root=r+out_*(.035+.075*q2)*float(j>0);
  float h=(.20+.34*s+.20*clump)*(j==0?1.:.50+.55*q2)*(1.+.75*tall*q2);
  vec3 bend=wind*(.7+.6*q2)+out_*(.06+.24*q2+.20*float(j>2))+push;
  vec3 side=normalize(cross(vec3(0,1,0),eye-root))*(.020+.022*q);
  T=fract(clump+.16*q);G=gust;
  float droop=1.-min(length(bend.xz),1.35)*.55;
  for(int k=0;k<4;k++){float u=float(k)/4.;
   vec3 c=root+vec3(0,h*u*mix(1.,droop,u),0)+bend*u*u*h*1.9;
   float w=(1.-u*u)*.9+.1;
   put(c-side*w,u);put(c+side*w,u);}
  vec3 tip=root+vec3(0,h*droop,0)+bend*h*1.9;
  put(tip,1.);
  EndPrimitive();
  if(j==0&&rnd(s*77.)>.962&&far<60.){                                   // wild flowers, five petals each
   vec3 view_=normalize(eye-tip),a1=normalize(cross(vec3(0,1,0),view_)),a2=normalize(mix(cross(view_,a1),cross(a1,vec3(0,1,0)),.45));
   float R=.062+.03*rnd(s*13.);T=2.+rnd(s*5.);vec3 c=tip+vec3(0,.02,0);
   for(int e=0;e<4;e++){vec2 uv=vec2(e%2==0?-1.:1.,e<2?-1.:1.);P=c+(a1*uv.x+a2*uv.y)*R;H=1.;F=uv;
    gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
   EndPrimitive();}
 }
}"""
GRASS_FS = """#version 330
in vec3 P;in float H,T,G;in vec2 F;out vec4 o;uniform vec3 eye,sun;uniform float dark;uniform vec4 glow;uniform mat4 sunmap;uniform sampler2D shade;
uniform vec4 wash;
// while a technique holds the sky, its colour replaces the sunset as the key light
vec3 keyed(vec3 sunlight){return mix(sunlight,wash.rgb*1.45+vec3(.16),wash.a*.88);}
void main(){
 vec3 sp=(sunmap*vec4(P+vec3(0,.25,0),1)).xyz*.5+.5;float lit=1.;
 if(all(lessThan(abs(sp.xy-.5),vec2(.49))))lit=.25*(step(sp.z-.0007,texture(shade,sp.xy+vec2(.0006,.0004)).r)+step(sp.z-.0007,texture(shade,sp.xy-vec2(.0006,.0004)).r)
   +step(sp.z-.0007,texture(shade,sp.xy+vec2(-.0004,.0006)).r)+step(sp.z-.0007,texture(shade,sp.xy-vec2(-.0004,.0006)).r));
 float k=fract(T);
 vec3 root=vec3(.016,.045,.050);
 vec3 mid=mix(vec3(.045,.150,.095),vec3(.135,.205,.050),smoothstep(.25,.75,k));
 vec3 tip=mix(vec3(.30,.52,.17),vec3(.82,.66,.17),smoothstep(.45,.95,k));
 vec3 col=mix(root,mid,smoothstep(0.,.45,H));col=mix(col,tip,smoothstep(.45,1.,H));
 if(T>1.5){float rr=length(F),ang=atan(F.y,F.x)+k*6.283;                      // flower heads
  if(rr>.56+.42*pow(abs(cos(ang*2.5)),.6))discard;
  vec3 petal=k<.34?vec3(1.02,.94,.82):(k<.67?vec3(.98,.42,.66):vec3(.58,.50,1.02));
  col=mix(petal*.62,petal,smoothstep(.2,.8,rr));col=mix(vec3(1.05,.62,.08),col,smoothstep(.22,.32,rr));}
 vec3 view=normalize(eye-P);
 float through=pow(max(dot(-view,sun),0.),3.);
 col*=vec3(.55,.55,.80)+vec3(.80,.52,.22)*lit;                                 // cool in shade, warm in the sun
 col+=tip*vec3(1.6,1.0,.45)*through*H*H*(.25+.75*lit);                        // blades glow against the light
 col+=vec3(.30,.34,.16)*G*smoothstep(.55,1.,H)*(.4+.6*lit);                    // a gust turns the pale side up
 vec3 l=glow.xyz-P;col+=vec3(.4,.1,.8)*glow.w*H*6./(3.+dot(l,l)*.4);
 col*=mix(vec3(1),vec3(.45,.4,.8),dark);
 col*=mix(vec3(1.),keyed(vec3(1.))*.95,wash.a*.8);
 o=vec4(mix(col,mix(vec3(.72,.40,.45),vec3(.13,.07,.24),dark),1.-exp(-distance(eye,P)*.012)),1);}"""
# One point per shock wave: the geometry shader emits a thin expanding ring.
RING_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=98) out;
in vec3 V_[],C[];in float S[];uniform mat4 vp;out vec3 col;out vec2 uv;
void main(){vec3 c=gl_in[0].gl_Position.xyz,n=normalize(V_[0]);
 vec3 a=normalize(cross(n,abs(n.y)<.9?vec3(0,1,0):vec3(1,0,0))),b=cross(n,a);
 float R=S[0],w=.03+R*.035;
 for(int i=0;i<=48;i++){float g=float(i)/48.*6.28318;vec3 d=a*cos(g)+b*sin(g);
  for(int e=0;e<2;e++){col=C[0];uv=vec2(1,e==0?-1.:1.);gl_Position=vp*vec4(c+d*(R+(e==0?-w:w)),1);EmitVertex();}}
 EndPrimitive();}"""
# Volumetric energy: ray marched like a film pyro volume, at half resolution.
VOL_FS = """#version 330
in vec2 st;out vec4 o;uniform mat4 inv;uniform vec3 eye;uniform sampler2D depth;uniform float t;
uniform vec4 ball[3];uniform vec3 tint[3];uniform vec4 boom;uniform float boomsize;uniform vec4 dome;uniform vec4 cleft[3];
""" + NOISE + """
vec2 hit(vec3 ro,vec3 rd,vec3 c,float r){vec3 q=ro-c;float b=dot(q,rd),h=b*b-dot(q,q)+r*r;
 if(h<0.)return vec2(1,-1);h=sqrt(h);return vec2(max(-b-h,0.),-b+h);}
// An explosion cloud as rolling billows: folded noise piles up in round lobes with sharp creases between them.
float billow(vec3 l,float R,float age,out float n,out float b){
 float d=length(l)/R;vec3 w=l/R*3.2-l/max(length(l),1e-3)*age*1.3;
 // every octave is turned its own way, so the lattice of the noise never shows as blocks in the fire
 const mat3 turn=mat3(.00,.80,.60,-.80,.36,-.48,-.60,-.48,.64);
 vec3 w1=turn*w,w2=turn*w1,w3=turn*w2;
 b=abs(vn(w1*1.7)*2.-1.)*.55+abs(vn(w2*3.9+7.)*2.-1.)*.30+abs(vn(w3*8.3-age*2.)*2.-1.)*.15;
 n=fbm(w1*1.25);
 return clamp((.50+b*.66+(n-.5)*.70-d-max(age-.7,0.)*.34)*4.2,0.,1.);}
// The spheres of the void technique (both halves and the merged one), drawn as surfaces so that it stays crisp: a bottomless violet interior that swallows what is
// behind it, a razor-bright skin, forked lightning standing off it and a small furious point at its heart.
// Returns the light it gives and, in alpha, how much of what lies behind still shows.
// A discharge is a straight spoke seen through a ragged warp: it can kink, double back and crackle, which a
// path written as "angle for each radius" never does (that only ever looks like a trace on a graph).
vec2 ragged(vec2 q,float s){
 return (vec2(vn(vec3(q*3.6,s)),vn(vec3(q*3.6+31.,s)))-.5)*.34
       +(vec2(vn(vec3(q*11.,s+7.)),vn(vec3(q*11.+17.,s+7.)))-.5)*.105
       +(vec2(vn(vec3(q*33.,s+13.)),vn(vec3(q*33.+5.,s+13.)))-.5)*.034;}
vec4 merged(vec3 rd,vec3 c,float R,float limit,vec3 tn,float hollow){
 vec3 oc=c-eye;float along=dot(oc,rd);if(along<=0.||along-R>limit)return vec4(0,0,0,1);
 vec3 off=rd*along-oc;float b=length(off)/R;if(b>3.2)return vec4(0,0,0,1);
 vec3 f=normalize(oc),e1=normalize(cross(f,vec3(0,1,0))),e2=cross(e1,f);
 float ang=atan(dot(off,e2),dot(off,e1));vec2 au=vec2(cos(ang),sin(ang));
 float top_=max(max(tn.r,tn.b),1e-3);float power=clamp(top_*.55,0.,1.);
 vec3 violet=tn/top_*vec3(.85,.55,1.);                            // the body colour of this sphere
 vec3 pale=mix(violet,vec3(1.),.55);
 float wob=(vn(vec3(au*3.2,t*5.))-.5)*.07+(vn(vec3(au*9.,t*9.))-.5)*.035;
 float x=b-1.-wob;
 vec3 col=vec3(0);float seen=1.;
 vec2 s=hit(eye,rd,c,R);
 if(s.y>s.x&&s.x<limit){                                          // inside the silhouette
  vec3 n=normalize(eye+rd*s.x-c);
  float tw=t*2.2+(1.-b)*4.5;vec3 w=vec3(n.x*cos(tw)-n.z*sin(tw),n.y,n.x*sin(tw)+n.z*cos(tw));
  float warp=fbm(w*2.1+vec3(t*1.3,-t*1.9,0.));
  float m=fbm(w*3.4+warp*2.6+vec3(0,t*2.1,0));
  float fil=pow(max(1.-abs(m-.5)*7.,0.),4.);                      // filaments of plasma over the dark body
  float cloud=smoothstep(.45,.78,warp);
  col=violet*(.045+.34*cloud*cloud)+mix(violet,vec3(1.),.45)*fil*(.35+2.2*smoothstep(.35,.98,b));
  float mass=(1.-hollow)*(1.-.45*b*b);                             // each half is full of churning light
  col+=violet*mass*(.30+.85*smoothstep(.30,.74,warp)+1.5*fil)+pale*mass*pow(max(m-.52,0.)*3.,2.)*.7;
  col+=violet*pow(b,5.)*1.25;                                     // the limb, where the line of sight grazes the skin
  float heart=exp(-pow((b+(warp-.5)*.22)*6.5,2.));
  col+=pale*2.8*heart+violet*exp(-b*b*11.)*.8;
  seen=.03+.30*smoothstep(.86,1.,b);}
 float skin=exp(-pow(x*24.,2.));
 col+=mix(violet,vec3(1.),.62)*skin*2.3+violet*exp(-pow(x*7.,2.))*.75;
 float out_=max(x,0.);
 col+=violet*(exp(-out_*4.2)*.34+exp(-out_*1.4)*.07)*step(0.,x);
 float rr=smoothstep(.93,1.02,b),tick=floor(t*14.);
 for(int i=0;i<9&&rr>0.;i++){float fi=float(i);                   // lightning forking outward
  float h=h13(vec3(fi,tick*.71,3.)),h2=h13(vec3(tick,fi*1.7,9.));
  float len=1.2+1.3*h2*h2;                                        // how far it reaches, in radii
  if(h<.18||b>len)continue;                                       // some stay dark each beat
  vec2 q=vec2(cos(ang),sin(ang))*b;
  q+=ragged(q,fi*7.3+tick*.37)*smoothstep(.95,1.3,b);
  float wa=atan(q.y,q.x),wb=length(q);
  float th=fi*.698132+h*2.2+t*.6;
  float da=abs(mod(wa-th+3.14159,6.28318)-3.14159)*wb,df=1e3,dg=1e3;
  float b0=1.08+.4*h2,b1=1.25+.6*h;
  if(wb>b0){float th2=th+(h>.65?.55:-.55)*(wb-b0);
   df=abs(mod(wa-th2+3.14159,6.28318)-3.14159)*wb;}
  if(wb>b1&&wb<b1+.55){float th3=th+(h>.65?-.75:.75)*(wb-b1);
   dg=abs(mod(wa-th3+3.14159,6.28318)-3.14159)*wb;}
  float w=mix(.014,.006,clamp((b-1.)/(len-1.),0.,1.)),stop_=1.-smoothstep(len-.35,len,b);
  float core=exp(-da*da/(w*w))+.55*exp(-df*df/(w*w*.55))+.40*exp(-dg*dg/(w*w*.35)),glow=exp(-min(da,min(df,dg))*30.)*.32;
  col+=(mix(pale,vec3(1.),.45)*core*2.7+violet*glow*1.35)*rr*stop_;}
 float drawn=smoothstep(.74,.95,vn(vec3(au*24.,b*2.4+t*9.)));     // matter dragged inward
 col+=violet*drawn*smoothstep(1.05,1.4,b)*(1.-smoothstep(1.7,3.0,b))*.85;
 float fade=1.-smoothstep(2.6,3.2,b);
 return vec4(col*power*fade,seen);}
void main(){
 vec4 q=inv*vec4(st*2.-1.,texture(depth,st).r*2.-1.,1);vec3 wp=q.xyz/q.w;
 float limit=length(wp-eye);vec3 rd=(wp-eye)/limit;
 vec3 sum=vec3(0);float trans=1.;float jit=h13(vec3(gl_FragCoord.xy,t*60.));
 for(int k=0;k<3;k++){float R=ball[k].w;if(R<=0.)continue;
  if(k==2||tint[k].b>2.||tint[k].r>1.2){vec4 m=merged(rd,ball[k].xyz,R,limit,tint[k],k==2?1.:0.);sum+=trans*m.rgb;trans*=m.a;continue;}
  vec3 c=ball[k].xyz;vec2 s=hit(eye,rd,c,R*2.2);s.y=min(s.y,limit);
  float near_=mix(.34,1.,smoothstep(2.,9.,length(c-eye)));         // rushing past the lens it must not fog the whole frame
  if(s.y>s.x){float dt=(s.y-s.x)/34.;
   for(int i=0;i<34;i++){vec3 p=eye+rd*(s.x+dt*(float(i)+jit));vec3 l=(p-c)/R;float d=length(l);
    float h=0.,cut_age=cleft[k].w-1.;                            // a cloven ball keeps one side of the stroke
    if(cleft[k].w>0.){h=dot(l,cleft[k].xyz);if(h<-.30)continue;}
    float sw=t*5.+d*3.5;vec3 w=vec3(l.x*cos(sw)-l.z*sin(sw),l.y,l.x*sin(sw)+l.z*cos(sw));
    float warp=fbm(w*1.9+vec3(t*1.4,-t*2.1,0.));
    float n=fbm(w*3.1+warp*2.2+vec3(0,t*2.,0));
    float vein=pow(max(1.-abs(n-.5)*6.5,0.),3.);                       // thin filaments of plasma over a dark body
    float body=1.-smoothstep(.86,1.06,d);
    float shell=exp(-pow((d-.96-(n-.5)*.5)*9.,2.));
    float core=smoothstep(.46,.04,d+(warp-.5)*.35);
    vec3 dir=l/max(d,1e-3);                                             // tongues of charge leaping off the surface
    float arc=fbm(dir*3.4+vec3(t*2.3,-t*1.7,t)+warp);
    float tongue=pow(max(1.-abs(arc-.5)*11.,0.),2.)*exp(-max(d-1.,0.)*2.4)*smoothstep(.92,1.05,d)*(1.-smoothstep(1.7,2.2,d));
    float halo=exp(-d*2.6)*.05;
    vec3 e=tint[k]*(vein*body*3.4+shell*1.1+halo+tongue*3.0)+mix(tint[k],vec3(1.6),.6)*(core*2.4+pow(vein,3.)*body*.8+tongue*.6);
    float soak=body*(.35+.65*(1.-vein))*(k==2?3.2:1.5);
    if(cleft[k].w>0.){                                  // air has no flat face: a ragged, thinning edge where it was severed
     float gate=smoothstep(-.03,.10,h+(n-.5)*(.14+.75*cut_age));
     float lip=exp(-pow((h-.07+(warp-.5)*.16)*11.,2.))*body*(1.-cut_age);
     e=e*gate+mix(tint[k],vec3(1.5),.55)*lip*2.6;
     soak*=gate;
     float thin_=1.-.45*smoothstep(.55,1.,cut_age);e*=thin_;soak*=thin_;}
    sum+=trans*e*dt/R*1.15*near_;
    trans*=exp(-soak*dt/R);}}}
 if(boom.w>0.){float age=boom.w;float R=(1.5+15.*(1.-exp(-age*2.2)))*boomsize;
  vec2 s=hit(eye,rd,boom.xyz,R);s.y=min(s.y,limit);
  if(s.y>s.x){float dt=(s.y-s.x)/96.;
   for(int i=0;i<96&&trans>.02;i++){vec3 p=eye+rd*(s.x+dt*(float(i)+jit));vec3 l=p-boom.xyz;
    float d=length(l)/R;vec3 dir=l/max(length(l),1e-3);
    float jet=pow(max(vn(dir*7.+vec3(0,age*.6,0))-.56,0.)*3.2,2.)*smoothstep(.50,.68,d)*exp(-max(d-.68,0.)*9.);   // tongues thrown ahead of the cloud
    sum+=trans*vec3(.95,.22,1.35)*jet*(dt/R)*3.2*max(1.-age*.7,0.);
    float hearth=exp(-d*d*30.)*16.+exp(-d*d*7.)*2.6;                  // the white-hot heart, shining through the billows
    sum+=trans*vec3(1.25,.80,1.45)*hearth*(dt/R)*max(1.-age*.75,0.);
    float n,b;float dens=billow(l,R,age,n,b)*smoothstep(1.,.86,d);
    if(dens<=0.)continue;
    float m,c;float tau=billow(l*.86,R,age,m,c)+billow(l*.70,R,age,m,c)+.8*billow(l*.50,R,age,m,c);   // shadow toward the burning core
    float lit=exp(-tau*.55);
    float heat=clamp(1.55-d*1.48-age*.28+(n-.5)*3.6-(b-.30)*1.8,0.,1.);
    vec3 smoke=mix(vec3(.020,.003,.070),vec3(.34,.09,.66),lit*lit)+vec3(.85,.13,.95)*lit*lit*clamp(1.15-d,0.,1.);
    float rim=clamp((billow(l+vec3(.05,.09,.02)*R,R,age,m,c)-dens)*-1.6,0.,1.);                 // the tops of the billows catch light
    smoke+=vec3(.55,.30,1.00)*rim*(.35+lit);
    vec3 fire=mix(vec3(.30,.008,.78),vec3(1.40,.10,1.05),smoothstep(.20,.74,heat))*(.18+1.10*lit*lit);
    fire=mix(fire,vec3(4.2,2.6,4.6),smoothstep(.80,1.,heat)*lit);
    vec3 col_=mix(smoke,fire,smoothstep(.20,.66,heat));
    float crack=pow(1.-smoothstep(.02,.17,b),2.);                          // fire showing through the creases between billows
    col_+=vec3(2.8,.62,2.7)*crack*smoothstep(.03,.40,heat);
    float a=1.-exp(-dens*dt*3.2);
    sum+=trans*a*col_;trans*=1.-a;}}}
 if(boom.w>0.){vec3 oc=boom.xyz-eye;float along=dot(oc,rd);        // the heart is bright enough to burn through the smoke in front
  float R=(1.5+15.*(1.-exp(-boom.w*2.2)))*boomsize,cool=max(1.-boom.w*.72,0.);
  if(along>0.&&along-R*.3<limit&&cool>0.){vec3 off=rd*along-oc;float bb=length(off)/R;
   vec3 f=normalize(oc),e1=normalize(cross(f,vec3(0,1,0))),e2=cross(e1,f);vec2 au=normalize(vec2(dot(off,e1),dot(off,e2))+1e-5);
   float churn=fbm(off*(6./R)+vec3(0,-boom.w*7.,0));
   float ray=pow(vn(vec3(au*11.,boom.w*9.)),4.)*exp(-bb*5.);
   float heart=exp(-pow(bb*(5.2+(churn-.5)*7.),2.));
   sum+=(vec3(2.9,2.3,3.4)*heart+vec3(1.3,.45,1.8)*(exp(-bb*bb*9.)*.45*smoothstep(.25,.75,churn)+ray*1.6))*cool;}}
 // The shock front of the last blast: a clear sphere of charge racing out past the fireball. Its edge burns where the
 // line of sight grazes it, forked discharge crawls over its skin, and it draws a hot line wherever it cuts the ground
 // or a pillar.
 if(dome.w>0.){vec3 R=vec3(31.,23.,28.)*dome.w,oc=eye-dome.xyz;
  vec3 aim=oc+rd*max(-dot(oc,rd),0.);
  R*=1.+(vn(normalize(aim+1e-3)*5.+vec3(0,-t*3.,t))-.5)*.07;
  vec3 a_=oc/R,b_=rd/R;float A=dot(b_,b_),B=dot(a_,b_),h=B*B-A*(dot(a_,a_)-1.);
  float fade=smoothstep(.25,.38,dome.w)*(1.-.5*smoothstep(.8,1.,dome.w));
  float miss=sqrt(max(dot(a_,a_)-B*B/A,0.));                        // how close the ray passes, 1 at the outline
  float cover=1.-smoothstep(1.-clamp(3.*fwidth(miss),.004,.2),1.,miss);   // three pixels of fade, so it never steps
  vec3 violet=vec3(.50,.14,1.15),pale=vec3(1.8,1.25,2.5);
  if(h>0.){h=sqrt(h);
   for(int side=0;side<2;side++){float d_=(-B+(side==0?-h:h))/A;if(d_<=0.)continue;
    vec3 n=(oc+rd*d_)/R;
    float cut=exp(-abs(limit-d_)*.85)*(side==0?1.:.55);              // where the shell slices into the scenery
    sum+=trans*(violet*.9+pale*.55)*cut*fade;
    if(d_>limit)continue;
    float facing=abs(dot(normalize(n/R),rd));
    float limb=pow(1.-facing,3.),edge=pow(1.-facing,9.);
    vec3 w=n*3.4;float warp=fbm(w*1.2+vec3(0,-t*2.6,t));
    float m=fbm(w*1.9+warp*2.4+vec3(t*1.7,0,-t));float vein=pow(max(1.-abs(m-.5)*13.,0.),3.);
    float patchy=smoothstep(.40,.70,fbm(w*.8+vec3(t,0,t*.5)));
    float back=side==0?1.:.55;
    vec3 e=violet*(limb*(.60+.55*patchy)+.02)+pale*(vein*patchy*(.45+1.7*limb)+edge*1.5);
    e*=cover;limb*=cover;
    sum+=trans*e*fade*back;trans*=1.-clamp(.02+.34*limb+.22*vein*patchy,0.,.65)*fade*back;}}}
 o=vec4(sum,trans);}"""
# Film finish: shock refraction, motion blur, bloom, grade, impact frames.
# A thick layer of cumulus, marched at half size: lit from the sun side, shadowed underneath.
CLOUD_FS = """#version 330
in vec2 st;out vec4 o;uniform mat4 cinv;uniform vec3 ceye,ctint,sun;uniform float t,cbase,ctop;
uniform vec4 holes[4];uniform sampler2D depth;uniform sampler3D puffs,heads;uniform vec3 drift;
uniform vec3 hero0,hero1;uniform float parting;uniform vec2 partk;   // partk: how much each fighter still parts it
uniform sampler2D front;                                // smoke and dust already in the picture: distance and opacity
uniform vec4 vortex;uniform float vclear,vspin;       // an orb drawing the deck in: centre, pull, radius already swallowed, turn
uniform float night;uniform vec4 lamp;uniform vec3 lampc;      // under a technique the sky goes dark and the blast lights the deck
// the fighters' force parts the vapour along the line of sight to each of them, so a cloud never hides the action
float parted(vec3 p){
 if(parting<=0.)return 1.;
 float ragged=1.+(textureLod(puffs,p*.09+vec3(0.,t*.13,0.),0.).r-.5)*.9,m=1.;
 for(int i=0;i<2;i++){vec3 to=(i==0?hero0:hero1)-ceye;float L=length(to);to/=max(L,1e-3);
  float along=dot(p-ceye,to);if(along<=0.||along>L+14.)continue;
  float off=length(p-ceye-to*along)*L/max(along,1.)*ragged;          // a cone: the same size on screen at any depth
  float open_=mix(.015,1.,smoothstep(2.8,9.5,off));
  m=min(m,mix(1.,mix(open_,1.,smoothstep(L+2.,L+14.,along)),i==0?partk.x:partk.y));}              // the vapour closes again well behind them
 return mix(1.,m,parting);}
float dens(vec3 p,bool fine){
 float h=(p.y-cbase)/(ctop-cbase);if(h<0.||h>1.)return 0.;
 float left=1.;
 if(vortex.w>0.){vec2 to=p.xz-vortex.xz;float r=length(to),fall=exp(-r/19.);
  float arm=.5+.5*cos(3.*atan(to.y,to.x)+9.*log(r+2.)+vspin*5.);                 // the deck winds into three arms
  left=mix(1.,smoothstep(.05,.70,arm),vortex.w*min(fall*1.5,1.)*.85)
      *smoothstep(vclear-2.5,vclear+4.5,r+(textureLod(puffs,p*.07,0.).r-.5)*7.);
  if(left<=0.)return 0.;
  float a=vortex.w*(vspin+2.4)*fall;
  p.xz=vortex.xz+mat2(cos(a),sin(a),-sin(a),cos(a))*to*(1.+vortex.w*(.3+.45*vspin)*fall);}    // billows turn and stream inward
 vec3 wind=vec3(t*.9,0.,t*.3)+vec3(drift.x,0.,drift.z);vec3 q=p+wind;
 float w=textureLod(puffs,vec3(q.x*.0085,.31,q.z*.0085),0.).r;               // where the weather heaps them up
 float b=textureLod(heads,q*vec3(.030,.043,.030),0.).r;                      // large rounded heads
 float shape=w*.78+b*.74-.66*h*h-.30*(1.-smoothstep(0.,.20,h));
 shape+=(textureLod(heads,q*vec3(.082,.100,.082)+.37,0.).r-.52)*.34;         // smaller heads standing on them
 shape+=(textureLod(puffs,q*.047+.61,0.).r-.5)*.16;
 // the deck has no flat floor or ceiling: each column starts and ends at its own height
 float hn=h+(textureLod(heads,q*vec3(.052,.020,.052)+.17,0.).r-.5)*.62+(textureLod(puffs,q*.071+.29,0.).r-.5)*.22;
 shape+=.07-.70*smoothstep(.56,1.04,hn)-.52*(1.-smoothstep(-.04,.36,hn));
 if(shape<.50)return 0.;
 if(fine){vec3 r=q+vec3(0.,-t*.5,0.);
  vec2 curl=textureLod(heads,r*.058+.43,0.).rg-.5;r+=vec3(curl.x,curl.y*.6,-curl.x)*1.5;   // edges curl a little without smearing into streaks
  float e=textureLod(heads,r*.115,0.).g,f=textureLod(heads,r*.27+.21,0.).g;shape-=((1.-e)*.17+(1.-f)*.07-.11);
  float frayed=1.-smoothstep(.56,.74,shape);                       // only the skin frays; the heart stays solid
  shape-=frayed*((1.-textureLod(heads,r*.63+.11,0.).g)*.11+(1.-textureLod(heads,r*1.45+.57,0.).g)*.028-.059);}
 float d=mix(.22,1.,smoothstep(.62,.80,shape))*smoothstep(.535,.705,shape)*smoothstep(0.,.16,h)*(1.-smoothstep(.80,1.,h));
 for(int i=0;i<4;i++){if(holes[i].w<=0.)continue;float r=distance(p.xz,holes[i].xy)+(b-.5)*4.;
  d*=mix(1.,smoothstep(holes[i].z-1.0,holes[i].z+1.8,r),min(holes[i].w*1.5,1.));}
 return d*left;}
void main(){
 float z=texture(depth,st).r;
 vec4 q=cinv*vec4(st*2.-1.,z*2.-1.,1.);vec3 d=q.xyz/q.w-ceye;float far=length(d);d/=far;
 if(z>.999999)far=1e5;
 // Under a technique the dark rock is hardly told from the air round it, and vapour cut off along its outline
 // reads as a pasted square: there the deck laps round distant edges, by what the pixels about this one can see.
 float near8[16];float reach=far;bool lap=night>0.&&far>12.;
 float turn8=fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.00911,.06284))))*.7;
 if(lap)for(int i=0;i<16;i++){float a8=float(i)*2.39996+turn8;                // a filled disc, wide across the frame
  vec2 st8=st+vec2(cos(a8),sin(a8)*1.78)*(.070*sqrt((float(i)+.5)/16.));
  float z8=texture(depth,st8).r;vec4 q8=cinv*vec4(st8*2.-1.,z8*2.-1.,1.);float f8=z8>.999999?1e5:length(q8.xyz/q8.w-ceye);
  near8[i]=f8<12.?far:f8;reach=max(reach,near8[i]);}
 float dy=abs(d.y)<1e-4?1e-4:d.y;
 float a0=(cbase-ceye.y)/dy,a1=(ctop-ceye.y)/dy;
 float t0=max(min(a0,a1),1.5),t1=min(min(max(a0,a1),reach),420.);
 o=vec4(0.);if(t1<=t0)return;
 float jit=fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
 float dt=clamp((t1-t0)/220.,.08,.36);float s=t0+dt*(.25+.5*jit);
 vec3 acc=vec3(0.);float al=0.,shown=0.;
 vec4 fr=texture(front,st);float sdist=fr.a>.003?fr.r/fr.a:1e9;
 float mu=dot(d,sun);
 float phase=.62*(1.-.36)/pow(1.36-1.2*mu,1.5)+.38*(1.-.09)/pow(1.09+.6*mu,1.5);   // strong forward scatter, a little back
 for(int i=0;i<320&&s<t1;i++){
  vec3 p=ceye+d*s;float rho=dens(p,s<120.);
  if(rho>.002)rho*=parted(p);
  if(rho>.002){
   float tau=0.,len=.45,far_=0.;
   for(int j=0;j<5;j++){far_+=len;tau+=dens(p+sun*far_,j<2&&s<70.)*len;len*=1.75;}
   float h=clamp((p.y-cbase)/(ctop-cbase),0.,1.);
   float lit=1.08*exp(-tau*1.55)+.19*exp(-tau*.30);                               // direct light plus what scatters inward
   float powder=1.-.6*exp(-rho*2.6);
   vec3 sky=mix(vec3(.21,.14,.42),vec3(.46,.33,.68),h)+vec3(.20,.06,.10)*(1.-h)*(1.-h);
   vec3 sunlight=mix(vec3(.90,.52,.58),vec3(1.38,.72,.34),clamp(mu*.5+.5,0.,1.));
   vec3 c=sky*(.60+.40*exp(-tau*.45))*(.82+.30*h)+sunlight*lit*powder*(.50+.22*min(phase,3.));
   c+=vec3(1.1,.60,.26)*pow(max(mu,0.),8.)*exp(-tau*.6)*(1.-rho*.55);          // bright lining against the sun
   float rim=0.;for(int k=0;k<4;k++)if(holes[k].w>0.)rim+=exp(-pow((distance(p.xz,holes[k].xy)-holes[k].z-1.)*.6,2.))*holes[k].w;
   c=mix(c,vec3(1.5,1.25,1.15),min(rim,1.)*.7);
   c=mix(c,c*ctint*1.7,clamp(length(vec3(1.)-ctint),0.,1.)*.75);
   c=mix(vec3(1.0,.60,.52)*ctint,c,exp(-s/300.));
   if(night>0.){vec3 to=lamp.xyz-p;float r=max(length(to),.1);to/=r;
    float shade_=exp(-dens(p+to*1.1,false)*1.7-dens(p+to*3.0,false)*1.7);    // the side turned to the blast catches it
    c*=mix(vec3(1.),vec3(.33,.26,.48),night);
    c+=lampc*lamp.w*night*(.12+.88*shade_)*(260./(260.+r*r))*1.9;}
   float a=(1.-exp(-rho*dt*2.3))*smoothstep(1.5,11.,s)*exp(-max(s-170.,0.)/150.);
   if(lap){float seen=smoothstep(0.,3.,far-s);for(int k=0;k<16;k++)seen+=smoothstep(0.,3.,near8[k]-s);a*=seen/17.;}
   else if(far<1e5)a*=smoothstep(0.,3.,far-s);                              // vapour thins where it meets rock, never slices it
   float vis=1.-min(fr.a,1.)*smoothstep(sdist-1.,sdist+1.5,s);        // cloud beyond the smoke is dimmed by it
  acc+=(1.-al)*a*c*vis;shown+=(1.-al)*a*vis;al+=(1.-al)*a;
   if(al>.985)break;
  }
  s+=dt;dt=max(dt,s*.0068);
 }
 o=vec4(acc,shown);}"""
def puff_noise(n=64):
    """Tileable 3D noise: red holds round billows, green the fine cauliflower breakup."""
    rng = np.random.default_rng(5)
    def value(f):
        g = rng.random((f, f, f))
        x = np.arange(n) * f / n; i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u); j = (i + 1) % f
        a = g[i] * (1 - u)[:, None, None] + g[j] * u[:, None, None]
        a = a[:, i] * (1 - u)[None, :, None] + a[:, j] * u[None, :, None]
        return a[:, :, i] * (1 - u)[None, None, :] + a[:, :, j] * u[None, None, :]
    def stretch(a):
        lo, hi = np.percentile(a, (2, 98)); return np.clip((a - lo) / (hi - lo), 0, 1)
    billow = stretch(.55 * value(4) + .3 * value(8) + .15 * value(16))
    fine = stretch(.6 * np.abs(value(8) * 2 - 1) + .4 * np.abs(value(16) * 2 - 1))
    return (np.stack([billow, fine], -1) * 255 + .5).astype("u1").tobytes()
POST_FS = """#version 330
in vec2 st;out vec4 o;uniform sampler2D img,vol;uniform float t,flash,aberr,dark,lines,speed;uniform int smoke;uniform vec4 keep;
uniform vec4 sk[6];uniform vec4 shock;uniform vec4 slash_;uniform vec2 focus,pan,sunpos;uniform int impact;uniform vec3 inkcol;uniform sampler2D depth;uniform float shaft,stop_,white,dof,fz;uniform vec4 world,bubble;uniform vec3 hero0w,hero1w;uniform float crisp;
uniform sampler2D cloudtex;uniform float smear,near_;uniform mat4 vinv,pvp;uniform vec3 travel,veye;
uniform vec3 voff,sunw;uniform float airk;uniform vec3 ceye;uniform float clouds,calt,inside_k;uniform vec4 holes[4];
uniform sampler2D wet,landz;uniform float wet_;
uniform vec4 sc[6],sm[6];
""" + NOISE + """
float iz(vec2 uv){return max(1.-texture(depth,uv).r,1e-6);}
float ink(vec2 uv){float c=iz(uv);vec2 p=vec2(1.3/1280.,1.3/720.);
 float l=iz(uv+vec2(p.x,0))+iz(uv-vec2(p.x,0))+iz(uv+vec2(0,p.y))+iz(uv-vec2(0,p.y))-4.*c;
 return smoothstep(.05,.22,abs(l)/c)*smoothstep(.0012,.006,c);}
// thrown water carries its own depth but must not be given drawn outlines
float dry_(vec2 uv){if(wet_<=0.)return 1.;vec2 p=vec2(3.5/1280.,3.5/720.);
 float m=texture(wet,uv).r+texture(wet,uv+vec2(p.x,0)).r+texture(wet,uv-vec2(p.x,0)).r+texture(wet,uv+vec2(0,p.y)).r+texture(wet,uv-vec2(0,p.y)).r;
 return 1.-smoothstep(.0004,.006,m);}
// drawn outlines belong to the fighters and their weapons, not to the landscape behind them
float solo_(vec2 uv){vec2 p=vec2(2./1280.,2./720.);float near_=2.,m=0.;
 // the line belongs to whatever is in front: where rock passes in front of a fighter, no line is drawn along it
 for(int i=0;i<5;i++){vec2 q=uv+p*(i==0?vec2(0):i==1?vec2(1,0):i==2?vec2(-1,0):i==3?vec2(0,1):vec2(0,-1));
  float d=texture(depth,q).r;if(d<near_){near_=d;m=step(3e-7,texture(landz,q).r-d);}}
 return m;}
float up_(){return log2(float(textureSize(img,0).y)/720.);}
// a rock sweeping past the lens is far inside the focus plane: it goes soft, and its outline spreads over what is behind
uniform float fgd;
float fg_(vec2 p){float z=texture(depth,p).r;if(z>=.999999)return 0.;vec4 q=vinv*vec4(p*2.-1.,z*2.-1.,1.);
 return 1.-smoothstep(fgd*.8,fgd,length(q.xyz/q.w-veye));}
vec3 lens_(vec2 uv){vec3 base=texture(img,uv).rgb;
 if(fgd>0.){vec3 s=vec3(0);float cov=0.;vec2 p=vec2(1./1280.,1./720.)*5.;
  for(int i=0;i<32;i++){float a=float(i)*2.39996;vec2 q=uv+vec2(cos(a),sin(a))*p*sqrt((float(i)+.5)/32.);
   s+=textureLod(img,q,.9+up_()).rgb;cov+=fg_(q);}
  float m=max(fg_(uv),clamp(cov/16.,0.,1.));if(m>0.)return mix(base,s/32.,m);}
 if(dof<=0.)return base;
 float z=max(1.-texture(depth,uv).r,1e-6);float b=clamp((fz-z)/fz*dof*1.6-.12,0.,1.);if(b<=0.)return base;
 // a filled disc of taps: with only a ring of them every small bright point came out as a little cross of copies
 vec3 s=vec3(0);vec2 p=vec2(1./1280.,1./720.)*(2.+11.*b);
 for(int i=0;i<32;i++){float a=float(i)*2.39996;s+=textureLod(img,uv+vec2(cos(a),sin(a))*p*sqrt((float(i)+.5)/32.),1.+1.6*b+up_()).rgb;}
 return mix(base,s/32.,smoothstep(0.,.25,b));}
vec3 scene(vec2 uv){vec4 v=texture(vol,uv);return mix(lens_(uv),vec3(.055,.02,.09),ink(uv)*.8*dry_(uv)*solo_(uv)*(smoke==1?smoothstep(.6,.95,texture(img,uv).a):1.)*(1.-step(.8,dot(texture(img,uv).rgb,vec3(.33))))*(1.-min(dof,1.))*(1.-smoothstep(.12,.55,dot(v.rgb,vec3(.3,.6,.1)))))*v.a+v.rgb;}
float fb3(vec2 p){return .57*vn(vec3(p,.7))+.29*vn(vec3(p*2.13,1.9))+.14*vn(vec3(p*4.7,3.1));}
float veil_=0.;                                                    // the smoothed cloud cover at this pixel
uniform float orbs_;
vec3 cloudlayer(vec3 col,vec2 uv){
 // the deck is marched with a dithered start: a soft five pixel filter takes the dither's dots out
 vec2 px=1./vec2(textureSize(cloudtex,0));vec4 c=vec4(0);
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)
  c+=texture(cloudtex,uv+px*1.2*vec2(x,y))*((x==0?6.:5.)*(y==0?6.:5.)/256.);   // same as a 5x5 bell, in nine taps
 if(orbs_>0.){vec3 e_=textureLod(vol,uv,1.).rgb;                  // energy hanging above the deck stays in front of it
  c*=1.-orbs_*smoothstep(.02,.35,max(e_.r,max(e_.g,e_.b)));}
 veil_=c.a*clouds;
 // bright rims behind a cloud must not punch through it
 col=mix(col,min(col,vec3(.75)),smoothstep(0.,.45,c.a*clouds));
 col=col*(1.-c.a*clouds)+c.rgb*clouds;
 float hole=0.;for(int i=0;i<4;i++)if(holes[i].w>0.)hole=max(hole,1.-smoothstep(holes[i].z-1.,holes[i].z+1.,distance(ceye.xz,holes[i].xy)));
 float inside=exp(-pow((ceye.y-calt)*.22,2.))*clouds*inside_k*(1.-hole);
 return mix(col,vec3(1.08,.92,.95)+.18*(fb3(uv*vec2(5.,3.)+vec2(0.,t*4.))-.5),inside*.55);}
// Low mist lying in the valleys between the far ranges, so one layer reads against the next.
// The haze takes its depth from the same footprint as the lens and motion blur, so it never cuts a hard edge
// into a background that is out of focus.
vec3 mist(vec3 col,vec2 uv,vec2 streak){
 if(airk<=0.)return col;
 float soft_=2.;if(dof>0.){float z0=max(1.-texture(depth,uv).r,1e-6);soft_+=15.*clamp((fz-z0)/fz*dof*1.6-.12,0.,1.);}
 vec2 r=vec2(soft_/1280.,soft_/720.);
 float sum=0.;vec3 look=vec3(0);vec2 where=vec2(0);float wn=0.;
 for(int i=0;i<12;i++){float a=float(i)*2.39996,q=sqrt((float(i)+.5)/12.);
  vec2 p=uv+vec2(cos(a),sin(a))*q*r+streak*(float(i)/11.-.5);
  float z=texture(depth,p).r;if(z>=.999999)continue;
  vec4 h=vinv*vec4(p*2.-1.,z*2.-1.,1.);vec3 d=h.xyz/h.w-veye;float dist=length(d);if(dist<24.)continue;
  float y=d.y+veye.y+voff.y;
  float k=(exp(-abs(y-.6)/4.2)+exp(-abs(y+19.5)/6.5))*smoothstep(20.,62.,dist);
  sum+=k;look+=d/dist*k;where+=(d.xz+veye.xz+voff.xz)*k;wn+=k;}
 if(wn<=1e-4)return col;                                   // next to no haze: nothing to average
 where/=wn;float n=fbm(vec3(where*.05+vec2(t*.07,0.),.3));
 float amount=clamp(sum/12.*(.35+1.3*smoothstep(.40,.70,n)),0.,1.)*.66*airk;
 float s=max(dot(look/max(length(look),1e-6),sunw),0.);
 return mix(col,mix(vec3(.45,.40,.72),vec3(1.08,.64,.50),s*s),amount);}
// something standing nearer than the background that streaks past: a fighter, the ground they are over
float close_(vec2 p){float z=texture(depth,p).r;if(z>=.999999)return 0.;vec4 q=vinv*vec4(p*2.-1.,z*2.-1.,1.);
 return step(length(q.xyz/q.w-veye),near_);}
void main(){
 vec2 uv=st;vec2 asp=vec2(16./9.,1);
 if(shock.z>0.){vec2 d=(uv-shock.xy)*asp;float r=length(d);float x=(r-shock.z)/.06;
  uv-=d/max(r,1e-4)/asp*shock.w*x*exp(-x*x);}
 float squeeze=0.;vec2 split=vec2(0);                       // air bent by every shock front in view
 for(int i=0;i<6;i++){if(sc[i].z<=0.)continue;vec2 d=st-sc[i].xy;
  float l=length(vec2(sm[i].x*d.x+sm[i].z*d.y,sm[i].y*d.x+sm[i].w*d.y));float x=(l-.96)/.13;
  if(abs(x)<3.){float band=exp(-x*x);uv-=normalize(d*asp+1e-5)/asp*sc[i].z*(x*1.6+.5)*band;squeeze+=band*sc[i].z;split+=normalize(d*asp+1e-5)/asp*sc[i].z*band*.07;}}
 float br=9.;
 if(bubble.w>0.){vec2 d=(uv-bubble.xy)*asp;br=length(d)/bubble.z;
  if(br<1.){uv=bubble.xy+d*(1.-.2*(1.-br*br)*bubble.w)/asp;}}
 vec2 rad=uv-focus;vec3 col=vec3(0);
 vec2 mv=vec2(0);
 if(smear>0.){float z=texture(depth,uv).r;vec4 q=vinv*vec4(uv*2.-1.,z*2.-1.,1.);vec3 wp=q.xyz/q.w;
  if(z<.999999&&length(wp-veye)>near_){vec4 pr=pvp*vec4(wp+travel,1.);
   if(pr.w>.1){mv=(uv-(pr.xy/pr.w*.5+.5))*.8*smear;float L=length(mv);if(L>.042)mv*=.042/L;}}}
 if(dot(mv,mv)>0.){float k=0.;                               // feathered beside a silhouette, so its edge never breaks into steps
  for(int i=0;i<8;i++){float a=float(i)*.7854;k+=close_(uv+vec2(cos(a)/1280.,sin(a)/720.)*3.);}
  mv*=max(1.-k/4.,0.);}
 float guard=smoothstep(0.,.005,length(mv));                 // the background streak never drags a fighter's colour out with it
 // how much of this pixel is one of the two fighters: a coloured domain and its streaks must not swallow them
 float body_=0.;vec3 bw=vec3(1e5);
 if(crisp>0.){float z=texture(depth,uv).r;
  if(z<.999999){vec4 q=vinv*vec4(uv*2.-1.,z*2.-1.,1.);vec3 w=q.xyz/q.w;
   bw=w;body_=crisp*(1.-smoothstep(1.35,1.85,min(length(w-hero0w),length(w-hero1w))));}}
 // the smear eases off around both fighters, so their faces stay readable while the world streaks past
 float hold=mix(.30,1.,smoothstep(.07,.24,min(length((st-keep.xy)*asp),length((st-keep.zw)*asp))));
 hold*=1.-.75*body_;
 // enough taps for the length of the blur, with a per-pixel offset, so thin lines smear instead of splitting into stripes
 float span=length((pan+rad*speed+mv)*vec2(1280,720));
 int taps=int(clamp(span*float(textureSize(img,0).y)/720./1.6,9.,72.));
 float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
 float seen=.002;col=scene(uv)*seen;
 for(int i=0;i<taps;i++){float s=clamp((float(i)+jit)/float(taps-1),0.,1.)-.5;vec2 off=(pan*s+rad*speed*s+mv*s)*hold;
  float w=guard>0.?1.-guard*close_(uv+off):1.;if(w<=0.)continue;seen+=w;
  col.r+=w*scene(uv+off+rad*aberr+split).r;col.g+=w*scene(uv+off).g;col.b+=w*scene(uv+off-rad*aberr-split).b;}
 col/=seen;
 col*=1.+min(squeeze*5.,.22);
 {float zs=texture(depth,st).r;vec4 qs=vinv*vec4(st*2.-1.,zs*2.-1.,1.);float dist=zs<.999999?length(qs.xyz/qs.w-veye):1e5;
  for(int i=0;i<6;i++){if(sc[i].z<=0.)continue;vec2 d=st-sc[i].xy;
   vec2 e=vec2(sm[i].x*d.x+sm[i].z*d.y,sm[i].y*d.x+sm[i].w*d.y);float l=length(e);
   if(l<.4||l>1.5)continue;
   vec2 dir=e/l;float seed=sc[i].x*31.+float(i)*7.3;
   float broad=vn(vec3(dir*4.5,seed+t*3.)),torn=broad*.6+vn(vec3(dir*14.,seed-t*5.))*.4;
   // a ring that fills the screen keeps a thin skin, so it never turns into a flat white sheet
   float wide_=min(1.,.11*sqrt(abs(sm[i].x*sm[i].w-sm[i].y*sm[i].z)));
   float edge=1.02+(mix(broad,torn,.3)-.5)*.40*mix(.20,1.,wide_);       // a front of air: it billows, it has no teeth
   float rim=exp(-pow((l-edge)/(l<edge?.008+.057*wide_:.004+.014*wide_),2.))*smoothstep(.42,.80,mix(broad,torn,.3))*.50*mix(.55,1.,wide_);    // the compressed skin: soft, broken
   float gaps=smoothstep(.34,.62,vn(vec3(dir*1.9,seed*3.+t*1.3)));                        // whole arcs are missing: never a closed disc
   float wake=smoothstep(edge-.04-.28*wide_,edge,l)*(1.-smoothstep(edge-.02*wide_,edge+.03+.11*wide_,l))*wide_;
   float fibre=smoothstep(.60,.90,vn(vec3(dir*46.,l*3.5-t*9.+seed)));
   float open_=smoothstep(sc[i].w-1.5,sc[i].w+.5,dist);                                    // hidden behind what stands nearer
   vec3 tone=mix(sk[i].rgb,vec3(1.),.45);
   col+=(1.05-clamp(col,0.,1.))*(tone*rim+sk[i].rgb*wake*wake*wake*(.01+.22*fibre*torn))*sk[i].a*open_*gaps;}}
 col=mist(col,uv,pan+rad*speed+mv);
 if(clouds>0.)col=cloudlayer(col,uv);
 vec3 glow=vec3(0),soft=vec3(0);float wsum=0.,ssum=0.;
 for(int m=2;m<=6;m++){float px=exp2(float(m));
  for(int i=0;i<8;i++){float a=float(i)*.7854+float(m);vec2 off=vec2(cos(a),sin(a))*px*1.1/vec2(1280,720);
   float lv=float(m)+up_();vec3 c=textureLod(img,uv+off,lv).rgb*textureLod(vol,uv+off,lv).a+textureLod(vol,uv+off,lv).rgb;
   glow+=min(max(c-1.,0.),vec3(1.6));wsum+=1.;          // a huge blast blooms, it does not white out its own detail
   if(m>=4){soft+=max(c-.60,0.);ssum+=1.;}}}
 col+=glow/wsum*1.5*(1.-.8*smoothstep(0.,.7,veil_));
 // anamorphic streak of very bright areas
 vec3 streak=vec3(0);for(int i=-32;i<=32;i++){vec2 off=vec2(float(i)*.0056,0);                       // a flat flare, not a soft block
  streak+=min(max(textureLod(img,uv+off,3.3+up_()).rgb+textureLod(vol,uv+off,3.3+up_()).rgb-1.4,0.),vec3(2.2))*(1.-abs(float(i))/33.);}
 streak*=.24;
 col+=streak*vec3(.035,.03,.09);
 col+=flash;
 if(shaft>0.){vec2 stp=(sunpos-uv)/48.;vec2 q=uv+stp*jit;float acc=0.,w=1.;
  for(int i=0;i<48;i++){q+=stp;
   acc+=w*step(.999999,texture(depth,q).r)*texture(vol,q).a*exp(-length((q-sunpos)*asp)*1.5)*smoothstep(.22,.95,dot(textureLod(img,q,1.+up_()).rgb,vec3(.3,.6,.1)));w*=.975;}
  vec2 sv=normalize((uv-sunpos)*asp+1e-5);                        // sampled round a circle, so the rays have no seam
  float streak_=.35+1.5*pow(vn(vec3(sv*11.,t*.45+3.)),2.)+.5*vn(vec3(sv*29.,t*.8+9.));
  float zn=texture(depth,uv).r;float air_=1.;
  if(zn<.999999){vec4 hn=vinv*vec4(uv*2.-1.,zn*2.-1.,1.);air_=mix(.30,1.,smoothstep(4.,40.,length(hn.xyz/hn.w-veye)));}
  col+=vec3(1.,.62,.36)*(1.-exp(-acc*.13))*shaft*.44*streak_*air_*(1.-.45*dot(clamp(col,0.,1.),vec3(.3,.6,.1)));}
 // the exposure closes down a little where the lens looks into the sun
 if(shaft>0.)col*=1.-.20*clamp(shaft*1.4,0.,1.)*exp(-length((uv-sunpos)*asp)*1.6);
 // highlight roll-off that keeps the hue: the brightest channel is compressed and the others follow it, so a sunset
 // or a blast stays orange and yellow, and only the very hottest cores bleach toward white
 {col=max(col,vec3(0));float peak=max(col.r,max(col.g,col.b));
  if(peak>.76){float top_=1.-.0576/(peak-.52);
   col*=top_/peak;col=mix(col,vec3(top_),1.-1./(.22*(peak-top_)+1.));}}
 // diffusion: only what is bright spreads, and it wraps round the edges of what stands in front of it
 soft=1.-exp(-soft/max(ssum,1.)*2.6);
 col=1.-(1.-clamp(col,0.,1.))*(1.-soft*(1.-.6*body_)*vec3(.62,.52,.55)*(1.-.85*smoothstep(.40,.88,dot(col,vec3(.3,.6,.1)))));
 // lens reflections: only when the sun itself is in the frame and nothing stands before it
 if(shaft>0.&&all(greaterThan(sunpos,vec2(0.)))&&all(lessThan(sunpos,vec2(1.)))){
  float seen_=0.;for(int i=0;i<5;i++)seen_+=step(.999999,texture(depth,sunpos+vec2(cos(float(i)*1.2566),sin(float(i)*1.2566))*.012*float(i>0)).r)/5.;
  if(seen_>0.){vec2 axis_=vec2(.5)-sunpos;vec3 fl=vec3(0);
   for(int i=0;i<5;i++){float fi=float(i);float k_=i==0?.45:(i==1?.85:(i==2?1.30:(i==3?1.62:2.05)));
    float R=i==0?.020:(i==1?.048:(i==2?.030:(i==3?.085:.055)));
    vec2 d=(uv-(sunpos+axis_*k_))*asp;d=abs(d);
    float hex=max(d.x*.866+d.y*.5,d.y)/R;
    vec3 tone=i==1?vec3(.35,.70,1.0):(i==3?vec3(.75,.40,1.0):vec3(1.0,.66,.32));
    fl+=tone*(1.-smoothstep(.82,1.,hex))*(.35+.65*hex*hex)*(i==3?.035:.075);}
   vec2 sd_=(uv-sunpos)*asp;
   fl+=vec3(1.,.72,.45)*exp(-abs(sd_.y)*190.)*exp(-abs(sd_.x)*3.2)*.20;
   col+=(1.-clamp(col,0.,1.))*fl*seen_*shaft*1.25;}}
 // a warm wash from the sun's side and a cool one falling away from it
 if(shaft>0.){float k=shaft*1.25,sd=length((st-sunpos)*asp);
  col=1.-(1.-col)*(1.-vec3(1.,.56,.28)*exp(-sd*sd*1.0)*.21*k);
  col*=mix(vec3(1.),vec3(.76,.83,1.10),smoothstep(.5,1.6,sd)*.65*k);}
 float l=dot(col,vec3(.21,.72,.07));
 col=mix(vec3(l),col,1.12);col=(col-.5)*1.08+.5;
 col+=mix(vec3(-.012,-.006,.028),vec3(.03,.012,-.018),smoothstep(.2,.8,l));
 if(world.a>0.){float y=dot(col,vec3(.25,.65,.1));
  vec3 m=mix(vec3(.012,.0,.035),world.rgb,smoothstep(.0,.55,y));m=mix(m,vec3(1.),smoothstep(.6,1.05,y));
  float sat=max(col.r,max(col.g,col.b))-min(col.r,min(col.g,col.b));
  col=mix(col,m,world.a*(1.-smoothstep(.28,.62,sat))*(1.-.85*body_));}
 // the blue fighter inside a blue domain: the piled-up light may brighten him but not take his own colour away
 if(body_>0.&&world.r<.3&&world.g<.5&&world.b>.9){float l_=dot(col,vec3(.25,.65,.1));
  vec3 n_=normalize(bw-hero1w),e_=normalize(veye-bw);               // the round of his body, lit from above, with a bright rim
  float sun_=smoothstep(-.55,.95,dot(n_,normalize(vec3(.35,.80,.45)))),rim_=pow(1.-clamp(dot(n_,e_),0.,1.),2.5);
  vec3 own_=mix(vec3(.02,.30,.76),vec3(.24,.86,1.08),sun_)+vec3(.50,.76,.90)*rim_*.65+vec3(1.2)*pow(sun_,18.)*.75;
  col=mix(col,clamp(own_*max(2.05*l_-.42,.30),0.,1.),.64*min(world.a/.48,1.)*body_*(1.-smoothstep(1.10,1.45,length(bw-hero1w)))*smoothstep(.30,.62,l_));}
 if(bubble.w>0.){
  if(br>1.){float y=dot(col,vec3(.3,.6,.1));col=mix(col,vec3(y)*vec3(.55,.62,.8),.55*bubble.w);}
  float rim=exp(-pow((br-1.)*22.,2.))+.35*smoothstep(.7,1.,br)*step(br,1.);
  float a=atan(st.y-bubble.y,(st.x-bubble.x)*1.78);
  vec3 iri=.6+.4*cos(a*3.+t*9.+vec3(0,2.1,4.2));
  col+=rim*mix(vec3(1),iri,.55)*bubble.w*.85;
  col+=vec3(1.)*bubble.w*exp(-dot((st-bubble.xy)*asp/bubble.z-vec2(-.42,.55),(st-bubble.xy)*asp/bubble.z-vec2(-.42,.55))*40.)*.8;}
 vec2 d=(st-focus)*asp;float ang=atan(d.y,d.x),r=length(d);
 float su=ang*46.,sid=floor(su),beat_=floor(t*24.);
 float sh=h13(vec3(sid,beat_,1.)),sh2=h13(vec3(sid,beat_,7.)),sh3=h13(vec3(sid,beat_,13.));
 float from_=.40+.42*sh2,tip=smoothstep(from_,from_+.55,r);
 float half_=(.05+.20*sh3*sh3)*tip,aa=46./(max(r,.05)*1080.)+half_*.9;
 float ray=step(.80,sh)*(1.-smoothstep(half_-aa,half_+aa,abs(fract(su)-.5-(sh2-.5)*.3)))*step(.001,half_);
 if(lines>0.){
  float hair=.35+.9*smoothstep(.2,.8,vn(vec3(fract(su)*9.+sid*7.3,r*5.-t*22.,sid)));
  float broken=.3+.7*smoothstep(.25,.6,vn(vec3(sid*3.1,r*11.-t*38.,beat_)));
  float su2=ang*131.,sid2=floor(su2),w2=(.08+.16*h13(vec3(sid2,beat_,29.)))*tip;
  float fine=step(.90,h13(vec3(sid2,beat_,23.)))*(1.-smoothstep(w2*.3,w2+131./(max(r,.05)*1080.),abs(fract(su2)-.5)))*smoothstep(.45,.9,r);
  col+=(1.02-clamp(col,0.,1.))*(ray*hair*broken*(.20+.36*tip)+fine*.13)*lines*smoothstep(.34,.72,r);}
 if(stop_>0.){float g=dot(col,vec3(.3,.6,.1));col=mix(col,vec3(g)*vec3(.82,.9,1.12)*1.04,stop_*.82*(1.-smoothstep(.25,.6,col.r-col.b)));}
 if(impact>0){float g=dot(col,vec3(.3,.6,.1));
  float ink=step(.62,h13(vec3(floor(ang*55.),float(impact),4.)))*smoothstep(.10,.55,r);
  float m=step(.46,g+(vn(vec3(st*vec2(60,34),float(impact)))-.5)*.25);
  m=mix(m,0.,ink);if(impact==2)m=1.-m;col=mix(vec3(.02,0,.04),mix(vec3(1.),inkcol,smoothstep(.04,.45,r)),m);
  if(abs(slash_.z)+abs(slash_.w)>0.){vec2 q=(st-slash_.xy)*vec2(1.7778,1.);
   float run=dot(q,slash_.zw),miss=abs(dot(q,vec2(-slash_.w,slash_.z))),wide=.016*(1.-smoothstep(.15,.85,abs(run)))+.0012;
   col=mix(col,vec3(.02,0,.04),1.-smoothstep(wide*2.6-.0012,wide*2.6+.0012,miss));
   col=mix(col,vec3(1.),1.-smoothstep(wide-.0012,wide+.0012,miss));}}
 if(white>0.){float n=fbm(vec3(st*vec2(3.5,2.2)+vec2(0,t*1.7),t*.8));col=mix(col,vec3(.86,.85,.95)+n*.18,clamp(white*1.6-(1.-n)*.6*(1.-white),0.,1.));}
 col*=1.-.32*pow(length((st-.5)*vec2(1.25,1.1)),2.4);
 float bar=step(abs(st.y-.5),.5-.062*dark);
 col+=(h13(vec3(gl_FragCoord.xy,t*97.))-.5)*.022;
 o=vec4(col*bar,1);}"""

# lines of the lens pass that can be switched off one at a time to find what causes a fault
_POST_PARTS = {
    'mist': ('col=mist(col,uv,pan+rad*speed+mv);', ''),
    'glow': ('col+=glow/wsum*1.5', 'col+=glow/wsum*0.'),
    'streak': ('col+=streak*vec3(.035,.03,.09);', ''),
    'sun_rays': ('if(shaft>0.){vec2 stp', 'if(false){vec2 stp'),
    'diffusion': ('soft=1.-exp(-soft/max(ssum,1.)*2.6);', 'soft=vec3(0);'),
    'lens_flare': ('if(shaft>0.&&all(', 'if(false&&all('),
    'shock': ('col*=1.+min(squeeze*5.,.22);', 'col*=1.;'),
}

def post_source(off):
    s = POST_FS
    for name, (old, new) in _POST_PARTS.items():
        assert s.count(old) == 1, old
        if name in off: s = s.replace(old, new)
    return s

# ---------------------------------------------------------------- battlefield
MOUNDS = ((-4.5,4.6,2.0),(3.2,5.2,2.3),(7.5,-3.8,1.8),(-6.5,-3.6,1.7),(0.5,8.5,2.6),(8.5,3.0,1.2))
def meadow_points():
    rng = np.random.default_rng(11); out = []
    for x, z, r in MOUNDS:
        n = int(r * r * 420)
        d = np.sqrt(rng.uniform(0, 1, n)) * r * .82; a = rng.uniform(0, 2 * pi, n)
        for dd, aa, s in zip(d, a, rng.uniform(0, 1, n)):
            out.append((x + cos(aa) * dd, .30 - .10 * dd / r, z + sin(aa) * dd, s))
    return np.array(out, 'f4')
def icosphere(n):
    g = (1 + 5 ** .5) / 2
    p = [norm(v(*a)) for a in ((-1,g,0),(1,g,0),(-1,-g,0),(1,-g,0),(0,-1,g),(0,1,g),
                                (0,-1,-g),(0,1,-g),(g,0,-1),(g,0,1),(-g,0,-1),(-g,0,1))]
    f = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
         (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    tris = [[p[i] for i in a] for a in f]
    for _ in range(n):
        nxt = []
        for a, b, c in tris:
            ab, bc, ca = norm(a + b), norm(b + c), norm(c + a)
            nxt += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
        tris = nxt
    return tris

def pillar(rng, base, radius, height, taper=.55, maxrows=999):
    """Weathered rock column: fluted sides, ledges between the strata, a grass cap."""
    sides, rows = 13, min(maxrows, max(6, int(height * 1.5)))
    flute = rng.uniform(.80, 1.18, sides); flute = (flute * 2 + np.roll(flute, 1)) / 3      # runs the whole height
    swell = np.interp(np.linspace(0, 4, rows + 1), np.arange(5), rng.uniform(.82, 1.14, 5))  # bulges and waists
    band = np.cumsum(rng.uniform(1.6, 3.4, 40)); hard = rng.uniform(.88, 1.13, 41)            # strata: hard ones stick out
    jag = rng.uniform(.92, 1.08, (rows + 1, sides))
    lean = rng.uniform(-.07, .07, 2)
    if height > 2. and radius >= 1.:                      # carved columns: keep the big swells, calm the per-vertex noise
        jag = 1. + (jag - 1.) * .3; hard = 1. + (hard - 1.) * .55
    def pt(r, s):
        u = r / rows; k = s % sides; a = 2 * pi * k / sides + .12 * sin(u * 5 + radius)
        rr = radius * flute[k] * swell[r] * hard[np.searchsorted(band, u * height + .25 * sin(k * 1.9))] * jag[r, k] * (1.18 - taper * u ** 1.3)
        return v(base[0] + cos(a) * rr + lean[0] * u * height, u * height - .4 + (jag[r, (s + 3) % sides] - 1) * 2. * (0 < r < rows),
                 base[1] + sin(a) * rr + lean[1] * u * height)
    carve = height > 2. and radius >= 1.                  # low mounds stay smooth
    nx, ny = (2, 3) if carve else (1, 1)
    coarse = np.array([[pt(r, s) for s in range(sides)] for r in range(rows + 1)])
    ledge = np.random.default_rng(int(abs(base[0] * 131 + base[1] * 977)) + 5)   # its own dice: the layout does not move
    nc = sides * nx
    column = np.cumsum(ledge.random(nc) < .55); column %= column[-1] if column[-1] > 0 else 1    # jointed columns, 1-3 faces wide
    block = ledge.uniform(-.14, .07, (nc + 1, 48)); tall = ledge.uniform(2.2, 4.6, nc + 1); shift = ledge.uniform(0, 4.6, nc + 1)
    chip = ledge.uniform(-.008, .008, (rows * ny + 1, nc)); scree = ledge.uniform(.4, 1.5, nc)
    bench = ledge.uniform(4.2, 6.8); first = ledge.uniform(0, 6.8)
    def fine(j, i):
        r, v_ = divmod(j, ny); s, u_ = divmod(i % nc, nx)
        r1 = min(r + 1, rows); v_, u_ = v_ / ny, u_ / nx
        p = (coarse[r, s] * (1 - u_) + coarse[r, (s + 1) % sides] * u_) * (1 - v_) + (coarse[r1, s] * (1 - u_) + coarse[r1, (s + 1) % sides] * u_) * v_
        if not carve: return p
        y = p[1]; k = i % nc; c = column[k]
        d = block[c, int((y + shift[c]) / tall[c]) % 48] + chip[j, k]
        if column[k - 1] != c and (int((y + shift[c]) / 1.3) + c) % 3: d -= .06   # the joint between two columns, broken up by wedged blocks
        f = ((y + first + .45 * sin(k * .48)) % bench) / bench
        if f < .14: d += .085                                                     # a hard bed standing proud
        elif f > .88: d -= .06                                                    # and the hollow weathered under it
        foot = max(1. - max(y, 0.) / 1.5, 0.)
        d += .24 * foot * foot * scree[k]                                         # fallen stone heaped at the base
        u = (y + .4) / height
        ax, az = base[0] + lean[0] * u * height, base[1] + lean[1] * u * height
        return v(ax + (p[0] - ax) * (1 + d), y, az + (p[2] - az) * (1 + d))
    grid = [[fine(j, i) for i in range(sides * nx)] for j in range(rows * ny + 1)]
    tris = []
    for j in range(rows * ny):
        for i in range(sides * nx):
            a, b, c, d = grid[j][i], grid[j][(i + 1) % (sides * nx)], grid[j + 1][(i + 1) % (sides * nx)], grid[j + 1][i]
            tris += [((a, c, b), 0.), ((a, d, c), 0.)]
    top = v(base[0] + lean[0] * height, height - .1, base[1] + lean[1] * height)
    for i in range(sides * nx):
        tris.append(((grid[-1][i], top, grid[-1][(i + 1) % (sides * nx)]), 1.))
    seeds = [v(base[0] + rng.uniform(-radius, radius), rng.uniform(0, height),
               base[1] + rng.uniform(-radius, radius)) for _ in range(int(height * 2.5) + 4)]
    ids = rng.uniform(0, 1, len(seeds))
    out = []
    mids = np.array([(a + b + c) / 3 for (a, b, c), _ in tris])
    nearest = np.argmin(((mids[:, None, :] - np.array(seeds)[None]) ** 2).sum(-1), axis=1)
    total = {}
    for (a, b, c), cap in tris:
        n = np.cross(b - a, c - a); m = (a + b + c) / 3
        u = (m[1] + .4) / height
        outward = v(0, 1, 0) if cap else m - v(base[0] + lean[0] * u * height, m[1], base[1] + lean[1] * u * height)
        if np.dot(n, outward) < 0: n = -n
        for q in (a, b, c):
            key = q.round(3).tobytes(); total[key] = total.get(key, 0) + n
    for ((a, b, c), cap), k in zip(tris, nearest):
        for q in (a, b, c):
            out.append((*q, *norm(total[q.round(3).tobytes()]), *seeds[k], ids[k], cap, base[0], height - .4, base[1], radius))
    return out

def battlefield():
    rng = np.random.default_rng(7)
    data = []
    # Near pillars stand beside the fighting line (the x axis, z = 0).
    for x, z, r, h in ((-9.5,-1.0,2.0,8.5),(-12,4.5,1.6,6),(-13,-6,2.4,11),(-5,-8,1.5,5),
                       (1,-10,2.2,9),(7,-8.5,1.4,4.5),(11,-5,2.0,7.5),(-3,9,1.3,3.2),
                       (5,11,1.7,5.5),(13,6,2.2,8),(16,-12,3,13),(-18,10,3,10)):
        data += pillar(rng, (x, z), r, h)
    for x, z, r in MOUNDS:
        data += pillar(rng, (x, z), r, .75)
    for i in range(46):                         # distant mountain ring
        a = 2 * pi * i / 46 + rng.uniform(-.05, .05); d = rng.uniform(34, 62)
        data += pillar(rng, (cos(a) * d, sin(a) * d), rng.uniform(2.5, 6), rng.uniform(7, 24))
    return np.array(data, 'f4')



# Sword light. Every segment arrives as one point; the geometry shader opens it into a strip
# of the blade's width, and the fragment shader paints a white-hot core, a torn inner side,
# running filaments and a thin dark contour that makes the stroke read against a bright sky.
RIBBON_VS = """#version 330
in vec3 a,b,sa,sb;in vec4 shape;in vec4 tint;in float seed;
out vec3 A,B,SA,SB;out vec4 W,T;out float S;
void main(){A=a;B=b;SA=sa;SB=sb;W=shape;T=tint;S=seed;}"""
SLASH_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=4) out;
in vec3 A[],B[],SA[],SB[];in vec4 W[],T[];in float S[];
out vec2 uv;out vec4 col;out float sd;
uniform mat4 vp;uniform vec3 eye;
void corner(vec3 p,float u,float v,float k){uv=vec2(u,v);col=T[0]*vec4(1,1,1,k);sd=S[0];gl_Position=vp*vec4(p,1.);EmitVertex();}
void main(){
 vec3 sa=SA[0],sb=SB[0];
 if(S[0]>999.&&S[0]<2999.){vec3 along=B[0]-A[0];
  sa=normalize(cross(along,eye-A[0])+vec3(1e-5))*1.7;sb=sa;}                    // room for the halo round the thread
 float wa=W[0].x,wb=W[0].y,ka=1.,kb=1.;
 if(S[0]>499.&&S[0]<999.){                            // a drawn line thinner than a pixel breaks into dashes: widen and dim it
  wa=max(wa,distance(A[0],eye)*.0016);wb=max(wb,distance(B[0],eye)*.0016);
  ka=mix(1.,W[0].x/wa,.4);kb=mix(1.,W[0].y/wb,.4);}
 corner(A[0]-sa*wa,W[0].z,-1.,ka);corner(A[0]+sa*wa,W[0].z,1.,ka);
 corner(B[0]-sb*wb,W[0].w,-1.,kb);corner(B[0]+sb*wb,W[0].w,1.,kb);
 EndPrimitive();}"""
RIBBON_FS = """#version 330
in vec2 uv;in vec4 col;in float sd;out vec4 o;uniform float t;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
void main(){
 float u=uv.x,v=uv.y;
 if(sd>2999.){                                        // a blade of compressed wind; v = +1 is its cutting edge
  float s0=mod(sd,100.)*1.73,lost=sd>3199.?1.-col.a:0.;        // a severed blade burns away as it fades
  float warp=vn(vec2(u*5.-t*9.+s0,v*2.))-.5;
  float a1=vn(vec2(v*7.+warp*1.6+s0,u*2.2-t*13.)),a2=vn(vec2(v*19.+warp*2.4,u*3.6-t*21.+s0)),a3=vn(vec2(v*43.-s0,u*6.-t*31.));
  float flow=a1*.55+a2*.30+a3*.15;
  float ragged=v+(vn(vec2(u*11.-t*17.,s0*3.))-.5)*1.25*(.30+u)+(a2-.5)*.75;        // the lee side tears into streamers
  float shape=smoothstep(1.,.90,v)*smoothstep(-1.,-.38,ragged)*smoothstep(0.,.14,u)*smoothstep(1.,.97,u);
  if(lost>0.)shape*=smoothstep(lost-.12,lost+.12,vn(vec2(u*9.+s0,v*4.))*1.1);
  float hot=exp(-pow((v-.80)*10.,2.)),sheen=exp(-pow((v-.62)*2.7,2.));
  float thread=pow(smoothstep(.56,.90,a2),2.)+pow(smoothstep(.60,.93,a3),2.)*1.1;
  vec3 c=col.rgb*vec3(.08,.30,.95)*(.14+1.05*smoothstep(.36,.72,flow))+col.rgb*thread*.85
        +vec3(.78,.93,1.)*thread*smoothstep(-.1,.9,v)*1.1+col.rgb*sheen*(.30+.55*a1)+vec3(1.9,2.35,2.7)*hot*(.65+.55*a1);
  float k=shape*col.a;
  o=vec4(c*k,k*(.16+.34*smoothstep(.34,.75,flow)+.30*hot));return;}
 if(sd>1999.){                                        // speed line: a dry brush stroke, pointed and broken
  float s0=sd-2000.;
  float tip=pow(max(sin(clamp(u,0.,1.)*3.14159),0.),.55)*mix(.3,1.,smoothstep(0.,.85,u));
  float hair=smoothstep(.22,.80,vn(vec2(v*6.5+s0,u*1.3+s0*3.)))*.75+smoothstep(.3,.75,vn(vec2(v*17.-s0,u*3.)))*.45;
  float gap=.35+.65*smoothstep(.18,.55,vn(vec2(u*7.-t*19.+s0,v*1.6)));
  float soft=exp(-v*v*5.5);
  float a=col.a*tip*soft*gap*(.25+hair);
  vec3 c=mix(col.rgb,vec3(1.),.35+.5*exp(-v*v*30.))*1.15;
  o=vec4(c*a,a*.35);return;}
 if(sd>499.&&sd<999.){                                // drawn light: an even line with a bright core and a soft halo
  float d=abs(v),fw=max(fwidth(v),1e-4),k=min(34.,1.1/(fw*fw));        // the core is never narrower than a pixel
  vec3 c=mix(col.rgb,vec3(1.),.65)*exp(-d*d*k)*1.5*max(sqrt(k/34.),.4)+col.rgb*exp(-d*d*min(4.2,k))*.55*(1.-d);
  o=vec4(c*col.a,0.);return;}
 if(sd>999.){                                         // lightning: white-hot thread inside a coloured glow
  float d=abs(v),flick=.75+.5*vn(vec2(u*14.+sd,t*37.));
  // the thread never gets thinner than a pixel and a half, or a distant bolt breaks up into dots
  float thin=max(.052,fwidth(v)*1.35),core=exp(-d*d/(thin*thin)),glow=(.62*exp(-d*8.5)+.38*exp(-d*2.7))*(1.-d);
  // the white thread burns in fits: bright knots, stretches where only the coloured air is left
  float knot=smoothstep(.18,.72,vn(vec2(u*21.+sd*3.,floor(t*30.))));
  vec3 c=mix(col.rgb,vec3(1.),.85)*core*(1.0+4.6*knot)+col.rgb*glow*(.55+.75*knot)*flick;
  o=vec4(c*col.a*smoothstep(1.02,.9,u),0.);return;}
 // on a thin or distant stroke the fine grain is smaller than a pixel and would break it into dashes: fade it to its
 // average, and keep every edge at least a pixel soft
 float fw=max(fwidth(v),1e-4);
 float n=vn(vec2(u*9.-t*14.+sd,v*3.+sd))*.65+mix(vn(vec2(u*23.-t*25.,v*7.-sd)),.5,smoothstep(.35,.9,fw*7.))*.35;
 float outer=smoothstep(.90+fw*.5,.70-fw*.5,v);
 float inner=smoothstep(-1.,.35,v+(n-.55)*1.15);
 float body=outer*inner;
 // far off, the bright edge is thinner than a pixel and would sparkle into a row of dots: widen it to
 // about a pixel and dim it by the same amount
 float sharp=min(7.0,.75/max(fwidth(v),1e-4));
 float core=exp(-pow((v-.50)*sharp,2.))*(sharp/7.0);
 float thread=mix(pow(vn(vec2(u*4.-t*9.,v*13.+sd*3.)),4.),.10,smoothstep(.3,.8,fw*13.))*smoothstep(-1.,-.2,v)*outer;
 vec3 hue=col.rgb;
 vec3 c=hue*(body*(.28+.80*smoothstep(-.6,.6,v))+thread*1.5)+mix(hue,vec3(1.),.80)*core*1.65;
 c+=hue*exp(-pow((v-.45)*1.7,2.))*.16;
 float edge=smoothstep(.72-fw*.5,.86+fw*.5,v)*smoothstep(1.,.90-fw*.5,v);
 float ends=smoothstep(0.,.05,u)*smoothstep(1.,.94,u);
 float a=col.a*ends;
 o=vec4(c*a,edge*.55*a);}"""
