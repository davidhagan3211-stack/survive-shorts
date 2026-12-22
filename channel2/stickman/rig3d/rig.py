"""rig3d: thin-3D stickmen with a real skeleton (owner, 2026-12-21: "investigate and improve the underlying character
animation system"; v2 2026-12-21 after the owner's 65/100 review of benchmark v1). Same identity as the approved 2D
drawing (simple/stickfig.js proportions + its face drawing as a texture), but as geometry in the 3D set, so the
characters get real perspective, light, shadows and contact.

Skeleton (per frame, solved here, then keyframed): root on the floor -> hips -> spine -> neck -> head; shoulders ->
elbows -> wrists; hips -> knees -> ankles. Two-bone IK with pole vectors for every limb.

v2 (owner review: floating feet, bouncing, weak contact, stiff cycles):
  * PELVIS REACH: the hips are lowered every frame until every planted / pinned foot is reachable, so a foot never
    hangs in the air short of the floor (the cause of the floating in v1); then smoothed (erode + blur, no pops)
  * GAIT CYCLES: walk / run / sprint by speed: stride length, swing share, knee lift, heel kick, toe-off + heel strike,
    flight phase only in the run; arms pump with bent elbows in the run and sprint (elbows drive back)
  * MOMENTUM: the body leans with the acceleration (into a sprint, back on a skid stop); the head is a damped spring
    driven by it (follow-through / overlap); landings and impacts squash the torso and head (squash and stretch)
  * TURNING IN PLACE: when the body turns while standing, the feet step round (no twisted legs)
  * FOOT OVERRIDES (slip, brace on a wall, tuck in a jump, sit on the floor), AIRBORNE ROOTS (path z: jumps, a child
    standing on a bed, being held up), each blended in and out like the hand pins
  * HAND CONTACT: the mitten's CENTRE lands on the target (v1: the wrist did, so the hand sank into doors); with a
    contact normal the palm lies flat against the surface
  * TIME REMAP: solve(times=[story time per frame]) gives slow motion with correct gait and motion blur
  * head_scale: the head-size test (owner: compare -10..15 %)

Use inside Blender (bpy):  from rig import Char;  c = Char("HERO", cast, faces_dir, head_scale=1.0)
    c.path([(t, x, y[, z]), ...])      root path (seconds, metres); z = the floor under the feet / airborne height
    c.face_dir([(t, yaw_deg), ...])    facing when standing still (moving: facing follows the velocity)
    c.face_lock = [(t0, t1)]           use face_dir even while moving (backing off, sliding)
    c.hips([(t, drop_m, lean_deg)])    crouch / lean keys (eased)
    c.squash([(t, s)])                 extra torso/head squash (+) / stretch (-) keys
    c.pop(t, amount)                   springy head stretch (surprise, impact)
    c.shake(t0, t1, amp)               strain tremble (effort)
    c.hand(side, t0, t1, fn, pole, blend, normal)   hand target override: fn(t) -> world (x, y, z)
    c.foot(side, t0, t1, fn, blend, pitch)          foot (ankle) target override
    c.look(t0, t1, fn)                 head looks at fn(t)
    c.expr([(t, "scared"), ...])       expression keys (blinks automatic; a jump to a big expression pops the head)
    c.solve(fps, n_frames[, times]); c.build(); c.key()
"""
import math
import bisect
import bpy
from mathutils import Vector, Matrix, Quaternion

UP = Vector((0, 0, 1))
INK = (0.012, 0.012, 0.012)
BIG = ("surprised", "scared", "terrified", "joy", "effort")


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
        i = bisect.bisect_right(ts, t) - 1; h = ts[i + 1] - ts[i]; s = (t - ts[i]) / h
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


def window(t, t0, t1, bl):
    """0..1 weight of an override active on [t0, t1], eased in/out over bl seconds"""
    if t < t0 - bl or t > t1 + bl: return 0.0
    if t < t0: return ease((t - (t0 - bl)) / bl) if bl > 0 else 1.0
    if t > t1: return ease(((t1 + bl) - t) / bl) if bl > 0 else 1.0
    return 1.0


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


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def V3(p):
    return p if isinstance(p, Vector) else Vector(p)


class Char:
    def __init__(self, name, cast, faces_dir, base_h=1.75, head_scale=1.0):
        c = cast[name]; self.name = name; self.c = c
        H = base_h * c["h"]; self.H = H
        self.r = 0.15 * base_h * c["hr"] * head_scale            # head radius (stickfig: 0.15 * base H * hr)
        self.T, self.U, self.F, self.TH, self.SH = 0.25 * H, 0.15 * H, 0.14 * H, 0.2 * H, 0.2 * H
        self.lw = 0.0068 * base_h * (0.85 if H < 1.4 else 1.0)    # limb radius ~ the 2D line weight
        self.ank = 0.03 * H; self.hip0 = self.TH + self.SH + self.ank - 0.02 * H   # knees never quite straight
        self.hx, self.sx = 0.045 * H, 0.085 * H                   # hip / shoulder half-spacing
        self.hand_r = 0.022 * H
        self.faces = faces_dir
        self._path = None; self._face = None; self._hips = (None, None); self._hands = {"L": [], "R": []}; self._look = []
        self._feet = {"L": [], "R": []}; self._sq = None; self._pops = []; self._shakes = []; self._spins = []
        self._expr = [(0.0, "neutral")]; self.blinks = True; self.face_lock = []
        self.calm = []                                            # windows with no momentum lean (carried, mid-air)

    # ------------------------------------------------------------------ authoring
    def path(self, keys):
        ts = [k[0] for k in keys]
        self._path = (pchip(ts, [k[1] for k in keys]), pchip(ts, [k[2] for k in keys]),
                      pchip(ts, [(k[3] if len(k) > 3 else 0.0) for k in keys]), ts[0], ts[-1])

    def face_dir(self, keys):
        # unwrap so eased keys take the short way (a full spin: spin())
        out, prev = [], None
        for t, a in keys:
            a = math.radians(a)
            if prev is not None: a = prev + wrap(a - prev)
            out.append((t, a)); prev = a
        self._face = keyed(out)

    def spin(self, t0, t1, deg):
        """an extra eased turn on top of the facing (e.g. 360: spinning round on the spot)"""
        self._spins.append((t0, t1, math.radians(deg)))

    def hips(self, keys):
        self._hips = (keyed([(t, d) for t, d, l in keys]), keyed([(t, math.radians(l)) for t, d, l in keys]))

    def squash(self, keys):
        self._sq = keyed(keys)

    def pop(self, t, amount=0.12):
        self._pops.append((t, amount))

    def shake(self, t0, t1, amp=0.01):
        self._shakes.append((t0, t1, amp))

    def hand(self, side, t0, t1, fn, pole=None, blend=0.22, normal=None):
        self._hands[side].append((t0, t1, fn, pole, blend, normal))

    def foot(self, side, t0, t1, fn, blend=0.15, pitch=None):
        self._feet[side].append((t0, t1, fn, blend, pitch))

    def look(self, t0, t1, fn):
        self._look.append((t0, t1, fn))

    def expr(self, keys):
        self._expr = sorted(keys)
        for (ta, ea), (tb, eb) in zip(self._expr, self._expr[1:]):
            if eb in BIG and ea != eb: self._pops.append((tb, 0.1))

    def root(self, t):
        fx, fy, fz, *_ = self._path; return Vector((fx(t), fy(t), fz(t)))

    # ------------------------------------------------------------------ solve: gait + IK, every frame
    def solve(self, fps, n, times=None):
        self.fps, self.n = fps, n
        T = list(times) if times is not None else [f / fps for f in range(n + 1)]
        assert len(T) == n + 1
        self.times = T
        P = [self.root(t) for t in T]

        def dT(a, b): return max(1e-4, T[b] - T[a])
        V = []
        for f in range(n + 1):
            a, b = max(0, f - 1), min(n, f + 1); v = (P[b] - P[a]) / dT(a, b); v.z = 0.0; V.append(v)
        spd = [v.length for v in V]
        A = [(V[min(n, f + 1)] - V[max(0, f - 1)]) / dT(max(0, f - 1), min(n, f + 1)) for f in range(n + 1)]
        # facing: the velocity when moving, the authored facing when still (smoothed both ways)
        yaw, y = [], None
        for f in range(n + 1):
            t = T[f]
            moving = spd[f] > 0.35 and not self._face_forced(t)
            want = math.atan2(-V[f].x, V[f].y) + math.pi if moving else (self._face(t) if self._face else (y if y is not None else 0.0))
            if y is None: y = want
            dt = T[f] - T[f - 1] if f else 0.0
            y += wrap(want - y) * min(1.0, (10.0 if moving else 14.0) * dt)
            yaw.append(y + sum(ease((t - a) / (b - a)) * d for a, b, d in self._spins))
        self.yaw = yaw
        legL = self.TH + self.SH
        # gait: a step every time the travelled distance crosses one step length; feet stay where they land.
        # Stride grows with speed (walk ~1.1 legL .. run/sprint 1.8 legL: cartoon-quick cadence), and each foot's
        # ground contact covers about one leg length, centred under the hips (the rest of the cycle is swing / flight),
        # so the pelvis never has to sink to reach a foot (v2: the v1 sprint stride left feet 1 m behind = crouching).
        Ls = self._stride
        phase, ph, steps, last_yaw = [0.0], 0.0, [], yaw[0]
        for f in range(1, n + 1):
            ds = math.hypot(P[f].x - P[f - 1].x, P[f].y - P[f - 1].y); v = spd[f]
            ph_new = ph + ds / Ls(v)
            if math.floor(ph_new) > math.floor(ph):
                steps.append((T[f], f, v)); last_yaw = yaw[f]
            elif v < 0.3 and abs(yaw[f] - last_yaw) > 0.55:
                steps.append((T[f] + 0.12, f, 0.8)); last_yaw = yaw[f]
            ph = ph_new; phase.append(ph)
        self.phase = phase
        foot = {1: [], -1: []}                                    # per foot: list of (t_land, pos, yaw, speed)
        for s_ in (1, -1):
            p0 = P[0] + yaw_m(yaw[0]) @ Vector((s_ * self.hx, 0, 0)); foot[s_].append((-1.0, p0, yaw[0], 0.0))
        k = 0
        for (t, f, v) in steps:
            s_ = 1 if k % 2 == 0 else -1
            if self._override_w(s_, t) > 0.01:                    # this foot is pinned / airborne: the other steps
                s_ = -s_
                if self._override_w(s_, t) > 0.01: continue
            fw = V[f].normalized() if V[f].length > 1e-4 else yaw_m(yaw[f]) @ Vector((0, -1, 0))
            lead = 0.5 * self._stance(v) * min(1.0, v / 1.0) - 0.04 * legL
            p = P[f] + fw * lead + yaw_m(yaw[f]) @ Vector((s_ * self.hx, 0, 0))
            foot[s_].append((t, p, yaw[f], v)); k += 1
        # after a foot override ends, the foot stays where the override left it (until its next step)
        for nm, s_ in (("L", 1), ("R", -1)):
            for (t0, t1, fn, bl, pf) in self._feet[nm]:
                te = t1 + bl; pe = V3(fn(t1)).copy(); pe.z = max(0.0, pe.z - self.ank)
                fe = min(n, bisect.bisect_left(T, te))
                foot[s_] = [st for st in foot[s_] if not (t0 - bl <= st[0] <= te)]
                if pe.z < 0.08 + self.root(t1).z:                 # it ended on the floor: hold it there
                    pe.z = self.root(t1).z; foot[s_].append((t1, pe, yaw[fe], 0.0))
        # settle: when the root stops, each foot that is not beside the hips steps there
        stops = [f for f in range(2, n + 1) if spd[f] < 0.08 and spd[f - 2] >= 0.08]
        for fstop in stops:
            t0 = T[fstop]
            for j, s_ in enumerate((1, -1)):
                fut = [st for st in foot[s_] if st[0] > t0]
                if fut: continue
                ts = t0 + 0.06 + 0.16 * j
                fe = min(n, bisect.bisect_left(T, ts) + 3)
                tgt = P[fe] + yaw_m(yaw[fe]) @ Vector((s_ * self.hx, 0, 0))
                last = max(foot[s_], key=lambda a: a[0])
                if (last[1] - tgt).length > 0.08 and self._override_w(s_, ts + 0.2) < 0.01:
                    foot[s_].append((ts + 0.2, tgt, yaw[fe], 0.6))
        for s_ in foot: foot[s_].sort(key=lambda a: a[0])
        self.plants = foot
        # momentum lean (forward accel -> lean in; braking -> lean back), low-passed
        lean_m, lm = [], 0.0
        for f in range(n + 1):
            fwd = yaw_m(yaw[f]) @ Vector((0, -1, 0)); af = A[f].dot(fwd)
            want = 0.0 if any(a <= T[f] <= b for a, b in self.calm) else max(-0.5, min(0.32, 0.05 * af))
            dt = T[f] - T[f - 1] if f else 0.0
            lm += (want - lm) * min(1.0, 12.0 * dt); lean_m.append(lm)
        # head follow-through: damped spring on head pitch / roll driven by the accelerations
        hp, hv, hr, hrv, HP, HR = 0.0, 0.0, 0.0, 0.0, [], []
        for f in range(n + 1):
            fwd = yaw_m(yaw[f]) @ Vector((0, -1, 0)); side = yaw_m(yaw[f]) @ Vector((1, 0, 0))
            af, al = A[f].dot(fwd), A[f].dot(side)
            if any(a <= T[f] <= b for a, b in self.calm): af = al = 0.0
            dt = T[f] - T[f - 1] if f else 0.0
            for _ in range(4):
                h = dt / 4
                hv += (-90 * hp - 9 * hv - 0.022 * af) * h; hp += hv * h
                hrv += (-90 * hr - 9 * hrv + 0.018 * al) * h; hr += hrv * h
            HP.append(max(-0.35, min(0.35, hp))); HR.append(max(-0.3, min(0.3, hr)))
        self._lean_m, self._hp, self._hr = lean_m, HP, HR
        # pass 1: where the feet are; pass 2: the pelvis height that reaches them; pass 3: the pose
        pre = [self._pre(f, P, V, spd) for f in range(n + 1)]
        lim = []
        for f, J in enumerate(pre):
            L = J["hipz"]
            for nm, s_ in (("L", 1), ("R", -1)):
                if not J["reach" + nm]: continue
                fp = J["fp" + nm]; hj = J["hipxy"] + J["side"] * (s_ * self.hx)
                dxy = math.hypot(hj.x - fp.x, hj.y - fp.y); R = 0.975 * legL
                if dxy < R: L = min(L, fp.z + self.ank + math.sqrt(R * R - dxy * dxy))
            lim.append(L)
        er = [min(lim[max(0, f - 2):f + 3]) for f in range(n + 1)]
        wts = (1, 4, 6, 4, 1)
        hz = [sum(w * er[min(n, max(0, f + k - 2))] for k, w in enumerate(wts)) / 16 for f in range(n + 1)]
        hz = [min(h, l + 0.01) for h, l in zip(hz, lim)]
        self.frames = [self._pose(f, pre[f], hz[f]) for f in range(n + 1)]
        # vertical acceleration of the hips -> landing squash
        zs = [J["hip"].z for J in self.frames]
        for f in range(1, n):
            dt = max(1e-3, (T[f + 1] - T[f - 1]) / 2)
            az = (zs[f + 1] - 2 * zs[f] + zs[f - 1]) / (dt * dt)
            self.frames[f]["sq"] += max(-0.06, min(0.12, 0.0035 * az))

    def _face_forced(self, t):
        return any(a <= t <= b for a, b in self.face_lock)

    def _override_w(self, s_, t):
        nm = "L" if s_ == 1 else "R"
        return max([window(t, t0, t1, bl) for (t0, t1, fn, bl, pf) in self._feet[nm]] + [0.0])

    def _stride(self, v):
        legL = self.TH + self.SH; return legL * (0.8 + 0.25 * min(max(v, 0.0), 4.0)) if v > 0.05 else legL

    def _stance(self, v):
        legL = self.TH + self.SH; return legL * (1.1 if v < 2.0 else 0.95)

    def _swing_frac(self, v):
        if v < 0.3: return 0.45
        return max(0.4, min(0.75, 1.0 - self._stance(v) / (2.0 * self._stride(v))))

    def _foot_at(self, s_, t):
        L = self.plants[s_]; legL = self.TH + self.SH
        for i in range(1, len(L)):
            t_land, p1, y1, v = L[i]; t_prev, p0, y0, _ = L[i - 1]
            run, sprint = v > 2.2, v > 4.2
            swing = self._swing_frac(v) * (t_land - t_prev) if t_prev > 0 else 0.26
            swing = max(0.13, min(swing, 0.45))
            if t < t_land - swing:
                return p0, y0, 0.0, True
            if t <= t_land:
                u = (t - (t_land - swing)) / swing
                if run:                                           # heel kicks up behind, knee drives through
                    e = ease(u) ** 1.25
                    lift = (0.24 if sprint else 0.17) * legL * math.sin(math.pi * min(1.0, u ** 0.75))
                    back = (p1 - p0); back.z = 0
                    kick = -back.normalized() * (0.1 * legL * math.sin(math.pi * u) * (1 - u)) if back.length > 1e-4 else Vector()
                    p = p0.lerp(p1, e) + Vector((0, 0, lift)) + kick
                    pitch = 0.9 * math.sin(math.pi * u) - 0.25 * max(0.0, u - 0.85) / 0.15
                else:
                    e = ease(u); lift = 0.075 * legL * math.sin(math.pi * u)
                    p = p0.lerp(p1, e) + Vector((0, 0, lift))
                    pitch = 0.45 * math.sin(math.pi * u)
                return p, y0 + wrap(y1 - y0) * ease(u), pitch, False
        return L[-1][1], L[-1][2], 0.0, True

    def _pre(self, f, P, V, spd):
        t = self.times[f]; yaw = self.yaw[f]; Rz = yaw_m(yaw); v = spd[f]
        fwd = Rz @ Vector((0, -1, 0)); side = Rz @ Vector((1, 0, 0))
        drop = self._hips[0](t) if self._hips[0] else 0.0
        leanK = self._hips[1](t) if self._hips[1] else 0.0
        run = min(1.0, v / 3.0); q = self.phase[f] % 1.0
        # bob: lowest just after contact; small (v1's big constant bob read as bouncing)
        bob = (-0.022 * math.cos(2 * math.pi * (q - 0.12)) * run - 0.008 * math.cos(2 * math.pi * q) * min(1, v / 1.2) * (1 - run)) * (self.H / 1.75)
        breathe = 0.005 * math.sin(t * 2.2) * (1 - min(1, v))
        sprint = max(0.0, min(1.0, (v - 3.2) / 1.6))
        lean = leanK + math.radians(9) * run + math.radians(9) * sprint + math.radians(2) * min(1, v) + self._lean_m[f]
        hipxy = P[f] + fwd * (0.05 * run)
        J = {"t": t, "yaw": yaw, "fwd": fwd, "side": side, "lean": lean, "run": run, "sprint": sprint, "v": v,
             "hipxy": Vector((hipxy.x, hipxy.y, 0.0)), "hipz": P[f].z + self.hip0 - drop + bob + breathe, "root": P[f]}
        for nm, s_ in (("L", 1), ("R", -1)):
            fp, fy, pitch, planted = self._foot_at(s_, t)
            w = self._override_w(s_, t); reach = planted
            for (t0, t1, fn, bl, pf) in self._feet[nm]:
                ww = window(t, t0, t1, bl)
                if ww > 0:
                    tgt = V3(fn(max(t0, min(t1, t)))) - Vector((0, 0, self.ank))
                    fp = fp.lerp(tgt, ww); reach = True
                    if pf is not None: pitch = pitch * (1 - ww) + (pf(t) if callable(pf) else pf) * ww
            J["fp" + nm], J["fyaw" + nm], J["fpitch" + nm], J["reach" + nm] = fp, fy, pitch, reach
        return J

    def _pose(self, f, J, hz):
        t, side, lean, run = J["t"], J["side"], J["lean"], J["run"]
        fwd = J["fwd"]
        shk = Vector()
        for (t0, t1, amp) in self._shakes:
            if t0 <= t <= t1:
                w = ease((t - t0) / 0.15) * ease((t1 - t) / 0.15)
                shk += Vector((math.sin(t * 71), math.sin(t * 53 + 1), math.sin(t * 61 + 2))) * amp * w
        hipc = J["hipxy"] + Vector((0, 0, hz)) + shk
        Rlean = Matrix.Rotation(lean, 3, side)
        up = Rlean @ UP; fw2 = Rlean @ fwd
        neck = hipc + up * self.T
        J.update({"hip": hipc, "neck": neck, "up": up, "fwd2": fw2})
        # legs: IK to the (now reachable) feet; knees bend forward
        for s_, nm in ((1, "L"), (-1, "R")):
            ank = J["fp" + nm] + Vector((0, 0, self.ank))
            hj = hipc + side * (s_ * self.hx)
            knee, ank2 = ik2(hj, ank, self.TH, self.SH, fwd + Vector((0, 0, 0.1)) + side * (s_ * 0.12))
            J["hip" + nm], J["knee" + nm], J["ank" + nm] = hj, knee, ank2
        # arms: walk = loose swing; run / sprint = pumping, elbows bent ~90 deg and driving back
        arm = self.U + self.F; sprint = J["sprint"]
        for s_, nm in ((1, "L"), (-1, "R")):
            sh = hipc + up * (0.86 * self.T) + side * (s_ * self.sx)
            sw = math.cos(math.pi * self.phase[f]) * (-s_)
            if J["v"] > 0.15:
                k = min(1.0, run * 1.4)
                fwd_amt = (0.1 + 0.32 * sw) * (1 - k) + (0.06 + (0.48 + 0.12 * sprint) * sw) * k
                down = (0.8 - 0.1 * abs(sw)) * (1 - k) + (0.42 - 0.2 * max(0.0, sw) + 0.12 * max(0.0, -sw)) * k
                local = fw2 * (fwd_amt * arm) - up * (down * arm) + side * (s_ * (0.06 + 0.06 * k) * arm)
                pole = -fw2 * 1.0 - up * (0.5 - 0.4 * k) + side * s_ * 0.35
            else:
                local = -up * (0.92 * arm) + side * (s_ * 0.13 * arm) + fw2 * (0.06 * arm + 0.01 * math.sin(t * 2.2))
                pole = -fw2 * 1.0 - up * 0.3 + side * s_ * 0.3
            tgt, nrm = sh + local, None
            for (t0, t1, fn, pl, bl, nf) in self._hands[nm]:
                w = window(t, t0, t1, bl)
                if w > 0:
                    tq = max(t0, min(t1, t)); tgt = tgt.lerp(V3(fn(tq)), w)
                    if pl is not None: pole = pole.lerp(V3(pl(t) if callable(pl) else pl), w)
                    if nf is not None and w > 0.5: nrm = V3(nf(tq) if callable(nf) else nf).normalized()
            if nrm is not None: tgt = tgt + nrm * (self.hand_r * 0.55)
            # the hand CENTRE lands on the target: aim the wrist a hand-length short of it
            el, wr = ik2(sh, tgt, self.U, self.F, pole)
            fd = (wr - el).normalized()
            el, wr = ik2(sh, tgt - fd * self.hand_r, self.U, self.F, pole)
            J["sh" + nm], J["el" + nm], J["wr" + nm], J["hc" + nm], J["hn" + nm] = sh, el, wr, wr + (wr - el).normalized() * self.hand_r, nrm
        # head: follow-through spring + looks (clamped) + a small nod with the run
        hc = neck + up * (0.02 * self.H + self.r)
        hy, hp = 0.0, 0.0
        for (t0, t1, fn) in self._look:
            w = window(t, t0, t1, 0.18)
            if w > 0:
                d = V3(fn(max(t0, min(t1, t)))) - hc
                ay = math.atan2(-d.x, d.y) + math.pi; dy = wrap(ay - J["yaw"])
                hy += max(-1.25, min(1.25, dy)) * w
                hp += max(-0.6, min(0.6, math.atan2(d.z, math.hypot(d.x, d.y)))) * w
        J["head"], J["hyaw"] = hc, hy
        J["hpitch"] = hp + 0.04 * math.sin(2 * math.pi * self.phase[f]) * run - self._hp[f]
        J["hroll"] = self._hr[f]
        sq = (self._sq(t) if self._sq else 0.0) + 0.03 * run * math.cos(2 * math.pi * (self.phase[f] % 1.0))
        J["sq"] = sq
        pp = 0.0
        for (tp, amt) in self._pops:
            if t >= tp: pp += amt * math.exp(-(t - tp) * 7.0) * math.sin((t - tp) * 24 + 0.6) / math.sin(0.6 + 1e-9) * 0.6
        J["pop"] = pp
        return J

    def expr_at(self, t):
        e = self._expr[0][1]
        for tk, ek in self._expr:
            if t >= tk: e = ek
        if self.blinks and e not in ("scared", "surprised", "tired", "relief", "blink", "terrified", "effort", "joy", "dizzy"):
            ph = (t + 0.37 * (hash(self.name) % 7)) % 3.1
            if ph < 0.1: return "blink"
        return e

    def at(self, t, key):
        """a joint position at story time t (interpolated between solved frames)"""
        T = self.times; i = max(0, min(len(T) - 2, bisect.bisect_right(T, t) - 1))
        u = 0.0 if T[i + 1] == T[i] else max(0.0, min(1.0, (t - T[i]) / (T[i + 1] - T[i])))
        a, b = self.frames[i][key], self.frames[i + 1][key]
        return a.lerp(b, u) if isinstance(a, Vector) else a + (b - a) * u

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
            # the shell surrounds the body: it must be invisible to light, or no lamp ever reaches the character (v1-v3 bug:
            # flat grey heads, black eye whites). Seen by the camera and in reflections only.
            lp = N.new("ShaderNodeLightPath"); m1 = N.new("ShaderNodeMath"); m2 = N.new("ShaderNodeMath"); m1.operation = m2.operation = "MAXIMUM"
            L.new(lp.outputs["Is Shadow Ray"], m1.inputs[0]); L.new(lp.outputs["Is Diffuse Ray"], m1.inputs[1])
            L.new(m1.outputs[0], m2.inputs[0]); L.new(geo.outputs["Backfacing"], m2.inputs[1]); L.new(m2.outputs[0], mix.inputs["Fac"])
            L.new(ink.outputs["BSDF"], mix.inputs[1]); L.new(tr.outputs["BSDF"], mix.inputs[2])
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
        skin = self._mat("skin", (1.0, 1.0, 0.98), 0.8, emit=0.12)
        tee = self._mat("tee", hexcol(self.c.get("shirt") or "#ffffff"), 0.8, emit=0.1)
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
        import bmesh
        for e in exprs:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.006)
            cap = bpy.context.object; cap.name = f"{self.name}_face_{e}"; me = cap.data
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
            b.inputs["Roughness"].default_value = 0.8
            L.new(img.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.12   # = the skin's fill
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
            fr = self._key_map[f] if getattr(self, "_key_map", None) else frame0 + f
            for s in ("L", "R"):
                self._seg(P["thigh" + s], J["hip" + s], J["knee" + s], lw)
                self._seg(P["shin" + s], J["knee" + s], J["ank" + s], lw)
                self._seg(P["uarm" + s], J["sh" + s], J["el" + s], lw)
                self._seg(P["farm" + s], J["el" + s], J["wr" + s], lw)
                self._at(P["knee" + s], J["knee" + s], Quaternion(), (lw,) * 3)
                self._at(P["elb" + s], J["el" + s], Quaternion(), (lw,) * 3)
                fd = (J["wr" + s] - J["el" + s]).normalized(); n = J["hn" + s]
                if n is not None:                                  # palm flat on the surface
                    z = fd - n * fd.dot(n)
                    z = z.normalized() if z.length > 1e-4 else Vector((0, 0, 1))
                    x = n.cross(z); q = Matrix((x, n, z)).transposed().to_quaternion()
                else:
                    q = Vector((0, 0, 1)).rotation_difference(fd)
                self._at(P["hand" + s], J["hc" + s], q, (0.03 * self.H, self.hand_r, 0.04 * self.H))
                q = Quaternion((0, 0, 1), J["fyaw" + s]) @ Quaternion((1, 0, 0), -J["fpitch" + s] * 0.5)
                self._at(P["shoe" + s], J["ank" + s] + Quaternion((0, 0, 1), J["fyaw" + s]) @ Vector((0, -0.025 * self.H, -0.012 * self.H)), q,
                         (0.03 * self.H, 0.055 * self.H, 0.02 * self.H))
            self._seg(P["neck"], J["neck"] - J["up"] * 0.02, J["head"] - J["up"] * self.r * 0.9, lw)
            sq = J["sq"]; ts = (0.085 * self.H * (1 + 0.5 * sq), 0.06 * self.H * (1 + 0.5 * sq), self.T * 0.56 * (1 - sq))
            tq = Quaternion((0, 0, 1), J["yaw"]) @ Quaternion((1, 0, 0), J["lean"])
            self._at(P["torso"], (J["hip"] + J["neck"]) / 2 + J["up"] * 0.01, tq, ts)
            hq = Quaternion((0, 0, 1), J["yaw"] + J["hyaw"]) @ Quaternion((0, 1, 0), J["hroll"]) @ Quaternion((1, 0, 0), -J["hpitch"])
            hs = 0.5 * sq - J["pop"]                               # squash (+) / stretch (-) of the head
            hsc = (self.r * (1 + 0.5 * hs), self.r * (1 + 0.5 * hs), self.r * (1 - hs))
            hpos = J["head"] - J["up"] * (self.r * hs)            # squash from the neck, not the centre
            self._at(P["head"], hpos, hq, hsc)
            e = self.expr_at(J["t"])
            for ek, cap in self.caps.items():
                self._at(cap, hpos, hq, hsc)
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
        return [(J["hip"], J["neck"], 0.07 * self.H), (J["head"], J["head"], self.r)] + \
               [(J["sh" + s], J["hc" + s], self.lw * 2) for s in "LR"] + [(J["hip" + s], J["ank" + s], self.lw * 2) for s in "LR"]


def seg_dist(a, b, c, d):
    """closest distance between segments ab and cd (sampled; good enough for a clearance report)"""
    best = 1e9
    for i in range(9):
        p = a.lerp(b, i / 8)
        u = c - d; w = d - p
        tt = 0.0 if u.length_squared < 1e-12 else max(0.0, min(1.0, -(w.dot(u)) / u.length_squared))
        best = min(best, (p - (d + u * tt)).length)
    return best


def _key_only(self, idx, f0):
    """key just these solved frames (index into self.frames) at timeline frame f0 + index: scenes with many frames build fast"""
    fr, self.frames = self.frames, [self.frames[i] for i in idx]; real = [f0 + i for i in idx]
    try:
        self._key_map = real; self.key(1)
    finally:
        self.frames = fr; self._key_map = None


Char.key_only = _key_only
