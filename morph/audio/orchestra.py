"""Copied from the author's earlier film in this homework (nightfall/score.py): the modelled strings, choir, organ, kettledrum and hall. Only the instruments, not the music."""
from concurrent.futures import ProcessPoolExecutor
from math import pi
from pathlib import Path
import wave
import zlib
import numpy as np
import epic

SR, END = 48000, 40.
hz = lambda m: 440. * 2 ** ((m - 69) / 12)
NAME = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def p(x):
    """'Ab4 C5' -> [68, 72]; '-' is a rest."""
    return [None if q == '-' else NAME[q[0]] + q.count('b') - 2 * q.count('b') + q.count('#') + 12 * (int(q[-1]) + 1) for q in x.split()]


def load(path):
    with wave.open(str(path)) as w: ch, sw, sr, n = w.getparams()[:4]; raw = w.readframes(n)
    if sw == 3: b = np.frombuffer(raw, 'u1').reshape(-1, 3); x = (b[:, 0].astype('i4') | b[:, 1].astype('i4') << 8 | b[:, 2].astype('i1').astype('i4') << 16) / 8388608.
    else: x = np.frombuffer(raw, {1: 'u1', 2: '<i2', 4: '<i4'}[sw]) / {1: 128., 2: 32768., 4: 2147483648.}[sw] - (sw == 1)
    x = x.reshape(-1, ch).mean(1); m = int(len(x) * SR / sr); return np.interp(np.arange(m) * sr / SR, np.arange(len(x)), x)


# ---- instruments -------------------------------------------------------------------------------------------
# A bowed string is a sum of partials that slide through the fixed resonances of a wooden body, so vibrato changes the colour and not only the pitch.
AXIS = np.geomspace(20, 20000, 1200)


def body(size, seed):
    r = np.random.default_rng(seed); f = AXIS * size; l = np.log2(f)
    g = .10 + sum(a * np.exp(-((l - np.log2(c)) / w) ** 2) for c, w, a in ((285, .13, .8), (465, .11, .95), (560, .10, .9), (980, .30, .6), (1550, .22, .42), (2600, .42, .95), (4100, .35, .30)))
    return g * 10 ** (sum(r.uniform(1., 2.4) * np.sin(l * r.uniform(7, 34) + r.uniform(0, 6.3)) for _ in range(9)) / 20) / (1 + (f / 6200) ** 4)


FORM = {'cho': ((640, 105, 1.), (1080, 130, .55), (2750, 260, .20), (3600, 350, .13)), 'chm': ((520, 95, 1.), (900, 120, .55), (2500, 230, .17), (3100, 300, .10)), 'chu': ((370, 80, 1.), (800, 120, .32), (2600, 260, .09), (3400, 350, .06))}


def colour(inst):
    if inst in FORM: return .035 + sum(a * np.exp(-((AXIS - c) / w) ** 2) for c, w, a in FORM[inst]) + .55 * np.exp(-(AXIS / 330) ** 2)      # an open throat: vowels do not move with the pitch
    if inst in ('hn', 'tb'): return 1 / (1 + (AXIS / (1500 if inst == 'hn' else 2300)) ** 3) + .25 * np.exp(-((np.log2(AXIS / 1200)) / .5) ** 2)
    return body(*INST[inst][:2])


INST = {'cho': (1., 21, 1.05), 'chu': (1., 22, 1.15), 'chm': (1., 23, 1.0), 'hn': (1., 24, .75), 'tb': (1., 25, .55), 'solo': (1., 11, 1.02), 'vn': (1., 12, 1.12), 'va': (.80, 13, 1.12), 'vc': (.42, 14, 1.05), 'cb': (.27, 15, 1.1)}
SMOOTH = lambda x, n: np.convolve(x, np.ones(n) / n, 'same')


def bowed(inst, notes, art, seed):
    """One player, one unbroken line. notes = [(midi or None, seconds, loudness)]. art: spic, det, leg, trem."""
    size, bs, tilt = INST[inst]; B = colour(inst); voice = inst in FORM; horn = inst in ('hn', 'tb'); r = np.random.default_rng(seed); solo = inst == 'solo'; H = 48; tail = .8 if art == 'sus' else .16
    n = int((sum(q[1] for q in notes) + tail) * SR / H) + 1; t = np.arange(n) * H / SR; m = np.zeros(n); e = np.zeros(n); br = np.zeros(n); nz = np.zeros(n); vib = np.zeros(n); at = 0.; last = next(q[0] for q in notes if q[0])
    for k, (note, d, v) in enumerate(notes):
        late = 0 if solo else r.normal(0, .022 if voice else .006); a, b = at + late, at + d + late; i, j = max(int(a * SR / H), 0), int(b * SR / H); at += d
        m[i:] = note or last; last = note or last
        if note is None: continue
        L = max(j - i, 2); u = np.arange(L + int(tail * SR / H)); u = u[:n - i] * H / SR; v = v * (1 if solo else r.uniform(.9, 1.08))
        if art == 'sus': q = np.minimum(u / (.09 if horn else .20), 1) ** 1.2 * np.clip((d + .42 - u) / .55, 0, 1)
        elif art == 'spic': q = np.minimum(u / .007, 1) * np.exp(-u / (.055 + .22 * d)) * np.clip((d * .92 + .03 - u) / .03, 0, 1)
        elif art == 'leg': q = (.55 + .45 * np.minimum(u / .05, 1)) * np.clip((d + .035 - u) / .04, 0, 1) if notes[k - 1][0] and k else np.minimum(u / .07, 1) ** .8 * np.clip((d + .035 - u) / .04, 0, 1)
        else: q = np.minimum(u / (.012 if d < .2 else .03), 1) * (1 - .22 * np.minimum(u / max(d, .1), 1)) * np.clip((d + .012 - u) / .03, 0, 1)
        if d > .45 and art in ('leg', 'det'): q = q * (.80 + .20 * np.sin(pi * np.clip(u / d, 0, 1))) * np.clip((d + .12 - u) / .16, 0, 1) if k == len(notes) - 1 else q * (.82 + .18 * np.sin(pi * np.clip(u / d, 0, 1)))
        if art == 'trem': f = 13.5 + r.normal(0, .8); q = q * (.42 + .58 * np.abs(np.sin(pi * f * u + r.uniform(0, 3))) ** .7)
        s = slice(i, i + len(u)); e[s] = np.maximum(e[s], q * v); br[s] = np.maximum(br[s] * (np.arange(len(u)) > L), v); nz[s] += np.exp(-u / .018) * v * (.5 if art == 'leg' else 1.)
        if d > .22: vib[s] = np.maximum(vib[s], np.clip((u - .10) / .22, 0, 1) * np.clip((d + .05 - u) / .06, 0, 1))
    m = SMOOTH(np.pad(m, 40, 'edge'), 61 if voice else 21 if art in ('leg', 'sus') else 5)[40:-40] + (.27 if solo else .20 if voice else .03 if horn else .13) * vib * np.sin(2 * pi * np.cumsum((5.7 if solo else 5.4 + r.normal(0, .35)) + .5 * SMOOTH(r.normal(size=n), 60) * 7) * H / SR + r.uniform(0, 6)) * (1 + .3 * np.sin(t * 2.1))
    m = m + SMOOTH(r.normal(size=n), 90) * .30 + (0 if solo else r.normal(0, .075 if voice else .045)); e = SMOOTH(e, 90 if art == 'sus' else 5) * (1 + .9 * SMOOTH(r.normal(size=n), 24) * .5)
    N = n * H; T_ = np.arange(N) / H; G = np.arange(n); f = hz(m); fa = np.interp(T_, G, f); ph = 2 * pi * np.cumsum(fa) / SR + r.uniform(0, 6); y = np.zeros(N); top = min(int(11500 / f.min()), 56)
    for k in range(1, top + 1):
        g = np.interp(k * f, AXIS, B)* (np.exp(-k * f / (420 + 2600 * np.clip(e, 0, 1.2) ** 1.4)) * 2.2 if horn else 1.) * k ** -(tilt + .75 * (1 - np.clip(br * 1.05, 0, 1))) * e * np.clip(e / np.maximum(br, .05) * 1.3, 0, 1) ** (.028 * k) * (k * f < 11500)
        if g.max() > 1e-4: y += np.interp(T_, G, g) * np.sin(k * ph + 2.1 * k * k % 6.28)
    hiss = np.fft.irfft(np.fft.rfft(r.normal(size=N)) * np.interp(np.fft.rfftfreq(N, 1 / SR), AXIS, B * AXIS * size / (AXIS * size + 900)), N); return y + hiss * np.interp(T_, G, (.075 if voice else .010 if horn else .030) * e + (0 if voice or horn else .11) * nz * (e > 0)) * (1.25 if solo else .8)


def organ(notes, seed):
    r = np.random.default_rng(seed); out = np.zeros(int((sum(q[1] for q in notes) + .4) * SR) + 1); at = 0.
    for note, d, v in notes:
        if note is not None:
            u = np.arange(int((d + .35) * SR)) / SR; f = hz(note); y = sum(g * np.sin(2 * pi * f * h * (1 + r.normal(0, .0009)) * u + r.uniform(0, 6)) for h, g in ((.5, .7), (1, 1.), (1.0015, .6), (2, .75), (3, .34), (4, .42), (5, .10), (6, .16), (8, .20), (12, .07)) if f * h < 9000)
            i = int(at * SR); out[i:i + len(u)] += (y * np.minimum(u / .05, 1) * np.clip((d + .3 - u) / .3, 0, 1) * v)[:len(out) - i]
        at += d
    return out * .22


def drum(notes, seed):
    """Kettledrum: the head's true mode ratios, tuned to the note."""
    r = np.random.default_rng(seed); out = np.zeros(int((sum(q[1] for q in notes) + 1.8) * SR) + 1); at = 0.
    for note, d, v in notes:
        if note is not None:
            u = np.arange(int(1.8 * SR)) / SR; f = hz(note) * (1 + .03 * np.exp(-u * 30)); y = sum(g * np.sin(2 * pi * np.cumsum(f * h) / SR) * np.exp(-u * z) for h, g, z in ((1, 1., 2.6), (1.5, .6, 3.2), (1.98, .38, 4.2), (2.44, .22, 5.5), (.62, .45, 9.)))
            y = y * np.minimum(u / .002, 1) + SMOOTH(r.normal(size=len(u)), 9) * np.exp(-u * 60) * 1.6; i = int(at * SR); out[i:i + len(u)] += (y * v)[:len(out) - i]
        at += d
    return out * .55


def play(job):
    kind, notes, art, seed = job
    if kind == 'brass': return epic.brass(*notes, seed, art == 'stab')
    return bowed(kind, notes, art, seed) if kind in INST else organ(notes, seed) if kind == 'org' else drum(notes, seed)


SEAT = {'cho': (-.62, -.25, .12, .48, .70), 'chu': (-.55, -.15, .25, .60), 'chm': (-.45, -.12, .20, .52), 'hn': (-.42, -.22), 'tb': (.30, .48), 'solo': (-.10,), 'vn': (-.80, -.68, -.56, -.44, -.34, -.62), 'v2': (-.30, -.20, -.08, .04, .14, -.14), 'va': (.14, .30, .40), 'vc': (.46, .62, .54), 'cb': (.72, .60), 'org': (0.,), 'tim': (.22,)}
GAIN = {'cho': .52, 'chu': .44, 'chm': .72, 'hn': .15, 'tb': .12, 'solo': .85, 'vn': .74, 'v2': .66, 'va': 1.05, 'vc': 1.45, 'cb': 1.9, 'org': .62, 'tim': .60}          # balanced against each other with cache/parts.py


class Band:
    def __init__(self): self.jobs = []

    def line(self, who, at, end, notes, k=.7, k2=None, art='det'):
        """Notes share the time from at to end equally, or by weight when given as (name, weight). Loudness goes from k to k2."""
        if isinstance(notes, str): notes = [(q, 1.) for q in p(notes)]
        else: notes = [(p(q)[0], w) for q, w in notes]
        W = sum(w for _, w in notes); c = np.cumsum([0] + [w for _, w in notes]) / W; k2 = k if k2 is None else k2; accent = lambda i: 1.12 if len(notes) > 7 and i % 4 == 0 else 1.
        seq = [(q, w / W * (end - at), ((k + (k2 - k) * c[i]) * accent(i)) ** 1.35) for i, (q, w) in enumerate(notes)]
        for j, pan in enumerate(SEAT[who]): self.jobs.append((at, pan, GAIN[who] / len(SEAT[who]) ** .62, ({'v2': 'vn'}.get(who, who), seq, art, zlib.crc32(f'{who}{at:.3f}{j}'.encode()))))

    def part(self, who, end, *ev, art='sus'):
        """A line that never breaks: (time, note, loudness), each note lasting until the next one starts."""
        seq = [(p(q)[0], (ev[i + 1][0] if i + 1 < len(ev) else end) - t, k ** 1.35) for i, (t, q, k) in enumerate(ev)]
        for j, pan in enumerate(SEAT[who]): self.jobs.append((ev[0][0], pan, GAIN[who] / len(SEAT[who]) ** .62, ({'v2': 'vn'}.get(who, who), seq, art, zlib.crc32(f'{who}{ev[0]}{j}'.encode()))))

    def chord(self, at, end, top, k=.8, k2=None, art='det', who=('cb', 'vc', 'va', 'v2', 'vn')):
        for w, q in zip(who, top.split()):
            if q != '-': self.line(w, at, end, q, k, k2, art)

    def mix(self):
        b = np.zeros((int(SR * (END + 4)), 2))
        with ProcessPoolExecutor(12) as pool:
            for (at, pan, g, _), y in zip(self.jobs, pool.map(play, [j[3] for j in self.jobs], chunksize=1)):
                i = int(at * SR); y = y[:len(b) - i]; a = (pan + 1) * pi / 4; b[i:i + len(y), 0] += y * g * np.cos(a); b[i:i + len(y), 1] += y * g * np.sin(a)
        return b


def hall(x):
    """A stone church: early reflections, then a tail whose highs die first."""
    r = np.random.default_rng(1725); n = int(2.6 * SR); u = np.arange(n) / SR; fq = np.fft.rfftfreq(n, 1 / SR); out = np.zeros_like(x); M = 1 << 22
    for c in (0, 1):
        ir = sum(np.fft.irfft(np.fft.rfft(r.normal(size=n)) * np.exp(-((np.log2(np.maximum(fq, 20) / f0)) / .75) ** 2), n) * np.exp(-u * 6.9 / rt) for f0, rt in ((160, 2.3), (500, 2.2), (1500, 1.8), (4200, 1.1), (9000, .6))); ir *= np.minimum(u / .03, 1) * .0105
        for ms, g in ((13, .20), (21, .17), (34, .15), (47, .11), (68, .09)): ir[int((ms + 5 * c) * SR / 1000)] += g * (-1) ** (ms % 2)
        out[:, c] = np.fft.irfft(np.fft.rfft(.72 * x[:, c] + .28 * x[:, 1 - c], M) * np.fft.rfft(ir, M), M)[:len(x)]
    return out


AIM = ((28, -13.), (57, -7.), (113, -6.), (226, -7.), (452, -7.5), (905, -10.), (1810, -13.5), (3620, -16.5), (7800, -21.))


def master(b):
    """Nudge the octaves towards the aim (never more than 7 dB), then hold the peaks with a gain that moves, not by clipping."""
    n = len(b); f = np.fft.rfftfreq(n, 1 / SR); Z = np.fft.rfft(b, axis=0); P = (np.abs(Z) ** 2).sum(1); c = np.array([q[0] for q in AIM]); have = np.array([10 * np.log10(P[(f > x / 2 ** .5) & (f < x * 2 ** .5)].sum() / P.sum() + 1e-12) for x in c]); want = np.array([q[1] for q in AIM]); g = np.clip(want - have, -9, 7); print('  octave correction dB', np.round(g, 1))
    b = np.fft.irfft(Z * (10 ** (np.interp(np.log2(np.maximum(f, 1)), np.log2(c), g) / 20) * f ** 4 / (f ** 4 + 24. ** 4))[:, None], n, axis=0); b /= np.percentile(np.abs(b), 99.5); b *= 1.25
    q = np.abs(b).max(1); m = n // 240; pk = q[:m * 240].reshape(-1, 240).max(1); g = np.minimum(1, .92 / np.maximum(pk, 1e-6)); g = np.min([np.roll(g, i) for i in range(-3, 4)], 0); w = np.hanning(7); g = np.convolve(np.pad(g, 3, 'edge'), w / w.sum(), 'valid'); return np.clip(b * np.interp(np.arange(n), np.arange(m) * 240 + 120, g)[:, None], -.98, .98)


