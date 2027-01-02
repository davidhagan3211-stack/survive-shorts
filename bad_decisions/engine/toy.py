"""Revision 3: designer-toy actors. Same skeleton, poses and face controls as body.py / face.py (every pose, expression and later
lip-sync call still works); new proportions, sculpt, clothes and materials. Head 33-40 % of the height, short chunky limbs."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import geo
from geo import *
from body import Actor, FIN
from face import Face

crease = lambda x: np.abs(np.sin(math.pi * x)) ** .55 - .62            # round bulges, sharp valleys: how thick cloth folds


def ellp(p, c, r, n):
    """a superellipsoid (n = 2 round ... 5 nearly a box)"""
    q = np.abs(p - V(*c)) / V(*r); k = (q ** n).sum(-1) ** (1 / n); return (k - 1) * min(r)


class ToyFace(Face):
    def sdf(s, p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); d = None
        for c, r, n, k in s.c["blobs"]: e = ell(q, c, r) if n == 2 else ellp(q, c, r, n); d = e if d is None else smin(d, e, k)
        x, z, nw, nh, out = s.c["nose3"]; y = s.c["front"]; d = smin(d, ell(q, (x, y - out, z), (nw, nw * .95, nh)), .010); return d

    def beard_mask(s, x, soft=.028):
        ax, y, z = np.abs(x[:, 0]), x[:, 1], x[:, 2]; b = s.c["beard3"]; lim = np.interp(ax, b[0], b[1]); return ss(-soft, soft, lim - z) * ss(b[2] + .045, b[2] - .015, y)

    def ride(s, o):
        """a solid sculpted piece (beard, moustache) glued to the face: it moves with every mouth shape"""
        v = verts(o); X = s.X.reshape(-1, 3); kd = KDTree(len(X)); [kd.insert(q, i) for i, q in enumerate(X)]; kd.balance(); N = [kd.find_n(q, 10) for q in v]; idx = np.array([[h[1] for h in n] for n in N]); w = 1 / (np.array([[h[2] for h in n] for n in N]) + .004) ** 2; w /= w.sum(1, keepdims=True); s.extra.append((o, None, (v, X.copy(), idx, w))); return o

    def _grow(s, e):
        if e[1] is not None: return super()._grow(e)
        o, _, (v, X0, idx, w) = e; D = s.X.reshape(-1, 3) - X0; setv(o, v + (D[idx] * w[..., None]).sum(1))

    def clay(s, name, mask, thick, mat, vox=.0036):
        """facial hair as one rounded volume"""
        x = s.X.reshape(-1, 3); m = mask(x).reshape(s.X.shape[:2]); P = []; gap = .0085; last = None; n = unit(s.X)
        for i in range(0, m.shape[0]):
            c = s.X[i]; L = np.linalg.norm(np.roll(c, -1, 0) - c, axis=1).mean(); st = max(1, int(gap / max(L, 1e-4)))
            if last is not None and np.linalg.norm(c - last, axis=1).mean() < gap: continue
            last = c
            for j in range(0, m.shape[1], st):
                if m[i, j] > .25: r = .006 + thick * .62 * m[i, j]; P.append(ball(c[j] + n[i, j] * (thick * m[i, j] * .55 - .004), r, 12, 8))
        return s.ride(blob(name, P, vox, mat, 7, s.root))

    def sink(s, thick): return max(.0025, .17 * thick)          # the hair's edge dips under the skin: a clean hairline

    def lidmesh(s, sd, upper, close, sq):
        c = s.c; psi = s.psi; sl = c.get("slant", .0); r = s.re; k = np.maximum(np.cos(np.clip(psi * 1.16, -1.57, 1.57)), 0) ** .55; hi, lo = c.get("lid_up", .7), c.get("lid_lo", -.62); meet = -.24
        e = (lerp(hi, meet, close) if upper else lerp(lo, meet - .02, sq)) * k + sl * np.sin(psi) + (.02 * k - .05 * (1 - k)) * (1 if upper else -1); far = 3.12 if upper else -3.12; T = c.get("lid_t", .11); b_ = c.get("bag_t", .10) if not upper else 0
        prof = [(0, 1.0), (-.004, 1 + T * .5), (.012, 1 + T * .85), (.035, 1 + T), (.07, 1 + T * 1.04), (.12, 1 + T)] + [(t, 1 + T * (1 - ss(.12, .75, t)) * .9 + .03 + b_ * math.exp(-((t - .17) / .055) ** 2)) for t in np.linspace(.145, 1, 22)]
        v = np.concatenate([np.stack([np.sin(psi), -np.cos(psi) * np.cos(lerp(e, far, t)), np.cos(psi) * np.sin(lerp(e, far, t))], 1) * r * q for t, q in prof]) * V(sd, 1, 1) + s.eye * V(sd, 1, 1)
        f = grid(len(prof), len(psi)); return v, (f if (sd > 0) != bool(upper) else [q[::-1] for q in f])

    def lashmesh(s, sd, close):
        c = s.c; psi = np.linspace(-1.22, 1.22, 30); k = np.maximum(np.cos(psi * 1.16), 0) ** .55; e = lerp(c.get("lid_up", .7), -.24, close) * k + c.get("slant", 0) * np.sin(psi) + .004; r = s.re * (1 + c.get("lid_t", .11) * .55)
        p = np.stack([np.sin(psi), -np.cos(psi) * np.cos(e), np.cos(psi) * np.sin(e)], 1) * r * V(sd, 1, 1) + s.eye * V(sd, 1, 1); return tube(p, c.get("lash_w", .004) * (.3 + .7 * np.cos(psi) ** .5), 8)

    def _build(s):
        super()._build(); c = s.c; n = s.name
        lid = Mat(n + "_lidm", c["lid_col"], .42, .35, sss=.08, coat=c.get("coat", .1)); bag = Mat(n + "_bagm", c["bag_col"], .45, .35, sss=.08, coat=c.get("coat", .1))
        for up, lo in s.lids: up.data.materials[0] = lid.m; lo.data.materials[0] = bag.m
        nT = c.get("teeth_n", 6); a = np.linspace(-.95, .95, nT); P = []; W_ = .034 * 2 / nT * .92; th = c.get("teeth_h", .012)
        for i, t in enumerate(a): v, f = box((0, 0, 0), (W_ * (1.25 if abs(t) < .25 else 1.), .012, th * 2 * (1.1 if abs(t) < .25 else 1.)), .45); v = rot(v, (0, 0, 1), math.degrees(t) * .9); P.append((v + V(.036 * math.sin(t) * 1.05, s.tcy + c.get("teeth_y", -.004) - .026 * math.cos(t), s.mz + .012 - th * .35), f))
        v, f = join(P); s.tu.data = obj("tu", v, f, s.mteeth.m).data; s.tu0 = v; s.tu.data.materials.append(Mat("gold", "#FFB92E", .2, .5, metal=1.).m); k = len(P[0][1]); g_ = c.get("gold", -1)
        for i, p in enumerate(s.tu.data.polygons): p.material_index = int(i // k == g_)
        rs = np.random.default_rng(c.get("seed", 4)); red = Mat(n + "_vein", "#D2202A", .3, .4, coat=.5).m                     # real branching veins on the eyeball
        for b, sd in zip(s.balls, (1, -1)) if c.get("bloodshot") else ():
            P = []
            for a0 in (.10, -.22, .34, math.pi - .05, math.pi + .28, math.pi - .36, -.62, math.pi + .62):
                t = np.linspace(1.30, .62 + .14 * rs.random(), 9); a = a0 + np.cumsum(rs.normal(0, .05, 9)); pol = lambda t, a: np.stack([np.sin(t) * np.cos(a), -np.cos(t), np.sin(t) * np.sin(a)], 1) * s.re * 1.001; P.append(tube(pol(t, a), np.linspace(.0024, .0007, 9) * s.re / .06, 6))
                j = 4; t2 = np.linspace(t[j], t[j] - .24, 5); P.append(tube(pol(t2, a[j] + np.linspace(0, .28 * (-1) ** int(rs.integers(2)), 5)), np.linspace(.0015, .0005, 5) * s.re / .06, 6))
            obj(n + "_veins", *join(P), red, b)


class Toy(Actor):
    FACE = ToyFace

    # ---------------- cloth tools
    def fabric(s, name, col, kind="jersey", rough=.9, sheen=.35, **k):
        """textile with a real weave: patterns live in rest space, so they stick when the cloth moves"""
        if name in s.mats: return s.mats[name]
        m = s.mats[name] = Mat(f"{s.who}_{name}", col, rough, .2, sheen=sheen, **k); N, L = m.N, m.L; a = N.new("ShaderNodeAttribute"); a.attribute_name = "rest"; w = []
        spec = dict(jersey=(("X", 130), ("Z", 130)), knit=(("X", 26), ("Z", 40)), denim=(("DIAGONAL", 150),), fleece=(), flannel=(("DIAGONAL", 120),))[kind]
        for d, sc in spec: t = N.new("ShaderNodeTexWave"); t.bands_direction = d; t.inputs["Scale"].default_value = sc / 3; t.inputs["Distortion"].default_value = .8 if kind == "knit" else .3; L.new(a.outputs["Vector"], t.inputs["Vector"]); w.append(t.outputs["Fac"])
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 420 if kind != "fleece" else 190; n.inputs["Detail"].default_value = 3; L.new(a.outputs["Vector"], n.inputs["Vector"]); w.append(n.outputs["Fac"]); h = w[0]
        for o in w[1:]: q = N.new("ShaderNodeMath"); q.operation = "ADD"; L.new(h, q.inputs[0]); L.new(o, q.inputs[1]); h = q.outputs[0]
        b = N.new("ShaderNodeBump"); b.inputs["Strength"].default_value = dict(jersey=.35, knit=.9, denim=.4, fleece=.9, flannel=.35)[kind]; b.inputs["Distance"].default_value = dict(knit=.004, fleece=.006).get(kind, .0015); L.new(h, b.inputs["Height"]); L.new(b.outputs[0], m.b.inputs["Normal"])
        big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 9; L.new(a.outputs["Vector"], big.inputs["Vector"]); m.layer("#000000", big.outputs["Fac"], .10); return m

    def rest(s, o): a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", verts(o).ravel()); return o

    def stick(s, o, host):
        """every point moves with the cloth below it"""
        s.rest(o); v = verts(o); hv, bones, w = next((p[1], p[2], p[3]) for p in s.parts if p[0] is host)
        if not hasattr(s, "_kd"): s._kd = {}
        if host.name not in s._kd: kd = KDTree(len(hv)); [kd.insert(q, i) for i, q in enumerate(hv)]; kd.balance(); s._kd[host.name] = kd
        s.parts.append((o, v, bones, w[[s._kd[host.name].find(q)[1] for q in v]])); o.parent = s.root; return o

    def surf(s, host, pts, out=.0):
        """points dropped onto the cloth"""
        k = "_b" + host.name
        if k not in s.__dict__: s.__dict__[k] = BVHTree.FromPolygons([tuple(x) for x in verts(host)], [tuple(p.vertices) for p in host.data.polygons])
        r = []
        for p in pts: h = s.__dict__[k].find_nearest(Vector(p)); r.append(np.array(h[0]) + np.array(h[1]) * out)
        return np.array(r)

    def front(s, host, x, zs, out):
        s.surf(host, [(0, 0, 0)]); return np.array([np.array(s.__dict__["_b" + host.name].ray_cast((x, -1, z), (0, 1, 0))[0]) + V(0, -out, 0) for z in zs])

    def seam(s, host, pts, col, n=70, w=.0030, off=.0085, side=1, stitch=None):
        """a sewn seam: a raised cord and, next to it, separate stitches"""
        p = spline(pts, n); q = s.surf(host, p, .0008); s.stick(obj(s.who + "_seam", *tube(q, w, 8), col), host)
        if stitch:
            t = unit(np.gradient(p, axis=0)); nrm = unit(q - p + 1e-9); ctr = V(0, 0, 0); o = unit(np.cross(t, unit(q - q.mean(0) * V(1, 0, 1) + V(0, -1e-4, 0)))) * off * side; l = s.surf(host, q + o, .0012); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]); P = []
            for d in np.arange(.004, L[-1] - .006, .0115): a, b = (np.array([np.interp(x, L, l[:, i]) for i in range(3)]) for x in (d, d + .0068)); P.append(tube([a, b], .0017, 6))
            if P: s.stick(obj(s.who + "_stitch", *join(P), stitch), host)

    def ribs(s, rings, n, depth, mat, name, bones, tau=.03):
        """a knitted rib band: rings = list of closed point loops (same length)"""
        R = np.array(rings); m, k = R.shape[:2]; c = R.mean(1, keepdims=True); a = np.arange(k) / k * 2 * math.pi; out = unit(R - c); h = depth * (np.abs(np.cos(n * a / 2)) ** .6 - .4); v = (R + out * h[None, :, None]).reshape(-1, 3)
        f = [q[::-1] for q in grid(m, k, True)]; o = s.rest(obj(name, v, f, mat)); 
        if orient(v, f, c.mean(0)[0]) < 0: o.data.flip_normals()
        return s.skin(o, bones, tau)

    def skin(s, o, bones, tau=.02, rigid=False):
        if not ("foL" in bones and "pelvis" in bones): return super().skin(o, bones, tau, rigid)
        v = verts(o); D = np.stack([np.linalg.norm(v - a - np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1) for a, b in (s.R[k] for k in bones)], 1); w = np.zeros_like(D); r = s.c["arm_r"] * 1.35; left = np.ones(len(v))
        sm = lambda cols: (lambda e: e / e.sum(1, keepdims=True))(np.exp(-(D[:, cols] - D[:, cols].min(1, keepdims=True)) / tau))
        for K in "LR":
            S, W = s.R["up" + K][0], s.R["fo" + K][1]; ax = W - S; t = ((v - S) @ ax) / (ax @ ax); dist = np.linalg.norm(v - S - t[:, None] * ax, axis=1); m = ss(r * 1.55, r * 1.12, dist) * ss(-.02, .24, t) * (v[:, 0] * S[0] > 0); cols = [bones.index(k + K) for k in ("up", "fo")]; w[:, cols] += m[:, None] * sm(cols); left -= m
        cols = [bones.index(k) for k in ("pelvis", "spine", "chest", "clavL", "clavR")]; w[:, cols] += left[:, None] * sm(cols)
        e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = np.bincount(e.ravel(), minlength=len(v))[:, None]
        for _ in range(16): q = np.zeros_like(w); np.add.at(q, e[:, 0], w[e[:, 1]]); np.add.at(q, e[:, 1], w[e[:, 0]]); w = .4 * w + .6 * q / np.maximum(n, 1)
        s.parts.append((o, v, bones, w)); o.parent = s.root; return o

    def circ(s, C, d, r, n=240, up=(0, 1, 0), ry=1.): x = unit(np.cross(V(*up), d)); y = np.cross(d, x); a = np.arange(n) / n * 2 * math.pi; return C + r * (np.cos(a)[:, None] * x + ry * np.sin(a)[:, None] * y)

    # ---------------- the big sweatshirt
    def _torso(s):
        c = s.c; J = c["top"]; L, zT = s.leg, s.sz; z0 = L + J["hem"]; nr = c.get("neck_r", .07); N = 97; a = np.linspace(0, 2 * math.pi, N)[:-1]; zs = np.linspace(z0, zT - .05, 34); R = []; bag = J["bag"]
        for z in zs: u = (z - z0) / (zs[-1] - z0); R.append(s.ring(z, a, .010 + bag * (ss(0, .16, u) * (1 - .75 * ss(.30, 1, u)))))
        for t in np.linspace(.12, 1, 10): e = np.stack([np.cos(a) * nr, np.sin(a) * nr + .006, np.full(N - 1, zT + J.get("rise", .012)) + .012 * np.sin(a)], 1); m = lerp(R[33], e, t); m[:, 2] = lerp(zs[-1], e[:, 2], t ** .55); R.append(m)
        k = len(R); P = [(np.concatenate(R), grid(k, N - 1, True) + [tuple(range(N - 1))[::-1], tuple((k - 1) * (N - 1) + j for j in range(N - 1))])]; r = c["arm_r"]; sv = J["sleeve"]
        for K, x in (("L", 1), ("R", -1)): S, E = s.R["up" + K]; W = s.R["fo" + K][1]; P.append(tube([V(.03 * x, 0, zT - .065), S * V(.72, 1, 1) + V(0, 0, -.004), S, lerp(S, E, .5), E, lerp(E, W, .45), lerp(E, W, .80), lerp(E, W, .97)], [r * sv[0], r * sv[1], r * sv[2], r * sv[3], r * sv[4], r * sv[5], r * sv[6], r * sv[7]], 30, 56, up=(0, 1, 0)))
        m = s.fabric("top", J["col"], J.get("kind", "jersey"), sheen=.3); o = blob(s.who + "_top", P, .0056, m.m, 5); v, n = verts(o), normals(o); F = J.get("fold", .010); ns = nz(v, (5, 5, 5), 2.) * .8; d = nz(v, (6, 6, 9), 7.) * .5 * F; hw = s.prof(v[:, 2])[0]
        for K in "LR":                                                # sleeves: accordion folds at the elbow and above the cuff
            S, W = s.R["up" + K][0], s.R["fo" + K][1]; ax = W - S; t = ((v - S) @ ax) / (ax @ ax); dist = np.linalg.norm(v - S - np.clip(t, 0, 1)[:, None] * ax, axis=1); on = ss(r * sv[4] * 1.7, r * sv[4] * 1.35, dist) * ss(.06, .22, t); ang = (v - S - t[:, None] * ax) @ V(0, 1, 0) / r
            d += on * F * (1.15 * crease(t * 6.2 + .55 * ns + .18 * ang) * (.35 + np.exp(-((t - .50) / .15) ** 2) + 1.1 * np.exp(-((t - .84) / .15) ** 2)))
        u = (v[:, 2] - z0) / (zT - z0); core = ss(hw + bag + .05, hw + bag - .01, np.abs(v[:, 0])); d += core * F * (1.25 * crease(u * 5.6 + .9 * ns + 1.3 * np.abs(v[:, 0])) * np.exp(-((u - .10) / .17) ** 2) + .55 * crease(v[:, 0] * 7 + u * 3.4 + ns) * np.exp(-((u - .42) / .25) ** 2))
        if J.get("open"):                                             # an open jacket: the T-shirt sits a step lower
            gp = np.interp(u, [0, .45, 1], J["open"]); tee = ss(.006, -.006, np.abs(v[:, 0]) - gp) * (v[:, 1] < 0); d = d * (1 - .8 * tee) - .012 * tee
        setv(o, v + n * d[:, None]); sm = o.modifiers.new("s", "SMOOTH"); sm.iterations = 2; dg = bpy.context.evaluated_depsgraph_get(); q = verts(o); ev = o.evaluated_get(dg).data; ev.vertices.foreach_get("co", (b := np.empty(len(q) * 3))); o.modifiers.clear(); setv(o, b.reshape(-1, 3)); s.rest(o)
        ab = ["pelvis", "spine", "chest", "clavL", "clavR", "upL", "upR", "foL", "foR"]; s.top = s.skin(o, ab, .022); v = verts(o)
        if J.get("open"): attr(o, "tee", ss(.002, -.002, np.abs(v[:, 0]) - np.interp((v[:, 2] - z0) / (zT - z0), [0, .45, 1], J["open"])) * (v[:, 1] < 0)); m.layer(J["tee"], m.fac("tee", .4, .6))
        for lay in J.get("blocks", ()):                               # colour blocking painted on the cloth
            attr(o, lay[0], lay[2](v, s)); m.layer(lay[1], m.fac(lay[0], .45, .55))
        rb = s.fabric("rib", J["rib"], "jersey", sheen=.4).m; M = 260; aa = np.arange(M) / M * 2 * math.pi; hh = J.get("hem_h", .050)
        s.ribs([s.ring(z0 + .020 - hh * t, aa, .012 + .012 * math.sin(math.pi * min(1, t + .1)) - .004 * t) for t in np.linspace(0, 1, 9)] + [s.ring(z0 + .024 - hh, aa, -.006)], 60, .0055, rb, s.who + "_hem", ab[:3], .05)
        for K in "LR":
            E, W = s.R["fo" + K]; d_ = unit(W - E); q = r * sv[7]; h = J.get("cuff_h", .045); s.ribs([s.circ(W + d_ * (h * (t - .45)), d_, q * (.80 + .10 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 9)] + [s.circ(W + d_ * h * .55, d_, q * .60)], 26, .0045, rb, s.who + "_cuff", ["fo" + K, "ha" + K], .03)
        C = V(0, .006, zT + J.get("rise", .012)); T_ = lambda t, g: np.stack([np.cos(aa) * (nr + g), np.sin(aa) * (nr + g) + .006, np.full(M, C[2] - .004 + .034 * t) + .012 * np.sin(aa)], 1)
        s.stick(s.ribs([T_(t, .012 * math.sin(math.pi * (.15 + .7 * t)) + .004) for t in np.linspace(0, 1, 8)] + [T_(.85, -.012)], 44, .0045, rb, s.who + "_neck", ab[:3]), o); s.parts.pop(-2)
        cord, st = s.m("cord", J.get("seam", J["rib"]), rough=.9), s.m("stitch", J.get("stitch", "#E8F5D8"), rough=.8)
        for K, x in (("L", 1), ("R", -1)):
            S, E = s.R["up" + K]
            for fy in (-1, 1): s.seam(o, [V(x * (nr + .012), fy * .03, zT + .01), V(x * lerp(nr, abs(S[0]), .55), fy * .09, zT - .035), V(x * abs(S[0]) * .97, fy * .09, zT - .095), V(x * abs(S[0]) * .98, fy * .04, zT - .15)], cord, stitch=st if fy < 0 else None, side=x)
        if J.get("zip"):
            z1 = zT - J["zip"]; s.stick(obj("zipbase", *tube(s.front(o, 0, np.linspace(zT - .004, z1, 14), .001), .011, 10, 40, up=(0, -1, 0), flat=.35), s.m("zipb", "#20243A", rough=.7)), o); tk = s.front(o, 0, np.linspace(zT - .008, z1 + .004, int(J["zip"] / .0062)), .0060); s.stick(obj("teeth", *join([box(p, (.011 if i % 2 else .008, .005, .0038), .3) for i, p in enumerate(tk)]), s.m("metal", "#F2C14E", rough=.25, metal=1.)), o); p = tk[int(len(tk) * .42)]; s.stick(obj("pull", *join([box(p + V(0, -.006, 0), (.016, .008, .016), .4), box(p + V(0, -.010, -.022), (.011, .005, .032), .4)]), s.mats["metal"].m), o)
        if J.get("toast"): s._toast(o, lerp(z0, zT, J["toast"][0]), J["toast"][1], (J["toast"] + (0.,))[2])

    def _toast(s, o, cz, size, x0=0.):
        """the signature: a smiling slice of toast with a bite out of it, sewn on as a thick patch"""
        bv = BVHTree.FromPolygons([tuple(x) for x in verts(o)], [tuple(p.vertices) for p in o.data.polygons])
        def layer(name, sdf, off, col, k=.006):
            n = 110; g = np.linspace(-1.15, 1.15, n); X, Z = np.meshgrid(g, g); D = sdf(X, Z); P, idx, H = [], {}, []
            for i in range(n):
                for j in range(n):
                    if D[i, j] < .03:
                        h = bv.ray_cast((x0 + X[i, j] * size, -1, cz + Z[i, j] * size), (0, 1, 0))
                        if h[0]: idx[i, j] = len(P); P.append(np.array(h[0]) + V(0, -1, 0) * (off * float(ss(.02, -.10, D[i, j])) - .001))
            F = [[idx[t] for t in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))] for (i, j) in idx if all(t in idx for t in ((i, j + 1), (i + 1, j + 1), (i + 1, j)))]; s.stick(obj(s.who + name, P, F, s.fabric(name, col, "fleece", sheen=.5).m), o)
        bite = lambda x, z: np.minimum(np.minimum(np.hypot(x - .86, z - .66), np.hypot(x - .50, z - .98)), np.hypot(x - 1.02, z - .28)) - .27
        body = lambda g_: lambda x, z: np.maximum(np.minimum(np.maximum(np.abs(x) - .66, np.abs(z + .18) - .60) - .10, np.minimum(np.hypot(x - .36, (z - .42) * 1.15), np.hypot(x + .36, (z - .42) * 1.15)) - .46) + g_, -(bite(x, z) - g_))
        layer("_crust", body(0), .0075, "#C97F2E"); layer("_bread", body(.11), .0105, "#FFE3A0"); e = s.m("toastface", "#5A2E14", rough=.5)
        for sd in (-1, 1): p = [V(x0 + size * (sd * .27 + .11 * t), -1, cz + size * (.02 - .05 * (1 - t * t) * 1.)) for t in np.linspace(-1, 1, 9)]; s.stick(obj("te", *tube([np.array(bv.ray_cast(tuple(q), (0, 1, 0))[0]) + V(0, -.0125, 0) for q in p], size * .038, 8), e), o)
        p = [V(x0 + size * .24 * t, -1, cz - size * (.36 - .11 * t * t)) for t in np.linspace(-1, 1, 9)]; s.stick(obj("tm", *tube([np.array(bv.ray_cast(tuple(q), (0, 1, 0))[0]) + V(0, -.0125, 0) for q in p], size * .038, 8), e), o)

    # ---------------- trousers and shoes
    def _legs(s):
        c = s.c; L = s.leg; T = c["legs"]; a = np.linspace(0, 2 * math.pi, 65)[:-1]; zs = np.linspace(L - .07, L + .07, 8); P = [(np.concatenate([s.ring(z, a, T.get("hip", -.004)) for z in zs]), grid(8, 64, True) + [tuple(range(64))[::-1], tuple(7 * 64 + j for j in range(64))])]; r = T["r"]; low = T.get("low", .010)
        for k in "LR": h, kn = s.R["th" + k]; an = s.R["sh" + k][1]; P.append(tube([h + V(0, 0, .02), lerp(h, kn, .6), kn, lerp(kn, an, .5), an + V(0, 0, low)], r, 30, 40, up=(0, 1, 0)))
        m = s.fabric("legs", T["col"], T.get("kind", "jersey")); o = blob(s.who + "_legs", P, .0058, m.m, 4); v, n = verts(o), normals(o); ns = nz(v, (6, 6, 6), 5.); u = ss(L, .06, v[:, 2]); setv(o, v + n * (T.get("fold", .008) * (crease(v[:, 2] * 15 + .8 * ns + .9 * np.abs(v[:, 1]) * 4) * (.25 + u) + .4 * ns))[:, None]); s.rest(o); s.skin(o, ["pelvis", "thL", "thR", "shL", "shR"], .025)
        if T.get("check"):
            at = m.N.new("ShaderNodeAttribute"); at.attribute_name = "rest"
            for d, sc in (("X", 5.2), ("Z", 5.2)): w = m.N.new("ShaderNodeTexWave"); w.bands_direction = d; w.inputs["Scale"].default_value = sc; m.L.new(at.outputs["Vector"], w.inputs["Vector"]); g = m.N.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value = .62; g.inputs["From Max"].default_value = .68; m.L.new(w.outputs["Fac"], g.inputs["Value"]); m.layer(T["check"][0], g.outputs[0], .55); g2 = m.N.new("ShaderNodeMapRange"); g2.inputs["From Min"].default_value = .985; g2.inputs["From Max"].default_value = .993; m.L.new(w.outputs["Fac"], g2.inputs["Value"]); m.layer(T["check"][1], g2.outputs[0], .9)
        if T.get("rib"):
            for k in "LR": an = s.R["sh" + k][1]; s.ribs([s.circ(an + V(0, 0, low + .020 - .040 * t), V(0, 0, 1), r[-1] * (.90 + .06 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 8)], 24, .004, s.fabric("lrib", T["rib"]).m, "lrib", ["sh" + k, "ft" + k], .03)
        for k, x in (("L", 1), ("R", -1)): getattr(s, "_" + c["shoe"]["kind"])(k, x, c["shoe"])

    def _trainer(s, k, x, F):
        an = s.R["ft" + k][0]; X = an[0] + x * F.get("out", .010); ln, w = F["len"], F["w"]; y1 = .075; y0 = y1 - ln; b = ["ft" + k]; A = lambda o: s.skin(s.rest(o), b); q = lambda y: lerp(y1, y0, y); up = s.fabric("shoe", F["col"], "denim", rough=.55, sheen=.1).m; tr, so, la = s.m("trim", F["trim"], rough=.45, coat=.2), s.m("sole", F["sole"], rough=.55), s.m("lace", F["lace"], rough=.9)
        def slab(z, h, g, y=.5, l=1.): v, f = ball((0, 0, 0), 1., 64, 24); v = np.sign(v) * np.abs(v) ** V(.62, .62, .25); t = (v[:, 1] + 1) / 2; v = v * V(w + g, ln * l / 2 + g, h / 2); v[:, 0] *= lerp(1.06, .88, t); return v + V(X, q(y), z), f
        A(obj("sole", *slab(.020, .040, .006), so)); A(obj("mid", *slab(.045, .022, .009), tr)); A(obj("tread", *join([box((X + sx * (w + .004), q(t), .016), (.012, .012, .024), .4) for t in np.linspace(.12, .88, 9) for sx in (-1, 1)]), so))
        h = F.get("high", .125); A(blob("upper", [ball((X, q(.24), .078), (w * .92, ln * .25, .048)), ball((X, q(.66), .066), (w * 1.0, ln * .32, .046)), tube([V(X, q(.22), .07), V(X, q(.20), h)], [w * .86, w * .80], 28, 10, up=(0, 1, 0)), tube([V(X, q(.25), .088), V(X, q(.62), .074)], [w * .82, w * .82], 24, 10, up=(0, 0, 1), flat=.62)], .0046, up, 4))
        v, f = ball((X, q(.80), .060), (w * 1.02, ln * .215, .046), 48, 24); A(obj("toe", v, f, tr)); [A(obj("rand", *tube([V(X - w * .94, q(.66), .070), V(X - w * .62, q(.62), .104), V(X, q(.60), .116), V(X + w * .62, q(.62), .104), V(X + w * .94, q(.66), .070)], .0045, 8, 30), so))]
        A(blob("tongue", [tube([V(X, q(.52), .112), V(X, q(.36), .140), V(X, q(.27), h + .030)], [w * .46, w * .50, w * .48], 20, 14, up=(0, .6, 1), flat=.28)], .004, tr, 2)); A(obj("padding", *tube(s.circ(V(X, q(.20), h), V(0, .12, 1), w * .80, 60, ry=1.05), .013, 14, caps=False), tr))
        for i in range(4): t = .55 - .085 * i; z = .121 + .0095 * i; A(obj("lace", *tube([V(X - w * .60, q(t), z - .020), V(X - w * .3, q(t - .02), z), V(X + w * .3, q(t + .01), z), V(X + w * .60, q(t), z - .020)], .0062, 10, 24), la))
        A(obj("bow", *join([tube([V(X, q(.27), .158), V(X + sd * .034, q(.30), .176), V(X + sd * .050, q(.34), .150), V(X + sd * .010, q(.28), .156)], .0052, 9, 24) for sd in (-1, 1)] + [tube([V(X, q(.28), .158), V(X + sd * .03, q(.40), .140), V(X + sd * (.058 + .01 * sd), q(.46), .100)], .0050, 9, 18) for sd in (-1, 1)] + [ball((X, q(.275), .160), .009)]), la))
        for sd in (-1, 1): A(obj("flash", *join([tube([V(X + sd * w * .99, q(t), .060), V(X + sd * w * .93, q(t - .06), .098)], [.010, .008], 10, 10, up=(1, 0, 0), flat=.5) for t in (.50, .40)]), s.m("flash", F["flash"], rough=.4, coat=.3)))

    def _slipper(s, k, x, F):
        an = s.R["ft" + k][0]; X = an[0] + x * .012; ln, w = F["len"], F["w"]; y1 = .070; y0 = y1 - ln; b = ["ft" + k]; A = lambda o: s.skin(s.rest(o), b); fl = s.fabric("slip", F["col"], "fleece", sheen=.9).m
        A(obj("ssole", *(lambda vf: (np.sign(vf[0]) * np.abs(vf[0]) ** V(.7, .7, .3) * V(w, ln / 2, .016) + V(X, (y0 + y1) / 2, .016), vf[1]))(ball((0, 0, 0), 1., 60, 20)), s.m("ssole", F["sole"], rough=.7)))
        o = blob("slip", [ball((X, y0 + ln * .36, .062), (w * 1.02, ln * .37, .056)), ball((X, y1 - ln * .20, .046), (w * .90, ln * .22, .034))], .0045, fl, 3); v = verts(o); setv(o, v + normals(o) * (.0055 * nz(v, (60, 60, 60), 3., 2))[:, None]); A(o)
        sk = s.fabric("sock", F["sock"], "jersey").m; A(blob("sock", [tube([V(X, .012, .150), V(X, .010, .09), V(X, -.03, .060)], [.050, .050, .052], 24, 14, up=(0, 1, 0))], .0045, sk, 2)); [A(obj("sb", *tube(s.circ(V(X, .012, z), V(0, 0, 1), .0515, 60), .0055, 10, caps=False), s.m("sockb", F["band"], rough=.9))) for z in (.122, .140)]
        for sd in (-1, 1): A(obj("slipear", *ball((X + sd * w * .48, y0 + ln * .46, .122), (.019, .012, .026)), fl))                 # sleepy creature slippers
        for sd in (-1, 1): A(obj("slipeye", *tube([V(X + sd * w * .36 + .015 * t, y0 + ln * .10 + .010 * t * t, .088 - .006 * (1 - t * t)) for t in np.linspace(-1, 1, 8)], .0032, 8), s.m("dark", "#2A1418", rough=.4)))
        A(obj("slipnose", *ball((X, y0 - .002, .066), (.012, .010, .009)), s.mats["dark"].m))

    # ---------------- bigger hands on the same bones
    def _hands(s):
        n0 = len(s.parts); super()._hands(); k = s.c.get("hand_k", 1.5); ps = s.parts[n0:]; s.parts = s.parts[:n0]
        for o, v, bones, w in ps: K = bones[0][-1]; W = s.R["ha" + K][0]; v2 = W + (v - W) * k; setv(o, v2); s.parts.append((o, v2, bones, w)); o.data.materials[0] = s.m("handskin", s.c["skin"], rough=.50, spec=.3, sss=.10)
        for K in "LR":
            W = s.R["ha" + K][0]
            for b in ["ha" + K] + [f"{n}{j}{K}" for n in FIN for j in range(3)]: s.R[b] = tuple(W + (q - W) * k for q in s.R[b])

    def skinm(s):
        if "skin" not in s.mats: s.mats["skin"] = Mat(s.who + "_sk", s.c["skin"], .44, .35, sss=.10, coat=s.c.get("coat", .1))
        return s.mats["skin"]

    def _extras(s): n = s.c.get("neck_r", .07) * .86; s.skin(obj(s.who + "_neck", *tube([V(0, .006, s.sz - .05), V(0, .006, s.sz + .07)], [n, n], 32, 8, up=(0, 1, 0)), s.skinm().m), ["neck", "chest"], .03)

    def _hair(s): getattr(s, "_hair_" + s.c["style"])(s.face, s.headpiv, s.c)


def orient(v, f, c): q = f[len(f) // 2]; a, b, d = v[q[0]], v[q[1]], v[q[2]]; return float(np.cross(b - a, d - a) @ (a - c))
