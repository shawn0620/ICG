// Path tracer. One dispatch adds one sample per pixel. Three acceleration structures: the city (static), the stage
// (per shot: ground, rubble, signs, cars) and the actors (rebuilt every frame from geometry shader output, with motion).
layout(local_size_x=8,local_size_y=8) in;
layout(rgba32f,binding=0) uniform image2D accum;
layout(rgba16f,binding=1) uniform image2D aovA;      // albedo
layout(rgba16f,binding=2) uniform image2D aovN;      // normal, w depth
uniform sampler2DArray pbrA,pbrB; uniform sampler2D skyTex,signTex,roomTex;
uniform int sampleId,sampleN,frameId,maxBounce; uniform vec2 res;
uniform vec3 camE[2],camR[2],camU[2],camF[2]; uniform vec3 lensP[2];       // tan(half fov), aperture radius, focus distance
uniform float clock_,S;
uniform vec4 sunD,sunC;                        // direction, cone | colour
uniform vec4 fogA,fogB;                        // density, height, ground, sun scatter | colour
uniform vec4 gobo;                             // cloud hole centre xz, radius, softness (radius 0 = open sky)
uniform int nLight,nPuff,nOrb,nLens; uniform vec4 lightP[48],lightC[48],puffP[40],puffQ[40],orbP[4],orbQ[4],orbD[4],lensA[4],lensB[4];
uniform vec4 beamA,beamB,beamC;                // from + radius, to + radius, colour
uniform vec4 bodyCol[8],bodyB[8],bodyC[8],bodyGlow[8];uniform vec4 handP[16];      // colour, size | form, totem, wet, blush | second colour, mix
uniform mat3 bodyR[8];
uniform vec4 faceA[12],faceB[12],faceC[12],faceD[12]; uniform int nFace;   // centre+scale | yaw, open, smile, blush | mouth rx, ry, body, look x
uniform vec4 pulse;                            // energy pulse on armour, screen brightness, crack glow, ground wetness
uniform vec4 crack[4];                         // glowing ground cracks: centre xz, radius, heat
uniform float cityLight;                       // power still on
uniform float macroK;

struct Hit{float t;int tri;vec2 uv;};
uint rng;
float rnd(){rng=rng*747796405u+2891336453u;uint w=((rng>>((rng>>28u)+4u))^rng)*277803737u;w=(w>>22u)^w;return float(w)*2.3283064e-10;}
vec2 rnd2(){return vec2(rnd(),rnd());}
bool hollow(int m){return m==9||m==49||m==60||m==63||m==64||m==65||m==61||m==47||m==53||m==36||m==67;}      // leaves do cast shadows      // shadow rays pass

uniform sampler2D nodeT,triT,richT;                 // kept in textures: they always live in video memory
uniform int rootS,rootA,firstS,firstA;              // where stage and actors start among nodes and triangles (city first)
#define AT(T,i) texelFetch(T,ivec2((i)&4095,(i)>>12),0)

vec2 slab(vec3 lo,vec3 hi,vec3 o,vec3 i,float tm){vec3 a=(lo-o)*i,b=(hi-o)*i,mn=min(a,b),mx=max(a,b);
    return vec2(max(max(mn.x,mn.y),max(mn.z,0.)),min(min(mx.x,mx.y),min(mx.z,tm)));}
uniform int useCity;
// One loop for all three trees; actor triangles move while the shutter is open. only: actors only
bool walk(vec3 o,vec3 d,float time,bool any,bool only,inout Hit h){
    vec3 inv=1./(d+vec3(equal(d,vec3(0)))*1e-9);int st[28];int sp=0,n=rootA;bool got=false;if(!only){if(useCity==1)st[sp++]=0;st[sp++]=rootS;}
    for(int guard=0;guard<4000;guard++){
        vec4 a=AT(nodeT,n*4),b=AT(nodeT,n*4+1),c=AT(nodeT,n*4+2),e=AT(nodeT,n*4+3);
        vec2 s0=slab(a.xyz,b.xyz,o,inv,h.t),s1=slab(c.xyz,e.xyz,o,inv,h.t);
        bool h0=s0.x<=s0.y,h1=s1.x<=s1.y;int c0=floatBitsToInt(a.w),c1=floatBitsToInt(b.w),n0=floatBitsToInt(c.w),n1=floatBitsToInt(e.w);
        int i=0,z=0,i2=0,z2=0;if(h0&&n0>0){i=c0;z=c0+n0;h0=false;}if(h1&&n1>0){i2=c1;z2=c1+n1;h1=false;}
        if(i==z){i=i2;z=z2;i2=z2;}
        while(i<z){
            vec4 V=AT(triT,i*3);vec3 v0=V.xyz,e1=AT(triT,i*3+1).xyz,e2=AT(triT,i*3+2).xyz;
            if(i>=firstA){int m=(i-firstS)*9;v0+=time*AT(richT,m).xyz;e1+=time*AT(richT,m+1).xyz;e2+=time*AT(richT,m+2).xyz;}
            vec3 p=cross(d,e2);float det=dot(e1,p),q=1./det;vec3 s=o-v0;float u=dot(s,p)*q;vec3 r=cross(s,e1);float v=dot(d,r)*q,t=dot(e2,r)*q;
            if(abs(det)>1e-14&&u>=0.&&v>=0.&&u+v<=1.&&t>1e-6&&t<h.t){if(any){if(!hollow(int(mod(V.w,100.))))return true;}else{h=Hit(t,i,vec2(u,v));got=true;}}
            i++;if(i==z){i=i2;z=z2;i2=z2;}}
        if(h0&&h1){bool sw=s1.x<s0.x;st[sp++]=sw?c0:c1;n=sw?c1:c0;}else if(h0)n=c0;else if(h1)n=c1;else{if(sp==0)break;n=st[--sp];}
        if(sp>27)sp=27;}
    return got;}

vec2 eq(vec3 d){return vec2(atan(d.z,d.x)/(2.*PI)+.5,acos(clamp(d.y,-1.,1.))/PI);}
vec3 sky(vec3 d){return textureLod(skyTex,eq(d),0.).rgb;}
void basis(vec3 n,out vec3 a,out vec3 b){float s=n.z>=0.?1.:-1.,k=-1./(s+n.z),c=n.x*n.y*k;a=vec3(1.+s*n.x*n.x*k,s*c,-s*n.x);b=vec3(c,s+n.y*n.y*k,-n.y);}
vec3 cosine(vec3 n,vec2 u){vec3 a,b;basis(n,a,b);float r=sqrt(u.x),p=2.*PI*u.y;return normalize(a*r*cos(p)+b*r*sin(p)+n*sqrt(max(1.-u.x,0.)));}
vec3 ggx(vec3 n,float al,vec2 u){vec3 a,b;basis(n,a,b);float c=sqrt((1.-u.x)/(1.+(al*al-1.)*u.x)),s=sqrt(max(1.-c*c,0.)),p=2.*PI*u.y;return normalize(a*s*cos(p)+b*s*sin(p)+n*c);}
float ndf(float nh,float al){float a2=al*al,d=nh*nh*(a2-1.)+1.;return a2/(PI*d*d);}
float vis(float nl,float nv,float al){float a2=al*al;return .5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2)+1e-5);}
float dielectric(float c,float eta){float g=eta*eta-1.+c*c;if(g<0.)return 1.;g=sqrt(g);float a=(g-c)/(g+c),b=(c*(g+c)-1.)/(c*(g-c)+1.);return .5*a*a*(1.+b*b);}

struct Surf{vec3 p,n,ng;vec3 alb,emi;float rough,metal,coat;int kind;int body;vec3 q;float bump;};    // kind 0 solid, 1 gel, 2 pane, 3 clear solid, 4 light only
#define T_ASPH 0.
#define T_FLOOR 1.
#define T_WALL 2.
#define T_GRAV 3.
#define T_WALNUT 4.
#define T_LEATHER 5.
#define T_BRICK 6.
#define T_METAL 7.
#define T_CONC 8.
#define T_LINEN 9.
#define T_RUST 10.
#define T_PAVE 11.
// box projected texture lookup; bends n
void tex(inout Surf s,vec3 p,vec3 axis,float layer,float scale,float bump,out vec3 col,out float h,out float ro,out float ao){
    vec3 a=abs(axis);vec2 uv;vec3 tx,ty;
    if(a.y>a.x&&a.y>a.z){uv=p.xz;tx=vec3(1,0,0);ty=vec3(0,0,1);}else if(a.x>a.z){uv=p.zy;tx=vec3(0,0,1);ty=vec3(0,1,0);}else{uv=p.xy;tx=vec3(1,0,0);ty=vec3(0,1,0);}
    vec4 A=textureLod(pbrA,vec3(uv*scale,layer),0.),B=textureLod(pbrB,vec3(uv*scale,layer),0.);
    col=pow(A.rgb,vec3(2.2));h=A.a;ro=B.b;ao=B.a;vec2 m=(B.rg*2.-1.)*bump;s.n=normalize(s.n+tx*m.x+ty*m.y);}

vec3 roomLight(float id){float k=hash1(id*7.3+2.);return k<.62?vec3(1.,.78,.50):k<.87?vec3(.86,.94,1.):k<.94?vec3(1.,.55,.38):vec3(.55,.75,1.);}
// A furnished room behind flat glass: the ray is continued into a box and looks up walls, ceiling lamps, blinds
vec3 room(vec3 p,vec3 d,vec3 n,vec3 cell,float seed){
    vec3 t=abs(n.x)>.5?vec3(0,0,1):vec3(1,0,0);vec3 o=vec3(dot(p,t),p.y,0.);vec3 r=vec3(dot(d,t),d.y,-dot(d,n));
    vec2 id=floor(o.xy/cell.xy);o.xy-=id*cell.xy;float hs=hash2(id+seed*91.7),on=step(1.-cityLight*(.30+.35*hash1(seed*3.1)),hs);
    vec3 far=(mix(vec3(0),cell,step(0.,r))-o)/(r+vec3(equal(r,vec3(0)))*1e-6);float m=min(far.x,min(far.y,far.z));vec3 q=o+r*m;
    vec3 wall=mix(vec3(.55,.52,.47),vec3(.42,.47,.5),hash2(id+3.7));vec3 lit=roomLight(hs*77.);float l=.35;
    if(m==far.y){if(r.y>0.){vec2 g=abs(fract(q.xz*vec2(.8,.6))-.5);l=(g.x<.32&&g.y<.12)?5.:.35;wall=vec3(.75);}else{wall=vec3(.20,.16,.12);l=.5;}}
    else{l=.45+.35*q.y/cell.y;float sh=hash2(floor(q.xy*vec2(1.6,1.3)+q.z)+id);if(q.y<cell.y*.62&&sh>.45){wall*=.25+.5*hash2(floor(q.xy*vec2(6.,3.))+id);} }
    l*=exp(-.10*q.z);vec3 c=wall*lit*l*on*2.0+wall*.012;
    float bl=hash2(id*1.7+seed);if(bl>.55&&o.y>cell.y*(1.-(bl-.5)*1.7)){float s=.6+.4*sin(o.y*70.);c=(vec3(.7,.66,.6)*s)*(on*lit*.55+.02);}
    return c;}

float puddle(vec2 p){float n=textureLod(noiseTex,vec3(p*.021,.13),0.).r*.65+textureLod(noiseTex,vec3(p*.083,.37),0.).r*.35;return n;}
float voro(vec2 p,out float id){vec2 i=floor(p),f=p-i;float a=9.,b=9.;id=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 o=hash3(vec3(i+g,4.)).xy;float d=length(g+o-f);if(d<a){b=a;a=d;id=hash2(i+g);}else if(d<b)b=d;}return b-a;}

float band(float x,float w){return smoothstep(w+.012,w-.012,abs(x));}
void ground(inout Surf s,float damage){
    vec2 p=s.p.xz,q=abs(p);vec3 c;float h,ro,ao;vec3 up=vec3(0,1,0);tex(s,s.p,up,T_ASPH,.42,.55,c,h,ro,ao);c=mix(c,vec3(dot(c,vec3(.33))),.4)*2.1*vec3(1.,.97,.92);
    float big=textureLod(noiseTex,vec3(p*.012,.7),0.).r,mid=textureLod(noiseTex,vec3(p*.11,.3),0.).r;c*=.62+.8*big;
    if(macroK<.5){float court=step(q.x,24.)*step(q.y,7.55);
        vec3 clay=vec3(.50,.265,.125)*(.55+.55*h+.55*mid);c=mix(c,clay*(.75+.5*big),court*.93);ro=mix(ro,.72,court);
        float w=0.;if(court>.5){float r=length(p);w=max(w,band(r-4.6,.10));w=max(w,band(p.x,.09)*step(4.6,r));w=max(w,band(r-.95,.09));w=max(w,band(q.x-22.6,.10)*step(q.y,6.9));w=max(w,band(q.y-6.8,.10)*step(q.x,22.7));vec2 e=vec2(q.x-14.6,p.y);w=max(w,max(band(e.x,1.9)*band(abs(e.y)-2.6,.08),band(abs(e.x)-1.85,.08)*band(e.y,2.65)));}
        else{if(q.y<8.){w=max(w,band(q.y-7.5,.07));w=max(w,band(p.y,.07)*step(.45,fract(p.x/7.)));if(q.x>25.2&&q.x<29.2)w=max(w,step(fract(p.y/1.2),.5));}else{w=max(w,band(q.x-7.5,.07));w=max(w,band(p.x,.07)*step(.45,fract(p.y/7.)));if(q.y>9.2&&q.y<13.2)w=max(w,step(fract(p.x/1.2),.5));}}
        float worn=smoothstep(.30,.50,textureLod(noiseTex,vec3(p*.35,.2),0.).r*.7+h*.35);w*=worn;c=mix(c,vec3(.80,.78,.72)*(.75+.35*h),w*.92);ro=mix(ro,.5,w*.5);}
    float id,v=voro(p*.55+textureLod(noiseTex,vec3(p*.05,.5),0.).rg*2.,id),id2,v2=voro(p*2.2+1.7,id2);
    float cr=smoothstep(.055,.0,v)*smoothstep(.25,.7,damage)+smoothstep(.07,.0,v2)*smoothstep(.55,.95,damage);
    c*=1.-.88*sat(cr);if(cr>.1)s.n=normalize(s.n+vec3((id-.5),0.,(id2-.5))*.25);
    if(damage>1.05){vec3 c2;float h2,r2,a2;Surf t=s;tex(t,s.p,s.ng,T_GRAV,.5,.8,c2,h2,r2,a2);float k=smoothstep(1.05,1.5,damage+h2*.3);c=mix(c,c2*.42,k);s.n=normalize(mix(s.n,t.n,k));ro=mix(ro,r2,k);}
    float wet=pulse.w,pd=puddle(p)+(.5-h)*.10-damage*.05;float pool=smoothstep(.545,.575,pd)*wet*step(damage,1.1)*smoothstep(.95,.985,s.ng.y);
    c*=mix(1.,.50,wet*.85);ro=mix(ro,ro*.42,wet*.85);
    vec2 rp=(textureLod(noiseTex,vec3(p*.9,S*.35),0.).rg-.5)*.012+(textureLod(noiseTex,vec3(p*3.1,S*.6),0.).rg-.5)*.008;
    s.n=normalize(mix(s.n,normalize(vec3(rp.x,1.,rp.y)),pool*.985));ro=mix(ro,.018,pool);c=mix(c,c*.55,pool);s.coat=max(s.coat,pool);
    for(int i=0;i<4;i++)if(crack[i].w>0.){float r=length(p-crack[i].xy)/crack[i].z;if(r<1.)s.emi+=vec3(.55,.16,1.)*crack[i].w*sat(cr)*(1.-r)*(1.-r)*3.;}
    s.alb=c*ao;s.rough=clamp(ro,.018,1.);}

// ---- the gel: what is drawn on (and pressed into) the skin. q is the undeformed position, one body height = 1
float line2(vec2 p,vec2 a,vec2 b){vec2 e=b-a,w=p-a;return length(w-e*sat(dot(w,e)/dot(e,e)));}
uniform float eyeWet;
void face(inout Surf s,int b,inout vec3 col,inout bool solid){
    for(int i=0;i<nFace;i++){if(int(faceC[i].z)!=b)continue;
        vec4 A=faceA[i],B=faceB[i],C=faceC[i],D=faceD[i];float wB=D.z,wC=D.w;float cy=cos(B.x),sy=sin(B.x);vec3 d=s.q-A.xyz;d.xz=vec2(cy*d.x-sy*d.z,sy*d.x+cy*d.z);d/=A.w;if(d.z<-.12)continue;
        vec3 fr=vec3(cy,0,-sy),ff=vec3(sy,0,cy);mat3 R=bodyR[b];vec3 X=R*fr,Y=R*vec3(0,1,0),Z=R*ff;float fz=smoothstep(.12,.22,d.z);
        // cheeks: B has two ovals with a slightly soft edge, the outer end higher
        if(B.w>0.)for(int e=-1;e<=1;e+=2){float f=float(e);if(wB>.4){vec2 k=d.xy-vec2(f*.273,-.162);k=vec2(k.x*.985+f*k.y*.174,k.y*.985-f*k.x*.174)/vec2(.0675,.0455);col=mix(col,vec3(0.8469,0.0976,0.2542),.92*B.w*fz*smoothstep(1.08,.70,length(k)));}
            else{vec2 k=(d.xy-vec2(f*.262,-.075))/vec2(.085,.055);col=mix(col,vec3(1.,.20,.30),.75*B.w*fz*smoothstep(.15,.60,dot(s.n,Z))*exp(-dot(k,k)*1.2));}}
        float sp=mix(mix(.122,.125,wB),.104,wC),er=mix(mix(.0148,.0198,wB),.0180,wC);
        for(int e=-1;e<=1;e+=2){vec2 k=(d.xy-vec2(e*sp+C.w*.05,-float(e)*.005*(1.-wB)*(1.-wC)))/(er*vec2(1.,max(B.y,.10)));float r=length(k);if(d.z<.05)continue;
            if(r<1.){solid=true;s.kind=0;s.alb=vec3(.0085,.0065,.0155);s.rough=mix(.60,.06,eyeWet);s.metal=0.;s.coat=mix(.03,1.,eyeWet);s.n=normalize(s.n+(X*k.x+Y*k.y)*.45);return;}
            else if(r<1.45){float g=(1.45-r)*2.2;s.n=normalize(s.n-(X*k.x+Y*k.y)/r*g*.30);col*=1.-.18*g;}}
        if(C.y>.004&&wC<.5){float my=mix(-(.10+C.y*.95),-(.200+.55*(C.y-.026)),wB);vec3 m=d-vec3(0,my,D.y);float r=length(m/vec3(C.x,C.y,D.x));
            if(r<1.012){solid=true;s.kind=0;vec3 tq=(m-vec3(0,-C.y*.70,-D.x*.80))/vec3(C.x*.90,C.y*.60,D.x*.68);bool tongue=C.y>.05&&length(tq)<1.05&&r<.972;float h=m.y/C.y;
                vec3 wall=h>0.?mix(vec3(0.2232,0.0044,0.0307),vec3(0.0529,0.0040,0.0168),sat(h*1.6)):mix(vec3(0.2232,0.0044,0.0307),vec3(0.3968,0.0080,0.0331),sat(-h*1.6));s.alb=tongue?mix(vec3(0.6939,0.0194,0.0467),vec3(0.8879,0.1329,0.0908),.55*sat(tq.y*1.3-.25)*sat(1.-abs(tq.x)*1.3)):wall;s.emi=s.alb*.16;s.rough=tongue?.30:.62;s.coat=tongue?.4:0.;s.metal=0.;
                if(tongue)s.alb*=1.-.22*smoothstep(.10,.0,abs(tq.x))*step(0.,tq.y);if(C.y<.05)s.alb=vec3(.105,.004,.018);return;}
            else if(r<1.12)col=mix(col,vec3(.75,.10,.22),(1.12-r)*8.*.35*step(.05,C.y));}
        else if(B.z>0.){float hw=mix(mix(.225,.055,wB),.046,wC),top=mix(mix(-.082,-.193,wB),-.092,wC),low=mix(mix(-.107,-.207,wB),-.092,wC),th=mix(mix(.0070,.0055,wB),.0056,wC);
            float x=d.x,sg0=(low-top)/(hw*hw);low=top+(low-top)*B.z;float u=clamp(x,-hw,hw),yy=low+(top-low)*u*u/(hw*hw)+(.001-.001*wB)*(-u/hw)*(1.-wC),sl=2.*(top-low)*u/(hw*hw);float t=length(vec2(max(abs(x)-hw,0.),(d.y-yy)/sqrt(1.+sl*sl)));th*=1.-.25*pow(abs(u)/hw,4.);
            if(wC>.5&&C.y>.004&&abs(x)<hw*.97){float hh=min(C.y*.6,.05)*(1.-x*x/(hw*hw));if(d.y>yy-hh&&d.y<yy+hh*.25&&d.z>.1){solid=true;s.kind=0;vec2 z=(d.xy-vec2(0,low-min(C.y*.6,.05)))/vec2(.030,.016);s.alb=length(z)<1.?vec3(0.6939,0.0194,0.0467):vec3(0.2232,0.0044,0.0307);s.rough=.35;s.coat=.2;return;}}
            if(d.z>.05&&t<th*2.2){float sg=sign(d.y-yy);if(t<th){solid=true;s.kind=0;s.alb=vec3(.010,.006,.012);s.rough=.40;s.coat=0.;s.n=normalize(s.n+Y*sg*t/th*.35);return;}s.n=normalize(s.n-Y*sg*(2.2-t/th)*.18*(1.-wC));}}
    }}

float hook(vec2 p,vec2 a,vec2 b,float w,float curl){            // a brush stroke: swells in the middle, runs out to a point, bends
    vec2 e=b-a;float L=length(e);e/=L;vec2 z=p-a;float t=dot(z,e)/L;float y=dot(z,vec2(-e.y,e.x))-curl*L*sin(3.1416*sat(t));float k=w*sqrt(max(sin(3.1416*pow(sat(t),.7)),0.));return max(abs(y)-k,max(-t,t-1.)*L)+(k<.0005?.004:0.);}
float totem(vec3 q,out float edge){                  // tattoo that follows the body, laid out in angle and height
    float a=atan(q.x,q.z),y=q.y;float s=a<0.?-1.:1.;vec2 p=vec2(abs(a)+s*.05,y+s*.018);p+=(textureLod(noiseTex,q*.5,0.).rg-.5)*.07;float m=9.;
    m=min(m,hook(p,vec2(-.02,.755),vec2(.95,.80),.020,.10));m=min(m,hook(p,vec2(.05,.80),vec2(.50,.93),.013,.12));m=min(m,hook(p,vec2(-.02,.98),vec2(.03,.78),.016,.0));
    m=min(m,hook(p,vec2(.95,.44),vec2(2.10,.62),.034,-.14));m=min(m,hook(p,vec2(1.05,.37),vec2(1.75,.20),.022,.16));m=min(m,hook(p,vec2(.72,.47),vec2(1.10,.28),.013,-.2));
    m=min(m,hook(p,vec2(1.30,.86),vec2(1.55,.55),.020,.22));m=min(m,hook(p,vec2(1.62,.80),vec2(1.95,.42),.026,-.18));m=min(m,hook(p,vec2(2.2,.86),vec2(2.75,.34),.032,.20));m=min(m,hook(p,vec2(2.55,.74),vec2(3.2,.62),.020,-.2));
    m=min(m,hook(p,vec2(.10,.17),vec2(.95,.24),.018,.13));m=min(m,hook(p,vec2(.85,.13),vec2(1.9,.12),.016,-.05));m=min(m,length((p-vec2(1.18,.33))*vec2(.6,1.))-.012);m=min(m,length((p-vec2(.62,.86))*vec2(.6,1.))-.010);
    edge=m;return smoothstep(.004,-.004,m);}

void shade(inout Surf s,int mat,int body,float seed,vec3 rd,float time){
    s.kind=0;s.rough=.6;s.metal=0.;s.coat=0.;s.emi=vec3(0);s.alb=vec3(.5);s.body=body;vec3 c;float h,ro,ao;vec3 q=s.q;
    switch(mat){
    case 1:{tex(s,s.p,s.ng,T_WALL,.25,.6,c,h,ro,ao);vec3 tint=mix(vec3(.78,.75,.70),vec3(.52,.56,.60),hash1(seed*11.));float st=textureLod(noiseTex,vec3(s.p.x*.06+s.p.z*.06,s.p.y*.008,seed),0.).r;s.alb=mix(c,vec3(dot(c,vec3(.33))),.5)*tint*(.45+1.0*st)*1.5*ao;s.rough=mix(ro,.45,.4);break;}
    case 2:case 16:{vec3 n=s.n;vec3 cell=vec3(3.,3.5,4.5);
        if(mat==16){                                                           // a distant facade: frame, spandrel and glass from one flat wall
            vec3 t=abs(n.x)>.5?vec3(0,0,1):vec3(1,0,0);float u=dot(s.p,t),v=s.p.y;float st=hash1(seed*5.3);cell.x=st<.4?1.5:st<.7?3.:2.;vec2 f=vec2(fract(u/cell.x),fract(v/3.5));
            float mu=st<.35?.035:st<.7?.16:.09,lo=st<.35?.22:st<.7?.34:.30;bool glass=abs(n.y)<.5&&f.x>mu&&f.x<1.-mu&&f.y>lo&&f.y<.94;
            if(!glass){tex(s,s.p,s.ng,T_WALL,.2,.5,c,h,ro,ao);vec3 tint=st<.35?vec3(.16,.19,.22):st<.7?vec3(.62,.60,.56):vec3(.36,.33,.31);float ed=min(min(abs(f.x-mu),abs(1.-mu-f.x)),1.);
                s.alb=tint*(.6+.8*textureLod(noiseTex,vec3(u*.05,v*.01,seed),0.).r)*(.8+c);s.rough=st<.35?.3:.7;s.metal=st<.35?.6:0.;if(abs(n.y)>.5)s.alb=vec3(.16,.16,.17);break;}}
        s.kind=2;s.emi=room(s.p,rd,n,cell,seed)+vec3(.05,.10,.14)*sunC.a*.25;float wv=.004;s.n=normalize(n+(textureLod(noiseTex,vec3(floor(s.p.xz/3.)+.5,floor(s.p.y/3.5))*.37,0.).rgb-.5)*.03+(textureLod(noiseTex,s.p*.11,0.).rgb-.5)*wv*2.);s.alb=vec3(.02);s.rough=.012;
        float dirt=textureLod(noiseTex,s.p*.23,0.).r;s.rough+=.05*smoothstep(.5,.8,dirt);break;}
    case 3:s.alb=vec3(.045,.05,.055);s.metal=.7;s.rough=.38;break;
    case 4:ground(s,s.q.x);break;
    case 5:{tex(s,s.p,s.ng,T_PAVE,.5,.7,c,h,ro,ao);s.alb=c*.55*ao;s.rough=mix(ro,ro*.4,pulse.w);float pd=puddle(s.p.xz+40.);float k=smoothstep(.56,.60,pd)*pulse.w*step(.95,s.ng.y);s.rough=mix(s.rough,.03,k);s.n=normalize(mix(s.n,s.ng,k));s.alb*=1.-.4*k;break;}
    case 6:tex(s,s.p,s.ng,T_BRICK,.42,.9,c,h,ro,ao);s.alb=c*.75*ao;s.rough=ro*.8;break;
    case 7:{tex(s,s.p,s.ng,T_METAL,.6,.3,c,h,ro,ao);float d=textureLod(noiseTex,s.p*.4,0.).r;s.alb=mix(vec3(.52,.53,.52),vec3(.22,.17,.12),smoothstep(.52,.72,d))*(.6+.4*c.r);s.metal=.15;s.rough=.45;break;}
    case 8:{vec4 t=textureLod(signTex,s.q.xy,0.);vec3 k=pow(t.rgb,vec3(2.2));s.alb=k*.4;s.emi=k*s.q.z*max(cityLight,.0);s.rough=.25;s.coat=.5;break;}
    case 9:s.kind=4;s.emi=vec3(1.,.86,.66)*22.*cityLight;if(seed>.5)s.emi=seed<.6?vec3(.05,9.,4.):seed<.7?vec3(9.,1.2,.2):seed<.8?vec3(9.,.12,.08):vec3(4.,7.,9.);if(cityLight<.02){s.kind=0;s.alb=vec3(.5);}break;
    case 10:{vec3 k=s.q;if(dot(k,k)<1e-6)k=s.p;tex(s,k,s.ng,T_CONC,.6,1.1,c,h,ro,ao);vec3 c2;float h2,r2,a2;tex(s,k*1.7,s.ng.zxy,T_GRAV,.8,.6,c2,h2,r2,a2);s.alb=mix(c*.8,c2*.75,.45)*ao*(.6+.5*seed);s.alb=pow(s.alb,vec3(.82))*1.75*vec3(1.,.96,.90);s.alb*=mix(1.,.80,pulse.w*.7);s.rough=mix(ro,.45,pulse.w*.6);break;}
    case 11:tex(s,s.p,s.ng,T_RUST,1.4,.7,c,h,ro,ao);s.alb=c*.6;s.metal=.4;s.rough=ro;break;
    case 12:{vec3 t=abs(s.ng.x)>.5?vec3(0,0,1):vec3(1,0,0);vec2 u=vec2(dot(s.p,t),s.p.y)*vec2(4.4,9.);u.x+=.5*mod(floor(u.y),2.);vec2 f=abs(fract(u)-.5);float gr=step(.46,max(f.x,f.y*1.02));float hs=hash2(floor(u)+seed);
        vec3 tint=seed<.25?vec3(.50,.40,.31):seed<.5?vec3(.62,.60,.55):seed<.75?vec3(.34,.22,.17):vec3(.30,.34,.38);float st=textureLod(noiseTex,vec3(s.p.x*.06+s.p.z*.06,s.p.y*.01,seed),0.).r;
        s.alb=mix(tint*(.72+.4*hs),vec3(.22),gr)*(.45+.95*st);s.rough=mix(.24+.2*hs,.8,gr);s.n=normalize(s.n+(vec3(hs,fract(hs*7.),fract(hs*13.))-.5)*.05);break;}
    case 13:{vec3 k=seed<.25?vec3(.55,.56,.58):seed<.5?vec3(.03,.03,.035):seed<.75?vec3(.35,.02,.02):vec3(.05,.10,.22);float d=textureLod(noiseTex,s.p*.9,0.).r;s.alb=mix(k,vec3(.18,.15,.12),smoothstep(.5,.8,d)*.6);s.metal=.35;s.rough=.32;s.coat=1.;break;}
    case 14:s.alb=vec3(.012,.014,.016);s.rough=.03;s.coat=1.;break;
    case 15:s.alb=vec3(.02);s.rough=.75;break;
    case 17:{tex(s,s.p,s.ng,T_FLOOR,.3,.5,c,h,ro,ao);s.alb=c*.5;s.rough=ro;break;}
    case 18:{float st=hash1(seed*17.);vec3 k=mix(vec3(.10,.095,.09),vec3(.26,.24,.21),st*st);if(st>.92)k=vec3(.42,.38,.32);float n=textureLod(noiseTex,s.p*90.,0.).r,n2=textureLod(noiseTex,s.p*310.,0.).r;s.alb=k*(.4+.8*n)*(.6+.8*n2);s.rough=.22+.4*n2;s.coat=.6;s.n=normalize(s.n+(textureLod(noiseTex,s.p*120.,0.).rgb-.5)*.9+(textureLod(noiseTex,s.p*420.,0.).rgb-.5)*.5);break;}      // aggregate, seen from a centimetre away
    case 30:{s.kind=1;vec4 B=bodyB[body];vec3 col=bodyCol[body].rgb;
        if(bodyC[body].w>0.){float m=bodyC[body].w;vec3 z=q;float a=m*m*m*(9.*exp(-dot(z.xz,z.xz)*.9)+3.*z.y);float ca=cos(a),sa=sin(a);z.xz=mat2(ca,sa,-sa,ca)*z.xz;z.xy+=(textureLod(noiseTex,q*.22+S*.02,0.).rg-.5)*m*1.4;float w=mix(.02,1.1,sat(m*m));
            float k=smoothstep(-w,w,z.x);vec3 two=mix(vec3(0.1000,0.3700,0.9800),vec3(0.9700,0.2600,0.5200),k);vec3 mixd=vec3(0.4800,0.2050,0.9000);col=mix(two,mixd,smoothstep(.45,1.,m)*(1.-.0*k)+4.*k*(1.-k)*.35);if(bodyC[body].x>0.)col=mix(col,bodyC[body].x>1.5?vec3(0.1000,0.3700,0.9800):vec3(0.9700,0.2600,0.5200),0.);}
        if(B.x>.5&&B.x<1.5){float e;float k=totem(q,e)*B.y;col=mix(col,vec3(.055,.004,.018),k*.96);float pl=.5+.5*sin(S*7.-q.y*9.);s.emi=vec3(1.,.04,.08)*smoothstep(.007,.0,abs(e))*B.y*(.03+.16*pl);if(k>.5){s.n=normalize(s.n+(textureLod(noiseTex,q*2.,0.).rgb-.5)*.2);}}
        bool ball=B.x>1.5&&B.x<2.5,cat=B.x>2.5&&B.x<3.5;float hard=0.;
        if(ball){for(int e=-1;e<=1;e+=2){float a=float(e)*.3665,ca=cos(a),sa=sin(a);vec3 z=q-vec3(float(e)*.235,.132,.08),z2=q-vec3(float(e)*.262,.127,.165);z.xz=vec2(ca*z.x-sa*z.z,sa*z.x+ca*z.z);z2.xz=vec2(ca*z2.x-sa*z2.z,sa*z2.x+ca*z2.z);
            float r=min(length(z/vec3(.2025,.1325,.245)),length(z2/vec3(.190,.125,.165)));float body_=length((q-vec3(0,.565,0))/vec3(.42,.43,.415));if(r<1.12&&(body_>1.012||q.y<.09)){col=mix(col,vec3(.780,.012,.045),B.y);hard=B.y;}}}
        if(cat){float w=B.y;vec2 u=q.xy-vec2(0,.665);float k1=length(vec2(u.x/(.2875*(1.+.22*clamp(-u.y,-.2,.2))),u.y/.2125));k1=pow(pow(abs(u.x/(.2875*(1.+.16*clamp(-u.y/.2,-1.,1.)))),2.3)+pow(abs(u.y/.2125),2.3),1./2.3);
            float in1=smoothstep(.26,.58,w),in2=smoothstep(.62,.84,w),in3=smoothstep(.66,.92,w);bool wh=q.z>.02&&q.y>.43&&k1<in1;if(q.z>.02&&q.y<.43&&length((q.xy-vec2(0,.257))/vec2(.160,.1425))<in2)wh=true;
            for(int e=0;e<2;e++){vec4 H=handP[body*2+e];if(H.w>0.&&length(q-H.xyz)<H.w*mix(.2,1.07,in3))wh=true;}
            if(q.y<mix(.0,.084,in3)&&(q.y<.070*in3||length((q.xz-vec2(sign(q.x)*.115,.030))/vec2(.112,.137))<1.0))wh=true;
            if(wh)col=vec3(0.8714,0.8714,0.8388);if(rnd()<smoothstep(.40,.70,w)){s.kind=0;s.alb=col;s.rough=wh?.39:.34;s.metal=wh?0.:.035;s.coat=wh?.06:.12;vec3 t2=col;bool so=false;face(s,body,t2,so);if(!so)s.alb=t2;break;}}
        s.alb=col;s.rough=ball?mix(.38,.31,hard):.36;s.coat=.08;bool solid=false;vec3 tint=col;face(s,body,tint,solid);if(!solid)s.alb=tint;break;}
    case 80:s.alb=vec3(0.8714,0.8714,0.8388);s.rough=.39;s.coat=.06;break;
    case 81:s.alb=vec3(0.7682,0.0222,0.0252);s.rough=.19;s.coat=.23;break;
    case 82:s.alb=vec3(0.7835,0.0252,0.0356);s.rough=.29;s.coat=.12;break;
    case 83:{s.metal=.65;s.alb=vec3(0.98,0.47,0.030);s.rough=.26;if(q.z>0.&&(length(q.xy-vec2(0,-.22))<.17||(abs(q.x)<.050&&q.y<-.22))){s.alb=vec3(.006,.005,.004);s.metal=0.;s.rough=.6;}break;}
    case 84:s.alb=vec3(.036);s.rough=.45;break;
    case 85:{s.alb=vec3(.88,.885,.89);s.rough=.30;s.coat=.15;float op=1.;for(int i=0;i<nFace;i++)if(int(faceC[i].z)==body)op=faceB[i].y;vec2 k=(q.xy-vec2(q.z*.037,.818))/(.0155*vec2(1.,max(op,.12)));if(length(k)<1.){s.alb=vec3(.0085,.0065,.0155);s.rough=.34;s.coat=.1;}
        else{vec2 z=(q.xy-vec2(q.z*.0695,.832))/vec2(.070,.083);float r=length(z);if(r>.965)s.alb=vec3(.10,.13,.17);}break;}
    case 86:s.metal=.65;s.alb=vec3(0.98,0.47,0.030);s.rough=.22;break;
    case 87:{s.alb=vec3(0.8714,0.8714,0.8388);s.rough=.39;s.coat=.06;if(q.x<.16)s.alb=vec3(.30,.34,.38);break;}
    case 88:s.alb=vec3(.10,.11,.13);s.rough=.8;break;
    case 31:{float st=.5+.5*sin(q.x*46.+q.z*9.);s.alb=mix(vec3(.80,.86,.93),vec3(.93,.95,.98),st)*mix(.62,1.,smoothstep(0.,.35,q.y));s.rough=.20;s.coat=.8;s.n=normalize(s.n+vec3(st-.5)*.10);s.emi=vec3(.25,.62,1.)*(pow(q.y,3.)*.22+.02)*(1.+bodyGlow[body].w);break;}
    case 32:s.alb=vec3(.05,.35,.75);s.rough=.03;s.coat=1.;s.emi=vec3(.10,.75,1.6)*(1.+3.*bodyGlow[body].w);break;
    case 33:{tex(s,q*3.,s.ng,T_LINEN,1.,.9,c,h,ro,ao);s.alb=vec3(.012,.022,.075)*(.6+1.2*c.r);s.rough=.62;break;}
    case 34:{float v=abs(fract(q.x*7.)-.5);float n=textureLod(noiseTex,q*.9,0.).r;s.alb=mix(vec3(.26,.008,.022),vec3(.62,.05,.075),q.y*(.5+n))*(.75+.5*smoothstep(.0,.12,v));s.rough=.30;s.coat=.7;s.n=normalize(s.n+(textureLod(noiseTex,q*2.4,0.).rgb-.5)*.35);s.emi=vec3(.9,.03,.05)*smoothstep(.06,.0,abs(q.x-.5))*(.10+.25*sat(sin(S*7.-q.y*5.)));break;}
    case 35:{float r=.5+.5*sin(q.y*62.+textureLod(noiseTex,q,0.).r*9.);s.alb=mix(vec3(.05,.012,.02),vec3(.36,.24,.20),q.y*q.y)*(.55+.45*r);s.rough=.36;s.coat=.4;s.n=normalize(s.n+vec3(0,r-.5,0)*.35);break;}
    case 36:s.kind=5;s.alb=vec3(1.,.42,.58);s.rough=.25;s.emi=vec3(0);{float v=abs(fract(atan(q.x-.5,q.y+.25)*5.)-.5);s.alb*=.72+.28*smoothstep(0.,.14,v);}break;
    case 40:{vec3 a=q;float en=seed;vec2 r=a.yz;float n=textureLod(noiseTex,vec3(a.x*.10,a.yz*.5),0.).r,n2=textureLod(noiseTex,vec3(a.x*.35,a.yz*4.),0.).r;
        if(en>.5){float rd2=length(r)*(1.+.10*(n-.5))+.05*n;float ring=.5+.5*sin(rd2*150.+n*7.);s.alb=mix(vec3(.10,.046,.022),vec3(.30,.165,.085),ring*.75+.25*n2);float ck=abs(fract(atan(r.y,r.x)*1.9+n*.6)-.5);s.alb*=.35+.65*smoothstep(.0,.03+.02*n,ck+.04*step(.33,rd2)-.0);s.rough=.52;}
        else{vec3 u=vec3(a.x,atan(a.z,a.y)*.66,0.);tex(s,u,vec3(0,0,1),T_WALNUT,1.1,.0,c,h,ro,ao);float gr=textureLod(noiseTex,vec3(a.x*.5,u.y*9.,.3),0.).r;s.alb=c*vec3(1.15,.90,.70)*(.35+1.15*gr);float ck=smoothstep(.72,.80,textureLod(noiseTex,vec3(a.x*.55,u.y*5.,.8),0.).g);s.alb*=1.-.75*ck;s.rough=.34+.25*gr;s.n=normalize(s.n+s.ng.zxy*(gr-.5)*.30);s.coat=.25;}
        float sc=smoothstep(.735,.76,textureLod(noiseTex,a.zxy*vec3(3.,.5,3.),0.).g);s.alb=mix(s.alb,vec3(.30,.19,.11),sc*.6);break;}
    case 41:case 56:{float n=textureLod(noiseTex,q*1.3,0.).r,sc=textureLod(noiseTex,q*vec3(9.,1.,9.),0.).g;s.metal=1.;bool g=mat==56;s.alb=g?vec3(1.,.74,.34):mix(vec3(.80,.55,.24),vec3(.46,.31,.15),smoothstep(.50,.80,n));s.rough=g?.17+.18*n:.24+.30*n;s.rough+=.18*smoothstep(.62,.75,sc);s.n=normalize(s.n+(textureLod(noiseTex,q*3.,0.).rgb-.5)*.07);break;}
    case 42:{float n=textureLod(noiseTex,q*1.1,0.).r,sc=textureLod(noiseTex,q*vec3(11.,.8,7.),0.).g;s.metal=1.;s.alb=mix(vec3(.42,.41,.40),vec3(.20,.13,.09),smoothstep(.55,.78,n));s.rough=.30+.28*n+.2*smoothstep(.6,.74,sc);s.n=normalize(s.n+(textureLod(noiseTex,q*2.6,0.).rgb-.5)*.16);break;}
    case 43:tex(s,q*2.4,s.ng,T_LEATHER,1.,.9,c,h,ro,ao);s.alb=c*.55;s.rough=ro*.8;break;
    case 44:{bool w=seed>.5;float n=textureLod(noiseTex,q*.8,0.).r;s.alb=w?vec3(.78,.81,.84):vec3(.045,.23,.58);s.alb*=.88+.22*n;s.rough=.20+.10*n;s.coat=1.;float sc=textureLod(noiseTex,q*vec3(5.,.7,5.),0.).g;s.rough+=.2*smoothstep(.66,.75,sc);break;}
    case 45:{                                                     // the display: q.xy is the panel's own plane
        vec2 u=q.xy;s.alb=vec3(.60,.60,.56);s.rough=.09;s.coat=1.;float on=pulse.y;vec3 e=vec3(.95,.97,.90)*.55*on;vec2 px=abs(fract(u*150.)-.5);e*=.93+.07*step(max(px.x,px.y),.42);
        vec4 fc=faceB[0];float op=1.;for(int i=0;i<nFace;i++)if(int(faceC[i].z)==body){fc=faceB[i];}
        float ey=9.;for(int k=-1;k<=1;k+=2){vec2 z=(u-vec2(k*.18,.03))/vec2(.025,.027*max(fc.y,.1));ey=min(ey,length(z));}
        float x=u.x,yy=-.090-.034*(1.-x*x/.0182);float t=length(vec2(max(abs(x)-.135,0.),u.y-yy))/.0095;float ink=max(smoothstep(1.06,.94,ey),smoothstep(1.1,.9,t));e*=1.-.985*ink;s.alb*=1.-.95*ink;s.emi=e;break;}
    case 46:s.alb=vec3(.06,.065,.075);s.metal=.9;s.rough=.28;s.n=normalize(s.n+(textureLod(noiseTex,q*3.,0.).rgb-.5)*.05);break;
    case 47:s.kind=4;s.emi=vec3(.10,.95,1.25)*2.6*(.35+pulse.x+pulse.y*.4);break;
    case 48:s.alb=vec3(.80,.82,.84);s.rough=.42;s.coat=.3;s.n=normalize(s.n+(textureLod(noiseTex,q*5.,0.).rgb-.5)*.05);break;
    case 49:s.kind=6;s.alb=vec3(.93,.96,.98);s.rough=.02;break;
    case 50:case 51:case 52:{float n=textureLod(noiseTex,q*1.2,0.).r,sc=textureLod(noiseTex,q*vec3(2.6,.5,2.6)+seed,0.).g,ed=s.bump;s.metal=.92;s.alb=mat==50?vec3(.030,.036,.048):mat==51?vec3(.46,.070,.042):vec3(.42,.45,.49);
        s.rough=(mat==50?.20:.24)+.22*n;s.coat=mat==52?0.:.9;float wr=sat(smoothstep(.80,.88,sc)*.45+ed*smoothstep(.35,.6,n));s.alb=mix(s.alb,vec3(.50,.51,.53),wr*.7);s.rough=mix(s.rough,.38,wr);s.coat*=1.-wr;s.n=normalize(s.n+(textureLod(noiseTex,q*2.2,0.).rgb-.5)*.05);break;}
    case 53:s.kind=4;s.emi=vec3(1.,.42,.055)*(1.2+7.*pulse.x);break;
    case 54:{vec2 u=q.xy*38.;vec2 k=floor(u);float w=mod(k.x+k.y,2.);s.alb=vec3(.018);s.rough=.34;s.metal=.4;s.coat=.8;s.n=normalize(s.n+(w>.5?vec3(.10,0,0):vec3(0,.10,0)));break;}
    case 55:s.alb=vec3(.90,.87,.82);s.rough=.16;s.coat=1.;break;
    case 57:{tex(s,q*2.,s.ng,T_LINEN,1.4,.5,c,h,ro,ao);s.alb=vec3(.88,.83,.73)*(.75+.35*h);s.rough=.75;break;}
    case 58:{                                                       // feather vane: x across (-1..1), y root to tip
        float a=q.x,y=q.y;float barb=.5+.5*sin((y*1.-abs(a)*.16)*(200.));float split=textureLod(noiseTex,vec3(y*1.7-abs(a)*.25,sign(a)*.2+seed,.4),0.).r;s.kind=5;s.alb=vec3(.965,.945,.90)*(.86+.14*barb);s.alb=mix(s.alb,vec3(1.,.82,.50),.40*smoothstep(.72,1.,y)*step(.5,q.z));s.alb*=.93+.12*split;s.rough=.55;if(abs(a)<.045*(1.2-y)){s.kind=0;s.alb=vec3(.92,.80,.55);s.rough=.35;}
        s.n=normalize(s.n+vec3(0,barb-.5,0)*.12);break;}
    case 59:s.kind=7;s.alb=vec3(1.,.13,.36);s.rough=0.;s.emi=vec3(1.,.10,.32)*.28;break;
    case 60:s.kind=3;s.alb=vec3(1);s.rough=0.;break;
    case 61:s.kind=6;s.alb=vec3(1.,.45,.62);s.rough=.05;s.emi=vec3(1.,.16,.32)*.38;break;
    case 62:s.kind=5;s.alb=mix(vec3(1.,.66,.76),vec3(1.,.88,.91),q.y);s.rough=.5;break;
    case 63:case 64:s.kind=4;s.emi=s.q;break;
    case 65:s.kind=2;s.emi=vec3(0);s.alb=vec3(.06,.10,.10);s.rough=.01;break;
    case 66:{vec4 t=textureLod(signTex,s.q.xy,0.);s.alb=pow(t.rgb,vec3(2.2));s.rough=.4;s.coat=.4;break;}
    case 67:s.kind=4;s.emi=vec3(1.,.72,.26)*(1.5+9.*pulse.x);break;
    case 69:{s.kind=5;vec3 g=seed<.5?mix(vec3(.050,.175,.022),vec3(.150,.310,.035),seed*2.):seed<.7?vec3(.028,.115,.040):vec3(.86,.38,.47);float n=textureLod(noiseTex,s.p*.55,0.).r;s.alb=g*(.55+.95*n);s.rough=.42;if(seed>.5&&seed<.7)s.alb*=1.1;break;}
    case 70:{float n=textureLod(noiseTex,vec3(s.p.xz*.09,.4),0.).r,n2=textureLod(noiseTex,vec3(s.p.xz*.9,.1),0.).r;s.alb=mix(vec3(.060,.165,.022),vec3(.185,.300,.045),n)*(.55+.9*n2);if(s.ng.y<.9){s.kind=5;s.alb*=1.05+.6*sat((s.p.y-.1)*4.);}else s.n=normalize(s.n+(textureLod(noiseTex,s.p*1.7,0.).rgb-.5)*.9);s.rough=.55;break;}
    case 71:{vec3 t=abs(s.ng.x)>abs(s.ng.z)?vec3(0,0,1):vec3(1,0,0);float u=dot(s.p,t)*3.1;float f=fract(u);float rnd1=hash2(vec2(floor(u),floor(s.p.y*3.7)));vec3 c1=seed<.12?vec3(.62,.060,.045):seed<.25?vec3(.055,.20,.50):seed<.38?vec3(.030,.34,.35):seed<.51?vec3(.68,.24,.040):seed<.64?vec3(.29,.12,.36):seed<.9?vec3(.085,.30,.13):vec3(.75,.55,.12);
        float st=textureLod(noiseTex,s.p*.16,0.).r;s.alb=c1*(.70+.38*rnd1)*(.55+.85*st);s.rough=.34+.2*rnd1;s.coat=.35;s.n=normalize(s.n+t*(f-.5)*-.75*step(.2,s.ng.y));s.alb*=mix(.45,1.,smoothstep(.0,.07,min(f,1.-f)));break;}
    case 72:{tex(s,s.p,s.ng,T_WALL,.35,.7,c,h,ro,ao);vec3 k=seed<.12?vec3(.86,.80,.66):seed<.28?vec3(.88,.70,.55):seed<.42?vec3(.70,.80,.82):seed<.58?vec3(.90,.86,.78):seed<.72?vec3(.83,.66,.62):vec3(.74,.80,.66);float st=textureLod(noiseTex,vec3(s.p.x*.12+s.p.z*.12,s.p.y*.02,seed),0.).r,foot=smoothstep(1.3,.1,s.p.y);s.alb=k*(.72+.5*st)*(.72+.45*sqrt(dot(c,vec3(.333))))*mix(1.,.62,foot*st*1.4);s.rough=.62;break;}
    case 73:{if(seed>.75){tex(s,s.p,s.ng,T_WALNUT,1.2,.5,c,h,ro,ao);s.alb=c*vec3(1.7,1.4,1.1);s.rough=.5;}else{float n=textureLod(noiseTex,s.p*vec3(1.6,.22,1.6),0.).g;s.alb=vec3(.20,.125,.075)*(.35+1.*n);s.rough=.85;s.n=normalize(s.n+(textureLod(noiseTex,s.p*vec3(2.,.3,2.),0.).rgb-.5)*.9);}break;}
    case 74:{float y=s.p.y;float n=textureLod(noiseTex,s.p*.0042,0.).r,n2=textureLod(noiseTex,s.p*.031,0.).r,n3=textureLod(noiseTex,s.p*.15,0.).r;float far=exp(-length(s.p-camE[0])*.0016);n2=mix(.5,n2,.35+.65*far);n3=mix(.5,n3,far);s.n=normalize(s.n+(textureLod(noiseTex,s.p*.0062,0.).rgb-.5)*.55+(textureLod(noiseTex,s.p*.013,0.).rgb-.5)*.9*far+(textureLod(noiseTex,s.p*.04,0.).rgb-.5)*.35*far);float sl=s.n.y;vec3 gr=mix(vec3(.050,.130,.024),vec3(.150,.255,.055),n2)*(.6+.8*n3),rk=mix(vec3(.17,.155,.145),vec3(.34,.31,.28),n3)*(.6+.7*n2);
        float k=smoothstep(.80,.62,sl+.25*(n-.5))*smoothstep(20.,120.,y);k=max(k,smoothstep(190.,330.,y+160.*(n-.5)));s.alb=mix(gr,rk,k);float sn=smoothstep(330.,430.,y+150.*(n-.5))*smoothstep(.30,.60,sl);s.alb=mix(s.alb,vec3(.84,.88,.94),sn);if(y<3.)s.alb=mix(vec3(.62,.54,.38),s.alb,smoothstep(.5,3.,y));s.rough=.85;break;}
    case 75:{vec2 u=s.p.xz;vec3 w=(textureLod(noiseTex,vec3(u*.010,S*.03),0.).rgb-.5)*.20+(textureLod(noiseTex,vec3(u*.05,S*.08),0.).rgb-.5)*.18;s.n=normalize(vec3(w.x,1.,w.z));s.alb=vec3(.010,.085,.125);s.rough=.05;s.coat=1.;break;}
    case 76:{float n=textureLod(noiseTex,s.p*.5,0.).r;s.alb=vec3(.80,.77,.70)*(.72+.45*n);s.rough=.45;s.coat=.2;break;}
    case 77:{vec3 k=seed<.05?vec3(.78,.055,.050):seed<.2?vec3(.92,.58,.05):seed<.4?vec3(.075,.28,.72):seed<.6?vec3(.10,.52,.42):seed<.8?vec3(.30,.15,.08):seed<.97?vec3(.90,.42,.62):vec3(.90,.88,.82);if(seed<.6&&seed>.0||seed==0.){float a=atan(s.p.z+240.,s.p.x);}s.alb=k*(.8+.35*textureLod(noiseTex,s.p*.7,0.).r);s.rough=.45;s.coat=.25;break;}
    case 78:{vec3 v=refract(rd,s.n,.7);vec3 c2=vec3(0);for(int i=0;i<7;i++){float z=.25+float(i)*.42;vec2 u=q.xy*1.1+vec2(dot(v,bodyR[body][0]),v.y)*z*1.9;float r=length(u);float a=atan(u.y,u.x)+z*1.4-S*1.3;float n=textureLod(noiseTex,vec3(cos(a)*.22,sin(a)*.22,z*.3+r*.25),0.).g;c2+=mix(vec3(.10,.55,1.),vec3(.35,.25,1.),float(i)/7.)*pow(n,6.)*1.6*exp(-z*.45);c2+=vec3(.7,.95,1.)*step(.988,hash2(floor(u*9.+z*31.)))*.8;}s.alb=vec3(.01);s.rough=.2;s.emi=c2+vec3(.01,.05,.12);break;}
    case 79:{float n=textureLod(noiseTex,vec3(q.x*1.3,q.y*.12,q.z*3.),0.).r;s.alb=mix(vec3(.62,.33,.075),vec3(1.,.74,.30),n*1.2-.1);s.rough=.30;s.coat=.35;s.n=normalize(s.n+(vec3(n)-.5)*.25);break;}
    case 68:s.alb=vec3(.23,.23,.25);s.rough=.65;break;
    }}

void fetch(Hit h,vec3 o,vec3 d,float time,out Surf s,out int mat,out int body,out float seed){
    s.p=o+d*h.t;s.bump=0.;vec4 a=AT(triT,h.tri*3),b=AT(triT,h.tri*3+1),c=AT(triT,h.tri*3+2);
    if(h.tri<firstS){s.ng=normalize(cross(b.xyz,c.xyz));if(dot(s.ng,d)>0.)s.ng=-s.ng;s.n=s.ng;s.q=vec3(0);mat=int(a.w+.5);seed=b.w;body=0;return;}
    int i=(h.tri-firstS)*9;float w=1.-h.uv.x-h.uv.y,m=a.w;mat=int(mod(m,100.)+.01);body=int(m/100.);seed=fract(m)*1.0001;
    vec3 e1=b.xyz+time*AT(richT,i+1).xyz,e2=c.xyz+time*AT(richT,i+2).xyz;s.ng=normalize(cross(e1,e2));s.n=normalize(AT(richT,i+3).xyz*w+AT(richT,i+4).xyz*h.uv.x+AT(richT,i+5).xyz*h.uv.y);s.q=AT(richT,i+6).xyz*w+AT(richT,i+7).xyz*h.uv.x+AT(richT,i+8).xyz*h.uv.y;
    if(dot(s.ng,d)>0.)s.ng=-s.ng;if(dot(s.n,s.ng)<0.)s.n=-s.n;if(dot(s.n,d)>-.02)s.n=normalize(s.n-d*(dot(s.n,d)+.02));}

float cloudHole(vec3 p){if(gobo.z<=0.)return 1.;vec3 s=sunD.xyz;vec2 q=p.xz+s.xz*((260.-p.y)/max(s.y,.1));float n=textureLod(noiseTex,vec3(q*.0042,.3+S*.002),0.).r-.5;
    float beam=textureLod(noiseTex,vec3((q-gobo.xy)*.018,.7),0.).r;float r=length(q-gobo.xy)+n*gobo.w*1.6;return smoothstep(gobo.z+gobo.w*.4,gobo.z-gobo.w*.4,r)*smoothstep(.40,.60,beam);}

// Every light a path could see goes into a small lottery, weighted by what it would give; only the winner costs a shadow ray
struct Res{vec3 o,d,c;float t,w;};
void cand(inout Res r,vec3 o,vec3 d,float t,vec3 c){float w=max(c.x,max(c.y,c.z));if(!(w>1e-6))return;r.w+=w;if(rnd()*r.w<=w){r.o=o;r.d=d;r.t=t;r.c=c/w;}}
int lamp(vec3 p,vec3 n,float wrap,out float k){float tot=0.,pw=0.;int pick=-1;for(int i=0;i<nLight;i++){vec3 e=lightP[i].xyz-p;float d2=max(dot(e,e),lightP[i].w*lightP[i].w);float c=wrap>.5?1.:max(dot(n,e)/sqrt(d2)+.15,0.);float w=dot(lightC[i].rgb,vec3(.4,.4,.2))/d2*c;tot+=w;if(rnd()*tot<w){pick=i;pw=w;}}k=tot/max(pw,1e-9);return tot<1e-7?-1:pick;}
// mode 0 full, 1 diffuse only, 2 thin (both sides), 3 highlight only
void lit(Surf s,vec3 v,int mode,vec3 T,float cap,float eps,inout Res R){
    float k;int pick=lamp(s.p,s.n,mode==2?1.:0.,k);
    float al=max(s.rough*s.rough,.002);vec3 F0=mix(vec3(.04),s.alb,s.metal);float nv=max(dot(s.n,v),.02);
    for(int j=0;j<2;j++){vec3 l,Li;float tm=1e5,wide=al;
        if(j==0){if(pick<0)continue;vec3 c=lightP[pick].xyz;float r=lightP[pick].w;vec3 z=normalize(vec3(rnd(),rnd(),rnd())*2.-1.+1e-4)*r*pow(rnd(),.3333);vec3 e=c+z-s.p;float d2=dot(e,e);tm=sqrt(d2);l=e/tm;d2=max(d2,r*r*.6);tm=max(tm-r*.9,tm*.05);Li=lightC[pick].rgb/d2*k;wide=clamp(al+.5*r/sqrt(d2),al,1.);}
        else{if(sunC.a<=0.)continue;vec3 a,b;basis(sunD.xyz,a,b);vec2 u=rnd2();float r=sunD.w*sqrt(u.x);l=normalize(sunD.xyz+a*r*cos(6.283*u.y)+b*r*sin(6.283*u.y));Li=sunC.rgb*sunC.a*cloudHole(s.p);}
        float nl=dot(s.n,l),gl=dot(s.ng,l);vec3 o=s.p+s.ng*eps*(gl<0.?-1.:1.);
        if(mode==2){cand(R,o,l,tm,T*min(Li*s.alb/PI*abs(nl)*(gl>0.?.62:.55),vec3(cap)));continue;}
        if(nl<=0.||gl<=0.)continue;
        vec3 hh=normalize(l+v);float vh=max(dot(v,hh),0.),nh=max(dot(s.n,hh),0.);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
        vec3 f=mode==3?vec3(0):(1.-F)*(1.-s.metal)*s.alb/PI;if(mode!=1){f+=F*ndf(nh,wide)*(al*al)/(wide*wide)*vis(nl,nv,wide)*min((wide*wide)/(al*al),1e4);if(s.coat>0.&&s.rough>.12){float fc=.04+.96*pow(1.-vh,5.);f+=s.coat*fc*ndf(nh,max(.02,wide*.3))*vis(nl,nv,.1);}}
        cand(R,o,l,tm,T*min(Li*f*nl,vec3(cap)));}}

// ---- things that glow in the air. kinds: 1 attraction, 2 repulsion, 3 the fused sphere
float ridge(vec3 p){float a=1.-abs(textureLod(noiseTex,p,0.).r*2.-1.),b=1.-abs(textureLod(noiseTex,p*2.7+.3,0.).a*2.-1.);return a*.7+b*.3;}
vec3 orbs(vec3 o,vec3 d,float tm,float time,inout vec3 Tr){vec3 L=vec3(0);
    for(int i=0;i<nOrb;i++){vec3 c=orbP[i].xyz;float R=orbP[i].w;int k=int(orbQ[i].x);float pw=orbQ[i].y,sp=orbQ[i].z,tail=orbQ[i].w;vec3 dir=orbD[i].xyz;float ext=R*(k==3?1.75:2.3);
        vec3 oc=o-c;vec3 e=oc;vec3 dd=d;float str=1.+tail;                                   // the wake: space squeezed along the flight path behind the ball
        float ob=dot(oc,dir),db=dot(d,dir);
        // bounding: a capsule from the centre back along the path
        float b=dot(oc,d),q=dot(oc,oc);float t0,t1;float RR=ext*(1.+tail*1.6);vec3 cc=c-dir*ext*tail*1.5;vec3 o2=o-cc;b=dot(o2,d);float disc=b*b-dot(o2,o2)+RR*RR;if(disc<=0.)continue;disc=sqrt(disc);t0=max(-b-disc,0.);t1=min(-b+disc,tm);if(t1<=t0)continue;
        int N=k==3?30:20;float dt=(t1-t0)/float(N);float t=t0+dt*rnd();
        for(int j=0;j<N;j++,t+=dt){vec3 x=(oc+d*t);float al=dot(x,dir);vec3 y=x;float fade=1.;if(tail>0.&&al<0.){y-=dir*al*(1.-1./(1.+tail*3.));float back=sat(-al/(ext*tail*3.));fade=1.-back;y*=1.+back*2.2;}
            float r=length(y)/R;if(r>1.75)continue;vec3 n=y/(r*R+1e-5);float ds=dt/R;
            if(k==1){float a=sp*3./(r+.25);float ca=cos(a),sa=sin(a);vec3 z=y/R;z.xy=mat2(ca,-sa,sa,ca)*z.xy;float w=ridge(z*vec3(.35,.35,.9)+vec3(0,0,-sp*.2));float disk=exp(-pow(abs(y.z/R)*2.6,2.));float core=exp(-r*r*26.);
                float e2=pow(w,5.)*disk*smoothstep(1.7,.35,r)*2.6;vec3 cc1=mix(vec3(.01,.16,.95),vec3(.18,.85,1.),pow(w,3.));L+=Tr*(cc1*e2*2.4+vec3(.5,.9,1.)*core*16.+vec3(.02,.30,1.)*exp(-pow((r-.62)*7.,2.))*.7)*pw*ds*1.5;float ab=smoothstep(.34,.20,r)*(1.-core)*7.;Tr*=exp(-ab*ds*pw);}
            else if(k==2){float ph=fract(sp*.9);float sh=0.;for(int s=0;s<3;s++){float rr=fract(ph+float(s)/3.);sh+=exp(-pow((r-.25-rr*1.35)*11.,2.))*(1.-rr)*(1.-rr);}float w=ridge(n*.55+vec3(0,0,-sp*.35+r*.15));float sp2=pow(w,9.)*smoothstep(1.75,.2,r);
                L+=Tr*(vec3(1.,.05,.045)*sh*1.7*(.4+w)+vec3(1.,.16,.05)*sp2*7.+vec3(1.,.62,.38)*exp(-r*r*20.)*15.)*pw*ds*1.4;}
            else{vec3 z=y/R;float a=sp*1.6+r*2.2;float ca=cos(a),sa=sin(a);z.xz=mat2(ca,-sa,sa,ca)*z.xz;a=sp*1.1-r;ca=cos(a);sa=sin(a);z.xy=mat2(ca,-sa,sa,ca)*z.xy;
                vec3 warp=(textureLod(noiseTex,z*.40+vec3(sp*.10),0.).rgb-.5);float tb=ridge(z*.46+warp*.42);float fine=ridge(z*1.25-warp*.5+vec3(0,sp*.18,0));
                vec3 zn=normalize(z+1e-5);float fil=ridge(zn*.62+warp*.22+vec3(sp*.07));                     // radial, branching: a function of direction only
                float core=smoothstep(.62,.30,r);float shell=exp(-pow((r-.93-.12*(tb-.5))*8.,2.));float mid=smoothstep(1.02,.7,r)*smoothstep(.25,.6,r);
                float vein=pow(sat(tb*1.10-.08),14.);float arcs=pow(sat(fil*1.09-.07),22.)*smoothstep(1.55,.4,r);
                vec3 em=vec3(.13,.015,.42)*core*.9+vec3(.62,.30,1.)*vein*core*30.+vec3(.36,.05,.95)*mid*pow(tb,4.)*2.6+vec3(.55,.12,1.)*shell*(.25+2.6*pow(fine,5.))*1.25+vec3(.80,.62,1.)*arcs*13.;
                em+=vec3(.36,.06,.85)*exp(-(r-1.)*5.)*step(1.,r)*.22*pow(fine,2.)*2.;
                L+=Tr*em*pw*ds*1.35*fade*fade*(tail>0.&&al<0.?1.0:1.);Tr*=exp(-(core*4.5+mid*1.1*(1.-tb)+shell*.8)*ds*sat(pw)*fade);}
        }}
    if(beamC.w>0.){vec3 a=beamA.xyz,ax=beamB.xyz-a;float len=length(ax);ax/=len;                   // the light cone, brightest along the shell, with streaks
        vec3 w=o-a;float da=dot(d,ax),wa=dot(w,ax);float den=1.-da*da;float tc=den>1e-4?(da*wa-dot(d,w))/den:0.;float span=(beamB.w+beamA.w)*1.6/sqrt(max(den,.02));float t0=max(tc-span,0.),t1=min(tc+span,tm);
        if(t1>t0){float dt=(t1-t0)/20.,t=t0+dt*rnd();for(int j=0;j<20;j++,t+=dt){vec3 x=w+d*t;float h=dot(x,ax);if(h<0.||h>len*1.06)continue;float R=mix(beamA.w,beamB.w,h/len);vec3 y=x-ax*h;float r=length(y)/R;if(r>1.4)continue;
            float n=textureLod(noiseTex,vec3(y/R*.35+ax*(h/len*.8-clock_*2.4)),0.).r;float g=exp(-r*r*7.)*2.2+exp(-pow((r-.86)*8.,2.))*.8*(.4+n)+.35*smoothstep(1.1,.6,r)*n;L+=Tr*beamC.rgb*beamC.w*g*dt/R*.42;}}}
    return L;}

float puffDen(int i,vec3 p){vec3 e=(p-puffP[i].xyz)/puffP[i].w;float r=length(e*vec3(1.,puffQ[i].w,1.));if(r>1.)return 0.;vec3 n=e*.28+vec3(puffQ[i].y,puffQ[i].z*.05,puffQ[i].y*1.7);
    float f=textureLod(noiseTex,n,0.).b*.62+textureLod(noiseTex,n*2.6+.2,0.).b*.28+textureLod(noiseTex,n*6.7,0.).b*.10;return max(f*1.35-.28-r*r*.72,0.)*puffQ[i].x;}
uniform vec4 deckA,deckB;             // the cloud layer: bottom, top, density, coverage | hole centre xz, radius, light from inside
float deckDen(vec3 p){float h=(p.y-deckA.x)/(deckA.y-deckA.x);if(h<0.||h>1.)return 0.;vec3 q=p*vec3(.0052,.0072,.0052)+vec3(S*.0016,0,.2);float n=textureLod(noiseTex,q,0.).b*.70+textureLod(noiseTex,q*3.3+.4,0.).b*.22+textureLod(noiseTex,q*10.1,0.).b*.08;n=(n-.5)*1.5+.5;
    float shape=smoothstep(0.,.22,h)*smoothstep(1.,.45,h);float hole=0.;if(deckB.z>0.){float r=length(p.xz-deckB.xy);hole=smoothstep(deckB.z*1.25,deckB.z*.72,r+(n-.5)*deckB.z*.7);}
    return max(n-(1.-deckA.w)-.40*h*h,0.)*5.*smoothstep(0.,.15,h)*(1.-hole)*deckA.z;}

// Stochastic collision in dust and cloud: returns the distance, or a large number
float scatterAt(vec3 o,vec3 d,float tm,out vec3 alb){alb=vec3(1);float best=1e9;
    for(int i=0;i<nPuff;i++){vec3 e=o-puffP[i].xyz;float R=puffP[i].w*(puffQ[i].w<1.?1./puffQ[i].w:1.);float b=dot(e,d),q=b*b-dot(e,e)+R*R;if(q<=0.)continue;q=sqrt(q);float a=max(-b-q,0.),z=min(min(-b+q,tm),best);if(z<=a)continue;
        float dt=(z-a)/9.,t=a+dt*rnd(),tau=-log(max(rnd(),1e-6)),ac=0.;for(int j=0;j<9;j++,t+=dt){ac+=puffDen(i,o+d*t)*dt;if(ac>tau){best=t;alb=puffQ[i].z<-.5?vec3(.35,.32,.30):vec3(.80,.77,.74);break;}}}
    if(deckA.z>0.){float a=0.,z=tm;if(abs(d.y)>1e-4){float t0=(deckA.x-o.y)/d.y,t1=(deckA.y-o.y)/d.y;a=max(min(t0,t1),0.);z=min(max(t0,t1),tm);}else if(o.y<deckA.x||o.y>deckA.y)z=-1.;z=min(z,min(best,a+900.));
        if(z>a){float dt=(z-a)/26.,t=a+dt*rnd(),tau=-log(max(rnd(),1e-6)),ac=0.;for(int j=0;j<26;j++,t+=dt){ac+=deckDen(o+d*t)*dt;if(ac>tau){best=t;alb=vec3(.995);break;}}}}
    return best<tm?best:1e9;}

vec3 fogLight(vec3 o,vec3 d,float t,inout vec3 T,inout Res R){                       // haze: ambient analytically, one lamp and the sun by sampling
    float dn=fogA.x;if(dn<=0.)return vec3(0);float H=fogA.y;float a=exp(-max(o.y-fogA.z,0.)/H),k=d.y/H;float od=dn*a*(abs(k*t)>1e-4?(1.-exp(-clamp(k*t,-30.,30.)))/k:t);od=min(max(od,0.),30.);float tr=exp(-od);vec3 L=fogB.rgb*(1.-tr);
    float tt=min(t,220.);
    if(nLight>0){int i=0;float tot=0.,pw=0.;for(int j=0;j<nLight;j++){vec3 e=lightP[j].xyz-o;float s=clamp(dot(e,d),0.,tt);float dd=length(e-d*s)+.5;float w=dot(lightC[j].rgb,vec3(.3333))/dd;tot+=w;if(rnd()*tot<w){i=j;pw=w;}}
        vec3 e=lightP[i].xyz-o;float del=dot(e,d),D=max(length(e-d*del),.08+lightP[i].w*.5);float ta=atan(-del/D),tb=atan((tt-del)/D);float u=rnd(),z=D*tan(mix(ta,tb,u));float s=del+z;vec3 p=o+d*s;vec3 l=lightP[i].xyz-p;float d2=dot(l,l);float dl=sqrt(d2);
        float pdf=D/((tb-ta)*(D*D+z*z));if(tot>0.)cand(R,p,l/dl,max(dl-lightP[i].w*1.05,dl*.05),T*lightC[i].rgb/max(d2,lightP[i].w*lightP[i].w)*(tot/pw)*dn*exp(-max(p.y-fogA.z,0.)/H)/(4.*PI)/pdf*exp(-od*s/max(t,.01)));}
    if(sunC.a>0.&&fogA.w>0.){float tm=min(t,900.);float s=tm*rnd();vec3 p=o+d*s;float ch=cloudHole(p);if(ch>.001){float c=dot(d,sunD.xyz);float ph=.55*.0796+.45*.0796*(1.-.49)/pow(1.49-1.4*c,1.5);cand(R,p,sunD.xyz,1e5,T*sunC.rgb*sunC.a*ch*fogA.w*dn*exp(-max(p.y-fogA.z,0.)/(H*6.))*tm*ph*exp(-od*s/max(t,.01)));}}
    T*=tr;return L;}

// Bends camera rays near heavy energy: 0 gravity (towards), 1 expanding shell of pressed air
void bend(inout vec3 o,inout vec3 d,int i){vec3 e=lensA[i].xyz-o;float tc=dot(e,d);vec3 c=o+d*tc-lensA[i].xyz;float b=length(c)/lensA[i].w;if(b>1.||tc<0.)return;vec3 n=c/(length(c)+1e-5);float k=lensB[i].y;
    if(lensB[i].x<.5)d=normalize(d-n*k*pow(1.-b,2.)*(.35+b)*1.6);else{float r=(b-.86)*7.;d=normalize(d+n*k*r*exp(-r*r)*1.2);}}

float gMask=0.;                                    // primary ray met a character
vec3 radiance(vec3 o,vec3 d,float time,out vec3 aAlb,out vec4 aNrm){
    vec3 L=vec3(0),T=vec3(1);aAlb=vec3(0);aNrm=vec4(0);bool aux=false,spec=true;int diff=0,spins=0,b=0,li=0;
    bool gel=false,straight=false;int gb=0,gk=0;vec3 gw=vec3(1),gA=vec3(1),ga=vec3(1);float mfp=.1;                   // walking inside a body
    for(int it=0;it<44;it++){
        Res R0=Res(vec3(0),vec3(0,1,0),vec3(0),0.,0.),R1=R0;float tm=1e5;bool seg=false;float size=bodyCol[gb].w;
        if(gel)tm=straight?size*4.:-log(max(rnd(),1e-6))*mfp;
        else if(li<nLens){float tc=dot(lensA[li].xyz-o,d);if(tc<0.||length(o+d*tc-lensA[li].xyz)>lensA[li].w){li++;continue;}tm=tc;seg=true;}
        Hit h=Hit(tm,-1,vec2(0));bool got=walk(o,d,time,false,gel,h);
        vec3 v=-d,Tl=T;int lm=-1;Surf f;bool end=false;float eps=1e-4+2e-5*h.t,cap=1e4;if(macroK>.5)eps=2e-5;
        Surf s;int mat=0,body=0;float seed=0.;if(got){fetch(h,o,d,time,s,mat,body,seed);}
        if(gel){eps=1e-4*max(size,.02);
            gw*=straight?exp(-(1.-gA)*(1.-gA)*h.t/size*5.5):vec3(1);L+=T*gw*bodyGlow[gb].rgb*h.t/size;bool out_=false;
            if(got){f=s;if(mat==30){if(straight){vec3 q=refract(d,s.n,1.38);if(dot(q,q)<.1){d=reflect(d,s.n);o=s.p+s.ng*eps;gw*=.92;straight=false;mfp=.085*size;continue;}
                        T*=gw;gel=false;d=q;o=s.p-s.ng*eps;spec=true;if(++spins>5)break;continue;}f.ng=-s.ng;f.n=-s.n;}
                else{gw*=.35;f.ng=-d;f.n=-d;}out_=true;}
            else{o+=d*h.t;gw*=ga;gk++;if(straight||gk>13||max(gw.x,max(gw.y,gw.z))<.02){f.p=o;f.ng=f.n=-d;gw=min(gw,gA*.8);out_=true;}
                else{float z=rnd()*2.-1.,a=6.2832*rnd(),q=sqrt(1.-z*z);d=vec3(q*cos(a),z,q*sin(a));continue;}}
            T*=gw;gel=false;f.alb=vec3(1);f.rough=1.;f.metal=0.;f.coat=0.;lm=1;Tl=T;v=f.n;cap=30.;d=cosine(f.n,rnd2());if(dot(d,f.ng)<=0.)d=reflect(d,f.ng);o=f.p+f.ng*eps*2.;spec=false;if(++diff>=maxBounce)end=true;}
        else do{
            float t=got?h.t:seg?tm:3000.;if(b++>maxBounce+4){end=true;break;}
            if(spec){vec3 Tr=vec3(1);L+=T*orbs(o,d,got||seg?h.t:1e5,time,Tr);T*=Tr;}
            if(seg&&!got){o+=d*tm;bend(o,d,li);li++;break;}if(seg)li=nLens;
            vec3 sa;float ts=scatterAt(o,d,got?h.t:2500.,sa);bool smoke=ts<1e8&&!(got&&spec&&(mat==64||mat==63));if(smoke)t=ts;
            if(b==1||(spec&&b<4))L+=T*fogLight(o,d,t,T,R1);else if(fogA.x>0.){float tr=exp(-fogA.x*min(t,900.)*exp(-max(o.y+d.y*min(t,300.)*.4-fogA.z,0.)/fogA.y));L+=T*fogB.rgb*(1.-tr);T*=tr;}
            if(smoke){vec3 p=o+d*ts;if(!aux){aux=true;aAlb=sa*.9;aNrm=vec4(-d*.5,ts);}
                float k;int pk=lamp(p,d,1.,k);if(pk>=0){vec3 e=lightP[pk].xyz-p;float dl=length(e);cand(R0,p,e/dl,max(dl-lightP[pk].w,dl*.05),T*sa*lightC[pk].rgb/max(dl*dl,lightP[pk].w*lightP[pk].w)*k*.0796);}
                if(sunC.a>0.){float ch=deckA.z>0.?1.:cloudHole(p);float od=0.;if(deckA.z>0.){for(int j=0;j<5;j++)od+=deckDen(p+sunD.xyz*(float(j)+rnd())*14.)*14.;}float c=dot(d,sunD.xyz);float ph=.0796*.6+.4*.0796*(1.-.5625)/pow(1.5625-1.5*c,1.5);cand(R0,p,sunD.xyz,1e5,T*sa*sunC.rgb*sunC.a*ch*(exp(-od*1.4)+.28*exp(-od*.25))*ph*(deckA.z>0.?1.9:1.));}
                T*=sa;spec=false;if(++diff>3){L+=T*sky(vec3(0,1,0))*.5;end=true;break;}o=p;float z=rnd()*2.-1.,a=6.2832*rnd(),r=sqrt(1.-z*z);d=vec3(r*cos(a),z,r*sin(a));break;}
            if(!got){vec3 k=sky(d);if(!aux){aNrm=vec4(0,0,0,3000);aAlb=clamp(k,0.,1.);aux=true;}if(diff>0)k=min(k,vec3(6.));L+=T*k;end=true;break;}
            if(!aux&&((mat>=30&&mat<58)||mat>80))gMask=1.;shade(s,mat,body,seed,d,time);float nv=sat(dot(s.n,v));f=s;
            if(s.kind==4){if(spec)L+=T*s.emi;if(!aux){aux=true;aAlb=clamp(s.emi,0.,1.);aNrm=vec4(s.n,h.t);}if(mat==64||mat==63){o=s.p+d*eps;if(++spins>6)end=true;}else end=true;break;}
            L+=T*(diff>0?min(s.emi,vec3(3.)):s.emi);
            if(!aux){aux=true;bool mirror=s.rough<.05&&(s.kind==2||s.kind==3||s.kind>5||s.metal>.5||s.coat>.9);aAlb=mirror?clamp(s.alb+.10,0.,1.):s.kind==1?s.alb*.9+.05:s.alb;aNrm=vec4(s.n,h.t);}
            if(s.kind==2){                                              // window: reflection or the room already added
                float F=.05+.95*pow(1.-nv,5.);F=min(F*1.7,1.);if(mat==65){if(rnd()<F){d=reflect(d,s.n);o=s.p+s.ng*eps;}else{T*=vec3(.86,.93,.92);o=s.p-s.ng*eps;}if(++spins>5)end=true;break;}
                L-=T*s.emi*F;float pr=clamp(F,.25,1.);if(diff>0||rnd()>pr){end=true;break;}T*=F/pr;d=reflect(d,ggx(s.n,s.rough*s.rough+1e-4,rnd2()));if(dot(d,s.ng)<=0.)end=true;o=s.p+s.ng*eps;spec=true;if(++spins>5)end=true;break;}
            if(s.kind==6){float F=min(dielectric(max(nv,.01),1.45)*1.8,1.);if(rnd()<F){d=reflect(d,s.n);o=s.p+s.ng*eps;}else{T*=s.alb;o=s.p-s.ng*eps;}if(++spins>7)end=true;break;}
            if(s.kind==3||s.kind==7){                                   // water, ruby: true refraction in and out
                bool in_=dot(d,cross(AT(triT,h.tri*3+1).xyz,AT(triT,h.tri*3+2).xyz))>0.;float ior=s.kind==3?1.333:1.76;float F=dielectric(max(nv,.001),in_?1./ior:ior);
                if(s.kind==7&&in_)T*=exp(-(1.-s.alb)*h.t*bodyCol[7].w);vec3 r=refract(d,s.n,in_?ior:1./ior);if(rnd()<F||dot(r,r)<.1){d=reflect(d,s.n);o=s.p+s.ng*eps;}else{d=r;o=s.p-s.ng*eps;}if(++spins>9)end=true;break;}
            cap=diff>0?8.:1e4;Tl=T;
            if(s.kind==5){lm=2;T*=s.alb;bool th=rnd()<.42;d=cosine(th?-s.n:s.n,rnd2());o=s.p+(th?-s.ng:s.ng)*eps;spec=false;if(++diff>=maxBounce)end=true;break;}     // thin: feathers, petals, leaves
            if(s.kind==1){lm=3;f.alb=vec3(0);f.metal=0.;float F=dielectric(max(nv,.02),1.38)+.03*s.coat,pr=clamp(F,.12,.9);
                if(rnd()<pr){T*=F/pr;d=reflect(d,ggx(s.n,s.rough*s.rough*.55,rnd2()));if(dot(d,s.ng)<=0.)end=true;o=s.p+s.ng*eps;spec=s.rough<.2;if(++spins>4)end=true;break;}
                T*=(1.-F)/(1.-pr);gA=clamp(s.alb,.02,.985);ga=1.-exp(-5.09406*gA+2.61188*gA*gA-4.31805*gA*gA*gA);gel=true;gb=body;gk=0;gw=vec3(1);{float bl=bodyB[body].x>1.5&&bodyB[body].x<2.5?1.:0.;mfp=mix(.085,.045,bl)*bodyCol[body].w;straight=rnd()<mix(.07,.03,bl);}       // a share of the light crosses in a straight line
                d=refract(d,s.n,1./1.38);if(!straight)d=normalize(mix(d,-cosine(s.ng,rnd2()),.55));o=s.p-s.ng*1e-4*max(bodyCol[body].w,.02)*2.;break;}
            // opaque
            lm=s.rough<.12?1:0;o=s.p+s.ng*eps;vec3 F0=mix(vec3(.04),s.alb,s.metal);
            if(s.coat>0.&&diff==0){float Fc=s.coat*(.04+.96*pow(1.-nv,5.)),pc=clamp(Fc,.15,.8);if(rnd()<pc){T*=Fc/pc;d=reflect(d,ggx(s.n,s.rough<.12?s.rough*s.rough+1e-4:.0016,rnd2()));spec=true;if(dot(d,s.ng)<=0.||++spins>3)end=true;break;}T*=(1.-Fc)/(1.-pc);}
            vec3 F=F0+(max(vec3(1.-s.rough),F0)-F0)*pow(1.-nv,5.);float lf=dot(F,vec3(.3333)),ld=dot(s.alb,vec3(.3333))*(1.-s.metal),ps=clamp(lf/(lf+ld+1e-4),.12,s.metal>.9?1.:.9);if(diff>0&&s.metal<.5)ps=0.;
            if(rnd()<ps){float al=max(s.rough*s.rough,1e-4);vec3 m=ggx(s.n,al,rnd2()),r=reflect(d,m);float nl=dot(s.n,r);if(nl<=0.||dot(r,s.ng)<=0.){end=true;break;}float nh=max(dot(s.n,m),1e-4),vh=max(dot(v,m),1e-4);vec3 Fh=F0+(1.-F0)*pow(1.-vh,5.);T*=Fh*min(vis(nl,max(nv,.02),al)*4.*nl*vh/nh,3.)/ps;d=r;spec=s.rough<.12;if(!spec)diff+=b>2?1:0;if(++spins>5)end=true;}
            else{T*=s.alb*(1.-s.metal)*(1.-F)/(1.-ps);d=cosine(s.n,rnd2());if(dot(d,s.ng)<=0.)end=true;spec=false;if(++diff>=maxBounce)end=true;}
        }while(false);
        if(lm>=0)lit(f,v,lm,Tl,cap,eps,R0);
        for(int k=0;k<2;k++){Res r=R0;if(k==1)r=R1;if(r.w<=0.)continue;Hit g=Hit(r.t,-1,vec2(0));if(!walk(r.o,r.d,time,true,false,g))L+=r.c*r.w;}
        if(end)break;
        if(b>1&&!gel){float mx=max(T.x,max(T.y,T.z)),k=clamp(mx,.08,1.);if(rnd()>k)break;T/=k;}
    }
    return L;}

void main(){
    ivec2 px=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(px,ivec2(res))))return;
    rng=uint(px.x)*1973u+uint(px.y)*9277u*4001u+uint(frameId)*26699u+uint(sampleId)*7919u*131u|1u;rnd();rnd();
    float base=hash2(vec2(px)+float(frameId%64)*3.7),i=float(sampleId);
    float time=fract(base+i*.61803399);vec2 j=fract(vec2(hash2(vec2(px)+7.1),hash2(vec2(px)+19.3))+i*vec2(.7548777,.5698403)+float(frameId)*vec2(.38,.71));
    vec2 l=fract(vec2(hash2(vec2(px)+37.),hash2(vec2(px)+53.))+i*vec2(.8191725,.6710436)+float(frameId)*vec2(.17,.59));
    j=vec2(j.x<.5?sqrt(2.*j.x)-1.:1.-sqrt(2.-2.*j.x),j.y<.5?sqrt(2.*j.y)-1.:1.-sqrt(2.-2.*j.y))*.72+.5;       // tent filter
    vec2 uv=((vec2(px)+j)/res*2.-1.)*vec2(res.x/res.y,1.);
    vec3 E=mix(camE[0],camE[1],time),R=normalize(mix(camR[0],camR[1],time)),U=normalize(mix(camU[0],camU[1],time)),F=normalize(mix(camF[0],camF[1],time));vec3 lp=mix(lensP[0],lensP[1],time);
    vec3 d=normalize(F+(R*uv.x+U*uv.y)*lp.x);vec3 foc=E+d*lp.z/dot(d,F);float a=6.2832*l.y,r=sqrt(l.x)*lp.y;vec3 o=E+(R*cos(a)+U*sin(a))*r;d=normalize(foc-o);
    vec3 al;vec4 nr;vec3 c=radiance(o,d,time,al,nr);if(any(isnan(c))||any(isinf(c)))c=vec3(0);c=max(c,0.);float m=max(c.x,max(c.y,c.z));if(m>60.)c*=60./m;
    imageStore(accum,px,(sampleId==0?vec4(0):imageLoad(accum,px))+vec4(c,gMask));
    imageStore(aovA,px,(sampleId==0?vec4(0):imageLoad(aovA,px))+vec4(al,1));
    imageStore(aovN,px,(sampleId==0?vec4(0):imageLoad(aovN,px))+vec4(nr.xyz,min(nr.w,3000.)));
}
