in vec2 uv; out vec4 o; uniform sampler2D img; uniform vec2 texel; uniform int first; uniform float exposure;
void main(){vec3 s=vec3(0);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 c=textureLod(img,uv+vec2(x,y)*texel*1.2,0.).rgb;if(first==1){c*=exposure;float l=max(c.r,max(c.g,c.b));c*=smoothstep(.9,3.5,l);c/=1.+l*.10;}s+=c*(2.-abs(float(x)))*(2.-abs(float(y)));}o=vec4(s/16.,1);}
