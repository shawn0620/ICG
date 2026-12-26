"""Run python -B compare_cuts.py <V2 movie> after producing Starfruit.mp4."""
import argparse
from pathlib import Path
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
SECONDS, FPS = 30, 60
TIMES = (4.12, 6.60, 7.55, 11.15, 20.76, 28.50)
TILE = (512, 288)


def render_pair(left, right, target):
    # Duplicate each 30 Hz left frame for its full 1/30 s exposure. Select stills
    # from the same composited frames as the movie, before H.264 compression.
    times = '+'.join(f'eq(n,{round(t*FPS)})' for t in TIMES)
    side = f'setpts=PTS-STARTPTS,scale=800:450:flags=lanczos,setsar=1,fps={FPS}'
    filters = (
        f'[0:v:0]{side}[a];[1:v:0]{side}[b];'
        f'[a][b]hstack=inputs=2:shortest=1,trim=end_frame={SECONDS*FPS},split[movie][frames];'
        f"[frames]select='{times}',scale={2*TILE[0]}:{TILE[1]}:flags=lanczos,format=rgb24[rows]"
    )
    return subprocess.check_output([
        imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
        '-nostdin', '-y', '-threads', '2', '-i', str(left), '-threads', '2', '-i', str(right),
        '-filter_complex_threads', '2', '-filter_complex', filters,
        '-map', '[movie]', '-map', '1:a:0', '-t', str(SECONDS),
        '-c:v', 'libx264', '-threads', '4', '-preset', 'veryfast', '-crf', '16',
        '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', str(target),
        '-map', '[rows]', '-an', '-fps_mode', 'passthrough', '-f', 'rawvideo', 'pipe:1'
    ])


def make_sheet(rows, target):
    w, h = TILE
    stride = w * 2 * h * 3
    if len(rows) != len(TIMES)*stride:
        raise ValueError('Both movies must contain every requested comparison frame.')
    left, gap, top, pad = 110, 12, 72, 16
    width = left + 2*w + gap + pad
    height = top + len(TIMES)*(h+gap) - gap + pad
    page = Image.new('RGB', (width, height), '#141823')
    draw = ImageDraw.Draw(page)
    title = ImageFont.load_default(size=29)
    caption = ImageFont.load_default(size=17)
    draw.text((left//2, top//2), 'TIME', '#b4bdcd', font=caption, anchor='mm')
    for col, (label, rate, color) in enumerate((
            ('V2', '1600 x 900   /   30 fps', '#ffc184'),
            ('V3', '1920 x 1080   /   60 fps', '#94e9dd'))):
        x = left + col*(w+gap)
        draw.text((x, top//2), label, color, font=title, anchor='lm')
        draw.text((x+w, top//2), rate, '#e1e6ef', font=caption, anchor='rm')
        draw.rectangle((x, top-5, x+w-1, top-3), fill=color)
    for i, t in enumerate(TIMES):
        y = top+i*(h+gap)
        row = Image.frombytes('RGB', (2*w, h), rows[i*stride:(i+1)*stride])
        page.paste(row.crop((0, 0, w, h)), (left, y))
        page.paste(row.crop((w, 0, 2*w, h)), (left+w+gap, y))
        draw.text((left//2, y+h//2), f'00:{t:05.2f}', '#ffffff', font=caption, anchor='mm')
    page.save(target, quality=96, subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('left', type=Path, help='Original V2 movie')
    left = parser.parse_args().left.resolve(strict=True)
    right = (ROOT/'Starfruit.mp4').resolve(strict=True)
    qa = ROOT/'qa'
    qa.mkdir(exist_ok=True)
    rows = render_pair(left, right, qa/'compare.mp4')
    make_sheet(rows, qa/'compare.jpg')
    print(f'qa/compare.mp4: {SECONDS}s at {FPS} fps, 1600 x 450, V3 audio')
    print(f'qa/compare.jpg: {len(TIMES)} synchronized pairs')


if __name__ == '__main__':
    main()
