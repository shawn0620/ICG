"""Procedural stereo action foley, mixed under an original 40 s Sound cue.
Edited Japanese voice cues, with credits in README.md.
"""

import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
SR = 48000
N = SR * 40


def mix(voices=True):
    rng = np.random.default_rng(96203)
    bus = np.zeros((N, 2))

    def put(start, x, pan=0):
        i = int(round(start * SR))
        n = min(N - i, len(x))
        if n <= 0:
            return
        p = np.clip(pan, -1, 1)
        bus[i : i + n] += x[:n, None] * np.array([np.sqrt(0.5 - 0.5 * p), np.sqrt(0.5 + 0.5 * p)])

    def time(d):
        return np.arange(int(SR * d)) / SR

    def tone(t, hz):
        return np.sin(2 * np.pi * np.cumsum(hz + 0 * t) / SR)

    def noise(t, lo, hi):
        a = np.fft.rfft(rng.normal(size=len(t)))
        f = np.fft.rfftfreq(len(t), 1 / SR)
        a *= np.minimum(1, (f / lo) ** 2) / (1 + (f / hi) ** 4)
        x = np.fft.irfft(a, n=len(t))
        return x / max(0.0001, x.std())

    def whoosh(at, d, v, pan, hi=1600):
        t = time(d)
        u = t / d
        x = 0.24 * noise(t, 90, hi) + 0.11 * noise(t, 2200, 5700) * u + 0.13 * tone(t, 72 + 153 * u * u)
        x *= v * np.sin(np.pi * u) ** 2
        for h in [-1, 1]:
            put(at, x * np.sqrt(0.5 + 0.5 * h * (2 * u - 1) * pan), h)

    def hit(at, v, pan=0):
        t = time(0.85)
        low = tone(t, 44 + 129 * np.exp(-t * 27)) * np.exp(-7.7 * t)
        body = noise(t, 90, 440) * np.exp(-11 * t)
        click = noise(t, 1500, 7000) * np.exp(-49 * t)
        put(at, v * (0.63 * low + 0.29 * body + 0.21 * click) * (1 - np.exp(-900 * t)), pan)

    def ping(at, hz, v, pan=0, d=0.88):
        t = time(d)
        x = sum(
            tone(t, hz * f) * gain * np.exp(-m * t / d)
            for gain, f, m in [(1, 1, 5), (0.46, 2.01, 8), (0.22, 3.73, 11)]
        )
        put(at, x * v * (1 - np.exp(-t * 672)), pan)

    def water(at, v, pan):
        t = time(0.78)
        put(
            at,
            v
            * (0.13 * noise(t, 330, 4100) + 0.19 * noise(t, 140, 590))
            * np.exp(-6 * t)
            * (1 - np.exp(-74 * t)),
            pan,
        )
        for k in range(26):
            a = rng.uniform(0.02, 0.57)
            f = rng.uniform(320, 1880)
            q = time(0.074)
            put(
                at + a,
                tone(q, f * (1 + q * 5)) * v * 0.039 * np.exp(-q * 57) * np.sin(42 * q),
                pan * 0.7 + 0.19 * rng.random(),
            )

    def power(at, d, freq, v, pan):
        t = time(d)
        u = t / d
        f = freq * (0.65 + u * 0.84 + 0.065 * np.sin(t * 29))
        x = (
            0.34 * tone(t, f)
            + 0.22 * tone(t, 2.03 * f)
            + 0.17 * noise(t, 120, 1450)
            + 0.065 * noise(t, 1800, 6110)
        )
        put(at, v * x * (0.75 + 0.2 * np.sin(29 * t)) * np.sin(np.pi * u) ** 0.7, pan)

    # Make the Doppler passes travel with the two fighters.
    for k in (-1, 1):
        whoosh(0.05, 0.95, 0.63, k, 3300)
        whoosh(1.72, 0.73, 0.58, k, 2100)
        water(2.31, 0.64, k * 0.69)
    for t in [0.99, 1.36, 1.79]:
        hit(t, 1.05)
        whoosh(t - 0.18, 0.29, 0.54, 0.66, 3600)
        water(t, 0.54, 0.3)
    for t in (
        3.42,
        4.11,
        5.24,
        6.63,
        7.31,
        9.44,
        10.73,
        13.64,
        18.52,
        19.38,
        21.97,
        23.56,
        26.18,
        26.62,
        30.85,
        32.45,
        37.02,
        37.28,
    ):
        water(t, 0.42, np.sin(t) * 0.45)
    power(2.78, 1.22, 125, 0.33, -0.34)
    for j in range(30):
        t = 4.29 + 0.062 * j
        whoosh(t - 0.36, 0.39, 0.23 + 0.13 * (j % 4 == 0), 0.95, 3300)
        hit(t, 0.31 + 0.29 * (j % 4 == 0), 0.42)
    for t in [6.03, 18.49, 29.91]:
        hit(t, 1.12, 0.38)
        for j in range(16):
            hit(t + 0.035 * j, 0.14 / (1 + 0.12 * j), 0.62 * np.sin(j * 1.67))
    whoosh(6.14, 0.78, 0.36, 0.48)
    for j in range(9):
        t = 7.65 + 0.032 * j
        hit(t, 0.23, 0.19)
        put(t, noise(time(0.47), 400, 2600) * np.exp(-10 * time(0.47)) * 0.14, 0.63 * np.sin(j))
    whoosh(8.05, 1.42, 0.77, -1, 4600)
    hit(9.4, 0.84, -0.41)
    ping(9.64, 1571, 0.18, -0.35, 1.59)
    for j in range(16):
        t = 10.46 + j * 0.054
        whoosh(t, 0.58, 0.135, 0.79, 2100)
        ping(t, 619 + 97 * j, 0.064, 0.5 * (-1) ** j)
    for j in range(72):
        ping(rng.uniform(11.31, 14.51), rng.uniform(1510, 4800), 0.026, rng.uniform(-0.76, 0.76), 0.38)
    for j in range(24):
        t = 11.92 + j * 0.064
        hit(t, 0.19, 0.53 * np.sin(j))
    whoosh(11.39, 2.48, 0.66, 0.96, 5100)
    whoosh(13.14, 1.49, 0.47, -0.93, 3780)
    hit(14.77, 1.07)
    ping(14.77, 721, 0.31, 0.12, 2.84)
    ping(14.81, 1461, 0.18, -0.18, 2.62)
    for k in range(5):
        t = 15.02 + 0.49 * k
        ping(t, 1564 - 0.42 * k, 0.136, 0.32 * (-1) ** k, 0.092)
    whoosh(15.45, 1.1, 0.78, -1, 2400)
    for j in range(14):
        k = 16.618 + j * 0.096
        whoosh(k - 0.13, 0.18, 0.29, -0.98, 2700)
        hit(k, 0.42, -0.4)
    hit(17.96, 1.47)
    whoosh(17.78, 0.88, 0.84, -1)
    power(19.12, 3.11, 179, 0.46, 0.41)
    for j in range(9):
        whoosh(19.21 + 0.31 * j, 0.56, 0.29, (-1) ** j, 3900)
    hit(22.13, 0.98, 0.38)
    whoosh(22.03, 1.98, 0.84, -1)
    power(22.17, 2.73, 113, 0.61, -0.24)
    for j in range(7):
        water(22.69 + j * 0.16, 0.46, 0.61 - 0.21 * j)
    ping(23.16, 1196, 0.29, -0.4, 1.17)
    ping(23.26, 1694, 0.21, -0.31, 1.2)
    # Black sword and white sword have different attacks and ring pitches.
    for j, k in enumerate(
        (
            24.08,
            24.34,
            24.61,
            24.87,
            25.31,
            25.67,
            26.03,
            26.43,
            27.13,
            27.46,
            27.79,
            28.15,
            28.53,
            28.88,
            29.27,
            34.07,
        )
    ):
        side = (-1) ** j
        whoosh(k - 0.18, 0.209, 0.76, 0.94 * side, 5300 if side > 0 else 3700)
        hit(k, 0.65 + 0.19 * (j > 7) + 0.31 * (j == 14), side * 0.27)
        ping(k, 1380 + 336 * side, 0.139, 0.33 * side, 0.46)
        ping(k + 0.016, 2471 + 171 * side, 0.076, 0.28 * side, 0.31)
    whoosh(24.86, 0.13, 0.9, 0.9, 5300)        # the last stroke through the core
    hit(24.968, 0.7, 0.2)
    ping(24.95, 1716, 0.16, 0.3, 0.6)
    hit(25.125, 1.09)                          # and the burst
    whoosh(25.61, 1.32, 0.49, 1)
    whoosh(29.27, 0.76, 0.84, 1)
    power(30.17, 1.9, 182, 0.43, -0.54)
    power(31.02, 1.26, 227, 0.51, 0.58)
    hit(31.61, 0.69, 0.47)
    hit(32.4, 0.89)
    ping(32.36, 1551, 0.14, -0.07, 1.36)
    power(32.47, 1.54, 96, 0.75, 0.36)
    whoosh(32.73, 1.38, 0.69, -1, 3100)
    whoosh(33.03, 0.86, 0.6, 0.94, 4600)
    hit(34.12, 1.32)
    ping(34.13, 1074, 0.18, 0.12, 1.33)
    power(34.22, 1.09, 91, 0.77, 0.04)
    for j in range(17):
        ping(34.31 + 0.049 * j, rng.uniform(860, 3600), 0.082, np.sin(3 * j) * 0.32, 0.31)
    hit(35.26, 1.88)
    water(35.33, 0.73, 0)
    whoosh(34.96, 1.59, 0.82, 0.91, 710)
    for t, hz, pan in [
        (37.02, 572, -0.42),
        (37.27, 781, 0.4),
        (37.71, 604, 0),
        (38.32, 830, -0.1),
        (38.74, 1440, -0.27),
        (38.81, 2131, 0.33),
        (39.18, 836, 0),
    ]:
        ping(t, hz, 0.138, pan, 0.64)
        hit(t, 0.28, pan)
    with wave.open(str(ROOT / "score.wav"), "rb") as f:
        assert (f.getnchannels(), f.getframerate(), f.getsampwidth(), f.getnframes()) == (2, SR, 2, N)
        score = np.frombuffer(f.readframes(N), "<i2").reshape(-1, 2) / 32768.0
    x = time(40)
    # Map the original 40 s score to the new stop and release markers.
    # Two short crossfades keep the cuts off the voice transients.
    original = score.copy()
    for lo, hi, shift in [(12.1, 14.79, -3.02), (14.79, 18.03, -1.35), (18.03, 35.51, -1.05)]:
        amt = np.clip((x - lo + 0.1) / 0.2, 0, 1) * np.clip((hi + 0.1 - x) / 0.2, 0, 1)
        score = score * (1 - amt[:, None]) + np.roll(original, round(-shift * SR), axis=0) * amt[:, None]
    duck = np.interp(
        x,
        [
            0,
            11,
            14.52,
            14.77,
            17.86,
            18.06,
            23.89,
            25,
            28.68,
            29.92,
            32.44,
            32.81,
            33.12,
            33.88,
            34.06,
            34.22,
            35.23,
            35.48,
            36.24,
            39.22,
            40,
        ],
        [
            0.95,
            1,
            0.93,
            0.06,
            0.13,
            1,
            0.96,
            1,
            1.14,
            0.79,
            0.37,
            0.23,
            1,
            0.94,
            0.01,
            1,
            1.2,
            0.32,
            0.93,
            0.91,
            0,
        ],
    )
    for delay, v in [(0.078, 0.113), (0.208, 0.061), (0.337, 0.042)]:
        n = int(delay * SR)
        bus[n:] += bus[:-n, ::-1] * v
    bus *= 0.106 / max(0.001, bus.std())
    score *= 0.141 / max(0.001, score.std())
    voice = np.zeros(N)
    if voices:
        with wave.open(str(ROOT / "shouts.wav"), "rb") as f:
            assert (f.getnchannels(), f.getframerate(), f.getsampwidth(), f.getnframes()) == (1, SR, 2, N)
            voice = np.frombuffer(f.readframes(N), "<i2") / 32768.0
    # Look ahead 80 ms. Recover gradually between phrases instead of each syllable.
    levels = np.sqrt(np.mean(voice.reshape(-1, 480) ** 2, axis=1))
    env = np.convolve(np.clip(levels * 12, 0, 1), np.hanning(27) / 13, mode="same")
    side = np.interp(x, np.arange(len(env)) * 0.01, env)[:, None]
    dialogue = np.repeat(voice[:, None], 2, axis=1)
    for delay, gain, channel in ((0.083, 0.102, 0), (0.127, 0.096, 1), (0.24, 0.055, 0), (0.29, 0.049, 1)):
        j = round(delay * SR)
        dialogue[j:, channel] += voice[:-j] * gain
    out = 0.53 * np.tanh(
        (bus * (1 - 0.49 * side) + score * duck[:, None] * (1 - 0.56 * side) + dialogue * 1.08) * 1.17
    )
    out *= np.clip((40 - x) * 3, 0, 1)[:, None] * np.clip(x * 54, 0, 1)[:, None]
    return (out * 32767).astype("<i2")


if __name__ == "__main__":
    with wave.open(str(ROOT / "mix.wav"), "wb") as out:
        out.setparams((2, 2, SR, N, "NONE", "NONE"))
        out.writeframes(mix().tobytes())
