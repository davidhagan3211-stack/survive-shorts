"""Option C test: the Dave volcano story drawn and animated in plain Python (Pillow), no paid APIs.

    python free/stickman.py                     # full video -> free/out/free_python.mp4 (+ frame0 + contact sheet)
    python free/stickman.py --frames 0,240,600  # just those frames as PNGs (cheap check, fine on the Chromebook)

Uses the same Brian voice, word timings, title card and caption code as the Seedance test (free/assets/ +
test/model_test.py), so the two versions differ only in the pictures. Every scene starts on its sentence.
Each frame is drawn at 2x size and shrunk (smooth edges), 4 processes in parallel, piped straight into FFmpeg.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS, OUT = ROOT / "free" / "assets", ROOT / "free" / "out"
sys.path.insert(0, str(ROOT / "test"))
import model_test as mt  # noqa: E402  (title card + captions, same as the Seedance version)

W, H, SS, FPS = 1080, 1920, 2, 30
WORDS = json.loads((ASSETS / "words.json").read_text())
FONT = ROOT / "assets" / "fonts" / "Montserrat-900.ttf"
BLACK, WHITE = (20, 20, 25), (255, 255, 255)
RED, GREY, BROWN = (222, 45, 50), (196, 198, 206), (150, 95, 50)
LINE = 8          # outline width (world units)


# ---- timing: when each sentence starts -------------------------------------------------------------------
def sentence_starts():
    toks, k, starts, new = mt.STORY["script"].split(), 0, [], True
    for w in WORDS:
        if new:
            starts.append(w["s"]); new = False
        n = len(w["w"].split())
        if toks[min(k + n, len(toks)) - 1][-1] in ".!?":
            new = True
        k += n
    return starts


S = sentence_starts()                         # 14 sentences, see test/story.json
VO_LEN = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", str(ASSETS / "vo.mp3")]).decode())
TOTAL = VO_LEN + 0.6
NFRAMES = round(TOTAL * FPS)


def T(i, extra=0.0):
    return (S[i] if i < len(S) else TOTAL) + extra


# ---- small maths helpers ---------------------------------------------------------------------------------
def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    if isinstance(a, dict):
        return {k: lerp(a[k], b[k], u) for k in a}
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, u) for x, y in zip(a, b))
    return a + (b - a) * u


def kf(t, keys):
    """Keyframes [(time, value), ...] -> smoothly eased value at time t."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return lerp(v0, v1, ease((t - t0) / (t1 - t0)) if t1 > t0 else 1)
    return keys[-1][1]


def mix(c1, c2, u):
    return tuple(int(round(a + (b - a) * max(0, min(1, u)))) for a, b in zip(c1, c2))


class Cam:
    def __init__(self, cx, cy, z, par=1.0):
        self.cx, self.cy, self.z = 540 + (cx - 540) * par, 960 + (cy - 960) * par, 1 + (z - 1) * par

    def p(self, x, y):
        return ((x - self.cx) * self.z + 540) * SS, ((y - self.cy) * self.z + 960) * SS

    def l(self, v):
        return max(1, v * self.z * SS)

    def box(self, x0, y0, x1, y1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]


def circ(d, c, x, y, r, fill, outline=BLACK, w=LINE):
    d.ellipse(c.box(x - r, y - r, x + r, y + r), fill=fill, outline=outline, width=int(c.l(w)) if outline else 0)


def oval(d, c, x, y, rx, ry, fill, outline=BLACK, w=LINE):
    d.ellipse(c.box(x - rx, y - ry, x + rx, y + ry), fill=fill, outline=outline, width=int(c.l(w)) if outline else 0)


def stick(d, c, pts, width, fill=BLACK):
    sp = [c.p(*p) for p in pts]
    d.line(sp, fill=fill, width=int(c.l(width)), joint="curve")
    for x, y in (sp[0], sp[-1]):
        r = c.l(width) / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def poly(d, c, pts, fill, outline=BLACK, w=LINE):
    d.polygon([c.p(*p) for p in pts], fill=fill, outline=outline, width=int(c.l(w)) if outline else 0)


def rrect(d, c, x0, y0, x1, y1, r, fill, outline=BLACK, w=LINE):
    d.rounded_rectangle(c.box(x0, y0, x1, y1), radius=c.l(r), fill=fill, outline=outline,
                        width=int(c.l(w)) if outline else 0)


# ---- the story, scene by scene ---------------------------------------------------------------------------
# camera (centre x, centre y, zoom): frame 0 = cover (Dave big, below the title), then one move per sentence
CAMERA = [
    (0, (540, 925, 1.60)), (T(1), (540, 925, 1.60)), (T(1, 1.2), (540, 1120, 1.30)),
    (T(2), (540, 1120, 1.30)), (T(2, 1.0), (540, 1030, 0.92)),                     # wide: rock in a lava lake
    (T(3), (540, 1030, 0.92)), (T(3, 0.6), (540, 1180, 1.32)),                     # closer: the shoes melt
    (T(4), (540, 1180, 1.32)), (T(4, 0.6), (540, 1150, 1.20)),
    (T(5), (540, 1150, 1.20)), (T(5, 0.7), (540, 940, 0.85)),                      # wide: helicopter
    (T(6, 0.3), (540, 940, 0.85)), (T(6, 1.0), (540, 1080, 1.05)),                 # it didn't see him
    (T(7), (540, 1080, 1.05)), (T(7, 1.2), (540, 1000, 0.90)),                     # sunset, lava rising
    (T(8), (540, 1000, 0.90)), (T(8, 0.6), (520, 1150, 1.25)),                     # dip the backpack
    (T(9), (520, 1150, 1.25)), (T(9, 0.6), (540, 1080, 1.05)),
    (T(10), (540, 1080, 1.05)), (T(10, 0.8), (600, 880, 0.82)),                    # helicopter returns
    (T(11, 0.9), (600, 880, 0.82)), (T(12, 0.9), (640, 420, 0.82)),                # lifted out
    (T(13), (640, 420, 0.82)), (T(13, 0.5), (540, 1330, 1.6)),                     # pan down: the shoes
]
TOD = [(0, 0.0), (T(7), 0.0), (T(7, 1.8), 1.0)]                 # 0 = day, 1 = sunset
RISE = [(0, 0.0), (T(7, 0.4), 0.0), (T(8), 1.0)]                # lava level
HELI = [(0, (-450, 420, 1)), (T(5, 0.2), (-450, 420, 1)), (T(6, 0.6), (1550, 360, 1)),
        (T(10), (1550, 400, -1)), (T(11), (800, 420, -1)), (T(12), (800, 340, -1)), (T(13), (800, -230, -1))]
LIFT = [(0, 0.0), (T(11, 0.9), 0.0), (T(11, 1.5), -60.0), (T(13), -620.0)]   # Dave's height
MELT = (T(3, 0.5), T(3, 1.7))                    # shoes melt
JACKET_OFF = T(4, 0.5)
PACK_IN_HAND, FLAME_ON = T(8, 0.3), T(8, 1.1)
ROPE = (T(11), T(11, 0.8))                       # rope comes down, hook catches the belt
FEET_Y = 1432                                    # top of the rock
SHOE_DX = 34

POSES = {
    "idle": dict(la1=18, la2=8, ra1=18, ra2=8, ll1=7, ll2=0, rl1=7, rl2=0, bob=0),
    "scared": dict(la1=150, la2=25, ra1=150, ra2=25, ll1=16, ll2=0, rl1=16, rl2=0, bob=0),
    "worried": dict(la1=35, la2=110, ra1=35, ra2=110, ll1=9, ll2=0, rl1=9, rl2=0, bob=4),
    "relief": dict(la1=45, la2=-20, ra1=45, ra2=-20, ll1=10, ll2=0, rl1=10, rl2=0, bob=6),
    "sad": dict(la1=4, la2=0, ra1=4, ra2=0, ll1=5, ll2=0, rl1=5, rl2=0, bob=14),
    "dip": dict(la1=60, la2=15, ra1=40, ra2=40, ll1=26, ll2=-55, rl1=26, rl2=-55, bob=42),
    "torch": dict(la1=165, la2=-8, ra1=35, ra2=20, ll1=10, ll2=0, rl1=10, rl2=0, bob=0),
    "rope": dict(la1=160, la2=-15, ra1=150, ra2=-35, ll1=10, ll2=12, rl1=10, rl2=12, bob=0),
}


def pose_at(t):
    def named(n):
        if n == "hop":            # hot feet: hop from foot to foot
            k = (math.sin(t * 2 * math.pi * 2.6) + 1) / 2
            a = dict(la1=75, la2=45, ra1=75, ra2=45, ll1=38, ll2=-75, rl1=8, rl2=0, bob=-14)
            b = dict(la1=75, la2=45, ra1=75, ra2=45, ll1=8, ll2=0, rl1=38, rl2=-75, bob=-14)
            return lerp(a, b, k)
        if n == "wave":           # waving at the helicopter
            k = (math.sin(t * 2 * math.pi * 2.2) + 1) / 2
            return lerp(dict(la1=168, la2=-25, ra1=132, ra2=35, ll1=14, ll2=0, rl1=14, rl2=0, bob=-4),
                        dict(la1=132, la2=35, ra1=168, ra2=-25, ll1=14, ll2=0, rl1=14, rl2=0, bob=-4), k)
        if n == "torchwave":
            k = (math.sin(t * 2 * math.pi * 1.8) + 1) / 2
            return lerp(dict(POSES["torch"], la1=140, la2=20), dict(POSES["torch"], la1=172, la2=-20), k)
        if n == "dangle":         # lifted: torch up, other hand on the rope, legs kicking happily
            k = math.sin(t * 2 * math.pi * 1.5)
            return dict(POSES["rope"], la1=150 + 15 * k, ll1=12 + 10 * k, rl1=12 - 10 * k, ll2=15, rl2=15)
        return POSES[n]

    segs = [(0, "scared"), (T(1), "worried"), (T(2), "idle"), (T(3, 0.4), "hop"), (T(4, 0.2), "relief"),
            (T(5, 0.3), "wave"), (T(6), "sad"), (T(7), "worried"), (T(8), "dip"), (T(9), "torchwave"),
            (T(10, 0.5), "torch"), (T(11, 0.6), "rope"), (T(11, 1.2), "dangle")]
    prev, cur, start = segs[0][1], segs[0][1], 0
    for i, (ts, n) in enumerate(segs):
        if t >= ts:
            prev, cur, start = (segs[i - 1][1] if i else n), n, ts
    return lerp(named(prev), named(cur), ease((t - start) / 0.35))


FACES = [  # (from time, brows, mouth, sweat, look dx, look dy)
    (0, "worried", "scream", True, 0, 0), (T(1), "worried", "o", True, 3, -8), (T(2), "worried", "frown", False, 0, 0),
    (T(3), "worried", "scream", True, 0, 6), (T(4, 0.4), "neutral", "smile", False, 0, 0),
    (T(5), "happy", "grin", False, 4, -9), (T(6), "sad", "frown", False, 0, 4), (T(7), "worried", "o", True, 0, 0),
    (T(8), "angry", "flat", False, -6, 6), (T(9), "angry", "grin", False, -4, -6), (T(10), "happy", "grin", False, 5, -8),
    (T(11), "happy", "o", False, 5, -8), (T(12), "happy", "grin", False, 0, 0),
]


def face_at(t):
    f = FACES[0]
    for x in FACES:
        if t >= x[0]:
            f = x
    return f


RNG = random.Random(7)
BUBBLES = [(RNG.uniform(-200, 1280), RNG.uniform(1330, 2300), RNG.uniform(0, 3), RNG.uniform(14, 34)) for _ in range(40)]
SWIRLS = [(RNG.uniform(-200, 1280), RNG.uniform(1340, 2400), RNG.uniform(60, 160)) for _ in range(26)]


# ---- drawing ---------------------------------------------------------------------------------------------
def sky(d, tod):
    top = mix((86, 58, 140), (110, 48, 118), tod)
    bot = mix((238, 128, 84), (255, 176, 96), tod)
    for y in range(0, H * SS, 16):
        d.rectangle([0, y, W * SS, y + 16], fill=mix(top, bot, y / (H * SS)))


def background(d, cam, t, tod, rise):
    far = Cam(cam.cx, cam.cy, cam.z, 0.35)
    if tod > 0:                                                    # sunset sun
        sy = 760 - 160 * tod
        circ(d, far, 770, sy + 200 * (1 - tod), 120, mix((255, 210, 120), (255, 236, 170), tod), outline=None)
    poly(d, far, [(-300, 1050), (370, 560), (470, 535), (620, 535), (720, 560), (1380, 1050)],
         mix((92, 56, 96), (110, 58, 88), tod), outline=None)              # far volcano
    for x0, x1 in ((500, 455), (585, 625)):
        poly(d, far, [(x0 - 14, 545), (x0 + 14, 545), (x1 + 4, 700), (x1 - 4, 700)], (255, 140, 40), outline=None)
    for i in range(4):                                             # smoke from the far volcano
        u = ((t * 0.25 + i / 4) % 1)
        circ(d, far, 545 + 40 * math.sin(i * 2 + u * 3), 520 - 260 * u, 30 + 60 * u,
             mix((120, 100, 120), (180, 150, 160), u), outline=None)
    mid = Cam(cam.cx, cam.cy, cam.z, 0.7)
    back_lava = 1290 - 30 * rise
    poly(d, mid, [(-400, 860), (1480, 860), (1480, back_lava + 30), (-400, back_lava + 30)], (122, 52, 46), outline=None)
    for side in (-1, 1):                                           # crater walls with lava falls
        xs = lambda x: 540 + side * (x - 540)  # noqa: E731
        poly(d, mid, [(xs(-420), 640), (xs(250), 720), (xs(205), 880), (xs(265), 1040), (xs(150), 1200),
                      (xs(230), 1400), (xs(-420), 1400)], (98, 40, 38), outline=(60, 25, 25))
        fx = xs(120)
        poly(d, mid, [(fx - 22, 760), (fx + 22, 760), (fx + 30, back_lava + 40), (fx - 30, back_lava + 40)],
             (255, 130, 30), outline=None)
        for k in range(6):
            yy = 760 + ((t * 260 + k * 90) % 540)
            stick(d, mid, [(fx - 8, yy), (fx - 4, yy + 40)], 8, (255, 214, 90))
    # the lava lake
    lake = back_lava
    poly(d, cam, [(-900, lake), (1980, lake), (1980, 3200), (-900, 3200)], (255, 118, 22), outline=None)
    for y, col in ((lake + 6, (255, 165, 40)), (lake + 50, (255, 140, 30))):
        poly(d, cam, [(-900, y), (1980, y), (1980, y + 10), (-900, y + 10)], col, outline=None)
    for x, y, r in SWIRLS:
        xx = x + 30 * math.sin(t * 0.8 + y)
        d.arc(cam.box(xx - r, y - r * 0.18, xx + r, y + r * 0.18), 200, 340, fill=(255, 205, 70), width=int(cam.l(7)))
    for x, y, ph, r in BUBBLES:
        u = (t * 0.6 + ph) % 1.6
        if u < 1:
            circ(d, cam, x, y - 10 * u, r * u, (255, 190, 60), outline=(230, 90, 20), w=4)


def rock(d, cam):
    poly(d, cam, [(320, FEET_Y), (760, FEET_Y), (790, 1510), (300, 1510)], (48, 40, 46))
    oval(d, cam, 540, FEET_Y, 225, 42, (70, 60, 68))
    for x0, x1 in ((420, 470), (600, 660)):
        stick(d, cam, [(x0, FEET_Y + 30), (x1, FEET_Y + 60)], 5, (35, 28, 34))


def front_lava(d, cam, t, rise):
    y0 = 1490 - 48 * rise
    pts = [(x, y0 + 8 * math.sin(x / 60 + t * 3)) for x in range(-900, 2000, 40)]
    poly(d, cam, pts + [(2000, 3200), (-900, 3200)], (255, 118, 22), outline=None)
    stick(d, cam, pts, 10, (255, 190, 60))


def flame(d, cam, x, y, size, t):
    h = size * (1 + 0.15 * math.sin(t * 23) + 0.1 * math.sin(t * 37 + 1))
    sway = 0.18 * size * math.sin(t * 9)
    for k, col in ((1.0, (255, 110, 10)), (0.7, (255, 190, 0)), (0.4, (255, 246, 190))):
        r, hh = 0.42 * size * k, h * k
        pts = [(x + r * math.cos(a), y - r * 0.2 + r * 0.8 * math.sin(a)) for a in [i * math.pi / 8 for i in range(9)]]
        pts += [(x - r * 0.6, y - hh * 0.5), (x + sway * k, y - hh), (x + r * 0.6, y - hh * 0.5)]
        poly(d, cam, pts, col, outline=None)


def smoke(d, cam, x, y, t, t0, dur=2.0, n=5):
    for i in range(n):
        u = ((t - t0) / 0.9 + i / n) % 1
        if t - t0 < 0 or t - t0 > dur:
            return
        circ(d, cam, x + 18 * math.sin(i * 3 + u * 4), y - 120 * u, 8 + 16 * u,
             mix((95, 92, 96), (205, 195, 198), u), outline=None)


def helicopter(d, cam, x, y, s, t):
    poly(d, cam, [(x - s * 90, y - 18), (x - s * 290, y - 30), (x - s * 300, y - 8), (x - s * 90, y + 22)], RED)
    poly(d, cam, [(x - s * 270, y - 30), (x - s * 300, y - 95), (x - s * 320, y - 95), (x - s * 300, y - 8)], RED)
    r = 34 * abs(math.cos(t * 30))
    stick(d, cam, [(x - s * 300, y - 25 - r), (x - s * 300, y - 25 + r)], 6, (70, 70, 80))
    for dx in (-60, 60):
        stick(d, cam, [(x + dx, y + 55), (x + dx * 0.8, y + 85)], 8)
    stick(d, cam, [(x - 120, y + 85), (x + 120, y + 85)], 9)
    oval(d, cam, x, y, 120, 64, RED)
    d.chord(cam.box(x + s * 10, y - 52, x + s * 115, y + 20) if s > 0 else cam.box(x - s * 10, y - 52, x - s * 115, y + 20),
            100 if s > 0 else -80, 280 if s > 0 else 100, fill=(150, 220, 255), outline=BLACK, width=int(cam.l(6)))
    for a, b in (((x - s * 35, y - 5), (x - s * 35, y + 35)), ((x - s * 55, y + 15), (x - s * 15, y + 15))):
        stick(d, cam, [a, b], 11, WHITE)
    stick(d, cam, [(x, y - 64), (x, y - 86)], 10)
    span = 260 * (0.35 + 0.65 * abs(math.cos(t * 26)))
    stick(d, cam, [(x - span, y - 88), (x + span, y - 88)], 9, (55, 55, 62))


def limb(o, a, ln, side):
    r = math.radians(a)
    return o[0] + side * math.sin(r) * ln, o[1] + math.cos(r) * ln


def dave(d, cam, t, lift):
    P = pose_at(t)
    x, base = 540, FEET_Y + lift
    bob = P["bob"] + 3 * math.sin(t * 3)
    hip, neck = (x, base - 215 + bob), (x, base - 385 + bob)
    head = (x, base - 488 + bob)
    jacket = t < JACKET_OFF
    pack_on_back = t < PACK_IN_HAND
    if pack_on_back:                                                         # backpack behind him
        rrect(d, cam, x - 88, neck[1] + 10, x + 88, hip[1] - 20, 26, BROWN)
    feet = []
    for side, a1, a2 in ((-1, P["ll1"], P["ll2"]), (1, P["rl1"], P["rl2"])):   # legs
        h = (x + side * 24, hip[1] + 30)
        k = limb(h, a1, 110, side)
        f = limb(k, a1 + a2, 105, side)
        stick(d, cam, [h, k, f], 16)
        feet.append(f)
    for i, (fx, fy) in enumerate(feet):                                       # shoes / bare feet / jacket wraps
        side = -1 if i == 0 else 1
        if t < MELT[0]:
            oval(d, cam, fx + side * 12, fy + 6, 38, 20, WHITE)
        elif t < MELT[1]:
            u = (t - MELT[0]) / (MELT[1] - MELT[0])
            oval(d, cam, fx + side * 12, fy + 6 + 8 * u, 38 + 12 * u, 20 - 12 * u, mix(WHITE, (255, 196, 150), u))
        elif t < JACKET_OFF + 0.2:
            oval(d, cam, fx + side * 8, fy + 4, 22, 11, WHITE)
        else:
            oval(d, cam, fx + side * 10, fy + 4, 40, 24, GREY)
            stick(d, cam, [(fx + side * 10 - 20, fy - 4), (fx + side * 10 + 16, fy + 12)], 5, (150, 152, 160))
    rrect(d, cam, x - 56, hip[1] - 4, x + 56, hip[1] + 40, 10, (60, 110, 205))          # shorts
    oval(d, cam, x, neck[1] - 2, 84, 34, (190, 30, 38))                               # hood
    rrect(d, cam, x - 64, neck[1] - 12, x + 64, hip[1] + 14, 30, RED)                 # hoodie
    stick(d, cam, [(x - 14, neck[1] + 6), (x - 18, neck[1] + 52)], 5, WHITE)
    stick(d, cam, [(x + 14, neck[1] + 6), (x + 18, neck[1] + 52)], 5, WHITE)
    d.arc(cam.box(x - 38, hip[1] - 70, x + 38, hip[1] - 10), 0, 180, fill=(150, 20, 28), width=int(cam.l(5)))
    if jacket:
        for side in (-1, 1):
            poly(d, cam, [(x + side * 68, neck[1] - 6), (x + side * 26, neck[1] - 2), (x + side * 30, hip[1] + 14),
                          (x + side * 68, hip[1] + 14)], GREY)
    rrect(d, cam, x - 64, hip[1] + 4, x + 64, hip[1] + 22, 4, (92, 60, 30))          # belt
    rrect(d, cam, x - 12, hip[1] + 2, x + 12, hip[1] + 24, 3, (250, 205, 60), w=4)
    if pack_on_back:
        for side in (-1, 1):
            stick(d, cam, [(x + side * 44, neck[1] - 4), (x + side * 50, neck[1] + 70)], 10, (110, 68, 34))
    hands = []
    for side, a1, a2 in ((-1, P["la1"], P["la2"]), (1, P["ra1"], P["ra2"])):  # arms
        sh = (x + side * 52, neck[1] + 18)
        e = limb(sh, a1, 95, side)
        hnd = limb(e, a1 + a2, 90, side)
        stick(d, cam, [sh, e, hnd], 15)
        circ(d, cam, *hnd, 17, BLACK, outline=None)
        hands.append(hnd)
    if not pack_on_back:                                                      # backpack (torch) in the left hand
        hx, hy = hands[0]
        rrect(d, cam, hx - 36, hy - 70, hx + 36, hy + 8, 16, mix(BROWN, (90, 50, 30), (t - FLAME_ON)))
        stick(d, cam, [(hx - 20, hy - 40), (hx + 20, hy - 40)], 5, (100, 60, 30))
        if t >= FLAME_ON:
            flame(d, cam, hx, hy - 66, 120 * ease((t - FLAME_ON) / 0.4), t)
    face(d, cam, head, t)
    return hip, hands


def face(d, cam, head, t):
    hx, hy = head
    _, brows, mouth, sweat, lx, ly = face_at(t)
    circ(d, cam, hx, hy, 104, WHITE)
    for side in (-1, 1):
        circ(d, cam, hx + side * 58, hy + 28, 15, (255, 196, 196), outline=None)       # blush
    blink = ((t + 1.6) % 3.3) < 0.12          # never on frame 0 (the thumbnail)
    for side in (-1, 1):                                                      # eyes
        ex, ey = hx + side * 36 + lx, hy - 6 + ly
        if blink:
            stick(d, cam, [(ex - 12, ey), (ex + 12, ey)], 6)
        else:
            oval(d, cam, ex, ey, 13, 19, BLACK, outline=None)
            circ(d, cam, ex + 4, ey - 7, 5, WHITE, outline=None)
    for side in (-1, 1):                                                      # eyebrows
        bx = hx + side * 36
        inner, outer = {"worried": (-50, -38), "sad": (-46, -40), "angry": (-34, -48),
                        "happy": (-48, -48), "neutral": (-42, -42)}[brows]
        stick(d, cam, [(bx - side * 18, hy + inner), (bx + side * 18, hy + outer)], 7)
    my = hy + 46
    if mouth in ("scream", "o"):
        rx, ry = (26, 32) if mouth == "scream" else (17, 20)
        ry *= 1 + 0.12 * math.sin(t * 14)
        oval(d, cam, hx, my, rx, ry, (110, 24, 36), w=6)
        oval(d, cam, hx, my + ry * 0.45, rx * 0.6, ry * 0.35, (240, 120, 130), outline=None)
    elif mouth == "grin":
        d.chord(cam.box(hx - 40, my - 30, hx + 40, my + 30), 0, 180, fill=(110, 24, 36), outline=BLACK, width=int(cam.l(6)))
        rrect(d, cam, hx - 30, my, hx + 30, my + 9, 3, WHITE, outline=None)
    elif mouth == "smile":
        d.arc(cam.box(hx - 30, my - 24, hx + 30, my + 14), 20, 160, fill=BLACK, width=int(cam.l(7)))
    elif mouth == "frown":
        d.arc(cam.box(hx - 26, my, hx + 26, my + 34), 200, 340, fill=BLACK, width=int(cam.l(7)))
    else:
        stick(d, cam, [(hx - 18, my + 4), (hx + 18, my + 2)], 7)
    if sweat:
        for side, ph in ((-1, 0.0), (1, 0.5)):
            u = (t * 0.9 + ph) % 1
            sx, sy = hx + side * 112, hy - 60 + 60 * u
            poly(d, cam, [(sx, sy - 22), (sx + 11, sy + 2), (sx, sy + 12), (sx - 11, sy + 2)], (120, 200, 255), w=4)


def clock_badge(d, t):
    """Time-jump badge (screen space, top centre, under where the title was)."""
    for t0, t1, label in ((T(1, 0.1), T(2, 0.6), "24 HOURS"), (T(3), T(4), "HOUR 3"), (T(5), T(6), "NOON"),
                          (T(7), T(8), "SUNSET")):
        if t0 <= t < t1:
            pop = ease((t - t0) / 0.25) * (1 - ease((t - t1 + 0.25) / 0.25))
            f = ImageFont.truetype(str(FONT), int(84 * SS * (0.6 + 0.4 * pop)))
            tw = d.textlength(label, font=f)
            cx, cy = W * SS / 2, 330 * SS
            pad = 34 * SS
            d.rounded_rectangle([cx - tw / 2 - pad, cy - 70 * SS, cx + tw / 2 + pad, cy + 70 * SS], radius=36 * SS,
                                fill=(255, 226, 0), outline=BLACK, width=10 * SS)
            d.text((cx, cy), label, font=f, fill=BLACK, anchor="mm")


def frame(i):
    t = i / FPS
    cx, cy, z = kf(t, CAMERA)
    cam = Cam(cx, cy, z)
    tod, rise = kf(t, TOD), kf(t, RISE)
    img = Image.new("RGB", (W * SS, H * SS))
    d = ImageDraw.Draw(img)
    sky(d, tod)
    background(d, cam, t, tod, rise)
    rock(d, cam)
    if t >= MELT[1]:                                                          # melted shoe puddles stay behind
        sink = ease((t - T(13, 0.9)) / 0.5)
        for side in (-1, 1):
            oval(d, cam, 540 + side * (SHOE_DX + 40), FEET_Y + 6 + 10 * sink, 52 * (1 - 0.4 * sink),
                 14 * (1 - sink) + 2, (255, 236, 220), w=5)
        smoke(d, cam, 540 - SHOE_DX - 40, FEET_Y, t, T(13), dur=3)
        smoke(d, cam, 540 + SHOE_DX + 40, FEET_Y, t, T(13, 0.2), dur=3)
        smoke(d, cam, 540, FEET_Y - 10, t, T(13, 0.3), dur=3)
    hx, hy, hs = kf(t, HELI)
    lift = kf(t, LIFT)
    hip, hands = dave(d, cam, t, lift)
    if t >= ROPE[0]:                                                          # rope + hook on the belt (right hip)
        hook = (hip[0] + 52, hip[1] + 14)
        top = (hx - 20, hy + 64)
        end = lerp(top, hook, ease((t - ROPE[0]) / (ROPE[1] - ROPE[0])))
        stick(d, cam, [top, end], 7, (130, 90, 50))
        if t >= ROPE[1]:
            d.arc(cam.box(end[0] - 16, end[1] - 4, end[0] + 16, end[1] + 28), 330, 210, fill=(120, 125, 135),
                  width=int(cam.l(8)))
            rx, ry = hands[1]
            circ(d, cam, rx, ry, 17, BLACK, outline=None)
    helicopter(d, cam, hx, hy, hs, t)
    front_lava(d, cam, t, rise)
    if t > MELT[0] - 0.2 and t < MELT[1] + 0.8:                              # smoking shoes
        for side in (-1, 1):
            smoke(d, cam, 540 + side * (SHOE_DX + 40), FEET_Y - 5, t, MELT[0] - 0.2, dur=2.6, n=3)
    clock_badge(d, t)
    return img.resize((W, H), Image.LANCZOS)


def render_video():
    OUT.mkdir(parents=True, exist_ok=True)
    mt.OUT = OUT
    title = mt.cover_png()
    ass = mt.captions_ass(json.loads(json.dumps(WORDS)))
    style = ass.read_text()
    # captions low (above the Shorts buttons, below Dave) and hidden while the title card is up
    style = style.replace(",1,7,3,2,560", ",1,7,3,2,400")
    lines = []
    for ln in style.splitlines():
        if ln.startswith("Dialogue:"):
            p = ln.split(",", 4)
            h, m, s = p[2].split(":")
            if int(h) * 3600 + int(m) * 60 + float(s) <= 1.6:
                continue
            h, m, s = p[1].split(":")
            if int(h) * 3600 + int(m) * 60 + float(s) < 1.6:
                p[1] = "0:00:01.60"
            ln = ",".join(p)
        lines.append(ln)
    ass.write_text("\n".join(lines) + "\n")
    out = OUT / "free_python.mp4"
    fc = (f"[0:v]ass={ass.name}:fontsdir={FONT.parent}[v];"
          f"[2:v]format=rgba,fade=t=out:st=1.3:d=0.3:alpha=1[t];[v][t]overlay=0:0:enable='lt(t,1.6)'[o]")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", str(ASSETS / "vo.mp3"), "-loop", "1", "-t", "1.6",
                           "-i", title.name, "-filter_complex", fc, "-map", "[o]", "-map", "1:a",
                           "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", out.name],
                          stdin=subprocess.PIPE, cwd=OUT)
    with Pool(os.cpu_count() or 2) as pool:
        for n, img in enumerate(pool.imap(frame, range(NFRAMES), chunksize=4)):
            ff.stdin.write(img.tobytes())
            if n % 150 == 0:
                print(f"frame {n}/{NFRAMES}", flush=True)
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out.name, "-frames:v", "1", "free_frame0.png"], cwd=OUT, check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out.name, "-vf", "fps=1/2,scale=216:-1,tile=8x2",
                    "-frames:v", "1", "free_sheet.png"], cwd=OUT, check=True)
    print(f"done -> {out} ({TOTAL:.1f}s, {NFRAMES} frames)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="comma-separated frame numbers to save as PNG instead of the video")
    a = ap.parse_args()
    if a.frames:
        OUT.mkdir(parents=True, exist_ok=True)
        for n in a.frames.split(","):
            p = OUT / f"f{int(n):04d}.png"
            frame(int(n)).save(p)
            print(p)
        return
    render_video()


if __name__ == "__main__":
    main()
