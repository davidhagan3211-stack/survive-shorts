"""Five-second proof of concept: 'the flashlight'. A blizzard night, Nina's torch dies; she shakes it, peers into it,
smacks it and blinds herself; she searches the storm, the snowplow's lights appear, she waves for joy.

blender -b --factory-startup -P studio/demo.py -- --frames 1-150 --part 0 --parts 1 --out DIR [--res 1 --samples 64]
"""
import sys, os, math, random, time
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from sk.util import Track, n1, fbm, smooth, smoother, ease_out, back_out, clamp, lerp, principled, hexc, uv_sphere, mesh_obj, linear_keys
from sk.nina import Nina, REST, HC, HR, MOUTH_D, GRIP_TOP_REST, LENS_REST, CHAINS
from sk.pose import base_pose, base_face, Chain
from sk import world as Wd

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d):
    return A[A.index(k) + 1] if k in A else d
FRAMES = arg("--frames", "1-150")
PART, PARTS = int(arg("--part", "0")), int(arg("--parts", "1"))
OUT = arg("--out", "/tmp/studio")
RES = float(arg("--res", "1"))
SAMPLES = int(arg("--samples", "64"))
FAST = "--fast" in A          # skip heavy bits for quick looks
NOSNOW = "--nosnow" in A      # review version: no snow particles / ground drift
FIXEDCAM = "--fixedcam" in A
STYLE = arg("--style", "v1")   # experimental: toon  # review version: one locked wide camera for all 150 frames
os.makedirs(OUT, exist_ok=True)
T0 = time.time()

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, 150
sc.render.fps = 30
C_SET = bpy.data.collections.new("set"); sc.collection.children.link(C_SET)
C_CHR = bpy.data.collections.new("nina"); sc.collection.children.link(C_CHR)

# ------------------------------------------------------------------ the set
if STYLE == "toon":
    from sk import style as ST
    Wd.pine = ST.stylised_pine
ground = Wd.terrain(C_SET)
tent, tentwind = Wd.tent(C_SET)
Wd.forest(C_SET)
plow, headlights, beacon, lamp_m, beacon_m = Wd.snowplow(C_SET)
Wd.sky(sc, density=0.05 if STYLE != "toon" else 0.024)
if STYLE == "toon":
    ST.mountains(C_SET, Wd.height)
focus = bpy.data.objects.new("snowfocus", None); C_SET.objects.link(focus)
if not NOSNOW:
    Wd.snowfall(C_SET, "snow_far", 6000 if FAST else 32000, (14, 14, 6), 0.0055, focus, seed=1, emit=0.4)
drift, drift_off = Wd.spindrift(C_SET)
if NOSNOW:
    drift.hide_render = True
nina = Nina(C_CHR)

# ------------------------------------------------------------------ lights
def light(name, typ, energy, color, loc=None, rot=None, size=None, angle=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if size is not None:
        ld.size = size if typ == "AREA" else ld.shadow_soft_size
        if typ != "AREA":
            ld.shadow_soft_size = size
    if angle is not None:
        ld.angle = angle
    o = bpy.data.objects.new(name, ld); C_SET.objects.link(o)
    if loc: o.location = loc
    if rot: o.rotation_euler = rot
    return o

moon = light("moon", "SUN", 2.4, hexc("#9db8ff"), rot=(math.radians(58), 0, math.radians(215)), angle=math.radians(4))
fill = light("camfill", "AREA", 30, hexc("#b8ccff"), size=2.5)

# ------------------------------------------------------------------ staging
TH1 = math.radians(-14)                                      # shot 1: three-quarter toward camera, looking screen-left
TH2 = math.atan2(Wd.PLOW_DIR.x, -Wd.PLOW_DIR.y)              # shots 2-3: facing the plow
def fwd_of(th):
    return Vector((math.sin(th), -math.cos(th), 0))
def right_of(th):
    return Vector((-math.cos(th), -math.sin(th), 0))
def feet(P, th, r=(-0.17, -0.04), l=(0.16, 0.07)):
    R = Matrix.Rotation(th, 3, "Z")
    P["foot.R"] = {"pos": R @ Vector((*r, -0.02)), "yaw": th - 0.18}
    P["foot.L"] = {"pos": R @ Vector((*l, -0.02)), "yaw": th + 0.22}

def beam_dir(phi, tilt):
    """Char-space beam direction: phi turns toward the character's right (+), tilt up (+)."""
    return Vector((-math.sin(phi), -math.cos(phi), tilt)).normalized()

def blink(f, f0, dur=5):
    t = (f - f0) / dur
    if t < 0 or t > 1:
        return 0.0
    return smooth(t / 0.35) if t < 0.35 else 1 - smooth((t - 0.35) / 0.65)

def shiver(f, amp=1.0):
    return amp * 0.006 * math.sin(f * 2.1) * (0.6 + 0.4 * math.sin(f * 0.37))

def gust(f):
    return 0.65 + 0.35 * fbm(f / 30 * 1.1, 3.0)

# torch brightness: dies with a flicker, smack pops it back with a flare
def torch_on(f):
    if f < 30:
        return 1.0
    pattern = {30: 1.0, 31: 0.12, 32: 0.85, 33: 0.0, 34: 0.55, 35: 0.05, 36: 0.25}
    if f <= 36:
        return pattern.get(int(f), 0.0)
    if f < 65:
        return 0.0
    if f < 73:
        return 1.0 + 0.5 * math.exp(-(f - 65) / 2.5)
    return 1.0

# key tracks (chest rest space). S1 = shot 1 (1-72), S2 (73-108), S3 (109-150)
RW1 = Track([(1, (-0.33, -0.40, 1.02)), (30, (-0.31, -0.42, 1.00)), (37, (-0.31, -0.42, 1.01)),
             (45, (-0.20, -0.34, 1.24), "b"), (58, (-0.20, -0.33, 1.23)), (63, (-0.21, -0.33, 1.21)),
             (64, (-0.21, -0.33, 1.17), "l"), (66, (-0.22, -0.33, 1.19)), (71, (-0.46, -0.22, 1.10), "o"),
             (72, (-0.47, -0.21, 1.10))])
PHI1 = Track([(1, 0.55), (30, 1.05), (32, 1.10), (36, 1.04)])
LW1 = Track([(1, (0.06, -0.24, 0.98)), (57, (0.06, -0.24, 0.99)), (62, (0.33, -0.16, 1.56), "o"),
             (64, (0.33, -0.16, 1.56))])
LW1_after = Track([(66, (0.0, -0.42, 1.30)), (70, (0.12, -0.30, 1.60), "o"), (72, (0.12, -0.30, 1.61))])
SP1 = Track([(1, (0.17, 0.07, 0.0)), (36, (0.17, 0.06, 0.0)), (45, (0.10, 0.02, -0.06), "b"), (58, (0.12, 0.0, -0.08)),
             (63, (0.10, 0.06, 0.12)), (64, (0.14, 0.0, -0.05), "l"), (66, (0.13, 0.0, -0.03)), (70, (-0.10, -0.06, 0.20), "o"),
             (72, (-0.11, -0.06, 0.21))])
NK1 = Track([(1, (0.05, 0, 0.0)), (36, (0.0, 0, 0)), (45, (0.16, 0.10, -0.05), "b"), (58, (0.18, 0.12, -0.05)),
             (64, (0.18, 0.12, -0.05)), (65, (0.18, 0.1, -0.05)), (68, (-0.30, -0.18, 0.35), "o"), (72, (-0.30, -0.20, 0.38))])

RW2 = Track([(73, (-0.27, -0.42, 1.10)), (92, (-0.25, -0.44, 1.08)), (104, (-0.24, -0.40, 1.00)), (108, (-0.24, -0.40, 0.99))])
PHI2 = Track([(73, 0.55), (91, -0.12), (95, 0.04, "b"), (108, 0.02)])
SP2 = Track([(73, (0.10, 0.0, 0.0)), (92, (0.10, 0.0, 0.0)), (104, (0.24, 0.0, 0.0)), (108, (0.25, 0, 0))])

RW3 = Track([(109, (-0.31, -0.22, 0.86)), (119, (-0.31, -0.22, 0.86)), (124, (-0.26, -0.14, 0.80)), (131, (-0.40, -0.12, 1.78), "b")])
LW3 = Track([(109, (0.29, -0.09, 0.78)), (119, (0.29, -0.09, 0.78)), (124, (0.25, -0.12, 0.80)), (131, (0.40, -0.12, 1.78), "b")])
SP3 = Track([(109, (-0.06, 0, 0)), (119, (-0.06, 0, 0)), (124, (0.14, 0, 0)), (130, (-0.14, 0, 0), "b")])
PEL3 = Track([(109, 0.0), (119, 0.0), (124, -0.08), (129, 0.025, "b"), (134, 0.0)])


def perform(f):
    """Body + face for frame f. Returns P (pose), F (face), extras dict."""
    ex = {"torch": torch_on(f)}
    F = base_face()
    g = gust(f)
    if f <= 72:
        th = TH1
        P = base_pose((0, 0, 0), th)
        feet(P, th)
        sp = SP1(f)
        P["pelvis_off"] = Vector((0.012 * math.sin(f / 13), 0.01, -0.045 + 0.01 * math.sin(f / 9)))
        P["pelvis_rot"] = (0.04, 0.03 * g, 0.0)
        P["spine"] = (sp.x + shiver(f) + 0.012 * math.sin(f / 7.5), sp.y + 0.03 * (g - 0.65), sp.z)
        nk = NK1(f)
        phi = PHI1(f - 4)
        P["neck"] = (nk.x * 0.5, nk.y * 0.5, nk.z * 0.5 + (0.45 * phi if f < 40 else 0))
        P["head"] = (nk.x * 0.5 + shiver(f + 3), nk.y * 0.5, nk.z * 0.5 + (0.25 * phi if f < 40 else 0))
        P["shrug.R"] = 0.06 + (0.12 * smooth((f - 46) / 4) * (1 - smooth((f - 60) / 3)))
        P["shrug.L"] = 0.10 + 0.2 * smooth((f - 58) / 4) * (1 - smooth((f - 64) / 2))
        # right hand: sweeping beam -> inspect (lens toward her face) -> shake -> smack -> jerk away
        rw = RW1(f)
        if f < 37:
            fwd = beam_dir(PHI1(f), -0.16)
        elif f < 66:
            k = smooth((f - 37) / 7)
            fwd = beam_dir(PHI1(36), -0.16).lerp(Vector((0.12, 1.0, 0.10)).normalized(), k).normalized()
        else:
            k = ease_out((f - 66) / 5)
            fwd = Vector((0.12, 1.0, 0.10)).normalized().lerp(Vector((-1.0, -0.15, 0.25)).normalized(), k).normalized()
        if 46 <= f < 57:
            d = 1 - (f - 46) / 11
            ph = 2 * math.pi * (f - 46) / 3.6
            rw = rw + Vector((0.045 * math.sin(ph), 0.0, 0.075 * math.cos(ph))) * d
            fwd = (fwd + Vector((0.35 * math.sin(ph + 1.0), 0, 0.3 * math.cos(ph + 1.0))) * d).normalized()
        if 64 <= f < 68:   # the hit drives the torch down, it springs back
            rw = rw + Vector((0, 0, -0.06 * math.exp(-(f - 64) / 1.3) * math.cos((f - 64) * 1.6)))
        P["hand.R"] = {"wrist": rw, "fwd": fwd, "pole": (-0.7, 0.4, -0.5)}
        # left hand: hug -> wind up -> smack -> shield the eyes
        if f < 64:
            lw = LW1(f)
            if f < 58:
                P["hand.L"] = {"wrist": lw + Vector((0, 0, shiver(f, 3))), "fwd": (-1, -0.2, 0.2), "pole": (0.7, 0.3, -0.5)}
            else:
                P["hand.L"] = {"wrist": lw, "fwd": (-1, 0, 0), "fingers": (0, -1, 0.3), "pole": (0.8, 0.2, -0.3)}
        elif f < 66:
            P["hand.L"] = {"wrist": (0, 0, 0), "fwd": (-1, 0, 0), "fingers": (0, -1, 0), "pole": (0.8, 0.2, -0.3), "smack": True}
        else:
            P["hand.L"] = {"wrist": LW1_after(f), "fwd": (0, 1, 0), "fingers": (-1, 0, -0.15), "pole": (0.8, 0.2, -0.3)}
        # face
        if f < 31:   # cold, determined, teeth chattering
            F["brow"] = {"R": (-0.006, 14), "L": (-0.006, 14)}
            F["lidU"] = {"R": -30, "L": -30}
            F["lidD"] = {"R": -45, "L": -45}
            F["mouth"] = {"grit": 0.55 + 0.25 * math.sin(f * 2.6)}
            F["teeth"] = 0.5
            F["gaze"] = (-0.10 * PHI1(f), -0.08)
        elif f < 46:  # it died?! inspect it
            k = smooth((f - 31) / 6)
            F["brow"] = {"R": (0.012 * k - 0.006 * (1 - k), 14 * (1 - k) - 6 * k), "L": (0.03 * k - 0.006 * (1 - k), 14 * (1 - k) - 14 * k)}
            F["lidU"] = {"R": -30 - 40 * k, "L": -30 - 45 * k}
            F["lidD"] = {"R": -45 - 20 * k, "L": -45 - 20 * k}
            F["mouth"] = {"grit": 0.55 * (1 - k), "o": 0.5 * k}
            F["teeth"] = 0.5 * (1 - k)
            F["gaze"] = (-0.12 * k, -0.05 + 0.02 * k)
            F["pupil"] = 1.0 + 0.15 * k
        elif f < 64:  # shake it, glare at it, wind up
            F["brow"] = {"R": (-0.01, 20), "L": (-0.008, 18)}
            F["lidU"] = {"R": -22, "L": -24}
            F["lidD"] = {"R": -35, "L": -35}
            F["mouth"] = {"grit": 1.0}
            F["teeth"] = 0.55
            F["gaze"] = (-0.15, 0.0)
        else:         # FLASH right in the eyes: squeeze shut, wince
            k = smooth((f - 64.5) / 1.5)
            F["brow"] = {"R": (-0.012 * k, 24 * k), "L": (-0.012 * k, 24 * k)}
            F["lidU"] = {"R": lerp(-70, 92, k), "L": lerp(-70, 92, k)}
            F["lidD"] = {"R": lerp(-50, 25, k), "L": lerp(-50, 25, k)}
            F["mouth"] = {"wince": k, "o": 1 - k}
            F["teeth"] = 0.5 * k
        if f in range(18, 23):
            b = blink(f, 18)
            for s in "RL":
                F["lidU"][s] = lerp(F["lidU"][s], 90, b)
        P["chains_wind"] = Wd.WIND * g
    elif f <= 108:
        th = TH2
        P = base_pose((0, 0, 0), th)
        feet(P, th, (-0.15, 0.02), (0.15, -0.02))
        phi = PHI2(f)
        sp = SP2(f)
        P["pelvis_off"] = Vector((0.0, 0.01 * math.sin(f / 10), -0.03))
        P["pelvis_rot"] = (0.03, 0.0, -0.25 * phi)
        P["spine"] = (sp.x + shiver(f, 0.7), 0.02 * (g - 0.65), -0.45 * phi)
        lag = PHI2(f - 3)
        P["neck"] = (0.05 + 0.5 * (sp.x - 0.1), 0, -0.25 * (lag - phi))
        P["head"] = (0.02 + shiver(f + 2, 0.6), 0, -0.2 * (lag - phi))
        P["hand.R"] = {"wrist": RW2(f), "fwd": beam_dir(phi * 0.45, -0.05), "pole": (-0.7, 0.4, -0.5)}
        P["hand.L"] = {"wrist": (0.14, -0.29, 1.60), "fwd": (0, 1, 0), "fingers": (-1, 0, -0.15), "pole": (0.9, 0.1, -0.2)}
        P["shrug.L"] = 0.12
        F["brow"] = {"R": (0.0, 8), "L": (0.0, 8)}
        F["lidU"] = {"R": -40, "L": -40}
        k = smooth((f - 92) / 6)
        F["lidU"] = {"R": -40 - 30 * k, "L": -40 - 30 * k}
        F["gaze"] = (0.0, 0.05)
        P["chains_wind"] = Wd.WIND * g
    else:
        th = TH2
        P = base_pose((0, 0, 0), th)
        feet(P, th, (-0.15, 0.02), (0.15, -0.02))
        sp = SP3(f)
        pel = PEL3(f)
        wave = max(0.0, f - 131)
        w = math.sin(2 * math.pi * wave / 15) * smooth(wave / 4)
        bounce = -0.022 * abs(math.sin(2 * math.pi * wave / 15)) * smooth(wave / 4)
        P["pelvis_off"] = Vector((0.015 * w, 0, pel + bounce))
        P["pelvis_rot"] = (0.0, 0.05 * w, 0.0)
        P["spine"] = (sp.x, -0.06 * w, 0.05 * w)
        wl = math.sin(2 * math.pi * (wave - 3) / 15) * smooth(wave / 4)
        P["neck"] = (sp.x * -0.4 - 0.05 * smooth((f - 126) / 5), 0.05 * wl, 0)
        P["head"] = (-0.05 * smooth((f - 126) / 5), 0.07 * wl, 0)
        rw, lw = RW3(f), LW3(f)
        up = smooth((f - 124) / 7)
        rw = rw + Vector((0.13 * w, 0, -0.02 * abs(w))) * up
        lw = lw + Vector((0.13 * w, 0, -0.02 * abs(w))) * up
        wl2 = math.sin(2 * math.pi * (wave - 2.5) / 15) * smooth(wave / 4)
        fwd_r = Vector((0, -1, -0.6)).normalized().lerp(Vector((0.55 * wl2, -0.45, 1.0)).normalized(), up).normalized()
        P["hand.R"] = {"wrist": rw, "fwd": fwd_r, "pole": (-0.8, 0.3, -0.4)}
        if up < 0.5:
            P["hand.L"] = {"wrist": lw, "fwd": (-1, -0.2, 0.1), "pole": (0.8, 0.3, -0.4)}
        else:
            P["hand.L"] = {"wrist": lw, "fwd": (-1, 0.0, 0.0), "fingers": (0.35 * wl2, -0.1, 1.0), "pole": (0.8, 0.3, -0.4)}
        P["shrug.R"] = P["shrug.L"] = 0.18 * up
        # face: shock -> double take -> huge grin
        k = smooth((f - 121) / 5)
        F["brow"] = {"R": (0.028, -6 * k), "L": (0.03, -6 * k)}
        F["lidU"] = {"R": lerp(-80, -55, k), "L": lerp(-80, -55, k)}
        F["lidD"] = {"R": lerp(-75, -15, k), "L": lerp(-75, -15, k)}
        F["pupil"] = lerp(0.72, 1.05, k)
        F["mouth"] = {"o": 0.85 * (1 - k), "grin": back_out(clamp((f - 121) / 6))}
        F["teeth"] = 0.36 * k
        F["gaze"] = (0.0, 0.08)
        b = blink(f, 116, 4) if f < 121 else 0
        for s in "RL":
            F["lidU"][s] = lerp(F["lidU"][s], 92, b)
        P["chains_wind"] = Wd.WIND * g * 1.1
    ex["th"] = th
    return P, F, ex


# ------------------------------------------------------------------ bake the performance (every frame)
chains = {"pony": Chain(3, None, stiff=0.06, damp=0.92, drag=0.35, grav=0.8),
          "scarfA": Chain(4, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
          "scarfB": Chain(3, None, stiff=0.03, damp=0.93, drag=0.9, grav=0.6),
          "pom": Chain(1, None, stiff=0.35, damp=0.85, drag=0.15, grav=0.4)}
torch_track = []
for f in range(1, 151):
    if f in (73, 109):          # a cut: reset the springs so nothing snaps across shots
        for c in chains.values():
            c.p = None
    P, F, ex = perform(f)
    out = nina.solve(P)
    hd = P["hand.L"]
    if hd.get("smack"):
        Rh, ph = out["hand.R"]
        top = ph + Rh @ (GRIP_TOP_REST - REST["hand.R"])
        fingers = (fwd_of(ex["th"]) + Vector((0, 0, -0.15))).normalized()
        P["hand.L"] = {"wrist": top + Vector((0, 0, 0.045)) - fingers * 0.065, "world": True, "fwd": -right_of(ex["th"]) * -1,
                       "fingers": fingers, "pole": right_of(ex["th"]) * -1 + Vector((0, 0, -0.4)), "world_pole": True}
        P["hand.L"]["fwd"] = right_of(ex["th"])
        out = nina.solve(P)
        if f == 64:
            ex["contact"] = top
    wind = P["chains_wind"] + Vector((0, 0, 0.6 * n1(f / 8, 5)))
    pts = {}
    for cname, ch in chains.items():
        start, lens, dirs, Rp = nina.chain_anchor(out, cname)
        if ch.lens is None or ch.p is None:
            ch.lens = lens
        pts[cname] = ch.step(start, dirs, wind + Vector((n1(f / 5, hash(cname) % 7), n1(f / 6, 2), 0)) * 2.5, 1 / 30)
    P["chains"] = pts
    out = nina.solve(P)
    nina.key(out, f)
    nina.key_face(F, f)
    nina.key_torch(ex["torch"], f)
    if "contact" in ex:
        contact = ex["contact"]
    # mouth position for breath puffs
    Rh, ph = out["head"]
    torch_track.append((f, ph + Rh @ (HC + MOUTH_D * HR - REST["head"]), ex["th"]))

# ------------------------------------------------------------------ props that react
# breath: a soft volume whose density follows the object's alpha (fades as it drifts)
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
puff_m = principled("puff", (0.95, 0.97, 1.0), 0.6, emit=(0.9, 0.95, 1.0), emit_s=0.3)
rnd = random.Random(3)
def puff(name, f0, at, vel, life, r0, r1, mat=None):
    v, fc = uv_sphere(1, 16, 10)
    v = [p * (1 + 0.25 * n1(p.x * 3 + p.y * 2, p.z * 4)) for p in v]
    ob = mesh_obj(name, v, fc, mat or puff_m, coll=C_SET)
    ob.cycles.use_motion_blur = True
    for f in range(max(1, f0 - 1), min(150, f0 + life) + 1):
        t = (f - f0) / life
        a = 0.0 if f < f0 else (1 - t) ** 1.5 * smooth(t / 0.15)
        ob.location = Vector(at) + vel * max(0, f - f0) / 30 + Vector((0, 0, 0.2 * t * t))
        s = (r0 + (r1 - r0) * ease_out(t)) * (0.0 if f < f0 or f >= f0 + life else 1.0)
        ob.scale = (s, s, s)
        ob.color = (1, 1, 1, a)
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("scale", frame=f); ob.keyframe_insert("color", frame=f)
    ob.hide_render = False
    return ob

# breath clouds (cold air) every ~1.1 s, blown by the wind
for f0 in (8, 41, 78, 100, 112):
    _, mpos, th = torch_track[f0 - 1]
    puff(f"breath{f0}", f0, mpos + fwd_of(th) * 0.06 + Vector((0, 0, -0.02)), Wd.WIND * 0.25 + fwd_of(th) * 0.4, 26, 0.03, 0.09, breath_m)
# snow knocked off the torch by the smack
for i in range(22):
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.2, 1.2))).normalized()
    puff(f"smack{i}", 64, contact + d * 0.03, d * rnd.uniform(0.6, 1.6) + Wd.WIND * 0.15, rnd.randint(9, 16), 0.006, 0.018)

# tent wind: scroll the flutter noise with the wind (gusty)
for f in range(1, 151, 2):
    tentwind.location = -Wd.WIND * f / 30 * 0.12 + Vector((0, 0, 0.3 * math.sin(f / 7)))
    tentwind.keyframe_insert("location", frame=f)
# spindrift scroll
for f in (1, 150):
    drift_off.inputs[0].default_value = -f / 30 * 1.3
    drift_off.inputs[1].default_value = f / 30 * 0.35
    drift_off.inputs[0].keyframe_insert("default_value", frame=f)
    drift_off.inputs[1].keyframe_insert("default_value", frame=f)

# snowplow: off/hidden by fog until shot 2, then headlights burn through the storm and it creeps closer
for f in range(1, 151):
    dist = 36 - 9.0 * smooth((f - 86) / 64)
    pos = Wd.PLOW_DIR * dist
    pos.z = Wd.height(pos.x, pos.y)
    plow.location = pos
    plow.rotation_euler = (0, 0, math.atan2(Wd.PLOW_DIR.y, Wd.PLOW_DIR.x) - math.pi / 2)
    plow.keyframe_insert("location", frame=f); plow.keyframe_insert("rotation_euler", frame=f)
    on = smooth((f - 86) / 14)
    for h in headlights:
        h.data.energy = 25000 * on
        h.data.keyframe_insert("energy", frame=f)
    glass = bpy.data.materials["plow_glass"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    glass.default_value = 1.5 * on
    glass.keyframe_insert("default_value", frame=f)
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 60 * on
    lamp_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    bon = smooth((f - 90) / 6)
    beacon.data.energy = 16000 * bon
    beacon.data.keyframe_insert("energy", frame=f)
    beacon.rotation_euler = (math.radians(-80), 0, f / 30 * 2 * math.pi * 1.1)
    beacon.keyframe_insert("rotation_euler", frame=f)
    beacon_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 80 * bon * (0.55 + 0.45 * max(0, math.cos(f / 30 * 2 * math.pi * 1.1)))
    beacon_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

# ------------------------------------------------------------------ cameras
def cam(name, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); C_SET.objects.link(c)
    c.data.lens = lens
    c.data.sensor_fit = "VERTICAL"; c.data.sensor_height = 36
    c.data.dof.use_dof = True
    c.data.clip_start = 0.05; c.data.clip_end = 400
    return c

def look(c, f, pos, tgt, focus_d=None, fstop=2.4, roll=0.0):
    c.location = pos
    q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)
    c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
    c.data.dof.focus_distance = focus_d if focus_d else (Vector(tgt) - Vector(pos)).length
    c.data.dof.aperture_fstop = fstop
    c.data.dof.keyframe_insert("focus_distance", frame=f); c.data.dof.keyframe_insert("aperture_fstop", frame=f)

def hand_noise(f, amp=0.006, seed=0):
    return Vector((fbm(f / 22, seed), fbm(f / 25, seed + 1), fbm(f / 19, seed + 2))) * amp

def ground_z(x, y):
    return Wd.height(x, y)

c1, c2, c3 = cam("cam1", 32), cam("cam2", 35), cam("cam3", 30)
head_of = {f: torch_track[f - 1][1] for f in range(1, 151)}
for f in range(1, 73):
    t = smoother((f - 1) / 71)
    pos = Vector((1.78, -3.0, 0)).lerp(Vector((1.25, -2.12, 0)), t)
    pos.z = ground_z(pos.x, pos.y) + 0.85 + 0.15 * t
    tgt = Vector((0.15, 0.0, 1.0)).lerp(Vector((-0.08, 0.0, 1.24)), smooth((f - 30) / 20))
    shake = Vector((0, 0, 0))
    if f >= 64:
        e = math.exp(-(f - 64) / 3.0)
        shake = Vector((n1(f * 0.9, 11), n1(f * 0.9, 12), n1(f * 0.9, 13))) * 0.035 * e
    pos = pos + hand_noise(f, 0.01, 0) + shake
    head = head_of[f]
    look(c1, f, pos, tgt + shake * 0.6, focus_d=(head - pos).length, fstop=2.0, roll=0.01 * n1(f / 30, 4))
F2 = fwd_of(TH2); R2 = right_of(TH2)
for f in range(73, 109):
    t = smoother((f - 73) / 35)
    back = 2.7 - 0.55 * t
    pos = -F2 * back + R2 * 0.75 + Vector((0, 0, 1.80 - 0.08 * t))
    tgt = F2 * 25 + Vector((0, 0, 0.55))
    fd = lerp(back + 0.05, 28.0, smooth((f - 92) / 9))
    look(c2, f, pos + hand_noise(f, 0.008, 3), tgt, focus_d=fd, fstop=4.0, roll=-0.015)
for f in range(109, 151):
    t = smoother((f - 109) / 41)
    ang = math.radians(38 + 6 * t)
    d = Vector((F2.x * math.cos(ang) - F2.y * math.sin(ang), F2.x * math.sin(ang) + F2.y * math.cos(ang), 0))
    dist = 2.6 - 0.5 * t
    pos = d * dist + Vector((0, 0, 0.72 + 0.12 * t))
    pos.z += ground_z(pos.x, pos.y) * 0.5
    tgt = Vector((0, 0, 1.28 + 0.12 * smooth((f - 124) / 8)))
    if f >= 124:
        e = math.exp(-(f - 124) / 6.0)
        tgt = tgt + Vector((0, 0, 0.03 * math.sin((f - 124) * 0.9) * e))
    head = head_of[f]
    look(c3, f, pos + hand_noise(f, 0.007, 6), tgt, focus_d=(head - pos).length, fstop=2.0)
for c in (c1, c2, c3):
    linear_keys(c); linear_keys(c.data)
for f, c in ((1, c1), (73, c2), (109, c3)):
    m = sc.timeline_markers.new(c.name, frame=f); m.camera = c
sc.camera = c1
if FIXEDCAM:
    for m in list(sc.timeline_markers):
        sc.timeline_markers.remove(m)
    c0 = cam("cam_fixed", 28)
    p0 = Vector((2.6, -3.3, 0))
    p0.z = ground_z(p0.x, p0.y) + 1.05
    for f in (1, 150):
        look(c0, f, p0, Vector((-0.1, 0.0, 0.95)), focus_d=(p0 - Vector((0, 0, 1.0))).length, fstop=5.6)
    sc.camera = c0
# the snow box and the soft camera fill ride along with the active camera
for f in range(1, 151):
    c = c1 if f < 73 else c2 if f < 109 else c3
    sc.frame_set(f) if False else None
    loc = c.location  # placeholder, we key from the camera's own keys below
for c, (f0, f1) in (((c0, (1, 150)),) if FIXEDCAM else ((c1, (1, 72)), (c2, (73, 108)), (c3, (109, 150)))):
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        focus.location = c.matrix_world.translation.copy()
        focus.keyframe_insert("location", frame=f)
        fill.matrix_world = c.matrix_world @ Matrix.Translation((0.9, 0.7, 0.4))
        fill.rotation_mode = "QUATERNION"
        fill.rotation_quaternion = (Vector((0, 0, 1.25)) - fill.location).to_track_quat("-Z", "Y")
        fill.keyframe_insert("location", frame=f); fill.keyframe_insert("rotation_quaternion", frame=f)
        e = {1: 60, 73: 30, 109: 40}[f0]
        fill.data.energy = e
        fill.data.keyframe_insert("energy", frame=f)
for ob in (focus, fill):
    if ob.animation_data and ob.animation_data.action:
        try:
            curves = ob.animation_data.action.fcurves
        except AttributeError:
            curves = [fc for layer in ob.animation_data.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
        for fc in curves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
for ob in [nina.arm] + list(C_CHR.objects):
    linear_keys(ob)
    if getattr(ob, "data", None) is not None and hasattr(ob.data, "shape_keys") and ob.data.shape_keys:
        linear_keys(ob.data.shape_keys)

# ------------------------------------------------------------------ render settings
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
# compositor: bloom on the lights, a touch of lens dispersion
sc.use_nodes = True
tree = sc.node_tree
for n in list(tree.nodes):
    tree.nodes.remove(n)
rl = tree.nodes.new("CompositorNodeRLayers")
gl = tree.nodes.new("CompositorNodeGlare")
for k, v in (("glare_type", "FOG_GLOW"), ("quality", "HIGH"), ("threshold", 1.2), ("size", 8), ("mix", -0.55)):
    try:
        setattr(gl, k, v)
    except Exception:
        pass
for k, v in (("Threshold", 1.2), ("Strength", 0.45), ("Size", 0.6)):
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

if STYLE == "toon":
    ST.matte_everything()
    ST.shrink_glints()
    ST.outline_scene(C_CHR)
print(f"SCENE BUILT in {time.time() - T0:.1f}s")
if "--blend" in A:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "demo.blend"))

# ------------------------------------------------------------------ render my share of the frames
def parse(fr):
    out = []
    for part in fr.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out
todo = parse(FRAMES)
chunk = math.ceil(len(todo) / PARTS)
mine = todo[PART * chunk:(PART + 1) * chunk]
for f in mine:
    t = time.time()
    sc.frame_set(f)
    r.filepath = os.path.join(OUT, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
print(f"ALL DONE {time.time() - T0:.1f}s")
