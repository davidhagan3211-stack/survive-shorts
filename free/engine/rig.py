"""The stickman: body layout (2-joint legs/arms), a library of poses and moving cycles, faces, outfit drawing.

layout(...) -> a dict of points (hip, neck, head, hands, feet, belt...) that props, ropes and the camera hook onto.
Actions blend into each other by mixing the *points* of the old and new pose over 0.3 s, so nothing jumps.
"""
import math

from .core import INK, OUT, WHITE, arc, circ, clamp, col, ease, mix, oval, poly, rrect, shade, stick

THIGH, SHIN, UPPER, FORE = 112, 108, 96, 92
R = 104                                     # head radius
LOOK = dict(hoodie="#e0313a", jacket="#c8cad3", pants="#3a6fd0", shoes="#ffffff", backpack="#99602f",
            belt="#5e3c1e", hat=None, hat_color="#2f6fdc", hair=None, hair_color="#3b2a1e")


# ---- joints ----------------------------------------------------------------------------------------------
def fk(o, ang, ln):
    r = math.radians(ang)
    return o[0] + math.sin(r) * ln, o[1] + math.cos(r) * ln


def ik(root, target, a, b, side):
    """Two bones from root towards target; the middle joint bends towards screen side `side` (-1 left, +1 right)."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    dist = math.hypot(dx, dy) or 1.0
    d = clamp(dist, abs(a - b) + 1, a + b - 0.5)
    ux, uy = dx / dist, dy / dist
    ang = math.acos(clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1))
    base = math.atan2(uy, ux)
    c1 = (root[0] + a * math.cos(base + ang), root[1] + a * math.sin(base + ang))
    c2 = (root[0] + a * math.cos(base - ang), root[1] + a * math.sin(base - ang))
    mid = c1 if (c1[0] - c2[0]) * side >= 0 else c2
    end = (root[0] + ux * d, root[1] + uy * d)
    return mid, end


# ---- poses: arms as absolute angles (0 down, +90 screen right, 180 up) or hand targets; feet as (dx, lift) -----
def P(la=(-14, -6), ra=(14, 6), lf=(-28, 0), rf=(28, 0), bob=0.0, lean=0.0, lh=None, rh=None, jx=0.0, droop=0.0):
    return dict(la=la, ra=ra, lf=lf, rf=rf, bob=bob, lean=lean, lh=lh, rh=rh, jx=jx, droop=droop)


def pose(name, t, f):
    """Pose for an action at time t; f = facing (-1 left .. 1 right)."""
    s = 1 if f >= 0 else -1
    if name == "walk":
        ph = 2 * math.pi * 1.7 * t
        k = math.sin(ph)
        return P(la=(-12 - 30 * s * k, -12 - 30 * s * k + 20 * s), ra=(12 + 30 * s * k, 12 + 30 * s * k + 20 * s),
                 lf=(-14 + 44 * s * k, 34 * max(0, math.cos(ph))), rf=(14 - 44 * s * k, 34 * max(0, -math.cos(ph))),
                 bob=-5 * math.cos(2 * ph), lean=6 * s)
    if name == "run":
        ph = 2 * math.pi * 2.8 * t
        k = math.sin(ph)
        return P(la=(-10 - 48 * s * k, -10 - 48 * s * k + 85 * s), ra=(10 + 48 * s * k, 10 + 48 * s * k + 85 * s),
                 lf=(-10 + 64 * s * k, 72 * max(0, math.cos(ph))), rf=(10 - 64 * s * k, 72 * max(0, -math.cos(ph))),
                 bob=-12 * abs(math.sin(ph)), lean=22 * s)
    if name == "climb":
        ph = 2 * math.pi * 1.4 * t
        k = math.sin(ph)
        return P(lh=(-118, -165 - 32 * k), rh=(118, -165 + 32 * k), lf=(-26, 60 + 70 * max(0, k)),   # hands reach up beside the head
                 rf=(26, 60 + 70 * max(0, -k)), bob=-20 * abs(k))
    if name == "hop":                              # hot feet
        ph = 2 * math.pi * 2.6 * t
        k = math.sin(ph)
        return P(la=(-75 - 25 * k, -125 - 25 * k), ra=(75 - 25 * k, 125 - 25 * k), lf=(-32, 85 * max(0, k)),
                 rf=(32, 85 * max(0, -k)), bob=-12 - 8 * abs(k))
    if name == "panic":
        ph = 2 * math.pi * 3.6 * t
        return P(la=(-150 + 18 * math.sin(ph), -172 + 25 * math.sin(ph * 1.3)),
                 ra=(150 - 18 * math.sin(ph + 1), 172 - 25 * math.sin(ph * 1.3 + 1)),
                 lf=(-34, 20 * max(0, math.sin(ph / 2))), rf=(34, 20 * max(0, -math.sin(ph / 2))), jx=3 * math.sin(ph * 2.3))
    if name == "wave":
        ph = 2 * math.pi * 2.2 * t
        k = (math.sin(ph) + 1) / 2
        return P(la=(-170 + 38 * k, -178 + 60 * k), ra=(132 + 38 * k, 118 + 60 * k), lf=(-32, 0), rf=(32, 0),
                 bob=-16 * abs(math.sin(ph)))
    if name == "cheer":
        ph = 2 * math.pi * 1.7 * t
        return P(la=(-148, -165 + 14 * math.sin(ph)), ra=(148, 165 - 14 * math.sin(ph)), lf=(-30, 0), rf=(30, 0),
                 bob=-26 * abs(math.sin(ph)))
    if name == "torch":
        return P(la=(-158, -178), ra=(32, 48), lf=(-30, 0), rf=(30, 0))
    if name == "torchwave":
        ph = 2 * math.pi * 1.8 * t
        k = math.sin(ph)
        return P(la=(-150 - 22 * k, -176 + 18 * k), ra=(60, 120), lf=(-32, 0), rf=(32, 0), bob=-8 * abs(k))
    if name == "dip":                              # crouch and reach down to the left
        return P(la=(-48, -30), ra=(70, 115), lf=(-62, 0), rf=(36, 0), bob=72, lean=-22)
    if name == "dangle":                           # hanging: right hand on the rope, legs kicking
        ph = 2 * math.pi * 1.5 * t
        k = math.sin(ph)
        return P(la=(-150 - 12 * k, -172), rh=(38, -150), lf=(-22 - 24 * k, 90), rf=(22 + 24 * k, 90))
    if name == "wrap":                             # bend down, hands at the feet
        return P(lh=(-46, 300), rh=(46, 300), lf=(-44, 0), rf=(44, 0), bob=82)
    if name == "scared":
        return P(la=(-140, -175), ra=(140, 175), lf=(-36, 0), rf=(36, 0), bob=6, jx=2.5 * math.sin(t * 40))
    if name == "shock":
        return P(la=(-100, -132), ra=(100, 132), lf=(-44, 0), rf=(44, 0), bob=-6)
    if name == "worried":
        return P(la=(-26, 150), ra=(26, -150), lf=(-26, 0), rf=(26, 0), bob=4)
    if name == "relieved":
        return P(la=(-38, -18), ra=(38, 18), lf=(-30, 0), rf=(30, 0), bob=8 - 6 * math.sin(t * 2.2))
    if name == "sad":
        return P(la=(-4, -2), ra=(4, 2), lf=(-22, 0), rf=(22, 0), bob=16, droop=16)
    if name == "point":
        return P(la=(-14, -6), ra=(108, 98), lf=(-28, 0), rf=(28, 0))
    if name == "shiver":
        return P(la=(-30, 122), ra=(30, -122), lf=(-20, 0), rf=(20, 0), bob=10, jx=3 * math.sin(t * 46))
    if name == "swim":
        ph = 2 * math.pi * 1.2 * t
        return P(la=(-90 + 80 * math.sin(ph), -90 + 80 * math.sin(ph) - 30), ra=(90 + 80 * math.sin(ph + math.pi),
                 90 + 80 * math.sin(ph + math.pi) + 30), lf=(-24, 40 + 20 * math.sin(ph * 2)), rf=(24, 40 - 20 * math.sin(ph * 2)))
    if name == "float":
        ph = 2 * math.pi * 0.5 * t
        return P(la=(-100 + 15 * math.sin(ph), -120), ra=(100 - 15 * math.sin(ph), 120), lf=(-40, 60), rf=(40, 60))
    if name == "sit":
        return P(la=(-30, 20), ra=(30, -20), lf=(-74, 0), rf=(74, 0), bob=118)
    if name == "crouch":
        return P(lh=(-58, 175), rh=(58, 175), lf=(-46, 0), rf=(46, 0), bob=68)
    if name == "thumbs":                           # confident thumbs-up (right hand), little nod
        return P(la=(-14, -6), ra=(70, 165), lf=(-30, 0), rf=(30, 0), bob=-3 * abs(math.sin(t * 4)))
    if name == "tie":                              # crouched, both hands working on a knot in front
        k = math.sin(t * 14)
        return P(lh=(120 * s + 10 * k, 250), rh=(165 * s - 10 * k, 262), lf=(-50, 0), rf=(40, 0), bob=80, lean=30 * s)
    if name == "pull":                             # leaning back, tugging something in front with both hands
        k = math.sin(t * 11)
        return P(lh=(150 * s + 12 * k, 70), rh=(175 * s + 12 * k, 82), lf=(-40 * s - 14, 0), rf=(40 * s, 0),
                 lean=-20 * s, bob=12, jx=-4 * s * abs(k))
    if name == "cover":                            # arm across the eyes, leaning into the wind
        k = math.sin(t * 9)
        return P(lh=(40 * s, -92), ra=(-40 * s, -70 * s), lf=(-38, 0), rf=(38, 0), lean=16 * s, bob=10,
                 jx=3 * k)
    if name == "crawl":                            # down on hands and knees, crawling forward
        ph = 2 * math.pi * 1.4 * t
        k = math.sin(ph)
        return P(lh=(150 * s + 30 * k, 236), rh=(200 * s - 30 * k, 236), lf=(-110 * s + 20 * k, 0),
                 rf=(-70 * s - 20 * k, 0), bob=172, lean=125 * s)
    if name == "hug":                              # hugging something to the chest
        return P(lh=(30, 80), rh=(-10, 86), lf=(-30, 0), rf=(30, 0), bob=6 + 3 * math.sin(t * 3))
    if name == "tired":                            # bent over, hands on knees, panting
        k = math.sin(t * 7)
        return P(lh=(-30 + 40 * s, 230), rh=(40 + 40 * s, 230), lf=(-40, 0), rf=(40, 0), bob=50 + 6 * k, lean=40 * s)
    if name == "hugsit":                           # sitting, knees up, arms around them (cold, lonely)
        return P(lh=(40, 150), rh=(70, 150), lf=(60, 0), rf=(90, 0), bob=150 + 3 * math.sin(t * 2))
    if name == "look":                             # idle, looking around (the actor's facing swings)
        return P(lf=(-28, 0), rf=(28, 0), bob=2 * math.sin(t * 2))
    return P(bob=0)                                # idle


# ---- faces -----------------------------------------------------------------------------------------------
FACES = {
    "scared": dict(brow="worried", eyes="wide", mouth="scream", sweat=2),
    "shocked": dict(brow="high", eyes="pin", mouth="O", sweat=1),
    "panic": dict(brow="worried", eyes="pin", mouth="scream", sweat=2),
    "relieved": dict(brow="soft", eyes="happy", mouth="smile", sweat=0),
    "happy": dict(brow="raised", eyes="normal", mouth="grin", sweat=0),
    "cheer": dict(brow="raised", eyes="happy", mouth="open_grin", sweat=0),
    "hopeful": dict(brow="raised", eyes="wide", mouth="o", sweat=0),
    "sad": dict(brow="sad", eyes="half", mouth="frown", sweat=0),
    "worried": dict(brow="worried", eyes="normal", mouth="wavy", sweat=1),
    "determined": dict(brow="angry", eyes="squint", mouth="smirk", sweat=0),
    "smug": dict(brow="angry", eyes="half", mouth="smirk", sweat=0),
    "deadpan": dict(brow="flat", eyes="half", mouth="flat", sweat=0),
    "neutral": dict(brow="flat", eyes="normal", mouth="small", sweat=0),
    "cold": dict(brow="worried", eyes="squint", mouth="teeth", sweat=0),
}
BROWS = {"worried": (-44, -28), "angry": (-22, -42), "sad": (-38, -24), "raised": (-46, -42), "high": (-58, -52),
         "flat": (-32, -32), "soft": (-38, -34)}


# ---- layout ----------------------------------------------------------------------------------------------
def body_points(p, x, gy, t, seed):
    """All joint positions for one pose. gy = the ground under the actor (feet aim for it)."""
    breathe = math.sin(2 * math.pi * t / 3.2 + seed)
    bob = p["bob"] + 2.5 * breathe
    bx = x + p["jx"]
    hip = (bx, gy - 250 + bob)
    neck = (bx + p["lean"], hip[1] - 170 - 3 * breathe)
    head = (bx + p["lean"] * 1.35, neck[1] - 106 + p["droop"])
    g = dict(hip=hip, neck=neck, head=head)
    for side, key, hkey in ((-1, "la", "lh"), (1, "ra", "rh")):
        sh = (neck[0] + side * 54, neck[1] + 22)
        if p[hkey] is not None:
            el, hand = ik(sh, (neck[0] + p[hkey][0], neck[1] + p[hkey][1]), UPPER, FORE, side)
        else:
            el = fk(sh, p[key][0], UPPER)
            hand = fk(el, p[key][1], FORE)
        n = "l" if side < 0 else "r"
        g["sh_" + n], g["el_" + n], g["hand_" + n] = sh, el, hand
    for side, key in ((-1, "lf"), (1, "rf")):
        hp = (bx + side * 24, hip[1] + 34)
        dx, lift = p[key]
        knee_side = side if abs(p["lean"]) < 4 else (1 if p["lean"] > 0 else -1)
        kn, ft = ik(hp, (bx + dx, gy - lift), THIGH, SHIN, knee_side)
        n = "l" if side < 0 else "r"
        g["hip_" + n], g["knee_" + n], g["foot_" + n] = hp, kn, ft
    return g


def layout(t, x, gy, act, prev_act, since, facing, state, seed=0.0):
    """Points for the actor at time t, blending from the previous action over 0.3 s."""
    g = body_points(pose(act, t, facing), x, gy, t, seed)
    if prev_act and prev_act != act and since < 0.3:
        g0 = body_points(pose(prev_act, t, facing), x, gy, t, seed)
        u = ease(since / 0.3)
        g = {k: (g0[k][0] + (v[0] - g0[k][0]) * u, g0[k][1] + (v[1] - g0[k][1]) * u) for k, v in g.items()}
    hip, head = g["hip"], g["head"]
    g["belt_c"] = (hip[0], hip[1] + 14)
    g["belt_r"] = (hip[0] + 52, hip[1] + 14)
    g["feet_c"] = ((g["foot_l"][0] + g["foot_r"][0]) / 2, max(g["foot_l"][1], g["foot_r"][1]))
    g["top"] = (head[0], head[1] - R)
    g["held_top"] = (g["hand_l"][0], g["hand_l"][1] - 92)
    xs = [v[0] for v in g.values()]
    g["box"] = (min(xs) - 60, head[1] - R - 20, max(xs) + 60, max(g["foot_l"][1], g["foot_r"][1]) + 30)
    g["facing"] = facing
    g["thumb"] = act == "thumbs" or (prev_act == "thumbs" and since < 0.15)
    g["arm_front"] = "l" if act == "cover" else None          # this arm is drawn over the face
    return g


# ---- drawing ---------------------------------------------------------------------------------------------
def draw(d, c, g, t, look, face_name, state, seed=0.0):
    L = {**LOOK, **(look or {})}
    hoodie, jacket_c, pants, belt_c = col(L["hoodie"]), col(L["jacket"]), col(L["pants"]), col(L["belt"])
    pack_c = col(L["backpack"])
    hip, neck, head = g["hip"], g["neck"], g["head"]
    f = g["facing"]
    jacket = state.get("jacket", True)
    pack = state.get("backpack", "back")         # back | hand | none
    if pack == "back":
        off = -22 * f
        rrect(d, c, neck[0] - 92 + off, neck[1] + 8, neck[0] + 92 + off, hip[1] - 14, 30, pack_c)
        rrect(d, c, neck[0] - 70 + off, neck[1] + 4, neck[0] + 70 + off, neck[1] + 40, 16, shade(pack_c, 0.8))
    # legs + feet
    for n in ("l", "r"):
        stick(d, c, [g["hip_" + n], g["knee_" + n], g["foot_" + n]], 18)
    for n, side in (("l", -1), ("r", 1)):
        fx, fy = g["foot_" + n]
        feet = state.get("feet", "shoes")
        melt = state.get("melt", 0.0) if feet == "shoes" else 0.0
        if feet == "shoes" and melt < 0.999:
            sx = fx + side * 10 + 14 * f
            oval(d, c, sx, fy + 4 + 10 * melt, 40 + 20 * melt, 21 - 14 * melt, mix(col(L["shoes"]), (255, 214, 170), melt))
            if melt < 0.4:
                stick(d, c, [(sx - 30, fy + 12), (sx + 30, fy + 12)], 5, (190, 190, 200))
            if 0.12 < melt < 0.95:                 # drips falling off the melting shoe
                for k in range(2):
                    u = (melt * 3 + k * 0.5) % 1
                    circ(d, c, sx + (k * 2 - 1) * 30, fy + 16 + 46 * u, 8 * (1 - u) + 3, (255, 205, 150), w=4)
        elif feet == "wrapped":
            oval(d, c, fx + side * 8, fy + 2, 44, 27, jacket_c)
            for k in (-14, 6):
                stick(d, c, [(fx + side * 8 + k - 10, fy - 14), (fx + side * 8 + k + 10, fy + 16)], 5, shade(jacket_c, 0.75))
        else:                                      # bare
            oval(d, c, fx + side * 10 + 10 * f, fy + 4, 24, 12, WHITE)
    # shorts, hood, hoodie, jacket, belt
    rrect(d, c, hip[0] - 60, hip[1] - 6, hip[0] + 60, hip[1] + 46, 12, pants)
    stick(d, c, [(hip[0], hip[1] + 20), (hip[0], hip[1] + 46)], 5, shade(pants, 0.6))
    wind = state.get("wind", 0.0)
    if wind > 0.05:                               # clothes stream downwind and flap
        wd = state.get("wind_dir", 1)
        for k, yy in enumerate((neck[1] + 40, hip[1] - 20)):
            fl = 70 * wind * (1 + 0.35 * math.sin(t * 17 + k * 2))
            poly(d, c, [(neck[0] + wd * 40, yy - 26), (neck[0] + wd * (60 + fl), yy - 10 + 14 * math.sin(t * 21 + k)),
                        (neck[0] + wd * (50 + fl * 0.8), yy + 22), (neck[0] + wd * 40, yy + 26)],
                 jacket_c if jacket else hoodie, w=6)
    oval(d, c, neck[0], neck[1] - 4, 90, 36, shade(hoodie, 0.8))
    breathe = 1 + 0.018 * math.sin(2 * math.pi * t / 3.2 + seed)
    tw = 68 * breathe
    poly(d, c, [(neck[0] - tw, neck[1] - 10), (neck[0] + tw, neck[1] - 10), (hip[0] + 66, hip[1] + 16),
                (hip[0] - 66, hip[1] + 16)], hoodie)
    arc(d, c, (neck[0] + hip[0]) / 2, hip[1] - 32, 40, 24, 0, 180, shade(hoodie, 0.7), 6)
    for k in (-1, 1):
        stick(d, c, [(neck[0] + k * 15, neck[1] + 4), (neck[0] + k * 19, neck[1] + 58)], 6, WHITE)
    if jacket:
        for k in (-1, 1):
            poly(d, c, [(neck[0] + k * (tw + 4), neck[1] - 8), (neck[0] + k * 28, neck[1] - 4),
                        (hip[0] + k * 32, hip[1] + 16), (hip[0] + k * 70, hip[1] + 16)], jacket_c)
            stick(d, c, [(neck[0] + k * 32, neck[1] + 6), (hip[0] + k * 35, hip[1] + 10)], 4, shade(jacket_c, 0.7))
    rrect(d, c, hip[0] - 66, hip[1] + 4, hip[0] + 66, hip[1] + 24, 5, belt_c, w=7)
    rrect(d, c, hip[0] - 13, hip[1] + 1, hip[0] + 13, hip[1] + 27, 4, (252, 206, 58), w=6)
    if pack == "back":
        for k in (-1, 1):
            stick(d, c, [(neck[0] + k * 46, neck[1] - 6), (neck[0] + k * 52, neck[1] + 76)], 11, shade(pack_c, 0.75))
    # arms
    for n in ("l", "r"):
        stick(d, c, [g["sh_" + n], g["el_" + n], g["hand_" + n]], 17)
        circ(d, c, *g["hand_" + n], 18, INK, line=None)
    if g.get("thumb"):
        hx, hy = g["hand_r"]
        stick(d, c, [(hx, hy - 6), (hx + 4, hy - 42)], 14)
    if pack == "hand":                             # the bag held up in the left hand
        hx, hy = g["hand_l"]
        burnt = state.get("burnt", 0.0)
        rrect(d, c, hx - 38, hy - 88, hx + 38, hy + 6, 18, mix(pack_c, (70, 40, 26), burnt))
        rrect(d, c, hx - 28, hy - 88, hx + 28, hy - 60, 10, mix(shade(pack_c, 0.8), (50, 30, 20), burnt))
        circ(d, c, hx, hy, 18, INK, line=None)
    draw_head(d, c, g, t, L, face_name, seed, state.get("wind", 0.0) * state.get("wind_dir", 1))
    if g.get("arm_front"):
        n = g["arm_front"]
        stick(d, c, [g["sh_" + n], g["el_" + n], g["hand_" + n]], 17)
        circ(d, c, *g["hand_" + n], 18, INK, line=None)


def draw_head(d, c, g, t, L, face_name, seed, wind=0.0):
    hx, hy = g["head"]
    f = g["facing"]
    F = FACES.get(face_name, FACES["neutral"])
    circ(d, c, hx, hy, R, WHITE, w=OUT + 1)
    if L.get("hat") == "cap":
        hc = col(L["hat_color"])
        d.chord(c.box(hx - R + 4, hy - R - 6, hx + R - 4, hy + R * 0.5), 180, 360, fill=hc, outline=INK, width=c.w(OUT))
        poly(d, c, [(hx + 30 * f - 70, hy - 44), (hx + 30 * f + 110 * (1 if f >= 0 else -1), hy - 44),
                    (hx + 30 * f + 100 * (1 if f >= 0 else -1), hy - 30), (hx + 30 * f - 70, hy - 30)], shade(hc, 0.8))
    elif L.get("hair") == "spiky":
        hc = col(L["hair_color"])
        wv = 34 * wind * (1 + 0.3 * math.sin(t * 19))           # hair blown by the wind
        poly(d, c, [(hx - 90, hy - 40), (hx - 70 + wv, hy - 120), (hx - 30, hy - 95), (hx + wv, hy - 135), (hx + 30, hy - 95),
                    (hx + 70 + wv, hy - 122), (hx + 90, hy - 40), (hx, hy - 75)], hc)
    for k in (-1, 1):                             # blush
        circ(d, c, hx + k * 60 + 14 * f, hy + 28, 16, (255, 192, 196), line=None)
    lx, ly = 14 * f, 0
    eye_y = hy - 8
    blink = ((t + 1.3 + seed * 2.1) % 3.7) < 0.13 and t > 0.25
    for k in (-1, 1):
        ex = hx + k * 38 + lx
        kind = "closed" if blink and F["eyes"] not in ("happy",) else F["eyes"]
        if kind == "normal":
            oval(d, c, ex, eye_y + ly, 14, 20, INK, line=None)
            circ(d, c, ex + 5, eye_y - 7, 5.5, WHITE, line=None)
        elif kind in ("wide", "pin"):
            rr = 23 if kind == "wide" else 25
            circ(d, c, ex, eye_y, rr, WHITE, w=6)
            circ(d, c, ex + lx * 0.3, eye_y + 2, 10 if kind == "wide" else 5, INK, line=None)
        elif kind == "happy":
            arc(d, c, ex, eye_y + 8, 16, 14, 200, 340, INK, 8)
        elif kind == "half":
            oval(d, c, ex, eye_y + 6, 14, 13, INK, line=None)
            stick(d, c, [(ex - 18, eye_y - 2), (ex + 18, eye_y - 2)], 7)
        elif kind == "squint":
            stick(d, c, [(ex - 16, eye_y + 2 - k * 3), (ex + 16, eye_y - 2 + k * 3)], 9)
        else:                                      # closed
            stick(d, c, [(ex - 15, eye_y + 2), (ex + 15, eye_y + 2)], 7)
    inner, outer = BROWS[F["brow"]]
    for k in (-1, 1):
        bx = hx + k * 38 + lx
        stick(d, c, [(bx - k * 20, eye_y + inner), (bx + k * 20, eye_y + outer)], 9)
    mx, my = hx + 12 * f, hy + 50
    m = F["mouth"]
    if m in ("scream", "O", "o"):
        rx, ry = {"scream": (28, 34), "O": (24, 28), "o": (14, 16)}[m]
        ry *= 1 + 0.1 * math.sin(t * 15)
        oval(d, c, mx, my, rx, ry, (112, 24, 38), w=7)
        oval(d, c, mx, my + ry * 0.45, rx * 0.6, ry * 0.32, (242, 118, 132), line=None)
    elif m in ("grin", "open_grin"):
        hh = 30 if m == "grin" else 40
        d.chord(c.box(mx - 42, my - hh, mx + 42, my + hh), 0, 180, fill=(112, 24, 38), outline=INK, width=c.w(7))
        rrect(d, c, mx - 32, my + 1, mx + 32, my + 11, 3, WHITE, line=None)
        if m == "open_grin":
            oval(d, c, mx, my + 26, 18, 8, (242, 118, 132), line=None)
    elif m == "smile":
        arc(d, c, mx, my - 6, 30, 22, 20, 160, INK, 8)
    elif m == "small":
        arc(d, c, mx, my - 4, 18, 12, 30, 150, INK, 7)
    elif m == "frown":
        arc(d, c, mx, my + 18, 26, 18, 200, 340, INK, 8)
    elif m == "wavy":
        stick(d, c, [(mx - 26 + i * 6.5, my + 6 * math.sin(i * 1.5 + t * 6)) for i in range(9)], 7)
    elif m == "smirk":
        stick(d, c, [(mx - 22, my + 4), (mx + 4, my + 6), (mx + 24, my - 6)], 8)
    elif m == "teeth":
        rrect(d, c, mx - 30, my - 10, mx + 30, my + 12, 4, WHITE, w=6)
        stick(d, c, [(mx - 30, my + 1), (mx + 30, my + 1)], 4)
    else:
        stick(d, c, [(mx - 20, my + 4), (mx + 20, my + 4)], 8)
    for i in range(F["sweat"] + (1 if F["sweat"] else 0)):     # sweat drops sliding down
        k = -1 if i % 2 == 0 else 1
        u = (t * 0.85 + i * 0.37 + seed) % 1
        sx, sy = hx + k * (R + 10), hy - 70 + 90 * u + i * 6
        poly(d, c, [(sx, sy - 24), (sx + 12, sy + 2), (sx, sy + 13), (sx - 12, sy + 2)], (128, 206, 255), w=5)
