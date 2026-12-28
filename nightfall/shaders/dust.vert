in vec4 pos;in vec4 col;in vec4 vel;out V2G{vec4 pos;vec4 col;vec4 vel;}o;   // xyz size | rgb a | velocity kind
void main(){o.pos=pos;o.col=col;o.vel=vel;gl_Position=vec4(pos.xyz,1);}
