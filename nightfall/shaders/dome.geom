// GEOMETRY SHADER 4 - the blue realm's shell. While whole it is one smooth sphere; when it fails every triangle is
// extruded into a slab that falls out of the sky, still carrying its part of the stars, and the city shows through the gap.
layout(triangles) in;layout(triangle_strip,max_vertices=14) out;
in vec3 d[];uniform mat4 vp;uniform vec4 dome;uniform float breakT;      // centre, radius | story time of collapse
out vec3 P,N,D;flat out float loose;
void vert(vec3 p,vec3 n,vec3 q){P=p;N=n;D=q;gl_Position=vp*vec4(p,1);EmitVertex();}
void main(){
    vec3 m=normalize(d[0]+d[1]+d[2]);float se=hash(m*31.7),t=S-breakT-.55*se-1.05*smoothstep(.0,.9,length(m-normalize(vec3(-.25,.55,-.80)))*.62);loose=step(0.,t);
    if(t<0.){for(int i=0;i<3;i++)vert(dome.xyz+d[i]*dome.w,d[i],d[i]);EndPrimitive();return;}
    vec3 c=dome.xyz+m*dome.w,v=-m*(1.+3.*se);c+=v*t-vec3(0,26.*t*t,0);
    if(c.y<-9.)return;
    vec3 a=normalize(vec3(hash(se*9.),hash(se*5.),hash(se*3.))-.5+1e-3);float w=t*(.7+1.9*se),s=sin(w),k=cos(w);
    vec3 q[3];for(int i=0;i<3;i++){vec3 r=(d[i]-m)*dome.w*.94;q[i]=c+r*k+cross(a,r)*s+a*dot(a,r)*(1.-k);}
    vec3 n=normalize(cross(q[1]-q[0],q[2]-q[0])),h=n*.35;
    for(int i=0;i<3;i++)vert(q[i]+h,n,d[i]);EndPrimitive();
    vert(q[0]-h,-n,d[0]);vert(q[2]-h,-n,d[2]);vert(q[1]-h,-n,d[1]);EndPrimitive();
    for(int i=0;i<4;i++){int j=i%3;vec3 r=normalize(q[j]-c);vert(q[j]+h,r,d[j]);vert(q[j]-h,r,d[j]);}EndPrimitive();}
