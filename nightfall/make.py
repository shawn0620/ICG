"""Render driver.
  python -B nightfall/make.py --still 1 8.1 26.1 --width 960       contact sheet + single frames in nightfall/out
  python -B nightfall/make.py --start 6 --end 9 --width 960 --samples 4    quick preview clip
  python -B nightfall/make.py                                       full 1920x1080 60 fps picture (no sound)
"""
import argparse, subprocess, time, sys
from pathlib import Path
import numpy as np
from PIL import Image
import imageio_ffmpeg
sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine, film

OUT = Path(__file__).resolve().parent / 'out'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--width', type=int, default=1920)
    p.add_argument('--samples', type=int, default=12)
    p.add_argument('--start', type=float, default=0.)
    p.add_argument('--end', type=float, default=40.)
    p.add_argument('--fps', type=int, default=60)
    p.add_argument('--still', type=float, nargs='+')
    p.add_argument('--name', default='picture')
    a = p.parse_args()
    OUT.mkdir(exist_ok=True)
    r, f = engine.Renderer(a.width), film.Film()
    r.set_debris(f.debris)
    print(r.name, r.size, 'debris triangles', len(f.debris) // 3, flush=True)
    W, H = r.size
    if a.still:
        cols = min(4, len(a.still)); cw = 480; ch = 270
        sheet = Image.new('RGB', (cols * cw, ch * ((len(a.still) + cols - 1) // cols)))
        for i, t in enumerate(a.still):
            im = Image.frombytes('RGB', (W, H), r.frame(f.state, t, a.samples)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.save(OUT / ('f%05.2f.png' % t))
            sheet.paste(im.resize((cw, ch), Image.Resampling.LANCZOS), (i % cols * cw, i // cols * ch))
        sheet.save(OUT / (a.name + '.jpg'), quality=93)
        return
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-',
           '-vf', 'vflip', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(OUT / (a.name + '.mp4'))]
    n0, n1, t0 = round(a.start * a.fps), round(a.end * a.fps), time.time()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for k in range(n0, n1):
            enc.stdin.write(r.frame(f.state, k / a.fps, a.samples, fps=a.fps))
            if (k - n0) % 120 == 119:
                print('%d/%d  %.1f fps' % (k - n0 + 1, n1 - n0, (k - n0 + 1) / (time.time() - t0)), flush=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    main()
