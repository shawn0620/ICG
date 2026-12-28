// A point grows one feather: two asymmetric vanes along a curved shaft, notched where barbs have parted
layout(points,invocations=2) in; layout(triangle_strip,max_vertices=36) out; in vec4 vA0[]; in vec4 vA1[]; in vec3 vD0[]; in vec3 vD1[]; in vec3 vS0[]; in vec3 vS1[]; in vec4 vI[];
out vec3 p0; out vec3 p1; out vec3 nn; out vec3 ll;
vec3 at(vec3 o,float L,vec3 d,vec3 s,vec3 n,float y,float x,float dr){float w=vI[0].x*L;return o+d*L*(y+x*sign(x)*w/L*.0)+n*(-dr*y*y*L+abs(x)*-.10*w)+s*x*w+d*abs(x)*w*.55*(1.-y*.6);}
void main(){float side=gl_InvocationID==0?-1.:1.;vec3 n0=normalize(cross(vS0[0],vD0[0])),n1=normalize(cross(vS1[0],vD1[0]));float s=vI[0].z;const int N=17;
    float lead=side<0.?.55:1.;                                           // the leading vane is narrower
    for(int i=0;i<=N;i++){float y=float(i)/float(N);float w=lead*sqrt(max(sin(PI*pow(clamp(y*.94+.05,0.,1.),.72)),0.))*(1.-.25*y);w*=1.-.33*step(.80,hash1(s*7.+float(i)+side*31.))*step(.3,y);if(i==N)w=.02;
        for(int k=0;k<2;k++){float x=k==0?0.:side*w;ll=vec3(side*(k==0?0.:1.),y,vI[0].w);p0=at(vA0[0].xyz,vA0[0].w,vD0[0],vS0[0],n0,y,x,vI[0].y);p1=at(vA1[0].xyz,vA1[0].w,vD1[0],vS1[0],n1,y,x,vI[0].y);nn=normalize(n0+vS0[0]*x*.4+vD0[0]*vI[0].y*2.*y);EmitVertex();}}
    EndPrimitive();}
