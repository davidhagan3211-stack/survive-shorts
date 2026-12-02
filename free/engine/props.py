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
    """Sways in the wind (the storm). Anchor `mid` = the trunk halfway up (a string can snag there)."""
    x, y, h = p["x"], p["y"], p.get("h", 300)
    lean = (6 + 22 * p.get("wind", 0)) * math.sin(t * (1.3 + 5 * p.get("wind", 0)) + x * 0.01) * (h / 300)
    a = dict(top=(x + lean, y - h), mid=(x + lean * 0.45, y - h * 0.45), box=(x - 110, y - h - 30, x + 110, y + 10))
    if d is None:
        return a
    g = (66, 164, 84)
    L = lambda yy: x + lean * (y - yy) / h  # noqa: E731     (higher = leans more)
    poly(d, c, [(x - 34, y + 6), (x + 34, y + 6), (L(y - h + 30) + 34, y - h + 30), (L(y - h) + 20, y - h),
                (L(y - h) - 20, y - h), (L(y - h + 30) - 34, y - h + 30)], g)
    for k, hh in ((-1, 0.55), (1, 0.7)):
        yy = y - h * hh
        rrect(d, c, L(yy) + k * 34, yy, L(yy) + k * 90, yy + 36, 18, g)
        rrect(d, c, L(yy - 100) + k * 58, yy - 100, L(yy - 100) + k * 92, yy + 36, 18, g)
    for i in range(4):
        yy = y - h + 40 + i * 50
        stick(d, c, [(L(yy) - 10 + i * 7, yy), (L(yy) - 4 + i * 7, yy + 12)], 4, shade(g, 0.7))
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


def _fit_lines(text, width, size):
    """Split text into 1-2 lines and shrink the font until every line fits `width` (world units)."""
    from PIL import Image, ImageDraw
    m = ImageDraw.Draw(Image.new("L", (1, 1)))
    words = text.split()
    options = [[text]] + [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
    best = None
    for lines in options:
        sz = size
        while sz > 18 and max(m.textlength(ln, font=font(sz)) for ln in lines) > width:
            sz -= 2
        if len(lines) == 2:
            sz = min(sz, size * 0.8)
        if best is None or sz > best[1] + 4:
            best = (lines, sz)
    return best


def sign(d, c, t, p):
    """A roadside sign; the text always fits inside the board (1-2 lines, the font shrinks). w = board width."""
    x, y, text = p["x"], p["y"], str(p.get("text", "DANGER"))
    s, _ = _s(p)
    w = p.get("w", 400) * s
    lines, sz = _fit_lines(text, w - 44 * s, 64 * s)
    bh = (60 + 70 * len(lines)) * s if len(lines) == 2 else 130 * s
    top = y - 220 * s - bh
    a = dict(top=(x, top), box=(x - w / 2 - 12, top - 12, x + w / 2 + 12, y))
    if d is None:
        return a
    stick(d, c, [(x, y), (x, y - 230 * s)], 18 * s, (150, 100, 50), line=INK, lw=5)
    rrect(d, c, x - w / 2, top, x + w / 2, y - 220 * s, 16, col(p.get("color", "#ffde3c")))
    for i, ln in enumerate(lines):
        ly = top + bh / 2 + (i - (len(lines) - 1) / 2) * sz * 1.05
        fx_, fy = c.p(x, ly)
        d.text((fx_, fy), ln, font=font(c.l(sz)), fill=INK, anchor="mm")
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
    """A small car facing `facing` (1 = nose to the right). Wheels turn with its x movement, the body bounces while
    it drives (vx), `driver` 1 shows a head in the window (driver_hair colour, spiky hair), `dust` 0..1 dirt,
    `engine` 1 = exhaust puffs. Anchors: back (rear bumper, tie a string here), front, door, top."""
    x, y = p["x"], p["y"]
    s, f = _s(p)
    moving = min(1.0, abs(p.get("vx", 0)) / 200)
    by = y - (5 * math.sin(t * 19) + 3 * math.sin(t * 31)) * moving * s           # suspension bounce
    X = lambda dx: x + f * dx * s  # noqa: E731
    a = dict(top=(x, by - 190 * s), back=(X(-222), by - 70 * s), front=(X(222), by - 70 * s), door=(X(10), by - 100 * s),
             box=(x - 240 * s, by - 210 * s, x + 240 * s, y + 10))
    if d is None:
        return a
    body = col(p.get("color", "#2f8fe0"))
    if p.get("engine", 0):                                                        # exhaust puffs at the back
        for k in range(3):
            u = (t * 1.8 + k / 3) % 1
            circ(d, c, X(-235 - 90 * u), by - 46 * s - 30 * u * s, (10 + 26 * u) * s, mix((150, 150, 156), (225, 225, 230), u), w=4)
    poly(d, c, [(X(-220), by - 50 * s), (X(-210), by - 120 * s), (X(-100), by - 130 * s),
                (X(-60), by - 190 * s), (X(90), by - 190 * s), (X(140), by - 125 * s),
                (X(220), by - 110 * s), (X(220), by - 50 * s)], body)
    poly(d, c, [(X(-40), by - 175 * s), (X(80), by - 175 * s), (X(115), by - 128 * s),
                (X(-70), by - 128 * s)], (170, 226, 255), w=7)
    if p.get("driver", 0):                                                        # someone at the wheel
        hx, hy = X(30), by - 150 * s
        d.rectangle(c.box(X(-36), by - 172 * s, X(108), by - 131 * s), fill=(170, 226, 255))
        circ(d, c, hx, hy, 34 * s, WHITE, w=6)
        hc = col(p.get("driver_hair", "#2a1c14"))
        poly(d, c, [(hx - 30 * s, hy - 12 * s), (hx - 22 * s, hy - 44 * s), (hx - 8 * s, hy - 32 * s), (hx, hy - 48 * s),
                    (hx + 10 * s, hy - 32 * s), (hx + 24 * s, hy - 44 * s), (hx + 30 * s, hy - 12 * s)], hc, w=4)
        for k in (-1, 1):
            circ(d, c, hx + (k * 12 + 8 * f) * s, hy, 5 * s, INK, line=None)
        rrect(d, c, X(-56), by - 135 * s, X(118), by - 124 * s, 3, (170, 226, 255), line=None)
    stick(d, c, [(X(-20), by - 118 * s), (X(-20), by - 60 * s)], 5 * s, shade(body, 0.7))      # door line
    stick(d, c, [(X(10), by - 98 * s), (X(40), by - 98 * s)], 7 * s, shade(body, 0.6))         # handle
    circ(d, c, X(205), by - 92 * s, 14 * s, (255, 240, 170), w=5)                              # headlight
    rrect(d, c, X(-232) if f > 0 else X(-214), by - 66 * s, X(-214) if f > 0 else X(-232), by - 50 * s, 3, (90, 90, 100), w=4)
    dust = p.get("dust", 0)
    if dust > 0.02:                                                               # dirt splats
        for i in range(int(4 + 14 * dust)):
            px, py = X(-200 + 400 * hashf(i, 61)), by - 60 * s - 60 * s * hashf(i, 62)
            oval(d, c, px, py, (10 + 14 * hashf(i, 63)) * s, 7 * s, mix(body, (190, 150, 100), 0.85), line=None)
    spin = -f * p["x"] / (46 * s)                                                # wheels roll with the distance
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


def yarn(d, c, t, p):
    """A ball of string / wool. y = its CENTRE. It turns as it moves (rolling), plus `spin` extra turns.
    In a hand: "attach": "omar.hand_r", "dy": 10. Rolling on the ground: y = ground - r."""
    x, y, r = p["x"], p["y"], p.get("r", 40) * p.get("scale", 1.0)
    a = dict(c=(x, y), top=(x, y - r), box=(x - r - 14, y - r - 14, x + r + 14, y + r + 14))
    if d is None:
        return a
    cl = col(p.get("color", "#1f8fff"))
    ang = p["x"] / max(8, r) + p.get("spin", 0) * 2 * math.pi
    circ(d, c, x, y, r, cl, w=8)
    for k in range(4):                                         # wound strands, turning with the ball
        q = ang + k * math.pi / 4
        rx, ry = r * 0.82, r * (0.25 + 0.2 * k)
        pts = [(x + math.cos(q) * rx * math.cos(u) - math.sin(q) * ry * math.sin(u),
                y + math.sin(q) * rx * math.cos(u) + math.cos(q) * ry * math.sin(u)) for u in [i * 0.35 for i in range(10)]]
        stick(d, c, pts, 4, shade(cl, 0.65))
    circ(d, c, x - r * 0.3, y - r * 0.35, r * 0.18, mix(cl, WHITE, 0.6), line=None)
    return a


def tangle(d, c, t, p):
    """Loops of string knotted around a point (a snag on a cactus, legs caught): attach it to the point."""
    x, y, sz = p["x"], p["y"], p.get("size", 1.0)
    a = dict(c=(x, y), box=(x - 70 * sz, y - 50 * sz, x + 70 * sz, y + 50 * sz))
    if d is None or sz < 0.05:
        return a
    cl = col(p.get("color", "#1f8fff"))
    for k in range(4):
        q = k * 0.8 + 0.25 * math.sin(t * 9 + k) * p.get("wiggle", 1)
        rx, ry = (52 - 6 * k) * sz, (16 + 6 * k) * sz
        pts = [(x + rx * math.cos(u) * math.cos(q) - ry * math.sin(u) * math.sin(q),
                y + rx * math.cos(u) * math.sin(q) + ry * math.sin(u) * math.cos(q)) for u in [i * 0.4 for i in range(17)]]
        stick(d, c, pts, 9, cl, line=INK, lw=3)
    return a


def fox(d, c, t, p):
    """A desert fox. y = the ground. Legs trot when it moves (vx), `sniff` 1 = nose down, `eyes` 1 = only two
    glowing eyes in the dark (it hides), `scale`, `facing`. Anchors: mouth (it can carry things), head, top."""
    x, y = p["x"], p["y"]
    s, f = _s(p)
    vx = p.get("vx", 0)
    sniff = p.get("sniff", 0) * (0.6 + 0.4 * math.sin(t * 9))
    head = (x + f * 120 * s, y - 150 * s + 50 * sniff * s)
    mouth = (head[0] + f * 62 * s, head[1] + 22 * s)
    a = dict(head=head, mouth=mouth, top=(head[0], head[1] - 90 * s), box=(x - 200 * s, y - 260 * s, x + 220 * s, y + 10))
    if d is None:
        return a
    if p.get("eyes", 0) > 0.5:                                 # just glowing eyes in the dark
        blink = (t % 2.6) < 0.12
        for k in (-1, 1):
            ex = head[0] + k * 30 * s
            if blink:
                stick(d, c, [(ex - 12 * s, head[1]), (ex + 12 * s, head[1])], 6, (255, 236, 90))
            else:
                oval(d, c, ex, head[1], 30 * s, 22 * s, mix((255, 236, 90), (40, 40, 60), 0.75), line=None)  # glow
                oval(d, c, ex, head[1], 20 * s, 15 * s, (255, 236, 90), line=None)
                circ(d, c, ex + 3 * f * s, head[1], 6 * s, INK, line=None)
        return a
    orange, light = col(p.get("color", "#f08a2c")), (255, 244, 226)
    ph = p["x"] / (38 * s) if abs(vx) > 20 else 0.0           # trot with the distance moved
    for k, dx in enumerate((-70, -40, 50, 80)):                # legs (back pair darker)
        sw = 30 * s * math.sin(ph + k * math.pi / 2 + (math.pi if k % 2 else 0))
        stick(d, c, [(x + f * dx * s, y - 70 * s), (x + f * dx * s + sw, y - 4 * s)], 12 * s,
              shade(orange, 0.7) if k in (0, 2) else orange, line=INK, lw=4)
    tail_w = 8 * math.sin(t * 5)
    poly(d, c, [(x - f * 80 * s, y - 100 * s), (x - f * 170 * s, y - 130 * s - tail_w * s), (x - f * 215 * s, y - 80 * s + tail_w * s),
                (x - f * 160 * s, y - 70 * s)], orange, w=6)
    poly(d, c, [(x - f * 190 * s, y - 108 * s - tail_w * s), (x - f * 215 * s, y - 80 * s + tail_w * s),
                (x - f * 175 * s, y - 80 * s)], light, w=5)
    oval(d, c, x, y - 100 * s, 105 * s, 45 * s, orange, w=8)
    oval(d, c, x + f * 60 * s, y - 88 * s, 34 * s, 24 * s, light, line=None)
    hx, hy = head
    for k in (-1, 1):                                          # big ears
        ex = hx + k * 26 * s
        poly(d, c, [(ex - 22 * s, hy - 30 * s), (ex + k * 8 * s, hy - 95 * s), (ex + 22 * s, hy - 30 * s)], orange, w=6)
        poly(d, c, [(ex - 10 * s, hy - 36 * s), (ex + k * 6 * s, hy - 76 * s), (ex + 10 * s, hy - 36 * s)], (255, 190, 190), line=None)
    circ(d, c, hx, hy, 44 * s, orange, w=7)
    poly(d, c, [(hx + f * 20 * s, hy - 6 * s), (hx + f * 74 * s, hy + 16 * s), (hx + f * 20 * s, hy + 30 * s)], light, w=6)
    circ(d, c, hx + f * 72 * s, hy + 15 * s, 8 * s, INK, line=None)
    for k in (-1, 1):
        circ(d, c, hx + f * 8 * s + k * 16 * s, hy - 6 * s, 6 * s, INK, line=None)
    return a


def footprints(d, c, t, p):
    """Prints in the sand. shape "line" (from x to x1) or "circle" (round x, rx wide, ry deep: a loop on the
    ground). n prints; reveal 0..1 = how many are made yet (in walking order); fade 0..1 = sand covers them
    (the oldest go first); kind shoe | paw."""
    x, y, n = p["x"], p["y"], int(p.get("n", 12))
    shape = p.get("shape", "line")
    rx, ry = p.get("rx", 330), p.get("ry", 70)
    pts = []
    for i in range(n):
        u = i / max(1, n - 1)
        if shape == "circle":
            q = 2 * math.pi * i / n + p.get("start", 0)
            pts.append((x + rx * math.cos(q), y + 30 + ry * math.sin(q) + (6 if i % 2 else -6)))
        else:
            pts.append((x + (p.get("x1", x + 800) - x) * u, y + 26 + (10 if i % 2 else -6)))
    xs = [q[0] for q in pts] or [x]
    a = dict(c=(x, y), box=(min(xs) - 40, y - 20, max(xs) + 40, y + 40 + (ry if shape == "circle" else 0)))
    if d is None:
        return a
    shown = int(round(p.get("reveal", 1) * n))
    fade = p.get("fade", 0)
    base = col(p.get("color", "#b98a56"))
    sand = col(p.get("sand", "#f6d08a"))
    for i, (px, py) in enumerate(pts[:shown]):
        k = 1 - min(1.0, max(0.0, fade * 1.6 - (i / max(1, n)) * 0.6))       # oldest first
        if k < 0.04:
            continue
        cl = mix(sand, base, k)
        if p.get("kind", "shoe") == "paw":
            oval(d, c, px, py, 12 * k + 3, 7 * k + 2, cl, line=None)
            for j in (-1, 0, 1):
                circ(d, c, px + j * 10, py - 10, 4 * k + 1, cl, line=None)
        else:
            sz = p.get("size", 1.0)
            oval(d, c, px, py, (26 * k + 4) * sz, (9 * k + 2) * sz, cl, line=None)
    return a


def dune(d, c, t, p):
    """A sand hill actors can walk over (the director lifts anyone standing on it). w wide, h high, y = ground."""
    x, y, w, h = p["x"], p["y"], p.get("w", 900), p.get("h", 260)
    a = dict(top=(x, y - h), box=(x - w / 2, y - h - 20, x + w / 2, y + 10))
    if d is None:
        return a
    tod = p.get("tod", 0)
    day, dusk, night = (248, 206, 128), (240, 170, 104), (112, 92, 118)
    cl = mix(day, dusk, min(tod, 1)) if tod <= 1 else mix(dusk, night, tod - 1)
    pts = [(x + w / 2 * u, y - dune_h(p, x + w / 2 * u)) for u in [i / 24 - 1 for i in range(49)]]
    poly(d, c, pts + [(x + w / 2, y + 60), (x - w / 2, y + 60)], cl, line=None)
    stick(d, c, pts, 8)
    poly(d, c, [(x + w / 2 * u, y - dune_h(p, x + w / 2 * u)) for u in [i / 24 for i in range(25)]]
         + [(x + w / 2, y + 40), (x, y + 40)], shade(cl, 0.9), line=None)          # shady side
    for i in range(3):                                                             # wind ripples
        xx = x - w * 0.3 + i * w * 0.18
        arc(d, c, xx, y - dune_h(p, xx) + 40, 60, 10, 200, 340, shade(cl, 0.82), 5)
    return a


def dune_h(p, xx):
    """Height of a dune above the ground at world x (0 off the dune)."""
    w, h = p.get("w", 900), p.get("h", 260)
    u = (xx - p["x"]) / (w / 2)
    return h * (0.5 + 0.5 * math.cos(math.pi * u)) if abs(u) < 1 else 0.0


def road(d, c, t, p):
    """A desert road along the ground from x to x1 (cars drive on it: put the car's y at the road's y)."""
    x, x1, y = p["x"], p.get("x1", p["x"] + 3000), p["y"]
    a = dict(c=((x + x1) / 2, y), box=(x, y - 20, x1, y + 80))
    if d is None:
        return a
    poly(d, c, [(x, y - 14), (x1, y - 14), (x1, y + 66), (x, y + 66)], (84, 84, 96), line=None)
    stick(d, c, [(x, y - 14), (x1, y - 14)], 6, (60, 60, 70))
    for xx in range(int(x) + 40, int(x1) - 60, 220):
        rrect(d, c, xx, y + 22, xx + 110, y + 32, 4, (255, 222, 90), line=None)
    return a


def storm_wall(d, c, t, p):
    """A towering wall of storm (sand by default) rolling in. x = its front edge, it fills everything behind it
    (direction `facing`: 1 = it moves right, so it is on the left of x). h tall. color."""
    x, y, h = p["x"], p["y"], p.get("h", 1300)
    _, f = _s(p)
    a = dict(top=(x - f * 200, y - h), front=(x, y - h * 0.4), box=(x - f * 900 if f > 0 else x, y - h - 60,
                                                                     x if f > 0 else x + 900, y + 20))
    if d is None:
        return a
    cl = col(p.get("color", "#c77a36"))
    dark = shade(cl, 0.62)
    far = x - f * 4000
    poly(d, c, [(far, y + 40), (far, y - h), (x - f * 260, y - h), (x, y - h * 0.5), (x + f * 40, y + 40)], dark, line=None)
    for i in range(26):                                          # billowing puffs along the top and the front
        u = i / 25
        bx = x - f * (40 + 2400 * u * u) + 30 * math.sin(t * 1.7 + i)
        by = y - h * (0.18 + 0.82 * min(1, u * 3.2)) + 40 * math.sin(t * 1.3 + i * 2)
        r = (170 + 130 * hashf(i, 71)) * (1 + 0.06 * math.sin(t * 2.2 + i))
        circ(d, c, bx, by, r, mix(dark, cl, 0.4 + 0.6 * hashf(i, 72)), line=None)
    for i in range(10):                                          # lighter curls on the front edge
        u = i / 9
        q = t * 1.6 + i
        circ(d, c, x - f * 30 + 26 * math.sin(q), y - h * 0.08 - h * 0.75 * u, 90 + 40 * hashf(i, 73),
             mix(cl, (250, 214, 160), 0.45), line=None)
    for i in range(7):                                           # sand streaks shooting out in front
        u = (t * 0.9 + i / 7) % 1
        sy = y - 40 - 260 * hashf(i, 74)
        stick(d, c, [(x + f * 120 * u, sy), (x + f * (120 * u + 140), sy + 6)], 10, mix(cl, (250, 214, 160), 0.6))
    return a


def string_path(d, c, t, pts, v, ground):
    """Draw a string through world points (from, via..., to). Sags (slack) but never below the ground, whips in
    the wind (whip 0..1), shows only the first `drop` of its length, `cut` 0..1 = snapped there (the hand end
    dangles), knot drawn at the start. Returns its anchors (box, mid, end)."""
    slack, whip = v.get("slack", 1.0), v.get("whip", 0.0)
    line = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, by - ay)
        mid = ((ax + bx) / 2, (ay + by) / 2 + slack * 0.18 * ln)
        seg = bezier((ax, ay), mid, (bx, by), max(6, int(ln / 30)))
        line += seg if not line else seg[1:]
    total, acc, L = 0.0, [0.0], line[:]
    for p0, p1 in zip(L, L[1:]):
        total += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        acc.append(total)
    out = []
    for (px, py), s in zip(L, acc):
        env_ = math.sin(math.pi * s / max(1, total))
        py += whip * 90 * env_ * math.sin(s / 70 - t * 16) + whip * 30 * env_ * math.sin(s / 23 + t * 9)
        out.append((px, min(py, ground)))
    keep = v.get("drop", 1.0)
    cut = v.get("cut", 0.0)
    show = [q for q, s in zip(out, acc) if s <= total * keep] or out[:1]
    tail = []
    if 0 < cut < 1:
        show = [q for q, s in zip(out, acc) if s <= total * cut] or out[:1]
        ex, ey = pts[-1]
        tail = [(ex + 10 * math.sin(t * 7 + k), ey + k * 22) for k in range(5)]
    xs = [q[0] for q in out]
    ys = [q[1] for q in out]
    a = dict(box=(min(xs) - 20, min(ys) - 20, max(xs) + 20, max(ys) + 20), mid=out[len(out) // 2], end=out[-1])
    if d is None:
        return a
    cl = col(v.get("color", "#1f8fff"))
    if len(show) > 1:
        stick(d, c, show, 9, cl, line=INK, lw=3)
    if tail:
        stick(d, c, tail, 9, cl, line=INK, lw=3)
    if v.get("knot", 1):
        kx, ky = pts[0]
        for k in (-1, 1):
            arc(d, c, kx + k * 12, ky, 14, 10, 0, 360, cl, 7)
    return a


def light_beam(d, c, x, y, ang, length, spread, colr=(255, 246, 190), strength=1.0):
    """A see-through cone of light from (x, y) at angle ang (radians, 0 = straight up, + = right). Needs an RGBA
    draw (the director draws in RGBA mode); layered cones = soft edge, bright core."""
    if strength <= 0.02:
        return
    for k, a in ((1.0, 50), (0.66, 70), (0.36, 95)):
        half = spread * k
        ln = length * (0.75 + 0.25 * k)
        pts = [(x, y)] + [(x + math.sin(ang + half * u) * ln, y - math.cos(ang + half * u) * ln) for u in (-1, -0.5, 0, 0.5, 1)]
        d.polygon([c.p(*q) for q in pts], fill=tuple(colr) + (int(a * strength),))
    r = 34
    d.ellipse(c.box(x - r, y - r, x + r, y + r), fill=tuple(colr) + (int(140 * strength),))


def flashlight(d, c, t, p):
    """A handheld flashlight. In a hand: "attach": "nina.hand_r" (x, y = the grip). angle in degrees (0 = pointing
    up, 90 = right, -90 = left), on true = a beam of light (beam = its length), blink "threes" = flashes in groups of
    three (an SOS-style signal), "fast" = strobes. Standing in the snow: angle 0, y = the ground. Anchors: lens, tip."""
    x, y = p["x"], p["y"]
    s = p.get("scale", 1.0)
    ang = math.radians(p.get("angle", 70))
    ux, uy = math.sin(ang), -math.cos(ang)
    ln = 120 * s
    lens = (x + ux * ln * 0.75, y + uy * ln * 0.75)
    tail = (x - ux * ln * 0.25, y - uy * ln * 0.25)
    a = dict(lens=lens, tip=lens, box=(min(x, lens[0]) - 60, min(y, lens[1]) - 60, max(x, lens[0]) + 60, max(y, lens[1]) + 60))
    if d is None:
        return a
    on = 1.0 if p.get("on", True) else 0.0
    blink = p.get("blink")
    if on and blink == "threes":                      # . . .  pause  . . .
        u = t % 2.4
        on = 1.0 if u < 1.5 and (u % 0.5) < 0.3 else 0.0
    elif on and blink == "fast":
        on = 1.0 if (t * 6) % 1 < 0.55 else 0.0
    if on:
        light_beam(d, c, lens[0], lens[1], ang, p.get("beam", 900) * s, 0.28, strength=on)
    body = col(p.get("color", "#e8452c"))
    stick(d, c, [tail, (x + ux * ln * 0.45, y + uy * ln * 0.45)], 30 * s, body, line=INK, lw=6)     # handle
    hx, hy = x + ux * ln * 0.6, y + uy * ln * 0.6
    nx, ny = -uy, ux                                                                               # sideways
    head = [(hx + nx * 22 * s, hy + ny * 22 * s), (lens[0] + nx * 34 * s, lens[1] + ny * 34 * s),
            (lens[0] - nx * 34 * s, lens[1] - ny * 34 * s), (hx - nx * 22 * s, hy - ny * 22 * s)]
    poly(d, c, head, shade(body, 0.8), w=6)
    stick(d, c, [(lens[0] + nx * 30 * s, lens[1] + ny * 30 * s), (lens[0] - nx * 30 * s, lens[1] - ny * 30 * s)], 12 * s,
          (255, 250, 200) if on else (190, 200, 210), line=INK, lw=4)
    stick(d, c, [(x + ux * 6, y + uy * 6), (x + ux * 30 * s, y + uy * 30 * s)], 8 * s, (40, 40, 48))   # grip ring
    return a


def tent(d, c, t, p):
    """A camping tent (A-frame) with an open door flap and guy ropes; it flaps in the wind. snow 0..1 = buried
    under a soft drift (1 = only the top peeks out). w wide, color. Anchors: top, door."""
    x, y = p["x"], p["y"]
    s, f = _s(p)
    w, h = p.get("w", 420) * s, p.get("h", 280) * s
    wind = p.get("wind", 0)
    flap = (6 + 22 * wind) * math.sin(t * (3 + 9 * wind))
    a = dict(top=(x, y - h), door=(x + f * w * 0.12, y - h * 0.3), box=(x - w / 2 - 60, y - h - 30, x + w / 2 + 60, y + 10))
    if d is None:
        return a
    cl = col(p.get("color", "#ff7a1a"))
    for k in (-1, 1):                                                             # guy ropes + pegs
        stick(d, c, [(x + k * w * 0.18, y - h * 0.82), (x + k * (w / 2 + 50), y)], 4, (80, 70, 60))
        stick(d, c, [(x + k * (w / 2 + 50), y + 4), (x + k * (w / 2 + 50), y - 16)], 7, (80, 70, 60))
    poly(d, c, [(x - w / 2, y), (x, y - h), (x + w / 2, y)], cl, w=9)
    poly(d, c, [(x, y - h), (x + w / 2, y), (x + w * 0.18, y)], shade(cl, 0.82), line=None)   # shady side
    stick(d, c, [(x - w / 2, y), (x, y - h), (x + w / 2, y)], 9)
    poly(d, c, [(x + f * 4, y - h * 0.55), (x + f * w * 0.16, y), (x - f * w * 0.12, y)], (40, 36, 50), w=6)  # doorway
    poly(d, c, [(x + f * 4, y - h * 0.55), (x + f * (w * 0.22 + flap), y - 6), (x + f * w * 0.16, y)], shade(cl, 1.25), w=6)
    stick(d, c, [(x, y - h), (x, y - h - 30 * s)], 7 * s, (90, 80, 70))
    poly(d, c, [(x, y - h - 30 * s), (x + 50 * s + flap, y - h - 20 * s), (x, y - h - 10 * s)], (255, 222, 60), w=4)
    snow = p.get("snow", 0)
    if snow > 0.02:                                                               # a soft drift piling over it
        top = y - h * min(1.0, snow) * 0.92
        pts = [(x + (w / 2 + 120) * u, top + (y - top) * (u ** 2) + 12 * math.sin(u * 3 + 1)) for u in [i / 12 - 1 for i in range(25)]]
        poly(d, c, pts + [(x + w / 2 + 120, y + 30), (x - w / 2 - 120, y + 30)], (246, 250, 255), line=None)
        stick(d, c, pts, 7, (190, 210, 235))
    return a


def snowplow(d, c, t, p):
    """A big snowplow truck: cab, angled blade in front, flashing amber light, headlights (lights true = two bright
    beams), wheels turning as it moves (vx), snow spraying off the blade while it drives, driver true = a head in
    the window (driver_hair, hat cap). facing 1 = blade to the right. Anchors: top, cab, blade, lights, door."""
    x, y = p["x"], p["y"]
    s, f = _s(p)
    X = lambda dx: x + f * dx * s  # noqa: E731
    moving = min(1.0, abs(p.get("vx", 0)) / 150)
    by = y - (4 * math.sin(t * 17) + 2 * math.sin(t * 29)) * moving * s
    a = dict(top=(X(40), by - 420 * s), cab=(X(60), by - 300 * s), blade=(X(330), by - 90 * s),
             lights=(X(250), by - 200 * s), door=(X(60), by - 220 * s),
             box=(x - 420 * s, by - 440 * s, x + 420 * s, y + 10))
    if d is None:
        return a
    body = col(p.get("color", "#ffb000"))
    if p.get("lights", True):                                                    # two headlight beams ahead
        for dy in (0, 26):
            light_beam(d, c, X(252), by - 196 * s + dy * s, math.radians(90 * f + 4 * f), 1100 * s, 0.13,
                       strength=0.9)
    poly(d, c, [(X(-380), by - 70 * s), (X(-380), by - 210 * s), (X(200), by - 210 * s), (X(200), by - 70 * s)],
         body, w=9)                                                              # chassis / box
    poly(d, c, [(X(-80), by - 210 * s), (X(-70), by - 390 * s), (X(170), by - 390 * s), (X(250), by - 260 * s),
                (X(250), by - 160 * s), (X(200), by - 160 * s), (X(200), by - 210 * s)], body, w=9)   # cab
    poly(d, c, [(X(-40), by - 370 * s), (X(150), by - 370 * s), (X(215), by - 268 * s), (X(-40), by - 268 * s)],
         (170, 226, 255), w=7)                                                   # window
    if p.get("driver", True):
        hx, hy = X(70), by - 312 * s
        circ(d, c, hx, hy, 38 * s, WHITE, w=6)
        if p.get("hat", "cap") == "cap":
            d.chord(c.box(hx - 36 * s, hy - 44 * s, hx + 36 * s, hy + 10 * s), 180, 360, fill=(220, 50, 50), outline=INK,
                    width=c.w(5))
        for k in (-1, 1):
            circ(d, c, hx + (k * 13 + 9 * f) * s, hy + 2 * s, 5 * s, INK, line=None)
        rrect(d, c, X(-40) if f > 0 else X(215), by - 280 * s, X(215) if f > 0 else X(-40), by - 268 * s, 2,
              (170, 226, 255), line=None)
    for xx in (-300, -180, -60):                                                 # stripes on the box
        stick(d, c, [(X(xx), by - 190 * s), (X(xx + 60), by - 90 * s)], 16 * s, (30, 30, 36))
    beacon = (math.sin(t * 9) > 0)                                               # flashing amber light
    rrect(d, c, X(10), by - 420 * s, X(90), by - 390 * s, 8, (255, 160, 0) if beacon else (150, 90, 20), w=5)
    if beacon:
        for q in range(5):
            aa = -math.pi / 2 + (q - 2) * 0.45
            stick(d, c, [(X(50) + math.cos(aa) * 50 * s, by - 405 * s + math.sin(aa) * 50 * s),
                         (X(50) + math.cos(aa) * 90 * s, by - 405 * s + math.sin(aa) * 90 * s)], 7 * s, (255, 190, 40))
    circ(d, c, X(250), by - 200 * s, 20 * s, (255, 250, 210), w=5)                # headlights
    circ(d, c, X(250), by - 172 * s, 14 * s, (255, 250, 210), w=5)
    stick(d, c, [(X(200), by - 110 * s), (X(290), by - 120 * s)], 18 * s, (60, 60, 70))   # blade arm
    poly(d, c, [(X(290), by - 200 * s), (X(380), by - 160 * s), (X(400), by + 4 * s), (X(300), by + 4 * s),
                (X(280), by - 60 * s)], (255, 120, 20), w=9)                     # the blade
    for k in range(3):
        stick(d, c, [(X(300 + k * 26), by - 170 * s + k * 14 * s), (X(316 + k * 26), by - 4 * s)], 6 * s, (220, 90, 10))
    if moving > 0.05:                                                            # snow flying off the blade
        for i in range(10):
            u = (t * 2.2 + i / 10) % 1
            sx = X(400 + 260 * u + 30 * hashf(i, 81))
            sy = by - 40 * s - 260 * s * math.sin(u * math.pi) * (0.5 + 0.5 * hashf(i, 82))
            circ(d, c, sx, sy, (10 + 14 * hashf(i, 83)) * s * (1 - u * 0.5), WHITE, line=(190, 210, 235), w=3)
    spin = -f * p["x"] / (58 * s)
    for xx in (-280, -120, 140):                                                 # wheels
        cx, cy = X(xx), y - 58 * s
        circ(d, c, cx, cy, 62 * s, (36, 36, 44))
        circ(d, c, cx, cy, 24 * s, (190, 190, 200), w=5)
        stick(d, c, [(cx + 40 * s * math.cos(spin), cy + 40 * s * math.sin(spin)),
                     (cx - 40 * s * math.cos(spin), cy - 40 * s * math.sin(spin))], 8 * s, (90, 90, 100))
    return a


PROPS = dict(helicopter=helicopter, flame=flame, campfire=campfire, shoe_puddles=shoe_puddles, raft=raft,
             shark_fin=shark_fin, palm_tree=palm_tree, cactus=cactus, iceberg=iceberg, igloo=igloo, rocket=rocket,
             crate=crate, ladder=ladder, sign=sign, boulder=boulder, tree=tree, car=car, lamp_post=lamp_post,
             satellite=satellite, lifebuoy=lifebuoy, pole=pole, pan=pan, yarn=yarn, tangle=tangle, fox=fox,
             footprints=footprints, dune=dune, road=road, storm_wall=storm_wall, flashlight=flashlight, tent=tent,
             snowplow=snowplow)


def rope(d, c, t, a, b, drop=1.0, sway=1.0):
    """A rope from a to b that lowers (drop 0..1) and swings; returns where its end is (the hook)."""
    end = (a[0] + (b[0] - a[0]) * drop, a[1] + (b[1] - a[1]) * drop)
    mid = ((a[0] + end[0]) / 2 + 26 * sway * math.sin(t * 2.4), (a[1] + end[1]) / 2 + 10)
    if d is not None and drop > 0.01:
        stick(d, c, bezier(a, mid, end, 18), 9, (176, 126, 70), line=INK, lw=4)
        arc(d, c, end[0], end[1] + 12, 18, 18, 330, 210, (120, 126, 138), 9)
    return end
