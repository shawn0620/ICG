"""The weight under the orchestra: massed taiko, booms, distorted low brass (the "braam"), a trembling sub bass, risers.
Method taken from published tutorials (see README): build each hit from the bottom up out of separate layers, stack the brass in octaves,
let the drums play sixteenths with moving accents, and take everything away for a moment before a big downbeat. All sound is computed here."""
from math import pi
import numpy as np

SR = 48000
hz = lambda m: 440. * 2 ** ((np.asarray(m, float) - 69) / 12)


def band(r, n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(r.normal(size=n)) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), n); return y / np.abs(y).max()


def skin(f0, f1, decay, d, modes, drive, seed):
    """A big drum in two parts: the skin, and the stick on it. Hard blows get more stick."""
    r = np.random.default_rng(seed); n = int(d * SR); t = np.arange(n) / SR; ph = 2 * pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 24)) / SR
    y = np.sin(ph) * np.exp(-t * decay) + modes * sum(g * np.sin(ph * m * r.uniform(.98, 1.02) + r.uniform(0, 6)) * np.exp(-t * decay * (1.2 + m)) for m, g in ((1.59, .55), (2.14, .38), (2.65, .25), (3.16, .18), (4.06, .10)))
    return np.tanh(drive * y * np.minimum(t / .0015, 1)) / np.tanh(drive) * np.clip((d - t) / .05, 0, 1), band(r, n, 500, 3600) * np.exp(-t * 55) + .5 * band(r, n, 160, 900) * np.exp(-t * 26)


KIT = {'oda': (98, 52, 3.8, 1.5, .8, 1.8, 5, .8, .55), 'mid': (165, 92, 8., .7, 1., 1.5, 5, .9, .8), 'rim': (520, 410, 26., .25, .9, 1.2, 4, 1., 1.), 'boom': (88, 35, 1.55, 2.8, .12, 2.4, 1, 0., .12)}      # f0 f1 decay length modes drive players width stick


def drums(hits, n):
    """hits = [(time, kind, force)]. Every section is several players who never land quite together."""
    r = np.random.default_rng(77); out = np.zeros((n, 2)); take = {k: [skin(*q[:6], 100 + 10 * i + j) for j in range(4)] for i, (k, q) in enumerate(KIT.items())}
    for at, kind, v in hits:
        *_, men, width, stick = KIT[kind]
        for m in range(men):
            a, b = take[kind][r.integers(4)]; w = v * r.uniform(.85, 1.1); y = a * w + b * stick * w ** 2.2; i = max(int((at + (r.normal(.004, .006) if men > 1 else 0)) * SR), 0); y = y[:n - i]; pan = ((m / max(men - 1, 1)) * 2 - 1) * width; g = (pan + 1) * pi / 4
            out[i:i + len(y), 0] += y * np.cos(g) / men ** .7; out[i:i + len(y), 1] += y * np.sin(g) / men ** .7
    return out


CUT = np.array([140., 300., 600., 1200., 2400., 4800.])


def brass(note, d, v, seed, stab=False):
    """Low brass in stacked octaves, slightly out of tune with itself, opening like a mouth and driven until it growls."""
    r = np.random.default_rng(seed); n = int((d + .5) * SR); t = np.arange(n) / SR; S = 2048; out = np.zeros(n)
    peak = 700 + 2600 * v; fc = 160 + (peak - 160) * np.minimum(t / (.018 if stab else .10), 1) ** 1.3 * (.22 + .78 * np.exp(-t * (7 if stab else 1.7))); pos = np.clip(np.interp(np.log(fc), np.log(CUT), np.arange(6)), 0, 4.999); lo = pos.astype(int); mixf = pos - lo
    for off, g, men in (((0, 1., 3), (12, .8, 3)) if stab else ((-12, .55, 1), (0, 1., 4), (7, .38, 2), (12, .75, 4), (24, .22, 2))):
        f = float(hz(note + off)); k = np.arange(1, min(int(9000 / f), 200) + 1); tab = []
        for c in CUT: z = np.zeros(S // 2 + 1, complex); z[k] = -1j * np.exp(-(k * f / c) ** 1.2) / k ** .85; q = np.fft.irfft(z, S) * S / 2; tab.append(np.r_[q, q[0]])
        tab = np.array(tab)
        for _ in range(men):
            cents = r.normal(0, 7) - 45 * np.exp(-t * 22) - (0 if stab else 25 * np.clip((t - d * .7) / (d * .5), 0, 1)) + 4 * np.sin(2 * pi * r.uniform(4, 5.5) * t + r.uniform(0, 6)); ph = (np.cumsum(f * 2 ** (cents / 1200)) / SR + r.random()) % 1 * S; i = ph.astype(int); u = ph - i
            y = [tab[lo + o, i] * (1 - u) + tab[lo + o, np.minimum(i + 1, S)] * u for o in (0, 1)]; out += g / men ** .6 * (y[0] * (1 - mixf) + y[1] * mixf)
    env = np.minimum(t / (.008 if stab else .03), 1) * (np.exp(-t * 5) if stab else .45 + .55 * np.exp(-t * 1.5)) * np.clip((d + (.08 if stab else .45) - t) / (.08 if stab else .5), 0, 1)
    growl = 1 if stab else 1 + .28 * np.sin(2 * pi * 23 * t + 1.2 * np.sin(2 * pi * 3.1 * t)) * np.exp(-t * .5)                       # the flutter that makes it shake
    return np.tanh(out * env * growl * (1.1 + 1.1 * v)) * v


def sub(line, level, pulse, n):
    """One unbroken sine under everything, folded into 33-62 Hz, beating in time. Saturated, so small speakers still hear its overtones.
    line = [(time, midi)], level and pulse = [(time, value)] and [(time, beats a second, depth)]."""
    H = 48; m = n // H; t = np.arange(m) * H / SR; note = np.zeros(m)
    for a, x in line:
        while x > 35: x -= 12
        while x < 24: x += 12
        note[int(a * SR / H):] = x
    note = np.convolve(np.pad(note, 25, 'edge'), np.hanning(51) / np.hanning(51).sum(), 'valid'); amp = np.interp(t, *zip(*level)); rate = np.interp(t, [q[0] for q in pulse], [q[1] for q in pulse]); depth = np.interp(t, [q[0] for q in pulse], [q[2] for q in pulse]); beat = (np.cumsum(rate) * H / SR) % 1
    amp = amp * (1 - depth * (1 - np.exp(-beat * 2.6) * np.minimum(beat * 14, 1))); up = lambda x: np.interp(np.arange(n) / H, np.arange(m), x); a = up(amp); ph = 2 * pi * np.cumsum(up(hz(note))) / SR
    return (np.sin(ph) * .8 + .30 * np.tanh(3.5 * np.sin(ph) * (.4 + a)) + .16 * np.sin(2 * ph) + .10 * np.sin(3 * ph)) * a


def rise(events, n):
    """Air drawn in towards a downbeat: (start, downbeat, force)."""
    r = np.random.default_rng(5); out = np.zeros((n, 2))
    for a, b, k in events:
        L = int((b - a) * SR); u = np.arange(L) / L
        for c in (0, 1):
            y = sum(band(r, L, f, f * 2.2) * np.clip(1 - np.abs(u * 4 - i) / 1.6, 0, 1) for i, f in enumerate((180, 420, 900, 1900, 3800))); tone = sum(np.sin(2 * pi * np.cumsum(f * 2 ** (u ** 1.6 * 1.0)) / SR + c) for f in (87.3, 130.8, 174.6, 175.9)) / 4
            i = int(a * SR); out[i:i + L, c] += (y * .55 + tone * .5) * u ** 2.4 * (.75 + .25 * np.sin(2 * pi * np.cumsum(6 + 14 * u) / SR)) * np.minimum((1 - u) * L / 480, 1) * k
    return out
