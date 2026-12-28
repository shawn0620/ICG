in vec3 W;layout(location=0) out vec4 pixel;
uniform mat4 vp;uniform int who;uniform vec3 orthoDir;uniform float ortho;
uniform sampler2D behind;uniform vec2 resolution;
vec3 normalAt(vec3 p){const vec2 e=vec2(1,-1)*.0016;
    return normalize(e.xyy*fighter(who,p+e.xyy).x+e.yyx*fighter(who,p+e.yyx).x+e.yxy*fighter(who,p+e.yxy).x+e.xxx*fighter(who,p+e.xxx).x);}
const vec3 TEAL=vec3(.13,.50,.68),EMBERC=vec3(.76,.19,.125);
// Eyes painted on the front of the body: glossy, narrow, with an upper lid that carries the emotion.
vec4 face(vec3 q,int o,bool A,out float gloss){
    gloss=0.;if(q.z<0.)return vec4(0);
    vec2 R=A?vec2(.415,.53):vec2(.615,.475);
    vec2 f=q.xy/R;vec4 F=U[o+16];vec2 look=vec2(F.w,U[o+17].x);
    float side=f.x>0.?1.:-1.;
    vec2 c=vec2(abs(f.x)-(A?.40:.35),f.y-(A?.22:.20));
    vec2 rr=A?vec2(.200,.245):vec2(.190,.215);
    vec2 e=c/rr;float d=length(e);
    // lid height: F.x closes it, F.y (frown) drops the inner corner; a soft arc keeps the eye round
    float lid=1.10-1.75*F.x-.16*e.x*e.x+F.y*(A?.26:.34)*(e.x-.35);
    float low=-1.02+.55*F.x*F.x*3.+.10*e.x*e.x;
    float vis=smoothstep(1.03,.96,d)*smoothstep(.05,-.05,e.y-lid)*smoothstep(-.05,.05,e.y-low);
    vec3 dark=A?vec3(.004,.016,.03):vec3(.03,.005,.004);
    vec2 i=vec2(e.x*side-look.x,e.y-look.y);i.x*=rr.x/rr.y*R.x/R.y;float ir=length(i);
    vec3 hot=A?vec3(.10,1.25,1.45):vec3(.72,.022,.022),deep=A?vec3(.0,.16,.36):vec3(.10,.002,.004);
    if(A){float vi=U[o+19].x;hot=mix(hot,vec3(1.5,.25,3.2),vi);deep=mix(deep,vec3(.25,.02,.5),vi);}
    vec3 iris=mix(deep,hot,smoothstep(.65,-.55,i.y)*.85+.15);
    iris*=.75+.35*sin(atan(i.y,i.x)*18.)*smoothstep(.2,.5,ir);
    iris=mix(iris,hot*1.35,smoothstep(.09,.0,abs(ir-.50)));                  // bright limbal ring
    float pupil=A?length(i*vec2(1.7,.80)):abs(length(i)-.17)+.13;            // slit / ring pupil
    iris=mix(dark,iris,smoothstep(.17,.23,pupil));
    vec3 col=mix(mix(vec3(.50,.60,.66),vec3(.62,.50,.44),A?0.:1.)*.55,iris,smoothstep(.70,.64,ir));
    if(A){float gl=U[o+19].z;vec2 g=i-vec2(0,.02);col=mix(col,vec3(.02,.004,.05),gl*.55*smoothstep(.75,.2,ir));                    // the sphere mirrored in the pupil
        col+=gl*(vec3(1.,.72,1.35)*2.2*smoothstep(.13,.05,length(g))+vec3(.55,.08,1.3)*1.7*smoothstep(.27,.10,length(g))+vec3(.6,.1,1.4)*.8*smoothstep(.03,.0,abs(length(g*mat2(.8,.6,-.6,.8)*vec2(1.,1.9))-.34)));}
    col+=vec3(1.7)*smoothstep(.17,.11,length(i-vec2(-.20,.27)))+vec3(.7)*smoothstep(.085,.05,length(i-vec2(.22,-.24)));
    float line=smoothstep(1.17,1.08,d)*smoothstep(-.16,.0,e.y-lid)*smoothstep(.30,.18,e.y-lid); // heavy lash line
    float outline=smoothstep(1.12,1.03,d)*smoothstep(.05,-.05,e.y-lid)*smoothstep(-.20,-.05,e.y-low);
    vec4 r=vec4(dark,max(line,outline*.92));r=mix(r,vec4(col,1.),vis);gloss=max(vis,line);
    float bx=(abs(f.x)-(A?.41:.38))/.19,by=f.y-(A?.565:.575)-.085*F.y*bx+.05*bx*bx+F.x*.10;
    float bw=step(abs(bx),.995)*smoothstep(.010,-.004,abs(by)-.034*(1.-.55*bx)*sqrt(max(1.-bx*bx,0.)));
    r=mix(r,vec4(dark,1.),bw*.9);                                            // tapered brow stroke
    float mo=F.z;vec2 m=vec2(f.x,f.y+.13);
    float mw=(A?.12:.19)+.05*mo;float ml=abs(m.y-(1.-mo)*(A?-.012*cos(m.x*11.)+.10*max(m.x,0.):-.040*cos(m.x*8.)+.05*m.x))-(.010+.085*mo*sqrt(max(1.-m.x*m.x/(mw*mw),0.)));
    float ms=smoothstep(.016,.0,ml)*smoothstep(mw,mw*.86,abs(m.x));
    r=mix(r,vec4(dark+vec3(.05,.0,.0)*mo,1.),ms);
    if(mo>.25){float te=smoothstep(.012,.0,abs(m.y-.05*mo)-.016)*smoothstep(mw*.72,mw*.62,abs(m.x));r=mix(r,vec4(.75,.78,.8,1.),te*ms);}
    if(!A){                                                                  // small second pair of eyes under the main ones
        vec2 g=(vec2(abs(f.x)-.43,f.y+.115)*mat2(.97,.24,-.24,.97))/vec2(.105,.070);float gd=length(g);
        float gl=smoothstep(1.02,.90,gd)*smoothstep(.12,-.12,g.y-.75+1.5*F.x);
        r=mix(r,vec4(dark,1.),smoothstep(1.42,1.25,gd));
        float gi=length((g-vec2(-look.x*side*-.3,look.y*.3))*vec2(1.5,1.));
        r=mix(r,vec4(mix(vec3(.80,.03,.03),dark,smoothstep(.34,.26,gi)+smoothstep(.70,.95,gi)*.5)+vec3(1.2)*smoothstep(.20,.10,length(g-vec2(-.25,.35))),1.),gl);
        gloss=max(gloss,gl);}
    return r;}
// Black geometric markings as a material mask in body space, so they stretch with the gel.
float bar(vec2 p,vec2 a,vec2 b,float w0,float w1){vec2 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);
    vec2 n=q-d*h;return max(abs(n.x),abs(n.y))*.92-mix(w0,w1,h);}
float marks(vec3 q){
    vec2 f=vec2(abs(q.x)/.615,q.y/.475);float d=1e3;
    if(q.z>0.){
        d=abs(f.x)*1.25+abs(f.y-.64)-.062;                                   // forehead diamond
        d=min(d,bar(f,vec2(.09,.70),vec2(.27,.82),.012,.030));               // open chevron
        d=min(d,bar(f,vec2(0,.44),vec2(0,.08),.030,.007));                   // nose bridge
        d=min(d,bar(f,vec2(.64,.13),vec2(.84,.07),.034,.008));               // cheek steps
        d=min(d,bar(f,vec2(.62,-.07),vec2(.80,-.15),.030,.008));}
    float a=abs(atan(q.x,q.z));                                              // flank wedges
    d=min(d,abs(q.y-.17-.03*(a-1.6))-.042*(1.-smoothstep(.15,.62,abs(a-1.62)))+.012);
    d=min(d,abs(q.y-.065-.03*(a-1.7))-.034*(1.-smoothstep(.12,.50,abs(a-1.72)))+.012);
    return smoothstep(.008,-.006,d);}
void main(){
    int o=who*22;bool A=who==0;
    vec3 rd,ro;
    if(ortho>.5){rd=orthoDir;ro=W-rd*3.;}else{ro=eye;rd=normalize(W-eye);}
    // enter at the bounding sphere
    vec3 oc=ro-U[o].xyz;float R=U[o+20].x,b=dot(oc,rd),h=b*b-dot(oc,oc)+R*R;if(h<0.)discard;
    float t=max(-b-sqrt(h),.02),end=-b+sqrt(h);vec2 hit=vec2(1.,0.);
    int steps=pass_==2?96:44;float eps=pass_==2?.0009:.004;bool ok=false;
    for(int i=0;i<steps;i++){hit=fighter(who,ro+rd*t);if(hit.x<eps*max(1.,t*.35)){ok=true;break;}t+=hit.x*.86*min(1.,U[o].w+.22);if(t>end)break;}
    if(!ok&&hit.x>.012)discard;
    vec3 P=ro+rd*t;
    vec4 clip=vp*vec4(P,1);gl_FragDepth=clip.z/clip.w*.5+.5;
    if(pass_==0){pixel=vec4(0);return;}
    if(pass_==1&&dot(P,mplane.xyz)<mplane.w+.004)discard;
    vec3 N=normalAt(P),V=-rd,q=toBody(o,P);
    float mat=hit.y,vis=meshShadow(P,N)*sdfShadow(P+N*.03,moon,3.);
    float ao=1.;for(int i=1;i<=3;i++){float k=.07*float(i);ao-=(k-fighters(P+N*k).x)*(1.6/float(i));}ao=clamp(ao,.25,1.);
    ao*=mix(.45,1.,smoothstep(-.02,.55,P.y-U[o+19].w));
    vec3 c;float glow=U[o+17].z;float cid;
    vec3 tint=A?TEAL:EMBERC;
    if(mat<1.5||mat>7.5&&mat<8.5){
        // --- gel: refracted environment, Beer absorption by marched thickness, inner core, coat
        vec3 T=refract(rd,N,1./1.28);float thick=0.,s=.03;
        for(int i=0;i<9;i++){float d=-fighter(who,P+T*s).x;if(d<.0)break;thick=s;s+=max(d*.75,.06);}
        vec3 back=envSpec(normalize(T+refract(T,-N,1.1)*.35),.18);
        vec3 absorb=A?vec3(4.6,1.25,.62):vec3(.70,4.4,6.4);
        vec3 trans=back*exp(-absorb*thick*1.25);
        vec3 scatter=shade(P,N,V,tint,.55,vec3(0),ao,mix(vis,1.,.25),.55);
        float through=pow(max(dot(rd,moon),0.),3.)*exp(-thick*1.5);
        vec3 fl=toBody(o,P+T*.09)*vec3(5.,7.,5.)+vec3(0,-S*.35,S*.12);float vl=pow(1.-abs(2.*noise(fl+1.6*noise(fl*.7+3.))-1.),4.),cl=noise(fl*.55+9.);                       // slow currents and cloudier layers inside
        c=trans*(A?1.05:.75)*(.7+.6*cl)+scatter*(A?.60:.74)*(.72+.5*cl)+tint*vl*(.10+.25*irradiance(-N)*3.)+tint*tint*3.1*through*MOONLIGHT*vis;
        // floating inclusions seen through parallax
        vec3 ip=toBody(o,P+T*.16);vec3 g=ip*(A?9.:7.);g.y-=S*.22;vec3 gi=floor(g);float hb=hash(gi+7.);
        float bub=length(fract(g)-.5-.22*(vec3(hash(gi),hash(gi+3.),hash(gi+9.))-.5));float br=.10+.17*hb;
        if(hb>(A?.80:.72))c+=tint*(A?.8:1.)*(smoothstep(br,br*.55,bub)*.16+smoothstep(.035,.0,abs(bub-br))*.13)+smoothstep(br*.45,0.,length(fract(g)-.42))*tint*.35;
        float core=exp(-9.*dot(ip,ip)/(A?.16:.24));c+=tint*core*(.32+2.*glow);
        c+=tint*vec3(1.6,1.4,1.3)*pow(1.-max(dot(N,V),0.),2.4)*(.28+.5*irradiance(N)*4.);
        float fr=.04+.96*pow(max(1.-max(dot(N,V),0.),0.),5.);vec3 Nc=normalize(N+.045*(vec3(noise(P*23.+S*.8),noise(P*23.+7.-S*.7),noise(P*23.+13.))-.5));      // clear coat with its own fine ripples
        c=c*(1.-fr*.8)+envSpec(reflect(rd,Nc),.04)*fr*1.6;
        for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float d2=dot(L,L);L/=sqrt(d2);
            c+=lampCol[i].rgb*min(ggx(N,V,L,.17),14.)*.055*max(dot(N,L),0.)/(d2+1.);}
        c+=MOONLIGHT*min(ggx(N,V,moon,.15),16.)*.05*max(dot(N,moon),0.)*vis;
        float skin=smoothstep(.05,.02,base(o,P,A?bodyA(q):bodyB(q)));        // paint belongs to the body, not to pseudopods
        if(!A&&mat<1.5)c=mix(c,vec3(.012,.009,.010)+envSpec(reflect(rd,N),.25)*(.03+fr*.6),marks(q)*.96*skin);
        if(!A&&mat<1.5&&U[o+19].x>0.)c*=1.-.55*U[o+19].x*smoothstep(.45,.65,noise(q*5.));     // soot and scorch marks
        if(mat<1.5){float gl;vec4 fc=face(q,o,A,gl);fc.a*=skin;gl*=skin;
            vec3 fcol=fc.rgb*(.42+.55*irradiance(N)*5.+.12*vis)+fc.rgb*step(.9,max(fc.r,max(fc.g,fc.b)))*.35;
            c=mix(c,fcol+envSpec(reflect(rd,N),.03)*(.05+fr)*gl,fc.a);
            // grazes on cheek and brow, clear of the eye: the skin is parted, darker at the lips, and the living gel shows inside
            float bl=U[o+17].w;if(bl>0.&&q.z>0.){vec2 p=q.xy+.004*(vec2(noise(q.xy*60.),noise(q.xy*60.+9.))-.5);
                for(int i=0;i<3;i++){vec2 a=i==0?vec2(-.405,.150):i==1?vec2(-.385,.095):vec2(-.150,.262),b=i==0?vec2(-.330,.075):i==1?vec2(-.338,.045):vec2(-.095,.300);
                    vec2 e=b-a;float u=clamp(dot(p-a,e)/dot(e,e),0.,1.),d=length(p-a-e*u-vec2(-e.y,e.x)*.10*sin(u*3.14)),w=(i==0?.0085:.0060)*pow(sin(3.1416*clamp(u*.94+.03,0.,1.)),.7)*min(bl*2.4,1.);
                    float lip=smoothstep(w*2.3,w*1.1,d),in_=smoothstep(w*.95,w*.30,d);
                    c=mix(c,c*vec3(.26,.42,.52),lip*.75);c=mix(c,vec3(.55,1.35,1.50)*(.55+.45*noise(vec2(u*9.,S*1.5)))+envSpec(reflect(rd,N),.05)*.3,in_*.85);}}
        }
        if(!A){vec2 vq=vec2(atan(q.x,q.z)*4.2,q.y*8.+q.x);vq+=1.1*(vec2(noise(vq*1.3),noise(vq*1.3+7.))-.5);float cr=crack(vq,cid);   // vibration veins
            float ve=smoothstep(.045,.0,cr)*smoothstep(.30,.62,noise(vq*.8+3.))*(mat>7.5?1.3:smoothstep(.25,-.35,q.y));
            c+=vec3(3.2,.85,.12)*ve*glow*(.75+.25*sin(S*46.+q.y*25.));
            if(mat>7.5)c+=vec3(2.0,.42,.04)*glow*glow*.55;}
        else c+=vec3(.1,1.1,1.3)*glow*pow(1.-max(dot(N,V),0.),3.)*.9;
    }else{
        vec3 a=vec3(.05);float ro2=.6;vec3 F0=vec3(.04);vec3 em=vec3(0);
        if(mat<2.5){a=vec3(.052,.058,.068);ro2=.62;                                // charcoal jacket
            float seam=smoothstep(.012,.004,abs(abs(q.x)-.22))*step(q.y,-.03)+smoothstep(.010,.003,abs(q.y+.40));
            a*=1.-.5*seam;a*=.82+.36*noise(P*190.);
            float edge=smoothstep(.05,.03,abs(abs(q.x)-(.045+.32*smoothstep(-.26,.10,q.y)))-.004)*step(0.,q.z);
            a=mix(a,vec3(.16,.19,.21),edge*.7);
            float ve=0.;                                                      // planted vibration climbs the sleeve
            if(ve>0.){vec3 hL=U[o+9].xyz,sL=U[o+7].xyz;float m=length(P-hL);
                float cr=crack(P.xy*13.+P.z*7.,cid);float k=smoothstep(ve*1.35,ve*1.35-.22,m)*smoothstep(.10,.0,cr);
                float ringp=smoothstep(.05,0.,abs(m-ve*1.35));
                em+=vec3(6.5,1.7,.22)*(k*(.7+.3*sin(S*300.))+ringp*.22);}
        }else if(mat<3.5){a=vec3(.150,.012,.018);ro2=.55;                           // dark red coat
            a*=.80+.40*noise(P*vec3(170.,60.,170.));float hem=smoothstep(.040,.030,abs(q.y+.56));
            a=mix(a,vec3(.62,.57,.46),max(hem,smoothstep(-.130,-.122,q.y)));a*=mix(.35,1.,smoothstep(-.05,.0,dot(N,normalize(vec3(P.xz-U[o].xz,0.).xzy))));
            float dst=max(smoothstep(.52,.75,noise(P*6.))*smoothstep(-.2,-.75,q.y),U[o+19].x*smoothstep(.35,.6,noise(P*5.)));a=mix(a,vec3(.12,.10,.09),dst*.7);
        }
        else if(mat<6.5){a=vec3(.030,.024,.024)*(.6+.8*noise(P*31.));ro2=.72;       // cooled crust horns
            float cr=crack(vec2(atan(q.z,q.x)*3.,q.y*13.),cid);em=vec3(2.6,.55,.06)*smoothstep(.055,.0,cr)*(.18+glow);}
        else if(mat<7.5){a=vec3(.020,.016,.014);ro2=.4;if(abs(q.x)<.065&&q.z>0.){a=vec3(.55,.40,.18);F0=a;ro2=.3;}}
        else if(mat<9.5){a=vec3(.08,.10,.11);ro2=.45;}
        else if(mat<10.5){a=mix(vec3(.50,.66,.76),vec3(.80,.84,.88),smoothstep(.38,.62,q.y));ro2=.38;}   // white locks, cool roots
        else if(mat<11.5){a=vec3(.014,.015,.018)*(.8+.4*noise(P*170.));ro2=.5;}
        else{a=mix(vec3(.46,.17,.19),vec3(.80,.42,.44),smoothstep(.34,.56,q.y));ro2=.42;}
        c=shade(P,N,V,a,ro2,F0,ao,vis,.12)+em;
        c+=a*pow(1.-max(dot(N,V),0.),3.)*.9;                                        // cloth fuzz rim
    }
    pixel=vec4(fog(c,P),1);}
