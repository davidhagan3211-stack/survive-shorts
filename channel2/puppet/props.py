"""Reusable props, extras and graphics for cut-out stories (drawn in code, same ink outline as the hero).

Every function draws into a PIL ImageDraw `d` with a world->image function T and k = image px per world px.
"""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

import rig

INK = rig.INK
FONT = str(rig.__file__).rsplit("/channel2/", 1)[0] + "/assets/fonts/Montserrat-900.ttf"
BALL_COLS = [(232, 52, 60), (40, 120, 220), (250, 200, 40), (60, 180, 90), (245, 130, 40), (170, 80, 200)]


def h01(*a):
    """Repeatable hash in 0..1."""
    x = math.sin(sum(v * c for v, c in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return x - math.floor(x)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def font(px):
    return ImageFont.truetype(FONT, max(6, int(px)))


# ------------------------------------------------------------------ balls
def ball(d, x, y, r, col, k, light=1.0):
    o = max(1.5, 3.2 * k)
    d.ellipse((x - r - o, y - r - o, x + r + o, y + r + o), fill=shade(INK, light))
    d.ellipse((x - r, y - r, x + r, y + r), fill=shade(col, light))
    d.ellipse((x - r * 0.1, y - r * 0.05, x + r * 0.9, y + r * 0.92), fill=shade(col, light * 0.82))
    d.ellipse((x - r * 0.62, y - r * 0.62, x - r * 0.2, y - r * 0.2), fill=shade((255, 255, 255), light * 0.92))


def ball_field(x0, y0, x1, y1, R, seed=0, jig=0.0, t=0.0):
    """Balls packed in a region (world coords): list of (x, y, colour). jig = shaking amplitude."""
    out = []
    sx, sy = R * 1.75, R * 1.52
    j0, j1 = int(math.floor(y0 / sy)) - 1, int(math.ceil(y1 / sy)) + 1
    for j in range(j0, j1):
        off = (sx / 2) if j % 2 else 0
        i0, i1 = int(math.floor((x0 - off) / sx)) - 1, int(math.ceil((x1 - off) / sx)) + 1
        for i in range(i0, i1):
            hx, hy = h01(i, j, seed), h01(j, i, seed + 3)
            x = i * sx + off + (hx - 0.5) * R * 0.5
            y = j * sy + (hy - 0.5) * R * 0.4
            if jig:
                x += jig * math.sin(t * 37 + i * 1.7 + j)
                y += jig * math.cos(t * 41 + j * 2.3 + i)
            if x0 - R < x < x1 + R and y0 - R < y < y1 + R:
                out.append((x, y, BALL_COLS[int(h01(i, j, seed + 7) * 6) % 6], i, j))
    return out


def push(x, y, centres, R=1.0):
    """Move a ball out of the way of bodies: centres = [(cx, cy, radius)]."""
    for cx, cy, rad in centres:
        dx, dy = x - cx, y - cy
        dist = math.hypot(dx, dy) or 0.01
        if dist < rad:
            k = (rad - dist) / rad
            x += dx / dist * k * rad * 0.55
            y += dy / dist * k * rad * 0.55
    return x, y


# ------------------------------------------------------------------ lost things
def sock(d, x, y, s, col, ang, k):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(px, py):
        return (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)
    shape = [P(-12, -40), P(12, -40), P(12, 14), P(34, 18), P(40, 34), P(30, 44), P(-6, 42), P(-14, 30)]
    d.polygon(shape, fill=col, outline=INK, width=max(1, int(3 * k)))
    d.line([P(-12, -30), P(12, -30)], fill=shade(col, 0.7), width=max(1, int(6 * k * s)))


def retainer(d, x, y, s, k):
    d.chord((x - 40 * s, y - 30 * s, x + 40 * s, y + 40 * s), 180, 360, fill=(240, 150, 170), outline=INK, width=max(1, int(3 * k)))
    d.arc((x - 30 * s, y - 20 * s, x + 30 * s, y + 30 * s), 190, 350, fill=(200, 200, 210), width=max(1, int(4 * k)))


def phone(d, x, y, s, k, glow=True, text=None, ang=0):
    w, h = 56 * s, 100 * s
    im = Image.new("RGBA", (int(w + 20), int(h + 20)), (0, 0, 0, 0))
    q = ImageDraw.Draw(im)
    q.rounded_rectangle((10, 10, 10 + w, 10 + h), radius=10 * s, fill=(30, 30, 36), outline=INK, width=max(2, int(4 * k)))
    q.rounded_rectangle((10 + 5 * s, 10 + 9 * s, 10 + w - 5 * s, 10 + h - 9 * s), radius=6 * s,
                        fill=(140, 220, 255) if glow else (40, 50, 60))
    return im


def shoe(d, x, y, s, col, k):
    d.polygon([(x - 40 * s, y - 14 * s), (x + 6 * s, y - 20 * s), (x + 44 * s, y + 4 * s), (x + 44 * s, y + 16 * s), (x - 40 * s, y + 16 * s)],
              fill=col, outline=INK, width=max(1, int(3 * k)))
    d.rectangle((x - 40 * s, y + 10 * s, x + 44 * s, y + 18 * s), fill=(240, 240, 240), outline=INK, width=max(1, int(2 * k)))


def toy_car(d, x, y, s, k):
    d.rounded_rectangle((x - 40 * s, y - 12 * s, x + 40 * s, y + 12 * s), radius=8 * s, fill=(230, 60, 50), outline=INK, width=max(1, int(3 * k)))
    d.rounded_rectangle((x - 20 * s, y - 26 * s, x + 18 * s, y - 8 * s), radius=6 * s, fill=(160, 210, 240), outline=INK, width=max(1, int(3 * k)))
    for cx in (-24, 24):
        d.ellipse((x + cx * s - 10 * s, y + 4 * s, x + cx * s + 10 * s, y + 24 * s), fill=(40, 40, 40), outline=INK)


def sunglasses(d, x, y, s, k):
    for cx in (-22, 22):
        d.ellipse((x + cx * s - 18 * s, y - 12 * s, x + cx * s + 18 * s, y + 14 * s), fill=(30, 30, 40), outline=INK, width=max(1, int(3 * k)))
    d.line((x - 6 * s, y - 4 * s, x + 6 * s, y - 4 * s), fill=INK, width=max(1, int(4 * k)))


# ------------------------------------------------------------------ signs, screens (text always fully inside its panel)
def panel_text(img, box, lines, bg=(255, 250, 235), fg=INK, border=INK, radius=18, bw=6):
    """Draw a rounded panel with centred lines [(text, size_px, colour?)] fitted inside box (image px)."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    if bg is not None:
        d.rounded_rectangle(box, radius=radius, fill=bg, outline=border, width=bw)
    total = sum(l[1] * 1.18 for l in lines)
    y = (y0 + y1) / 2 - total / 2
    for ln in lines:
        txt, px = ln[0], ln[1]
        col = ln[2] if len(ln) > 2 else fg
        f = font(px)
        while f.getlength(txt) > (x1 - x0) * 0.9 and px > 8:
            px *= 0.92; f = font(px)
        d.text(((x0 + x1) / 2 - f.getlength(txt) / 2, y), txt, font=f, fill=col)
        y += px * 1.18


# ------------------------------------------------------------------ party set
def castle(d, T, k, x, y, w, h, squash=0.0, t=0.0):
    """Inflatable bouncy castle standing on (x, y) world; squash wobbles it."""
    sy = 1 - squash * 0.06
    def R(a, b, c, e, col, rad=30):
        p0, p1 = T((x + a * w, y - b * h * sy)), T((x + c * w, y - e * h * sy))
        d.rounded_rectangle((min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])), radius=rad * k,
                            fill=col, outline=INK, width=max(2, int(6 * k)))
    R(-0.5, 0.0, 0.5, 0.42, (230, 60, 70))                          # base
    for i, c in enumerate(((250, 200, 40), (40, 130, 220), (40, 130, 220), (250, 200, 40))):
        cx = -0.5 + i / 3
        wob = math.sin(t * 9 + i) * squash * 0.02
        R(cx - 0.07 + wob, 0.3, cx + 0.07 + wob, 1.0, c, 40)
        R(cx - 0.1 + wob, 0.9, cx + 0.1 + wob, 1.06, (230, 60, 70), 40)
    R(-0.46, 0.38, 0.46, 0.7, (40, 130, 220), 24)                    # back wall
    R(-0.18, 0.04, 0.18, 0.56, (255, 236, 160), 80)                  # arch opening
    for i in range(7):
        a = T((x - 0.46 * w + i * 0.92 * w / 6, y - 0.42 * h * sy))
        d.line((a[0], a[1], a[0], a[1] + 0.36 * h * k), fill=shade((230, 60, 70), 0.75), width=max(1, int(4 * k)))


def balloon(d, x, y, r, col, k, t=0.0, seed=0):
    bx = x + 10 * math.sin(t * 1.3 + seed) * k
    d.line((bx, y + r * 1.2, x + 6 * math.sin(t + seed) * k, y + r * 4.5), fill=(90, 80, 70), width=max(1, int(2 * k)))
    d.ellipse((bx - r - 3 * k, y - r * 1.2 - 3 * k, bx + r + 3 * k, y + r * 1.2 + 3 * k), fill=INK)
    d.ellipse((bx - r, y - r * 1.2, bx + r, y + r * 1.2), fill=col)
    d.ellipse((bx - r * 0.55, y - r * 0.8, bx - r * 0.15, y - r * 0.3), fill=shade(col, 1.5))


def cake_table(d, T, k, x, y, w, cake=True, slice_gone=False):
    p = lambda a, b: T((x + a, y - b))                                  # noqa: E731
    d.rectangle((*p(-w / 2, 150), *p(w / 2, 120)), fill=(250, 250, 255), outline=INK, width=max(2, int(5 * k)))
    for lx in (-w / 2 + 20, w / 2 - 40):
        d.rectangle((*p(lx, 120), *p(lx + 20, 0)), fill=(200, 160, 110), outline=INK, width=max(2, int(4 * k)))
    if cake:
        d.rounded_rectangle((*p(-110, 300), *p(110, 150)), radius=16 * k, fill=(250, 180, 200), outline=INK, width=max(2, int(5 * k)))
        d.rounded_rectangle((*p(-80, 400), *p(80, 296)), radius=14 * k, fill=(255, 240, 220), outline=INK, width=max(2, int(5 * k)))
        for cx in (-50, 0, 50):
            d.rectangle((*p(cx - 6, 450), *p(cx + 6, 400)), fill=(120, 200, 255), outline=INK, width=max(1, int(3 * k)))
            fx, fy = p(cx, 462)
            d.ellipse((fx - 8 * k, fy - 14 * k, fx + 8 * k, fy + 8 * k), fill=(255, 200, 60))
        if slice_gone:
            d.polygon([p(40, 300), p(110, 300), p(110, 150), p(40, 150)], fill=(255, 250, 240), outline=INK)


# ------------------------------------------------------------------ extras (same rig, different styles)
def gary_style():
    return dict(pack=False, compass=False, stripes=False, beard=(120, 96, 80), hair_scale=1.1, headlamp=True,
                party_hat=((250, 210, 60), (40, 120, 220)), hair_hl=False,
                colors=dict(hoodie=(128, 82, 168), hoodie_dk=(96, 60, 130), pants=(150, 118, 80), pants_dk=(118, 90, 60),
                            skin=(240, 206, 178), skin_dk=(214, 178, 150), hair=(110, 92, 80), boot=(90, 70, 60),
                            boot_dk=(70, 54, 46)))


KID_TOPS = [(230, 70, 70), (60, 150, 230), (250, 190, 40), (90, 190, 110), (240, 120, 180), (250, 140, 50), (140, 110, 220)]
KID_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (140, 92, 60), (250, 224, 200)]
KID_HAIR = [(40, 28, 22), (120, 70, 30), (230, 190, 110), (20, 16, 14), (170, 80, 40)]


def kid_style(i):
    top = KID_TOPS[i % 7]; sk = KID_SKIN[(i * 3) % 5]; hr = KID_HAIR[(i * 2 + 1) % 5]
    st = dict(pack=False, compass=False, stripes=False, hair_scale=0.82 + 0.1 * h01(i, 4), ponytail=(i % 3 == 1), hair_hl=False,
              colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=shade(KID_TOPS[(i + 3) % 7], 0.55),
                          pants_dk=shade(KID_TOPS[(i + 3) % 7], 0.42), skin=sk, skin_dk=shade(sk, 0.86), hair=hr,
                          boot=(245, 245, 245), boot_dk=(210, 210, 215)))
    if i % 4 == 0:
        st["party_hat"] = (KID_TOPS[(i + 2) % 7], (255, 255, 255))
    return st


# ------------------------------------------------------------------ light
def darkness(size, alpha_fn, lights, scale=4):
    """A dark layer whose alpha = alpha_fn(y_image), with soft light pools [(x, y, radius, strength)] (image px) cut out."""
    w, h = size[0] // scale, size[1] // scale
    m = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(m)
    for y in range(h):
        md.line((0, y, w, y), fill=int(max(0, min(255, alpha_fn(y * scale)))))
    for (lx, ly, r, st) in lights:
        lay = Image.new("L", (w, h), 0)
        ld = ImageDraw.Draw(lay)
        for i in range(14, 0, -1):
            rr = r / scale * i / 14
            ld.ellipse((lx / scale - rr, ly / scale - rr, lx / scale + rr, ly / scale + rr), fill=int(255 * st * (1 - (i - 1) / 14)))
        m = ImageChops.multiply(m, ImageOps.invert(lay))
    m = m.resize(size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    blk = Image.new("RGBA", size, (6, 8, 18, 0))
    blk.putalpha(m)
    return blk


def cone_light(size, apex, direction, length, spread, strength=0.5, col=(255, 240, 190)):
    """A soft additive light cone (headlamp) as an RGBA layer (image px)."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ax, ay = apex
    a = math.atan2(direction[1], direction[0])
    for i in range(10, 0, -1):
        L = length * i / 10
        sp = spread * i / 10
        p1 = (ax + math.cos(a - sp) * L, ay + math.sin(a - sp) * L)
        p2 = (ax + math.cos(a + sp) * L, ay + math.sin(a + sp) * L)
        d.polygon([apex, p1, p2], fill=col + (int(255 * strength / 10),))
    return lay.filter(ImageFilter.GaussianBlur(14))
