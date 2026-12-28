"""python qa.py out/MORPH_BattleToLove.mp4 -> out/qa/: the 37 requested moments, numbers, and a list of anything suspicious"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
T = [0.50, 1.80, 3.20, 4.30, 5.50, 6.50, 7.90, 8.60, 9.40, 10.50, 11.30, 12.30, 13.70, 14.80, 15.80, 16.60, 17.70, 18.90, 19.80, 20.70, 21.80, 23.50, 24.70, 25.70, 26.80, 28.20, 29.50, 30.70, 32.30, 33.70, 35.20, 36.50, 37.70, 38.60, 39.25, 39.50, 39.75]
f = sys.argv[1]; os.makedirs('out/qa', exist_ok=True); R = {}
j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_read_frames,duration,sample_rate,channels,pix_fmt,display_aspect_ratio', '-of', 'json', f], capture_output=True, text=True).stdout); v = next(s for s in j['streams'] if s['codec_type'] == 'video'); a = next(s for s in j['streams'] if s['codec_type'] == 'audio')
R['container'] = dict(duration=j['format']['duration'], video=v, audio=a)
W, H = 320, 180; X = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, 'u1').reshape(-1, H, W, 3); n = len(X)
from timing import FILM_CUTS as CUTS
m = X.reshape(n, -1).mean(1); white = (X.min(3) > 250).reshape(n, -1).mean(1); dark = (X.max(3) < 8).reshape(n, -1).mean(1); d = np.array([np.abs(X[i].astype('i2') - X[i - 1]).mean() for i in range(1, n)])
R['frames'] = n; R['black_before_39.9'] = [i for i in range(2394) if dark[i] > .97]; R['black_at_end'] = [i for i in range(2394, n) if dark[i] > .97]; R['burnt_out'] = [(i, round(float(white[i]), 2)) for i in range(n) if white[i] > .35]; R['frozen'] = [i for i in range(1, 2394) if d[i - 1] < .02]
# a jump that is not a cut: a frame differs from both neighbours far more than they differ among themselves
R['flicker'] = [i for i in range(2, 2392) if i not in CUTS and i + 1 not in CUTS and i - 1 not in CUTS and min(d[i - 1], d[i]) > 4 + 3.0 * np.abs(X[i + 1].astype('i2') - X[i - 1]).mean()]; R['hidden_cuts'] = [i for i in range(3, 2392) if i not in CUTS and d[i - 1] > 24 and d[i - 1] > 3 * np.median(d[max(i - 8, 0):i + 7])]
R['pass'] = dict(length=abs(float(j['format']['duration']) - 40) < .0015, frames=n == 2400 and int(v['nb_read_frames']) == 2400, fps=v['avg_frame_rate'] == '60/1', size=(v['width'], v['height']) == (1280, 720), video=v['codec_name'] == 'h264', audio=(a['codec_name'], a['sample_rate'], a['channels']) == ('aac', '48000', 2), black_end=len(R['black_at_end']) == 6, no_black=not R['black_before_39.9'], no_burn=not R['burnt_out'], no_freeze=not R['frozen'], no_flicker=not R['flicker'])
sel = '+'.join(f'eq(n\\,{round(t * 60)})' for t in T); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', f"select='{sel}'", '-fps_mode', 'passthrough', 'out/qa/q_%02d.png'], check=True)
for i, t in enumerate(T): os.replace(f'out/qa/q_{i + 1:02d}.png', f'out/qa/t{t:05.2f}.png')
for k in range(0, 37, 12): L = [Image.open(f'out/qa/t{t:05.2f}.png') for t in T[k:k + 12]]; S = Image.new('RGB', (1280, 360 * -(-len(L) // 2))); [S.paste(x.resize((640, 360), 1), (i % 2 * 640, i // 2 * 360)) for i, x in enumerate(L)]; S.save(f'out/qa/sheet{k // 12}.jpg', quality=90)
json.dump(R, open('out/qa/result.json', 'w'), indent=1); print(json.dumps({k: x for k, x in R.items() if k != 'container'}))
