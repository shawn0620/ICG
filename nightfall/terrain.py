"""Mountain basin around the city: ridged noise carved by hydraulic erosion.

The result feeds the geometry clipmap (terrain.vert) and the texture splatting
weights (terrain.frag): R = height in metres, G = flow, B = deposited sediment.
"""
from pathlib import Path
import numpy as np

N = 512            # texels per side
SPAN = 9000.0      # metres per side
CACHE = Path(__file__).resolve().parent / 'cache'


def value_noise(size, cells, rng):
    """Tileable, smoothly interpolated lattice noise in [0,1]."""
    lattice = rng.random((cells, cells))
    x = np.arange(size) * cells / size
    i = x.astype(int)
    f = x - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    j = (i + 1) % cells
    a = lattice[np.ix_(i, i)] * (1 - f) + lattice[np.ix_(i, j)] * f
    b = lattice[np.ix_(j, i)] * (1 - f) + lattice[np.ix_(j, j)] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def bilinear(field, x, z):
    i, j = x.astype(int), z.astype(int)
    u, v = x - i, z - j
    a, b = field[j, i], field[j, i + 1]
    c, d = field[j + 1, i], field[j + 1, i + 1]
    value = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
    gx = (b - a) * (1 - v) + (d - c) * v
    gz = (c - a) * (1 - u) + (d - b) * u
    return value, gx, gz, (i, j, u, v)


def deposit(field, where, amount):
    i, j, u, v = where
    np.add.at(field, (j, i), amount * (1 - u) * (1 - v))
    np.add.at(field, (j, i + 1), amount * u * (1 - v))
    np.add.at(field, (j + 1, i), amount * (1 - u) * v)
    np.add.at(field, (j + 1, i + 1), amount * u * v)


def erode(height, rng, batches=22, drops=9000, steps=56):
    """Droplet hydraulic erosion. Every batch of drops runs in parallel."""
    flow, silt = np.zeros_like(height), np.zeros_like(height)
    n = height.shape[0]
    for _ in range(batches):
        x, z = rng.uniform(2, n - 3, (2, drops))
        dx = dz = np.zeros(drops)
        speed, water, load = np.ones(drops), np.ones(drops), np.zeros(drops)
        alive = np.ones(drops, bool)
        for _ in range(steps):
            h, gx, gz, where = bilinear(height, x, z)
            dx, dz = dx * .32 - gx * .68, dz * .32 - gz * .68      # inertia
            norm = np.hypot(dx, dz) + 1e-9
            dx, dz = dx / norm, dz / norm
            nx, nz = x + dx, z + dz
            alive &= (nx > 1) & (nx < n - 3) & (nz > 1) & (nz < n - 3)
            nx, nz = np.where(alive, nx, x), np.where(alive, nz, z)
            drop = bilinear(height, nx, nz)[0] - h
            capacity = np.maximum(-drop, .06) * speed * water * 3.4
            settle = np.where(drop > 0, np.minimum(drop, load), (load - capacity) * .24)
            carve = np.minimum((capacity - load) * .30, np.maximum(-drop, 0))
            delta = np.where((drop > 0) | (load > capacity), settle, -carve) * alive
            deposit(height, where, delta)
            deposit(silt, where, np.maximum(delta, 0))
            deposit(flow, where, water * alive)
            load = load - delta
            speed = np.sqrt(np.maximum(speed * speed - drop * .35, .02))
            water *= .972
            x, z = nx, nz
    return height, flow, silt


def build():
    path = CACHE / 'terrain.npy'
    if path.exists():
        return np.load(path)
    rng = np.random.default_rng(4107)
    h = np.zeros((N, N))
    amp = 1.
    for cells in (5, 10, 20, 40, 80, 160):
        n = value_noise(N, cells, rng)
        h += amp * (1 - np.abs(2 * n - 1)) ** 1.6        # ridged octave
        amp *= .47
    h = (h - h.min()) / (h.max() - h.min())
    axis = (np.arange(N) + .5) / N * 2 - 1
    r = np.hypot(axis[None], axis[:, None]) * SPAN / 2
    ring = np.clip((r - 520) / 1900, 0, 1)
    ring = ring * ring * (3 - 2 * ring)                  # flat basin for the city
    scale = 62.                                          # height units per texel run
    h, flow, silt = erode(h * ring * scale, rng)
    out = np.stack([h * 640. / scale * ring, np.log1p(flow) / np.log1p(flow).max(),
                    np.clip(silt / (np.percentile(silt, 99) + 1e-9), 0, 1), ring], -1).astype('f4')
    CACHE.mkdir(exist_ok=True)
    np.save(path, out)
    return out


if __name__ == '__main__':
    from PIL import Image
    t = build()
    print('height', t[..., 0].min(), t[..., 0].max())
    gy, gx = np.gradient(t[..., 0], SPAN / N)
    shade = np.clip(.55 + .8 * (gx - gy) / np.sqrt(1 + gx * gx + gy * gy), 0, 1)
    Image.fromarray(np.uint8(255 * np.hstack([shade, t[..., 1], t[..., 2]]))).save(CACHE / 'terrain.png')
