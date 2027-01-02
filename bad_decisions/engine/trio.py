"""Nia, Mo and Ruth in the locked toy style (owner approved demo revision 2, 2027-01-02): Finn's and Gaz's construction, materials and
light; identities from the Visual Prompt Bible C03-C05. cast_line() stands all five next to each other."""
import math
import numpy as np
from geo import *
import bpy
import sets, gaz3, finn
from finn import Finn, FINN
from toy import Toy

LOOK = dict(beard3=([0, .3], [-.5, -.5], .01), coat=.12, hand=1.10, rest=48, ear_z=-.008, lip_k=.45, lid_t=.10, bag_t=.05, iris_r=.46)
NIA = {**LOOK, **dict(age=27, style="puff", seed=31, h=1.205, leg=.250, neck=.060, hs=1.24, sh=.118, hip=.076, arm_r=.046, arm=1.03, neck_r=.060, hand_k=1.28, ear=.95, skin="#8A4A2A", blush="#C2452F", blush_k=.35, lip="#B23A4A", lip_k=.80, lip_up=.0065, lip_lo=.0095,
    hair="#1F1316", brow_col="#170D0E", lash="#0E0809", lash_w=.0062, iris="#7A4218", iris2="#E09A42",
    blobs=[((0, .012, .050), (.142, .142, .145), 2.3, .05), ((.060, -.046, -.060), (.082, .088, .080), 2, .07), ((0, -.044, -.118), (.078, .082, .066), 2, .06)], front=-.142, nose3=(0, -.032, .0225, .0185, .010),
    eye=(.0640, -.098, .030), re=.0610, mouth_z=-.102, mouth_w=.50, lid_up=.66, lid_lo=-.62, lid0=.16, slant=.16, lid_col="#6E2F4E", bag_col="#7C4028", ck=(.092, -.058),
    brow=dict(w=.0125, x0=.020, x1=.108, arch=.016, drop=.006, dz=.008, z=.073), torso=[[.134, .136, .112, .118, .124, .104, .074], [.100, .100, .090, .102, .100, .080, .060], [.110, .108, .088, .090, .094, .080, .062]],
    top=dict(col="#FFB21E", rib="#E88A10", kind="denim", hem=.030, bag=.026, fold=.0105, rise=.010, sleeve=[1.14, 1.24, 1.20, 1.18, 1.18, 1.30, 1.22, 1.06], seam="#B8680A", stitch="#FFF0C0", hem_h=.040, cuff_h=.042, open=(.050, .036, .048), tee="#8E3F9C", zipc="#F4F1EA"),
    legs=dict(col="#2F3A78", r=[.088, .078, .068, .064, .058], rib="#20285A", fold=.0060, kind="denim"), shoe=dict(kind="trainer", len=.262, w=.064, col="#FFF6E6", trim="#8E3F9C", sole="#FFF8EA", lace="#FFB21E", flash="#1FA39A"),
    stance=dict(hips=(.022, -.004, -.008), sway=5, lean=-2, head=(2, -9, -5), curl=.25, ftL=16, ftR=-8), mood=dict(smile_l=.45, brow_l=.95, brow_r=-.15, lid_r=.16, press=.15, gx=-.15))}
MO = {**LOOK, **dict(age=30, style="comb", seed=44, h=1.375, leg=.285, neck=.072, hs=1.27, sh=.116, hip=.064, arm_r=.044, arm=1.10, neck_r=.058, hand=1.16, hand_k=1.42, ear=1.32, skin="#D98E52", blush="#E4603A", blush_k=.35, lip="#B8583F", lip_up=.003, lip_lo=.006,
    hair="#2B1A20", brow_col="#20131A", lash="#20131A", iris="#5E8A22", iris2="#C6DC5A", iris_r=.38,
    blobs=[((0, .012, .062), (.126, .134, .150), 2.4, .05), ((0, -.018, -.088), (.110, .116, .116), 2.5, .07), ((0, -.046, -.176), (.060, .066, .048), 2, .06)], front=-.138, nose3=(0, -.036, .0235, .040, .020),
    eye=(.0610, -.092, .046), re=.0620, mouth_z=-.120, mouth_w=.58, lid_up=.92, lid_lo=-.74, lid0=.0, slant=-.03, lid_col="#C27840", bag_col="#C47A44", ck=(.084, -.072), tache_g=.145,
    brow=dict(w=.0135, x0=.016, x1=.100, arch=.024, drop=.014, dz=.012, z=.078), torso=[[.104, .108, .106, .110, .116, .100, .072], [.086, .090, .088, .090, .090, .074, .058], [.092, .092, .086, .088, .090, .076, .060]],
    top=dict(col="#E0432E", rib="#FFC22E", kind="knit", hem=-.045, bag=.024, fold=.0100, rise=.010, sleeve=[1.14, 1.22, 1.18, 1.16, 1.18, 1.28, 1.20, 1.06], seam="#9E2A1C", stitch="#FFE6BE", hem_h=.046, cuff_h=.046, open=(.034, .034, .050), tee="#FFF0CF", zipc="#FFF0CF"),
    legs=dict(col="#C9A94A", r=[.070, .064, .060, .058, .054], rib="#9E8230", fold=.0058, kind="denim"), shoe=dict(kind="trainer", len=.300, w=.066, col="#2F55B0", trim="#FFF0CF", sole="#FFF8EA", lace="#FFC22E", flash="#E0432E"),
    stance=dict(lean=7, hips=(0, -.004, -.006), head=(-4, 5, 5), curl=.12, shrug=.5, ftL=10, ftR=-10), mood=dict(brow_in=.9, brow_out=.5, lid=-.22, smile=.75, open=.42, width=1.12))}
RUTH = {**LOOK, **dict(age=43, style="bob", seed=57, h=1.165, leg=.225, neck=.056, hs=1.29, sh=.128, hip=.084, arm_r=.053, arm=1.0, neck_r=.070, hand_k=1.26, ear=.95, skin="#FFC29A", blush="#F47862", blush_k=.40, lip="#D03A56", lip_k=.85, lip_up=.0050, lip_lo=.0075, freckles="#D06A3C",
    hair="#B8361C", brow_col="#8A2614", lash="#4A1A12", lash_w=.0045, iris="#2F9A62", iris2="#A6E07A",
    blobs=[((0, .012, .040), (.152, .148, .142), 2.5, .05), ((.060, -.036, -.074), (.096, .100, .084), 2, .07), ((0, -.030, -.118), (.100, .096, .062), 2.4, .06)], front=-.148, nose3=(0, -.034, .0245, .0215, .010),
    eye=(.0650, -.104, .028), re=.0580, mouth_z=-.104, mouth_w=.46, lid_up=.62, lid_lo=-.56, lid0=.30, slant=.04, bag_t=.09, lid_col="#4E8F96", bag_col="#E89A7C", ck=(.096, -.062), glasses="#7A2E5C",
    brow=dict(w=.0125, x0=.020, x1=.106, arch=.010, drop=.008, dz=.010, z=.086), torso=[[.144, .150, .138, .142, .146, .120, .082], [.118, .124, .112, .124, .120, .092, .066], [.120, .120, .104, .106, .108, .092, .068]],
    top=dict(col="#3B4A9A", rib="#2A3578", kind="knit", hem=-.050, bag=.028, fold=.0100, rise=.014, sleeve=[1.14, 1.22, 1.18, 1.18, 1.18, 1.26, 1.18, 1.04], seam="#232C66", stitch="#FFC22E", hem_h=.044, cuff_h=.044, open=(.040, .040, .052), tee="#14A39A", zipc="#FFC22E"),
    legs=dict(col="#3A2E48", r=[.090, .082, .074, .070, .064], rib="#2A2036", fold=.0055, kind="denim"), shoe=dict(kind="trainer", len=.255, w=.064, col="#B02444", trim="#7A1430", sole="#FFE6C8", lace="#FFC22E", flash="#FFC22E"),
    stance=dict(hips=(0, -.004, -.006), head=(5, 6, 3), curl=.20, ftL=12, ftR=-12), mood=dict(press=.15, smile=-.12, brow_r=.85, brow_l=-.25, gx=.1))}


class Trio(Finn):
    """Finn's open jacket over a T-shirt; each of them gets their own hair and one thing nobody else has"""
    def _hm(s, **k): return Mat(s.who + "_hairm", s.c["hair"], .58, .35, sheen=.25, bump=.5, bscale=150, **k).m
    def _up(s, F): return lambda a, e, out=0.: (lambda d: d * (F.r(d) + out))(V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    @staticmethod
    def lock(pts, r, flat=.62, tip=.10): q = spline([V(*p) for p in pts], 26); u = np.linspace(0, 1, 26); return tube(q, r * np.interp(u, [0, .2, .6, .86, 1], [.70, 1, .95, .55 + tip, tip]), 14, up=unit(q - V(0, .02, .0)), flat=flat)

    def _hair_puff(s, F, h, c):                                      # Nia: pulled tight, then one enormous cloud
        m = s._hm(); up = s._up(F); F.clay("cap", gaz3.hairline(.150, .118, .030, -.070), .010, m, .0042); P = []; C = V(.012, .046, .285)
        for i in range(17): a = -1.55 + i * 3.1 / 16; P.append(s.lock([up(a, .78 - .34 * abs(a) ** 1.6 / 2, .006), up(a * .8, 1.10 - .10 * abs(a), .012), C * V(1, 1, .70) + V(.050 * math.sin(a), -.040 * math.cos(a), 0)], .0175, .55, .5))
        blob("nia_pull", P, .0040, m, 2, h); L = [ball(C, (.120, .108, .096))]; n = 74; rs = np.random.default_rng(5)
        for i in range(n): e = math.asin(1 - 1.72 * (i + .5) / n); a = i * 2.39996; d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); L.append(ball(C + d * V(.128, .114, .104), .030 + .018 * rs.random(), 16, 10))
        o = blob("nia_puff", L, .0046, m, 2, h); v = verts(o); setv(o, v + normals(o) * (.0060 * np.abs(np.sin(8 * nz(v, (12, 12, 12), 3.) + 40 * np.linalg.norm(v - C, axis=1))))[:, None])
        t = np.linspace(0, 2 * math.pi, 48); obj("band", *tube(np.stack([.012 + .074 * np.cos(t), .036 + .066 * np.sin(t), .198 + .016 * np.sin(t)], 1), .0145, 12, caps=False), s.fabric("band", "#1FA39A", "jersey").m, h)
        for sd in (1, -1): p = V(sd * (F.r(V(1, .05, -.35)) + .010), .004, -.075); g = s.m("brass", "#FFC22E", rough=.2, metal=1.); obj("hoop", *tube(np.stack([np.full(40, p[0]), p[1] + .026 * np.cos(np.linspace(0, 6.283, 40)), p[2] - .026 + .026 * np.sin(np.linspace(0, 6.283, 40))], 1), .0052, 10, caps=False), g, h)

    def _hair_comb(s, F, h, c):                                      # Mo: a proud side parting, one antenna that never lies down
        m = s._hm(); up = s._up(F); F.clay("cap", gaz3.hairline(.190, .150, .030, -.085), .010, m, .0044); P = []
        rs = np.random.default_rng(9)
        for i in range(46):                                          # short tufts, all swept up and to his left, tips free
            e = math.asin(1 - .46 * (i + .5) / 46); a = i * 2.39996; d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); b = d * F.r(d); k = .040 + .026 * rs.random(); w = unit(d * .55 + V(.38, .10, .85)); w2 = unit(d * .35 + V(1., -.1, .25)); P.append(s.lock([b - d * .006, b + w * k * .6, b + w * k + w2 * .022, b + w * k + w2 * .050], .0200, .75, .04))
        for i in range(6): a = 1.0 + i * .34; [P.append(s.lock([up(sd * a, .74, .004), up(sd * (a + .05), .40, .010), up(sd * (a + .10), .06, .006)], .026, .5)) for sd in (1, -1)]
        P.append(s.lock([(-.030, .050, .205), (-.040, .058, .262), (-.014, .060, .306), (.026, .052, .318)], .0145, .8, .05)); blob("comb", P, .0042, m, 2, h)
        s._t = lambda: gaz3.Gaz3.tache(s, m, .0088, -.010, .78, 1)

    def _hair_bob(s, F, h, c):                                       # Ruth: a helmet with a razor edge, tucked behind one ear
        m = s._hm(coat=.15); up = s._up(F); F.clay("cap", gaz3.hairline(.150, .130, .030, -.100), .012, m, .0044); P = []
        def panel(a, e0, zend, out, r): d = V(math.sin(a), -math.cos(a), 0); R = F.r(unit(d + V(0, 0, -.1))); return s.lock([up(a * .55, 1.18, .016), up(a * .9, e0, .030), d * (R + out) + V(0, 0, .02), d * (R + out * 1.05) + V(0, 0, (zend + .02) / 2), d * (R + out * .35) + V(0, -.012, zend)], r, .42, .45)
        for i in range(13): a = 1.10 + i * (2 * math.pi - 2.30) / 12; b = math.atan2(math.sin(a), math.cos(a)); tuck = -1.9 < b < 0; P.append(panel(b if b != 0 else .01, .62, -.118 if b > 0 else (-.07 if tuck else -.105), .040 if not tuck else .018, .040))
        for i in range(8): t = i / 7; P.append(s.lock([up(-.42, 1.02 + .30 * t, .006), up(-.05 + .1 * t, .80 + .36 * t, .018), up(.42 + .15 * t, .66 + .32 * t, .022), up(.86 + .18 * t, .46 + .22 * t, .020), up(1.18 + .16 * t, .10 + .10 * t, .014)], .027, .55, .3))
        for i in range(5): t = i / 4; P.append(s.lock([up(-.42, 1.02 + .30 * t, .006), up(-.66 - .1 * t, .82 + .2 * t, .016), up(-1.0 - .12 * t, .52 + .14 * t, .018), up(-1.32 - .14 * t, .12 + .06 * t, .010)], .026, .55, .3))
        blob("bob", P, .0044, m, 2, h); s._glasses(F, h, c)

    def _glasses(s, F, h, c):
        m = s.m("frame", c["glasses"], rough=.2, coat=.6); g = s.m("lens", "#EAF6FF", rough=.04, spec=.6); s.mats["lens"].b.inputs["Alpha"].default_value = .06; e = F.eye; r = F.re * 1.22; y = e[1] - F.re * 1.16; a = np.linspace(0, 2 * math.pi, 49); sq = lambda t: np.sign(t) * np.abs(t) ** .72
        for sd in (1, -1):
            x = sd * (e[0] + .006); pts = np.stack([x + r * 1.02 * sq(np.cos(a)), y + .020 * np.abs(np.cos(a)) * (np.cos(a) * sd > 0), e[2] + .004 + r * .86 * sq(np.sin(a)) + sd * .010 * np.cos(a) * 1.], 1); obj("rim", *tube(pts, .0068, 12, caps=False), m, h)
            obj("arm", *tube([pts[0 if sd > 0 else 24], V(sd * .172, -.060, e[2] + .018), V(sd * .178, .012, e[2] + .004)], .0055, 10, 20), m, h)
        obj("bridge", *tube([V(-e[0] + r * .92, y, e[2] + .012), V(0, y - .006, e[2] + .024), V(e[0] - r * .92, y, e[2] + .012)], .0062, 10, 16), m, h)

    def _extras(s):
        super()._extras(); c = s.c
        if c.get("style") == "comb":                                 # Mo's mustard bag, always full of bad ideas
            o = s.top; z = s.leg + .03; fr = [(-.060, s.sz + .0), (-.030, s.sz - .09), (.030, s.sz - .20), (.085, z + .05)]; p = spline([V(x, 0, q) for x, q in fr], 40); p = np.array([s.front(o, x, [q], .008)[0] for x, _, q in p]); bm = s.fabric("bag", "#FFB52E", "denim").m
            s.stick(obj("strap", *tube(p, .0125, 10, up=(0, -1, 0), flat=.35), bm), o); q = p[-1] + V(.050, .035, -.050); s.stick(blob("bag", [box(q, (.145, .075, .125), .35), box(q + V(0, -.030, .024), (.150, .030, .080), .35)], .0045, bm, 3), o); s.stick(obj("buckle", *box(q + V(0, -.050, -.006), (.026, .012, .026), .4)), o); bpy.data.objects["buckle"].data.materials.append(s.m("brassb", "#F4F1EA", rough=.2, metal=1.))

    def stance(s, **k): super().stance(**k); getattr(s, "_t", lambda: 0)()


def pose(g, who):
    P = g.sz
    if who == "nia": g.stance(R=(-.175, -.070, g.leg + .085), Rp=(-1, .55, .1), Rh=((.65, -.55, -.45), (.7, .6, .1)), curlR=.18, L=(.240, -.050, P - .30), Lh=((.1, -.2, -1), (-1, 0, 0)))
    if who == "mo": g.stance(L=(.300, -.170, P - .02), Lp=(1, .4, -.6), Lh=((.45, -.35, .85), (-.3, -1, .3)), R=(-.285, -.180, P - .06), Rp=(-1, .4, -.6), Rh=((-.45, -.45, .75), (.3, -1, .4)))
    if who == "ruth": g.stance(R=(-.185, -.070, g.leg + .095), Rp=(-1, .5, .1), Rh=((.65, -.55, -.45), (.7, .6, .1)), curlR=.2, L=(.170, -.235, P - .150), Lp=(1, .4, -.5), Lh=((-.1, -.75, .55), (0, .6, .8)), curlL=.15)


NEW = dict(nia=NIA, mo=MO, ruth=RUTH)


def still(who, close=False):
    gaz3.room(); gaz3.light(); g = Trio(who, NEW[who]); g.root.rotation_euler = (0, 0, dict(nia=.12, mo=-.10, ruth=.10)[who]); pose(g, who); hz = g.headpiv.matrix_basis.translation[2]
    z = verts(g.face.head)[:, 2] * g.c["hs"]; H = hz + z.max(); print(f"PROPORTION {who}: head {100 * (z.max() - z.min()) / H:.0f} % of {H:.2f} m (without hair)")
    sets.cam((.1, -2.1, hz + .05), (0, 0, hz + .05), 35, (1.9, 2.4)) if close else sets.cam((.0, -3.25, .84), (0, 0, .745), 37, (3.05, 1.4))


def cast_line():
    """all five together; the camera stands further back than the room is deep enough for, so the front wall is not built"""
    gaz3.room(px=9.); gaz3.light()
    f = Finn("finn", FINN); g = gaz3.Gaz3("gaz", gaz3.A["a"]); n, m, r = (Trio(k, NEW[k]) for k in ("nia", "mo", "ruth")); P = f.sz; f.stance(L=(.215, -.13, P - .30), R=(-.215, -.13, P - .30), Lh=((.1, -.6, -.7), (-1, 0, 0)), Rh=((-.1, -.6, -.7), (1, 0, 0)), curl=.35); g.stance(L=(.265, -.045, g.sz - .300), Lh=((.15, -.1, -1), (-1, 0, 0)), R=(-.265, -.045, g.sz - .300), Rh=((-.15, -.1, -1), (1, 0, 0)))
    for a, k, x, y, yaw in ((n, "nia", -1.00, .0, .25), (f, "finn", -.52, .12, .12), (g, "gaz", .0, .0, .02), (m, "mo", .53, .14, -.10), (r, "ruth", 1.00, .0, -.25)):
        a.root.location = (x, y, 0); a.root.rotation_euler = (0, 0, yaw); k in NEW and k != "mo" and pose(a, k)
    m.stance(L=(.215, -.10, m.sz - .26), R=(-.215, -.10, m.sz - .26), Lh=((.1, -.5, -.8), (-1, 0, 0)), Rh=((-.1, -.5, -.8), (1, 0, 0)), curl=.3); sets.cam((0, -3.15, .92), (0, 0, .775), 31.5, (3.1, 4.)); sets.ASPECT = .62; sets.area((-1.3, -2.6, 1.6), (-.6, 0, .8), 16, .7, (1, .78, .55)); sets.area((1.3, -2.6, 1.6), (.6, 0, .8), 16, .7, (1, .82, .66))


sets.SCENES.update({k: (lambda k=k: still(k)) for k in NEW}); sets.SCENES.update({k + "_close": (lambda k=k: still(k, True)) for k in NEW}); sets.SCENES["cast"] = cast_line
