// A point becomes a rounded heart (kind 0) or a cupped blossom petal (kind 1)
layout(points,invocations=8) in; layout(triangle_strip,max_vertices=26) out; in vec4 vA0[]; in vec4 vA1[]; in vec4 vR0[]; in vec4 vR1[]; in vec2 vI[];
out vec3 p0; out vec3 p1; out vec3 nn; out vec3 ll;
vec3 qr(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
vec3 H(float a,float b){float s=sin(b);float x=.95*pow(sin(a),3.),y=.80*cos(a)-.31*cos(2.*a)-.12*cos(3.*a)-.06*cos(4.*a);return vec3(vec2(x,y)*pow(s,.75),.42*cos(b));}
vec3 P(float u,float v){float w=sin(PI*pow(v,.62))*.50*(1.-.0*v);float y=v-.10*exp(-pow(u*5.,2.))*step(.9,v);return vec3(u*w,y-.5,.34*u*u*w+.22*(v-.4)*(v-.4));}
void put(vec3 v,vec3 n,vec3 l){p0=vA0[0].xyz+qr(vR0[0],v*vA0[0].w);p1=vA1[0].xyz+qr(vR1[0],v*vA1[0].w);nn=qr(vR0[0],n);ll=l;EmitVertex();}
void main(){if(vA0[0].w<=0.)return;int j=gl_InvocationID;if(vI[0].x<.5){for(int i=0;i<=12;i++){float a=6.28319*float(i)/12.;for(int k=0;k<2;k++){float b=PI*(float(j+k)/8.*.98+.01);vec3 v=H(a,b),e=normalize(cross(H(a+.02,b)-v+1e-6,H(a,b+.02)-v+1e-6));if(dot(e,v)<0.)e=-e;put(v,e,v);}}EndPrimitive();}
    else if(j<4){for(int i=0;i<=8;i++){float y=float(i)/8.;for(int k=0;k<2;k++){float u=float(j+k)/2.-1.;vec3 v=P(u,y),e=normalize(cross(P(u+.02,y)-v+1e-6,P(u,y+.02)-v+1e-6));put(v,e,vec3(u,y,0));}}EndPrimitive();}}
