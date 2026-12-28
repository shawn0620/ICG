// GEOMETRY SHADER 2 - one point becomes a jagged polygon of folded space (A's power).
layout(points) in;
layout(triangle_strip,max_vertices=21) out;
in V2G{vec4 pos;vec4 dir;vec2 life;}v[];
uniform mat4 vp;
out vec2 rim;out vec3 W;flat out vec4 bend;
void main(){
    vec4 p=v[0].pos,d=v[0].dir;float s=v[0].life.y;if(d.w<=0.001&&v[0].life.x<=0.001)return;
    vec3 n=normalize(d.xyz),t=normalize(cross(n,vec3(.13,1,.07))),b=cross(n,t);
    vec2 push=vec2(hash(s+.2)-.5,hash(s+.9)-.5);
    vec3 q[7];for(int i=0;i<7;i++){float a=6.2831853*(float(i)+.55*(hash(s+float(i))-.5))/7.;
        q[i]=p.xyz+(t*cos(a)+b*sin(a))*p.w*(.55+.65*hash(s*3.+float(i)));}
    for(int i=0;i<7;i++){
        bend=vec4(push*d.w,v[0].life.x,s);
        rim=vec2(1.,0.);W=p.xyz;gl_Position=vp*vec4(p.xyz,1);EmitVertex();
        rim=vec2(0.,0.);W=q[i];gl_Position=vp*vec4(W,1);EmitVertex();
        rim=vec2(0.,1.);W=q[(i+1)%7];gl_Position=vp*vec4(W,1);EmitVertex();EndPrimitive();}}
