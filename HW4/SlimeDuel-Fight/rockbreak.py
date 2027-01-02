"""The pillar the wind blade cuts through: a solid rock column, sliced on a slant and broken into real blocks.

The column is a convex prism that is cut by the blade's plane. The part above the cut is split into Voronoi cells, so
that every block is a closed solid with its own broken faces; the same bend-and-roughen function is applied to every
vertex, so neighbouring blocks fit together exactly until they come apart."""
import numpy as np
from math import pi

import fx
import volsmoke

def _v(*a): return np.array(a, float)
def _unit(a): return a / max(np.linalg.norm(a), 1e-9)

def _clip(faces, n, d, tag):
    """Keep the part of a convex solid with n.p <= d; the new face gets the given tag."""
    out, rim = [], []
    for poly, kind in faces:
        s = poly @ n - d
        keep = []
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            if s[i] <= 1e-9: keep.append(poly[i])
            if (s[i] > 1e-9) != (s[j] > 1e-9):
                q = poly[i] + (poly[j] - poly[i]) * (s[i] / (s[i] - s[j]))
                keep.append(q); rim.append(q)
        if len(keep) >= 3: out.append((np.array(keep), kind))
    if len(rim) >= 3:
        pts = []
        for q in rim:
            if all(np.linalg.norm(q - p) > 1e-6 for p in pts): pts.append(q)
        if len(pts) >= 3:
            pts = np.array(pts); c = pts.mean(0)
            a = _unit(np.cross(n, (0., 0., 1.) if abs(n[2]) < .9 else (1., 0., 0.))); b = np.cross(_unit(n), a)
            order = np.argsort(np.arctan2((pts - c) @ b, (pts - c) @ a))
            out.append((pts[order], tag))
    return out

def _prism(x, z, r, y0, y1, sides=14):
    ang = np.arange(sides) * 2 * pi / sides
    rr = r * (1 + .07 * np.sin(ang * 3 + 1.1))
    lo = np.stack([x + np.cos(ang) * rr, np.full(sides, y0), z + np.sin(ang) * rr], 1)
    hi = lo.copy(); hi[:, 1] = y1; hi[:, 0] = x + (lo[:, 0] - x) * .86; hi[:, 2] = z + (lo[:, 2] - z) * .86
    faces = [(np.array([lo[i], hi[i], hi[(i + 1) % sides], lo[(i + 1) % sides]]), 0) for i in range(sides)]
    faces += [(lo.copy(), 0), (hi[::-1].copy(), 0)]
    return faces

def _noise(p, seed):
    """Smooth value noise at points p (n x 3), in -1..1."""
    i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f)
    out = 0.
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 1274126177 + seed * 9973
                h = (h ^ (h >> 13)) * 1103515245
                val = ((h ^ (h >> 16)) & 1023) / 511.5 - 1
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + val * w
    return out

class Pillar:
    """cut: a point on the cut plane (world), normal: its upward normal; axis at (cut.x, cut.z)."""
    def __init__(self, cut, normal, radius=1.6, base=-12., above=5.2, blocks=26, seed=3):
        rng = np.random.default_rng(seed)
        self.cut, self.n = _v(*cut), _unit(_v(*normal))
        if self.n[1] < 0: self.n = -self.n
        x, z = self.cut[0], self.cut[2]
        d = float(self.cut @ self.n)
        top = self.cut[1] + above
        whole = _prism(x, z, radius, base, top)
        stump = _clip(whole, self.n, d, 2)
        upper = _clip(whole, -self.n, -d, 2)
        # seeds: many small blocks by the cut, fewer big ones higher up
        seeds = []
        while len(seeds) < blocks:
            u = rng.uniform() ** 1.35
            q = _v(x + rng.uniform(-1, 1) * radius, self.cut[1] - radius * .5 + u * (above + radius * .5), z + rng.uniform(-1, 1) * radius)
            if (q - self.cut) @ self.n > .05 and (q[0] - x) ** 2 + (q[2] - z) ** 2 < radius ** 2: seeds.append(q)
        cells = []
        for i, a in enumerate(seeds):
            cell = upper
            for j, b in enumerate(seeds):
                if i == j or not cell: continue
                n = _unit(b - a); cell = _clip(cell, n, float(n @ (a + b) / 2), 1)
            if cell: cells.append(cell)
        self.radius, self.x, self.z = radius, x, z
        data, cents = [], []
        face = 0
        for k, cell in enumerate([stump] + cells):
            pts = np.concatenate([p for p, _ in cell])
            if k == 0: cen = _v(x, self.cut[1] - 3, z)
            else: cen = (pts.min(0) + pts.max(0)) / 2
            cents.append(self._bend(cen[None])[0])
            for poly, kind in cell:
                mid = poly.mean(0); n_ = 18; face += 1
                for e in range(len(poly)):
                    a, b = poly[e], poly[(e + 1) % len(poly)]
                    big = k == 0 and max(abs(a[1] - b[1]), abs(mid[1] - a[1])) > 3
                    m = 30 if big else n_
                    grid = {}
                    for i in range(m + 1):
                        for j in range(m + 1 - i):
                            grid[i, j] = mid + (a - mid) * (i / m) + (b - mid) * (j / m)
                    tris = []
                    for i in range(m):
                        for j in range(m - i):
                            tris.append((grid[i, j], grid[i + 1, j], grid[i, j + 1]))
                            if i + j < m - 1: tris.append((grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
                    for tri in tris:
                        for q in tri: data.append((*q, k, kind, face))
        a = np.array(data, float)
        bent = self._bend(a[:, :3])
        cents = np.array(cents)
        self.centres = cents
        self.count = len(cents)
        # normals averaged over everything that meets at a point of the same broken face
        tri = bent.reshape(-1, 3, 3)
        flat = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        inward = ((tri.mean(1) - cents[a[::3, 3].astype(int)]) * flat).sum(1) < 0
        flat[inward] = -flat[inward]
        flat = np.repeat(flat, 3, axis=0)
        key = np.concatenate([np.round(a[:, :3] * 2000), a[:, 5:6]], 1).astype(np.int64)
        _, group = np.unique(key, axis=0, return_inverse=True)
        group = group.ravel()
        total = np.zeros((group.max() + 1, 3))
        np.add.at(total, group, flat)
        smooth = total[group]
        smooth /= np.maximum(np.linalg.norm(smooth, axis=1, keepdims=True), 1e-12)
        out = np.zeros((len(a), 11), 'f4')
        out[:, 0:3] = bent; out[:, 3:6] = cents[a[:, 3].astype(int)]; out[:, 6] = a[:, 3]; out[:, 7] = a[:, 4]
        out[:, 8:11] = smooth
        self.vertices = out

    def _bend(self, p):
        """Flutes, strata ledges and rough stone. At the cut they only move points within the cut plane, so the slice stays
        flat while its outline is the column's own ragged section."""
        rel = p - (self.x, 0., self.z)
        th = np.arctan2(rel[:, 2], rel[:, 0]); y = p[:, 1]
        swell = 1 + .11 * np.sin(th * 6 + .7 * np.sin(y * .5)) + .09 * np.sign(np.sin(y * 2.3)) * np.abs(np.sin(y * 2.3)) ** .4 \
            + .10 * _noise(np.stack([th * 2.2, y * .55, th * 0], 1), 4)
        w = np.clip(np.abs((p - self.cut) @ self.n) / .55, 0, 1); w = w * w * (3 - 2 * w)
        q = p.copy()
        q[:, 0] = self.x + rel[:, 0] * swell
        q[:, 2] = self.z + rel[:, 2] * swell
        rough = np.stack([_noise(p * 1.15, s) * .22 + _noise(p * 2.7, s + 7) * .075 + _noise(p * 6.5, s + 3) * .022 for s in (11, 23, 37)], 1)
        above = (p - self.cut) @ self.n > 0
        # knuckled ridges and hollows: a broken face is never a flat pane. A function of position, so neighbours stay closed
        knuckle = np.stack([(1 - np.abs(_noise(p * .85, s))) ** 2 * .46 + (1 - np.abs(_noise(p * 2.1, s + 5))) ** 2 * .19
                            + (1 - np.abs(_noise(p * 4.6, s + 9))) ** 2 * .07 for s in (41, 53, 67)], 1) - .34
        knuckle *= .62
        chip = rough * .9 + knuckle * .45                                   # ragged section, chipped edges
        chip -= self.n * (chip @ self.n)[:, None]
        return q + rough * (w * np.where(above, .5, 1.))[:, None] + knuckle * (w * np.where(above, .85, .35))[:, None] \
            + chip * (1 - w)[:, None]

VS = """#version 330
in vec3 pos,cen,nrm;in float id,kind;uniform vec4 rot[40];uniform vec3 mov[40];uniform vec3 off;out vec3 vP,vR,vN;out float vK;
vec3 q(vec4 r,vec3 v){return v+2.*cross(r.xyz,cross(r.xyz,v)+r.w*v);}
void main(){int i=int(id+.5);vP=q(rot[i],pos-cen)+cen+mov[i]-off;vR=pos;vK=kind;vN=q(rot[i],nrm);}"""
GS = """#version 330
layout(triangles) in; layout(triangle_strip,max_vertices=3) out;
in vec3 vP[],vR[],vN[];in float vK[];uniform mat4 vp;uniform float flip;out vec3 P,N,R;out float K;
void main(){
 vec3 n=normalize(cross(vP[1]-vP[0],vP[2]-vP[0])+1e-7);
 for(int i=0;i<3;i++){P=vP[i];R=vR[i];vec3 s=vN[i];if(dot(s,n)<0.)s=-s;N=normalize(mix(n,s,.38));K=vK[0];gl_Position=vp*vec4(P.x,P.y*flip,P.z,1);EmitVertex();}
 EndPrimitive();}"""

def _fragment():
    s = fx.ROCK_FS
    def sub(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    sub("in vec3 P,N;in float K,H;out vec4 o;", "in vec3 P,N,R;in float K;out vec4 o;uniform float heat;uniform vec3 cutn,cutp;")
    sub(fx.TORN, "")                     # the rim round a blast belongs to the columns only
    sub("vec3 W=P+off;float e=.04;", "vec3 W=R;float e=.04;")
    sub(" if(H>0.){", " if(false){")        # the sky fill meant for thrown mountain pieces
    sub(fx.TURF + " if(K>1.5)alb*=.62;",
        """ float grain=fbm(W*7.);
 if(K>.5&&K<1.5){                                                             // broken stone: paler, bedded, pitted
   float bed=fbm(vec3(R.x*.7,R.y*4.2,R.z*.7));float pit=smoothstep(.56,.72,vn(R*9.))*.6+smoothstep(.6,.75,vn(R*23.))*.4;
   float seam=1.-smoothstep(.0,.045,abs(fbm(R*1.9)-.52));
   alb=mix(vec3(.26,.11,.085),vec3(.66,.41,.26),smoothstep(.3,.72,bed*.75+grain*.35))*(1.-.5*pit)*(1.-.6*seam);
   float e2=.035,g0=fbm(R*5.);vec3 gr=(vec3(fbm((R+vec3(e2,0,0))*5.),fbm((R+vec3(0,e2,0))*5.),fbm((R+vec3(0,0,e2))*5.))-g0)/e2;
   n=normalize(n-(gr-ng*dot(gr,ng))*.22);}
 if(K>1.5){float e3=.03,h=fbm(R*4.);vec3 gs=(vec3(fbm((R+vec3(e3,0,0))*4.),fbm((R+vec3(0,e3,0))*4.),fbm((R+vec3(0,0,e3))*4.))-h)/e3;
   n=normalize(n-(gs-ng*dot(gs,ng))*.3);alb*=.62*(.6+.8*h);}
 if(K>1.5){alb=mix(vec3(.62,.34,.22),vec3(.86,.58,.38),smoothstep(.35,.65,fbm(W*vec3(1.2,7.,1.2))))*(.86+.28*grain);}
 if(K>1.5){float m=fbm(R*2.2+fbm(R*5.)*1.5);
   alb=mix(vec3(.30,.13,.09),alb,smoothstep(.34,.66,m))*(.55+.3*fbm(R*8.))*(1.-.7*smoothstep(.04,.0,abs(fbm(R*2.6)-.5)))*(1.-.5*smoothstep(.55,.72,vn(R*11.)));
   vec2 rad=R.xz-cutp.xz;float rr=length(rad)/1.6+(fbm(R*2.4)-.5)*.5;
   float bed=R.y*2.3+fbm(R*1.3)*1.7;                                       // the column's beds, crossing the slice
   alb=mix(alb,vec3(.50,.27,.19),.45);                                     // fresh stone is even-toned: the beds read across it
   alb*=mix(.66,1.14,smoothstep(.36,.64,vn(vec3(bed*1.7,.5,.5))))*(1.-.4*smoothstep(.09,.0,abs(fract(bed)-.5)));
   alb*=(1.-.34*smoothstep(.70,.98,rr))*(1.+.45*smoothstep(.07,.0,abs(rr-.93)));                                      // the weathered rind round fresh stone
   float scratch=vn(vec3(dot(R,vec3(.8,.0,.6))*26.,dot(R,vec3(-.6,.0,.8))*1.6,1.7));  // drag lines of the blade
   alb*=.9+.2*smoothstep(.3,.7,scratch);
   n=normalize(mix(n,ng,.45)+vec3(.8,0.,.6)*(scratch-.5)*.2);
   float speck=vn(R*13.)*.6+vn(R*31.)*.4;alb*=(.74+.52*speck)*(1.-.45*smoothstep(.66,.8,vn(R*6.+4.)));
   alb*=1.-.55*smoothstep(.035,.0,abs(fbm(R*1.6+fbm(R*4.)*.6)-.47));}           // sliced, so nearly flat""")
    i = s.index(" col*=mix(1.,.42,dark);\n") + len(" col*=mix(1.,.42,dark);\n")
    j = s.index(" o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}")
    s = s[:i] + """ if(K>1.5){vec2 rad=R.xz-cutp.xz;float rim=smoothstep(.62,1.02,length(rad)/1.6);
   col*=.88;col+=vec3(.35,1.5,2.6)*heat*(rim*rim*rim*.38+smoothstep(.74,.90,vn(R*vec3(1.5,9.,1.5)))*.07);}       // still burning from the wind
""" + s[j:]
    sub("pow(1.-max(dot(ng,view),0.),3.)*shut*ao*.85;}", "pow(1.-max(dot(ng,view),0.),3.)*shut*ao*.23;}")
    sub("col+=sunc*pow(max(dot(n,hv),0.),12.)*(.05+.5*fr)*lit*face*.22*ao;", "col+=sunc*pow(max(dot(n,hv),0.),12.)*(.05+.5*fr)*lit*face*.07*ao;")
    sub("*max(dot(-view,sun)+.6,0.)*.26*(.3+.7*ao);", "*max(dot(-view,sun)+.6,0.)*.08*(.3+.7*ao);")
    s = s.replace("o=vec4(aerial(col,eye,P,W.y,sun,dark),1);}", "o=vec4(aerial(col,eye,P,P.y+off.y,sun,dark),1);}")
    return s

DEBRIS_VS = """#version 330
in vec3 corner;in vec3 p0,v0,spin;in float size,born;uniform float a;uniform vec3 off;out vec3 vP,vR,vN;out float vK;
void main(){
 float q=a-born;
 vec3 ax=normalize(spin);float g=length(spin)*max(q,0.);
 vec3 lump=corner*(1.+.34*sin(corner.yzx*5.3+spin*2.1)+.2*sin(corner.zxy*9.7+spin*3.7));   // no two chips alike
 vec3 c=lump*(.45+fract(abs(spin)*.73)*1.2)*size*step(0.,q);c=c*cos(g)+cross(ax,c)*sin(g)+ax*dot(ax,c)*(1.-cos(g));
 vec3 vel=v0*exp(-1.4*max(q,0.))+vec3(0,-13.*q,0);float sp=length(vel);vec3 dir=vel/max(sp,1e-3);
 c+=dir*dot(c,dir)*min(sp*.04,.4);                                          // smeared along its flight
 float k=(1.-exp(-1.4*max(q,0.)))/1.4;
 vP=p0+v0*k+vec3(0,-6.5*q*q,0)+c-off;vR=p0+corner*1.3;vK=1.;vN=normalize(c+vec3(1e-6))*.12;}"""

def _quat(axis, angle):
    axis = _unit(axis); return np.array((*(axis * np.sin(angle / 2)), np.cos(angle / 2)))
def _mul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array((aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz))
def _turn(q, v):
    u = q[:3]; return v + 2 * np.cross(u, np.cross(u, v) + q[3] * v)

SLIDE, BURST = .10, .50          # seconds after the blade: the top starts to slide, then breaks up

class Wreck:
    """Draws the pillar `a` seconds after the blade has gone through it."""
    def __init__(self, gl, ctx, pillar, along, view_dir):
        self.gl, self.ctx, self.p = gl, ctx, pillar
        rng = np.random.default_rng(17)
        along = _unit(_v(*along)); n = pillar.n; along = _unit(along - n * (along @ n))     # downhill, in the cut plane
        front = -_unit(_v(*view_dir))
        self.along, self.front = along, front
        count = pillar.count
        self.delay = np.zeros(count); self.vel = np.zeros((count, 3)); self.axis = np.zeros((count, 3)); self.spin = np.zeros(count)
        side = _unit(np.cross(n, front))
        for i in range(1, count):
            rel = pillar.centres[i] - pillar.cut
            out = _unit(rel * (1., .45, 1.) + rng.normal(size=3) * .5)
            self.delay[i] = max(rel[1], 0) * .022 + rng.uniform(0, .05)
            self.vel[i] = out * rng.uniform(2.2, 6.0) + along * rng.uniform(1.2, 3.6) + _v(0, rng.uniform(.4, 3.0), 0) + front * rng.uniform(-.8, 1.6)
            self.axis[i] = rng.normal(size=3); self.spin[i] = rng.uniform(2.5, 8.0) * (1 if rng.uniform() < .5 else -1)
        self.trail = np.zeros(count)
        speed = np.linalg.norm(self.vel, axis=1)
        for i in range(1, count):
            if speed[i] > np.median(speed[1:]) * .8: self.trail[i] = rng.uniform(.7, 1.45)
        self.prog = ctx.program(vertex_shader=VS, geometry_shader=GS, fragment_shader=_fragment())
        self.vao = ctx.vertex_array(self.prog, [(ctx.buffer(pillar.vertices.tobytes()), '3f 3f 1f 1f 3f', 'pos', 'cen', 'id', 'kind', 'nrm')])
               # pebbles: along the cut as the blade goes through, then out of the breaking mass
        import slime
        full = slime.rock_mesh(9)[0][:, :3]
        tet = (full * .62).astype('f4')
        inst = []
        r = pillar.radius
        for i in range(1100):
            first = i < 360
            th = rng.uniform(0, 2 * pi)
            if first:
                q = pillar.cut + side * np.cos(th) * r + front * np.sin(th) * r
                q = q - n * ((q - pillar.cut) @ n)
                v = _unit(q - pillar.cut) * rng.uniform(1, 6) + along * rng.uniform(1, 9) + _v(0, rng.uniform(-1, 3), 0)
                born = rng.uniform(0, .22); size = .02 + .14 * rng.uniform() ** 2.5
            else:
                q = pillar.cut + _v(np.cos(th) * r * .8, rng.uniform(.2, 3.6), np.sin(th) * r * .8)
                v = _unit(q - pillar.cut) * rng.uniform(2, 12) + along * rng.uniform(0, 4) + _v(0, rng.uniform(0, 5), 0)
                born = BURST + rng.uniform(0, .14); size = .022 + .2 * rng.uniform() ** 3 + .22 * (rng.uniform() < .035)
            inst.append((*q, *v, *rng.normal(size=3) * 6, size, born))
        self.dprog = ctx.program(vertex_shader=DEBRIS_VS, geometry_shader=GS, fragment_shader=_fragment())
        self.dvao = ctx.vertex_array(self.dprog, [(ctx.buffer((slime.rock_mesh(7, 1)[0][:, :3] * 1.15).astype('f4').tobytes()), '3f', 'corner'),
                                                  (ctx.buffer(np.array(inst, 'f4').tobytes()), '3f 3f 3f 1f 1f/i', 'p0', 'v0', 'spin', 'size', 'born')])
        self.ndebris = len(inst)
        dust = []
        def puff(q, v, born, life, s0, s1, tone): dust.append((*q, *v, born, life, s0, s1, rng.uniform(), tone))
        for i in range(110):                                 # jets squeezed out of the seam as the top slides
            th = rng.uniform(-.15 * pi, 1.15 * pi)
            q = pillar.cut + side * np.cos(th) * r + front * np.sin(th) * r; q = q - n * ((q - pillar.cut) @ n)
            puff(q, _unit(q - pillar.cut) * rng.uniform(1.0, 9) + along * rng.uniform(0, 3) + _v(0, rng.uniform(-1, 1.5), 0), rng.uniform(.02, .34), rng.uniform(.35, .9), .06, rng.uniform(.14, .55), rng.uniform())
        for i in range(96):                                  # the burst: a rolling cloud
            th = rng.uniform(0, 2 * pi); h = rng.uniform(-.2, 3.4)
            q = pillar.cut + _v(np.cos(th) * r * .7, h, np.sin(th) * r * .7)
            v = _unit(_v(np.cos(th), rng.uniform(-.5, .7), np.sin(th))) * rng.uniform(3.0, 13.0) + along * rng.uniform(0, 3)
            puff(q, v, BURST - .03 + rng.uniform(0, .12) + h * .02, rng.uniform(.8, 1.7), rng.uniform(.2, .45), rng.uniform(.6, 1.65), rng.uniform())
        for i in range(26):                                  # dust left hanging round the stump
            th = rng.uniform(0, 2 * pi)
            q = pillar.cut + _v(np.cos(th) * r, rng.uniform(-1.4, .1), np.sin(th) * r)
            puff(q, _v(np.cos(th), -.2, np.sin(th)) * rng.uniform(.8, 3.5), BURST + rng.uniform(0, .35), rng.uniform(1.2, 1.9), .3, rng.uniform(1.0, 1.9), rng.uniform(0, .5))
        self.puffs = np.array(dust, 'f8')
        self.smoke = volsmoke.VolumeSmoke(gl, ctx)

    def lamp(self, a, off):
        """The light the cut still gives off: it picks the breaking stone and its dust out of the night."""
        power = min(max(a / .03, 0.), 1.) * float(np.exp(-max(a - .18, 0.) * 1.05))
        p = self.p
        return (*(p.cut + p.n * 1.7 + _v(0, .9, 0) - _v(*off)), 1.7 * power)

    def pose(self, a):
        """Rotation and shift of every block."""
        p = self.p; count = p.count
        rot = np.tile(np.array((0., 0., 0., 1.)), (40, 1)); mov = np.zeros((40, 3))
        if a <= 0: return rot, mov
        def whole(a):
            s = max(a - SLIDE, 0.)
            shift = self.along * (.22 * min(a / .03, 1) + 3.4 * s + 9.0 * s * s) + p.n * .14 * min(a / .03, 1)
            tip = _quat(np.cross(p.n, self.along), .55 * s * s / (BURST - SLIDE))
            return tip, shift
        for i in range(1, count):
            t0 = BURST + self.delay[i]
            tip, shift = whole(min(a, t0))
            pivot = p.cut + self.along * p.radius
            c = p.centres[i]
            q = tip; place = pivot + _turn(tip, c - pivot) + shift
            crack = np.clip((a - .28) / (BURST - .28), 0, 1) ** 2
            place = place + _unit(c - (p.cut + _v(0, 1.8, 0))) * .14 * crack
            u = a - t0
            if u > 0:
                k = (1 - np.exp(-1.2 * u)) / 1.2
                place = place + self.vel[i] * k + _v(0, -6.0 * u * u, 0)
                q = _mul(_quat(self.axis[i], self.spin[i] * u), tip)
            rot[i] = q; mov[i] = place - c
        return rot, mov

    def solid(self, a, mat, flip, common):
        """The blocks and pebbles, into whichever pass is being drawn (sun shadow, reflection or picture)."""
        heat = 0. if a <= 0 else float(np.exp(-max(a - .05, 0) * 3.0))
        rot, mov = self.pose(a)
        if a > 0:
            common = dict(common, glow=tuple(float(x) for x in self.lamp(a, common['off'])), glowc=(.22, .72, 1.9))
        for prog in (self.prog, self.dprog):
            for name, value in common.items():
                if name in prog: prog[name] = value
            if 'vp' in prog: prog['vp'].write(mat.T.astype('f4').tobytes())
            if 'flip' in prog: prog['flip'] = flip
            if 'heat' in prog: prog['heat'] = heat
            if 'cutp' in prog: prog['cutp'] = tuple(float(x) for x in self.p.cut)
        self.prog['rot'].write(rot.astype('f4').tobytes()); self.prog['mov'].write(mov.astype('f4').tobytes())
        self.vao.render(self.gl.TRIANGLES)
        if a > 0:
            self.dprog['a'] = float(a)
            self.dvao.render(self.gl.TRIANGLES, instances=self.ndebris)

    def dust(self, a, view, eye, at, off, sun, dark, target):
        if not 0 < a < 3.2: return
        d = self.puffs; off_ = _v(*off)
        q = a - d[:, 6]; u = q / d[:, 7]
        live = (q > 0) & (u < 1)
        d, q, u = d[live], q[live], u[live]
        k = (1 - np.exp(-3.2 * q)) / 3.2
        centres = d[:, :3] + d[:, 3:6] * k[:, None] + np.outer(.55 * q, (0, 1, 0)) - off_
        radii = (d[:, 8] + (d[:, 9] - d[:, 8]) * (1 - (1 - u) ** 3)) * 1.22 + .12
        rise = np.clip(q / .05, 0, 1); fall = np.clip((u - .22) / .78, 0, 1)
        amounts = rise * (1 - fall * fall * (3 - 2 * fall)) * (.55 + .4 * d[:, 10])
        centres, radii, amounts = list(centres), list(radii), list(amounts)
        fresh = min(max((a - BURST) / .34, 0.), 1.)             # thin at the instant of the burst, so the flying blocks read
        amounts = [x * .45 if a < BURST else x * (.4 + .6 * fresh * fresh) for x in amounts]     # only wisps before the burst
        for back, size, weight in ((.04, .34, .9), (.09, .47, .72), (.16, .60, .52), (.25, .70, .34), (.37, .80, .2)):
            rot, mov = self.pose(a - back)                    # every flying block drags a tail of its own dust
            for i in range(1, self.p.count):
                if a - back > BURST + self.delay[i] + .03 and self.trail[i]:
                    centres.append(self.p.centres[i] + mov[i] - off_); radii.append(size * self.trail[i])
                    amounts.append(weight * max(0., 1 - max(0., a - 1.3) / 1.4))
        if centres:
            night = min(max(float(dark), 0.), 1.)                  # in the dark the stone dust is dim and thin, not cotton
            self.smoke.render(np.array(centres), np.array(radii), np.array(amounts) * (1. - .45 * night), view, eye, off_, sun, dark, a, target,
                              colours=tuple(np.array((.46, .36, .31)) * (1. - .58 * night)),
                              lamp=tuple(float(x) * (1. if i < 3 else .2 + .8 * fresh) for i, x in enumerate(self.lamp(a, off))))
