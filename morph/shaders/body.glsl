// The mimic's body as a distance field, in rest space (one body height = 1). [0] shutter opens, [1] shutter closes.
uniform int nBlob,nArm,nMouth,form; uniform vec4 blobC[64],blobR[64];      // centre + blend | radii + sign; second half of the array = shutter close
uniform vec4 armP[40]; uniform vec4 armH[8];                               // 5 points + radius per arm | hand radius, openness, amount, roll
uniform vec4 mouthC[8],mouthR[8];                                          // centre, yaw | radii, tongue
uniform vec4 skin;                                                         // irregularity, ripple amplitude, ripple phase, seed
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*h*k/6.;}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a<1e-4?-min(r.x,min(r.y,r.z)):a*(a-1.)/b;}
float elr(vec3 p,vec4 r){float a=r.w-1.,c=cos(a),n=sin(a);p.xz=vec2(c*p.x-n*p.z,n*p.x+c*p.z);return ell(p,r.xyz);}      // turned about the vertical
float cone(vec3 p,vec4 a,vec4 b){vec3 e=b.xyz-a.xyz,w=p-a.xyz;float h=clamp(dot(w,e)/max(dot(e,e),1e-8),0.,1.);return length(w-e*h)-mix(a.w,b.w,h);}
float field(vec3 p,int s){
    float d=1e3;
    for(int i=0;i<nBlob;i++){vec4 c=blobC[i+s*32],r=blobR[i+s*32];if(r.w>0.){float e=elr(p-c.xyz,r);d=i==0?e:smin(d,e,max(c.w,1e-3));}}
    for(int i=0;i<nBlob;i++){vec4 c=blobC[i+s*32],r=blobR[i+s*32];if(r.w<0.){float e=ell(p-c.xyz,r.xyz);d=-smin(-d,e,max(c.w,1e-3));}}
    d+=(textureLod(noiseTex,p*.33+skin.w,0.).r-.5)*skin.x+skin.y*sin(p.y*13.-skin.z)*.5+skin.y*.5*sin(p.x*9.+skin.z*1.3)*sin(p.z*8.+1.);
    for(int a=0;a<nArm;a++){vec4 H=armH[a+s*4];if(H.z<.01)continue;float e=1e3;int o=a*5+s*20;
        for(int j=0;j<4;j++)e=smin(e,cone(p,armP[o+j],armP[o+j+1]),.02);
        vec3 h=armP[o+4].xyz,z=normalize(h-armP[o+3].xyz),x=normalize(cross(z,vec3(sin(H.w),cos(H.w),.01)));vec3 y=cross(x,z);float r=H.x;vec3 q=p-h;q=vec3(dot(q,x),dot(q,y),dot(q,z));
        bool round_=H.y<-.5;float g=round_?length(q)-r:ell(q-vec3(0,0,r*.25),vec3(r*1.05,r*.78,r*1.05));
        if(H.y>.01){for(int f=-1;f<=1;f++){float t=float(f);g=smin(g,cone(q,vec4(t*r*.62,0.,r*.8,r*.40),vec4(t*r*(.72+.35*H.y),r*.10*(1.-H.y),r*(1.0+H.y*.85),r*.33)),r*.22);}
            g=smin(g,cone(q,vec4(-r*.7,r*.1,r*.1,r*.40),vec4(-r*(1.0+.6*H.y),r*.35,r*(.45+.3*H.y),r*.32)),r*.25);}
        e=smin(e,g,r*(round_?.35:.6));d=smin(d,e,H.y>-1.5?.035:.13);}
    for(int m=0;m<nMouth;m++){vec4 C=mouthC[m+s*4],R=mouthR[m+s*4];if(R.y<.004)continue;float c=cos(C.w),n=sin(C.w);vec3 q=p-C.xyz;q.xz=vec2(c*q.x-n*q.z,n*q.x+c*q.z);
        float hole=ell(q,R.xyz);float rim=abs(hole);d-=.008*exp(-rim*rim*900.)*smoothstep(.0,.2,R.y);d=-smin(-d,hole,min(.022+.05*min(R.y,.3),R.y*.4));
        if(R.w>0.)d=min(d,-smin(-ell(q-vec3(0,-R.y*.70,-R.z*.80),vec3(R.x*.90,R.y*.60,R.z*.68)),-(hole+.012),R.y*.45));}
    float fl=-p.y+.004;d=-smin(-d,-fl,.05);                                  // sits flat on the ground with a rounded rim
    return d;}
