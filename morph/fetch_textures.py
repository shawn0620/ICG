"""CC0 PBR textures from Poly Haven (https://polyhaven.com/license), packed as one array per map.
layer order must match TEX_* in shaders/trace.glsl"""
import json, urllib.request as u, io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
NAMES = ['asphalt_02', 'concrete_floor_worn_001', 'concrete_wall_007', 'gravel_embedded_concrete', 'black_walnut_veneer_01', 'brown_leather',
         'red_brick_03', 'metal_plate_02', 'concrete_layers_02', 'rough_linen', 'rust_coarse_01', 'pavement_02']
OUT = Path(__file__).resolve().parent / 'textures'
req = lambda x: u.urlopen(u.Request(x, headers={'User-Agent': 'texture-fetch/1.0'}), timeout=60).read()
def one(n):
    f = json.loads(req(f'https://api.polyhaven.com/files/{n}'))
    im = {}
    for k in ('Diffuse', 'nor_gl', 'arm', 'Displacement'):
        if k in f: im[k] = Image.open(io.BytesIO(req(f[k]['1k']['jpg']['url'])))
    rgb = np.asarray(im['Diffuse'].convert('RGB').resize((1024, 1024)))
    h = np.asarray(im['Displacement'].convert('I') if im['Displacement'].mode.startswith('I') else im['Displacement'].convert('L'), 'f4'); h = np.asarray(Image.fromarray((h / h.max() * 255).astype('u1')).resize((1024, 1024)))
    nor = np.asarray(im['nor_gl'].convert('RGB').resize((1024, 1024)))
    arm = np.asarray(im['arm'].convert('RGB').resize((1024, 1024)))
    return np.dstack([rgb, h]), np.dstack([nor[..., :2], arm[..., 1], arm[..., 0]])       # colour+height | normal.xy, roughness, occlusion
if __name__ == '__main__':
    with ThreadPoolExecutor(6) as p: r = list(p.map(one, NAMES))
    np.savez_compressed(OUT / 'pbr.npz', a=np.stack([x[0] for x in r]), b=np.stack([x[1] for x in r]))
    Image.fromarray(np.concatenate([np.concatenate([x[0][::4, ::4, :3] for x in r[i:i+6]], 1) for i in (0, 6)])).save(OUT / 'sheet.jpg')
