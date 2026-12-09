"""Submarine-rescue props for the cut-out method (Channel 2 ep12, 2026-12-08, "What if your submarine sank...").

Same conventions as props.py / sea_props.py (d = ImageDraw, T = world -> image px, k = image px per world unit,
flat cartoon fills with the puppet's ink outline). New file: additions only, nothing in the shared libraries changed.
Everything is drawn in code: the little research submersible (glass sphere + aft machinery sphere with the hatch),
rescue sub with a manipulator arm, cable robot, ropes, diver, support ship with a crane, oxygen gauge, CO2 puffs,
glow / light cones (feathered, no hard edges).
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from props import INK, h01, shade
from plane_props import _poly, _ell_pts, _bez

YEL = (250, 200, 40)
YEL_DK = (214, 150, 24)
RED = (214, 52, 46)
GREY = (150, 160, 172)
ROPE = (226, 196, 140)


class Frame:
    """Local sub units -> world: scale s, rotation ang (deg, about x,y), facing f (-1 mirrors)."""

    def __init__(self, x, y, s=1.0, ang=0.0, f=1):
        self.x, self.y, self.s, self.f, self.ang = x, y, s, f, ang
        a = math.radians(ang); self.c, self.sn = math.cos(a), math.sin(a)

    def P(self, u, v):
        u, v = u * self.f * self.s, v * self.s
        return (self.x + u * self.c - v * self.sn, self.y + u * self.sn + v * self.c)


def glow(size, centre, r, col, strength=0.5, squash=1.0):
    """A feathered radial glow as an RGBA layer (image px)."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(10, 0, -1):
        rr = r * i / 10
        d.ellipse((centre[0] - rr, centre[1] - rr * squash, centre[0] + rr, centre[1] + rr * squash), fill=col + (int(255 * strength / 10),))
    return lay.filter(ImageFilter.GaussianBlur(max(4, r * 0.12)))


def cone(size, apex, ang_deg, length, spread_deg, col=(210, 240, 255), strength=0.4):
    """A soft light cone from apex (image px) along ang_deg."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(8, 0, -1):
        sp_ = math.radians(spread_deg * i / 8); a = math.radians(ang_deg)
        p1 = (apex[0] + length * math.cos(a - sp_), apex[1] + length * math.sin(a - sp_))
        p2 = (apex[0] + length * math.cos(a + sp_), apex[1] + length * math.sin(a + sp_))
        d.polygon([apex, p1, p2], fill=col + (int(255 * strength / 8),))
    return lay.filter(ImageFilter.GaussianBlur(14))


# ------------------------------------------------------------------ ropes
def rope(d, T, k, pts, w=10, col=ROPE, sag=0.0, taut=1.0):
    """A rope through world points (sagging by `sag` when slack). Ink edge + a lighter core."""
    out = []
    for a, b in zip(pts, pts[1:]):
        for i in range(10):
            u = i / 10
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + sag * (1 - taut) * math.sin(math.pi * u) * 120))
    out.append(pts[-1])
    q = [T(p) for p in out]
    d.line(q, fill=INK, width=max(2, int((w + 5) * k)), joint="curve")
    d.line(q, fill=col, width=max(1, int(w * k)), joint="curve")


# ------------------------------------------------------------------ the little research submersible (Pisces-like)
def mini_sub_back(d, T, k, fr, hatch=0.0, lamp=1.0, prop_t=0.0, body=YEL, tow_eye=True, flood=0.0, arm=None):
    """Everything behind the occupants: skids, ballast tanks, aft machinery sphere with a hatch, thruster, front sphere rim.
    hatch 0..1 opens the lid; arm = (a1, a2) degrees for a manipulator on the front (rescue sub)."""
    P = fr.P
    dk = shade(body, 0.8)
    _poly(d, T, [P(-300, 150), P(300, 150), P(300, 170), P(-300, 170)], (60, 62, 70), k)                       # skids
    for sx in (-220, 220):
        _poly(d, T, [P(sx - 10, 100), P(sx + 10, 100), P(sx + 10, 150), P(sx - 10, 150)], (60, 62, 70), k, ow=3)
    _poly(d, T, [P(-340, 20), P(-250, -50), P(-60, -50), P(-30, 20), P(-60, 110), P(-300, 110)], body, k)       # aft body
    _poly(d, T, [P(-340, 60), P(-30, 60), P(-60, 110), P(-300, 110)], dk, k, outline=False)
    for bx in (-230, -130):                                                                                     # ballast tanks
        _poly(d, T, _ell_pts(*P(bx, 70), 56 * fr.s, 36 * fr.s, 24), shade(body, 0.92), k, ow=4)
    _poly(d, T, [P(-190, -50), P(-190, -120)] + [P(-190 + 110 * u, -120 - 40 * math.sin(math.pi * u)) for u in (0.2, 0.5, 0.8)] + [P(-80, -120), P(-80, -50)], body, k)   # aft dome
    # hatch lid on the dome: hinged at its right end
    lid_a = -110 * hatch
    hx, hy = -92, -150
    ca, sa = math.cos(math.radians(lid_a)), math.sin(math.radians(lid_a))
    lid = [(hx + (-90) * ca - (0) * sa, hy + (-90) * sa), (hx + 0 * ca, hy + 0 * sa), (hx + 0 * ca + 16 * sa, hy - 16 * ca + 0), (hx - 90 * ca + 16 * sa, hy - 90 * sa - 16 * ca)]
    _poly(d, T, [P(*q) for q in lid], (230, 230, 236), k, ow=4)
    if hatch < 0.3:
        c = T(P(-136, -166)); r = 9 * k * fr.s
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=RED, outline=INK, width=max(1, int(3 * k)))   # hatch wheel
    if tow_eye:
        _poly(d, T, [P(-150, -122), P(-130, -122), P(-130, -150), P(-150, -150)], (70, 72, 80), k, ow=3)
        c = T(P(-140, -158)); r = 14 * k * fr.s
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=INK, width=max(2, int(6 * k)))
    _poly(d, T, [P(-360, -10), P(-340, -10), P(-340, 70), P(-360, 70)], (60, 62, 70), k, ow=3)                  # thruster shroud
    for i in range(3):
        a = prop_t * 14 + i * 2.1
        d.line([T(P(-372, 30)), T(P(-372, 30 + 38 * math.sin(a)))], fill=INK, width=max(2, int(7 * k * fr.s)))
    _poly(d, T, [P(-40, -50), P(70, -50), P(70, 110), P(-40, 110)], body, k)                                    # mid hull joining the sphere
    _poly(d, T, [P(-40, 70), P(70, 70), P(70, 110), P(-40, 110)], dk, k, outline=False)
    _poly(d, T, [P(40, -90), P(80, -90), P(80, 130), P(40, 130)], (110, 114, 124), k)                           # sphere collar
    _poly(d, T, [P(60, 90), P(260, 90), P(250, 130), P(70, 130)], dk, k)                                        # front floor
    if arm:                                                                                                     # manipulator arm
        a1, a2 = arm
        sh = P(250, 110)
        r1 = math.radians(a1); el = (sh[0] + math.cos(r1) * 200 * fr.s * fr.f, sh[1] + math.sin(r1) * 200 * fr.s)
        r2 = math.radians(a1 + a2); wr = (el[0] + math.cos(r2) * 170 * fr.s * fr.f, el[1] + math.sin(r2) * 170 * fr.s)
        d.line([T(sh), T(el), T(wr)], fill=INK, width=max(3, int(30 * k * fr.s)), joint="curve")
        d.line([T(sh), T(el), T(wr)], fill=(90, 94, 104), width=max(2, int(20 * k * fr.s)), joint="curve")
        for sg in (-1, 1):
            tip = (wr[0] + math.cos(r2 + sg * 0.5) * 60 * fr.s * fr.f, wr[1] + math.sin(r2 + sg * 0.5) * 60 * fr.s)
            d.line([T(wr), T(tip)], fill=INK, width=max(2, int(12 * k * fr.s)))
        fr.hand = wr
    if lamp:
        fr.lamp = P(330, 60)


def mini_sub_glass(d, T, k, fr, glass=0.5, fog=0.0):
    """The glass sphere over the occupants (+ the rim and a highlight). Drawn AFTER the puppets so he sits inside it.
    Composited with alpha (a plain translucent fill on an RGBA layer would overwrite the people)."""
    img = d._image
    cx, cy = T(fr.P(200, 0)); r = 175 * fr.s * k
    x0, y0 = int(cx - r - 20), int(cy - r - 20)
    w = int(2 * r + 40)
    tmp = Image.new("RGBA", (w, w), (0, 0, 0, 0)); g = ImageDraw.Draw(tmp)
    cx2, cy2 = cx - x0, cy - y0
    g.ellipse((cx2 - r, cy2 - r, cx2 + r, cy2 + r), fill=(170, 220, 240, int(60 * glass)))
    if fog > 0:
        g.ellipse((cx2 - r, cy2 - r, cx2 + r, cy2 + r), fill=(120, 124, 130, int(150 * fog)))
    g.ellipse((cx2 - r, cy2 - r, cx2 + r, cy2 + r), outline=INK + (255,), width=max(3, int(8 * k * fr.s)))
    g.ellipse((cx2 - r * 0.93, cy2 - r * 0.93, cx2 + r * 0.93, cy2 + r * 0.93), outline=(210, 236, 248, 160), width=max(2, int(5 * k * fr.s)))
    g.arc((cx2 - r * 0.78, cy2 - r * 0.78, cx2 + r * 0.78, cy2 + r * 0.78), 200, 250, fill=(255, 255, 255, 190), width=max(2, int(10 * k * fr.s)))
    g.arc((cx2 - r * 0.78, cy2 - r * 0.78, cx2 + r * 0.78, cy2 + r * 0.78), 262, 272, fill=(255, 255, 255, 150), width=max(2, int(10 * k * fr.s)))
    img.alpha_composite(tmp, (x0, y0)) if x0 >= 0 and y0 >= 0 else img.alpha_composite(tmp.crop((max(0, -x0), max(0, -y0), w, w)), (max(0, x0), max(0, y0)))


def rov(d, T, k, x, y, s=1.0, t=0.0, lit=1.0, sparks=0.0, claw=0.0, tether_to=None, tilt=0.0):
    """A cable-controlled robot: orange box frame, two big lights, a claw that closes by `claw` 0..1, a tether going up."""
    fr = Frame(x, y, s, tilt)
    P = fr.P
    if tether_to:
        d.line([T(P(0, -110)), T(tether_to)], fill=INK, width=max(2, int(14 * k)))
        d.line([T(P(0, -110)), T(tether_to)], fill=(240, 180, 40), width=max(1, int(8 * k)))
    _poly(d, T, [P(-170, -100), P(170, -100), P(190, 80), P(-190, 80)], (232, 112, 40), k)
    _poly(d, T, [P(-130, -60), P(130, -60), P(140, 30), P(-140, 30)], (70, 78, 92), k, ow=4)                   # control box face
    for i in range(5):
        c = T(P(-100 + 50 * i, -15)); r = 8 * k * s
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(120, 230, 150) if lit and h01(i, int(t * 3)) < 0.8 else (60, 70, 70))
    for sx in (-1, 1):                                                                                           # thrusters
        _poly(d, T, _ell_pts(*P(sx * 215, -10), 40 * s, 50 * s, 20), (60, 64, 74), k, ow=4)
    for sx in (-1, 1):                                                                                           # lights
        c = T(P(sx * 120, -125)); r = 30 * k * s
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 250, 210) if lit else (70, 70, 74), outline=INK, width=max(1, int(4 * k)))
    a = 25 + 20 * (1 - claw)                                                                                     # claw arm
    el = P(60, 80); wr = P(150, 190)
    d.line([T(P(60, 70)), T(el), T(wr)], fill=INK, width=max(3, int(28 * k * s)), joint="curve")
    d.line([T(P(60, 70)), T(el), T(wr)], fill=(110, 116, 128), width=max(2, int(18 * k * s)), joint="curve")
    for sg in (-1, 1):
        tip = (wr[0] + sg * (36 + 30 * (1 - claw)) * s, wr[1] + 60 * s)
        d.line([T(wr), T(tip)], fill=INK, width=max(2, int(12 * k * s)))
    fr.hand = wr
    fr.lights = [P(-120, -125), P(120, -125)]
    if sparks > 0:
        for i in range(10):
            ang = h01(i, 5) * 6.28; r0 = (30 + 150 * sparks * h01(i, 6)) * s
            p0 = P(40 + math.cos(ang) * 20, -120); p1 = (p0[0] + math.cos(ang) * r0, p0[1] + math.sin(ang) * r0 - 40 * sparks)
            d.line([T(p0), T(p1)], fill=(255, 230, 120, 255), width=max(2, int(7 * k)))
    return fr


# ------------------------------------------------------------------ people-sized extras
def diver(d, T, k, x, y, s=1.0, t=0.0, facing=1, arm=0.0, col=(30, 36, 52)):
    """A scuba diver silhouette seen from the side (vertical posture): tank, mask, fins, a reaching arm (arm 0..1)."""
    f = facing
    X = lambda u: x + f * u * s                                                  # noqa: E731
    Y = lambda v: y + v * s                                                      # noqa: E731
    kick = 14 * math.sin(t * 6)
    _poly(d, T, [(X(-30), Y(-120)), (X(60), Y(-120)), (X(50), Y(60)), (X(-24), Y(60))], col, k)                   # torso
    _poly(d, T, [(X(-70), Y(-130)), (X(-34), Y(-130)), (X(-34), Y(10)), (X(-70), Y(10))], (220, 160, 40), k, ow=4)  # tank
    _poly(d, T, [(X(-20), Y(60)), (X(30), Y(60)), (X(30 + kick), Y(240)), (X(-10 + kick), Y(240))], col, k)       # legs
    _poly(d, T, [(X(-20 + kick), Y(240)), (X(40 + kick), Y(240)), (X(80 + kick), Y(300)), (X(-30 + kick), Y(300))], (230, 130, 30), k, ow=4)
    c = T((X(20), Y(-170))); r = 44 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(230, 180, 140), outline=INK, width=max(1, int(4 * k)))
    c2 = T((X(36), Y(-174))); r2 = 26 * s * k
    d.ellipse((c2[0] - r2, c2[1] - r2 * 0.8, c2[0] + r2, c2[1] + r2 * 0.8), fill=(150, 210, 235), outline=INK, width=max(1, int(4 * k)))
    d.line([T((X(10), Y(-90))), T((X(10 + 110 * arm), Y(-90 + 150 * arm - 40)))], fill=INK, width=max(2, int(30 * k * s)))
    d.line([T((X(10), Y(-90))), T((X(10 + 110 * arm), Y(-90 + 150 * arm - 40)))], fill=col, width=max(1, int(20 * k * s)))
    return (X(10 + 110 * arm), Y(-90 + 150 * arm - 40))


def support_ship(d, T, k, x, y, L=1100, t=0.0, facing=1, lit=0.0, cable_to=None, bob=0.0, light=0.0, crane=2.0, boom=0.08):
    """A grey-red offshore support vessel, side view, bow to the facing side, bridge forward, an A-frame crane at the stern.
    (x, y) = waterline centre; returns the crane tip (world). cable_to = world point the hoist cable ends at."""
    f = facing
    X = lambda u: x + f * (u - 0.5) * L                                          # noqa: E731
    Y = y + bob
    H = L * 0.2
    _poly(d, T, [(X(0.0), Y - H * 0.55), (X(0.9), Y - H * 0.55), (X(1.0), Y - H * 0.8), (X(0.96), Y), (X(0.03), Y)], (196, 58, 50), k)
    _poly(d, T, [(X(0.0), Y - H * 0.55), (X(0.9), Y - H * 0.55), (X(0.9), Y - H * 0.62), (X(0.0), Y - H * 0.62)], (236, 236, 232), k, outline=False)
    _poly(d, T, [(X(0.55), Y - H * 0.55), (X(0.9), Y - H * 0.55), (X(0.9), Y - H * 1.2), (X(0.56), Y - H * 1.2)], (240, 240, 236), k)          # bridge block
    _poly(d, T, [(X(0.6), Y - H * 1.2), (X(0.92), Y - H * 1.2), (X(0.9), Y - H * 1.55), (X(0.62), Y - H * 1.55)], (236, 236, 232), k)
    for i in range(4):                                                                                                                      # windows
        a = T((X(0.64 + 0.06 * i), Y - H * 1.45)); b = T((X(0.68 + 0.06 * i), Y - H * 1.3))
        d.rectangle((min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]), fill=(255, 224, 140) if lit else (120, 170, 200))
    _poly(d, T, [(X(0.7), Y - H * 1.55), (X(0.72), Y - H * 1.55), (X(0.72), Y - H * 1.9), (X(0.7), Y - H * 1.9)], INK, k, ow=2)
    if light > 0:
        d.ellipse((T((X(0.71), Y - H * 1.95))[0] - 10 * k, T((X(0.71), Y - H * 1.95))[1] - 10 * k, T((X(0.71), Y - H * 1.95))[0] + 10 * k, T((X(0.71), Y - H * 1.95))[1] + 10 * k), fill=(255, 250, 200))
    # A-frame crane at the stern (low x end)
    bx0, bx1 = X(0.04), X(0.26)
    top = (X(0.06), Y - H * (crane + 0.1))
    _poly(d, T, [(bx0, Y - H * 0.55), (top[0], top[1]), (X(0.10), Y - H * (crane + 0.1)), (X(0.2), Y - H * 0.55)], (240, 190, 40), k, ow=5)
    _poly(d, T, [(X(0.0), Y - H * 0.55), (X(-0.04), Y - H * 1.0), (X(-0.03), Y - H * 1.0), (X(0.02), Y - H * 0.55)], (240, 190, 40), k, ow=3)
    tip = (X(-boom), Y - H * crane * (1 - max(0.0, boom - 0.08) * 0.8))
    d.line([T((X(0.08), Y - H * (crane + 0.1))), T(tip)], fill=INK, width=max(3, int(16 * k)))
    d.line([T((X(0.08), Y - H * (crane + 0.1))), T(tip)], fill=(240, 190, 40), width=max(2, int(10 * k)))
    if cable_to:
        d.line([T(tip), T(cable_to)], fill=INK, width=max(2, int(12 * k)))
        d.line([T(tip), T(cable_to)], fill=(200, 200, 206), width=max(1, int(6 * k)))
    return tip


def jet(d, T, k, x, y, u, direction=(0, -1), n=30, w=1.0, seed=0):
    """A pressurised jet of white water from (x, y) along `direction`, grown by u 0..1 (foam blobs, feathered by alpha)."""
    for i in range(n):
        s_ = h01(i, seed) * u
        px = x + direction[0] * 500 * s_ + (h01(i, seed + 1) - 0.5) * 140 * w * s_
        py = y + direction[1] * 500 * s_ + (h01(i, seed + 2) - 0.5) * 140 * w * s_
        r = (5 + 15 * h01(i, seed + 3)) * (0.6 + s_) * k
        c = T((px, py))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(240, 248, 255, int(210 * (1 - s_ * 0.6))))


def co2_puffs(lay, T, k, cx, cy, spread, t, amount, seed=0):
    """Grey CO2 clouds drifting through a region (feathered, no edges)."""
    for i in range(int(14 * amount) + 1):
        u = (t * 0.25 + h01(i, seed)) % 1
        px = cx + (h01(i, seed + 1) - 0.5) * 2 * spread + 40 * math.sin(t + i)
        py = cy + (h01(i, seed + 2) - 0.5) * 1.4 * spread - 80 * u
        r = (50 + 90 * h01(i, seed + 3)) * k
        c = T((px, py))
        pf = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(pf).ellipse((c[0] - r, c[1] - r * 0.8, c[0] + r, c[1] + r * 0.8), fill=(150, 154, 150, int(70 * amount * math.sin(math.pi * u))))
        lay.alpha_composite(pf.filter(ImageFilter.GaussianBlur(r * 0.35)))


def gauge(d, T, k, x, y, r, level, glow_col=(120, 255, 150), pulse=0.0):
    """The oxygen gauge: a round dial, a green -> red arc, a needle at `level` 1 (full) .. 0 (empty)."""
    _poly(d, T, _ell_pts(x, y, r * 1.12, r * 1.12), (60, 66, 74), k, ow=7)
    col = tuple(int(a + (b - a) * (1 - level)) for a, b in zip(glow_col, (255, 70, 60)))
    c = T((x, y)); rr = r * k
    d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=shade(col, 0.75 + 0.25 * pulse) + (255,))
    a0, a1 = 215, -35
    for i in range(11):
        an = math.radians(a0 + (a1 - a0) * i / 10 - 0 + 0)
        d.line([T((x + math.cos(an) * r * 0.78, y - math.sin(an) * r * 0.78)), T((x + math.cos(an) * r * 0.94, y - math.sin(an) * r * 0.94))],
               fill=(240, 250, 240) if i > 2 else (255, 120, 110), width=max(1, int(5 * k)))
    an = math.radians(a0 + (a1 - a0) * (1 - level))
    d.line([T((x, y)), T((x + math.cos(an) * r * 0.82, y - math.sin(an) * r * 0.82))], fill=INK, width=max(2, int(9 * k)))
    _poly(d, T, _ell_pts(x, y, r * 0.1, r * 0.1), INK, k, ow=2)


def hatch_door(d, T, k, x, y, r=260, spin=0.0, open_=0.0):
    """The sub's round hatch seen from inside: a heavy door with a spoked wheel (spin in degrees); open_ swings it away."""
    c = T((x, y)); rr = r * k
    if open_ < 1:
        d.ellipse((c[0] - rr * 1.15, c[1] - rr * 1.15, c[0] + rr * 1.15, c[1] + rr * 1.15), fill=(70, 74, 84), outline=INK, width=max(3, int(10 * k)))
        w = 1 - 0.85 * open_
        d.ellipse((c[0] - rr * w, c[1] - rr, c[0] + rr * w, c[1] + rr), fill=(120, 126, 138), outline=INK, width=max(3, int(10 * k)))
        for i in range(8):
            a = math.radians(i * 45)
            d.ellipse((c[0] + math.cos(a) * rr * 1.05 * w - 7 * k, c[1] + math.sin(a) * rr * 1.05 - 7 * k,
                       c[0] + math.cos(a) * rr * 1.05 * w + 7 * k, c[1] + math.sin(a) * rr * 1.05 + 7 * k), fill=(190, 194, 200))
        wr = rr * 0.55
        for i in range(4):
            a = math.radians(spin + i * 90)
            d.line([(c[0] + math.cos(a) * wr, c[1] + math.sin(a) * wr), (c[0] - math.cos(a) * wr, c[1] - math.sin(a) * wr)], fill=INK, width=max(3, int(22 * k)))
            d.line([(c[0] + math.cos(a) * wr, c[1] + math.sin(a) * wr), (c[0] - math.cos(a) * wr, c[1] - math.sin(a) * wr)], fill=(200, 60, 50), width=max(2, int(13 * k)))
        d.ellipse((c[0] - 30 * k, c[1] - 30 * k, c[0] + 30 * k, c[1] + 30 * k), fill=(200, 60, 50), outline=INK, width=max(2, int(5 * k)))
    else:
        d.ellipse((c[0] - rr * 1.15, c[1] - rr * 1.15, c[0] + rr * 1.15, c[1] + rr * 1.15), fill=(255, 244, 200), outline=INK, width=max(3, int(10 * k)))


def air_fan(d, T, k, x, y, r, spin, rpm=1.0):
    """A small cabin fan seen from the front: five blades whose blur grows with speed."""
    c = T((x, y)); rr = r * k
    d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=(40, 46, 54), outline=INK, width=max(2, int(6 * k)))
    for i in range(5):
        a = math.radians(spin + i * 72)
        pts = [c, (c[0] + math.cos(a - 0.35) * rr * 0.9, c[1] + math.sin(a - 0.35) * rr * 0.9), (c[0] + math.cos(a + 0.35) * rr * 0.9, c[1] + math.sin(a + 0.35) * rr * 0.9)]
        d.polygon(pts, fill=(150, 160, 170, int(200 - 90 * min(1, rpm))))
    d.ellipse((c[0] - rr * 0.14, c[1] - rr * 0.14, c[0] + rr * 0.14, c[1] + rr * 0.14), fill=(220, 224, 230))
