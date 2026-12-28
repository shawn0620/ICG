// A line segment becomes a five sided tube: lightning, cables, bow string, stray wire
layout(lines) in; layout(triangle_strip,max_vertices=12) out; in vec4 vA0[]; in vec4 vA1[]; in vec3 vC[];
out vec3 p0; out vec3 p1; out vec3 nn; out vec3 ll;
void main(){if(vA0[0].w+vA0[1].w<=0.)return;vec3 d=normalize(vA0[1].xyz-vA0[0].xyz+1e-7),x=normalize(cross(d,abs(d.y)<.9?vec3(0,1,0):vec3(1,0,0))),y=cross(d,x);
    for(int i=0;i<=5;i++){float a=6.28319*float(i)/5.;vec3 n=x*cos(a)+y*sin(a);for(int k=0;k<2;k++){nn=n;ll=vC[k];p0=vA0[k].xyz+n*vA0[k].w;p1=vA1[k].xyz+n*vA1[k].w;EmitVertex();}}EndPrimitive();}
