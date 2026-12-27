"""Extract V13 storyboard frames from the final SlimeDuel.mp4 in one pass."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
QA = ROOT / 'qa'
TOTAL, FPS = 2700, 60
COVER = '由外而內'
COLUMNS = 6
FLASHES = (16.08, 20.49, 23.22, 38.85, 42.47)


def clean_poster(start, preferred, end, transitions):
    """Keep the chosen moment unless a camera handoff or a flash covers it."""
    candidates = sorted(range(start+1, end), key=lambda frame: (abs(frame-preferred), -frame))
    # For a short reaction shot, a frame just outside the blend is still safe.
    for margin in (1, 0):
        for frame in candidates:
            if (all(abs(frame-key) >= span*FPS+margin for key, span, *_ in transitions)
                    and all(abs(frame-second*FPS) > 4 for second in FLASHES)):
                return frame
    raise ValueError(f'No unblended thumbnail available for frames {start}..{end-1}')


def load_index():
    page = (ROOT / 'storyboard.html').read_text(encoding='utf-8')
    shots = json.loads(re.search(r'const shots=(\[.*?\]);', page, re.S).group(1))
    starts = [r[0] for r in shots]
    assert len(shots) == 42 and starts[0] == 0
    assert len({r[2] for r in shots}) == len(shots)
    assert COVER in {r[2] for r in shots}
    assert {550, 981, 1260, 1444, 1980, 2427, 2548}.issubset(starts)
    assert all(f'{t:.2f}' in page for t in FLASHES)
    assert all(f'href="{name}.mp4"' in page for name in ('SlimeDuel', 'LastCut', 'Compact'))
    assert TOTAL-starts[-5] == 273  # The 4.55-second ending starts on frame 2427.
    # The film constructs its camera handoffs dynamically in master frames.
    from axiom import CUTS
    transitions = tuple(CUTS)
    for shot, stop in zip(shots, starts[1:]+[TOTAL]):
        start, poster, title, desc = shot
        assert type(start) is int and type(poster) is int and start < poster < stop
        assert title.strip() and desc.strip()
        shot[1] = clean_poster(start, poster, stop, transitions)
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
    board = Image.new('RGB', (480*COLUMNS, 270*((len(shots)+COLUMNS-1)//COLUMNS)), '#101726')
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
                # Keep clean thumbnail cards. Time labels belong to the contact sheet only.
                row, col = divmod(i, COLUMNS)
                x = col*480
                y = row*270
                board.paste(card, (x, y))
                draw.rectangle((x+8,y+8,x+110,y+30), fill='#081027')
                draw.rectangle((x+8,y+8,x+10,y+30), fill='#f0ce90' if i in (0, 9, 15, 22, 31, 37) else '#9bd9ef')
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
