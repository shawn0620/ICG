in vec2 uv;in vec3 W;flat in vec4 C;flat in int kind;flat in float seed;flat in float size;out vec4 pixel;
void main(){
    if(pass_==1&&dot(W,mplane.xyz)<mplane.w+.004)discard;
    float r=length(uv);
    if(kind==3){vec3 n=normalize(cross(dFdx(W),dFdy(W))),V=normalize(eye-W);if(dot(n,V)<0.)n=-n;
        vec3 c=C.rgb*(irradiance(n)*1.8+MOONLIGHT*.16*(max(dot(n,moon),0.)+.5*max(-dot(n,moon),0.)));
        pixel=vec4(fog(c,W),1.);return;}
    if(kind==4){float w=1.-uv.y*uv.y,x=abs(uv.x)/max(w,.01);if(x>1.)discard;float core=smoothstep(.42,.05,x);pixel=vec4(C.rgb*C.a*core,C.a*.85*smoothstep(1.,.6,x));return;}
    if(r>1.)discard;
    if(kind==5){float z=sqrt(1.-r*r);vec3 e=normalize(eye-W),x=normalize(dFdx(W)),y=normalize(cross(e,x)),n=normalize(x*uv.x+y*uv.y+e*z);float F=.04+.96*pow(1.-z,4.);vec3 T=refract(-e,n,.78);
        vec3 c=envSpec(T,.1)*exp(-(1.-C.rgb)*z*2.6)*.8+C.rgb*(irradiance(n)*2.+.02)+C.rgb*C.rgb*pow(1.-z,1.5)*.5+envSpec(reflect(-e,n),.05)*F;for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-W;float d2=dot(L,L);vec3 H=normalize(e+L/sqrt(d2));c+=lampCol[i].rgb*(pow(max(dot(n,H),0.),90.)*.7+C.rgb*.05)/(d2+1.);}
        float a=smoothstep(1.,.9,r);pixel=vec4(fog(c,W)*a,a);return;}
    if(kind==0){float a=exp(-5.*r*r)*(1.-r);pixel=vec4(C.rgb*C.a*a,0.);return;}
    if(kind==1){float a=exp(-6.*uv.x*uv.x)*(1.-uv.y*uv.y);pixel=vec4(C.rgb*C.a*a,0.);return;}
    float n=fbm(uv*1.7+seed*37.)*1.25;                                    // dust puff, lit from behind by the moon
    float a=C.a*smoothstep(1.,.15,r+.55*(n-.5))*smoothstep(0.,.55*size+.05,W.y);
    vec3 v=normalize(W-eye);
    vec3 l=irradiance(vec3(0,1,0))*2.+MOONLIGHT*(.05+.42*pow(max(dot(v,moon),0.),5.))*(.4+.6*n);
    for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-W;float d2=dot(L,L);float w=clamp(1.-d2/(lamp[i].w*lamp[i].w),0.,1.);l+=lampCol[i].rgb*w*w*.075/(d2+1.);}
    pixel=vec4(fog(C.rgb*l,W)*a,a);}
