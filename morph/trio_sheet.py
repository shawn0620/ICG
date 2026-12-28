"""studio pictures of the three models -> out/models/   python trio_sheet.py [names] [spp]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine, trio
from stagecraft import *
W, H = 640, 640
GULP = dict(mouth=(.235, .255, .34, 0.), smile=0., eye=(.772, 0.), pitch=-.07, squash=1.02)
def state(m, k=1., **kw):
    """arguments of the Actor for model m; 'AB' and 'AC' are the transformations at 0..1"""
    d = {'A': lambda: dict(form='slime', col=trio.BLUE), 'Ap': lambda: dict(form='slime', col=trio.PINK), 'Ab': lambda: dict(form='slime', col=trio.PURPLE), 'B': lambda: trio.ab(1.), 'C': lambda: trio.ac(1.), 'AB': lambda: trio.ab(k), 'AC': lambda: trio.ac(k)}[m](); d.update(kw); return d
def shot(R, m, yaw=0., k=1., spp=24, dist=6.4, fov=11.2, at=(0, .50, 0), up=.10, light='key', sil=False, off=0., **kw):
    s = Scene(0., 0.); s.U.update(useCity=0, pulse=(.35, 1., 0, 0), fogA=(0, 1, 0, 0), maxBounce=5); s.actor(lambda t: Actor(T=(off, 0, 0), yaw=yaw, size=1., **state(m, k, **kw)), .0085)
    g = np.array([[[-40, 0, -40], [40, 0, 40], [40, 0, -40]], [[-40, 0, -40], [-40, 0, 40], [40, 0, 40]]]); s.stage = [solid(g, 80)]; R.set_rich(2, s.stage); s.sun((.4, .8, .6), (1, 1, 1), 0.)
    if light == 'key': s.light((2.4, 3.6, 3.6), 1.1, (1., .97, .93), 34); s.light((-3.4, 2.2, 2.8), 1.3, (.90, .95, 1.), 15); s.light((-1.2, 3.0, -3.4), .8, (1., 1., 1.), 22); amb = .62
    else: s.light((-1.5, 1.5, -2.2), .35, (1., .95, .88), 60); s.light((2.2, .9, -1.4), .30, (.85, .92, 1.), 26); s.light((2.4, 3.6, 3.6), 1.1, (1., .97, .93), 5); amb = .16
    z = (amb,) * 3; s.sky = dict(s.sky, zenith=z, horizon=z, cloudLit=z, cloudDark=z, glow=(0, 0, 0), sunCol=(0, 0, 0), cover=0.); a = np.asarray(at, 'f8'); s.cam(lambda t: (a + (0, up * dist, dist), a, fov, 0., None)); s.look.update(exposure=1.08, vignette=0., contrast=.10, saturation=1.16, bloomK=.02, grain=0.)
    im = s.render(R, spp)
    if sil: q = Image.fromarray((R.mask[::-1].clip(0, 1) * 255).astype('u1')).resize((im.shape[1], im.shape[0]), 1); im = np.repeat((238 - np.asarray(q, 'f4') * (230 / 255)).astype('u1')[..., None], 3, 2)
    return Image.fromarray(im)
F = lambda n: ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', n)
def grid(L, cols, title, path, cap=None):
    w, h = L[0].size; r = -(-len(L) // cols); S = Image.new('RGB', (w * cols, h * r + 70), (28, 29, 33)); d = ImageDraw.Draw(S); d.text((24, 35), title, (245, 245, 245), F(36), 'lm')
    for i, im in enumerate(L):
        S.paste(im, (i % cols * w, i // cols * h + 70))
        if cap: d.text((i % cols * w + 18, i // cols * h + 100), cap[i], (30, 32, 36), F(28), 'lm', stroke_width=2, stroke_fill=(235, 235, 235))
    S.save(path, quality=93)
if __name__ == '__main__':
    todo = (sys.argv[1] if len(sys.argv) > 1 else 'A,B,C,all,AB,AC').split(','); spp = int(sys.argv[2]) if len(sys.argv) > 2 else 24; os.makedirs('out/models', exist_ok=True); R = engine.Renderer((W * 3 // 2, H * 3 // 2), (W, H)); q = lambda *a, **k: shot(R, *a, spp=spp, **k)
    N = dict(A='A 凝膠生物', B='B 圓球吞噬型態', C='C 圓頭機械貓'); face = dict(A=dict(at=(0, .72, 0), fov=6.), B=dict(at=(0, .64, 0), fov=6.), C=dict(at=(0, .68, 0), fov=7.4))
    for m in todo:
        if m in N:
            L = [q(m), q(m, -np.pi / 2), q(m, np.pi), q(m, -np.pi / 4), q(m, up=.03, **face[m]), q(m, .5, light='back')]; cap = ['正面', '側面', '背面', '45 度', '臉部特寫', '材質（逆光）']
            L += [q(m, sil=True)]; cap += ['剪影']
            if m == 'A': L += [q('Ap'), q('Ab', at=(0, .5, 0))]; cap += ['粉色成年', '紫色幼年']
            if m == 'B': L += [q(m, -.35, **GULP), q(m, 0., **GULP)]; cap += ['最大吞噬口 斜面', '最大吞噬口 正面']
            if m == 'C': L += [q(m, -.25, up=.22, at=(0, .3, 0), fov=6.5), q(m, 0., up=.30, at=(0, .22, 0), fov=4.6, k=1.)]; cap += ['頸圈鈴鐺與口袋', '口袋特寫']
            grid(L, 3, N[m], f'out/models/{m}.jpg', cap)
        elif m == 'all': grid([q(x, y) for y in (0., -np.pi / 4, -np.pi / 2, np.pi) for x in ('Ap', 'B', 'C')], 3, '三種角色並排：正面、45 度、側面、背面', 'out/models/side_by_side.jpg')
        else:
            K = np.linspace(0, 1, 12) if m == 'AB' else np.linspace(0, 1, 12); L = [q(m, -.25, k=float(k), fov=11.2 if m == 'AB' else 13., at=(0, .5 if m == 'AB' else .56, 0)) for k in K]
            if m == 'AB': L += [q(m, -.25, k=1., mouth=(.235 * o, .026 + .229 * o, .34 * o, 0.), smile=0., eye=(.745 + .027 * o, 0.), pitch=-.07 * o) for o in (.12, .35, .7, 1.)]
            grid(L, 4, {'AB': '變身 A → B，最後四格張口', 'AC': '變身 A → C'}[m], f'out/models/{m}.jpg', [f'{int(k * 100)}%' for k in K] + ['張口'] * (len(L) - 12))
