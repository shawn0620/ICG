"""The big map: an alpine lake, the river valley below it and a canyon of red stone pillars.

The fight is choreographed around one spot. To move it across a large world,
offset(t) says where that spot currently is: fighters and cameras stay in their
own coordinates and every piece of scenery is drawn shifted by -offset(t). A
fast change of the offset is a flight across the map.

Terrain is a height field built here (ridged noise, carved lake basin and river,
sun shadows and ambient occlusion baked per vertex). The forests are grown by a
geometry shader from one point per tree. The sunset sky with its cumulus is ray
marched once into a panorama when the renderer starts.
"""
from pathlib import Path
from math import pi
import numpy as np
from PIL import Image
from fx import NOISE, AERIAL

ROOT = Path(__file__).resolve().parent
CENTRE = np.array((-5., 0., 0.))                       # the duel centre in choreography coordinates
# where each battlefield lies in the world
LOCS = (np.array((0., 0., 0.)), np.array((60., -22., 70.)), np.array((-66., -22., 70.)))
LOW = -22.                                             # water level of the valley
TO_VALLEY, TO_CANYON = (6.08, 6.90), (18.42, 21.45)    # story seconds spent travelling

def offset(t):
    a, b = TO_VALLEY
    if t <= a: return LOCS[0]
    if t < b:
        u = (t - a) / (b - a); u = u * u * (3 - 2 * u) * .45 + (1 - (1 - u) ** 2) * .55
        return LOCS[0] + (LOCS[1] - LOCS[0]) * u + np.array((0., 15. * np.sin(pi * u), 0.))   # an arc over the rim
    a, b = TO_CANYON
    if t <= a: return LOCS[1]
    if t < b:                                          # a hard launch, a steady cruise, a short brake
        x, T, up, down = t - a, b - a, .16, .55
        v = 1. / (T - up / 2 - down / 2)
        if x < up: u = v * x * x / (2 * up)
        elif x < T - down: u = v * (x - up / 2)
        else: u = 1 - v * (T - x) ** 2 / (2 * down)
        return LOCS[1] + (LOCS[2] - LOCS[1]) * u + np.array((0., 13. * np.sin(pi * u) ** .7, 0.))
    return LOCS[2]

def place(t):
    """Which battlefield the action is on."""
    return 0 if t < 6.45 else (1 if t < 19.9 else 2)

def sun_direction():
    s = np.array((-.55, .34, -.76)); return s / np.linalg.norm(s)

# ------------------------------------------------------------------ height field
_P = np.random.default_rng(21).random((256, 256))
def _noise(x, z):
    """Value noise with its derivatives."""
    ix, iz = np.floor(x).astype(int), np.floor(z).astype(int); fx, fz = x - ix, z - iz
    u, du = fx * fx * (3 - 2 * fx), 6 * fx * (1 - fx); v, dv = fz * fz * (3 - 2 * fz), 6 * fz * (1 - fz)
    a, b = _P[ix & 255, iz & 255], _P[(ix + 1) & 255, iz & 255]
    c, d = _P[ix & 255, (iz + 1) & 255], _P[(ix + 1) & 255, (iz + 1) & 255]
    k = a - b - c + d
    return (a + (b - a) * u + (c - a) * v + k * u * v, du * ((b - a) + k * v), dv * ((c - a) + k * u))

def _ridged(x, z, octaves=6):
    """Sharp crests with smooth, sediment-filled valleys (slope damped octaves)."""
    total = np.zeros_like(x); sx = np.zeros_like(x); sz = np.zeros_like(x); amp, weight = .5, 1.
    for i in range(octaves):
        n, dx, dz = _noise(x + 17.3 * i, z + 41.9 * i)
        r = 1 - np.abs(n * 2 - 1); r = r * r
        sx += dx * amp; sz += dz * amp
        total += amp * r * weight / (1 + .45 * (sx * sx + sz * sz)) ** .5
        weight = np.clip(r * 1.6, .25, 1.)
        x, z = (x * 1.6 + z * 1.2), (z * 1.6 - x * 1.2); amp *= .52
    return total

def _fbm(x, z, octaves=4):
    s, a = 0., .5
    for i in range(octaves):
        s = s + a * _noise(x * 2 ** i + 3.1 * i, z * 2 ** i + 7.7 * i)[0]; a *= .5
    return s

def _smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)

def river_z(x): return 70. + 7. * np.sin((x - 60.) * 2 * pi / 126.) + 3. * np.sin(x * .021) * _smooth(75., 160., np.abs(x))

def heights(x, z):
    """World height at world coordinates (arrays)."""
    wob = (_fbm(x * .045, z * .045) - .47)
    # rolling valley floor
    h = LOW - 1.2 + 4.5 * (_fbm(x * .03 + 9, z * .03) - .45)
    # ranges rise away from the river, the plateau and the three arenas
    dr = np.abs(z - river_z(x)) - 26. + 18 * wob
    dp = np.hypot((x + 5.) / 1.35, z) - 52.
    away = _smooth(0., 75., np.minimum(dr, dp))
    r = _ridged(x * .0135 + 3.7, z * .0135 + 1.2)
    north = _smooth(-35., -150., z) + _smooth(95., 190., z) * .75 + _smooth(100., 210., np.abs(x))
    h = h + away * r * (30. + 58. * np.clip(north, 0, 1.3)) + away * 2.5
    # hills beside the river valley
    h = h + _smooth(0., 30., dr) * _smooth(-2., 16., dp) * (_ridged(x * .05, z * .05, 4) * 11.)
    # the river
    wide = 24. + 7. * _fbm(x * .02, 0 * x + 5.)
    bed = _smooth(wide + 9., wide - 4., np.abs(z - river_z(x)) + 9 * wob)
    h = h * (1 - bed) + (LOW - 3.2) * bed
    # the plateau holding the first lake
    d = np.hypot((x + 5.) / 1.25, z) + 7 * wob
    top = -3.2 + _smooth(29., 37., d) * (6.2 + 7.5 * _ridged(x * .07 + 5, z * .07, 4) * (1 + 1.3 * _smooth(5., -30., z)))
    mesa = _smooth(52., 39., d + 5 * (_ridged(x * .11, z * .11, 4) - .4))
    h = np.where(d < 60, h * (1 - mesa) + np.maximum(top, h) * mesa, h)
    # far side of the lake is closed by a range, with a gap for the sunset
    gap = 1 - .75 * np.exp(-((x + 92.) / 34.) ** 2)
    h = h + _smooth(-50., -95., z) * _smooth(-230., -130., z) * _ridged(x * .019 + 11, z * .019, 6) * 34 * gap
    return h

def _axis(lo, hi, a, b, fine, coarse):
    out = [lo]
    while out[-1] < hi:
        p = out[-1]; out.append(p + (fine if a <= p <= b else coarse))
    return np.array(out)

class Land:
    def __init__(self):
        xs = _axis(-330., 330., -150., 140., 1.05, 3.4); zs = _axis(-290., 240., -55., 112., 1.05, 3.6)
        X, Z = np.meshgrid(xs, zs); H = heights(X, Z)
        # a regular grid of the same surface for shadows, occlusion, water depth and tree placement
        self.x0, self.z0, self.cell = -330., -290., 1.5
        gx = self.x0 + np.arange(441) * self.cell; gz = self.z0 + np.arange(355) * self.cell
        GX, GZ = np.meshgrid(gx, gz); self.grid = heights(GX, GZ).astype('f4')
        e = .6
        nx = -(heights(X + e, Z) - heights(X - e, Z)); nz = -(heights(X, Z + e) - heights(X, Z - e))
        N = np.stack([nx, np.full_like(X, 2 * e), nz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        light = self.shadow(X, Z, H)
        blur = self.grid.astype('f8')
        for _ in range(3):
            for axis in (0, 1):
                blur = sum(np.roll(blur, k, axis) for k in range(-3, 4)) / 7
        wide = self.sample(X, Z, blur)
        ao = np.clip(1 + (H - wide) * .09, .42, 1.12)
        V = np.stack([X, H, Z], -1)
        self.vertices = np.concatenate([V, N, light[..., None], ao[..., None]], -1).astype('f4').reshape(-1, 8)
        ny, nxs = X.shape
        i = np.arange((ny - 1) * nxs).reshape(ny - 1, nxs)[:, :-1]
        self.indices = np.stack([i, i + nxs, i + 1, i + 1, i + nxs, i + nxs + 1], -1).astype('i4').ravel()

    def sample(self, x, z, grid=None):
        g = self.grid if grid is None else grid
        u = np.clip((x - self.x0) / self.cell, 0, g.shape[1] - 1.001); v = np.clip((z - self.z0) / self.cell, 0, g.shape[0] - 1.001)
        i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
        return (g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v + g[j + 1, i + 1] * u * v)

    def shadow(self, X, Z, H):
        """Soft sun shadows, marched over the height field toward the low sun."""
        s = sun_direction(); flat = np.hypot(s[0], s[2]); rise = s[1] / flat
        light = np.ones_like(H); d = 1.6
        while d < 190:
            h = self.sample(X + s[0] / flat * d, Z + s[2] / flat * d)
            clear = (H + .35 + rise * d - h) / (.05 * d + .5)
            light = np.minimum(light, np.clip(clear, 0, 1)); d *= 1.09
        return light

    def trees(self):
        """One record per tree: foot, height, random number, kind (0 pine, 1 blossom), sunlight."""
        rng = np.random.default_rng(31)
        n = 90000
        x = rng.uniform(-230, 190, n); z = rng.uniform(-170, 150, n)
        h = self.sample(x, z)
        slope = np.hypot(self.sample(x + 1.5, z) - self.sample(x - 1.5, z), self.sample(x, z + 1.5) - self.sample(x, z - 1.5)) / 3
        clump = _fbm(x * .06 + 2, z * .06 + 8)
        level = np.where(np.hypot((x + 5) / 1.25, z) < 48, 0., LOW)
        keep = (h > level + .7) & (slope < 1.15) & (h < 24 + 8 * _fbm(x * .05, z * .05)) & (clump > .46)
        for i, o in enumerate(LOCS):                          # keep the arenas and the flight path open
            c = CENTRE + o
            keep &= np.hypot((x - c[0]) / 27., (z - c[2]) / 19.) > 1
        keep &= ~((np.abs(z - 70) < 16) & (x > -75) & (x < 75))
        red = x < -48 - 20 * _fbm(x * .04, z * .04)           # the red canyon is nearly bare
        keep &= ~(red & (rng.random(n) < .9))
        idx = np.nonzero(keep)[0]
        if len(idx) > 7500: idx = rng.choice(idx, 7500, replace=False)
        x, z, h = x[idx], z[idx], h[idx]
        size = rng.uniform(1.3, 3.4, len(idx)) * (1 + .35 * (clump[idx] - .46) * 3)
        near_b = np.hypot(x - 55, z - 70) < 75
        kind = ((near_b & (rng.random(len(idx)) < .16)) | (rng.random(len(idx)) < .015)).astype('f8')
        size = np.where(kind > .5, size * .8, size)
        light = self.shadow(x, z, h + size * .5)
        return np.stack([x, h - .25, z, size, rng.random(len(idx)), kind, light], -1).astype('f4')

def load_texture(ctx, name):
    im = Image.open(ROOT / 'assets' / name).convert('RGB')
    if im.width > 1024: im = im.resize((1024, 1024), Image.LANCZOS)
    t = ctx.texture(im.size, 3, im.tobytes()); t.build_mipmaps(); t.filter = ctx.LINEAR_MIPMAP_LINEAR, ctx.LINEAR
    t.anisotropy = 4.
    return t

# ------------------------------------------------------------------ shared shading
TERRAIN_VS = """#version 330
in vec3 pos,nrm;in float light,occ;uniform mat4 vp;uniform vec3 off;out vec3 P,W,N;out float L,A;
void main(){W=pos;P=pos-off;N=nrm;L=light;A=occ;gl_Position=vp*vec4(P,1);}"""

TERRAIN_FS = """#version 330
in vec3 P,W,N;in float L,A;out vec4 o;
uniform vec3 eye,sun;uniform float dark,t;uniform vec4 glow;
uniform sampler2D rockn,grasst,sandt,soilt;
""" + NOISE + AERIAL + """
vec3 tri(sampler2D s,vec3 p,vec3 w){return texture(s,p.zy).rgb*w.x+texture(s,p.xz).rgb*w.y+texture(s,p.xy).rgb*w.z;}
void main(){
 vec3 n=normalize(N);vec3 w=pow(abs(n),vec3(4.));w/=w.x+w.y+w.z;
 float dist=length(P-eye);
 vec3 d1=tri(rockn,W*.11,w)*2.-1.,d2=tri(rockn,W*.41,w)*2.-1.;
 vec3 bump=vec3(d1.x+d2.x*.6,0.,d1.y+d2.y*.6);
 float macro=fbm(W*.055),fine=vn(W*.9);
 float red=smoothstep(-42.,-70.,W.x+14.*macro);
 float level=length(vec2((W.x+5.)/1.25,W.z))<47.?0.:-22.;
 float above=W.y-level;
 // bare stone in tilted strata
 float strata=.5+.5*sin(W.y*1.15+4.*vn(W*.13)+.35*W.x*.1);
 vec3 rock=mix(vec3(.17,.13,.17),vec3(.40,.31,.30),strata*.55+macro*.6);
 vec3 redrock=mix(vec3(.30,.10,.07),vec3(.72,.38,.20),strata*.8+macro*.3);
 redrock=mix(redrock,vec3(.82,.58,.38),smoothstep(.75,.95,.5+.5*sin(W.y*.62+2.*macro))*.6);
 rock=mix(rock,redrock,red);
 rock*=.72+.6*vn(W*vec3(.55,3.1,.55));
 vec3 g=tri(grasst,W*.16,w);g=pow(g,vec3(1.1))*mix(vec3(.85,1.0,.55),vec3(1.45,1.05,.55),smoothstep(.35,.65,macro));
 vec3 sand=texture(sandt,W.xz*.12).rgb*vec3(.85,.48,.30);
 float flat_=smoothstep(.66,.84,n.y+.14*(fine-.5));
 float green=flat_*(1.-red)*smoothstep(.3,1.4,above);
 vec3 alb=mix(rock,g*.78,green);
 alb=mix(alb,sand,flat_*red);
 alb=mix(alb,texture(soilt,W.xz*.1).rgb*vec3(.55,.42,.34),(1.-smoothstep(.2,1.6,above))*flat_);
 float snow=smoothstep(29.,37.,W.y+14.*(macro-.45)+4.*fine)*smoothstep(.45,.7,n.y)*(1.-red);
 alb=mix(alb,vec3(.86,.84,.92),snow);
 alb*=mix(.45,1.,smoothstep(-.1,.9,above));                       // wet band at the water line
 float near_=exp(-dist*.012);
 n=normalize(n+bump*(.95*near_+.18)*(1.-.8*snow)*(1.-.5*green));
 float nl=max(dot(n,sun),0.);
 vec3 col=alb*(vec3(2.55,1.38,.70)*nl*L+vec3(.34,.36,.72)*A*(.55+.45*n.y)+vec3(.30,.15,.10)*A*(.5-.5*n.y)+vec3(.05,.035,.06));
 vec3 view=normalize(eye-P);
 col+=vec3(1.25,.55,.30)*pow(1.-max(dot(n,view),0.),4.)*max(dot(-view,sun),0.)*(.25+.75*L)*.55;
 // waterfalls pouring off the plateau
 float rr=length(vec2((W.x+5.)/1.25,W.z));
 if(rr>34.&&rr<60.){
  float az=atan(W.z,(W.x+5.)/1.25);
  float fall=max(max(1.-abs(az-1.25)*16.,1.-abs(az-2.05)*22.),max(1.-abs(az-.52)*19.,1.-abs(az+2.75)*20.));
  fall*=smoothstep(-22.5,-19.,W.y)*(1.-smoothstep(-1.,1.5,W.y))*smoothstep(.95,.7,n.y);
  if(fall>0.){float streak=vn(vec3(az*140.,W.y*.55+t*9.,3.))*.65+vn(vec3(az*330.,W.y*1.4+t*15.,1.))*.35;
   vec3 foam=mix(vec3(.42,.46,.70),vec3(1.25,1.05,1.0),smoothstep(.35,.75,streak));
   col=mix(col,foam*(.75+.4*L),clamp(fall*1.6,0.,1.)*smoothstep(.2,.55,streak+fall*.4));}}
 vec3 lg=glow.xyz-P;float gd=length(lg);
 col+=alb*vec3(.75,.2,1.6)*glow.w*max(dot(n,lg/gd),0.)*14./(2.+gd*gd*.25);
 col*=mix(1.,.40,dark);
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""

TREE_VS = """#version 330
in vec3 pos;in float size,seed,kind,light;uniform vec3 off;out float Z,S,K,L;out vec3 Wp;
void main(){Wp=pos;Z=size;S=seed;K=kind;L=light;gl_Position=vec4(pos-off,1);}"""

TREE_GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=48) out;
in float Z[],S[],K[],L[];in vec3 Wp[];uniform mat4 vp;uniform vec3 eye;uniform float t,flip;uniform vec3 lensA,lensB;
out vec3 P,N,W;out float H,V,Kd,Li;
// one crown tier: a cone (or an inverted one) as a strip of rim/apex pairs
void tier(vec3 base,float y0,float y1,float r,int sides,float turn,float h0,float h1){
 for(int i=0;i<=sides;i++){
  float a=turn+float(i)*6.28318/float(sides);
  float jag=.82+.36*fract(sin(float(i%sides)*91.7+turn*13.)*437.5);
  vec3 radial=vec3(cos(a),0,sin(a));
  vec3 rim=base+radial*r*jag+vec3(0,y0+(jag-1.)*r*.35,0),apex=base+vec3(0,y1,0);
  vec3 nn=normalize(radial*abs(y1-y0)+vec3(0,(y1>y0?r:-r),0));
  P=rim;N=nn;W=Wp[0]+rim-base;H=h0;V=S[0];Kd=K[0];Li=L[0];gl_Position=vp*vec4(P,1);EmitVertex();
  P=apex;N=normalize(nn+vec3(0,y1>y0?1.:-1.,0));W=Wp[0]+apex-base;H=h1;gl_Position=vp*vec4(P,1);EmitVertex();}
 EndPrimitive();}
void main(){
 vec3 b=gl_in[0].gl_Position.xyz;float h=Z[0];
 vec4 c=vp*vec4(b+vec3(0,h*.5,0),1);
 if(c.w< -h||abs(c.x)>c.w+h*2.5||abs(c.y)>c.w+h*3.)return;
 vec3 ab=lensB-lensA;float u=clamp(dot(b-lensA,ab)/dot(ab,ab),0.,1.);
 if(u<.9&&distance(b+vec3(0,h*.5,0),lensA+ab*u)<h*.8+1.2)return;
 int sides=c.w<60.?7:5;
 b.x+=sin(t*1.7+S[0]*30.)*.03*h;
 float turn=S[0]*6.28;
 if(K[0]<.5){
  tier(b,h*.12,h*.62,h*.30,sides,turn,0.,.55);
  tier(b,h*.38,h*.84,h*.23,sides,turn+1.1,.3,.8);
  if(c.w<110.)tier(b,h*.62,h*1.10,h*.16,sides,turn+2.3,.55,1.);
 }else{
  tier(b,h*.55,h*1.02,h*.48,sides,turn,.55,1.);
  tier(b,h*.55,h*.16,h*.48,sides,turn,.55,.1);
  if(c.w<110.)tier(b,h*.78,h*1.18,h*.30,sides,turn+.8,.7,1.);
 }
}"""

TREE_FS = """#version 330
in vec3 P,N,W;in float H,V,Kd,Li;out vec4 o;uniform vec3 eye,sun;uniform float dark;uniform vec4 glow;
""" + NOISE + AERIAL + """
void main(){
 vec3 n=normalize(N);float tuft=vn(W*5.);n=normalize(n+(vec3(vn(W*7.),vn(W*7.+9.),vn(W*7.+21.))-.5)*1.1);
 vec3 alb=mix(vec3(.035,.085,.075),vec3(.12,.19,.07),V*H+.2*tuft);
 if(fract(V*7.3)>.86)alb=mix(vec3(.20,.10,.04),vec3(.55,.30,.07),H);        // a few turning gold
 if(Kd>.5)alb=mix(vec3(.50,.16,.32),vec3(1.0,.55,.72),H*.8+.3*tuft);
 alb*=.7+.6*tuft;
 float nl=max(dot(n,sun)*.7+.3,0.);vec3 view=normalize(eye-P);
 vec3 col=alb*(vec3(2.3,1.3,.70)*nl*Li*(.35+.65*H)+vec3(.34,.36,.70)*(.35+.65*H)+vec3(.05,.04,.06));
 col+=vec3(1.3,.62,.26)*pow(max(dot(-view,sun),0.),3.)*Li*H*H*.45;              // backlit crowns
 col*=mix(1.,.40,dark);
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""

WATER_VS = """#version 330
in vec2 xz;uniform mat4 vp;uniform vec3 off;uniform float level;uniform vec4 disc;out vec3 P,W;
void main(){vec2 w=disc.xy+xz*disc.zw;W=vec3(w.x,level,w.y);P=W-off;gl_Position=vp*vec4(P,1);}"""

WATER_FS = """#version 330
in vec3 P,W;out vec4 o;uniform vec3 eye,sun,off;uniform float t,dark,level,planar;uniform vec2 res;
uniform sampler2D mirror,normals,pano,depthmap;uniform vec4 rings[4],glow,arena,disc;uniform vec4 map_;
""" + NOISE + AERIAL + """
vec3 skycol(vec3 d){float el=asin(clamp(d.y,-.11,1.));float v=pow(clamp((el+.12)/1.69,0.,1.),1./1.5);
 return texture(pano,vec2(atan(d.z,d.x)/6.28318+.5,v)).rgb;}
void main(){
 if(disc.z<400.&&length((W.xz-disc.xy)/disc.zw)>1.)discard;
 vec2 p=P.xz;
 vec2 q_=(p-arena.xy)/arena.zw;float a_=atan(q_.y,q_.x);
 float shore=length(q_)+.05*sin(5.*a_+1.3)+.035*sin(11.*a_+.7);
 if(abs(level-off.y)<.5&&shore<.975)discard;
 float ground=texture(depthmap,(W.xz-map_.xy)/map_.zw).r;float deep=level-ground;
 if(deep<-.05)discard;
 vec2 n1=texture(normals,W.xz*.055+vec2(t*.021,t*.013)).rg*2.-1.;
 vec2 n2=texture(normals,W.zx*.19+vec2(-t*.037,t*.029)).rg*2.-1.;
 vec2 bend=n1*.6+n2*.4;
 float ring=0.;vec2 rb=vec2(0.);
 for(int i=0;i<4;i++){float a=t-rings[i].w;if(a<0.)continue;
  vec2 dv=p-rings[i].xz;float d=length(dv)-a*11.;float h=exp(-d*d*.9)*exp(-a*1.3);
  ring+=h;rb+=normalize(dv+1e-4)*h*sin(d*5.);}
 vec3 n=normalize(vec3(bend.x*.11+rb.x*.7,1.,bend.y*.11+rb.y*.7));
 vec3 view=normalize(eye-P);
 float f=.05+.95*pow(1.-max(dot(n,view),0.),4.);
 vec3 r=reflect(-view,n);r.y=abs(r.y);
 vec3 ref=skycol(r);
 if(planar>.5){vec2 uv=gl_FragCoord.xy/res;uv.y=1.-uv.y;ref=texture(mirror,uv+n.xz*vec2(.11,.07)).rgb;}
 vec3 body=mix(vec3(.09,.20,.20),vec3(.010,.030,.075),smoothstep(.2,2.6,deep));
 vec3 col=mix(body,ref,clamp(f*1.15+.22,0.,.97));
 float s=max(dot(reflect(-view,n),sun),0.);
 col+=vec3(5.,2.8,1.2)*pow(s,420.)*(1.-dark*.7)+vec3(1.6,.8,.35)*pow(s,40.)*.12*(.4+vn(vec3(W.xz*3.,t*5.)));
 float foam=(1.-smoothstep(.0,.55,deep))*smoothstep(.42,.72,vn(vec3(W.xz*2.3+bend,t*1.3)));
 if(abs(level-off.y)<.5)foam=max(foam,(1.-smoothstep(.975,1.035,shore))*smoothstep(.45,.75,vn(vec3(p*3.,t*1.5))));
 col=mix(col,vec3(1.15,1.0,1.05)*(1.-dark*.55),foam*.8+min(ring,1.)*.35);
 vec2 l=glow.xz-p;col+=vec3(.6,.15,1.3)*glow.w*exp(-dot(l,l)*.07)*1.4;
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""

# ------------------------------------------------------------------ the sky, painted once
PANO_SIZE = (3072, 960)
PANO_FS = """#version 330
in vec2 st;out vec4 o;uniform vec3 sun;uniform sampler3D puffs;
""" + NOISE + """
float n3(vec3 p){return textureLod(puffs,p,0.).r;}
float fine(vec3 p){return textureLod(puffs,p,0.).g;}
vec3 towers[5]=vec3[5](vec3(-7.6,1.35,-4.6),vec3(2.6,1.0,-10.2),vec3(9.6,1.25,-2.0),vec3(-9.0,.9,5.0),vec3(4.0,1.1,9.0));
vec3 bulk[5]=vec3[5](vec3(2.0,1.55,1.7),vec3(1.7,.95,1.4),vec3(1.9,1.45,1.8),vec3(2.2,1.1,2.0),vec3(2.0,1.2,1.9));
float density(vec3 p,bool detail){
 float billow=n3(p*.21+.13)*.65+n3(p*.57)*.35;
 float d=0.;
 // scattered fair weather cumulus, flat underneath
 float h=(p.y-1.55)/.75;
 if(h>0.&&h<1.){float cover=n3(vec3(p.x*.062,.37,p.z*.062));
  d=smoothstep(.74,.96,cover*.75+billow*.62-h*h*.55-(1.-smoothstep(0.,.12,h))*.3);}
 // towering summer clouds on the horizon
 for(int i=0;i<5;i++){vec3 q=(p-towers[i])/bulk[i];float r=length(q);
  if(r<1.7){float lump=n3(p*.36+float(i)*.31)*.9+n3(p*.93)*.45;
   d=max(d,smoothstep(.0,.22,1.05-r+(lump-.68)*1.25)*smoothstep(-.95,-.55,q.y));}}
 if(d>0.&&detail)d=clamp(d-(1.-d)*fine(p*1.45)*.9-fine(p*4.1)*.18,0.,1.);
 return d;}
void main(){
 float az=(st.x-.5)*6.28318;float el=-.12+1.69*pow(st.y,1.5);
 vec3 d=vec3(cos(el)*cos(az),sin(el),cos(el)*sin(az));
 float s=max(dot(d,sun),0.);float h=max(d.y,0.);
 float toward=max(dot(normalize(d.xz+1e-5),normalize(sun.xz)),0.);
 vec3 low=mix(vec3(.70,.50,.72),vec3(1.55,.78,.30),pow(toward,2.5));
 vec3 col=mix(low,mix(vec3(.62,.46,.74),vec3(1.05,.52,.50),pow(toward,2.)),smoothstep(0.,.09,h));
 col=mix(col,vec3(.24,.36,.72),smoothstep(.07,.30,h));
 col=mix(col,vec3(.055,.09,.30),smoothstep(.25,.95,h));
 col+=vec3(1.0,.48,.16)*pow(s,12.)*.55+vec3(.55,.20,.12)*pow(s,3.)*.35;
 // thin streaks of high cloud catching the last light
 if(d.y>.04){vec2 uv=d.xz/(d.y+.08);vec2 sv=vec2(uv.x*.35+uv.y*.12,uv.y*1.7);
  float c=fbm(vec3(sv*1.3,2.))*.7+fbm(vec3(sv*4.7,5.))*.3;
  float a=smoothstep(.50,.78,c)*smoothstep(.04,.22,d.y)*.62;
  col=mix(col,mix(vec3(.95,.50,.62),vec3(1.7,.95,.50),pow(s,3.)),a);}
 // ray march the cumulus
 if(d.y>-.04){
  float R=28.,dy=max(d.y,0.);
  float t=2.2,T=1.;vec3 acc=vec3(0);
  float jit=h13(vec3(gl_FragCoord.xy,1.));
  float mu=dot(d,sun);float phase=.55+1.7*pow(max(mu,0.),8.)+.25*max(mu,0.);
  float step_=.16;t+=step_*jit;float first=0.;
  for(int i=0;i<110&&t<17.&&T>.02;i++){
   vec3 p=d*t;p.y+=t*t/(2.*R)*(1.-dy);
   float rho=density(p,true);
   if(rho>.01){
    float tau=0.;for(int k=1;k<=5;k++)tau+=density(p+sun*(float(k)*float(k)*.045+.04),k<3)*(.10+.09*float(k));
    float beer=exp(-tau*3.0),powder=1.-exp(-rho*5.);
    vec3 amb=mix(vec3(.27,.20,.47),vec3(.72,.55,.86),clamp((p.y-1.)*.55,0.,1.));
    vec3 lit=vec3(1.95,1.05,.55)*beer*phase*(.55+.45*powder)+vec3(.45,.20,.24)*exp(-tau*.8)*.55;
    vec3 c=amb*.75+lit;
    float a=1.-exp(-rho*step_*7.5);
    if(first==0.)first=t;
    acc+=T*a*c;T*=1.-a;}
   t+=step_*(rho>.01?.7:1.25);}
  float haze=1.-exp(-max(first-6.,0.)*.09);
  vec3 cloud=acc/max(1.-T,1e-3);cloud=mix(cloud,col*1.04,haze*.55);
  col=mix(col,cloud,(1.-T)*smoothstep(-.04,.03,d.y));}
 o=vec4(col,1);}"""
