""""What if a meteorite crashed through your roof?" (Channel 2, episode 6, 2026-12-08)

python3 channel2/stories/meteorite_crashed_through_ep6/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md (approved by the user in Telegram 2026-12-08). Same method as the cruise baseline:
painted plates (plates/, free CPU generator) + the cut-out hero (Ann) and props drawn in code (channel2/puppet incl.
rock_props.py), every cut anchored to the words of Joey's take (at("phrase")). VOICE_DIR holds vo.mp3 + words.json
(the take slowed by atempo 0.90 to 149 wpm, word times divided by 0.90 as in the cruise episode).
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
import plane_props as pp                                            # noqa: E402
import rock_props as rp                                             # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from actions import STAND, ease, blink, to_local, walk, hip_y       # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 1.3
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
    rock=at("a rock from"), through=at("through a living"), hodges=at("Ann Hodges"), smashed=at("smashed"), radio=at("radio"),
    bounced=at("bounced"), hip=at("hit her hip"), woke=at("She woke"), bruised=at("bruised"), became=at("She became"),
    injured=at("injured"), meteorite=at("meteorite"), police=at("The police"), airforce=at("Then the Air"),
    landlady=at("Then her landlady"), birdie=at("Birdie Guy"), sued=at("sued"), saying=at("saying"), belonged=at("belonged"),
    prop=at("property owner"), survived=at("Ann had survived"), now=at("Now she"), before=at("Before the case"),
    settled=at("they settled"), gave=at("The landlady gave"), five=at("five hundred"), dollars=at("dollars"),
    keep=at("Ann got to"), hit=at("Hit by"), sky=at("sky"), sued2=at("Sued over"), rock2=at("over a rock"), next=at("Next time"),
    check=at("check"), who=at("who owns"), owns=at("owns the"), roof=at("the roof"), end=WORDS[-1]["e"],
)
T["roof"] = WORDS[-1]["s"]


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


def clamped(cam):
    c = clamp_cam(cam)
    return c


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay, "RGBA")


NIGHT = (0.80, 0.86, 1.0)
WARM = (1.0, 0.93, 0.84)
DAY = (1.0, 0.98, 0.94)


def flatten(frame, lay, tint=WARM, shadow=0.30, sdir=(10, 16), rim=None):
    """Composite a puppet/prop layer: a soft drop shadow, the scene's tint, and an optional rim light
    rim = (lx, ly, (r, g, b), strength): the light comes from the (lx, ly) side (integration, improvement 2)."""
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), (10, 12, 26, 0))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(9)))
        frame.alpha_composite(sh, (sdir[0], sdir[1]))
    tinted = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                  b.point(lambda v: int(v * tint[2])), a))
    frame.alpha_composite(tinted)
    if rim:
        lx, ly, col, st = rim
        n = math.hypot(lx, ly) or 1
        shifted = ImageChops.offset(a, int(-lx / n * 9), int(-ly / n * 9))
        edge = ImageChops.subtract(a, shifted).filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: min(255, int(v * 2.2 * st)))
        rl = Image.new("RGBA", (OW, OH), col + (0,))
        rl.putalpha(ImageChops.multiply(edge, a))
        frame.alpha_composite(rl)
    return frame


def contact(fr, cam, x, y, w, a=0.45, h=0.13):
    """A soft contact shadow ellipse on the floor under a puppet or prop (world x, y, width)."""
    sm = Image.new("L", (OW, OH), 0)
    c = cam.S((x, y)); rw = w * OW / cam.vw / 2
    ImageDraw.Draw(sm).ellipse((c[0] - rw, c[1] - rw * h * 2, c[0] + rw, c[1] + rw * h * 2), fill=int(255 * a))
    sm = sm.filter(ImageFilter.GaussianBlur(10))
    sh = Image.new("RGBA", (OW, OH), (12, 8, 14, 0)); sh.putalpha(sm)
    fr.alpha_composite(sh)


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


def vignette(fr, amount, col=(10, 6, 12)):
    if amount <= 0:
        return fr
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.15, -OH * 0.08, OW * 1.15, OH * 1.08), fill=255)
    dark = Image.new("RGBA", fr.size, col + (255,))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(150))).point(lambda x: int(x * amount)))
    fr.alpha_composite(dark)
    return fr


def tag(fr, text, y=150):
    f = font(40); w = f.getlength(text) + 56
    panel_text(fr, (OW / 2 - w / 2, y, OW / 2 + w / 2, y + 74), [(text, 40, (255, 255, 255))], bg=(40, 24, 20), border=(255, 255, 255), bw=4)


def puffs(fr, cam, items, blur=7):
    """Soft dust / smoke blobs [(x, y, r, alpha, (r, g, b))] in world units, blurred at half resolution (no hard edges)."""
    sm = Image.new("RGBA", (OW // 2, OH // 2), (0, 0, 0, 0)); dd = ImageDraw.Draw(sm)
    for x, y, r, a, col in items:
        c = cam.S((x, y)); c = (c[0] / 2, c[1] / 2); rr = r * OW / cam.vw / 2
        if -rr < c[0] < OW / 2 + rr and -rr < c[1] < OH / 2 + rr:
            dd.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=col + (int(max(0, min(255, a))),))
    fr.alpha_composite(sm.filter(ImageFilter.GaussianBlur(blur)).resize((OW, OH), Image.BILINEAR))


def motes(fr, cam, box, n, t, col=(255, 240, 215), r=(5, 14), vy=45, seed=0, alpha=170, t0=0.0):
    """Drifting dust motes inside a world box (slow, falling, with a sideways wobble)."""
    x0, y0, x1, y1 = box
    items = []
    for i in range(n):
        x = x0 + (x1 - x0) * h01(i, seed) + 24 * math.sin((t - t0) * 0.9 + i * 1.7)
        y = y0 + ((h01(i, seed + 1) * (y1 - y0) + vy * (t - t0)) % (y1 - y0))
        items.append((x, y, r[0] + (r[1] - r[0]) * h01(i, seed + 2), alpha * (0.5 + 0.5 * h01(i, seed + 3)), col))
    puffs(fr, cam, items, blur=2)


def starburst(d, Tf, k, x, y, r, rays=9, col=(255, 240, 150, 255), rot=0.0, ow=True):
    pts = []
    for i in range(rays * 2):
        a = math.pi * i / rays + rot
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(Tf((x + rr * math.cos(a), y + rr * math.sin(a))))
    d.polygon(pts, fill=col)


def moonbeam(fr, cam, apex, target, width, st=0.35, col=(150, 190, 255)):
    a = cam.S(apex); b = cam.S(target)
    fr.alpha_composite(pp_beam(fr.size, a, b, width * OW / cam.vw, st, col))


def pp_beam(size, apex, target, width, strength, col):
    lay = Image.new("RGBA", size, (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    dx, dy = target[0] - apex[0], target[1] - apex[1]
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n, dx / n
    for i in range(8, 0, -1):
        w = width * i / 8
        dd.polygon([apex, (target[0] + px * w, target[1] + py * w), (target[0] - px * w, target[1] - py * w)],
                   fill=col + (int(255 * strength / 8),))
    return lay.filter(ImageFilter.GaussianBlur(18))


def path_pos(t, segs):
    """segs: [(ta, (x, y), tb, (x, y), ease_y)]: x moves linearly, y eased (a parabola for a thrown / falling rock)."""
    for ta, pa, tb, pb, ky in segs:
        if t <= tb:
            u = max(0.0, (t - ta) / (tb - ta))
            return (lerp(pa[0], pb[0], u), lerp(pa[1], pb[1], ease(u, ky)))
    return segs[-1][3]


# ------------------------------------------------------------------ the cast (the hero is locked: only clothes change)
ANN = dict(pack=False, hair_scale=1.1, colors=dict(hoodie=(226, 110, 130), hoodie_dk=(190, 84, 108), pants=(88, 70, 120), pants_dk=(66, 52, 92)))
ANN_DUST = dict(ANN, colors=dict(ANN["colors"], hair=(196, 190, 178), hair_hl=(226, 222, 212)))


def dust_style(u):
    """Ann's hair: u=1 grey with plaster dust, u=0 her normal brown (blended while she brushes it off)."""
    c = ANN["colors"]; h = ANN_DUST["colors"]
    mix = lambda a, b: tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))             # noqa: E731
    cc = dict(c)
    for key in ("hair", "hair_hl"):
        cc[key] = mix(rig_default(key), h[key])
    return dict(ANN, colors=cc)


DEFAULT_HAIR = dict(hair=(58, 32, 22), hair_hl=(110, 62, 36))


def rig_default(key):
    return DEFAULT_HAIR[key]


def person(top, skin, hair, pants=(60, 64, 80), **kw):
    st = dict(pack=False, compass=False, stripes=False, hair_scale=0.85, ponytail=False, hair_hl=False,
              colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=pants, pants_dk=shade(pants, 0.78), skin=skin,
                          skin_dk=shade(skin, 0.86), hair=hair, boot=(60, 44, 36), boot_dk=(40, 30, 24)))
    st.update(kw)
    return st


CHIEF = person((44, 66, 120), (222, 170, 126), (40, 28, 22), pants=(30, 40, 82), pilot_cap=((30, 44, 92), (236, 196, 70)))
AIRMAN = person((112, 132, 164), (246, 214, 184), (120, 70, 30), pants=(92, 112, 142), pilot_cap=((104, 124, 156), (226, 226, 236)))
AIRMAN2 = person((112, 132, 164), (190, 130, 90), (30, 22, 18), pants=(92, 112, 142), pilot_cap=((104, 124, 156), (226, 226, 236)))
BIRDIE = person((140, 84, 160), (250, 224, 200), (176, 176, 182), pants=(112, 66, 132), hair_scale=1.0, ponytail=True)
SCI = person((246, 246, 248), (190, 130, 90), (60, 50, 45), pants=(70, 74, 90), beard=(60, 50, 45), hair_scale=0.9)
PHOTO = person((128, 98, 66), (205, 150, 105), (30, 22, 18), pants=(60, 56, 52), hair_scale=0.8)
ADULT_TOPS = [(220, 90, 120), (70, 150, 200), (240, 190, 70), (110, 190, 120), (170, 110, 200), (250, 140, 60)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (250, 224, 200), (205, 150, 105)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150)]


def townsfolk(i):
    return person(ADULT_TOPS[i % 6], ADULT_SKIN[(i * 3 + 1) % 5], ADULT_HAIR[(i * 2 + 1) % 5], hair_scale=0.8 + 0.25 * h01(i, 14),
                  ponytail=(i % 3 == 2))


def walker(t, x, ground, s, facing=1, stride=92, period=0.72, lift=34, **kw):
    ff, fb, bob, sw, spd = walk(t, stride, period, lift)
    q = base(x=x, y=hip_y(ground, s, bob), facing=facing, ff=ff, fb=fb, hf=(46 + 50 * sw, 34), hb=(-50 - 50 * sw, 34), lean=4)
    q.update(kw)
    return q, spd


def stand(x, ground, s, facing=1, **kw):
    return base(x=x, y=hip_y(ground, s, 0), facing=facing, **kw)


def lying(t, x=775, y=1655, **kw):
    """Ann asleep on her back on the couch: head to the left, a slow breath."""
    q = base(x=x, y=y + 3 * math.sin(t * 1.8), facing=1, rot=-90, lean=1.5 * math.sin(t * 1.8), ff=(26, 212), fb=(-26, 212), hf=(40, 50),
             hb=(-30, 64), face="neutral", look=(0.0, 0.0), blink=1.0, style=ANN)
    q.update(kw)
    return q


def seated(t, x=640, y=1655, **kw):
    q = base(x=x, y=y + 58, facing=1, ff=(150, 120), fb=(110, 130), hf=(80, 70), hb=(-10, 80), face="neutral", style=ANN, blink=blink(t, 0.4))
    q.update(kw)
    return q


# ================================================================== shots
HOLE = (1180, 250)                       # the ceiling hole in P_living (the rock came through here)
RADIO = (1385, 1555)                     # the console radio on its cabinet, P_living
COUCH_Y = 1655                           # hip height of Ann lying / sitting on the couch
ROCK_REST = (850, 1992)                  # where the rock ends up on the rug


def hole_layer(fr, cam, t, patch=0.0, rx=250, ry=110):
    lay, d = layer()
    rp.ceiling_hole(d, cam.T, cam.k, HOLE[0], HOLE[1], rx=rx, ry=ry, t=t, patch=patch)
    flatten(fr, lay, tint=(1, 1, 1), shadow=0.0)


def radio_layer(fr, cam, u, t):
    if u <= 0:
        return
    lay, d = layer()
    rp.radio_damage(d, cam.T, cam.k, RADIO[0], RADIO[1], min(1.0, u), t)
    flatten(fr, lay, tint=WARM, shadow=0.0)


def rock_glow(fr, cam, x, y, r, heat=1.0):
    c = cam.S((x, y))
    fr.alpha_composite(rp.glow(fr.size, c, r * OW / cam.vw, (255, 150, 60), 0.55 * heat))


def comet_trail(fr, cam, pos_fn, u, n=34, dstep=0.012, base_r=44):
    items = []
    for j in range(n):
        p = pos_fn(u - j * dstep)
        f = j / n
        col = (255, int(190 - 100 * f), int(80 - 40 * f)) if f < 0.3 else (200 - int(60 * f), 190 - int(70 * f), 190 - int(70 * f))
        items.append((p[0], p[1], base_r * (0.6 + 1.6 * f), 215 * (1 - f) ** 1.1, col))
    puffs(fr, cam, items[::-1], blur=5)


def shot_sky(t):
    """Frame 0: the rock already slashing across the night sky over the town, a burning trail behind it (the hook)."""
    t1 = T["through"]
    cam = cam_keys(t, [(0, 768, 1260, 1300, "lin"), (t1, 768, 1060, 1150, "lin")])
    fr = bg("P_night_town", cam)
    overlay(fr, (6, 10, 40), 0.1)
    u = 0.16 + 0.84 * t / t1
    pos = lambda uu: (lerp(120, 1140, uu ** 1.25 if uu > 0 else uu), lerp(80, 1650, uu ** 1.25 if uu > 0 else uu))   # noqa: E731
    comet_trail(fr, cam, pos, u, n=40, dstep=0.011, base_r=60)
    p = pos(u)
    rock_glow(fr, cam, p[0], p[1], 300, 1.0)
    lay, d = layer()
    for i in range(10):                                                          # sparks shed behind it
        q = pos(u - 0.01 * i)
        c = cam.T((q[0] + (h01(i, 5) - 0.5) * 120, q[1] + (h01(i, 6) - 0.5) * 120 - 30))
        r = (4 + 5 * h01(i, 7)) * cam.k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 220, 130, 230))
    rp.meteorite(d, cam.T, cam.k, p[0], p[1], r=100 + 20 * u, ang=t * 400, heat=1.0)
    flatten(fr, lay, tint=(1, 1, 1), shadow=0.0)
    ft = seg(t, t1 - 0.22, t1 + 0.0, "in")
    if ft > 0:                                                                   # the flash where it lands
        fr.alpha_composite(rp.glow(fr.size, cam.S((1190, 1700)), 900 * ft, (255, 240, 200), 0.9))
        overlay(fr, (255, 240, 210), 0.55 * ft)
    vignette(fr, 0.4, (6, 8, 26))
    return fr, dict(sfx=[(0.05, "whoosh"), (1.5, "whoosh"), (t1 - 0.05, "boom")])


def shot_roof(t):
    """From inside, looking up at the roof: the rock punches down through the moonlit hole, shingles and plaster burst."""
    t0, t1 = T["through"], T["hodges"]
    sh = shake_xy(t, 22 * math.exp(-(t - t0) * 3.2), 38) if t > t0 else (0, 0)
    cam = cam_keys(t, [(t0, 768, 1240, 1400, "lin"), (t1, 768, 1130, 1130, "io")])
    fr = bg("P_roof_up", cam, shake=sh)
    c0 = (800, 900)
    glow_a = 0.5 + 0.25 * math.sin(t * 5) * math.exp(-(t - t0) * 0.4)
    fr.alpha_composite(rp.glow(fr.size, cam.S(c0), 560 * OW / cam.vw, (150, 200, 255), glow_a))
    lay, d = layer()
    k = cam.k
    ts = t - t0
    # the rock grows as it comes at us, then passes out of the bottom of the frame
    u = seg(ts, 0.0, 0.85, "in")
    if ts < 0.9:
        r = lerp(26, 520, u)
        x, y = lerp(c0[0], 560, u ** 1.5), lerp(c0[1], 2200, u ** 1.6)
        rp.meteorite(d, cam.T, k, x, y, r=r, ang=ts * 320, heat=1.0)
    for i in range(30):                                                          # shingles and plaster flying out
        a = 2 * math.pi * h01(i, 50)
        sp_ = 480 + 900 * h01(i, 51)
        life = ts - 0.1 - 0.02 * i * 0.2
        if life < 0:
            continue
        x = c0[0] + math.cos(a) * sp_ * life * 0.9
        y = c0[1] + math.sin(a) * sp_ * life * 0.9 + 1500 * life * life
        z = 0.7 + 1.1 * h01(i, 52)
        sz = (30 + 50 * h01(i, 53)) * z * (1 + 0.8 * life)
        col = (126, 86, 54) if i % 3 else (232, 226, 210)
        pts = rp._rt([(x - sz, y - sz * 0.6), (x + sz, y - sz * 0.5), (x + sz * 0.8, y + sz * 0.6), (x - sz * 0.7, y + sz * 0.5)], x, y, 260 * life * (1 + h01(i, 54)))
        pp._poly(d, cam.T, pts, col, k, ow=5)
    flatten(fr, lay, tint=(0.8, 0.88, 1.0), shadow=0.0)
    items = []
    for i in range(16):                                                          # a growing dust cloud
        a = 2 * math.pi * h01(i, 60)
        r = 150 + 520 * h01(i, 61)
        g = seg(ts, 0.1, 1.8, "out")
        items.append((c0[0] + math.cos(a) * r * 0.9 * g, c0[1] + 200 * ts + math.sin(a) * r * 0.9 * g, 160 + 260 * g, 120 * (1 - 0.6 * g) * (ts > 0.1), (190, 190, 200)))
    puffs(fr, cam, items, blur=9)
    if ts < 0.3:
        overlay(fr, (255, 250, 240), 0.5 * (1 - ts / 0.3))
    motes(fr, cam, (cam.x0, cam.y0, cam.x0 + cam.vw, cam.y0 + cam.vh), 26, t, col=(190, 215, 255), vy=90, seed=7, alpha=170, t0=t0)
    if ts > 0.9:                                                                 # the roof keeps shedding: slow flakes and a swaying dust curtain
        lay, d = layer()
        for i in range(18):
            ph = (ts * (0.35 + 0.2 * h01(i, 70)) + h01(i, 71)) % 1
            x = c0[0] + (h01(i, 72) - 0.5) * 560 + 60 * math.sin(ts * 2 + i)
            y = c0[1] - 100 + ph * 1500
            sz = 14 + 22 * h01(i, 73) * (0.5 + ph)
            col = (126, 86, 54) if i % 3 else (232, 226, 210)
            pp._poly(d, cam.T, rp._rt([(x - sz, y - sz * 0.6), (x + sz, y - sz * 0.5), (x + sz * 0.8, y + sz * 0.6), (x - sz * 0.7, y + sz * 0.5)], x, y, 200 * ph + 40 * i),
                     col, cam.k, ow=4)
        flatten(fr, lay, tint=(0.8, 0.88, 1.0), shadow=0.0)
        puffs(fr, cam, [(c0[0] + 200 * math.sin(ts * 0.8 + i * 1.9), c0[1] + 200 + 300 * i * 0.6 + 80 * math.sin(ts + i), 300 + 40 * i, 55, (200, 205, 215)) for i in range(6)], blur=12)
    vignette(fr, 0.5, (4, 6, 20))
    return fr, dict(sfx=[(t0 + 0.05, "impact"), (t0 + 0.12, "glass"), (t0 + 0.5, "dust")])


def lamp_glow(fr, cam, t):
    c = cam.S((880, 1380))
    fr.alpha_composite(rp.glow(fr.size, c, 420 * OW / cam.vw, (255, 190, 90), 0.30 + 0.03 * math.sin(t * 7)))


def living_back(t, cam, rock=None, dmg=1.0, patch=0.0, plate_name="P_living"):
    fr = bg(plate_name, cam)
    lamp_glow(fr, cam, t)
    hole_layer(fr, cam, t, patch=patch)
    radio_layer(fr, cam, dmg, t)
    return fr


def zzz(lay, cam, head, t, n=3):
    d = ImageDraw.Draw(lay, "RGBA")
    for i in range(n):
        u = ((t * 0.5 + i / n) % 1)
        x = head[0] + 30 + 70 * u + 20 * i; y = head[1] - 70 - 260 * u
        f = font(int((46 + 40 * u) * cam.k))
        d.text(cam.T((x, y)), "z", font=f, fill=(255, 255, 255, int(235 * (1 - u))), stroke_width=max(1, int(3 * cam.k)), stroke_fill=(40, 40, 90, int(235 * (1 - u))))


def couch_flat(fr, cam, t):
    fr_c = contact
    contact(fr, cam, 640, 1705, 640, a=0.38, h=0.07)


def shot_nap(t):
    """Ann asleep on the couch under a patchwork quilt; the moonlit hole above; a slow push-in; a dust speck drifts down."""
    t0, t1 = T["hodges"], T["smashed"]
    cam = cam_keys(t, [(t0, 768, 1344, 1536, "lin"), (t1, 700, 1560, 1000, "io")])
    fr = living_back(t, cam)
    moonbeam(fr, cam, (1000, 330), (760, 1650), 230, 0.30)
    contact(fr, cam, 640, 1712, 700, a=0.45, h=0.06)
    lay, d = layer()
    k = cam.k
    ann = lying(t)
    J, _ = puppet(lay, cam, ann, 0.85, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rp.quilt(d, cam.T, k, 715, 1600, 1000, 1620, t=t)
    head = rig.world_point(live(ann), 0.85, J["C"])
    zzz(lay, cam, head, t)
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.55))
    motes(fr, cam, (900, 300, 1300, 1500), 6, t, col=(210, 220, 240), vy=70, seed=21, alpha=200, t0=t0)
    lay, d = layer()
    for i in range(5):                                                           # crumbs shake loose from the broken plaster
        ph = ((t - t0) * 0.9 + i * 0.37) % 1.9
        if ph < 1.2:
            x = HOLE[0] - 120 + 110 * i + 6 * math.sin(ph * 9); y = HOLE[1] + 70 + ph * ph * 700
            pp._poly(d, cam.T, rp._rt([(x - 9, y - 6), (x + 9, y - 5), (x + 7, y + 6), (x - 8, y + 5)], x, y, ph * 300), (232, 226, 210), cam.k, ow=3)
    flatten(fr, lay, tint=WARM, shadow=0.0)
    vignette(fr, 0.35)
    if t > t0 + 0.2:
        tag(fr, "SYLACAUGA, ALABAMA · 30 NOV 1954", y=150)
    return fr, {}


SEG4 = None


def rock4_segs():
    t0, tr, tb, th = T["smashed"], T["radio"], T["bounced"], T["hip"]
    return [(t0, (1245, 120), tr, (1390, 1500), "in"), (tr, (1390, 1500), tb, (1040, 1000), "out"), (tb, (1040, 1000), th, (730, 1610), "in"),
            (th, (730, 1610), th + 0.35, (760, 1850), "out"), (th + 0.35, (760, 1850), th + 0.7, (850, 1992), "in"),
            (th + 0.7, (850, 1992), th + 0.95, (866, 1992), "out"), (th + 0.95, (866, 1992), 999, (866, 1992), "lin")]


def shot_hit(t):
    """Slow-motion side angle: the rock cracks the radio (tubes pop), ricochets, hits her hip; the dotted path stays drawn."""
    t0, tr, tb, th = T["smashed"], T["radio"], T["bounced"], T["hip"]
    segs = rock4_segs()
    cam = cam_keys(t, [(t0, 1000, 1000, 1450, "lin"), (tr - 0.35, 1030, 1250, 1300, "io"), (tr + 0.5, 1020, 1330, 1250, "io"),
                       (th - 0.2, 900, 1450, 1100, "io"), (th + 0.6, 800, 1560, 960, "io"), (T["woke"], 780, 1600, 1000, "io")])
    sh = shake_xy(t, 14 * math.exp(-(t - tr) * 6), 42) if tr <= t < tr + 0.7 else ((0, 0) if not (th <= t < th + 0.5) else shake_xy(t, 12 * math.exp(-(t - th) * 6), 40))
    cam = Cam(cam.cx + sh[0], cam.cy + sh[1], cam.vw)
    hit_u = seg(t, tr, tr + 0.8, "out")
    fr = living_back(t, cam, dmg=hit_u)
    contact(fr, cam, 640, 1712, 700, a=0.45, h=0.06)
    lay, d = layer()
    k = cam.k
    jolt = seg(t, th, th + 0.12, "out") * (1 - seg(t, th + 0.12, th + 0.7))
    flinch = t >= th
    ann = lying(t, y=COUCH_Y - 34 * jolt, lean=14 * jolt, face="shock" if flinch else "neutral", mouth="O" if flinch else None,
                blink=0.0 if flinch else 1.0, hf=(40 + 30 * jolt, 50 - 90 * jolt), hb=(-30, 64 - 70 * jolt), look=(0.6, -0.4), rot=-90 + 10 * jolt)
    puppet(lay, cam, ann, 0.85, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rp.quilt(d, cam.T, k, 715, 1600 - 24 * jolt, 1000, 1620 - 24 * jolt, t=t, wave=6 + 30 * jolt)
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.5))
    # the dotted impact path (drawn into the scene, never a slide)
    lay, d = layer()
    tt = t0
    pts = []
    while tt < min(t, th + 0.05):
        pts.append((tt, path_pos(tt, segs))); tt += 0.07
    for i, (tp, p) in enumerate(pts):
        age = t - tp
        c = cam.T(p); r = 9 * k * (0.6 + 0.4 * max(0, 1 - age / 4))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 236, 140, int(235 * max(0.25, 1 - age / 5))), outline=(40, 20, 10, 255), width=max(1, int(2 * k)))
    p = path_pos(t, segs)
    pf = lambda uu: path_pos(t - (1 - uu) * 0.0, segs)    # noqa: E731
    if t > t0:
        rp.meteorite(d, cam.T, k, p[0], p[1], r=62, ang=(t - t0) * 260, heat=1.0 - 0.4 * seg(t, th, th + 1.5))
    if th <= t < th + 0.5:                                                       # the impact burst on her hip
        u = seg(t, th, th + 0.5, "out")
        starburst(d, cam.T, k, 730, 1600, 40 + 150 * u, rays=9, col=(255, 240, 160, int(255 * (1 - u))), rot=u)
    flatten(fr, lay, tint=(1, 1, 1), shadow=0.12)
    if t0 < t < tr:
        rock_glow(fr, cam, p[0], p[1], 260, 0.8)
    if t > th + 0.9:
        puffs(fr, cam, [(ROCK_REST[0] + 8 * math.sin(i + t * 2), ROCK_REST[1] - 70 - 130 * ((t * 0.7 + i / 4) % 1), 40 + 40 * ((t * 0.7 + i / 4) % 1), 120 * (1 - ((t * 0.7 + i / 4) % 1)), (150, 150, 155)) for i in range(4)], blur=6)
    if tr <= t < tr + 0.25:
        overlay(fr, (255, 245, 220), 0.35 * (1 - (t - tr) / 0.25))
    vignette(fr, 0.4)
    return fr, dict(sfx=[(t0 + 0.1, "whoosh"), (tr, "glass"), (tr + 0.02, "impact"), (th, "thud")])


def shot_dazed(t):
    """Close-up: she sits up in drifting plaster dust, hair full of it, blinks at the hole; the rock smokes on the rug."""
    t0, t1 = T["woke"], T["became"]
    cam = cam_keys(t, [(t0, 700, 1560, 900, "lin"), (t0 + 1.0, 690, 1500, 800, "io"), (t1, 700, 1470, 740, "io")])
    fr = living_back(t, cam)
    sit = seg(t, t0, t0 + 0.8, "back")
    contact(fr, cam, 700, 1715, 700, a=0.4, h=0.06)
    puffs(fr, cam, [(ROCK_REST[0] + 12 * math.sin(i * 2 + t * 2), ROCK_REST[1] - 60 - 230 * ((t * 0.5 + i / 5) % 1), 46 + 70 * ((t * 0.5 + i / 5) % 1),
                     150 * (1 - ((t * 0.5 + i / 5) % 1)), (160, 160, 165)) for i in range(5)], blur=7)
    rock_glow(fr, cam, ROCK_REST[0], ROCK_REST[1], 200, 0.45)
    lay, d = layer()
    k = cam.k
    rp.meteorite(d, cam.T, k, ROCK_REST[0], ROCK_REST[1], r=62, ang=20, heat=0.45)
    up = t > t0 + 1.0
    look_up = seg(t, t0 + 1.1, t0 + 1.5)
    face = "surprised" if t < T["bruised"] else "thinking"
    ann = seated(t, y=COUCH_Y, lean=lerp(-70, -4, sit), rot=lerp(-70, 0, sit), style=dust_style(1 - seg(t, T["bruised"] + 0.55, T["bruised"] + 0.85)), face=face, look=(lerp(0.3, 0.0, look_up), lerp(0.0, -1.0, look_up)),
                 blink=blink(t, 0.2, 1.1), hf=(lerp(30, 40, sit), lerp(30, 6, sit)), hb=(-24, 40), ff=(140, 128), fb=(100, 140))
    if t > T["bruised"]:
        ann["hf"] = (26, 6)
    br = seg(t, T["bruised"] + 0.5, T["bruised"] + 0.8, "back") * (1 - seg(t, T["became"] - 0.5, T["became"] - 0.1))
    if br > 0:                                                                   # brushing the plaster dust off her hair
        ann["hf"] = (lerp(26, 50 + 34 * math.sin(t * 14), br), lerp(6, -330, br))
        ann["face"] = "annoyed"
        puffs(fr, cam, [(600 + 120 * ((i * 0.37 + t * 0.8) % 1), 1200 + 260 * ((i * 0.37 + t * 0.8) % 1) ** 2, 22 + 18 * i % 3, 190 * br * (1 - ((i * 0.37 + t * 0.8) % 1)), (236, 232, 222)) for i in range(7)], blur=2)
    puppet(lay, cam, ann, 1.1, t)
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.5))
    motes(fr, cam, (cam.x0, cam.y0 - 100, cam.x0 + cam.vw, cam.y0 + cam.vh), 40, t, col=(236, 232, 222), r=(3, 10), vy=60, seed=33, alpha=150, t0=t0)
    puffs(fr, cam, [(640 + 120 * math.sin(i * 2.3 + t), 1250 - 20 * i + 30 * math.sin(t * 2 + i), 60 + 20 * (i % 3), 95 * (1 - 0.1 * i), (232, 228, 218)) for i in range(5)], blur=5)
    vignette(fr, 0.4)
    return fr, dict(sfx=[(t0 + 0.3, "dust")])


PH_FLOOR = 1850


def shot_bruise(t):
    """The famous bruise: she lifts her blouse, the purple mark shows, a flashbulb pops from the photographer in the
    hallway, and a framed press photo spins onto the wall."""
    t0, t1 = T["became"], T["police"]
    cam = cam_keys(t, [(t0, 860, 1560, 1500, "lin"), (T["injured"] - 0.5, 900, 1600, 1250, "io"), (t1, 880, 1620, 1150, "io")])
    fr = bg("P_living_b", cam)
    contact(fr, cam, 840, 1960, 760, a=0.35, h=0.06)
    lay, d = layer()
    k = cam.k
    lift = seg(t, t0 + 1.0, t0 + 1.5, "back")
    fl_t = T["injured"] + 0.1
    flash = max(0.0, 1 - (t - fl_t) / 0.35) if t >= fl_t else 0.0
    ann = seated(t, x=830, y=COUCH_Y, facing=1, style=ANN, face="surprised" if lift < 0.5 else ("annoyed" if t < fl_t else "shock"),
                 look=(1, 0.0), hf=(lerp(40, 20, lift), lerp(30, -26, lift)), blink=blink(t, 0.2, 1.8))
    if t > fl_t:
        ann["face"] = "thinking"; ann["look"] = (0.8, -0.2)
    J, _ = puppet(lay, cam, ann, 1.05, t)
    d = ImageDraw.Draw(lay, "RGBA")
    # the bruise, feathered into the clothing (its own soft layer)
    if lift > 0:
        bx, by = rig.world_point(live(ann), 1.05, (34, 18))
        bl = Image.new("RGBA", lay.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(bl)
        c = cam.T((bx + 6, by)); r = 66 * k * lift
        bd.ellipse((c[0] - r * 1.1, c[1] - r * 0.8, c[0] + r * 1.1, c[1] + r * 0.8), fill=(190, 150, 70, 230))
        bd.ellipse((c[0] - r * 0.9, c[1] - r * 0.62, c[0] + r * 0.9, c[1] + r * 0.62), fill=(120, 50, 130, 245))
        bd.ellipse((c[0] - r * 0.35, c[1] - r * 0.4, c[0] + r * 0.2, c[1] + r * 0.05), fill=(200, 110, 190, 220))
        lay.alpha_composite(bl.filter(ImageFilter.GaussianBlur(5 * k)))
    # the photographer in the hallway, camera up
    pg = base(x=1200, y=hip_y(PH_FLOOR, 0.9, 0), facing=-1, style=PHOTO, face="happy" if t < fl_t else "surprised", look=(-1, 0.0),
              hf=(130, -330), hb=(100, -290), lean=-4 + (6 if flash > 0 else 0), blink=blink(t, 0.7))
    puppet(lay, cam, pg, 0.9, t)
    hp = rig.world_point(live(pg), 0.9, (115, -310))
    d = ImageDraw.Draw(lay, "RGBA")
    rp.press_camera(d, cam.T, k, hp[0] - 20, hp[1], s=0.7, facing=-1, flash=flash)
    flatten(fr, lay, tint=WARM, rim=(-1, -0.3, (255, 220, 160), 0.4))
    if flash > 0:                                                                # the flashbulb
        fr.alpha_composite(rp.glow(fr.size, cam.S((hp[0] - 110, hp[1] - 40)), 900 * OW / cam.vw, (255, 255, 240), 0.95 * flash))
        overlay(fr, (255, 255, 245), 0.55 * flash)
    # the framed photo spins onto the wall (feathered edge, its own layer)
    fu = seg(t, T["meteorite"], T["meteorite"] + 0.5, "back")
    if fu > 0:
        pw = 330
        im = Image.new("RGBA", (pw + 40, int(pw * 0.8) + 40), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
        dd.rectangle((10, 10, pw + 30, int(pw * 0.8) + 30), fill=(60, 40, 28, 255))
        dd.rectangle((30, 30, pw + 10, int(pw * 0.8) + 10), fill=(232, 220, 196, 255))
        dd.ellipse((pw * 0.42, pw * 0.2, pw * 0.74, pw * 0.5), fill=(120, 50, 130, 255))
        dd.ellipse((pw * 0.2, pw * 0.1, pw * 0.5, pw * 0.4), fill=(226, 110, 130, 255))
        dd.rectangle((pw * 0.15, pw * 0.52, pw * 0.8, pw * 0.58), fill=(150, 140, 120, 255))
        sc = fu * OW / cam.vw * 1.2
        im = im.rotate(lerp(540, -6, fu), expand=True, resample=Image.BICUBIC)
        im = im.resize((max(2, int(im.width * sc)), max(2, int(im.height * sc))), Image.LANCZOS)
        cc = cam.S((600, 900))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * 0.4)).filter(ImageFilter.GaussianBlur(5)))
        fr.alpha_composite(sh, (int(cc[0] - im.width / 2 + 8), int(cc[1] - im.height / 2 + 10)))
        fr.alpha_composite(im, (int(cc[0] - im.width / 2), int(cc[1] - im.height / 2)))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(fl_t, "flare"), (T["meteorite"] + 0.05, "whoosh")])


def shot_police(t):
    """The front door bursts open: the police chief strides in, townsfolk crowding the doorway behind him; Ann sits stunned."""
    t0, t1 = T["police"], T["airforce"]
    cam = cam_keys(t, [(t0, 560, 1700, 1250, "lin"), (t1, 700, 1760, 1000, "io")])
    fr = bg("P_living_b", cam)
    lay, d = layer()
    k = cam.k
    op = seg(t, t0 + 0.1, t0 + 0.3, "snap")
    # the doorway: night outside, warm light spilling out; the door leaf swings back against the wall
    dl = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0)); dd = ImageDraw.Draw(dl)
    x0, x1, y0, y1 = 158, 420, 800, 1800
    if op > 0:
        a, b = cam.T((x0, y0)), cam.T((x1, y1))
        dd.rectangle((a[0], a[1], b[0], b[1]), fill=(18, 26, 56, 255))
        for i in range(8):
            q = cam.T((x0 + 220 * h01(i, 3), y0 + 640 * h01(i, 4)))
            dd.ellipse((q[0] - 4 * k, q[1] - 4 * k, q[0] + 4 * k, q[1] + 4 * k), fill=(255, 255, 230, 220))
        lay.alpha_composite(dl.filter(ImageFilter.GaussianBlur(1.2)))
    d = ImageDraw.Draw(lay, "RGBA")
    if op > 0:                                                                   # bystanders peering round the frame
        for i, (bx, ss) in enumerate(((236, 0.66), (352, 0.7), (300, 0.62))):
            peek = seg(t, t0 + 0.35 + 0.12 * i, t0 + 0.7 + 0.12 * i, "back")
            bp = base(x=bx, y=hip_y(1800, ss, 0), facing=1, style=townsfolk(i + 2), face="surprised", look=(0.8, -0.2), lean=4 * peek,
                      hf=(60, -50) if i == 1 else (46, 30), blink=blink(t, 0.3 * i))
            bp["x"] = bx - 80 * (1 - peek)
            puppet(lay, cam, bp, ss, t)
    # the door leaf
    wd = (x1 - x0) * (1 - 0.82 * op)
    if op > 0:
        pp._poly(d, cam.T, [(x0, y0 - 14 * op), (x0 + wd, y0 + 30 * op), (x0 + wd, y1 - 30 * op), (x0, y1 + 14 * op)], (158, 72, 56), k, ow=6)
    ch_walk = max(0.0, t - (t0 + 0.3))
    s = 0.98
    cx = lerp(300, 700, seg(t, t0 + 0.3, t1 - 0.2, "lin"))
    cp, spd = walker(ch_walk, cx, 1850 + 160 * seg(t, t0 + 0.3, t1, "lin"), s, facing=1, stride=110, period=0.62, style=CHIEF, face="determined", sx=1.12,
                     look=(1, 0.0), blink=blink(t, 0.5))
    if op > 0.5:
        puppet(lay, cam, cp, s, t)
    ann = seated(t, x=900, y=COUCH_Y, style=ANN, face="shock", look=(-1, 0.0), hf=(26, 6), blink=blink(t, 0.2, 1.4))
    contact(fr, cam, 900, 1960, 520, a=0.3, h=0.06)
    puppet(lay, cam, ann, 0.85, t)
    flatten(fr, lay, tint=WARM, rim=(0.8, -0.3, (255, 210, 150), 0.4))
    if op > 0 and t < t0 + 0.6:
        overlay(fr, (255, 245, 220), 0.25 * (1 - (t - t0) / 0.6))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(t0 + 0.12, "slam")])


def shot_airforce(t):
    """Tracking across the lawn: two Air Force officers carry the rock out in a crate to a jeep, neighbours watching from the porch."""
    t0, t1 = T["airforce"], T["landlady"]
    cam = cam_keys(t, [(t0, 560, 1900, 1000, "lin"), (t1, 1000, 1900, 1000, "lin")])
    fr = bg("P_yard", cam)
    G, s = 2260, 0.95
    lay, d = layer()
    k = cam.k
    for i, (px, hat) in enumerate(((600, 0), (800, 1), (1010, 2))):                 # neighbours on the porch: gossip, point, gasp
        np_ = base(x=px, y=hip_y(1590, 0.42, 0), facing=1, style=townsfolk(i + 4), face="surprised" if i != 1 else "happy", look=(1, 0.1),
                   hf=(100, -120 + 40 * math.sin(t * 5 + i)) if i == 1 else (30, -40), blink=blink(t, 0.3 * i), lean=3 * math.sin(t * 2 + i))
        puppet(lay, cam, np_, 0.42, t)
    flatten(fr, lay, tint=DAY, shadow=0.12)
    lay, d = layer()
    jx = 1370
    rp.jeep(d, cam.T, k, jx, G + 60, s=1.0, facing=1)
    flatten(fr, lay, tint=DAY, shadow=0.0)
    contact(fr, cam, jx, G + 60, 520, a=0.4, h=0.07)
    lay, d = layer()
    ts = t - t0
    ax = 140 + 166 * ts                                                          # speed = the walk cycle's stance speed (feet planted)
    ff, fb, bob, sw, spd = walk(ts, 70, 0.8, 30)
    assert abs(spd * s - 166) < 12
    ay = hip_y(G, s, bob)
    A = base(x=ax, y=ay, facing=1, ff=ff, fb=fb, lean=-4, style=AIRMAN, face="determined", look=(1, 0.0), blink=blink(t, 0.4))
    B = base(x=ax + 330, y=hip_y(G, s, bob * 0.9 - 0.0), facing=1, ff=fb, fb=ff, lean=-6, style=AIRMAN2, face="determined", look=(-0.4, 0.5), blink=blink(t, 0.9))
    cx, cy = ax + 165, ay + 70 * s
    A["hf"] = to_local(A, s, (cx - 100, cy)); A["hb"] = to_local(A, s, (cx - 70, cy + 10))
    B["hf"] = to_local(B, s, (cx + 100, cy)); B["hb"] = to_local(B, s, (cx + 70, cy + 10))
    puppet(lay, cam, A, s, t)
    puppet(lay, cam, B, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rp.crate(d, cam.T, k, cx, cy, w=250, h=150)
    rp.meteorite(d, cam.T, k, cx, cy - 66, r=58, ang=30, heat=0.55)
    puppet_hands = ((A, "hf"), (B, "hf"))
    flatten(fr, lay, tint=DAY, rim=(-1, -0.6, (255, 240, 200), 0.35))
    for x_ in (ax, ax + 330):
        contact(fr, cam, x_ + 20, G + 6, 300, a=0.35, h=0.1)
    rock_glow(fr, cam, cx, cy - 66, 150, 0.35)
    vignette(fr, 0.2, (10, 20, 10))
    return fr, dict(sfx=[(t0 + 2.4, "thud")])


def shot_birdie(t):
    """Landlady Birdie storms in with a rolled paper, jabs at the hole, then at the floor, then slaps up her sign; Ann shrugs."""
    t0, t1 = T["landlady"], T["survived"]
    cam = cam_keys(t, [(t0, 768, 1344, 1536, "lin"), (T["sued"] + 0.3, 768, 1344, 1536, "lin"), (T["saying"] + 0.6, 700, 1640, 1050, "io"), (t1, 640, 1700, 960, "io")])
    fr = living_back(t, cam, patch=0.0)
    s = 1.05
    G = 2060
    ts = t - t0
    ex = seg(t, t0, t0 + 1.9, "lin")
    arrive = t0 + 1.9
    lay, d = layer()
    k = cam.k
    ann_shrug = seg(t, T["prop"] + 0.7, T["prop"] + 1.1, "back")
    ann = seated(t, x=520, y=COUCH_Y, facing=1, style=ANN, face="surprised" if t < T["prop"] + 0.7 else "thinking", look=(1, -0.1),
                 hf=(lerp(80, 110, ann_shrug), lerp(70, -20, ann_shrug)), hb=(lerp(-10, 40, ann_shrug), lerp(80, -10, ann_shrug)), lean=-3,
                 blink=blink(t, 0.4), head=-8 * ann_shrug)
    contact(fr, cam, 530, 1712, 480, a=0.4, h=0.06)
    if t < arrive:
        bp, spd = walker(ts, lerp(1900, 1020, ex), G, s, facing=-1, stride=120, period=0.55, lift=40, style=BIRDIE, face="angry", look=(-1, 0.0), blink=0, sx=1.05)
        bp["hf"] = (80 + 40 * math.sin(ts * 11), -60)
    else:
        jab_up = seg(t, T["sued"] - 0.1, T["sued"] + 0.25, "snap") * (1 - seg(t, T["sued"] + 0.9, T["sued"] + 1.3))
        jab_dn = seg(t, T["belonged"] - 0.1, T["belonged"] + 0.2, "snap") * (1 - seg(t, T["belonged"] + 0.7, T["belonged"] + 1.0))
        sign_u = seg(t, T["prop"] - 0.3, T["prop"] + 0.2, "back")
        hf = (lerp(60, 150, jab_up), lerp(-40, -520, jab_up))
        hf = (lerp(hf[0], 170, jab_dn), lerp(hf[1], 260, jab_dn))
        hb = (-60, 10)
        if sign_u > 0:
            hf = (lerp(hf[0], 150, sign_u), lerp(hf[1], -470, sign_u)); hb = (lerp(-60, 70, sign_u), lerp(10, -420, sign_u))
        bp = stand(1020 + 14 * math.sin(t * 13) * (jab_up + jab_dn), G, s, facing=-1, style=BIRDIE, face="angry", look=(-1, 0.1), sx=1.05, hf=hf, hb=hb,
                   ff=(26, 212), fb=(-26, 212), lean=lerp(0, 10, jab_dn) + 6 * jab_up, blink=0)
    contact(fr, cam, bp["x"], G + 8, 300, a=0.45, h=0.1)
    puppet(lay, cam, ann, 1.1, t)
    J, _ = puppet(lay, cam, bp, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    hand = rig.world_point(live(bp), s, bp["hf"])
    sign_u = seg(t, T["prop"] - 0.3, T["prop"] + 0.2, "back")
    if t < T["prop"] - 0.3 or True:
        rp.paper(d, cam.T, k, hand[0], hand[1], w=190, ang=-30 + 20 * math.sin(t * 9), rolled=True)
    if sign_u > 0:
        sx_, sy_ = rig.world_point(live(bp), s, (bp["hf"][0] * 0.5 + bp["hb"][0] * 0.5, bp["hf"][1] * 0.5 + bp["hb"][1] * 0.5))
        sw_, sh_ = 380 * sign_u, 250 * sign_u
        d.line([cam.T((sx_, sy_ + sh_ * 0.5)), cam.T((sx_, sy_ + sh_ * 0.5 + 150))], fill=INK, width=max(1, int(14 * k)))
        a_, b_ = cam.T((sx_ - sw_ / 2, sy_ - sh_ / 2)), cam.T((sx_ + sw_ / 2, sy_ + sh_ / 2))
        panel_text(lay, (a_[0], a_[1], b_[0], b_[1]), [("MY", int(70 * k * sign_u), (170, 30, 30)), ("PROPERTY", int(70 * k * sign_u), (170, 30, 30))],
                   bg=(250, 244, 220), border=INK, bw=int(8 * k))
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.45))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(T["sued"] + 0.05, "whoosh"), (T["belonged"] + 0.05, "thud"), (T["prop"] + 0.05, "knock")])


def tug(t, who, rockpos, jit):
    """The shared tug-of-war pose: two teams leaning back on a glowing rock."""
    pass


def shot_tug(t):
    """Everyone pulls on the glowing rock: Ann, a scientist with a magnifier, the landlady and the chief. Wide, then close."""
    t0, t1 = T["survived"], T["before"]
    wide = t < T["now"]
    cam = cam_keys(t, [(t0, 760, 2060, 1500, "lin"), (T["now"], 760, 2020, 1300, "io"), (T["now"] + 0.5, 740, 1840, 860, "io"), (t1, 740, 1840, 760, "io")])
    fr = bg("P_living_b", cam)
    G, s = 2150, 0.95
    jit = 22 * math.sin(t * 9) + 8 * math.sin(t * 17)
    rockp = (730 + jit, 1900 + 6 * math.sin(t * 13))
    lay, d = layer()
    k = cam.k
    strain = 1 + 0.4 * math.sin(t * 9)
    face_a = "shock" if t < T["now"] - 0.9 else "thinking"
    # left team: Ann (front), scientist hanging on to her waist
    ann = stand(480 + 0.4 * jit, G, s, facing=1, style=ANN, face=face_a, look=(1, -0.1), lean=-22, ff=(70, 212), fb=(-70, 212), blink=blink(t, 0.4, 3))
    ann["hf"] = to_local(ann, s, (rockp[0] - 40, rockp[1] + 10)); ann["hb"] = to_local(ann, s, (rockp[0] - 40, rockp[1] + 40))
    sci = stand(300 + 0.4 * jit, G, 0.9, facing=1, style=SCI, face="worried", look=(1, 0.0), lean=-26, ff=(70, 212), fb=(-70, 212), blink=0)
    sci["hf"] = to_local(sci, 0.9, (ann["x"] - 20, ann["y"] - 20)); sci["hb"] = (-30, -190)
    # right team: Birdie (front), the chief behind her
    bir = stand(980 + 0.4 * jit, G, s, facing=-1, style=BIRDIE, face="angry", look=(-1, 0.0), lean=-22, ff=(70, 212), fb=(-70, 212), sx=1.05, blink=0)
    bir["hf"] = to_local(bir, s, (rockp[0] + 40, rockp[1] + 10)); bir["hb"] = to_local(bir, s, (rockp[0] + 40, rockp[1] + 40))
    chf = stand(1170 + 0.4 * jit, G, 0.98, facing=-1, style=CHIEF, face="determined", look=(-1, 0.0), lean=-26, ff=(70, 212), fb=(-70, 212), sx=1.12, blink=0)
    chf["hf"] = to_local(chf, 0.98, (bir["x"] + 20, bir["y"] - 20)); chf["hb"] = (-30, -190)
    for q, sc in ((sci, 0.9), (ann, s), (chf, 0.98), (bir, s)):
        contact(fr, cam, q["x"], G + 6, 300, a=0.4, h=0.1)
    for q, sc in ((sci, 0.9), (chf, 0.98), (ann, s), (bir, s)):
        puppet(lay, cam, q, sc, t)
    d = ImageDraw.Draw(lay, "RGBA")
    mp = rig.world_point(live(sci), 0.9, (150, -250))
    rp.magnifier(d, cam.T, k, mp[0] + 30, mp[1] - 30, ang=-20, s=1.0)
    rp.meteorite(d, cam.T, k, rockp[0], rockp[1], r=66, ang=jit * 2, heat=1.0)
    for i in range(6):                                                           # sparks and sweat flying off the strain
        a = 2 * math.pi * h01(i, 80) + t * 6; r = 70 + 50 * ((t * 2 + i / 6) % 1)
        c = cam.T((rockp[0] + math.cos(a) * r, rockp[1] + math.sin(a) * r))
        rr = 6 * k
        d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(255, 210, 110, 220))
    flatten(fr, lay, tint=WARM, rim=(0.5, -0.5, (255, 200, 130), 0.45))
    rock_glow(fr, cam, rockp[0], rockp[1], 260, 0.7)
    vignette(fr, 0.35)
    return fr, dict(sfx=[(T["now"], "sting")])


def shot_settle(t):
    """Courthouse: newspaper headlines spin in, the pulling slows on the plaza, and they shake hands."""
    t0, t1 = T["before"], T["gave"]
    cam = cam_keys(t, [(t0, 768, 1700, 1500, "lin"), (t1, 768, 1900, 1150, "io")])
    fr = bg("P_courthouse", cam)
    G, s = 2330, 1.0
    rockp = (780, 2050 + 200 * seg(t, T["settled"] + 0.1, T["settled"] + 0.5, "in"))
    pull = 1 - seg(t, T["settled"] - 0.5, T["settled"], "io")
    jit = 20 * math.sin(t * 9) * pull
    shake = seg(t, T["settled"] + 0.45, T["settled"] + 0.55)
    lay, d = layer()
    k = cam.k
    ann = stand(560 + jit * 0.4, G, s, facing=1, style=ANN, face="annoyed" if pull > 0.1 else "joy" if False else "neutral", look=(1, 0), lean=-18 * pull + 4,
                ff=(26 + 44 * pull, 212), fb=(-26 - 44 * pull, 212), blink=blink(t, 0.4))
    bir = stand(1000 + jit * 0.4, G, s, facing=-1, style=BIRDIE, face="angry" if pull > 0.1 else "smug", look=(-1, 0), lean=-18 * pull + 4, sx=1.05,
                ff=(26 + 44 * pull, 212), fb=(-26 - 44 * pull, 212), blink=blink(t, 0.9))
    if pull > 0.05 and t < T["settled"] + 0.1:
        ann["hf"] = to_local(ann, s, (rockp[0] - 40 + jit, rockp[1] + 10)); ann["hb"] = to_local(ann, s, (rockp[0] - 40 + jit, rockp[1] + 40))
        bir["hf"] = to_local(bir, s, (rockp[0] + 40 + jit, rockp[1] + 10)); bir["hb"] = to_local(bir, s, (rockp[0] + 40 + jit, rockp[1] + 40))
    else:
        ann["hf"] = to_local(ann, s, (lerp(640, 790, shake * 0 + 1), 2060))
        bir["hf"] = to_local(bir, s, (790, 2060))
        ann["hb"] = (-40, 30); bir["hb"] = (-40, 30)
    contact(fr, cam, 560, G + 6, 300, a=0.4, h=0.1); contact(fr, cam, 1000, G + 6, 300, a=0.4, h=0.1)
    puppet(lay, cam, ann, s, t)
    puppet(lay, cam, bir, s, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rp.meteorite(d, cam.T, k, rockp[0] + jit, rockp[1], r=66, ang=jit * 2, heat=lerp(1.0, 0.2, seg(t, T["settled"], T["settled"] + 0.5)))
    if t > T["settled"] + 0.5:                                                   # the handshake lands: a little burst
        u = seg(t, T["settled"] + 0.5, T["settled"] + 0.9, "out")
        starburst(d, cam.T, k, 790, 2030, 30 + 70 * u, rays=8, col=(255, 240, 160, int(255 * (1 - u))))
    flatten(fr, lay, tint=DAY, rim=(-1, -0.7, (255, 245, 210), 0.35))
    # the headlines spin onto the building (their own feathered, shadowed pages)
    for i, (txt, px, py, ang, tt) in enumerate((("ROCK FROM SKY!", 300, 900, -10, 0.0), ("LANDLADY SUES", 1230, 1000, 8, 0.25), ("TRIAL NEXT?", 760, 560, -4, 0.5))):
        u = seg(t, t0 + tt, t0 + tt + 0.45, "back")
        if u <= 0:
            continue
        pg = rp.page(txt, ang=lerp(400, ang, u))
        sc = u * OW / cam.vw * 1.05
        pg = pg.resize((max(2, int(pg.width * sc)), max(2, int(pg.height * sc))), Image.LANCZOS)
        cc = cam.S((px, py))
        sh = Image.new("RGBA", pg.size, (0, 0, 0, 0)); sh.putalpha(pg.split()[3].point(lambda v: int(v * 0.35)).filter(ImageFilter.GaussianBlur(6)))
        fr.alpha_composite(sh, (int(cc[0] - pg.width / 2 + 8), int(cc[1] - pg.height / 2 + 12)))
        fr.alpha_composite(pg, (int(cc[0] - pg.width / 2), int(cc[1] - pg.height / 2)))
    vignette(fr, 0.2, (10, 20, 30))
    return fr, dict(sfx=[(t0 + 0.05, "whoosh"), (t0 + 0.3, "whoosh"), (T["settled"] + 0.5, "clink")])


def shot_money(t):
    """Insert: Ann's side hands the bills over; the landlady lets go of the rock; a $500 coin bursts above her hand; the
    scientist deflates."""
    t0, t1 = T["gave"], T["keep"]
    cam = cam_keys(t, [(t0, 780, 2000, 1000, "lin"), (T["five"] - 0.3, 790, 1960, 800, "io"), (T["dollars"] + 0.3, 780, 1900, 960, "io"), (t1, 780, 1900, 1050, "io")])
    fr = bg("P_courtroom", cam)
    G, s = 2180, 1.0
    give = seg(t, T["five"], T["five"] + 0.5, "back")
    let_go = seg(t, T["five"] + 0.45, T["five"] + 0.8)
    rockp = (lerp(740, 620, let_go), lerp(1960, 1990, let_go))
    lay, d = layer()
    k = cam.k
    ann = stand(520, G, s, facing=1, style=ANN, face="annoyed" if let_go < 0.5 else "happy", look=(1, 0.0), lean=-10 * (1 - let_go) + 3, blink=blink(t, 0.4))
    ann["hb"] = to_local(ann, s, (rockp[0] - 50, rockp[1] + 40)); ann["hf"] = to_local(ann, s, (lerp(560, 840, give), lerp(2020, 1960, give)))
    bir = stand(1010, G, s, facing=-1, style=BIRDIE, face="angry" if let_go < 0.4 else "joy", look=(-1, 0), lean=-10 * (1 - let_go) + 3, sx=1.05, blink=blink(t, 0.9))
    bir["hf"] = to_local(bir, s, (rockp[0] + 60 + 120 * let_go, rockp[1] - 20 + 40 * let_go + (0 if let_go < 0.5 else -80 * (let_go - 0.5))))
    bir["hb"] = to_local(bir, s, (840, 1960)) if give > 0.5 else (-40, 30)
    if give > 0.5 and let_go < 0.5:
        bir["hb"] = to_local(bir, s, (rockp[0] + 30, rockp[1] + 20))
    elif give > 0.5:
        bir["hb"] = to_local(bir, s, (840, 1960))
    defl = seg(t, T["five"] + 0.6, T["five"] + 1.4, "out")
    sci = stand(260, G, 0.9, facing=1, style=SCI, face="worried" if defl < 0.4 else "sad", look=(1, 0.2), lean=lerp(-10, 14, defl), sy=lerp(1.0, 0.86, defl),
                hf=(lerp(70, 20, defl), lerp(-90, 90, defl)), hb=(-30, 40), blink=blink(t, 0.6))
    chf = stand(1250, G, 0.98, facing=-1, style=CHIEF, face="neutral", look=(-1, 0), sx=1.12, lean=2, hf=(46, 30 - 90 * seg(t, T["dollars"], T["dollars"] + 0.3)), blink=blink(t, 0.2))
    for q, sc in ((sci, 0.9), (ann, s), (bir, s), (chf, 0.98)):
        contact(fr, cam, q["x"], G + 6, 300, a=0.4, h=0.1)
    for q, sc in ((sci, 0.9), (chf, 0.98), (ann, s), (bir, s)):
        puppet(lay, cam, q, sc, t)
    d = ImageDraw.Draw(lay, "RGBA")
    mp = rig.world_point(live(sci), 0.9, sci["hf"])
    rp.magnifier(d, cam.T, k, mp[0] + 20, mp[1] + 20, ang=-20 + 50 * defl, s=0.9)
    rp.meteorite(d, cam.T, k, rockp[0], rockp[1], r=66, ang=20, heat=0.25)
    bp = rig.world_point(live(ann), s, ann["hf"])
    if let_go < 0.9:
        rp.bills(d, cam.T, k, bp[0] + 20, bp[1] - 40 - 10 * math.sin(t * 6), ang=-18, s=0.8, n=4)
    cu = seg(t, T["dollars"] - 0.05, T["dollars"] + 0.7, "out")                  # the coin bursts out of her hand
    if cu > 0:
        hp = rig.world_point(live(bir), s, bir["hb"])
        cx_, cy_ = hp[0] - 20, hp[1] - 40 - 230 * cu + 120 * cu * cu * (1 if t > T["dollars"] + 0.4 else 0)
        for i in range(8):
            a = -math.pi / 2 + (i - 3.5) * 0.4; r = 220 * cu
            c = cam.T((cx_ + math.cos(a) * r, cy_ + 60 + math.sin(a) * r * 0.8))
            rr = 7 * k * (1 - cu * 0.6)
            d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(255, 230, 110, int(255 * (1 - cu * 0.5))))
        rp.coin(d, cam.T, k, cx_, cy_, r=70, flip=cu * 2.2)
    flatten(fr, lay, tint=WARM, rim=(0, -1, (255, 235, 190), 0.4))
    vignette(fr, 0.3)
    return fr, dict(sfx=[(T["five"] + 0.4, "click"), (T["dollars"], "clink"), (T["dollars"] + 0.12, "clink")])


def shot_keep(t):
    """Warm close-up: Ann hugs the rock on the couch, smiling, golden rim light; the camera pulls back to the patched ceiling."""
    t0, t1 = T["keep"], T["hit"]
    cam = cam_keys(t, [(t0, 700, 1540, 760, "lin"), (t0 + 0.9, 700, 1500, 800, "io"), (t1, 780, 1060, 1500, "io")])
    fr = bg("P_living", cam)
    lamp_glow(fr, cam, t)
    pu = seg(t, t0 + 0.6, t1 - 0.3, "io")
    hole_layer(fr, cam, t, patch=1.0)
    radio_layer(fr, cam, 1.0, t)
    contact(fr, cam, 700, 1715, 700, a=0.4, h=0.06)
    hug = seg(t, t0, t0 + 0.4, "back")
    lay, d = layer()
    k = cam.k
    ann = seated(t, x=640, y=COUCH_Y, style=ANN, face="happy" if t > t0 + 0.3 else "surprised", look=(0.4, 0.2), lean=3 + 2 * math.sin(t * 1.5),
                 hf=(lerp(60, 70, hug), lerp(30, -90, hug)), hb=(lerp(-10, 40, hug), lerp(70, -50, hug)), blink=blink(t, 0.5, 2.2))
    J, _ = puppet(lay, cam, ann, 1.1, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rx_, ry_ = rig.world_point(live(ann), 1.1, (72, -70))
    rp.meteorite(d, cam.T, k, rx_ + 14, ry_ + 8, r=64, ang=-10 + 4 * math.sin(t * 2), heat=0.05)
    hf_ = rig.world_point(live(ann), 1.1, (70, -80))
    d.ellipse((cam.T((hf_[0] + 8, hf_[1] + 10))[0] - 14 * k, cam.T((hf_[0] + 8, hf_[1] + 10))[1] - 14 * k, cam.T((hf_[0] + 8, hf_[1] + 10))[0] + 14 * k, cam.T((hf_[0] + 8, hf_[1] + 10))[1] + 14 * k), fill=ann["style"]["colors"]["hoodie"] if False else (222, 164, 112), outline=INK, width=max(1, int(4 * k)))
    flatten(fr, lay, tint=WARM, rim=(1, -0.8, (255, 214, 140), 0.8))
    motes(fr, cam, (cam.x0, cam.y0, cam.x0 + cam.vw, cam.y0 + cam.vh), 12, t, col=(255, 236, 190), vy=-20, seed=44, alpha=130, t0=t0)
    vignette(fr, 0.3)
    return fr, dict(sfx=[(t0 + 0.15, "joy")])


def shot_punch(t):
    """Triple punch: the sky and the rock, the gavel in court, Ann flat on the couch with the rock on her lap."""
    t0 = T["hit"]
    if t < T["sued2"]:
        ts = t - t0
        cam = Cam(768 + 20 * math.sin(t * 3), lerp(1100, 1000, ts / 1.2), lerp(1300, 1160, ts / 1.2))
        fr = bg("P_night_stars", cam)
        pos = lambda uu: (lerp(1500, 500, uu), lerp(200, 1500, uu * uu * 0.4 + uu * 0.6))   # noqa: E731
        u = min(1.0, ts / 0.55) if ts < 0.55 else 1.0
        comet_trail(fr, cam, pos, u if ts < 0.55 else 1.0, n=30, dstep=0.03, base_r=60)
        p = pos(u)
        rock_glow(fr, cam, p[0], p[1], 380, 1.0)
        lay, d = layer()
        rp.meteorite(d, cam.T, cam.k, p[0], p[1], r=120, ang=ts * 500, heat=1.0)
        if ts >= 0.55:
            hu = seg(ts, 0.55, 1.2, "out")
            starburst(d, cam.T, cam.k, p[0], p[1], 80 + 300 * hu, rays=10, col=(255, 240, 170, int(255 * (1 - hu))), rot=hu)
        flatten(fr, lay, tint=(1, 1, 1), shadow=0)
        vignette(fr, 0.4, (4, 6, 24))
        return fr, dict(sfx=[(t0 + 0.05, "whoosh"), (t0 + 0.55, "impact")])
    if t < T["rock2"] + 0.9:
        ts = t - T["sued2"]
        b2 = 0.62
        hit1 = ts % b2 < 0.14 if ts < 2 else False
        pulse = max(0.0, 1 - (ts % b2) / 0.25) if ts < 1.3 else 0.0
        cam = Cam(770, 1520, 880 - 60 * pulse)
        fr = bg("P_courtroom", cam, shake=shake_xy(t, 10 * pulse, 40))
        lay, d = layer()
        k = cam.k
        swing = abs(math.sin(math.pi * (ts % b2) / b2))
        ang = 40 * (1 - max(0.0, 1 - (ts % b2) / 0.2)) - 20 if False else lerp(-65, 0, max(0.0, 1 - (ts % b2) / 0.2)) if (ts % b2) < 0.2 else lerp(0, -65, ((ts % b2) - 0.2) / (b2 - 0.2))
        # judge's black sleeve
        gx, gy = 770 + 130, 1360
        rp.block(d, cam.T, k, 770, 1470, w=240)
        gy2 = 1448
        rp.gavel(d, cam.T, k, 770 - 20, gy2 - 10 + 0 * ang, ang=ang, s=1.0)
        top = rp._rt([(770 - 20, gy2 - 200)], 770 - 20, gy2 - 10, ang)[0]
        sleeve = [(top[0] - 40, top[1] - 20), (top[0] + 40, top[1] - 24), (top[0] + 330, top[1] - 700), (top[0] + 160, top[1] - 700)]
        pp._poly(d, cam.T, sleeve, (28, 26, 34), k, ow=6)
        d.ellipse((cam.T((top[0], top[1]))[0] - 34 * k, cam.T((top[0], top[1]))[1] - 34 * k, cam.T((top[0], top[1]))[0] + 34 * k, cam.T((top[0], top[1]))[1] + 34 * k),
                  fill=(222, 164, 112), outline=INK, width=max(1, int(5 * k)))
        if pulse > 0.4:
            starburst(d, cam.T, k, 770 + 60, 1450, 50 + 150 * (1 - pulse), rays=9, col=(255, 240, 160, int(255 * pulse)))
        flatten(fr, lay, tint=DAY, shadow=0.2)
        vignette(fr, 0.3)
        sf = [(T["sued2"] + 0.12, "slam"), (T["sued2"] + 0.12 + b2, "slam")]
        return fr, dict(sfx=sf)
    ts = t - T["rock2"] - 0.9
    cam = Cam(700, 1640, 1000 - 20 * ts)
    fr = bg("P_living", cam)
    lamp_glow(fr, cam, t)
    hole_layer(fr, cam, t, patch=1.0)
    radio_layer(fr, cam, 1.0, t)
    contact(fr, cam, 640, 1712, 700, a=0.45, h=0.06)
    lay, d = layer()
    k = cam.k
    drop = seg(t, T["rock2"] + 0.9, T["rock2"] + 1.1, "in")
    ann = lying(t, y=COUCH_Y - 2, rot=-90 + 6 * drop, blink=blink(t, 0.6, 1.5), face="annoyed", hf=(30, 70), hb=(-30, 70), look=(0.3, -0.5), lean=0)
    ann["blink"] = 0.5 if blink(t, 0.6, 1.5) == 0 else 1.0
    puppet(lay, cam, ann, 0.85, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rp.meteorite(d, cam.T, k, 770, lerp(1380, 1560, drop), r=62, ang=15, heat=0.05)
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.5))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(T["rock2"] + 1.05, "thud")])


def shot_check(t):
    """'Next time, check': Ann looks up at the stars through the hole, then pulls a rental contract from a drawer and squints."""
    t0, t1 = T["next"], T["who"]
    tm = t0 + 0.5
    if t < tm:
        cam = cam_keys(t, [(t0, 768, 1100, 1200, "lin"), (tm, 768, 900, 1000, "lin")])
        fr = bg("P_night_stars", cam)
        lay, d = layer()
        ring = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
        rd.rectangle((0, 0, OW, OH), fill=(26, 18, 18, 255))
        pts = []
        for i in range(22):
            a = 2 * math.pi * i / 22
            r = (1.0 + 0.16 * (h01(i, 61) - 0.5)) * 1.0
            pts.append((OW / 2 + math.cos(a) * 520 * r, OH * 0.46 + math.sin(a) * 760 * r))
        m = Image.new("L", (OW, OH), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
        ring.putalpha(ImageChops.invert(m.filter(ImageFilter.GaussianBlur(3))))
        fr.alpha_composite(ring)
        for i in range(8):
            a = 2 * math.pi * i / 8 + 0.2
            q = (OW / 2 + math.cos(a) * 540, OH * 0.46 + math.sin(a) * 790)
            ImageDraw.Draw(fr).line((q[0], q[1], q[0] + math.cos(a) * 130, q[1] + math.sin(a) * 130), fill=(130, 92, 56), width=18)
        vignette(fr, 0.3, (6, 8, 24))
        return fr, {}
    cam = cam_keys(t, [(tm, 600, 1640, 1100, "lin"), (t1, 560, 1660, 940, "io")])
    fr = bg("P_living", cam)
    lamp_glow(fr, cam, t)
    hole_layer(fr, cam, t, patch=1.0)
    radio_layer(fr, cam, 1.0, t)
    lay, d = layer()
    k = cam.k
    pull = seg(t, tm, tm + 0.3, "back")
    ann = stand(430, 2020, 1.15, facing=-1, style=ANN, face="thinking" if pull > 0.7 else "surprised", look=(-0.6, -0.3), lean=lerp(0, 8, pull),
                hf=(lerp(60, 120, pull), lerp(0, -300, pull)), hb=(-30, 40), blink=0.0 if pull < 0.6 else 0.45)
    contact(fr, cam, 430, 2026, 320, a=0.45, h=0.1)
    puppet(lay, cam, ann, 1.15, t)
    d = ImageDraw.Draw(lay, "RGBA")
    hp = rig.world_point(live(ann), 1.15, ann["hf"])
    if pull > 0:
        rp.paper(d, cam.T, k, hp[0] - 50, hp[1] - 60, w=190, h=250, ang=-8, lines=7)
    flatten(fr, lay, tint=WARM, rim=(0.5, -1, (150, 190, 255), 0.45))
    vignette(fr, 0.35)
    return fr, dict(sfx=[(tm + 0.2, "whoosh")])


def shot_end(t):
    """The roof-sign gag: a billboard on the ridge flips to 'WHO OWNS THE ROOF?', a tiny star streaks past, then black."""
    t0 = T["who"]
    cam = cam_keys(t, [(t0, 768, 1350, 1250, "lin"), (T["roof"], 768, 1250, 1100, "io"), (DUR, 768, 1230, 1060, "lin")])
    fr = bg("P_yard", cam)
    lay, d = layer()
    k = cam.k
    rp.meteorite  # (keeps the module imported for the star)
    flip = seg(t, T["owns"] - 0.1, T["roof"] + 0.15, "io")
    wscale = abs(math.cos(math.pi * flip))
    sx, sy, sw, sh = 770, 640, 780, 300
    for px_ in (sx - 260, sx + 260):                                              # posts down to the ridge
        pp._poly(d, cam.T, [(px_ - 12, sy + sh / 2), (px_ + 12, sy + sh / 2), (px_ + 12, 930), (px_ - 12, 930)], (96, 66, 40), k, ow=5)
    a_, b_ = cam.T((sx - sw / 2 * max(0.06, wscale), sy - sh / 2)), cam.T((sx + sw / 2 * max(0.06, wscale), sy + sh / 2))
    if flip < 0.5:
        panel_text(lay, (a_[0], a_[1], b_[0], b_[1]), [("FOR RENT", int(80 * k), (255, 255, 255))], bg=(60, 100, 160), border=INK, bw=int(8 * k))
    else:
        panel_text(lay, (a_[0], a_[1], b_[0], b_[1]), [("WHO OWNS", int(84 * k), (255, 255, 255)), ("THE ROOF?", int(84 * k), (255, 230, 90))], bg=(170, 30, 36), border=INK, bw=int(8 * k))
    ann = stand(640, 2230, 0.8, facing=1, style=ANN, face="annoyed" if t > T["roof"] else "thinking", look=(0.3, -1), lean=-6,
                hf=(60, -80), hb=(-20, 40), blink=blink(t, 0.4, 2.5))
    contact(fr, cam, 640, 2236, 260, a=0.4, h=0.1)
    puppet(lay, cam, ann, 0.8, t)
    d = ImageDraw.Draw(lay, "RGBA")
    rx_, ry_ = rig.world_point(live(ann), 0.8, (70, -70))
    rp.meteorite(d, cam.T, k, rx_ + 6, ry_ + 6, r=44, ang=-10, heat=0.0)
    ts = t - (T["roof"] + 1.0)
    if 0 < ts < 0.9:                                                            # a tiny star streaks past
        u = ts / 0.9
        sx_, sy_ = lerp(1500, 300, u), lerp(250, 600, u)
        for j in range(8):
            q = cam.T((sx_ + 40 * j, sy_ - 12 * j)); rr = (14 - j * 1.4) * k
            d.ellipse((q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr), fill=(255, 255, 220, int(255 * (1 - j / 9))))
        starburst(d, cam.T, k, sx_, sy_, 26, rays=4, col=(255, 255, 235, 255))
    flatten(fr, lay, tint=DAY, shadow=0.15, rim=(-1, -0.6, (255, 240, 200), 0.3))
    fade = seg(t, DUR - 0.5, DUR - 0.05)
    if fade > 0:
        overlay(fr, (0, 0, 0), fade)
    return fr, dict(sfx=[(T["owns"] - 0.05, "whoosh"), (T["roof"] + 1.1, "whoosh")])


SHOTS = [
    (0, shot_sky), (T["through"], shot_roof), (T["hodges"], shot_nap), (T["smashed"], shot_hit), (T["woke"], shot_dazed),
    (T["became"], shot_bruise), (T["police"], shot_police), (T["airforce"], shot_airforce), (T["landlady"], shot_birdie),
    (T["survived"], shot_tug), (T["before"], shot_settle), (T["gave"], shot_money), (T["keep"], shot_keep),
    (T["hit"], shot_punch), (T["next"], shot_check), (T["who"], shot_end),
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
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (10, 8, 16)), GRAIN[1]), 0.3)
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
        r = fn(min(end - 0.01, start + 0.05))
        info = r[1] if isinstance(r, tuple) else {}
        for (ts, kind) in info.get("sfx", []):
            if start <= ts < end:
                ev.append((round(ts, 3), kind))
    return sorted(set(ev))


SFX_MAP = {"whoosh": [("whoosh", {})], "boom": [("boom", {"gain": 0.8})], "impact": [("impact", {"strength": 1.0})], "glass": [("glass", {})],
           "dust": [("dust", {})], "thud": [("thud", {"strength": 0.8})], "flare": [("flare", {})], "slam": [("slam", {})],
           "knock": [("knock", {})], "clink": [("clink", {"gain": 1.4})], "click": [("click", {"gain": 0.5})], "sting": [("sting", {})],
           "joy": [("joy", {"gain": 0.6})]}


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
    beds = [[0, "forest"], [T["hodges"], "room"], [T["airforce"], "forest"], [T["landlady"], "room"], [T["before"], "terminal"],
            [T["keep"], "room"], [T["hit"] + 1.2, "terminal"], [T["next"], "room"], [T["who"], "forest"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 90, "cues": [[0, "mystery"], [T["through"], "hit"], [T["hodges"], "mystery"],
                                                                              [T["smashed"], "tense"], [T["woke"], "mystery"], [T["police"], "playful"],
                                                                              [T["survived"], "tense"], [T["before"], "playful"], [T["keep"], "mystery"],
                                                                              [T["hit"], "playful"], [T["end"] + 0.4, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "meteorite_ep6.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "meteorite_ep6.mp4", OUT / "meteorite_sub.mp4", "--start", "1.0")
    os.replace(OUT / "meteorite_sub.mp4", OUT / "meteorite_ep6.mp4")
    print("done", OUT / "meteorite_ep6.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
