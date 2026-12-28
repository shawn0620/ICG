in vec3 P,N,K;flat in vec4 paint;flat in float info_;
layout(location=0) out vec4 pixel;uniform int glassPass;
void main(){
    int kind=int(info_/1000.+.0005);float age_=info_-float(kind)*1000.,rough=.8;
    if(pass_==0){if(kind==0)discard;pixel=vec4(1);return;}
    if((kind==0)!=(glassPass==1))discard;
    if(pass_==1&&dot(P,mplane.xyz)<mplane.w+.004)discard;
    vec3 V=normalize(eye-P),n=normalize(N);if(dot(n,V)<0.)n=-n;
    if(kind==0){float f=.06+.94*pow(1.-max(dot(n,V),0.),4.);
        vec3 c=envSpec(reflect(-V,n),.04)*f*1.6+vec3(.012,.022,.026);
        vec3 H=normalize(V+moon);c+=MOONLIGHT*pow(max(dot(n,H),0.),220.)*3.*meshShadow(P,n);
        for(int i=0;i<12;i++){vec3 l=lamp[i].xyz-P;float d2=dot(l,l);H=normalize(V+l/sqrt(d2));c+=lampCol[i].rgb*pow(max(dot(n,H),0.),90.)*1.8/(d2+1.);}
        pixel=vec4(fog(c,P),clamp(.13+f,0.,1.));return;}
    vec3 a=paint.rgb*(.55+.8*noise(P*23.));float low=1.;
    if(kind==1){vec3 f=normalize(cross(dFdx(P),dFdy(P)));if(dot(f,V)<0.)f=-f;n=normalize(f+.45*n);a=paint.rgb*1.25;fracture(K,0.,max(length(dFdx(P)),length(dFdy(P))),a,n,rough);low=.50+.50*clamp(f.y*.6+.6,0.,1.);}
    vec3 em=vec3(0);     // aggregate shows on every broken face
    if(kind==3){em=vec3(7.,1.9,.25)*exp(-age_*3.4)*(.4+noise(P*30.));a*=.6;}
    if(kind==1)em=(paint.a<0.?-vec3(2.2,.3,4.2):vec3(4.,.9,.1))*paint.a*exp(-age_*3.2)*smoothstep(.50,.95,noise(P*9.));
    vec3 c=shade(P,n,V,a,rough,vec3(.04),mix(.42,1.,smoothstep(0.,.35,P.y))*low,meshShadow(P,n),0.)+em;
    pixel=vec4(fog(c,P),1);}
