"""numbers instead of ears: length, peaks, loudness, dialogue against everything else, the silences"""
import subprocess, re, numpy as np
from audio.sound import rd, STEM, HERE, SR, filt
from compose import LINES
x = {n: rd(STEM / f'{n}.wav') for n in ('dialogue', 'music', 'sfx', 'ambience')}; m = rd(HERE / 'mix.wav'); db = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-7)
print('samples', len(m), '=', len(m) / SR, 's; peak', round(np.abs(m).max(), 3), '; stems sum error', round(np.abs(sum(x.values()) - m).max(), 4), '; clipped samples', int((np.abs(m) > .999).sum()))
print(re.findall(r'I:\s+\S+ LUFS|Peak:\s+\S+ dBFS|LRA:\s+\S+ LU', subprocess.run(['ffmpeg', '-hide_banner', '-i', str(HERE / 'mix.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-3:])
b = {n: filt(v, 300, 4000) for n, v in x.items()}
for a, z, _, s, _ in LINES: i = slice(int(a * SR), int(z * SR)); print(f'{a:6.2f} speech over the rest, 300-4000 Hz: {db(b["dialogue"][i]) - db(b["music"][i] + b["sfx"][i] + b["ambience"][i]):5.1f} dB', s)
print('silence 11.42-11.68:', round(db(m[int(11.42 * SR):int(11.68 * SR)]), 1), 'dB; 24.77-24.81:', round(db(m[int(24.77 * SR):int(24.81 * SR)]), 1), 'dB; last 15 ms', round(db(m[-720:]), 1))
print('level per second', [int(db(m[i * SR:(i + 1) * SR])) for i in range(40)])
