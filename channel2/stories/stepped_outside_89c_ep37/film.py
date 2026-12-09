""""What if you stepped outside at -89 C, the coldest place on Earth?" (Channel 2, episode 37, 2026-12-09)

python3 channel2/stories/stepped_outside_89c_ep37/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md. Same method as the cruise baseline: painted plates (plates/, free CPU generator)
+ the cut-out hero and props drawn in code (channel2/puppet, ice_props), every cut anchored to the words of Joey's take.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402,F401
import plane_props as pp                                            # noqa: E402
import ice_props as ip                                              # noqa: E402
import sea_props as sp                                              # noqa: E402
from props import h01, font, shade                                  # noqa: E402
from actions import STAND, ease, blink, walk                        # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 1.4
DUR = WORDS[-1]["e"] + TAIL
INK = rig.INK
TITLE = "stepped_outside_89c_ep37"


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
    vostok=at("Vostok"), antarctica=at("Antarctica"), july=at("July"), step=at("Step outside"), snow=at("to snow"),
    breathe=at("You breathe out"), freezes=at("freezes"), crackles=at("crackles"), siberia=at("In Siberia"),
    whisper=at("whisper of stars"), stars=at("of stars") + 0.4, lashes=at("Your eyelashes"), frost=at("frost"),
    goggles=at("Your goggles"), iceup=at("ice up"), now=at("Now throw"), mug=at("a mug"), doesnt=at("It doesnt splash"),
    splash=at("splash"), bursts=at("It bursts"), crystals=at("ice crystals"), phone=at("Your phone"), dead=at("Dead"),
    cold=at("Cold slows"), chem=at("chemistry"), so=at("so the phone"), empty=at("its empty"), station=at("The station"),
    km=at("kilometres"), onice=at("on the ice"), winter=at("its winter"), sixty=at("sixtysix"), run=at("So you run"),
    door=at("for the door"), inside=at("Inside"), thaw=at("you thaw"), heater=at("by the heater"), wakes=at("Your phone wakes"),
    wake=at("wakes"), killed=at("The cold never"), asleep=at("just asleep"), where=at("where even"), nap=at("needs a nap"),
    end=WORDS[-1]["e"],
)
T["minus2"] = at("Minus", after=56)
LEAD = 0.35                                                          # cuts land just before the words they illustrate


# ------------------------------------------------------------------ helpers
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
        return clamp_cam(Cam(*keys[0][1:4]))
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = seg(t, a[0], b[0], b[4])
            return clamp_cam(Cam(lerp(a[1], b[1], u), lerp(a[2], b[2], u), lerp(a[3], b[3], u)))
    return clamp_cam(Cam(*keys[-1][1:4]))


_PL = {}


def plate(name):
    if name not in _PL:
        _PL[name] = Image.open(PLATES / f"{name}.png").convert("RGB").resize((RW, RH), Image.LANCZOS)
    return _PL[name]


def bg(name, cam, blur=0.0, shake=(0, 0)):
    """The cam is always clamped to the painted plate (no edges ever show), so callers must use the returned camera."""
    c = clamp_cam(Cam(cam.cx + shake[0], cam.cy + shake[1], cam.vw))
    im = plate(name).resize((OW, OH), Image.BILINEAR, box=(c.x0, c.y0, c.x0 + c.vw, c.y0 + c.vh))
    return (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).convert("RGBA")


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay, "RGBA")


COLD = (0.95, 0.98, 1.04)           # puppets in the bright polar light: a touch cool
DUSK = (0.84, 0.88, 1.0)
WARM = (1.04, 0.95, 0.84)


def flatten(frame, lay, tint=COLD, shadow=0.22, sdir=(8, 12), scol=(40, 70, 130), fx=None):
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), scol + (0,))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(8)))
        frame.alpha_composite(sh, sdir)
    small = Image.merge("RGBA", (r.point(lambda v: min(255, int(v * tint[0]))), g.point(lambda v: min(255, int(v * tint[1]))),
                                 b.point(lambda v: min(255, int(v * tint[2]))), a))
    frame.alpha_composite(small)
    if fx is not None:                                   # soft effects (breath, snow, sparkle) take no drop shadow and no tint
        frame.alpha_composite(fx.resize((OW, OH), Image.LANCZOS))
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


def overlay(fr, col, a):
    if a > 0:
        fr.alpha_composite(Image.new("RGBA", fr.size, col + (int(255 * min(1, a)),)))
    return fr


def vignette(fr, amount, col=(10, 24, 60)):
    if amount <= 0:
        return fr
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.15, -OH * 0.08, OW * 1.15, OH * 1.08), fill=255)
    dark = Image.new("RGBA", fr.size, col + (255,))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(150))).point(lambda x: int(x * amount)))
    fr.alpha_composite(dark)
    return fr


def cshadow(fr, cam, x, y, w, a=0.38, col=(50, 80, 140)):
    """A soft contact shadow on the ground under a figure (world x, y = feet line, w = world width)."""
    c = cam.S((x, y)); wp = w * OW / cam.vw
    pad = int(wp) + 40
    sh = Image.new("RGBA", (2 * pad, 2 * pad), col + (0,))
    ImageDraw.Draw(sh).ellipse((pad - wp / 2, pad - wp * 0.07, pad + wp / 2, pad + wp * 0.07), fill=col + (int(255 * a),))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    fr.alpha_composite(sh, (int(c[0] - pad), int(c[1] - pad)))


def glow(fr, cam, x, y, r, col=(255, 190, 90), strength=0.4, squash=1.0):
    c = cam.S((x, y))
    fr.alpha_composite(ip.radial_glow(fr.size, c, r * OW / cam.vw, col, strength, squash))


def ftext(fr, xy, text, size, fill=(255, 255, 255), stroke=(20, 50, 110), sw=None):
    sw = sw if sw is not None else max(3, int(size * 0.12))
    ImageDraw.Draw(fr).text(xy, text, font=font(size), fill=fill, stroke_width=sw, stroke_fill=stroke, anchor="mm")


def flash_cold(fr, a):
    if a > 0:
        overlay(fr, (255, 255, 255), a)


# ------------------------------------------------------------------ the cast (hero locked: only the parka colours change)
HERO = dict(pack=False, compass=False, stripes=False, hood=True, fur=(246, 242, 236), hair_scale=1.0,
            colors=dict(hoodie=(214, 48, 54), hoodie_dk=(168, 34, 42), pants=(54, 66, 96), pants_dk=(40, 50, 78)))
MATE = dict(pack=False, compass=False, stripes=False, hood=True, fur=(210, 190, 160), hair_scale=1.0, beard=(70, 46, 30),
            colors=dict(hoodie=(240, 172, 44), hoodie_dk=(200, 130, 30), pants=(60, 70, 60), pants_dk=(46, 54, 46),
                        skin=(222, 170, 126), skin_dk=(196, 146, 104)))
VILLAGER = dict(pack=False, compass=False, stripes=False, hood=True, hood_col=(128, 84, 52), fur=(232, 214, 190), hair_scale=1.0,
                colors=dict(hoodie=(128, 84, 52), hoodie_dk=(96, 62, 38), pants=(70, 50, 40), pants_dk=(54, 38, 30),
                            skin=(222, 170, 126), skin_dk=(196, 146, 104)))


def hand(p, s, key="hf"):
    return rig.world_point(live(p), s, p[key])


# ================================================================== shots
def shot_hook(t):
    """Frame 0: the hero huge in a red parka, awed, glittering breath; the thermometer on the board at -89.2; a tiny red station
    on the horizon. Slow push-in from low."""
    cam = Cam(560, 1380, lerp(900, 800, seg(t, 0, T["vostok"] - LEAD, "lin")))
    fr = bg("P_plain", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, hx = 1.3, 2000, 520
    ip.blow_snow(fx, cam, t, 1900, 2150, n=22, speed=1500, alpha=100, seed=1, length=360)
    hx += 3.5 * math.sin(t * 41)                                                  # constant shiver
    hero = base(x=hx, y=fy - rig.HIP_H * s + 2 * math.sin(t * 37 + 1), facing=1, lean=2 + 2 * math.sin(t * 1.4), hf=(210, -80 + 25 * math.sin(t * 1.6)),
                hb=(-190, -120 + 20 * math.sin(t * 1.6 + 1)), ff=(30, 212), fb=(-30, 212), face="hopeful", mouth="O", look=(0.4, -0.5),
                style=HERO, blink=blink(t, 0.9), open_f=True, open_b=True)
    cshadow(fr, cam, hx, fy + 10, 300)
    J, _ = puppet(lay, cam, hero, s, t)
    mouth = rig.head_point(live(hero), s, (95, 50))
    ip.breath(fx, cam, mouth, t, 0.95, 1, frozen=0.9, size=1.5, seed=3)
    ip.frost_clumps(fx, cam, live(hero), s, 0.5, seed=2)
    ip.thermometer(lay, cam, 880, fy + 10, 600, -89.2, lo=-100, hi=0, s=1.1, lx=-120)
    ip.diamond_dust(fx, cam, t, n=34, seed=5, wind=(60, 25), size=9)
    flatten(fr, lay, fx=fx)
    ftext(fr, (OW / 2, 590), "−89°C", 190, fill=(255, 255, 255), stroke=(24, 70, 150), sw=14)
    vignette(fr, 0.25)
    return fr, {}


def lens_inset(fr, c, r, draw_fn, bgcol=(214, 232, 248)):
    """A magnifier circle laid on the frame (feathered edge, white rim); draw_fn(lay2, cam2) paints it in FRAME px."""
    cam2 = Cam(OW / 2, OH / 2, OW)
    lay2, _ = layer()
    draw_fn(lay2, cam2)
    ins = Image.new("RGBA", (OW, OH), bgcol + (255,))
    ins.alpha_composite(lay2.resize((OW, OH), Image.LANCZOS))
    mask = Image.new("L", (OW, OH), 0)
    ImageDraw.Draw(mask).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2.5))
    fr.paste(ins, (0, 0), mask)
    dd = ImageDraw.Draw(fr)
    dd.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(255, 255, 255), width=10)
    dd.ellipse((c[0] - r - 6, c[1] - r - 6, c[0] + r + 6, c[1] + r + 6), outline=(40, 80, 150), width=4)


def shot_aerial(t):
    """Vostok from the air: the camera drifts in on the speck of a station; a magnifier shows the thermometer ticking to -89.2."""
    t0, t1 = T["vostok"] - LEAD, T["step"] - LEAD
    cam = cam_keys(t, [(t0, 768, 1480, 1536, "lin"), (T["july"], 770, 1180, 820, "io"), (t1, 762, 1040, 600, "io")])
    fr = bg("P_aerial", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    ip.blow_snow(fx, cam, t, cam.y0, cam.y0 + cam.vh, n=46, speed=1700, alpha=120, seed=2, length=420)
    sx, sy = 770, 1000                                                         # the Stevenson screen beside the station
    ip.stevenson(lay, cam, sx + 80, sy + 14, s=0.42)
    flatten(fr, lay, fx=fx, shadow=0.0)
    show = seg(t, T["antarctica"], T["antarctica"] + 0.5, "out")
    if show > 0:
        c = (540, 520); r = 240 * show
        sc = cam.S((sx + 80, sy - 40))
        dd = ImageDraw.Draw(fr)
        dd.line([(c[0], c[1] + r), sc], fill=(255, 255, 255), width=5)
        val = lerp(-40, -89.2, seg(t, T["july"], T["step"] - 0.7, "io"))
        lens_inset(fr, c, r, lambda l2, c2: _lens_thermo(l2, c2, c, val))
    for txt, ts, yy in (("VOSTOK STATION", T["vostok"], 1180), ("ANTARCTICA", T["antarctica"], 1262), ("JULY 1983", T["july"], 1344)):
        a = seg(t, ts, ts + 0.25, "out")
        if a > 0:
            ftext(fr, (OW / 2, yy + 18 * (1 - a)), txt, 62 if txt != "JULY 1983" else 74, fill=(255, 255, 255) if a > 0.5 else (230, 240, 255),
                  stroke=(24, 60, 130), sw=9)
    vignette(fr, 0.2)
    return fr, {}


def _lens_thermo(l2, c2, c, val):
    ip.thermometer(l2, c2, c[0] - 80, c[1] + 190, 380, val, lo=-100, hi=0, s=0.95, lx=185)


def shot_hatch(t):
    """The hatch: the door opens on warm light, he hesitates in the doorway, steps out with a steaming mug; the door slams and
    frost flakes fall from the icicles."""
    t0, t1 = T["step"] - LEAD, T["breathe"] - LEAD
    cam = cam_keys(t, [(t0, 760, 1480, 1180, "lin"), (T["step"] + 1.3, 820, 1500, 1150, "io"), (t1, 930, 1520, 1000, "io")])
    fr = bg("P_hatch", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    op = seg(t, t0 + 0.15, t0 + 0.75) * (1 - seg(t, T["step"] + 1.3, T["step"] + 1.5, "snap"))
    door = (505, 545, 1005, 1905)
    ip.door_open(lay, cam, *door, u=op)
    s = 1.75
    fy = 2090
    go = seg(t, T["step"] + 0.3, T["step"] + 1.5)                               # he steps out
    x = lerp(740, 1010, go)
    ff, fb, bob, sw_, spd = walk(t, stride=55, period=0.9, lift=22)
    step_on = 1.0 if 0 < go < 1 else 0.0
    face = "worried" if go < 0.1 else ("determined" if go < 1 else "surprised")
    hero = base(x=x, y=fy - rig.HIP_H * s + bob * step_on, facing=1, lean=lerp(0, 6, go),
                ff=ff if step_on else (26, 212), fb=fb if step_on else (-26, 212),
                hf=(120, -70 + 10 * math.sin(t * 2)), hb=(-40 - 20 * sw_ * step_on, 20), face=face, look=(0.8, 0.1),
                style=HERO, goggles=0.0, blink=blink(t, 0.7), open_b=False)
    if op > 0.2 and go < 0.05:
        cshadow(fr, cam, x, fy + 8, 380, 0.25)
    else:
        cshadow(fr, cam, x, fy + 8, 380, 0.38)
    J, _ = puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    hp = rig.world_point(live(hero), s, hero["hf"])
    ip.mug(d, cam.T, cam.k, hp[0] + 10, hp[1] + 50 * s * 0.6, s=1.7, steam=1.0, t=t)
    ip.frost_clumps(fx, cam, live(hero), s, 0.35 * go, seed=4)
    if t > T["step"] + 1.5:                                                     # the slam shakes frost off the frame
        u = t - T["step"] - 1.5
        for i in range(30):
            fx_ = 480 + 560 * h01(i, 41); fy2 = 420 + 80 * h01(i, 42) + 700 * (u * (0.6 + h01(i, 43))) ** 1.4
            if fy2 < 2200 and u < 1.9:
                ip.sparkle(ImageDraw.Draw(fx, 'RGBA'), cam.T((fx_, fy2)), (8 + 12 * h01(i, 44)) * cam.k, (255, 255, 255, int(235 * max(0, 1 - u / 1.9))))
    ip.diamond_dust(fx, cam, t, n=20, seed=6, wind=(25, 30), size=8)
    flatten(fr, lay, fx=fx)
    glow(fr, cam, 760, 1500, 700, (255, 190, 100), 0.30 * op, 1.4)
    vignette(fr, 0.25)
    return fr, {}


def shot_breath(t):
    """Macro on his face: the breath puffs out, freezes to sparkles and crackles; a bundled researcher behind cups an ear and grins."""
    t0 = T["breathe"] - LEAD
    s = 1.75
    hx, fy = 700, 2000
    hero = base(x=hx, y=fy - rig.HIP_H * s, facing=1, lean=3 + 4 * math.sin(t * 1.2), hf=(60, 40), hb=(-60, 40),
                face="surprised" if t < T["freezes"] else "happy", mouth="O" if t < T["freezes"] + 0.2 else None,
                look=(0.9, -0.3), style=HERO, blink=blink(t, 0.4), lash=None)
    hc = rig.head_point(live(hero), s, (30, 10))
    cam = cam_keys(t, [(t0, hc[0] - 20, hc[1], 1150, "lin"), (T["crackles"] + 0.4, hc[0] + 10, hc[1] - 10, 950, "io")])
    fr = bg("P_frostsky", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    ms = 1.4                                                                      # the researcher, behind, cupping an ear
    rx = hx - 330
    rs = base(x=rx, y=fy - rig.HIP_H * ms, facing=1, lean=-2, hf=(130, -330 + 20 * math.sin(t * 6)), hb=(-40, 30),
              face="happy" if t > T["crackles"] - 0.4 else "neutral", look=(0.9, -0.5), style=MATE, blink=blink(t, 1.1))
    puppet(lay, cam, rs, ms, t)
    flatten(fr, lay, fx=fx, shadow=0.0)
    lay, d = layer()
    fx = layer()[0]
    puppet(lay, cam, hero, s, t)
    mouth = rig.head_point(live(hero), s, (95, 50))
    ex = seg(t, T["breathe"] + 0.15, T["breathe"] + 0.6, "out")
    ip.breath(fx, cam, mouth, t, ex, 1, frozen=seg(t, T["breathe"] + 0.7, T["freezes"] + 0.2), size=1.6, seed=7)
    if T["crackles"] - 0.05 < t < T["crackles"] + 1.6:                             # the crackle: little star flashes snap in the air
        dd = ImageDraw.Draw(fx, "RGBA")
        for i in range(16):
            ts = T["crackles"] + 0.09 * i
            if 0 < t - ts < 0.22:
                px = mouth[0] + 110 + 330 * h01(i, 71); py = mouth[1] - 150 + 330 * h01(i, 72)
                ip.sparkle(dd, cam.T((px, py)), (26 + 26 * h01(i, 73)) * cam.k, (255, 255, 255, 255))
    ip.frost_clumps(fx, cam, live(hero), s, 0.5, seed=8)
    flatten(fr, lay, fx=fx)
    vignette(fr, 0.3)
    return fr, {}


def shot_siberia(t):
    """Siberia: a fur-hatted villager under the aurora breathes out; the sparkle drifts up into the stars as the camera tilts up."""
    t0, t1 = T["siberia"] - LEAD, T["lashes"] - LEAD
    cam = cam_keys(t, [(t0, 640, 1860, 900, "lin"), (T["whisper"] - 0.2, 660, 1760, 860, "io"), (T["stars"], 700, 900, 880, "io"), (t1, 700, 820, 900, "lin")])
    fr = bg("P_stars", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, vx = 1.45, 2560, 640
    ear = seg(t, T["whisper"] - 0.1, T["whisper"] + 0.4)
    vil = base(x=vx, y=fy - rig.HIP_H * s, facing=1, lean=lerp(-2, -8, ear), hf=(lerp(60, 90, ear), lerp(30, -330, ear)), hb=(-40, 30),
               face="happy" if ear > 0.5 else "neutral", look=(0.6, -0.9), style=VILLAGER, blink=blink(t, 0.8))
    cshadow(fr, cam, vx, fy + 8, 330, 0.3, (30, 40, 90))
    puppet(lay, cam, vil, s, t)
    mouth = rig.head_point(live(vil), s, (95, 50))
    # breath leaves him once, then its sparkle rises all the way into the stars
    br = seg(t, t0 + 0.3, t0 + 0.9, "out") * (1 - seg(t, T["whisper"] - 0.5, T["whisper"] + 0.2))
    ip.breath(fx, cam, mouth, t, br, 1, frozen=br, size=1.4, seed=9)
    dd = ImageDraw.Draw(fx, "RGBA")
    for i in range(34):
        ts = T["siberia"] + 0.5 + 0.1 * i
        u = (t - ts) / 3.2
        if 0 < u < 1:
            x = mouth[0] + 150 + 130 * math.sin(u * 4 + i) + 200 * (h01(i, 81) - 0.5) * u
            y = mouth[1] - 900 * u * (0.7 + 0.5 * h01(i, 82)) - 60
            ip.sparkle(dd, cam.T((x, y)), (14 + 10 * h01(i, 83)) * cam.k * (0.7 + 0.5 * math.sin(t * 8 + i) ** 2), (255, 255, 255, int(255 * (1 - u ** 3))))
    ip.diamond_dust(fx, cam, t, n=26, seed=11, wind=(20, -40), size=9, alpha=170)
    flatten(fr, lay, fx=fx, tint=DUSK, shadow=0.0)
    ts_ = seg(t, t0 + 0.1, t0 + 0.5, "out")
    if ts_ > 0:
        ftext(fr, (OW / 2, 330 + 20 * (1 - ts_)), "SIBERIA", 92, fill=(255, 255, 255), stroke=(18, 30, 84), sw=11)
    vignette(fr, 0.3, (4, 8, 30))
    return fr, {}


def shot_lashes(t):
    """Tight close-up: lashes whiten one by one with slow blinks; he pulls goggles down and they ice over from the edges to a slit."""
    t0 = T["lashes"] - LEAD
    s = 2.3
    hx, fy = 700, 2400
    lash = seg(t, T["lashes"] + 0.3, T["frost"] + 0.8, "lin")
    gog = None
    ice = 0.0
    if t >= T["goggles"] - 0.1:
        gog = 0.0
        ice = seg(t, T["goggles"] + 0.5, T["iceup"] + 0.5, "lin")
        gog = ice
    bl = 0.0
    cyc = (t - t0) % 1.5
    if cyc < 0.35 and lash > 0.1:
        bl = math.sin(math.pi * cyc / 0.35)
    hero = base(x=hx, y=fy - rig.HIP_H * s, facing=1, lean=2, hf=(60, 40), hb=(-60, 40), face="worried" if t < T["goggles"] else "determined",
                look=(0.7, 0.0), style=HERO, blink=bl, lash=lash if gog is None else None, goggles=gog)
    hc = rig.head_point(live(hero), s, (30, -8))
    cam = cam_keys(t, [(t0, hc[0] + 40, hc[1], 1050, "lin"), (T["iceup"] + 0.5, hc[0] + 50, hc[1] + 6, 900, "io")])
    fr = bg("P_frostsky", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    puppet(lay, cam, hero, s, t)
    ip.frost_clumps(fx, cam, live(hero), s, 0.35 + 0.65 * lash, seed=12)
    ip.diamond_dust(fx, cam, t, n=28, seed=13, wind=(80, 30), size=10, alpha=190)
    flatten(fr, lay, fx=fx)
    ip.frost_edges(fr, 0.25 + 0.75 * seg(t, t0, T["iceup"] + 0.6), t, seed=3)
    vignette(fr, 0.3, (20, 60, 120))
    return fr, {}


def shot_throw(t):
    """Side wide against the pale sky: he winds up and flings the boiling water in an arc; the stream slows in mid-air."""
    t0, t1 = T["now"] - LEAD, T["bursts"] - LEAD
    cam = cam_keys(t, [(t0, 700, 1760, 1250, "lin"), (t1, 780, 1740, 1200, "io")])
    fr = bg("P_pale", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, hx = 1.15, 2230, 450
    wind = seg(t, T["now"] + 0.2, T["mug"] + 0.8, "io")
    thr = seg(t, T["doesnt"] - 0.55, T["doesnt"] - 0.25, "snap")
    hf = (lerp(lerp(120, -150, wind), 260, thr), lerp(lerp(-70, -330, wind), -170, thr))
    hero = base(x=hx, y=fy - rig.HIP_H * s, facing=1, lean=lerp(lerp(0, -12, wind), 16, thr), hf=hf, hb=(-70, 10),
                ff=(lerp(26, 70, thr), 212), fb=(lerp(-26, -80, thr), 212),
                face="determined" if thr < 0.5 else "annoyed", look=(1, -0.3), style=HERO, goggles=1.0, blink=blink(t, 0.5))
    cshadow(fr, cam, hx, fy + 8, 300, 0.3)
    J, _ = puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    hp = rig.world_point(live(hero), s, hero["hf"])
    ip.mug(d, cam.T, cam.k, hp[0] + 6, hp[1] + 50 * s * 0.6, ang=lerp(0, 70, thr), s=1.3, steam=1.0 - 0.7 * thr, t=t, full=thr < 0.2)
    tt = T["doesnt"] - 0.3
    thp = rig.world_point(live(dict(hero, hf=(260, -170), lean=16)), s, (260, -170))
    p0 = (thp[0] + 40, thp[1] - 10); pe = (1090, 1700)
    path = lambda f: (lerp(p0[0], pe[0], f), lerp(p0[1], pe[1], f) - 340 * math.sin(math.pi * f) * (1 - f * 0.3))   # noqa: E731
    warp = tt + (t - tt) if t < T["splash"] else T["splash"] + (t - T["splash"]) * 0.45
    ip.water_stream(fx, cam, path, tt, warp, 1.6, freeze=seg(t, T["splash"] - 0.1, T["bursts"], "lin") * 0.8, n=60, s=1.8)
    ip.frost_clumps(fx, cam, live(hero), s, 0.6, seed=14)
    ip.diamond_dust(fx, cam, t, n=40, seed=15, wind=(35, 20), size=9, alpha=170)
    flatten(fr, lay, fx=fx)
    vignette(fr, 0.2)
    return fr, {}


def shot_burst(t):
    """Slow motion, low angle: the water bursts into a huge ice-crystal cloud that falls as snow on his shoulders; his jaw drops
    and the researcher cheers. The episode's one big sound hit."""
    t0, t1 = T["bursts"] - LEAD, T["phone"] - LEAD
    tb = T["bursts"] + 0.05
    cam = cam_keys(t, [(t0, 790, 1820, 1300, "lin"), (t1, 790, 1790, 1200, "io")])
    fr = bg("P_pale", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, hx = 1.15, 2230, 450
    drop = seg(t, tb, tb + 0.4, "out")
    hero = base(x=hx, y=fy - rig.HIP_H * s, facing=1, lean=lerp(16, -6, seg(t, tb, tb + 1.0)), hf=(lerp(260, 180, drop), lerp(-170, -120, drop)),
                hb=(lerp(-70, -150, drop), lerp(10, -240, drop)), ff=(70, 212), fb=(-80, 212), face="shock", mouth="scream" if drop > 0.3 else "O",
                look=(1, -0.6), style=HERO, goggles=1.0, blink=0, open_b=True)
    cshadow(fr, cam, hx, fy + 8, 330, 0.3)
    cs = 1.1
    cx_ = 1180
    cheer = 0.5 + 0.5 * math.sin(t * 7)
    mate = base(x=cx_, y=fy - rig.HIP_H * cs, facing=-1, lean=-4, hf=(150, -380 - 40 * cheer), hb=(-150, -360 + 40 * cheer),
                ff=(26, 212 - 30 * cheer), fb=(-26, 212), face="joy", look=(-1, -0.4), style=MATE, open_f=True, open_b=True)
    cshadow(fr, cam, cx_, fy + 8, 300, 0.3)
    puppet(lay, cam, mate, cs, t)
    puppet(lay, cam, hero, s, t)
    u = (t - tb) / 2.9
    ip.ice_burst(fx, cam, lerp(830, 600, seg(u, 0.1, 0.9)), lerp(1560, 1640, seg(u, 0.2, 1.0)), u, s=0.9, seed=2)
    ip.frost_clumps(fx, cam, live(hero), s, 0.6 + 0.4 * seg(t, tb + 0.6, tb + 2.2), seed=14)
    dd = ImageDraw.Draw(fx, "RGBA")
    for i in range(46):                                                         # the crystals settle as snow around him
        ts = tb + 0.5 + 0.05 * i
        uu = (t - ts) / 2.0
        if 0 < uu < 1:
            x = hx - 100 + 440 * h01(i, 91) + 80 * math.sin(uu * 3 + i)
            y = 1500 + 120 * h01(i, 92) + 620 * uu * uu
            ip.sparkle(dd, cam.T((x, y)), (10 + 12 * h01(i, 93)) * cam.k, (255, 255, 255, int(240 * (1 - uu * 0.7))), edge=(110, 160, 225, 230))
    flatten(fr, lay, fx=fx)
    if tb <= t < tb + 0.08:
        flash_cold(fr, 0.55)
    vignette(fr, 0.25)
    return fr, {}


def shot_phone(t):
    """Phone insert: the battery drains green -> red -> black in his mitten; then punch in to his deadpan face, goggles iced over."""
    t0, t1 = T["phone"] - LEAD, T["dead"] - 0.1
    if t < t1:
        cam = Cam(760, 1420, 1050)
        fr = bg("P_hatch", cam, blur=6)
        cam = clamp_cam(cam)
        lay, d = layer()
        fx = layer()[0]
        u = 1 - seg(t, T["phone"] + 0.1, T["dead"] - 0.35, "lin")
        shake = 6 * math.sin(t * 22) * seg(t, T["phone"] + 0.6, T["dead"] - 0.2) if u > 0 else 0
        dd = ImageDraw.Draw(lay, "RGBA")
        px, py = 760 + shake, 1420
        mode = "battery" if u > 0.02 else "empty"
        ang = 6 * math.sin(t * 9) * seg(t, T["phone"] + 0.6, T["dead"] - 0.2)
        # his gloved hand holds it from below: sleeve up from the frame edge, palm behind, fingers + thumb wrapped round the phone
        sk = (222, 170, 126)
        ip.phone_big(lay, cam, px, py, 2.4, ang, mode=mode, u=u, t=t, frost=0.35)
        dd = ImageDraw.Draw(lay, "RGBA")
        pp._poly(dd, cam.T, [(px - 150, 2040), (px + 150, 2040), (px + 230, 2500), (px - 230, 2500)], (214, 48, 54), cam.k, ow=7)
        pp._poly(dd, cam.T, [(px - 160, 2000), (px + 160, 2000), (px + 160, 2060), (px - 160, 2060)], (168, 34, 42), cam.k, ow=7)
        pp._poly(dd, cam.T, [(px - 120, 1880), (px + 120, 1880), (px + 130, 2010), (px - 130, 2010)], sk, cam.k, ow=7)
        for fx_ in (-96, -48, 0, 48):
            ip._poly(dd, cam.T, ip.rrect(px + fx_ - 26, 1800, px + fx_ + 26, 1930, 24), sk, cam.k, ow=6)
        ip._poly(dd, cam.T, ip.rrect(px + 74, 1790, px + 150, 1900, 30), sk, cam.k, ow=6)
        flatten(fr, lay, fx=fx)
        vignette(fr, 0.35, (10, 30, 70))
        return fr, {}
    k_ = seg(t, t1, t1 + 0.25, "snap")
    cam = cam_keys(t, [(t1, 820, 1560, 1000, "lin"), (T["cold"] - LEAD, 830, 1550, 860, "io")])
    fr = bg("P_hatch", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, hx = 1.7, 2110, 560
    hero = base(x=hx, y=fy - rig.HIP_H * s, facing=1, lean=2, hf=(170, -300), hb=(-40, 30), face="neutral", mouth="flat", look=(1, 0.1),
                style=HERO, goggles=0.85, blink=0)
    cshadow(fr, cam, hx, fy + 8, 380, 0.34)
    J, _ = puppet(lay, cam, hero, s, t)
    hp = rig.world_point(live(hero), s, hero["hf"])
    ip.phone_big(lay, cam, hp[0] + 70, hp[1] - 60, 1.0, -6, mode="dead", t=t, frost=0.8)
    ip.frost_clumps(fx, cam, live(hero), s, 0.9, seed=15)
    flatten(fr, lay, fx=fx)
    vignette(fr, 0.3, (10, 30, 70))
    return fr, {}


def bubble_bg():
    img = Image.new("RGBA", (OW, OH))
    d = ImageDraw.Draw(img)
    for y in range(0, OH, 8):
        u = y / OH
        d.rectangle((0, y, OW, y + 8), fill=(int(lerp(14, 40, u)), int(lerp(22, 60, u)), int(lerp(52, 110, u)), 255))
    return img


def shot_cell(t):
    """Inside the phone (dolly in): sluggish ions wade through cold syrup; then the phone says EMPTY while its cell is full and asleep."""
    t0 = T["cold"] - LEAD
    tin = T["cold"] + 0.45                                                       # the dolly into the screen ends
    tx = T["so"] - 0.05
    if t < tin:
        z = seg(t, t0, tin, "in")
        cam = Cam(760, 1580, lerp(1000, 380, z))
        fr = bg("P_hatch", cam, blur=7)
        cam = clamp_cam(cam)
        lay, d = layer()
        fx = layer()[0]
        ip.phone_big(lay, cam, 760, 1560, 2.4, 0, mode="dead", t=t, frost=0.8)
        flatten(fr, lay, fx=fx)
        a = seg(t, tin - 0.2, tin)
        if a > 0:
            overlay(fr, (24, 44, 96), a)
        vignette(fr, 0.3)
        return fr, {}
    fr = bubble_bg()
    cam = Cam(OW / 2, OH / 2, OW)
    lay, d = layer()
    fx = layer()[0]
    if t < tx:
        sc = 1.0
        ip.battery_cell(lay, cam, OW / 2, 960, 940, 720, t, cold=1.0, seed=1)
        for i in range(8):                                                      # cold crystals hanging in the air
            ip.sparkle(d, cam.T((90 + (i * 131) % 900, 300 + (i * 97) % 1100 + 30 * math.sin(t + i))), 16 * cam.k, (200, 225, 255, 160))
        if t > T["chem"] - 0.2:
            ip.world_text(lay, cam, (OW / 2, 1360), "CHEMISTRY", 66, fill=(255, 232, 120), stroke=(20, 30, 90))
        ip.world_text(lay, cam, (OW / 2, 440), "SLOW", 80, fill=(150, 200, 255), stroke=(16, 24, 80)) if t < T["chem"] - 0.2 else None
    else:
        u = seg(t, tx, tx + 0.5, "back")
        ip.phone_big(lay, cam, 540, 620, 1.45 * u, 4 * math.sin(t * 3), mode="empty", t=t)
        # the cell, snoozing, with a full green bar
        ccx, ccy = 540, 1380
        ip.battery_cell(lay, cam, ccx, ccy, 640, 460, t, cold=1.0, seed=2)
        d.rounded_rectangle([cam.T((ccx - 250, ccy + 120)), cam.T((ccx + 250, ccy + 180))], radius=int(22 * cam.k), fill=(70, 220, 110, 255), outline=INK, width=int(5 * cam.k))
        ip.sleepy_face(lay, cam, ccx, ccy - 40, 1.6, t)
        ip.zzz(lay, cam, ccx + 280, ccy - 180, t, 1.0)
        ip.world_text(lay, cam, (ccx, ccy + 280), "FULL!", 70, fill=(150, 255, 170), stroke=(10, 60, 30))
        d.line([cam.T((540, 820)), cam.T((540, 1130))], fill=(255, 255, 255, 200), width=int(8 * cam.k))
    fr.alpha_composite(lay.resize((OW, OH), Image.LANCZOS))
    vignette(fr, 0.35)
    return fr, {}


def shot_altitude(t):
    """Pull-back over the dome: the station on top, a cut-away of the ice under it, a painted marker 'up' from sea level, then the
    winter thermometer resting near -66."""
    t0, t1 = T["station"] - LEAD, T["run"] - LEAD
    cam = cam_keys(t, [(t0, 770, 1100, 640, "lin"), (T["km"] - 0.7, 768, 1500, 1536, "io"), (t1, 768, 1344, 1536, "lin")])
    fr = bg("P_aerial", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    ip.blow_snow(fx, cam, t, 900, 1500, n=34, speed=1500, alpha=110, seed=21, length=400)
    cut = seg(t, T["station"] + 0.3, T["station"] + 1.3, "out")
    if cut > 0:
        ip.ice_cutaway(lay, cam, 770, 1020, 1020 + (2380 - 1020) * cut, 80, 900 * (0.3 + 0.7 * cut), t)
    grow = seg(t, T["station"] + 1.0, T["km"] + 0.3, "io")
    if grow > 0:                                                                 # sea level line, the marker rising to the station
        d = ImageDraw.Draw(lay, "RGBA")
        lv = 2380
        if cut > 0.9:
            sp.water_front(lay, cam, t, lv, x0=-100, x1=1700, amp=12, alpha=215, col=(34, 100, 180), seed=4)
            ip.world_text(lay, cam, (1000, lv + 90), "SEA LEVEL", 60, fill=(255, 255, 255), stroke=(10, 50, 110))
        ax = 1250
        top = lv - (lv - 1010) * grow
        d.line([cam.T((ax, lv)), cam.T((ax, top))], fill=(255, 224, 70, 255), width=int(14 * cam.k))
        ip.sparkle(d, cam.T((ax, top)), 40 * cam.k, (255, 224, 70, 255))
        d.polygon([cam.T((ax, top - 40)), cam.T((ax - 38, top + 30)), cam.T((ax + 38, top + 30))], fill=(255, 224, 70, 255), outline=INK)
        if grow > 0.5:
            ip.world_text(lay, cam, (ax - 130, (lv + top) / 2), "3.5 km", 96, fill=(255, 255, 255), stroke=(30, 50, 110), sw=10)
    if t > T["winter"] - 0.2:
        a = seg(t, T["winter"] - 0.2, T["winter"] + 0.4, "out")
        val = lerp(-58, -66.7, seg(t, T["winter"] + 0.6, T["sixty"] + 0.5))
        ip.thermometer(lay, cam, 250, 1560 + 40 * (1 - a), 640, val, lo=-100, hi=0, s=1.3, lx=190)
        ip.world_text(lay, cam, (330, 1000), "WINTER", 64, fill=(255, 255, 255), stroke=(20, 50, 110))
    flatten(fr, lay, fx=fx, shadow=0.0)
    vignette(fr, 0.18)
    return fr, {}


def shot_shiver(t):
    """One quick cut back to the hero while the winter average sits near -66: shivering, teeth chattering, breath puffing."""
    t0 = SHIV[0]
    cam = Cam(560, 1400, lerp(860, 780, seg(t, t0, SHIV[1], "lin")))
    fr = bg("P_frostsky", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, fy, hx = 1.25, 2050, 540 + 5 * math.sin(t * 43)
    hero = base(x=hx, y=fy - rig.HIP_H * s + 2 * math.sin(t * 39), facing=1, lean=3, hf=(70, 150), hb=(-60, 150), face="scared",
                look=(0.3, 0), style=HERO, blink=blink(t, 0.7), goggles=0.0, open_f=False, open_b=False)
    cshadow(fr, cam, hx, fy + 10, 280)
    puppet(lay, cam, hero, s, t)
    mouth = rig.head_point(live(hero), s, (95, 50))
    ip.breath(fx, cam, mouth, t, 0.9, 1, frozen=0.8, size=1.3 + 0.3 * math.sin(t * 3), seed=31)
    ip.frost_clumps(fx, cam, live(hero), s, 0.8, seed=32)
    ip.blow_snow(fx, cam, t, 1800, 2200, n=26, speed=1500, alpha=110, seed=33, length=360)
    flatten(fr, lay, fx=fx)
    vignette(fr, 0.3)
    return fr, {}


DOOR = (716, 1472, 856, 1752)
DUSK_FLOOR = 1790


def shot_run(t):
    """The dash for the door: a tracking side shot through blowing snow to the glowing door; the researcher holds it wide."""
    t0, t1 = T["run"] - LEAD, T["inside"] - LEAD
    f = seg(t, t0 + 0.1, t1 - 0.1, "io")
    hx = lerp(1390, 905, f)
    cam = Cam(hx - 70, 1500, 760 - 40 * seg(t, t0, t1, "io"))
    fr = bg("P_dusk", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s = 0.85
    ip.door_open(lay, cam, *DOOR, u=seg(t, t0 + 0.2, t0 + 0.8))
    if t > t0 + 0.8:
        ms = 0.8
        mate = base(x=775, y=1750 - rig.HIP_H * ms, facing=1, lean=4, hf=(80, -210 + 40 * math.sin(t * 8)), hb=(-40, 30), face="joy", look=(1, 0),
                    style=MATE, open_f=True)
        puppet(lay, cam, mate, ms, t)
    ff, fb, bob, sw_, spd = walk(t, stride=210, period=0.4, lift=95)
    run = base(x=hx, y=DUSK_FLOOR - rig.HIP_H * s - 8 * abs(math.sin(t * 7.5)), facing=-1, lean=14, ff=ff, fb=fb,
               hf=(60 + 90 * sw_, -40), hb=(-40 - 90 * sw_, -20), face="scared", look=(-1, 0), style=HERO, goggles=0.5, blink=0)
    cshadow(fr, cam, hx, DUSK_FLOOR + 8, 150, 0.3, (30, 40, 90))
    puppet(lay, cam, run, s, t)
    ip.frost_clumps(fx, cam, live(run), s, 0.9, seed=16)
    mouth = rig.head_point(live(run), s, (95, 50))
    ip.breath(fx, cam, mouth, t, 0.9, -1, frozen=0.7, size=0.6, seed=17)
    ip.blow_snow(fx, cam, t, 1500, 1950, n=40, speed=1600, alpha=130, seed=18, length=300, direction=-1)
    flatten(fr, lay, fx=fx, tint=DUSK, shadow=0.15)
    glow(fr, cam, 786, 1620, 380, (255, 190, 90), 0.42)
    vignette(fr, 0.3, (4, 10, 34))
    return fr, {}


HEATER = (1300, 1960)
FLOOR_IN = 2280


def shot_inside(t):
    """Warm amber room: frost melts off his lashes and parka, he hugs the heater and the steam rises; his phone, on the heater,
    flickers on with a chime."""
    t0, t1 = T["inside"] - LEAD, T["killed"] - LEAD
    cam = cam_keys(t, [(t0, 900, 1900, 1250, "lin"), (T["wakes"], 1000, 1800, 1000, "io"), (t1, 1080, 1760, 800, "io")])
    fr = bg("P_inside", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, hx = 1.1, 930
    thaw = seg(t, T["inside"] + 0.3, T["wakes"] - 0.2, "io")
    hug = seg(t, T["thaw"] - 0.2, T["thaw"] + 0.8, "io")
    gog = lerp(1.0, 0.0, seg(t, T["inside"] + 0.5, T["thaw"] + 0.3)) if t < T["thaw"] + 0.4 else None
    hero = base(x=lerp(700, hx, seg(t, t0, T["thaw"])), y=FLOOR_IN - rig.HIP_H * s, facing=1, lean=lerp(-4, 8, hug),
                hf=(lerp(60, 260, hug), lerp(30, -160, hug)), hb=(lerp(-50, 190, hug), lerp(30, -150, hug)),
                face="joy" if hug > 0.5 else "scared", look=(1, 0), style=HERO, goggles=gog,
                lash=None, blink=blink(t, 0.6), open_f=hug > 0.5, open_b=hug > 0.5)
    cshadow(fr, cam, hero["x"], FLOOR_IN + 6, 330, 0.4, (30, 20, 20))
    puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    ip.frost_clumps(fx, cam, live(hero), s, 1.0 - thaw, seed=19)
    mouth = rig.head_point(live(hero), s, (95, 50))
    if thaw < 1:
        ip.breath(fx, cam, mouth, t, 0.6 * (1 - thaw), 1, frozen=0.0, size=0.9, seed=20)
    for i in range(14):                                                         # steam lifting off the thawing parka
        u = ((t * 0.5 + h01(i, 61)) % 1)
        c = rig.world_point(live(hero), s, (-60 + 120 * h01(i, 62), -250))
        pp._ell_pts
        cc = cam.T((c[0] + 20 * math.sin(t * 2 + i), c[1] - 260 * u)); r = (16 + 22 * u) * cam.k
        ImageDraw.Draw(fx, 'RGBA').ellipse((cc[0] - r, cc[1] - r, cc[0] + r, cc[1] + r), fill=(255, 255, 255, int(70 * (1 - u) * min(1, thaw * 2 + 0.1))))
    # the phone on top of the heater
    wk = seg(t, T["wakes"] - 0.15, T["wake"] + 0.6)
    flick = 1.0 if (t < T["wake"] + 0.1 or int(t * 14) % 2 == 0 or t > T["wake"] + 0.5) else 0.0
    mode = "dead" if wk < 0.15 else ("battery" if wk < 0.9 else "awake")
    ip.phone_big(lay, cam, HEATER[0] + 20, 1352, 0.55, -12, mode=mode if flick else "dead", u=min(1.0, wk * 0.5 + 0.1), t=t)
    flatten(fr, lay, fx=fx, tint=WARM, shadow=0.3, scol=(60, 30, 20))
    glow(fr, cam, HEATER[0], 1760, 520, (255, 170, 60), 0.35 + 0.08 * math.sin(t * 5))
    if wk > 0.1:
        glow(fr, cam, HEATER[0] + 20, 1330, 200, (200, 230, 255), 0.5 * wk)
    vignette(fr, 0.3, (30, 12, 6))
    return fr, {}


def shot_asleep(t):
    """Close-up: the phone lights up with a sleepy yawn on the heater; he smiles in a blanket beside it."""
    t0 = T["killed"] - LEAD
    cam = cam_keys(t, [(t0, 1170, 1720, 860, "lin"), (T["minus2"] - LEAD, 1170, 1700, 740, "io")])
    fr = bg("P_inside", cam, blur=1.0)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, hx = 1.1, 930
    hero = base(x=hx, y=FLOOR_IN - rig.HIP_H * s, facing=1, lean=8, hf=(270, -170), hb=(190, -150), face="happy" if t < T["asleep"] else "joy",
                look=(1, 0.2), style=HERO, open_f=True, open_b=True, blink=blink(t, 0.4))
    neck = rig.world_point(live(hero), s, rig.solve(live(hero))["N"])
    d = ImageDraw.Draw(lay, "RGBA")
    pp.blanket(d, cam.T, cam.k, neck, s=s, col=(84, 140, 200), t=t, part="back", facing=1)
    puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    pp.blanket(d, cam.T, cam.k, neck, s=s, col=(84, 140, 200), t=t, part="front", facing=1)
    yaw = seg(t, T["killed"] + 0.3, T["asleep"] - 0.2, "io")
    ip.phone_big(lay, cam, 1300, 1282, 0.95, -6, mode="yawn", u=yaw, t=t)
    flatten(fr, lay, fx=fx, tint=WARM, shadow=0.3, scol=(60, 30, 20))
    glow(fr, cam, 1300, 1760, 520, (255, 170, 60), 0.33)
    glow(fr, cam, 1300, 1282, 260, (255, 220, 150), 0.4 * yaw)
    vignette(fr, 0.32, (30, 12, 6))
    return fr, {}


def shot_nap(t):
    """The gag: he tucks the phone in a tiny blanket by the heater, deadpan to us; then the station under the stars."""
    t0, t1 = T["minus2"] - LEAD, DUR + 9
    if t >= t1:
        cam = cam_keys(t, [(t1, 780, 1500, 760, "lin"), (DUR, 780, 1560, 1060, "lin")])
        fr = bg("P_dusk", cam)
        cam = clamp_cam(cam)
        lay, d = layer()
        fx = layer()[0]
        ip.diamond_dust(fx, cam, t, n=18, seed=23, wind=(20, 10), size=8, alpha=190)
        fr.alpha_composite(lay.resize((OW, OH), Image.LANCZOS))
        glow(fr, cam, 786, 1620, 380, (255, 190, 90), 0.3)
        a = 1 - seg(t, t1, t1 + 0.5)
        overlay(fr, (20, 12, 8), a)
        vignette(fr, 0.3, (4, 8, 30))
        return fr, {}
    cam = cam_keys(t, [(t0, 1170, 1700, 740, "lin"), (T["nap"], 1170, 1720, 720, "io"), (DUR, 1150, 1760, 1000, "io")])
    fr = bg("P_inside", cam)
    cam = clamp_cam(cam)
    lay, d = layer()
    fx = layer()[0]
    s, hx = 1.1, 930
    tuck = seg(t, T["minus2"] + 0.3, T["where"] + 0.6, "io")
    look = seg(t, T["where"] + 0.8, T["where"] + 1.2)
    hero = base(x=hx, y=FLOOR_IN - rig.HIP_H * s, facing=1, lean=lerp(8, 14, tuck), hf=(lerp(270, 330, tuck), lerp(-170, -60, tuck) + 20 * math.sin(t * 5) * tuck * (1 - look)),
                hb=(190, -150), face="neutral" if look > 0.5 else "happy", mouth="flat" if look > 0.5 else None, look=(1, 0.3) if look < 0.5 else (-0.2, 0.0),
                style=HERO, open_f=False, blink=blink(t, 0.4))
    neck = rig.world_point(live(hero), s, rig.solve(live(hero))["N"])
    d = ImageDraw.Draw(lay, "RGBA")
    pp.blanket(d, cam.T, cam.k, neck, s=s, col=(84, 140, 200), t=t, part="back", facing=1)
    puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    pp.blanket(d, cam.T, cam.k, neck, s=s, col=(84, 140, 200), t=t, part="front", facing=1)
    ip.phone_big(lay, cam, HEATER[0] + 30, 1400 - 40 * (1 - tuck), 0.55, -80 * (1 - tuck) - 12 * tuck, mode="sleep", t=t)
    ip.small_blanket(d, cam.T, cam.k, HEATER[0] + 30, 1560, w=260, s=0.9 * tuck, tuck=1.0) if tuck > 0.6 else None
    ip.zzz(lay, cam, HEATER[0] + 120, 1320, t, 0.7) if tuck > 0.8 else None
    flatten(fr, lay, fx=fx, tint=WARM, shadow=0.3, scol=(60, 30, 20))
    glow(fr, cam, HEATER[0], 1760, 520, (255, 170, 60), 0.35)
    vignette(fr, 0.32, (30, 12, 6))
    return fr, {}


SHIV = (min(T["sixty"] + 0.3, T["run"] - LEAD - 1.4), T["run"] - LEAD)
SHOTS = [
    (0, shot_hook), (T["vostok"] - LEAD, shot_aerial), (T["step"] - LEAD, shot_hatch), (T["breathe"] - LEAD, shot_breath),
    (T["siberia"] - LEAD, shot_siberia), (T["lashes"] - LEAD, shot_lashes), (T["now"] - LEAD, shot_throw),
    (T["bursts"] - LEAD, shot_burst), (T["phone"] - LEAD, shot_phone), (T["cold"] - LEAD, shot_cell),
    (T["station"] - LEAD, shot_altitude), (SHIV[0], shot_shiver), (T["run"] - LEAD, shot_run), (T["inside"] - LEAD, shot_inside),
    (T["killed"] - LEAD, shot_asleep), (T["minus2"] - LEAD, shot_nap),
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
        g.putdata([128 + int(rnd.gauss(0, 7)) for _ in range(g.width * g.height)])
        vig = Image.new("L", (OW, OH), 0)
        ImageDraw.Draw(vig).ellipse((-OW * 0.25, -OH * 0.15, OW * 1.25, OH * 1.15), fill=255)
        GRAIN = (g.resize((OW, OH)).convert("RGB"), vig.filter(ImageFilter.GaussianBlur(200)))
    img = img.convert("RGB")
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (10, 14, 28)), GRAIN[1]), 0.25)
    return Image.blend(img, ImageChops.overlay(img, GRAIN[0]), 0.35)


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


# selective sound: a few moments that matter (no footsteps)
SFX = [
    (T["step"] - LEAD + 0.1, "door_creak", 0.7), (T["step"] + 1.5, "slam", 0.9),
    (T["breathe"] + 0.2, "breath", 1.3), (T["crackles"], "sizzle", 0.9), (T["crackles"] + 0.45, "click", 0.4),
    (T["goggles"] - 0.1, "whoosh", 0.5), (T["iceup"] - 0.2, "creak", 0.4),
    (T["doesnt"] - 0.45, "whoosh", 0.8),
    (T["bursts"] + 0.05, "boom", 1.0), (T["bursts"] + 0.05, "poof", 1.0), (T["bursts"] + 0.1, "sizzle", 1.8),
    (T["phone"] + 0.4, "click", 0.4), (T["phone"] + 1.0, "click", 0.4), (T["dead"] - 0.35, "click", 0.7),
    (T["cold"] - LEAD, "whoosh", 0.6), (T["so"], "chime", 0.35),
    (T["run"] - LEAD + 0.2, "door_creak", 0.5),
    (T["wake"] + 0.05, "chime", 1.0), (T["asleep"] - 0.6, "chime", 0.5),
]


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
    ev = [dict(f=int(ts * FPS) + 1, type=typ, gain=g) for ts, typ, g in SFX]
    (OUT / "events.json").write_text(json.dumps(ev))
    beds = [[0, "ice"], [T["vostok"] - LEAD, "high_wind"], [T["step"] - LEAD, "ice"], [T["cold"] - LEAD, "frozen"],
            [T["station"] - LEAD, "high_wind"], [T["run"] - LEAD, "ice"], [T["inside"] + 0.15, "room"], [T["minus2"] - LEAD, "room"],
            [T["end"] + 0.15, "ice"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 84, "cues": [[0, "mystery"], [T["bursts"], "hit"], [T["phone"] + 0.3, "mystery"],
                                                                              [T["run"] - LEAD, "tense"], [T["inside"], "playful"], [T["end"] + 0.4, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / f"{TITLE}.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / f"{TITLE}.mp4", OUT / "sub.mp4", "--start", "1.0")
    os.replace(OUT / "sub.mp4", OUT / f"{TITLE}.mp4")
    print("done", OUT / f"{TITLE}.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
