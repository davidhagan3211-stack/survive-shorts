"""Bodies, hands, clothes and hair. Each garment is a solid union skinned to a light skeleton; pose() = real joint rotations
(two-bone IK for arms and legs), so the same actor can stand, sit, walk and hold things."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from geo import *
from face import Face

FIN = ("thumb", "index", "middle", "ring", "pinky")


def frame(d, ref):
    z = unit(d); x = unit(np.cross(ref, z)); return np.stack([x, np.cross(z, x), z], 1)


class Actor:
    FACE = Face

    def __init__(s, who, c):
        s.who, s.c = who, c; s.root = bpy.data.objects.new(who, None); bpy.context.scene.collection.objects.link(s.root); s.parts = []; s.mats = {}
        s._skeleton(); s._torso(); s._legs(); s._hands(); s._extras()
        s.headpiv = bpy.data.objects.new(who + "_hp", None); bpy.context.scene.collection.objects.link(s.headpiv); s.headpiv.parent = s.root
        s.face = s.FACE(c, s.headpiv, who); s._hair(); s.pose()

    def m(s, name, col, **k):
        if name not in s.mats: s.mats[name] = Mat(f"{s.who}_{name}", col, **k)
        return s.mats[name].m

    # ---------------- skeleton (rest = arms 24 degrees out)
    def _skeleton(s):
        c = s.c; H = c["h"]; hz = H - .385 + .175; s.hz = hz; leg = c.get("leg", .47) * H; sw, hw = c["sh"], c["hip"]; sz = H - .385 - c.get("neck", .075); s.sz = sz; s.leg = leg
        R = s.R = {"pelvis": (V(0, 0, leg), V(0, 0, leg + .12)), "spine": (V(0, 0, leg + .12), V(0, 0, (leg + sz) / 2 + .06)), "chest": (V(0, 0, (leg + sz) / 2 + .06), V(0, 0, sz)), "neck": (V(0, .012, sz), V(0, .0, hz - .10))}
        al = c.get("arm", 1.) * H / 1.78; a = math.radians(c.get('rest', 34)); dr = V(math.sin(a), 0, -math.cos(a))
        for k, x in (("L", 1), ("R", -1)):
            X = V(x, 1, 1); S = V(sw, .005, sz - .035); E = S + dr * .285 * al; W = E + dr * .25 * al; R["clav" + k] = (V(.03, 0, sz - .02) * X, S * X); R["up" + k] = (S * X, E * X); R["fo" + k] = (E * X, W * X); R["ha" + k] = (W * X, (W + dr * .085) * X)
            side = V(math.cos(a), 0, math.sin(a)); fw = V(0, -1, 0)                                         # palm faces the thigh; fingers spread along Y
            for i, n in enumerate(FIN):
                if n == "thumb": b = W + dr * .026 + fw * .026 - side * .006; d = unit(dr * .62 + fw * .72 - side * .18); ls = (.036, .030, .024)
                else: q = (i - 2.45) * .0205; b = W + dr * (.088 - .5 * abs(i - 2) * .008) - fw * q; d = unit(dr - fw * q * 1.2); ls = {"index": (.036, .025, .020), "middle": (.040, .028, .021), "ring": (.037, .026, .020), "pinky": (.029, .020, .018)}[n]
                for j, l in enumerate(ls): R[f"{n}{j}{k}"] = (b * X, (b + d * l) * X); b = b + d * l
            hx = V(hw, 0, leg - .01); kn = V(hw * 1.02, -.006, leg * .53); an = V(hw * 1.04, .012, .085)
            R["th" + k] = (hx * X, kn * X); R["sh" + k] = (kn * X, an * X); R["ft" + k] = (an * X, V(hw * 1.1, -.13, .03) * X)
        s.M = {k: np.eye(4) for k in R}

    def skin(s, o, bones, tau=.02, rigid=False):
        """weights from the distance to each allowed bone"""
        v = verts(o); d = np.stack([np.linalg.norm(v - a - np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1) for a, b in (s.R[k] for k in bones)], 1)
        if any(b[:2] == "fo" for b in bones) and "pelvis" in bones:
            hw = s.prof(v[:, 2])[0] + s.c["top"].get("bag", 0) + .050; ins = ss(.02, -.01, np.abs(v[:, 0]) - hw) * ss(s.sz - .06, s.sz - .12, v[:, 2])
            for i, b in enumerate(bones): d[:, i] += ins * .4 * (b[:2] in ("fo", "up")) + (1 - ins) * .15 * (b[:2] in ("pe", "sp")) * (v[:, 2] < s.sz - .1)
        w = np.exp(-(d - d.min(1, keepdims=True)) / tau); w = (d == d.min(1, keepdims=True)).astype(float) if rigid else w; w /= w.sum(1, keepdims=True)
        if not rigid and len(bones) > 4 and len(v) > 2000 and "pelvis" in bones:      # relax the weights along the cloth: no tears at the armpits
            e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = np.bincount(e.ravel(), minlength=len(v))[:, None]
            for _ in range(14): q = np.zeros_like(w); np.add.at(q, e[:, 0], w[e[:, 1]]); np.add.at(q, e[:, 1], w[e[:, 0]]); w = .4 * w + .6 * q / np.maximum(n, 1)
        s.parts.append((o, v, bones, w)); o.parent = s.root; return o

    def near(s, o, host):
        """a button or pocket: moves with the cloth under it"""
        v = verts(o); hv, bones, w = next((p[1], p[2], p[3]) for p in s.parts if p[0] is host); i = np.argmin(((hv - v.mean(0)) ** 2).sum(1)); s.parts.append((o, v, bones, np.repeat(w[i:i + 1], len(v), 0))); o.parent = s.root; return o

    # ---------------- clothes
    def prof(s, z):
        """torso half-width, front depth, back depth at height z"""
        c = s.c; L, T = s.leg, s.sz; u = (z - L) / (T - L); t = c["torso"]; k = [-.12, .0, .22, .48, .74, .92, 1.0]
        return [np.interp(u, k, t[i]) for i in range(3)]

    def ring(s, z, a, grow=0., y=0.):
        w, f, b = s.prof(z); p = .82; cx, sy = np.cos(a), np.sin(a); x = np.sign(cx) * np.abs(cx) ** p * (w + grow); yy = np.where(sy < 0, -np.abs(sy) ** p * (f + grow), np.abs(sy) ** p * (b + grow)) + y; return np.stack([x, yy, np.full_like(x, z)], -1)

    def cloth(s, v, n, amp, seed, bands=()):
        """soft folds: broad drape plus bunching near joints"""
        f = nz(v, (7, 7, 17), seed) * .6 + (1 - 2 * np.abs(nz(v, (5, 5, 26), seed + 9))) * .4; k = np.full(len(v), .55)
        for p, r, g in bands: k += g * np.exp(-(np.linalg.norm(v - p, axis=1) / r) ** 2)
        return v + n * (amp * f * k)[:, None]

    def _torso(s):
        c = s.c; J = c["top"]; In = c["inner"]; zT, L = s.sz, s.leg; a = np.linspace(0, 2 * math.pi, 65)[:-1]; neck = c.get("neck_r", .050)
        def body(z0, grow, top, mat, name, amp, collar=0.):
            zs = np.linspace(z0, zT - .045, 26); R = [s.ring(z, a, grow) for z in zs]; w, f, b = s.prof(zT - .045)
            for t in np.linspace(.2, 1, 7): q = R[25]; e = np.stack([np.cos(a) * (neck + top), np.sin(a) * (neck + top) + .008, np.full(64, zT + .020)], 1); m = lerp(q, e, t); m[:, 2] = lerp(zT - .045, zT + .020, t ** .62 if 1 else t); R.append(m)
            v = np.concatenate(R); v = np.vstack([v]); n = len(R); return (v, grid(n, 64, True) + [tuple(range(64))[::-1], tuple((n - 1) * 64 + j for j in range(64))])
        arms = lambda g, cut, flare=0.: [tube([V(.05 * x, 0, zT - .055), V(s.c["sh"] * .72 * x, 0, zT - .034), s.R["up" + k][0], lerp(*s.R["up" + k], .5), s.R["up" + k][1], lerp(*s.R["fo" + k], .5)] + ([s.R["fo" + k][1]] if cut else []),
                       [r + g for r in (.050, c["arm_r"] * 1.10, c["arm_r"] * 1.08, c["arm_r"], c["arm_r"] * .90, c["arm_r"] * .84 + flare * .5)] + ([c["arm_r"] * .70 + flare + g] if cut else []), 26, 46, up=(0, 1, 0)) for k, x in (("L", 1), ("R", -1))]
        ab = ["pelvis", "spine", "chest", "clavL", "clavR", "upL", "upR", "foL", "foR"]; el = [(s.R["up" + k][1], .07, 1.5) for k in "LR"] + [(s.R["fo" + k][1], .05, 1.3) for k in "LR"] + [(V(0, 0, L + .05), .14, .9)]
        im = s.m("inner", In["col"], rough=.82, spec=.2, sheen=.15, bump=.35, bscale=620)
        o = blob(s.who + "_inner", [body(L + (c['waist'] - .018 if c.get('waist') else -.05), -.004 if J else .004, .010, im, "", 0)] + ([] if J.get("open") is not None else []), .0075, im, 3); setv(o, s.cloth(verts(o), normals(o), .0035, 3.)); s.inner = s.skin(o, ab[:5], .05)
        if In.get("stripe"): st = s.mats["inner"]; g_ = st.N.new("ShaderNodeTexWave"); g_.bands_direction = "Z" if In.get("hor") else "X"; g_.inputs["Scale"].default_value = In.get("sc", 14); st.L.new(st.tc.outputs["Object"], g_.inputs["Vector"]); r = st.N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .80; r.inputs["From Max"].default_value = .86; st.L.new(g_.outputs["Fac"], r.inputs["Value"]); st.layer(In["stripe"], r.outputs[0], .9)
        cr = tube([V((neck + .013) * math.cos(t), (neck + .013) * math.sin(t) + .004, zT + .012 + .012 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)], .0075, 10, caps=False)
        if In.get("crew", 1): s.near(obj(s.who + "_crew", *cr, s.m("crew", In.get("crew_col", In["col"]), rough=.85, bump=.4, bscale=500)), s.inner)
        if J.get("closed"): return s._sweat(J, arms, ab, el)
        # the jacket: a thick shell with a real front opening + sleeves, one skin
        g = J.get("grow", .014); z0 = L + J.get("hem", -.06); zs = np.linspace(z0, zT - .045, 30); th = .011; n = 72; half = J["open"]; V_, tops = [], 7
        for sgn, gr in ((1, g + th), (0, g - .004)):
            for i in range(30 + tops):
                u = i / 29; z = zs[min(i, 29)]; ho = np.interp(min(u, 1), np.linspace(0, 1, len(half)), half); aa = np.linspace(-math.pi / 2 + ho, 1.5 * math.pi - ho, n); q = s.ring(z, aa, gr + J.get("puff", 0) * math.sin(math.pi * min(1, u * 1.1)))
                if i > 29: t = (i - 29) / tops; rr = neck + .020 + gr; e = np.stack([np.cos(aa) * rr, np.sin(aa) * rr + .010, np.full(n, zT + J.get("rise", .022))], 1); q = lerp(q, e, t); q[:, 2] = lerp(zT - .045, zT + J.get("rise", .022), t ** .62)
                V_.append(q)
        m = 30 + tops; v = np.concatenate(V_); f = grid(m, n) + [q[::-1] for q in grid(m, n, False, m * n)]; o_, i_ = (lambda r, k: r * n + k), (lambda r, k: (m + r) * n + k)
        f += [(o_(0, k + 1), o_(0, k), i_(0, k), i_(0, k + 1)) for k in range(n - 1)] + [(o_(m - 1, k), o_(m - 1, k + 1), i_(m - 1, k + 1), i_(m - 1, k)) for k in range(n - 1)] + [(o_(r, 0), o_(r + 1, 0), i_(r + 1, 0), i_(r, 0)) for r in range(m - 1)] + [(o_(r + 1, n - 1), o_(r, n - 1), i_(r, n - 1), i_(r + 1, n - 1)) for r in range(m - 1)]
        jm = s.m("top", J["col"], rough=J.get("rough", .66), spec=.28, sheen=J.get("sheen", .25), bump=J.get("bump", .3), bscale=J.get("bs", 480)); jk = blob(s.who + "_top", [(v, f)] + [(lambda q: q)(x) for x in arms(.010 + J.get("slv", 0), True, J.get("flare", 0))], .0062, jm, 3)
        # sleeves must not fill the front opening: clear whatever the shoulder tubes put inside the neck
        setv(jk, s.cloth(verts(jk), normals(jk), J.get("fold", .0075), 1.7 + len(s.who), el)); s.top = s.skin(jk, ab, .018)
        rib = s.m("rib", J.get("rib", J["col"]), rough=.85, sheen=.3, bump=.7, bscale=240)
        if J.get("ribs"):
            for k in "LR": A, B_ = s.R["fo" + k]; s.skin(obj(s.who + "_cuff" + k, *tube([lerp(A, B_, .90), lerp(A, B_, .96), lerp(A, B_, 1.02)], [c["arm_r"] * .74 + .012, c["arm_r"] * .78 + .013, c["arm_r"] * .70 + .012], 24, 9), rib), ["fo" + k])
            ho = half[0]; aa = np.linspace(-math.pi / 2 + ho, 1.5 * math.pi - ho, 60); hm = s.ring(z0 + .012, aa, g + .008); s.skin(obj(s.who + "_hem", *tube(hm, .011, 14, up=(0, 0, 1), flat=2.5), rib), ab[:3], .05)
        col = J.get("collar")
        if col:
            ho = J.get("collar_open", .55); aa = np.linspace(-math.pi / 2 + ho, 1.5 * math.pi - ho, 44); w = J.get("collar_w", .030); rr = neck + .032; u = np.linspace(0, 1, 44); p = np.stack([np.cos(aa) * rr, np.sin(aa) * rr + .006, zT + .026 + .010 * np.sin(aa) - .030 * np.abs(2 * u - 1) ** 6], 1)
            s.skin(obj(s.who + "_collar", *tube(p, w * (.55 + .45 * np.sin(math.pi * u) ** .3), 14, up=np.stack([np.cos(aa) * .55, np.sin(aa) * .55, np.full(44, .8)], 1), flat=.42), s.m("collar", col, rough=.8, sheen=.4, bump=.5, bscale=300)), ["chest", "clavL", "clavR"], .05)
        for sd in (1, -1):                                                            # front edges: zip / placket
            e = [s.ring(z, np.array([-math.pi / 2 + sd * (np.interp(u, np.linspace(0, 1, len(half)), half) + .01)]), g + th * .7)[0] for u, z in zip(np.linspace(0, 1, 30), zs)]
            s.skin(obj(f"{s.who}_edge{sd}", *tube(e, .0052, 8, up=(0, -1, 0)), s.m("edge", J.get("edge", J["col"]), rough=.6, bump=.3)), ab[:3], .05)
        for b in range(J.get("buttons", 0)):
            z = lerp(z0 + .05, zT - .12, b / max(1, J["buttons"] - 1)); q = s.ring(z, np.array([-math.pi / 2 - np.interp((z - z0) / (zT - z0), np.linspace(0, 1, len(half)), half) - .07]), g + th + .003)[0]; s.near(obj(f"{s.who}_bt{b}", *ball(q, (.0075, .004, .0075), 14, 8), s.m("button", J.get("button", "#3A2A22"), rough=.35)), jk)
        for sd in (1, -1) if J.get("pockets") else ():
            z = lerp(z0, zT, J["pockets"][0]); q = s.ring(z, np.array([-math.pi / 2 + sd * J["pockets"][1]]), g + th + .002)[0]; s.near(obj(f"{s.who}_pk{sd}", *(lambda vf: (rot(vf[0], (0, 0, 1), sd * 24, q), vf[1]))(box(q, J["pockets"][2], .35)), jm), jk)

    def _sweat(s, J, arms, ab, el):
        """an oversized crew-neck sweatshirt: drops over the hips, sleeves swallow half the hands, stretched neck"""
        c = s.c; L, zT = s.leg, s.sz; a = np.linspace(0, 2 * math.pi, 65)[:-1]; neck = c.get("neck_r", .05); z0 = L + J["hem"]; zs = np.linspace(z0, zT - .05, 30); R = []
        for z in zs: u = (z - z0) / (zs[-1] - z0); R.append(s.ring(z, a, .022 + J["bag"] * math.sin(math.pi * min(1, .18 + u * .9)) ** .8))
        for t in np.linspace(.15, 1, 8): e = np.stack([np.cos(a) * (neck + .034), np.sin(a) * (neck + .034) + .006, np.full(64, zT + .006) + .016 * np.sin(a)], 1); m = lerp(R[29], e, t); m[:, 2] = lerp(zs[-1], e[:, 2], t ** .6); R.append(m)
        k = len(R); b = (np.concatenate(R), grid(k, 64, True) + [tuple(range(64))[::-1], tuple((k - 1) * 64 + j for j in range(64))]); m = s.m("top", J["col"], rough=.9, spec=.15, sheen=.5, bump=.4, bscale=260); o = blob(s.who + "_top", [b] + arms(.024, True, .022), .0075, m, 4)
        setv(o, s.cloth(verts(o), normals(o), .013, 2.3, el + [(V(0, -.1, z0 + .05), .2, .8)])); s.top = s.skin(o, ab, .028); rib = s.m("rib", J["rib"], rough=.95, sheen=.5, bump=.9, bscale=150)
        s.near(obj(s.who + "_neckrib", *tube(R[-1] + V(0, 0, .002), .014, 12, flat=.9, caps=False), rib), o); s.skin(obj(s.who + "_hem", *tube(s.ring(z0 + .010, a, .026), .013, 14, flat=2.4, caps=False), rib), ab[:3], .05)
        for k_ in "LR": A, B_ = s.R["fo" + k_]; H = s.R["ha" + k_][1]; w = c["arm_r"] * .70; s.skin(obj(s.who + "_cuff" + k_, *tube([lerp(A, B_, .90), B_, lerp(B_, H, .30)], [w + .030, w + .026, w + .014], 24, 10), rib), ["fo" + k_, "ha" + k_], .02)
        # the emblem: a slice of toast with a bite out of it (Gaz is always hungry): laid on the real chest surface
        from mathutils.bvhtree import BVHTree
        bv = BVHTree.FromPolygons([tuple(x) for x in verts(o)], [tuple(p.vertices) for p in o.data.polygons]); cz = lerp(z0, zT, .70)
        def decal(name, inside, size, off, col):
            n = 90; g = np.linspace(-1, 1, n); P, idx, F = [], {}, []
            for i, zz in enumerate(g):
                for j, xx in enumerate(g):
                    if inside(xx, zz):
                        h = bv.ray_cast((xx * size, -1, cz + zz * size), (0, 1, 0))
                        if h[0]: idx[i, j] = len(P); P.append(np.array(h[0]) + V(0, -off, 0))
            for (i, j) in idx:
                qd = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if all(t in idx for t in qd): F.append([idx[t] for t in qd])
            s.near(obj(s.who + name, P, F, s.m(name, col, rough=.85, spec=.1)), o)
        shape = lambda g_: (lambda x, z: (abs(x) < .62 - g_ and -.72 + g_ < z < .36 or min(math.hypot((x - .34) / (.44 - g_), (z - .36) / (.36 - g_)), math.hypot((x + .34) / (.44 - g_), (z - .36) / (.36 - g_))) < 1 or (abs(x) < .4 and .2 < z < .62 - g_)) and min(math.hypot(x - .78, z - .62), math.hypot(x - .48, z - .86), math.hypot(x - .92, z - .30)) > .25 + g_)
        decal("_crust", shape(0), .128, .0022, "#C98B3C"); decal("_bread", shape(.10), .128, .0040, "#F6DDA0")
        for sd in (-1, 1): decal(f"_dot{sd}", lambda x, z, sd=sd: math.hypot(x - sd * .22, z + .02) < .075 and z < .0, .128, .0058, "#6B3F1E")
        decal("_grin", lambda x, z: abs(math.hypot(x, z + .16) - .2) < .035 and z < -.22, .128, .0058, "#6B3F1E")

    def _legs(s):
        c = s.c; L = s.leg; T = c["legs"]; a = np.linspace(0, 2 * math.pi, 49)[:-1]; zs = np.linspace(L - .09, L + c.get("waist", .09), 9); R = np.concatenate([s.ring(z, a, .002 if c.get('waist') else -.018 * ss(L - .09, L - .02, z)) for z in zs]); P = [(R, grid(9, 48, True) + [tuple(range(48))[::-1], tuple(8 * 48 + j for j in range(48))])]
        for k in "LR": h, kn = s.R["th" + k]; an = s.R["sh" + k][1]; r = T["r"]; P.append(tube([h + V(0, 0, .02), lerp(h, kn, .5), kn, lerp(kn, an, .5), an + V(0, 0, T.get("cuff", -.005))], r, 28, 40, up=(0, 1, 0)))
        m = s.m("legs", T["col"], rough=.8, spec=.2, sheen=.2, bump=.45, bscale=T.get("bs", 520)); o = blob(s.who + "_legs", P, .0072, m, 3); bn = [(s.R["sh" + k][0], .09, 1.0) for k in "LR"] + [(s.R["sh" + k][1], .08, 1.7) for k in "LR"]; setv(o, s.cloth(verts(o), normals(o), T.get("fold", .008), 5.5, bn)); s.skin(o, ["pelvis", "thL", "thR", "shL", "shR"], .03)
        if T.get("belt"): s.skin(obj(s.who + "_belt", *tube(np.vstack([s.ring(L + c.get("waist", .09) - .012, a, .004)]), .013, 10, flat=.9, caps=False), s.m("belt", T["belt"], rough=.45)), ["pelvis", "spine"], .05)
        F = c["shoe"]
        for k, x in (("L", 1), ("R", -1)):
            an = s.R["ft" + k][0]; X = an[0]; ln, wd = F.get("len", .135), F.get("w", .046); y0 = .075; tip = y0 - ln * 2; up = [ball((X, y0 - .050, .050), (wd * .88, .055, .046)), ball((X + x * .004, tip + .072, .040), (wd * 1.08, .074, F.get("toe", .036))), tube([V(X, y0 - .050, .07), V(X, tip + .09, .046)], [wd * .86, wd * .95], 20, 8, up=(0, 0, 1), flat=.9), tube([V(X, y0 - .045, .05), V(X, y0 - .043, F.get("high", .095))], [wd * .86, wd * .84], 20, 6, up=(0, 1, 0))]
            s.skin(blob(f"{s.who}_shoe{k}", up, .0045, s.m("shoe", F["col"], rough=F.get("rough", .5), spec=.35, bump=.2), 3), ["ft" + k]); u = np.linspace(0, 1, 12); sole = [V(X + x * .003 * math.sin(math.pi * t), lerp(y0 - .038, tip + .060, t), .017) for t in u]
            s.skin(obj(f"{s.who}_sole{k}", *tube(sole, wd * (1.0 + .12 * np.sin(math.pi * u * .9 + .4)) + .004, 24, 20, up=(0, 0, 1), flat=F.get("sole_h", .34)), s.m("sole", F["sole"], rough=.6)), ["ft" + k])
            for i in range(F.get("laces", 4)): t = i / 4; p = V(X, lerp(y0 - .095, tip + .115, t), lerp(.094, .078, t)); s.skin(obj(f"{s.who}_lace{k}{i}", *tube([p + V(-.024, .004, -.006), p + V(0, 0, .002), p + V(.024, .004, -.006)], .0038, 8, 10, up=(0, 1, 0)), s.m("lace", F.get("lace", "#F1EBDD"), rough=.8)), ["ft" + k])

    def _hands(s):
        c = s.c; sk = Mat(s.who + "_hand", c["skin"], .52, .32, sss=.12, bump=.1, bscale=420).m; g = c.get("hand", 1.)
        for k, x in (("L", 1), ("R", -1)):
            W, E = s.R["ha" + k]; d = unit(E - W); fo = s.R["fo" + k]; fw = V(0, -1, 0); P = [tube([lerp(*fo, .78), W, W + d * .012], [.027 * g, .0235 * g, .026 * g], 18, 8, up=(0, 1, 0), flat=.95)]
            P += [tube([W + d * .004 + fw * q * .7, W + d * .050 + fw * q, W + d * .088 + fw * q * 1.02], [.0165 * g, .0175 * g, .0150 * g], 14, 9, up=(x, 0, 0), flat=.86) for q in (-.026, -.009, .009, .025)] + [tube([W + d * .018 + fw * .012, s.R["thumb0" + k][1]], [.019 * g, .0145 * g], 14, 8)]
            for i, n in enumerate(FIN): q = [s.R[f"{n}{j}{k}"] for j in range(3)]; r = {"thumb": .0132, "index": .0118, "middle": .0122, "ring": .0117, "pinky": .0102}[n] * g * c.get("fing", 1); P.append(tube([q[0][0] - unit(q[0][1] - q[0][0]) * .010, q[0][1], q[1][1], q[2][1]], [r * 1.05, r * 1.02, r * .96, r * .84], 14, 16))
            s.skin(blob(f"{s.who}_hand{k}", P, .0028, sk, 3), ["fo" + k, "ha" + k] + [f"{n}{j}{k}" for n in FIN for j in range(3)], .006)

    def _extras(s):
        c = s.c; n = c.get("neck_r", .050); s.skin(obj(s.who + "_neck", *tube([V(0, .012, s.sz - .03), V(0, .012, s.sz + .03), V(0, .006, s.hz - .07)], [n * 1.10, n, n * 1.02], 32, 16, up=(0, 1, 0)), Mat(s.who + "_nk", c["skin"], .52, .32, sss=.12, bump=.1, bscale=420).m), ["neck", "chest"], .03)
        if c.get("watch"):
            A, B_ = s.R["foL"]; p = lerp(A, B_, 1.0); d = unit(B_ - A); q = lerp(A, B_, 1.0); b = tube([q - d * .009, q + d * .009], [.0285, .0285], 24, 3); s.skin(obj(s.who + "_strap", *b, s.m("strap", c["watch"][0], rough=.5)), ["foL"]); s.skin(obj(s.who + "_dial", *box(q + V(.028, 0, .006), (.010, .030, .030), .4), s.m("dial", c["watch"][1], rough=.15, coat=.5)), ["foL"])
        if c.get("bag"):
            z = s.leg + .02; a = np.linspace(0, 1, 30); top = V(-.055, .0, s.sz + .035); L = []                            # cross-body strap
            hip = s.ring(s.leg + .05, np.array([-.25]), .05)[0]; fr = [top, V(-.01, -s.prof(s.sz - .12)[1] - .035, s.sz - .11), V(.09, -s.prof(s.leg + .22)[1] - .032, s.leg + .22), hip]; bk = [hip, V(.09, s.prof(s.leg + .2)[2] + .055, s.leg + .22), V(-.01, s.prof(s.sz - .1)[2] + .056, s.sz - .10), top]
            bm = s.m("bag", c["bag"], rough=.85, sheen=.2, bump=.6, bscale=260); s.skin(obj(s.who + "_strapb", *tube(np.vstack([spline(fr, 26), spline(bk, 26)[1:]]), .016, 10, up=(0, 1, 0), flat=.25), bm), ["spine", "chest"], .06); s.skin(blob(s.who + "_bag", [box(hip + V(.022, 0, -.06), (.07, .20, .15), .35), box(hip + V(.055, 0, -.035), (.02, .205, .09), .35)], .005, bm, 2), ["pelvis"])

    # ---------------- hair: each style is built on the head skin
    def _hair(s):
        c = s.c; F = s.face; h = s.headpiv; hm = Mat(s.who + "_hair", c["hair"], c.get("hair_r", .62), .3, sheen=.15, bump=.55, bscale=130).m; rs = np.random.default_rng(7); st = c["style"]
        line = lambda x, top, side, back=-.07: np.interp(np.arctan2(np.abs(x[:, 0]), -x[:, 1]), [0, .45, .85, 1.15, 1.45, 1.62, 1.9, 3.14], [top, top, top - .006, side + .045, side + .01, side - .02, back + .03, back])
        cap_ = lambda top, side, back, soft=.006: (lambda x: ss(-soft, soft, x[:, 2] - line(x, top, side, back)))
        def lock(pts, r, flat=.45, up=None): p = np.asarray(pts, float); n = 20; q = spline(p, n); u = np.linspace(0, 1, n); rad = r * np.interp(u, [0, .15, .55, .85, 1], [.55, .95, 1, .62, .12]); return tube(q, rad, 12, up=unit(q - V(0, .02, .03)) if up is None else up, flat=flat)
        def over(a0, a1, z0, z1, lift, n=5, back=0.):     # a path across the scalp: azimuth + height, lifted off the skin
            P = []
            for t in np.linspace(0, 1, n): a = lerp(a0, a1, t); e = lerp(z0, z1, t); d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); P.append(d * (F.r(d) + lift * math.sin(math.pi * (.18 + .75 * t))))
            return P
        if st == "finn":       # short wavy side part, a small swept fringe
            F.shell("finn_cap", cap_(.138, .030, -.075), .016, hm, .004, 40., 2.); L = []
            for i in range(13): t = i / 12; L.append(lock(over(.62 - 1.0 * t, -.55 - .95 * t, .96 + .05 * math.sin(i), .62 - .10 * math.sin(i * 1.7), .040 + .010 * math.sin(i * 2.1)), .034))                  # top, swept to his right
            for i in range(9): t = i / 8; L.append(lock([V(.055 - .15 * t, -.095 - .012 * math.sin(3 * t), .172), V(.030 - .165 * t, -.132 + .012 * t, .186 - .012 * t), V(-.010 - .135 * t, -.150 + .034 * t, .166 - .008 * t), V(-.040 - .100 * t, -.158 + .062 * t, .146 - .006 * math.sin(i * 2))], .022))      # the fringe
            for i in range(15): a = 1.0 + i * .31; L.append(lock(over(a, a + .16 * (-1) ** i, 1.15, .30 + .1 * math.sin(i * 2), .026), .034))
            for sd in (1, -1):
                for i in range(5): a = sd * (1.25 + i * .17); L.append(lock(over(a, a + sd * .12, .75, .16, .016), .024))
            blob("finn_hair", L, .0042, hm, 2, h)
        if st == "gaz":        # cropped curls, close sides, short beard
            F.shell("gaz_sides", cap_(.136, .020, -.085), .0085, hm, .003, 120., 2.); L = []
            for i in range(260):
                e = math.asin(1 - .80 * (i + .5) / 260); a = i * 2.39996; d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); p = d * F.r(d); lim = .146 if p[1] < -.06 else .070
                if p[2] > lim: k = ss(lim, lim + .05, p[2]); lump = .5 + .5 * math.sin(a * 2.0 + 1.1) * math.cos(e * 3); L.append(ball(p + d * (.010 + (.018 + .030 * lump) * k) + V(.008, 0, 0), .019 + .008 * rs.random() + .007 * k, 12, 8))
            for a, e, l in ((.35, 1.02, .105), (-1.0, 1.12, .070), (2.4, .75, .105), (1.45, .38, .088), (-2.0, .85, .095), (3.3, .5, .085), (-.25, 1.30, .115), (1.0, .80, .080)):        # bed-head tufts
                d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); p = d * F.r(d); L.append(tube([p, p + d * l * .32, p + d * l * .58 + V(.026 * math.cos(a * 3), 0, .006)], [.044, .046, .038], 14, 12))
            blob("gaz_curls", L, .0042, hm, 2, h)
            bm = Mat("gaz_beard", c["hair"], .7, .25, bump=.9, bscale=210).m; F.shell("gaz_beard", lambda x: np.maximum(F.beard_mask(x, .014) * ss(.085, .100, F.g.ravel()) , ss(.012, .004, np.abs(x[:, 2] - (F.mz + .029 - .10 * np.abs(x[:, 0]) ** 1.5 * 3))) * ss(.060, .050, np.abs(x[:, 0])) * (x[:, 1] < -.1) * ss(.068, .082, F.g.ravel())), .0085, bm, .003, 150., 5.)
        if st == "nia":        # pulled back tight, one high loose puff
            F.shell("nia_cap", cap_(.152, .038, -.060), .0095, hm, .0022, 75., 2.); L = []; C = V(0, .062, .262)
            for i in range(420):
                e = math.asin(1 - 2 * (i + .5) / 420); a = i * 2.39996; d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); k = 1 + .16 * math.sin(3.1 * a + 2 * e) * math.cos(2.3 * e) + .08 * rs.normal(); L.append(ball(C + d * V(.128, .112, .100) * k, .017 + .008 * rs.random(), 10, 7))
            L.append(ball(C, (.115, .10, .09))); blob("nia_puff", L, .0048, hm, 1, h); a = np.linspace(0, 2 * math.pi, 40); obj("nia_band", *tube(np.stack([.062 * np.cos(a), .050 + .056 * np.sin(a), .180 + .022 * np.sin(a)], 1), .011, 10, caps=False), Mat("nia_band", "#DFA64A", .7).m, h)
            for sd in (1, -1): obj("nia_stud", *ball((sd * (F.r(V(1, .1, -.3)) + .018), -.004, -.064), .0105, 14, 9), Mat("brass", "#C9963C", .25, metal=1.).m, h)
        if st == "mo":         # straight, side-swept short crop, fine moustache
            F.shell("mo_cap", cap_(.158, .045, -.070), .013, hm, .002, 60., 2.); L = []
            for i in range(17): t = i / 16; L.append(lock(over(-.75 + 1.0 * t, .50 + 1.0 * t, 1.0, .66 - .12 * t, .030 + .010 * t), .027, .32))
            for i in range(10): t = i / 9; L.append(lock([V(-.075 + .13 * t, -.080, .176), V(-.045 + .14 * t, -.126 + .01 * t, .208 - .01 * t), V(-.005 + .125 * t, -.138 + .03 * t, .202 - .012 * t), V(.030 + .100 * t, -.130 + .05 * t, .186 - .016 * t)], .019, .35))
            for i in range(15): a = .9 + i * .33; L.append(lock(over(a, a + .1, 1.15, .36, .018), .030, .32))
            blob("mo_hair", L, .0040, hm, 2, h); F.shell("mo_tache", lambda x: ss(.0085, .003, np.abs(x[:, 2] - (F.mz + .0285 - .28 * np.abs(x[:, 0]) ** 1.2 * .9))) * ss(.056, .046, np.abs(x[:, 0])) * ss(.0015, .0045, np.abs(x[:, 0])) * (x[:, 1] < -.1), .0075, Mat("mo_t", c["hair"], .6, bump=.7, bscale=260).m, .0015, 200., 4.)
        if st == "ruth":       # asymmetric chin-length bob, tucked behind her right ear
            F.shell("ruth_cap", cap_(.160, .060, -.055), .016, hm, .002, 50., 2.); L = []; pa = .32
            for i in range(30):
                a = pa + .10 + i * (2 * math.pi - .55) / 29; aw = (a + math.pi) % (2 * math.pi) - math.pi; tuck = aw < -.55 and aw > -1.75; end = -.150 if aw > 0 and aw < 2.2 else (-.062 if tuck else -.128); w = .172 + .012 * math.sin(i * 1.9); dx, dy = math.sin(aw), -math.cos(aw)
                fr = .92 if abs(aw) < .9 else 1.; top = V(.035 * .8, -.03, .200); mid = V(dx * w * .86, dy * w * .98 + .012, .135); lo = V(dx * w * 1.03, dy * w * 1.06 + .016, .01); e = V(dx * w * .96, dy * w * 1.0 + .012, end)
                if abs(aw) < .62: continue
                if tuck: lo = V(dx * w * .96, max(dy * w, -.02) + .05, .035); e = V(-.150, .070, end)
                L.append(lock([top + V(dx, dy, 0) * .02, mid, lo, lerp(lo, e, .6), e], .038, .40))
            for i in range(8): t = i / 7; L.append(lock([V(.040, -.060 - .01 * t, .198), V(.040 - .07 * t, -.125, .182), V(.012 - .125 * t, -.150 + .018 * t, .160 - .01 * t), V(-.030 - .118 * t, -.140 + .07 * t, .134 - .060 * t)], .024, .38)); L.append(lock([V(.045, -.060, .198), V(.070 + .035 * t, -.118 + .02 * t, .176), V(.112 + .040 * t, -.108 + .04 * t, .120 - .01 * t), V(.140 + .018 * t, -.088 + .05 * t, .050 - .03 * t)], .022, .38))
            blob("ruth_hair", L, .0042, hm, 2, h)
        if c.get("glasses"):
            gm = Mat("frame", c["glasses"], .28, .5, coat=.4); nt = gm.N.new("ShaderNodeTexNoise"); nt.inputs["Scale"].default_value = 60; gm.L.new(gm.tc.outputs["Object"], nt.inputs["Vector"]); r = gm.N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .48; r.inputs["From Max"].default_value = .62; gm.L.new(nt.outputs["Fac"], r.inputs["Value"]); gm.layer("#2A150C", r.outputs[0], .8); e = F.eye; y = e[1] - F.re - .020; a = np.linspace(0, 2 * math.pi, 49)
            for sd in (1, -1):
                q = lambda x: np.sign(x) * np.abs(x) ** .55; p = np.stack([sd * e[0] + .057 * q(np.cos(a)) + sd * .003, y + .30 * (.054 * q(np.cos(a)) * sd + .05) ** 1 * .35, e[2] - .002 + .050 * q(np.sin(a))], 1); obj("ruth_rim", *tube(p, .0042, 10, up=(0, 1, 0), caps=False), gm.m, h); k = sd * (e[0] + .060); obj("ruth_temple", *tube([V(k, y + .012, e[2] + .012), V(sd * .150, y + .060, e[2] + .012), V(sd * .164, .010, e[2] + .010)], .0036, 8, 16), gm.m, h)
            obj("ruth_bridge", *tube([V(-.011, y + .004, e[2] + .008), V(0, y - .004, e[2] + .013), V(.011, y + .004, e[2] + .008)], .0040, 8, 10), gm.m, h)

    # ---------------- posing
    def stance(s, **k): s.pose(**{**s.c.get("stance", {}), **k}); s.face.set(**s.c.get("mood", {}))

    def pose(s, **k):
        """hands/feet = targets in actor space (or None = at rest); lean, twist, hips in degrees/metres; curl 0..1; head = (nod, turn, tilt)"""
        p = s.p = {**dict(hips=(0, 0, 0), sway=0., lean=0., twist=0., bend=0., roll=0., head=(0, 0, 0), L=None, R=None, Lp=(.5, .6, -.5), Rp=(-.5, .6, -.5), Lh=None, Rh=None, curl=.30, curlL=None, curlR=None, thumb=.2, fL=None, fR=None, shrug=0., ftL=0., ftR=0., idxL=None, idxR=None), **k}
        R, M = s.R, {}; T4 = lambda A, piv, to: (lambda m: (m.__setitem__((slice(0, 3), slice(0, 3)), A), m.__setitem__((slice(0, 3), 3), V(*to) - A @ piv), m)[2])(np.eye(4))
        e = lambda x, y, z: np.array(Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")); at = lambda m, q: m[:3, :3] @ q + m[:3, 3]
        piv = R["pelvis"][0]; M["pelvis"] = T4(e(0, p["sway"], 0), piv, piv + V(*p["hips"])); b = R["spine"][0]; A = M["pelvis"][:3, :3] @ e(p["lean"] * .5 + p["bend"] * .4, -p["sway"] * .8 + p["roll"] * .5, p["twist"] * .5); M["spine"] = T4(A, b, at(M["pelvis"], b))
        b = R["chest"][0]; A = A @ e(p["lean"] * .5 + p["bend"] * .6, -p["sway"] * .5 + p["roll"] * .5, p["twist"] * .5); M["chest"] = T4(A, b, at(M["spine"], b)); b = R["neck"][0]; n, t, l = p["head"]; HA = e(n, l, t); M["neck"] = T4(A @ e(-p["lean"] * .3 - p["bend"] * .3 + n * .3, l * .4, t * .4), b, at(M["chest"], b))
        q = at(M["neck"], V(0, 0, s.hz - .10)); s.headpiv.matrix_basis = Matrix.Translation(Vector(q)) @ Matrix((A if p.get("headfree") else e(0, 0, p["twist"])) @ HA).to_4x4() @ Matrix.Scale(s.c.get("hs", 1.28), 4) @ Matrix.Translation(Vector((0, -.004, .10)))
        for sd, x in (("L", 1), ("R", -1)):
            su = V(0, 0, .035 * p["shrug"]); m = M["chest"].copy(); m[:3, 3] += m[:3, :3] @ su; M["clav" + sd] = m; (S, E), (_, W) = R["up" + sd], R["fo" + sd]; S1 = at(m, S); l1, l2 = np.linalg.norm(E - S), np.linalg.norm(W - E); tg = p[sd]
            if tg is None: tg = at(m, S + V(x * .060, -.055, -(l1 + l2) * .965))
            E1, W1 = ik(S1, V(*tg), l1, l2, V(*p[sd + "p"]) * 1.); rf = V(0, -1, 0); pl = unit(np.cross(E1 - S1, W1 - E1 + 1e-6)); pr = V(1, 0, 0)
            fa = lambda d: frame(d, V(0, -1, 0) if abs(unit(d)[1]) < .93 else V(0, 0, -1)); wrist = p[sd + "h"]; A1 = frame(E1 - S1, np.cross(E1 - S1, pl) if 0 else m[:3, :3] @ rf) @ frame(E - S, rf).T; M["up" + sd] = T4(A1, S, S1); d2 = W1 - E1; r2 = A1 @ rf
            if abs(unit(d2) @ r2) > .9: r2 = A1 @ V(0, 0, 1)
            A2 = swing(A1 @ unit(W - E), unit(d2)) @ A1; M["fo" + sd] = T4(A2, E, E1); HB = R["ha" + sd]; rd = unit(HB[1] - HB[0])
            if wrist is None: A3 = A2
            else: d, palm = (V(*v) for v in wrist); A3 = np.stack(_fr(d, palm), 1) @ np.stack(_fr(rd, V(-x, 0, 0) - rd * (V(-x, 0, 0) @ rd)), 1).T           # fingers point along d, the palm faces `palm`
            M["ha" + sd] = T4(A3, HB[0], W1); cu = p["curl" + sd] if p["curl" + sd] is not None else p["curl"]; ax = unit(np.cross(rd, V(-x, 0, 0)))
            for i, n_ in enumerate(FIN):
                par = M["ha" + sd]; c_ = cu if n_ != "thumb" else p["thumb"]; c_ = p["idx" + sd] if n_ == "index" and p["idx" + sd] is not None else c_
                for j in range(3):
                    k_ = f"{n_}{j}{sd}"; b = R[k_][0]; ang = math.radians((78, 92, 62)[j] * c_ * (1 + .05 * i)) if n_ != "thumb" else math.radians((30, 42, 45)[j] * c_); axx = ax if n_ != "thumb" else unit(ax * .35 + rd * -x * .9 * -1 * x + 0)
                    A = np.array(Matrix.Rotation(ang, 3, Vector(axx))); m = T4(A, b, b); par = par @ m; M[k_] = par
            H0 = at(M["pelvis"], R["th" + sd][0]); (a_, k0), (_, an) = R["th" + sd], R["sh" + sd]; ft = p["f" + sd]; ft = an if ft is None else V(*ft) + V(0, 0, an[2]); K1, A_ = ik(H0, ft, np.linalg.norm(k0 - a_), np.linalg.norm(an - k0), V(x * .12, -1, 0)); tw = math.radians(p["ft" + sd]); ff = V(math.sin(tw), -math.cos(tw), 0)
            A = swing(unit(k0 - a_), unit(K1 - H0)); M["th" + sd] = T4(A, a_, H0); M["sh" + sd] = T4(swing(A @ unit(an - k0), unit(A_ - K1)) @ A, k0, K1); M["ft" + sd] = T4(e(p.get("pitch" + sd, 0), 0, p["ft" + sd]), an, A_)
        s.M = M
        for o, v, bones, w in s.parts:
            out = np.zeros_like(v)
            for i, b in enumerate(bones): m = M[b]; out += w[:, i:i + 1] * (v @ m[:3, :3].T + m[:3, 3])
            setv(o, out)


def _fr(d, palm): d = unit(V(*d)); q = V(*palm); q = unit(q - d * (q @ d)); return d, q, np.cross(d, q)


def swing(a, b):
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.9999: return -np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def ik(a, t, l1, l2, pole):
    d = t - a; L = min(np.linalg.norm(d), (l1 + l2) * .9995); u = unit(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - x * x, 0)); q = pole - u * (pole @ u); return a + u * x + unit(q) * h, a + u * L
