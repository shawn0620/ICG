"""Slime Duel. Use --audio-only to mix the existing score and effects, then run to mux."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from foley import BREAK_FRAME, CUT_FRAME, film_time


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
        (1.02,.12,.24,1.8), (1.42,.13,.26,1.8),
        (2.32,.09,.24,2.1), (2.57,.15,.44,2.8), (3.33,.13,.33,2.4),
        (3.84,.14,.32,2.5), (4.31,.102,.19,1.5), (4.88,.154,.414,3.1),
        (7.02,.104,.323,3.5), (7.54,.14,.39,1.9), (8.07,.12,.47,2.2),
        (10.47,.14,.48,2.6), (12.18,.21,.42,3.2), (13.15,.19,.39,1.7),
        (15.56,.08,.25,3.6), (16.18,.12,.24,3.2), (17.32,.21,.44,3.2),
        (18.346,.17,.31,4.1), (18.98,.09,.27,2.1), (19.53,.11,.35,2.1),
        (20.23,.12,.13,3.4), (20.516,.13,.41,2.4), (1264/60,.19,.22,3.3),
        (21.32,.103,.285,1.9), (22.15,.38,.42,3.4),
        (23.26,.18,.67,2.9), (24.39,.19,.43,3.2), (25.807,.161,.351,2.4),
        (26.194,.129,.38,2.4), (26.77,.17,.49,3.1), (27.77,.21,.51,3.1),
        (28.62,.19,.34,2.4), (29.3,.17,.34,1.7),
    ):
        # The dragon, aerial recovery and close-up use presentation seconds.
        # Other cues follow the animation. The score itself is never retimed.
        if 2 <= t < 5.6 or 7.5 <= t < 9 or 21 <= t < 23.3:
            a,b=t-lead,t+release
        else:
            a,b=film_time(t-lead),film_time(t+release)
            t=film_time(t)
        lead,release=t-a,b-t
        i, j = round(a*RATE), round(b*RATE)
        x = np.arange(i, j)/RATE - t
        w = np.where(x < 0, x/lead, x/release)
        dip[i:j] = np.maximum(dip[i:j], depth*.5*(1+np.cos(np.pi*w)))
    return dip[:, None]


def balance(score, foley):
    # No changes to the score's timeline. Make room for the bubbling charge,
    # drifting leaf and ripples, two impact pauses and final jelly chirps.
    # These fader moves are in final film seconds, including the loud score
    # underneath the new leaf-touch time and a short gap at the cannon muzzle.
    bed = curve([(0,1.6), (1.68,1.9), (2.38,-1.8), (3.87,-1.1), (4.54,1.1),
                 (6.21,-1.9), (6.93,.7), (7.61,.2), (8.15,-1.2),
                 (9.13,-.7), (10.33,-2.8), (11.47,-3.6), (11.93,-2.1),
                 (13.67,.4), (13.94,-5.1), (14.27,-6.4), (14.58,-10.8),
                 (15.13,-17.8), (15.72,-25), (16.17,-29), (16.54,-31),
                 (16.84,-32), (17.027,-23), (17.28,-9.5), (17.63,-5.1),
                 (17.805,-7.5), (17.83,-34), (17.929,-34), (18.068,-2.7),
                 (18.5,4.7), (18.957,5.5), (19.185,-6), (19.274,-12),
                 (19.46,-12), (19.513,-15), (19.625,4.5), (20.48,1.6),
                 (21.05,.8), (21.625,2.1), (21.94,-1.2), (22.47,-1.2),
                 (22.882,3.), (23.26,-1.2),
                 (24.16,-2.3), (24.301,-11), (24.368,-11), (24.59,-2.7),
                 (25.4,-3.5), (26.63,-5.8), (27.46,-10.1), (28.17,-9.8),
                 (28.71,-1.6), (29.5,-1.), (30,-70)])
    detail = curve([(film_time(t),level) for t,level in [
                    (0,.9), (1.65,.8), (3.2,1.1), (4.59,1.6), (5.48,.1),
                    (6.22,0), (7.17,-.4), (8.56,.2), (8.95,-.6), (9.7,.65),
                    (10.42,.95), (12.08,-.1), (14,-.3), (15.44,-.9),
                    (15.65,1.), (16.18,.6), (17.32,1.1), (18.346,1.8),
                    (18.97,.14), (19.08,.12), (19.407,-.45), (19.53,.94),
                    (19.61,.31), (19.758,-.46), (20.17,.5), (20.516,-.48),
                    (21.5,1.), (22.84,0.), (23.91,.1), (24.38,-.6),
                    (25.34,-.48), (25.804,1.5), (27,2.), (28.34,1.85),
                    (28.91,.74), (29.44,1.), (30,0)]])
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


def launch_metrics(mixed):
    """Matched short-window RMS and a mono midrange check for small speakers."""
    result = {}
    for name,start,end in (
        ('compression',17.74,17.81), ('pre_launch',17.85,17.92),
        ('launch',17.93,18.), ('recoil',18.139,18.5),
        ('flyby',18.5,CUT_FRAME/60),
        ('continuous_cut',CUT_FRAME/60,BREAK_FRAME/60),
        ('breakup',BREAK_FRAME/60,BREAK_FRAME/60+.16)):
        y = mixed[round(start*RATE):round(end*RATE)]
        mono = y.mean(axis=1)
        frequencies = np.fft.rfftfreq(len(y),1/RATE)
        spectrum = np.fft.rfft(mono)
        spectrum[(frequencies<350)|(frequencies>3800)] = 0
        band = np.fft.irfft(spectrum,n=len(y))
        result[name] = dict(start_s=start,end_s=end,rms_dbfs=rms(y),
                            mono_350_3800hz_rms_dbfs=rms(band),
                            peak_dbfs=float(db(np.max(np.abs(y)))),
                            peak_at_s=round(start+int(np.abs(y).max(axis=1).argmax())/RATE,6))
    result['change_db'] = {k:round(result['launch'][k]-result['pre_launch'][k],3)
                           for k in ('rms_dbfs','mono_350_3800hz_rms_dbfs','peak_dbfs')}
    return result


def fracture_metrics(mixed):
    """Check the continuous flow between the short entry and release fades."""
    frames = mixed.reshape(-1,RATE//60,2)[CUT_FRAME:BREAK_FRAME]
    body = np.array([rms(frame) for frame in frames[2:-7]])
    return dict(first_frame=CUT_FRAME, break_frame=BREAK_FRAME,
                duration_s=len(frames)/60, rms_dbfs=rms(frames),
                interior_frame_range_dbfs=[float(body.min()),float(body.max())],
                largest_interior_step_db=round(float(np.max(abs(np.diff(body)))),3),
                release_rms_dbfs=rms(frames[-3:]))


def create_mix():
    score = read(ROOT/'score.wav')
    effects = read(ROOT/'foley.wav')
    music, fx = balance(score, effects)
    stems = dict(score_source=score, effects_source=effects, score_after_eq=music, effects_balanced=fx)
    combined = music+fx
    # Retain the previous master gain, with headroom for AAC.
    master_db = min(.823, -2.15-float(db(peak4(combined))))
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
    markers = [0,1.02,1.42,1.63,2.32,2.57,3.2,3.33,3.68,3.84,4.31,4.88,5.596,5.95,6.22,6.38,
               6.699,7.54,7.93,8.07,8.55,8.78,9.329,10.52,10.85,11.458,11.669,12.317,13.96,14.,
               14.5,14.58,15.154,15.72,16.746,17.38,17.93,18.01,18.5,
               CUT_FRAME/60,BREAK_FRAME/60,20.16,1213/60,1264/60,21.32,21.94,22.47,1349/60,
               23.26,23.54,23.86,24.16,24.317,24.39,
               25.4,25.807,26.194,26.66,26.77,27.7,28.62,29.3,30]
    stats = dict(sample_rate=RATE, channels=2, frames=N, duration_s=N/RATE, bits=16,
                 waterblade=launch_metrics(mixed),
                 fracture=fracture_metrics(mixed),
                 levels={k:levels(v) for k,v in stems.items()},
                 gain_db=round(master_db, 3), master_4x_peak_dbfs=peak,
                 clipped_samples=int(np.count_nonzero(abs(mixed)>=32767/32768)),
                 sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()
                         for n in ('foley.wav','score.wav','mix.wav')},
                 cue_rms_dbfs=[
                     dict(start_s=t, end_s=u, nearest_frame=round(t*60),
                          sample=round(t*RATE),
                          peak_dbfs=float(db(np.max(abs(mixed[round(t*RATE):round(u*RATE)])))),
                          **{k:rms(x[round(t*RATE):round(u*RATE)])
                                                for k,x in stems.items()})
                     for t,u in zip(markers, markers[1:])])
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa/mix.json').write_text(json.dumps(stats, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(stats['levels'], indent=2))
    print('Launch / pre-launch level change (dB):', stats['waterblade']['change_db'])
    print('Water blade and stone:',stats['fracture'])
    print(f'{N/RATE:.3f}s, {RATE} Hz stereo PCM16. 4x peak {peak:.3f} dBFS.')


def mux():
    import imageio_ffmpeg
    if not OUT.exists():
        create_mix()
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                    '-y', '-i', str(ROOT/'visual.mp4'), '-i', str(OUT),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '256k', '-ar', str(RATE), '-ac', '2', '-movflags', '+faststart',
                    str(ROOT/'SlimeDuel.mp4')], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio-only', action='store_true')
    if parser.parse_args().audio_only:
        create_mix()
    else:
        mux()
