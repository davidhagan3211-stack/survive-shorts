""""What if a bridge started dancing while you drove across?" (Channel 2, episode 43, 2026-12-09)

python3 channel2/stories/bridge_started_dancing_ep43/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md. Same method as the approved baseline: painted plates (plates/, free CPU generator)
+ the cut-out hero and props drawn in code (channel2/puppet incl. bridge_props), every cut anchored to the words of Joey's take.
VOICE_DIR holds the final vo.mp3 + words.json (151 wpm, 53.3 s; used as delivered: narration unchanged); every cut is timed to those words.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
import plane_props as pp                                            # noqa: E402
import sea_props as sp                                              # noqa: E402
import street_props as stp                                          # noqa: E402
import rail_props as rp                                             # noqa: E402
import bridge_props as bp                                           # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from actions import STAND, ease, blink, to_local, walk, flail       # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 0.7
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


T = dict(
    road=at("The road"), ribbon=at("ribbon"), still=at("Youre still"), year=at("Its 1940"), narrows=at("Narrows"), wind=at("the wind"),
    fortytwo=at("fortytwo"), slams=at("Your car slams"), kerb=at("kerb"), climb=at("climb"), crawl=at("crawl"), tower=at("The tower"),
    yards=at("fifty yards"), onesid=at("One side"), lifts=at("lifts"), other=at("the other"), feet=at("twentyeight"), gertie=at("Galloping"),
    deck=at("The deck"), weak=at("weak"), once=at("Once it twists"), feeds=at("each swing"), swing=at("A swing"), pushes=at("pushes itself"),
    eleven=at("1102"), chunk=at("sixhundredfoot"), tears=at("tears free"), falls=at("falls"), narrows2=at("Narrows", after=40),
    car=at("Your car goes"), engineers=at("Engineers"), tunnels=at("wind tunnels"), lesson=at("Gertie's lesson".replace("'", "")),
    thewind=at("The wind", after=49), strong=at("strong"), end=WORDS[-1]["e"],
)
# revision v2 shot boundaries (user/gate notes): collapse 37.5-43.5, car 43.5, lab 46.4, lesson 49.5, plaque 22.5, kid gag 35.2-37.5
T.update(tow=7.9, plaque=22.45, under=T["weak"] - 0.15, sw1=at("Once it twists") - 0.5, sw2=32.0,
         kidgag=at("each swing") + 1.2, coll=37.5, sink=43.5, lab=46.4, pay=49.5)


# ------------------------------------------------------------------ helpers (as in the plane baseline)
def lerp(a, b, u):
    return a + (b - a) * u


def seg(t, a, b, kind="io"):
    return ease((t - a) / max(1e-6, b - a), kind)


class Cam:
    def __init__(self, cx, cy, vw):
        vw = min(vw, 1536)                                   # clamp to the plate so puppets and plate share one camera
        vh0 = vw * 1920 / 1080
        if vh0 > 2688:
            vw = 2688 * 1080 / 1920; vh0 = 2688
        cx = max(vw / 2, min(1536 - vw / 2, cx)); cy = max(vh0 / 2, min(2688 - vh0 / 2, cy))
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
        im = Image.open(PLATES / f"{name}.png").convert("RGB").resize((RW, RH), Image.LANCZOS)
        if name in ("P_tower_wide", "P_deck_side"):                      # Tacoma-like: the red steel becomes dull grey
            h, sat, v = im.convert("HSV").split()
            red = h.point(lambda x: 255 if (x <= 16 or x >= 238) else 0).filter(ImageFilter.GaussianBlur(1.2))
            sat2 = Image.composite(sat.point(lambda x: int(x * 0.10)), sat, red)
            v2 = Image.composite(v.point(lambda x: int(min(255, x * 1.18 + 14))), v, red)
            im = Image.merge("HSV", (h, sat2, v2)).convert("RGB")
        _PL[name] = im
    return _PL[name]


def bg(name, cam, blur=0.0, shake=(0, 0)):
    c = clamp_cam(Cam(cam.cx + shake[0], cam.cy + shake[1], cam.vw))
    im = plate(name).resize((OW, OH), Image.BILINEAR, box=(c.x0, c.y0, c.x0 + c.vw, c.y0 + c.vh))
    return (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).convert("RGBA")


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay, "RGBA")


NIGHT = (0.80, 0.86, 1.0)           # puppets at night: cooler and darker, to sit in the moonlit plates
WARM = (1.0, 0.93, 0.84)


def flatten(frame, lay, tint=NIGHT, shadow=0.30, sdir=(10, 16)):
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), (10, 12, 26, 0))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(9)))
        frame.alpha_composite(sh, (sdir[0], sdir[1]))
    small = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                 b.point(lambda v: int(v * tint[2])), a))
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


def vignette(fr, amount, col=(4, 8, 24)):
    if amount <= 0:
        return fr
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.15, -OH * 0.08, OW * 1.15, OH * 1.08), fill=255)
    dark = Image.new("RGBA", fr.size, col + (255,))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(150))).point(lambda x: int(x * amount)))
    fr.alpha_composite(dark)
    return fr


def danger(fr, t, amount):
    if amount <= 0:
        return fr
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.6)
    fr.alpha_composite(Image.new("RGBA", fr.size, (200, 20, 30, int(55 * amount * pulse))))
    return vignette(fr, 0.5 * amount, (16, 4, 8))


def wipe_rewind(fr, t):
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for j in range(0, OH, 12):
        y = j + int(t * 900) % 12
        d.line((0, y, OW, y), fill=(255, 255, 255, 60), width=3)
    fr.alpha_composite(ov)
    return fr


def tag(fr, text, y=150):
    f = font(40); w = f.getlength(text) + 56
    panel_text(fr, (OW / 2 - w / 2, y, OW / 2 + w / 2, y + 74), [(text, 40, (255, 255, 255))], bg=(20, 30, 50), border=(255, 255, 255), bw=4)


def breath_puffs(lay, cam, mouth, t, amount, dirx=1):
    for j in range(3):
        u = ((t * 1.1 + j / 3) % 1)
        c = cam.T((mouth[0] + dirx * (40 + 140 * u), mouth[1] - 20 - 70 * u)); r = (24 + 60 * u) * cam.k
        pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.7, c[0] + r, c[1] + r * 0.7), fill=(235, 245, 255, int(150 * (1 - u) * amount)))
        lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(10)))




# ------------------------------------------------------------------ the cast
HERO = dict(hair_scale=1.1)                       # the approved hero, unchanged (backpack and all)
HERO_TORN = dict(hair_scale=1.45)                 # after the collapse: wild hair

ADULT_TOPS = [(220, 90, 120), (70, 150, 200), (240, 190, 70), (110, 190, 120), (170, 110, 200), (250, 140, 60)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (250, 224, 200)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150)]


def adult_style(i, coat=None):
    top = coat or ADULT_TOPS[i % 6]; sk = ADULT_SKIN[(i * 5 + 1) % 4]; hr = ADULT_HAIR[(i * 3 + 2) % 5]
    return dict(pack=False, compass=False, stripes=False, hair_scale=0.8 + 0.25 * h01(i, 14), ponytail=False, hair_hl=False,
                colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=sk,
                            skin_dk=shade(sk, 0.86), hair=hr, boot=(60, 54, 50), boot_dk=(40, 36, 34)))


STORM = (0.86, 0.9, 1.0)          # puppets under the storm sky: cooler and a little darker, to sit in the plates
WARM = (1.0, 0.94, 0.84)

ROAD_Y = 2420                     # P_deck_road: the road under the camera
GROUND_BASE = 2450                # P_tower_base: the deck at the foot of the tower (left side)
DECK_SIDE_Y = 1478                # P_deck_side: the deck line


def rain(fr, t, a=1.0, wind=0.3):
    stp.rain_overlay(fr, t, a, wind)


def crawl_pose(t, x, y, s, speed=1.0, face="scared", **kw):
    """On all fours, head forward (rot 78), hands reaching, knees trailing: y = the ground line under his hands."""
    ph = math.sin(t * 5.2 * speed)
    q = base(x=x, y=y - 150 * s, facing=1, rot=78, lean=-6, head=-18, ff=(30 + 20 * ph, 205), fb=(-26 - 20 * ph, 205),
             hf=(60 + 20 * ph, -215), hb=(-10 - 20 * ph, -200), face=face, look=(1, 0.2), blink=blink(t, 0.5), style=HERO)
    q.update(kw)
    return q


def put_on_deck(cx, cy, ang, u, s, w=1500, th=90, up=0.0):
    p = bp.deck_xy(cx, cy, ang, u, w, th, up)
    r = math.radians(ang)
    return (p[0] + math.sin(r) * rig.HIP_H * s, p[1] - math.cos(r) * rig.HIP_H * s)


def driver(lay, cam, cx, cy, ang, t, hero_pose=None, s=0.40, **kw):
    """The hero seated in the cab (hip placed relative to the car)."""
    q = base(x=cx - 26, y=cy - 165, facing=1, rot=ang, hf=(150, -70), hb=(110, -90), open_f=True,
             ff=(110, 90), fb=(80, 100), style=HERO)
    q.update(kw)
    rig.draw(lay, q, cam.T, s, cam.k, t)


# ================================================================== shots
def shot_hook(t):
    """Frame 0: the road rolls like a ribbon straight under the lens, he bounces wide-eyed in his car, rain."""
    cam = Cam(768, 2000, 760 - 30 * seg(t, 0, T["still"], "lin"))
    fr = bg("P_deck_road", cam, shake=shake_xy(t, 5))
    amp = 70 * seg(t, 0, 0.4) + 10
    fr = bp.roll_warp(fr, t, amp=amp, wavelength=480, speed=1100, horizon_fade=OH * 0.42)
    lay, d = layer()
    k = cam.k
    bounce = 38 * abs(math.sin(t * 4.2)) + 18 * math.sin(t * 9)
    tilt = 5 * math.sin(t * 4.2 + 0.6)
    cx, cy = 768 + 10 * math.sin(t * 6), ROAD_Y - bounce
    bp.car_cab(d, cam.T, k, cx, cy, s=1.45, tilt=tilt, part="back")
    driver(lay, cam, cx, cy, tilt, t, lean=-8 + 10 * math.sin(t * 4.2), head=6 * math.sin(t * 9), hf=(150, -70 + 30 * math.sin(t * 8)),
           face="shock", mouth="scream", look=(0.3, 0.1), blink=0)
    d = ImageDraw.Draw(lay, "RGBA")
    bp.car_cab(d, cam.T, k, cx, cy, s=1.45, tilt=tilt, part="front")
    flatten(fr, lay, tint=STORM, shadow=0.0)
    rain(fr, t, 1.0, 0.45)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(0.04, "rumble2"), (0.9, "whoosh")])


def shot_still(t):
    """'You're still on the bridge': eyes through the windscreen, then the long deck rolling tower to tower."""
    t0, tw = T["still"], T["still"] + 1.35
    if t < tw:
        cam = Cam(768, 2020, lerp(760, 560, seg(t, t0, tw, "lin")))
        fr = bg("P_deck_road", cam, shake=shake_xy(t, 4))
        fr = bp.roll_warp(fr, t, amp=26, wavelength=420, speed=700, horizon_fade=OH * 0.5)
        lay, d = layer()
        k = cam.k
        cx, cy = 768, ROAD_Y + 6 * math.sin(t * 5)
        bp.car_cab(d, cam.T, k, cx, cy, s=1.45, part="back")
        driver(lay, cam, cx, cy, 0, t, lean=-4, face="shock", mouth="O", look=(math.sin(t * 2.3), 0.15 * math.sin(t * 3)),
               blink=blink(t, 0.2, 1.3))
        d = ImageDraw.Draw(lay, "RGBA")
        bp.car_cab(d, cam.T, k, cx, cy, s=1.45, part="front")
        flatten(fr, lay, tint=STORM, shadow=0.0)
        rain(fr, t, 1.0, 0.4)
        vignette(fr, 0.3)
        return fr, dict(sfx=[(t0 + 0.05, "gasp")])
    return shot_side(t)


def shot_side(t):
    """Side-on wide of the whole deck rolling like a ribbon (cars bobbing), pushing in; the 1940 / Tacoma Narrows tag."""
    cam = cam_keys(t, [(T["still"] + 1.35, 768, 1500, 1500, "lin"), (T["tow"], 768, 1520, 1050, "io")])
    fr = bg("P_deck_side", cam)
    y0 = cam.S((0, DECK_SIDE_Y - 40))[1]; y1 = cam.S((0, DECK_SIDE_Y + 40))[1]
    fr = bp.band_warp(fr, y0, y1, 22, t, wavelength=330, speed=2.2, feather=60)
    lay, d = layer()
    k = cam.k
    for i, (cx_, col) in enumerate(((560, (226, 70, 56)), (900, (240, 190, 60)), (1100, (70, 130, 200)))):
        xx = cx_ + 40 * math.sin(t * 0.8 + i)
        yy = DECK_SIDE_Y - 8 - 18 * math.sin(xx * 2 * math.pi / 330 - t * 2.2 * math.pi)
        stp.car_side(ImageDraw.Draw(lay, "RGBA"), cam.T, k, xx, yy, s=0.14, col=col, facing=1 if i % 2 else -1)
    flatten(fr, lay, tint=STORM, shadow=0.0)
    rain(fr, t, 0.8, 0.5)
    vignette(fr, 0.3)
    if t >= T["year"]:
        tag(fr, "TACOMA NARROWS · 1940", y=1480)
    return fr, dict(sfx=[(T["still"] + 1.35, "whoosh")])


def shot_establish(t):
    """~3 s: tilt up the grey tower; the flag snaps straight and the anemometer reaches 42 on 'forty-two'."""
    t0, t1 = T["tow"], T["slams"] - 0.4
    cam = cam_keys(t, [(t0, 768, 1850, 1300, "lin"), (T["fortytwo"] + 0.2, 768, 1130, 1150, "io"), (t1, 768, 1100, 1120, "lin")])
    fr = bg("P_tower_wide", cam, shake=shake_xy(t, 2.5 + 3 * seg(t, t0, T["fortytwo"])))
    y0 = cam.S((0, 1560))[1] - 30; y1 = cam.S((0, 1660))[1] + 30
    fr = bp.band_warp(fr, y0, y1, 6, t, wavelength=500, speed=2.0, feather=50)
    rd = seg(t, T["wind"] + 0.1, T["fortytwo"] + 0.3)
    # replace the painted drooping flag with a code flag that snaps straight as the wind rises
    a0 = cam.S((760, 380)); a1 = cam.S((960, 470)); s0 = cam.S((550, 380))
    sx0, sy0, sx1, sy1 = int(a0[0]), int(a0[1]), int(a1[0]), int(a1[1])
    patch = fr.crop((int(s0[0]), sy0, int(s0[0]) + (sx1 - sx0), sy1))
    pm = Image.new("L", patch.size, 0); ImageDraw.Draw(pm).rectangle((6, 6, patch.width - 6, patch.height - 6), fill=255)
    fr.paste(patch, (sx0, sy0), pm.filter(ImageFilter.GaussianBlur(5)))
    lay, d = layer()
    k = cam.k
    ang = math.radians(lerp(70, 4, rd) + 6 * math.sin(t * 17) * (0.3 + rd))
    L = 200
    tip = (762 + L * math.cos(ang), 350 + L * math.sin(ang))
    flap = 18 * math.sin(t * 22) * rd
    pp._poly(d, cam.T, [(762, 345), tip, (tip[0] - 20, tip[1] + 60 + flap), (762, 410)], (236, 232, 222), k, ow=5)
    bp.anemometer(d, cam.T, k, 480, 1640, s=1.2, t=t, reading=rd)
    flatten(fr, lay, tint=STORM, shadow=0.25)
    dd = ImageDraw.Draw(fr, "RGBA")
    for i in range(14):                                                          # gusts streaking across
        u = (t * 0.9 + h01(i, 2)) % 1.0
        x = -200 + u * (OW + 400); y = OH * (0.12 + 0.8 * h01(i, 3))
        dd.line([(x, y), (x + 220 * (0.6 + rd), y - 6)], fill=(235, 242, 250, 90), width=4)
    rain(fr, t, 0.7, 0.6)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(T["fortytwo"] + 0.3, "tick")])


def shot_slam(t):
    """The car slams into the kerb (thud, dust), he is flung out through the roof and lands on his belly: time to crawl."""
    t0, tc = T["slams"], T["crawl"] - 0.1
    cam = cam_keys(t, [(t0, 760, 1950, 1250, "lin"), (T["kerb"], 640, 2100, 1050, "io"), (tc, 640, 2100, 1000, "lin")])
    hit = T["kerb"] - 0.05
    fr = bg("P_deck_road", cam, shake=shake_xy(t, 22 * math.exp(-4 * (t - hit)) if t > hit else 4))
    amp = 36 * (1 - seg(t, t0, hit))
    if amp > 1:
        fr = bp.roll_warp(fr, t, amp=amp, wavelength=460, speed=900, horizon_fade=OH * 0.45)
    lay, d = layer()
    k = cam.k
    sl = seg(t, t0, hit, "in")
    cx = lerp(900, 430, sl); cy = ROAD_Y - 14 * math.sin(t * 7) * (1 - sl)
    tilt = lerp(0, -10, sl) + (-12 * math.exp(-5 * (t - hit)) if t > hit else 0)
    out = seg(t, T["climb"] - 0.15, T["climb"] + 0.5, "snap")
    land = seg(t, T["climb"] + 0.5, T["crawl"] - 0.1, "in")
    bp.car_cab(d, cam.T, k, cx, cy, s=1.45, tilt=tilt, part="back")
    if t < T["climb"] - 0.15:
        driver(lay, cam, cx, cy, tilt + (-25 * math.exp(-6 * (t - hit)) if t > hit else 0), t, lean=lerp(-4, 20, sl),
               face="shock", mouth="scream", look=(1, 0.1), blink=0)
        d = ImageDraw.Draw(lay, "RGBA")
        bp.car_cab(d, cam.T, k, cx, cy, s=1.45, tilt=tilt, part="front")
    else:
        d = ImageDraw.Draw(lay, "RGBA")
        bp.car_cab(d, cam.T, k, cx, cy, s=1.45, tilt=tilt, part="front")
        ox, oy = cx - 26, cy - 165
        ex = lerp(ox, cx + 330, out)
        ey = lerp(oy, ROAD_Y - 150 * 0.5, land) - 420 * math.sin(math.pi * min(1, out)) * (1 - land)
        f1, f2 = flail(t, 0.8)
        hero = base(x=ex, y=ey, facing=1, rot=lerp(0, 190, out) if land < 0.5 else 78, hf=f1, hb=f2,
                    face="shock", mouth="scream", look=(1, 0.3), open_f=True, ff=(40, 190), fb=(-40, 160), blink=0, style=HERO)
        if land >= 0.5:
            hero = crawl_pose(t, ex, ROAD_Y + 6, 0.5, face="scared")
        rig.draw(lay, hero, cam.T, 0.5, cam.k, t)
    if t > hit:
        stp.dust(lay, cam, cx - 330, ROAD_Y - 40, 120 + 220 * (t - hit), 0.8 * math.exp(-1.6 * (t - hit)), col=(190, 190, 195))
    flatten(fr, lay, tint=STORM, shadow=0.0)
    rain(fr, t, 1.0, 0.4)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(hit, "slam"), (T["climb"] - 0.12, "clink"), (T["climb"] + 0.5, "thud")])


def shot_crawl(t):
    """Crawling along the wet kerb toward the far tower, small ahead of the lens; chevrons and a sign count the distance."""
    t0, t1 = T["crawl"], T["onesid"]
    u = seg(t, t0, t1, "lin")
    cam = Cam(768, lerp(2050, 1900, u), lerp(1000, 900, u))
    fr = bg("P_kerb_crawl", cam, shake=shake_xy(t, 3))
    lay, d = layer()
    y = lerp(2560, 1560, u ** 0.8)
    s_ = lerp(1.0, 0.36, u ** 0.8)
    x = lerp(690, 760, u)
    q = crawl_pose(t, x, y, s_)
    rig.draw(lay, q, cam.T, s_, cam.k, t)
    flatten(fr, lay, tint=STORM, shadow=0.35)
    rain(fr, t, 1.0, 0.35)
    if t > T["tower"] - 0.1:
        a = seg(t, T["tower"] - 0.1, T["tower"] + 0.4)
        ar = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ar)
        pt = cam.S((780, 1010))
        for j in range(3):
            yy = pt[1] + 160 + j * 44 + 8 * math.sin(t * 6 - j)
            dd.line([(pt[0] - 60, yy), (pt[0], yy - 38), (pt[0] + 60, yy)], fill=(255, 235, 90, int(220 * a)), width=12, joint="curve")
        fr.alpha_composite(ar)
        sgn = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        f = font(76); txt = "150 YARDS"
        w = f.getlength(txt) + 70
        panel_text(sgn, (OW / 2 - w / 2, 590, OW / 2 + w / 2, 700), [(txt, 76, (255, 255, 255))], bg=(30, 110, 60), border=(255, 255, 255), bw=6)
        sgn.putalpha(sgn.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(sgn)
    vignette(fr, 0.35)
    return fr, {}


def deck_ang(t):
    """Deck tilt in degrees (+ = right side down): one side lifts, then the other, up to 28 ft (about 22 degrees on screen)."""
    a, b, c = T["onesid"], T["lifts"], T["other"]
    if t < b:
        return -24 * seg(t, a, b + 0.3, "out")
    if t < c:
        return lerp(-24, 4, seg(t, b + 0.5, c - 0.1, "io"))
    return lerp(4, 26, seg(t, c, T["feet"], "io")) + 5 * math.sin(t * 5) * seg(t, T["feet"], T["gertie"])


def shot_twist(t):
    """Side-on... end-on: the deck heaves one edge high, then the other; he clings and slides, a lamp swings, glass flies."""
    t0 = T["onesid"]
    cam = Cam(768, 1900, 1280)
    sh = shake_xy(t, 6 + 6 * math.sin(t * 3))
    fr = bg("P_cables", cam, shake=sh)
    fr = bp.shake_rows(fr, t, amp=5, y0=0, y1=1500)
    lay, d = layer()
    k = cam.k
    ang = deck_ang(t)
    cx, cy, w = 768, 2180, 1500
    bp.deck_section(d, cam.T, k, cx, cy, ang, w=w, th=90)
    # the street lamp at the left edge
    lb = bp.deck_xy(cx, cy, ang, -0.88, w, 90, 14)
    swing = 25 * math.sin(t * 6) * (1 if t > T["lifts"] else 0.3)
    tip = bp.street_lamp(d, cam.T, k, lb, ang * 0.4 + swing * 0.3, h=520, swing=swing)
    # he slides along the slab (clinging low on the high side)
    u = -0.1 + 0.55 * math.sin((t - t0) * 0.9) + 0.0
    hx, hy = put_on_deck(cx, cy, ang, u, 0.9, w=w, th=90, up=10)
    f1, f2 = flail(t, 0.5)
    hero = crawl_pose(t, bp.deck_xy(cx, cy, ang, u, w, 90, 10)[0], bp.deck_xy(cx, cy, ang, u, w, 90, 10)[1], 0.9, face="shock", rot=78 + ang,
                      mouth="scream", look=(1, 0.3), ff=(30 + 30 * math.sin(t * 9), 205), blink=0)
    hero["y"] = bp.deck_xy(cx, cy, ang, u, w, 90, 10)[1] - 150 * 0.9 * math.cos(math.radians(ang))
    rig.draw(lay, hero, cam.T, 0.9, cam.k, t)
    d = ImageDraw.Draw(lay, "RGBA")
    # 28 ft marker: a measuring bracket by the high edge
    hi = -1 if ang < 0 else 1
    if t > T["feet"] - 0.4:
        a = seg(t, T["feet"] - 0.4, T["feet"] + 0.2)
        e = bp.deck_xy(cx, cy, ang, -1 if ang < 0 else 1, w, 90, 0)
        lo = (e[0] + (60 if hi < 0 else -60), e[1] + 0)
        top = (lo[0], lo[1] - 260)
        d.line([cam.T(lo), cam.T(top)], fill=(255, 235, 90, int(255 * a)), width=max(3, int(10 * k)))
        for p in (lo, top):
            d.line([cam.T((p[0] - 40, p[1])), cam.T((p[0] + 40, p[1]))], fill=(255, 235, 90, int(255 * a)), width=max(3, int(10 * k)))
    if t > T["other"] + 0.25:                                                     # glass from the lamp
        uu = t - T["other"] - 0.25
        for i in range(9):
            gx = tip[0] + 30 * (h01(i, 1) - 0.5) * 8 * uu + 20
            gy = tip[1] + 560 * uu * uu + 60 * uu * h01(i, 2)
            pp._poly(d, cam.T, [(gx, gy), (gx + 22, gy + 8), (gx + 6, gy + 26)], (210, 236, 250), k, ow=2)
    flatten(fr, lay, tint=STORM, shadow=0.3)
    if t > T["feet"] - 0.4:
        a = seg(t, T["feet"] - 0.4, T["feet"] + 0.2)
        f = font(64)
        e = bp.deck_xy(cx, cy, ang, -1 if ang < 0 else 1, w, 90, 0)
        pos = cam.S(((e[0] + (60 if hi < 0 else -60)), e[1] - 130))
        dd = ImageDraw.Draw(fr, "RGBA")
        dd.text((pos[0] + (150 if hi < 0 else -150), pos[1]), "28 FT", font=f, fill=(255, 235, 90, int(255 * a)), anchor="mm", stroke_width=6, stroke_fill=INK)
    rain(fr, t, 1.0, 0.5)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(T["lifts"] - 0.5, "rumble2"), (T["other"] + 0.25, "clink"), (T["other"] - 0.1, "whoosh")])


def shot_gertie(t):
    """'They call it Galloping Gertie': the plaque pops up fully in frame while a stalled driver gapes and he crawls by, waving politely."""
    t0 = T["plaque"]
    cam = Cam(640, 2150, 1000)
    fr = bg("P_deck_road", cam, shake=shake_xy(t, 3))
    fr = bp.roll_warp(fr, t, amp=14, wavelength=500, speed=600, horizon_fade=OH * 0.5)
    lay, d = layer()
    k = cam.k
    sx = 250
    nv = seg(t, t0 + 0.6, t0 + 1.8, "in")
    drv = base(x=sx, y=ROAD_Y - rig.HIP_H * 0.8, facing=1, style=adult_style(2), face="shock", mouth="O", look=(1, 0.1), lean=-6,
               hf=(110, -200), hb=(80, -210), open_f=True, blink=blink(t, 0.4), rot=3 * math.sin(t * 5))
    rig.draw(lay, drv, cam.T, 0.8, cam.k, t)
    d = ImageDraw.Draw(lay, "RGBA")
    pop = seg(t, t0 + 0.05, t0 + 0.45, "snap")
    if pop > 0.02:
        bp.sign_board(d, cam.T, k, 640, ROAD_Y - 270 + 250 * (1 - pop), 620, 150, "GALLOPING GERTIE", size=46)
    hx = lerp(150, 1180, seg(t, t0 - 0.1, T["deck"] + 0.3, "lin"))
    wave = 40 * math.sin(t * 9)
    q = crawl_pose(t, hx, ROAD_Y + 110, 0.8, face="happy", hb=(-10, -420 + wave), look=(1, 0))
    rig.draw(lay, q, cam.T, 0.8, cam.k, t)
    d = ImageDraw.Draw(lay, "RGBA")
    nx = lerp(1300, -100, nv); ny = 1950 + 80 * math.sin(nv * 9)
    bp.newspaper(d, cam.T, k, nx, ny, ang=nv * 900, s=1.2)
    flatten(fr, lay, tint=STORM, shadow=0.3)
    rain(fr, t, 1.0, 0.6)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(t0 + 0.1, "whoosh"), (t0 + 0.2, "tick")])


def shot_cables(t):
    """The deck is long, shallow and weak: cables thrum, then the underside with a feathered ghost deep truss and the hero in it (~1.8 s)."""
    t0, t1 = T["deck"], T["under"]
    if t < t1:
        u = seg(t, t0, t1, "lin")
        cam = Cam(768, lerp(1500, 2000, u), 1200)
        fr = bg("P_cables", cam)
        fr = bp.shake_rows(fr, t, amp=14, y0=0, y1=OH, freq=26)
        lay, d = layer()
        wind_a = [(cam.x0 + 100, cam.cy + (i - 3) * 240) for i in range(7)]
        bp.wind_arrows(d, cam.T, cam.k, wind_a, 500, t, bend=0.2)
        flatten(fr, lay, tint=STORM, shadow=0)
        rain(fr, t, 0.8, 0.6)
        vignette(fr, 0.4)
        return fr, dict(sfx=[(t0 + 0.1, "whoosh")])
    cam = Cam(768, 1050, 1250)
    fr = bg("P_underside", cam, shake=shake_xy(t, 3))
    fr = bp.band_warp(fr, 0, OH * 0.9, 16, t, wavelength=700, speed=2.6, feather=200)
    gh = seg(t, t1 + 0.25, t1 + 0.8)
    if gh > 0:                                                                    # ghost deep truss beside the thin girder, feathered
        fr.alpha_composite(bp.truss_ghost(fr.size, gh))
    lay, d = layer()
    k = cam.k
    if gh > 0:                                                                    # the hero clings to the thin girder in front of it
        q = base(x=768 + 8 * math.sin(t * 7), y=1180, facing=1, rot=4 * math.sin(t * 6), lean=-6, face="shock", mouth="O", look=(0.6, -0.4),
                 hf=(110, -230), hb=(60, -240), open_f=True, ff=(30, 212), fb=(-26, 212), blink=blink(t, 0.3), style=HERO)
        rig.draw(lay, q, cam.T, 0.62, cam.k, t)
    flatten(fr, lay, tint=STORM, shadow=0.25)
    rain(fr, t, 0.6, 0.5)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(T["weak"] - 0.1, "whoosh")])


def shot_swing(t, variant=0):
    """Once it twists, that motion changes how the wind pushes it, each swing feeds the next: wind arrows bend and grow as the deck
    twists. variant 0: wide, slow push; variant 1: a different angle (tight, low, from the right) with the swings growing."""
    t0, t1 = (T["sw1"], T["sw2"]) if variant == 0 else (T["sw2"], T["kidgag"])
    A = lerp(6, 18, seg(t, T["sw1"], T["sw2"], "lin")) if variant == 0 else lerp(18, 34, seg(t, t0, t1, "lin"))
    ang = A * math.sin((t - T["sw1"]) * 2.6)
    if variant == 0:
        cam = cam_keys(t, [(t0, 768, 1850, 1450, "lin"), (t1, 800, 1900, 1100, "io")])
    else:
        cam = cam_keys(t, [(t0, 1050, 2150, 900, "lin"), (t1, 880, 2060, 1050, "io")])
    fr = bg("P_cables", cam, shake=shake_xy(t, 2 + 4 * seg(t, T["sw1"], T["kidgag"])))
    lay, d = layer()
    k = cam.k
    cx, cy, w = 768, 2180, 1500
    bp.deck_section(d, cam.T, k, cx, cy, ang, w=w, th=90)
    u = -0.5 if variant == 0 else 0.35
    hx, hy = bp.deck_xy(cx, cy, ang, u, w, 90, 0)
    hero = base(x=hx + 30 * math.sin(math.radians(ang)) - 6, y=hy - rig.HIP_H * 0.9 * math.cos(math.radians(ang)), facing=1 if variant == 0 else -1,
                rot=ang * 0.6, lean=-6, hf=(150, -170), hb=(110, -190), face="worried" if variant == 0 else "shock", look=(1, -0.2), open_f=True,
                ff=(30, 212), fb=(-26, 212), blink=blink(t, 0.3), style=HERO)
    rig.draw(lay, hero, cam.T, 0.9, cam.k, t)
    d = ImageDraw.Draw(lay, "RGBA")
    bend = abs(ang) / 30.0
    lo = seg(t, T["sw1"] + 1.1, T["sw1"] + 1.7)
    ys = [1250 + 150 * i for i in range(5)]
    bp.wind_arrows(d, cam.T, k, [(120, y) for y in ys], 620 + 300 * bend, t, bend=bend * 0.5 * lo, thick=0.8 + 0.8 * bend)
    if variant == 1:                                                              # the next swing: a second, bigger arrow loop above, feeding in
        bp.wind_arrows(d, cam.T, k, [(120, 1000 + 120 * i) for i in range(3)], 900, t * 1.4, bend=0.8, thick=1.5)
    flatten(fr, lay, tint=STORM, shadow=0.3)
    if variant == 0:
        gh = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); gd = ImageDraw.Draw(gh, "RGBA")
        sx, sy = bp.swing_set(gd, cam.T, k, 1050, 760, L=560, ang=A * 1.8 * math.sin((t - T["sw1"]) * 2.6 - 0.6), w=380)
        kid = base(x=sx, y=sy - rig.HIP_H * 0.6 + 4, facing=-1, rot=0, style=props.kid_style(3), face="happy", look=(-1, 0), hf=(120, -160), hb=(90, -170),
                   ff=(-100, 150), fb=(-70, 160), open_f=True, blink=0)
        rig.draw(gh, kid, cam.T, 0.6, cam.k, t)
        gh = gh.resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
        gh.putalpha(gh.getchannel("A").point(lambda v: int(v * 0.62)))
        fr.alpha_composite(gh)
    rain(fr, t, 0.8, 0.6)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(t0 + 0.2, "whoosh")])


def shot_swing2(t):
    return shot_swing(t, 1)


def shot_kid(t):
    """'A swing that pushes itself' (35.1-37.5): a cartoon kid hauls himself higher by pulling on his own seat while the deadpan hero watches."""
    t0 = T["kidgag"]
    cam = Cam(900, 2100, 1250)
    fr = bg("P_shore", cam)
    lay, d = layer()
    k = cam.k
    A = 16 * ease((t - t0) / 0.6, "out") + 34 * seg(t, T["swing"], T["swing"] + 1.0, "out")
    ang = A * math.sin((t - t0) * 4.2)
    sx, sy = bp.swing_set(d, cam.T, k, 800, 1250, L=640, ang=ang, w=330)
    grip = 40 * math.sin((t - t0) * 4.2 + 1.2)
    kid = base(x=sx, y=sy - rig.HIP_H * 0.8 + 6, facing=-1, rot=ang * 0.5, face="happy", look=(-1, 0), lean=-10 + 8 * math.sin((t - t0) * 4.2),
               hf=(60, 130), hb=(50, 130 + grip * 0.5), ff=(-120, 120), fb=(-90, 140), open_f=True, blink=0, style=props.kid_style(3))
    rig.draw(lay, kid, cam.T, 0.8, cam.k, t)
    hero = base(x=1220, y=2440, facing=-1, rot=0, lean=-3, face="annoyed", look=(-1, -0.1), blink=blink(t, 0.6), hf=(60, 100), hb=(-40, 120), style=HERO_TORN,
                ff=(40, 212), fb=(-30, 212))
    rig.draw(lay, hero, cam.T, 0.62, cam.k, t)
    flatten(fr, lay, tint=STORM, shadow=0.3)
    rain(fr, t, 0.8, 0.5)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(T["swing"] + 0.1, "whoosh")])


def shot_collapse(t):
    """37.5-43.5 from the shore: the clock says 11:02, the deck thrashes, cables snap and whip, the 600 ft section tears free and falls
    with a car on it; hard-edged spray bursts on impact."""
    t0 = T["coll"]
    fall = seg(t, T["tears"], T["narrows2"] - 0.6, "in")
    cam = cam_keys(t, [(t0, 700, 1560, 1250, "lin"), (T["tears"], 640, 1520, 1020, "io"), (T["narrows2"] + 1.0, 640, 1560, 1000, "io")])
    sh = 30 * math.exp(-3 * (t - T["narrows2"] + 0.6)) if t > T["narrows2"] - 0.6 else 3 + 6 * seg(t, t0, T["tears"])
    fr = bg("P_shore", cam, shake=shake_xy(t, sh))
    px, py, spanw = 590, 1346, 540
    stress = seg(t, t0, T["tears"], "lin")
    if fall < 0.02:                                                               # the real deck twists harder and harder before it goes
        y0_ = cam.S((0, py - 90))[1]; y1_ = cam.S((0, py + 70))[1]
        fr = bp.band_warp(fr, y0_, y1_, 5 + 36 * stress, t, wavelength=260, speed=3.0, feather=40)
    else:                                                                         # the deck leaves its gap: patch with the sky above
        x0_, y0_ = cam.S((px - spanw / 2 + 10, py - 40)); x1_, y1_ = cam.S((px + spanw / 2 - 10, py + 40))
        x0_, y0_, x1_, y1_ = int(x0_), int(y0_), int(x1_), int(y1_)
        hh = y1_ - y0_
        src = fr.crop((x0_, y0_ - hh - 6, x1_, y1_ - hh - 6))
        m = Image.new("L", src.size, 0); ImageDraw.Draw(m).rectangle((10, 10, src.width - 10, src.height - 10), fill=255)
        fr.paste(src, (x0_, y0_), m.filter(ImageFilter.GaussianBlur(8)))
    lay, d = layer()
    k = cam.k
    if t > T["eleven"] + 0.3:                                                     # cables snap and whip from the stressed span
        pw = 0.5 + 0.7 * stress if fall < 0.02 else 1.4
        for sgn in (-1, 1):
            bp.cable_whip(d, cam.T, k, px + sgn * spanw / 2, py - 20, t, sgn=-sgn, power=pw, length=300)
    if fall > 0:
        ang = 70 * fall ** 1.5
        cx_, cy_ = px, py + 150 * fall * fall
        bp.deck_section(d, cam.T, k, cx_, cy_, ang, w=spanw, th=22, rails=False)
        car = bp.deck_xy(cx_, cy_, ang, 0.1, spanw, 22, 6)
        stp.car_side(d, cam.T, k, car[0], car[1], s=0.1, col=(226, 70, 56), facing=1, tilt=ang)
    # the shop clock in the foreground, 11:02 fully in frame, shaking with the ground
    stp.street_clock(d, cam.T, k, 320, 2330, hours=11 + 2 / 60.0, s=1.35)
    hero = base(x=1010, y=2330 - 130, facing=-1, rot=0, lean=-4 - 6 * stress, style=HERO_TORN, face="shock", mouth="O" if t < T["tears"] else "scream",
                look=(-1, -0.3), ff=(-60, 150), fb=(-110, 180), hf=(-40, -230), hb=(-90, -210), blink=0, open_f=True)
    rig.draw(lay, hero, cam.T, 1.0, cam.k, t)
    flatten(fr, lay, tint=STORM, shadow=0.2)
    u = (t - (T["narrows2"] - 0.6)) / 1.3
    if u > 0:
        l2, _ = layer()
        bp.spray_burst(l2, cam, px, 1475, u, s=0.8)
        fr.alpha_composite(l2.resize((OW, OH), Image.LANCZOS))
    if t > T["narrows2"] - 0.6:
        fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, int(110 * math.exp(-9 * (t - T["narrows2"] + 0.6))))))
    rain(fr, t, 0.6, 0.5)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(t0, "rumble2"), (T["eleven"] + 0.3, "clink"), (T["tears"], "impact"), (T["narrows2"] - 0.6, "splash_big")])


def shot_sink(t):
    """43.5-46.4 underwater, looking up: his car sinks in a column of bubbles with deck chunks (no cutaway)."""
    t0, t1 = T["sink"], T["lab"]
    cam = Cam(768, 1700, 1300)
    fr = bg("P_deep_water", cam)
    fr = Image.blend(fr.convert("RGB"), Image.new("RGB", fr.size, (8, 60, 82)), 0.82).convert("RGBA")
    gr = Image.new("L", (1, OH)); gr.putdata([int(210 * (y / OH)) for y in range(OH)])
    dk = Image.new("RGBA", fr.size, (2, 18, 30, 255)); dk.putalpha(gr.resize(fr.size))
    fr.alpha_composite(dk)
    lay, d = layer()
    k = cam.k
    for i in range(5):                                                            # light shafts from the surface
        x0 = 100 + 280 * i + 30 * math.sin(t * 0.7 + i)
        d.polygon([cam.T((x0, 200)), cam.T((x0 + 90, 200)), cam.T((x0 + 520, 3300)), cam.T((x0 + 160, 3300))], fill=(150, 235, 235, 26))
    u = seg(t, t0, t1, "io")
    cy_ = lerp(900, 2100, u); tilt = lerp(-8, -52, u)
    pp_d = ImageDraw.Draw(lay, "RGBA")
    rp.car_side2(pp_d, cam.T, k, 768 + 30 * math.sin(t * 1.4), cy_, s=1.8, tilt=tilt, facing=1)
    for i in range(7):                                                            # deck chunks sinking too
        gx = 220 + 160 * i + 40 * math.sin(i + t); gy = ((t - t0) * 320 * (0.6 + h01(i, 1)) + 200 * h01(i, 2)) % 2200 + 100
        pp._poly(pp_d, cam.T, [(gx, gy), (gx + 90, gy + 12), (gx + 70, gy + 40), (gx - 6, gy + 30)], (90, 96, 106), k, ow=4)
    sp.bubbles(pp_d, cam, 768, cy_ - 80, t, t0, n=40, spread=300, rise=900)
    flatten(fr, lay, tint=(0.55, 0.85, 0.9), shadow=0.0)
    vignette(fr, 0.5, (2, 14, 26))
    return fr, dict(sfx=[(t0, "splash"), (t0 + 0.15, "bubbles")])


def shot_lab(t):
    """Engineers now test bridges in wind tunnels: a model bridge in front of a fan twists; the engineer wags his pencil at us."""
    t0, t1 = T["lab"], T["pay"]
    cam = cam_keys(t, [(t0, 800, 1850, 1450, "lin"), (t1, 900, 1750, 1000, "io")])
    fr = bg("P_tunnel_lab", cam)
    lay, d = layer()
    k = cam.k
    fan_on = seg(t, T["engineers"] - 0.3, T["engineers"] + 0.4)
    tw = 24 * fan_on * math.sin((t - t0) * 7) * (0.4 + 0.6 * seg(t, T["engineers"], T["tunnels"], "lin"))
    bp.toy_bridge(d, cam.T, k, 1030, 1690, s=0.95, twist=tw, t=t)
    bp.tunnel_fan_streaks(d, cam.T, k, 620, 1480, t * fan_on, n=8, length=330) if fan_on > 0 else None
    # the engineer in front of the bench, pencil wagging at the lens
    wag = 40 * math.sin(t * 11) * seg(t, T["tunnels"], T["tunnels"] + 0.3)
    eng = base(x=1290, y=2160, facing=-1, style=adult_style(1, coat=(246, 246, 250)), face="smug" if t > T["tunnels"] else "neutral", look=(-1, 0.1), lean=4,
               hf=(120, -150 + wag * 0.4), hb=(40, 40), ff=(20, 212), fb=(-26, 212), open_f=True, blink=blink(t, 0.7))
    rig.draw(lay, eng, cam.T, 1.1, cam.k, t)
    hp = rig.world_point(live(eng), 1.1, (120, -150 + wag * 0.4))
    d = ImageDraw.Draw(lay, "RGBA")
    d.line([cam.T((hp[0] - 8, hp[1] + 50)), cam.T((hp[0] + 30, hp[1] - 90 + wag))], fill=(240, 190, 40, 255), width=max(3, int(11 * k)))
    flatten(fr, lay, tint=WARM, shadow=0.3)
    vignette(fr, 0.3, (20, 12, 6))
    return fr, dict(sfx=[(T["engineers"] - 0.2, "whoosh"), (T["tunnels"], "tick")])


def shot_payoff(t):
    """Gertie's lesson: wrapped in a foil blanket on the shore, he watches a paper flag lift in a tiny puff, then a toy bridge on a rock
    twist itself apart in the same breath of wind; deadpan to us."""
    t0, tp, tb = T["pay"], T["thewind"], T["strong"]
    cam = cam_keys(t, [(t0, 800, 2000, 1500, "lin"), (tp, 760, 2100, 1250, "io"), (tb + 0.3, 640, 2200, 1060, "io"), (DUR, 640, 2200, 1020, "lin")])
    fr = bg("P_shore", cam, shake=shake_xy(t, 1.2))
    lay, d = layer()
    k = cam.k
    gy = 2300
    puff = seg(t, tp - 0.2, tp + 0.5) * (1 - seg(t, tb + 0.4, tb + 1.2))
    bp.sign_board(d, cam.T, k, 330, gy + 60, 300, 120, "GERTIE", size=60)
    bp.paper_flag(d, cam.T, k, 1110, gy + 50, s=1.5, lift=puff, t=t)
    wob = 4 + 32 * seg(t, T["strong"] - 0.9, tb) * (math.sin(t * 8))
    gone = seg(t, tb - 0.1, tb + 0.6, "in")
    bp.toy_bridge(d, cam.T, k, 700, gy + 40, s=1.1, twist=wob, t=t)
    if gone > 0:                                                                  # the toy deck lets go and plops down the rocks
        bd = ImageDraw.Draw(lay, "RGBA")
        pp._poly(bd, cam.T, [(720 - 190 + 90 * gone, gy - 30 + 260 * gone * gone), (720 + 190 + 90 * gone, gy - 6 + 260 * gone * gone),
                              (720 + 190 + 90 * gone, gy + 8 + 260 * gone * gone), (720 - 190 + 90 * gone, gy - 16 + 260 * gone * gone)], (200, 200, 210), k, ow=4)
    point = seg(t, tp + 0.3, tp + 0.7)
    shrug = seg(t, tb + 0.5, tb + 0.7)
    hero = base(x=1000, y=gy - 130, facing=-1, rot=0, lean=-6 + 6 * point, style=HERO_TORN,
                face="annoyed" if point < 0.5 else "smug" if shrug < 0.5 else "annoyed", look=(-1, 0.1) if shrug < 0.5 else (0.3, 0.0),
                ff=(-60, 150), fb=(-110, 180), hf=(lerp(60, -300, point) * 1, lerp(60, -90, point) - 40 * shrug), hb=(40, 60), blink=blink(t, 0.5), open_f=True)
    neck = rig.world_point(live(hero), 1.0, rig.solve(live(hero))["N"]); neck = (neck[0], neck[1] + 50)
    sp.foil_blanket(d, cam.T, k, neck, s=1.0, t=t, part="back", facing=-1)
    rig.draw(lay, hero, cam.T, 1.0, cam.k, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.foil_blanket(d, cam.T, k, neck, s=1.0, t=t, part="front", facing=-1)
    bp.wind_arrows(d, cam.T, k, [(1000 - 700, gy - 120 - 60 * i) for i in range(2)], 360, t, thick=0.5) if puff > 0.05 else None
    flatten(fr, lay, tint=STORM, shadow=0.3)
    rain(fr, t, 0.5, 0.3)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(tp + 0.3, "whoosh"), (tb + 0.5, "thud")])


SHOTS = [
    (0, shot_hook), (T["still"], shot_still), (T["year"], shot_side), (T["tow"], shot_establish), (T["slams"] - 0.4, shot_slam), (T["crawl"], shot_crawl),
    (T["onesid"], shot_twist), (T["plaque"], shot_gertie), (T["deck"], shot_cables), (T["sw1"], shot_swing), (T["sw2"], shot_swing2),
    (T["kidgag"], shot_kid), (T["coll"], shot_collapse), (T["sink"], shot_sink), (T["lab"], shot_lab), (T["pay"], shot_payoff),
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
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (8, 10, 22)), GRAIN[1]), 0.35)
    return Image.blend(img, ImageChops.overlay(img, GRAIN[0]), 0.5)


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


SFX_MAP = {"whoosh": [("whoosh", {})], "splash": [("splash", {})], "splash_big": [("splash_big", {})], "bubbles": [("bubbles", {})],
           "gasp": [("gasp", {})], "tick": [("click", {"gain": 0.35})], "thud": [("thud", {"strength": 0.8})], "clink": [("clink", {})],
           "impact": [("impact", {"strength": 1.0}), ("rumble", {"dur": 2.2})], "rumble2": [("rumble", {"dur": 2.4, "gain": 0.8})],
           "slam": [("impact", {"strength": 0.8}), ("crash", {"who": "car", "strength": 0.8})]}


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
    beds = [[0, "storm"], [T["lab"], "room"], [T["pay"], "storm"]]
    cues = [[0, "tense"], [T["year"], "mystery"], [T["slams"], "tense"], [T["tears"] - 0.1, "hit"], [T["sink"], "mystery"],
            [T["lab"], "playful"], [T["end"] + 0.4, "stop"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0.6, "beds": beds, "music": {"bpm": 84, "cues": cues}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "bridge.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "bridge.mp4", OUT / "bridge_sub.mp4", "--start", "8.0")
    os.replace(OUT / "bridge_sub.mp4", OUT / "bridge.mp4")
    print("done", OUT / "bridge.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
