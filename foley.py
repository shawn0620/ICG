"""Starfruit — 30 s of original dry stereo effects. Run with Python and NumPy."""
from pathlib import Path
import wave

import numpy as np


SR = 48000
FRAMES = 30 * SR
TAU = 2 * np.pi
TARGET = 10 ** (-5 / 20)


def clock(duration):
    return np.arange(round(duration * SR)) / SR


def ramp(x):
    x = np.clip(x, 0., 1.)
    return x * x * (3 - 2 * x)


def envelope(t, peak=.3, curve=1.):
    u = t / t[-1]
    return np.sin(np.pi / 2 * np.minimum(u / peak, (1 - u) / (1 - peak))) ** curve


def phase(hz):
    return np.cumsum(hz) * (TAU / SR)


def synthesize():
    rng = np.random.default_rng(43219)
    rand = rng.uniform
    mix = np.zeros((FRAMES, 2))

    def place(start, signal, pan):
        # Equal power across the screen. A pair of positions is a moving source.
        i = round(SR * start)
        if isinstance(pan, tuple):
            pan = np.linspace(*pan, len(signal))
        angle = (pan + 1) * np.pi / 4
        mix[i:i + len(signal), 0] += signal * np.cos(angle)
        mix[i:i + len(signal), 1] += signal * np.sin(angle)

    def air(t, center, width=.51):
        # Shaped random spectrum in logarithmic bandwidths. No unfiltered noise.
        f = np.fft.rfftfreq(len(t), 1 / SR)
        f[0] = 1
        power = np.exp(-.5 * (np.log(f / center) / width) ** 2)
        power *= ramp(f / 60) * ramp((9600 - f) / 5200)
        power[0] = 0
        x = np.fft.irfft(power * np.exp(1j * rand(0, TAU, len(f))), n=len(t))
        return x / (x.std() + 1e-9)

    def gust(at, d, level, pan, freq=300, peak=.5, end=None, flutter=0):
        t = clock(d)
        y = air(t, freq)
        if end:
            u = ramp(t / d)
            y = (1 - u) * y + u * air(t, end)
        if flutter:
            y *= .72 + .28 * np.sin(TAU * flutter * t + .7 * np.sin(t * 21))
        place(at, level * envelope(t, peak, 1.65) * y, pan)

    def pop(at, d, a, b, level, pan, grit=.08):
        # Short resonating membrane or an air bubble, depending on sweep direction.
        t = clock(d)
        q = np.exp(-6 * t / d)
        y = np.sin(phase(b + (a - b) * q)) + grit * air(t, max(a, b) * 1.36)
        place(at, level * y * q * ramp(t / .002) * ramp((d - t) / .009), pan)

    def glint(at, level, pan, d=.35, f=None):
        # A brittle particle with irregular, inharmonic, short-lived resonances.
        t = clock(d)
        f = f or rand(1640, 3350)
        u = t / d
        y = np.sin(TAU * f * t * (1 + .009 * u))
        y += .44 * np.sin(TAU * f * 1.483 * t) * np.exp(-5 * u)
        y += .24 * air(t, 3940, .18) * np.exp(-13 * u)
        place(at, level * y * ramp(t / .004) * np.exp(-5 * u) * ramp((1-u)*6), pan)

    def dust(at, d, count, level, left=-.8, right=.8):
        for _ in range(count):
            glint(at + rand(0, d), level * rand(.3, 1), rand(left, right), rand(.11, .48))

    def call(at, d, level, pan, dragon, contour):
        # Voiced squeaks. The dragon has a soft throaty flutter and the ferret
        # has a higher, rounder whistle with a little air escaping at the end.
        t = clock(d)
        u = t / d
        f = np.interp(u, np.linspace(0, 1, len(contour)), contour)
        f *= 1 + .027 * np.sin(TAU * 13 * t) + .008 * air(t, 55)
        p = phase(f)
        rough = np.sin(TAU * 36 * t + np.sin(t * 43))
        y = np.sin(p) + (.39 if dragon else .12) * np.sin(2*p + .65)
        if dragon:
            y = (y + .18 * np.sin(3*p)) * (.85 + .15 * rough) + .19 * np.sin(.5*p)
        y += (.11 if dragon else .06) * air(t, 1120)
        place(at, level * y * envelope(t, .31, 1.5), pan)
        gust(at + .49*d, .65*d, level*.16, pan, 860, .36, 410)

    def flap(at, pan, strength=1):
        gust(at, .225, .116*strength, pan, 145, .37, 310)
        gust(at + .045, .165, .046*strength, pan, 810, .2, 460)
        gust(at + .183, .116, .045*strength, pan, 475, .47, 220)
        pop(at + .06, .136, 126, 68, .117*strength, pan)

    def splash(at, pan, strength=1):
        pop(at, .155, 256, 113, strength*.185, pan)
        gust(at, .23, strength*.091, pan, 665, .09, 1650)
        gust(at + .034, .34, strength*.052, pan, 2550, .22, 1130)
        for _ in range(16):
            f = rand(480, 1850)
            pop(at + rand(.016, .285), rand(.026, .096), f, f*1.7,
                strength*rand(.018, .057), pan + rand(-.13, .13))

    # Dusk. Staggered swells keep the trees and distant water alive in pauses.
    for side in (-1, 1):
        for i in range(9):
            start = i * 3 + rand(0, .3)
            gust(start, 5.65, .014, side*.89, rand(172, 273), rand(.27, .7), 430)
            gust(start, 5.35, .006, side*.67, rand(730, 1220), .63, 620, 2.2)
    for at in (.48, 2.18, 5.19, 7.36, 10.22, 13.21, 19.87, 24.16, 27.12, 29.23):
        p = rand(.46, .89) * rng.choice([-1, 1])
        t = clock(.32)
        purr = np.sin(phase(rand(2930, 3590) + 68*np.sin(37*t)))
        place(at, .013*purr*envelope(t)*(.5 + .5*np.sin(153*t))**2, p)
    gust(.03, 2.78, .041, (-.42, .12), 315, .45, 897)
    for at, p in ((.73, -.14), (1.61, .18), (2.67, -.07)):
        glint(at, .088, p, .67)
        dust(at, .28, 6, .033, p-.12, p+.12)

    # Dragon smells the fruit, unfolds its wings and inches closer.
    gust(2.91, .58, .072, (-.82, -.4), 550, .52, 212)
    call(3.14, .41, .287, -.43, True, [292, 421, 628, 574, 519])
    for at in (3.71, 3.993):
        gust(at, .176, .086, -.32, 640, .77, 1440)
        pop(at+.123, .073, 309, 149, .081, -.32)
    flap(4.24, -.45, .84)
    flap(4.638, -.34, .76)
    call(4.85, .49, .19, (-.34, -.16), True, [313, 351, 375, 482, 427])
    gust(4.98, .36, .05, (-.35, -.11), 1270, .54, 650)

    # The ferret peeks over the stump, blinks twice and steals the fruit.
    gust(5.44, .33, .105, .43, 212, .42, 960)
    pop(5.558, .277, 228, 725, .287, .41)
    call(5.68, .37, .246, .39, False, [754, 1356, 1205, 907, 849])
    for at in (6.27, 6.54):
        pop(at, .068, 1315, 516, .117, .36)
        gust(at-.017, .09, .037, .36, 1062)
    call(6.874, .232, .151, .31, False, [962, 895, 1310, 1573])
    gust(7.21, .48, .055, (.35, .18), 420, .62, 940)
    gust(7.32, .329, .149, (.48, -.12), 895, .39, 220)
    pop(7.47, .176, 328, 96, .321, .02)
    glint(7.47, .207, (.01, -.15), .33, 2267)
    gust(7.664, .473, .165, (-.07, -.83), 246, .212, 834)
    pop(7.75, .164, 305, 863, .193, -.18)
    call(7.79, .294, .274, -.32, True, [383, 716, 794, 531])

    # The fourth landing is the dragon hitting the water after a failed dive.
    for at, strength in ((8.23,.97),(8.89,.87),(9.36,.79),(10.17,1.58),
                         (10.76,.96),(11.38,1.12),(12.38,.83)):
        p = -.77 + .308*(at-8)
        splash(at, p, strength)
        gust(at+.057, .34, .063, (p, p+.14), 625, .38, 273)
    for at in (8.27, 8.96, 9.34, 10.53, 10.96, 11.43, 12.106, 12.841):
        flap(at, -.87 + .296*(at-8), rand(.84, 1.28))
    gust(9.43, .695, .18, (-.72, .26), 716, .55, 132)
    gust(9.817, .243, .095, (.06, -.26), 1622, .31, 354)
    call(9.884, .214, .24, (-.16, .08), False, [977, 1496, 1069, 773])
    pop(10.17, .415, 173, 62, .39, -.08)
    gust(10.19, .528, .127, (-.16, .41), 369, .2, 1673)
    call(11.11, .46, .221, (-.13, .06), True, [473, 366, 353, 488, 325])
    # Magical upward spring, airy apex and a descending whistle into the skid.
    pop(11.38, .328, 178, 659, .298, .21)
    gust(11.354, .634, .136, (-.13, .39), 238, .29, 1243)
    dust(11.396, .551, 16, .083, .13, .55)
    gust(11.906, .598, .155, (.13, .63), 1248, .746, 196)
    glint(12.38, .166, .58, .354, 1512)
    gust(12.38, .983, .111, (.63, .28), 2114, .21, 529, 21)
    t = clock(.978)
    rasp = air(t, 1280, .11) + .63*air(t, 636, .12)
    friction = .59 + .41*np.sin(phase(64 - 51*t))
    place(12.38, .08*rasp*friction*envelope(t,.68), (.64, .29))
    for at in (12.405, 12.466, 12.584, 12.768, 13.009, 13.263):
        gust(at, .066, .072, .53-.28*(at-12.38), 2367, .12, 755)
    pop(13.303, .148, 278, 105, .152, .28)

    # Inhale with a catch in the throat. Fire occupies the left, ice the right.
    flap(13.18, -.5, .92)
    gust(13.31, 1.836, .129, -.4, 229, .82, 1380, 8.3)
    gust(13.46, 1.659, .142, -.37, 86, .79, 191)
    call(13.83, 1.242, .243, -.43, True, [184, 215, 262, 273, 372, 401])
    pop(15.296, .55, 243, 49, .52, -.47)
    gust(15.283, 2.289, .264, (-.57, .08), 122, .135, 224, 5.9)
    gust(15.305, 2.184, .113, (-.38, .26), 863, .168, 346, 12.4)
    gust(15.4, 2.175, .148, -.22, 227, .72, 96)
    for _ in range(72):
        gust(rand(15.39, 17.413), rand(.009, .066), rand(.013, .055),
             rand(-.54, .15), rand(900, 3050), .19)
    call(16.072, .241, .209, .58, False, [968, 1320, 1128, 804])
    for i, at in enumerate((16.10, 16.332, 16.587, 16.821, 17.076, 17.313)):
        p = .68 - .094*i
        gust(at, .353, .107, p, 532, .39, 2461)
        pop(at+.058, .22, 336, 133, .26, p)
        glint(at+.066, .156, p, .47, rand(1210, 2440))
        dust(at+.06, .165, 8, .058, p-.131, p+.134)

    # Hairline cracks accelerate. Contact stops dead before the explosive release.
    for at,p in ((16.85,.54),(17.23,.32),(17.45,.11)):
        gust(at, .078, .168, p, 1095, .06, 2887)
        pop(at, .121, 526, 148, .257, p)
        glint(at+.011, .109, p, .143, 2569)
    pop(17.59, .14, 207, 68, .651, 0)
    gust(17.59, .069, .111, .02, 1040, .08)
    mix[round(17.594*SR):round(17.72*SR)] *= (1-.97*ramp(clock(.126)/.052))[:, None]
    mix[round(17.72*SR):round(17.86*SR)] *= (.03+.97*ramp(clock(.14)/.14))[:, None]
    pop(17.72, .835, 178, 47, .978, 0)
    pop(17.731, .327, 391, 109, .495, -.04)
    gust(17.72, .32, .228, .033, 1612, .054, 630)
    for side in (-1, 1):
        gust(17.73, .632, .218, (0., side*.91), 212, .126, 74)
        gust(17.766, .488, .098, (0., side*.88), 1280, .12, 415)
    dust(17.743, .343, 32, .079)
    # A second, lower crest washes outward across the lake.
    pop(18.15, .493, 142, 47, .457, 0.)
    for side in (-1, 1):
        splash(18.15, .28*side, 1.014)
        gust(18.15, .947, .145, (0., side*.96), 244, .12, 1183)
        gust(18.224, .898, .068, (.26*side, side*.91), 813, .28, 2223)
    dust(18.167, 1.829, 52, .069)
    gust(18.176, 1.69, .055, (.54, -.63), 2450, .28, 887, 13.7)
    gust(18.196, .895, .064, (-.16, .15), 487, .31, 1456)
    t = clock(1.268)
    place(19.224, .086*envelope(t,.66)*np.sin(phase(1176-961*(t/1.268)**1.66)), (.18, -.11))
    gust(19.667, .831, .061, (.16, -.09), 1243, .858, 282)

    # One big hollow plop. Let the ripples hang in the air before the flower opens.
    splash(20.5, -.085, .92)
    pop(20.502, .348, 134, 444, .45, -.07)
    pop(20.533, .213, 413, 887, .243, -.05)
    pop(20.777, .162, 509, 948, .144, .07)
    pop(21.128, .129, 702, 1168, .078, -.16)
    gust(21.379, 2.77, .135, (.05, -.06), 84, .43, 222)
    for i, at in enumerate((21.417, 21.83, 22.169, 22.537, 22.817, 23.079, 23.39)):
        p = (-1 if i%2 else 1)*(.1+.093*i)
        splash(at, p, .772-.045*i)
        gust(at, .902, .087, (.023, p), 213, .41, 1175)
        gust(at+.153, .564, .035, p, 1243, .378, 2423, 19)
        glint(at+.389, .071, p, .59)
    dust(22.748, 1.538, 35, .041)

    # Starlings of light peel off in opposing directions, then a close nuzzle.
    for at, p in ((23.984,-.77), (24.451,.88), (24.927,-.46), (25.326,.53),
                  (25.624,-.95), (26.039,.88), (26.35,-.63)):
        gust(at, .606, .066, (0., p), 547, .317, 1373, 22)
        glint(at+.116, .077, (0., p), .462)
        dust(at+.181, .216, 6, .034, min(0., p), max(0., p))
    gust(26.945, .654, .064, (-.53, -.11), 637, .52, 302)
    gust(27.129, .61, .053, (.45, .08), 722, .61, 296)
    pop(27.482, .158, 261, 98, .131, .01)
    call(27.567, .459, .213, -.158, True, [245, 315, 413, 363, 234])
    for at in (28.076, 28.187):
        pop(at, .061, 1093, 462, .086, .173)
    call(28.251, .238, .188, .146, False, [754, 1192, 1135, 904])
    call(28.564, .338, .163, .13, False, [968, 1021, 851, 638])
    gust(28.768, .562, .054, (.217, -.083), 1025, .44, 404, 9)
    # Alternating breathy chuckles, with the dragon settling into a contented purr.
    for at, f, level in ((28.911, 442, .185), (29.095, 399, .164), (29.296, 351, .139)):
        call(at, .163, level, -.105, True, [f*.8, f*1.21, f, f*.64])
    call(29.014, .177, .092, .14, False, [846, 1064, 881, 697])
    call(29.316, .465, .113, -.105, True, [297, 308, 269, 229, 191])
    glint(29.244, .053, .198, .608)

    # Smooth crest control, shared by both channels to preserve the stereo image.
    mix[:SR//4] *= ramp(clock(.25)/.25)[:, None]
    mix[-SR//2:] *= ramp(clock(.5)[::-1]/.5)[:, None]
    mix = np.tanh(1.46*mix)
    return mix * (TARGET / np.max(np.abs(mix)))


def main():
    audio = synthesize()
    assert audio.shape == (FRAMES, 2) and np.isfinite(audio).all()
    pcm = np.rint(audio * 32767).astype('<i2')
    path = Path(__file__).with_suffix('.wav')
    with wave.open(str(path), 'wb') as out:
        out.setparams((2, 2, SR, FRAMES, 'NONE', 'not compressed'))
        out.writeframes(pcm.tobytes())
    with wave.open(str(path), 'rb') as src:
        assert src.getparams()[:4] == (2, 2, SR, FRAMES)
        samples = np.frombuffer(src.readframes(FRAMES), '<i2').reshape(-1, 2)
    assert np.array_equal(samples, pcm)
    assert not np.array_equal(samples[:, 0], samples[:, 1])
    assert not samples[[0,-1]].any()
    print(f'{path.name}: {len(samples)/SR:.3f}s, {SR} Hz, stereo PCM16')
    for label, y in zip('LR', samples.T / 32768.):
        peak, rms = 20*np.log10([np.max(np.abs(y)), np.sqrt(np.mean(y*y))])
        assert -7 < peak < -4.95 and -36 < rms < -15
        print(f'{label} peak {peak:.3f} dBFS, RMS {rms:.3f} dBFS')


if __name__ == '__main__':
    main()
