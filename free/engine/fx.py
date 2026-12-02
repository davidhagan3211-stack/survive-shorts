"""Effects: weather, particle bursts/emitters, pop text, time badges, the title card, lighting tint, flash, vignette.

World-space effects draw on the 2x canvas with the camera; screen-space ones (pop text, badge, title, tint) draw on
the final 1x frame.
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .core import INK, SS, H, W, WHITE, back_out, circ, clamp, col, ease, font, hashf, mix, oval, poly, stick

# ---- weather (screen space, 2x canvas) -------------------------------------------------------------------
WEATHER_N = dict(embers=46, snow=90, rain=110, dust=50, leaves=16, spray=30, fireflies=26, ash=50, sandstorm=170,
                 blizzard=170)
STORMY = {"sandstorm", "blizzard", "rain", "snow", "dust", "ash"}     # weather that fits a storm sky


def weather(d, t, kind, tod=0.0):
    if not kind:
        return
    n = WEATHER_N.get(kind, 40)
    for i in range(n):
        a, b, c3 = hashf(i, 101), hashf(i, 102), hashf(i, 103)
        xr = hashf(i, 104)                     # sideways position: its own random number (else the drops line up)
        if kind == "embers":
            u = (t * (0.10 + 0.08 * b) + a) % 1
            x = (xr * W + 40 * math.sin(t * 2 + i)) * SS
            y = (H * (1 - u)) * SS
            r = (3 + 4 * c3) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=mix((255, 220, 90), (255, 110, 30), u))
        elif kind in ("snow", "ash"):
            u = (t * (0.06 + 0.05 * b) + a) % 1
            x = ((xr * W + 60 * math.sin(t * 1.2 + i * 1.7)) % W) * SS
            y = (H * u) * SS
            r = (4 + 6 * c3) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE if kind == "snow" else (120, 110, 110))
        elif kind == "rain":
            u = (t * (0.9 + 0.4 * b) + a) % 1
            x, y = (xr * W + 120 * u) * SS, (H * u) * SS
            d.line([x, y, x - 14 * SS, y - 60 * SS], fill=(190, 210, 255), width=3 * SS)
        elif kind == "dust":
            u = (t * (0.25 + 0.2 * b) + a) % 1
            x, y = (W * u) * SS, (H * (0.35 + 0.6 * c3) + 20 * math.sin(t * 3 + i)) * SS
            d.line([x, y, x + 50 * SS, y + 2 * SS], fill=(240, 214, 160), width=3 * SS)
        elif kind in ("sandstorm", "blizzard"):          # dense, fast, sideways: you can barely see
            u = (t * (0.9 + 0.8 * b) + a) % 1
            x, y = (W * 1.3 * u - 150) * SS, (H * c3 + 40 * math.sin(t * 5 + i)) * SS
            ln = (60 + 120 * b) * SS
            cl = [(236, 186, 120), (214, 150, 86), (250, 214, 160)][i % 3] if kind == "sandstorm" else (240, 246, 255)
            if i % 5 == 0:
                r = (6 + 10 * c3) * SS
                d.ellipse([x - r, y - r, x + r, y + r], fill=cl)
            else:
                d.line([x, y, x + ln, y + 8 * SS * math.sin(t * 7 + i)], fill=cl, width=int((3 + 4 * c3) * SS))
        elif kind == "leaves":
            u = (t * (0.07 + 0.05 * b) + a) % 1
            x = ((xr * W + 120 * math.sin(t * 1.4 + i)) % W) * SS
            y = (H * u) * SS
            ang = t * 3 + i
            dx, dy = 22 * math.cos(ang) * SS, 10 * SS
            d.ellipse([x - abs(dx) - 4, y - dy, x + abs(dx) + 4, y + dy], fill=(70, 170, 70), outline=INK, width=2 * SS)
        elif kind == "spray":
            u = (t * (0.3 + 0.2 * b) + a) % 1
            x, y = (xr * W) * SS, (H * (0.7 + 0.3 * c3) - 200 * math.sin(u * math.pi)) * SS
            r = 4 * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 245, 255))
        elif kind == "fireflies":
            x = (xr * W + 40 * math.sin(t * 0.7 + i)) * SS
            y = (H * (0.3 + 0.5 * b) + 30 * math.cos(t * 0.9 + i)) * SS
            glow = 0.5 + 0.5 * math.sin(t * 3 + i * 2)
            r = (5 + 5 * glow) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=mix((40, 60, 40), (250, 255, 140), glow))


# ---- particles (world space) -----------------------------------------------------------------------------
def _particle(d, c, kind, x, y, age, life, i, seed):
    u = age / life
    a, b = hashf(i, seed), hashf(i, seed + 1)
    if kind == "sparks":
        ang = a * math.pi * 2
        sp = 260 + 380 * b
        px, py = x + math.cos(ang) * sp * age, y + math.sin(ang) * sp * age + 500 * age * age
        r = 10 * (1 - u) + 2
        circ(d, c, px, py, r, mix((255, 250, 180), (255, 120, 20), u), line=None)
    elif kind == "smoke":
        px, py = x + 30 * math.sin(i * 3 + age * 3), y - 150 * age
        circ(d, c, px, py, 14 + 50 * u, mix((90, 88, 92), (210, 200, 204), u), line=None)
    elif kind == "sizzle":
        px, py = x + (a - 0.5) * 90 + 15 * math.sin(age * 12 + i), y - 130 * age
        circ(d, c, px, py, 9 * (1 - u) + 3, mix(WHITE, (220, 220, 230), u), line=None)
    elif kind == "splash":
        ang = -math.pi / 2 + (a - 0.5) * 1.8
        sp = 300 + 300 * b
        px, py = x + math.cos(ang) * sp * age, y + math.sin(ang) * sp * age + 900 * age * age
        circ(d, c, px, py, 12 * (1 - u) + 3, (200, 230, 255), w=4)
    elif kind == "puff":
        ang = a * math.pi * 2
        px, py = x + math.cos(ang) * 120 * ease(u), y + math.sin(ang) * 60 * ease(u)
        circ(d, c, px, py, 30 * (1 - u) + 6, (250, 250, 250), w=5)
    elif kind == "confetti":
        ang = -math.pi / 2 + (a - 0.5) * 2.4
        sp = 420 + 300 * b
        px, py = x + math.cos(ang) * sp * age, y + math.sin(ang) * sp * age + 700 * age * age
        cl = [(255, 80, 80), (255, 220, 60), (80, 200, 255), (120, 230, 120)][i % 4]
        oval(d, c, px, py, 12, 6 + 5 * math.sin(age * 20 + i), cl, line=None)
    elif kind == "stars":
        ang = a * math.pi * 2
        px, py = x + math.cos(ang) * 160 * ease(u), y + math.sin(ang) * 160 * ease(u)
        r = 18 * (1 - u) + 4
        poly(d, c, [(px, py - r), (px + r * 0.3, py - r * 0.3), (px + r, py), (px + r * 0.3, py + r * 0.3), (px, py + r),
                    (px - r * 0.3, py + r * 0.3), (px - r, py), (px - r * 0.3, py - r * 0.3)], (255, 236, 80), w=4)
    elif kind == "drips":
        px, py = x + (a - 0.5) * 60, y + 260 * age * age * 4
        circ(d, c, px, py, 9 * (1 - u) + 3, (255, 205, 150), w=4)


LIFE = dict(sparks=0.8, smoke=1.6, sizzle=0.9, splash=0.9, puff=0.6, confetti=1.4, stars=0.7, drips=0.6)


def burst(d, c, t, t0, x, y, kind, n=22, seed=0):
    life = LIFE.get(kind, 1.0)
    age = t - t0
    if 0 <= age < life:
        for i in range(n):
            _particle(d, c, kind, x, y, age * (0.85 + 0.3 * hashf(i, seed + 7)), life, i, seed)


def emit(d, c, t, t0, t1, x, y, kind, rate=8, seed=0):
    life = LIFE.get(kind, 1.0)
    first = max(0, int((t - life - t0) * rate))
    last = int((min(t, t1) - t0) * rate)
    for i in range(first, last + 1):
        born = t0 + i / rate
        age = t - born
        if 0 <= age < life and born <= t1:
            _particle(d, c, kind, x, y, age, life, i, seed)


# ---- screen-space overlays (1x frame) --------------------------------------------------------------------
@lru_cache(maxsize=32)
def _text_img(text, size, color, stroke):
    f = font(size)
    l, tp, r, b = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), text, font=f, stroke_width=stroke)
    img = Image.new("RGBA", (r - l + 8, b - tp + 8), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - l, 4 - tp), text, font=f, fill=color, stroke_width=stroke, stroke_fill=INK)
    return img


def pop_text(img, since, text, sx, sy, color="#ffde00", size=130, rot=-8, dur=1.1):
    """Impact word: pops in with an overshoot, wobbles, then shrinks away."""
    if not 0 <= since < dur:
        return
    grow = back_out(since / 0.22)
    out = ease((since - dur + 0.2) / 0.2)
    k = max(0.05, grow * (1 - 0.6 * out))
    base = _text_img(text, int(size), col(color) + (255,), max(6, int(size / 9)))
    im = base.resize((max(1, int(base.width * k)), max(1, int(base.height * k))), Image.LANCZOS)
    im = im.rotate(rot + 4 * math.sin(since * 14) * (1 - out), expand=True, resample=Image.BICUBIC)
    if out > 0:
        a = im.getchannel("A").point(lambda v: int(v * (1 - out)))
        im.putalpha(a)
    x = int(clamp(sx - im.width / 2, 10, W - im.width - 10))
    y = int(clamp(sy - im.height / 2, 120, H - im.height - 420))
    img.paste(im, (x, y), im)


def badge(img, since, text, until):
    """Time-jump badge (top centre): pops in, stays, pops out."""
    if not 0 <= since < until:
        return
    k = back_out(since / 0.25) * (1 - ease((since - until + 0.25) / 0.25))
    if k <= 0.02:
        return
    f = font(int(80 * k) + 1)
    d = ImageDraw.Draw(img)
    tw = d.textlength(text, font=f)
    cx, cy = W / 2, 236
    pad, hh = 38 * k, 66 * k
    d.rounded_rectangle([cx - tw / 2 - pad, cy - hh, cx + tw / 2 + pad, cy + hh], radius=int(34 * k) + 1,
                        fill=(255, 226, 0), outline=INK, width=max(1, int(10 * k)))
    d.text((cx, cy), text, font=f, fill=INK, anchor="mm")


@lru_cache(maxsize=4)
def title_img(text):
    """The cover title: huge yellow/white words with a thick black outline, top part of the frame."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    words, size = text.split(), 160
    while True:
        f = font(size)
        lines, cur = [], ""
        for w in words:
            tt = (cur + " " + w).strip()
            if d.textlength(tt, font=f) <= W - 90 or not cur:
                cur = tt
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        if max(d.textlength(ln, font=f) for ln in lines) <= W - 90 and len(lines) <= 4:
            break
        size -= 6
    y = 120
    for i, ln in enumerate(lines):
        x = (W - d.textlength(ln, font=f)) / 2
        d.text((x, y), ln, font=f, fill=(255, 226, 0) if i == 0 else WHITE, stroke_width=16, stroke_fill=INK)
        y += int(size * 1.08)
    return img


def title(img, t, text, until=1.6):
    if t >= until:
        return
    im = title_img(text)
    fade = 1 - ease((t - until + 0.3) / 0.3)
    if fade < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * fade)))
    img.paste(im, (0, 0), im)


@lru_cache(maxsize=1)
def _vignette():
    m = Image.new("L", (W // 8, H // 8), 0)
    px = m.load()
    for y in range(m.height):
        for x in range(m.width):
            dx, dy = (x / m.width - 0.5) * 1.4, (y / m.height - 0.5) * 1.1
            px[x, y] = int(255 * clamp((dx * dx + dy * dy - 0.22) * 1.1, 0, 1) * 0.38)
    return m.resize((W, H), Image.BILINEAR)


def tint(img, tod, storm=0.0, haze=(150, 170, 205), k=1.0):
    """Time of day + storm haze. The director applies it fully (k=1) to the BACKGROUND only, before the characters
    and objects are drawn, and lightly (k~0.25) to the finished frame: the world goes dark / stormy, the hero and
    the key objects stay bright and clean (no muddy grey or pink over everything)."""
    if storm > 0.01:
        img = Image.blend(img, Image.new("RGB", img.size, haze), clamp(0.38 * storm * k, 0, 0.6))
    if tod > 0.05:
        warm = min(tod, 1) * (1 - max(0, tod - 1))
        night = max(0, tod - 1)
        if warm > 0.01:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 150, 70)), 0.10 * warm * k)
        if night > 0.01:
            img = Image.blend(img, Image.new("RGB", img.size, (16, 26, 84)), 0.34 * night * k)
    return img


def light(img, tod, flash=0.0, flash_col=(255, 255, 255), storm=0.0, haze=(150, 170, 205)):
    """The finished frame: a light touch of the time-of-day / storm tint, clean colour, soft vignette, flash."""
    from PIL import ImageEnhance
    img = tint(img, tod, storm, haze, k=0.25)
    img = ImageEnhance.Color(img).enhance(1.12)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    img.paste((10, 8, 20), (0, 0, W, H), _vignette())
    if flash > 0.01:
        img = Image.blend(img, Image.new("RGB", img.size, flash_col), clamp(flash) * 0.8)
    return img


def card(img, since, text, dur=2.0, color="#ffde00", y=820, size=150):
    """A big end / chapter card in the middle of the screen ("OMAR SURVIVED."): pops in, stays, fades."""
    if not 0 <= since < dur:
        return
    k = back_out(since / 0.3)
    fade = 1 - ease((since - dur + 0.3) / 0.3)
    base = _text_img(text, int(size), col(color) + (255,), max(8, int(size / 8)))
    sc = min(1.0, (W - 80) / base.width) * k
    im = base.resize((max(1, int(base.width * sc)), max(1, int(base.height * sc))), Image.LANCZOS)
    if fade < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * fade)))
    img.paste(im, (int((W - im.width) / 2), int(y - im.height / 2)), im)
