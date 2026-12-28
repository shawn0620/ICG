"""The fight: choreography, camera, hit reactions and sound, all driven by one table of hits.

python fight.py --still 1.8 11.2        PNG stills in qa/
python fight.py --range 0 10 --out a.mp4
python fight.py --audio                 write mix.wav
"""
import sys, wave, argparse, subprocess, shutil
from math import sin, cos, pi, exp, atan2, sqrt
import numpy as np
import film40
import ground, combat
from film40 import ROOT, FPS, SIZE, W0
from slime import V, jelly

def W(x, y, z=0.): return W0 + V(x, y, z)
def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0.), 1.); return u * u * (3 - 2 * u)
def window(t, a, b, c, d): return smooth(a, b, t) * (1 - smooth(c, d, t))
def unit(q): return q / max(np.linalg.norm(q), 1e-6)
UP, SIDE, FRONT = V(0, 1, 0), V(1, 0, 0), V(0, 0, 1)
_cam = film40.cam
def far_cam(eye, at, lens, bank=0, ortho=0):
    m = _cam(eye, at, lens, bank, ortho)
    if not ortho:                       # same near plane, far plane pushed out so the mountains show
        view = np.linalg.solve(_proj(lens), m)
        p = _proj(lens); p[2] = (0, 0, -1.0002, -.140014); m = (p @ view).astype('f4')
    return m
def _proj(lens):
    k = 1 / np.tan(np.radians(max(lens, 1) / 2))
    return np.array([[k * .5625, 0, 0, 0], [0, k, 0, 0], [0, 0, -1.002002, -.14014], [0, 0, -1, 0]], 'f4')
film40.cam = far_cam

# ------------------------------------------------------------------ hit table
# (time, weight 1-3, victim 0 red / 1 blue / 2 both / None, kind, ink colour)
# "Film time" is seconds in the video, "story time" drives the action. The road roller lasts longer than the
# stretch of story it replaces; Starburst Stream is played several times faster, one cut about every 0.1 s.
CUTS_AT = (26.26, 26.38, 26.50, 26.62, 26.92, 27.04, 27.15, 27.26, 27.36, 27.46, 27.55, 27.64, 27.73, 27.82, 28.22)
FILM_KEYS = (0., 16.60, 17.55, 20.16, 26.15, *CUTS_AT[:4], 26.68, *CUTS_AT[4:], 30.10, 40.)
STORY_KEYS = (0., 16.60, 17.30, 17.96, 23.95, *combat.STRIKES[:4], 24.94, *combat.STRIKES[4:15], 30.10, 40.)
def story(T): return float(np.interp(T, FILM_KEYS, STORY_KEYS))
def film(s): return float(np.interp(s, STORY_KEYS, FILM_KEYS))
# all in film seconds
GRAB, DIVE, SMASH, FLOOR_T, LAUNCH = 16.60, 17.15, 17.55, 17.68, 20.16
MUDA = [17.98 + .08 * j for j in range(23)]
FINAL = 19.96
HITS = []
def H(t, level, who, kind, ink=None, at=None):
    HITS.append(dict(t=t, level=level, who=who, kind=kind, ink=ink, at=at))
RED, BLUEINK, VIOLET, GOLDINK, PINKINK = (1., .08, .16), (.1, .75, 1.), (.72, .2, 1.), (1., .72, .12), (1., .35, .66)
H(2.05, 2, 2, 'body'); H(2.60, 3, 2, 'boom', (1., 1., 1.))
FIST = [4.30 + .13 * j for j in range(12)]
for j, k in enumerate(FIST): H(k, 2 if j % 4 == 3 else 1, 1, 'punch')
H(6.02, 3, 1, 'punch', RED); H(6.56, 3, 1, 'punch', RED); H(6.86, 3, 1, 'rock')
RAM = [8.46 + .115 * i for i in range(8)]
for k in RAM: H(k, 1, 0, 'body')
H(9.40, 3, 0, 'body', BLUEINK)
H(10.42, 2, None, 'sword')
CUTS3 = [11.12, 11.56, 11.98]
DEATH = CUTS3 + [12.22 + .055 * j for j in range(21)]
for j, k in enumerate(DEATH): H(k, 2 if j < 3 else 1, None, 'slice', PINKINK if j == 0 else None, at='clone%d' % j)
H(13.47, 3, 1, 'slice', PINKINK)
PIN_T = story(SMASH)
H(PIN_T, 3, 0, 'body', GOLDINK); H(17.97, 3, 0, 'boom', GOLDINK); H(18.50, 3, 0, 'punch', BLUEINK); H(18.86, 3, 0, 'rock')
STRIKES = combat.STRIKES
for j, k in enumerate(STRIKES[:4]): H(k, 2, None, 'sword', BLUEINK if j == 3 else None, at='cut%d' % j)
H(24.94, 3, 2, 'boom', BLUEINK, at='disc')
for j, k in enumerate(STRIKES[4:15], 4): H(k, 3 if j == 14 else 2, 1, 'sword', RED if j in (4, 14) else None, at='cut%d' % j)
PIERCE = (28.62, 28.98, 29.34)                 # blue bursts through three mountains (film s)
for k in PIERCE: H(story(k), 3, 1, 'rock')
H(34.07, 3, None, 'sword', VIOLET, at='cut15'); H(35.22, 3, 2, 'boom', VIOLET, at='void')
HITS.sort(key=lambda h: h['t'])
HOLD = {1: 0., 2: .067, 3: .15}
STOPPED = (14.77, 17.96)

# ------------------------------------------------------------------ movement
def path(keys): return combat.Path(keys)
def steps(t, times, size):
    """Distance gained from a series of blows: each one shoves, then the body skids to rest."""
    return sum(size * (1 - exp(-(t - k) * 22)) for k in times if t > k)
_red = path([
    (0, -30, 6, -1), (1.3, -17, 4.4, -.7), (1.7, -8, 2.5, .1), (2.05, -1.08, 2.2, 0), (2.33, -1.02, 2.2, 0), (2.60, -1.08, 2.2, 0), (2.84, -6.4, 6.6, .3), (3.20, -10.8, .7, .8), (3.45, -11.8, 1.9, .9),
    (3.8, -10.4, 1.3, .4), (4.3, -9.6, 1.6, 0), (6.1, -9.4, 1.7, 0), (6.24, -4.0, 9.0, 0), (6.44, 4.6, 17.4, -.6), (6.58, 6.4, 17.6, -.8), (6.9, 2.0, 12, 0), (7.3, -5.6, 2.6, 0), (8.4, -6.4, 2.2, 0),
    (9.38, -6.4, 2.2, 0), (9.75, -10.4, 1.3, .5), (10.3, -10.4, 2.6, .2), (11.4, -10.0, 2.4, .2), (13.0, -8.6, 2.4, .3),
    (14.0, -6.4, 2.5, .25), (14.77, -5.3, 2.51, .24), (17.96, -5.3, 2.51, .24), (18.14, -7.8, 9.6, .2),
    (18.34, -10.0, 16.6, 0), (18.50, -10.6, 17.6, 0), (18.66, -11.4, 10, .2), (18.86, -12.2, .55, .4), (19.05, -12.6, 2.6, .4), (19.3, -13.0, .7, .4), (19.9, -14.0, 1.0, .2), (22.4, -13.8, 1.6, .3),
    (23.56, -14.0, 1.8, .3), (24.08, -13.4, 2.5, .28), (24.87, -12.7, 2.7, .13), (25.05, -13.6, 2.8, .2),
    (25.31, -3.0, 2.4, .3), (25.67, -2.2, 3.4, .5), (26.03, -1.4, 5.0, -.2), (26.43, -.6, 6.2, .3),
    (27.13, .9, 8.4, .35), (27.46, 1.8, 10.0, .1), (27.79, 2.7, 11.6, -.2), (28.15, 3.6, 13.2, -.4), (28.53, 4.5, 14.8, -.3),
    (28.88, 5.3, 16.2, 0), (29.27, 6.2, 17.4, .3), (29.75, 3.1, 11.0, 1.2), (30.3, -5, 2.2, 1), (30.85, -9.1, .7, .8),
    (32.45, -12.9, .65, 0), (33.12, -12.6, .65, 0), (33.45, -11.4, 2.1, 0), (33.62, -8.8, 2.1, 0), (33.85, -5.6, 3.1, 0), (34.07, -2.81, 3.55, 0), (34.25, -2.81, 3.55, 0),
    (34.93, -1.02, 3.68, .18), (35.31, -.7, 3.75, .28), (36.0, -3.0, .62, 1.2), (40, -2.9, .62, 1.2)])
_blue = path([
    (0, 30, 6, -1), (1.3, 17, 4.4, -.7), (1.7, 8, 2.5, .1), (2.05, 1.08, 2.2, 0), (2.33, 1.02, 2.2, 0), (2.60, 1.08, 2.2, 0), (2.84, 6.0, 6.0, -.2), (3.20, 6.8, .7, -.6), (3.45, 6.0, 2.0, -.5),
    (3.8, 4.6, 1.3, -.2), (4.3, 4.2, 1.8, 0), (6.02, 4.2, 1.8, 0), (6.20, 5.4, 9.4, 0), (6.40, 6.4, 17.0, -.3), (6.56, 6.8, 17.2, -.4), (6.70, 8.0, 9, -.6),
    (6.86, 9.2, .55, -.6), (7.02, 9.4, 3.6, -.4), (7.30, 8.0, 3.2, -.2), (7.65, 7.2, 4.4, 0), (9.0, 7.2, 4.2, 0), (10.2, 8.6, 3.6, 0), (13.42, 6.8, 3.0, .3), (13.47, 6.8, 3.0, .3),
    (13.68, 10.4, 8.6, .5), (13.86, 11.4, 9.2, .6), (14.10, 11.0, 2.2, .9), (14.3, 10.6, 3.4, 1.0), (14.77, 9.91, 2.53, 1.26), (15.64, 9.27, 3.26, 1.5), (16.41, 5.21, 1.16, 2.14),
    (17.89, 3.11, 3.68, 1.63), (18.16, -2.0, 9.0, 1.2), (18.38, -9.0, 19.0, .6), (18.50, -9.7, 18.7, .3), (18.80, -6.0, 15, .5), (19.2, 4.0, 9, .8), (19.65, 11.0, 5.0, .14), (21.37, 12.4, 7.8, -.2),
    (22.2, 10.4, 7.2, .15), (23.2, 8.4, 2.4, .5), (24.87, 6.6, 2.2, .8), (25.05, 3.2, 2.2, .4), (25.31, -.4, 2.4, .3),
    (25.67, .4, 3.4, .5), (26.03, 1.2, 5.0, -.2), (26.43, 2.0, 6.2, .3), (27.13, 3.5, 8.4, .35), (27.46, 4.4, 10.0, .1),
    (27.79, 5.3, 11.6, -.2), (28.15, 6.2, 13.2, -.4), (28.53, 7.1, 14.8, -.3), (28.88, 7.9, 16.2, 0), (29.27, 8.8, 17.4, .3),
    (29.55, 12.6, 9.0, -1.6), (29.92, 16.0, .6, -3.0), (30.2, 16.4, 3.2, -3.2), (30.75, 15.2, 5.8, .3), (31.37, 14.5, 6.5, 1), (32.51, 14.2, 5.6, .66),
    (33.56, 15.9, 4.5, .36), (34.94, 12.4, 3.4, 1), (35.3, 13, 3.2, 1), (36.0, 1.6, .62, 1.0), (40, 1.5, .62, 1.0)])
def kick(t, k, d, size, settle=9.):
    """A blow throws the body along d at once; it then swings back."""
    a = t - k
    return d * size * (1 - exp(-a * 30)) * exp(-a * settle) if a > 0 else d * 0
def juggle(t):
    """Red bounced around in the air by the clones: every ram sends it a new way, ever higher."""
    q = V(0, 0, 0)
    for i, k in enumerate(RAM):
        if t <= k: continue
        d = -ram_dir(i); a = 1 - exp(-(t - k) * 20)
        q = q + V(d[0] * 1.5, 1.05 + d[1] * 1.2, d[2] * .8) * a + d * 1.1 * sin(min((t - k) * 14, pi))
    return q
def red(t):
    p = _red(t).copy()
    if 8.4 < t < 9.40: p += juggle(t)
    elif 9.40 <= t < 9.75:                               # smashed out of the air into the lake
        u = smooth(9.40, 9.60, t)
        top = _red(9.40) + juggle(9.40); floor = V(-10.0, .5, .5) + W0
        p = top * (1 - u) + floor * u
        p = p * (1 - smooth(9.60, 9.75, t)) + _red(t) * smooth(9.60, 9.75, t)
        p[1] += 1.6 * sin(pi * smooth(9.60, 9.75, t))
    for k in STRIKES[:4]: p = p + kick(t, k, V(-1, .3, 0), .6)
    if 25.2 < t < 29.6:
        for j, k in enumerate(STRIKES[4:15], 4): p = p + kick(t, k + .05, swing_dir(j), 1.0, 8)
    return p
def swing_dir(j):
    return unit(V(((.1, .9), (.3, -.9), (1., .1), (-.5, .7))[j % 4][0], ((.1, .9), (.3, -.9), (1., .1), (-.5, .7))[j % 4][1], .35 * sin(j * 2.1)))
def blue(t):
    p = _blue(t).copy()
    if 4.2 < t < 6.02:
        p += V(steps(t, FIST, .50), .025 * steps(t, FIST, 1.), 0)
        for j, k in enumerate(FIST):                     # each fist knocks the head a different way
            p = p + kick(t, k, V(.35, sin(j * 2.3 + .6), .7 * cos(j * 1.9)), 1.15, 10)
    elif 6.02 <= t < 6.20: p += V(6.0, .3, 0) * (1 - smooth(6.02, 6.20, t))
    if 25.2 < t < 29.6:
        for j, k in enumerate(STRIKES[4:15], 4): p = p + kick(t, k, swing_dir(j), 1.7, 7)
    return p
# ---- the island: whoever is down in a crater stands lower ----
def grounded(p, t):
    if p[1] > 3.3: return p
    dip = min(0., ground.height(p[0], p[2], t, W0))
    return p + UP * (dip + min(.35, -dip)) * (1 - smooth(1.6, 3.3, p[1])) if dip < 0 else p

# ---- time stop: the road roller ----
ROLL_X, ROLL_Z, TILT = -3.55, -1.06, .16
PIN_X, PIN_Z = -5.45, 1.05                                  # where the red one is flattened
PIN_FLOOR = float(ground.height(W0[0] + PIN_X, PIN_Z, 17.8, W0)) + .72
def pulse(T, rate=24.):
    """A short kick after every blow of the barrage."""
    return sum(exp(-(T - k) * rate) for k in MUDA + [FINAL] if 0 <= T - k < .3)
def landed(T): return sum(T >= k for k in MUDA)
def flatness(T):
    """Height of the red one, as a fraction of her normal height."""
    if T < SMASH: return 1.
    if T < FLOOR_T: return 1. - .74 * smooth(SMASH, FLOOR_T, T) * .93
    a = T - FLOOR_T
    return .31 - .1 * exp(-a * 9) * cos(a * 34) - .0024 * landed(T) + .05 * pulse(T)
def roller_frame(T):
    """Position and rotation of the road roller."""
    tilt = TILT * smooth(DIVE, SMASH, T)
    if T < DIVE: bottom = 14.6 + .25 * sin((T - GRAB) * 7)
    elif T < SMASH: bottom = 14.6 - 11.2 * ((T - DIVE) / (SMASH - DIVE)) ** 2.0
    elif T < FLOOR_T: bottom = 3.4 + (PIN_FLOOR + .55 - 3.4) * smooth(SMASH, FLOOR_T, T)
    else:
        n = landed(T)
        bottom = PIN_FLOOR + .55 - .007 * n - .12 * pulse(T) + (.0 if n else .35 * exp(-(T - FLOOR_T) * 12) * abs(sin((T - FLOOR_T) * 22)))
    base_y = bottom + 1.05 - (-1.75 * sin(tilt) + 1.05 * cos(tilt))
    R = combat.Z(tilt + .03 * sin(T * 93) * pulse(T, 30))
    return V(W0[0] + ROLL_X, base_y, ROLL_Z), R
def on_roller(T, x, y, z):
    base, R = roller_frame(T)
    return base + R @ V(x, y, z)
def rider(T):
    """Where the blue one is: holding the roller from above, then pounding on top of it."""
    if T < SMASH: return on_roller(T, -1.35, 3.75, .45)
    u = max([0.] + [(T - k) / .08 for k in MUDA if 0 <= T - k < .08])
    hop = .55 * sin(pi * min(u, 1.))
    wind = 1.3 * window(T, MUDA[-1] + .02, MUDA[-1] + .12, FINAL - .05, FINAL)     # rears back for the last blow
    return on_roller(T, -1.35, 3.55, .45) + UP * (hop + wind)
def guardian_at(T):
    lift = .5 * sin(pi * min(max((T - MUDA[-1]) / (FINAL - MUDA[-1]), 0), 1))
    return on_roller(T, .35, 4.0, -2.7) + UP * lift
_red_path, _blue_path = red, blue
def red(t):
    p = grounded(_red_path(t), t)
    T = film(t)
    pan = V(W0[0] + PIN_X, PIN_FLOOR + .9 * flatness(min(T, LAUNCH - .01)) + .05, PIN_Z)
    if SMASH <= T < LAUNCH:
        u = smooth(SMASH, FLOOR_T, T); p = p * (1 - u) + pan * u
    elif t >= 35.9: p = p + UP * .55 * smooth(35.9, 36.3, t)
    elif LAUNCH <= T and t < 18.14:
        u = smooth(17.96, 18.14, t); p = pan * (1 - u) + p * u
    return p
def blue(t):
    p = grounded(_blue_path(t), t)
    T = film(t)
    if GRAB <= T < LAUNCH: p = rider(T)
    elif t >= 35.9: p = p + UP * .3 * smooth(35.9, 36.3, t)
    elif LAUNCH <= T and t < 18.22:
        u = smooth(17.96, 18.22, t); p = rider(LAUNCH - .01) * (1 - u) + p * u + UP * 3 * sin(pi * u)
    return p
combat.red, combat.blue = red, blue
# (x, z from the duel centre, radius, height)
MOUNTAINS = ((24.0, -1.8, 3.2, 19.0), (34.5, -2.4, 3.6, 19.5))
# lower ones she sails over, which Hollow Purple then ploughs through on the way back
LOW = ((40.5, .2, 3.0, 13.5), (29.5, .9, 3.0, 11.5))        # the third is one of the distant peaks
PEAKS = ((24.0, 16.4, .4), (34.5, 16.0, .3), (46.1, 15.4, .6))
FAR = W(55, 14.5, -2.)
FLY0 = []
def flight(T):
    if not FLY0: FLY0.append(_near_blue(29.27).copy())
    keys = (28.22, 28.30, *PIERCE, 29.50, 29.80)
    pts = [FLY0[0], FLY0[0] + V(1.0, .1, 0), *[W(*p) for p in PEAKS], W(51.5, 14.7, -1.9), FAR]
    return V(*[np.interp(T, keys, [p[i] for p in pts]) for i in range(3)]) + UP * .16 * sin(3 * T) * smooth(29.6, 30.0, T)
_near_blue = blue
def blue(t):
    T = film(t)
    if T < 28.22 or t >= 35.9: return _near_blue(t)
    if t < 35.22: return flight(T)
    u = smooth(35.22, 35.9, t)                          # blown back to the island by the last explosion
    return flight(T) * (1 - u) + _near_blue(t) * u
combat.blue = blue
_hands2 = combat.hands
def hands(t, p, who, side, d):
    if who == 1 and 30.11 <= t < 32.75:                   # one hand under each orb, then both together
        c = combat.void_center(t)
        return p + (c + combat.orb_offset(t, side) - p) * .72 + V(0, -.25, 0)
    return _hands2(t, p, who, side, d)
combat.hands = hands
def guardian_hold(t):
    """Rotation and wrist positions of the guardian while it carries and pounds the roller."""
    T = film(t)
    if not GRAB <= T < LAUNCH: return None
    rot = combat.Y(.05) @ combat.X(.32 + .06 * pulse(T))
    if T < SMASH: return rot, {-1: on_roller(T, -1.9, 2.5, -1.25), 1: on_roller(T, 1.9, 3.0, -1.2)}
    n = landed(T); u = max([0.] + [(T - k) / .08 for k in MUDA if 0 <= T - k < .08])
    fists = {}
    for side in (-1, 1):
        hitting = (n % 2 == 0) == (side < 0)
        down = V(.2 + side * 1.35, 3.0, -.9); up = V(side * 2.6, 5.3, -1.9)
        q = down * (1 - u) + up * u if hitting else up * (1 - u) + down * u
        if T >= MUDA[-1] + .08:                              # both fists up, then down together
            w = smooth(MUDA[-1] + .08, FINAL - .06, T) * (1 - smooth(FINAL - .06, FINAL, T))
            q = down * (1 - w) + (up + V(0, 1.2, 0)) * w
        fists[side] = on_roller(T, *q)
    return rot, fists
combat.holder = guardian_hold
_hands = combat.hands
def hands(t, p, who, side, d):
    T = film(t)
    if who == 1 and GRAB <= T < LAUNCH:
        if T < SMASH: return on_roller(T, -1.35 + side * .75, 2.55, .75)
        n = landed(T); u = max([0.] + [(T - k) / .08 for k in MUDA if 0 <= T - k < .08])
        hitting = (n % 2 == 0) == (side < 0)
        lift = u if hitting else 1 - u
        return on_roller(T, -1.35 + side * .85, 2.6 + 1.25 * lift, 1.0)
    return _hands(t, p, who, side, d)
combat.hands = hands
def cutpoint(j, t):
    if j < 4: return combat.disc(t) - SIDE * 1.28 + UP * .18 * (-1) ** j
    if j < 15:
        b = blue(t); return b + unit(red(t) - b) * 1.05 + V(0, .2 * (-1) ** j, .1)
    return red(t) + V(3.45, .1, 0)
combat.cutpoint = cutpoint

# ------------------------------------------------------------------ bodies
def squash_args(who, t):
    """How hard the last blows are still shaking this body, and along which axis."""
    k, n, shut = 1., SIDE, 0.
    for h in HITS:
        a = t - h['t']
        if h['who'] in (who, 2) and 0 <= a < .45:
            amp = (0, .32, .5, .72)[h['level']] * exp(-a * 8) * cos(a * 24)
            k *= 1 - amp; shut = max(shut, 1 - smooth(.18, .34, a))
    return max(k, .45), shut
def deform(g, start, c, k, n):
    if abs(k - 1) < .01: return
    nn = np.outer(n, n); M = (k * nn + (np.eye(3) - nn) / sqrt(k)).astype('f4')
    for name, parts in g.parts.items():
        for i in range(start.get(name, 0), len(parts)):
            a = np.array(parts[i], 'f4'); A = a[:9].reshape(3, 3).T
            a[:9] = (M @ A).T.ravel(); a[9:12] = c + M @ (a[9:12] - c)
            parts[i] = tuple(a)
def actor(g, t, who, p, yaw, tilt, roll, mood, size=1.0, squash=1.0, axis=SIDE, hands=True):
    start = {n: len(v) for n, v in g.parts.items()}
    base = jelly(g, t, who, p, yaw, tilt, roll, 1 + .04 * sin(t * 7 + who * 2), size, mood, (0, 0, 1, 0))
    if hands:
        for s in (-1, 1):
            d = base.world(V(s * .97, -.18, .54))
            d = combat.hands(t, p, who, s, d)
            if np.linalg.norm(d - p) > 1.4:
                combat.line(g, p + unit(d - p) * .8, d, .085, 'ff7464' if who == 0 else '76ebff', 3)
                g.geom('drop', d, V(.19, .23, .19), 'ff7464' if who == 0 else '76ebff', 44)
    deform(g, start, p, squash, axis)

TUMBLES = ((2.62, 3.45, 2, 2), (6.04, 6.44, 1, 2), (6.58, 6.86, 1, 1), (6.88, 7.14, 1, 1), (8.46, 9.38, 0, 3), (9.42, 9.75, 0, 1),
           (13.5, 14.3, 1, 2), (18.0, 18.46, 0, 2), (18.52, 18.86, 0, 1), (18.88, 19.3, 0, 1), (29.3, 29.92, 1, 2))
FLIGHTS = ((2.60, 3.30, 2), (6.02, 6.44, 1), (6.56, 7.10, 1), (8.46, 9.75, 0), (13.47, 14.15, 1),
           (17.97, 18.40, 0), (18.50, 19.20, 0), (29.27, 30.10, 1), (35.22, 35.9, 2))
def hurting(i, t):
    if any(who in (i, 2) and a <= t < b for a, b, who in FLIGHTS): return True
    if i == 0 and SMASH <= film(t) < LAUNCH: return True
    return any(h['who'] in (i, 2) and 0 <= t - h['t'] < (0, .14, .3, .45)[h['level']] for h in HITS)
def cast(g, t):
    for i, move in enumerate((red, blue)):
        h = STOPPED[0] if i == 0 and STOPPED[0] < t < STOPPED[1] else t
        if i == 0 and film(t) >= SMASH: h = t
        p = move(t if i == 0 else h); vel = (move(h + .02) - move(h - .02)) / .04; other = (red, blue)[1 - i](h)
        if np.linalg.norm(vel) > 60: vel = vel * 60 / np.linalg.norm(vel)
        s = 1 - 2 * i
        yaw = s * (.82 + .1 * sin(3 * h))
        tilt = float(.22 * np.tanh(vel[2] * .2)); lean = float(-.45 * np.tanh(vel[0] * .12))
        speed = float(np.linalg.norm(vel))
        spin = 0.
        for a, b, who, turns in TUMBLES:
            if who in (i, 2) and a < h < b:
                u = (h - a) / (b - a); spin = -s * 2 * pi * turns * (1 - (1 - u) ** 1.7)
                tilt += sin(u * pi * turns * 2) * .7; yaw += sin(u * pi * 3) * .8
        roll_hit = 0.
        for n, hit in enumerate(HITS):                      # a blow twists the body before it recovers
            d = h - hit['t']
            if hit['who'] in (i, 2) and 0 <= d < .5:
                roll_hit += (-1) ** n * (0, .35, .55, .8)[hit['level']] * (1 - exp(-d * 30)) * exp(-d * 8)
        spin += roll_hit; tilt += .6 * roll_hit
        k, shut = squash_args(i, h)
        if 2.05 <= NOW_[0] < 2.60: k, shut = .8 - .04 * smooth(2.05, 2.60, NOW_[0]), 0.
        daze = window(h, 7.08, 7.14, 7.2, 7.3) * i + window(h, 19.3, 19.4, 19.6, 19.9) * (1 - i) + window(h, 29.92, 30.0, 30.1, 30.3) * i
        rest = smooth(35.9, 36.4, h)
        mood = (max(shut, daze, rest * (1 - smooth(37.7, 37.95, h)), smooth(39.15, 39.35, h)), 0., (.95 - .8 * rest) * (1 - shut) + .3 * window(h, 37.9, 38.1, 38.4, 38.6), .55 * (1 - rest) + .85 * smooth(38.45, 38.8, h))
        if rest: yaw, tilt, lean = yaw * (1 - rest * .5), 0., s * .22 * rest; k = 1 - .2 * rest * (1 - smooth(38.2, 39.4, h) * .6)
        power = 0.
        if not rest:                                          # nobody is smiling in a fight
            mood = (mood[0], .8, min(mood[2], .42), .08)
            for a, b, who, _ in CHARGES:
                if who == i and a <= NOW_[0] < b + .25:
                    u = smooth(a, b, NOW_[0])
                    mood = (.34 * window(u, .1, .35, .62, .72), 1.0, .06, 0.)     # narrowed, then eyes snap open
                    power = smooth(.70, .82, u)
        axis = UP if rest else unit(other - p)
        T = film(t)
        pinned = i == 0 and SMASH <= T < LAUNCH
        if i == 0 and GRAB <= T < SMASH:                    # frozen, staring up at what is coming
            mood, yaw, tilt = (0., 0., .95, 0.), .25, -.25 * smooth(DIVE, SMASH, T)
        if pinned:                                          # flattened under the drum, face peeking out
            k, axis, yaw, tilt, lean, spin = flatness(T), UP, .12, -.45, 0., 0.
        if i == 0 and LAUNCH <= T < LAUNCH + .3:            # springs back into shape as she is thrown
            k = 1 - .74 * exp(-(T - LAUNCH) * 11) * cos((T - LAUNCH) * 30)
        riding = i == 1 and GRAB <= T < LAUNCH
        if riding:                                          # yelling, fists going
            mood = (0., 1., .95 if T > MUDA[0] else .5, 0.); power = .9
            axis, yaw, tilt = UP, -.2, .25 if T >= SMASH else 0.
            k = 1 - .22 * min(pulse(T, 30), 1.) + .1 * window(T, MUDA[-1], FINAL - .08, FINAL - .02, FINAL)
            lean, spin = .12, 0.
        if not rest and speed > 14 and not pinned and not riding:                           # smear along the direction of flight
            axis = unit(vel); k = 1 + min((speed - 14) / 70, .55)
        mark = {name: len(v) for name, v in g.parts.items()}
        actor(g, h, i, p, yaw, tilt, spin + lean, mood, 1.0, k, axis)
        hurt = hurting(i, t if i == 0 else h)
        if hurt:
            mood = (1., 1., .9, -1.); power = 0.
            # redraw with the hurt face
            for name, parts in g.parts.items(): del parts[mark.get(name, 0):]
            actor(g, h, i, p, yaw, tilt, spin + lean, mood, 1.0, k, axis)
        g.mood[i][:] = mood
        g.gaze[i][:] = (0., 0., 1. - .45 * power, .85 * power)
        if i == 0 and GRAB <= film(t) < SMASH: g.gaze[i][:] = (0., .6, 1.15, 0.)
        if rest and i < 2: g.gaze[i][:] = (.0, .55 * window(h, 37.8, 38.0, 38.5, 38.8), 1.05, 0.)
        if power > 0:                                         # the glint as the eyes light
            for side in (-1, 1):
                q = p + V(sin(yaw), 0, cos(yaw)) * 1.02 + V(cos(yaw), 0, -sin(yaw)) * side * .33 + UP * .05
                g.spark(q, .42 * power, 'ffd9a0' if i == 0 else 'b8f4ff', .55 * power, 1)
        if speed > 7 and h < 35.9: combat.speed(g, h, move, p, vel, i)
        if daze > .1:
            for j in range(5):
                a = t * 6 + j * 1.26
                g.spark(p + V(cos(a) * .8, 1.25, sin(a) * .45), .12, 'ffe27a', 1.5 * daze, 1)
    return red(t), blue(t)
combat.cast = cast

# ------------------------------------------------------------------ clones: they attack, then get cut apart
def ram_dir(i):
    a = (.25, 2.9, -.5, 3.5, .9, 2.2, -.1, 3.2)[i]
    return unit(V(cos(a), .35 * sin(i * 2.1) + .1, sin(a)))
def hover(j, t):
    a = j * 2.39996 + .14 * t
    r = 4.3 + 1.5 * (j % 3)
    c = V(-9.2, 0, 0) + W0
    return c + V(cos(a) * r * 1.15, 1.0 + .85 * (j % 4) + .15 * sin(3 * t + j), sin(a) * r * .75)
def clone_pos(j, t):
    born = 7.66 + .012 * j
    u = smooth(born, 8.35 + .012 * j, t)
    home = blue(7.66) + V(0, 0, 0)
    q = home * (1 - u) + hover(j, t) * u + UP * sin(pi * u) * (1.5 + 2 * ((j * .618) % 1))
    if j < 8:                                            # the rammers
        k = RAM[j]; hit = red(k - .001) + ram_dir(j) * 1.85
        w = window(t, k - .3, k, k + .02, k + .3)
        q = q * (1 - w) + hit * w
    return grounded(q, t) if t > born + .7 else q
def one_clone(g, t, j, p, size, roll, shut=0.):
    old = g.mood[1].copy(), g.gaze[1].copy(), g.ice
    target = red(t); d = target - p
    actor(g, t, 1, p, atan2(d[0], d[2]) * .65, .1, roll, (shut, 0, .9 * (1 - shut), .5), size, hands=False)
    g.mood[1], g.gaze[1], g.ice = old; g.actors.pop()
def smoke(g, p, a, scale=1.):
    if not 0 <= a < .65: return
    grow = 1 - exp(-a * 9)
    for i in range(26):
        d = unit(V(sin(i * 12.9), sin(i * 4.1 + 1), cos(i * 7.7)))
        g.spark(p + d * (.25 + 1.15 * grow) * scale * (.4 + (i * .37) % 1) + UP * a * .9, (.34 + .3 * ((i * .71) % 1)) * scale * (1 + a),
                'f4efff' if i % 3 else 'b9b2d8', .95 * (1 - smooth(.18, .65, a)), 6)
def slash_line(g, p, a, angle, color, length=2.6):
    if not -.02 <= a < .22: return
    d = V(cos(angle), sin(angle), .15)
    grow = smooth(-.02, .05, a); fade = 1 - smooth(.09, .22, a)
    l = length * grow
    combat.line(g, p - d * l, p + d * l, .075 * fade, 'ffffff', 7, 'log')
    for i in range(14):
        q = p + d * l * (i / 6.5 - 1)
        g.spark(q, .2 * fade, color, 1.4 * fade, 1)
def petal_stream(g, a, b, t, t0, t1, lift, seed):
    """A ribbon of blade petals that flies from a to b and arrives at t1."""
    head = (t - t0) / (t1 - t0)
    if not 0 < head < 1.35: return
    for n in range(46):
        u = head - n * .0085
        if not 0 < u < 1: continue
        q = a * (1 - u) + b * u + V(sin(seed), 1.0, cos(seed)) * lift * sin(pi * u)
        q = q + V(cos(n * 2.4 + 14 * t), sin(n * 2.4 + 14 * t), sin(n)) * (.12 + .011 * n)
        g.geom('petal', q, V(.085, .19, .06) * (1 - n / 70), 'ff8fc4', 92, combat.Z(n + t * 9) @ combat.Y(n * 1.7))
        if n % 3 == 0: g.spark(q, .2, 'ff5ea8', .9, 1)
def siege(g, t, A, B):
    if t > 14.0: return
    if t > 9.35 and t < 12.9: combat.bloom(g, t, A)
    for j in range(24):
        born, die = 7.66 + .012 * j, DEATH[j]
        if t < born: continue
        if 10.95 <= t < 12.20 or 9.75 <= t < 10.40:      # close-ups: nothing between lens and the subject
            star = -1 if t < 10.95 else 0 if t < 11.34 else 1 if t < 11.77 else 2
            eye = camera(t)[0]; aim = red(t) if star < 0 else clone_pos(star, DEATH[star])
            here = clone_pos(j, min(t, die)); ab = aim - eye
            u = np.dot(here - eye, ab) / np.dot(ab, ab)
            if j != star and u < 1.3 and np.linalg.norm(here - eye - ab * min(max(u, 0), 1.3)) < (3.4 if star < 0 else 2.3): continue
        if t < die:
            p = clone_pos(j, t)
            one_clone(g, t, j, p, .72 * smooth(born, born + .2, t), .35 * sin(6 * t + j) if t > 8.3 else (t - born) * 9)
            if t < born + .25: smoke(g, p, t - born, .5)
        else:
            a = t - die; p = clone_pos(j, die)
            ang = (.6, -.5, 1.25, -1.1)[j % 4]
            n = V(-sin(ang), cos(ang), 0)
            if a < .2:                                    # cut in two along the slash
                for s in (-1, 1):
                    q = p + n * s * (.22 + 2.6 * a) + V(cos(ang), sin(ang), 0) * s * a * 1.2
                    start = {m: len(v) for m, v in g.parts.items()}
                    one_clone(g, die, j, q, .72, s * a * 3, 1.)
                    deform(g, start, q - n * s * .12, .46, n)
            smoke(g, p, a - .12, 1.0)
            slash_line(g, p, a, ang, 'ff7ab8')
            if a < .5:
                for i in range(24):
                    d = unit(V(sin(i * 9.1), sin(i * 3.3 + j), cos(i * 5.7)))
                    g.launch(p, d * (3 + i % 5), a, .07, 'ff9ccc' if i % 2 else 'bfefff', 1.2, 5)
        if die - .5 < t < die + .2:
            origin = W(-13.97 + (j * 7 % 32) * .96, 5.2, 5.7 * (-1) ** j)
            petal_stream(g, origin, clone_pos(j, die), t, die - (.5 if j < 3 else .32), die, 1.6, j)
    for i, dx in enumerate((-1.3, 0, 1.3)):
        petal_stream(g, W(-8 + 4 * i, 6.5, 6 * (-1) ** i), blue(13.47) + V(0, dx * .3, 0), t, 12.85, 13.47, 2.5, i)
    slash_line(g, blue(13.47), t - 13.47, .7, 'ff7ab8', 4.0); slash_line(g, blue(13.47), t - 13.51, -.55, 'ff7ab8', 3.6)
combat.siege = siege
def sentinel(t):
    if GRAB <= film(t) < LAUNCH: return guardian_at(film(t))
    home = V(red(14.77)[0] + 7.0, 4.7, -.6)
    return home - UP * 7.5 * (1 - smooth(14.12, 14.76, t)) + UP * .14 * sin(9 * t)
combat.sentinel = sentinel

# ------------------------------------------------------------------ what every blow leaves behind
def where(h, t):
    at = h['at']
    if at is None:
        if h['who'] == 2: return (red(h['t']) + blue(h['t'])) / 2
        v, o = (red, blue) if h['who'] == 0 else (blue, red)
        p = v(h['t']); return p + unit(o(h['t']) - p) * 1.0 if h['who'] is not None else p
    if at.startswith('clone'): return clone_pos(int(at[5:]), h['t'])
    if at.startswith('cut'): return cutpoint(int(at[3:]), h['t'])
    if at == 'disc': return combat.disc(h['t'])
    if at == 'void': return combat.void_center(h['t'])
    return red(h['t'])
def burst(g, t):
    for n, h in enumerate(HITS):
        a = film(t) - film(h['t'])
        if not 0 <= a < .55 or h['kind'] == 'slice' and h['level'] < 3: continue
        L = h['level']; p = where(h, h['t'])
        col = {'punch': 'ffc070', 'body': 'bfeaff', 'sword': 'dffcff', 'boom': 'ffd2a0', 'rock': 'd9c4b0', 'slice': 'ff9ccc'}[h['kind']]
        if a < .2:                                        # spikes of the contact star
            for i in range(7 * L):
                ang = i * 2.39996 + n
                d = V(cos(ang), sin(ang), .35 * sin(i * 3.1)); r0 = .35 + a * 14 * L ** .5
                combat.line(g, p + d * r0, p + d * (r0 + (.5 + .45 * L) * (1 - a * 5) * (1 + (i % 3) * .5)), .045 * L ** .5 * (1 - a * 5), 'ffffff', 7, 'log')
        for i in range(16 * L):
            d = unit(V(sin(i * 8.3 + n), sin(i * 2.9) + .25, cos(i * 6.1 + n)))
            g.launch(p, d * (4 + (i % 7) * 1.4 * L ** .5), a, .05 + .02 * L, col, 1.25, 5)
        g.spark(p, .7 * L * (1 + 3 * a), col, 1.8 * exp(-a * 14), 1)
        if L >= 2 and a < .4:
            combat.ring(g, p, (.3 + a * 9 * (L - 1)), 'ffffff', combat.Y(.5 + n) @ combat.X(.35))
        if h['kind'] == 'rock' and a < .55:
            for i in range(60):
                d = unit(V(-abs(sin(i * 3.7)) if p[0] > W0[0] else abs(sin(i * 3.7)), sin(i * 5.1) + .3, cos(i * 2.2)))
                q = p + d * a * (4 + i % 9) - UP * 5 * a * a
                r = .1 + .09 * (i % 4)
                g.geom('stone', q, V(r, r * .7, r * .85), combat.ROCK[i % 5], 6, combat.Z(i + 7 * a) @ combat.Y(i - 5 * a))
            smoke(g, p, a, 2.2)

def aftermath(t):
    g = combat.newscene(t); g.clock = t
    combat.peaks(g, t); cast(g, t)
    for s, col, edge in ((-1, '191238', 'a763ff'), (1, 'd7feff', '46eeff')):   # the two swords, left standing
        r = combat.Rig(g, W(-.6 + .9 * s, .75 + ground.height(W0[0] - .6 + .9 * s, -1.7, t, W0), -1.7), combat.Z(pi - .2 * s))
        r.add((0, 0, 0), (.07, .36, .07), col, 3, m='log'); r.add((0, .3, 0), (.42, .08, .1), 'ffbc3e', 3, m='gem')
        r.add((0, 1.2, 0), (.1, .9, .04), col, 3, m='log'); r.add((.095, 1.2, 0), (.018, .9, .034), edge, 7, m='log')
    for i in range(90):
        q = W(-12 + (i * 3.17) % 24, 7 - ((i * .71 + t * .45) % 7), -5 + (i * 1.93) % 11)
        g.spark(q, .055, 'ffb9dc' if i % 2 else '9fe8ff', 1.0, 1)
    g.eclipse = 0.
    return g

# ------------------------------------------------------------------ slow motion, atmosphere, anticipation
NOW_ = [0.]
def warp(time):
    return holds(story(time))
def holds(time):
    if 2.05 <= time < 2.60: return 2.05 + (time - 2.05) * .06          # the collision is held in slow motion
    for k, hold in film40.HOLDS:
        if k <= time < k + hold: return k
    return time
DOMAINS = [(10.40, 13.95, (1.0, .10, .36), .55), (14.77, 17.96, (.85, .62, .20), .30), (19.25, 22.9, (.05, .72, .95), .5),
           (25.31, 29.12, (.18, .30, 1.0), .48), (30.10, 36.0, (.62, .12, 1.0), .6)]
CLOUD = 11.5
def crossings():
    """Where and when somebody bursts through the cloud layer: each leaves a widening hole."""
    out = []
    for f in (red, blue):
        prev = f(2.0)[1]
        for k in np.arange(2.0, 35.0, 1 / 60):
            p = f(float(k)); y = p[1]
            if (prev - CLOUD) * (y - CLOUD) < 0: out.append((float(k), float(p[0]), float(p[2])))
            prev = y
    return sorted(out)
CROSS = []
def sky_clouds(t):
    """(amount, height, holes, tint) of the cloud layer at time t."""
    if not CROSS: CROSS.extend(crossings() or [(99, 0, 0)])
    holes = np.zeros((4, 4), 'f4'); alt = CLOUD
    if t < 2.0:                                            # the sea of clouds under the opening view
        amount = 1. - smooth(1.5, 1.9, t); alt = 30.
        holes[0] = (W0[0] - 1.5, 5.5, 5 + 9 * smooth(.55, 1.3, t), smooth(.55, .9, t))
    else:
        high = max(red(t)[1], blue(t)[1])
        amount = smooth(5.0, 8.5, high)
        live = [c for c in CROSS if -0.02 <= t - c[0] < 2.2 and c[0] < 35.][-4:]
        for i, (k, x, z) in enumerate(live):
            a = max(t - k, 0)
            holes[i] = (x, z, 1.2 + 6.5 * (1 - exp(-a * 5)), min(1, a * 30) * (1 - smooth(1.4, 2.2, a)))
    if 35.22 <= t < 35.98:
        a = t - 35.22; amount = 1.; holes[:] = 0
        holes[0] = (W0[0] + 1, .5, 3 + 46 * (1 - exp(-a * 2.6)), 1.)
    if 30.0 <= t < 35.22: amount = smooth(10.8, 12.8, camera(t)[0][1])
    tint = (1., 1., 1.)
    for a, b, col, _ in DOMAINS:
        if a + .2 <= t < b: tint = tuple(float(.45 + .55 * c) for c in col)
    return (amount, alt, holes, tint)
def punch_through(g, t):
    """Puffs thrown up and a ring where the layer is broken, and streaks behind whoever is flying."""
    for k, x, z in CROSS:
        a = t - k
        if not 0 <= a < .7: continue
        c = V(x, CLOUD, z); grow = 1 - exp(-a * 6)
        for n in range(40):
            ang = n * .157; r = (1.2 + 6.0 * grow) * (.75 + .4 * ((n * .618) % 1))
            g.spark(c + V(cos(ang) * r, 1.4 * ((n * .37) % 1) * grow - .3, sin(ang) * r), .5 + .8 * ((n * .71) % 1),
                    'fff0e8' if n % 3 else 'd9b8d8', .8 * (1 - smooth(.15, .7, a)), 6)
        combat.ring(g, c, 1 + 16 * a, 'ffffff', combat.X(1.5708))
        for n in range(24):
            d = V(sin(n * 2.4) * .5, 1., cos(n * 2.4) * .5)
            g.launch(c, d * (5 + n % 7), a, .07, 'ffffff', 1.2, 5)
    for i, f in enumerate((red, blue)):
        if not any(who in (i, 2) and a <= t < b for a, b, who in FLIGHTS): continue
        p = f(t); vel = (f(t + .02) - f(t - .02)) / .04; sp = np.linalg.norm(vel)
        if sp < 9: continue
        d = vel / sp
        for n in range(26):
            off = V(sin(n * 12.9), sin(n * 4.1), cos(n * 7.7)) * (.25 + .5 * ((n * .37) % 1))
            back = ((t * 9 + n * .137) % 1) * min(sp * .09, 3.2)
            q = p - d * (.8 + back) + off
            combat.line(g, q, q - d * (.5 + sp * .02), .022, 'ffffff', 7, 'log')
        for n in range(1, 9):                               # the path the body tore through the air
            g.spark(f(t - n * .022), .55 - .05 * n, 'ffd0c0' if i == 0 else 'c8f0ff', .38 * (1 - n / 9), 6)
def atmosphere(t):
    d = dict(domk=0., domc=(0., 0., 0.), world=(0., 0., 0., 0.), white=0., dof=0., bubble=((0, 0, 0), 1., 0.))
    for a, b, col, k in DOMAINS:
        if a <= t < b + .3:
            d['domk'] = smooth(a, a + .55, t) * (1 - smooth(b, b + .3, t)); d['domc'] = col
            d['world'] = (*col, k * smooth(a, a + .35, t) * (1 - smooth(b, b + .3, t)))
    d['white'] = max(.9 * (1 - smooth(0, .25, t)), window(t, 35.62, 36.0, 36.05, 36.7))
    d['clouds'] = sky_clouds(t)
    if t >= 36: d['world'] = (.34, .46, .72, .55 * (1 - smooth(38.2, 39.6, t)))
    bs = window(t, 2.05, 2.12, 2.54, 2.61)
    if bs > 0: d['bubble'] = (W(0, 2.2), 2.55 - .12 * smooth(2.05, 2.60, t), bs)
    return d
# (start, end, who, colour): the quiet pull before each big move
CHARGES = [(3.50, 4.22, 0, 'ff8a50'), (7.22, 7.64, 1, '7fe6ff'), (9.78, 10.40, 0, 'ff7ab8'), (14.02, 14.75, 1, 'ffd76a'),
           (22.72, 23.45, 0, 'b9f6ff'), (31.55, 32.45, 1, 'c58bff'), (33.45, 34.02, 0, 'ffffff')]
def anticipation(g, t):
    for n, (a, b, who, col) in enumerate(CHARGES):
        if not a <= t < b + .15: continue
        p = (red, blue)[who](t); u = smooth(a, b, t); fade = 1 - smooth(b, b + .15, t)
        for i in range(30):                                 # pebbles and droplets lifted off the lake
            q = (i * .618 + n) % 1; ang = i * 2.39996
            r = 3.0 + 3.0 * ((i * .377) % 1)
            base = p[1] - 2.6 if p[1] > 8 else 0.
            y = base + .1 + (u * .9 + .1 * sin(t * 5 + i)) * (.3 + 1.2 * q)
            pos = V(p[0] + cos(ang) * r, y, p[2] + sin(ang) * r)
            if i % 2: g.geom('stone', pos, V(.11, .09, .1) * (.5 + q) * fade, combat.ROCK[i % 5], 6, combat.Z(i + t * 2) @ combat.Y(i + t))
            else: g.spark(pos, .06 + .05 * q, 'e8fbff', 1.1 * fade, 1)
        for i in range(44):                                 # energy drawn inwards
            d = unit(V(sin(i * 12.9 + n), sin(i * 4.7) * .8 + .15, cos(i * 7.3)))
            f = 1 - ((t * 2.3 + i * .137) % 1)
            q = p + d * (1.0 + 3.0 * f)
            combat.line(g, q, q + d * .55 * f * (.3 + u), .014 * fade, col, 7, 'log')
        for i in range(3):                                  # rings closing on the water
            f = 1 - ((t * 1.7 + i / 3) % 1)
            combat.ring(g, V(p[0], p[1] - 2.5 if p[1] > 8 else .06, p[2]), .5 + 4.5 * f, col, combat.X(1.5708))
def dust_waves(g, t):
    for h in HITS:
        a = film(t) - film(h['t'])
        if h['level'] < 3 or not 0 <= a < .9 or h['kind'] == 'slice': continue
        p = where(h, h['t']); grow = 1 - exp(-a * 4.5)
        for i in range(56):
            ang = i * 2 * pi / 56
            r = (1.0 + 8.5 * grow) * (.82 + .3 * ((i * .618) % 1))
            q = V(p[0] + cos(ang) * r, .35 + .9 * grow * ((i * .37) % 1), p[2] + sin(ang) * r * .8)
            g.spark(q, (.55 + .7 * ((i * .71) % 1)) * (1 + a), 'e9dcea' if i % 3 else 'b7a6c8', .62 * (1 - smooth(.2, .9, a)), 6)
def little_path(t):
    """Born from the violet light left in the sky, drifting down to sit on the red one's head."""
    r = red(t); seat = r + V(.02, .98, .06)
    start = W(-.7, 6.2 + DIP, .4)
    u = smooth(36.9, 38.45, t)
    p = start * (1 - u) + seat * u
    p = p + V(sin(u * pi * 2.6) * 1.3, 0, cos(u * pi * 2.6) * .5) * (1 - u)
    hop = window(t, 38.45, 38.62, 38.62, 38.85)
    return p + UP * .28 * hop
def homecoming(g, t):
    if t < 36.0: return
    born = smooth(36.75, 37.35, t)
    c = little_path(max(t, 36.9))
    for i in range(90):                                      # motes gather into a body
        f = smooth(36.0 + (i % 17) * .03, 37.05 + (i % 11) * .03, t)
        if f >= 1: continue
        a0 = i * 2.39996; r = 2.5 + 3.5 * ((i * .618) % 1)
        away = V(cos(a0) * r, 1.5 + 3.5 * ((i * .37) % 1), sin(a0) * r * .5) + W0
        ang = (1 - f) * 2.2
        rel = away - c
        rel = V(rel[0] * cos(ang) - rel[2] * sin(ang), rel[1], rel[0] * sin(ang) + rel[2] * cos(ang))
        g.spark(c + rel * (1 - f), .07 + .06 * ((i * .71) % 1), 'e9b8ff' if i % 3 else 'ffd6ff', 1.3 * smooth(36.0, 36.4, t), 1)
    if born <= 0: return
    size = .46 * born * (1 + .12 * sin((t - 36.75) * 14) * (1 - smooth(37.2, 37.8, t)))
    u = smooth(36.9, 38.45, t)
    land = window(t, 38.42, 38.5, 38.55, 38.75)
    squash = 1 - .3 * land + .05 * sin(t * 6)
    opened = smooth(37.55, 37.75, t)
    happy = smooth(38.5, 38.8, t)
    mood = (max(1 - opened, happy * smooth(39.15, 39.35, t)), 0., .25 + .5 * window(t, 37.7, 37.9, 38.3, 38.5), .9)
    actor(g, t, 2, c, .5 * sin(t * 2.3) * (1 - u), .12 * sin(t * 3.1), .22 * sin(t * 4) * (1 - u), mood, size, squash, UP, hands=False)
    g.spark(c, size * 2.6, 'd99bff', .5 * born * (1 - .6 * smooth(38.3, 39.0, t)), 1)
    for i in range(14):
        a = t * 2.6 + i * .45
        g.spark(c + V(cos(a) * size * 1.6, sin(a * 1.7) * size, sin(a) * size * 1.6), .045, 'f4d6ff', born * (1 - smooth(38.6, 39.3, t)), 1)
    if 38.45 < t < 39.0:
        combat.ring(g, red(t) + UP * .9, .2 + (t - 38.45) * 2.6, 'e9b8ff', combat.X(1.5708))
def roller_parts():
    """(shape, centre, half sizes, colour, rotation) in the roller's own frame: wheels touch y = 0."""
    I3 = np.eye(3); axle = combat.X(pi / 2)
    Y_, DK, ST, BK = 'f7b21a', '2a2233', '8f8aa0', '17131c'
    out = []
    add = lambda shape, p, size, c, R=I3, k=3: out.append((shape, V(*p), V(*size), c, R, k))
    add('cyl', (-1.75, 1.05, 0), (1.05, 1.38, 1.05), ST, axle)            # front drum
    add('cyl', (-1.75, 1.05, 0), (.42, 1.45, .42), Y_, axle)
    add('cyl', (-1.75, 1.05, 0), (.16, 1.52, .16), DK, axle)
    for z in (-.95, .95):                                                 # rear wheels
        add('cyl', (1.75, 1.05, z), (1.05, .42, 1.05), BK, axle)
        add('cyl', (1.75, 1.05, z), (.55, .45, .55), Y_, axle)
        add('cyl', (1.75, 1.05, z), (.18, .50, .18), DK, axle)
    add('box', (.05, 1.68, 0), (2.45, .34, .98), Y_)                      # frame
    add('box', (-1.75, 2.34, 0), (1.18, .15, 1.55), Y_)                   # hood over the front drum
    for z in (-1.52, 1.52):
        add('box', (-1.75, 1.7, z), (.17, .66, .07), DK)
        add('box', (-1.75, 1.05, z), (.26, .26, .09), Y_)
    add('box', (1.05, 2.42, 0), (1.3, .46, 1.08), Y_)                     # engine housing
    for i in range(5):
        add('box', (.35 + .34 * i, 2.45, 1.09), (.09, .3, .03), DK)
    for i in range(12):                                                   # hazard stripes
        for z in (-1.0, 1.0):
            add('box', (-2.3 + .42 * i, 1.46, z), (.15, .13, .02), BK if i % 2 else 'ffd83a', combat.Z(-.5))
    for x in (.0, 1.45):                                                  # cab
        for z in (-.82, .82):
            add('box', (x, 3.45, z), (.07, .65, .07), DK)
    add('box', (.72, 4.16, 0), (1.05, .1, 1.08), Y_)
    add('box', (1.05, 3.05, 0), (.28, .12, .38), BK); add('box', (1.3, 3.38, 0), (.08, .36, .38), BK)
    add('cyl', (.2, 3.2, .2), (.34, .04, .34), BK, combat.Z(.5)); add('cyl', (.33, 3.0, .2), (.05, .3, .05), ST, combat.Z(.5))
    add('cyl', (2.15, 3.45, -.65), (.13, .65, .13), DK); add('cyl', (2.15, 4.12, -.65), (.19, .07, .19), BK)
    add('cyl', (.72, 4.36, 0), (.2, .1, .2), 'ff5a2a', k=8)
    for z in (-1.2, 1.2):
        add('orb', (-2.95, 2.36, z * .8), (.13, .17, .17), 'fff4b0', k=8)
    return out
ROLLER = []
def road_roller(g, t):
    T = film(t)
    if not GRAB <= T < 21.7: return
    if not ROLLER: ROLLER.extend(roller_parts())
    boomed = max(T - LAUNCH, 0.)
    base, R = roller_frame(min(T, LAUNCH))
    for n, (shape, p, size, c, Rp, kind) in enumerate(ROLLER):
        q = base + R @ p; M = R @ Rp; sz = size
        if boomed:                                           # it bursts when time moves again
            h1, h2, h3 = (n * .618) % 1, (n * .414) % 1, (n * .732) % 1
            d = unit(p - V(0, .6, 0) + V(h1 - .5, h2 - .2, h3 - .5) * 1.4)
            fly = (1 - exp(-boomed * 2.2)) / 2.2
            q = q + d * (11 + 12 * h1) * fly + UP * (4 * fly - 5.5 * boomed * boomed)
            M = combat.Z(boomed * (6 * h2 - 3)) @ combat.X(boomed * (7 * h3 - 3.5)) @ M
            sz = size * (1 - .8 * smooth(.8, 1.4, boomed))
            if q[1] < -1.2: q[1] = -1.2
        g.geom(shape, q, sz, c, kind, M)
    if boomed:
        c0 = base + UP * 1.8
        for i in range(70):
            d = unit(V(sin(i * 9.1), abs(sin(i * 3.3)) + .2, cos(i * 5.7)))
            q = c0 + d * (6 + 12 * ((i * .618) % 1)) * (1 - exp(-boomed * 2)) / 2 - UP * 4 * boomed * boomed
            r = (.09 + .12 * ((i * .41) % 1)) * (1 - smooth(.8, 1.4, boomed))
            g.geom('stone', q, V(r * 1.4, r * .5, r), 'f7b21a' if i % 3 else '2a2233', 3, combat.Z(i + 9 * boomed) @ combat.Y(i + 7 * boomed))
        for i in range(36):
            d = unit(V(sin(i * 2.4), .2 + .8 * ((i * .37) % 1), cos(i * 2.4)))
            g.spark(c0 + d * 5.5 * (1 - exp(-boomed * 3)), 1.6 + 1.2 * ((i * .7) % 1), 'ffb13a' if i % 2 else 'ff5a1e', 1.3 * (1 - smooth(.15, .8, boomed)), 6)
        return
    if T < SMASH:                                             # air torn by the fall
        fall = smooth(DIVE, DIVE + .12, T)
        for i in range(44):
            q = base + V(-3.0 + 6.0 * ((i * .618) % 1), 1.5 + 6 * ((T * 9 + i * .19) % 1), -2.0 + 4.0 * ((i * .37) % 1))
            combat.line(g, q, q + UP * (1.2 + 2.8 * fall), .022 * (.35 + fall), 'ffffff', 7, 'log')
    for n, k in enumerate(MUDA + [FINAL]):                    # every blow: ghost fists, a flash and a ring
        a = T - k; big = k == FINAL
        hit = on_roller(T, -1.5 + 2.6 * ((n * .618) % 1), 2.75 + .5 * ((n * .414) % 1), .5 - 1.3 * ((n * .732) % 1))
        if -.07 <= a < .03:                                  # ghost fists raining in
            for j in range(3):
                side = (-1) ** (n + j)
                start = hit + V(side * (1.2 + .5 * j), 2.6 + .4 * j, .9 - .9 * j)
                u = min(max((a + .07 - .012 * j) / .07, 0), 1)
                q = start + (hit - start) * u
                col = '76ebff' if j < 2 else 'ffd76a'
                combat.line(g, start + (hit - start) * max(u - .45, 0), q, .13, col, 7, 'log')
                g.geom('orb', q, V(.3, .3, .3) * (2.0 if big else 1.), col, 3)
        if 0 <= a < (.3 if big else .13):
            d0 = 1 - a / (.3 if big else .13)
            g.spark(hit, (2.6 if big else .8) * (1.3 - d0 * .3), 'fff4c8', (2.0 if big else 1.4) * d0, 6 if not big else 1)
            combat.ring(g, hit, .25 + a * (16 if big else 8), 'ffd76a' if n % 2 else 'aef2ff', combat.X(1.25) @ combat.Y(n))
            for i in range(30 if big else 9):
                d = unit(V(sin(i * 3.7 + n), abs(sin(i * 5.1)), cos(i * 2.2 + n)))
                g.launch(hit, d * (5 + i % 5), a, .09 if big else .06, 'ffe9a0', 1.3, 5)
    for j, k in enumerate((FLOOR_T, FLOOR_T + .12, 18.6, 19.3, FINAL)):      # dust squeezed out as it sinks
        a = T - k
        if 0 <= a < .6:
            for i in range(24):
                ang = i * pi / 12 + j
                q = V(base[0] + cos(ang) * (3.6 + a * 6), PIN_FLOOR + .7 + a * 2.0, ROLL_Z + sin(ang) * (2.4 + a * 5))
                g.spark(q, .45 + a * 1.4, 'b89a98', .5 * (1 - a / .6), 2)

# ---- the last slash cuts a mountain in two
def mountain_cut(g, t):
    cx, cz = W0[0] + film40.CUT_AT[0], film40.CUT_AT[1]; at = film40.CUT_TIME
    edge = lambda x, lift=0.: V(x, film40.CUT_H + .38 * (x - cx) + lift, cz + 10.5)
    start = V(W0[0] + 16, 13., -6.)
    if 29.30 <= t < at:                                        # the crescent on its way
        u = (t - 29.30) / (at - 29.30)
        for k in range(3):
            v_ = max(u - .05 * k, 0); c = start * (1 - v_) + edge(cx) * v_
            prev = None
            for i in range(17):
                a = -1.25 + 2.5 * i / 16
                q = c + V(cos(.36) * sin(a), sin(.36) * sin(a), cos(a) * .35) * (4 + 7 * v_)
                if prev is not None: combat.line(g, prev, q, (.34 - .09 * k) * cos(a * .9), 'bfeaff' if k else 'ffffff', 7, 'log')
                prev = q
    a = t - at
    if 0 <= a < .7:
        grow = smooth(0, .07, a)
        combat.line(g, edge(cx - 22), edge(cx - 22 + 44 * grow), 1.0 * (1 - smooth(.15, .6, a)), 'ffffff', 7, 'log')
        for i in range(60):
            x = cx - 13 + 26 * ((i * .618) % 1)
            g.spark(edge(x, sin(i * 4.1) * a * 4), .6 + 2.2 * a * ((i * .37) % 1), 'ffd9c0' if i % 3 else 'ffffff', 1 - a / .7, 6 if i % 4 else 1)
def starburst(g, t):
    """Every cut leaves a long arc of light; sixteen of them and the ones between pile up into a star."""
    T = film(t)
    if not 26.9 <= T < 28.75: return
    eye, at, *_ = camera(t)
    right = unit(np.cross(at - eye, UP)); up = unit(np.cross(right, at - eye)); front = unit(eye - at)
    main = CUTS_AT[4:]
    times = sorted(main + tuple((a + b) / 2 for a, b in zip(main[:-1], main[1:])))
    b = blue(t)
    for n, k in enumerate(times):
        a = T - k
        last = k == main[-1]
        if not 0 <= a < (.5 if last else .34): continue
        fade = 1 - smooth(.16 if last else .08, .5 if last else .34, a)
        col = ('46eeff', 'a763ff', 'bfefff')[n % 3]
        for m, ang in enumerate((.62, -.62, 1.57, 0.) if last else (n * 2.39996,)):
            d = right * cos(ang) + up * sin(ang)
            side = unit(np.cross(d, front))
            c = b + front * 1.15 + side * (0 if last else .5 * sin(n * 5.1))
            l = (7.5 if last else 3.0 + 1.6 * ((n * .618) % 1)) * smooth(-.01, .045, a)
            combat.line(g, c - d * l, c + d * l, (.24 if last else .075) * fade, 'ffffff', 7, 'log')
            for e in (-1, 1):
                w = side * e * (.3 if last else .13)
                combat.line(g, c - d * l * .86 + w, c + d * l * .86 + w, (.09 if last else .032) * fade, col, 7, 'log')
            tip = c + d * l * (min(a / .05, 1.) * 2 - 1)
            g.spark(tip, (1.5 if last else .7) * fade, col, 1.7 * fade, 1)
        if a < .1:                                        # short rays thrown out in every direction
            for i in range(28 if last else 9):
                ang = i * 2.39996 + n
                d = right * cos(ang) + up * sin(ang)
                r0 = 1.2 + a * 16
                combat.line(g, b + front + d * r0, b + front + d * (r0 + (3.4 if last else 1.3) * (1 - a * 9)), (.05 if last else .025) * (1 - a * 9), col, 7, 'log')
def red_charge(g, t):
    """The red one goes to meet it head on."""
    if not 33.2 <= t < 34.12: return
    p = red(t); vel = (red(t + .02) - red(t - .02)) / .04; sp = np.linalg.norm(vel)
    g.spark(p, 2.6, 'ffb070', .7 * window(t, 33.3, 33.45, 33.9, 34.1), 6)
    if sp > 3:
        d = vel / sp
        for n in range(1, 16):
            q = red(t - n * .016)
            g.spark(q, .75 - .04 * n, 'ff7a5a' if n % 2 else 'ffd27a', .5 * (1 - n / 16), 6)
        for n in range(30):
            off = V(sin(n * 12.9), sin(n * 4.1), cos(n * 7.7)) * (.5 + 1.1 * ((n * .37) % 1))
            back = ((t * 9 + n * .137) % 1) * 4.0
            q = p - d * (.6 + back) + off
            combat.line(g, q, q - d * (1.0 + sp * .03), .028, 'fff0d0' if n % 3 else 'ff8a50', 7, 'log')
    for n, k in enumerate((33.36, 33.52, 33.70, 33.88)):   # rings torn open in the air she leaves behind
        a = t - k
        if 0 <= a < .4:
            d = unit(red(k + .03) - red(k - .03))
            side = unit(np.cross(d, V(0, 0, 1))); up = np.cross(side, d)
            m = np.column_stack((side, d, up))
            combat.ring(g, red(k), .7 + a * 11, 'ffffff', m)
    if t > 33.4:
        for i in range(34):                                  # dust ripped off the ground under her path
            u = i / 33
            q = red(33.4 + u * max(t - 33.4, 0)); age = t - (33.4 + u * max(t - 33.4, 0))
            g.spark(V(q[0], .4 + age * 1.6, q[2] + sin(i * 4.7) * (1 + age * 3)), .4 + age * 1.5, 'd8c4d0', .5 * (1 - min(age / .7, 1)), 6)
def purple_wake(g, t):
    """What Hollow Purple leaves along its path."""
    if not 32.9 <= t < 34.3: return
    fade = 1 - smooth(34.07, 34.3, t)
    for n in range(1, 40):
        k = t - n * .014
        if k < 32.82: break
        q = combat.void_center(k)
        for j in range(3):
            a = n * 2.4 + j * 2.1 + t * 5
            off = V(sin(a) * .6, cos(a), sin(a * 1.7)) * (1.2 + n * .075)
            g.spark(q + off, .55 - .011 * n, 'c45cff' if j else 'ffd0ff', 1.1 * fade * (1 - n / 40), 6 if j == 2 else 1)
        if n % 4 == 0:
            combat.bolt(g, t, q, q + V(sin(n * 3.1) * 3, cos(n * 2.2) * 3.5, sin(n) * 3), 'e7c2ff', .05 * fade, .5, n + int(t * 20))
def pierce_fx(g, t):
    """Each mountain goes up in a flash, a shock ring and a spray of burning rock; blue trails light."""
    T = film(t)
    for n, k in enumerate(PIERCE):
        a = T - k
        if not 0 <= a < .7: continue
        p = W(*PEAKS[n])
        g.spark(p, 3.0 + 9 * a, 'ffe6c0', 2.0 * exp(-a * 9), 6)
        combat.ring(g, p, 1.0 + a * 17, 'ffffff', combat.Z(1.5708) @ combat.X(.2 * n))
        for i in range(70):
            d = unit(V(1.3 * abs(sin(i * 3.7)) - .25, sin(i * 5.1) * .9, cos(i * 2.2)))
            q = p + d * (3 + (i * .618 % 1) * 9) * (1 - exp(-a * 3)) - UP * 3 * a * a
            g.spark(q, .16 + .2 * (i % 3), 'ffb060' if i % 3 else 'fff0d8', 1.6 * (1 - a / .7), 1)
            if i % 3 == 0: combat.line(g, q, q - d * (1.2 * (1 - a)), .05 * (1 - a / .7), 'ffd9a8', 7, 'log')
    for n, k in enumerate(PASS):
        a = t - k
        if not 0 <= a < .6: continue
        p = combat.void_center(k)
        g.spark(p, 4.0 + 8 * a, 'e0a0ff', 2.0 * exp(-a * 8), 6)
        for j in range(2):
            combat.ring(g, p, 2.0 + a * (22 - 6 * j), 'ffd0ff' if j else 'b04cff', combat.Z(1.5708) @ combat.X(.35 * j))
        for i in range(60):
            d = unit(V(sin(i * 3.7) * .5, abs(sin(i * 5.1)) - .2, cos(i * 2.2)))
            q = p + d * (4 + (i * .618 % 1) * 10) * (1 - exp(-a * 4))
            combat.line(g, q, q - d * (2.2 * (1 - a)), .09 * (1 - a / .6), 'c45cff' if i % 3 else 'ffffff', 7, 'log')
    if 28.3 <= T < 29.75:
        b = blue(t)
        g.spark(b, 3.2, '7fe6ff', .55, 6)
        for n in range(1, 18):
            g.spark(flight(T - n * .014), .7 - .035 * n, 'bfefff', .7 * (1 - n / 18), 1)
def extras(g, t):
    pierce_fx(g, t)
    road_roller(g, t); starburst(g, t); red_charge(g, t); purple_wake(g, t); anticipation(g, t); dust_waves(g, t); sky_clouds(t); punch_through(g, t); homecoming(g, t)
    if 2.02 < t < 2.2:                                       # grit hanging in the frozen instant
        for i in range(90):
            d = unit(V(sin(i * 8.3), sin(i * 2.9), cos(i * 6.1) * .6))
            q = W(0, 2.2) + d * (1.6 + 2.8 * ((i * .618) % 1) + (NOW_[0] - 2.05) * .5)
            if i % 3 == 0: g.geom('stone', q, V(.07, .05, .06), combat.ROCK[i % 5], 6, combat.Z(i) @ combat.Y(i * 2))
            else: g.spark(q, .045, 'fff2e0' if i % 2 else 'bfeaff', 1.3, 1)
    if 32.6 < t < 34.07:                                     # the orb tears at the lake as it comes
        p = combat.void_center(t)
        for i in range(7):
            x = p + V(sin(i * 2.4 + t * 9) * 3.2, 0, cos(i * 3.7 + t * 7) * 2.6); x[1] = .05
            combat.bolt(g, t, p, x, 'd9a6ff', .03, .5, i + int(t * 18))
        for i in range(30):
            a = (t * 2.2 + i * .137) % 1
            q = V(p[0] + a * 4.5 + sin(i) * .6, .15 + 1.7 * sin(pi * a) * ((i * .41) % 1), p[2] + (-1) ** i * (.8 + 2.6 * a))
            g.spark(q, .14 + .3 * a, 'd8c4ff', .8 * (1 - a), 6)
    if 35.22 < t < 36.0:                                     # sky splits around the dome
        for i in range(12):
            ang = i * .5236 + .3; r = 6 + 24 * smooth(35.22, 35.8, t)
            a = W(cos(ang) * r * .45, 4 + 6 * sin(i * 1.7) ** 2, sin(ang) * r * .45)
            b = W(cos(ang) * r, 16 + 9 * sin(i * 2.9) ** 2, sin(ang) * r)
            combat.bolt(g, t, a, b, 'e7c2ff', .11, 2.2, i + int(t * 16))

# ------------------------------------------------------------------ camera
SHOTS = []
def shot(t0, t1, anchor, a, b, fov=(40, 40), roll=(0, 0), look=(0, 0, 0), ease='out', dof=0.):
    SHOTS.append((t0, t1, anchor, V(*a), V(*b), fov, roll, V(*look), ease, dof))
R = red; B = blue
def M(t): return (red(t) + blue(t)) / 2
def fixed(x, y, z=0.): return lambda t: W(x, y, z)
def at_time(f, k): return lambda t: f(k)
def lag(f, n=6, span=.32):
    return lambda t: sum(f(t - span * k / (n - 1)) for k in range(n)) / n
def high_low(t0, t1, a, b):
    return lambda t: a + (b - a) * smooth(t0, t1, t)
# the whole world from above the cloud sea, a dive through it, then down to the two of them
shot(0.00, .80, fixed(0, 0), (-70, 74, 150), (-30, 52, 96), (56, 52), (.06, -.02), (0, 14, -40))
shot(.80, 1.40, fixed(0, 1), (-9, 52, 46), (-3, 13, 24), (60, 66), (-.28, .1), ease='in')
shot(1.40, 2.05, fixed(0, 2.2), (-1, 4.5, 22), (0, -1.5, 8.5), (64, 54), (.1, 0))
shot(2.05, 2.60, fixed(0, 2.2), (2.6, .5, 9.5), (.5, .05, 6.4), (36, 30), (.14, .02), ease='in', dof=.9)
shot(2.60, 2.90, fixed(0, 2.8), (-.3, -1.4, 9), (-1, 1.0, 17), (48, 62), (-.16, .08))
shot(2.90, 3.45, fixed(-2.0, 3.0), (-2, 1.5, 20), (-5, 2.5, 17), (56, 50), (.1, -.04))
# gatling: wind-up, travelling fists, every hit on the face, the finisher
shot(3.45, 4.22, R, (4.6, .3, 4.0), (2.3, -.1, 2.1), (36, 29), (.04, .2), ease='in', dof=1.)
shot(4.22, 4.42, B, (-9, .7, 4.5), (-5, .4, 3.4), (44, 36), (.08, .02))
shot(4.42, 4.95, B, (-2.6, .3, 4.3), (-2.2, .2, 3.9), (40, 37), (-.14, -.1), (-.3, 0, 0))
shot(4.95, 5.45, M, (-1, 2.2, 14), (1, 1.6, 12.5), (48, 46), (.06, .12))
shot(5.45, 5.80, B, (1.4, -.7, 3.8), (.8, -.6, 3.3), (44, 40), (.22, .28), (-.5, .2, 0))
shot(5.80, 6.02, R, (-2.8, .5, 2.4), (-2.4, .4, 2.1), (48, 44), (-.2, -.26), (3, 0, 0))
# launched through the clouds, met above them, driven back down into the lake
shot(6.02, 6.14, B, (-2.6, -.2, 3.4), (-2.0, -.3, 2.6), (40, 34), (.2, .3))
shot(6.14, 6.44, lag(B, 4, .10), (-5, -5.5, 10), (-4, -4.0, 11), (58, 52), (-.2, .05), (0, 1.2, 0))
shot(6.44, 6.64, fixed(5.6, 16.6), (1.5, 2.2, 11), (-.5, 1.2, 9), (46, 40), (.18, .08))
shot(6.64, 6.86, lag(B, 3, .06), (-1.5, 5.5, 7.5), (-3, 3.5, 9), (56, 62), (.2, -.2))
shot(6.86, 7.22, fixed(9.2, 2.2, -.6), (-8, .2, 9), (-6.5, 1.8, 12), (48, 56), (-.18, -.02))
# clones: seal close-up, the swarm, rammed from every side
shot(7.22, 7.64, B, (-4.4, -.3, 4.1), (-2.0, -.1, 1.9), (36, 28), (.02, .18), ease='in', dof=1.)
shot(7.64, 8.40, fixed(-4, 3.6), (-1, 2, 19), (-5, 3, 15), (50, 44), (-.1, .02))
shot(8.40, 8.92, lag(R, 8, .5), (.5, 1.2, 12), (3.6, .4, 10), (46, 42), (.14, .2))
shot(8.92, 9.40, lag(R, 8, .45), (-7, -2.6, 8), (-5.4, -3.0, 7), (50, 44), (-.22, -.14))
shot(9.40, 9.78, lag(R, 7, .3), (3, 1.0, 12), (2, 1.2, 13), (52, 58), (.2, .34))
# bankai and senbonzakura
shot(9.78, 10.36, R, (1.9, -.5, 4.6), (.7, -.5, 2.6), (35, 27), (-.02, -.12), (.3, -.25, 0), ease='in', dof=1.)
shot(10.36, 10.95, R, (7, -2.0, 7), (10, -1.8, 10), (48, 60), (.05, -.05), (0, 1.6, 0))
shot(10.95, 11.34, at_time(lambda t: clone_pos(0, t), 11.12), (2.1, .3, 6.2), (1.3, .2, 5.0), (38, 33), (.12, .2))
shot(11.34, 11.77, at_time(lambda t: clone_pos(1, t), 11.56), (-3.6, -1.0, 5.0), (-2.6, -.8, 4.3), (40, 34), (-.2, -.12))
shot(11.77, 12.20, at_time(lambda t: clone_pos(2, t), 11.98), (.6, 1.8, 5.6), (0, 1.0, 4.6), (42, 35), (.22, .1))
shot(12.20, 13.10, fixed(-9, 2.8), (9, 3.5, 11), (-6, 2.6, 13), (50, 46), (-.08, .1))
shot(13.10, 13.47, B, (-6.5, .4, 4.5), (-3.6, .2, 3.6), (44, 38), (.1, .04), (-.6, 0, 0))
shot(13.47, 14.02, lag(B, 6, .28), (-4.0, -3.0, 8), (-6.5, -2.0, 11), (50, 56), (-.24, -.08))
# time stops; the guardian's barrage
shot(14.02, 14.40, lag(B, 4, .14), (-4.4, -.5, 4.6), (-2.6, -.6, 2.9), (40, 32), (-.04, -.18), (.3, .2, 0), ease='in', dof=1.)
shot(14.40, 14.77, R, (-2.2, -1.9, 6.4), (-1.6, -2.0, 5.4), (62, 57), (.16, .1), (7.0, 4.4, 0))
shot(14.77, 15.55, fixed(0, 4.2), (-3, -.5, 21), (3, 2.0, 18), (50, 46), (0, -.14))
shot(15.55, 16.00, R, (2.8, .2, 3.0), (2.2, .15, 2.2), (34, 29), (.1, .06), ease='in', dof=1.)
shot(16.00, 16.60, R, (-7, -.8, 8), (-4, -1.4, 8.5), (54, 50), (-.14, -.06), (4.0, 1.8, 0))
# the road roller, timed in film seconds
def film_shot(T0, T1, anchor, a, b, **kw): shot(story(T0), story(T1), anchor, a, b, **kw)
film_shot(16.60, 17.15, fixed(-4.2, 17.0, -1.2), (-7.5, 1.0, 17), (-5.0, .2, 14), fov=(46, 42), roll=(-.14, -.06))
film_shot(17.15, 17.60, fixed(-4.8, 3.4, .0), (4.5, -1.6, 13), (3.6, -1.9, 11.5), fov=(62, 68), roll=(.1, .2), look=(0, 2.0, 0))
film_shot(17.60, 17.96, fixed(-4.4, .2, -.4), (-3.6, 5.4, 14), (-2.8, 4.6, 12), fov=(52, 46), roll=(-.1, -.04))
film_shot(17.96, 18.48, fixed(-5.3, -.2, 1.0), (1.6, 3.9, 6.6), (1.0, 3.3, 5.4), fov=(46, 40), roll=(.12, .08), look=(0, .1, .5))
film_shot(18.48, 19.02, fixed(-4.2, 1.5, -.6), (-6.0, 2.6, 12.5), (-4.4, 2.2, 11), fov=(52, 48), roll=(-.14, -.08), look=(0, .5, 0))
film_shot(19.02, 19.40, B, (-3.2, .5, 5.4), (-2.6, .3, 4.6), fov=(44, 40), roll=(.2, .12), look=(.1, -.25, 0))
film_shot(19.40, 19.74, fixed(-5.6, -.3, .9), (-1.4, 5.0, 5.6), (-1.0, 4.2, 4.8), fov=(48, 44), roll=(-.2, -.26))
film_shot(19.74, 20.16, fixed(-4.2, 1.6, -.4), (6.0, 2.6, 11), (8.5, 4.4, 17), fov=(50, 54), roll=(.08, -.04), look=(0, .4, 0))
shot(17.96, 18.08, R, (2.4, -.2, 3.2), (1.8, -.3, 2.6), (40, 34), (-.2, -.3))
shot(18.08, 18.40, lag(R, 4, .10), (5, -8, 11), (4, -8.5, 12), (60, 54), (.18, -.05), (0, 1.2, 0))
shot(18.40, 18.60, fixed(-10.2, 17.4), (-1.5, 2.0, 10), (.5, 1.0, 8.5), (46, 40), (-.18, -.08))
shot(18.60, 18.86, lag(R, 3, .06), (2.5, 5.5, 8), (4, 3.0, 9.5), (56, 62), (-.2, .2))
shot(18.86, 19.16, fixed(-12.4, 2.2, .4), (8, .3, 9), (6.5, 1.8, 12), (48, 56), (.18, .02))
shot(19.16, 20.30, B, (-6.6, -.6, 1.6), (-8.2, -1.0, 2.2), (40, 52), (-.1, .06), (0, 1.0, 0))
shot(20.30, 21.55, B, (-3, -3.2, 9), (3, -2.6, 11), (54, 50), (.14, -.04), (-.3, 1.8, 0))
shot(21.55, 22.20, B, (-7.5, 2.2, 3), (-6, 2.6, 4), (50, 46), (.2, .1), (-1.5, .5, 0))
shot(22.20, 22.75, lambda t: combat.disc(t), (6.5, 1, 6), (5, .6, 5), (48, 44), (-.18, -.3), (-1, 0, 0))
shot(22.75, 23.45, R, (4.2, -.2, 4.3), (2.0, -.3, 2.0), (38, 28), (.02, .2), ease='in', dof=1.)
shot(23.45, 24.08, R, (-4.4, 1.2, 4.6), (-3.6, .9, 4.0), (48, 44), (-.08, -.14), (2.6, 0, 0))
shot(24.08, 24.55, lambda t: combat.disc(t), (-3, .6, 8), (-1.8, .4, 7), (44, 40), (.2, .3), (-1, 0, 0))
shot(24.55, 24.94, lambda t: combat.disc(t), (-4.6, -1.8, 4.6), (-3.6, -1.4, 4), (46, 40), (-.26, -.16), (-1, 0, 0))
shot(24.94, 25.31, M, (0, 2, 19), (0, 1.5, 16), (50, 46), (0, .08))
# starburst: a new angle every second blow
# Starburst: two sweeping angles while the cuts pour in, then the sixteenth
film_shot(26.92, 27.44, lag(M, 4, .2), (-1.8, .3, 8.4), (.6, .1, 6.8), fov=(46, 42), roll=(.16, -.06))
film_shot(27.44, 27.90, lag(M, 4, .2), (2.4, -2.4, 8.4), (-.4, -2.0, 7.4), fov=(52, 46), roll=(-.14, -.26))
film_shot(27.90, 28.36, B, (-3.0, .4, 6.4), (-4.0, 1.0, 8.6), fov=(46, 56), roll=(.2, .08))
# smashed through three mountains
film_shot(28.36, 29.44, B, (-3.4, .6, 14.0), (-1.4, .2, 12.5), fov=(58, 62), roll=(-.12, .08), look=(1.8, .2, 0))
film_shot(29.44, 29.86, fixed(50.5, 14.6, -2.0), (10.5, -.6, 8.0), (8.0, .2, 6.8), fov=(58, 50), roll=(.18, .06), look=(-3.0, .2, 0))
shot(story(29.86), 30.45, at_time(B, 30.6), (-8.4, 5.6, 8.6), (-6.0, 4.2, 6.2), (40, 34), (-.16, -.08))
shot(30.45, 31.60, B, (-6.4, -.8, 6.4), (-5.0, -.4, 5.6), (46, 42), (.1, -.06), (-1, 0, 0))
shot(31.60, 32.50, B, (-6.0, .2, 4.4), (-2.9, 0, 2.2), (42, 30), (0, .18), (-1.1, 0, .2), ease='in', dof=.8)
shot(32.50, 32.82, R, (3.0, .2, 2.8), (2.4, .2, 2.2), (34, 29), (-.14, -.2))
shot(32.82, 33.40, fixed(36, 10.0, 0), (-5, 4.0, 24), (-9, 1.5, 20), fov=(56, 52), roll=(-.12, .06))       # it tears the mountains apart
shot(33.40, 33.66, lag(R, 3, .05), (-6.0, 2.0, 3.6), (-4.4, 1.3, 2.8), fov=(54, 66), roll=(.1, .24), look=(6.0, 1.0, 0))  # red charges
shot(33.66, 34.07, fixed(0, 3.6), (-1, -1.6, 15), (0, -.8, 10.5), fov=(54, 42), roll=(-.08, .06))
shot(34.07, 34.55, lambda t: cutpoint(15, t), (-1.6, -.5, 5.8), (-1.2, -.4, 5), (44, 40), (.22, .14))
shot(34.55, 35.22, fixed(1, 3.6), (-3, 1, 13), (3, .6, 12), (46, 44), (-.16, .1))
shot(35.22, 35.98, fixed(1, 4), (4, 20, 30), (-2, 34, 52), (50, 58), (.1, -.02))
# afterwards: cold, quiet, a slow rise
DIP = ground.height(W0[0] - .6, .3, 37., W0)
shot(35.98, 37.50, fixed(-.6, 1.0 + DIP), (-4, 2.0, 6.5), (-2.4, 2.1, 7.6), (36, 38), (.08, .02), dof=.7)
shot(37.50, 40.01, fixed(-1.9, 1.5 + DIP, .8), (.2, 1.5, 8.4), (.4, 2.9, 10.4), (40, 40), ease='in')
def camera(t):
    eye, *rest_ = camera_(t)
    floor = ground.height(eye[0], eye[2], t, W0) + .9
    if eye[1] < floor: eye = V(eye[0], floor, eye[2])
    return (eye, *rest_)
def camera_(t):
    s = next((s for s in SHOTS if s[0] <= t < s[1]), SHOTS[-1])
    t0, t1, anchor, a, b, fov, roll, look, ease, _ = s
    u = min(max((t - t0) / (t1 - t0), 0), 1)
    e = u ** 1.9 if ease == 'in' else 1 - (1 - u) ** 2.4                  # creep then rush, or snap then drift
    base = anchor(holds(t))
    eye = base + a * (1 - e) + b * e; at = base + look
    lens = fov[0] * (1 - e) + fov[1] * e; bank = roll[0] * (1 - e) + roll[1] * e
    for h in HITS:                                       # camera is thrown by every blow
        d = film(t) - film(h['t'])
        if 0 <= d < .4:
            L = h['level']; w = exp(-d * (13 - 2 * L)) * (0, .55, 1.1, 2.0)[L]
            jitter = V(sin(d * 97 + L), cos(d * 113), 0) * .014 * w * np.linalg.norm(eye - at)
            at = at + jitter; lens -= 3.4 * w * exp(-d * 8); bank += .035 * sin(d * 88) * w
    T = film(t); thud = min(pulse(T, 20), 1.2)
    if thud:
        at = at + V(sin(T * 140), cos(T * 171), 0) * .009 * thud * np.linalg.norm(eye - at); lens -= 1.6 * thud
    eye = eye.copy(); eye[1] = max(eye[1], .35)
    return eye, at, lens, bank

_stage = combat.stage
def stage(t):
    NOW_[0] = story(film40.NOW)
    if t < 35.98:
        g, eye, at, lens, bank, focus, ap = _stage(t)
    else:
        g, focus, ap = aftermath(t), 1., 1.
    now = story(film40.NOW); NOW_[0] = now
    burst(g, t); extras(g, t)
    eye, at, lens, bank = camera(now)
    s = next((s for s in SHOTS if s[0] <= now < s[1]), SHOTS[-1])
    film40.LOOK.clear(); film40.LOOK.update(atmosphere(now), dof=s[9])
    return g, eye, at, lens, bank, focus, ap
combat.stage = stage
combat.CUTS = [(s[0],) for s in SHOTS]

# ------------------------------------------------------------------ film hooks
film40.HOLDS = [(h['t'] + .034, .03 if 29.2 < h['t'] < 30.1 else HOLD[h['level']]) for h in HITS if h['level'] > 1 and not STOPPED[0] < h['t'] < STOPPED[1] and h['t'] not in CUTS3[1:] and h['t'] != 2.05]
film40.WARP = warp
film40.MOUNTAINS = MOUNTAINS + LOW
film40.FILM = film
film40.BLASTS = [((*W(*p), k), r) for p, k, r in zip(PEAKS, PIERCE, (8.0, 8.0, 8.5))]
def passing(x):
    """When Hollow Purple reaches a given distance from the centre."""
    for k in np.arange(32.82, 34.07, 1 / 120):
        if combat.void_center(float(k))[0] - W0[0] <= x: return float(k)
    return 34.07
PASS = [passing(x) for x in (40.5, 29.5, 22.0)]
film40.BLASTS += [((*combat.void_center(k), film(k)), 9.0) for k in PASS]                  # the last one is the island's edge
film40.IMPACTS = [(film(h['t']), h['ink']) for h in HITS if h['ink']] + [(FINAL, GOLDINK)]
film40.SHOCKS = ([(film(h['t']), (0, .012, .026, .055)[h['level']]) for h in HITS if h['level'] > 1] + [(14.77, .06), (FLOOR_T, .06)]
                 + [(k, .014) for k in MUDA[::2]] + [(FINAL, .05), (28.22, .045)] + [(k, .035) for k in PIERCE])
film40.RUSH = [(film(h['t']), (0, .012, .034, .075)[h['level']]) for h in HITS] + [(k, .014) for k in MUDA] + [(FINAL, .07)]

# ------------------------------------------------------------------ sound
SR = 48000
def soundtrack(out='mix.wav'):
    rng = np.random.default_rng(5)
    bus = np.zeros((SR * 40, 2))
    def put(at, x, pan=0.):
        i = int(film(at) * SR); n = min(len(bus) - i, len(x))
        pan = max(-1., min(1., pan))
        if n > 0 and i >= 0: bus[i:i + n] += x[:n, None] * np.array([sqrt(.5 - .5 * pan), sqrt(.5 + .5 * pan)])
    def tm(d): return np.arange(int(SR * d)) / SR
    def tone(t, hz): return np.sin(2 * pi * np.cumsum(hz + 0 * t) / SR)
    def noise(t, lo, hi):
        a = np.fft.rfft(rng.normal(size=len(t))); f = np.fft.rfftfreq(len(t), 1 / SR)
        a *= np.minimum(1, (f / lo) ** 2) / (1 + (f / hi) ** 4); x = np.fft.irfft(a, n=len(t)); return x / max(x.std(), 1e-6)
    def thump(at, v, pan, deep=42):
        t = tm(.9)
        x = tone(t, deep + 150 * np.exp(-t * 30)) * np.exp(-6.5 * t) * .75 + noise(t, 100, 900) * np.exp(-24 * t) * .28 + noise(t, 1800, 9000) * np.exp(-85 * t) * .3
        put(at, np.tanh(x * 2.0) * v * .7, pan)
    def clang(at, v, pan, hz):
        t = tm(.9)
        x = sum(tone(t, hz * f) * g * np.exp(-d * t) for f, g, d in ((1, .5, 7), (1.47, .4, 9), (2.09, .3, 11), (2.93, .25, 14), (4.21, .2, 20)))
        put(at, (x * (1 - np.exp(-t * 900)) + noise(t, 3000, 11000) * np.exp(-60 * t) * .35) * v * .55, pan)
    def whoosh(at, d, v, pan, hi=2600):
        t = tm(d); u = t / d
        put(at, (noise(t, 300, hi) * .2 + tone(t, 90 + 260 * u * u) * .08) * np.sin(pi * u ** 1.6) ** 2 * v, pan)
    def rubble_(at, v, pan):
        for i in range(34):
            t = tm(.09); d = rng.uniform(0, .8) ** 1.5
            put(at + d, noise(t, 120, rng.uniform(600, 2600)) * np.exp(-55 * t) * v * .2 * (1 - d), pan + rng.uniform(-.3, .3))
    def rumble(at, d, v):
        t = tm(d); put(at, (noise(t, 30, 140) * .3 + tone(t, 36) * .4) * np.exp(-2.6 * t / d * 1.4) * (1 - np.exp(-t * 60)) * v)
    if not CROSS: CROSS.extend(crossings())
    st = story                                                                        # the road roller
    whoosh(st(16.56), .3, .9, .2, 6000); rumble(st(GRAB), .6, .6)
    whoosh(st(DIVE), .45, 1.9, -.2, 2400); rumble(st(DIVE), .4, .9)
    clang(st(SMASH), .8, 0, 96); thump(st(SMASH), 1.0, 0, 34)
    thump(st(FLOOR_T), 1.35, 0, 26); clang(st(FLOOR_T), .8, .3, 233); rumble(st(FLOOR_T), .9, 1.2); rubble_(st(FLOOR_T), .5, .8)
    q = tm(.3); put(st(FLOOR_T + .03), tone(q, 520 * np.exp(-q * 6) + 70) * np.exp(-9 * q) * .3, 0)        # squelch
    for j, k in enumerate(MUDA): clang(st(k), .3, .4 * (-1) ** j, 170 + 19 * (j % 7)); thump(st(k), .6, .3 * (-1) ** j, 58)
    thump(st(FINAL), 1.45, 0, 28); clang(st(FINAL), .9, 0, 130); rumble(st(FINAL), .7, 1.1)
    thump(st(LAUNCH), 1.3, 0, 30); rumble(st(LAUNCH), 1.2, 1.3)
    for j in range(7): clang(st(LAUNCH + .04 + .09 * j), .28 * (1 - j / 8), .6 * sin(j * 2.4), 520 + 190 * j)
    cuts = CUTS_AT[4:]                                                                # Starburst and what follows
    for n, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
        k = (a + b) / 2
        whoosh(st(k - .05), .07, .9, .4 * (-1) ** n, 9000); clang(st(k), .22, .5 * (-1) ** n, 2100 + 170 * (n % 5))
    thump(st(28.22), 1.4, 0, 30); clang(st(28.22), 1.0, 0, 760); whoosh(st(28.3), .35, 1.8, .2, 7000)
    for k in PIERCE: thump(st(k), 1.2, .2, 26); rumble(st(k), .8, 1.1); rubble_(st(k + .03), 1.0, .2)
    for k in PASS: rumble(k, .6, 1.2); rubble_(k + .03, .9, .5); thump(k, .9, .3, 30)
    whoosh(33.3, .75, 1.9, -.3, 6000); thump(33.36, 1.0, -.3, 38); thump(33.7, .7, -.2, 46)
    for x, z, R, d, k in ground.CRATERS[:-1]:
        rumble(k, .7, .8); rubble_(k + .06, .5, .5)
    rumble(35.23, 1.6, 1.4); rubble_(35.4, 1.0, .8)
    for n, h in enumerate(HITS):
        t, L, kind = h['t'], h['level'], h['kind']
        pan = float(.5 * sin(n * 2.3)); v = (0, .5, .8, 1.1)[L]
        if kind == 'punch':
            whoosh(t - .13, .15, .7, pan); thump(t, v * 1.05, pan, 55)
        elif kind == 'body':
            whoosh(t - .16, .18, .8, pan); thump(t, v, pan, 70)
            q = tm(.16); put(t, tone(q, 520 * np.exp(-q * 9) + 90) * np.exp(-22 * q) * v * .35, pan)     # jelly smack
        elif kind == 'sword':
            whoosh(t - .17, .19, 1.3, pan, 7000); clang(t, v, pan, 1250 + 140 * (n % 5)); thump(t, v * .6, pan)
        elif kind == 'slice':
            q = tm(.2); put(t - .05, noise(q, 2500, 12000) * np.sin(pi * q / .2) ** 3 * v * .34, pan)         # blade through gel
            clang(t, v * .45, pan, 2300 + 210 * (n % 6))
            p = tm(.4); put(t + .11, noise(p, 180, 2200) * np.exp(-13 * p) * v * .2, pan)                     # smoke pop
            thump(t + .11, v * .4, pan, 90)
        elif kind == 'boom':
            whoosh(t - .4, .42, 1.2, 0, 5000); thump(t, 1.5, 0, 30); thump(t + .06, .8, .4, 30); rumble(t, 1.4, 1.1); rubble_(t + .1, .9, 0)
        elif kind == 'rock':
            thump(t, 1.3, pan, 34); rumble(t, .9, .9); rubble_(t + .02, 1.3, pan)
        if L == 3 and t > .5:                             # a short swell into every big blow
            q = tm(.3); put(t - .3, noise(q, 800, 7000) * (q / .3) ** 3 * .12, 0)
    q = tm(.53); put(2.07, (tone(q, 1900 + 700 * q) * .05 + tone(q, 52) * .18) * (.4 + q) * .8, 0)          # ringing tension
    for k in (2.16, 2.40): thump(k, .42, 0, 36)
    whoosh(0.0, 1.9, 1.5, 0, 3200); rumble(0.0, 1.9, .5); whoosh(.55, .7, 1.1, 0, 7000)      # the dive
    for a, b, who in FLIGHTS[:-1]:
        whoosh(a + .03, max(b - a - .06, .2), 1.25, -.3 if who == 0 else .3, 5200)
    for k, x, z in CROSS:
        if k < 35: whoosh(k - .08, .34, 1.3, 0, 8000); thump(k, .5, 0, 48)
    for j, k in enumerate((36.75, 36.93, 37.08, 37.22)): clang(k, .08, .25 * (-1) ** j, 1400 + 260 * j)
    q = tm(.14); put(38.47, tone(q, 420 + 900 * q / .14) * np.sin(pi * q / .14) * .16, 0)     # landing chirp
    q = tm(.2); put(38.75, tone(q, 900 + 500 * np.sin(pi * q / .2)) * np.sin(pi * q / .2) * .09, 0)
    for a, b, who, col in CHARGES:
        d = b - a; q = tm(d); u = q / d
        put(a, (noise(q, 500, 5200) * .09 + tone(q, 90 + 520 * u ** 2.2) * .13) * u ** 2.4 * np.clip((d - q) * 30, 0, 1), -.3 if who == 0 else .3)
        for k in np.arange(a, b - .2, .36): thump(float(k), .34 + .3 * float((k - a) / d), 0, 34)
    whoosh(14.1, .65, 1.3, .4, 1200); rumble(14.12, .9, 1.0); rubble_(14.2, .6, .4)
    for at, d, v in ((2.68, .5, 1.0), (3.42, .8, 1.0), (8.0, .5, .9), (9.45, .4, 1.1), (10.45, .9, 1.0), (18.05, .45, 1.4),
                     (21.85, 1.2, 1.3), (25.03, .3, 1.3), (29.3, .6, 1.3), (32.9, 1.1, 1.4), (33.55, .52, 1.3)):
        whoosh(at, d, v, 0, 4200)
    for j in range(24):                                   # clones appearing
        q = tm(.22); put(7.66 + .012 * j, noise(q, 250, 2600) * np.exp(-20 * q) * .09, float(sin(j)))
    for j in range(16): clang(10.44 + j * .05, .12, .5 * (-1) ** j, 700 + 90 * j)     # blades rising
    clang(14.77, .8, 0, 390); rumble(14.77, 1.6, .7)
    for j in range(5): clang(15.0 + .45 * j, .2, .3 * (-1) ** j, 3100)                 # clock
    for a, d, hz, v in ((19.4, 2.5, 190, .3), (22.2, 2.6, 260, .3), (30.1, 2.4, 110, .35), (32.45, 1.6, 72, .6), (34.2, 1.0, 95, .6)):
        t = tm(d); u = t / d
        put(a, (tone(t, hz * (1 + .5 * u)) * .5 + tone(t, hz * 2.02 * (1 + .5 * u)) * .25 + noise(t, 200, 3000) * .12) * np.sin(pi * u) ** .7 * (.75 + .25 * np.sin(2 * pi * 17 * t)) * v)
    def load(name, ch):
        with wave.open(str(ROOT / name)) as f:
            return np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, ch) / 32768.0
    score = load('score.wav', 2)[:len(bus)].copy()
    src = load('shouts.wav', 1)[:, 0]; voice = np.zeros_like(src)
    n = int(16.55 * SR); voice[:n] = src[:n]; voice[n - 4800:n] *= np.linspace(1, 0, 4800)
    for a, b, at in ((19.85, 22.20, film(19.85)), (29.22, 33.62, 29.22)):   # later calls, placed on the picture
        i, j, k = int(a * SR), int(b * SR), int(at * SR); voice[k:k + j - i] = src[i:j]
    tail = score[int(2.6 * SR):int(6.4 * SR)] * np.clip(np.arange(int(3.8 * SR)) / SR, 0, 1)[:, None] * .6
    score[int(36.2 * SR):] = tail                          # quiet music under the aftermath
    for t, hz, p in ((36.3, 587, -.3), (37.1, 784, .3), (38.3, 880, -.1), (38.75, 1175, .2), (39.2, 988, 0)):
        clang(t, .09, p, hz)
    call = load('starburst.wav', 1)[:, 0]; a = int(film(22.30) * SR)      # the Starburst call has its own clip
    voice[a:a + len(call)] = call
    if (ROOT / 'roller.wav').exists():                     # road-roller line and the barrage of shouts
        line = load('roller.wav', 1)[:, 0]; a = int(15.75 * SR); n = min(len(line), len(voice) - a)
        voice[a - 4800:a] *= np.linspace(1, 0, 4800); voice[a:int(20.25 * SR)] = 0       # nothing else talks over it
        voice[a:a + n] = line[:n]
    bus *= .115 / max(bus.std(), 1e-4); score *= .10 / max(score.std(), 1e-4)
    env = np.sqrt(np.convolve(voice ** 2, np.ones(4800) / 4800, 'same'))
    duck = 1 - .45 * np.clip(env * 10, 0, 1)
    x = np.arange(len(bus)) / SR
    hush = 1 - .8 * np.clip((x - 2.07) / .04, 0, 1) * np.clip((2.60 - x) / .02, 0, 1) - .9 * np.clip((x - 14.77) / .05, 0, 1) * np.clip((16.55 - x) / .05, 0, 1) - .85 * np.clip((x - 33.85) / .08, 0, 1) * np.clip((34.06 - x) / .01, 0, 1)
    mix = .62 * np.tanh((bus * (duck * .5 + .5)[:, None] + score * (duck * hush)[:, None] + voice[:, None] * 1.15) * 1.15)
    mix *= (np.clip((40 - x) * 2, 0, 1) * np.clip(x * 54, 0, 1))[:, None]
    with wave.open(str(ROOT / out), 'wb') as f:
        f.setparams((2, 2, SR, len(mix), 'NONE', 'NONE')); f.writeframes((mix * 32767).astype('<i2').tobytes())

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--still', type=float, nargs='+'); ap.add_argument('--range', type=float, nargs=2)
    ap.add_argument('--out', default='fight.mp4'); ap.add_argument('--audio', action='store_true')
    o = ap.parse_args()
    if o.audio:
        soundtrack(); sys.exit()
    app = film40.Theatre()
    if o.still:
        (ROOT / 'qa').mkdir(exist_ok=True)
        for t in o.still: app.frame40(t).save(ROOT / 'qa' / ('t%05d.png' % round(t * 100)))
    else:
        a, b = o.range or (0, 40)
        enc = subprocess.Popen([shutil.which('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % SIZE, '-r', str(FPS),
                                '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', o.out], stdin=subprocess.PIPE)
        for i in range(round(a * FPS), round(b * FPS)):
            enc.stdin.write(app.frame40(i / FPS).tobytes())
            if i % 30 == 0: print(i, flush=True)
        enc.stdin.close(); assert enc.wait() == 0
