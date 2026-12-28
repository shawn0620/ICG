// Texture splatting on the basin: forest, scree, rock and snow by height, slope and water flow.
in vec3 P;in vec4 T;layout(location=0) out vec4 pixel;
uniform sampler2D heights;uniform float span;
void main(){
    if(length(P.xz)<330.)discard;
    vec2 uv=P.xz/span+.5;float e=1./512.;
    float hx=texture(heights,uv+vec2(e,0)).r-texture(heights,uv-vec2(e,0)).r;
    float hz=texture(heights,uv+vec2(0,e)).r-texture(heights,uv-vec2(0,e)).r;
    vec3 N=normalize(vec3(-hx,2.*span*e,-hz));
    float detail=fbm(P.xz*.02);
    float slope=1.-N.y;
    vec4 w=vec4(1.-smoothstep(.05,.24,slope+.1*detail),              // forest
                T.b*1.3,                                             // sediment fans
                smoothstep(.07,.28,slope),                           // rock
                smoothstep(300.,430.,P.y+130.*detail)*(1.-smoothstep(.26,.46,slope)));
    w.x*=1.-w.w;w+=.001;
    w=pow(w*(.6+.8*vec4(noise(P.xz*.05),noise(P.xz*.11),noise(P.xz*.07),1.)),vec4(2.));w/=dot(w,vec4(1));
    vec3 a=w.x*vec3(.022,.034,.026)+w.y*vec3(.12,.11,.09)+w.z*vec3(.10,.105,.12)*(.6+.8*detail)+w.w*vec3(.72,.78,.88);
    a*=1.-.45*T.g;
    float back=max(dot(N,moon),0.);
    vec3 c=a*(MOONLIGHT*.42*back+irradiance(N)*1.6);
    for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float d2=dot(L,L),w=clamp(1.-d2/(lamp[i].w*lamp[i].w),0.,1.);c+=a*lampCol[i].rgb*w*w*max(dot(N,L)/sqrt(d2)+.2,0.)*.3/(d2+1.);}
    // tiny lights of villages on the lower slopes
    vec2 g=floor(P.xz/26.);c+=vec3(1.,.62,.28)*step(.975,hash(g))*step(length(fract(P.xz/26.)-.5),.13)*(1.-smoothstep(60.,220.,P.y))*1.4*lightOn(P,1.);
    float d=length(P-eye);
    pixel=vec4(realms(mix(c,hazeCol*1.25,1.-exp(-d*.00017)),P),1);}
