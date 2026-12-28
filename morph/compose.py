"""Subtitles, calligraphy cards, sound and the final file.
python compose.py --frames out/frames --out out/MORPH_BattleToLove.mp4            (needs all 2400 frames)
python compose.py --frames out/ani --step 3 --out out/animatic.mp4                 (preview from every third frame)"""
import argparse, functools, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = 'C:/Windows/Fonts/'
# start, end, language of the voice, spoken text, Traditional Chinese
LINES = [(4.90, 6.10, 'ja', '引き寄せる力と、弾く力。', '吸引之力，與排斥之力。'), (6.10, 7.20, 'ja', '虚式――茈。', '虛式——茈。'), (11.70, 12.10, 'ja', 'ぷはっ。', '嗝。'), (12.80, 14.20, 'ja', '今度は、こっちの番だ！', '這次，輪到我了！'), (16.00, 16.80, 'ja', 'ちっちゃくなれ。', '變小吧。'),
         (19.20, 20.80, 'ja', '大きければ、いいんだろ？', '只要變大就行了吧？'), (27.90, 29.30, 'ja', '争いは、もう終わり。', '爭鬥，到此為止。'), (34.10, 36.50, 'en', 'While they were out partying, by the way.', '順帶一提，當時他們正在外面狂歡。'), (39.14, 39.88, 'en', 'Huss Huss Huss!', '哈斯！哈斯！哈斯！')]
# start, last stroke done, end, text, columns, centre x, height, ink
CARDS = [(6.14, 6.72, 7.16, ('虛式', '茈'), .80, .62, 'violet'), (16.42, 16.92, 17.46, ('縮小燈',), .10, .62, 'gold'), (20.72, 21.02, 21.62, ('放大', '芯片'), .855, .46, 'red'), (28.62, 29.12, 29.36, ('愛神之箭',), .90, .74, 'rose')]
INK = dict(violet=((250, 246, 255), (112, 40, 214)), gold=((255, 250, 232), (196, 120, 14)), red=((255, 246, 238), (188, 26, 20)), rose=((255, 250, 246), (222, 70, 108)))
clamp = lambda x: min(max(x, 0.), 1.)


@functools.lru_cache(40)
def subtitle(i, W, H):
    _, _, _, _, z = LINES[i]; f = ImageFont.truetype(FONT + 'NotoSansTC-VF.ttf', round(H * .058)); f.set_variation_by_axes([700]); im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); xy = (W / 2, H * .905)
    s = Image.new('L', (W, H)); ImageDraw.Draw(s).text((xy[0] + H * .003, xy[1] + H * .005), z, 255, f, 'mm', stroke_width=round(H * .008)); s = s.filter(ImageFilter.GaussianBlur(H * .006)).point(lambda v: int(v * .75)); im.paste((0, 0, 0, 255), (0, 0), s); d.text(xy, z, (255, 255, 255, 255), f, 'mm', stroke_width=round(H * .0048), stroke_fill=(8, 8, 10, 255)); return np.asarray(im).astype('f4')


@functools.lru_cache(8)
def card(i, W, H):
    """every character on its own layer with a brush-like edge and the order in which it is written"""
    *_, cols, cx, hh, ink = CARDS[i]; n = max(len(c) for c in cols); size = int(H * hh / n * (.98 if n > 2 else .80)); f = ImageFont.truetype(FONT + 'kaiu.ttf', size); r = np.random.default_rng(i); out = []; gap = size * 1.03; from scipy.ndimage import gaussian_filter, map_coordinates
    for c, txt in enumerate(cols):
        x = W * cx + (len(cols) - 1) * size * .52 - c * size * 1.06; y0 = H * .10 + (0 if c == 0 else size * (n - len(txt)) * 1.0)
        for j, ch in enumerate(txt):
            k = size * 2; g = Image.new('L', (k, k)); ImageDraw.Draw(g).text((k / 2, k / 2), ch, 255, f, 'mm', stroke_width=max(1, size // 34)); a = np.asarray(g).astype('f4') / 255
            Y, X = np.mgrid[0:k, 0:k].astype('f4'); w1, w2 = (gaussian_filter(r.normal(size=(k, k)), size / 26) * size / 26 for _ in (0, 1)); a = map_coordinates(a, (Y + w1 * size * .016, X + w2 * size * .016), order=1); dry = gaussian_filter(r.normal(size=(k, k)), (size / 110, size / 9)); dry /= dry.std(); a = np.clip(a * np.clip(1.25 - .55 * np.clip(dry - .8, 0, 2), 0, 1), 0, 1); out.append((a, x, y0 + gap * (j + .5), k))
    return out, INK[ink]


def draw_card(im, i, t):
    a, done, b, *_ = CARDS[i]; H, W = im.shape[:2]; L, (ink, glow) = card(i, W, H); n = len(L); fade = clamp((b - t) / .12); from scipy.ndimage import gaussian_filter
    M = np.zeros((H, W), 'f4')
    for j, (g, x, y, k) in enumerate(L):
        s0 = a + (done - a) * j / n; u = clamp((t - s0) / ((done - a) / n * .95))
        if u <= 0: continue
        Y, X = np.mgrid[0:k, 0:k]; order = (.42 * X + .58 * Y) / k; m = g * np.clip((u * 1.25 - order) / .10, 0, 1); x0, y0 = int(x - k / 2), int(y - k / 2); xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + k, W), min(y0 + k, H); M[ya:yb, xa:xb] = np.maximum(M[ya:yb, xa:xb], m[ya - y0:yb - y0, xa - x0:xb - x0])
    flash = np.exp(-((t - done) / .05) ** 2) if t >= done else 0; q = gaussian_filter(M, H * .012); h = np.clip(q * 1.35, 0, 1); im = im * (1 - .62 * h[..., None] * fade) + np.array(glow, 'f4') * (.62 * h * fade)[..., None]
    k = (M * fade)[..., None]; im = im * (1 - k) + np.array(ink, 'f4') * k; return im + np.array(glow, 'f4') * (gaussian_filter(M, H * .03) * (.35 + 1.1 * flash) * fade)[..., None]


def overlay(im, t):
    H, W = im.shape[:2]; im = im.astype('f4')
    for i, c in enumerate(CARDS):
        if c[0] <= t < c[2]: im = draw_card(im, i, t)
    for i, l in enumerate(LINES):
        if l[0] - 1e-6 <= t < l[1] - 1e-6: s = subtitle(i, W, H); k = clamp(min((t - l[0]) / .06 + .35, (l[1] - t) / .06 + .1, 1)); a = s[..., 3:] / 255 * k; im = im * (1 - a) + s[..., :3] * a
    return np.clip(im + .5, 0, 255).astype('u1')


def srt(path):
    f = lambda t: f'{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{round(t % 1 * 1000):03d}'; open(path, 'w', encoding='utf-8-sig').write('\n'.join(f'{i + 1}\n{f(a)} --> {f(b)}\n{z}\n' for i, (a, b, _, _, z) in enumerate(LINES)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--frames', default='out/frames'); p.add_argument('--out', default='out/MORPH_BattleToLove.mp4'); p.add_argument('--step', type=int, default=1); p.add_argument('--audio', default='audio/mix.wav'); p.add_argument('--crf', default='15'); a = p.parse_args(); os.makedirs('subtitles', exist_ok=True); srt('subtitles/MORPH_zh-TW.srt')
    N = range(0, 2400, a.step); miss = [i for i in N if not os.path.exists(f'{a.frames}/{i:04d}.png')]; assert not miss, f'{len(miss)} frames missing, first {miss[:5]}'
    im = Image.open(f'{a.frames}/0000.png'); W, H = im.size; ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(60 / a.step), '-i', '-', '-i', a.audio, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-ac', '2', '-t', '40', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
    from concurrent.futures import ThreadPoolExecutor
    job = lambda i: overlay(np.asarray(Image.open(f'{a.frames}/{i:04d}.png').convert('RGB')), i / 60).tobytes()
    with ThreadPoolExecutor(6) as ex:
        N = list(N)
        for k in range(0, len(N), 48):
            for b in ex.map(job, N[k:k + 48]): ff.stdin.write(b)
    ff.stdin.close(); assert ff.wait() == 0; print('written', a.out)
