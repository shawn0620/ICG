in vec2 st;layout(location=0) out vec4 pixel;uniform mat4 ivp;uniform sampler2D skyMap;uniform vec3 discDir;uniform float bigMoon,skyCrack,bolt;uniform vec3 crackAt,skyTint;
void main(){vec4 a=ivp*vec4(st*2.-1.,1.,1.);vec3 d=normalize(a.xyz/a.w-eye);
    vec2 uv=vec2(atan(d.x,-d.z)/(2.*PI)+.5,acos(clamp(d.y,-1.,1.))/PI);
    vec3 c=textureLod(skyMap,uv,0.).rgb;
    if(bigMoon>.001){vec3 r=normalize(cross(discDir,vec3(0,1,0))),u=cross(r,discDir);vec2 q=vec2(dot(d,r),dot(d,u))/bigMoon;float R=length(q);
        if(dot(d,discDir)>0.){float m=smoothstep(1.,.985,R);float mare=fbm(q*2.3+4.)*.7+fbm(q*6.)*.3,cr=0.;for(int i=0;i<9;i++){vec2 o=(vec2(hash(float(i)+.5),hash(float(i)+8.5))-.5)*1.5;float k=.05+.13*hash(float(i)+3.);float e=length(q-o)/k;cr+=.16*exp(-pow((e-1.)*4.,2.))-.10*smoothstep(1.,.7,e);}
            vec3 mc=vec3(1.,.97,.90)*(1.15*(1.-.62*smoothstep(.42,.62,mare))+cr)*sqrt(max(1.-R*R*.55,0.));
            c=mix(c,mc,m)+vec3(.30,.42,.70)*exp(-max(R-1.,0.)*2.2)*.55*(1.-m);}}
    if(skyCrack>0.){vec3 r=normalize(cross(crackAt,vec3(0,1,0))),u=cross(r,crackAt);vec2 q=vec2(dot(d,r),dot(d,u))/max(dot(d,crackAt),.05);float id,R=length(q);   // the sky fails like a pane of glass
        float e=crack(vec2(atan(q.y,q.x)*2.1,log(R+.05)*2.6),id),e2=crack(q*7.,id),on=smoothstep(skyCrack,skyCrack*.72,R)*step(0.,dot(d,crackAt));
        c=mix(c,vec3(.10,.004,.006)*(.4+1.3*id),on*.85);c+=vec3(4.,.35,.22)*on*(smoothstep(.05,.0,e)+.5*smoothstep(.03,.0,e2));}
    c+=vec3(.20,.24,.42)*bolt+skyTint*(.35+.65*exp(-abs(d.y)*3.));
    pixel=vec4(realms(c,eye+d*9000.),1);gl_FragDepth=1.;}
