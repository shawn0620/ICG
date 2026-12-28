"""Model A: finds the blended ellipsoids whose front outline is the given closed curve (44 control points). Writes cache/form_a.npy"""
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import splprep, splev
from actors import smin
C = np.array("0 .025 -.17 .010 -.31 .035 -.45 .095 -.535 .165 -.555 .245 -.535 .335 -.485 .440 -.455 .525 -.465 .620 -.505 .745 -.515 .855 -.490 .945 -.445 .990 -.395 .985 -.340 .915 -.285 .865 -.240 .875 -.180 .950 -.115 .995 -.050 1.000 .015 .970 .065 .920 .115 .915 .185 .945 .250 .935 .320 .890 .390 .815 .445 .790 .505 .815 .555 .810 .585 .760 .580 .680 .535 .585 .490 .505 .485 .440 .535 .345 .565 .260 .550 .190 .490 .130 .380 .075 .265 .025 .140 .010 0 .025".split(), 'f8').reshape(-1, 2)
def outline(n=360):
    P = np.vstack([C[:-1]] * 3); m = len(C) - 1      # closed Catmull-Rom
    i = np.arange(m) + m; t = np.linspace(0, 1, n // m + 1)[:-1, None, None]; a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]; return (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)).transpose(1, 0, 2).reshape(-1, 2)
#        x y blend rx ry ; the order is the order of every form: core, base, chest, top right, top left, side left, side right, flank right, flank left, crown, foot right, foot left, wrist left, wrist right
X0 = np.array([(0, .42, .1, .46, .36), (0, .11, .10, .45, .10), (0, .66, .1, .42, .24), (.22, .82, .10, .13, .12), (-.45, .88, .10, .07, .11), (-.44, .24, .10, .12, .14), (.45, .25, .10, .12, .13), (.36, .62, .12, .16, .18), (-.38, .66, .12, .12, .18), (-.08, .87, .10, .12, .13), (.28, .10, .1, .2, .09), (-.28, .10, .1, .2, .09), (-.42, .75, .1, .08, .12), (.53, .73, .08, .06, .08)])
def f2(p, q):
    d = None
    for x, y, k, a, b in p:
        u, v = q[:, 0] - x, q[:, 1] - y; A = np.hypot(u / a, v / b); B = np.hypot(u / a ** 2, v / b ** 2) + 1e-9; e = A * (A - 1) / B; d = e if d is None else smin(d, e, k)
    return d
if __name__ == '__main__':
    O = outline(); T = np.roll(O, -1, 0) - np.roll(O, 1, 0); N = np.stack([-T[:, 1], T[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    if ((O - [0, .5]) * N).sum() < 0: N = -N
    lo = np.tile([-.6, .03, .19, .045, .045], (14, 1)); lo[[0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11], 3:] = .115; lo = lo.ravel(); hi = np.tile([.6, .95, .42, .56, .50], (14, 1)).ravel(); Y = O[:, 1] > .0
    def res(v): p = v.reshape(-1, 5); return np.concatenate([f2(p, O), (f2(p, O + .03 * N) - .03) * .5, (f2(p, O - .03 * N) + .03) * .5, .01 * (p - X0).ravel()])
    r = least_squares(res, np.clip((X0 * [1, 1, 2.2, 1, 1]).ravel(), lo + 1e-4, hi - 1e-4), bounds=(lo, hi), max_nfev=200); p = r.x.reshape(-1, 5); e = f2(p, O); print('outline error  mean', np.abs(e).mean().round(4), 'max', np.abs(e).max().round(4)); np.save('cache/form_a.npy', p); print(p.round(3))
    from PIL import Image, ImageDraw
    y, x = np.mgrid[0:560, 0:640]; q = np.stack([(x - 320) / 500, (530 - y) / 500], -1).reshape(-1, 2); im = Image.fromarray(np.where(f2(p, q).reshape(560, 640) < 0, 170, 245).astype('u1')).convert('RGB'); d = ImageDraw.Draw(im); d.line([(320 + a * 500, 530 - b * 500) for a, b in np.vstack([O, O[:1]])], (220, 20, 20), 2); im.save('out/fit_a.png')
