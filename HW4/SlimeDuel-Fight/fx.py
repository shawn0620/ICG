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
in vec3 pos,nrm,chunk;in float seed,cap;out vec3 vP,vN,vC;out float vS,vK;uniform vec3 off;
void main(){vP=pos-off;vN=nrm;vC=chunk-off;vS=seed;vK=cap;}"""
ROCK_GS = """#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=18) out;
in vec3 vP[],vN[],vC[];in float vS[],vK[];
uniform mat4 vp;uniform float t;uniform vec4 blast[14];uniform float reach_[14];uniform float flip;uniform vec3 lensA,lensB;uniform vec4 cutm;uniform float cuth;
out vec3 P,N;out float K,H;
vec3 rot(vec3 p,vec3 a,float g){return p*cos(g)+cross(a,p)*sin(g)+a*dot(a,p)*(1.-cos(g));}
vec3 out_[6];
void face(int a,int b,int c,float k){
 vec3 n=normalize(cross(out_[b]-out_[a],out_[c]-out_[a])+1e-6);
 int ids[3]=int[3](a,b,c);
 for(int i=0;i<3;i++){P=out_[ids[i]];N=n;K=k;gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
 EndPrimitive();}
void main(){
 vec3 c=vC[0];float s=vS[0];float age=0.;vec3 vel=vec3(0);
 vec3 ab=lensB-lensA;float u=clamp(dot(c-lensA,ab)/dot(ab,ab),0.,1.);
 if((vK[0]>-.5||vK[0]<-1.5)&&u<.82&&distance(c,lensA+ab*u)<2.6)return;                // -1: rocks meant to cross the lens
 if(vK[0]<-1.5&&t<21.45)return;                                                        // -2: peaks that only stand once the chase has arrived
 for(int i=0;i<14;i++){
  float d=distance(c,blast[i].xyz);float reach=reach_[i];
  float a=t-blast[i].w-d/26.;
  if(a>0.&&d<reach&&a>age){age=a;vec3 dir=normalize(c-blast[i].xyz+vec3(0,.6,0));
   vel=dir*(16.*(1.-d/reach)+3.+5.*s)+vec3(0,4.*s,0);}}
 vec3 axis=normalize(vec3(s-.5,fract(s*7.)-.5,fract(s*13.)-.3));
 vec3 move=vel*(1.-exp(-1.6*age))/1.6+vec3(0,-4.5*age*age,0);
 float ang=age*(3.+9.*s);
 if(t>cutm.w&&distance(c.xz,cutm.xy)<cutm.z&&c.y>cuth+.38*(c.x-cutm.x)){  // the top half slides off
  float u=t-cutm.w;move+=normalize(vec3(-1,-.38,.3))*min(u*u*75.+u*16.,19.);H=max(.001,u*.5);}
 for(int i=0;i<3;i++){
  vec3 top=vP[i];vec3 back=vP[i]-vN[i]*(.25+.35*s);
  float shrink=age>0.?.92:1.;
  vec3 a0=rot((top-c)*shrink,axis,ang),a1=rot((back-c)*shrink,axis,ang);
  out_[i]=c+a0+move;
  out_[i+3]=c+a1+move;}
 H=age;
 face(0,1,2,vK[0]);
 if(age>0.){float kb=2.;face(3,5,4,kb);
  face(0,3,4,kb);face(0,4,1,kb);face(1,4,5,kb);face(1,5,2,kb);face(2,5,3,kb);}
}"""
ROCK_FS = """#version 330
in vec3 P,N;in float K,H;out vec4 o;uniform vec3 eye,sun;uniform vec4 glow;uniform float dark;uniform mat4 sunmap;uniform sampler2D shade,rockn;uniform vec3 off;
""" + NOISE + AERIAL + """
void main(){
 vec3 n=normalize(N);vec3 view=normalize(eye-P);if(dot(n,view)<0.)n=-n;
 vec3 W=P+off;float e=.04;float b=fbm(W*1.9);
 vec3 bump=vec3(fbm((W+vec3(e,0,0))*1.9),fbm((W+vec3(0,e,0))*1.9),fbm((W+vec3(0,0,e))*1.9))-b;
 vec3 tw=pow(abs(n),vec3(4.));tw/=tw.x+tw.y+tw.z;
 vec3 dn=(texture(rockn,W.zy*.16).rgb*tw.x+texture(rockn,W.xz*.16).rgb*tw.y+texture(rockn,W.xy*.16).rgb*tw.z)*2.-1.;
 n=normalize(n+vec3(dn.x,0.,dn.y)*.55);
 n=normalize(n-bump*9.);
 float strata=.5+.5*sin(W.y*2.7+3.*vn(W*.7));
 vec3 alb=mix(vec3(.13,.085,.12),vec3(.36,.22,.21),strata*.6+b*.5);
 alb*=.72+.55*fbm(W*vec3(.6,5.,.6));
 float red=smoothstep(-38.,-52.,W.x);
 alb=mix(alb,mix(vec3(.30,.10,.07),vec3(.74,.40,.21),strata*.8+b*.3)*(.7+.6*fbm(W*vec3(.4,4.,.4))),red);
 float level=length(vec2((W.x+5.)/1.25,W.z))<47.?0.:-22.;
 alb=mix(alb,vec3(.10,.17,.09),smoothstep(.55,.9,n.y)*smoothstep(.42,.62,fbm(W*.9))*(1.-red));
 alb*=mix(.42,1.,smoothstep(.05,1.3,W.y-level));
 if(K>.5&&K<1.5)alb=mix(vec3(.11,.23,.12),vec3(.34,.42,.16),b);
 if(K>1.5)alb*=.62;
 float nl=max(dot(n,sun),0.);vec3 sp=(sunmap*vec4(P+n*.25,1)).xyz*.5+.5;float lit=1.;
 if(all(lessThan(abs(sp.xy-.5),vec2(.49)))){lit=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
   lit+=step(sp.z-.0025,texture(shade,sp.xy+vec2(x,y)/1400.).r)/9.;}
 float dif=mix(nl,smoothstep(.04,.14,nl)*.5+smoothstep(.42,.58,nl)*.5,.4)*lit;float sky=.5+.5*n.y;
 vec3 col=alb*(vec3(2.3,1.30,.74)*dif+vec3(.46,.42,.82)*sky+vec3(.20,.13,.13));
 col+=vec3(1.,.45,.35)*pow(1.-max(dot(n,view),0.),4.)*max(dot(-view,sun)+.6,0.)*.45;
 vec3 l=glow.xyz-P;float d=length(l);
 col+=alb*vec3(.75,.2,1.6)*glow.w*max(dot(n,l/d),0.)*14./(2.+d*d*.25);
 col*=mix(1.,.42,dark);
 if(H>0.&&K>1.5&&K<3.5)col+=vec3(2.2,.5,.12)*exp(-H*4.5)*smoothstep(.60,.82,vn(P*4.));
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
 col*=mix(vec3(1),vec3(.30,.22,.55),dark);
 if(domk>0.){
  float ang=acos(clamp(dot(d,normalize(vec3(0,0,-1))),-1.,1.));float front=domk*3.5-ang;
  vec3 b=mix(domc*.62,vec3(.008,.004,.025),smoothstep(0.,.55,h));
  float az=atan(d.z,d.x);
  b+=domc*pow(vn(vec3(az*18.,d.y*4.-t*2.2,1.)),4.)*1.3*smoothstep(-.05,.3,d.y)*beams;
  b+=domc*pow(fbm(vec3(d.xz*3.+vec2(t*.15,0),d.y*5.)),3.)*1.4;
  float s=acos(clamp(dot(d,sun),-1.,1.));
  b*=smoothstep(.085,.097,s);b+=domc*3.*exp(-pow((s-.105)*55.,2.))+domc*.7*exp(-s*6.)*step(.097,s);
  col=mix(col,b,smoothstep(0.,.1,front));
  col+=vec3(1.4)*exp(-pow(front*11.,2.))*step(domk,.995);}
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
layout(points) in;layout(triangle_strip,max_vertices=9) out;
in float S[];uniform mat4 vp;uniform vec3 eye;uniform float t,flip;uniform vec4 blast[14];uniform vec4 crat[7];out vec3 P;out float H;
void main(){
 vec3 r=gl_in[0].gl_Position.xyz;float s=S[0];
 for(int i=0;i<7;i++){float a=t-crat[i].w;if(a>0.){if(distance(r.xz,crat[i].xy)<crat[i].z*1.55)return;}}
 vec3 bend=vec3(.10*sin(t*2.6+s*23.),0,.08*cos(t*2.1+s*17.));
 for(int i=0;i<14;i++){vec2 d=r.xz-blast[i].xz;float a=t-blast[i].w-length(d)/26.;
  if(a>0.&&a<2.)bend.xz+=normalize(d+1e-3)*min(a*12.,1.)*exp(-a*2.2)*.6*(1.+.3*sin(a*22.+s*9.));}
 vec3 side=normalize(cross(vec3(0,1,0),eye-r))*(.030+.02*s);float h=.30+.34*s;
 for(int k=0;k<5;k++){float u=float(k)/4.;
  vec3 c=r+vec3(0,h*u*(1.-min(length(bend.xz),.8)*.55*u),0)+bend*u*u;
  for(int e=0;e<2;e++){if(k==4&&e==1)continue;
   P=c+side*(1.-u)*(e==0?-1.:1.);H=u;gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}}
 EndPrimitive();}"""
GRASS_FS = """#version 330
in vec3 P;in float H;out vec4 o;uniform vec3 eye;uniform float dark;uniform vec4 glow;
void main(){vec3 col=mix(vec3(.04,.10,.09),vec3(.55,.62,.22),H*H);col+=vec3(.5,.22,.08)*pow(H,4.);
 vec3 l=glow.xyz-P;col+=vec3(.4,.1,.8)*glow.w*H*6./(3.+dot(l,l)*.4);
 col*=mix(vec3(1),vec3(.45,.4,.8),dark);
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
uniform vec4 ball[3];uniform vec3 tint[3];uniform vec4 boom;uniform float boomsize;
""" + NOISE + """
vec2 hit(vec3 ro,vec3 rd,vec3 c,float r){vec3 q=ro-c;float b=dot(q,rd),h=b*b-dot(q,q)+r*r;
 if(h<0.)return vec2(1,-1);h=sqrt(h);return vec2(max(-b-h,0.),-b+h);}
void main(){
 vec4 q=inv*vec4(st*2.-1.,texture(depth,st).r*2.-1.,1);vec3 wp=q.xyz/q.w;
 float limit=length(wp-eye);vec3 rd=(wp-eye)/limit;
 vec3 sum=vec3(0);float trans=1.;float jit=h13(vec3(gl_FragCoord.xy,t*60.));
 for(int k=0;k<3;k++){float R=ball[k].w;if(R<=0.)continue;
  vec3 c=ball[k].xyz;vec2 s=hit(eye,rd,c,R*2.2);s.y=min(s.y,limit);
  if(s.y>s.x){float dt=(s.y-s.x)/34.;
   for(int i=0;i<34;i++){vec3 p=eye+rd*(s.x+dt*(float(i)+jit));vec3 l=(p-c)/R;float d=length(l);
    float sw=t*5.+d*3.;vec3 w=vec3(l.x*cos(sw)-l.z*sin(sw),l.y,l.x*sin(sw)+l.z*cos(sw));
    float n=fbm(w*2.6+vec3(0,t*2.,0));
    float shell=exp(-pow((d-.92-(n-.5)*.65)*7.,2.));
    float core=smoothstep(.55,.1,d);
    float halo=exp(-d*2.4)*.16;
    float fil=pow(max(1.-abs(fbm(w*4.3-t*3.)-.5)*7.,0.),3.)*smoothstep(1.7,.9,d);
    vec3 e=tint[k]*(shell*2.6+halo+fil*1.6)+vec3(1.)*core*.5*(k==2?0.:1.);
    sum+=e*dt/R*1.7;
    if(k==2)trans*=exp(-smoothstep(.8,.2,d)*dt/R*5.);}}}
 if(boom.w>0.){float age=boom.w;float R=(1.5+15.*(1.-exp(-age*2.2)))*boomsize;
  vec2 s=hit(eye,rd,boom.xyz,R);s.y=min(s.y,limit);
  if(s.y>s.x){float dt=(s.y-s.x)/56.;
   for(int i=0;i<56&&trans>.02;i++){vec3 p=eye+rd*(s.x+dt*(float(i)+jit));vec3 l=p-boom.xyz;
    float d=length(l)/R;vec3 w=l/R*3.2-normalize(l+1e-3)*age*1.3;
    float n=fbm(w*1.5)+(vn(w*7.)-.5)*.22;float dens=clamp((n*1.9-d*1.25+.12-max(age-.7,0.)*.62)*3.5,0.,1.)*smoothstep(1.,.86,d);
    if(dens<=0.)continue;
    float heat=clamp(1.75-d*1.35-age*.48+(n-.5)*2.6,0.,1.);
    float lit=clamp((n-fbm((w+vec3(.25,.35,.1))*1.5))*4.+.45,0.,1.);
    vec3 smoke=mix(vec3(.10,.05,.17),vec3(1.05,.52,.55),lit);
    vec3 fire=mix(vec3(.45,.05,.9),vec3(2.6,.55,1.9),smoothstep(.2,.6,heat));
    fire=mix(fire,vec3(5.,3.8,4.2),smoothstep(.7,1.,heat));
    float a=1.-exp(-dens*dt*1.5);
    sum+=trans*a*mix(smoke,fire,smoothstep(.05,.4,heat));trans*=1.-a;}}}
 o=vec4(sum,trans);}"""
# Film finish: shock refraction, motion blur, bloom, grade, impact frames.
# A thick layer of cumulus, marched at half size: lit from the sun side, shadowed underneath.
CLOUD_FS = """#version 330
in vec2 st;out vec4 o;uniform mat4 cinv;uniform vec3 ceye,ctint,sun;uniform float t,cbase,ctop;
uniform vec4 holes[4];uniform sampler2D depth;uniform sampler3D puffs;uniform vec3 drift;
float dens(vec3 p,bool fine){
 float h=(p.y-cbase)/(ctop-cbase);if(h<0.||h>1.)return 0.;
 vec3 wind=vec3(t*.9,0.,t*.3)+vec3(drift.x,0.,drift.z);vec3 q=p+wind;
 float w=textureLod(puffs,vec3(q.x*.0085,.31,q.z*.0085),0.).r;
 float b=textureLod(puffs,q*vec3(.034,.052,.034),0.).r;
 float shape=w*.75+b*.75-.62*h*h-.30*(1.-smoothstep(0.,.22,h));
 if(fine){float e=textureLod(puffs,(q+vec3(0.,-t*.5,0.))*.125,0.).g;shape-=(e-.5)*.30;}
 float d=smoothstep(.52,.70,shape);
 for(int i=0;i<4;i++){if(holes[i].w<=0.)continue;float r=distance(p.xz,holes[i].xy)+(b-.5)*4.;
  d*=mix(1.,smoothstep(holes[i].z-1.0,holes[i].z+1.8,r),min(holes[i].w*1.5,1.));}
 return d;}
void main(){
 float z=texture(depth,st).r;
 vec4 q=cinv*vec4(st*2.-1.,z*2.-1.,1.);vec3 d=q.xyz/q.w-ceye;float far=length(d);d/=far;
 if(z>.999999)far=1e5;
 float dy=abs(d.y)<1e-4?1e-4:d.y;
 float a0=(cbase-ceye.y)/dy,a1=(ctop-ceye.y)/dy;
 float t0=max(min(a0,a1),1.5),t1=min(min(max(a0,a1),far),420.);
 o=vec4(0.);if(t1<=t0)return;
 float jit=fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
 float dt=clamp((t1-t0)/32.,.4,1.05);float s=t0+dt*jit;
 vec3 acc=vec3(0.);float al=0.;
 float mu=max(dot(d,sun),0.);
 for(int i=0;i<56&&s<t1;i++){
  vec3 p=ceye+d*s;float rho=dens(p,s<90.);
  if(rho>.002){
   float shade=dens(p+sun*1.3,false)+dens(p+sun*3.6,false)*.8;
   float h=(p.y-cbase)/(ctop-cbase);
   float lit=exp(-shade*1.5);
   vec3 c=mix(vec3(.34,.21,.46),vec3(1.34,.86,.66),lit);
   c+=vec3(.16,.12,.14)*h*h+vec3(.75,.42,.20)*pow(mu,9.)*lit+vec3(.30,.10,.16)*(1.-h)*(1.-lit)*.6;
   float rim=0.;for(int k=0;k<4;k++)if(holes[k].w>0.)rim+=exp(-pow((distance(p.xz,holes[k].xy)-holes[k].z-1.)*.6,2.))*holes[k].w;
   c=mix(c,vec3(1.5,1.25,1.15),min(rim,1.)*.7);
   c=mix(c,c*ctint*1.7,clamp(length(vec3(1.)-ctint),0.,1.)*.75);
   c=mix(vec3(1.0,.60,.52)*ctint,c,exp(-s/300.));
   float a=(1.-exp(-rho*dt*1.25))*smoothstep(1.5,11.,s)*exp(-max(s-170.,0.)/150.);
   acc+=(1.-al)*a*c;al+=(1.-al)*a;
   if(al>.97)break;
  }
  s+=dt;dt=max(dt,s*.035);
 }
 o=vec4(acc,al);}"""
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
in vec2 st;out vec4 o;uniform sampler2D img,vol;uniform float t,flash,aberr,dark,lines,speed;uniform int smoke;
uniform vec4 shock;uniform vec2 focus,pan,sunpos;uniform int impact;uniform vec3 inkcol;uniform sampler2D depth;uniform float shaft,stop_,white,dof,fz;uniform vec4 world,bubble;
uniform sampler2D cloudtex;uniform float smear,near_;uniform mat4 vinv,pvp;uniform vec3 travel,veye;uniform vec3 ceye;uniform float clouds,calt,inside_k;uniform vec4 holes[4];
""" + NOISE + """
float iz(vec2 uv){return max(1.-texture(depth,uv).r,1e-6);}
float ink(vec2 uv){float c=iz(uv);vec2 p=vec2(1.3/1280.,1.3/720.);
 float l=iz(uv+vec2(p.x,0))+iz(uv-vec2(p.x,0))+iz(uv+vec2(0,p.y))+iz(uv-vec2(0,p.y))-4.*c;
 return smoothstep(.05,.22,abs(l)/c)*smoothstep(.0012,.006,c);}
vec3 lens_(vec2 uv){vec3 base=texture(img,uv).rgb;if(dof<=0.)return base;
 float z=max(1.-texture(depth,uv).r,1e-6);float b=clamp((fz-z)/fz*dof*1.6-.12,0.,1.);if(b<=0.)return base;
 vec3 s=vec3(0);vec2 p=vec2(1./1280.,1./720.)*(2.+11.*b);
 for(int i=0;i<8;i++){float a=float(i)*.7854+.4;s+=textureLod(img,uv+vec2(cos(a),sin(a))*p*(i%2==0?1.:.55),1.+1.6*b).rgb;}
 return mix(base,s/8.,smoothstep(0.,.25,b));}
vec3 scene(vec2 uv){vec4 v=texture(vol,uv);return mix(lens_(uv),vec3(.055,.02,.09),ink(uv)*.8*(smoke==1?smoothstep(.6,.95,texture(img,uv).a):1.)*(1.-step(.8,dot(texture(img,uv).rgb,vec3(.33))))*(1.-min(dof,1.)))*v.a+v.rgb;}
float fb3(vec2 p){return .57*vn(vec3(p,.7))+.29*vn(vec3(p*2.13,1.9))+.14*vn(vec3(p*4.7,3.1));}
vec3 cloudlayer(vec3 col,vec2 uv){
 vec2 px=vec2(1./640.,1./360.);
 vec4 c=texture(cloudtex,uv)*.28+(texture(cloudtex,uv+px*vec2(1.1,.5))+texture(cloudtex,uv+px*vec2(-.5,1.1))
   +texture(cloudtex,uv+px*vec2(-1.1,-.5))+texture(cloudtex,uv+px*vec2(.5,-1.1)))*.18;
 col=col*(1.-c.a*clouds)+c.rgb*clouds;
 float hole=0.;for(int i=0;i<4;i++)if(holes[i].w>0.)hole=max(hole,1.-smoothstep(holes[i].z-1.,holes[i].z+1.,distance(ceye.xz,holes[i].xy)));
 float inside=exp(-pow((ceye.y-calt)*.22,2.))*clouds*inside_k*(1.-hole);
 return mix(col,vec3(1.08,.92,.95)+.18*(fb3(uv*vec2(5.,3.)+vec2(0.,t*4.))-.5),inside*.55);}
void main(){
 vec2 uv=st;vec2 asp=vec2(16./9.,1);
 if(shock.z>0.){vec2 d=(uv-shock.xy)*asp;float r=length(d);float x=(r-shock.z)/.06;
  uv-=d/max(r,1e-4)/asp*shock.w*x*exp(-x*x);}
 float br=9.;
 if(bubble.w>0.){vec2 d=(uv-bubble.xy)*asp;br=length(d)/bubble.z;
  if(br<1.){uv=bubble.xy+d*(1.-.2*(1.-br*br)*bubble.w)/asp;}}
 vec2 rad=uv-focus;vec3 col=vec3(0);
 vec2 mv=vec2(0);
 if(smear>0.){float z=texture(depth,uv).r;vec4 q=vinv*vec4(uv*2.-1.,z*2.-1.,1.);vec3 wp=q.xyz/q.w;
  if(z<.999999&&length(wp-veye)>near_){vec4 pr=pvp*vec4(wp+travel,1.);
   if(pr.w>.1){mv=(uv-(pr.xy/pr.w*.5+.5))*.8*smear;float L=length(mv);if(L>.085)mv*=.085/L;}}}
 // enough taps for the length of the blur, with a per-pixel offset, so thin lines smear instead of splitting into stripes
 float span=length((pan+rad*speed+mv)*vec2(1280,720));
 int taps=int(clamp(span/3.5,9.,27.));
 float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
 for(int i=0;i<taps;i++){float s=clamp((float(i)+jit)/float(taps-1),0.,1.)-.5;vec2 off=pan*s+rad*speed*s+mv*s;
  col.r+=scene(uv+off+rad*aberr).r;col.g+=scene(uv+off).g;col.b+=scene(uv+off-rad*aberr).b;}
 col/=float(taps);
 if(clouds>0.)col=cloudlayer(col,uv);
 vec3 glow=vec3(0);float wsum=0.;
 for(int m=2;m<=6;m++){float px=exp2(float(m));
  for(int i=0;i<8;i++){float a=float(i)*.7854+float(m);vec2 off=vec2(cos(a),sin(a))*px*1.1/vec2(1280,720);
   vec3 c=textureLod(img,uv+off,float(m)).rgb*textureLod(vol,uv+off,float(m)).a+textureLod(vol,uv+off,float(m)).rgb;
   glow+=max(c-1.,0.);wsum+=1.;}}
 col+=glow/wsum*1.5;
 // anamorphic streak of very bright areas
 vec3 streak=vec3(0);for(int i=-12;i<=12;i++){vec2 off=vec2(float(i)*.014,0);
  streak+=max(textureLod(img,uv+off,4.5).rgb+textureLod(vol,uv+off,4.5).rgb-1.4,0.)*(1.-abs(float(i))/13.);}
 col+=streak*vec3(.035,.03,.09);
 col+=flash;
 if(shaft>0.){vec2 stp=(sunpos-uv)/40.;vec2 q=uv;float acc=0.,w=1.;
  for(int i=0;i<40;i++){q+=stp;acc+=w*step(.999999,texture(depth,q).r)*texture(vol,q).a*exp(-length((q-sunpos)*asp)*5.);w*=.965;}
  col+=vec3(1.,.55,.32)*acc*shaft*.022;}
 // filmic shoulder: untouched below .8, smooth roll-off above
 col=mix(col,.8+.2*(1.-exp(-(col-.8)*2.2)),step(.8,col));
 float l=dot(col,vec3(.21,.72,.07));
 col=mix(vec3(l),col,1.12);col=(col-.5)*1.08+.5;
 col+=mix(vec3(-.012,-.006,.028),vec3(.03,.012,-.018),smoothstep(.2,.8,l));
 if(world.a>0.){float y=dot(col,vec3(.25,.65,.1));
  vec3 m=mix(vec3(.012,.0,.035),world.rgb,smoothstep(.0,.55,y));m=mix(m,vec3(1.),smoothstep(.6,1.05,y));
  float sat=max(col.r,max(col.g,col.b))-min(col.r,min(col.g,col.b));
  col=mix(col,m,world.a*(1.-smoothstep(.28,.62,sat)));}
 if(bubble.w>0.){
  if(br>1.){float y=dot(col,vec3(.3,.6,.1));col=mix(col,vec3(y)*vec3(.55,.62,.8),.55*bubble.w);}
  float rim=exp(-pow((br-1.)*22.,2.))+.35*smoothstep(.7,1.,br)*step(br,1.);
  float a=atan(st.y-bubble.y,(st.x-bubble.x)*1.78);
  vec3 iri=.6+.4*cos(a*3.+t*9.+vec3(0,2.1,4.2));
  col+=rim*mix(vec3(1),iri,.55)*bubble.w*.85;
  col+=vec3(1.)*bubble.w*exp(-dot((st-bubble.xy)*asp/bubble.z-vec2(-.42,.55),(st-bubble.xy)*asp/bubble.z-vec2(-.42,.55))*40.)*.8;}
 vec2 d=(st-focus)*asp;float ang=atan(d.y,d.x),r=length(d);
 float ray=step(.90,h13(vec3(floor(ang*90.),floor(t*24.),1.)));
 col+=ray*lines*smoothstep(.42,.98,r)*.42;
 if(stop_>0.){float g=dot(col,vec3(.3,.6,.1));col=mix(col,vec3(g)*vec3(.82,.9,1.12)*1.04,stop_*.82*(1.-smoothstep(.25,.6,col.r-col.b)));}
 if(impact>0){float g=dot(col,vec3(.3,.6,.1));
  float ink=step(.62,h13(vec3(floor(ang*55.),float(impact),4.)))*smoothstep(.10,.55,r);
  float m=step(.46,g+(vn(vec3(st*vec2(60,34),float(impact)))-.5)*.25);
  m=mix(m,0.,ink);if(impact==2)m=1.-m;col=mix(vec3(.02,0,.04),mix(vec3(1.),inkcol,smoothstep(.04,.45,r)),m);}
 if(white>0.){float n=fbm(vec3(st*vec2(3.5,2.2)+vec2(0,t*1.7),t*.8));col=mix(col,vec3(.86,.85,.95)+n*.18,clamp(white*1.6-(1.-n)*.6*(1.-white),0.,1.));}
 col*=1.-.32*pow(length((st-.5)*vec2(1.25,1.1)),2.4);
 float bar=step(abs(st.y-.5),.5-.062*dark);
 col+=(h13(vec3(gl_FragCoord.xy,t*97.))-.5)*.022;
 o=vec4(col*bar,1);}"""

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
    def pt(r, s):
        u = r / rows; k = s % sides; a = 2 * pi * k / sides + .12 * sin(u * 5 + radius)
        rr = radius * flute[k] * swell[r] * hard[np.searchsorted(band, u * height + .25 * sin(k * 1.9))] * jag[r, k] * (1.18 - taper * u ** 1.3)
        return v(base[0] + cos(a) * rr + lean[0] * u * height, u * height - .4 + (jag[r, (s + 3) % sides] - 1) * 2. * (0 < r < rows),
                 base[1] + sin(a) * rr + lean[1] * u * height)
    tris = []
    for r in range(rows):
        for s in range(sides):
            a, b, c, d = pt(r, s), pt(r, s + 1), pt(r + 1, s + 1), pt(r + 1, s)
            tris += [((a, c, b), 0.), ((a, d, c), 0.)]
    top = v(base[0] + lean[0] * height, height - .1, base[1] + lean[1] * height)
    for s in range(sides):
        tris.append(((pt(rows, s), top, pt(rows, s + 1)), 1.))
    seeds = [v(base[0] + rng.uniform(-radius, radius), rng.uniform(0, height),
               base[1] + rng.uniform(-radius, radius)) for _ in range(int(height * 2.5) + 4)]
    ids = rng.uniform(0, 1, len(seeds))
    out = []
    for (a, b, c), cap in tris:
        mid = (a + b + c) / 3
        k = int(np.argmin([np.sum((mid - s) ** 2) for s in seeds]))
        n = norm(np.cross(b - a, c - a))
        for q in (a, b, c):
            out.append((*q, *n, *seeds[k], ids[k], cap))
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
uniform mat4 vp;
void corner(vec3 p,float u,float v){uv=vec2(u,v);col=T[0];sd=S[0];gl_Position=vp*vec4(p,1.);EmitVertex();}
void main(){
 corner(A[0]-SA[0]*W[0].x,W[0].z,-1.);corner(A[0]+SA[0]*W[0].x,W[0].z,1.);
 corner(B[0]-SB[0]*W[0].y,W[0].w,-1.);corner(B[0]+SB[0]*W[0].y,W[0].w,1.);
 EndPrimitive();}"""
RIBBON_FS = """#version 330
in vec2 uv;in vec4 col;in float sd;out vec4 o;uniform float t;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
void main(){
 float u=uv.x,v=uv.y;
 float n=vn(vec2(u*9.-t*14.+sd,v*3.+sd))*.65+vn(vec2(u*23.-t*25.,v*7.-sd))*.35;
 float outer=smoothstep(.90,.70,v);
 float inner=smoothstep(-1.,.35,v+(n-.55)*1.15);
 float body=outer*inner;
 float core=exp(-pow((v-.50)*7.0,2.));
 float thread=pow(vn(vec2(u*4.-t*9.,v*13.+sd*3.)),4.)*smoothstep(-1.,-.2,v)*outer;
 vec3 hue=col.rgb;
 vec3 c=hue*(body*(.28+.80*smoothstep(-.6,.6,v))+thread*1.5)+mix(hue,vec3(1.),.80)*core*1.65;
 c+=hue*exp(-pow((v-.45)*1.7,2.))*.16;
 float edge=smoothstep(.72,.86,v)*smoothstep(1.,.90,v);
 float ends=smoothstep(0.,.05,u)*smoothstep(1.,.94,u);
 float a=col.a*ends;
 o=vec4(c*a,edge*.55*a);}"""
