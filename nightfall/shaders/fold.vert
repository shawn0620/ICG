in vec4 pos;in vec4 dir;in vec2 life;out V2G{vec4 pos;vec4 dir;vec2 life;}o;     // xyz size | normal strength | glow seed
void main(){o.pos=pos;o.dir=dir;o.life=life;gl_Position=vec4(pos.xyz,1);}
