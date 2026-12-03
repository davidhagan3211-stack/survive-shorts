"""Numerical animation validation (runs inside Blender during render_board.py --animatic / --validate).

Per frame it checks what the eye misses on a contact sheet. It complements the animatic; it never replaces looking.
  joints     knee/elbow bend inside human limits, never bending backwards; IK targets actually reached
  ground     planted feet on the snow (not floating, not sunk), no foot sliding while planted
  balance    centre of mass over the feet while standing/walking (falls and jumps are exempt)
  contact    hand-to-object contacts land (e.g. the smack hits the torch top)
  continuity no pose pops: bone directions may not jump more than a limit per frame (fast actions get a higher one)
  framing    the subject's head (and the key object, for close/insert) inside the frame, away from the edges
Writes OUT/validation.json and prints a summary. FAIL = must fix; WARN = look at it in the animatic.
"""
import math, json
from mathutils import Vector

LIMB = ("upper.R", "fore.R", "hand.R", "upper.L", "fore.L", "hand.L", "thigh.R", "shin.R", "foot.R", "thigh.L", "shin.L",
        "foot.L", "spine", "neck", "head", "pelvis")
from director.motion import FAST_ACTS
FAST = set(FAST_ACTS) | {"fall_back", "fall_forward", "stumble", "jump", "wave", "rise", "kneel"}


def angle(a, b):
    a, b = Vector(a), Vector(b)
    if a.length < 1e-6 or b.length < 1e-6:
        return 0.0
    return math.degrees(a.angle(b))


class Validator:
    def __init__(self, ground):
        self.ground = ground
        self.rows = []
        self.prev = None
        self.issues = []

    def add(self, sev, f, kind, msg, val=None):
        self.issues.append({"sev": sev, "f": f, "kind": kind, "msg": msg, "val": None if val is None else round(val, 4)})

    def frame(self, f, out, tails, L, P, targets_w, active, fps=30):
        """out: solved bones {name: (R, head)}; tails: {name: tail world}; L: legs state; P: pose;
        targets_w: {hand: (target world, tolerance)}; active: set of body/leg actions running at f."""
        fast = bool(active & FAST)
        # --- joints
        for s in ("R", "L"):
            th, sh, ft = out[f"thigh.{s}"][1], out[f"shin.{s}"][1], out[f"foot.{s}"][1]
            knee = 180 - angle(sh - th, ft - sh)              # 180 = straight
            if knee < 25:
                self.add("FAIL", f, "joints", f"knee.{s} folded to {knee:.0f} deg", knee)
            # hyper-extension: natural knee flexion turns the shin about the pelvis' left axis (thigh x shin . left > 0)
            left = out["pelvis"][0] @ Vector((1, 0, 0))
            flex = (sh - th).normalized().cross((ft - sh).normalized()).dot(left)
            if knee < 170 and flex < -0.05:
                self.add("FAIL", f, "joints", f"knee.{s} bends backwards", flex)
            up, fo, ha = out[f"upper.{s}"][1], out[f"fore.{s}"][1], out[f"hand.{s}"][1]
            elbow = 180 - angle(fo - up, ha - fo)
            if elbow < 20:
                self.add("FAIL", f, "joints", f"elbow.{s} folded to {elbow:.0f} deg", elbow)
            # wrist: hand vs forearm
            wr = angle(ha - fo, out[f"hand.{s}"][0] @ Vector((0, 0, -1)))
            if wr > 80:
                self.add("WARN", f, "joints", f"wrist.{s} bent {wr:.0f} deg", wr)
        # neck twist relative to chest
        Rs = out["spine"][0]
        Rh = out["head"][0]
        tw = angle(Rs @ Vector((0, -1, 0)) * Vector((1, 1, 0)), Rh @ Vector((0, -1, 0)) * Vector((1, 1, 0)))
        if tw > 115:
            self.add("FAIL", f, "joints", f"head turned {tw:.0f} deg from the chest", tw)
        # IK targets reached
        for h, (tw_, tol) in targets_w.items():
            d = (out[h][1] - tw_).length
            if d > tol:
                self.add("WARN" if d < 0.06 else "FAIL", f, "joints", f"{h} misses its target by {d * 100:.1f} cm", d)
        # --- ground contact + sliding
        mode = L.get("mode", "stand")
        for s in ("R", "L"):
            p = L["feet"][s]
            g = self.ground(p.x, p.y)
            swinging = s in L.get("lift", {})
            if not swinging and mode not in ("jump",):
                if p.z > g + 0.015:
                    self.add("FAIL", f, "ground", f"foot.{s} floats {100 * (p.z - g):.1f} cm above the snow", p.z - g)
                if p.z < g - 0.14:
                    self.add("WARN", f, "ground", f"foot.{s} buried {100 * (g - p.z):.1f} cm", g - p.z)
                if self.prev and not self.prev["swing"].get(s) and mode in ("stand", "walk", "trudge", "run", "sneak", "back", "crouch", "stumble"):
                    q = self.prev["feet"][s]
                    slide = math.hypot(p.x - q.x, p.y - q.y)
                    if slide > 0.006:
                        self.add("FAIL", f, "ground", f"foot.{s} slides {slide * 1000:.0f} mm while planted", slide)
        # --- balance (static stances only)
        com = (out["pelvis"][1] * 0.55 + out["spine"][1] * 0.3 + out["head"][1] * 0.15)
        if mode in ("stand", "crouch") and not fast:
            a, b = L["feet"]["R"], L["feet"]["L"]
            ab = Vector((b.x - a.x, b.y - a.y, 0))
            ap = Vector((com.x - a.x, com.y - a.y, 0))
            t = max(0.0, min(1.0, ap.dot(ab) / max(1e-6, ab.length_squared)))
            off = (ap - ab * t).length
            if off > 0.22:
                self.add("WARN", f, "balance", f"centre of mass {off * 100:.0f} cm outside the feet", off)
        # --- continuity: pose pops
        if self.prev:
            lim = 60 if fast else 22
            for n in LIMB:
                d0 = self.prev["dirs"][n]
                d1 = tails[n] - out[n][1]
                a = angle(d0, d1)
                if a > lim:
                    self.add("FAIL" if a > lim * 1.6 else "WARN", f, "continuity", f"{n} snaps {a:.0f} deg in one frame", a)
        self.prev = {"feet": {k: v.copy() for k, v in L["feet"].items()}, "swing": {k: True for k in L.get("lift", {})},
                     "dirs": {n: tails[n] - out[n][1] for n in LIMB}}

    def framing(self, f, shot_type, proj_head, proj_key=None):
        """proj_*: (x, y, depth) in camera NDC (x in +-9/16, y in +-1)."""
        if proj_head is None:
            self.add("FAIL", f, "framing", "head behind the camera")
            return
        x, y, _ = proj_head
        if shot_type in ("insert", "pov"):           # the object is the subject: it must stay in frame instead
            if proj_key is not None and (abs(proj_key[0]) > 0.5 or abs(proj_key[1]) > 0.9):
                self.add("FAIL", f, "framing", f"key object off frame in a {shot_type} shot")
            return
        if abs(x) > 0.5 or abs(y) > 0.88:
            self.add("FAIL", f, "framing", f"head off frame ({x:+.2f}, {y:+.2f}) in a {shot_type} shot")
        elif abs(x) > 0.42 or abs(y) > 0.8:
            self.add("WARN", f, "framing", f"head near the frame edge ({x:+.2f}, {y:+.2f})")
        if proj_key is not None and shot_type in ("close", "xclose", "insert"):
            kx, ky, _ = proj_key
            if abs(kx) > 0.54 or abs(ky) > 0.95:
                self.add("WARN", f, "framing", f"key object out of the {shot_type} frame")

    def contact(self, f, name, a, b, tol=0.035):
        d = (Vector(a) - Vector(b)).length
        if d > tol:
            self.add("FAIL", f, "contact", f"{name}: hand misses by {d * 100:.1f} cm", d)

    def report(self, path):
        summ = {}
        for i in self.issues:
            k = (i["sev"], i["kind"])
            summ[k] = summ.get(k, 0) + 1
        # collapse runs of the same message for reading
        runs = []
        for i in sorted(self.issues, key=lambda i: (i["kind"], i["msg"].split(" ")[0], i["f"])):
            key = (i["sev"], i["kind"], " ".join(i["msg"].split(" ")[:2]))
            if runs and runs[-1]["key"] == key and i["f"] - runs[-1]["f1"] <= 2:
                runs[-1]["f1"] = i["f"]
                runs[-1]["worst"] = max(runs[-1]["worst"], abs(i["val"] or 0))
            else:
                runs.append({"key": key, "f0": i["f"], "f1": i["f"], "msg": i["msg"], "worst": abs(i["val"] or 0)})
        json.dump({"summary": {f"{a}:{b}": n for (a, b), n in summ.items()}, "runs": [
            {"sev": r["key"][0], "kind": r["key"][1], "frames": [r["f0"], r["f1"]], "first": r["msg"], "worst": round(r["worst"], 4)} for r in runs]},
            open(path, "w"), indent=1)
        fails = sum(n for (a, _), n in summ.items() if a == "FAIL")
        print(f"VALIDATION: {fails} fail frames, {sum(summ.values()) - fails} warn frames")
        for r in runs:
            print(f"  {r['key'][0]:4} {r['key'][1]:10} f{r['f0']}-{r['f1']}: {r['msg']}")
        return fails
