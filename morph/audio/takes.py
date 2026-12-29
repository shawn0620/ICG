"""The creatures, spoken by a person: cuts the lines out of one recording and plays them faster, like tape, which makes a grown-up voice small.
python audio/takes.py audio/my_voice/recording1.wav   -> audio/takes/*.wav (48 kHz, ready for sound.py)"""
import os, subprocess, sys, wave
import numpy as np
SR = 48000
# line: pieces of the recording in seconds, speed. b2 keeps only the shout; b3 and c1 lose a bit of a held vowel or of a pause
TAKES = dict(b1=([(1.19, 2.88)], 1.52), b2=([(5.16, 6.29)], 1.42), b3=([(11.05, 11.80), (12.22, 12.74)], 1.62),
             p1=([(7.50, 7.98)], 1.55), p2=([(8.42, 10.05)], 1.66), p3=([(13.66, 15.61)], 1.66), c1=([(16.90, 17.12), (17.28, 17.93), (18.05, 19.36)], 1.56))

UP = dict(b=1.15, p=1.22, c=1.13)                                                        # a little higher still, at the same length (blue, pink, Cupid)


def join(a, b, look=.012, fade=.030):
    """b follows a; the seam is moved until both waves are in step, so a held vowel stays one vowel"""
    n, L = int(fade * SR), int(look * SR); t = a[-n:]; c = [float((t * b[i:i + n]).sum() / (np.sqrt((b[i:i + n] ** 2).sum()) + 1e-6)) for i in range(L)]; b = b[int(np.argmax(c)):]
    w = .5 - .5 * np.cos(np.pi * np.arange(n) / n); return np.concatenate([a[:-n], t * (1 - w) + b[:n] * w, b[n:]])


if __name__ == '__main__':
    os.makedirs('audio/takes', exist_ok=True)
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-af', 'highpass=f=75,afftdn=nr=10:nf=-50', '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.
    for k, (P, f) in TAKES.items():
        x = y[int(P[0][0] * SR):int(P[0][1] * SR)]
        for a, b in P[1:]: x = join(x, y[int(a * SR):int(b * SR)])
        q = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={1 / UP[k[0]]:.4f},asetrate={round(SR * f * UP[k[0]])},aresample={SR}', '-f', 'f64le', '-'], input=(x * 1.).astype('f8').tobytes(), capture_output=True, check=True).stdout; x = np.frombuffer(q, 'f8'); x = x / np.abs(x).max() * .8
        with wave.open(f'audio/takes/{k}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
        print(k, round(len(x) / SR, 2), 's')
