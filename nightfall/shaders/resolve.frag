// Per sub-frame: distortion, contact occlusion from depth, and rack focus. Eight rotated sub-frames average the noise away.
in vec2 st;out vec4 pixel;uniform sampler2D img,warp,dep;uniform float weight,turn_,aspect2,tanF;uniform vec2 rack;
float lin(float z){return .05*16000./(16000.-z*(16000.-.05));}
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+turn_*17.)*43758.5453);}
void main(){vec3 w=texture(warp,st).rgb;vec2 o=clamp(w.rg,-.12,.12);vec2 u=st+o;float zr=texture(dep,u).x,z=lin(zr),a=rnd(st)*6.283;
    vec3 c;
    if(rack.x>.01){float mine=abs(1.-rack.y/z);c=vec3(0);float n=0.;                                                // thin lens: circle of confusion from depth
        for(int i=0;i<14;i++){float r=sqrt((float(i)+.5)/14.),k=a+float(i)*2.39996;vec2 d=vec2(cos(k),sin(k)*aspect2)*r*.030*rack.x;float zi=lin(texture(dep,u+d).x),ci=min(abs(1.-rack.y/zi),1.),cc=min(mine,1.);
            float ok=step(r,ci+.03)*(zi<z-.05?1.:step(r,cc+.03));c+=min(texture(img,u+d).rgb,vec3(18.))*ok;n+=ok;}
        c=n>0.?c/n:texture(img,u).rgb;}
    else c=vec3(texture(img,st+o*1.05).r,texture(img,u).g,texture(img,st+o*.94).b);
    if(zr<.99999&&z<140.){float R=clamp(.55/(z*tanF*2.),.004,.07),oc=0.;                                               // contact shadows where surfaces meet
        for(int i=0;i<8;i++){float r=(float(i)+.6)/8.,k=a+float(i)*2.39996;vec2 d=vec2(cos(k),sin(k)*aspect2)*r*R;float za=lin(texture(dep,u+d).x),zb=lin(texture(dep,u-d).x),dz=z-.5*(za+zb);oc+=smoothstep(.012,.10,dz/(1.+z*.02))*smoothstep(1.4,.5,dz);}
        c*=1.-.62*oc/8.*smoothstep(140.,70.,z);}
    c+=vec3(.10,1.15,1.35)*w.b;
    float sky=step(.99999,zr);pixel=vec4(min(c,vec3(24.))*weight,sky*weight);}
