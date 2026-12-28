"""character sheets of the armoured forms (the three main models: trio_sheet.py): every form from the front, three-quarter, side, back, close up and as a silhouette -> out/characters/"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine, lookdev as L
N = dict(slime='藍色史萊姆 基本型', azure='蒼藍術師', tyrant='粉紅暴君', mochi='圓滾吞噬者', chrono='未來機械', titan='昆蟲動力裝甲', cupid='邱比特', baby='紫色寶寶'); V = [('正面', 0, 0, 0), ('四分之三', .7, 0, 0), ('側面', 1.5708, 0, 0), ('背面', 3.14159, 0, 0), ('特寫', .25, 1, 0), ('剪影', .35, 0, 1)]
if __name__ == '__main__':
    os.makedirs('out/characters', exist_ok=True); R = engine.Renderer((L.W * 3 // 2, L.H * 3 // 2), (L.W, L.H)); f = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 26); g = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 38)
    for k, n in ((k, N[k]) for k in ('azure', 'tyrant', 'titan', 'cupid')):
        S = Image.new('RGB', (L.W * 3, L.H * 2 + 64), (24, 25, 28)); d = ImageDraw.Draw(S); d.text((20, 32), n, (245, 245, 245), g, 'lm')
        for i, (v, yaw, close, sil) in enumerate(V):
            s = L.studio(k, yaw, bool(close), bool(sil)); R.set_rich(2, s.stage); im = s.render(R, 24)
            if sil: m = Image.fromarray((R.mask[::-1].clip(0, 1) * 255).astype('u1')).resize((L.W, L.H), 1); im = np.repeat((232 - np.asarray(m, 'f4') * (222 / 255)).astype('u1')[..., None], 3, 2)
            x, y = i % 3 * L.W, i // 3 * L.H + 64; S.paste(Image.fromarray(im), (x, y)); d.text((x + 16, y + 26), v, (250, 250, 250), f, 'lm', stroke_width=2, stroke_fill=(20, 20, 20))
        S.save(f'out/characters/{k}.png'); print(k, flush=True)
