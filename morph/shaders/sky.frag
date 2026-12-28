// Equirect sky, painted again whenever the light changes: gradient, layered cloud lit from below by the town and through gaps by the sun
in vec2 uv; out vec4 o; uniform vec3 zenith,horizon,cloudLit,cloudDark,glow; uniform vec4 sunD; uniform vec3 sunCol; uniform float cover,S; 
void main(){float a=(uv.x-.5)*2.*PI,t=(1.-uv.y)*PI;t=uv.y*PI;vec3 d=vec3(cos(a)*sin(t),cos(t),sin(a)*sin(t));float h=max(d.y,0.);
    vec3 c=mix(horizon,zenith,pow(h,.55));float s=max(dot(d,sunD.xyz),0.);c+=sunCol*(pow(s,6.)*.10+pow(s,60.)*.55);
    vec2 p=d.xz/(h+.16);vec3 q=vec3(p*.055+vec2(S*.0009,0),.31);vec3 w=textureLod(noiseTex,q*.7,0.).rga-.5;
    float n=textureLod(noiseTex,q+w*.06,0.).b*.55+textureLod(noiseTex,q*2.9+w*.1,0.).b*.28+textureLod(noiseTex,q*8.3,0.).b*.17;float k=smoothstep(1.-cover-.10,1.-cover+.22,n);
    float n2=textureLod(noiseTex,q+w*.06+vec3(sunD.xz*.02,0.),0.).b*.55+textureLod(noiseTex,q*2.9+w*.1+vec3(sunD.xz*.03,0.),0.).b*.28+.1;float lit=clamp(.5+(n-n2)*4.5,0.,1.);
    vec3 cl=mix(cloudDark,cloudLit,lit*(1.-.45*k))+sunCol*pow(s,9.)*(1.-k*.7)*.85;c=mix(c,cl,k*smoothstep(-.02,.10,d.y));c+=glow*exp(-max(d.y,0.)*7.);if(d.y<0.)c=mix(c,horizon*.25,smoothstep(0.,-.08,d.y));o=vec4(max(c,0.),1);}
