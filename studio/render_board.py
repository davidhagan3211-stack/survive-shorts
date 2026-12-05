"""Render a storyboard (studio/boards/<name>.json) with the approved v1 look.

blender -b --factory-startup -P studio/render_board.py -- --board studio/boards/x.json --frames 1-150 \
        [--part 0 --parts 1] --out DIR [--res 1 --samples 40] [--fast] [--animatic] [--nosnow]
--animatic: no render; writes DIR/animatic.json (projected skeleton + camera per frame) for director/animatic.py.
Part 0 also writes DIR/board.json and DIR/events.json for sound + captions (director/assemble.py).
"""
import sys, os, math, json, random, time
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
from sk.util import n1, fbm, smooth, ease_out, clamp, lerp, principled, hexc, uv_sphere, mesh_obj, linear_keys
from sk.nina import Nina, REST, HC, HR, MOUTH_D, LENS_REST, GRIP_TOP_REST
from sk.pose import Chain
from sk import world as Wd
from director.motion import Performer, fwd_of, right_of, FPS, face_of
from director.camera import plan_shot
from director.validate import Validator, LIMB
from director.motion import LEG_ACTS, BODY_ACTS
from director.catalogue import CATALOGUE
from director.macros import MACROS, expand
from director import props as PR
_code = set(LEG_ACTS) | set(BODY_ACTS) | {"stand"}
_cat = {k for k, v in CATALOGUE.items() if v["layer"] in ("legs", "body")}
assert _code == _cat, f"motion.py and catalogue.py disagree: code-only {_code - _cat}, catalogue-only {_cat - _code}"

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d):
    return A[A.index(k) + 1] if k in A else d
BOARD_PATH = arg("--board", "")
FRAMES = arg("--frames", "")
PART, PARTS = int(arg("--part", "0")), int(arg("--parts", "1"))
OUT = arg("--out", "/tmp/studio")
RES = float(arg("--res", "1"))
SAMPLES = int(arg("--samples", "40"))
FAST = "--fast" in A
NOSNOW = "--nosnow" in A
ANIMATIC = "--animatic" in A
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
board = json.load(open(BOARD_PATH if os.path.isabs(BOARD_PATH) else os.path.join(ROOT, BOARD_PATH)))
N = int(round(board["duration"] * FPS))
fr = lambda t: 1 + int(round(t * FPS))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
sc.render.fps = FPS
C_SET = bpy.data.collections.new("set"); sc.collection.children.link(C_SET)
C_CHR = bpy.data.collections.new("cast"); sc.collection.children.link(C_CHR)
events = []

# ================================================================= the set (blizzard = the approved v1 set)
SET = board.get("set", "blizzard")
assert SET in ("blizzard", "kitchen", "tiny"), f"unknown set {SET}"
focus = bpy.data.objects.new("snowfocus", None); C_SET.objects.link(focus)
KS = None
TS = None                                              # (2026-12-04) tiny set (sk/tiny.py)
if SET == "blizzard":                                  # the approved v1 set, unchanged
    ground = Wd.terrain(C_SET)
    tent, tentwind = Wd.tent(C_SET)
    Wd.forest(C_SET)
    PLOW_PARTS = None
    if board.get("plow_model") == "detailed":           # (2026-12-04) recognisable truck: wheels turn, springs, opening window
        plow, headlights, beacon, lamp_m, beacon_m, PLOW_PARTS = Wd.snowplow_detailed(C_SET, open_cab=board.get("plow_open_cab", False))
    else:
        plow, headlights, beacon, lamp_m, beacon_m = Wd.snowplow(C_SET)
    _ENV0 = board.get("env", {})
    TENT_COLLAPSE = Wd.tent_collapse_keys(C_SET, tent, bpy.data.objects.get("tentflap")) if _ENV0.get("tent_collapse") else []
    _pf = bpy.data.lights.new("plow_fill", "AREA"); _pf.energy = 0; _pf.size = 3.0; _pf.color = (1.0, 0.85, 0.65)
    plow_fill = bpy.data.objects.new("plow_fill", _pf); C_SET.objects.link(plow_fill); plow_fill.parent = plow
    plow_fill.location = (0, -4.2, 3.6)                       # roof work lights: washes the cab, blade and body from the front
    plow_fill.rotation_euler = (Vector((0, 0, 1.4)) - Vector((0, -4.2, 3.6))).to_track_quat("-Z", "Y").to_euler()
    Wd.sky(sc, density=0.05 * board.get("fog", 1.0))
    if not NOSNOW and not ANIMATIC:
        Wd.snowfall(C_SET, "snow_far", 6000 if FAST else 32000, (14, 14, 6), 0.0055, focus, seed=1, emit=0.4)
    drift, drift_off = Wd.spindrift(C_SET)
    drift.hide_render = NOSNOW
    MARKS = {"origin": (0, 0, 0), "tent": tuple(Wd.TENT), "tent_door": tuple(Wd.TENT + Matrix.Rotation(Wd.TENT_YAW, 3, "Z") @ Vector((0, -1.15, 0))),
             "road": tuple(Wd.PLOW_DIR * 6)}
elif SET == "tiny":                                    # (2026-12-04) Max one inch tall: the kitchen at 60x (sk/tiny.py)
    from sk import tiny as TT
    TS = TT.build(C_SET, sc)
    Wd.height = TS["height"]
    Wd.WIND = Vector((0.0, 0.0, 0.0))
    tent = tentwind = plow = headlights = beacon = lamp_m = beacon_m = plow_fill = drift = drift_off = None
    PLOW_PARTS, TENT_COLLAPSE, _ENV0 = None, [], {}
    MARKS = {"origin": (0, 0, 0), **{k: tuple(v) for k, v in TS["marks"].items()}}
else:                                                  # (2026-12-04) kitchen + street (sk/kitchen.py)
    from sk import kitchen as KT
    KS = KT.build(C_SET, sc, chaos=bool(board.get("kitchen", {}).get("chaos")),
                  mayhem=bool(board.get("kitchen", {}).get("mayhem")))
    Wd.height = KS["height"]                           # this process only: every ground lookup uses the kitchen floor
    Wd.WIND = Vector((0.0, 0.0, 0.0))                  # indoors: no wind on hair/scarf/puffs
    tent = tentwind = plow = headlights = beacon = lamp_m = beacon_m = plow_fill = drift = drift_off = None
    PLOW_PARTS, TENT_COLLAPSE, _ENV0 = None, [], {}
    MARKS = {"origin": (0, 0, 0), **{k: tuple(v) for k, v in KS["marks"].items()}}


def light(name, typ, energy, color, rot=None, size=None, angle=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if size is not None:
        ld.size = size
    if angle is not None:
        ld.angle = angle
    o = bpy.data.objects.new(name, ld); C_SET.objects.link(o)
    if rot:
        o.rotation_euler = rot
    return o


moon = light("moon", "SUN", 2.4, hexc("#9db8ff"), rot=(math.radians(58), 0, math.radians(215)), angle=math.radians(4))
if SET != "blizzard":
    moon.data.energy = 0.0                             # the kitchen has its own sun / window / pendant lights
fill = light("camfill", "AREA", 30, hexc("#b8ccff"), size=2.5)

# ================================================================= the plow (board keys: [t, distance m, lights 0..1])
pk = board.get("plow", [[0, 36, 0]])
def plow_at(t):
    if t <= pk[0][0]:
        return pk[0][1], pk[0][2]
    for (t0, d0, l0, *_), (t1, d1, l1, *_) in zip(pk, pk[1:]):
        if t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0))
            return lerp(d0, d1, k), lerp(l0, l1, k)
    return pk[-1][1], pk[-1][2]


PLOW_YAW0 = math.atan2(Wd.PLOW_DIR.y, Wd.PLOW_DIR.x) - math.pi / 2
PLOW_SIDE = Matrix.Rotation(PLOW_YAW0, 3, "Z") @ Vector((1, 0, 0))      # the truck's driver side (its local +X, right-hand drive)
def plow_lat(t):
    """optional 4th plow key = sideways offset (m) toward the truck's driver side; finishes early so it ends straight"""
    if len(pk[0]) < 4:
        return 0.0
    if t <= pk[0][0]:
        return pk[0][3]
    for a_, b_ in zip(pk, pk[1:]):
        if t <= b_[0]:
            k = smooth(clamp((t - a_[0]) / max(1e-6, b_[0] - a_[0]) * 2.0))
            return lerp(a_[3], b_[3], k)
    return pk[-1][3]


def plow_pos(f):
    d, _ = plow_at((f - 1) / FPS)
    p = Wd.PLOW_DIR * d + PLOW_SIDE * plow_lat((f - 1) / FPS)
    p.z = Wd.height(p.x, p.y)
    return p


# ================================================================= cast + performance
targets = {k: Vector(v) for k, v in MARKS.items()}
targets["plow"] = lambda f: plow_pos(f) + Vector((0, 0, 1.3))
targets["plow_lights"] = lambda f: plow_pos(f) - Wd.PLOW_DIR * 1.9 + Vector((0, 0, 1.25))


def plow_yaw(f):
    """heading follows the path (steering) once the truck moves sideways; straight along the road otherwise"""
    a_, b_ = plow_pos(max(1, f - 2)), plow_pos(min(N, f + 2))
    v = b_ - a_
    v.z = 0
    if v.length < 0.02 or len(pk[0]) < 4:
        return PLOW_YAW0
    yv = math.atan2(v.x, -v.y)
    w = clamp(v.length / 0.12)
    return PLOW_YAW0 + w * math.atan2(math.sin(yv - PLOW_YAW0), math.cos(yv - PLOW_YAW0))


def plow_xf(f):
    return Matrix.Translation(plow_pos(f)) @ Matrix.Rotation(plow_yaw(f), 4, "Z")


DRV = board.get("driver")
DRV_SEAT = Vector((0.42, -0.30, 1.50))                    # plow-local hip point of the driver (right-hand drive)
targets["driver"] = lambda f: plow_xf(f) @ (DRV_SEAT + Vector((0.18, -0.05, 0.78)))
targets["plow_window"] = lambda f: plow_xf(f) @ Vector((1.07, -0.45, 2.2))
targets["plow_wheel"] = lambda f: plow_xf(f) @ Vector((1.3, -1.15, 0.55))
cast = board["cast"]["nina"]
nina = Nina(C_CHR, cast.get("style"), cast.get("outfit"))
nina.lens_glow = board.get("lens_glow", 14)           # user 2026-12-03: less flashlight glare (beam light unchanged)
if board.get("torch_switch") and not ANIMATIC:
    nina.add_switch()                                    # (2026-12-04) red push-switch: readable in an extreme close-up
if not cast.get("torch", True):
    for o in C_CHR.objects:
        if o.name.startswith("torch"):
            o.hide_render = True
acts = []
sfx_extra = []
for beat in board["beats"]:
    todo = []
    for d in beat.get("do", []):
        if d[1] in MACROS:
            todo += expand(d[0], d[1], d[2], d[3], d[4] if len(d) > 4 else {})
        else:
            todo.append(d)
    for d in todo:
        who, act, t0, t1 = d[0], d[1], d[2], d[3]
        p = d[4] if len(d) > 4 else {}
        if act == "sfx":
            sfx_extra.append({"t": t0, "s": p["s"]})
            continue
        a = {"act": act, "f0": fr(t0), "f1": fr(t1 if t1 is not None else t0), "p": dict(p)}
        if act == "face":
            a["p"].setdefault("face", p.get("face"))
        acts.append(a)
        if act == "smack" and p.get("fixes"):
            fh = a["f0"] + round((a["f1"] - a["f0"]) * p.get("hit", 0.6))
            acts.append({"act": "torch", "f0": fh, "f1": fh, "p": {"state": "flare"}})
PROPS = {}
for pid, spec in board.get("props", {}).items():
    obj = None if ANIMATIC else PR.build(pid, spec, C_SET)
    PROPS[pid] = PR.Prop(pid, spec, Wd.height, obj)
    targets[f"prop:{pid}"] = (lambda pr: lambda f: pr.pos.copy())(PROPS[pid])
    targets[f"prop:{pid}:grip"] = (lambda pr: lambda f: pr.grip_point())(PROPS[pid])
    targets[f"prop_half:{pid}"] = (lambda pr: lambda: max(pr.half.x, pr.half.y))(PROPS[pid])
perf = Performer("nina", nina, cast["at"], math.radians(cast.get("face", 0)), acts, N, Wd.height, targets, events,
                 holding=cast.get("torch", True), seed=3)
prev_holder = {}
targets["nina.torch"] = lambda f: prev_holder["lens"] if "lens" in prev_holder else Vector((0, 0, 1))

chains = {"pony": Chain(3, None, stiff=0.06, damp=0.92, drag=0.35, grav=0.8),
          "scarfA": Chain(4, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
          "scarfB": Chain(3, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
          "pom": Chain(1, None, stiff=0.35, damp=0.85, drag=0.15, grav=0.4)}
cuts = sorted({fr(s["t"][0]) for b in board["beats"] for s in ([b["shot"]] if isinstance(b.get("shot"), dict) else b.get("shot", []))})
anchors = {}            # frame -> {name: Vector}
BEAM = {}               # frame -> (lens pos, beam dir)
VAL = Validator(Wd.height)
PROPLOG = {}
face_log = {}
TRACK = {}
for f in range(1, N + 1):
    if f in cuts and f > 1 and board.get("reset_springs_on_cut", False):
        for c in chains.values():
            c.p = None
    P, F, torch, L = perf.frame(f)
    out = nina.solve(dict(P, chains={}))
    g = 0.65 + 0.35 * fbm(f / 30 * 1.1, 3.0)
    wind = Wd.WIND * g * board.get("storm", 1.0) + Vector((0, 0, 0.6 * n1(f / 8, 5)))
    pts = {}
    for cname, ch in chains.items():
        start, lens, dirs, Rp = nina.chain_anchor(out, cname)
        if ch.lens is None or ch.p is None:
            ch.lens = lens
        pts[cname] = ch.step(start, dirs, wind + Vector((n1(f / 5, hash(cname) % 7), n1(f / 6, 2), 0)) * 2.5, 1 / 30)
    P["chains"] = pts
    out = nina.solve(P)
    perf.prev_out = out
    if PROPS:
        hands = {h: Matrix.Translation(out[h][1]) @ out[h][0].to_4x4() for h in ("hand.R", "hand.L")}
        evs = [e for e in events if e["f"] == f and "prop" in e]
        for e in evs:
            if e["type"] == "grab":          # contact check: the palm reaches the grip
                VAL.contact(f, f"grab {e['prop']}", out[e["hand"]][1] - Vector((0, 0, 0.075)), PROPS[e["prop"]].grip_point(), tol=0.05)
        for pr in PROPS.values():
            pr.step(f, evs, hands, out["pelvis"][1], events)
            if not ANIMATIC:
                pr.key(f)
    # ---- numerical validation of this frame
    bones = nina.arm.data.bones
    tails = {n: out[n][1] + out[n][0] @ (Vector(bones[n].tail_local) - Vector(bones[n].head_local)) for n in LIMB}
    Rs_, ps_ = out["spine"]
    tw = {}
    for h in ("hand.R", "hand.L"):
        w = P[h]["wrist"]
        tw[h] = (Vector(w) if P[h].get("world") else ps_ + Rs_ @ (Vector(w) - REST["spine"]), 0.015)
    active = {a["act"] for a in acts if a["f0"] <= f <= a["f1"] + 2 and a["act"] not in ("face", "look", "torch")}
    VAL.frame(f, out, tails, L, P, tw, active)
    if not ANIMATIC:
        nina.key(out, f)
        nina.key_face(F, f)
        nina.key_torch(min(torch, 1.0), f, flare=max(1.0, torch))
    Rh, ph = out["head"]
    Rr, pr = out["hand.R"]
    lens_w = pr + Rr @ (LENS_REST - REST["hand.R"])
    prev_holder["lens"] = lens_w
    BEAM[f] = (lens_w.copy(), (Rr @ Vector((0, -1, 0))).normalized())   # flashlight beam (validator: glare)
    anchors[f] = {"nina.head": ph + Rh @ (HC - REST["head"]), "nina.chest": out["spine"][1] + out["spine"][0] @ Vector((0, 0, 0.12)),
                  "nina.root": L["root"].copy() + Vector((0, 0, 0.0)), "nina.pelvis": out["pelvis"][1].copy(), "nina.torch": lens_w,
                  "mouth": ph + Rh @ (HC + MOUTH_D * HR - REST["head"]), "plow": targets["plow"](f), "plow_lights": targets["plow_lights"](f),
                  "contact": getattr(perf, "_contact", None)}
    for k, v in MARKS.items():
        anchors[f][k] = Vector(v)
    anchors[f]["nina.handL"] = out["hand.L"][1].copy()         # (2026-12-04) POV / insert shots on his mittens
    anchors[f]["nina.switch"] = pr + Rr @ (GRIP_TOP_REST - REST["hand.R"])   # the torch's push-switch (extreme close-ups)
    anchors[f]["nina.handR"] = out["hand.R"][1].copy()
    face_log[f] = (F, torch)
    TRACK[f] = {n: (out[n][1].copy(), (out[n][1] + out[n][0] @ (Vector(nina.arm.data.bones[n].tail_local) - Vector(nina.arm.data.bones[n].head_local))))
                for n in ("pelvis", "spine", "neck", "head", "upper.R", "fore.R", "hand.R", "upper.L", "fore.L", "hand.L",
                          "thigh.R", "shin.R", "foot.R", "thigh.L", "shin.L", "foot.L")} if ANIMATIC else None
    TRACK[f] = TRACK[f] or {}
    if ANIMATIC:
        hcw = anchors[f]["nina.head"]
        TRACK[f]["nose"] = (hcw, hcw + Rh @ Vector((0, -0.32, 0)))
    TRACK[f]["_pz"] = out["pelvis"][1].z - Wd.height(out["pelvis"][1].x, out["pelvis"][1].y)
    TRACK[f]["_yaw"] = L["yaw"]
    PROPLOG[f] = {k: pr.pos.copy() for k, pr in PROPS.items()}
    TRACK[f]["_torch"] = torch
print(f"PERFORMANCE BAKED in {time.time() - T0:.1f}s, {len(events)} events")

def anchor(name, f):
    f = max(1, min(N, f))
    if isinstance(name, (list, tuple)):
        return Vector(name) if len(name) == 3 else Vector((name[0], name[1], Wd.height(name[0], name[1]) + 1.0))
    if isinstance(name, str) and name.startswith("mid:"):   # "mid:nina.chest:plow": halfway between two targets
        _a, _b = name[4:].split(":")
        return (anchor(_a, f) + anchor(_b, f)) * 0.5
    if name.endswith("_mid"):          # e.g. "head_torch_mid": halfway between nina.head and nina.torch
        return (anchors[f]["nina.head"] + anchors[f]["nina.torch"]) * 0.5
    return anchors[f][name].copy()

# torch events -> light level marks for sound
for f in range(2, N + 1):
    a, b = face_log[f - 1][1], face_log[f][1]
    if a < 0.3 <= b:
        events.append(dict(f=f, type="torch_on", who="nina"))
    if a >= 0.3 > b:
        events.append(dict(f=f, type="torch_off", who="nina"))

# ================================================================= fx: puffs, footprints, plow
puff_m = principled("puff", (0.95, 0.97, 1.0), 0.6, emit=(0.9, 0.95, 1.0), emit_s=0.3)
breath_m = None
if not ANIMATIC and SET == "blizzard":                # cold breath only in the snow
    breath_m = bpy.data.materials.new("breath"); breath_m.use_nodes = True
    nd, lk = breath_m.node_tree.nodes, breath_m.node_tree.links
    nd.remove(nd["Principled BSDF"])
    vol = nd.new("ShaderNodeVolumePrincipled"); vol.inputs["Color"].default_value = (0.95, 0.97, 1.0, 1)
    oi = nd.new("ShaderNodeObjectInfo")
    tc = nd.new("ShaderNodeTexCoord"); nz = nd.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
    lk.new(tc.outputs["Object"], nz.inputs["Vector"])
    gr = nd.new("ShaderNodeVectorMath"); gr.operation = "LENGTH"; lk.new(tc.outputs["Object"], gr.inputs[0])
    fall = nd.new("ShaderNodeMapRange"); fall.inputs["From Min"].default_value = 1.0; fall.inputs["From Max"].default_value = 0.2
    lk.new(gr.outputs["Value"], fall.inputs["Value"])
    m1 = nd.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; lk.new(fall.outputs[0], m1.inputs[0]); lk.new(nz.outputs["Fac"], m1.inputs[1])
    m2 = nd.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; lk.new(m1.outputs[0], m2.inputs[0]); lk.new(oi.outputs["Alpha"], m2.inputs[1])
    m3 = nd.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = 30.0
    lk.new(m2.outputs[0], m3.inputs[0]); lk.new(m3.outputs[0], vol.inputs["Density"])
    lk.new(vol.outputs[0], nd["Material Output"].inputs["Volume"])
rnd = random.Random(3)
_PUFF = []


def puff(name, f0, at, vel, life, r0, r1, mat=None, grav=0.2):
    if ANIMATIC:
        return
    v, fc = uv_sphere(1, 12, 8)
    v = [p * (1 + 0.25 * n1(p.x * 3 + p.y * 2, p.z * 4)) for p in v]
    ob = mesh_obj(name, v, fc, mat or puff_m, coll=C_SET)
    for f in range(max(1, f0 - 1), min(N, f0 + life) + 1):
        t = (f - f0) / life
        a = 0.0 if f < f0 else (1 - t) ** 1.5 * smooth(t / 0.15)
        dt = max(0, f - f0) / 30
        ob.location = Vector(at) + vel * dt + Vector((0, 0, -grav * dt * dt * 9.8 if grav > 0.5 else 0.2 * t * t))
        s = (r0 + (r1 - r0) * ease_out(t)) * (0.0 if f < f0 or f >= f0 + life else 1.0)
        ob.scale = (s, s, s)
        ob.color = (1, 1, 1, a)
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("scale", frame=f); ob.keyframe_insert("color", frame=f)


def burst(tag, f0, at, n, speed, size, up=0.8, life=(10, 20)):
    for i in range(n):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.1, up))).normalized()
        puff(f"{tag}{i}", f0, Vector(at) + d * 0.04, d * rnd.uniform(*speed) + Wd.WIND * 0.12, rnd.randint(*life), size[0], size[1],
             grav=0.9 if i % 2 else 0.2)


# footprints: a shadowed dent + a crumbly rim, appearing when the foot lifts off again (shown from the plant frame)
fp_m = principled("footprint", (0.50, 0.58, 0.80), 0.9)
for (f, pos, yaw, side, dep) in perf.legs.plants:
    if ANIMATIC or SET != "blizzard":                 # footprints in snow only
        break
    v, fc = uv_sphere(1, 14, 6, (0, 0, 0), (0.075, 0.14, 0.012), zmin=-1, zmax=0.0)
    ob = mesh_obj(f"print{f}{side}", v, fc, fp_m, coll=C_SET)
    ob.location = Vector((pos.x, pos.y, Wd.height(pos.x, pos.y) + 0.006))
    ob.rotation_euler = (0, 0, yaw)
    for k, s in ((max(1, f - 1), 0.0), (f, 1.0)):
        ob.scale = (s, s, s); ob.keyframe_insert("scale", frame=k)
for e in (events if SET == "blizzard" else []):     # snow bursts (kicks, steps, landings) in snow only
    p = Vector(e.get("pos", (0, 0, 0)))
    if e["type"] == "kick":
        burst(f"kick{e['f']}_", e["f"], p + Vector((0, 0, 0.05)), 5, (0.4, 1.0), (0.006, 0.022), up=1.2, life=(8, 14))
    elif e["type"] == "step" and e.get("style") in ("trudge", "back", "run", "land"):
        burst(f"step{e['f']}_", e["f"], p + Vector((0, 0, 0.03)), 4, (0.2, 0.6), (0.01, 0.035), up=0.5, life=(8, 14))
    elif e["type"] == "impact":
        burst(f"imp{e['f']}_", e["f"], p + Vector((0, 0, 0.1)), 26, (0.6, 2.0), (0.007, 0.032), up=1.3, life=(10, 22))
        if breath_m is not None:
            puff(f"impcloud{e['f']}", e["f"], p + Vector((0, 0, 0.15)), Wd.WIND * 0.08, 30, 0.12, 0.55, breath_m)
    elif e["type"] == "thud":
        burst(f"thud{e['f']}_{e['prop']}", e["f"], p, 12, (0.4, 1.2), (0.006, 0.024), up=1.0, life=(8, 16))
    elif e["type"] == "smack":
        c = anchors[e["f"]]["contact"] or anchors[e["f"]]["nina.torch"]
        burst(f"smack{e['f']}_", e["f"], c, 20, (0.6, 1.6), (0.006, 0.018), up=1.2, life=(9, 16))
# breath clouds every ~1.2 s from the mouth (not while the eyes are squeezed shut)
for f0 in range(8, N - 10, 36):
    if breath_m is None:
        break
    m = anchors[f0]["mouth"]
    th = TRACK[f0]["_yaw"]
    puff(f"breath{f0}", f0, m + fwd_of(th) * 0.06 + Vector((0, 0, -0.02)), Wd.WIND * 0.25 + fwd_of(th) * 0.4, 26, 0.03, 0.09, breath_m)

for f in (range(1, N + 1, 2) if tentwind is not None else []):
    tentwind.location = -Wd.WIND * f / 30 * 0.12 + Vector((0, 0, 0.3 * math.sin(f / 7)))
    tentwind.keyframe_insert("location", frame=f)
for f in ((1, N) if drift_off is not None else ()):
    drift_off.inputs[0].default_value = -f / 30 * 1.3
    drift_off.inputs[1].default_value = f / 30 * 0.35
    drift_off.inputs[0].keyframe_insert("default_value", frame=f)
    drift_off.inputs[1].keyframe_insert("default_value", frame=f)

# ================================================================= environment timeline (board "env"; reusable)
#   "fog":  [[t, mult], ...]   world fog density x mult (whiteout = 3-5)
#   "dawn": [[t, 0..1], ...]   night sky -> dawn sky, moonlight -> warm low sun
#   "bury_tent": [t0, t1]      a snow drift grows over the tent
ENV = board.get("env", {})
def env_at(keys, t, default):
    if not keys:
        return default
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return lerp(v0, v1, smooth((t - t0) / max(1e-6, t1 - t0)))
    return keys[-1][1]
if ENV and not ANIMATIC and "fog" in sc.world.node_tree.nodes:      # (2026-12-04) blizzard sky only: the kitchen has no fog
    wn = sc.world.node_tree.nodes
    fog = wn["fog"]
    ramp = [n_ for n_ in wn if n_.type == "VALTORGB"][0]
    night = [tuple(e.color) for e in ramp.color_ramp.elements]
    dawn_cols = [(*hexc("#f6a77c"), 1), (*hexc("#6f8fc4"), 1)]          # warm horizon, pale blue zenith
    moon_c0, moon_e0 = tuple(moon.data.color), moon.data.energy
    d0 = fog.inputs["Density"].default_value
    # (2026-12-04) the dawn sky: a second ramp mixed in by a keyed factor (keyframes on colour-ramp elements did not
    # reach the render: the v6 preview stayed black).
    wl = sc.world.node_tree.links
    dramp = wn.new("ShaderNodeValToRGB")
    for e, c, src in zip(dramp.color_ramp.elements, dawn_cols, ramp.color_ramp.elements):
        e.position, e.color = src.position, c
    wl.new(ramp.inputs[0].links[0].from_socket, dramp.inputs[0])
    mixn = wn.new("ShaderNodeMix"); mixn.data_type = "RGBA"
    bg_in = wn["Background"].inputs["Color"]
    wl.new(ramp.outputs[0], mixn.inputs[6]); wl.new(dramp.outputs[0], mixn.inputs[7]); wl.new(mixn.outputs[2], bg_in)
    for f in range(1, N + 1, 2):
        t = (f - 1) / FPS
        fog.inputs["Density"].default_value = d0 * env_at(ENV.get("fog"), t, 1.0)
        fog.inputs["Density"].keyframe_insert("default_value", frame=f)
        dw = env_at(ENV.get("dawn"), t, 0.0)
        mixn.inputs[0].default_value = dw
        mixn.inputs[0].keyframe_insert("default_value", frame=f)
        if ENV.get("dawn_glow"):           # (2026-12-04) the world fog is infinite: the sky is lit fog, so dawn warms the fog
            fog.inputs["Emission Color"].default_value = (*hexc("#ffb58a"), 1)
            fog.inputs["Emission Strength"].default_value = ENV["dawn_glow"] * dw * fog.inputs["Density"].default_value
            fog.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        moon.data.color = tuple(lerp(x, y, dw) for x, y in zip(moon_c0, (1.0, 0.78, 0.58)))
        moon.data.energy = moon_e0 * (1 + 1.6 * dw)
        moon.data.keyframe_insert("color", frame=f); moon.data.keyframe_insert("energy", frame=f)
if ENV.get("bury_tent"):
    bt0, bt1 = ENV["bury_tent"][:2]
    bsx, bsy, bsz = (ENV["bury_tent"][2] if len(ENV["bury_tent"]) > 2 else (1.0, 1.0, 1.0))   # optional drift size
    v_, f_ = uv_sphere(1, 40, 20, (0, 0, 0), zmin=0.0)
    v_ = [Vector((p_.x * 1.55 * bsx, p_.y * 1.35 * bsy, p_.z * 1.25 * bsz)) * (1 + 0.08 * n1(p_.x * 3 + p_.z, p_.y * 3)) for p_ in v_]
    mound = mesh_obj("tent_drift", v_, f_, Wd.snow_mat("drift_snow"), coll=C_SET)
    mound.location = Wd.TENT + Vector((0, 0, Wd.height(Wd.TENT.x, Wd.TENT.y) - 0.05))
    mound.rotation_euler = (0, 0, Wd.TENT_YAW)
    for f in range(1, N + 1):
        k = smooth(clamp(((f - 1) / FPS - bt0) / max(0.1, bt1 - bt0)))
        mound.scale = (0.75 + 0.25 * k, 0.75 + 0.25 * k, max(0.001, k))
        mound.keyframe_insert("scale", frame=f)
    # guy ropes + stakes vanish under the snow once the drift is most of the way up (no floating ropes)
    f_bur = fr(bt0 + 0.7 * (bt1 - bt0))
    for o in [o for o in C_SET.all_objects if o.name.startswith(("rope", "stake"))]:
        if o.name.startswith(("rope", "stake")):
            for hf, hv in ((1, False), (f_bur - 1, False), (f_bur, True)):
                o.hide_render = hv
                o.keyframe_insert("hide_render", frame=max(1, hf))

plow_on_logged = False
for f in (range(1, N + 1) if plow is not None else []):
    pos = plow_pos(f)
    _, on = plow_at((f - 1) / FPS)
    if on > 0.05 and not plow_on_logged:
        events.append(dict(f=f, type="plow_on", who="plow", pos=tuple(pos)))
        plow_on_logged = True
    if ANIMATIC:
        continue
    plow.location = pos
    plow.rotation_euler = (0, 0, plow_yaw(f))       # = the road heading unless the board steers it (4th plow key)
    plow.keyframe_insert("location", frame=f); plow.keyframe_insert("rotation_euler", frame=f)
    hk = env_at(ENV.get("headlights"), (f - 1) / FPS, 1.0)   # (2026-12-04) env.headlights [[t, x]] brightness
    for h in headlights:
        h.data.energy = 25000 * board.get("headlight", 1.0) * on * hk   # board "headlight": glare control (default = v1)
        h.data.keyframe_insert("energy", frame=f)
    glass = bpy.data.materials["plow_glass"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    glass.default_value = (0.12 if PLOW_PARTS else 1.5) * on; glass.keyframe_insert("default_value", frame=f)
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = board.get("headlamp_glow", 28) * on * hk
    plow_fill.data.energy = 900 * board.get("plow_fill", 1.0) * on * hk; plow_fill.data.keyframe_insert("energy", frame=f)
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    bon = smooth((on - 0.3) / 0.4)
    beacon.data.energy = 16000 * bon; beacon.data.keyframe_insert("energy", frame=f)
    beacon.rotation_euler = (math.radians(-80), 0, f / 30 * 2 * math.pi * 1.1); beacon.keyframe_insert("rotation_euler", frame=f)
    bs = beacon_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bs.default_value = 80 * bon * (0.55 + 0.45 * max(0, math.cos(f / 30 * 2 * math.pi * 1.1))); bs.keyframe_insert("default_value", frame=f)

# ================================================================= (2026-12-04) visual-storytelling systems, all opt-in by board keys
#   env.tent_shake [[t, amp]]   fabric flutter x amp + whole-tent shudder + lamp flicker
#   env.tent_snow  [[t, 0..1]]  snow builds up on the fabric (shader)
#   env.tent_collapse [t0, t1]  ridge gives way, poles bow, lantern goes out (stays down: persistent damage)
#   env.sun [[t, 0..1]], env.sun_dir [x, y], env.exposure [[t, ev offset]]   sunrise + exposure control
#   board.planted {"hide_from": "plant"|t}  the torch stays where it was planted until a 'pick' event
#   board.plow_window [t_open, t_close], board.driver {...}   detailed plow driver scene
def env_curve(keys, t, default):
    if not keys:
        return default
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return lerp(v0, v1, smooth((t - t0) / max(1e-6, t1 - t0)))
    return keys[-1][1]


_E = board.get("env", {})
_tent_objs = ([tent] + [o for o in (bpy.data.objects.get("tentflap"),) if o] + [o for o in C_SET.all_objects if o.name.startswith("tent_pole")]) if tent else []
_lamp = bpy.data.objects.get("tent_lamp")
_lant = bpy.data.materials.get("lantern")
if _E.get("tent_shake") and not ANIMATIC:
    base = {o.name: o.location.copy() for o in _tent_objs}
    mods = [(o.modifiers["wind"], o.modifiers["wind"].strength) for o in _tent_objs if "wind" in o.modifiers]
    e0 = _lamp.data.energy if _lamp else 0
    for f in range(1, N + 1):
        amp = env_curve(_E["tent_shake"], (f - 1) / FPS, 1.0)
        for m, s0 in mods:
            m.strength = s0 * amp
            m.keyframe_insert("strength", frame=f)
        j = Vector((n1(f * 0.7, 31), n1(f * 0.7, 32), 0.3 * n1(f * 0.9, 33))) * 0.012 * max(0.0, amp - 1)
        for o in _tent_objs:
            o.location = base[o.name] + j
            o.keyframe_insert("location", frame=f)
        if _lamp:
            _lamp.data.energy = e0 * (1 + 0.18 * max(0.0, amp - 1) * n1(f * 0.8, 34))
            _lamp.data.keyframe_insert("energy", frame=f)
if _E.get("tent_snow") and not ANIMATIC:
    mr = [n_ for n_ in bpy.data.materials["tent_out"].node_tree.nodes if n_.type == "MAP_RANGE"]
    if mr:
        a0, b0 = mr[0].inputs["From Min"].default_value, mr[0].inputs["From Max"].default_value
        for f in range(1, N + 1, 3):
            k = env_curve(_E["tent_snow"], (f - 1) / FPS, 0.0)
            mr[0].inputs["From Min"].default_value = a0 - 1.1 * k
            mr[0].inputs["From Max"].default_value = b0 - 1.1 * k
            mr[0].inputs["From Min"].keyframe_insert("default_value", frame=f)
            mr[0].inputs["From Max"].keyframe_insert("default_value", frame=f)
if _E.get("tent_collapse"):
    c0, c1 = _E["tent_collapse"][:2]
    fc0, fc1 = fr(c0), fr(c1)
    events.append(dict(f=fc0 + round(0.55 * (fc1 - fc0)), type="collapse", who="tent", pos=tuple(Wd.TENT)))
    if not ANIMATIC:
        for f in range(1, N + 1):
            u = clamp((f - fc0) / max(1, fc1 - fc0))
            k = (u ** 2.2) if u < 0.8 else 1.0 + 0.06 * math.sin((u - 0.8) / 0.2 * math.pi) * (1 - u) * 5   # holds, gives way, settles
            for o in TENT_COLLAPSE:
                kb = o.data.shape_keys.key_blocks["collapse"]
                kb.value = min(1.05, k) if f >= fc0 else 0.0
                kb.keyframe_insert("value", frame=f)
            if f >= fc0:                                   # the lantern is crushed under the snow and goes out
                if _lamp:
                    _lamp.data.energy = 55 * (1 - smooth(u)); _lamp.data.keyframe_insert("energy", frame=f)
                if _lant:
                    es = _lant.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                    es.default_value = 40 * (1 - smooth(u)); es.keyframe_insert("default_value", frame=f)

# ---- the planted torch: stays upright in the snow from the plant event until a 'pick' event
PLANT = None
if board.get("planted"):
    _pl = sorted(e["f"] for e in events if e["type"] == "plant")
    if _pl:
        fp = _pl[0]
        _pk = sorted(e["f"] for e in events if e["type"] == "pick" and e["f"] > fp)
        fq = _pk[0] if _pk else N + 1
        lens_p, beam_d = BEAM[fp][0].copy(), BEAM[fp][1].copy()
        PLANT = (fp, fq, lens_p, beam_d)
        for f in range(fp, min(N, fq - 1) + 1):           # cameras + validator follow the planted torch
            anchors[f]["nina.torch"] = lens_p.copy()
            BEAM[f] = (lens_p.copy(), beam_d.copy())
        if not ANIMATIC:
            sc.frame_set(fp)
            dg = bpy.context.evaluated_depsgraph_get()
            held = [o for o in C_CHR.objects if o.name.startswith("torch_") and o.type == "MESH"]
            for o in held:
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
                cp = bpy.data.objects.new("planted_" + o.name, me); C_SET.objects.link(cp)
                cp.matrix_world = o.matrix_world.copy()
                for hf, hv in ((1, True), (fp - 1, True), (fp, False), (fq - 1, False), (fq, True)):
                    if 1 <= hf <= N:
                        cp.hide_render = hv; cp.keyframe_insert("hide_render", frame=hf)
                for hf, hv in ((1, False), (fp - 1, False), (fp, True), (fq - 1, True), (fq, False)):
                    if 1 <= hf <= N:
                        o.hide_render = hv; o.keyframe_insert("hide_render", frame=hf)
            ld = bpy.data.lights.new("planted_spot", "SPOT"); ld.energy = 0; ld.color = nina.spot.data.color
            ld.spot_size = nina.spot.data.spot_size; ld.spot_blend = nina.spot.data.spot_blend; ld.shadow_soft_size = 0.012
            ps_ = bpy.data.objects.new("planted_spot", ld); C_SET.objects.link(ps_)
            ps_.matrix_world = Matrix.Translation(lens_p + beam_d * 0.01) @ beam_d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
            lg = bpy.data.lights.new("planted_glow", "POINT"); lg.energy = 0; lg.color = (1.0, 0.85, 0.65); lg.shadow_soft_size = 0.05
            pg = bpy.data.objects.new("planted_glow", lg); C_SET.objects.link(pg); pg.location = lens_p + beam_d * 0.05
            for f in range(max(1, fp - 1), min(N, fq) + 1):
                lv = face_log[f][1]
                inside = fp <= f < fq
                ld.energy = 1100 * min(lv, 1.0) * max(1.0, lv) * inside; ld.keyframe_insert("energy", frame=f)
                fg = board["planted"].get("flash_glow", 3.0) if lv > 1.01 else 3.0        # (2026-12-04) flashes: much brighter
                lg.energy = 6 * lv * inside * fg; lg.keyframe_insert("energy", frame=f)   # flashes light up the snow round it
                if inside:
                    nina.spot.data.energy = 0; nina.spot.data.keyframe_insert("energy", frame=f)
                    nina.glow.data.energy = 0; nina.glow.data.keyframe_insert("energy", frame=f)
            # packed snow round its base (appears as he pats it down): persistent
            pats = sorted(e["f"] for e in events if e["type"] == "pat" and fp <= e["f"] < fq)
            v_, f_ = uv_sphere(1, 20, 8, (0, 0, 0), zmin=0.0)
            v_ = [Vector((p_.x * 0.13, p_.y * 0.13, p_.z * 0.09)) * (1 + 0.15 * n1(p_.x * 5, p_.y * 5)) for p_ in v_]
            mnd = mesh_obj("torch_mound", v_, f_, Wd.snow_mat("mound_snow"), coll=C_SET)
            base_p = lens_p - beam_d * 0.24
            mnd.location = Vector((base_p.x, base_p.y, Wd.height(base_p.x, base_p.y) - 0.02))
            pa, pb = (pats[0], pats[-1]) if pats else (fp, fp + 6)
            for f in (1, pa - 1, pa, pb):
                k = 0.0 if f < pa else smooth(clamp((f - pa + 1) / max(1, pb - pa + 1)))
                mnd.scale = (max(0.001, k),) * 3; mnd.keyframe_insert("scale", frame=max(1, f))

# ---- the torch's push-switch follows every click
if getattr(nina, "switch", None) is not None:
    nina.key_switch(0.0, 1)
    for e in [e for e in events if e["type"] == "click"]:
        for df, v in ((-1, 0.0), (0, 1.0), (3, 1.0), (5, 0.0)):
            if 1 <= e["f"] + df <= N:
                nina.key_switch(v, e["f"] + df)

# ---- fx for the new actions: digging throws snow aside, pats, the tent collapse, the plow blade
for e in [e for e in events if e["type"] in ("dig", "pat", "collapse")]:
    if e["type"] == "dig":
        p0 = Vector(e["pos"]) + Vector((0, 0, 0.05))
        burst(f"dig{e['f']}_", e["f"], p0, 9, (0.6, 1.4), (0.01, 0.03), up=1.4, life=(10, 18))
    elif e["type"] == "pat":
        burst(f"pat{e['f']}_", e["f"], Vector(e["pos"]), 5, (0.3, 0.7), (0.006, 0.016), up=0.6, life=(6, 12))
    else:
        for i_ in range(8):
            a_ = i_ / 8 * 2 * math.pi
            c_ = Wd.TENT + Vector((math.cos(a_) * 1.0, math.sin(a_) * 0.8, 0.6))
            burst(f"col{i_}_", e["f"] + i_ % 3, c_, 4, (0.8, 2.0), (0.03, 0.08), up=1.0, life=(14, 24))

if PLOW_PARTS:
    wheels, susp = PLOW_PARTS["wheels"], PLOW_PARTS["susp"]
    travelled, pitch, pv_, prev_speed, moving = 0.0, 0.0, 0.0, 0.0, False
    yaw_prev = plow_yaw(1)
    ridge_m = Wd.snow_mat("ridge_snow")
    ridge_done = set()
    for f in range(1, N + 1):
        p_now, p_prev = plow_pos(f), plow_pos(max(1, f - 1))
        step = (p_now - p_prev).length
        travelled += step
        speed = step
        acc = speed - prev_speed
        prev_speed = speed
        _, on = plow_at((f - 1) / FPS)
        if speed > 0.03:
            moving = True
        elif moving and speed < 0.004:
            moving = False
            events.append(dict(f=f, type="brake", who="plow", pos=tuple(p_now)))
        if ANIMATIC:
            continue
        for pvt, R in wheels:
            pvt.rotation_euler = (travelled / R, 0, 0)
            pvt.keyframe_insert("rotation_euler", frame=f)
        # springs: nose dips under braking and rebounds; engine shiver when running
        pv_ += (-acc * 3.2 - pitch) * 0.22
        pv_ *= 0.72
        pitch += pv_
        bob = 0.006 * math.sin(f * 1.3) * clamp(speed / 0.2) + 0.0018 * math.sin(f * 2.7) * (on > 0.05)
        susp.rotation_euler = (clamp(pitch, -0.06, 0.06), 0.004 * math.sin(f * 0.9) * clamp(speed / 0.2), 0)
        susp.location = (0, 0, bob)
        susp.keyframe_insert("rotation_euler", frame=f); susp.keyframe_insert("location", frame=f)
        xf = plow_xf(f)
        Rw = xf.to_3x3()
        # the blade throws snow off both ends while it moves
        if speed > 0.03 and f % 3 == 0:
            for sd in (-1, 1):
                at = xf @ Vector((sd * 1.85, -3.25, 0.35))
                vel = Rw @ Vector((sd * 1.6, -0.6, 1.1)) * (0.6 + speed * 6)
                for k_ in range(3):
                    jit = Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 0.4)))
                    puff(f"spray{f}_{sd}_{k_}", f, at + jit * 0.3, vel + jit, rnd.randint(12, 20), 0.05, 0.22, grav=0.9)
        # persistent ridges of plowed snow along both sides of its path (appear as the blade passes)
        if speed > 0.03:
            seg = int(travelled / 0.9)
            if seg not in ridge_done:
                ridge_done.add(seg)
                for sd in (-1, 1):
                    at = xf @ Vector((sd * 2.05, -2.9, 0.0))
                    v_, f_ = uv_sphere(1, 12, 6, (0, 0, 0), zmin=0.0)
                    v_ = [Rw @ Vector((p_.x * 0.38, p_.y * 0.6, p_.z * 0.3)) * (1 + 0.12 * n1(p_.x * 4 + seg, p_.y * 4)) for p_ in v_]
                    rg = mesh_obj(f"ridge{seg}_{sd}", v_, f_, ridge_m, coll=C_SET)
                    rg.location = Vector((at.x, at.y, Wd.height(at.x, at.y) - 0.05))
                    for hf, sv in ((1, 0.001), (f - 1, 0.001), (f + 4, 1.0)):
                        rg.scale = (sv, sv, sv); rg.keyframe_insert("scale", frame=max(1, hf))
    # driver window
    pw = board.get("plow_window")
    if pw:
        fw0, fw1 = fr(pw[0]), fr(pw[1]) if len(pw) > 1 else N + 10
        events.append(dict(f=fw0, type="window", who="plow"))
        if not ANIMATIC:
            win, drop = PLOW_PARTS["window"], PLOW_PARTS["window_drop"]
            for f in sorted({1, fw0 - 1, fw0 + 12, fw1, fw1 + 12} & set(range(1, N + 1))):
                k = 0.0 if f < fw0 else (smooth(clamp((f - fw0) / 12)) if f < fw1 else 1 - smooth(clamp((f - fw1) / 12)))
                win.location = (0, 0, -drop * k); win.keyframe_insert("location", frame=f)
    # cab light: the driver reads as a person at night
    cl = bpy.data.lights.new("cab_light", "POINT"); cl.energy = 0; cl.color = (1.0, 0.82, 0.6); cl.shadow_soft_size = 0.2
    cab = bpy.data.objects.new("cab_light", cl); C_SET.objects.link(cab); cab.parent = PLOW_PARTS["susp"]; cab.location = (-0.2, -0.2, 2.45)
    for f in range(1, N + 1, 3):
        _, on = plow_at((f - 1) / FPS)
        cl.energy = board.get("cab_light", 18) * on; cl.keyframe_insert("energy", frame=f)
    # steering wheel
    if not ANIMATIC:
        v_, f_, _ = Wd.loft([(Vector((0.17 * math.cos(a_), 0, 0.17 * math.sin(a_))), 0.016) for a_ in
                             [i_ / 24 * 2 * math.pi for i_ in range(25)]], seg=8)
        sw = mesh_obj("plow_steer", v_, f_, bpy.data.materials["plow_dark"], coll=C_SET)
        sw.parent = PLOW_PARTS["susp"]; sw.location = DRV_SEAT + Vector((0, -0.42, 0.42)); sw.rotation_euler = (math.radians(-35), 0, 0)

# ---- the second character: the plow driver (a seated performance driven by the board, rides with the truck)
if DRV and PLOW_PARTS:
    from director.motion import face_of, blend_face, blend_hand, BODY_ACTS as _BA
    from sk.pose import base_pose
    C_DRV = bpy.data.collections.new("driver"); sc.collection.children.link(C_DRV)
    drv = Nina(C_DRV, DRV.get("style", "nina"), DRV.get("outfit"))
    for o in C_DRV.objects:
        if o.name.startswith("torch"):
            o.hide_render = True
    dacts = [{"act": d[0], "f0": fr(d[1]), "f1": fr(d[2] if d[2] is not None else d[1]), "p": dict(d[3] if len(d) > 3 else {})}
             for d in DRV.get("do", [])]
    faces_ = sorted([a for a in dacts if a["act"] == "face"], key=lambda a: a["f0"])
    looks_ = sorted([a for a in dacts if a["act"] == "look"], key=lambda a: a["f0"])
    leans_ = [a for a in dacts if a["act"] == "lean"]
    gest_ = [a for a in dacts if a["act"] in _BA]
    dchains = {"pony": Chain(3, None, stiff=0.06, damp=0.92, drag=0.35, grav=0.8),
               "scarfA": Chain(4, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
               "scarfB": Chain(3, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
               "pom": Chain(1, None, stiff=0.35, damp=0.85, drag=0.15, grav=0.4)}
    wheel_hand = {"hand.R": {"wrist": Vector((-0.17, -0.40, 1.02)), "fwd": Vector((0, 0, 1)), "pole": Vector((-0.6, 0.6, -0.4))},
                  "hand.L": {"wrist": Vector((0.17, -0.40, 1.02)), "fwd": Vector((0, 0, 1)), "pole": Vector((0.6, 0.6, -0.4))}}
    hy, hp = 0.0, 0.0
    Fprev = None
    for f in range(1, N + 1):
        xf = plow_xf(f)
        yaw = plow_yaw(f)
        lean = 0.0
        for a in leans_:
            if f >= a["f0"]:
                u = clamp((f - a["f0"]) / max(1, a["f1"] - a["f0"]))
                lean = lerp(lean, a["p"].get("amount", 1.0), smooth(u))
        seat_w = xf @ (DRV_SEAT + Vector((0.12 * lean, 0, 0)))           # slides toward the window
        Ry = Matrix.Rotation(yaw, 3, "Z")
        P = base_pose(seat_w - Ry @ REST["pelvis"], yaw)
        for s_, x_ in (("R", -0.12), ("L", 0.12)):
            P[f"foot.{s_}"] = {"pos": xf @ (DRV_SEAT + Vector((x_, -0.55, -0.42))), "knee": Ry @ Vector((0, -1, 0.9)), "yaw": yaw}
        # look: head + spine turn to the target (eased), toward the window when leaning
        tgt = None
        for a in looks_:
            if f >= a["f0"]:
                tgt = a["p"].get("at")
        ty_, tp_ = 0.0, 0.0
        if tgt is not None:
            hw = xf @ (DRV_SEAT + Vector((0, 0, 0.78)))
            tw = anchor(tgt, f) if isinstance(tgt, str) and tgt in anchors[f] else (targets[tgt](f) if isinstance(tgt, str) else Vector(tgt))
            d = Ry.transposed() @ (tw - hw)
            ty_ = clamp(math.atan2(d.x, -d.y), -1.5, 1.5)
            tp_ = clamp(-math.atan2(d.z, math.hypot(d.x, d.y)), -0.5, 0.5)
        hy += (ty_ - hy) * 0.2
        hp += (tp_ - hp) * 0.2
        P["spine"] = (0.04, 0.14 * lean, 0.30 * hy)
        P["neck"] = (0.5 * hp, 0, 0.32 * hy)
        P["head"] = (0.5 * hp, 0, 0.38 * hy)
        P["pelvis_rot"] = (0, 0, 0.12 * hy)
        # hands: on the wheel unless a gesture (library action) takes one
        hands = {k: dict(v) for k, v in wheel_hand.items()}
        ctx = {"target": lambda t: anchor(t, f) if isinstance(t, str) else Vector(t), "holding": False, "swing": 0.0,
               "chest_dir": lambda t: Vector((0, -1, 0))}
        for a in gest_:
            if a["f0"] - 6 <= f <= a["f1"] + 8:
                part = _BA[a["act"]](min(max(f, a["f0"]), a["f1"]), a, ctx)
                w = smooth(clamp((f - a["f0"] + 6) / 6)) * (1 - smooth(clamp((f - a["f1"]) / 8)))
                for k, v in part.items():
                    if k in hands and "world_target" not in v:
                        hands[k] = blend_hand(hands[k], v, w)
                    elif k in ("spine", "neck", "head") and w > 0:
                        P[k] = tuple(x + w * y for x, y in zip(P[k], v))
        P.update(hands)
        # face
        cur = None
        for a in faces_:
            if f >= a["f0"]:
                cur = a
        F = face_of(cur["p"]["face"] if cur else "neutral", f)
        if Fprev is not None and cur is not None and f - cur["f0"] < 7:
            F = blend_face(Fprev, F, smooth((f - cur["f0"] + 1) / 7))
        Fprev = F if cur is None or f - cur["f0"] >= 6 else Fprev
        if F.get("head"):
            P["head"] = tuple(x + y for x, y in zip(P["head"], F["head"]))
        out_d = drv.solve(dict(P, chains={}))
        pts = {}
        for cname, ch in dchains.items():
            st_, ln_, dr_, _ = drv.chain_anchor(out_d, cname)
            if ch.lens is None or ch.p is None:
                ch.lens = ln_
            pts[cname] = ch.step(st_, dr_, Wd.WIND * 0.15 * (0.4 + 0.6 * lean), 1 / 30)
        P["chains"] = pts
        out_d = drv.solve(P)
        anchors[f]["driver"] = out_d["head"][1] + out_d["head"][0] @ (HC - REST["head"])
        anchors[f]["driver.hand"] = out_d["hand.R"][1].copy()
        anchors[f]["driver.elbow"] = out_d["fore.R"][1].copy()            # (2026-12-04) the arm can block the camera
        anchors[f]["driver.shoulder"] = out_d["upper.R"][1].copy()
        if not ANIMATIC:
            drv.key(out_d, f)
            drv.key_face(F, f)
    print("DRIVER BAKED")

# ---- dawn: a real sunrise (sun disc rises, warm low sun takes over from the moon, exposure keeps the snow readable)
if _E.get("sun") and not ANIMATIC:
    sd_ = Vector((*_E.get("sun_dir", [-1.0, 0.3]), 0)).normalized()
    disc, disc_m = Wd.sun_disc(C_SET)
    disc.scale = (_E.get("sun_size", 0.3),) * 3
    sun_l = light("dawn_sun", "SUN", 0.0, hexc("#ffb37a"), angle=math.radians(2))
    es = disc_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f in range(1, N + 1, 2):
        k = env_curve(_E["sun"], (f - 1) / FPS, 0.0)
        el = math.radians(lerp(-3.0, 6.0, k))
        disc.location = sd_ * 45 * math.cos(el) + Vector((0, 0, 45 * math.sin(el)))
        disc.keyframe_insert("location", frame=f)
        es.default_value = 30 * smooth(clamp(k / 0.3)); es.keyframe_insert("default_value", frame=f)
        sun_l.data.energy = _E.get("sun_energy", 2.2) * k; sun_l.data.keyframe_insert("energy", frame=f)
        sun_l.rotation_euler = Vector((-sd_.x, -sd_.y, -math.sin(el) - 0.08)).to_track_quat("-Z", "Y").to_euler()
        sun_l.keyframe_insert("rotation_euler", frame=f)
        if _E.get("moon_fade"):
            moon.data.energy = 2.4 * (1 - 0.65 * k)
            moon.data.keyframe_insert("energy", frame=f)
if _E.get("exposure") and not ANIMATIC:
    ev0 = float(arg("--exposure", "1.25"))
    for f in range(1, N + 1, 2):
        sc.view_settings.exposure = ev0 + env_curve(_E["exposure"], (f - 1) / FPS, 0.0)
        sc.view_settings.keyframe_insert("exposure", frame=f)

# ---- (2026-12-04, additions) colour + lighting direction, all opt-in board keys (boards without them are unchanged)
#   "palette": {material name: "#hex"}         set a material's base colour (stronger prop/set colour separation)
#   "light_keys": {light object: [[t, energy x, "#hex" optional], ...]}   key an existing light over time
#   "add_lights": [{"name", "type": POINT|AREA|SPOT, "at": [x,y,z], "aim": [x,y,z], "energy", "color", "size",
#                   "parent": object name, "keys": [[t, energy x], ...]}]   extra practical / mood lights
for mn, hx in board.get("palette", {}).items():
    mt = bpy.data.materials.get(mn)
    bs = mt and mt.node_tree and mt.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*hexc(hx), 1.0)
    else:
        print(f"WARN palette: no material {mn}")


def _lkeys(keys, t):
    """-> (energy multiplier, colour or None) at time t; keys [[t, mult, "#hex" optional], ...]"""
    col = lambda k_: hexc(k_[2]) if len(k_) > 2 else None
    if t <= keys[0][0]:
        return keys[0][1], col(keys[0])
    for a_, b_ in zip(keys, keys[1:]):
        if a_[0] <= t <= b_[0]:
            k_ = smooth((t - a_[0]) / max(1e-6, b_[0] - a_[0]))
            ca, cb = col(a_), col(b_)
            cb = cb or ca
            c_ = tuple(lerp(x, y, k_) for x, y in zip(ca, cb)) if ca is not None else None
            return lerp(a_[1], b_[1], k_), c_
    return keys[-1][1], col(keys[-1])


_LK = dict(board.get("light_keys", {}))
for al in board.get("add_lights", []):
    ld_ = bpy.data.lights.new(al["name"], al.get("type", "POINT"))
    ld_.energy = al.get("energy", 50); ld_.color = hexc(al.get("color", "#ffffff"))
    if hasattr(ld_, "size") and "size" in al:
        ld_.size = al["size"]
    if al.get("type") == "SPOT":
        ld_.spot_size = math.radians(al.get("cone", 50)); ld_.spot_blend = 0.6
    ob_ = bpy.data.objects.new(al["name"], ld_); C_SET.objects.link(ob_)
    ob_.location = Vector(al["at"])
    if al.get("aim"):
        ob_.rotation_euler = (Vector(al["aim"]) - Vector(al["at"])).to_track_quat("-Z", "Y").to_euler()
    if al.get("parent") and bpy.data.objects.get(al["parent"]):
        par = bpy.data.objects[al["parent"]]
        ob_.parent = par; ob_.matrix_parent_inverse = par.matrix_world.inverted()
    if al.get("keys"):
        _LK[al["name"]] = al["keys"]
if not ANIMATIC:
    for ln, keys in _LK.items():
        lo = bpy.data.objects.get(ln)
        if not lo or lo.type != "LIGHT":
            print(f"WARN light_keys: no light {ln}"); continue
        e0 = lo.data.energy
        for f in range(1, N + 1):
            em, col = _lkeys(keys, (f - 1) / FPS)
            lo.data.energy = e0 * em
            lo.data.keyframe_insert("energy", frame=f)
            if col is not None:
                lo.data.color = col
                lo.data.keyframe_insert("color", frame=f)


# ================================================================= (2026-12-04) kitchen systems: clock, zero gravity, floating extras
#   board "clock": [[t, "08:14:00"], ...]   seven-segment oven clock (frame exact)
#   board "zerog": see director/zerog.py     every kitchen/street prop is a rigid body; + "flakes": n, "milk": true
#   board "extras": [{"id": "neighbour", "style": "nina", "body": sim body id, "act": "flail", "hold": prop id}]
ZG_OUT = {}
if KS is not None:
    from director.zerog import ZeroG
    if board.get("clock"):
        for i_, (t_, txt) in enumerate(board["clock"]):
            if not ANIMATIC:
                KS["clock"].show(txt, fr(t_))
            if i_:
                events.append(dict(f=fr(t_), type="tick", who="clock"))
    ZS = board.get("zerog")
    if ZS:
        bodies, objs = {}, {}
        for pid, ob in KS["props"].items():
            dz = KS["dz"].get(pid, 0.0)
            q = ob.rotation_euler.to_quaternion()
            bodies[pid] = (ob.location + Vector((0, 0, dz)), KS["sizes"][pid], q)
            objs[pid] = (ob, dz)
            ZS.setdefault("bodies", {}).setdefault(pid, {})
            ZS["bodies"][pid].setdefault("region", KS["regions"].get(pid, "room"))
        ZS["bodies"].setdefault("table", {})["surface"] = True
        ZS["bodies"]["table"].setdefault("mass", 12)
        # cornflakes in the bowl + the milk inside it (both float out when gravity goes)
        bowl_c = bodies["bowl"][0]
        rflake = random.Random(11)
        flake_m = principled("flake", hexc("#e7a93b"), 0.6)
        for i in range(ZS.get("flakes", 36)):
            a_, r_ = rflake.uniform(0, 2 * math.pi), rflake.uniform(0, 0.055)
            c = bowl_c + Vector((math.cos(a_) * r_, math.sin(a_) * r_, 0.012 + rflake.uniform(0, 0.02)))
            fid = f"flake{i}"
            q = Euler((rflake.uniform(-0.5, 0.5), rflake.uniform(-0.5, 0.5), rflake.uniform(0, 6))).to_quaternion()
            FS = ZS.get("flake_scale", 1.0)              # (2026-12-04) gravity_rework: 2.2 = readable on a phone
            bodies[fid] = (c, (0.011 * FS, 0.009 * FS, 0.0025 * FS), q)
            ZS["bodies"].setdefault(fid, {"particle": True, "mass": 0.01, "rest": "free",
                                          "float": {"v": [rflake.uniform(-0.05, 0.05), rflake.uniform(-0.05, 0.05),
                                                          rflake.uniform(0.08, 0.32) * ZS.get("flakes_v", 1.0)],
                                                    "w": [rflake.uniform(-4, 4), rflake.uniform(-4, 4), rflake.uniform(-3, 3)],
                                                    "at": ZS.get("flakes_at")}})
            if not ANIMATIC:
                v_, f_ = uv_sphere(1, 8, 4, (0, 0, 0), (0.011 * FS, 0.009 * FS, 0.0025 * FS))
                v_ = [p_ * (1 + 0.25 * n1(p_.x * 90 + i, p_.y * 90)) for p_ in v_]
                objs[fid] = (mesh_obj(fid, v_, f_, flake_m, coll=C_SET), 0.0)
        if ZS.get("milk", True):
            bodies["milkblob"] = (bowl_c + Vector((0, 0, 0.01)), (0.045, 0.045, 0.02), Quaternion())
            ZS["bodies"].setdefault("milkblob", {"particle": True, "mass": 0.2, "rest": "free",
                                                 "float": {"v": [0.0, 0.02, 0.12], "w": [0.4, 0.2, 0.3], "at": ZS.get("milk_at")}})
            if not ANIMATIC:
                v_, f_ = uv_sphere(1, 20, 12, (0, 0, 0), (0.05, 0.05, 0.022))
                mb = mesh_obj("milkblob", v_, f_, principled("milk_liquid", hexc("#fbfbf6"), 0.15, sss=0.6, sss_r=(1, 0.95, 0.85), coat=0.5), coll=C_SET)
                objs["milkblob"] = (mb, 0.0)
        # (2026-12-04) loose milk droplets ("milk_drops": n): wobbling spheres that leave the bowl with the flakes
        rdrop = random.Random(17)
        drop_m = None
        for i in range(ZS.get("milk_drops", 0)):
            did = f"milkdrop{i}"
            r_ = rdrop.uniform(0.014, 0.03)
            c = bowl_c + Vector((rdrop.uniform(-0.05, 0.05), rdrop.uniform(-0.05, 0.05), 0.02))
            bodies[did] = (c, (r_, r_, r_), Quaternion())
            ZS["bodies"].setdefault(did, {"particle": True, "mass": 0.01, "rest": "free",
                                          "float": {"v": [rdrop.uniform(-0.08, 0.08), rdrop.uniform(-0.08, 0.08), rdrop.uniform(0.1, 0.3)],
                                                    "w": [0, 0, 0], "at": ZS.get("milk_at")}})
            if not ANIMATIC:
                if drop_m is None:
                    drop_m = principled("milk_drop", hexc("#fbfbf6"), 0.15, sss=0.6, sss_r=(1, 0.95, 0.85), coat=0.5)
                v_, f_ = uv_sphere(1, 12, 8, (0, 0, 0), (r_, r_, r_))
                objs[did] = (mesh_obj(did, v_, f_, drop_m, coll=C_SET), 0.0)
        # extras ride a simulated body (the neighbour floating down the street)
        for ex in board.get("extras", []):
            bodies[ex["body"]] = (Vector(ex["at"]), (0.3, 0.3, 0.8), Quaternion())
            ZS["bodies"].setdefault(ex["body"], {})
            ZS["bodies"][ex["body"]].setdefault("region", ex.get("region", "street"))
            ZS["bodies"][ex["body"]].setdefault("mass", 70)
        sim = ZeroG(ZS, bodies, N, FPS, KS["bounds"], lambda name, f: anchor(name, f))
        ZG_OUT = sim.run()
        if ANIMATIC:                                   # QC dump: world positions of every non-particle body
            json.dump({pid: [[f, *[round(x, 3) for x in ZG_OUT[pid][f][0]], *[round(x, 4) for x in ZG_OUT[pid][f][1]]]
                             for f in range(1, N + 1, 3)]
                       for pid in ZG_OUT if not ZS["bodies"].get(pid, {}).get("particle")},
                      open(os.path.join(OUT, "zerog.json"), "w"))
        events += sim.events
        for f in range(1, N + 1):
            PROPLOG.setdefault(f, {})
            for pid in ("bowl", "spoon", "cushion", "table", "box", "car"):
                if pid in ZG_OUT:
                    PROPLOG[f][pid] = ZG_OUT[pid][f][0].copy()
            for pid in ZG_OUT:
                anchors[f]["zg:" + pid] = ZG_OUT[pid][f][0].copy()
        ZG_OB = {ob.name: (pid, dz) for pid, (ob, dz) in objs.items()}      # (2026-12-04) the validator sees them move
        if not ANIMATIC:
            for pid, (ob, dz) in objs.items():
                ob.rotation_mode = "QUATERNION"
                for f in range(1, N + 1):
                    c, q = ZG_OUT[pid][f]
                    ob.location = c - q.to_matrix() @ Vector((0, 0, dz))
                    ob.rotation_quaternion = q
                    ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_quaternion", frame=f)
            # milk: a flat pool in the bowl until it lifts, wobbles while floating, a puddle once it lands
            if "milkblob" in objs:
                mb = objs["milkblob"][0]
                land = [e["f"] for e in sim.events if e["type"] == "crash" and e["who"] == "milkblob"]
                splat = [e["f"] for e in sim.events if e["type"] == "land_on" and e["who"] == "milkblob"]   # (2026-12-04)
                for f in range(1, N + 1):
                    c, q = ZG_OUT["milkblob"][f]
                    lifted = (c - bowl_c).length > 0.02
                    w_ = 1 + 0.18 * math.sin(f * 0.45) * lifted
                    sz = (1.0 * w_, 1.0 / w_, 0.35) if not lifted else (w_, 1 / w_, 1.6)
                    if land and f >= land[0]:
                        sz = (2.6, 2.6, 0.12)
                    if splat and f >= splat[0]:
                        sz = (2.5, 2.5, 0.55)
                    mb.scale = sz; mb.keyframe_insert("scale", frame=f)
    # ---- (2026-12-04) chaos kitchen systems (board "kitchen": {"chaos": true}; gravity_rework)
    #   board "hinges": {object: [[t, deg], ...]}   doors swing (wall cupboards wcd0..5, fridge_door); eased between keys
    #   zerog "breakable": [ids] (default: the kit's plates + cups): the first hard landing smashes it into shards that stay
    #   board "crack": "fridge"   the floor cracks where that body first lands (persistent damage)
    #   the dog paddles while it floats and stands once it has landed
    CH = KS.get("chaos") if KS else None
    if CH and CH.get("hinges"):
        def _ease(u):
            return u * u * (3 - 2 * u)
        for hn, keys in board.get("hinges", {}).items():
            h = CH["hinges"].get(hn)
            if h is None:
                continue
            ks = [(fr(t_), a_) for t_, a_ in keys]
            for f in range(1, N + 1):
                a_ = ks[0][1] if f <= ks[0][0] else ks[-1][1]
                for (f0_, a0_), (f1_, a1_) in zip(ks, ks[1:]):
                    if f0_ <= f <= f1_:
                        a_ = a0_ + (a1_ - a0_) * _ease((f - f0_) / max(1, f1_ - f0_))
                if not ANIMATIC:
                    h.rotation_euler.z = -math.radians(a_); h.keyframe_insert("rotation_euler", index=2, frame=f)
            for (f0_, a0_), (f1_, a1_) in zip(ks, ks[1:]):
                if a1_ - a0_ > 30:
                    events.append(dict(f=f0_, type="creak", who=hn))
    # (2026-12-04) board "slides": {object: [[t, metres], ...]}  drawers slide out along +x (kitchen kd0..2); eased
    if CH and CH.get("slides"):
        for sn, keys in board.get("slides", {}).items():
            h = CH["slides"].get(sn)
            if h is None:
                continue
            x0_ = h.location.x
            ks = [(fr(t_), d_) for t_, d_ in keys]
            for f in range(1, N + 1):
                d_ = ks[0][1] if f <= ks[0][0] else ks[-1][1]
                for (f0_, d0_), (f1_, d1_) in zip(ks, ks[1:]):
                    if f0_ <= f <= f1_:
                        d_ = d0_ + (d1_ - d0_) * _ease((f - f0_) / max(1, f1_ - f0_))
                if not ANIMATIC:
                    h.location.x = x0_ + d_; h.keyframe_insert("location", index=0, frame=f)
            for (f0_, d0_), (f1_, d1_) in zip(ks, ks[1:]):
                if abs(d1_ - d0_) > 0.08:
                    events.append(dict(f=f0_, type="drawer", who=sn))
    if CH and ZG_OUT:
        brk = ZS.get("breakable", CH.get("breakable", []))
        rsh = random.Random(23)
        shard_m = None
        for pid in brk:
            if pid not in ZG_OUT:
                continue
            hits = [e for e in events if e["type"] == "crash" and e.get("who") == pid and e.get("strength", 0) > 0.2]
            if not hits:
                continue
            fb, pos = hits[0]["f"], Vector(hits[0]["pos"])
            events.append(dict(f=fb, type="smash", who=pid, pos=tuple(pos)))
            if ANIMATIC:
                continue
            ob = KS["props"][pid]
            for o in [ob] + list(ob.children_recursive):
                o.hide_render = False; o.keyframe_insert("hide_render", frame=fb - 1)
                o.hide_render = True; o.keyframe_insert("hide_render", frame=fb)
            mat = ob.active_material if ob.type == "MESH" else None
            for k in range(6):
                a_ = rsh.uniform(0, 2 * math.pi); d_ = rsh.uniform(0.15, 0.55)
                sv = [Vector((rsh.uniform(-1, 1) * 0.05, rsh.uniform(-1, 1) * 0.05, 0)) for _ in range(3)] + [Vector((0, 0, 0.012))]
                sh = mesh_obj(f"{pid}_shard{k}", sv, [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], mat, smooth_shade=False, coll=C_SET)
                end = Vector((pos.x + math.cos(a_) * d_, pos.y + math.sin(a_) * d_, 0.002))
                sh.hide_render = True; sh.keyframe_insert("hide_render", frame=fb - 1)
                sh.hide_render = False; sh.keyframe_insert("hide_render", frame=fb)
                for j in range(0, 9):
                    u = j / 8
                    sh.location = Vector((pos.x, pos.y, 0.01)).lerp(end, 1 - (1 - u) ** 2) + Vector((0, 0, 0.12 * math.sin(math.pi * u)))
                    sh.rotation_euler = (0, 0, a_ + 4 * u)
                    sh.keyframe_insert("location", frame=fb + j); sh.keyframe_insert("rotation_euler", frame=fb + j)
        if board.get("crack") and board["crack"] in ZG_OUT and CH.get("crack"):
            hits = [e for e in events if e["type"] in ("crash", "land_on") and e.get("who") == board["crack"]]   # drop_to lands with land_on
            if hits and not ANIMATIC:
                cr = CH["crack"]; c0 = ZG_OUT[board["crack"]][hits[0]["f"]][0]
                cr.location = (c0.x - 0.35, c0.y - 0.55, 0.0)   # spreads from the fridge's front edge across the open floor
                for o in [cr] + list(cr.children):
                    o.hide_render = True; o.keyframe_insert("hide_render", frame=hits[0]["f"] - 1)
                    o.hide_render = False; o.keyframe_insert("hide_render", frame=hits[0]["f"])
            if hits:
                events.append(dict(f=hits[0]["f"], type="heavy_crash", who=board["crack"]))
        if CH.get("dog_legs") and "dog" in ZG_OUT and not ANIMATIC:
            land = [e["f"] for e in events if e["type"] == "crash" and e.get("who") == "dog"]
            fl = land[0] if land else N + 1
            for f in range(1, N + 1):
                amp = 0.9 if f < fl else 0.0
                for k, lg in enumerate(CH["dog_legs"]):
                    lg.rotation_euler.x = amp * math.sin(f * 0.55 + (k % 2) * math.pi + (k // 2) * 1.2)
                    lg.keyframe_insert("rotation_euler", index=0, frame=f)
                tl = CH.get("dog_tail")
                if tl is not None:
                    tl.rotation_euler.z = 0.6 * math.sin(f * (0.9 if f < fl else 1.6)); tl.keyframe_insert("rotation_euler", index=2, frame=f)
    # floating extras: a second rig (the neighbour) rides its body, tumbling, arms flailing, legs dangling
    if not ANIMATIC and ZG_OUT:
        from sk.pose import base_pose
        for ex in board.get("extras", []):
            C_EX = bpy.data.collections.new("extra_" + ex["id"]); sc.collection.children.link(C_EX)
            rig = Nina(C_EX, ex.get("style", "nina"), ex.get("outfit"))
            for o in C_EX.objects:
                if o.name.startswith("torch"):
                    o.hide_render = True
            act = {"act": ex.get("act", "flail"), "f0": 1, "f1": N, "p": dict(ex.get("p", {}))}
            ctx = {"target": lambda t: Vector((0, 0, 0)), "holding": False, "swing": 0.0, "chest_dir": lambda t: Vector((0, -1, 0))}
            ex_chains = {"pony": Chain(3, None, stiff=0.06, damp=0.92, drag=0.35, grav=0.8),
                         "scarfA": Chain(4, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
                         "scarfB": Chain(3, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
                         "pom": Chain(1, None, stiff=0.35, damp=0.85, drag=0.15, grav=0.4)}
            for f in range(1, N + 1):
                c, q = ZG_OUT[ex["body"]][f]
                e_ = q.to_euler("ZXY")
                yaw = e_.z + ex.get("yaw", 0.0)
                Ry = Matrix.Rotation(yaw, 3, "Z")
                P = base_pose(c - Ry @ REST["pelvis"], yaw)
                P["pelvis_rot"] = (e_.x, e_.y, 0.0)
                Rp = Ry @ Euler((e_.x, e_.y, 0.0), "XYZ").to_matrix()
                t = f / 30
                lg = ex.get("legs", {})            # (2026-12-04) "legs": {"rate": Hz, "amp": m, "lift": m} = running in mid-air
                for s_, x in (("R", -1), ("L", 1)):
                    ph = t * 2 * math.pi * lg.get("rate", 1.3) + (0 if x < 0 else math.pi)
                    lift_ = lg.get("lift", 0.0) * max(0.0, math.cos(ph))
                    P[f"foot.{s_}"] = {"pos": c + Rp @ Vector((0.11 * x, -lg.get("amp", 0.12) * math.sin(ph), -0.74 + lift_)),
                                       "knee": Rp @ Vector((0, -1, 0.2)), "yaw": yaw}
                part = BODY_ACTS[act["act"]](f, act, ctx)
                for k, v in part.items():
                    if k.startswith("hand.") and "world_target" not in v and "world_fn" not in v:
                        P[k] = v
                    elif k in ("spine", "neck", "head"):
                        P[k] = v
                out_e = rig.solve(dict(P, chains={}))
                pts = {}
                for cname, ch in ex_chains.items():
                    st_, ln_, dr_, _ = rig.chain_anchor(out_e, cname)
                    if ch.lens is None or ch.p is None:
                        ch.lens = ln_
                    pts[cname] = ch.step(st_, dr_, Vector((0, 0, 0)), 1 / 30)
                P["chains"] = pts
                out_e = rig.solve(P)
                rig.key(out_e, f)
                F = face_of(ex.get("face", "panic"), f)
                rig.key_face(F, f)
                anchors[f][ex["id"] + ".hand"] = out_e["hand.R"][1].copy()
            print(f"EXTRA {ex['id']} BAKED")


# ================================================================= (2026-12-04) movers (tiny set, any set with named objects)
#   board "movers": {object: {"path": [[t, x, y, z, yaw_deg], ...]}            drive (director/movers.py, shared with "ride")
#                            {"follow": {"anchor": a, "off": [x, y, z], "t": [t0, t1]}}   ride along with a target
#                            "show": [[t, 0|1], ...], "spin": deg/s (about z, e.g. the vacuum's side brush)}
#   board "screen": [[t, "off"|"wake"|"locked"], ...]   phone screen; "locked" shows the red padlock, shaking for 0.8 s
#   board "glow": {object: [[t, strength], ...]}         emission strength keys of that object's material
MV_XF = {}
if TS is not None:
    from director.movers import mover_at
    _MV = board.get("movers", {})
    _objs = TS["objs"]
    _BASE = {n_: _objs[n_].matrix_basis.copy() for n_ in _MV}

    def _shown(spec, t):
        v = 1
        for k_ in spec.get("show", []):
            if k_[0] <= t:
                v = k_[1]
        return v

    def _mv_matrix(name, f, _spec=None):
        spec = _MV[name]
        t = (f - 1) / FPS
        o = _objs[name]
        if not _shown(spec, t):
            return Matrix.Translation((0, 0, -500))
        if "path" in spec:
            x, y, z, yaw = mover_at(spec["path"], t)
            M_ = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        elif "follow" in spec:
            fo = spec["follow"]
            tt = min(max(t, fo.get("t", [0, 1e9])[0]), fo.get("t", [0, 1e9])[1])
            c = anchor(fo["anchor"], fr(tt)) + Vector(fo.get("off", (0, 0, 0)))
            M_ = Matrix.Translation(c) @ Matrix.Rotation(math.radians(fo.get("yaw", 0.0)), 4, "Z")
        else:
            M_ = _BASE[name].copy()
        if spec.get("spin"):
            M_ = M_ @ Matrix.Rotation(math.radians(spec["spin"] * t), 4, "Z")
        return M_
    for _n in _MV:
        MV_XF[_n] = (lambda n_: (lambda f: _mv_matrix(n_, f)))(_n)
    for t_, st_ in board.get("screen", []):            # sounds of the phone (animatic too: sound.py reads these events)
        if st_ in ("wake", "locked"):
            events.append(dict(f=fr(t_), type={"wake": "chime", "locked": "lock_buzz"}[st_], who="phone"))
    for t_, ty_ in board.get("sfx", []):                # board "sfx": [[t, event type], ...] (vac_on, vac_bump, ...)
        events.append(dict(f=fr(t_), type=ty_, who="board"))
    # canopy lines: rim of the canopy -> his hands
    _RIM = [Vector((3.6 * sx, 3.6 * sy, 0.55)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in range(1, N + 1):
        PROPLOG.setdefault(f, {})
        for _n in _MV:
            M_ = MV_XF[_n](f)
            anchors[f]["mv:" + _n] = M_ @ Vector(_MV[_n].get("anchor_off", (0, 0, 0)))    # e.g. the vacuum's front light
            if M_.to_translation().z > -100:
                PROPLOG[f][_n] = M_.to_translation()
    if not ANIMATIC:
        for _n in _MV:
            o = _objs[_n]
            o.rotation_mode = "XYZ"
            for f in range(1, N + 1):
                o.matrix_basis = MV_XF[_n](f)
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
                if o.type == "MESH":
                    o.hide_render = not _shown(_MV[_n], (f - 1) / FPS)
                    o.keyframe_insert("hide_render", frame=f)
        if "canopy" in _MV:
            for i in range(4):
                ln = _objs[f"canopy_line{i}"]
                for f in range(1, N + 1):
                    up = _shown(_MV["canopy"], (f - 1) / FPS)
                    a_ = MV_XF["canopy"](f) @ _RIM[i]
                    b_ = anchors[f]["nina.handL" if i in (0, 3) else "nina.handR"]
                    d_ = b_ - a_
                    ln.location = a_ if up else Vector((0, 0, -500))
                    ln.rotation_mode = "QUATERNION"
                    ln.rotation_quaternion = d_.to_track_quat("Z", "Y")
                    ln.scale = (1, 1, max(0.01, d_.length))
                    ln.hide_render = not up
                    for k_ in ("location", "rotation_quaternion", "scale", "hide_render"):
                        ln.keyframe_insert(k_, frame=f)
        # phone screen: off -> wake (wallpaper glow) -> locked (padlock, shakes 0.8 s)
        _sb = TS["screen"].node_tree.nodes["Principled BSDF"]
        _lock = _objs["padlock"]
        for t_, st_ in board.get("screen", []):
            f_ = fr(t_)
            _sb.inputs["Emission Strength"].default_value = {"off": 0.0, "wake": 2.2, "locked": 1.4}[st_]
            _sb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f_)
            for o in _objs["padlock_parts"]:
                o.hide_render = st_ != "locked"; o.keyframe_insert("hide_render", frame=f_)
            if st_ == "locked":
                for k_ in range(0, 25):
                    _lock.location.x = 0.35 * math.sin(k_ * 1.9) * (1 - k_ / 25)
                    _lock.keyframe_insert("location", frame=f_ + k_)
        for _n, keys_ in board.get("glow", {}).items():
            _m = _objs[_n].active_material if _objs[_n].type == "MESH" else None
            if _m is None:
                continue
            _b = _m.node_tree.nodes["Principled BSDF"]
            for k_ in keys_:                         # [t, strength] or [t, strength, "#rrggbb"]
                _b.inputs["Emission Strength"].default_value = k_[1]
                _b.inputs["Emission Strength"].keyframe_insert("default_value", frame=fr(k_[0]))
                if len(k_) > 2:
                    _b.inputs["Emission Color"].default_value = (*hexc(k_[2]), 1)
                    _b.inputs["Emission Color"].keyframe_insert("default_value", frame=fr(k_[0]))


# ================================================================= cameras: one per shot, cut by markers
def cam(name, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); C_SET.objects.link(c)
    c.data.lens = lens
    c.data.sensor_fit = "VERTICAL"; c.data.sensor_height = 36
    c.data.dof.use_dof = True
    c.data.clip_start = 0.05; c.data.clip_end = 400
    return c


shots = []
for b in board["beats"]:
    s = b.get("shot")
    for sh in ([s] if isinstance(s, dict) else (s or [])):
        shots.append(sh)
shots.sort(key=lambda s: s["t"][0])
CAM = {}                 # frame -> (pos, tgt, fd, lens, fstop, roll)
cams = []
for i, sh in enumerate(shots):
    f0 = fr(sh["t"][0])
    f1 = fr(shots[i + 1]["t"][0]) - 1 if i + 1 < len(shots) else N
    plan = plan_shot(sh, f0, f1, anchor, lambda f: TRACK[max(1, min(N, f))]["_yaw"], Wd.height, events)
    c = cam(f"cam{i}_{sh['type']}", 30)
    for f, (pos, tgt, fd, lens, fstop, roll) in plan.items():
        CAM[f] = (pos, tgt, fd, lens, fstop, roll)
        if ANIMATIC:
            continue
        c.location = pos
        c.rotation_mode = "QUATERNION"
        c.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll)
        c.data.lens = lens
        c.data.dof.focus_distance = fd
        c.data.dof.aperture_fstop = fstop
        c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
        c.data.keyframe_insert("lens", frame=f)
        c.data.dof.keyframe_insert("focus_distance", frame=f); c.data.dof.keyframe_insert("aperture_fstop", frame=f)
    m = sc.timeline_markers.new(c.name, frame=f0); m.camera = c
    cams.append((c, f0, f1, sh))
    if i == 0:
        sc.camera = c
    if i > 0:
        events.append(dict(f=f0, type="cut", shot=sh["type"], move=sh.get("move", "none")))
    if sh.get("whoosh"):
        events.append(dict(f=f0, type="whoosh"))
for b in board["beats"]:
    for sf in b.get("sfx", []):
        events.append(dict(f=fr(sf["t"]), type=sf["s"], gain=sf.get("gain", 1.0)))
for sf in sfx_extra:
    events.append(dict(f=fr(sf["t"]), type=sf["s"]))

if not ANIMATIC:
    for c, f0, f1, sh in cams:
        linear_keys(c); linear_keys(c.data)
        e = sh.get("fill", 40)
        for f in range(f0, f1 + 1):
            pos, tgt = CAM[f][0], CAM[f][1]
            focus.location = pos
            focus.keyframe_insert("location", frame=f)
            M = Matrix.Translation(pos) @ (tgt - pos).to_track_quat("-Z", "Y").to_matrix().to_4x4()
            fill.matrix_world = M @ Matrix.Translation((0.9, 0.7, 0.4))
            fill.rotation_mode = "QUATERNION"
            fill.rotation_quaternion = (anchors[f]["nina.chest"] - fill.location).to_track_quat("-Z", "Y")
            fill.keyframe_insert("location", frame=f); fill.keyframe_insert("rotation_quaternion", frame=f)
            fill.data.energy = e
            fill.data.keyframe_insert("energy", frame=f)
    for ob in (focus, fill):
        ad = ob.animation_data
        if ad and ad.action:
            try:
                curves = ad.action.fcurves
            except AttributeError:
                curves = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
            for fc in curves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    for ob in [nina.arm] + list(C_CHR.objects):
        linear_keys(ob)
        if getattr(ob, "data", None) is not None and hasattr(ob.data, "shape_keys") and ob.data.shape_keys:
            linear_keys(ob.data.shape_keys)

def proj(p, c):
    pos, tgt, fd, lens, fstop, roll = c
    q = (tgt - pos).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll)
    pc = q.inverted() @ (Vector(p) - pos)
    if pc.z > -0.05:
        return None
    k = lens / 18.0
    return (round(pc.x / -pc.z * k, 4), round(pc.y / -pc.z * k, 4), round(-pc.z, 3))


shot_of = {}
subj_of = {}             # (2026-12-04) shot "subject": what the shot must keep in frame instead of Max's head
for c, f0, f1, sh in cams:
    for f in range(f0, f1 + 1):
        shot_of[f] = sh["type"]
        if sh.get("subject") or sh["type"] == "pov":
            subj_of[f] = sh.get("subject") or sh.get("look", "nina.torch")
for f in range(1, N + 1):
    if f in CAM:
        if f in subj_of:                  # pov (the camera is his eyes) / reveal of another subject (the plow)
            VAL.framing(f, "insert", (0.0, 0.0, 1.0), proj(anchor(subj_of[f], f), CAM[f]))
            continue
        VAL.framing(f, shot_of.get(f, "?"), proj(anchors[f]["nina.head"], CAM[f]),
                    proj(anchors[f]["nina.torch"], CAM[f]) if cast.get("torch", True) else None)
# line of sight (validator): nothing solid between the camera and the subject, and the camera above the snow.
# Catches cameras inside the tent / snow drift / plow / trees, which the projected-framing check cannot see.
from mathutils.bvhtree import BVHTree
_SKIP = ("ground", "spindrift", "rope", "stake", "refl", "pole", "groundsheet", "sleepingbag", "lantern",
         "plow_win", "plow_drvwin", "plow_sidewin")      # (2026-12-04) glass panes are see-through
_plow_yaw = math.atan2(Wd.PLOW_DIR.y, Wd.PLOW_DIR.x) - math.pi / 2


_ZG_SMALL = ("bowl", "spoon", "mug", "milk", "carton", "cushion")   # hand props: never count as walls


def _world_at(o, f):
    if o.name in MV_XF:                           # (2026-12-04) keyed movers (tiny set): the validator sees them move
        if o.parent is not None:
            return _world_at(o.parent, f) @ o.matrix_parent_inverse @ MV_XF[o.name](f)
        return MV_XF[o.name](f)
    if o.name in globals().get("ZG_OB", {}):
        _pid, _dz = ZG_OB[o.name]
        _c, _q = ZG_OUT[_pid][f]
        return Matrix.LocRotScale(_c - _q.to_matrix() @ Vector((0, 0, _dz)), _q, o.scale)
    if o == plow:
        return plow_xf(f)                         # = road heading unless steered
    if o.name == "tent_drift" and ENV.get("bury_tent"):
        _b0, _b1 = ENV["bury_tent"][:2]          # (2026-12-04) the 3rd value (size) made this raise: drift was never an occluder
        k = smooth(clamp(((f - 1) / FPS - _b0) / max(0.1, _b1 - _b0)))
        return (Matrix.Translation(o.location) @ o.rotation_euler.to_matrix().to_4x4()
                @ Matrix.Diagonal((0.75 + 0.25 * k, 0.75 + 0.25 * k, max(0.001, k), 1)))
    if o.parent is not None:
        return _world_at(o.parent, f) @ o.matrix_parent_inverse @ o.matrix_basis
    return o.matrix_basis.copy()


def _zg_moving(o):      # (2026-12-04) kitchen props fly about: never treat them as static walls
    if KS is None:
        return False
    if o.name.startswith(("flake", "milkblob", "seg", "dot")):
        return True
    while o is not None:
        if o in KS["props"].values():
            # (2026-12-04) big flying props (table, chairs, box, car...) DO hide things: tracked per frame below
            return o.name not in globals().get("ZG_OB", {}) or any(k in o.name for k in _ZG_SMALL)
        o = o.parent
    return False


def _solid(o):          # only real set pieces: skip FX/keyed helpers whose current scale is 0 (render mode)
    if o.type != "MESH" or not len(o.data.polygons) or any(k in o.name for k in _SKIP) or _zg_moving(o):
        return False
    try:
        _world_at(o, 1).inverted()
        return True
    except ValueError:
        return False


_occl = [(o, BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]))
         for o in C_SET.all_objects if _solid(o)]
_static = {o.name: _world_at(o, 1).inverted() for o, _ in _occl}
_moving = {o.name for o, _ in _occl if o.name == "tent_drift" or (o.parent is not None and (o.parent == plow or o.parent.parent == plow))}
def _zg_anc(o):
    while o is not None:
        if o.name in globals().get("ZG_OB", {}):
            return True
        o = o.parent
    return False


_moving |= {o.name for o, _ in _occl if _zg_anc(o)}
def _mv_anc(o):
    while o is not None:
        if o.name in MV_XF:
            return True
        o = o.parent
    return False


_moving |= {o.name for o, _ in _occl if _mv_anc(o)}


# the cab space of snowplow_detailed (sk/world.py, plow local frame); solid plow parts are ray-tested separately
_PB = (Vector((-1.1, -1.1, 1.38)), Vector((1.1, 0.2, 2.65))) if plow is not None and board.get("plow_open_cab") else None


def _blocked(f, a, b, skip_plow=False):
    for o, bvh in _occl:
        if skip_plow and o.name in _moving and o.name != "tent_drift":
            continue                               # the subject is the plow itself: its own parts don't hide it
        Mi = _world_at(o, f).inverted() if o.name in _moving else _static[o.name]
        la, lb = Mi @ a, Mi @ b
        d = lb - la
        if d.length < 1e-6:
            continue
        hit = bvh.ray_cast(la, d.normalized(), d.length * 0.97)
        if hit[0] is not None:
            return o.name
    return None


for f in range(1, N + 1):
    if f not in CAM:
        continue
    pos = CAM[f][0]
    if pos.z < Wd.height(pos.x, pos.y) + 0.05:
        VAL.add("FAIL", f, "framing", "camera under the snow")
    if "driver" in anchors[f] and f in CAM:           # (2026-12-04) the driver's head/arm filled the v10 last shot
        _sph = [(anchors[f]["driver"], 0.24)]
        for _a, _b in (("driver.shoulder", "driver.elbow"), ("driver.elbow", "driver.hand")):
            for _k in (0.0, 0.33, 0.66, 1.0):
                _sph.append((anchors[f][_a].lerp(anchors[f][_b], _k), 0.09))
        _subj = str(subj_of.get(f, ""))
        if not _subj.startswith("driver"):
            _t = anchor(subj_of[f], f) if f in subj_of else anchors[f]["nina.head"]
            _d = _t - pos; _L = _d.length; _d = _d / max(1e-6, _L)
            for _c, _r in _sph:
                _s = (_c - pos).dot(_d)
                if (_c - pos).length < _r or (0.05 < _s < _L and ((_c - pos) - _d * _s).length < _r * 0.8):
                    VAL.add("FAIL", f, "framing", "the driver's body blocks the camera")
                    break
    if _PB is not None and plow is not None:
        _lp = _world_at(plow, f).inverted() @ pos
        if all(_PB[0][i] < _lp[i] < _PB[1][i] for i in range(3)):
            VAL.add("FAIL", f, "framing", "camera inside the snowplow cab")
    if (pos - anchors[f]["nina.head"]).length < HR * 1.12:      # (2026-12-04) POVs rendered black from inside the head
        VAL.add("FAIL", f, "framing", "camera inside Max's head")
    st = shot_of.get(f, "?")
    keys = ["nina.torch"] if st in ("insert", "pov") else ["nina.head", "nina.chest"]
    if f in subj_of:
        _sa = anchor(subj_of[f], f)
        anchors[f]["_subject"] = _sa
        keys = ["_subject"]
    hid = [(k, _blocked(f, pos, anchors[f][k], skip_plow=str(subj_of.get(f, "")).startswith("plow"))) for k in keys]
    if f in subj_of and not str(subj_of[f]).startswith("nina.head"):     # (2026-12-04) Max's own body can hide it
        _t = anchors[f]["_subject"]
        _ax = [(anchors[f]["nina.head"], 0.2), (anchors[f]["nina.chest"], 0.22), (anchors[f]["nina.pelvis"], 0.19),
               ((anchors[f]["nina.chest"] + anchors[f]["nina.pelvis"]) * 0.5, 0.2)]
        _d = _t - pos; _L = _d.length; _d = _d / max(1e-6, _L)
        for _c, _r in _ax:
            _s = (_c - pos).dot(_d)
            if 0.05 < _s < _L - _r * 0.5 and ((_c - pos) - _d * _s).length < _r and (_t - _c).length > _r:
                hid = [("_subject", "Max's body")]
                break
    hid = [(k, o) for k, o in hid if o]
    if hid and len(hid) == len(keys):
        VAL.add("FAIL", f, "framing", f"{hid[0][0]} hidden behind '{hid[0][1]}' in a {st} shot")
    elif hid:
        VAL.add("WARN", f, "framing", f"{hid[0][0]} partly hidden behind '{hid[0][1]}' in a {st} shot")
# frozen acting (validator): nothing on the body moves for 1.5 s = a static moment under narration
_JN = ("head", "hand.R", "hand.L", "pelvis", "fore.R", "fore.L")
_WN = int(1.5 * FPS)
_frozen = set()
for f0 in range(1, N - _WN + 1, 3):
    if not all(n in TRACK.get(g, {}) for g in (f0, f0 + _WN - 1) for n in _JN):
        continue                     # bones are tracked in the animatic/validation pass only
    ref = [TRACK[f0][n][1] for n in _JN]
    mv = max((TRACK[g][n][1] - r).length for g in range(f0, f0 + _WN) for n, r in zip(_JN, ref))
    if mv < 0.03:
        _frozen.update(range(f0, f0 + _WN))
for f in sorted(_frozen):
    VAL.add("FAIL", f, "joints", "frozen: no body part moves 3 cm in 1.5 s")
# glare (validator): a lit flashlight beam pointing into the lens floods the frame white through the fog
for f in range(1, N + 1):
    if f not in CAM or f not in BEAM or face_log[f][1] < 0.3:
        continue
    lp, bd = BEAM[f]
    to_cam = CAM[f][0] - lp
    if to_cam.length < 1e-6:
        continue
    ang = math.degrees(bd.angle(to_cam.normalized()))
    if ang < 22:
        VAL.add("FAIL", f, "framing", f"flashlight beam points into the lens ({ang:.0f} deg): white-out glare", ang)
    elif ang < 38:
        VAL.add("WARN", f, "framing", f"flashlight beam close to the lens ({ang:.0f} deg)", ang)
FAILS = VAL.report(os.path.join(OUT, "validation.json"))

# ================================================================= outputs for sound/captions + animatic
events.sort(key=lambda e: e["f"])
if PART == 0:
    json.dump(board, open(os.path.join(OUT, "board.json"), "w"), indent=1)
    json.dump([{k: (list(v) if isinstance(v, (tuple, Vector)) else v) for k, v in e.items()} for e in events],
              open(os.path.join(OUT, "events.json"), "w"), indent=0)
if ANIMATIC:
    an = []
    for f in range(1, N + 1):
        c = CAM[f]
        bones = {n: [proj(ht[0], c), proj(ht[1], c)] for n, ht in TRACK[f].items() if not n.startswith("_")}
        root = anchors[f]["nina.root"]
        grid = []
        for gx in range(-8, 9, 2):
            for gy in range(-8, 9, 2):
                x, y = root.x + gx * 0.5, root.y + gy * 0.5
                grid.append(proj((x, y, Wd.height(x, y)), c))
        an.append({"f": f, "bones": bones, "head": proj(anchors[f]["nina.head"], c), "torch": proj(anchors[f]["nina.torch"], c),
                   "lvl": TRACK[f]["_torch"], "pz": round(TRACK[f]["_pz"], 3), "plow": proj(anchors[f]["plow_lights"], c), "plow_on": plow_at((f - 1) / FPS)[1],
                   "grid": grid, "tent": proj(Wd.TENT + Vector((0, 0, 0.6)), c) if SET == "blizzard" else None,
                   "props": {k: proj(v, c) for k, v in PROPLOG.get(f, {}).items()},
                   "face": {k: face_log[f][0][k] for k in ("lidU", "brow", "mouth")}})
    json.dump({"frames": an, "events": [{k: (list(v) if isinstance(v, (tuple, Vector)) else v) for k, v in e.items()} for e in events],
               "board": board}, open(os.path.join(OUT, "animatic.json"), "w"))
    print(f"ANIMATIC DATA in {time.time() - T0:.1f}s")
    sys.exit(0)

# ================================================================= the approved v1 look (identical to studio/demo.py)
r = sc.render
r.engine = "CYCLES"
sc.cycles.device = "CPU"
# (2026-12-04, additions) benchmark/perf flags, off by default:
#   --persistent       keep the synced scene between frames (Cycles persistent data): skips re-syncing static geometry
#   --device OPTIX|CUDA  render on the GPU (RunPod benchmark); falls back to CPU with a warning if no device is found
if "--persistent" in A:
    r_ = sc.render; r_.use_persistent_data = True
    print("PERF persistent data on")
_DEV = arg("--device", "CPU").upper()
if _DEV in ("OPTIX", "CUDA"):
    try:
        cp_ = bpy.context.preferences.addons["cycles"].preferences
        cp_.compute_device_type = _DEV
        cp_.get_devices()
        _gpus = [d for d in cp_.devices if d.type == _DEV]
        if not _gpus and _DEV == "OPTIX":                     # OptiX library missing: CUDA still uses the GPU
            print("WARN OptiX not available, trying CUDA")
            _DEV = "CUDA"; cp_.compute_device_type = _DEV; cp_.get_devices()
            _gpus = [d for d in cp_.devices if d.type == _DEV]
        for d in cp_.devices:
            d.use = d.type == _DEV
        if _gpus:
            sc.cycles.device = "GPU"
            sc.cycles.denoising_use_gpu = True
            print("PERF device", _DEV, [d.name for d in _gpus])
        else:
            print(f"WARN no {_DEV} device found: rendering on CPU")
    except Exception as e_:
        print(f"WARN GPU setup failed ({e_}): rendering on CPU")
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 4
sc.cycles.volume_bounces = 1
sc.cycles.transparent_max_bounces = 8
sc.cycles.sample_clamp_indirect = 6
sc.cycles.volume_step_rate = 4.0 if FAST else 2.0
sc.cycles.volume_max_steps = 256
r.use_motion_blur = True
# (2026-12-04, additions) benchmark-only overrides, off by default (render-bench.yml compares them to the baseline):
#   --adaptive T   adaptive-sampling noise threshold (production 0.02)
#   --bounces N    total bounce cap (production 6); diffuse/glossy stay <= N
#   --engine EEVEE Eevee instead of Cycles (style check: must look like the approved Cycles render)
if arg("--adaptive", ""):
    sc.cycles.adaptive_threshold = float(arg("--adaptive", "0.02")); print("PERF adaptive", sc.cycles.adaptive_threshold)
if arg("--bounces", ""):
    _nb = int(arg("--bounces", "6"))
    sc.cycles.max_bounces = _nb
    sc.cycles.diffuse_bounces = min(sc.cycles.diffuse_bounces, _nb); sc.cycles.glossy_bounces = min(sc.cycles.glossy_bounces, _nb)
    sc.cycles.transmission_bounces = min(sc.cycles.transmission_bounces, _nb); print("PERF bounces", _nb)
if arg("--engine", "").upper() == "EEVEE":
    for _en in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            r.engine = _en; break
        except TypeError:
            continue
    _ee = sc.eevee
    for _k, _v in (("taa_render_samples", max(16, SAMPLES * 3)), ("use_raytracing", True), ("use_shadows", True),
                   ("use_gtao", True), ("use_bloom", False)):
        try:
            setattr(_ee, _k, _v)
        except (AttributeError, TypeError):
            pass
    print("PERF engine", r.engine)
r.motion_blur_shutter = 0.5
r.resolution_x, r.resolution_y = int(1080 * RES), int(1920 * RES)
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.film_transparent = False
sc.view_settings.view_transform = "AgX"
for look_name in ("AgX - Punchy", "Punchy"):
    try:
        sc.view_settings.look = look_name
        break
    except Exception:
        pass
sc.view_settings.exposure = float(arg("--exposure", "1.25"))
sc.use_nodes = True
tree = sc.node_tree
for nn in list(tree.nodes):
    tree.nodes.remove(nn)
rl = tree.nodes.new("CompositorNodeRLayers")
gl = tree.nodes.new("CompositorNodeGlare")
for k, v in (("glare_type", "FOG_GLOW"), ("quality", "HIGH"), ("threshold", 1.6), ("size", 7), ("mix", -0.72)):
    try:
        setattr(gl, k, v)
    except Exception:
        pass
for k, v in (("Threshold", 1.6), ("Strength", 0.28), ("Size", 0.5)):
    if k in gl.inputs:
        gl.inputs[k].default_value = v
ld = tree.nodes.new("CompositorNodeLensdist")
try:
    ld.inputs["Dispersion"].default_value = 0.012
except Exception:
    pass
co = tree.nodes.new("CompositorNodeComposite")
tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
tree.links.new(gl.outputs["Image"], ld.inputs["Image"])
tree.links.new(ld.outputs["Image"], co.inputs["Image"])
# (2026-12-04, additions) board "grade": [[t, saturation, contrast, vignette 0..1, "#tint" optional, tint 0..1], ...]
#   a keyed colour grade after the lens: saturation (1 = as rendered), contrast (0 = as rendered, +10 = punchier),
#   a soft vignette (danger beats) and an optional colour wash. Boards without "grade" keep the chain above.
GR = board.get("grade")
if GR and not ANIMATIC:
    hs = tree.nodes.new("CompositorNodeHueSat")
    bc = tree.nodes.new("CompositorNodeBrightContrast")
    em = tree.nodes.new("CompositorNodeEllipseMask")
    em.width, em.height = 0.95, 0.82
    bl = tree.nodes.new("CompositorNodeBlur")
    try:                                     # Blender <= 4.4: properties; 4.5+: the size is an input socket
        bl.filter_type = "GAUSS"; bl.use_relative = True; bl.factor_x = bl.factor_y = 30.0
    except (AttributeError, TypeError):
        if "Size" in bl.inputs:
            try:
                bl.inputs["Size"].default_value = (int(0.3 * r.resolution_x), int(0.3 * r.resolution_x))
            except TypeError:
                bl.inputs["Size"].default_value = int(0.3 * r.resolution_x)
    mr = tree.nodes.new("CompositorNodeMapRange")
    vg = tree.nodes.new("CompositorNodeMixRGB"); vg.blend_type = "MULTIPLY"
    tn = tree.nodes.new("CompositorNodeMixRGB"); tn.blend_type = "SOFT_LIGHT"
    tree.links.remove(ld.outputs["Image"].links[0])
    tree.links.new(ld.outputs["Image"], hs.inputs["Image"])
    tree.links.new(hs.outputs["Image"], bc.inputs["Image"])
    tree.links.new(em.outputs["Mask"], bl.inputs["Image"])
    tree.links.new(bl.outputs["Image"], mr.inputs["Value"])
    tree.links.new(bc.outputs["Image"], vg.inputs[1])
    tree.links.new(mr.outputs["Value"], vg.inputs[2])
    tree.links.new(vg.outputs["Image"], tn.inputs[1])
    tree.links.new(tn.outputs["Image"], co.inputs["Image"])
    vg.inputs[0].default_value = 1.0

    def _g(t):
        if t <= GR[0][0]:
            a_ = b_ = GR[0]; k_ = 0.0
        elif t >= GR[-1][0]:
            a_ = b_ = GR[-1]; k_ = 0.0
        else:
            a_, b_ = next((x, y) for x, y in zip(GR, GR[1:]) if x[0] <= t <= y[0])
            k_ = smooth((t - a_[0]) / max(1e-6, b_[0] - a_[0]))
        g = [lerp(a_[i], b_[i], k_) for i in (1, 2, 3)]
        ta, tb = (a_[4] if len(a_) > 4 else "#808080"), (b_[4] if len(b_) > 4 else (a_[4] if len(a_) > 4 else "#808080"))
        tc = tuple(lerp(x, y, k_) for x, y in zip(hexc(ta), hexc(tb)))
        tf = lerp(a_[5] if len(a_) > 5 else 0.0, b_[5] if len(b_) > 5 else 0.0, k_)
        return g, tc, tf
    _sat_in = hs.inputs.get("Saturation") or hs.inputs[2]
    print("grade nodes:", [i_.name for i_ in hs.inputs], [i_.name for i_ in bc.inputs], [i_.name for i_ in bl.inputs])
    for f in range(1, N + 1):
        (sat, con, vig), tc, tf = _g((f - 1) / FPS)
        _sat_in.default_value = sat; _sat_in.keyframe_insert("default_value", frame=f)
        bc.inputs["Contrast"].default_value = con; bc.inputs["Contrast"].keyframe_insert("default_value", frame=f)
        mr.inputs["To Min"].default_value = 1.0 - vig; mr.inputs["To Min"].keyframe_insert("default_value", frame=f)
        tn.inputs[0].default_value = tf; tn.inputs[0].keyframe_insert("default_value", frame=f)
        tn.inputs[2].default_value = (*tc, 1.0); tn.inputs[2].keyframe_insert("default_value", frame=f)
    print(f"grade: {len(GR)} keys")
print(f"SCENE BUILT in {time.time() - T0:.1f}s")
if "--blend" in A:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
if "--build-only" in A:                     # (2026-12-04) test every render-mode code path without rendering
    sys.exit(0)


def parse(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


todo = parse(FRAMES)
chunk = math.ceil(len(todo) / PARTS) if todo else 0
for f in todo[PART * chunk:(PART + 1) * chunk]:
    t = time.time()
    sc.frame_set(f)
    r.filepath = os.path.join(OUT, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
print(f"ALL DONE {time.time() - T0:.1f}s")
