in vec3 P,N,D;flat in float loose;layout(location=0) out vec4 pixel;uniform float cracked;uniform vec4 dome;
void main(){
    if(pass_==0){pixel=vec4(1);return;}if(P.y<.004||pass_==1&&dot(P,mplane.xyz)<mplane.w)discard;
    vec3 V=normalize(eye-P),n=normalize(N);bool inside=length(eye-dome.xyz)<dome.w&&loose<.5;if(dot(n,V)<0.)n=-n;
    float f=.05+.95*pow(1.-max(dot(n,V),0.),4.);
    vec2 s=vec2(atan(D.x,D.z)*3.2,D.y*4.2);float id,c=crack(s*1.1,id),c2=crack(s*3.1+4.,id);
    float reach=smoothstep(0.,.30,cracked*1.35-noise(D*2.3)*.9);                       // fractures spread from several impacts
    float ln=max(smoothstep(.045,.008,c)*reach,smoothstep(.05,.01,c2)*smoothstep(.45,1.,cracked)*reach);
    n=normalize(n+.25*reach*(vec3(hash(id*3.),hash(id*7.),hash(id*11.))-.5));
    if(inside||loose>.5){vec3 v=-V;                                              // from within: the painted sky itself, failing
        float lit=smoothstep(.030,.004,c)*reach+smoothstep(.04,.01,c2)*reach*.45*smoothstep(.45,1.,cracked);vec3 sc=cosmos(normalize(v*430.+eye-dome.xyz+n*loose*60.))*mix(1.,1.25,loose);
        sc=mix(sc,envSpec(reflect(v,n),.05)*1.6,loose*(.06+.94*pow(1.-max(dot(n,V),0.),4.)));sc+=vec3(.40,.66,1.0)*lit*(.30+.35*cracked)*(1.-.80*loose);pixel=vec4(loose>.5?fog(sc,P):realms(sc,P),1);return;}
    vec3 col=vec3(.0015,.002,.004)+envSpec(reflect(-V,n),.05)*f*.55;
    col+=vec3(.10,.55,.95)*pow(1.-max(dot(n,V),0.),7.)*.55*(1.-loose);                   // thin blue rim so the volume reads
    for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float q=dot(L,L);vec3 H=normalize(V+L/sqrt(q));col+=lampCol[i].rgb*pow(max(dot(n,H),0.),70.)*.9/(q+1.);}
    col+=cosmos(refract(-V,n,.8))*ln*2.+vec3(.55,1.2,2.)*ln*(.25+.8*cracked);
    pixel=vec4(fog(col,P),1);}
