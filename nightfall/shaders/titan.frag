in vec3 W;layout(location=0) out vec4 pixel;
uniform mat4 vp;uniform vec3 orthoDir;uniform float ortho;uniform vec4 pool;uniform float sc;
vec3 normalAt(vec3 p){const vec2 e=vec2(1,-1)*.003;
    return normalize(e.xyy*titan(p+e.xyy).x+e.yyx*titan(p+e.yyx).x+e.yxy*titan(p+e.yxy).x+e.xxx*titan(p+e.xxx).x);}
void main(){
    vec3 rd,ro;if(ortho>.5){rd=orthoDir;ro=W/sc-rd*14.;}else{ro=eye/sc;rd=normalize(W-eye);}   // the figure is modelled 1/sc of its real size
    vec3 oc=ro-T[19].xyz;float R=T[19].w,b=dot(oc,rd),h=b*b-dot(oc,oc)+R*R;if(h<0.)discard;
    float t=max(-b-sqrt(h),.02),end=-b+sqrt(h);vec2 hit=vec2(1,0);bool ok=false;int n=pass_==2?90:44;
    for(int i=0;i<n;i++){hit=titan(ro+rd*t);if(hit.x<(pass_==2?.0016:.008)*max(1.,t*.12)){ok=true;break;}t+=hit.x*.80;if(t>end)break;}
    if(!ok&&hit.x>.03)discard;
    vec3 P=ro+rd*t,Q=P*sc;float ds=T[0].w,nz=noise(P*3.1)*.65+noise(P*9.)*.35;
    if(ds>0.&&nz<ds*1.15)discard;
    vec4 clip=vp*vec4(Q,1);gl_FragDepth=clip.z/clip.w*.5+.5;
    if(P.y<-.02)discard;
    if(pass_==0){pixel=vec4(0);return;}
    if(pass_==1&&dot(Q,mplane.xyz)<mplane.w)discard;
    vec3 N=normalAt(P),V=-rd;float vis=meshShadow(Q,N),ao=1.;
    for(int i=1;i<=4;i++){float k=.13*float(i);ao-=(k-titan(P+N*k).x)*(.85/float(i));}ao=clamp(ao,.18,1.);
    vec3 a,em=vec3(0),F0=vec3(.04);float ro2=.55;
    vec3 B=P-T[1].xyz;B=vec3(dot(B,T[4].xyz),dot(B,T[18].xyz),dot(B,T[3].xyz));float ad=T[1].w,sss=0.;     // chest space: marks move with the body
    if(hit.y<1.5){                                                                // ivory over grey over a cold gel that shows where the skin is thin
        float big=noise(B*1.7),mid=noise(B*5.3),fib=noise(B*vec3(34.,7.,34.)),pore=noise(B*71.);
        a=mix(vec3(.50,.465,.40),vec3(.33,.345,.355),smoothstep(.3,.75,big));a=mix(a,vec3(.25,.33,.34),.55*smoothstep(.52,.85,mid));a*=.80+.22*fib+.16*pore;
        vec3 bump=vec3(noise(B*38.)-.5,noise(B*38.+9.)-.5,noise(B*38.+17.)-.5)*.34+vec3(pore-.5,fib-.5,noise(B*66.+5.)-.5)*.22;N=normalize(N+bump);
        ro2=.34+.34*mid+.14*pore;
        float id,id2,c=crack(B.xy*1.5+B.z*1.1+.5*noise(B*3.),id),w0=noise(B*2.2+30.);float ln=smoothstep(.030,.004,c)*smoothstep(.46,.62,w0);a*=1.-.72*ln;    // irregular fractures
        float heal=smoothstep(.075,.03,c)*smoothstep(.46,.30,w0);a=mix(a,vec3(.62,.58,.50)*(.85+.3*fib),heal*.65);ro2=mix(ro2,.25,heal);                      // older ones have closed
        float v0=abs(noise(B*2.6+vec3(0,S*.05,0))-.5),v1=abs(noise(B*5.6+vec3(4.,S*.08,2.))-.5);float vein=smoothstep(.034,.0,v0)*.8+smoothstep(.024,.0,v1)*.5;    // dark channels, creeping
        a=mix(a,vec3(.060,.085,.110),vein*.55*smoothstep(.30,.65,big+.2));sss=.55+.45*(1.-big);a*=mix(.42,1.,smoothstep(.20,.85,ao));
        if(ad>.01){float cp=crack(vec2(B.x*2.6,B.y*2.6+B.z*1.4),id2);float up_=smoothstep(-1.6,-.6,dot(P-T[0].xyz,T[18].xyz))*ad;
            a=mix(a,vec3(.055,.058,.066),up_*step(.35,id2)*.80);F0=mix(F0,vec3(.20,.17,.12),up_*step(.35,id2));ro2=mix(ro2,.30,up_*step(.35,id2));em+=vec3(.95,.40,.10)*smoothstep(.022,.0,cp)*up_*smoothstep(.40,.75,noise(vec3(B.xy*3.,S*2.)));}}   // what it learned
    else if(hit.y<2.5){float g0=noise(P*vec3(9.,30.,9.)),g1=noise(P*46.);a=mix(vec3(.60,.55,.44),vec3(.34,.30,.24),smoothstep(.45,.8,g0))*(.7+.45*g1);a*=mix(.4,1.,smoothstep(.2,.8,ao));N=normalize(N+(vec3(g1,noise(P*46.+7.),noise(P*46.+13.))-.5)*.5);ro2=.5+.25*g1;}
    else if(hit.y<3.5){a=vec3(.10,.105,.115);F0=vec3(.42,.43,.46);ro2=.24+.2*noise(P*vec3(9.,40.,9.));}
    else if(hit.y<4.5){a=vec3(.035,.030,.032)*(.7+.6*noise(P*40.));ro2=.9;}
    else{a=vec3(.004);ro2=.2;em=vec3(1.4,.95,.42)*(.30+.9*ad)*smoothstep(.25,.9,dot(N,T[3].xyz));}
    float wetk=smoothstep(.0,1.,exp(-max(P.y-.1,0.)*1.1))*pool.w;                      // dripping black liquid while it climbs out
    float drip=smoothstep(.35,.62,noise(vec3(P.x*4.,P.y*.9+S*1.6,P.z*4.))+wetk*.75-.25)*pool.w;a=mix(a,vec3(.004,.003,.005),drip);ro2=mix(ro2,.10,drip);
    vec3 c=shade(Q,N,V,a,ro2,F0,ao,vis,.10);
    if(sss>0.){float th=0.;for(int i=1;i<=3;i++){float k=.10*float(i);th+=max(k+titan(P-N*k).x,0.)/k;}th/=3.;                       // light bleeding through: thin flesh glows, thick flesh stays grey
        vec3 back=MOONLIGHT*pow(max(dot(-V,moon),0.),2.)*.5+irradiance(-N)*1.4;c+=vec3(.42,.52,.50)*sss*(th*.55+.10)*back;
        for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-Q;float d2=dot(L,L),w=clamp(1.-d2/(lamp[i].w*lamp[i].w),0.,1.);c+=lampCol[i].rgb*w*w*vec3(.34,.24,.20)*sss*.10*(th+.25)*(max(dot(N,L)/sqrt(d2)+.45,0.))/(d2+1.);}}
    c+=a*pow(1.-max(dot(N,V),0.),3.)*.55*(irradiance(N)*3.+.03);
    if(ds>0.)c+=vec3(5.,.9,9.)*smoothstep(.16,.0,nz-ds*1.15);
    pixel=vec4(fog(c+em,Q),1);}
