"""Props for the meteorite story (Channel 2, 2026-12-08, "What if a meteorite crashed through your roof?").

Additions only; same conventions as props.py / plane_props.py / sea_props.py: d = ImageDraw, T = world -> image px,
k = image px per world unit, flat cartoon fills with the puppet's ink outline.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade, font
from plane_props import _poly, _ell_pts, _bez, _rt

ROCK = (96, 88, 84)
CRUST = (46, 40, 40)
EMBER = (255, 140, 40)
WOOD = (150, 98, 54)
PAPER = (246, 240, 222)


def meteorite(d, T, k, x, y, r=60.0, ang=0.0, heat=1.0, seed=2):
    """An irregular charred rock with glowing orange cracks (heat 0..1)."""
    pts = []
    n = 11
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (0.82 + 0.3 * h01(i, seed))
        pts.append((x + rr * math.cos(a), y + rr * 0.86 * math.sin(a)))
    pts = _rt(pts, x, y, ang)
    _poly(d, T, pts, ROCK, k, ow=6)
    _poly(d, T, [(x + (px - x) * 0.7 - 6, y + (py - y) * 0.7 - 8) for px, py in pts[: n // 2 + 2]], shade(ROCK, 1.25), k, ow=1, outline=False)
    for i in range(5):                                                       # glowing cracks
        a = ang + 1.3 * i + 0.4
        p0 = (x + math.cos(a) * r * 0.15, y + math.sin(a) * r * 0.12)
        p1 = (x + math.cos(a + 0.35) * r * 0.5, y + math.sin(a + 0.35) * r * 0.45)
        p2 = (x + math.cos(a - 0.1) * r * 0.82, y + math.sin(a - 0.1) * r * 0.7)
        d.line([T(p0), T(p1), T(p2)], fill=(255, int(120 + 90 * heat), 40, 255), width=max(1, int((4 + 3 * heat) * k)), joint="curve")
    for i in range(4):                                                       # pits
        px, py = x + (h01(i, 9) - 0.5) * r * 1.0, y + (h01(i, 10) - 0.5) * r * 0.8
        c = T((px, py)); rr = (5 + 5 * h01(i, 11)) * k * r / 60
        d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=CRUST)


def glow(size, centre, r, col=(255, 150, 60), strength=0.6):
    """A soft radial glow as an RGBA layer (image px), for the heated rock, the moonlight, the flash."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for i in range(14, 0, -1):
        rr = r * i / 14
        ld.ellipse((centre[0] - rr, centre[1] - rr, centre[0] + rr, centre[1] + rr), fill=col + (int(255 * strength * (1 - (i - 1) / 14) / 5),))
    return lay.filter(ImageFilter.GaussianBlur(max(2, r * 0.08)))


def radio_damage(d, T, k, x, y, u, t=0.0):
    """Over the console radio at (x, y) (top of the cabinet): crack lines, a dent, sparks and a popping tube (u = 0..1 since the hit)."""
    if u <= 0:
        return
    w = 105
    pts = [(x - 40, y - 62), (x - 14, y - 40), (x - 26, y - 22), (x + 6, y - 2), (x - 6, y + 14), (x + 30, y + 34)]
    d.line([T(p) for p in pts], fill=INK, width=max(1, int(7 * k)), joint="curve")
    d.line([T((x - 6, y - 36)), T((x + 24, y - 22)), T((x + 16, y - 4))], fill=INK, width=max(1, int(5 * k)), joint="curve")
    _poly(d, T, [(x + 10, y - 70), (x + 52, y - 52), (x + 34, y - 30), (x - 2, y - 44)], (30, 22, 22), k, ow=4)          # the splintered lid
    if u < 0.9:
        for i in range(10):                                                  # sparks
            a = 2 * math.pi * h01(i, 20); r = 140 * u * (0.5 + h01(i, 21))
            c = T((x + math.cos(a) * r, y - 30 + math.sin(a) * r - 120 * u * (1 - u)))
            rr = 6 * k * (1 - u)
            d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(255, 230, 120, 255))
    for i in range(3 if u < 0.98 else 0):                                    # glass tubes pop out
        a = -math.pi / 2 + (i - 1) * 0.7
        tu = min(1.0, u * 1.4)
        px = x + math.cos(a) * 190 * tu; py = y - 40 + math.sin(a) * 190 * tu + 380 * tu * tu * 0.6
        _poly(d, T, [(px - 9, py - 24), (px + 9, py - 24), (px + 9, py + 14), (px - 9, py + 14)], (250, 200, 120), k, ow=3)
        c = T((px, py - 24)); rr = 11 * k
        d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(250, 200, 120), outline=INK)


def quilt(d, T, k, x0, y0, x1, y1, t=0.0, wave=6.0):
    """A patchwork quilt laid over a lying body: a lumpy band from (x0, y0) to (x1, y1) (the top edge), 150 units deep."""
    n = 8
    cols = [(226, 96, 88), (240, 190, 90), (96, 150, 200), (130, 190, 120), (200, 120, 190)]
    top = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n - 10 * math.sin(i * 1.3 + t * 1.6) * wave / 6 - 16 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    bot = [(px + 6 * math.sin(i), py + 150 + 8 * math.sin(i * 1.7)) for i, (px, py) in enumerate(top)]
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(top, bot)]
    for i in range(n):
        _poly(d, T, [top[i], top[i + 1], mid[i + 1], mid[i]], cols[i % 5], k, ow=3)
        _poly(d, T, [mid[i], mid[i + 1], bot[i + 1], bot[i]], cols[(i + 2) % 5], k, ow=3)
        d.line([T((top[i][0] + 8, top[i][1] + 8)), T((mid[i + 1][0] - 8, mid[i + 1][1] - 8))], fill=(255, 255, 255, 110), width=max(1, int(2 * k)))
    d.line([T(p) for p in top], fill=INK, width=max(1, int(7 * k)), joint="curve")


def crate(d, T, k, x, y, w=240, h=150, glow_on=0.0):
    """A wooden shipping crate (x, y = its centre) with an open top that the rock glows out of."""
    x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
    _poly(d, T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], WOOD, k, ow=6)
    for i in range(1, 4):
        yy = y0 + h * i / 4
        d.line([T((x0, yy)), T((x1, yy))], fill=shade(WOOD, 0.7), width=max(1, int(4 * k)))
    d.line([T((x0, y0)), T((x1, y1))], fill=shade(WOOD, 0.75), width=max(1, int(8 * k)))
    d.line([T((x0, y1)), T((x1, y0))], fill=shade(WOOD, 0.75), width=max(1, int(8 * k)))
    for xx in (x0 + 18, x1 - 18):
        for yy in (y0 + 16, y1 - 16):
            c = T((xx, yy)); rr = 5 * k
            d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(200, 200, 205), outline=INK)
    for xx in (x - 12, x + 12):                                               # handles
        pass


def jeep(d, T, k, x, y, s=1.0, facing=1):
    """An olive-green army jeep, side view; x, y = the ground under the middle."""
    f = facing
    def P(px, py):
        return (x + px * f * s, y + py * s)
    G, GD = (86, 110, 70), (62, 84, 52)
    _poly(d, T, [P(-210, -70), P(210, -70), P(215, -150), P(120, -165), P(70, -250), P(-30, -250), P(-45, -165), P(-210, -165)], G, k, ow=6)
    _poly(d, T, [P(-30, -240), P(60, -240), P(100, -168), P(-34, -168)], (170, 215, 240), k, ow=5)               # windscreen
    _poly(d, T, [P(-210, -70), P(210, -70), P(210, -90), P(-210, -90)], GD, k, ow=4, outline=False)
    d.line([T(P(-210, -70)), T(P(210, -70))], fill=INK, width=max(1, int(6 * k)))
    for cx in (-125, 125):
        c = T(P(cx, -52)); r = 62 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(30, 30, 34), outline=INK, width=max(1, int(6 * k)))
        r2 = 28 * s * k
        d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(170, 170, 176), outline=INK, width=max(1, int(4 * k)))
    c = T(P(-100, -125)); r = 22 * s * k                                                                  # white star
    pts = [(c[0] + r * (1 if i % 2 == 0 else 0.42) * math.sin(i * math.pi / 5), c[1] - r * (1 if i % 2 == 0 else 0.42) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=(250, 250, 245))
    hl = T(P(212, -120)); r = 12 * s * k
    d.ellipse((hl[0] - r, hl[1] - r, hl[0] + r, hl[1] + r), fill=(255, 240, 170), outline=INK)


def gavel(d, T, k, x, y, ang=0.0, s=1.0):
    """A gavel; (x, y) = the centre of its head. ang 0 = handle going up-right."""
    pts = [(x - 56 * s, y - 24 * s), (x + 56 * s, y - 24 * s), (x + 56 * s, y + 24 * s), (x - 56 * s, y + 24 * s)]
    handle = [(x - 8 * s, y), (x + 8 * s, y), (x + 8 * s, y - 190 * s), (x - 8 * s, y - 190 * s)]
    _poly(d, T, _rt(handle, x, y, ang), (170, 112, 60), k, ow=5)
    _poly(d, T, _rt(pts, x, y, ang), (120, 74, 40), k, ow=6)
    _poly(d, T, _rt([(x - 62 * s, y - 24 * s), (x - 46 * s, y - 24 * s), (x - 46 * s, y + 24 * s), (x - 62 * s, y + 24 * s)], x, y, ang), (200, 150, 70), k, ow=3)


def block(d, T, k, x, y, w=220):
    _poly(d, T, [(x - w / 2, y), (x + w / 2, y), (x + w / 2 - 18, y + 46), (x - w / 2 + 18, y + 46)], (110, 66, 34), k, ow=6)


def bills(d, T, k, x, y, ang=0.0, s=1.0, n=4):
    """A fan of green banknotes."""
    for i in range(n):
        a = ang + (i - (n - 1) / 2) * 9
        pts = _rt([(x - 60 * s, y - 28 * s), (x + 60 * s, y - 28 * s), (x + 60 * s, y + 28 * s), (x - 60 * s, y + 28 * s)], x, y + 40 * s, a)
        _poly(d, T, pts, (122, 190, 120), k, ow=4)
        c = T(_rt([(x, y)], x, y + 40 * s, a)[0]); r = 14 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(52, 110, 60), width=max(1, int(3 * k)))


def coin(d, T, k, x, y, r=60, ang=0.0, flip=0.0):
    """A gold coin (flip 0..1 squashes it as it spins); the $500 text is added by the caller."""
    sx = max(0.15, abs(math.cos(flip * math.pi * 2)))
    c = T((x, y))
    rr = r * k
    d.ellipse((c[0] - rr * sx, c[1] - rr, c[0] + rr * sx, c[1] + rr), fill=(250, 200, 50), outline=INK, width=max(1, int(6 * k)))
    d.ellipse((c[0] - rr * sx * 0.78, c[1] - rr * 0.78, c[0] + rr * sx * 0.78, c[1] + rr * 0.78), outline=(200, 140, 20), width=max(1, int(4 * k)))
    if sx > 0.6:
        f = font(int(rr * 0.62))
        txt = "$500"
        w = f.getlength(txt)
        d.text((c[0] - w / 2, c[1] - rr * 0.36), txt, font=f, fill=(120, 70, 10))


def press_camera(d, T, k, x, y, s=1.0, facing=1, flash=0.0):
    """A 1950s press camera with a big flash reflector; (x, y) = the body centre; flash 0..1 = the bulb going off."""
    f = facing
    def P(px, py):
        return (x + px * f * s, y + py * s)
    _poly(d, T, [P(-60, -40), P(60, -40), P(60, 40), P(-60, 40)], (40, 40, 46), k, ow=5)
    _poly(d, T, [P(60, -26), P(100, -30), P(100, 30), P(60, 26)], (70, 70, 78), k, ow=4)
    c = T(P(100, 0)); r = 22 * s * k
    d.ellipse((c[0] - r * 0.5, c[1] - r, c[0] + r * 0.5, c[1] + r), fill=(130, 190, 230), outline=INK, width=max(1, int(4 * k)))
    _poly(d, T, [P(-20, -40), P(20, -40), P(14, -66), P(-14, -66)], (200, 200, 205), k, ow=4)
    c = T(P(0, -92)); r = 36 * s * k
    d.ellipse((c[0] - r, c[1] - r * 0.7, c[0] + r, c[1] + r * 0.7), fill=(220, 220, 226), outline=INK, width=max(1, int(5 * k)))
    d.ellipse((c[0] - r * 0.4, c[1] - r * 0.3, c[0] + r * 0.4, c[1] + r * 0.3), fill=(255, 250, 200 if flash < 0.5 else 255))


def paper(d, T, k, x, y, w=120, h=160, ang=0.0, lines=5, rolled=False):
    if rolled:
        _poly(d, T, _rt([(x - w / 2, y - 24), (x + w / 2, y - 24), (x + w / 2, y + 24), (x - w / 2, y + 24)], x, y, ang), PAPER, k, ow=5)
        for xx in (x - w / 2, x + w / 2):
            c = T(_rt([(xx, y)], x, y, ang)[0]); r = 24 * k
            d.ellipse((c[0] - r * 0.6, c[1] - r, c[0] + r * 0.6, c[1] + r), fill=(226, 216, 190), outline=INK, width=max(1, int(4 * k)))
        return
    _poly(d, T, _rt([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], x, y, ang), PAPER, k, ow=5)
    for i in range(lines):
        yy = y - h / 2 + 24 + i * (h - 44) / max(1, lines - 1)
        a = _rt([(x - w * 0.36, yy), (x + w * (0.36 - 0.2 * (i % 3 == 2)), yy)], x, y, ang)
        d.line([T(a[0]), T(a[1])], fill=(120, 110, 100), width=max(1, int(4 * k)))


def magnifier(d, T, k, x, y, ang=0.0, s=1.0):
    """A magnifying glass; (x, y) = the centre of the lens."""
    h = _rt([(x + 40 * s, y + 40 * s), (x + 110 * s, y + 110 * s)], x, y, ang)
    d.line([T(h[0]), T(h[1])], fill=INK, width=max(1, int(16 * k * s)))
    d.line([T(h[0]), T(h[1])], fill=(150, 100, 56), width=max(1, int(9 * k * s)))
    c = T((x, y)); r = 58 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(190, 230, 250, 150), outline=INK, width=max(1, int(8 * k * s)))
    d.arc((c[0] - r * 0.7, c[1] - r * 0.7, c[0] + r * 0.7, c[1] + r * 0.7), 200, 260, fill=(255, 255, 255), width=max(1, int(5 * k)))


def ceiling_hole(d, T, k, x, y, rx=250, ry=120, t=0.0, patch=0.0):
    """A ragged hole in a plaster ceiling (seen at an angle), with the starry night inside; patch 0..1 boards it up."""
    pts = []
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n
        j = 0.82 + 0.3 * h01(i, 31)
        pts.append((x + rx * j * math.cos(a), y + ry * j * math.sin(a)))
    rim = [(x + (px - x) * 1.16, y + (py - y) * 1.2) for px, py in pts]
    _poly(d, T, rim, (206, 196, 176), k, ow=5)                                  # broken plaster edge
    _poly(d, T, pts, (14, 20, 48), k, ow=6)
    for i in range(14):
        sx, sy = x + (h01(i, 40) - 0.5) * rx * 1.4, y + (h01(i, 41) - 0.5) * ry * 1.3
        c = T((sx, sy)); r = (2 + 3 * h01(i, 42)) * k * (0.7 + 0.3 * math.sin(t * 3 + i))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 235))
    for i in range(5):                                                         # lath ribs sticking out
        a = 2 * math.pi * i / 5 + 0.4
        p0 = (x + rx * 0.8 * math.cos(a), y + ry * 0.8 * math.sin(a)); p1 = (x + rx * 1.18 * math.cos(a), y + ry * 1.22 * math.sin(a))
        d.line([T(p0), T(p1)], fill=(130, 92, 56), width=max(1, int(9 * k)))
    if patch > 0:
        bx = x - rx * 1.2 * patch
        _poly(d, T, [(x - rx * 1.05, y - ry * 0.8), (x + rx * 1.05, y - ry * 0.8 + 18), (x + rx * 1.05, y + ry * 0.8), (x - rx * 1.05, y + ry * 0.85 - 10)], (150, 108, 64), k, ow=6)
        for j in range(1, 4):
            d.line([T((x - rx * 1.05, y - ry * 0.8 + j * ry * 0.4)), T((x + rx * 1.05, y - ry * 0.8 + j * ry * 0.4 + 10))], fill=shade((150, 108, 64), 0.7), width=max(1, int(4 * k)))
        for (nx, ny) in ((-0.9, -0.6), (0.9, -0.55), (0.9, 0.6), (-0.9, 0.6)):
            c = T((x + rx * nx, y + ry * ny)); r = 6 * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(210, 210, 214), outline=INK)


def page(text, w=420, h=300, ang=0.0, col=(246, 240, 222)):
    """A newspaper page as an RGBA image (text fully inside), rotated by ang degrees."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((2, 2, w - 3, h - 3), radius=10, fill=col, outline=INK, width=6)
    px = 64
    f = font(px)
    while f.getlength(text) > w - 50 and px > 12:
        px = int(px * 0.92); f = font(px)
    dd.text((w / 2 - f.getlength(text) / 2, 26), text, font=f, fill=INK)
    for i in range(5):
        yy = 26 + px * 1.4 + i * 28
        if yy < h - 24:
            dd.line((28, yy, w - 28 - (50 if i % 2 else 0), yy), fill=(120, 112, 100), width=6)
    return im.rotate(ang, expand=True, resample=Image.BICUBIC)
