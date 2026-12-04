"""The action library: turns a character's storyboard actions into a pose (P) + face (F) for every frame.

Layers, evaluated frame by frame in order (stateful, so springs, lags and blinks carry across frames):
  legs  - one locomotion/stance action at a time (walk, trudge, run, back, turn, crouch, fall_back, sit, get_up,
          jump, stand). Feet are planted on the real terrain; the pelvis drops automatically so legs never
          hyper-extend. Produces footstep / impact events for sound + snow fx.
  body  - upper-body actions (arms, spine, head) blended by weight; each holds its end pose until the next one
          on the same channels takes over, so there is never a snap back to a default.
  look  - head + eyes turn toward a target with a natural lag (eyes lead, head follows, a blink on big turns).
  face  - expression presets with transitions + automatic blinks.
Character space: the character faces -Y, +X is her LEFT, Z up. Hands are in chest rest space (see sk/pose.py).
"""
import math, os
from mathutils import Vector, Matrix
from sk.util import smooth, smoother, ease_out, ease_in, back_out, clamp, lerp, n1, fbm, frame_map, two_bone_ik
from sk.pose import base_pose, base_face
from sk.nina import REST, GRIP_TOP_REST, LENS_REST, HC, HR, MOUTH_D

FPS = 30
WRIST_MAX = math.radians(75)
HAND_TURN, HAND_TURN_FAST = 18.0, 55.0          # deg per frame
FAST_ACTS = {"smack", "recoil", "flail", "throw", "catch", "fall_back", "jump", "hold_up", "shake", "jolt", "catch_fall"}
GROUND_CONTACT = {"catch_fall", "push_up"}
BLEND_OUT = {"brace": 16, "wave": 14, "hold_up": 12}   # hand release frames for poses far from the arms' rest (default 10)
BLEND_OUT.update({"hold_under": 18, "brush_shoulder": 14, "swim": 12})     # (2026-12-04)
BLEND_IN = {"fists_up": 7, "hug": 11, "brace": 6, "point": 7, "peer": 9, "aim": 6, "wave": 6, "hold_up": 3, "smack": 4, "recoil": 2, "flail": 4}   # frames
LEG = 0.70                 # thigh + shin
HIP_Z = 0.80               # pelvis rest height above the root
ANKLE_Z = 0.10


def fwd_of(th):
    return Vector((math.sin(th), -math.cos(th), 0))


def right_of(th):
    return Vector((-math.cos(th), -math.sin(th), 0))


def yaw_to(d):
    return math.atan2(d.x, -d.y)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def V(x):
    return Vector(x) if not isinstance(x, Vector) else x.copy()


# ====================================================================================== legs
STYLES = {   # stride (m), lift (m), sink into snow (m), lean fwd (rad), bob (m), swing share of a step
    "walk":   dict(stride=0.55, lift=0.10, sink=0.03, lean=0.05, bob=0.025, swing=0.85, arms=0.10),
    "trudge": dict(stride=0.42, lift=0.24, sink=0.08, lean=0.22, bob=0.035, swing=0.80, arms=0.07),
    "run":    dict(stride=0.95, lift=0.22, sink=0.04, lean=0.25, bob=0.05, swing=0.95, arms=0.18),
    "sneak":  dict(stride=0.38, lift=0.12, sink=0.04, lean=0.18, bob=0.015, swing=0.80, arms=0.03),
    "back":   dict(stride=0.36, lift=0.14, sink=0.05, lean=-0.18, bob=0.04, swing=0.80, arms=0.0),
}


class Legs:
    """Precomputes root / feet / pelvis for every frame from the character's leg actions."""

    def __init__(self, start, yaw, acts, nframes, ground, events, name):
        self.ground, self.events, self.name = ground, events, name
        self.N = nframes
        self.frames = {}
        root = Vector((start[0], start[1], 0))
        _g0 = ground(start[0], start[1])
        if _g0 > 1.0:              # (2026-12-04) starting on a raised surface (tiny_max: a 45 m table): root on it, not at z 0
            root.z = _g0           # (snow/kitchen starts are below 1 m: unchanged)
        R = right_of(yaw)
        feet = {"R": root + R * 0.11, "L": root - R * 0.11}
        st = dict(root=root, yaw=yaw, feet=feet, fyaw={"R": yaw - 0.15, "L": yaw + 0.15}, mode="stand",
                  pel=Vector((0, 0, 0)), prot=(0.0, 0.0, 0.0), lean=0.0, twist=0.0, swing=0.0, knee={}, lift={})
        acts = sorted(acts, key=lambda a: a["f0"])
        self.plants = []         # (frame, pos, yaw, side, depth) footprints
        f = 1
        for a in acts:
            while f < a["f0"]:
                self.frames[f] = self._stand(st, f)
                f += 1
            fn = getattr(self, "_" + a["act"])
            out = fn(st, a)
            for k, v in out.items():
                if k <= self.N:
                    self.frames[k] = v
            f = max(f, a["f1"] + 1)
            st = dict(self.frames[min(a["f1"], self.N)]) if a["f1"] <= self.N else st
            st["feet"] = {k: v.copy() for k, v in st["feet"].items()}
        while f <= self.N:
            self.frames[f] = self._stand(st, f)
            f += 1

    # -- helpers
    def gz(self, p):
        return self.ground(p.x, p.y)

    def _pack(self, st, **kw):
        s = dict(st)
        s.update(kw)
        s["feet"] = {k: v.copy() for k, v in s["feet"].items()}
        s["fyaw"] = dict(s["fyaw"])
        s["knee"] = dict(s.get("knee", {}))
        s["lift"] = dict(s.get("lift", {}))
        return s

    def _reach_limit(self, root, yaw, pel, feet, prot=(0, 0, 0)):
        """Highest pelvis_off.z that keeps both legs within reach (no hyper-extension)."""
        Ry = Matrix.Rotation(yaw, 3, "Z")
        lim = 0.0
        for s, x in (("R", -1), ("L", 1)):
            hip_xy = root + Ry @ Vector((0.095 * x + pel.x, pel.y, 0))
            ank = feet[s] + Vector((0, 0, ANKLE_Z))
            hz = (hip_xy - ank)
            hz.z = 0
            reach = (LEG * 0.975) ** 2 - hz.length_squared
            top = ank.z + math.sqrt(max(0.01, reach))        # max hip z
            lim = min(lim, top - (root.z + HIP_Z))
        return lim

    def _stand(self, st, f):
        s = self._pack(st)
        if st.get("mode") in ("sit", "crouch", "kneel", "fours"):
            return s
        s["mode"] = "stand"
        s["swing"] = 0.0
        s["lift"] = {}
        # weight shift + settle
        sh = 0.012 * math.sin(f / 17.0)
        pel = Vector((sh, 0.0, -0.035 + 0.006 * math.sin(f / 11.0)))
        pel.z = min(pel.z, self._reach_limit(s["root"], s["yaw"], pel, s["feet"]) - 0.005)
        s["pel"] = pel
        s["prot"] = (0.02, 0.02 * math.sin(f / 17.0), 0.0)
        s["lean"] = st.get("lean", 0.0) * 0.0 + 0.03
        s["twist"] = 0.0
        return s

    # -- locomotion: walk / trudge / run / sneak / back (stagger backwards)
    def _walk(self, st, a, style=None):
        p = a["p"]
        sty = dict(STYLES[style or a["act"]])
        sty.update({k: p[k] for k in sty if k in p})
        f0, f1 = a["f0"], a["f1"]
        dur = max(2, f1 - f0)
        S = st["root"].copy()
        T = Vector((*p["to"], 0)) if "to" in p else S + fwd_of(st["yaw"]) * p.get("by", 1.0) * (-1 if a["act"] == "back" else 1)
        T.z = 0
        S.z = 0
        dvec = T - S
        dist = dvec.length
        d = dvec.normalized() if dist > 1e-4 else fwd_of(st["yaw"])
        backwards = a["act"] == "back"
        y0 = st["yaw"]
        if "face" in p:
            y1 = math.radians(p["face"]) if not isinstance(p["face"], str) else y0
        elif backwards:
            y1 = yaw_to(-d)
        else:
            y1 = yaw_to(d) if dist > 1e-4 else y0
        y1 = y0 + wrap(y1 - y0)
        n = max(1, round(dist / sty["stride"])) if dist > 1e-4 else 1
        R1 = right_of(y1)
        # which foot moves first: the one further behind along d
        along = {k: (v - S).dot(d) for k, v in st["feet"].items()}
        first = "R" if along["R"] <= along["L"] else "L"
        order = [first if i % 2 == 0 else ("L" if first == "R" else "R") for i in range(n + 1)]
        moves = []
        for i, side in enumerate(order):
            s_al = dist * min(1.0, (i + 1) / n)
            lat = -0.11 if side == "R" else 0.11      # R foot on her right (-X in char space -> right_of)
            tgt = S + d * s_al + R1 * (-lat)
            if a["act"] == "back" and p.get("stumble") and i == len(order) - 1:
                tgt += d * 0.12                        # the last step goes too far: off balance
            moves.append((side, tgt))
        # timing: irregular for stagger/stumble
        weights = [1.0] * len(moves)
        if p.get("stumble"):
            weights = [0.8 + 0.5 * ((i * 37) % 7) / 7 for i in range(len(moves))]
        tot = sum(weights)
        bounds, acc = [], 0.0
        for w in weights:
            bounds.append((f0 + dur * acc / tot, f0 + dur * (acc + w) / tot))
            acc += w
        out = {}
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        cur = {k: v.copy() for k, v in feet0.items()}
        start_of = {}
        fy0 = dict(st["fyaw"])
        for f in range(f0, f1 + 1):
            feet = {}
            lift = {}
            fyaw = {}
            swing_side, u_sw = None, 0.0
            for i, (side, tgt) in enumerate(moves):
                a0, a1 = bounds[i]
                sw_end = a0 + (a1 - a0) * sty["swing"]
                if a0 <= f < sw_end or (f == f1 and i == len(moves) - 1 and f < a1 + 1 and False):
                    if (i, side) not in start_of:
                        start_of[(i, side)] = cur[side].copy()
                    u = clamp((f - a0) / max(1e-3, sw_end - a0))
                    swing_side, u_sw = side, u
                elif f >= sw_end and i not in [m for m in start_of if isinstance(m, int)]:
                    pass
            # place each foot: planted at its latest finished target, or swinging
            for side in ("R", "L"):
                pos = feet0[side]
                yv = fy0[side]
                for i, (sd, tgt) in enumerate(moves):
                    if sd != side:
                        continue
                    a0, a1 = bounds[i]
                    sw_end = a0 + (a1 - a0) * sty["swing"]
                    toe = -0.15 if side == "R" else 0.15
                    if f >= sw_end:
                        pos, yv = tgt, y1 + toe
                    elif f >= a0:
                        u = clamp((f - a0) / max(1e-3, sw_end - a0))
                        k = smoother(u)
                        h = sty["lift"] * math.sin(math.pi * u) ** 2 * (1.3 - 0.6 * u)  # eases off the snow, peaks early, sets down softly
                        q = pos.lerp(tgt, k)
                        g = self.gz(q) - sty["sink"] * (1 - math.sin(math.pi * u))
                        feet[side] = Vector((q.x, q.y, g + h))
                        lift[side] = u
                        fyaw[side] = lerp(yv, y1 + toe, k)
                        break
                if side not in feet:
                    feet[side] = Vector((pos.x, pos.y, self.gz(pos) - sty["sink"]))
                    fyaw[side] = yv
            for i, (side, tgt) in enumerate(moves):     # events: plant (step) and lift-off (kick)
                a0, a1 = bounds[i]
                sw_end = a0 + (a1 - a0) * sty["swing"]
                if int(round(sw_end)) == f:
                    gp = Vector((tgt.x, tgt.y, self.gz(tgt)))
                    self.events.append(dict(f=f, type="step", who=self.name, pos=tuple(gp), style=a["act"], side=side))
                    self.plants.append((f, gp, y1, side, sty["sink"] + 0.03))
                if int(round(a0)) == f and a["act"] in ("trudge", "run", "back"):
                    p0 = feet0[side] if i < 2 else moves[i - 2][1]
                    self.events.append(dict(f=f, type="kick", who=self.name, pos=tuple(Vector((p0.x, p0.y, self.gz(p0)))), style=a["act"]))
            # root between the feet (weighted to the stance foot), smooth yaw turn
            mid = (feet["R"] + feet["L"]) * 0.5
            mid.z = 0
            u_all = clamp((f - f0) / dur)
            yaw = lerp(y0, y1, smoother(clamp(u_all / 0.45)))
            root = Vector((mid.x, mid.y, 0))
            root.z = (self.gz(feet["R"]) + self.gz(feet["L"])) * 0.5 - sty["sink"]
            swing = 0.0
            if swing_side:
                swing = (1 if swing_side == "L" else -1) * math.sin(math.pi * (u_sw - 0.5))   # +: L leg forward
            bob = sty["bob"] * (1 - math.sin(math.pi * u_sw)) if swing_side else sty["bob"]
            stance = 0.0 if not swing_side else (1 if swing_side == "R" else -1)        # stance on L -> +X
            pel = Vector((0.022 * stance * math.sin(math.pi * u_sw), 0.0, -0.03 - bob))
            if backwards:
                pel.y += 0.02
            st2 = self._pack(st, root=root, yaw=yaw, feet=feet, fyaw=fyaw, lift=lift, mode=a["act"])
            pel.z = min(pel.z, self._reach_limit(root, yaw, pel, feet) - 0.004)
            twist = 0.10 * swing * (sty["stride"] / 0.5)
            st2.update(pel=pel, prot=(sty["lean"] * 0.4, 0.04 * stance, -twist * 0.6), lean=sty["lean"], twist=twist,
                       swing=swing * sty["arms"] / 0.1, knee={})
            out[f] = st2
        return out

    _trudge = _walk
    _run = _walk
    _sneak = _walk
    _back = _walk

    def _turn(self, st, a):
        p = dict(a["p"])
        th = math.radians(p["face"]) if "face" in p else yaw_to(Vector((*p["toward"], 0)) - st["root"])
        delta = wrap(th - st["yaw"])
        n = max(1, math.ceil(abs(delta) / math.radians(75)))   # big turns = several re-planting steps, never a pivot
        out = {}
        cur = st
        f0, f1 = a["f0"], a["f1"]
        for i in range(n):
            g0 = f0 + round((f1 - f0) * i / n)
            g1 = f0 + round((f1 - f0) * (i + 1) / n)
            a2 = dict(a, f0=g0, f1=g1, act="walk")
            a2["p"] = dict(p, face=math.degrees(st["yaw"] + delta * (i + 1) / n), to=tuple(cur["root"].xy), stride=0.3,
                           lift=0.07, sink=STYLES["walk"]["sink"])
            a2["p"].pop("toward", None)
            seg = self._walk(cur, a2)
            out.update(seg)
            cur = dict(seg[max(seg)])
        return out

    # -- stances
    def _crouch(self, st, a):
        """Squat down (to reach the ground / hide). p: depth (m, default 0.38)."""
        p = a["p"]
        depth = p.get("depth", 0.38)
        out = {}
        f0, f1 = a["f0"], a["f1"]
        down = p.get("down", 8)
        for f in range(f0, f1 + 1):
            k = smoother(clamp((f - f0) / down))
            pel = Vector((0, 0.10 * k, -0.035 - depth * k))
            s = self._pack(st, mode="crouch", pel=pel, prot=(0.25 * k, 0, 0), lean=0.45 * k, twist=0.0, swing=0.0)
            fw = fwd_of(st["yaw"])
            s["knee"] = {"R": fw + Vector((0, 0, 0.15)) - right_of(st["yaw"]) * 0.25,
                         "L": fw + Vector((0, 0, 0.15)) + right_of(st["yaw"]) * 0.25}
            out[f] = s
        return out

    def _rise(self, st, a):
        """Stand up from crouch/kneel/sit (sit: hands push off: give the body action push_up)."""
        out = {}
        f0, f1 = a["f0"], a["f1"]
        pel0, pr0, lean0 = st["pel"].copy(), st["prot"], st.get("lean", 0.0)
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        root0 = st["root"].copy()
        fw = fwd_of(st["yaw"])
        sat = st.get("mode") in ("sit", "fours")
        R = right_of(st["yaw"])
        # from sitting: feet pull in under the body first, root moves to where the pelvis is
        newroot = root0 + Matrix.Rotation(st["yaw"], 3, "Z") @ Vector((0, pel0.y, 0)) if sat else root0
        newroot.z = self.gz(newroot) - 0.04
        tgt = {"R": newroot + R * 0.12 - fw * 0.05, "L": newroot - R * 0.12 + fw * 0.08}
        for f in range(f0, f1 + 1):
            u = clamp((f - f0) / max(1, f1 - f0))
            s = self._pack(st, mode="rise" if u < 1 else "stand")
            if sat:
                kf = smoother(clamp(u / 0.6))      # feet keep pulling in while the hips already lift
                feet = {k: feet0[k].lerp(Vector((tgt[k].x, tgt[k].y, self.gz(tgt[k]) - 0.04)), kf) for k in feet0}
                up_ = 0.08 * math.sin(math.pi * clamp(u / 0.6))
                for k in feet:
                    feet[k].z += up_
                s["lift"] = {k: 0.5 for k in feet} if up_ > 0.004 else {}
                td0 = 1.0 if st.get("mode") == "fours" else 0.0
                s["toe_down"] = td0 * (1 - smoother(clamp(u / 0.4))) if td0 else None
                ku = ease_out(clamp((u - 0.2) / 0.8))
                root = root0.lerp(newroot, smoother(clamp((u - 0.25) / 0.5)))
                # pelvis offset is relative to root, keep the world pelvis continuous
                pw0 = root0 + Matrix.Rotation(st["yaw"], 3, "Z") @ pel0
                pel_w = pw0.lerp(root + Vector((0, 0, -0.035)), ku)
                pel = Matrix.Rotation(-st["yaw"], 3, "Z") @ (pel_w - root)
                pel.x = 0
                s.update(root=root, feet=feet, pel=pel, prot=(lerp(pr0[0], 0.25, math.sin(math.pi * u)) * (1 - u) + 0.02 * u, 0, 0),
                         lean=lerp(lean0, 0.5, math.sin(math.pi * u)) * (1 - u * 0.9))
                s["knee"] = {"R": fw + Vector((0, 0, 0.6 * (1 - u))) - R * 0.2, "L": fw + Vector((0, 0, 0.6 * (1 - u))) + R * 0.2}
            else:
                k = smoother(u)
                pel = pel0.lerp(Vector((0, 0, -0.035)), k)
                s.update(pel=pel, prot=tuple(lerp(x, 0.02, k) for x in pr0), lean=lerp(lean0, 0.03, k))
                s["knee"] = dict(st.get("knee", {})) if u < 0.9 else {}
            out[f] = s
        return out

    def _fall_back(self, st, a):
        """Lose balance and land on the backside in the snow. Impact at ~55% (event 'impact'); one leg kicks up."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        fi = f0 + round((f1 - f0) * p.get("impact", 0.55))
        th = st["yaw"]
        fw, R = fwd_of(th), right_of(th)
        root = st["root"].copy()
        back = p.get("back", 0.32)
        seat_z = 0.14
        g = self.gz(root - fw * back)
        pel_end = Vector((0, back, (g + seat_z - 0.04) - (root.z + HIP_Z)))
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        ftgt = {"R": root + fw * 0.30 + R * 0.17, "L": root + fw * 0.24 - R * 0.15}
        out = {}
        pel0 = st["pel"].copy()
        self.events.append(dict(f=f0, type="whoosh", who=self.name, pos=tuple(root)))
        self.events.append(dict(f=fi, type="impact", who=self.name, pos=tuple(root - fw * back), strength=p.get("strength", 1.0)))
        for f in range(f0, f1 + 1):
            if f <= fi:
                u = (f - f0) / max(1, fi - f0)
                k = ease_in(u) * 0.85 + 0.15 * u              # gravity: slow start, fast landing
                pel = pel0.lerp(pel_end, k)
                prx = lerp(0.02, -0.45, smooth(u))
                lean = lerp(0.03, -0.35, smooth(u))
                kick = math.sin(math.pi * clamp(u * 1.1)) * 0.0
            else:
                u = (f - fi) / max(1, f1 - fi)
                bounce = 0.035 * math.exp(-u * 4) * abs(math.sin(u * 9))
                pel = pel_end + Vector((0, 0, bounce))
                prx = lerp(-0.45, -0.12, ease_out(u))
                lean = lerp(-0.35, 0.18, ease_out(u))          # slumps forward, dazed
            uk = clamp((f - f0) / max(1, f1 - f0))
            feet = {}
            air = {}
            for s in ("R", "L"):
                ku = smoother(clamp((f - f0) / max(1, (fi - f0) * 1.1)))
                q = feet0[s].lerp(ftgt[s], ku)
                q.z = self.gz(q) - 0.04
                if s == "R":            # the comedy kick: right boot flies up and drops back down
                    kick = 0.42 * math.sin(math.pi * clamp((f - f0) / max(1, (fi - f0) * 1.5)))
                    q.z += kick
                    if kick > 0.004:
                        air["R"] = 0.5
                feet[s] = q
            st2 = self._pack(st, mode="sit", feet=feet, pel=pel, prot=(prx, 0.0, 0.0), lean=lean, twist=0.0, swing=0.0, lift=air)
            st2["knee"] = {"R": fw + Vector((0, 0, 1.1)) - R * 0.25, "L": fw + Vector((0, 0, 1.1)) + R * 0.25}
            st2["fyaw"] = {"R": th - 0.3, "L": th + 0.3}
            out[f] = st2
        return out

    def _sit(self, st, a):
        """Sit down on the ground (controlled)."""
        a2 = dict(a)
        a2["p"] = dict(a["p"], impact=0.8, strength=0.3, back=0.25)
        if not a["p"].get("instant"):
            return self._fall_back(st, a2)
        # (2026-12-04) p.instant: already sitting for the whole span (a story that opens on him seated / asleep)
        n_ev = len(self.events)
        a3 = dict(a2, f1=a2["f0"] + 40)
        out = self._fall_back(st, a3)
        del self.events[n_ev:]
        last = self._pack(out[max(out)])
        for k_, q_ in last["feet"].items():           # seated: both heels rest on the snow (no kicked-up leg)
            q_.z = self.gz(q_) - 0.03
        last["lift"] = {}
        return {f: self._pack(last) for f in range(a["f0"], a["f1"] + 1)}

    def _jump(self, st, a):
        """Jump on the spot (joy / startle). p: height (m)."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        hgt = p.get("height", 0.25)
        n = p.get("times", 1)
        out = {}
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        for f in range(f0, f1 + 1):
            u = clamp((f - f0) / max(1, f1 - f0)) * n
            i, v = int(min(u, n - 1e-6)), u - int(min(u, n - 1e-6))
            # crouch 0-0.25, air 0.25-0.8, land 0.8-1
            if v < 0.25:
                z, crouch = 0.0, smooth(v / 0.25)
            elif v < 0.8:
                w = (v - 0.25) / 0.55
                z, crouch = hgt * 4 * w * (1 - w), (1 - smooth(w / 0.3)) * 0.4
            else:
                z, crouch = 0.0, math.sin(math.pi * (v - 0.8) / 0.2)
            if v >= 0.8 and int(round((f - f0) * 1.0)) == int(round((i + 0.8) / n * (f1 - f0))):
                self.events.append(dict(f=f, type="step", who=self.name, pos=tuple(st["root"]), style="land"))
            feet = {k: q + Vector((0, 0, z)) for k, q in feet0.items()}
            pel = Vector((0, 0.03 * crouch, -0.035 - 0.16 * crouch + z))
            s = self._pack(st, mode="jump" if z > 0.002 else "stand", feet=feet, pel=pel, prot=(0.1 * crouch, 0, 0), lean=0.2 * crouch - 0.05 * (z > 0))
            if z > 0.002:
                s["lift"] = {"R": 0.5, "L": 0.5}
            out[f] = s
        return out

    def _stumble(self, st, a):
        """Trip, lurch forward off balance, two quick catch steps, recover upright.
        Anticipation: the lead foot snags (stays planted long). Action: torso pitches, fast catch steps.
        Reaction: straightens up (pair with flail + face surprised -> relief)."""
        p = dict(a["p"])
        a2 = dict(a)
        a2["act"] = "walk"
        a2["p"] = dict(by=p.get("by", 0.75), stride=0.34, lift=0.13, sink=0.04, swing=0.9, stumble=False)
        if "to" in p:
            a2["p"]["to"] = p["to"]
            a2["p"].pop("by")
        out = self._walk(st, a2)
        f0, f1 = a["f0"], a["f1"]
        for f, s2 in out.items():
            u = (f - f0) / max(1, f1 - f0)
            pitch = 0.55 * math.sin(math.pi * clamp(u / 0.75)) if u < 0.75 else 0.0
            s2["lean"] = s2.get("lean", 0.05) + pitch
            s2["pel"] = s2["pel"] + Vector((0, -0.05 * pitch, -0.06 * pitch))
            s2["pel"].z = min(s2["pel"].z, self._reach_limit(s2["root"], s2["yaw"], s2["pel"], s2["feet"]) - 0.004)
            s2["mode"] = "stumble"
        self.events.append(dict(f=f0, type="whoosh", who=self.name, pos=tuple(st["root"])))
        return out

    def _fall_forward(self, st, a):
        """Trip and fall forward onto hands and knees (pair with body catch_fall for the hands).
        Anticipation: pitches forward past balance. Action: drops, knees hit. Reaction: impact, holds on all fours."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        fi = f0 + round((f1 - f0) * p.get("impact", 0.55))
        th = st["yaw"]
        fw, R = fwd_of(th), right_of(th)
        root0 = st["root"].copy()
        fwd_m = p.get("forward", 0.35)
        root1 = root0 + fw * fwd_m
        root1.z = self.gz(root1)
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        ftgt = {"R": root1 - fw * 0.42 + R * 0.13, "L": root1 - fw * 0.40 - R * 0.13}
        pel_end = Vector((0, -0.02, 0.43 - HIP_Z))           # hips ~0.43 m above the snow, over the knees
        pel0 = st["pel"].copy()
        out = {}
        self.events.append(dict(f=f0, type="whoosh", who=self.name, pos=tuple(root0)))
        self.events.append(dict(f=fi, type="impact", who=self.name, pos=tuple(root1 + fw * 0.3), strength=p.get("strength", 0.8)))
        for f in range(f0, f1 + 1):
            u = clamp((f - f0) / max(1, fi - f0))
            k = ease_in(u) * 0.8 + 0.2 * u
            root = root0.lerp(root1, smoother(u))
            root.z = self.gz(root)
            if f > fi:
                v = (f - fi) / max(1, f1 - fi)
                bounce = 0.03 * math.exp(-v * 4) * abs(math.sin(v * 9))
            else:
                bounce = 0.0
            pel = pel0.lerp(pel_end, k) + Vector((0, 0, bounce))
            feet = {}
            air = {}
            for s in ("R", "L"):
                q = feet0[s].lerp(ftgt[s], smoother(clamp(u * 1.2)))
                lift_ = 0.10 * math.sin(math.pi * clamp(u * 1.2))
                q.z = self.gz(q) - 0.02 + lift_
                if lift_ > 0.004:
                    air[s] = 0.5
                feet[s] = q
            s2 = self._pack(st, root=root, mode="fours", feet=feet, pel=pel, prot=(lerp(0.02, 0.55, smooth(u)), 0, 0),
                            lean=lerp(0.05, 0.95, smooth(u)) - 0.08 * bounce / 0.03, twist=0.0, swing=0.0, lift=air)
            s2["knee"] = {"R": fw * 0.6 + Vector((0, 0, -1)) - R * 0.1, "L": fw * 0.6 + Vector((0, 0, -1)) + R * 0.1}
            s2["fyaw"] = {"R": th - 0.1, "L": th + 0.1}
            s2["toe_down"] = smooth(u)
            out[f] = s2
        return out

    def _kneel(self, st, a):
        """Drop onto the right knee, left foot planted forward (to work at ground level: plant, dig, pick up).
        Anticipation: steps the left foot forward. Action: lowers onto the knee. Reaction: settles, leans in."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        down = min(p.get("down", 12), f1 - f0)
        th = st["yaw"]
        fw, R = fwd_of(th), right_of(th)
        root = st["root"].copy()
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        tl = root + fw * 0.36 - R * 0.13
        tr = root - fw * 0.30 + R * 0.12
        out = {}
        pel0 = st["pel"].copy()
        g = self.gz(root)
        pel_end = Vector((0, 0.02, (g + 0.44) - (root.z + HIP_Z)))
        for f in range(f0, f1 + 1):
            u = clamp((f - f0) / max(1, down))
            kl = smoother(clamp(u / 0.45))
            kr = smoother(clamp((u - 0.25) / 0.6))
            ql = feet0["L"].lerp(tl, kl)
            upl = 0.09 * math.sin(math.pi * kl)
            ql.z = self.gz(ql) - 0.03 + upl
            qr = feet0["R"].lerp(tr, kr)
            qr.z = self.gz(qr) - 0.01
            pel = pel0.lerp(pel_end, smoother(clamp((u - 0.15) / 0.85)))
            s2 = self._pack(st, mode="kneel", feet={"R": qr, "L": ql}, pel=pel, prot=(0.08 * u, 0, 0), lean=0.12 * u, twist=0.0, swing=0.0)
            s2["knee"] = {"R": fw * 0.4 + Vector((0, 0, -1)) - R * 0.1, "L": fw + Vector((0, 0, 0.4)) + R * 0.1}
            s2["fyaw"] = {"R": th - 0.05, "L": th + 0.1}
            s2["toe_down"] = {"R": kr}
            if upl > 0.004:
                s2["lift"] = {"L": 0.5}                 # the stepping foot is in the air (not floating)
            if f == f0 + down:
                self.events.append(dict(f=f, type="step", who=self.name, pos=tuple(qr), style="land"))
            out[f] = s2
        return out

    # ---- additions 2026-12-04 (gravity_max): chair sitting, floating (zero-g), dropping back down onto a seat
    def _sit_chair(self, st, a):
        """Sitting on a chair/stool: pelvis at p.seat (m, default 0.47), thighs level, feet on the floor in front.
        p.instant (default true): seated for the whole span. Ends in mode 'sit'."""
        p = a["p"]
        th = st["yaw"]
        fw, R = fwd_of(th), right_of(th)
        root = st["root"].copy()
        g = self.gz(root)
        seat = p.get("seat", 0.47)
        pel = Vector((0, 0.04, (g + seat + 0.07) - (root.z + HIP_Z)))
        feet = {"R": root + fw * 0.40 + R * 0.12, "L": root + fw * 0.38 - R * 0.12}
        for k in feet:
            feet[k].z = self.gz(feet[k]) - 0.03
        s2 = self._pack(st, mode="sit", feet=feet, pel=pel, prot=(-0.05, 0.0, 0.0), lean=0.12, twist=0.0, swing=0.0, lift={})
        s2["knee"] = {"R": fw + Vector((0, 0, 0.35)) - R * 0.12, "L": fw + Vector((0, 0, 0.35)) + R * 0.12}
        s2["fyaw"] = {"R": th - 0.1, "L": th + 0.1}
        return {f: self._pack(s2) for f in range(a["f0"], a["f1"] + 1)}

    def _float(self, st, a):
        """Weightless: the pelvis follows p.path [[t, x, y, z], ...] (world, seconds; the current pelvis is added as the
        first key), the body turns by p.spin [[t, pitch, roll, yaw_offset]] (radians), legs dangle and kick (p.kick 0..1,
        swimming), p.tuck 0..1 pulls the knees up. Mode 'float' (the validator skips ground checks)."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        fr_ = lambda t: 1 + int(round(t * 30))
        th0 = st["yaw"]
        pel_w0 = st["root"] + Matrix.Rotation(th0, 3, "Z") @ (REST["pelvis"] + st["pel"])
        keys = [(f0, pel_w0)] + [(fr_(k[0]), Vector(k[1:4])) for k in p.get("path", []) if fr_(k[0]) > f0]
        spin = [(f0, (st["prot"][0], st["prot"][1], 0.0))] + [(fr_(k[0]), tuple(k[1:4])) for k in p.get("spin", []) if fr_(k[0]) > f0]

        def interp(ks, f, vec=True):
            if f <= ks[0][0]:
                return ks[0][1]
            for (fa, va), (fb, vb) in zip(ks, ks[1:]):
                if fa <= f <= fb:
                    k = smoother((f - fa) / max(1, fb - fa))
                    return va.lerp(vb, k) if vec else tuple(x + (y - x) * k for x, y in zip(va, vb))
            return ks[-1][1]
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        out = {}
        for f in range(f0, f1 + 1):
            P_ = interp(keys, f)
            pitch, roll, dyaw = interp(spin, f, vec=False)
            th = th0 + dyaw
            Ry = Matrix.Rotation(th, 3, "Z")
            Rp = Ry @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")
            root = P_ - Ry @ REST["pelvis"]
            t = (f - f0) / 30
            kick = p.get("kick", 0.3)
            tuck = p.get("tuck", 0.15)
            feet, knee = {}, {}
            for s_, x in (("R", -1), ("L", 1)):
                ph = t * 2 * math.pi * 1.6 + (0 if x < 0 else math.pi)
                loc = Vector((0.11 * x, -0.10 * kick * math.sin(ph) - 0.05 * tuck, -0.80 * (1 - 0.45 * tuck)))
                q = P_ + Rp @ loc
                bl = smoother(clamp((f - f0) / 10))
                feet[s_] = feet0[s_].lerp(q, bl)
                knee[s_] = Rp @ Vector((0.15 * x, -1.0, 0.3 * tuck))
            s2 = self._pack(st, mode="float", root=root, yaw=th, feet=feet, pel=Vector((0, 0, 0)), prot=(pitch, roll, 0.0),
                            lean=0.0, twist=0.0, swing=0.0, lift={"R": 0.5, "L": 0.5})
            s2["knee"] = knee
            s2["fyaw"] = {"R": th - 0.1, "L": th + 0.1}
            s2["toe_down"] = None
            out[f] = s2
        return out

    def _land(self, st, a):
        """Gravity comes back: falls from wherever it floats onto a seat on the floor below (p.seat = pelvis height above
        the floor when landed, default 0.26 = sitting on a cushion), body rights itself on the way down, lands with an
        'impact' (strength from the fall), a squash and a settle. Ends in mode 'sit' (rise works afterwards)."""
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        th = st["yaw"]
        fw, R = fwd_of(th), right_of(th)
        Ry = Matrix.Rotation(th, 3, "Z")
        pel_w0 = st["root"] + Ry @ (REST["pelvis"] + st["pel"])
        land_xy = Vector((*p["at"][:2], 0)) if "at" in p else Vector((pel_w0.x, pel_w0.y, 0))
        g0 = self.gz(land_xy)
        zt = g0 + p.get("seat", 0.26)
        h = max(0.05, pel_w0.z - zt)
        tf = math.sqrt(2 * h / 9.81)
        fi = min(f1 - 2, f0 + max(3, int(round(tf * 30))))
        root_end = Vector((land_xy.x, land_xy.y, g0))
        pel_end = Vector((0, 0, zt - (root_end.z + HIP_Z)))
        ftgt = {"R": root_end + fw * 0.42 + R * 0.17, "L": root_end + fw * 0.36 - R * 0.15}
        feet0 = {k: v.copy() for k, v in st["feet"].items()}
        pr0 = st["prot"]
        self.events.append(dict(f=fi, type="impact", who=self.name, pos=tuple(Vector((land_xy.x, land_xy.y, g0))),
                                strength=min(1.4, 0.4 + h / 1.5)))
        out = {}
        for f in range(f0, f1 + 1):
            if f <= fi:
                u = (f - f0) / max(1, fi - f0)
                z = pel_w0.z - (pel_w0.z - zt) * u * u                 # accelerating fall
                xy = Vector((pel_w0.x, pel_w0.y, 0)).lerp(land_xy, smoother(u))
                pw = Vector((xy.x, xy.y, z))
                prot = (lerp(pr0[0], -0.25, smoother(u)), lerp(pr0[1], 0.0, smoother(u)), 0.0)
                root = pw - Ry @ REST["pelvis"]
                pel = Vector((0, 0, 0))
                ku = smoother(clamp(u * 1.2))
                feet = {}
                for s_ in ("R", "L"):
                    q = feet0[s_].lerp(ftgt[s_] + Vector((0, 0, 0.25 * (1 - u))), ku)
                    q.z = max(q.z, self.gz(q) - 0.03)
                    feet[s_] = q
                mode, lift = "float", {"R": 0.5, "L": 0.5}
            else:
                u = (f - fi) / max(1, f1 - fi)
                squash = 0.05 * math.exp(-u * 6) * math.cos(u * 14)
                root = root_end
                pel = pel_end + Vector((0, 0, -abs(squash)))
                prot = (lerp(-0.25, -0.08, ease_out(u)), 0.0, 0.0)
                feet = {}
                for s_ in ("R", "L"):
                    q = ftgt[s_].copy(); q.z = self.gz(q) - 0.03
                    feet[s_] = q
                mode, lift = "sit", {}
            s2 = self._pack(st, mode=mode, root=root, feet=feet, pel=pel, prot=prot, lean=0.1, twist=0.0, swing=0.0, lift=lift)
            s2["knee"] = {"R": fw + Vector((0, 0, 0.9)) - R * 0.25, "L": fw + Vector((0, 0, 0.9)) + R * 0.25}
            s2["fyaw"] = {"R": th - 0.3, "L": th + 0.3}
            s2["toe_down"] = None
            out[f] = s2
        return out

    def _ride(self, st, a):
        """(2026-12-04, tiny_max) Sitting on a moving platform (the robot vacuum's lid): the seat follows p.path, the
        SAME [[t, x, y, z, yaw_deg]] keys the renderer drives the prop with (director/movers.py). p.top = platform top
        above its origin (m), p.at = [x, y] seat point on the platform (local, m), p.face = facing relative to the
        platform (deg), p.seat = pelvis height above the top. He sways against the turns. Mode 'float' (no ground)."""
        from director.movers import mover_at, local_to_world
        p = a["p"]
        f0, f1 = a["f0"], a["f1"]
        keys = p["path"]
        top, at = p.get("top", 0.0), p.get("at", [0.0, 0.0])
        seat = p.get("seat", 0.2)
        out = {}
        prev_yaw = None
        roll_s = 0.0
        for f in range(f0, f1 + 1):
            t = (f - 1) / 30
            x, y, z = local_to_world(keys, t, (at[0], at[1], top))
            yaw_m = mover_at(keys, t)[3]
            th = math.radians(yaw_m + p.get("face", 0.0))
            yr = 0.0 if prev_yaw is None else (yaw_m - prev_yaw + 180) % 360 - 180
            prev_yaw = yaw_m
            roll_s = roll_s * 0.85 + clamp(-yr * 0.25, -0.35, 0.35) * 0.15       # leans against the turn
            fw, R = fwd_of(th), right_of(th)
            root = Vector((x, y, z))
            pel = Vector((0, 0, (z + seat) - (root.z + HIP_Z)))
            feet = {"R": root + fw * 0.42 + R * 0.17, "L": root + fw * 0.36 - R * 0.15}
            for k in feet:
                feet[k].z = z + 0.02
            s2 = self._pack(st, mode="float", root=root, yaw=th, feet=feet, pel=pel, prot=(-0.08, roll_s, 0.0),
                            lean=0.1, twist=0.0, swing=0.0, lift={"R": 0.5, "L": 0.5})     # off the floor (on the lid)
            s2["knee"] = {"R": fw + Vector((0, 0, 0.9)) - R * 0.25, "L": fw + Vector((0, 0, 0.9)) + R * 0.25}
            s2["fyaw"] = {"R": th - 0.3, "L": th + 0.3}
            s2["toe_down"] = None
            out[f] = s2
        return out

    def _stand_still(self, st, a):
        return {f: self._stand(st, f) for f in range(a["f0"], a["f1"] + 1)}

    _stand_act = _stand_still


LEG_ACTS = {"walk", "trudge", "run", "sneak", "back", "turn", "crouch", "rise", "fall_back", "sit", "jump",
            "stumble", "fall_forward", "kneel"}
LEG_ACTS |= {"sit_chair", "float", "land", "ride"}   # (2026-12-04)


# ====================================================================================== body actions
def beam_dir(phi, tilt):
    """Chest-space direction: phi turns toward her right (+), tilt up (+)."""
    return Vector((-math.sin(phi), -math.cos(phi), tilt)).normalized()


# default arms: R holds the torch out in front (beam ahead, slightly down); L free
def default_arms(ctx):
    sw = ctx["swing"]
    holding = ctx["holding"]
    if holding:
        R = {"wrist": V((-0.30, -0.30 - 0.05 * sw, 0.90)), "fwd": beam_dir(0.15, -0.22), "pole": V((-0.7, 0.4, -0.5))}
    else:
        R = {"wrist": V((-0.27, -0.03 - 0.12 * sw, 0.72 + 0.02 * abs(sw))), "fwd": V((0, -1, 0)), "pole": V((-0.5, 0.7, -0.2))}
    L = {"wrist": V((0.27, -0.03 + 0.12 * sw, 0.72 + 0.02 * abs(sw))), "fwd": V((0, -1, 0)), "pole": V((0.5, 0.7, -0.2))}
    return {"hand.R": R, "hand.L": L}


def _u(f, a):
    return clamp((f - a["f0"]) / max(1, a["f1"] - a["f0"]))


def act_aim(f, a, ctx):
    """Point the held torch: p: phi (deg, + = her right), tilt, sweep (deg amplitude), rate (Hz)."""
    p = a["p"]
    t = (f - a["f0"]) / FPS
    phi = math.radians(p.get("phi", 0) + p.get("sweep", 0) * math.sin(2 * math.pi * p.get("rate", 0.6) * t))
    tilt = p.get("tilt", -0.15)
    reach = p.get("reach", 0.42)
    w = V((-0.24 - 0.12 * math.sin(phi), -reach * math.cos(phi) * 0.9, 1.00 + 0.25 * tilt))
    return {"hand.R": {"wrist": w, "fwd": beam_dir(phi, tilt), "pole": V((-0.7, 0.4, -0.5))},
            "spine": (0.0, 0.0, -0.25 * phi), "_hold": True}


def act_hug(f, a, ctx):
    """Free (left) arm hugs the body against the cold, shoulders up."""
    return {"hand.L": {"wrist": V((0.06, -0.24, 0.98 + 0.006 * math.sin(f * 2.3))), "fwd": V((-1, -0.2, 0.2)), "pole": V((0.7, 0.3, -0.5))},
            "shrug.L": 0.12, "shrug.R": 0.08}


def act_brace(f, a, ctx):
    """Forearm up in front of the face against the wind/glare (left arm)."""
    return {"hand.L": {"wrist": V((-0.02, -0.38, 1.40)), "fwd": V((0, 1, 0)), "fingers": V((-1, 0, 0.3)), "pole": V((0.9, 0.1, -0.2))},
            "head": (0.12, 0, 0.18), "spine": (0.1, 0, 0.1), "shrug.L": 0.12}


def act_shake(f, a, ctx):
    """Shake the held torch hard (it rattles). Right arm, ~3.5 shakes/s with dying amplitude at the end."""
    u = _u(f, a)
    t = f - a["f0"]
    ph = 2 * math.pi * t / a["p"].get("period", 3.6)
    amp = smooth(u / 0.15) * (1 - smooth((u - 0.8) / 0.2))
    w = V((-0.22, -0.38, 1.27)) + V((0.05 * math.sin(ph), 0.0, 0.08 * math.cos(ph))) * amp
    fw = (beam_dir(0.35, 0.1) + V((0.35 * math.sin(ph + 1.0), 0, 0.3 * math.cos(ph + 1.0))) * amp).normalized()
    return {"hand.R": {"wrist": w, "fwd": fw, "pole": V((-0.7, 0.4, -0.5))},
            "spine": (0.03, 0.0, -0.05 + 0.03 * math.sin(ph) * amp), "neck": (0.02, 0, -0.1), "head": (0.0, 0.0, -0.08),
            "shrug.R": 0.1 * amp, "_ev": [("rattle", a["f0"] + 2)]}


def act_peer(f, a, ctx):
    """Bring the torch up and peer straight into the lens (lens toward her face)."""
    w = V((-0.18, -0.31, 1.36)) + V((0, 0, 0.004 * math.sin(f * 1.7)))
    return {"hand.R": {"wrist": w, "fwd": V((0.12, 1.0, 0.10)).normalized(), "pole": V((-0.7, 0.4, -0.5))},
            "spine": (0.05, 0.0, -0.02), "neck": (0.03, 0.06, -0.04), "head": (0.02, 0.09, -0.03)}


def act_smack(f, a, ctx):
    """Left palm smacks the top of the held torch. Wind-up, hit at p.hit (0..1, default 0.6), recoil.
    Event 'smack' at the contact frame (+ 'flare' if p.fixes)."""
    u = _u(f, a)
    hit = a["p"].get("hit", 0.65)
    fh = a["f0"] + round((a["f1"] - a["f0"]) * hit)
    # right arm keeps the torch near the face (as in peer), dips on impact
    w = V((-0.19, -0.31, 1.33))
    if f >= fh:
        w += V((0, 0, -0.06 * math.exp(-(f - fh) / 1.3) * math.cos((f - fh) * 1.6)))
    out = {"hand.R": {"wrist": w, "fwd": V((0.12, 1.0, 0.10)).normalized(), "pole": V((-0.7, 0.4, -0.5))},
           "spine": (0.05, 0.0, 0.0), "neck": (0.03, 0.06, -0.05), "head": (0.02, 0.08, -0.05)}
    if f < fh - 3:     # anticipation: wind-up high and wide (shoulder lifts, body coils)
        k = smoother((f - a["f0"]) / max(1, fh - 3 - a["f0"]))
        out["hand.L"] = {"wrist": V((0.06, -0.24, 0.98)).lerp(V((0.33, -0.16, 1.56)), k), "fwd": V((-1, 0, 0)),
                         "fingers": V((0, -1, 0.3)), "pole": V((0.8, 0.2, -0.3))}
        out["shrug.L"] = 0.2 * k
    elif f <= fh + 1:  # strike: swings from the wind-up onto the torch top (world target), contact at fh
        k = ease_in(clamp((f - (fh - 3)) / 3))
        out["hand.L"] = {"world_fn": "torch_top", "pole": V((0.8, 0.2, -0.3)), "k": k,
                         "from": {"wrist": V((0.33, -0.16, 1.56)), "fwd": V((-1, 0, 0)), "fingers": V((0, -1, 0.3)), "pole": V((0.8, 0.2, -0.3))}}
    elif f <= fh + 5:  # reaction: the palm bounces up off the torch (still relative to it)
        k = ease_out((f - fh - 1) / 4)
        out["hand.L"] = {"world_fn": "torch_top", "pole": V((0.8, 0.2, -0.3)), "k": 0.99, "off": (0.03 * k, 0.0, 0.10 * k)}
    else:              # then settles back toward the body
        k = smoother((f - fh - 5) / 6)
        out["hand.L"] = {"wrist": V((-0.08, -0.30, 1.52)).lerp(V((0.12, -0.30, 1.0)), k), "fwd": V((-1, 0, 0)),
                         "fingers": V((0, -1, 0.1)), "pole": V((0.8, 0.2, -0.3))}
    ev = [("smack", fh)]
    if a["p"].get("fixes"):
        ev.append(("flare", fh))
    out["_ev"] = ev
    return out


def act_recoil(f, a, ctx):
    """Jerk the head and torso back from something (a flash, a scare); free hand flies up to shield the eyes."""
    u = _u(f, a)
    k = ease_out(clamp(u / 0.25))
    j = math.exp(-(f - a["f0"]) / 3.0) * math.sin((f - a["f0"]) * 1.2) * 0.05
    torch_away = a["p"].get("torch_away", True)
    out = {"spine": (-0.12 * k, 0.04 * k, 0.08 * k), "neck": (-0.25 * k + j, -0.1 * k, 0.15 * k), "head": (-0.18 * k, -0.12 * k, 0.12 * k),
           "hand.L": {"wrist": V((0.02, -0.40, 1.28)).lerp(V((0.08, -0.33, 1.44)), k), "fwd": V((0, 1, 0)), "fingers": V((-1, 0, -0.15)),
                      "pole": V((0.8, 0.2, -0.3))}, "shrug.L": 0.15 * k, "shrug.R": 0.1 * k}
    if torch_away:
        out["hand.R"] = {"wrist": V((-0.46, -0.21, 1.10)), "fwd": V((-1.0, -0.15, 0.25)).normalized(), "pole": V((-0.7, 0.4, -0.5))}
    return out


def act_flail(f, a, ctx):
    """Arms windmill for balance (stagger, slip, fall)."""
    t = (f - a["f0"]) / FPS
    s1, s2 = math.sin(2 * math.pi * 1.8 * t), math.sin(2 * math.pi * 1.8 * t + 2.2)
    held = ctx["holding"]
    out = {"hand.L": {"wrist": V((0.42 + 0.06 * s1, -0.10 + 0.14 * s2, 1.16 + 0.16 * s1)), "fwd": V((0, -1, 0.5)).normalized(),
                      "fingers": V((0.6, 0, 1)).normalized(), "pole": V((0.6, 0.6, -0.3))},
           "hand.R": {"wrist": V((-0.42 - 0.06 * s2, -0.12 + 0.14 * s1, 1.18 + 0.16 * s2)),
                      "fwd": beam_dir(0.8 + 0.5 * s2, 0.3 + 0.5 * s1) if held else V((0, -1, 0.5)).normalized(), "pole": V((-0.6, 0.6, -0.3))},
           "shrug.L": 0.2, "shrug.R": 0.2, "head": (-0.1 * s1, 0.08 * s2, 0.05 * s1)}
    if not held:
        out["hand.R"]["fingers"] = V((-0.6, 0, 1)).normalized()
    return out


def act_wave(f, a, ctx):
    """Wave overhead to be seen. p.arms: 'R' | 'L' | 'both' (default both). The torch beam waves across the sky."""
    p = a["p"]
    arms = p.get("arms", "both")
    t = f - a["f0"]
    per = p.get("period", 15)
    up = smooth(t / 6)
    w = math.sin(2 * math.pi * t / per) * smooth(t / 4)
    wl = math.sin(2 * math.pi * (t - 2.5) / per) * smooth(t / 4)
    out = {"spine": (-0.05 * up, -0.06 * w, 0.05 * w), "shrug.R": 0.18 * up, "shrug.L": 0.18 * up, "head": (-0.08 * up, 0.07 * wl, 0)}
    if arms in ("R", "both"):
        rw = V((-0.31, -0.22, 0.86)).lerp(V((-0.34, -0.14, 1.53)), up) + V((0.12 * w, 0, -0.03 * abs(w))) * up
        out["hand.R"] = {"wrist": rw, "fwd": V((0.55 * wl, -0.45, 1.0)).normalized(), "pole": V((-0.8, 0.3, -0.4))}
    if arms in ("L", "both"):
        lw = V((0.29, -0.09, 0.78)).lerp(V((0.34, -0.14, 1.53)), up) + V((0.12 * w, 0, -0.03 * abs(w))) * up
        out["hand.L"] = {"wrist": lw, "fwd": V((-1, 0, 0)), "fingers": V((0.35 * wl, -0.1, 1.0)).normalized(), "pole": V((0.8, 0.3, -0.4))}
    return out


def act_point(f, a, ctx):
    """Point at a world target with the free (left) arm. p.at: [x,y,z] or a named target."""
    d = ctx["chest_dir"](a["p"]["at"])
    k = back_out(_u(f, a) / 0.3) if _u(f, a) < 0.3 else 1.0
    w = V((0.18, 0, 1.12)) + d * 0.46 * min(1.0, k)      # full but reachable extension
    return {"hand.L": {"wrist": w, "fwd": V((-1, 0, 0)), "fingers": d, "pole": V((0.8, 0.2, -0.6))}, "shrug.L": 0.1}


def act_reach(f, a, ctx):
    """Reach a hand to a world point (pick up, touch, press). p.hand R|L, p.at target, p.event (name at contact)."""
    p = a["p"]
    hand = "hand." + p.get("hand", "L")
    k = smoother(clamp(_u(f, a) / p.get("arrive", 0.6)))
    tgt = ctx["target"](p["at"])
    out = {hand: {"world_target": tgt, "k": k, "pole": V((0.8 if hand == "hand.L" else -0.8, 0.2, -0.5))},
           "_ev": [(p.get("event", "touch"), a["f0"] + round((a["f1"] - a["f0"]) * p.get("arrive", 0.6)))]}
    if p.get("lean"):                       # (2026-12-04) bend toward something low (as plant does)
        out["spine"] = (p["lean"] * k, 0.0, 0.0)
        out["neck"] = (-0.4 * p["lean"] * k, 0.0, 0.0)
    return out


def act_push_up(f, a, ctx):
    """Both palms on the ground beside the hips to push up from sitting."""
    side = ctx["right"]
    base = ctx["pelvis_w"]
    k = smoother(clamp(_u(f, a) / 0.35))
    out = {}
    for h, sgn in (("hand.R", 1), ("hand.L", -1)):
        g = base + side * 0.30 * sgn - ctx["fwd"] * 0.05
        g.z = ctx["ground"](g.x, g.y) + 0.06
        out[h] = {"world_target": g, "k": k, "palm_down": True, "pole": V((-0.6 * sgn, 0.8, 0.2))}
    out["spine"] = (0.35 * k, 0, 0)
    return out


def act_plant(f, a, ctx):
    """Plant the held torch upright in the snow at p.at (crouch first). Event 'plant' -> torch becomes a prop."""
    p = a["p"]
    u = _u(f, a)
    tgt = ctx["target"](p["at"])
    k = smoother(clamp(u / 0.55))
    push = 0.06 * smooth(clamp((u - 0.55) / 0.25))
    g = tgt + V((0, 0, 0.20 - push))
    lean = 0.5 * smoother(clamp(u / 0.45))          # bends over the spot: the snow is out of reach otherwise
    return {"hand.R": {"world_target": g, "k": k, "world_fwd": V((0, 0, 1)), "pole": V((-0.7, 0.4, -0.6))},
            "spine": (lean, 0.0, 0.0), "neck": (-0.25 * lean, 0, 0), "shrug.R": 0.1 * lean,
            "_ev": [("plant", a["f0"] + round((a["f1"] - a["f0"]) * 0.8))]}


def act_flash(f, a, ctx):
    """Thumb-click the torch in a pattern (p.pattern 'sos3' = 3 flashes, repeat p.times). Arm raised toward p.phi."""
    p = a["p"]
    t = f - a["f0"]
    phi = math.radians(p.get("phi", 0))
    bump = 0.01 * math.sin(t * 1.4)
    return {"hand.R": {"wrist": V((-0.30, -0.42, 1.30 + bump)), "fwd": beam_dir(phi, 0.25), "pole": V((-0.7, 0.4, -0.5))},
            "spine": (-0.02, 0, -0.2 * phi)}


def act_shrug(f, a, ctx):
    u = _u(f, a)
    k = math.sin(math.pi * clamp(u / 0.8)) if u < 0.8 else 0.0
    return {"shrug.R": 0.35 * k, "shrug.L": 0.35 * k, "head": (0, 0.12 * k, 0),
            "hand.L": {"wrist": V((0.36, -0.30, 0.95 + 0.08 * k)), "fwd": V((0, -1, 0)), "fingers": V((0.4, -0.3, 0.6)).normalized(), "pole": V((0.6, 0.5, -0.4))}}


def act_dazed(f, a, ctx):
    """Head wobbles in slow circles (after a fall / a hit)."""
    t = (f - a["f0"]) / FPS
    k = 1 - smooth(_u(f, a) / 1.0) * 0.6
    return {"head": (0.06 * math.sin(2 * math.pi * 0.9 * t) * k, 0.08 * math.cos(2 * math.pi * 0.9 * t) * k, 0.05 * math.sin(2 * math.pi * 0.45 * t)),
            "neck": (0.04 * math.cos(2 * math.pi * 0.9 * t) * k, 0, 0)}


def act_hold_up(f, a, ctx):
    """Thrust the held torch high overhead (signal, triumph)."""
    k = back_out(clamp((f - a["f0"]) / 7))
    return {"hand.R": {"wrist": V((-0.27, -0.25, 0.95)).lerp(V((-0.27, -0.16, 1.54)), k), "fwd": V((0, -0.6, 1)).normalized(), "pole": V((-0.8, 0.3, -0.4))},
            "shrug.R": 0.2 * k, "spine": (-0.06 * k, 0.05 * k, 0)}


def act_grab(f, a, ctx):
    """Reach for a prop and take it. p: prop (id), hand R|L, arrive (0..1 contact time).
    Anticipation: hand travels (eyes should already be on it - the macro adds the look). Action: palm-down contact,
    event 'grab' (the prop attaches to the hand). Reaction: lifts it to a carry position."""
    p = a["p"]
    hand = "hand." + p.get("hand", "R")
    sgn = -1 if hand == "hand.R" else 1
    u = _u(f, a)
    arr = p.get("arrive", 0.6)
    fc = a["f0"] + round((a["f1"] - a["f0"]) * arr)
    grip = ctx["target"]("prop:" + p["prop"] + ":grip")
    if f <= fc:
        k = smoother(clamp(u / arr))
        return {hand: {"world_target": grip + Vector((0, 0, 0.075)), "k": k, "palm_down": True, "pole": V((0.8 * sgn, 0.3, -0.4))},
                "_ev": [("grab", fc, {"prop": p["prop"], "hand": hand})]}
    k = smoother(clamp((f - fc) / max(1, a["f1"] - fc)))
    lift = V((0.22 * sgn, -0.30, 0.95))
    return {hand: {"world_target": grip + Vector((0, 0, 0.075)), "k": 1.0 - k, "palm_down": True, "pole": V((0.8 * sgn, 0.3, -0.4)),
                   "then": {"wrist": lift, "fwd": V((0, -1, 0)), "fingers": V((0, -0.3, -1)).normalized(), "pole": V((0.6 * sgn, 0.6, -0.3))}},
            "_ev": [("grab", fc, {"prop": p["prop"], "hand": hand})]}


def act_drop(f, a, ctx):
    """Let go of a held prop (it falls and bounces). Anticipation: -; action: fingers open (hand flicks up); reaction: look."""
    p = a["p"]
    hand = "hand." + p.get("hand", "R")
    sgn = -1 if hand == "hand.R" else 1
    t = f - a["f0"]
    flick = 0.05 * math.sin(math.pi * clamp(t / 6))
    return {hand: {"wrist": V((0.24 * sgn, -0.32, 0.98 + flick)), "fwd": V((0, -1, 0.3)).normalized(), "fingers": V((0.2 * sgn, -0.2, -1)).normalized(),
                   "pole": V((0.6 * sgn, 0.6, -0.3))},
            "_ev": [("release", a["f0"] + 2, {"prop": p["prop"], "hand": hand})]}


def act_throw(f, a, ctx):
    """Throw a held prop at a target. p: prop, at, hand (R), release (0..1, default 0.62), speed (m/s, 7).
    Anticipation: weight back, arm cocks high behind the head, torso twists away. Action: whip forward (fast),
    release on the frame (event 'throw' with the aim). Reaction: follow-through across the body, weight forward."""
    p = a["p"]
    hand = "hand." + p.get("hand", "R")
    sgn = -1 if hand == "hand.R" else 1
    u = _u(f, a)
    rel = p.get("release", 0.62)
    fr_ = a["f0"] + round((a["f1"] - a["f0"]) * rel)
    cock = V((0.30 * sgn, 0.20, 1.45))
    front = V((0.12 * sgn, -0.40, 1.28))
    follow = V((-0.02 * sgn, -0.30, 0.92))
    if u < rel * 0.7:                       # anticipation
        k = smoother(u / (rel * 0.7))
        w = V((0.22 * sgn, -0.30, 0.95)).lerp(cock, k)
        tw = -0.45 * k
        lean = -0.12 * k
    elif u < rel:                            # action: whip
        k = ease_in((u - rel * 0.7) / (rel * 0.3))
        w = cock.lerp(front, k)
        tw = lerp(-0.45, 0.25, k)
        lean = lerp(-0.12, 0.15, k)
    else:                                    # reaction: follow-through
        k = ease_out((u - rel) / (1 - rel))
        w = front.lerp(follow, k)
        tw = lerp(0.25, 0.35, k)
        lean = lerp(0.15, 0.22, k)
    return {hand: {"wrist": w, "fwd": V((0, -1, 0.4)).normalized(), "fingers": V((0, -0.2, 1)).normalized() if u < rel * 0.7 else V((0, -1, -0.2)).normalized(),
                   "pole": V((0.7 * sgn, 0.4, -0.5))},
            "spine": (lean, 0.0, tw * sgn * -1), "shrug.R" if sgn < 0 else "shrug.L": 0.15,
            "_ev": [("throw", fr_, {"prop": p["prop"], "hand": hand, "at": p["at"], "speed": p.get("speed", 7.0)})]}


def act_push_hands(f, a, ctx):
    """Both palms flat on a prop's near side (push), or gripping it (pull: p.pull). Events push_start / push_end."""
    p = a["p"]
    k = smoother(clamp(_u(f, a) / 0.25))
    c = ctx["target"]("prop:" + p["prop"])
    me = ctx["pelvis_w"]
    d = c - me
    d.z = 0
    d = d.normalized() if d.length > 1e-4 else ctx["fwd"]
    side = Vector((-d.y, d.x, 0))
    face = c - d * ctx["prop_half"](p["prop"]) + Vector((0, 0, 0.05))
    out = {}
    for h, sg in (("hand.R", -1), ("hand.L", 1)):
        tgt = face + side * 0.17 * sg - d * 0.06
        out[h] = {"world_target": tgt, "k": k, "world_fwd": d, "pole": V((0.7 * -sg * -1, 0.5, -0.6))}
    out["spine"] = (0.35 * k, 0.0, 0.0)
    out["_ev"] = [("push_start", a["f0"] + round((a["f1"] - a["f0"]) * 0.25), {"prop": p["prop"]}),
                  ("push_end", a["f1"], {"prop": p["prop"]})]
    return out


def act_catch_fall(f, a, ctx):
    """Hands shoot forward to catch a forward fall, palms flat on the snow ahead of the shoulders."""
    k = ease_out(clamp(_u(f, a) / 0.5))
    out = {}
    for h, sg in (("hand.R", 1), ("hand.L", -1)):
        g = ctx["pelvis_w"] + ctx["fwd"] * 0.44 + ctx["right"] * 0.17 * sg
        g.z = ctx["ground"](g.x, g.y) + 0.09
        out[h] = {"world_target": g, "k": k, "palm_down": True, "pole": V((-0.6 * sg, 0.8, 0.0))}
    out["head"] = (-0.25 * k, 0, 0)
    return out


def act_fists_up(f, a, ctx):
    """Celebrate: both fists punch up (anticipation dip, overshoot, little pumps)."""
    t = f - a["f0"]
    dip = math.sin(math.pi * clamp(t / 5)) if t < 5 else 0.0
    k = back_out(clamp((t - 3) / 10))
    pump = 0.04 * math.sin(2 * math.pi * max(0, t - 9) / 9)
    out = {"spine": (-0.08 * k + 0.12 * dip, 0, 0), "shrug.R": 0.2 * k, "shrug.L": 0.2 * k}
    for h, sg in (("hand.R", -1), ("hand.L", 1)):
        p0, c, p1 = V((0.24 * sg, -0.12, 0.9 - 0.06 * dip)), V((0.34 * sg, -0.55, 1.20)), V((0.30 * sg, -0.10, 1.52 + pump))
        kc = clamp(k)                                   # arc forward + up: the elbow never folds past the shoulder
        w = p0 * (1 - kc) ** 2 + c * 2 * kc * (1 - kc) + p1 * kc ** 2 + (p1 - p0) * (k - kc)
        out[h] = {"wrist": w,
                  "fwd": V((-sg, -0.3, 0.2)).normalized(), "fingers": V((0.1 * sg, -0.1, 1)).normalized(), "pole": V((0.8 * sg, 0.3, -0.4))}
    return out


def act_clutch(f, a, ctx):
    """Pain: a hand clutches the hurt place, body hunches round it, shoulders up. p.part: head|belly|arm|knee."""
    part = a["p"].get("part", "belly")
    k = ease_out(clamp(_u(f, a) / 0.25))
    rock = 0.03 * math.sin((f - a["f0"]) / 3.0)
    tgt = {"head": V((0.12, -0.18, 1.48)), "belly": V((0.03, -0.24, 0.90)), "arm": V((-0.22, -0.12, 0.98)), "knee": V((0.05, -0.38, 0.62))}[part]
    out = {"hand.L": {"wrist": tgt, "fwd": V((-1, -0.3, 0)).normalized(), "fingers": V((-0.3, -0.2, -1)).normalized(), "pole": V((0.8, 0.3, -0.4))},
           "spine": ((0.35 if part in ("belly", "knee") else 0.15) * k + rock, 0, 0), "head": (0.1 * k, 0.05 * k, 0), "shrug.L": 0.15 * k, "shrug.R": 0.15 * k}
    if part == "head":
        out["hand.R"] = {"wrist": V((-0.12, -0.16, 1.50)), "fwd": V((1, -0.3, 0)).normalized(), "fingers": V((0.3, -0.2, 1)).normalized(), "pole": V((-0.8, 0.3, -0.4))}
    return out


def act_cower(f, a, ctx):
    """Fear: hunch low, forearms over the head, peeking. Shivers."""
    k = ease_out(clamp(_u(f, a) / 0.3))
    sh = 0.006 * math.sin(f * 2.3)
    out = {"spine": (0.35 * k, 0, 0), "neck": (0.2 * k, 0, 0), "head": (0.1 * k, 0, 0), "shrug.R": 0.3 * k, "shrug.L": 0.3 * k}
    for h, sg in (("hand.R", -1), ("hand.L", 1)):
        out[h] = {"wrist": V((0.06 * sg, -0.22, 1.42 + sh)), "fwd": V((-sg, 0.2, 0.3)).normalized(), "fingers": V((-0.6 * sg, -0.2, 0.7)).normalized(), "pole": V((0.8 * sg, 0.1, -0.5))}
    return out


def act_scratch_head(f, a, ctx):
    """Confusion: head tilts, right hand scratches the side of the head, left hand on hip."""
    k = smoother(clamp(_u(f, a) / 0.3))
    sc = 0.012 * math.sin((f - a["f0"]) * 1.6)
    return {"hand.R": {"wrist": V((-0.30, -0.04, 1.52 + sc)), "fwd": V((1, 0, 0)), "fingers": V((0.6, 0.1, 0.8)).normalized(), "pole": V((-0.9, 0.2, -0.1))},
            "head": (0.0, -0.18 * k, 0.05 * k), "shrug.R": 0.12 * k}


def act_jolt(f, a, ctx):
    """Surprise/startle: a small jump of the shoulders and arms, hands up and open, torso pulls back."""
    t = f - a["f0"]
    k = back_out(clamp(t / 4))
    settle = 1 - 0.3 * smooth(clamp((t - 6) / 10))
    out = {"spine": (-0.15 * k * settle, 0, 0), "neck": (-0.1 * k, 0, 0), "shrug.R": 0.3 * k * settle, "shrug.L": 0.3 * k * settle}
    for h, sg in (("hand.R", -1), ("hand.L", 1)):
        out[h] = {"wrist": V((0.36 * sg, -0.28, 1.18)), "fwd": V((0, -1, 0.2)).normalized(), "fingers": V((0.4 * sg, -0.2, 1)).normalized(), "pole": V((0.8 * sg, 0.4, -0.3))}
    return out


# ---- additions 2026-12-04 (visual-storytelling phase): click, dig, pat, flinch, cover_head, ask
def act_click(f, a, ctx):
    """Left mitten thumb presses the switch on top of the held torch (extreme close-up readable): brings the torch up
    in front of the chest, reaches over, presses at p.hit (default 0.55), holds 3 frames, lets go.
    Event 'click' at the press frame (render_board presses the switch + sound)."""
    hit = a["p"].get("hit", 0.55)
    fh = a["f0"] + round((a["f1"] - a["f0"]) * hit)
    u = _u(f, a)
    lift = smoother(clamp(u / 0.35))
    out = {"hand.R": {"wrist": V((-0.24, -0.30, 1.10)).lerp(V((-0.16, -0.33, 1.24)), lift),
                      "fwd": V((0.25, -1.0, 0.15)).normalized(), "pole": V((-0.7, 0.4, -0.5))},
           "spine": (0.06 * lift, 0.0, 0.0), "neck": (0.10 * lift, 0.0, 0.0), "head": (0.12 * lift, 0.0, 0.0)}
    if f < fh - 6:
        k = smoother((f - a["f0"]) / max(1, fh - 6 - a["f0"]))
        out["hand.L"] = {"wrist": V((0.20, -0.18, 1.0)).lerp(V((0.02, -0.30, 1.32)), k), "fwd": V((-1, 0, 0)),
                         "fingers": V((0, -1, 0.2)), "pole": V((0.8, 0.2, -0.3))}
    elif f <= fh + 3:          # thumb on the switch: press (off.z down) then hold
        k = smoother(clamp((f - (fh - 6)) / 6))
        press = -0.012 if f >= fh else 0.0
        out["hand.L"] = {"world_fn": "torch_top", "pole": V((0.8, 0.2, -0.3)), "k": k, "off": (0.0, 0.0, press),
                         "from": {"wrist": V((0.02, -0.30, 1.32)), "fwd": V((-1, 0, 0)), "fingers": V((0, -1, 0.2)), "pole": V((0.8, 0.2, -0.3))}}
    else:                      # lets go: blends from the switch back down to rest (continuous with the contact)
        r = smoother(clamp((f - fh - 3) / 9))
        out["hand.L"] = {"world_fn": "torch_top", "pole": V((0.8, 0.2, -0.3)), "k": 1.0 - r, "off": (0.0, 0.0, 0.03 * r),
                         "from": {"wrist": V((0.16, -0.24, 1.02)), "fwd": V((-1, 0, 0)), "fingers": V((0, -1, 0.1)), "pole": V((0.8, 0.2, -0.3))}}
    out["_ev"] = [("click", fh)]
    return out


def act_dig(f, a, ctx):
    """Kneeling, both mittens scoop snow out of a hole at p.at, alternating (p.strokes, default 4), throwing it aside.
    Each stroke: reach in (palm down) -> drag back -> flick out to the side. Events 'dig' (pos) per stroke."""
    p = a["p"]
    tgt = ctx["target"](p["at"])
    n = p.get("strokes", 4)
    u = _u(f, a)
    s = u * n
    i = min(int(s), n - 1)
    v = s - i
    lean = 0.55
    out = {"spine": (lean, 0.0, 0.08 * (1 if i % 2 else -1)), "neck": (-0.2, 0, 0), "head": (-0.05, 0, 0)}
    only = p.get("hands")                       # "L" / "R": one hand digs (the other holds the torch)
    for side, hand in ((1, "hand.L"), (-1, "hand.R")):
        if only and hand != "hand." + only:
            continue
        mine = (i % 2 == 0) == (side < 0) if not only else True
        lateral = V((0, 0, 0)) + Vector((0.09 * side, 0, 0))
        if mine:             # one continuous loop: flicked-out -> into the hole -> drag back -> flick out again
            A = tgt + lateral * 0.5 + Vector((0, 0, 0.02))
            B = tgt + lateral * 0.5 + Vector((0, 0, 0.07))
            C = tgt + lateral * 2.0 + Vector((0, 0, 0.2))
            if v < 0.35:
                g = C.lerp(A, smoother(v / 0.35))
            elif v < 0.7:
                g = A.lerp(B, smoother((v - 0.35) / 0.35))
            else:
                g = B.lerp(C, ease_out((v - 0.7) / 0.3))
            out[hand] = {"world_target": g, "k": 1.0, "palm_down": True, "pole": V((0.8 * side, 0.4, -0.6))}
        else:
            out[hand] = {"world_target": tgt + lateral * 1.6 + Vector((0, 0, 0.30)), "k": 0.85, "palm_down": True,
                         "pole": V((0.8 * side, 0.4, -0.6))}
    out["_ev"] = [("dig", a["f0"] + round((j + 0.55) / n * (a["f1"] - a["f0"])), {"pos": tuple(tgt)}) for j in range(n)]
    return out


def act_pat(f, a, ctx):
    """Packs snow around something at p.at with both mittens (short firm pats, p.times). Events 'pat'."""
    p = a["p"]
    tgt = ctx["target"](p["at"])
    n = p.get("times", 3)
    u = _u(f, a)
    s = u * n
    v = s - int(min(s, n - 1e-6))
    hz = 0.09 * (0.5 + 0.5 * math.cos(2 * math.pi * v))      # up -> down onto the snow -> up
    out = {"spine": (0.55, 0, 0), "neck": (-0.2, 0, 0)}
    for side, hand in ((1, "hand.L"), (-1, "hand.R")):
        if p.get("hand") and hand != "hand." + p["hand"]:
            continue
        out[hand] = {"world_target": tgt + Vector((0.08 * side * (0 if p.get("hand") else 1), 0, 0.03 + hz)), "k": 1.0, "palm_down": True,
                     "pole": V((0.8 * side, 0.4, -0.6))}
    out["_ev"] = [("pat", a["f0"] + round((j + 0.5) / n * (a["f1"] - a["f0"])), {"pos": tuple(tgt)}) for j in range(n)]
    return out


def act_cover_head(f, a, ctx):
    """Both arms snap up over the head (something falls / collapses on him), crouching shoulders, then peeks out."""
    u = _u(f, a)
    k = back_out(clamp(u / 0.2)) if u < 0.2 else 1.0
    peek = smoother(clamp((u - 0.7) / 0.3))
    return {"hand.R": {"wrist": V((-0.14, -0.16, 1.60 - 0.08 * peek)), "fwd": V((0.6, 0.2, 0.8)).normalized(), "pole": V((-0.9, 0.2, 0.1))},
            "hand.L": {"wrist": V((0.14, -0.16, 1.60 - 0.08 * peek)), "fwd": V((-0.6, 0.2, 0.8)).normalized(), "pole": V((0.9, 0.2, 0.1))},
            "spine": (0.25 * k * (1 - 0.5 * peek), 0, 0), "neck": (0.25 * k * (1 - peek), 0, 0), "shrug.R": 0.35 * k, "shrug.L": 0.35 * k}


def act_look_hands(f, a, ctx):
    """Holds both mittens up in front of his face, pulls them in and pushes them out, turning them (can't see them).
    Made for a first-person shot: the hands stay in a POV camera's frame."""
    u = _u(f, a)
    k = smoother(clamp(u / 0.2))
    t = f - a["f0"]
    d = 0.06 * math.sin(t / 7.0)                       # in and out: trying to find them
    out = {"neck": (0.06 * k, 0, 0), "head": (0.05 * k, 0, 0.04 * math.sin(t / 9.0))}
    for sd, hand in ((1, "hand.L"), (-1, "hand.R")):
        w = V((0.2 * sd, -0.2, 0.95)).lerp(V((0.15 * sd, -0.36 + d, 1.38 + 0.02 * math.sin(t / 5.0 + sd))), k)
        fwd = V((-0.6 * sd, 0.2, 0.8)) if hand == "hand.L" else V((0.1, -1.0, 0.25))   # the torch beam goes out into the white
        out[hand] = {"wrist": w, "fwd": fwd.normalized(), "fingers": V((0.1 * sd, -0.3, 1)).normalized(),
                     "pole": V((0.8 * sd, 0.3, -0.5))}
    return out


def act_eat(f, a, ctx):
    """Spoon from the bowl to the mouth (right hand), p.times bites. With p.stop (0..1) the last lift freezes halfway
    (something is wrong: the cereal rises past the mouth)."""
    p = a["p"]
    n = p.get("times", 1)
    u = _u(f, a)
    s_ = u * n
    v = s_ - int(min(s_, n - 1e-6))
    if p.get("stop") is not None and s_ >= n - 1:       # last bite: the spoon stops on its way up, and stays
        lift = math.sin(math.pi * min(v, 0.5 * p["stop"]))
    else:
        lift = math.sin(math.pi * v)                   # bowl -> mouth -> bowl
    w = V((-0.14, -0.40, 0.98)).lerp(V((-0.07, -0.22, 1.30)), lift)       # bowl -> mouth (shoulders at z 1.13)
    return {"hand.R": {"wrist": w, "fwd": V((0.5, 0.3, 0.8)).normalized(), "fingers": V((0.4, -0.8, 0.2)).normalized(),
                       "pole": V((-0.7, 0.3, -0.5))},
            "spine": (0.10 - 0.04 * lift, 0, 0), "head": (0.06 - 0.08 * lift, 0, 0)}


def act_swim(f, a, ctx):
    """Breaststroke through the air (zero-g): both arms reach forward, sweep out wide and pull back to the chest."""
    t = (f - a["f0"]) / 30
    per = a["p"].get("period", 0.9)
    ph = (t / per) % 1.0
    k = smooth(clamp(_u(f, a) / 0.15))
    out = {"head": (-0.15 * k, 0, 0)}
    for sd, hand in ((1, "hand.L"), (-1, "hand.R")):
        if ph < 0.35:        # reach forward
            q = smoother(ph / 0.35)
            w = V((0.14 * sd, -0.18, 0.95)).lerp(V((0.10 * sd, -0.40, 1.18)), q)
        elif ph < 0.7:       # sweep out wide
            q = smoother((ph - 0.35) / 0.35)
            w = V((0.10 * sd, -0.40, 1.18)).lerp(V((0.40 * sd, -0.12, 1.08)), q)
        else:                # pull back in
            q = smoother((ph - 0.7) / 0.3)
            w = V((0.40 * sd, -0.12, 1.08)).lerp(V((0.14 * sd, -0.18, 0.95)), q)
        out[hand] = {"wrist": V((0.22 * sd, -0.08, 0.78)).lerp(w, k), "fwd": V((-0.2 * sd, -0.6, -0.8)).normalized(),
                     "fingers": V((0.2 * sd, -1, 0)).normalized(), "pole": V((0.8 * sd, 0.4, -0.3))}
    return out


def act_hold_under(f, a, ctx):
    """Both hands at the hips gripping something wedged under the backside (the cushion), shoulders braced."""
    k = smoother(clamp(_u(f, a) / 0.25))
    out = {"shrug.R": 0.25 * k, "shrug.L": 0.25 * k, "spine": (0.12 * k, 0, 0)}
    for sd, hand in ((1, "hand.L"), (-1, "hand.R")):
        out[hand] = {"wrist": V((0.24 * sd, -0.08, 0.85)).lerp(V((0.24 * sd, 0.0, 0.70)), k),
                     "fwd": V((-0.3 * sd, -0.5, -0.8)).normalized(), "fingers": V((0, 0.2, -1)).normalized(),
                     "pole": V((0.8 * sd, -0.2, -0.4))}
    return out


def act_brush_shoulder(f, a, ctx):
    """Smug: the right hand brushes dust off the left shoulder, twice (p.times)."""
    n = a["p"].get("times", 2)
    u = _u(f, a)
    k = smoother(clamp(u / 0.3)) * (1 - smoother(clamp((u - 0.7) / 0.3)))
    v = clamp((u - 0.2) / 0.5) * n % 1.0
    sweep = math.sin(math.pi * v)
    w = V((0.12, -0.12, 1.16)) + V((0.06, -0.04, -0.04)) * sweep
    fwd = V((0.3, -0.5, -0.8)).lerp(V((1, -0.2, 0.3)), k).normalized()       # from the hold_under grip orientation
    fing = V((0, 0.2, -1)).lerp(V((0.6, 0.2, -0.6)), k).normalized()
    return {"hand.R": {"wrist": V((-0.24, 0.0, 0.70)).lerp(w, k), "fwd": fwd, "fingers": fing, "pole": V((-0.8, 0.5, -0.3))},
            "head": (-0.05 * k, -0.08 * k, 0.15 * k), "neck": (0, 0, 0.1 * k)}


def act_ask(f, a, ctx):
    """Seated/leaning talker gestures while asking: open palm up and out, little beats on stressed words (p.beats)."""
    u = _u(f, a)
    beats = a["p"].get("beats", 3)
    bob = 0.03 * math.sin(u * beats * 2 * math.pi)
    k = smoother(clamp(u / 0.2))
    sd = 1 if a["p"].get("hand", "L") == "L" else -1
    M = lambda v: V((v[0] * sd, v[1], v[2]))
    return {"hand." + a["p"].get("hand", "L"): {"wrist": M((0.20, -0.20, 1.05)).lerp(M((0.32, -0.42, 1.30 + bob)), k),
                       "fwd": M((-0.3, -1, 0.3)).normalized(), "fingers": M((0.2, -0.6, 0.8)).normalized(), "pole": M((0.8, 0.3, -0.4))},
            "head": (-0.04 + 0.03 * math.sin(u * beats * 2 * math.pi), 0.06, 0.0)}


BODY_ACTS = {"aim": act_aim, "hug": act_hug, "brace": act_brace, "shake": act_shake, "peer": act_peer, "smack": act_smack,
             "recoil": act_recoil, "flail": act_flail, "wave": act_wave, "point": act_point, "reach": act_reach,
             "push_up": act_push_up, "plant": act_plant, "flash": act_flash, "shrug": act_shrug, "dazed": act_dazed,
             "hold_up": act_hold_up, "grab": act_grab, "drop": act_drop, "throw": act_throw, "push_hands": act_push_hands,
             "catch_fall": act_catch_fall, "fists_up": act_fists_up, "clutch": act_clutch, "cower": act_cower,
             "scratch_head": act_scratch_head, "jolt": act_jolt}
def act_pump(f, a, ctx):
    """(2026-12-04) Running arms: elbows bent, fists pumping in opposition (a jogger who keeps running in mid-air).
    p.rate Hz (default 2.4, matched to the extra's "legs" rate)."""
    t = (f - a["f0"]) / FPS
    ph = 2 * math.pi * a["p"].get("rate", 2.4) * t
    s1 = math.sin(ph)
    out = {}
    for h, x, sg in (("hand.R", -0.24, 1), ("hand.L", 0.24, -1)):
        out[h] = {"wrist": V((x, -0.10 - 0.16 * sg * s1, 1.02 + 0.07 * sg * s1)), "fwd": V((0, -1, 0.4)).normalized(),
                  "fingers": V((0.0, -0.3, 1)).normalized(), "pole": V((2.5 * x, 0.6, -0.5))}
    out["spine"] = (0.12, 0.0, 0.06 * s1)
    out["head"] = (0.0, 0.03 * s1, 0.0)
    return out


def act_snatch(f, a, ctx):
    """(2026-12-04) Snatch at things floating just out of reach: hands alternately shoot forward-up and close on air
    (body-relative, so it works while he flies). p.rate snatches/s per hand (default 1.6), p.up extra height (m)."""
    p = a["p"]
    t = (f - a["f0"]) / FPS
    ph = 2 * math.pi * p.get("rate", 1.6) * t
    k = smoother(clamp(_u(f, a) / 0.15))
    up = p.get("up", 0.0)
    out = {}
    for h, x, off in (("hand.L", 0.2, 0.0), ("hand.R", -0.2, math.pi)):
        e = 0.5 + 0.5 * math.sin(ph + off)            # 0 = pulled back, 1 = fully out
        out[h] = {"wrist": V((x * (1 - 0.35 * e), -0.18 - 0.22 * e * k, 1.2 + (0.15 + up) * e * k)),
                  "fwd": V((0, -1, 0.6)).normalized(), "fingers": V((0, -0.4, 1)).normalized(),
                  "pole": V((2.5 * x, 0.5, -0.5))}
    out["spine"] = (-0.08 * k, 0.0, 0.05 * math.sin(ph))
    out["shrug.L"] = out["shrug.R"] = 0.15 * k
    return out


BODY_ACTS["pump"] = act_pump
BODY_ACTS["snatch"] = act_snatch
BODY_ACTS.update({"click": act_click, "dig": act_dig, "pat": act_pat, "cover_head": act_cover_head, "ask": act_ask,
                  "look_hands": act_look_hands, "eat": act_eat, "swim": act_swim, "hold_under": act_hold_under,
                  "brush_shoulder": act_brush_shoulder})


# ====================================================================================== faces
FACES = {
    "neutral": {},
    "cold": dict(brow=(-0.006, 14), lidU=-30, lidD=-45, mouth={"grit": 0.6}, teeth=0.5, chatter=True),
    "strain": dict(brow=(-0.009, 18), lidU=-25, lidD=-40, mouth={"grit": 0.9}, teeth=0.55),
    # determined = level, low brows, eyes OPEN and focused, set mouth, chin down (forward intent)
    "determined": dict(brow=(-0.007, 11), lidU=-42, lidD=-48, mouth={"grit": 0.2, "frown": 0.12}, teeth=0.05, head=(0.06, 0, 0)),
    # surprised = brows high and FLAT, round open mouth, big pupils, head pulls back (open, not threatened)
    "surprised": dict(brow=(0.034, -3), lidU=-78, lidD=-66, mouth={"o": 0.62}, pupil=1.18, pop=True, head=(-0.07, 0, 0)),
    "shock": dict(brow=(0.038, -8), lidU=-88, lidD=-80, mouth={"o": 0.9}, pupil=0.7, pop=True, head=(-0.1, 0, 0)),
    # scared = inner brows up and drawn together, mouth stretched wide (teeth), tiny pupils, trembling, head ducks
    "scared": dict(brow=(0.022, -24), lidU=-80, lidD=-68, mouth={"frown": 0.55, "grit": 0.4}, teeth=0.3, pupil=0.62,
                   tremble=0.5, head=(0.06, 0, 0)),
    # annoyed = steep angry brows, NARROW eyes, tight mouth, head cocked (not forward)
    "annoyed": dict(brow=(-0.012, 25), lidU=-18, lidD=-32, mouth={"grit": 0.55, "frown": 0.45}, teeth=0.2, head=(0.0, 0.07, 0.04)),
    "curious": dict(brow={"R": (0.0, 8), "L": (0.03, -8)}, lidU=-45, lidD=-55, mouth={"o": 0.15}, pupil=1.15),
    "wince": dict(brow=(-0.012, 24), lidU=92, lidD=25, mouth={"wince": 1.0}, teeth=0.5),
    "dazed": dict(brow=(0.01, -4), lidU=-5, lidD=-50, mouth={"o": 0.25}, pupil=0.8, wobble=True),
    "joy": dict(brow=(0.028, -6), lidU=-55, lidD=-15, mouth={"grin": 1.0}, teeth=0.36, pupil=1.05, pop=True),
    "relief": dict(brow=(0.015, -10), lidU=-20, lidD=-30, mouth={"grin": 0.6}, teeth=0.2),
    "deadpan": dict(brow=(0.0, 0.0), lidU=0, lidD=-50, mouth={"frown": 0.15}),
    "smug": dict(brow={"R": (-0.004, 10), "L": (0.02, -6)}, lidU=-25, lidD=-40, mouth={"grin": 0.5}, teeth=0.1),
    # ---- Max's expanded acting range (2026-12-03). gaze = (x: + her left, z: + up); head = (pitch down, roll, yaw)
    "confused": dict(brow={"R": (0.026, -10), "L": (-0.004, 12)}, lidU={"R": -55, "L": -40}, lidD=-50,
                     mouth={"frown": 0.25, "o": 0.12}, gaze=(0.12, 0.10), head=(0.0, 0.14, 0.0)),
    "suspicious": dict(brow={"R": (-0.010, 18), "L": (-0.002, 10)}, lidU={"R": -14, "L": -26}, lidD={"R": -24, "L": -34},
                       mouth={"frown": 0.3, "grit": 0.12}, gaze=(0.28, 0.0), head=(0.05, 0.0, -0.12)),
    "embarrassed": dict(brow=(0.012, -15), lidU=-24, lidD=-40, mouth={"grin": 0.35, "frown": 0.25}, teeth=0.15,
                        gaze=(-0.12, -0.22), head=(0.13, 0.07, 0.05)),
    "disgust": dict(brow={"R": (-0.012, 22), "L": (0.0, 9)}, lidU=-20, lidD={"R": -22, "L": -32},
                    mouth={"frown": 0.7, "wince": 0.45}, teeth=0.2, head=(-0.08, 0.0, 0.1)),
    "panic": dict(brow=(0.042, -22), lidU=-92, lidD=-82, mouth={"o": 0.6, "frown": 0.5, "grit": 0.25}, teeth=0.3, pupil=0.55,
                  tremble=1.0, pop=True, head=(-0.06, 0, 0)),
    "exhausted": dict(brow=(0.006, -9), lidU=-6, lidD=-56, mouth={"o": 0.35}, pupil=0.9, pant=True, head=(0.14, 0.04, 0)),
    "pain": dict(brow=(-0.011, 26), lidU=62, lidD=12, mouth={"grit": 0.8, "wince": 0.45}, teeth=0.6, tremble=0.4,
                 head=(0.06, 0.06, 0)),
    "sarcastic": dict(brow={"R": (-0.006, 10), "L": (0.036, -6)}, lidU=-18, lidD=-36, mouth={"grin": 0.28, "frown": 0.12},
                      gaze=(0.0, 0.04), head=(-0.05, -0.09, 0.0)),
    "concentrating": dict(brow=(-0.006, 15), lidU=-28, lidD=-40, mouth={"grit": 0.18, "frown": 0.18}, teeth=0.05,
                          gaze=(0.0, -0.10), head=(0.08, 0.0, 0.0)),
    "mischievous": dict(brow={"R": (-0.004, 13), "L": (0.018, -8)}, lidU=-28, lidD=-30, mouth={"grin": 0.75}, teeth=0.32,
                        gaze=(0.2, 0.0), head=(0.06, 0.09, 0.0)),
    "disappointed": dict(brow=(0.010, -16), lidU=-14, lidD=-46, mouth={"frown": 0.85}, gaze=(0.0, -0.16), head=(0.12, 0.0, 0.0)),
    "nervous_laugh": dict(brow=(0.02, -17), lidU=-40, lidD=-30, mouth={"grin": 0.8, "frown": 0.22}, teeth=0.42, tremble=0.35,
                          gaze=(0.18, -0.04), head=(0.0, 0.06, 0.06)),
}


FACES.update({   # additions 2026-12-04
    "disbelief": dict(brow={"R": (0.03, -14), "L": (0.024, -4)}, lidU=-48, lidD=-58, mouth={"o": 0.22, "frown": 0.35},
                      pupil=0.8, head=(0.02, 0.05, 0.0)),
    "wonder": dict(brow=(0.035, -16), lidU=-60, lidD=-55, mouth={"o": 0.35, "grin": 0.35}, teeth=0.15, pupil=1.15, pop=True),
    "asleep": dict(brow=(0.004, -4), lidU=90, lidD=22, mouth={"o": 0.12}, head=(0.18, 0.08, 0.0)),
    # (2026-12-04) lidU 8 -> -10: at 8 the pupils hid under the lid and the render showed two white slits
    "unimpressed": dict(brow={"R": (-0.004, 6), "L": (0.010, 2)}, lidU=-10, lidD=-44, mouth={"frown": 0.45},
                        gaze=(0.0, 0.0), head=(-0.04, 0.0, 0.0)),
    "talking": dict(brow=(0.018, -8), lidU=-30, lidD=-40, mouth={"grin": 0.25}, teeth=0.2, talk=True),
    "fear_collapse": dict(brow=(0.040, -20), lidU=-80, lidD=-70, mouth={"o": 0.7, "frown": 0.4}, teeth=0.3, pupil=0.6,
                          tremble=0.8, pop=True, head=(0.08, 0, 0)),
})


def face_of(name, f):
    d = FACES[name]
    F = base_face()
    br = d.get("brow")
    if br is not None:
        F["brow"] = {"R": br["R"], "L": br["L"]} if isinstance(br, dict) else {"R": br, "L": br}
    for k in ("lidU", "lidD"):
        if k in d:
            F[k] = dict(d[k]) if isinstance(d[k], dict) else {"R": d[k], "L": d[k]}
    F["mouth"] = dict(d.get("mouth", {}))
    if "gaze" in d:
        F["gaze"] = tuple(d["gaze"])
    tr = d.get("tremble", 0.0)
    if tr:                                     # fine, fast tremble of brows + lids (fear, panic, pain)
        j = tr * (math.sin(f * 2.9) + 0.6 * math.sin(f * 5.3 + 1.0))
        F["brow"] = {s: (F["brow"][s][0] + 0.0012 * j, F["brow"][s][1] + 1.2 * j) for s in "RL"}
        F["lidU"] = {s: F["lidU"][s] - 2.0 * abs(j) for s in "RL"}
    if d.get("talk"):                          # speaking: jaw flaps on a syllable rhythm (~5 per second)
        F["mouth"]["o"] = F["mouth"].get("o", 0) + max(0.0, 0.32 * math.sin(f * 1.05) + 0.12 * math.sin(f * 2.3 + 1))
    if d.get("pant"):                          # out of breath: the mouth pumps
        F["mouth"]["o"] = F["mouth"].get("o", 0) + 0.18 * math.sin(f * 0.9)
    F["head"] = tuple(d.get("head", (0.0, 0.0, 0.0)))
    if d.get("chatter"):
        F["mouth"]["grit"] = F["mouth"].get("grit", 0) + 0.25 * math.sin(f * 2.6)
    F["teeth"] = d.get("teeth", 0.0)
    F["pupil"] = d.get("pupil", 1.0)
    if d.get("wobble"):
        F["gaze"] = (0.08 * math.sin(f / 4.0), 0.05 * math.cos(f / 4.0))
    return F


def blend_face(A, B, w):
    out = base_face()
    for k in ("lidU", "lidD"):
        out[k] = {s: lerp(A[k][s], B[k][s], w) for s in "RL"}
    out["brow"] = {s: (lerp(A["brow"][s][0], B["brow"][s][0], w), lerp(A["brow"][s][1], B["brow"][s][1], w)) for s in "RL"}
    keys = set(A["mouth"]) | set(B["mouth"])
    out["mouth"] = {k: lerp(A["mouth"].get(k, 0), B["mouth"].get(k, 0), w) for k in keys}
    out["teeth"] = lerp(A["teeth"], B["teeth"], w)
    out["pupil"] = lerp(A["pupil"], B["pupil"], w)
    out["gaze"] = (lerp(A["gaze"][0], B["gaze"][0], w), lerp(A["gaze"][1], B["gaze"][1], w))
    ha, hb = A.get("head", (0, 0, 0)), B.get("head", (0, 0, 0))
    out["head"] = tuple(lerp(x, y, w) for x, y in zip(ha, hb))
    return out


# ====================================================================================== blending
def blend_val(a, b, w):
    if isinstance(a, dict) or isinstance(b, dict):
        return blend_hand(a, b, w)
    if isinstance(a, (tuple, list, Vector)):
        return tuple(lerp(x, y, w) for x, y in zip(a, b))
    return lerp(a, b, w)


def natural_fingers(h):
    """Where the fingers point when an action does not say: continuing the forearm (estimated with the rig's own
    two-bone IK from the shoulder, wrist and elbow pole), square to the hand's front. If the hand's front runs along
    the forearm (a torch aimed straight down the arm), the grip's fingers curl downward instead of flipping."""
    x = -1 if h["wrist"][0] < 0 else 1
    sh = Vector((0.18 * x, 0, 1.13))
    w = V(h["wrist"])
    elbow, w2 = two_bone_ik(0.249, 0.224, sh, w, sh + V(h.get("pole", (0.5 * x, 0.7, -0.2))), True)
    d = (w2 - elbow).normalized()
    fw = V(h["fwd"]).normalized()
    perp = d - fw * d.dot(fw)
    if perp.length < 0.35:
        down = Vector((0, 0, -1)) - fw * (-fw.z)
        perp = perp + down * (0.35 - perp.length)
    return perp.normalized() if perp.length > 1e-4 else fw.orthogonal()


def hand_quat(h):
    """Hand orientation as a rotation from rest (fingers -Z, front -Y)."""
    fg = V(h["fingers"]) if h.get("fingers") is not None else natural_fingers(h)
    return frame_map(Vector((0, 0, -1)), Vector((0, -1, 0)), fg, V(h["fwd"])).to_quaternion()


def blend_hand(a, b, w, ref=None):
    """Positions blend linearly; orientation blends by rotation (slerp), so even opposite hand directions turn
    smoothly instead of flipping through zero."""
    out = {}
    for k in ("wrist", "pole"):
        out[k] = V(a[k]).lerp(V(b[k]), w)
    qa, qb = hand_quat(a), hand_quat(b)
    w = clamp(w, 0.0, 1.0)
    if qa.dot(qb) < 0:          # the short way round
        qb.negate()
    q = qa.slerp(qb, w)
    if ref is not None and abs(qa.dot(qb)) < 0.35:
        # near a half turn both ways round are equally short: keep turning the way the hand already went
        q2 = qa.slerp(-qb, w)
        if abs(q2.dot(ref)) > abs(q.dot(ref)):
            q = q2
    out["fwd"] = q @ Vector((0, -1, 0))
    out["fingers"] = q @ Vector((0, 0, -1))
    return out


class Spring:
    """Second-order follow (natural lag + slight overshoot). f: Hz, z: damping, r: response."""

    def __init__(self, f=2.5, z=0.75, r=0.0):
        self.k1 = z / (math.pi * f)
        self.k2 = 1 / ((2 * math.pi * f) ** 2)
        self.k3 = r * z / (2 * math.pi * f)
        self.y = None

    def __call__(self, x, dt=1 / FPS):
        x = Vector(x)
        if self.y is None:
            self.y, self.yd, self.xp = x.copy(), Vector((0, 0, 0)), x.copy()
        xd = (x - self.xp) / dt
        self.xp = x.copy()
        k2 = max(self.k2, dt * dt / 2 + dt * self.k1 / 2, dt * self.k1)
        self.y = self.y + self.yd * dt
        self.yd = self.yd + (x + xd * self.k3 - self.y - self.yd * self.k1) * dt / k2
        return self.y.copy()


# ====================================================================================== performer
class Performer:
    """One character's whole performance. acts: storyboard actions already converted to frames
    ({act, f0, f1, p, layer}). Call frame(f) for f = 1..N in order."""

    def __init__(self, name, rig, start, yaw, acts, nframes, ground, targets, events, holding=True, seed=0):
        self.name, self.rig, self.N = name, rig, nframes
        self.ground, self.targets, self.events = ground, targets, events
        self.holding = holding
        legs = [a for a in acts if a["act"] in LEG_ACTS]
        for a in legs:
            if a["act"] == "stand":
                a["act"] = "stand_still"
        self.legs = Legs(start, yaw, legs, nframes, ground, events, name)
        self.body = sorted([a for a in acts if a["act"] in BODY_ACTS], key=lambda a: a["f0"])
        self.looks = sorted([a for a in acts if a["act"] == "look"], key=lambda a: a["f0"])
        self.faces = sorted([a for a in acts if a["act"] == "face"], key=lambda a: a["f0"])
        self.torch_keys = sorted([a for a in acts if a["act"] == "torch"], key=lambda a: a["f0"])
        self.blinks = [a["f0"] for a in acts if a["act"] == "blink"]
        # each body action holds until the next action sharing a channel begins
        for i, a in enumerate(self.body):
            a["chan"] = self._channels(a)
        for i, a in enumerate(self.body):
            nxt = [b for b in self.body[i + 1:] if b["chan"] & a["chan"] and b["f0"] >= a["f0"]]
            a["release"] = nxt[0]["f0"] if nxt else None
            if a["act"] in GROUND_CONTACT:          # palms on the snow come off as soon as she gets up
                ups = [l["f0"] for l in sorted(legs, key=lambda l: l["f0"]) if l["act"] in ("rise", "stand_still") and l["f0"] >= a["f1"] - 2]
                if ups and (a["release"] is None or ups[0] < a["release"]):
                    a["release"] = ups[0]
            a["bin"] = a["p"].get("blend", BLEND_IN.get(a["act"], 5))
        self.look_spring = Spring(2.2, 0.7, 0.4)
        self.hand_springs = {h: Spring(7.0, 0.75, 0.0) for h in ("hand.R", "hand.L")}
        self.hand_q = {}
        self.eye_spring = Spring(6.0, 0.9, 0.0)
        self.prev_out = None
        self.prev_head_dir = None
        self.fired = set()
        self.rng_seed = seed
        self.auto_blinks = self._auto_blinks()

    def _clamp_wrists(self, P):
        """Natural joint constraint: a wrist flexes at most WRIST_MAX away from its forearm."""
        out = self.rig.solve(dict(P, chains={}))
        Rs, ps = out["spine"]
        inv = Rs.transposed()
        for s in ("R", "L"):
            h = P[f"hand.{s}"]
            if h.get("world") or "fingers" not in h:
                continue
            fore = (inv @ (out[f"hand.{s}"][1] - out[f"fore.{s}"][1])).normalized()
            fg = V(h["fingers"]).normalized()
            a = fore.angle(fg) if fore.length > 0 else 0.0
            if a > WRIST_MAX:
                # wrists flex about the hand's own side axis: find the smallest turn about it that gets the fingers
                # within WRIST_MAX of the forearm (stable even when the fingers point straight back up the arm)
                fw = V(h["fwd"]).normalized()
                lat = fw.cross(fg)
                if lat.length < 1e-6:
                    continue
                lat.normalize()
                best = None
                sol = {}
                for sgn in (1, -1):                    # smallest fitting turn in each direction
                    for i in range(1, 73):
                        Rc = Matrix.Rotation(sgn * math.radians(2.5 * i), 3, lat)
                        if (Rc @ fg).angle(fore) <= WRIST_MAX + 1e-3:
                            sol[sgn] = (i, Rc)
                            break
                if sol:
                    # hysteresis: keep last frame's direction unless the other is clearly smaller (no 150-deg flips
                    # when the fingers point nearly back up the arm and both directions are about equal)
                    prev = getattr(self, "_clamp_sgn", {}).get(s)
                    pick = min(sol, key=lambda k: sol[k][0])
                    if prev in sol and sol[prev][0] <= sol[pick][0] + 16:
                        pick = prev
                    best = sol[pick][1]
                    if sol[pick][0] * 2.5 > 14 and getattr(self, "prev_out", None) is not None:
                        # a big correction is spread over frames: briefly over-bent beats a visible flip
                        best = Matrix.Rotation(pick * math.radians(14), 3, lat)
                    self._clamp_sgn = dict(getattr(self, "_clamp_sgn", {}), **{s: pick})
                if best is not None:
                    h["fingers"] = best @ fg
                    h["fwd"] = best @ fw

    def _channels(self, a):
        probe = BODY_ACTS[a["act"]](a["f0"] + 1, a, self._probe_ctx())
        return {k for k in probe if not k.startswith("_")}

    def _probe_ctx(self):
        g = Vector((0, 0, 0))
        return {"swing": 0.0, "holding": self.holding, "chest_dir": lambda t: Vector((0, -1, 0)), "target": lambda t: g,
                "right": Vector((-1, 0, 0)), "fwd": Vector((0, -1, 0)), "pelvis_w": g, "ground": self.ground, "prop_half": lambda pid: 0.2}

    def _auto_blinks(self):
        out, f = [], 14 + self.rng_seed % 7
        while f < self.N:
            out.append(f)
            f += 62 + int(37 * abs(math.sin(f * 12.9898 + self.rng_seed)))
        return out

    def target(self, t, f):
        if isinstance(t, str):
            v = self.targets[t]
            return V(v(f)) if callable(v) else V(v)
        return V(t) if len(t) == 3 else Vector((t[0], t[1], self.ground(t[0], t[1])))

    def weight(self, a, f, hand=False):
        if f < a["f0"]:
            return 0.0
        w = smooth((f - a["f0"] + 1) / max(1, max(a["bin"], 5) if hand else a["bin"]))
        rel = a["release"]
        if a["p"].get("hold", True) is False:
            rel = a["f1"] if rel is None else min(rel, a["f1"])
        if rel is not None and f >= rel:
            nb = BLEND_OUT.get(a["act"], 10) if hand else 5
            w *= 1 - smooth((f - rel + 1) / nb)
        return w

    def torch_level(self, f):
        """Torch light: keys {state: on|off|die|flare|flash, f0}. Flicker patterns are frame exact."""
        lvl = 1.0 if self.holding else 0.0
        for k in self.torch_keys:
            if f < k["f0"]:
                break
            s, d = k["p"]["state"], f - k["f0"]
            if s == "on":
                lvl = 1.0
            elif s == "off":
                lvl = 0.0
            elif s == "die":
                pat = [1.0, 0.12, 0.85, 0.0, 0.55, 0.05, 0.25]
                lvl = pat[d] if d < len(pat) else 0.0
            elif s == "flare":
                lvl = 1.0 + 0.6 * math.exp(-d / 2.5)
            elif s == "flash":
                n = k["p"].get("count", 3)
                per = k["p"].get("period", 8)
                gap = k["p"].get("gap", 14)
                cyc = n * per + gap
                c = d % cyc
                reps = k["p"].get("times", 1)
                if d >= cyc * reps:
                    lvl = k["p"].get("end", 1.0)
                else:
                    lvl = 1.3 if (c < n * per and c % per < per * 0.55) else 0.0
        return lvl

    def frame(self, f):
        L = self.legs.frames[f]
        P = base_pose(L["root"], L["yaw"])
        P["ik_relative"] = True
        P["pelvis_off"] = L["pel"].copy()
        P["pelvis_rot"] = L["prot"]
        for s in ("R", "L"):
            ft = {"pos": L["feet"][s].copy(), "yaw": L["fyaw"][s]}
            if s in L.get("knee", {}):
                ft["knee"] = L["knee"][s]
            td = L.get("toe_down")
            if td is not None:
                v = td.get(s, 0.0) if isinstance(td, dict) else td
                ft["pitch"] = 1.2 * v               # toes dig into the snow, sole up (kneeling, all fours)
            if s in L.get("lift", {}) and td is None:
                u = L["lift"][s]
                ft["pitch"] = 0.32 * math.sin(2 * math.pi * u) * smooth(u / 0.2) * (1 if L["mode"] != "back" else -1)
            P[f"foot.{s}"] = ft
        lean, twist = L.get("lean", 0.0), L.get("twist", 0.0)
        breath = 0.012 * math.sin(2 * math.pi * f / 105)
        P["spine"] = (lean + breath, 0.0, -twist * 0.5)
        P["neck"] = (-0.4 * lean, 0, twist * 0.3)
        P["head"] = (-0.3 * lean + breath * 0.5, 0, twist * 0.2)
        yawM = Matrix.Rotation(L["yaw"], 3, "Z")
        fw, rt = fwd_of(L["yaw"]), right_of(L["yaw"])
        pel_w = L["root"] + yawM @ (REST["pelvis"] + L["pel"])
        prev = self.prev_out

        def chest_dir(t):
            if prev is None:
                return Vector((0, -1, 0))
            Rs, ps = prev["spine"]
            return (Rs.transposed() @ (self.target(t, f) - (ps + Rs @ Vector((0, 0, 0.2))))).normalized()
        ctx = {"swing": L.get("swing", 0.0), "holding": self.holding, "chest_dir": chest_dir,
               "target": lambda t: self.target(t, f), "right": rt, "fwd": fw, "pelvis_w": pel_w, "ground": self.ground,
               "prop_half": lambda pid: self.targets.get("prop_half:" + pid, lambda: 0.2)()}
        arms = default_arms(ctx)
        P["hand.R"], P["hand.L"] = arms["hand.R"], arms["hand.L"]
        hand_ops = []            # (hand, value, weight) in timeline order; world targets resolved after a test solve
        base_hands = {"hand.R": P["hand.R"], "hand.L": P["hand.L"]}
        for a in self.body:
            w = self.weight(a, f)
            if w <= 0 and self.weight(a, f, hand=True) <= 0:    # hands fade out longer than the body
                continue
            fe = min(f, a["f1"])
            part = BODY_ACTS[a["act"]](fe if a["release"] is None or f <= a["f1"] else fe, a, ctx)
            for ev in part.get("_ev", []):
                key = (a["act"], a["f0"], ev[0], ev[1])
                if key not in self.fired:
                    self.fired.add(key)
                    e = dict(f=ev[1], type=ev[0], who=self.name)
                    if len(ev) > 2:
                        e.update(ev[2])
                    self.events.append(e)
            wh = self.weight(a, f, hand=True)
            for k, v in part.items():
                if k.startswith("_"):
                    continue
                w = wh if k.startswith("hand.") else self.weight(a, f)
                if k.startswith("hand."):
                    hand_ops.append((k, v, w, a["act"]))
                    continue
                if k in ("spine", "neck", "head"):
                    base = P[k]
                    P[k] = tuple(base[i] + (v[i] - 0.0) * w for i in range(3)) if k != "spine" else \
                        (lerp(base[0], v[0] + lean * 0.5, w), lerp(base[1], v[1], w), lerp(base[2], v[2], w))
                else:
                    P[k] = lerp(P.get(k, 0.0), v, w)
        # look-at (stateful lag); looks hold until the next look; 'at': null releases
        look = None
        for a in self.looks:
            if a["f0"] <= f:
                look = a
        wlook = 0.0
        if look is not None and look["p"].get("rel") is not None and prev is not None:
            hp = prev["head"][1]
            th = L["yaw"] + math.radians(look["p"]["rel"])
            look["p"]["_tgt"] = hp + Vector((math.sin(th), -math.cos(th), look["p"].get("up", 0.0))) * 6
        if look is not None and (look["p"].get("at") is not None or "_tgt" in look["p"]) and prev is not None:
            Rs, ps = prev["spine"]
            head_p = prev["head"][1] + prev["head"][0] @ Vector((0, 0, 0.24))
            tgt_w = look["p"]["_tgt"] if "_tgt" in look["p"] else self.target(look["p"]["at"], f)
            d = Rs.transposed() @ (tgt_w - head_p)
            yaw = math.atan2(d.x, -d.y)
            side = look["p"].get("side")            # target behind her: turn over this shoulder (L = her left)
            if side and abs(yaw) > 2.2:
                yaw = abs(yaw) if side == "L" else -abs(yaw)
            yaw = clamp(yaw, -1.9, 1.9)
            pitch = clamp(-math.atan2(d.z, math.hypot(d.x, d.y)), -0.7, 0.6)
            wlook = smooth((f - look["f0"] + 1) / 3) * look["p"].get("amount", 1.0)
            goal = Vector((yaw, pitch, 0)) * wlook
        else:
            goal = Vector((0, 0, 0))
        hs = self.look_spring(goal)
        es = self.eye_spring(goal)
        P["spine"] = (P["spine"][0], P["spine"][1], P["spine"][2] + 0.22 * hs.x)
        P["neck"] = (P["neck"][0] + 0.45 * hs.y, P["neck"][1], P["neck"][2] + 0.38 * hs.x)
        P["head"] = (P["head"][0] + 0.55 * hs.y, P["head"][1] - 0.05 * hs.x, P["head"][2] + 0.40 * hs.x)
        eye = (es - hs)
        turn_speed = abs(es.x - hs.x)
        # hands: blend every action in order; world targets (contacts) are converted to chest space with a test solve
        def blend_hands(resolve):
            hands = {k: dict(v) for k, v in base_hands.items()}
            for k, v, w, _a in hand_ops:
                if "world_fn" in v or "world_target" in v:
                    if resolve is None:
                        continue
                    v = resolve(k, v, hands[k], w)
                hands[k] = blend_hand(hands[k], v, w, self.hand_q.get(k))
            return hands
        nospring = set()
        fast_now = {h: any(k == h and an in FAST_ACTS and w > 0.5 for k, _, w, an in hand_ops) for h in ("hand.R", "hand.L")}
        P.update(blend_hands(None))
        if any("world_fn" in v or "world_target" in v for _, v, _, _ in hand_ops):
            out = self.rig.solve(dict(P, chains={}))
            Rs, ps = out["spine"]
            inv = Rs.transposed()
            to_chest = lambda w: inv @ (w - ps) + REST["spine"]

            def resolve(k, v, cur, w):
                if v.get("world_fn") == "torch_top":
                    Rh, ph = out["hand.R"]
                    top = ph + Rh @ (GRIP_TOP_REST - REST["hand.R"])
                    fing = (fw + Vector((0, 0, -0.15))).normalized()
                    off = Vector(v.get("off", (0, 0, 0)))
                    tgt = {"wrist": to_chest(top + Vector((0, 0, 0.045)) - fing * 0.065 + rt * -off.x + Vector((0, 0, off.z))),
                           "fwd": inv @ rt, "fingers": inv @ fing, "pole": V(v["pole"])}
                    if "from" in v:
                        tgt = blend_hand(v["from"], tgt, v.get("k", 1.0))
                    self._contact = top
                    if v.get("k", 1.0) >= 0.999 and w > 0.98:
                        nospring.add(k)
                    return tgt
                tgt = {"wrist": to_chest(V(v["world_target"])), "fwd": inv @ V(v.get("world_fwd", fw)), "pole": V(v["pole"])}
                if v.get("palm_down"):
                    tgt["fingers"] = inv @ (fw * 0.3 + Vector((0, 0, -1))).normalized()
                kk = v.get("k", 1.0)
                if kk > 0.98 and w > 0.98:
                    nospring.add(k)
                if "then" in v:
                    return blend_hand(v["then"], tgt, kk)
                return blend_hand(cur, tgt, kk)
            P.update(blend_hands(resolve))
        self._clamp_wrists(P)
        # hand springs
        # hand springs (overlapping action, follow-through) + rotation smoothing: no single-frame pops.
        # Contact frames (nospring) land exactly and restart the springs from there.
        for h, sw in self.hand_springs.items():
            hd = P[h]
            if hd.get("world"):
                continue
            q = hand_quat(hd)
            if h in nospring or h not in self.hand_q:
                sw.y = None
                self.hand_q[h] = q
            else:
                qp = self.hand_q[h]
                if qp.dot(q) < 0:
                    q.negate()
                # angular speed limit (a wrist/forearm only turns so fast): big re-orientations become a turn
                ang = math.degrees(qp.rotation_difference(q).angle)
                vmax = HAND_TURN_FAST if fast_now[h] else HAND_TURN
                t = 0.55 if ang * 0.55 <= vmax else vmax / max(ang, 1e-6)
                self.hand_q[h] = qp.slerp(q, t)
            hd["wrist"] = sw(V(hd["wrist"]))
            hd["fwd"] = self.hand_q[h] @ Vector((0, -1, 0))
            hd["fingers"] = self.hand_q[h] @ Vector((0, 0, -1))
        self._clamp_wrists(P)
        for h in self.hand_springs:                 # remember what was actually shown (clamped): corrections stay small
            if not P[h].get("world") and h in self.hand_q and "fingers" in P[h]:
                q = hand_quat(P[h])
                if q.dot(self.hand_q[h]) < 0:
                    q.negate()
                self.hand_q[h] = q
        _dbg = os.environ.get("STUDIO_DEBUG_HAND")          # e.g. "L:70-85": print a hand's final targets
        if _dbg:
            _s, _r = _dbg.split(":"); _a, _b = map(int, _r.split("-"))
            if _a <= f <= _b:
                _h = P["hand." + _s]
                print("DBG", f, {k: (tuple(round(x, 3) for x in v) if hasattr(v, "__len__") else v) for k, v in _h.items()
                                 if k in ("wrist", "fwd", "fingers", "pole", "world")})
        # face
        F = base_face()
        cur = None
        for i, a in enumerate(self.faces):
            if a["f0"] > f:
                break
            nm = a["p"]["face"]
            tgt = face_of(nm, f)
            if cur is None:
                F = tgt
            else:
                k = clamp((f - a["f0"]) / a["p"].get("blend", 4 if FACES[nm].get("pop") else 7))
                k = back_out(k, 2.5) if FACES[nm].get("pop") else smoother(k)
                F = blend_face(cur, tgt, min(1.15, k))
            cur = F
        # micro-saccades: the eyes hop to a new tiny offset every ~0.5-1.2 s (alive, never frozen)
        sk = int((f + 7 * self.rng_seed) / 23)
        tgt_s = (0.035 * math.sin(sk * 12.9898 + self.rng_seed), 0.022 * math.sin(sk * 78.233 + 1.3))
        ps = getattr(self, "_sacc", tgt_s)
        self._sacc = (lerp(ps[0], tgt_s[0], 0.6), lerp(ps[1], tgt_s[1], 0.6))
        gx = clamp(eye.x * 0.55, -0.35, 0.35) + F["gaze"][0] + self._sacc[0]
        gz = clamp(-eye.y * 0.5, -0.25, 0.25) + F["gaze"][1] + self._sacc[1]
        F["gaze"] = (gx, gz)
        hd = F.get("head", (0.0, 0.0, 0.0))         # the head acts with the face (tilt, duck, pull back)
        if any(hd):
            P["head"] = tuple(a + b for a, b in zip(P["head"], hd))
        blink_at = [b for b in self.auto_blinks + self.blinks if b <= f < b + 5]
        if turn_speed > 0.25 and (self.prev_head_dir is None or self.prev_head_dir < 0.25):
            self.blinks.append(f)
        self.prev_head_dir = turn_speed
        if blink_at:
            t = (f - blink_at[0]) / 5
            b = smooth(t / 0.35) if t < 0.35 else 1 - smooth((t - 0.35) / 0.65)
            for s in "RL":
                if F["lidU"][s] < 60:
                    F["lidU"][s] = lerp(F["lidU"][s], 90, b)
        return P, F, self.torch_level(f), L
