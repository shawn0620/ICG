in vec2 uv; out vec4 o; uniform sampler2D img,b0,b1,b2,b3,b4,b5; uniform vec2 srcTexel; uniform float ratio,exposure,bloomK,contrast,saturation,vignette,grain,fade,chroma,frameN,impact; uniform vec3 shadowTint,lightTint,flash; uniform vec2 warpC; uniform float radial;
vec3 grab(vec2 p){vec3 s=vec3(0);float w=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 d=vec2(x,y)*ratio*.5;float k=exp(-dot(d,d)*1.1);s+=textureLod(img,p+d*srcTexel,0.).rgb*k;w+=k;}return s/w;}
// Hable-style fit of the ACES reference curve (S. Hill)
vec3 aces(vec3 v){const mat3 A=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777),B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);v=A*v;v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081);return clamp(B*v,0.,1.);}
void main(){vec2 p=uv,q=p-.5;vec3 c;
    if(radial>.001){c=vec3(0);for(int i=0;i<10;i++){float k=(float(i)+hash2(gl_FragCoord.xy+frameN))/10.;c+=grab(warpC+(p-warpC)*(1.-radial*k*.22));}c/=10.;}
    else{vec2 e=q*dot(q,q)*chroma;c=vec3(grab(p+e).r,grab(p).g,grab(p-e).b);}
    c*=exposure;vec3 b=textureLod(b0,p,0.).rgb*.30+textureLod(b1,p,0.).rgb*.25+textureLod(b2,p,0.).rgb*.20+textureLod(b3,p,0.).rgb*.13+textureLod(b4,p,0.).rgb*.08+textureLod(b5,p,0.).rgb*.04;c+=b*bloomK;c+=flash;
    c*=1.-vignette*smoothstep(.15,.95,dot(q*vec2(1.25,1.),q*vec2(1.25,1.))*2.2);
    float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,saturation);c*=mix(shadowTint,lightTint,smoothstep(.02,.7,l));c=max(c,0.);
    c=aces(c*1.05);c=mix(c,c*c*(3.-2.*c),contrast);
    if(impact>.5){float m=dot(c,vec3(.4,.4,.2));vec2 d=(p-warpC)*vec2(1.78,1.);float a=atan(d.y,d.x);float ray=step(.55,hash1(floor(a*38.)+frameN)*smoothstep(.10,.55,length(d)));float k=smoothstep(.16,.26,m);if(impact>1.5)k=1.-k;c=vec3(mix(k,1.-k,ray*.75));c=mix(c,c*(impact>1.5?vec3(1.,.86,.90):vec3(.88,.95,1.)),.6);}
    c=pow(max(c,0.),vec3(1./2.2));
    float g=(hash2(gl_FragCoord.xy+vec2(frameN*17.3,frameN*7.7))+hash2(gl_FragCoord.yx+vec2(frameN*3.1,frameN*11.9))-1.);c+=g*grain*(1.-.6*l);c*=fade;o=vec4(c,1);}
