"""Renders frames. python film.py --size 1600x900 --spp 5 --start 0 --end 2400 --out out/frames   (finished frames are skipped, so a stopped run can go on)"""
import argparse, time, os, sys
import numpy as np
from PIL import Image


def signs():
    """the town's own shop signs: 4 x 4 cells, two signs in each"""
    from PIL import ImageDraw, ImageFont
    W = 2048; im = Image.new('RGB', (W, W), (240, 236, 224)); d = ImageDraw.Draw(im); cw, ch = W // 4, W // 8; F = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 118); G = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 40)
    N = [('樹果屋', 'BERRY SHOP'), ('麵包坊', 'BAKERY'), ('好眠旅店', 'GOOD NIGHT INN'), ('自行車', 'CYCLES'), ('花店', 'FLOWERS'), ('冒險用品', 'EXPLORER GEAR'), ('甜點', 'SWEETS'), ('書店', 'BOOKS'), ('茶館', 'TEA HOUSE'), ('鐵匠鋪', 'SMITH'), ('蔬果', 'GREENS'), ('帽子店', 'HATS'), ('對戰用品', 'BATTLE SUPPLY'), ('藥草', 'HERBS'), ('照相館', 'PHOTO'), ('渡船口', 'FERRY')]
    C = [(196, 52, 44), (38, 96, 168), (28, 128, 116), (214, 122, 34), (122, 70, 142), (54, 118, 60)]
    for i in range(32):
        x, y = i % 4 * cw, i // 4 * ch; c = C[i * 5 % 6]; n, e = N[i % 16]; d.rectangle((x, y, x + cw, y + ch), fill=c); d.rounded_rectangle((x + 12, y + 12, x + cw - 12, y + ch - 12), 26, outline=(250, 244, 226), width=7); f = F if len(n) < 4 else F.font_variant(size=98); d.text((x + cw / 2, y + ch / 2 - 22), n, (252, 247, 232), font=f, anchor='mm'); d.text((x + cw / 2, y + ch - 46), e, (252, 247, 232), font=G, anchor='mm')
    return im


class Film:
    def __init__(self, size, out=(1280, 720)):
        import engine, world; self.R = engine.Renderer(size, out); self.R.set_city(*world.build()[:3]); im = signs().transpose(Image.FLIP_TOP_BOTTOM).transpose(Image.FLIP_TOP_BOTTOM); g = self.R.g; self.R.sign.release(); self.R.sign = g.texture(im.size, 3, im.tobytes()); self.R.sign.build_mipmaps(); self.cur = None

    def frame(self, f, spp, denoise=True, clock=None):
        import shots; s = shots.build(f)
        if s.stage[0] != self.cur: self.R.set_rich(2, s.stage[1]()); self.cur = s.stage[0]
        im = s.render(self.R, spp, f, denoise, clock); self.last = s; return im


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--size', default='1600x900'); a.add_argument('--res', default='1280x720'); a.add_argument('--spp', type=int, default=5); a.add_argument('--start', type=int, default=0); a.add_argument('--end', type=int, default=2400); a.add_argument('--step', type=int, default=1); a.add_argument('--at', default=''); a.add_argument('--out', default='out/frames'); a.add_argument('--force', action='store_true'); a = a.parse_args(); wh = lambda s: tuple(int(x) for x in s.split('x'))
    os.makedirs(a.out, exist_ok=True); L = [int(round(float(x) * 60)) for x in a.at.split(',')] if a.at else range(a.start, a.end, a.step); L = [f for f in L if a.force or not os.path.exists(f'{a.out}/{f:04d}.png')]; F = Film(wh(a.size), wh(a.res)); t0 = time.time()
    for i, f in enumerate(L):
        ck = []; im = F.frame(f, a.spp, clock=ck); p = f'{a.out}/{f:04d}.png'; Image.fromarray(im).save(p + '.tmp', 'PNG', compress_level=1); os.replace(p + '.tmp', p); print(f, F.last.tris, np.round(ck[0], 2), f'{(time.time() - t0) / (i + 1):.2f} s/frame', flush=True)
