"""Shared basics for the stickman engine: sizes, easing, keyframe tracks, the camera, outlined shapes, fonts.

World units = pixels of the 1080x1920 frame at zoom 1. Every frame is drawn at SS x size and shrunk (smooth edges).
"""
import math
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "assets" / "fonts" / "Montserrat-900.ttf"
W, H, SS, FPS = 1080, 1920, 2, 30
OUT = 11                    # outline width (world units): thick, cartoon style
INK = (24, 20, 30)
WHITE = (255, 255, 255)
GROUND = 1432               # world y of the standing surface when nothing moves it


# ---- numbers ---------------------------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(u):                # smooth in and out
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def back_out(u, s=2.2):     # overshoots a little, then settles (pops)
    u = clamp(u) - 1
    return 1 + u * u * ((s + 1) * u + s)


def lerp(a, b, u):
    if a is None or b is None or isinstance(a, (bool, str)) or isinstance(b, (bool, str)):
        return b if u >= 0.5 else a
    if isinstance(a, dict):
        return {k: lerp(a.get(k, b.get(k)), b.get(k, a.get(k)), u) for k in set(a) | set(b)}
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, u) for x, y in zip(a, b))
    return a + (b - a) * u


def mix(c1, c2, u):
    return tuple(int(round(x + (y - x) * clamp(u))) for x, y in zip(c1, c2))


def col(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c)


def shade(c, k):            # k < 1 darker, k > 1 lighter
    c = col(c)
    return tuple(int(clamp(v * k if k <= 1 else v + (255 - v) * (k - 1), 0, 255)) for v in c)


def noise(x, seed=0.0):     # smooth wobble in about -1..1
    return (math.sin(x * 1.0 + seed * 1.7) * 0.5 + math.sin(x * 2.31 + seed * 3.1) * 0.3
            + math.sin(x * 5.73 + seed * 0.7) * 0.2)


def hashf(i, seed=0):       # repeatable pseudo-random 0..1
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return x - math.floor(x)


# ---- keyframes -------------------------------------------------------------------------------------------
class Track:
    """[(time, {fields})] -> eased values at any time. Later keys inherit fields they don't set."""

    def __init__(self, keys, default=None):
        state, self.keys = dict(default or {}), []
        for t, v in sorted(keys, key=lambda k: k[0]):
            state = {**state, **v}
            self.keys.append((t, dict(state)))
        if not self.keys:
            self.keys = [(0.0, dict(state))]

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, a), (t1, b) in zip(ks, ks[1:]):
            if t < t1:
                return lerp(a, b, ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0)
        return ks[-1][1]


class Steps:
    """[(time, value)] -> (value, seconds since it started, previous value)."""

    def __init__(self, keys, default=None):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.default = default

    def at(self, t):
        cur, since, prev, first = self.default, t, None, True
        for kt, v in self.keys:
            if t >= kt:
                prev, cur, since = (None if first else cur), v, t - kt
                first = False
        return cur, since, prev


# ---- camera ----------------------------------------------------------------------------------------------
class Cam:
    """cx, cy = world point at the frame centre, z = zoom. layer(par) = a slower camera for far-away layers."""

    def __init__(self, cx, cy, z, par=1.0):
        self.raw = (cx, cy, z)
        self.par = par
        self.cx, self.cy, self.z = 540 + (cx - 540) * par, 960 + (cy - 960) * par, 1 + (z - 1) * par

    def layer(self, par):
        return Cam(*self.raw, par)

    def p(self, x, y):
        return ((x - self.cx) * self.z + 540) * SS, ((y - self.cy) * self.z + 960) * SS

    def screen(self, x, y):     # 1x screen pixels
        a, b = self.p(x, y)
        return a / SS, b / SS

    def l(self, v):
        return max(1.0, v * self.z * SS)

    def w(self, v):
        return max(1, int(round(v * self.z * SS)))

    def box(self, x0, y0, x1, y1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]) + 0.01, max(a[1], b[1]) + 0.01]


# ---- outlined shapes (all take world coordinates) --------------------------------------------------------
def circ(d, c, x, y, r, fill, line=INK, w=OUT):
    d.ellipse(c.box(x - r, y - r, x + r, y + r), fill=fill, outline=line, width=c.w(w) if line else 0)


def oval(d, c, x, y, rx, ry, fill, line=INK, w=OUT):
    d.ellipse(c.box(x - rx, y - ry, x + rx, y + ry), fill=fill, outline=line, width=c.w(w) if line else 0)


def poly(d, c, pts, fill, line=INK, w=OUT):
    d.polygon([c.p(*p) for p in pts], fill=fill, outline=line, width=c.w(w) if line else 0)


def rrect(d, c, x0, y0, x1, y1, r, fill, line=INK, w=OUT):
    d.rounded_rectangle(c.box(x0, y0, x1, y1), radius=c.l(r), fill=fill, outline=line, width=c.w(w) if line else 0)


def stick(d, c, pts, width, fill=INK, line=None, lw=6):
    """A thick line with round ends and joints; `line` adds a dark outline around a coloured stick."""
    sp = [c.p(*p) for p in pts]
    for colr, wd in (((line, width + 2 * lw),) if line else ()) + ((fill, width),):
        d.line(sp, fill=colr, width=c.w(wd), joint="curve")
        r = c.l(wd) / 2
        for x, y in (sp[0], sp[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=colr)


def arc(d, c, x, y, rx, ry, a0, a1, fill=INK, w=8):
    d.arc(c.box(x - rx, y - ry, x + rx, y + ry), a0, a1, fill=fill, width=c.w(w))


def bezier(p0, p1, p2, n=16):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in [i / n for i in range(n + 1)]]


def gradient(d, top, bottom, y0=0, y1=H * SS, x0=0, x1=W * SS, step=12):
    y0, y1 = int(y0), int(y1)
    for y in range(y0, y1, step):
        d.rectangle([x0, y, x1, y + step], fill=mix(top, bottom, (y - y0) / max(1, y1 - y0)))


@lru_cache(maxsize=64)
def font(px):
    return ImageFont.truetype(str(FONT), int(px))
