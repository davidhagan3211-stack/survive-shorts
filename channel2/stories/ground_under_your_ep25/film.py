""""What if the ground under your street suddenly disappeared?" (Channel 2, episode 25, 2026-12-08)

python3 channel2/stories/ground_under_your_ep25/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md (approved by the user in Telegram). Same method as the cruise baseline: painted plates
(plates/, free CPU generator) + the cut-out hero and props drawn in code (channel2/puppet, street_props), every cut anchored to
the words of Joey's take (at("phrase")). Cutaways use ragged soil-edge wipes (no rectangular seams).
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
import street_props as st                                           # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from actions import STAND, ease, blink, to_local, walk, flail       # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 1.0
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
    normal=at("perfectly normal"), under=at("Underneath"), leak=at("A leaking pipe"), grain=at("grain by grain"), cavern=at("A hidden cavern"),
    growing=at("keeps growing"), some=at("Sometimes there"), cracks=at("Cracks in"), pave=at("pavement"), lamp=at("A lamp post"), leans=at("leans"),
    puddle=at("A puddle"), drains=at("drains"), guat=at("In Guatemala"), storm=at("a storm hit"), vast=at("a vast hole"),
    experts=at("Experts suspect"), sewer=at("sewer pipe"), hollow=at("hollowing out"), kent=at("In Kentucky"), floor=at("the floor of"), dropped=at("dropped"),
    eight=at("eight cars"), fell=at("fell in"), nobody=at("Nobody was hurt"), hurt=at("hurt"), often=at("Often the surface"), solid=at("solid"),
    big=at("too big"), then=at("Then it can"), hours=at("hours"), ifsee=at("If you see"), cracks2=at("fresh cracks"), sag=at("a sagging road"),
    step=at("step back"), call=at("call the authorities"), ground=at("The ground looked"), hole=at("The hole was"), end=WORDS[-1]["e"],
)
# ------------------------------------------------------------------ helpers (as in the plane baseline)
def lerp(a, b, u):
    return a + (b - a) * u


def seg(t, a, b, kind="io"):
    return ease((t - a) / max(1e-6, b - a), kind)


RW, RH = 1536, 2688


class Cam:
    """World camera (centre + view width), clamped to the plate so layers and plate always agree."""
    def __init__(self, cx, cy, vw):
        vw = min(vw, RW); vh = vw * OH / OW
        if vh > RH:
            vw = RH * OW / OH; vh = RH
        cx = max(vw / 2, min(RW - vw / 2, cx)); cy = max(vh / 2, min(RH - vh / 2, cy))
        self.cx, self.cy, self.vw = cx, cy, vw
        self.vh = vh
        self.x0, self.y0 = cx - vw / 2, cy - self.vh / 2
        self.k = OW * SS / vw

    def T(self, w):
        return ((w[0] - self.x0) * self.k, (w[1] - self.y0) * self.k)

    def S(self, w):
        return ((w[0] - self.x0) * OW / self.vw, (w[1] - self.y0) * OW / self.vw)


def clamp_cam(c):
    return c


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




# ------------------------------------------------------------------ the cast (the hero is locked; only wardrobe flags as in the cruise film)
HERO = dict(pack=False, hair_scale=1.1)
ADULT_TOPS = [(220, 90, 120), (70, 150, 200), (240, 190, 70), (110, 190, 120), (170, 110, 200), (250, 140, 60), (60, 200, 190)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (140, 92, 60), (250, 224, 200), (205, 150, 105)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150), (170, 80, 40)]


def adult_style(i):
    top = ADULT_TOPS[i % 7]; sk = ADULT_SKIN[(i * 5 + 1) % 6]; hr = ADULT_HAIR[(i * 3 + 2) % 6]
    s_ = dict(pack=False, compass=False, stripes=False, hair_scale=0.8 + 0.25 * h01(i, 14), ponytail=(i % 3 == 2), hair_hl=False,
              colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=sk,
                          skin_dk=shade(sk, 0.86), hair=hr, boot=(240, 240, 240), boot_dk=(200, 200, 205)))
    if i % 4 == 1:
        s_["beard"] = shade(hr, 1.1)
    return s_


NEIGH = adult_style(2)                                    # the neighbour (shots 1, 6, 13)
GUARD = dict(adult_style(3), pilot_cap=((246, 246, 248), (230, 190, 60)))
OFFICIAL = dict(pack=False, compass=False, stripes=False, hair_scale=0.7, hair_hl=False,
                colors=dict(hoodie=(235, 235, 40), hoodie_dk=(190, 190, 30), pants=(40, 50, 90), pants_dk=(30, 38, 70), skin=(222, 170, 126),
                            skin_dk=(196, 146, 104), hair=(30, 22, 18), boot=(40, 40, 46), boot_dk=(28, 28, 32)))

WARM = (1.0, 0.93, 0.84)
STORM = (0.80, 0.86, 1.0)
CAVE = (0.78, 0.72, 0.68)
MUSEUM = (1.0, 0.93, 0.9)


def fl(s):
    return rig.HIP_H * s


def stand(x, floor, s, style=HERO, **kw):
    q = base(x=x, y=floor - fl(s), facing=kw.pop("facing", 1), style=style)
    q.update(kw)
    return q


def cshadow(d, cam, x, floor, s, a=95, w=150):
    """Contact shadow under a standing figure or object (improvement 2)."""
    c0, c1 = cam.T((x - w * s, floor - 22 * s)), cam.T((x + w * s, floor + 22 * s))
    d.ellipse((c0[0], c0[1], c1[0], c1[1]), fill=(10, 12, 24, a))


def head_pos(p, s):
    return rig.world_point(live(p), s, rig.solve(live(p))["C"])


def holdmug(d, cam, p, s, t, steam=0.0, key="hf"):
    w = rig.world_point(live(p), s, p[key])
    st.mug(d, cam.T, cam.k, w[0] + 6 * s * p.get("facing", 1), w[1] - 20 * s, s=0.85 * s * 1.5, steam=steam, t=t)


def roll(fr, deg):
    """Camera roll (the lamp post leans, the street tilts) with a crop so no corners show."""
    if abs(deg) < 0.01:
        return fr
    z = 1 + abs(deg) * 0.022
    im = fr.rotate(deg, resample=Image.BICUBIC)
    w, h = OW / z, OH / z
    return im.crop((int((OW - w) / 2), int((OH - h) / 2), int((OW + w) / 2), int((OH + h) / 2))).resize((OW, OH), Image.LANCZOS)


def flash(fr, t, t0, strength=0.8, dur=0.5):
    if t0 <= t < t0 + dur:
        overlay(fr, (235, 240, 255), strength * (1 - (t - t0) / dur) ** 2)
    return fr


def sagging(t, a, b):
    return seg(t, a, b, "io")


def ragged_poly_world(cam, pts):
    return [cam.S(p) for p in pts]


def plate_sprite(name, pts, fade=False):
    """A cut-out piece of a painted plate (world coords of the 1536x2688 plate) for things that must move: (RGBA crop, box)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    box = (int(min(xs)) - 4, int(min(ys)) - 4, int(max(xs)) + 4, int(max(ys)) + 4)
    crop = plate(name).crop(box).convert("RGBA")
    m = Image.new("L", crop.size, 0)
    ImageDraw.Draw(m).polygon([(x - box[0], y - box[1]) for x, y in pts], fill=255)
    crop.putalpha(m.filter(ImageFilter.GaussianBlur(7)))
    if fade:                                                                     # the bright floor round a platform melts into the pit
        inner = Image.new("L", crop.size, 0)
        w_, h_ = crop.size
        ImageDraw.Draw(inner).ellipse((w_ * 0.12, h_ * 0.08, w_ * 0.88, h_ * 0.92), fill=255)
        inner = inner.filter(ImageFilter.GaussianBlur(min(w_, h_) * 0.16))
        crop = Image.composite(crop, Image.new("RGBA", crop.size, (20, 12, 18, 255)), inner)
        crop.putalpha(m.filter(ImageFilter.GaussianBlur(7)))
    return crop, box


_SPR = {}


def sprite(key, name, pts):
    if key not in _SPR:
        _SPR[key] = plate_sprite(name, pts, fade=key.startswith("mus"))
    return _SPR[key]


def paste_sprite(fr, cam, spr, dx=0.0, dy=0.0, rotdeg=0.0, scale=1.0, dark=0.0, clip=None):
    crop, box = spr
    sc = OW / cam.vw * scale
    im = crop.resize((max(1, int(crop.width * sc)), max(1, int(crop.height * sc))), Image.BILINEAR)
    if rotdeg:
        im = im.rotate(rotdeg, resample=Image.BICUBIC, expand=True)
    if dark:
        r, g, b, a = im.split()
        f = 1 - dark
        im = Image.merge("RGBA", (r.point(lambda v: int(v * f)), g.point(lambda v: int(v * f)), b.point(lambda v: int(v * f)), a))
    cx, cy = cam.S(((box[0] + box[2]) / 2 + dx, (box[1] + box[3]) / 2 + dy))
    lay_ = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    lay_.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    if clip is not None:
        a = ImageChops.multiply(lay_.split()[3], clip)
        lay_.putalpha(a)
    fr.alpha_composite(lay_)


def dark_poly(fr, cam, pts, col=(22, 12, 14), rim=(205, 170, 125), rim_w=10, inner=(8, 4, 6), wall=(96, 62, 44)):
    """A hole (ragged polygon in world coords) painted straight on the frame: a lit far wall at the top, a dark pit below it,
    and a crumbly lit rim."""
    d = ImageDraw.Draw(fr, "RGBA")
    q = [cam.S(p) for p in pts]
    cx = sum(p[0] for p in q) / len(q); cy = sum(p[1] for p in q) / len(q)
    hh = (max(y for _, y in q) - min(y for _, y in q)) * 0.5
    d.polygon(q, fill=wall + (255,))
    mask = Image.new("L", fr.size, 0); ImageDraw.Draw(mask).polygon(q, fill=255)
    pit = Image.new("RGBA", fr.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(pit)
    pd.polygon([(x, y + hh * 0.22) for x, y in q], fill=col + (255,))
    pd.polygon([(cx + (x - cx) * 0.6, cy + hh * 0.3 + (y - cy) * 0.6) for x, y in q], fill=inner + (190,))
    pit.putalpha(ImageChops.multiply(pit.split()[3], mask))
    fr.alpha_composite(pit)
    d = ImageDraw.Draw(fr, "RGBA")
    d.line(q + [q[0]], fill=shade(rim, 0.55) + (255,), width=rim_w + 6, joint="curve")
    d.line(q + [q[0]], fill=rim + (255,), width=rim_w, joint="curve")


def poly_mask(cam, pts):
    m = Image.new("L", (OW, OH), 0)
    ImageDraw.Draw(m).polygon([cam.S(p) for p in pts], fill=255)
    return m


def grow(cx, cy, rx, ry, u, seed=0, jit=0.10):
    return st.ragged(cx, cy, max(4, rx * u), max(3, ry * u), seed, jit=jit)


def motes(lay, cam, t, x0, x1, y0, y1, n=26, col=(255, 235, 190), seed=0, a=150):
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(n):
        x = x0 + (x1 - x0) * h01(i, seed) + 30 * math.sin(t * 0.8 + i)
        y = y0 + ((y1 - y0) * h01(i, seed + 1) + t * 40 * (0.4 + h01(i, 2))) % (y1 - y0)
        c = cam.T((x, y)); r = (3 + 4 * h01(i, 7)) * cam.k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col + (int(a * (0.5 + 0.5 * math.sin(t * 2 + i))),))


# ================================================================== shots
DAY_FLOOR = 2100


def shot_walk(t):
    """Frame 0: he strides out of his house with a coffee, mid-stretch, into a bright, ordinary street. A neighbour waters
    plants, a car passes; the camera pushes in with him. The calm hides the menace."""
    t1 = T["under"]
    cam = cam_keys(t, [(0, 470, 1620, 1000, "lin"), (t1, 780, 1890, 850, "lin")])
    fr = bg("P_street_day", cam)
    lay, d = layer()
    u = min(1.0, t / t1)
    s = lerp(0.62, 0.95, u)
    x = lerp(300, 770, u); floor = lerp(1780, DAY_FLOOR, u)
    cx = 1800 - 380 * t                                                          # a car passes far behind him
    st.car_side(d, cam.T, cam.k, cx, 1640, s=0.34, col=(210, 70, 60), facing=-1)
    cshadow(d, cam, cx, 1640, 0.34, 70, 230)
    nb = stand(1180, 1760, 0.52, style=NEIGH, facing=-1, face="happy", look=(-1, 0.2), hf=(150, 10), hb=(-30, 40), blink=blink(t, 0.4))
    cshadow(d, cam, 1180, 1760, 0.52)
    puppet(lay, cam, nb, 0.52, t)
    wc = rig.world_point(live(nb), 0.52, nb["hf"])
    st.watering_can(ImageDraw.Draw(lay, "RGBA"), cam.T, cam.k, wc[0], wc[1], ang=-18, s=0.5, tip=t)
    stretch = 1 - seg(t, 0.0, 0.9, "io")
    ff, fb, bob, k_, spd = walk(t)
    sip = seg(t, 2.0, 2.3) * (1 - seg(t, 2.8, 3.1))
    p = stand(x, floor, s, ff=ff if t > 0.5 else STAND["ff"], fb=fb if t > 0.5 else STAND["fb"], lean=-4 * stretch + 3 * sip,
              hb=(lerp(-50 + 30 * k_, -10, stretch), lerp(40, -330, stretch)),
              hf=(lerp(58 + 28 * k_, 52, sip), lerp(34, -215, sip)), face="happy" if t < 2.0 else ("smug" if sip > 0.5 else "neutral"),
              look=(0.8, -0.1), blink=blink(t, 0.2), head=-8 * sip)
    p["y"] = floor - fl(s) + (bob * s if t > 0.5 else 0)
    cshadow(d, cam, x, floor, s)
    puppet(lay, cam, p, s, t)
    holdmug(ImageDraw.Draw(lay, "RGBA"), cam, p, s, t, steam=0.8)
    d = ImageDraw.Draw(lay, "RGBA")
    if t > T["normal"] - 0.6:                                                    # a hint of what's coming: the faintest dust at his feet
        st.dust(lay, cam, x + 40 * s, floor + 6, 60, 0.35 * seg(t, T["normal"] - 0.6, t1), blur=6)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.22, (30, 20, 10))
    return fr, {}


# ---- cut-away: the cross-section (shots 2, 3, 8, 11, 12)
SURF = 1235


def hollow_now(u, seed=3):
    """The cavern under the road as a fraction u of its final size; the dome's top follows the thinning soil arch."""
    rx, ry = lerp(150, 760, u), lerp(180, 520, u)
    top = SURF + lerp(260, 70, u)
    cy = top + ry
    return 1200 + (768 - 1200) * u * 0.8, cy, rx, ry


def draw_hollow(fr, cam, u, t, seed=3, crumble=0.0):
    cx, cy, rx, ry = hollow_now(u)
    dark_poly(fr, cam, st.ragged(cx, cy, rx, ry, seed, jit=0.07), col=(30, 16, 12), rim=(150, 100, 60), rim_w=7, inner=(6, 2, 4))
    return cx, cy, rx, ry


def shot_under(t):
    """'Underneath, something is missing': close on him at the kerb, sipping; he glances down, the camera tilts down through the
    road into the soil, where a dark hollow sits right under his feet (he stays in view at the top edge)."""
    t0, t1 = T["under"], T["leak"]
    cam = cam_keys(t, [(t0, 1180, 1040, 760, "lin"), (t0 + 1.0, 1180, 1190, 760, "io"), (t1, 1130, 1640, 980, "io")])
    fr = bg("P_crosssection", cam)
    u = 0.15 + 0.1 * seg(t, t0, t1)
    cx, cy, rx, ry = hollow_now(u)
    pulse = 0.5 + 0.5 * math.sin((t - t0) * 5)
    dark_poly(fr, cam, st.ragged(cx, cy, rx * (0.92 + 0.05 * pulse), ry * 0.95, 3, jit=0.07), col=(14, 6, 6), rim=(120, 80, 50), rim_w=6, inner=(0, 0, 0))
    lay, d = layer()
    dn = seg(t, t0 + 0.9, t0 + 1.5)
    sip = 1 if int((t - t0) * 0.9) % 2 == 0 and dn < 0.1 else 0
    p = stand(1190, SURF, 0.9, face="smug" if t < t0 + 1.0 else "worried", hf=(58, -215) if sip else (58, 34),
              look=(0.8, -0.1) if dn < 0.3 else (0.3, 1.0), blink=blink(t, 0.2) if dn < 0.5 else 0, lean=lerp(2, 6, dn), head=lerp(0, 14, dn))
    cshadow(d, cam, 1190, SURF + 4, 0.9)
    puppet(lay, cam, p, 0.9, t)
    holdmug(ImageDraw.Draw(lay, "RGBA"), cam, p, 0.9, t, steam=0.8)
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(5):                                                           # pebbles shaken loose from the arch
        uu = ((t - t0) * 0.7 + i / 5) % 1
        st.pebble(d, cam.T, cam.k, cx - 160 + 80 * i, SURF + 90 + 700 * uu * uu, r=12)
    motes(lay, cam, t, 900, 1500, 1000, 1500, n=14, seed=9, a=110)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.25, (20, 10, 6))
    return fr, dict(sfx=[(t0 + 0.2, "hum")])


PIPE_Y = 1722
LEAK_X = 300


def shot_leak(t):
    """A rusty pipe drips; a trickle carries grains of soil away along the soil; a clump of dirt crumbles. The camera slides
    along the pipe to the leak."""
    t0, tg, t1 = T["leak"], T["grain"], T["cavern"]
    cam = cam_keys(t, [(t0, 1000, 1650, 1100, "lin"), (t0 + 1.4, 560, 1740, 780, "io"), (tg, 400, 1810, 640, "io"), (t1, 420, 1830, 600, "lin")])
    fr = bg("P_crosssection", cam)
    lay, d = layer()
    k = cam.k
    if t < t0 + 1.9:                                                             # his boots at the top edge, tapping, as we track away
        tap = 6 * max(0, math.sin((t - t0) * 7))
        hp = stand(1090, SURF, 0.9, look=(0.3, 1.0), face="worried", head=12, blink=0, hf=(58, 34))
        hp["ff"] = (STAND["ff"][0], STAND["ff"][1] - tap)
        puppet(lay, cam, hp, 0.9, t)
        d = ImageDraw.Draw(lay, "RGBA")
    wet = seg(t, t0 + 1.0, t1)
    if wet > 0:                                                                  # the soil under the leak darkens and a gap opens
        wp = st.ragged(LEAK_X + 40, PIPE_Y + 150, 60 + 190 * wet, 30 + 120 * wet, 5, jit=0.15)
        d.polygon([cam.T(p) for p in wp], fill=(52, 28, 18, int(210 * min(1, wet * 1.6))))
    for i in range(7):                                                           # drips from the joint
        uu = ((t * 1.3) + i / 7) % 1
        c = cam.T((LEAK_X + 6 + 4 * math.sin(i), PIPE_Y + 40 + 230 * uu * uu)); r = 7 * k
        d.ellipse((c[0] - r, c[1] - r * 1.4, c[0] + r, c[1] + r * 1.4), fill=(150, 205, 245, 235), outline=(255, 255, 255, 220), width=max(1, int(2 * k)))
    if t > t0 + 1.0:                                                             # grains riding the trickle, pouring away to the right and down
        for i in range(34):
            uu = ((t - t0) * 0.55 + i / 34) % 1
            gx = LEAK_X + 40 + 780 * uu + 18 * math.sin(i * 3 + t * 4)
            gy = PIPE_Y + 170 + 90 * math.sin(uu * 3.0 + 0.5) + 460 * uu * uu * 0.5
            c = cam.T((gx, gy)); r = (4 + 5 * h01(i, 2)) * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(120 + int(40 * h01(i, 3)), 78, 46, int(255 * (1 - uu * 0.4))))
    cl = seg(t, tg - 0.2, tg + 0.8, "in")                                        # a clump of the wall crumbles away on "grain by grain"
    if cl > 0:
        for i in range(5):
            st.pebble(d, cam.T, k, 470 + 36 * i, PIPE_Y + 230 + cl * (260 + 120 * h01(i, 1)) * (0.6 + 0.4 * i / 5), r=18 - 2 * i, col=(110, 76, 50))
        st.dust(lay, cam, 520, PIPE_Y + 260, 90, 0.7 * (1 - cl * 0.5), col=(150, 108, 70), blur=6)
    gl = 0.5 + 0.5 * math.sin(t * 9)                                             # a glint at the leak
    c = cam.T((LEAK_X + 6, PIPE_Y + 12)); r = (14 + 12 * gl) * k
    d.line([(c[0] - r, c[1]), (c[0] + r, c[1])], fill=(255, 255, 255, 230), width=max(1, int(4 * k)))
    d.line([(c[0], c[1] - r), (c[0], c[1] + r)], fill=(255, 255, 255, 230), width=max(1, int(4 * k)))
    flatten(fr, lay, tint=(0.96, 0.9, 0.88), shadow=0.0)
    vignette(fr, 0.3, (18, 8, 4))
    return fr, dict(sfx=[(t0 + 1.2, "drip"), (tg + 0.1, "dust")])


def shot_cavern(t):
    """The camera slides down into the void: the dome swells, dust drifts through the shafts of light, pebbles fall, and the
    hero's tiny silhouette stands in the opening far above."""
    t0, t1 = T["cavern"], T["some"]
    u = seg(t, t0, t1, "io")
    sh = shake_xy(t, 3 + 9 * seg(t, T["growing"], t1))
    cam = Cam(768, lerp(760, 1500, u), lerp(1100, 1450, u))
    fr = bg("P_cavern", cam, shake=sh)
    lay, d = layer()
    k = cam.k
    mid = max(0.0, 1 - u * 1.4)
    if mid > 0:                                                                  # up in the opening: him, sipping, small and dark
        p = stand(800, 650, 0.3, hf=(58, 34), look=(0.2, 1.0), face="worried", head=12, blink=blink(t, 0.2))
        puppet(lay, cam, p, 0.3, t)
    for i in range(14):                                                          # pebbles shaking loose from the ceiling
        uu = ((t - t0) * 0.5 + h01(i, 2)) % 1
        st.pebble(d, cam.T, k, 420 + 700 * h01(i, 1), 650 + 1500 * uu * uu, r=7 + 9 * h01(i, 3))
    ce = seg(t, T["growing"] - 0.4, t1)                                          # cracks racing across the ceiling as it grows
    for j in range(4):
        a = -2.4 + j * 0.55
        pts = [(770 + (320 + 110 * i) * math.cos(a) * (1 + 0.1 * math.sin(i + j)), 470 + (200 + 80 * i) * math.sin(a) * 0.9) for i in range(5)]
        st.crack(d, cam.T, k, pts, ce, w=6)
    motes(lay, cam, t, 480, 1080, 600, 2100, n=34, seed=4)
    flatten(fr, lay, tint=CAVE, shadow=0.0)
    vignette(fr, 0.45, (8, 4, 4))
    return fr, dict(sfx=[(t0 + 0.2, "rumble")])


def shot_crack(t):
    """Back on the street: a sip, he looks down; an insert on the paving where a hairline crack runs and he steps back from it;
    then an extreme close-up of his eyes widening."""
    t0, tc, tp, tl = T["some"], T["cracks"], T["pave"], T["lamp"]
    tb = tc - 0.05                                                               # insert starts
    tf_ = tp + 0.1                                                               # face close-up starts
    if t < tb:
        cam = cam_keys(t, [(t0, 780, 1730, 980, "lin"), (tb, 800, 1790, 700, "io")])
        fr = bg("P_street_day", cam)
        lay, d = layer()
        s = 0.95; x = 770
        sip = seg(t, t0 + 0.2, t0 + 0.7) * (1 - seg(t, t0 + 1.2, t0 + 1.5))
        notice = seg(t, tc - 0.5, tc - 0.1)
        p = stand(x, DAY_FLOOR, s, face="annoyed" if notice > 0.5 else "neutral", hf=(lerp(lerp(58, 52, sip), 20, notice), lerp(lerp(34, -215, sip), 80, notice)),
                  look=(0.4, 0.9) if notice > 0.4 else (0.8, -0.1), blink=blink(t, 0.2), head=lerp(-6 * sip, 10, notice), lean=lerp(0, 8, notice))
        cshadow(d, cam, x, DAY_FLOOR, s)
        puppet(lay, cam, p, s, t)
        holdmug(ImageDraw.Draw(lay, "RGBA"), cam, p, s, t, steam=0.8)
        pts = [(840, 2108), (905, 2136), (950, 2128)]
        st.crack(ImageDraw.Draw(lay, "RGBA"), cam.T, cam.k, pts, seg(t, tc - 0.6, tb, "lin") * 0.4, w=6)
        flatten(fr, lay, tint=WARM, shadow=0.0)
        vignette(fr, 0.25, (30, 10, 10))
        return fr, dict(sfx=[(tc + 0.05, "tick"), (tp + 0.1, "tick")])
    if t < tf_:
        cam = cam_keys(t, [(tb, 820, 1600, 1250, "lin"), (tf_, 880, 1640, 1080, "io")])
        fr = bg("P_crack_close", cam)
        lay, d = layer()
        k = cam.k
        cu = seg(t, tb, tf_ - 0.05, "out")
        pts = [(1090, 1420), (1150, 1560), (1130, 1690), (1215, 1830), (1190, 1960), (1290, 2090)]
        st.crack(d, cam.T, k, pts, cu, w=12)
        st.crack(d, cam.T, k, [(1130, 1690), (1040, 1740), (1000, 1800)], max(0, cu - 0.4) * 1.6, w=5)
        for i in range(5):                                                       # grit shaken out of the crack
            uu = ((t - tb) * 1.4 + i / 5) % 1
            st.pebble(d, cam.T, k, 1150 + 40 * i, 1700 + 220 * uu, r=5 + 3 * h01(i, 1), col=(112, 104, 100))
        back = seg(t, tb + 0.1, tf_, "io")                                       # he stands over it, looks down, then steps back
        hx = lerp(760, 560, back)
        ff, fb, bob, k_, spd = walk(t)
        p = stand(hx, 1400, 0.9, face="shock" if back > 0.3 else "annoyed", look=(0.7, 0.9), lean=lerp(6, -5, back), hf=(lerp(20, 80, back), lerp(80, -60, back)),
                  head=lerp(10, -4, back), blink=0, ff=ff if 0 < back < 1 else STAND["ff"], fb=fb if 0 < back < 1 else STAND["fb"])
        cshadow(d, cam, hx, 1400, 0.9)
        puppet(lay, cam, p, 0.9, t)
        motes(lay, cam, t, 700, 1400, 1100, 2000, n=14, seed=6, a=90)
        flatten(fr, lay, tint=WARM, shadow=0.0)
        vignette(fr, 0.25, (30, 10, 10))
        return fr, dict(sfx=[(tb + 0.05, "tick")])
    cam = cam_keys(t, [(tf_, 790, 1650, 520, "lin"), (tp + 0.35, 790, 1635, 330, "io"), (tl - 0.5, 800, 1650, 330, "lin"), (tl - 0.1, 1010, 2190, 520, "io")])
    fr = bg("P_street_day", cam)
    lay, d = layer()
    s = 0.95; x = 770
    wide = seg(t, tp - 0.1, tp + 0.3)
    p = stand(x, DAY_FLOOR, s, face="shock", hf=(20, 80), look=(0.4, 0.9), blink=0, head=10, lean=8)
    cshadow(d, cam, x, DAY_FLOOR, s)
    puppet(lay, cam, p, s, t)
    holdmug(ImageDraw.Draw(lay, "RGBA"), cam, p, s, t, steam=0.8)
    d = ImageDraw.Draw(lay, "RGBA")
    pts = [(840, 2108), (905, 2136), (950, 2128), (1020, 2168), (1090, 2160), (1160, 2196), (1260, 2190)]
    st.crack(d, cam.T, cam.k, pts, seg(t, tf_, tl - 0.1, "lin"), w=7)
    st.crack(d, cam.T, cam.k, [(1020, 2168), (1050, 2210), (1110, 2236)], max(0, seg(t, tf_, tl - 0.1, "lin") - 0.3) * 1.5, w=5)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.45, (30, 10, 10))
    return fr, dict(sfx=[])


def shot_lean(t):
    """Low angle: the lamp post leans (the whole street tilts with it), the car sags, a neighbour stops to stare; then at ground
    level a puddle drains the wrong way, into the crack, while he grimaces."""
    t0, ta, tp, t1 = T["lamp"], T["leans"], T["puddle"], T["guat"]
    cam = cam_keys(t, [(t0, 420, 980, 1150, "lin"), (ta + 0.5, 400, 860, 1100, "io"), (tp - 0.15, 480, 1500, 1100, "io"), (tp + 0.45, 1010, 2260, 800, "io"), (t1, 1020, 2290, 700, "lin")])
    fr = bg("P_street_cracked", cam)
    lay, d = layer()
    k = cam.k
    ng = seg(t, t0 + 0.3, t0 + 0.8)
    n = stand(430, 1500, 0.55, style=NEIGH, face="shock" if ng > 0.5 else "neutral", look=(-0.3, -0.9), hf=(lerp(46, 150, ng), lerp(30, -150, ng)),
              mouth="O" if ng > 0.5 else None, blink=blink(t, 0.3), facing=-1 if False else 1)
    cshadow(d, cam, 430, 1500, 0.55)
    puppet(lay, cam, n, 0.55, t)
    if t < tp - 0.1:                                                             # he points up at the leaning lamp post
        pt = seg(t, t0 + 0.4, t0 + 0.9)
        h = stand(900, 1530, 0.8, face="worried", facing=-1, look=(-0.6, -0.7), lean=lerp(0, 6, pt), hf=(lerp(46, 215, pt), lerp(30, -340, pt)), hb=(-40, 30),
                  head=lerp(0, -8, pt), blink=blink(t, 0.1))
        cshadow(d, cam, 900, 1530, 0.8)
        puppet(lay, cam, h, 0.8, t)
    else:                                                                        # then down at the puddle, pointing it out
        pt = seg(t, tp, tp + 0.5)
        h = stand(820, 2290, 0.95, face="worried" if t < tp + 1.5 else "annoyed", look=(1, 0.8), lean=8, hf=(lerp(80, 120, pt), lerp(40, 150, pt)),
                  blink=blink(t, 0.1), head=10, hb=(-30 + 10 * math.sin(t * 5), 40))
        if t > tp + 0.15:
            cshadow(d, cam, 820, 2290, 0.95)
            puppet(lay, cam, h, 0.95, t)
    d = ImageDraw.Draw(lay, "RGBA")
    sw = seg(t, tp, tp + 0.5)                                                    # the puddle drains towards the crack, a little swirl at the mouth
    if sw > 0:
        pts = [(1130 - 20 * i, 2240 + 10 * math.sin(i + t * 3)) for i in range(0, 9)]
        for i in range(9):
            uu = ((t * 1.2) + i / 9) % 1
            x_ = 1190 - 330 * uu; y_ = 2236 + 6 * math.sin(uu * 9)
            c = cam.T((x_, y_)); r = 8 * k
            d.ellipse((c[0] - 2.2 * r, c[1] - r * 0.6, c[0] + 2.2 * r, c[1] + r * 0.6), fill=(210, 230, 250, 220))
        st.swirl(d, cam.T, k, 850, 2250, 110, 28, t)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    roll_deg = -6.0 * seg(t, t0 + 0.1, ta + 0.3, "io") * (1 - 0.5 * seg(t, tp, tp + 0.8))
    fr = roll(fr, roll_deg)
    vignette(fr, 0.25, (20, 10, 10))
    return fr, dict(sfx=[(t0 + 0.25, "creak"), (tp + 0.4, "trickle")])


# ---- Guatemala City, 2010
def rim_halo(fr, cam, cx, cy, rx, ry, seed, a=150):
    """Soft shadow round a hole's rim so its edge melts into the floor instead of looking like a pasted oval."""
    m = Image.new("L", fr.size, 0)
    ImageDraw.Draw(m).polygon([cam.S(p) for p in st.ragged(cx, cy + 10, rx * 1.2 + 14, ry * 1.3 + 12, seed + 3, jit=0.14)], fill=a)
    sh = Image.new("RGBA", fr.size, (14, 10, 16, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(26)))
    fr.alpha_composite(sh)


HOLE_C = (760, 2160)


def shot_guat(t):
    """Stormy dark rain over a coloured Guatemalan street: the road drops away into a vast hole, a bus tips at the edge,
    bystanders under umbrellas stare, and he hugs the lamp post. A small tag names the place and year."""
    t0, ts, tv, t1 = T["guat"], T["storm"], T["vast"], T["experts"]
    cam = cam_keys(t, [(t0, 740, 1900, 1350, "lin"), (ts, 740, 1950, 1250, "io"), (t1, 760, 2030, 1000, "io")])
    sh = shake_xy(t, 12 * seg(t, tv, tv + 0.3) * (1 - 0.6 * seg(t, tv + 0.3, t1)), 38) if t > tv else (0, 0)
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    fr = bg("P_street_storm", cam)
    u = seg(t, tv, tv + 1.3, "out")
    lay, d = layer()
    k = cam.k
    if u > 0:
        rim_halo(fr, cam, HOLE_C[0], HOLE_C[1], 40 + 400 * u, 15 + 190 * u, 7)
        dark_poly(fr, cam, st.ragged(HOLE_C[0], HOLE_C[1], 40 + 400 * u, 15 + 190 * u, 7, jit=0.16), col=(14, 10, 18), rim=(110, 84, 62), rim_w=6, inner=(2, 2, 6))
    lay, d = layer()
    # the bus at the right edge tips towards the hole
    tip = seg(t, tv + 0.6, tv + 2.2, "io")
    st.bus_side(d, cam.T, k, 1330, 2230, s=0.5, facing=-1, tilt=-9 * tip, col=(235, 170, 50))
    cshadow(d, cam, 1330, 2230, 0.5, 80, 420)
    for i in range(3):                                                           # bystanders under umbrellas
        bx = 1020 + 140 * i; by = 2650 + 10 * i
        b = stand(bx, by, 0.72, style=adult_style(i + 1), facing=-1, face="shock" if t > tv else "worried", mouth="O" if t > tv + 0.3 else None,
                  look=(-1, 0.3), hf=(40, -300), hb=(-30, 30), lean=4, blink=blink(t, 0.3 * i))
        cshadow(d, cam, bx, by, 0.72)
        puppet(lay, cam, b, 0.72, t)
        st.umbrella(d, cam.T, k, *rig.world_point(live(b), 0.72, (40, -330)), s=0.9, col=[(220, 60, 70), (60, 120, 220), (240, 200, 60)][i])
    hg = seg(t, ts + 0.1, ts + 0.5)
    h = stand(450, 1760, 1.0, face="shock" if t > tv else "worried", facing=-1, lean=lerp(0, 10, hg), hf=(lerp(46, 60, hg), lerp(30, -150, hg)),
              hb=(lerp(-50, 40, hg), lerp(28, -120, hg)), look=(-0.4, 0.8), blink=0, mouth="scream" if t > tv + 0.2 else None, open_f=True, open_b=True)
    cshadow(d, cam, 450, 1760, 1.0)
    puppet(lay, cam, h, 1.0, t)
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(24):                                                          # wind-blown leaves and litter streaming past
        uu = ((t * (0.55 + 0.4 * h01(i, 1))) + h01(i, 2)) % 1
        c = cam.T((1500 - 1500 * uu, 1500 + 900 * h01(i, 3) + 60 * math.sin(t * 6 + i)))
        r = (6 + 7 * h01(i, 4)) * k
        d.ellipse((c[0] - r * 1.6, c[1] - r * 0.6, c[0] + r * 1.6, c[1] + r * 0.6), fill=[(70, 110, 60, 220), (200, 190, 170, 220)][i % 2])
    if t > tv + 0.2:                                                             # rubble along the rim
        for i in range(22):
            a = 2 * math.pi * h01(i, 5)
            rr = 1 + 0.12 * h01(i, 6)
            st.pebble(d, cam.T, k, HOLE_C[0] + (40 + 400 * u) * rr * math.cos(a), HOLE_C[1] + (15 + 190 * u) * rr * math.sin(a) + 8, r=7 + 9 * h01(i, 7), col=(112, 100, 96))
    for i in range(10):                                                          # chunks of road tumbling in
        uu = seg(t, tv + 0.1 + 0.08 * i, tv + 1.3 + 0.08 * i, "in")
        if 0 < uu < 1:
            a = 2 * math.pi * i / 10
            st.pebble(d, cam.T, k, HOLE_C[0] + 360 * u * math.cos(a), HOLE_C[1] + 150 * u * math.sin(a) + 260 * uu, r=24 - 8 * uu, col=(104, 98, 96))
    if t > tv:
        st.dust(lay, cam, HOLE_C[0] - 200, HOLE_C[1] - 40, 220, 0.5 * (1 - seg(t, tv + 1, tv + 3)), col=(150, 140, 150), blur=8)
        st.dust(lay, cam, HOLE_C[0] + 220, HOLE_C[1] - 30, 200, 0.5 * (1 - seg(t, tv + 1, tv + 3)), col=(150, 140, 150), blur=8)
    flatten(fr, lay, tint=STORM, shadow=0.15)
    st.rain_overlay(fr, t, 1.0, seed=3)
    flash(fr, t, ts + 0.05, 0.85, 0.6); flash(fr, t, ts + 0.7, 0.45, 0.4)
    vignette(fr, 0.4, (6, 6, 20))
    if t > t0 + 0.2:
        tag(fr, "GUATEMALA CITY · 2010", y=170)
    return fr, dict(sfx=[(ts + 0.05, "boom"), (tv + 0.1, "rumble"), (tv + 0.4, "heavy_crash")])


def shot_sewer(t):
    """Experts suspect a leaking sewer pipe: down the pipe in the cutaway; the soil around it hollows out and the road above
    sags; a dotted 'suspected' arrow is drawn along the pipe, with a question mark at the leak (all in the soil)."""
    t0, ts, th, t1 = T["experts"], T["sewer"], T["hollow"], T["kent"]
    cam = cam_keys(t, [(t0, 768, 1380, 1400, "lin"), (ts - 0.1, 700, 1620, 1250, "io"), (th, 640, 1780, 1000, "io"), (t1, 640, 1810, 980, "lin")])
    fr = bg("P_crosssection", cam)
    u = seg(t, th - 0.3, t1)
    lay, d = layer()
    k = cam.k
    sag = 0.15 + 0.85 * u
    if True:                                                                     # hollow grows round the pipe end, the road slab sags above it
        cx, cy, rx, ry = 1180, 1820, lerp(150, 440, u), lerp(170, 360, u)
        dark_poly(fr, cam, st.ragged(cx, cy, rx, ry, 3, jit=0.07), col=(22, 10, 8), rim=(150, 100, 60), rim_w=7, inner=(4, 0, 2))
    lay, d = layer()
    pts_ = [(700 + 52 * i, 1215 + (sag * 70) * math.sin(math.pi * i / 16) ** 2) for i in range(17)]
    d.polygon([cam.T(p) for p in pts_] + [cam.T((1436, 1300)), cam.T((700, 1300))], fill=(96, 94, 100, 255))
    d.line([cam.T(p) for p in pts_], fill=INK + (255,), width=max(2, int(6 * k)), joint="curve")
    for i in range(0, 14, 3):                                                    # small cracks in the sagging slab
        st.crack(d, cam.T, k, [(850 + 40 * i, 1230), (870 + 40 * i, 1262 + 20 * sag)], sag, w=5)
    mk = seg(t, ts, ts + 1.2, "lin")                                             # dotted 'suspected' arrow, drawn diegetically along the pipe
    ax0, ax1 = 60, 1000
    for i in range(0, 30):
        f_ = i / 29
        if f_ <= mk:
            c = cam.T((ax0 + (ax1 - ax0) * f_, PIPE_Y - 80 + 10 * math.sin(f_ * 9)))
            r = 7 * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 240, 170, 255), outline=INK, width=max(1, int(2 * k)))
    if mk > 0.95:
        pp._poly(d, cam.T, [(ax1 + 20, PIPE_Y - 80), (ax1 - 22, PIPE_Y - 112), (ax1 - 22, PIPE_Y - 48)], (255, 240, 170), k, ow=4)
    if t > ts + 0.3:
        c = cam.T((LEAK_X, PIPE_Y - 150))
        f = font(int(120 * k)); d.text(c, "?", font=f, fill=(255, 240, 170, 255), anchor="mm", stroke_width=max(2, int(5 * k)), stroke_fill=INK)
    for i in range(5):                                                           # the leak sprays from the joint
        uu = ((t * 1.6) + i / 5) % 1
        c = cam.T((LEAK_X + 12 + 30 * uu, PIPE_Y + 10 + 190 * uu * uu)); r = 8 * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(150, 205, 245, 235))
    for i in range(8):                                                           # grains and pebbles falling into the widening cavern
        uu = ((t - t0) * 0.5 + h01(i, 1)) % 1
        st.pebble(d, cam.T, k, cx - 200 + 400 * h01(i, 2), cy - ry * 0.8 + (ry * 1.4) * uu * uu, r=9 + 6 * h01(i, 3))
    flatten(fr, lay, tint=(0.96, 0.9, 0.88), shadow=0.0)
    vignette(fr, 0.3, (18, 8, 4))
    return fr, dict(sfx=[(ts + 0.3, "drip"), (th, "creak")])


# ---- Kentucky, 2014
HALL_C = (768, 2000)
CARS = [  # (x, floor y, scale, colour, facing, stage)   eight glossy sports cars in two rows; stage 1 = the middle of the floor goes first
    (388, 1850, 0.46, (214, 40, 48), 1, 2), (638, 1850, 0.46, (232, 64, 52), -1, 1), (898, 1850, 0.46, (196, 30, 62), 1, 1), (1148, 1850, 0.46, (240, 96, 44), -1, 2),
    (258, 2150, 0.64, (226, 46, 56), -1, 2), (598, 2150, 0.64, (206, 34, 50), 1, 1), (938, 2150, 0.64, (236, 72, 48), -1, 1), (1278, 2150, 0.64, (200, 40, 70), 1, 2),
]
FALL_AT = None


def hall_hole(t, final=False):
    """(stage-1 growth, stage-2 growth) of the hole in the hall floor, 0..1."""
    if final:
        return 1.0, 1.0
    return seg(t, T["dropped"] + 0.05, T["dropped"] + 0.7, "out"), seg(t, T["eight"] + 0.0, T["eight"] + 0.6, "out")


def draw_hall_hole(fr, cam, g1, g2):
    g = max(g1, g2)
    if g <= 0:
        return
    k2 = g2
    cx = 768; rx = lerp(470 * g1, 800, k2) if g2 > 0 else 470 * g1
    ry = lerp(300 * g1, 390, k2) if g2 > 0 else 300 * g1
    rim_halo(fr, cam, cx, HALL_C[1], rx, ry, 21, a=110)
    d0 = ImageDraw.Draw(fr, "RGBA")
    for j in range(11):                                                          # cracks radiating across the polished floor
        a = j * 0.62 + 0.4
        pts = [(cx + (rx * 0.7 + 260 * i / 4) * math.cos(a + 0.08 * math.sin(i * 2 + j)), HALL_C[1] + (ry * 0.7 + 150 * i / 4) * math.sin(a)) for i in range(5)]
        d0.line([cam.S(p) for p in pts], fill=(34, 26, 34, 235), width=5, joint="curve")
    dark_poly(fr, cam, st.ragged(cx, HALL_C[1], rx, ry, 11, jit=0.17), col=(26, 14, 20), rim=(138, 124, 128), rim_w=5, inner=(4, 0, 6), wall=(110, 100, 112))
    d0 = ImageDraw.Draw(fr, "RGBA")
    for i in range(30):                                                          # rubble and chips of floor along the ragged rim
        a = 2 * math.pi * h01(i, 8)
        r_ = 1.0 + 0.1 * h01(i, 9)
        c = cam.S((cx + rx * r_ * math.cos(a), HALL_C[1] + ry * r_ * math.sin(a) + 6))
        rr = 4 + 7 * h01(i, 10)
        d0.ellipse((c[0] - rr, c[1] - rr * 0.7, c[0] + rr, c[1] + rr * 0.7), fill=(150 + int(30 * h01(i, 2)), 140, 138, 255), outline=(60, 50, 56, 255), width=2)


def hall_cars(fr, cam, t, final=False):
    """The eight cars: standing, then tilting and sinking one after another; fallen ones lie dim in the pit."""
    sp = [(i, c) for i, c in enumerate(CARS)]
    order1 = [i for i, c in sp if c[5] == 1]; order2 = [i for i, c in sp if c[5] == 2]
    for i, (x, y, sc, col, f, stg) in sp:
        if final:
            u = 1.0
        else:
            t0_ = (T["dropped"] + 0.55 + 0.26 * order1.index(i)) if stg == 1 else (T["eight"] + 0.2 + 0.2 * order2.index(i))
            u = seg(t, t0_, t0_ + 0.95, "in")
        lyr = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); dl = ImageDraw.Draw(lyr, "RGBA")
        sgn = 1 if x < 768 else -1
        yy = y + 330 * u * u
        tilt = sgn * (6 + 30 * u) * (1 if u > 0 else 0) if not final else sgn * (24 + 12 * h01(i, 4))
        scl = sc * (1 - 0.3 * u)
        colr = shade(col, 1 - 0.55 * u)
        st.car_side(dl, cam.S, OW / cam.vw, x + 36 * sgn * u, yy, s=scl * 1.0, col=colr, facing=f, tilt=tilt, sporty=True)
        if u < 0.2:                                                              # contact shadow under a standing car
            c0, c1 = cam.S((x - 230 * sc, y - 8 * sc)), cam.S((x + 230 * sc, y + 30 * sc))
            sh = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((c0[0], c0[1], c1[0], c1[1]), fill=(20, 20, 40, 90))
            fr.alpha_composite(sh)
        if u > 0.01:
            r, g, b, a = lyr.split()
            lyr.putalpha(a.point(lambda v: int(v * (0.85 if final else max(0.0, 1 - 0.9 * u * u)))))
        fr.alpha_composite(lyr)


def shot_museum(t):
    """The hero as a museum visitor in a long gallery: eight glossy cars in two rows; the floor cracks and drops away in two
    stages and the cars tilt and slide in one after another; he and the guard visibly react."""
    t0, t1 = T["kent"], T["nobody"]
    tf, te, tfi = T["dropped"], T["eight"], T["fell"]
    cam = cam_keys(t, [(t0, 768, 1800, 1512, "lin"), (tf - 0.3, 768, 1750, 1440, "io"), (te, 768, 1750, 1300, "io"), (t1, 768, 1750, 1200, "io")])
    sh = shake_xy(t, 9 * seg(t, tf + 0.3, tf + 1.2) * (1 - seg(t, tfi, t1)), 34)
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    fr = bg("P_museum_hall", cam)
    g1, g2 = hall_hole(t)
    draw_hall_hole(fr, cam, g1, g2)
    hall_cars(fr, cam, t)
    lay, d = layer()
    k = cam.k
    sk = seg(t, tf, tf + 0.5)
    h = stand(1200, 2640, 0.9, facing=-1, face="shock" if t > tf else "smug", look=(-0.6, -0.2), lean=lerp(0, 8, sk),
              hf=(lerp(46, 140, sk), lerp(30, -90, sk)), hb=(lerp(-40, 100, sk), lerp(30, -70, sk)), blink=blink(t, 0.5) if t < tf else 0,
              mouth="O" if t > tf + 0.3 else None, head=-6 * sk)
    g = stand(340, 2620, 0.9, style=GUARD, facing=1, face="shock" if t > tf else "neutral", look=(0.4, -0.3), hf=(lerp(46, 190, sk), lerp(30, -330, sk)),
              hb=(lerp(-30, 90, sk), lerp(30, -300, sk)), mouth="O" if t > tf + 0.2 else None, blink=blink(t, 0.7) if t < tf else 0, lean=-5 * sk)
    cshadow(d, cam, 1200, 2640, 0.9); cshadow(d, cam, 340, 2620, 0.9)
    puppet(lay, cam, g, 0.9, t)
    puppet(lay, cam, h, 0.9, t)
    if t > tf:                                                                   # dust rising from the drop
        for i in range(4):
            uu = seg(t, tf + 0.1 * i, tf + 1.6 + 0.2 * i)
            st.dust(lay, cam, 360 + 280 * i, 2150 - 260 * uu, 190 + 80 * uu, 0.28 * (1 - uu * 0.6), col=(190, 180, 176), blur=22)
    motes(lay, cam, t, 200, 1300, 1500, 2300, n=14, seed=5, col=(255, 250, 235), a=90)
    flatten(fr, lay, tint=MUSEUM, shadow=0.0)
    vignette(fr, 0.2, (20, 10, 14))
    if t > t0 + 0.2:
        tag(fr, "KENTUCKY · 2014", y=170)
    return fr, dict(sfx=[(tf + 0.1, "glass"), (tf + 0.7, "heavy_crash"), (te + 0.4, "heavy_crash"), (tfi, "clunk")])


def shot_hurt(t):
    """Nobody was hurt: a two-shot at the broken floor, stunned, then a shaky thumbs-up each; the toppled cars lie in the hole."""
    t0, t1 = T["nobody"], T["often"]
    cam = cam_keys(t, [(t0, 768, 1750, 1200, "lin"), (t1, 768, 1900, 1000, "io")])
    fr = bg("P_museum_hall", cam)
    draw_hall_hole(fr, cam, 1.0, 1.0)
    hall_cars(fr, cam, t, final=True)
    lay, d = layer()
    sh = seg(t, t0 + 0.8, t0 + 1.2)
    shake = math.sin((t - t0) * 24) * 12 * sh
    wipe = seg(t, t0 + 0.1, t0 + 0.5) * (1 - seg(t, t0 + 0.6, t0 + 0.9))
    h = stand(1020, 2640, 0.95, facing=-1, face="worried" if sh < 0.5 else "happy", look=(0.2, 0.1), hf=(lerp(46, 120, sh), lerp(30, -230, sh) + shake), hb=(-40, 30),
              open_f=False, blink=blink(t, 0.3))
    g = stand(520, 2620, 0.95, style=GUARD, facing=1, face="worried" if sh < 0.5 else "happy", look=(0.2, 0.1),
              hf=(lerp(lerp(46, 150, wipe), 120, sh), lerp(lerp(30, -300, wipe), -230, sh) - shake), hb=(-30, 30), blink=blink(t, 0.6))
    cshadow(d, cam, 1020, 2640, 0.95); cshadow(d, cam, 520, 2620, 0.95)
    puppet(lay, cam, g, 0.95, t)
    puppet(lay, cam, h, 0.95, t)
    st.dust(lay, cam, 768, 2000, 420, 0.15 * (1 - seg(t, t0, t0 + 1.5)), col=(190, 180, 176), blur=24)
    motes(lay, cam, t, 200, 1300, 1500, 2300, n=16, seed=6, col=(255, 250, 235), a=90)
    flatten(fr, lay, tint=MUSEUM, shadow=0.0)
    return fr, dict(sfx=[(t0 + 0.1, "exhale")])


# ---- Often the surface stays solid... then it fails
WALK_X0 = 140


def shot_solid(t):
    """Split view: the calm street on top while the cavern swells like a balloon below, the soil arch thinning with a pebble
    falling, and he strolls above it whistling."""
    t0, t1, tt = T["often"], T["then"], T["big"]
    cam = cam_keys(t, [(t0, 760, 1480, 1400, "lin"), (t1, 900, 1400, 1100, "io")])
    fr = bg("P_crosssection", cam)
    u = seg(t, t0, t1 + 0.3, "io")
    cx, cy, rx, ry = hollow_now(u)
    dark_poly(fr, cam, st.ragged(cx, cy, rx, ry, 3, jit=0.07), col=(30, 16, 12), rim=(160, 108, 66), rim_w=7, inner=(6, 2, 4))
    lay, d = layer()
    k = cam.k
    s = 0.8
    ff, fb, bob, k_, spd = walk(t)
    x = WALK_X0 + spd * s * (t - t0)
    p = stand(x, SURF, s, ff=ff, fb=fb, face="whistle", hf=(46 + 40 * k_, 34), hb=(-50 - 40 * k_, 30), look=(0.8, -0.2), blink=blink(t, 0.2), lean=2)
    p["y"] = SURF - fl(s) + bob * s
    cshadow(d, cam, x, SURF + 4, s)
    puppet(lay, cam, p, s, t)
    holdmug(ImageDraw.Draw(lay, "RGBA"), cam, dict(p, hf=(46 + 40 * k_, 34)), s, t, steam=0.5)
    d = ImageDraw.Draw(lay, "RGBA")
    if u > 0.5:                                                                  # notes of the whistle
        for i in range(2):
            uu = ((t * 0.8) + i * 0.5) % 1
            c = cam.T((x + 90 + 40 * uu, SURF - 380 * s - 120 * uu)); f = font(int(70 * k))
            d.text(c, "♪", font=f, fill=(255, 255, 255, int(220 * (1 - uu))), anchor="mm")
    for i in range(int(2 + 8 * u)):                                              # pebbles dropping from the thinning arch
        uu = ((t - t0) * 0.55 + h01(i, 1)) % 1
        st.pebble(d, cam.T, k, cx - rx * 0.6 + rx * 1.2 * h01(i, 2), cy - ry + 40 + (ry * 1.5) * uu * uu, r=9 + 6 * h01(i, 3))
    if u > 0.55:                                                                 # hairline cracks in the arch
        for i in range(4):
            xx = cx - rx * 0.5 + rx * 0.33 * i
            st.crack(d, cam.T, k, [(xx, SURF + 50), (xx + 26, SURF + 100), (xx - 6, SURF + 150)], seg(t, t0 + 2.0, t1), w=5)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.25 + 0.15 * u, (20, 8, 4))
    return fr, dict(sfx=[(t0 + 0.2, "hum"), (tt, "creak")])


def shot_spread(t):
    """'Then it can fail in hours': a crack races across the paving towards him; he looks down, mug in hand, and steps back."""
    t0, th = T["then"], T["hours"]
    tc = th - 0.25
    cam = cam_keys(t, [(t0, 800, 1850, 1000, "lin"), (tc, 800, 1900, 860, "io")])
    sh = shake_xy(t, 5 * seg(t, t0 + 0.4, tc), 40)
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    fr = bg("P_street_day", cam)
    lay, d = layer()
    k = cam.k
    cu = seg(t, t0 + 0.1, tc - 0.05, "out")
    main = [(310, 2250), (400, 2200), (470, 2230), (560, 2170), (630, 2200), (710, 2140), (770, 2160), (840, 2125)]
    st.crack(d, cam.T, k, main, cu, w=15)
    st.crack(d, cam.T, k, [(470, 2230), (500, 2300), (570, 2330)], max(0, cu - 0.2) * 1.3, w=10)
    st.crack(d, cam.T, k, [(630, 2200), (660, 2270), (740, 2300)], max(0, cu - 0.4) * 1.6, w=10)
    st.crack(d, cam.T, k, [(710, 2140), (770, 2080), (840, 2060)], max(0, cu - 0.6) * 2.0, w=9)
    for i in range(10):                                                          # grit hopping out of the crack
        uu = ((t - t0) * 1.3 + i / 10) % 1
        if cu > 0.3:
            st.pebble(d, cam.T, k, 560 + 40 * i, 2150 - 90 * math.sin(math.pi * uu) + 12 * h01(i, 2), r=5 + 4 * h01(i, 1), col=(112, 104, 100))
    back = seg(t, t0 + 0.35, tc, "io")
    hx = lerp(740, 930, back)
    ff, fb, bob, k_, spd = walk(t)
    moving = 0 < back < 1
    p = stand(hx, DAY_FLOOR, 0.95, facing=-1, face="shock", look=(0.8, 0.9), lean=lerp(4, -8, back), head=lerp(8, -4, back), blink=0,
              ff=ff if moving else STAND["ff"], fb=fb if moving else STAND["fb"], hf=(lerp(52, 30, back), lerp(34, -215, back)), hb=(lerp(-50, 90, back), lerp(30, -220, back)),
              mouth="O" if back > 0.2 else None)
    p["y"] = DAY_FLOOR - fl(0.95) + (bob * 0.95 if moving else 0)
    cshadow(d, cam, hx, DAY_FLOOR, 0.95)
    puppet(lay, cam, p, 0.95, t)
    holdmug(ImageDraw.Draw(lay, "RGBA"), cam, p, 0.95, t, steam=0.4)
    st.dust(lay, cam, 640, 2190, 180, 0.4 * cu, col=(190, 160, 120), blur=10)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.3 + 0.2 * cu, (30, 10, 10))
    return fr, dict(sfx=[(t0 + 0.2, "creak")])


def shot_fail(t):
    """Hard cut: the arch gives; the road slab breaks into pieces that fall in a dust cascade; he leaps for the lamp post and
    clings, feet dangling; a street clock spins through the hours; his mug falls away."""
    t0, th, t1 = T["then"], T["hours"], T["ifsee"]
    tc = th - 0.25
    if t < tc:
        return shot_spread(t)
    cam = cam_keys(t, [(tc, 900, 1140, 1450, "lin"), (tc + 0.8, 960, 1200, 1250, "io"), (t1, 1000, 1180, 1150, "io")])
    sh = shake_xy(t, 22 * max(0, 1 - (t - tc) * 0.6) * (t > tc), 40) if t > tc else (0, 0)
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    fr = bg("P_crosssection", cam)
    hu = 1.0
    cx, cy, rx, ry = hollow_now(hu)
    dark_poly(fr, cam, st.ragged(cx, cy, rx, ry, 3, jit=0.07), col=(26, 12, 10), rim=(160, 108, 66), rim_w=7, inner=(4, 0, 2))
    if t > tc:                                                                   # the ground under the street is gone: a wide dark pit
        dark_poly(fr, cam, st.ragged(768, 1480, 790, 340, 9, jit=0.04), col=(14, 8, 8), rim=(120, 80, 50), rim_w=6, inner=(0, 0, 0), wall=(70, 44, 30))
    lay, d = layer()
    k = cam.k
    pieces = []
    N = 7
    for i in range(N):                                                           # the slab (sidewalk + road) in jagged pieces
        xa = i * 1536 / N; xb = (i + 1) * 1536 / N
        j0 = 40 * math.sin(i * 2.3 + 1); j1 = 40 * math.sin((i + 1) * 2.3 + 1)
        poly = [(xa + j0, 1135 + 22 * math.sin(i * 1.7)), (xb + j1, 1135 + 22 * math.sin((i + 1) * 1.7)), (xb + j1 * 0.6, 1305), (xa + j0 * 0.6, 1305)]
        pieces.append((i, poly))
    for i, poly in pieces:
        spr = sprite(f"slab{i}", "P_crosssection", poly)
        dly = 0.07 * abs(i - 3) + 0.04 * i
        u = seg(t, tc + dly, tc + dly + 1.3, "in")
        sgn = -1 if i % 2 else 1
        paste_sprite(fr, cam, spr, dx=30 * sgn * u, dy=1100 * u, rotdeg=sgn * (14 + 6 * i % 5) * u, scale=1 - 0.2 * u, dark=0.7 * u)
    jump = seg(t, tc - 0.05, tc + 0.7, "out")
    x0, floor0 = 840, SURF
    hx = lerp(x0, 1160, jump)
    arc = -240 * math.sin(math.pi * seg(t, tc - 0.05, tc + 0.7, "lin"))
    s = 0.6
    if t < tc - 0.05:
        ff, fb, bob, k_, spd = walk(t)
        p = stand(x0 + spd * s * (t - t0 - 0.0) * 0.0, floor0, s, ff=ff, fb=fb, face="whistle", hf=(46 + 40 * k_, 34), hb=(-50 - 40 * k_, 30), look=(0.8, -0.2))
    else:
        cling = seg(t, tc + 0.55, tc + 0.8)
        hip_y = lerp(floor0 - fl(s) + arc, 1000, cling)
        p = base(x=hx, y=hip_y, facing=1, style=HERO, face="shock", mouth="scream", look=(0.5, -0.2), rot=lerp(-10, 0, cling), lean=lerp(10, 6, cling),
                 ff=(lerp(40, 20 + 10 * math.sin(t * 7), cling), lerp(170, 215, cling)), fb=(lerp(-20, -24 + 14 * math.sin(t * 6 + 1), cling), lerp(190, 212, cling)),
                 hf=(lerp(100, 130, cling), lerp(-120, -240, cling)), hb=(lerp(-30, 100, cling), lerp(-120, -220, cling)), open_f=True, open_b=True, blink=0)
        if cling > 0.9:
            p["hf"] = to_local(p, s, (1196, hip_y - 190)); p["hb"] = to_local(p, s, (1196, hip_y - 120)); p["open_f"] = False; p["open_b"] = False
    if t < tc - 0.05:
        cshadow(d, cam, p["x"], SURF + 4, s)
    puppet(lay, cam, p, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    mt = t - tc
    if t < tc + 0.05:
        pass
    else:                                                                        # the mug is let go, spins away into the pit
        st.mug(d, cam.T, k, 900 + 60 * mt, 1050 + 600 * mt * mt, ang=300 * mt, s=1.1)
    if t > tc:
        for i in range(5):
            u_ = seg(t, tc + 0.1 * i, tc + 1.6 + 0.1 * i)
            st.dust(lay, cam, 160 + 300 * i, 1260 - 220 * u_, 180 + 90 * u_, 0.75 * (1 - u_ * 0.5), col=(190, 160, 120), blur=7)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.3, (20, 8, 4))
    return fr, dict(sfx=[(tc - 0.1, "creak"), (tc + 0.05, "boom"), (tc + 0.3, "heavy_crash"), (tc + 1.0, "rumble")])


# ---- the advice and the ending
def shot_advice(t):
    """Fresh cracks (an insert: a crack runs further as we watch), a sagging road, then he is back on safe pavement, phone to ear,
    waving the neighbours back while officials, tape and cones arrive."""
    t0, tsag, tst, t1 = T["ifsee"], T["sag"], T["step"], T["ground"]
    cam = cam_keys(t, [(t0, 790, 2380, 760, "lin"), (tsag - 0.1, 800, 2330, 640, "io"), (tsag + 0.2, 768, 2050, 1250, "io"), (tst - 0.3, 768, 1790, 1100, "io"),
                       (t1, 768, 1790, 860, "lin")])
    fr = bg("P_street_tape", cam)
    lay, d = layer()
    k = cam.k
    fc = seg(t, t0 + 0.2, tsag, "out")
    st.crack(d, cam.T, k, [(690, 2420), (730, 2370), (700, 2320), (760, 2290)], fc, w=9)
    for i in range(6):                                                           # crumbs falling from the fresh crack
        uu = ((t - t0) * 0.9 + i / 6) % 1
        st.pebble(d, cam.T, k, 700 + 50 * i, 2340 + 130 * uu * uu, r=6 + 3 * h01(i, 1), col=(112, 104, 100)) if t < tsag else None
    sg = seg(t, tsag - 0.2, tsag + 0.8)
    if sg > 0:                                                                   # the sag: the road dips, little pebbles roll in
        for i in range(8):
            uu = ((t - tsag) * 0.6 + i / 8) % 1
            st.pebble(d, cam.T, k, 450 + 650 * h01(i, 2) + (768 - 450 - 650 * h01(i, 2)) * uu * 0.4, 2000 + 220 * uu, r=8)
    ap = seg(t, tst, tst + 0.6, "out")                                           # officials walk in behind him
    if t > tst - 0.3:
        w = math.sin((t - tst) * 9)
        bk = seg(t, tst - 0.3, t1 - 0.3, "io")
        hx, hf_ = lerp(700, 560, bk), 2250
        ff, fb, bob, kk, spd = walk(t)
        n = stand(260, 1500, 0.5, style=NEIGH, face="shock", look=(1, 0), facing=1, hf=(46, 30), hb=(-50, 28), blink=blink(t, 0.2))
        for xx, o_ in ((1150, 0), (1010, 1)):
            ox = lerp(1700 - 60 * o_, xx, ap)
            ff2, fb2, bob2, kk2, spd2 = walk(t + o_)
            o = stand(ox, 1490 + 20 * o_, 0.5, style=OFFICIAL, facing=-1, ff=ff2 if ap < 1 else STAND["ff"], fb=fb2 if ap < 1 else STAND["fb"],
                      face="determined", look=(-1, 0), hf=(60, -200) if o_ else (46, 30), hb=(-40, 30), blink=blink(t, 0.5 * o_))
            cshadow(d, cam, ox, 1490 + 20 * o_, 0.5)
            puppet(lay, cam, o, 0.5, t)
            st.hardhat(d, cam.T, k, *rig.world_point(live(o), 0.5, (8, -340)), s=0.5)
        cshadow(d, cam, 260, 1500, 0.5)
        puppet(lay, cam, n, 0.5, t)
        moving = 0 < bk < 1
        h = stand(hx, hf_, 1.1, face="worried", look=(1, 0.2), facing=1, hf=(40, -300), hb=(lerp(-40, 120, seg(t, tst, tst + 0.4)), -200 + 70 * w * seg(t, tst, tst + 0.4)),
                  ff=ff if moving else STAND["ff"], fb=fb if moving else STAND["fb"], lean=-4, blink=blink(t, 0.4), mouth="O" if int(t * 6) % 2 else "smile")
        h["y"] = hf_ - fl(1.1) + (bob * 1.1 if moving else 0)
        cshadow(d, cam, hx, hf_, 1.1)
        puppet(lay, cam, h, 1.1, t)
        ph = rig.world_point(live(h), 1.1, h["hf"]); ph = (ph[0] - 62, ph[1] + 20)
        pim = props.phone(None, 0, 0, 0.6 * k * 1.7, k).rotate(-15, expand=True)
        lay.alpha_composite(pim, (int(cam.T(ph)[0] - pim.width / 2), int(cam.T(ph)[1] - pim.height / 2)))
    motes(lay, cam, t, 300, 1300, 1300, 2300, n=12, seed=8, col=(255, 220, 160), a=100)
    flatten(fr, lay, tint=(1.0, 0.92, 0.85), shadow=0.0)
    vignette(fr, 0.25, (40, 16, 10))
    return fr, dict(sfx=[(t0 + 0.25, "tick"), (tst + 0.1, "beep"), (tst + 0.9, "tape")])


def shot_end(t):
    """Top-down: a perfectly round hole in the street; he stands beside the rim; the camera drifts down to him for the closing
    line, a nervous shrug-grin, then black on the last word."""
    t0, th, e = T["ground"], T["hole"], T["end"]
    hx, hy = 700, 1070                                                           # he stands on the road beside the rim (hole centre ~ (1060, 1160))
    cam = cam_keys(t, [(t0, 900, 1250, 1500, "lin"), (th - 0.4, 860, 1150, 1250, "io"), (e, 780, 1060, 880, "io"), (DUR, 775, 1050, 860, "lin")])
    fr = bg("P_hole_top", cam)
    lay, d = layer()
    k = cam.k
    sg = seg(t, th - 0.3, th + 0.8)
    c0, c1 = cam.T((hx - 130, hy - 6)), cam.T((hx + 150, hy + 40))
    d.ellipse((c0[0], c0[1], c1[0], c1[1]), fill=(8, 10, 20, 120))
    p = stand(hx, hy, 0.55, face="worried" if sg < 0.3 else "smug", look=(1, 0.3), hf=(lerp(46, 20, sg), lerp(30, -150, sg)), hb=(lerp(-50, 20, sg), lerp(28, -150, sg)),
              blink=blink(t, 0.4), head=-8 * sg, facing=1, open_f=True, open_b=True, mouth="grin" if sg > 0.5 else None)
    p["y"] = hy - fl(0.55) - 12 * math.sin(sg * math.pi)                       # the shrug: shoulders up and down
    puppet(lay, cam, p, 0.55, t)
    motes(lay, cam, t, 400, 1300, 900, 1500, n=12, seed=2, col=(220, 200, 170), a=80)
    flatten(fr, lay, tint=(1.0, 0.97, 0.94), shadow=0.0)
    vignette(fr, 0.35, (10, 10, 18))
    if t > e + 0.25:
        fr = Image.new("RGBA", fr.size, (0, 0, 0, 255))
    return fr, dict(sfx=[(e + 0.6, "drip")])


SHOTS = [
    (0, shot_walk), (T["under"], shot_under), (T["leak"], shot_leak), (T["cavern"], shot_cavern), (T["some"], shot_crack),
    (T["lamp"], shot_lean), (T["guat"], shot_guat), (T["experts"], shot_sewer), (T["kent"], shot_museum), (T["nobody"], shot_hurt),
    (T["often"], shot_solid), (T["then"], shot_fail), (T["ifsee"], shot_advice), (T["ground"], shot_end),
]
WIPES = {T["under"]: ("down", 0.55), T["cavern"]: ("down", 0.6), T["experts"]: ("down", 0.55), T["often"]: ("up", 0.55)}


def shot_idx(t):
    cur = 0
    for i, s in enumerate(SHOTS):
        if t >= s[0]:
            cur = i
    return cur


def soil_wipe(a, b, u, direction):
    """A ragged soil-edged wipe (no rectangular seam): b revealed behind a torn, crumbly edge sweeping down (or up)."""
    ys = [(-260 + u * (OH + 520)) if direction == "down" else (OH + 260 - u * (OH + 520))]
    edge = [(x, ys[0] + 70 * math.sin(x * 0.013 + 1) + 40 * math.sin(x * 0.037) + 22 * math.sin(x * 0.09)) for x in range(-20, OW + 40, 20)]
    m = Image.new("L", (OW, OH), 0); md = ImageDraw.Draw(m)
    if direction == "down":
        md.polygon([(-20, -400)] + edge + [(OW + 40, -400)], fill=255)
    else:
        md.polygon([(-20, OH + 400)] + edge + [(OW + 40, OH + 400)], fill=255)
    out = Image.composite(b.convert("RGBA"), a.convert("RGBA"), m.filter(ImageFilter.GaussianBlur(2)))
    dd = ImageDraw.Draw(out, "RGBA")
    dd.line(edge, fill=(58, 36, 22, 255), width=34, joint="curve")
    dd.line(edge, fill=(104, 70, 40, 255), width=14, joint="curve")
    for i in range(24):                                                          # crumbs on the edge
        x = (i * 47 + 20) % OW; e_ = edge[min(len(edge) - 1, x // 20)]
        r = 5 + 7 * h01(i, 3)
        dd.ellipse((x - r, e_[1] + 12 * h01(i, 4) - r, x + r, e_[1] + 12 * h01(i, 4) + r), fill=(80, 52, 30, 255))
    return out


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
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (12, 10, 18)), GRAIN[1]), 0.3)
    return Image.blend(img, ImageChops.overlay(img, GRAIN[0]), 0.4)


def frame_at(t):
    i = shot_idx(t)
    out = SHOTS[i][1](t)
    fr = out[0] if isinstance(out, tuple) else out
    w = WIPES.get(SHOTS[i][0])
    if w and i > 0 and t - SHOTS[i][0] < w[1]:
        prev = SHOTS[i - 1][1](t)
        pf = prev[0] if isinstance(prev, tuple) else prev
        fr = soil_wipe(pf, fr, (t - SHOTS[i][0]) / w[1], w[0])
    return fr


def render(i):
    t = i / FPS
    if "--keep" in ARGS and (OUT / "frames" / f"f{i:04d}.png").exists():
        return i
    fr = frame_at(t)
    if fr.size != (OW, OH):
        fr = fr.resize((OW, OH), Image.LANCZOS)
    grade(fr).save(OUT / "frames" / f"f{i:04d}.png")
    return i


SFX = [
    (0.0, "bird"), (T["under"] + 0.1, "whoosh"), (T["under"] + 0.4, "hum"), (T["leak"] + 1.2, "drip"), (T["leak"] + 2.4, "drip"), (T["grain"] + 0.1, "dust"),
    (T["cavern"] + 0.05, "whoosh"), (T["cavern"] + 0.4, "rumble"), (T["growing"], "rumble"), (T["some"] + 0.05, "whoosh"), (T["cracks"] + 0.05, "tick"),
    (T["pave"] + 0.1, "tick"), (T["lamp"] + 0.25, "creak"), (T["leans"] + 0.2, "creak"), (T["puddle"] + 0.4, "trickle"),
    (T["storm"] + 0.05, "boom"), (T["vast"] + 0.1, "rumble"), (T["vast"] + 0.4, "heavy_crash"), (T["sewer"] + 0.3, "drip"), (T["hollow"], "creak"),
    (T["kent"] + 0.05, "whoosh"), (T["dropped"] + 0.1, "glass"), (T["dropped"] + 1.0, "heavy_crash"), (T["eight"] + 1.0, "heavy_crash"), (T["fell"] + 0.15, "thud"),
    (T["nobody"] + 0.15, "exhale"), (T["often"] + 0.05, "whoosh"), (T["often"] + 0.3, "hum"), (T["big"], "creak"), (T["then"] + 0.4, "creak"),
    (T["then"] + 0.6, "boom"), (T["then"] + 0.9, "heavy_crash"), (T["ifsee"] + 0.1, "tick"), (T["step"] + 0.2, "beep"), (T["step"] + 1.0, "tape"),
    (T["end"] + 0.6, "drip"),
]
SFX_MAP = {"whoosh": [("whoosh", {"gain": 0.8})], "hum": [("hum", {"gain": 0.8})], "drip": [("click", {"gain": 0.3})], "dust": [("dust", {})],
           "rumble": [("rumble", {"gain": 0.9})], "tick": [("click", {"gain": 0.4})], "creak": [("creak", {"gain": 1.0})], "trickle": [("dust", {"gain": 0.6})],
           "boom": [("boom", {})], "heavy_crash": [("heavy_crash", {"gain": 0.9})], "glass": [("glass", {})], "thud": [("thud", {"strength": 0.8})],
           "exhale": [("breath", {"gain": 1.4})], "beep": [("click", {"gain": 0.35})], "tape": [("whoosh", {"gain": 0.5}), ("click", {"gain": 0.4})],
           "bird": [("tick", {"gain": 0.2})]}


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
    for ts, kind in sorted(SFX):
        for typ, extra in SFX_MAP[kind]:
            ev.append(dict(f=int(ts * FPS) + 1, type=typ, **extra))
    (OUT / "events.json").write_text(json.dumps(ev))
    beds = [[0, "forest"], [T["under"], "underwater"], [T["some"], "forest"], [T["lamp"], "forest"], [T["guat"], "storm"], [T["experts"], "underwater"],
            [T["kent"], "room"], [T["often"], "underwater"], [T["then"] + 0.5, "room"], [T["ifsee"], "market"], [T["ground"], "frozen"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 84, "cues": [[0, "mystery"], [T["under"], "tense"], [T["some"], "mystery"],
                                                                              [T["guat"], "tense"], [T["kent"], "mystery"], [T["nobody"], "playful"],
                                                                              [T["often"], "tense"], [T["then"], "hit"], [T["ifsee"], "mystery"],
                                                                              [T["ground"], "mystery"], [T["end"] + 0.3, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "ep25.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "ep25.mp4", OUT / "ep25_sub.mp4", "--start", "1.0")
    os.replace(OUT / "ep25_sub.mp4", OUT / "ep25.mp4")
    print("done", OUT / "ep25.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
