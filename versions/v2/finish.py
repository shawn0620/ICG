"""Mix the local score and effects with --audio-only. Without flags, mux the film."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np


ROOT = Path(__file__).resolve().parent
RATE = 48000
N = 30 * RATE
OUT = ROOT / 'mix.wav'


def read(path):
    with wave.open(str(path), 'rb') as wav:
        if wav.getparams()[:4] != (2, 2, RATE, N):
            raise ValueError(f'{path.name} requires 30 s, 48 kHz, stereo PCM16')
        return np.frombuffer(wav.readframes(N), '<i2').reshape(N, 2) / 32768.


def gain(db):
    return np.power(10., db / 20.)


def curve(points):
    """Smooth dB automation with zero slope at each marker."""
    values = np.zeros(N)
    for (t, a), (u, b) in zip(points, points[1:]):
        i, j = round(t*RATE), round(u*RATE)
        x = np.arange(j-i) / (j-i)
        values[i:j] = a + (b-a) * x*x*(3-2*x)
    return gain(values[:, None])


def accents():
    # Time, lead-in, release and depth. Use the deepest dip where cues overlap.
    dip = np.zeros(N)
    for t, lead, release, depth in (
        (.73,.09,.25,1.5), (3.21,.23,.43,2.4), (3.93,.31,.24,1.8),
        (5.56,.14,.43,2.7), (6.34,.18,.38,1.6), (7.47,.15,.25,3.2),
        (7.75,.11,.29,2.), (9.91,.22,.22,2.7), (10.17,.1,.34,2.7),
        (11.38,.19,.37,2.8), (12.38,.17,.48,2.9), (15.3,.14,.27,2.4),
        (16.1,.18,.34,2.4), (16.85,.08,.18,2.7), (17.23,.09,.16,2.7),
        (17.45,.08,.14,2.7), (18.15,.10,.33,2.), (20.5,.29,.53,5.),
        (21.46,.21,.29,2.), (27.58,.16,.55,2.4), (28.31,.18,.49,2.2),
    ):
        i, j = round((t-lead)*RATE), round((t+release)*RATE)
        x = np.arange(i, j)/RATE - t
        w = np.where(x < 0, x/lead, x/release)
        dip[i:j] = np.maximum(dip[i:j], depth*.5*(1+np.cos(np.pi*w)))
    return dip[:, None]


def balance(score, foley):
    # Retain the recorded timing, including the quiet passage after the impact.
    # Leave a short pocket of stillness between the first hit and the shatter.
    bed = curve([(0,-1.5), (1.96,1.1), (3,-2.1), (5.1,-.9), (7.3,-.3),
                 (9.3,-1.3), (10.81,-4.2), (12.6,-4.3), (13.49,-1.1),
                 (14.93,.1), (15.43,-.9), (16.55,-3.9), (17.53,-2.7),
                 (17.59,-6), (17.64,-23), (17.70,-23), (17.765,-4.8),
                 (18.12,1.), (19.18,3.4), (20.78,2.), (22.64,3.),
                 (23.15,-1.8), (24.9,-4.5), (26.7,-6.1), (27.36,-10.9),
                 (28.16,-9.4), (28.54,-3.), (29.5,-1.), (30,-70)])
    detail = curve([(0,1.6), (2.8,1.6), (3.5,0), (7.41,.8), (8.1,0),
                    (11.35,.75), (12.96,1.2), (13.8,-.3), (15.28,0),
                    (15.58,-1.4), (16.37,-.3), (17.56,0), (17.92,-.5),
                    (18.58,-.8), (19.03,1.), (20.5,1.5), (21.3,.2),
                    (23.82,2.), (24.13,4.6), (26.8,4.7), (27.53,2.3),
                    (28.21,2.), (29.4,1.), (30,0)])
    # Wide, complementary zero-phase bands. The central band makes room for
    # animal calls and crackling ice without pumping the entire music track.
    f = np.fft.rfftfreq(N, 1/RATE)
    bass = 1/(1+(f/235)**4)
    air = 1-1/(1+(f/3960)**4)
    middle = 1-bass-air
    duck = accents()
    track = np.zeros_like(score)
    for mask, fixed, weight in ((bass,-.45,.4), (middle,-1.05,1.), (air,-.4,.7)):
        eq = mask * (1-1/(1+(f/31)**6))
        for c in range(2):
            track[:,c] += np.fft.irfft(np.fft.rfft(score[:,c])*eq, n=N) * gain(
                fixed-weight*duck[:,0])
    bed *= curve([(0,-72), (.05,0), (29.89,0), (30,-72)])
    return track*bed, foley*detail


def db(value):
    return np.round(20*np.log10(np.maximum(value, 1.e-9)), 3)


def rms(x):
    return float(db(np.sqrt(np.mean(x*x))))


def levels(x):
    return dict(rms_dbfs=rms(x), peak_lr_dbfs=db(np.max(np.abs(x), axis=0)).tolist())


def peak4(x):
    """Four-phase, windowed-sinc intersample peak estimate."""
    peak = np.max(np.abs(x))
    k = np.arange(-20, 21)
    for shift in (.25,.5,.75):
        h = np.sinc(k-shift)*np.blackman(len(k))
        for y in x.T:
            peak = max(peak, np.max(np.abs(np.convolve(y, h/h.sum(), 'same'))))
    return float(peak)


def create_mix():
    score = read(ROOT/'score.wav')
    effects = read(ROOT/'foley.wav')
    music, fx = balance(score, effects)
    stems = dict(score_source=score, effects_source=effects, score_after_eq=music, effects_balanced=fx)
    combined = music+fx
    # One stereo gain for all samples. Keep extra room for the subsequent AAC encode.
    master_db = min(-20.5-rms(combined), -2.15-float(db(peak4(combined))))
    output = combined*gain(master_db)
    output[[0,-1]] = 0
    if not np.isfinite(output).all() or np.max(np.abs(output)) >= .8:
        raise ValueError('Invalid master level')
    with wave.open(str(OUT), 'wb') as out:
        out.setparams((2, 2, RATE, N, 'NONE', 'not compressed'))
        out.writeframes(np.rint(output*32767).astype('<i2').tobytes())
    mixed = read(OUT)
    stems['master'] = mixed
    peak = float(db(peak4(mixed)))
    assert peak < -2 and np.max(np.abs(mixed-output)) < 5e-5
    markers = [0,3,5.5,7.47,8.23,9.48,10.17,11.38,12.38,13.37,15.3,16.1,
               17.59,17.65,17.70,17.72,18.15,19.2,20.5,21.4,24,27,28.9,30]
    stats = dict(sample_rate=RATE, channels=2, frames=N, duration_s=N/RATE, bits=16,
                 levels={k:levels(v) for k,v in stems.items()},
                 gain_db=round(master_db, 3), master_4x_peak_dbfs=peak,
                 clipped_samples=int(np.count_nonzero(abs(mixed)>=32767/32768)),
                 sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()
                         for n in ('foley.wav','score.wav','mix.wav')},
                 cue_rms_dbfs=[
                     dict(start_s=t, end_s=u, **{k:rms(x[round(t*RATE):round(u*RATE)])
                                                for k,x in stems.items()})
                     for t,u in zip(markers, markers[1:])])
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa/mix.json').write_text(json.dumps(stats, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(stats['levels'], indent=2))
    print(f'{N/RATE:.3f}s, {RATE} Hz stereo PCM16. 4x peak {peak:.3f} dBFS.')


def mux():
    import imageio_ffmpeg
    if not OUT.exists():
        create_mix()
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                    '-y', '-i', str(ROOT/'visual.mp4'), '-i', str(OUT),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '256k', '-ar', str(RATE), '-ac', '2', '-movflags', '+faststart',
                    str(ROOT/'Starfruit-v2.mp4')], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio-only', action='store_true')
    if parser.parse_args().audio_only:
        create_mix()
    else:
        mux()
