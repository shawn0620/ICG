"""Scene-linear glow selection and a cut-specific film pass, GLSL 3.30."""
EXTRACT="""#version 330
uniform sampler2D scene;
in vec2 st;
out vec4 glow;
void main(){
    // Four taps before any blur. Mesh emission is in the resolved alpha plane.
    vec2 stepPx=.5/vec2(textureSize(scene,0));
    vec3 total=vec3(0.);
    for(int j=0;j<4;j++){
        vec2 d=vec2(j%2,j/2)*2.-1.;
        vec4 v=textureLod(scene,st+d*stepPx,0.);
        float hi=max(max(v.r,v.b),v.g);
        float lo=min(min(v.r,v.b),v.g);
        float chroma=smoothstep(.23,.63,hi-lo);
        float energy=max(smoothstep(1.13,1.91,hi)*chroma, v.a*smoothstep(.67,1.28,hi));
        total+=min(v.rgb,vec3(2.4))*energy;
    }
    glow=vec4(total*.25,1.);
}"""

POST="""#version 330
uniform sampler2D img,dep,sunDepth,otherView,bloom;
uniform vec3 shutter;
uniform int handoff;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time,beat,play;
uniform bool twoBeat;
in vec2 st;
out vec4 outp;
float rng(vec2 p){return fract(sin(dot(p,vec2(33.73,83.52)))*14751.222);}
float lum(vec3 v){return dot(v,vec3(.232,.681,.087));}
float windowf(float a,float b,float t){return step(a,t)*(1.-step(b,t));}
vec3 knee(vec3 c){
    vec3 e=max(c-.728,vec3(0.));
    return min(c,.728)+e/(1.+e*2.97);
}
void main(){
    float frame=floor((play-.1)*1111.11111+.5);
    float k=frame*.5;
    float hit[13]=float[](24.,146.,217.,326.,459.,480.,501.,616.,800.,847.,932.,1080.,1162.);
    float rush=0.;
    for(int i=0;i<13;i++){
        float x=k-hit[i];
        rush=max(rush,exp(-x*x*(x<0.?1.64:.216)));
    }
    vec2 anchor=vec2(.5);
    if(k>=140.&&k<157.)anchor=vec2(.465,.538);
    if(k>=610.&&k<626.)anchor=vec2(.462,.51);
    vec2 q=st-anchor;
    vec2 uv=st-.044*q*rush;
    vec2 texel=1./vec2(textureSize(dep,0));
    float z=texture(dep,uv).x;
    float d=.07/max(.00035,1.-z*.999);
    float b=clamp((abs(1.-focal/d)*aperture-.59)*.77,0.,2.8);
    vec3 c=textureLod(img,uv,b).rgb;
    float power=rush*smoothstep(.227,.66,length(q));
    if(power>.012){
        vec3 smear=vec3(0.);
        for(int j=1;j<6;j++)smear+=textureLod(img,uv-q*.016*float(j)*power,1.13).rgb;
        c=mix(c,.2*smear,power*.56);
    }
    vec3 aura=textureLod(bloom,uv,1.87).rgb*.34+textureLod(bloom,uv,3.4).rgb*.37+textureLod(bloom,uv,4.7).rgb*.29;
    vec2 px=texel*1.15;
    float mx=max(max(texture(dep,uv+vec2(px.x,0)).x,texture(dep,uv-vec2(px.x,0)).x),
                 max(texture(dep,uv+vec2(0,px.y)).x,texture(dep,uv-vec2(0,px.y)).x));
    float ink=smoothstep(.00054,.0043,(mx-z)*d)*(1.-smoothstep(.18,1.85,b));
    float l=lum(c);
    vec3 tint=vec3(1.018,1.,.977);
    if(k<25.||k>=972.)tint=vec3(.981,.991,1.042);
    if(k>=286.&&k<504.)tint=vec3(1.037,.978,1.022);
    if(k>=1200.)tint=vec3(1.113,.988,.868);
    float y=lum(c);
    vec3 cool=vec3(.008,.013,.034)*(1.-smoothstep(.08,.48,y));
    c=(mix(vec3(y),c,1.067)*tint-.322)*1.064+.307+cool;
    c*=1.-.51*ink*(1.-smoothstep(10.,35.,d));
    c=knee(max(c,vec3(0.))+(.51-.314*smoothstep(.48,1.16,lum(aura)))*aura);
    float f=min(.77,max(flash,0.));
    float hold=windowf(610.,626.,k)+windowf(795.,807.,k);
    float hot=clamp(.105+lum(aura)*.88+exp(-dot(q,q)*12.)*.38,.0,.89);
    c+=f*(1.-.67*hold)*hot*(vec3(1.02,.974,1.084)-c);
    // Pigmented hit cuts. Keep the attacking arm, impact and silhouette legible.
    float black=windowf(1231.,1237.,frame);
    float violet=windowf(48.,51.,frame)+windowf(292.,295.,frame);
    float blue=windowf(1600.,1602.,frame)+windowf(1864.,1867.,frame);
    if(black+violet+blue>.5){
        vec3 hue=black>.5?vec3(1.,.018,.077):blue>.5?vec3(.049,.78,1.):vec3(.72,.18,1.);
        float emit=black>.5?c.r-max(c.g,c.b):blue>.5?c.b-c.r:c.b-c.g;
        float selectHue=smoothstep(black>.5?.235:.17,.455,emit);
        float fg=1.-smoothstep(focal*1.23,focal*2.1,d);
        float silhouette=fg*(1.-smoothstep(.36,.57,l));
        float edge=smoothstep(.04,.24,fwidth(l))*.765;
        vec3 dark=vec3(.017,.007,.042);
        vec3 paper=vec3(.948,.915,.998);
        float inverse=black>.5?windowf(1232.,1234.,frame):0.;
        float tone=mix(1.-max(silhouette,ink),max(silhouette,ink),inverse);
        vec3 cut=mix(dark,paper,tone);
        cut=mix(cut,hue,max(selectHue,edge*.51));
        float strength=black>.5?.93:blue>.5?.64:.76;
        c=mix(c,cut,strength);
    }
    float vignette=dot(st-.5,st-.5);
    c*=1.029-.369*vignette;
    c+=.007*(rng(floor(st*vec2(textureSize(img,0)))+floor(time*1200.))-.5);
    if(handoff>0)c+=shutter*texture(otherView,st).rgb;
    if(twoBeat)c+=vec3(beat+play+texture(sunDepth,(fromClip*vec4(st,0.,1.)).xy).x);
    outp=vec4(c,1.);
}"""
