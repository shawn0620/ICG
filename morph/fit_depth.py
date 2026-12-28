"""Model A, front to back: finds the depth radii so that the belly is thickest and the surface has no folds. Writes form_a_depth.npy"""
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from fit_a import f2
from actors import smin
p = np.load('form_a.npy'); n = 300; y, x = np.mgrid[0:n, 0:n]; X, Y = x / n * 1.4 - .7, y / n * 1.4 - .2; ins = f2(p, np.stack([X, Y], -1).reshape(-1, 2)).reshape(n, n) < 0; d = distance_transform_edt(ins) * 1.4 / n
k = .26; e = np.clip(d / k, 0, 1); t = np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1)); core = gaussian_filter(np.where(ins, t, 0), 5) * np.interp(Y, [0, .30, .55, .75, 1.], [.33, .395, .335, .27, .20]); r = np.random.default_rng(0); I = np.argwhere(d > .035); I = I[r.choice(len(I), 420, False)]; q = np.stack([X[I[:, 0], I[:, 1]], Y[I[:, 0], I[:, 1]], core[I[:, 0], I[:, 1]]], 1)
def f3(z, q):
    o = None
    for (a, b, kk, rx, ry), rz in zip(p, z): v = q - (a, b, 0); R = np.array([rx, ry, rz]); A = np.linalg.norm(v / R, axis=1); B = np.linalg.norm(v / R ** 2, axis=1) + 1e-9; g = A * (A - 1) / B; o = g if o is None else smin(o, g, kk)
    return o
UB = np.array([.41, .30, .275, .20, .12, .22, .30, .34, .20, .19, .30, .30, .13, .09]); s = least_squares(lambda z: np.r_[f3(z, q), .06 * (z - np.minimum(.25, UB))], np.minimum(.25, UB * .9), bounds=(.06, UB), max_nfev=60); print(s.x.round(3), 'mean error', np.abs(f3(s.x, q)).mean().round(4)); np.save('form_a_depth.npy', s.x)
