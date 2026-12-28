// The two fighters as signed distance fields. U holds 22 vec4 per fighter (see acts.pack).
uniform vec4 U[44];
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-4);}
float cone(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/max(dot(d,d),1e-6),0.,1.);
    return length(q-d*h)-mix(r1,r2,h);}
float rbox(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
mat3 bodyAxes(int o){return mat3(U[o+1].xyz,U[o+2].xyz,U[o+3].xyz);}   // columns: right, up, forward
// world -> squashed, bent body space
vec3 toBody(int o,vec3 p){
    vec3 q=(p-U[o].xyz)*bodyAxes(o);float s=U[o].w,rs=sqrt(s);
    q.y/=s;q.xz*=rs;float k=q.y+.4;k*=abs(k);
    q.x-=U[o+1].w*k;q.z-=U[o+2].w*k;return q;}
float base(int o,vec3 p,float body){                                        // heavy lower half; sits on the ground, tucks in when airborne
    vec3 r=vec3(U[o+20].y,U[o+21].w,U[o+20].y*.95);return smax(smin(body,ell(p-U[o+21].xyz,r),.34),U[o+19].w+.004-p.y,.10);}
float bodyA(vec3 q){float d=ell(q,vec3(.415,.53,.385));
    return smin(d,cone(q,vec3(0,.36,0),vec3(.02,.55,-.09),.17,.07),.22);}
float bodyB(vec3 q){return smin(ell(q,vec3(.600,.475,.535)),cone(q,vec3(0,.28,0),vec3(0,.43,-.05),.20,.09),.25);}
float hornB(int o,vec3 q){float br=U[o+19].x*step(0.,q.x);vec3 f=vec3(abs(q.x),q.yz);
    float d=cone(f,vec3(.33,.30,.02),vec3(.45,.45,-.03),.105,.065);
    return smin(d,cone(f,vec3(.45,.45,-.03),vec3(.48,.57,-.09),.065,.018),.05)+0.*br;}
// Hair is a handful of big tapered locks (two bent cones each), swept up and back.
float lock_(vec3 q,vec3 a,vec3 b,vec3 c,float r){return smin(cone(q,a,b,r,r*.70),cone(q,b,c,r*.70,.007),.035);}
float hairA(int o,vec3 q){
    {float k=max(q.y-.40,0.)*U[o+19].y,r=smoothstep(-.12,.12,q.x);                 // drawn taut to the blue side, whipped back on the red side
     q.x+=k*mix(.85,.30+.22*sin(S*37.+q.y*11.),r);q.z+=k*r*(.55+.2*sin(S*29.));q.y+=k*.35*(1.-r);}
    float k=max(q.y-.42,0.);q.xz-=U[o+18].xz*k*k*1.6;q.x-=.05*k;
    if(q.y<.22)return .22-q.y+.05;
    vec3 f=vec3(abs(q.x),q.yz);
    float d=lock_(q,vec3(0,.45,.05),vec3(.01,.74,-.05),vec3(.03,.95,-.25),.135);
    d=smin(d,lock_(f,vec3(.14,.41,.05),vec3(.22,.65,-.04),vec3(.30,.83,-.21),.115),.022);
    d=smin(d,lock_(f,vec3(.25,.31,-.05),vec3(.36,.49,-.16),vec3(.46,.61,-.33),.10),.022);
    d=smin(d,lock_(q,vec3(-.05,.45,.17),vec3(-.05,.62,.19),vec3(-.12,.77,.10),.085),.022);
    d=smin(d,lock_(f,vec3(.09,.37,-.20),vec3(.17,.50,-.36),vec3(.27,.50,-.55),.115),.022);
    d=smin(d,lock_(q,vec3(0,.40,-.20),vec3(.01,.63,-.33),vec3(.02,.76,-.52),.12),.022);
    return d;}
float hairB(int o,vec3 q){
    float k=max(q.y-.36,0.);q.xz-=U[o+18].xz*k*k*1.6;
    if(q.y<.14)return .14-q.y+.05;
    vec3 f=vec3(abs(q.x),q.yz);
    float d=lock_(q,vec3(0,.42,.15),vec3(0,.60,.00),vec3(0,.66,-.24),.115);
    d=smin(d,lock_(f,vec3(.15,.38,.13),vec3(.18,.55,-.03),vec3(.21,.58,-.28),.105),.02);
    d=smin(d,lock_(f,vec3(.09,.38,-.12),vec3(.13,.50,-.34),vec3(.18,.44,-.56),.12),.02);
    d=smin(d,lock_(q,vec3(0,.40,-.12),vec3(0,.57,-.30),vec3(0,.56,-.55),.11),.02);
    d=smin(d,lock_(f,vec3(.24,.30,-.14),vec3(.28,.42,-.33),vec3(.33,.40,-.53),.105),.02);
    return d;}

// x = distance, y = material: 1 gel 2 jacket 3 coat 4 boot 5 sole 6 crust 7 belt 8 fist gel 9 trim 10 hair A 11 blindfold 12 hair B
vec2 pick(vec2 a,float d,float m){return d<a.x?vec2(d,m):a;}
vec2 fighter(int w,vec3 p){
    int o=w*22;
    float reach=length(p-U[o].xyz)-U[o+20].x;                               // cheap bounding sphere
    if(reach>.35)return vec2(reach,0.);
    vec3 q=toBody(o,p);bool A=w==0;
    float body=base(o,p,A?bodyA(q):bodyB(q)),armR=A?.082:.118,fist=A?.128:.19;
    // limbs live in world space so contacts stay exact
    float arms=1e3,hands=1e3,sleeve=1e3,legs=1e3,cuff=1e3;                 // pseudopods exist only while they are extended
    for(int k=0;k<2;k++){
        int a=o+4+k*3;float ext=U[a].w;if(ext>.01){float fist=fist*mix(.45,1.,ext),armR=armR*mix(.6,1.,ext);vec3 s=U[a].xyz,e=U[a+1].xyz,h=U[a+2].xyz;float open=U[a+2].w;
        float up=cone(p,s-(e-s)*.12,e,armR*(A?2.05:1.45),armR*.66),fo=cone(p,e,h,armR*.66,armR*1.02);          // drawn out of the body: heavy root, thin middle, mass gathering again at the palm
        float arm=smin(up,fo,.11),gr=clamp(ext,0.,1.);vec3 at_=gr<.5?mix(s,e,gr*2.):mix(e,h,gr*2.-1.);arm=smin(arm,length(p-at_)-armR*(.2+4.2*gr*(1.-gr)),.12);
        arm+=armR*.07*sin(dot(p-s,normalize(h-s+1e-4))*34.-S*13.)*smoothstep(.0,.3,length(p-s));arms=min(arms,arm);
        float sg=U[a+1].w,pt=clamp(sg,0.,1.),cx=clamp(sg-1.,0.,1.),cl=clamp(-sg,0.,1.);   // 0..1 two fingers, ..2 crossed, -1 palms together
        open=mix(open,0.,pt);open=mix(open,1.,cl);
        vec3 ax=normalize(mix(h-e,U[o+2].xyz*length(h-e),max(cx,cl)*.96));
        vec3 sd=normalize(cross(ax,mix(vec3(0,1,0)+.01,U[o+3].xyz,max(cx,cl))));if(cl>.5)sd=normalize(cross(sd,ax));vec3 v=p-h-ax*fist*.35;
        vec3 l=vec3(dot(v,sd),dot(v,cross(sd,ax)),dot(v,ax));
        float hd=ell(l,fist*vec3(.92,.86,1.)*mix(vec3(1),vec3(1.12,.62,1.2),open));
        float kn=1e3;                                                       // four stubby fingers
        for(int f=0;f<4;f++){float x=(float(f)-1.5)*.42*fist;
            bool two=f==1||f==2;float t=two?pt:0.,sx=f==1?1.:-1.;
            vec3 tip=mix(vec3(x*(1.+.5*open),mix(-.34,.1,open)*fist,mix(.86,1.75,open)*fist),vec3(x*.8+sx*cx*.62*fist,sx*cx*.20*fist,2.55*fist),t);
            kn=min(kn,cone(l,vec3(x,.12*fist*(1.-t),.72*fist),tip,mix(.27,.235,t)*fist,mix(.22,.17,t)*fist));}
        hd=smin(hd,kn,.022);
        float side=k==0?1.:-1.;
        hd=smin(hd,cone(l,vec3(side*.7*fist,0,0),vec3(side*mix(.72,1.25,open)*fist,.32*fist,.72*fist),.30*fist,.22*fist),.03);
        hands=min(hands,hd);
        vec3 m=mix(e,h,.62);
        sleeve=min(sleeve,smin(cone(p,s,e,armR*2.10,armR*1.40),cone(p,e,m,armR*1.46,armR*1.42),.04));
        cuff=min(cuff,cone(p,mix(e,h,.58),mix(e,h,.66),armR*1.58,armR*1.58));
        }
        int g=o+10+k*3;float kick=U[g].w;if(kick>.01){                      // whip-like tentacle for low strikes
            float lr=(A?.13:.17)*mix(.5,1.,kick);vec3 tp=U[g+2].xyz;
            legs=min(legs,smin(smin(cone(p,U[g].xyz,U[g+1].xyz,lr*1.25,lr*.8),cone(p,U[g+1].xyz,tp,lr*.8,lr*.62),.06),length(p-tp)-lr*1.12,.09));}
    }
    vec2 r;
    float shell=abs(body-.034)-.013;
    if(A){
        float gel=smin(smin(body,arms,.17),legs,.07);
        r=vec2(gel,1.);r=pick(r,hands,8.);
        if(U[o+17].y>.5){                                                   // short jacket
            float open=.035+.32*smoothstep(-.26,.10,q.y);
            float front=max(abs(q.x)-open,-q.z);
            float te=U[o+19].y*smoothstep(-.12,-.42,q.y),rd=smoothstep(-.2,.2,q.x);     // hem sucked flat on one side, billowing on the other
            float sh2=abs(body-.034-te*mix(.015,.085+.03*sin(S*33.+q.z*14.),rd))-.013;
            float j=max(max(sh2,q.y+.035),-(q.y+.45+te*.10*rd));
            float rr=length(q.xz*vec2(1.,1.07)),rc=.425+.20*(q.y+.05);
            float col=max(abs(rr-rc)-.014,abs(q.y+.0)-.072)*.85;            // stand collar
            j=smin(j,col,.02);j=smax(j,-front,.02);
            j=smin(j,max(sleeve,-(arms+.012)),.05);
            r=pick(r,j*.9,2.);r=pick(r,cuff,9.);
        }
        r=pick(r,smin(hairA(o,q),max(body-.020,(.350-q.y+.36*q.z)*.8),.03),10.);
        float m=U[o+20].z;                                                  // blindfold: 0 worn as a headband, 1 over the eyes
        float bandY=q.y-mix(.335,.120,m)-.10*(q.z-.25)*(1.-m)*-.6;
        r=pick(r,max(abs(body-.022)-.012,abs(bandY)-mix(.034,.140,m)*mix(.55,1.,smoothstep(-.25,.25,q.z)))*.9,11.);
        float mt=U[3].w;if(mt>.01){vec3 s=U[29].xyz,e=U[30].xyz,h=U[31].xyz;float hole=min(cone(p,s,e,.05,.24*mt),cone(p,e,h+(h-e)*.9,.24*mt,.27*mt));                // it stops being solid exactly where the arm wants to be
            r.x=smax(r.x,-hole+.02*sin(length(p-e)*30.-S*20.),.10);}
    }else{
        float gel=smin(smin(body,arms,.14),legs,.08);
        r=vec2(gel,1.);r=pick(r,hands,8.);r=pick(r,max(hornB(o,q),q.x>0.?q.y-mix(9.,.44+.05*sin(q.x*60.),step(.5,U[o+19].x)):-1.),6.);r=pick(r,smin(hairB(o,q),max(body-.018,(.375-q.y+.36*q.z+.25*abs(q.x))*.8),.03),12.);
        // sleeveless long coat: bodice + skirt that lags behind the body
        float open=.05+.42*smoothstep(-.25,-.03,q.y)+.62*smoothstep(-.18,-.75,q.y);
        float front=max(abs(q.x)-open,-q.z);
        float bod=max(max(shell-.004,q.y+.07),-(q.y+.34));
        float k=clamp((-.22-q.y)/.66,0.,1.);
        vec3 c=q;c.xz-=U[o+18].xz*k*k;                                      // skirt lags, but never cuts into the gel
        float ang=atan(c.x,c.z);
        float fold=.020*k*sin(ang*11.+1.3*sin(ang*3.));
        float skirt=max(abs(mix(body,base(o,p,bodyB(c)),.0)-(.036+.085*k+fold)+dot(normalize(q.xz+1e-4),U[o+18].xz)*-k*k*.6)-.013,max(q.y+.20,-(q.y+.63-U[o+19].x*(.20+.16*sin(ang*2.+1.)+.07*sin(ang*13.))+.05*sin(ang*7.)+.03*sin(ang*17.))))*.72;
        float coat=smax(smin(bod,skirt,.05),-front,.03);
        float rr=length(q.xz*vec2(1.,1.12)),rc=.625+.42*(q.y+.10);
        coat=smin(coat,smax(max(abs(rr-rc)-.017,abs(q.y+.065)-.060)*.8,-front,.02),.02);
        r=pick(r,coat,3.);
        float belt=max(abs(body-.056)-.018,abs(q.y+.205)-.042)*.8;
        r=pick(r,belt,7.);
    }
    return r;}
vec2 fighters(vec3 p){vec2 a=fighter(0,p),b=fighter(1,p);return a.x<b.x?a:b;}
// Soft shadow / occlusion queries used by the ground and by the fighters themselves.
bool nearBody(vec3 P,float r){return min(length(P-U[0].xyz),length(P-U[22].xyz))<r;}
float sdfShadow(vec3 P,vec3 L,float far){
    if(!nearBody(P,far))return 1.;
    float t=.05,s=1.;for(int i=0;i<18;i++){float d=fighters(P+L*t).x;s=min(s,9.*d/t);if(s<.02||t>far)break;t+=clamp(d,.05,.6);}
    return clamp(s,0.,1.);}
float sdfAO(vec3 P,vec3 N){
    if(!nearBody(P,2.6))return 1.;
    float o=0.,k=1.;for(int i=1;i<=4;i++){float h=.10*float(i);o+=(h-fighters(P+N*h).x)*k;k*=.62;}
    return clamp(1.-1.5*o,.12,1.);}
