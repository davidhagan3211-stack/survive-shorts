"""Feasibility test (2026-12-07): the cut-out hero acting inside a painted plate. Not a production.

python3 channel2/puppet/test_market.py OUT_DIR [--frames a-b] [--still t1,t2,...]

One continuous place (the market plate from the free CPU generator), the hero as a code-drawn puppet,
props as code-drawn objects with simple physics, camera keys with cuts/pushes/whip/shake, sound words, dust,
and event-timed sound (studio/director/sound.py + music.py). Every number below is a choice a story file could make.
"""
import json, math, os, pathlib, subprocess, sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rig                      # noqa: E402
from actions import STAND, keyed, walk, blink, flail, to_local, ease   # noqa: E402

FPS, DUR = 30, 11.4
OW, OH = 1080, 1920
SS = 2                                          # puppet/props supersampling
PLATE = ROOT / "channel2/stories/demos/plates/full/P_market.png"
WW, WH = 1536, 2688                             # world = the plate at 2x
G = 2380                                        # ground line (world y): mid street, leaving room below for low shots
S = 1.25                                        # world px per puppet unit
AR = 27                                         # apple radius (world px)
FONT = str(ROOT / "assets/fonts/Montserrat-900.ttf")
T_SLIP, T_FALL, T_BONK, T_GRAB, T_BITE, T_RUMBLE, T_AVA, T_BURIED = 2.30, 3.32, 3.92, 6.55, 7.45, 8.45, 9.40, 10.45

# ------------------------------------------------------------------ the hero
X0 = 60.0
_, _, _, _, SPEED = walk(0)
X_SLIP = X0 + SPEED * S * T_SLIP
X_LIE = X_SLIP - 40
Y_LIE = G - 70 * S
Y_SIT = G - 44 * S


def walk_pose(t):
    ff, fb, bob, k, sp = walk(t)
    p = dict(STAND)
    p.update(x=X0 + sp * S * t, y=G - (rig.HIP_H + bob) * S, ff=ff, fb=fb, lean=5,
             hf=(34 - 46 * k, 34 - 6 * abs(k)), hb=(-34 + 46 * k, 32), head=2 * math.sin(t * 9),
             look=(0.45, 0.05), face="whistle")
    return p


def apple_rest_after_bonk():
    return (X_LIE + 300, G - AR)


def mouth_local(p):
    J = rig.solve(p)
    q = rig.rot((30 * rig.HS, 50 * rig.HS), J["head_a"])
    return (J["C"][0] + q[0], J["C"][1] + q[1])


def hero(t):
    if t < T_SLIP:
        return walk_pose(t)
    w = walk_pose(T_SLIP)
    sit = dict(x=X_LIE, y=Y_SIT, rot=-4)
    grab_local = to_local(dict(sit, lean=0), S, apple_rest_after_bonk())
    keys = [
        (T_SLIP, {k: w[k] for k in ("x", "y", "ff", "fb", "hf", "hb", "lean", "head", "look")} | {"face": "whistle"}, "lin"),
        # the apple: the front foot shoots forward, arms fly up (loses balance)
        (T_SLIP + 0.12, dict(ff=(160, 70), fb=(-20, 212), lean=-18, rot=-6, y=w["y"] - 26, head=-12, face="shock",
                             look=(0.0, 0.6)), "snap"),
        (2.66, dict(ff=(100, 150), lean=10, rot=-12, head=6, look=(0.6, 0.4)), "io"),        # tries to recover
        (2.95, dict(ff=(140, 90), lean=-14, rot=-24, head=-10, face="scared"), "io"),
        # falls on his back
        (T_FALL, dict(rot=-88, x=X_LIE, y=Y_LIE, ff=(40, 200), fb=(0, 210), lean=0, head=-6, hf=(70, 40), hb=(-60, 50),
                      face="shock"), "in"),
        (T_FALL + 0.1, dict(sx=1.14, sy=0.8, ff=(60, 150), fb=(30, 160)), "out"),             # squash + legs bounce
        (T_FALL + 0.34, dict(sx=1.0, sy=1.0, ff=(26, 212), fb=(-6, 212), face="surprised", look=(0.0, -0.7)), "back"),
        (T_BONK, dict(face="surprised"), "lin"),
        (T_BONK + 0.06, dict(face="dizzy", head=-14), "lin"),
        (5.0, dict(face="dizzy"), "lin"),
        # sits up, rubs his head, notices the apple
        (5.7, dict(rot=-4, y=Y_SIT, x=X_LIE, ff=(212, 40), fb=(196, 58), lean=8, hb=(-130, 100), hf=(40, -250),
                   head=4, face="annoyed", look=(0.2, -0.4)), "io"),
        (6.0, dict(face="annoyed", look=(0.9, 0.6), head=10), "io"),
        (T_GRAB - 0.05, dict(lean=26, hf=grab_local, head=14, face="neutral", look=(0.9, 0.8)), "io"),
        (6.95, dict(lean=4, hf=(95, -235), head=-4, face="thinking", look=(0.8, -0.1)), "io"),
        (7.2, dict(face="smug"), "lin"),
    ]
    p0 = keyed(keys + [(T_BITE - 0.15, dict(face="smug"), "lin")], min(t, T_BITE - 0.15))
    if t >= T_BITE - 0.15:
        ml = mouth_local(dict(p0, head=-6))
        keys += [(T_BITE - 0.15, dict(face="chomp", head=-6), "lin"),
                 (T_BITE, dict(hf=(ml[0] + 40, ml[1] + 52), face="chomp"), "snap"),
                 (T_BITE + 0.08, dict(face="chew"), "lin"),
                 (7.8, dict(hf=(78, -130), head=2), "io"),
                 (T_RUMBLE, dict(face="chew"), "lin"),
                 (T_RUMBLE + 0.12, dict(face="surprised", look=(1.0, -0.7), head=-10), "snap"),
                 (9.25, dict(face="worried", look=(1.0, -0.8)), "lin"),
                 (T_AVA, dict(face="shock", hf=(190, -290), hb=(-90, -240), look=(0.9, -0.9)), "snap"),
                 (T_BURIED, dict(face="shock"), "lin"),
                 (T_BURIED + 0.3, dict(face="annoyed", look=(0.0, 0.1), head=0), "io")]
    p = keyed(keys, t)
    if T_SLIP + 0.1 < t < T_FALL:                              # windmilling arms layer
        u = min(1.0, (t - T_SLIP - 0.1) / 0.15) * (1 - max(0.0, (t - 3.15) / 0.17))
        hf, hb = flail(t - T_SLIP)
        p["hf"] = tuple(a + (b - a) * u for a, b in zip(p["hf"], hf)); p["hb"] = tuple(a + (b - a) * u for a, b in zip(p["hb"], hb))
    if 5.75 < t < 6.05:                                        # rubbing the bump
        p["hf"] = (p["hf"][0] + 14 * math.sin(t * 40), p["hf"][1])
    chewing = (T_BITE + 0.08 < t < T_RUMBLE) or t > T_BURIED + 0.5
    if chewing:
        p["mouth"] = "chew" if int(t * 5) % 2 == 0 else "MBP"
        p["face"] = "chew" if t < T_RUMBLE else "annoyed"
    if 9.25 < t < T_AVA:                                        # trembling
        p["head"] = p.get("head", 0) + 3 * math.sin(t * 70)
    p["open_f"] = 5.95 < t < T_GRAB
    p["blink"] = blink(t, 0.4) if p.get("face") not in ("dizzy", "shock") else 0.0
    if t > 10.9:
        p["blink"] = 1.0 if 10.95 < t < 11.05 else p["blink"]
    p["foot_ang"] = (-25 if T_SLIP < t < T_FALL else 0, 0)
    return p


# ------------------------------------------------------------------ props
def ballistic(p0, p1, t0, t1, t):
    """Point on a gravity arc that leaves p0 at t0 and arrives at p1 at t1."""
    g = 2600.0
    dt = t1 - t0
    vx = (p1[0] - p0[0]) / dt
    vy = (p1[1] - p0[1]) / dt - 0.5 * g * dt
    u = t - t0
    return (p0[0] + vx * u, p0[1] + vy * u + 0.5 * g * u * u)


def head_world(t):
    p = hero(t)
    J = rig.solve(p)
    return rig.world_point(p, S, J["C"])


def hand_world(p, J):
    W, E = J["Wf"], J["Ef"]
    d = (W[0] - E[0], W[1] - E[1]); n = math.hypot(*d) or 1
    return rig.world_point(p, S, (W[0] + d[0] / n * 26, W[1] + d[1] / n * 26))


BASKET = (1392, 1925)
FOOT_AT_SLIP = rig.world_point(walk_pose(T_SLIP), S, walk_pose(T_SLIP)["ff"])
T_LAND1 = 0.82
BONK_AT = None


def trip_apple(t):
    """The apple: drops off the basket, rolls into his path, shoots up when he steps on it, bonks him, lands, gets eaten."""
    global BONK_AT
    floor = G - AR
    if t < 0.35:
        return BASKET, 0.0
    if t < T_LAND1:
        return ballistic(BASKET, (BASKET[0] - 40, floor), 0.35, T_LAND1, t), (t - 0.35) * -4
    if t < T_SLIP:
        u = (t - T_LAND1) / (T_SLIP - T_LAND1)
        x0, x1 = BASKET[0] - 40, FOOT_AT_SLIP[0] + 20
        x = x0 + (x1 - x0) * u
        hop = 26 * abs(math.sin(u * math.pi * 3)) * (1 - u)              # small bounces as it rolls
        return (x, floor - hop), -(x0 - x) / AR
    if BONK_AT is None:
        BONK_AT = head_world(T_BONK)
    bonk = (BONK_AT[0], BONK_AT[1] - 75)
    if t < T_BONK:
        return ballistic((FOOT_AT_SLIP[0] + 20, floor), bonk, T_SLIP, T_BONK, t), (t - T_SLIP) * 14
    rest = apple_rest_after_bonk()
    if t < T_BONK + 0.62:
        return ballistic(bonk, rest, T_BONK, T_BONK + 0.62, t), (t - T_SLIP) * 10
    return rest, 0.0


def apple_shape(d, x, y, r, ang=0.0, bite=False, k=1.0):
    o = max(2, int(5 * k))
    d.ellipse((x - r - o, y - r * 0.95 - o, x + r + o, y + r * 0.95 + o), fill=rig.INK)
    d.ellipse((x - r, y - r * 0.95, x + r, y + r * 0.95), fill=(214, 40, 44))
    d.ellipse((x - r * 0.15, y - r * 0.4, x + r * 0.95, y + r * 0.9), fill=(176, 26, 34))
    d.ellipse((x - r * 0.6, y - r * 0.6, x - r * 0.25, y - r * 0.25), fill=(255, 170, 160))
    a = math.radians(ang)
    sx, sy = x + math.sin(a) * r * 0.85, y - math.cos(a) * r * 0.85
    ex, ey = x + math.sin(a) * r * 1.3, y - math.cos(a) * r * 1.3
    d.line((sx, sy, ex, ey), fill=(90, 52, 24), width=max(2, int(6 * k)))
    lx, ly = sx + math.cos(a) * r * 0.45, sy + math.sin(a) * r * 0.45
    d.ellipse((lx - r * 0.28, ly - r * 0.16, lx + r * 0.28, ly + r * 0.16), fill=(92, 170, 60), outline=rig.INK, width=max(1, int(3 * k)))
    if bite:
        bx, by = x + r * 0.7, y - r * 0.2
        d.ellipse((bx - r * 0.5 - o, by - r * 0.55 - o, bx + r * 0.5 + o, by + r * 0.55 + o), fill=rig.INK)
        d.ellipse((bx - r * 0.5, by - r * 0.55, bx + r * 0.5, by + r * 0.55), fill=(250, 238, 196))


# the avalanche: apples fly from the stall's pile and pack into a mound over him (bottom rows first)
def mound():
    out, k = [], 0
    for row in range(8):
        y = G - AR - row * AR * 1.5
        x0, x1 = X_LIE - 330 + row * 34, X_LIE + 430 - row * 46
        n = int((x1 - x0) / (AR * 1.85))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / max(n, 1) + (AR * 0.5 if row % 2 else 0)
            h = (math.sin(k * 12.9898) * 43758.5453) % 1
            out.append(dict(rest=(x, y + (h - 0.5) * 6), start=(1250 + 260 * h, 1720 + 120 * ((h * 7) % 1)),
                            t1=T_AVA + 0.05 + row * 0.11 + 0.25 * ((h * 3) % 1), dur=0.42 + 0.2 * ((h * 5) % 1),
                            spin=200 + 500 * h, row=row))
            k += 1
    return out


MOUND = mound()
PILE = [(1262 + 40 * i + (20 if j % 2 else 0), 1745 - j * 34) for j in range(3) for i in range(6 - j)]   # apples on top of the stall pile


# ------------------------------------------------------------------ camera
CAM = [  # (t, cx, cy, z, ease); a repeated time = a cut
    (0.0, None, G - 720, 1.35, "lin"),
    (T_SLIP, None, G - 720, 1.35, "lin"),
    (T_FALL, X_SLIP - 40, G - 620, 1.5, "io"),
    (T_FALL + 0.6, X_LIE - 70, G - 420, 1.6, "io"),
    (5.6, X_LIE - 30, G - 460, 1.7, "io"),
    (5.6, X_LIE + 90, G - 330, 2.55, "lin"),            # cut: medium close as he sits up
    (T_GRAB, X_LIE + 150, G - 330, 2.45, "io"),
    (6.9, X_LIE + 70, G - 330, 2.9, "io"),
    (T_RUMBLE + 0.05, X_LIE + 60, G - 330, 3.0, "io"),
    (T_RUMBLE + 0.3, 1340, 1800, 2.5, "snap"),          # whip pan to the stall
    (9.2, 1350, 1790, 2.7, "lin"),
    (9.2, X_LIE + 260, G - 820, 1.45, "lin"),           # cut: wide, he is under it
    (T_BURIED, X_LIE + 200, G - 760, 1.5, "lin"),
    (11.4, X_LIE + 60, G - 330, 2.6, "io"),
]


def camera(t):
    prev = CAM[0]
    for i, k in enumerate(CAM):
        if t < k[0]:
            a = CAM[i - 1] if i else k
            u = 1.0 if k[0] == a[0] else ease((t - a[0]) / (k[0] - a[0]), k[4])
            cxa = a[1] if a[1] is not None else min(hero(t)["x"] + 260, 10_000)
            cxb = k[1] if k[1] is not None else cxa
            cx, cy, z = cxa + (cxb - cxa) * u, a[2] + (k[2] - a[2]) * u, a[3] + (k[3] - a[3]) * u
            break
        prev = k
    else:
        cx, cy, z = prev[1], prev[2], prev[3]
    sh = 0.0
    if T_FALL <= t < T_FALL + 0.45:
        sh = 24 * (1 - (t - T_FALL) / 0.45)
    elif T_AVA <= t < T_BURIED:
        sh = 9
    elif T_RUMBLE + 0.3 <= t < 9.2:
        sh = 4
    cx += sh * math.sin(t * 91); cy += sh * math.cos(t * 77)
    vw = WW / z; vh = vw * OH / OW
    cx = max(vw / 2, min(WW - vw / 2, cx)); cy = max(vh / 2, min(WH - vh / 2, cy))
    return cx, cy, z, vw, vh


# ------------------------------------------------------------------ sound words, dust
WORDS = [(T_FALL, "THUD!", "body", -10), (T_BONK, "BONK!", "head", 12), (T_BITE, "CHOMP!", "mouth", -8),
         (T_RUMBLE + 0.32, "RUMBLE...", (1360, 1640), 0), (T_AVA + 0.25, "!!!", "head", 0)]


def word_img(text, size):
    f = ImageFont.truetype(FONT, size)
    bb = f.getbbox(text, stroke_width=size // 9)
    im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=(255, 214, 0), stroke_width=size // 9, stroke_fill=rig.INK)
    return im


# ------------------------------------------------------------------ frame
_BG = None


def render(i, out):
    global _BG
    if _BG is None:
        _BG = Image.open(PLATE).convert("RGB").resize((WW, WH), Image.LANCZOS)
    t = i / FPS
    cx, cy, z, vw, vh = camera(t)
    x0, y0 = cx - vw / 2, cy - vh / 2
    bg = _BG.resize((OW, OH), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh))
    if z > 1.6:                                             # depth of field: the painted set softens behind him
        bg = bg.filter(ImageFilter.GaussianBlur((z - 1.6) * 2.2))
    k = OW * SS / vw                                        # layer px per world px

    def T(w):
        return ((w[0] - x0) * k, (w[1] - y0) * k)

    lay = Image.new("RGBA", (OW * SS, OH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    p = hero(t)
    # contact shadow under the hero
    lying = abs(p.get("rot", 0)) > 40
    sx0, sx1 = (p["x"] - 420, p["x"] + 330) if lying else (p["x"] - 130, p["x"] + 150)
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((*T((sx0, G - 22)), *T((sx1, G + 18))), fill=(20, 10, 0, 90))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * SS)))
    # stall-top apples (wobble, then join the avalanche)
    for j, (ax, ay) in enumerate(PILE):
        if t < T_AVA - 0.05:
            wob = 3 * math.sin(t * 40 + j) if t > T_RUMBLE + 0.3 else 0
            apple_shape(d, *T((ax + wob, ay)), AR * k, wob * 3, k=k / 2)
    # the tripping apple behind his feet until he steps on it
    ap, aang = trip_apple(t)
    held = t >= T_GRAB
    if not held and t < T_SLIP:
        apple_shape(d, *T(ap), AR * k, math.degrees(aang), k=k / 2)
    J, _ = rig.draw(lay, p, T, S, k, t)
    if not held and t >= T_SLIP:
        apple_shape(d, *T(ap), AR * k, math.degrees(aang), k=k / 2)
    if held:
        hx, hy = hand_world(p, J)
        apple_shape(d, *T((hx + 6, hy - 18)), AR * k, -10, bite=t >= T_BITE, k=k / 2)
    # avalanche: bottom rows first, each apple on an arc from the stall into its place
    for a in sorted(MOUND, key=lambda a: a["row"]):
        if t < a["t1"] - a["dur"]:
            continue
        if t < a["t1"]:
            u = (t - (a["t1"] - a["dur"])) / a["dur"]
            pos = (a["start"][0] + (a["rest"][0] - a["start"][0]) * u,
                   a["start"][1] + (a["rest"][1] - a["start"][1]) * u - 260 * 4 * u * (1 - u))
            ang = a["spin"] * u
        else:
            dt = t - a["t1"]
            pos = (a["rest"][0], a["rest"][1] - 18 * math.exp(-dt * 14) * abs(math.sin(dt * 30)))
            ang = a["spin"]
        apple_shape(d, *T(pos), AR * k, ang, k=k / 2)
    if held and t > T_BURIED - 0.2:                         # the bitten apple stays up out of the pile
        hx, hy = hand_world(p, J)
        apple_shape(d, *T((hx + 6, hy - 18)), AR * k, -10, bite=True, k=k / 2)
    # dust on the impact
    if T_FALL <= t < T_FALL + 0.8:
        u = (t - T_FALL) / 0.8
        dl = Image.new("RGBA", lay.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(dl)
        for j in range(16):
            ang = math.pi * (0.05 + 0.9 * j / 15)
            r0 = (40 + 260 * u) * (0.7 + 0.3 * ((j * 7) % 3))
            px, py = T((X_LIE - 150 + 300 * (j / 15), G - 10 - math.sin(ang) * r0 * 0.35))
            rr = (18 + 40 * u) * k
            dd.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(226, 210, 180, int(170 * (1 - u))))
        lay.alpha_composite(dl.filter(ImageFilter.GaussianBlur(3 * SS)))
    small = lay.resize((OW, OH), Image.LANCZOS)
    r, g, b, a = small.split()                              # the set's warm light on the puppet
    r = r.point(lambda v: int(v * 0.98)); g = g.point(lambda v: int(v * 0.93)); b = b.point(lambda v: int(v * 0.84))
    small = Image.merge("RGBA", (r, g, b, a))
    frame = bg.convert("RGBA"); frame.alpha_composite(small)
    # sound words (screen space, pop in with overshoot)
    for tw, text, where, rotd in WORDS:
        if tw <= t < tw + 0.6:
            u = (t - tw)
            sc = ease(min(1, u / 0.12), "back") * (1 - max(0, u - 0.45) / 0.15 * 0.3)
            if where == "body":
                wx, wy = X_LIE - 60, G - 330
            elif where == "head":
                hw = head_world(t); wx, wy = hw[0] + 40, hw[1] - 230
            elif where == "mouth":
                hw = head_world(t); wx, wy = hw[0] + 250, hw[1] - 160
            else:
                wx, wy = where
            sx, sy = (wx - x0) * OW / vw, (wy - y0) * OW / vw
            im = word_img(text, 120).rotate(rotd, expand=True, resample=Image.BICUBIC)
            im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
            if u > 0.45:
                im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, 1 - (u - 0.45) / 0.15))))
            px = int(min(OW - im.width - 30, max(30, sx - im.width / 2))); py = int(min(OH - im.height - 200, max(140, sy - im.height / 2)))
            frame.alpha_composite(im, (px, py))
    frame.convert("RGB").save(f"{out}/f{i:04d}.png")
    return i


def events():
    ev = []
    f = lambda t: int(t * FPS) + 1                          # noqa: E731
    per = 0.72
    for ph0 in (0.0, 0.5):
        k = 0
        while (k - ph0) * per < T_SLIP:
            ts = (k - ph0) * per
            if ts > 0.05:
                ev.append(dict(f=f(ts), type="pat"))
            k += 1
    ev += [dict(f=f(T_LAND1), type="crash", who="apple0", strength=0.35), dict(f=f(T_SLIP), type="whoosh"),
           dict(f=f(2.62), type="whoosh"), dict(f=f(2.9), type="whoosh"), dict(f=f(T_FALL), type="impact", strength=1.0),
           dict(f=f(T_BONK), type="smack"), dict(f=f(T_BONK + 0.62), type="crash", who="apple1", strength=0.3),
           dict(f=f(T_GRAB), type="grab"), dict(f=f(T_BITE), type="smack"), dict(f=f(T_BITE), type="dig"),
           dict(f=f(T_RUMBLE), type="collapse"), dict(f=f(T_AVA), type="impact", strength=0.6)]
    for t in (7.6, 7.8, 8.0, 8.2, 11.0, 11.2):
        ev.append(dict(f=f(t), type="pat"))
    for a in MOUND[::3]:
        ev.append(dict(f=f(a["t1"]), type="crash", who="apple2", strength=0.25))
    return ev


def main():
    out = pathlib.Path(sys.argv[1]); fr = out / "frames"; fr.mkdir(parents=True, exist_ok=True)
    n = int(DUR * FPS)
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]
        for t in ts:
            render(int(t * FPS), fr)
        return
    rng = range(n)
    if "--frames" in sys.argv:
        a, b = sys.argv[sys.argv.index("--frames") + 1].split("-"); rng = range(int(a), int(b) + 1)
    with Pool(os.cpu_count()) as pool:
        for _ in pool.imap_unordered(lambda_render, [(i, str(fr)) for i in rng], chunksize=4):
            pass
    (out / "events.json").write_text(json.dumps(events()))
    (out / "board.json").write_text(json.dumps({"duration": DUR, "storm": 0, "beds": [[0, "market"]],
                                                "music": {"bpm": 112, "cues": [[0, "playful"], [T_FALL, "hit"], [5.0, "playful"],
                                                                               [T_RUMBLE, "tense"], [T_BURIED, "stop"]]}}))
    run = lambda *a: subprocess.run([str(x) for x in a], check=True)   # noqa: E731
    run(sys.executable, ROOT / "studio/director/sound.py", out / "events.json", out / "board.json", out / "sfx.wav")
    run(sys.executable, ROOT / "studio/director/music.py", out / "board.json", out / "music.wav")
    run("ffmpeg", "-loglevel", "error", "-y", "-framerate", FPS, "-i", fr / "f%04d.png", "-i", out / "sfx.wav", "-i", out / "music.wav",
        "-filter_complex", "[2:a]volume=0.3[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", out / "puppet_test.mp4")
    print("done", out / "puppet_test.mp4")


def lambda_render(a):
    return render(*a)


if __name__ == "__main__":
    main()
