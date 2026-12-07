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
from actions import STAND, keyed, ease, blink                       # noqa: E402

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
    backup=at("with a backup"), both=at("If both fail"), blasts=at("blasts out"), cups=at("Cups and napkins"),
    hole=at("at the hole"), wont=at("You won't fit"), but=at("But the rush"), pull=at("pull you"),
    belt=at("Seatbelt on"), seconds=at("In seconds"), over=at("it's over"), danger=at("The real danger"),
    theair=at("The air", after=at("The real danger") + 0.5), masks=at("Masks drop"), uphere=at("Up here"),
    under=at("under half a minute"), think=at("think straight"), pilots=at("The pilots"), headdown=at("head down fast"),
    ten=at("ten thousand feet"), breathe=at("breathe"), flies=at("The plane flies"), lands=at("lands safely"),
    sono=at("So no"), sucked2=at("sucked out", after=at("So no")), just=at("Just a cold"), story=at("great story"),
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


def bg(name, cam, blur=0.0, shake=(0, 0)):
    c = clamp_cam(Cam(cam.cx + shake[0], cam.cy + shake[1], cam.vw))
    im = plate(name).resize((OW, OH), Image.BILINEAR, box=(c.x0, c.y0, c.x0 + c.vw, c.y0 + c.vh))
    return (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).convert("RGBA")


def layer():
    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


def flatten(frame, lay, tint=(0.99, 0.96, 0.92)):
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()
    small = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                 b.point(lambda v: int(v * tint[2])), a))
    frame.alpha_composite(small)
    return frame


def puppet(lay, cam, p, s, t):
    return rig.draw(lay, p, cam.T, s, cam.k, t)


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
KX = 470                     # kid neighbour (aisle side, nearer the camera)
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


def seat_scene(t, cam, hero, kid=None, win_state=0.0, crack=0.0, masks=0.0, hero_mask=False, kid_mask=False,
               debris=None, fog=0.0, frost=0.0, belt_tight=0.0, shake=(0, 0), extra=None, breath=0.0, blur=0.0):
    """The window-seat set at time t: wall plate, bins + masks, window, seats, kid, hero, flying things, fog."""
    fr = bg("P_wall", cam, blur=blur, shake=shake)
    lay, d = layer()
    k = cam.k
    pp.wall_window(d, cam.T, k, *WIN, w=200, h=280, state=win_state, crack=crack, sky_t=t, frost=frost)
    pp.overhead_bin(d, cam.T, k, 200, 1500, 1240, open_panel=min(1, masks * 3), mask_drop=0 if hero_mask else masks,
                    mask_x=HX - 60, sway=12 * math.sin(t * 3))
    if kid is not None and masks > 0 and not kid_mask:
        pp.overhead_bin(d, cam.T, k, 200, 200, 1240, open_panel=min(1, masks * 3), mask_drop=masks, mask_x=KX - 40,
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
    tb = T["breaks"]
    cam = cam_keys(t, [(0, 820, 1880, 1250, "lin"), (tb - 0.1, 900, 1840, 1050, "io"), (tb + 0.4, 960, 1820, 1150, "out")])
    burst = t >= tb
    sh = shake_xy(t, 14 * max(0, 1 - (t - tb) * 0.8)) if burst else (0, 0)
    sip = seg(t, 0.2, 1.0) - seg(t, 1.4, 2.0)
    look = (1, -0.1) if t > 1.9 else (0.3, 0.1)
    face = "neutral" if t < 1.9 else ("thinking" if t < tb else "shock")
    hero = seat_pose(t, face=face, look=look, hf=(lerp(80, 120, sip), lerp(10, -210, sip)) if not burst else (60, -260),
                     hb=(-30, 30) if not burst else (-90, -230), open_f=burst, open_b=burst,
                     lean=6 if not burst else -16, x=HX if not burst else HX + 30 * seg(t, tb, tb + 0.3))
    kid = kid_pose(t, face="happy" if not burst else "shock", look=(0.4, 0.2) if not burst else (-1, -0.3))

    def cupd(d, cam, tt):
        if not burst:
            hp = rig.world_point(hero, HERO_S, (hero["hf"][0] + 40, hero["hf"][1]))
            pp.cup(d, cam.T, cam.k, hp[0] - 20, hp[1] - 30, s=0.9)
        debris_stream(tb, n=10, seed=3, dur=1.1)(d, cam, tt)
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0 if burst else 0.0, crack=seg(t, 0.4, tb - 0.1, "in") * 1.0,
                       debris=cupd, fog=0.55 * seg(t, tb, tb + 0.3) * (1 - 0.3 * seg(t, tb + 0.5, tb + 1.5)), shake=sh)
    if burst and t < tb + 0.12:
        fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, 190)))
    badge(fr, "35,000 FT", x=60, y=140)
    return fr, dict(sfx=[(0.5, "creak"), (1.9, "glass_tick"), (tb, "blowout")])


# ------------------------------------------------------------------ shot 2: Hollywood freeze ("Would you get sucked out?")
def shot_hollywood(t):
    t0 = T["would"]
    cam = Cam(960, 1800, 1150)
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


def card_bg():
    fr = Image.new("RGBA", (OW, OH), CARD + (255,))
    d = ImageDraw.Draw(fr)
    for i in range(0, OW, 60):                          # faint blueprint grid
        d.line((i, 0, i, OH), fill=(236, 224, 200), width=2)
    for j in range(0, OH, 60):
        d.line((0, j, OW, j), fill=(236, 224, 200), width=2)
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


def shot_pushes(t):
    t0 = T["twist"]
    if t < t0 + 0.35:                                   # rewind wipe: scanlines over the burst
        fr, _ = seat_scene(t, Cam(960, 1800, 1150), seat_pose(t), None, win_state=0.0)
        d = ImageDraw.Draw(fr)
        for j in range(0, OH, 12):
            d.line((0, j + int(t * 900) % 12, OW, j + int(t * 900) % 12), fill=(255, 255, 255, 60), width=3)
        panel_text(fr, (720, 120, 1020, 230), [("<< REWIND", 44)], bg=(255, 255, 255))
        return fr, dict(sfx=[(t0, "rewind")])
    fr, d = card_bg()
    cx, cy, R = 600, 1000, 300
    d.ellipse((cx - R - 16, cy - R - 16, cx + R + 16, cy + R + 16), fill=INK)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(232, 240, 246))
    d.rectangle((cx - R + 40, cy + 120, cx + R - 40, cy + 150), fill=(170, 160, 150))     # cabin floor
    push = seg(t, T["pushes"] - 0.1, T["pushes"] + 0.8)
    gap = (cx + R, cy - 60)
    if push > 0:
        d.ellipse((gap[0] - 40, gap[1] - 60, gap[0] + 40, gap[1] + 60), fill=CARD)
    air_dots(d, cx, cy, R, 120, t, True, 3, push, gap)
    air_dots(d, cx, cy, R, 26, t, False, 9)
    if t < T["pushes"]:                                 # the myth: SUCK arrows pointing in, crossed out
        arrow(d, (cx + R + 170, cy - 60), (cx + R + 20, cy - 60), (200, 60, 60))
        panel_text(fr, (cx + R - 150, cy - 230, cx + R + 160, cy - 140), [("SUCK?", 50, (200, 60, 60))], bg=(255, 250, 240))
        if t > T["doesnt"] + 0.3:
            d.line((cx + R - 10, cy - 200, cx + R + 160, cy + 60), fill=(200, 30, 40), width=22)
            d.line((cx + R - 10, cy + 60, cx + R + 160, cy - 200), fill=(200, 30, 40), width=22)
    else:
        for j in range(3):
            arrow(d, (cx + R - 60, cy - 120 + j * 60), (cx + R + 40 + 90 * push, cy - 160 + j * 80), (40, 150, 90), w=20)
        panel_text(fr, (160, 1560, 920, 1690), [("IT PUSHES", 76, (255, 255, 255))], bg=(40, 150, 90))
    panel_text(fr, (140, 170, 940, 300), [("AIR DOESN'T SUCK...", 60)], bg=(255, 250, 240))
    # the hero pops up from the bottom and shoves the crowd of air
    hp = seg(t, t0 + 0.4, t0 + 0.9, "back")
    hero = base(x=150, y=lerp(OH + 300, 1330, hp), facing=1, face="determined" if push == 0 else "happy", style=HERO_ST,
                hf=(200, -130 - 30 * push), hb=(180, -90), open_f=True, open_b=True, lean=10, blink=blink(t, 0.3),
                look=(1, -0.3))
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    rig.draw(lay, hero, lambda w: w, 0.72, 1.0, t)
    fr.alpha_composite(lay)
    return fr, dict(sfx=[(T["pushes"], "whoosh")])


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
    if t > T["balloon"] - 0.2:
        badge(fr, "CABIN", "feels like 8,000 ft", x=90, y=420, col=(220, 240, 255))
    if t > T["outside"]:
        u = seg(t, T["outside"], T["outside"] + 0.4, "back")
        panel_text(fr, (560, 1250 - 80 * u, 1010, 1470 - 80 * u), [("OUTSIDE", 56), ("35,000 ft", 46, (90, 96, 110)), ("−54 °C", 64, (40, 110, 200))],
                   bg=(235, 245, 255))
    if t > T["thinner"] - 0.3:
        panel_text(fr, (180, 1640, 900, 1760), [("AIR 3× THINNER", 60, (255, 255, 255))], bg=(40, 110, 200))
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
        panel_text(fr, (330, 1750, 750, 1860), [("IT HOLDS!", 60, (255, 255, 255))], bg=(40, 150, 90))
    return fr, dict(sfx=[(T["tonne"] + 0.1, "thud")])


def shot_panes(t):
    t0 = T["backup"]
    fr, d = card_bg()
    panel_text(fr, (140, 170, 940, 300), [("EVERY WINDOW", 64)], bg=(255, 250, 240))
    spread = seg(t, t0, t0 + 0.6, "back")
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
        panel_text(fr, (130, 1580, 950, 1720), [("EITHER PANE HOLDS ALONE", 52, (255, 255, 255))], bg=(40, 110, 200))
        # the hero's finger pokes the tiny hole
        cx, cy = 500 + 210, 960 + 110
        u = seg(t, t0 + 0.8, t0 + 1.2) - seg(t, t0 + 1.5, t0 + 1.8)
        fx, fy = lerp(cx + 330, cx + 30, u), lerp(cy + 330, cy + 220, u)      # a pointing finger on a sleeve
        sx, sy = OW + 60, cy + 420
        d.line((sx, sy, fx + 70, fy + 40), fill=INK, width=96); d.line((sx, sy, fx + 70, fy + 40), fill=rig.BASE["hoodie"], width=80)
        d.ellipse((fx + 20, fy - 10, fx + 120, fy + 90), fill=INK); d.ellipse((fx + 28, fy - 2, fx + 112, fy + 82), fill=rig.BASE["skin"])
        d.line((fx + 50, fy + 30, fx, fy), fill=INK, width=34); d.line((fx + 50, fy + 30, fx, fy), fill=rig.BASE["skin"], width=22)
        if u > 0.9:
            panel_text(fr, (cx - 380, cy + 420, cx - 80, cy + 510), [("(that's normal!)", 34)], bg=(255, 250, 240))
    return fr, dict(sfx=[(t0 + 0.1, "whoosh")])


# ================================================================== CABIN set (the aisle) ===================
# plate P_cabin: the aisle seen from the front. Passengers sit in code-drawn seat rows laid over the plate.
VP = (768, 1250)             # vanishing point of the aisle (world, plate at 2x)
ROWS = [  # (depth 0 = nearest .. 1 = far)
    0.0, 0.22, 0.42, 0.6, 0.75,
]


def row_geo(z):
    """Screen-world geometry of a seat row at depth z: scale, floor y, left/right block centres."""
    s = lerp(1.0, 0.32, z)
    floor = lerp(2700, 1560, z)
    half = lerp(560, 190, z)
    return s, floor, VP[0] - half, VP[0] + half


def cabin_people(i, side):
    return adult_style(i * 2 + side)


def cabin_scene(t, cam, blast=0.0, fog=0.0, masks=0.0, react=0.0, wind=0.0, shake=(0, 0), hole_row=1, extra=None, masks_on=0.0):
    fr = bg("P_cabin", cam, shake=shake)
    lay, d = layer()
    k = cam.k
    for ri in range(len(ROWS) - 1, -1, -1):
        z = ROWS[ri]
        s, floor, lx, rx = row_geo(z)
        for side, cx in ((0, lx), (1, rx)):
            # seat back (facing us) with headrest cover
            w = 300 * s
            d.rounded_rectangle((*cam.T((cx - w, floor - 560 * s)), *cam.T((cx + w, floor - 120 * s))), radius=40 * s * k,
                                fill=pp.SEAT, outline=INK, width=max(1, int(5 * s * k)))
            for j in (-1, 1):
                hx = cx + j * w * 0.5
                d.rounded_rectangle((*cam.T((hx - w * 0.38, floor - 560 * s)), *cam.T((hx + w * 0.38, floor - 470 * s))), radius=14 * s * k,
                                    fill=(240, 240, 236), outline=INK, width=max(1, int(3 * s * k)))
            # two passengers per block, seen from the front (3/4 puppets), reacting
            for j in (-1, 1):
                idx = ri * 4 + side * 2 + (j + 1) // 2
                if (ri, side, j) in ((0, 1, 1),):           # the hero's seat is near-right, window side
                    continue
                px = cx + j * w * 0.5
                fc = -1 if px > VP[0] else 1
                lean = wind * (12 + 6 * h01(idx, 2)) * (1 if (WIN_ROW_SIDE == 1) else -1)
                face = "neutral" if react < 0.5 else ("shock", "scared", "surprised", "worried")[idx % 4]
                hands = (90, -60) if react < 0.5 else ((150, -230) if idx % 3 == 0 else (60, 40))
                q = base(x=px, y=floor - 330 * s, facing=fc, style=cabin_people(idx, side), face=face,
                         look=(0.8 * fc, 0.1) if react < 0.5 else (1 if WIN_ROW_SIDE else -1, -0.1), lean=lean,
                         hf=hands, hb=(-40, 40), open_f=react > 0.5, blink=blink(t, idx * 0.37), o2mask=masks_on > h01(idx, 9))
                puppet(lay, cam, q, 0.62 * s, t)
                d = ImageDraw.Draw(lay)
                if masks > 0 and masks_on <= h01(idx, 9):
                    top = (px, floor - 1020 * s)
                    drop = seg(masks, 0.05 + 0.6 * (1 - z) * 0.5, 0.45 + 0.6 * (1 - z) * 0.5, "out")
                    if drop > 0:
                        pp.mask_hanging(d, cam.T, k, top, 420 * s * drop, sway=10 * math.sin(t * 3 + idx) * s, s=s)
        # this row's seat cushions / armrests in front of the passengers' legs
        for cx in (lx, rx):
            w = 300 * s
            d.rounded_rectangle((*cam.T((cx - w, floor - 350 * s)), *cam.T((cx + w, floor - 40 * s))), radius=30 * s * k,
                                fill=pp.SEAT_DK, outline=INK, width=max(1, int(4 * s * k)))
    if extra:
        extra(lay, ImageDraw.Draw(lay), cam)
    flatten(fr, lay)
    if fog > 0:
        fr.alpha_composite(pp.fog_layer(fr.size, fog, t, seed=5))
    return fr


WIN_ROW_SIDE = 1             # the broken window is on the right wall, nearest row
CWIN = (1420, 1900)          # the broken window in the cabin view (world)


def shot_cabin_blast(t):
    t0, tb = T["both"], T["blasts"]
    cam = cam_keys(t, [(t0, 768, 1700, 1536, "lin"), (tb, 800, 1720, 1450, "io"), (T["cups"], 820, 1760, 1400, "io"),
                       (T["wont"], 860, 1780, 1300, "io")])
    blast = t >= tb
    sh = shake_xy(t, 18 * max(0, 1 - (t - tb) * 0.5)) if blast else shake_xy(t, 3)

    def ex(lay, d, cam):
        cr = seg(t, t0 + 0.3, tb - 0.1, "in")
        pp.wall_window(d, cam.T, cam.k, *CWIN, w=150, h=210, state=1.0 if blast else 0.0, crack=cr * 1.0, frost=1.0 if blast else 0)
        if blast:
            debris_stream(T["cups"] - 0.4, n=22, seed=7, target=CWIN, src=(200, 1400, 1500, 2500), dur=1.4)(d, cam, t)
            if t < T["cups"] + 2.5:                                   # a hat whips off a passenger
                u = seg(t, tb + 0.2, tb + 1.2, "in")
                pp.hat(d, cam.T, cam.k, lerp(500, CWIN[0], u), lerp(1500, CWIN[1], u) - math.sin(u * 3.1) * 200, ang=u * 500, s=0.8 - 0.4 * u)
    fr = cabin_scene(t, cam, fog=0.6 * seg(t, tb, tb + 0.4) * (1 - 0.35 * seg(t, tb + 1.5, T["wont"])), react=1.0 if blast else 0.0,
                     wind=1.0 if blast else 0.0, shake=sh, extra=ex)
    if blast and t < tb + 0.1:
        fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, 200)))
    return fr, dict(sfx=[(t0 + 0.4, "glass_tick"), (tb, "blowout")])


# ------------------------------------------------------------------ shot 7: you won't fit, the rush, the belt
def shot_size(t):
    fr, d = card_bg()
    panel_text(fr, (140, 170, 940, 300), [("WILL YOU FIT?", 64)], bg=(255, 250, 240))
    # the window outline at the same scale as the hero's silhouette
    wx, wy = 330, 1000
    d.ellipse((wx - 130, wy - 180, wx + 130, wy + 180), outline=INK, width=12)
    panel_text(fr, (wx - 160, wy + 210, wx + 160, wy + 290), [("window", 40)], bg=None)
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    hero = base(x=720, y=1360 - rig.HIP_H * 1.3, facing=-1, face="neutral", blink=0, style=HERO_ST)
    rig.draw(lay, hero, lambda w: w, 1.3, 1.0, t)
    a = lay.split()[3]
    sil = Image.new("RGBA", (OW, OH), (40, 50, 70, 255)); sil.putalpha(a.point(lambda v: int(v * 0.85)))
    fr.alpha_composite(sil)
    if t > T["wont"] + 0.5:
        d = ImageDraw.Draw(fr)
        d.line((520, 700, 920, 1400), fill=(200, 30, 40), width=26)
        d.line((520, 1400, 920, 700), fill=(200, 30, 40), width=26)
    return fr, {}


def shot_pull(t):
    t0 = T["but"]
    cam = cam_keys(t, [(t0, 940, 1840, 1100, "lin"), (T["belt"], 1000, 1840, 1000, "io")])
    pull = seg(t, T["pull"] - 0.2, T["pull"] + 0.5, "out")
    hero = seat_pose(t, face="scared" if pull > 0.3 else "shock", look=(-1, 0.2), x=HX + 70 * pull + 6 * math.sin(t * 30) * pull,
                     lean=-24 * pull, rot=-8 * pull, hf=(150, 60), hb=(60, 70), open_f=False, open_b=False, mouth="grit" if pull > 0.5 else None)
    kid = kid_pose(t, face="scared", look=(-1, -0.2), hf=(120, 60), hb=(40, 50), lean=-10 * pull)
    fr, J = seat_scene(t, cam, hero, kid, win_state=1.0, frost=1.0, fog=0.3, belt_tight=pull,
                       debris=debris_stream(t0 - 0.2, n=8, seed=11, dur=1.3), shake=shake_xy(t, 6))
    return fr, dict(sfx=[(T["pull"], "whoosh")])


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
    cam = cam_keys(t, [(t0, 900, 1820, 1200, "lin"), (T["danger"], 920, 1820, 1050, "io"), (T["masks"], 960, 1800, 950, "io")])
    calm = seg(t, t0, T["over"] + 0.4)
    worry = t > T["danger"]
    hero = seat_pose(t, face="worried" if worry else "sad",
                     look=(0.3, -0.4) if not worry else (-0.6, -0.2), lean=lerp(-14, 4, calm), hf=(80, 20), hb=(-20, 30),
                     mouth="O" if worry else None)
    kid = kid_pose(t, face="neutral", look=(0.6, 0.0))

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
    cam = cam_keys(t, [(t0, 768, 1600, 1536, "lin"), (T["under"], 768, 1500, 1350, "io")])

    def ex(lay, d, cam):
        pp.wall_window(d, cam.T, cam.k, *CWIN, w=150, h=210, state=1.0, frost=1.0)
    fr = cabin_scene(t, cam, masks=seg(t, t0 - 0.05, t0 + 1.4, "lin"), react=1.0, fog=0.08, extra=ex,
                     masks_on=seg(t, t0 + 1.0, T["under"] + 0.5) * 1.1)
    return fr, dict(sfx=[(t0, "masks")])


def shot_masks_close(t):
    t0 = T["under"]
    cam = cam_keys(t, [(t0, 900, 1760, 1000, "lin"), (T["pilots"], 860, 1800, 1150, "io")])
    on = seg(t, T["think"] - 0.1, T["think"] + 0.5)
    put = t > T["think"] + 0.3
    help_kid = seg(t, T["think"] + 0.9, T["think"] + 1.6)
    reach = (110, -320) if not put else (lerp(40, 260, help_kid), lerp(-200, -80, help_kid))
    hero = seat_pose(t, face="determined" if put else "dizzy",
                     look=(-0.8, -0.3) if not put else (-1, 0.2), hf=reach, hb=(60, -120) if not put else (0, 30),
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
        panel_text(fr, (180, 1580, 900, 1700), [("15-30 s TO ACT", 58)], bg=(255, 250, 235))
    else:
        panel_text(fr, (200, 140, 880, 280), [("YOUR MASK FIRST", 64, (255, 255, 255))], bg=(40, 150, 90))
    return fr, dict(sfx=[(T["think"] + 0.3, "mask_on")])


# ------------------------------------------------------------------ shot 10: the cockpit, then the descent
def pilot_seated(x, floor, s, style, t, **kw):
    q = base(x=x, y=floor - 195 * s / 1.15, facing=1, rot=-2, lean=6, ff=(118, 150), fb=(104, 154), style=style, face="determined")
    q.update(kw)
    return q


def shot_cockpit(t):
    t0 = T["pilots"]
    cam = cam_keys(t, [(t0, 860, 2020, 1150, "lin"), (T["ten"], 900, 2060, 1000, "io")])
    sh = shake_xy(t, 4)
    fr = bg("P_cockpit", cam, shake=sh, blur=2)
    lay, d = layer()
    k = cam.k
    on = t > t0 + 0.4
    dive = seg(t, T["headdown"], T["headdown"] + 0.8)
    grab = seg(t, t0, t0 + 0.4)                                    # the quick-don mask: up from the side, onto the face
    # the far pilot (first officer), then the near one (captain), each in a side-view seat with a yoke
    for who, x, floor, sc, st, ph in (("fo", 980, 2330, 0.9, COPILOT, 1.1), ("cap", 560, 2470, 1.08, PILOT, 0.2)):
        pp.seat_side(d, cam.T, k, x - 40 * sc, floor, facing=1, part="back")
        yoke_x = x + 270 * sc
        d.line([cam.T((yoke_x + 20 * sc, floor)), cam.T((yoke_x, floor - 330 * sc + 60 * dive * sc))], fill=(60, 60, 68), width=max(2, int(26 * sc * k)))
        hand = (230, -80 + 50 * dive) if on else (lerp(120, 40, grab), lerp(-60, -330, grab))
        q = pilot_seated(x, floor, sc, st, t, look=(1, 0.25 + 0.2 * dive), hf=hand, hb=(220, -70 + 50 * dive), lean=8 + 8 * dive,
                         o2mask=on, o2tube=False, blink=blink(t, ph), open_f=not on)
        puppet(lay, cam, q, sc, t)
        d = ImageDraw.Draw(lay)
        h = cam.T((yoke_x, floor - 330 * sc + 60 * dive * sc)); r = 40 * sc * k
        d.rounded_rectangle((h[0] - r * 0.4, h[1] - r, h[0] + r * 0.4, h[1] + r), radius=r * 0.3, fill=(40, 40, 46), outline=INK,
                            width=max(1, int(4 * k)))
        pp.seat_side(d, cam.T, k, x - 40 * sc, floor, facing=1, part="front")
    # the instrument panel ahead of them
    pp._poly(d, cam.T, [(1240, 1700), (1700, 1640), (1700, 2700), (1300, 2700)], (44, 46, 54), k)
    for j, yy in enumerate((1780, 1980, 2180)):
        c = (60, 160, 230) if j == 0 else (30, 40, 36)
        pp._poly(d, cam.T, [(1300, yy), (1460, yy - 10), (1460, yy + 150), (1300, yy + 160)], c, k, ow=3)
    flatten(fr, lay)
    alt = int(lerp(35000, 10000, seg(t, T["headdown"], T["ten"] + 0.5, "io")) // 100 * 100)
    panel_text(fr, (250, 330, 830, 520), [("ALTITUDE", 40, (160, 220, 160)), (f"{alt:,} ft", 84, (120, 255, 140))], bg=(16, 22, 18),
               border=(80, 90, 80))
    if t > t0 + 0.2 and t < T["headdown"] + 0.3:
        panel_text(fr, (190, 140, 890, 260), [("PILOTS: MASKS ON FIRST", 48)], bg=(255, 250, 235))
    elif t >= T["headdown"] + 0.3:
        panel_text(fr, (190, 140, 890, 260), [("NOSE DOWN: DIVE!", 56, (255, 255, 255))], bg=(200, 40, 50))
    if dive > 0:
        fr = fr.rotate(-5 * dive, resample=Image.BICUBIC, center=(OW / 2, OH / 2)).convert("RGBA") if False else fr
    return fr, dict(sfx=[(t0 + 0.1, "chime"), (t0 + 0.4, "mask_on")])


def shot_descent(t):
    t0 = T["ten"]
    cam = Cam(768, 1450, 1500)
    u = seg(t, t0 - 0.2, T["flies"], "lin")

    def ex(lay, d, cam, hp):
        pass
    fr = sky_scene(t, cam, dict(x=760, y=1300 + 200 * u, L=1100, tilt=10, hole=8), scroll=t * 500, down=1400 * u, cloud_y=2000)
    alt = int(lerp(28000, 10000, seg(t, t0 - 0.3, T["breathe"], "out")) // 100 * 100)
    badge(fr, f"{alt:,} FT", x=60, y=140)
    if t > T["breathe"] - 0.1:
        panel_text(fr, (190, 1580, 890, 1720), [("BREATHABLE AIR!", 60, (255, 255, 255))], bg=(40, 150, 90))
    return fr, {}


# ------------------------------------------------------------------ shot 11: lands safely
def shot_land(t):
    t0 = T["flies"]
    cam = cam_keys(t, [(t0, 768, 1800, 1536, "lin"), (T["sono"], 900, 1880, 1300, "io")])
    fr = bg("P_runway", cam)
    lay, d = layer()
    pp.fire_truck(d, cam.T, cam.k, 1250, RUNWAY_Y - 70, s=0.42, t=t, facing=-1)       # waiting by the runway, lights on
    pp.fire_truck(d, cam.T, cam.k, 980, RUNWAY_Y - 60, s=0.42, t=t + 0.3, facing=-1)
    u = seg(t, t0, T["lands"] + 0.4, "out")
    x = lerp(-700, 900, u); y = lerp(1550, RUNWAY_Y, seg(t, t0, T["lands"] + 0.2, "io"))
    touched = t > T["lands"] + 0.2
    pp.airliner(d, cam.T, cam.k, x=x, y=y - 180, L=1500, tilt=-5 * (1 - u) if not touched else 0, gear=True, hole=8)
    if touched and t < T["lands"] + 1.4:                    # tyre smoke puff
        v = t - T["lands"] - 0.2
        for j in range(5):
            c = cam.T((x + 100 - 160 * v * (1 + j * 0.3), RUNWAY_Y - 20 - 30 * j * v)); r = (40 + 110 * v) * cam.k
            d.ellipse((c[0] - r, c[1] - r * 0.6, c[0] + r, c[1] + r * 0.6), fill=(235, 235, 235))
    flatten(fr, lay, tint=(1.0, 0.97, 0.92))
    if touched:
        panel_text(fr, (230, 150, 850, 280), [("LANDED SAFELY", 66, (255, 255, 255))], bg=(40, 150, 90))
    return fr, dict(sfx=[(T["lands"] + 0.2, "touchdown")])


RUNWAY_Y = 2250
ST_X, ST_TOP, ST_BOT = 1150, 1650, 2550                    # the airstairs: top (door) right, foot left


def stair_y(x):
    w = (ST_BOT - ST_TOP) * 0.9
    return ST_BOT - max(0, min(1, (x - (ST_X - w)) / w)) * (ST_BOT - ST_TOP)


# ------------------------------------------------------------------ shot 12: blanket on the stairs
def shot_stairs(t):
    t0 = T["sono"]
    cam = cam_keys(t, [(t0, 860, 1900, 1300, "lin"), (T["story"] - 0.05, 700, 2050, 1200, "io")])
    fr = bg("P_runway", cam, blur=5)
    lay, d = layer()
    pp.airliner(d, cam.T, cam.k, x=300, y=1480, L=2600, gear=False)
    pp.airstairs(d, cam.T, cam.k, ST_X, ST_TOP, ST_BOT)
    step = seg(t, t0, T["story"], "lin")
    s = 1.0
    hx = lerp(1080, 560, step)
    ph = (t - t0) * 2 * math.pi / 0.9
    f1 = 40 * math.sin(ph)
    hy = stair_y(hx) - 186 * s - 8 * abs(math.cos(ph))
    shiver = 3 * math.sin(t * 40) if t > T["just"] else 0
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
    if t > T["sucked2"] - 0.2 and t < T["just"]:
        panel_text(fr, (170, 150, 910, 290), [("SUCKED OUT? NO", 72, (255, 255, 255))], bg=(200, 40, 50))
    if t > T["just"]:
        panel_text(fr, (170, 150, 910, 290), [("JUST COLD + LOUD", 72, (255, 255, 255))], bg=(40, 110, 200))
    return fr, {}


# ------------------------------------------------------------------ shot 13: the great story + end card
def shot_story(t):
    t0 = T["story"] - 0.05
    cam = cam_keys(t, [(t0, 768, 1900, 1400, "lin"), (DUR, 768, 1880, 1300, "io")])
    fr = bg("P_terminal", cam)
    lay, d = layer()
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
        q = base(x=x, y=2420 - rig.HIP_H * (0.8 if i != 1 else 0.6), facing=1, style=adult_style(i + 3) if i != 1 else kid_style(),
                 face="surprised" if (t - t0) > 0.8 else "happy", look=(1, -0.2), lean=10, blink=blink(t, i * 0.5))
        puppet(lay, cam, q, 0.8 if i != 1 else 0.6, t)
    flatten(fr, lay)
    if t > T["end"] + 0.6:
        u = seg(t, T["end"] + 0.6, T["end"] + 1.1, "back")
        panel_text(fr, (120, 1300 - 80 * u, 960, 1560 - 80 * u), [("SUCKED OUT?  NO", 64, (200, 40, 50)), ("MASK + SEATBELT  YES", 64, (40, 150, 90))],
                   bg=(255, 250, 240))
    return fr, {}


# ------------------------------------------------------------------ the edit
SHOTS = [
    (0, shot_open), (T["would"], shot_hollywood), (T["twist"], shot_pushes), (T["cabin"], shot_balloon),
    (T["every"], shot_piano), (T["backup"], shot_panes), (T["both"], shot_cabin_blast), (T["wont"], shot_size),
    (T["but"], shot_pull), (T["belt"], shot_belt), (T["seconds"], shot_over), (T["masks"], shot_masks_wide),
    (T["under"], shot_masks_close), (T["pilots"], shot_cockpit), (T["ten"], shot_descent), (T["flies"], shot_land),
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
        r = fn(min(end - 0.01, start + 0.5))
        info = r[1] if isinstance(r, tuple) else {}
        for (ts, kind) in info.get("sfx", []):
            if start <= ts < end:
                ev.append((ts, kind))
    return sorted(set(ev))


SFX_MAP = {"creak": [("hum", {"dur": 2.0, "gain": 0.6})], "glass_tick": [("glass", {"gain": 0.35})],
           "blowout": [("boom", {"gain": 1.0}), ("glass", {"gain": 1.0}), ("whoosh", {})],
           "scratch": [("scratch", {})], "rewind": [("whoosh", {})], "whoosh": [("whoosh", {})], "inflate": [("inflate", {})],
           "thud": [("thud", {"strength": 1.0})], "belt": [("click", {}), ("latch", {})], "hush": [("breath", {"gain": 1.2})],
           "masks": [("masks", {})], "mask_on": [("breath", {"gain": 1.0})], "chime": [("chime", {})],
           "touchdown": [("touchdown", {})]}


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
            [T["blasts"], "gale"], [T["wont"], "none"], [T["but"], "gale"], [T["seconds"], "cold_cabin"], [T["pilots"], "cockpit"],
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
    print("done", OUT / "plane_window.mp4", f"{DUR:.1f} s")


if __name__ == "__main__":
    main()
