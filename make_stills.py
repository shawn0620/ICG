"""Extract V12 storyboard frames from the final SlimeDuel.mp4 in one pass."""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
QA = ROOT / 'qa'
TOTAL, FPS = 1800, 60
COVER = '結界相撞'


def load_index():
    page = (ROOT / 'storyboard.html').read_text(encoding='utf-8')
    shots = json.loads(re.search(r'const shots=(\[.*?\]);', page, re.S).group(1))
    starts = [r[0] for r in shots]
    assert len(shots) == 26 and starts[0] == 0
    assert len({r[2] for r in shots}) == len(shots)
    assert COVER in {r[2] for r in shots}
    assert {943, 1431}.issubset(starts)
    # Read the camera intervals without importing the renderer or touching GL.
    source = (ROOT / 'night.py').read_text(encoding='utf-8')
    expr = re.search(r'^CUTS\s*=\s*(\[.*?\])', source, re.M | re.S)
    transitions = ast.literal_eval(expr.group(1))
    for (start, poster, title, desc), stop in zip(shots, starts[1:]+[TOTAL]):
        assert type(start) is int and type(poster) is int and start < poster < stop
        assert title.strip() and desc.strip()
        for frame, span, *_ in transitions:
            assert abs(poster-frame) > span*FPS+1, (title, poster, frame, span)
    return shots


def extract(shots):
    from PIL import Image, ImageDraw
    import imageio_ffmpeg as ff
    movie = ROOT / 'SlimeDuel.mp4'
    if not movie.is_file():
        raise FileNotFoundError(movie)
    QA.mkdir(exist_ok=True)
    pick = '+'.join(r'eq(n\,%d)' % shot[1] for shot in shots)
    command = [ff.get_ffmpeg_exe(), '-nostdin', '-loglevel', 'error', '-xerror',
               '-i', str(movie), '-map', '0:v:0', '-vf', 'select='+pick,
               '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    board = Image.new('RGB', (1440, 270*((len(shots)+2)//3)), '#070f24')
    draw = ImageDraw.Draw(board)
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        try:
            for i, (_, poster, name, _) in enumerate(shots):
                raw = decoder.stdout.read(1920*1080*3)
                if len(raw) != 1920*1080*3:
                    raise ValueError(f'Cannot extract frame {poster} at 1920 x 1080')
                image = Image.frombytes('RGB', (1920, 1080), raw)
                if name == COVER:
                    image.save(QA / 'cover.jpg', quality=96, subsampling=0)
                card = image.resize((480, 270), Image.Resampling.LANCZOS)
                card.save(QA / f'{i+1:02}.jpg', quality=94, subsampling=0)
                # Centre the final pair. Only the overview carries the frame labels.
                row, col = divmod(i, 3)
                x = col*480 + (3-min(3, len(shots)-row*3))*240
                y = row*270
                board.paste(card, (x, y))
                draw.rectangle((x+8,y+8,x+110,y+30), fill='#081027')
                draw.rectangle((x+8,y+8,x+10,y+30), fill='#ff627e' if i%2 else '#67ebff')
                draw.text((x+16, y+12), f'{i+1:02}   {poster/FPS:05.2f} s', fill='#edf6ff')
            if decoder.stdout.read(1):
                raise ValueError('Unexpected extra frame data')
        except BaseException:
            decoder.kill()
            raise
        if decoder.wait():
            raise RuntimeError('FFmpeg could not decode the movie')
    board.save(QA / 'storyboard.jpg', quality=95, subsampling=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate the shot index without an MP4')
    args = parser.parse_args()
    shots = load_index()
    if not args.check:
        extract(shots)
    print('Verified', len(shots), 'shots. Cover frame', next(n for _, n, title, _ in shots if title == COVER))
