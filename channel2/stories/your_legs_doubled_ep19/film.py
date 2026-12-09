""""What if your legs doubled in size with every step?" (Channel 2, episode 19, 2026-12-09)

python3 channel2/stories/your_legs_doubled_ep19/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md. Same method as the cruise baseline: painted plates (plates/) + the cut-out
hero and props drawn in code (channel2/puppet, giant_props), every cut anchored to the words of Joey's take (at("phrase")).
The hero's legs are drawn by giant_props.giant_legs (own length + thickness per leg); the rest of him is the locked rig.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
import plane_props as pp                                            # noqa: E402
import street_props as stp                                          # noqa: E402
import giant_props as gp                                            # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from street_props import mug                                        # noqa: E402
from actions import STAND, ease, blink, to_local, walk, flail       # noqa: E402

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
    imagine=at("Imagine"), would=at("Would you survive"), one=at("Step one"), twice=at("twice as long"), two=at("Step two"),
    four=at("four times"), three=at("Step three"), eight=at("eight times"), ten=at("By step ten"), burj=at("Burj Khalifa"),
    close=at("Close to a kilometre"), but=at("But theres a problem"), galileo=at("Galileo"), yr=at("1638"),
    double=at("Double a bodys size"), weight=at("its weight"), eightfold=at("eightfold"), bones=at("Its bones"),
    four2=at("four times stronger"), snap_s=at("So your legs"), snap=at("snap"), before=at("long before that"),
    hold=at("But say they hold"), s17=at("Step seventeen"), feet=at("your feet pass"), usual=at("The usual edge"),
    space=at("space", after=40), s23=at("Step twenty-three"), radius=at("radius"), earth=at("the Earth"),
    n23=at("Twenty-three steps"), thats=at("Thats all it takes"), takes=at("takes"), congrats=at("Congratulations"),
    outgrown=at("outgrown"), planet=at("planet"), now=at("Now where do you stand"), where=at("where do you"),
    stand=at("stand", after=54), end=WORDS[-1]["e"],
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


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay, "RGBA")


DAY = (1.0, 0.97, 0.92)
WARM = (1.0, 0.94, 0.86)
SPACE = (0.90, 0.95, 1.06)


def flatten(frame, lay, tint=DAY, shadow=0.22, sdir=(10, 16), rim=None):
    """Composite a code layer onto the plate: soft drop shadow, the plate's colour grade, optional rim light from the
    sun side (rim = (r, g, b) light on the right-hand edges)."""
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), (20, 14, 30, 0))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(9)))
        frame.alpha_composite(sh, (sdir[0], sdir[1]))
    small = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                 b.point(lambda v: int(v * tint[2])), a))
    if rim:
        edge = ImageChops.subtract(a, ImageChops.offset(a, -7, -2)).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(255, v * 2))
        edge = ImageChops.multiply(edge, a.filter(ImageFilter.MaxFilter(3)))
        rl = Image.new("RGBA", (OW, OH), tuple(rim) + (0,))
        rl.putalpha(edge.point(lambda v: int(v * 0.55)))
        small = Image.alpha_composite(small, rl)
    frame.alpha_composite(small)
    return frame


def puppet(lay, cam, p, s, t):
    q = dict(p)
    q["lean"] = q.get("lean", 0.0) * 1.18
    q["head"] = q.get("head", 0.0) + 4.0 * math.sin(t * 1.9 + q.get("x", 0) * 0.013) + 2.0 * math.sin(t * 3.7 + 1.3)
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


def vignette(fr, amount, col=(10, 8, 20)):
    if amount <= 0:
        return fr
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.15, -OH * 0.08, OW * 1.15, OH * 1.08), fill=255)
    dark = Image.new("RGBA", fr.size, col + (255,))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(150))).point(lambda x: int(x * amount)))
    fr.alpha_composite(dark)
    return fr


def hero_g(lay, cam, t, x, s, gf=1.0, gb=1.0, ground=None, hip=None, ff=None, fb=None, snap=None, bob=0.0, tw=None, bmax=99.0, **pose):
    """The hero with giant legs: legs drawn first (giant_props), the rest of him by the locked rig (no_legs)."""
    if hip is None:
        hip = ground - (212 * gb + 36 * max(1.0, min(bmax, gb ** 0.9))) * s + bob * s
    p = base(x=x, y=hip, no_legs=True, **pose)
    p.setdefault("blink", blink(t, 0.7))
    gp.giant_legs(lay, cam, p, s, gf, gb, ff=ff, fb=fb, snap=snap, twf=tw, twb=tw, bmax=bmax)
    J, _ = puppet(lay, cam, p, s, t)
    return p, J


ADULT_TOPS = [(220, 90, 120), (70, 150, 200), (240, 190, 70), (110, 190, 120), (170, 110, 200), (250, 140, 60), (60, 200, 190)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (140, 92, 60), (250, 224, 200), (205, 150, 105)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150), (170, 80, 40)]


def adult_style(i):
    top = ADULT_TOPS[i % 7]; sk = ADULT_SKIN[(i * 5 + 1) % 6]; hr = ADULT_HAIR[(i * 3 + 2) % 6]
    st = dict(pack=False, compass=False, stripes=False, hair_scale=0.8 + 0.25 * h01(i, 14), ponytail=(i % 3 == 2), hair_hl=False,
              colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=sk,
                          skin_dk=shade(sk, 0.86), hair=hr, boot=(240, 240, 240), boot_dk=(200, 200, 205)))
    if i % 4 == 1:
        st["beard"] = shade(hr, 1.1)
    return st


PROF = dict(pack=False, compass=False, stripes=False, hair_scale=1.0, hair_hl=False, beard=(205, 205, 210),
            colors=dict(hoodie=(244, 244, 246), hoodie_dk=(206, 208, 216), pants=(70, 66, 78), pants_dk=(54, 50, 62), skin=(238, 196, 160),
                        skin_dk=(210, 168, 134), hair=(205, 205, 210), boot=(60, 50, 44), boot_dk=(44, 36, 32)))
ASTRO = dict(pack=False, compass=False, stripes=False, hair_scale=0.9, colors=dict(
    hoodie=(238, 240, 246), hoodie_dk=(196, 200, 214), pants=(226, 228, 238), pants_dk=(190, 194, 208), boot=(150, 156, 170),
    boot_dk=(120, 126, 140), skin=(222, 164, 112)))


def bystander(lay, cam, i, x, ground, s, t, face="shock", look=(0.3, -0.5), up=False, facing=1, mouth="O", phase=0.0):
    wob = math.sin(t * 5 + phase)
    q = base(x=x, y=ground - rig.HIP_H * s, facing=facing, style=adult_style(i), face=face, mouth=mouth, look=look,
             hf=(120, -330 + 20 * wob) if up else (46, 30), hb=(-50, 28), blink=blink(t, i * 0.7), open_f=up, lean=-4 if up else 0)
    return puppet(lay, cam, q, s, t)


# ================================================================== shots
GROUND = 2300                  # P_street_day: the pavement under the hero
UP_GROUND = 2440               # P_street_up: the cobbles


def draw_gull_street(d, cam, t, t_fly):
    """The gull on the bin lid; it flies off at t_fly."""
    if t < t_fly:
        gp.gull(d, cam.T, cam.k, 440, 1625, flap=0.0, s=0.9, facing=1, span=0.25)
    else:
        u = t - t_fly
        gp.gull(d, cam.T, cam.k, 440 - 230 * u, 1625 - 520 * u * (1 + 0.3 * u), flap=u * 3.2, s=0.9, facing=-1)


def shot_hook(t):
    """Frame 0 = the thumbnail: the hero mid-stride on the sunny street, one boot lifted and already hugely oversized,
    his shocked face looking down at it; passers-by stare, a gull bolts off the bin. Low, wide, slow push-in."""
    cam = cam_keys(t, [(0, 780, 1488, 1350, "lin"), (T["would"], 800, 1700, 1120, "lin")])
    fr = bg("P_street_day", cam)
    lay, d = layer()
    draw_gull_street(d, cam, t, 2.5)
    bystander(lay, cam, 2, 300, 2040, 0.85, t, up=True, facing=1, phase=0.0)
    bystander(lay, cam, 4, 1300, 1990, 0.75, t, facing=-1, look=(-0.5, -0.4), phase=1.5)
    s = 1.45
    lift = ease(min(1, t / 1.6), "out")
    step = 1 + 0.35 * seg(t, 1.9, 3.2)
    gp.contact_shadow(lay, cam, 690, GROUND + 10, 230)
    hero_g(lay, cam, t, 690, s, gf=2.1 * step, gb=1.0, ground=GROUND, ff=(105 * 2.1, 120 * 2.1 + 40 * math.sin(t * 2)), lean=5,
           hf=(80, 20), hb=(-110, -40), face="shock", mouth="scream" if t > 0.5 else "O", look=(0.5, 0.9), open_f=True, blink=0)
    flatten(fr, lay, rim=(255, 230, 170))
    vignette(fr, 0.3)
    return fr, dict(sfx=[(0.12, "whoosh"), (0.35, "thud")])


def shot_survive(t):
    """Close-up: wide-eyed gulp on 'survive', then a wince-shrug."""
    t0 = T["would"]
    cam = cam_keys(t, [(t0, 940, 1900, 980, "lin"), (T["one"], 950, 1880, 900, "lin")])
    fr = bg("P_street_day", cam, blur=3)
    lay, d = layer()
    s = 1.7
    gulp = seg(t, t0 + 0.55, t0 + 0.75) - seg(t, t0 + 0.85, t0 + 1.05)
    shrug = seg(t, t0 + 1.2, t0 + 1.5)
    face = "scared" if t < t0 + 1.2 else "worried"
    hero_g(lay, cam, t, 830, s, hip=2150, lean=3 + 3 * gulp, head=5 * gulp - 6 * shrug, face=face, look=(0.2 + 0.5 * math.sin(t * 2), -0.3),
           hf=(lerp(46, 150, shrug), lerp(30, -90, shrug)), hb=(lerp(-50, -160, shrug), lerp(28, -100, shrug)), open_f=shrug > 0.5, open_b=shrug > 0.5,
           blink=blink(t, 0.3))
    flatten(fr, lay, rim=(255, 230, 170))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(t0 + 0.6, "click")])


def gstep(t, a, b, g0, g1):
    return lerp(g0, g1, seg(t, a, b))


def shot_one(t):
    """'Step one: twice as long': side track, the boot lands and the leg stretches to double while a post ticks 1 -> 2."""
    t0 = T["one"]
    gt = lambda tt: gstep(tt, t0 + 0.35, T["twice"] + 0.35, 1.0, 2.0)
    x, n = 520.0, 60
    for i in range(n):                                                         # integrate his walking speed
        tt = t0 + (t - t0) * i / n
        x += (255 * gt(tt) * 1.0) * (t - t0) / n
    s = 1.0
    g = gt(t)
    cam = Cam(x + 220, 1577, 1250)
    fr = bg("P_street_day", cam)
    lay, d = layer()
    gp.measure_post(d, lay, cam, 1330, 2330, 700, val=1 if g < 1.6 else 2, cur=(212 * g + 36) * s * 0.78)
    bystander(lay, cam, 3, 1080, 2090, 0.8, t, up=True, facing=-1, face="surprised", look=(-0.4, -0.8), mouth=None, phase=0.7)
    ff, fb, bob, swg, spd = walk(t, 92, 0.72)
    gp.contact_shadow(lay, cam, x, GROUND + 10, 140 * g)
    d = ImageDraw.Draw(lay, "RGBA")
    hero_g(lay, cam, t, x, s, gf=g, gb=g, ground=GROUND, ff=(ff[0] * g, ff[1] * g), fb=(fb[0] * g, fb[1] * g), bob=bob * g,
           hf=(60 + 50 * swg, 30), hb=(-60 - 50 * swg, 30), face="surprised" if g < 1.5 else "happy", look=(0.8, 0.5), lean=4)
    flatten(fr, lay, rim=(255, 230, 170))
    return fr, dict(sfx=[(T["twice"] - 0.5, "thud"), (T["twice"] + 0.3, "whoosh")])


def shot_two(t):
    """'Step two: four times': a cut to a low angle, the legs towering past the shop awning; the post ticks 4."""
    t0 = T["two"]
    g = gstep(t, t0 + 0.1, T["four"] + 0.5, 2.0, 4.0)
    cam = cam_keys(t, [(t0, 860, 1400, 1250, "lin"), (T["three"], 860, 1250, 1450, "io")])
    fr = bg("P_street_up", cam)
    lay, d = layer()
    gp.measure_post(d, lay, cam, 1330, UP_GROUND + 20, 1100, val=4 if g > 3.4 else 2, cur=(212 * g + 36) * 0.8 * 0.7)
    s = 0.8
    gp.contact_shadow(lay, cam, 870, UP_GROUND + 10, 230)
    hero_g(lay, cam, t, 870, s, gf=g, gb=g, ground=UP_GROUND, ff=(60 * g, 212 * g - 40 * g * math.sin(min(1, (t - t0) / 1.2) * math.pi)),
           face="happy" if g > 3 else "surprised", look=(0.2, -0.6), lean=2, hf=(120, -120), hb=(-60, 30), open_f=True)
    flatten(fr, lay, rim=(255, 230, 170))
    return fr, dict(sfx=[(t0 + 0.2, "thud"), (T["four"], "whoosh")])


def shot_three(t):
    """'Step three: eight times': looking up the street; his knee goes past a first-floor window where a resident waves a mug."""
    t0 = T["three"]
    g = gstep(t, t0, T["eight"] + 0.4, 4.0, 8.0)
    cam = cam_keys(t, [(t0, 768, 1400, 1536, "lin"), (T["ten"], 768, 1344, 1536, "lin")])
    fr = bg("P_street_up", cam)
    lay, d = layer()
    s = 0.9
    wave = math.sin(t * 9)
    bystander(lay, cam, 6, 1190, 1290, 0.55, t, up=True, facing=-1, face="happy", look=(-0.5, 0.4), mouth=None, phase=0.3)
    d = ImageDraw.Draw(lay, "RGBA")
    mug(d, cam.T, cam.k, 1130 + 14 * wave, 1000 + 10 * wave, s=0.9, steam=1.0, t=t)
    gp.contact_shadow(lay, cam, 560, UP_GROUND + 10, 300)
    hero_g(lay, cam, t, 540, s, gf=g, gb=g, ground=UP_GROUND, ff=(60 * g, 212 * g), fb=(-60 * g, 212 * g), face="surprised", look=(0.6, 0.9), lean=3,
           hf=(80, 40), hb=(-60, 30), blink=blink(t, 0.5))
    flatten(fr, lay, rim=(255, 230, 170))
    return fr, dict(sfx=[(t0 + 0.2, "whoosh")])

# ------------------------------------------------------------------ step ten: the city, the tower, 828 m
CITY_GROUND = 2450


def city(t, cam, g=9.0, km=0.0, face="happy", wave=True, lab=True):
    fr = bg("P_city_towers", cam)
    lay, d = layer()
    gp.dotted_h(d, cam.T, cam.k, 236, 400, 1000)
    if lab:
        gp.text_at(lay, cam, 1085, 236, "828 m", 52, (255, 240, 170, 255), INK, 7)
    s = 0.9
    gp.contact_shadow(lay, cam, 768 - 380, CITY_GROUND + 10, 260)
    gp.contact_shadow(lay, cam, 768 + 380, CITY_GROUND + 10, 260)
    d = ImageDraw.Draw(lay, "RGBA")
    w = math.sin(t * 6)
    hero_g(lay, cam, t, 768, s, gf=g, gb=g, ground=CITY_GROUND, ff=(50 * g, 212 * g), fb=(-50 * g, 212 * g), tw=3.0, bmax=3.6, face=face,
           look=(0.1, 0.8), lean=2, hf=(200 + 20 * w, -230 + 40 * w) if wave else (60, 30), hb=(-60, 30), open_f=True)
    if km > 0:                                                                  # a 1 km marker grows up the inside of his leg
        top = lerp(CITY_GROUND, 470, km)
        x = 1010
        d = ImageDraw.Draw(lay, "RGBA")
        d.line([cam.T((x, CITY_GROUND)), cam.T((x, top))], fill=INK, width=max(3, int(24 * cam.k)))
        d.line([cam.T((x, CITY_GROUND)), cam.T((x, top))], fill=(255, 226, 90, 255), width=max(2, int(14 * cam.k)))
        for yy in (CITY_GROUND, top):
            d.line([cam.T((x - 40, yy)), cam.T((x + 40, yy))], fill=INK, width=max(3, int(20 * cam.k)))
            d.line([cam.T((x - 40, yy)), cam.T((x + 40, yy))], fill=(255, 226, 90, 255), width=max(2, int(10 * cam.k)))
        if km > 0.85:
            gp.text_at(lay, cam, x - 10, lerp(CITY_GROUND, 470, 0.5), "1 km", 64, (255, 240, 170, 255), INK, 9)
    flatten(fr, lay, tint=(1.0, 0.97, 0.9), rim=(255, 235, 180))
    vignette(fr, 0.25)
    return fr


def shot_ten(t):
    """'By step ten ... taller than the Burj Khalifa': wide low angle, his legs straddle the avenue, the painted tower
    between them, a dotted 828 m line at its top; pull back to show the whole of him."""
    t0 = T["ten"]
    cam = cam_keys(t, [(t0, 768, 1344, 1536, "lin"), (T["burj"], 790, 1250, 1400, "io"), (T["close"], 768, 1060, 1180, "io")])
    fr = city(t, cam, g=gstep(t, t0, t0 + 0.6, 8.0, 9.0), face="surprised" if t < T["burj"] else "joy")
    return fr, dict(sfx=[(t0 + 0.05, "boom"), (T["burj"] + 0.4, "whoosh")])


def shot_km(t):
    """'Close to a kilometre of leg': a tilt up along the leg while a 1 km marker grows; at the top he is tiny and delighted."""
    t0 = T["close"]
    km = seg(t, t0 + 0.2, T["close"] + 1.5, "io")
    cam = cam_keys(t, [(t0, 768, 2150, 800, "lin"), (T["but"] - 0.2, 768, 760, 800, "io")])
    fr = city(t, cam, km=km, face="joy", lab=False)
    return fr, dict(sfx=[(t0 + 0.3, "whoosh")])


# ------------------------------------------------------------------ Galileo: the workshop
BOARD = (50, 380, 800, 1250)


def chalk_leg(d, T_, k, x, base_y, sc, u, jit=0):
    """A chalk drawing of a leg: tall column and a foot, drawn progressively (u 0..1), slightly wobbly."""
    w, h = 62 * sc, 190 * sc
    pts = [(x - w / 2, base_y), (x - w / 2, base_y - h), (x + w / 2, base_y - h), (x + w / 2, base_y), (x + w / 2 + 40 * sc, base_y),
           (x + w / 2 + 40 * sc, base_y + 22 * sc), (x - w / 2 - 12 * sc, base_y + 22 * sc), (x - w / 2 - 12 * sc, base_y)]
    n = max(2, int(len(pts) * u))
    pts = [(px + 3 * math.sin(i * 2.3 + jit), py + 3 * math.cos(i * 1.7 + jit)) for i, (px, py) in enumerate(pts[:n])]
    if len(pts) > 1:
        d.line([T_(p) for p in pts], fill=(240, 240, 232, 235), width=max(2, int(8 * k)), joint="curve")


def shot_galileo(t):
    """The workshop: the hero is back to normal size; a sceptical old engineer wags a finger beside a chalk sketch of a
    small leg and a double-size leg; '1638' is chalked once."""
    t0 = T["but"]
    dr = 12 * math.sin(t * 0.9)
    cam = cam_keys(t, [(t0, 700 + dr, 1450, 1300, "lin"), (T["double"], 620 + dr, 1520, 1100, "io")])
    fr = bg("P_workshop", cam)
    lay, d = layer()
    k = cam.k
    u1 = seg(t, t0 + 0.3, t0 + 1.0, "lin"); u2 = seg(t, T["galileo"] - 0.3, T["galileo"] + 0.8, "lin")
    chalk_leg(d, cam.T, k, 270, 1210, 1.0, u1)
    chalk_leg(d, cam.T, k, 520, 1210, 1.9, u2, jit=1)
    if t > T["yr"]:
        pop = 1 + 0.25 * max(0, 1 - (t - T["yr"]) * 6)
        gp.text_at(lay, cam, 640, 660, "1638", 84 * pop, (240, 240, 232, 240), (40, 70, 58, 255), 2)
    wag = math.sin(t * 8)
    since = seg(t, T["galileo"] - 0.2, T["galileo"] + 0.3)
    prof = base(x=430, y=2330 - rig.HIP_H * 1.55, facing=1, style=PROF, face="annoyed" if t < T["galileo"] else "smug", look=(1, 0.2), lean=3,
                hf=(150 + 12 * wag, -250 + 8 * wag), hb=(-40, 28), open_f=False, blink=blink(t, 0.4))
    gp.contact_shadow(lay, cam, 430, 2340, 190)
    gp.contact_shadow(lay, cam, 1030, 2390, 170)
    puppet(lay, cam, prof, 1.55, t)
    scared = seg(t, T["but"] + 0.6, T["but"] + 1.2)
    hero = base(x=1030, y=2390 - rig.HIP_H * 1.45, facing=-1, face="worried" if scared < 0.5 else "scared", look=(1, -0.5), lean=-2,
                hf=(60, 30), hb=(-50, 28), blink=blink(t, 0.9))
    puppet(lay, cam, hero, 1.45, t)
    flatten(fr, lay, tint=WARM, rim=(255, 215, 150))
    vignette(fr, 0.3, (30, 14, 6))
    return fr, dict(sfx=[(T["yr"], "tick")])


# ------------------------------------------------------------------ the experiment, on the bench
BENCH = 1412


def shot_blocks(t):
    """'Double a body's size, and its weight grows eightfold': a block and a double-width block on the bench; the big
    one is lifted onto a toy scale whose needle sweeps all eight ticks while the hero winces in the foreground."""
    t0 = T["double"]
    cam = cam_keys(t, [(t0, 560, 1560, 900, "lin"), (T["eightfold"], 600, 1540, 840, "io")])
    fr = bg("P_workshop", cam, blur=1.2)
    lay, d = layer()
    k = cam.k
    gp.cube(d, cam.T, k, 270, BENCH, 90, (222, 112, 60))
    grow = seg(t, t0 + 0.6, t0 + 1.2, "out")
    land = T["eightfold"] - 0.15
    lift = seg(t, T["weight"], land, "io")
    bx = lerp(430, 690, lift)
    by = BENCH - 230 * math.sin(math.pi * lift) * 1.2 if t < land else BENCH
    top_pan = gp.toy_scale(d, lay, cam, 690, BENCH, s=0.85, needle=seg(t, land, land + 0.7, "out") * (1 if t >= land else 0), dip=seg(t, land, land + 0.15, "in"))
    d = ImageDraw.Draw(lay, "RGBA")
    if grow > 0:
        w = 180 * grow
        yb = (by if t < land else top_pan - 16 * seg(t, land, land + 0.15, "in") + 16)
        if t >= land:
            yb = top_pan + 10 * seg(t, land, land + 0.15, "in") - 0
        gp.cube(d, cam.T, k, bx, yb if t >= land else by, w, (222, 112, 60))
    sc = seg(t, land, land + 0.7, "out") if t >= land else 0
    if t > land + 0.2:
        for i in range(8):                                                       # eight little blocks pop out, one per tick
            tt = land + 0.25 + 0.08 * i
            if t > tt:
                pop = min(1, (t - tt) * 8)
                gp.cube(d, cam.T, k, 380 + 50 * (i % 4), BENCH - 200 - 56 * (i // 4) * pop, 44 * pop, (240, 190, 70))
    wince = seg(t, land, land + 0.3)
    hero = base(x=890, y=2120 - 0.0, facing=-1, face="scared" if wince > 0.5 else "worried", look=(-0.8, -0.8), lean=-3 + 5 * wince,
                hf=(60, 30), hb=(-60, 28), blink=blink(t, 0.6), head=3 * wince)
    hero["y"] = 1900
    puppet(lay, cam, hero, 1.3, t)
    flatten(fr, lay, tint=WARM, rim=(255, 215, 150))
    vignette(fr, 0.3, (30, 14, 6))
    return fr, dict(sfx=[(land, "thud"), (land + 0.1, "chime")])


def shot_bone(t):
    """'Its bones only get four times stronger': a bone column takes four blocks, then trembles and a hairline crack
    shows; the hero grimaces."""
    t0 = T["bones"]
    cam = cam_keys(t, [(t0, 560, 1380, 960, "lin"), (T["snap_s"], 560, 1330, 860, "io")])
    fr = bg("P_workshop", cam, blur=1.2)
    lay, d = layer()
    k = cam.k
    bh = 250
    f4 = at("four times", after=28); st = [f4, f4 + 0.25, f4 + 0.5, f4 + 0.75]
    n_on = sum(1 for x in st if t > x)
    trem = seg(t, T["four2"] + 0.2, T["four2"] + 0.8) * (1 + 0.3 * math.sin(t * 20))
    crack = seg(t, T["before"] - 1.8, T["before"] - 0.6)
    pop = seg(t, t0 + 0.15, t0 + 0.55, "out")
    gp.bone_pillar(d, cam.T, k, 560, BENCH, bh * pop, w=70, tremble=trem, crack=crack * (1 if pop >= 1 else 0), t=t)
    for i in range(n_on):
        drop = max(0.0, 1 - (t - st[i]) * 6)
        gp.cube(d, cam.T, k, 560 + 6 * trem * math.sin(t * 38), BENCH - bh - 62 * i - 260 * drop, 62, [(222, 112, 60), (240, 190, 70), (110, 190, 120), (90, 150, 220)][i])
    if t > st[-1] and trem > 0.5:
        for i in range(3):
            stp.dust(lay, cam, 500 + 60 * i, BENCH, 40, 0.3 * trem, col=(240, 236, 226), blur=6)
    wince = seg(t, T["four2"], T["four2"] + 0.4)
    hero = base(x=880, y=1900, facing=-1, face="worried" if wince < 0.5 else "scared", look=(-0.8, -0.8), lean=-2 + 4 * wince,
                hf=(60, 30), hb=(-60, 28), blink=blink(t, 0.6))
    puppet(lay, cam, hero, 1.3, t)
    flatten(fr, lay, tint=WARM, rim=(255, 215, 150))
    vignette(fr, 0.3, (30, 14, 6))
    return fr, dict(sfx=[(s_ + 0.05, "tick") for s_ in st] + [(T["four2"] + 0.4, "creak")])


# ------------------------------------------------------------------ the snap, and "say they hold"
def shot_snap(t):
    """'So your legs would likely snap': a giant leg buckles at the knee in slow motion, a white crack flash, the hero
    hangs on to the lamp post."""
    t0, ts = T["snap_s"], T["snap"] + 0.05
    cam = cam_keys(t, [(t0, 620, 1500, 1400, "lin"), (ts, 600, 1500, 1250, "io")])
    amt = seg(t, ts, ts + 1.6, "out")
    sh = shake_xy(t, 22 * max(0, 1 - (t - ts) * 1.2)) if t > ts else (0, 0)
    fr = bg("P_street_day", cam, shake=sh)
    lay, d = layer()
    s = 0.8
    fall = 330 * amt
    gp.contact_shadow(lay, cam, 230, GROUND + 10, 300)
    hip_y = GROUND - (212 * 6 + 36 * 6 ** 0.9) * s + fall
    handy = 1050 + fall * 0.8
    p = base(x=200, y=hip_y, no_legs=True, facing=1, lean=-8 + 22 * amt, face="scared" if t < ts else "shock", mouth="O" if t > ts else None,
             look=(1, 0.2), blink=0, hb=(-30, -40))
    p["hf"] = to_local(p, s, (468, handy))
    p["hb"] = to_local(p, s, (468, handy + 90))
    p["open_f"] = True; p["open_b"] = True
    gp.giant_legs(lay, cam, p, s, 6.0, 6.0, ff=(30 * 6 + 160 * amt, 212 * 6 - 40 * amt), fb=(-60, 212 * 6), snap=("f", amt, -75))
    puppet(lay, cam, p, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    if t > ts:
        stp.dust(lay, cam, 260, GROUND, 220 * min(1, (t - ts) * 2), 0.9 * max(0, 1 - (t - ts) * 0.6))
    flatten(fr, lay, rim=(255, 230, 170))
    if ts <= t < ts + 0.12:
        overlay(fr, (255, 255, 255), 0.65 * (1 - (t - ts) / 0.12))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(ts, "crack"), (ts + 0.4, "creak")])


def shot_hold(t):
    """'But say they hold': back to normal size - dusts himself off, thumbs up; a thought bubble pops with glowing steel bones."""
    t0 = T["hold"]
    cam = cam_keys(t, [(t0, 860, 1600, 1100, "lin"), (T["s17"], 900, 1590, 980, "lin")])
    fr = bg("P_street_day", cam)
    lay, d = layer()
    s = 1.35
    up = seg(t, t0 + 0.55, t0 + 0.9, "out")
    brush = math.sin(t * 16) * (1 - up)
    gp.contact_shadow(lay, cam, 760, GROUND + 10, 190)
    p, J = hero_g(lay, cam, t, 760, s, ground=GROUND, face="happy" if up > 0.5 else "annoyed", look=(0.4, -0.1),
                  hf=(lerp(0, 150, up), lerp(-30, -150, up)) if True else None, hb=(10 + 30 * brush, -60 + 25 * brush), lean=2, open_f=False)
    wr = rig.world_point(live(p), s, J["Wf"])                                         # thumb on the raised fist
    d = ImageDraw.Draw(lay, "RGBA")
    if up > 0.5:
        d.line([cam.T((wr[0] + 8, wr[1] - 30)), cam.T((wr[0] + 8, wr[1] - 78))], fill=INK, width=max(3, int(40 * cam.k)))
        d.line([cam.T((wr[0] + 8, wr[1] - 30)), cam.T((wr[0] + 8, wr[1] - 78))], fill=(222, 164, 112, 255), width=max(2, int(28 * cam.k)))
    bp = seg(t, t0 + 0.5, t0 + 0.9, "out")
    if bp > 0:
        bx, by = 1060, 1010
        gp.thought_bubble(d, cam.T, cam.k, bx, by, 230 * bp, 190 * bp, (880, 1260))
        if bp > 0.8:
            for j, a_ in enumerate((-30, 20)):
                gp.steel_bone(d, lay, cam, bx - 70 + 140 * j, by + 20 - 50 * j + 6 * math.sin(t * 4 + j), ang=a_, s=1.05, glow=0.8 + 0.2 * math.sin(t * 6))
            d = ImageDraw.Draw(lay, "RGBA")
            for q in range(4):
                a = t * 3 + q * 1.6
                c = cam.T((bx + 150 * math.cos(a), by + 100 * math.sin(a))); r = 8 * cam.k
                d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 255, 220))
    flatten(fr, lay, rim=(255, 230, 170))
    return fr, dict(sfx=[(t0 + 0.55, "poof"), (t0 + 0.9, "sting")])


# ------------------------------------------------------------------ up through the sky
def stars(fr, cam, t, alpha_fn, n=160):
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
    for i in range(n):
        wx, wy = h01(i, 1) * RW, h01(i, 2) * 1700
        a = alpha_fn(wy)
        if a <= 0:
            continue
        x, y = cam.S((wx, wy)); r = 1.5 + 3 * h01(i, 3) * (0.7 + 0.3 * math.sin(t * 3 + i))
        dd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 240, int(235 * a)))
    fr.alpha_composite(ov)


def shot_climb(t):
    """'Step seventeen, and your feet pass a hundred kilometres up': the giant boots rise through the clouds, the sky
    darkens to stars, and the dotted 100 km line comes down past them."""
    t0, t1 = T["s17"], T["usual"]
    u = seg(t, t0, t1, "io")
    cam = Cam(768, lerp(1888, 800, u), 900)
    fr = bg("P_clouds_climb", cam)
    stars(fr, cam, t, lambda y: max(0.0, min(1.0, (1500 - y) / 900)))
    lay, d = layer()
    line_y = 1010
    gp.dotted_h(d, cam.T, cam.k, line_y, 120, 1000)
    gp.text_at(lay, cam, 540, line_y - 44, "100 km", 52, (255, 240, 170, 255), INK, 7)
    ank = cam.cy + lerp(560, -40, seg(t, t0 + 0.6, t1 + 0.2, "io"))                # the boots climb faster than the camera
    s = 1.0; g = 7.0
    step = math.sin(t * 2.2) * 80
    pose = base(x=760, y=ank - 212 * g * s - 20, facing=1, no_legs=True)
    gp.giant_legs(lay, cam, pose, s, g, g, ff=(26 * g + 60, 212 * g + step), fb=(-26 * g - 30, 212 * g - step), fa=(-10, 0))
    flatten(fr, lay, tint=(1, 1, 1.02), rim=(255, 235, 180))
    return fr, dict(sfx=[(t0 + 0.1, "whoosh"), (t0 + 1.9, "whoosh")])


def shot_edge(t):
    """'The usual edge of space': he stands on the dotted line, the sun behind his head, Earth's glow below; a satellite
    drifts past and he grins and waves."""
    t0 = T["usual"]
    cam = cam_keys(t, [(t0, 768, 1720, 1300, "lin"), (T["s23"], 768, 1620, 1150, "io")])
    fr = bg("P_edge_space", cam)
    lay, d = layer()
    ground = 1990
    gp.dotted_h(d, cam.T, cam.k, ground, 150, 1400)
    gp.text_at(lay, cam, 1220, ground - 44, "100 km", 46, (255, 240, 170, 255), INK, 7)
    sx = lerp(1550, 60, seg(t, t0 + 0.2, T["s23"] + 0.3, "lin"))
    gp.satellite(d, cam.T, cam.k, sx, 1450 + 25 * math.sin(t * 1.5), ang=12 * math.sin(t), s=0.9)
    s, g = 0.65, 5.0
    wv = math.sin(t * 7)
    gp.contact_shadow(lay, cam, 768, ground + 6, 260, a=70)
    hero_g(lay, cam, t, 768, s, gf=g, gb=g, ground=ground, ff=(30 * g, 212 * g), fb=(-30 * g, 212 * g), face="joy" if t > t0 + 1.0 else "happy",
           look=(0.9, 0.2), lean=-2, hf=(190 + 20 * wv, -230 + 30 * wv), hb=(-60, 30), open_f=True)
    flatten(fr, lay, tint=SPACE, shadow=0.0, rim=(255, 214, 120))
    return fr, dict(sfx=[(t0 + 0.1, "chime")])


# ------------------------------------------------------------------ the Earth, the steps, the punchline
def shot_earth(t):
    """'Each leg is longer than the radius of the Earth': from space, a measuring stick runs from the centre to the
    surface; his leg stands alongside it and overtakes it. An astronaut at a station gawps."""
    t0 = T["s23"]
    cam = cam_keys(t, [(t0, 768, 1700, 1000, "lin"), (T["radius"], 768, 1560, 1250, "io"), (T["n23"], 768, 1344, 1536, "io")])
    fr = bg("P_earth_space", cam)
    lay, d = layer()
    k = cam.k
    C = (768, 1900)
    stick = seg(t, t0 + 0.4, T["radius"] - 0.2, "io")
    sy = lerp(C[1], 1365, stick)
    d.line([cam.T((690, C[1])), cam.T((690, sy))], fill=INK, width=max(3, int(26 * k)))
    d.line([cam.T((690, C[1])), cam.T((690, sy))], fill=(255, 226, 90, 255), width=max(2, int(15 * k)))
    for yy in (C[1], sy):
        d.line([cam.T((650, yy)), cam.T((730, yy))], fill=INK, width=max(3, int(20 * k)))
        d.line([cam.T((650, yy)), cam.T((730, yy))], fill=(255, 226, 90, 255), width=max(2, int(11 * k)))
    if stick > 0.9:
        gp.dotted_h(d, cam.T, cam.k, 1365, 560, 1060, col=(255, 235, 140, 200), seg=40, gap=30, w=6)
    c = cam.T(C); r = 16 * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 255, 255), outline=INK, width=max(2, int(5 * k)))
    s = 0.62
    g = gstep(t, T["radius"] - 0.7, T["earth"] + 0.2, 3.0, 5.2)
    wiggle = math.sin(t * 5)
    hero_g(lay, cam, t, 880, s, gf=g, gb=g, ground=C[1], ff=(26 * g, 212 * g), fb=(-26 * g, 212 * g), face="surprised" if t < T["radius"] else "joy",
           look=(-0.6, 0.9), lean=-2, hf=(120, -200 + 40 * wiggle), hb=(-60, 30), open_f=True)
    if t > T["radius"] - 0.2:                                                      # the astronaut at the station window
        au = seg(t, T["radius"] - 0.2, T["radius"] + 0.2, "out")
        gp.satellite(d, cam.T, k, 270, 930, ang=-8, s=1.1)
        d = ImageDraw.Draw(lay, "RGBA")
        sp_ = 0.55 * au
        ast = base(x=290 + 6 * math.sin(t * 1.3), y=930 - rig.HIP_H * sp_ * 0.15 + 150 + 12 * math.sin(t * 1.7), facing=1, rot=-14 + 6 * math.sin(t), style=ASTRO,
                   face="shock", mouth="scream", look=(0.8, 0.5), hf=(150, -150), hb=(-120, -130), open_f=True, open_b=True, blink=0)
        J, _ = puppet(lay, cam, ast, sp_, t)
        d = ImageDraw.Draw(lay, "RGBA")
        hc = rig.world_point(live(ast), sp_, J["C"]); cc = cam.T(hc); rr = 130 * sp_ * k
        d.ellipse((cc[0] - rr, cc[1] - rr, cc[0] + rr, cc[1] + rr), fill=(190, 225, 255, 70), outline=(240, 248, 255, 230), width=max(2, int(6 * k * sp_)))
        d.arc((cc[0] - rr * 0.7, cc[1] - rr * 0.7, cc[0] + rr * 0.7, cc[1] + rr * 0.7), 200, 260, fill=(255, 255, 255, 230), width=max(2, int(7 * k * sp_)))
    flatten(fr, lay, tint=SPACE, shadow=0.0, rim=(200, 225, 255))
    return fr, dict(sfx=[(T["radius"] - 0.1, "chime")])


def shot_steps(t):
    """'Twenty-three steps. That's all it takes.': boot-print markers numbered 1 to 23 appear across the sky, he cheers."""
    t0 = T["n23"]
    cam = cam_keys(t, [(t0, 768, 1344, 1536, "lin")])
    fr = bg("P_deep_space", cam)
    lay, d = layer()
    k = cam.k
    nshow = int(23 * seg(t, t0 + 0.1, T["thats"] + 0.2, "lin") + 0.5)
    for i in range(23):
        if i >= nshow:
            break
        px = 1040 + 190 * math.sin(i * 0.33) + (-1) ** i * 48
        py = 2500 - i * 95
        pop = min(1, (t - (t0 + 0.1 + (T["thats"] + 0.1 - t0) * i / 23)) * 8) if False else 1
        gp.footprint(d, cam.T, k, px, py, s=1.0, ang=8 * (-1) ** i)
        gp.text_at(lay, cam, px + 95 * (1 if i % 2 else -1) * 0.9, py - 14, str(i + 1), 46, (255, 240, 170, 255), INK, 6)
        d = ImageDraw.Draw(lay, "RGBA")
    cheer = seg(t, T["takes"] - 0.1, T["takes"] + 0.3, "out")
    s = 1.15
    wv = math.sin(t * 9) * cheer
    p, J = hero_g(lay, cam, t, 470, s, ground=2300, face="joy" if cheer > 0.3 else "happy", look=(0.6, -0.4), lean=-4 + 6 * wv,
                  hf=(lerp(60, 150, cheer), lerp(30, -320, cheer) + 30 * wv), hb=(lerp(-50, -160, cheer), lerp(28, -320, cheer) - 30 * wv),
                  open_f=True, open_b=True, bob=-14 * abs(wv), ff=(26, 212 - 30 * cheer * abs(wv)), fb=(-26, 212 - 30 * cheer * abs(wv)))
    flatten(fr, lay, tint=SPACE, shadow=0.0, rim=(255, 230, 170))
    return fr, dict(sfx=[(t0 + 0.1, "tick"), (t0 + 0.8, "tick"), (t0 + 1.5, "tick"), (T["takes"], "joy")])


def tiny_earth(lay, cam, x, y, r, t):
    size = int(2 * r * 1.12 * cam.k)
    im = gp.earth_disk(plate("P_earth_space"), (768, 1900), 535, max(16, size))
    c = cam.T((x, y))
    glow = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((c[0] - r * cam.k * 1.25, c[1] - r * cam.k * 1.25, c[0] + r * cam.k * 1.25, c[1] + r * cam.k * 1.25), fill=(90, 160, 255, 80))
    lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(r * cam.k * 0.18)))
    lay.alpha_composite(im, (int(c[0] - im.width / 2), int(c[1] - im.height / 2)))


def shot_outgrown(t):
    """'Congratulations. You've outgrown the planet.': a mock bow on giant legs; the Earth is a marble between his knees
    and he looks down, sheepish."""
    t0 = T["congrats"]
    cam = cam_keys(t, [(t0, 768, 1450, 1500, "lin"), (T["now"], 768, 1500, 1350, "io")])
    fr = bg("P_deep_space", cam)
    lay, d = layer()
    s, g = 0.8, 5.0
    bow = seg(t, t0 + 0.2, t0 + 0.7) - seg(t, t0 + 1.2, t0 + 1.7)
    down = seg(t, T["outgrown"] + 0.3, T["planet"] + 0.2)
    tiny_earth(lay, cam, 768, 1775 + 8 * math.sin(t * 1.4), 66, t)
    hero_g(lay, cam, t, 768, s, gf=g, gb=g, hip=1050, ff=(58 * g, 212 * g), fb=(-58 * g, 212 * g), face="smug" if down < 0.3 else "worried",
           look=(0.2, 0.2 + 0.8 * down), lean=-2 + 30 * bow + 8 * down, head=-6 * bow + 6 * down, hf=(lerp(40, -40, bow), lerp(30, 120, bow)),
           hb=(-50, 28), blink=blink(t, 0.8))
    flatten(fr, lay, tint=SPACE, shadow=0.0, rim=(255, 230, 170))
    return fr, dict(sfx=[(t0 + 0.25, "whoosh"), (T["planet"] + 0.1, "sting")])


def shot_where(t):
    """'Now, where do you stand?': close-up in space: he hovers over the tiny Earth, shrugs, scratches his head, a NO PARKING
    sign floats by, he tiptoes in mid-air, then the deadpan look to camera."""
    t0 = T["now"]
    cam = cam_keys(t, [(t0, 740, 1560, 1100, "lin"), (DUR, 740, 1500, 1000, "lin")])
    fr = bg("P_deep_space", cam)
    lay, d = layer()
    k = cam.k
    hov = 14 * math.sin(t * 1.6)
    tiny_earth(lay, cam, 700, 2220, 80, t)
    sh = seg(t, T["where"], T["where"] + 0.35) * (1 - seg(t, T["where"] + 1.1, T["where"] + 1.4))
    scr = seg(t, T["stand"] - 0.6, T["stand"] - 0.2) * (1 - seg(t, T["stand"] + 0.5, T["stand"] + 0.8))
    cam_look = seg(t, T["stand"] + 0.6, T["stand"] + 1.0)
    tip = seg(t, T["stand"] - 0.3, T["stand"] + 0.3)
    sg = seg(t, T["stand"] - 1.2, T["stand"] - 0.6, "out")
    hand_f = (lerp(lerp(46, 140, sh), 90 + 12 * math.sin(t * 14), scr), lerp(lerp(30, -100, sh), -330, scr))
    q = base(x=640, y=1480 + hov, facing=1, face="neutral" if t < T["where"] else ("worried" if cam_look < 0.5 else "annoyed"),
             look=(0.3, 0.9 - 1.1 * cam_look) if cam_look < 1 else (1, -0.1), lean=2, hf=hand_f, hb=(lerp(-50, -150, sh), lerp(28, -100, sh)),
             ff=(26, 212 - 12 * math.sin(t * 5) * tip), fb=(-26, 212 + 6 * math.sin(t * 5) * tip), foot_ang=(40 * tip, 40 * tip),
             open_f=sh > 0.5, open_b=sh > 0.5, blink=blink(t, 0.5) if cam_look < 0.5 else (1.0 if (t * 0.5) % 2.0 < 0.1 else 0))
    puppet(lay, cam, q, 1.35, t)
    d = ImageDraw.Draw(lay, "RGBA")
    if sg > 0:
        gp.no_parking(d, lay, cam, lerp(1100, 1030, seg(t, T["stand"] - 1.2, DUR, "lin")), 1000 + 20 * math.sin(t * 1.3), s=0.85 * sg, ang=8 * math.sin(t * 0.9))
    flatten(fr, lay, tint=SPACE, shadow=0.0, rim=(255, 230, 170))
    return fr, dict(sfx=[(T["stand"] - 1.15, "poof"), (T["end"] + 0.1, "chime")])


SHOTS = [
    (0, shot_hook), (T["would"], shot_survive), (T["one"], shot_one), (T["two"], shot_two), (T["three"], shot_three),
    (T["ten"], shot_ten), (T["close"], shot_km), (T["but"], shot_galileo), (T["double"], shot_blocks), (T["bones"], shot_bone),
    (T["snap_s"], shot_snap), (T["hold"], shot_hold), (T["s17"], shot_climb), (T["usual"], shot_edge), (T["s23"], shot_earth),
    (T["n23"], shot_steps), (T["congrats"], shot_outgrown), (T["now"], shot_where),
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
        g.putdata([128 + int(rnd.gauss(0, 9)) for _ in range(g.width * g.height)])
        vig = Image.new("L", (OW, OH), 0)
        ImageDraw.Draw(vig).ellipse((-OW * 0.25, -OH * 0.15, OW * 1.25, OH * 1.15), fill=255)
        GRAIN = (g.resize((OW, OH)).convert("RGB"), vig.filter(ImageFilter.GaussianBlur(200)))
    img = img.convert("RGB")
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (8, 8, 18)), GRAIN[1]), 0.3)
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
        for dt in (0.05, 0.5, 1.0, 1.5, 2.0, 3.0):
            r = fn(min(end - 0.01, start + dt))
            info = r[1] if isinstance(r, tuple) else {}
            for (ts, kind) in info.get("sfx", []):
                if start <= ts < end:
                    ev.append((round(ts, 3), kind))
    return sorted(set(ev))


SFX_MAP = {"whoosh": [("whoosh", {})], "thud": [("thud", {"strength": 0.8})], "click": [("click", {"gain": 0.35})],
           "tick": [("click", {"gain": 0.3})], "crack": [("smash", {}), ("impact", {"strength": 1.0})], "boom": [("boom", {})],
           "poof": [("poof", {})], "chime": [("chime", {})], "sting": [("sting", {})], "joy": [("joy", {})],
           "creak": [("creak", {})], "impact": [("impact", {"strength": 0.7})], "rumble": [("rumble", {})]}

BEDS = [[0, "market"], [T["but"], "room"], [T["snap_s"], "market"], [T["hold"], "high_wind"], [T["usual"] - 0.4, "frozen"], [T["end"] + 1.0, "frozen"]]
MUSIC = [[0, "playful"], [T["but"], "mystery"], [T["snap_s"], "tense"], [T["hold"], "playful"], [T["s23"], "mystery"],
         [T["congrats"], "playful"], [T["end"] + 0.5, "stop"]]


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
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": BEDS,
                                                "music": {"bpm": 90, "cues": MUSIC}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "ep19.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "ep19.mp4", OUT / "ep19_sub.mp4", "--start", "1.0")
    os.replace(OUT / "ep19_sub.mp4", OUT / "ep19.mp4")
    print("done", OUT / "ep19.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
