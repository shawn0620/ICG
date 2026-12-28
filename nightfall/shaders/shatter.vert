in vec3 pos;in vec4 info;in vec3 vel;in vec4 paint;      // info: t0, kind, seed, thickness
out V2G{vec3 pos;vec4 info;vec3 vel;vec4 paint;}o;
void main(){o.pos=pos;o.info=info;o.vel=vel;o.paint=paint;gl_Position=vec4(pos,1);}
