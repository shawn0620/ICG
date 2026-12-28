"""Open Image Denoise on the GPU (falls back to the CPU device)."""
import numpy as np
from pyoidn.device import Device
from pyoidn.buffer import Buffer
from pyoidn.filter import Filter, OIDN_FORMAT_FLOAT3


class Denoiser:
    def __init__(self, w, h):
        kind = 3 if Device.is_cuda_available() else 1
        self.dev = Device(kind); self.dev.commit(); self.kind = kind; self.n = w * h * 12; self.shape = h, w, 3
        self.buf = {k: Buffer(self.dev, self.n) for k in ('color', 'albedo', 'normal', 'output')}
        mk = lambda: Filter(self.dev, 'RT')
        self.pre = []
        for k in ('albedo', 'normal'):                       # clean the guides first, then trust them
            f = mk(); f.set_image(k, self.buf[k], OIDN_FORMAT_FLOAT3, w, h); f.set_image('output', self.buf[k], OIDN_FORMAT_FLOAT3, w, h); f.commit(); self.pre.append(f)
        f = self.main = mk()
        for k in ('color', 'albedo', 'normal', 'output'): f.set_image(k, self.buf[k], OIDN_FORMAT_FLOAT3, w, h)
        f.set_bool('hdr', True); f.set_bool('cleanAux', True); f.commit(); self.out = np.empty(self.shape, 'f4')

    def __call__(self, c, a, n):
        for k, x in (('color', c), ('albedo', a), ('normal', n)): self.buf[k].write(0, self.n, memoryview(np.ascontiguousarray(x, 'f4')).cast('B'))
        for f in self.pre: f.execute()
        self.main.execute(); e = self.dev.get_error()
        if e: raise RuntimeError(e)
        self.buf['output'].read(0, self.n, memoryview(self.out).cast('B')); return self.out
