// GEOMETRY SHADER 1 - every input triangle becomes a flying, tumbling, landing solid prism.
// kind 0 glass, 1 concrete/asphalt, 2 furniture, 3 burning jacket cloth.
layout(triangles) in;
layout(triangle_strip,max_vertices=54) out;
in V2G{vec3 pos;vec4 info;vec3 vel;vec4 paint;}v[];
out vec3 P,N,K;flat out vec4 paint;flat out float info_;      // K: place inside the piece, so its grain tumbles with it | info_: kind * 1000 + age
uniform mat4 vp;
vec3 path(vec3 c,vec3 u,float t,float drag){return c+u*(1.-exp(-drag*t))/drag-vec3(0,4.9*t*t,0);}
mat3 turn(vec3 a,float w){float s=sin(w),c=cos(w),k=1.-c;return mat3(k*a.x*a.x+c,k*a.x*a.y+s*a.z,k*a.x*a.z-s*a.y,
    k*a.x*a.y-s*a.z,k*a.y*a.y+c,k*a.y*a.z+s*a.x,k*a.x*a.z+s*a.y,k*a.y*a.z-s*a.x,k*a.z*a.z+c);}
void vert(vec3 p,vec3 n){P=p;N=n;paint=v[0].paint;info_=v[0].info.y*1000.+min(S-v[0].info.x,900.);gl_Position=vp*vec4(p,1);EmitVertex();}
void put(vec3 p,vec3 n,vec3 k){K=k;vert(p,n);}
void main(){
    K=vec3(0);float t=S-v[0].info.x;if(t<0.)return;
    int k=int(v[0].info.y+.5);float seed=v[0].info.z,th=v[0].info.w;
    vec3 c=(v[0].pos+v[1].pos+v[2].pos)/3.;
    vec3 u=v[0].vel;float drag=k==3?2.6:k==0?.7:.45;
    float land=0.,hi=4.;                                         // bisection for touchdown
    if(path(c,u,hi,drag).y>.01)land=hi;
    else for(int i=0;i<14;i++){float m=.5*(land+hi);if(path(c,u,m,drag).y>.01+th)land=m;else hi=m;}
    float air=min(t,land),rest=max(t-land,0.);
    if(k==3&&t>1.5)return;
    vec3 q=path(c,u,air,drag);
    q.xz+=u.xz*exp(-drag*land)*(1.-exp(-6.*rest))/6.*.8;
    q.y=max(q.y,.01+th)+.14*th*0.;
    float hop=rest*(.34-rest);if(k!=0&&hop>0.)q.y+=hop*1.6*hash(seed+3.);   // one small bounce
    vec3 a=normalize(vec3(hash(seed),hash(seed+1.),hash(seed+2.))-.5+1e-3);
    mat3 R=turn(a,air*(5.+13.*hash(seed+5.))*(k==1?.55:1.)+rest*3.*exp(-rest*8.));
    vec3 e0=R*(v[0].pos-c),e1=R*(v[1].pos-c),e2=R*(v[2].pos-c);
    float flatten_=smoothstep(0.,.16,rest);                      // settle on the floor
    float shrink=k==3?1.-smoothstep(.5,1.5,t):1.;
    vec3 d[3];d[0]=e0;d[1]=e1;d[2]=e2;
    vec3 n=normalize(cross(e1-e0,e2-e0));
    vec3 up=n.y<0.?vec3(0,-1,0):vec3(0,1,0),ax=cross(n,up);float sn=length(ax);
    if(sn>1e-3){mat3 F=turn(ax/sn,atan(sn,dot(n,up))*flatten_*(k==1?.45+.55*hash(seed+21.):1.));for(int i=0;i<3;i++)d[i]=F*d[i];n=F*n;}
    for(int i=0;i<3;i++)d[i]=q+d[i]*shrink;
    vec3 w=n*th;
    if(k==1){                                                      // a broken block: cast face, crushed arris, torn flank, narrower foot; every corner drawn on its own
        vec3 e=normalize(d[0]-q+1e-5),b=cross(n,e);vec3 g[24];vec3 l[24];
        for(int i=0;i<6;i++){int j=i/2;float r0=hash(seed+float(i)*1.7),r1=hash(seed+float(i)*2.9+4.);vec3 p=(i%2==0?(d[j]-q)*(.60+.38*r0):(.5*(d[j]+d[(j+1)%3])-q)*(1.05+.60*r0));
            for(int s=0;s<4;s++){float r2=hash(seed+float(i)*3.7+float(s)*5.3+8.),in_=s==0?.66+.20*r2:s==1?.98+.10*r2:s==2?.86+.24*r2:.42+.34*r2,y=s==0?1.05+.28*r2:s==1?.45+.50*r1:s==2?-.25-.55*r2:-.85-.55*r1;
                vec3 z=p*in_+w*y;g[s*6+i]=q+z;l[s*6+i]=vec3(dot(z,e),dot(z,n),dot(z,b))+seed;}}
        for(int s=0;s<4;s+=3)for(int i=0;i<6;i++){int j=i==0?0:i==1?1:i==2?5:i==3?2:i==4?4:3;put(g[s*6+j],s==0?n:-n,l[s*6+j]);if(i==5)EndPrimitive();}
        for(int s=0;s<3;s++){for(int i=0;i<=6;i++){int j=i%6;put(g[s*6+j],normalize(g[s*6+j]-q+1e-5),l[s*6+j]);put(g[s*6+6+j],normalize(g[s*6+6+j]-q+1e-5),l[s*6+6+j]);}EndPrimitive();}
        return;}
    vert(d[0]+w,n);vert(d[1]+w,n);vert(d[2]+w,n);EndPrimitive();
    if(k==3)return;
    vert(d[0]-w,-n);vert(d[2]-w,-n);vert(d[1]-w,-n);EndPrimitive();
    for(int i=0;i<4;i++){int j=i%3;vec3 m=normalize(d[j]-q+1e-5);vert(d[j]+w,m);vert(d[j]-w,m);}   // rim
    EndPrimitive();}
