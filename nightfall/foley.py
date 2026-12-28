"""Sound for the film: effects synthesised here, music (score.py), then echo, the silences and the final mix. No voices.
Writes out/mix.wav plus the two stems out/stem_music.wav, out/stem_effects.wav (48 kHz stereo)."""
import wave
from pathlib import Path
import numpy as np
import score as music_
import real

SR, END = 48000, 40.
OUT = Path(__file__).resolve().parent / 'out'
rng = np.random.default_rng(2027)
bus = np.zeros((int(SR * (END + 3)), 2)); inn = np.zeros_like(bus)      # what happens before the first blow and after the flight; what happens in between
CUES = []
T = lambda d: np.arange(int(d * SR)) / SR


def true(at): return 4.02 <= at < 35.94                                 # the stretch without a score: sounds from real.py


def put(at, y, pan=0., gain=1., name=None):
    i = int(at * SR)
    y = y[:len(bus) - i] * gain
    n = np.linspace(*pan, len(y)) if isinstance(pan, tuple) else pan
    a = (np.clip(n, -1, 1) + 1) * np.pi / 4
    b = inn if true(at) else bus; b[i:i + len(y), 0] += y * np.cos(a); b[i:i + len(y), 1] += y * np.sin(a)
    if name:
        CUES.append((at, name))


def band(d, lo, hi, slope=1.):
    """Noise shaped in the frequency domain between lo and hi Hz."""
    n = int(d * SR); f = np.fft.rfftfreq(n, 1 / SR)
    m = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4) / np.maximum(f, 30) ** (slope / 2)
    y = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * m, n)
    return y / (np.abs(y).max() + 1e-9)


def swept(d, f0, f1, width=.5, peak=.5):
    """Whoosh: noise blocks whose centre frequency glides from f0 to f1."""
    n = int(d * SR); y = np.zeros(n); k = max(int(d / .03), 4); w = 2 * n // k
    for i in range(k + 1):
        u = i / k; f = f0 * (f1 / f0) ** u
        c = band((w + .5) / SR, f * (1 - width * .5), f * (1 + width)) * np.hanning(w)
        a = max(i * n // k - w // 2, 0); b = min(a + w, n)
        y[a:b] += c[:b - a]
    t = np.linspace(0, 1, n)
    return y * np.where(t < peak, t / peak, (1 - t) / (1 - peak)) ** 1.6


def thump(d, f0, f1, decay):
    t = T(d); f = f1 + (f0 - f1) * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay) * np.minimum(t * 900, 1)


STRUCK = ((4.0, 'deep'), (5.90, 'gel'), (6.12, 'stone'), (6.51, 'crack'), (6.98, 'ground'), (14.12, 'hollow'), (14.71, 'stone'), (15.30, 'ground'), (15.96, 'hollow'), (17.72, 'brick'), (18.70, 'deep'), (18.86, 'brick'), (19.00, 'hollow'), (19.09, 'stone'), (19.155, 'metal'), (20.26, 'ground'), (21.20, 'deep'),
          (23.70, 'stone'), (23.79, 'hollow'), (23.88, 'brick'), (23.97, 'metal'), (24.30, 'metal'), (25.04, 'gel'), (25.55, 'ground'), (27.60, 'crack'), (28.07, 'metal'), (28.20, 'brick'), (31.32, 'crack'), (33.65, 'deep'), (34.225, 'hollow'), (34.80, 'stone'), (35.375, 'ground'))


# What carries the blow: (Hz, width, strength) of the thing that rings, and how fast it dies. The burst and the released force take the same colour as the contact.
TINT = {'gel': (((70, 40, 1.), (260, 160, 1.), (620, 260, .5)), 5.5), 'stone': (((180, 90, 1.), (420, 160, .8), (900, 300, .5)), 4.), 'crack': (((2400, 1500, 1.), (5200, 2500, .7), (130, 60, .45)), 9.), 'ground': (((38, 22, 1.5), (75, 40, 1.)), 1.2),
        'hollow': (((96, 14, 1.4), (191, 24, 1.), (335, 45, .7)), 2.4), 'metal': (((173, 9, 1.3), (411, 14, 1.), (688, 20, .9), (1190, 35, .7), (62, 25, .7)), 1.8), 'brick': (((640, 350, 1.), (1500, 700, .8), (105, 50, .7)), 7.), 'deep': (((30, 18, 1.7), (58, 30, 1.2), (240, 150, .4)), .9)}


def tint(at, y):
    near = min(STRUCK, key=lambda q: abs(q[0] - at)); modes, z = TINT[near[1] if abs(near[0] - at) < .35 else rng.choice(list(TINT))]; t = np.arange(len(y)) / SR; c = real.through(y, modes) * np.exp(-t * z); m = min(len(y), int(.35 * SR))
    c *= np.sqrt((y[:m] ** 2).mean() / ((c[:m] ** 2).mean() + 1e-12)); return .82 * c + .18 * y * np.exp(-t * z)


def hit(at, k=1., pan=0., heavy=False, name='hit'):
    """Body blow: air snap, cloth slap, low body, wet slime squash."""
    if true(at): put(at, real.body(rng, heavy, min(STRUCK, key=lambda q: abs(q[0] - at))[1]), pan, .95 * k, name); put(at + .03, real.stones(rng, .35, 14 if heavy else 5, .6), pan, .16 * k); return
    t = T(.5)
    put(at, thump(.8 if heavy else .4, 150 if heavy else 190, 38 if heavy else 62, 6.5 if heavy else 12), pan, 1.0 * k, name)
    put(at, band(.5, 500, 5200) * np.exp(-t * 46), pan, .62 * k)
    put(at + .004, band(.5, 150, 1100) * np.exp(-t * 20), pan, .60 * k)
    wob = np.sin(2 * np.pi * np.cumsum(330 - 190 * np.minimum(t * 4, 1) + 60 * np.sin(t * 95)) / SR) * np.exp(-t * 15)
    put(at + .018, wob * (1 + .5 * band(.5, 200, 1800)), pan, .20 * k)
    if heavy:
        put(at, band(1.2, 28, 150) * np.exp(-T(1.2) * 4.5), pan, .75 * k)


def whoosh(at, d=.28, pan=0., k=.4, lo=280, hi=1500):
    if true(at): put(max(at - .25 * d, 4.03), real.air(rng, d * 1.6, max(min(lo, hi) * .6, 90), min(max(lo, hi), 3400)), pan, .85 * k); return
    put(at, swept(d, lo, hi, peak=.62), pan, k)


def step(at, pan=0., k=.3):
    t = T(.16)
    put(at, band(.16, 90, 700) * np.exp(-t * 42) + .5 * band(.16, 1500, 6000) * np.exp(-t * 70), pan, k)
    u = T(.14); put(at + .01, np.sin(2 * np.pi * np.cumsum(240 + 420 * u / .14) / SR) * np.exp(-u * 34), pan, k * .30)   # wet slap


def skid(at, d, pan=0., k=.3):
    if true(at): put(at, real.steel(rng, d, 160, 90) * .35 + real.stones(rng, d, 40, .35)[:int(d * SR)] * np.linspace(1, .1, int(d * SR)), pan, k); return
    n = int(d * SR); e = np.linspace(1, 0, n) ** .7 * np.minimum(np.arange(n) / 500, 1)
    put(at, band(d, 500, 3600) * e * (.7 + .3 * np.sin(T(d)[:n] * 210)), pan, k)


def glass(at, d=1.6, n=150, pan=0., k=.5, spread=.5):
    """Many short inharmonic pings plus an initial crack."""
    if true(at): [put(at + .01 * j, real.shards(rng, d, max(n // 2, 6)), np.clip(pan + j * spread, -1, 1), .62 * k, 'glass') for j in (-1, 1)]; return
    put(at, band(.25, 2200, 12000) * np.exp(-T(.25) * 26), pan, k * .95, 'glass')
    for _ in range(n):
        q = at + min(rng.exponential(d * .28), d * 1.4); f = rng.uniform(2100, 9800); t = T(rng.uniform(.05, .26))
        y = sum(np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) / (i + 1) for i, r in enumerate((1, 1.47, 2.09)) if f * r < 19000)
        put(q, y * np.exp(-t * rng.uniform(18, 55)), pan + rng.uniform(-spread, spread), k * .085 * rng.uniform(.3, 1.3))


def rubble(at, d=1., n=60, pan=0., k=.4):
    if true(at): [put(at, real.stones(rng, d, n // 2 + 4, 1.), np.clip(pan + j, -1, 1), .62 * k, 'stones') for j in (-.35, .35)]; return
    for _ in range(n):
        q = at + rng.exponential(d * .33); t = T(.09); lo = rng.uniform(160, 900)
        put(q, band(.09, lo, lo * 3.5) * np.exp(-t * rng.uniform(40, 90)), pan + rng.uniform(-.4, .4), k * rng.uniform(.08, .42))


def blast(at, k=1., d=2.6, pan=0.):
    t = T(d)
    if true(at): put(at, tint(at, real.blast(rng, d)), pan, 1.05 * k, 'blast'); put(at + .12, real.wind(rng, d + 1.4, 24, 120, 5) , pan, .45 * k); return
    put(at, thump(d, 120, 27, 2.1), pan, 1.15 * k, 'blast')
    put(at, band(d, 26, 420) * np.exp(-t * 2.6) * np.minimum(t * 400, 1), pan, 1.15 * k)
    put(at, band(.6, 700, 9000) * np.exp(-T(.6) * 13), pan, .65 * k)


def fold(at, d=.5, pan=0., k=.3):
    """Space bending: detuned glassy partials that glide apart, with a reversed attack."""
    if true(at): put(max(at - .6 * d, 4.03), real.air(rng, d * 1.5, 120, 1500, .8), pan, 1.3 * k, 'fold'); return
    t = T(d); u = t / d; e = u ** 1.8 * np.exp(-np.maximum(u - .55, 0) * 9)
    y = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + s * u * u)) / SR) for f, s in ((410, .5), (623, -.3), (1187, .42), (1779, -.22), (2611, .3)))
    put(at - .5 * d, y * e / 5 + band(d, 3000, 9000) * e * .22, pan, k, 'fold')


def charge(at, d, pan=0., k=.5, f0=38, f1=88):
    """Stored vibration: a low tone with accelerating tremor."""
    if true(at): q = T(d) / d; put(at, (real.wind(rng, d + 1., 30, 160, 8)[int(.5 * SR):][:len(q)] + real.crackle(rng, d, 90)[:len(q)] * .5) * q ** 1.4 * np.minimum((1 - q) * 40, 1), pan, 1.2 * k, 'charge'); return
    t = T(d); u = t / d
    y = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * u ** 2) / SR)) * (.55 + .45 * np.sin(2 * np.pi * np.cumsum(7 + 26 * u ** 2) / SR))
    put(at, (y * .6 + .35 * band(d, 60, 420)) * u ** 1.6 * np.minimum((1 - u) * 40, 1), pan, k, 'charge')


def buzz(at, d, pan, k):
    if true(at): put(at, real.crackle(rng, d, 60), pan, 3 * k); return
    t = T(d); gate = np.repeat(rng.random(int(d * 14) + 1) > .35, SR // 14 + 1)[:len(t)]
    y = np.sign(np.sin(2 * np.pi * 120 * t)) * .3 + np.sin(2 * np.pi * 240 * t) * .4 + band(d, 2500, 7000) * .5
    put(at, y * gate, pan, k)


def thunder(at, k=.5, pan=0., d=3.2):
    t = T(d); e = np.exp(-t * 1.3) * np.minimum(t * 9, 1) * (.6 + .4 * np.sin(t * 13 + np.sin(t * 5) * 3))
    put(at, band(d, 24, 190, 1.4) * e, pan, k, 'thunder'); put(at, band(.5, 300, 3800) * np.exp(-T(.5) * 9), pan, k * .22)


def rain(a, b, k=.10):
    """Rain bed; fades quickly so that a frozen world is heard as one."""
    d = b - a; e = np.minimum(np.minimum(T(d) / .12, 1), np.maximum(d - T(d), 0) / .05)
    put(a, band(d, 900, 9000) * np.minimum(e, 1), -.4, k); put(a, band(d, 1400, 11000) * np.minimum(e, 1), .4, k)


def tone(at, d, freqs, k, pan=0., rise=.5, bend=0.):
    """Air pressure rather than melody: a cluster of close, beating partials."""
    if true(at): u = T(d) / d; put(at, sum(real.noise(rng, len(u), f * .8, f * 1.25) for f in freqs[:3]) / 2 * real.rough(rng, len(u), 3, .5) * np.minimum(u / rise, 1) * np.minimum((1 - u) / (1 - rise + 1e-3), 1), pan, k); return
    t = T(d); u = t / d; e = np.minimum(u / rise, 1) * np.minimum((1 - u) / (1 - rise + 1e-3), 1)
    put(at, sum(np.sin(2 * np.pi * np.cumsum(f * (1 + bend * u * u)) / SR + i) for i, f in enumerate(freqs)) / len(freqs) * e, pan, k)


def ring(at, f, k, pan=0., d=2.2):
    t = T(d); k *= .6 if true(at) else 1; put(at, sum(np.sin(2 * np.pi * f * r * t + i) * np.exp(-t * z) for i, (r, z) in enumerate(((1, 1.6), (1.76, 2.2), (2.97, 3), (4.46, 4.5), (6.3, 8)))) * .3, pan, k, 'bell')


def wet(at, d=.3, pan=0., k=.4, up=True):
    """Gel being drawn out or snapping back: a gliding, gurgling tone in liquid noise."""
    if true(at): put(at, real.squelch(rng, d), pan, 1.1 * k, 'gel'); return
    t = T(d); u = t / d; f = (150 + 420 * u ** 1.5) if up else (560 - 400 * u ** .6)
    y = np.sin(2 * np.pi * np.cumsum(f * (1 + .16 * np.sin(2 * np.pi * (19 + 12 * u) * t))) / SR) * .6 + band(d, 250, 2600) * (.5 + .5 * np.sin(2 * np.pi * 27 * t)); put(at, y * np.sin(np.pi * np.minimum(u, 1)) ** .7, pan, k, 'gel')


def plink(at, k=.4, f=900., pan=0.):
    q = T(.5); put(at, np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * np.minimum(q / .05, 1))) / SR) * np.exp(-q * 15) + .10 * band(.5, 1800, 9000) * np.exp(-q * 45), pan, k, 'drop')


def groan(at, d, f0, f1, k, pan=0.):
    """Steel and concrete under load."""
    if true(at): put(at, real.steel(rng, d, max(f0, 40), max(f1, 36)), pan, 1.5 * k, 'groan'); return
    t = T(d); u = t / d; ph = np.cumsum((f0 + (f1 - f0) * u) * (1 + .05 * np.sin(2 * np.pi * 7.3 * t + 3 * np.sin(4 * t)))) / SR; put(at, np.tanh(3 * np.sin(2 * np.pi * ph) + 1.5 * np.sin(2 * np.pi * 2.41 * ph)) * (.4 + .6 * np.abs(band(d, 3, 60))) * np.sin(np.pi * u) ** .6, pan, k, 'groan')


def heart(at, k): put(at, thump(.4, 70, 36, 9), 0, k, 'heartbeat'); put(at + .15, thump(.35, 60, 32, 11), 0, .6 * k)


def score():
    import film as F, titan
    N = F.N
    # 0-4: the fall, the chase, the drop
    put(0, band(1.7, 80, 1100) * np.linspace(.5, 1, int(1.7 * SR)), (-.3, .3), .22, 'wind'); put(.5, swept(1.4, 240, 3200, peak=.75), (.4, -.2), .60, 'dive')
    for a, p in ((1.15, .7), (1.30, -.6), (1.45, .8), (1.62, -.7), (1.80, .7), (1.98, -.6), (2.14, .8), (2.46, -.8)): whoosh(a, .15, p, .34, 500, 3000)
    put(1.6, band(1.1, 300, 2600) * np.sin(np.linspace(0, np.pi, int(1.1 * SR))) ** .5, 0, .30, 'wet asphalt'); rain(1.0, 2.76, .10); put(2.70, thump(.8, 90, 30, 5), 0, .40, 'time stops')
    for a, k in ((2.95, .55), (3.45, .75), (3.80, .85)): heart(a, k)
    plink(3.08, .10, 1300, .3); plink(3.62, .08, 1700, -.3)
    # 4-8: contact, melee, the wide cut
    hit(F.T_HIT, 1.5, 0, True, 'collision'); blast(F.T_HIT, 1.5, 2.6); rubble(4.03, 1.3, 170, 0, .7); put(4.04, band(1.0, 400, 5200) * np.exp(-T(1.) * 3.2), 0, .55, 'curtain of water'); rain(4.6, 9.1, .055)
    for i in range(9): glass(4.14 + .055 * i, .8, 26, .7 * (-1) ** i, .60 - .05 * i, .3)
    groan(4.25, .9, 210, 120, .13, -.5); buzz(4.6, .7, .5, .06)
    whoosh(5.02, .24, (-.8, 0), .6, 300, 2400); whoosh(5.02, .24, (.8, 0), .6, 260, 2100); wet(5.28, .34, -.1, .55, False); wet(5.52, .22, -.2, .45); hit(5.90, 1.1, .1, True, 'body blow'); whoosh(5.94, .18, (.1, -.7), .6)
    hit(F.T_WALL, 1.2, -.5, True, 'wall'); blast(F.T_WALL, .25, 1.2, -.5); rubble(6.14, .8, 90, -.5, .6); glass(6.14, .7, 60, -.5, .5); whoosh(6.32, .2, (-.5, 0), .6); hit(F.T_AIR, 1.3, 0, True, 'mid-air'); put(F.T_AIR, band(.4, 900, 9000) * np.exp(-T(.4) * 12), 0, .5); hit(6.98, .9, 0, True, 'landing'); rubble(7.0, .5, 40, 0, .4)
    put(F.T_CUT - .05, swept(.42, 900, 9000, .4, .35), (.4, -.5), .9, 'the cut'); put(F.T_CUT, band(.30, 3000, 14000) * np.exp(-T(.3) * 16), 0, .5); wet(7.40, .2, .1, .3)
    for j in range(6): a = F.sever_t(j) + .1; put(a, band(1.2, 60, 900) * np.exp(-T(1.2) * 2.4), .6 * (-1) ** j, .34, 'storeys slide'); groan(a, 1.1, 130 - 9 * j, 60, .12, .6 * (-1) ** j); rubble(a + .35, 1.0, 50, .6 * (-1) ** j, .42); glass(a + .1, .9, 30, .6 * (-1) ** j, .30)
    skid(7.70, .95, -.1, .30); blast(8.35, .55, 1.6, .4)
    # 9-12: rain stops, the mirror runs out from under it
    tone(9.1, 1.3, (110.7, 221.9, 1661, 2219), .11, rise=.8)
    for i in range(16): plink(9.25 + 1.3 * rng.random(), .045, rng.uniform(900, 2300), rng.uniform(-.8, .8))
    fold(F.T_OPEN + .1, .8, 0, .45); put(F.T_OPEN, thump(1.8, 74, 22, 1.8), 0, 1.0, 'the realm opens'); whoosh(F.T_OPEN, 1.2, 0, .55, 1800, 130); put(10.5, band(1.6, 700, 7000) * np.hanning(int(1.6 * SR)), (-.5, .5), .22, 'water over everything')
    for i in range(5): groan(10.95 + .24 * i, .8, 95 + 30 * i, 180 + 60 * i, .07, .6 * (-1) ** i)
    tone(11.3, 6.0, (41, 43.7, 82, 123.7), .30, rise=.15); put(11.4, band(5.4, 40, 260), 0, .13, 'depth')
    # 12-16: pressed down, then the red law
    put(12.0, thump(1.4, 66, 24, 2), 0, .7, 'pressure'); groan(12.6, .8, 60, 48, .18); charge(13.1, .86, 0, .5, 40, 110); blast(F.T_RIFT, 1.1, 2.2); rubble(13.98, 1.8, 150, 0, .6)
    for i, a in enumerate((14.12, 14.71, 15.30, 15.96)): groan(a, 1.0, 70 + 6 * i, 52, .16, .4 * (-1) ** i); hit(a, .6, .4 * (-1) ** i, True, 'altar rises')          # on the beat of the score, which is the beat of the cuts
    put(14.1, band(1.9, 50, 800) * (.85 + .15 * np.sin(T(1.9) * 40)), 0, .34, 'two laws grind')
    for i in range(24): put(14.5 + 1.4 * rng.random(), band(.05, 2600, 12000) * np.exp(-T(.05) * 70), rng.uniform(-.8, .8), .12)
    for i in range(6): put(16.04 + .068 * i, swept(.2, 1200, 7000, .4, .5), .5 * (-1) ** i, .42, 'cuts from outside'); glass(16.10 + .068 * i, .5, 18, .5 * (-1) ** i, .30)
    # 16-19: the shell fails, gravity returns, the punch
    glass(F.T_BREAK, 2.2, 260, 0, .85, .9); put(F.T_BREAK, thump(1.5, 90, 26, 2.4), 0, .9, 'the shell fails'); whoosh(16.95, .8, (.3, -.2), .55, 1600, 300); hit(F.T_SHARD, .9, -.2, True, 'the sky lands'); put(F.T_SHARD, band(.9, 300, 5000) * np.exp(-T(.9) * 5), -.2, .6, 'as water'); rain(17.75, 28.0, .05)
    whoosh(17.86, .28, (-.6, 0), .6); whoosh(18.0, .20, (.6, 0), .5); put(18.16, band(.5, 40, 200) * np.linspace(.3, 1, int(.5 * SR)), 0, .4, 'slow air'); heart(18.24, .5); wet(18.3, .38, -.2, .25)
    hit(F.T_FIST, 1.8, 0, True, 'the blow'); blast(F.T_FIST + .01, 1.3, 1.6)
    for i, (a, _) in enumerate(F.T_THROWN): hit(a, 1. + .1 * i, .15 + .15 * i, True, 'through a wall'); rubble(a, .7, 70, .15 + .15 * i, .7)
    glass(18.88, .7, 70, .2, .5); rubble(19.3, 1.0, 40, .4, .3)
    # 19-23: the guardian
    put(F.T_POOL, band(1.5, 40, 700)[::-1] * np.linspace(0, 1, int(1.5 * SR)) ** 1.5, 0, .30, 'black liquid'); tone(19.7, 1.5, (31, 33.4, 47), .6, rise=.7); wet(20.0, .4, .1, .6)
    blast(titan.SLAM, 1.5, 2.6, .1); hit(titan.SLAM, 1.1, .1, True, 'the hand'); rubble(titan.SLAM + .03, 1.2, 130, .1, .7); glass(20.5, .5, 30, -.4, .22); groan(20.5, .7, 52, 40, .25); blast(titan.LAND, 1.7, 3.0); hit(titan.LAND, 1.2, 0, True, 'both feet'); rubble(titan.LAND + .04, 1.4, 170, 0, .8)
    for a in (21.6, 21.95, 22.2): put(a, band(.4, 90, 700) * np.hanning(int(.4 * SR)), .2, .20, 'joints')
    put(22.35, band(.9, 45, 260) * np.sin(np.linspace(0, np.pi, int(.9 * SR))) * (1 + .5 * np.sin(T(.9)[:int(.9 * SR)] * 160)), 0, .55, 'it breathes')
    # 23-28: attraction, adaptation, attraction, the grip
    for a, b in ((F.T_ORB1, F.T_PULL), (F.T_ORB2, F.T_HOLD)): charge(a - .5, .5, -.3, .35, 60, 150); whoosh(a, b - a + .1, (-.4, .3), .8, 300, 3200)
    put(F.T_PULL, band(.5, 60, 2200)[::-1] * np.linspace(0, 1, int(.5 * SR)) ** 2, .3, .8, 'everything is pulled in')
    for i in range(4): hit(F.T_CRASH + (0, .10, .175, .30)[i], (1.2, .55, .8, .45)[i], (.5, .1, .7, .3)[i], i % 2 == 0, 'storey after storey'); rubble(F.T_CRASH + .12 * i, 1.2, (110, 30, 60, 90)[i], .4 - .2 * i, .5)
    blast(F.T_CRASH, 1.4, 2.4, .4); glass(F.T_CRASH, 1.4, 160, .4, .7)
    for c in titan.CLICKS: put(c, band(.1, 800, 6000) * np.exp(-T(.1) * 50), 0, .8, 'the wheel locks'); ring(c + .15, 262, .95); ring(c + .15, 131, .9, d=3.); hit(c + .15, .6, 0, True)
    put(24.35, band(.5, 60, 500) * np.hanning(int(.5 * SR)), 0, .3, 'skin hardens')
    hit(F.T_HOLD, .8, .3, True, 'a hand closes on it'); put(F.T_CRUSH, band(.5, 500, 9000) * np.exp(-T(.5) * 9), .3, .7, 'crushed'); fold(F.T_CRUSH, .3, .3, .4); whoosh(25.28, .26, (.5, -.2), 1.0, 120, 900)
    hit(F.T_GRAB, 1.5, -.1, True, 'caught'); blast(F.T_GRAB, 1.0, 1.6); rubble(25.58, .8, 70, 0, .5); wet(25.6, .4, 0, .4, False); groan(25.9, 1.0, 58, 46, .14)
    fold(27.0, .4, -.4, .2); fold(27.12, .4, .4, .2); heart(26.95, .4); hit(F.T_FREE, 1.3, 0, True, 'fingers burst open'); blast(F.T_FREE, 1.0, 1.4); wet(27.62, .3, -.2, .5); whoosh(27.95, .3, (.5, -.4), .9, 160, 1200); hit(F.T_CORNER, 1.1, -.4, True, 'the blade takes a corner'); rubble(28.22, 1.2, 110, -.3, .6); whoosh(28.35, .7, 0, .6, 260, 2400)
    # the places themselves, under everything from 5 to 29 s: street wind, open water, fire, the ruined street in the rain
    q = lambda a, y, pan, k: put(a, y, pan, k)
    for pan in (-.7, .7):
        q(4.95, real.wind(rng, 5.2, 90, 900), pan, .16); q(4.95, real.wind(rng, 24.2, 28, 110, .4), pan, .13); q(9.9, real.wind(rng, 4.4, 50, 420, 1.2), pan, .30); q(10.2, real.bubbles(rng, 3.8, 260, .6, 4.), pan, .10); q(13.98, real.wind(rng, 2.9, 60, 700, 4), pan, .34); q(14.0, real.crackle(rng, 2.7, 45), pan, .34); q(17.6, real.wind(rng, 11.4, 110, 1200, 1.2), pan, .20); q(17.8, real.bubbles(rng, 10.8, 900, .5, 2.2), pan, .09)
    # buildings: the severed storeys at 7.3, the wall the red one is thrown through, the tower at 23.7, the corner cut by the blade
    for a, d, fl, k in ((7.45, 1.5, 6, .95), (18.90, .9, 5, .75), (20.35, .7, 3, .5), (23.72, 1.3, 9, 1.15), (28.22, .7, 5, .8)):
        y = real.collapse(rng, d, fl) * k; i = int(a * SR); y = y[:len(bus) - i]; inn[i:i + len(y)] += y; CUES.append((a, 'collapse'))
    for a, d in ((23.45, .6), (25.55, .4)): put(a, real.stones(rng, d, 60, .5), (-.4, .4), .30)
    # techniques, each on the frame where it is seen
    go = lambda a, y, pan=0., k=1.: put(a, y, pan, k, 'technique'); R = real
    go(5.30, R.plasma(rng, .6, 90, 170), -.2, .45); go(6.51, R.air(rng, .5, 300, 5000, .15), 0, .8)                                            # the arm lights up, lands, lands again
    go(6.95, R.gather(rng, .33), .4, .8); go(F.T_CUT - .03, R.slash(rng), (.4, -.5), 1.5); go(F.T_CUT + .05, R.slash(rng), (-.2, .6), .7)
    go(9.45, R.gather(rng, .53), 0, .9); go(F.T_OPEN, tint(F.T_OPEN, R.loose(rng, 2.4)), 0, .8); go(12.75, R.plasma(rng, 1.3, 38, 74) * np.linspace(.2, 1, int(1.3 * SR)), 0, .7); go(F.T_RIFT, tint(F.T_RIFT, R.loose(rng, 1.8)), 0, .85); go(14.12, R.plasma(rng, 2.4, 52, 44), -.3, .35)
    for i in range(6): go(16.02 + .068 * i, R.slash(rng), .6 * (-1) ** i, .75)
    go(18.10, R.gather(rng, .58), -.2, .8); go(F.T_FIST, tint(F.T_FIST, R.loose(rng, 1.3)), 0, 1.0); go(18.74, R.current(rng, .5) * np.linspace(1, 0, int(.5 * SR)), .3, .5)
    go(F.T_ORB1 - .15, R.implode(rng, F.T_PULL - F.T_ORB1 + .15), .3, 1.2); go(F.T_ORB1, R.plasma(rng, .5, 70, 150), -.2, .6); go(F.T_ORB2 - .12, R.implode(rng, F.T_HOLD - F.T_ORB2 + .12), .3, 1.1); go(F.T_CRUSH, tint(F.T_CRUSH, R.loose(rng, .5)), .3, .5)
    go(27.05, R.gather(rng, .52), -.2, .8); go(F.T_FREE, tint(F.T_FREE, R.loose(rng, 1.1)), 0, .95); go(F.T_CORNER - .03, R.slash(rng), (.5, -.5), 1.3)
    stereo = lambda a, y, k: inn.__setitem__(slice(int(a * SR), int(a * SR) + len(y)), inn[int(a * SR):int(a * SR) + len(y)] + y[:len(bus) - int(a * SR)] * k)
    # the shell fails: hairline cracks first, then all of it
    for i, a in enumerate((16.10, 16.24, 16.36, 16.45, 16.52, 16.57)): go(a, R.shards(rng, .10, 8 + 4 * i), .7 * (-1) ** i, .35 + .08 * i)
    stereo(F.T_BREAK, R.shatter(rng), 1.9)
    # the summoning: black liquid and a deep bell, the hand, a body heaving itself up while the wheel turns, both feet, and then its voice
    import titan as TI; S_, L_ = TI.SLAM, TI.LAND
    # the spell itself: great bells played backwards, each sucked into the moment something arrives; signs lighting one after another; a gate that hums while it stands open
    for e_, d, f0, k in ((F.T_POOL, 1.15, 87.3, 1.0), (S_, .95, 130.8, .8), (L_, .85, 65.4, 1.1)): y = R.gong(rng, d, f0)[::-1] * np.linspace(0, 1, len(R.T(d))) ** 1.6; go(e_ - d, y, (-.5, .1), k)
    for i, (a, f0) in enumerate(((19.08, 349.2), (19.36, 370.), (19.60, 523.3), (19.76, 554.4), (F.T_POOL, 698.5), (20.05, 740.), (20.16, 1046.5))): t = R.T(1.5); go(a, sum(g * np.sin(2 * np.pi * f0 * m * t + i) * np.exp(-t * z) for m, g, z in ((1, 1., 2.6), (2.01, .5, 3.6), (2.76, .35, 5.), (5.4, .15, 9.))) * np.minimum(t / .004, 1), .6 * (-1) ** i, .16 + .02 * i)
    d = L_ + .3 - 19.1; t = R.T(d); gate = sum(np.sin(2 * np.pi * np.cumsum(f0 * (1 + .5 * (t / d) ** 2)) / SR + 2 * np.sin(2 * np.pi * 5.5 * t + j)) for j, f0 in enumerate((87.3, 92.5, 130.8, 174.6))) / 4; go(19.1, gate * np.sin(np.pi * np.minimum(t / d, 1)) ** .7 * (.7 + .3 * np.sin(2 * np.pi * np.cumsum(3 + 9 * t / d) / SR)), (.3, -.2), .40)
    go(19.15, R.gather(rng, .74), 0, .55); go(F.T_POOL, R.gong(rng, 3.4, 58), 0, 1.5); go(F.T_POOL, R.squelch(rng, 1.4), .1, .9); go(19.80, R.plasma(rng, 1.5, 30, 46), 0, .7); go(F.T_POOL - .05, R.air(rng, .42, 60, 500, .85), .1, 1.0)
    go(S_, tint(S_, R.loose(rng, 1.4)), .1, .8); go(S_ + .08, R.roar(rng, 1.1, 33, .8), .1, .95); go(20.45, R.steel(rng, .9, 26, 44), -.4, .9); go(20.5, R.slower(R.steel(rng, .7, 60, 90), 1.6), .4, .5); go(20.75, R.gather(rng, L_ - 20.75), 0, .7)
    for i in range(9): go(20.55 + .23 * i - .008 * i * i, R.slower(R.shards(rng, .03, 2), 3.2) * .8 + 0, .25 * (-1) ** i, .16)                              # teeth of the wheel
    go(20.60, R.gong(rng, 2.2, 131), .2, .35); go(L_, tint(L_, R.loose(rng, 1.9)), 0, 1.25); go(L_ + .02, R.gong(rng, 2.6, 41), 0, 1.1)
    go(21.95, R.roar(rng, 1.45, 41), -.15, 1.55); go(21.98, R.roar(rng, 1.35, 62), .25, .95); go(22.02, R.roar(rng, 1.2, 97), 0, .45)
    y = R.collapse(rng, 1.1, 3) * .35; stereo(22.1, y, 1.)                                                       # windows and ledges give way to the voice
    # blue left, red right, then one sphere: they are heard apart, lean on each other, touch, vanish, and return as a single deeper voice
    a, t2, dark, spark, fire_ = 28.75, N(F.T_JOIN), N(F.T_DARK), N(F.T_SPARK), N(F.T_FIRE); d = t2 - a; up = np.linspace(.25, 1, int(d * SR)) ** 1.3
    go(a, R.plasma(rng, d, 58, 150)[:len(up)] * up, (-.8, -.15), .40); go(a, R.warp(rng, d, True)[:len(up)] * (.35 + .65 * up), (-.85, -.1), 1.35); go(a + .06, R.warp(rng, d - .06, False) * (.35 + .65 * up[:len(R.T(d - .06))]), (.85, .1), 1.25); go(a + .1, (R.plasma(rng, d, 87, 236)[:len(up)] * .7 + R.current(rng, d, 140)[:len(up)] * .5) * up, (.8, .15), .40); go(30.3, R.gather(rng, t2 - 30.3), 0, .8)
    go(t2, tint(t2, R.loose(rng, .5)), 0, .9); q = dark - t2; go(t2, R.current(rng, q + .2, 190) * np.minimum(np.linspace(q / .1 + 2, 0, len(R.T(q + .2))), 1), 0, .9); go(spark, R.current(rng, .35, 240) * np.linspace(1, 0, int(.35 * SR)), 0, .30)
    # the two voices do not stop: they wind round each other for the length of the picture's change and come out as one, lower and steadier
    d = 1.75; t = R.T(d); o = np.interp(t, (0, .05, dark - t2, 1.2, d), (0, 1, .95, .5, 0)); one = np.clip(t / (dark - t2), 0, 1); n = len(t)
    go(t2, R.warp(rng, d, True)[:n] * o * (1 - .7 * one), (-.35, .1), 1.2); go(t2, R.warp(rng, d, False)[:n] * o * (1 - .7 * one), (.35, -.1), 1.1); go(t2, R.plasma(rng, d, 150, 40)[:n] * o * (.35 + .65 * one), (-.3, 0), 1.0); go(t2, R.plasma(rng, d, 236, 60)[:n] * o * (.35 + .65 * one), (.3, 0), .8)
    d = fire_ - spark; up = np.linspace(.30, 1, int(d * SR)) ** 1.2; go(spark, R.plasma(rng, d, 36, 92)[:len(up)] * up, 0, 1.15); [go(spark + .1, R.current(rng, d - .1, h)[:len(up)] * up[:len(R.T(d - .1))], p_, .55) for h, p_ in ((96, -.7), (127, .7))]; go(32.6, R.gather(rng, fire_ - 32.6), 0, 1.1)
    go(fire_, tint(fire_, R.loose(rng, 2.2)), 0, 1.6); d = F.T_FAR - fire_; near = np.interp(np.arange(int(d * SR)) / SR, (0, .25, 1.1, 1.6, d), (.6, 1., .75, .7, 1.25)); go(fire_, R.plasma(rng, d, 98, 58)[:len(near)] * near, (-.2, .3), 1.25); [go(fire_, R.current(rng, d, h)[:len(near)] * near, p_, .75) for h, p_ in ((92, -.7), (133, .7))]; put(fire_, R.air(rng, d, 70, 1400, .95), 0, .9)
    y = real.collapse(rng, 1.9, 6) * .8; i = int(33.95 * SR); inn[i:i + len(y)] += y[:len(bus) - i]                                            # facades torn open on both sides of the street
    # 29-33.4: two spheres, one drop
    put(28.9, band(3.0, 70, 520), 0, .15, 'high wind'); charge(N(28.34), N(F.T_JOIN) - N(28.34), -.55, .42, 46, 96); charge(N(28.64), N(F.T_JOIN) - N(28.64), .55, .42, 71, 150)
    for i in range(6): put(29.0 + .4 * i, swept(.6, 400, 2200), .6 * (-1) ** (i + 1), .12)
    put(N(31.02), thump(.5, 120, 40, 8), 0, .7, 'they repel'); hit(N(F.T_JOIN), .8, 0, True, 'they touch'); a = N(F.T_JOIN); d = N(F.T_DARK) - a; put(a, band(d, 1800, 13000) * np.linspace(.3, 1, int(d * SR)) ** 2, 0, .55); tone(a, d, (180, 191, 377, 402), .55, rise=.97, bend=1.4)
    q = T(1.0); put(N(F.T_SPARK), sum(np.sin(2 * np.pi * f * q) for f in (1046, 1571, 2093)) / 3 * np.exp(-q * 4), 0, .15, 'one drop'); tone(31.95, 1.6, (36, 54.3, 72.8), .42, rise=.85, bend=.12); put(32.0, band(1.55, 90, 700) * (.8 + .2 * np.sin(2 * np.pi * np.cumsum(np.linspace(3, 17, int(1.55 * SR))) / SR)) * np.linspace(.2, 1, int(1.55 * SR)), (-.5, .5), .34, 'the sphere turns')
    # release and flight; sound stops at the cut to the far shot, 35.95
    fire = N(F.T_FIRE); blast(fire, 1.8, 1.5); fold(fire + .1, .4, 0, .6); whoosh(fire, .30, 0, 1.0, 300, 3000); b = N(33.76); d = F.T_FAR - b
    put(b, band(d, 40, 900) * (.88 + .12 * np.sin(T(d) * 190)), (-.2, .3), .95, 'it passes'); put(b, swept(d, 260, 1900, peak=.9), (-.4, .4), .7)
    for i in range(4): a = 33.65 + .575 * i; hit(a, (.9, .5, .75, .6)[i], .3 * (-1) ** i, True, 'pressure ring')
    rubble(33.9, 2.0, 200, 0, .55); glass(34.0, 1.8, 40, 0, .16)          # one long breaking, not a row of small ones
    # 36.12 the explosion has the sound to itself: crack and sub drop with the light, a roar that grows with the dome, arcs, then the wave
    B = F.T_BOOM_F; put(B + .12, band(.7, 18, 60) * np.linspace(0, 1, int(.7 * SR)) ** 2, 0, .55, 'the ground'); sound, wave_ = B + .01, N(F.T_ARRIVE); blast(sound, 2.3, 4.0); q = T(2.6); put(sound, np.sin(2 * np.pi * np.cumsum(24 + 46 * np.exp(-q * 1.6)) / SR) * np.exp(-q * .75) * np.minimum(q * 60, 1), 0, 1.5, 'sub drop'); q = T(2.9); g_ = np.minimum(q / 1.35, 1) ** 1.1 * np.exp(-np.maximum(q - 1.5, 0) * 2.4); [put(sound, band(2.9, lo, hi, .8) * g_ * (.8 + .2 * np.sin(q * w_)), pan_, k_, 'the dome roars') for lo, hi, pan_, k_, w_ in ((28, 160, 0, 1.5, 19), (90, 900, -.45, .8, 31), (90, 900, .45, .8, 27), (700, 4200, 0, .34, 43))]
    for i in range(30): z = sound + .15 + 1.6 * (i / 30) ** .8; d_ = rng.uniform(.05, .16); put(z, swept(d_, rng.uniform(3000, 9000), rng.uniform(500, 1600), .7, .15) * np.sign(np.sin(T(d_)[:int(d_ * SR)] * rng.uniform(500, 1100))), rng.uniform(-.9, .9), rng.uniform(.14, .34), 'arcs')
    rubble(sound + .5, 1.6, 170, 0, .75); groan(sound + .3, 1.4, 70, 34, .3); put(sound, band(2.7, 20, 130, 1.4) * np.exp(-T(2.7) * .8), 0, 1.4, 'the explosion arrives')
    for i in range(5): put(sound + .35 + .37 * i, band(1.2, 28, 170) * np.exp(-T(1.2) * 3) * np.minimum(T(1.2) * 12, 1), .5 * (-1) ** i, .5 - .06 * i, 'rolling echo')
    whoosh(wave_ - .08, .9, (-.2, .3), 1.0, 1400, 110); put(wave_, band(1.5, 300, 5200) * np.exp(-T(1.5) * 2.4), 0, .5, 'the wave arrives'); rubble(wave_, 1.4, 90, 0, .4); groan(38.0, 1.4, 60, 38, .09, .3); rubble(37.9, 1.8, 26, .3, .16)
    put(37.4, band(2.6, 60, 420) * np.sin(np.linspace(.4, np.pi, int(2.6 * SR))), (-.3, .3), .16, 'smoke and wind')


def save(name, x):
    OUT.mkdir(exist_ok=True)
    with wave.open(str(OUT / name), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def echo(x, k, decay, slaps, damp=3200, seed=1):
    """Street or hall: early slaps off the facades plus a decaying tail."""
    r = np.random.default_rng(seed); n = int(6.9 / decay * SR); t = np.arange(n) / SR; out = np.zeros_like(x)
    for c in (0, 1):
        q = np.fft.rfftfreq(n, 1 / SR); ir = np.fft.irfft(np.fft.rfft(r.normal(size=n) * np.exp(-t * decay) * .012) / (1 + (q / damp) ** 2), n)
        for ms, g in slaps: ir[int((ms + 7 * c) * SR / 1000)] += g
        m = 1 << int(np.ceil(np.log2(len(x) + n))); out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m), m)[:len(x)]
    return out * k


STREET = ((61, .16), (97, .12), (143, .09), (211, .06))
CANYON = ((187, .26), (331, .21), (523, .16), (790, .11), (1120, .07))
SILENT = (35.95, 36.12)
FORE = 2.6                                                              # how hard the effects are driven from 5 to 29 s, where the score is only air


BANG = 36.5                                                              # when the explosion is heard; it is seen at 36.12


def finish():
    n = int(END * SR); T0 = np.arange(n) / SR; import film as F
    window = lambda a, b, r=.06: np.clip((T0 - a) / r, 0, 1) * np.clip((b - T0) / r, 0, 1)
    mu, recorded = music_.music(); mu = mu[:n]
    t_ = np.arange(len(bus)) / SR; inner = inn * np.clip((35.95 - t_) / .02, 0, 1)[:, None]; outer = bus; M = 1 << 22; fq = np.fft.rfftfreq(M, 1 / SR)
    clear = lambda x: np.stack([np.fft.irfft(np.fft.rfft(x[:, c], M) * (.62 + .38 * fq ** 2 / (fq ** 2 + 110. ** 2) + 1.3 * fq ** 2 / (fq ** 2 + 1700. ** 2)), M)[:len(x)] for c in (0, 1)], 1)          # less mud, more grit
    near = clear(inner); s = (outer + echo(outer, .85, 4.2, STREET))[:n]; inner = (near + echo(near, .7, 4.2, STREET) + echo(inner, .8, 1.75, CANYON, 1500, 9))[:n]          # 5-29 s: thrown back by towers further and further away, duller each time
    for a, b, g, r_ in ((9.05, 9.97, .30, .12), (10.4, 12.7, .55, .3), (14.5, 16.0, .62, .3), (26.1, 26.9, .7, .2)) : inner *= (1 - (1 - g) * window(a, b, r_))[:, None]          # held breath, and room for the two realms' music
    inner *= np.interp(T0, (26.7, 27.1, 28.6, 30.6, 31.9, 33.6, 35.9), (1, .55, .55, .82, .80, .88, .85))[:, None]          # they come forward exactly as fast as the music goes
    quiet = np.ones(n)                                                    # the held breaths: before the first hit, inside slow motion, in the dark, before the release
    for a, b, g, r in ((2.80, 3.985, .55, .10), (18.16, 18.68, .7, .05), (33.56, N_(F.T_FIRE) - .005, .2, .03)): quiet *= 1 - (1 - g) * window(a, b, r)
    s *= quiet[:, None]; inner *= quiet[:, None]
    level = lambda x, k: x * k / (np.abs(x).max() + 1e-9); boom = window(35.95, 38.4, .02)                                       # the explosion sets its own level, so it does not push every punch down
    a_, b_ = s * (1 - boom)[:, None], s * boom[:, None]; a_ = level(a_, 1.7); s = np.tanh(level(inner, FORE)) * .62 + np.tanh(a_) * .80 + np.tanh(level(b_, 2.2)) * .92
    w = int(.012 * SR); e = np.sqrt(np.convolve((s ** 2).mean(1), np.ones(w) / w, 'same')); h = np.exp(-np.arange(int(.35 * SR)) / (.10 * SR)); M = 1 << 22; e = np.fft.irfft(np.fft.rfft(e, M) * np.fft.rfft(h / h.sum(), M), M)[:n]
    mu = mu * .82 * (1 / (1 + 1.3 * e))[:, None]                          # blows lean on the music for a moment; it never stops for them
    mu *= (1 - np.clip((T0 - 35.93) / .02, 0, 1) * np.clip((37.98 - T0) / .02, 0, 1))[:, None]          # no music at all from the cut to the far shot until the smoke opens
    gate = ((T0 < SILENT[0]) | (T0 >= SILENT[1])) * 1.; e = int(.012 * SR); gate[int(SILENT[0] * SR) - e:int(SILENT[0] * SR)] = np.linspace(1, 0, e)
    s, mu = (x * gate[:, None] for x in (s, mu)); x = s + mu; x = np.tanh(x * 1.05); g = .93 / np.abs(x).max(); x *= g; fade = np.clip((END - T0) / .9, 0, 1) ** 1.3; x *= fade[:, None]
    keep = Path(__file__).resolve().parent / 'approved' / 'ending.wav'      # explosion and epilogue as approved, sample for sample; the join lies in the silence at 35.95 s
    if keep.exists():
        with wave.open(str(keep)) as w: z = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32767.
        # light first, sound after: the report reaches the lens at 36.5 s, and has caught up with the approved take before the shock wave does (37.6 s)
        late, o = np.zeros_like(z), int(BANG * SR) - int(F.T_BOOM_F * SR); late[o:] = z[:-o]; u = np.clip((np.arange(len(z)) / SR + 35.95 - 37.05) / .45, 0, 1)[:, None] * np.pi / 2; x[n - len(z):] = np.where(u >= np.pi / 2, z, late * np.cos(u) + z * np.sin(u))
    for name, y in (('mix.wav', x), ('stem_effects.wav', s * g * fade[:, None]), ('stem_music.wav', mu * g * fade[:, None])): save(name, y)
    return x, s, mu, recorded


def N_(c):
    from acts import N
    return N(c)


if __name__ == '__main__':
    score(); x, s, mu, recorded = finish(); r = lambda q, a, b: 20 * np.log10(np.sqrt((q[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
    print(len(CUES), 'effect cues | music', 'file' if recorded else 'synthesised')
    for name, a, b in (('chase', 1, 2.6), ('drop', 3, 3.9), ('hit', 4, 4.6), ('realm', 10.4, 11.8), ('fusion', 30, 31.5), ('sphere', 32, 33.4), ('flight', 33.7, 35.9), ('SILENCE', 35.96, 36.11), ('light', 36.22, 36.48), ('boom', 36.5, 37.4), ('last hold', 38, 39.6)):
        print('  %-10s mix %.1f  music %.1f  effects %.1f' % (name, r(x, a, b), r(mu, a, b), r(s, a, b)))
