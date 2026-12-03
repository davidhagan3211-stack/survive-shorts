"""Render a storyboard (studio/boards/<name>.json) with the approved v1 look.

blender -b --factory-startup -P studio/render_board.py -- --board studio/boards/x.json --frames 1-150 \
        [--part 0 --parts 1] --out DIR [--res 1 --samples 40] [--fast] [--animatic] [--nosnow]
--animatic: no render; writes DIR/animatic.json (projected skeleton + camera per frame) for director/animatic.py.
Part 0 also writes DIR/board.json and DIR/events.json for sound + captions (director/assemble.py).
"""
import sys, os, math, json, random, time
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix, Quaternion
from sk.util import n1, fbm, smooth, ease_out, clamp, lerp, principled, hexc, uv_sphere, mesh_obj, linear_keys
from sk.nina import Nina, REST, HC, HR, MOUTH_D, LENS_REST, GRIP_TOP_REST
from sk.pose import Chain
from sk import world as Wd
from director.motion import Performer, fwd_of, right_of, FPS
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
assert board.get("set", "blizzard") == "blizzard", "only the blizzard set exists so far"
ground = Wd.terrain(C_SET)
tent, tentwind = Wd.tent(C_SET)
Wd.forest(C_SET)
plow, headlights, beacon, lamp_m, beacon_m = Wd.snowplow(C_SET)
_pf = bpy.data.lights.new("plow_fill", "AREA"); _pf.energy = 0; _pf.size = 3.0; _pf.color = (1.0, 0.85, 0.65)
plow_fill = bpy.data.objects.new("plow_fill", _pf); C_SET.objects.link(plow_fill); plow_fill.parent = plow
plow_fill.location = (0, -4.2, 3.6)                       # roof work lights: washes the cab, blade and body from the front
plow_fill.rotation_euler = (Vector((0, 0, 1.4)) - Vector((0, -4.2, 3.6))).to_track_quat("-Z", "Y").to_euler()
Wd.sky(sc, density=0.05 * board.get("fog", 1.0))
focus = bpy.data.objects.new("snowfocus", None); C_SET.objects.link(focus)
if not NOSNOW and not ANIMATIC:
    Wd.snowfall(C_SET, "snow_far", 6000 if FAST else 32000, (14, 14, 6), 0.0055, focus, seed=1, emit=0.4)
drift, drift_off = Wd.spindrift(C_SET)
drift.hide_render = NOSNOW
MARKS = {"origin": (0, 0, 0), "tent": tuple(Wd.TENT), "tent_door": tuple(Wd.TENT + Matrix.Rotation(Wd.TENT_YAW, 3, "Z") @ Vector((0, -1.15, 0))),
         "road": tuple(Wd.PLOW_DIR * 6)}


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
fill = light("camfill", "AREA", 30, hexc("#b8ccff"), size=2.5)

# ================================================================= the plow (board keys: [t, distance m, lights 0..1])
pk = board.get("plow", [[0, 36, 0]])
def plow_at(t):
    if t <= pk[0][0]:
        return pk[0][1], pk[0][2]
    for (t0, d0, l0), (t1, d1, l1) in zip(pk, pk[1:]):
        if t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0))
            return lerp(d0, d1, k), lerp(l0, l1, k)
    return pk[-1][1], pk[-1][2]


def plow_pos(f):
    d, _ = plow_at((f - 1) / FPS)
    p = Wd.PLOW_DIR * d
    p.z = Wd.height(p.x, p.y)
    return p


# ================================================================= cast + performance
targets = {k: Vector(v) for k, v in MARKS.items()}
targets["plow"] = lambda f: plow_pos(f) + Vector((0, 0, 1.3))
targets["plow_lights"] = lambda f: plow_pos(f) - Wd.PLOW_DIR * 1.9 + Vector((0, 0, 1.25))
cast = board["cast"]["nina"]
nina = Nina(C_CHR, cast.get("style"), cast.get("outfit"))
nina.lens_glow = board.get("lens_glow", 14)           # user 2026-12-03: less flashlight glare (beam light unchanged)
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
if not ANIMATIC:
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
    if ANIMATIC:
        break
    v, fc = uv_sphere(1, 14, 6, (0, 0, 0), (0.075, 0.14, 0.012), zmin=-1, zmax=0.0)
    ob = mesh_obj(f"print{f}{side}", v, fc, fp_m, coll=C_SET)
    ob.location = Vector((pos.x, pos.y, Wd.height(pos.x, pos.y) + 0.006))
    ob.rotation_euler = (0, 0, yaw)
    for k, s in ((max(1, f - 1), 0.0), (f, 1.0)):
        ob.scale = (s, s, s); ob.keyframe_insert("scale", frame=k)
for e in events:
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

for f in range(1, N + 1, 2):
    tentwind.location = -Wd.WIND * f / 30 * 0.12 + Vector((0, 0, 0.3 * math.sin(f / 7)))
    tentwind.keyframe_insert("location", frame=f)
for f in (1, N):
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
if ENV and not ANIMATIC:
    wn = sc.world.node_tree.nodes
    fog = wn["fog"]
    ramp = [n_ for n_ in wn if n_.type == "VALTORGB"][0]
    night = [tuple(e.color) for e in ramp.color_ramp.elements]
    dawn_cols = [(*hexc("#f6a77c"), 1), (*hexc("#6f8fc4"), 1)]          # warm horizon, pale blue zenith
    moon_c0, moon_e0 = tuple(moon.data.color), moon.data.energy
    d0 = fog.inputs["Density"].default_value
    for f in range(1, N + 1, 2):
        t = (f - 1) / FPS
        fog.inputs["Density"].default_value = d0 * env_at(ENV.get("fog"), t, 1.0)
        fog.inputs["Density"].keyframe_insert("default_value", frame=f)
        dw = env_at(ENV.get("dawn"), t, 0.0)
        for e, c0, c1 in zip(ramp.color_ramp.elements, night, dawn_cols):
            e.color = tuple(lerp(x, y, dw) for x, y in zip(c0, c1))
            e.keyframe_insert("color", frame=f)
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
for f in range(1, N + 1):
    pos = plow_pos(f)
    _, on = plow_at((f - 1) / FPS)
    if on > 0.05 and not plow_on_logged:
        events.append(dict(f=f, type="plow_on", who="plow", pos=tuple(pos)))
        plow_on_logged = True
    if ANIMATIC:
        continue
    plow.location = pos
    plow.rotation_euler = (0, 0, math.atan2(Wd.PLOW_DIR.y, Wd.PLOW_DIR.x) - math.pi / 2)
    plow.keyframe_insert("location", frame=f); plow.keyframe_insert("rotation_euler", frame=f)
    for h in headlights:
        h.data.energy = 25000 * board.get("headlight", 1.0) * on   # board "headlight": glare control (default = v1)
        h.data.keyframe_insert("energy", frame=f)
    glass = bpy.data.materials["plow_glass"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    glass.default_value = 1.5 * on; glass.keyframe_insert("default_value", frame=f)
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 28 * on
    plow_fill.data.energy = 900 * board.get("plow_fill", 1.0) * on; plow_fill.data.keyframe_insert("energy", frame=f)
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    bon = smooth((on - 0.3) / 0.4)
    beacon.data.energy = 16000 * bon; beacon.data.keyframe_insert("energy", frame=f)
    beacon.rotation_euler = (math.radians(-80), 0, f / 30 * 2 * math.pi * 1.1); beacon.keyframe_insert("rotation_euler", frame=f)
    bs = beacon_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bs.default_value = 80 * bon * (0.55 + 0.45 * max(0, math.cos(f / 30 * 2 * math.pi * 1.1))); bs.keyframe_insert("default_value", frame=f)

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
for c, f0, f1, sh in cams:
    for f in range(f0, f1 + 1):
        shot_of[f] = sh["type"]
for f in range(1, N + 1):
    if f in CAM:
        VAL.framing(f, shot_of.get(f, "?"), proj(anchors[f]["nina.head"], CAM[f]),
                    proj(anchors[f]["nina.torch"], CAM[f]) if cast.get("torch", True) else None)
# line of sight (validator): nothing solid between the camera and the subject, and the camera above the snow.
# Catches cameras inside the tent / snow drift / plow / trees, which the projected-framing check cannot see.
from mathutils.bvhtree import BVHTree
_SKIP = ("ground", "spindrift", "rope", "stake", "refl", "pole", "groundsheet", "sleepingbag", "lantern")
_plow_yaw = math.atan2(Wd.PLOW_DIR.y, Wd.PLOW_DIR.x) - math.pi / 2


def _world_at(o, f):
    if o == plow:
        return Matrix.Translation(plow_pos(f)) @ Matrix.Rotation(_plow_yaw, 4, "Z")
    if o.name == "tent_drift" and ENV.get("bury_tent"):
        _b0, _b1 = ENV["bury_tent"]
        k = smooth(clamp(((f - 1) / FPS - _b0) / max(0.1, _b1 - _b0)))
        return (Matrix.Translation(o.location) @ o.rotation_euler.to_matrix().to_4x4()
                @ Matrix.Diagonal((0.75 + 0.25 * k, 0.75 + 0.25 * k, max(0.001, k), 1)))
    if o.parent is not None:
        return _world_at(o.parent, f) @ o.matrix_parent_inverse @ o.matrix_basis
    return o.matrix_basis.copy()


def _solid(o):          # only real set pieces: skip FX/keyed helpers whose current scale is 0 (render mode)
    if o.type != "MESH" or not len(o.data.polygons) or any(k in o.name for k in _SKIP):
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


def _blocked(f, a, b):
    for o, bvh in _occl:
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
    st = shot_of.get(f, "?")
    keys = ["nina.torch"] if st in ("insert", "pov") else ["nina.head", "nina.chest"]
    hid = [(k, _blocked(f, pos, anchors[f][k])) for k in keys]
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
                   "grid": grid, "tent": proj(Wd.TENT + Vector((0, 0, 0.6)), c),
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
print(f"SCENE BUILT in {time.time() - T0:.1f}s")
if "--blend" in A:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))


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
