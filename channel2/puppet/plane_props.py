"""Plane props for the cut-out method (Channel 2, 2026-12-07, "What if a plane window broke mid-flight?").

Every function draws with an ImageDraw `d`, a world->image transform `T` and the image px per world unit `k`, like
props.py. All shapes are flat cartoon fills with the puppet's ink outline so they sit with the hero.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade

WHITE = (246, 246, 242)
SEAT = (46, 92, 170)
SEAT_DK = (34, 68, 128)
YEL = (250, 205, 40)


def _rt(pts, cx, cy, ang):
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def _poly(d, T, pts, fill, k, ow=5, outline=True):
    q = [T(p) for p in pts]
    d.polygon(q, fill=fill)
    if outline:
        d.line(q + [q[0]], fill=INK, width=max(1, int(ow * k)), joint="curve")


def _ell_pts(cx, cy, rx, ry, n=36):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bez(p0, p1, p2, n=12):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in [i / n for i in range(n + 1)]]


# ------------------------------------------------------------------ the airliner (side view, nose to the right)
def airliner(d, T, k, x, y, L=1200, swell=0.0, tilt=0.0, gear=False, hole=None, livery=(16, 112, 122), masks_lit=False):
    """x, y = fuselage centre. swell: the comic 'pumped like a balloon' bulge. tilt: degrees (+ = nose down).
    hole: index of the broken window (from the nose), drawn dark with a vapour puff."""
    H = L * 0.115 * (1 + swell)
    R = lambda pts: _rt(pts, x, y, tilt)                                     # noqa: E731
    x0, x1 = x - L / 2, x + L / 2
    # tail fin + stabiliser (behind the body)
    _poly(d, T, R([(x0 + L * 0.06, y - H * 0.4), (x0 - L * 0.02, y - H * 2.2), (x0 + L * 0.06, y - H * 2.2),
                   (x0 + L * 0.2, y - H * 0.45)]), livery, k)
    _poly(d, T, R([(x0 + L * 0.02, y - H * 0.05), (x0 - L * 0.06, y + H * 0.2), (x0 + L * 0.02, y + H * 0.22),
                   (x0 + L * 0.14, y + H * 0.05)]), shade(WHITE, 0.86), k)
    # far wing + engine
    _poly(d, T, R([(x - L * 0.02, y + H * 0.1), (x - L * 0.2, y - H * 0.7), (x - L * 0.14, y - H * 0.72),
                   (x + L * 0.1, y + H * 0.05)]), shade(WHITE, 0.72), k)
    # body: rounded nose, tapered tail cone
    top = _bez((x0 + L * 0.02, y - H * 0.32), (x0 + L * 0.2, y - H * 0.5), (x0 + L * 0.3, y - H * 0.5))
    body = ([(x0, y - H * 0.1)] + top + [(x1 - L * 0.1, y - H * 0.5)]
            + _bez((x1 - L * 0.1, y - H * 0.5), (x1 + L * 0.02, y - H * 0.45), (x1, y + H * 0.05))
            + _bez((x1, y + H * 0.05), (x1 - L * 0.02, y + H * 0.5), (x1 - L * 0.12, y + H * 0.5))
            + [(x0 + L * 0.25, y + H * 0.5)] + _bez((x0 + L * 0.25, y + H * 0.5), (x0 + L * 0.1, y + H * 0.45), (x0, y - H * 0.1)))
    _poly(d, T, R(body), WHITE, k)
    # belly shade + livery stripe
    _poly(d, T, R([(x0 + L * 0.26, y + H * 0.28), (x1 - L * 0.12, y + H * 0.28), (x1 - L * 0.08, y + H * 0.38),
                   (x0 + L * 0.24, y + H * 0.4)]), shade(WHITE, 0.88), k, outline=False)
    _poly(d, T, R([(x0 + L * 0.1, y + H * 0.06), (x1 - L * 0.06, y + H * 0.06), (x1 - L * 0.04, y + H * 0.16),
                   (x0 + L * 0.12, y + H * 0.16)]), livery, k, ow=0, outline=False)
    # cockpit windows
    _poly(d, T, R([(x1 - L * 0.085, y - H * 0.3), (x1 - L * 0.04, y - H * 0.28), (x1 - L * 0.03, y - H * 0.16),
                   (x1 - L * 0.085, y - H * 0.17)]), (40, 60, 80), k, ow=3)
    # cabin windows
    n = 22
    for i in range(n):
        wx = x1 - L * 0.16 - i * (L * 0.62 / n)
        col = (255, 236, 160) if masks_lit else (60, 84, 110)
        pts = R(_ell_pts(wx, y - H * 0.18, L * 0.007, L * 0.011, 12))
        if hole is not None and i == hole:
            d.polygon([T(p) for p in pts], fill=(10, 10, 16))
            continue
        d.polygon([T(p) for p in pts], fill=col)
    # doors
    for dx in (x1 - L * 0.13, x0 + L * 0.27):
        q = [T(p) for p in R([(dx, y - H * 0.32), (dx + L * 0.025, y - H * 0.32), (dx + L * 0.025, y + H * 0.2), (dx, y + H * 0.2)])]
        d.line(q + [q[0]], fill=shade(WHITE, 0.6), width=max(1, int(3 * k)))
    # near wing + engine
    _poly(d, T, R([(x - L * 0.06, y + H * 0.2), (x + L * 0.16, y + H * 0.24), (x - L * 0.08, y + H * 1.5),
                   (x - L * 0.16, y + H * 1.48)]), shade(WHITE, 0.9), k)
    _poly(d, T, R([(x + L * 0.02, y + H * 0.5), (x + L * 0.16, y + H * 0.46), (x + L * 0.17, y + H * 0.82),
                   (x + L * 0.03, y + H * 0.86)]), shade(WHITE, 0.82), k)
    _poly(d, T, R(_ell_pts(x + L * 0.165, y + H * 0.66, L * 0.012, H * 0.17, 16)), (60, 60, 66), k, ow=3)
    if gear:
        for gx in (x + L * 0.02, x1 - L * 0.12):
            q = R([(gx, y + H * 0.5), (gx, y + H * 0.95)])
            d.line([T(p) for p in q], fill=(70, 70, 76), width=max(2, int(10 * k)))
            c = R([(gx, y + H * 1.0)])[0]
            r = H * 0.14 * k; cc = T(c)
            d.ellipse((cc[0] - r, cc[1] - r, cc[0] + r, cc[1] + r), fill=(30, 30, 34), outline=INK, width=max(1, int(3 * k)))
    if hole is not None:
        wx = x1 - L * 0.16 - hole * (L * 0.62 / n)
        return R([(wx, y - H * 0.18)])[0]
    return None


def clouds(d, T, k, y, x0, x1, seed=0, scale=1.0, col=(255, 255, 255), shade_col=(214, 224, 238), scroll=0.0, n=14):
    """A band of puffy cartoon clouds (flat, outlined softly)."""
    span = x1 - x0
    for i in range(n):
        cx = x0 + ((h01(i, seed) * span + scroll) % (span + 600)) - 300
        cy = y + (h01(i, seed + 1) - 0.5) * 120 * scale
        r = (90 + 110 * h01(i, seed + 2)) * scale
        for j in range(4):
            ox = (j - 1.5) * r * 0.6; oy = -abs(j - 1.5) * r * 0.15
            a = T((cx + ox - r * 0.7, cy + oy - r * 0.55)); b = T((cx + ox + r * 0.7, cy + oy + r * 0.45))
            d.ellipse((a[0], a[1] + 8 * k, b[0], b[1] + 8 * k), fill=shade_col)
            d.ellipse((a[0], a[1], b[0], b[1]), fill=col)


# ------------------------------------------------------------------ cabin pieces (close side shot)
def seat_side(d, T, k, x, floor, facing=1, col=SEAT, part="back"):
    """A seat seen from the side, facing `facing` (+1 = right). part: 'back' (behind the sitter) or 'front' (armrest +
    cushion edge, in front of the sitter's legs)."""
    f = facing
    X = lambda a: x + a * f                                                 # noqa: E731
    if part == "back":
        _poly(d, T, [(X(-110), floor - 140), (X(-150), floor - 560), (X(-130), floor - 640), (X(-60), floor - 650),
                     (X(-40), floor - 580), (X(-20), floor - 150)], col, k)
        _poly(d, T, [(X(-140), floor - 560), (X(-130), floor - 640), (X(-60), floor - 650), (X(-48), floor - 570)], (240, 240, 236), k, ow=3)
        _poly(d, T, [(X(-110), floor - 170), (X(140), floor - 170), (X(150), floor - 110), (X(-110), floor - 100)], col, k)
        for lx in (X(-80), X(110)):
            d.line([T((lx, floor - 100)), T((lx, floor))], fill=(80, 80, 90), width=max(2, int(12 * k)))
    else:
        _poly(d, T, [(X(-70), floor - 300), (X(120), floor - 300), (X(130), floor - 270), (X(-70), floor - 262)], (70, 70, 80), k)
        d.line([T((X(100), floor - 270)), T((X(80), floor - 170))], fill=(70, 70, 80), width=max(2, int(12 * k)))


def wall_window(d, T, k, cx, cy, w=170, h=240, state=0.0, crack=0.0, sky_t=0.0, frost=0.0, shade_open=1.0):
    """A cabin window from inside. state 0 = whole, 1 = blown out (dark hole + torn edge). crack 0..1 = cracks spreading."""
    bez = _ell_pts(cx, cy, w * 0.75, h * 0.68, 40)
    _poly(d, T, bez, (232, 228, 216), k, ow=5)                              # the bezel
    glass = _ell_pts(cx, cy, w * 0.5, h * 0.48, 40)
    if state < 1:
        _poly(d, T, glass, (120, 180, 235), k, ow=4)
        a = T((cx - w * 0.5, cy - h * 0.1)); b = T((cx + w * 0.5, cy + h * 0.48))
        d.ellipse((a[0] + (sky_t * 40 % 60) * k, a[1], b[0], b[1]), fill=(250, 250, 255))   # a cloud passing
        if shade_open < 1:
            sh = [(cx - w * 0.5, cy - h * 0.48), (cx + w * 0.5, cy - h * 0.48), (cx + w * 0.5, cy - h * 0.48 + h * 0.96 * (1 - shade_open)),
                  (cx - w * 0.5, cy - h * 0.48 + h * 0.96 * (1 - shade_open))]
            _poly(d, T, sh, (236, 232, 222), k, ow=3)
        if crack > 0:
            rr = min(1, crack)
            for i in range(9):
                a0 = 2 * math.pi * h01(i, 77); ln = (0.25 + 0.75 * h01(i, 78)) * rr
                pts = [(cx + w * 0.05, cy - h * 0.1)]
                for j in range(1, 5):
                    u = ln * j / 4
                    pts.append((cx + w * 0.05 + math.cos(a0 + 0.3 * (h01(i * 5 + j, 79) - 0.5)) * w * 0.48 * u,
                                cy - h * 0.1 + math.sin(a0 + 0.3 * (h01(i * 5 + j, 80) - 0.5)) * h * 0.46 * u))
                d.line([T(p) for p in pts], fill=(40, 60, 90), width=max(2, int(10 * k)))
                d.line([T(p) for p in pts], fill=(255, 255, 255), width=max(1, int(5 * k)))
    else:
        _poly(d, T, glass, (16, 22, 40), k, ow=4)
        for i in range(14):                                                 # torn shards on the rim
            a0 = 2 * math.pi * i / 14
            p0 = (cx + math.cos(a0) * w * 0.5, cy + math.sin(a0) * h * 0.48)
            p1 = (cx + math.cos(a0 + 0.12) * w * 0.5, cy + math.sin(a0 + 0.12) * h * 0.48)
            pin = (cx + math.cos(a0 + 0.06) * w * (0.38 - 0.1 * h01(i, 3)), cy + math.sin(a0 + 0.06) * h * (0.36 - 0.1 * h01(i, 4)))
            _poly(d, T, [p0, pin, p1], (170, 210, 240), k, ow=2)
        if frost > 0:
            a = T((cx - w * 0.62, cy - h * 0.6)); b = T((cx + w * 0.62, cy + h * 0.6))
            d.ellipse((a[0], a[1], b[0], b[1]), outline=(230, 244, 255), width=max(1, int(10 * k * frost)))


def overhead_bin(d, T, k, x0, x1, y, open_panel=0.0, mask_drop=0.0, mask_x=None, sway=0.0):
    """The bin edge above a seat + the oxygen panel; mask_drop 0..1 = the yellow cup falling on its tube."""
    _poly(d, T, [(x0, y - 120), (x1, y - 120), (x1, y), (x0, y)], (236, 232, 222), k)
    mx = mask_x if mask_x is not None else (x0 + x1) / 2
    _poly(d, T, [(mx - 70, y), (mx + 70, y), (mx + 70, y + 14), (mx - 70, y + 14)], (210, 206, 196), k, ow=3)
    if open_panel > 0:
        a = open_panel
        _poly(d, T, [(mx - 70, y + 14), (mx + 70, y + 14), (mx + 70 - 20 * a, y + 14 + 80 * a), (mx - 70 + 20 * a, y + 14 + 80 * a)],
              (220, 216, 206), k, ow=3)
    if mask_drop > 0:
        L = 380 * mask_drop
        bob = math.sin(mask_drop * 12) * 30 * (1 - mask_drop) + sway
        tip = (mx + bob, y + 14 + L)
        d.line([T((mx, y + 14)), T(((mx + tip[0]) / 2 + 10, y + 14 + L * 0.5)), T(tip)], fill=(240, 240, 235), width=max(2, int(6 * k)))
        _poly(d, T, _ell_pts(tip[0], tip[1] + 30, 34, 30, 18), YEL, k, ow=4)
        _poly(d, T, _ell_pts(tip[0], tip[1] + 34, 16, 13, 12), (225, 170, 20), k, outline=False)


def mask_hanging(d, T, k, top, length, sway=0.0, s=1.0):
    """A dropped mask hanging at full length from `top` (wide shots)."""
    tip = (top[0] + sway, top[1] + length)
    d.line([T(top), T(tip)], fill=(240, 240, 235), width=max(1, int(4 * k * s)))
    _poly(d, T, _ell_pts(tip[0], tip[1] + 22 * s, 24 * s, 21 * s, 14), YEL, k, ow=3 * s)


# ------------------------------------------------------------------ flying things
def cup(d, T, k, x, y, ang=0.0, s=1.0, col=(255, 255, 255)):
    pts = _rt([(x - 30 * s, y - 40 * s), (x + 30 * s, y - 40 * s), (x + 22 * s, y + 40 * s), (x - 22 * s, y + 40 * s)], x, y, ang)
    _poly(d, T, pts, col, k, ow=4)
    _poly(d, T, _rt([(x - 30 * s, y - 40 * s), (x + 30 * s, y - 40 * s), (x + 30 * s, y - 30 * s), (x - 30 * s, y - 30 * s)], x, y, ang),
          (60, 140, 200), k, ow=2)


def napkin(d, T, k, x, y, ang=0.0, s=1.0, flap=0.0):
    w, h = 60 * s, 46 * s
    pts = _rt([(x - w, y - h), (x + w, y - h + flap * 20 * s), (x + w, y + h), (x - w, y + h - flap * 20 * s)], x, y, ang)
    _poly(d, T, pts, (255, 255, 255), k, ow=3)


def magazine(d, T, k, x, y, ang=0.0, s=1.0, flap=0.0):
    w, h = 80 * s, 56 * s
    a = _rt([(x, y - h), (x - w, y - h - flap * 30 * s), (x - w, y + h - flap * 30 * s), (x, y + h)], x, y, ang)
    b = _rt([(x, y - h), (x + w, y - h - flap * 30 * s), (x + w, y + h - flap * 30 * s), (x, y + h)], x, y, ang)
    _poly(d, T, a, (230, 90, 80), k, ow=3)
    _poly(d, T, b, (250, 240, 220), k, ow=3)


def peanuts(d, T, k, x, y, ang=0.0, s=1.0):
    pts = _rt([(x - 40 * s, y - 50 * s), (x + 40 * s, y - 50 * s), (x + 36 * s, y + 50 * s), (x - 36 * s, y + 50 * s)], x, y, ang)
    _poly(d, T, pts, (240, 150, 40), k, ow=3)
    c = T(_rt([(x, y)], x, y, ang)[0]); r = 16 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(150, 90, 40))


def hat(d, T, k, x, y, ang=0.0, s=1.0, col=(150, 60, 50)):
    _poly(d, T, _rt([(x - 70 * s, y + 10 * s), (x + 70 * s, y + 10 * s), (x + 70 * s, y + 24 * s), (x - 70 * s, y + 24 * s)], x, y, ang), col, k, ow=3)
    _poly(d, T, _rt([(x - 40 * s, y + 12 * s), (x - 34 * s, y - 40 * s), (x + 34 * s, y - 40 * s), (x + 40 * s, y + 12 * s)], x, y, ang), col, k, ow=3)


def pillow(d, T, k, x, y, ang=0.0, s=1.0, squash=0.0):
    w, h = 90 * s * (1 - 0.3 * squash), 60 * s * (1 + 0.2 * squash)
    _poly(d, T, _rt(_ell_pts(x, y, w, h, 20), x, y, ang), (240, 240, 250), k, ow=4)


THINGS = [cup, napkin, magazine, peanuts, napkin, cup, napkin]


# ------------------------------------------------------------------ outside: piano, trucks, stairs
def piano(d, T, k, x, y, s=1.0, ang=0.0, rope_top=None):
    """A grand piano side view; (x, y) = the middle of its body."""
    if rope_top is not None:
        d.line([T(rope_top), T((x, y - 160 * s))], fill=(120, 90, 60), width=max(2, int(8 * k * s)))
    body = _rt([(x - 260 * s, y - 70 * s), (x + 220 * s, y - 70 * s), (x + 260 * s, y - 20 * s), (x + 240 * s, y + 40 * s),
                (x - 260 * s, y + 40 * s)], x, y, ang)
    _poly(d, T, body, (24, 22, 26), k, ow=5 * s)
    lid = _rt([(x - 240 * s, y - 70 * s), (x + 150 * s, y - 230 * s), (x + 170 * s, y - 210 * s), (x - 220 * s, y - 70 * s)], x, y, ang)
    _poly(d, T, lid, (40, 38, 44), k, ow=4 * s)
    keys = _rt([(x + 150 * s, y - 70 * s), (x + 260 * s, y - 70 * s), (x + 260 * s, y - 40 * s), (x + 150 * s, y - 40 * s)], x, y, ang)
    _poly(d, T, keys, (250, 250, 245), k, ow=3 * s)
    for lx in (-220, 180):
        leg = _rt([(x + (lx - 14) * s, y + 40 * s), (x + (lx + 14) * s, y + 40 * s), (x + (lx + 10) * s, y + 200 * s), (x + (lx - 10) * s, y + 200 * s)], x, y, ang)
        _poly(d, T, leg, (30, 28, 32), k, ow=3 * s)
    sh = _rt([(x - 180 * s, y - 50 * s), (x + 60 * s, y - 50 * s), (x + 40 * s, y - 40 * s), (x - 180 * s, y - 40 * s)], x, y, ang)
    _poly(d, T, sh, (110, 110, 120), k, outline=False)


def fire_truck(d, T, k, x, y, s=1.0, t=0.0, facing=1):
    f = facing
    X = lambda a: x + a * s * f                                             # noqa: E731
    _poly(d, T, [(X(-260), y - 180 * s), (X(150), y - 180 * s), (X(150), y - 40 * s), (X(-260), y - 40 * s)], (210, 40, 40), k)
    _poly(d, T, [(X(150), y - 150 * s), (X(250), y - 150 * s), (X(270), y - 90 * s), (X(270), y - 40 * s), (X(150), y - 40 * s)], (220, 50, 50), k)
    _poly(d, T, [(X(170), y - 140 * s), (X(240), y - 140 * s), (X(258), y - 95 * s), (X(170), y - 95 * s)], (150, 200, 230), k, ow=3)
    d.line([T((X(-240), y - 200 * s)), T((X(120), y - 200 * s))], fill=(220, 220, 225), width=max(2, int(10 * k * s)))
    on = int(t * 4) % 2
    for i, lx in enumerate((X(170), X(230))):
        c = T((lx, y - 160 * s)); r = 14 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(60, 120, 255) if (i + on) % 2 else (255, 60, 60))
    for wx in (X(-170), X(180)):
        c = T((wx, y - 30 * s)); r = 42 * s * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(30, 30, 34), outline=INK, width=max(1, int(4 * k)))


def airstairs(d, T, k, x, top, bottom, steps=9):
    """A truck-mounted stair from (x, top) down to the ground at bottom, rising to the right."""
    w = int((bottom - top) * 0.9)
    _poly(d, T, [(x - w, bottom), (x, top), (x + 80, top), (x + 80, top + 40), (x - w + 60, bottom)], (230, 230, 226), k)
    for i in range(steps + 1):
        u = i / steps
        sx = x - w + u * w; sy = bottom - u * (bottom - top)
        d.line([T((sx, sy)), T((sx + 70, sy))], fill=INK, width=max(1, int(4 * k)))
    d.line([T((x - w - 20, bottom - 220)), T((x - 20, top - 220))], fill=(150, 150, 156), width=max(2, int(10 * k)))
    _poly(d, T, [(x - w - 40, bottom), (x + 60, bottom), (x + 60, bottom + 120), (x - w - 40, bottom + 120)], (240, 200, 40), k)


def blanket(d, T, k, neck, s=1.0, col=(80, 140, 200), t=0.0, part="back", facing=1):
    """An airline blanket over the shoulders: neck = world point of the puppet's neck. Draw part='back' (the drape
    behind the body) before the puppet and part='front' (the fold over the shoulders) after it."""
    x, y = neck
    f = facing
    w = math.sin(t * 3) * 8 * s
    if part == "back":
        _poly(d, T, [(x - 40 * f * s, y - 6 * s), (x + 70 * f * s, y - 10 * s), (x + (150 * s + w) * f, y + 230 * s),
                     (x - (10 * s) * f, y + 250 * s)], shade(col, 0.85), k)
    else:
        _poly(d, T, [(x - 70 * f * s, y + 4 * s)] + _bez((x - 70 * f * s, y + 4 * s), (x, y - 40 * s), (x + 80 * f * s, y - 2 * s))
              + [(x + 95 * f * s, y + 70 * s), (x + 10 * f * s, y + 60 * s), (x - 75 * f * s, y + 60 * s)], col, k)
        d.line([T((x - 60 * f * s, y + 34 * s)), T((x + 80 * f * s, y + 40 * s))], fill=shade(col, 0.8), width=max(1, int(5 * k)))


# ------------------------------------------------------------------ fog
def fog_layer(size, amount, t, seed=3, scale=6):
    """White mist over the whole frame (amount 0..1), drifting."""
    w, h = size[0] // scale, size[1] // scale
    lay = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lay)
    for i in range(36):
        cx = (h01(i, seed) * w + t * 30 * (0.5 + h01(i, seed + 1))) % (w + 80) - 40
        cy = h01(i, seed + 2) * h
        r = (0.08 + 0.12 * h01(i, seed + 3)) * w
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=int(150 + 100 * h01(i, seed + 4)))
    lay = lay.filter(ImageFilter.GaussianBlur(w * 0.05)).resize(size)
    a = lay.point(lambda v: int(min(255, v * amount * 0.85 + 60 * amount)))
    out = Image.new("RGBA", size, (236, 242, 248, 0))
    out.putalpha(a)
    return out
