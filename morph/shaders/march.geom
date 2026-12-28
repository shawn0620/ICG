// Marching cubes: one point per grid cell in, up to five new triangles of skin out
layout(points) in; layout(triangle_strip,max_vertices=15) out; flat in int cell[];
layout(std430,binding=7) readonly buffer Tab{int tri[];}; uniform sampler3D fieldTex; uniform vec3 lo,hi; uniform ivec3 dim;
out vec3 p0; out vec3 p1; out vec3 nn; out vec3 ll;
const ivec3 K[8]=ivec3[8](ivec3(0,0,0),ivec3(1,0,0),ivec3(1,1,0),ivec3(0,1,0),ivec3(0,0,1),ivec3(1,0,1),ivec3(1,1,1),ivec3(0,1,1));
const ivec2 E[12]=ivec2[12](ivec2(0,1),ivec2(1,2),ivec2(2,3),ivec2(3,0),ivec2(4,5),ivec2(5,6),ivec2(6,7),ivec2(7,4),ivec2(0,4),ivec2(1,5),ivec2(2,6),ivec2(3,7));
void main(){ivec3 c=ivec3(cell[0]%(dim.x-1),(cell[0]/(dim.x-1))%(dim.y-1),cell[0]/((dim.x-1)*(dim.y-1)));float f[8];int k=0;
    for(int i=0;i<8;i++){f[i]=texelFetch(fieldTex,c+K[i],0).r;if(f[i]<0.)k|=1<<i;}if(k==0||k==255)return;
    vec3 st=(hi-lo)/vec3(dim-1);
    for(int i=0;i<15;i++){int e=tri[k*16+i];if(e<0)break;ivec2 v=E[e];float a=f[v.x],b=f[v.y];vec3 g=vec3(c)+mix(vec3(K[v.x]),vec3(K[v.y]),clamp(a/(a-b),0.,1.));
        vec3 u=(g+.5)/vec3(dim),o=1.2/vec3(dim);
        vec3 n=vec3(textureLod(fieldTex,u+vec3(o.x,0,0),0.).r-textureLod(fieldTex,u-vec3(o.x,0,0),0.).r,textureLod(fieldTex,u+vec3(0,o.y,0),0.).r-textureLod(fieldTex,u-vec3(0,o.y,0),0.).r,textureLod(fieldTex,u+vec3(0,0,o.z),0.).r-textureLod(fieldTex,u-vec3(0,0,o.z),0.).r)/st;n=normalize(n+1e-9);
        vec2 ff=textureLod(fieldTex,u,0.).rg;ll=lo+g*st;p0=deform(ll,0);p1=deform(ll-n*clamp(ff.g-ff.r,-.4,.4),1);nn=deformN(ll,n,0);EmitVertex();if(i%3==2)EndPrimitive();}
}
