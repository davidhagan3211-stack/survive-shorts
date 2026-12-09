"""Street / sinkhole props for the cut-out method (Channel 2, ep25 "the ground under your street", 2026-12-08).

Same conventions as plane_props / sea_props: draw with an ImageDraw `d`, a world->pixel transform `T` and k = pixels per
world unit; flat cartoon fills with the puppet's ink outline. Additions only (nothing in the other libraries changes).
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade
from plane_props import _poly, _rt


def ragged(cx, cy, rx, ry, seed=0, n=56, jit=0.10):
    """An irregular, hand-torn ellipse outline (hole edges, soil blobs)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        j = 1 + jit * (h01(i, seed) * 2 - 1) + jit * 0.5 * math.sin(a * 5 + seed)
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a)))
    return pts


def crack(d, T, k, pts, u, w=7, col=(30, 22, 24, 255)):
    """A crack drawn along the polyline `pts`, grown to the fraction u (0..1) of its length."""
    if u <= 0:
        return
    seglen = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(seglen) * min(1.0, u)
    out = [pts[0]]
    acc = 0.0
    for (a, b), L in zip(zip(pts, pts[1:]), seglen):
        if acc + L <= total:
            out.append(b); acc += L
        else:
            f = (total - acc) / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)); break
    q = [T(p) for p in out]
    if len(q) > 1:
        d.line(q, fill=col, width=max(1, int(w * k)), joint="curve")
        d.line(q, fill=(10, 8, 10, 255), width=max(1, int(w * 0.45 * k)), joint="curve")


def mug(d, T, k, x, y, ang=0.0, s=1.0, col=(240, 240, 236), steam=0.0, t=0.0):
    pts = _rt([(x - 30 * s, y - 34 * s), (x + 30 * s, y - 34 * s), (x + 25 * s, y + 34 * s), (x - 25 * s, y + 34 * s)], x, y, ang)
    _poly(d, T, pts, col, k, ow=4)
    hd = _rt([(x + 28 * s, y - 16 * s), (x + 52 * s, y - 10 * s), (x + 50 * s, y + 14 * s), (x + 26 * s, y + 14 * s)], x, y, ang)
    d.line([T(p) for p in hd], fill=INK, width=max(2, int(6 * k * s)), joint="curve")
    if steam > 0:
        for i in range(2):
            sx = x - 10 * s + 20 * s * i
            q = [T((sx + 8 * math.sin(t * 3 + i + j), y - 44 * s - j * 18 * s)) for j in range(4)]
            d.line(q, fill=(255, 255, 255, int(150 * steam)), width=max(2, int(5 * k * s)), joint="curve")


def watering_can(d, T, k, x, y, ang=0.0, s=1.0, tip=0.0):
    pts = _rt([(x - 40 * s, y - 30 * s), (x + 36 * s, y - 30 * s), (x + 36 * s, y + 34 * s), (x - 40 * s, y + 34 * s)], x, y, ang)
    _poly(d, T, pts, (70, 160, 90), k, ow=4)
    sp_ = _rt([(x + 36 * s, y + 10 * s), (x + 100 * s, y - 40 * s), (x + 108 * s, y - 28 * s), (x + 36 * s, y + 28 * s)], x, y, ang)
    _poly(d, T, sp_, (60, 140, 80), k, ow=4)
    if tip > 0:
        for i in range(5):
            u = (tip * 3 + i * 0.2) % 1
            c = T((x + 106 * s + 40 * u, y - 34 * s + 160 * u * u))
            r = 5 * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(170, 210, 255, 200))


def car_side(d, T, k, x, y, s=1.0, col=(70, 120, 190), facing=1, tilt=0.0, sporty=False, t=0.0):
    """A generic parked car / glossy sports car seen from the side; (x, y) = ground under the middle; tilt in degrees."""
    f = facing
    def X(a): return x + a * s * f
    def Y(b): return y - b * s
    if sporty:
        body = [(X(-230), Y(30)), (X(-230), Y(78)), (X(-120), Y(96)), (X(-30), Y(150)), (X(90), Y(150)), (X(170), Y(100)), (X(235), Y(84)), (X(240), Y(30))]
        win = [(X(-20), Y(104)), (X(-8), Y(140)), (X(84), Y(140)), (X(140), Y(104))]
    else:
        body = [(X(-220), Y(34)), (X(-220), Y(100)), (X(-150), Y(108)), (X(-100), Y(178)), (X(60), Y(178)), (X(120), Y(110)), (X(215), Y(100)), (X(222), Y(34))]
        win = [(X(-90), Y(112)), (X(-60), Y(166)), (X(50), Y(166)), (X(96), Y(112))]
    body = _rt(body, x, y, tilt * f); win = _rt(win, x, y, tilt * f)
    _poly(d, T, body, col, k, ow=5)
    _poly(d, T, win, (170, 214, 240), k, ow=4)
    d.line([T(body[2]), T(body[3])], fill=shade(col, 1.3) + (255,), width=max(2, int(6 * k * s)))
    for wx in (-130, 140):
        c = T(_rt([(X(wx), Y(34))], x, y, tilt * f)[0]); r = 38 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(28, 28, 32), outline=INK, width=max(1, int(4 * k)))
        r2 = r * 0.45
        d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(190, 190, 198))
    lamp = T(_rt([(X(222), Y(76))], x, y, tilt * f)[0]); r = 9 * s * k
    d.ellipse((lamp[0] - r, lamp[1] - r, lamp[0] + r, lamp[1] + r), fill=(255, 240, 160))


def bus_side(d, T, k, x, y, s=1.0, facing=1, tilt=0.0, col=(240, 170, 40)):
    """A cartoon Guatemalan-style bus: bright body, a row of windows, a stripe."""
    f = facing
    def X(a): return x + a * s * f
    def Y(b): return y - b * s
    body = _rt([(X(-300), Y(50)), (X(-300), Y(260)), (X(250), Y(260)), (X(330), Y(190)), (X(335), Y(50))], x, y, tilt * f)
    _poly(d, T, body, col, k, ow=6)
    for i in range(6):
        wx = -270 + i * 84
        _poly(d, T, _rt([(X(wx), Y(200)), (X(wx + 66), Y(200)), (X(wx + 66), Y(120)), (X(wx), Y(120))], x, y, tilt * f), (160, 205, 235), k, ow=4)
    _poly(d, T, _rt([(X(-300), Y(100)), (X(335), Y(100)), (X(335), Y(80)), (X(-300), Y(80))], x, y, tilt * f), (200, 50, 50), k, ow=3)
    for wx in (-190, 210):
        c = T(_rt([(X(wx), Y(50))], x, y, tilt * f)[0]); r = 50 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(28, 28, 32), outline=INK, width=max(1, int(4 * k)))
        r2 = r * 0.4
        d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(190, 190, 198))


def umbrella(d, T, k, x, y, s=1.0, col=(220, 60, 70), ang=0.0):
    """Open umbrella; (x, y) = the handle's top, canopy above."""
    top = _rt([(x - 120 * s, y - 120 * s), (x - 60 * s, y - 175 * s), (x + 60 * s, y - 175 * s), (x + 120 * s, y - 120 * s),
              (x + 60 * s, y - 135 * s), (x, y - 120 * s), (x - 60 * s, y - 135 * s)], x, y, ang)
    d.line([T((x, y)), T(_rt([(x, y - 130 * s)], x, y, ang)[0])], fill=INK, width=max(2, int(6 * k * s)))
    _poly(d, T, top, col, k, ow=5)


def hardhat(d, T, k, x, y, s=1.0, ang=0.0, col=(250, 205, 40)):
    pts = _rt([(x - 46 * s, y), (x - 38 * s, y - 34 * s), (x, y - 50 * s), (x + 38 * s, y - 34 * s), (x + 46 * s, y), (x + 62 * s, y + 4 * s), (x - 62 * s, y + 4 * s)], x, y, ang)
    _poly(d, T, pts, col, k, ow=4)


def street_clock(d, T, k, x, y_base, hours=0.0, s=1.0):
    """A pole clock (post + round face): hours is the hour hand position (12 = full lap)."""
    d.line([T((x, y_base)), T((x, y_base - 330 * s))], fill=INK, width=max(3, int(16 * k * s)))
    d.line([T((x, y_base)), T((x, y_base - 330 * s))], fill=(60, 66, 80, 255), width=max(2, int(9 * k * s)))
    c = T((x, y_base - 400 * s)); r = 78 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(250, 248, 240), outline=INK, width=max(2, int(6 * k * s)))
    for i in range(12):
        a = i * math.pi / 6
        d.line([(c[0] + math.sin(a) * r * 0.8, c[1] - math.cos(a) * r * 0.8), (c[0] + math.sin(a) * r * 0.92, c[1] - math.cos(a) * r * 0.92)],
               fill=INK, width=max(1, int(3 * k * s)))
    for L, w, ang in ((0.6, 7, hours / 12 * 2 * math.pi), (0.85, 4, hours * 2 * math.pi)):
        d.line([c, (c[0] + math.sin(ang) * r * L, c[1] - math.cos(ang) * r * L)], fill=INK, width=max(2, int(w * k * s)))


def dust(lay, cam, x, y, r, a, col=(190, 160, 120), blur=14):
    """A soft dust puff; the blur is done on a small crop so it stays cheap."""
    c = cam.T((x, y)); R = r * cam.k
    if R < 2 or a <= 0:
        return
    box = int(R * 1.9)
    pf = Image.new("RGBA", (2 * box, 2 * box), (0, 0, 0, 0))
    dd = ImageDraw.Draw(pf)
    for i in range(5):
        ox = (h01(i, int(x) % 7) - 0.5) * R * 0.9; oy = (h01(i, 5 + int(y) % 5) - 0.5) * R * 0.5
        rr = R * (0.45 + 0.3 * h01(i, 3))
        dd.ellipse((box + ox - rr, box + oy - rr * 0.8, box + ox + rr, box + oy + rr * 0.8), fill=col + (int(170 * min(1, a)),))
    lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(blur * cam.k * 2)), (int(c[0] - box), int(c[1] - box)))


def rain_overlay(fr, t, amount=1.0, wind=0.25, seed=0, col=(215, 225, 245)):
    """Slanted rain streaks drawn straight on the frame (frame pixels)."""
    W, H = fr.size
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    for i in range(int(190 * amount)):
        x0 = (h01(i, 1 + seed) * (W + 400) + t * 140 * wind) % (W + 400) - 200
        y0 = (h01(i, 2 + seed) * (H + 500) + t * 2600 * (0.7 + 0.5 * h01(i, 3))) % (H + 500) - 250
        L = 60 + 90 * h01(i, 4)
        dd.line([(x0, y0), (x0 - L * wind, y0 + L)], fill=col + (int(80 + 100 * h01(i, 5)),), width=2 + int(2 * h01(i, 6)))
    fr.alpha_composite(ov)


def pebble(d, T, k, x, y, r=14, col=(120, 112, 104)):
    c = T((x, y)); R = r * k
    d.ellipse((c[0] - R, c[1] - R * 0.8, c[0] + R, c[1] + R * 0.8), fill=col + (255,), outline=INK, width=max(1, int(3 * k)))


def swirl(d, T, k, x, y, rx, ry, t, col=(190, 215, 235)):
    """Water draining: a spiral of rings pulled towards (x, y)."""
    for j in range(4):
        u = ((t * 0.9) + j / 4) % 1.0
        a = (1 - u)
        r_x, r_y = rx * a, ry * a
        a0, b0 = T((x - r_x, y - r_y)), T((x + r_x, y + r_y))
        d.arc((a0[0], a0[1], b0[0], b0[1]), start=(t * 220 + j * 90) % 360, end=(t * 220 + j * 90 + 240) % 360, fill=col + (220,), width=max(2, int(6 * k)))
