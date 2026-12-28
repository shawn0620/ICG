"""Camera rig. Position, look-at target, focal length, roll and up-vector are separate non-uniform
Catmull-Rom curves, each with its own key times, so the lens can whip while the body still glides."""
import numpy as np


class Curve:
    def __init__(self, keys, stop=True):
        """keys: (time, values...). stop=True: zero velocity at both ends."""
        k = np.array([np.r_[q[0], np.ravel(q[1:])] for q in keys], 'f8')
        self.t, self.p = k[:, 0], k[:, 1:]
        assert (np.diff(self.t) > 0).all(), self.t
        m = np.zeros_like(self.p)
        if len(k) > 1:
            h = np.diff(self.t)[:, None]; d = np.diff(self.p, axis=0) / h
            m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[1:] + h[:-1])      # three-point Catmull-Rom tangents
            lo = np.minimum(np.abs(d[:-1]), np.abs(d[1:])); lim = np.where(d[:-1] * d[1:] > 0, 2.6 * lo, .9 * lo)
            m[1:-1] = np.clip(m[1:-1], -lim, lim)                               # no overshoot after a hard stop
            if not stop: m[0], m[-1] = d[0], d[-1]
        self.m = m

    def __call__(self, t):
        t = np.clip(t, self.t[0], self.t[-1])
        i = int(np.clip(np.searchsorted(self.t, t) - 1, 0, max(len(self.t) - 2, 0)))
        if len(self.t) == 1: return self.p[0].copy()
        h = self.t[i + 1] - self.t[i]; u = (t - self.t[i]) / h
        return ((2 * u ** 3 - 3 * u ** 2 + 1) * self.p[i] + (u ** 3 - 2 * u ** 2 + u) * h * self.m[i]
                + (3 * u ** 2 - 2 * u ** 3) * self.p[i + 1] + (u ** 3 - u ** 2) * h * self.m[i + 1])


class Rig:
    """One shot. eye/at may add a moving anchor (function of time) to stay relative to a performer."""
    def __init__(self, eye, at, fov, roll=((0, 0.),), up=None, dof=((0, 0.),), focus=None, anchor=None, anchor_at=None, stop=True):
        self.eye, self.at, self.fov, self.roll = Curve(eye, stop), Curve(at, stop), Curve(fov, stop), Curve(roll)
        self.up = Curve(up) if up else None
        self.dof, self.focus, self.anchor, self.anchor_at = Curve(dof), focus, anchor, anchor_at or anchor

    def __call__(self, t):
        e, a = self.eye(t), self.at(t)
        if self.anchor: e = e + self.anchor(t)
        if self.anchor_at: a = a + self.anchor_at(t)
        up = (0, 1, 0)
        if self.up is not None:
            up = self.up(t); up = tuple(up / np.linalg.norm(up))
        return e, a, float(self.fov(t)[0]), float(self.roll(t)[0]), (float(self.dof(t)[0]), self.focus), up
