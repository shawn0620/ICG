"""All sound of the film: dialogue, music, effects and ambience as four stems, then the mix. Times are story seconds; W() of timing.py turns them into film seconds.
python audio/sound.py            writes audio/stems/*.wav and audio/mix.wav"""
import os, subprocess, sys, wave
from math import pi
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import epic, real
from timing import W, Wi
from orchestra import Band, hall, hz, p, master
SR, N = 48000, 40 * 48000
T = lambda d: np.arange(int(d * SR)) / SR
RAW, STEM = HERE / 'raw', HERE / 'stems'; os.chdir(HERE.parent)


def rd(f):
    with wave.open(str(f)) as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768.; return x.reshape(-1, w.getnchannels())
def wr(f, x):
    x = np.asarray(x)[:N]
    with wave.open(str(f), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).round().astype('<i2').tobytes())
def put(b, at, y, g=1., pan=0.):
    i = int(at * SR); y = np.asarray(y); j = max(-i, 0); y = y[j:]; i = max(i, 0); y = y[:max(len(b) - i, 0)]
    if y.ndim == 1: a = (pan + 1) * pi / 4; b[i:i + len(y), 0] += y * g * np.cos(a) * 1.2; b[i:i + len(y), 1] += y * g * np.sin(a) * 1.2
    else: b[i:i + len(y)] += y * g
def filt(y, lo=None, hi=None, o=4):
    m = len(y); f = np.fft.rfftfreq(m, 1 / SR); g = np.ones(len(f)); g = g / (1 + (lo / np.maximum(f, 1)) ** o) if lo else g; g = g / (1 + (f / hi) ** o) if hi else g; return np.fft.irfft(np.fft.rfft(y, axis=0) * (g if y.ndim == 1 else g[:, None]), m, axis=0)
def norm(y, k=1.): return y / (np.abs(y).max() + 1e-9) * k


# ---- dialogue -----------------------------------------------------------------------------------------------------------
def voice(name, semis=0., tempo=1., gap=None, lo=90):
    """trim, shorten pauses, retune without changing length"""
    f = RAW / f'{name}.wav'; o = RAW / f'{name}_x.wav'; r = 2 ** (semis / 12); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-af', f'rubberband=tempo={tempo}:pitch={r}:formant=shifted:transients=smooth' if semis or tempo != 1 else 'anull', str(o)], check=True); y = rd(o)[:, 0]
    e = np.convolve(np.abs(y), np.ones(720) / 720, 'same'); on = e > .008 * (e.max() / .15); i = np.flatnonzero(on); y, on = y[max(i[0] - 700, 0):i[-1] + 2600], on[max(i[0] - 700, 0):i[-1] + 2600]
    if gap is not None:
        out = []; k = 0; q = np.flatnonzero(np.diff(on.astype(int))); s = [0, *q, len(on) - 1]
        for a, b in zip(s, s[1:]):
            seg = y[a:b]
            if not on[(a + b) // 2] and len(seg) > gap * SR and a > 1000 and b < len(on) - 3500: h = int(gap * SR / 2); seg = np.concatenate([seg[:h], seg[-h:]])
            out.append(seg)
        y = np.concatenate(out)
    u = np.arange(len(y)); y = y * np.minimum(1, np.minimum(u / 200, (len(y) - u) / 1200)); y = filt(y, lo, 15000); c = np.convolve(np.abs(y), np.ones(960) / 960, 'same'); return norm(y / (c + .12 * c.max()) ** .35, .5)
def room(y, d=1.4, k=.25, seed=3, hi=5000):
    r = np.random.default_rng(seed); n = int(d * SR); t = np.arange(n) / SR; out = np.zeros((len(y) + n, 2)); M = 1 << int(np.ceil(np.log2(len(y) + n)))
    for c in (0, 1): ir = filt(r.normal(size=n) * np.exp(-6.9 * t / d) * np.minimum(t / .012, 1), 180, hi); ir /= np.sqrt((ir ** 2).sum()); out[:, c] = np.fft.irfft(np.fft.rfft(y, M) * np.fft.rfft(ir, M), M)[:len(y) + n] * k; out[:len(y), c] += y
    return out


def creature(k):
    """a creature line: the recorded voice from takes.py (without it the online voice of voices.py), a clean-up of the spectrum and a light hand on the level"""
    from voices import CREATURE, take
    f = HERE / 'takes' / f'{k}.wav'; y = filt(rd(f)[:, 0] if f.exists() else take(k, 2 ** (CREATURE[k][2] / 12)), 120, 15000); u = np.arange(len(y)); y = y * np.minimum(1, np.minimum(u / 200, (len(y) - u) / 1400)); c = np.convolve(np.abs(y), np.ones(1920) / 1920, 'same'); return norm(y / (c + .2 * c.max()) ** .20, .5)


LINES = {}
def warp(*k): a, b = zip(*k); return [W(x) for x in a], b
def dialogue():
    b = np.zeros((N, 2)); say = lambda n, at, y, k, d, w, pan=0., end=None: (at := W(at), end := end and W(end), LINES.__setitem__(n, (at, at + len(y) / SR, end)), put(b, at, room(y, d, w), k * (1 - .0 * pan)))
    say('b1', 5.92, creature('b1'), .95, 1.0, .16, end=7.10); say('b2', 7.12, creature('b2'), 1.15, 1.6, .22, end=8.20)
    say('p1', 12.22, creature('p1'), .95, .5, .10, end=12.6); say('p2', 13.32, creature('p2'), 1.35, .7, .14, end=14.70); say('b3', 16.06, creature('b3'), .72, .6, .12, end=16.80)
    say('p3', 19.24, creature('p3'), .95, .45, .10, end=20.80); say('c1', 27.92, creature('c1'), .80, 3.2, .55, end=29.30); say('n1', 34.14, voice('n1', -1., .92), 1.05, .35, .05, end=36.50)
    for i, (at, s) in enumerate(((39.14, 4.2), (39.39, 5.0), (39.64, 7.4))): y = voice('h1', s, 1.45); y = y[:int(.235 * SR)]; y = y * np.clip((len(y) - np.arange(len(y))) / (.05 * SR), 0, 1); say(f'h{i}', at, y, (.95, .92, 1.08)[i], .25, .05)
    return b


# ---- more instruments ---------------------------------------------------------------------------------------------------
def struck(m, d, v, kind, r):
    f = hz(m); t = T(d); y = np.zeros(len(t))
    if kind == 'piano':
        B = .00035 * (f / 260) ** 1.2
        for k in range(1, 26):
            q = k * f * np.sqrt(1 + B * k * k)
            if q > 11000: break
            g = k ** (-1.15 - .6 * (1 - v)) * abs(np.sin(pi * k * .125)) * (1 + .3 * r.normal()); z = .55 + f / 700 + k * .28
            for dt in (-.0004, .0003): y += g * np.sin(2 * pi * q * (1 + dt) * t + r.uniform(0, .5)) * (.75 * np.exp(-t * z * 1.7) + .25 * np.exp(-t * z * .35))
        y += filt(r.normal(size=len(t)), 200, 1800) * np.exp(-t * 70) * .25
    elif kind == 'harp':
        for k in range(1, 18):
            if k * f > 10000: break
            y += np.sin(2 * pi * k * f * t * (1 + 1e-4 * k * k)) * abs(np.sin(pi * k * .38)) * k ** -1.25 * np.exp(-t * (1.3 + k * .55 + f / 900))
        y += filt(r.normal(size=len(t)), 700, 4000) * np.exp(-t * 160) * .10
    elif kind == 'glock':
        for h, g, z in ((1, 1., 1.6), (2.76, .45, 3.2), (5.40, .22, 6.), (8.93, .10, 11.)): y += g * np.sin(2 * pi * f * h * t + r.uniform(0, 6)) * np.exp(-t * z) * (f * h < 16000)
    elif kind == 'pizz':
        for k in range(1, 14): y += np.sin(2 * pi * k * f * t) * k ** -1.2 * abs(np.sin(pi * k * .21)) * np.exp(-t * (7 + 2.6 * k))
        y += filt(r.normal(size=len(t)), 250, 1500) * np.exp(-t * 90) * .2
    return y * np.minimum(t / .0015, 1) * np.clip((d - t) / .08, 0, 1) * v ** 1.4


def reed(m, d, v, kind, r):
    """clarinet or bassoon: a tube closed at one end, a little breath, a chiff at the start"""
    f = hz(m); t = T(d + .06); vib = 1 + .004 * np.sin(2 * pi * 5.2 * t) * np.clip((t - .15) * 5, 0, 1); ph = 2 * pi * np.cumsum(f * vib * (1 - .02 * np.exp(-t * 60))) / SR; y = 0
    for k in range(1, 22):
        if k * f > 9000: break
        g = (k ** -1.0 if k % 2 else .16 * k ** -.7) if kind == 'cl' else np.exp(-((k * f - 480) / 330) ** 2) + .35 * np.exp(-((k * f - 1150) / 300) ** 2) + .06; y = y + g * np.exp(-k * f / (1500 + 2500 * v)) * np.sin(k * ph)
    e = np.minimum(t / .018, 1) * np.clip((d + .04 - t) / .05, 0, 1); return (y + filt(r.normal(size=len(t)), 900, 5000) * (.03 + .15 * np.exp(-t * 60))) * e * v


class Warped:
    """the orchestra, given story seconds"""
    def __init__(s, b): s.b = b
    def line(s, who, a, z, *k): s.b.line(who, W(a), W(z), *k)
    def part(s, who, end, *ev): s.b.part(who, W(end), *[(W(e[0]), *e[1:]) for e in ev])
    def chord(s, a, z, *k): s.b.chord(W(a), W(z), *k)
    def mix(s): return s.b.mix()


# ---- the music ------------------------------------------------------------------------------------------------------------
def music():
    r = np.random.default_rng(4); raw = Band(); b = Warped(raw); put = lambda B, at, *a: globals()['put'](B, W(at), *a); dr = []; ex = np.zeros((N + 4 * SR, 2)); S = 1 / 8
    def ost(a, z, bass, k0, k1, who=('va', 'vc'), step=S, fig=(0, 0, 12, 0, 0, 10, 0, 7)):
        n = int(round((W(z) - W(a)) / step)); base = p(bass)[0]
        for w, o in zip(who, (12, 0, -12)): Q = [(base + o + fig[i % len(fig)]) for i in range(n)]; b.line(w, a, z, ' '.join(name(x) for x in Q), k0, k1, 'spic')
    NM = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']; global name
    name = lambda x: f'{NM[x % 12]}{x // 12 - 1}'
    # I. war: C minor, already at full tilt
    ost(0, 2.4, 'C3', .80, 1.0); b.line('cb', 0, 2.4, 'C2 C2 C2 Eb2 C2 C2 Ab1 Bb1', .9, 1., 'det'); b.line('vn', .5, 2.4, 'C5 D5 Eb5 G5 F5 Eb5 D5 G5 Ab5 G5 F5 Eb5 D5 Eb5 F5 G5', .7, 1., 'trem'); b.line('v2', .5, 2.4, 'G4 G4 C5 C5', .7, .95, 'trem')
    for i in range(19): dr.append((i * S, 'mid' if i % 4 else 'oda', (.55, .28, .40, .33)[i % 4] * (1 + i * .02)))
    dr += [(0, 'boom', .9), (1., 'oda', .9), (2., 'oda', 1.), (2.25, 'oda', 1.)]
    brs = [(0., 'C2', .9, .9, 0), (1., 'Ab1', .5, .9, 1), (1.5, 'Bb1', .5, .95, 1), (2., 'C2', .4, 1., 1)]
    # both change: up a semitone, faster drums
    e = Wi(3.2); ost(2.4, e, 'Db3', .95, 1.15, ('va', 'vc', 'cb')); b.line('vn', 2.4, e, 'Ab5 Bb5 C6 Db6 Eb6 F6 G6 Ab6 B6', .8, 1.15, 'trem'); b.line('cho', 2.4, e, 'Ab4 Db5 G5', .55, 1.1, 'sus'); b.line('chm', 2.4, e, 'Db3 G3', .6, 1., 'sus'); brs += [(2.4, 'Db2', .42, 1., 0), (Wi(2.8), 'G1', .40, 1.1, 0)]
    dr += [(2.4, 'boom', 1.)] + [(Wi(2.4 + i * S / 2), 'mid' if i % 4 else 'oda', .45 + i * .045) for i in range(13)]
    # collision, then the two forces gather
    dr += [(4.283, 'boom', 1.25), (4.283, 'oda', 1.1), (4.30, 'oda', 1.)]; brs += [(4.283, 'C2', 1.3, 1., 0), (4.283, 'G1', 1.3, .9, 0)]; b.part('cho', 5.8, (4.32, 'C5', .55), (5.0, 'Bb4', .35)); b.part('vc', 5.8, (4.4, 'C3', .6), (5.1, 'Eb3', .5))
    for a, z, ch, k in ((5.8, 6.4, 'Ab1 Ab2 Eb4 Ab4 C5', .45), (6.4, 7., 'Bb1 Bb2 F4 Bb4 D5', .58), (7., 7.6, 'C2 C3 G4 C5 Eb5', .70), (7.6, 8.2, 'Db2 Db3 Ab4 Db5 F5', .95)): b.chord(a, z, ch, k, k + .12, 'trem'); q = ch.split(); b.line('chu', a, z, q[3], k, k + .1, 'sus'); b.line('chm', a, z, q[2].replace('4', '3'), k, k + .1, 'sus')
    b.line('vn', 7.0, 8.2, 'C5 D5 Eb5 F5 G5 Ab5 Bb5 C6', .5, 1., 'leg')
    for i in range(12): dr.append((7.0 + i * .1, 'mid', .2 + i * .055))
    # the shot: everybody
    ost(8.2, 11.85, 'C3', .95, 1.1, ('va', 'vc', 'cb')); brs += [(8.42, 'C2', .75, 1., 0), (9.2, 'Ab1', .75, 1., 0), (10., 'F2', .75, 1., 0), (10.8, 'G1', 1.05, 1., 0)]
    b.line('cho', 8.42, 11.86, [('C5', 3), ('Eb5', 1), ('D5', 2), ('G5', 3), ('F5', 1), ('Ab5', 2), ('G5', 3)], .9, 1.05, 'sus'); b.line('chm', 8.42, 11.86, 'G3 Eb4 F4 G4', .9, 1., 'sus'); b.line('vn', 8.42, 11.86, 'C6 B5 C6 D6 Eb6 D6 C6 G5 Ab5 Bb5 C6 D6 Eb6 F6 G6 F6 G6 Ab6 G6 F6 G6 Ab6 B6 B6', .85, 1.1, 'det'); b.line('v2', 8.42, 11.86, 'Eb5 D5 F5 G5 Ab5 G5 D5 F5', .8, 1.05, 'trem')
    for i in range(33): t = Wi(7.2 + i * S); dr.append((t, 'mid' if i % 4 else 'oda', (.95, .45, .62, .52)[i % 4])) if t < 11.8 else None
    dr += [(8.42, 'boom', 1.2), (10., 'boom', .9), (10.8, 'boom', 1.), (11.35, 'boom', 1.)]; brs += [(11.35, 'Ab1', .7, 1.1, 0)]
    # II. the joke, played by a very serious orchestra
    for i, (m, w) in enumerate(((36, 1), (None, 1), (43, 1), (None, 1), (39, 1), (38, 1), (36, 1), (31, 1), (36, 1), (43, 1), (44, 1), (43, 1))):
        if m: put(ex, 12.74 + i * .115, reed(m, .10, .8, 'bn', r), .16, .25); put(ex, 12.74 + i * .115, struck(m, .5, .9, 'pizz', r), .30, .45)
    for i, m in enumerate((72, 74, 75, 79, 78, 79, 84)): put(ex, 13.42 + i * .092, reed(m, .08, .55, 'cl', r), .10, -.3)
    b.chord(13.95, 14.12, 'G1 G2 D4 B4 G5', 1., 1., 'det'); b.line('vn', 14.12, 14.68, 'G4 A4 B4 C5 D5 E5 F5 G5 A5 B5 C6 D6 E6 F6 G6', .7, 1.05, 'det'); b.line('va', 14.12, 14.68, 'G3 A3 B3 C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 F5 G5', .7, 1., 'det'); brs += [(14.10, 'G1', .5, 1., 0), (15.2, 'C2', .7, 1., 1)]; dr += [(14.08, 'boom', .9), (14.08, 'oda', 1.), (15.2, 'oda', 1.), (15.2, 'boom', .9)]
    b.part('vn', 15.2, (14.72, 'G6', .5), (14.95, 'Ab6', .9)); b.part('cb', 15.2, (14.76, 'G1', .7))
    for i, m in enumerate((55, 58, 60, 63, 66, 67, 60, 63, 67, 72, 70, 67, 63, 67, 60, 63, 67, 72, 75, 74, 72, 67)): a = Wi(14.939 + i * .0935); put(ex, a, reed(m, .08, .6, 'cl', r), .10, -.25); put(ex, a, struck(m - 12, .4, .7, 'pizz', r), .22, .2)
    ost(Wi(15.0), 17., 'C3', .5, .85, ('vc',)); b.chord(16.55, 17.0, 'Ab1 Ab2 Eb4 Ab4 C5', .6, 1., 'trem'); b.chord(17.0, 17.52, 'Bb1 Bb2 F4 Bb4 D5', 1., .5, 'trem'); b.line('chu', 16.55, 17.5, 'C5 D5', .6, 1., 'sus'); brs += [(17.0, 'Bb1', .55, 1., 0)]; dr += [(17.0, 'boom', 1.), (17., 'oda', .9)]
    # III. small, then very large
    for i, (at, m) in enumerate(((18.3, 60), (18.62, 59), (18.92, 55))): put(ex, at, struck(m, .7, .5, 'pizz', r), .30, (-1) ** i * .3)
    q = 0
    for i in range(int((22.9 - 19.12) / S)):
        t = 19.12 + i * S; k = .35 + .65 * i / 30; y = epic.band(r, int(.05 * SR), 2600 if i % 2 else 1700, 9000) * np.exp(-T(.05) * (90 if i % 4 else 45)); put(ex, t, y, .10 * k, (-.5, .5, -.2, .3)[i % 4])
        if i % 2 == 0: y = sum(np.sin(2 * pi * f * T(.16)) * np.exp(-T(.16) * z) for f, z in ((410, 38), (1130, 50), (1890, 70))); put(ex, t, y, .07 * k, (i % 8) / 4 - 1)
    ost(19.12, 21.4, 'D2', .55, .9, ('vc', 'cb'), S, (0, 0, 0, 0, 1, 0, 0, 0)); dr += [(19.12 + i * .5, 'rim', .4 + .06 * i) for i in range(5)]
    ost(21.4, 22.95, 'D3', .8, 1.15, ('va', 'vc', 'cb'), S, (0, 0, 3, 0, 0, 5, 0, 6)); brs += [(21.45, 'D2', .5, .85, 0), (21.95, 'F2', .45, .9, 0), (22.4, 'Ab1', .5, 1., 0), (22.92, 'D2', 1., 1., 0), (22.92, 'A1', 1., .9, 0), (23.7, 'Eb2', .5, 1., 0), (24.2, 'D2', .55, 1., 0)]
    b.line('chm', 21.45, 24.78, 'D3 F3 Ab3 D4 Eb4 D4', .6, 1.1, 'sus'); b.line('cho', 22.4, 24.78, 'D5 Eb5 F5', .8, 1.1, 'sus'); ost(22.95, 24.76, 'D3', 1.05, 1.15, ('va', 'vc', 'cb'), S, (0, 0, 1, 0, 0, 6, 0, 5)); b.line('vn', 23.2, 24.76, 'D5 Eb5 F5 Ab5 A5 Bb5 C6 D6', .8, 1.1, 'trem')
    for i in range(27): t = 21.45 + i * S; dr.append((t, 'mid' if i % 4 else 'oda', min(.35 + i * .028, 1.) * (1 if i % 4 == 0 else .6)))
    dr += [(22.35, 'boom', 1.), (22.92, 'boom', 1.3), (23.7, 'boom', .8), (24.45, 'oda', 1.), (24.6, 'oda', 1.1)]
    # IV. heaven: D major comes out of nowhere
    b.line('chu', 24.95, 26.45, 'A4 A4 D5', .30, .60, 'sus'); b.line('cho', 25.3, 26.45, 'D5 F#5', .26, .62, 'sus'); b.part('vn', 26.45, (24.95, 'A6', .22), (25.7, 'D7', .34)); b.part('org' if False else 'vc', 26.45, (25.0, 'D3', .35))
    for a, z, ch, up, k in ((26.45, 27.15, 'D2 A3 F#4 A4 F#5', 'F#5', 1.), (27.15, 27.85, 'G2 B3 G4 D5 G5', 'G5', 1.), (27.85, 28.6, 'A2 A3 E4 C#5 E5', 'E5', .42), (28.6, 29.32, 'B2 F#3 D4 B4 D5', 'D5', .42)): b.chord(a, z, ch, k, k * .95, 'sus'); b.line('cho', a, z, up, k, k, 'sus'); b.line('chm', a, z, ch.split()[1], k * .9, k * .9, 'sus'); b.line('chu', a, z, ch.split()[3], k * .9, k * .9, 'sus')
    b.line('org', 26.45, 27.85, 'D3 G2', .7, .6); brs += []; dr += [(26.45, 'boom', .7)]
    arp = [p(x) for x in ('D3 A3 D4 F#4 A4 D5 F#5 A5', 'G3 B3 D4 G4 B4 D5 G5 B5', 'A3 C#4 E4 A4 C#5 E5 A5 C#6', 'B3 D4 F#4 B4 D5 F#5 B5 D6')]
    for i in range(24): t = 25.0 + i * .061; put(ex, t, struck(p('D3 E3 F#3 A3 B3 D4 E4 F#4 A4 B4 D5 E5 F#5 A5 B5 D6 E6 F#6 A6 B6 D7 E7 F#7 A7')[i], 2.2, .35 + .02 * i, 'harp', r), .20, i / 12 - 1)
    for j, a in enumerate((26.45, 27.15, 27.85, 28.6)):
        for i in range(8): put(ex, a + i * .0875, struck(arp[j][i], 1.8, .55 if j < 2 else .4, 'harp', r), .24, i / 8 - .5)
    b.line('vn', 29.32, 29.98, 'D5 E5 F#5 G5 A5 B5 C#6 D6 E6 F#6 G6 A6 B6 C#7', .7, 1.1, 'leg'); b.line('va', 29.32, 29.98, 'D4 E4 F#4 G4 A4 B4 C#5 D5 E5 F#5 G5 A5 B5 C#6', .7, 1.05, 'leg'); dr += [(29.98, 'boom', .9), (30.16, 'boom', .9), (29.98, 'oda', .7)]
    b.chord(29.98, 30.62, 'G1 B3 G4 D5 G5', 1., .8, 'sus'); b.chord(30.62, 31.3, 'A1 A3 E4 C#5 E5', .8, .45, 'sus'); b.line('cho', 29.98, 31.3, 'B5 A5', 1., .5, 'sus'); b.line('chu', 29.98, 31.3, 'G4 E4', .9, .45, 'sus'); b.line('chm', 29.98, 31.3, 'D4 C#4', .9, .45, 'sus')
    for i, m in enumerate((86, 90, 93, 98)): put(ex, 29.98 + i * .05, struck(m, 2.6, .8, 'glock', r), .12, i * .3 - .45)
    # V. love: a slow song in D, one bar = 1.55 s
    bars = [(31.3, 'D3 A3 D4 F#4'), (32.0, 'A2 E3 A3 C#4'), (32.7, 'B2 F#3 B3 D4'), (33.4, 'G2 D3 G3 B3'), (34.1, 'D3 A3 D4 F#4'), (34.8, 'E3 B3 E4 G4'), (35.5, 'G2 D3 B3 D4'), (36.2, 'D3 A3 D4 F#4'), (36.9, 'G2 D3 B3 D4'), (37.6, 'D3 A3 D4 F#4')]
    for i, (a, ch) in enumerate(bars):
        q = p(ch); k = (.50, .5, .55, .6, .42, .45, .62, .85, .45, .34)[i]
        for j, x in enumerate((0, 1, 2, 3, 2, 1)): put(ex, a + j * .1167, struck(q[x], 2.4, k * (1 if j == 0 else .7), 'piano', r), .30, -.25 + .1 * x)
    tune = [(31.3, 'F#5', .50), (31.82, 'E5', .40), (32.0, 'E5', .5), (32.52, 'C#5', .4), (32.7, 'D5', .55), (33.22, 'F#5', .45), (33.4, 'B5', .65), (33.92, 'A5', .5), (34.1, 'F#5', .4), (34.8, 'G5', .45), (35.5, 'B5', .65), (35.85, 'C#6', .7), (36.2, 'D6', .95), (36.9, 'B5', .5), (37.25, 'A5', .42), (37.6, 'F#5', .4), (38.0, 'E5', .32), (38.3, 'D5', .34)]
    for a, m, k in tune: put(ex, a, struck(p(m)[0], 2.6, k + .1, 'piano', r), .34, .05); put(ex, a, struck(p(m)[0] + 12, 2., k * .7, 'glock', r), .055, .35)
    b.part('v2', 38.3, (31.3, 'A4', .25), (32.0, 'A4', .28), (32.7, 'B4', .32), (33.4, 'D5', .38), (34.1, 'A4', .30), (34.8, 'B4', .34), (35.5, 'D5', .55), (36.2, 'F#5', .95), (36.6, 'F#5', .5), (36.9, 'D5', .3), (37.6, 'A4', .22)); b.part('va', 38.3, (31.3, 'F#4', .25), (32.0, 'E4', .28), (32.7, 'F#4', .30), (33.4, 'G4', .35), (34.1, 'F#4', .30), (34.8, 'G4', .32), (35.5, 'G4', .5), (36.2, 'A4', .85), (36.9, 'G4', .3), (37.6, 'F#4', .2)); b.part('vc', 38.2, (31.3, 'D3', .28), (32.0, 'A2', .28), (32.7, 'B2', .30), (33.4, 'G2', .35), (34.1, 'D3', .3), (34.8, 'E3', .32), (35.5, 'G2', .5), (36.2, 'D3', .8), (36.9, 'G2', .3), (37.6, 'D3', .2)); b.part('solo', 37.5, (33.4, 'D5', .30), (34.1, 'A5', .36), (34.8, 'B5', .42), (35.5, 'D6', .6), (36.2, 'F#6', .9), (36.75, 'E6', .4), (36.95, 'D6', .35)); b.line('cho', 35.9, 36.9, 'A4 D5', .3, .55, 'sus')
    dr = [(W(a), *q) for a, *q in dr]; brs = [(W(a), *q) for a, *q in brs]
    X = b.mix(); X = np.pad(X, ((0, max(N + 4 * SR - len(X), 0)), (0, 0)))[:N + 4 * SR]; D = epic.drums(dr, len(X)) * .30
    for a, m, d, v, st in brs: globals()['put'](X, a, epic.brass(p(m)[0], d, v, int(a * 100), bool(st)), .085, .1)
    X = X + ex * 1.15; X = X + hall(X) * .85 + D + hall(D) * .25
    X = X + epic.rise([(2.45, 3.2, .20), (6.6, 7.4, .16), (10.4, 11.2, .12), (13.7, 14.22, .10), (14.9, 15.8, .07), (16.6, 17., .12), (21.5, 22.92, .20), (29.4, 29.98, .10)], len(X)) * .5
    t = np.arange(len(X)) / SR; lev = np.interp(t, *warp((0, .95), (2.36, 1.), (4.18, 1.05), (4.25, .4), (4.28, 1.), (5.7, .75), (5.85, .8), (7., .85), (8.2, 1.), (11.86, 1.08), (11.90, 0), (12.70, 0), (12.72, .8), (14.7, .95), (14.73, .5), (15.2, .95), (17.5, 1.), (17.62, .25), (17.76, 0), (18.2, 0), (18.25, .7), (21., .85), (22.9, 1.05), (24.74, 1.12), (24.80, 0.), (24.92, .8), (26.4, .9), (26.5, 1.02), (27.8, .9), (29.3, .8), (29.98, 1.05), (31.2, .8), (36.0, .9), (36.3, 1.05), (37., .8), (37.5, .72), (38.6, .35), (39.06, 0.), (44, 0)))
    X = X * lev[:, None]
    return master(X)[:N]


# ---- effects ----------------------------------------------------------------------------------------------------------------
def effects():
    r = np.random.default_rng(21); b = np.zeros((N, 2)); P = lambda at, y, g=1., pan=0.: put(b, W(at), y, g, pan); R = real
    # 1 dive
    P(0, R.air(r, 2.3, 180, 5200, .72), .75, -.1); P(.1, R.air(r, 2.0, 90, 1500, .8), .8, .2); P(1.15, R.air(r, .55, 300, 6000, .5), .7, -.7); P(1.4, R.air(r, .5, 300, 6000, .5), .7, .7); P(1.72, R.blast(r, 1.5), .34); P(.9, R.shards(r, 1.0, 60), .20, .4); P(1.3, R.stones(r, .9, 40), .30, -.3); P(1.1, R.plasma(r, 1.3, 70, 160), .25, -.6); P(1.1, R.plasma(r, 1.3, 55, 130), .25, .6)
    # 2 both change in the middle of the charge (film seconds, no story time here)
    F = lambda at, y, g=1., pan=0.: put(b, at, y, g, pan)
    def morph(at, d, pan, f0, k=1.):                                                       # wet skin, a rising tone, wind that winds up
        t = T(d); q = t / d; F(at, R.squelch(r, d * .8), .42 * k, pan); F(at + d * .55, R.squelch(r, .16), .40 * k, pan); F(at, sum(np.sin(2 * pi * np.cumsum(f0 * m * 2 ** (1.6 * q)) / SR) * g for m, g in ((1, 1.), (1.5, .5), (2.01, .35))) * np.sin(pi * q) ** 1.3 * (1 + .35 * np.sin(2 * pi * np.cumsum(7 + 16 * q) / SR)), .075 * k, pan); F(at, R.air(r, d, 300, 5200, .72), .42 * k, -pan * .5); F(at, norm(R.wind(r, d, 1800, 8000, 6)) * q ** 1.5, .10 * k, pan)
    morph(2.42, .70, -.6, 190); morph(2.48, .70, .6, 120); F(2.70, R.blast(r, .9), .30); F(2.72, R.stones(r, .6, 30, .5), .18); F(2.95, R.body(r, False, 'metal'), .10, .6); F(2.93, R.current(r, .35), .16, -.6)
    morph(10.36, .78, .15, 150, 1.05); F(11.02, R.body(r, False, 'gel'), .34, .1); morph(14.84, .98, -.05, 170, .95); F(15.48, R.squelch(r, .12), .3)
    # 3 collision
    h = 4.283; P(h - .06, R.air(r, .08, 900, 8000, .9), .4); P(h, R.body(r, True, 'deep'), .85); P(h, R.blast(r, 2.2), .95); P(h + .01, R.shards(r, 1.2, 60), .20, .5); P(h + .04, R.body(r, True, 'crack'), .5); P(h + .1, R.stones(r, 1.4, 120, 1.3), .5, -.4); P(h + .15, R.stones(r, 1.4, 110, 1.1), .45, .5); P(4.36, R.air(r, .7, 200, 2600, .5), .4, -.5); P(5.03, R.body(r, True, 'gel'), .55, -.4); P(5.05, norm(R.wind(r, .7, 300, 3000, 6)) * np.exp(-T(.7) * 3), .28, -.45); P(5.1, R.stones(r, .5, 24, .6), .22, -.4)
    # 4 two forces
    P(6.05, R.warp(r, 1.4, True), .42, -.7); P(6.45, R.warp(r, 1.1, False), .40, .7); P(5.95, R.stones(r, 1.2, 30, .5), .14); P(7.12, R.current(r, .7), .30); P(7.10, R.gather(r, .75), .55); P(7.72, R.implode(r, .25), .7); P(7.72, R.blast(r, 1.) * .8, .45); P(7.7, R.plasma(r, .9, 44, 60), .5)
    # 5 the shot
    P(8.28, R.gather(r, .14), .5); P(8.42, R.loose(r, 1.6), .85); y = R.plasma(r, 3.5, 58, 74); P(8.42, y * np.interp(T(3.5)[:len(y)], (0, .3, 1.3, 1.6, 2.0, 2.7, 3.5), (.5, .5, .75, 1.2, .5, .8, 1.3)), .52, -.05); P(8.45, R.current(r, 3.3, 70), .20, .2); P(9.6, R.air(r, .7, 60, 900, .55), .9); P(9.65, R.air(r, .6, 300, 5000, .5), .6, .3)
    for i in range(15): a = 8.6 + i * .135; P(a, R.shards(r, .5, 24), .22, (-1) ** i * .75); P(a + .04, R.stones(r, .35, 14), .20, (-1) ** (i + 1) * .5)
    P(8.6, R.steel(r, 1.9, 34, 55), .22); P(10.2, R.air(r, .24, 400, 6000, .5), .5); P(10.4, R.gather(r, .6), .5)
    # 6 gone
    P(11.05, R.plasma(r, 1.36, 80, 200), .34); P(11.58, R.gather(r, .33), .8); t = T(.33); P(11.62, np.sin(2 * pi * np.cumsum(520 * np.exp(-t * 7) + 50) / SR) * np.minimum(t / .02, 1), .30); P(11.86, R.squelch(r, .05) * .8, .5)
    y = np.tanh(3 * sum(np.sin(2 * pi * k * np.cumsum(92 + 26 * np.sin(2 * pi * 3.1 * T(.27)) + 7 * np.repeat(r.normal(size=18), 720)[:len(T(.27))]) / SR) / k for k in range(1, 12)) * (.55 + .45 * np.sin(2 * pi * 31 * T(.27)))); t = T(.27); y = R.through(y * np.minimum(t / .02, 1) * np.clip((.27 - t) / .08, 0, 1), ((420, 90, 1.), (900, 160, .7), (2300, 300, .2))); P(12.25, norm(y), .42); P(12.29, R.squelch(r, .1), .16)
    # 7 the mallet
    P(12.76, R.air(r, .45, 120, 1500, .6), .6, .3); P(12.95, R.steel(r, .35, 60, 110), .16); P(13.14, R.body(r, True, 'hollow'), .5, .1); P(13.22, R.body(r, False, 'metal'), .22); P(14.05, R.body(r, True, 'ground'), .8); P(14.08, R.stones(r, .8, 60), .4); P(14.10, R.air(r, .5, 160, 2600, .35), .7); P(14.70, R.air(r, .56, 70, 1500, .85), 1.); P(14.74, R.air(r, .5, 300, 5200, .85), .5); P(15.18, R.air(r, .4, 60, 700, .25), .8)
    # 8 machine, lamp, beam, tock
    rb = np.random.default_rng(88)
    def tinkle(at, k):                                                                     # the bell on the cat's collar: a few loose strikes of the pellet
        for j, d in enumerate((0, .07, .15, .25, .37)): q = T(.7); P(at + d, sum(a * np.sin(2 * pi * f * (1 + rb.normal(0, .002)) * q) * np.exp(-q * z) for f, a, z in ((2480, 1., 9), (3915, .55, 13), (5630, .4, 18), (7480, .2, 26))) * np.minimum(q / .001, 1), k * .11 * .72 ** j, rb.uniform(-.2, .2))
    tinkle(15.84, .9); tinkle(16.24, .45); tinkle(17.79, .35); tinkle(23.02, .35); tinkle(30.0, .5)
    def click(at, f=1900, k=.3, pan=0.): t = T(.12); P(at, (sum(np.sin(2 * pi * f * m * t) * np.exp(-t * z) for m, z in ((1, 60), (1.63, 80), (2.71, 110))) + r.normal(size=len(t)) * np.exp(-t * 600)), k * .4, pan)
    for i in range(9): click(15.44 + i * .052, 1200 + 160 * (i * 5 % 7), .30, (-1) ** i * .5); P(15.44 + i * .052, R.body(r, False, 'metal') * .5, .13, (-1) ** i * .4)
    t = T(.4); P(15.62, np.sin(2 * pi * np.cumsum(420 + 900 * (t / .4) ** 2) / SR) * np.sin(pi * t / .4), .07); P(15.92, R.body(r, False, 'metal'), .30)
    P(15.98, norm(R.wind(r, .4, 1500, 7000, 5)) * np.exp(-T(.4) * 9), .22); P(16.1, R.warp(r, .5, False), .15); click(16.42, 900, .4); click(16.56, 2600, .5); t = T(.5); P(16.55, sum(np.sin(2 * pi * np.cumsum(f * (1 + 2.4 * (t / .5) ** 1.6)) / SR) for f in (180, 271, 363)) * (t / .5) ** 1.2 * np.clip((.5 - t) / .01, 0, 1), .10); P(16.62, R.steel(r, .4, 90, 260), .10)
    t = T(.62); hum = (np.sin(2 * pi * 118 * t) + .6 * np.sin(2 * pi * 236.6 * t) + .5 * np.sin(2 * pi * np.cumsum(1900 - 1500 * (t / .62)) / SR) + .35 * R.noise(r, len(t), 900, 9000, .2)) * np.minimum(t / .015, 1) * np.clip((.62 - t) / .1, 0, 1) * (1 + .3 * np.sin(2 * pi * 31 * t)); P(17., R.blast(r, .6), .4); P(17., hum, .33)
    t = T(.5); P(17.04, np.sin(2 * pi * np.cumsum(900 * np.exp(-t * 3.2) + 240) / SR * 1.7) * np.sin(pi * t / .5) ** .7, .10); t = T(.22); P(17.52, np.sin(2 * pi * np.cumsum(2100 - 3400 * t) / SR) * np.sin(pi * t / .22) ** .6, .035)
    t = T(.25); P(17.78, sum(g * np.sin(2 * pi * f * t) * np.exp(-t * z) for f, g, z in ((1240, 1., 55), (2110, .6, 80), (3630, .3, 120))) * np.minimum(t / .0006, 1), .30, .1)
    # 9 suit
    P(18.24, norm(R.bubbles(r, .2, 4, 3, 7)), .12, .3)
    for i in range(16): a = 19.32 + i * .043; click(a, 2300 + 330 * (i * 5 % 6), .20, (-1) ** i * .4); P(a, R.body(r, False, 'metal'), .07 + .004 * i, (-1) ** i * .3)
    P(20.0, R.body(r, False, 'metal'), .22); click(20.06, 3100, .28); P(20.52, R.steel(r, .14, 200, 420), .15); click(20.68, 1500, .6); P(20.68, R.body(r, False, 'metal'), .30)
    for i in range(7): click(20.71 + i * .021, 3400, .22)
    click(20.87, 800, .7); P(20.87, R.body(r, True, 'metal'), .30); t = T(.5); P(20.9, sum(np.sin(2 * pi * np.cumsum(f * (1 + 1.4 * t)) / SR) for f in (55, 110, 166, 331)) * np.minimum(t / .3, 1) * np.clip((.5 - t) / .05, 0, 1), .13)
    # 10 giant
    t = T(1.7); q = t / 1.7; y = np.tanh(2.2 * sum(np.sin(2 * pi * np.cumsum(f * (1 - .45 * q)) / SR) for f in (74, 111.5, 37))) * q ** .6 * np.clip((1.7 - t) / .2, 0, 1) * (1 + .3 * np.sin(2 * pi * 13 * t)); P(21.4, y, .34); P(21.4, R.collapse(r, 1.5, 6)[:int(3.2 * SR)] * .5, .8); P(21.6, R.steel(r, 1.4, 60, 26), .40)
    P(22.35, R.blast(r, 1.6), .8); P(22.4, R.shards(r, 1.2, 160), .32, -.5); P(22.55, R.shards(r, 1.1, 130), .28, .6); P(22.92, R.body(r, True, 'deep'), .9); P(22.92, R.blast(r, 2.4), .9); P(22.95, R.stones(r, 1.5, 150, 1.6), .5); P(23.35, R.body(r, True, 'metal'), .35, -.5); P(23.5, R.body(r, True, 'metal'), .30, .4); P(23.1, R.roar(r, .9, 48) * .8, .22); P(23.7, R.gather(r, 1.05), .55, .3); P(23.7, R.warp(r, 1.05, True), .30, -.6); P(23.8, R.current(r, .95, 60), .28, .4)
    # 11 light
    t = T(3.); P(24.82, sum(np.sin(2 * pi * f * t + i) * g for i, (f, g) in enumerate(((1174.7, .5), (1760, .35), (2349, .25), (3520, .12)))) * np.minimum(t / .08, 1) * np.exp(-t * 1.5), .07); P(25.7, R.air(r, .8, 200, 3000, .6), .5)
    def flap(at, k, pan=0.): P(at, R.noise(r, int(.42 * SR), 60, 900, .8) * np.sin(pi * T(.42) / .42) ** 1.6, .55 * k, pan); P(at + .05, R.noise(r, int(.3 * SR), 1500, 8000, .3) * np.sin(pi * T(.3) / .3) ** 2 * R.rough(r, int(.3 * SR), 70, .9), .16 * k, -pan)
    for a, k in ((26.45, .8), (26.75, 1.1), (27.35, .7), (27.95, .4), (28.6, .3)): flap(a, k, .3); flap(a + .03, k * .8, -.4)
    P(28.0, R.steel(r, .95, 26, 78) * np.linspace(.4, 1, int(.95 * SR)), .20); P(28.2, norm(R.wind(r, .8, 2500, 9000, 8)), .03)
    # 12 arrow
    t = T(.8); P(29.32, sum(np.sin(2 * pi * 123 * k * t) * np.exp(-t * (4 + k * 2)) / k for k in range(1, 9)) * np.minimum(t / .001, 1), .45); P(29.32, R.slash(r), .4); P(29.36, R.blast(r, 1.0), .36); P(29.34, R.air(r, .66, 400, 8500, .93), .75); P(29.5, R.air(r, .5, 120, 1600, .9), .5)
    for a, k in ((29.98, 1.), (30.16, .9)):
        P(a, R.body(r, False, 'gel'), .42)
        for i, m in enumerate((81, 85, 88, 93, 97, 100, 105)): P(a + i * .034, struck(m, 1.9, .7, 'glock', r), .11 * k, i / 4 - .8)
    P(30.02, R.slower(R.air(r, .6, 200, 2000, .15), 1.7), .35); P(30.36, norm(R.wind(r, 1., 3500, 12000, 14)) * np.exp(-T(1.) * 2.2), .15); P(30.4, norm(R.bubbles(r, .9, 90, .5, 1.2)), .10); P(30.55, R.squelch(r, .5), .35); P(31.0, R.squelch(r, .18), .3)
    # 13 - 14
    for i, a in enumerate(np.linspace(32.15, 33.8, 9)): P(a, struck((88, 93, 90, 95, 98, 93, 100, 97, 102)[i], .9, .35, 'glock', r), .035, (-1) ** i * .5)
    for a in (33.36, 33.8): P(a, R.squelch(r, .10), .10)
    P(34.02, R.squelch(r, .35), .34); P(34.5, filt(R.squelch(r, 1.7), None, 2600), .26); P(35.4, norm(R.bubbles(r, 1., 40, 3, 11)), .20); P(36.26, struck(98, 1.6, .7, 'glock', r), .07); P(36.24, R.air(r, .5, 200, 2200, .4), .16)
    # 15 - 16
    P(36.86, R.squelch(r, .40), .34); t = T(.13); plop = lambda k: np.sin(2 * pi * np.cumsum(240 * k + 700 * k * (t / .13) ** 2) / SR) * np.sin(pi * t / .13) ** .7; P(37.34, plop(1.), .24, -.2); P(37.42, plop(.8), .2, .2); P(37.60, plop(1.7), .30); P(37.70, R.squelch(r, .12), .16)
    for a, k, L in ((39.14, 1., .19), (39.39, 1.08, .19), (39.64, 1.2, .22)): t = T(.11); P(a, np.sin(2 * pi * np.cumsum(k * (210 + 520 * (t / .11) ** 2)) / SR) * np.sin(pi * t / .11) ** .7, .12); P(a + L, R.body(r, False, 'gel')[:int(.12 * SR)] * np.exp(-T(.12) * 26), .16)
    fade = np.interp(np.arange(N) / SR, [W(x) for x in (0, 11.88, 11.905, 12.19, 12.20, 24.76, 24.81, 24.815, 39.93, 39.98)], (1, 1, 0, 0, 1, 1, 0, 1, 1, 0)); w = room(b.mean(1) * .5, 1.1, .20, 9, 3800)[:N]; return np.tanh((b + w * .6) * fade[:, None] * .95)


def ambience():
    r = np.random.default_rng(8); t = np.arange(N) / SR; b = np.zeros((N, 2)); lev = lambda *k: np.interp(t, *warp(*k))[:, None]; st = lambda lo, hi, s: np.stack([real.noise(r, N, lo, hi) * real.rough(r, N, s, .7) for _ in (0, 1)], 1)
    b += st(90, 700, .9) * lev((0, .30), (1.2, .22), (2.4, .16), (4.2, .12), (4.4, .10), (10.8, .12), (11.88, .10), (11.90, 0), (12.2, 0), (12.7, .05), (18.2, .05), (21.4, .06), (24.7, .10), (25., .05), (25.8, .16), (29.3, .16), (30., .05), (31.2, .03), (39., .025), (39.9, .02), (39.95, 0)); b += st(1200, 7000, 3.) * .5 * lev((0, .10), (2.3, .05), (4.3, .05), (10.8, .05), (11.88, .04), (11.9, 0), (12.3, 0), (12.8, .03), (25.8, .03), (31.2, .012), (39.9, .010), (39.95, 0))
    # birds of the town, once it is quiet again
    for a in np.r_[np.linspace(31.5, 38.8, 13) + r.uniform(-.2, .2, 13), 18.35, 18.8]:
        f0 = r.uniform(2600, 4600); pan = r.uniform(-.9, .9)
        for j in range(r.integers(2, 5)): u = T(.075); put(b, a + j * r.uniform(.09, .13), np.sin(2 * pi * np.cumsum(f0 * (1 + .16 * np.sin(2 * pi * u * r.uniform(9, 19)))) / SR) * np.sin(pi * u / .075) ** 2, .018, pan)
    return b


def main():
    STEM.mkdir(exist_ok=True); D = dialogue(); print({k: (round(a, 2), round(b, 2), e, 'LATE' if e and b > e + .06 else 'ok') for k, (a, b, e) in LINES.items()})
    if '--voices' in sys.argv: wr(STEM / 'dialogue.wav', D); return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: E, A_, M = [f.result() for f in (ex.submit(effects), ex.submit(ambience), ex.submit(music))]
    e = np.convolve(np.abs(D).max(1), np.ones(4800) / 4800, 'same'); e = np.convolve(np.clip(e / .05, 0, 1), np.hanning(9600) / np.hanning(9600).sum(), 'same'); t = np.arange(N) / SR
    DYN = 10 ** (np.interp(t, *warp((0, -2.5), (2.3, -1.5), (4.1, 0), (4.28, 0), (5.6, -3.5), (7.6, -1.5), (8.4, .8), (11.8, 1.2), (12.8, -3.5), (14., -1), (15.6, -4), (17., 0), (18.3, -6), (21.4, -3.5), (22.9, 1.2), (24.7, 1.2), (25., -4), (26.4, 1.), (27.8, -2.), (29.3, -3), (29.98, .5), (31.2, -7), (35.9, -6), (36.25, -2.5), (37., -7), (39., -9))) / 20)
    Mx = M * (.60 * DYN * (1 - .70 * e))[:, None]; Ex = E * (.92 * (1 - .60 * e))[:, None]; Dx = D * 1.42; Ax = A_
    for n, x in (('dialogue', Dx), ('music', Mx), ('sfx', Ex), ('ambience', Ax)): print(n, 'peak', round(np.abs(x).max(), 3), 'rms dB', round(20 * np.log10(x.std() + 1e-9), 1)); 
    X = Dx + Mx + Ex + Ax; m = N // 240; pk = np.abs(X)[:m * 240].max(1).reshape(-1, 240).max(1); g = np.minimum(1, .89 / np.maximum(pk, 1e-6)); g = np.min([np.roll(g, i) for i in range(-5, 6)], 0); w = np.hanning(13); g = np.convolve(np.pad(g, 6, 'edge'), w / w.sum(), 'valid'); G = np.interp(np.arange(N), np.arange(m) * 240 + 120, g)[:, None]
    G = G * np.interp(t, (0, .02, 39.95, 40), (0, 1, 1, 0))[:, None]; X = X * G; print('mix peak', np.abs(X).max(), 'limited to', g.min())
    for n, x in (('dialogue', Dx), ('music', Mx), ('sfx', Ex), ('ambience', Ax)): wr(STEM / f'{n}.wav', x * G)          # the four stems add up to the mix exactly
    wr(HERE / 'mix.wav', X)


if __name__ == '__main__': main()
