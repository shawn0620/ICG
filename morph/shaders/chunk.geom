// One point becomes one broken piece. shape 0: concrete lump (a cube with every corner broken off differently, 36 vertices);
// 1: glass sliver, thin with sharp edges; 2: crumb; 3: twisted metal strip
layout(points) in; layout(triangle_strip,max_vertices=60) out; in vec4 vA0[]; in vec4 vA1[]; in vec4 vR0[]; in vec4 vR1[]; in vec4 vI[];
out vec3 p0; out vec3 p1; out vec3 nn; out vec3 ll;
vec3 qr(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
void tri(vec3 a,vec3 b,vec3 c,vec3 mid){vec3 n=normalize(cross(b-a,c-a)+1e-12);if(dot(n,(a+b+c)/3.-mid)<0.){n=-n;vec3 t=b;b=c;c=t;}vec3 v[3]=vec3[3](a,b,c);for(int i=0;i<3;i++){ll=v[i]*vA0[0].w+vI[0].y*7.;p0=vA0[0].xyz+qr(vR0[0],v[i]*vA0[0].w);p1=vA1[0].xyz+qr(vR1[0],v[i]*vA1[0].w);nn=qr(vR0[0],n);EmitVertex();}EndPrimitive();}
void main(){if(vA0[0].w<=0.)return;float s=vI[0].y;int k=int(vI[0].x+.5);vec3 fl=vec3(1.,vI[0].z,vI[0].w);
    if(k==1){vec3 v[4];int n=3+int(hash1(s*9.)*1.99);for(int i=0;i<4;i++){float a=(float(i)+.8*hash1(s+float(i)*3.1))*6.283/float(n);v[i]=vec3(cos(a),0,sin(a))*(.45+.9*hash1(s*3.+float(i)));}vec3 h=vec3(0,.022,0);
        for(int i=1;i<n-1;i++){tri(v[0]+h,v[i]+h,v[i+1]+h,vec3(0));tri(v[0]-h,v[i]-h,v[i+1]-h,vec3(0));}for(int i=0;i<n;i++){int j=(i+1)%n;tri(v[i]+h,v[j]+h,v[i]-h,vec3(0));tri(v[j]+h,v[j]-h,v[i]-h,vec3(0));}return;}
    if(k==3){vec3 pr=vec3(-1.,0,0);for(int i=0;i<4;i++){float t=float(i+1)/4.;vec3 q=vec3(-1.+2.*t,.35*sin(t*5.+s*9.)*hash1(s),.3*cos(t*4.+s*5.)*hash1(s+2.));vec3 w=vec3(0,.10,.05);tri(pr-w,pr+w,q+w,pr+vec3(0,-9,0));tri(pr-w,q+w,q-w,pr+vec3(0,-9,0));pr=q;}return;}
    vec3 c[8];for(int i=0;i<8;i++){vec3 o=vec3(i&1,(i>>1)&1,(i>>2)&1)*2.-1.;vec3 h=hash3(vec3(s*17.,float(i),s*3.));c[i]=o*(.42+.62*h)*fl*(.75+.4*hash1(s+float(i)*1.7));}
    const ivec4 Q[6]=ivec4[6](ivec4(0,1,3,2),ivec4(4,5,7,6),ivec4(0,1,5,4),ivec4(2,3,7,6),ivec4(0,2,6,4),ivec4(1,3,7,5));vec3 m=vec3(0);for(int i=0;i<8;i++)m+=c[i]/8.;
    for(int f=0;f<6;f++){vec3 a=c[Q[f].x],b=c[Q[f].y],d=c[Q[f].z],e=c[Q[f].w];
        if(k==2){tri(a,b,d,m);tri(a,d,e,m);}else{vec3 q=(a+b+d+e)/4.;q+=(q-m)*(hash1(s*5.+float(f))*.55-.12)+(hash3(vec3(s,float(f),1.))-.5)*.25*fl;tri(a,b,q,m);tri(b,d,q,m);if(f<6){tri(d,e,q,m);tri(e,a,q,m);}}}
}
