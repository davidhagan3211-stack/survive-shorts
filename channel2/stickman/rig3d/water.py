"""Moving water for the rig3d scenes (owner 2026-12-22: waves, splashes, believable flooding). Pure numpy: deterministic,
so every render job recomputes the same water; no caches to ship.

  Sea(x0, x1, y0, y1, dx)      a height field: 2-D wave equation with damping, reflecting walls / solid masks, foam that is
                               born where the surface breaks and is carried by it
     .push(x, y, r, dh)        displace water (a foot, a body, a landing); .swell(fn) adds a travelling swell; .step(dt)
     .mesh(name, mat) / .show(t_frame, level)     one mesh per frame (shape + "foam" vertex attribute)
  Spray(name, mat, seed)       liquid: ballistic particles with drag, collision with floor / walls, drawn as thousands of
                               thin drops stretched along their motion (instances)
     .jet(t0, t1, rate, pos, vel, spread, r) .burst(t0, n, pos, vel, spread, r) .show(t)
"""
import math
import numpy as np
import bpy


class Sea:
    rate = 1.0            # 24 / fps

    def __init__(self, x0, x1, y0, y1, dx=0.05, c=1.6, damp=0.55, seed=1):
        self.x = np.arange(x0, x1 + dx / 2, dx); self.y = np.arange(y0, y1 + dx / 2, dx); self.dx = dx
        self.X, self.Y = np.meshgrid(self.x, self.y, indexing="ij")
        n = self.X.shape
        self.h = np.zeros(n); self.v = np.zeros(n); self.f = np.zeros(n); self.c, self.damp = c, damp
        self.solid = np.zeros(n, bool); self.rng = np.random.default_rng(seed); self.t = 0.0
        self.ob = None

    def push(self, x, y, r, dh):
        """raise (dh > 0) or press the surface near (x, y); volume is kept by the opposite ring"""
        dh *= self.rate; d2 = ((self.X - x) ** 2 + (self.Y - y) ** 2) / (r * r)
        self.h += dh * (1 - d2) * np.exp(-d2) * ~self.solid
        self.f = np.clip(self.f + min(1.0, abs(dh) * 5) * np.exp(-d2 * 0.6) * (0.35 + 0.65 * self.rng.random(self.f.shape)), 0, 0.92)

    def chop(self, amp):
        """turbulence: a few random kicks per step"""
        for _ in range(4):
            i = self.rng.integers(0, len(self.x)); j = self.rng.integers(0, len(self.y))
            self.push(self.x[i], self.y[j], self.rng.uniform(0.12, 0.35), self.rng.uniform(-amp, amp))

    def _lap(self, a):
        p = np.pad(a, 1, mode="edge"); s = np.pad(self.solid, 1, mode="constant")
        out = np.zeros_like(a)
        for sl, ss in ((p[2:, 1:-1], s[2:, 1:-1]), (p[:-2, 1:-1], s[:-2, 1:-1]), (p[1:-1, 2:], s[1:-1, 2:]), (p[1:-1, :-2], s[1:-1, :-2])):
            out += np.where(ss, 0.0, sl - a)
        return out

    def step(self, dt, drift=(0.0, 0.0)):
        n = max(1, int(math.ceil(self.c * dt / (0.6 * self.dx)))); d = dt / n
        for _ in range(n):
            self.v += (self.c / self.dx) ** 2 * self._lap(self.h) * d
            self.v *= math.exp(-self.damp * d); self.h += self.v * d
        self.h -= self.h[~self.solid].mean() * 0.2
        self.h = np.clip(self.h, -0.5, 0.6)
        steep = np.hypot(*np.gradient(self.h, self.dx))
        self.f = np.clip(self.f * math.exp(-1.7 * dt) + np.clip(steep - 0.5, 0, 1) * dt * 4, 0, 1)
        if drift != (0.0, 0.0):                                   # the foam travels with the current
            i = (self.X - drift[0] * dt - self.x[0]) / self.dx; j = (self.Y - drift[1] * dt - self.y[0]) / self.dx
            i = np.clip(i, 0, len(self.x) - 1.001); j = np.clip(j, 0, len(self.y) - 1.001)
            a, b = i.astype(int), j.astype(int); u, w = i - a, j - b; F = self.f
            self.f = F[a, b] * (1 - u) * (1 - w) + F[a + 1, b] * u * (1 - w) + F[a, b + 1] * (1 - u) * w + F[a + 1, b + 1] * u * w
        self.t += dt

    def at(self, x, y):
        i = int(np.clip(round((x - self.x[0]) / self.dx), 0, len(self.x) - 1)); j = int(np.clip(round((y - self.y[0]) / self.dx), 0, len(self.y) - 1))
        return float(self.h[i, j])

    def slope(self, x, y):
        e = 2 * self.dx; return (self.at(x + e, y) - self.at(x - e, y)) / (2 * e), (self.at(x, y + e) - self.at(x, y - e)) / (2 * e)

    def mesh(self, name, mat):
        nx, ny = self.X.shape; k = np.arange(nx * ny).reshape(nx, ny)
        q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1)[~self.solid[:-1, :-1]].reshape(-1, 4)
        me = bpy.data.meshes.new(name); me.from_pydata(np.stack([self.X.ravel(), self.Y.ravel(), np.zeros(nx * ny)], 1).tolist(), [], q.tolist())
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.attributes.new("foam", "FLOAT", "POINT")
        me.materials.append(mat); self.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.ob); return self.ob

    def show(self, level, extra=None):
        me = self.ob.data; z = level + self.h + (extra(self.X, self.Y) if extra else 0.0)
        me.vertices.foreach_set("co", np.stack([self.X, self.Y, z], -1).astype(np.float32).ravel())
        me.attributes["foam"].data.foreach_set("value", self.f.astype(np.float32).ravel()); me.update()


def water_material(name, deep=(0.02, 0.09, 0.1), rough=0.06, trans=0.45, scale=7.0, foam_col=(0.78, 0.88, 0.9), glow=0.0):
    """sea water with lacy foam where the simulation says so (vertex attribute "foam") and fine ripples in the normal"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough; b.inputs["IOR"].default_value = 1.33
    b.inputs["Transmission Weight"].default_value = trans
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "foam"
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "4D"; vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = scale
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = scale * 0.8; nz.inputs["Detail"].default_value = 5
    wr = N.new("ShaderNodeVectorMath"); wr.operation = "MULTIPLY_ADD"; wr.inputs[1].default_value = (0.35, 0.35, 0.35)
    L.new(nz.outputs["Color"], wr.inputs[0]); L.new(tc.outputs["Object"], wr.inputs[2]); L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(wr.outputs[0], vo.inputs["Vector"])
    lace = N.new("ShaderNodeMapRange"); lace.inputs["From Min"].default_value = 0.0; lace.inputs["From Max"].default_value = 0.14; lace.inputs["To Min"].default_value = 1.0; lace.inputs["To Max"].default_value = 0.0
    L.new(vo.outputs["Distance"], lace.inputs["Value"])
    # broken foam: the lace is torn up by noise and mixed with fine bubbles, so it reads as froth and never as cracks
    br = N.new("ShaderNodeTexNoise"); br.noise_dimensions = "4D"; br.inputs["Scale"].default_value = scale * 2.6; br.inputs["Detail"].default_value = 6; br.inputs["Roughness"].default_value = 0.72; L.new(tc.outputs["Object"], br.inputs["Vector"])
    bk = N.new("ShaderNodeMapRange"); bk.inputs["From Min"].default_value = 0.4; bk.inputs["From Max"].default_value = 0.62; L.new(br.outputs["Fac"], bk.inputs["Value"])
    fr = N.new("ShaderNodeMath"); fr.operation = "MULTIPLY_ADD"; L.new(lace.outputs[0], fr.inputs[0]); L.new(bk.outputs[0], fr.inputs[1]); hf = N.new("ShaderNodeMath"); hf.operation = "MULTIPLY"; hf.inputs[1].default_value = 0.42; L.new(bk.outputs[0], hf.inputs[0]); L.new(hf.outputs[0], fr.inputs[2])
    th = N.new("ShaderNodeMath"); th.operation = "MULTIPLY_ADD"; th.inputs[1].default_value = 0.8; L.new(fr.outputs[0], th.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 1.15; ad.inputs[2].default_value = -0.8; L.new(at.outputs["Fac"], ad.inputs[0]); L.new(ad.outputs[0], th.inputs[2])
    cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.05; cl.inputs["From Max"].default_value = 0.55; L.new(th.outputs[0], cl.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*deep, 1); mx.inputs[7].default_value = (*foam_col, 1); L.new(cl.outputs[0], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])
    ro = N.new("ShaderNodeMapRange"); ro.inputs["To Min"].default_value = rough; ro.inputs["To Max"].default_value = 0.75; L.new(cl.outputs[0], ro.inputs["Value"]); L.new(ro.outputs[0], b.inputs["Roughness"])
    tr = N.new("ShaderNodeMapRange"); tr.inputs["To Min"].default_value = trans; tr.inputs["To Max"].default_value = 0.0; L.new(cl.outputs[0], tr.inputs["Value"]); L.new(tr.outputs[0], b.inputs["Transmission Weight"])
    rp = N.new("ShaderNodeTexNoise"); rp.noise_dimensions = "4D"; rp.inputs["Scale"].default_value = 9; rp.inputs["Detail"].default_value = 4; L.new(tc.outputs["Object"], rp.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.28; bp.inputs["Distance"].default_value = 0.05; L.new(rp.outputs["Fac"], bp.inputs["Height"]); f2 = N.new("ShaderNodeTexNoise"); f2.noise_dimensions = "4D"; f2.inputs["Scale"].default_value = 34; f2.inputs["Detail"].default_value = 3; L.new(tc.outputs["Object"], f2.inputs["Vector"])
    b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.16; b2.inputs["Distance"].default_value = 0.012; L.new(f2.outputs["Fac"], b2.inputs["Height"]); L.new(bp.outputs["Normal"], b2.inputs["Normal"]); L.new(b2.outputs["Normal"], b.inputs["Normal"])      # capillary ripples: a light breaks into glitter, not one white blob
    if glow: b.inputs["Emission Color"].default_value = (*deep, 1); b.inputs["Emission Strength"].default_value = glow
    m["clock"] = 1
    def tick(t):
        vo.inputs["W"].default_value = t * 0.25; nz.inputs["W"].default_value = t * 0.3; rp.inputs["W"].default_value = t * 0.9; f2.inputs["W"].default_value = t * 2.2; br.inputs["W"].default_value = t * 0.5
    return m, tick


class Spray:
    def __init__(self, name, mat, seed=1, g=9.8, floor=None, walls=None, fat=1.1):
        self.rng = np.random.default_rng(seed); self.P = []; self.g, self.floor, self.walls = g, floor, walls or []
        me = bpy.data.meshes.new(name); self.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.ob)
        ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree"); N, L = ng.nodes, ng.links
        ng.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
        def attr(n, typ):
            q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = typ; q.inputs["Name"].default_value = n; return q.outputs[0]
        ic = N.new("GeometryNodeMeshIcoSphere"); ic.inputs["Subdivisions"].default_value = 2 if name.startswith("bub") else 1; ic.inputs["Radius"].default_value = 1.0
        ss = N.new("GeometryNodeSetShadeSmooth"); mt = N.new("GeometryNodeSetMaterial"); mt.inputs["Material"].default_value = mat
        L.new(ic.outputs[0], ss.inputs[0]); L.new(ss.outputs[0], mt.inputs[0])
        al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"; L.new(attr("vel", "FLOAT_VECTOR"), al.inputs["Vector"])
        ip = N.new("GeometryNodeInstanceOnPoints"); mp = N.new("GeometryNodeMeshToPoints"); L.new(i.outputs[0], mp.inputs[0])
        L.new(mp.outputs[0], ip.inputs["Points"]); L.new(mt.outputs[0], ip.inputs["Instance"])
        L.new(al.outputs[0], ip.inputs["Rotation"]); L.new(attr("scl", "FLOAT_VECTOR"), ip.inputs["Scale"]); L.new(ip.outputs[0], o.inputs[0])
        self.ob.modifiers.new("gn", "NODES").node_group = ng; self.fat = fat; self.done = None

    def burst(self, t0, n, pos, vel, spread=0.6, r=0.02, box=(0.05, 0.05, 0.05), dur=0.05, life=1.6):
        R = self.rng; p = np.array(pos) + R.uniform(-1, 1, (n, 3)) * np.array(box); v = np.array(vel) + R.normal(0, 1, (n, 3)) * np.broadcast_to(spread, 3)
        self.P.append((t0 + R.uniform(0, dur, n), p, v, r * R.uniform(0.35, 1.15, n), np.full(n, life))); self.done = None

    def jet(self, t0, t1, rate, pos, vel, spread=0.35, r=0.03, box=(0.03, 0.1, 0.1), life=1.6, ramp=None):
        n = int((t1 - t0) * rate); R = self.rng; tt = np.sort(R.uniform(t0, t1, n)); k = np.array([ramp(x) for x in tt])[:, None] if ramp else 1.0
        p = np.array(pos) + R.uniform(-1, 1, (n, 3)) * np.array(box); v = np.array(vel) * k + R.normal(0, 1, (n, 3)) * np.broadcast_to(spread, 3)
        self.P.append((tt, p, v, r * R.uniform(0.5, 1.2, n), np.full(n, life))); self.done = None

    def _sim(self, t, dt=1 / 96):
        T, p, v, r, life = (np.concatenate([q[k] for q in self.P]) for k in range(5)); p, v = p.copy(), v.copy()
        k = np.arange(T.min(), t, dt) if len(T) else []
        for s in k:
            on = T <= s
            v[on, 2] -= self.g * dt; v[on] *= 1 - 0.35 * dt; p[on] += v[on] * dt
            for ax, lim, sign, rest in self.walls:                 # (axis, position, +1 = keep above it, bounce)
                hit = on & ((p[:, ax] - lim) * sign < 0); p[hit, ax] = lim; v[hit, ax] *= -rest; v[hit] *= 0.8
                v[hit] += self._n[hit] * np.abs(v[hit]).sum(1, keepdims=True) * 0.18
            if self.floor is not None:
                z = self.floor(p[:, 0], p[:, 1], s); hit = on & (p[:, 2] < z); p[hit, 2] = np.broadcast_to(z, len(p))[hit]; v[hit, 2] *= -0.22; v[hit, :2] *= 0.86
        a = t - T; ok = (a >= 0) & (a < life); return p[ok], v[ok], r[ok] * np.clip((life[ok] - a[ok]) / 0.35, 0.05, 1)

    def show(self, t, cam=None, near=0.8):
        if not self.P: return
        n = sum(len(q[0]) for q in self.P); self._n = np.random.default_rng(5).normal(0, 1, (n, 3))
        p, v, r = self._sim(t)
        if cam is not None:                                    # no giant drops on the lens
            k = np.linalg.norm(p - np.array(cam), axis=1) > near; p, v, r = p[k], v[k], r[k]
        me = self.ob.data; me.clear_geometry()
        self.ob.hide_render = len(p) == 0
        if len(p) == 0: return
        me.vertices.add(len(p)); me.vertices.foreach_set("co", p.astype(np.float32).ravel())
        sp = np.linalg.norm(v, axis=1); scl = np.stack([r, r, r * (1 + np.minimum(self.fat * sp, 9))], 1)      # streaks along the motion
        for n_, d_ in (("vel", v), ("scl", scl)):
            (me.attributes.get(n_) or me.attributes.new(n_, "FLOAT_VECTOR", "POINT")).data.foreach_set("vector", d_.astype(np.float32).ravel())
        me.update()


def liquid(name="liquid", tint=(0.72, 0.9, 0.93), milk=0.35):
    """aerated water in the air: part clear, part white froth, so it reads against a dark room"""
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = 0.08; b.inputs["IOR"].default_value = 1.33
    b.inputs["Transmission Weight"].default_value = 1 - milk; return m
