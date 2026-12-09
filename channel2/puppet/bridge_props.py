"""Bridge / wind props for the cut-out method (Channel 2, ep43 "a bridge started dancing", 2026-12-09).

Same conventions as plane_props / sea_props / street_props: draw with an ImageDraw `d`, a world->pixel transform `T` and
k = pixels per world unit; flat cartoon fills with the puppet's ink outline. Additions only.
Also: numpy warps for the rolling road / twisting deck (feathered, so no seams).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade, font
from plane_props import _poly, _rt, _ell_pts


# ------------------------------------------------------------------ warps (on RGBA/RGB frames)
def roll_warp(img, t, amp=40.0, wavelength=520.0, speed=900.0, y0=0, horizon_fade=None):
    """The road rolls like a ribbon: each row is shifted vertically... done as per-row horizontal sway + a vertical wave that
    travels toward the camera (rows below the horizon). amp in pixels."""
    a = np.asarray(img.convert("RGB"), dtype=np.uint8)
    H, W, _ = a.shape
    ys = np.arange(H)
    hz = horizon_fade if horizon_fade is not None else H * 0.45
    w = np.clip((ys - hz) / (H - hz), 0, 1) ** 0.8                       # nothing at the horizon, full near the lens
    off = (amp * w * np.sin((ys + t * speed) * 2 * math.pi / wavelength)).astype(int)
    src = np.clip(ys + off, 0, H - 1)
    out = a[src]
    sway = (amp * 0.7 * w * np.sin(ys * 2 * math.pi / 900 + t * 5)).astype(int)
    idx = (np.arange(W)[None, :] - sway[:, None]) % W
    out = np.take_along_axis(out, idx[:, :, None].repeat(3, 2), 1)
    return Image.fromarray(out).convert("RGBA")


def band_warp(img, y0, y1, amp, t, wavelength=420.0, speed=3.0, feather=80):
    """Columns inside the horizontal band y0..y1 are shifted up/down by a travelling wave (a bridge deck rolling),
    feathered at the band edges so nothing shows a seam."""
    a = np.asarray(img.convert("RGB"), dtype=np.uint8)
    H, W, _ = a.shape
    ys = np.arange(H)[:, None]
    xs = np.arange(W)[None, :]
    wgt = np.clip(np.minimum(ys - (y0 - feather), (y1 + feather) - ys) / feather, 0, 1)
    off = (amp * wgt * np.sin(xs * 2 * math.pi / wavelength - t * speed * 2 * math.pi / 2)).astype(int)
    src = np.clip(ys + off, 0, H - 1)
    out = np.take_along_axis(a, src[:, :, None].repeat(3, 2), 0)
    return Image.fromarray(out).convert("RGBA")


def shake_rows(img, t, amp=10.0, y0=0, y1=None, freq=22.0):
    """Cables thrumming: rows sway sideways with a fast wave (feathered)."""
    a = np.asarray(img.convert("RGB"), dtype=np.uint8)
    H, W, _ = a.shape
    y1 = y1 or H
    ys = np.arange(H)
    wgt = np.clip(np.minimum(ys - y0, y1 - ys) / 120.0, 0, 1)
    off = (amp * wgt * np.sin(ys * 0.05 + t * freq)).astype(int)
    idx = (np.arange(W)[None, :] - off[:, None]) % W
    return Image.fromarray(np.take_along_axis(a, idx[:, :, None].repeat(3, 2), 1)).convert("RGBA")


# ------------------------------------------------------------------ the car with a see-through window
def car_cab(d, T, k, x, y, s=1.0, col=(226, 70, 56), facing=1, tilt=0.0, part="back"):
    """Hatchback, ground under the middle. part='back': whole body + dark cabin interior; draw the driver; then part='front':
    the lower body, pillars and tinted glass in front of him."""
    f = facing
    X = lambda a: x + a * s * f                                                  # noqa: E731
    Y = lambda b: y - b * s                                                      # noqa: E731
    body = _rt([(X(-230), Y(36)), (X(-230), Y(112)), (X(-150), Y(122)), (X(-100), Y(190)), (X(70), Y(190)), (X(135), Y(122)), (X(222), Y(108)), (X(228), Y(36))], x, y, tilt * f)
    win = _rt([(X(-92), Y(124)), (X(-62), Y(180)), (X(60), Y(180)), (X(106), Y(124))], x, y, tilt * f)
    low = _rt([(X(-230), Y(36)), (X(-230), Y(112)), (X(-150), Y(122)), (X(-92), Y(124)), (X(106), Y(124)), (X(135), Y(122)), (X(222), Y(108)), (X(228), Y(36))], x, y, tilt * f)
    if part == "back":
        _poly(d, T, body, col, k, ow=5)
        _poly(d, T, win, (60, 66, 84), k, ow=4)
        return
    _poly(d, T, low, col, k, ow=5)
    d.polygon([T(p) for p in win], fill=(170, 214, 240, 70))
    q = [T(p) for p in win]
    d.line(q + [q[0]], fill=INK + (255,), width=max(2, int(5 * k)), joint="curve")
    d.line([T(low[1]), T(low[2])], fill=shade(col, 1.3) + (255,), width=max(2, int(6 * k * s)))
    for wx in (-130, 140):
        c = T(_rt([(X(wx), Y(36))], x, y, tilt * f)[0]); r = 40 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(28, 28, 32), outline=INK, width=max(1, int(4 * k)))
        r2 = r * 0.45
        d.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(190, 190, 198))
    lamp = T(_rt([(X(222), Y(80))], x, y, tilt * f)[0]); r = 9 * s * k
    d.ellipse((lamp[0] - r, lamp[1] - r, lamp[0] + r, lamp[1] + r), fill=(255, 240, 160))


# ------------------------------------------------------------------ the twisting deck, seen end-on
def deck_xy(cx, cy, ang, u, w=760, th=70, up=0.0):
    """World point on the deck at u in [-1, 1] across, `up` units above the road surface, deck rotated `ang` degrees."""
    r = math.radians(ang); c, s_ = math.cos(r), math.sin(r)
    px, py = u * w / 2, -th / 2 - up
    return (cx + px * c - py * s_, cy + px * s_ + py * c)


def deck_section(d, T, k, cx, cy, ang, w=760, th=70, rails=True, lamp_swing=0.0):
    """The bridge deck cut across: a slab, two kerbs, rail posts, a street lamp on the left edge; rotated about its centre."""
    P = lambda u, v: deck_xy(cx, cy, ang, u, w, th, v) if v is not None else None   # noqa: E731
    slab = [deck_xy(cx, cy, ang, -1, w, th, -th), deck_xy(cx, cy, ang, 1, w, th, -th), deck_xy(cx, cy, ang, 1, w, th, 0), deck_xy(cx, cy, ang, -1, w, th, 0)]
    # a stiffening girder below (shallow!) and the road surface
    _poly(d, T, slab, (70, 74, 86), k, ow=6)
    top = [deck_xy(cx, cy, ang, -1, w, th, 0), deck_xy(cx, cy, ang, 1, w, th, 0), deck_xy(cx, cy, ang, 1, w, th, 14), deck_xy(cx, cy, ang, -1, w, th, 14)]
    _poly(d, T, top, (52, 54, 62), k, ow=5)
    mid = [deck_xy(cx, cy, ang, -0.02, w, th, 14), deck_xy(cx, cy, ang, 0.02, w, th, 14), deck_xy(cx, cy, ang, 0.02, w, th, 16), deck_xy(cx, cy, ang, -0.02, w, th, 16)]
    d.line([T(deck_xy(cx, cy, ang, -0.9, w, th, 15)), T(deck_xy(cx, cy, ang, 0.9, w, th, 15))], fill=(240, 200, 60, 255), width=max(2, int(5 * k)))
    for u in (-0.96, 0.96):                                                      # kerbs
        _poly(d, T, [deck_xy(cx, cy, ang, u - 0.06, w, th, 14), deck_xy(cx, cy, ang, u + 0.06, w, th, 14), deck_xy(cx, cy, ang, u + 0.06, w, th, 44), deck_xy(cx, cy, ang, u - 0.06, w, th, 44)], (150, 152, 158), k, ow=4)
    if rails:
        for u in (-0.94, 0.94):
            a0 = deck_xy(cx, cy, ang, u, w, th, 44); a1 = deck_xy(cx, cy, ang, u, w, th, 150)
            d.line([T(a0), T(a1)], fill=INK + (255,), width=max(3, int(11 * k)))
            d.line([T(a0), T(a1)], fill=(206, 208, 214, 255), width=max(2, int(6 * k)))


def street_lamp(d, T, k, base, ang_deg, h=420, glow=True, swing=0.0):
    """A deck lamp: pole from `base` leaning (ang_deg from vertical) with a bulb that can swing."""
    r = math.radians(ang_deg + swing)
    tip = (base[0] + math.sin(r) * h, base[1] - math.cos(r) * h)
    d.line([T(base), T(tip)], fill=INK + (255,), width=max(3, int(13 * k)))
    d.line([T(base), T(tip)], fill=(90, 96, 110, 255), width=max(2, int(7 * k)))
    c = T((tip[0] + 36, tip[1] + 8)); R = 24 * k
    d.ellipse((c[0] - R, c[1] - R * 0.7, c[0] + R, c[1] + R * 0.7), fill=(255, 238, 170, 255), outline=INK + (255,), width=max(2, int(4 * k)))
    return tip


def wind_arrows(d, T, k, pts, length, t, col=(220, 236, 250), bend=0.0, thick=1.0):
    """A row of wind arrows pushing right from each start point, shimmering; `bend` curls the heads upward."""
    for i, (x, y) in enumerate(pts):
        u = (t * 1.3 + i * 0.27) % 1.0
        x0 = x + length * (u - 0.3)
        a = int(235 * math.sin(math.pi * u))
        ln = length * 0.7
        mid = (x0 + ln * 0.5, y - bend * 50 * math.sin(math.pi * u))
        d.line([T((x0, y)), T(mid), T((x0 + ln, y - bend * 90))], fill=col + (a,), width=max(2, int(9 * k * thick)), joint="curve")
        hx, hy = x0 + ln, y - bend * 90
        d.polygon([T((hx + 38, hy - bend * 10)), T((hx - 12, hy - 34)), T((hx - 12, hy + 34))], fill=col + (a,))


def anemometer(d, T, k, x, y, s=1.0, t=0.0, reading=0.0):
    """A post with spinning cups and a round gauge: needle sweeps 0 -> 42 mph; the '42' is drawn on the dial."""
    d.line([T((x, y)), T((x, y - 380 * s))], fill=INK + (255,), width=max(3, int(16 * k * s)))
    d.line([T((x, y)), T((x, y - 380 * s))], fill=(120, 126, 138, 255), width=max(2, int(9 * k * s)))
    cy = y - 400 * s
    spin = t * (3 + 22 * reading)
    for j in range(3):
        a = spin + j * 2 * math.pi / 3
        ex, ey = x + math.cos(a) * 90 * s, cy + math.sin(a) * 18 * s
        d.line([T((x, cy)), T((ex, ey))], fill=INK + (255,), width=max(2, int(7 * k * s)))
        c = T((ex, ey)); R = 24 * s * k
        d.ellipse((c[0] - R, c[1] - R, c[0] + R, c[1] + R), fill=(240, 90, 60, 255), outline=INK + (255,), width=max(2, int(4 * k * s)))
    gx, gy, gr = x, y - 200 * s, 120 * s
    _poly(d, T, _ell_pts(gx, gy, gr, gr), (250, 248, 240), k, ow=8)
    for i in range(0, 9):
        a = math.radians(-135 + i * 33.75)
        d.line([T((gx + math.sin(a) * gr * 0.72, gy - math.cos(a) * gr * 0.72)), T((gx + math.sin(a) * gr * 0.9, gy - math.cos(a) * gr * 0.9))], fill=INK + (255,), width=max(2, int(5 * k * s)))
    a = math.radians(-135 + 270 * (reading * 42 / 60.0))
    jit = 0.03 * math.sin(t * 30) * reading
    a += jit
    d.line([T((gx, gy)), T((gx + math.sin(a) * gr * 0.8, gy - math.cos(a) * gr * 0.8))], fill=(220, 40, 40, 255), width=max(3, int(8 * k * s)))
    c = T((gx, gy)); R = 10 * k * s
    d.ellipse((c[0] - R, c[1] - R, c[0] + R, c[1] + R), fill=INK + (255,))
    if reading > 0.95:
        f = font(max(10, int(64 * k * s)))
        txt = "42"
        c = T((gx, gy + gr * 0.45))
        d.text((c[0], c[1]), txt, font=f, fill=INK + (255,), anchor="mm")


def swing_set(d, T, k, x, ytop, L=420, ang=0.0, w=300, seat=True):
    """A playground swing frame (A-frame top bar) with one swing; returns the seat centre (world). ang in degrees."""
    d.line([T((x - w, ytop + 330)), T((x - w * 0.55, ytop))], fill=INK + (255,), width=max(3, int(16 * k)))
    d.line([T((x + w, ytop + 330)), T((x + w * 0.55, ytop))], fill=INK + (255,), width=max(3, int(16 * k)))
    d.line([T((x - w * 0.55, ytop)), T((x + w * 0.55, ytop))], fill=INK + (255,), width=max(4, int(20 * k)))
    d.line([T((x - w * 0.55, ytop)), T((x + w * 0.55, ytop))], fill=(214, 70, 60, 255), width=max(3, int(11 * k)))
    r = math.radians(ang)
    sx, sy = x + math.sin(r) * L, ytop + math.cos(r) * L
    for dx in (-34, 34):
        d.line([T((x + dx, ytop)), T((sx + dx * math.cos(r), sy - dx * math.sin(r) * 0 + 0))], fill=INK + (255,), width=max(2, int(6 * k)))
    if seat:
        _poly(d, T, [(sx - 52, sy), (sx + 52, sy), (sx + 52, sy + 16), (sx - 52, sy + 16)], (240, 190, 60), k, ow=4)
    return (sx, sy)


def toy_bridge(d, T, k, x, y, s=1.0, twist=0.0, t=0.0, col=(206, 70, 56)):
    """A little model suspension bridge standing on `y` (the rock): two towers, a cable, a thin deck that rocks `twist` degrees."""
    for sx in (-200, 200):
        _poly(d, T, [(x + (sx - 22) * s, y), (x + (sx - 14) * s, y - 190 * s), (x + (sx + 14) * s, y - 190 * s), (x + (sx + 22) * s, y)], col, k, ow=4)
        d.line([T((x + (sx - 20) * s, y - 150 * s)), T((x + (sx + 20) * s, y - 120 * s))], fill=INK + (255,), width=max(1, int(3 * k * s)))
    pts = [(x + u * s, y - 190 * s + 150 * s * (u / 200.0) ** 2 * 0 + (130 * s) * (1 - (u / 200.0) ** 2) * 0) for u in range(-200, 201, 20)]
    sag = [(x + u * s, y - 190 * s + 92 * s * (1 - (u / 200.0) ** 2) * 0 + 70 * s * (1 - (u / 200.0) ** 2)) for u in range(-200, 201, 20)]
    d.line([T(p) for p in sag], fill=INK + (255,), width=max(1, int(4 * k * s)), joint="curve")
    r = math.radians(twist)
    deck_y = y - 70 * s
    for u in range(-200, 201, 40):
        top = sag[(u + 200) // 20]
        d.line([T(top), T((x + u * s, deck_y - 14 * s * math.sin(r) * (u / 200.0)))], fill=INK + (255,), width=max(1, int(2 * k * s)))
    a = (x - 230 * s, deck_y + 18 * s * math.sin(r)); b = (x + 230 * s, deck_y - 18 * s * math.sin(r))
    # deck seen almost end-on: a flat ribbon that tilts: draw as a quad whose near edge lifts and far edge drops
    lift = 26 * s * math.sin(r)
    _poly(d, T, [(x - 230 * s, deck_y - lift), (x + 230 * s, deck_y + lift), (x + 230 * s, deck_y + lift + 18 * s), (x - 230 * s, deck_y - lift + 18 * s)], (90, 94, 108), k, ow=4)


def paper_flag(d, T, k, x, y, s=1.0, lift=0.0, t=0.0):
    """A tiny paper flag on a stick (stick base at x, y). lift 0..1 = how much the puff has raised it."""
    top = (x, y - 150 * s)
    d.line([T((x, y)), T(top)], fill=INK + (255,), width=max(2, int(7 * k * s)))
    sag = 1 - lift
    pts = [top, (top[0] + 70 * s, top[1] + (30 + 70 * sag) * s + 6 * math.sin(t * 9) * lift), (top[0] + 12 * s, top[1] + (46 + 60 * sag) * s)]
    _poly(d, T, pts, (240, 80, 70), k, ow=4)


def newspaper(d, T, k, x, y, ang=0.0, s=1.0):
    pts = _rt([(x - 60 * s, y - 36 * s), (x + 60 * s, y - 30 * s), (x + 56 * s, y + 38 * s), (x - 64 * s, y + 34 * s)], x, y, ang)
    _poly(d, T, pts, (240, 238, 226), k, ow=3)
    for j in range(4):
        a = _rt([(x - 46 * s, y - 20 * s + j * 14 * s)], x, y, ang)[0]; b = _rt([(x + 44 * s, y - 18 * s + j * 14 * s)], x, y, ang)[0]
        d.line([T(a), T(b)], fill=(120, 120, 126, 255), width=max(1, int(3 * k * s)))


def falling_span(d, T, k, x, y, u, w=900, t=0.0):
    """The 600 ft section letting go: a roadway slab that tilts, tears away and drops; u 0..1 (0 = in place)."""
    drop = 1800 * u * u
    ang = 70 * u ** 1.5
    cx, cy = x, y + drop
    deck_section(d, T, k, cx, cy, ang, w=w, th=70, rails=True)


def spray_plume(lay, cam, x, y, u, s=1.0):
    """A big white spray column: rises quickly, drifts and thins (soft, feathered)."""
    if u <= 0:
        return
    H = 430 * s * min(1.0, u * 2.4)
    a = max(0.0, 1 - max(0.0, u - 0.4) / 0.6)
    pf = Image.new("RGBA", lay.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(pf)
    for i in range(22):
        yy = y - H * (i / 21.0) ** 0.8
        rr = (50 + 30 * h01(i, 4)) * s * (0.6 + 0.7 * (i / 21.0)) * (1 + 0.6 * max(0, u - 0.3))
        ox = (h01(i, 7) - 0.5) * 120 * s + 60 * u * (i / 21.0)
        c = cam.T((x + ox, yy)); R = rr * cam.k
        dd.ellipse((c[0] - R, c[1] - R * 0.8, c[0] + R, c[1] + R * 0.8), fill=(226, 238, 246, int(190 * a)))
    lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(14 * cam.k)))


def tunnel_fan_streaks(d, T, k, x0, y0, t, n=9, length=700):
    """Smoke-like wind-tunnel streaks flowing right from the fan."""
    for i in range(n):
        yy = y0 + (i - n / 2) * 46
        u = (t * 1.6 + i * 0.31) % 1.0
        xa = x0 + length * u
        d.line([T((xa, yy + 6 * math.sin(t * 6 + i))), T((xa + 140, yy + 6 * math.sin(t * 6 + i + 1)))], fill=(255, 255, 255, int(170 * math.sin(math.pi * u))), width=max(2, int(7 * k)))


def sign_board(d, T, k, x, y, w, h, text, size=64, bg=(250, 244, 220), fg=INK):
    """A small wooden sign on a stake, fully drawn in frame (post at x,y = ground)."""
    d.line([T((x, y)), T((x, y - h - 70))], fill=INK + (255,), width=max(3, int(14 * k)))
    _poly(d, T, [(x - w / 2, y - h - 70), (x + w / 2, y - h - 70), (x + w / 2, y - 70), (x - w / 2, y - 70)], bg, k, ow=6)
    f = font(max(10, int(size * k)))
    c = T((x, y - 70 - h / 2))
    d.text((c[0], c[1]), text, font=f, fill=fg + (255,), anchor="mm")


# ------------------------------------------------------------------ ep43 revision additions (sharper collapse detail, feathered truss)
def spray_burst(lay, cam, x, y, u, s=1.0, seed=3):
    """Hard-edged splash: a jagged white crown plus ballistic droplets with ink outlines (u 0..1 = time since impact)."""
    if u <= 0:
        return
    d = ImageDraw.Draw(lay, "RGBA")
    T, k = cam.T, cam.k
    a = int(255 * max(0.0, min(1.0, 1.6 - u * 1.3)))
    if a <= 0:
        return
    up = min(1.0, u * 3.0)
    for i in range(26):                                                   # the crown: spikes that rise then fall
        h = 120 + 330 * h01(i, seed) ** 0.7
        ox = (i / 25.0 - 0.5) * 520 * s
        top = h * s * up * (1 - 0.55 * max(0.0, u - 0.35))
        w = (16 + 26 * h01(i, seed + 1)) * s
        base = (x + ox, y)
        tip = (x + ox * 1.25 + 30 * (h01(i, seed + 2) - 0.5) * s, y - top)
        _poly(d, T, [(base[0] - w, base[1]), tip, (base[0] + w, base[1])], (240, 248, 252), k, ow=3)
    for i in range(70):                                                   # droplets
        v = 700 + 900 * h01(i, seed + 3)
        ang = math.radians(-90 + (h01(i, seed + 4) - 0.5) * 120)
        tt = u * 1.6
        px = x + math.cos(ang) * v * tt * 0.7 * s
        py = y + math.sin(ang) * v * tt * s + 900 * tt * tt * s
        r = (7 + 13 * h01(i, seed + 5)) * s
        c = T((px, py)); R = r * k
        d.ellipse((c[0] - R, c[1] - R * 1.25, c[0] + R, c[1] + R * 1.25), fill=(244, 250, 254, a), outline=INK + (a,), width=max(1, int(2 * k)))


def cable_whip(d, T, k, x, y, t, sgn=1, power=1.0, length=420):
    """A snapped suspension cable thrashing from its anchor: a travelling wave along a thick grey rope with an ink outline."""
    pts = []
    for i in range(0, 21):
        u = i / 20.0
        amp = 120 * power * u ** 1.2
        pts.append((x + sgn * length * u * (0.7 + 0.3 * math.cos(t * 9)), y + amp * math.sin(t * 24 - u * 9 + sgn) - 60 * power * u))
    d.line([T(p) for p in pts], fill=INK + (255,), width=max(5, int(22 * k)), joint="curve")
    d.line([T(p) for p in pts], fill=(150, 156, 168, 255), width=max(2, int(8 * k)), joint="curve")
    e = pts[-1]
    for j in range(4):                                                    # frayed strands at the tip
        a = t * 30 + j * 1.7
        d.line([T(e), T((e[0] + sgn * 36 * math.cos(a), e[1] + 36 * math.sin(a)))], fill=INK + (255,), width=max(2, int(5 * k)))


def truss_ghost(size, amount, col=(214, 242, 255)):
    """A deep lattice truss (ghost overlay) as an RGBA image of `size`, edges feathered by an elliptical mask (no hard seams)."""
    W, H = size
    ov = Image.new("RGBA", size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    cx = W / 2
    for j in range(9):
        y0 = H * 0.17 + j * H * 0.073
        wd = W * 0.33 - j * W * 0.02
        dd.line([(cx - wd, y0), (cx + wd, y0 + H * 0.073)], fill=col + (210,), width=9)
        dd.line([(cx + wd, y0), (cx - wd, y0 + H * 0.073)], fill=col + (210,), width=9)
        dd.line([(cx - wd, y0), (cx + wd, y0)], fill=col + (240,), width=11)
    dd.rectangle((cx - W * 0.35, H * 0.15, cx - W * 0.335, H * 0.83), fill=col + (240,))
    dd.rectangle((cx + W * 0.335, H * 0.15, cx + W * 0.35, H * 0.83), fill=col + (240,))
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse((W * 0.12, H * 0.10, W * 0.88, H * 0.88), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(W * 0.06))
    a = ImageChops_mul(ov.getchannel("A"), m)
    ov.putalpha(a.point(lambda v: int(v * 0.85 * amount)))
    return ov.filter(ImageFilter.GaussianBlur(1.5))


def ImageChops_mul(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)
