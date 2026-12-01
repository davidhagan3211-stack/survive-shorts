"""Props: each is fn(d, cam, t, p) -> anchors (incl. "box" for the camera). With d=None it only returns anchors.

p always has x, y (world; y = where it stands / its centre), scale (1), facing (1 or -1), plus its own fields.
Add a prop: write a function, add it to PROPS. Plans use them by name: {"type": "raft", "track": [...]}.
"""
import math

from .core import INK, WHITE, arc, bezier, circ, col, font, hashf, mix, oval, poly, rrect, shade, stick


def _s(p):
    return p.get("scale", 1.0), (1 if p.get("facing", 1) >= 0 else -1)


def helicopter(d, c, t, p):
    x, y = p["x"], p["y"]
    s, f = _s(p)
    a = dict(hook=(x - 18 * f * s, y + 82 * s), box=(x - 330 * s, y - 110 * s, x + 160 * s, y + 100 * s))
    if d is None:
        return a
    red = col(p.get("color", "#e23b3b"))
    poly(d, c, [(x - f * 90 * s, y - 20 * s), (x - f * 300 * s, y - 34 * s), (x - f * 312 * s, y - 8 * s),
                (x - f * 90 * s, y + 24 * s)], red)
    poly(d, c, [(x - f * 280 * s, y - 32 * s), (x - f * 312 * s, y - 100 * s), (x - f * 334 * s, y - 100 * s),
                (x - f * 312 * s, y - 8 * s)], shade(red, 0.85))
    r = 38 * s * abs(math.cos(t * 31))
    stick(d, c, [(x - f * 312 * s, y - 24 * s - r), (x - f * 312 * s, y - 24 * s + r)], 7 * s, (70, 70, 82))
    for dx in (-62, 62):
        stick(d, c, [(x + dx * s, y + 56 * s), (x + dx * 0.8 * s, y + 88 * s)], 9 * s)
    stick(d, c, [(x - 128 * s, y + 88 * s), (x + 128 * s, y + 88 * s)], 10 * s)
    oval(d, c, x, y, 126 * s, 68 * s, red)
    oval(d, c, x + f * 58 * s, y - 14 * s, 54 * s, 36 * s, (160, 226, 255), w=8)
    oval(d, c, x + f * 70 * s, y - 24 * s, 18 * s, 10 * s, WHITE, line=None)
    stick(d, c, [(x - f * 40 * s, y - 2 * s), (x - f * 40 * s, y + 40 * s)], 12 * s, WHITE)
    stick(d, c, [(x - f * 61 * s, y + 19 * s), (x - f * 19 * s, y + 19 * s)], 12 * s, WHITE)
    stick(d, c, [(x, y - 68 * s), (x, y - 92 * s)], 12 * s)
    span = 280 * s * (0.3 + 0.7 * abs(math.cos(t * 27)))                   # spinning blades
    stick(d, c, [(x - span, y - 94 * s), (x + span, y - 94 * s)], 11 * s, (52, 52, 60))
    for k in (-1, 1):                                                      # motion blur ghosts
        stick(d, c, [(x - span * 0.7, y - 94 * s + k * 8 * s), (x + span * 0.7, y - 94 * s + k * 8 * s)], 3 * s,
              (120, 120, 135))
    return a


def flame(d, c, t, p):
    x, y, size = p["x"], p["y"], p.get("size", 1.0) * 120
    a = dict(top=(x, y - size), box=(x - size * 0.5, y - size * 1.1, x + size * 0.5, y + 10))
    if d is None or size < 2:
        return a
    h = size * (1 + 0.16 * math.sin(t * 23) + 0.1 * math.sin(t * 37 + 1))
    sway = 0.2 * size * math.sin(t * 9)
    for k, cl in ((1.0, (255, 104, 10)), (0.72, (255, 186, 0)), (0.42, (255, 248, 196))):
        r, hh = 0.44 * size * k, h * k
        pts = [(x + r * math.cos(q), y - r * 0.2 + r * 0.8 * math.sin(q)) for q in [i * math.pi / 8 for i in range(9)]]
        pts += [(x - r * 0.62, y - hh * 0.5), (x + sway * k, y - hh), (x + r * 0.62, y - hh * 0.5)]
        poly(d, c, pts, cl, line=INK if k == 1.0 else None, w=6)
    return a


def campfire(d, c, t, p):
    x, y = p["x"], p["y"]
    a = dict(top=(x, y - 160), box=(x - 110, y - 170, x + 110, y + 20))
    if d is None:
        return a
    for k in (-1, 1):
        stick(d, c, [(x - 90 * k, y + 6), (x + 70 * k, y - 26)], 22, (120, 74, 40), line=INK, lw=5)
    flame(d, c, t, dict(x=x, y=y - 12, size=p.get("size", 1.1)))
    return a


def shoe_puddles(d, c, t, p):
    x, y, gap, sink = p["x"], p["y"], p.get("gap", 74), p.get("sink", 0.0)
    a = dict(l=(x - gap, y), r=(x + gap, y), c=(x, y), box=(x - gap - 70, y - 40, x + gap + 70, y + 30))
    if d is None or p.get("show", 1) < 0.5:
        return a
    for k in (-1, 1):
        px = x + k * gap
        oval(d, c, px, y + 6 + 8 * sink, 58 * (1 - 0.5 * sink), 13 * (1 - sink) + 2, (255, 236, 214), w=6)
        circ(d, c, px - 16, y + 2 + 6 * sink, 7 * (1 - sink) + 1, WHITE, line=None)
        if p.get("bubble", 0) > 0:                 # little "blub" bubbles as they sink
            u = (t * 1.6 + (k + 1) * 0.3) % 1
            circ(d, c, px + 10, y - 30 * u, 12 * u + 3, (255, 236, 214), w=4)
    return a


def raft(d, c, t, p):
    x, y, w = p["x"], p["y"], p.get("w", 420)
    a = dict(top=(x, y), box=(x - w / 2 - 20, y - 20, x + w / 2 + 20, y + 70))
    if d is None:
        return a
    for i in range(7):
        px = x - w / 2 + (i + 0.5) * w / 7
        rrect(d, c, px - w / 14 + 2, y - 8, px + w / 14 - 2, y + 46, 12, mix((168, 112, 60), (140, 92, 48), i % 2), w=7)
    for k in (-1, 1):
        stick(d, c, [(x - w / 2 + 10, y + 19 + k * 12), (x + w / 2 - 10, y + 19 + k * 12)], 8, (222, 196, 120))
    return a


def shark_fin(d, c, t, p):
    x, y = p["x"], p["y"]
    s, f = _s(p)
    a = dict(top=(x, y - 120 * s), box=(x - 120 * s, y - 130 * s, x + 120 * s, y + 20))
    if d is None:
        return a
    poly(d, c, [(x - f * 70 * s, y), (x + f * 20 * s, y - 120 * s), (x + f * 70 * s, y)], (92, 106, 126))
    for k in range(3):
        u = (t * 1.2 + k / 3) % 1
        arc(d, c, x - f * (80 + 90 * u) * s, y + 4, 40 * s, 10 * s, 180, 360, mix(WHITE, (110, 170, 220), u), 6)
    return a


def palm_tree(d, c, t, p):
    x, y, h = p["x"], p["y"], p.get("h", 520)
    sway = 14 * math.sin(t * 1.1 + x)
    top = (x + 60 + sway, y - h)
    a = dict(top=top, box=(x - 260, y - h - 120, x + 320, y + 10))
    if d is None:
        return a
    stick(d, c, bezier((x, y), (x - 30, y - h * 0.5), top), 34, (150, 100, 56), line=INK, lw=6)
    for i, ang in enumerate((-160, -120, -60, -20, 20, 70)):
        r = math.radians(ang + sway)
        tip = (top[0] + math.cos(r) * 240, top[1] + math.sin(r) * 120 + 70)
        mid = (top[0] + math.cos(r) * 130, top[1] - 50)
        poly(d, c, [top, mid, tip, (mid[0], mid[1] + 40)], mix((60, 170, 80), (40, 140, 64), i % 2), w=7)
    for k in (-1, 1):
        circ(d, c, top[0] + k * 22, top[1] + 20, 20, (120, 80, 40), w=6)
    return a


def cactus(d, c, t, p):
    x, y, h = p["x"], p["y"], p.get("h", 300)
    a = dict(top=(x, y - h), box=(x - 110, y - h - 30, x + 110, y + 10))
    if d is None:
        return a
    g = (66, 164, 84)
    rrect(d, c, x - 34, y - h, x + 34, y + 6, 34, g)
    for k, hh in ((-1, 0.55), (1, 0.7)):
        rrect(d, c, x + k * 34, y - h * hh, x + k * 90, y - h * hh + 36, 18, g)
        rrect(d, c, x + k * 58, y - h * hh - 100, x + k * 92, y - h * hh + 36, 18, g)
    for i in range(4):
        stick(d, c, [(x - 10 + i * 7, y - h + 40 + i * 50), (x - 4 + i * 7, y - h + 52 + i * 50)], 4, shade(g, 0.7))
    return a


def iceberg(d, c, t, p):
    x, y, w = p["x"], p["y"], p.get("w", 360)
    a = dict(top=(x, y - w * 0.7), box=(x - w / 2, y - w * 0.75, x + w / 2, y + 20))
    if d is None:
        return a
    poly(d, c, [(x - w / 2, y), (x - w * 0.3, y - w * 0.5), (x - w * 0.05, y - w * 0.72), (x + w * 0.2, y - w * 0.45),
                (x + w / 2, y)], (232, 246, 255))
    poly(d, c, [(x - w * 0.05, y - w * 0.72), (x + w * 0.2, y - w * 0.45), (x + w / 2, y), (x + w * 0.05, y)],
         (190, 222, 245), line=None)
    return a


def igloo(d, c, t, p):
    x, y = p["x"], p["y"]
    a = dict(door=(x + 80, y), box=(x - 200, y - 200, x + 200, y + 10))
    if d is None:
        return a
    d.chord(c.box(x - 190, y - 190, x + 190, y + 190), 180, 360, fill=(240, 248, 255), outline=INK, width=c.w(11))
    for k in range(1, 4):
        arc(d, c, x, y, 190 - k * 2, 190 - k * 50, 190, 350, (190, 214, 235), 5)
    d.chord(c.box(x + 40, y - 80, x + 130, y + 80), 180, 360, fill=(60, 80, 110), outline=INK, width=c.w(9))
    return a


def rocket(d, c, t, p):
    x, y = p["x"], p["y"]
    s, _ = _s(p)
    a = dict(top=(x, y - 420 * s), door=(x, y - 200 * s), box=(x - 140 * s, y - 440 * s, x + 140 * s, y + 40))
    if d is None:
        return a
    if p.get("thrust", 0) > 0:
        flame(d, c, t, dict(x=x, y=y + 120 * s * p["thrust"], size=1.6 * s * p["thrust"]))
    for k in (-1, 1):
        poly(d, c, [(x + k * 70 * s, y - 120 * s), (x + k * 140 * s, y), (x + k * 60 * s, y - 20 * s)], (226, 60, 60))
    poly(d, c, [(x - 70 * s, y - 330 * s), (x + 70 * s, y - 330 * s), (x + 70 * s, y), (x - 70 * s, y)], (236, 238, 244))
    poly(d, c, [(x - 70 * s, y - 330 * s), (x, y - 430 * s), (x + 70 * s, y - 330 * s)], (226, 60, 60))
    circ(d, c, x, y - 230 * s, 38 * s, (150, 210, 255), w=9)
    return a


def crate(d, c, t, p):
    x, y, sz = p["x"], p["y"], p.get("size", 140)
    a = dict(top=(x, y - sz), box=(x - sz / 2, y - sz, x + sz / 2, y))
    if d is None:
        return a
    rrect(d, c, x - sz / 2, y - sz, x + sz / 2, y, 8, (196, 140, 72))
    stick(d, c, [(x - sz / 2 + 12, y - sz + 12), (x + sz / 2 - 12, y - 12)], 10, (150, 100, 50))
    stick(d, c, [(x + sz / 2 - 12, y - sz + 12), (x - sz / 2 + 12, y - 12)], 10, (150, 100, 50))
    return a


def ladder(d, c, t, p):
    x, y, h = p["x"], p["y"], p.get("h", 600)
    a = dict(top=(x, y - h), box=(x - 70, y - h, x + 70, y))
    if d is None:
        return a
    for k in (-1, 1):
        stick(d, c, [(x + k * 50, y), (x + k * 50, y - h)], 14, (180, 130, 70), line=INK, lw=5)
    for yy in range(int(y - 40), int(y - h), -70):
        stick(d, c, [(x - 50, yy), (x + 50, yy)], 10, (200, 150, 84), line=INK, lw=4)
    return a


def sign(d, c, t, p):
    x, y, text = p["x"], p["y"], str(p.get("text", "DANGER"))
    a = dict(top=(x, y - 330), box=(x - 190, y - 340, x + 190, y))
    if d is None:
        return a
    stick(d, c, [(x, y), (x, y - 220)], 18, (150, 100, 50), line=INK, lw=5)
    rrect(d, c, x - 180, y - 330, x + 180, y - 200, 16, (255, 222, 60))
    fx, fy = c.p(x, y - 265)
    d.text((fx, fy), text, font=font(c.l(48)), fill=INK, anchor="mm")
    return a


def boulder(d, c, t, p):
    x, y, r = p["x"], p["y"], p.get("r", 120)
    a = dict(top=(x, y - 2 * r), box=(x - r, y - 2 * r, x + r, y))
    if d is None:
        return a
    poly(d, c, [(x + r * math.cos(q) * (0.85 + 0.15 * hashf(i, 3)), y - r + r * math.sin(q) * (0.85 + 0.15 * hashf(i, 4)))
                for i, q in enumerate([j * math.pi / 6 for j in range(12)])], (120, 110, 118))
    return a


def tree(d, c, t, p):
    x, y, h = p["x"], p["y"], p.get("h", 560)
    sway = 10 * math.sin(t * 1.2 + x)
    a = dict(top=(x, y - h), box=(x - 220, y - h - 60, x + 220, y + 10))
    if d is None:
        return a
    stick(d, c, [(x, y), (x + sway * 0.3, y - h * 0.6)], 46, (120, 80, 44), line=INK, lw=6)
    for i, (dx, dy, r) in enumerate(((-90, -0.62, 130), (90, -0.66, 120), (0, -0.86, 150))):
        circ(d, c, x + dx + sway, y + dy * h, r, mix((52, 150, 70), (40, 126, 58), i % 2))
    return a


def car(d, c, t, p):
    x, y = p["x"], p["y"]
    s, f = _s(p)
    a = dict(top=(x, y - 190 * s), box=(x - 230 * s, y - 200 * s, x + 230 * s, y + 10))
    if d is None:
        return a
    body = col(p.get("color", "#2f8fe0"))
    poly(d, c, [(x - 220 * s, y - 50 * s), (x - 210 * s, y - 120 * s), (x - 100 * s, y - 130 * s),
                (x - 60 * s, y - 190 * s), (x + 90 * s, y - 190 * s), (x + 140 * s, y - 125 * s),
                (x + 220 * s, y - 110 * s), (x + 220 * s, y - 50 * s)], body)
    poly(d, c, [(x - 40 * s, y - 175 * s), (x + 80 * s, y - 175 * s), (x + 115 * s, y - 128 * s),
                (x - 70 * s, y - 128 * s)], (170, 226, 255), w=7)
    spin = t * 8
    for k in (-1, 1):
        circ(d, c, x + k * 130 * s, y - 40 * s, 46 * s, (40, 40, 48))
        circ(d, c, x + k * 130 * s, y - 40 * s, 18 * s, (200, 200, 210), w=5)
        stick(d, c, [(x + k * 130 * s + 30 * s * math.cos(spin), y - 40 * s + 30 * s * math.sin(spin)),
                     (x + k * 130 * s - 30 * s * math.cos(spin), y - 40 * s - 30 * s * math.sin(spin))], 6 * s, (90, 90, 100))
    return a


def lamp_post(d, c, t, p):
    x, y = p["x"], p["y"]
    a = dict(top=(x, y - 560), box=(x - 90, y - 580, x + 90, y))
    if d is None:
        return a
    stick(d, c, [(x, y), (x, y - 540), (x + 60, y - 560)], 18, (60, 64, 76))
    oval(d, c, x + 70, y - 540, 34, 18, (255, 236, 150) if p.get("on", 0) else (210, 210, 200))
    return a


def satellite(d, c, t, p):
    x, y = p["x"], p["y"]
    a = dict(top=(x, y - 60), box=(x - 210, y - 70, x + 210, y + 70))
    if d is None:
        return a
    for k in (-1, 1):
        rrect(d, c, x + k * 70, y - 40, x + k * 200, y + 40, 6, (70, 110, 200))
        stick(d, c, [(x + k * 100, y - 40), (x + k * 100, y + 40)], 4, (150, 180, 240))
    rrect(d, c, x - 60, y - 55, x + 60, y + 55, 14, (220, 220, 230))
    return a


def lifebuoy(d, c, t, p):
    x, y = p["x"], p["y"]
    a = dict(top=(x, y - 70), box=(x - 75, y - 75, x + 75, y + 75))
    if d is None:
        return a
    circ(d, c, x, y, 70, (240, 70, 60), w=9)
    circ(d, c, x, y, 34, (70, 140, 200), w=8)
    for q in (45, 135, 225, 315):
        r = math.radians(q)
        stick(d, c, [(x + 38 * math.cos(r), y + 38 * math.sin(r)), (x + 66 * math.cos(r), y + 66 * math.sin(r))], 16, WHITE)
    return a


def pole(d, c, t, p):
    """A stick / fishing rod held in a hand, with an optional line and something dangling from it."""
    x, y = p["x"], p["y"]
    ang = math.radians(p.get("angle", 25))
    ln = p.get("length", 300)
    tip = (x + math.sin(ang) * ln, y - math.cos(ang) * ln)
    line = p.get("line", 140)
    sway = 14 * math.sin(t * 2.6)
    end = (tip[0] + sway, tip[1] + line)
    a = dict(tip=tip, end=end, box=(min(x, tip[0]) - 60, tip[1] - 40, max(x, tip[0]) + 60, max(y, end[1]) + 60))
    if d is None:
        return a
    stick(d, c, [(x, y), tip], 12, (150, 100, 52), line=INK, lw=4)
    if line > 0:
        stick(d, c, [tip, end], 4, (60, 60, 60))
        item = p.get("item", "shoe")
        ex, ey = end
        if item == "shoe":
            oval(d, c, ex, ey + 14, 36, 19, WHITE)
            stick(d, c, [(ex - 26, ey + 22), (ex + 26, ey + 22)], 5, (190, 190, 200))
        elif item == "fish":
            oval(d, c, ex, ey + 30, 22, 40, (255, 150, 60))
            poly(d, c, [(ex, ey + 66), (ex - 20, ey + 92), (ex + 20, ey + 92)], (255, 150, 60))
        elif item == "flag":
            poly(d, c, [(ex, ey), (ex + 90, ey + 25), (ex, ey + 50)], (240, 70, 60))
        elif item == "bucket":
            poly(d, c, [(ex - 34, ey + 10), (ex + 34, ey + 10), (ex + 26, ey + 70), (ex - 26, ey + 70)], (120, 160, 210))
    return a


def pan(d, c, t, p):
    """A frying pan, usually held in a hand ("attach": "rosa.hand_r"); angle 0 = handle pointing down."""
    x, y = p["x"], p["y"]
    ang = math.radians(p.get("angle", 160))
    ln = 110 * p.get("scale", 1.0)
    cx, cy = x + math.sin(ang) * ln, y + math.cos(ang) * ln
    r = 62 * p.get("scale", 1.0)
    a = dict(top=(cx, cy - r), c=(cx, cy), box=(cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20))
    if d is None:
        return a
    stick(d, c, [(x, y), (cx - math.sin(ang) * r * 0.8, cy - math.cos(ang) * r * 0.8)], 16, (60, 40, 30), line=INK, lw=4)
    circ(d, c, cx, cy, r, (70, 72, 82))
    circ(d, c, cx - r * 0.25, cy - r * 0.25, r * 0.35, (110, 112, 124), line=None)
    if p.get("clang", 0) > 0:                        # impact lines when it is banged
        for q in range(6):
            aa = q * math.pi / 3 + t * 2
            stick(d, c, [(cx + math.cos(aa) * (r + 14), cy + math.sin(aa) * (r + 14)),
                         (cx + math.cos(aa) * (r + 40), cy + math.sin(aa) * (r + 40))], 7, (255, 222, 0))
    return a


PROPS = dict(helicopter=helicopter, flame=flame, campfire=campfire, shoe_puddles=shoe_puddles, raft=raft,
             shark_fin=shark_fin, palm_tree=palm_tree, cactus=cactus, iceberg=iceberg, igloo=igloo, rocket=rocket,
             crate=crate, ladder=ladder, sign=sign, boulder=boulder, tree=tree, car=car, lamp_post=lamp_post,
             satellite=satellite, lifebuoy=lifebuoy, pole=pole, pan=pan)


def rope(d, c, t, a, b, drop=1.0, sway=1.0):
    """A rope from a to b that lowers (drop 0..1) and swings; returns where its end is (the hook)."""
    end = (a[0] + (b[0] - a[0]) * drop, a[1] + (b[1] - a[1]) * drop)
    mid = ((a[0] + end[0]) / 2 + 26 * sway * math.sin(t * 2.4), (a[1] + end[1]) / 2 + 10)
    if d is not None and drop > 0.01:
        stick(d, c, bezier(a, mid, end, 18), 9, (176, 126, 70), line=INK, lw=4)
        arc(d, c, end[0], end[1] + 12, 18, 18, 330, 210, (120, 126, 138), 9)
    return end
