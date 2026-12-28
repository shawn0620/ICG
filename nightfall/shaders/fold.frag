in vec2 rim;in vec3 W;flat in vec4 bend;out vec4 pixel;     // rg screen offset, b crack light
void main(){
    float w=max(fwidth(rim.x)*1.6,.006);float e=smoothstep(w,0.,rim.x),inner=smoothstep(w*.7,0.,min(rim.y,1.-rim.x-rim.y))*.22*smoothstep(1.,.5,rim.x);
    float id,c=crack(W.xy*3.1+W.z*2.3,id);
    pixel=vec4(bend.xy*(.35+.65*rim.x),bend.z*(e+inner+smoothstep(.03,.0,c)*.32*(1.-rim.x)),0.);}
