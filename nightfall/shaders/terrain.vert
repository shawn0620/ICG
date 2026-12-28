// Geometry clipmap: one grid, drawn once per level at doubling scale around the camera.
in vec2 cell;                       // integer grid coordinate
uniform mat4 vp;uniform float unitSize;uniform float gridN;
uniform sampler2D heights;uniform float span;
out vec3 P;out vec4 T;
vec4 tex(vec2 xz){return textureLod(heights,xz/span+.5,0.);}
void main(){
    vec2 snap=floor(eye.xz/(unitSize*2.))*unitSize*2.;
    vec2 xz=cell*unitSize+snap;
    T=tex(xz);
    // near the outer rim blend to the next coarser level so rings meet without cracks
    vec2 odd=mod(cell,2.);
    vec4 coarse=.5*(tex(xz-odd*unitSize)+tex(xz+odd*unitSize));
    float rim=clamp((max(abs(cell.x),abs(cell.y))/gridN-.72)/.24,0.,1.);
    T=mix(T,coarse,rim);
    P=vec3(xz.x,T.r-2.,xz.y);
    gl_Position=vp*vec4(P,1);}
