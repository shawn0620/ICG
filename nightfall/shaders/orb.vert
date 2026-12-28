uniform vec4 orb;uniform vec3 camR,camU;uniform mat4 vp;out vec2 q;out vec3 W;
void main(){q=vec2((gl_VertexID&1)*2-1,(gl_VertexID>>1)*2-1)*3.6;W=orb.xyz+(camR*q.x+camU*q.y)*orb.w;gl_Position=vp*vec4(W,1);}
