// Energy spheres. kind 0 blue (pulls in), 1 red (pushes out), 2 unstable mixture, 3 violet.
in vec2 q;in vec3 W;out vec4 pixel;uniform vec4 orb;uniform vec3 camR,camU;uniform int kind,lens;uniform float power,spin,shellK;uniform float whole;
float bolt(vec3 d,float s){float a=noise(d*3.1+s)-.5,b=noise(d*6.3+s*1.7)-.5;return smoothstep(.030,.0,abs(a+.35*b));}
void main(){
    if(pass_==1&&dot(W,mplane.xyz)<mplane.w+.004)discard;
    float r=length(q);if(r>3.6)discard;
    if(kind==4){float a=atan(q.y,q.x),e=smoothstep(3.5,1.2,r)*smoothstep(.10,.55,r);if(lens==1){pixel=vec4(vec2(-q.y,q.x)*.006*e*power,0,0);return;}   // vortex behind A
        float w=a*3.+log(r+.12)*5.5+spin,n=fbm(vec2(cos(a),sin(a))*r*1.6+vec2(spin*.12,-spin*.1)),arm=pow(.5+.5*sin(w+n*3.2),2.2),fil=pow(.5+.5*sin(w*4.+n*9.),14.);
        vec3 c=vec3(.42,.055,1.05)*arm*(.35+n)*1.15+vec3(1.1,.45,1.8)*fil*arm*.55+vec3(.75,.35,1.5)*exp(-r*r*2.2)*.5;pixel=vec4(c*e*power,.45*e*arm*min(power,1.));return;}
    if(kind==5){float g=(r-3.)/.30;float s=exp(-g*g);if(lens==1){pixel=vec4(normalize(q)*vec2(.5625,1.)*.030*power*s,0,0);return;}   // pressure ring
        float in_=smoothstep(1.6,3.,r)*step(r,3.);pixel=vec4((vec3(.55,.60,.95)*s*(.45+.55*noise(vec2(atan(q.y,q.x)*7.,S*9.)))+vec3(.30,.16,.50)*in_*in_*.25)*power,.10*s*power);return;}
float edge=smoothstep(3.6,2.2,r);
    if(lens==1){float k=kind==0?-1.:kind==1?.8:kind==3?-1.25:sin(S*40.);                 // space visibly bends around each sphere
        pixel=vec4(normalize(q+1e-4)*vec2(.5625,1.)*k*.045*power*edge*exp(-pow((r-1.15)/.75,2.)),0,0);return;}
    vec3 blueC=vec3(.05,.45,2.2),redC=vec3(2.6,.10,.05),vio=vec3(1.05,.12,2.6),col=vec3(0);float al=0.;
    vec3 tint=kind==0?blueC:kind==1?redC:kind==3?vio:mix(mix(blueC,redC,smoothstep(-.6,.6,q.y*cos(spin)+q.x*sin(spin))),vio,shellK);
    float h=1.-r*r;vec3 f=cross(camR,camU);
    if(h>0.){vec3 d=camR*q.x+camU*q.y+f*sqrt(h);float w=sqrt(h);
        float tw=spin*(kind==1?-1.:1.),an=tw+2.6*(1.-w);vec2 g=mat2(cos(an),sin(an),-sin(an),cos(an))*q;
        float n=fbm(g*2.6+vec2(0,kind==1?-S*2.2:0.))+.35*fbm(g*6.-S);
        float body=kind==0?mix(.35,1.5,smoothstep(.45,.95,n)):kind==1?mix(.45,1.7,smoothstep(.40,.9,n)):mix(.6,1.6,smoothstep(.4,.9,n));
        col=tint*body*(.42+1.0*pow(1.-w,2.));
        float hot=kind==3?pow(w,7.)*1.5:kind==2?pow(w,9.)*.9:pow(w,12.)*1.1;
        col+=mix(vec3(1.),tint/max(tint.r,max(tint.g,tint.b)),kind==3?.12:.30)*hot;
        col+=vec3(1.4,1.1,2.)*bolt(d*1.3+vec3(0,floor(S*24.)*3.7,0),floor(S*24.))*(kind>=2?1.4:.25);
        if(kind==0)col*=.62;
        if(kind==2){float y=q.y*cos(spin)+q.x*sin(spin),k=y+.35*(fbm(vec2(q.x*3.+S*3.,q.y*3.-S*2.))-.5);float side=smoothstep(-.12,.12,k);      // the interface: two media shearing against each other
            float fil=pow(1.-abs(2.*fbm(g*4.+vec2(S*3.,-S*2.))-1.),7.);col=mix(blueC,redC,side)*(.25+1.1*fil+.35*n)+vec3(1.3,.55,2.0)*exp(-k*k*500.)*(.4+fil)+vec3(1.4,1.1,2.)*bolt(d*1.3+floor(S*24.)*3.7,floor(S*24.))*.8;
            // violet is born in the seam and eats its way outwards along the swirl, wherever the two media have been folded into each other
            float ka=k+.30*sin(atan(q.y,q.x)*2.+r*7.-spin*1.3)*shellK,m=smoothstep(.0,.30,shellK*1.55-abs(ka)*1.15-.30*fbm(g*3.+S*.7)+.05)*smoothstep(0.,.08,shellK);
            float vf=pow(1.-abs(2.*fbm(g*2.6+S*.8)-1.),6.),vh=pow(w,7.)*1.5;vec3 vc=vio*(.30+.75*vf+1.0*pow(1.-w,2.))+vec3(.9,.62,1.15)*vh*(.35+.5*vf)*shellK+vec3(1.4,1.,2.2)*bolt(d*1.3+vec3(0,floor(S*24.)*3.7,0),floor(S*24.))*.8;
            col=mix(col,vc,m)+vec3(1.1,.25,2.2)*m*(1.-m)*1.5*(1.-shellK*.5);}
        if(kind==3){float fil=pow(1.-abs(2.*fbm(g*2.6+S*.8)-1.),6.);col=vio*(.30+.75*fil+1.0*pow(1.-w,2.))+vec3(1.,.86,1.15)*hot*(.7+.6*fil)+vec3(1.4,1.,2.2)*bolt(d*1.3+vec3(0,floor(S*24.)*3.7,0),floor(S*24.))*.8;}
        al=smoothstep(0.,.12,h)*.96;}
    float o=max(r-1.,0.);
    col+=tint*(.62*exp(-o*6.)+.13*exp(-o*1.9))*edge*(1.-al);
    float a=atan(q.y,q.x);
    if(kind==0)col+=blueC*.9*pow(.5+.5*sin(a*3.+log(r+.1)*7.+S*9.),9.)*exp(-o*1.5)*edge*(1.-al);         // arms curl inwards
    if(kind==1){float rg=fract(r*.55-S*1.7);col+=redC*.8*smoothstep(.10,.0,abs(rg-.5))*exp(-o*1.6)*edge*(1.-al);}   // rings travel outwards
    if(kind==2){for(int i=0;i<3;i++){float t=S*(9.+float(i)*3.)+float(i)*2.1;vec2 e=mat2(cos(t),sin(t),-sin(t),cos(t))*q;float R=length(e*vec2(1.,2.6));
        col+=mix(i%2==0?blueC:redC,vio,shellK*shellK)*2.4*(1.-.75*shellK)*smoothstep(.13,.0,abs(R-1.7-.25*sin(S*31.+float(i))))*edge;}}
    if(shellK>.01&&kind!=2){for(int i=0;i<3;i++){float t=spin*(i==1?-1.4:1.)+float(i)*2.09,c=cos(t),s=sin(t);           // revolving outer shell
            vec2 e=mat2(c,s,-s,c)*q;float R=length(e*vec2(1.,1.35+.5*float(i))),arc=smoothstep(-.2,.7,sin(atan(e.y,e.x)*2.+t*1.7));
            col+=vio*shellK*1.5*smoothstep(.10,.0,abs(R-1.55-.18*float(i)))*arc*edge;}
        vec3 d=vec3(q,.0);col+=vec3(1.3,.7,2.4)*shellK*bolt(vec3(q*1.2,floor(S*30.)*2.3),floor(S*30.))*exp(-o*1.9)*edge*(1.-al);}
    pixel=vec4(col*power,al*min(power,1.));}
