// Rest space -> world: volume preserving squash, lean, travelling wobble, then the rigid frame
uniform mat3 frameM[2]; uniform vec3 frameT[2]; uniform vec4 squash[2],wobble[2];      // stretch, lean x, lean z, belly | amp x, amp z, phase, twist
vec3 deform(vec3 v,int s){vec4 q=squash[s],w=wobble[s];float h=v.y;float tw=w.w*h;v.xz=mat2(cos(tw),sin(tw),-sin(tw),cos(tw))*v.xz;v.y*=q.x;v.xz*=inversesqrt(q.x)*(1.+q.w*exp(-h*3.5));v.xz+=q.yz*h*h+w.xy*sin(h*4.-w.z)*h;return frameM[s]*v+frameT[s];}
vec3 deformN(vec3 v,vec3 n,int s){float e=.004;vec3 a=deform(v,s);vec3 X=deform(v+vec3(e,0,0),s)-a,Y=deform(v+vec3(0,e,0),s)-a,Z=deform(v+vec3(0,0,e),s)-a;return normalize(cross(Y,Z)*n.x+cross(Z,X)*n.y+cross(X,Y)*n.z);}
