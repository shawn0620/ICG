"""storyboard sheet from rendered frames: python storyboard.py out/frames [step] -> out/storyboard.jpg (three moments of each of the 16 shots)"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from compose import overlay
from timing import FILM_CUTS as C
N = ['高空俯衝，兩道光在街上衝刺', '衝刺中雙雙變身', '正面對撞、衝擊格', '虛式 茈', '追逐紫球', '變圓球、吞下、小嗝', '抽出巨槌、跳起', '變機械貓、縮小燈', '微觀世界換裝', '放大芯片、巨大化對峙', '聖光、邱比特降臨', '愛神之箭', '一見鍾情', '融合與旁白', '分開，留下寶寶', 'Huss Huss Huss!']
if __name__ == '__main__':
    d, st = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1; w, h = 320, 180; S = Image.new('RGB', (2 * (3 * w + 16), 8 * (h + 40)), (22, 23, 26)); D = ImageDraw.Draw(S); f = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 19)
    for i in range(16):
        x, y = i // 8 * (3 * w + 16), i % 8 * (h + 40); D.text((x + 8, y + 20), f'{i + 1:02d}  {C[i] / 60:05.2f}–{C[i + 1] / 60:05.2f}s  {N[i]}', (240, 240, 240), f, 'lm')
        for k, u in enumerate((.15, .5, .85)): n = int(C[i] + (C[i + 1] - C[i]) * u) // st * st; im = overlay(np.asarray(Image.open(f'{d}/{n:04d}.png').convert('RGB')), n / 60); S.paste(Image.fromarray(im).resize((w, h), 1), (x + k * w, y + 40))
    S.save('out/storyboard.jpg', quality=92)
