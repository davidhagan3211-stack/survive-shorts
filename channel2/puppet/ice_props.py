"""Cold-world props for Channel 2 ep37 (-89 C at Vostok), drawn in code, additions only (2026-12-09).

Same conventions as sea_props / plane_props: d = ImageDraw on a layer, T = world -> layer px, k = layer px per world px.
Functions that need a camera take `cam` (anything with .T(world)->layer px, .k, .S(world)->frame px, .x0 .y0 .vw .vh).
"""
import math

from PIL import Image, ImageDraw, ImageFilter

import rig
from props import h01, font, shade
import plane_props as pp

INK = rig.INK
ICE = (232, 244, 255)
ICE_DK = (170, 205, 236)


def _poly(d, T, pts, fill, k, ow=5, outline=True):
    pp._poly(d, T, pts, fill, k, ow=ow, outline=outline)


class _D:
    """ImageDraw wrapper that accepts two corner points in any order (rotated props flip the corners)."""
    def __init__(self, d):
        self.d = d

    def _n(self, xy):
        if len(xy) == 2 and isinstance(xy[0], (tuple, list)):
            a, b = xy
            return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]) + 0.01, max(a[1], b[1]) + 0.01]
        return xy

    def ellipse(self, xy, **kw):
        return self.d.ellipse(self._n(xy), **kw)

    def rectangle(self, xy, **kw):
        return self.d.rectangle(self._n(xy), **kw)

    def rounded_rectangle(self, xy, **kw):
        return self.d.rounded_rectangle(self._n(xy), **kw)

    def __getattr__(self, n):
        return getattr(self.d, n)


def rrect(x0, y0, x1, y1, r, n=5):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def world_text(lay, cam, xy, text, size, fill=(255, 255, 255), stroke=INK, sw=None, rot=0.0):
    """Text that lives in the world (size in world units), centred on xy."""
    px = max(8, int(size * cam.k))
    f = font(px)
    sw = sw if sw is not None else max(2, int(px * 0.12))
    if rot:
        w = int(f.getlength(text) + 4 * sw + 20); h = int(px * 1.6)
        tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((w / 2, h / 2), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor="mm")
        tmp = tmp.rotate(rot, expand=True, resample=Image.BICUBIC)
        c = cam.T(xy)
        lay.alpha_composite(tmp, (int(c[0] - tmp.width / 2), int(c[1] - tmp.height / 2)))
        return
    c = cam.T(xy)
    ImageDraw.Draw(lay).text(c, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor="mm")


def radial_glow(size, centre, r, col=(255, 190, 90), strength=0.5, squash=1.0):
    lay = Image.new("RGBA", size, tuple(col) + (0,))
    d = ImageDraw.Draw(lay)
    for i in range(12, 0, -1):
        rr = r * i / 12
        d.ellipse((centre[0] - rr, centre[1] - rr * squash, centre[0] + rr, centre[1] + rr * squash), fill=col + (int(255 * strength / 12),))
    return lay.filter(ImageFilter.GaussianBlur(max(4, r * 0.06)))


# ------------------------------------------------------------------ sparkles, snow, breath
def sparkle(d, c, r, col=(255, 255, 255, 255), edge=None):
    """A four-point glint; edge = an outline colour so it still reads on a pale sky."""
    for rr0, cc in (((r * 1.28, edge),) if edge else ()) + ((r, col),):
        pts = []
        for i in range(8):
            a = i * math.pi / 4
            rr = rr0 if i % 2 == 0 else rr0 * 0.26
            pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
        d.polygon(pts, fill=cc)


def diamond_dust(lay, cam, t, n=60, seed=0, wind=(30, 50), size=10, alpha=210):
    """Glittering ice crystals drifting through the view (screen-anchored, twinkling)."""
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(n):
        x = cam.x0 + ((h01(i, seed + 1) * cam.vw + t * wind[0] * (0.5 + h01(i, seed + 4))) % cam.vw)
        y = cam.y0 + ((h01(i, seed + 2) * cam.vh + t * wind[1] * (0.5 + h01(i, seed + 5))) % cam.vh)
        tw = 0.5 + 0.5 * math.sin(t * (3 + 4 * h01(i, seed + 3)) + i * 1.7)
        r = size * (0.5 + h01(i, seed + 6)) * cam.k * (0.5 + 0.7 * tw)
        sparkle(d, cam.T((x, y)), r, (255, 255, 255, int(alpha * (0.35 + 0.65 * tw))))


def blow_snow(lay, cam, t, y0, y1, n=40, speed=1100, alpha=120, seed=0, length=240, direction=1):
    """Low wind-blown snow streaks racing across the view."""
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(n):
        sp_ = speed * (0.6 + 0.8 * h01(i, seed + 2))
        x = cam.x0 + ((h01(i, seed + 1) * (cam.vw + 800) + direction * t * sp_) % (cam.vw + 800)) - 400
        y = y0 + (y1 - y0) * h01(i, seed + 3)
        L = length * (0.4 + h01(i, seed + 4))
        d.line([cam.T((x, y)), cam.T((x - direction * L, y + 8 * h01(i, seed + 5)))], fill=(255, 255, 255, int(alpha * (0.5 + 0.5 * h01(i, seed + 6)))),
               width=max(1, int((5 + 6 * h01(i, seed + 7)) * cam.k)))


def breath(lay, cam, mouth, t, amount, dirx=1, frozen=0.0, size=1.0, seed=0, t_start=None):
    """Exhaled breath: soft white puffs that drift off the mouth; with frozen > 0 they glitter and shed falling sparkles."""
    if amount <= 0:
        return
    for j in range(4):
        u = ((t * 0.9 + j / 4) % 1)
        c = cam.T((mouth[0] + dirx * (30 + 190 * u) * size, mouth[1] - (20 + 90 * u) * size)); r = (26 + 70 * u) * size * cam.k
        pf = Image.new("RGBA", lay.size, (238, 247, 255, 0))
        ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.7, c[0] + r, c[1] + r * 0.7), fill=(238, 247, 255, int(165 * (1 - u) * amount)))
        lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(max(9, r * 0.45))))
    if frozen > 0:
        d = ImageDraw.Draw(lay, "RGBA")
        for i in range(int(26 * frozen)):
            u = ((t * 0.8 + h01(i, seed + 1)) % 1)
            x = mouth[0] + dirx * (60 + 240 * u * (0.5 + h01(i, seed + 2))) * size
            y = mouth[1] - 30 * size + (h01(i, seed + 3) - 0.5) * 100 * size + 420 * u * u * size
            tw = 0.5 + 0.5 * math.sin(t * 9 + i * 2.3)
            sparkle(d, cam.T((x, y)), (9 + 9 * h01(i, seed + 4)) * size * cam.k * (0.6 + 0.6 * tw), (255, 255, 255, int(240 * (1 - u * 0.6) * amount)))


def frost_clumps(lay, cam, p, s, amount, seed=0):
    """Frost / snow clumps on the hero's hood, shoulders and chest (amount 0..1)."""
    if amount <= 0:
        return
    d = ImageDraw.Draw(lay, "RGBA")
    spots = [(-100, -300), (10, -380), (110, -300), (-60, -250), (60, -176), (-40, -150), (30, -100), (-20, -40), (60, -20), (-70, -120)]
    for i, q in enumerate(spots):
        if h01(i, seed) > amount * 1.15:
            continue
        w = rig.world_point(p, s, (q[0] + 8 * h01(i, 2), q[1]))
        c = cam.T(w); r = (16 + 14 * h01(i, 3)) * s * cam.k
        d.ellipse((c[0] - r, c[1] - r * 0.6, c[0] + r, c[1] + r * 0.6), fill=(248, 252, 255, 235))
        sparkle(d, (c[0] + r * 0.5, c[1] - r * 0.5), r * 0.8, (255, 255, 255, 255))


def frost_edges(fr, amount, t=0.0, seed=0):
    """Frost creeping in from the edges of the frame (RGBA frame, in place)."""
    if amount <= 0:
        return fr
    W, H = fr.size
    ov = Image.new("RGBA", (W, H), (232, 244, 255, 0))
    d = ImageDraw.Draw(ov)
    for i in range(int(60 * amount) + 6):
        edge = i % 4
        u = h01(i, seed + 1)
        r = (50 + 110 * h01(i, seed + 2)) * (0.4 + amount)
        x = W * u if edge < 2 else (0 if edge == 2 else W)
        y = (0 if edge == 0 else H) if edge < 2 else H * u
        d.ellipse((x - r, y - r, x + r, y + r), fill=(232, 244, 255, int(150 * amount)))
    ov = ov.filter(ImageFilter.GaussianBlur(28))
    fr.alpha_composite(ov)
    return fr


# ------------------------------------------------------------------ objects
def mug(d, T, k, x, y, ang=0.0, s=1.0, steam=0.0, t=0.0, full=True):
    """A tin camping mug (x, y = centre of the base). steam 0..1."""
    w, h = 62 * s, 86 * s
    pts = [(-w / 2, -h), (w / 2, -h), (w * 0.44, 0), (-w * 0.44, 0)]
    def R(q):
        a = math.radians(ang); c, sn = math.cos(a), math.sin(a)
        return (x + q[0] * c - q[1] * sn, y + q[0] * sn + q[1] * c)
    hp = [(w * 0.46, -h * 0.8), (w * 0.9, -h * 0.74), (w * 0.88, -h * 0.28), (w * 0.4, -h * 0.2)]
    d.line([T(R(q)) for q in hp], fill=INK, width=max(1, int(16 * s * k)), joint="curve")
    d.line([T(R(q)) for q in hp], fill=(214, 70, 52), width=max(1, int(7 * s * k)), joint="curve")
    _poly(d, T, [R(q) for q in pts], (232, 86, 62), k, ow=5)
    _poly(d, T, [R((-w / 2, -h)), R((w / 2, -h)), R((w / 2, -h + 14 * s)), R((-w / 2, -h + 14 * s))], (250, 250, 250), k, ow=3)
    if full:
        d.polygon([T(R(q)) for q in [(-w * 0.4, -h + 3 * s), (w * 0.4, -h + 3 * s), (w * 0.38, -h + 12 * s), (-w * 0.38, -h + 12 * s)]], fill=(250, 190, 90))
    for i in range(3):
        if steam > 0:
            pts2 = []
            for j in range(10):
                u = j / 9
                pts2.append(R((-w * 0.25 + i * w * 0.25 + 12 * s * math.sin(t * 4 + i * 2 + u * 6), -h - 10 * s - 110 * s * u * steam)))
            d.line([T(q) for q in pts2], fill=(255, 255, 255, int(190 * steam)), width=max(1, int(8 * s * k)), joint="curve")


def water_stream(lay, cam, path, t0, t, dur, freeze=0.0, n=34, s=1.0):
    """Boiling water flung along path(f) -> world point, f 0..1 over dur seconds; drops leave from t0 on.
    freeze 0..1 turns the drops into white crystals; steam trails the liquid."""
    d = ImageDraw.Draw(lay, "RGBA")
    pts = []
    for i in range(n):
        f = (t - (t0 + i * 0.03)) / dur
        if 0 <= f <= 1:
            pts.append(cam.T(path(f)))
    if freeze < 0.9:                                                            # steam rising off the hot water
        for j, c0 in enumerate(pts[::3]):
            rr = (34 + 3 * j) * s * 0.7 * cam.k * 0.5
            d.ellipse((c0[0] - rr, c0[1] - rr * 2.2, c0[0] + rr, c0[1] - rr * 0.2), fill=(255, 255, 255, 46))
    if len(pts) > 2 and freeze < 0.5:                                           # the thrown water as one fat, steaming ribbon
        w = max(2, int(13 * s * cam.k * (1 - freeze)))
        d.line(pts, fill=(30, 80, 170, 255), width=w + int(8 * cam.k), joint="curve")
        d.line(pts, fill=(120, 190, 252, 255), width=w, joint="curve")
        d.line(pts, fill=(220, 240, 255, 255), width=max(1, w // 4), joint="curve")
    for i in range(n):
        ti = t0 + i * 0.03
        f = (t - ti) / dur
        if f < 0 or f > 1:
            continue
        x, y = path(f)
        x += 40 * (h01(i, 5) - 0.5) * f * 2; y += 40 * (h01(i, 6) - 0.5) * f * 2
        r = (11 + 7 * h01(i, 4)) * s * cam.k
        c = cam.T((x, y))
        if freeze > 0.35:
            sparkle(d, c, r * 1.6, (255, 255, 255, 250), edge=(90, 140, 210, 255))
        else:
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(110, 185, 250, 250), outline=(30, 80, 170, 255), width=max(2, int(4 * cam.k)))


def ice_burst(lay, cam, x, y, u, s=1.0, seed=0):
    """The boiling water bursting into an ice-crystal cloud: flash, radiating crystals, a billowing cloud, then falling sparkle (u 0..1)."""
    if u < 0:
        return
    d = ImageDraw.Draw(lay, "RGBA")
    grow = min(1.0, u / 0.35)
    cl = Image.new("RGBA", lay.size, (255, 255, 255, 0))
    cd = ImageDraw.Draw(cl)
    for i in range(26):
        a = 2 * math.pi * h01(i, seed + 1)
        rr = (50 + 250 * h01(i, seed + 2)) * s * (0.25 + 0.75 * grow) + 60 * s * u
        px, py = x + math.cos(a) * rr * 1.25, y + math.sin(a) * rr * 0.8 + 200 * s * u * u
        r = (70 + 90 * h01(i, seed + 3)) * s * cam.k * (0.5 + 0.7 * grow)
        c = cam.T((px, py))
        fade = 1.0 if u < 0.55 else max(0.0, 1 - (u - 0.55) / 0.45)
        cd.ellipse((c[0] - r, c[1] - r * 0.8, c[0] + r, c[1] + r * 0.8), fill=(255, 255, 255, int(215 * fade)))
    lay.alpha_composite(cl.filter(ImageFilter.GaussianBlur(10)))
    if u < 0.12:
        fc = cam.T((x, y)); fr_ = 260 * s * cam.k * (1 - u / 0.12) * 0.9 + 40
        sparkle(d, fc, fr_, (255, 255, 255, 255), edge=(255, 230, 150, 255))
    for i in range(70):
        a = 2 * math.pi * h01(i, seed + 7)
        sp_ = (260 + 640 * h01(i, seed + 8)) * s
        tt = u * 1.6
        px = x + math.cos(a) * sp_ * min(tt, 0.7) * 1.0
        py = y + math.sin(a) * sp_ * min(tt, 0.7) * 0.75 + 520 * s * max(0.0, tt - 0.35) ** 2
        fade = 1.0 if u < 0.7 else max(0.0, 1 - (u - 0.7) / 0.3)
        tw = 0.5 + 0.5 * math.sin(u * 28 + i)
        r = (10 + 14 * h01(i, seed + 9)) * s * cam.k * (0.6 + 0.6 * tw)
        sparkle(d, cam.T((px, py)), r, (255, 255, 255, int(255 * fade)), edge=(110, 160, 225, int(255 * fade)))


def thermometer(lay, cam, x, y, h, val, lo=-100.0, hi=20.0, label=True, s=1.0, mark=None, lx=150):
    """A big red-spirit thermometer standing on (x, y). val in C. A painted prop with the reading beside it."""
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    w = 52 * s
    _poly(d, T, rrect(x - w / 2, y - h, x + w / 2, y, w * 0.45), (246, 246, 240), k, ow=5)
    tube = (x - 10 * s, y - h + 46 * s, x + 10 * s, y - 60 * s)
    d.rounded_rectangle([T((tube[0], tube[1])), T((tube[2], tube[3]))], radius=int(10 * s * k), fill=(210, 220, 230))
    u = max(0.0, min(1.0, (val - lo) / (hi - lo)))
    top = tube[3] - (tube[3] - tube[1]) * u
    d.rounded_rectangle([T((tube[0] + 2 * s, top)), T((tube[2] - 2 * s, tube[3] + 4))], radius=int(8 * s * k), fill=(228, 40, 50))
    c = T((x, y - 40 * s)); r = 26 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(228, 40, 50), outline=INK, width=max(1, int(4 * k)))
    for i in range(13):
        yy = tube[3] - (tube[3] - tube[1]) * i / 12
        d.line([T((x + 14 * s, yy)), T((x + (26 if i % 2 == 0 else 20) * s, yy))], fill=INK, width=max(1, int(3 * k)))
    if label:
        world_text(lay, cam, (x + lx * s, top - 20 * s), f"{val:.1f}°C".replace("-", "−"), 54 * s, fill=(255, 255, 255), stroke=(20, 40, 90))
    if mark is not None:
        mu = (mark - lo) / (hi - lo)
        yy = tube[3] - (tube[3] - tube[1]) * mu
        d.line([T((x - 40 * s, yy)), T((x + 40 * s, yy))], fill=(40, 120, 255, 255), width=max(1, int(5 * k)))


def stevenson(lay, cam, x, y, s=1.0):
    """A Stevenson screen: a white louvred box on four legs (the weather station's instrument shelter). y = ground."""
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    for lx in (-44, 44):
        d.line([T((x + lx * s, y - 60 * s)), T((x + lx * 1.15 * s, y))], fill=INK, width=max(1, int(10 * s * k)))
        d.line([T((x + lx * s, y - 60 * s)), T((x + lx * 1.15 * s, y))], fill=(240, 240, 240), width=max(1, int(5 * s * k)))
    _poly(d, T, [(x - 60 * s, y - 150 * s), (x + 60 * s, y - 150 * s), (x + 56 * s, y - 60 * s), (x - 56 * s, y - 60 * s)], (250, 250, 246), k, ow=4)
    for i in range(5):
        yy = y - 140 * s + i * 16 * s
        d.line([T((x - 54 * s, yy)), T((x + 54 * s, yy + 4 * s))], fill=(180, 190, 205), width=max(1, int(4 * s * k)))
    _poly(d, T, [(x - 70 * s, y - 150 * s), (x + 70 * s, y - 150 * s), (x + 62 * s, y - 170 * s), (x - 62 * s, y - 170 * s)], (255, 255, 255), k, ow=4)


# ------------------------------------------------------------------ the phone (big, with a screen that acts)
def phone_big(lay, cam, x, y, s=1.0, ang=0.0, mode="battery", u=1.0, t=0.0, frost=0.0):
    """A phone with a screen that acts. (x, y) = centre. s: world scale (1.0 = 360 tall).
    modes: battery (icon at level u: green -> red -> empty), dead (black, tiny empty icon), empty (red 'empty' icon),
    sleep (a sleeping face), yawn (the face wakes and yawns, u = 0..1), awake (a smiling lock-screen face + 100%)."""
    W, Hh = 190 * s, 360 * s
    d = _D(ImageDraw.Draw(lay, "RGBA"))
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    R = lambda q: (x + q[0] * ca - q[1] * sa, y + q[0] * sa + q[1] * ca)      # noqa: E731
    T, k = cam.T, cam.k
    _poly(d, T, [R(q) for q in rrect(-W / 2, -Hh / 2, W / 2, Hh / 2, 34 * s)], (36, 38, 46), k, ow=8)
    sw, sh = W - 26 * s, Hh - 40 * s
    scr = [R(q) for q in rrect(-sw / 2, -sh / 2, sw / 2, sh / 2, 20 * s)]
    bgc = {"battery": (24, 28, 38), "dead": (8, 8, 10), "empty": (14, 10, 12), "sleep": (30, 40, 84), "yawn": (60, 78, 150), "awake": (255, 214, 120)}[mode]
    if mode in ("yawn", "awake"):
        bgc = tuple(int(c) for c in (lambda a_, b_, v: [a_[i] + (b_[i] - a_[i]) * v for i in range(3)])((30, 40, 84), (255, 214, 120), u if mode == "yawn" else 1))
    d.polygon([T(q) for q in scr], fill=bgc)
    cx, cy = 0, 0
    if mode in ("battery", "empty", "dead"):
        lvl = u if mode == "battery" else (0.04 if mode == "empty" else 0.0)
        col = (70, 220, 110) if lvl > 0.5 else ((250, 190, 40) if lvl > 0.2 else (240, 60, 60))
        bw, bh = 110 * s, 54 * s
        if mode != "dead" or int(t * 2) % 2 == 0:
            body = [R(q) for q in rrect(-bw / 2, -bh / 2, bw / 2, bh / 2, 10 * s)]
            d.line([T(q) for q in body + [body[0]]], fill=(240, 244, 250), width=max(1, int(6 * s * k)), joint="curve")
            d.rectangle([T(R((bw / 2 + 4 * s, -10 * s))), T(R((bw / 2 + 14 * s, 10 * s)))], fill=(240, 244, 250))
            if lvl > 0.02:
                fw = (bw - 14 * s) * lvl
                d.polygon([T(R(q)) for q in rrect(-bw / 2 + 7 * s, -bh / 2 + 7 * s, -bw / 2 + 7 * s + max(10 * s, fw), bh / 2 - 7 * s, 5 * s)], fill=col)
        if mode == "empty":
            world_text(lay, cam, R((0, 70 * s)), "EMPTY", 28 * s, fill=(255, 90, 90), stroke=(20, 10, 10), sw=2)
        if mode == "battery":
            world_text(lay, cam, R((0, 70 * s)), f"{int(u * 100)}%", 34 * s, fill=(255, 255, 255), stroke=(20, 20, 30), sw=2)
    else:
        if mode == "sleep":
            for sgn in (-1, 1):
                d.line([T(R((sgn * 34 * s - 18 * s, -20 * s))), T(R((sgn * 34 * s, -10 * s))), T(R((sgn * 34 * s + 18 * s, -20 * s)))],
                       fill=(240, 244, 250), width=max(1, int(7 * s * k)), joint="curve")
            d.ellipse([T(R((-8 * s, 20 * s))), T(R((8 * s, 36 * s)))], fill=(240, 244, 250))
            for i in range(3):
                world_text(lay, cam, R((50 * s + i * 22 * s, -80 * s - i * 34 * s - 10 * s * math.sin(t * 2 + i))), "z", (30 + 12 * i) * s,
                           fill=(220, 235, 255), stroke=(20, 30, 70), sw=3)
        elif mode == "yawn":
            eye = 8 + 12 * u
            for sgn in (-1, 1):
                d.line([T(R((sgn * 34 * s - 18 * s, -20 * s + eye * s * 0.3))), T(R((sgn * 34 * s, -10 * s - eye * s * 0.2))),
                        T(R((sgn * 34 * s + 18 * s, -20 * s + eye * s * 0.3)))], fill=(50, 40, 40), width=max(1, int(7 * s * k)), joint="curve")
            mh = 16 + 40 * math.sin(math.pi * min(1, u * 1.6))
            d.ellipse([T(R((-20 * s, 20 * s))), T(R((20 * s, (20 + mh) * s)))], fill=(120, 40, 50), outline=(40, 20, 24), width=max(1, int(4 * k)))
        else:
            for sgn in (-1, 1):
                d.ellipse([T(R((sgn * 34 * s - 10 * s, -30 * s))), T(R((sgn * 34 * s + 10 * s, -8 * s)))], fill=(50, 40, 40))
            d.line([T(R((-30 * s, 24 * s))), T(R((0, 44 * s))), T(R((30 * s, 24 * s)))], fill=(50, 40, 40), width=max(1, int(7 * s * k)), joint="curve")
            world_text(lay, cam, R((0, 100 * s)), "100%", 34 * s, fill=(255, 255, 255), stroke=(120, 70, 20), sw=2)
    if frost > 0:
        dd = ImageDraw.Draw(lay, "RGBA")
        for i in range(int(16 * frost)):
            c = T(R(((h01(i, 3) - 0.5) * W * 0.9, (h01(i, 4) - 0.5) * Hh * 0.9)))
            sparkle(dd, c, (8 + 10 * h01(i, 5)) * s * k, (255, 255, 255, 230))


def battery_cell(lay, cam, cx, cy, w, h, t, cold=1.0, sleepy=0.0, seed=1):
    """Inside the phone's battery (a cutaway in the scene): two electrodes with ions that must swim through goo.
    cold = 1: thick blue syrup, slow wobbling ions. sleepy: the whole cell drops its eyelids and snoozes."""
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    body = rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 36)
    d.polygon([T(q) for q in body], fill=(60, 84, 150) if cold > 0.5 else (90, 150, 200))
    # goo that sags and glistens
    for i in range(6):
        gx = cx - w / 2 + w * (i + 0.5) / 6
        d.ellipse([T((gx - 34, cy - h / 2 + 18 + 8 * math.sin(t * 0.8 + i))), T((gx + 34, cy - h / 2 + 58))], fill=(120, 160, 230, 120))
    _poly(d, T, [(cx - w / 2 + 10, cy - h / 2 + 70), (cx - w / 2 + 54, cy - h / 2 + 70), (cx - w / 2 + 54, cy + h / 2 - 18), (cx - w / 2 + 10, cy + h / 2 - 18)], (240, 120, 90), k, ow=4)
    _poly(d, T, [(cx + w / 2 - 54, cy - h / 2 + 70), (cx + w / 2 - 10, cy - h / 2 + 70), (cx + w / 2 - 10, cy + h / 2 - 18), (cx + w / 2 - 54, cy + h / 2 - 18)], (90, 200, 150), k, ow=4)
    world_text(lay, cam, (cx - w / 2 + 32, cy - h / 2 + 98), "−", 40, fill=(255, 255, 255), stroke=INK, sw=3)
    world_text(lay, cam, (cx + w / 2 - 32, cy - h / 2 + 98), "+", 40, fill=(255, 255, 255), stroke=INK, sw=3)
    d.line([T(body[0]), T(body[0])], fill=INK)
    d.line([T(q) for q in body + [body[0]]], fill=INK, width=max(1, int(7 * k)), joint="curve")
    speed = 0.25 if cold > 0.5 else 1.4
    for i in range(10):                                                          # ions crawling across the goo
        ph = (t * speed * (0.5 + h01(i, seed)) + h01(i, seed + 1)) % 1
        x = cx - w / 2 + 80 + (w - 160) * ph
        y = cy - h / 2 + 100 + (h - 150) * h01(i, seed + 2) + (14 if cold > 0.5 else 30) * math.sin(t * (2 + 2 * (1 - cold)) + i * 1.7)
        r = 20
        d.ellipse([T((x - r, y - r)), T((x + r, y + r))], fill=(255, 224, 80), outline=INK, width=max(1, int(3 * k)))
        if cold > 0.5:
            d.line([T((x - r, y + r + 4)), T((x - r - 18, y + r + 26))], fill=(150, 190, 250, 200), width=max(1, int(5 * k)))   # syrup drag


def sleepy_face(lay, cam, cx, cy, s, t, awake=0.0):
    """Closed arc eyes + a little snore bubble: the battery's sleepy face."""
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    for sgn in (-1, 1):
        ex = cx + sgn * 46 * s
        if awake < 0.5:
            d.arc([T((ex - 22 * s, cy - 14 * s)), T((ex + 22 * s, cy + 18 * s))], 200, 340, fill=INK, width=max(1, int(7 * s * k)))
        else:
            d.ellipse([T((ex - 14 * s, cy - 18 * s)), T((ex + 14 * s, cy + 18 * s))], fill=(255, 255, 255), outline=INK, width=max(1, int(4 * k)))
    d.ellipse([T((cx - 10 * s, cy + 30 * s)), T((cx + 10 * s, cy + 48 * s + 6 * s * math.sin(t * 2)))], fill=(70, 40, 50), outline=INK, width=max(1, int(3 * k)))
    if awake < 0.5:
        b = 16 + 8 * math.sin(t * 2)
        c = T((cx + 40 * s, cy + 30 * s)); r = b * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(230, 244, 255, 200), outline=(255, 255, 255, 255), width=max(1, int(3 * k)))


def zzz(lay, cam, x, y, t, s=1.0):
    for i in range(3):
        u = ((t * 0.5 + i / 3) % 1)
        world_text(lay, cam, (x + 30 * s * u + 14 * i * s, y - 130 * s * u), "Z", (36 + 26 * u) * s, fill=(235, 244, 255),
                   stroke=(30, 40, 100), sw=4)


def small_blanket(d, T, k, x, y, w=240, s=1.0, tuck=1.0):
    """A little plaid blanket (x, y = centre bottom) that tucks up over something."""
    pts = [(x - w * 0.5 * s, y), (x - w * 0.42 * s, y - 80 * s * tuck), (x + w * 0.42 * s, y - 80 * s * tuck), (x + w * 0.5 * s, y)]
    _poly(d, T, pts, (210, 70, 70), k, ow=6)
    for i in range(1, 6):
        xx = x - w * 0.5 * s + w * s * i / 6
        d.line([T((xx, y - 78 * s * tuck)), T((xx + (i - 3) * 3 * s, y - 2 * s))], fill=(120, 30, 40, 255), width=max(1, int(5 * s * k)))
    for j in range(1, 3):
        yy = y - 80 * s * tuck * j / 3
        d.line([T((x - w * 0.46 * s, yy)), T((x + w * 0.46 * s, yy))], fill=(250, 220, 200, 255), width=max(1, int(4 * s * k)))


def door_open(lay, cam, x0, y0, x1, y1, u, glow=(255, 200, 120)):
    """A doorway on the painted wall opening (u 0 shut .. 1 wide): a warm interior and the door leaf swung back in perspective."""
    if u <= 0:
        return
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    w = x1 - x0
    d.polygon([T((x0, y0)), T((x1, y0)), T((x1, y1)), T((x0, y1))], fill=(30, 24, 26, 255))
    gw = w * u
    d.polygon([T((x0, y0)), T((x0 + gw, y0)), T((x0 + gw, y1)), T((x0, y1))], fill=glow + (255,))
    leaf = w * (1 - u) * 0.9 + w * 0.12 * u
    sh = 0.14 * w * u
    d.polygon([T((x1 - leaf, y0 + sh)), T((x1, y0)), T((x1, y1)), T((x1 - leaf, y1 - sh))], fill=(188, 52, 48, 255), outline=INK)
    d.line([T((x1 - leaf, y0 + sh)), T((x1 - leaf, y1 - sh))], fill=INK, width=max(1, int(6 * k)))
    d.ellipse([T((x1 - leaf * 0.6 - 12, (y0 + y1) / 2 - 12)), T((x1 - leaf * 0.6 + 12, (y0 + y1) / 2 + 12))], fill=(240, 230, 200, 255), outline=INK)


def ice_cutaway(lay, cam, cx, ytop, ybot, wtop=90, wbot=860, t=0.0):
    """A cut-away slice of the ice dome under the station: blue strata, widening downwards like the dome itself, feathered
    into the painted snow (no hard rectangle)."""
    T, k = cam.T, cam.k
    cut = Image.new("RGBA", lay.size, (150, 198, 242, 0))
    cd = ImageDraw.Draw(cut)
    n = 28
    def half(y):
        u = (y - ytop) / max(1.0, (ybot - ytop))
        return (wtop + (wbot - wtop) * u ** 0.75) / 2
    left = [(cx - half(ytop + (ybot - ytop) * i / n) - 6 * math.sin(i * 1.7), ytop + (ybot - ytop) * i / n) for i in range(n + 1)]
    right = [(cx + half(ytop + (ybot - ytop) * i / n) + 6 * math.sin(i * 1.3), ytop + (ybot - ytop) * i / n) for i in range(n + 1)]
    cd.polygon([T(q) for q in left + right[::-1]], fill=(150, 198, 242, 255))
    for i in range(1, 10):
        yy = ytop + (ybot - ytop) * i / 10
        h = half(yy) * 0.92
        col = (116 + 14 * (i % 3), 170 + 8 * (i % 2), 228)
        cd.line([T((cx - h, yy + 8 * math.sin(i))), T((cx, yy + 14 * math.cos(i * 1.2))), T((cx + h, yy + 6))], fill=col + (255,), width=max(1, int(18 * k)))
    cd.line([T(q) for q in left], fill=(235, 246, 255, 255), width=max(1, int(14 * k)))
    cd.line([T(q) for q in right], fill=(235, 246, 255, 255), width=max(1, int(14 * k)))
    soft = cut.filter(ImageFilter.GaussianBlur(5))
    r, g, b, a = soft.split()
    lay.alpha_composite(Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * 0.96)))))
