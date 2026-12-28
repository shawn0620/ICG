// A suspended raindrop: each half of the lens shows one fighter, rendered live into its own texture.
in vec2 q;in vec3 W;out vec4 pixel;uniform sampler2D viewA,viewB;uniform vec3 camR,camU;uniform float wob,squash,single;
void main(){
    vec2 p=q/1.25;p*=vec2(1./(1.+.95*max(squash,-.3)),1./(1.-.72*max(squash,-.3)));float a=atan(p.y,p.x);float R=1.+.030*wob*sin(a*2.+S*9.)+.02*wob*sin(a*3.-S*7.);p/=R;
    float r2=dot(p,p);if(r2>1.)discard;float z=sqrt(1.-r2);vec3 f=cross(camR,camU),n=camR*p.x+camU*p.y+f*z,V=normalize(eye-W);
    float bend=.62+.55*r2;vec2 l=p*bend;                                       // strong barrel distortion near the rim
    vec2 ua=vec2((l.x+.50)*1.05+.5,l.y*.62+.5),ub=vec2((l.x-.50)*1.05+.5,l.y*.62+.5);
    vec3 ca=texture(viewA,clamp(ua,.01,.99)).rgb,cb=texture(viewB,clamp(ub,.01,.99)).rgb;
    vec3 c=mix(ca,cb,smoothstep(-.035,.035,p.x+.03*sin(p.y*6.)))*1.25;if(single>.5){vec2 u=vec2(l.x*.95+.5,.5-l.y*.95);c=vec3(texture(viewA,clamp(u*1.012-.006,.01,.99)).r,texture(viewA,clamp(u,.01,.99)).g,texture(viewA,clamp(u*.988+.006,.01,.99)).b)*1.25;}
    float fr=.03+.97*pow(1.-z,4.);c=mix(c,envSpec(reflect(-V,n),.02)*1.6,fr);
    c+=vec3(1.7)*smoothstep(.10,.03,length(p-vec2(-.42,.56)))+vec3(.5)*smoothstep(.06,.02,length(p-vec2(.50,-.56)));
    c+=vec3(.55,.8,1.2)*pow(r2,9.)*.9;c*=1.-.55*smoothstep(.80,.97,r2)*(1.-smoothstep(.97,1.,r2));
    float al=smoothstep(1.,.965,r2);pixel=vec4(c*al,al);}
