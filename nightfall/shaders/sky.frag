// Rayleigh + Mie single scattering of moonlight, baked once into an equirect map.
in vec2 st;out vec4 pixel;
const float Rg=6360e3,Rt=6420e3;
const vec3 bR=vec3(5.8e-6,13.5e-6,33.1e-6);const float bM=9e-6;
float exitDist(vec3 o,vec3 d,float R){float b=dot(o,d),c=dot(o,o)-R*R,h=b*b-c;return h<0.?-1.:-b+sqrt(h);}
void main(){
    float phi=(st.x-.5)*2.*PI,th=st.y*PI;
    vec3 d=vec3(sin(phi)*sin(th),cos(th),-cos(phi)*sin(th));
    vec3 v=normalize(vec3(d.x,max(d.y,.003),d.z)),o=vec3(0,Rg+60.,0);
    float len=exitDist(o,v,Rt),ds=len/28.,odR=0.,odM=0.;
    vec3 sR=vec3(0),sM=vec3(0);
    for(int i=0;i<28;i++){
        vec3 p=o+v*(float(i)+.5)*ds;float h=length(p)-Rg;
        float hr=exp(-h/8000.)*ds,hm=exp(-h/1200.)*ds;odR+=hr;odM+=hm;
        float l=exitDist(p,moon,Rt)/8.,lr=0.,lm=0.;
        for(int j=0;j<8;j++){float hh=length(p+moon*(float(j)+.5)*l)-Rg;lr+=exp(-hh/8000.)*l;lm+=exp(-hh/1200.)*l;}
        vec3 att=exp(-(bR*(odR+lr)+bM*1.1*(odM+lm)));
        sR+=att*hr;sM+=att*hm;}
    float mu=dot(v,moon),g=.80;
    float pR=3./(16.*PI)*(1.+mu*mu);
    float pM=3./(8.*PI)*((1.-g*g)*(1.+mu*mu))/((2.+g*g)*pow(1.+g*g-2.*g*mu,1.5));
    vec3 c=.85*(sR*bR*pR+sM*bM*pM*.55);
    c=mix(c,c*vec3(.55,.85,1.25),.6);
    // broken cloud deck lit from behind by the moon and from below by the city
    vec2 q=v.xz/(v.y+.16)*1.1;float n=fbm(q*1.3+4.)*.65+fbm(q*3.7)*.35;
    float cl=smoothstep(.46,.78,n)*smoothstep(.0,.16,d.y);
    float edge=smoothstep(.46,.60,n)*(1.-smoothstep(.60,.80,n));
    vec3 cc=vec3(.010,.014,.024)+vec3(.05,.036,.034)*exp(-v.y*5.)+vec3(.55,.68,.9)*(edge*.55+.06)*pow(max(mu,0.),14.);
    float star=step(.9985,hash(floor(d*260.)))*hash(floor(d*260.)+5.)*smoothstep(.1,.5,d.y);
    c+=vec3(.5,.6,.8)*star*.5;
    float disc=smoothstep(.99968,.99976,dot(d,moon));
    c+=vec3(1.,.96,.88)*(disc*6.*(.72+.4*fbm(d.xy*130.))+.38*exp(-(1.-mu)*1500.)+.045*exp(-(1.-mu)*90.));
    c=mix(c,cc,cl*.82);
    c+=vec3(.055,.034,.03)*exp(-abs(d.y)*9.);                  // sodium glow over the skyline
    if(d.y<0.)c*=exp(d.y*8.);
    pixel=vec4(c,1);}
