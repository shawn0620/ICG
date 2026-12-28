in vec3 point,normal;
in vec3 ax,ay,az,origin;in vec4 tint;      // per instance: scaled axes, centre, colour + material
uniform mat4 vp;uniform float carve;uniform vec4 slip[6];          // xyz slide of a severed building top, w amount
out vec3 P,N,L;flat out vec3 half_;flat out vec4 C;flat out vec3 O_;flat out float part;flat out float melt;
void main(){
    vec3 q=point,n=normal;
    P=origin+ax*q.x+ay*q.y+az*q.z;
    N=normalize(ax*n.x/dot(ax,ax)+ay*n.y/dot(ay,ay)+az*n.z/dot(az,az));
    L=q;half_=vec3(length(ax),length(ay),length(az));C=tint;O_=origin;
    part=fract(tint.a);vec3 Q=P;                // .2/.6: lower piece of cut 0/1, .3/.7: the piece that slides
    if(part>.01&&fract(part*10.)>.55){int j=int(part*10.);Q+=slip[j].xyz*slip[j].w;}
    melt=0.;                                    // the running mirror reaches a building: it is drawn upwards, leans and twists before it comes apart
    if(carve>.5&&domK.y>.5&&int(tint.a)!=20){float u=domW.w-length(origin-domW.xyz);melt=(1.-domK.z)*smoothstep(3.,58.,u)*step(length(origin.xz-domA.xz),domA.w)*step(length(eye-domA.xyz),domA.w+1.);float s=hash(floor((origin.xz+10.)/20.)),e=hash(floor((origin.xz+10.)/20.)+9.);
        Q.y*=1.+melt*(.35+1.1*s);vec2 c=origin.xz-Q.xz;float w=melt*melt*(e-.5)*.03*Q.y;Q.xz=origin.xz-mat2(cos(w),sin(w),-sin(w),cos(w))*c+(vec2(e,s)-.5)*melt*melt*Q.y*.75;}
    gl_Position=vp*vec4(Q,1);}
