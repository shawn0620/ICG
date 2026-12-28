// GEOMETRY SHADER 3 - one point becomes a glow, a velocity-stretched spark, a dust puff or a sheet of paper.
layout(points) in;
layout(triangle_strip,max_vertices=4) out;
in V2G{vec4 pos;vec4 col;vec4 vel;}v[];
uniform mat4 vp;uniform vec3 camR,camU;
out vec2 uv;out vec3 W;flat out vec4 C;flat out int kind;flat out float seed;flat out float size;
void main(){
    vec3 p=v[0].pos.xyz;float s=v[0].pos.w;int k=int(v[0].vel.w+.5);if(s<=0.||v[0].col.a<=.001)return;
    vec3 r=camR*s,u=camU*s;seed=hash(dot(v[0].col.rgb,vec3(3.1,7.7,1.3))+v[0].vel.x*.137+v[0].vel.z*.071);
    if(k==1){vec3 d=v[0].vel.xyz;float l=length(d);d/=max(l,1e-4);vec3 e=normalize(eye-p);
        r=normalize(cross(d,e))*s;u=d*(s+l*mix(.004,.020,hash(seed*91.)));}
    if(k==5){vec3 d=v[0].vel.xyz;float l=length(d);d/=max(l,1e-4);r=normalize(cross(d,normalize(eye-p)))*s*(1.-min(l*.03,.35));u=d*s*(1.+min(l*.16,2.2));}      // a torn string of gel
    if(k==4){vec3 d=v[0].vel.xyz;r=normalize(cross(d,normalize(eye-p)))*s;u=d;}                 // invisible blade: a long thin sliver
    if(k==3){float a=v[0].vel.x,b=v[0].vel.y;r=vec3(cos(a),sin(b)*.5,sin(a))*s;u=normalize(cross(r,vec3(sin(b),cos(b),.3)))*s*1.4;}
    if(k==2){float a=seed*6.28;vec3 r0=r;r=r*cos(a)+u*sin(a);u=u*cos(a)-r0*sin(a);}
    for(int i=0;i<4;i++){uv=vec2((i&1)*2-1,(i>>1)*2-1);W=p+r*uv.x+u*uv.y;C=v[0].col;kind=k;size=s;
        gl_Position=vp*vec4(W,1);EmitVertex();}
    EndPrimitive();}
