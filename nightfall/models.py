"""Model review sheets: both fighters under flat studio light, no effects.
  python -B models.py      -> out/model_views.png (front / three-quarter / side / back)
                              out/model_poses.png (idle, squash, stretch, punch, hit)"""
from math import sin, cos, radians
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import moderngl as gl
import engine, acts, city
from acts import V

FONT = 'C:/Windows/Fonts/msjh.ttc'
BACK = (.60, .61, .63)
FLOOR = """
in vec2 st;out vec4 pixel;uniform mat4 ivp;uniform int who;uniform vec3 grey;
void main(){vec4 q=ivp*vec4(st*2.-1.,1,1);vec3 rd=normalize(q.xyz/q.w-eye);vec3 c=grey;
    if(rd.y<0.){vec3 P=eye-rd*eye.y/rd.y;float o=0.;
        if(length(P-U[who*22].xyz)<3.)for(int i=1;i<=5;i++){float h=.065*float(i);o+=max(h-fighter(who,P+vec3(0,h,0)).x,0.)/float(i);}
        c*=1.-.62*(1.-exp(-2.3*o));}
    pixel=vec4(c,1);}"""


class Studio:
    def __init__(self, size=1040):
        g = self.g = gl.create_standalone_context(require=330)
        self.n = size
        read = lambda n: (engine.SH / n).read_text(encoding='utf8')
        common = read('common.glsl').replace('const vec3 MOONLIGHT=vec3(.62,.80,1.15)*2.3;', 'const vec3 MOONLIGHT=vec3(1.05);')
        frag = read('slime.frag').replace('pixel=vec4(fog(c,P),1);', 'pixel=vec4(c,1);')
        sdf = read('slime.glsl')
        self.p = g.program(vertex_shader=common + read('slime.vert'), fragment_shader=common + sdf + frag)
        self.f = g.program(vertex_shader='#version 330\n' + read('quad.vert'), fragment_shader=common + sdf + FLOOR)
        self.box = g.vertex_array(self.p, [(g.buffer(city.cube()[:, :3].copy()), '3f', 'point')])
        self.quad = g.vertex_array(self.f, [])
        # a plain bright room as the environment: slightly lighter overhead, one wide soft box
        h, w = 64 * 6, 128
        y = (np.arange(h) % 64)[:, None] / 64; x = np.arange(w)[None] / w
        e = .80 - .30 * y + .9 * np.exp(-((y - .24) / .10) ** 2 - ((x - .60) / .11) ** 2) * (np.arange(h)[:, None] < 192)
        env = np.repeat(e[..., None], 4, 2).astype('f4')
        self.env = g.texture((w, h), 4, env.tobytes(), dtype='f4'); self.env.use(0)
        self.white = g.texture((1, 1), 4, np.ones(4, 'f4').tobytes(), dtype='f4'); self.white.use(1)
        self.fb = g.framebuffer([g.texture((size, size), 4, dtype='f4')], g.depth_renderbuffer((size, size)))

    def shot(self, U, who, yaw, focus=.88, dist=7.4, fov=19.5):
        g = self.g
        a = radians(yaw)
        at = V(0, focus, 0); eye = at + V(sin(a), .13, cos(a)) * dist
        n = self.n; acc = 0
        self.fb.use(); g.enable(gl.DEPTH_TEST)
        for k in range(4):                                   # 4x supersampling through sub-pixel shifts
            view = engine.look(eye, at)[0]
            sh = np.eye(4); sh[0, 3], sh[1, 3] = (k % 2 - .5) / n, (k // 2 - .5) / n
            vp = sh @ engine.perspective(fov, 1.) @ view
            key = eye + engine.look(eye, at)[1] * -2.5 + V(0, 3.5, 0); key /= np.linalg.norm(key)
            self.fb.clear(0, 0, 0, 1)
            for p in (self.p, self.f):
                for name, v in dict(U=U.reshape(44, 4), vp=vp.T.copy(), ivp=np.linalg.inv(vp).T.copy(), eye=tuple(eye), moon=tuple(key), pass_=2, who=who, S=0.,
                                    envAtlas=0, shadowMap=1, box=(*U[who, 0, :3], float(U[who, 20, 0])), ortho=0., grey=BACK, lightVP=np.eye(4)).items():
                    engine.Renderer.put(p, name, v)
            g.disable(gl.DEPTH_TEST); self.quad.render(vertices=3); g.enable(gl.DEPTH_TEST)
            self.box.render()
            acc = acc + np.frombuffer(self.fb.read(components=3, dtype='f4'), 'f4').reshape(n, n, 3)[::-1] / 4
        c = np.clip(acc, 0, 8); c = np.where(c > .7, .7 + .3 * np.tanh((c - .7) / .6), c)
        return Image.fromarray(np.uint8(np.clip(c, 0, 1) ** (1 / 2.2) * 255))


def stand(who, sq=1., low=0., y=0., bend=(0, 0), pitch=0., roll=0., punch=0., face=(.36, .55, 0.), blind=0., wide=1.):
    """One neutral pose packed exactly like acts.simulate does."""
    U = np.zeros((2, 22, 4)); U[:, 0] = 0, -90, 0, 1; U[:, 20, 0] = .1
    u = U[who]; b = acts.BASE[who]
    C = V(0, b - low + y, 0)
    f, r, up = V(0, 0, 1), V(1, 0, 0), V(0, 1, 0)
    up, f = up * cos(pitch) + f * sin(pitch), f * cos(pitch) - up * sin(pitch)
    up, r = up * cos(roll) + r * sin(roll), r * cos(roll) - up * sin(roll)
    u[0] = *C, sq * acts.FLAT[who]; u[1], u[2], u[3] = [*r, bend[0]], [*up, bend[1]], [*f, 0]
    if punch:
        root = C + r * -.26
        H = C + r * -.34 + f * 1.16 + up * .06
        u[7], u[8, :3], u[9] = [*(C - r * (.36 if who == 0 else .52) + f * .06), punch], (root + H) / 2 - r * .16, [*H, 0]
    u[16] = *face, 0; u[17] = 0, float(who == 0), 0, 0
    u[20] = 1.7, 0, blind, 0
    acts.rest(u, who, y, (0, 0), wide)
    return U


POSES = [('待機', dict()), ('壓扁', dict(sq=.70, low=.34, wide=1.12, face=(.50, .7, 0.))), ('拉長', dict(sq=1.30, low=-.24, wide=.86, face=(.2, .3, 0.))),
         ('出拳', dict(punch=1., pitch=.24, bend=(0, .10), sq=1.04, face=(.40, 1., .7))), ('受擊', dict(sq=.86, low=.12, pitch=-.36, roll=.24, bend=(.18, -.42), wide=1.06, face=(.03, -.1, .95)))]


def sheet(rows, cols, cells, cell, path):
    m, top = 150, 64
    im = Image.new('RGB', (m + cell * len(cols), top + cell * len(rows)), tuple(int(v ** (1 / 2.2) * 255) for v in BACK))
    d = ImageDraw.Draw(im); font = ImageFont.truetype(FONT, 30)
    for j, c in enumerate(cols):
        d.text((m + cell * (j + .5), 34), c, (25, 27, 32), font, 'mm')
    for i, r in enumerate(rows):
        d.multiline_text((m // 2, top + cell * (i + .5)), r, (25, 27, 32), font, 'mm', align='center')
        for j in range(len(cols)):
            im.paste(cells[i][j].resize((cell, cell), Image.Resampling.LANCZOS), (m + cell * j, top + cell * i))
    im.save(path)


if __name__ == '__main__':
    s = Studio(); out = engine.HERE / 'out'; out.mkdir(exist_ok=True)
    A, A2, B = stand(0), stand(0, blind=1.), stand(1)
    yaw = (0, 45, 90, 180)
    sheet(['藍方', '藍方\n戴眼罩', '紅方'], ['正面', '四分之三', '側面', '背面'],
          [[s.shot(u, w, a) for a in yaw] for u, w in ((A, 0), (A2, 0), (B, 1))], 520, out / 'model_views.png')
    sheet(['藍方', '紅方'], [n for n, _ in POSES], [[s.shot(stand(w, **k), w, 42, .98, 8.6) for _, k in POSES] for w in (0, 1)], 460, out / 'model_poses.png')
