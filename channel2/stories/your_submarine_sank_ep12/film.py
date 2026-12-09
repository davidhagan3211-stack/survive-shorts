"""What if your submarine sank and nobody could reach you?" (Channel 2, episode 12, 2026-12-08)

python3 channel2/stories/your_submarine_sank_ep12/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md (approved). Same method as the cruise baseline: painted plates (plates/) + the
cut-out hero and props drawn in code (channel2/puppet, sub_props), every cut anchored to the words of Joey's take.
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
import sub_props as sb                                              # noqa: E402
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
    nm=at("480"), air=at("Your air"), would=at("Would you survive"), rope=at("It begins"), lifting=at("Lifting the sub"),
    tow=at("the tow line"), yanks=at("yanks a hatch"), water=at("Water floods"), sink=at("You sink"), upside=at("Youre upside"),
    nodiver=at("No diver"), reach=at("can reach"), save=at("So you save"), lie=at("You lie"), ration=at("You ration"), carbon=at("Carbon dioxide"),
    drowsy=at("You get drowsy"), head=at("Headaches"), above=at("Above ships"), one=at("One rescue"), another=at("Another leaks"),
    third=at("A third"), then=at("Then a sub"), hooks=at("hooks a line"), yours=at("to yours"), robot=at("A robot"), slowly=at("Slowly you rise"),
    after=at("After more than"), breakw=at("you break the surface"), surf=at("the surface"), minutes=at("with minutes"), oxy=at("of oxygen"),
    hatch=at("Then the hatch"), half=at("Half an hour"), atlast=at("At last"), fresh=at("fresh air"), survived=at("You survived"),
    toward=at("toward you"), nxt=at("Next time"), chk=at("check the hatch"), end=WORDS[-1]["e"],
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
UW = (0.80, 0.92, 1.0)              # puppets under water: cooler, to sit in the painted water
CABINT = (0.84, 1.0, 0.92)          # inside the sphere: the green gauge light
SUN = (1.0, 0.93, 0.82)
HERO = dict(pack=False, hair_scale=1.1)
HERO_WET = dict(pack=False, hair_scale=0.92)
SKIN2 = (222, 170, 126)
PARTNER = dict(pack=False, compass=False, stripes=False, hair_scale=0.9, hair_hl=False, beard=(70, 48, 36),
               colors=dict(hoodie=(214, 120, 40), hoodie_dk=(170, 90, 28), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=SKIN2,
                           skin_dk=(196, 146, 104), hair=(70, 48, 36), boot=(240, 240, 240), boot_dk=(200, 200, 205)))
CREW = dict(pack=False, compass=False, stripes=False, hair_scale=0.85, hair_hl=False, ponytail=True,
            colors=dict(hoodie=(246, 246, 248), hoodie_dk=(210, 212, 220), pants=(28, 36, 70), pants_dk=(20, 26, 52),
                        skin=(190, 130, 90), skin_dk=(165, 110, 76), hair=(30, 22, 18), boot=(30, 30, 34), boot_dk=(20, 20, 24)))
CREW2 = dict(CREW, ponytail=False, colors=dict(CREW["colors"], skin=(246, 214, 184), skin_dk=(220, 188, 160), hair=(120, 70, 30)))
CREW3 = dict(CREW, colors=dict(CREW["colors"], hoodie=(240, 120, 40), hoodie_dk=(200, 90, 30), skin=(140, 92, 60), skin_dk=(120, 76, 50)))
RESC = dict(CREW, ponytail=False, colors=dict(CREW["colors"], hoodie=(60, 150, 200), hoodie_dk=(40, 110, 160), skin=(222, 170, 126), skin_dk=(196, 146, 104)))
RSUB = (232, 96, 60)                # rescue sub
TEAL = (60, 170, 190)


def occ(lay, cam, fr, u, v, fd, t, sc=0.33, **kw):
    """A puppet seated in a sub frame at local (u, v), following the sub's rotation."""
    f = fd * fr.f
    x, y = fr.P(u, v)
    q = dict(x=x, y=y, facing=f, rot=fr.ang * f, ff=(150, 110), fb=(120, 120), hf=(70, 10), hb=(-10, 10))
    q.update(kw)
    return puppet(lay, cam, base(**q), sc * fr.s, t)


def shadow_ellipse(fr_img, cam, x, y, rw, rh=0.16, a=110):
    s = Image.new("RGBA", fr_img.size, (0, 0, 0, 0))
    c = cam.S((x, y)); w = rw * OW / cam.vw
    ImageDraw.Draw(s).ellipse((c[0] - w, c[1] - w * rh, c[0] + w, c[1] + w * rh), fill=(4, 6, 14, a))
    fr_img.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))


def snow(d, cam, t, n=46, speed=40, seed=0, a=150):
    for i in range(n):
        x = cam.x0 + cam.vw * h01(i, seed); y = cam.y0 + ((h01(i, seed + 1) * cam.vh + t * speed * (0.5 + h01(i, seed + 2))) % cam.vh)
        c = cam.T((x + 10 * math.sin(t + i), y)); r = (2 + 5 * h01(i, seed + 3)) * cam.k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(210, 230, 240, int(a * (0.4 + 0.6 * h01(i, seed + 4)))))


def fish(d, cam, x, y, s, f, col, t):
    X = lambda u: x + f * u * s                                                  # noqa: E731
    pp._poly(d, cam.T, pp._ell_pts(x, y, 60 * s, 28 * s, 20), col, cam.k, ow=3)
    pp._poly(d, cam.T, [(X(-50), y), (X(-100), y - 28 * s + 8 * s * math.sin(t * 8)), (X(-100), y + 28 * s + 8 * s * math.sin(t * 8))], shade(col, 0.85), cam.k, ow=3)
    c = cam.T((X(36), y - 6 * s)); r = 5 * s * cam.k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(250, 250, 250), outline=INK)


def comp_glow(fr, cam, w, r, col, strength, squash=1.0):
    fr.alpha_composite(sb.glow(fr.size, cam.S(w), r * OW / cam.vw, col, strength, squash))


def comp_cone(fr, cam, w, ang, length, spread, col=(210, 240, 255), strength=0.4):
    fr.alpha_composite(sb.cone(fr.size, cam.S(w), ang, length * OW / cam.vw, spread, col, strength))


def puppet_clip(lay, cam, pose, s, t, clip_y):
    """Draw a puppet but only above world y = clip_y (he climbs out of a hatch)."""
    tmp, _ = layer()
    puppet(tmp, cam, pose, s, t)
    cy = int(cam.T((0, clip_y))[1])
    if cy < tmp.height:
        ImageDraw.Draw(tmp).rectangle((0, max(0, cy), tmp.width, tmp.height), fill=(0, 0, 0, 0))
        a = tmp.split()[3]
        ImageDraw.Draw(a).rectangle((0, max(0, cy), tmp.width, tmp.height), fill=0)
        tmp.putalpha(a)
    lay.alpha_composite(tmp)


def lvl(t):
    """Oxygen needle (1 full .. 0 empty), stepping down; slower after he rations the fan."""
    keys = [(0, 0.62), (T["air"], 0.58), (T["would"] - 0.2, 0.30), (T["rope"], 0.26), (T["ration"], 0.24), (T["head"], 0.15),
            (T["minutes"], 0.10), (T["oxy"] + 1.0, 0.05), (DUR, 0.04)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t < b:
            return lerp(x, y, (t - a) / (b - a))
    return keys[-1][1]


def co2lvl(t):
    """CO2 reading (0 clean .. 1 danger), climbing once the fan is rationed."""
    keys = [(T["save"], 0.12), (T["ration"], 0.2), (T["carbon"], 0.42), (T["head"], 0.78), (T["above"], 0.92), (DUR, 0.95)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t < b:
            return lerp(x, y, max(0.0, (t - a) / (b - a)))
    return keys[-1][1]


def fan_spin(t):
    tr = T["ration"] + 0.9
    if t < tr:
        return 700 * t
    e = t - tr
    return 700 * tr + 700 * (0.2 * e + 0.8 * 0.4 * (1 - math.exp(-e / 0.4)))


def fan_rpm(t):
    tr = T["ration"] + 0.9
    return 1.0 if t < tr else 0.2 + 0.8 * math.exp(-(t - tr) / 0.4)


# ================================================================== the cabin (P_sphere_cabin landmarks, world = plate 2x)
GAUGE = (790, 1190); FAN = (990, 940); KNOB = (740, 1410)
SEATL = (330, 1735); SEATR = (1170, 1735)


def cabin_scene(t, cam, hero, partner, sc=1.15, gauge_pulse=0.0, red=0.0, co2=0.0, fog=0.0, hero_front=None, knob=None, tint=CABINT, co2g=None):
    """Inside the sphere: gauge + fan drawn live over the painted panel, two puppets in their seats, CO2 haze in front."""
    fr = bg("P_sphere_cabin", cam)
    lay, d = layer()
    k = cam.k
    sb.gauge(d, cam.T, k, GAUGE[0], GAUGE[1], 78, lvl(t), pulse=gauge_pulse)
    sb.air_fan(d, cam.T, k, FAN[0], FAN[1], 92, fan_spin(t), fan_rpm(t))
    kn = knob if knob is not None else (-50 if t < T["ration"] else 55)
    pp._poly(d, cam.T, pp._ell_pts(KNOB[0], KNOB[1], 44, 44, 24), (66, 72, 82), k, ow=5)
    a = math.radians(kn - 90)
    d.line([cam.T(KNOB), cam.T((KNOB[0] + 36 * math.cos(a), KNOB[1] + 36 * math.sin(a)))], fill=(240, 120, 90), width=max(2, int(9 * k)))
    if co2g is not None:                                                        # the CO2 gauge climbing, labelled
        sb.gauge(d, cam.T, k, 920, 1330, 52, 1 - co2g, glow_col=(255, 200, 80), pulse=0.5 + 0.5 * math.sin(t * 6) * co2g)
        ft = font(int(30 * k)); c = cam.T((920, 1330 + 80))
        d.text((c[0] - ft.getlength("CO2") / 2, c[1]), "CO2", font=ft, fill=(255, 210, 120, 255), stroke_width=max(1, int(3 * k)), stroke_fill=(20, 24, 30, 255))
    if knob is not None:
        ft = font(int(26 * k)); c = cam.T((KNOB[0] - 70, KNOB[1] + 52))
        d.text((c[0] - ft.getlength("FAN") / 2, c[1]), "FAN", font=ft, fill=(240, 240, 230, 255), stroke_width=max(1, int(3 * k)), stroke_fill=(20, 24, 30, 255))
    if partner is not None:
        puppet(lay, cam, partner, sc, t)
    if hero is not None:
        puppet(lay, cam, hero, sc, t)
    if co2 > 0:
        sb.co2_puffs(lay, cam.T, k, cam.cx, cam.cy, cam.vw * 0.6, t, co2)
    flatten(fr, lay, tint=tint, shadow=0.22)
    comp_glow(fr, cam, GAUGE, 260, (120, 255, 150) if red < 0.5 else (255, 60, 50), 0.38 * (0.6 + 0.4 * (1 - red)), 1.0)
    if red > 0:
        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.4)
        overlay(fr, (200, 20, 30), 0.12 * red * pulse)
    if fog > 0:
        overlay(fr, (120, 124, 120), 0.30 * fog)
    vignette(fr, 0.4)
    return fr


def hero_seat(t, **kw):
    q = dict(x=SEATL[0] + 20, y=SEATL[1], facing=1, style=HERO, face="worried", look=(0.6, -0.4), ff=(170, 110), fb=(130, 125),
             hf=(110, -20), hb=(-30, 30), blink=blink(t, 0.7), lean=4)
    q.update(kw)
    return base(**q)


def partner_seat(t, **kw):
    q = dict(x=SEATR[0] - 20, y=SEATR[1], facing=-1, style=PARTNER, face="worried", look=(0.5, -0.2), ff=(170, 110), fb=(130, 125),
             hf=(110, -20), hb=(-30, 30), blink=blink(t, 0.2), lean=4)
    q.update(kw)
    return base(**q)


# ================================================================== shots
def shot_hook(t):
    """Frame 0: the little sub lands and settles on the seabed (tilts, rocks, silt puffs, bubbles), a red warning light
    flickers, the hero glances at the gauge. A fast push in."""
    cam = cam_keys(t, [(0, 760, 1760, 1500, "lin"), (1.6, 790, 1830, 1150, "out"), (T["air"], 830, 1850, 960, "io")])
    fr = bg("P_seabed", cam)
    k = cam.k
    sx, sy, s = 820, 1930, 1.5
    settle = math.exp(-t / 1.1)
    ang = 7.0 * settle * math.cos(t * 5.2) + 1.2 * math.sin(t * 1.3)            # the sub rocks and settles in the silt
    dy = 26 * settle * abs(math.cos(t * 4.0))
    f = sb.Frame(sx, sy - dy, s, ang)
    shadow_ellipse(fr, cam, sx, sy + 175 * s, 520 * s / 1.0, 0.1, 130)
    lay, d = layer()
    for i in range(3):
        fish(d, cam, 380 + ((t * 60 * (1 + i * 0.3) + i * 500) % 1500), 1500 + 160 * i, 0.5 + 0.1 * i, 1, (200, 190, 170), t)
    snow(d, cam, t)
    sb.mini_sub_back(d, cam.T, k, f, prop_t=t, lamp=1)
    g1 = seg(t, 0.9, 1.5) * (1 - seg(t, 1.9, 2.2))                               # the hero glances at the gauge, then back
    g2 = seg(t, 2.3, 2.7) * (1 - seg(t, 3.7, 4.1))
    gg = max(g1, g2)
    look = (lerp(0.8, -0.1, gg), lerp(0.0, 0.85, gg))
    occ(lay, cam, f, 125, 70, 1, t, face="worried", look=look, hf=(120, 0), blink=blink(t, 0.5), head=10 * gg)
    occ(lay, cam, f, 245, 76, 1, t, style=PARTNER, face="worried", look=(0.6, -0.2), hf=(110, -10), blink=blink(t, 0.1))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, f)
    for i in range(5):                                                            # bubbles leak from the aft ballast
        sp.bubbles(d, cam, sx - 330 * s, sy + 40, t, i * 1.3, n=5, spread=60, rise=420, seed=i + 3, life=1.6)
    for j in range(7):                                                            # silt puffs thrown up as it lands
        u = min(1.0, max(0.0, (t - 0.05 * j) / 2.2))
        if 0 < u < 1:
            px = sx + (-420 + 140 * j) * s * 0.9 + 50 * u * (j - 3); py = sy + 150 * s - 160 * u * s
            r = (50 + 120 * u) * k
            c = cam.T((px, py))
            d.ellipse((c[0] - r, c[1] - r * 0.6, c[0] + r, c[1] + r * 0.6), fill=(150, 140, 120, int(95 * (1 - u))))
    rx = cam.x0 + cam.vw * 0.1                                                    # the depth ruler drifting up the water
    for j in range(-12, 12):
        yy = sy + j * 90 + (t * 16) % 90
        major = (j % 3 == 0)
        d.line([cam.T((rx, yy)), cam.T((rx + (70 if major else 36), yy))], fill=(200, 235, 255, 110), width=max(1, int(4 * k)))
    a = seg(t, T["nm"] - 0.1, T["nm"] + 0.4, "out")
    if a > 0:
        ft = font(int(120 * SS * (0.8 + 0.2 * a)))
        d.text(cam.T((cam.x0 + cam.vw * 0.07, cam.y0 + cam.vh * 0.30)), "480 m", font=ft, fill=(255, 255, 255, int(255 * a)), stroke_width=10, stroke_fill=(10, 40, 70, int(255 * a)))
    flatten(fr, lay, tint=UW, shadow=0.0)
    comp_cone(fr, cam, f.P(330, 60), 8, 1000 * s, 11, (200, 240, 255), 0.35)
    fl = 1.0 if (math.sin(t * 17) + math.sin(t * 7.3 + 1) > 0.3) else 0.12      # red warning light, flickering
    comp_glow(fr, cam, f.P(-230, -250), 260, (255, 40, 30), 0.95 * fl)
    comp_glow(fr, cam, f.P(125, 70), 230, (255, 60, 40), 0.22 * fl)
    overlay(fr, (4, 10, 30), 0.18)
    vignette(fr, 0.55)
    return fr, dict(sfx=[(0.1, "hum"), (0.25, "thud"), (T["nm"], "tick")])


def shot_gauge(t):
    """'Your air is running out': the cabin, the needle ticks down toward red, the green light on his worried face."""
    u = seg(t, T["air"], T["rope"], "io")
    cam = Cam(lerp(780, 600, u), lerp(1330, 1420, u), lerp(1050, 760, u))
    w = seg(t, T["would"] - 0.2, T["would"] + 0.3)
    hero = hero_seat(t, face="worried" if t < T["would"] else "scared", look=(0.9, -0.55), lean=8 + 6 * w, hf=(150, -70 - 60 * w))
    tk = [(T["air"] + 0.4, "tick"), (T["air"] + 1.2, "tick"), (T["would"] - 0.1, "tick")]
    fr = cabin_scene(t, cam, hero, None, sc=1.3, gauge_pulse=0.5 + 0.5 * math.sin(t * 7))
    return fr, dict(sfx=tk)


def clean_hoist():
    if "hoist" not in _PL:
        im = plate("P_sea_hoist").copy()
        d = ImageDraw.Draw(im)
        sky = im.getpixel((470, 1250)); sea = im.getpixel((470, 1530))
        for yy in range(1280, 1488):
            u = (yy - 1280) / 208
            d.line((540, yy, 1000, yy), fill=tuple(int(a + (b - a) * u) for a, b in zip(sky, im.getpixel((470, 1480)))))
        d.rectangle((540, 1488, 1000, 1530), fill=sea)
        _PL["hoist"] = im
        _PL["P_hoist_clean"] = im
    return _PL["hoist"]


HORZ = 1560                           # waterline of the support ship in the hoist scenes
SHIP_X, SHIP_L = 1185, 900
CRANE, BOOM, SUBS = 3.0, 0.45, 0.6


TIP_X = SHIP_X + (-BOOM - 0.5) * SHIP_L


def hoist_sub(t, y, ang, hatch=0.0):
    return sb.Frame(TIP_X + 140 * SUBS, y, SUBS, ang)


def shot_hoist(t):
    """'It begins with a rope... lifting the sub, the tow line...': the support ship's crane hoists the little sub; a
    slack tow line swings toward the open hatch; the crew watches. Low wide angle on the swell."""
    cam = cam_keys(t, [(T["rope"], 820, 1600, 1300, "lin"), (T["yanks"], 640, 1500, 900, "io")])
    clean_hoist()
    fr = bg("P_hoist_clean", cam)
    k = cam.k
    lay, d = layer()
    up = seg(t, T["lifting"] - 0.3, T["yanks"] - 0.15, "io")
    y = lerp(1590, 1410, up) + 8 * math.sin(t * 2.4)
    ang = -6 * math.sin(t * 1.7) * (1 - up * 0.4)
    bob = 8 * math.sin(t * 1.8)
    sub = hoist_sub(t, y, ang)
    tip = sb.support_ship(d, cam.T, k, SHIP_X, HORZ, SHIP_L, t, bob=bob, lit=0.0, crane=CRANE, boom=BOOM)
    eye = sub.P(-140, -158)
    d.line([cam.T(tip), cam.T((eye[0] + 6, eye[1] - 8))], fill=INK, width=max(2, int(13 * k)))
    d.line([cam.T(tip), cam.T((eye[0] + 6, eye[1] - 8))], fill=(210, 210, 216), width=max(1, int(7 * k)))
    sb.mini_sub_back(d, cam.T, k, sub, hatch=0.0, prop_t=t)
    occ(lay, cam, sub, 125, 70, 1, t, face="worried", hf=(120, 0))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="neutral", hf=(110, -10))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    win = (SHIP_X - 150, HORZ - 100 + bob)                                              # the tow line: slack, swinging toward the hatch
    hatchp = sub.P(-90, -160)
    sw = math.sin(t * 2.6)
    mid = ((hatchp[0] + win[0]) / 2 + 20 * sw, (hatchp[1] + win[1]) / 2 + 160)
    taut = seg(t, T["tow"] + 0.3, T["yanks"], "in")
    sb.rope(d, cam.T, k, [hatchp, mid, win], w=11, sag=1.0, taut=taut)
    for i, (cx, ph) in enumerate(((SHIP_X - 330, 0.0), (SHIP_X - 250, 1.3), (SHIP_X - 120, 2.1))):         # the crew on deck, watching and waving
        c = base(x=cx, y=HORZ + bob - 0.55 * 180 - rig.HIP_H * 0.3, facing=-1, style=(CREW, CREW2, CREW3)[i], face="worried" if t > T["lifting"] else "neutral",
                 hf=(60 + 80 * math.sin(t * 3 + ph) * (i == 1), -120 - 60 * (i == 1)), look=(-1, 0.1), blink=blink(t, ph))
        puppet(lay, cam, c, 0.3, t)
    sp.water_front(lay, cam, t, HORZ + 6, amp=9, alpha=205, col=(26, 76, 90), seed=2)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.ripple_ring(d, cam, TIP_X + 80, HORZ + 14, t, rmax=200) if up < 0.3 else None
    flatten(fr, lay, tint=(0.92, 0.96, 1.0), shadow=0.16)
    overlay(fr, (110, 130, 150), 0.08)
    vignette(fr, 0.4)
    return fr, dict(sfx=[(T["lifting"] - 0.2, "creak"), (T["tow"] + 0.2, "tick")])


def shot_flood(t):
    """Hard cut: the line snaps tight, the hatch pops, a white jet, then the sea pours into the aft sphere as the sub sags."""
    clean_hoist()
    cam = Cam(700, 1560, 1000)
    y0 = T["yanks"]
    sh = shake_xy(t, 16 * max(0, 1 - (t - y0) * 1.8)) if t > y0 else (0, 0)
    fr = bg("P_hoist_clean", Cam(cam.cx + sh[0], cam.cy + sh[1] + 60, cam.vw))
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    k = cam.k
    lay, d = layer()
    water = seg(t, T["water"] - 0.2, T["sink"] + 0.2, "io")
    sink = 120 + 340 * water
    sub = sb.Frame(720, 1480 + sink, 1.15, -6 - 24 * water)
    pop = seg(t, y0 + 0.08, y0 + 0.3, "snap")
    sb.mini_sub_back(d, cam.T, k, sub, hatch=pop, prop_t=t, flood=water)
    occ(lay, cam, sub, 125, 70, 1, t, face="shock", mouth="O", hf=(110, -90))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="scared", hf=(110, -80))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    hp = sub.P(-100, -165)
    eye = sub.P(-140, -158)
    far = (1220, 1180)
    rp = 1.0 - 0.0
    sb.rope(d, cam.T, k, [eye, (eye[0] + (far[0] - eye[0]) * 0.5, eye[1] + (far[1] - eye[1]) * 0.5 + 40 * (1 - pop)), far], w=12, sag=1.0, taut=pop)
    if t > y0 + 0.1:
        sb.jet(d, cam.T, k, hp[0], hp[1], seg(t, y0 + 0.1, y0 + 0.7, "out"), direction=(-0.15, -1), n=120, w=3.2, seed=3)
    if water > 0.05:                                                           # the sea pours in over the aft dome
        for j in range(3):
            sb.jet(d, cam.T, k, hp[0] - 20 + 40 * j, hp[1] - 140, seg(t, T["water"] - 0.1 + 0.2 * j, T["water"] + 0.9 + 0.1 * j, "lin"), direction=(0.0, 1), n=45, w=0.8, seed=5 + j)
    sp.water_front(lay, cam, t, 1840 + 120 * water * 0, amp=16, alpha=215, col=(26, 76, 90), seed=4)
    d = ImageDraw.Draw(lay, "RGBA")
    if t > T["water"] - 0.2:
        sp.splash(d, cam, hp[0] - 120, 1860, seg(t, T["water"] - 0.2, T["water"] + 1.0), s=1.2, seed=1)
    flatten(fr, lay, tint=(0.9, 0.95, 1.0), shadow=0.16)
    overlay(fr, (40, 70, 90), 0.2 * water)
    vignette(fr, 0.45)
    return fr, dict(sfx=[(y0 + 0.08, "boom"), (y0 + 0.1, "whoosh"), (T["water"] + 0.1, "splash_big")])


def shot_sink(t):
    """'You sink': a vertical track down the water column, the sub tumbling tail first, the light fading."""
    u = seg(t, T["sink"], T["upside"], "in")
    cam = Cam(768, lerp(800, 1900, u), 1050)
    fr = bg("P_water_column", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 400)
    f = sb.Frame(cam.cx + 30 * math.sin(t * 3), cam.cy - 70 + 40 * u, 0.95, -35 - 85 * u)
    sb.mini_sub_back(d, cam.T, k, f, hatch=1.0, prop_t=t)
    occ(lay, cam, f, 125, 70, 1, t, face="scared", hf=(150, -150), hb=(60, -150))
    occ(lay, cam, f, 245, 76, 1, t, style=PARTNER, face="shock", mouth="scream", hf=(120, -120))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, f)
    for i in range(5):
        sp.bubbles(d, cam, f.P(-120, -150)[0], f.P(-120, -150)[1], t, T["sink"] + i * 0.2, n=8, spread=120, rise=900, seed=i, life=1.2)
    fish(d, cam, cam.cx + 380 - 60 * ((t * 3) % 1), cam.cy + 200 - 700 * ((t * 1.0) % 1), 0.8, -1, (160, 170, 180), t)
    flatten(fr, lay, tint=UW, shadow=0.0)
    overlay(fr, (2, 8, 26), 0.5 * u)
    vignette(fr, 0.5 + 0.2 * u)
    return fr, dict(sfx=[(T["sink"] + 0.05, "rumble")])


def float_items(d, cam, f, t, t0):
    """Loose things float up inside the sphere (the sub is upside down): a pen, a cup, a clipboard."""
    cx, cy = f.P(200, 0)
    for i, (kind, ph) in enumerate((("cup", 0), ("pen", 1.7), ("pad", 3.1))):
        u = (t - t0) * 0.5 + ph * 0.0
        px = cx + (h01(i, 8) - 0.5) * 190 * f.s + 30 * math.sin(t * 1.3 + i)
        py = cy + 90 * f.s - 170 * f.s * min(1, max(0, u)) * (0.7 + 0.4 * h01(i, 9))
        a = t * (40 + 20 * i)
        if kind == "cup":
            pp.cup(d, cam.T, cam.k, px, py, ang=a, s=0.6)
        elif kind == "pen":
            pp._poly(d, cam.T, pp._rt([(px - 40, py - 5), (px + 40, py - 5), (px + 40, py + 5), (px - 40, py + 5)], px, py, a), (60, 90, 220), cam.k, ow=3)
        else:
            pp._poly(d, cam.T, pp._rt([(px - 34, py - 44), (px + 34, py - 44), (px + 34, py + 44), (px - 34, py + 44)], px, py, a), (240, 236, 220), cam.k, ow=4)


def shot_upside(t):
    """'You're upside down in the dark': low on the silt, the sub nearly inverted, one small light, things float up."""
    cam = cam_keys(t, [(T["upside"], 700, 2260, 1050, "lin"), (T["nodiver"], 790, 2230, 850, "lin")])
    fr = bg("P_seabed", cam)
    k = cam.k
    lay, d = layer()
    sx, sy, s = 780, 2230, 1.2
    shadow_ellipse(fr, cam, sx, sy + 190 * s, 480 * s, 0.1, 150)
    f = sb.Frame(sx, sy, s, 168)
    snow(d, cam, t, 40, -14)
    sb.mini_sub_back(d, cam.T, k, f, hatch=1.0, prop_t=0)
    occ(lay, cam, f, 125, 70, 1, t, face="scared", look=(0.3, 0.9), hf=(40, -200), hb=(-40, -190), blink=blink(t, 0.4))
    occ(lay, cam, f, 245, 76, 1, t, style=PARTNER, face="worried", look=(0.2, 0.9), hf=(40, -180), blink=blink(t, 0.9))
    d = ImageDraw.Draw(lay, "RGBA")
    float_items(d, cam, f, t, T["upside"])
    sb.mini_sub_glass(d, cam.T, k, f)
    for j in range(6):                                                           # silt puffs where the dome dug in
        u = ((t * 0.3) + j / 6) % 1
        c = cam.T((sx - 330 * s - 40 + 80 * h01(j, 2), sy + 150 - 220 * u)); r = (50 + 60 * u) * k
        pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.6, c[0] + r, c[1] + r * 0.6), fill=(96, 92, 84, int(110 * (1 - u))))
        lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(14)))
    flatten(fr, lay, tint=(0.74, 0.86, 0.98), shadow=0.0)
    comp_cone(fr, cam, f.P(330, 60), 190, 900 * s, 14, (200, 235, 255), 0.4)
    overlay(fr, (2, 6, 20), 0.35)
    vignette(fr, 0.7)
    return fr, dict(sfx=[(T["upside"] + 0.2, "creak")])


def shot_diver(t):
    """'No diver can reach you': a crane down through the murk; a tiny diver stops at a painted pressure line, far above
    the glowing sub."""
    u = seg(t, T["nodiver"], T["save"], "io")
    cam = Cam(768, lerp(1150, 1800, u), 1250)
    fr = bg("P_murk_deep", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 20)
    LINE = 1520
    pulse = 0.6 + 0.4 * math.sin(t * 5)
    ls = Image.new("RGBA", fr.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(ls)
    for x in range(-200, 1800, 120):                                             # a shimmering red limit line: dashes, soft
        a = cam.T((x, LINE)); b = cam.T((x + 70, LINE))
        ld.line([(a[0] / SS, a[1] / SS), (b[0] / SS, b[1] / SS)], fill=(255, 80, 70, int(210 * pulse)), width=max(2, int(9 * k)))
    fr.alpha_composite(ls.filter(ImageFilter.GaussianBlur(3)))
    dy = lerp(780, 1330, seg(t, T["nodiver"], T["reach"], "out"))
    shake = 6 * math.sin(t * 40) * seg(t, T["reach"], T["reach"] + 0.3)
    hand = sb.diver(d, cam.T, k, 800 + shake, dy, 0.8, t, 1, arm=seg(t, T["reach"] - 0.2, T["reach"] + 0.4))
    sp.bubbles(ImageDraw.Draw(lay, "RGBA"), cam, 760, dy - 150, t, T["nodiver"], n=22, spread=60, rise=500, seed=7, life=2.0)
    sf = sb.Frame(700, 2470, 0.7, -8)
    sb.mini_sub_back(d, cam.T, k, sf, hatch=0.0)
    sb.mini_sub_glass(d, cam.T, k, sf)
    flatten(fr, lay, tint=(0.7, 0.85, 0.95), shadow=0.0)
    comp_glow(fr, cam, (820, 2470), 330, (255, 220, 120), 0.35 + 0.15 * math.sin(t * 3))
    overlay(fr, (2, 8, 20), 0.12)
    vignette(fr, 0.55)
    return fr, dict(sfx=[(T["nodiver"] + 0.1, "bubbles"), (T["reach"], "hum")])


def shot_still(t):
    """'So you save every breath. You lie still.': both lie back in their seats, eyes closed, slow breaths, the needle crawls."""
    cam = cam_keys(t, [(T["save"], 800, 1480, 1500, "lin"), (T["ration"], 760, 1500, 1320, "io")])
    br = 0.5 + 0.5 * math.sin((t - T["save"]) * 1.1)
    calm = seg(t, T["lie"] - 0.2, T["lie"] + 0.6)
    hero = hero_seat(t, face="drowsy", lean=lerp(6, -14, calm), blink=lerp(0.0, 0.8, calm), look=(0.5, -0.5), sy=1 + 0.02 * br, hf=(90, 30), head=9 * calm * math.sin(t * 1.4))
    part = partner_seat(t, face="drowsy", lean=lerp(6, -14, calm), blink=lerp(0.0, 0.8, calm), look=(-0.5, -0.5), sy=1 + 0.02 * br, hf=(90, 30), head=-8 * calm * math.sin(t * 1.4 + 1))
    fr = cabin_scene(t, cam, hero, part, sc=1.15, gauge_pulse=0.0, co2g=co2lvl(t))
    return fr, dict(sfx=[(T["save"] + 0.3, "breath")])


def shot_fan(t):
    """'You ration the air fan': he leans out of his seat and turns the little knob down; the fan runs down."""
    t0 = T["ration"]
    cam = cam_keys(t, [(t0 - 0.3, 760, 1420, 1050, "lin"), (T["carbon"], 640, 1350, 800, "io")])
    reach = seg(t, t0 - 0.2, t0 + 0.35, "io")
    back = seg(t, t0 + 1.0, t0 + 1.6)
    twist = seg(t, t0 + 0.4, t0 + 1.1)
    r = reach * (1 - back)
    hero = hero_seat(t, face="determined" if r > 0.2 else "worried", lean=lerp(-12, 30, r), x=SEATL[0] + 20 + 150 * r, blink=0.0,
                     look=(0.9, -0.3), open_f=True, ff=(170, 110), fb=(130, 125))
    tgt = to_local(live(hero), 1.3, (KNOB[0] - 40, KNOB[1] + 20))
    hero["hf"] = (lerp(90, tgt[0], r), lerp(30, tgt[1], r))
    # his hand rides the knob
    part = partner_seat(t, face="drowsy", lean=-6, blink=0.4, look=(-0.7, -0.3), hf=(90, 30), head=10 * math.sin(t * 2.6))
    hero["head"] = hero.get("head", 0) + 6 * math.sin(t * 3.0)
    fr = cabin_scene(t, cam, hero, part, sc=1.3, knob=lerp(-50, 55, twist), co2g=co2lvl(t))
    return fr, dict(sfx=[(t0 + 0.4, "click"), (t0 + 0.55, "hum")])


def shot_co2(t):
    """'Carbon dioxide builds. You get drowsy.': a close shot on his face, grey haze rolling over the glass, heavy lids."""
    u = seg(t, T["carbon"], T["head"], "io")
    cam = Cam(lerp(470, 440, u), lerp(1440, 1480, u), lerp(900, 640, u))
    dz = seg(t, T["drowsy"] - 0.4, T["drowsy"] + 0.6)
    nod = 12 * dz * math.sin(t * 1.3) + 10 * dz
    hero = hero_seat(t, face="drowsy" if dz > 0.4 else "worried", lean=8 + 10 * dz, head=nod, look=(0.6, 0.3 + 0.3 * dz),
                     blink=0.0 if dz < 0.3 else 0.3 + 0.4 * (0.5 + 0.5 * math.sin(t * 1.7)), hf=(90, 20))
    fr = cabin_scene(t, cam, hero, None, sc=1.45, co2=0.4 + 0.8 * u, fog=0.5 * u, gauge_pulse=0.3)
    return fr, dict(sfx=[(T["carbon"] + 0.2, "heartbeat")])


def shot_head(t):
    """'Headaches': a wider two-shot: he presses his temples, the partner yawns, the haze thickens."""
    cam = cam_keys(t, [(T["head"], 740, 1500, 1050, "lin"), (T["above"], 780, 1480, 900, "io")])
    ping = 0.5 + 0.5 * math.sin(t * 5)
    hero = hero_seat(t, face="pain" if False else "sad", lean=18, head=14, blink=0.7, mouth="grit", hf=(60, -250 + 10 * ping), look=(0.4, 0.4))
    part = partner_seat(t, face="surprised", mouth="O", lean=-4, head=-6 + 10 * math.sin(t * 2), blink=0.5, hf=(-10, -160), look=(-0.4, 0.2))
    fr = cabin_scene(t, cam, hero, part, sc=1.2, co2=1.1, fog=0.6, gauge_pulse=0.0, co2g=co2lvl(t))
    return fr, dict(sfx=[(T["head"] + 0.1, "heartbeat")])


def shot_ships(t):
    """'Above, ships race toward you': night sea from above, ships cross on a diagonal, searchlights sweep, a helicopter."""
    cam = cam_keys(t, [(T["above"], 768, 1500, 1500, "lin"), (T["toward"] + 0.2, 768, 1700, 1250, "io")])
    fr = bg("P_night_search", cam)
    k = cam.k
    lay, d = layer()
    u = (t - T["above"]) / (T["toward"] + 0.2 - T["above"])
    for i, (wl, L, x0, x1, ph) in enumerate(((1330, 480, -100, 900, 0.0), (1560, 700, 1700, 500, 0.2), (1860, 900, -300, 1200, 0.4))):
        uu = max(0.0, min(1.0, u * 1.1 - ph * 0.3))
        x = lerp(x0, x1, ease(uu, "out"))
        fc = 1 if x1 > x0 else -1
        sb.support_ship(d, cam.T, k, x, wl, L, t + i, facing=fc, lit=1.0, light=1.0)
        for j in range(5):                                                       # white wake
            wx = x - fc * (L * 0.5 + 40 * j * (L / 400.0))
            sp.ripple_ring(d, cam, wx, wl + 8, t + j * 0.2 + i, n=1, rmax=60 + 14 * j, period=1.4)
    flatten(fr, lay, tint=(0.78, 0.84, 1.0), shadow=0.0)
    for i, (wl, L, x0, x1) in enumerate(((1330, 480, -100, 900), (1560, 700, 1700, 500), (1860, 900, -300, 1200))):
        uu = max(0.0, min(1.0, u * 1.1 - i * 0.06))
        x = lerp(x0, x1, ease(uu, "out"))
        ap = cam.S((x + (-0.1 if x1 > x0 else 0.1) * L, wl - L * 0.2 * 1.95))
        sw = math.sin(t * 1.5 + i * 2)
        ang = (28 + 22 * sw) if x1 > x0 else (152 - 22 * sw)
        fr.alpha_composite(sb.cone(fr.size, ap, ang, 1400 * OW / cam.vw * (0.6 + 0.1 * i), 8, (255, 250, 225), 1.0))
        fr.alpha_composite(sb.cone(fr.size, ap, ang, 1100 * OW / cam.vw * (0.6 + 0.1 * i), 4, (255, 255, 240), 1.0))
        comp_glow(fr, cam, (x + (-0.1 if x1 > x0 else 0.1) * L, wl - L * 0.2 * 1.95), 140, (255, 250, 210), 0.8)
    lay, d = layer()
    hx = lerp(1700, -300, seg(t, T["above"] + 0.3, T["toward"] + 0.2, "lin")); hy = 760 + 30 * math.sin(t * 3)
    sp.helicopter(d, cam.T, k, hx, hy, s=0.9, t=t, facing=-1)
    flatten(fr, lay, tint=(0.8, 0.84, 1.0), shadow=0.0)
    hs = cam.S((hx + 20, hy - 20))
    fr.alpha_composite(sb.cone(fr.size, hs, 100 + 8 * math.sin(t * 2), 800 * OW / cam.vw, 7, (255, 250, 220), 0.9))
    overlay(fr, (4, 8, 26), 0.1)
    vignette(fr, 0.45)
    return fr, dict(sfx=[(T["above"] + 0.1, "horn"), (T["above"] + 0.9, "heli")])


def shot_hero_up(t):
    """Cutaway on the hero: hope. He looks up through the glass, a searchlight sweeps across it."""
    t0 = T["toward"] + 0.2
    u = seg(t, t0, T["one"], "io")
    cam = Cam(lerp(520, 480, u), lerp(1380, 1340, u), lerp(900, 700, u))
    hero = hero_seat(t, face="hopeful", lean=-4, head=-8, look=(0.3, -1.0), hf=(70, -60), blink=blink(t, 0.3))
    fr = cabin_scene(t, cam, hero, None, sc=1.45, gauge_pulse=0.3, co2g=co2lvl(t))
    sw = 0.5 + 0.5 * math.sin(t * 5)
    comp_cone(fr, cam, (cam.cx + 120 * math.sin(t * 3), cam.y0 - 40), 90 + 14 * math.sin(t * 3), 1400, 18, (255, 250, 225), 0.5 + 0.2 * sw)
    return fr, dict(sfx=[(t0 + 0.1, "horn")])


def rescue_sub_body(d, cam, f, t, **kw):
    sb.mini_sub_back(d, cam.T, cam.k, f, body=RSUB, tow_eye=False, **kw)


def shot_rope(t):
    """Insert 1/3, close: the rescue sub's claw holds the rope; the rope slides off and sinks."""
    t0, t1 = T["one"], T["another"]
    cam = cam_keys(t, [(t0, 940, 1960, 900, "lin"), (t1, 900, 2000, 760, "lin")])
    fr = bg("P_murk_deep", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 24)
    f = sb.Frame(740, 1980 + 10 * math.sin(t * 2), 1.15, 4, 1)
    slide = seg(t, t0 + 0.8, t0 + 1.5, "in")
    arm_a = (24 - 6 * slide, -48 + 10 * slide)
    rescue_sub_body(d, cam, f, t, arm=arm_a, prop_t=t)
    occ(lay, cam, f, 125, 70, 1, t, style=RESC, face="determined" if slide < 0.1 else "shock", mouth=None if slide < 0.1 else "O", hf=(120, -30))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, f)
    hand = getattr(f, "hand", (900, 2100))
    drop = 520 * slide ** 2
    top = (hand[0] + 40 * slide, hand[1] + 10 + 140 * slide)
    sb.rope(d, cam.T, k, [(hand[0] - 10, hand[1] - 30), (hand[0] + 90, hand[1] + 120 + drop * 0.1), (hand[0] + 150, hand[1] + 260 + drop)], w=13, sag=0.6)
    flatten(fr, lay, tint=UW, shadow=0.0)
    comp_cone(fr, cam, f.P(330, 60), -2, 800, 12, (210, 240, 255), 0.4)
    overlay(fr, (2, 8, 20), 0.15)
    vignette(fr, 0.55)
    return fr, dict(sfx=[(t0 + 0.9, "scrape")])


def shot_leak(t):
    """Insert 2/3, side: another rescue sub, a crack in its hull streaming bubbles, tipping, its pilot panicking."""
    t0, t1 = T["another"], T["third"]
    cam = cam_keys(t, [(t0, 760, 1500, 800, "lin"), (t1, 800, 1450, 900, "lin")])
    fr = bg("P_water_column", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 90)
    u = (t - t0) / (t1 - t0)
    f = sb.Frame(cam.cx + 30 * math.sin(t * 9), cam.cy + 50 + 80 * u, 1.05, 14 * math.sin(t * 6) + 8 + 22 * u, -1)
    sb.mini_sub_back(d, cam.T, k, f, body=TEAL, tow_eye=False, prop_t=t)
    occ(lay, cam, f, 125, 70, 1, t, style=RESC, face="scared", hf=(110, -90), hb=(30, -110), blink=0)
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, f)
    cx, cy = f.P(-120, 40)
    for i in range(6):
        sp.bubbles(d, cam, cx, cy, t, t0 + 0.05 * i, n=9, spread=40, rise=800, seed=i * 3, life=1.1)
    d.line([cam.T(f.P(-130, 20)), cam.T(f.P(-110, 55)), cam.T(f.P(-135, 80))], fill=INK, width=max(2, int(8 * k)))
    flatten(fr, lay, tint=UW, shadow=0.0)
    overlay(fr, (2, 10, 28), 0.3)
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t0 + 0.1, "bubbles"), (t0 + 0.3, "knock")])


def shot_robot(t):
    """Insert 3/3, front: the cable robot sparks, its two big lights flick out, it slumps on its tether."""
    t0, t1 = T["third"], T["then"]
    cam = cam_keys(t, [(t0, 760, 1780, 1000, "lin"), (t1, 770, 1800, 840, "lin")])
    fr = bg("P_murk_deep", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 20)
    spark = seg(t, t0 + 0.5, t0 + 0.9, "out") * (1 - seg(t, t0 + 1.2, t0 + 1.5))
    dead = t > t0 + 1.0
    tilt = 28 * seg(t, T["third"] + 1.1, t1 - 0.1, "in")
    rv = sb.rov(d, cam.T, k, 740 + 8 * math.sin(t * 5), 1840 + 10 * math.sin(t * 2.2), s=1.45, t=t, lit=0 if dead else (1 if math.sin(t * 40) > -0.3 * (t > t0 + 0.3) else 0), sparks=max(spark, 0.6 * (t0 + 0.3 < t < t0 + 1.2)), tilt=tilt,
                tether_to=(780, 700))
    top = (740 + 20, 1840 - 130 * 1.45 * 0.9)
    if t > t0 + 0.4:                                                            # smoke rising from the failed robot
        for j in range(9):
            uu = ((t - t0) * 0.7 + j / 9) % 1
            c = cam.T((top[0] + 60 * math.sin(j * 2.1 + t * 2) * uu, top[1] - 420 * uu)); r = (30 + 110 * uu) * k
            pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(70, 72, 76, int(150 * (1 - uu))))
            lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(lay, "RGBA")
    if t0 + 0.3 < t < t1 - 0.2:                                                 # shower of sparks
        for j in range(16):
            ph = (t * 3.0 + h01(j, 11)) % 1; an = -1.57 + (h01(j, 12) - 0.5) * 3.2
            p0 = (top[0] + 30 + 300 * ph * math.cos(an), top[1] + 300 * ph * math.sin(an) + 380 * ph * ph)
            p1 = (p0[0] - 36 * math.cos(an), p0[1] - 36 * math.sin(an))
            d.line([cam.T(p0), cam.T(p1)], fill=(255, 220 - int(80 * ph), 90, int(255 * (1 - ph))), width=max(2, int(7 * k)))
    flatten(fr, lay, tint=UW, shadow=0.0)
    if not dead:
        for ln in rv.lights:
            comp_glow(fr, cam, ln, 260, (255, 250, 210), 0.55 * (1 - 0.7 * spark))
    overlay(fr, (2, 8, 20), 0.15 + 0.3 * (1 if dead else 0))
    vignette(fr, 0.55)
    return fr, dict(sfx=[(t0 + 0.5, "crash"), (t0 + 1.0, "tick")])


def shot_hook_up(t):
    """'A sub hooks a line to yours': the murk parts, the rescue sub's lights, its arm hooks the tow eye; he looks up."""
    t0, t1 = T["then"], T["robot"]
    cam = cam_keys(t, [(t0, 860, 2000, 1250, "lin"), (t1, 800, 2150, 800, "io")])
    fr = bg("P_murk_deep", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 18)
    sx, sy = 760, 2330
    sub = sb.Frame(sx, sy, 0.95, -20)
    shadow_ellipse(fr, cam, sx, sy + 200, 400, 0.1, 140)
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=0)
    look = seg(t, T["hooks"] - 0.3, T["hooks"] + 0.2)
    occ(lay, cam, sub, 125, 70, 1, t, face="hopeful" if look > 0.4 else "worried", look=(0.2, -1), hf=(60, -170) if look > 0.4 else (100, 0))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="surprised" if look > 0.4 else "worried", look=(-0.2, -1))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    eye = sub.P(-140, -158)
    rs_x = lerp(-120, 380, seg(t, t0, T["hooks"] + 0.3, "out"))
    rf = sb.Frame(rs_x, 1700 + 20 * math.sin(t * 2), 1.3, 10)
    reachu = seg(t, T["hooks"] - 0.2, T["hooks"] + 0.7, "io")
    rescue_sub_body(d, cam, rf, t, arm=(lerp(30, 8, reachu), lerp(-20, 12, reachu)), prop_t=t)
    occ(lay, cam, rf, 125, 70, 1, t, style=RESC, face="determined", hf=(110, -30))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, rf)
    hand = getattr(rf, "hand", (900, 1900))
    tgt = eye
    hp = (lerp(hand[0], tgt[0], 0.0), lerp(hand[1], tgt[1], 0.0))
    sb.rope(d, cam.T, k, [(rf.x + 160, rf.y - 150), (hand[0] - 40, hand[1] - 60), hand], w=12, sag=1.0, taut=0.2)
    flatten(fr, lay, tint=UW, shadow=0.0)
    comp_cone(fr, cam, rf.P(330, 60), -1, 1000, 12, (215, 240, 255), 0.45)
    comp_glow(fr, cam, sub.P(200, 0), 200, (255, 235, 150), 0.28)
    flash = seg(t, T["yours"] - 0.1, T["yours"] + 0.1, "out") * (1 - seg(t, T["yours"] + 0.1, T["yours"] + 0.6))
    if flash > 0:
        comp_glow(fr, cam, eye, 160, (255, 255, 240), 0.8 * flash)
    overlay(fr, (2, 8, 20), 0.2)
    vignette(fr, 0.5)
    return fr, dict(sfx=[(T["hooks"] + 0.4, "clang"), (T["yours"], "chime")])


def shot_second(t):
    """'A robot adds another': the robot's lights come on, it clips a second line, both ropes pull taut."""
    t0, t1 = T["robot"], T["slowly"]
    cam = cam_keys(t, [(t0, 760, 1950, 1000, "lin"), (t1, 740, 1750, 1200, "io")])
    fr = bg("P_murk_deep", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, 18)
    sx, sy = 700, 2330
    sub = sb.Frame(sx, sy, 0.95, -20)
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=0)
    occ(lay, cam, sub, 125, 70, 1, t, face="hopeful", look=(0.5, -1), hf=(60, -170))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="happy", look=(-0.3, -1))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    eye = sub.P(-140, -158); hatch = sub.P(-95, -160)
    dr = seg(t, t0, t0 + 1.4, "out")
    rx, ry = lerp(1200, 780, dr), lerp(1500, 2030, dr)
    clip = seg(t, t0 + 1.2, t0 + 1.7)
    tk = seg(t, t0 + 1.7, t1, "in")
    rv = sb.rov(d, cam.T, k, rx, ry, s=0.9, t=t, claw=1 - clip, tether_to=(rx + 90, 400))
    p1 = [eye, (eye[0] + 80, eye[1] - 500 * tk), (eye[0] + 60, 700)]
    sb.rope(d, cam.T, k, [(rx - 100, ry - 60), (eye[0] + 150, eye[1] - 400), (eye[0] + 80, 500)], w=12, sag=1.0, taut=0.6 + 0.4 * tk)
    sb.rope(d, cam.T, k, [eye, (eye[0] - 40, eye[1] - 400), (eye[0] - 20, 500)], w=12, sag=1.0, taut=0.5 + 0.5 * tk)
    flatten(fr, lay, tint=UW, shadow=0.0)
    for ln in rv.lights:
        comp_glow(fr, cam, ln, 220, (255, 250, 210), 0.5 * dr)
    comp_glow(fr, cam, sub.P(200, 0), 200, (255, 235, 150), 0.28)
    overlay(fr, (2, 8, 20), 0.2)
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t0 + 0.2, "click"), (t0 + 1.4, "clang"), (t0 + 1.9, "rumble")])


def shot_rise(t):
    """'Slowly, you rise': the sub peels off the silt in a cloud, two ropes pulling it up; the camera tilts up with it."""
    t0, t1 = T["slowly"], T["after"]
    u = seg(t, t0, t1, "io")
    cam = Cam(768, lerp(2150, 1250, u), 1050)
    fr = bg("P_seabed", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 40, -26)
    sub_y = lerp(2250, 1350, seg(t, t0 + 0.3, t1, "io"))
    sub = sb.Frame(768, sub_y, 1.1, -10 - 8 * math.sin(t * 1.5))
    for j in range(8):                                                           # the silt cloud it leaves behind
        uu = ((t - t0) * 0.35 + j / 8) % 1
        c = cam.T((600 + 340 * h01(j, 4), 2450 - 80 * uu)); r = (120 + 120 * uu) * k
        pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.5, c[0] + r, c[1] + r * 0.5), fill=(110, 104, 92, int(150 * (1 - uu) * (1 - u * 0.7))))
        lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(24)))
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=t)
    occ(lay, cam, sub, 125, 70, 1, t, face="hopeful", look=(0.2, -1), hf=(60, -170))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="happy", look=(-0.2, -1))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    e = sub.P(-140, -158)
    sb.rope(d, cam.T, k, [e, (e[0] - 30, e[1] - 700), (e[0] - 20, e[1] - 2000)], w=12, sag=1.0, taut=0.9)
    sb.rope(d, cam.T, k, [e, (e[0] + 60, e[1] - 700), (e[0] + 40, e[1] - 2000)], w=12, sag=1.0, taut=0.9)
    flatten(fr, lay, tint=UW, shadow=0.0)
    comp_glow(fr, cam, sub.P(200, 0), 220, (255, 235, 150), 0.3)
    overlay(fr, (2, 8, 20), 0.2 * (1 - u))
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t0 + 0.3, "rumble")])


HERO_B = dict(HERO, beard=(52, 34, 26), hair_scale=1.0)           # three days later: stubble (the same hero)


def shot_ascent(t):
    """'After more than three days': a vertical track up through the water, brightening, the two ropes above; he now has a beard."""
    t0, t1 = T["after"], T["surf"]
    u = seg(t, t0, t1, "io")
    sub_y = lerp(2300, 560, u)
    cam = Cam(768, max(980, sub_y - 330), 1100)
    fr = bg("P_ascent", cam)
    k = cam.k
    lay, d = layer()
    snow(d, cam, t, 50, -80)
    sub = sb.Frame(768 + 14 * math.sin(t * 2), sub_y, 1.0, -8 + 4 * math.sin(t * 1.4))
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=t)
    occ(lay, cam, sub, 125, 70, 1, t, style=HERO_B, face="drowsy" if u < 0.7 else "hopeful", look=(0.2, -1), hf=(60, -170), blink=blink(t, 0.5))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="drowsy" if u < 0.7 else "happy", look=(-0.2, -1))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    e = sub.P(-140, -158)
    sb.rope(d, cam.T, k, [e, (e[0] - 20, e[1] - 700), (e[0] - 10, e[1] - 2200)], w=12, sag=1.0, taut=0.9)
    sb.rope(d, cam.T, k, [e, (e[0] + 50, e[1] - 700), (e[0] + 30, e[1] - 2200)], w=12, sag=1.0, taut=0.9)
    for j in range(3):
        sp.bubbles(d, cam, sub.P(-340, 20)[0], sub.P(-340, 20)[1], t, t0 + 0.4 * j, n=6, spread=60, rise=500, seed=j, life=1.5)
    fish(d, cam, 380 + 160 * math.sin(t * 0.8), cam.cy + 300, 0.9, 1, (230, 180, 70), t)
    flatten(fr, lay, tint=(0.92, 0.98, 1.0), shadow=0.0)
    comp_glow(fr, cam, sub.P(200, 0), 200, (255, 235, 160), 0.25)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(t0 + 0.2, "rumble"), (t1 - 0.4, "whoosh")])


def shot_surface(t):
    """The sub bobs at sunset; the breach splash settles; a rescue boat comes in."""
    t0 = T["surf"]
    cam = Cam(768, 1760, 1150)
    fr = bg("P_sunset_sea", cam)
    k = cam.k
    lay, d = layer()
    bob = 12 * math.sin(t * 2.0)
    sub = sb.Frame(740, 1790 + bob, 1.0, 3 * math.sin(t * 1.6))
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=t)
    occ(lay, cam, sub, 125, 70, 1, t, style=HERO_B, face="scared", look=(0.5, -0.5), hf=(110, -30), blink=blink(t, 0.3))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="worried", look=(-0.3, -0.4))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    bx = lerp(1500, 1050, seg(t, t0, T["oxy"], "out"))
    sp.rescue_boat(d, cam.T, k, bx, 1620, s=0.45, facing=-1, t=t, crew=2)
    sp.water_front(lay, cam, t, 1885, amp=12, alpha=170, col=(70, 60, 110), seed=5)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.splash(d, cam, 560, 1890, seg(t, t0, t0 + 0.8), s=0.7, seed=2)
    sp.ripple_ring(d, cam, 740, 1895, t, rmax=300)
    flatten(fr, lay, tint=SUN, shadow=0.1)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(t0 + 0.0, "splash_big"), (t0 + 0.5, "boat")])


def shot_red(t):
    """'...with minutes of oxygen left': the cabin, the needle in the red, the red pulse on his sweating face, fast breaths."""
    cam = cam_keys(t, [(T["oxy"], 780, 1330, 900, "lin"), (T["oxy"] + 1.6, 700, 1380, 720, "io")])
    pant = 0.5 + 0.5 * math.sin(t * 9)
    hero = hero_seat(t, style=HERO_B, face="scared", lean=12, sy=1 + 0.03 * pant, look=(0.9, -0.55), hf=(150, -70))
    fr = cabin_scene(t, cam, hero, None, sc=1.3, gauge_pulse=0.5 + 0.5 * math.sin(t * 8), red=1.0, fog=0.15, co2=0.6)
    return fr, dict(sfx=[(T["oxy"], "heartbeat"), (T["oxy"] + 0.9, "tick")])


WS = 1.3
WHEEL = (768, 1500, 200)


def shot_wheel(t):
    """'Then the hatch won't open': the round hatch from inside; his hands heave the wheel; nothing; the partner joins."""
    t0 = T["hatch"]
    cam = Cam(768, 1520, 1150)
    fr = bg("P_sphere_cabin", cam, blur=6)
    k = cam.k
    overlay(fr, (4, 10, 20), 0.4)
    lay, d = layer()
    heave = seg(t, t0 + 0.2, t0 + 1.0)
    tug = math.sin(t * 8) * 7 * (0.6 + 0.4 * seg(t, t0, T["half"]))
    sb.hatch_door(d, cam.T, k, WHEEL[0], WHEEL[1], WHEEL[2], spin=6 + tug)
    jn = seg(t, t0 + 0.9, t0 + 1.3)
    g = 10 * math.sin(t * 8)
    hero = base(x=420, y=1740, facing=1, style=HERO_B, face="determined" if t < t0 + 1.2 else "scared", lean=10, ff=(150, 130), fb=(80, 150),
                look=(0.7, -0.2), blink=0.0)
    hero["hf"] = to_local(live(hero), WS, (WHEEL[0] - 190, WHEEL[1] + 40 + g)); hero["hb"] = to_local(live(hero), WS, (WHEEL[0] - 150, WHEEL[1] - 90 - g))
    part = base(x=1116, y=1740, facing=-1, style=PARTNER, face="scared" if jn > 0.5 else "worried", lean=lerp(0, 10, jn), ff=(150, 130), fb=(80, 150),
                look=(-0.7, -0.2), blink=0.0)
    part["hf"] = to_local(live(part), WS, (WHEEL[0] + 190, WHEEL[1] + 40 - g)) if jn > 0.05 else (60, 30)
    part["hb"] = to_local(live(part), WS, (WHEEL[0] + 150, WHEEL[1] - 90 + g)) if jn > 0.05 else (-40, 30)
    puppet(lay, cam, hero, WS, t)
    puppet(lay, cam, part, WS, t)
    flatten(fr, lay, tint=CABINT, shadow=0.25)
    comp_glow(fr, cam, (768, 1500), 420, (255, 70, 60), 0.18 * (0.6 + 0.4 * math.sin(t * 6)))
    vignette(fr, 0.5)
    return fr, dict(sfx=[(t0 + 0.5, "clang"), (t0 + 1.4, "clang")])


def shot_knock(t):
    """'Half an hour': outside at sunset, a diver raps on the aft dome; the big wrist-watch on his arm ticks round."""
    t0 = T["half"]
    cam = Cam(760, 1700, 860)
    fr = bg("P_sunset_sea", cam)
    k = cam.k
    lay, d = layer()
    bob = 10 * math.sin(t * 2.0)
    sub = sb.Frame(860, 1790 + bob, 1.4, 2 * math.sin(t * 1.6))
    sb.mini_sub_back(d, cam.T, k, sub, prop_t=t)
    occ(lay, cam, sub, 125, 70, 1, t, style=HERO_B, face="scared", look=(-0.6, -0.2), hf=(110, -30))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    kn = 0.5 + 0.5 * math.sin(t * 14)
    hp = sub.P(-120, -130)
    hand = sb.diver(d, cam.T, k, hp[0] - 120, hp[1] + 200, 1.2, t, 1, arm=0.7 + 0.3 * kn)
    sp.water_front(lay, cam, t, 1930, amp=12, alpha=185, col=(70, 60, 110), seed=5)
    d = ImageDraw.Draw(lay, "RGBA")
    sw = (t - t0) / (T["atlast"] - t0)
    sp.watch(d, cam.T, k, hand[0] - 30, hand[1] + 110, 46, min(1.0, sw))
    flatten(fr, lay, tint=SUN, shadow=0.1)
    vignette(fr, 0.35)
    ev = [(t0 + 0.05 + 0.22 * i, "knock") for i in range(5)] + [(t0 + 0.2 + 0.4 * i, "tick") for i in range(3)]
    return fr, dict(sfx=ev)


def shot_open(t):
    """'At last, fresh air': the hatch swings open, sunlight floods out, he pops up and gulps the air with a grin."""
    t0 = T["atlast"]
    cam = Cam(740, 1700, 1000)
    fr = bg("P_sunset_sea", cam)
    k = cam.k
    lay, d = layer()
    bob = 10 * math.sin(t * 2.0)
    sub = sb.Frame(740, 1800 + bob, 1.4, 2 * math.sin(t * 1.6))
    pop = seg(t, t0 + 0.1, t0 + 0.45, "snap")
    hp = sub.P(-110, -170)
    sb.mini_sub_back(d, cam.T, k, sub, hatch=pop, prop_t=t)
    hu = seg(t, t0 + 0.4, t0 + 1.1, "out")
    gasp = seg(t, T["fresh"] - 0.2, T["fresh"] + 0.4)
    h = base(x=hp[0] + 30, y=hp[1] + lerp(330, 150, hu), facing=1, style=HERO_B, face="joy" if hu > 0.9 else "hopeful", lean=-6 * gasp, hf=(60 + 60 * hu, -220 * hu), hb=(-80, -200 * hu),
             look=(0.3, -0.6), blink=0.0, ff=(30, 212), fb=(-30, 212))
    occ(lay, cam, sub, 245, 76, 1, t, style=PARTNER, face="happy" if hu > 0.6 else "worried", look=(-0.2, -0.6))
    d = ImageDraw.Draw(lay, "RGBA")
    sb.mini_sub_glass(d, cam.T, k, sub)
    if pop > 0.05:
        puppet_clip(lay, cam, h, 0.55, t, hp[1] + 40)
    sp.water_front(lay, cam, t, 1930, amp=12, alpha=185, col=(70, 60, 110), seed=5)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.rescue_boat(d, cam.T, k, 1180, 1690, s=0.5, facing=-1, t=t, crew=2)
    flatten(fr, lay, tint=SUN, shadow=0.1)
    if pop > 0:
        comp_glow(fr, cam, hp, 520, (255, 240, 170), 0.55 * pop * (1 - 0.3 * hu))
    # a big gulp: breath puffs of warm light
    vignette(fr, 0.3)
    return fr, dict(sfx=[(t0 + 0.08, "latch"), (t0 + 0.12, "whoosh"), (T["fresh"] - 0.1, "breath"), (T["fresh"] + 0.5, "joy")])


DECK_FLOOR = 2300


def deck_set(t, d, k, cam, shut=0.0):
    """Shared set for the last two shots: the little sub on a cradle (hatch open), the record sign on the wall."""
    sub = sb.Frame(980, 2250, 0.75, 0, 1)
    sb.mini_sub_back(d, cam.T, k, sub, hatch=1.0 - shut, prop_t=0)
    d.line([cam.T((660, 2250 + 170 * 0.75 + 20)), cam.T((1320, 2250 + 170 * 0.75 + 20))], fill=INK, width=max(2, int(12 * k)))
    sb.mini_sub_glass(d, cam.T, k, sub)
    bx0, by0, bx1, by1 = 800, 940, 1400, 1350
    pp._poly(d, cam.T, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], (250, 244, 224), k, ow=8)
    return sub


def sign_text(d, k, cam, a):
    bx0, by0, bx1 = 800, 940, 1400
    for i, (txt, sz, col) in enumerate((("DEEPEST SUB", 56, (30, 40, 80)), ("RESCUE EVER", 56, (30, 40, 80)), ("480 m", 84, (214, 52, 46)))):
        ft = font(int(sz * k * (0.85 + 0.15 * a)))
        wtx = ft.getlength(txt)
        cx = cam.T(((bx0 + bx1) / 2, by0 + 78 + i * 98 + (22 if i == 2 else 0)))
        d.text((cx[0] - wtx / 2, cx[1] - sz * k * 0.5), txt, font=ft, fill=col + (int(255 * max(0.4, a)),))


def shot_deck(t):
    """'You survived the deepest submarine rescue ever': back on deck in a foil blanket, the crew cheers, the record on the wall."""
    t0 = T["survived"]
    cam = cam_keys(t, [(t0 - 2.0, 980, 1850, 1250, "lin"), (T["nxt"], 960, 1850, 1150, "io")])
    fr = bg("P_ship_deck", cam)
    k = cam.k
    lay, d = layer()
    cheer = lambda ph: 0.5 + 0.5 * math.sin(t * 7 + ph)                          # noqa: E731
    deck_set(t, d, k, cam)
    sign_text(d, k, cam, seg(t, t0 - 0.1, t0 + 0.4, "out"))
    hero = base(x=620, y=DECK_FLOOR - 0.95 * rig.HIP_H, facing=1, style=HERO_B, face="joy" if t < t0 + 2.0 else "happy", lean=-4,
                hf=(40, 30), hb=(-20, 40), look=(-0.5, -0.4), blink=blink(t, 0.6))
    hero["hf"] = (40 + 40 * cheer(0), -180 - 20 * cheer(0)) if False else (70, 30)
    neck = rig.world_point(live(hero), 0.95, rig.solve(live(hero))["N"])
    sp.foil_blanket(d, cam.T, k, neck, s=0.95, t=t, part="back", facing=1)
    puppet(lay, cam, hero, 0.95, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.foil_blanket(d, cam.T, k, neck, s=0.95, t=t, part="front", facing=1)
    for i, (cx, sty, ph) in enumerate(((1330, CREW, 0.0), (1450, CREW3, 1.1), (330, CREW2, 2.2))):
        c = base(x=cx, y=DECK_FLOOR + 10 * i - 0.8 * rig.HIP_H, facing=-1 if cx > 800 else 1, style=sty, face="happy", look=(-0.5 if cx > 800 else 0.5, -0.3),
                 hf=(140, -250 - 20 * cheer(ph)), hb=(-130, -250 - 20 * cheer(ph + 1.7)), blink=blink(t, ph), open_f=True, open_b=True, ff=(26, 212), fb=(-26, 212))
        puppet(lay, cam, c, 0.8, t)
    flatten(fr, lay, tint=SUN, shadow=0.3, sdir=(14, 10))
    vignette(fr, 0.25)
    return fr, dict(sfx=[(t0 + 0.05, "joy")])


def shot_end(t):
    """The button: he turns his head to the hatch, deadpan; a punch-in on his eyes; the hatch creaks shut by itself."""
    t0, tc = T["nxt"], T["chk"]
    cam = cam_keys(t, [(t0, 960, 1850, 1150, "lin"), (tc - 0.5, 960, 1850, 1150, "io"), (tc + 0.5, 960, 1850, 1150, "io")])
    fr = bg("P_ship_deck", cam)
    k = cam.k
    lay, d = layer()
    shut = seg(t, tc + 0.1, tc + 0.4, "in")
    deck_set(t, d, k, cam, shut)
    sign_text(d, k, cam, 1.0)
    look = seg(t, t0 + 0.8, tc - 0.4, "io")
    hero = base(x=620, y=DECK_FLOOR - 0.95 * rig.HIP_H, facing=1, style=HERO_B, face="annoyed", lean=-2, hf=(70, 30), hb=(-20, 40),
                look=(lerp(-0.8, 1.0, look), lerp(-0.1, 0.0, look)), blink=blink(t, 0.6, 3.0), head=5 * look)
    pt = seg(t, tc - 0.7, tc - 0.15, "out")                                     # he points / taps at the hatch: "check the hatch"
    tgt = (1060, 2060 - 40 * abs(math.sin((t - tc) * 8)) * seg(t, tc - 0.1, tc + 0.1))
    lt = to_local(live(hero), 0.95, tgt)
    hero["hf"] = (lerp(70, lt[0], pt), lerp(30, lt[1], pt)); hero["open_f"] = pt > 0.5
    hero["lean"] = -2 + 8 * pt
    neck = rig.world_point(live(hero), 0.95, rig.solve(live(hero))["N"])
    sp.foil_blanket(d, cam.T, k, neck, s=0.95, t=t, part="back", facing=1)
    puppet(lay, cam, hero, 0.95, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sp.foil_blanket(d, cam.T, k, neck, s=0.95, t=t, part="front", facing=1)
    for i, (cx, sty, ph) in enumerate(((1330, CREW, 0.0), (1450, CREW3, 1.1))):
        c = base(x=cx, y=DECK_FLOOR + 10 * i - 0.8 * rig.HIP_H, facing=-1, style=sty, face="happy" if t < tc else "surprised", look=(-0.5, -0.3),
                 hf=(140 * max(0, 1 - (t - t0) * 0.7) + 40, -250 * max(0, 1 - (t - t0) * 0.7) + 30), hb=(-30, 30), blink=blink(t, ph), open_f=True)
        puppet(lay, cam, c, 0.8, t)
    flatten(fr, lay, tint=SUN, shadow=0.3, sdir=(14, 10))
    vignette(fr, 0.3 + 0.3 * seg(t, tc, tc + 1.0))
    return fr, dict(sfx=[(tc + 0.35, "creak"), (tc + 0.4, "thud")])


SHOTS = [
    (0, shot_hook), (T["air"], shot_gauge), (T["rope"], shot_hoist), (T["yanks"], shot_flood), (T["sink"], shot_sink),
    (T["upside"], shot_upside), (T["nodiver"], shot_diver), (T["save"], shot_still), (T["ration"], shot_fan), (T["carbon"], shot_co2),
    (T["head"], shot_head), (T["above"], shot_ships), (T["toward"] + 0.2, shot_hero_up), (T["one"], shot_rope), (T["another"], shot_leak), (T["third"], shot_robot),
    (T["then"], shot_hook_up), (T["robot"], shot_second), (T["slowly"], shot_rise), (T["after"], shot_ascent), (T["surf"], shot_surface),
    (T["oxy"], shot_red), (T["hatch"], shot_wheel), (T["half"], shot_knock), (T["atlast"], shot_open), (T["survived"], shot_deck),
    (T["nxt"], shot_end),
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
           "breath": [("breath", {"gain": 1.4})], "tick": [("click", {"gain": 0.35})], "click": [("click", {"gain": 0.5})],
           "thud": [("thud", {"strength": 0.7})], "horn": [("horn", {})], "boat": [("boat", {})], "heli": [("heli", {})],
           "hum": [("hum", {})], "creak": [("creak", {})], "boom": [("boom", {})], "rumble": [("rumble", {})],
           "knock": [("knock", {})], "clang": [("clang", {})], "heartbeat": [("heartbeat", {})], "crash": [("crash", {})],
           "scrape": [("scrape", {})], "chime": [("chime", {})], "latch": [("latch", {})], "joy": [("joy", {})]}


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
    beds = [[0, "underwater"], [T["air"], "room"], [T["rope"], "high_wind"], [T["yanks"], "ocean_night"], [T["sink"], "underwater"],
            [T["nodiver"], "underwater"], [T["save"], "room"], [T["above"], "ocean_night"], [T["one"], "underwater"],
            [T["slowly"], "underwater"], [T["surf"], "sea_dawn"], [T["oxy"], "room"], [T["atlast"], "sea_dawn"], [T["survived"], "pool"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 78, "cues": [[0, "mystery"], [T["yanks"], "hit"], [T["sink"], "mystery"],
                                                                              [T["save"], "tense"], [T["above"], "mystery"], [T["then"], "tense"],
                                                                              [T["slowly"], "mystery"], [T["atlast"], "playful"], [T["nxt"], "playful"],
                                                                              [T["chk"] + 0.5, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "your_submarine_sank_ep12.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "your_submarine_sank_ep12.mp4", OUT / "sub_final.mp4", "--start", "1.0")
    os.replace(OUT / "sub_final.mp4", OUT / "your_submarine_sank_ep12.mp4")
    print("done", OUT / "your_submarine_sank_ep12.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
