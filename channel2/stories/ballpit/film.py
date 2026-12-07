""""What would happen if you jumped into a ball pit with no bottom?" (Channel 2, 2026-12-07)

python3 channel2/stories/ballpit/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--plate PNG]

The pictures are timed to Brian's take (VOICE_DIR/words.json + vo.mp3): every cut and action is anchored to the words
it illustrates (at("phrase")). Sets: ROOM (painted plate + code-drawn pit, castle, party) and SHAFT (a cutaway of the
pit going down: soil, padded walls, balls, lost things, darkness, Gary's camp). Inserts: the phone screen, the nut jar.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
from props import h01, ball, ball_field, push, panel_text, font, shade   # noqa: E402
from actions import STAND, keyed, ease, blink                       # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATE = pathlib.Path(ARGS[ARGS.index("--plate") + 1]) if "--plate" in ARGS else ROOT / "channel2/stories/ballpit/plate.png"
TAIL = 2.4
DUR = WORDS[-1]["e"] + TAIL


def norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def at(phrase, end=False, after=0.0):
    """Start (or end) time of a phrase in the take."""
    ph = [norm(x) for x in phrase.split()]
    for i in range(len(WORDS) - len(ph) + 1):
        if WORDS[i]["s"] >= after - 0.01 and all(norm(WORDS[i + k]["w"]) == ph[k] for k in range(len(ph))):
            return WORDS[i + len(ph) - 1]["e"] if end else WORDS[i]["s"]
    raise KeyError(phrase)


# ------------------------------------------------------------------ the story's clock (all from the voice)
T = dict(
    nobottom=at("with no bottom"), atfirst=at("At first"), best=at("Best day ever"), stand=at("Then you try"),
    nothing=at("nothing there"), quick=at("It's like quicksand"), kick=at("The more you kick"), sink=at("sink"),
    three=at("Three metres down"), lost=at("everything anyone ever lost"), socks=at("Socks"), ret=at("A retainer"),
    phone=at("A phone"), ringing=at("still ringing"), ten=at("Ten metres down"), alone=at("not alone"),
    gary=at("This is Gary"), since=at("since"), remember=at("Then you remember"), shake=at("Shake a bag"),
    biggest=at("the biggest ones"), top=at("to the top"), grab=at("So you grab"), book=at("book a party"),
    thirty=at("Thirty kids"), jumping=at("All jumping"), pit=at("The pit shakes"), rise=at("start to rise"),
    faster=at("Gary rises faster"), nut=at("Gary is a bigger nut"), burst=at("You burst out"), middle=at("middle of the party"),
    stare=at("stare at you"), atpit=at("Then at the pit"), jumpin=at("Then they all jump in"), end=WORDS[-1]["e"],
)
T["stare0"] = T["stare"] - 0.6

# ------------------------------------------------------------------ world constants
S_H = 0.9                    # hero puppet scale in the shaft (world px per unit)
R = 34                       # ball radius
SX0, SX1 = 250, 1290         # the shaft between its padded walls
M = 420                      # world px per metre underground
HX = 770                     # hero's x in the shaft
GARY_X = 1100

# room (plate at 2x = 1536 x 2688); the pit is drawn by code on the plate's open floor
RW, RH = 1536, 2688
FLOOR = 2190                 # the pit's surface line in the room
PIT_X0, PIT_X1 = 470, 1400   # the pit opening
CASTLE = (250, 2300)         # bouncy castle foot (x, y)
TABLE = (1300, 2470)


def hero_y_for_depth(m):
    return m * M


# ------------------------------------------------------------------ helpers
def lerp(a, b, u):
    return a + (b - a) * u


def seg(t, a, b, kind="io"):
    return ease((t - a) / max(1e-6, b - a), kind)


def tread(t, amp=1.0, fast=1.0):
    k = math.sin(t * 7 * fast); c = math.cos(t * 7 * fast)
    return dict(hf=(120 + 30 * k * amp, -40 + 50 * c * amp), hb=(-120 - 30 * k * amp, -40 - 50 * c * amp),
                ff=(30 + 40 * math.sin(t * 9 * fast) * amp, 200 - 20 * abs(c) * amp),
                fb=(-20 - 40 * math.sin(t * 9 * fast) * amp, 205 - 20 * abs(k) * amp))


class Cam:
    def __init__(self, cx, cy, vw):
        self.cx, self.cy, self.vw = cx, cy, vw
        self.vh = vw * OH / OW
        self.x0, self.y0 = cx - vw / 2, cy - self.vh / 2
        self.k = OW * SS / vw

    def T(self, w):
        return ((w[0] - self.x0) * self.k, (w[1] - self.y0) * self.k)

    def S(self, w):           # screen px (final size)
        return ((w[0] - self.x0) * OW / self.vw, (w[1] - self.y0) * OW / self.vw)


def room_cam(c):
    """Keep a room camera inside the painted plate."""
    vw = min(c.vw, RW); vh = vw * OH / OW
    if vh > RH:
        vw = RH * OW / OH; vh = RH
    cx = max(vw / 2, min(RW - vw / 2, c.cx)); cy = max(vh / 2, min(RH - vh / 2, c.cy))
    return Cam(cx, cy, vw)


def cam_keys(t, keys):
    """keys [(t, cx, cy, vw, ease)] -> Cam."""
    if t <= keys[0][0]:
        return Cam(*keys[0][1:4])
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = seg(t, a[0], b[0], b[4])
            return Cam(lerp(a[1], b[1], u), lerp(a[2], b[2], u), lerp(a[3], b[3], u))
    return Cam(*keys[-1][1:4])


_PLATE = None


def plate():
    global _PLATE
    if _PLATE is None:
        _PLATE = Image.open(PLATE).convert("RGB").resize((RW, RH), Image.LANCZOS)
    return _PLATE


def room_bg(cam, blur=0.0):
    bg = plate().resize((OW, OH), Image.BILINEAR, box=(cam.x0, cam.y0, cam.x0 + cam.vw, cam.y0 + cam.vh))
    return bg.filter(ImageFilter.GaussianBlur(blur)) if blur else bg


def finish_layer(frame, lay, warm=(0.99, 0.95, 0.88)):
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    small = Image.merge("RGBA", (r.point(lambda v: int(v * warm[0])), g.point(lambda v: int(v * warm[1])),
                                 b.point(lambda v: int(v * warm[2])), a))
    frame.alpha_composite(small)
    return frame


def puppet(lay, cam, p, s, t):
    return rig.draw(lay, p, cam.T, s, cam.k, t)


def shadow(lay, cam, x0, x1, y, a=80):
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((*cam.T((x0, y - 18)), *cam.T((x1, y + 16))), fill=(30, 15, 0, a))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * SS)))


def base(p, **kw):
    q = dict(STAND); q.update(p); q.update(kw)
    return q


# ------------------------------------------------------------------ ROOM pieces
def pit_back(d, cam, t, jig=0.0, hole=None, spray=None):
    """The pit as seen in the room: padded rim + the ball surface (behind characters standing in it)."""
    k = cam.k
    x0, x1 = PIT_X0, PIT_X1
    d.rounded_rectangle((*cam.T((x0 - 60, FLOOR - 70)), *cam.T((x1 + 60, FLOOR + 230))), radius=40 * k, fill=(40, 110, 200),
                        outline=props.INK, width=max(2, int(6 * k)))
    for b in ball_field(x0, FLOOR - 40, x1, FLOOR + 40, R, seed=5, jig=jig, t=t):
        x, y = b[0], b[1]
        if hole and math.hypot(x - hole[0], (y - hole[1]) * 1.6) < hole[2]:
            continue
        ball(d, *cam.T((x, y)), R * k, b[2], k / 2)


def pit_front(d, cam, t):
    """The front padding of the pit (in front of anyone in the pit)."""
    k = cam.k
    for i in range(6):
        a = PIT_X0 - 60 + i * (PIT_X1 - PIT_X0 + 120) / 6
        col = ((230, 60, 70), (250, 200, 40), (60, 170, 90))[i % 3]
        d.rounded_rectangle((*cam.T((a + 4, FLOOR + 30)), *cam.T((a + (PIT_X1 - PIT_X0 + 120) / 6 - 4, FLOOR + 240))),
                            radius=22 * k, fill=col, outline=props.INK, width=max(2, int(6 * k)))


def spray_balls(d, cam, t, t0, cx, cy, n=26, power=1.0, seed=0, life=1.2):
    """Balls thrown up by a splash, falling back with gravity."""
    if not (t0 <= t < t0 + life):
        return
    u = t - t0
    for i in range(n):
        a = math.radians(-160 + 140 * h01(i, seed))
        v = (700 + 900 * h01(i, seed + 1)) * power
        x = cx + math.cos(a) * v * u * 0.6
        y = cy + math.sin(a) * v * u + 0.5 * 3000 * u * u
        if y > FLOOR + 40 and u > 0.2:
            continue
        ball(d, *cam.T((x, y)), R * cam.k, props.BALL_COLS[i % 6], cam.k / 2)


KIDS_N = 14


def kid_slots():
    """Where the party kids are in the room: on the castle (bouncing) or around the pit rim."""
    out = []
    for i in range(KIDS_N):
        if i < 8:
            out.append(("castle", CASTLE[0] - 230 + (i % 4) * 150 + (40 if i >= 4 else 0), CASTLE[1] - (60 if i >= 4 else 0)))
        else:
            out.append(("rim", PIT_X0 + 60 + (i - 8) * 150, FLOOR - 30))
    return out


def draw_kid(lay, cam, i, x, y, t, face="happy", look=(0.3, 0), bounce=0.0, jump=None, facing=1, s=0.6):
    p = base({}, x=x, y=y - (rig.HIP_H * s) - bounce, face=face, look=look, facing=facing, style=props.kid_style(i),
             blink=blink(t, i * 0.7))
    if bounce > 5:
        p.update(ff=(30, 170), fb=(-30, 170), hf=(80, -200), hb=(-80, -200))
    if jump:
        p.update(jump)
    puppet(lay, cam, p, s, t)


# ------------------------------------------------------------------ SHAFT pieces
def shaft_bg(cam, t, jig=0.0):
    """Soil cross-section, padded walls, balls behind everyone."""
    img = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    k = cam.k
    y_top, y_bot = cam.y0, cam.y0 + cam.vh
    # soil bands left and right of the shaft
    for yy in range(int(y_top) - 40, int(y_bot) + 40, 40):
        depth = max(0, yy)
        c = (122, 86, 56) if depth < 900 else (98, 70, 48) if depth < 2400 else (74, 54, 40)
        c = shade(c, 1 - min(0.5, depth / 9000))
        if yy < 0:
            continue
        d.rectangle((0, cam.T((0, yy))[1], OW * SS, cam.T((0, yy + 40))[1] + 1), fill=c)
    for i in range(60):                                       # stones in the soil
        sx = (h01(i, 1) * 240) if i % 2 else (1300 + h01(i, 2) * 236)
        sy = h01(i, 3) * 4800 + 120
        if y_top - 50 < sy < y_bot + 50:
            r = 14 + 26 * h01(i, 4)
            p = cam.T((sx, sy))
            d.ellipse((p[0] - r * k, p[1] - r * 0.7 * k, p[0] + r * k, p[1] + r * 0.7 * k), fill=(140, 124, 110), outline=props.INK,
                      width=max(1, int(3 * k)))
    if y_top < 0:                                             # the play centre above the floor (cutaway)
        hpx = int(-y_top * k)
        top = plate().resize((OW * SS, max(1, hpx)), Image.BILINEAR, box=(max(0, cam.x0), FLOOR + y_top, min(RW, cam.x0 + cam.vw), FLOOR))
        img.paste(top, (0, 0))
    if y_top < 140:                                           # the concrete floor slab of the play centre
        d.rectangle((*cam.T((0, 0)), *cam.T((RW, 120))), fill=(170, 170, 176), outline=props.INK, width=max(2, int(5 * k)))
    # shaft interior back colour + padded walls
    d.rectangle((*cam.T((SX0, max(0, y_top))), *cam.T((SX1, y_bot + 10))), fill=(36, 40, 70))
    for x in (SX0 - 40, SX1):
        d.rectangle((*cam.T((x, max(0, y_top))), *cam.T((x + 40, y_bot + 10))), fill=(40, 110, 200), outline=props.INK,
                    width=max(2, int(5 * k)))
    for b in ball_field(SX0, max(-R, y_top), SX1, y_bot, R, seed=11, jig=jig, t=t):
        if b[1] < -R * 0.2:
            continue
        light = 1.0 - min(0.55, max(0, b[1]) / 8000)
        ball(d, *cam.T((b[0], b[1])), R * k, b[2], k / 2, light)
    return img


def front_balls(d, cam, t, bodies, jig=0.0, density=0.2, faces=()):
    for b in ball_field(SX0, max(-R, cam.y0), SX1, cam.y0 + cam.vh, R, seed=23, jig=jig, t=t):
        if h01(b[3], b[4], 99) > density or b[1] < 0:
            continue
        x, y = push(b[0], b[1], bodies)
        if any(math.hypot(x - fx, y - fy) < fr for fx, fy, fr in faces):
            continue
        light = 1.0 - min(0.55, max(0, y) / 8000)
        ball(d, *cam.T((x, y)), R * cam.k, b[2], cam.k / 2, light)


def depth_sign(frame, metres):
    if metres is None:
        return
    panel_text(frame, (40, 230, 330, 400), [("DEPTH", 34, (90, 90, 90)), (f"{metres:.0f} m", 78)], bg=(255, 250, 235))


LOST = [("sock", 380, 1150, (240, 240, 240), 20), ("sock", 1150, 1260, (230, 80, 80), -30), ("shoe", 520, 1500, (60, 140, 220), 0),
        ("car", 1080, 1560, None, 0), ("glasses", 420, 1340, None, 0), ("sock", 960, 1420, (90, 190, 110), 60),
        ("sock", 600, 1700, (250, 200, 40), -50), ("sock", 1200, 1780, (140, 110, 220), 15), ("shoe", 1180, 1950, (230, 60, 70), 0),
        ("sock", 330, 1880, (240, 140, 60), 80), ("sock", 1210, 1080, (60, 150, 230), -70), ("glasses", 1150, 1660, None, 0),
        ("sock", 470, 1600, (240, 120, 180), 35), ("car", 380, 1100, None, 0), ("sock", 1000, 1900, (250, 140, 50), -10)]


def lost_things(d, cam, t, skip=()):
    k = cam.k
    for i, (kind, x, y, col, ang) in enumerate(LOST):
        if i in skip:
            continue
        p = cam.T((x, y))
        if kind == "sock":
            props.sock(d, p[0], p[1], 2.3 * k, col, ang, k / 2)
        elif kind == "shoe":
            props.shoe(d, p[0], p[1], 2.2 * k, col, k / 2)
        elif kind == "car":
            props.toy_car(d, p[0], p[1], 2.0 * k, k / 2)
        elif kind == "glasses":
            props.sunglasses(d, p[0], p[1], 2.2 * k, k / 2)


def sock_clump(d, cam, cx, cy, n=40, part=0.0):
    for i in range(n):
        a = h01(i, 41) * 6.283; r = 40 + 160 * h01(i, 42)
        x = cx + math.cos(a) * r + part * (1 if math.cos(a) > 0 else -1) * 120
        y = cy + math.sin(a) * r * 0.8
        p = cam.T((x, y))
        props.sock(d, p[0], p[1], 2.2 * cam.k, props.KID_TOPS[i % 7] if i % 3 else (240, 240, 240), h01(i, 43) * 360, cam.k / 2)


def phone_obj(lay, cam, x, y, t, s=1.0, ring=True, ang=0.0):
    k = cam.k
    buzz = 4 * math.sin(t * 90) if ring else 0
    w, h = 56 * s * k, 100 * s * k
    im = Image.new("RGBA", (int(w + 40 * k), int(h + 40 * k)), (0, 0, 0, 0))
    q = ImageDraw.Draw(im)
    q.rounded_rectangle((20 * k, 20 * k, 20 * k + w, 20 * k + h), radius=10 * s * k, fill=(30, 30, 36), outline=props.INK, width=max(2, int(4 * k)))
    q.rounded_rectangle((20 * k + 5 * s * k, 20 * k + 9 * s * k, 20 * k + w - 5 * s * k, 20 * k + h - 9 * s * k), radius=6 * s * k,
                        fill=(150, 225, 255))
    im = im.rotate(ang + buzz, expand=True, resample=Image.BICUBIC)
    p = cam.T((x, y))
    lay.alpha_composite(im, (int(p[0] - im.width / 2), int(p[1] - im.height / 2)))
    if ring:                                                  # vibration marks
        d = ImageDraw.Draw(lay)
        for sgn in (-1, 1):
            for j in range(2):
                ox = p[0] + sgn * (w / 2 + (16 + 14 * j) * k)
                d.arc((ox - 10 * k, p[1] - 22 * k, ox + 10 * k, p[1] + 22 * k), 270 - 60 if sgn > 0 else 90 - 60,
                      270 + 60 if sgn > 0 else 90 + 60, fill=(255, 255, 255), width=max(2, int(4 * k)))


# ------------------------------------------------------------------ shots
def hero_room(t):
    """The hero in the room: run, leap, cannonball (shot 1)."""
    t_jump = T["nobottom"] - 2.25
    t_land = T["nobottom"] - 1.15
    if t < t_jump:
        ph = t * 2 * math.pi / 0.42
        k = math.sin(ph)
        x = -120 + 900 * t / max(t_jump, 0.1) * 0.62
        return base({}, x=x, y=FLOOR + 230 - (rig.HIP_H + 10 * abs(math.cos(ph))) * 1.0, lean=14, facing=1,
                    ff=(10 + 70 * k, 200 - 40 * max(0, math.cos(ph))), fb=(-10 - 70 * k, 200 - 40 * max(0, -math.cos(ph))),
                    hf=(40 - 90 * k, -40), hb=(-40 + 90 * k, -40), face="happy", look=(0.6, 0.1)), False
    x_a = -120 + 900 * 0.62
    if t < t_land:
        u = (t - t_jump) / (t_land - t_jump)
        x = lerp(x_a, 900, u)
        y = FLOOR + 230 - rig.HIP_H - 40 - 1000 * 4 * u * (1 - u) * 0.6 + u * 120
        tuck = min(1, u * 3)
        return base({}, x=x, y=y, facing=1, rot=-20 * tuck, ff=(lerp(30, 90, tuck), lerp(200, 40, tuck)), fb=(lerp(-30, 60, tuck), lerp(200, 50, tuck)),
                    hf=(lerp(60, 130, tuck), lerp(-40, 40, tuck)), hb=(lerp(-60, 100, tuck), lerp(-40, 50, tuck)),
                    face="joy" if u < 0.7 else "happy", lean=10), False
    u = min(1.0, (t - t_land) / 0.5)
    return base({}, x=900, y=FLOOR - 200 + 900 * u, facing=1, rot=-20, ff=(90, 40), fb=(60, 50), hf=(130, 40), hb=(100, 50),
                face="joy", lean=10), True


def shot_cannonball(t):
    cam = cam_keys(t, [(0, 640, FLOOR - 640, 1350, "lin"), (T["nobottom"] - 1.6, 760, FLOOR - 620, 1300, "io"),
                       (T["nobottom"], 860, FLOOR - 540, 1100, "io")])
    cam = room_cam(cam)
    frame = room_bg(cam).convert("RGBA")
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    p, inpit = hero_room(t)
    t_land = T["nobottom"] - 1.15
    pit_back(d, cam, t, hole=(900, FLOOR, 220) if t > t_land else None)
    if not inpit:
        if p["y"] > FLOOR - rig.HIP_H - 60:
            shadow(lay, cam, p["x"] - 110, p["x"] + 130, FLOOR + 228)
        puppet(lay, cam, p, 1.0, t)
    else:
        sub = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        puppet(sub, cam, p, 1.0, t)
        cut = cam.T((0, FLOOR))[1]
        sub = sub.crop((0, 0, sub.width, int(cut))); lay.alpha_composite(sub)
        d = ImageDraw.Draw(lay)
        pit_back_surface_ring(d, cam, t, 900)
    spray_balls(d, cam, t, t_land, 900, FLOOR, n=30, power=1.0)
    pit_front(d, cam, t)
    return finish_layer(frame, lay), dict(sfx=[(t_land, "splash")])


def pit_back_surface_ring(d, cam, t, cx):
    for i in range(12):
        a = i / 12 * 6.283
        x, y = cx + math.cos(a) * 200, FLOOR + math.sin(a) * 50
        ball(d, *cam.T((x, y)), R * cam.k, props.BALL_COLS[i % 6], cam.k / 2)


def shot_reveal(t):
    """Cutaway: the pit under the floor goes down for ever; he is sinking just under the surface."""
    t0 = T["nobottom"]; t1 = T["atfirst"]
    u = seg(t, t0 + 0.2, t1 - 0.1)
    cam = Cam(770, lerp(-200, 2600, u), lerp(1500, 1900, u))
    frame = shaft_bg(cam, t)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    hy = 260 + 220 * seg(t, t0, t1)
    p = base(tread(t, 0.6), x=HX, y=hy, face="surprised", look=(0.3, 0.6), facing=1)
    puppet(lay, cam, p, S_H, t)
    front_balls(d, cam, t, [(HX, hy - 100, 260)], density=0.18)
    frame.alpha_composite(lay)
    dark = props.darkness(frame.size, lambda y: min(250, max(0, ((y / cam.k + cam.y0) - 1400) / 2200 * 250)), [])
    frame.alpha_composite(dark)
    frame = frame.resize((OW, OH), Image.LANCZOS)
    return frame, {}


def shot_fun(t):
    """Best day ever: he pops up and throws balls."""
    t0 = T["atfirst"]
    cam = cam_keys(t, [(t0, 900, FLOOR - 420, 900, "lin"), (T["stand"], 900, FLOOR - 470, 820, "io")])
    cam = room_cam(cam)
    frame = room_bg(cam, 1.2).convert("RGBA")
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pit_back(d, cam, t)
    up = seg(t, t0, t0 + 0.5, "back")
    hy = lerp(FLOOR + 400, FLOOR - 60, up)
    throw = math.sin((t - t0) * 7)
    p = base({}, x=880, y=hy, face="joy" if t > T["best"] - 0.2 else "happy", look=(0.2, -0.8), facing=1, lean=-6,
             hf=(110 + 40 * throw, -280 - 40 * throw), hb=(-110 - 40 * throw, -260 + 40 * throw), open_f=True, open_b=True)
    sub = Image.new("RGBA", lay.size, (0, 0, 0, 0)); puppet(sub, cam, p, 1.0, t)
    cut = cam.T((0, FLOOR + 10))[1]; lay.alpha_composite(sub.crop((0, 0, sub.width, int(cut))))
    d = ImageDraw.Draw(lay)
    for i in range(10):                                       # balls tossed up in arcs
        st = t0 + 0.5 + i * 0.22
        if st < t < st + 1.1:
            u = t - st
            x = 880 + (-1) ** i * (80 + 260 * u)
            y = FLOOR - 300 - 1300 * u + 0.5 * 2800 * u * u
            ball(d, *cam.T((x, y)), R * cam.k, props.BALL_COLS[i % 6], cam.k / 2)
    pit_surface_front(d, cam, t, 880)
    pit_front(d, cam, t)
    return finish_layer(frame, lay), {}


def pit_surface_front(d, cam, t, cx):
    for b in ball_field(cx - 260, FLOOR - 10, cx + 260, FLOOR + 50, R, seed=31):
        ball(d, *cam.T((b[0], b[1])), R * cam.k, b[2], cam.k / 2)


def shaft_hero(t):
    """The hero's whole journey down and up the shaft as one function of time (keeps continuity across cuts)."""
    keys = [
        (T["stand"], dict(y=230, face="neutral", look=(0.2, 0.8)), "lin"),
        (T["nothing"], dict(y=250, face="surprised", look=(0.0, 1.0)), "io"),
        (T["quick"], dict(y=300, face="worried", look=(0.3, 0.6)), "io"),
        (T["kick"], dict(y=380, face="scared"), "io"),
        (T["three"] - 0.3, dict(y=900, face="scared", look=(0.0, -0.9)), "in"),
        (T["three"] + 1.2, dict(y=1250, face="surprised", look=(0.9, 0.2)), "io"),
        (T["lost"] + 0.6, dict(y=1450, face="surprised", look=(-0.8, 0.4)), "lin"),
        (T["socks"], dict(y=1600, face="surprised", look=(0.6, -0.3)), "io"),
        (T["phone"], dict(y=1700, face="neutral", look=(0.2, 0.8)), "io"),
        (T["ten"], dict(y=1800, face="surprised", look=(0.6, 0.4)), "io"),
        (T["alone"], dict(y=4050, face="worried", look=(0.6, 0.2)), "io"),
        (T["alone"] + 0.25, dict(face="shock", look=(1.0, 0.0)), "snap"),
        (T["gary"] + 0.6, dict(face="surprised", look=(1.0, 0.0)), "io"),
        (T["remember"], dict(face="thinking", look=(0.3, -0.6)), "io"),
        (T["remember"] + 1.2, dict(face="determined", look=(0.6, -0.3)), "io"),
        (T["grab"], dict(face="smug", look=(0.5, 0.7)), "io"),
        (T["pit"], dict(y=4050, face="surprised", look=(0, -1)), "lin"),
        (T["faster"], dict(y=2600, face="happy", look=(0, -1)), "in"),
        (T["nut"], dict(y=1900, face="annoyed", look=(0.7, -0.8)), "lin"),
        (T["burst"], dict(y=900, face="annoyed", look=(0, -1)), "lin"),
    ]
    q = keyed([(a, dict(b, x=HX), c) for a, b, c in keys], t)
    amp = 1.6 if T["kick"] < t < T["three"] else (0.3 if T["three"] < t < T["pit"] else 0.8)
    q.update(tread(t, amp, 1.8 if T["kick"] < t < T["three"] else 1.0))
    if T["pit"] < t:                                         # rising: arms up, legs dangle
        q.update(hf=(190, -250), hb=(-190, -250), ff=(26, 212), fb=(-26, 212), open_f=True, open_b=True)
    if T["remember"] + 0.5 <= t < T["shake"]:                # the idea: a hand goes up
        q.update(hf=(150, -300), open_f=False)
    if T["ret"] <= t < T["phone"] - 0.1:                     # holds the retainer up: ew
        q.update(hf=(150, -170), face="annoyed", look=(0.9, -0.3))
    q["blink"] = blink(t, 1.3) if q.get("face") not in ("shock", "scared") else 0
    q["y"] = q.get("y", 230)
    return base(q)


def gary_pose(t):
    keys = [(T["alone"], dict(y=4080, x=GARY_X + 60, face="neutral", look=(-1, 0)), "lin"),
            (T["gary"] + 0.3, dict(face="happy", hf=(230, -230), look=(-1, 0)), "io"),            # waves
            (T["since"], dict(face="neutral", hf=(290, -380), hb=(-60, 30), look=(0.7, -0.8)), "io"),     # points at his day count
            (T["remember"] - 0.35, dict(), "io"),                                          # holds the point
            (T["remember"] + 0.2, dict(hf=(60, 30), look=(-1, 0)), "io"),
            (T["book"], dict(face="thinking", look=(-0.8, 0.6)), "io"),
            (T["pit"], dict(y=4080, face="surprised", look=(0, -1)), "lin"),
            (T["faster"], dict(y=2100, face="happy", look=(0, -1), x=GARY_X - 40), "in"),
            (T["nut"], dict(y=1100, face="smug", look=(-0.8, 0.6)), "lin"),
            (T["burst"], dict(y=-300), "in")]
    q = keyed(keys, t)
    if T["gary"] + 0.3 < t < T["since"]:
        q["hf"] = (230, -230 + 40 * math.sin(t * 14))
    if T["pit"] < t:
        q.update(hb=(-230, -220), ff=(26, 212), fb=(-26, 212), open_f=True, open_b=True)
        q["hf"] = (230, -220) if t < T["faster"] + 0.5 else (240, -170)
    if t < T["pit"]:
        tr = tread(t, 0.4)
        if T["since"] - 0.3 <= t < T["remember"]:            # the pointing arm stays on the sign
            tr.pop("hf")
        q.update(tr)
    if T["gary"] + 0.3 < t < T["since"]:
        q["hf"] = (230, -230 + 40 * math.sin(t * 14))
    q.update(style=props.gary_style(), facing=-1, blink=blink(t, 0.2))
    return base(q)


def shaft_shot(t, cam, sign=None, lights=None, jig=0.0, show_gary=False, phone=None, socks=None, extra=None, depth_a=None, top=None):
    frame = shaft_bg(cam, t, jig)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lost_things(d, cam, t, skip=(socks or ()))
    if extra:
        extra(lay, d, cam)
    p = shaft_hero(t)
    J, _ = puppet(lay, cam, p, S_H, t)
    bodies = [(HX, p["y"] - 150, 300)]
    faces = [(HX + 20, p["y"] - 300, 170)]
    if show_gary:
        g = gary_pose(t)
        puppet(lay, cam, g, 1.12, t)
        bodies.append((g["x"], g["y"] - 180, 360)); faces.append((g["x"] - 20, g["y"] - 360, 200))
    front_balls(ImageDraw.Draw(lay), cam, t, bodies, jig=jig, density=0.16, faces=faces)
    if top:
        top(lay, ImageDraw.Draw(lay), cam)
    if phone:
        phone(lay, cam, p, J)
    frame.alpha_composite(lay)
    if depth_a:
        frame.alpha_composite(props.darkness(frame.size, depth_a, lights or []))
    out = frame.resize((OW, OH), Image.LANCZOS)
    if sign is not None:
        depth_sign(out, sign)
    return out


def hand_pt(p, J, s):
    W, E = J["Wf"], J["Ef"]
    dx, dy = W[0] - E[0], W[1] - E[1]; n = math.hypot(dx, dy) or 1
    return rig.world_point(p, s, (W[0] + dx / n * 30, W[1] + dy / n * 30))


def metres_at(y):
    return max(0, y / M)


def shot_stand(t):
    p = shaft_hero(t)
    u = seg(t, T["nothing"] - 0.3, T["nothing"] + 0.8)
    cam = Cam(HX, lerp(p["y"] - 120, p["y"] + 500, u), lerp(1000, 1250, u))
    return shaft_shot(t, cam, depth_a=lambda y: 0), {}


def shot_sink(t):
    p = shaft_hero(t)
    cam = Cam(HX, p["y"] + 60, 1150)
    return shaft_shot(t, cam, sign=metres_at(p["y"] + 200) if t > T["kick"] + 0.5 else None,
                      depth_a=lambda y: 0), {}


def shot_lost(t):
    p = shaft_hero(t)
    u = seg(t, T["three"], T["lost"] + 0.6)
    cam = Cam(lerp(HX, 790, u), p["y"] + 40, lerp(1150, 1400, u))
    return shaft_shot(t, cam, sign=metres_at(p["y"] + 200), depth_a=lambda y: 30), {}


def shot_socks(t):
    """Socks (clump parts around him, one lands on his head); a retainer (he holds it, drops it)."""
    p = shaft_hero(t)
    cam = Cam(HX + 40, p["y"] - 170, 760)

    def extra(lay, d, cam):
        sock_clump(d, cam, HX + 120, p["y"] - 260, part=seg(t, T["socks"], T["socks"] + 0.6))

    fr = shaft_shot(t, cam, depth_a=lambda y: 40, extra=extra, phone=hold_retainer if t > T["ret"] - 0.1 else None)
    return fr, {}


def hold_retainer(lay, cam, p, J):
    x, y = hand_pt(p, J, S_H)
    props.retainer(ImageDraw.Draw(lay), *cam.T((x + 10, y - 40)), 2.2 * cam.k, cam.k / 2)


def shot_phone(t):
    p = shaft_hero(t)
    grab = T["ringing"] - 0.15
    if t < T["ringing"] + 0.35:
        cam = Cam(HX + 60, p["y"] - 60, 900)

        def ph(lay, cam, p, J):
            if t < grab:
                phone_obj(lay, cam, HX + 200, p["y"] + 120, t, 1.3, ring=True, ang=-20)
            else:
                x, y = hand_pt(p, J, S_H); phone_obj(lay, cam, x, y - 30, t, 1.3, ring=True, ang=-10)
        q = shaft_shot(t, cam, depth_a=lambda y: 60, phone=ph,
                       lights=[(cam.S((HX + 200, p["y"] + 120))[0] * SS, cam.S((HX + 200, p["y"] + 120))[1] * SS, 500, 0.6)])
        return q, dict(sfx=[(T["phone"] + 0.1, "buzz")])
    return screen_insert(t, "MUM", ["2,048", "missed calls"], ring=True), {}


def screen_insert(t, title, lines, ring=False, button=None, done=None, tap_at=None):
    """A big phone in his hand, filling the frame (text fully on screen)."""
    fr = Image.new("RGB", (OW, OH), (22, 26, 44))
    d = ImageDraw.Draw(fr)
    for i in range(40):                                       # dim balls behind
        x, y = h01(i, 61) * OW, h01(i, 62) * OH
        ball(d, x, y, 60, props.BALL_COLS[i % 6], 1, 0.35)
    fr = fr.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(fr)
    buzz = 6 * math.sin(t * 80) if ring else 0
    x0, y0, x1, y1 = 250 + buzz, 330, 830 + buzz, 1500
    d.rounded_rectangle((x0 - 14, y0 - 14, x1 + 14, y1 + 14), radius=70, fill=rig.INK)
    d.rounded_rectangle((x0, y0, x1, y1), radius=60, fill=(30, 30, 38))
    d.rounded_rectangle((x0 + 30, y0 + 70, x1 - 30, y1 - 70), radius=36, fill=(236, 244, 255))
    panel_text(fr, (x0 + 50, y0 + 140, x1 - 50, y0 + 620), [(title, 110), *[(l, 66, (90, 96, 110)) for l in lines]], bg=None)
    if ring:
        for j, (cx, col) in enumerate(((x0 + 160, (230, 60, 70)), (x1 - 160, (60, 180, 90)))):
            d.ellipse((cx - 70, y1 - 330, cx + 70, y1 - 190), fill=col, outline=rig.INK, width=6)
    if button:
        pressed = tap_at is not None and t >= tap_at
        col = (60, 180, 90) if pressed else (40, 120, 220)
        d.rounded_rectangle((x0 + 70, y1 - 360, x1 - 70, y1 - 220), radius=40, fill=col, outline=rig.INK, width=6)
        panel_text(fr, (x0 + 70, y1 - 360, x1 - 70, y1 - 220), [(done if pressed else button, 54, (255, 255, 255))], bg=None)
        if tap_at is not None:                                # his thumb comes in and taps
            u = seg(t, tap_at - 0.5, tap_at, "io") - seg(t, tap_at + 0.15, tap_at + 0.6, "io") * 0.6
            tx, ty = lerp(x1 + 220, (x0 + x1) / 2 + 60, u), lerp(y1 + 260, y1 - 250, u)
            d.ellipse((tx - 95, ty - 70, tx + 95, ty + 120), fill=rig.INK)
            d.ellipse((tx - 85, ty - 60, tx + 85, ty + 110), fill=rig.C["skin"])
            d.ellipse((tx - 60, ty - 50, tx + 30, ty + 20), fill=(238, 190, 150))
    return fr.convert("RGBA")


def gary_lights(cam, g, t, on):
    hx, hy = rig.world_point(g, 1.12, rig.solve(g)["C"])
    sx, sy = cam.S((hx - 90, hy - 60))
    return (sx * SS, sy * SS)


def shot_dark(t):
    """Ten metres down: dark; the phone lights his face; then a headlamp clicks on."""
    p = shaft_hero(t)
    cam = Cam(HX + 120, p["y"] - 140, 1000)
    on = t >= T["alone"] + 0.15

    def ph(lay, cam, p, J):
        x, y = hand_pt(p, J, S_H); phone_obj(lay, cam, x, y - 30, t, 1.3, ring=False, ang=-10)
    x, y = HX + 120, p["y"] - 220
    lights = [(cam.S((x, y))[0] * SS, cam.S((x, y))[1] * SS, 700, 0.85)]
    fr = shaft_shot(t, cam, sign=metres_at(p["y"] + 200), show_gary=on, phone=ph, lights=lights + ([(OW * SS * 0.8, OH * SS * 0.42, 1500, 1.0)] if on else []),
                    depth_a=lambda y: 238)
    if on:
        g = gary_pose(t)
        apex = gary_lights(cam, g, t, on)
        fr.alpha_composite(props.cone_light(fr.size, (apex[0] / SS, apex[1] / SS), (-1, 0.15), 900, 0.35, 0.7))
    return fr, dict(sfx=[(T["alone"] + 0.15, "click")])


def gary_extra(lay, d, cam):
    """Gary's camp: a pizza-box sign counting his days, a sock hammock."""
    x, y = GARY_X - 230, 4080 - 820
    p0, p1 = cam.T((x - 120, y - 80)), cam.T((x + 120, y + 80))
    box = (int(p0[0]), int(p0[1]), int(p1[0]), int(p1[1]))
    hgt = box[3] - box[1]
    ImageDraw.Draw(lay).rectangle(box, fill=(200, 160, 100), outline=rig.INK, width=max(2, int(5 * cam.k)))
    panel_text(lay, box, [("DAY", hgt * 0.22, rig.INK), ("10,227", hgt * 0.38, rig.INK)], bg=None)


def shot_gary(t):
    p = shaft_hero(t)
    cam = cam_keys(t, [(T["gary"], HX + 220, p["y"] - 160, 1100, "lin"), (T["remember"], HX + 260, p["y"] - 200, 1000, "io")])
    lights = [(OW * SS * 0.55, OH * SS * 0.42, 1700, 1.0)]
    fr = shaft_shot(t, cam, show_gary=True, lights=lights, depth_a=lambda y: 225, top=gary_extra)
    return fr, {}


def shot_remember(t):
    p = shaft_hero(t)
    cam = Cam(HX + 30, p["y"] - 270, 640)
    fr = shaft_shot(t, cam, show_gary=False, lights=[(OW * SS * 0.5, OH * SS * 0.45, 1500, 1.0)], depth_a=lambda y: 200)
    return fr, {}


def shot_nuts(t):
    """Insert: the Brazil nut effect, shown with a jar of mixed nuts being shaken."""
    t0, t1 = T["shake"], T["grab"]
    fr = Image.new("RGBA", (OW, OH), (246, 236, 214, 255))
    d = ImageDraw.Draw(fr)
    panel_text(fr, (90, 210, 990, 330), [("THE BRAZIL NUT EFFECT", 60)], bg=(255, 250, 240))
    shake = math.sin((t - t0) * 26) * (1 if t0 + 0.4 < t < T["top"] + 0.2 else 0)
    cx, cy = 540 + 50 * shake, 1000
    jar = (cx - 270, cy - 380, cx + 270, cy + 420)
    d.rounded_rectangle((jar[0] - 10, jar[1] - 10, jar[2] + 10, jar[3] + 10), radius=80, fill=rig.INK)
    d.rounded_rectangle(jar, radius=70, fill=(214, 236, 240))
    d.rectangle((cx - 230, jar[1] - 70, cx + 230, jar[1] + 10), fill=(200, 60, 60), outline=rig.INK, width=8)
    rise = seg(t, t0 + 0.6, T["top"] + 0.3)
    big = (cx, lerp(cy + 270, cy - 230, rise))
    for i in range(70):                                       # small nuts settle as the big one rises
        x = cx - 215 + (i % 10) * 48 + (24 if (i // 10) % 2 else 0) * 0.8 + (h01(i, 5) - 0.5) * 22 + 8 * math.sin(t * 30 + i) * abs(shake)
        y = cy + 362 - (i // 10) * 50 + (h01(i, 6) - 0.5) * 16 + 8 * math.cos(t * 33 + i) * abs(shake)
        if math.hypot(x - big[0], (y - big[1]) * 1.3) < 140:
            y += 120 if y > big[1] else -120
        y = min(y, cy + 380)
        if y < cy - 240:
            continue
        col = (196, 140, 80) if i % 3 else (226, 186, 120)
        a = h01(i, 7) * 50 - 25
        d.polygon(rig.ellipse_pts(x, y, 28, 20, a), fill=rig.INK)
        d.polygon(rig.ellipse_pts(x, y, 23, 15, a), fill=col)
    bx, by = big
    d.ellipse((bx - 120, by - 62, bx + 120, by + 62), fill=rig.INK)
    d.ellipse((bx - 110, by - 52, bx + 110, by + 52), fill=(110, 64, 34))
    d.ellipse((bx - 70, by - 40, bx - 10, by - 14), fill=(150, 96, 56))
    if t > T["top"]:
        panel_text(fr, (560, by - 300, 1040, by - 170), [("BIGGEST ON TOP", 44, (255, 255, 255))], bg=(230, 60, 70))
    for side in (-1, 1):                                      # two hands gripping the jar
        hx = cx + side * 300
        d.ellipse((hx - 80, cy - 70, hx + 80, cy + 90), fill=rig.INK)
        d.ellipse((hx - 70, cy - 60, hx + 70, cy + 80), fill=rig.C["skin"])
    return fr, dict(sfx=[(t0 + 0.4, "rattle"), (t0 + 1.4, "rattle")])


def shot_book(t):
    t0 = T["grab"]
    if t < T["book"] - 0.6:
        p = shaft_hero(t)
        cam = Cam(HX + 160, p["y"] - 260, 900)

        def ph(lay, cam, p, J):
            x, y = hand_pt(p, J, S_H); phone_obj(lay, cam, x, y - 30, t, 1.3, ring=False, ang=-10)
        fr = shaft_shot(t, cam, show_gary=True, phone=ph, lights=[(OW * SS * 0.5, OH * SS * 0.45, 1700, 1.0)], depth_a=lambda y: 210)
        return fr, {}
    return screen_insert(t, "PARTY", ["Bouncy castle", "30 kids"], button="BOOK", done="BOOKED!", tap_at=T["book"] + 0.4), \
        dict(sfx=[(T["book"] + 0.4, "click"), (T["book"] + 0.5, "joy")])


def shot_party_jump(t):
    """Thirty kids, all jumping at once on the bouncy castle next to the pit: the room shakes."""
    t0 = T["thirty"]
    shake = 14 * abs(math.sin((t - T["jumping"]) * 7.5)) if t > T["jumping"] else 0
    cam = cam_keys(t, [(t0, 640, FLOOR - 600, 1300, "lin"), (T["pit"], 700, FLOOR - 560, 1220, "io")])
    cam = room_cam(Cam(cam.cx + math.sin(t * 60) * shake * 0.5, cam.cy + shake, cam.vw))
    frame = room_bg(cam).convert("RGBA")
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sq = abs(math.sin((t - T["jumping"]) * 7.5)) if t > T["jumping"] else 0.3 * abs(math.sin(t * 5))
    props.castle(d, cam.T, cam.k, CASTLE[0], CASTLE[1], 760, 640, squash=sq, t=t)
    pit_back(d, cam, t, jig=6 * sq)
    for i, (where, x, y) in enumerate(kid_slots()[:8]):
        ph = 0 if t > T["jumping"] else i * 0.7
        b = 120 * abs(math.sin((t - T["jumping"]) * 3.75 + ph)) if t > T["jumping"] else 60 * abs(math.sin(t * 4 + ph))
        draw_kid(lay, cam, i, x, y, t, face="joy" if i % 2 else "happy", bounce=b, s=0.62)
    for i, c in enumerate(((230, 60, 70), (250, 200, 40), (40, 120, 220), (90, 190, 110))):
        props.balloon(d, *cam.T((120 + i * 160, FLOOR - 1300 - 60 * (i % 2))), 46 * cam.k / 2, c, cam.k / 2, t, i)
    pit_front(d, cam, t)
    return finish_layer(frame, lay), dict(sfx=[(T["jumping"] + k * 0.42, "thump") for k in range(5)])


def shot_rise(t):
    p = shaft_hero(t)
    jig = 7
    cam = Cam(HX + 120, p["y"] - 250, 1150)
    fr = shaft_shot(t, cam, sign=metres_at(p["y"] + 200), show_gary=True, jig=jig, lights=[(OW * SS * 0.5, OH * SS * 0.45, 1800, 1.0)],
                    depth_a=lambda y: max(0, min(220, (p["y"] - 1000) / 3000 * 220)))
    return fr, dict(sfx=[(T["pit"] + 0.1, "rumble")])


def shot_faster(t):
    p = shaft_hero(t)
    cam = Cam(HX + 140, p["y"] - 420, 1250)
    fr = shaft_shot(t, cam, sign=metres_at(p["y"] + 200), show_gary=True, jig=7, depth_a=lambda y: max(0, min(160, (p["y"] - 1000) / 3000 * 160)))
    return fr, dict(sfx=[(T["faster"] + 0.3, "whoosh")])


def shot_burst(t):
    """He bursts out of the pit into the party; Gary is already at the cake."""
    t0 = T["burst"]
    cam = cam_keys(t, [(t0, 860, FLOOR - 560, 1350, "lin"), (T["stare0"], 900, FLOOR - 520, 1300, "io")])
    cam = room_cam(cam)
    frame = room_bg(cam).convert("RGBA")
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    props.castle(d, cam.T, cam.k, CASTLE[0], CASTLE[1], 760, 640, squash=0.2 * abs(math.sin(t * 6)), t=t)
    props.cake_table(d, cam.T, cam.k, *TABLE, 420, slice_gone=True)
    gary = base({}, x=TABLE[0] - 230, y=TABLE[1] - rig.HIP_H * 1.0, style=props.gary_style(), facing=1, face="chew",
                mouth="chew" if int(t * 5) % 2 else "MBP", hf=(90, -200), look=(-0.6, 0.1), blink=blink(t, 0.5))
    pit_back(d, cam, t, hole=(880, FLOOR, 200))
    up = seg(t, t0 + 0.15, t0 + 0.55, "back")
    p = base({}, x=880, y=lerp(FLOOR + 500, FLOOR - 120, up), face="joy" if t < T["middle"] else "happy", look=(0.2, -0.6),
             hf=(140, -330), hb=(-140, -320), open_f=True, open_b=True, facing=1)
    sub = Image.new("RGBA", lay.size, (0, 0, 0, 0)); puppet(sub, cam, p, 1.0, t)
    cut = cam.T((0, FLOOR + 10))[1]; lay.alpha_composite(sub.crop((0, 0, sub.width, int(cut))))
    d = ImageDraw.Draw(lay)
    spray_balls(d, cam, t, t0 + 0.2, 880, FLOOR, n=34, power=1.1, seed=4)
    for i, (where, x, y) in enumerate(kid_slots()[:6]):
        draw_kid(lay, cam, i, x, y, t, face="surprised" if t > T["middle"] else "happy", look=(1, -0.2),
                 bounce=0 if t > T["middle"] else 40 * abs(math.sin(t * 4 + i)), s=0.62)
    puppet(lay, cam, gary, 1.0, t)
    pit_front(d, cam, t)
    return finish_layer(frame, lay), dict(sfx=[(t0 + 0.2, "splash")])


def shot_stare(t):
    """Thirty kids stare at you... then at the pit... then they all jump in."""
    t0 = T["stare0"]
    cam = cam_keys(t, [(t0, 860, FLOOR - 470, 1250, "lin"), (T["jumpin"], 860, FLOOR - 520, 1300, "io"), (DUR, 880, FLOOR - 560, 1400, "io")])
    cam = room_cam(cam)
    frame = room_bg(cam).convert("RGBA")
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    props.cake_table(d, cam.T, cam.k, *TABLE, 420, slice_gone=True)
    pit_back(d, cam, t, jig=4 if t > T["jumpin"] + 0.5 else 0)
    # the hero sits on the rim, Gary beside him with cake
    hero = base({}, x=PIT_X1 - 40, y=FLOOR - 60 - 44, rot=-4, ff=(212, 40), fb=(196, 58), hf=(60, 10), hb=(-90, 60),
                face="neutral" if t < T["jumpin"] else ("surprised" if t < T["jumpin"] + 1.2 else "neutral"),
                look=(-1, 0.1) if t < T["jumpin"] + 1.4 else (1, -0.1), facing=-1, blink=blink(t, 0.3))
    gary = base({}, x=TABLE[0] - 120, y=TABLE[1] - rig.HIP_H, style=props.gary_style(), facing=-1,
                face="chew" if t < T["jumpin"] + 1.6 else "neutral", mouth="chew" if int(t * 5) % 2 else "MBP", hf=(90, -200),
                look=(-1, 0.2) if t < T["jumpin"] + 1.4 else (-1, 0.0), blink=blink(t, 0.9))
    if t > T["jumpin"] + 1.6:                                  # Gary shrugs at him and takes another bite
        gary.update(hf=(80, -250), hb=(-110, -150), face="smug")
    puppet(lay, cam, gary, 1.0, t)
    kids = kid_slots(); behind, front = [], []
    for i, (where, x, y) in enumerate(kids):
        x = PIT_X0 - 330 + (i % 7) * 135 + (60 if i >= 7 else 0)
        y = FLOOR + 330 + (0 if i >= 7 else 70)
        look_at_you = t < T["atpit"]
        lk = (1, -0.3) if look_at_you else (0.6, 0.9)
        jump = None
        tj = T["jumpin"] + 0.35 + (i % 7) * 0.09 + (0.12 if i >= 7 else 0)
        if t > tj:
            u = min(1.0, (t - tj) / 0.55)
            tx = 700 + (i % 7) * 70
            x = lerp(x, tx, u); y = lerp(y, FLOOR + 380, u) - 700 * 4 * u * (1 - u)
            jump = dict(ff=(70, 60), fb=(40, 70), hf=(120, 30), hb=(90, 40), rot=-30 * u)
            if u >= 1:
                continue
        late = jump is not None and u > 0.55
        (behind if late else front).append((i, x, y, ("surprised" if look_at_you else "happy") if t < tj else "joy", lk, jump))
    puppet(lay, cam, hero, 1.0, t)
    for i, x, y, fc, lk, jump in behind:
        draw_kid(lay, cam, i, x, y, t, face=fc, look=lk, jump=jump, s=0.62)
    d = ImageDraw.Draw(lay)
    for k in range(3):
        spray_balls(d, cam, t, T["jumpin"] + 0.85 + k * 0.25, 760 + k * 150, FLOOR, n=18, power=0.9, seed=10 + k)
    pit_front(d, cam, t)
    for i, x, y, fc, lk, jump in sorted(front, key=lambda a: a[2]):
        draw_kid(lay, cam, i, x, y, t, face=fc, look=lk, jump=jump, s=0.62)
    return finish_layer(frame, lay), dict(sfx=[(T["jumpin"] + 0.9, "splash"), (T["jumpin"] + 1.2, "splash")])


SHOTS = [
    (0.0, shot_cannonball), (T["nobottom"], shot_reveal), (T["atfirst"], shot_fun), (T["stand"], shot_stand),
    (T["quick"], shot_sink), (T["three"], shot_lost), (T["socks"], shot_socks), (T["phone"], shot_phone),
    (T["ten"], shot_dark), (T["gary"], shot_gary), (T["remember"], shot_remember), (T["shake"], shot_nuts),
    (T["grab"], shot_book), (T["thirty"], shot_party_jump), (T["pit"], shot_rise), (T["faster"], shot_faster),
    (T["burst"], shot_burst), (T["stare0"], shot_stare),
]


def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    return cur


# ------------------------------------------------------------------ frames, grade, sound
GRAIN = None


def grade(img):
    """One shared grade for every layer: a touch of warmth, soft vignette, fine grain (ties puppet and paint together)."""
    global GRAIN
    if GRAIN is None:
        import random
        rnd = random.Random(3)
        g = Image.new("L", (OW // 2, OH // 2))
        g.putdata([128 + int(rnd.gauss(0, 9)) for _ in range(g.width * g.height)])
        GRAIN = g.resize((OW, OH)).convert("RGB")
        vig = Image.new("L", (OW, OH), 0)
        ImageDraw.Draw(vig).ellipse((-OW * 0.25, -OH * 0.15, OW * 1.25, OH * 1.15), fill=255)
        GRAIN = (GRAIN, vig.filter(ImageFilter.GaussianBlur(200)))
    img = img.convert("RGB")
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (20, 14, 10)), GRAIN[1]), 0.35)
    from PIL import ImageChops
    return ImageChops.overlay(img, GRAIN[0]) if False else Image.blend(img, ImageChops.overlay(img, GRAIN[0]), 0.5)


def render(i):
    t = i / FPS
    if "--keep" in ARGS and (OUT / "frames" / f"f{i:04d}.png").exists():
        return i
    start, fn = shot_at(t)
    out = fn(t)
    fr = out[0] if isinstance(out, tuple) else out
    if fr.size != (OW, OH):
        fr = fr.resize((OW, OH), Image.LANCZOS)
    grade(fr).save(OUT / "frames" / f"f{i:04d}.png")
    return i


def collect_sfx():
    """Each shot's selective sound moments (asked once per shot)."""
    ev = []
    for k, (start, fn) in enumerate(SHOTS):
        end = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR
        info = {}
        for t in (start + 0.01, (start + end) / 2):
            r = fn(t)
            if isinstance(r, tuple):
                info = r[1]
                break
        for (ts, kind) in info.get("sfx", []):
            if start <= ts < end:
                ev.append((ts, kind))
    return sorted(set(ev))


SFX_MAP = {"splash": [("rattle", {}), ("impact", {"strength": 0.35})], "buzz": [("torch_on", {})], "click": [("click", {})],
           "rattle": [("rattle", {})], "joy": [("joy", {})], "thump": [("thud", {"strength": 0.8})], "rumble": [("collapse", {})],
           "whoosh": [("whoosh", {})]}


def main():
    (OUT / "frames").mkdir(parents=True, exist_ok=True)
    n = int(DUR * FPS)
    if "--still" in ARGS:
        for t in [float(x) for x in ARGS[ARGS.index("--still") + 1].split(",")]:
            render(int(t * FPS))
        return
    rng = range(n)
    if "--frames" in ARGS:
        a, b = ARGS[ARGS.index("--frames") + 1].split("-"); rng = range(int(a), int(b) + 1)
    with Pool(os.cpu_count()) as pool:
        for _ in pool.imap_unordered(render, rng, chunksize=4):
            pass
    if "--frames" in ARGS:
        return
    ev = []
    for ts, kind in collect_sfx():
        for typ, extra in SFX_MAP[kind]:
            ev.append(dict(f=int(ts * FPS) + 1, type=typ, **extra))
    (OUT / "events.json").write_text(json.dumps(ev))
    beds = [[0, "party"], [T["nobottom"], "room"], [T["atfirst"], "party"], [T["stand"], "room"], [T["thirty"], "party"],
            [T["pit"], "room"], [T["burst"], "party"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 100, "cues": [[0, "playful"], [T["stand"], "mystery"], [T["ten"], "tense"],
                                                                               [T["remember"], "playful"], [T["pit"], "tense"],
                                                                               [T["burst"], "playful"], [T["jumpin"] + 0.3, "stop"]]}}))
    run = lambda *a: subprocess.run([str(x) for x in a], check=True)       # noqa: E731
    run(sys.executable, ROOT / "studio/director/sound.py", OUT / "events.json", OUT / "board.json", OUT / "sfx.wav")
    run(sys.executable, ROOT / "studio/director/music.py", OUT / "board.json", OUT / "music.wav")
    sys.path.insert(0, str(ROOT))
    from studio.director.pop_captions import write_ass
    write_ass(WORDS, str(OUT / "cap.ass"), size=58, margin_v=300)
    fonts = ROOT / "assets/fonts"
    run("ffmpeg", "-loglevel", "error", "-y", "-framerate", FPS, "-i", OUT / "frames/f%04d.png", "-vf", f"ass={OUT / 'cap.ass'}:fontsdir={fonts}",
        "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", OUT / "pic.mp4")
    run("ffmpeg", "-loglevel", "error", "-y", "-i", OUT / "pic.mp4", "-i", OUT / "sfx.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", OUT / "pic_sfx.mp4")
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "ballpit.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.18")
    print("done", OUT / "ballpit.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
