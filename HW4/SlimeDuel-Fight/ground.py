"""The battleground: a stone island in the lake that the fight tears up.

GROUND_GS is where the damage happens. The CPU only sends flat slabs; for every
crater in CRATERS the geometry shader sinks them into a bowl, throws up the rim,
tilts and pulls apart the slabs around it, hurls the innermost ones into the air
and adds the slab sides and the dark bedrock that show through the cracks.
"""
import numpy as np
from math import pi
from fx import NOISE, AERIAL
import world

# x, z (relative to the duel centre), radius, depth, time of impact
CRATERS = [(0.0, 0.0, 4.4, .8, 2.62), (9.2, -.6, 3.8, 1.5, 6.86), (-10.0, .5, 3.4, 1.4, 9.60),
           (-5.3, .25, 3.8, 1.7, 17.31), (-12.3, .4, 3.6, 1.5, 99.), (15.6, -2.8, 4.4, 1.8, 99.),
           (1.0, .5, 10.5, 2.7, 35.23)]
DEEPEST = 3.3
AXES = (22.5, 13.5)                  # half axes of the island

def edge_radius(x, z, centre):
    dx, dz = (x - centre[0]) / AXES[0], (z - centre[2]) / AXES[1]
    a = np.arctan2(dz, dx)
    return np.hypot(dx, dz) + .05 * np.sin(5 * a + 1.3) + .035 * np.sin(11 * a + .7)

def height(x, z, t, centre):
    """Smooth part of the surface at a world position; used to drop the fighters into the holes."""
    y = 0.
    fx_, fz_, fR, _, ft = CRATERS[-1]
    here = world.place(t)
    for i, (cx, cz, R, deep, t0) in enumerate(CRATERS):
        a = t - t0
        if a <= 0 or world.place(t0) != here: continue
        g = 1 - np.exp(-a * 18)
        if i < len(CRATERS) - 1 and t > ft:
            u = min(max((np.hypot(x - centre[0] - fx_, z - centre[2] - fz_) / fR - .5) / .5, 0.), 1.)
            g *= 1 - (1 - u * u * (3 - 2 * u)) * (1 - np.exp(-(t - ft) * 18))
        d = np.hypot(x - centre[0] - cx, z - centre[2] - cz)
        if d < R: y -= deep * (1 - (d / R) ** 2) * g
        y += deep * .34 * np.exp(-((d - R * 1.08) / (R * .2)) ** 2) * g
    return max(y, -DEEPEST)

def slabs(centre):
    """Triangles of the island: position, centre of the slab they belong to, random id."""
    rng = np.random.default_rng(3)
    step = .46
    xs = np.arange(-AXES[0] * 1.15, AXES[0] * 1.15, step); zs = np.arange(-AXES[1] * 1.15, AXES[1] * 1.15, step)
    X, Z = np.meshgrid(xs + centre[0], zs + centre[2])
    X = X + rng.uniform(-.16, .16, X.shape); Z = Z + rng.uniform(-.16, .16, Z.shape)
    r = edge_radius(X, Z, centre)
    u = np.clip((r - .92) / .12, 0, 1)
    Y = .045 + .025 * np.sin(X * 1.9) * np.sin(Z * 2.3) - .7 * u * u * (3 - 2 * u)
    cell = 1.25
    sx = np.arange(-AXES[0] * 1.2, AXES[0] * 1.2, cell); sz = np.arange(-AXES[1] * 1.2, AXES[1] * 1.2, cell)
    SX, SZ = np.meshgrid(sx + centre[0], sz + centre[2])
    SX = SX + rng.uniform(-.55, .55, SX.shape); SZ = SZ + rng.uniform(-.55, .55, SZ.shape)
    ids = rng.uniform(0, 1, SX.shape)
    def seed(x, z):
        i = int((x - centre[0] + AXES[0] * 1.2) / cell); j = int((z - centre[2] + AXES[1] * 1.2) / cell)
        best = None
        for a in range(max(j - 2, 0), min(j + 3, len(sz))):
            for b in range(max(i - 2, 0), min(i + 3, len(sx))):
                d = (SX[a, b] - x) ** 2 + (SZ[a, b] - z) ** 2
                if best is None or d < best[0]: best = (d, SX[a, b], SZ[a, b], ids[a, b])
        return best[1:]
    out = []
    P = np.stack([X, Y, Z], -1)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            a, b, c, d = P[j, i], P[j, i + 1], P[j + 1, i + 1], P[j + 1, i]
            for tri in ((a, c, b), (a, d, c)):
                m = sum(tri) / 3
                if edge_radius(m[0], m[2], centre) > 1.035: continue
                cx, cz, s = seed(m[0], m[2])
                for q in tri: out.append((*q, cx, cz, s))
    return np.array(out, 'f4')

def grass(centre):
    """Tufts scattered over the island; the grass shader removes the ones inside a crater."""
    rng = np.random.default_rng(11); out = []
    heads = rng.uniform((-AXES[0], -AXES[1]), (AXES[0], AXES[1]), (1500, 2))
    for hx, hz in heads:
        x, z = centre[0] + hx, centre[2] + hz
        r = edge_radius(x, z, centre)
        if r > .93: continue
        near = np.sin(x * .55 + 1.7) * np.sin(z * .8 + .4) + .5 * np.sin(x * .23 - z * .31)
        if near < .25 and r < .72: continue
        for _ in range(int(rng.integers(5, 16))):
            out.append((x + rng.normal(0, .22), .03, z + rng.normal(0, .22), rng.uniform(0, 1)))
    return np.array(out, 'f4')

def uniforms(prog, centre, off=(0., 0., 0.), island=0):
    """Craters of one island, at the place where that island is being drawn."""
    c = np.array([(centre[0] + off[0] + x, centre[2] + off[2] + z, R, t0 if t0 < 99 and world.place(t0) == island else 1e9) for x, z, R, d, t0 in CRATERS], 'f4')
    prog['crat'].write(c.tobytes())
    if 'deep' in prog: prog['deep'].write(np.array([d for *_, d, t0 in CRATERS], 'f4').tobytes())

NC = len(CRATERS)
GROUND_VS = """#version 330
in vec3 pos;in vec2 plate;in float seed;out vec3 vP;out vec2 vC;out float vS;uniform vec3 off;
void main(){vP=pos+off;vC=plate+off.xz;vS=seed;}"""

GROUND_GS = """#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=18) out;
in vec3 vP[];in vec2 vC[];in float vS[];
uniform mat4 vp;uniform float t;uniform vec4 crat[%d];uniform float deep[%d];uniform vec3 lensA,lensB;
out vec3 P,N;out float K,H;
vec3 top_[3];vec3 low_[3];
void put(vec3 p,vec3 n,float k,float h){P=p;N=n;K=k;H=h;gl_Position=vp*vec4(p,1);EmitVertex();}
void main(){
 vec2 c=vC[0];float s=vS[0];
 float crack=0.,heat=0.,fly=0.;vec2 away=vec2(0);float power=0.;
 float sink[3];sink[0]=sink[1]=sink[2]=0.;float tilt=0.;vec2 tdir=vec2(0);
 vec3 q[3];q[0]=vP[0];q[1]=vP[1];q[2]=vP[2];
 float last=max(t-crat[%d].w,0.);float keep[3];
 for(int v=0;v<3;v++)keep[v]=1.-(1.-smoothstep(.5,1.,distance(vP[v].xz,crat[%d].xy)/crat[%d].z))*(1.-exp(-last*18.));
 for(int i=0;i<%d;i++){
  float a=t-crat[i].w;if(a<=0.)continue;
  vec2 o=crat[i].xy;float R=crat[i].z,D=deep[i];
  float g=1.-exp(-a*18.);float dc=distance(c,o);
  float zone=(1.-smoothstep(R*1.0,R*1.75,dc));
  vec2 radial=normalize(c-o+1e-3);
  for(int v=0;v<3;v++){
   float d=distance(vP[v].xz,o);
   float w=i<%d?keep[v]:1.;
   if(d<R)sink[v]-=D*(1.-pow(d/R,2.))*g*w;
   sink[v]+=D*.34*exp(-pow((d-R*1.08)/(R*.2),2.))*g*w;
   q[v].xz=mix(q[v].xz,c,.11*zone*g);
  }
  float amp=zone*g*min(D,1.6)*mix(.18,1.,smoothstep(.45,.95,dc/R));
  if(i<%d)amp*=keep[0];
  if(amp>tilt){tilt=amp;tdir=radial;}
  crack=max(crack,zone*g);heat=max(heat,exp(-a*1.3)*zone);
  if(dc<R*.8&&s>.74&&a<6.&&!(t>crat[%d].w&&distance(c,crat[%d].xy)<crat[%d].z*.5)){away=radial;power=R*(.55+s);fly=a;}
 }
 if(t>crat[3].w&&t<17.96){tilt*=smoothstep(.62,1.08,distance(c,crat[3].xy+vec2(0.,1.))/crat[3].z);if(distance(c,crat[3].xy)<crat[3].z){fly=0.;power=0.;}}
 if(t>crat[%d].w)tilt*=smoothstep(.28,.75,distance(c,crat[%d].xy)/crat[%d].z);
 for(int v=0;v<3;v++){q[v].y+=max(sink[v],-%.2f);
  q[v].y+=(dot(vP[v].xz-c,tdir)*(s*1.3-.15)*.5+(s-.4)*.3)*tilt;}
 if(fly>0.){                                   // the slabs nearest the blow are thrown clear
  float v0=4.+6.*fract(s*7.3);float air=v0/7.;float u=min(fly/air,1.);
  vec3 mid=(q[0]+q[1]+q[2])/3.;
  for(int v=0;v<3;v++)q[v]=mix(q[v],mid,.35*u);
  vec3 axis=normalize(vec3(fract(s*3.1)-.5,fract(s*9.7)-.5,fract(s*5.3)-.5));float ang=u*(5.+8.*fract(s*11.));
  vec3 lift=vec3(away.x*power*u,max(v0*fly-7.*fly*fly,0.)+.15*u,away.y*power*u);
  for(int v=0;v<3;v++){vec3 r=q[v]-mid;r=r*cos(ang)+cross(axis,r)*sin(ang)+axis*dot(axis,r)*(1.-cos(ang));q[v]=mid+r+lift;}
  vec3 ab=lensB-lensA;vec3 m2=mid+lift;float k=clamp(dot(m2-lensA,ab)/dot(ab,ab),0.,1.);
  if(k<.9&&distance(m2,lensA+ab*k)<2.4)return;
 }
 vec3 n=normalize(cross(q[1]-q[0],q[2]-q[0]));if(n.y<0.&&fly==0.)n=-n;
 for(int v=0;v<3;v++)put(q[v],n,0.,heat);
 EndPrimitive();
 if(crack<.04)return;
 vec3 th=vec3(0,.30+.25*s,0);
 for(int e=0;e<2;e++){                        // two walls give the slab its thickness
  vec3 a=q[e],b=q[e+1];vec3 m=normalize(cross(b-a,vec3(0,-1,0))+1e-4);
  put(a,m,1.,heat);put(b,m,1.,heat);put(a-th,m,1.,heat);put(b-th,m,1.,heat);EndPrimitive();
 }
 for(int v=0;v<3;v++){vec3 p=vP[v];p.y+=max(sink[v],-%.2f)-.62;put(p,vec3(0,1,0),2.,heat);}   // bedrock
 EndPrimitive();
}""" % (NC, NC, NC - 1, NC - 1, NC - 1, NC, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, NC - 1, DEEPEST, DEEPEST)

GROUND_FS = """#version 330
in vec3 P,N;in float K,H;out vec4 o;
uniform vec3 eye,sun;uniform vec4 glow;uniform float dark,t;uniform mat4 sunmap;uniform sampler2D shade,mirror;
uniform vec2 res;uniform vec4 crat[%d];uniform vec3 bodies[2];uniform vec3 off;uniform int kind;
""" % NC + NOISE + AERIAL + """
void main(){
 vec3 n=normalize(N);vec3 view=normalize(eye-P);if(dot(n,view)<0.)n=-n;
 vec3 Q=P-off;Q.xz+=float(kind)*37.;float b=fbm(vec3(Q.xz*1.3,Q.y*2.));float e=.06;
 n=normalize(n-vec3(fbm(vec3((Q.xz+vec2(e,0))*1.3,Q.y*2.))-b,0.,fbm(vec3((Q.xz+vec2(0,e))*1.3,Q.y*2.))-b)*5.);
 vec3 alb=mix(vec3(.17,.12,.17),vec3(.46,.31,.29),smoothstep(.3,.72,b));
 if(kind==1)alb=mix(vec3(.075,.085,.11),vec3(.27,.25,.27),smoothstep(.3,.72,b));      // dark river stone
 if(kind==2)alb=mix(vec3(.30,.11,.07),vec3(.72,.40,.22),smoothstep(.3,.72,b));        // red sandstone
 alb*=.8+.4*vn(vec3(Q.xz*7.,P.y*7.));
 float moss=smoothstep(.52,.66,fbm(vec3(Q.xz*.33,4.)))*(kind==2?0.:1.);
 if(K<.5)alb=mix(alb,vec3(.16,.23,.10)*(.6+b),moss*smoothstep(-.35,-.02,P.y));
 if(K>.5)alb*=vec3(.62,.5,.55)*(.75+.35*sin(P.y*14.+b*6.));
 if(K>1.5)alb*=.34;
 float nl=max(dot(n,sun),0.);vec3 sp=(sunmap*vec4(P+n*.3,1)).xyz*.5+.5;float lit=1.;
 if(all(lessThan(abs(sp.xy-.5),vec2(.49)))){lit=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
   lit+=step(sp.z-.004,texture(shade,sp.xy+vec2(x,y)/1400.).r)/9.;}
 float dif=(smoothstep(.04,.14,nl)*.5+smoothstep(.42,.58,nl)*.5)*(.35+.65*lit);
 vec3 col=alb*(vec3(1.75,1.0,.66)*dif+vec3(.44,.36,.72)*(.55+.45*n.y)+vec3(.13,.09,.10));
 for(int i=0;i<2;i++){vec3 d=P-bodies[i];float h=max(-d.y,0.);
  col*=1.-.55*exp(-dot(d.xz,d.xz)*1.1/(1.+h*.3))*exp(-h*.22)*step(d.y,.2);}
 for(int i=0;i<%d;i++){float a=t-crat[i].w;if(a<=0.)continue;          // scorched, radially split
  vec2 r=P.xz-crat[i].xy;float d=length(r)/crat[i].z;
  float ray=abs(sin(atan(r.y,r.x)*9.+vn(vec3(r*.9,1.))*5.));
  float split=(1.-smoothstep(.0,.16,ray))*smoothstep(.5,.9,d)*(1.-smoothstep(1.2,2.5,d));
  col*=1.-.75*split;col*=1.-.35*(1.-smoothstep(.1,1.0,d));if(crat[i].w>1e8)continue;
  col+=vec3(2.6,.75,.14)*(split+.5*(1.-smoothstep(.0,.55,d))*smoothstep(.55,.8,vn(vec3(P.xz*3.,2.))))*exp(-a*1.1);}
 if(K>.5)col+=vec3(2.0,.5,.12)*H*H*smoothstep(.55,.8,vn(Q*4.));
 if(K<.5){                                                             // rain pools mirror the fight
  float lo=kind==0?.50:(kind==1?.40:.45);
  float wet=smoothstep(lo,lo+.07,fbm(vec3(Q.xz*(kind==2?.16:.34),9.)))*smoothstep(.96,.99,N.y/max(length(N),1e-4))*step(-.12,P.y);
  float damp=smoothstep(lo-.10,lo+.02,fbm(vec3(Q.xz*(kind==2?.16:.34),9.)));
  col*=1.-.28*damp;                                                    // soaked stone is darker
  float f=.20+.80*pow(1.-max(dot(n,view),0.),3.);
  vec2 uv=gl_FragCoord.xy/res;uv.y=1.-uv.y;
  vec3 ref=texture(mirror,uv+vec2(sin(Q.x*7.+t*3.),cos(Q.z*8.+t*2.))*.0025).rgb;
  col=mix(col,col*.22+ref*(.45+.65*f),wet*.92);
  col+=vec3(3.0,1.7,.8)*pow(max(dot(reflect(-view,vec3(0,1,0)),sun),0.),300.)*wet*lit;}
 vec3 l=glow.xyz-P;float d=length(l);
 col+=alb*vec3(.75,.2,1.6)*glow.w*max(dot(n,l/d),0.)*14./(2.+d*d*.25);
 col*=mix(1.,.42,dark);
 o=vec4(aerial(col,eye,P,P.y-off.y-22.*float(kind>0),sun,dark),1);}""".replace('%d', str(NC))
