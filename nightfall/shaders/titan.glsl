// The summoned guardian: a 5 m muscular figure as a signed distance field driven by a small skeleton.
// T0 pelvis,dissolve  T1 chest  T2 head  T3 forward  T4 left  T5-7 left shoulder/elbow/hand  T8-10 right arm
// T11-13 left hip/knee/foot  T14-16 right leg  T17 blade direction,length  T18 chest up  T19 centre,radius
uniform vec4 T[20];
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-4);}
float cone(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/max(dot(d,d),1e-6),0.,1.);return length(q-d*h)-mix(r1,r2,h);}
float muscle(vec3 p,vec3 a,vec3 b,float r1,float r2,float belly,float at){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/max(dot(d,d),1e-6),0.,1.);
    return length(q-d*h)-mix(r1,r2,h)-belly*exp(-pow((h-at)/.24,2.));}
// ellipsoid muscle: long axis w, side axis s
float ell2(vec3 p,vec3 c,vec3 w,vec3 s,vec3 r){s=normalize(s-w*dot(s,w));vec3 q=p-c;return ell(vec3(dot(q,w),dot(q,s),dot(q,cross(w,s))),r);}
vec2 pick(vec2 a,float d,float m){return d<a.x?vec2(d,m):a;}
// materials: 1 skin 2 bone-white crest 3 blade 4 waist cloth 5 face slit
// T1.w adaptation, T2.w flesh still ringing from the last impact, T3.w / T4.w how far the left / right hand is closed
vec2 titan(vec3 p){
    float bound=length(p-T[19].xyz)-T[19].w;if(bound>.8)return vec2(bound,0.);
    vec3 f=T[3].xyz,l=T[4].xyz,u=T[18].xyz,ch=T[1].xyz,pe=T[0].xyz;float ad=T[1].w,jig=T[2].w,br=.5+.5*sin(S*2.1);
    p+=u*jig*.045*sin(p.y*5.+S*9.);                                            // the shock runs up through muscle after the bones have stopped
    vec3 c=p-ch;c=vec3(dot(c,l),dot(c,u),dot(c,f));float sx=c.x>0.?1.:-1.;vec3 m=vec3(abs(c.x),c.yz);
    // tension follows the arms: a raised arm lifts and flattens the muscles on its side
    float lift=clamp(dot(T[c.x>0.?6:9].xyz-T[c.x>0.?5:8].xyz,u)*.8+.5,0.,1.),as=1.+.06*sx;
    float d=ell(c-vec3(0,.02,-.02),vec3(.86,.72,.50+.03*br));                      // rib cage breathes
    d=smin(d,cone(m,vec3(.13,.02,.47),vec3(.66,.22+.16*lift,.36),.235*as,.15),.07);   // pectoral: heavy at the sternum, thin tendon to the arm
    d=smin(d,cone(m,vec3(.16,.26,.44),vec3(.70,.36+.12*lift,.28),.14,.11),.06);        // clavicular head
    d=smin(d,cone(m,vec3(.06,.50,.42),vec3(.78,.56,.12),.050,.060),.05);             // collar bone
    d=smin(d,cone(m,vec3(.74,.18+.10*lift,-.16),vec3(.40,-.74,-.14),.30,.12),.15);     // latissimus sweeping to the waist
    d=smin(d,cone(m,vec3(.14,.86,-.14),vec3(.86,.46,-.08),.17,.13),.12);             // trapezius
    d=smin(d,cone(m,vec3(.10,.30,-.44),vec3(.34,-.52,-.36),.17,.12),.10);
    for(int i=0;i<4;i++){float k=float(i);d=smin(d,cone(m,vec3(.80-.045*k,-.10-.145*k,.10),vec3(.60-.05*k,-.22-.150*k,.36),.074-.008*k,.044),.035);}   // serratus: four fingers over the ribs
    vec3 mid=mix(pe,ch,.42);d=smin(d,cone(p,pe,mix(pe,ch,.75),.53,.56),.16);
    vec3 b=p-mid;b=vec3(dot(b,l),dot(b,u),dot(b,f));float bs=b.x>0.?1.:-1.;b.x=abs(b.x);
    d=smin(d,cone(b,vec3(.50,.16,.24),vec3(.36,-.48,.36),.17,.13),.07);            // external oblique
    for(int i=0;i<4;i++){float k=float(i);d=smin(d,ell(b-vec3(.135+.008*k,-.50+.245*k+bs*.022*sin(k*2.),.475-.012*k*k),vec3(.142-.006*k,.118,.095)),.028);}   // abdominals, never quite level
    d=smax(d,-(length(vec2(b.x,b.z-.60))-.028),.05);
    vec3 hd=T[2].xyz;d=smin(d,cone(p,ch+u*.55,hd-u*.16,.27,.21),.12);
    for(int k=0;k<2;k++){float sg=k==0?1.:-1.;d=smin(d,cone(p,hd-u*.10+l*sg*.20-f*.04,ch+u*.56+f*.36+l*sg*.07,.075,.055),.035);                 // neck cords
        int a=5+3*k;vec3 s=T[a].xyz,e=T[a+1].xyz,h=T[a+2].xyz;float curl=k==0?T[3].w:T[4].w,as2=k==0?1.05:.97;
        vec3 ua=normalize(e-s),fa=normalize(h-e),hinge=normalize(cross(ua,fa)+vec3(.001,.002,0)),front=normalize(cross(hinge,ua)),fl=normalize(cross(hinge,fa));float bend=clamp(1.-dot(ua,fa),0.,1.);
        float arm=cone(p,s,e,.215,.17);
        arm=smin(arm,ell2(p,s+ua*.13+l*sg*.10,ua,l*sg,vec3(.36,.235,.27)*as2),.07);       // deltoid, three heads
        arm=smin(arm,ell2(p,s+ua*.17+f*.17,ua,f,vec3(.33,.13,.17)),.045);arm=smin(arm,ell2(p,s+ua*.17-f*.17,ua,f,vec3(.31,.13,.17)),.045);
        arm=smin(arm,ell2(p,s+ua*(.60-.05*bend)+front*.12,ua,front,vec3(.33-.06*bend,.135+.06*bend,.17)),.05);      // biceps bunches as the elbow closes
        arm=smin(arm,ell2(p,s+ua*.54-front*.13,ua,front,vec3(.40,.13,.20)),.06);
        arm=smin(arm,cone(p,e,h,.17,.115),.06);arm=smin(arm,length(p-e+front*.07)-.115,.05);
        arm=smin(arm,ell2(p,e+fa*.26+hinge*.10,fa,hinge,vec3(.36,.125,.15)),.05);arm=smin(arm,ell2(p,e+fa*.30-hinge*.09+fl*.05,fa,hinge,vec3(.38,.11,.14)),.05);
        for(int i=0;i<3;i++){float x=(float(i)-1.)*.065;arm=smin(arm,cone(p,e+fa*.55+hinge*x*.7-fl*.10,h+hinge*x*1.5-fl*.10,.030,.022),.025);}     // extensor tendons
        vec3 ax=fa,sd=normalize(cross(ax,f+vec3(.01,.02,.03))),up=cross(sd,ax);vec3 q=p-h-ax*.18;q=vec3(dot(q,sd),dot(q,up),dot(q,ax));
        float hand=ell(q,vec3(.27,.13,.27));hand=smin(hand,ell(q-vec3(-sg*.14,-.05,-.04),vec3(.12,.12,.19)),.05);hand=smin(hand,ell(q-vec3(sg*.15,-.05,-.02),vec3(.10,.10,.20)),.05);
        for(int i=0;i<4;i++){float x=(float(i)-1.5),L=.285-.028*abs(x-.3)-(i==0||i==3?.035:0.),w1=.16+1.05*max(curl,-.15),w2=w1+1.15*max(curl,0.)+.16,sp=x*(.09-.05*curl);
            vec3 k0=vec3(x*.128,.035,.20),k1=k0+vec3(sin(sp)*L,-sin(w1)*L,cos(w1)*L),k2=k1+vec3(sin(sp)*.2,-sin(w2)*L*.80,cos(w2)*L*.80);
            hand=smin(hand,length(q-k0)-.076,.03);hand=smin(hand,cone(q,k0,k1,.070,.056),.02);hand=smin(hand,length(q-k1)-.064,.018);hand=smin(hand,cone(q,k1,k2,.056,.036),.012);}
        vec3 t0=vec3(-sg*.20,-.02,-.02),t1=t0+vec3(-sg*.20*(1.-.6*curl),-.12-.10*curl,.18),t2=t1+vec3(sg*.13*curl,-.10-.05*curl,.20);
        hand=smin(hand,cone(q,t0,t1,.095,.075),.04);hand=smin(hand,cone(q,t1,t2,.074,.045),.015);
        d=smin(d,smin(arm,hand,.05),.075);
        int g=11+3*k;vec3 hp=T[g].xyz,kn=T[g+1].xyz,ft=T[g+2].xyz+vec3(0,.22,0);vec3 th=normalize(kn-hp),sh=normalize(ft-kn);
        float leg=cone(p,hp,kn,.36,.225);leg=smin(leg,ell2(p,hp+th*.62+f*.17,th,f,vec3(.56,.19,.21)),.06);                    // thigh: rectus, vastus, hamstring
        leg=smin(leg,ell2(p,hp+th*.76+f*.12-l*sg*.17,th,l,vec3(.34,.15,.17)),.05);leg=smin(leg,ell2(p,hp+th*.62+f*.07+l*sg*.21,th,l,vec3(.52,.15,.20)),.06);leg=smin(leg,ell2(p,hp+th*.60-f*.18,th,f,vec3(.50,.17,.22)),.07);
        leg=smin(leg,ell2(p,kn+f*.13,th,f,vec3(.15,.095,.14)),.04);leg=smin(leg,cone(p,kn,ft,.185,.115),.07);leg=smin(leg,ell2(p,kn+sh*.34-f*.14+l*sg*.05,sh,f,vec3(.36,.16,.17)),.05);leg=smin(leg,ell2(p,kn+sh*.30-f*.12-l*sg*.09,sh,f,vec3(.33,.14,.14)),.05);
        vec3 w=p-ft+vec3(0,.09,0);w=vec3(dot(w,l),w.y,dot(w,f));leg=smin(leg,ell(w-vec3(0,0,.14),vec3(.22,.17,.42)),.09);
        for(int i=0;i<5;i++){float x=(float(i)-2.)*.095;leg=smin(leg,ell(w-vec3(x,-.06,.52-.35*x*x*4.-(sg*x>0.?.05:0.)*abs(x)*8.),vec3(.056,.062,.11)),.025);}
        d=smin(d,leg,.14);}
    float n1=noise(p*5.),n2=noise(p*13.);d+=.011*(n1-.5)+.006*(n2-.5);
    if(ad>.01){float id,cr=crack(vec2(dot(p-ch,l)*2.6,dot(p-ch,u)*2.6+dot(p-ch,f)*1.4),id);d-=ad*.045*smoothstep(.02,.16,cr)*step(.35,id)*smoothstep(-1.6,-.6,dot(p-pe,u));}   // plates push up through the skin
    vec2 r=vec2(d,1.);
    vec3 q=p-hd;q=vec3(dot(q,l),dot(q,u),dot(q,f));vec3 a=vec3(abs(q.x),q.yz);
    float head=smin(ell(q-vec3(0,.06,-.03),vec3(.30,.37,.36)),ell(q-vec3(0,-.18,.12),vec3(.20,.20,.22)),.10);
    head=smin(head,cone(a,vec3(0,.085,.345),vec3(.235,.105,.20),.058,.042),.035);           // brow ridge
    head=smin(head,cone(a,vec3(.12,-.10,.27),vec3(.255,-.02,.10),.062,.045),.05);            // cheek bone
    head=smin(head,cone(a,vec3(.0,-.335,.255),vec3(.20,-.20,.02),.070,.055),.05);           // jaw
    head=smin(head,cone(q,vec3(0,.05,.35),vec3(0,-.10,.385),.030,.040),.035);
    head=smax(head,-ell(a-vec3(.115,-.008,.375),vec3(.092,.046,.10)),.035);                  // deep sockets
    head=smax(head,-ell(a-vec3(.175,-.20,.25),vec3(.07,.10,.055)),.06);
    head=smax(head,-ell(q-vec3(0,-.215,.36),vec3(.115,.0085,.06)),.012);                   // a closed, level mouth
    r.x=smin(r.x,head,.05);
    r=pick(r,ell(a-vec3(.115,-.012,.315),vec3(.058,.020,.05)),5.);
    float gr=.010*sin(a.x*34.+a.y*20.+4.*noise(a*7.));                                     // growth ridges in the bone
    float cr=smin(cone(a,vec3(.22,.14,.02),vec3(.60,.27,-.06),.135,.115),cone(a,vec3(.60,.27,-.06),vec3(.94,.55,-.20),.115,.07),.06);cr=smin(cr,cone(a,vec3(.94,.55,-.20),vec3(1.10,.86,-.24),.07,.010),.04);
    cr=min(cr,smin(smin(cone(a,vec3(.25,-.02,-.02),vec3(.60,-.02,-.12),.105,.085),cone(a,vec3(.60,-.02,-.12),vec3(.90,.10,-.32),.085,.045),.05),cone(a,vec3(.90,.10,-.32),vec3(1.02,.27,-.44),.045,.007),.03));
    cr=min(cr,smin(cone(q,vec3(0,.36,.10),vec3(0,.58,-.10),.10,.065),cone(q,vec3(0,.58,-.10),vec3(.02,.70,-.36),.065,.010),.04));
    cr+=gr+.014*(noise(a*16.)-.5)+(q.x<0.?.05*smoothstep(.86,.90,a.x+.1*noise(a*9.)):0.);                        // worn, and one tip is broken
    r=pick(r,cr*.85,2.);
    // waist wrap
    vec3 w=p-pe;w=vec3(dot(w,l),w.y,dot(w,f));float an=atan(w.x,w.z);
    float wr=abs(length(w.xz*vec2(1.,1.12))-(.69+.10*max(-w.y,0.)+.025*sin(an*9.)))-.03;
    r=pick(r,smax(wr,max(w.y-.22,-(w.y+.62+.16*cos(an*2.)+.05*sin(an*7.))),.03)*.8,4.);
    // broad blade growing out of the right forearm
    if(T[17].w>.02){vec3 bd=T[17].xyz,sd=normalize(cross(bd,f+vec3(.01,.3,.0))),nn=cross(sd,bd);
        vec3 z=p-mix(T[9].xyz,T[10].xyz,.45);z=vec3(dot(z,nn),dot(z,sd),dot(z,bd));
        float L=T[17].w,y=z.z/L,wd=.36*(1.-smoothstep(.62,1.02,y))*(1.-.25*y)+.02;
        float bl=max(max(abs(z.x)-wd,abs(z.y)-.075*(1.-.85*smoothstep(.2,1.,abs(z.x)/wd))),max(z.z-L,-z.z));
        r=pick(r,bl*.75,3.);}
    return r;}
