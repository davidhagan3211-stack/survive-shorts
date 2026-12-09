""""What if your car stalled on the train tracks?" (Channel 2, episode 31, 2026-12-09)

python3 channel2/stories/your_car_stalled_ep31/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md. Same method as the cruise baseline: painted plates (plates/) + the cut-out hero
and props drawn in code (channel2/puppet, rail_props), every cut anchored to Joey's words (at("phrase")). The crossing shots
share one 3D-lite ground (rail_props.Ground) so track, train, car, barriers and people sit in the same perspective.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
import plane_props as pp                                            # noqa: E402
import rail_props as rp                                             # noqa: E402
import street_props as st                                           # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from actions import STAND, ease, blink, walk, flail                 # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 2.2
DUR = WORDS[-1]["e"] + TAIL
INK = rig.INK


def norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def at(phrase, end=False, after=0.0):
    ph = [norm(x) for x in phrase.split()]
    for i in range(len(WORDS) - len(ph) + 1):
        if WORDS[i]["s"] >= after - 0.01 and all(norm(WORDS[i + k]["w"]) == ph[k] for k in range(len(ph))):
            return WORDS[i + len(ph) - 1]["e"] if end else WORDS[i]["s"]
    raise KeyError(phrase)


# ------------------------------------------------------------------ the story's clock (all from the voice)
T = dict(
    died=0.0, cross=at("level crossing"), barrier=at("The barrier"), lights=at("lights are"), coming=at("freight train is"),
    fifty=at("A freight train at"), mile=at("a mile or"), stop=at("to stop"), thats=at("Thats about"), horn=at("The horn"),
    still=at("It still"), swerve=at("And it cant"), locked=at("Its locked"), forget=at("So forget"), getout=at("Get everyone"),
    even=at("Even if"), run=at("Run away"), angle=at("at an angle"), toward=at("toward where"), debris=at("Debris from"),
    flies=at("flies the way"), then=at("Then find"), phone=at("It has a"), number2=at("a crossing number"), call=at("Call it"),
    alert=at("can alert"), thunders=at("The train thunders"), watching=at("Youre watching"), cars=at("Cars are"),
    you=at("You arent"), end=WORDS[-1]["e"],
)


# ------------------------------------------------------------------ helpers (as in the cruise baseline)
def lerp(a, b, u):
    return a + (b - a) * u


def seg(t, a, b, kind="io"):
    return ease((t - a) / max(1e-6, b - a), kind)


class Cam:
    def __init__(self, cx, cy, vw):
        self.cx, self.cy, self.vw = cx, cy, vw
        self.vh = vw * OH / OW
        self.x0, self.y0 = cx - vw / 2, cy - self.vh / 2
        self.k = OW * SS / vw

    def T(self, w):
        return ((w[0] - self.x0) * self.k, (w[1] - self.y0) * self.k)

    def S(self, w):
        return ((w[0] - self.x0) * OW / self.vw, (w[1] - self.y0) * OW / self.vw)


RW, RH = 1536, 2688


def clamp_cam(c):
    vw = min(c.vw, RW); vh = vw * OH / OW
    if vh > RH:
        vw = RH * OW / OH; vh = RH
    return Cam(max(vw / 2, min(RW - vw / 2, c.cx)), max(vh / 2, min(RH - vh / 2, c.cy)), vw)


def cam_keys(t, keys):
    if t <= keys[0][0]:
        return Cam(*keys[0][1:4])
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = seg(t, a[0], b[0], b[4])
            return Cam(lerp(a[1], b[1], u), lerp(a[2], b[2], u), lerp(a[3], b[3], u))
    return Cam(*keys[-1][1:4])


_PL = {}


def plate(name):
    if name not in _PL:
        _PL[name] = Image.open(PLATES / f"{name}.png").convert("RGB").resize((RW, RH), Image.LANCZOS)
    return _PL[name]


def bg(name, cam, blur=0.0, shake=(0, 0)):
    c = clamp_cam(Cam(cam.cx + shake[0], cam.cy + shake[1], cam.vw))
    im = plate(name).resize((OW, OH), Image.BILINEAR, box=(c.x0, c.y0, c.x0 + c.vw, c.y0 + c.vh))
    return (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).convert("RGBA")


def clampc(cam):
    """the camera the plate will really use (so props drawn with it line up when the plate edge clamps it)."""
    return clamp_cam(cam)


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay, "RGBA")


DUSK = (0.92, 0.84, 0.92)            # puppets at dusk: warm-violet, to sit in the plates
WARM = (1.0, 0.92, 0.82)
COOL = (0.86, 0.9, 1.0)


def flatten(frame, lay, tint=DUSK, shadow=0.28, sdir=(10, 14), rim=None):
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), (24, 10, 30, 0))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(9)))
        frame.alpha_composite(sh, (sdir[0], sdir[1]))
    small = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                 b.point(lambda v: int(v * tint[2])), a))
    frame.alpha_composite(small)
    if rim:                                                             # red crossing light bleeding onto the edges
        edge = ImageChops.subtract(a, a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, v * 2)))
        rl = Image.new("RGBA", (OW, OH), rim[0] + (0,))
        rl.putalpha(edge.point(lambda v: int(v * rim[1])))
        frame.alpha_composite(rl)
    return frame


def puppet(lay, cam, p, s, t):
    q = dict(p)
    q["lean"] = q.get("lean", 0.0) * 1.18
    q["head"] = q.get("head", 0.0) + 3.0 * math.sin(t * 1.9 + q.get("x", 0) * 0.013) + 1.5 * math.sin(t * 3.7 + 1.3)
    return rig.draw(lay, q, cam.T, s, cam.k, t)


def live(q):
    q = dict(q); q["lean"] = q.get("lean", 0.0) * 1.18
    return q


def base(p=None, **kw):
    q = dict(STAND); q.update(p or {}); q.update(kw)
    return q


def shake_xy(t, amp, f=40):
    return (amp * math.sin(t * f) + amp * 0.5 * math.sin(t * f * 1.7 + 1), amp * math.cos(t * f * 1.3))


def overlay(fr, col, a):
    if a > 0:
        fr.alpha_composite(Image.new("RGBA", fr.size, col + (int(255 * min(1, a)),)))
    return fr


def vignette(fr, amount, col=(14, 6, 24)):
    if amount <= 0:
        return fr
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.15, -OH * 0.08, OW * 1.15, OH * 1.08), fill=255)
    dark = Image.new("RGBA", fr.size, col + (255,))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(150))).point(lambda x: int(x * amount)))
    fr.alpha_composite(dark)
    return fr


def red_pulse(fr, t, amount, period=1.0):
    """the crossing lamps washing the whole picture red, alternately."""
    ph = 0.5 + 0.5 * math.sin(t * 2 * math.pi / period)
    fr.alpha_composite(Image.new("RGBA", fr.size, (230, 24, 30, int(46 * amount * ph))))
    return fr


def soft_glow(fr, c, r, col, a):
    if a <= 0:
        return
    im = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col + (int(a),))
    fr.alpha_composite(im.filter(ImageFilter.GaussianBlur(r * 0.5)))


def comic(fr, text, c, size=84, rot=-8, col=(255, 236, 120), a=1.0):
    if a <= 0:
        return
    f = font(size)
    w = int(f.getlength(text)) + 60
    im = Image.new("RGBA", (w, size + 60), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w // 2, (size + 60) // 2), text, font=f, fill=col + (int(255 * a),), stroke_width=8,
                            stroke_fill=INK + (int(255 * a),), anchor="mm")
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    fr.alpha_composite(im, (int(c[0] - im.width / 2), int(c[1] - im.height / 2)))


def flash_lamps(fr, cam, t, lamps, strength=1.0):
    """alternating red lamps on the plate: [(world xy, radius)], odd/even swap every half second."""
    for i, (xy, r) in enumerate(lamps):
        on = (int(t * 2) + i) % 2 == 0
        c = cam.S(xy); rr = r * OW / cam.vw
        if on:
            soft_glow(fr, c, rr * 3.2, (255, 50, 40), 150 * strength)
            soft_glow(fr, c, rr * 1.2, (255, 190, 170), 230 * strength)
        else:
            soft_glow(fr, c, rr * 1.15, (40, 6, 14), 190 * strength)


def tag(fr, text, y=150):
    f = font(40); w = f.getlength(text) + 56
    panel_text(fr, (OW / 2 - w / 2, y, OW / 2 + w / 2, y + 74), [(text, 40, (255, 255, 255))], bg=(30, 20, 50), border=(255, 255, 255), bw=4)


# ------------------------------------------------------------------ the cast
HERO = dict(pack=False, hair_scale=1.1)                              # a driver: no backpack; otherwise unchanged
ADULT_TOPS = [(220, 90, 120), (70, 150, 200), (240, 190, 70), (110, 190, 120), (170, 110, 200), (250, 140, 60), (60, 200, 190)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (140, 92, 60), (250, 224, 200), (205, 150, 105)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150), (170, 80, 40)]


def adult_style(i, top=None):
    top = top or ADULT_TOPS[i % 7]; sk = ADULT_SKIN[(i * 5 + 1) % 6]; hr = ADULT_HAIR[(i * 3 + 2) % 6]
    st_ = dict(pack=False, compass=False, stripes=False, hair_scale=0.8 + 0.25 * h01(i, 14), ponytail=(i % 3 == 2), hair_hl=False,
               colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=sk,
                           skin_dk=shade(sk, 0.86), hair=hr, boot=(240, 240, 240), boot_dk=(200, 200, 205)))
    if i % 4 == 1:
        st_["beard"] = shade(hr, 1.1)
    return st_


PASSENGER = adult_style(4, (240, 190, 70))
GROUND = adult_style(1, (60, 150, 90))                               # the groundskeeper
DISPATCH = dict(adult_style(3, (250, 140, 60)), pilot_cap=None)
BYSTANDER = adult_style(6)
DISPATCH.pop("pilot_cap", None)
CAR_RED = (226, 70, 56)

# ------------------------------------------------------------------ the crossing's 3D-lite ground
G = rp.Ground(vpx=770, hz=1340, b0=7.0, ang=60)
CAR_AB = (-0.15, 7.4)                                              # where the stalled car sits (on the track)
LAMPS_X = [((415, 1190), 20), ((1129, 1144), 20)]                  # the two painted signals on P_crossing


def hero_run(t, x, ground_y, s, facing, speed_phase=0.0, **kw):
    ff, fb, bob, swg, spd = walk(t * 1.6 + speed_phase, stride=150, period=0.6, lift=60)
    q = base(x=x, y=ground_y - rig.HIP_H * s + bob * s, facing=facing, ff=ff, fb=fb, hf=(60 + 90 * swg, -60 - 40 * swg),
             hb=(-60 - 90 * swg, -50 + 40 * swg), lean=16, look=(1, -0.1), open_f=True, open_b=True, blink=blink(t, 0.4))
    q.update(kw)
    return q


def draw_in_window(lay, cam, ws, items, t):
    """items: callables drawing onto a temp layer; the result is clipped to the windscreen polygon `ws` (world px)."""
    tmp, _ = layer()
    for fn in items:
        fn(tmp)
    mask = Image.new("L", tmp.size, 0)
    ImageDraw.Draw(mask).polygon([cam.T(p) for p in ws], fill=255)
    r, g, b, a = tmp.split()
    tmp.putalpha(ImageChops.multiply(a, mask))
    lay.alpha_composite(tmp)


def crossing_scene(fr, cam, t, *, car=True, train_uf=None, arm=(0, 0), lamp_on=True, steam=1.0, hero_in=None, door=(0, 0), extra=None,
                   car_ab=None, lights=True, tint=DUSK, wagons=7):
    """P_crossing + the track + barriers + car (+ train) in one perspective. Returns the layer for people drawn afterwards."""
    lay, d = layer()
    k = cam.k
    TT = cam.T
    rp.track3d(d, G, TT, k)
    ca = car_ab or CAR_AB
    # far barrier (behind the car) then the train/car, then the near barrier (in front)
    rp.barrier3d(d, G, TT, k, -3.7, 10.5, 0.4, arm[0], lamp_on=int(t * 2) % 2 if lights else 0)
    if train_uf is not None:
        rp.train3d(d, G, TT, k, train_uf, wagons=wagons, t=t)
    ws = None
    if car:
        ws = rp.car_front3d(d, G, TT, k, ca[0], ca[1], col=CAR_RED, t=t, lights=False, steam=steam, door_l=door[0], door_r=door[1])
    rp.barrier3d(d, G, TT, k, 3.3, 3.9, -0.3, arm[1], lamp_on=int(t * 2 + 1) % 2 if lights else 0)
    return lay, d, ws


# ================================================================== shots
def shot_open(t):
    """Frame 0 = the whole problem: his car dead on the crossing, steam from the bonnet, barriers coming down, red lamps
    flashing, a train's headlight far off on the track. Slow push-in; the top strip stays empty sky."""
    t1 = T["barrier"]
    cam = cam_keys(t, [(0, 800, 1760, 1536, "lin"), (t1, 800, 1640, 1280, "lin")])
    cam = clampc(cam)
    fr = bg("P_crossing", cam)
    flash_lamps(fr, cam, t, LAMPS_X, 1.0)
    ang = lerp(30, 88, seg(t, 0.2, 3.7, "io"))
    uf = 44 - 2.0 * t
    lay, d, ws = crossing_scene(fr, cam, t, train_uf=uf, arm=(ang, min(88, ang + 6)), steam=1.0)
    k = cam.k
    hero = base(x=0, y=0, facing=1, style=HERO, face="worried", look=(0.6, 0.4), lean=8, blink=blink(t, 0.7))
    pas = base(x=0, y=0, facing=-1, style=PASSENGER, face="scared", look=(0.5, 0.2), lean=4, blink=blink(t, 0.2))
    b = CAR_AB[1] - 2.0 + 2.4
    sc = 0.00273 * G.mpp(b) * 1.05
    hx = G.P(CAR_AB[0] - 0.34, b, 0.62); px = G.P(CAR_AB[0] + 0.40, b, 0.62)
    hero.update(x=hx[0], y=hx[1], hf=(90, -30 + 14 * math.sin(t * 9)), hb=(-40, -20))
    pas.update(x=px[0], y=px[1], hf=(70, -150), hb=(-40, 0))
    draw_in_window(lay, cam, ws, [lambda L: puppet(L, cam, pas, sc, t), lambda L: puppet(L, cam, hero, sc, t)], t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.0)
    soft_glow(fl, cam.S(G.Q(uf, 0, 1.9)), 26 * OW / cam.vw * 0.4 + 10, (255, 240, 190), 255)        # the headlight
    soft_glow(fl, cam.S(G.Q(uf, 0, 1.9)), 90, (255, 230, 170), 110)
    red_pulse(fl, t, 0.8)
    vignette(fl, 0.4)
    return fl, dict(sfx=[(0.1, "xbell"), (2.6, "farhorn")])


def interior_bg(fr, t, cam_dx=0.0):
    """Inside the car: the flashing crossing seen through the windscreen (blurred plate), a dead dashboard."""
    cam = Cam(560, 1300, 1000)
    w = bg("P_crossing_b", cam, blur=12)
    fr.alpha_composite(w)
    ov = Image.new("RGBA", fr.size, (14, 10, 26, 110)); fr.alpha_composite(ov)
    flash_lamps(fr, cam, t, [((365, 904), 70), ((526, 1115), 60)], 1.2)


def shot_key(t):
    """Interior close-up: he twists the key (click, click), nothing. Dead dash, steam on the glass, wide eyes."""
    t0, t1 = T["barrier"], T["lights"]
    fr = Image.new("RGBA", (OW, OH), (20, 14, 30, 255))
    interior_bg(fr, t)
    lay, d = layer()
    cam = Cam(540, 960, 1080)                                                     # screen px == world px here
    k = cam.k
    # A-pillar, dash, wheel, key
    pp._poly(d, cam.T, [(1000, 0), (1080, 0), (1080, 1150), (940, 1150)], (20, 20, 26), k, outline=False)
    pp._poly(d, cam.T, [(0, 1250), (1080, 1160), (1080, 1920), (0, 1920)], (36, 34, 44), k, ow=6)
    pp._poly(d, cam.T, [(0, 0), (1080, 0), (1080, 90), (0, 120)], (24, 22, 30), k, outline=False)
    for j in range(3):                                                           # dead dials (one red battery light blinking)
        c = cam.T((250 + j * 190, 1330 + 14 * j)); r = 78 * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(18, 18, 24), outline=(90, 90, 100), width=max(1, int(6 * k)))
    blink_on = int(t * 3) % 2
    c = cam.T((780, 1410)); r = 24 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 40, 40) if blink_on else (80, 10, 10), outline=INK, width=max(1, int(4 * k)))
    tries = [(t0 + 0.25, t0 + 0.65), (t0 + 0.95, t0 + 1.35)]
    turn = 0.0
    for a_, b_ in tries:
        if a_ <= t <= b_:
            turn = math.sin(math.pi * (t - a_) / (b_ - a_))
    kx, ky = 700, 1120                                                            # the ignition key on the column
    pp._poly(d, cam.T, [(kx - 28, ky - 22), (kx + 28, ky - 22), (kx + 28, ky + 22), (kx - 28, ky + 22)], (60, 60, 70), k, ow=4)
    a_ = math.radians(-70 * turn)
    pp._poly(d, cam.T, [(kx + 70 * math.cos(a_) - 12 * math.sin(a_), ky + 70 * math.sin(a_) + 12 * math.cos(a_)),
                        (kx + 70 * math.cos(a_) + 12 * math.sin(a_), ky + 70 * math.sin(a_) - 12 * math.cos(a_)),
                        (kx, ky - 10), (kx, ky + 10)], (214, 188, 90), k, ow=4)
    # the wheel: a big ring in front of him
    wc = cam.T((520, 1130)); rx, ry = 120 * k, 270 * k
    d.ellipse((wc[0] - rx, wc[1] - ry, wc[0] + rx, wc[1] + ry), outline=(28, 28, 34), width=int(34 * k))
    panic = seg(t, t0 + 1.4, t1)
    hero = base(x=300, y=1720, facing=1, style=HERO, rot=0, lean=lerp(10, 26, turn) - 8 * panic, hf=(kx - 300 - 40, ky - 1720 + 160 * 0 + 30) if False else (330, -360 + 60 * turn),
                hb=(240, -300), ff=(140, 200), fb=(60, 190), face="shock" if t > t0 + 1.0 else "scared", look=(0.9, 0.5),
                open_f=True, blink=0.0 if t > t0 + 0.9 else blink(t, 0.5), head=-4 * turn)
    puppet(lay, cam, hero, 1.35, t)
    d = ImageDraw.Draw(lay, "RGBA")
    flatten(fr, lay, tint=(0.95, 0.9, 1.0), shadow=0.0, rim=((255, 40, 40), 0.9 * (0.5 + 0.5 * math.sin(t * 6.28))))
    for a_, b_ in tries:
        if a_ + 0.12 <= t <= b_ + 0.45:
            comic(fr, "click...", (700, 650 + 40 * (a_ - t0)), 80, -8, (255, 236, 150), a=min(1, (b_ + 0.45 - t) * 3))
    red_pulse(fr, t, 1.2)
    vignette(fr, 0.55)
    return fr, dict(sfx=[(t0 + 0.4, "click"), (t0 + 1.1, "click"), (t0 + 0.1, "xbell")])


def shot_lights(t):
    """Close on the crossing's lamps: flashing red, the bell shaking, the barrier arm settling down across the road."""
    t0, t1 = T["lights"], T["coming"]
    cam = cam_keys(t, [(t0, 600, 1300, 900, "lin"), (t1, 640, 1260, 780, "lin")])
    cam = clampc(cam)
    fr = bg("P_crossing_b", cam)
    flash_lamps(fr, cam, t, [((365, 904), 55), ((526, 1115), 45), ((405, 1010), 12)], 1.1)
    lay, d = layer()
    k = cam.k
    # a barrier arm swinging down from the painted base, in front of the road
    ang = lerp(40, 0, seg(t, t0 - 0.4, t0 + 0.7, "out")) + 3 * math.sin(t * 7) * max(0, 1 - (t - t0))
    px, py = 520, 1500
    n = 9; L = 900
    for j in range(n):
        s0, s1 = L * j / n, L * (j + 1) / n
        p0 = (px + s0 * math.cos(math.radians(ang)), py - s0 * math.sin(math.radians(ang)))
        p1 = (px + s1 * math.cos(math.radians(ang)), py - s1 * math.sin(math.radians(ang)))
        nx, ny = -math.sin(math.radians(ang)), -math.cos(math.radians(ang))
        pp._poly(d, cam.T, [(p0[0] - nx * 30, p0[1] - ny * 30), (p1[0] - nx * 30, p1[1] - ny * 30), (p1[0] + nx * 30, p1[1] + ny * 30), (p0[0] + nx * 30, p0[1] + ny * 30)],
                 (214, 44, 44) if j % 2 == 0 else (246, 246, 242), k, ow=3)
    flatten(fr, lay, tint=DUSK, shadow=0.0)
    # sound ripples from the lamps (the bell)
    for i in range(3):
        u = ((t * 2.2 + i / 3) % 1)
        c = cam.S((365, 904)); r = (30 + 160 * u) * OW / cam.vw
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(255, 240, 200, int(160 * (1 - u))), width=5)
        fr.alpha_composite(ov)
    red_pulse(fr, t, 0.8)
    vignette(fr, 0.4)
    return fr, dict(sfx=[(t0 + 0.6, "clunk")])


def loco_front(d, T_, k, x, y_base, half, t, lamp=1.0):
    """The locomotive head-on, nose centred at x, wheel line at y_base, half = half-width in world px."""
    w = half
    P = lambda dx, dy: T_((x + dx * w, y_base - dy * w))                            # noqa: E731
    yel, blu = (246, 190, 40), (38, 70, 130)
    d.polygon([P(-1, 0.1), P(1, 0.1), P(1, 1.9), P(-1, 1.9)], fill=blu)
    d.polygon([P(-0.92, 1.9), P(0.92, 1.9), P(0.92, 2.9), P(-0.92, 2.9)], fill=yel, outline=INK)
    d.polygon([P(-0.8, 2.1), P(0.8, 2.1), P(0.75, 2.75), P(-0.75, 2.75)], fill=(150, 200, 230), outline=INK)
    d.line([P(0, 2.1), P(0, 2.75)], fill=INK, width=max(1, int(6 * w * k * 0.02)))
    d.polygon([P(-1, 0.1), P(1, 0.1), P(1, 1.9), P(-1, 1.9)], outline=INK, fill=yel)
    for sx in (-1, 1):                                                                # red-white warning stripes
        d.polygon([P(sx * 0.1, 0.1), P(sx * 1.0, 0.1), P(sx * 1.0, 0.8), P(sx * 0.1, 0.8)], fill=(210, 40, 40))
    d.polygon([P(-1, 0.1), P(1, 0.1), P(1, 0.18), P(-1, 0.18)], fill=(30, 30, 34))
    d.polygon([P(-0.75, 1.0), P(0.75, 1.0), P(0.75, 1.55), P(-0.75, 1.55)], fill=(60, 60, 70), outline=INK)
    for sx in (-0.85, 0.85):
        c = P(sx, 1.1); r = w * 0.12 * k
        on = int(t * 4) % 2
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 250, 200) if on else (255, 120, 90), outline=INK)
    c = P(0, 1.3); r = w * 0.2 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 252, 220), outline=INK)


def shot_head(t):
    """Rail-level, head-on: the headlight grows out of the sunset and the engine fills the track."""
    t0, t1 = T["coming"], T["fifty"]
    cam = cam_keys(t, [(t0, 768, 1700, 1536, "lin"), (t1, 768, 1760, 1320, "lin")])
    cam = clampc(cam)
    fr = bg("P_rails", cam)
    u = seg(t, t0 - 0.1, t1 + 0.1, "in")
    yb = lerp(1068, 1780, u)
    half = 0.937 * (yb - 1060) * 0.55 + 3
    lay, d = layer()
    sh = shake_xy(t, 5 * u)
    loco_front(d, cam.T, cam.k, 787 + sh[0], yb, half, t)
    fl = flatten(fr, lay, tint=(1, 0.96, 0.9), shadow=0.0)
    hc = cam.S((787, yb - half * 1.3))
    soft_glow(fl, hc, 20 + 330 * u, (255, 244, 200), 120 + 100 * u)
    soft_glow(fl, hc, 8 + 70 * u, (255, 255, 240), 255)
    vignette(fl, 0.4)
    return fl, dict(sfx=[(t0, "trainhorn_far")])


_FP = [(-200, 1690), (0, 1632), (500, 1497), (1000, 1362), (1300, 1257), (1500, 1215)]


def FIELD_Y(x):
    """the track's centre line on P_field (measured on the plate)."""
    for (xa, ya), (xb, yb) in zip(_FP, _FP[1:]):
        if x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return _FP[-1][1]


def field_ang(x):
    return math.degrees(math.atan((FIELD_Y(x - 380) - FIELD_Y(x + 380)) / 760.0))


def tilted(lay_src, cam, pivot):
    """rotate a layer drawn horizontally about the world point `pivot` so it lies along the field track."""
    c = cam.T(pivot)
    return lay_src.rotate(field_ang(pivot[0]), center=c, resample=Image.BILINEAR)


def shot_fifty(t):
    """Side view along the field: the engine rolls past with '55 mph' on its flank, wagons behind. Lateral tracking."""
    t0, t1 = T["fifty"], T["mile"]
    u = seg(t, t0 - 0.2, t1 + 0.3, "lin")
    lx = lerp(150, 780, u)                                                        # the engine travels right, up the line
    cam = Cam(lx + 80, 1430 - 0.257 * 0, 1000)
    cam = clampc(Cam(lerp(420, 900, u), 1330, 1100))
    fr = bg("P_field", cam, blur=0.0)
    lay, d = layer()
    k = cam.k
    sc = lerp(0.8, 0.5, u)
    ly = FIELD_Y(lx)
    # wagons trailing to the left (behind the engine, which faces right)
    for i in range(1, 5):
        rp.wagon_side(d, cam.T, k, lx - (i * 1000 * sc) - 140 * sc, ly - 6, s=sc, col=((150, 70, 52), (52, 84, 130), (180, 150, 70), (70, 110, 80))[i - 1], facing=1)
    rp.loco_side(d, cam.T, k, lx, ly - 6, s=sc, facing=1, tag="55 mph", t=t)
    lay = tilted(lay, cam, (lx, ly))
    fl = flatten(fr, lay, tint=(1, 0.96, 0.92), shadow=0.0)
    # speed streaks over the grass in front
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    for i in range(10):
        y = OH * (0.62 + 0.36 * h01(i, 9)); x = (OW * h01(i, 8) + t * 1500 * (0.6 + h01(i, 7))) % (OW + 400) - 200
        dd.line((x, y, x - 200, y + 6), fill=(255, 255, 255, 60), width=4)
    fl.alpha_composite(ov)
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.1, "trainpass_small")])


def shot_mile(t):
    """The mile, drawn on the ballast ahead of the engine: a bright line unrolls to the horizon, ticks every tenth."""
    t0, t1 = T["mile"], T["thats"]
    u = seg(t, t0, t1 - 0.5, "io")
    cam = clampc(Cam(lerp(900, 800, u), 1330, lerp(1100, 1250, u)))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    sc = 0.5
    lx = 780; ly = FIELD_Y(lx)
    for i in range(1, 5):
        rp.wagon_side(d, cam.T, k, lx - (i * 1000 * sc) - 140 * sc, ly - 6, s=sc, col=((150, 70, 52), (52, 84, 130), (180, 150, 70), (70, 110, 80))[i - 1], facing=1)
    rp.loco_side(d, cam.T, k, lx, ly - 6, s=sc, facing=1, t=t, tag="55")
    lay = tilted(lay, cam, (lx, ly))
    fl = flatten(fr, lay, tint=(1, 0.96, 0.92), shadow=0.0)
    lay2, d2 = layer()
    x_end = lerp(lx + 280 * sc, 1360, u)
    pts = [(x, FIELD_Y(x) + 26 * (1 - 0.6 * (x - 400) / 1000)) for x in [lx + 280 * sc + (x_end - lx - 280 * sc) * i / 30 for i in range(31)]]
    d2.line([cam.T(p) for p in pts], fill=(255, 226, 90, 255), width=max(2, int(12 * k)), joint="curve")
    for i in range(0, 11):
        x = lx + 280 * sc + (1360 - lx - 280 * sc) * i / 10
        if x <= x_end:
            p = (x, FIELD_Y(x) + 26 * (1 - 0.6 * (x - 400) / 1000)); h = 34 * (1 - 0.5 * (x - 400) / 1000)
            d2.line([cam.T((p[0], p[1] - h)), cam.T((p[0], p[1] + h))], fill=(255, 226, 90, 255), width=max(2, int(7 * k)))
    fl.alpha_composite(lay2.resize((OW, OH), Image.LANCZOS))
    if u > 0.6:
        p = cam.S((x_end, FIELD_Y(x_end) - 90))
        a = min(1, (u - 0.6) * 4)
        comic(fl, "1 MILE", (p[0] - 20, p[1]), 78, 6, (255, 240, 140), a)
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.1, "whoosh")])


def shot_fields(t):
    """18 tiny football pitches line up along the track, one by one, from the engine to the horizon. On the first, a
    groundskeeper and his dog look up at the monster coming."""
    t0, t1 = T["thats"], T["horn"]
    cam = clampc(cam_keys(t, [(t0, 760, 1330, 1250, "lin"), (t1, 700, 1380, 1500, "io")]))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    sc = 0.5
    lx = 780; ly = FIELD_Y(lx)
    n_show = min(18, int((t - t0 - 0.1) / (T["horn"] - T["thats"] - 0.9) * 18 + 1)) if t > t0 + 0.1 else 0
    pit = []
    for i in range(18):
        x = 420 + 920 * (i / 17)
        s_ = 1 - 0.55 * i / 17
        pit.append((x, FIELD_Y(x) + 118 * s_, s_))
    for i in range(17, -1, -1):
        if i < n_show:
            x, y, s_ = pit[i]
            u_ = min(1, (t - t0 - 0.1) * 3 - i * 0.18) if False else 1
            rp.pitch(d, cam.T, k, x, y, w=230 * s_, h=90 * s_)
    # the pitches sit on the ground: rotate the layer with the track slope but keep it light
    lay = lay
    # the groundskeeper + dog on pitch 1
    gx, gy = pit[0][0] - 30, pit[0][1] + 90
    look = seg(t, t0 + 0.9, t0 + 1.3)
    gk = base(x=gx, y=gy - rig.HIP_H * 0.62, facing=1, style=GROUND, face="surprised" if look > 0.5 else "neutral", look=(1, -0.3 * look), lean=-6 * look,
              hf=(lerp(46, 200, look), lerp(30, -150, look)), open_f=look > 0.5, blink=blink(t, 0.6), mouth="O" if look > 0.5 else None)
    puppet(lay, cam, gk, 0.62, t)
    rp.dog(d, cam.T, k, gx + 150, gy, s=0.8, facing=1, look_up=look, t=t)
    # the engine, far left, rolling in
    lx2 = lerp(120, 520, seg(t, t0, t1, "lin"))
    tl, td = layer()
    rp.loco_side(td, cam.T, k, lx2, FIELD_Y(lx2) - 6, s=0.5, facing=1, t=t)
    rp.wagon_side(td, cam.T, k, lx2 - 640, FIELD_Y(lx2) - 6, s=0.5, col=(150, 70, 52), facing=1)
    tl = tilted(tl, cam, (lx2, FIELD_Y(lx2)))
    fl = flatten(fr, lay, tint=(1, 0.96, 0.92), shadow=0.0)
    fl = flatten(fl, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    # numbers on the pitches
    for i in range(min(n_show, 18)):
        if (i + 1) % 3 == 0 or i == 17:
            x, y, s_ = pit[i]
            p = cam.S((x, y - 30 * s_))
            if 0 < p[0] < OW:
                ov = Image.new("RGBA", fl.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).text(p, str(i + 1), font=font(int(30 + 14 * s_)), fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=INK, anchor="mm")
                fl.alpha_composite(ov)
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.2 + 0.18 * i, "click") for i in range(0, 18, 3)])


def shot_horn(t):
    """The cab: the driver yanks the horn cord, the horn blares. Far ahead, the crossing flashes red."""
    t0, t1 = T["horn"], T["still"]
    cam = cam_keys(t, [(t0, 768, 1500, 1536, "lin"), (t1, 800, 1380, 1200, "lin")])
    cam = clampc(cam)
    fr = bg("P_cab", cam)
    lay, d = layer()
    k = cam.k
    pull = seg(t, t0 - 0.1, t0 + 0.25, "snap") * (1 - 0.7 * seg(t, t0 + 0.6, t0 + 1.0))
    drv = base(x=330, y=2230, facing=1, style=dict(HERO, colors=dict(hoodie=(240, 130, 40), hoodie_dk=(200, 100, 30), hair=(30, 22, 18)), hair_scale=0.9) if False else adult_style(3, (240, 130, 40)),
                face="shock" if pull > 0.3 else "determined", mouth="scream" if pull > 0.3 else None, look=(1, -0.3), lean=-4 + 8 * pull,
                hf=(170 + 30 * pull, -250 + 60 * pull), hb=(150, -150), ff=(130, 170), fb=(40, 190), open_f=True, blink=0)
    puppet(lay, cam, drv, 1.25, t)
    d = ImageDraw.Draw(lay, "RGBA")
    hp = rig.world_point(live(drv), 1.25, drv["hf"])
    top = (hp[0] + 10, 330)
    d.line([cam.T(top), cam.T((hp[0] + 6, hp[1] - 40))], fill=(210, 190, 90, 255), width=max(2, int(9 * k)))              # the horn cord
    c = cam.T((hp[0] + 6, hp[1] - 30)); r = 20 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(240, 120, 40), outline=INK, width=max(1, int(4 * k)))
    fl = flatten(fr, lay, tint=(1.0, 0.92, 0.8), shadow=0.2)
    flash_lamps(fl, cam, t, [(((741), 940), 30)], 0.8)
    if t > t0 + 0.1:                                                                       # HONK rings from the roof
        for i in range(3):
            u = ((t - t0 - 0.1) * 1.6 + i / 3) % 1
            c = cam.S((900, 460)); r = (60 + 420 * u) * OW / cam.vw
            ov = Image.new("RGBA", fl.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(255, 240, 180, int(150 * (1 - u))), width=8)
            fl.alpha_composite(ov)
        comic(fl, "HOOOONK!", (OW / 2, 330), 100, -4, (255, 200, 80), a=min(1, (t - t0 - 0.1) * 5))
    soft_glow(fl, cam.S((741, 940)), 60, (255, 90, 80), 90)
    vignette(fl, 0.5)
    return fl, dict(sfx=[(t0 + 0.05, "trainhorn")], )


def car_flat_front(d, T_, k, x, y, w, col=CAR_RED):
    """a tiny head-on car for far views: (x, y) = ground under the middle, w = width."""
    P = lambda dx, dy: T_((x + dx * w, y - dy * w))                                  # noqa: E731
    d.polygon([P(-0.5, 0.0), P(0.5, 0.0), P(0.5, 0.45), P(-0.5, 0.45)], fill=col, outline=INK)
    d.polygon([P(-0.4, 0.45), P(0.4, 0.45), P(0.34, 0.78), P(-0.34, 0.78)], fill=(150, 200, 230), outline=INK)
    for sx in (-0.4, 0.4):
        d.ellipse((P(sx - 0.1, 0.12)[0], P(sx - 0.1, 0.12)[1], P(sx + 0.1, -0.03)[0], P(sx + 0.1, -0.03)[1]), fill=(24, 24, 28))


def shot_still(t):
    """Windscreen push-in: the flashing crossing and a small red car rush at us; wheels throw sparks, the lever shakes."""
    t0, t1 = T["still"], T["swerve"]
    u = seg(t, t0, t1, "in")
    cam = clampc(Cam(800, lerp(1180, 960, u), lerp(1200, 520, u)))
    sh = shake_xy(t, 6 * (1 - u * 0.3))
    cam = clampc(Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw))
    fr = bg("P_cab", cam)
    lay, d = layer()
    k = cam.k
    # the crossing + the car, growing in the windscreen (centred on the painted X)
    gs = lerp(0.35, 1.8, u)
    car_flat_front(d, cam.T, k, 741, 985 + 20 * gs, 70 * gs)
    fl = flatten(fr, lay, tint=(1, 0.95, 0.9), shadow=0.0)
    flash_lamps(fl, cam, t, [((741, 940), 26)], 1.0)
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    for i in range(26):                                                                   # sparks from the wheels, flying up past the windows
        ph = (t * 2.2 + h01(i, 3)) % 1
        x = OW * (0.08 + 0.84 * h01(i, 4)); y = OH * (0.95 - 0.7 * ph)
        r = 5 + 9 * h01(i, 6)
        dd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 190 + int(60 * h01(i, 7)), 60, int(255 * (1 - ph))))
    fl.alpha_composite(ov)
    if t > t0 + 0.1:
        comic(fl, "SKREEEE", (OW / 2 + 10 * math.sin(t * 30), 420), 96, -3, (255, 220, 120), a=min(1, (t - t0) * 4))
    vignette(fl, 0.5 + 0.2 * u)
    return fl, dict(sfx=[(t0 + 0.05, "squeal")])


TD_X = 768


def shot_swerve(t):
    """Top-down: the engine on its rails, the car on the crossing. An arrow tries to veer off the rails and bounces back."""
    t0, t1 = T["swerve"], T["locked"]
    cam = clampc(cam_keys(t, [(t0, 768, 1100, 1536, "lin"), (T["forget"], 768, 1500, 1250, "lin")]))
    fr = bg("P_topdown", cam)
    lay, d = layer()
    k = cam.k
    cy = 1315
    # the car on the crossing (seen from above)
    pp._poly(d, cam.T, [(TD_X - 70, cy - 120), (TD_X + 70, cy - 120), (TD_X + 70, cy + 120), (TD_X - 70, cy + 120)], CAR_RED, k, ow=6)
    pp._poly(d, cam.T, [(TD_X - 54, cy - 70), (TD_X + 54, cy - 70), (TD_X + 54, cy + 10), (TD_X - 54, cy + 10)], (150, 200, 230), k, ow=4)
    pp._poly(d, cam.T, [(TD_X - 60, cy + 40), (TD_X + 60, cy + 40), (TD_X + 60, cy + 100), (TD_X - 60, cy + 100)], shade(CAR_RED, 0.85), k, ow=3)
    # the train from the top of the frame, heading down
    nose = lerp(cam.y0 - 900, 520, seg(t, t0 - 0.5, T["forget"], "out")) + 0
    nose = lerp(cam.y0 - 600, cam.y0 + 360, seg(t, t0 - 0.2, T["forget"], "out"))
    yel, blu = (246, 190, 40), (38, 70, 130)
    for i in range(6, 0, -1):
        y0 = nose - 440 - i * 360
        col = ((150, 70, 52), (52, 84, 130), (180, 150, 70), (70, 110, 80), (120, 70, 70), (90, 90, 100))[i - 1]
        pp._poly(d, cam.T, [(TD_X - 66, y0), (TD_X + 66, y0), (TD_X + 66, y0 + 340), (TD_X - 66, y0 + 340)], col, k, ow=5)
    pp._poly(d, cam.T, [(TD_X - 70, nose - 440), (TD_X + 70, nose - 440), (TD_X + 70, nose), (TD_X - 70, nose)], blu, k, ow=6)
    pp._poly(d, cam.T, [(TD_X - 70, nose - 150), (TD_X + 70, nose - 150), (TD_X + 70, nose), (TD_X - 70, nose)], yel, k, ow=6)
    pp._poly(d, cam.T, [(TD_X - 50, nose - 120), (TD_X + 50, nose - 120), (TD_X + 50, nose - 60), (TD_X - 50, nose - 60)], (150, 200, 230), k, ow=4)
    fl = flatten(fr, lay, tint=(1, 1, 1), shadow=0.35, sdir=(14, 18))
    # the arrow: leaves the nose, turns off the rails, hits an invisible wall, bounces back
    u = seg(t, t0 + 0.2, t1 - 0.1, "lin")
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    ax0, ay0 = TD_X, nose + 30
    out_u = min(1, u / 0.55); back = max(0, (u - 0.55) / 0.45)
    ex = ax0 - 150 * out_u * (1 - back) - 0 * back
    ey = ay0 + 260 * out_u - 20 * back
    pts = [cam.S((ax0 + (ex - ax0) * (i / 12) ** 1.6, ay0 + (ey - ay0) * i / 12)) for i in range(13)]
    dd.line(pts, fill=(255, 70, 70, 255), width=18, joint="curve")
    head = pts[-1]
    dd.ellipse((head[0] - 24, head[1] - 24, head[0] + 24, head[1] + 24), fill=(255, 70, 70, 255))
    if u > 0.5:                                                                           # the wall: sparkle + a red X
        a = min(1, (u - 0.5) * 5)
        dd.line((head[0] + 40, head[1] - 60, head[0] + 40, head[1] + 60), fill=(255, 255, 255, int(255 * a)), width=8)
        for i in range(5):
            q = (head[0] + 40, head[1] - 50 + 25 * i)
            dd.line((q[0], q[1], q[0] + 30 * math.cos(1 + i), q[1] + 30 * math.sin(1 + i)), fill=(255, 240, 120, int(255 * a)), width=6)
    fl.alpha_composite(ov)
    if u > 0.55:
        comic(fl, "NOPE", (head[0] - 130, head[1] - 70), 80, 8, (255, 120, 120), a=min(1, (u - 0.55) * 6))
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.2 + 0.55 * (t1 - t0 - 0.3), "clunk")])


def shot_forget(t):
    """'So forget the car': inside again, he stops fighting the key, glances out at the lamps, kicks the dash in disgust."""
    t0, t1 = T["forget"], T["getout"]
    fr = Image.new("RGBA", (OW, OH), (20, 14, 30, 255))
    interior_bg(fr, t)
    lay, d = layer()
    cam = Cam(540, 960, 1080)
    k = cam.k
    pp._poly(d, cam.T, [(1000, 0), (1080, 0), (1080, 1150), (940, 1150)], (20, 20, 26), k, outline=False)
    kick = seg(t, t0 + 0.25, t0 + 0.55, "out") * (1 - seg(t, t0 + 0.6, t0 + 0.95))
    pp._poly(d, cam.T, [(0, 1250 - 40 * kick), (1080, 1160 - 40 * kick), (1080, 1920), (0, 1920)], (36, 34, 44), k, ow=6)
    wc = cam.T((520, 1130)); rx, ry = 120 * k, 270 * k
    d.ellipse((wc[0] - rx, wc[1] - ry, wc[0] + rx, wc[1] + ry), outline=(28, 28, 34), width=int(34 * k))
    hero = base(x=300, y=1720, facing=1, style=HERO, lean=lerp(10, -6, seg(t, t0, t0 + 0.3)), hf=(330, -360), hb=(240, -300),
                ff=(140 + 220 * kick, 200 - 120 * kick), fb=(60, 190), face="annoyed" if kick < 0.2 else "angry",
                look=(1, 0.2), open_f=True, blink=blink(t, 0.5))
    puppet(lay, cam, hero, 1.35, t)
    flatten(fr, lay, tint=(0.95, 0.9, 1.0), shadow=0.0, rim=((255, 40, 40), 0.9 * (0.5 + 0.5 * math.sin(t * 6.28))))
    red_pulse(fr, t, 1.2)
    vignette(fr, 0.55)
    if kick > 0.4:
        comic(fr, "bonk", (860, 1050), 70, 10, (255, 236, 150), a=kick)
    return fr, dict(sfx=[(t0 + 0.38, "thud")])


def run_group(lay, d, cam, t, tt0, pts_fn, sc_fn, facing, extra_pass=True):
    pass


def shot_getout(t):
    """Everyone out, now: doors fly open, the hero is out first and hauls out his scared passenger; the dog bolts."""
    t0, t1 = T["getout"], T["even"]
    cam = clampc(cam_keys(t, [(t0, 760, 1720, 1100, "lin"), (t1, 700, 1760, 1000, "lin")]))
    sh = shake_xy(t, 5 * max(0, 1 - (t - t0) * 1.0))
    cam = clampc(Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw))
    fr = bg("P_crossing", cam)
    flash_lamps(fr, cam, t, LAMPS_X, 1.0)
    d1 = seg(t, t0 + 0.1, t0 + 0.45, "back"); d2 = seg(t, t0 + 0.55, t0 + 0.9, "back")
    lay, d, ws = crossing_scene(fr, cam, t, train_uf=lerp(56, 40, seg(t, t0, t1, "lin")), arm=(88, 88), door=(d1, d2), steam=0.8)
    k = cam.k
    b = CAR_AB[1]
    # hero: out of the left door, then runs left; the passenger follows; the dog darts the other way then after them
    out1 = seg(t, t0 + 0.35, t0 + 1.0, "out")
    hx = lerp(CAR_AB[0] - 1.1, CAR_AB[0] - 2.4, out1)
    hb_ = lerp(b - 0.9, b - 1.0, out1)
    gy = G.P(hx, hb_, 0)
    s = 0.00273 * G.mpp(hb_) * 1.06
    hero = hero_run(t, gy[0], gy[1], s, -1, face="shock", mouth="scream", look=(1, 0.0)) if t > t0 + 0.45 else \
        base(x=gy[0], y=gy[1] - rig.HIP_H * s, facing=-1, style=HERO, face="determined", lean=14, hf=(120, -80), hb=(-30, -20))
    if t > t0 + 0.45:
        hero["hf"] = (180, -70)
    puppet(lay, cam, hero, s, t)
    # the passenger on the right door, pulled out by the hero's hand
    p_out = seg(t, t0 + 0.8, t0 + 1.5, "out")
    pxa = lerp(CAR_AB[0] + 1.2, CAR_AB[0] - 0.4, p_out)
    pbb = lerp(b - 0.9, b - 1.7, p_out)
    pg = G.P(pxa, pbb, 0)
    ps = 0.00273 * G.mpp(pbb) * 1.0
    if t > t0 + 0.8:
        pas = hero_run(t, pg[0], pg[1], ps, -1, speed_phase=0.3, style=PASSENGER, face="scared", look=(1, 0), hf=(140, -90))
        puppet(lay, cam, pas, ps, t)
    dd = ImageDraw.Draw(lay, "RGBA")
    if t > t0 + 0.5:
        dg = G.P(lerp(CAR_AB[0] + 1.6, CAR_AB[0] + 3.4, seg(t, t0 + 0.5, t0 + 1.4)), b - 1.6, 0)
        rp.dog(dd, cam.T, k, dg[0], dg[1], s=0.0 + 0.00273 * G.mpp(b - 1.6) * 0.9 * 1.0 * 1.2, facing=1, look_up=0, t=t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.0, rim=((255, 50, 40), 0.5))
    red_pulse(fl, t, 0.8)
    vignette(fl, 0.4)
    return fl, dict(sfx=[(t0 + 0.12, "clunk"), (t0 + 0.57, "clunk"), (t0 + 0.1, "xbell")])


def shot_even(t):
    """'Even if no train is in sight': nothing coming, the lights off, the track empty, and he is already hurrying away
    with his passenger and dog. A bystander across the road shrugs."""
    t0, t1 = T["even"], T["run"]
    cam = clampc(cam_keys(t, [(t0, 800, 1640, 1150, "lin"), (t1, 700, 1700, 1000, "lin")]))
    fr = bg("P_crossing", cam)
    overlay(fr, (30, 20, 60), 0.06)
    lay, d, ws = crossing_scene(fr, cam, t, train_uf=None, arm=(2, 2), lights=False, steam=0.0)
    k = cam.k
    u = seg(t, t0, t1, "lin")
    # the family hurries left along the verge
    for i, (nm, stl) in enumerate((("h", HERO), ("p", PASSENGER))):
        aa = lerp(-1.2 - 0.6 * i, -3.2 - 0.6 * i, u); bb = lerp(6.0, 5.2, u)
        pg = G.P(aa, bb, 0); s = 0.00273 * G.mpp(bb) * 1.06
        q = hero_run(t, pg[0], pg[1], s, -1, speed_phase=0.25 * i, style=stl, face="worried" if i == 0 else "scared", look=(-1, 0.3))
        q["lean"] = 10
        puppet(lay, cam, q, s, t)
    dg = G.P(lerp(-2.0, -4.2, u), 5.6, 0)
    rp.dog(ImageDraw.Draw(lay, "RGBA"), cam.T, k, dg[0], dg[1], s=0.00273 * G.mpp(5.6) * 1.1 * 1.2, facing=-1, t=t)
    # the bystander shrugs
    bgp = G.P(4.6, 9.0, 0); bs = 0.00273 * G.mpp(9.0) * 1.06
    shr = 0.5 + 0.5 * math.sin(t * 3.2)
    by = base(x=bgp[0], y=bgp[1] - rig.HIP_H * bs, facing=-1, style=BYSTANDER, face="smug", look=(-1, 0), hf=(80, -140 - 40 * shr), hb=(-30, -130 - 40 * shr),
              open_f=True, open_b=True, lean=-3, blink=blink(t, 0.3))
    puppet(lay, cam, by, bs, t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.0)
    vignette(fl, 0.4)
    if t > t0 + 0.9:
        c = cam.S(G.P(4.4, 9.0, 2.6))
        comic(fl, "?", (c[0], c[1]), 70, 0, (255, 255, 255), a=min(1, (t - t0 - 0.9) * 3))
    return fl, {}


def arrow_glow(fl, pts, t, width=26, col=(120, 255, 150), a=230):
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    dd.line(pts, fill=col + (int(a * 0.4),), width=width + 22, joint="curve")
    glow = ov.filter(ImageFilter.GaussianBlur(10))
    ov2 = Image.new("RGBA", fl.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(ov2)
    d2.line(pts, fill=col + (a,), width=width, joint="curve")
    x0, y0 = pts[-2]; x1, y1 = pts[-1]
    ang = math.atan2(y1 - y0, x1 - x0)
    hl = 90
    d2.polygon([(x1 + hl * math.cos(ang), y1 + hl * math.sin(ang)),
                (x1 + hl * 0.45 * math.cos(ang + 2.4), y1 + hl * 0.45 * math.sin(ang + 2.4)),
                (x1 + hl * 0.45 * math.cos(ang - 2.4), y1 + hl * 0.45 * math.sin(ang - 2.4))], fill=col + (a,))
    fl.alpha_composite(glow); fl.alpha_composite(ov2)


def shot_run(t):
    """Wide field: they run diagonally away from the tracks, down-left toward where the train comes from. The glowing
    45-degree arrow is painted on the grass; the train's headlight appears at the left."""
    t0, t1 = T["run"], T["debris"]
    cam = clampc(cam_keys(t, [(t0, 700, 1500, 1500, "lin"), (t1, 520, 1700, 1250, "io")]))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    u = seg(t, t0 + 0.2, T["toward"] + 1.2, "lin")
    sx0, sy0 = 760, FIELD_Y(760) + 60
    ex, ey = 130, 2100
    # the angle: arrow from the track edge toward lower-left (the way the train comes from), and a 'along the rails' dotted line
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    pts = [cam.S((sx0 + (ex - sx0) * i / 20, sy0 + (ey - sy0) * i / 20)) for i in range(21)]
    a_prog = seg(t, T["angle"] - 0.2, T["angle"] + 0.9)
    pts = pts[:max(3, int(21 * a_prog))] if t > T["angle"] - 0.3 else []
    # heroes run along the same diagonal
    hx = lerp(sx0, ex, u); hy = lerp(sy0, ey, u)
    s1 = lerp(0.45, 1.0, u)
    hero = hero_run(t, hx, hy, s1, -1, face="scared", mouth="scream", look=(-1, 0.2))
    pas = hero_run(t, hx + 100 * s1, hy - 30 * s1, s1 * 0.97, -1, speed_phase=0.3, style=PASSENGER, face="scared", look=(-1, 0.2))
    puppet(lay, cam, pas, s1 * 0.97, t)
    puppet(lay, cam, hero, s1, t)
    rp.dog(d, cam.T, k, hx + 230 * s1, hy + 10 * s1, s=s1 * 0.72, facing=-1, t=t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.3)
    if len(pts) > 2:
        # a dashed guide along the rails (the wrong way) with a no sign, then the real arrow
        arrow_glow(fl, pts, t)
        ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
        c = cam.S((sx0 - 90, sy0 - 40))
        a0 = math.atan2(ey - sy0, ex - sx0)
        r = 150
        dd.arc((c[0] - r, c[1] - r, c[0] + r, c[1] + r), math.degrees(math.atan2(-0.257 * -1, -1)) + 180 - 12, math.degrees(a0) + 8, fill=(255, 255, 255, 230), width=7)
        fl.alpha_composite(ov)
        if t > T["angle"] + 0.4:
            comic(fl, "45°", (c[0] - 110, c[1] + 70), 84, 0, (255, 255, 255), a=min(1, (t - T["angle"] - 0.4) * 4))
    # the train's headlight appears at the left edge, on the track
    if t > T["toward"]:
        lp = cam.S((60, FIELD_Y(60) - 8))
        soft_glow(fl, lp, 120, (255, 240, 190), min(160, 160 * (t - T["toward"]) * 2))
        soft_glow(fl, lp, 26, (255, 255, 240), 255)
        comic(fl, "TRAIN", (lp[0] + 140, lp[1] - 40), 54, 0, (255, 255, 255), a=min(1, (t - T["toward"]) * 3))
    vignette(fl, 0.3)
    return fl, {}


def shot_debris(t):
    """The train would hit the car: a ghost-outline car on the rails, the engine slams through, the pieces fan out the
    way the train is going. The hero stands safe on the other side."""
    t0, t1 = T["debris"], T["then"]
    cam = clampc(cam_keys(t, [(t0, 700, 1520, 1350, "lin"), (t1, 840, 1480, 1100, "io")]))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    cx_, cy_ = 780, FIELD_Y(780) - 6
    hit = T["flies"] - 0.35
    # ghost car (what would be there) fades once hit
    gh = 1.0 if t < hit else max(0, 1 - (t - hit) * 4)
    cl, cd = layer()
    rp.car_side2(cd, cam.T, k, cx_, cy_, s=0.62, facing=1, ghost=0.9 * gh) if gh > 0 else None
    cl = tilted(cl, cam, (cx_, cy_))
    # the engine from the left
    lx = lerp(-200, 1400, seg(t, t0 + 0.2, hit + 0.7, "in")) if t < hit + 0.7 else lerp(1400, 1700, seg(t, hit + 0.7, t1))
    tl, td = layer()
    rp.loco_side(td, cam.T, k, lx, cy_ + 2, s=0.62, facing=1, t=t, tag=None)
    for i in range(1, 3):
        rp.wagon_side(td, cam.T, k, lx - 1000 * 0.62 * i + 150, cy_ + 2, s=0.62, col=((150, 70, 52), (52, 84, 130))[i - 1], facing=1)
    tl = tilted(tl, cam, (lx, cy_))
    # the hero + passenger, safe on the near-left, flinching
    fl_ = layer()[0]
    hero = base(x=300, y=1960 - rig.HIP_H * 0.85, facing=1, style=HERO, face="shock", look=(1, -0.3), lean=-6, hf=(160, -230), hb=(110, -240), open_f=True, open_b=True, blink=0)
    pas = base(x=150, y=2000 - rig.HIP_H * 0.85, facing=1, style=PASSENGER, face="scared", look=(1, -0.3), hf=(120, -200), hb=(60, -180), blink=0)
    puppet(fl_, cam, pas, 0.85, t)
    puppet(fl_, cam, hero, 0.85, t)
    fr2 = flatten(fr, cl, tint=(1, 1, 1), shadow=0.0)
    fr2 = flatten(fr2, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    fr2 = flatten(fr2, fl_, tint=DUSK, shadow=0.3)
    # debris fan: pieces fly along the rails (the way the train goes), arcs with trails, plus arrows
    if t > hit:
        dl, dd = layer()
        tt = t - hit
        for i in range(12):
            vx = 700 + 600 * h01(i, 11); vy = -(300 + 500 * h01(i, 12))
            x = cx_ + 60 + vx * tt; y = cy_ - 40 + vy * tt + 900 * tt * tt
            if y > cy_ + 40:
                y = cy_ + 40
            sz = 22 + 24 * h01(i, 13)
            col = (CAR_RED, (190, 192, 200), (60, 60, 66), (150, 200, 230))[i % 4]
            ang = tt * (6 + 8 * h01(i, 14))
            pts = [(x + sz * math.cos(ang + j * 1.9), y + sz * math.sin(ang + j * 1.9)) for j in range(4)]
            pp._poly(dd, cam.T, pts, col, k, ow=3)
            dd.line([cam.T((x - vx * 0.08, y - vy * 0.08)), cam.T((x, y))], fill=(255, 255, 255, 120), width=max(1, int(5 * k)))
        rp.hubcap(dd, cam.T, k, cx_ + 60 + 420 * tt, cy_ + 20 - 0 * tt, 36, ang=tt * 20)
        fr2.alpha_composite(dl.resize((OW, OH), Image.LANCZOS))
        if tt < 0.5:
            soft_glow(fr2, cam.S((cx_ + 40, cy_ - 60)), 180, (255, 240, 200), 255 * (1 - tt / 0.35))
        if tt > 0.1:
            c = cam.S((cx_ + 40, cy_ - 360))
            comic(fr2, "CRASH!", c, 96, -6, (255, 210, 90), a=min(1, tt * 4) * (1 if tt < 1.2 else max(0, 2 - tt)))
        # the direction of travel: a big arrow along the rails
        if tt > 0.7:
            a = seg(t, hit + 0.7, hit + 1.2)
            p0 = cam.S((cx_ + 100, cy_ - 220)); p1 = cam.S((cx_ + 100 + 520 * a, cy_ - 220 - 0.257 * 520 * a))
            arrow_glow(fr2, [p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], t, width=18, col=(255, 230, 110))
    vignette(fr2, 0.3)
    return fr2, dict(sfx=[(hit, "crunch_car"), (t0 + 0.2, "trainhorn_far")])


def shot_sign(t):
    """Rack focus onto the blue Emergency Notification sign: phone number and crossing number light up as they are named."""
    t0, t1 = T["then"], T["call"]
    cam = clampc(cam_keys(t, [(t0, 790, 1380, 1536, "lin"), (T["phone"] - 0.2, 790, 1360, 1000, "io"), (t1, 790, 1360, 900, "lin")]))
    blur = 7 * (1 - seg(t, t0, t0 + 0.7)) if t < T["phone"] else 0
    fr = bg("P_sign", cam, blur=blur)
    lay, d = layer()
    k = cam.k
    show_p = 1.0 if T["phone"] + 0.55 < t < T["number2"] - 0.1 else 0.0
    show_i = 1.0 if t > T["number2"] + 0.4 else 0.0
    rp.blue_sign(d, cam.T, k, (488, 891, 1083, 1805), show_phone=show_p, show_id=show_i)
    fl = flatten(fr, lay, tint=(1, 1, 1), shadow=0.0)
    soft_glow(fl, cam.S((785, 1350)), 520 * OW / cam.vw, (90, 160, 255), 60 + 40 * math.sin(t * 3))
    for on, fy in ((show_p, 0.38), (show_i, 0.67)):
        if on:
            c = cam.S((785, 891 + 915 * fy)); hw = 250 * OW / cam.vw; hh = 70 * OW / cam.vw
            hl = Image.new("RGBA", fl.size, (0, 0, 0, 0))
            ImageDraw.Draw(hl).rounded_rectangle((c[0] - hw, c[1] - hh, c[0] + hw, c[1] + hh), 18, fill=(255, 240, 90, 70), outline=(255, 235, 60, 255), width=8)
            fl.alpha_composite(hl)
    flash_lamps(fl, cam, t, [((365, 904 + 0), 0)], 0.0) if False else None
    vignette(fl, 0.35)
    return fl, dict(sfx=[(T["phone"] + 0.55, "click"), (T["number2"] + 0.4, "click")])


def shot_call(t):
    """He holds the phone to his ear at the sign; cut to the dispatcher grabbing the radio, a signal up the line turns red."""
    t0, t1 = T["call"], T["alert"]
    if t < T["call"] + 1.3:
        cam = clampc(cam_keys(t, [(t0, 700, 1500, 1200, "lin"), (T["call"] + 1.3, 690, 1480, 1000, "lin")]))
        fr = bg("P_sign", cam, blur=3)
        lay, d = layer()
        k = cam.k
        rp.blue_sign(d, cam.T, k, (488, 891, 1083, 1805))
        ph = seg(t, t0, t0 + 0.4, "back")
        hero = base(x=330, y=2350 - rig.HIP_H * 1.2, facing=1, style=HERO, face="determined" if ph < 0.9 else "neutral", look=(1, -0.1), lean=-4,
                    hf=lerp(1, 1, 0) and (lerp(60, 150, ph), lerp(30, -330, ph)), hb=(-40, 30), open_f=False, blink=blink(t, 0.4))
        puppet(lay, cam, hero, 1.2, t)
        hp = rig.world_point(live(hero), 1.2, hero["hf"])
        lay.alpha_composite(props.phone(None, 0, 0, 1.0 * cam.k, cam.k).rotate(-15, expand=True), (int(cam.T(hp)[0] - 20), int(cam.T(hp)[1] - 70)))
        fl = flatten(fr, lay, tint=DUSK, shadow=0.25)
        # the little sign on its post behind him, lit
        flash_lamps(fl, cam, t, [((365, 904), 0)], 0.0) if False else None
        vignette(fl, 0.4)
        return fl, dict(sfx=[(t0 + 0.5, "click")])
    cam = clampc(cam_keys(t, [(T["call"] + 1.3, 768, 1500, 1536, "lin"), (T["alert"] + 1.0, 840, 1400, 1200, "lin")]))
    fr = bg("P_office", cam)
    lay, d = layer()
    k = cam.k
    rise = seg(t, T["call"] + 1.5, T["call"] + 2.0, "back")
    dsp = base(x=1180, y=2300 - rig.HIP_H * 1.3, facing=-1, style=DISPATCH, face="surprised" if rise < 1 else "determined", look=(-1, -0.2), lean=-4 * rise,
               hf=(lerp(46, 240, rise), lerp(30, -200, rise)), hb=(-50, 28), open_f=False, blink=blink(t, 0.2))
    puppet(lay, cam, dsp, 1.3, t)
    hp = rig.world_point(live(dsp), 1.3, dsp["hf"])
    dd = ImageDraw.Draw(lay, "RGBA")
    if rise > 0.3:
        pp._poly(dd, cam.T, [(hp[0] - 18, hp[1] - 70), (hp[0] + 18, hp[1] - 70), (hp[0] + 18, hp[1] + 30), (hp[0] - 18, hp[1] + 30)], (40, 40, 46), k)
        dd.line([cam.T((hp[0] + 6, hp[1] - 70)), cam.T((hp[0] + 6, hp[1] - 140))], fill=INK, width=max(1, int(7 * k)))
    fl = flatten(fr, lay, tint=WARM, shadow=0.25)
    # the signal beyond the window turns red
    sig = cam.S((1260, 1130))
    sw = seg(t, T["alert"] - 0.3, T["alert"] + 0.4)
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rectangle((sig[0] - 20, sig[1] - 60, sig[0] + 20, sig[1] + 60), fill=(30, 30, 36, 255))
    od.line((sig[0], sig[1] + 60, sig[0], sig[1] + 220), fill=(30, 30, 36, 255), width=10)
    c = (255, 50, 40) if sw > 0.5 else (60, 200, 90)
    od.ellipse((sig[0] - 13, sig[1] - 40, sig[0] + 13, sig[1] - 14), fill=c + (255,))
    fl.alpha_composite(ov)
    soft_glow(fl, (sig[0], sig[1] - 27), 70, c, 170)
    if sw > 0.5:
        comic(fl, "STOP!", (sig[0] - 20, sig[1] - 160), 66, -6, (255, 120, 110), a=min(1, (sw - 0.5) * 4))
    vignette(fl, 0.35)
    return fl, dict(sfx=[(T["call"] + 1.5, "click"), (T["alert"] + 0.1, "click")])


def shot_thunder(t):
    """The train blasts through the crossing: wind whips the barrier, the car is gone behind the wagons. Then, from the
    safe side, he watches it go by (hair blown)."""
    t0, t1 = T["thunders"], T["cars"]
    cam = clampc(cam_keys(t, [(t0 - 0.3, 800, 1720, 1536, "lin"), (t1, 780, 1680, 1250, "lin")]))
    sh = shake_xy(t, 6 * seg(t, t0, t0 + 0.4) * (1 - 0.7 * seg(t, T["watching"], t1)))
    cam = clampc(Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw))
    fr = bg("P_crossing", cam)
    flash_lamps(fr, cam, t, LAMPS_X, 1.0)
    spd = 40.0
    uf = 32 - spd * (t - (t0 - 0.2))
    hit_u = 7.4 / 1.0                                                          # the car's track position (u ~ 0)
    lay, d, ws = crossing_scene(fr, cam, t, car=(uf > 6), train_uf=uf, arm=(88, 88), steam=0.5, wagons=4)
    k = cam.k
    dd = ImageDraw.Draw(lay, "RGBA")
    # a few bits left spinning once the car is gone
    if uf <= 6:
        tt = t - (t0 - 0.2 + (32 - 6) / spd)
        c0 = G.Q(0, 0, 0)
        rp.hubcap(dd, cam.T, k, c0[0] + 80 * tt, c0[1] + 30, 40, ang=tt * 9)
    # he watches from safety, far left foreground (near side), hair blown
    gp = G.P(-2.0, 4.6, 0); hs = 0.00273 * G.mpp(4.6) * 1.06
    gust = 1 - 0.5 * seg(t, T["watching"] + 1.0, t1)
    hero = base(x=gp[0], y=gp[1] - rig.HIP_H * hs, facing=1, style=dict(HERO, hair_scale=1.4), face="surprised" if t < T["watching"] else "shock", look=(1, -0.1),
                lean=-10 * gust, hf=(150, -240) if t < T["watching"] else (110, -160), hb=(-40, 24), open_f=True, blink=0 if t < T["watching"] + 0.8 else blink(t, 0.3))
    puppet(lay, cam, hero, hs, t)
    pg = G.P(-3.1, 4.7, 0)
    pas = base(x=pg[0], y=pg[1] - rig.HIP_H * hs * 0.95, facing=1, style=PASSENGER, face="scared", look=(1, 0), lean=-8 * gust, hf=(100, -120), hb=(-20, -100), open_f=True, blink=blink(t, 0.5))
    puppet(lay, cam, pas, hs * 0.95, t)
    rp.dog(dd, cam.T, k, G.P(-1.0, 4.5, 0)[0], G.P(-1.0, 4.5, 0)[1], s=hs * 0.9, facing=1, t=t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.0, rim=((255, 50, 40), 0.5))
    # wind streaks + dust
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    w_ = seg(t, t0 - 0.1, t0 + 0.5) * (1 - seg(t, T["watching"] + 1.5, t1))
    for i in range(24):
        y = OH * (0.4 + 0.55 * h01(i, 21)); x = (OW * h01(i, 22) - t * 2400 * (0.6 + h01(i, 23))) % (OW + 500) - 250
        od.line((x, y, x + 260, y - 6), fill=(255, 255, 255, int(70 * w_)), width=5)
    fl.alpha_composite(ov)
    red_pulse(fl, t, 0.6)
    vignette(fl, 0.4)
    return fl, dict(sfx=[(t0 - 0.2, "trainhorn"), (t0 + 0.05, "trainpass")])


def shot_end(t):
    """Sunrise at the crossing: the barrier lifts; he turns to us, flat deadpan, and gives a thumbs-up. Held beat on his face."""
    t0 = T["cars"]
    cam = clampc(cam_keys(t, [(t0, 760, 1780, 1536, "lin"), (T["you"] - 0.2, 600, 2060, 1150, "io"), (DUR, 520, 2090, 820, "lin")]))
    fr = bg("P_sunrise", cam)
    lay, d = layer()
    k = cam.k
    # the rising barrier arm on the right, pivoting at the right verge
    ang = lerp(2, 80, seg(t, t0 + 0.6, T["you"] - 0.4, "io"))
    px, py = 1300, 1530
    n = 8; L = 600
    for j in range(n):
        s0, s1 = L * j / n, L * (j + 1) / n
        a = math.radians(ang)
        p0 = (px - s0 * math.cos(a), py - s0 * math.sin(a)); p1 = (px - s1 * math.cos(a), py - s1 * math.sin(a))
        nx, ny = math.sin(a), -math.cos(a)
        pp._poly(d, cam.T, [(p0[0] - nx * 22, p0[1] - ny * 22), (p1[0] - nx * 22, p1[1] - ny * 22), (p1[0] + nx * 22, p1[1] + ny * 22), (p0[0] + nx * 22, p0[1] + ny * 22)],
                 (214, 44, 44) if j % 2 == 0 else (246, 246, 242), k, ow=3)
    up = seg(t, T["cars"] + 0.9, T["cars"] + 1.4, "back")
    thumb = seg(t, T["cars"] + 1.0, T["cars"] + 1.5, "back")
    hero = base(x=200, y=2350 - rig.HIP_H * 1.25, facing=1, style=dict(HERO, hair_scale=0.95), face="annoyed", look=(0.1, 0.0), lean=-3,
                hf=(lerp(60, 140, thumb), lerp(30, -215, thumb)), hb=(-50, 26), open_f=False, blink=blink(t, 0.6))
    puppet(lay, cam, hero, 1.25, t)
    hp = rig.world_point(live(hero), 1.25, hero["hf"])
    dd = ImageDraw.Draw(lay, "RGBA")
    if thumb > 0.2:                                                                          # the thumb sticks up from the fist
        c = cam.T((hp[0] + 6, hp[1] - 30))
        pp._poly(dd, cam.T, [(hp[0] - 12, hp[1] - 12), (hp[0] + 14, hp[1] - 12), (hp[0] + 12, hp[1] - 86), (hp[0] - 8, hp[1] - 86)], (222, 164, 112), k, ow=4)
    fl = flatten(fr, lay, tint=(1.0, 0.9, 0.78), shadow=0.25, rim=((255, 190, 90), 0.8))
    vignette(fl, 0.3)
    return fl, dict(sfx=[(T["cars"] + 0.6, "clunk")])


# ================================================================== v2 shots (override the first drafts above)
def field_train(d_lay_fn, cam, lx, t, wagons=3, tag=None, sc=0.5, with_loco=True):
    """a freight engine + wagons on the field track, heading right, rotated onto the track at x = lx."""
    tl, td = layer()
    ly = FIELD_Y(lx) + 36
    k = cam.k
    cols = ((150, 70, 52), (52, 84, 130), (180, 150, 70), (70, 110, 80))
    sx0 = lx - 1.8 * 520 * sc - 40 - wagons * 780 * sc * 0.97 + 330 * sc - 300 * sc
    td.polygon([cam.T((sx0, ly + 6)), cam.T((lx + 900 * sc, ly + 6)), cam.T((lx + 900 * sc, ly + 30)), cam.T((sx0, ly + 30))], fill=(8, 6, 14, 150))
    for i in range(1, wagons + 1):
        rp.wagon_side(td, cam.T, k, lx - 1.8 * 520 * sc - 40 - i * 780 * sc * 0.97 + 330 * sc, ly, s=sc, col=cols[i - 1], facing=1, stretch=1.5)
    if with_loco:
        rp.loco_side(td, cam.T, k, lx, ly, s=sc, facing=1, tag=tag, t=t, stretch=1.8)
    return tilted(tl, cam, (lx, ly))


def shot_fifty(t):
    t0, t1 = T["fifty"], T["mile"]
    u = seg(t, t0 - 0.2, t1 + 0.3, "lin")
    lx = lerp(560, 900, u)
    cam = clampc(Cam(lx - 60, FIELD_Y(lx) - 230, 1150))
    fr = bg("P_field", cam)
    tl = field_train(None, cam, lx, t, tag="55 mph")
    fl = flatten(fr, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    ov = Image.new("RGBA", fl.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    for i in range(10):
        y = OH * (0.7 + 0.28 * h01(i, 9)); x = (OW * h01(i, 8) + t * 1500 * (0.6 + h01(i, 7))) % (OW + 400) - 200
        dd.line((x, y, x - 200, y + 6), fill=(255, 255, 255, 60), width=4)
    fl.alpha_composite(ov)
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.1, "trainpass_small")])


def mile_y(x):
    return FIELD_Y(x) + 52


def shot_mile(t):
    t0, t1 = T["mile"], T["thats"]
    u = seg(t, t0, t1 - 0.5, "io")
    lx = 560
    cam = clampc(Cam(lerp(850, 950, u), FIELD_Y(900) - 150, lerp(1100, 1000, u)))
    fr = bg("P_field", cam)
    tl = field_train(None, cam, lx, t, tag="55 mph")
    fl = flatten(fr, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    lay2, d2 = layer()
    k = cam.k
    xs = lx + 1.8 * 520 * 0.5 + 20
    x_end = lerp(xs, 1340, u)
    pts = [(xs + (x_end - xs) * i / 30, mile_y(xs + (x_end - xs) * i / 30)) for i in range(31)]
    d2.line([cam.T(p) for p in pts], fill=(255, 226, 90, 255), width=max(2, int(11 * k)), joint="curve")
    for i in range(0, 11):
        x = xs + (1340 - xs) * i / 10
        if x <= x_end + 1:
            p = (x, mile_y(x)); h = 34 - 14 * (x - xs) / (1340 - xs)
            d2.line([cam.T((p[0], p[1] - h)), cam.T((p[0], p[1] + h))], fill=(255, 226, 90, 255), width=max(2, int(6 * k)))
    fl.alpha_composite(lay2.resize((OW, OH), Image.LANCZOS))
    if u > 0.5:
        p = cam.S((x_end, mile_y(x_end) - 70))
        comic(fl, "1 MILE", (min(p[0], OW - 170), p[1]), 78, 6, (255, 240, 140), min(1, (u - 0.5) * 4))
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.1, "whoosh")])


PIT = [(640 + 700 * (i / 17) ** 0.9, i) for i in range(18)]


def shot_fields(t):
    t0, t1 = T["thats"], T["horn"]
    cam = clampc(cam_keys(t, [(t0, 850, 1420, 1000, "lin"), (t1, 800, 1450, 1250, "io")]))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    n_show = 0 if t < t0 + 0.15 else min(18, int((t - t0 - 0.15) / (T["horn"] - T["thats"] - 1.0) * 18) + 1)
    for x, i in reversed(PIT):
        if i < n_show:
            s_ = 1 - 0.62 * i / 17
            rp.pitch(d, cam.T, k, x, FIELD_Y(x) + 70 * s_, w=120 * s_ + 14, h=52 * s_ + 6)
    gx, gy = PIT[0][0] - 90, FIELD_Y(PIT[0][0]) + 150
    look = seg(t, t0 + 0.9, t0 + 1.3)
    gk = base(x=gx, y=gy - rig.HIP_H * 0.24, facing=1, style=GROUND, face="surprised" if look > 0.5 else "neutral", look=(1, -0.3 * look),
              lean=-6 * look, hf=(lerp(46, 200, look), lerp(30, -150, look)), open_f=look > 0.5, blink=blink(t, 0.6), mouth="O" if look > 0.5 else None)
    puppet(lay, cam, gk, 0.24, t)
    rp.dog(d, cam.T, k, gx + 70, gy, s=0.3, facing=1, look_up=look, t=t)
    fl = flatten(fr, lay, tint=(1, 0.96, 0.92), shadow=0.3)
    lx2 = lerp(-120, 330, seg(t, t0, t1, "lin"))
    tl = field_train(None, cam, lx2, t, wagons=0)
    fl = flatten(fl, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    for x, i in PIT:
        if i < n_show and ((i + 1) % 3 == 0 or i == 17):
            p = cam.S((x, FIELD_Y(x) + 20))
            if 0 < p[0] < OW:
                ov = Image.new("RGBA", fl.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).text(p, str(i + 1), font=font(34), fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=INK, anchor="mm")
                fl.alpha_composite(ov)
    vignette(fl, 0.3)
    return fl, dict(sfx=[(t0 + 0.2 + 0.18 * i, "click") for i in range(0, 18, 3)])


def draw_dash_front(lay, cam, d, k, t, kick=0.0, turn=0.0, hero=None, hs=1.3):
    pass


def interior(t, hero_kw, turn=0.0, kick=0.0, comic_tx=None):
    fr = Image.new("RGBA", (OW, OH), (20, 14, 30, 255))
    interior_bg(fr, t)
    lay, d = layer()
    cam = Cam(540, 960, 1080)
    k = cam.k
    pp._poly(d, cam.T, [(1000, 0), (1080, 0), (1080, 1150), (940, 1150)], (20, 20, 26), k, outline=False)
    hs = 1.3
    hero = base(x=250, y=1450, facing=1, style=HERO, hf=(150, -190), hb=(135, -170), ff=(150, 150), fb=(70, 170), open_f=True)
    hero.update(hero_kw)
    puppet(lay, cam, hero, hs, t)
    d = ImageDraw.Draw(lay, "RGBA")
    dy = 40 * kick
    pp._poly(d, cam.T, [(0, 1270 - dy), (1080, 1190 - dy), (1080, 1920), (0, 1920)], (36, 34, 44), k, ow=6)
    for j in range(3):
        c = cam.T((600 + j * 150, 1380 - dy + 14 * j)); r = 62 * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(18, 18, 24), outline=(90, 90, 100), width=max(1, int(5 * k)))
    c = cam.T((300, 1440)); r = 20 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 40, 40) if int(t * 3) % 2 else (80, 10, 10), outline=INK, width=max(1, int(4 * k)))
    wc = cam.T((600, 1330)); rx, ry = 60 * k, 130 * k
    d.ellipse((wc[0] - rx, wc[1] - ry, wc[0] + rx, wc[1] + ry), outline=(28, 28, 34), width=int(26 * k))
    kx, ky = 560, 1420
    pp._poly(d, cam.T, [(kx - 24, ky - 20), (kx + 24, ky - 20), (kx + 24, ky + 20), (kx - 24, ky + 20)], (60, 60, 70), k, ow=4)
    a_ = math.radians(-70 * turn)
    pp._poly(d, cam.T, [(kx + 60 * math.cos(a_) - 10 * math.sin(a_), ky + 60 * math.sin(a_) + 10 * math.cos(a_)),
                        (kx + 60 * math.cos(a_) + 10 * math.sin(a_), ky + 60 * math.sin(a_) - 10 * math.cos(a_)), (kx, ky - 8), (kx, ky + 8)], (214, 188, 90), k, ow=4)
    flatten(fr, lay, tint=(0.95, 0.9, 1.0), shadow=0.0, rim=((255, 40, 40), 0.9 * (0.5 + 0.5 * math.sin(t * 6.28))))
    red_pulse(fr, t, 1.2)
    vignette(fr, 0.55)
    return fr


def shot_key(t):
    t0, t1 = T["barrier"], T["lights"]
    tries = [(t0 + 0.25, t0 + 0.65), (t0 + 0.95, t0 + 1.35)]
    turn = 0.0
    for a_, b_ in tries:
        if a_ <= t <= b_:
            turn = math.sin(math.pi * (t - a_) / (b_ - a_))
    panic = seg(t, t0 + 1.4, t1)
    fr = interior(t, dict(lean=lerp(8, 20, turn) - 6 * panic, face="shock" if t > t0 + 1.0 else "scared", look=(0.9, 0.5), blink=0.0 if t > t0 + 0.9 else blink(t, 0.5),
                          head=-4 * turn, hb=(135 + 10 * turn, -170 + 10 * turn)), turn=turn)
    for a_, b_ in tries:
        if a_ + 0.12 <= t <= b_ + 0.45:
            comic(fr, "click...", (700, 760 + 40 * (a_ - t0)), 80, -8, (255, 236, 150), a=min(1, (b_ + 0.45 - t) * 3))
    return fr, dict(sfx=[(t0 + 0.4, "click"), (t0 + 1.1, "click"), (t0 + 0.1, "xbell")])


def shot_forget(t):
    t0, t1 = T["forget"], T["getout"]
    kick = seg(t, t0 + 0.25, t0 + 0.55, "out") * (1 - seg(t, t0 + 0.6, t0 + 0.95))
    fr = interior(t, dict(lean=lerp(10, -6, seg(t, t0, t0 + 0.3)), ff=(140 + 260 * kick, 200 - 150 * kick), face="annoyed" if kick < 0.2 else "angry",
                          look=(1, 0.2), blink=blink(t, 0.5)), kick=kick)
    if kick > 0.4:
        comic(fr, "bonk", (860, 1100), 70, 10, (255, 236, 150), a=kick)
    return fr, dict(sfx=[(t0 + 0.38, "thud")])


def shot_run(t):
    t0, t1 = T["run"], T["debris"]
    cam = clampc(cam_keys(t, [(t0, 700, 1700, 1500, "lin"), (t1, 560, 1850, 1250, "io")]))
    fr = bg("P_field", cam)
    lay, d = layer()
    k = cam.k
    u = seg(t, t0 + 0.2, T["toward"] + 1.6, "lin")
    sx0, sy0 = 900, FIELD_Y(900) + 70
    ex, ey = 180, 2160
    hx = lerp(sx0, ex, u); hy = lerp(sy0, ey, u)
    s1 = lerp(0.17, 0.85, u ** 0.8)
    hero = hero_run(t, hx, hy, s1, -1, face="scared", mouth="scream", look=(-1, 0.2))
    pas = hero_run(t, hx + 130 * s1, hy - 45 * s1, s1 * 0.97, -1, speed_phase=0.3, style=PASSENGER, face="scared", look=(-1, 0.2))
    puppet(lay, cam, pas, s1 * 0.97, t)
    puppet(lay, cam, hero, s1, t)
    rp.dog(d, cam.T, k, hx + 300 * s1, hy + 10 * s1, s=s1 * 0.75, facing=-1, t=t)
    fl = flatten(fr, lay, tint=DUSK, shadow=0.3)
    a_prog = seg(t, T["angle"] - 0.2, T["angle"] + 0.9)
    if t > T["angle"] - 0.3:
        pts = [cam.S((sx0 + (ex - sx0) * i / 20, sy0 + (ey - sy0) * i / 20)) for i in range(21)]
        arrow_glow(fl, pts[:max(3, int(21 * a_prog))], t)
        c = cam.S((sx0 + 40, sy0 - 30))
        if t > T["angle"] + 0.4:
            comic(fl, "45°", (c[0] - 150, c[1] + 130), 84, 0, (255, 255, 255), a=min(1, (t - T["angle"] - 0.4) * 4))
    if t > T["toward"]:
        lp = cam.S((40, FIELD_Y(40) - 8))
        soft_glow(fl, lp, 120, (255, 240, 190), min(160, 160 * (t - T["toward"]) * 2))
        soft_glow(fl, lp, 26, (255, 255, 240), 255)
        comic(fl, "TRAIN", (lp[0] + 150, lp[1] - 60), 54, 0, (255, 255, 255), a=min(1, (t - T["toward"]) * 3))
    vignette(fl, 0.3)
    return fl, {}


def shot_debris(t):
    t0, t1 = T["debris"], T["then"]
    cam = clampc(cam_keys(t, [(t0, 650, 1520, 1300, "lin"), (t1, 800, 1500, 1050, "io")]))
    fr = bg("P_field", cam)
    k = cam.k
    cx_ = 800
    cy_ = FIELD_Y(cx_) + 22
    hit = T["flies"] - 0.3
    gh = 1.0 if t < hit else max(0, 1 - (t - hit) * 4)
    cl, cd = layer()
    if gh > 0:
        rp.car_side2(cd, cam.T, k, cx_, cy_, s=0.5, facing=1, ghost=0.9 * gh)
    cl = tilted(cl, cam, (cx_, cy_))
    lx = lerp(-700, 1500, seg(t, t0 + 0.2, hit + 0.4, "in")) if t < hit + 0.4 else lerp(1500, 3600, seg(t, hit + 0.4, hit + 1.6, "in"))
    tl = field_train(None, cam, lx, t, wagons=2, sc=0.5)
    pl, _ = layer()
    hero = base(x=300, y=2140 - rig.HIP_H * 0.6, facing=1, style=HERO, face="shock", look=(1, -0.3), lean=-6, hf=(160, -230), hb=(110, -240), open_f=True, open_b=True, blink=0)
    pas = base(x=170, y=2180 - rig.HIP_H * 0.6, facing=1, style=PASSENGER, face="scared", look=(1, -0.3), hf=(120, -200), hb=(60, -180), blink=0)
    puppet(pl, cam, pas, 0.6, t)
    puppet(pl, cam, hero, 0.6, t)
    fr2 = flatten(fr, cl, tint=(1, 1, 1), shadow=0.0)
    fr2 = flatten(fr2, tl, tint=(1, 0.96, 0.92), shadow=0.0)
    fr2 = flatten(fr2, pl, tint=DUSK, shadow=0.3)
    if t > hit:
        dl, dd = layer()
        tt = t - hit
        for i in range(12):
            vx = 700 + 700 * h01(i, 11); vy = -(250 + 400 * h01(i, 12))
            x = cx_ + 40 + vx * tt; y = cy_ - 30 + vy * tt + 800 * tt * tt
            y = min(y, cy_ + 30 + 20 * h01(i, 3))
            sz = 34 + 34 * h01(i, 13)
            col = (CAR_RED, (190, 192, 200), (60, 60, 66), (150, 200, 230))[i % 4]
            ang = tt * (6 + 8 * h01(i, 14))
            pts = [(x + sz * math.cos(ang + j * 1.9), y + sz * math.sin(ang + j * 1.9)) for j in range(4)]
            pp._poly(dd, cam.T, pts, col, k, ow=3)
            dd.line([cam.T((x - vx * 0.08, y - vy * 0.08)), cam.T((x, y))], fill=(255, 255, 255, 120), width=max(1, int(5 * k)))
        rp.hubcap(dd, cam.T, k, cx_ + 40 + 380 * tt, cy_ + 20, 24, ang=tt * 20)
        fr2.alpha_composite(dl.resize((OW, OH), Image.LANCZOS))
        if tt < 0.35:
            soft_glow(fr2, cam.S((cx_ + 40, cy_ - 40)), 420, (255, 240, 200), 255 * (1 - tt / 0.5)); soft_glow(fr2, cam.S((cx_ + 40, cy_ - 40)), 200, (255, 140, 60), 255 * (1 - tt / 0.35))
        if tt > 0.1:
            c = cam.S((cx_ + 40, cy_ - 330))
            comic(fr2, "CRASH!", c, 96, -6, (255, 210, 90), a=min(1, tt * 4) * (1 if tt < 1.2 else max(0, 2 - tt)))
        if tt > 0.7:
            a = seg(t, hit + 0.7, hit + 1.2)
            p0 = cam.S((cx_ + 40, cy_ - 230)); p1 = cam.S((cx_ + 40 + 420 * a, FIELD_Y(cx_ + 40 + 420 * a) - 230))
            arrow_glow(fr2, [p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], t, width=18, col=(255, 230, 110))
    vignette(fr2, 0.3)
    return fr2, dict(sfx=[(hit, "crunch_car"), (t0 + 0.2, "trainhorn_far")])


SHOTS = [
    (0, shot_open), (T["barrier"], shot_key), (T["lights"], shot_lights), (T["coming"], shot_head), (T["fifty"], shot_fifty),
    (T["mile"], shot_mile), (T["thats"], shot_fields), (T["horn"], shot_horn), (T["still"], shot_still), (T["swerve"], shot_swerve),
    (T["forget"], shot_forget), (T["getout"], shot_getout), (T["even"], shot_even), (T["run"], shot_run), (T["debris"], shot_debris),
    (T["then"], shot_sign), (T["call"], shot_call), (T["thunders"], shot_thunder), (T["cars"], shot_end),
]


def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    return cur


GRAIN = None


def grade(img):
    global GRAIN
    if GRAIN is None:
        import random
        rnd = random.Random(3)
        g = Image.new("L", (OW // 2, OH // 2))
        g.putdata([128 + int(rnd.gauss(0, 8)) for _ in range(g.width * g.height)])
        vig = Image.new("L", (OW, OH), 0)
        ImageDraw.Draw(vig).ellipse((-OW * 0.25, -OH * 0.15, OW * 1.25, OH * 1.15), fill=255)
        GRAIN = (g.resize((OW, OH)).convert("RGB"), vig.filter(ImageFilter.GaussianBlur(200)))
    img = img.convert("RGB")
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (14, 8, 24)), GRAIN[1]), 0.3)
    return Image.blend(img, ImageChops.overlay(img, GRAIN[0]), 0.45)


def render(i):
    t = i / FPS
    if "--keep" in ARGS and (OUT / "frames" / f"f{i:04d}.png").exists():
        return i
    out = shot_at(t)[1](t)
    fr = out[0] if isinstance(out, tuple) else out
    if fr.size != (OW, OH):
        fr = fr.resize((OW, OH), Image.LANCZOS)
    grade(fr).save(OUT / "frames" / f"f{i:04d}.png")
    return i


def collect_sfx():
    ev = []
    for k, (start, fn) in enumerate(SHOTS):
        end = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR
        for dt in (0.05, 1.0, 2.0):
            r = fn(min(end - 0.01, start + dt))
            info = r[1] if isinstance(r, tuple) else {}
            for (ts, kind) in info.get("sfx", []):
                if start - 0.3 <= ts < end:
                    ev.append((round(ts, 3), kind))
    return sorted(set(ev))


SFX_MAP = {"xbell": [("xbell", {"n": 8})], "farhorn": [("trainhorn", {"gain": 0.3, "dur": 1.4})],
           "trainhorn_far": [("trainhorn", {"gain": 0.35, "dur": 1.6})], "trainhorn": [("trainhorn", {"dur": 1.8})],
           "clunk": [("clunk", {})], "click": [("click", {"gain": 0.4})], "thud": [("thud", {"strength": 0.8})],
           "squeal": [("squeal", {})], "whoosh": [("whoosh", {})], "trainpass_small": [("trainpass", {"gain": 0.35, "dur": 2.4})],
           "trainpass": [("trainpass", {"dur": 3.4})], "crunch_car": [("crunch_car", {})]}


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
            ev.append(dict(f=max(1, int(ts * FPS) + 1), type=typ, **extra))
    (OUT / "events.json").write_text(json.dumps(ev))
    beds = [[0, "rail_dusk"], [T["barrier"], "room"], [T["lights"], "rail_dusk"], [T["fifty"], "desert"], [T["horn"], "cab"],
            [T["swerve"], "rail_dusk"], [T["run"], "forest"], [T["then"], "rail_dusk"], [T["call"] + 1.3, "bridge"],
            [T["thunders"], "rail_dusk"], [T["cars"], "sea_dawn"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 92, "cues": [[0, "tense"], [T["fifty"], "mystery"], [T["horn"], "tense"],
                                                                              [T["forget"], "tense"], [T["run"], "mystery"], [T["then"], "playful"],
                                                                              [T["thunders"], "hit"], [T["cars"], "playful"], [T["end"] + 0.4, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "your_car_stalled_ep31.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "your_car_stalled_ep31.mp4", OUT / "ep31_sub.mp4", "--start", "1.0")
    os.replace(OUT / "ep31_sub.mp4", OUT / "your_car_stalled_ep31.mp4")
    print("done", OUT / "your_car_stalled_ep31.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
