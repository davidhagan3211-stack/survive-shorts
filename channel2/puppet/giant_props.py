"""Giant-leg props for the cut-out method (Channel 2, ep19 "What if your legs doubled in size with every step?").

Same conventions as props.py / plane_props.py / sea_props.py: d = ImageDraw, T = world -> image px, k = image px per
world unit. Additions only. The hero is drawn by rig.draw with pose no_legs=True; his legs are drawn here, in the
rig's own colours and outline, with an independent length factor g and thickness factor tw per leg.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

import rig
from props import INK, h01, shade, font
from plane_props import _poly, _ell_pts, _bez, _rt

STEEL = (150, 170, 196)


def giant_legs(lay, cam, pose, s, gf=1.0, gb=1.0, twf=None, twb=None, ff=None, fb=None, snap=None, cols=None, ow_k=0.6, fa=(0, 0), bmax=99.0):
    """Both legs of the hero at length factor gf (front) / gb (back). ff / fb = foot targets relative to the hip in
    LOCAL puppet units (already including g; default straight down). snap = (leg 'f'|'b', amount 0..1, shin swing deg):
    the shin of that leg buckles at the knee-to-shin crack. Draw BEFORE rig.draw(...no_legs=True)."""
    colors = dict(rig.BASE, **((pose.get("style") or {}).get("colors", {})))
    T = rig.make_T(pose, s, cam.T)
    for side, g, tw, ft, front in (("b", gb, twb, fb, False), ("f", gf, twf, ff, True)):
        tw = tw if tw is not None else max(1.0, g ** 0.78)
        hip = (22, -4) if side == "f" else (-22, -6)
        ft = ft or ((26 if front else -26) * g, 212 * g)
        knee, ank = rig.ik(hip, ft, rig.THIGH * g, rig.SHIN * g, 1)
        pen = rig.Pen(lay, T, s * cam.k, ow=7.0 * max(1.0, g ** ow_k))
        col = colors["pants"] if front else colors["pants_dk"]
        shin_col = col
        if snap and snap[0] == side and snap[1] > 0:                      # the shin folds at the knee
            a = snap[1] * snap[2]
            ank = (knee[0] + rig.rot((ank[0] - knee[0], ank[1] - knee[1]), a)[0],
                   knee[1] + rig.rot((ank[0] - knee[0], ank[1] - knee[1]), a)[1])
        pen.cap([hip, knee], 76 * tw, col)
        pen.cap([knee, ank], 66 * tw, shin_col)
        if g > 1.7 and front:                                              # sun-side highlight stripe on the big legs
            hl = tuple(min(255, int(v * 1.45) + 8) for v in col)
            off = 0.26 * 76 * tw
            pen.cap([(hip[0] + off, hip[1] + 20), (knee[0] + off * 0.9, knee[1])], 10 * tw, hl, outline=False)
            pen.cap([(knee[0] + off * 0.8, knee[1] + 50), (ank[0] + off * 0.7, ank[1] - 70 * tw)], 9 * tw, hl, outline=False)
        pen.ell(*knee, 40 * tw, 40 * tw, col, ow=5)                       # knee cap, hides the joint
        if front:                                                          # cargo pocket on the thigh
            mx, my = rig.lerp(hip[0], knee[0], 0.5), rig.lerp(hip[1], knee[1], 0.5)
            a = math.degrees(math.atan2(knee[0] - hip[0], -(knee[1] - hip[1])))
            pen.poly([rig.add((mx, my), rig.rot((qx * tw, qy * tw), -a + 180)) for qx, qy in ((-16, -20), (18, -20), (18, 22), (-16, 22))],
                     colors["pants_dk"], ow=4)
        bs = max(1.0, min(bmax, g ** 0.9))
        b = colors["boot"] if front else colors["boot_dk"]
        boot = [(-36, -40), (26, -42), (34, -12), (70, -4), (82, 20), (78, 34), (-40, 34), (-44, 0)]
        pen.poly([rig.add(ank, rig.rot((qx * bs, qy * bs), fa[0 if front else 1])) for qx, qy in boot], b)
        pen.poly([rig.add(ank, rig.rot((qx * bs, qy * bs), fa[0 if front else 1])) for qx, qy in ((-40, 22), (80, 22), (78, 36), (-40, 36))], colors["sole"], ow=4)
        for kk in range(3):
            pen.curve([rig.add(ank, rig.rot(((8 + kk * 10) * bs, (-26 + kk * 8) * bs), fa[0 if front else 1])),
                       rig.add(ank, rig.rot(((22 + kk * 10) * bs, (-22 + kk * 8) * bs), fa[0 if front else 1]))], 3)
        la = math.degrees(math.atan2(ank[0] - knee[0], -(ank[1] - knee[1])))
        pen.ell(*rig.add(ank, (0, -44 * bs)), 44 * tw * 0.8, 22 * bs, col, a=-la + 180)
        if snap and snap[0] == side and snap[1] > 0:                      # crack: jagged white fracture on the knee
            kx, ky = T(knee)
            r = 70 * tw * s * cam.k
            zz = [(kx + r * (h01(i, 3) - 0.5) * 1.6 + (i - 3) * r * 0.25, ky + (i - 3) * r * 0.3) for i in range(7)]
            ImageDraw.Draw(lay).line(zz, fill=(255, 255, 255, 255), width=max(2, int(r * 0.07)), joint="curve")
    return T


def leg_end(pose, s, cam, side, g, ft=None):
    """World position of the ankle (for rope-free markers, contact shadows) of a leg built like giant_legs()."""
    T = rig.make_T(pose, s, lambda w: w)
    front = side == "f"
    hip = (22, -4) if front else (-22, -6)
    ft = ft or ((26 if front else -26) * g, 212 * g)
    knee, ank = rig.ik(hip, ft, rig.THIGH * g, rig.SHIN * g, 1)
    return T(ank), T(knee)


def contact_shadow(lay, cam, x, y, rx, a=110):
    """Soft elliptical shadow on the ground at world (x, y)."""
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    c = cam.T((x, y)); r = rx * cam.k
    ImageDraw.Draw(sh).ellipse((c[0] - r, c[1] - r * 0.22, c[0] + r, c[1] + r * 0.22), fill=(20, 16, 30, a))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, r * 0.08))))


def text_at(lay, cam, x, y, txt, size, fill=(255, 255, 255, 255), stroke=INK, sw=6, anchor="mm"):
    ImageDraw.Draw(lay).text(cam.T((x, y)), txt, font=font(size * cam.k), fill=fill, stroke_width=max(1, int(sw * cam.k)),
                             stroke_fill=stroke, anchor=anchor)


# ------------------------------------------------------------------ street furniture
def measure_post(d, lay, cam, x, ground, h, val=None, cur=None, s=1.0):
    """A painted measuring post: ticks every unit along it and a flag with a number (cur = marker height 0..h)."""
    T, k = cam.T, cam.k
    d.line([T((x, ground)), T((x, ground - h))], fill=INK, width=max(3, int(22 * k * s)))
    d.line([T((x, ground)), T((x, ground - h))], fill=(250, 250, 244, 255), width=max(2, int(13 * k * s)))
    n = 8
    for i in range(n + 1):
        yy = ground - h * i / n
        d.line([T((x - 22 * s, yy)), T((x + 22 * s, yy))], fill=(220, 50, 50, 255) if i % 2 == 0 else INK, width=max(2, int(6 * k * s)))
    if cur is not None:
        yy = ground - cur
        _poly(d, T, [(x + 14 * s, yy), (x + 150 * s, yy - 14 * s), (x + 150 * s, yy + 74 * s), (x + 14 * s, yy + 60 * s)], (250, 205, 40), k, ow=4)
        if val is not None:
            text_at(lay, cam, x + 84 * s, yy + 30 * s, str(val), 46 * s, (27, 18, 16, 255), (250, 205, 40), 0)


def gull(d, T, k, x, y, flap=0.0, s=1.0, facing=1, span=1.0):
    """A gull; span < 1 folds the wings (perched)."""
    w = math.sin(flap * 2 * math.pi)
    for sg in (-1, 1):
        d.line([T((x, y)), T((x + sg * 70 * s * facing * span, y - 34 * s * w - 10 * s)), T((x + sg * 140 * s * facing * span, y + 10 * s * w + 6 * s))],
               fill=(250, 250, 250, 255), width=max(2, int(12 * k * s)), joint="curve")
    d.ellipse(T((x - 24 * s, y - 12 * s)) + T((x + 24 * s, y + 14 * s)), fill=(250, 250, 250, 255), outline=INK, width=max(1, int(3 * k * s)))
    hd = T((x + 28 * s * facing, y - 6 * s)); r = 9 * s * k
    d.ellipse((hd[0] - r, hd[1] - r, hd[0] + r, hd[1] + r), fill=(250, 250, 250, 255), outline=INK, width=max(1, int(3 * k * s)))
    _poly(d, T, [(x + 36 * s * facing, y - 8 * s), (x + 56 * s * facing, y - 4 * s), (x + 36 * s * facing, y)], (250, 180, 40), k, ow=2)


# ------------------------------------------------------------------ the science, in the workshop
def cube(d, T, k, x, ground, w, col=(220, 120, 60), ang=0.0):
    """A block standing on the ground at (x, ground), width w (front face + lit top)."""
    f = [(x - w / 2, ground), (x + w / 2, ground), (x + w / 2, ground - w), (x - w / 2, ground - w)]
    top = [(x - w / 2, ground - w), (x + w / 2, ground - w), (x + w / 2 + w * 0.22, ground - w - w * 0.2), (x - w / 2 + w * 0.22, ground - w - w * 0.2)]
    side = [(x + w / 2, ground), (x + w / 2 + w * 0.22, ground - w * 0.2), (x + w / 2 + w * 0.22, ground - w - w * 0.2), (x + w / 2, ground - w)]
    _poly(d, T, _rt(f, x, ground, ang), col, k, ow=4)
    _poly(d, T, _rt(top, x, ground, ang), shade(col, 1.2), k, ow=4)
    _poly(d, T, _rt(side, x, ground, ang), shade(col, 0.78), k, ow=4)


def toy_scale(d, lay, cam, x, ground, s=1.0, needle=0.0, ticks=8, dip=0.0):
    """A bathroom-style toy scale: a pan on a spring and a dial with `ticks` ticks (needle 0..1 sweeps them)."""
    T, k = cam.T, cam.k
    _poly(d, T, [(x - 190 * s, ground), (x + 190 * s, ground), (x + 170 * s, ground - 70 * s), (x - 170 * s, ground - 70 * s)], (110, 130, 170), k, ow=5)
    py = ground - 70 * s - 50 * s + dip * 30 * s
    _poly(d, T, [(x - 150 * s, py), (x + 150 * s, py), (x + 150 * s, py - 18 * s), (x - 150 * s, py - 18 * s)], (210, 216, 226), k, ow=5)
    d.line([T((x, ground - 70 * s)), T((x, py))], fill=INK, width=max(2, int(8 * k * s)))
    c = (x, ground - 150 * s)
    cc = T(c); r = 62 * s * k
    d.ellipse((cc[0] - r, cc[1] - r, cc[0] + r, cc[1] + r), fill=(252, 250, 242, 255), outline=INK, width=max(2, int(6 * k * s)))
    for i in range(ticks + 1):
        a = math.radians(-120 + 240 * i / ticks)
        d.line([(cc[0] + math.sin(a) * r * 0.72, cc[1] - math.cos(a) * r * 0.72), (cc[0] + math.sin(a) * r * 0.92, cc[1] - math.cos(a) * r * 0.92)],
               fill=(220, 50, 50, 255) if i == ticks else INK, width=max(2, int(4 * k * s)))
    a = math.radians(-120 + 240 * needle)
    d.line([cc, (cc[0] + math.sin(a) * r * 0.8, cc[1] - math.cos(a) * r * 0.8)], fill=(220, 50, 50, 255), width=max(2, int(6 * k * s)))
    d.ellipse((cc[0] - 8 * k * s, cc[1] - 8 * k * s, cc[0] + 8 * k * s, cc[1] + 8 * k * s), fill=INK)
    return py - 18 * s                                                      # the top of the pan (world y)


def bone_pillar(d, T, k, x, ground, h, w=46, tremble=0.0, crack=0.0, t=0.0):
    """A bone standing on its end (two knobs at the top and bottom), the strength column in the experiment."""
    dx = tremble * 6 * math.sin(t * 38)
    col = (246, 240, 224)
    sh = [(x - w * 0.5 + dx, ground - 20), (x + w * 0.5 + dx, ground - 20), (x + w * 0.35 + dx, ground - h + 20), (x - w * 0.35 + dx, ground - h + 20)]
    _poly(d, T, sh, col, k, ow=5)
    for yy in (ground - 16, ground - h + 24):
        for sg in (-1, 1):
            c = T((x + sg * w * 0.45 + dx, yy)); r = w * 0.5 * k
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col + (255,), outline=INK, width=max(2, int(5 * k)))
    if crack > 0:
        pts = [(x + dx + (-1) ** i * w * 0.25, ground - h * (0.25 + 0.5 * i / 5 * crack)) for i in range(6)]
        d.line([T(p) for p in pts], fill=(90, 60, 50, 255), width=max(2, int(5 * k)), joint="curve")


def steel_bone(d, lay, cam, x, y, ang=0.0, s=1.0, glow=1.0):
    """A glowing steel bone (the thought-bubble idea): grey-blue shaft, round ends, a highlight, a glint."""
    T, k = cam.T, cam.k
    a = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    p0 = (x - a[0] * 80 * s, y - a[1] * 80 * s); p1 = (x + a[0] * 80 * s, y + a[1] * 80 * s)
    if glow > 0:
        gl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        c = T((x, y)); r = 130 * s * k
        ImageDraw.Draw(gl).ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(160, 220, 255, int(110 * glow)))
        lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(r * 0.5)))
    d.line([T(p0), T(p1)], fill=INK, width=max(3, int(40 * k * s)))
    d.line([T(p0), T(p1)], fill=STEEL + (255,), width=max(2, int(30 * k * s)))
    d.line([T((p0[0] + 8, p0[1] - 8)), T((p1[0] - 8, p1[1] - 8))], fill=(225, 238, 252, 255), width=max(1, int(8 * k * s)))
    for p in (p0, p1):
        for sg in (-1, 1):
            q = T((p[0] - a[1] * sg * 22 * s, p[1] + a[0] * sg * 22 * s)); r = 24 * s * k
            d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=STEEL + (255,), outline=INK, width=max(2, int(5 * k * s)))


def thought_bubble(d, T, k, x, y, rx, ry, tail_to):
    """A cloud-shaped thought bubble centred at (x, y) with a trail of small circles to tail_to."""
    d.polygon([T((x + rx * math.cos(a) * (1 + 0.1 * math.sin(a * 9)), y + ry * math.sin(a) * (1 + 0.1 * math.sin(a * 9))))
               for a in [i * math.pi / 24 for i in range(48)]], fill=(255, 255, 255, 255))
    pts = [T((x + rx * math.cos(a) * (1 + 0.1 * math.sin(a * 9)), y + ry * math.sin(a) * (1 + 0.1 * math.sin(a * 9)))) for a in [i * math.pi / 24 for i in range(49)]]
    d.line(pts, fill=INK, width=max(2, int(6 * k)), joint="curve")
    for j, f in enumerate((0.3, 0.6, 0.85)):
        c = T((rig.lerp(tail_to[0], x, 1 - f) if False else tail_to[0] + (x - tail_to[0]) * f, tail_to[1] + (y + ry * 0.7 - tail_to[1]) * f))
        r = (10 + 10 * j) * k
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(255, 255, 255, 255), outline=INK, width=max(2, int(5 * k)))


# ------------------------------------------------------------------ the sky and space
def satellite(d, T, k, x, y, ang=0.0, s=1.0):
    for sg in (-1, 1):
        _poly(d, T, _rt([(x + sg * 40 * s, y - 24 * s), (x + sg * 180 * s, y - 24 * s), (x + sg * 180 * s, y + 24 * s), (x + sg * 40 * s, y + 24 * s)], x, y, ang),
              (40, 90, 170), k, ow=4)
    _poly(d, T, _rt([(x - 46 * s, y - 40 * s), (x + 46 * s, y - 40 * s), (x + 46 * s, y + 40 * s), (x - 46 * s, y + 40 * s)], x, y, ang), (232, 200, 90), k, ow=5)
    c = T((x, y - 62 * s)); r = 12 * s * k
    d.line([T((x, y - 40 * s)), c], fill=INK, width=max(2, int(5 * k * s)))
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(240, 240, 240, 255), outline=INK, width=max(1, int(3 * k)))


def dotted_h(d, T, k, y, x0, x1, col=(255, 235, 140, 255), seg=60, gap=40, w=8):
    x = x0
    while x < x1:
        d.line([T((x, y)), T((min(x1, x + seg), y))], fill=col, width=max(2, int(w * k)))
        x += seg + gap


def footprint(d, T, k, x, y, s=1.0, ang=0.0, col=(255, 150, 40, 255)):
    sole = _rt([(x - 30 * s, y - 52 * s), (x + 30 * s, y - 52 * s), (x + 36 * s, y + 10 * s), (x + 20 * s, y + 28 * s), (x - 20 * s, y + 28 * s), (x - 36 * s, y + 10 * s)], x, y, ang)
    d.polygon([T(p) for p in sole], fill=col, outline=INK)
    d.line([T(p) for p in sole] + [T(sole[0])], fill=INK, width=max(2, int(5 * k * s)), joint="curve")


def earth_disk(plate_img, centre, radius, size):
    """Cut the painted Earth out of its plate: returns an RGBA disk image of the given pixel size (soft edge)."""
    cx, cy = centre
    box = (cx - radius * 1.12, cy - radius * 1.12, cx + radius * 1.12, cy + radius * 1.12)
    im = plate_img.convert("RGBA").resize((size, size), Image.LANCZOS, box=box)
    m = Image.new("L", (size, size), 0)
    r = size / 2 / 1.12
    ImageDraw.Draw(m).ellipse((size / 2 - r * 1.04, size / 2 - r * 1.04, size / 2 + r * 1.04, size / 2 + r * 1.04), fill=255)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(size * 0.01)))
    return im


def no_parking(d, lay, cam, x, y, s=1.0, ang=0.0):
    """A street sign on a short pole: blue disc with a red slash and the words NO PARKING on a plate under it."""
    T, k = cam.T, cam.k
    d.line([T((x, y + 40 * s)), T((x, y + 420 * s))], fill=INK, width=max(3, int(18 * k * s)))
    d.line([T((x, y + 40 * s)), T((x, y + 420 * s))], fill=(150, 156, 170, 255), width=max(2, int(10 * k * s)))
    c = T((x, y)); r = 120 * s * k
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(40, 90, 200, 255), outline=INK, width=max(2, int(7 * k * s)))
    text_at(lay, cam, x, y - 6 * s, "P", 140 * s, (255, 255, 255, 255), INK, 0)
    d.line([T((x - 90 * s, y - 90 * s)), T((x + 90 * s, y + 90 * s))], fill=(230, 40, 40, 255), width=max(3, int(24 * k * s)))
    _poly(d, T, [(x - 190 * s, y + 140 * s), (x + 190 * s, y + 140 * s), (x + 190 * s, y + 230 * s), (x - 190 * s, y + 230 * s)], (250, 250, 244), k, ow=5)
    text_at(lay, cam, x, y + 186 * s, "NO PARKING", 52 * s, (200, 30, 36, 255), (250, 250, 244), 0)
