// The final release as clean energy rather than fire: a white core, a thin spherical shell that swells through the skyline, needles of
// light thrown outwards, a ring racing over the ground, and only a little rock and dust to give it weight. g = seconds since the flash.
in vec2 st;out vec4 pixel;uniform mat4 ivp;uniform sampler2D dep;uniform float g,front_,dith;uniform vec3 boomC;
const vec3 VIO=vec3(.62,.20,1.55),PALE=vec3(1.25,1.02,1.55);
float Rs,Rr,Rd;
float puff(vec3 p){                                                          // separate cushions of dust lifted where the ring touches down
    float r=length(p.xz);vec2 d=p.xz/max(r,1.);float u=(r-Rd)/(46.+.10*Rd);if(abs(u)>1.6)return 0.;
    float gap=smoothstep(.40,.68,noise(vec3(d*4.2,3.)))+.18;vec3 q=vec3(d*Rd*.013,(r-Rd)*.013)+vec3(0,g*.4,p.y*.016);
    float n=0.,a=.5;for(int i=0;i<5;i++){n+=a*noise(q)*1.15;q=q.zxy*2.07+3.7;a*=.5;}
    float h=(34.+.10*Rd)*gap*1.5;return smoothstep(.0,.55,1.-length(vec2(u*.8,(p.y-h*.35)/h))-n*.95)*gap;}
float bolt(vec2 q,float t){                                                   // branching discharge: thin ridges of warped noise that crawl instead of blinking
    q+=1.1*(vec2(noise(vec3(q*1.3,t)),noise(vec3(q*1.3+9.,t)))-.5)+.35*(vec2(noise(vec3(q*4.7,t*1.6)),noise(vec3(q*4.7+5.,t*1.6)))-.5);
    float a=1.-abs(2.*noise(vec3(q,t*.5))-1.),b=1.-abs(2.*noise(vec3(q*2.1+3.,t*.7))-1.);return pow(a,95.)+.40*pow(b,110.)*smoothstep(.55,.9,a);}
void main(){
    if(g<.004)discard;vec4 a=ivp*vec4(st*2.-1.,1,1);vec3 rd=normalize(a.xyz/a.w-eye),ro=eye-boomC;
    {float u=pow(g,1.35);Rs=5.+600.*u/(u+.95);}                               // same curve as film.shell(): a spark between the houses first, the skyline much later
    Rr=max(Rs*1.38,front_*.92);Rd=Rs*1.10;vec3 C=vec3(0,-.06*Rs,0),o=ro-C;
    float z=texture(dep,st).x,far=1e9;vec4 w=ivp*vec4(st*2.-1.,z*2.-1.,1);bool solid=z<.99999;vec3 W=w.xyz/w.w-boomC;if(solid)far=length(W-ro);
    float tc=-dot(o,rd);vec3 q=o+rd*tc;float d=length(q),x=d/Rs,life=exp(-max(g-1.35,0.)*.7),born=smoothstep(0.,.10,g),dome=0.,tf=1e9;vec3 e=vec3(0),body=vec3(0);
    vec3 fw=normalize(-o),ax=normalize(cross(fw,vec3(0,1,0))),ay=cross(ax,fw);vec2 sp=vec2(dot(q,ax),dot(q,ay))/Rs;float open_=step(tc,far);
    // the dome: opaque, white-hot, whatever it reaches is gone; only towers standing in front of it stay, as silhouettes
    if(x<1.){tf=tc-sqrt(1.-x*x)*Rs;vec3 n=(o+rd*tf)/Rs;dome=smoothstep(-3.,3.,far-tf)*smoothstep(1.,.985,x);
        float an=atan(n.z,n.x)+g*1.1+n.y*1.6,sw=noise(vec3(cos(an)*2.2,n.y*7.+1.2*noise(n*3.+g),sin(an)*2.2)),st_=pow(1.-abs(2.*sw-1.),7.),limb=pow(x,5.);        // currents wound round the surface
        body=mix(vec3(2.3,2.0,2.5),vec3(.62,.13,1.25),smoothstep(.45,1.,x)*.92);body*=1.-.42*limb*smoothstep(.35,.75,noise(n*vec3(4.,9.,4.)+vec3(0,-g*1.4,0)));body+=PALE*1.5*st_*limb+PALE*1.6*bolt(n.xy*3.2+n.z,g*2.)*x;
        body=mix(body,vec3(1.0,.35,1.7),.55*smoothstep(.20,.0,n.y)*noise(n*vec3(14.,5.,14.)+g));}
    // its light in the wet air, and the storm it hangs across the sky
    float out_=max(d-Rs,0.);e+=open_*born*(PALE*1.5*exp(-out_/(.016*Rs+1.))+VIO*.50*exp(-out_/(.16*Rs+4.))+VIO*.17*exp(-out_/(1.1*Rs+30.)));
    if(tc<far){float reach=exp(-max(x-1.,0.)*.75)*smoothstep(.98,1.10,x)*smoothstep(.12,.75,g);float an=atan(sp.y,sp.x);vec2 m=vec2(an*1.9+.9*log(x+.2),log(x+.2)*2.3-g*.55);float b=bolt(m,g*1.5+3.);
        e+=(PALE*2.0*b+VIO*.42*pow(1.-abs(2.*noise(vec3(m*.9,g*.6))-1.),5.))*reach;}
    // hoops: level ones slipping outwards at different heights, tilted ones lashed round the dome
    for(int i=0;i<6;i++){float f=float(i),k=i<3?1.:0.;vec3 n=k>.5?vec3(.05*sin(f*2.),1.,.04):normalize(vec3(sin(f*2.4+g*.5)*.75,.8,cos(f*1.7)*.55));float hy=k>.5?(i==0?.30:i==1?.62:.98)*Rs:.12*Rs;
        float r0=Rs*(k>.5?(i==0?1.30:i==1?1.12:.72)+.16*g:1.05+.07*(f-3.)),den=dot(rd,n);if(abs(den)<1e-4)continue;float t=(dot(vec3(0,hy,0)-ro,n))/den;if(t<0.||t>min(tf,far))continue;vec3 P_=ro+rd*t-vec3(0,hy,0);if(P_.y+hy<0.)continue;
        float r=length(P_),an=atan(P_.z,P_.x),wd=(k>.5?.011:.008)*Rs+1.,m=smoothstep(.30,.62,noise(vec3(cos(an)*1.6+f*5.,sin(an)*1.6,g*.9))),u=(r-r0*(1.+.03*(noise(vec3(cos(an)*3.,sin(an)*3.,f+g*2.))-.5)))/wd;
        e+=(PALE*1.9*exp(-u*u)+VIO*.45*exp(-abs(u)*.32))*mix(m,.45+.55*m,k)*smoothstep(.10+.12*f,.45+.12*f,g);}
    // the wave on the ground, and both fronts drawn on whatever they pass over
    float tp=(26.-ro.y)/rd.y;if(tp>0.&&tp<tf){vec3 P_=ro+rd*tp;float r=length(P_.xz),wr=5.+.012*Rr,k=r-Rr;e+=smoothstep(-26.,-2.,far-tp)*exp(-g*.6)*born*(vec3(2.,1.6,2.6)*exp(-k*k/(wr*wr))+VIO*exp(-abs(k)/(wr*4.5)));}
    if(solid){float k=length(W-C)-Rs,r=length(W.xz)-Rr;e+=(PALE*1.6*exp(-max(k,0.)/7.)*step(0.,k+9.)+VIO*1.2*exp(-r*r/320.))*born;}
    e=mix(e,body,dome)*life;
    // torn-up masonry, black against the light
    float rock=0.;vec3 rk=vec3(0);
    for(int i=0;i<46;i++){float f=float(i);vec3 h=vec3(hash(vec2(f,1.)),hash(vec2(f,2.)),hash(vec2(f,3.)));float a0=h.x*6.2831853;vec3 p=C+vec3(cos(a0),0,sin(a0))*Rs*mix(.98,1.22,h.y)+vec3(0,Rs*(.05+.34*h.z*h.z),0);
        vec3 k=p-ro;float t=dot(k,rd);if(t>min(far,tf+2.)||t<0.)continue;vec3 v=rd*t-k;float s=mix(4.,13.,h.y*h.x+.1)*smoothstep(10.,170.,Rs),l=length(v);if(l>s*1.4)continue;
        vec3 n=v/s;float cs=cos(g*(3.*h.y-1.5)+a0),sn=sin(g*(3.*h.y-1.5)+a0);vec3 m=vec3(cs*n.x-sn*n.y,sn*n.x+cs*n.y,n.z)*vec3(1.,1.3,1.);vec3 am=abs(m);float sh=max(max(am.x,am.y),max(am.z,(am.x+am.y+am.z)*.60))+.22*noise(m*3.+f);
        float cv=smoothstep(1.02,.90,sh);if(cv<.01)continue;vec3 nn=normalize(v/s+-rd*sqrt(max(1.-dot(v,v)/(s*s),0.)));float lit=pow(max(dot(nn,normalize(C-p)),0.),1.5);
        vec3 col=vec3(.030,.026,.034)*(.6+.8*noise(m*6.+f))+VIO*lit*.40*life;rk=mix(rk,col,cv);rock=max(rock,cv);}
    e=e*(1.-rock)+rk*rock;
    // dust
    float jit=fract(dith*.61803+52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),T=1.;vec3 c=vec3(0);float top=(34.+.10*Rd)*1.9;
    vec2 sl=(vec2(0.,top)-ro.y)/rd.y;sl=vec2(max(min(sl.x,sl.y),0.),min(max(sl.x,sl.y),3000.));sl.y=min(sl.y,min(far,tf));
    if(sl.y>sl.x&&g>.05){float dt=(sl.y-sl.x)/36.;for(int i=0;i<36&&T>.03;i++){vec3 p=ro+rd*(sl.x+dt*(float(i)+jit));float dn=puff(p)*smoothstep(.05,.3,g);if(dn<.01)continue;
        float s=puff(p+normalize(C-p)*20.),K=1.-exp(-dn*.050*dt);vec3 l=vec3(.05,.055,.09)+MOONLIGHT*.35*exp(-puff(p+moon*18.)*2.)+(VIO*.9+.25)*exp(-s*1.8)*life/(1.+pow(length(C-p)/420.,2.));c+=T*K*vec3(.52,.48,.50)*l;T*=1.-K;}}
    float cover=max(dome*life,rock);pixel=vec4(c+e*mix(.35,1.,T),1.-T*(1.-cover)*(1.-.62*smoothstep(.05,.6,g)*exp(-out_/(3.*Rs))));}
