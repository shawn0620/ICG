"""The fight: choreography, camera, hit reactions and sound, all driven by one table of hits.

python fight.py --still 1.8 11.2        PNG stills in qa/
python fight.py --range 0 10 --out a.mp4
python fight.py --audio                 write mix.wav
"""
import functools
import os, sys, wave, argparse, subprocess, shutil
from math import sin, cos, pi, exp, atan2, sqrt
import numpy as np
import film40
import rockbreak
import pyro
import ground, combat, world
from film40 import ROOT, FPS, SIZE, W0
import slime
from slime import V, jelly, Rig, fit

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
Z = 50 / 30                    # seconds added in the middle: the pillar close-up, and the two shots of her at full length
OPEN = 31 / 30                 # seconds the film starts into the timeline: the opening is one quick swoop
INSERT = Z - .65               # the pillar close-up
FLY = 1.387 / 1.30             # film seconds per story second while the blade flies
HIT = 22.10                    # story time the blade goes through the pillar
HIT_F = 24.683 + (HIT - 21.45) * FLY
D = .55 + Z                    # seconds everything from the Starburst on is pushed back by
CUTS_AT = tuple(round(c + D, 2) for c in (26.26, 26.38, 26.50, 26.62, 26.92, 27.04, 27.15, 27.26, 27.36, 27.46, 27.55, 27.64, 27.73, 27.82, 28.22))
FILM_KEYS = (0., 16.60, 18.35, 20.96, 24.683, HIT_F, HIT_F + INSERT, 26.07 + INSERT, 26.15 + D, *CUTS_AT[:4], 26.718 + D, 26.858 + D, *CUTS_AT[4:], 30.10 + D, 32.14 + Z, 37.22 + Z, 37.221 + Z, 40. + Z)
STORY_KEYS = (0., 16.60, 17.30, 17.96, 21.45, HIT, HIT + .09, 22.75, 23.95, *combat.STRIKES[:4], 24.974, combat.CORE_BURST, *combat.STRIKES[4:15], 30.10, 30.94, 36.02, 37.22, 40.)
# the picture runs at its own speed from start to end: screen time is film time
def unscreen(o): return float(o) + OPEN        # the picture starts this far into the timeline
def screen(T): return float(T)
def story(T): return float(np.interp(T, FILM_KEYS, STORY_KEYS))
def film(s): return float(np.interp(s, STORY_KEYS, FILM_KEYS))
# all in film seconds
GRAB, DIVE, SMASH, FLOOR_T, LAUNCH = 17.20, 17.20, 18.35, 18.48, 20.96
LEAP, GONE = 16.00, 16.74          # they shoot up out of sight, and are next seen at GRAB, coming down
MUDA = [18.78 + .08 * j for j in range(23)]
FINAL = 20.76
HITS = []
def H(t, level, who, kind, ink=None, at=None):
    HITS.append(dict(t=t, level=level, who=who, kind=kind, ink=ink, at=at))
RED, BLUEINK, VIOLET, GOLDINK, PINKINK = (1., .08, .16), (.1, .75, 1.), (.72, .2, 1.), (1., .72, .12), (1., .35, .66)
H(2.05, 2, 2, 'body'); H(2.60, 3, 2, 'boom', (1., 1., 1.))
FIST = [4.30 + .13 * j for j in range(12)]
for j, k in enumerate(FIST): H(k, 2 if j % 4 == 3 else 1, 1, 'punch')
H(6.02, 3, 1, 'punch', RED); H(6.86, 3, 1, 'rock')
RAM = [8.46 + .115 * i for i in range(8)]
for k in RAM: H(k, 1, 0, 'body')
H(9.40, 3, 0, 'body', BLUEINK)
H(10.42, 2, None, 'sword')
CUTS3 = [11.12, 11.56, 11.98]
DEATH = CUTS3 + [12.22 + .055 * j for j in range(21)]
for j, k in enumerate(DEATH): H(k, 2 if j < 3 else 1, None, 'slice', PINKINK if j == 0 else None, at='clone%d' % j)
H(13.47, 3, 1, 'slice', PINKINK)
PIN_T = story(SMASH)
H(PIN_T, 3, 0, 'body', GOLDINK); H(17.97, 3, 0, 'boom', GOLDINK); H(18.40, 3, 0, 'punch', GOLDINK)   # the guardian punches her across the map
STRIKES = combat.STRIKES
for j, k in enumerate(STRIKES[:4]): H(k, 2, None, 'sword', None, at='cut%d' % j)
H(24.94, 2, 2, 'sword', BLUEINK, at='disc')                 # the last stroke cleaves the core
H(combat.CORE_BURST, 2, 2, 'boom', None, at='disc')      # and only then does it go off
for j, k in enumerate(STRIKES[4:15], 4): H(k, 3 if j == 14 else 2, 1, 'sword', RED if j in (4, 14) else None, at='cut%d' % j)
PIERCE = tuple(round(k + D, 2) for k in (28.62, 28.98, 29.34))                 # blue bursts through three mountains (film s)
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
    (3.8, -10.4, 1.3, .4), (4.3, -9.6, 1.6, 0), (6.1, -9.4, 1.7, 0), (6.3, -9.2, 1.9, 0), (6.55, -6.6, 5.0, 0), (6.9, -5.6, 3.4, 0), (7.3, -5.6, 2.6, 0), (8.4, -6.4, 2.2, 0),
    (9.38, -6.4, 2.2, 0), (9.75, -10.4, 1.3, .5), (10.3, -10.4, 2.6, .2), (11.4, -10.0, 2.4, .2), (13.0, -8.6, 2.4, .3),
    (14.0, -6.4, 2.5, .25), (14.77, -5.3, 2.51, .24), (17.96, -5.3, 2.51, .24), (18.14, -6.4, 5.6, .2), (18.40, -7.6, 6.6, .2), (18.75, -12.0, 6.6, 0), (19.2, -12.6, 6.7, -1.3), (19.7, -13.0, 6.2, 1.0), (20.3, -13.2, 6.5, -1.3), (20.9, -13.0, 6.2, .8), (21.35, -13.4, 4.6, .5), (21.9, -13.8, 1.8, .3), (22.4, -13.8, 1.6, .3),
    (23.56, -14.0, 1.8, .3), (24.08, -13.4, 2.5, .28), (24.87, -12.7, 2.7, .13), (25.05, -13.6, 2.8, .2),
    (25.31, -3.0, 2.4, .3), (25.67, -2.2, 3.4, .5), (26.03, -1.4, 5.0, -.2), (26.43, -.6, 6.2, .3),
    (27.13, .9, 8.4, .35), (27.46, 1.8, 10.0, .1), (27.79, 2.7, 11.6, -.2), (28.15, 3.6, 13.2, -.4), (28.53, 4.5, 14.8, -.3),
    (28.88, 5.3, 16.2, 0), (29.27, 6.2, 17.4, .3), (29.75, 3.1, 11.0, 1.2), (30.3, -5, 2.2, 1), (30.85, -9.1, .7, .8),
    (32.45, -12.9, .65, 0), (33.12, -12.6, .65, 0), (33.45, -11.4, 2.1, 0), (33.62, -8.8, 2.1, 0), (33.85, -5.6, 3.1, 0), (34.07, -2.81, 3.55, 0), (34.25, -2.81, 3.55, 0),
    (34.93, -1.02, 3.68, .18), (35.31, -.7, 3.75, .28), (36.0, -3.0, .62, 1.2), (40, -2.9, .62, 1.2)])
_blue = path([
    (0, 30, 6, -1), (1.3, 17, 4.4, -.7), (1.7, 8, 2.5, .1), (2.05, 1.08, 2.2, 0), (2.33, 1.02, 2.2, 0), (2.60, 1.08, 2.2, 0), (2.84, 6.0, 6.0, -.2), (3.20, 6.8, .7, -.6), (3.45, 6.0, 2.0, -.5),
    (3.8, 4.6, 1.3, -.2), (4.3, 4.2, 1.8, 0), (6.02, 4.2, 1.8, 0), (6.22, 8.2, 2.8, -.2), (6.45, 10.8, 3.2, -.4), (6.66, 10.2, 2.2, -.5),
    (6.86, 9.2, .55, -.6), (7.02, 9.4, 3.6, -.4), (7.30, 8.0, 3.2, -.2), (7.65, 7.2, 4.4, 0), (9.0, 7.2, 4.2, 0), (10.2, 8.6, 3.6, 0), (13.42, 6.8, 3.0, .3), (13.47, 6.8, 3.0, .3),
    (13.68, 10.4, 8.6, .5), (13.86, 11.4, 9.2, .6), (14.10, 11.0, 2.2, .9), (14.3, 10.6, 3.4, 1.0), (14.77, 9.91, 2.53, 1.26), (15.64, 9.27, 3.26, 1.5), (16.41, 5.21, 1.16, 2.14),
    (17.89, 3.11, 3.68, 1.63), (18.14, -.2, 7.4, 1.4), (18.40, .8, 6.8, 1.0), (18.75, .2, 6.6, .6), (19.2, -2.0, 6.4, .5), (19.8, -2.4, 6.2, -.8), (20.4, -2.2, 6.6, -.6), (21.0, 1.6, 7.4, -.2), (21.37, 9.0, 7.8, -.2),
    (22.2, 10.4, 7.2, .15), (23.2, 8.4, 2.4, .5), (24.87, 6.6, 2.2, .8), (25.05, 3.2, 2.2, .4), (25.31, -.4, 2.4, .3),
    (25.67, .4, 3.4, .5), (26.03, 1.2, 5.0, -.2), (26.43, 2.0, 6.2, .3), (27.13, 3.5, 8.4, .35), (27.46, 4.4, 10.0, .1),
    (27.79, 5.3, 11.6, -.2), (28.15, 6.2, 13.2, -.4), (28.53, 7.1, 14.8, -.3), (28.88, 7.9, 16.2, 0), (29.27, 8.8, 17.4, .3),
    (29.55, 12.6, 9.0, -1.6), (29.92, 16.0, .6, -3.0), (30.2, 16.4, 3.2, -3.2), (30.75, 15.2, 5.8, .3), (31.37, 14.5, 6.5, 1), (32.51, 14.2, 5.6, .66),
    (33.56, 15.9, 4.5, .36), (34.94, 12.4, 3.4, 1), (35.3, 13, 3.2, 1), (36.0, 1.6, .62, 1.0), (40, 1.5, .62, 1.0)])
def kick(t, k, d, size, settle=9.):
    """A blow throws the body along d at once; it then swings back."""
    a = t - k
    return d * size * (1 - exp(-a * 30)) * exp(-a * settle) if a > 0 else d * 0
SPIKE, SPIKER = 9.40, 8                  # the last blow, and the clone that dives in to deliver it
@functools.lru_cache(maxsize=None)          # it looks through the camera, which in turn follows red
def ram_push(i):
    """Where the i-th ram sends red: always straight away from the clone that hits her."""
    d = -ram_dir(i)
    q = V(d[0] * 2.4, 1.05 + d[1] * 1.2, d[2] * 1.4)
    view = unit(_red(RAM[i]) - camera(RAM[i])[0])       # keep the blow across the screen, so the clone never covers it
    return q - view * (.85 * float(np.dot(q, view)))
def juggle(t):
    """Red knocked about in the air by the clones: she moves only because one has just struck her."""
    q = V(0, 0, 0)
    for i, k in enumerate(RAM):
        if t > k: q = q + ram_push(i) * (1 - exp(-(t - k) * 17))
    return q
def lake_bed(): return V(-10.0, .5, .5) + W0
def spike_side():
    return -unit(lake_bed() - (_red(SPIKE) + juggle(SPIKE)))
def red(t):
    p = _red(t).copy()
    if 8.4 < t < 9.40: p += juggle(t)
    elif 9.40 <= t < 9.75:                               # smashed out of the air into the lake
        u = smooth(9.40, 9.60, t)
        top = _red(9.40) + juggle(9.40); floor = lake_bed()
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
    elif 6.02 <= t < 6.5: p += V(6.0, .3, 0) * (1 - smooth(6.02, 6.5, t))
    if 25.2 < t < 29.6:
        for j, k in enumerate(STRIKES[4:15], 4): p = p + kick(t, k, swing_dir(j), 1.7, 7)
    return p
# ---- the island: whoever is down in a crater stands lower ----
def grounded(p, t):
    if p[1] > 3.3: return p
    dip = min(0., ground.height(p[0], p[2], t, W0))
    return p + UP * (dip + min(.35, -dip)) * (1 - smooth(1.6, 3.3, p[1])) if dip < 0 else p

# ---- time stop: the road roller ----
ROLL_X, ROLL_Z, TILT = -3.55, .35, .16                  # the drum bears down on the middle of her, face out in front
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
def fall_height(T):
    u = min(max((T - GRAB) / (SMASH - GRAB), 0.), 1.)
    return 3.4 + 31. * (1 - u ** 1.5)
def lift(T):
    """Height gained since the take-off."""
    return 46. * min(max((T - LEAP) / (GONE - LEAP), 0.), 1.) ** 2.1 - .55 * window(T, LEAP - .12, LEAP - .02, LEAP, LEAP + .08)
PRESS = .72                  # where the drum rests: on top of the flattened one, not inside her
def roller_frame(T):
    """Position and rotation of the road roller."""
    tilt = TILT * smooth(DIVE, SMASH, T)
    if T < SMASH: bottom = fall_height(T)
    elif T < FLOOR_T: bottom = 3.4 + (PIN_FLOOR + PRESS - 3.4) * smooth(SMASH, FLOOR_T, T)
    else:
        n = landed(T)
        bottom = PIN_FLOOR + PRESS - .007 * n - .12 * pulse(T) + (.0 if n else .35 * exp(-(T - FLOOR_T) * 12) * abs(sin((T - FLOOR_T) * 22)))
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
def guardian_shout(t):
    """Mouth wide for the cry over the first punch and on every beat of the barrage."""
    T = film(t)
    return max([window(T, 21.0, 21.12, 21.55, 21.75)] + [1 - (T - k) / .09 for k in MUDA if 0 <= T - k < .09])
combat.SHOUT[0] = guardian_shout
def guardian_at(T):
    lift = .5 * sin(pi * min(max((T - MUDA[-1]) / (FINAL - MUDA[-1]), 0), 1))
    return on_roller(T, .35, 4.3, -4.3) + UP * lift     # well behind the rider, never through her
_red_path, _blue_path = red, blue
def red(t):
    p = grounded(_red_path(t), t)
    T = film(t)
    pan = V(W0[0] + PIN_X, PIN_FLOOR + .9 * flatness(min(T, LAUNCH - .01)) + .05, PIN_Z)
    if SMASH <= T < LAUNCH:
        u = smooth(SMASH, FLOOR_T, T); p = p * (1 - u) + pan * u
    elif t >= 35.9: p = p - UP * .12 * smooth(35.9, 36.3, t)
    elif LAUNCH <= T and t < 18.14:
        u = smooth(17.96, 18.14, t); p = pan * (1 - u) + p * u
    return p
def blue(t):
    p = grounded(_blue_path(t), t)
    T = film(t)
    if GRAB <= T < LAUNCH: p = rider(T)
    elif LEAP - .12 <= T < GRAB:
        join = smooth(LEAP - .12, LEAP + .3, T)
        p = p * (1 - join) + (V(red(14.77)[0] + 7.0, 4.7, -.6) + V(-4.3, -1.4, 3.3)) * join + UP * lift(T)
        if T >= GONE: p = V(p[0], 500., p[2])
    elif t >= 35.9: p = p - UP * .14 * smooth(35.9, 36.3, t)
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
    keys = (28.22 + D, 28.30 + D, *PIERCE, 29.50 + D, 29.80 + D)
    pts = [FLY0[0], FLY0[0] + V(1.0, .1, 0), *[W(*p) for p in PEAKS], W(51.5, 14.7, -1.9), FAR]
    return V(*[np.interp(T, keys, [p[i] for p in pts]) for i in range(3)]) + UP * .16 * sin(3 * T) * smooth(29.6, 30.0, T)
_near_blue = blue
def blue(t):
    T = film(t)
    if T < 28.22 + D or t >= 35.9: return _near_blue(t)
    if t < 35.22: return flight(T)
    u = smooth(35.22, 35.9, t)                          # blown back to the island by the last explosion
    return flight(T) * (1 - u) + _near_blue(t) * u
combat.blue = blue
_hands2 = combat.hands
def hands(t, p, who, side, d):
    if who == 1 and 30.11 <= t < 32.75:                   # one hand under each orb, then both together
        held = V(-.3, -.38, 1.14 * side)                  # at its sides, below the eyes: never across the face
        joined = V(-.8, -.46, .46 + .42 * side)
        return p + combat.blend(held, joined, smooth(31.67, 32.44, t))
    return _hands2(t, p, who, side, d)
combat.hands = hands
_hands3 = combat.hands
def hands(t, p, who, side, d):
    if who == 1 and 21.45 < t < 22.4:                    # its paws make the same push as ever; only the blade goes elsewhere
        flying, combat.disc = combat.disc, _disc_path
        try: pushed = _hands3(t, p, who, side, d)
        finally: combat.disc = flying
        # once the blade has left them the paws follow through and come home: held up after nothing they hang over
        # her head like two drops of water
        return pushed + (d - pushed) * smooth(RELEASE + .02, RELEASE + .2, t)
    return _hands3(t, p, who, side, d)
combat.hands = hands
# The one blow the guardian throws itself: the fist cocks high above its shoulder, comes down along
# an arc that stays in frame, and is on its target when the picture freezes.
PUNCH_SWING, PUNCH_LAND = 18.262, 18.405
PUNCH_COCK = V(-.3, 2.6, 1.6)
def swung(t):
    return min(max((t - PUNCH_SWING) / (PUNCH_LAND - PUNCH_SWING), 0.), 1.) ** 1.15
def swing_path(u, hit):
    a, b = hit + PUNCH_COCK, hit + V(1.85, .35, .4)
    c = (a + b) / 2 + V(1.9, .9, 1.1)
    return a * (1 - u) ** 2 + c * 2 * u * (1 - u) + b * u * u
def punch_pose(t, wrist):
    """Where the elbow goes and which way the knuckles face while the finishing punch is loaded and thrown."""
    hit = red(PUNCH); u = swung(t)
    ahead = swing_path(min(u + .06, 1.), hit) - swing_path(max(u - .06, 0.), hit)
    aim = unit(unit(hit - wrist) * (1 - u) * .8 + unit(ahead) * (.2 + u * .8)) if u < 1 else unit(hit - wrist)
    size = 1.02 + .20 * smooth(0., 1., u)
    # the arm trails back and away from the lens, so nothing of its own ever covers the fist
    shoulder = sentinel(t) + V(1.3, 1.1, -.2)
    elbow = wrist + unit(shoulder - wrist) * (2.3 + .25 * size) + V(0, .5, -.9)     # the arm comes from the body
    aim = unit(unit(wrist - elbow) * (.6 - .4 * u) + aim * (.4 + .4 * u))
    look = unit(slime.VIEW[0] - wrist)
    return elbow, unit(aim * .62 + look * .78)                # the striking face stays in view
def throw(t, elbow, wrist, along):
    """Eases the guardian's own arm into the punch and back out, so it never changes shape."""
    if not 18.19 <= t < 18.68: return None
    w = smooth(18.19, 18.24, t) * (1 - smooth(18.52, 18.68, t))
    far, aim = punch_pose(t, wrist)
    elbow = elbow * (1 - w) + far * w
    along = combat.fit(unit(wrist - elbow))
    aim = unit(unit(wrist - elbow) * (1 - w) + aim * w)
    look = unit(slime.VIEW[0] - wrist)
    front = along[:, 2] * (1 - w) + look * w
    front = unit(front - aim * float(np.dot(front, aim)))
    hand = np.column_stack([np.cross(aim, front), aim, front])
    return elbow, wrist - aim * .3 * w, along, hand           # pulled in a little: the knuckles sink in, not through
combat.throw = throw
def guardian_punch(g, t):
    """The great fist itself, the light it gathers as it loads and the golden crescent it leaves behind."""
    if not 18.19 <= t < 18.68: return
    hit = red(PUNCH); wrist = guardian_hold(t)[1][1]
    u = swung(t)
    size = 1.02 + .20 * smooth(0., 1., u)
    knuckle = wrist + punch_pose(t, wrist)[1] * 1.7
    blow = t - PUNCH_LAND
    if 0 <= blow < .09:                                       # the moment it lands
        pop = 1 - blow / .09; spot = hit + unit(wrist - hit) * .95
        spot = spot + unit(slime.VIEW[0] - spot) * 1.1
        g.spark(spot, 2.4 + 34 * blow, "fff6d0", 1.2 * pop, 1, .4)
        g.spark(spot, 1.7 + 24 * blow, "ffb238", pop, 1, .4 + pi / 4)
        for n in range(22):
            d = unit(V(cos(n * 2.4), sin(n * 2.4), .35 * sin(n * 1.7)))
            g.launch(spot, d * (10 + n % 6), blow, .05 + .03 * ((n * .37) % 1), "ffe9a0", 2.2 * pop, 5)
    charge = window(t, 18.20, 18.26, PUNCH_SWING, PUNCH_SWING + .05)
    if charge > 0:
        look = unit(slime.VIEW[0] - knuckle)
        g.spark(knuckle + look * .6, 1.1 * charge, "fff2b8", .7 * charge, 1, t * 9)     # power building in the knuckles
        g.spark(wrist - look * 2.2, 4.2 * charge, "ffcf4a", .55 * charge, 1, t * 7)   # a halo behind it
        for j in range(14):                                       # light drawn into the loaded fist
            a = j * 2.39996; k = (t * 9 + j * .37) % 1
            out = unit(V(cos(a), sin(a), .3 * sin(a * 3)))
            g.launch(knuckle + out * (3.0 * (1 - k) + .8), -out * 7, 0., .06, "ffe27a", 1.6 * charge * k, 5)
    trail = window(t, PUNCH_SWING, PUNCH_SWING + .02, 18.42, 18.52)
    if u > 0 and trail > 0:
        pts = np.array([swing_path(k, hit) for k in np.linspace(max(0., u - .75), u, 18)])
        side = np.cross(slime.VIEW[0] - pts, np.gradient(pts, axis=0))
        side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-9)
        wide = np.linspace(.04, .8, len(pts)) * size * 2.0
        pts = pts + unit(slime.VIEW[0] - wrist) * .5
        g.ribbon(pts, side, wide, "ff5a1e", .8 * trail, 600.0)
        for k, off in enumerate((-.8, -.2, .45, .95)):
            g.ribbon(pts + side * wide[:, None] * off, side, wide * (.20, .34, .26, .16)[k], "fff2c0", trail, 601.0 + k)
# The pounding is a hammering: the guardian's fists go up and come down on the machine in turn,
# slow off the top, fastest where it lands, then bouncing back off the steel.
FIST_DOWN = {-1: V(-3.6, 3.55, -1.0), 1: V(3.5, 3.4, -.8)}        # resting on the hood's edge and the engine's tail
FIST_UP = {-1: V(-4.3, 6.1, -1.9), 1: V(4.5, 6.3, -1.45)}
def struck(j):
    """Which side lands blow number j."""
    return -1 if (j + 1) % 2 == 0 else 1
def stroke(T, side, down, up):
    """Where one hand is, in the roller's frame."""
    n = landed(T); u = max([0.] + [(T - k) / .08 for k in MUDA if 0 <= T - k < .08])
    if T >= MUDA[-1] + .08:                                  # both up high, then down together
        w = smooth(MUDA[-1] + .08, FINAL - .06, T) * (1 - min(max((T - (FINAL - .06)) / .06, 0.), 1.) ** 2)
        return down * (1 - w) + (up + V(0, .9, 0)) * w
    if (n % 2 == 0) == (side < 0):                           # just landed: bouncing back up
        e = 1 - (1 - u) ** 2
        return down * (1 - e) + up * e
    e = u ** 2.2 if n else 0.                                # on its way down
    return up * (1 - e) + down * e + V(0, 0, .55) * sin(pi * e)
def guardian_hold(t):
    """Rotation and wrist positions of the guardian while it carries and pounds the roller."""
    T = film(t)
    if 17.96 <= t < 19.2:
        p, hit = sentinel(t), red(PUNCH)
        ready = smooth(17.98, 18.20, t)
        fist = (p + V(-2.2, -1.2, 2.0)) * (1 - ready) + (hit + PUNCH_COCK) * ready
        if t > PUNCH_SWING: fist = swing_path(swung(t), hit) + V(-.7, 0, 0) * smooth(18.405, 18.52, t)
        return combat.Y(-pi / 2 + .25) @ combat.X(.14), {1: fist, -1: p + V(-.4, -1.2, -2.6)}
    if not GRAB <= T < LAUNCH: return None
    rot = combat.Y(.05) @ combat.X(.32 + .06 * pulse(T))
    if T < SMASH: return rot, {-1: on_roller(T, -1.9, 2.75, -3.0), 1: on_roller(T, 2.9, 3.05, -2.75)}   # gauntlets on the steel, not in it
    fists = {side: on_roller(T, *stroke(T, side, FIST_DOWN[side], FIST_UP[side])) for side in (-1, 1)}
    return rot, fists
combat.holder = guardian_hold
def hammer_grip(aim):
    """A hammering fist: thumb up, so the row of knuckles stands upright however the arm swings."""
    aim = unit(aim)
    front = unit(np.cross(UP, aim))
    if float(np.dot(front, slime.VIEW[0])) < 0: front = -front          # the back of the hand toward the lens side
    flank = np.cross(aim, front)
    return np.column_stack([flank, aim, front])
def knuckle_roll(t, d):
    T = film(t)
    return hammer_grip(d) if SMASH <= T < LAUNCH else None
combat.fist_roll = knuckle_roll
_hands = combat.hands
def hands(t, p, who, side, d):
    T = film(t)
    if who == 1 and LEAP - .12 <= T < GRAB: return d            # arms stay by the body as she flies off
    if who == 1 and GRAB <= T < LAUNCH:
        if T < SMASH: return on_roller(T, -1.35 + side * .75, 2.55, .75)
        n = landed(T); u = max([0.] + [(T - k) / .08 for k in MUDA if 0 <= T - k < .08])
        hitting = (n % 2 == 0) == (side < 0)
        lift = u if hitting else 1 - u
        return on_roller(T, -1.35 + side * .85, 2.6 + 1.25 * lift, 1.0)
    return _hands(t, p, who, side, d)
combat.hands = hands
def cutpoint(j, t):
    if j < 4: return combat.vane_root(t, j)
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
PISTOL_SIDE = 1
def actor(g, t, who, p, yaw, tilt, roll, mood, size=1.0, squash=1.0, axis=SIDE, hands=True):
    start = {n: len(v) for n, v in g.parts.items()}
    frame = Rig(g, p, combat.Y(yaw) @ combat.Z(roll) @ combat.X(tilt))
    g.__dict__.setdefault('frames', {})[who] = frame     # the rubber arms attach to the skin of this body
    reach = None
    if hands:
        reach = {}
        for s in (-1, 1):
            rest = frame.world(V(s * .97, -.18, .54))
            d = combat.hands(t, p, who, s, rest)
            g.__dict__.setdefault('paws', {})[who, s] = d
            reach[s] = [d, smooth(0, .45, np.linalg.norm(d - rest)), 1.]
        if who == 0:                                  # both paws are the fists while the rubber arms are out
            for s in (-1, 1): reach[s][2] = 1 - window(t, 3.66, 3.76, *((6.40, 6.52) if s == PISTOL_SIDE else (5.76, 5.88)))
    jelly(g, t, who, p, yaw, tilt, roll, 1 + .04 * sin(t * 7 + who * 2), size, mood, (0, 0, 1, 0), reach=reach)
    deform(g, start, p, squash, axis)

TUMBLES = ((2.62, 3.45, 2, 2), (6.04, 6.44, 1, 2), (6.58, 6.86, 1, 1), (6.88, 7.14, 1, 1), (8.46, 9.38, 0, 3), (9.42, 9.75, 0, 1),
           (13.5, 14.3, 1, 2), (18.0, 18.40, 0, 2), (18.44, 19.5, 0, 3), (29.3, 29.92, 1, 2))
FLIGHTS = ((2.60, 3.30, 2), (6.02, 6.44, 1), (6.56, 7.10, 1), (8.46, 9.75, 0), (13.47, 14.15, 1),
           (17.97, 18.40, 0), (18.42, 21.4, 0), (29.27, 30.10, 1), (35.22, 35.9, 2))
def hurting(i, t):
    if any(who in (i, 2) and a <= t < b for a, b, who in FLIGHTS): return True
    if i == 0 and SMASH <= film(t) < LAUNCH: return True
    return any(h['who'] in (i, 2) and 0 <= t - h['t'] < (0, .14, .3, .45)[h['level']] for h in HITS)
EYE = (33.12, 33.66)
def meet(g, t, spans):
    """The first clash: they flatten as they strike, so bring the two faces together; bodies that narrow and stay
    where they were would never touch."""
    blend = smooth(2.02, 2.05, t) * (1 - smooth(2.60, 2.68, t))
    if blend <= 0: return
    mine, ends = [], []
    for i in (0, 1):
        before, after = spans[i]; own = []; lo, hi = 1e9, -1e9
        for name, parts in g.parts.items():
            for n in range(before.get(name, 0), after.get(name, 0)):
                own.append((parts, n))
                q = parts[n]
                if int(q[-1]) != 40 + i: continue                       # the body itself
                mesh = slime.geometry(name); mesh = mesh[0] if isinstance(mesh, tuple) else mesh
                mesh = np.asarray(mesh, 'f8'); mesh = mesh.reshape(-1, mesh.shape[-1])[:, :3]
                a = np.asarray(q, 'f8'); p = mesh @ a[:9].reshape(3, 3) + a[9:12]
                band = p[np.abs(p[:, 1] - a[10]) < .45, 0]
                if len(band): lo, hi = min(lo, band.min()), max(hi, band.max())
        mine.append(own); ends.append((lo, hi))
    gap = ends[1][0] - ends[0][1]                                       # red on the left, blue on the right
    if abs(gap) > 3: return
    for i, own in enumerate(mine):
        move = (1 - 2 * i) * (gap + .08) * .5 * blend
        for parts, n in own:
            q = list(parts[n]); q[9] += move; parts[n] = tuple(q)
        frame = g.__dict__.get('frames', {}).get(i)
        if frame is not None: frame.p = frame.p + V(move, 0, 0)
def cast(g, t):
    spans = {}
    for i, move in enumerate((red, blue)):
        h = STOPPED[0] if i == 0 and STOPPED[0] < t < STOPPED[1] else t
        if i == 0 and film(t) >= SMASH: h = t
        p = move(t if i == 0 else h); vel = (move(h + .02) - move(h - .02)) / .04; other = (red, blue)[1 - i](h)
        if np.linalg.norm(vel) > 60: vel = vel * 60 / np.linalg.norm(vel)
        s = 1 - 2 * i
        yaw = s * (.82 + .1 * sin(3 * h))
        if i == 0: yaw += (1.45 - yaw) * window(h, 3.3, 3.7, 6.3, 6.7)        # square up to punch: a paw on each side of the face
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
        daze = window(h, 7.08, 7.14, 7.2, 7.3) * i + window(h, 29.92, 30.0, 30.1, 30.3) * i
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
        if i == 0 and GONE - .1 <= T < SMASH:               # frozen, searching the sky, then seeing what is coming
            mood, yaw, tilt = (0., 0., .95, 0.), .35, -.55 * smooth(GONE - .1, GONE + .25, T)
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
            axis = unit(vel); k = 1 + min((speed - 14) / 110, .12 if h > 35.2 else .24)    # any longer and the flat body reads as a disc
        seeing = i == 0 and EYE[0] <= h < EYE[1]
        if seeing:                                          # she watches it come
            axis, yaw, tilt, lean, spin, k = UP, .82, 0., 0., 0., 1.
        mark = {name: len(v) for name, v in g.parts.items()}
        g.pressed = pinned                                  # her crown flame is squashed out under the drum
        spans[i] = [mark, mark]
        actor(g, h, i, p, yaw, tilt, spin + lean, mood, 1.0, k, axis)
        hurt = hurting(i, t if i == 0 else h)
        if hurt:
            mood = (1., 1., .9, -1.); power = 0.
            # redraw with the hurt face
            for name, parts in g.parts.items(): del parts[mark.get(name, 0):]
            actor(g, h, i, p, yaw, tilt, spin + lean, mood, 1.0, k, axis)
        spans[i] = [mark, {name: len(v) for name, v in g.parts.items()}]
        g.mood[i][:] = mood
        g.gaze[i][:] = (0., 0., 1. - .45 * power, .85 * power)
        if i == 0 and GONE - .1 <= film(t) < SMASH: g.gaze[i][:] = (0., 1.1, 1.15, 0.)
        if rest and i < 2: g.gaze[i][:] = (.0, .55 * window(h, 37.8, 38.0, 38.5, 38.8), 1.05, 0.)
        if i == 0:
            g.seen = 0.
            if seeing:
                u = (h - EYE[0]) / (EYE[1] - EYE[0])
                g.seen = .2 + .8 * u ** 1.15
                g.mood[i][:] = (0., .22, .9, 0.)
                g.gaze[i][:] = (0., .02, 1.0 - .38 * smooth(0, .55, u), 0.)     # pupils shrink
                power = 0.
        if power > 0:                                         # the glint as the eyes light
            for side in (-1, 1):
                q = p + V(sin(yaw), 0, cos(yaw)) * 1.02 + V(cos(yaw), 0, -sin(yaw)) * side * .33 + UP * .05
                g.spark(q, .42 * power, 'ffd9a0' if i == 0 else 'b8f4ff', .55 * power, 1)
        if speed > 7 and h < 35.9 and not seeing: combat.speed(g, h, move, p, vel, i)
        if daze > .1:
            for j in range(5):
                a = t * 6 + j * 1.26
                g.spark(p + V(cos(a) * .8, 1.25, sin(a) * .45), .12, 'ffe27a', 1.5 * daze, 1)
    meet(g, t, spans)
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
    if j < 8:                                            # the rammers: each rushes in along the line red is then sent
        k = RAM[j]; away = -unit(ram_push(j))
        w = window(t, k - .3, k - .17, k + .05, k + .3)
        if w > 0:
            u = min(max((t - (k - .17)) / .17, 0.), 1.)
            reach = 1.45 + 3.6 * (1 - u ** 1.8) + 1.8 * smooth(k + .01, k + .2, t)
            q = q * (1 - w) + (red(k - .001) + away * reach) * w
    elif j == SPIKER:                                    # down from above, and it rides her for a moment
        w = window(t, SPIKE - .42, SPIKE - .24, SPIKE + .12, SPIKE + .45)
        if w > 0:
            u = min(max((t - (SPIKE - .24)) / .24, 0.), 1.)
            base = red(SPIKE - .001) if t < SPIKE else red(t)
            q = q * (1 - w) + (base + spike_side() * (1.55 + 6.0 * (1 - u ** 1.7))) * w
    return grounded(q, t) if t > born + .7 else q
def striking(j, t):
    """(contact time, side it comes from) while clone j is one that is hitting red, else None."""
    if j < 8 and RAM[j] - .2 <= t < RAM[j] + .1: return RAM[j], -unit(ram_push(j))
    if j == SPIKER and SPIKE - .3 <= t < SPIKE + .16: return SPIKE, spike_side()
    return None
def clone_strike(g, t, j, p, k, away):
    """The rush that leads into a clone's blow and the burst where it lands."""
    if t < k + .03:
        for n in range(1, 11):
            q = clone_pos(j, t - n * .011)
            if np.linalg.norm(q - p) > .05:
                g.spark(q, (.66 if j == SPIKER else .5) * (1 - n / 12), '8fe6ff', .42 * (1 - n / 11), 6)
    f = t - k
    if 0 <= f < .11:
        pop = (1 - f / .11) ** 1.4; big = 1.8 if j == SPIKER else 1.0
        hit = red(k - .001) + away * .95
        hit = hit + unit(slime.VIEW[0] - hit) * .9
        g.spark(hit, (1.0 + 4.0 * f) * big, 'f4fbff', 1.2 * pop, 1, j * .9)
        g.spark(hit, (.7 + 3.0 * f) * big, '9fe4ff', pop, 1, j * .9 + pi / 4)
        for n in range(14):
            d = unit(V(cos(n * 2.4), sin(n * 2.4), .4 * sin(n * 1.7)))
            g.launch(hit, d * (7 + n % 5) * big, f, .05 + .03 * ((n * .37) % 1), 'd8f4ff', 2.0 * pop, 5)
_CROWD, CROWD_HZ, CROWD_EASE = {}, 30, 6
def crowd(t):
    """Where every clone stands at t once they have shouldered each other (and blue) apart. The push is worked
    out on a fixed time grid and blended over the neighbouring samples, so it eases in and nobody jumps."""
    n = int(np.floor(t * CROWD_HZ))
    total, push = 0., np.zeros((24, 3))
    for i in range(n - CROWD_EASE + 1, n + CROWD_EASE + 1):
        w = max(1. - abs(t * CROWD_HZ - i) / CROWD_EASE, 0.)
        push += shoulder(i) * w; total += w
    push /= total
    return {k: np.array(clone_pos(k, t), 'f8') + push[k] * free_to_move(k, t) for k in range(24)}
def free_to_move(k, t):
    """1 for a clone that may be shoved aside, 0 while it is landing its blow."""
    hit = RAM[k] if k < 8 else SPIKE if k == SPIKER else None
    return 1. if hit is None else 1. - window(t, hit - .3, hit - .14, hit + .08, hit + .22)
def shoulder(i):
    """How far each clone is pushed at grid sample i."""
    t = i / CROWD_HZ
    if i not in _CROWD:
        here = [k for k in range(24) if 7.66 + .012 * k <= t < DEATH[k] + .3]
        P = {k: np.array(clone_pos(k, t), 'f8') for k in range(24)}
        out, free = {}, {}
        for k in here:
            born, die = 7.66 + .012 * k, DEATH[k]
            out[k] = smooth(born, born + .3, t)                     # still peeling off her at first
            free[k] = free_to_move(k, t)
            if t > die:                                             # cut down: its room closes up over a moment
                last = int(np.floor(die * CROWD_HZ))
                P[k] = np.array(clone_pos(k, die), 'f8') + shoulder(last)[k]
                free[k] = 0.; out[k] = 1. - smooth(die, die + .3, t)
        fixed = [(np.array(blue(t), 'f8'), 1.6), (np.array(red(t), 'f8'), 1.5)]
        tall = np.array((1., 1.2, 1.))
        def shove(k, v):
            if v[1] < 0: v = v * np.array((1., min(max((P[k][1] - .7) / .6, 0.), 1.), 1.))   # not into the ground
            P[k] = P[k] + v
        def apart(a, b, seed):
            d = (b - a) * tall; dist = float(np.linalg.norm(d))
            return (d / dist if dist > 1e-6 else unit(V(cos(seed * 2.4), 0, sin(seed * 2.4)))), dist
        for _ in range(24):
            for n, a in enumerate(here):
                for c in here[n + 1:]:
                    room = 1.38 * min(out[a], out[c]); give = free[a] + free[c]
                    way, dist = apart(P[a], P[c], c)
                    if dist >= room or give <= 1e-3: continue
                    v = way * (room - dist) * .8 * min(give, 1.)
                    shove(a, -v * (free[a] / give)); shove(c, v * (free[c] / give))
            for a in here:
                for at, room in fixed:
                    way, dist = apart(at, P[a], a); room *= out[a]
                    if dist < room and free[a] > 0: shove(a, way * (room - dist) * free[a])
        push = np.zeros((24, 3))
        for k in here:
            if t <= DEATH[k]: push[k] = P[k] - np.array(clone_pos(k, t), 'f8')
        _CROWD[i] = push
    return _CROWD[i]
def one_clone(g, t, j, p, size, roll, shut=0.):
    old = g.mood[1].copy(), g.gaze[1].copy(), g.ice
    target = red(t); d = target - p
    actor(g, t, 1, p, atan2(d[0], d[2]) * .65, .1, roll, (shut, 0, .9 * (1 - shut), .5), size, hands=False)
    g.mood[1], g.gaze[1], g.ice = old; g.actors.pop()
DUST = ('e4c0a4', 'c29a88')                             # every wall and floor that gets hit is sandstone
SANDSTONE = ('8d5a4a', '70434a', '9e6e5c', '563545', '7d5048')
def smoke(g, p, a, scale=1., tones=('f4efff', 'c6bfe2')):
    if not 0 <= a < .65: return
    a = int(a * 15) / 15                                   # drawn on the beat, as hand-made smoke is
    grow = 1 - exp(-a * 9)
    few = scale <= 1.                                      # a clone's poof is one dense head of cauliflower billows
    if few:
        fade = 1 - smooth(.22, .65, a)
        g.spark(p + UP * a * .9, .62 * scale * (.45 + .55 * grow) * (1 + .5 * a), 'f4efff', fade, 9, 0.)
        for i in range(13):
            d = unit(V(sin(i * 12.9), sin(i * 4.1 + 1) * .8, cos(i * 7.7)))
            g.spark(p + d * (.16 + .86 * grow) * scale * (.8 + .35 * ((i * .37) % 1)) + UP * a * (.7 + .5 * ((i * .71) % 1)),
                    (.24 + .22 * ((i * .618) % 1)) * scale * (1 + .7 * a), tones[0] if i % 3 else 'ded6f4', fade, 9, i * 1.37)
        return
    for i in range(14):
        d = unit(V(sin(i * 12.9), sin(i * 4.1 + 1), cos(i * 7.7)))
        g.spark(p + d * (.2 + 1.0 * grow) * scale * (.4 + (i * .37) % 1) + UP * a * .9, (.34 + .34 * ((i * .71) % 1)) * scale * (1 + .6 * a),
                tones[0 if i % 3 else 1], .95 * (1 - smooth(.18, .65, a)), 9, i * 1.37)
def cut_line(p, origin, lift, seed, when):
    """The cut a stream of blades leaves: along the way they arrive, as the lens sees it. Returns its direction
    and the direction square to it, both lying across the view."""
    u = .96
    q = origin * (1 - u) + p * u + V(sin(seed), 1.0, cos(seed)) * lift * sin(pi * u)
    travel = unit(p - q)
    view = unit(p - camera(when)[0])
    d = travel - view * float(travel @ view)
    if np.linalg.norm(d) < .15: d = np.cross(view, UP)
    d = unit(d)
    return d, unit(np.cross(d, view))
def slash_line(g, p, a, angle, color, length=2.6):
    """The cut of an unseen blade: a curved edge of light, its echo, a glint and flying splinters."""
    if not -.02 <= a < .3: return
    eye = camera(NOW_[0])[0]
    if isinstance(angle, tuple):
        d, out = angle; angle = float(np.arctan2(d[1], d[0]))
    else:
        d = unit(V(cos(angle), sin(angle), .15)); out = unit(V(-sin(angle), cos(angle), 0))
    head = smooth(-.02, .045, a); tail = .82 * smooth(.05, .28, a); fade = 1 - smooth(.12, .3, a)
    slash(g, eye, p - out * .12, d, out, length * 1.12, length * .115, length * .30, color, fade * .92, p[0] * 3.7 + angle, tail, head)
    slash(g, eye, p - out * .42, d, out, length * .84, length * .055, length * .34, 'fff0fa', fade * .8, p[2] * 5.1 + 3, tail * .7, smooth(0., .07, a))
    slash(g, eye, p + out * .34, d, out, length * .6, length * .04, length * .18, color, fade * .7, p[1] * 2.3 + 9, tail * .9, head)
    if a < .09:                                             # the instant of contact
        f = 1 - a / .09
        needle(g, eye, p - d * length * 1.9, p + d * length * 1.9, .07 * f, 'ffffff', f)
        g.spark(p, length * .26, 'ffffff', 1.4 * f, 1)
    for i in range(16):                                     # splinters carried along the stroke
        s = (i * .618) % 1
        q = p + d * length * (2 * s - 1) + out * (length * .26 * (.34 - (2 * s - 1) ** 2) + (i % 5 - 2) * .1) + d * a * (4 + i % 4)
        needle(g, eye, q, q + d * (.25 + .5 * (i % 3)) * fade, .03 * fade, color, fade)
def petal_stream(g, a, b, t, t0, t1, lift, seed):
    """A ribbon of blade petals that flies from a to b and arrives at t1."""
    head = (t - t0) / (t1 - t0)
    if not 0 < head < 1.35: return
    for n in range(46):
        u = head - n * .0085
        if not 0 < u < 1: continue
        q = a * (1 - u) + b * u + V(sin(seed), 1.0, cos(seed)) * lift * sin(pi * u)
        q = q + V(cos(n * 2.4 + 14 * t), sin(n * 2.4 + 14 * t), sin(n)) * (.12 + .011 * n)
        shrink = 1.
        for body in (red(t), blue(t)):               # petals cut at the skin and shatter there, never sinking in
            out = q - body
            gap = float(np.linalg.norm(out))
            if gap < 1.12: q = body + out / max(gap, 1e-6) * (1.12 + .14 * (n % 4) / 3)
            shrink = min(shrink, .45 + .55 * min(max((gap - 1.12) / .6, 0.), 1.))
        g.geom('petal', q, V(.085, .19, .06) * (1 - n / 70) * (.72 + .5 * (n * .618 % 1)) * shrink, ('ff8fc4', 'ffd2e4', 'e8468c', 'ff6fae')[n % 4], 92,
               combat.Z(n + t * 9) @ combat.Y(n * 1.7))
        if n % 3 == 0: g.spark(q, .2, 'ff5ea8', .9, 1)
def halved(g, die, j, p, out, along, a):
    """One half of a sliced clone: the whole body as it stood, shown only on its own side of the cut,
    sliding out along the normal of the cut and tipping away as it goes."""
    cuts = g.__dict__.setdefault('cuts', [])
    if len(cuts) >= 16: return
    start = {m: len(v) for m, v in g.parts.items()}
    one_clone(g, die, j, p, .72, .35 * sin(6 * die + j), 1.)
    q = p + out * (.02 + 2.2 * a) + along * a * 1.2                    # the blades drag both halves on
    ax = unit(np.cross(along, out)); turn = -a * 1.4                   # the side they entered opens first
    K = np.array(((0, -ax[2], ax[1]), (ax[2], 0, -ax[0]), (-ax[1], ax[0], 0)), 'f8')
    tip = np.eye(3) + sin(turn) * K + (1 - cos(turn)) * (K @ K)
    normal = tip @ out
    cuts.append((*normal, float(np.dot(q, normal))))
    mark = len(cuts) * .01
    for name, parts in g.parts.items():
        for i in range(start.get(name, 0), len(parts)):
            b = np.array(parts[i], 'f8'); A = b[:9].reshape(3, 3).T
            b[:9] = (tip @ A).T.ravel(); b[9:12] = q + tip @ (b[9:12] - p)
            parts[i] = (*b[:-1].astype('f4'), float(int(b[-1] + .5)) + mark)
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
            p = crowd(t)[j]
            blow = striking(j, t)
            size = .72 * smooth(born, born + .2, t)
            if blow:                                          # the one that is hitting is the one to look at
                size *= 1. + (.55 if j == SPIKER else .35) * window(t, blow[0] - .2, blow[0] - .1, blow[0] + .03, blow[0] + .1)
                clone_strike(g, t, j, p, *blow)
            elif 8.35 < t < SPIKE + .35:                      # the rest of the crowd makes way for the lens
                eye = camera(t)[0]; ab = red(t) - eye
                u = float(np.dot(p - eye, ab) / np.dot(ab, ab))
                if u < 1.05:
                    off = float(np.linalg.norm(p - eye - ab * max(u, 0.)))
                    size *= 1. - (1. - smooth(1.3, 2.7, off)) * window(t, 8.35, 8.46, SPIKE + .2, SPIKE + .35)
            if size > .03:
                one_clone(g, t, j, p, size, .35 * sin(6 * t + j) if t > 8.3 else (t - born) * 9)
            if t < born + .25: smoke(g, p, t - born, .5)
        else:
            a = t - die; p = crowd(die)[j]
            origin = W(-13.97 + (j * 7 % 32) * .96, 5.2, 5.7 * (-1) ** j)
            d_cut, n = cut_line(p, origin, 1.6, j, die)
            if a < .2:                                    # cut clean in two along the slash
                for s in (-1, 1):
                    halved(g, die, j, p, n * s, d_cut, a)
            smoke(g, p, a - .12, 1.0)
            slash_line(g, p, a, (d_cut, n), 'ff7ab8')
            if a < .5:
                for i in range(24):
                    d = unit(V(sin(i * 9.1), sin(i * 3.3 + j), cos(i * 5.7)))
                    g.launch(p, d * (3 + i % 5), a, .07, 'ff9ccc' if i % 2 else 'bfefff', 1.2, 5)
        if die - .5 < t < die + .2:
            origin = W(-13.97 + (j * 7 % 32) * .96, 5.2, 5.7 * (-1) ** j)
            petal_stream(g, origin, clone_pos(j, die), t, die - (.5 if j < 3 else .32), die, 1.6, j)
    for i, dx in enumerate((-1.3, 0, 1.3)):
        petal_stream(g, W(-8 + 4 * i, 6.5, 6 * (-1) ** i), blue(13.47) + V(0, dx * .3, 0), t, 12.85, 13.47, 2.5, i)
    for i, late, long_ in ((0, 0., 4.0), (2, .04, 3.6)):              # the two outer streams cross on her
        hit_ = blue(13.47)
        line_ = cut_line(hit_, W(-8 + 4 * i, 6.5, 6 * (-1) ** i), 2.5, i, 13.47)
        slash_line(g, hit_, t - 13.47 - late, line_, 'ff7ab8', long_)
combat.siege = siege
def faces_to_keep_clear(t):
    """While the clones crowd round, loose stones in the air must not hang across their faces."""
    T = film(t)
    if SMASH <= T < LAUNCH:                    # nor may one hang in front of the roller and those on it
        return [(red(t), 1.0), (blue(t), 1.3), (on_roller(T, -1.3, 1.6, 0.), 2.8)]
    if not 7.66 <= t < 14.0: return []
    where = crowd(t)
    return [(where[j], .85) for j in range(24) if 7.66 + .012 * j <= t < DEATH[j]] + [(red(t), 1.1), (blue(t), 1.1)]
combat.KEEP_CLEAR = faces_to_keep_clear
def under_the_roller(t):
    """The underside of the flattened one, which the broken rim of the hole must not hide from the lens."""
    T = film(t)
    w = smooth(SMASH, FLOOR_T, T) * (1 - smooth(LAUNCH, LAUNCH + .25, T))
    if w <= 0: return (0., 0., 0., 0.)
    k = flatness(min(T, LAUNCH - .01))
    return (W0[0] + PIN_X, PIN_FLOOR + .11 * k + .05 - .12, PIN_Z, w)
combat.PEEK = under_the_roller

def past_the_rubble(t):
    """Seen over the broken ground: the flattened one, and the blue fighter landing behind the first crater's debris."""
    w = smooth(2.92, 3.04, t) * (1 - smooth(3.38, 3.52, t))
    if w <= 0: return under_the_roller(t)
    p = blue(t)
    return (float(p[0]), float(p[1]) - .55, float(p[2]), w)
combat.SIGHT = past_the_rubble                       # for the loose stone only; no one is pressed flat by it

def blade_in_the_way(o, t):
    """In the three close-ups of clones being cut, no blade may stand between the lens and the cut."""
    if not 10.95 <= t < 12.20: return False
    star = 0 if t < 11.34 else 1 if t < 11.77 else 2
    eye = camera(t)[0]; aim = clone_pos(star, DEATH[star])
    ab = (aim - eye) * V(1, 0, 1); ao = (o - eye) * V(1, 0, 1)
    u = min(max(float(np.dot(ao, ab) / np.dot(ab, ab)), 0.), 1.15)
    return float(np.linalg.norm(ao - ab * u)) < 2.4
combat.HIDE_BLADE[0] = blade_in_the_way
PUNCH = 18.40
def sentinel(t):
    if GRAB <= film(t) < LAUNCH: return guardian_at(film(t))
    if 17.96 <= t < 19.2:                                    # leaps to meet her in the air and swings
        hit = red(PUNCH)
        u = smooth(17.96, 18.30, t); p = guardian_at(LAUNCH - .01) * (1 - u) + (hit + V(5.0, .9, -2.6)) * u
        # an arm's length off: only the fist reaches her; the body follows through once she is gone
        return p + V(-1.2, 0, .4) * smooth(18.43, 18.55, t) + UP * 2.2 * sin(pi * u)
    home = V(red(14.77)[0] + 7.0, 4.7, -.6)
    p = home - UP * 7.5 * (1 - smooth(14.12, 14.76, t)) + UP * .14 * sin(9 * t)
    T = film(t)
    if LEAP - .12 <= T < GRAB: p = V(p[0], 500., p[2]) if T >= GONE else p + UP * lift(T)
    return p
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
def over_water(q, t):
    """Is this point (in the action's own frame) above a lake rather than the island?"""
    i = world.place(t); x, _, z = np.asarray(q) + world.offset(t)
    if ground.edge_radius(x, z, W0 + world.LOCS[i]) < 1.07: return False
    return i > 0 or ((x + 5) / 56) ** 2 + (z / 45) ** 2 < .95
def water_height(t):
    return (0. if world.place(t) == 0 else world.LOW) - world.offset(t)[1]
def reactions(t):
    """What the landscape feels: flashes that light it, scorch left on stone, and pressure on grass and water."""
    lights, scars, press = [], [], []
    off = world.offset(t); now = film(t)
    tint = {'punch': (1.0, .58, .24), 'body': (.45, .80, 1.25), 'sword': (.50, 1.05, 1.25),
            'boom': (1.35, .72, .32), 'rock': (.95, .62, .40), 'slice': (1.25, .38, .72)}
    for h in HITS:
        a = now - film(h['t'])
        if a < 0 or h['kind'] == 'slice' and h['level'] < 3: continue
        L = h['level']
        if a >= 1.6 and not (h['kind'] == 'rock' and L >= 2): continue
        p = where(h, h['t']) + world.offset(h['t']) - off
        if a < .6: lights.append((p, 3.0 + 2.6 * L, np.array(h['ink'] or tint[h['kind']]) * L * .55 * exp(-a * 6.5)))
        if h['kind'] == 'rock' and L >= 2 and world.place(h['t']) == world.place(t): scars.append((p, a))
        if a < 1.6 and p[1] - water_height(t) < 6.5: press.append((p, a, L / 3))
    return lights[-5:], scars[-8:], press[-4:]
def debris_splash(g, t):
    """Rubble thrown off a wall comes down in the lake and throws up water."""
    now = film(t); y0 = water_height(t)
    for n, h in enumerate(HITS):
        a = now - film(h['t'])
        if h['kind'] != 'rock' or h['level'] < 2 or not 0 <= a < 3.2: continue
        p = where(h, h['t']) + world.offset(h['t']) - world.offset(t); drop = p[1] - y0
        if drop < 0: continue
        for i in range(2, 30, 3):
            d = unit(V(-abs(sin(i * 3.7)) if p[0] + world.offset(t)[0] > W0[0] else abs(sin(i * 3.7)), sin(i * 5.1) + .3, cos(i * 2.2)))
            speed = (3 + i % 5) if i < 7 else (4 + i % 9); grav = 7. if i < 7 else 6.
            u = (d[1] * speed + sqrt((d[1] * speed) ** 2 + 4 * grav * drop)) / (2 * grav)
            land = p + d * u * speed; land[1] = y0 + .02
            if not over_water(land, t): continue
            if .55 <= a < u:                                        # still falling after the burst has gone
                g.geom('stone', p + d * a * speed - UP * grav * a * a, V(.16, .11, .14), SANDSTONE[i % 5], 6, combat.Z(i + 5 * a))
            slime.spray(g, land, a - u, .34 + .05 * (i % 4), False, False, i + n, True)
def burst(g, t):
    for n, h in enumerate(HITS):
        a = film(t) - film(h['t'])
        if not 0 <= a < .55 or h['kind'] == 'slice' and h['level'] < 3: continue
        # the core's own cut draws itself, and the star of the stroke before it must be gone when the halves part
        if h['t'] == 24.94 or h['t'] == 24.87 and a > .07: continue
        L = h['level']; p = where(h, h['t'])
        col = {'punch': 'ffc070', 'body': 'bfeaff', 'sword': 'dffcff', 'boom': 'ffd2a0', 'rock': 'd9c4b0', 'slice': 'ff9ccc'}[h['kind']]
        near = smooth(3.0, 10.0, float(np.linalg.norm(camera(NOW_[0])[0] - p)))   # a blow right at the lens must not wash out the frame
        if a < .2:                                        # spikes of the contact star
            for i in range(7 * L):
                ang = i * 2.39996 + n + .5 * sin(i * 7.3)
                d = V(cos(ang), sin(ang), .35 * sin(i * 3.1))
                long_ = .25 + 2.3 * ((i * .618) % 1) ** 2.2                # a few long shards among many short ones
                r0 = (.35 + a * 14 * L ** .5) * (.45 + 1.15 * ((i * .414) % 1))     # no two start on the same circle
                needle(g, camera(NOW_[0])[0], p + d * r0, p + d * (r0 + (.9 + .8 * L) * (1 - a * 5) * long_ * 1.3), .065 * L ** .5 * (1 - a * 5) * (.6 + .8 * ((i * .73) % 1)) * (.35 + .65 * near), 'fff4ec', (1 - a * 5) * (.45 + .55 * near))
        for i in range(16 * L if near > 0 else 0):           # embers thrown off; none when the blow is on the lens
            d = unit(V(sin(i * 8.3 + n), sin(i * 2.9) + .25, cos(i * 6.1 + n)))
            g.launch(p, d * (4 + (i % 7) * 1.4 * L ** .5), a, (.05 + .02 * L) * (.3 + .7 * near), col, 1.25 * near, 5)
        g.spark(p, .7 * L * (1 + 3 * a) * (.25 + .75 * near), col, 1.8 * exp(-a * 14) * (.12 + .88 * near), 1)
        if L >= 2 and a < .4:
            combat.ring(g, p, (.3 + a * 9 * (L - 1)), 'ffffff', combat.Y(.5 + n) @ combat.X(.35))
        if h['kind'] == 'rock' and a < .55:
            for i in range(84):
                tier = 0 if i < 7 else 1 if i < 30 else 2
                d = unit(V(-abs(sin(i * 3.7)) if p[0] > W0[0] else abs(sin(i * 3.7)), sin(i * 5.1) + .3, cos(i * 2.2)))
                speed = (3 + i % 5, 4 + i % 9, 7 + i % 11)[tier]
                at_ = lambda u: p + d * (.25 + .6 * ((i * .414) % 1) + u * speed) - UP * (7, 6, 5)[tier] * u * u    # broken off an area, not one point
                r = (.46, .21, .075)[tier] * (.7 + .6 * ((i * .618) % 1)) * (.12 + .88 * smooth(0., .10, a))        # the flash comes first, then the stone shows
                spin = (3, 7, 12)[tier]
                g.geom('splinter' if i % 3 == 0 else 'stone', at_(a), V(r, r * .62, r * .82), SANDSTONE[i % 5], 6,
                       combat.Z(i + spin * a) @ combat.Y(i - .7 * spin * a))
                if tier == 0:                              # the big pieces drag dust behind them
                    for k in range(1, 4):
                        if a > k * .05: g.spark(at_(a - k * .05), r * (1. + .35 * k), DUST[k % 2], .9 - .18 * k - a, 9, i * 3.1 + k)
            smoke(g, p, a, 2.2, DUST)

def aftermath(t):
    g = combat.newscene(t); g.clock = t
    combat.peaks(g, t); cast(g, t)
    for s in (-1, 1):   # the two swords, driven point first into the floor of the crater
        ground_y = ground.height(W0[0] - .6 + .9 * s, -1.7, t, W0)
        r = combat.Rig(g, W(-.6 + .9 * s, 2.25 + ground_y, -1.7), combat.Z(pi - .2 * s) @ combat.Y(.35 * s))
        combat.longsword(r, s)
        g.spark(W(-.6 + .9 * s - .06 * s, ground_y + .06, -1.7), .5, 'a763ff' if s < 0 else '46eeff', .45, 1)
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
DOMAINS = [(10.40, 13.95, (1.0, .10, .36), .42), (14.77, 17.96, (.85, .62, .20), .30), (21.45, 22.9, (.05, .72, .95), .42),
           (25.31, 29.12, (.18, .30, 1.0), .48), (30.10, 36.0, (.62, .12, 1.0), .6)]
CLOUD = 12.6                                              # middle of the cloud layer
THICK = 6.4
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
    holes = np.zeros((4, 4), 'f4'); alt = CLOUD; thick = THICK
    if t < 2.0:                                            # the sea of clouds under the opening view
        amount = .55 * (1. - smooth(1.3, 1.8, t)); alt = 40.; thick = 9.
        holes[0] = (W0[0] - 8., 45., 85 + 40 * smooth(.2, 1.3, t), 1.)
    else:
        high = max(red(t)[1], blue(t)[1])
        amount = smooth(7.0, 11.0, high)
        live = [c for c in CROSS if -0.02 <= t - c[0] < 2.2 and c[0] < 35.][-4:]
        for i, (k, x, z) in enumerate(live):
            a = max(t - k, 0)
            holes[i] = (x, z, 1.2 + 6.5 * (1 - exp(-a * 5)), min(1, a * 30) * (1 - smooth(1.4, 2.2, a)))
    if 30.0 <= t < 35.22:
        amount = smooth(13.5, 16.5, camera(t)[0][1])
        if t < BLOWN: amount = max(amount, 1 - smooth(RED_ORB + .15, BLOWN, t))     # the deck stays until it is drawn in and blown off
    if 34.93 <= t < 35.98:                                  # the last blast throws the clouds aside, so it is seen from above
        a = t - 34.93; holes[:] = 0
        if t >= 35.22: amount = 1.
        holes[0] = (W0[0] + 1, .5, 3 + 40 * (1 - exp(-a * 2.6)), 1.)
    if LEAP <= film(t) < GONE + .3: amount *= smooth(GONE - .2, GONE + .3, film(t))     # watch them climb into a clear sky
    tint = (1., 1., 1.)
    for a, b, col, _ in DOMAINS:
        k = smooth(a + .05, a + .5, t) if a == BLUE_DOMAIN else float(t >= a + .2)    # the last sky turns, it does not jump
        if k > 0 and t < b: tint = tuple(float(1 + k * (.45 + .55 * c - 1)) for c in col)
    for a, b in ((10.40, 14.05), (25.31, 29.20)):            # inside a domain the vapour stays thin: its colour already veils the air
        amount *= 1. - .5 * smooth(a, a + .3, t) * (1. - smooth(b, b + .3, t))
    return (amount, alt, thick, holes, tint)
# The sea of clouds is what the first orb pulls on: it winds into the orb, opening the chasm from
# the middle outward, and the second orb throws the rest away.
BLUE_DOMAIN, BLUE_ORB, RED_ORB, BLOWN = 30.10, 30.11, 30.94, 31.45
def intake_point(t):
    return combat.void_center(t) + combat.orb_offset(t, -1)
def vortex(t):
    if not BLUE_ORB <= t < BLOWN: return None
    clear = 12.5 * smooth(BLUE_ORB, BLUE_ORB + .34, t) + 15.0 * smooth(BLUE_ORB + .34, RED_ORB - .1, t) + 55 * smooth(RED_ORB, BLOWN, t)
    return intake_point(t), smooth(BLUE_ORB, BLUE_ORB + .2, t), clear, (t - BLUE_ORB) * 2.6
film40.VORTEX = vortex
def cloud_intake(g, t):
    """Shreds of cloud spiralling into the first orb, flung outward when the second appears."""
    if not BLUE_ORB <= t < RED_ORB + .45: return
    c = intake_point(t); flung = max(t - RED_ORB, 0.)
    there = smooth(BLUE_ORB, BLUE_ORB + .18, t) * (1 - smooth(RED_ORB + .08, RED_ORB + .45, t))
    eye = slime.VIEW[0]; reach = float(np.linalg.norm(blue(t) - eye)); line_ = (blue(t) - eye) / reach
    def veils(q):                                                # would this shred hang in front of her face?
        along = float(np.dot(q - eye, line_))
        return along < reach and np.linalg.norm(q - eye - line_ * along) < 2.1 * along / reach
    for j in range(120):
        h = (j * .6180339) % 1
        k = ((min(t, RED_ORB) - BLUE_ORB) * (1.0 + .6 * h) + j * .137) % 1
        r = 1.0 + (6.0 + 4.5 * h) * (1 - k) ** 1.3 + flung * (30 + 14 * h)
        a = j * 2.39996 + 5.0 * k * k + (min(t, RED_ORB) - BLUE_ORB) * 2.2
        q = c + V(cos(a) * r, (h - .55) * 2.6 * (1 - k), sin(a) * r)
        if veils(q): continue
        g.spark(q, .45 + (.7 + .8 * h) * (1 - k), 'f2e4ff' if j % 3 else 'c3b0ff',
                .5 * there * smooth(0, .18, k) * (1 - smooth(.86, 1, k)), 9, a + pi / 2, 2.2)
    for j in range(9):                                           # long shreds show which way everything is going
        a0 = j * 2 * pi / 9 + (min(t, RED_ORB) - BLUE_ORB) * 3.4
        head = ((t - BLUE_ORB) * 1.5 + j * .37) % 1
        for i in range(34):
            k = head - .55 * i / 34
            if k < 0: break
            r = 1.1 + 8.5 * (1 - k) + flung * 34
            q = c + V(cos(a0 + 3.6 * k) * r, (((j * .618) % 1) - .5) * 2.4 * (1 - k), sin(a0 + 3.6 * k) * r)
            if veils(q): continue
            g.spark(q, (.24 + .55 * (1 - k)) * (1 - .6 * i / 34), 'e4d2ff',
                    .34 * there * (1 - i / 34) * smooth(0, .14, k) * (1 - smooth(.86, 1, head)), 9, a0 + i * .9, 1.4)
    if 0 < flung < .42:
        combat.ring(g, c, 1.2 + 30 * flung, 'ffd6e0', combat.X(1.5708))
def punch_through(g, t):
    """Puffs thrown up and a ring where the layer is broken, and streaks behind whoever is flying."""
    there = sky_clouds(t)[0]                              # no torn puffs where there is no cloud layer to tear
    for k, x, z in CROSS if there > .05 else ():
        a = t - k
        if not 0 <= a < .7: continue
        c = V(x, CLOUD, z); grow = 1 - exp(-a * 6)
        for n in range(40):
            ang = n * .157; r = (2.8 + 6.4 * grow) * (.85 + .35 * ((n * .618) % 1))     # a torn ring: the hole in its middle stays clear
            g.spark(c + V(cos(ang) * r, 1.4 * ((n * .37) % 1) * grow - .3, sin(ang) * r), .45 + .85 * ((n * .71) % 1),
                    'ffeede' if n % 3 else 'ffd2c4', .62 * there * (1 - smooth(.15, .7, a)), 9, n * 2.11, 1.45)
        combat.ring(g, c, 1 + 16 * a, 'ffffff', combat.X(1.5708))
        for n in range(24):
            d = V(sin(n * 2.4) * .5, 1., cos(n * 2.4) * .5)
            g.launch(c, d * (5 + n % 7), a, .042, 'ffe9dc', .9 * (1 - smooth(.08, .5, a)), 5)      # they die away, not blink out
    for i, f in enumerate((red, blue)):
        if not any(who in (i, 2) and a <= t < b for a, b, who in FLIGHTS): continue
        p = f(t); vel = (f(t + .02) - f(t - .02)) / .04; sp = np.linalg.norm(vel)
        if sp < 9: continue
        d = vel / sp
        side_ = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0))); up_ = np.cross(d, side_)
        for n in range(14):                                 # a wake of air streaks that opens out behind the body
            h = (n * .6180339) % 1; ang = n * 2.39996
            back = ((t * 9 + n * .137) % 1) * min(sp * .09, 3.2)
            out = side_ * cos(ang) + up_ * sin(ang)
            q = p - d * (.6 + back) + out * (.28 + .30 * ((n * .37) % 1) + .24 * back)
            run = unit(d - out * .17)                       # every streak leans in toward the body that made it
            dash(g, q, q - run * (.35 + sp * .022) * (.45 + 1.15 * h) * (1 - .5 * smooth(.75, .95, abs(d[1]))), .012 + .022 * ((n * .73) % 1), 'a9e4ff' if i else 'ffc9a0', .48 * (1 - back / 3.8))
        for n in range(1, 9):                               # the path the body tore through the air
            g.spark(f(t - n * .022), .55 - .05 * n, 'ffd0c0' if i == 0 else 'c8f0ff', .38 * (1 - n / 9), 6)
def atmosphere(t):
    d = dict(domk=0., domc=(0., 0., 0.), world=(0., 0., 0., 0.), white=0., dof=0., bubble=((0, 0, 0), 1., 0.))
    for a, b, col, k in DOMAINS:
        if a <= t < b + .3:
            d['domk'] = smooth(a, a + .55, t) * (1 - smooth(b, b + .3, t)); d['domc'] = col
            d['world'] = (*col, k * smooth(a, a + .35, t) * (1 - smooth(b, b + .3, t)))
    d['white'] = max(.9 * (1 - smooth(OPEN, OPEN + .2, t)), window(film(t) - Z, 36.82, 37.20, 37.25, 37.90))        # one quick flash hides the skip to the aftermath
    d['clouds'] = sky_clouds(t)
    if t >= 36: d['world'] = (.34, .46, .72, .55 * (1 - smooth(38.2, 39.6, t)))
    bs = window(t, 2.05, 2.12, 2.54, 2.61)
    if bs > 0: d['bubble'] = (W(0, 2.2), 2.55 - .12 * smooth(2.05, 2.60, t), bs)
    return d
# (start, end, who, colour): the quiet pull before each big move
CHARGES = [(3.50, 4.22, 0, 'ff8a50'), (7.22, 7.64, 1, '7fe6ff'), (9.78, 10.40, 0, 'ff7ab8'), (14.02, 14.75, 1, 'ffd76a'),
           (23.28, 23.72, 0, 'b9f6ff'), (31.55, 32.45, 1, 'c58bff'), (33.45, 34.02, 0, 'ffffff')]
def dash(g, a, b, w, col, alpha=.8):
    """A stroke of light that swells from nothing and dies to nothing, turned to face the camera."""
    d = b - a
    length = np.linalg.norm(d)
    if length < 1e-4 or w < 5e-4: return
    u = np.linspace(0, 1, 9)
    pts = [a + d * k for k in u]
    side = unit(np.cross(d / length, slime.VIEW[0] - (a + b) * .5))
    wide = w * np.sin(np.pi * u ** 1.3) ** 1.2 + 4e-4              # thickest behind the middle, a long thin tail
    g.ribbon(pts, [side] * 9, wide * 1.7, col, alpha * .55, float(a[0] * 3.1 + a[1]))
    g.ribbon(pts, [side] * 9, wide * .45, 'ffffff', alpha * .6, float(a[2] * 1.7))
def anticipation(g, t):
    for n, (a, b, who, col) in enumerate(CHARGES):
        if not a <= t < b + .15: continue
        p = (red, blue)[who](t); u = smooth(a, b, t); fade = 1 - smooth(b, b + .15, t)
        for i in range(30):                                 # motes and droplets lifted off the lake
            q = (i * .618 + n) % 1; ang = i * 2.39996
            r = 3.0 + 3.0 * ((i * .377) % 1)
            base = p[1] - 2.6 if p[1] > 8 else 0.
            y = base + .06 + (u * .9 + .1 * sin(t * 5 + i)) * (.2 + .7 * q)          # they only just leave the ground
            pos = V(p[0] + cos(ang) * r, y, p[2] + sin(ang) * r)
            eye_ = camera(t)[0]; near_, far_ = pos - eye_, p - eye_            # nothing drifts across the charger's face
            dn, df = float(np.linalg.norm(near_)), float(np.linalg.norm(far_))
            off_ = float(np.linalg.norm(np.cross(near_ / dn, far_ / df))) * df
            clear = smooth(3.0, 5.0, dn) * (1.0 if dn > df + .6 else smooth(2.0, 3.2, off_))
            if clear <= 0: continue
            if i % 2 and base == 0.:                            # motes rising in the draught of the charge
                g.launch(pos - V(0, .2, 0), V(0, 2.4, 0), .06, .016, col, .9 * u * fade * clear, 5)
            else: g.spark(pos, .06 + .05 * q, 'e8fbff', 1.1 * fade, 1)
        for i in range(44):                                 # energy drawn inwards
            d = unit(V(sin(i * 12.9 + n), sin(i * 4.7) * .8 + .15, cos(i * 7.3)))
            f = 1 - ((t * 2.3 + i * .137) % 1)
            q = p + d * (1.0 + 3.0 * f)
            dash(g, q + d * .7 * f * (.3 + u), q, .030 * fade, col, .85)
        for i in range(3):                                  # rings closing on the water
            f = 1 - ((t * 1.7 + i / 3) % 1)
            combat.ring(g, V(p[0], p[1] - 2.5 if p[1] > 8 else .06, p[2]), .5 + 4.5 * f, col, combat.X(1.5708))
def dust_waves(g, t):
    for h in HITS:
        a = film(t) - film(h['t'])
        if h['level'] < 3 or not 0 <= a < 1.5 or h['kind'] == 'slice' or h['t'] in (18.40, 18.96, 34.07): continue   # these are in mid air
        a = int(a * 15) / 15
        p = where(h, h['t']); grow = 1 - exp(-a * 3.6); gone = 1 - smooth(.35, 1.5, a)
        # one rolling front: clumps overlap all the way round, swelling and thinning by stretches instead of standing apart
        for i in range(120):
            big = (i * .71) % 1
            swell = .5 + .5 * sin(i * 2 * pi / 120 * 5 + 1.3 + h['t'])
            ang = i * 2 * pi / 120 + .07 * sin(i * 5.3)
            r = (1.0 + 8.5 * grow) * (.84 + .28 * ((i * .618) % 1))
            size = (.16 + .50 * big * big) * (.62 + .75 * swell) * (1 + .85 * a)
            q = V(p[0] + cos(ang) * r, .12 + size * .35 + .7 * grow * swell * ((i * .37) % 1), p[2] + sin(ang) * r * .8)
            out = V(cos(ang), 0, sin(ang) * .8)                        # each clump is drawn out into a tongue back towards the blow
            for k in range(3):
                back = out * size * 1.15 * k * (1 + .5 * ((i * .414) % 1))
                g.spark(q - back - UP * .06 * k, size * (.86 - .18 * k), DUST[0 if i % 3 else 1],
                        (.42 + .40 * swell) * gone * (1 - .22 * k), 9, i * 2.11 + k * .9, 1.45)
        for i in range(46):                                            # thinner dust left trailing inside the front
            ang = i * 2.39996
            r = (1.0 + 8.5 * grow) * (.25 + .55 * sqrt((i * .618) % 1))
            q = V(p[0] + cos(ang) * r, .14 + .5 * grow * ((i * .37) % 1), p[2] + sin(ang) * r * .8)
            g.spark(q, (.2 + .42 * ((i * .71) % 1)) * (1 + .9 * a), DUST[i % 2], .34 * gone * (1 - .6 * a / 1.5), 9, i * 1.73, 1.45)

def little_path(t):
    """Born from the violet light left in the sky, drifting down to sit on the red one's head."""
    r = red(t); seat = r + V(.02, .98, .06)
    start = W(-.7, 6.2 + DIP, .4)
    u = smooth(36.9, 38.45, t)
    p = start * (1 - u) + seat * u
    p = p + V(sin(u * pi * 2.6) * 1.3, 0, cos(u * pi * 2.6) * .5) * (1 - u)
    hop = window(t, 38.45, 38.62, 38.62, 38.85)
    return p + UP * .28 * hop
def smoulder(g, t):
    """The crater after the blast: steam lifting off the broken floor behind the fighters, and embers drifting up."""
    rise = smooth(36.4, 37.4, t)
    if rise <= 0: return
    eye = camera(t)[0]
    mid = (red(t) + blue(t)) * .5
    ahead = unit(V(mid[0] - eye[0], 0, mid[2] - eye[2])); side = V(-ahead[2], 0, ahead[0])
    for i in range(9):                                        # thin columns leaning with the wind, not separate balls
        base = mid + ahead * (3.2 + 7.0 * ((i * .618) % 1)) + side * ((i - 4) * 1.9 + .7 * sin(i * 7.3))
        base[1] = ground.height(base[0], base[2], t, W0)
        for j in range(34):                                   # many faint, overlapping puffs read as one thread of steam
            u = (t * .17 + j / 34 + i * .37) % 1
            curl = side * sin(u * 17 + i * 5 + t * 1.3) + ahead * cos(u * 23 + i * 3 - t)
            q = base + V(1.3 * u * u + .22 * sin(u * 7 + i * 2.1), .05 + 2.9 * u, .16 * cos(u * 5 + i * 2)) + curl * (.04 + .30 * u)
            g.spark(q, (.13 + .46 * u) * (.75 + .5 * ((j * .618) % 1)), 'a79cc0', .23 * sin(pi * u) ** .7 * (.7 + .3 * sin(i * 4.1)) * rise, 9, i * 1.7 + j, 1.9)
    for i in range(90):
        u = (t * (.11 + .09 * ((i * .37) % 1)) + (i * .618) % 1) % 1
        q = mid + ahead * (-1.0 + 9.0 * ((i * .754) % 1)) + side * (14.0 * (((i * .569) % 1) - .5))
        q[1] = ground.height(q[0], q[2], t, W0) + .08 + 3.4 * u
        q = q + side * .25 * sin(u * 9 + i)
        g.spark(q, .016 + .026 * ((i * .71) % 1), 'ffab5a' if i % 4 else 'ffe0b0', 1.2 * sin(pi * u) * rise, 1)
def homecoming(g, t):
    if t < 36.0: return
    born = smooth(36.75, 37.35, t)
    smoulder(g, t)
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
    Y_, DK, ST, BK = 'e29a10', '2a2233', '8f8aa0', '17131c'
    out = []
    add = lambda shape, p, size, c, R=I3, k=87: out.append((shape, V(*p), V(*size), c, R, k))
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
    for z in (-1.0, 1.0):                                                 # hazard band, kept inside the frame's face
        add('box', (.02, 1.51, z * .985), (2.34, .15, .012), BK)
        for i in range(15):
            add('box', (-2.16 + .31 * i, 1.51, z), (.075, .118, .012), 'ffd83a', combat.Z(-.5))
    for x in (.0, 1.45):                                                  # cab
        for z in (-.82, .82):
            add('box', (x, 3.45, z), (.07, .65, .07), DK)
    add('box', (.72, 4.16, 0), (1.05, .1, 1.08), Y_)
    add('box', (1.05, 3.05, 0), (.28, .12, .38), BK); add('box', (1.3, 3.38, 0), (.08, .36, .38), BK)
    add('cyl', (.2, 3.2, .2), (.34, .04, .34), BK, combat.Z(.5)); add('cyl', (.33, 3.0, .2), (.05, .3, .05), ST, combat.Z(.5))
    add('cyl', (2.15, 3.45, -.65), (.13, .65, .13), DK); add('cyl', (2.15, 4.12, -.65), (.19, .07, .19), BK)
    add('cyl', (.72, 4.36, 0), (.2, .1, .2), 'ff5a2a', k=8)
    for z in (-1.40, 1.40):                                               # drum: steel tyres at both ends
        add('cyl', (-1.75, 1.05, z), (1.10, .07, 1.10), '4a4652', axle)
        for i in range(8):                                                # and the bolts round the hub
            a = i * pi / 4
            add('cyl', (-1.75 + .66 * cos(a), 1.05 + .66 * sin(a), z * 1.035), (.065, .05, .065), '6e6a78', axle)
    for side in (-1, 1):                                                  # the drum's end plates: rim, spokes and hub
        at = lambda d_: (-1.75, 1.05, side * d_)
        add('cyl', at(1.474), (.93, .012, .93), '2a2233', axle)           # dished web inside the steel tyre
        add('cyl', at(1.486), (.55, .012, .55), '4a4652', axle)
        for i in range(6):
            a = i * pi / 3 + .26
            add('box', (-1.75 + .69 * cos(a), 1.05 + .69 * sin(a), side * 1.494), (.25, .085, .016), 'c98712', combat.Z(a))
        for i in range(24):                                               # rivets round the rim
            a = i * pi / 12
            add('cyl', (-1.75 + 1.005 * cos(a), 1.05 + 1.005 * sin(a), side * 1.478), (.034, .018, .034), '8f8aa0', axle)
        add('cyl', at(1.505), (.45, .022, .45), Y_, axle)                 # hub flange, bolted
        for i in range(10):
            a = i * pi / 5
            add('cyl', (-1.75 + .35 * cos(a), 1.05 + .35 * sin(a), side * 1.532), (.036, .02, .036), '2a2233', axle)
        add('cyl', at(1.535), (.24, .025, .24), '8f8aa0', axle)
        add('cyl', at(1.565), (.13, .025, .13), 'c98712', axle)
    for z in (-.95, .95):
        for i in range(22):                                               # chevron tread on the rear tyres
            a = 2 * pi * i / 22
            for half in (-1, 1):
                add('box', (1.75 + 1.07 * cos(a + half * .05), 1.05 + 1.07 * sin(a + half * .05), z + half * .20),
                    (.055, .085, .23), '221d29', combat.Z(a) @ combat.X(half * .42))
        for i in range(8):                                                # wheel nuts
            a = i * pi / 4
            for side in (-.47, .47):
                add('cyl', (1.75 + .37 * cos(a), 1.05 + .37 * sin(a), z + side), (.055, .04, .055), '8f8aa0', axle)
    for z in (-.95, .95):                                                 # both faces of the rear wheels
        for side in (-1, 1):
            add('cyl', (1.75, 1.05, z + side * .405), (.86, .022, .86), '4a4652', axle)        # tyre bead
            add('cyl', (1.75, 1.05, z + side * .412), (.74, .024, .74), '221d29', axle)        # dished rim
            for i in range(6):                                                                 # spokes
                a = i * pi / 3 + .3
                add('box', (1.75 + .63 * cos(a), 1.05 + .63 * sin(a), z + side * .43), (.13, .055, .02), 'c98712', combat.Z(a))
    for x, y, z in ((-2.9, 2.36, -.96), (-2.9, 2.36, .96)):               # headlamp bezels
        add('cyl', (x, y, z), (.23, .09, .23), '2a2233', combat.Z(pi / 2))
    for z in (-1.0, 1.0):                                                 # hand rails and the step up to the seat
        add('cyl', (-.55, 2.55, z), (.035, .55, .035), '8f8aa0')
        add('cyl', (-.05, 3.08, z), (.035, .52, .035), '8f8aa0', combat.Z(pi / 2))
        add('box', (-.2, 1.28, z * 1.08), (.34, .04, .14), '4a4652')
    for z in (-1.2, 1.2):
        add('orb', (-2.95, 2.36, z * .8), (.13, .17, .17), 'fff4b0', k=8)
    return out
ROLLER = []
WHEELS = ((1.75, 1.05, -.95), (1.75, 1.05, .95), (-1.75, 1.05, 0.))      # rear pair and the front drum
def wheel_of(shape, p, colour):
    if shape != 'cyl' and colour not in ('221d29', 'c98712'): return None
    for k, c in enumerate(WHEELS):
        if (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 < 1.15 ** 2 and abs(p[2] - c[2]) < (.56 if k < 2 else 1.6): return k
_speed = combat.speed
def speed(g, t, path, p, v, i):
    if i == 1 and LEAP - .2 <= film(t) < GRAB + .1: return   # no ribbons stretched from the ground to the sky
    _speed(g, t, path, p, v, i)
combat.speed = speed
def crater_rubble(g, t):
    """Broken rock heaped round the hole she is driven into: seen from the grass, the rim is a pile of stones, not the
    straight edges of the slabs under it."""
    cx, cz, R, _, t0 = ground.CRATERS[3]
    a = t - t0
    if not 0 <= a or t >= 19.2: return
    grow = 1 - exp(-a * 14)
    eye, her = np.asarray(camera(t)[0]), np.asarray(red(t))
    sight = (her - eye)[[0, 2]]; far = max(float(sight @ sight), 1e-6)
    for i in range(150):
        ang = i * 2.39996 + .31 * sin(i * 5.3)
        r = R * (.88 + .46 * ((i * .618) % 1))
        x, z = W0[0] + cx + cos(ang) * r, cz + sin(ang) * r
        big = (i * .414) % 1
        s = (.09 + .36 * big ** 3) * grow
        p = V(x, ground.height(x, z, t, W0) + s * .25, z)
        rel = p[[0, 2]] - eye[[0, 2]]; along = float(rel @ sight) / far
        if 0 < along < 1.05 and np.linalg.norm(rel - sight * along) < 1.3: s *= .4         # leave her in view
        g.geom('splinter' if i % 5 == 0 else 'stone', p, V(s, s * (.55 + .35 * ((i * .73) % 1)), s * .85), ('4a2e30', '36232e', '573a32', '2c1f2a', '42291f')[i % 5], 6,
               combat.Z(.6 * sin(i * 3.1)) @ combat.Y(i * 1.7) @ combat.X(.5 * cos(i * 2.3)))

def road_roller(g, t):
    T = film(t)
    crater_rubble(g, t)
    if LEAP <= T < GONE + .35:                                # the ground bursts where they took off
        a = T - LEAP; foot = V(red(14.77)[0] + 6.0, 1.0, .8)
        for j in range(3):
            if a - .07 * j < .34: combat.ring(g, foot + UP * .2 * j, .6 + (a - .07 * j) * (13 - 2 * j), 'ffd76a' if j != 1 else 'ffffff', combat.X(1.5708))
        for i in range(34):
            d = unit(V(cos(i * 2.4), .15, sin(i * 2.4)))
            g.spark(foot + d * (1.0 + a * (6 + i % 5)) + UP * a * 1.5 * (i % 3), .5 + a * 1.5, 'd9c2a8', .7 * max(1 - a / 1.0, 0), 9, i * 2.11, 1.45)
        if LEAP <= T < GONE:                                  # smoke torn upwards behind them
            top = 2.5 + lift(T)
            for i in range(90):
                s = (i + .5) / 90
                off = V(sin(i * 12.9), 0, cos(i * 7.7)) * (.25 + 1.1 * (1 - s))
                g.spark(V(foot[0], 1. + (top - 1.) * s, foot[2]) + off, .35 + .9 * (1 - s) * ((i * .618) % 1 + .4),
                        'e9cdb4' if i % 3 else 'ffd9a0', .42 * (.3 + .7 * s) * (1 - smooth(GONE - .2, GONE, T)), 9, i * 2.11, 1.25)
    if not GRAB <= T < 22.5: return
    if not ROLLER: ROLLER.extend(roller_parts())
    boomed = max(T - LAUNCH, 0.)
    base, R = roller_frame(min(T, LAUNCH))
    for n, (shape, p, size, c, Rp, kind) in enumerate(ROLLER):
        q = base + R @ p; M = R @ Rp; sz = size
        wheel = wheel_of(shape, p, c) if boomed else None
        if wheel is not None:                                # a wheel tears off whole: tyre, rim and nuts together
            hub = V(*WHEELS[wheel])
            h1, h2, h3 = ((wheel + 1) * .618) % 1, ((wheel + 1) * .414) % 1, ((wheel + 1) * .732) % 1
            d = unit(hub - V(0, .6, 0) + V(h1 - .5, h2 - .2, h3 - .5) * 1.4)
            fly = (1 - exp(-boomed * 2.2)) / 2.2
            turn = combat.Z(boomed * (5 * h2 - 2.5)) @ combat.X(boomed * (4 * h3 - 2))
            left = 1 - smooth(.42, .72, boomed)
            q = base + R @ hub + turn @ (R @ (p - hub)) * left + d * (11 + 12 * h1) * fly + UP * (4 * fly - 5.5 * boomed * boomed)
            if q[1] < -1.2: q[1] = -1.2
            g.geom(shape, q, size * left, c, kind, turn @ M)
            continue
        if boomed and kind == 8: continue                    # the lamps shatter: a bare glowing bulb flies as a flat yellow dot
        if boomed:                                           # it bursts when time moves again
            h1, h2, h3 = (n * .618) % 1, (n * .414) % 1, (n * .732) % 1
            d = unit(p - V(0, .6, 0) + V(h1 - .5, h2 - .2, h3 - .5) * 1.4)
            fly = (1 - exp(-boomed * 2.2)) / 2.2
            q = q + d * (11 + 12 * h1) * fly + UP * (4 * fly - 5.5 * boomed * boomed)
            M = combat.Z(boomed * (6 * h2 - 3)) @ combat.X(boomed * (7 * h3 - 3.5)) @ M
            sz = size * (1 - smooth(.42, .72, boomed))                  # gone before she lands: no slabs in front of the lens
            if q[1] < -1.2: q[1] = -1.2
            body = q - sentinel(t)                              # wreckage glances off the guardian, never through it
            L = max(float(np.linalg.norm(body)), 1e-3); keep = 3.0 + .6 * float(np.max(size))
            q = q + body * ((L ** 6 + keep ** 6) ** (1 / 6) - L) / L * min(boomed * 12., 1.)
            big_ = float(np.max(size))
            if big_ < .24 and n % 3: continue                           # bolts and tread blocks: a few survive as shards
            if shape == 'cyl' and c in ('17131c', '2a2233'): continue   # flying dark discs would read as black balls
            if shape == 'box':                                          # plates tear into bent, ragged sheets
                if big_ < .24: shape, sz = 'crag', V(1, .7, .9) * sz.max() * .9
                else:
                    wide, mid, thin = np.argsort(-np.asarray(sz), kind='stable')
                    M = M[:, [wide, thin, mid]].copy()
                    if np.linalg.det(M) < 0: M[:, 2] *= -1
                    shape = 'torn' if n % 2 else 'torn2'
                    soot = (.50, .66, .82)[n % 3]                       # scorched, but lit by the fuel fire behind them
                    c, kind = '%02x%02x%02x' % tuple(max(int(int(c[i:i + 2], 16) * soot * w), low) for i, w, low in ((0, 1., 92), (2, .86, 52), (4, .84, 30))), 107
                    sz = V(max(sz[wide], .14) * .78, max(sz[mid], .12) * .55, max(sz[mid], .12) * .72)
            if n % 7 == 0 and boomed < .5:                              # white-hot fragments trailing from the tear
                g.launch(q, d * (9 + 7 * h2) + UP * 2, boomed * .5, .05, 'ffd9a0', 1.5 * (1 - boomed * 2), 5)
        if boomed and shape in ('torn', 'torn2') and sz[0] > .9:       # a long plate snaps: no flat slab across the lens
            for j in (-1, 0, 1):
                g.geom('torn' if j else 'torn2', q + M[:, 0] * j * sz[0] * (.62 + 1.1 * boomed) + M[:, 2] * j * boomed * 1.6,
                       sz * V(.30, .8, .8), c, kind, combat.Z(j * (.5 + 3.5 * boomed)) @ combat.X(j * 2.6 * boomed + .4 * j) @ M)
            continue
        g.geom(shape, q, sz, c, kind, M)
    if boomed:
        c0 = base + UP * 1.8
        for i in range(70):
            d = unit(V(sin(i * 9.1), abs(sin(i * 3.3)) + .2, cos(i * 5.7)))
            q = c0 + d * (6 + 12 * ((i * .618) % 1)) * (1 - exp(-boomed * 2)) / 2 - UP * 4 * boomed * boomed
            r = (.09 + .12 * ((i * .41) % 1)) * (1 - smooth(.5, .9, boomed))
            g.geom('crag' if i % 4 else 'splinter', q, V(r * 1.4, r * .6, r), 'c98712' if i % 3 else '2a2233', 87,
                   combat.Z(i + 9 * boomed) @ combat.Y(i + 7 * boomed))
        # the fuel goes up as a rolling fireball with soot, plus two smaller bursts torn off to the sides
        pyro.blast(g, c0, boomed, 2.3, 'ffb13a', 'ff5a1e', dirt=False)
        for j, side in enumerate((-1., 1.)):
            pyro.blast(g, c0 + V(side * 2.3, .5 + .5 * j, side * -.7), boomed - .07 - .05 * j, 1.1, 'ffc766', 'ff4a18', dirt=False)
        for i in range(36):
            d = unit(V(sin(i * 2.4), .2 + .8 * ((i * .37) % 1), cos(i * 2.4)))
            g.spark(c0 + d * 5.5 * (1 - exp(-boomed * 3)), .34 + .3 * ((i * .7) % 1), 'ffb13a' if i % 2 else 'ff5a1e', 1.2 * (1 - smooth(.15, .8, boomed)), 6)
        return
    if T < SMASH:                                             # air torn by the fall
        fall = smooth(DIVE, DIVE + .12, T)
        glint = 1 - smooth(GRAB, GRAB + .3, T)                # a glint in the empty sky: there they are
        if glint > 0:
            c = base + UP * 1.8
            g.spark(c, 9.0 * glint, 'fff6cc', 1.6 * glint, 1)
            for d in ((1, 0, 0), (0, 1, 0)):
                dash(g, c, c + V(*d) * 9 * glint, .22 * glint, 'ffe9a8', .9)
                dash(g, c, c - V(*d) * 9 * glint, .22 * glint, 'ffe9a8', .9)
        for i in range(22):
            q = base + V(-3.0 + 6.0 * ((i * .618) % 1), 1.5 + 6 * ((T * 9 + i * .19) % 1), -2.0 + 4.0 * ((i * .37) % 1))
            dash(g, q, q + UP * (.9 + 2.0 * fall), .024 * (.35 + fall), 'ffe6b0', .6)
    for n, k in enumerate(MUDA + [FINAL]):                    # every blow: ghost fists, a flash and a ring
        a = T - k; big = k == FINAL
        side = (-1) ** n                                           # down either side of the rider, never through him
        # onto the machine's own steel: the front corner of the hood on one side, the tail of the engine on the other
        hit = on_roller(T, *((2.65, 2.9, .85 - .7 * ((n * .732) % 1)) if side > 0 else (-3.4 - .45 * big, 2.5, .2 - 1.2 * ((n * .732) % 1))))
        if -.09 <= a < .05:                                  # afterimages of the gauntlet, hammering down
            size = 1.5 if big else 1.1                                             # the size of the hand on its arm
            turn = roller_frame(T)[1]
            end = hit + turn @ V(0, size * 1.22, 0)                                 # its underside stops on the steel
            start = end + turn @ V(side * .7, 3.3, -1.3)
            mid = (start + end) * .5 + turn @ V(0, .7, 1.2)
            path = lambda k: start * (1 - k) ** 2 + mid * 2 * k * (1 - k) + end * k * k
            u = min(max((a + .09) / .09, 0), 1) ** 1.6
            fade = 1 - smooth(.012, .05, a)
            swoosh(g, [path(k) for k in np.linspace(max(0., u - .8), u, 14)], size, fade, 600.0)
            for back, seen in ((0., .72), (.22, .40), (.44, .20)):     # the same hand, fainter the longer ago it was there
                v = u - back
                if v > 0:
                    grip = hammer_grip(turn @ unit(V(0, .45 - .75 * v, 1.)))
                    g.ghost(seen * fade, lambda: combat.stand_fist(g, path(v) - grip[:, 1] * .4, grip, 1.0, 3.0 if big else 2.5))
        if 0 <= a < (.3 if big else .13):
            d0 = 1 - a / (.3 if big else .13)
            front = hit + unit(slime.VIEW[0] - hit) * 1.6                       # in front of the fist that just landed
            g.spark(front, (3.0 if big else 1.9) * (1.3 - d0 * .3), 'fff4c8', (2.0 if big else 1.5) * d0, 1, n * .9)
            g.spark(front, (2.0 if big else 1.2) * (1.3 - d0 * .3), 'ffb238', d0, 1, n * .9 + pi / 4)
            combat.ring(g, hit, .25 + a * (16 if big else 8), 'ffd76a' if n % 2 else 'aef2ff', combat.X(1.25) @ combat.Y(n))
            for i in range(30 if big else 9):
                d = unit(V(sin(i * 3.7 + n), abs(sin(i * 5.1)), cos(i * 2.2 + n)))
                g.launch(hit, d * (5 + i % 5), a, .09 if big else .06, 'ffe9a0', 1.3, 5)
    if MUDA[0] - .09 <= T < FINAL + .12:
        pound(g, T)
    for j, k in enumerate((FLOOR_T, FLOOR_T + .12, 19.4, 20.1, FINAL)):      # dust squeezed out as it sinks
        a = T - k
        if 0 <= a < .6:
            for i in range(24):
                ang = i * pi / 12 + j
                ang += .09 * sin(i * 5.3 + j)
                reach = .80 + .40 * ((i * .618 + j * .31) % 1)              # jets of unequal length, not a string of equal puffs
                for n in range(4):
                    back = .96 + .14 * n                               # thrown outwards, so the one being crushed stays clear
                    q = V(base[0] + cos(ang) * (3.6 + a * 6) * reach * back, PIN_FLOOR + .45 + a * 2.0 * reach * back,
                          ROLL_Z + sin(ang) * (2.4 + a * 5) * reach * back)
                    g.spark(q, (.5 + a * 1.5) * (.80 - .15 * n) * reach, 'b89a98', .65 * (1 - a / .6) * (.90 - .14 * n), 9, i * 2.11 + j + n * .7, 1.45)

def swoosh(g, pts, size, strength, seed):
    """The gold smear a fist leaves along its stroke."""
    pts = np.array(pts)
    if strength <= 0 or np.linalg.norm(pts[-1] - pts[0]) < .15: return
    # spaced by distance, not by time: a hand that hung at the top and then dropped still leaves a pointed smear
    run = np.concatenate([[0.], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    pts = np.column_stack([np.interp(np.linspace(0, run[-1], 14), run, pts[:, k]) for k in range(3)])
    side = np.cross(slime.VIEW[0] - pts, np.gradient(pts, axis=0))
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-9)
    along = np.linspace(0, 1, len(pts))
    wide = (.01 + .79 * along ** 1.7) * size            # a point where the stroke began, broad at the hand
    fade = np.interp(along, (0., .6, 1.), (0., .06, 1.))  # and thinning into the air over its older half
    pts = pts + unit(slime.VIEW[0] - pts[-1]) * .25
    for way in (1, -1):                                        # a filled fan, as broad as the hand that made it
        g.ribbon(pts, side * way, wide, 'ffb428', .62 * strength, seed - 400., fade)
    for i, off in enumerate((-.8, .15, .85)):                  # a few hard speed lines riding it
        g.ribbon(pts + side * wide[:, None] * off, side, wide * (.14, .12, .10)[i], 'fff2c0', strength, seed + 1 + i)

def pound(g, T):
    """The strokes of the guardian's own hands, with the smack where each one lands."""
    frame = roller_frame(T)[1]
    for side in (-1, 1):
        here, before = (stroke(T - d, side, FIST_DOWN[side], FIST_UP[side]) for d in (0., .03))
        if here[1] < before[1] - .12:                         # only while it is coming down
            trail = [on_roller(T, *stroke(T - .045 + .045 * i / 9, side, FIST_DOWN[side], FIST_UP[side])) for i in range(10)]
            swoosh(g, trail, 1.15, 1., 620. + side * 8)
    for j, k in enumerate(MUDA + [FINAL]):
        a = T - k
        if not 0 <= a < .1: continue
        pop = 1 - a / .1
        for side in ((-1, 1) if k == FINAL else (struck(j),)):
            spot = on_roller(T, *FIST_DOWN[side]) - frame @ V(0, 1.1, 0)
            g.spark(spot + unit(slime.VIEW[0] - spot) * 1.5, 1.5 + 9 * a, 'fff4c8', 1.6 * pop, 1, j * 1.7)
            for i in range(10):
                d = unit(V(cos(i * .63 + j), .25 + .2 * sin(i * 2.3), sin(i * .63 + j)))
                g.launch(spot, d * (7 + i % 4), a, .07, 'ffe9a0', 1.6 * pop, 5)

# ---- the last slash cuts a mountain in two
def mountain_cut(g, t):
    cx, cz = W0[0] + film40.CUT_AT[0], film40.CUT_AT[1]; at = film40.CUT_TIME
    edge = lambda x, lift=0.: V(x, film40.CUT_H + .38 * (x - cx) + lift, cz + 10.5)
    start = V(W0[0] + 16, 13., -6.)
    if 29.30 <= t < at:                                        # the crescent on its way
        u = (t - 29.30) / (at - 29.30)
        for k in range(3):
            v_ = max(u - .05 * k, 0); c = start * (1 - v_) + edge(cx) * v_
            arc_ = [c + V(cos(.36) * sin(a), sin(.36) * sin(a), cos(a) * .35) * (4 + 7 * v_) for a in np.linspace(-1.25, 1.25, 49)]
            combat.sweep(g, arc_, 1.5 - .4 * k, '8fd8ff', .75 - .2 * k, 7 + k, out=c)
            combat.sweep(g, arc_, .9 - .25 * k, 'bfeaff' if k else 'f2fbff', 1. - .25 * k, 20 + k)
    a = t - at
    if 0 <= a < .7:
        grow = smooth(0, .07, a)
        combat.line(g, edge(cx - 22), edge(cx - 22 + 44 * grow), 1.0 * (1 - smooth(.15, .6, a)), 'ffffff', 7, 'log')
        for i in range(60):
            x = cx - 13 + 26 * ((i * .618) % 1)
            g.spark(edge(x, sin(i * 4.1) * a * 4), .6 + 2.2 * a * ((i * .37) % 1), 'ffd9c0' if i % 3 else 'ffffff', 1 - a / .7, 6 if i % 4 else 1)
def slash(g, eye, c, along, out, length, width, curve, colour, alpha, seed, tail, head, n=30):
    """One crescent of sword light: centre c, stroke direction `along`, bowed towards `out`."""
    if head - tail < .03 or alpha < .01: return
    width = min(width, .32 * length * (head - tail))         # a stroke only just born stays a sliver, not a blob
    k = np.linspace(0, 1, n); s = 2 * (tail + (head - tail) * k) - 1
    pts = c + along[None] * (length * s)[:, None] + out[None] * (curve * (.34 - s * s))[:, None]
    side = np.cross(np.gradient(pts, axis=0), eye[None] - pts)
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-6)
    if np.dot(side[n // 2], out) < 0: side = -side
    w = k ** .8 * (1 - k) ** .45 + .0001                    # heavy behind the leading point, thin at both ends
    g.ribbon(pts, side, width * w / w.max(), colour, alpha, seed)
def needle(g, eye, a, b, width, colour, alpha):
    """A speed line drawn like a brush stroke: swelling and tapering along a slight bow."""
    along = b - a
    side = unit(np.cross(along, eye - a))
    seed = float((abs(a[0] * 7.31 + a[1] * 3.17 + b[2] * 5.71) * 13.7) % 900)
    u = np.linspace(0., 1., 7)
    bow = np.sin(u * pi)[:, None] * side[None] * np.linalg.norm(along) * .014 * (1 if int(seed) % 2 else -1)
    pts = a[None] + along[None] * u[:, None] + bow
    g.ribbon(pts, np.zeros_like(pts), width * 2.3 * np.sin(.12 + u * (pi - .24)), colour, alpha, 2000. + seed, u)
def final_star(g, eye, b, right, up, front, when, a, fade):
    """The sixteenth cut: a star of long crossed sword waves, blue and violet, every arc bellied towards the blue slime."""
    to = blue(when) - red(when)
    to = right * np.dot(to, right) + up * np.dot(to, up)     # from the red one to the blue one, as seen on screen
    to = unit(to); across = unit(np.cross(front, to))
    c = b + front * 1.15 - to * (2.3 - 1.7 * smooth(0., .22, a))   # driving from the red side into the blue one
    head = smooth(-.014, .045, a); tail = .72 * smooth(.04, .50, a)
    for m, ang in enumerate((pi / 2, .66, -.66, 1.12, -1.12)):
        along = unit(to * cos(ang) + across * sin(ang))
        out = unit(np.cross(front, along))
        if np.dot(out, to) < 0: out = -out                   # never bulging back at the one who swings
        blue_one = m % 2 == 0
        col, col2 = ('1fb4ff', 'bfefff') if blue_one else ('8a22ff', 'd9b0ff')
        l = (6.8, 6.6, 6.6, 5.6, 5.6)[m]; bow = (2.3, 1.7, 1.7, 2.0, 2.0)[m]
        slash(g, eye, c, along, out, l, .56, bow, col, fade, m * 7.13 + 3, tail, head)
        slash(g, eye, c - out * .65 - front * .1, along, out, l * .8, .20, bow * 1.2,
              '8a22ff' if blue_one else '1fb4ff', fade * .7, m * 3.31 + 20, tail * .8, smooth(0., .07, a))
        u = 2 * head - 1
        g.spark(c + along * l * u + out * bow * (.34 - u * u), .8 * fade, col, 1.2 * fade, 1)
        u = 2 * tail - 1
        g.spark(c + along * l * u + out * bow * (.34 - u * u), .4 * fade, col2, fade, 1)
def starburst(g, t):
    """Every cut leaves a crescent of light; sixteen of them and the ones between pile up into a star."""
    T = film(t)
    if not 26.9 + D <= T < 28.75 + D: return
    eye, at, *_ = camera(t)
    right = unit(np.cross(at - eye, UP)); up = unit(np.cross(right, at - eye)); front = unit(eye - at)
    main = CUTS_AT[4:]
    times = sorted(main + tuple((a + b) / 2 for a, b in zip(main[:-1], main[1:])))
    b = blue(t)
    for n, k in enumerate(times):
        a = T - k
        last = k == main[-1]
        if not -.014 <= a < (.55 if last else .30): continue
        fade = (1 - smooth(.18 if last else .08, .55 if last else .30, a)) * (1.0 if last or k in main else .7)
        col, col2 = (('35d8ff', 'b6f4ff'), ('9a55ff', 'd9b8ff'), ('4a9bff', 'c4e4ff'))[n % 3]
        head = smooth(-.014, .045, a); tail = .72 * smooth(.04, .50 if last else .34, a)
        if last:
            final_star(g, eye, b, right, up, front, story(k), a, fade)
        for m, ang in enumerate(() if last else (n * 2.39996,)):
            along = right * cos(ang) + up * sin(ang)
            if k in main:                                   # the mark of a real stroke lies the way that blade swung
                j = 4 + main.index(k); hit_ = combat.STRIKES[j]
                tips = [o_ + H_ @ V(0, 2.0, 0) for o_, H_ in (combat.blade_pose(hit_ + q, (-1) ** j) for q in (-.012, .012))]
                swung = tips[1] - tips[0]
                along = unit(right * float(swung @ right) + up * float(swung @ up))
            side = unit(np.cross(along, front))
            out = side if np.dot(side, blue(story(k)) - red(story(k))) >= 0 else -side   # bellied towards the blue one
            c = b + front * 1.15 + side * (.5 * sin(n * 5.1))
            frac = (n * .618) % 1
            l = 3.2 + 1.6 * frac
            wide = .30 + .11 * frac
            bow = .9 + .7 * frac
            slash(g, eye, c, along, out, l, wide, bow, col, fade, n * 7.13 + m, tail, head)
            slash(g, eye, c - out * (.45 + .3 * frac) - front * .1, along, out, l * .78, wide * .34, bow * 1.25,
                  col2, fade * .55, n * 3.31 + m + 20, tail * .8, smooth(0., .07, a))
            u = 2 * head - 1
            tip = c + along * l * u + out * bow * (.34 - u * u)
            g.spark(tip, .32 * fade, col, 1.2 * fade, 1)
        if 0 <= a < .1:                                     # short rays thrown out in every direction
            for i in range(28 if last else 9):
                ang = i * 2.39996 + n
                along = right * cos(ang) + up * sin(ang)
                r0 = 1.2 + a * 16
                reach_ = (3.6 if last else 1.7) * (1 - a * 9)
                needle(g, eye, b + front + along * r0, b + front + along * (r0 + reach_), (.11 if last else .065) * (1 - a * 9), col2, 1 - a * 9)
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
            dash(g, q, q - d * (1.3 + sp * .04), .040, 'ffd9a0' if n % 3 else 'ff8a50', .8)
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
            g.spark(V(q[0], .4 + age * 1.6, q[2] + sin(i * 4.7) * (1 + age * 3)), .4 + age * 1.3, DUST[i % 2], .75 * (1 - min(age / .7, 1)), 9, i * 1.9)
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
    """A body going through a mountain: no fire, only stone. A crack of light at the hit, shattered rock thrown on
    ahead of her and back out of the hole, and one heavy roll of sandstone dust."""
    T = film(t)
    for n, k in enumerate(PIERCE):
        a = T - k
        if not 0 <= a < 1.6: continue
        p = W(*PEAKS[n])
        for i in range(84):                                      # two thirds are carried out of the far side
            ahead = i % 3 != 0
            x = (.35 + .95 * ((i * .618) % 1)) * (1. if ahead else -.7)
            d = unit(V(x, sin(i * 5.1) * .75 + .15, cos(i * 2.2) * .9))
            reach = (1.6 + 5.2 * ((i * .414) % 1)) * (1.25 if ahead else .8)
            q = p + d * reach * (1 - exp(-a * 4.0)) - UP * 1.1 * a * a
            big = (i * .71) % 1
            size = (.30 + .85 * big * big) * (.55 + .65 * (1 - exp(-a * 5)) + .35 * a)
            g.spark(q, size, DUST[i % 2], .85 * (1 - smooth(.45, 1.5, a)), 9, i * 2.11, 1.2)
        for i in range(64):                                      # solid pieces of the mountain, tumbling
            ahead = i % 4 != 0
            d = unit(V((.4 + abs(sin(i * 3.7))) * (1. if ahead else -.8), sin(i * 5.1) * .8 + .25, cos(i * 2.9)))
            q = p + d * (7 + 13 * ((i * .618) % 1)) * (1 - exp(-a * 2.2)) / 2.2 * 1.6 - UP * 4.6 * a * a
            sz = (.07 + .36 * ((i * .37) % 1) ** 3) * (1 - smooth(1.0, 1.5, a))
            if sz > .01:
                g.geom('stone', q, V(sz * 1.2, sz * .8, sz), ('5e3129', '6c3a2b', '4c2a27')[i % 3], 6,
                       combat.Z(i * 1.3 + a * (5 + i % 6)) @ combat.Y(i * 2.1 - a * (4 + i % 5)))
        if a >= .7: continue                                     # the dust lingers after the flash and chips are gone
        g.spark(p, 1.6 + 5 * a, 'ffe6c0', 1.2 * exp(-a * 13), 6)
        combat.ring(g, p, 1.0 + a * 17, 'ffffff', combat.Z(1.5708) @ combat.X(.2 * n))
        for i in range(44):                                      # sparks struck off the stone
            d = unit(V(1.3 * abs(sin(i * 3.7)) - .25, sin(i * 5.1) * .9, cos(i * 2.2)))
            q = p + d * (3 + (i * .618 % 1) * 9) * (1 - exp(-a * 3)) - UP * 3 * a * a
            g.spark(q, .09 + .09 * (i % 3), 'ffd090' if i % 3 else 'fff0d8', 1.3 * (1 - a / .7), 1)
            if i % 4 == 0: dash(g, q, q - d * (1.4 * (1 - a)), .045 * (1 - a / .7), 'ffe4bc', .8)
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
            dash(g, q, q - d * (2.8 * (1 - a)), .14 * (1 - a / .6), 'c45cff' if i % 3 else 'e9c8ff', .9)
    if 28.3 + D <= T < 29.75 + D:
        b = blue(t)
        g.spark(b, 3.2, '7fe6ff', .55, 6)
        for n in range(1, 18):
            g.spark(flight(T - n * .014), .7 - .035 * n, 'bfefff', .7 * (1 - n / 18), 1)
def pistol(g, t):
    """The last blow of the barrage: one arm drawn far back, then a single giant rubber fist."""
    if not 5.74 <= t < 6.42: return
    a = red(t); side = PISTOL_SIDE
    paw = g.__dict__.get('paws', {}).get((0, side), a + V(.3, -.2, .9))
    root = paw + V(.05, 0, 0)
    hit = blue(6.02) + V(-.85, 0, .1)
    back = a + V(-5.4, .7, 2.0)
    pull = smooth(5.76, 5.95, t); shoot = smooth(5.975, 6.025, t); push = smooth(6.025, 6.13, t); home = smooth(6.16, 6.40, t)
    fist = root * (1 - pull) + back * pull + UP * .16 * sin(t * 70) * pull * (1 - shoot)
    fist = fist * (1 - shoot) + hit * shoot
    fist = fist + unit(hit - back) * 2.6 * push
    fist = fist * (1 - home) + root * home
    size = (.6 + .5 * pull + .95 * shoot) * (1 - .55 * home)
    bend = root + (fist - root) * .5 + V(0, -.5, 1.6) * (1 - shoot) * pull
    d = unit(hit - back)
    last = root; n_ = 44
    for n in range(1, n_ + 1):
        u = n / n_
        q = root * (1 - u) ** 2 + bend * 2 * u * (1 - u) + fist * u * u
        c = combat.blend(combat.rgb_(combat.ARM_NEAR), combat.rgb_(combat.ARM_FAR), smooth(.08, .9, u))
        radius = .24 * (1 - u) + .21 * size * u - .05 * size * sin(u * pi)
        combat.line(g, last - (q - last) * .04, q, radius, '%02x%02x%02x' % tuple(int(x + .5) for x in c), 94, 'cyl')
        last = q
    combat.fist(g, t, fist, combat.knuckles(d, fist - bend), size, side * 2.04 + 9 * push)
    if 5.99 <= t < 6.16:
        for j in range(3):
            combat.ring(g, fist - d * (.8 + j * 1.3), (1.6 + 9 * (t - 5.99)) * (1 - .22 * j), 'ffffff', fit(d) @ combat.X(1.57))
        for i in range(40):                              # the air split by the punch
            off = unit(V(0, sin(i * 4.1), cos(i * 7.7))) * (1.0 + 2.2 * ((i * .618) % 1))
            q = fist + off - d * (1 + 5 * ((i * .37 + t * 9) % 1))
            needle(g, camera(t)[0], q, q - d * 2.6, .05, 'ffd9c8', .9)
def world_speed(t):
    return (world.offset(t + .02) - world.offset(t - .02)) / .04
def slipstream(g, t):
    """Grit and light streaks fixed in the world: they rush past whenever the action crosses the map."""
    vel = world_speed(t); sp = float(np.linalg.norm(vel))
    if sp < 8: return
    w = min(1., (sp - 8) / 20); d = vel / sp; off = world.offset(t)
    box = np.array((44., 15., 18.)); mid = W0 + V(-6, 7, 0)
    for i in range(150):
        seed = np.array(((i * .618034) % 1, (i * .414214) % 1, (i * .732051) % 1))
        q = mid + (seed * box - off) % box - box / 2
        if np.linalg.norm(q - red(t)) < 1.6 or np.linalg.norm(q - blue(t)) < 1.6: continue
        if i % 3 == 0:
            needle(g, camera(t)[0], q, q - d * (1.2 + sp * .05) * w, .030, 'fff0e0' if i % 2 else 'ffc8a0', .75 * w)
        else:
            g.spark(q, .05 + .06 * ((i * .37) % 1), 'ffe2c0', 1.0 * w, 1)
    if 18.42 <= t < 21.4:                                  # the trail she leaves, and the burst where it began
        for n in range(1, 26):
            k = max(18.42, t - n * .014)
            q = red(k) - (world.offset(t) - world.offset(k))
            g.spark(q, .8 - .028 * n, 'ffb070' if n % 2 else 'ff6a5a', .55 * (1 - n / 26) * w, 6)
def launch_burst(g, t):
    """The guardian's blow lands in mid air: a shell of streaked air and white light, with nothing solid to throw."""
    a = t - PUNCH
    if not 0 <= a < .6: return
    c = red(PUNCH) - (world.offset(t) - world.offset(PUNCH)) * .25
    for i in range(110):
        d = unit(V(sin(i * 12.9) * .8 - .15, sin(i * 4.1 + 1), cos(i * 7.7)))
        q = c + d * (1.4 + (7 + 16 * ((i * .618) % 1)) * (1 - exp(-a * 5)) / 2)
        if i % 3 == 0:
            needle(g, camera(t)[0], c + d * (1 + 14 * a), c + d * (1 + 14 * a + 4.5 * (1 - a / .6)), .085 * (1 - a / .6), 'ffffff', 1 - a / .6)
    g.spark(c, 2.5 + 16 * a, 'ffe0b0', 1.8 * exp(-a * 8), 1)
    for j in range(3):
        combat.ring(g, c + V(-j * 1.4, 0, 0), 1.0 + a * (20 - 4 * j), 'ffffff' if j != 1 else 'ffc870', combat.Z(1.5708))
def paw_tethers(g, t):
    """Fine threads of chakra from the blue slime's paws up into the shuriken while they push it, so the paws
    read as feeding it instead of two loose beads hanging in the air."""
    on = window(t, 19.3, 20.6, 22.1, 22.38)
    if on <= 0: return
    hub, body = combat.disc(t), red(t) * 0 + blue(t)
    for side in (-1, 1):
        d = g.__dict__.get('paws', {}).get((1, side))
        if d is None: continue
        apart = float(np.linalg.norm(d - body)); reach = float(np.linalg.norm(hub - d))
        strength = on * smooth(.7, 1.0, apart) * (1 - smooth(1.7, 2.6, reach))
        if strength <= .02: continue
        g.spark(d, .42, '8fdcff', .55 * strength, 6)
        along = unit(hub - d); a1 = unit(np.cross(along, UP)); a2 = np.cross(along, a1)
        for k in range(3):
            pts = []
            for i in range(14):
                u = i / 13
                sw = (a1 * cos(u * 7 - t * 23 + k * 2.1) + a2 * sin(u * 7 - t * 23 + k * 2.1)) * .17 * sin(pi * u)
                pts.append(d + (hub - d) * u + sw)
            combat.sweep(g, pts, .12 if k == 0 else .07, 'c8f2ff' if k == 0 else '5cc4ff', strength * (.85 if k == 0 else .6), 31 * k + side)
def lake_strikes(g, t):
    """The heavy strikes on the water. Each one stands on its own spot for a moment: the water there is thrown up
    and boils off as steam, rings run out, and the current fans away over the surface in crawling arcs. A footing
    that falls on the rock island throws chips and sparks instead: there is no water there to splash."""
    if not 32.6 < t < 35.75: return
    for k in range(6):
        born = 32.62 + k * .25
        age = t - born
        if not 0 < age < 1.68: continue
        x = combat.void_center(born) + V(sin(k * 2.4) * 3.2, 0, cos(k * 3.7) * 2.6); x[1] = .05
        dry = (x[0] / ground.AXES[0]) ** 2 + (x[2] / ground.AXES[1]) ** 2 < 1.1      # this footing is on the rock island
        if not dry:
            slime.spray(g, x, age, 2.4, seed=40 + k)
            steam(g, x, age, k)
            g.glint = np.maximum(g.glint, np.array((.55, .36, 1.0)) * (.80 * (1 - smooth(.1, .5, age)) + .20 * (1 - smooth(.5, 1.5, age))))
        elif age < .9:                                       # on stone: chips burst out of the scorch and fall back
            for i in range(44):
                ang = i * 2.39996 + k
                sp = 2.0 + 4.0 * ((i * .618) % 1)
                q = x + V(cos(ang) * sp * age, 0, sin(ang) * sp * age)
                q[1] = .12 + (3.0 + 5.0 * ((i * .37) % 1)) * age - 9.8 * age * age
                if q[1] < .06: continue
                if i % 3: g.spark(q, .07 * (1 - age), 'e8c8ff' if i % 2 else 'ffc890', 1.6 * (1 - age), 1)
                else: g.geom('stone', q, V(.11, .08, .10) * (.6 + (i % 4) * .2), combat.ROCK[i % 5], 6, combat.Z(i + age * 9) @ combat.Y(i * 2))
        if age >= .42: continue
        live = 1 - smooth(.18, .42, age)
        lit = len(g.lamps)
        if t < 34.07:
            p = combat.void_center(t)                        # leaving from the orb's skin, not its heart
            combat.bolt(g, t, p + (x - p) * .2, x, 'd9a6ff', .066 * (.35 + .65 * live), .5, k + int(t * 18))
        reach = 2.2 + 5.2 * smooth(0, .16, age)
        for j in range(7):                                   # surface discharge: star shaped, flat on the lake
            ang = j * .898 + k * .83 + .32 * sin(j * 5.1 + k)
            tip = x + V(cos(ang), 0, sin(ang)) * reach * (.55 + .65 * ((j * .618 + k * .37) % 1)); tip[1] = .1
            combat.bolt(g, t, x + V(0, .06, 0), tip, 'd8b8ff', .034 * live, .3, 60 + 7 * k + j, flat=True)
        del g.lamps[lit:]                                    # one flash per footing, or the air fills with glow
        g.spark(x + V(0, .25, 0), .36 * live, 'f6ecff', 1.4 * live, 1)
        g.lamps.append((x + V(0, 1.4, 0), 5.5, np.array((.75, .45, 1.0)) * .24 * live))

def steam(g, x, age, k):
    """Water flashed to vapour where the channel went in: a column that climbs and a skirt that rolls outward."""
    if age > 1.5: return
    fade = smooth(.07, .42, age) * (1 - smooth(.7, 1.5, age))
    out = 1 - exp(-age * 5)
    for i in range(7):                                       # the column
        u = i / 6
        sway = V(sin(k * 3.1 + i * 2.2), 0, cos(k * 1.9 + i * 3.4)) * (.25 + .8 * age) * u
        g.steam.append((x + sway + V(0, 1.6 + 4.8 * u * out + 2.6 * age * u, 0), .75 + .7 * u + .9 * age, .80 * fade * (1 - .35 * u)))
    for i in range(9):                                       # the skirt along the water
        ang = i * .698 + k * 1.3
        r = (.9 + 3.2 * out + 1.1 * age) * (.8 + .4 * ((i * .618) % 1))
        g.steam.append((x + V(cos(ang) * r, .25 + .35 * age, sin(ang) * r), .55 + .6 * age, .55 * fade))

def extras(g, t):
    pistol(g, t); slipstream(g, t); launch_burst(g, t)
    pierce_fx(g, t); disc_trail(g, t); throw_burst(g, t); pillar_cut(g, t); charge_fx(g, t)
    paw_tethers(g, t); road_roller(g, t); starburst(g, t); red_charge(g, t); purple_wake(g, t); anticipation(g, t); dust_waves(g, t); sky_clouds(t); punch_through(g, t); homecoming(g, t)
    if 2.02 < t < 2.2:                                       # grit hanging in the frozen instant
        for i in range(90):
            d = unit(V(sin(i * 8.3), sin(i * 2.9), cos(i * 6.1) * .6))
            q = W(0, 2.2) + d * (1.6 + 2.8 * ((i * .618) % 1) + (NOW_[0] - 2.05) * .5)
            if i % 3 == 0: g.geom('stone', q, V(.07, .05, .06), combat.ROCK[i % 5], 6, combat.Z(i) @ combat.Y(i * 2))
            else: g.spark(q, .045, 'fff2e0' if i % 2 else 'bfeaff', 1.3, 1)
    lake_strikes(g, t)
    if 32.6 < t < 34.07:                                     # the orb tears at the lake as it comes
        p = combat.void_center(t)
        for i in range(2, 5):                                # three thin feelers licking at the water
            x = p + V(sin(i * 2.4 + t * 9) * 3.2, 0, cos(i * 3.7 + t * 7) * 2.6); x[1] = .05
            lit = len(g.lamps)
            combat.bolt(g, t, p + (x - p) * .2, x, 'b98cff', .024, .5, i + int(t * 18))
            del g.lamps[lit:]
        for i in range(30):
            a = (t * 2.2 + i * .137) % 1
            q = V(p[0] + a * 4.5 + sin(i) * .6, .15 + 1.7 * sin(pi * a) * ((i * .41) % 1), p[2] + (-1) ** i * (.8 + 2.6 * a))
            g.spark(q, .09 + .2 * a, 'd8c4ff', .55 * (1 - a), 6)
    if 35.22 < t < 36.0:                                     # sky splits around the dome
        for i in range(12):
            ang = i * .5236 + .3; r = 6 + 24 * smooth(35.22, 35.8, t)
            a = W(cos(ang) * r * .45, 4 + 6 * sin(i * 1.7) ** 2, sin(ang) * r * .45)
            b = W(cos(ang) * r, 16 + 9 * sin(i * 2.9) ** 2, sin(ang) * r)
            combat.bolt(g, t, a, b, 'e7c2ff', .11, 2.2, i + int(t * 16))

# ------------------------------------------------------------------ camera
SHOTS = []
def shot(t0, t1, anchor, a, b, fov=(40, 40), roll=(0, 0), look=(0, 0, 0), ease='out', dof=0.):
    SHOTS.append((t0, t1, anchor, V(*a), V(*b), fov, roll, look if callable(look) else V(*look), ease, dof))
R = red; B = blue
def M(t): return (red(t) + blue(t)) / 2
def fixed(x, y, z=0.): return lambda t: W(x, y, z)
def at_time(f, k): return lambda t: f(k)
def lag(f, n=6, span=.32):
    return lambda t: sum(f(t - span * k / (n - 1)) for k in range(n)) / n
def high_low(t0, t1, a, b):
    return lambda t: a + (b - a) * smooth(t0, t1, t)
# the whole world from above the cloud sea, a dive through it, then down to the two of them
_DIVE = ((OPEN, (-70, 74, 150), (0, 12, -40)), (1.30, (-36, 46, 88), (0, 9, -20)), (1.55, (-12, 21, 44), (0, 5, -6)),
         (1.78, (-3.5, 7.0, 22), (0, 2.6, 0)), (2.05, (.4, .7, 11.5), (0, 2.0, 0)))
def _dive(t, part):
    ts = [k[0] for k in _DIVE]; pts = np.array([k[part] for k in _DIVE], float)
    m = np.gradient(pts, ts, axis=0); m[-1] *= .35                      # settles as it arrives
    t = min(max(t, ts[0]), ts[-1]); i = min(max(int(np.searchsorted(ts, t, 'right')) - 1, 0), len(ts) - 2)
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    return ((2 * u ** 3 - 3 * u * u + 1) * pts[i] + (u ** 3 - 2 * u * u + u) * h * m[i]
            + (-2 * u ** 3 + 3 * u * u) * pts[i + 1] + (u ** 3 - u * u) * h * m[i + 1])
shot(0.00, 2.05, lambda t: W(0, 0) + _dive(t, 1), (0, 0, 0), (0, 0, 0), (58, 56), (-.26, .09),
     lambda t: W(0, 0) + _dive(t, 2) - (W(0, 0) + _dive(t, 1)))
shot(2.05, 2.60, fixed(0, 2.2), (2.6, .5, 9.5), (.5, .05, 6.4), (36, 30), (.14, .02), ease='in', dof=.9)
shot(2.60, 2.90, fixed(0, 2.8), (-.3, -1.4, 9), (-1, 1.0, 17), (48, 62), (-.16, .08))
shot(2.90, 3.45, fixed(-2.0, 3.0), (-2, 1.5, 20), (-5, 2.5, 17), (56, 50), (.1, -.04))
# gatling: wind-up, travelling fists, every hit on the face, the finisher
shot(3.45, 4.22, R, (4.6, .3, 4.0), (2.3, -.1, 2.1), (36, 29), (.04, .2), ease='in', dof=1.)
shot(4.22, 4.42, B, (-9, .7, 4.5), (-5, .4, 3.4), (44, 36), (.08, .02))
shot(4.42, 4.95, B, (-2.6, .3, 4.3), (-2.2, .2, 3.9), (40, 37), (-.14, -.1), (-.3, 0, 0))
shot(4.95, 5.45, M, (-1, 2.2, 14), (1, 1.6, 12.5), (48, 46), (.06, .12))
shot(5.45, 5.74, B, (1.4, -.7, 3.8), (.8, -.6, 3.3), (44, 40), (.22, .28), (-.5, .2, 0))
# one arm drawn back, one rubber fist, and down into the valley
shot(5.74, 5.98, R, (-.6, 1.3, 11.5), (-1.6, 1.0, 10.0), (50, 46), (-.10, -.04), (-1.8, .2, 0), ease='in')
shot(5.98, 6.16, lag(B, 2, .03), (1.0, 1.4, 12.5), (1.8, .9, 10.0), (52, 44), (.14, .06), (-2.6, 0, 0))
shot(6.16, 6.52, lag(B, 3, .05), (-6.5, 4.2, 7.5), (-5.0, 5.6, 8.6), (56, 64), (.24, -.10))
shot(6.52, 6.86, fixed(9.2, 1.4, -.6), (5.6, 3.4, 12.5), (4.6, 2.2, 10.5), (56, 50), (-.12, -.04), (-1.2, 1.2, 0))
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
# the road roller, timed in film seconds
def film_shot(T0, T1, anchor, a, b, **kw): shot(story(T0), story(T1), anchor, a, b, **kw)
film_shot(16.00, 16.74, lambda t: W(.4, 3.5 + min(lift(film(t)), 26.) * .32, 0), (-3.5, -1.8, 19), (-4.5, -6.0, 17), fov=(52, 60), roll=(-.1, -.02))
film_shot(16.74, 17.20, R, (3.6, -.7, 2.8), (3.1, -.7, 2.4), fov=(42, 36), roll=(.16, .1), look=(0, .55, 0))
film_shot(17.20, 17.95, lambda t: W(-3.8, 3.0 + fall_height(film(t)) * .82, -1.0), (-4.0, -8.5, 20), (-3.0, -6.0, 17), fov=(56, 50), roll=(-.16, -.06))
film_shot(17.95, 18.40, fixed(-4.8, 3.4, .0), (4.5, -1.6, 13), (3.6, -1.9, 11.5), fov=(62, 68), roll=(.1, .2), look=(0, 2.0, 0))
film_shot(18.40, 18.76, fixed(-4.4, .2, -.4), (-3.6, 5.4, 14), (-2.8, 4.6, 12), fov=(52, 46), roll=(-.1, -.04))
film_shot(18.76, 19.28, fixed(-5.3, -.2, 1.0), (1.6, 3.9, 6.6), (1.0, 3.3, 5.4), fov=(46, 40), roll=(.12, .08), look=(0, .1, .5))
film_shot(19.28, 19.82, fixed(-4.2, 1.5, -.6), (-6.0, 2.6, 12.5), (-4.4, 2.2, 11), fov=(52, 48), roll=(-.14, -.08), look=(0, .5, 0))
film_shot(19.82, 20.20, B, (-3.2, .5, 5.4), (-2.6, .3, 4.6), fov=(44, 40), roll=(.2, .12), look=(.1, -.25, 0))
film_shot(20.20, 20.54, fixed(-5.6, -.3, .9), (-1.4, 5.0, 5.6), (-1.0, 4.2, 4.8), fov=(48, 44), roll=(-.2, -.26))
film_shot(20.54, 20.96, fixed(-4.2, 1.6, -.4), (6.0, 2.6, 11), (8.5, 4.4, 17), fov=(50, 54), roll=(.08, -.04), look=(0, .4, 0))
# the wind shuriken as the red one sees it: off the blue one's head, out to the upper left, then curving round into her
THROW = (21.45, 22.75)                                      # held aloft ... on top of her
RELEASE = 21.70
ARC_LENS = 42
ARC_OFF = V(1.45, .85, .45)                                 # her eye, seen from her centre
PIVOT = blue(21.95) + V(0, 1.1, 0)                   # the view stays on the thrower instead of chasing the blade
_disc_path = combat.disc
def _pov(t):
    eye = red(t) + ARC_OFF; f = unit(PIVOT - eye); r = unit(np.cross(f, UP))
    return eye, f, r, np.cross(r, f)
def _project(t, p):
    eye, f, r, u_ = _pov(t); d = p - eye; th = np.tan(np.radians(ARC_LENS) / 2); z = float(np.dot(d, f))
    return np.array((np.dot(d, r) / (z * th * 16 / 9), np.dot(d, u_) / (z * th), z))
# (time, screen x, screen y, distance): one great loop round the thrower, up, left, under and back at her
ARC_KEYS = [(21.45, *_project(21.45, _disc_path(21.45))), (RELEASE, -.03, .47, 21.5),
            (21.86, -.36, .60, 20.0), (HIT, -.57, .36, 17.5), (22.19, -.76, .10, 16.0), (22.32, -.56, -.34, 14.0),
            (22.47, -.10, -.47, 13.5), (22.61, .23, -.24, 9.5), (22.75, .02, -.02, 3.6)]
def _spline(t):
    ts = [k[0] for k in ARC_KEYS]; v = [np.array(k[1:], float) for k in ARC_KEYS]
    i = min(max(int(np.searchsorted(ts, t, 'right')) - 1, 0), len(ts) - 2)
    def slope(j):
        a, b = max(j - 1, 0), min(j + 1, len(ts) - 1)
        return (v[b] - v[a]) / (ts[b] - ts[a])
    h = ts[i + 1] - ts[i]; x = min(max((t - ts[i]) / h, 0.), 1.)
    return ((2 * x**3 - 3 * x**2 + 1) * v[i] + (x**3 - 2 * x**2 + x) * h * slope(i)
            + (-2 * x**3 + 3 * x**2) * v[i + 1] + (x**3 - x**2) * h * slope(i + 1))
def disc_seen(t):
    eye, f, r, u_ = _pov(t); sx, sy, z = _spline(t); th = np.tan(np.radians(ARC_LENS) / 2)
    return eye + (f + r * (sx * th * 16 / 9) + u_ * (sy * th)) * z
CHARGE = 23.45                                              # her close-up ends and it comes in across the whole gap
def disc_arc(t):
    if t <= THROW[0] or t >= 24.08: return _disc_path(t)
    if t <= THROW[1]: return disc_seen(t)
    if t < CHARGE:                                          # out of frame: its light swells on her
        k = (t - THROW[1]) / (CHARGE - THROW[1])
        return red(t) + V(11.0, 1.0, 1.5) * (1 - k) + V(4.5, .7, 1.0) * k
    x = (t - CHARGE) / (24.08 - CHARGE); e = .62 * x + .38 * x ** 3          # fast, and faster as it arrives
    start = red(CHARGE) + V(18.0, 5.6, -3.0)                                 # high over the blue one, diving in
    return start * (1 - e) + _disc_path(24.08) * e + V(0, -1.6, 2.6) * sin(pi * e)
combat.disc = disc_arc
combat.DISC_SIZE[0] = lambda t: 1 - .24 * window(t, 21.50, 21.75, 22.55, 22.75) * (0 if _insert(t) else 1) - .08 * _insert(t)   # smaller while it flies, so its path reads
INSERT_T = (story(HIT_F - .13), HIT + .09)                  # the close-up of the pillar
def _insert(t): return INSERT_T[0] <= t < INSERT_T[1]
_cut_at = disc_seen(HIT)                                    # where the blade meets the stone, as her eye sees it
_f = unit((_cut_at - (red(HIT) + ARC_OFF)) * V(1, 0, 1)); _r = unit(np.cross(_f, UP))
INS_EYE = _cut_at - _f * 12.5 + _r * 1.0 - UP * 1.9        # low and close, looking up at the stroke against the sky
_view = unit(_cut_at - INS_EYE)
BLADE = unit(-_r - UP * .40)                               # in from the right, out low on the left
_n = unit(np.cross(BLADE, _view)); _n = _n if _n[1] > 0 else -_n
_n = unit(_n - unit(_view * V(1, 0, 1)) * .62)              # the sawn face leans towards us
def _make_wreck(gl, ctx):
    o = world.offset(HIT)
    pillar = rockbreak.Pillar(o + _cut_at, _n, radius=1.75, base=float(world.LOW) - 3.6, above=5.6)
    return rockbreak.Wreck(gl, ctx, pillar, BLADE, _view)
film40.MAKE_WRECK = _make_wreck
film40.WRECK_TIME = lambda t: film(t) - HIT_F if THROW[0] <= t < 24.08 else None
def _pass(a):
    """Distance along the stroke: it bites, hangs for a few frames, then tears through."""
    if a < 0: return 40 * a
    if a < .09: return 7 * a
    return .63 + 46 * (a - .09)
_flying = combat.disc
def disc_cut(t):
    if not _insert(t): return _flying(t)
    near = _view - _n * float(_view @ _n)                    # toward the lens, without leaving the cut
    return _cut_at + BLADE * _pass(film(t) - HIT_F) - unit(near) * 2.0
combat.disc = disc_cut
combat.PLANE[0] = lambda t: _n if _insert(t) else None
combat.SPIN[0] = lambda t: 30. * (film(t) - HIT_F) if _insert(t) else 0.
def pillar_cut(g, t):
    """The stroke of light through the stone, the blade's wake, and the shock as the mass gives way."""
    if not THROW[0] <= t < THROW[1]: return
    a = film(t) - HIT_F
    if not -.14 <= a < .95: return
    eye = camera(t)[0]; c = _cut_at
    view = unit(c - eye); r = unit(np.cross(view, UP)); u_ = np.cross(r, view)
    line = unit(BLADE - view * np.dot(BLADE, view))
    face = np.column_stack((r, u_, -view))
    if _insert(t) and a < .36:                              # the wake of the blade itself
        p = disc_cut(t); back = min(_pass(a) + 5.2, 9.0)
        if back > .2:
            pts = np.array([p - BLADE * back * q for q in np.linspace(0, 1, 20)])
            side = unit(np.cross(BLADE, p - eye)); taper = np.linspace(1, 0, 20) ** .7 + .001
            fade = 1 - smooth(.22, .36, a)
            for shift, wide, col, al in ((0., .95, '1a9cff', .9), (0., .30, 'ffffff', 1.0), (.95, .10, 'bff2ff', .8), (-.95, .10, '5a7dff', .8)):
                g.ribbon(pts + side[None] * (shift * taper)[:, None], np.array([side] * 20), wide * taper, col, al * fade, 71.0 + shift)
    if -.005 <= a < .46:                                    # the white stroke that stays where it went
        grow = smooth(-.005, .045, a); fade = 1 - smooth(.20, .46, a)
        for half, width, col, al in ((9.5, .34, '2fb6ff', .85), (8.5, .09, 'ffffff', 1.0)):
            q = np.linspace(-1, 1, 30)
            pts = np.array([c - view * 2.2 + line * half * (-1 + grow * (x + 1)) for x in q])
            g.ribbon(pts, np.array([np.cross(line, view)] * 30), width * fade * (1 - q ** 2) + .001, col, al * fade, 71.0)
    if 0 <= a < .22:
        fade = 1 - a / .22
        g.spark(c - view * 2.3, 2.2 + 6 * a, 'eaf8ff', 1.7 * fade * fade, 1)
        for i in range(44):                                 # lines bursting from the bite
            ang = i * 2.39996
            d = r * cos(ang) + u_ * sin(ang) * .8
            r0 = 1.6 + a * 26 + (i % 3) * .7
            needle(g, eye, c - view * 2 + d * r0, c - view * 2 + d * (r0 + (1.6 + (i % 5)) * fade), .075 * fade, 'eefaff', fade)
    for start, col, speed_, width in ((0., 'cfeeff', 24., .2), (rockbreak.BURST, 'd6ecff', 17., .2)):
        q = a - start
        if 0 <= q < .2: combat.ring(g, c + u_ * (.9 if start else 0) - view * 1.5, .9 + q * speed_, col, face)
    if 0 <= a < .5:                                         # grit and hot chips flung along the stroke
        for i in range(110):
            ang = i * 1.9 + .3; k = (i * .618) % 1
            v_ = BLADE * (6 + 16 * k) + (r * cos(ang) + u_ * sin(ang)) * (2 + 7 * ((i * .41) % 1)) - view * 3 * ((i * .29) % 1)
            g.launch(c - view * 1.8, v_, a, .03 + .05 * ((i * .29) % 1), 'd8f4ff' if i % 3 == 0 else 'ffb46a', 1.5 * (1 - a / .5), 5)
    if rockbreak.BURST <= a < rockbreak.BURST + .2:
        q = (a - rockbreak.BURST) / .2
        g.spark(c + u_ * 1.2 - view * 2.0, 3.0 + 3 * q, 'd2e8ff', 1.1 * (1 - q), 1)
def disc_trail(g, t):
    """The sweep of light that shows where it has flown, with the wind corkscrewing round it."""
    start = CHARGE if t >= CHARGE else RELEASE
    if not (RELEASE < t < THROW[1] or CHARGE < t < 24.08) or _insert(t): return
    eye = camera(t)[0]
    ages = [k * .0125 for k in range(56) if t - k * .0125 >= start]
    if len(ages) < 3: return
    when = t - np.array(ages)
    pts = np.array([_flying(x) for x in when])              # the flight path alone: the close-up of the cut would make it jump
    u_ = np.linspace(0, 1, len(pts))
    dp = np.gradient(pts, axis=0)
    side = np.cross(dp, eye[None] - pts)
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1e-6)
    near = np.cross(side, dp); near /= np.maximum(np.linalg.norm(near, axis=1)[:, None], 1e-6)
    z = np.linalg.norm(pts - eye, axis=1)                    # the same thickness on screen near or far
    taper = (np.minimum(1, u_ * 8 + .2) * (1 - u_) ** .55 + .001) * np.clip(z / 20, .40, 1.1)
    ramp = smooth(start, start + .10, t)
    if t >= CHARGE: taper = taper * 1.7                      # a fatter wake for the dive
    for shift, wide, col, a in ((0., .95, '1a9cff', .95), (0., .32, 'ffffff', .9), (1.15, .13, 'bff2ff', .7), (-1.15, .13, '3a8bff', .7)):
        g.ribbon(pts + side * (shift * taper)[:, None], side, wide * taper, col, a * ramp, shift * 9 + 3)
    turn = when * 17.                                        # the twist is fixed in the air, so it reads as spin
    swell = np.minimum(1, u_ * 4) * taper * (1.5 + 1.1 * u_)
    for j, col in enumerate(('eafcff', '4fb4ff', '9a7dff')):
        ph = turn + j * 2 * pi / 3
        off = side * np.cos(ph)[:, None] + near * np.sin(ph)[:, None]
        gust = np.clip(np.sin(when * 11. + j * 2.1) * .75 + .55, 0, 1)   # torn into streaks of wind, not a wire coil
        g.ribbon(pts + off * swell[:, None], side, .34 * taper * gust + 1e-4, col, .6 * a * ramp, j * 13 + 7)
def charge_fx(g, t):
    """The last run at her: the wind rising in her close-up, then the air breaking along the blade's way in."""
    if 22.85 <= t < CHARGE:
        eye = camera(t)[0]; k = smooth(22.85, CHARGE, t)
        flow = unit(V(-1, -.04, -.16)); a_ = unit(np.cross(flow, UP)); b_ = np.cross(a_, flow)
        for i in range(int(8 + 46 * k)):
            h1, h2, h3 = (i * .618) % 1, (i * .414) % 1, (i * .732) % 1
            ang = i * 2.39996; rad = 1.5 + 2.8 * h1
            u = (t * (3.0 + 2.5 * h2) + h3) % 1
            p = red(t) + (a_ * cos(ang) + b_ * sin(ang)) * rad + flow * (u - .5) * 13
            needle(g, eye, p, p + flow * (1.2 + 2.4 * k), .032 + .055 * k * h2, 'bfeaff' if i % 3 else 'ffffff', (.45 + .55 * k) * sin(pi * u))
        return
    if not CHARGE <= t < 24.08: return
    eye = camera(t)[0]; p = disc_arc(t)
    way = unit(disc_arc(min(t + .012, 24.079)) - disc_arc(max(t - .012, CHARGE)))
    a_ = unit(np.cross(way, UP)); b_ = np.cross(a_, way)
    face = np.column_stack((a_, b_, way))
    for when, size in ((23.47, 1.5), (23.66, 1.2), (23.84, 1.0)):            # it punches through the air, ring after ring
        q = t - when
        if 0 <= q < .2: combat.ring(g, disc_arc(when), .9 + q * 15 * size, 'ffffff' if when < 23.6 else '8fe8ff', face)
    k = smooth(CHARGE, CHARGE + .08, t)
    for i in range(46):                                                      # air torn back off it
        h1, h2 = (i * .618) % 1, (i * .414) % 1
        ang = i * 2.39996; rad = 1.1 + 2.6 * h1
        u = (t * (7 + 5 * h2) + i * .732) % 1
        q = p + (a_ * cos(ang) + b_ * sin(ang)) * rad - way * (u * 9 - 1.5)
        needle(g, eye, q, q - way * (1.4 + 3.0 * h2), .022 + .035 * h2, 'dff6ff' if i % 3 else '5fc8ff', k * sin(pi * u))
    for j in range(16):                                                      # grit and water thrown off the ground under it
        when = CHARGE + j * .038; age = t - when
        if not 0 <= age < .45: continue
        base = combat.lake(disc_arc(when))
        for i in range(12):
            ang = i * .5236 + j
            v_ = V(cos(ang) * (2 + i % 4), 4 + 5 * ((i * .618 + j * .31) % 1), sin(ang) * (2 + i % 3)) + way * V(1, 0, 1) * 4
            g.launch(base, v_, age, .05 + .07 * ((i * .29) % 1), 'd8f4ff' if i % 3 else '8fb8d8', 1.3 * (1 - age / .45), 5)
def charge_shake(t):
    if t < CHARGE: amp = .035 * smooth(23.0, CHARGE, t)
    else: amp = .05 + .22 * smooth(CHARGE, 24.08, t) ** 2
    return V(0, sin(t * 131), cos(t * 97)) * amp
def throw_burst(g, t):
    """The air breaks where it leaves her: rings, a flash and lines thrown outwards."""
    a = t - RELEASE
    if not -.02 <= a < .42: return
    eye = camera(t)[0]; p = disc_seen(RELEASE)
    f = unit(p - eye); r = unit(np.cross(f, UP)); u_ = np.cross(r, f)
    face = np.column_stack((r, u_, -f))                      # the rings face the lens
    fade = 1 - smooth(.10, .42, a)
    for j, (delay, col) in enumerate(((0., 'ffffff'), (.06, '7fe6ff'), (.13, 'ffffff'))):
        if delay < a < delay + .17:                          # gone before they can cross the whole frame
            combat.ring(g, p + f * .5 * j, .8 + (a - delay) * (20 - 4 * j), col, face)
    g.spark(p, 2.0 + 14 * max(a, 0), 'e6fbff', 1.6 * exp(-max(a, 0) * 14), 1)
    if 0 <= a < .2:
        for i in range(34):
            ang = i * 2.39996
            d = r * cos(ang) + u_ * sin(ang)
            r0 = 1.6 + a * 34 + (i % 3) * .5
            needle(g, eye, p + d * r0, p + d * (r0 + (2.6 + (i % 4)) * (1 - a * 5)), .09 * (1 - a * 5), 'dff8ff', 1 - a * 5)
def throw_shake(t):
    a = t - RELEASE
    jolt = V(0, 0, 0)
    if 0 <= a < .35: jolt = V(0, sin(a * 95), cos(a * 77)) * .55 * exp(-a * 11)
    return jolt

# off the roller, punched across the map, chased, and the wind shuriken seen through her eyes
shot(17.96, 18.22, lag(R, 4, .06), (3.6, -2.2, 9.5), (2.8, -1.6, 8.0), (56, 48), (.14, .02), (0, .5, 0))
shot(18.22, 18.52, fixed(-7.0, 6.6, .2), (1.2, .2, 11.5), (.4, .1, 9.0), (50, 42), (-.15, -.09))
shot(18.52, 19.05, R, (1.5, .8, 4.8), (2.6, 1.3, 7.0), (72, 60), (.20, .05), (-1.6, 0, 0), ease='out')
shot(19.05, 19.95, R, (2.2, 1.0, 14.5), (-.8, .6, 12.5), (48, 42), (-.08, .05), (0, .15, 0))
shot(19.95, 21.05, B, (5.6, 1.5, 7.2), (4.8, 1.2, 6.6), (44, 40), (.07, -.05), (-9.0, -.1, -1.0))
shot(21.05, 21.45, B, (-4.6, -1.7, 4.6), (-3.6, -1.1, 3.8), (50, 44), (.22, .10), (0, 1.0, 0))
def _follow(t):
    """Her eyes go after the blade a little, so the loop swings the whole view."""
    w = window(t, RELEASE, RELEASE + .2, 22.55, 22.75)
    near = V(0, sin(t * 140), cos(t * 113)) * .16 * smooth(22.5, 22.75, t)        # the lens shudders as it closes in
    return PIVOT - red(t) + (disc_seen(t) - PIVOT) * .16 * w + throw_shake(t) + near
shot(21.45, INSERT_T[0], R, tuple(ARC_OFF), tuple(ARC_OFF), (ARC_LENS + 2, ARC_LENS - 3), (.10, -.06), _follow)
def _ins_shake(t):
    a = film(t) - HIT_F; j = V(0, 0, 0)
    for start, amp, decay in ((0., .34, 9), (rockbreak.BURST, .22, 7)):
        b = a - start
        if b >= 0: j = j + (UP * sin(b * 93) + _r * cos(b * 71)) * amp * exp(-b * decay)
    return j
def _ins_cam(t):
    k = smooth(HIT_F - .13, HIT_F + INSERT, film(t))
    return INS_EYE + _view * 1.7 * k - UP * .2 * k + _ins_shake(t)
def _ins_look(t):
    k = smooth(HIT_F + .25, HIT_F + INSERT, film(t))
    return _cut_at + UP * (1.1 + .3 * k) - _r * .8 * k + _ins_shake(t) * 1.4
shot(INSERT_T[0], INSERT_T[1], _ins_cam, (0, 0, 0), (0, 0, 0), (50, 45), (-.15, -.05), lambda t: _ins_look(t) - _ins_cam(t))
shot(HIT + .09, THROW[1], R, tuple(ARC_OFF), tuple(ARC_OFF), (ARC_LENS - 3, ARC_LENS - 6), (-.02, .15), _follow)
shot(22.75, 23.45, R, (3.4, 1.7, 4.8), (1.8, .3, 2.2), (38, 28), (.02, .2), charge_shake, ease='in', dof=1.)
combat.HIDE_DISC[0] = lambda t: THROW[1] <= t < 23.45        # her close-up is hers alone
shot(23.45, 24.08, R, (-4.4, 1.2, 4.6), (-3.6, .9, 4.0), (48, 44), (-.08, -.14), lambda t: V(2.6, 0, 0) + charge_shake(t))
shot(24.08, 24.55, lambda t: combat.disc(t), (-3, .6, 8), (-1.8, .4, 7), (44, 40), (.2, .3), (-1, 0, 0))
shot(24.55, 24.968, lambda t: combat.disc(t), (-4.6, -1.8, 4.6), (-3.6, -1.4, 4), (46, 40), (-.26, -.16), (-1, 0, 0))
# under the drawn frame of the last stroke the lens springs back, so that the two halves and the burst are seen whole
shot(24.968, combat.CORE_BURST, lambda t: combat.disc(t), (-5.0, -.6, 9.2), (-4.7, -.5, 8.4), (40, 35), (-.20, -.12), (-.7, 0, 0))
shot(combat.CORE_BURST, 25.31, M, (0, 2, 19), (0, 1.5, 16), (50, 46), (0, .08))
# starburst: a new angle every second blow
# Starburst: two sweeping angles while the cuts pour in, then the sixteenth
film_shot(26.92 + D, 27.44 + D, lag(M, 4, .2), (-1.8, .3, 8.4), (.6, .1, 6.8), fov=(46, 42), roll=(.16, -.06))
film_shot(27.44 + D, 27.90 + D, lag(M, 4, .2), (2.4, -2.4, 8.4), (-.4, -2.0, 7.4), fov=(52, 46), roll=(-.14, -.26))
film_shot(27.90 + D, 28.36 + D, B, (-3.0, .4, 6.4), (-4.0, 1.0, 8.6), fov=(46, 56), roll=(.2, .08))
# smashed through three mountains
film_shot(28.36 + D, 29.44 + D, B, (-3.4, .6, 14.0), (-1.4, .2, 12.5), fov=(58, 62), roll=(-.12, .08), look=(1.8, .2, 0))
film_shot(29.44 + D, 29.86 + D, fixed(50.5, 14.6, -2.0), (10.5, -.6, 8.0), (8.0, .2, 6.8), fov=(58, 50), roll=(.18, .06), look=(-3.0, .2, 0))
shot(story(29.86 + D), 30.45, at_time(B, 30.6), (-8.4, 5.6, 8.6), (-6.0, 4.2, 6.2), (40, 34), (-.16, -.08))
shot(30.45, 31.60, B, (-6.4, -.8, 6.4), (-5.0, -.4, 5.6), (46, 42), (.1, -.06), (-1, 0, 0))
shot(31.60, 32.50, B, (-6.0, .2, 4.4), (-2.9, 0, 2.2), (42, 30), (0, .18), (-1.1, 0, .2), ease='in', dof=.8)
shot(32.50, 32.82, R, (3.0, .2, 2.8), (2.4, .2, 2.2), (34, 29), (-.14, -.2))
shot(32.82, 33.12, fixed(36, 10.0, 0), (-5, 4.0, 24), (-9, 1.5, 20), fov=(56, 52), roll=(-.12, .06))       # it tears the mountains apart
FACE, ACROSS = V(sin(.82), 0, cos(.82)), V(cos(.82), 0, -sin(.82))
def eye_point(t):
    "Between her eyes at first, then closing in on one of them."
    u = smooth(EYE[0] + .08, EYE[1] - .12, t)
    return red(t) + FACE * .93 + ACROSS * .31 * u + UP * .02
shot(EYE[0], EYE[1], eye_point, FACE * 1.9, FACE * 1.7, fov=(28, 14), roll=(.06, -.02))
shot(33.66, 33.86, lag(R, 3, .05), (-6.0, 2.0, 3.6), (-4.4, 1.3, 2.8), fov=(54, 66), roll=(.1, .24), look=(6.0, 1.0, 0))  # red charges
shot(33.86, 34.07, fixed(0, 3.6), (-1, -1.6, 15), (0, -.8, 10.5), fov=(54, 42), roll=(-.08, .06))
shot(34.07, 34.55, lambda t: cutpoint(15, t), (-1.6, -.5, 5.8), (-1.2, -.4, 5), (44, 40), (.22, .14))
shot(34.55, 35.22, fixed(1, 3.6), (-3, 1, 13), (3, .6, 12), (46, 44), (-.16, .1))
shot(35.22, 35.98, fixed(1, 4), (4, 20, 30), (-2, 34, 52), (50, 58), (.1, -.02))
# afterwards: cold, quiet, a slow rise
DIP = ground.height(W0[0] - .6, .3, 37., W0)
shot(35.98, 36.50, fixed(-.6, 1.0 + DIP), (-4, 2.0, 6.5), (-2.4, 2.1, 7.6), (36, 38), (.08, .02), dof=.7)
shot(36.50, 40.01, fixed(-1.9, 1.5 + DIP, .8), (.2, 1.5, 8.4), (.4, 2.9, 10.4), (40, 40), dof=.65)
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
    eye = base + a * (1 - e) + b * e; at = base + (look(holds(t)) if callable(look) else look)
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
    slime.VIEW[0] = camera(NOW_[0])[0]
    if t < 35.98:
        g, eye, at, lens, bank, focus, ap = _stage(t)
    else:
        g, focus, ap = aftermath(t), 1., 1.
    now = story(film40.NOW); NOW_[0] = now
    burst(g, t); debris_splash(g, t); extras(g, t); guardian_punch(g, t); cloud_intake(g, t)
    g.splashes[:] = [s_ for s_ in g.splashes if over_water(s_[0], t)]      # water flies only where there is water
    eye, at, lens, bank = camera(now)
    s = next((s for s in SHOTS if s[0] <= now < s[1]), SHOTS[-1])
    film40.LOOK.clear(); film40.LOOK.update(atmosphere(now), dof=s[9])
    return g, eye, at, lens, bank, focus, ap
combat.stage = stage
combat.CUTS = [(s[0],) for s in SHOTS] + [(37.73 + Z,)]      # the jump into the quiet ending is a cut too

# ------------------------------------------------------------------ film hooks
# the air punch and the mountain have shorter freezes, so the flight between them is still seen
film40.OCCLUDERS[:] = [(19.30, -13.0, 7.0, 2.6, 12.), (19.74, -12.9, 7.4, 2.0, 10.), (20.34, -7.8, 3.0, 1.2, 12.), (20.78, -8.2, 4.7, 1.2, 11.)]
film40.HOLDS = [(h['t'] + .034, {18.40: .11, 18.96: .12, 24.87: .035, 24.94: .03}.get(h['t'], .03 if 29.2 < h['t'] < 30.1 else HOLD[h['level']])) for h in HITS if h['level'] > 1 and not STOPPED[0] < h['t'] < STOPPED[1] and h['t'] not in CUTS3[1:] and h['t'] != 2.05]
film40.WARP = warp
film40.CALM = lambda t: .2 if EYE[0] <= story(t) < EYE[1] else 1.     # the eye close-up stays sharp
film40.REACTIONS = reactions
film40.STILLNESS = lambda t: STOPPED[0] if STOPPED[0] < t < STOPPED[1] else t
film40.MOUNTAINS = MOUNTAINS + LOW
film40.FILM = film
film40.WORLD_SPEED = lambda t: float(np.linalg.norm(world_speed(t)))
film40.BLASTS = [((*W(*p), k), r) for p, k, r in zip(PEAKS, PIERCE, (8.0, 8.0, 8.5))]
def passing(x):
    """When Hollow Purple reaches a given distance from the centre."""
    for k in np.arange(32.82, 34.07, 1 / 120):
        if combat.void_center(float(k))[0] - W0[0] <= x: return float(k)
    return 34.07
PASS = [passing(x) for x in (40.5, 29.5, 22.0)]
film40.BLASTS += [((*combat.void_center(k), film(k)), 9.0) for k in PASS]                  # the last one is the island's edge
# the stroke through the core flashes its drawn frame once only, so that the split after it is seen in full
film40.IMPACTS = [(film(24.974), h['ink'], 1) if h['t'] == 24.94 else (film(h['t']), h['ink']) for h in HITS if h['ink']] + [(FINAL, GOLDINK)]
film40.SHOCKS = ([(film(h['t']), (0, .012, .026, .055)[h['level']]) for h in HITS if h['level'] > 1] + [(14.77, .06), (FLOOR_T, .06)]
                 + [(k, .014) for k in MUDA[::2]] + [(FINAL, .05), (28.22 + D, .045)] + [(k, .035) for k in PIERCE])
film40.RUSH = [(film(RELEASE), .04)] + [(film(h['t']), (0, .012, .034, .075)[h['level']]) for h in HITS] + [(k, .014) for k in MUDA] + [(FINAL, .07)]
film40.SETTLE = [max(film(h['t']) for h in HITS)]
film40.RUSH += [(film(22.19), .03), (HIT_F, .035), (film(22.66), .04), (film(23.46), .035), (film(23.62), .045)]
film40.IMPACTS += [(HIT_F, (.55, .86, 1.15))]
film40.SHOCKS += [(HIT_F + .07, .05), (HIT_F + rockbreak.BURST, .03)]
film40.SHOCKS += [(film(combat.CORE_CUT), .03), (film(combat.CORE_BURST), .05)]

# ------------------------------------------------------------------ sound
SR = 48000
def soundtrack(out='mix.wav'):
    rng = np.random.default_rng(5)
    LEN = SR * 43
    bus = np.zeros((LEN, 2))
    def put(at, x, pan=0.):
        i = int(screen(film(at)) * SR); n = min(len(bus) - i, len(x))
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
    whoosh(st(LEAP), .5, 1.6, .2, 6000); thump(st(LEAP), .6, .2, 52); clang(st(GRAB), .35, 0, 880); rumble(st(GRAB), .6, .6)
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
    thump(st(28.22 + D), 1.4, 0, 30); clang(st(28.22 + D), 1.0, 0, 760); whoosh(st(28.3 + D), .35, 1.8, .2, 7000)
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
    whoosh(OPEN, 1.0, 1.6, 0, 3400); rumble(OPEN, 1.1, .5); whoosh(OPEN + .4, .55, 1.1, 0, 7000)      # the dive
    for a, b, who in FLIGHTS[:-1]:
        whoosh(a + .03, max(b - a - .06, .2), 1.25, -.3 if who == 0 else .3, 5200)
    for k, x, z in CROSS:
        if k < 35: whoosh(k - .08, .34, 1.3, 0, 8000); thump(k, .5, 0, 48)
    for j, k in enumerate((37.72, 37.90, 38.05, 38.19)): clang(k, .08, .25 * (-1) ** j, 1400 + 260 * j)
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
    thump(st(18.40), 1.4, 0, 30); clang(st(18.40), .5, 0, 180)                               # the punch in mid air
    whoosh(st(18.54), .4, 2.0, -.4, 8000)
    thump(18.40, 1.3, -.2, 26); rumble(18.41, 1.3, 1.3)
    whoosh(18.5, 2.9, 1.1, -.2, 3200); rumble(18.5, 2.8, .45)                              # wind of the chase
    for k in (19.28, 19.68, 20.30, 20.72): whoosh(k - .09, .22, 2.2, .5, 5200); thump(k, .35, .4, 40)   # rocks flashing by
    whoosh(RELEASE - .06, .4, 2.4, 1.0, 4200); thump(RELEASE, .7, .7, 46); whoosh(22.20, .5, 2.2, -.8, 5200); whoosh(22.7, .7, 2.0, .6, 3000)   # release, the turn, the dive
    whoosh(22.62, .2, 3.2, 0, 9000); thump(23.46, .7, .5, 48)                          # it rips past the lens, then in from far off
    q = tm(.68); u = q / .68                                                           # a roar rising all the way to her swords
    put(CHARGE, (noise(q, 300, 7000) * .22 + tone(q, 110 + 480 * u ** 2.2) * .13) * (.15 + u ** 2) * np.clip((.68 - q) * 30, 0, 1) * 2.0, .4)
    def when(a): return story(HIT_F + a)                                              # the pillar: the stroke, the grind, the burst
    whoosh(when(-.2), .26, 3.0, -.2, 9000); clang(when(0.), 1.0, .1, 2900); clang(when(.01), .7, -.1, 1870); thump(when(0.), 1.3, 0, 40)
    rumble(when(.09), .5, 1.0); thump(when(rockbreak.BURST), 1.45, -.2, 27); clang(when(rockbreak.BURST), .45, -.3, 140)
    rumble(when(rockbreak.BURST), 1.3, 1.35); rubble_(when(rockbreak.BURST + .02), 1.5, -.3); rubble_(when(rockbreak.BURST + .45), .9, -.4)
    whoosh(5.76, .24, 1.2, -.3, 1800); thump(6.02, 1.5, .2, 28); whoosh(6.12, .7, 1.8, .4, 6000)       # the rubber pistol
    for k in (21.9,): rumble(k, .7, .8); whoosh(k - .1, .5, 1.1, -.3, 2400)
    clang(EYE[0], .3, 0, 2400); thump(EYE[0] + .1, .5, 0, 40); thump(EYE[0] + .36, .7, 0, 40)     # heartbeats
    for j in range(5): clang(15.0 + .45 * j, .2, .3 * (-1) ** j, 3100)                 # clock
    for a, d, hz, v in ((19.4, 2.5, 190, .3), (22.2, 2.6, 260, .3), (30.1, 2.4, 110, .35), (32.45, 1.6, 72, .6), (34.2, 1.0, 95, .6)):
        t = tm(d); u = t / d
        put(a, (tone(t, hz * (1 + .5 * u)) * .5 + tone(t, hz * 2.02 * (1 + .5 * u)) * .25 + noise(t, 200, 3000) * .12) * np.sin(pi * u) ** .7 * (.75 + .25 * np.sin(2 * pi * 17 * t)) * v)
    def load(name, ch):
        with wave.open(str(ROOT / name)) as f:
            return np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, ch) / 32768.0
    score = np.zeros((LEN, 2)); _s = load('score.wav', 2); a = int(round(OPEN * SR))      # the music starts with the picture
    n = min(len(_s), LEN - a); score[a:a + n] = _s[:n]
    src = load('shouts.wav', 1)[:, 0]; voice = np.zeros(LEN)
    n = int(16.90 * SR); voice[:n] = src[:n]; voice[n - 4800:n] *= np.linspace(1, 0, 4800)
    i, j, k = int(6.45 * SR), int(7.95 * SR), int(7.45 * SR)                  # the shadow clone call waits for the clones
    call = voice[i:j].copy(); voice[i:j] = 0; voice[k:k + j - i] = call
    for a, b, at in ((19.85, 22.20, film(19.56)),):   # later calls, placed on the picture
        i, j, k = int(a * SR), int(b * SR), int(screen(at) * SR); voice[k:k + j - i] = src[i:j]
    for t, hz, p in ((36.3, 587, -.3), (37.1, 784, .3), (38.3, 880, -.1), (38.75, 1175, .2), (39.2, 988, 0)):
        clang(t, .09, p, hz)
    call = load('starburst.wav', 1)[:, 0]; a = int((film(22.75) + .04) * SR)      # the Starburst call has its own clip
    voice[a:a + len(call)] = call * 1.3
    if (ROOT / 'roller.wav').exists():                     # road-roller line and the barrage of shouts
        line = load('roller.wav', 1)[:, 0]; a = int(16.72 * SR); n = min(len(line), len(voice) - a)
        voice[a - 4800:a] *= np.linspace(1, 0, 4800); voice[a:int(21.05 * SR)] = 0       # nothing else talks over it
        voice[a:a + n] = line[:n]
    def place(x, at):                                      # a shout dropped onto the picture at this video second
        x = x.copy(); r = min(480, len(x) // 4); x[:r] *= np.linspace(0, 1, r); x[-r:] *= np.linspace(1, 0, r)
        k = int(at * SR); n = min(len(x), len(voice) - k); voice[k:k + n] = x[:n]
    # Hollow Purple, phrase by phrase: each word lands on what it names
    for name, at in (('gojo1.wav', film(30.11) - .05),         # "Lapse: Blue"    - "Blue" lands as the blue orb fills out
                     ('gojo2.wav', film(30.94) + .20),         # "Reversal: Red"  - "Red" lands on the red orb
                     ('gojo3.wav', 33.95 + Z),         # "Hollow ..."     - the two have become one
                     ('gojo4.wav', 34.50 + Z)):        # "... Purple"     - it flies at her
        place(load(name, 1)[:, 0], at)
    cry = load('wryyy.wav', 1)[:, 0][:int(1.62 * SR)].copy()           # the guardian's cry over the punch
    cry[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR))
    place(cry * (.92 / max(np.abs(cry).max(), 1e-4)), 21.03)
    bus *= .108 / max(bus.std(), 1e-4); score *= .21 / max(score.std(), 1e-4)
    env = np.sqrt(np.convolve(voice ** 2, np.ones(4800) / 4800, 'same'))
    duck = 1 - .45 * np.clip(env * 10, 0, 1)
    hit = np.sqrt(np.convolve(bus.mean(1) ** 2, np.ones(4800) / 4800, 'same'))       # big blows push the music down a little
    under = (1 - .38 * np.clip(env * 10, 0, 1)) * (1 - .2 * np.clip((hit - .15) / .25, 0, 1))
    x = np.arange(len(bus)) / SR
    hush = 1 - .8 * np.clip((x - 2.07) / .04, 0, 1) * np.clip((2.60 - x) / .02, 0, 1) - .9 * np.clip((x - 14.77) / .05, 0, 1) * np.clip((16.55 - x) / .05, 0, 1) - .85 * np.clip((x - film(33.85)) / .08, 0, 1) * np.clip((film(34.06) - x) / .01, 0, 1)
    for s0, s1 in ((21.03, 22.65), (film(22.75), film(22.75) + 3.3)):        # the two quieter calls get more room
        under *= 1 - .35 * np.clip((x - s0) / .1, 0, 1) * np.clip((s1 - x) / .2, 0, 1)
    mix = .62 * np.tanh((bus * (duck * .5 + .5)[:, None] + score * (under * hush)[:, None] + voice[:, None] * 1.15) * 1.15)
    mix *= (np.clip((40 + OPEN - x) * 2, 0, 1) * np.clip((x - OPEN) * 54, 0, 1))[:, None]
    mix = mix[int(round(OPEN * SR)):][:SR * 40]
    with wave.open(str(ROOT / out), 'wb') as f:
        f.setparams((2, 2, SR, len(mix), 'NONE', 'NONE')); f.writeframes((mix * 32767).astype('<i2').tobytes())

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--still', type=float, nargs='+'); ap.add_argument('--range', type=float, nargs=2)
    ap.add_argument('--ss', type=int, default=1, help='sub-frames averaged into each frame (temporal supersampling)')
    ap.add_argument('--out', default='fight.mp4'); ap.add_argument('--audio', action='store_true')
    o = ap.parse_args()
    if o.audio:
        soundtrack(); sys.exit()
    from PIL import Image
    film40.DUMP_SHIFT = OPEN
    app = film40.Theatre()
    def blended(t, ss):
        """One film frame at t seconds; with ss > 1, the average over a 180 degree shutter."""
        base = app.frame40(unscreen(t))
        if ss <= 1: return base.tobytes()
        end = t + .5 / FPS
        now, later = film40.WARP(unscreen(t)), film40.WARP(unscreen(end))
        hard = (any(now - 1e-6 < c[0] <= later for c in combat.CUTS)          # never blend across a cut
                or any(0 <= film40.drawing(unscreen(t), w) < 3 for w, *_ in film40.IMPACTS))   # or a drawn frame
        if hard: return base.tobytes()
        total = np.asarray(base, dtype=np.uint16).copy()
        for k in range(1, ss):
            total += np.asarray(app.frame40(unscreen(t + .5 / FPS * k / ss)), dtype=np.uint16)
        return ((total + ss // 2) // ss).astype(np.uint8).tobytes()
    if o.still:
        (ROOT / 'qa').mkdir(exist_ok=True)
        seen = {}                                            # picture -> the moment that drew it first
        sidecar = ROOT / 'qa' / 'still_ss.txt'               # to check motion blur: stills blended like the film's frames
        ss = int(sidecar.read_text()) if sidecar.exists() else 1
        for t in o.still:
            img = app.frame40(unscreen(t)) if ss == 1 else Image.frombytes('RGB', SIZE, blended(t, ss))
            key = img.tobytes()
            if seen.setdefault(key, t) != t:
                print('warning: %.3f s came out identical to %.3f s (the graphics driver may have stopped drawing)' % (t, seen[key]), flush=True)
            img.save(ROOT / 'qa' / ('t%05d%s.png' % (round(t * 100), os.environ.get('DUEL_TAG', ''))))
    else:


        from slime import iof
        a, b = o.range or (0, 40)
        enc = subprocess.Popen([shutil.which('ffmpeg') or iof.get_ffmpeg_exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % SIZE,
                                '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', o.out], stdin=subprocess.PIPE)
        first, last = round(a * FPS), round(b * FPS)
        before, held, stuck = None, 0, []
        for i in range(first, last):
            frame = blended(i / FPS, o.ss)
            held = held + 1 if frame == before else 0
            if held == FPS // 2: stuck.append((i - held) / FPS)   # half a second without any change
            before = frame
            enc.stdin.write(frame)
            if (i - first) % 30 == 0: print('frame %d / %d' % (i - first, last - first), flush=True)
        enc.stdin.close(); assert enc.wait() == 0
        if stuck:
            print('warning: the picture stayed frozen from %s s; watch those moments, and render again if they are wrong'
                  % ', '.join('%.2f' % t for t in stuck), flush=True)
