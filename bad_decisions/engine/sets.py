"""The first sets (bible E01, E03, E04, E05) and one staged style frame in each. Same colours, kit and lights for every episode."""
import math
import bpy
import numpy as np
from mathutils import Vector
from geo import *
from body import Actor
from cast import CAST

_M = {}
def mt(col, rough=.7, **k):
    key = (col, rough, tuple(sorted(k.items())))
    if key not in _M: _M[key] = Mat("set_" + str(len(_M)), col, rough, **k)
    return _M[key].m


def glow(col, e):
    m = Mat("glow", "#000000"); m.b.inputs["Specular IOR Level"].default_value = 0; m.b.inputs["Emission Color"].default_value = hexc(col); m.b.inputs["Emission Strength"].default_value = e; return m.m


def wood(col, dark, axis=0):
    key = ("wood", col, axis)
    if key not in _M:
        m = Mat("wood", col, .5, .35); mp = m.N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 14, 14) if axis == 0 else ((14, 1.2, 14) if axis == 1 else (14, 14, 1.2)); m.L.new(m.tc.outputs["Object"], mp.inputs["Vector"]); n = m.N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 4; m.L.new(mp.outputs[0], n.inputs["Vector"])
        r = m.N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .42; r.inputs["From Max"].default_value = .68; m.L.new(n.outputs["Fac"], r.inputs["Value"]); m.layer(dark, r.outputs[0], .55); _M[key] = m
    return _M[key].m


B = lambda c, s, m, bev=.12: obj("b", *box(c, s, bev), m)
T = lambda pts, r, m, seg=14, n=None, **k: obj("t", *tube(pts, r, seg, n, **k), m)
S = lambda c, r, m: obj("s", *ball(c, r, 28, 18), m)
def quad(p, m): return obj("q", p, [(0, 1, 2, 3)], m, smooth=False)
def cyl(x, y, z0, z1, r, m, seg=36): return turned(x, y, [(0, z0), (r, z0), (r, z1), (0, z1)], m, seg)
def turned(x, y, prof, m, seg=40):
    a = np.linspace(0, 2 * math.pi, seg + 1)[:-1]; v = np.concatenate([np.stack([x + r * np.cos(a), y + r * np.sin(a), np.full(seg, z)], 1) for r, z in prof]); return obj("turn", v, [q for q in grid(len(prof), seg, True)], m)


def text(s, loc, size, m, rx=90, rz=0, ry=0):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .001; c.font = bpy.data.fonts.load(__file__.rsplit("/bad_decisions", 1)[0] + "/assets/fonts/Montserrat-900.ttf", check_existing=True); c.materials.append(m)
    o = bpy.data.objects.new("text", c); o.location = loc; o.rotation_euler = [math.radians(a) for a in (rx, ry, rz)]; bpy.context.scene.collection.objects.link(o); return o


def area(loc, to, e, size, col=(1, 1, 1), spread=None):
    L = bpy.data.lights.new("l", "AREA"); L.energy, L.size, L.color = e, size, col; o = bpy.data.objects.new("l", L); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)
def bulb(loc, e, r=.06, col=(1, .70, .38)): L = bpy.data.lights.new("p", "POINT"); L.energy, L.shadow_soft_size, L.color = e, r, col; o = bpy.data.objects.new("p", L); o.location = loc; bpy.context.scene.collection.objects.link(o)
def world(col, e): w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = hexc(col); b.inputs[1].default_value = e
def cam(loc, to, fov, blur=None):
    c = bpy.data.cameras.new("c"); c.sensor_fit = "VERTICAL"; c.angle = math.radians(fov); o = bpy.data.objects.new("c", c); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); s = bpy.context.scene; s.collection.objects.link(o); s.camera = o
    if blur: c.dof.use_dof = True; c.dof.focus_distance = blur[0]; c.dof.aperture_fstop = blur[1]


def room(w0, w1, yb, h, wall, floor, side=None, skirt="#F4EAD8", yf=-4.5):
    quad([(w0, yf, 0), (w1, yf, 0), (w1, yb, 0), (w0, yb, 0)], floor); quad([(w0, yb, 0), (w1, yb, 0), (w1, yb, h), (w0, yb, h)], wall); quad([(w0, yf, 0), (w0, yb, 0), (w0, yb, h), (w0, yf, h)], side or wall); quad([(w1, yb, 0), (w1, yf, 0), (w1, yf, h), (w1, yb, h)], side or wall); quad([(w0, yf, h), (w0, yb, h), (w1, yb, h), (w1, yf, h)], mt("#F3E6CF", .9))
    B(((w0 + w1) / 2, yb - .015, .07), (w1 - w0, .04, .14), mt(skirt), .2)


def planks(w0, w1, y0, y1, a, b): 
    m = [wood(a, b, 1), wood(b, a, 1)]; n = int((w1 - w0) / .17)
    for i in range(n): B((w0 + .17 * (i + .5), (y0 + y1) / 2, -.006), (.166, y1 - y0, .02), m[(i * 7 // 3) % 2 if i % 3 else 0], .05)


def sofa(x, y, w, col, seat=.43, arm=.17):
    m = mt(col, .85, sheen=.5, bump=.35, bscale=220); B((x, y + .02, .24), (w + .1, .84, .30), m, .3); n = max(1, round(w / .75))
    for i in range(n): cw = w / n; cx = x - w / 2 + cw * (i + .5); B((cx, y - .05, seat - .06), (cw - .01, .74, .20), m, .38); b = B((cx, y + .33, seat + .26), (cw - .01, .24, .56), m, .42); setv(b, rot(verts(b), (1, 0, 0), -10, (cx, y + .33, seat)))
    for s in (-1, 1): B((x + s * (w / 2 + arm / 2), y, .38), (arm, .86, .56), m, .42); [cyl(x + s * w / 2, y + k, 0, .10, .025, wood("#8A5A34", "#5E3A20", 2)) for k in (-.34, .36)]


def table(x, y, w, d, h, top, leg, t=.045, inset=.07):
    B((x, y, h - t / 2), (w, d, t), top, .18); [T([(x + sx * (w / 2 - inset), y + sy * (d / 2 - inset), h - t), (x + sx * (w / 2 - inset + .02), y + sy * (d / 2 - inset + .02), 0)], [.026, .017], leg) for sx in (-1, 1) for sy in (-1, 1)]


def mug(x, y, z, col, r=.042): turned(x, y, [(0, z), (r * .9, z), (r, z + .012), (r, z + .095), (r * .9, z + .097), (r * .86, z + .07), (0, z + .068)], mt(col, .3, coat=.3)); T([(x + r, y, z + .078), (x + r + .034, y, z + .062), (x + r + .030, y, z + .032), (x + r, y, z + .022)], .0075, mt(col, .3, coat=.3), 10, 18)
def pint(x, y, z, full=.8, col="#F2A31F"):
    """thick toy-glass: see-through shell, solid beer, fat foam"""
    if ("pint",) not in _M: g = _M[("pint",)] = Mat("glass", "#EAF6FF", .05, .6, coat=1.); g.b.inputs["Alpha"].default_value = .07
    turned(x, y, [(0, z + .001), (.036, z + .001), (.040, z + .014), (.050, z + .175), (.046, z + .175), (.036, z + .016), (0, z + .016)], _M[("pint",)].m); h = .018 + .135 * full; w = .0355 + .0095 * full
    turned(x, y, [(0, z + .017), (.0352, z + .018), (w, z + h), (0, z + h)], mt(col, .25, coat=.5)); turned(x, y, [(0, z + h - .001), (w, z + h - .001), (w + .002, z + h + .018), (w * .75, z + h + .028), (0, z + h + .030)], mt("#FFF6E0", .9))
def plant(x, y, z, s=1., pot="#F0704A"):
    turned(x, y, [(0, z), (.08 * s, z), (.11 * s, z + .18 * s), (.095 * s, z + .18 * s), (.09 * s, z + .15 * s), (0, z + .15 * s)], mt(pot, .6)); rs = np.random.default_rng(3)
    for i in range(13): a = i * 2.4; l = (.34 + .22 * rs.random()) * s; d = V(math.cos(a), math.sin(a), 0); T([V(x, y, z + .15 * s), V(x, y, z + .15 * s + l * .6) + d * l * .22, V(x, y, z + .15 * s + l * .85) + d * l * .62], [.012 * s, .050 * s, .006 * s], mt("#3E9A5A" if i % 3 else "#6CBF5E", .5), 10, 16, up=(0, 0, 1), flat=.16)
def frame_(x, y, z, w, h, cols, rim="#2B3350"):
    B((x, y, z), (w, .03, h), mt(rim, .5), .06); B((x, y - .012, z), (w - .05, .02, h - .05), mt(cols[0], .8), .04); S((x - w * .12, y - .016, z + h * .08), (w * .22, .010, w * .22), mt(cols[1], .8)); S((x + w * .14, y - .018, z - h * .14), (w * .24, .010, w * .13), mt(cols[2], .8))
def pendant(x, y, z, top, shade="#FFB52E", e=22, r=.15):
    T([(x, y, z + .1), (x, y, top)], .006, mt("#20243A")); turned(x, y, [(.03, z + .16), (.05, z + .15), (r, z), (r * .96, z), (.045, z + .14), (0, z + .145)], mt(shade, .4, coat=.3)); S((x, y, z + .03), .042, glow("#FFE2A8", 9)); bulb((x, y, z - .05), e)
def window(x, y, z, w, h, sky, e, rim="#F4EAD8", night=False, seed=1):
    quad([(x - w / 2, y + .03, z - h / 2), (x + w / 2, y + .03, z - h / 2), (x + w / 2, y + .03, z + h / 2), (x - w / 2, y + .03, z + h / 2)], glow(sky, e)); rs = np.random.default_rng(seed)
    for i in range(7):                                                   # a simple street skyline
        bw = w / 6.2; bx = x - w / 2 + bw * i * .93 + bw / 2; bh = h * (.28 + .34 * rs.random()); quad([(max(bx - bw / 2, x - w / 2), y + .02, z - h / 2), (min(bx + bw / 2, x + w / 2), y + .02, z - h / 2), (min(bx + bw / 2, x + w / 2), y + .02, z - h / 2 + bh), (max(bx - bw / 2, x - w / 2), y + .02, z - h / 2 + bh)], glow(["#2C3A6B", "#3A2F66", "#24406E"][i % 3] if night else ["#F2A07A", "#F7C98C", "#8FC3CF"][i % 3], .5 if night else 1.0))
        for k in range(8):
            wx, wz = bx + bw * (.28 if k % 2 else -.28), z - h / 2 + .09 + (k // 2) * .13
            if wz < z - h / 2 + bh - .05 and abs(wx - x) < w / 2 - .03 and rs.random() > .3: B((wx, y + .015, wz), (.045, .004, .06), glow("#FFC766" if night else "#FFF6DD", 2.2 if night else 1.0), .1)
    for a in (-1, 0, 1): B((x + a * w / 2, y, z), (.05 if a else .03, .07, h + .05), mt(rim), .15)
    for a in (-1, .25, 1): B((x, y, z + a * h / 2), (w + .05, .07, .05 if abs(a) == 1 else .03), mt(rim), .15)
    B((x, y - .05, z - h / 2 - .035), (w + .16, .16, .035), mt(rim), .15)
def sit(a, seat, y=-.40, spread=.14, **k): a.pose(**{**dict(hips=(0, 0, seat + .085 - a.leg), fL=(spread, y, 0), fR=(-spread, y, 0), ftL=12, ftR=-12), **k})
def act(who, loc, rz=0): a = Actor(who, CAST[who]); a.root.location = loc; a.root.rotation_euler = (0, 0, math.radians(rz)); return a
def toast(p, d=(0, 0, 1), bite=True): B(p, (.10, .022, .095), mt("#C98B3C", .8), .35); B((p[0], p[1] - .006, p[2]), (.083, .018, .078), mt("#F6DDA0", .9), .35)


# =============================================================== the style frames
def flat():
    """Gaz eats toast on the sofa while the toaster burns; Finn loses it"""
    planks(-2.2, 2.2, -4, 1.5, "#C98A4E", "#A96B36"); room(-1.75, 1.95, 1.5, 2.65, mt("#FFDFA6", .9), mt("#B07840"), mt("#4A58A8", .9)); quad([(-1.75, 1.49, 1.0 * 0), (-.2, 1.49, 0), (-.2, 1.49, 2.65), (-1.75, 1.49, 2.65)], mt("#4A58A8", .9))
    S((-.1, -.35, .006), (1.15, .85, .014), mt("#F4E3C0", .95, sheen=.5, bump=.8, bscale=90)); S((-.1, -.35, .012), (.92, .66, .014), mt("#E8603C", .95, sheen=.5, bump=.8, bscale=90)); S((-.1, -.35, .018), (.66, .46, .014), mt("#2FA39A", .95, sheen=.5, bump=.8, bscale=90))
    sofa(-.48, .62, 1.20, "#E2633F"); window(-.55, 1.46, 1.72, .95, .95, "#3A4A9A", 1.0, night=True); B((-.80, .78, .70), (.34, .14, .34), mt("#FFB52E", .9, sheen=.5), .4)
    oak, leg = wood("#D9A060", "#B87C3E"), mt("#6E4526"); table(-.18, -.52, .96, .46, .36, oak, leg); mug(-.58, -.46, .36, "#3E78B5"); mug(-.56, -.62, .36, "#FFB52E"); T([(.20, -.44, .42), (.34, -.36, .30), (.42, -.10, .03), (.9, .4, .015), (1.3, .9, .02)], .009, mt('#20243A'), 8, 40)
    S((-.28, -.66, .385), (.085, .055, .024), mt("#2A2E44", .4)); [S((-.28 + s * .03, -.67, .41), (.014, .014, .010), mt(c, .4)) for s, c in ((-1, "#E8603C"), (1, "#3FD0A0"))]
    cab, cn = mt("#7DB58C", .6), wood("#E0AE6C", "#C08A48")                       # the kitchen corner, on fire
    for i in range(3): B((.75 + i * .46, 1.20, .43), (.45, .56, .84), cab, .08); S((.75 + i * .46 + .15, .91, .70), .016, mt("#E9C46A", .3, metal=1.)); B((.75 + i * .46, 1.32, 2.02), (.45, .34, .62), cab, .08)
    B((1.25, 1.18, .88), (1.48, .62, .045), cn, .1); [B((.56 + .155 * i, 1.487, 1.0 + .105 * j), (.148, .012, .098), mt("#F7F1E4" if (i * 3 + j * 5) % 7 else "#2FA39A", .25, coat=.4), .12) for i in range(10) for j in range(7)]
    tx, ty, tz = .06, -.50, .36; B((tx, ty, tz + .10), (.30, .19, .20), mt("#E9E4DA", .25, metal=.6), .35); [B((tx, ty + s * .035, tz + .20), (.20, .022, .012), mt("#15151A"), .2) for s in (-1, 1)]; B((tx + .158, ty, tz + .12), (.02, .03, .03), mt("#E8603C"), .3); turned(1.52, 1.1, [(0, .905), (.085, .905), (.09, .93), (.065, 1.09), (.03, 1.11), (0, 1.11)], mt("#E8603C", .3, coat=.4))
    rs = np.random.default_rng(5)
    for k, (w, c, e) in enumerate(((1., "#FF5A14", 1.1), (.66, "#FF9A1E", 1.5), (.36, "#FFE07A", 1.9))):                     # three nested cartoon flames
        for dx, hh, r_, bend_ in ((-.055, .24, .042, -.03), (.0, .36, .052, .02), (.06, .22, .040, .035)): T([(tx + dx, ty - .012 * k, tz + .18), (tx + dx * 1.15, ty - .012 * k, tz + .19 + hh * .30 * w), (tx + dx * .9 + bend_ * .6, ty - .012 * k, tz + .19 + hh * .68 * w), (tx + dx + bend_ * 1.4, ty - .012 * k, tz + .19 + hh * w)], [r_ * .8 * w, r_ * 1.1 * w, r_ * .55 * w, .003], glow(c, e), 16, 24)
    sm = []
    for i in range(46): t = i / 45; a = i * 2.4; R_ = .035 + .17 * t; sm.append(ball((tx + .03 + .16 * t + R_ * .75 * math.cos(a), ty + .12 + .28 * t + R_ * .6 * math.sin(a), tz + .58 + 1.32 * t ** .8), .036 + .085 * t * (.7 + .5 * rs.random()), 14, 9))
    blob("smoke", sm, .016, mt("#6E6A82", 1.), 4)
    bulb((tx, ty - .10, tz + .42), 11, .1, (1, .42, .12)); T([(-1.42, .95, 0), (-1.42, .95, 1.5)], .014, mt("#20243A")); S((-1.42, .95, .02), (.15, .15, .02), mt("#20243A")); turned(-1.42, .95, [(.17, 1.44), (.11, 1.74), (.105, 1.74), (.165, 1.44)], glow("#FFC978", 1.6)); bulb((-1.42, .95, 1.58), 24)
    g = act("gaz", (-.50, .40, 0), 8); sit(g, .47, -.44, .17, lean=-15, bend=14, head=(-4, 8, -7), shrug=-.2, R=(-.10, -.33, .90), Rh=((.35, -.55, .75), (.2, .8, .4)), curlR=.55, thumb=.7, L=(.33, -.16, .66), Lh=((.25, -.95, -.15), (0, -.1, -1)), curlL=.15); g.face.set(smile=.35, smile_r=.2, puff=.6, press=.3, lid=.06, gx=.3, brow_in=.3)
    w = g.root.matrix_basis @ Vector(at_(g, "haR", .11, (0, -.02, .02))); toast(tuple(w))
    f = act("finn", (.58, .18, 0), -26); f.stance(lean=10, bend=6, twist=10, head=(-4, 8, -4), L=(.30, -.16, 1.62), R=(-.30, -.12, 1.60), Lp=(1, .2, -.2), Rp=(-1, .2, -.2), Lh=((-.15, -.1, 1), (-1, -.3, 0)), Rh=((.15, -.1, 1), (1, -.3, 0)), curl=.10, fL=(.17, -.08, 0), fR=(-.16, .10, 0), shrug=.8); f.face.set(open=.95, width=1.15, down=.3, lid=-.35, brow_in=1.1, brow_out=.2, gx=-.35, gy=-.55)
    world("#8E9AD8", .30); area((-1.3, -3.4, 2.5), (0, .2, 1.0), 120, 1.4, (1, .86, .68)); area((1.8, -2.6, 1.6), (.2, .3, 1), 38, 1.4, (.62, .76, 1)); area((1.2, 1.35, 2.4), (.5, 0, 1.3), 45, .6, (1, .62, .32)); cam((.10, -4.75, 1.42), (.04, .2, 1.05), 37)


def at_(a, bone, along, off=(0, 0, 0)): p, q = a.R[bone]; v = p + unit(q - p) * along + V(*off); m = a.M[bone]; return tuple(m[:3, :3] @ v + m[:3, 3])


def pub():
    """Mo has bought a round for a stranger's wedding; Nia enjoys every second"""
    planks(-2.2, 2.2, -4, 1.7, "#8A4F2C", "#6E3A1E"); room(-1.8, 1.8, 1.7, 2.75, mt("#B5452F", .9), mt("#7A4526"), mt("#A33C2A", .9), "#4A2616"); dk, md = wood("#7A4020", "#552A12"), wood("#9A5A2E", "#6E3A1A")
    B((0, 1.05, .52), (3.4, .50, 1.04), dk, .05); B((0, 1.0, 1.06), (3.5, .62, .06), md, .15); [B((-1.35 + i * .54, .785, .54), (.44, .03, .76), md, .08) for i in range(6)]
    for j, z in enumerate((1.45, 1.86)):
        B((0, 1.56, z), (2.7, .22, .035), md, .1)
        for i in range(17): x = -1.22 + i * .152; h = .17 + .07 * ((i * 5 + j * 3) % 4) / 3; c = ["#2FA39A", "#FFB52E", "#8E3F8C", "#3FA34D", "#E8603C", "#3E78B5"][(i * 5 + j * 2) % 6]; turned(x, 1.55, [(0, z + .018), (.036, z + .018), (.038, z + .03), (.038, z + h * .62), (.014, z + h * .80), (.014, z + h), (0, z + h)], mt(c, .12, coat=.7))
    for x in (-.55, .62): T([(x, .92, 1.08), (x, .92, 1.34)], .018, mt("#E0AE4A", .25, metal=1.)); T([(x, .93, 1.34), (x, .80, 1.36), (x, .76, 1.28)], .012, mt("#E0AE4A", .25, metal=1.), 10, 14); T([(x, .92, 1.36), (x, .92, 1.52)], [.014, .022], mt(["#3FA34D", "#3E78B5"][x > 0], .4))
    gl = mt("#2F8F5E", .45, coat=.3, sheen=.2); [B((s * 1.30, .15, .62), (.24, 1.3, 1.24), gl, .2) for s in (-1, 1)]; top = wood("#C07A3C", "#8F5424"); cyl(0, -.42, .02, .74, .05, mt("#20243A")); S((0, -.42, .02), (.30, .26, .03), mt("#20243A")); B((0, -.42, .76), (1.24, .62, .05), top, .3)
    for x in (-.62, 0, .62): pendant(x, .35 if x else .6, 2.12, 2.75, ["#FFB52E", "#2FA39A", "#FFB52E"][round(x / .62) + 1], 20)
    z = .786; [pint(x, y, z, f) for x, y, f in ((-.12, -.36, .85), (.03, -.24, .9), (.02, -.50, .8), (-.24, -.56, .15), (.50, -.34, .9))]; [cyl(x, y, z - .002, z + .002, .055, mt("#F7E6C4", .9)) for x, y in ((-.12, -.36), (.02, -.50), (.50, -.34))]
    n = act("nia", (-.40, .05, 0), 10); sit(n, .50, -.38, .11, lean=8, head=(0, 22, -8), L=(.10, -.34, .93), Lh=((-.55, -.2, .8), (-.3, .6, -.7)), curlL=.25, R=(-.10, -.36, .86), Rh=((.9, -.3, .05), (0, 0, -1)), curlR=.15); n.face.set(smile=.65, smile_l=.3, lid=.18, brow_l=.9, gx=.55, press=.25)
    m = act("mo", (.38, .05, 0), -10); sit(m, .50, -.42, .12, lean=6, bend=4, shrug=.9, head=(6, -6, 5), L=(.13, -.46, 1.00), R=(-.13, -.46, .98), Lp=(1, .2, -.6), Rp=(-1, .2, -.6), Lh=((-.35, -.2, .9), (-.5, .6, .1)), Rh=((.35, -.2, .9), (.5, .6, .1)), curl=.55, thumb=.7); m.face.set(open=.75, width=.8, pucker=.25, down=.2, lid=-.4, brow_in=1.1, brow_out=.5, gy=-.5)
    a, b = [np.array(m.root.matrix_basis @ Vector(at_(m, k, .10))) for k in ("haR", "haL")]; c = (a + b) / 2 + V(0, -.02, .0); u = unit(b - a) * .075; pr = spline([c + V(0, 0, .05), c, c + V(0, -.02, -.10), c + V(-.01, -.04, -.19), V(c[0] - .03, -.60, z + .012), V(c[0] - .07, -.755, z + .012), V(c[0] - .08, -.80, z - .10), V(c[0] - .08, -.81, z - .46)], 70); v = np.concatenate([pr - u, pr + u]); obj("bill", v, [(i, i + 1, 71 + i, 70 + i) for i in range(69)], mt("#FFF8E8", .9))
    for i in range(4, 66, 2): p = pr[i]; t = unit(pr[i + 1] - pr[i - 1]); nn = np.cross(unit(u), t); nn = nn * (-1 if nn[1] > 0 or (abs(nn[1]) < .3 and nn[2] < 0) else 1); w = (.3 + .35 * ((i * 7) % 5) / 4); q = p + nn * .002; quad([q - u * .8 - t * .0035, q - u * .8 + u * w * 1.6 - t * .0035, q - u * .8 + u * w * 1.6 + t * .0035, q - u * .8 + t * .0035], mt("#3A3F55" if i % 10 else "#E8403C"))
    world("#E8A070", .25); area((-1.2, -3.2, 2.5), (0, 0, 1.1), 105, 1.3, (1, .84, .66)); area((1.7, -2.4, 1.5), (.1, 0, 1.1), 40, 1.3, (.66, .78, 1)); area((0, 1.3, 2.6), (0, -.1, 1.3), 60, 1.0, (1, .74, .44)); cam((0, -4.15, 1.50), (0, .0, 1.10), 36.5)


def cafe():
    """Pilot 1: Ruth has the CV and a ringing phone; Finn does not speak French; Gaz just wanted lunch"""
    planks(-2.4, 2.4, -4, 1.9, "#E0B078", "#C8935A"); room(-1.9, 1.9, 1.9, 2.8, mt("#FFC79A", .9), mt("#D8A468"), mt("#FFD9AE", .9), "#1F6B52"); window(-.62, 1.86, 1.62, 1.35, 1.25, "#BFE6F7", 1.5, "#1F6B52"); B((.95, 1.84, 1.10), (.86, .07, 2.2), mt("#1F6B52", .5), .06); B((.95, 1.80, 1.45), (.62, .03, 1.25), glow("#CDEBF5", 1.1), .06); S((1.26, 1.77, 1.02), .035, mt("#E0AE4A", .25, metal=1.)); S((.95, 1.72, 2.34), (.055, .055, .06), mt("#E0AE4A", .25, metal=1.))
    plant(-1.45, 1.45, 0, 1.5, "#2FA39A"); teal = mt("#1E8F8C", .6, sheen=.4); oak, leg = wood("#E0A862", "#BE8140"), mt("#1F6B52", .5)
    for x in (-.55, .55): pendant(x, .55, 2.20, 2.8, ["#FF8A4A", "#FFB52E"][x > 0], 12)
    def chair(x, y, s): B((x, y, .45), (.42, .42, .05), oak, .3); [T([(x + a * .17, y + b * .17, .44), (x + a * .19, y + b * .19, 0)], [.02, .015], leg) for a in (-1, 1) for b in (-1, 1)]; B((x + s * .20, y, .82), (.04, .40, .26), teal, .35); [T([(x + s * .18, y + b * .16, .45), (x + s * .20, y + b * .16, .80)], .015, leg) for b in (-1, 1)]
    chair(-.55, -.12, -1); chair(.55, -.12, 1); B((0, -.38, .735), (.84, .62, .045), oak, .25); cyl(0, -.38, .02, .71, .045, leg); S((0, -.38, .02), (.28, .24, .03), leg); B((.05, 1.10, .735), (.78, .55, .045), oak, .25); cyl(.05, 1.10, .02, .71, .045, leg); z = .758
    g = act("gaz", (.02, 1.52, 0), 0); sit(g, .47, -.40, .16, lean=8, bend=12, head=(-2, -6, 9), L=(.24, -.42, .80), Lh=((-.7, -.6, .1), (0, 0, -1)), R=(-.14, -.40, 1.04), Rh=((.5, -.15, .9), (.3, .8, 0)), curlR=.6, curlL=.2, thumb=.6); g.face.set(smile=.25, lid=.05, gx=-.2, gy=-.1, brow_in=.35, puff=.35)
    w = np.array(g.root.matrix_basis @ Vector(at_(g, "haR", .10))); [T([w + V(.012 * i - .01, -.03, -.02), w + V(.016 * i - .004, -.05, .09 + .01 * i)], .008, mt("#FFC94A", .7), 8) for i in range(3)]; turned(.20, .98, [(0, z), (.10, z), (.14, z + .03), (.132, z + .032), (0, z + .014)], mt("#FFF8E8", .3, coat=.3)); rs = np.random.default_rng(2)
    for i in range(22): a = rs.random() * 6.28; p = V(.20 + .06 * math.cos(a), .98 + .05 * math.sin(a), z + .03 + .03 * rs.random()); d = V(math.cos(a * 3), math.sin(a * 3), .5) * .035; T([p - d, p + d], .008, mt("#FFC94A", .7), 8)
    f = act("finn", (-.53, -.14, 0), 30); sit(f, .50, -.40, .11, lean=4, head=(2, 14, 7), R=(-.20, -.20, .93), Rh=((.9, -.3, .4), (.1, .9, -.3)), Rp=(-1, .3, -.3), curlR=.45, L=(.20, -.36, .82), Lh=((-.1, -.95, 0), (0, 0, -1)), curlL=.15, shrug=.5); f.face.set(open=.22, teeth=1, width=1.5, smile=.75, lid=-.3, brow_in=1.0, brow_out=.2, gx=.35)
    r = act("ruth", (.53, -.14, 0), -30); sit(r, .52, -.36, .10, lean=6, head=(2, -12, 2), R=(-.14, -.36, 1.02), Rh=((.05, -1, .25), (.95, .1, .3)), curlR=.55, thumb=.5, L=(.16, -.34, .82), Lh=((-.5, -.85, -.05), (0, 0, -1)), curlL=.12); r.face.set(press=.4, smile_l=.35, lid=.15, brow_r=.9, brow_l=-.15)
    p = np.array(r.root.matrix_basis @ Vector(at_(r, "haR", .12))); ph = B((0, 0, 0), (.085, .016, .17), mt("#20243A", .25, coat=.5), .25); sc_ = B((0, -.008, .0), (.074, .006, .150), glow("#57E08A", 1.4), .15); [setattr(o, "location", p + V(-.035, -.035, .045)) or setattr(o, "rotation_euler", (0, 0, math.radians(-34))) for o in (ph, sc_)]; [T([p + V(-.035, -.05, .045) + V(s * (.085 + .03 * i), 0, -.05 + .0), p + V(-.035, -.05, .045) + V(s * (.10 + .035 * i), 0, 0), p + V(-.035, -.05, .045) + V(s * (.085 + .03 * i), 0, .05)], .005, glow("#FFF2C0", 1.2), 8, 12) for s in (-1, 1) for i in range(2)]
    top_ = lambda u, w, h=0.: V(-.02 + u, -.56 + w * .82, z + .010 + (w + .15) * .57 + h)                # the CV leans on the mug, facing us
    quad([top_(-.155, -.15), top_(.155, -.15), top_(.155, .17), top_(-.155, .17)], mt("#FFFDF6", .8)); tl = math.degrees(math.atan2(.57, .82)); [text(t, tuple(top_(0, w) + V(0, -.57, .82) * .009), q, mt(c), tl) for t, w, q, c in (("FINN'S CV", .125, .040, "#E8403C"), ("FLUENT", .045, .066, "#20243A"), ("FRENCH", -.030, .066, "#20243A"), ("(VERY)", -.100, .040, "#2FA39A"))]
    mug(-.02, -.36, z, "#FFB52E"); mug(-.30, -.36, z, "#FFF8E8"); mug(.33, -.40, z, "#2FA39A")
    world("#FFE9CF", .45); area((-1.4, -3.3, 2.6), (0, 0, 1.0), 110, 1.5, (1, .93, .84)); area((1.8, -2.4, 1.6), (0, 0, 1.0), 42, 1.4, (.78, .88, 1)); area((-.6, 1.7, 2.3), (0, 0, 1.0), 70, 1.2, (.9, .96, 1)); cam((0, -4.35, 1.68), (0, .1, .98), 36)


def reception():
    """Mo pressed Print All. Nia has stopped asking questions."""
    quad([(-2.4, -4.5, .001), (2.4, -4.5, .001), (2.4, 2, .001), (-2.4, 2, .001)], mt("#8FA8C9", .95, sheen=.4, bump=.6, bscale=120)); room(-1.9, 1.9, 1.8, 2.7, mt("#FFE6BF", .9), mt("#8FA8C9"), mt("#F7C98C", .9)); B((1.15, 1.76, 1.05), (.86, .06, 2.1), wood("#E0A862", "#BE8140", 2), .05); S((.82, 1.71, 1.0), .035, mt("#9AA3B5", .25, metal=1.)); frame_(-.95, 1.77, 1.75, .62, .78, ("#FFB52E", "#E8603C", "#2FA39A")); frame_(-.12, 1.77, 1.82, .48, .60, ("#2FA39A", "#FFF0CF", "#8E3F8C"))
    nv = mt("#2B3A78", .5, coat=.2); B((-.55, .12, .50), (1.5, .46, 1.0), nv, .08); B((-.55, .09, 1.02), (1.6, .58, .05), wood("#E0A862", "#BE8140"), .2); [B((-1.15 + .2 * i, -.125, .50), (.10, .03, .82), mt("#3E55A8", .5), .2) for i in range(7)]; plant(-1.16, .12, 1.045, .62, "#E8603C")
    S((-.14, .02, 1.066), (.085, .07, .03), mt("#20243A", .4)); T([(-.23, .02, 1.09), (-.20, .02, 1.125), (-.08, .02, 1.125), (-.05, .02, 1.09)], [.024, .014, .014, .024], mt("#20243A", .4), 12, 20)
    px, py = .78, .62; B((px, py, .36), (.52, .46, .72), mt("#DDE3EC", .5), .12); B((px, py, .80), (.56, .48, .18), mt("#F7F4EC", .45), .2); B((px, py - .235, .78), (.40, .03, .05), mt("#20243A"), .2); S((px + .19, py - .235, .84), .012, glow("#FF3B30", 6)); pa, ln = mt("#FFFEF8", .85), mt("#9AA6C4"); rs = np.random.default_rng(11)
    def sheet(p, rx, ry, rz):
        g = np.linspace(-1, 1, 7); v = np.array([(x * .085, y * .12, .016 * math.sin(x * 2 + rx) + .014 * y * y) for y in g for x in g]); v = rot(rot(rot(v, (1, 0, 0), rx), (0, 1, 0), ry), (0, 0, 1), rz) + V(*p); obj("sheet", v, [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(6) for j in range(6)], pa)
    for i in range(34): t = i / 33; a = rs.random(); sheet((px - .05 - .55 * a * t + .28 * t * (1 - a), py - .30 - .85 * t * rs.random(), .84 + 1.35 * math.sin(math.pi * min(1, t * 1.15)) * (.5 + .5 * rs.random())), rs.random() * 150 - 40, rs.random() * 80 - 40, rs.random() * 360)
    for i in range(60): a = rs.random() * 6.28; r_ = .62 * rs.random() ** .5; sheet((.52 + r_ * math.cos(a), -.25 + .55 * r_ * math.sin(a), .018 + .10 * (1 - r_ / .62) * rs.random() + .012 * (i % 5)), rs.random() * 14 - 7, rs.random() * 14 - 7, rs.random() * 360)
    n = act("nia", (-.38, .62, 0), 10); n.stance(hips=(0, 0, 0), sway=0, lean=12, head=(-2, 10, -14), R=(-.17, -.52, 1.075), Rh=((.8, -.5, 0), (0, 0, -1)), L=(.10, -.47, 1.21), Lp=(.7, .1, -1), Lh=((-.25, -.05, 1), (-.5, .8, 0)), curlL=.45, curlR=.15); n.face.set(lid=.34, press=.45, smile=-.25, brow_r=.5, brow_l=.1, gx=.55)
    m = act("mo", (.42, -.12, 0), 10); m.stance(lean=-3, bend=4, shrug=1., head=(2, 14, 7), L=(.20, -.36, 1.06), R=(-.20, -.36, 1.06), Lp=(.7, .6, -.6), Rp=(-.7, .6, -.6), Lh=((-.55, -.8, .0), (0, 0, 1)), Rh=((.55, -.8, .0), (0, 0, 1)), curl=.2); m.face.set(open=.30, teeth=1, width=1.45, smile=.8, lid=-.3, brow_in=1.1, brow_out=.3, gx=-.45)
    for i in range(16): sheet((.42 + .02 * math.sin(i * 2.1), -.45, 1.10 + .012 * i), 4 * math.sin(i), 4 * math.cos(i * 1.7), 8 * math.sin(i * 1.3))
    world("#E4EEFF", .5); area((-1.5, -3.3, 2.6), (0, 0, 1.1), 110, 1.5, (1, .95, .88)); area((1.8, -2.2, 1.6), (.1, 0, 1.1), 42, 1.4, (.78, .88, 1)); area((0, 1.0, 2.65), (0, .2, 1.2), 55, 1.4, (.92, .96, 1)); cam((.16, -4.65, 1.52), (.16, .2, 1.06), 37)


SCENES = dict(flat=flat, pub=pub, cafe=cafe, reception=reception)
