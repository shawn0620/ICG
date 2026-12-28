in vec2 st;out vec4 pixel;uniform sampler2D img;uniform int first;
void main(){vec2 p=1./vec2(textureSize(img,0));vec4 c=texture(img,st)*4.;
    for(int i=0;i<4;i++){vec2 o=vec2((i&1)*2-1,(i>>1)*2-1);c+=texture(img,st+o*p*1.5)*2.+texture(img,st+vec2(o.x*(1.-float(i&1&(i>>1))),o.y)*p*2.)*1.;}
    c/=16.;if(first==1){float l=max(c.r,max(c.g,c.b));c.rgb*=smoothstep(.75,2.2,l);}pixel=c;}
