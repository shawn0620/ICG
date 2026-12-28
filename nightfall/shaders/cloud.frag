// Volumetric deck: depth-tested slices, each with its own density, self-shadowing towards the moon, and light from below.
in vec3 P;out vec4 pixel;uniform float cloudT,bolt;uniform vec3 boltAt;uniform vec4 deck,clearing;   // base, top, coverage, opacity | xz radius strength
float dens(vec3 p){float h=(p.y-deck.x)/(deck.y-deck.x);vec2 q=p.xz*.00135+vec2(cloudT*.012,h*.35);
    float n=noise(vec3(q*1.1,h*.9+3.))*.52+noise(vec3(q*3.1+7.,h*2.1+cloudT*.03))*.28+noise(vec3(q*8.3,h*4.+cloudT*.05))*.14+noise(vec3(q*21.,h*7.))*.06;
    float d=(n-(1.-deck.z)-.34*abs(h-.35)*(h>.35?1.:1.5))*3.4;
    float r=length(p.xz-clearing.xy)+clearing.z*.55*(noise(vec3(p.xz*.0045,h*1.5))-.5)+clearing.z*.16*(noise(vec3(p.xz*.017,h*3.))-.5);if(clearing.w>0.)d+=clearing.w*(.9*exp(-pow((r-clearing.z*1.12)/(clearing.z*.10+30.),2.))-3.*smoothstep(clearing.z*1.05,clearing.z*.86,r));
    return clamp(d,0.,1.);}
void main(){
    float dist=length(P-eye);float d=dens(P);if(d<.004)discard;
    float sh=dens(P+moon*70.)+dens(P+moon*170.)*.8+dens(P+vec3(0,45,0))*.5;vec3 v=(P-eye)/max(dist,1.);
    float mu=max(dot(v,moon),0.),h=clamp((P.y-deck.x)/(deck.y-deck.x),0.,1.);
    vec3 c=vec3(.016,.022,.040)+vec3(.060,.040,.045)*(1.-h)*(1.-h)+MOONLIGHT*exp(-sh*1.7)*(.030+.10*h+.55*pow(mu,10.));
    c+=vec3(1.6,1.9,3.)*bolt*exp(-length(P-boltAt)*.0021)*(.35+.65*exp(-sh));
    for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float d2=dot(L,L),w=clamp(1.-d2/(lamp[i].w*lamp[i].w),0.,1.);c+=lampCol[i].rgb*w*w*.05/(d2*(.35+.65*(1.-h))+900.);}
    float a=1.-exp(-d*deck.w);a*=smoothstep(0.,40.,dist)*.75+.25*smoothstep(0.,6.,dist);
    c=mix(c,hazeCol*(1.2+3.*pow(mu,10.)),1.-exp(-dist*.00016));a*=smoothstep(8800.,5500.,dist);
    pixel=vec4(c*a,a);}
