"""Background lighting: a full screen pass run after the landscape is drawn and before the characters are.

It reads the landscape's colour and depth and adds the light a film background is painted with:
contact shade in the crevices, a sunlit edge on every silhouette and ledge, cool light in the shadows,
and shafts of sunlight marched through the air against a wide shadow map of the pillars and mountains.
"""
import fx

FS = """#version 330
in vec2 st;out vec4 o;
uniform sampler2D img,depth,farsun;
uniform mat4 vinv,farmap;
uniform vec3 veye,voff,sun,domc;
uniform vec2 sunxy,px;
uniform float t,dark,air,domk;
uniform vec4 lpos[6],lcol[6],scar[8],isle[3];
""" + fx.NOISE + """
vec3 place(vec2 uv,float z){vec4 h=vinv*vec4(uv*2.-1.,z*2.-1.,1.);return h.xyz/h.w;}
float range_(vec2 uv){float z=texture(depth,uv).r;return z>=.999999?1e4:length(place(uv,z)-veye);}
float sunlit(vec3 p){
 vec3 s=(farmap*vec4(p,1)).xyz*.5+.5;
 if(any(greaterThan(abs(s.xy-.5),vec2(.498)))||s.z>1.)return 1.;
 return step(s.z-.0016,textureLod(farsun,s.xy,0.).r);}
void main(){
 vec4 src=textureLod(img,st,0.);vec3 col=max(src.rgb,vec3(0.));     // a negative here would blow up in the shadow fill below
 float z=texture(depth,st).r;bool geo=z<.999999;
 vec3 p=place(st,min(z,.999999));vec3 d=p-veye;float dist=length(d);vec3 dir=d/max(dist,1e-4);
 float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
 float scale=px.y*1080.;                                     // keeps widths the same at every output size
 if(geo){
  // the surface direction, taken from whichever neighbour lies on the same surface
  vec3 r1=place(st+vec2(px.x,0.),texture(depth,st+vec2(px.x,0.)).r)-p,l1=p-place(st-vec2(px.x,0.),texture(depth,st-vec2(px.x,0.)).r);
  vec3 u1=place(st+vec2(0.,px.y),texture(depth,st+vec2(0.,px.y)).r)-p,b1=p-place(st-vec2(0.,px.y),texture(depth,st-vec2(0.,px.y)).r);
  vec3 ex=dot(r1,r1)<dot(l1,l1)?r1:l1,ey=dot(u1,u1)<dot(b1,b1)?u1:b1;
  vec3 n=normalize(cross(ex,ey)-dir*1e-12);if(dot(n,dir)>0.)n=-n;
  // ambient occlusion: how much of the sky each point is cut off from by the stone around it
  float perpx=max(length(place(st+vec2(px.x,0.),z)-p),1e-4);
  float R=.7+dist*.028;float rad=clamp(R/perpx,3.,110.*scale);
  float ao=0.;
  for(int i=0;i<16;i++){
   float a=float(i)*2.39996+jit*6.283,q=(float(i)+.5)/16.;
   vec2 s=st+vec2(cos(a),sin(a))*rad*q*px;
   float zs=texture(depth,s).r;if(zs>=.999999)continue;
   vec3 v=place(s,zs)-p;float L=length(v);
   ao+=max(dot(n,v)/max(L,1e-4)-.12,0.)/(1.+L*L/(R*R));}
  ao=clamp(ao/16.*3.1,0.,1.)*(1.-.45*smoothstep(90.,200.,dist));
  vec3 wp=p+voff;
  bool water=n.y>.97&&(abs(wp.y)<.12||abs(wp.y+22.)<.12);
  col*=mix(vec3(1.),vec3(.34,.30,.52),ao*(1.-.5*smoothstep(.55,1.4,dot(col,vec3(.3,.6,.1)))));
  // the painter's edge light: ledges that stand out catch a thin bright line
  float w=2.*scale;
  float dl=range_(st-vec2(px.x*w,0.)),dr=range_(st+vec2(px.x*w,0.)),db=range_(st-vec2(0.,px.y*w)),du=range_(st+vec2(0.,px.y*w));
  float conv=max((min(dl,dist*1.05)+min(dr,dist*1.05))*.5-dist,0.)+max((min(db,dist*1.05)+min(du,dist*1.05))*.5-dist,0.);
  conv=smoothstep(.0015,.010,conv/dist)*smoothstep(16.,34.,dist)*(1.-smoothstep(80.,150.,dist));
  // never on water: along its far edge the line breaks into bright dashes, one per pixel step
  if(!water)col*=1.+conv*(.22+.55*max(dot(n,sun),0.))*air;
  // cool sky light fills the shadows so they stay readable instead of turning black
  float luma=dot(col,vec3(.3,.6,.1));
  col+=vec3(.020,.022,.070)*exp(-luma*11.)*air*smoothstep(8.,45.,dist)*(.6+.4*n.y)*(1.-.6*ao);
  // rim light: a silhouette standing in front of something farther away glows on its sunward side
  float rim=0.;
  for(int k=1;k<=7;k++){                                   // a ramp that fades inward, never a flat band
   float far_=range_(st+sunxy*px*float(k)*scale);
   rim+=smoothstep(1.10,1.30,far_/(dist+1.))/7.;}
  rim*=rim;
  rim*=1.-.8*smoothstep(1.10,1.30,range_(st-sunxy*px*10.*scale)/(dist+1.));   // thin tips and twigs are not painted over whole
  rim*=(.45+.55*smoothstep(-.15,.55,dot(n,sun)))*(.45+1.1*vn(wp*1.9));        // follows the form and breaks up like light on rough stone
  rim*=smoothstep(22.,42.,dist)*(1.-.88*smoothstep(85.,190.,dist));
  vec3 rimc=mix(vec3(1.55,.74,.32),domc*1.6,min(domk,1.));
  if(!water)col+=rimc*rim*(.34+.5*pow(max(dot(dir,sun),0.),2.))*air;
  // clouds passing over: broad soft shade sliding across the land
  if(!water){float cs=smoothstep(.50,.70,fbm(vec3(wp.xz*.030+vec2(t*.11,t*.045),3.)));
   col*=mix(vec3(1.),vec3(.66,.66,.86),cs*air*(1.-smoothstep(120.,220.,dist)));}
  // sunlight thrown up off the water, wavering on the stone just above it
  bool wet_=min(min(length((wp.xz-isle[0].xy)/isle[0].zw),length((wp.xz-isle[1].xy)/isle[1].zw)),
                length((wp.xz-isle[2].xy)/isle[2].zw))>1.08;           // only stone that stands in the water, on no island
  float hw=!wet_?99.:(wp.y<-18.?wp.y+22.:(wp.y>-.05?wp.y:99.));
  if(!water&&hw>-.02&&hw<2.4&&abs(n.y)<.42&&dist<75.){                // upright stone only: on a slope it draws orange scribbles
   vec2 q=vec2(wp.x+wp.z*1.13,wp.y*2.3-t*.35);
   float c=1.-abs(vn(vec3(q*1.35,t*1.2))-vn(vec3(q*1.9+5.,t*.95)));
   c=pow(c,11.);
   col+=(col+.04)*vec3(1.15,.82,.48)*c*(1.-smoothstep(.3,2.3,hw))*smoothstep(-.02,.18,hw)*air
       *(1.-smoothstep(.24,.42,abs(n.y)))*(1.-smoothstep(30.,70.,dist));}
  // where a body was driven into stone: a black bruise, cracks running out of it, embers cooling inside
  for(int i=0;i<8;i++){float a=scar[i].w;if(a<0.||water)continue;
   vec3 v=p-scar[i].xyz;float L=length(v);if(L>5.5)continue;
   vec3 tx=normalize(cross(n,abs(n.y)<.9?vec3(0,1,0):vec3(1,0,0))),ty=cross(n,tx);
   vec2 q=vec2(dot(v,tx),dot(v,ty));float ang=atan(q.y,q.x),r=length(q);
   float jag=vn(vec3(q*1.7,float(i)*3.))-.5;
   float arm=abs(fract((ang+jag*.55)*1.75)-.5);
   float crack=(1.-smoothstep(0.,.018+.05/(1.+r*2.),arm*min(r,1.)))*(1.-smoothstep(2.2,4.6,L+jag*2.4));
   crack=max(crack,(1.-smoothstep(0.,.07,abs(r-1.25-jag*.9)))*step(.42,vn(vec3(ang*3.,float(i),1.))));
   float soot=(1.-smoothstep(.2,2.6,L+jag*1.8));
   col*=1.-.55*soot;col*=1.-.78*crack;
   col+=vec3(3.2,1.05,.22)*crack*soot*exp(-a*1.3)+vec3(1.0,.27,.07)*soot*soot*(1.-smoothstep(.008,.055,abs(vn(vec3(q*2.4,float(i)*5.))*.72+vn(vec3(q*7.,2.))*.28-.5)))
     *(.45+vn(vec3(q*3.,t*2.)))*exp(-a*1.8);}   // cooling in the fine fissures, never as round blotches
  // every flash and energy ball lights whatever faces it
  for(int i=0;i<6;i++){float R=lpos[i].w;if(R<=0.)continue;
   vec3 v=lpos[i].xyz-p;float L=length(v);float k=L/R;float at_=1./(1.+k*k*2.5);at_*=at_;
   if(at_<.004)continue;
   float face=max(dot(n,v/max(L,1e-3))*.75+.25,0.);
   if(water){vec3 rr=reflect(dir,n);face+=2.2*pow(max(dot(rr,v/max(L,1e-3)),0.),24.)/at_*.12;}
   col+=(col*1.5+.07)*lcol[i].rgb*face*at_;}
 }
 // the air around each light glows, more where the eye looks through more of it
 for(int i=0;i<6;i++){float R=lpos[i].w;if(R<=0.)continue;
  vec3 v=lpos[i].xyz-veye;float s=dot(v,dir),h=sqrt(max(dot(v,v)-s*s,0.)+R*R*.10);
  float reach_=geo?dist:260.;
  col+=lcol[i].rgb*(atan((reach_-s)/h)+atan(s/h))/h*R*.018;}
 // shafts of sunlight: march the air from the eye and light only what the sun can reach
 float reach=min(geo?dist:260.,260.);
 const int STEPS=36;
 float T=1.,glow=0.,shade=0.;
 float prev=0.;
 for(int i=0;i<STEPS;i++){
  float f=(float(i)+jit)/float(STEPS);float s=reach*f*sqrt(f);        // finer steps close to the eye
  float ds=max(s-prev,0.);prev=s;
  vec3 q=veye+dir*s;float wy=q.y+voff.y;
  float low=exp(-max(wy+1.,0.)*.11)+.8*exp(-max(wy+22.,0.)*.09)*step(wy,-6.);
  float wisp=vn(vec3((q.x+voff.x)*.055+t*.10,wy*.13,(q.z+voff.z)*.055));
  float dens=(.0009+.0052*low*(.35+1.3*wisp))*smoothstep(7.,30.,s)*(1.-.62*smoothstep(75.,170.,s));   // thin beyond the arena so far ranges stay readable
  float a=dens*ds;float l=sunlit(q);
  glow+=T*a*l;shade+=T*a*(1.-l);T*=exp(-a*.85);}
 float mu=dot(dir,sun);
 float phase=.32+.72*pow(max(mu,0.),4.)+.24*max(mu,0.);
 vec3 warm=mix(vec3(1.55,.82,.40),domc*1.5,min(domk,1.));
 vec3 cool=mix(vec3(.19,.19,.42),domc*.35,min(domk,1.));
 float sky_=geo?1.:.30;                                       // the painted sky keeps its own clouds
 vec3 fogged=col*mix(1.,T,.8*sky_)+(warm*glow*phase*1.15+cool*shade*.9)*sky_;
 col=mix(col,fogged,air);
 // spray boiling up where each waterfall meets the lower lake
 vec3 e=veye+voff;
 for(int i=0;i<4;i++){
  float az=i==0?1.25:i==1?2.05:i==2?.52:-2.75;
  vec3 C=vec3(-5.+1.25*49.*cos(az),-20.6,49.*sin(az));
  vec3 sq=vec3(1.,1.7,1.),eo=(e-C)*sq,dv=dir*sq;              // the cloud is wider than it is tall
  float s=clamp(-dot(eo,dv)/dot(dv,dv),0.,geo?dist:400.);
  vec3 q=eo+dv*s;float d2=dot(q,q);
  if(d2>160.||s<1.)continue;
  vec3 w=e+dir*s;
  float puff=vn(w*vec3(.55,.45,.55)+vec3(0.,-t*1.7,float(i)*7.))*.65+vn(w*1.5+vec3(0.,-t*3.2,0.))*.35;
  float m=smoothstep(.05,.75,exp(-d2/30.)*(.35+1.3*puff));
  vec3 mc=mix(vec3(.52,.55,.80),vec3(1.30,1.02,.88),clamp(q.y*.16+.45+.35*pow(max(mu,0.),3.),0.,1.));
  col=mix(col,mc*mix(1.,.4,dark),m*.78);
 }
 o=vec4(col,src.a);}
"""
