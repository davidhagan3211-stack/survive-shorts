"""Three different artistic directions for Gaz (owner's redesign request, 2027-01-02), one shared living room.
  a LUMP  soft plush-vinyl pear: coil curls, tiny button nose, sweatshirt like a duvet
  b SLAB  hard collectible toy: squared head, flopped locs, huge grin, colour-blocked zip top
  c MELT  film-style slob: everything droops, slept-on afro, walrus moustache, knitted jumper, pyjamas, slippers"""
import math
import numpy as np
from geo import *
import bpy
import sets
from sets import mt, glow, wood, B, T, S, quad, turned, area, bulb, world, cam, mug, plant
from toy import Toy, ToyFace, crease

GAZ = dict(age=29, damp=.55, bloodshot=1., iris="#8A5220", iris2="#D99A45", iris_r=.50, blush="#C4553A", hair="#2A1A14", brow_col="#20130E", lash="#190E0C", lip="#8C4636", lip_k=.25, lip_up=.003, lip_lo=.006, hand=1.18, rest=48, ear=1.0)
A = {
 "a": {**GAZ, **dict(style="lump", h=1.175, leg=.245, neck=.063, hs=1.34, sh=.140, hip=.088, arm_r=.062, arm=.96, neck_r=.088, hand_k=1.34, skin="#B06A3E", coat=.12, seed=4,
    blobs=[((0, .012, .035), (.172, .165, .145), 2, .06), ((.088, -.048, -.062), (.112, .108, .090), 2, .07), ((0, -.030, -.092), (.120, .118, .078), 2, .06)], front=-.160, nose3=(0, -.030, .026, .0205, .006),
    eye=(.0690, -.112, .030), re=.0640, mouth_z=-.094, mouth_w=.56, lid_up=.72, lid_lo=-.56, lid0=.56, slant=-.10, lid_t=.13, bag_t=.11, lid_col="#8E4F33", bag_col="#84463A", ear_z=-.02, ck=(.10, -.060), beard3=([0, .04, .08, .12, .16, .20, .26], [-.060, -.066, -.090, -.098, -.080, -.040, .0], .070),
    brow=dict(w=.0165, x0=.022, x1=.112, arch=.010, drop=.022), torso=[[.168, .178, .180, .176, .160, .130, .090], [.150, .168, .172, .150, .128, .100, .075], [.130, .132, .124, .122, .118, .100, .075]],
    top=dict(col="#2E9E4A", rib="#217A38", kind="jersey", hem=-.060, bag=.046, fold=.0165, rise=.0, sleeve=[1.15, 1.25, 1.22, 1.24, 1.22, 1.34, 1.34, .92], toast=(.50, .100), seam="#1F7034", hem_h=.055, cuff_h=.055), legs=dict(col="#5E35A0", r=[.098, .092, .088, .086, .074], rib="#4A2786", fold=.007),
    shoe=dict(kind="_x", len=.285, w=.072, col="#F5E9D2", trim="#FF8A3C", sole="#FFF7E8", lace="#FFFFFF", flash="#7B4BC9"), stance=dict(bend=10, lean=-6, sway=-2, hips=(0, -.02, -.012), head=(4, 6, -8), shrug=-.4, curl=.28, ftL=18, ftR=-18, fL=(.115, 0, 0), fR=(-.115, 0, 0)), mood=dict(smile=.35, smile_r=.25, lid_l=.10, brow_in=.55, brow_out=-.15, gx=.10, gy=.05))},
 "b": {**GAZ, **dict(style="slab", h=1.215, leg=.270, neck=.064, hs=1.28, sh=.146, hip=.080, arm_r=.054, arm=1.02, neck_r=.080, hand_k=1.50, skin="#A35E38", coat=.35, seed=9,
    blobs=[((0, .010, .030), (.160, .150, .165), 4.2, .05), ((0, -.012, -.085), (.178, .150, .092), 4.0, .05)], front=-.155, nose3=(0, -.020, .021, .030, .010),
    eye=(.0730, -.104, .046), re=.0700, mouth_z=-.088, mouth_w=.92, teeth_max=3.2, lid_up=.80, lid_lo=-.50, lid0=.60, slant=.02, lid_t=.15, bag_t=.07, lid_col="#7A3F2A", bag_col="#7A3A34", ear_z=-.01, ear=1.15, ck=(.30, -.055), lip_k=.25, beard3=([0, .03, .06, .09, .12, .2], [-.122, -.124, -.134, -.160, -.21, -.3], .02), teeth_n=8, teeth_h=.0165, teeth_y=-.025, gold=5, iris_r=.46,
    brow=dict(w=.0210, x0=.020, x1=.126, arch=.004, drop=.006), torso=[[.140, .150, .150, .156, .158, .134, .088], [.112, .122, .122, .124, .116, .094, .068], [.112, .116, .108, .110, .112, .096, .070]],
    top=dict(col="#1E8F3F", rib="#14502B", kind="denim", hem=-.030, bag=.030, fold=.0125, rise=.006, sleeve=[1.12, 1.22, 1.18, 1.16, 1.18, 1.28, 1.26, .92], zip=.17, toast=(.60, .062, .088), seam="#14502B", stitch="#FFD24A", hem_h=.048, cuff_h=.042,
      blocks=[("yoke", "#B8E04A", lambda v, s: ss(-.004, .004, v[:, 2] - (s.sz - .135 + .25 * np.abs(v[:, 0]) * 0))), ("stripe", "#FFF3D0", lambda v, s: ss(.0045, .0015, np.abs(v[:, 2] - (s.sz - .135)) - .007))]),
    legs=dict(col="#6A3FC4", r=[.084, .078, .074, .072, .066], rib="#4C2A98", fold=.006, kind="denim"), shoe=dict(kind="_x", len=.300, w=.074, col="#FFC22E", trim="#1FA39A", sole="#FFF3DC", lace="#FFFFFF", flash="#E8502E", high=.135), stance=dict(bend=7, lean=-8, sway=5, twist=-8, hips=(.018, -.02, -.008), head=(2, 10, 9), shrug=-.25, curl=.3, ftL=22, ftR=-14, fL=(.125, -.02, 0), fR=(-.110, .03, 0)), mood=dict(smile=.42, smile_l=.20, open=.36, width=1.04, lid_l=-.20, lid_r=.12, brow_l=.75, brow_in=.1, brow_out=-.15, gx=-.05, gy=.04))},
 "c": {**GAZ, **dict(style="melt", h=1.265, leg=.235, neck=.054, hs=1.28, sh=.136, hip=.092, arm_r=.060, arm=1.0, neck_r=.086, hand_k=1.25, skin="#9C5C3A", coat=.0, seed=21,
    blobs=[((0, .022, .072), (.122, .130, .125), 2, .06), ((.072, -.040, -.085), (.112, .110, .100), 2, .08), ((0, -.024, -.130), (.135, .118, .080), 2, .07)], front=-.150, nose3=(0, -.022, .038, .031, .014),
    eye=(.0600, -.090, .050), re=.0590, mouth_z=-.108, mouth_w=.50, lid_up=.72, lid_lo=-.66, lid0=.66, slant=-.30, lid_t=.17, bag_t=.17, lid_col="#7E4434", bag_col="#743A34", ear_z=.005, ear=1.05, ck=(.10, -.075), beard3=([0, .03, .05, .2], [-.170, -.176, -.215, -.3], .02),
    brow=dict(w=.0150, x0=.014, x1=.106, arch=.004, drop=.034), torso=[[.172, .190, .196, .176, .148, .116, .086], [.160, .186, .188, .146, .114, .090, .070], [.132, .134, .120, .116, .112, .096, .072]],
    top=dict(col="#3C9B52", rib="#2C7A3E", kind="knit", hem=-.080, bag=.036, fold=.0175, rise=-.004, sleeve=[1.12, 1.20, 1.18, 1.22, 1.26, 1.40, 1.46, 1.16], toast=(.47, .088, .0), seam="#2C7A3E", hem_h=.060, cuff_h=.085,
      blocks=[("hoop", "#F2D98A", lambda v, s: ss(.0045, .0015, np.abs(v[:, 2] - (s.leg + .030)) - .011)), ("hoop2", "#1F5E33", lambda v, s: ss(.0045, .0015, np.abs(v[:, 2] - (s.leg + .068)) - .008))]),
    legs=dict(col="#6B47A8", r=[.100, .096, .094, .092, .090], low=-.004, fold=.0085, kind="flannel", check=("#3F2A78", "#F2B84A")), shoe=dict(kind="_y", len=.255, w=.078, col="#FF8C42", sole="#5A3A2A", sock="#F6E7C8", band="#E8502E"), stance=dict(bend=20, lean=-4, sway=2, hips=(0, -.045, -.018), head=(-10, -7, 8), shrug=-.7, curl=.34, ftL=14, ftR=-14, fL=(.115, 0, 0), fR=(-.115, 0, 0)), mood=dict(smile=.42, smile_l=.25, lid_r=.12, brow_in=.9, brow_out=-.5, gx=-.12, gy=-.02))},
}
for g in A.values(): g["shoe"]["kind"] = {"_x": "trainer", "_y": "slipper"}[g["shoe"]["kind"]]


def hairline(front, temple, side, back):
    def m(x, soft=.022): az = np.arctan2(np.abs(x[:, 0]), -x[:, 1]); return ss(-soft, soft, x[:, 2] - .006 - np.interp(az, [0, .5, .9, 1.25, 1.55, 1.75, 2.1, 3.14], [front, front + .004, temple, side, side - .03, side - .05, back + .02, back])) ** 2
    return m


def toast3(p, size, tilt=0., turn=0., eaten=False):
    bite = lambda x, z: np.minimum(np.minimum(np.hypot(x - .86, z - .66), np.hypot(x - .50, z - .98)), np.minimum(np.hypot(x - 1.02, z - .28), np.hypot(x - .42, z - .50) if eaten else 9.)) - .30
    for g_, t, y, col in ((0, .24, 0, "#C97F2E"), (.10, .28, 0, "#FFE3A0")):
        n = 120; u = np.linspace(-1.15, 1.15, n); X, Z = np.meshgrid(u, u); D = np.maximum(np.minimum(np.maximum(np.abs(X) - .66, np.abs(Z + .18) - .60) - .10, np.minimum(np.hypot(X - .36, (Z - .42) * 1.15), np.hypot(X + .36, (Z - .42) * 1.15)) - .46) + g_, -(bite(X, Z) - g_ * .1)); idx, P = {}, []
        for i, j in zip(*np.where(D < 0)): idx[i, j] = len(P); P.append((X[i, j] * size, 0, Z[i, j] * size))
        F = [[idx[q] for q in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))] for i, j in idx if all(q in idx for q in ((i, j + 1), (i + 1, j + 1), (i + 1, j)))]; v = rot(rot(np.array(P), (0, 1, 0), tilt), (0, 0, 1), turn) + p; o = obj("toast", v, F, mt(col, .85, bump=.8, bscale=110)); m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = t * size; m.offset = 1 if 0 else 0; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 14


class Gaz3(Toy):
    def hm(s, rough=.7, **k): return Mat(s.who + "_hairm", s.c["hair"], rough, .35, sheen=.3, bump=.5, bscale=170, **k).m

    def _beard(s, thick, mat, amp=.0, rs=60.):
        F = s.face; o = F.clay(s.who + "_beard", lambda x: F.beard_mask(x) * ss(.13, .20, F.g.ravel()), thick, mat)
        if amp: e = F.extra[-1]; v = e[2][0]; e[2][0][:] = v + normals(o) * (amp * crease(2.2 * nz(v, (20, 14, 9), 4.) + v[:, 2] * 22))[:, None]

    def tache(s, mat, fat, drop, wide, lumps=3):
        """two sculpted halves that sit on the real upper lip, so they ride on every mouth shape"""
        F = s.face; n = 200; P = []
        for sd in (1, -1):
            for i in range(lumps):
                k = (i - (lumps - 1) / 2); th = np.linspace(math.pi / 2 - sd * .04, math.pi / 2 - sd * wide, 11); g = s.c.get('tache_g', .150) + .030 * k; row = np.argmin(np.abs(F.g[:, 0] - g)); X = F.X[row]; ph = F.ph; p = np.array([[np.interp(t % (2 * math.pi), ph, X[:, j]) for j in range(3)] for t in th]); u = np.linspace(0, 1, 11); p = p + np.stack([sd * .010 * u ** 2, -.004 - .006 * np.sin(math.pi * u), -drop * u ** 2.2 + .004 * k * u], 1); P.append(tube(p, fat * np.interp(u, [0, .25, .7, 1], [.55, 1., .85, .22]), 14, 30))
        return F.ride(blob(s.who + "_tache", P, .0026, mat, 3, s.headpiv))

    def _hair_lump(s, F, h, c):
        m = s.hm(.62); F.clay("cap", hairline(.120, .090, .0, -.085), .020, m, .0045); P = []; rs = np.random.default_rng(6); n = 92
        for i in range(n):                                            # big soft lobes, like a cloud, tipped to one side
            e = math.asin(1 - .98 * (i + .5) / n); a = i * 2.39996 + .5; d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); p = d * F.r(d); lim = .122 if p[1] < -.06 else (.025 if p[1] < .06 else -.050)
            if p[2] < lim: continue
            r_ = (.030 + .024 * rs.random()) * (1.15 if p[2] > .11 else .90); P.append(ball(p + d * r_ * .55 + V(.010, 0, .006), r_, 18, 12))
        o = blob("cloud", P, .0044, m, 2, h); v = verts(o); setv(o, v + normals(o) * (.0062 * crease(3.1 * nz(v, (13, 13, 13), 3.) + 9 * np.linalg.norm(v, axis=1)))[:, None]); s._beard(.019, m, .0032, 55.); s._t = lambda: s.tache(m, .0150, .012, 1.16, 1)

    def _hair_slab(s, F, h, c):
        m = s.hm(.55, coat=.12); F.clay("fade", hairline(.185, .135, .010, -.080), .006, Mat("fade", "#3A241B", .8, .2, bump=.8, bscale=420).m, .0040); P = []; rs = np.random.default_rng(3)
        for i in range(24):                                          # locs: piled on top, all flopping to one side
            t = i / 23; a = i * 2.39996; r0 = .105 * math.sqrt((i + .5) / 24); b = V(r0 * math.cos(a), .012 + r0 * math.sin(a), 0); d = unit(V(b[0], b[1], .19)); b = d * F.r(d); out = V(.090 + .05 * rs.random() + .25 * b[0], -.050 - .030 * rs.random() + .55 * (b[1] - .01), 0); up_ = .062 + .035 * rs.random(); L = .065 + .055 * rs.random() + max(0, b[0]) * .25
            p = spline([b - d * .01, b + d * up_ * .7, b + d * up_ + out * .55, b + d * up_ * .55 + out * 1.15, b + out * 1.35 + V(0, 0, -L * .55)], 54); u = np.linspace(0, 1, 54); rad = .0215 * np.interp(u, [0, .1, .8, 1], [.8, 1, .92, .62]) * (1 + .10 * np.abs(np.sin(u * 30)) ** .6); P.append(tube(p, rad, 14))
        obj("locs", *join(P), m, h); g = s.m("bead", "#FFC22E", rough=.25, metal=.9)
        for j in (3, 9, 15, 20): k = len(P[j][0]) // 14; v = P[j][0].reshape(k, 14, 3); c0, c1 = v[int(k * .78)].mean(0), v[int(k * .88)].mean(0); obj("bead", *tube([c0, c1], [.0245, .0235], 18, 5), g, h)
        s._beard(.021, m, .0016, 55.); s._t = lambda: s.tache(m, .0135, -.040, 1.10, 2)

    def _hair_melt(s, F, h, c):
        m = Mat("afro", c["hair"], .95, .15, sheen=.2, bump=1., bscale=210).m; F.clay("cap", hairline(.192, .150, .030, -.070), .012, m, .0045); L = []; rs = np.random.default_rng(8)
        for i in range(330):                                         # slept-on: flat on his right, a huge wave up on his left
            e = math.asin(1 - 1.10 * (i + .5) / 330); a = i * 2.39996; d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); p = d * F.r(d); lim = .212 if p[1] < -.01 else (.060 if p[1] < .03 else -.045)
            if p[2] < lim: continue
            k = ss(-.9, .8, d[0] + .35 * d[2]); hgt = lerp(.010, .165, k) * (.82 + .25 * math.sin(3 * a + 5 * e)); [L.append(ball(p + d * hgt * q + V(.030 * k * q, 0, .014 * k * q), .024 + .010 * rs.random(), 10, 7)) for q in (.25, .62, 1.)]
        o = blob("afro", L, .0052, m, 2, h); v = verts(o); setv(o, v + normals(o) * (.0050 * nz(v, (48, 48, 48), 2., 2) + .0030 * nz(v, (130, 130, 130), 7., 1))[:, None])
        q_ = verts(o); C = q_[np.argmax(q_ @ unit(V(.42, -.80, .42)))] + V(0, -.016, .010); obj("crisp", *(lambda g: (rot(np.array([(x * .030, .010 * math.sin(x * 2.2 + z), z * .024) for x, z in g[0]]), (0, 1, 1), 32) + C, g[1]))(disc_()), s.m("crisp", "#F5B83C", rough=.6, bump=.6, bscale=200), h).modifiers.new("t", "SOLIDIFY").thickness = .0035
        s._beard(.021, m, .0028, 90.); s._t = lambda: s.tache(m, .0185, .050, 1.42, 3)

    def stance(s, **k): super().stance(**k); s._t()


def disc_(n=9, m=24): v = [(0, 0)] + [(r / n * math.cos(a), r / n * math.sin(a)) for r in range(1, n + 1) for a in np.arange(m) / m * 2 * math.pi]; f = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)]; return v, f + [(1 + (r - 1) * m + j, 1 + r * m + j, 1 + r * m + (j + 1) % m, 1 + (r - 1) * m + (j + 1) % m) for r in range(1, n) for j in range(m)]


# =============================================================== the living room (scaled to a 1.25 m toy)
def room(px=.56):
    sets.planks(-2.3, 2.3, -3.2, 1.35, "#B8703C", "#96562A"); wall = mt("#1F6F78", .85); quad([(-2.3, 1.35, 0), (2.3, 1.35, 0), (2.3, 1.35, 2.5), (-2.3, 1.35, 2.5)], wall); quad([(-1.75, -3.2, 0), (-1.75, 1.35, 0), (-1.75, 1.35, 2.5), (-1.75, -3.2, 2.5)], mt("#C2476B", .85)); quad([(1.75, 1.35, 0), (1.75, -3.2, 0), (1.75, -3.2, 2.5), (1.75, 1.35, 2.5)], wall); quad([(-2.3, -3.2, 2.5), (-2.3, 1.35, 2.5), (2.3, 1.35, 2.5), (2.3, -3.2, 2.5)], mt("#2C3158", .9))
    for i in range(29): B((-1.68 + i * .12, 1.343, 1.50), (.034, .012, 2.0), mt("#2A8790", .8), .3)
    [B((-1.65 + i * .30, 1.335, .30), (.27, .025, .50), mt("#F0B45A", .6, coat=.2), .1) for i in range(12)]; B((0, 1.325, .575), (3.6, .05, .045), mt("#FFE2A8", .5), .3); B((0, 1.325, .04), (3.6, .05, .09), mt("#FFE2A8", .5), .3)
    for r, c, z in ((1.12, "#F2C14E", .004), (.98, "#D8365A", .009), (.78, "#F7EAD0", .014), (.62, "#1FA39A", .019), (.36, "#F58A3C", .024)): turned(0, -.10, [(0, 0), (r, 0), (r, z + .006), (r - .01, z + .010), (0, z + .010)], mt(c, .95, sheen=.5, bump=1., bscale=150), 72)
    # sofa: fat, buttoned, patched
    m = mt("#E8553A", .8, sheen=.6, bump=.5, bscale=260); x0, y0 = -.10, .80; B((x0, y0, .17), (1.72, .62, .20), m, .35)
    for i in range(2): B((x0 - .40 + .80 * i, y0 - .07, .32), (.79, .56, .17), m, .42); b = B((x0 - .40 + .80 * i, y0 + .20, .58), (.79, .22, .50), m, .45); setv(b, rot(verts(b), (1, 0, 0), -9, (0, y0 + .2, .3))); [S((x0 - .40 + .80 * i + dx, y0 + .075 + dz * .16, .58 + dz), .014, mt("#A93322", .6)) for dx in (-.18, .18) for dz in (-.07, .11)]
    for s in (-1, 1): B((x0 + s * .92, y0 - .02, .31), (.24, .66, .46), m, .5); T([(x0 + s * .92, y0 - .352, .12), (x0 + s * .92, y0 - .352, .46)], .004, mt("#A93322"), 8); [B((x0 + s * .80, y0 + k, .04), (.07, .07, .08), wood("#6A3E22", "#45260F", 2), .3) for k in (-.24, .24)]
    c = B((-.72, .68, .56), (.36, .15, .34), mt("#FFC22E", .9, sheen=.6, bump=.7, bscale=200), .5); setv(c, rot(verts(c), (0, 1, 0), 16, (-.72, .68, .56))); c = B((.60, .70, .55), (.34, .15, .32), mt("#2FB8A6", .9, sheen=.6, bump=.7, bscale=200), .5); setv(c, rot(verts(c), (0, 1, 0), -14, (.60, .70, .55)))
    bl = B((.30, .78, .845), (.56, .34, .035), mt("#8A56D8", .95, sheen=.8, bump=1., bscale=120), .5); B((.30, .585, .64), (.55, .035, .40), mt("#8A56D8", .95, sheen=.8, bump=1., bscale=120), .5); [B((.06 + i * .04, .580, .435), (.014, .014, .045), mt("#FFD98A", .9), .5) for i in range(13)]
    # lamp, side table, plant, shelf with records and odd trophies, pictures, fairy lights, telly glow
    T([(-.80, 1.02, 0), (-.80, 1.02, 1.28)], .014, mt("#F2C14E", .25, metal=1.)); turned(-.80, 1.02, [(0, 0), (.13, 0), (.13, .02), (.03, .035), (0, .035)], mt("#F2C14E", .25, metal=1.)); turned(-.80, 1.02, [(.20, 1.20), (.11, 1.50), (.105, 1.50), (.195, 1.20)], glow("#FFB45A", 1.5)); [T(np.stack([-.80 + r * np.cos(np.linspace(0, 2 * math.pi, 40)), 1.02 + r * np.sin(np.linspace(0, 2 * math.pi, 40)), np.full(40, z)], 1), .007, mt("#D8365A"), 8, caps=False) for r, z in ((.20, 1.20), (.11, 1.50))]; bulb((-.80, .98, 1.33), 15, .07)
    turned(1.24, .74, [(0, 0), (.13, 0), (.12, .02), (.03, .05), (.03, .38), (.21, .40), (.21, .43), (0, .43)], wood("#C98A4E", "#9A5E2C")); plant(1.30, .90, .43, .95, "#D8365A"); mug(1.13, .62, .43, "#FFC22E", .036); sh = wood("#C98A4E", "#9A5E2C"); B((.62, 1.27, 1.50), (1.10, .17, .032), sh, .2)
    for i in range(15): h = .155 + .008 * (i % 3); b = B((.16 + i * .022, 1.26, 1.516 + h / 2), (.017, .145, h), mt(["#E8553A", "#FFC22E", "#2FB8A6", "#F7EAD0", "#8A56D8", "#3A57C8"][(i * 5) % 6], .5), .1)
    turned(.63, 1.25, [(0, 1.516), (.045, 1.516), (.045, 1.53), (.012, 1.545), (.012, 1.60), (.050, 1.64), (.052, 1.70), (.046, 1.70), (0, 1.65)], mt("#F2C14E", .2, metal=1.)); S((.80, 1.25, 1.570), (.052, .050, .054), mt("#FF8AA8", .35, coat=.5)); [S((.80 + s * .032, 1.25, 1.622), (.014, .010, .020), mt("#FF8AA8", .35, coat=.5)) for s in (-1, 1)]; T([(.80, 1.20, 1.566), (.80, 1.185, 1.566)], .016, mt("#F06A8C", .35)); [S((.80 + s * .02, 1.206, 1.588), .005, mt("#20131A", .2)) for s in (-1, 1)]; plant(1.03, 1.25, 1.516, .42, "#FFC22E")
    def pic(x, z, w, h, rim, bg, draw): B((x, 1.325, z), (w, .035, h), mt(rim, .4, coat=.3), .1); B((x, 1.305, z), (w - .05, .012, h - .05), mt(bg, .7), .05); draw(x, 1.296, z, min(w, h) / 2)
    def toastpic(x, y, z, r): S((x, y, z - .01), (r * .55, .006, r * .55), mt("#E39A3C", .7)); S((x, y - .003, z - .01), (r * .44, .006, r * .44), mt("#FFE3A0", .7)); [S((x + s * r * .17, y - .008, z + .01), (r * .05, .004, r * .08), mt("#5A2E14")) for s in (-1, 1)]
    def hills(x, y, z, r): S((x - r * .3, y, z - r * .55), (r * .55, .005, r * .40), mt("#2FB8A6", .8)); S((x + r * .35, y - .002, z - r * .6), (r * .45, .005, r * .34), mt("#8A56D8", .8)); S((x + r * .2, y, z + r * .3), (r * .22, .005, r * .22), mt("#FFC22E", .8))
    pic(-.72, 1.56, .42, .52, "#F2C14E", "#3A57C8", toastpic); pic(-.24, 1.46, .30, .34, "#F7EAD0", "#FF9E6A", hills); pic(-.24, 1.84, .30, .24, "#D8365A", "#FFE2A8", hills)
    t = np.linspace(-1.70, 1.72, 90); zz = 2.02 - .11 * np.abs(np.sin((t + 1.7) * 2.75)); T(np.stack([t, np.full(90, 1.30), zz], 1), .005, mt("#20243A"), 6)
    for i in range(3, 90, 5): S((t[i], 1.285, zz[i] - .032), (.017, .017, .024), glow(["#FF5A4A", "#FFC22E", "#4AE0B0", "#FF8AD0", "#6AA8FF"][(i // 5) % 5], 5))
    # the mess
    bx = mt("#F3DFB8", .9); B((px, -.50, .046), (.40, .40, .045), bx, .1); b = B((px, -.28, .20), (.40, .03, .36), bx, .1); setv(b, rot(verts(b), (1, 0, 0), -18, (px, -.28, .05))); w_, f_ = disc_(4, 24); v = np.array([(x * .165, y * .165, 0) for x, y in w_]); k = [q for q in f_ if all(not (v[i][0] > .005 and v[i][1] < -.005) for i in q)]; obj("pizza", v + V(px, -.50, .078), k, mt("#FFC94A", .5, bump=.5, bscale=60)).modifiers.new("t", "SOLIDIFY").thickness = .016; [S((px + x, -.50 + y, .092), (.026, .026, .006), mt("#C8352A", .5)) for x, y in ((-.07, -.07), (-.09, .04), (.05, .08), (-.02, .11), (-.12, -.01))]
    S((-.52, -.56, .060), (.095, .066, .030), mt("#F4F1EA", .35, coat=.3)); [S((-.52 + s * .062, -.59, .050), (.036, .044, .026), mt("#F4F1EA", .35, coat=.3)) for s in (-1, 1)]; [S((-.52 + s * .035, -.60, .088), .012, mt(c, .3)) for s, c in ((-1, "#E8502E"), (1, "#2FB8A6"))]
    def can(x, y, c, lie=None):                                       # a dented drinks can with a stripe
        o = [turned(0, 0, [(0, 0), (.026, 0), (.033, .010), (.033, .112), (.027, .122), (.027, .126), (.024, .126), (.024, .121), (0, .121)], mt("#D9DEE8", .22, metal=1.)), turned(0, 0, [(.0336, .014), (.0336, .108)], mt(c, .3, coat=.5)), turned(0, 0, [(.0341, .046), (.0341, .070)], mt("#FFF6DC", .3, coat=.5)), S((0, -.008, .123), (.008, .011, .0015), mt("#AEB6C6", .25, metal=1.))]
        for q in o: setv(q, (rot(rot(verts(q), (0, 1, 0), 90), (0, 0, 1), lie) + V(x, y, .060) if lie is not None else verts(q) + V(x, y, .030)))
    can(-.60, -.20, "#FFC22E", 24); can(-.40, -.90, "#1FA39A"); can(-.27, -.98, "#D8365A", -35)
    for r, c, d in ((.120, "#E8502E", .0165), (.088, "#F3DFB8", .019), (.050, "#FFC22E", .0215)): q = S((px, -.28 - d, .20), (r, .003, r), mt(c, .85)); setv(q, rot(verts(q), (1, 0, 0), -18, (px, -.28, .05)))
    rs = np.random.default_rng(1); [S((.25 + .9 * rs.random(), -.80 + .5 * rs.random(), .040), (.011, .008, .005), mt("#F5B83C", .7)) for _ in range(16)]


def light():
    world("#3A3190", .09)
    def spot(loc, to, e, deg, blend, size, col): L = bpy.data.lights.new("s", "SPOT"); L.energy, L.spot_size, L.spot_blend, L.shadow_soft_size, L.color = e, math.radians(deg), blend, size, col; o = bpy.data.objects.new("s", L); o.location = loc; o.rotation_euler = (sets.Vector(to) - sets.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)
    spot((-1.45, -2.1, 2.05), (0, -.05, .70), 245, 34, .55, .16, (1, .74, .45)); spot((1.05, .50, 1.95), (0, 0, .85), 170, 50, .4, .10, (1, .24, .56)); spot((-1.0, .42, 1.85), (0, 0, .95), 100, 50, .4, .10, (1, .60, .22))
    area((1.45, -1.1, 1.0), (0, 0, .75), 13, .6, (.26, .52, 1)); area((.1, -2.6, .7), (0, 0, .8), 5.0, .8, (.66, .74, 1)); area((-.35, .55, 2.35), (-.3, 1.2, 1.3), 7, .5, (1, .66, .36)); area((.5, .9, 2.3), (.5, 1.3, 1.6), 3.5, .4, (1, .5, .7))


def hero(k, close=False):
    room(); light(); c = A[k]; g = Gaz3("gaz_" + k, c); P = g.sz; g.root.rotation_euler = (0, 0, dict(a=.16, b=-.20, c=.22)[k]); g.root.location.x = dict(a=0, b=-.07, c=-.02)[k]
    if k == "a":
        g.stance(R=(-.235, -.200, P - .120), Rp=(-1, .5, -.5), Rh=((.45, -.55, .70), (.5, .7, .3)), curlR=.50, thumb=.5, L=(.265, -.045, P - .300), Lh=((.15, -.1, -1), (-1, 0, 0))); prop = "haR"
    if k == "b":
        g.stance(L=(.325, -.150, P + .020), Lp=(1, .5, -.6), Lh=((.25, -.10, 1), (0, -1, 0)), curlL=.12, R=(-.215, -.170, P - .215), Rp=(-1, .6, 0), Rh=((.60, -.75, .1), (.3, 0, 1)), curlR=.42, thumb=.35)
    if k == "c":
        g.stance(R=(-.140, -.200, P - .200), L=(.140, -.200, P - .200), Lp=(1, .4, -.3), Rp=(-1, .4, -.3), Rh=((.30, -.95, -.05), (.95, .25, .25)), Lh=((-.30, -.95, -.05), (-.95, .25, .25)), curl=.30, thumb=.3)
    at = lambda b, al, off=(0, 0, 0): np.array(g.root.matrix_basis @ sets.Vector(sets.at_(g, b, al, off)))
    if k == "a": toast3(at("haR", .115) + V(.015, -.030, .060), .088, -10, 12)
    if k == "b": p = at("haR", .10) + V(.03, -.045, .055); b = mt("#23264A", .35, coat=.4); o = [B(p, (.062, .205, .032), b, .4)] + [S(p + V((i % 3 - 1) * .015, -.060 + .028 * (i // 3), .018), .0065, mt(["#E8502E", "#FFC22E", "#F4F1EA"][i % 3], .4)) for i in range(12)]; [setv(q, rot(verts(q), (0, 0, 1), 32, p)) for q in o]
    if k == "c":
        p = (at("haR", .09) + at("haL", .09)) / 2 + V(0, -.012, -.028); turned(p[0], p[1], [(0, p[2]), (.045, p[2]), (.088, p[2] + .035), (.102, p[2] + .085), (.096, p[2] + .087), (.085, p[2] + .045), (0, p[2] + .05)], mt("#3A57C8", .25, coat=.6)); S((p[0], p[1], p[2] + .070), (.088, .088, .008), mt("#FFF8EA", .4)); rs = np.random.default_rng(4)
        for i in range(34): a_, r_ = rs.random() * 6.28, .078 * rs.random() ** .5; t_ = np.linspace(0, 2 * math.pi, 14); obj("loop", *tube(np.stack([p[0] + r_ * math.cos(a_) + .010 * np.cos(t_), p[1] + r_ * math.sin(a_) + .010 * np.sin(t_), np.full(14, p[2] + .079 + .006 * rs.random())], 1), .0048, 7, caps=False), mt(["#FF8C42", "#FFC22E", "#D8365A", "#7BC950"][i % 4], .6))
        T([p + V(.06, -.02, .07), p + V(.13, -.05, .17)], [.007, .009], mt("#E6E8EE", .2, metal=1.))
    z = verts(g.face.head)[:, 2] * c["hs"]; M_ = np.array(g.headpiv.matrix_basis); w = verts(g.face.head) @ M_[:3, :3].T + M_[:3, 3]; print(f"PROPORTION {k}: head {w[:, 2].max() - w[:, 2].min():.3f} m of {w[:, 2].max():.3f} m = {100 * (w[:, 2].max() - w[:, 2].min()) / w[:, 2].max():.0f} % (without hair)")
    hz = np.array(g.root.matrix_basis @ g.headpiv.matrix_basis.translation)
    if close: cam((hz[0] + .10, -2.1, hz[2] + .05), (hz[0] + .015, hz[1], hz[2] + .03), 33, (1.90, 2.4))
    else: cam((.0, -3.25, .84), (0, 0, .715), 35, (3.05, 1.4))


sets.SCENES.update({f"gaz_{k}": (lambda k=k: hero(k)) for k in "abc"}); sets.SCENES.update({f"gaz_{k}_close": (lambda k=k: hero(k, True)) for k in "abc"})
