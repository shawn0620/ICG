in vec3 P,N,L;flat in vec3 half_;flat in vec4 C;flat in vec3 O_;flat in float part;flat in float melt;
layout(location=0) out vec4 pixel;
uniform sampler2D mirrorTex;uniform vec2 resolution;
uniform sampler2D facadeMap;            // WFC module ids
uniform vec4 quake;                     // origin.xyz, start time of the window-breaking wave
uniform vec4 crater[8];uniform vec4 craterB[8];  // xz,radius,time | kind,glow,-,-
uniform vec4 fuse;                      // shock line on the road: x0,x1,z,start
uniform float clock_;
uniform vec4 cutPlane[6];               // y = x + dot(yz,(P.xz)) for the severed buildings
uniform vec4 realm;                     // B's open realm: centre xz, radius, strength
uniform float cutT;                     // story time of the first cut in the road
uniform vec4 pool;                      // black liquid: centre xz, radius, opacity
uniform vec4 lane;                      // violet path: origin xz, direction xz
uniform vec4 lane2;                     // how far it has reached, half width, age of glow, bite radius
uniform float carve;
uniform float rainK,rainT;               // falling now? | the rain's own clock
uniform float laneY;                    // height of the violet path's axis
uniform vec4 hole[6];uniform float holeT[6];   // walls somebody was thrown through: centre, radius | start
uniform vec4 scar;uniform float scarGlow;      // the final crater: centre, radius
uniform vec4 wave;                      // window-breaking wave: speed, reach, share of panes, -
uniform float wall_;                    // 1 while the mirror pass belongs to a facade
// distance from the violet path's axis; negative means the material no longer exists
uniform float level;                    // how far the final wave has travelled: everything behind it is cut down to stumps
float bite(vec3 p){vec2 d=p.xz-lane.xy;float l=dot(d,lane.zw),k=clamp(l,0.,lane2.x);vec3 q=vec3(p.x-lane.x-lane.z*k,p.y-laneY,p.z-lane.y-lane.w*k);
    float R=mix(1.3,lane2.w,smoothstep(8.,15.,k))+.55*(noise(p*1.6)-.5)+.9*(noise(p*.55)-.5);float a=length(q)-R;if(lane2.x<8.)a=99.;
    if(scar.w>0.)a=min(a,length((p-scar.xyz)*vec3(1.,.72,1.))-scar.w*(.80+.40*noise(p*.045))+7.*(noise(p*.21)-.5)+2.*(noise(p*.9)-.5));
    if(level>0.){float r=length(p.xz-scar.xz),h=hash(O_.xz*.41),H=4.+.17*max(r-60.,0.)*(.45+1.1*h*h)+5.*(noise(vec3(p.xz*.32,h*9.))-.5)+2.*(noise(vec3(p.xz*1.3,h*5.))-.5);   // towers snap off as the wave passes
        H=mix(320.,H,smoothstep(0.,260.,level-r));a=min(a,(H-p.y)*(r<780.?1.:0.)+(r<780.?0.:99.));}
    return a;}

// Interior mapping: intersect the view ray with an imaginary room behind each window.
vec3 room(vec2 uv,vec2 size,vec3 rd,float seed,out float lit){
    float depth=4.2+2.*hash(seed+4.);
    lit=step(.60,hash(seed))*(.35+.65*hash(seed+1.));
    vec3 ro=vec3(uv*size,0.),inv=1./(rd+1e-5);
    vec3 far=max((vec3(0)-ro)*inv,(vec3(size,depth)-ro)*inv);
    float t=min(far.x,min(far.y,far.z));vec3 p=ro+rd*t,q=p/vec3(size,depth);
    vec3 warm=mix(vec3(1.,.70,.40),vec3(.62,.82,1.),step(.62,hash(seed+2.)));
    vec3 wall=mix(vec3(.34,.32,.30),vec3(.20,.25,.30),hash(seed+3.)),c;
    if(t==far.z){c=wall;vec2 f=abs(q.xy-vec2(.3+.4*hash(seed+5.),.58));     // back wall: picture, shelf
        c=mix(c,vec3(.10,.09,.12),step(max(f.x*1.2,f.y*2.),.17));c*=1.-.6*step(q.y,.34)*step(.55,hash(vec2(floor(q.x*7.),seed)));}
    else if(t==far.y)c=rd.y>0.?vec3(.45)+3.2*step(length(fract(q.xz*vec2(2.,3.))-.5),.16)*lit:vec3(.13,.10,.08);
    else c=wall*(.75+.25*q.z);
    float tf=(depth*(.35+.3*hash(seed+6.)))*inv.z;                          // one furniture card in mid-room
    if(tf>0.&&tf<t){vec2 f=(ro+rd*tf).xy/size;float top=.24+.22*hash(vec2(floor(f.x*5.),seed));
        if(f.y<top&&f.x>.08&&f.x<.92)c=vec3(.035,.035,.042);
        float man=length((f-vec2(.25+.5*hash(seed+8.),.44))*vec2(size.x/size.y,1.));if(hash(seed+7.)>.8&&man<.07)c=vec3(.03);}
    float fall=.35+.65*exp(-1.4*length(q-vec3(.5,1.,.45)));
    float curtain=step(hash(seed+9.)*.5,.18)*step(abs(uv.x-.5),.5)*step(.32,abs(uv.x-.5));
    c=mix(c,wall*.8,curtain);
    return c*warm*fall*(lit*1.25+.012);}

// Outer walls. Every lot draws one of five finishes; each returns albedo, roughness and a height field whose slope bends the normal.
float tri(float x){return abs(fract(x)-.5)*2.;}
float jointAA(float d,float w,float fw){return smoothstep(w+fw,w-fw*.5,d);}                          // filtered line: never narrower than a pixel
struct Wall{vec3 a;float r;float h;};
Wall finish(vec2 u,float lot,vec3 tint,float px){
    Wall w;float t=hash(lot*5.),d1=noise(u*3.1+lot*9.),d2=noise(u*17.+lot*5.),d3=noise(u*71.);w.h=0.;
    if(t<.30){                                                        // hand-laid brick, soot-darkened, pointing half gone
        vec2 b=u/vec2(.225,.075);float row=floor(b.y);b.x+=.5*mod(row,2.);vec2 id=floor(b),e=(.5-abs(fract(b)-.5))*vec2(.225,.075);float vis_=smoothstep(.060,.012,px);
        float m=jointAA(min(e.x,e.y)+.0025*(d3-.5),.0055,px);float k=hash(id+lot*31.);
        vec3 c=mix(vec3(.205,.088,.058),vec3(.135,.062,.048),k);c=mix(c,vec3(.24,.155,.10),step(.86,hash(id+7.)));c=mix(c,vec3(.050,.040,.038),step(.92,hash(id+3.)));c*=.72+.35*d2+.25*d3;
        w.a=mix(mix(vec3(.165,.080,.058)*(.8+.4*d1),c,vis_),vec3(.15,.143,.13)*(.7+.5*d2),m*.85*vis_);w.r=.80-.10*k;w.h=(-m*.006+.0025*d2+.0018*k)*vis_;}
    else if(t<.52){                                                   // glazed mosaic tile, some lost, some replaced
        vec2 b=u/vec2(.095,.048);vec2 id=floor(b),e=(.5-abs(fract(b)-.5))*vec2(.095,.048);float vis_=smoothstep(.035,.007,px),m=jointAA(min(e.x,e.y),.0032,px),k=hash(id+lot*3.),gone=step(.965+.03*step(d1,.6),hash(id+11.))*vis_;
        vec3 c=mix(vec3(.30,.275,.235),mix(vec3(.17,.20,.205),vec3(.27,.20,.155),hash(lot*17.)),step(.45,hash(lot*8.)));w.a=c*mix(1.,.80+.38*k,vis_)*(.85+.25*d1);w.a=mix(w.a,vec3(.10,.095,.088),max(m*.75*vis_,gone));w.r=mix(.27+.14*k,.85,max(m*vis_,gone));w.h=(-m*.0025-gone*.005+.0016*(k-.5))*vis_;}
    else if(t<.74){                                                   // board-marked concrete: tie holes, day joints, honeycombing
        vec2 q=u/vec2(1.8,.9),e=(.5-abs(fract(q)-.5))*vec2(1.8,.9),h=(abs(fract(q)-.5)-vec2(.30,.24))*vec2(1.8,.9);float board=noise(vec2(u.x*1.1,floor(u.y/.15)*7.3)),hole=smoothstep(.030+px,.018,length(h)),m=jointAA(min(e.x,e.y),.006,px),bug=smoothstep(.74,.82,noise(u*37.))*smoothstep(.02,.004,px);
        w.a=mix(vec3(.225,.222,.212),vec3(.165,.168,.168),hash(lot*3.))*(.74+.22*board+.24*d1+.14*d3);w.a*=1.-.55*m-.6*hole-.45*bug;w.a=mix(w.a,vec3(.29,.285,.27),.35*smoothstep(.62,.78,noise(u*vec2(1.3,.5)+4.)));w.r=.86-.12*board;w.h=-m*.006-hole*.012-bug*.003+.0022*board+.0016*d2;}
    else if(t<.90){                                                   // painted render: hairline cracks, damp, flakes down to the grey coat
        float id,c0=crack(u*.55+.35*vec2(noise(u*1.7),noise(u*1.7+5.)),id),line=smoothstep(.010+px,.0,c0)*smoothstep(.45,.62,noise(u*.35+lot*7.)),peel=smoothstep(.66,.69,noise(u*.9+lot*3.)*.72+.28*d2);
        vec3 c=mix(vec3(.30,.27,.215),mix(vec3(.17,.215,.215),vec3(.29,.205,.165),hash(lot*12.)),step(.4,hash(lot*6.)));w.a=mix(c*(.82+.25*d1+.10*d3),vec3(.17,.165,.155)*(.7+.5*d2),peel);w.a*=1.-.7*line;w.r=mix(.72,.9,peel);w.h=-line*.004-peel*.005+.0018*d3+.0014*d2;}
    else{                                                             // coated metal panels with screws and oil-canning
        vec2 q=u/vec2(1.2,2.4),e=(.5-abs(fract(q)-.5))*vec2(1.2,2.4);float m=jointAA(min(e.x,e.y),.009,px),sc=smoothstep(.013+px,.006,length(vec2(e.x-.045,mod(u.y,.4)-.2))),k=hash(floor(q)+lot);
        w.a=mix(vec3(.135,.145,.155),vec3(.21,.205,.195),hash(lot*4.))*(.86+.18*k+.08*d1);w.a*=1.-.8*m;w.a=mix(w.a,vec3(.12,.060,.030),smoothstep(.70,.82,d1)*smoothstep(.10,.0,e.y)*.8);w.r=.36+.14*d1;w.h=-m*.010+sc*.003+.010*noise(u*1.1+k*9.);}
    w.a*=.72+.55*tint.b/.12*.5;return w;}

vec3 facade(vec3 V,float vis,out vec3 emit){
    emit=vec3(0);vec3 n=N;
    if(abs(n.y)>.5){float g=noise(P.xz*.7),pool_=smoothstep(.55,.68,fbm(P.xz*.33+O_.xz));vec2 q=abs(fract(P.xz/vec2(1.,6.))-.5);float seam=smoothstep(.485,.497,max(q.x,q.y));                 // bitumen roof: laps, gravel, standing water
        vec3 a=vec3(.052,.054,.058)*(.6+.6*g+.4*noise(P.xz*31.))*(1.-.5*seam);return shade(P,normalize(n+(1.-pool_)*.25*(vec3(noise(P*29.),.5,noise(P*29.+7.))-.5)),V,mix(a,a*.35,pool_),mix(.85,.10,pool_),vec3(.04),1.,vis,0.);}
    bool xf=abs(n.x)>.5;
    float along=xf?-n.x*P.z:n.z*P.x,seed=hash(O_.xz+(xf?n.x:n.z*3.));
    vec3 tang=xf?vec3(0,0,-n.x):vec3(n.z,0,0);
    float org=xf?-n.x*O_.z-half_.z:n.z*O_.x-half_.x,wid=2.*(xf?half_.z:half_.x),lot=hash(O_.xz*.73);bool lob=abs(O_.x-20.)<1.&&abs(O_.z+20.)<1.;
    float cols=floor(wid/(lob?3.1:mix(2.1,4.4,lot))),cw=wid/cols,x=(along-org)/cw,fh=lob?3.5:mix(3.0,4.3,hash(lot*7.));                 // every building has its own bay width and storey height
    float fl=P.y<5.2?P.y/5.2-1.:(P.y-5.2)/fh;vec2 id=vec2(floor(x),floor(fl)),f=vec2(fract(x),fract(fl));
    vec2 size=vec2(cw,P.y<5.2?5.2:fh);
    int k=int(texelFetch(facadeMap,ivec2(mod(id+vec2(floor(seed*41.),floor(seed*17.)),48.)),0).r*255.+.5);
    if(id.y<0.)k=1;
    vec4 w=k==1?vec4(.035,.03,.965,.97):k==2?vec4(.14,.30,.86,.93):k==3?vec4(2.):k==4?vec4(.36,.0,.64,1.):k==5?vec4(.05,.20,.95,.80):vec4(.15,.24,.85,.86);
    float dist=length(P-eye),near=smoothstep(75.,18.,dist),px=max(length(dFdx(P)),length(dFdy(P)))*.6,vn=max(dot(V,n),.02);
    vec2 u=vec2(along,P.y),ray=vec2(dot(-V,tang),-V.y)/vn;                                           // metres sideways per metre into the wall
    // --- true depth: the view ray enters the opening and meets either a reveal or the glass behind it
    float D=k==1?.09:k==4?.16:mix(.20,.38,hash(lot*21.));vec2 g=(f-w.xy)/(w.zw-w.xy);bool open=all(greaterThan(g,vec2(0)))&&all(lessThan(g,vec2(1)));
    vec2 opn=(w.zw-w.xy)*size,o=g*opn,tw=vec2(ray.x>0.?(opn.x-o.x)/max(ray.x,1e-4):-o.x/min(ray.x,-1e-4),ray.y>0.?(opn.y-o.y)/max(ray.y,1e-4):-o.y/min(ray.y,-1e-4));
    float rs=seed*97.+dot(id,vec2(13.7,31.3));vec3 col;
    Wall wl=finish(u,lot,C.rgb,px);
    {float e=max(px,.0022);vec2 dh=vec2(finish(u+vec2(e,0),lot,C.rgb,px).h,finish(u+vec2(0,e),lot,C.rgb,px).h)-wl.h;n=normalize(n-(tang*dh.x+vec3(0,1,0)*dh.y)/e*.9*near);}
    // --- weather: runs start at sills and slab edges, moss and splash at the foot, a wet film where rain is blown in
    float sillD=max(0.,(w.y-f.y)*size.y),under=k==3||k==4?0.:step(f.y,w.y)*step(w.x-.03,f.x)*step(f.x,w.z+.03);
    float run=noise(vec2(along*11.,P.y*.35+lot*30.)),run2=noise(vec2(along*2.7,P.y*.12+lot*11.)),ends=exp(-abs(f.x-w.x)*size.x*7.)+exp(-abs(f.x-w.z)*size.x*7.);
    float soot=under*exp(-sillD*.9)*(.30+.9*smoothstep(.45,.80,run)+.55*ends)+.50*smoothstep(.50,.92,run2);
    float foot=smoothstep(2.6,.0,P.y+1.2*noise(vec2(along*1.3,3.)));vec3 wallC=wl.a*(1.-.62*clamp(soot,0.,1.));wallC=mix(wallC,vec3(.055,.056,.044)*(.6+.8*noise(u*6.)),.65*foot);
    wallC=mix(wallC,vec3(.115,.055,.026),.55*smoothstep(.72,.86,noise(vec2(along*5.,P.y*.22+7.)))*smoothstep(.55,.75,noise(u*.5+9.)));                         // rust bleeding from hidden steel
    float wetw=smoothstep(.55,.85,run)*.6+.5*foot;float rw=mix(wl.r,.16,wetw*.65);wallC*=1.-.35*wetw;
    vec3 cen=P+tang*(.5-f.x)*cw+vec3(0,(.5-f.y)*size.y,0);
    float bt=quake.w+length(cen-quake.xyz)/wave.x;bool broken=S>bt&&length(cen-quake.xyz)<wave.y&&hash(rs+.7)<wave.z;float live=lightOn(P,.93+.14*hash(rs+2.));
    if(open&&min(tw.x,tw.y)<D){                                                                     // the ray ends on the side of the opening
        float u_=min(tw.x,tw.y)/D;bool sd=tw.x<tw.y;vec3 m=sd?-tang*sign(ray.x):vec3(0,-sign(ray.y),0);bool sill=!sd&&ray.y<0.;
        vec3 a=sill?vec3(.20,.198,.19)*(.6+.6*noise(u*9.)):wallC*.9;col=shade(P,normalize(m+n*.25),V,a,sill?.42:.8,vec3(.04),mix(.80,.30,u_),vis*(1.-.7*u_),0.);
        float litw=step(.60,hash(rs));col+=a*litw*live*vec3(1.,.74,.48)*.10*u_;}
    else if(open){
        g=(o+ray*D)/opn;f=w.xy+g*(w.zw-w.xy);
        vec3 rd=vec3(dot(-V,tang),-V.y,dot(V,N));float lit;
        vec3 inside=room(f,size,normalize(rd),rs,lit);
        if(id.y<0.)inside*=.35;
        float bl=hash(rs+3.1);if(bl>.45){float drop=bl>.8?.0:.25+.6*hash(rs+4.4),sl=fract(g.y*(id.y<0.?40.:26.));float bd=step(drop,g.y);         // blinds at their own height, some tilted open
            vec3 slat=vec3(.40,.39,.35)*(.35+.65*sl)*(.10+.75*lit)*mix(vec3(1.,.74,.48),vec3(.72,.86,1.),step(.6,hash(rs+2.)));inside=mix(inside,slat,bd*mix(.55,.93,step(.62,hash(rs+8.)))*mix(1.,step(.12,sl),near));}
        else if(bl<.16){float fold_=.5+.5*sin(g.x*opn.x*38.+3.*noise(vec2(g.x*9.,g.y*1.5)));float open_=.18+.5*hash(rs+6.1);float cv=smoothstep(open_-.02,open_+.02,abs(g.x-.5)*2.);                       // drawn curtains with folds
            inside=mix(inside,mix(vec3(.34,.29,.22),vec3(.20,.24,.27),hash(rs+9.))*(.35+.65*fold_)*(.08+.6*lit)*vec3(1.,.80,.58),cv*.94);}
        inside*=mix(.03,1.,live)*(.35+1.1*pow(hash(rs+5.7),1.6));
        vec2 fr=min(g,1.-g)*opn;float frame=smoothstep(.062,.052,min(fr.x,fr.y));float split=k==1?abs(g.x-.5)*opn.x:k==0?abs(g.x-.5)*opn.x:9.,tr=k==1&&id.y>=0.?abs(g.y-.30)*opn.y:9.;
        frame=max(frame,max(smoothstep(.034,.024,split),smoothstep(.034,.024,tr)));
        vec2 pane=vec2(step(.5,g.x),step(.30,g.y));vec2 tilt=(vec2(hash(rs+pane.x*3.+pane.y*5.),hash(rs+pane.x*7.+pane.y+2.))-.5)*.022;                                             // no two panes hang quite alike
        vec3 gn=normalize(N+tang*tilt.x+vec3(0,tilt.y,0)+.006*(vec3(noise(P*.9+rs),noise(P*.9+rs+4.),noise(P*.9+rs+8.))-.5)),r=reflect(-V,gn);
        float fs=.045+.955*pow(1.-max(dot(gn,V),0.),5.);
        float jag=0.;
        if(broken){float ci;float cr=crack(g*vec2(4.,4.)+rs,ci);vec2 e=abs(g-.5)*2.;
            jag=step(.80+.32*(ci-.5),max(e.x,e.y));fs*=jag;inside*=.8+.35*jag;inside+=envSpec(r,0.3)*jag*.25*smoothstep(.06,.0,cr);}
        float dirt=smoothstep(.45,.95,noise(vec2(along*3.,P.y*.5)))*.5+.35*smoothstep(.18,.0,g.y)*noise(vec2(along*7.,2.));
        vec2 dc=vec2(along*17.,P.y*9.);float dh=hash(floor(dc)+rs),drop_=near*smoothstep(.16,.05,length(fract(dc)-.3-.4*vec2(hash(floor(dc)+2.),hash(floor(dc)+5.))))*step(.62,dh);                              // rain beads on the pane
        vec3 rf=envSpec(normalize(r+drop_*.6*vec3(0,-1,0)),.03+.25*dirt)*fs*1.7;inside*=1.-.45*dirt;inside+=drop_*(envSpec(vec3(0,1,0),.3)*.5+inside*.5);
        if(wall_>.5&&pass_==2&&abs(dot(P,mplane.xyz)-mplane.w)<.05){rf=texture(mirrorTex,gl_FragCoord.xy/resolution+.003*(vec2(noise(P.yz*.9+rs),noise(P.xy*.9+rs))-.5)).rgb*max(fs,.92);inside*=.07;}
        col=inside+rf;
        float shd=smoothstep(.0,.30,fr.x)*smoothstep(-.02,.42,opn.y*(1.-g.y));col*=mix(1.,.30+.70*shd,near);                                            // the lintel and jambs keep the edges dark
        vec2 fd=g-.5;vec3 fc=mix(vec3(.035,.036,.04),mix(vec3(.30,.30,.29),vec3(.10,.065,.045),step(.6,hash(lot*15.))),step(.45,hash(lot*14.)));
        col=mix(col,shade(P,normalize(N+(tang*sign(fd.x)*step(fr.x,fr.y)+vec3(0,sign(fd.y),0)*step(fr.y,fr.x))*.45),V,fc*(.7+.4*noise(u*13.)),.35,vec3(.10),.7,vis*.7,0.),frame);
        if(k==5){float tube=smoothstep(.10,.02,abs(g.y-.08));emit=mix(vec3(.1,.8,1.2),vec3(1.3,.3,.12),step(.5,hash(rs)))*tube*2.*live;}
    }else{
        vec3 m=n;float ao=1.;
        if(k==3){float s=fract(f.y*9.);m=normalize(n+vec3(0,(s-.5)*1.5,0));wallC*=.40+.65*s;rw=.5;}
        if(k==4){float s=fract(f.x*4.);wallC*=.55+.55*smoothstep(.05,.2,s)*smoothstep(1.,.85,s);}
        float lip=(w.y-f.y)*size.y;bool hasSill=k==0||k==2||k==5;                                                                   // projecting stone sill: lit top edge, hard shadow below
        if(hasSill&&f.x>w.x-.06/size.x&&f.x<w.z+.06/size.x){if(lip>0.&&lip<.085){wallC=vec3(.27,.265,.25)*(.65+.5*noise(u*8.));m=normalize(N+vec3(0,.55*smoothstep(.05,.0,lip),0));rw=.5;}else if(lip>=.085)ao*=.38+.62*smoothstep(.085,.42,lip);}
        float slab=(1.-f.y)*size.y,sl2=f.y*size.y;if(slab<.16){wallC=mix(wallC,vec3(.21,.207,.20)*(.6+.5*noise(u*5.)),.7);m=normalize(m+vec3(0,.35*smoothstep(.10,.16,slab),0));}ao*=1.-.45*smoothstep(.45,.16,slab)*step(.16,slab);
        float jamb=min(abs(f.x-w.x),abs(f.x-w.z))*size.x;if(k!=3)ao*=1.-.18*smoothstep(.10,.0,jamb)*step(w.y,f.y);
        m=normalize(m+near*.16*(vec3(noise(P*43.),noise(P*43.+5.),noise(P*43.+9.))-.5));col=shade(P,m,V,wallC*mix(1.,ao,.75),clamp(rw,.12,.95),vec3(.04),ao,vis*mix(.45,1.,ao),0.);}
    return col;}

// Skyline towers: the same window rhythm without interiors; fades to an average before it can shimmer.
vec3 tower(vec3 V,float vis){
    vec3 n=N;if(abs(n.y)>.5)return shade(P,n,V,vec3(.045,.048,.055)*(.6+.8*noise(P.xz*.6)),.85,vec3(.04),1.,vis,0.);
    bool xf=abs(n.x)>.5;float s=hash(O_.xz*.37),along=xf?P.z:P.x;vec2 cell=vec2(2.6+1.8*hash(s*9.),3.5),g=vec2(along,P.y)/cell,id=floor(g),f=fract(g);
    float fw=max(fwidth(g.x),fwidth(g.y)),nr=smoothstep(.35,.05,fw);vec3 tang=xf?vec3(0,0,1):vec3(1,0,0);vec2 ray=vec2(dot(-V,tang),-V.y)/max(dot(V,n),.05);
    bool band=hash(s*13.)>.62;vec2 hw=band?vec2(.50,.30):vec2(.40,.34);vec2 f2=f+ray*.24/cell*nr;                                     // windows sit back in the wall here too
    vec2 e=abs(f-.5),e2=abs(f2-.5);float w=smoothstep(hw.x+fw,hw.x-fw,band?0.:e.x)*smoothstep(hw.y+fw,hw.y-fw,e.y),gl=w*mix(1.,step(e2.x,band?9.:hw.x)*step(e2.y,hw.y),nr);
    float on=step(.70-.12*hash(s*3.),hash(id+s*91.+(xf?7.:0.)))*(.4+.8*hash(id+s*17.));
    vec3 warm=mix(vec3(1.,.70,.40),vec3(.60,.80,1.),step(.62,hash(id*1.3+s)));
    float part_=mix(1.,(.55+.45*step(hash(id+5.)*.7,f2.y))*(1.-.75*smoothstep(.03,.01,abs(f2.x-.5))),nr);
    float lit=mix(on*gl*part_,.16,smoothstep(.45,1.1,fw))*lightOn(P,.92+.16*hash(id+3.));
    float st=noise(vec2(along*1.6,P.y*.05+s*20.)),slab=smoothstep(.06+fw,.03,f.y)+smoothstep(.94-fw,.97,f.y);vec3 wall=C.rgb*mix(vec3(1.25,1.12,.96),vec3(.90,1.,1.10),hash(s*23.))*(.70+.55*st)*(1.+.35*slab*nr)*(.88+.24*hash(floor(P.y/3.5)+s));
    vec3 c=shade(P,n,V,wall*(1.-.72*w),mix(.75,.12,gl),vec3(.05),mix(1.,.5,w*(1.-gl)),vis,.1);
    vec3 pn=normalize(n+(vec3(hash(id+1.),hash(id+2.),hash(id+4.))-.5)*.05*nr);c+=envSpec(reflect(-V,pn),.05)*gl*(.06+.94*pow(1.-max(dot(n,V),0.),5.))*1.2;
    float crown=smoothstep(half_.y*.96,half_.y*.985,L.y*half_.y)*step(.72,hash(s*7.));
    return c+warm*lit*.62+mix(vec3(.2,.7,1.3),vec3(1.4,.35,.25),step(.5,hash(s*2.)))*crown*.6*lightOn(P,1.);}

// Billboard: an original abstract animation (rings, bars, drifting blocks), no text or logo.
vec3 screen(vec2 u,float seed){
    float t=clock_*.55+seed*7.;vec3 a=C.rgb,b=C.gbr*.7+.1;
    float ringv=sin(length(u-vec2(.2*sin(t),0.))*16.-t*5.);
    vec3 c=mix(a*.35,b,smoothstep(.55,.75,ringv)*step(0.,sin(t*.7)));
    float bars=step(hash(vec2(floor(u.x*9.),floor(t*1.5))),.5+.5*u.y);
    c=mix(c,a*1.1,bars*step(sin(t*.7),0.));
    c+=a*.5*smoothstep(.02,.0,abs(u.y+.8-fract(t*.3)*1.6));
    float flick=step(.12,hash(floor(clock_*13.)+seed))*step(.05,hash(floor(clock_*37.)+seed*3.));
    vec2 px=abs(fract(u*vec2(150.,90.))-.5);
    float dead=step(.16,noise(floor(u*vec2(9.,6.))+seed*9.));
    return c*mix(.22,1.,flick)*(.65+.7*smoothstep(.5,.2,max(px.x,px.y)))*dead;}

vec3 groundShade(vec3 V,float vis){
    bool indoor=P.x>10.&&P.x<30.&&P.z>-30.&&P.z<-10.;
    vec3 n=vec3(0,1,0);vec2 p=P.xz;float ao=sdfAO(P+vec3(0,.005,0),n);float id;
    vec3 em=vec3(0),a;float rough,wet=0.;
    vec2 scr=gl_FragCoord.xy/resolution;
    if(indoor){
        vec2 t=p/1.25;vec2 f=abs(fract(t)-.5);float ch=mod(floor(t.x)+floor(t.y),2.);
        float vein=smoothstep(.10,.0,abs(fbm(p*1.7+ch*9.)-.5));
        a=mix(vec3(.085,.088,.095),vec3(.17,.165,.16),ch)*(1.-.3*vein);a*=1.-.7*step(.488,max(f.x,f.y));
        rough=.14;wet=.55;
    }else{
        // Texture splatting: four surfaces, height-blended weights
        bool walk=max(abs(p.x),0.)>7.&&abs(p.y)>7.;
        float big=fbm(p*.23+3.),fine=noise(p*34.),mid=fbm(p*1.9);
        vec4 h=vec4(.5+.3*fine,.36,.45+.5*noise(p*13.),.55+.3*noise(p*5.));
        vec4 w=vec4(.62,smoothstep(.50,.63,big),smoothstep(.55,.80,fbm(p*.41+17.))*.9,smoothstep(.56,.70,fbm(p*.31+41.))*.8);
        w*=h;float top=max(max(w.x,w.y),max(w.z,w.w));w=max(w-top+.10,0.);w/=dot(w,vec4(1));
        float cr=crack(p*.85+.25*mid,id);
        vec3 dry=vec3(.040,.043,.049)*(.65+.7*fine),pud=vec3(.012,.014,.018),
             grit=vec3(.105,.098,.090)*(.55+.9*noise(p*61.)),tar=vec3(.021,.022,.026)*(.8+.4*fine);
        if(walk){vec2 t=p/.62;vec2 f=abs(fract(t+vec2(.5*mod(floor(t.y),2.),0.))-.5);
            dry=vec3(.088,.090,.094)*(.72+.4*hash(floor(t)))*(1.-.65*step(.475,max(f.x,f.y)));}
        a=dry*w.x+pud*w.y+grit*w.z+tar*w.w;
        rough=dot(w,vec4(.52,.05,.85,.36));wet=w.y+.22*w.x+.30*w.w;
        a*=1.-.75*smoothstep(.035,.0,cr)*w.w;
        n=normalize(vec3((noise(p*27.)-.5)*.30*(1.-w.y),1.,(noise(p*27.+9.)-.5)*.30*(1.-w.y)));
        {vec2 q=p;q.y=mod(p.y+7.,29.)-14.5;float m=length(q-vec2(2.9,3.));vec2 sg=vec2(sign(p.x),0.);                      // manholes, repairs, drains
            if(m<.46){float rg=step(.43,m)+step(abs(m-.36),.012),gr=step(.5,fract((p.x+p.y)*7.))*step(.5,fract((p.x-p.y)*7.))*step(m,.34);a=vec3(.052,.050,.047)*(1.-.6*rg)*(.7+.6*gr);rough=.34+.2*fine;wet*=.4;n=normalize(vec3((gr-.5)*.25,1.,(gr-.5)*.2));}
            for(int i=0;i<3;i++){float k=float(i)+floor((p.y+14.)/28.)*3.;vec2 c=vec2((hash(k+.7)-.5)*11.,floor((p.y+14.)/28.)*28.+(hash(k+4.)-.5)*24.),z=vec2(.7+1.6*hash(k+2.),.9+2.6*hash(k+3.)),e=abs(p-c)-z;float in_=step(max(e.x,e.y),0.),jn=smoothstep(.06,.02,abs(max(e.x,e.y)));
                a=mix(a,vec3(.017,.018,.021)*(.8+.5*noise(p*50.)),in_*.8*(1.-w.y));rough=mix(rough,.62,in_*.6*(1.-w.y));a=mix(a,vec3(.006),jn*.8);rough=mix(rough,.18,jn);}
            float dx=abs(abs(p.x)-6.78),dz=abs(mod(p.y+4.5,9.)-4.5);if(dx<.17&&dz<.34&&!walk){float b=step(.45,fract(dz*17.));a=vec3(.05,.05,.048)*b;rough=.4;wet=.1;}
            float cz=length(p-eye.xz);if(cz<16.){vec2 pb=p*19.;float ci,ce=crack(pb,ci),k=smoothstep(16.,5.,cz)*(1.-w.y);a*=mix(1.,.55+.75*ci,k*.7)*mix(1.,.62,k*smoothstep(.10,.0,ce));n=normalize(n+k*.45*vec3(hash(ci*7.)-.5,0.,hash(ci*13.)-.5));}}       // aggregate, seen only up close
        if(!walk){                                                     // worn paint
            vec2 q=abs(p);float paint=0.;
            if(q.x>7.&&q.y<7.)paint=max(smoothstep(.09,.07,q.y)*step(.4,fract(p.x/5.)),step(abs(q.y-6.5),.06));
            if(q.y>7.&&q.x<7.)paint=max(smoothstep(.09,.07,q.x)*step(.4,fract(p.y/5.)),step(abs(q.x-6.5),.06));
            if(q.x>7.8&&q.x<11.&&q.y<6.2)paint=max(paint,step(.5,fract(p.y/1.24)));
            if(q.y>7.8&&q.y<11.&&q.x<6.2)paint=max(paint,step(.5,fract(p.x/1.24)));
            paint*=smoothstep(.30,.52,mid+.25*fine);a=mix(a,vec3(.34,.35,.35),paint*(1.-.8*w.y));rough=mix(rough,.5,paint*.5);}
        else{float e=min(abs(abs(p.x)-7.),abs(abs(p.y)-7.));if(e<.16){a=vec3(.16)*(.7+.4*fine);wet*=.3;}}
    }
    // B's realm soaks the road and leaves straight cuts behind
    if(realm.w>0.&&!indoor){float rr=length(p-realm.xy),in_=smoothstep(realm.z,realm.z-1.2,rr)*realm.w;
        a=mix(a,vec3(.060,.004,.005),in_*.75);rough=mix(rough,.10,in_*.6);wet=mix(wet,.8,in_*.6);
        em+=vec3(1.3,.06,.04)*exp(-pow((rr-realm.z)*1.6,2.))*realm.w;}
    if(S>cutT)for(int i=0;i<18;i++){float k=float(i),t=S-cutT-k*.075;if(t<0.)break;
        vec2 o=(vec2(hash(k+.3),hash(k+7.1))-.5)*vec2(19.,24.)+vec2(0,-3.);float w=hash(k+2.7)*3.14;vec2 dr=vec2(cos(w),sin(w)),q=p-o;
        float L=2.+3.5*hash(k+4.),al=dot(q,dr),ac=dot(q,vec2(-dr.y,dr.x)),wd=.045*(1.-abs(al)/L);
        if(abs(al)<L){float g=smoothstep(wd,wd*.3,abs(ac));a*=1.-.93*g;wet*=1.-g;rough=mix(rough,.95,g);n.xz+=vec2(-dr.y,dr.x)*.5*smoothstep(wd*4.,wd,abs(ac))*sign(ac);
            em+=vec3(2.6,2.1,2.)*g*exp(-t*16.);}}
    // city light pools seen from the air, and the crater the attack leaves
    if(eye.y>35.&&!indoor){vec2 g=abs(fract(p/28.+.5)-.5)*28.;float st=max(smoothstep(4.5,3.,14.-g.x),smoothstep(4.5,3.,14.-g.y))*smoothstep(150.,165.,max(abs(p.x),abs(p.y)));
        st=max(st,max(smoothstep(8.,6.5,abs(p.x)),smoothstep(8.,6.5,abs(p.y))));st=max(st,.30*step(max(abs(p.x),abs(p.y)),152.));vec2 rq=abs(p.x)<7.5?vec2(abs(p.x)-6.2,mod(p.y,21.)-10.5):vec2(mod(p.x,21.)-10.5,abs(p.y)<7.5?abs(p.y)-6.2:g.y-9.);float b=exp(-dot(rq,rq)*.045)*1.5+.10;
        em+=vec3(1.,.55,.24)*st*(.05+.24*b)*smoothstep(35.,120.,eye.y)*lightOn(P,1.);}
    if(scar.w>0.){float rr=length(p-scar.xz),an=atan(p.y-scar.z,p.x-scar.x),e=scar.w*(.90+.16*noise(vec2(an*2.5,1.))+.12*noise(vec2(an*9.,4.)));float in_=smoothstep(e,e*.9,rr),ci;
        float rays=pow(noise(vec2(an*17.,2.)),2.5)*smoothstep(e*2.3,e*.9,rr);a=mix(a,vec3(.018,.016,.019)*(.5+1.2*noise(p*.7)),max(in_,rays*.9));rough=mix(rough,.95,in_);wet*=1.-in_;
        float c0=crack(vec2(an*5.,log(rr+4.)*4.),ci),c1=crack(p*.14,ci);n=normalize(mix(n,vec3((noise(p*.33)-.5)*1.3-cos(an)*.5*rr/e,1.,(noise(p*.33+9.)-.5)*1.3-sin(an)*.5*rr/e),in_*.9));
        em*=1.-in_;em+=vec3(1.5,.22,3.1)*scarGlow*in_*(smoothstep(.035,.0,c0)*.8+smoothstep(.022,.0,c1)*.5)*smoothstep(.42,.72,fbm(p*.045+3.))*(.15+1.1*exp(-rr/e*2.2));}
    // the violet attack ploughs a continuous trench
    {vec2 d=p-lane.xy;float l=dot(d,lane.zw),pr=dot(d,vec2(-lane.w,lane.z));
        if(lane2.x>0.&&l>-.5&&l<lane2.x+.4){float w0=lane2.y*mix(.75,1.55,smoothstep(2.,14.,l))*(.86+.34*noise(vec2(l*1.1,3.))+.10*noise(vec2(l*5.,8.)));
            vec2 vw=V.xz/max(V.y,.12);float dep=.55*(1.-smoothstep(.45,1.,abs(pr)/w0));                 // parallax so the groove reads as depth
            float p2=pr-dot(vw,vec2(-lane.w,lane.z))*dep*.55,l2=l-dot(vw,lane.zw)*dep*.55;float x=abs(p2)/w0;
            float in_=smoothstep(1.04,.96,abs(pr)/w0)*smoothstep(-.5,.3,l)*smoothstep(lane2.x+.4,lane2.x-.2,l);float ci,c0=crack(vec2(l2,p2)*1.5,ci),c1=crack(vec2(l2,p2)*4.,id);
            vec3 soil=mix(vec3(.030,.026,.030),vec3(.075,.068,.066),ci)*(.6+.8*noise(p*19.))*mix(.35,1.,smoothstep(.55,1.,x));
            a=mix(a,soil*(1.-.8*smoothstep(.06,.0,c0)),in_);rough=mix(rough,.95,in_);wet*=1.-in_;
            n=normalize(mix(n,normalize(vec3(-lane.w,0.,lane.z)*(-sign(p2))*1.3*smoothstep(.35,.9,x)+vec3(hash(ci*7.)-.5,1.3,hash(ci*3.)-.5)),in_));
            float lip=exp(-pow((abs(pr)/w0-1.05)*9.,2.));a=mix(a,vec3(.12,.115,.115),lip*.6*(1.-in_));
            em+=vec3(2.6,.35,5.2)*lane2.z*in_*(smoothstep(.07,.0,c0)*1.3+.35*smoothstep(.05,.0,c1)+.5*exp(-pow((x-.95)*8.,2.)));
            ao*=mix(1.,.65,in_);}}
    if(pool.z>.01&&!indoor){float rr=length(p-pool.xy),e=pool.z*(.86+.22*noise(vec2(atan(p.y-pool.y,p.x-pool.x)*2.2,S*.7))+.05*sin(atan(p.y-pool.y,p.x-pool.x)*7.+S*2.));
        float in_=smoothstep(e,e-.10,rr)*pool.w;a=mix(a,vec3(.0015),in_);rough=mix(rough,.03,in_);wet=mix(wet,1.,in_);em*=1.-in_;
        n=normalize(mix(n,vec3(0.,1.,0.)+.16*vec3(sin(rr*9.+S*11.),0.,cos(rr*8.+S*10.))*exp(-rr*.10),max(in_,.7*smoothstep(e*2.2,e,rr)*pool.w)));}   // ripples run backwards, towards him
    // damage painted by the fight
    for(int i=0;i<8;i++){vec4 k=crater[i];float age=S-k.w;if(age<0.||k.z<=0.)continue;
        vec2 d=p-k.xy;float r=length(d),grow=k.z*(1.-exp(-age*16.)),at=atan(d.y,d.x);
        float c0=crack(vec2(at*2.2+k.x,log(r+.12)*2.1),id),c1=crack(d*2.3/sqrt(k.z)+k.y,id);
        float in_=smoothstep(grow,grow*.55,r);
        float ln=max(smoothstep(.055,.012,c0),smoothstep(.05,.01,c1)*smoothstep(grow*.7,.0,r))*in_;
        a=mix(a,a*.45+vec3(.03)*id,in_*.55);a*=1.-.9*ln;rough=mix(rough,.85,in_);wet*=1.-in_;
        n=normalize(n+vec3(hash(id*7.)-.5,0,hash(id*13.)-.5)*.75*in_);
        em+=vec3(4.2,1.0,.12)*ln*craterB[i].y*exp(-age*2.4);
        float ripple=r-age*9.;wet+=0.;n.xz+=normalize(d+1e-3)*.35*exp(-ripple*ripple*9.)*exp(-age*2.5)*craterB[i].x;
    }
    // B's shock line: an ember crack racing along the asphalt
    if(S>fuse.w&&!indoor){float head=mix(fuse.x,fuse.y,clamp((S-fuse.w)/.80,0.,1.)),dir=sign(fuse.y-fuse.x);
        float z=p.y-fuse.z-.34*sin(p.x*2.3)-.22*(noise(vec2(p.x*5.,1.))-.5);
        float along=(head-p.x)*dir,start=(p.x-fuse.x)*dir;
        float on=step(0.,along)*step(0.,start);float br=crack(vec2(p.x*1.5,p.y*1.5),id);
        float ln=max(smoothstep(.10,.02,abs(z)),smoothstep(.05,.01,br)*smoothstep(1.0,.2,abs(z)))*on;
        float life=exp(-max(S-fuse.w-1.55,0.)*3.5);
        em+=vec3(5.,1.25,.16)*ln*life*(.35+1.2*exp(-along*.9)+.25*sin(p.x*9.-S*40.));a*=1.-.85*ln;}
    if(rainK>.01&&!indoor&&length(p-eye.xz)<34.){float fade=smoothstep(34.,12.,length(p-eye.xz))*rainK*smoothstep(.12,.7,wet);                  // rain rings, on their own clock: they stop when the rain does
        for(int i=0;i<3;i++){vec2 q=p*(2.3+.8*float(i))+float(i)*7.7,ci=floor(q),cf=fract(q)-.5;float h=hash(ci+float(i)*3.),ph=rainT*1.7+h*7.,a0=fract(ph);vec2 d=cf-(vec2(hash(ci+floor(ph)),hash(ci+floor(ph)+5.))-.5)*.5;float r=length(d),q_=(r-a0*.42)*34.;
            n.xz+=d/max(r,.01)*sin(q_)*exp(-q_*q_*.12)*(1.-a0)*.34*fade*step(r,.5);}n=normalize(n);}
    float front=0.,redk=0.;                                            // the two realms rewrite the floor from their own edges
    if(domK.y>.5&&!indoor||domK.y>.5&&domW.w>30.){float u=domW.w-length(P-domW.xyz)+1.2*(noise(p*.7+S*.3)-.5);front=step(length(P.xz-domA.xz),domA.w)*step(length(eye-domA.xyz),domA.w+1.)*smoothstep(0.,1.2,u)*(1.-smoothstep(0.,5.,domK.z*150.-length(p-vec2(-2.6,-15.5))+3.*noise(p*.5)));
        em+=vec3(.25,.9,1.6)*exp(-u*u*1.8)*(1.-domK.z);}
    if(domB.w>.1)redk=smoothstep(0.,1.6,domB.w-length(P-domB.xyz)+2.4*(noise(p*.33)-.5)+1.2*(noise(p*1.1)-.5));
    if(front>.001){vec2 d=p-domW.xz;float r=length(d);vec3 w3=vec3(noise(p*.9+S*.35)-.5,0.,noise(p*.9-S*.3+7.)-.5)*.10+vec3(d/max(r,.1)*sin(r*3.2-S*5.)*.05*exp(-r*.05),0.).xzy;vec3 nn=normalize(vec3(0,1,0)+w3*smoothstep(90.,6.,length(P-eye)));
        vec3 T=refract(-V,nn,.75),deep=cosmos(normalize(T*60.+vec3(P.x,0.,P.z)*.55))*.75;float ci,veil_=pow(1.-abs(2.*noise(vec3(p*.24+T.xz*3.,S*.08))-1.),7.);deep+=vec3(.012,.060,.15)*veil_;                                    // a bottomless sea of stars under a film of water
        float F=.022+.978*pow(1.-max(dot(nn,V),0.),5.);vec3 m=wall_<.5&&pass_==2?textureLod(mirrorTex,scr+nn.xz*vec2(.10,.16),.6).rgb:envSpec(reflect(-V,nn),.05);
        vec3 liq=deep*(1.-F)+m*max(F,.10)*1.05;for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float q=dot(L,L);vec3 H=normalize(V+L/sqrt(q));liq+=lampCol[i].rgb*pow(max(dot(nn,H),0.),260.)*.8/(q+1.);}
        if(redk<.999){vec3 cc=mix(shade(P,n,V,a,max(rough,.08),vec3(.035),ao,vis,0.)+em,liq*mix(.5,1.,ao),front);if(redk<=.001&&front>.999)return cc;if(redk<=.001&&pass_==2){return cc;}
            a=mix(a,vec3(.02),redk);em=mix(cc,em,redk);if(redk<.5){return cc;}}em=vec3(0);}
    if(redk>.001){float ci,c0=crack(p*.42+.5*vec2(noise(p*.8),noise(p*.8+4.)),ci),c1=crack(p*1.7,id);float gel=smoothstep(.55,.62,fbm(p*.21+7.));                                              // black rock, slow gel in the low places
        a=mix(a,mix(vec3(.022,.016,.015)*(.5+ci)*(.6+.8*noise(p*9.)),vec3(.030,.0015,.0015),gel),redk);rough=mix(rough,mix(.62,.06,gel),redk);wet=mix(wet,mix(.10,.9,gel),redk);n=normalize(mix(n,normalize(vec3(hash(ci*7.)-.5,2.2,hash(ci*3.)-.5)),redk*(1.-gel)));
        em=mix(em,vec3(.95,.10,.022)*(smoothstep(.045,.0,c0)*(.35+.65*noise(vec3(p*.3,S*.7)))+.16*smoothstep(.03,.0,c1)*(1.-gel)),redk);}
    vec3 c=shade(P,n,V,a,max(rough,.08),vec3(.035),ao,vis,0.);
    if(pass_==2&&wall_<.5){                                                      // planar mirror, blurred by roughness
        float f=.03+.97*pow(1.-max(V.y,0.),5.);
        vec2 off=n.xz*vec2(.055,.10);
        vec3 m=textureLod(mirrorTex,scr+off,.6+rough*5.5).rgb;if(hush>0.)m=mix(m,cosmos(reflect(-V,normalize(n*vec3(.3,1.,.3))))*1.5,hush*smoothstep(.45,.8,wet)*.9);
        c=mix(c,c*(1.-f)+m*1.05,clamp(wet*(f*1.5+.09),0.,.9));}
    return c+em;}

uniform vec3 clearView;                  // one tower is left out of the rooftop shot so both realms can be read
void main(){
    int k=int(C.a);float bt=99.,seam=0.;if(clearView.z>0.&&length(P.xz-clearView.xy)<16.&&P.y>clearView.z)discard;
    if(part>.01){int w=int(part*10.);float pl=cutPlane[w].x+dot(cutPlane[w].yz,P.xz)-P.y+.5*(noise(P*vec3(.8,.3,.8))-.5);bool top=fract(part*10.)>.55;if(top?pl>0.:pl<0.)discard;}
    float dq=9.;if(melt>.001){float hs=hash(floor((O_.xz+10.)/20.)+4.),n=noise(P*vec3(.075,.05,.075))*.72+noise(P*.27)*.22+noise(P*1.6)*.06-.30*smoothstep(12.,75.,P.y)+.12,go=melt*1.45;dq=(n-go+.04)*1.6;if(dq<0.)discard;}
    if(carve>.5&&k!=20&&(lane2.x>8.||scar.w>0.)){bt=bite(P);if(bt<0.)discard;}
    if(carve>.5&&k!=20)for(int i=0;i<6;i++)if(hole[i].w>0.&&S>holeT[i]){vec3 q=P-hole[i].xyz;float an=atan(q.y,length(q.xz)*sign(q.x+q.z));
        if(length(q)<hole[i].w*(.72+.5*hash(floor(an*3.2)+float(i)*7.))+.25*(noise(P*5.)-.5))discard;}
    if(pass_==1&&dot(P,mplane.xyz)<mplane.w+.004)discard;
    if(pass_==0){if(k==3||k==20||k==12)discard;pixel=vec4(1);return;}
    vec3 V=normalize(eye-P),n=normalize(N);if(dot(n,V)<0.)n=-n;
    float vis=meshShadow(P,n);if(pass_==2)vis*=sdfShadow(P+n*.02,moon,7.);
    vec3 c,emit=vec3(0);
    if(k==20){c=groundShade(V,vis);}
    else if(k==12)c=dot(normalize(N),V)<0.?shade(P,n,V,vec3(.05)*(fract(P.y/3.5)<.15?2.:.6),.9,vec3(.03),.5,vis*.4,.2):tower(V,vis);
    else if(k==4&&dot(normalize(N),V)<0.){                               // looking into a severed or bitten building: bare slabs
        float sl=fract((P.y-5.2)/3.5);c=shade(P,n,V,vec3(.075,.072,.070)*(.5+.6*noise(P*3.))*(sl<.12?1.7:.55),.9,vec3(.03),.45,vis*.4,.2);}
    else if(k==4){c=facade(V,vis,emit)+emit;}
    else if(k==3)c=C.rgb*(carve>.5?mix(.02,1.,lightOn(P,1.)):1.);
    else if(k==13){float F=.02+.98*pow(1.-max(dot(n,V),0.),5.),s=max(hush,domK.y*(1.-domK.z)*smoothstep(0.,2.,domW.w-length(P-domW.xyz)));n=normalize(n+.05*(vec3(noise(P*9.+S),noise(P*9.+S+4.),noise(P*9.-S))-.5));     // water: the world upside down inside, the sky on its skin
        vec3 T=refract(-V,n,1./1.33);vec3 q=normalize(T-n*.55);c=mix(envSpec(q,.03)*1.1,cosmos(q)*1.9+envSpec(q,.2)*.25,s)*(1.-F)+mix(envSpec(reflect(-V,n),.03),cosmos(reflect(-V,n)),s)*F*1.4;c*=mix(vec3(1.),vec3(.72,.93,1.),.7);
        for(int i=0;i<12;i++){vec3 L=lamp[i].xyz-P;float d2=dot(L,L);L/=sqrt(d2);c+=lampCol[i].rgb*(pow(max(dot(n,normalize(V+L)),0.),180.)*2.2+pow(max(dot(-V,L),0.),6.)*.05)/(d2+1.);}c+=MOONLIGHT*pow(max(dot(n,normalize(V+moon)),0.),260.)*1.5*(1.-s);}
    else if(k==14){vec3 T=refract(-V,n,1./1.2);float F=.04+.96*pow(1.-max(dot(n,V),0.),4.);float rimq=0.,ed=9.;{vec2 lp=L.xz;for(int i=0;i<7;i++){float an=float(i)*.8976+1.3*hash(half_.x*3.+float(i));ed=min(ed,.52+.40*hash(half_.z*7.+float(i)*1.9)-dot(lp,vec2(cos(an),sin(an))));}ed+=.02*(noise(vec3(lp*9.,half_.x))-.5);if(ed<0.)discard;rimq=smoothstep(.022,.0,ed);}c=abs(N.y)>-1.?cosmos(normalize(T*90.+L*half_*2.5))*1.5:vec3(0);float ci,cr=crack(L.xz*3.,ci);c=mix(c,envSpec(reflect(-V,n),.03)*1.3,F)+vec3(.40,.85,1.4)*(rimq*.40+smoothstep(.016,.0,cr)*.16*noise(L.xz.xyy*5.));}
    else if(k==15){vec2 u=L.xy*half_.xy;float sd=hash(O_.xz*1.7+O_.y);bool tall=half_.y>half_.x;float cell=min(half_.x,half_.y)*1.55;vec2 g=u/cell+vec2(.5,.5),gi=floor(g),gf=fract(g)-.5;                       // invented lettering: strokes in square cells, no real words
        float ink=0.;if(abs(L.z)>.9){for(int i=0;i<5;i++){float q=float(i)+sd*50.+dot(gi,vec2(7.,13.));vec2 o=vec2(hash(q),hash(q+.4))-.5;bool h=hash(q+.8)>.45;vec2 z=h?vec2(.18+.16*hash(q+1.),.035):vec2(.035,.18+.16*hash(q+2.));vec2 e=abs(gf-o*vec2(h?.18:.55,h?.62:.2))-z;ink=max(ink,smoothstep(.02,.0,max(e.x,e.y)));}
            vec2 fit=abs(gi+.0)*cell+cell*.5;ink*=step(fit.x,half_.x*1.03)*step(fit.y,half_.y*1.03);}
        float lum=dot(C.rgb,vec3(.33));vec3 bg=C.rgb*(.75+.4*noise(P*3.))*(1.-.45*smoothstep(.45,.85,noise(vec3(u*vec2(6.,1.1),sd*9.)))),fg=lum>.5?vec3(.05,.05,.07)+step(.6,sd)*vec3(.5,.02,.02):vec3(.85,.83,.76);bg*=1.-.6*smoothstep(.94,.99,max(abs(L.x),abs(L.y)));
        float on=step(.42,sd)*lightOn(P,1.)*(hash(floor(clock_*9.)+sd*7.)>.06+.5*step(.93,sd)?1.:.25)*step(.3,half_.z*8.);vec3 a=mix(bg,fg,ink);c=shade(P,n,V,a*.6,.42,vec3(.04),1.,vis,0.)+a*a*on*step(.9,abs(L.z))*.85*(.55+.45*smoothstep(1.,.2,abs(L.y)));}
    else if(k==8){c=abs(L.z)>.99?screen(L.xy,hash(O_.xz))*mix(.02,1.,lightOn(P,1.)):vec3(.01);}
    else{
        vec3 a=C.rgb;float r=.6;vec3 F0=vec3(.04);float ao=1.;
        if(k==10){r=.8;a*=.7+.5*noise(P*7.);}                                  // bone
        if(k==1||k==2){vec3 q=L*half_;float edge=1e3;vec3 e=half_-abs(q);edge=e.x+e.y+e.z-max(e.x,max(e.y,e.z))-min(e.x,min(e.y,e.z));edge=smoothstep(.035,.004,edge)*step(.05,min(half_.x,min(half_.y,half_.z)));     // worn arrises, runs, rust and grit
            float n0=noise(P*2.3),n1=noise(P*19.),n2=noise(P*73.),rn=noise(vec3(P.x*9.,P.y*.7,P.z*9.));float nr=smoothstep(45.,8.,length(P-eye));
            if(k==1){a*=.62+.40*n0+.26*n1+.14*n2;a*=1.-.45*smoothstep(.5,.85,rn)*(1.-abs(n.y));a=mix(a,a*1.8+.02,edge*.5*n1);r=mix(.86,.30,.7*smoothstep(.35,.95,n.y)*smoothstep(.4,.6,n0)+.35*smoothstep(.6,.85,rn));n=normalize(n+nr*.40*(vec3(n1,noise(P*19.+5.),noise(P*19.+9.))-.5)+nr*.22*(vec3(n2,noise(P*73.+5.),noise(P*73.+9.))-.5));}
            else{float rust=smoothstep(.56,.70,n0*.7+.3*n1);F0=mix(max(a,vec3(.18)),vec3(.04),rust);vec3 b=a;a=mix(b*.3,vec3(.135,.055,.024)*(.5+n1),rust);r=mix(.26+.16*n1,.85,rust);F0=mix(F0,F0*1.5,edge*(1.-rust));n=normalize(n+nr*(.06+.35*rust)*(vec3(n2,noise(P*61.),noise(P*61.+9.))-.5));}}
        float low=1.;if(k==5){float px=max(length(dFdx(P)),length(dFdy(P))),cv=length(fwidth(n))/max(length(fwidth(P)),1e-5)*min(half_.x,half_.z);float worn=smoothstep(2.2,6.5,cv);                // crushed arrises are paler than the faces between them
            fracture(L*half_,hash(half_.x*31.+half_.z*17.),px,a,n,r);a=mix(a,a*1.55+.012,.6*worn);low=mix(.34,1.,smoothstep(-.95,.35,(P.y-O_.y)/max(half_.y,.02)))*(.72+.28*clamp(n.y+.6,0.,1.));}
        if(k==6){a*=.65+.5*noise(vec3(P.x*3.,P.y*40.,P.z*3.)+O_);r=.35;}
        if(k==7){a*=.7+.5*noise(P*60.);r=.9;}
        if(k==11){vec3 q=L*half_*vec3(1.);float g0=noise(q*7.+O_),g1=noise(q*31.),g2=noise(q*vec3(150.,11.,150.));float an=atan(L.y,L.x),rr=length(L.xy);       // old bronze: carving, grime in the grooves, bright worn edges
            float gl=smoothstep(.42,.5,abs(fract(an*(half_.x>3.?20.:9.)/3.14159*2.)-.5))+smoothstep(.40,.5,abs(fract(rr*half_.x*2.2+.3*sin(an*24.))-.5));float gv=clamp(gl,0.,1.)*step(.2,half_.x);
            n=normalize(n+(vec3(noise(q*19.)-.5,noise(q*19.+5.)-.5,noise(q*19.+11.)-.5)*.42+vec3(g2-.5)*.10)+gv*.22*vec3(sin(an*40.),cos(an*40.),0.));
            float dirt=clamp(gv*.8+smoothstep(.45,.75,g0)*.7,0.,1.);a=mix(a,vec3(.055,.075,.060),dirt*.72)*(.72+.5*g1);r=mix(.27,.72,dirt)+.14*g1;F0=mix(a*1.05,vec3(.05),dirt*.7);a*=mix(.10,.8,dirt);c=vec3(0);}
        if(k==9){a*=.55+.6*smoothstep(.0,.25,abs(fbm(P.xy*1.7+P.z)-.5));r=.18;}
        if(k==16||k==17){vec3 q=L*half_;bool lx=half_.x>half_.y&&half_.x>half_.z,ly=!lx&&half_.y>half_.z;vec3 st_=lx?q:ly?q.yxz:q.zyx;float gr=noise(vec3(st_.x*.9,st_.y*26.,st_.z*26.)+O_),big=noise(q*1.9+O_),fi=noise(q*23.);    // rotten timber with flaking lacquer; eroded stone and tile
            float edge=min(half_.x-abs(q.x),min(half_.y-abs(q.y),half_.z-abs(q.z)));edge=smoothstep(.05,.0,abs(edge));
            if(k==16){float peel=smoothstep(.42,.52,big+.35*(fi-.5));a=mix(vec3(.020,.013,.010)*(.5+1.1*gr),a*(1.1+.5*fi),peel);a=mix(a,vec3(.075,.058,.044),edge*.35*fi);r=mix(.9,.38,peel);a*=1.-.7*smoothstep(.50,.62,gr)*(1.-peel);n=normalize(n+(1.-.6*peel)*.45*(vec3(gr,noise(st_*vec3(1.,31.,31.)),fi)-.5));}
            else{a*=.45+1.1*big*(.6+.8*fi);a=mix(a,vec3(.016,.022,.016),.6*smoothstep(.5,.7,noise(q*3.7+4.)));a=mix(a,a*2.2,edge*.5);r=.72-.35*smoothstep(.55,.75,big);n=normalize(n+.5*(vec3(noise(q*13.),noise(q*13.+5.),noise(q*13.+9.))-.5));}}
        ao=mix(.55,1.,smoothstep(0.,.7,P.y))*low;
        vec3 g=vec3(0);c=shade(P,n,V,a,r,F0,ao,vis,0.)+g;}
    c+=vec3(6.,1.9,1.4)*seam;
    if(scar.w>0.&&k!=20)c*=mix(1.,.22,smoothstep(38.,0.,bt));                       // soot around the crater
    if(realm.w>0.&&k!=20&&carve>.5){float rr=length(P.xz-realm.xy),in_=smoothstep(realm.z,realm.z-2.,rr)*realm.w;c=mix(c,c*vec3(1.25,.30,.28)+vec3(.030,.0015,.002),in_*.9);
        c+=vec3(1.7,.09,.06)*exp(-pow((rr-realm.z)/(.35+realm.z*.006),2.))*realm.w;}
    if(bt<.55){float e=smoothstep(.55,.0,bt);c=mix(c,c*.25,e);c+=vec3(2.4,.3,4.6)*lane2.z*smoothstep(.22,.0,bt)*(.4+noise(P*7.));}
    if(melt>.01){vec3 gl=cosmos(normalize(refract(-V,n,.80)*60.+P*.25))*.24+envSpec(reflect(-V,n),.06)*(.05+.95*pow(1.-max(dot(n,V),0.),4.))*.6;c=mix(c,c*.16+gl,smoothstep(.05,.75,melt)*.92);}      // inside the realm a facade is a sheet of black water
    if(dq<.05){float e=smoothstep(.05,.0,dq);c=mix(c,envSpec(reflect(-V,n),.1)*.5,e*.7)+vec3(.10,.42,.85)*pow(e,6.)*.35;}
    pixel=vec4(fog(c,P),1);}
