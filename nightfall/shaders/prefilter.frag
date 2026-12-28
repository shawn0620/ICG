// Builds one row of the IBL atlas from six captured faces (GGX lobe or cosine lobe).
in vec2 st;out vec4 pixel;
uniform sampler2D face0,face1,face2,face3,face4,face5;
uniform float roughness;uniform int diffuse;
vec3 look(vec3 d,float lod){
    vec3 a=abs(d);
    if(a.x>=a.y&&a.x>=a.z){vec2 u=vec2(d.x>0.?d.z:-d.z,d.y)/a.x*.5+.5;return d.x>0.?textureLod(face0,u,lod).rgb:textureLod(face1,u,lod).rgb;}
    if(a.y>=a.z){vec2 u=vec2(d.x,d.y>0.?d.z:-d.z)/a.y*.5+.5;return d.y>0.?textureLod(face2,u,lod).rgb:textureLod(face3,u,lod).rgb;}
    vec2 u=vec2(d.z>0.?-d.x:d.x,d.y)/a.z*.5+.5;return d.z>0.?textureLod(face4,u,lod).rgb:textureLod(face5,u,lod).rgb;}
float vdc(uint b){b=(b<<16u)|(b>>16u);b=((b&0x55555555u)<<1u)|((b&0xAAAAAAAAu)>>1u);b=((b&0x33333333u)<<2u)|((b&0xCCCCCCCCu)>>2u);
    b=((b&0x0F0F0F0Fu)<<4u)|((b&0xF0F0F0F0u)>>4u);b=((b&0x00FF00FFu)<<8u)|((b&0xFF00FF00u)>>8u);return float(b)*2.3283064365386963e-10;}
void main(){
    float phi=(st.x-.5)*2.*PI,th=st.y*PI;
    vec3 N=vec3(sin(phi)*sin(th),cos(th),-cos(phi)*sin(th));
    vec3 T=normalize(cross(abs(N.y)<.9?vec3(0,1,0):vec3(1,0,0),N)),B=cross(N,T);
    vec3 s=vec3(0);float w=0.;const int M=256;float a=roughness*roughness;
    for(int i=0;i<M;i++){
        vec2 x=vec2((float(i)+.5)/float(M),vdc(uint(i)));float ph=2.*PI*x.x,ct;
        if(diffuse==1)ct=sqrt(1.-x.y);else ct=sqrt((1.-x.y)/(1.+(a*a-1.)*x.y));
        float si=sqrt(max(1.-ct*ct,0.));vec3 H=normalize(T*cos(ph)*si+B*sin(ph)*si+N*ct);
        vec3 L=diffuse==1?H:reflect(-N,H);float nl=dot(N,L);
        if(nl>0.){float k=diffuse==1?1.:nl;s+=min(look(L,diffuse==1?4.:roughness*5.),vec3(14.))*k;w+=k;}}
    pixel=vec4(s/w,1);}
