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
from fx import NOISE, AERIAL, CHISEL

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
        pit = np.zeros_like(H)                                # room under each island for the holes blown in it
        for o in LOCS:
            c = CENTRE + o
            pit = np.maximum(pit, _smooth(.97, .80, np.hypot((X - c[0]) / 22.5, (Z - c[2]) / 13.5)))
        V = np.stack([X, H - 4.5 * pit, Z], -1)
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
uniform vec3 eye,sun,glowc;uniform float dark,t;uniform vec4 glow;
uniform sampler2D rockn,grasst,sandt,soilt;
""" + NOISE + AERIAL + CHISEL + """
vec3 tri(sampler2D s,vec3 p,vec3 w){return texture(s,p.zy).rgb*w.x+texture(s,p.xz).rgb*w.y+texture(s,p.xy).rgb*w.z;}
uniform vec4 wash;
vec3 keyed(vec3 sunlight){return mix(sunlight,wash.rgb*1.45+vec3(.16),wash.a*.88);}
uniform float mirrorcut;             // set while the reflection is drawn: the lake bed must not hide the view from below
void main(){
 if(mirrorcut>.5&&P.y<-.12)discard;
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
 // level bands belong to the cliffs: on a slope they would read as contour lines on a map
 float slopey=smoothstep(.55,.80,n.y);
 rock=mix(rock,mix(vec3(.19,.14,.17),vec3(.37,.25,.22),smoothstep(.3,.7,fbm(W*.19+7.))),slopey*.8);
 rock=mix(rock,mix(vec3(.25,.11,.08),vec3(.50,.27,.16),smoothstep(.3,.7,fbm(W*.19+7.))),slopey*red*.8);
 rock*=mix(.82+.38*vn(W*vec3(.55,3.1,.55)),.70+.60*(vn(W*1.6)*.6+vn(W*4.1)*.4),slopey);
 // ribs and gullies running down the steep faces
 float steep=1.-smoothstep(.55,.82,n.y);
 vec3 gp=vec3(W.x*.42,W.y*.055,W.z*.42)+vec3(vn(W*.11),0.,vn(W*.11+5.))*1.3;
 float rib=vn(gp)*.65+vn(gp*vec3(2.6,1.9,2.6))*.35;
 float ribx=vn(gp+vec3(.12,0.,0.))*.65+vn(gp*vec3(2.6,1.9,2.6)+vec3(.31,0.,0.))*.35-rib;
 float ribz=vn(gp+vec3(0.,0.,.12))*.65+vn(gp*vec3(2.6,1.9,2.6)+vec3(0.,0.,.31))*.35-rib;
 float gully=(1.-smoothstep(.30,.47,rib))*steep;
 rock*=1.-.34*gully;rock*=1.+.22*smoothstep(.55,.75,rib)*steep;
 vec3 g=tri(grasst,W*.16,w);g=pow(g,vec3(1.1))*mix(vec3(.85,1.0,.55),vec3(1.45,1.05,.55),smoothstep(.35,.65,macro));
 vec3 sand=texture(sandt,W.xz*.12).rgb*vec3(.74,.43,.27)*mix(.56,1.04,smoothstep(.3,.7,fbm(W*.11+2.)));
 float flat_=smoothstep(.62,.86,n.y+.14*(fine-.5)+.20*(vn(W*.33+2.)-.5)+.14*(vn(W*2.3)-.5));   // a ragged, broken edge to the turf
 float green=flat_*(1.-red)*smoothstep(.3,1.4,above);
 vec3 alb=mix(rock,g*.78,green);
 alb=mix(alb,sand,flat_*red);
 alb=mix(alb,texture(soilt,W.xz*.1).rgb*vec3(.55,.42,.34),(1.-smoothstep(.2,1.6,above))*flat_);
 float snowh=W.y+14.*(macro-.45)+4.*fine+9.*(.47-rib);                  // snow reaches down the gullies in tongues
 float snow=smoothstep(31.,33.5,snowh)*smoothstep(.38,.52,n.y+.35*(.5-rib))*(1.-red);
 alb=mix(alb,vec3(.86,.84,.92),snow);
 alb*=mix(.45,1.,smoothstep(-.1,.9,above));                       // wet band at the water line
 // scrub: rounded bushes rooted across the open slopes, each with a lit crown and its own shadow
 float open_=smoothstep(.50,.66,n.y)*smoothstep(.5,1.6,above)*(1.-snow)*(1.-smoothstep(120.,230.,dist));
 float bush=0.,under=0.;
 float stony=smoothstep(.16,.42,n.y)*smoothstep(.5,1.6,above)*(1.-snow)*(1.-green*.85)*(1.-smoothstep(120.,230.,dist));   // bare faces too
 if(open_>0.||stony>0.){
  float bare=open_*(1.-green*.85),fine_=1.-smoothstep(45.,110.,dist);
  // stone breaking through the soil in faceted outcrops
  vec3 op=W*vec3(.34,.30,.34),os=(W+sun*.8)*vec3(.34,.30,.34);
  float o0=vn(op+4.)*.62+vn(op*3.3+8.)*.38,o1=vn(os+4.)*.62+vn(os*3.3+8.)*.38;
  float crag=smoothstep(.555,.585,o0)*stony,cragsh=smoothstep(.54,.60,o1)*(1.-crag)*stony;
  if(crag>0.){vec4 st=chisel(W*vec3(.85,.55,.85)+vec3(vn(W*.8),vn(W*.8+7.),vn(W*.8+13.))*2.2+vec3(vn(W*2.9),vn(W*2.9+5.),vn(W*2.9+9.))*.6);n=normalize(n+st.xyz*1.25*crag);
   vec3 stone=mix(mix(vec3(.15,.12,.17),vec3(.34,.27,.29),vn(W*.8)),mix(vec3(.21,.08,.055),vec3(.47,.24,.13),vn(W*.8)),red);
   alb=mix(alb,stone*(.75+.5*vn(W*vec3(1.2,4.5,1.2)))*(1.-.32*(1.-smoothstep(0.,.05+fwidth(st.w),st.w))*smoothstep(.30,.62,vn(W*1.7+2.))),crag);}
  // cracked earth between them, and loose gravel
  if(fine_>0.){vec3 kink=vec3(vn(W*.9),vn(W*.9+7.),vn(W*.9+13.))*2.4+vec3(vn(W*3.1),vn(W*3.1+5.),vn(W*3.1+9.))*.7;   // bent hard, or the cells line up like tiles
   vec4 pl=chisel(W*vec3(.95,.55,.95)+kink);
   float split=(1.-smoothstep(0.,.035+fwidth(pl.w),pl.w))*smoothstep(.48,.68,vn(W*.22+31.))*(1.-crag)*bare*(1.-green);
   alb*=1.-.36*split*fine_;n=normalize(n+pl.xyz*.35*fine_*bare*(1.-crag)*(1.-green));
   float g1=vn(W*4.3),g2=vn(W*9.7+5.);
   alb*=mix(1.,.60+.62*smoothstep(.28,.72,g1)+.42*smoothstep(.68,.80,g2)-.10,bare*(1.-crag)*fine_);}
  // scrub in clumps with ragged crowns
  float grove=(fbm(W*.085+11.)-.5)*.75;
  vec3 bp=W*.95,away_=sun*.50;
  float b0=vn(bp)*.52+vn(bp*2.7+3.)*.30+vn(bp*7.3+1.)*.18+grove;
  float b1=vn(bp+away_)*.58+vn((bp+away_)*2.7+3.)*.34+.04+grove;
  bush=smoothstep(.575,.615,b0)*open_;under=max(cragsh*.8,smoothstep(.54,.66,b1)*(1.-bush)*open_);
  vec3 leaf=mix(mix(vec3(.028,.066,.058),vec3(.15,.18,.055),smoothstep(.35,.75,vn(W*1.9))),
                mix(vec3(.080,.040,.040),vec3(.22,.13,.055),vn(W*2.3+5.)),smoothstep(.52,.68,fbm(W*.14+21.))*.8);
  float leaves=vn(W*7.5)*.6+vn(W*15.)*.4;
  alb=mix(alb,leaf*(.35+1.35*smoothstep(.30,.72,leaves)),bush*.95);
  n=normalize(n+(vec3(vn(W*3.4),vn(W*3.4+3.),vn(W*3.4+8.))-.5)*2.4*bush);}
 float near_=exp(-dist*.012);
 // mottled woodland on the gentler green slopes
 float wood=green*smoothstep(.45,.62,fbm(W*.21+3.))*(1.-snow);
 alb*=1.-.45*wood*smoothstep(.35,.65,vn(W*1.7));
 n=normalize(n+bump*(.95*near_+.18)*(1.-.8*snow)*(1.-.5*green)-vec3(ribx,0.,ribz)*3.2*steep*(1.-.6*snow));
 float cliff=steep*(1.-.7*snow)*(1.-green)*(1.-smoothstep(110.,240.,dist));
 if(cliff>0.){vec3 warp=vec3(vn(W*.4),vn(W*.4+4.),vn(W*.4+9.))*.7;
  vec4 slab=chisel(W*vec3(.40,.095,.40)+warp*1.3);n=normalize(n+slab.xyz*.9*cliff);
  alb*=(1.-.19*(1.-smoothstep(0.,.05+fwidth(slab.w),slab.w))*cliff*smoothstep(.3,.6,vn(W*.17))*smoothstep(.35,.65,vn(W*.9+3.)))*(1.+.28*slab.x*cliff);}
 // green hanging from the rim and tufts rooted on the ledges
 float hang=smoothstep(.50,.66,vn(vec3(W.x*.55,W.y*.085,W.z*.55))*.7+vn(W*vec3(2.1,.55,2.1))*.3)
   *smoothstep(-13.,-1.,above)*(1.-smoothstep(.6,2.,above))*steep;
 float shelf=fract(W.y*.23+1.5*vn(W*.11)+.55*vn(W*.55)+.22*vn(W*1.9));
 float tuft_=smoothstep(.80,.90,shelf)*smoothstep(.56,.70,vn(W*.8+17.))*steep;
 float veg=max(hang,tuft_)*(1.-red)*(1.-snow)*(1.-smoothstep(120.,230.,dist));
 alb=mix(alb,mix(vec3(.040,.095,.055),vec3(.17,.23,.065),smoothstep(.35,.75,vn(W*3.1)))*(.7+.6*vn(W*7.)),veg);
 n=normalize(n+(vec3(vn(W*4.),vn(W*4.+3.),vn(W*4.+8.))-.5)*1.4*veg);
 float nd=dot(n,sun);float nl=max(nd,0.);
 float tone=smoothstep(-.03,.07,nd)*.42+smoothstep(.34,.44,nd)*.38+nl*.28;    // painted shadow, half tone, full sun
 tone*=(1.-.72*under)*mix(1.,.76,smoothstep(.30,.60,n.y)*(1.-green)*(1.-snow));                  // bushes shade the ground; open slopes are dull, not glazed
 // shadows of passing clouds give the far ranges their depth
 float shadow_=1.-.42*smoothstep(.48,.68,fbm(vec3(W.xz*.017+vec2(t*.035,t*.012),2.)))*smoothstep(40.,110.,dist);
 vec3 col=alb*(keyed(vec3(2.55,1.38,.70))*tone*L*shadow_+vec3(.34,.36,.72)*A*(.55+.45*n.y)+vec3(.30,.15,.10)*A*(.5-.5*n.y)+vec3(.05,.035,.06));
 col+=alb*vec3(.70,.28,.10)*smoothstep(-.03,.07,nd)*(1.-smoothstep(.34,.44,nd))*L*shadow_;   // warm edge of the light
 col*=mix(1.,.66+.68*rib,steep*(1.-.6*tone));                    // the ribs still read on the shaded faces
 // broken rock ledges: a sky-lit lip with its own shadow underneath
 float ly=W.y*.23+1.5*vn(W*.11)+.55*vn(W*.55)+.22*vn(W*1.9);float lf=fract(ly),lw=clamp(fwidth(ly),1e-3,.2);
 float cut=(1.-smoothstep(.46,.64,normalize(N).y))*smoothstep(.50,.72,vn(W*.21+9.))*(1.-green)*(1.-.7*snow)*(1.-smoothstep(.12,.2,lw));
 col*=1.-.34*smoothstep(.62,.86,lf)*(1.-smoothstep(.86,.86+lw,lf))*cut;
 col+=alb*(vec3(.18,.19,.40)*A+vec3(.80,.40,.17)*tone*L*shadow_)*smoothstep(.86,.86+lw,lf)*(1.-smoothstep(.93,1.,lf))*cut;
 vec3 view=normalize(eye-P);
 col+=vec3(1.25,.55,.30)*pow(1.-max(dot(n,view),0.),4.)*max(dot(-view,sun),0.)*(.25+.75*L)*.55;
 // waterfalls pouring off the plateau
 float rr=length(vec2((W.x+5.)/1.25,W.z));
 if(rr>34.&&rr<60.){
  float az=atan(W.z,(W.x+5.)/1.25);
  float fall=max(max(1.-abs(az-1.25)*16.,1.-abs(az-2.05)*22.),max(1.-abs(az-.52)*19.,1.-abs(az+2.75)*20.));
  fall*=smoothstep(-22.5,-19.,W.y)*(1.-smoothstep(-1.,1.5,W.y))*smoothstep(.72,.45,normalize(N).y);   // water only falls down a face
  if(fall>0.){float lat=az*52.;                                             // rock kept wet behind the falling water
   float body=clamp(fall*1.7,0.,1.);
   float run=vn(vec3(lat*3.1,-W.y*.35-t*2.6,5.));
   col*=1.-.42*body;
   col+=body*(.10+.55*smoothstep(.55,.85,run))*vec3(.20,.30,.48)+body*vec3(.9,.6,.35)*smoothstep(.72,.92,run)*max(dot(n,sun),0.)*.5;
   float boil=(1.-smoothstep(-21.5,-18.5,W.y))*smoothstep(.3,.7,vn(vec3(lat*1.7,W.y*1.6+t*3.,t*2.)));
   col=mix(col,vec3(1.12,1.02,1.04),boil*body*.8);}}
 vec3 lg=glow.xyz-P;float gd=length(lg);
 col=mix(col,mix(vec3(.50,.40,.72),vec3(.98,.60,.50),pow(max(dot(-view,sun),0.),2.)),.20*smoothstep(75.,230.,dist)*(1.-dark));   // each far range a step paler
 col+=alb*glowc*glow.w*max(dot(n,lg/gd),0.)*14./(2.+gd*gd*.25);
 col*=mix(1.,.40,dark);
 vec3 air_=aerial(col,eye,P,W.y,sun,dark);
 float far_=smoothstep(85.,170.,dist);
 if(far_>0.){
  float ridge=1.-abs(2.*vn(vec3(W.x*.11,W.y*.018,W.z*.11)+vec3(vn(W*.07),0.,0.)*1.6)-1.);  // spurs running down
  float high=smoothstep(0.,30.,W.y);
  vec3 form=mix(vec3(.30,.22,.50),vec3(1.05,.58,.40),smoothstep(.45,.85,ridge)*(.35+.65*max(nd,0.)));
  form=mix(form,vec3(1.30,1.02,.95),snow*(.4+.6*smoothstep(.5,.9,ridge)));
  air_=mix(air_,form*(1.-.6*dark),far_*(.20+.42*high));
  air_=mix(air_,mix(vec3(.66,.50,.72),vec3(.13,.07,.24),dark),far_*(1.-smoothstep(-8.,14.,W.y+5.*vn(W*.045+t*.04)))*.6);}
 o=vec4(air_,1);}"""

TREE_VS = """#version 330
in vec3 pos;in float size,seed,kind,light;uniform vec3 off;out float Z,S,K,L;out vec3 Wp;
void main(){Wp=pos;Z=size;S=seed;K=kind;L=light;gl_Position=vec4(pos-off,1);}"""

TREE_GS = """#version 330
#extension GL_ARB_gpu_shader5 : enable
layout(points,invocations=4) in;layout(triangle_strip,max_vertices=53) out;   // 53 x 19 components stays under the 1024 every GPU allows
in float Z[],S[],K[],L[];in vec3 Wp[];uniform mat4 vp;uniform vec3 eye;uniform float t,flip;uniform vec3 lensA,lensB;
out vec3 P,N,W;out float H,V,Kd,Li;out vec2 U;
float rnd_(float n){return fract(sin(n*12.9898+S[0]*78.233)*43758.5453);}
void corner(vec3 p,vec3 n,vec3 base,float h,vec2 uv){
 P=p;N=n;W=Wp[0]+p-base;H=h;V=S[0];Kd=K[0];Li=L[0];U=uv;gl_Position=vp*vec4(P,1);EmitVertex();}
// A tree close to the lens is built from separate boughs or blossom clumps, thirteen to each of three invocations.
void boughs(vec3 b,float h,float turn){
 for(int j=0;j<13;j++){
  int i=(gl_InvocationID-1)*13+j;float fi=float(i);
  if(K[0]<.5){
   float f=(fi+.5)/39.,r=h*(.40*(1.-f)+.09)*(.8+.45*rnd_(fi)),y=h*(.13+.88*f)+h*.03*(rnd_(fi+7.)-.5);
   float a=turn+fi*2.39996+(rnd_(fi+3.)-.5)*.7;
   vec3 out_=vec3(cos(a),0,sin(a)),side=vec3(-out_.z,0,out_.x),nn=normalize(out_*.6+vec3(0,.9,0));
   vec3 mid=b+out_*r*.58+vec3(0,y+r*.02,0);
   corner(b+vec3(0,y+r*.42,0),nn,b,f*.8,vec2(0,0));
   corner(mid+side*r*.40-vec3(0,r*.10,0),normalize(nn+side*.5),b,f,vec2(-1,.55));
   corner(mid-side*r*.40-vec3(0,r*.10,0),normalize(nn-side*.5),b,f,vec2(1,.55));
   corner(b+out_*r*1.22+vec3(0,y-r*.24,0),nn,b,min(f+.2,1.),vec2(0,1.15));
   EndPrimitive();
  }else{
   float yy=1.-2.*(fi+.5)/39.,rr=sqrt(max(1.-yy*yy,0.)),a=fi*2.39996+turn;
   vec3 d=vec3(cos(a)*rr,yy*.72,sin(a)*rr);
   vec3 c=b+vec3(0,h*.70,0)+d*h*.43*(.82+.36*rnd_(fi));
   vec3 nn=normalize(d+vec3(0,.25,0)),side=normalize(cross(nn,vec3(.31,.95,.07))),up_=cross(side,nn);
   float z=h*.19*(.75+.5*rnd_(fi+11.)),tone=clamp(.55+.6*yy+.3*(rnd_(fi+5.)-.5),0.,1.);
   corner(c-side*z-up_*z,nn,b,tone,vec2(-1,-1));
   corner(c+side*z-up_*z,nn,b,tone,vec2(1,-1));
   corner(c-side*z+up_*z,nn,b,tone,vec2(-1,1));
   corner(c+side*z+up_*z,nn,b,tone,vec2(1,1));
   EndPrimitive();
  }
 }}
// one crown tier: a cone (or an inverted one) as a strip of rim/apex pairs
void tier(vec3 base,float y0,float y1,float r,int sides,float turn,float h0,float h1){
 for(int i=0;i<=sides;i++){
  float a=turn+float(i)*6.28318/float(sides);
  float jag=(.82+.36*fract(sin(float(i%sides)*91.7+turn*13.)*437.5))*(i%2==0?1.16:.76);   // boughs stick out
  vec3 radial=vec3(cos(a),0,sin(a));
  vec3 rim=base+radial*r*jag+vec3(0,y0+(jag-1.)*r*.35,0),apex=base+vec3(0,y1,0);
  vec3 nn=normalize(radial*abs(y1-y0)+vec3(0,(y1>y0?r:-r),0));
  U=vec2(-9);P=rim;N=nn;W=Wp[0]+rim-base;H=h0;V=S[0];Kd=K[0];Li=L[0];gl_Position=vp*vec4(P,1);EmitVertex();
  U=vec2(-9);P=apex;N=normalize(nn+vec3(0,y1>y0?1.:-1.,0));W=Wp[0]+apex-base;H=h1;V=S[0];Kd=K[0];Li=L[0];gl_Position=vp*vec4(P,1);EmitVertex();}
 EndPrimitive();}
void main(){
 vec3 b=gl_in[0].gl_Position.xyz;float h=Z[0];
 vec4 c=vp*vec4(b+vec3(0,h*.5,0),1);
 if(c.w< -h||abs(c.x)>c.w+h*2.5||abs(c.y)>c.w+h*3.)return;
 vec3 ab=lensB-lensA;float u=clamp(dot(b-lensA,ab)/dot(ab,ab),0.,1.);
 if(u<.9&&distance(b+vec3(0,h*.5,0),lensA+ab*u)<h*.8+1.2)return;
 int sides=c.w<60.?7:6;
 b.x+=sin(t*1.7+S[0]*30.)*.03*h;
 float turn=S[0]*6.28;
 if(c.w<48.){
  if(gl_InvocationID>0){boughs(b,h,turn);return;}
  if(K[0]<.5){                                   // a slim dark core behind the boughs
   tier(b,h*.10,h*.58,h*.17,7,turn,0.,.45);
   tier(b,h*.40,h*.86,h*.13,7,turn+1.1,.2,.6);
   tier(b,h*.66,h*1.08,h*.08,7,turn+2.3,.4,.8);
  }else{
   tier(b,h*.66,h*.96,h*.27,7,turn,.45,.8);
   tier(b,h*.66,h*.20,h*.09,7,turn,.3,.1);
  }
  return;
 }
 if(gl_InvocationID>0)return;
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
in vec3 P,N,W;in float H,V,Kd,Li;in vec2 U;out vec4 o;uniform vec3 eye,sun;uniform float dark;uniform vec4 glow;
""" + NOISE + AERIAL + """
uniform vec4 wash;
vec3 keyed(vec3 sunlight){return mix(sunlight,wash.rgb*1.45+vec3(.16),wash.a*.88);}
void main(){
 vec3 n=normalize(N);float tuft=vn(W*5.);
 bool card=U.x>-5.;
 if(card){                                                        // ragged needles, or a knot of petals
  if(Kd<.5){float e=abs(U.x);if(e>.22+.62*fract(U.y*5.5+e*.8)||U.y>1.12)discard;}
  else if(length(U)>.60+.55*vn(vec3(U*2.8,V*61.+H*17.)))discard;
  if(dot(n,eye-P)<0.&&Kd<.5)n=normalize(n+vec3(0,-.4,0));
 }else if(abs(dot(n,normalize(eye-P)))<.52&&vn(W*vec3(8.,13.,8.))>.54&&distance(eye,P)<110.)discard;
 n=normalize(n+(vec3(vn(W*7.),vn(W*7.+9.),vn(W*7.+21.))-.5)*1.1);
 vec3 alb=mix(vec3(.035,.085,.075),vec3(.12,.19,.07),V*H+.2*tuft);
 if(fract(V*7.3)>.86)alb=mix(vec3(.20,.10,.04),vec3(.55,.30,.07),H);        // a few turning gold
 if(Kd>.5)alb=mix(vec3(.50,.16,.32),vec3(1.0,.55,.72),H*.8+.3*tuft);
 alb*=.7+.6*tuft;
 if(card&&Kd>.5&&distance(eye,P)<48.){float f=vn(W*15.);alb*=.78+.45*f;alb=mix(alb,vec3(1.0,.86,.9),smoothstep(.70,.82,f));}   // single blooms
 alb*=.58+.62*smoothstep(.15,.85,fract(W.y*2.6+vn(W*2.2)*1.3));                 // bough over shaded bough
 float nd=dot(n,sun);vec3 view=normalize(eye-P);
 float nl=.10+smoothstep(-.20,-.06,nd)*.35+smoothstep(.20,.34,nd)*.45+max(nd,0.)*.25;   // clumps of light and shade
 vec3 col=alb*(keyed(vec3(2.3,1.3,.70))*nl*Li*(.30+.70*H)+vec3(.30,.34,.72)*(.30+.70*H)+vec3(.05,.04,.06));
 col+=vec3(1.0,.45,.14)*pow(max(1.-abs(dot(n,view)),0.),3.)*smoothstep(-.1,.5,nd)*Li*H*.55;   // warm rim on the sunny edge
 col+=vec3(1.3,.62,.26)*pow(max(dot(-view,sun),0.),3.)*Li*H*H*.45;              // backlit crowns
 col*=mix(1.,.40,dark);
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""

WATER_VS = """#version 330
in vec2 xz;uniform mat4 vp;uniform vec3 off;uniform float level;uniform vec4 disc;out vec3 P,W;
void main(){vec2 w=disc.xy+xz*disc.zw;W=vec3(w.x,level,w.y);P=W-off;gl_Position=vp*vec4(P,1);}"""

WATER_FS = """#version 330
in vec3 P,W;out vec4 o;uniform vec3 eye,sun,off;uniform float t,dark,level,planar;uniform vec2 res,fwd;
uniform sampler2D mirror,normals,pano,depthmap;uniform vec4 rings[8],glow,arena,disc;uniform vec4 map_,wash;
""" + NOISE + AERIAL + """
vec3 skycol(vec3 d){float el=asin(clamp(d.y,-.11,1.));float v=pow(clamp((el+.12)/1.69,0.,1.),1./1.5);
 return texture(pano,vec2(atan(d.z,d.x)/6.28318+.5,v)).rgb;}
void main(){
 if(disc.z<400.&&length((W.xz-disc.xy)/disc.zw)>1.)discard;
 if(level>-1.&&eye.y<P.y)discard;                       // the plateau pool is never seen from underneath
 if(level>-1.&&length(vec2((W.x+5.)/1.25,W.z))>40.5)discard;   // the pool ends inside the crest: nothing hangs past the cliff
 vec2 p=P.xz;
 vec2 q_=(p-arena.xy)/arena.zw;float a_=atan(q_.y,q_.x);
 float shore=length(q_)+.05*sin(5.*a_+1.3)+.035*sin(11.*a_+.7);
 if(abs(level-off.y)<.5&&shore<.975)discard;
 float ground=texture(depthmap,(W.xz-map_.xy)/map_.zw).r;float deep=level-ground;
 if(deep<-.05)discard;
 float dist=distance(eye,P),calm=1./(1.+dist*.018);                       // small waves flatten out far away
 vec2 n1=texture(normals,W.xz*.055+vec2(t*.021,t*.013)).rg*2.-1.;
 vec2 n2=texture(normals,W.zx*.19+vec2(-t*.037,t*.029)).rg*2.-1.;
 vec2 n3=texture(normals,W.xz*.47+vec2(t*.050,-t*.061)).rg*2.-1.;
 vec2 bend=n1*.55+n2*.32+n3*.22*calm;
 float ring=0.,crest=0.,churn0=0.;vec2 rb=vec2(0.);
 for(int i=0;i<8;i++){float a=t-rings[i].w;if(a<0.||a>2.2)continue;
  vec2 dv=p-rings[i].xz;float d=length(dv);vec2 out_dir=dv/max(d,1e-3);
  float ragged=vn(vec3(out_dir*7.,a*3.+float(i)))-.5;
  float R=1.1+a*8.6,x=d-R+ragged*.45,life=exp(-a*1.25)*(1.-smoothstep(1.6,2.2,a));
  float train=smoothstep(-6.5,-1.5,x)*(1.-smoothstep(.1,.7,x));            // crests trailing the front
  float ph=x*3.6;
  rb+=out_dir*(cos(ph)*train*life*1.15);
  crest+=smoothstep(.55,.98,sin(ph))*train*life;
  float front=exp(-x*x*13.)*smoothstep(.40,.62,vn(vec3(p*2.6,a*5.))*.62+vn(vec3(p*7.5,a*11.))*.38+.08); // lip torn into foam
  ring+=front*life*2.1+exp(-pow(x+2.3,2.)*14.)*life*.55*smoothstep(.45,.70,vn(vec3(p*3.1,a*4.)));
  float core=(1.-smoothstep(.4,1.3+a*3.2,d))*exp(-a*2.2);
  churn0+=core*smoothstep(.30,.68,vn(vec3(p*1.9-out_dir*a*5.,a*6.))*.65+vn(vec3(p*5.,a*9.))*.35+core*.25);}
 vec3 n=normalize(vec3(bend.x*.20*(.35+.65*calm)+rb.x*.7,1.,bend.y*.20*(.35+.65*calm)+rb.y*.7));
 vec3 view=normalize(eye-P);
 float f=.05+.95*pow(1.-max(dot(n,view),0.),4.);
 vec3 r=reflect(-view,n);r.y=abs(r.y);
 vec3 skyref=mix(skycol(r),wash.rgb*.16+vec3(.004,.003,.018),min(wash.a,1.)*.93);   // under a technique the water holds that sky, not the sunset
 vec3 ref=skyref;
 if(level<-1.){                                           // the valley lake traces its reflection to the plateau wall
  vec2 o2=vec2((W.x+5.)/1.25,W.z),d2=vec2(r.x/1.25,r.z);
  float A=dot(d2,d2),B=dot(o2,d2),C=dot(o2,o2)-52.*52.,D=B*B-A*C;
  if(D>0.&&A>1e-5){float s_=(-B+(C>0.?-sqrt(D):sqrt(D)))/A;
   if(s_>0.){vec2 h=o2+d2*s_;float az=atan(h.y,h.x);
    float top=-1.5+5.*(vn(vec3(az*11.,0.,3.))-.5)+2.*(vn(vec3(az*37.,1.,5.))-.5);
    float hy=W.y+r.y*s_;
    float fall=max(max(1.-abs(az-1.25)*16.,1.-abs(az-2.05)*22.),max(1.-abs(az-.52)*19.,1.-abs(az+2.75)*20.));
    vec3 wall=mix(vec3(.035,.028,.090),vec3(.20,.085,.105),vn(vec3(az*26.,hy*.22,7.)))*(1.-.5*dark);
    wall=mix(wall,vec3(.55,.62,.90),clamp(fall,0.,1.)*(.35+.65*vn(vec3(az*240.,hy*.3-t*3.,2.))));
    ref=mix(ref,wall,(1.-smoothstep(top-1.2,top+.4,hy))*.92);}}}
 if(planar>.5){vec2 uv=gl_FragCoord.xy/res;uv.y=1.-uv.y;
  // calm water holds a picture of what stands in it: a small sideways shiver, drawn out downwards, torn only where the ripples are
  vec2 wob=n.xz*vec2(.030,.055)+vec2((vn(vec3(W.xz*vec2(2.2,2.2),t*1.6))-.5)*.010,0.);float stretch=.004+.012*f;
  ref=texture(mirror,uv+wob).rgb*.40+texture(mirror,uv+wob+vec2(0.,stretch)).rgb*.22+texture(mirror,uv+wob-vec2(0.,stretch)).rgb*.22
     +texture(mirror,uv+wob+vec2(0.,stretch*2.4)).rgb*.08+texture(mirror,uv+wob-vec2(0.,stretch*2.4)).rgb*.08;
  ref=mix(ref,skyref,.04);}                                                // always a little of the open sky
 float depth_=max(deep,0.);
 vec3 shallow=vec3(.050,.31,.33),mid=vec3(.020,.135,.245),abyss=vec3(.012,.042,.130);
 vec3 body=mix(mix(shallow,mid,smoothstep(.15,1.4,depth_)),abyss,smoothstep(1.2,3.6,depth_));
 // light playing over the shallow bed
 vec2 cu=W.xz*.9+bend*.5;
 float caus=pow(1.-abs(vn(vec3(cu,t*.8))-vn(vec3(cu*1.3+5.,t*.7))),9.);
 body+=vec3(.10,.30,.24)*caus*(1.-smoothstep(.2,1.6,depth_))*calm;
 body*=mix(1.,.45,dark);
 vec3 col=mix(body,ref*vec3(.88,.98,1.10),clamp(f*.95+(planar>.5?.58:.20),0.,.93));
 // painted ripple strokes: long thin glints lying across the line of sight
 vec2 across=normalize(vec2(-fwd.y,fwd.x)+1e-5);                        // one direction for the whole picture, or the strokes bend into rings
 vec2 st_=vec2(dot(W.xz,across)*.52,dot(W.xz,vec2(-across.y,across.x))*1.7)+n1*.8+n2*.3;
 float stroke=smoothstep(.66,.76,vn(vec3(st_,t*.55)))*smoothstep(.45,.62,vn(vec3(st_*2.7,t*.9+4.)))
   *smoothstep(.40,.66,vn(vec3(W.xz*.17,t*.2)));                          // in patches, where a breeze touches down
 col+=(skyref*.55+vec3(.07,.10,.16)*(1.-dark))*stroke*(planar>.5?.24:.60);
 col*=1.-.20*smoothstep(.62,.72,vn(vec3(st_*1.4+9.,t*.45)));               // and the darker troughs between them
 float s=max(dot(reflect(-view,n),sun),0.);float sunk=1.-.96*min(wash.a,1.);   // no sun under a technique's sky
 col+=sunk*vec3(5.,2.8,1.2)*pow(s,420.)*(1.-dark*.7)+vec3(1.6,.8,.35)*pow(s,40.)*.12*(.4+vn(vec3(W.xz*3.,t*5.)));
 vec2 sg=W.xz*2.6+bend*1.4,sc=floor(sg);float tw=h13(vec3(sc,floor(t*9.)));
 float dot_=1.-smoothstep(.08,.30,length((fract(sg)-.5)*vec2(1.,1.6)));                  // small round sparks, not squares
 col+=sunk*vec3(4.2,2.8,1.6)*step(.955,tw)*dot_*smoothstep(.55,.9,pow(s,12.))*(1.-dark*.8)*calm;   // sun glitter
 // foam: a ragged lace where water meets stone, then thin lines drifting outward
 float grain=vn(vec3(W.xz*2.3+bend,t*1.3))*.65+vn(vec3(W.xz*6.5-bend,t*2.1))*.35;
 // surf is broken into stretches that come and go, so a shoreline never reads as a drawn outline
 float patchy=smoothstep(.34,.70,vn(vec3(W.xz*.42,t*.35))*.7+vn(vec3(W.xz*1.7+4.,t*.8))*.3);
 float foam=(1.-smoothstep(.0,.55,deep))*smoothstep(.40,.62,grain)*(.25+.75*patchy);
 foam=max(foam,(1.-smoothstep(.02,.14,deep))*.8*patchy*smoothstep(.25,.6,grain));
 float band=1.-smoothstep(.0,.12,abs(fract(deep*2.2-t*.45+grain*.45)-.5));
 foam=max(foam,band*(1.-smoothstep(.18,.55,deep))*smoothstep(.52,.70,vn(vec3(W.xz*1.3,t*.4)))*.70*patchy);
 if(abs(level-off.y)<.5){
  float out_=(shore-.985)*16.;                                             // distance from the island bank
  float lace=(1.-smoothstep(.05,.55,out_))*smoothstep(.40,.60,grain);
  float wave=(1.-smoothstep(.0,.13,abs(fract(out_*.75-t*.45+grain*.3)-.5)))*(1.-smoothstep(.4,2.6,out_))*smoothstep(.42,.62,vn(vec3(p*.7,t*.35)));
  foam=max(foam,max(lace*(.20+.55*patchy),wave*.7));}
 // churned white water under the falls
 if(level<-1.){float rr=length(vec2((W.x+5.)/1.25,W.z));float az=atan(W.z,(W.x+5.)/1.25);
  float near_=max(max(1.-abs(az-1.25)*9.,1.-abs(az-2.05)*12.),max(1.-abs(az-.52)*11.,1.-abs(az+2.75)*11.));
  float churn=near_*(1.-smoothstep(56.,66.,rr))*smoothstep(46.,50.,rr);
  foam=max(foam,smoothstep(.30,.75,churn*(.6+.9*vn(vec3(W.xz*.9,t*3.)))));}
 col+=(skyref*.75+vec3(.08,.14,.22))*min(crest,1.)*.62*(1.-dark*.6);       // the sky caught on each crest
 // surf thinner than a pixel or two would break into a dashed line: let it melt into the water instead
 foam*=mix(1.,.08,max(smoothstep(.06,.30,fwidth(deep)),smoothstep(17.,42.,distance(eye,P))));
 col=mix(col,vec3(1.10,1.02,1.08)*(1.-dark*.55),min(foam,1.)*.82);
 // far off, the last pixels of water against a bank hold the bank's own shadow, not a bright stepped rim
 float bankside=1.-smoothstep(.0,.9,deep);
 if(level>-1.)bankside=max(bankside,smoothstep(37.8,40.3,length(vec2((W.x+5.)/1.25,W.z))));
 col=mix(col,col*vec3(.50,.48,.60),bankside*smoothstep(15.,30.,distance(eye,P)));
 float lace_=smoothstep(.28,.72,vn(vec3(W.xz*7.,t*2.))*.55+vn(vec3(W.xz*17.+bend*2.,t*3.))*.45);
 col=mix(col,vec3(1.02,1.06,1.18)*(1.-dark*.5),clamp((ring+churn0*1.3)*(.25+.95*lace_),0.,.82));
 vec2 l=glow.xz-p;col+=vec3(.6,.15,1.3)*glow.w*exp(-dot(l,l)*.07)*1.4;
 o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}"""

# ------------------------------------------------------------------ the sky, painted once
def cloud_layout(sun_az, seed=11):
    """Billows of each painted cumulus as (azimuth, elevation, radius, base), crown first so lower billows overlap it."""
    rng = np.random.default_rng(seed)
    specs = []
    for k in range(8):                                            # the great towers around the horizon
        az = sun_az + .46 + k * 2 * pi / 8 + rng.uniform(-.14, .14)
        great = k in (1, 3, 4, 6)
        specs.append((az, rng.uniform(.045, .09), rng.uniform(.26, .40) if great else rng.uniform(.16, .27),
                      rng.uniform(.36, .55) if great else rng.uniform(.18, .30), 76 if great else 52, False))
    for k in range(6):                                            # long fair-weather heaps higher up
        az = sun_az - .25 + k * 2 * pi / 6 + rng.uniform(-.3, .3)
        specs.append((az, rng.uniform(.34, .62), rng.uniform(.13, .24), rng.uniform(.045, .085), 44, True))
    blobs, bounds, ranges = [], [], []
    for az, base, half, tall, count, flat in specs:
        lean = 0. if flat else rng.uniform(-.35, .35)
        peaks = [(rng.uniform(-.35, .35), 1.), (rng.uniform(-.7, -.35), rng.uniform(.45, .72)),
                 (rng.uniform(.35, .7), rng.uniform(.3, .65))]
        top = lambda u: max(max(h * np.exp(-((u - c) / .40) ** 2) for c, h in peaks), .30 * (1 - u * u))
        one = []
        for i in range(count):
            if i < count // 6:                                    # broad footing
                u = -.85 + 1.7 * (i + .5) / (count // 6) + rng.uniform(-.08, .08); vv = .08
                r = tall * (rng.uniform(.55, .8) if flat else rng.uniform(.20, .27))
            elif i < count // 2:                                  # the body
                u = rng.uniform(-.8, .8); vv = rng.uniform(.15, .70) * top(u)
                r = tall * (rng.uniform(.35, .65) if flat else rng.uniform(.14, .22))
            else:                                                 # cauliflower crown and flanks
                u = rng.uniform(-.95, .95); vv = top(u) * rng.uniform(.62, .90)
                r = tall * (rng.uniform(.18, .38) if flat else rng.uniform(.06, .13))
            r = min(r, half * .42)
            lift = 0.
            if flat:                                              # ragged ends and an uneven belly, not a bar
                r *= max(1. - .75 * u * u, .25); lift = rng.uniform(-.25, .45) * tall + .18 * tall * np.sin(u * 4.1 + az * 7.)
            one.append((az + u * half * (1.25 if flat else 1.) + lean * vv * tall, base + max(vv * tall, r * .5) + lift, r,
                        base - .4 * tall if flat else base))
        one.sort(key=lambda b: -b[1])
        ranges.append((len(blobs), len(blobs) + len(one))); blobs += one
        arr = np.array(one)
        wide = np.abs(arr[:, 0] - az).max() + arr[:, 2].max() * 1.8
        bounds.append((az, wide / max(np.cos(base + tall), .5), base, (arr[:, 1] + arr[:, 2]).max()))
    blobs += [(0., -9., .001, 0.)] * (780 - len(blobs))
    return np.array(blobs, 'f4'), np.array(bounds, 'f4'), np.array(ranges, 'i4')


VOX = (160, 96, 40)                                          # voxels of one cumulus: across, up, in depth


def billow_noise(n=96, seed=11):
    """Tileable 3D cellular noise, bright in the middle of every cell: rounded heads with creases between them,
    the look of a growing cumulus. Red is the large billows, green the small ones."""
    rng = np.random.default_rng(seed)
    x = (np.arange(n) + .5) / n
    at = np.stack(np.meshgrid(x, x, x, indexing='ij'), -1).reshape(-1, 3)

    def cells(f):
        jitter = (rng.uniform(.05, .95, (f ** 3, 3))).reshape(f, f, f, 3)
        q = at * f; home = np.minimum(q.astype(int), f - 1); inside = q - home
        best = np.full(len(q), 9.)
        for step_ in np.ndindex(3, 3, 3):                         # nearest feature point, wrapping at the edges
            shift = np.array(step_) - 1
            i = (home + shift) % f
            d = jitter[i[:, 0], i[:, 1], i[:, 2]] + shift - inside
            np.minimum(best, (d * d).sum(1), out=best)
        return np.clip(1 - np.sqrt(best), 0, 1).astype('f4').reshape(n, n, n)

    def stretch(a):
        lo, hi = np.percentile(a, (1, 99)); return np.clip((a - lo) / (hi - lo), 0, 1)
    big = stretch(.65 * cells(4) + .35 * cells(8))
    small = stretch(.6 * cells(10) + .4 * cells(20))
    return (np.stack([big, small], -1) * 255 + .5).astype('u1').tobytes()


def cloud_volumes(blobs, ranges, bounds, seed=23):
    """Give every painted cumulus real depth: its billows become balls of vapour in a block of voxels.
    Returns the voxels of all clouds, stacked in depth, and for each the box they cover
    (half width, lowest and highest elevation, half depth), all in radians as seen from the middle."""
    rng = np.random.default_rng(seed)
    nx, ny, nz = VOX
    atlas = np.zeros((len(ranges) * nz, ny, nx), 'f4')
    boxes = np.zeros((len(ranges), 4), 'f4')
    for k, ((first, last), bb) in enumerate(zip(ranges, bounds)):
        b = blobs[first:last].astype('f8')
        squash = max(np.cos(bb[2]), .5)
        X = ((b[:, 0] - bb[0] + np.pi) % (2 * np.pi) - np.pi) * squash
        Y, R, base = b[:, 1], b[:, 2] * 1.10, b[:, 3]
        hx = float((np.abs(X) + R).max() * 1.05 + .035); y0 = float(min(base.min(), (Y - R).min()) - .01)
        y1 = float((Y + R).max() + .035); hz = float(max(hx * .42, R.max() * 1.6))
        boxes[k] = hx, y0, y1, hz
        xs = np.linspace(-hx, hx, nx); ys = np.linspace(y0, y1, ny); zs = np.linspace(-hz, hz, nz)
        block = atlas[k * nz:(k + 1) * nz]
        Z = rng.uniform(-1, 1, len(b)) * np.maximum(hz - R, 0) * .75
        for x, y, z, r, floor_ in zip(X, Y, Z, R, base):
            ix, iy, iz = (np.searchsorted(a, (c - r, c + r)) for a, c in ((xs, x), (ys, y), (zs, z)))
            if ix[1] <= ix[0] or iy[1] <= iy[0] or iz[1] <= iz[0]: continue
            gx = (xs[ix[0]:ix[1]] - x) ** 2; gy = (ys[iy[0]:iy[1]] - y) ** 2; gz = (zs[iz[0]:iz[1]] - z) ** 2
            d = np.sqrt(gz[:, None, None] + gy[None, :, None] + gx[None, None, :])
            flat = np.clip((ys[iy[0]:iy[1]] - floor_ + .004) / .018, 0, 1)          # level bases
            v = np.clip(1 - d / r, 0, 1) * flat[None, :, None]
            part = block[iz[0]:iz[1], iy[0]:iy[1], ix[0]:ix[1]]
            v *= .92
            part += v * (1 - part)                                   # neighbours flow into one mass
    return (np.clip(atlas * 1.6, 0, 1) * 255 + .5).astype('u1').tobytes(), (nx, ny, len(ranges) * nz), boxes


PANO_SIZE = (6144, 1920)
PANO_FS = """#version 330
in vec2 st;out vec4 o;uniform vec3 sun;uniform sampler3D puffs;
#define CLOUDS 14
uniform vec4 blobs[780];uniform vec4 bounds[CLOUDS];uniform ivec2 ranges[CLOUDS];
uniform vec4 boxes[CLOUDS];uniform sampler3D clouds,billows;
#define STEPS 110
""" + NOISE + """
// vapour at (across, elevation, depth) inside the block of one cumulus, its surface broken into small billows
float vapour(vec3 p,int k,vec4 bb,vec4 bx,bool fine){
 vec3 u=vec3(p.x/bx.x*.5+.5,(p.y-bx.y)/(bx.z-bx.y),p.z/bx.w*.5+.5);
 if(any(lessThan(u,vec3(0)))||any(greaterThan(u,vec3(1))))return 0.;
 float nz=float(textureSize(clouds,0).z)/float(CLOUDS);
 float v=texture(clouds,vec3(u.xy,(float(k)*nz+clamp(u.z*nz,.5,nz-.5))/(nz*float(CLOUDS)))).r;
 vec3 w=p+vec3(float(k)*.37,0.,0.);
 // a slight turbulence so the underlying shape never shows, then round heads heaped on it
 vec3 turb=vec3(texture(puffs,w*3.7).r,texture(puffs,w.yzx*3.7+.31).r,texture(puffs,w.zxy*3.7+.67).r)-.5;
 u+=turb*vec3(.030/bx.x,.022/(bx.z-bx.y),.026/bx.w);
 if(any(lessThan(u,vec3(0)))||any(greaterThan(u,vec3(1))))return 0.;
 v=texture(clouds,vec3(u.xy,(float(k)*nz+clamp(u.z*nz,.5,nz-.5))/(nz*float(CLOUDS)))).r;
 if(k>=8){                       // the small high heaps are torn fair-weather vapour: soft and ragged, never a solid lump
  vec3 s_=w*vec3(1.,1.8,1.);
  float n1=texture(billows,s_*8.).r,n2=texture(billows,s_*19.+.3).g,n3=texture(billows,s_*43.+.7).r;
  float e=v*2.1-(1.-n1)*1.05-(1.-n2)*.50-(1.-n3)*.24+.34;
  return smoothstep(0.,1.0,e)*smoothstep(.02,.34,v)*.40;}
 float big=texture(billows,w*3.6).r;
 float d=v*2.3-(1.-big)*.78-.10;
 // heads upon heads: two smaller sizes of billow raised on the large ones
 d-=(1.-texture(billows,w*8.5).r)*.42+(1.-texture(billows,w*8.5+.5).g)*.12-.16;
 if(d<=0.)return 0.;
 // the small billows only nibble the rim, the heart of the cloud stays solid
 float rim=1.-clamp(d*1.6,0.,1.);
 if(fine)d-=((1.-texture(billows,w*19.).g)*.36+(1.-texture(billows,w*41.).r)*.20-.05)*rim;else d-=.17*rim;
 d-=(1.-smoothstep(.02,.22,v))*.55;                                   // no crumbs floating off the body
 return clamp(d*3.2,0.,1.);}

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
 // a few early stars high up, away from the glow
 {vec2 sg=vec2(az*130.,el*130.);vec2 sc=floor(sg);float pick=h13(vec3(sc,3.));
  col+=vec3(.75,.85,1.15)*step(.985,pick)*(1.-smoothstep(.04,.22,length(fract(sg)-.5)))*smoothstep(.45,.85,d.y)*(.35+.65*h13(vec3(sc,9.)));}
 if(d.y>.03){
  // wind-drawn cirrus: fine filaments bent by a slow swirl
  vec2 uv=d.xz/(d.y+.08);vec2 sv=vec2(uv.x*.35+uv.y*.12,uv.y*1.7);
  float swirl=fbm(vec3(sv*.6,7.))-.5;sv+=vec2(swirl*1.1,swirl*.7);
  float body=fbm(vec3(sv*1.3,2.))*.7+fbm(vec3(sv*4.7,5.))*.3;
  float fil=pow(1.-abs(vn(vec3(sv.x*2.1,sv.y*11.,1.))*2.-1.),3.)*.6+pow(1.-abs(vn(vec3(sv.x*5.,sv.y*27.,4.))*2.-1.),3.)*.4;
  float a=smoothstep(.47,.76,body)*(.38+.85*fil)*smoothstep(.04,.22,d.y)*.78;
  vec3 cc=mix(vec3(1.02,.50,.66),vec3(1.90,1.08,.56),pow(s,3.));
  cc=mix(cc,vec3(.66,.52,.86),smoothstep(.3,.8,d.y));
  col=mix(col,cc,clamp(a,0.,1.));
  // rows of small altocumulus, each lit on the sun's side and shaded away from it
  vec2 q=d.xz/(d.y+.16)*6.5;q+=vec2(vn(vec3(q*.7,1.)),vn(vec3(q*.7,4.)))*.8;
  float patchm=smoothstep(.50,.68,fbm(vec3(q*.17,11.)))*smoothstep(.10,.20,d.y)*(1.-smoothstep(.42,.70,d.y));
  if(patchm>0.){
   float c0=vn(vec3(q*1.25,3.))*.62+vn(vec3(q*3.3,6.))*.26+vn(vec3(q*8.,2.))*.12;
   vec2 qs=q-normalize(sun.xz)*.22;
   float c1=vn(vec3(qs*1.25,3.))*.62+vn(vec3(qs*3.3,6.))*.26+vn(vec3(qs*8.,2.))*.12;
   float torn=fbm(vec3(q*9.,8.))-.5;
   float flake=smoothstep(.49,.71,c0+torn*.16)*patchm;
   float rim=clamp((c0-c1)*4.+.45+torn*.5,0.,1.);
   vec3 fc=mix(vec3(.36,.26,.58),mix(vec3(1.20,.62,.62),vec3(2.0,1.15,.55),pow(s,2.)),rim);
   col=mix(col,fc,flake*.80);}
 }
 // long flat banks lying along the horizon: layers of vapour with torn, translucent edges, thick in the
 // middle, their upper skins catching the sun
 if(d.y>-.01&&d.y<.16){
  vec3 bq=vec3(cos(az)*4.,sin(az)*4.,0.);
  float wob=fbm(vec3(bq.xy*.9,d.y*14.))-.5;
  float y1=d.y+wob*.035;
  float tear=fbm(vec3(bq.xy*7.,y1*260.))-.5;
  float fine=fbm(vec3(bq.xy*19.,y1*620.))-.5;
  float body=fbm(vec3(bq.xy,y1*62.))+tear*.22+fine*.10;
  float thick=smoothstep(.47,.72,body)*smoothstep(-.004,.014,d.y)*(1.-smoothstep(.07,.14,d.y));
  float over=smoothstep(.47,.72,fbm(vec3(bq.xy,(y1+.005)*62.))+tear*.22+fine*.10);
  vec3 bc=mix(vec3(.46,.28,.55),vec3(.92,.40,.36),pow(toward,2.));
  bc=mix(bc,vec3(.62,.40,.66),(1.-thick)*.5);
  bc+=vec3(1.5,.82,.34)*clamp((smoothstep(.47,.72,body)-over)*1.7,0.,1.)*(.25+.75*toward);
  col=mix(col,bc,thick*.74);}
 // Towering cumulus, ray marched through real volumes: every step asks how much cloud stands between it and
 // the sun, so billows shade one another, thin edges glow and the flat bases stay dim.
 {
  vec2 sazel=vec2(atan(sun.z,sun.x),asin(sun.y));
  float grain=.3+.4*h13(vec3(gl_FragCoord.xy,1.));
  for(int k=0;k<CLOUDS;k++){
   vec4 bb=bounds[k],bx=boxes[k];float squash=max(cos(bb.z),.5);
   float X=(mod(az-bb.x+3.14159,6.28318)-3.14159)*squash;
   if(abs(X)>bx.x||el<bx.y||el>bx.z)continue;
   float sdx=mod(sazel.x-bb.x+3.14159,6.28318)-3.14159;
   float back=smoothstep(1.3,.15,abs(sdx));                          // a cloud between us and the sun is backlit
   vec3 L=normalize(vec3(clamp(sdx*.9,-1.,1.),.70,mix(-.60,.55,back)));  // x across, y up, z away from us
   float high=clamp((el-bb.z)/max(bb.w-bb.z,1e-3),0.,1.);
   vec3 shade=mix(vec3(.20,.17,.44),vec3(.42,.35,.74),smoothstep(.0,.7,high));
   shade=mix(shade,vec3(.74,.38,.52),(1.-smoothstep(.0,.25,high))*.7);       // warm light thrown up under the base
   vec3 sunny=mix(vec3(1.02,.66,.80),vec3(1.62,.90,.52),pow(toward,1.5));
   vec3 got=vec3(0);float T=1.;
   float dz=2.*bx.w/float(STEPS);
   for(int i=0;i<STEPS;i++){
    vec3 p=vec3(X,el,-bx.w+(float(i)+grain)*dz);
    float dens=vapour(p,k,bb,bx,true);
    if(dens<=0.)continue;
    float tau=0.,len=.010;vec3 q=p;
    for(int j=0;j<6;j++){q+=L*len;tau+=vapour(q,k,bb,bx,j<3)*len;len*=1.55;}
    float direct=exp(-tau*120.)+.22*exp(-tau*24.);                     // light also arrives after scattering about
    float powder=1.-.55*exp(-dens*5.);
    vec3 c=shade*(.62+.38*exp(-tau*40.))+(sunny-shade*.35)*direct*powder*(1.-.55*back);
    c+=vec3(2.1,1.25,.62)*back*exp(-tau*75.)*(1.-dens*.6)*(.35+1.1*pow(s,4.));   // silver and gold lining
    // lumps inside the lit face, so sunlight never flattens a cloud into one patch of paint
    vec3 w_=p+vec3(float(k)*.37,0.,0.);
    float lump=texture(billows,w_*9.+.13).r*.6+texture(billows,w_*23.+.71).g*.4;
    c*=.62+.66*smoothstep(.22,.82,lump);
    float a=1.-exp(-dens*dz*120.);
    got+=T*a*c;T*=1.-a;
    if(T<.015)break;}
   float cover=1.-T;
   if(cover>0.){
    float low=1.-smoothstep(.02,.16,el);                                 // distant haze swallows the bases
    got=mix(got,col*1.05*cover,low*.55);
    float show=.98*smoothstep(-.02,.04,d.y);
    col=col*(1.-cover*show)+got*show;}
  }
 }
 o=vec4(col,1);}"""
