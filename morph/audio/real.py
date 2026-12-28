"""Sounds built the way the things themselves make them, used between 5 and 29 s where the picture is carried by its own noise:
stones that bounce and shrink, steel that sticks and slips, bubbles for gel and water (each rings at the pitch of its own radius), blasts whose
highs die first. Every function returns a mono signal; foley.py places it in the street."""
import numpy as np
SR = 48000
T = lambda d: np.arange(int(d * SR)) / SR


def noise(r, n, lo, hi, slope=1.):
    m = 1 << int(np.ceil(np.log2(n + 1))); f = np.fft.rfftfreq(m, 1 / SR); y = np.fft.irfft(np.fft.rfft(r.normal(size=m)) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4) / np.maximum(f, 30) ** (slope / 2), m)[:n]; return y / (y.std() * 3.5)


def rough(r, n, rate, depth):
    """Slow random unevenness: nothing in nature fades along a clean curve."""
    k = max(int(n / SR * rate) + 3, 4); return 1 - depth + depth * np.interp(np.arange(n), np.linspace(0, n, k), r.random(k) ** 1.3 * 2)


def stones(r, d, n, big=1.):
    """n stones: each one lands, bounces two to five times at shrinking intervals, and is duller the larger it is."""
    out = np.zeros(int((d * 1.6 + 1.2) * SR)); size = r.pareto(1.6, n) * .25 + .15; size = np.minimum(size, 1.6) * big
    for s in size:
        t0 = r.exponential(d * .30); gap = r.uniform(.05, .19) * (1 + .5 * s); v = s ** .8 * r.uniform(.5, 1.); f0 = 1500 / (s + .32) * r.uniform(.7, 1.4); modes = f0 * np.array([1, 1.58, 2.31, 3.43]) * r.uniform(.94, 1.06, 4)
        for _ in range(r.integers(2, 6)):
            L = int((.018 + .05 * s) * SR); t = np.arange(L) / SR; y = sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * (70 + f * .05)) / (i + 1.5) for i, f in enumerate(modes) if f < 15000) + 1.3 * r.normal(size=L) * np.exp(-t * (260 / (s + .4))); y = np.convolve(y, np.ones(1 + int(5 * s)) / (1 + int(5 * s)), 'same')
            i = int(t0 * SR); 
            if i + L < len(out): out[i:i + L] += y * v
            t0 += gap; gap *= r.uniform(.55, .8); v *= r.uniform(.4, .65)
    n_ = len(out); t = T(n_ / SR)[:n_]; out = out + noise(r, n_, 90, 1500) * np.exp(-t * 2.6 / d) * np.minimum(t * 30, 1) * .55 * rough(r, n_, 18, .7); return out / (np.abs(out).max() + 1e-9)


def shards(r, d, n):
    out = np.zeros(int((d * 1.5 + 1.) * SR)); L = int(.09 * SR); out[:L] += noise(r, L, 1800, 11000, .3) * np.exp(-T(.09)[:L] * 55) * 1.6
    for _ in range(n):
        t0 = r.exponential(d * .30); s = r.uniform(.3, 1.); v = s * r.uniform(.15, .5); f0 = r.uniform(2300, 5600) / s ** .5; m = f0 * np.array([1, 1.71, 2.63, 3.37]); dec = r.uniform(28, 90)
        for _ in range(r.integers(1, 5)):
            t = T(r.uniform(.03, .11)); y = sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * dec * (1 + i)) / (i + 1) for i, f in enumerate(m) if f < 17000); i = int(t0 * SR)
            if i + len(y) < len(out): out[i:i + len(y)] += y * v
            t0 += r.uniform(.03, .14); v *= r.uniform(.35, .7)
    return out / (np.abs(out).max() + 1e-9)


def steel(r, d, f0, f1):
    """Stick and slip: irregular small releases ringing through a long beam."""
    n = int(d * SR); hits = np.zeros(n); t = 0.
    while t < d - .01: u = t / d; hits[int(t * SR)] += r.uniform(.3, 1.) * np.sin(np.pi * u) ** .7 * (r.random() > .12); t += r.uniform(.6, 1.5) / ((f0 + (f1 - f0) * u) * .55)
    q = T(.35); ir = sum(np.sin(2 * np.pi * f * q + r.uniform(0, 6)) * np.exp(-q * (9 + f * .012)) * g for f, g in ((92, .8), (147, 1.), (231, .9), (388, .7), (607, .5), (934, .4), (1480, .22), (2210, .12))); m = 1 << int(np.ceil(np.log2(n + len(q)))); y = np.fft.irfft(np.fft.rfft(hits, m) * np.fft.rfft(ir, m), m)[:n]; y += noise(r, n, 200, 1800) * np.sin(np.pi * T(d)[:n] / d) * rough(r, n, 30, .9) * y.std(); return y / (np.abs(y).max() + 1e-9)


def bubbles(r, d, n, lo=.8, hi=7., rate=1.):
    """Gel and water: bubbles of lo-hi mm radius; f = 3.26 / r, climbing as they reach the surface."""
    out = np.zeros(int((d + .25) * SR))
    for _ in range(n):
        a = np.exp(r.uniform(np.log(lo), np.log(hi))); f = 3260 / a; dec = .13 * f ** .75; t = T(min(5 / dec, .22)); y = np.sin(2 * np.pi * np.cumsum(f * (1 + r.uniform(.0, .10) * dec * t * rate)) / SR) * np.exp(-t * dec) * np.minimum(t * 3000, 1) * a ** .9; i = int(r.beta(1.4, 2.4) * d * SR); y = y[:len(out) - i]; out[i:i + len(y)] += y * r.uniform(.3, 1.)
    return out / (np.abs(out).max() + 1e-9)


def squelch(r, d, k=1.):
    n = int((d + .25) * SR); y = bubbles(r, d, int(110 * d) + 14, 1.5, 9.)[:n]; t = T(d + .25)[:len(y)]; return y * .8 + noise(r, len(y), 180, 1500) * rough(r, len(y), 45, 1.) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .6 * .5


# What a blow sounds like depends on what is hit. (sub from, sub to, decay, level | air low, high, decay, level | contact level, decay | ringing parts, their decay, level | gel)
HITS = {'gel': (90, 46, 13, .35, 220, 1500, 20, 1.0, .10, 90, (), 0, 0, 1.0), 'stone': (118, 50, 12, .75, 140, 950, 30, 1.0, 1.0, 170, (318, 527, 874, 1430), 42, .32, .12), 'crack': (150, 80, 24, .28, 800, 9000, 34, 1.2, 1.5, 320, (), 0, 0, .10),
        'ground': (74, 33, 6.5, 1.15, 40, 210, 8, 1.1, .15, 60, (), 0, 0, .15), 'hollow': (96, 58, 14, .45, 100, 520, 17, .8, .35, 120, (91, 148, 239, 372, 561), 11, .55, 0.), 'metal': (84, 52, 14, .40, 300, 2400, 40, .6, .9, 240, (173, 411, 688, 1190, 1920, 2870), 6.5, .42, 0.),
        'brick': (105, 64, 20, .40, 260, 2700, 46, 1.1, .8, 150, (640, 1130, 1720), 60, .22, .05), 'deep': (132, 29, 4.2, 1.4, 60, 420, 11, 1.1, .8, 200, (), 0, 0, .30)}


def body(r, heavy=True, kind=None):
    """One blow. No two are alike: pitch, length and balance are drawn afresh each time, and brittle things break in two or three quick steps."""
    f0, f1, fd, fg, lo, hi, nd, ng, cg, cd, modes, md, mg, gel = HITS[kind or r.choice(list(HITS))]; v = lambda x, w=.16: x * r.uniform(1 - w, 1 + w); n = int(1.3 * SR); t = T(1.3); scale = r.uniform(.84, 1.2)
    y = np.sin(2 * np.pi * np.cumsum(v(f1) * scale + v(f0 - f1) * np.exp(-t * v(38, .4))) / SR) * np.exp(-t * v(fd)) * fg * (1 if heavy else .6) + noise(r, n, lo * scale, hi * scale) * np.exp(-t * v(nd)) * ng + noise(r, n, 1100, 7500, .4) * np.exp(-t * v(cd)) * cg * .55
    for m in modes: y += np.sin(2 * np.pi * m * scale * r.uniform(.96, 1.04) * t + r.uniform(0, 6)) * np.exp(-t * md * r.uniform(.7, 1.5) * (m / modes[0]) ** .35) * mg * r.uniform(.4, 1.)
    if kind in ('brick', 'stone', 'crack', 'hollow'):
        for gap in np.cumsum(r.uniform(.018, .07, r.integers(1, 4))): i = int(gap * SR); y[i:] += y[:n - i].copy() * r.uniform(.2, .5) * (-1) ** r.integers(2)
    y *= np.minimum(t / .0012, 1)
    if gel > .02: q = squelch(r, r.uniform(.16, .42)) * .55 * gel; y[int(.010 * SR):int(.010 * SR) + len(q)] += q[:n - int(.010 * SR)]
    return y


def blast(r, d):
    n = int(d * SR); t = T(d); tone_ = r.uniform(.72, 1.4); y = sum(noise(r, n, lo * tone_, hi * tone_, .6) * np.exp(-t * z * r.uniform(.7, 1.4)) * g * r.uniform(.45, 1.35) for lo, hi, z, g in ((22, 70, 1.5, 1.5), (60, 220, 2.6, 1.2), (200, 800, 5., .85), (700, 3000, 11., .55), (2500, 11000, 32., .45))) * np.minimum(t / .0015, 1)
    y *= rough(r, n, 11, .35); i = int(.0015 * SR); y[:i * 4] += np.interp(np.arange(i * 4), (0, i * .3, i * 2.5, i * 4), (0, 1.8, -.9, 0)); return np.tanh(y * 1.5)


def air(r, d, lo, hi, peak=.6):
    """Something large passing: the centre of the noise rises towards you and drops as it leaves."""
    n = int(d * SR); u = np.arange(n) / n; e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.6); c = np.interp(u, (0, peak, peak + .12, 1), (.25, 1., .62, .3)); fs = np.geomspace(lo, hi, 6); y = sum(noise(r, n, f * .7, f * 1.5, .5) * np.exp(-((np.log(f) - np.log(lo) - c * np.log(hi / lo)) / .55) ** 2) for f in fs); return y * e * rough(r, n, 24, .4) * .8


def crackle(r, d, rate, lo=1200, hi=7000):
    """Fire, or current jumping: sparse uneven snaps over a low breath."""
    n = int(d * SR); x = np.zeros(n); k = r.poisson(rate * d); x[r.integers(0, n, k)] = r.pareto(1.8, k).clip(0, 6) * r.choice((-1, 1), k); m = 1 << int(np.ceil(np.log2(n + 1))); f = np.fft.rfftfreq(m, 1 / SR); y = np.fft.irfft(np.fft.rfft(x, m) / (1 + (lo / np.maximum(f, 1)) ** 2) / (1 + (f / hi) ** 4), m)[:n]; return y / (np.abs(y).max() + 1e-9)


def wind(r, d, lo, hi, speed=.6): n = int(d * SR); return noise(r, n, lo, hi) * rough(r, n, speed * 2, .75) * np.minimum(np.minimum(T(d)[:n] / .5, 1), (d - T(d)[:n]) / .5)


def collapse(r, d, floors=7):
    """A building coming down, in the order it happens: frame snaps, storeys land on each other faster and faster, the heap roars, dust settles. Stereo."""
    n = int((d + 2.6) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); u = np.clip(t / d, 0, 1)
    def add(at, y, pan, g):
        i = int(at * SR); y = y[:n - i]; a = (pan + 1) * np.pi / 4; out[i:i + len(y), 0] += y * g * np.cos(a); out[i:i + len(y), 1] += y * g * np.sin(a)
    for i in range(5): add(r.uniform(0, .25) * d, blast(r, .5) * np.exp(-T(.5) * 9), r.uniform(-.5, .5), .35)
    add(0, steel(r, d * .7, 70, 30), -.3, .45); add(.1 * d, steel(r, d * .6, 48, 90), .4, .35)
    for i in range(floors): at = d * (.18 + .72 * ((i + 1) / floors) ** .62); add(at, body(r, True, ('hollow', 'stone', 'brick', 'ground')[(i * 3 + floors) % 4]) * 1.1, r.uniform(-.4, .4), .55 + .06 * i); add(at, blast(r, 1.5), r.uniform(-.3, .3), .40 + .05 * i); add(at + .02, stones(r, .5, 40, 1.5), r.uniform(-.7, .7), .40)
    swell = np.where(t < d, .15 + .85 * u ** 1.5, np.exp(-(t - d) * 1.7))
    for pan in (-.6, .6): add(0, (noise(r, n, 24, 95) * 1.3 + noise(r, n, 80, 420) * .9 + noise(r, n, 300, 2200, .8) * .40) * swell * rough(r, n, 14, .6), pan, .85); add(.3 * d, stones(r, d, 150, 1.2), pan, .55); add(.75 * d, wind(r, min(2.4, n / SR - .75 * d - .05), 500, 3800, 2), pan, .14)
    return out / np.abs(out).max()


# ---- techniques: what the two of them throw at each other. Energy has no real sound, so each is made of things that do: current, flame, air, tearing metal.
def current(r, d, hum=110., k=1.):
    """An arc held between two points: a rasping hum that jumps in strength, and the snaps that go with it."""
    n = int(d * SR); t = T(d)[:n]; f = hum * (1 + .03 * np.interp(t, np.linspace(0, d, int(d * 40) + 2), r.normal(size=int(d * 40) + 2))); ph = np.cumsum(f) / SR; saw = (2 * (ph % 1) - 1) ** 5; jump = np.interp(t, np.linspace(0, d, int(d * 22) + 2), r.random(int(d * 22) + 2) ** 2.2)
    y = noise(r, n, 1500, 9000, .2) * (np.abs(saw) ** .5) * jump * 1.5 + saw * jump * .30 + crackle(r, d, 70)[:n] * .9 + noise(r, n, 80, 320) * .4; return y * k


def plasma(r, d, f0, f1, k=1.):
    """A burning sphere: flame noise breathing through a moving throat, over a low unsteady growl."""
    n = int(d * SR); u = np.arange(n) / n; wob = np.interp(u, np.linspace(0, 1, int(d * 9) + 3), r.normal(size=int(d * 9) + 3)); f = (f0 * (f1 / f0) ** u) * (1 + .05 * wob); ph = 2 * np.pi * np.cumsum(f) / SR; grow = np.sin(ph + 2.2 * np.sin(ph * .5 + wob)) + .6 * np.sin(1.503 * ph + 1.4 * np.sin(ph * .25)); flame = sum(noise(r, n, c, c * 2.1, .4) * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(s * (1 + .4 * wob)) / SR + p)) for c, s, p in ((160, 5.3, 0), (420, 7.7, 2), (1100, 11., 4), (2800, 16., 1)))
    return (np.tanh(1.8 * grow) * .40 + flame * .55) * rough(r, n, 20, .35) * k


def gather(r, d, k=1.):
    """Power drawn in: air rushing towards one point, rising, cut off dead at the end."""
    n = int(d * SR); u = np.arange(n) / n; y = sum(noise(r, n, c, c * 1.8, .4) * np.exp(-((u * 4.2 - i) / 1.1) ** 2) * (.7 + .1 * i) for i, c in enumerate((90, 220, 520, 1250, 3000))) + plasma(r, d, 48, 190)[:n] * u * .7; return y * u ** 1.5 * np.minimum((1 - u) * n / 300, 1) * k


def loose(r, d, k=1.):
    """Power let go: a crack, a chest-deep push, a tail of torn air sliding down."""
    n = int(d * SR); t = T(d)[:n]; y = blast(r, d)[:n] * r.uniform(.5, .95) + np.sin(2 * np.pi * np.cumsum(r.uniform(27, 44) + r.uniform(60, 210) * np.exp(-t * r.uniform(5, 16))) / SR) * np.exp(-t * r.uniform(2., 5.)) * r.uniform(.6, 1.1); fc = 600 + r.uniform(3000, 9000) * np.exp(-t * r.uniform(3, 8)); y += noise(r, n, 350, 9000, .2) * np.exp(-t * 3.6) * np.sin(2 * np.pi * np.cumsum(fc * .012) / SR) * .75 + current(r, d, 90)[:n] * np.exp(-t * 4) * .5; return np.tanh(y * 1.3) * k


def slash(r, k=1.):
    """A cut: air parted, one edge of tearing steel, and the after-ring."""
    d = .75; n = int(d * SR); t = T(d)[:n]; e = np.minimum(t / .035, 1) ** 2 * np.exp(-np.maximum(t - .035, 0) * 15); y = noise(r, n, 2200, 12000, .1) * e * 1.5 + noise(r, n, 500, 2600) * np.roll(e, int(.02 * SR)) * 1.1 + noise(r, n, 50, 180) * np.exp(-t * 9) * np.minimum(t / .03, 1) * .9
    return (y + sum(np.sin(2 * np.pi * f * t * (1 - .02 * t)) * np.exp(-t * z) * g for f, z, g in ((2130, 9, .10), (3390, 12, .08), (5170, 17, .06))) * np.minimum(t / .03, 1)) * k


def implode(r, d, k=1.):
    """Attraction: everything sucked to a point, a shut-off, a dull inward thud."""
    a = gather(r, d); n = len(a) + int(.7 * SR); y = np.zeros(n); y[:len(a)] = a; t = T(.7); y[len(a):len(a) + len(t)] += (np.sin(2 * np.pi * np.cumsum(28 + 70 * np.exp(-t * 14)) / SR) * np.exp(-t * 5) * 1.2 + noise(r, len(t), 60, 600) * np.exp(-t * 16))[:n - len(a)]; return y * k


# ---- the summoning, the breaking shell, bent space
def through(y, modes):
    """Resonances (Hz, width, strength) applied to a signal: a chest, a throat, a hull."""
    m = 1 << int(np.ceil(np.log2(len(y)))); f = np.fft.rfftfreq(m, 1 / SR); return np.fft.irfft(np.fft.rfft(y, m) * (.03 + sum(g / (1 + ((f - c) / w) ** 2) for c, w, g in modes)), m)[:len(y)]


def roar(r, d, f0, throat=1.):
    """After the first Godzilla, whose voice was a rough glove dragged along a slack double-bass string: stick and slip at the pitch of a huge string,
    broken up by a throat that opens and shuts, through a chest and a mouth that widens."""
    n = int(d * SR); u = np.arange(n) / n; drift = np.interp(u, np.linspace(0, 1, int(d * 13) + 3), r.normal(size=int(d * 13) + 3)); f = f0 * np.interp(u, (0, .22, .6, 1), (.72, 1.25, 1.1, .55)) * (1 + .035 * drift); ph = np.cumsum(f) / SR
    k = np.floor(ph).astype(int); jit = r.uniform(.45, 1., k[-1] + 2); slip = (1 - ph % 1) ** 3 * jit[k]; gug = .45 + .55 * np.abs(np.sin(np.pi * np.cumsum(f * .13) / SR + .6 * drift)); y = (slip - slip.mean()) * 1.6 + noise(r, n, 120, 5200, .5) * slip * 1.5 + .5 * np.sin(np.pi * ph)
    low = through(y, ((95, 40, 1.1), (190, 60, 1.), (330, 80, .8), (560, 110, .6), (900, 160, .35))); wide = through(y, ((140, 50, .8), (420, 90, 1.), (780, 140, .9), (1350, 240, .6), (2500, 500, .35))); e = np.minimum(u / .10, 1) ** 1.3 * np.clip((1 - u) / .35, 0, 1) ** .8; o = np.interp(u, (0, .3, .7, 1), (.1, 1, .8, .1)); y = np.tanh((low * (1 - .5 * o) + wide * o) * (gug * throat + 1 - throat) * 3.2 / (low.std() * 3)); return y * e


def gong(r, d, f0):
    t = T(d); return sum(g * np.sin(2 * np.pi * f0 * m * t * (1 + .002 * np.exp(-t * 2)) + r.uniform(0, 6)) * np.exp(-t * z) * (1 - np.exp(-t * a)) for m, g, z, a in ((.5, .8, .5, 60), (1, 1., .7, 80), (1.19, .7, .9, 60), (1.52, .55, 1.1, 30), (2.03, .6, 1.3, 20), (2.71, .4, 1.8, 14), (3.63, .3, 2.4, 10), (5.1, .22, 3.2, 8), (7.3, .15, 4., 6))) / 3


def slower(y, k): return np.interp(np.arange(int(len(y) * k)) / k, np.arange(len(y)), y)


def shatter(r, d=1.7):
    """A shell the size of a district: it gives with one crack, great plates drop slowly under a rain of small ones, and the space inside lets out its breath. Stereo."""
    n = int((d + 1.6) * SR); out = np.zeros((n, 2))
    def add(at, y, pan, g): i = int(at * SR); y = y[:n - i]; a = (pan + 1) * np.pi / 4; out[i:i + len(y), 0] += y * g * np.cos(a); out[i:i + len(y), 1] += y * g * np.sin(a)
    add(0, blast(r, 1.2), 0, .8); t = T(.12); add(0, noise(r, len(t), 1500, 14000, 0) * np.exp(-t * 40), 0, 1.3)
    for p in (-.8, -.3, .3, .8): add(r.uniform(0, .05), shards(r, d * .8, 110), p, .75); add(r.uniform(0, .12), slower(shards(r, d * .4, 34), 2.6), -p, .85); add(r.uniform(.1, .4), slower(shards(r, d * .25, 12), 4.5), p, .7)
    for j in range(7): add(.10 + d * (j / 7) ** 1.3, slower(shards(r, .12, 26), r.uniform(1.3, 2.4)), r.uniform(-.8, .8), .55)
    add(.05, air(r, d, 140, 2600, .2), 0, .5); return out / np.abs(out).max()


def bend(y, delay):
    """Read a sound at a moving distance: the pitch follows the speed, as if the space it crosses were stretched."""
    n = len(y); return np.interp(np.clip(np.arange(n) - delay, 0, n - 1), np.arange(n), y)


def warp(r, d, inward=True, k=1.):
    """Bent space. Attraction: each pulse swells and is swallowed, everything sinks in pitch. Repulsion: each pulse bursts and thins out, rising."""
    n = int(d * SR); t = np.arange(n) / SR; u = t / d; rate = 2.2 + 4.5 * u ** 1.4; ph = np.cumsum(rate) / SR; saw = ph % 1; pulse = saw ** 2.2 * np.minimum((1 - saw) * 14, 1) if inward else np.exp(-saw * 3.4) * np.minimum(saw * 30, 1)
    glide = sum(np.sin(2 * np.pi * np.cumsum(b * 2 ** (((-ph if inward else ph) * .5 + i) % 4 - 1)) / SR + i) * np.sin(np.pi * (((-ph if inward else ph) * .5 + i) % 4) / 4) ** 2 for i in range(4) for b in ((62., 93.4) if inward else (93., 141.)))
    y = glide * .22 + plasma(r, d, *((130, 62) if inward else (92, 240)))[:n] * .5 + noise(r, n, 300, 6500, .3) * .55; y = bend(y, SR * (.030 + .016 * np.sin(2 * np.pi * ph * .5) + .008 * np.sin(2 * np.pi * 7.3 * t) * u))
    sweep = SR * (.0004 + .0075 * (.5 + .5 * np.cos(2 * np.pi * ph * .5)) ** 2); z = y.copy()
    for g, m in ((.85, 1), (.62, 2), (.42, 3)): z += (-1) ** (m if inward else 0) * g * bend(y, sweep * m)          # a comb whose teeth slide: the hollow, tube-like turning
    return np.tanh(z * (.30 + .70 * pulse) * .75) * k
