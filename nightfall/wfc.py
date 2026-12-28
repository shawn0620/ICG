"""Wavefunction Collapse. One small solver drives two scales of the city:

* plan()   - which 20 m lot is road, low block, mid-rise or tower
* facade() - which module (window, curtain wall, balcony, louvre...) fills each bay
"""
import numpy as np


def collapse(shape, weights, right, down, rng, pins=None, tries=60):
    """right[a,b] / down[a,b]: may b sit to the right of / below a?"""
    H, W = shape
    K = len(weights)
    log = np.log(weights)
    for _ in range(tries):
        wave = np.ones((H, W, K), bool)
        stack = []
        for (y, x), allowed in (pins or {}).items():
            wave[y, x] = np.isin(np.arange(K), allowed)
            stack.append((y, x))
        ok = True
        while ok:
            while stack:                                   # propagate constraints
                y, x = stack.pop()
                here = wave[y, x]
                for dy, dx, rule in ((0, 1, right), (0, -1, right.T), (1, 0, down), (-1, 0, down.T)):
                    v, u = y + dy, x + dx
                    if not (0 <= v < H and 0 <= u < W):
                        continue
                    keep = wave[v, u] & rule[here].any(0)
                    if not keep.any():
                        ok = False
                        break
                    if keep.sum() < wave[v, u].sum():
                        wave[v, u] = keep
                        stack.append((v, u))
                if not ok:
                    break
            if not ok:
                break
            count = wave.sum(-1)
            if (count == 1).all():
                return wave.argmax(-1)
            p = wave * weights
            total = p.sum(-1)                              # observe lowest entropy cell
            entropy = np.log(total) - (p * log).sum(-1) / total + rng.random((H, W)) * 1e-3
            entropy[count == 1] = 1e9
            y, x = np.unravel_index(entropy.argmin(), (H, W))
            wave[y, x] = np.arange(K) == rng.choice(K, p=p[y, x] / total[y, x])
            stack.append((y, x))
    raise RuntimeError('wavefunction collapse: no solution')


# --- city plan ---------------------------------------------------------------
CROSS, ROAD_X, ROAD_Z, LOW, MID, TOWER = range(6)


def plan(size=15, seed=5):
    rng = np.random.default_rng(seed)
    east = np.array([1, 1, 0, 0, 0, 0], bool)              # road leaves through this side
    south = np.array([1, 0, 1, 0, 0, 0], bool)
    right = east[:, None] == east[None]
    down = south[:, None] == south[None]
    for a, b in ((LOW, TOWER), (TOWER, LOW)):              # skyline steps gradually
        right[a, b] = down[a, b] = False
    for a in (CROSS, ROAD_X, ROAD_Z):                      # no double-width roads
        for b in (CROSS, ROAD_X, ROAD_Z):
            if not (east[a] and east[b]):
                right[a, b] = False
            if not (south[a] and south[b]):
                down[a, b] = False
    right[CROSS, CROSS] = down[CROSS, CROSS] = False
    c = size // 2
    pins = {(c, c): [CROSS], (c - 1, c + 1): [MID], (c - 1, c - 1): [TOWER],
            (c + 1, c - 1): [MID], (c + 1, c + 1): [MID, TOWER]}
    for k in range(size):
        if abs(k - c) in (1, 2):
            pins[(c, k)] = [ROAD_X]
            pins[(k, c)] = [ROAD_Z]
    return collapse((size, size), np.array([.05, .25, .25, 1.0, 1.7, 1.5]), right, down, rng, pins)


# --- facade modules ----------------------------------------------------------
WINDOW, CURTAIN, BALCONY, LOUVRE, FIN, NEON = range(6)


def facade(size=48, seed=11):
    rng = np.random.default_rng(seed)
    K = 6
    right, down = np.ones((K, K), bool), np.ones((K, K), bool)
    right[CURTAIN, [WINDOW, BALCONY]] = right[[WINDOW, BALCONY], CURTAIN] = False   # needs a fin between
    right[LOUVRE, LOUVRE] = right[FIN, FIN] = False
    down[:] = np.eye(K, dtype=bool)                        # columns stay aligned ...
    for a, b in ((WINDOW, BALCONY), (BALCONY, WINDOW), (WINDOW, LOUVRE), (LOUVRE, WINDOW),
                 (CURTAIN, NEON), (NEON, CURTAIN), (FIN, LOUVRE), (LOUVRE, FIN)):
        down[a, b] = True                                  # ... except for these swaps
    down[LOUVRE, LOUVRE] = down[NEON, NEON] = False
    right[NEON, [WINDOW, BALCONY]] = right[[WINDOW, BALCONY], NEON] = False
    return collapse((size, size), np.array([2.0, 3.0, .8, .25, 1.6, .16]), right, down, rng)


if __name__ == '__main__':
    print(plan())
    print(np.bincount(facade().ravel()))
