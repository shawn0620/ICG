"""Extract V17 storyboard frames from the final SlimeDuel.mp4 in one pass."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
QA = ROOT / 'qa'
TOTAL, FPS = 2400, 60
COVER = '200%「茈」發射'
COLUMNS = 5
FLASHES = (0.00, 0.85, 1.25, 3.50, 3.91, 4.33, 4.81, 5.22, 5.54, 7.59, 11.91, 13.01, 15.73, 16.49, 17.05, 17.58, 23.08, 24.60, 25.58, 26.07, 29.28, 32.35, 34.00, 37.47)
CHAPTERS = (0, 5, 10, 16, 23, 30, 35, 45)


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
    assert len(shots) == 50 and starts[0] == 0
    assert len({r[2] for r in shots}) == len(shots)
    assert shots[0][1] == 5 and shots[0][2] == COVER and starts[1] == 51
    assert [starts[i] for i in CHAPTERS] == [0, 195, 402, 729, 1088, 1431, 1610, 2127]
    assert {455, 478, 876, 1385, 1715, 1941, 2040, 2248}.issubset(starts)
    notice = re.search(r'<details id="notice">(.*?)</details>', page, re.S).group(1)
    assert all(f'{t:.2f}' in notice for t in FLASHES)
    assert tuple(json.loads(re.search(r'const flashes=(\[.*?\]);', page).group(1))) == FLASHES
    assert all(f'href="{name}.mp4"' in page for name in ('SlimeDuel', 'LastCut', 'Compact', 'Extended'))
    assert TOTAL-starts[-5] == 273  # The 4.55-second ending starts on frame 2127.
    # The film constructs its camera handoffs dynamically in master frames.
    from eventide import CUTS
    transitions = tuple(CUTS)
    for shot, stop in zip(shots, starts[1:]+[TOTAL]):
        start, poster, title, desc = shot
        assert type(start) is int and type(poster) is int and start < poster < stop
        assert title.strip() and desc.strip()
        shot[1] = clean_poster(start, poster, stop, transitions)
    assert shots[0][1] == 5, 'Opening thumbnail must remain on frame 5'
    assert shots[48][0] < 2249 < shots[49][0] and '2249' in shots[48][3]
    assert shots[49][:3] == [2322, 2382, '瓦礫中的微笑']
    assert '落地' in shots[48][3] and '彩色' in shots[49][3]
    assert '版本 17' in page and '俯視' in shots[-1][3]
    # A comparison card must show a frame within the excerpt it opens.
    comparison = (ROOT / 'selection.html').read_text(encoding='utf-8')
    pairs = json.loads(re.search(r'<script type="application/json" id="shots">(.*?)</script>', comparison, re.S).group(1))
    assert len(pairs) == 15
    previous = 0
    for first, last, name, start, stop, card, kind, original, local in pairs:
        assert previous <= first < last <= 109.981
        previous = last
        assert name and kind and original and local
        assert 1 <= card <= len(shots)
        assert 0 <= start <= shots[card-1][1]/FPS < stop <= TOTAL/FPS, name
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
                draw.rectangle((x+8,y+8,x+10,y+30), fill='#d1affe' if i in CHAPTERS else '#9bd9ef')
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
