"""Original 40 s hybrid orchestral score in F minor, cut to the picture: strings, wordless choir, brass and organ here, and the weight under
them (taiko, booms, distorted low brass, sub bass, risers) in epic.py. One pulse, one riff, one theme; the layers come and go with the picture.
The music stops at 35.95 s and the explosion has the sound to itself. If music/score.wav exists it is used instead."""
from concurrent.futures import ProcessPoolExecutor
from math import pi
from pathlib import Path
import wave
import zlib
import numpy as np
import epic

SR, END = 48000, 40.
MUSIC = Path(__file__).resolve().parent / 'music' / 'score.wav'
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


# ---- the piece ---------------------------------------------------------------------------------------------
# Every change of harmony lies on a cut or on an event in the picture. time | bass, then four voices for strings and choir | loudness
HARMONY = [(4., 'F1 F3 C4 Ab4 F5', .95), (5.04, 'Db2 F3 Db4 Ab4 F5', .9), (5.93, 'Bb1 F3 Db4 Bb4 F5', .92), (6.97, 'C2 G3 C4 Bb4 E5', .95),
           (8., 'C2 G3 C4 G4 C5', .42), (8.99, 'C2 Ab3 C4 F4 C5', .52),
           (9.98, 'F1 F3 C4 Ab4 C5', .92), (11.29, 'Db1 E3 Db4 Ab4 Db5', .95),                      # the blue realm: two minor chords a third apart
           (12.6, 'Gb1 Gb3 Db4 Bb4 Db5', .50), (13.36, 'C2 G3 C4 Bb4 E5', .78),                    # his face, his hands: the two chords that lean hardest on what follows
           (14.12, 'F1 F3 C4 Ab4 C5', 1.), (14.71, 'F1 Gb3 Db4 Bb4 Db5', 1.), (15.3, 'Db2 F3 Db4 Ab4 F5', 1.), (15.96, 'Eb2 G3 Eb4 Bb4 G5', 1.02), (16.62, 'F1 F3 C4 Ab4 Ab5', 1.05),      # the red realm: one climb, step by step, until the shell breaks
           (17.3, 'Db2 F3 Db4 Ab4 F5', .8), (17.98, 'C2 G3 C4 G4 C5', .42),
           (18.7, 'F1 F3 C4 Ab4 F5', .92), (19.3, 'Bb1 F3 Db4 Bb4 F5', .6),
           (20.26, 'F1 F3 C4 Ab4 F5', .95), (21.2, 'Db2 F3 Db4 Ab4 F5', .98), (22.1, 'Bb1 F3 Db4 Bb4 F5', .92),
           (23., 'F1 F3 C4 Ab4 F5', .85), (24.02, 'Db2 F3 Db4 Ab4 F5', .85), (24.785, 'Eb2 G3 Eb4 Bb4 G5', .92), (25.55, 'Gb1 Gb3 Db4 Bb4 Gb5', 1.),
           (26.2, 'C2 G3 C4 G4 Eb5', .46), (26.9, 'C2 Ab3 C4 F4 C5', .58), (27.24, 'C2 G3 C4 E4 C5', .75), (27.58, 'F1 F3 C4 Ab4 F5', .92), (28.15, 'Db2 F3 Db4 Ab4 F5', .9),
           (29., 'Bb1 F3 Db4 Bb4 F5', .55), (29.86, 'Db2 F3 Db4 Ab4 Ab5', .60), (30.57, 'Eb2 G3 Eb4 Bb4 Bb5', .88), (31.52, 'C2 G3 E4 C5 C6', 1.05),                          # two spheres: the top line climbs without a break until they touch
           (31.86, 'C2 C4 C4 C5 C5', .30), (32.6, 'C2 Ab3 C4 Ab4 C5', .52), (33.1, 'C2 G3 C4 Bb4 E5', .85),                                                               # one note, opening
           (33.65, 'F1 F3 C4 Ab4 F5', 1.1), (34.8, 'Db2 F3 Db4 Ab4 F5', 1.1), (35.375, 'Eb2 G3 Eb4 Bb4 G5', 1.18)]                                                       # sixth, seventh ... and the explosion takes the place of the last chord
STOP = 35.95
HAZE = -36.                                                            # level of that haze in dB
ASCENT = -9.5                                                          # the climb of the spheres
RITE = -13.5                                                           # the calling of the guardian
TEMPLE = -18.                                                          # and of the red realm's own music
# the theme in long notes, (note, seconds): up a fifth, one step further, back. Whole at the clash, under the guardian, and in the flight, where it does not come back.
THEME = {4.: 'F4 .594 C5 .446 Db5 .891 Bb4 1.039 C5 1.03', 14.12: 'F4 .59 Gb4 .59 Ab4 .66 Bb4 .66 C5 .68 Db5 .68', 20.26: 'F3 .47 C4 .47 Db4 .9 Bb3 .9', 33.65: 'F4 .575 C5 .575 Db5 .575 Eb5 .575'}


def compose():
    b = Band(); H = HARMONY; at = lambda t: next(h for q, h, _ in reversed(H) if q <= t + .02).split()
    def layer(who, i, *spans, art='sus', up=0):
        """A voice of the harmony given to an instrument, one unbroken line per span: (start, end, how strong)."""
        for a, e, g in spans: b.part(who, e, *[(max(t, a), h.split()[i][:-1] + str(int(h.split()[i][-1]) + up), v * g) for k, (t, h, v) in enumerate(H) if t < e - .02 and (H[k + 1][0] if k + 1 < len(H) else 99) > a + .02], art=art)
    # the bed: strings and basses never stop between the first blow and the blast
    whole = (4., STOP, 1.); layer('cb', 0, whole); layer('vc', 1, whole); layer('va', 2, (4., STOP, .85)); layer('v2', 3, (4., STOP, .85)); layer('vn', 4, (4., STOP, .9))
    # choir. The blue realm belongs to the women, the red one to the men; where the realms stand side by side both sing.
    layer('chm', 1, (4., 9.98, .55), (9.98, 12.6, .55), (12.6, 18.7, 1.1), (18.7, 23., .95), (23., 29., .5), (29., STOP, 1.)); layer('chu', 3, (8., 9.98, .8), (9.98, 14.12, .95), (15.3, 18.7, .95), (20.26, 23., .6), (25.55, 27.58, .9), (29., STOP, .95))
    b.part('cho', 12.6, (9.98, 'C5', .85), (10.635, 'Ab5', .92), (11.29, 'Ab5', 1.), (11.945, 'E5', .9)); layer('cho', 4, (15.3, 18.7, .95), (29., 31.78, .95), (31.86, STOP, .9))
    # brass: long notes only
    layer('tb', 1, (9.98, 12.6, .8), (12.6, 14.12, .85), (16.62, 18., .9), (18.7, 20.26, .9), (23., 25.9, .85), (27.58, 29., .9), (29., 31.78, .9), (32.6, 33.65, .8), (33.65, STOP, 1.)); layer('hn', 2, (8., 9.98, .8), (9.98, 12.6, .8), (12.6, 14.12, .85), (18.7, 20.26, .85), (23., 25.9, .85), (26.2, 27.58, .8), (27.58, 29., .95), (29., 31.78, .95), (32.6, 33.65, .8), (33.65, STOP, .8))
    for t0, line in THEME.items():
        w = line.split(); t = t0; ev = []
        for n, d in zip(w[::2], w[1::2]): ev.append((t, n, 1.05)); t += float(d)
        low = [(a, n[:-1] + str(int(n[-1]) - 1), k) for a, n, k in ev]
        for who, q in {4.: (('hn', ev), ('vn', ev)), 14.12: (('hn', ev), ('tb', low), ('chm', low)), 20.26: (('hn', ev), ('tb', ev)), 33.65: (('hn', ev), ('tb', low), ('vn', ev), ('cho', ev))}[t0]: b.part(who, min(t, STOP), *q)
    # blue alone in the hand, then climbing
    b.part('solo', 29., (26.2, 'Eb5', .62), (26.55, 'D5', .6), (26.9, 'C5', .66), (27.24, 'E5', .8), (27.58, 'F5', .9), (28.15, 'Ab5', .92))
    # organ under the realms, the guardian, the fusion and the flight
    for a, e, k in ((9.98, 12.6, .85), (13.36, 17.98, .95), (20.26, 23., .75), (30.6, 31.78, .6), (33.1, 33.65, .4), (33.65, STOP, 1.)):
        ch = [t for t, _, _ in H if a - .01 <= t < e - .01] + [e]
        for t, u in zip(ch, ch[1:]): n = at(t)[0]; n = n[:-1] + '2' if n[-1] == '1' else n; b.line('org', t, u + .05, n, k); b.line('org', t, u + .05, n[:-1] + str(int(n[-1]) + 1), k * .6)
    # the riff: low strings in sixteenths on one note, the accents jumping out of it in groups of three, three and two
    def riff(a, e, step, k, k2):
        t = a; seq = []; n = int(round((e - a) / step))
        for i in range(n):
            t = a + i * step; h = next(h for q, h, _ in reversed(H) if q <= t + .02).split(); root = p(h[0])[0]; root += 12 if root < 30 else 0; pcs = {(x - root) % 12 for x in p(' '.join(h[1:]))}; third = 3 if 3 in pcs else 4; g = i % 16; hard = g in (0, 3, 6, 8, 11, 14); d = {3: 7, 6: third, 11: 12, 14: 8 if third == 3 else 7, 15: 7}.get(g, 0)
            seq.append((root + d, step, ((k + (k2 - k) * i / n) * (1.2 if hard else .66)) ** 1.35))
        for who, up in (('cb', 0), ('vc', 12), ('va', 24)):
            for j, pan in enumerate(SEAT[who]): b.jobs.append((a, pan, GAIN[who] * 1.9 / len(SEAT[who]) ** .62, (who, [(x + up, s_, v) for x, s_, v in seq], 'spic', zlib.crc32(f'r{who}{a}{j}'.encode()))))
    for q in ((4., 6.97, .1485, .95, .9), (16.62, 17.98, .085, .95, .5), (20.26, 23., .2283, .8, .85), (23., 25.55, .1275, .95, 1.05), (27.58, 31., .1425, .95, .30)): riff(*q)          # only where somebody runs or strikes; the realms and the sphere have none
    # the cold wind: all the violins in fast bows on one high note, biting at the semitone above and falling through the chord in tenths of a second
    def wind(a, e, step, k, k2, shape_=0):
        n = int(round((e - a) / step)); up = []; lo = []
        for i in range(n):
            t = a + i * step; h = next(h for z, h, _ in reversed(H) if z <= t + .02).split(); c = sorted({x % 12 for x in p(' '.join(h[1:]))}); ton = [x + 12 * o for o in range(5, 9) for x in c if 74 <= x + 12 * o <= 92]; top = p(h[4])[0]; top += 12 * max(0, int(np.ceil((79 - top) / 12))); j = ton.index(top) if top in ton else len(ton) - 1
            f = ((0, 0, 0, 0, 9, 9, 0, 0), (0, 0, 0, 0, -1, -1, -2, -2), (0, 0, -1, -1, -2, -2, -1, -1))[(i // 8 + shape_) % 3][i % 8]; x = top + 1 if f == 9 else ton[max(j + f, 0)]; up.append(x); lo.append(ton[max(ton.index(x) - 1, 0)] if x in ton else x - 5)
        for who, line in (('vn', up), ('v2', lo)):
            seq = [(x, step, ((k + (k2 - k) * i / n) * (1.18 if i % 4 == 0 else .92)) ** 1.35) for i, x in enumerate(line)]
            for j, pan in enumerate(SEAT[who]): b.jobs.append((a, pan, GAIN[who] * 1.7 / len(SEAT[who]) ** .62, ('vn', seq, 'det', zlib.crc32(f'w{who}{a}{j}'.encode()))))
    for q in ((4., 6.97, .099, .8, .85), (6.97, 8., .103, .85, .4), (16.62, 17.98, .085, .85, .4, 1), (23., 25.55, .085, .7, .95), (27.58, 31., .095, .85, .30, 1)): wind(*q)
    # everywhere else the violins shiver on long notes: tremolo, swelling through the bar lines
    for q in ((8., 9.98, .5), (9.98, 12.6, .62), (12.6, 14.12, .8), (14.12, 16.62, .8), (18.7, 23., .55), (25.55, 27.58, .7), (29., 31.78, .95), (31.86, 33.65, .95), (33.65, STOP, 1.1)): layer('vn', 4, q, art='trem', up=1 if q[0] in (9.98, 12.6, 14.12, 18.7, 31.86) else 0); layer('v2', 3, q, art='trem', up=1); layer('va', 2, (q[0], q[1], q[2] * .8), art='trem')
    # the solo violin of the opening comes back whenever somebody has to run for it: thirty-seconds, sweeping through the chord and turning at the top
    for a, e, k, st in ((23., 25.5, 1., .06375), (27.58, 30.43, .95, .095)):
        N = int(round((e - a) / st)); seq = []; j = 0; way = 1
        for i in range(N):
            h = next(h for q, h, _ in reversed(H) if q <= a + i * st + .02).split(); c = {x % 12 for x in p(' '.join(h[1:]))}; ton = [x for x in range(64, 90) if x % 12 in c]; j = min(max(j + way, 0), len(ton) - 1); way = -1 if j == len(ton) - 1 else 1 if j == 0 else way; seq.append((ton[j], st, (k * (1 - .6 * (a > 27) * i / N) * (1.12 if i % 4 == 0 else .92)) ** 1.35))
        b.jobs.append((a, -.1, 1.25, ('solo', seq, 'det', 4242)))
    # braams, long ones, on the great downbeats
    for t, d, n, k in ((4., 1.6, 'F1', 1.), (9.98, 1.6, 'F1', 1.), (11.29, 1.4, 'Db1', .95), (14.12, 1.2, 'F1', 1.), (15.3, 1.2, 'Db1', .95), (16.62, 1.3, 'F1', 1.05), (18.7, 1.4, 'F1', 1.), (20.26, 1., 'F1', 1.), (21.2, 1.7, 'Db1', 1.), (25.55, 1.6, 'Gb1', 1.), (27.58, 1.2, 'F1', .95), (33.65, 1.3, 'F1', 1.05), (34.8, 1.2, 'Db1', 1.05)):
        for side in (-.55, .55): b.jobs.append((t, side, .34, ('brass', (p(n)[0], d, k), 'braam', zlib.crc32(f'b{t}{side}'.encode()))))
    # epilogue, after the smoke: the theme once more, slowly, and an open fifth to end on
    e = 40.6; b.part('cb', e, (38., 'Db2', .5), (38.8, 'C2', .5), (39.2, 'F1', .55)); b.part('vc', e, (38., 'Ab2', .5), (38.8, 'G2', .5), (39.2, 'F2', .55)); b.part('va', e, (38., 'F3', .5), (38.8, 'E3', .46), (39.2, 'C4', .5)); b.part('v2', e, (38., 'Db4', .5), (38.8, 'C4', .46), (39.2, 'F4', .5))
    b.part('chm', e, (38., 'Db3', .62), (38.8, 'C3', .58), (39.2, 'F3', .62)); b.part('chu', e, (38., 'Ab4', .62), (38.8, 'G4', .58), (39.2, 'C5', .62)); b.part('hn', e, (38., 'F3', .4), (38.8, 'G3', .4), (39.2, 'C4', .42)); b.part('solo', e, (38., 'F5', .66), (38.45, 'C6', .74), (38.8, 'Bb5', .66), (39.2, 'F5', .62)); b.line('org', 39.2, 40.2, 'F2', .35); b.line('tim', 39.2, 39.6, 'F1', .55)
    return b.mix()


def weight(n):
    """Taiko, booms, sub and risers. Three drum figures only: driving, half as fast for size, and closing in towards a downbeat."""
    hits = []; hit = lambda t, k, v: hits.append((t, k, v))
    def drive(a, e, step, k, k2=None):
        N = int(round((e - a) / step))
        for i in range(N):
            v = k + ((k2 or k) - k) * i / N; g = i % 16; t = a + i * step; hard = g in (0, 3, 6, 8, 11, 14); hit(t, 'mid', v * (.85 if hard else .42))
            if hard: hit(t, 'oda', v * (1. if g in (0, 8) else .8))
            if g in (4, 12): hit(t, 'rim', v * .8)
            if g == 0: hit(t, 'boom', v)
    def slow(a, e, k, beats, pick=True):
        q = (e - a) / beats
        for i in range(beats):
            t = a + i * q; hit(t, 'oda', k * (1. if i % 2 == 0 else .8)); hit(t, 'boom', k * (.8 if i % 2 == 0 else .4))
            if pick: hit(t + q * 2 / 3, 'mid', k * .42); hit(t + q * 5 / 6, 'mid', k * .55)
    def roll(a, e, k, k2):
        N = int((e - a) * 15)
        for i in range(N): u = i / N; hit(a + i / 15, 'mid', (k + (k2 - k) * u ** 1.6) * .62); hit(a + (i + .5) / 15, 'oda', (k + (k2 - k) * u ** 1.6) * .30)          # sticks too close together to count: one swell, not a row of taps
    [hit(t, 'oda', .5 + .12 * t) for t in (0., .5, 1., 1.5, 2., 2.25, 2.5)]; drive(4., 6.97, .1485, 1., .9); hit(6.97, 'boom', 1.1); hit(6.97, 'oda', 1.1); hit(7.28, 'boom', .8); hit(7.28, 'oda', .9); roll(7.4, 8., .5, .1)
    slow(8., 9.98, .30, 2, False); roll(9.2, 9.93, .1, .6); slow(9.98, 12.6, 1.05, 4, False); roll(12.7, 14.07, .1, 1.05); slow(14.12, 15.3, 1.15, 2); slow(15.3, 16.62, 1.2, 2); drive(16.62, 17.98, .085, 1.05, .4); slow(18.7, 20.26, .85, 3); slow(20.26, 21.2, 1.1, 2); slow(21.2, 23., 1.1, 4)
    drive(23., 25.55, .1275, 1., 1.1); slow(25.55, 26.57, .6, 1, False); roll(26.6, 27.52, .1, .9); drive(27.58, 31., .1425, 1.0, .12); roll(32.3, 33.6, .05, 1.1); slow(33.65, 35.95, 1.25, 4); roll(33.65, 35.93, .55, 1.1)
    for t, v in ((0., .7), (4., 1.2), (9.98, 1.2), (14.12, 1.25), (16.62, 1.2), (18.7, 1.2), (20.26, 1.2), (21.2, 1.3), (25.55, 1.2), (27.58, 1.1), (33.65, 1.35), (34.8, 1.1)): hit(t, 'boom', v); hit(t, 'oda', v)
    d = epic.drums(hits, n)
    low = epic.sub([(0., 29)] + [(t, p(h.split()[0])[0]) for t, h, _ in HARMONY], [(0, .55), (2.7, .8), (2.8, .5), (3.9, .7), (4, .95), (7.9, .9), (8.1, .6), (9.9, .85), (9.98, 1.1), (12.5, 1.), (12.7, .7), (14.05, 1.), (14.12, 1.1), (16.62, 1.15), (18, .7), (18.6, .9), (18.7, 1.), (20.2, .9), (20.26, 1.15), (23, 1.), (25.5, 1.), (25.9, .85), (27.5, .95), (29, .85), (31.2, .35), (31.78, 0), (31.86, .2), (33.6, 1.1), (33.65, 1.2), (35.9, 1.25), (35.95, 0), (45, 0)],
                   [(0, 4, .7), (2.74, 4, .7), (2.76, 2, .5), (3.98, 2, .5), (4, 6.73, .5), (7.98, 6.73, .5), (8, 6, .25), (9.98, 9, .25), (12.6, 9, .25), (14.1, 14, .30), (14.12, 10, .30), (16.6, 10, .30), (16.62, 11.76, .45), (18, 6, .3), (18.7, 9, .3), (20.26, 13, .35), (23, 7.84, .5), (25.5, 7.84, .5), (25.6, 11, .4), (27.58, 7.02, .5), (31, 7.02, .25), (31.78, 16, .35), (31.86, 5, .25), (33.6, 17, .35), (33.65, 10.43, .35), (45, 10.43, .35)], n)          # it trembles, but never lets go
    air = epic.rise([(3.1, 3.93, .6), (8.6, 9.95, .8), (12.7, 14.08, 1.), (17.9, 18.65, .6), (19.3, 20.22, .6), (24.9, 25.52, .5), (26.5, 27.54, .7), (32., 33.62, 1.)], n); return d, low, air


def red(n):
    """The red realm, 12.6-17.5 s: a temple at night. One low chord that hardly moves, men humming, a great bell, a drum as slow as breathing."""
    b = Band(); e = 17.4
    b.part('cb', e, (11.5, 'F1', .7), (14.12, 'F1', .9), (15.96, 'Gb1', .8), (16.62, 'F1', .6)); b.part('vc', e, (11.5, 'C3', .6), (14.12, 'C3', .7), (15.3, 'Db3', .75), (16.62, 'C3', .5)); b.part('va', e, (13.2, 'F3', .3), (14.12, 'F3', .5), (15.96, 'Gb3', .6), (16.62, 'F3', .4), art='trem')
    b.part('chm', e, (11.9, 'F2', .7), (14.12, 'F2', 1.), (15.96, 'Gb2', .95), (16.62, 'F2', .6)); b.part('chm', e, (12.4, 'C3', .6), (14.12, 'C3', .9), (15.3, 'Db3', .95), (16.62, 'C3', .5)); b.part('chu', e, (15.3, 'Ab3', .45), (15.96, 'Bb3', .5), (16.62, 'Ab3', .35)); b.part('tb', e, (13.9, 'F2', .4), (15.3, 'F2', .55), (16.62, 'F2', .3))
    x = b.mix()[:n]; t = np.arange(n) / SR
    for a, f0, k in ((14.12, 87.3, 1.), (15.3, 77.8, .7)):
        u = np.maximum(t - a, 0); on = t >= a
        for c in (0, 1): x[:, c] += on * k * .12 * sum(g * np.sin(2 * pi * f0 * m * u * (1 + .0012 * c) + i) * np.exp(-u * z) for i, (m, g, z) in enumerate(((.5, .9, .5), (1, 1., .7), (1.19, .6, .9), (1.51, .4, 1.2), (2.02, .5, 1.3), (2.74, .22, 2.2), (3.6, .12, 3.5)))) * np.minimum(u / .006, 1)
    x = x / np.abs(x).max() + .22 * epic.drums([(a, k, v) for a, v in ((14.12, .9), (15.3, .8), (15.96, .5), (16.62, .7)) for k in ('oda', 'boom')], n); return x + 1.1 * hall(x)


def call(n):
    """The calling, 19-23.6 s: drum strokes that close in like a spell being finished, men on one note, and when the hand and then the feet arrive the choir opens by a semitone and the low brass answers."""
    b = Band(); e = 23.3
    b.part('cb', e, (18.95, 'F1', .35), (19.89, 'F1', .7), (20.26, 'Gb1', 1.), (21.2, 'F1', 1.1), (22.1, 'Db2', .8), (22.8, 'F1', .4)); b.part('vc', e, (18.95, 'C3', .3), (19.89, 'C3', .6), (20.26, 'Db3', .9), (21.2, 'C3', 1.), (22.1, 'Ab2', .7), (22.8, 'C3', .35), art='trem')
    b.part('chm', e, (18.95, 'F2', .4), (19.55, 'F2', .7), (20.26, 'Gb2', 1.05), (21.2, 'F2', 1.15), (22.1, 'Db3', .9), (22.8, 'C3', .45)); b.part('chm', e, (19.55, 'C3', .5), (20.26, 'Db3', 1.), (21.2, 'C3', 1.1), (22.1, 'Ab2', .8), (22.8, 'F2', .4))
    b.part('chu', e, (20.26, 'Bb3', .7), (20.73, 'Db4', .85), (21.2, 'C4', 1.05), (22.1, 'F4', .95), (22.8, 'E4', .4)); b.part('cho', e, (21.2, 'Ab4', .85), (22.1, 'Ab4', .8), (22.8, 'G4', .3))
    b.part('tb', e, (20.26, 'Gb2', .8), (21.2, 'F2', 1.), (22.1, 'Db3', .7), (22.8, 'C3', .3)); b.part('hn', e, (20.73, 'Db4', .7), (21.2, 'C4', .95), (21.65, 'F4', .9), (22.1, 'Ab4', .85), (22.8, 'G4', .3))
    for t, d, q, k in ((20.26, .9, 'Gb1', .8), (21.2, 1.7, 'F1', 1.)):
        for side in (-.55, .55): b.jobs.append((t, side, .30, ('brass', (p(q)[0], d, k), 'braam', zlib.crc32(f'c{t}{side}'.encode()))))
    x = b.mix()[:n]; x /= np.abs(x).max(); hits = [(t, 'oda', v) for t, v in ((19.0, .35), (19.36, .45), (19.66, .55), (19.89, .7), (20.05, .55), (20.16, .65), (20.26, 1.1), (20.73, .7), (20.97, .5), (21.2, 1.25), (21.65, .5), (22.1, .7), (22.55, .35))] + [(t, 'boom', v) for t, v in ((19.89, .6), (20.26, 1.), (21.2, 1.2), (22.1, .5))]
    x = x + .20 * epic.drums(hits, n); return x + 1.0 * hall(x)


def ascent(n):
    """The spheres, 29.4-35.95 s. The film's own theme (up a fifth, a step further, and back) sung three times, each time from higher up and with less room to breathe;
    around it violins sweeping up and down the chord, under it a bass line walking the other way. A scale rushes to the top, holds, and is cut off unresolved an instant before the blow."""
    b = Band(); e = STOP + .3; k = lambda t: float(np.interp(t, (29.4, 31.32, 31.97, 33.07, 33.65, 35.05, 35.95), (.5, .8, .68, .9, 1.0, 1.15, 1.25)))
    PULL = .46                                                           # the tempo gathers: the last beat before the release is less than half as long as the first after they touch
    W = lambda t: 31.32 + 2.33 * (1 - PULL ** ((t - 31.32) / 2.33)) / (1 - PULL) if 31.32 < t < 33.65 else t
    def say(who, line, g=1., o=0, **kw):
        w = line.split(); b.part(who, e, *[(W(float(t)), q[:-1] + str(int(q[-1]) + o), k(float(t)) * g) for t, q in zip(w[::2], w[1::2])], **kw)
    CH = [(29.4, 'Bb Db F'), (29.86, 'Db F Ab'), (30.57, 'Eb G Bb'), (31.32, 'F Ab C'), (31.9025, 'Db F Ab'), (32.485, 'Bb Db F'), (33.0675, 'C E G Bb'), (33.65, 'F Ab C'), (34.225, 'Db F Ab'), (34.65, 'C E G Bb')]; chord = lambda t: {p(q + '4')[0] % 12 for q in next(c for a, c in reversed(CH) if a <= t + .02).split()}
    # the song. Long and short notes, leaps up answered by steps down
    one = '29.4 F5 29.86 Ab5 30.145 G5 30.285 F5 30.57 G5 30.855 Bb5 31.0 Ab5 31.145 G5 '; two = '31.32 F5 31.6112 C6 32.0481 Db6 32.1937 C6 32.3394 Bb5 32.485 F5 32.7763 Bb5 32.9219 C6 33.0675 Db6 33.2131 C6 33.3587 Bb5 33.5044 G5 '; three = '33.65 F5 33.7937 C6 34.0812 Db6 34.225 Ab5 34.3687 F6 '
    run = [(34.65 + .053 * i - .00095 * i * i, q) for i, q in enumerate('G5 Ab5 Bb5 C6 Db6 E6 F6 G6 Bb6 C7'.split())]; last = ' '.join(f'{t:.4f} {q}' for t, q in run)
    say('vn', one + two + three + last, 1.05); say('solo', one + two + three + last, .95); say('v2', two + three + last, .8, -1); say('hn', two + three + '34.65 G5 34.85 Bb5 35.05 C6', .95, -1); say('cho', '30.57 G5 31.32 F5 31.6112 C6 32.0481 Db6 32.485 Bb5 33.0675 C6 33.3587 Bb5 33.65 Ab5 33.7937 C6 34.0812 Db6 34.3687 F6 34.65 E6 35.05 G6', .85)
    # violins in sixteenths through the chord, never the same sweep twice: the ceiling lifts, the turn moves
    def sweep(a, z, m, lo, hi0, hi1, g, way, who, pans):
        st = (z - a) / m; seq = []; x = None
        for i in range(m):
            t = a + i * st; d = W(t + st) - W(t); hi = hi0 + (hi1 - hi0) * i / m; ton = [q for q in range(lo, int(hi) + 1) if q % 12 in chord(t)]; x = (ton[0] if way > 0 else ton[-1]) if x is None else x; c = [q for q in ton if (q - x) * way > 0]
            if not c: way = -way; c = [q for q in ton if (q - x) * way > 0]
            x = (min if way > 0 else max)(c); seq.append((x, d, (k(t) * g * (1.2 if i % 8 in (0, 3, 6) else .85)) ** 1.35))
        for h, pan in enumerate(pans): b.jobs.append((a, pan, GAIN[who] * 1.25 / len(pans) ** .62, ('vn' if who == 'v2' else who, seq, 'det', zlib.crc32(f's{who}{a}{h}'.encode()))))
    for a, z, m in ((31.005, 31.32, 2), (31.32, 33.65, 16), (33.65, 34.225, 4), (34.225, 34.65, 4), (34.65, 35.05, 6)):                         # in the flight the beat stays with the picture and is cut finer: four, six, eight
        u0, u1 = (a - 31) / 5, (z - 31) / 5; up_ = 1 if a != 34.225 else -1; sweep(a, z, m, 67, 80 + 10 * u0, 80 + 10 * u1, .72, up_, 'vn', SEAT['vn']); sweep(a, z, m, 58, 72 + 8 * u0, 72 + 8 * u1, .72, -up_, 'v2', SEAT['v2']); sweep(a, z, m, 50, 65 + 5 * u0, 65 + 5 * u1, .66, 1, 'va', SEAT['va'])
    # the ground: roots below, a cello line that comes down while the song goes up
    say('cb', '29.4 Bb1 29.86 Db2 30.57 Eb2 31.32 F1 31.9025 Db2 32.485 Bb1 33.0675 C2 33.65 F1 34.225 Db2 34.65 C2'); say('vc', '29.4 Db4 29.86 C4 30.145 Bb3 30.57 Bb3 30.855 Ab3 31.145 G3 31.32 Ab3 31.6112 G3 31.9025 F3 32.1937 Ab3 32.485 F3 32.7763 Db3 33.0675 E3 33.3587 G3 33.65 F3 33.9375 Eb3 34.225 Db3 34.5125 F3 34.65 G3 34.85 E3 35.05 C3', 1.05)
    say('va', '29.4 F4 29.86 F4 30.57 Eb4 31.32 C4', .7, art='trem'); say('chu', '30.2 F4 30.57 G4 31.32 Ab4 31.9025 F4 32.485 F4 32.7763 Db4 33.0675 E4 33.65 F4 34.225 Ab4 34.65 G4 35.05 Bb4', .85); say('chm', '31.32 C3 31.9025 Ab3 32.485 F3 33.0675 G3 33.65 F3 34.225 Db3 34.65 C3', .9); say('tb', '33.0675 G2 33.65 F2 34.225 Db3 34.65 C3', .85)
    for t, u, q in ((33.65, 34.225, 'F2'), (34.225, 34.65, 'Db2'), (34.65, e, 'C2')): b.line('org', t, u + .05, q, .65)
    for t, d, q in ((33.65, 1.4, 'F1'), (35.05, 1.2, 'C1')):
        for side in (-.55, .55): b.jobs.append((t, side, .22, ('brass', (p(q)[0], d, 1.), 'braam', zlib.crc32(f'a{t}{side}'.encode()))))
    x = b.mix()[:n]; x /= np.abs(x).max(); hits = [(t, 'oda', v) for t, v in ((30.57, .4), (31.32, .9), (33.65, 1.2), (34.65, .9), (35.05, 1.2))] + [(t, 'boom', v) for t, v in ((31.32, .8), (33.65, 1.1), (35.05, 1.1))]
    for a, z, m, v0, v1 in ((31.32, 33.65, 16, .22, .55), (33.65, 34.225, 4, .6, .7), (34.225, 34.8, 6, .65, .8), (34.8, 35.375, 8, .7, .95), (35.375, 35.95, 12, .7, 1.05)):                         # three, three and two, so the bar leans forward
        for i in range(m): t = a + (z - a) * i / m; v = v0 + (v1 - v0) * i / m; h = i % 8 in (0, 3, 6) if m != 6 else i % 3 == 0; t = W(t); hits.append((t, 'mid', v * (.85 if h else .38))); h and hits.append((t, 'oda', v * .6))
    x = x + .17 * epic.drums(hits, n); return x + .7 * hall(x)


# octave balance to aim at: the middle of six published battle and trailer pieces, measured from 27 Hz to 8 kHz with cache/compare.py's method
AIM = ((28, -12.), (57, -6.), (113, -5.5), (226, -7.5), (452, -8.), (905, -11.), (1810, -14.5), (3620, -17.), (7800, -21.))


def master(b):
    """Nudge the octaves towards the aim (never more than 7 dB), then hold the peaks with a gain that moves, not by clipping."""
    n = len(b); f = np.fft.rfftfreq(n, 1 / SR); Z = np.fft.rfft(b, axis=0); P = (np.abs(Z) ** 2).sum(1); c = np.array([q[0] for q in AIM]); have = np.array([10 * np.log10(P[(f > x / 2 ** .5) & (f < x * 2 ** .5)].sum() / P.sum() + 1e-12) for x in c]); want = np.array([q[1] for q in AIM]); g = np.clip(want - have, -9, 7); print('  octave correction dB', np.round(g, 1))
    b = np.fft.irfft(Z * (10 ** (np.interp(np.log2(np.maximum(f, 1)), np.log2(c), g) / 20) * f ** 4 / (f ** 4 + 24. ** 4))[:, None], n, axis=0); b /= np.percentile(np.abs(b), 99.5); b *= 1.25
    q = np.abs(b).max(1); m = n // 240; pk = q[:m * 240].reshape(-1, 240).max(1); g = np.minimum(1, .92 / np.maximum(pk, 1e-6)); g = np.min([np.roll(g, i) for i in range(-3, 4)], 0); w = np.hanning(7); g = np.convolve(np.pad(g, 3, 'edge'), w / w.sum(), 'valid'); return np.clip(b * np.interp(np.arange(n), np.arange(m) * 240 + 120, g)[:, None], -.98, .98)


def music(stems=False):
    """(samples, came from a file?). Reverberation is already in it."""
    n = int(END * SR)
    if MUSIC.exists():
        y = load(MUSIC); b = np.zeros((n, 2)); m = min(len(y), n); b[:m] = y[:m, None] * .7; return b, True
    from hashlib import md5; here = Path(__file__).resolve().parent; mark = lambda x: md5(x).hexdigest()[:10]; src = Path(__file__).read_text('utf8'); band_src = src[:src.index('def weight(')]; raw = here / 'cache' / f"band_{mark(band_src.encode() + (here / 'epic.py').read_bytes())}.npy"          # the orchestra is slow to play: keep the last performance
    if raw.exists(): b = np.load(raw).astype('f8')
    else:
        b = compose()[:n]
        if raw.parent.exists(): [q.unlink() for q in raw.parent.glob('band_*.npy')]; np.save(raw, b.astype('f4'))
    unit = lambda x: x / np.sqrt((x[4 * SR:35 * SR] ** 2).mean()); d, low, air = weight(n); b[:int(3.985 * SR)] = 0; M = 1 << 22; f = np.fft.rfftfreq(M, 1 / SR); send = lambda x: np.stack([np.fft.irfft(np.fft.rfft(x[:, c], M) * f ** 2 / (f ** 2 + 110. ** 2), M)[:n] for c in (0, 1)], 1)
    b, d, low, air = unit(b), unit(d), unit(low[:, None] * np.ones(2)), unit(air); pump = np.abs(d).max(1)[:n // 480 * 480].reshape(-1, 480).max(1); w = np.exp(-np.arange(24) / 8.); pump = np.convolve(pump, w / w.sum())[:n // 480]; pump = 1 / (1 + .16 * np.interp(np.arange(n), np.arange(len(pump)) * 480, pump))[:, None]
    parts = {'band': b * 1. * (.35 + .65 * pump), 'drums': d * 1.0, 'sub': low * .62 * pump, 'air': air * .16}; x = sum(parts.values()) + .75 * hall(send(b)) + .42 * hall(send(d))
    T = np.arange(n) / SR; hold = np.ones(n)                              # the breath before a downbeat
    for a, e, g in ((3.92, 3.99, .08), (9.94, 9.975, .35), (14.07, 14.115, .35), (18.62, 18.69, .25), (27.53, 27.575, .4), (33.60, 33.645, .35)): hold *= 1 - (1 - g) * np.clip((T - a) / .012, 0, 1) * np.clip((e - T) / .006 + 1, 0, 1)
    if stems: return parts
    arc = np.interp(T, *zip((0, -13), (2.7, -7), (2.8, -17), (3.9, -11), (4, -.5), (7.3, -1), (8.1, -9), (9.9, -4), (9.98, 0), (12.4, -1), (12.8, -8), (14.05, -1), (14.12, 0), (16.62, .6), (18, -8), (18.6, -7), (18.7, 0), (19.6, -5), (20.2, -3), (20.26, 0), (22.8, -2), (25.5, 0), (26.1, -8), (26.8, -7), (27.5, -2), (27.58, -.5), (28.6, -1), (31.4, -4), (31.86, -13), (33.6, 0), (33.65, .8), (45, .8)))          # the long line, in dB: every climax is prepared by something quieter
    y = master(x * hold[:, None] * (T < 35.95)[:, None]) * 10 ** ((arc - .8) / 20)[:, None]; first = here / 'approved' / 'opening.wav'          # 0-4 s: the shivering strings of the concerto version, with ground under them
    if first.exists():
        with wave.open(str(first)) as w: z = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32767.
        y[:len(z)] += z * 1.15
    pad = hall(send(hall(send(b)))); pad = np.stack([np.fft.irfft(np.fft.rfft(pad[:, c], M) / (1 + (f / 420.) ** 4), M)[:n] for c in (0, 1)], 1); pad = pad / np.sqrt((pad[5 * SR:29 * SR] ** 2).mean()) + low * .35          # 8-36 s, except from 9 to 14 s and from 27 to 29 s: the picture speaks for itself and the score withdraws to a haze behind it
    temple = red(n); temple /= np.sqrt((temple[int(14.2 * SR):int(16.5 * SR)] ** 2).mean()); pad = pad * 10 ** ((HAZE + np.interp(T, (28, 31.7, 31.8, 33.6, 35.9), (0, 5, 0, 6, 7))) / 20)[:, None] * (T < STOP)[:, None] + temple * 10 ** (TEMPLE / 20) * np.clip((T - 11.6) / 1.2, 0, 1)[:, None] * np.clip((18.3 - T) / 1.3, 0, 1)[:, None]; g = np.interp(T, (4.5, 8.1, 8.6, 9.3, 12.2, 13.9, 26.5, 27.15, 28.5, 31.5), (0, 1, 1, 0, 0, 1, 1, 0, 0, 1))[:, None]          # the last run thins out for three seconds, under the two spheres
    rite = call(n); rite /= np.sqrt((rite[int(20.3 * SR):int(22.6 * SR)] ** 2).mean()); T_ = np.interp(T, (29.4, 31.0, 31.97, 33.6, 35.05, 35.9), (-3, 3, 1.5, -1.5, -1.2, 1.)); climb = ascent(n); climb /= np.sqrt((climb[int(32 * SR):int(35.9 * SR)] ** 2).mean()); climb *= (10 ** ((ASCENT + T_) / 20) * np.clip((T - 29.4) / .8, 0, 1) * (T < STOP))[:, None]          # enters under the last run before that has gone, so there is always one of the two
    pad = pad + rite * 10 ** (RITE / 20); return y * np.cos(g * pi / 2) + pad * np.sin(g * pi / 2) + climb, False
