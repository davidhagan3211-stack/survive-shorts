"""rig3d: thin-3D stickmen with a real skeleton (owner, 2026-12-21: "investigate and improve the underlying character
animation system"). Same identity as the approved 2D drawing (simple/stickfig.js proportions + its face drawing as a
texture), but as geometry in the 3D set, so the characters get real perspective, light, shadows and contact.

Skeleton (per frame, solved here, then keyframed): root on the floor -> hips -> spine -> neck -> head; shoulders ->
elbows -> wrists; hips -> knees -> ankles. Two-bone IK with pole vectors for every limb, so feet are PLANTED where the
gait planner puts them (no sliding) and hands reach exact world points (a door handle, another character's back,
another character's hand). Rigid 3D limbs follow the joints; the face texture swaps per expression.

Use inside Blender (bpy):  from rig import Char;  c = Char("HERO", cast, faces_dir)
    c.path([(t, x, y), ...])           root path on the floor (seconds, metres); speed decides walk / run
    c.face_dir([(t, yaw_deg), ...])    facing when standing still (moving: facing follows the velocity)
    c.hips([(t, drop_m, lean_deg)])    crouch / lean keys (eased)
    c.hand(side, t0, t1, fn, pole)     hand target override: fn(t) -> world (x, y, z); side "L"/"R"
    c.look(t0, t1, fn)                 head looks at fn(t)
    c.expr([(t, "scared"), ...])       expression keys (blinks are added automatically)
    c.solve(fps, n_frames); c.build(); c.key()
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion

UP = Vector((0, 0, 1))
INK = (0.012, 0.012, 0.012)


def hexcol(h):
    h = h.lstrip("#"); return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def pchip(ts, vs):
    """monotone cubic through (ts, vs): smooth, no overshoot, flat where a value repeats (a stop)"""
    n = len(ts); d = [(vs[i + 1] - vs[i]) / (ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = (d[0] if n > 1 else 0), (d[-1] if n > 1 else 0)
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 2 / (1 / d[i - 1] + 1 / d[i])
    if n > 1 and abs(vs[1] - vs[0]) < 1e-9: m[0] = 0.0
    if n > 1 and abs(vs[-1] - vs[-2]) < 1e-9: m[-1] = 0.0

    def f(t):
        if t <= ts[0]: return vs[0]
        if t >= ts[-1]: return vs[-1]
        i = max(k for k in range(n - 1) if ts[k] <= t); h = ts[i + 1] - ts[i]; s = (t - ts[i]) / h
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]
    return f


def keyed(keys, default=0.0):
    """eased steps between (t, value) keys"""
    if not keys: return lambda t: default
    keys = sorted(keys)

    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1: return a + (b - a) * ease((t - t0) / max(1e-6, t1 - t0))
        return keys[-1][1]
    return f


def ik2(s, t, l1, l2, pole):
    """two-bone IK: start s, target t, bone lengths, pole = the direction the middle joint bends toward"""
    v = t - s; d = v.length
    if d < 1e-6: v = Vector((0, 0, -1)); d = 1e-6
    dirn = v / d; d = min(d, l1 + l2 - 1e-4); d = max(d, abs(l1 - l2) + 1e-4)
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d); h = math.sqrt(max(0.0, l1 * l1 - a * a))
    n = pole - dirn * pole.dot(dirn)
    if n.length < 1e-6: n = Vector((0, 0, 1)) - dirn * dirn.z
    n.normalize()
    return s + dirn * a + n * h, s + dirn * d


def yaw_m(yaw):
    return Matrix.Rotation(yaw, 3, "Z")


class Char:
    def __init__(self, name, cast, faces_dir, base_h=1.75):
        c = cast[name]; self.name = name; self.c = c
        H = base_h * c["h"]; self.H = H
        self.r = 0.15 * base_h * c["hr"]                          # head radius (stickfig: 0.15 * base H * hr)
        self.T, self.U, self.F, self.TH, self.SH = 0.25 * H, 0.15 * H, 0.14 * H, 0.2 * H, 0.2 * H
        self.lw = 0.0068 * base_h * (0.85 if H < 1.4 else 1.0)    # limb radius ~ the 2D line weight
        self.ank = 0.03 * H; self.hip0 = self.TH + self.SH + self.ank - 0.012 * H   # knees never quite straight
        self.hx, self.sx = 0.045 * H, 0.085 * H                   # hip / shoulder half-spacing
        self.faces = faces_dir
        self._path = None; self._face = None; self._hips = ([], []); self._hands = {"L": [], "R": []}; self._look = []
        self._expr = [(0.0, "neutral")]; self.blinks = True

    # ------------------------------------------------------------------ authoring
    def path(self, keys):
        ts = [k[0] for k in keys]
        self._path = (pchip(ts, [k[1] for k in keys]), pchip(ts, [k[2] for k in keys]), ts[0], ts[-1])

    def face_dir(self, keys):
        self._face = keyed([(t, math.radians(a)) for t, a in keys])

    def hips(self, keys):
        self._hips = (keyed([(t, d) for t, d, l in keys]), keyed([(t, math.radians(l)) for t, d, l in keys]))

    def hand(self, side, t0, t1, fn, pole=None, blend=0.22):
        self._hands[side].append((t0, t1, fn, pole, blend))

    def look(self, t0, t1, fn):
        self._look.append((t0, t1, fn))

    def expr(self, keys):
        self._expr = sorted(keys)

    def root(self, t):
        fx, fy, *_ = self._path; return Vector((fx(t), fy(t), 0.0))

    # ------------------------------------------------------------------ solve: gait + IK, every frame
    def solve(self, fps, n):
        self.fps, self.n = fps, n; dt = 1.0 / fps
        P = [self.root(f * dt) for f in range(n + 1)]
        V = [(P[min(n, f + 1)] - P[max(0, f - 1)]) / (2 * dt) for f in range(n + 1)]
        spd = [v.length for v in V]
        # facing: the velocity when moving, the authored facing when still (smoothed both ways)
        yaw, y = [], None
        for f in range(n + 1):
            want = math.atan2(-V[f].x, V[f].y) + math.pi if spd[f] > 0.35 and not self._face_forced(f * dt) else \
                (self._face(f * dt) if self._face else (y if y is not None else 0.0))
            if y is None: y = want
            dy = (want - y + math.pi) % (2 * math.pi) - math.pi
            y += dy * min(1.0, 9.0 * dt); yaw.append(y)
        self.yaw = yaw
        # gait: a step every time the travelled distance crosses one step length; feet stay where they land
        legL = self.TH + self.SH
        phase, ph, steps = [0.0], 0.0, []
        for f in range(1, n + 1):
            ds = (P[f] - P[f - 1]).length; v = spd[f]
            Ls = legL * (0.75 + 0.42 * min(v, 4.0)) if v > 0.05 else legL
            ph_new = ph + ds / Ls
            if math.floor(ph_new) > math.floor(ph):
                steps.append((f * dt, f, v))
            ph = ph_new; phase.append(ph)
        self.phase = phase
        side = lambda k: 1 if k % 2 == 0 else -1                 # step 0 = left foot (+x local)
        foot = {1: [], -1: []}                                    # per foot: list of (t_land, pos, yaw)
        for s_ in (1, -1):
            p0 = P[0] + yaw_m(yaw[0]) @ Vector((s_ * self.hx, 0, 0)); foot[s_].append((-1.0, p0, yaw[0], 0.0))
        for k, (t, f, v) in enumerate(steps):
            s_ = side(k); fw = V[f].normalized() if V[f].length > 1e-4 else yaw_m(yaw[f]) @ Vector((0, -1, 0))
            lead = 0.22 * legL * min(1.0, v / 2.0)
            p = P[f] + fw * lead + yaw_m(yaw[f]) @ Vector((s_ * self.hx, 0, 0))
            foot[s_].append((t, p, yaw[f], v))
        # settle: when the root stops, each foot that is not beside the hips steps there
        stops = [f for f in range(2, n + 1) if spd[f] < 0.08 and spd[f - 2] >= 0.08]
        for fstop in stops:
            t0 = fstop * dt
            for j, s_ in enumerate((1, -1)):
                fut = [st for st in foot[s_] if st[0] > t0]
                if fut: continue
                ts = t0 + 0.06 + 0.16 * j
                fe = min(n, int(ts * fps) + 3)
                tgt = P[fe] + yaw_m(yaw[fe]) @ Vector((s_ * self.hx, 0, 0))
                if (foot[s_][-1][1] - tgt).length > 0.08:
                    foot[s_].append((ts + 0.2, tgt, yaw[fe], 0.6))
        for s_ in foot: foot[s_].sort(key=lambda a: a[0])
        self.foot = foot
        self.frames = [self._pose(f, P, V, spd) for f in range(n + 1)]

    def _face_forced(self, t):
        return getattr(self, "face_lock", None) is not None and any(a <= t <= b for a, b in self.face_lock)

    def _foot_at(self, s_, t):
        L = self.foot[s_]; legL = self.TH + self.SH
        for i in range(1, len(L)):
            t_land, p1, y1, v = L[i]; t_prev, p0, y0, _ = L[i - 1]
            run = v > 2.0
            swing = (0.62 if run else 0.42) * (t_land - t_prev) if t_prev > 0 else 0.28
            swing = max(0.16, min(swing, 0.45))
            if t < t_land - swing:
                return p0, y0, 0.0, True
            if t <= t_land:
                u = (t - (t_land - swing)) / swing; e = ease(u)
                lift = (0.16 if run else 0.07) * legL * math.sin(math.pi * u)
                p = p0.lerp(p1, e) + Vector((0, 0, lift))
                return p, y0 + (((y1 - y0 + math.pi) % (2 * math.pi)) - math.pi) * e, math.sin(math.pi * u) * (0.6 if run else 0.3), False
        return L[-1][1], L[-1][2], 0.0, True

    def _pose(self, f, P, V, spd):
        t = f / self.fps; yaw = self.yaw[f]; Rz = yaw_m(yaw); v = spd[f]
        fwd = Rz @ Vector((0, -1, 0)); side = Rz @ Vector((1, 0, 0))
        drop = self._hips[0](t) if self._hips[0] else 0.0
        leanK = self._hips[1](t) if self._hips[1] else 0.0
        run = min(1.0, v / 3.0); q = self.phase[f] % 1.0
        bob = (-0.045 * math.cos(2 * math.pi * q) * run - 0.012 * math.cos(2 * math.pi * q) * min(1, v / 1.2) * (1 - run)) * (self.H / 1.75)
        breathe = 0.006 * math.sin(t * 2.2) * (1 - min(1, v))
        lean = leanK + math.radians(14) * run + math.radians(3) * min(1, v)
        hipc = P[f] + Vector((0, 0, self.hip0 - drop + bob + breathe)) + fwd * (0.06 * run)
        Rlean = Matrix.Rotation(lean, 3, side)
        up = Rlean @ UP; fw2 = Rlean @ fwd
        neck = hipc + up * self.T
        J = {"hip": hipc, "neck": neck, "up": up, "fwd": fw2, "side": side, "yaw": yaw, "lean": lean}
        # legs
        for s_, nm in ((1, "L"), (-1, "R")):
            fp, fy, pitch, planted = self._foot_at(s_, t)
            ank = fp + Vector((0, 0, self.ank))
            hj = hipc + side * (s_ * self.hx)
            knee, ank2 = ik2(hj, ank, self.TH, self.SH, fw2 + Vector((0, 0, 0.15)))
            J["hip" + nm], J["knee" + nm], J["ank" + nm], J["fyaw" + nm], J["fpitch" + nm] = hj, knee, ank2, fy, pitch
        # arms: swing with the opposite leg; overrides blend in/out
        arm = self.U + self.F
        for s_, nm in ((1, "L"), (-1, "R")):
            sh = hipc + up * (0.86 * self.T) + side * (s_ * self.sx)
            sw = math.cos(math.pi * self.phase[f]) * (-s_)
            amp = 0.25 + 0.75 * run
            if v > 0.15:
                local = fw2 * ((0.08 + 0.42 * sw * amp) * arm * (0.6 + 0.4 * run)) - up * ((0.72 - 0.28 * run) * arm) + side * (s_ * 0.06 * arm)
            else:
                local = -up * (0.93 * arm) + side * (s_ * 0.12 * arm) + fw2 * (0.05 * arm + 0.01 * math.sin(t * 2.2))
            tgt, pole = sh + local, (-fw2 * 1.0 - up * 0.3 + side * s_ * 0.3)
            for (t0, t1, fn, pl, bl) in self._hands[nm]:
                if t0 - bl <= t <= t1 + bl:
                    w = ease((t - (t0 - bl)) / bl) if t < t0 else (ease(((t1 + bl) - t) / bl) if t > t1 else 1.0)
                    tgt = tgt.lerp(Vector(fn(max(t0, min(t1, t)))), w)
                    if pl is not None: pole = pole.lerp(Vector(pl(t) if callable(pl) else pl), w)
            el, wr = ik2(sh, tgt, self.U, self.F, pole)
            J["sh" + nm], J["el" + nm], J["wr" + nm] = sh, el, wr
        # head: looks at a target (clamped), small nod with the run
        hc = neck + up * (0.02 * self.H + self.r)
        hy, hp = 0.0, 0.0
        for (t0, t1, fn) in self._look:
            if t0 - 0.2 <= t <= t1 + 0.2:
                w = ease((t - (t0 - 0.2)) / 0.2) if t < t0 else (ease(((t1 + 0.2) - t) / 0.2) if t > t1 else 1.0)
                d = Vector(fn(max(t0, min(t1, t)))) - hc
                ay = math.atan2(-d.x, d.y) + math.pi; dy = (ay - yaw + math.pi) % (2 * math.pi) - math.pi
                hy += max(-1.2, min(1.2, dy)) * w
                hp += max(-0.5, min(0.5, math.atan2(d.z, math.hypot(d.x, d.y)))) * w
        J["head"], J["hyaw"], J["hpitch"] = hc, hy, hp + 0.05 * math.sin(2 * math.pi * self.phase[f]) * run
        return J

    def expr_at(self, t):
        e = self._expr[0][1]
        for tk, ek in self._expr:
            if t >= tk: e = ek
        if self.blinks and e not in ("scared", "surprised", "tired", "relief", "blink"):
            ph = (t + 0.37 * (hash(self.name) % 7)) % 3.1
            if ph < 0.1: return "blink"
        return e

    # ------------------------------------------------------------------ geometry
    def _mat(self, name, col, rough=0.55, emit=0.0):
        m = bpy.data.materials.new(f"{self.name}_{name}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
        b.inputs["Specular IOR Level"].default_value = 0.15 if rough > 0.7 else 0.5
        if emit:
            b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
        return m

    def _outline(self, ob, thick):
        """inverted hull: the black drawn outline of the 2D style, as real geometry"""
        m = bpy.data.materials.get("rig_outline")
        if m is None:
            m = bpy.data.materials.new("rig_outline"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
            for x in list(N): N.remove(x)
            out = N.new("ShaderNodeOutputMaterial"); geo = N.new("ShaderNodeNewGeometry"); mix = N.new("ShaderNodeMixShader")
            ink = N.new("ShaderNodeBsdfDiffuse"); ink.inputs["Color"].default_value = (*INK, 1)
            tr = N.new("ShaderNodeBsdfTransparent")
            L.new(geo.outputs["Backfacing"], mix.inputs["Fac"]); L.new(ink.outputs["BSDF"], mix.inputs[1]); L.new(tr.outputs["BSDF"], mix.inputs[2])
            L.new(mix.outputs["Shader"], out.inputs["Surface"])
        ob.data.materials.append(m)
        md = ob.modifiers.new("outline", "SOLIDIFY"); md.thickness = thick; md.offset = 1.0
        md.use_flip_normals = True; md.material_offset = len(ob.data.materials) - 1; md.use_rim = False

    def _new(self, kind, nm, mat, **kw):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1, depth=1, location=(0, 0, 0))
        elif kind == "sph":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=kw.get("seg", 24), ring_count=kw.get("ring", 12), radius=1)
        ob = bpy.context.object; ob.name = f"{self.name}_{nm}"; ob.data.materials.append(mat)
        bpy.ops.object.shade_smooth(); ob.rotation_mode = "QUATERNION"; return ob

    def build(self):
        ink = self._mat("ink", INK, 0.9)
        skin = self._mat("skin", (1.0, 1.0, 0.98), 0.8, emit=0.95)
        tee = self._mat("tee", hexcol(self.c.get("shirt") or "#ffffff"), 0.8, emit=0.45)
        self.parts = {}
        for nm in ("thighL", "shinL", "thighR", "shinR", "uarmL", "farmL", "uarmR", "farmR", "neck"):
            self.parts[nm] = self._new("cyl", nm, ink)
        for nm in ("kneeL", "kneeR", "elbL", "elbR"):
            self.parts[nm] = self._new("sph", nm, ink, seg=10, ring=6)
        for nm in ("handL", "handR", "shoeL", "shoeR"):
            self.parts[nm] = self._new("sph", nm, ink, seg=16, ring=8)
        self.parts["torso"] = self._new("sph", "torso", tee, seg=32, ring=16); self._outline(self.parts["torso"], 0.1)
        hd = self._new("sph", "head", skin, seg=48, ring=24); self._outline(hd, 0.06); self.parts["head"] = hd
        # expression decals: front caps of a sphere just outside the head, planar-projected UVs
        self.caps = {}
        exprs = sorted({e for _, e in self._expr} | {"blink"})
        for e in exprs:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.006)
            cap = bpy.context.object; cap.name = f"{self.name}_face_{e}"; me = cap.data
            import bmesh
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[fc for fc in bm.faces if fc.calc_center_median().y > -0.25], context="FACES")
            uv = bm.loops.layers.uv.verify()                     # the image reads the ACTIVE uv map
            for fc in bm.faces:
                for lp in fc.loops:
                    co = lp.vert.co; lp[uv].uv = (0.5 + co.x / 2.0, 0.5 + co.z / 2.0)
            bm.to_mesh(me); bm.free()
            m = bpy.data.materials.new(f"{self.name}_face_{e}"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
            img = N.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(f"{self.faces}/{self.name}_{e}.png"); img.extension = "CLIP"
            b = N["Principled BSDF"]; L.new(img.outputs["Color"], b.inputs["Base Color"]); L.new(img.outputs["Alpha"], b.inputs["Alpha"])
            b.inputs["Roughness"].default_value = 0.5
            me.materials.append(m); bpy.ops.object.shade_smooth(); cap.rotation_mode = "QUATERNION"
            cap.visible_shadow = False; self.caps[e] = cap

    # ------------------------------------------------------------------ keyframes
    def _seg(self, ob, a, b, rad):
        d = b - a; L = max(1e-4, d.length)
        ob.location = (a + b) / 2; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d / L); ob.scale = (rad, rad, L)

    def _at(self, ob, p, quat, scale):
        ob.location = p; ob.rotation_quaternion = quat; ob.scale = scale

    def key(self, frame0=1):
        P = self.parts; lw = self.lw
        for f, J in enumerate(self.frames):
            fr = frame0 + f
            for s in ("L", "R"):
                self._seg(P["thigh" + s], J["hip" + s], J["knee" + s], lw)
                self._seg(P["shin" + s], J["knee" + s], J["ank" + s], lw)
                self._seg(P["uarm" + s], J["sh" + s], J["el" + s], lw)
                self._seg(P["farm" + s], J["el" + s], J["wr" + s], lw)
                self._at(P["knee" + s], J["knee" + s], Quaternion(), (lw,) * 3)
                self._at(P["elb" + s], J["el" + s], Quaternion(), (lw,) * 3)
                fd = (J["wr" + s] - J["el" + s]).normalized()
                self._at(P["hand" + s], J["wr" + s] + fd * 0.022 * self.H, Vector((0, 0, 1)).rotation_difference(fd),
                         (0.03 * self.H, 0.022 * self.H, 0.04 * self.H))
                q = Quaternion((0, 0, 1), J["fyaw" + s]) @ Quaternion((1, 0, 0), -J["fpitch" + s] * 0.5)
                self._at(P["shoe" + s], J["ank" + s] + Quaternion((0, 0, 1), J["fyaw" + s]) @ Vector((0, -0.025 * self.H, -0.012 * self.H)), q,
                         (0.03 * self.H, 0.055 * self.H, 0.02 * self.H))
            self._seg(P["neck"], J["neck"] - J["up"] * 0.02, J["head"] - J["up"] * self.r * 0.9, lw)
            tq = Quaternion((0, 0, 1), J["yaw"]) @ Quaternion((1, 0, 0), J["lean"])
            self._at(P["torso"], (J["hip"] + J["neck"]) / 2 + J["up"] * 0.01, tq, (0.085 * self.H, 0.06 * self.H, self.T * 0.56))
            hq = Quaternion((0, 0, 1), J["yaw"] + J["hyaw"]) @ Quaternion((1, 0, 0), -J["hpitch"])
            self._at(P["head"], J["head"], hq, (self.r,) * 3)
            e = self.expr_at(f / self.fps)
            for ek, cap in self.caps.items():
                self._at(cap, J["head"], hq, (self.r,) * 3)
                cap.hide_render = ek != e; cap.keyframe_insert("hide_render", frame=fr)
                cap.keyframe_insert("location", frame=fr); cap.keyframe_insert("rotation_quaternion", frame=fr); cap.keyframe_insert("scale", frame=fr)
            for ob in P.values():
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_quaternion", frame=fr); ob.keyframe_insert("scale", frame=fr)
        for ob in list(P.values()) + list(self.caps.values()):
            ad = ob.animation_data
            if ad and ad.action:
                fcs = getattr(ad.action, "fcurves", None) or [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
                for fc in fcs:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT" if fc.data_path == "hide_render" else "LINEAR"

    # ------------------------------------------------------------------ checks
    def capsules(self, f):
        """collision proxies for the clearance check: (a, b, radius) in world space"""
        J = self.frames[f]
        return [(J["hip"], J["neck"], 0.075 * self.H), (J["head"], J["head"], self.r)] + \
               [(J["sh" + s], J["wr" + s], self.lw * 2) for s in "LR"] + [(J["hip" + s], J["ank" + s], self.lw * 2) for s in "LR"]


def seg_dist(a, b, c, d):
    """closest distance between segments ab and cd (sampled; good enough for a clearance report)"""
    best = 1e9
    for i in range(9):
        p = a.lerp(b, i / 8)
        u = c - d; w = d - p
        tt = 0.0 if u.length_squared < 1e-12 else max(0.0, min(1.0, -(w.dot(u)) / u.length_squared))
        best = min(best, (p - (d + u * tt)).length)
    return best
