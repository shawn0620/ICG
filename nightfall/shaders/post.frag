// Final grade: bloom, crepuscular rays, impact frames, tone mapping, grain.
in vec2 st;out vec4 pixel;
uniform sampler2D img,b0,b1,b2,b3,b4;uniform vec3 rays;uniform float rayGain;    // xy screen position of the moon
uniform float wash,washT;               // dust rolling over the lens
uniform float flash;uniform float ink,black,seedf,exposure,aspect;uniform vec4 blast;               // screen centre, strength
vec3 aces(vec3 x){return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);}
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+seedf)*43758.5453);}
void main(){
    vec3 c=texture(img,st).rgb;
    if(blast.z>.001&&ink<.5){vec2 d=st-blast.xy;vec3 s=c;for(int i=1;i<8;i++)s+=texture(img,st-d*blast.z*float(i)/8.).rgb;c=s/8.;}
    vec3 bl=texture(b0,st).rgb*.30+texture(b1,st).rgb*.25+texture(b2,st).rgb*.20+texture(b3,st).rgb*.15+texture(b4,st).rgb*.12;
    c+=bl*.75;
    // Crepuscular rays: march towards the moon and gather unoccluded sky
    if(rays.z>0.){vec2 d=(rays.xy-st)/44.;vec2 p=st+d*rnd(st);float w=1.,s=0.;
        for(int i=0;i<44;i++){p+=d;vec4 k=textureLod(img,p,0.);
            float on=k.a*step(0.,p.x)*step(p.x,1.)*step(p.y,1.);s+=on*w*smoothstep(.02,.5,dot(k.rgb,vec3(.33)));w*=.962;}
        vec2 q=(st-rays.xy)*vec2(aspect,1.);
        c+=vec3(.62,.80,1.12)*s/44.*rayGain*rays.z*(.95*exp(-1.7*length(q))+.05);}
    if(wash>.001){vec2 p=(st-.5)*vec2(aspect,1.);vec2 q=p*1.6+vec2(-washT*.35,-washT*.9);float n=fbm(q+1.3*vec2(fbm(q*1.2+washT*.25),fbm(q*1.2+7.-washT*.2))),k=smoothstep(1.02-wash*1.12,1.32-wash*.95,n*.72+.38*(1.-st.y)+.12);
        k=max(k,smoothstep(.80,1.,wash));c=mix(c,mix(vec3(.030,.030,.045),vec3(.20,.18,.26),smoothstep(.25,.75,n))*(.6+.6*st.y),k*min(wash*1.6,1.));}
    c*=exposure;c=mix(c,vec3(3.2,2.9,3.6),flash);
    c=aces(c);
    float l=dot(c,vec3(.3,.59,.11));
    c=mix(vec3(l),c,1.07);c=mix(c,c*vec3(.94,1.,1.06),smoothstep(.5,.0,l));
    vec2 q=st-.5;c*=1.-.62*dot(q,q);
    if(ink>.5&&ink<2.5||ink>3.5){float e=0.;vec2 p=1.3/vec2(textureSize(img,0));                    // black/white impact frame
        float a=dot(aces(texture(img,st+p).rgb),vec3(.33)),b=dot(aces(texture(img,st-p).rgb),vec3(.33));e=smoothstep(.05,.16,abs(a-b));
        float v=smoothstep(.10,.17,l);v=mix(v,1.-v,step(1.5,ink));v=mix(v,step(1.5,ink),e*.8);c=vec3(v)*vec3(.97,.98,1.)+.012;}
    if(ink>3.5&&ink<6.5){vec2 g=gl_FragCoord.xy*900./vec2(textureSize(img,0).x),dd=(st-blast.xy)*vec2(aspect,1.);float an=atan(dd.y,dd.x),R=length(dd);                // drawn frame: hatching, brush speed lines
        float hatch=step(.5+.4*sin((g.x+g.y)*.9+3.*rnd(floor(g/40.))),smoothstep(.02,.12,l)),inv=step(4.5,ink)*(1.-step(5.5,ink));
        float ln=step(.80,rnd(vec2(floor(an*46.),1.)))*step(.17+.25*rnd(vec2(floor(an*46.),7.)),R);
        float v=mix(step(.11,l)*.75+.25*hatch,1.-step(.16,l),inv);v=mix(v,1.-inv,ln*.0)+ln*(inv>.5?.9:-.9);c=vec3(clamp(v,0.,1.))*vec3(1.,.985,.95);}
    if(ink>6.5){vec2 dd=(st-blast.xy)*vec2(aspect,1.);float an=atan(dd.y,dd.x),R=length(dd),ry=rnd(vec2(floor(an*60.),3.)),ry2=rnd(vec2(floor(an*23.),5.));                  // third impact frame: nothing but the point of contact
        float v=smoothstep(.16+.75*ry*ry,.05,R)+smoothstep(.02,.0,abs(R-.42-.05*ry2))*.5;c=mix(c*.35,vec3(1.,.99,.97),clamp(v,0.,1.));}
    c=pow(c,vec3(1./2.2));
    c+=(rnd(st*921.)-.5)*.022;
    pixel=vec4(c*(1.-black),1);}
