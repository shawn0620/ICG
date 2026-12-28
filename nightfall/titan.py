"""The summoned guardian: keys (film seconds) -> stepping feet, two-bone limbs -> 20 packed vec4 for titan.glsl."""
from math import sin, cos, pi, exp
import numpy as np
import acts
from acts import Track, W, V, warp, unwarp, joint, N

SC = 6.                                        # modelled 5.2 units tall, shown 31 m tall: every key below is in units of 6 m
SLAM, LAND, SWEEP, GONE = 20.26, 21.20, 28.16, 36.0
IDLE_L, IDLE_R = V(1.45, 2.2, .75), V(-1.45, 2.3, .85)   # hand targets: +x own left, height above the root, forward
RATE = 240


def keys():
    T = Track(x=0., z=-1.75, y=-6.4, yaw=0., crouch=.4, lean=.15, twist=0., nod=0., blade=.0, gone=0., slide=0., bx=0., adapt=0., cl=.25, cr=.25, hl=V(1.3, 1.9, .5), hr=V(-1.3, 1.9, .5))
    # one pale hand comes up out of the liquid, falls on the road and takes the weight of everything below it
    T.k(19.90, y=-4.05, lean=.5, hl=W((.30, -1.2, .30)), cl=.1).k(20.12, 'out', hl=W((.30, 1.15, .42)), cl=.0).k(SLAM, 'inn', hl=W((.32, .10, .62)), cl=.35)
    T.k(20.34, y=-4.05).k(20.95, 'slow', y=.30, lean=.62, crouch=.9, nod=.5).k(20.97, hl=W((.32, .10, .62)))
    # weight: soles, then knees, then the trunk sinks, then it straightens
    T.k(LAND, 'inn', y=0., lean=.35, crouch=.45, hl=V(1.45, 1.5, .9), hr=V(-1.45, 1.5, .8)).k(21.38, 'out', crouch=.98, lean=.55, nod=.7).k(22.05, 'slow', crouch=.06, lean=.04, nod=.30, hl=IDLE_L, hr=IDLE_R, cl=.25)
    # first pull: dragged off its feet and sideways through the block
    T.k(23.45, slide=0., x=0., z=-1.75, lean=.04).k(23.455, 'hold', slide=1.).k(23.58, 'out', lean=-.55, twist=.35, crouch=.35, hl=V(1.6, 3.4, 1.1), hr=V(-1.2, 3.3, 1.3), x=.25, z=-2.5, nod=.6)
    T.k(23.95, 'lin', x=1.35, z=-6.1, lean=-.62, twist=.6).k(24.05, 'out', crouch=1.25, lean=.30, twist=.1, hl=V(1.3, .8, 1.0), hr=V(-1.2, .9, 1.0)).k(24.35, crouch=1.2, nod=.7)
    T.k(24.15, adapt=0.); T.k(24.80, 'slow', adapt=1.)
    T.k(24.78, 'slow', crouch=.35, lean=.28, nod=.2, hl=V(1.4, 1.6, 1.0), hr=V(-1.35, 1.9, 1.1), twist=0.)
    # second pull: it leans into it, closes a hand on the thing, and comes through
    T.k(25.04, 'hit', hl=V(.45, 2.6, 1.55), lean=.40, crouch=.55, cl=.1).k(25.14, 'out', cl=1., x=1.35, z=-6.05, twist=-.2).k(25.22, x=1.35, z=-6.05)
    T.k(25.50, 'inn', x=.35, z=-1.55, lean=.92, crouch=1.05, twist=.45, hr=W((-.42, .24, .52)), hl=V(1.5, 2.4, -.2), cr=.0).k(25.56, 'lin', cr=1.).k(25.62, x=.35, z=-1.55, hr=W((-.42, .24, .52)))
    T.k(26.12, 'slow', hr=V(-.75, 3.35, 1.62), lean=.10, crouch=.12, twist=.1, nod=.55, hl=IDLE_L, cl=.3).k(27.61, hr=V(-.75, 3.35, 1.62), cr=1., lean=.10, twist=.1)
    T.k(27.74, 'out', hr=V(-2.0, 3.5, .1), cr=-.15, twist=-.45, lean=-.22, slide=0.).k(27.75, blade=0.).k(28.0, 'slow', blade=2.4, hr=V(-1.9, 3.6, -.2), cr=.8)
    T.k(28.16, 'hit', hr=V(-1.5, 2.9, 1.45), twist=.15, lean=.35, crouch=.3).k(28.34, 'out', hr=V(.6, 2.2, 1.75), twist=.65, lean=.4).k(28.9, 'slow', hr=IDLE_R, twist=0., lean=.05, crouch=.1, nod=-.4)
    # far end of the avenue, waiting for the violet light
    T.k(N(27.99) + .02, y=0.).k(N(27.995) + .03, 'hold', z=19.6, x=-1.0, yaw=pi, y=.1, nod=.5).k(N(28.05), 'hold', y=0.).k(N(34.3), hl=IDLE_L, hr=IDLE_R).k(N(34.95), 'slow', hl=V(1.0, 3.3, 1.2), hr=V(-1.0, 3.5, 1.1), lean=-.15)
    return T


def click(t):
    """Wheel angle: long rests and three ratchet steps of 45 degrees that overshoot a tooth and lock."""
    a = 0.
    for c in CLICKS:
        u = t - c
        if u > 0:
            a += pi / 4 * (min(u / .15, 1.) ** 2 + (.16 * exp(-(u - .15) * 22) * cos((u - .15) * 75) if u > .15 else 0))
    return a


CLICKS = (24.15, 27.92)
steps = []                                      # (film time, position) of every footfall, for dust and sound
_cache = None


def simulate():
    T = keys()
    n = int(warp(36.4) * RATE)
    out = np.zeros((n, 20, 4)); pel = None
    feet = [dict(p=None, a=None, t=9., y=0.), dict(p=None, a=None, t=9., y=0.)]
    dt, D = 1 / RATE, .26
    first = int(warp(19.86) * RATE)
    root0 = np.array([T.at('x', first / RATE), T.at('z', first / RATE)])
    for i in range(first, n):
        s = i / RATE
        g = {k: T.at(k, s) for k in T.keys if k not in ('hl', 'hr')}
        root = np.array([g['x'], g['z']]); vel = (root - root0) / dt; root0 = root
        fw, lt = V(sin(g['yaw']), 0, cos(g['yaw'])), V(cos(g['yaw']), 0, -sin(g['yaw']))
        up = V(0, 1, 0) * cos(g['lean']) + fw * sin(g['lean']); cf = fw * cos(g['lean']) - V(0, 1, 0) * sin(g['lean'])
        breathe = .035 * sin(s * 2.1); film = unwarp(s)
        jig = sum(k * exp(-(film - q) * 5.5) * sin((film - q) * 44) for q, k in ((SLAM, .5), (LAND + .06, 1.), (23.62, .8), (24.0, 1.), (25.50, .7), (27.60, .8)) if film > q)   # flesh rings after the bones have stopped
        O = V(g['x'], g['y'], g['z'])
        P = O + V(0, 2.22 - g['crouch'], 0) - fw * .35 * sin(g['lean']) - fw * .15 * g['crouch']
        c, q = cos(g['twist']), sin(g['twist'])
        cl, cf2 = lt * c + cf * q, cf * c - lt * q
        C = P + up * (1.22 + breathe * .5); H = C + up * 1.12 + cf * (.20 + .2 * g['nod'])
        o = out[i]
        o[0], o[1], o[2], o[3], o[4] = [*P, g['gone']], [*C, g['adapt']], [*H, jig], [*cf2, g['cl']], [*cl, g['cr']]
        world = lambda v: V(*v) if isinstance(v, W) else O + lt * v[0] + V(0, v[1], 0) + fw * v[2]
        for k, (h, sg) in enumerate((('hl', 1), ('hr', -1))):
            S0 = C + up * .34 + cl * 1.02 * sg
            hd = T.at(h, s, world)
            d = hd - S0; L = np.linalg.norm(d)
            if L > 2.12: hd = S0 + d * 2.12 / L
            E = joint(S0, hd, 1.08, 1.05, lt * sg * .9 - V(0, .7, 0) - fw * .5)
            o[5 + 3 * k], o[6 + 3 * k], o[7 + 3 * k] = [*S0, 0], [*E, 0], [*hd, 0]
        for k, sg in ((0, 1), (1, -1)):
            F = feet[k]; ideal = root + V(lt[0], lt[2]) * .62 * sg + V(fw[0], fw[2]) * (.22 * sg)
            if F['p'] is None or g['y'] > .05 or g['y'] < -.05:
                F['p'] = ideal.copy(); F['y'] = max(g['y'], 0) + (.15 + .2 * k) * (g['y'] > .05) if g['y'] >= -.05 else g['y']; F['t'] = 9.
            elif g['slide'] > .5:
                F['p'] = F['p'] + vel * dt; F['y'] *= .8; F['t'] = 9.
            elif F['t'] < D:
                F['t'] += dt; u = min(F['t'] / D, 1.); goal = ideal + vel * D * .6
                F['p'] = F['a'] + (goal - F['a']) * u * u * (3 - 2 * u); F['y'] = .42 * sin(pi * u)
                if u >= 1: F['y'] = 0.; steps.append((unwarp(s), SC * V(F['p'][0], 0, F['p'][1])))
            else:
                F['y'] *= .8
                if np.linalg.norm(F['p'] - ideal) > .55 and feet[1 - k]['t'] >= D * .85:
                    F['a'] = F['p'].copy(); F['t'] = 0.
            foot = V(F['p'][0], F['y'], F['p'][1]); hip = P + lt * .42 * sg - V(0, .12, 0)
            K = joint(hip, foot + V(0, .22, 0), 1.12, 1.08, fw + lt * sg * .25)
            a = 11 + 3 * k
            o[a], o[a + 1], o[a + 2] = [*hip, 0], [*K, 0], [*foot, 0]
        fore = V(*o[10, :3]) - V(*o[9, :3]); fore /= np.linalg.norm(fore)
        o[17] = [*fore, g['blade']]; o[18] = [*up, 0]
        joints = o[[0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16], :3]
        tip = o[10, :3] + fore * max(g['blade'] - .4, 0)
        lo, hi = np.minimum(joints.min(0), tip), np.maximum(joints.max(0), tip)
        m = (lo + hi) / 2
        o[19] = [*m, max(np.linalg.norm(joints - m, axis=1).max() + .75, np.linalg.norm(tip - m) + .3, np.linalg.norm(o[2, :3] - m) + 1.35)]
    return out


def pose(s):
    """None before the summoning and after the attack has consumed it."""
    global _cache
    if _cache is None:
        _cache = simulate()
    if s < warp(19.89) or s > warp(GONE):
        return None
    x = s * RATE; i = min(int(x), len(_cache) - 2); f = x - i
    return _cache[i] + (_cache[i + 1] - _cache[i]) * f


def grip(t):
    """Where the right hand's fingertips meet: the prisoner's body origin while it is held (metres)."""
    T = pose(warp(t)); h, e, f = T[10, :3], T[9, :3], T[3, :3]
    ax = (h - e) / np.linalg.norm(h - e); sd = np.cross(ax, f + V(.01, .02, .03)); sd /= np.linalg.norm(sd); up = np.cross(sd, ax)
    return (h + ax * .74 - up * .20) * SC - V(0, .72, 0)


def wheel(s, t):
    """Centre, axis frame (right, up-in-plane, normal) and angle of the hovering wheel."""
    T = pose(s)
    if T is None:
        return None
    up, f, l = T[18, :3], T[3, :3], T[4, :3]
    n = f * .80 + V(0, .60, 0); n /= np.linalg.norm(n)          # tipped forward so its spokes read from the street
    r = np.cross(V(0, 1, 0), n); r /= np.linalg.norm(r)
    c = T[2, :3] + up * .25 + V(0, .97 + .05 * sin(t * 1.9), 0) - f * .18
    return c * SC, r, np.cross(n, r), n, click(t)
