// Inside A's realm: no ground, no city, only points and ribbons of light running away without end.
in vec2 st;layout(location=0) out vec4 pixel;uniform mat4 ivp;uniform vec3 axis_;
void main(){vec4 a=ivp*vec4(st*2.-1.,1.,1.);vec3 d=normalize(a.xyz/a.w-eye);
    vec3 r=normalize(cross(axis_,vec3(0,1,0))),u=cross(r,axis_);float z=dot(d,axis_);vec2 q=vec2(dot(d,r),dot(d,u));
    float rad=length(q),ang=atan(q.y,q.x);vec3 c=vec3(.0008,.0012,.003);
    float depth=1./max(rad,.012);                                            // position along an endless tunnel
    for(int i=0;i<4;i++){float k=float(i);vec2 g=vec2(ang*(9.+k*7.)/PI,depth*(.55+.35*k)*(z>0.?1.:-1.)+S*(1.1+.7*k)*(z>0.?1.:-1.)+k*17.);
        vec2 id=floor(g),f=fract(g)-.5;float h=hash(id+k*3.1);vec2 o=(vec2(hash(id+5.),hash(id+9.))-.5)*.6;
        vec2 e=(f-o)*vec2(PI*rad/(9.+k*7.),rad*rad/(.55+.35*k))/max(rad,.03);
        float s=exp(-dot(e,e)*(26000.-2500.*k)/(1.+3.*rad));
        c+=mix(vec3(.55,.80,1.3),vec3(1.,.92,.85),hash(id+2.))*s*step(.80,h)*(.5+3.*pow(hash(id+8.),4.))*1.5*smoothstep(.02,.16,rad);}
    for(int i=0;i<4;i++){float k=float(i),w=ang*(2.+k)+k*1.9+.9*log(rad+.04)*(k-1.2)+S*.10*(k-1.5);   // slow ribbons bending into the distance
        float b=pow(.5+.5*sin(w),60.+25.*k);c+=mix(vec3(.10,.35,.85),vec3(.45,.65,1.1),k*.3)*b*.34*smoothstep(.03,.35,rad)*smoothstep(1.3,.5,rad)*(.55+.45*noise(vec2(depth*2.+S*3.,k*7.)));}
    if(z>0.)c+=vec3(.5,.75,1.2)*(exp(-rad*rad*1500.)*2.2+exp(-rad*16.)*.10);     // the far point everything runs to
    for(int i=0;i<3;i++){vec3 g=d*(90.+70.*float(i)),id=floor(g);float h=hash(id+float(i)*7.);vec3 o=fract(g)-.5;c+=mix(vec3(.6,.8,1.3),vec3(1.2,.85,.7),hash(id+2.))*step(.965,h)*exp(-dot(o,o)*34.)*(.4+2.2*pow(hash(id+4.),6.));}   // fixed stars
    vec3 nq=d*2.1+vec3(0,S*.03,0);float nb=noise(nq*1.3)*.5+noise(nq*3.1)*.3+noise(nq*7.3)*.2;c+=mix(vec3(.02,.05,.16),vec3(.14,.03,.20),noise(d*1.7+4.))*smoothstep(.48,.85,nb)*.55;pixel=vec4(c,1);gl_FragDepth=1.;}
