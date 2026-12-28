// Shared by every pass: constants, hashing, the noise volume, and the soft-body deformation.
#define PI 3.14159265
uniform sampler3D noiseTex;                    // r fbm, g ridged, b billow, a second fbm; tiles
float hash1(float n){return fract(sin(n*127.1)*43758.5453);}
float hash2(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 hash3(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float sat(float x){return clamp(x,0.,1.);}
