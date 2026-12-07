""""What would happen if a plane window broke mid-flight?" (Channel 2, episode 2, 2026-12-07)

python3 channel2/stories/plane_window/film.py VOICE_DIR OUT_DIR [--still t1,t2,..] [--frames a-b] [--keep]

Script + storyboard: SCRIPT_STORYBOARD.md (approved by the user 2026-12-07). The pictures follow Joey's take
(VOICE_DIR/words.json + vo.mp3): every cut and action is anchored to the words it shows (at("phrase")).
Sets: SEAT (the hero's window seat, painted wall plate + code-drawn seats, window, bins, masks), CABIN (the aisle,
painted plate + passengers, masks, fog, flying things), SKY (painted sky + the code-drawn airliner), COCKPIT, RUNWAY,
TERMINAL. Cards: the pressure cross-section, the exploded window panes, the size check, the end card.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "channel2/puppet"))
import rig, props                                                   # noqa: E402
import plane_props as pp                                            # noqa: E402
from props import h01, panel_text, font, shade                      # noqa: E402
from actions import STAND, keyed, ease, blink, to_local, walk                       # noqa: E402

FPS, OW, OH, SS = 30, 1080, 1920, 2
ARGS = sys.argv[1:]
VOICE = pathlib.Path(ARGS[0]); OUT = pathlib.Path(ARGS[1])
WORDS = json.load(open(VOICE / "words.json"))
PLATES = HERE / "plates"
TAIL = 2.4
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
    breaks=at("breaks"), would=at("Would you get"), sucked=at("sucked out"), twist=at("Here's the twist"),
    doesnt=at("air doesn't suck"), pushes=at("It pushes"), cabin=at("The cabin is"), balloon=at("balloon"),
    outside=at("Outside"), thinner=at("thinner"), every=at("Every window"), tonne=at("half a tonne"),
    backup=at("plus a backup"), both=at("If both fail"), blasts=at("blasts out"), cups=at("Cups and napkins"),
    hole=at("at the hole"), people=at("And people"), rush=at("The rush can"), pull=at("pull someone"),
    happened=at("It has happened"), deadly=at("deadly"),
    belt=at("Seatbelt on"), seconds=at("In seconds"), over=at("it's over"), danger=at("The next danger"),
    theair=at("The air", after=at("The next danger") + 0.5), masks=at("Masks drop"),
    under=at("under half a minute"), think=at("think straight"), pilots=at("The pilots"), headdown=at("head down fast"),
    ten=at("ten thousand feet"), breathe=at("breathe"), flies=at("Planes that lose"), lands=at("make it down"),
    sono=at("So would you"), sucked2=at("sucked out", after=at("So would you")), buckled=at("Buckled in"),
    just=at("Just a cold"), story=at("one wild story"),
    end=WORDS[-1]["e"],
)

# ------------------------------------------------------------------ helpers (as in the ball pit)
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


RW, RH = 1536, 2688                         # every plate is used at 2x (768 x 1344 -> 1536 x 2688)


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


# a set's world -> plate: plate px (at 2x) = (world - (ox, oy)) / sc. The seat set uses the wall plate at 0.6 so its
# painted window matches the puppet's scale; the right-hand painted window sits exactly on WIN.
PLATE_XF = {"P_wall": (396, 1068, 0.6)}


def bg(name, cam, blur=0.0, shake=(0, 0)):
    ox, oy, sc = PLATE_XF.get(name, (0, 0, 1.0))
    c = clamp_cam(Cam((cam.cx + shake[0] - ox) / sc, (cam.cy + shake[1] - oy) / sc, cam.vw / sc))
    im = plate(name).resize((OW, OH), Image.BILINEAR, box=(c.x0, c.y0, c.x0 + c.vw, c.y0 + c.vh))
    return (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).convert("RGBA")


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


def flatten(frame, lay, tint=(0.99, 0.96, 0.92), shadow=0.32, sdir=(10, 16)):
    """Composite the drawn layer: a soft drop shadow first (so puppets and props sit in the painted set), then the
    layer itself, colour-matched to the plate's light with `tint`."""
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    if shadow > 0:
        sh = Image.new("RGBA", (OW, OH), (20, 18, 30, 0))
        sh.putalpha(a.point(lambda v: int(v * shadow)).filter(ImageFilter.GaussianBlur(9)))
        frame.alpha_composite(sh, (sdir[0], sdir[1]))
    small = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                 b.point(lambda v: int(v * tint[2])), a))
    frame.alpha_composite(small)
    return frame


def puppet(lay, cam, p, s, t):
    """Draw a puppet, ~15-20 % livelier than v1: a touch more lean and an idle head sway / tilt that never stops."""
    q = dict(p)
    q["lean"] = q.get("lean", 0.0) * 1.18
    q["head"] = q.get("head", 0.0) + 4.0 * math.sin(t * 1.9 + q.get("x", 0) * 0.013) + 2.0 * math.sin(t * 3.7 + 1.3)
    return rig.draw(lay, q, cam.T, s, cam.k, t)


def danger(fr, t, amount):
    """Emergency light: a red pulse + darker edges (decompression beats)."""
    if amount <= 0:
        return fr
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.6)
    fr.alpha_composite(Image.new("RGBA", fr.size, (200, 20, 30, int(45 * amount * pulse))))
    v = Image.new("L", fr.size, 0)
    ImageDraw.Draw(v).ellipse((-OW * 0.2, -OH * 0.1, OW * 1.2, OH * 1.1), fill=255)
    dark = Image.new("RGBA", fr.size, (8, 6, 16, 255))
    dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(160))).point(lambda x: int(x * 0.55 * amount)))
    fr.alpha_composite(dark)
    return fr


def iris(fa, fb, u, centre):
    """Transition: fb opens out of fa in a growing circle at `centre` (screen px), u 0..1."""
    if u <= 0:
        return fa
    if u >= 1:
        return fb
    m = Image.new("L", (OW, OH), 0)
    r = ease(u, "in") * 2300
    ImageDraw.Draw(m).ellipse((centre[0] - r, centre[1] - r, centre[0] + r, centre[1] + r), fill=255)
    out = fa.copy(); out.paste(fb, (0, 0), m.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(out).ellipse((centre[0] - r, centre[1] - r, centre[0] + r, centre[1] + r), outline=(255, 255, 255), width=10)
    return out


def base(p=None, **kw):
    q = dict(STAND); q.update(p or {}); q.update(kw)
    return q


def badge(fr, text, sub=None, x=60, y=150, col=(255, 250, 235), fg=INK):
    f = font(64); w = f.getlength(text) + 70
    lines = [(text, 64, fg)] + ([(sub, 34, (90, 96, 110))] if sub else [])
    panel_text(fr, (x, y, x + max(w, 260), y + (150 if sub else 104)), lines, bg=col)


def shake_xy(t, amp, f=40):
    return (amp * math.sin(t * f) + amp * 0.5 * math.sin(t * f * 1.7 + 1), amp * math.cos(t * f * 1.3))


# ------------------------------------------------------------------ the cast
HERO_S = 1.15
HERO_ST = dict(pack=False)                 # the backpack is stowed for the flight (the hero is otherwise unchanged)
HERO_WILD = dict(pack=False, hair_scale=1.25)

ADULT_TOPS = [(200, 80, 70), (70, 120, 180), (230, 170, 60), (90, 150, 100), (160, 100, 170), (60, 60, 70), (220, 120, 150)]
ADULT_SKIN = [(246, 214, 184), (222, 170, 126), (190, 130, 90), (140, 92, 60), (250, 224, 200), (205, 150, 105)]
ADULT_HAIR = [(40, 28, 22), (120, 70, 30), (200, 170, 110), (20, 16, 14), (150, 150, 150), (170, 80, 40)]


def adult_style(i):
    top = ADULT_TOPS[i % 7]; sk = ADULT_SKIN[(i * 5 + 1) % 6]; hr = ADULT_HAIR[(i * 3 + 2) % 6]
    st = dict(pack=False, compass=False, stripes=False, hair_scale=0.8 + 0.25 * h01(i, 14), ponytail=(i % 3 == 2), hair_hl=False,
              colors=dict(hoodie=top, hoodie_dk=shade(top, 0.78), pants=(60, 64, 80), pants_dk=(46, 50, 64), skin=sk,
                          skin_dk=shade(sk, 0.86), hair=hr, boot=(60, 50, 44), boot_dk=(44, 36, 30)))
    if i % 4 == 1:
        st["beard"] = shade(hr, 1.1)
    return st


def kid_style():
    s = props.kid_style(2)
    s.pop("party_hat", None)
    return s


PILOT = dict(pack=False, compass=False, stripes=False, hair_scale=0.85, hair_hl=False, pilot_cap=((28, 36, 70), (230, 190, 60)),
             colors=dict(hoodie=(245, 245, 248), hoodie_dk=(210, 210, 218), pants=(28, 36, 70), pants_dk=(20, 26, 52),
                         skin=(222, 170, 126), skin_dk=(196, 146, 104), hair=(60, 40, 30)))
COPILOT = dict(PILOT, colors=dict(PILOT["colors"], skin=(246, 214, 184), skin_dk=(220, 188, 160), hair=(170, 80, 40)), ponytail=True)


# ================================================================== SEAT set (the hero's row, side view)
# wall plate at 2x; the hero sits in the window seat facing left (towards the nose), the window just behind his head.
FLOORW = 2560
HX = 900                     # hero hip x
WIN = (1170, 1770)           # the broken window (world)
KX = 560                     # kid neighbour (aisle side, nearer the camera)
CUSH = FLOORW - 175


def seat_pose(t, **kw):
    q = base(x=HX, y=CUSH - 20, facing=-1, rot=-2, lean=6, ff=(118, 150), fb=(104, 154), hf=(80, 10), hb=(-30, 30),
             face="neutral", look=(0.3, 0.1), style=HERO_ST)
    q.update(kw)
    q.setdefault("blink", blink(t, 0.7))
    return q


def kid_pose(t, **kw):
    q = base(x=KX, y=CUSH - 10 + 40, facing=-1, rot=-2, lean=4, ff=(110, 140), fb=(96, 146), hf=(70, 0), hb=(-20, 20),
             face="happy", look=(0.4, 0.2), style=kid_style())
    q.update(kw)
    q.setdefault("blink", blink(t, 2.1))
    return q


PAINTED_WINDOWS = [(573, 1779, 93, 153), (864, 1773, 78, 135)]      # the plate's other two windows (seat world)


def window_clouds(lay, cam, t):
    """Cloud puffs drifting past the painted windows (the plane is moving), clipped to each pane."""
    k = cam.k
    for wi, (cx, cy, rx, ry) in enumerate(PAINTED_WINDOWS):
        a = cam.T((cx - rx, cy - ry)); b = cam.T((cx + rx, cy + ry))
        w, h = int(b[0] - a[0]), int(b[1] - a[1])
        if w < 4 or h < 4 or b[0] < 0 or a[0] > lay.width or b[1] < 0 or a[1] > lay.height:
            continue
        tile = Image.new("RGBA", (w, h), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        for j in range(4):
            u = ((t * 0.22 + h01(j, wi + 40)) % 1.0)
            x = (u * 1.6 - 0.3) * w; y = (0.25 + 0.55 * h01(j, wi + 41)) * h; r = (0.16 + 0.12 * h01(j, wi + 42)) * w
            for q in range(3):
                td.ellipse((x + (q - 1) * r * 0.8 - r * 0.7, y - r * (0.5 + 0.2 * q % 2), x + (q - 1) * r * 0.8 + r * 0.7, y + r * 0.4),
                           fill=(255, 255, 255, 215))
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).ellipse((w * 0.06, h * 0.05, w * 0.94, h * 0.95), fill=255)
        tile.putalpha(ImageChops.multiply(tile.split()[3], m))
        lay.alpha_composite(tile, (int(a[0]), int(a[1])))


def seat_scene(t, cam, hero, kid=None, win_state=0.0, crack=0.0, masks=0.0, hero_mask=False, kid_mask=False,
               debris=None, fog=0.0, frost=0.0, belt_tight=0.0, shake=(0, 0), extra=None, breath=0.0, blur=0.0):
    """The window-seat set at time t: wall plate, bins + masks, window, seats, kid, hero, flying things, fog."""
    fr = bg("P_wall", cam, blur=blur, shake=shake)
    lay, d = layer()
    k = cam.k
    window_clouds(lay, cam, t)
    pp.wall_window(d, cam.T, k, *WIN, w=140, h=270, state=win_state, crack=crack, sky_t=t, frost=frost)
    pp.overhead_bin(d, cam.T, k, 380, 1340, 1500, open_panel=min(1, masks * 3), mask_drop=0 if hero_mask else masks,
                    mask_x=HX - 60, sway=12 * math.sin(t * 3))
    if kid is not None and masks > 0 and not kid_mask:
        pp.overhead_bin(d, cam.T, k, 380, 380, 1500, open_panel=min(1, masks * 3), mask_drop=masks, mask_x=KX - 40,
                        sway=10 * math.sin(t * 3 + 1))
    pp.seat_side(d, cam.T, k, HX + 40, FLOORW, facing=-1, part="back")
    J, _ = puppet(lay, cam, hero, HERO_S, t)
    d = ImageDraw.Draw(lay)
    pp.seat_side(d, cam.T, k, HX + 40, FLOORW, facing=-1, part="front")
    # the seatbelt across his lap: slack, or a tight line pulling against the rush
    hip = rig.world_point(hero, HERO_S, J["H"])
    by = hip[1] + 10
    sag = 26 * (1 - belt_tight)
    d.line([cam.T((hip[0] - 90, by)), cam.T((hip[0], by + sag)), cam.T((hip[0] + 90, by))], fill=(70, 70, 76), width=max(2, int(18 * k)))
    bk = cam.T((hip[0], by + sag)); r = 20 * k
    d.rectangle((bk[0] - r * 1.3, bk[1] - r * 0.8, bk[0] + r * 1.3, bk[1] + r * 0.8), fill=(200, 200, 206), outline=INK, width=max(1, int(4 * k)))
    if kid is not None:
        pp.seat_side(d, cam.T, k, KX + 40, FLOORW + 40, facing=-1, part="back")
        puppet(lay, cam, kid, HERO_S * 0.8, t)
        d = ImageDraw.Draw(lay)
        pp.seat_side(d, cam.T, k, KX + 40, FLOORW + 40, facing=-1, part="front")
    if debris:
        debris(d, cam, t)
    if extra:
        extra(lay, ImageDraw.Draw(lay), cam, J)
    if breath > 0:
        head = rig.world_point(hero, HERO_S, J["C"])
        for j in range(3):
            u = ((t * 0.9 + j / 3) % 1)
            c = cam.T((head[0] - 150 - 120 * u, head[1] + 40 - 60 * u)); r = (30 + 60 * u) * k
            pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.7, c[0] + r, c[1] + r * 0.7), fill=(255, 255, 255, int(150 * (1 - u) * breath)))
            lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(10)))
    flatten(fr, lay)
    if fog > 0:
        fr.alpha_composite(pp.fog_layer(fr.size, fog, t))
    return fr, J


def debris_stream(t0, n=16, seed=1, target=WIN, src=(150, 1500, 1700, 2500), dur=1.6):
    """Cups, napkins, a magazine, peanuts: lifted from the cabin and rushed at the hole (each leaves at its own time)."""
    def draw(d, cam, t):
        for i in range(n):
            start = t0 + 0.08 * i * (1 + h01(i, seed))
            u = (t - start) / (dur * (0.7 + 0.5 * h01(i, seed + 1)))
            if u < 0 or u > 1:
                continue
            x0 = src[0] + (src[1] - src[0]) * h01(i, seed + 2); y0 = src[2] + (src[3] - src[2]) * h01(i, seed + 3)
            e = u * u
            x = lerp(x0, target[0], e) + math.sin(u * 9 + i) * 40 * (1 - u)
            y = lerp(y0, target[1], e) - math.sin(u * math.pi) * 160
            s = 0.9 * (1 - 0.7 * e)
            pp.THINGS[i % len(pp.THINGS)](d, cam.T, cam.k, x, y, ang=u * 400 * (1 if i % 2 else -1), s=s)
    return draw


# ------------------------------------------------------------------ shot 1: the cold open (0 -> "Would you")
def shot_open(t):
    """v2 hook: frame 0 is already tight on a cracking window with his worried face; the kid points; a punch-in on
    the burst with a flash, the emergency red and everything loose flying at the hole."""
    tb = T["breaks"]
    cam = cam_keys(t, [(0, 1020, 1900, 560, "lin"), (1.5, 1035, 1885, 520, "lin"), (2.1, 910, 1880, 740, "io"),
                       (tb - 0.05, 930, 1870, 700, "lin"), (tb + 0.15, 990, 1840, 580, "out"), (tb + 0.9, 900, 1880, 780, "io")])
    burst = t >= tb
    sh = shake_xy(t, 16 * max(0, 1 - (t - tb) * 0.8)) if burst else shake_xy(t, 1.5 * seg(t, 1.0, tb))
    tremble = 6 * math.sin(t * 38) * seg(t, 0.3, tb)
    if not burst:
        hero = seat_pose(t, face="worried" if t < 2.1 else "scared", look=(1, -0.35), hf=(130 + tremble, -150), hb=(-30, 30),
                         lean=lerp(2, 12, seg(t, 1.6, 2.6)), head=-8 * seg(t, 1.6, 2.4))
    else:
        hero = seat_pose(t, face="shock", mouth="scream", look=(1, -0.2), hf=(60, -260), hb=(-90, -230), open_f=True, open_b=True,
                         lean=-22, x=HX + 40 * seg(t, tb, tb + 0.3), head=10)
    point = seg(t, 1.6, 2.1, "back")
    if not burst:
        kid = kid_pose(t, facing=1 if t > 1.5 else -1, face="happy" if t < 1.5 else "surprised", look=(1, -0.4),
                       hf=(lerp(70, 190, point), lerp(0, -260, point)), open_f=point < 0.5, lean=6 * point)
    else:
        kid = kid_pose(t, facing=1, face="shock", look=(1, -0.3), hf=(150, -200), hb=(120, -230), open_f=True, open_b=True, lean=-10)

    def cupd(d, cam, tt):
        if not burst:
            hp = rig.world_point(hero, HERO_S, (hero["hf"][0] + 40, hero["hf"][1]))
            pp.cup(d, cam.T, cam.k, hp[0] - 20, hp[1] - 30, s=0.9)
        debris_stream(tb, n=14, seed=3, dur=1.1, src=(450, 1300, 1700, 2400))(d, cam, tt)
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0 if burst else 0.0, crack=0.25 + 0.75 * seg(t, 0.0, tb - 0.1, "lin"),
                       debris=cupd, fog=0.6 * seg(t, tb, tb + 0.3) * (1 - 0.3 * seg(t, tb + 0.5, tb + 1.5)), shake=sh)
    if burst:
        danger(fr, t, seg(t, tb, tb + 0.2))
    if burst and t < tb + 0.12:
        fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, 200)))
    badge(fr, "35,000 FT", x=60, y=140)
    return fr, dict(sfx=[(0.05, "glass_tick"), (0.9, "glass_tick"), (1.7, "glass_tick"), (2.5, "glass_tick"), (tb, "blowout"),
                         (tb + 0.35, "gasp")])


# ------------------------------------------------------------------ shot 2: Hollywood freeze ("Would you get sucked out?")
def shot_hollywood(t):
    t0 = T["would"]
    z = seg(t, t0, T["twist"], "lin")                                      # a slow push-in on the frozen frame
    cam = Cam(900 + 20 * z, 1860 - 30 * z, 760 - 110 * z)
    lift = seg(t, t0, t0 + 0.35, "out")
    hero = seat_pose(t, face="shock", look=(-1, -0.2), mouth="scream", x=HX + 140 * lift, y=CUSH - 20 - 120 * lift, rot=-26 * lift,
                     hf=(140, -240), hb=(-200, -200), open_f=True, open_b=True, ff=(170, 60), fb=(60, 170), blink=0)
    fr, J = seat_scene(t, cam, hero, None, win_state=1.0, fog=0.25, frost=1.0)
    fr = fr.rotate(-7, resample=Image.BICUBIC, center=(OW / 2, OH / 2), fillcolor=(20, 10, 10)).convert("RGBA")
    r, g, b, a = fr.split()
    fr = Image.merge("RGBA", (r.point(lambda v: min(255, int(v * 1.15 + 20))), g.point(lambda v: int(v * 0.72)), b.point(lambda v: int(v * 0.7)), a))
    if t > t0 + 0.35:                                   # the freeze: stamp
        panel_text(fr, (170, 300, 910, 470), [("HOLLYWOOD?", 92, (255, 255, 255))], bg=(200, 30, 40), radius=24, bw=10)
    return fr, dict(sfx=[(t0 + 0.35, "scratch")])


# ------------------------------------------------------------------ shot 3: air pushes (cross-section card)
CARD = (246, 236, 214)


def card_bg(plate_name=None, cam=None, wash=0.55, blur=5):
    """Diagram backdrop. v2: drawn over the real (blurred, washed) environment instead of a blank card, so the
    explanation stays inside the plane's world."""
    if plate_name:
        fr = bg(plate_name, cam, blur=blur)
        fr.alpha_composite(Image.new("RGBA", fr.size, CARD + (int(255 * wash),)))
    else:
        fr = Image.new("RGBA", (OW, OH), CARD + (255,))
    d = ImageDraw.Draw(fr)
    for i in range(0, OW, 60):                          # faint blueprint grid
        d.line((i, 0, i, OH), fill=(236, 224, 200, 90), width=2)
    for j in range(0, OH, 60):
        d.line((0, j, OW, j), fill=(236, 224, 200, 90), width=2)
    return fr, d


def arrow(d, a, b, col, w=18, head=46):
    d.line((a, b), fill=col, width=w)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    p1 = (b[0] - head * math.cos(ang - 0.5), b[1] - head * math.sin(ang - 0.5))
    p2 = (b[0] - head * math.cos(ang + 0.5), b[1] - head * math.sin(ang + 0.5))
    d.polygon([b, p1, p2], fill=col)


def air_dots(d, cx, cy, R, n, t, inside=True, seed=0, push=0.0, gap=None):
    for i in range(n):
        a = 2 * math.pi * h01(i, seed); rr = math.sqrt(h01(i, seed + 1))
        if inside:
            x = cx + math.cos(a) * rr * (R - 30); y = cy + math.sin(a) * rr * (R - 30)
        else:
            rr2 = R + 40 + h01(i, seed + 1) * 520
            x = cx + math.cos(a) * rr2; y = cy + math.sin(a) * rr2 * 1.3
        x += 8 * math.sin(t * 5 + i); y += 8 * math.cos(t * 4.3 + i * 1.7)
        if gap and push > 0:                            # dots stream out of the gap
            gx, gy = gap
            dd = math.hypot(x - gx, y - gy)
            if dd < 260:
                f = push * (1 - dd / 260)
                x += (gx - cx) / R * 300 * f; y += (gy - cy) / R * 300 * f
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(60, 140, 220) if inside else (150, 190, 230), outline=INK, width=3)


def rewind_frame(t):
    fr, _ = seat_scene(t, Cam(900, 1860, 760), seat_pose(t, look=(1, -0.2), face="thinking"), kid_pose(t), win_state=0.0)
    d = ImageDraw.Draw(fr)
    for j in range(0, OH, 12):
        d.line((0, j + int(t * 900) % 12, OW, j + int(t * 900) % 12), fill=(255, 255, 255, 60), width=3)
    panel_text(fr, (720, 120, 1020, 230), [("<< REWIND", 44)], bg=(255, 255, 255))
    return fr


def push_card(t):
    """The fuselage in cross-section, floating in the real sky: crowded air inside, thin air outside; the hero
    stands on the cabin floor and shoves the air out of the gap."""
    t0 = T["twist"]
    fr, d = card_bg("P_sky", Cam(768, 1300, 1300), wash=0.2, blur=3)
    cx, cy, R = 560, 1000, 320
    d.ellipse((cx - R - 30, cy - R - 30, cx + R + 30, cy + R + 30), fill=INK)
    d.ellipse((cx - R - 22, cy - R - 22, cx + R + 22, cy + R + 22), fill=(246, 246, 242))          # the fuselage skin
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(236, 240, 246))
    for a in (-0.35, 0.35):                                                                        # its windows
        wx, wy = cx + math.cos(math.pi + a) * (R + 11), cy + math.sin(math.pi + a) * (R + 11)
        d.ellipse((wx - 10, wy - 16, wx + 10, wy + 16), fill=(120, 180, 235), outline=INK, width=3)
    d.rectangle((cx - R + 40, cy + 120, cx + R - 40, cy + 150), fill=(170, 160, 150))     # cabin floor
    push = seg(t, T["pushes"] - 0.1, T["pushes"] + 0.8)
    gap = (cx + R + 10, cy - 60)
    if push > 0:
        d.ellipse((gap[0] - 45, gap[1] - 64, gap[0] + 45, gap[1] + 64), fill=(120, 170, 230))
    air_dots(d, cx, cy, R, 120, t, True, 3, push, gap)
    air_dots(d, cx, cy, R, 22, t, False, 9)
    if t < T["pushes"]:                                 # the myth: SUCK arrows pointing in, crossed out
        arrow(d, (cx + R + 190, cy - 60), (cx + R + 40, cy - 60), (200, 60, 60))
        panel_text(fr, (cx + R - 120, cy - 250, cx + R + 180, cy - 160), [("SUCK?", 50, (200, 60, 60))], bg=(255, 250, 240))
        if t > T["doesnt"] + 0.3:
            d.line((cx + R, cy - 200, cx + R + 170, cy + 60), fill=(200, 30, 40), width=22)
            d.line((cx + R, cy + 60, cx + R + 170, cy - 200), fill=(200, 30, 40), width=22)
    else:
        for j in range(3):
            arrow(d, (cx + R - 50, cy - 120 + j * 60), (cx + R + 60 + 90 * push, cy - 160 + j * 80), (40, 150, 90), w=20)
        panel_text(fr, (160, 1380, 920, 1510), [("IT PUSHES", 76, (255, 255, 255))], bg=(40, 150, 90))
    # the hero, small, on the cabin floor: braces, then shoves the crowd of air towards the gap
    hp = seg(t, t0 + 0.5, t0 + 0.9, "back")
    s_h = 0.42
    shove = push * (0.5 + 0.5 * abs(math.sin(t * 6)))
    hero = base(x=cx - 120 + 60 * push, y=cy + 120 - rig.HIP_H * s_h + 400 * (1 - hp), facing=1,
                face="determined" if push == 0 else "happy", style=HERO_ST, hf=(170 + 40 * shove, -150), hb=(150 + 40 * shove, -100),
                open_f=True, open_b=True, lean=14 + 10 * shove, ff=(60, 212), fb=(-60, 212), blink=blink(t, 0.3), look=(1, -0.2))
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    rig.draw(lay, hero, lambda w: w, s_h, 1.0, t)
    m = Image.new("L", (OW, OH), 0)                                                   # keep him inside the cabin
    ImageDraw.Draw(m).ellipse((cx - R, cy - R, cx + R, cy + R), fill=255)
    lay.putalpha(ImageChops.multiply(lay.split()[3], m))
    fr.alpha_composite(lay)
    return fr


def shot_pushes(t):
    t0 = T["twist"]
    if t < t0 + 0.35:                                   # rewind wipe: scanlines over the intact window
        return rewind_frame(t), dict(sfx=[(t0, "rewind")])
    if t < t0 + 0.7:                                    # iris out of the window into the cross-section
        return iris(rewind_frame(t), push_card(t), (t - t0 - 0.35) / 0.35, (924, 831)), {}
    return push_card(t), dict(sfx=[(T["pushes"], "whoosh")])


# ------------------------------------------------------------------ shot 4: the plane in the sky, pumped like a balloon
def sky_scene(t, cam, plane, scroll=0.0, cloud_y=2300, extra=None, down=0.0):
    fr = bg("P_sky", cam)
    lay, d = layer()
    pp.clouds(d, cam.T, cam.k, cloud_y + 300 - down, -400, 2000, seed=4, scale=1.4, scroll=scroll * 0.6, n=10)
    hole_pt = pp.airliner(d, cam.T, cam.k, **plane)
    pp.clouds(d, cam.T, cam.k, cloud_y + 700 - down * 1.4, -400, 2000, seed=8, scale=2.0, scroll=scroll, n=8)
    if extra:
        extra(lay, d, cam, hole_pt)
    flatten(fr, lay, tint=(1, 1, 1))
    return fr


def shot_balloon(t):
    t0 = T["cabin"]
    cam = cam_keys(t, [(t0, 760, 1500, 1500, "lin"), (T["outside"], 700, 1450, 1500, "io"), (T["every"], 640, 1400, 1300, "io")])
    sw = 0.22 * seg(t, T["balloon"] - 0.3, T["balloon"] + 0.5, "back") * (1 + 0.1 * math.sin(t * 9))
    fr = sky_scene(t, cam, dict(x=780, y=1500, L=1250, swell=sw), scroll=t * 400)
    if t > T["outside"]:
        u = seg(t, T["outside"], T["outside"] + 0.4, "back")
        lines = [("OUTSIDE", 56), ("−54 °C", 64, (40, 110, 200))]
        if t > T["thinner"] - 0.3:
            lines.append(("air 3× thinner", 46, (90, 96, 110)))
        panel_text(fr, (560, 1250 - 80 * u, 1010, 1470 - 80 * u + (50 if len(lines) > 2 else 0)), lines, bg=(235, 245, 255))
    return fr, dict(sfx=[(T["balloon"] - 0.1, "inflate")])


# ------------------------------------------------------------------ shot 5: half a tonne + the backup pane
def shot_piano(t):
    t0 = T["every"]
    fr = bg("P_sky", Cam(768, 900, 1300), blur=3)
    d = ImageDraw.Draw(fr)
    # the fuselage skin, close: a curved white wall with one window
    d.rectangle((0, 520, OW, 1700), fill=(244, 244, 240))
    d.line((0, 520, OW, 520), fill=INK, width=8); d.line((0, 1700, OW, 1700), fill=INK, width=8)
    d.rectangle((0, 1440, OW, 1520), fill=(16, 112, 122))
    for x in range(-60, OW, 360):
        d.line((x, 520, x, 1700), fill=(220, 220, 214), width=4)
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    pp.wall_window(ld, lambda p: p, 1.0, 540, 1060, w=360, h=500, state=0.0, sky_t=0)
    drop = seg(t, t0, T["tonne"] + 0.1, "in")
    py = lerp(-400, 900, drop)
    if t > T["tonne"] + 0.1:
        py = 900 + 10 * math.sin((t - T["tonne"]) * 30) * max(0, 1 - (t - T["tonne"]) * 3)
    pp.piano(ld, lambda p: p, 1.0, 540, py, s=1.1, ang=0, rope_top=(540, -200))
    fr.alpha_composite(lay)
    if t > T["tonne"]:
        panel_text(fr, (190, 160, 890, 360), [("HALF A TONNE", 70), ("on every window", 40, (90, 96, 110))], bg=(255, 250, 240))
    return fr, dict(sfx=[(T["tonne"] + 0.1, "thud")])


def panes_card(t):
    t0 = T["backup"]
    fr, d = card_bg("P_wall", Cam(860, 1880, 800), wash=0.5, blur=6)
    spread = seg(t, t0 + 0.2, t0 + 0.8, "back")
    labels = []
    names = [("OUTER", (150, 200, 240)), ("BACKUP", (120, 210, 160)), ("INNER", (230, 230, 220))]
    for j, (nm, col) in enumerate(names):
        cx = 500 + (j - 1) * 210 * spread; cy = 960 + (j - 1) * 110 * spread
        d.ellipse((cx - 210, cy - 300, cx + 210, cy + 300), fill=INK)
        d.ellipse((cx - 196, cy - 286, cx + 196, cy + 286), fill=col)
        if nm == "INNER":
            d.ellipse((cx - 14, cy + 200, cx + 14, cy + 228), fill=INK)          # the breather hole
        labels.append((nm, cx, cy))
    for nm, cx, cy in labels:
        panel_text(fr, (cx - 150, cy + 320, cx + 150, cy + 400), [(nm, 44, (255, 255, 255) if nm == "BACKUP" else INK)],
                   bg=(40, 150, 90) if nm == "BACKUP" else (255, 250, 240))
    if spread > 0.8:
        # the hero's finger pokes the tiny hole
        cx, cy = 500 + 210, 960 + 110
        u = seg(t, t0 + 0.8, t0 + 1.2) - seg(t, t0 + 1.5, t0 + 1.8)
        fx, fy = lerp(cx + 330, cx + 30, u), lerp(cy + 330, cy + 220, u)      # a pointing finger on a sleeve
        sx, sy = OW + 60, cy + 420
        d.line((sx, sy, fx + 70, fy + 40), fill=INK, width=96); d.line((sx, sy, fx + 70, fy + 40), fill=rig.BASE["hoodie"], width=80)
        d.ellipse((fx + 20, fy - 10, fx + 120, fy + 90), fill=INK); d.ellipse((fx + 28, fy - 2, fx + 112, fy + 82), fill=rig.BASE["skin"])
        d.line((fx + 50, fy + 30, fx, fy), fill=INK, width=34); d.line((fx + 50, fy + 30, fx, fy), fill=rig.BASE["skin"], width=22)
    return fr


def shot_panes(t):
    t0 = T["backup"]
    if t < t0 + 0.35:                                   # the window of the piano shot opens into the three panes
        return iris(shot_piano(t)[0], panes_card(t), (t - t0) / 0.35, (540, 1060)), dict(sfx=[(t0 + 0.1, "whoosh")])
    return panes_card(t), {}


# ================================================================== CABIN set (looking down the aisle) ======
# plate P_cabin: seat backs face us (we stand at the back, looking forward). Passengers = the backs of their heads above
# the seat backs (+ hands, hats, mask straps). SEATS: (x, seat-top y, seat width) in world px, near rows first.
SEATS = [(60, 1300, 130), (270, 1258, 300), (440, 1246, 200), (545, 1242, 130), (612, 1240, 90), (652, 1240, 62),
         (1476, 1300, 130), (1300, 1258, 300), (1122, 1246, 200), (1022, 1242, 130), (952, 1240, 90), (912, 1240, 62)]
CWIN = (1310, 1188)          # the broken window in the cabin view (the right wall's second window)


def bin_y(x):
    """The bottom edge of the overhead bins (where the oxygen masks drop from)."""
    return 800 + 0.44 * (x if x < 768 else 1536 - x)


def passenger(lay, cam, x, top, w, st, t, idx, wind=0.0, react=0.0, masked=False, hat=False, cap=210, fc=None, pose=None):
    """A passenger's head and shoulders in profile above the seat back (the rig, clipped at the seat top)."""
    w = min(w, cap)
    sc = 0.78 * w / 200.0
    hole_side = 1 if CWIN[0] > x else -1
    if fc is None:
        fc = (1 if idx % 2 else -1) if react < 0.5 else hole_side
    pl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    lean = wind * 16 * hole_side * fc + (6 * math.sin(t * 8 + idx) * react)
    up = react > 0.5 and idx % 3 != 1
    hf = (150, -250 + 30 * math.sin(t * 9 + idx)) if up else (80, 20)
    hb = (110, -220) if up and idx % 2 else (-30, 30)
    face = "neutral" if react < 0.5 else ("shock", "scared", "surprised", "worried")[idx % 4]
    if masked:
        face = "worried" if idx % 2 else "determined"
    q = base(x=x, y=top - 0.41 * w + 261 * sc, facing=fc, style=st, face=face, look=(1, -0.1) if react > 0.5 else (0.3, 0.1),
             lean=lean, hf=hf, hb=hb, open_f=up, open_b=up, blink=blink(t, idx * 0.37), o2mask=masked)
    if pose:
        q.update(pose)
    J, _ = puppet(pl, cam, q, sc, t)
    if hat:
        hp = rig.world_point(q, sc, J["C"])
        pp.hat(ImageDraw.Draw(pl), cam.T, cam.k, hp[0], hp[1] - 120 * sc, ang=0, s=sc * 1.3)
    clip = cam.T((0, top + 0.06 * w))[1]
    ImageDraw.Draw(pl).rectangle((0, clip, pl.width, pl.height), fill=(0, 0, 0, 0))
    lay.alpha_composite(pl)


def cabin_scene(t, cam, fog=0.0, masks=0.0, react=0.0, wind=0.0, shake=(0, 0), extra=None, masks_on=0.0, hats=False, pre=None):
    fr = bg("P_cabin", cam, shake=shake)
    lay, d = layer()
    k = cam.k
    if pre:
        pre(lay, d, cam)
    order = sorted(range(len(SEATS)), key=lambda i: SEATS[i][2])                   # far (narrow) first
    for i in order:
        x, top, w = SEATS[i]
        if i == 7:                                                                 # leaves the broken window in view
            continue
        r = w * 0.42
        on = masks_on > h01(i, 9)
        passenger(lay, cam, x, top, w, adult_style(i * 3 + 1), t, i, wind=wind, react=react, masked=on, hat=hats and i == 2)
        d = ImageDraw.Draw(lay)
        if masks > 0 and not on:                                                    # the yellow cups drop row by row
            drop = seg(masks, 0.08 * (5 - (i % 6)) * 0.5, 0.35 + 0.08 * (5 - (i % 6)) * 0.5, "out")
            if drop > 0:
                ln = (top - r * 1.6 - bin_y(x)) * drop
                bob = math.sin(drop * 12) * r * 0.3 * (1 - drop) + math.sin(t * 3 + i) * r * 0.08
                pp.mask_hanging(d, cam.T, k, (x - w * 0.15, bin_y(x)), max(1, ln), sway=bob, s=w / 300)
    if extra:
        extra(lay, ImageDraw.Draw(lay), cam)
    flatten(fr, lay)
    if fog > 0:
        fr.alpha_composite(pp.fog_layer(fr.size, fog, t, seed=5))
    return fr


def shot_cabin_blast(t):
    t0, tb = T["both"], T["blasts"]
    cam = cam_keys(t, [(t0, 768, 1350, 1250, "lin"), (tb, 800, 1330, 1150, "io"), (T["cups"], 880, 1300, 1050, "io"),
                       (T["hole"], 1120, 1240, 720, "io"), (T["people"], 1150, 1230, 660, "lin")])
    blast = t >= tb
    sh = shake_xy(t, 18 * max(0, 1 - (t - tb) * 0.5)) if blast else shake_xy(t, 3)

    def win(lay, d, cam):
        cr = seg(t, t0 + 0.3, tb - 0.1, "in")
        pp.wall_window(d, cam.T, cam.k, *CWIN, w=95, h=180, state=1.0 if blast else 0.0, crack=cr * 1.0, frost=1.0 if blast else 0)

    def ex(lay, d, cam):
        if blast:
            debris_stream(tb + 0.15, n=26, seed=7, target=CWIN, src=(250, 1250, 1300, 2300), dur=1.5)(d, cam, t)
            if t < tb + 1.6:                                          # a hat whips off a passenger
                u = seg(t, tb + 0.2, tb + 1.4, "in")
                pp.hat(d, cam.T, cam.k, lerp(440, CWIN[0], u), lerp(1140, CWIN[1], u) - math.sin(u * 3.1) * 220, ang=u * 500, s=0.7 - 0.4 * u)
    fr = cabin_scene(t, cam, fog=0.6 * seg(t, tb, tb + 0.4) * (1 - 0.35 * seg(t, tb + 1.5, T["people"])), react=1.0 if blast else 0.0,
                     wind=1.0 if blast else 0.0, shake=sh, extra=ex, hats=t < tb + 0.2, pre=win)
    if blast:
        danger(fr, t, 0.85 * seg(t, tb, tb + 0.3))
        if h01(int(t * 12), 5) > 0.8:                                      # the cabin lights stutter
            fr.alpha_composite(Image.new("RGBA", fr.size, (0, 0, 10, 90)))
    if blast and t < tb + 0.1:
        fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, 200)))
    return fr, dict(sfx=[(t0 + 0.4, "glass_tick"), (tb, "blowout"), (tb + 0.3, "gasp")])


# ------------------------------------------------------------------ shot 7: "And people? The rush can pull someone partway out."
def live(q):
    """The pose exactly as puppet() draws it (for hand targets)."""
    q = dict(q); q["lean"] = q.get("lean", 0.0) * 1.18
    return q


def shot_pull(t):
    """v2 (fact fix): the rush drags him towards the hole: half out of his seat, the belt bites, the kid grabs his
    hand and hauls. Nobody goes through the window on screen; the badge says it has really happened."""
    t0 = T["people"]
    cam = cam_keys(t, [(t0, 880, 1890, 780, "lin"), (T["rush"], 870, 1880, 720, "io"), (T["pull"], 930, 1860, 640, "io"),
                       (T["happened"], 880, 1880, 760, "io")])
    pull = seg(t, T["rush"], T["pull"] + 0.4, "out")
    jerk = 10 * math.sin(t * 31) * pull
    hero = seat_pose(t, face="scared" if pull < 0.5 else "shock", mouth="grit" if pull > 0.5 else None, look=(-1, 0.1),
                     x=HX + 90 * pull + jerk, y=CUSH - 20 - 60 * pull, lean=-30 * pull, rot=-10 * pull,
                     hf=(lerp(80, 190, pull), lerp(10, -40, pull)), hb=(-60, -40 - 120 * pull), open_f=True, open_b=True,
                     head=-12 * pull)
    Jh = rig.solve(live(hero))
    hand = rig.world_point(live(hero), HERO_S, Jh["Wf"])
    grab = seg(t, T["rush"] + 0.3, T["pull"] + 0.2, "out")
    kx = KX + 140 * grab
    kid = kid_pose(t, facing=1, x=kx, face="scared" if grab < 0.9 else "determined", look=(1, -0.1), lean=lerp(4, -16, grab),
                   open_f=grab < 0.9, open_b=grab < 0.9)
    ks = HERO_S * 0.8
    tgt = to_local(live(kid), ks, hand)
    tgt = (lerp(70, tgt[0], grab), lerp(0, tgt[1], grab))
    kid["hf"] = tgt; kid["hb"] = (tgt[0] - 20, tgt[1] + 14)
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0, frost=1.0, fog=0.32, belt_tight=pull,
                       debris=debris_stream(t0 - 0.2, n=10, seed=11, dur=1.2), shake=shake_xy(t, 6 + 4 * pull))
    danger(fr, t, 0.7)
    return fr, dict(sfx=[(T["rush"], "whoosh"), (T["pull"], "strain")])


def shot_hole(t):
    """'It has happened, and it can be deadly': a tight, darker insert on the open hole, the air still tearing out."""
    t0 = T["happened"]
    cam = cam_keys(t, [(t0, 1150, 1790, 520, "lin"), (T["belt"], 1165, 1780, 440, "lin")])
    hero = seat_pose(t, face="shock", mouth="grit", x=HX + 90, y=CUSH - 80, lean=-30, rot=-10, hb=(-60, -160), hf=(190, -40), open_b=True)
    fr, J = seat_scene(t, cam, hero, None, win_state=1.0, frost=1.0, fog=0.4, belt_tight=1.0,
                       debris=debris_stream(t0 - 0.3, n=12, seed=17, dur=0.9, src=(700, 1100, 1500, 2300)), shake=shake_xy(t, 7))
    danger(fr, t, 1.0)
    u = seg(t, t0 - 0.05, t0 + 0.3, "out")
    panel_text(fr, (150, 140 - 60 * (1 - u), 930, 300 - 60 * (1 - u)), [("IT HAS HAPPENED", 58, (255, 255, 255)),
               ("1990 · 2018", 40, (255, 210, 210))], bg=(40, 30, 40), border=(200, 40, 50))
    return fr, dict(sfx=[(t0, "heartbeat")])


def shot_belt(t):
    t0 = T["belt"]
    fr = bg("P_wall", Cam(800, 2300, 700), blur=6)
    d = ImageDraw.Draw(fr)
    tight = seg(t, t0, t0 + 0.25, "back")
    y = 980 + 20 * (1 - tight)
    d.rectangle((0, y - 70, OW, y + 70), fill=(70, 70, 76))
    d.line((0, y - 70, OW, y - 70), fill=INK, width=8); d.line((0, y + 70, OW, y + 70), fill=INK, width=8)
    d.rounded_rectangle((330, y - 150, 750, y + 150), radius=30, fill=(205, 205, 212), outline=INK, width=10)
    d.rounded_rectangle((390, y - 70, 690, y + 70), radius=16, fill=(170, 170, 180), outline=INK, width=6)
    for j in range(3):                                     # tension marks
        if tight > 0.5:
            d.line((800 + j * 40, y - 120, 860 + j * 40, y - 170), fill=INK, width=8)
    hand = seg(t, t0 + 0.3, t0 + 0.7)
    hx = lerp(OW + 200, 900, hand)
    d.ellipse((hx - 140, y - 260, hx + 140, y - 20), fill=INK)
    d.ellipse((hx - 128, y - 248, hx + 128, y - 32), fill=rig.BASE["skin"])
    d.rectangle((hx - 40, y - 330, OW + 300, y - 200), fill=rig.BASE["hoodie"], outline=INK, width=8)
    panel_text(fr, (230, 1420, 850, 1560), [("SEATBELT ON", 74, (255, 255, 255))], bg=(40, 150, 90))
    return fr, dict(sfx=[(t0, "belt")])


# ------------------------------------------------------------------ shot 8: it's over... the real danger
def o2_bar(fr, level, x=90, y=520):
    d = ImageDraw.Draw(fr)
    panel_text(fr, (x - 40, y - 120, x + 260, y - 30), [("OXYGEN", 44)], bg=(255, 250, 235))
    d.rounded_rectangle((x, y, x + 220, y + 620), radius=30, fill=(40, 40, 46), outline=INK, width=8)
    h = 600 * level
    col = (60, 190, 100) if level > 0.6 else ((240, 180, 40) if level > 0.35 else (220, 50, 50))
    d.rounded_rectangle((x + 14, y + 610 - h, x + 206, y + 610), radius=22, fill=col)


def shot_over(t):
    t0 = T["seconds"]
    cam = cam_keys(t, [(t0, 880, 1880, 800, "lin"), (T["danger"] - 0.15, 890, 1880, 760, "io"), (T["danger"] + 0.1, 880, 2010, 480, "out"),
                       (T["masks"], 885, 2020, 440, "lin")])
    calm = seg(t, t0, T["over"] + 0.4)
    worry = t > T["danger"]
    hero = seat_pose(t, face="worried" if worry else "sad",
                     look=(0.3, -0.4) if not worry else (-0.6, -0.2), lean=lerp(-14, 4, calm), hf=(80, 20), hb=(-20, 30),
                     mouth="O" if worry else None)
    relief = seg(t, T["over"], T["over"] + 0.5) - seg(t, T["danger"] - 0.3, T["danger"])
    kid = kid_pose(t, face="happy" if relief > 0.5 else "worried" if worry else "neutral", look=(1, -0.1) if worry else (0.6, 0.0),
                   facing=1 if worry else -1, lean=-8 * relief)

    def falling(d, cam, tt):                              # napkins drift down as the rush stops
        for i in range(8):
            u = (tt - t0) * 0.5 + h01(i, 31)
            x = 300 + 1000 * h01(i, 32) + 40 * math.sin(tt * 2 + i)
            y = 1300 + (u % 1.0) * 1200
            pp.napkin(d, cam.T, cam.k, x, y, ang=math.sin(tt * 3 + i) * 40, s=0.6, flap=math.sin(tt * 6 + i))
    blur = 0.0 if t < T["theair"] else 4 * seg(t, T["theair"], T["masks"])
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0, frost=1.0, fog=0.32 * (1 - calm) + 0.06, debris=falling,
                       breath=seg(t, T["danger"] - 0.4, T["danger"] + 0.3), blur=blur)
    if t > T["danger"] - 0.2:
        o2_bar(fr, lerp(0.9, 0.15, seg(t, T["danger"], T["masks"], "in")))
    return fr, dict(sfx=[(t0 + 0.2, "hush")])


# ------------------------------------------------------------------ shot 9: masks drop
def shot_masks_wide(t):
    t0 = T["masks"]
    cam = cam_keys(t, [(t0, 768, 1330, 1200, "lin"), (T["under"], 800, 1300, 1000, "io")])

    def ex(lay, d, cam):
        pp.wall_window(d, cam.T, cam.k, *CWIN, w=95, h=180, state=1.0, frost=1.0)
    fr = cabin_scene(t, cam, masks=seg(t, t0 - 0.05, t0 + 1.4, "lin"), react=1.0, fog=0.08, pre=ex,
                     masks_on=seg(t, t0 + 1.0, T["under"] + 0.5) * 1.1)
    return fr, dict(sfx=[(t0 - 0.1, "alarm"), (t0, "masks")])


def shot_masks_close(t):
    t0 = T["under"]
    cam = cam_keys(t, [(t0, 880, 1860, 720, "lin"), (T["pilots"], 870, 1880, 800, "io")])
    on = seg(t, T["think"] - 0.1, T["think"] + 0.5)
    put = t > T["think"] + 0.3
    help_kid = seg(t, T["think"] + 0.9, T["think"] + 1.6)
    reach = (100, -360) if not put else (lerp(120, 260, help_kid), lerp(-60, 0, help_kid))
    hero = seat_pose(t, face="determined" if put else "dizzy",
                     look=(-0.8, -0.3) if not put else (-1, 0.2), hf=(70, 40) if not put else reach, hb=reach if not put else (0, 30),
                     open_f=True, o2mask=put, lean=10 + 10 * help_kid)
    kid = kid_pose(t, face="scared" if help_kid < 0.8 else "happy", look=(0.6, -0.3), o2mask=help_kid >= 0.95, o2tube=False)
    blur = 6 * (1 - on) if t < T["think"] + 0.4 else 0
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0, frost=1.0, masks=1.0, hero_mask=put, kid_mask=help_kid >= 0.95, fog=0.05,
                       blur=blur, breath=0.6 if not put else 0.0)
    if not put:                                            # vision tunnels in
        v = Image.new("L", fr.size, 0)
        ImageDraw.Draw(v).ellipse((-200 + 200 * (1 - on), -200, OW + 200 - 200 * (1 - on), OH + 200), fill=255)
        dark = Image.new("RGBA", fr.size, (10, 10, 20, 255))
        dark.putalpha(ImageChops.invert(v.filter(ImageFilter.GaussianBlur(120))).point(lambda x: int(x * 0.8)))
        fr.alpha_composite(dark)
        left = max(0, 30 - (t - T["masks"]) * 3.5)
        panel_text(fr, (300, 140, 780, 290), [(f"0:{int(left):02d}", 96, (255, 255, 255))], bg=(200, 40, 50))
    else:
        panel_text(fr, (200, 140, 880, 280), [("YOUR MASK FIRST", 64, (255, 255, 255))], bg=(40, 150, 90))
    return fr, dict(sfx=[(T["think"] + 0.3, "mask_on")])


# ------------------------------------------------------------------ shot 10: the cockpit, then the descent
def shot_cockpit(t):
    """The painted flight deck from behind the seats: both pilots' heads above their seat backs, facing the centre."""
    t0 = T["pilots"]
    dive = seg(t, T["headdown"], T["headdown"] + 0.8)
    cam = cam_keys(t, [(t0, 768, 1250, 1350, "lin"), (T["ten"], 768, 1300, 1200, "io")])
    sh = shake_xy(t, 4 + 4 * dive)
    fr = bg("P_cockpit", cam, shake=sh)
    lay, d = layer()
    on = t > t0 + 0.45
    grab = seg(t, t0, t0 + 0.45)
    for who, x, fc, st, ph in (("cap", 300, 1, PILOT, 0.2), ("fo", 1240, -1, COPILOT, 1.1)):
        hand = (lerp(160, 70, grab), lerp(-120, -330, grab)) if not on else (220, -120 + 80 * dive)
        pose = dict(face="determined", look=(1, 0.3 + 0.3 * dive), hf=hand, hb=(200, -100 + 80 * dive), open_f=not on, lean=6 + 10 * dive)
        passenger(lay, cam, x, 1330, 380, st, t, int(ph * 10), masked=on, cap=400, fc=fc, pose=pose)
    flatten(fr, lay)
    if dive > 0:                                                           # nose down: the whole view pitches
        fr = fr.rotate(-4 * dive, resample=Image.BICUBIC, center=(OW / 2, OH / 2))
        z = 1 + 0.08 * dive
        fr = fr.resize((int(OW * z), int(OH * z)), Image.BICUBIC).crop((int(OW * (z - 1) / 2), int(OH * (z - 1) / 2),
                                                                         int(OW * (z - 1) / 2) + OW, int(OH * (z - 1) / 2) + OH))
    alt = int(lerp(35000, 10000, seg(t, T["headdown"], T["ten"] + 0.5, "io")) // 100 * 100)
    panel_text(fr, (250, 330, 830, 520), [("ALTITUDE", 40, (160, 220, 160)), (f"{alt:,} ft", 84, (120, 255, 140))], bg=(16, 22, 18),
               border=(80, 90, 80))
    if int(t * 3) % 2 == 0:                                                   # master warning
        dd = ImageDraw.Draw(fr)
        for cxw in (330, 750):
            dd.ellipse((cxw - 34, 610, cxw + 34, 678), fill=(255, 50, 40), outline=INK, width=5)
            glow = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse((cxw - 110, 534, cxw + 110, 754), fill=(255, 60, 40, 90))
            fr.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    return fr, dict(sfx=[(t0 + 0.1, "chime"), (t0 + 0.45, "mask_on")])


def shot_descent(t):
    t0 = T["ten"]
    cam = Cam(768, 1450, 1500)
    u = seg(t, t0 - 0.2, T["flies"], "lin")

    def ex(lay, d, cam, hp):
        pass
    fr = sky_scene(t, cam, dict(x=760, y=1300 + 200 * u, L=1100, tilt=10, hole=8), scroll=t * 500, down=1400 * u, cloud_y=2000)
    alt = int(lerp(28000, 10000, seg(t, t0 - 0.3, T["breathe"], "out")) // 100 * 100)
    badge(fr, f"{alt:,} FT", x=60, y=140)
    return fr, {}


def shot_breathe(t):
    """'...where you can breathe': back in the row, he lowers the mask and takes a huge breath; the kid copies him."""
    t0 = T["breathe"]
    cam = cam_keys(t, [(t0, 880, 1950, 600, "lin"), (T["flies"], 870, 1930, 680, "io")])
    off = seg(t, t0 + 0.1, t0 + 0.6, "out")
    hero = seat_pose(t, face="joy" if off > 0.6 else "determined", look=(-1, 0.1), hf=(lerp(40, 160, off), lerp(-300, -120, off)),
                     hb=(-60, 20), open_f=True, o2mask=off < 0.4, lean=lerp(8, -10, off), head=lerp(0, -14, off), sy=1 + 0.05 * off)
    kid = kid_pose(t, facing=1, face="joy" if off > 0.6 else "happy", look=(1, -0.2), o2mask=off < 0.7, o2tube=False, lean=-6 * off)
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0, frost=0.6, masks=1.0, hero_mask=True, kid_mask=True, fog=0.03,
                       breath=0.8 * off)
    return fr, dict(sfx=[(t0 + 0.3, "hush")])


# ------------------------------------------------------------------ shot 11: lands safely
def runway_y(x):
    """The painted runway's centre line (world), receding to the left."""
    return 1245 + 0.39 * (x - 264)


def shot_land(t):
    t0 = T["flies"]
    cam = cam_keys(t, [(t0, 768, 1390, 1450, "lin"), (T["sono"], 700, 1380, 1250, "io")])
    fr = bg("P_runway", cam)
    lay, d = layer()
    td = T["lands"] + 0.2
    pp.fire_truck(d, cam.T, cam.k, 230, 1400, s=0.28, t=t, facing=1)          # waiting beside the runway, lights on
    pp.fire_truck(d, cam.T, cam.k, 420, 1440, s=0.3, t=t + 0.3, facing=1)
    if t < td:
        u = seg(t, t0, td, "lin"); x = lerp(1850, 1050, u); h = 420 * (1 - u) ** 1.5
    else:
        u = seg(t, td, T["sono"], "out"); x = lerp(1050, 560, u); h = 0
    yl = runway_y(x); L = 2.2 * (yl - 1100)
    yc = yl - 0.12 * L - h
    T_m = lambda p: cam.T((2 * x - p[0], p[1]))                                # mirrored: nose to the left, down the runway
    pp.airliner(d, T_m, cam.k, x=x, y=yc, L=L, tilt=4 * min(1, h / 200), gear=True, hole=8)
    if t >= td and t < td + 1.4:                                             # tyre smoke puffs at the wheels
        v = t - td
        for j in range(5):
            c = cam.T((x + 0.1 * L + 120 * v * (1 + j * 0.3), yl - 20 - 30 * j * v)); r = (30 + 90 * v) * cam.k * L / 1000
            d.ellipse((c[0] - r, c[1] - r * 0.6, c[0] + r, c[1] + r * 0.6), fill=(235, 235, 235))
    flatten(fr, lay, tint=(1.0, 0.97, 0.92))
    return fr, dict(sfx=[(td, "touchdown")])


RUNWAY_Y = 2250
ST_X, ST_TOP, ST_BOT = 1150, 1650, 2550                    # the airstairs: top (door) right, foot left


def stair_y(x):
    w = (ST_BOT - ST_TOP) * 0.9
    return ST_BOT - max(0, min(1, (x - (ST_X - w)) / w)) * (ST_BOT - ST_TOP)


# ------------------------------------------------------------------ shot 12: blanket on the stairs
def shot_stairs(t):
    t0 = T["sono"]
    cam = cam_keys(t, [(t0, 860, 1900, 1300, "lin"), (T["story"] - 0.05, 700, 2050, 1200, "io")])
    step0 = seg(t, t0, T["story"], "lin")
    hx0 = lerp(1080, 560, step0)
    hy0 = stair_y(hx0) - 186
    cu = seg(t, T["just"] - 0.15, T["just"] + 0.2, "out")
    if cu > 0:
        cam = Cam(lerp(cam.cx, hx0 - 40, cu), lerp(cam.cy, hy0 - 160, cu), lerp(cam.vw, 620, cu))
    fr = bg("P_runway", cam, blur=5 + 4 * cu)
    lay, d = layer()
    pp.airliner(d, cam.T, cam.k, x=300, y=1480, L=2600, gear=False)
    pp._poly(d, cam.T, [(ST_X - 40, ST_TOP - 330), (ST_X + 130, ST_TOP - 330), (ST_X + 130, ST_TOP), (ST_X - 40, ST_TOP)], (40, 44, 56), cam.k)
    pp.airstairs(d, cam.T, cam.k, ST_X, ST_TOP, ST_BOT)
    step = seg(t, t0, T["story"], "lin")
    s = 1.0
    hx = lerp(1080, 560, step)
    ph = (t - t0) * 2 * math.pi / 0.9
    f1 = 40 * math.sin(ph)
    hy = stair_y(hx) - 186 * s - 8 * abs(math.cos(ph))
    shiver = 7 * math.sin(t * 45) if t > T["just"] else 0
    hero = base(x=hx + shiver, y=hy, facing=-1, face="smug" if t < T["just"] else "annoyed", look=(1, 0.1),
                ff=(f1, 150 + 1.11 * f1), fb=(-f1, 150 - 1.11 * f1), hf=(90, -40), hb=(40, -20), blink=blink(t, 0.4),
                style=HERO_WILD, lean=4)
    neck = rig.world_point(hero, s, rig.solve(hero)["N"])
    pp.blanket(d, cam.T, cam.k, neck, s=s, t=t, part="back", facing=-1)
    J, _ = puppet(lay, cam, hero, s, t)
    d = ImageDraw.Draw(lay)
    pp.blanket(d, cam.T, cam.k, neck, s=s, t=t, part="front", facing=-1)
    hp = rig.world_point(hero, s, J["Wf"])
    pp.cup(d, cam.T, cam.k, hp[0] - 20, hp[1] - 30, s=0.5)
    flatten(fr, lay)
    if T["buckled"] - 0.1 < t < T["just"] - 0.15:
        u = seg(t, T["buckled"] - 0.1, T["buckled"] + 0.3, "back")
        panel_text(fr, (150, 150 - 60 * (1 - u), 930, 300 - 60 * (1 - u)), [("BUCKLED IN?", 64, (255, 255, 255)), ("very unlikely", 44, (210, 235, 255))],
                   bg=(40, 110, 200))
    return fr, {}


# ------------------------------------------------------------------ shot 13: the great story + end card
def shot_story(t):
    t0 = T["story"] - 0.05
    cam = cam_keys(t, [(t0, 768, 1900, 1400, "lin"), (DUR, 768, 1880, 1300, "io")])
    fr = bg("P_terminal", cam)
    lay, d = layer()
    ff, fb, bob, sw, sp = walk(t)                                               # a traveller passes behind, case in tow
    px = 1500 - (t - t0) * sp * 0.5
    trav = base(x=px, y=2150 - rig.HIP_H * 0.5 + bob * 0.5, facing=-1, style=adult_style(9), ff=ff, fb=fb, hb=(-80, 60),
                hf=(40 * sw, 30), face="neutral", look=(1, 0), blink=blink(t, 0.9))
    puppet(lay, cam, trav, 0.5, t)
    hb_w = rig.world_point(live(trav), 0.5, rig.solve(live(trav))["Wb"])
    dd = ImageDraw.Draw(lay)
    pp._poly(dd, cam.T, [(hb_w[0] + 10, hb_w[1] + 20), (hb_w[0] + 90, hb_w[1] + 20), (hb_w[0] + 90, 2150), (hb_w[0] + 10, 2150)], (80, 90, 140), cam.k)
    g = math.sin((t - t0) * 5)
    hero = base(x=900, y=2380 - rig.HIP_H * 1.0, facing=-1, face="happy" if g > 0 else "joy", look=(-1, -0.1),
                hf=(160, -240 - 60 * g), hb=(120, -180 + 60 * g), open_f=True, open_b=True, blink=blink(t, 0.4),
                style=HERO_WILD)
    neck = rig.world_point(hero, 1.0, rig.solve(hero)["N"])
    pp.blanket(d, cam.T, cam.k, neck, t=t, part="back", facing=-1)
    J, _ = puppet(lay, cam, hero, 1.0, t)
    d = ImageDraw.Draw(lay)
    pp.blanket(d, cam.T, cam.k, neck, t=t, part="front", facing=-1)
    for i, x in enumerate((260, 470, 620)):
        late = (t - t0) > 0.5 + 0.35 * i
        q = base(x=x, y=2420 - rig.HIP_H * (0.8 if i != 1 else 0.6), facing=1, style=adult_style(i + 3) if i != 1 else kid_style(),
                 face=("surprised", "joy", "shock")[i] if late else "happy", look=(1, -0.2), lean=10 + (8 if late and i == 2 else 0),
                 blink=blink(t, i * 0.5), hf=(120, -230) if late and i == 1 else (46, 30), open_f=late and i == 1)
        if late and i == 1:
            q["y"] -= 40 * abs(math.sin((t - t0) * 9))                          # the kid bounces
        puppet(lay, cam, q, 0.8 if i != 1 else 0.6, t)
    flatten(fr, lay)
    if t > T["end"] + 0.6:
        u = seg(t, T["end"] + 0.6, T["end"] + 1.1, "back")
        panel_text(fr, (120, 1300 - 80 * u, 960, 1560 - 80 * u), [("SEATBELT ON", 70, (40, 110, 200)), ("YOUR MASK FIRST", 70, (40, 150, 90))],
                   bg=(255, 250, 240))
    return fr, {}


# ------------------------------------------------------------------ the edit
SHOTS = [
    (0, shot_open), (T["would"], shot_hollywood), (T["twist"], shot_pushes), (T["cabin"], shot_balloon),
    (T["every"], shot_piano), (T["backup"], shot_panes), (T["both"], shot_cabin_blast),
    (T["people"], shot_pull), (T["happened"], shot_hole), (T["belt"], shot_belt), (T["seconds"], shot_over), (T["masks"], shot_masks_wide),
    (T["under"], shot_masks_close), (T["pilots"], shot_cockpit), (T["ten"], shot_descent), (T["breathe"], shot_breathe), (T["flies"], shot_land),
    (T["sono"], shot_stairs), (T["story"] - 0.05, shot_story),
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
    img = Image.blend(img, Image.composite(img, Image.new("RGB", img.size, (14, 14, 20)), GRAIN[1]), 0.35)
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
        for dt in (0.05, 0.5, 1.0, 2.0):
            r = fn(min(end - 0.01, start + dt))
            info = r[1] if isinstance(r, tuple) else {}
            for (ts, kind) in info.get("sfx", []):
                if start <= ts < end:
                    ev.append((round(ts, 3), kind))
    return sorted(set(ev))


SFX_MAP = {"creak": [("hum", {"dur": 2.0, "gain": 0.6})], "glass_tick": [("glass", {"gain": 0.35})],
           "blowout": [("boom", {"gain": 1.0}), ("glass", {"gain": 1.0}), ("whoosh", {})],
           "scratch": [("scratch", {})], "rewind": [("whoosh", {})], "whoosh": [("whoosh", {})], "inflate": [("inflate", {})],
           "thud": [("thud", {"strength": 1.0})], "belt": [("click", {}), ("latch", {})], "hush": [("breath", {"gain": 1.2})],
           "masks": [("masks", {})], "mask_on": [("breath", {"gain": 1.0})], "chime": [("chime", {})],
           "touchdown": [("touchdown", {})], "gasp": [("gasp", {})], "strain": [("thud", {"strength": 0.6}), ("whoosh", {})],
           "heartbeat": [("heartbeat", {})], "alarm": [("chime", {})]}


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
    beds = [[0, "cabin"], [T["breaks"], "gale"], [T["twist"], "none"], [T["cabin"], "high_wind"], [T["both"], "cabin"],
            [T["blasts"], "gale"], [T["seconds"], "cold_cabin"], [T["pilots"], "cockpit"],
            [T["ten"], "high_wind"], [T["flies"], "none"], [T["sono"], "apron"], [T["story"] - 0.05, "terminal"]]
    (OUT / "board.json").write_text(json.dumps({"duration": round(DUR, 3), "storm": 0, "beds": beds,
                                                "music": {"bpm": 92, "cues": [[0, "mystery"], [T["breaks"], "hit"], [T["twist"], "playful"],
                                                                              [T["both"], "tense"], [T["seconds"], "mystery"], [T["masks"], "tense"],
                                                                              [T["flies"], "playful"], [T["end"] + 0.4, "stop"]]}}))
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
    run(sys.executable, ROOT / "studio/director/finish.py", OUT / "pic_sfx.mp4", VOICE / "vo.mp3", OUT / "plane_window.mp4",
        "--music", OUT / "music.wav", "--music-gain", "0.16")
    # Channel 2 standard (user 2026-12-07): the like + subscribe overlay, composited last over the finished video
    run(sys.executable, ROOT / "channel2/overlay/subscribe.py", OUT / "plane_window.mp4", OUT / "plane_window_sub.mp4", "--start", "1.0")
    os.replace(OUT / "plane_window_sub.mp4", OUT / "plane_window.mp4")
    print("done", OUT / "plane_window.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
