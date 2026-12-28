"""Full film: renders eight parts, four at a time, on the GPU, synthesises the sound, joins and checks the result.
  python -B render.py                          1920x1080, 60 fps, 12 sub-frames  -> out/nightfall.mp4
  python -B render.py --width 1280 --samples 6 --name preview                    -> out/preview.mp4"""
import argparse, json, re, subprocess, sys, time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
CUTS = tuple(range(0, 41, 5)); AT_ONCE = 4            # eight parts, four at a time, so a slow stretch does not leave the others idle

p = argparse.ArgumentParser()
p.add_argument('--width', type=int, default=1920); p.add_argument('--samples', type=int, default=12); p.add_argument('--name', default='nightfall')
a = p.parse_args()
OUT.mkdir(exist_ok=True)
t0 = time.time()
py = [sys.executable, '-B']
sound = subprocess.Popen(py + [str(HERE / 'foley.py')])
def part(i):
    with open(OUT / f'{a.name}_part{i}.log', 'w') as log:
        return subprocess.run(py + [str(HERE / 'make.py'), '--width', str(a.width), '--samples', str(a.samples), '--start', str(CUTS[i]), '--end', str(CUTS[i + 1]), '--name', f'{a.name}_part{i}'], stdout=log, stderr=subprocess.STDOUT).returncode
with ThreadPoolExecutor(AT_ONCE) as pool: codes = list(pool.map(part, range(len(CUTS) - 1)))
if any(codes) or sound.wait():
    sys.exit(f'a part failed; see {OUT}/{a.name}_part*.log')
lst = OUT / f'{a.name}_parts.txt'
lst.write_text(''.join(f"file '{a.name}_part{i}.mp4'\n" for i in range(len(CUTS) - 1)))
ff, final = imageio_ffmpeg.get_ffmpeg_exe(), OUT / f'{a.name}.mp4'
subprocess.run([ff, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-i', str(OUT / 'mix.wav'), '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-t', '40', '-movflags', '+faststart', str(final)], check=True)
# verify by decoding everything: frame count, unexpected black stretches, frozen stretches
r = subprocess.run([ff, '-hide_banner', '-i', str(final), '-vf', 'blackdetect=d=0.05:pix_th=0.02,freezedetect=n=0.0003:d=0.5', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
frames = int(re.findall(r'frame=\s*(\d+)', r)[-1])
print('frames', frames, '| black', re.findall(r'black_start:(\S+) black_end:(\S+)', r), '| frozen', re.findall(r'freeze_start: (\S+)', r))
print('%s  %.0f s to render' % (final, time.time() - t0))
assert frames == 2400
for w in ('mix', 'stem_music', 'stem_effects'):                      # sound: exactly 40 s, every track
    with wave.open(str(OUT / f'{w}.wav')) as s: assert s.getnframes() == 40 * s.getframerate(), (w, s.getnframes())
length = re.search(r'Duration: ([\d:.]+)', r).group(1); print('container', length); assert length == '00:00:40.00', length
for i in range(len(CUTS) - 1):
    (OUT / f'{a.name}_part{i}.mp4').unlink(); (OUT / f'{a.name}_part{i}.log').unlink()
lst.unlink()
