// Bakes the two inner skies once. mode 0: the drowned star sea; mode 1: the forge behind the red altar.
in vec2 st;out vec4 pixel;uniform int mode,cubeFace;uniform mat4 ivp;
float f3(vec3 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*noise(p);p=p*2.03+vec3(1.7,9.2,3.1);a*=.5;}return s;}
vec3 blue(vec3 d){
    vec3 core=normalize(vec3(-.30,.34,-.89));float ca=acos(clamp(dot(d,core),-1.,1.));                 // a mass nobody can see, and light bending around it
    vec3 side=normalize(cross(core,vec3(.2,1.,.1))),up=cross(side,core);float bend=.020/max(ca,.03);d=normalize(d+(d-core)*bend*2.2);
    vec3 c=vec3(0);float T=1.;
    for(int i=0;i<56;i++){float r=1.2+float(i)*.105;vec3 p=d*r;vec3 w=vec3(f3(p*.55),f3(p*.55+7.),f3(p*.55+13.))-.5;float n=f3(p*.9+w*2.6);
        float band=exp(-pow(dot(normalize(d),normalize(vec3(.35,.86,.38)))+.10*(w.x*3.),2.)*7.);
        float den=smoothstep(.50,.80,n+.16*band-.05)*.55;vec3 em=mix(vec3(.010,.050,.19),vec3(.05,.34,.80),smoothstep(.55,.85,n))+vec3(.24,.18,.62)*smoothstep(.56,.74,f3(p*1.3+31.))*.35;
        c+=T*em*den*(.30+1.5*band)*.34;T*=1.-den*.17;}
    float thread=0.;for(int i=0;i<4;i++){float k=float(i);vec3 a=normalize(vec3(sin(k*2.1)*.6,.8,cos(k*1.7)));float q=dot(d,a)+.12*(f3(d*1.6+k*5.)-.5)-.18+.12*k;thread+=exp(-abs(q)*150.)*(.25+.75*f3(d*4.+k))*.55+exp(-abs(q)*22.)*.035;}
    c+=vec3(.07,.36,.95)*thread;c*=1.6;
    vec2 q=vec2(dot(d,side),dot(d,up)*3.4+dot(d,side)*.55);float ring=length(q);c+=(vec3(.75,.95,1.25)*exp(-abs(ring-.215)*70.)+vec3(.12,.42,1.)*exp(-abs(ring-.25)*18.)*.55)*(.35+.65*f3(d*9.))*step(.09,ca);
    c*=smoothstep(.088,.104,ca);c+=vec3(.55,.8,1.3)*exp(-abs(ca-.108)*170.)*.9;
    float l=max(c.r,max(c.g,c.b));c*=mix(.05,.55,smoothstep(.14,1.15,l));                                                  // most of it is darkness; only the band, the threads and the ring carry light
    return c*mix(.45,1.,smoothstep(-.9,.2,d.y));}
vec3 red(vec3 d){
    float up=d.y;vec3 c=vec3(.010,.0012,.0012);float T=1.;
    for(int i=0;i<40;i++){float r=1.+float(i)*.12;vec3 p=d*r*vec3(1.,1.6,1.);vec3 w=vec3(f3(p*.7),f3(p*.7+5.),f3(p*.7+9.))-.5;float n=f3(p*1.15+w*2.2);float den=smoothstep(.44,.78,n)*.5;
        float heat=exp(-max(up+.05,0.)*4.2);c+=T*mix(vec3(.030,.006,.006),vec3(.50,.062,.018),heat*smoothstep(.5,.8,n))*den*.22;T*=1.-den*.20;}
    float a=atan(d.x,-d.z),ridge=.05+.10*pow(f3(vec3(a*3.,1.,2.)),1.4)+.05*f3(vec3(a*14.,4.,2.));c=mix(vec3(.0035,.0012,.0012),c,smoothstep(ridge-.004,ridge+.004,up));          // broken black rock against the glow
    return c;}
void main(){vec3 d;if(cubeFace==1){vec4 a=ivp*vec4(st*2.-1.,1.,1.);d=normalize(a.xyz/a.w-eye);}else{float p=(st.x-.5)*2.*PI,t=st.y*PI;d=vec3(sin(p)*sin(t),cos(t),-cos(p)*sin(t));}
    pixel=vec4(mode==0?blue(d):red(d),1);}
