#version 330
// Shared by every material: noise, sky lookup, image based lighting, lights, shadows.
#define PI 3.14159265
uniform float S;              // story time (slows down with the slow-motion shot)
uniform vec3 eye;
uniform vec3 moon;            // direction towards the moon
uniform mat4 lightVP;
uniform sampler2D envAtlas;   // equirect environment, one prefiltered roughness per row
uniform sampler2D shadowMap;
uniform vec4 lamp[12];        // xyz, radius of influence
uniform vec4 lampCol[12];
uniform vec4 mplane;         // plane of the current mirror pass (street, or a glass facade)
uniform float fogK;           // haze density: lower for shots measured in kilometres
uniform sampler2D envB;       // the same six levels, captured inside the blue realm
uniform sampler2D cosmosMap,infernoMap;       // baked by cosmos.frag: what lies beyond each realm's boundary
uniform vec4 envMix;          // x: how much of the light comes from the blue realm
uniform vec4 domA,domW,domB,domK;             // blue shell | running mirror front | red realm (centre, radius each) | sky failed, on, healed, depth haze
uniform float hush;           // puddles that already show the other sky
uniform int pass_;            // 0 shadow, 1 mirror, 2 main, 3 environment capture

float hash(float n){return fract(sin(n*127.1)*43758.5453);}
float hash(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*37.7);}
float hash(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float noise(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+1.),f.x),f.y),f.z);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*noise(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
// Voronoi edge distance: thin where two cells meet. Used for every crack in the film.
float crack(vec2 p,out float id){
    vec2 n=floor(p),f=fract(p),mg,mr;float md=8.;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(i,j);
        vec2 r=g+vec2(hash(n+g),hash(n+g+71.7))-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
    id=hash(n+mg+3.3);md=8.;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=mg+vec2(i,j);
        vec2 r=g+vec2(hash(n+g),hash(n+g+71.7))-f;
        if(dot(mr-r,mr-r)>1e-5)md=min(md,dot(.5*(mr+r),normalize(r-mr)));}
    return md;}

const float LEVELS=6.;        // rows 0-4: rising roughness, row 5: diffuse irradiance
vec3 atlas(vec3 d,float row){
    vec2 uv=vec2(atan(d.x,-d.z)/(2.*PI)+.5,acos(clamp(d.y,-1.,1.))/PI);
    uv.y=clamp(uv.y,.006,.994);
    vec2 q=vec2(uv.x,(uv.y+row)/LEVELS);vec3 c=texture(envAtlas,q).rgb;return envMix.x>0.?mix(c,texture(envB,q).rgb,envMix.x):c;}
vec3 envSpec(vec3 d,float rough){float r=clamp(rough,0.,1.)*4.,i=min(floor(r),3.);return mix(atlas(d,i),atlas(d,i+1.),r-i);}
vec3 irradiance(vec3 n){return atlas(n,5.);}

float ggx(vec3 N,vec3 V,vec3 L,float rough){
    vec3 H=normalize(V+L);float a=max(rough*rough,.003),a2=a*a;
    float nh=max(dot(N,H),0.),nl=max(dot(N,L),0.),nv=max(dot(N,V),1e-3);
    float d=nh*nh*(a2-1.)+1.,k=(rough+1.)*(rough+1.)/8.;
    return a2/(PI*d*d)*.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));}
float fres(vec3 H,vec3 V){return pow(1.-clamp(dot(H,V),0.,1.),5.);}

float meshShadow(vec3 P,vec3 N){
    vec4 q=lightVP*vec4(P+N*.05,1);vec3 c=q.xyz/q.w*.5+.5;
    if(c.x<.002||c.y<.002||c.x>.998||c.y>.998||c.z>1.)return 1.;
    vec2 px=1./vec2(textureSize(shadowMap,0));float s=0.;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)
        s+=step(c.z-.0009,texture(shadowMap,c.xy+vec2(i,j)*px*1.4).x);
    return s/9.;}

const vec3 MOONLIGHT=vec3(.62,.80,1.15)*2.3;
// Direct light from moon and lamps plus split-sum style environment light.
// The inside of concrete and asphalt, laid bare: matrix, aggregate that stayed or was torn out, dust on whatever faces up. q in metres, fixed to the piece.
void fracture(vec3 q,float seed,float px,inout vec3 a,inout vec3 n,out float r){
    float v=smoothstep(.030,.004,px),v2=smoothstep(.008,.0012,px);vec3 s=q+seed*7.;float b=noise(s*2.3),m=noise(s*8.),g=noise(s*24.),f=noise(s*70.);
    float ag=smoothstep(.60,.66,g)*v,pit=smoothstep(.66,.74,noise(s*31.+40.))*v;
    a*=.50+.50*b+.34*m+.30*(f-.5)*v2;a=mix(a,a*mix(vec3(1.75,1.65,1.5),vec3(.62,.66,.72),step(.5,noise(s*9.+20.))),ag*.75);a*=1.-.62*pit;
    float up=smoothstep(.25,.95,n.y+.7*(m-.5));a=mix(a,vec3(.135,.130,.124)*(.70+.5*f),.42*up);
    n=normalize(n+.34*(vec3(m,noise(s*8.+5.),noise(s*8.+9.))-.5)+v*.55*(vec3(g,noise(s*24.+5.),noise(s*24.+9.))-.5)+v2*.35*(vec3(f,noise(s*70.+5.),noise(s*70.+9.))-.5));
    float w0=noise(s*.9+3.),k0=abs(noise(s*1.3+11.)-.5),k1=abs(noise(s*3.7+17.)-.5),ln=smoothstep(.022,.004,k0)*.8+smoothstep(.018,.003,k1)*.5*step(.45,b);a*=(.68+.62*w0)*(1.-.75*min(ln,1.));a=mix(a,vec3(.085,.055,.036),.35*smoothstep(.62,.80,noise(s*1.7+31.)));
    r=mix(.93,.66,ag)-.14*up;}
vec3 shade(vec3 P,vec3 N,vec3 V,vec3 albedo,float rough,vec3 F0,float ao,float moonVis,float wrap){
    vec3 c=vec3(0);
    float nl=max((dot(N,moon)+wrap)/(1.+wrap),0.);
    vec3 H=normalize(V+moon);
    c+=MOONLIGHT*moonVis*(albedo/PI*nl+(F0+(1.-F0)*fres(H,V))*ggx(N,V,moon,rough)*max(dot(N,moon),0.));
    for(int i=0;i<12;i++){
        if(lampCol[i].r+lampCol[i].g+lampCol[i].b<.001)continue;
        vec3 L=lamp[i].xyz-P;float d2=dot(L,L),r=lamp[i].w;
        float w=clamp(1.-d2*d2/(r*r*r*r),0.,1.);if(w<=0.)continue;
        L/=sqrt(d2);H=normalize(V+L);
        float k=w*w/(d2+.35);
        c+=lampCol[i].rgb*k*(albedo/PI*max((dot(N,L)+wrap)/(1.+wrap),0.)
            +(F0+(1.-F0)*fres(H,V))*ggx(N,V,L,rough)*max(dot(N,L),0.))*mix(1.,ao,.5);
    }
    float nv=max(dot(N,V),0.);
    vec3 F=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
    c+=(irradiance(N)*albedo*(1.-F)+envSpec(reflect(-V,N),rough)*F)*ao;
    return c;}

uniform vec3 hazeCol;
vec2 equi(vec3 d){return vec2(atan(d.x,-d.z)/(2.*PI)+.5,acos(clamp(d.y,-1.,1.))/PI);}
// Stars are evaluated per pixel so they stay sharp under any lens; they gather in drifts and leave the rest dark.
vec3 stars(vec3 d){vec3 c=vec3(0);float drift=smoothstep(.42,.80,noise(d*2.3+4.))*.9+.05;
    for(int k=0;k<3;k++){float n=k==0?34.:k==1?72.:130.;vec3 p=d*n,i=floor(p);float h=hash(i+float(k)*17.);if(h>drift*(k==0?.10:.30))continue;
        vec3 o=normalize(i+.25+.5*vec3(hash(i+1.),hash(i+2.),hash(i+3.)));float a=length(d-o)*(k==0?620.:900.),m=pow(hash(i+5.),7.);
        c+=mix(vec3(.55,.75,1.4),vec3(1.4,1.05,.8),step(.86,hash(i+6.)))*(exp(-a*a*1.5)*(.35+5.*m)+.05*m*exp(-a*.55));}
    return c;}
vec3 cosmos(vec3 d){return textureLod(cosmosMap,equi(d),0.).rgb+stars(d);}
vec3 inferno(vec3 d){return textureLod(infernoMap,equi(d),0.).rgb;}
float leave(vec3 o,vec3 v,vec4 s,out float enter){o-=s.xyz;float b=dot(o,v),h=b*b-dot(o,o)+s.w*s.w;enter=1e9;if(h<0.)return -1.;h=sqrt(h);enter=-b-h;return -b+h;}
// Both realms are closed volumes in street coordinates. Whatever a ray meets behind their boundary is replaced by the
// realm's own depth, for every material, the sky and the mirror pass alike; nothing is ever cross-faded in screen space.
vec3 realms(vec3 c,vec3 P){
    c=max(min(c,vec3(36.)),vec3(0));if(domK.y<.5&&domB.w<=0.)return c;vec3 v=P-eye;float d=length(v),en,e2;v/=d;
    if(domK.y>.5&&length(eye-domA.xyz)<domA.w+1.){
        float ex=min(leave(eye,v,vec4(domW.xyz,max(domW.w,.01)),en),leave(eye,v,domA,e2));if(ex<0.)ex=0.;
        float beyond=smoothstep(ex-.3-.004*ex,ex+.3+.004*ex,d);
        if(domK.x>0.){float th=.62-.55*v.y+.42*(noise(v*2.6+3.)-.5)+.14*(noise(v*9.)-.5),k=domK.x*1.45,cave=smoothstep(th,th+.05,k);       // the sky gives way from the zenith like molten glass
            c=mix(c,cosmos(normalize(v*430.+eye-domA.xyz)),beyond*cave);c+=vec3(.16,.62,1.25)*exp(-pow((k-th)/.022,2.))*beyond*step(domK.x,.995);}
        c=mix(c,vec3(.0035,.010,.027),(1.-exp(-min(d,ex)*.0052))*domK.w);
        if(domW.w<160.&&domW.w>0.)c+=vec3(.20,.75,1.35)*exp(-abs(d-ex)*(3.5/(.35+.012*ex)))*(.35+.65*noise(v*14.+S))*(1.-smoothstep(90.,160.,domW.w));}
    if(domB.w>.1){float wob=domB.w*(1.+.07*(noise(v*5.+S*.35)-.5)+.03*(noise(v*17.-S*.6)-.5)),ex=leave(eye,v,vec4(domB.xyz,wob),en);en=max(en,0.);
        if(ex>0.&&d>en){float ch=min(d,ex)-en;vec3 q=eye+v*en;float back=smoothstep(ex-1.,ex+1.,d);vec3 deep=inferno(v);
            c=mix(c,vec3(.034,.0045,.0035)+deep*.25,1.-exp(-ch*.0085));c=mix(c,deep,back*smoothstep(.10,.62,ch/wob)*.97);
            float a=noise(q*.55+vec3(0,S*.6,0))*.65+noise(q*1.7-S*.4)*.35,arc=pow(1.-abs(2.*a-1.),26.),rim=smoothstep(.9,.1,ch/wob);           // where the two laws meet: thin discharges of both colours
            if(en>.01||length(eye-domB.xyz)>wob){c+=mix(vec3(1.5,.16,.05),vec3(1.7,.55,.12),step(.5,noise(q*.21+S*.2)))*arc*(.03+1.15*rim*rim)*step(.01,en);c*=1.-.35*rim*step(.01,en);}}}
    return max(min(c,vec3(36.)),vec3(0));}                                       // one bad sample must not bloom into a white hole
uniform vec4 veil;             // lightning caught in the rain: colour | distance where it starts
vec3 airlight(vec3 v,float d){vec3 s=vec3(0);
    for(int i=0;i<12;i++){if(i==6||lamp[i].w>130.||dot(lampCol[i].rgb,vec3(1))<.01)continue;vec3 q=lamp[i].xyz-eye;float b=dot(q,v),h=sqrt(max(dot(q,q)-b*b,.12));if(h>lamp[i].w)continue;
        float k=smoothstep(lamp[i].w,lamp[i].w*.2,h);s+=min(lampCol[i].rgb,vec3(160.))*(atan((d-b)/h)+atan(b/h))/h*k*k;}
    return s*.00046*min(fogK,1.5);}
vec3 fog(vec3 c,vec3 P){
    float d=length(P-eye);if(veil.w>0.)c=mix(c,veil.rgb*(.75+.5*noise(P*.03)),.88*smoothstep(veil.w,veil.w*3.2,d));vec3 v=(P-eye)/max(d,1e-3);
    float k=1.-exp(-d*.0044*fogK*exp(-max(P.y,0.)*.012));
    vec3 h=hazeCol*(1.+1.3*pow(max(dot(v,moon),0.),14.));
    c=mix(c,h,clamp(k,0.,.95)*(1.-domK.w));if(pass_==2&&domK.w<.99)c+=airlight(v,min(d,90.))*(1.-domK.w);return realms(c,P);}

uniform float cityOn;           // >0: city lights work inside this radius; <0: only outside it
float lightOn(vec3 P,float k){float d=length(P.xz);return cityOn<0.?step(-cityOn*k,d):step(d,cityOn*k);}
