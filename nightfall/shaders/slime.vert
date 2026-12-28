in vec3 point;uniform mat4 vp;uniform vec4 box;out vec3 W;
void main(){W=box.xyz+point*box.w;gl_Position=vp*vec4(W,1);}
