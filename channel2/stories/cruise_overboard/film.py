""""What would happen if you fell off a cruise ship at night?" (Channel 2, episode 3, 2026-12-07)

python3 channel2/stories/cruise_overboard/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md (approved by the user 2026-12-07). Same method as the plane baseline:
painted plates (plates/, free CPU generator) + the cut-out hero and props drawn in code (channel2/puppet, sea_props),
every cut anchored to the words of Joey's take (at("phrase")). Water = code layers in front of / behind the puppets.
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
from props import h01, panel_text, font, shade                      # noqa: E402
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
    within=at("Within minutes"), vanish=at("vanish"), would1=at("Would you survive"), hit=at("You hit the water"),
    speed=at("highway speed"), knock=at("That can knock"), ifcold=at("If the seas cold"), gasp=at("gasp"), cant=at("cant stop"),
    shock=at("Thats cold shock"), floatb=at("Float on your back"), passes=at("It passes"), shipnot=at("The ship hasnt"),
    every=at("Every minute"), half=at("half a kilometre"), away=at("further away"), scream=at("You scream"),
    nobody=at("Nobody hears"), often=at("Often nobody saw"), fall=at("you fall"), missed=at("You might not"), hours=at("for hours"),
    ifsee=at("If someone sees"), mob=at("Man overboard"), buoy=at("A lifebuoy"), light=at("light goes over"), goes=at("goes over"),
    loops=at("the ship loops"), search=at("searchlights"), sweep=at("sweep the waves"),
    would2=at("Would you survive", after=40), depends=at("It depends"), fast=at("how fast"), warm=at("how warm"),
    afloat=at("if you stay"), inwarm=at("In warm water"), found=at("was found"), fifteen=at("fifteen hours"),
    still=at("Still"), railing=at("railing"), end=WORDS[-1]["e"],
)


# ------------------------------------------------------------------ helpers (as in the plane baseline)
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
HERO = dict(pack=False, hair_scale=1.1)                              # holiday: no backpack; otherwise unchanged
HERO_WET = dict(pack=False, hair_scale=0.92)                         # hair flattened by the sea (shot 5 on)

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


CREW = dict(pack=False, compass=False, stripes=False, hair_scale=0.85, hair_hl=False, ponytail=True,
            colors=dict(hoodie=(246, 246, 248), hoodie_dk=(210, 212, 220), pants=(28, 36, 70), pants_dk=(20, 26, 52),
                        skin=(190, 130, 90), skin_dk=(165, 110, 76), hair=(30, 22, 18), boot=(30, 30, 34), boot_dk=(20, 20, 24)))
OFFICER = dict(CREW, ponytail=False, pilot_cap=((246, 246, 248), (230, 190, 60)),
               colors=dict(CREW["colors"], skin=(246, 214, 184), skin_dk=(220, 188, 160), hair=(120, 70, 30)))
RESCUER = dict(CREW, ponytail=False, colors=dict(CREW["colors"], hoodie=(240, 120, 40), hoodie_dk=(200, 90, 30), pants=(240, 120, 40),
                                                 pants_dk=(200, 90, 30), skin=(222, 170, 126), skin_dk=(196, 146, 104)))


def swim_pose(t, x, surf, s, **kw):
    """Treading water: hip below the surface, hands sculling at the surface, a gentle bob with the wave."""
    bob = 10 * math.sin(t * 2.2)
    sc = math.sin(t * 5.0)
    q = base(x=x, y=surf + 120 * s + bob, facing=1, lean=4, hf=(150 + 30 * sc, -110 - 20 * sc), hb=(-140 - 30 * sc, -100 + 20 * sc),
             ff=(40 + 50 * math.sin(t * 4), 200), fb=(-40 - 50 * math.sin(t * 4), 200), face="worried", look=(0.4, -0.1),
             style=HERO_WET, open_f=True, open_b=True)
    q.update(kw)
    q.setdefault("blink", blink(t, 0.7))
    return q


# ================================================================== shots
# plate landmarks (2x world): checked on the plates; see the sheets in the scratchpad
HULL_SEA = 2230                 # P_hull: where the sea meets the hull
SEA_HZ = 1195                   # P_sea: the horizon
SEA_NEAR = 1900                 # P_sea: a comfortable surface line for close shots


def shot_fall(t):
    """Frame 0: mid-fall against the towering lit hull, arms windmilling, his drink flying away. The camera tilts down
    the hull with him (the hook)."""
    t1 = T["within"]
    cam = cam_keys(t, [(0, 770, 1080, 1150, "lin"), (t1, 770, 1500, 1150, "lin")])
    hf, hb = flail(t, 1.2)
    y = cam.cy - 40 + 60 * math.sin(t * 1.3)
    hero = base(x=760 + 30 * math.sin(t * 1.7), y=y, facing=1, rot=-18 + 12 * math.sin(t * 2.1), lean=-10, hf=hf, hb=hb,
                ff=(90 + 60 * math.sin(t * 7), 150), fb=(-60 + 60 * math.sin(t * 7 + 2), 190), face="shock", mouth="scream",
                look=(0.2, 0.9), open_f=True, open_b=True, style=dict(HERO, hair_scale=1.3), blink=0)
    fr = bg("P_hull", cam)
    lay, d = layer()
    k = cam.k
    for i in range(14):                                                         # speed streaks rushing up past him
        x = cam.x0 + cam.vw * h01(i, 3)
        yy = cam.y0 + ((h01(i, 4) * cam.vh - t * 2600) % (cam.vh + 600)) - 300
        d.line([cam.T((x, yy)), cam.T((x, yy + 260 + 200 * h01(i, 5)))], fill=(230, 240, 255, 120), width=max(1, int(6 * k)))
    J, _ = puppet(lay, cam, hero, 1.25, t)
    d = ImageDraw.Draw(lay, "RGBA")
    cx, cy = 980 + 160 * t, y - 380 - 140 * t                                   # his cocktail sails away above him
    sp.cocktail(d, cam.T, k, cx, cy, ang=200 * t, s=1.4)
    for i in range(6):
        c = cam.T((cx - 40 + 30 * i, cy + 60 + 25 * math.sin(i + t * 4))); r = 9 * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 170, 90, 220))
    flatten(fr, lay, tint=(0.92, 0.9, 0.95), shadow=0.0)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(0.05, "whoosh"), (1.2, "whoosh")])


def shot_vanish(t):
    """Flash-forward in two beats: a wide push-in (a tiny head in a black sea, the ship's lights leaving), then on
    'Would you survive?' a close shot over the water: he waves and shouts while the ship shrinks behind him."""
    t0, t1 = T["within"], T["would1"]
    if t < t1:
        u = seg(t, t0, t1, "io")
        cam = Cam(lerp(768, 640, u), lerp(1250, 1500, u), lerp(1500, 1000, u))
        fr = bg("P_sea", cam)
        overlay(fr, (6, 10, 30), 0.25)
        lay, d = layer()
        sx = lerp(860, 1180, u)
        L = lerp(620, 300, u)
        sp.cruise_ship(d, cam.T, cam.k, sx, SEA_HZ + 6, L=L, lit=1.0, t=t)
        fr.alpha_composite(sp.ship_glow(fr.size, cam.S((sx, SEA_HZ - L * 0.1)), L * 0.9 * OW / cam.vw, 0.35))
        hero = swim_pose(t, 560, 1700, 0.42, face="scared", look=(1, -0.2), hf=(120, -260 + 30 * math.sin(t * 8)), open_f=True)
        puppet(lay, cam, hero, 0.42, t)
        d = ImageDraw.Draw(lay, "RGBA")
        sp.ripple_ring(d, cam, 560, 1700, t, rmax=120)
        sp.water_front(lay, cam, t, 1700, amp=8, alpha=225, col=(16, 34, 70), seed=1)
        flatten(fr, lay)
        vignette(fr, 0.45)
        return fr, {}
    u = seg(t, t1, T["hit"], "lin")
    cam = Cam(700, 1560 - 30 * u, 900 - 60 * u)
    fr = bg("P_sea", cam)
    overlay(fr, (6, 10, 30), 0.25 + 0.15 * u)
    lay, d = layer()
    sx = lerp(980, 1060, u)
    L = lerp(260, 110, u)
    sp.cruise_ship(d, cam.T, cam.k, sx, SEA_HZ + 6, L=L, lit=1.0 - 0.5 * u, t=t)
    fr.alpha_composite(sp.ship_glow(fr.size, cam.S((sx, SEA_HZ - L * 0.1)), L * 0.9 * OW / cam.vw, 0.3 * (1 - 0.5 * u)))
    wave = 60 * math.sin(t * 9)
    hero = swim_pose(t, 520, 1900, 1.0, face="scared" if u < 0.5 else "shock", mouth="O", look=(1, -0.5),
                     hf=(320 + wave * 0.4, -360 + wave), hb=(-170, -60), open_f=True)
    puppet(lay, cam, hero, 1.0, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.ripple_ring(d, cam, 520, 1900, t, rmax=260)
    sp.water_front(lay, cam, t, 1900, amp=16, alpha=230, col=(16, 34, 70), seed=3)
    flatten(fr, lay)
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t1 + 0.1, "breath")])


def shot_splash(t):
    """Back to the fall: down the hull at full speed, into the sea. SPLASH (the one loud hit), spray at the lens."""
    t0, ti = T["hit"], T["speed"] + 0.25
    cam = cam_keys(t, [(t0, 770, 1900, 1200, "lin"), (ti, 770, 2000, 1100, "in"), (T["knock"], 770, 2030, 1150, "out")])
    sh = shake_xy(t, 18 * max(0, 1 - (t - ti) * 1.5)) if t > ti else (0, 0)
    fr = bg("P_hull", cam, shake=sh)
    lay, d = layer()
    k = cam.k
    u = seg(t, t0, ti, "in")
    if t < ti:
        hf, hb = flail(t, 0.8)
        hy = lerp(1300, HULL_SEA - 40, u)
        hero = base(x=760, y=hy, facing=1, rot=-8, lean=-6, hf=(60, -300), hb=(-60, -300), ff=(20, 212), fb=(-20, 212),
                    face="shock", mouth="O", look=(0.2, 1), open_f=False, open_b=False, style=dict(HERO, hair_scale=1.4), blink=0)
        for i in range(10):
            x = 600 + 320 * h01(i, 9); yy = hy - 600 - 400 * h01(i, 8)
            d.line([cam.T((x, yy)), cam.T((x, yy + 420))], fill=(230, 240, 255, 140), width=max(1, int(7 * k)))
        puppet(lay, cam, hero, 1.2, t)
        d = ImageDraw.Draw(lay, "RGBA")
    sp.water_front(lay, cam, t, HULL_SEA, amp=14, alpha=120, col=(20, 50, 90), seed=2)
    sp.splash(d, cam, 760, HULL_SEA, (t - ti) / 1.1, s=1.5, seed=4)
    if t > ti:
        sp.ripple_ring(d, cam, 760, HULL_SEA + 10, t - ti, n=3, period=1.0, rmax=420)
    flatten(fr, lay, tint=(0.9, 0.9, 0.96), shadow=0.0)
    if ti <= t < ti + 0.1:
        overlay(fr, (255, 255, 255), 0.7)
    if t > ti:                                                                  # drops on the lens
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
        for i in range(9):
            a = max(0, 1 - (t - ti) * 0.9)
            x, y, r = OW * h01(i, 31), OH * h01(i, 32), 30 + 50 * h01(i, 33)
            dd.ellipse((x - r, y - r, x + r, y + r), fill=(220, 235, 255, int(40 * a)), outline=(255, 255, 255, int(90 * a)), width=3)
        fr.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2)))
    return fr, dict(sfx=[(t0 + 0.05, "whoosh"), (ti, "splash")])


def shot_under(t):
    """'That can knock you out': under the surface, tumbling, stunned (eyes spiral), bubbles pouring out."""
    t0 = T["knock"]
    cam = Cam(768, 1500 - 60 * seg(t, t0, T["ifcold"]), 1150 - 120 * seg(t, t0, T["ifcold"]))
    fr = bg("P_under", cam)
    lay, d = layer()
    spin = 300 * ease(min(1, (t - t0) / 1.6), "out")
    hero = base(x=768, y=1500 - 160 * seg(t, t0 + 1.0, T["ifcold"]), facing=1, rot=-20 + spin, lean=-14,
                hf=(140 + 30 * math.sin(t * 3), -220), hb=(-160, -160 + 30 * math.sin(t * 3 + 1)), ff=(60, 190), fb=(-40, 160),
                face="dizzy", look=(0, 0), open_f=True, open_b=True, style=dict(HERO_WET, hair_scale=1.25), blink=0)
    J, _ = puppet(lay, cam, hero, 1.15, t)
    d = ImageDraw.Draw(lay, "RGBA")
    mouth = rig.world_point(live(hero), 1.15, J["C"])
    sp.bubbles(d, cam, mouth[0], mouth[1], t, t0, n=30, spread=260, rise=900, seed=2)
    sp.bubbles(d, cam, 768, 1700, t, t0 + 0.2, n=20, spread=500, rise=1200, seed=5, life=2.2)
    flatten(fr, lay, tint=(0.62, 0.78, 0.95), shadow=0.0)
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t0 + 0.05, "bubbles")])


def shot_gasp(t):
    """He bursts up through the surface: a huge gasp, chest heaving, frost breath; the cold creeps in at the edges."""
    t0 = T["ifcold"]
    cam = cam_keys(t, [(t0, 768, SEA_NEAR - 120, 820, "lin"), (T["shock"], 768, SEA_NEAR - 140, 700, "lin")])
    bob = 10 * math.sin(t * 2.4)
    up = seg(t, t0, t0 + 0.35, "out")
    heave = math.sin(t * 9) * seg(t, T["gasp"] - 0.1, T["gasp"] + 0.3) * (1 - 0.6 * seg(t, T["cant"] + 0.4, T["shock"]))
    hero = swim_pose(t, 768, SEA_NEAR, 1.3, y=SEA_NEAR + 260 - 140 * up + bob, face="shock", mouth="scream" if t > T["gasp"] - 0.05 else "O",
                     lean=-6 + 10 * heave, head=-10 * heave, look=(0.3, -0.5), hf=(170, -150 + 40 * math.sin(t * 7)),
                     hb=(-170, -140 + 40 * math.sin(t * 7 + 2)))
    fr = bg("P_sea", cam)
    overlay(fr, (6, 12, 34), 0.2)
    lay, d = layer()
    J, _ = puppet(lay, cam, hero, 1.3, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.splash(d, cam, 768, SEA_NEAR, (t - t0) / 0.8, s=0.6, seed=8)
    sp.ripple_ring(d, cam, 768, SEA_NEAR + 20, t, rmax=320)
    sp.water_front(lay, cam, t, SEA_NEAR, amp=14, alpha=228, col=(18, 42, 80), seed=3)
    mouth = rig.world_point(live(hero), 1.3, J["C"])
    breath_puffs(lay, cam, (mouth[0] + 40, mouth[1] + 30), t, seg(t, T["gasp"] - 0.1, T["gasp"] + 0.3))
    flatten(fr, lay)
    cold = seg(t, T["ifcold"] + 0.4, T["gasp"])
    vignette(fr, 0.45 + 0.35 * cold, (20, 60, 120))
    return fr, dict(sfx=[(t0 + 0.05, "splash_small"), (T["gasp"], "gasp1"), (T["cant"], "gasp1")])


def shot_float(t):
    """Cold shock, drawn on the sea: his breathing as a spiky line on the water that calms as he lies back and floats.
    Then the watch: the second hand sweeps a full lap and the line goes flat and calm."""
    t0, tf, tp = T["shock"], T["floatb"], T["passes"]
    if t >= tp:                                                                  # insert: his wrist, the watch, one lap
        cam = Cam(768, SEA_NEAR - 300, 700)
        fr = bg("P_sea", cam, blur=6)
        overlay(fr, (6, 12, 34), 0.25)
        lay, d = layer()
        k = cam.k
        sw = seg(t, tp + 0.15, T["shipnot"] - 0.2, "lin")
        wx, wy = 768, SEA_NEAR - 300 + 10 * math.sin(t * 2)
        pp._poly(d, cam.T, [(wx - 420, wy + 70), (wx - 60, wy + 40), (wx - 60, wy - 40), (wx - 420, wy - 70)], (20, 120, 130), k)   # sleeve
        pp._poly(d, cam.T, sp._ell_pts(wx + 200, wy, 120, 90), (232, 182, 140), k)                                              # hand
        sp.watch(d, cam.T, k, wx + 30, wy - 10, 150, sw)
        sp.water_front(lay, cam, t, wy + 110, amp=10, alpha=220, col=(18, 42, 80), seed=6)
        flatten(fr, lay)
        vignette(fr, 0.35)
        return fr, dict(sfx=[(tp + 0.15, "tick")])
    cam = cam_keys(t, [(t0, 768, SEA_NEAR - 160, 1000, "lin"), (tp, 768, SEA_NEAR - 180, 900, "lin")])
    lie = seg(t, tf, tf + 0.7)
    calm = seg(t, tf + 0.3, tp)
    hero = swim_pose(t, 820, SEA_NEAR, 1.2, rot=-78 * lie, y=SEA_NEAR + 120 * 1.2 * (1 - lie) + 30 * lie + 8 * math.sin(t * 2),
                     face="scared" if lie < 0.5 else ("worried" if calm < 0.6 else "neutral"),
                     hf=(lerp(150, 200, lie), lerp(-110, -40, lie)), hb=(lerp(-140, -200, lie), lerp(-100, -40, lie)),
                     ff=(lerp(40, 10, lie), 200), fb=(lerp(-40, -10, lie), 200), look=(0.2, lerp(-0.2, -1, lie)),
                     lean=-4 * lie, blink=1.0 if calm > 0.9 else blink(t, 0.7))
    fr = bg("P_sea", cam)
    overlay(fr, (6, 12, 34), 0.2)
    lay, d = layer()
    k = cam.k
    gy = SEA_NEAR - 120                                                          # the breathing line, laid on the water
    amp = lerp(90, 8, calm)
    pts = []
    for i in range(80):
        x = cam.x0 + 40 + (cam.vw - 80) * i / 79
        ph = (x * 0.05 - t * (14 - 9 * calm))
        spike = (abs(math.sin(ph)) ** (6 - 4 * calm)) * amp * (1 if int(ph / math.pi) % 2 else -0.6)
        pts.append(cam.T((x, gy + spike)))
    d.line(pts, fill=(255, 255, 255, int(170 * seg(t, t0, t0 + 0.3))), width=max(1, int(7 * k)), joint="curve")
    puppet(lay, cam, hero, 1.2, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.ripple_ring(d, cam, 820, SEA_NEAR + 20, t, rmax=300)
    sp.water_front(lay, cam, t, SEA_NEAR, amp=12, alpha=220, col=(18, 42, 80), seed=3)
    flatten(fr, lay)
    vignette(fr, 0.6 - 0.25 * calm, (20, 60, 120))
    return fr, dict(sfx=[(tf + 0.1, "breath"), (tf + 1.0, "breath")])


def shot_leaving(t):
    """Over his shoulder at water level: the ship is still sailing away; the distance is laid out on the sea."""
    t0 = T["shipnot"]
    cam = cam_keys(t, [(t0, 768, 1100, 1100, "lin"), (T["scream"], 768, 1080, 1250, "lin")])
    fr = bg("P_sea", cam)
    overlay(fr, (6, 10, 30), 0.15)
    lay, d = layer()
    k = cam.k
    u = seg(t, t0, T["scream"], "lin")
    sx_, L = lerp(1080, 1320, u), lerp(760, 420, u)
    sp.cruise_ship(d, cam.T, k, sx_, SEA_HZ + 10, L=L, t=t)
    fr.alpha_composite(sp.ship_glow(fr.size, cam.S((sx_, SEA_HZ - L * 0.1)), L * 0.8 * OW / cam.vw, 0.4))
    hx, hy = 420, 1650                                                          # his head + shoulders, back to us
    hero = swim_pose(t, hx, hy, 1.6, facing=1, face="worried", look=(1, -0.3), hf=(200, -90), hb=(-160, -80), head=-6)
    if t > T["every"]:                                                           # the distance, drawn on the water
        dl = seg(t, T["every"], T["half"] + 0.2)
        a = (hx + 220, hy - 260); b = (sx_ - L * 0.35, SEA_HZ + 20)
        n = 22
        for i in range(int(n * dl)):
            p = (lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n))
            q = cam.T(p); r = (12 - 7 * i / n) * k
            d.ellipse((q[0] - r, q[1] - r * 0.5, q[0] + r, q[1] + r * 0.5), fill=(255, 230, 140, 230))
        for j, (lab, tt) in enumerate((("0.5 km", T["half"]), ("1 km", T["away"]))):
            if t > tt:
                m = (lerp(a[0], b[0], 0.45 + 0.3 * j), lerp(a[1], b[1], 0.45 + 0.3 * j) - 40)
                q = cam.S(m); f = font(46 - 8 * j)
                ImageDraw.Draw(lay).text((q[0] * SS, q[1] * SS), lab, font=font((46 - 8 * j) * SS), fill=(255, 236, 160, 255),
                                         stroke_width=6, stroke_fill=INK, anchor="mm")
    puppet(lay, cam, hero, 1.6, t)
    sp.water_front(lay, cam, t, hy, amp=12, alpha=225, col=(16, 36, 74), seed=5)
    flatten(fr, lay)
    vignette(fr, 0.4)
    return fr, {}


def shot_scream(t):
    """He yells and waves both arms. Nothing comes back."""
    t0 = T["scream"]
    cam = Cam(768, SEA_NEAR - 200 + 10 * seg(t, t0, T["nobody"]), 860 - 120 * seg(t, t0, T["nobody"]))
    fr = bg("P_sea", cam)
    overlay(fr, (6, 12, 34), 0.25)
    lay, d = layer()
    wave = math.sin(t * 9)
    hero = swim_pose(t, 768, SEA_NEAR, 1.3, face="shock", mouth="scream", look=(0.6, -0.6), hf=(230 + 50 * wave, -360),
                     hb=(-210 - 50 * wave, -350), y=SEA_NEAR + 120 * 1.3 - 40 + 10 * math.sin(t * 4), lean=-8)
    J, _ = puppet(lay, cam, hero, 1.3, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.ripple_ring(d, cam, 768, SEA_NEAR + 20, t, rmax=360, period=0.8)
    sp.water_front(lay, cam, t, SEA_NEAR, amp=16, alpha=228, col=(18, 42, 80), seed=7)
    flatten(fr, lay)
    vignette(fr, 0.5)
    return fr, {}


# ------------------------------------------------------------------ up on deck: the party (nobody hears)
DECK_FLOOR = 2620


def dancer(lay, cam, i, x, t, s=0.95, facing=1, phase=0.0):
    b = math.sin(t * 2 * math.pi * 2 + phase)
    q = base(x=x, y=DECK_FLOOR - rig.HIP_H * s - 14 * abs(b) * s, facing=facing, style=adult_style(i), face="joy" if b > 0 else "happy",
             hf=(170, -110 + 30 * b), hb=(-60 + 40 * b, -400 - 30 * b), ff=(30 + 20 * b, 212), fb=(-30, 212 - 20 * max(0, b)),
             lean=6 * b, look=(1, -0.2), open_f=True, open_b=True, blink=blink(t, i * 0.7))
    puppet(lay, cam, q, s, t)


def shot_party(t):
    t0 = T["nobody"]
    cam = cam_keys(t, [(t0, 768, 1950, 1350, "lin"), (T["often"], 768, 1990, 1250, "lin")])
    fr = bg("P_deck", cam)
    lay, d = layer()
    for i, (x, f, ph) in enumerate(((330, 1, 0.0), (700, -1, 1.2), (1060, 1, 2.0))):
        dancer(lay, cam, i + 2, x, t, facing=f, phase=ph)
    ff, fb, bob, swg, spd = walk(t)                                             # a waiter crosses with a tray
    wx = 1500 - (t - t0) * spd * 0.9
    wq = base(x=wx, y=DECK_FLOOR - rig.HIP_H * 0.95 + bob, facing=-1, style=CREW, ff=ff, fb=fb, hf=(80, -150), hb=(-40 * swg, 30),
              face="happy", look=(1, 0), blink=blink(t, 1.3))
    puppet(lay, cam, wq, 0.95, t)
    hp = rig.world_point(live(wq), 0.95, (80, -160))
    d = ImageDraw.Draw(lay, "RGBA")
    pp._poly(d, cam.T, [(hp[0] - 90, hp[1]), (hp[0] + 90, hp[1]), (hp[0] + 80, hp[1] + 12), (hp[0] - 80, hp[1] + 12)], (200, 200, 206), cam.k)
    for j in range(3):
        sp.cocktail(d, cam.T, cam.k, hp[0] - 50 + 50 * j, hp[1] - 40, s=0.6)
    for i in range(8):                                                           # disco light spots sweeping the deck
        a = t * 1.6 + i * 0.8
        c = cam.T((768 + 600 * math.sin(a), DECK_FLOOR - 40 - 30 * math.cos(a * 1.3))); r = 60 * cam.k
        col = ((255, 90, 160), (90, 200, 255), (255, 220, 90))[i % 3]
        d.ellipse((c[0] - r, c[1] - r * 0.35, c[0] + r, c[1] + r * 0.35), fill=col + (90,))
    flatten(fr, lay, tint=WARM)
    return fr, {}


# ------------------------------------------------------------------ nobody saw: the security room, then his cabin
def monitor_feed(fr, box, t, fall_t=None):
    """A CCTV picture: a night rail, REC dot; optionally a tiny figure going over the rail on loop."""
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    if w < 20 or h < 20:
        return
    im = Image.new("RGBA", (w, h), (18, 30, 46, 255)); d = ImageDraw.Draw(im)
    d.rectangle((0, int(h * 0.55), w, h), fill=(12, 20, 36))
    for i in range(6):
        x = int(w * (0.1 + i * 0.16)); d.line((x, int(h * 0.3), x, int(h * 0.62)), fill=(150, 170, 190), width=max(1, w // 90))
    d.line((0, int(h * 0.3), w, int(h * 0.3)), fill=(180, 200, 220), width=max(2, w // 60))
    if fall_t is not None:
        u = (t - fall_t) % 2.4 / 1.2
        if u < 1:
            fx = w * 0.55; fy = h * (0.18 + 0.7 * u * u); r = w * 0.045; lw = max(2, w // 40); c = (235, 235, 235)
            d.ellipse((fx - r, fy - 3 * r, fx + r, fy - r), fill=c)
            d.line((fx, fy - r, fx, fy + 2.2 * r), fill=c, width=lw)
            d.line((fx - 1.8 * r, fy - 2.2 * r, fx, fy - 0.2 * r, fx + 1.8 * r, fy - 2.2 * r), fill=c, width=lw)
            d.line((fx - 1.4 * r, fy + 4 * r, fx, fy + 2.2 * r, fx + 1.4 * r, fy + 4 * r), fill=c, width=lw)
    if int(t * 2) % 2:
        d.ellipse((w * 0.05, h * 0.06, w * 0.05 + h * 0.1, h * 0.16), fill=(255, 40, 40))
    for j in range(0, h, 4):
        d.line((0, j, w, j), fill=(0, 0, 0, 40))
    fr.alpha_composite(im, (x0, y0))


SEC_SCREENS = [(30, 1070, 340, 1320), (430, 1075, 750, 1320)]   # plate px (2x)
SEC_MUG = (100, 1640)
SEC_GUARD = (1000, 2130)                 # where the guard stands (hip), checked on the plate


def shot_security(t):
    t0 = T["often"]
    cam = cam_keys(t, [(t0, 640, 1450, 1300, "lin"), (T["fall"] - 0.2, 600, 1300, 900, "io"), (T["missed"], 590, 1200, 560, "io")])
    fr = bg("P_security", cam)
    for i, b in enumerate(SEC_SCREENS):
        a = cam.S((b[0], b[1])); c = cam.S((b[2], b[3]))
        monitor_feed(fr, (a[0], a[1], c[0], c[1]), t, fall_t=T["fall"] - 0.3 if i == 1 else None)
    lay, d = layer()
    for j in range(3):                                                           # steam from the abandoned coffee
        u = ((t * 0.5 + j / 3) % 1)
        c = cam.T((SEC_MUG[0] + 20 * math.sin(t * 2 + j), SEC_MUG[1] - 60 - 200 * u)); r = (20 + 30 * u) * cam.k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(240, 240, 245, int(110 * (1 - u))))
    flatten(fr, lay.filter(ImageFilter.GaussianBlur(6)), tint=(1, 1, 1), shadow=0)
    return fr, {}


CABIN_CLOCK = (190, 690, 105)


def shot_cabin(t):
    """His cabin: the bed untouched while the clock spins through the night and the window turns to morning."""
    t0 = T["missed"]
    u = seg(t, t0 + 0.2, T["ifsee"] - 0.1, "io")
    cam = cam_keys(t, [(t0, 768, 1500, 1500, "lin"), (T["ifsee"], 520, 1100, 1040, "lin")])
    fr = bg("P_cabin", cam)
    overlay(fr, (255, 190, 120), 0.18 * u)
    lay, d = layer()
    hrs = 23 + 40 / 60 + u * (7.25 + 24 - 23.67)
    sp.clock_face(d, cam.T, cam.k, *CABIN_CLOCK, hours=hrs % 12, mins=(hrs * 60) % 60)
    flatten(fr, lay, tint=(1, 1, 1))
    clk = "%02d:%02d" % (int(hrs) % 24, int((hrs * 60) % 60))
    tag(fr, clk, y=150)
    return fr, dict(sfx=[(t0 + 0.2 + 0.25 * i, "tick") for i in range(int((T["ifsee"] - t0 - 0.3) / 0.25))])


# ------------------------------------------------------------------ the rescue
def shot_spot(t):
    """Rewind: 'but if someone sees you'. A crew member at the rail sees the splash and points."""
    t0 = T["ifsee"]
    if t < t0 + 0.35:
        fr, _ = shot_party(T["nobody"] + 0.4 - (t - t0) * 2)
        return wipe_rewind(fr, t), dict(sfx=[(t0, "rewind")])
    cam = cam_keys(t, [(t0 + 0.35, 1036, 2000, 1000, "lin"), (T["mob"], 1090, 1980, 860, "io")])
    fr = bg("P_deck", cam, blur=3)
    lay, d = layer()
    k = cam.k
    see = seg(t, t0 + 0.5, t0 + 0.8)
    crew = base(x=1180, y=DECK_FLOOR - rig.HIP_H * 1.15, facing=1, style=CREW, face="neutral" if see < 0.5 else "shock",
                mouth=None if see < 0.5 else "O", look=(1, 0.6 * see), lean=lerp(0, 18, see), hf=(lerp(46, 260, see), lerp(30, -40, see)),
                hb=(-50, 28), open_f=see > 0.5, blink=blink(t, 0.4))
    puppet(lay, cam, crew, 1.15, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.railing(d, cam.T, k, 1000, 1700, DECK_FLOOR, h=300)
    flatten(fr, lay, tint=WARM)
    return fr, {}


def shot_alarm(t):
    """'Man overboard!': the red button, the alarm lights, and on the bridge the turn drawn on the chart screen."""
    t0 = T["mob"]
    if t < t0 + 0.9:
        cam = Cam(768, 1500, 820)
        fr = bg("P_deck", cam, blur=8)
        overlay(fr, (10, 10, 20), 0.35)
        lay, d = layer()
        k = cam.k
        hit = seg(t, t0 + 0.05, t0 + 0.2, "in")
        sp.mob_button(d, cam.T, k, 768, 1500, pressed=hit, s=2.4)
        hand = (lerp(1150, 790, hit), lerp(1800, 1530, hit))                  # the palm slams down on it
        pp._poly(d, cam.T, [(hand[0] + 260, hand[1] + 340), (hand[0] + 120, hand[1] + 420), (hand[0] - 40, hand[1] + 60), (hand[0] + 60, hand[1] - 10)],
                 (246, 246, 248), k)
        pp._poly(d, cam.T, sp._ell_pts(hand[0], hand[1], 90, 70), (190, 130, 90), k)
        flatten(fr, lay, tint=(1, 1, 1))
        danger(fr, t, seg(t, t0 + 0.2, t0 + 0.4))
        return fr, dict(sfx=[(t0 + 0.2, "thud"), (t0 + 0.25, "horn")])
    cam = cam_keys(t, [(t0 + 0.9, 768, 1500, 1300, "lin"), (T["buoy"], 768, 1450, 1150, "lin")])
    fr = bg("P_bridge", cam)
    lay, d = layer()
    k = cam.k
    off = base(x=500, y=2150 - rig.HIP_H * 1.1, facing=1, style=OFFICER, face="determined", look=(1, 0.3), lean=10,
               hf=(170, -80 + 20 * math.sin(t * 3)), hb=(140, -60), blink=blink(t, 0.2))
    puppet(lay, cam, off, 1.1, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.chart_screen(d, cam.T, k, 860, 1500, 1260, 1880, seg(t, t0 + 1.0, T["buoy"] + 0.3, "lin") * 0.6, t)
    flatten(fr, lay)
    danger(fr, t, 0.6)
    return fr, {}


def shot_buoy(t):
    """The lifebuoy spins down, its light flashing, and lands near him; he swims to it and hugs it."""
    t0, tl = T["buoy"], T["goes"] + 0.1
    cam = cam_keys(t, [(t0, 768, SEA_NEAR - 400, 1100, "lin"), (tl, 768, SEA_NEAR - 220, 1000, "out"), (T["loops"], 768, SEA_NEAR - 220, 900, "lin")])
    fr = bg("P_sea", cam)
    overlay(fr, (6, 12, 34), 0.2)
    lay, d = layer()
    k = cam.k
    bx = 980
    by = lerp(cam.y0 - 300, SEA_NEAR - 10, seg(t, t0, tl, "in")) if t < tl else SEA_NEAR - 10 + 8 * math.sin(t * 2.3)
    reach = seg(t, tl + 0.2, tl + 0.8)
    hx = lerp(560, 860, reach)
    hero = swim_pose(t, hx, SEA_NEAR, 1.2, face="surprised" if t < tl + 0.3 else "happy", look=(1, -0.6 + 0.6 * seg(t, t0, tl)),
                     hf=(lerp(150, 200, reach), lerp(-110, -40, reach)), lean=lerp(4, 22, reach))
    if t > tl:
        sp.ripple_ring(d, cam, bx, SEA_NEAR + 10, t - tl, rmax=280)
    puppet(lay, cam, hero, 1.2, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.lifebuoy(d, cam.T, k, bx, by, r=95, ang=0 if t > tl else 400 * (t - t0), strobe=sp.strobe(t, 0.8) if t > tl - 0.2 else 0)
    sp.splash(d, cam, bx, SEA_NEAR, (t - tl) / 0.7, s=0.55, seed=12)
    sp.water_front(lay, cam, t, SEA_NEAR, amp=12, alpha=225, col=(18, 42, 80), seed=3)
    flatten(fr, lay)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(tl, "splash_small"), (tl + 0.3, "tick")])


def shot_loop(t):
    """From high above: the ship swings around in a big loop to come back down its own track; a tiny strobe = him."""
    t0 = T["loops"]
    cam = Cam(768, 1700, 1500)
    fr = Image.new("RGBA", (OW, OH), (14, 30, 58, 255))
    lay, d = layer()
    k = cam.k
    for i in range(70):                                                          # wave glints seen from above, drifting
        x = (h01(i, 51) * 1700 - 80 + t * 25) % 1700 - 80; y = h01(i, 52) * 3000
        w = 60 + 90 * h01(i, 53)
        d.arc([cam.T((x - w, y - 18)), cam.T((x + w, y + 18))], 200, 340, fill=(120, 160, 200, 120), width=max(1, int(5 * k)))
    u = seg(t, t0 - 0.4, T["search"] + 0.5, "lin")
    track = [(560, 3000 - 1700 * i / 20) for i in range(21)]                    # up the original course...
    cx_, cy_, R = 820, 1000, 260
    for i in range(1, 49):                                                       # ...past him, then round and back
        a = math.pi + 2 * math.pi * 0.86 * i / 48
        track.append((cx_ + R * math.cos(a), cy_ - R * math.sin(a) * 1.15))
    track += [(lerp(track[-1][0], 560, i / 12), lerp(track[-1][1], 1250, i / 12)) for i in range(1, 13)]
    n = max(2, int(len(track) * (0.3 + 0.7 * u)))
    d.line([cam.T(p) for p in track[:n]], fill=(200, 230, 255, 150), width=max(1, int(30 * k)), joint="curve")
    p0, p1 = track[n - 2], track[n - 1]
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    sp.ship_top(d, cam.T, k, p1[0], p1[1], 380, ang)
    m = cam.T((560, 1250)); r = (16 + 46 * sp.strobe(t, 0.8)) * k
    d.ellipse((m[0] - r, m[1] - r, m[0] + r, m[1] + r), fill=(255, 255, 220, 235))
    flatten(fr, lay, tint=(1, 1, 1), shadow=0.4)
    vignette(fr, 0.45)
    return fr, {}


def shot_search(t):
    """Searchlights sweep the waves... pass right over him... come back and lock on. The rescue boat roars in."""
    t0, tw = T["search"], T["would2"]
    cam = cam_keys(t, [(t0, 768, 1450, 1450, "lin"), (tw, 768, 1550, 1250, "io"), (T["depends"], 768, 1600, 1100, "lin")])
    fr = bg("P_sea", cam)
    overlay(fr, (4, 8, 26), 0.35)
    lay, d = layer()
    k = cam.k
    sx_ = 360
    sp.cruise_ship(d, cam.T, k, sx_, SEA_HZ + 30, L=1300, t=t, facing=1, wake=False)
    hx, hy = 1000, 1850
    hero = swim_pose(t, hx, hy, 0.9, face="scared" if t < tw else "joy", look=(-1, -0.5), hf=(120, -300 + 40 * math.sin(t * 9)),
                     hb=(-120, -120))
    puppet(lay, cam, hero, 0.9, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.lifebuoy(d, cam.T, k, hx - 110, hy - 10, r=70, strobe=sp.strobe(t, 0.8))
    sp.water_front(lay, cam, t, hy, amp=10, alpha=220, col=(16, 36, 74), seed=9)
    boat_u = seg(t, tw + 0.3, T["depends"] + 0.2, "out")
    if boat_u > 0:
        sp.rescue_boat(ImageDraw.Draw(lay, "RGBA"), cam.T, k, lerp(1900, 1300, boat_u), hy + 30, s=0.9, facing=-1, t=t)
    flatten(fr, lay)
    vignette(fr, 0.4)
    # beam 1 sweeps across, passes him, comes back and locks; beam 2 searches further out
    pass_x = hx
    if t < T["sweep"] + 0.4:
        x1 = lerp(200, 1500, seg(t, t0, T["sweep"] + 0.4, "io"))
    elif t < tw:
        x1 = lerp(1500, pass_x, seg(t, T["sweep"] + 0.4, tw, "io"))
    else:
        x1 = pass_x + 10 * math.sin(t * 3)
    apex = cam.S((sx_ + 300, SEA_HZ - 200))
    fr.alpha_composite(sp.beam(fr.size, apex, cam.S((x1, hy - 20)), 160 * OW / cam.vw, 0.55))
    x2 = 700 + 500 * math.sin(t * 0.9)
    fr.alpha_composite(sp.beam(fr.size, cam.S((sx_ + 100, SEA_HZ - 190)), cam.S((x2, 1300)), 120 * OW / cam.vw, 0.35))
    return fr, dict(sfx=[(tw + 0.3, "boat")])


def shot_factors(t):
    """'It depends how fast they know, how warm the sea is, and if you stay afloat': three in-scene answers."""
    tf, tw, ta = T["fast"], T["warm"], T["afloat"]
    if t < tw:                                                                   # 1. how fast: this time someone IS watching
        cam = cam_keys(t, [(T["depends"], 620, 1500, 1250, "lin"), (tw, 600, 1450, 1150, "lin")])
        fr = bg("P_security", cam)
        for i, bx in enumerate(SEC_SCREENS):
            a_ = cam.S((bx[0], bx[1])); c_ = cam.S((bx[2], bx[3]))
            monitor_feed(fr, (a_[0], a_[1], c_[0], c_[1]), t, fall_t=T["depends"] - 0.4 if i == 1 else None)
        lay, d = layer()
        see = seg(t, T["depends"] + 0.3, T["depends"] + 0.6)
        grab = seg(t, tf, tf + 0.3)
        g = base(x=SEC_GUARD[0], y=SEC_GUARD[1], facing=-1, style=CREW, face="shock" if see > 0.5 else "neutral", look=(1, -0.6),
                 lean=lerp(0, 16, see), hf=(lerp(46, 250, see), lerp(30, -130, see)), hb=(lerp(-50, 120, grab), lerp(28, -120, grab)),
                 open_f=see > 0.5, blink=blink(t, 0.5))
        puppet(lay, cam, g, 1.1, t)
        if grab > 0:
            hp = rig.world_point(live(g), 1.1, g["hb"])
            dd = ImageDraw.Draw(lay, "RGBA")
            pp._poly(dd, cam.T, [(hp[0] - 22, hp[1] - 70), (hp[0] + 22, hp[1] - 70), (hp[0] + 22, hp[1] + 40), (hp[0] - 22, hp[1] + 40)], (40, 40, 46), cam.k)
            dd.line([cam.T((hp[0] + 10, hp[1] - 70)), cam.T((hp[0] + 10, hp[1] - 140))], fill=INK, width=max(1, int(8 * cam.k)))
        flatten(fr, lay, tint=(0.9, 0.95, 1.05))
        return fr, dict(sfx=[(tf + 0.1, "tick")])
    cam = Cam(768, SEA_NEAR - 200, 1000 if t < ta else 1250)
    fr = bg("P_sea", cam)
    lay, d = layer()
    if t < ta:                                                                   # 2. how warm: icy blue -> warm turquoise
        w = seg(t, tw + 0.5, ta - 0.1)
        cold = Image.new("RGBA", fr.size, (120, 180, 255, int(110 * (1 - w))))
        warmc = Image.new("RGBA", fr.size, (40, 220, 200, int(90 * w)))
        fr.alpha_composite(cold); fr.alpha_composite(warmc)
        shiver = 8 * math.sin(t * 50) * (1 - w)
        hero = swim_pose(t, 768 + shiver, SEA_NEAR, 1.2, face="scared" if w < 0.5 else "happy", look=(1, -0.2))
        puppet(lay, cam, hero, 1.2, t)
        d = ImageDraw.Draw(lay, "RGBA")
        for i in range(5):                                                       # ice chunks melt away
            x = 300 + 260 * i; r = 50 * (1 - w)
            if r > 2:
                pp._poly(d, cam.T, [(x - r, SEA_NEAR), (x - r * 0.4, SEA_NEAR - r * 0.7), (x + r, SEA_NEAR - r * 0.4), (x + r * 0.8, SEA_NEAR)],
                         (230, 245, 255), cam.k, ow=3)
        sp.water_front(lay, cam, t, SEA_NEAR, amp=12, alpha=210, col=(int(lerp(30, 20, w)), int(lerp(70, 120, w)), 130), seed=3)
        flatten(fr, lay)
        if w < 0.5:
            J = rig.solve(live(hero)); mth = rig.world_point(live(hero), 1.2, J["C"])
        return fr, {}
    # 3. stay afloat: calm on his back, holding the buoy, the camera pulls out
    hero = swim_pose(t, 820, SEA_NEAR, 1.0, rot=-76, y=SEA_NEAR + 30 + 6 * math.sin(t * 2), face="neutral", look=(0.2, -1),
                     hf=(200, -40), hb=(-200, -40), ff=(10, 200), fb=(-10, 200), blink=blink(t, 0.3))
    overlay(fr, (6, 12, 34), 0.2)
    puppet(lay, cam, hero, 1.0, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.lifebuoy(d, cam.T, cam.k, 980, SEA_NEAR - 20, r=80, strobe=sp.strobe(t, 0.8))
    sp.ripple_ring(d, cam, 820, SEA_NEAR + 20, t, rmax=300)
    sp.water_front(lay, cam, t, SEA_NEAR, amp=10, alpha=215, col=(18, 42, 80), seed=3)
    flatten(fr, lay)
    return fr, {}


def shot_fifteen(t):
    """'In warm water, one man was found alive after up to fifteen hours': night to day over a warm sea, then the
    helicopter; the rescuer's hand reaches his."""
    t0 = T["inwarm"]
    cam = cam_keys(t, [(t0, 768, 1500, 1500, "lin"), (T["found"], 768, 1550, 1300, "io"), (T["still"], 768, 1500, 1200, "lin")])
    fr = bg("P_dawn", cam)
    night = 1 - seg(t, t0 + 0.2, T["found"] - 0.2)
    overlay(fr, (8, 12, 40), 0.75 * night)
    lay, d = layer()
    k = cam.k
    hx, hy = 760, 1900
    reach = seg(t, T["fifteen"], T["fifteen"] + 0.6)
    hero = swim_pose(t, hx, hy, 0.95, face="exhausted" if False else ("worried" if t < T["found"] + 0.4 else "joy"), look=(0.3, -1),
                     hf=(lerp(150, 60, reach), lerp(-110, -420, reach)), open_f=True)
    puppet(lay, cam, hero, 0.95, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.water_front(lay, cam, t, hy, amp=10, alpha=200, col=(30, 120, 140), seed=11)
    hu = seg(t, T["found"] - 0.4, T["fifteen"], "out")
    if hu > 0:
        hcx, hcy = lerp(-300, 820, hu), lerp(900, 1060, hu)
        down = seg(t, T["fifteen"] - 0.4, T["still"], "out")
        ry = lerp(hcy + 80, hy - 560, down)
        d.line([cam.T((hcx - 40, hcy + 70)), cam.T((hcx - 40, ry - 20))], fill=INK, width=max(1, int(6 * k)))    # cable to his belt
        resc = base(x=hcx - 40, y=ry, facing=-1, style=RESCUER, face="determined", look=(1, 1), hf=(lerp(40, 160, reach), lerp(40, 260, reach)),
                    hb=(-20, -150), ff=(20, 212), fb=(-20, 200), blink=blink(t, 0.5))
        puppet(lay, cam, resc, 0.9, t)
        sp.helicopter(ImageDraw.Draw(lay, "RGBA"), cam.T, k, hcx, hcy, s=1.1, t=t, facing=-1)
    flatten(fr, lay, tint=(lerp(1.0, 0.8, night), lerp(0.95, 0.86, night), lerp(0.9, 1.0, night)))
    if t > T["fifteen"] - 0.2:
        tag(fr, "GULF OF MEXICO · 2022", y=150)
    return fr, dict(sfx=[(T["found"] - 0.4, "heli")])


def shot_end(t):
    """The payoff: back on deck in a foil blanket, on a deckchair bolted to the floor. A passenger leans over the rail
    for a selfie; he yanks them back by the collar and gives us the look."""
    t0, tr = T["still"], T["railing"]
    cam = cam_keys(t, [(t0, 860, 1900, 1250, "lin"), (tr + 0.4, 860, 1920, 1150, "lin"), (tr + 1.2, 640, 1800, 820, "io"), (DUR, 640, 1790, 780, "lin")])
    fr = bg("P_deck", cam)
    lay, d = layer()
    k = cam.k
    sp.deckchair(d, cam.T, k, 560, DECK_FLOOR, s=1.15)
    yank = seg(t, tr - 0.25, tr + 0.15, "out")
    look = seg(t, tr + 0.7, tr + 1.0)
    hero = base(x=560 - 40, y=DECK_FLOOR - 170 * 1.15 - 120, facing=1, style=HERO_WET, rot=-4, lean=-20 + 30 * yank - 10 * look,
                ff=(150, 100), fb=(130, 110), hf=(lerp(80, 360, seg(t, tr - 0.6, tr - 0.25)) - 260 * yank, lerp(10, -200, seg(t, tr - 0.6, tr - 0.25)) + 80 * yank),
                hb=(20, 40), face="annoyed" if look < 0.5 else "annoyed", look=(1, -0.1) if look < 0.5 else (-1, 0.0),
                blink=blink(t, 0.9))
    neck = rig.world_point(live(hero), 1.15, rig.solve(live(hero))["N"])
    sp.foil_blanket(d, cam.T, k, neck, s=1.15, t=t, part="back", facing=1)
    sp.railing(d, cam.T, k, 1060, 1700, DECK_FLOOR, h=300)
    # the selfie-taker: leans over the rail, then is yanked back onto the deck
    lean_out = seg(t, t0 + 0.2, t0 + 0.8)
    px = lerp(1240, 1000, yank)
    sel = base(x=px, y=DECK_FLOOR - rig.HIP_H * 1.05, facing=1, style=adult_style(5), face="happy" if yank < 0.3 else "shock",
               mouth=None if yank < 0.3 else "O", lean=lerp(40 * lean_out, -30, yank), hf=(200, -260), hb=(-40, 20),
               look=(-1, -0.4), blink=blink(t, 0.3), rot=-12 * yank)
    puppet(lay, cam, sel, 1.05, t)
    hp = rig.world_point(live(sel), 1.05, (200, -280))
    lay.alpha_composite(props.phone(None, 0, 0, 1.2 * k, k).rotate(-20, expand=True), (int(cam.T(hp)[0]), int(cam.T(hp)[1])))
    J, _ = puppet(lay, cam, hero, 1.15, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.foil_blanket(d, cam.T, k, neck, s=1.15, t=t, part="front", facing=1)
    flatten(fr, lay, tint=WARM)
    return fr, dict(sfx=[(tr - 0.05, "whoosh"), (tr + 0.15, "thud")])


SHOTS = [
    (0, shot_fall), (T["within"], shot_vanish), (T["hit"], shot_splash), (T["knock"], shot_under), (T["ifcold"], shot_gasp),
    (T["shock"], shot_float), (T["shipnot"], shot_leaving), (T["scream"], shot_scream), (T["nobody"], shot_party),
    (T["often"], shot_security), (T["missed"], shot_cabin), (T["ifsee"], shot_spot), (T["mob"], shot_alarm),
    (T["buoy"], shot_buoy), (T["loops"], shot_loop), (T["search"], shot_search), (T["depends"], shot_factors),
    (T["inwarm"], shot_fifteen), (T["still"], shot_end),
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


SFX_MAP = {"whoosh": [("whoosh", {})], "rewind": [("whoosh", {})], "splash": [("splash", {})],
           "splash_small": [("splash", {"gain": 0.4})], "bubbles": [("bubbles", {})], "gasp1": [("breath", {"gain": 2.2})],
           "breath": [("breath", {"gain": 1.4})], "tick": [("click", {"gain": 0.35})], "thud": [("thud", {"strength": 0.8})],
           "horn": [("horn", {})], "boat": [("boat", {})], "heli": [("heli", {})]}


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
    beds = [[0, "high_wind"], [T["within"], "ocean_night"], [T["hit"], "high_wind"], [T["speed"] + 0.25, "ocean_night"],
            [T["knock"], "underwater"], [T["ifcold"], "ocean_night"], [T["nobody"], "deck_party"], [T["often"], "bridge"],
            [T["missed"], "room"], [T["ifsee"] + 0.35, "deck_party"], [T["mob"] + 0.9, "bridge"], [T["buoy"], "ocean_night"],
            [T["depends"], "bridge"], [T["warm"], "ocean_night"], [T["inwarm"], "sea_dawn"], [T["still"], "pool"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 84, "cues": [[0, "mystery"], [T["hit"], "hit"], [T["ifcold"], "tense"],
                                                                              [T["often"], "mystery"], [T["ifsee"], "tense"], [T["would2"], "playful"],
                                                                              [T["still"], "playful"], [T["end"] + 0.4, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "cruise_overboard.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "cruise_overboard.mp4", OUT / "cruise_sub.mp4", "--start", "1.0")
    os.replace(OUT / "cruise_sub.mp4", OUT / "cruise_overboard.mp4")
    print("done", OUT / "cruise_overboard.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
