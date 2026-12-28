uniform float layer;uniform mat4 vp;out vec3 P;        // one horizontal slice of the cloud deck, centred under the camera
void main(){vec2 q=vec2((gl_VertexID&1)*2-1,(gl_VertexID>>1)*2-1)*9000.;P=vec3(eye.x+q.x,layer,eye.z+q.y);gl_Position=vp*vec4(P,1);}
