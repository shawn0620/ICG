"""Water thrown up by an impact, drawn the way films and large games draw liquid.

Each splash is tens of thousands of droplets flying on ballistic paths: a crown of thin sheets that
tears into ligaments and beads, the jet that rises out of the middle, fine spray, boiling froth and mist.
A geometry shader turns every droplet into a streak along its motion. The streaks are added up into a
map of how much water lies along each ray, and a second pass reads that map as one liquid surface: it
bends the picture behind it, soaks up red light, mirrors the sky, catches the sun and turns white where
it is torn full of air.
"""
from functools import lru_cache
import numpy as np
from slime import gl
import fx
import world

G = 9.8


@lru_cache(maxsize=64)
def _draws(seed, n):
    return np.random.default_rng(int(seed) * 7919 + n).random((n, 6)).astype('f4')


def _rows(x, y, z, r, vx, vy, vz, foam, mist, keep):
    n = int(keep.sum())
    out = np.empty((n, 9), 'f4')
    for i, col in enumerate((x, y, z, r, vx, vy, vz, foam)):
        out[:, i] = np.broadcast_to(col, keep.shape)[keep]
    out[:, 8] = mist
    return out


def droplets(p, age, power, seed, small):
    """Every droplet of one splash, as it is `age` seconds after the impact."""
    out = []
    P = float(power) * (.62 if small else 1.)
    k = np.sqrt(P)
    detail = .45 if small else 1.

    def fingers(th):
        a = np.maximum(0., np.cos(th * 9 + 1.3 * np.sin(th * 2 + seed) + seed * 1.7)) ** 5
        b = np.maximum(0., np.cos(th * 17 + seed * 4.1)) ** 10
        return .80 + .72 * a + .34 * b + .20 * np.sin(th * 3 + seed) + .12 * np.sin(th * 5 - seed * 2)

    def crown(n, ligament, up0, up1, out0, out1, r0, late, rad, salt):
        u = _draws(seed + salt, n)
        s = u[:, 0] ** (1.0 if ligament else 1.35)            # 0 root of the wall, 1 the tip
        if ligament:                                          # gathered into strings that break into beads
            strand = np.floor(u[:, 1] * 74)
            th = (strand + .5 * np.sin(strand * 12.9)) * (2 * np.pi / 74) + (u[:, 2] - .5) * (.012 + .030 * s)
            phase = np.mod(np.sin(strand * 78.233) * 43758.5453, 1.)        # no two strings break at the same heights
            bead = (np.floor(s * 19 + phase) + .5 - phase + .85 * (u[:, 3] - .5)) / 19
            s = np.where(s > .62, bead, s)
        else:
            th = u[:, 1] * 2 * np.pi
        f = fingers(th)
        lag = late + (1. - s) * .15 + .012 * u[:, 4]
        a = age - lag
        vr = (out0 + out1 * s) * k * f ** .5 * (.93 + .14 * u[:, 5])
        vy = (up0 + up1 * s) * k * f * (.94 + .12 * u[:, 4])
        reach = r0 * P + vr * (1 - np.exp(-1.3 * np.maximum(a, 0))) / 1.3
        y = vy * a - .5 * G * a * a
        keep = (a > 0) & (y > -.03)
        wob = .022 * P * np.sin(th * 41 + s * 23 + seed)
        c, sn = np.cos(th), np.sin(th)
        spd = vr * np.exp(-1.3 * np.maximum(a, 0))
        size = rad * k * (1.15 - .72 * s) * (.6 + .8 * u[:, 3]) * (1 + 1.1 * np.clip((.5 - s) / .5, 0, 1) * (not ligament))
        if ligament: size = size * np.where(s > .62, 1.25, .8)
        foam = np.clip(1.6 * s - .85 + .30 * age + .35 * (u[:, 2] - .5) + .65 * np.maximum(0, .14 - y) / .14, 0, 1)
        out.append(_rows(p[0] + c * (reach + wob), p[1] + y, p[2] + sn * (reach + wob), size,
                         c * spd, vy - G * a, sn * spd, foam, 0., keep))

    if age < 1.25:
        crown(int(17000 * detail), False, 1.4, 3.6, 1.00, 2.10, .42, 0.0, .040, 1)
        crown(int(14000 * detail), True, 1.8, 4.6, 1.05, 2.45, .44, 0.0, .025, 2)
        crown(int(7000 * detail), False, 2.3, 3.6, .25, .80, .20, 0.05, .034, 3)

    if not small and .13 < age < 1.6:                         # the jet that rises out of the cavity
        u = _draws(seed + 11, 9000)
        h = u[:, 0].copy()
        loose = h > .45                                       # above the neck it has already broken into drops
        bead = np.floor(h * 64)
        h1, h2, h3 = (np.mod(np.sin((bead + seed) * m) * 43758.5453, 1.) for m in (12.9898, 78.233, 39.425))
        # clumps sit at uneven heights and off to the sides, never strung like beads on a thread
        h = np.where(loose, (bead + .5 + 2.6 * (h1 - .5) + 1.3 * (u[:, 1] - .5)) / 64, h)
        a = age - (.13 + .30 * (1 - h) + .01 * u[:, 5])
        vy = (1.6 + 6.0 * h ** 1.2) * k
        y = vy * a - .5 * G * a * a
        drop = np.abs(np.sin(bead * 91.7 + seed)) ** 2               # no two beads the same size
        girth = P * np.where(loose, .012 + (.085 - .055 * h) * drop, .19 - .15 * h) * np.sqrt(u[:, 2])
        th = u[:, 3] * 2 * np.pi
        side = np.where(loose, P * (.62 * (h2 - .5) * h + .07 * (u[:, 4] - .5)), 0.)
        deep = np.where(loose, P * (.62 * (h3 - .5) * h + .07 * (u[:, 5] - .5)), 0.)
        lean = .05 * np.sin(seed * 3.1) * y
        keep = (a > 0) & (y > -.03) & (~loose | (np.sin(bead * 4.7 + seed) > -.55))
        out.append(_rows(p[0] + np.cos(th) * girth + lean + side, p[1] + y, p[2] + np.sin(th) * girth + deep,
                         k * np.where(loose, .014, .040 - .020 * h) * (.5 + .9 * u[:, 4] ** 2),
                         np.cos(th) * .35 + 2.4 * side, vy - G * a, np.sin(th) * .35 + 2.4 * deep,
                         np.clip(np.where(loose, .8, h * .5 - .2 + .5 * age) + .3 * (u[:, 5] - .5), 0, 1), 0., keep))

    u = _draws(seed + 21, int(8000 * detail))                  # fine spray flung clear
    a = age - .06 * u[:, 0]
    th = u[:, 1] * 2 * np.pi
    el = .50 + .98 * u[:, 2] ** .8
    v = (2.2 + 7.6 * u[:, 3] ** 1.6) * k
    reach = .3 * P + v * np.cos(el) * (1 - np.exp(-1.9 * np.maximum(a, 0))) / 1.9
    y = v * np.sin(el) * a - .5 * G * .9 * a * a
    keep = (a > 0) & (y > -.03)
    out.append(_rows(p[0] + np.cos(th) * reach, p[1] + y, p[2] + np.sin(th) * reach,
                     k * (.007 + .019 * u[:, 4] ** 3) * (1 - .45 * np.clip(age / 1.3, 0, 1)),
                     2.2 * np.cos(th) * v * np.cos(el) * np.exp(-1.9 * np.maximum(a, 0)), 2.2 * (v * np.sin(el) - G * a),
                     2.2 * np.sin(th) * v * np.cos(el) * np.exp(-1.9 * np.maximum(a, 0)), .75 + .25 * u[:, 5], 0., keep))

    if age < 1.5:                                             # froth boiling where it went in
        u = _draws(seed + 31, int(2600 * detail))
        th = u[:, 0] * 2 * np.pi
        r = P * (.25 + 1.9 * (1 - np.exp(-2.2 * age))) * np.sqrt(u[:, 1]) * (1 + .35 * np.sin(th * 7 + seed) + .25 * np.sin(th * 13 - seed))
        hop = np.maximum(0, np.sin(age * (9 + 8 * u[:, 2]) + u[:, 3] * 6.3))
        y = .015 + P * .26 * hop * u[:, 4] * np.exp(-1.8 * age)
        keep = u[:, 5] < np.clip(1.25 - age, 0, 1)
        out.append(_rows(p[0] + np.cos(th) * r, p[1] + y, p[2] + np.sin(th) * r, k * (.005 + .016 * u[:, 4] ** 2),
                         np.cos(th) * 2.0, (u[:, 2] - .3) * 3.0, np.sin(th) * 2.0, 1., 0., keep))

    u = _draws(seed + 41, int(300 * detail) + 1)              # mist that hangs after the water has dropped
    th = u[:, 0] * 2 * np.pi
    r = P * (.2 + 2.1 * (1 - np.exp(-2.4 * age))) * np.sqrt(u[:, 1])
    y = P * (.12 + 1.5 * u[:, 2] ** 2) * (1 - np.exp(-4.5 * age)) - .35 * age * age
    keep = (y > 0) & (age < 1.66)
    out.append(_rows(p[0] + np.cos(th) * r, p[1] + y, p[2] + np.sin(th) * r, P * (.22 + .34 * u[:, 3]) * (.5 + age),
                     0., 0., 0., 1., float(np.clip((1.66 - age) / 1.2, 0, 1) * np.clip(age * 8, 0, 1)), keep))
    return np.concatenate(out)


# ------------------------------------------------------------------ the waterfalls off the plateau
# (azimuth round the pool, half width in radians) of each fall, matching the wet rock painted on the wall
FALLS = ((1.25, 1 / 16), (2.05, 1 / 22), (.52, 1 / 19), (-2.75, 1 / 20))
FOOT = world.LOW                                             # level of the lower lake


@lru_cache(maxsize=8)
def _wall(i):
    """How far out the rock reaches at every height under one fall, so that the water stays in front of it."""
    az, half = FALLS[i]
    azs = np.linspace(az - half * 1.3, az + half * 1.3, 9)
    rs = np.linspace(40., 62., 221)
    ys = np.linspace(FOOT - 1., 1., 93)
    table = np.empty((9, len(ys)))
    for j, a in enumerate(azs):
        h = world.heights(-5 + 1.25 * rs * np.cos(a), rs * np.sin(a))
        h = np.maximum.accumulate(h[::-1])[::-1]               # highest ground at this radius or further out
        table[j] = [rs[h >= y].max() if (h >= y).any() else 40. for y in ys]
    return azs, ys, table


def _seen(i, off, mat):
    az = FALLS[i][0]
    mid = np.array((-5 + 1.25 * 48 * np.cos(az), -11., 48 * np.sin(az))) - off
    c = mat @ np.array((*mid, 1.))
    return not (c[3] < -16 or (c[3] > 1 and (abs(c[0]) > c[3] + 24 * abs(mat[0, :3]).max() or abs(c[1]) > c[3] + 24 * abs(mat[1, :3]).max())))


def _rock(i, a, y):
    """Radius of the wall under fall `i` at these azimuths and heights."""
    azs, ys, table = _wall(i)
    iy = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001)
    ia = np.clip((a - azs[0]) / (azs[1] - azs[0]), 0, 7.999)
    ja, jy = ia.astype(int), iy.astype(int)
    fa, fy = ia - ja, iy - jy
    return ((table[ja, jy] * (1 - fy) + table[ja, jy + 1] * fy) * (1 - fa)
            + (table[ja + 1, jy] * (1 - fy) + table[ja + 1, jy + 1] * fy) * fa)


def _strips(P, A):
    """Two triangles for every cell of a grid of points (rows, cols, 3) with attributes (rows, cols, k)."""
    g = np.concatenate([P, A], axis=2)
    a, b, c, d = g[:-1, :-1], g[:-1, 1:], g[1:, :-1], g[1:, 1:]
    return np.stack([a, b, c, c, b, d], axis=2).reshape(-1, g.shape[2])


@lru_cache(maxsize=8)
def _sheet_grid(i):
    """The body of one waterfall as layered ribbons that follow the same path as its spray, plus the
    churned foam on the lake where it lands. Columns: position, across, age, age at the lake, kind."""
    az, half = FALLS[i]
    out = []
    end = (-.6 + np.sqrt(.36 + 2 * G * .95 * (-FOOT - .35))) / (G * .95)        # age at which it reaches the lake
    age = np.concatenate([(-.55, -.36, -.18), np.linspace(0, 1, 56) ** 1.15 * end])
    for layer, (wide, forward) in enumerate(((1.00, 0.), (.80, .55), (1.22, -.22))):
        lat = np.linspace(-1, 1, 25)
        L, Ag = np.meshgrid(lat, age)
        s = np.clip(Ag / end, 0, 1)
        a = az + L * half * wide * (.90 + .85 * s ** 1.3)
        y = -.35 - .6 * np.maximum(Ag, 0) - .5 * G * .95 * np.maximum(Ag, 0) ** 2
        lip = .80 * np.abs(np.sin(L * 7.3 + i * 2.1 + layer * 1.7)) ** 2 + .35 * np.abs(np.sin(L * 17.9 + i + layer))
        y = y - lip * (1 - s)                                      # the lip is notched, never one ruled line
        r = _rock(i, a, np.full_like(a, -.4)) + .3 + 2.0 * Ag + forward * np.clip(Ag * 3, 0, 1)
        r = np.where(Ag > 0, np.maximum(r, _rock(i, a, y) + .35 + forward), r)
        r = r + .55 * (1 - L * L) * np.clip(s * 2, 0, 1) * (1 if layer < 2 else .3)      # the body bulges forward
        P = np.stack([-5 + 1.25 * np.cos(a) * r, y, np.sin(a) * r], axis=2)
        A = np.stack([L, Ag, np.full_like(L, end), np.full_like(L, layer + i * 3)], axis=2)
        out.append(_strips(P, A))
    base = _rock(i, np.array(az), np.array(-.4)) + .3 + 2.0 * end + .4                  # foam on the lake
    base = max(float(base), float(_rock(i, np.array(az), np.array(FOOT))) + 1.0)
    cx, cz = -5 + 1.25 * np.cos(az) * base, np.sin(az) * base
    gx, gz = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 13))
    R = 1.25 * half * 55 + 3.2
    P = np.stack([cx + gx * R, np.full_like(gx, FOOT + .07), cz + gz * R], axis=2)
    A = np.stack([gx, gz, np.full_like(gx, end), np.full_like(gx, -1 - i)], axis=2)
    out.append(_strips(P, A))
    return np.concatenate(out).astype('f4')


def sheets(off, mat):
    out = []
    for i in range(len(FALLS)):
        if not _seen(i, off, mat): continue
        v = _sheet_grid(i).copy()
        v[:, :3] -= np.asarray(off, 'f4')
        out.append(v)
    return np.concatenate(out) if out else np.zeros((0, 7), 'f4')


def falls(t, off, mat, detail=1.):
    """Every drop of the waterfalls that the camera can see, at time `t`."""
    out = []
    for i, (az, half) in enumerate(FALLS):
        if not _seen(i, off, mat): continue

        def rock(a, y):
            return _rock(i, a, y)

        u = _draws(900 + i, int(15000 * detail))
        T = 2.25                                               # seconds from the lip to the lake
        age = np.mod(t / T + u[:, 0], 1.) * T
        born = t - age                                         # gusts are fixed at the lip and ride down with the water
        strand = np.floor(u[:, 1] * 41)
        flow = .55 + .45 * np.sin(born * 7.1 + strand * 2.7) * np.sin(born * 2.9 + strand * 5.3 + 1.)
        body_ = .05 + .95 * np.abs(np.sin(strand * 12.9898 + i)) ** 2.6     # thick ropes and thin veils side by side
        keep = u[:, 2] < flow * body_ * 1.35 + .03
        lat = (strand + .5 + 1.1 * np.sin(strand * 7.7)) / 41 * 2 - 1
        gauss = (u[:, 3] - .5) + (u[:, 4] - .5)                # soft edged strands that spread as they fall
        lat = lat + gauss * (.026 + .34 * (age / T) ** 1.5) + .040 * np.sin(born * 3.3 + strand) * age
        a = az + lat * half * .92
        push = 2.0 + .9 * np.sin(strand * 3.9 + i) + .8 * (u[:, 5] - .5)
        drop = 1.6 * np.abs(np.sin(strand * 4.3 + i * 2.)) ** 3              # the lip is not level
        y = -drop - .6 * age - .5 * G * age * age * (.90 + .20 * u[:, 4])
        r = rock(a, np.full_like(a, -.4)) + .3 + push * age
        ledge = rock(a, y)
        hit = np.clip((ledge + .55 - r) / 1.5, 0, 1)           # water that strikes a ledge bursts white
        r = np.maximum(r, ledge + .3 + 1.1 * u[:, 3] ** 2)
        keep &= y > FOOT
        ca, sa = 1.25 * np.cos(a), np.sin(a)
        s = age / T
        foam = np.clip(-.20 + .80 * s + .7 * hit + .5 * (u[:, 5] - .5) + .34 * np.sin(strand * 3.3 + born * 2.) + .30 * np.sin(born * 13. + strand * 1.7), 0, 1)
        size = (.020 + .060 * s + .050 * hit) * (.35 + 1.3 * u[:, 5] ** 2) * np.clip(.4 + age * 3., 0, 1)
        out.append(_rows(-5 + ca * r - off[0], y - off[1], sa * r - off[2], size,
                         ca * push, -.6 - G * age, sa * push, foam, 0., keep))

        v = _draws(950 + i, int(5200 * detail))                # spray thrown up where it lands
        life = .55 + .6 * v[:, 0]
        p = np.mod(t / life + v[:, 1], 1.) * life
        a = az + (v[:, 2] - .5) * 2.4 * half
        out_ = 49.6 + (v[:, 3] - .35) * 3.2 + p * (v[:, 4] - .25) * 5.
        up = 2.0 + 7.5 * v[:, 5] ** 2
        y = FOOT + up * p - .5 * G * p * p
        keep = y > FOOT
        ca, sa = 1.25 * np.cos(a), np.sin(a)
        out.append(_rows(-5 + ca * out_ - off[0], y - off[1], sa * out_ - off[2], .025 + .07 * v[:, 3] ** 2,
                         0., (up - G * p) * .35, 0., .95, 0., keep))

        for n, salt, bottom in ((420, 970, False), (260, 990, True)):     # the veil of mist round the water
            w = _draws(salt + i, int(n * detail) + 1)
            if bottom:
                p = np.mod(t / 3.0 + w[:, 1], 1.)
                a = az + (w[:, 2] - .5) * 3.4 * half
                r = 50.3 + (w[:, 3] - .3) * 5. + p * 2.5
                y = FOOT + .3 + p * (2.0 + 7.5 * w[:, 4] ** 2)
                size, amount = 1.0 + 2.1 * p, np.sin(np.pi * np.clip(p, 0, 1)) ** .7 * 1.9
            else:
                p = np.mod(t / T + w[:, 1], 1.)
                age = p * T
                a = az + (w[:, 2] - .5) * half * (1.7 + 1.2 * p)
                y = -.8 - .6 * age - .5 * G * age * age
                r = np.maximum(rock(a, np.full_like(a, -.4)) + .3 + 2.4 * age, rock(a, y) + .5 + w[:, 3])
                size, amount = .25 + 1.0 * p, p ** .8 * .55
            keep = y > FOOT - .5
            ca, sa = 1.25 * np.cos(a), np.sin(a)
            rows = _rows(-5 + ca * r - off[0], y - off[1], sa * r - off[2], size, 0., 0., 0., 1., 1., keep)
            rows[:, 8] = np.broadcast_to(amount, keep.shape)[keep]
            out.append(rows)
    return np.concatenate(out) if out else np.zeros((0, 9), 'f4')


VS = """#version 330
in vec3 pos;in float radius;in vec3 vel;in float foam,mist;uniform vec3 off;
out vec3 V;out float R,F,M;
void main(){V=vel;R=radius;F=foam;M=mist;gl_Position=vec4(pos,1);}"""

GS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=4) out;
in vec3 V[];in float R[],F[],M[];uniform mat4 vp;uniform vec2 res;uniform float zoom;
out vec2 uv;out float Fo,Mi,Th,Z;
void main(){
 vec4 c=vp*gl_in[0].gl_Position;if(c.w<.4)return;
 vec4 tail=vp*(gl_in[0].gl_Position-vec4(V[0]*.011,0));           // where it was when the shutter opened
 vec2 a=c.xy/c.w,b=tail.w>.1?tail.xy/tail.w:a;
 vec2 along=(a-b)*res*.5;float len=length(along);
 vec2 dir=len>.5?along/len:vec2(0,1),nor=vec2(-dir.y,dir.x);
 float px=R[0]*zoom/c.w*res.y*.5;                                  // radius on screen
 float wide=max(px,.85),half_=wide+min(len,wide*9.)*.5;
 float thin=(px/wide)*sqrt(wide/half_);                            // a streak spreads the same water thinner
 vec2 mid=a-dir*(half_-wide)/(res*.5);
 for(int i=0;i<4;i++){
  vec2 q=vec2(i%2==0?-1.:1.,i<2?-1.:1.);uv=q;
  Fo=F[0];Mi=M[0];Th=2.*R[0]*thin;Z=c.z/c.w*.5+.5;
  gl_Position=vec4((mid+(dir*q.y*half_+nor*q.x*wide)/(res*.5))*c.w,c.z,c.w);EmitVertex();}
 EndPrimitive();}"""

FS = """#version 330
in vec2 uv;in float Fo,Mi,Th,Z;out vec4 o;uniform sampler2D depth;uniform vec2 res;
void main(){
 float d=dot(uv,uv);if(d>=1.)discard;
 if(Z>texture(depth,gl_FragCoord.xy/res).r+1e-6)discard;          // behind rock or a fighter
 float w=(1.-d)*(1.-d);
 if(Mi>0.){o=vec4(0,0,0,w*Mi*.085);return;}
 float t=w*Th;
 o=vec4(t,t*Fo,t*Z,0.);}"""

# A waterfall is seen as thousands of long soft streaks, each half clear, laid over one another, the way
# effects houses build one: the eye reads the streaks as sheets and ropes of falling water.
CGS = """#version 330
layout(points) in;layout(triangle_strip,max_vertices=4) out;
in vec3 V[];in float R[],F[],M[];uniform mat4 vp;uniform vec2 res;uniform float zoom;uniform vec3 eye;
out vec2 uv;out float Fo,Mi,Cov,Seed,Back;out vec3 W;
void main(){
 vec3 p=gl_in[0].gl_Position.xyz;vec4 c=vp*vec4(p,1);if(c.w<.4)return;
 vec4 tail=vp*vec4(p-V[0]*(M[0]>0.?0.:.19),1);
 vec2 a=c.xy/c.w,b=tail.w>.1?tail.xy/tail.w:a;
 vec2 along=(a-b)*res*.5;float len=length(along);
 vec2 dir=len>.5?along/len:vec2(0,1),nor=vec2(-dir.y,dir.x);
 float px=R[0]*zoom/c.w*res.y*.5,wide=max(px,.9),half_=wide+len*.5;
 vec2 mid=a-dir*(len*.5)/(res*.5);
 for(int i=0;i<4;i++){
  vec2 q=vec2(i%2==0?-1.:1.,i<2?-1.:1.);uv=q;W=p;
  Fo=F[0];Mi=M[0];Cov=px/wide;Seed=fract(sin(float(gl_PrimitiveIDIn)*12.9898)*43758.5453);
  gl_Position=vec4((mid+(dir*q.y*half_+nor*q.x*wide)/(res*.5))*c.w,c.z,c.w);EmitVertex();}
 EndPrimitive();}"""

CFS = """#version 330
in vec2 uv;in float Fo,Mi,Cov,Seed;in vec3 W;out vec4 o;uniform vec3 eye,sun;uniform float dark;
""" + fx.NOISE + """
void main(){
 float x=uv.x*uv.x,y=uv.y*uv.y;if(x>=1.||y>=1.)discard;
 vec3 ray=normalize(W-eye);float glow=pow(max(dot(ray,sun),0.),3.);
 if(Mi>0.){float d=x+y;if(d>=1.)discard;
  float bil=vn(vec3(uv*2.3+Seed*31.,Seed*9.))*.65+vn(vec3(uv*6.1+Seed*57.,Seed*3.))*.35;
  float a=(1.-d)*(1.-d)*Mi*.19*smoothstep(.22,.78,bil);
  vec3 c=mix(vec3(.40,.43,.72),vec3(.95,.78,.72),glow*.8)*mix(1.,.42,dark);
  o=vec4(c*a,a);return;}
 float q=max(1.-x-y*y*y,0.);float a=q*q*Cov*(.14+.27*Fo);
 vec3 c=mix(vec3(.13,.19,.42),vec3(.46,.52,.80),smoothstep(.05,.55,Fo));     // clear water is dim and blue
 c=mix(c,vec3(.92,.92,1.04),smoothstep(.55,1.,Fo));                            // torn water is white
 c*=.55+.80*Seed;
 c+=vec3(.55,.32,.14)*glow*step(.80,Seed);                            // the low sun through it
 c+=vec3(.9,.95,1.1)*step(.965,Seed)*.8;                                       // glints
 o=vec4(c*mix(1.,.42,dark)*a,a);}"""

# The body of the fall: ribbons whose pattern is born at the lip and rides down with the water, so it
# stretches into longer and longer streaks as the water speeds up, then tears apart into white water.
SVS = """#version 330
in vec3 pos;in vec4 att;out vec3 W;out vec4 A;uniform mat4 vp;
void main(){W=pos;A=att;gl_Position=vp*vec4(pos,1);}"""

SFS = """#version 330
in vec3 W;in vec4 A;out vec4 o;uniform vec3 eye,sun;uniform float dark,t;
""" + fx.NOISE + """
float n2(float x,float y,float k){return vn(vec3(x,y,k));}
void main(){
 vec3 ray=normalize(W-eye);float glow=pow(max(dot(ray,sun),0.),3.);
 vec3 lit=mix(vec3(1.02,.98,1.06),vec3(1.30,1.08,.90),glow);
 vec3 dim=vec3(.30,.37,.66);
 float shade=mix(1.,.42,dark);
 if(A.w<0.){                                                   // churned foam spreading over the lake
  vec2 p=A.xy;float r=length(p);if(r>=1.)discard;
  vec2 d=p/max(r,.05);
  float f=n2(p.x*7.-d.x*t*1.9,p.y*7.-d.y*t*1.9,t*.8)*.6+n2(p.x*19.-d.x*t*3.5,p.y*19.-d.y*t*3.5,t*1.7)*.4;
  float core=1.-smoothstep(.10,.48,r);
  float rings=smoothstep(.62,.95,.5+.5*sin(r*26.-t*6.+f*5.))*(1.-r)*.55;
  float a=clamp(smoothstep(.62-.42*core,.86-.20*core,f)*(1.-smoothstep(.35,1.,r))+core*.55+rings*f,0.,.93);
  vec3 c=mix(dim*1.25,lit,clamp(f*1.35-.2+core*.4,0.,1.));
  o=vec4(c*shade*a,a);return;}
 float x=A.x,age=A.y,end=A.z,id=A.w,s=clamp(age/end,0.,1.),born=t-age;
 float q=x*5.2+id*17.3;
 float warp=n2(q*.55,born*1.3,id)-.5;
 float rope=n2(q*1.15+warp*1.6,born*.9,id+3.);
 float st=n2(q*3.6+warp*3.,born*5.2,id+7.),fine=n2(q*11.+warp*5.,born*11.,id+11.);
 float tear=n2(q*2.2,born*3.4+x*.7,id+19.);
 float ragged=(n2(q*2.6,born*4.,id+23.)-.5)*(.30+.55*s);
 float edge=1.-smoothstep(.50,.98,abs(x)+ragged);
 float thick=edge*(.30+1.05*rope);
 float body=st*.50+fine*.22+thick*.55-.16*s-.30*s*s*(1.-tear);
 float a=smoothstep(.34+.10*s,.76+.08*s,body)*edge;
 a*=smoothstep(-.45,.30,age+(n2(q*1.9,born*.7,id+29.)-.5)*.60);   // the water gathers unevenly at the lip
 a*=mix(1.,.72,step(1.5,mod(id,3.)));
 if(a<.004)discard;
 // light the ropes from one side: compare the pattern a little to the left and to the right
 float dx=n2((q-.12)*3.6+warp*3.,born*5.2,id+7.)-n2((q+.12)*3.6+warp*3.,born*5.2,id+7.);
 float side=clamp(.55+dx*2.1+(rope-.5)*.9,0.,1.);
 float foam=clamp(smoothstep(.40,.82,st*.62+fine*.38)*(.55+.9*s)+smoothstep(.55,1.,s)*.55+(1.-smoothstep(.0,.16,abs(age-.08)))*.25*tear,0.,1.);
 vec3 glass=mix(vec3(.075,.17,.33),vec3(.24,.42,.62),side)+vec3(.30,.18,.09)*glow*(1.-s);
 vec3 white=mix(dim,lit,side);
 vec3 c=mix(glass,white,foam);
 c+=vec3(1.3,1.15,1.0)*smoothstep(.80,.96,fine)*side*.35;              // glints on the surface
 a*=.93;
 o=vec4(c*shade*a,a);}"""

SHADE = """#version 330
in vec2 st;out vec4 o;
uniform sampler2D water,img,depth,pano;uniform vec2 res;uniform vec3 right,upv,fwd,sun;uniform float zoom,dark;
uniform vec3 flash;                    // light of a discharge striking right beside the water
""" + fx.NOISE + """
vec3 sky(vec3 d){float el=asin(clamp(d.y,-.11,1.));float v=pow(clamp((el+.12)/1.69,0.,1.),1./1.5);
 return texture(pano,vec2(atan(d.z,d.x)/6.28318+.5,v)).rgb;}
vec4 tap(vec2 u){return texture(water,u);}
vec4 soft(vec2 u,float r){vec2 p=r/res;
 return tap(u)*.25+(tap(u+vec2(p.x,0))+tap(u-vec2(p.x,0))+tap(u+vec2(0,p.y))+tap(u-vec2(0,p.y)))*.125
   +(tap(u+p)+tap(u-p)+tap(u+vec2(p.x,-p.y))+tap(u+vec2(-p.x,p.y)))*.0625;}
void main(){
 float k=res.y/1080.;
 vec4 c=soft(st,1.3*k),w=soft(st,5.0*k);
 float T=c.r,mist=w.a;
 if(T<2e-4&&mist<2e-3)discard;
 vec2 e=vec2(3.0*k)/res;
 float tx=soft(st+vec2(e.x,0),2.2*k).r-soft(st-vec2(e.x,0),2.2*k).r;
 float ty=soft(st+vec2(0,e.y),2.2*k).r-soft(st-vec2(0,e.y),2.2*k).r;
 vec3 n=normalize(vec3(-vec2(tx,ty)/(T+.035)*1.5,1.));              // the lie of the water, from how its depth changes
 vec2 nd=(st*2.-1.)*vec2(res.x/res.y,1.)/zoom;
 vec3 ray=normalize(fwd+right*nd.x+upv*nd.y);
 vec3 N=normalize(right*n.x+upv*n.y-fwd*n.z);
 float body=1.-exp(-T*7.);
 // seen through: the picture behind, bent and tinted
 vec2 bend=n.xy*.045*body;
 float split=.08*(1.-clamp(flash.b,0.,1.));                           // no colour fringing off a white hot channel
 vec3 back=vec3(texture(img,st+bend*(1.-split)).r,texture(img,st+bend).g,texture(img,st+bend*(1.+split)).b);
 vec3 col=back*exp(-T*vec3(2.30,.95,.60))+vec3(.045,.130,.190)*body*(1.-.35*smoothstep(.3,1.5,T));
 // mirrored sky and the sun on the skin of it
 vec3 r=reflect(ray,N);vec3 rr=r;rr.y=abs(rr.y);
 float fres=.045+.955*pow(1.-clamp(n.z,0.,1.),2.2);
 col=mix(col,sky(rr)*vec3(.92,.98,1.08),clamp(fres*.95+.07*body,0.,.92));
 float spec=max(dot(r,sun),0.);
 col+=(vec3(5.0,3.4,1.9)*pow(spec,90.)+vec3(.55,.34,.18)*pow(spec,9.))*body;
 col+=vec3(.55,.70,.85)*smoothstep(.55,.95,1.-n.z)*body*.35;        // a bright line round every lip
 // air beaten into it: white, lit warm from the sun's side, glowing when the sun is behind
 float air=clamp(c.g/max(c.r,1e-5),0.,1.);
 float lit=clamp(dot(N,sun)*.55+.55,0.,1.);
 vec3 froth=mix(vec3(.46,.52,.76),vec3(1.14,1.00,.90),lit);
 froth+=vec3(1.1,.62,.28)*pow(max(dot(ray,sun),0.),3.)*(1.-body*.6);
 float grain=.80+.40*vn(vec3(st*res/(3.2*k),T*9.));
 float white=clamp(air*air*1.15,0.,1.)*(1.-exp(-T*11.))*grain;
 col=mix(col,froth,clamp(white,0.,.90));
 // a few stray drops hold almost no water: they catch the light as pale spray, they do not show as dark grit
 float sparse=1.-smoothstep(.015,.16,T);
 col=mix(col,max(froth,back*1.12),sparse*(.45+.45*air));
 float a=smoothstep(.0006,.030,T)*mix(1.,.55,sparse);
 float m=(1.-exp(-mist*1.6))*.55;
 vec3 mc=mix(vec3(.62,.66,.86),vec3(1.22,1.02,.86),clamp(.45+.55*pow(max(dot(ray,sun),0.),3.),0.,1.));
 vec3 shade=mix(1.,.42,dark)*vec3(1);
 float A=1.-(1.-a)*(1.-m);
 vec3 lit_=flash*(.10+.22*body+.60*smoothstep(.40,.95,1.-n.z)+.55*white)*(.65+.7*vn(vec3(st*res/(7.*k),T*13.)));
 vec3 pre=(col*shade+lit_)*a*(1.-m)+(mc*shade+flash*.45)*m;
 // keep the water in the depth picture, so the lens treats it like any other solid thing
 float behind=texture(depth,st).r,own=c.b/max(c.r,1e-6);
 gl_FragDepth=(T>.03&&own<behind)?own:behind-2e-7;
 o=vec4(pre,A);}"""


class Splashes:
    def __init__(self, ctx, make_program, size, sky_vs):
        self.gl, self.size = ctx, size
        self.drops = make_program(VS, FS, GS)
        self.shade = make_program(sky_vs, SHADE)
        self.shade_va = ctx.vertex_array(self.shade, [])
        self.buf = ctx.buffer(reserve=36 * 420000)
        attrs = [a for a in ('pos', 'radius', 'vel', 'foam', 'mist') if a in self.drops]
        assert len(attrs) == 5
        self.va = ctx.vertex_array(self.drops, [(self.buf, '3f 1f 3f 1f 1f', 'pos', 'radius', 'vel', 'foam', 'mist')])
        self.tex = ctx.texture(size, 4, dtype='f4')
        self.tex.filter = gl.LINEAR, gl.LINEAR
        self.tex.repeat_x = self.tex.repeat_y = False
        self.fbo = ctx.framebuffer([self.tex])
        self.thread = make_program(VS, CFS, CGS)
        self.thread_va = ctx.vertex_array(self.thread, [(self.buf, '3f 1f 3f 1f 1f', 'pos', 'radius', 'vel', 'foam', 'mist')])
        self.sheet = make_program(SVS, SFS)
        self.sheet_buf = ctx.buffer(reserve=28 * 120000)
        self.sheet_va = ctx.vertex_array(self.sheet, [(self.sheet_buf, '3f 4f', 'pos', 'att')])

    def curtain(self, data, mat, eye, lens, sun, dark, target, sheet=None, t=0.):
        """The waterfalls, laid over `target` wherever the rock in front does not hide them."""
        data = data[:420000]
        if not len(data): return
        g = self.gl
        self.buf.orphan(36 * 420000)
        self.buf.write(np.ascontiguousarray(data, 'f4').tobytes())
        target.use(); target.depth_mask = False
        g.enable_only(gl.DEPTH_TEST | gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        if sheet is not None and len(sheet):
            self.sheet_buf.orphan(28 * 120000)
            self.sheet_buf.write(np.ascontiguousarray(sheet[:120000], 'f4').tobytes())
            q = self.sheet
            q['vp'].write(mat.T.astype('f4').tobytes())
            for name, value in (('eye', tuple(float(x) for x in eye)), ('sun', tuple(float(x) for x in sun)),
                                ('dark', float(dark)), ('t', float(t))):
                if name in q: q[name] = value
            self.sheet_va.render(gl.TRIANGLES, vertices=len(sheet[:120000]))
        p = self.thread
        p['vp'].write(mat.T.astype('f4').tobytes())
        for name, value in (('res', self.size), ('zoom', float(1. / np.tan(np.radians(lens / 2)))),
                            ('eye', tuple(float(x) for x in eye)), ('sun', tuple(float(x) for x in sun)), ('dark', float(dark))):
            if name in p: p[name] = value
        self.thread_va.render(gl.POINTS, vertices=len(data))
        target.depth_mask = True; g.enable_only(gl.DEPTH_TEST)

    def render(self, events, mat, eye, at, lens, sun, dark, target, scene, col, dep, pano_unit=12, flash=(0., 0., 0.)):
        """events: (position, age, power, seed, small). Draws over `target`, which holds the finished picture."""
        data = [droplets(p, a, s, seed, small) for p, a, s, seed, small in events]
        data = np.concatenate(data)[:420000] if data else []
        if not len(data): return False
        g = self.gl
        g.copy_framebuffer(scene, target)                          # what stands behind the water
        self.buf.orphan(36 * 420000)
        self.buf.write(np.ascontiguousarray(data, 'f4').tobytes())
        right, upv, fwd = (mat[i, :3] / np.linalg.norm(mat[i, :3]) for i in (0, 1, 3))   # the camera, bank and all
        zoom = 1. / np.tan(np.radians(lens / 2))
        self.fbo.use(); self.fbo.clear()
        g.enable_only(gl.BLEND); g.blend_func = gl.ONE, gl.ONE
        dep.use(0)
        p = self.drops
        p['vp'].write(mat.T.astype('f4').tobytes())
        for name, value in (('res', self.size), ('zoom', float(zoom)), ('depth', 0)):
            if name in p: p[name] = value
        self.va.render(gl.POINTS, vertices=len(data))
        target.use()
        g.enable_only(gl.DEPTH_TEST | gl.BLEND); g.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.tex.use(0); col.use(1); dep.use(2)
        p = self.shade
        for name, value in (('water', 0), ('img', 1), ('depth', 2), ('pano', pano_unit), ('res', self.size),
                            ('right', tuple(float(x) for x in right)), ('upv', tuple(float(x) for x in upv)),
                            ('fwd', tuple(float(x) for x in fwd)), ('sun', tuple(float(x) for x in sun)),
                            ('zoom', float(zoom)), ('dark', float(dark)), ('flash', flash)):
            if name in p: p[name] = value
        self.shade_va.render(vertices=3)
        g.enable_only(gl.DEPTH_TEST)
        return True
