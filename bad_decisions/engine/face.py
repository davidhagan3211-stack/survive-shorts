"""A talking, acting 3D face. The head is ONE mesh whose edge loops run round the mouth (built from a sculpted distance
field), so lips, jaw and cheeks really move; lids, brows, teeth, tongue and beard follow. set(**params) poses it per frame."""
import math
import numpy as np
from geo import *

P0 = dict(open=0., width=1., smile=0., smile_l=0., smile_r=0., pucker=0., up=0., down=0., press=0., side=0., teeth=0., tongue=0., bite=0.,
          brow_in=0., brow_out=0., brow_l=0., brow_r=0., furrow=0., lid=0., lid_l=0., lid_r=0., low=0., gx=0., gy=0., puff=0.)
NR, NF, NI = 128, 176, 7


class Face:
    def __init__(s, c, parent, name):
        s.c, s.name, s.root = c, name, parent; s.p = dict(P0); s.extra = []
        s.eye = V(*c.get("eye", (.062, -.112, .012))); s.re = c.get("re", .046); s.mz = c.get("mouth_z", -.108); s.mw = c.get("mouth_w", .30)
        s.ckx, s.ckz = c.get('ck', (.083, -.040)); s._field(); s._topology(); s._materials(); s._build(); s.set()

    # ---------------- the sculpt
    def sdf(s, p):
        c = s.c; w, jw, ch, cz = c.get("skull", .150), c.get("jaw", .118), c.get("chin", .052), c.get("chin_z", -.168)
        q = p.copy(); q[..., 0] = np.abs(q[..., 0])
        d = ell(q, (0, .018, .060), (w, .172, .142))
        d = smin(d, ell(q, (jw * .30, -.030, -.070), (jw * .78, .118, .100)), .06)
        d = smin(d, cap(q, (jw * .82, .030, -.080), (ch * .8, -.085, cz + .030), .036, .034), .05)                 # jaw line
        d = smin(d, ell(q, (ch * .35, -.118 - c.get("chin_y", 0), cz + .014), (ch, .042, .038)), .05)             # chin
        d = smin(d, ell(q, (c.get("cheek_x", .082), -.098, c.get("cheek_z", -.042)), (.046, .040, .040 * c.get("cheek", 1))), .05)
        d = smin(d, cap(q, (.018, -.146, .058), (.088, -.118, .060), .020, .016), .035)                             # brow ridge
        d = smax(d, -ell(q, tuple(s.eye + V(.002, -.022, 0)), (s.re * 1.12, s.re * .95, s.re * .98)), .022)         # sockets
        n = c.get("nose", {}); nw, nl, nz_ = n.get("w", .020), n.get("l", .046), n.get("z", -.046)
        d = smin(d, cap(q, (0, -.138, .040), (0, -.152 - nl * .42, nz_ + .016), n.get("bridge", .013), nw * .85), .022)
        d = smin(d, ell(q, (0, -.152 - nl * .55, nz_), (nw, nw * 1.05, nw * n.get("h", .92))), .018)
        d = smin(d, ell(q, (nw * .95, -.150 - nl * .22, nz_ - .004), (nw * .58, nw * .75, nw * .58)), .012)
        d = smax(d, -ell(q, (nw * .62, -.150 - nl * .36, nz_ - nw * .95), (nw * .26, nw * .42, nw * .30)), .004)     # nostrils
        d = smin(d, ell(q, (0, -.142, s.mz + .002), (.062, .036, .040)), .040)                                       # muzzle
        return d

    def _field(s):
        nt, na = 260, 420; s.nt, s.na = nt, na; t = np.linspace(0, math.pi, nt); a = np.linspace(-math.pi, math.pi, na + 1)[:-1]
        T, A = np.meshgrid(t, a, indexing="ij"); d = np.stack([np.sin(T) * np.sin(A), -np.sin(T) * np.cos(A), np.cos(T)], -1); r = np.full(T.shape, .34)
        for _ in range(46): r = r - .8 * s.sdf(d * r[..., None])
        for _ in range(2): r = (r * 2 + np.roll(r, 1, 1) + np.roll(r, -1, 1) + np.pad(r, ((1, 0), (0, 0)), "edge")[:-1] + np.pad(r, ((0, 1), (0, 0)), "edge")[1:]) / 6
        s.R = r

    def r(s, d):
        d = unit(d); t = np.arccos(np.clip(d[..., 2], -1, 1)) / math.pi * (s.nt - 1); a = (np.arctan2(d[..., 0], -d[..., 1]) + math.pi) / (2 * math.pi) * s.na
        i = np.minimum(t.astype(int), s.nt - 2); j = np.floor(a).astype(int); u, w = t - i, a - j; j0, j1 = j % s.na, (j + 1) % s.na; R = s.R
        return (R[i, j0] * (1 - w) + R[i, j1] * w) * (1 - u) + (R[i + 1, j0] * (1 - w) + R[i + 1, j1] * w) * u

    def on(s, x, z, out=0.):
        """the front face point at (x, z)"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); y = np.full(x.shape, -.17)
        for _ in range(12): p = np.stack([x, y, z], -1); l = np.linalg.norm(p, axis=-1); k = s.r(p); y = -np.sqrt(np.maximum(k * k - x * x - z * z, 1e-5))
        return np.stack([x, y - out, z], -1)

    def _topology(s):
        t = np.linspace(0, 1, NR); g = .20 * t + .25 * t ** 2 + .55 * t ** 4; ph = np.arange(NF) / NF * 2 * math.pi
        s.A = (s.mw / 2 + (math.pi - s.mw / 2) * g)[:, None]; s.B = (math.pi * g)[:, None]; s.ph = ph; s.g = (math.pi * g)[:, None] * np.ones((1, NF))
        y0 = s.on(0, s.mz)[1]; m = unit(V(0, y0, s.mz)); s.m = m; s.upv = unit(V(0, 0, 1) - m * m[2])
        s.U, s.W = s.A * np.cos(ph), s.B * np.sin(ph); s.faces = grid(NR, NF, True) + [tuple((NR - 1) * NF + j for j in range(NF))]
        n0 = NR * NF                                                  # inner mouth rings: lip thickness, then the dark cavity
        s.faces += [(n0 + j, n0 + (j + 1) % NF, (j + 1) % NF, j) for j in range(NF)] + grid(NI, NF, True, n0)[::1]
        f = s.faces; k = len(grid(NR, NF, True)) + 1 + NF; s.faces = [q[::-1] for q in f[:k] + [q[::-1] for q in f[k:]] + [tuple(n0 + (NI - 1) * NF + j for j in range(NF))]]

    def dirs(s, U, W):
        th = np.hypot(U, W); k = np.where(th > 1e-6, np.sin(th) / np.maximum(th, 1e-6), 1.)
        return np.cos(th)[..., None] * s.m + (k * U)[..., None] * V(1, 0, 0) + (k * W)[..., None] * s.upv

    # ---------------- the mouth: every frame
    def skin(s, p):
        c, s_ = np.cos(s.ph), np.sin(s.ph); up = s_ >= 0; U, W, g = s.U, s.W, s.g; hw = s.mw / 2; ax = np.abs(c)
        wid = p["width"] * (1 - .48 * p["pucker"]); sm = p["smile"] + lerp(p["smile_r"], p["smile_l"], ss(-.75, .75, c))
        corner = .150 * sm * (ax ** 2.2 - np.where(up, .05, .28)); arch = np.sqrt(np.maximum(1 - ax ** 2.4, 0))
        du0 = hw * c * (wid * (1 + .16 * np.maximum(sm, 0)) - 1) + p["side"] * .07
        dv0 = corner + np.where(up, (.10 * p["up"] + .055 * p["open"]) * arch, -(.10 * p["down"] + .035 * p["open"]) * arch) - .012 * p["press"] * np.where(up, 1, -1) * arch
        F = np.exp(-(g / np.where(up, .27, .34)) ** 1.7); U2, W2 = U + du0 * F, W + dv0 * F
        d = s.dirs(U2, W2); r = s.r(d); dist = g
        lipA = np.where(up, s.c.get("lip_up", .0048), s.c.get("lip_lo", .0068)) * (1 - .75 * ax ** 4) * (1 - .8 * p["press"]) * (1 + .8 * p["pucker"])
        r = r + lipA * np.exp(-((dist - .038) / .034) ** 2) - .0022 * np.exp(-((dist - .115) / .03) ** 2) * (1 - ax ** 2)
        r = r + .020 * p["pucker"] * np.exp(-(dist / .16) ** 2)
        x = d * r[..., None]
        sx = np.sign(x[..., 0]); smk = np.maximum(np.where(x[..., 0] > 0, p["smile"] + p["smile_l"], p["smile"] + p["smile_r"]), 0)      # cheeks bunch up
        ck = np.exp(-(((np.abs(x[..., 0]) - s.ckx) / .034) ** 2 + ((x[..., 2] - s.ckz) / .030) ** 2)) * (x[..., 1] < -.04)
        x = x + d * (ck * (.011 * smk + .010 * p["puff"]))[..., None]; x[..., 2] += ck * .006 * smk
        # the jaw: turns about the ears
        near = np.where(up, .5 - .5 * np.abs(s_) ** .45, .5 + .5 * np.abs(s_) ** .45); far = ss(.03, -.16, W)
        wj = lerp(np.broadcast_to(near, W.shape), far, ss(.0, .22, g)) * ss(2.15, 1.15, np.hypot(U * .9, W)); s.wj = wj
        x = s.jaw(x, wj, p); s.X = x
        inner = []
        for k, (q, push) in enumerate(((.985, .0015), (.965, .002), (.93, .001), (.86, 0), (.74, 0), (.60, 0), (.45, 0))):
            e = x[0] * q; e = e + np.stack([c * push, 0 * c, s_ * push * (.6 + p["open"])], -1); inner.append(e)
        return np.concatenate([x.reshape(-1, 3), np.concatenate(inner)])

    def jaw(s, x, w, p):
        a = np.radians(15.5) * p["open"] * w; py, pz = .035, -.050; y, z = x[..., 1] - py, x[..., 2] - pz; c, n = np.cos(a), np.sin(a)
        o = x.copy(); o[..., 1] = y * c - z * n + py; o[..., 2] = y * n + z * c + pz; return o

    # ---------------- parts
    def _materials(s):
        c = s.c; sk = s.msk = Mat(s.name + "_skin", c["skin"], .52, .32, sss=.10)
        sk.layer(c.get("blush", "#C96A55"), sk.fac("blush"), c.get("blush_k", .30))
        if c.get("freckles"): sk.layer(c["freckles"], sk.fac("freck", dots=(62, .26)), .62)
        if c.get("stubble"): sk.layer(c["stubble"], sk.fac("stub"), .22)
        if c.get("lines"): sk.layer(c["lines"], sk.fac("lines"), .45)
        if c.get("circles"): sk.layer(c["circles"], sk.fac("circ"), c.get("circ_k", .6))
        sk.layer(c["lip"], sk.fac("lip"), c.get("lip_k", .8)); sk.layer("#4A1418", sk.fac("inner", 0, .35)); sk.layer("#14060A", sk.fac("inner", .3, 1))
        s.mbrow = Mat(s.name + "_brow", c["brow_col"], .75, .2, bump=.5, bscale=260); s.mteeth = Mat("teeth", "#EFE6D6", .35, .4); s.mtongue = Mat("tongue", "#B5525A", .45, .4, sss=.2)
        e = s.meye = Mat(s.name + "_eye", "#FAF7F0", .12, .5, coat=.6)
        nd, ln = e.N, e.L; sep = nd.new("ShaderNodeVectorMath"); sep.operation = "NORMALIZE"; ln.new(e.tc.outputs["Object"], sep.inputs[0])
        dt = nd.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; dt.inputs[1].default_value = (0, -1, 0); ln.new(sep.outputs[0], dt.inputs[0]); ac = nd.new("ShaderNodeMath"); ac.operation = "ARCCOSINE"; ln.new(dt.outputs["Value"], ac.inputs[0])
        def disc(r, w=.02): m = nd.new("ShaderNodeMapRange"); m.inputs["From Min"].default_value = r + w; m.inputs["From Max"].default_value = r - w; ln.new(ac.outputs[0], m.inputs["Value"]); return m.outputs[0]
        if c.get("bloodshot"):                                       # pink whites, redder at the rim, thin veins
            e.layer("#F58F88", disc(9), .80 * c["bloodshot"]); rim = nd.new("ShaderNodeMapRange"); rim.inputs["From Min"].default_value = .32; rim.inputs["From Max"].default_value = 1.15; ln.new(ac.outputs[0], rim.inputs["Value"]); e.layer("#E0574F", rim.outputs[0], .85 * c["bloodshot"])
            vo = nd.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 62; wn = nd.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 60; ln.new(e.tc.outputs["Object"], wn.inputs["Vector"]); ad = nd.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.inputs["Factor"].default_value = .03; ln.new(e.tc.outputs["Object"], ad.inputs["A"]); ln.new(wn.outputs["Color"], ad.inputs["B"]); ln.new(ad.outputs["Result"], vo.inputs["Vector"])
            vr = nd.new("ShaderNodeMapRange"); vr.inputs["From Min"].default_value = .10; vr.inputs["From Max"].default_value = .015; ln.new(vo.outputs["Distance"], vr.inputs["Value"]); mu = nd.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; ln.new(vr.outputs[0], mu.inputs[0]); ln.new(rim.outputs[0], mu.inputs[1]); e.layer("#C22B2B", mu.outputs[0], .95 * c["bloodshot"])
        ir = c.get("iris_r", .40); e.layer("#1B1310", disc(ir)); e.layer(c["iris"], disc(ir - .055, .05)); e.layer(c.get("iris2", "#D9A860"), disc(ir * .66, .16), .45); e.layer("#070506", disc(ir * .55))
        s.mlash = Mat(s.name + "_lash", c.get("lash", "#1A1210"), .6, .2)

    def _build(s):
        c, n = s.c, s.name; v = s.skin(P0); o = s.head = obj(n + "_head", v, s.faces, s.msk.m, s.root); N = NR * NF; z0 = np.zeros(NI * NF); x = s.X.reshape(-1, 3); g = s.g.ravel(); ax = np.abs(np.cos(s.ph))
        put = lambda k, a: attr(o, k, np.concatenate([a, z0 if k != "inner" else np.repeat(np.linspace(.12, 1, NI), NF)]))
        put("lip", ss(.088, .062, s.g + .035 * ax ** 6).ravel() if 0 else ss(.090, .064, g)); put("inner", .30 * ss(.020, .004, g)); ax_ = np.abs(x[:, 0]); fr = x[:, 1] < -.02
        nn = s.c.get("nose", {}); put("blush", np.maximum(np.exp(-(((ax_ - .088) / .034) ** 2 + ((x[:, 2] + .040) / .027) ** 2)) * fr, .8 * np.exp(-((ax_ / .026) ** 2 + ((x[:, 2] - nn.get("z", -.046)) / .022) ** 2)) * (x[:, 1] < -.15)))
        put("freck", np.exp(-(((ax_ - .05) / .062) ** 2 + ((x[:, 2] + .028) / .030) ** 2)) * fr)
        ex, ez = ax_ - s.eye[0], x[:, 2] - s.eye[2]; rr = np.hypot(ex / (s.re * 1.30), (ez + s.re * .35) / (s.re * 1.28)); put("circ", ss(1.12, .86, rr) * (ez < .1 * s.re) * ss(.030, .046, ax_) * fr)
        put("stub", s.beard_mask(x, .012) * ss(.060, .10, g)); ln_ = lambda a, b, w: np.exp(-(np.linalg.norm(x[:, [0, 2]] * V(1, 1) - 0, axis=1) * 0 + cap(np.stack([ax_, 0 * ax_, x[:, 2]], 1), (a[0], 0, a[1]), (b[0], 0, b[1]), 0, 0) / w) ** 2) * fr
        put("lines", np.maximum(ln_((.040, -.058), (.066, -.100), .0022), .8 * ln_((.108, .004), (.124, .010), .0018)))
        # ears
        k = c.get("ear", 1.); arc = [(.012 * math.sin(a) * 0, -.030 * math.cos(a) * .9, .046 * math.sin(a)) for a in np.linspace(-1.9, 2.3, 12)]
        P = [ball((0, .004, 0), (.011, .026, .040)), tube([(.008, -y, z) for _, y, z in arc], [.0085] * 12, 10, 26), tube([(.006, .008, .024), (.010, .010, 0), (.006, -.006, -.020)], [.006, .008, .007], 10, 14), ball((.003, -.008, -.040), (.009, .013, .013)), ball((.006, -.024, -.006), (.007, .007, .010))]
        for sd in (1, -1):
            pv, pf = join(P); pv = rot(pv * k, (0, 0, 1), -24) + 0; w = s.r(V(1, .16, -.06 / .15 * .1)); pv = pv + V(w * .965, .022, c.get("ear_z", -.012)); pv[:, 0] *= sd; pf = pf if sd > 0 else [q[::-1] for q in pf]
            e = blob(f"{n}_ear{sd}", [(pv, pf)], .0026, s.msk.m, 3, s.root)
        # eyes: ball, lids, lash line, catch light
        s.balls, s.lids, s.lash = [], [], []; nb, na = 14, 40; s.psi = np.linspace(-1.50, 1.50, na)
        for sd in (1, -1):
            E = s.eye * V(sd, 1, 1); b = obj(f"{n}_eye{sd}", *ball((0, 0, 0), s.re, 48, 30), s.meye.m, s.root); b.location = E; s.balls.append(b)
            g_ = obj(f"{n}_glint{sd}", *ball((0, 0, 0), .0075, 12, 8), glint(), s.root); g_.location = E + unit(V(-.30, -1, .36)) * s.re * 1.005; g_.scale = (1, .35, 1.1); g_.rotation_euler = (.3, 0, .2); s.glints = getattr(s, 'glints', []) + [(g_, E)]
            obj(f"{n}_canthus{sd}", *ball(E + V(sd * s.re * .99, .004, .0), (.010, .020, .016)), s.msk.m, s.root); s.lids.append([obj(f"{n}_lid{sd}{u}", *join([s.lidmesh(sd, u, 0., 0.)]), s.msk.m, s.root) for u in (1, 0)]); s.lash.append(obj(f"{n}_lash{sd}", *s.lashmesh(sd, 0.), s.mlash.m, s.root))
        s.brows = [obj(f"{n}_brow{sd}", *s.browmesh(sd, P0), s.mbrow.m, s.root) for sd in (1, -1)]
        # teeth + tongue
        a = np.linspace(-1.05, 1.05, 30); arcx, arcy = .034 * np.sin(a), -.026 * np.cos(a); y0 = s.on(0, s.mz)[1] + .056; s.tcy = y0
        def teeth(z, h): pts = np.stack([arcx, arcy + y0, np.full(30, z)], 1); return tube(pts, h, 12, 60, flat=1)
        v, f = teeth(0, .0115); s.tu0 = v + V(0, 0, s.mz + .010); s.tu = obj(n + "_tu", s.tu0, f, s.mteeth.m, s.root); s.tl0 = teeth(0, .0095)[0] + V(0, .005, s.mz - .012); s.tl = obj(n + "_tl", s.tl0, f, s.mteeth.m, s.root)
        v, f = ball((0, 0, 0), (.030, .042, .011)); s.tg0 = v + V(0, y0 + .030, s.mz - .018); s.tg = obj(n + "_tongue", s.tg0, f, s.mtongue.m, s.root)

    def beard_mask(s, x, soft=.01):
        """jaw + chin + round the mouth; 0..1"""
        ax, y, z = np.abs(x[:, 0]), x[:, 1], x[:, 2]; lim = np.interp(ax, [0, .03, .06, .09, .12, .16], s.c.get("beard", [-.062, -.066, -.084, -.082, -.045, .02])); return ss(-soft, soft, lim - z) * ss(.055, .030, y) * ss(-.235, -.20, z)

    def shell(s, name, mask, thick, mat, rough=.0, rs=70., seed=0., follow=True, oct=2):
        """hair/beard grown on the head skin itself: follows every mouth shape. mask: fn(points) 0..1"""
        x = s.X.reshape(-1, 3); m = mask(x); keep = m > .02; F = [q for q in s.faces[:(NR - 1) * NF] if all(keep[list(q)])]; idx = np.array(sorted({i for q in F for i in q})); mp = {i: k for k, i in enumerate(idx)}
        h = thick * np.sqrt(np.clip(m[idx], 0, 1)) - s.sink(thick); n = nz(x[idx], (rs, rs, rs), seed, oct) if rough else 0; h = h + rough * n * m[idx]
        o = obj(name, x[idx], [[mp[i] for i in q] for q in F], mat, s.root); e = (o, idx, h); s.extra.append(e); s._grow(e); return o

    def sink(s, thick): return .0025

    def _grow(s, e):
        o, idx, h = e; x = s.X.reshape(-1, 3)[idx]; setv(o, x); setv(o, x + normals(o) * np.asarray(h)[:, None])

    def lidmesh(s, sd, upper, close, sq):
        """a curved skin lid sliding over the ball; close 0 rest .. 1 shut, negative = wide"""
        c = s.c; psi = s.psi; sl = c.get("slant", .06); r = s.re * 1.045; k = np.maximum(np.cos(np.clip(psi * 1.28, -1.57, 1.57)), 0) ** .6
        hi, lo = c.get("lid_up", .62), c.get("lid_lo", -.60); meet = -.22
        e = (lerp(hi, meet, close) if upper else lerp(lo, meet - .02, sq)) * k + sl * np.sin(psi) + (.02 * k - .05 * (1 - k)) * (1 if upper else -1)
        far = 3.12 if upper else -3.12; n = 12; rows = [np.full(len(psi), 0) + e]; R = [r * .985]
        prof = [(0, .985), (0, 1.03), (.05, 1.055), (.14, 1.05)] + [(t, 1.03) for t in np.linspace(.26, 1, n)]
        v = []
        for t, q in prof: b = lerp(e, far, t); v.append(np.stack([np.sin(psi), -np.cos(psi) * np.cos(b), np.cos(psi) * np.sin(b)], 1) * r * q)
        v = np.concatenate(v) * V(sd, 1, 1) + s.eye * V(sd, 1, 1); f = grid(len(prof), len(psi)); return v, (f if (sd > 0) != bool(upper) else [q[::-1] for q in f])

    def lashmesh(s, sd, close):
        c = s.c; psi = np.linspace(-1.12, 1.18, 26); k = np.maximum(np.cos(np.clip(psi * 1.28, -1.57, 1.57)), 0) ** .6; e = lerp(c.get("lid_up", .62), -.22, close) * k + c.get("slant", .06) * np.sin(psi) + .015; w = c.get("lash_w", .0022)
        r = s.re * 1.075; p = np.stack([np.sin(psi), -np.cos(psi) * np.cos(e), np.cos(psi) * np.sin(e)], 1) * r * V(sd, 1, 1) + s.eye * V(sd, 1, 1); u = np.linspace(0, 1, 26); flick = c.get("flick", 0.) * ss(.8, 1, u); p = p + np.stack([flick * sd, 0 * u, flick * .7], 1)
        return tube(p, w * (.35 + .65 * np.sin(math.pi * np.clip(u * .9 + .12, 0, 1)) ** .6), 8)

    def browmesh(s, sd, p):
        c = s.c; u = np.linspace(0, 1, 22); b = c.get("brow", {}); x = np.interp(u, [0, 1], [b.get("x0", .020), b.get("x1", .108)]) - .010 * p["furrow"] * (1 - u); one = p["brow_l"] if sd > 0 else p["brow_r"]
        z = s.eye[2] + b.get("z", s.re + .024) + b.get("arch", .010) * np.sin(math.pi * np.clip(u * 1.05, 0, 1)) - b.get("drop", .008) * u ** 2 + b.get("dz", 0) * (1 if sd > 0 else 0) + .032 * p["brow_in"] * (1 - u) ** 1.3 + .028 * p["brow_out"] * u + .026 * one * np.sin(math.pi * (.15 + .75 * u)) - .030 * p["furrow"] * (1 - u) ** 1.5
        w = b.get("w", .0105) * np.interp(u, [0, .12, .5, 1], [.72, 1, .92, .35]); pt = s.on(x, z, .003); pt[:, 0] *= sd
        v, f = tube(pt, w, 12, None, up=(0, -1, 0), flat=.62); return v, f

    def set(s, **kw):
        """pose the face"""
        p = s.p = {**P0, **kw}; setv(s.head, s.skin(p)); [s._grow(e) for e in s.extra]
        for i, sd in enumerate((1, -1)):
            g_, E = s.glints[i]; c0 = p["lid"] + (p["lid_l"] if sd > 0 else p["lid_r"]) + s.c.get("lid0", 0); g_.location = E + unit(V(-.28, -1, .34 - .55 * max(0, c0))) * s.re * 1.005; g_.hide_render = c0 > .75
            cl = p["lid"] + (p["lid_l"] if sd > 0 else p["lid_r"]) + s.c.get("lid0", 0); sq = np.clip(p["low"] + .28 * max(0, p["smile"]), -.2, 1); cl = max(-.45, min(1, cl + .25 * max(0, -p["gy"])))
            for o, u in zip(s.lids[i], (1, 0)): setv(o, s.lidmesh(sd, u, cl, max(sq, .0 if cl < .9 else 1.))[0])
            setv(s.lash[i], s.lashmesh(sd, cl)[0]); s.balls[i].rotation_euler = (-p["gy"] * .42, 0, p["gx"] * .50); setv(s.brows[i], s.browmesh(sd, p)[0])
        k_ = np.clip(p["width"] * (1 - .5 * p["pucker"]) * (.55 + .5 * p["open"] + .25 * max(0, p["smile"])) * s.mw / .34, .5, s.c.get('teeth_max', 1.45)); wd = lambda t: t * V(k_, 1, 1); w = np.ones(len(s.tl0)); setv(s.tu, wd(s.tu0) + V(0, 0, .011 * max(0, p["smile"]) * p["open"])); setv(s.tl, s.jaw(wd(s.tl0), w, p)); t = s.tg0 + V(0, -.016, .012) * p["tongue"]; setv(s.tg, s.jaw(t, np.full(len(t), .8), p))


_G = []
def glint():
    if not _G: m = Mat("glint", "#FFFFFF"); m.b.inputs["Emission Color"].default_value = (1, 1, 1, 1); m.b.inputs["Emission Strength"].default_value = 1.6; _G.append(m.m)
    return _G[0]
