"""Stick Happens CINEMATIC BENCHMARK v3 (owner, 2026-12-21: character B (head 0.87) approved as the standard; "build
one exceptional 15-second cinematic sequence ... an entertaining cinematic sequence, not another technical animation
demonstration"). The rig is NOT rebuilt (rig.py v2 as approved). This file is the INTERIOR (frames 50-360); frames
1-49 are the exterior of the sinking liner (hybrid/.../ship.py --sink --flicker). Native 1080 x 1920, 24 fps.

The ship is going down by the bow: the whole interior is pitched THETA degrees (a ROOT empty), the water stays level
(world planes), so every shot shows the slope and the water line climbing the corridor.

Screen time (narrator take, run 50924606937, played from 0.30 s):
  0.00  EXT  the liner in the storm, bow under, windows dying       "The cruise ship was sinking,
  2.04  S1   the corridor from uphill: lights die one by one         and the lights kept dying."
  3.70  S2   low lead dolly: he sprints uphill out of the water      "You ran...
  4.75  S3   the slip: feet fly, he slams down, slides backward      and slipped."
  5.95  S4   his hand catches the handle of 114, feet in the water   "A door handle saved you."
  7.30  S5a  inside 114: a kid on the bed, screaming                 "Behind it, a kid was screaming."
  8.68  S5b  the door bursts open; the kid leaps; he catches him
 10.62  S6   the run uphill, the surge chasing, a suitcase rockets   "You grabbed him and ran uphill."
 12.30  S7a  top of the stairs: the leap onto the steps
 13.02  S7b  from the water: the wave stops one step below them     "The water missed you by one step."
  blender -b -P bench3.py -- --a 50 --b 360 --out DIR --faces DIR [--res 1.0 --samples 24] [--check 1] [--list f,f]
"""
import os, sys, math, random, bisect
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__))
EP = os.path.join(HERE, "..", "hybrid", "episodes", "sinking_ship_ep001", "blender")
av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARGS = {av[i].lstrip("-"): av[i + 1] for i in range(0, len(av) - 1, 2)}
sys.argv = [sys.argv[0], "--", "--shot", "0", "--a", ARGS.get("a", "50"), "--b", ARGS.get("b", "50"), "--cards", "none",
            "--out", ARGS.get("out", "out"), "--res", ARGS.get("res", "1.0"), "--samples", ARGS.get("samples", "24")]
exec(open(os.path.join(EP, "opening.py")).read().split("# ================================================================ SHOT 1")[0])
_ep = open(os.path.join(EP, "episode.py")).read()
exec(_ep[_ep.index("def mat_noise_col"):_ep.index("\nSTEP = int(")])
sys.path.insert(0, HERE)
import json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
from rig import Char, ease, seg_dist, pchip
from dress import model, pbr_tex, bevel, suitcase, foam, lens as lens_fx

FPS, NFR, F0 = (30 if ARGS.get("warp") or ARGS.get("scene") else 24), 360, 50                 # frames 1-49 = the exterior (ship.py)
HS = float(ARGS.get("hs", "0.87"))         # owner 2026-12-21: character B, head 0.87 = the standard
FACES = ARGS.get("faces", "faces")
CAST = json.load(open(os.path.join(HERE, "cast.json")))
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NFR
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.2 * FPS / 24
sc.render.motion_blur_position = "START"
sc.view_settings.exposure = float(ARGS.get("ev", "0.35"))
sc.render.use_persistent_data = True
world((0.006, 0.008, 0.012), 1.0)
RND = random.Random(11)
import water as _w; _w.Sea.rate = 24 / FPS          # pushes are per frame: the same water at any frame rate
TT = [f / FPS for f in range(NFR)]
T_END = 359 / 24                         # end of the action in story time (not of the frame count)
if ARGS.get("warp"):                        # the middle act of the full episode: the same action re-timed to the full take (frames = episode frames)
    _Q = [a for a, b in json.load(open(os.path.join(HERE, "ep", "cues.json")))["phrases"]]
    _K = [(_Q[8] - 0.12, 2.04), (_Q[9] - 0.1, 3.7), (_Q[10] - 0.08, 4.75), (_Q[11] - 0.1, 5.95), (_Q[12] - 0.12, 7.3), (_Q[12] + 1.38, 8.68), (_Q[13] + 0.28, 10.32),
          (_Q[13] + 0.83, 10.86), (_Q[14] + 0.48, 12.3), (_Q[14] + 1.13, 13.02), (_Q[15] - 0.22, 14.2)]
    E0, E1 = math.ceil(_K[0][0] * FPS - 1e-6), math.ceil(_K[-1][0] * FPS - 1e-6) - 1

    def warp(t):
        k = max(0, min(len(_K) - 2, bisect.bisect_right([a for a, b in _K], t) - 1)); (a, p), (b, q) = _K[k], _K[k + 1]; return p + (q - p) * (t - a) / (b - a)
    F0, NFR = 1, E1 - E0 + 1; TT = [warp((E0 + i) / FPS) for i in range(NFR)]
    if ARGS.get("list"): ARGS["list"] = ",".join(str(int(x) - E0 + 1) for x in ARGS["list"].split(","))
    else: ARGS["a"], ARGS["b"] = str(int(ARGS["a"]) - E0 + 1), str(int(ARGS["b"]) - E0 + 1)

# ------------------------------------------------------------------ the tilt: ship coordinates -> world
THETA = math.radians(8.0); ST, CT = math.sin(THETA), math.cos(THETA)
ROOT = empty("SHIP_ROOT", (0, 0, 0), (THETA, 0, 0))


def S2W(p):
    p = Vector(p); return Vector((p.x, p.y * CT - p.z * ST, p.y * ST + p.z * CT))


def W2S(p):
    p = Vector(p); return Vector((p.x, p.y * CT + p.z * ST, -p.y * ST + p.z * CT))


# the water line: YE(t) = how far up the corridor floor (ship y) the level water reaches; world level W = YE sin(theta)
_YE = [(0.0, -4.0), (2.04, -3.9), (3.7, -3.3), (4.8, -2.4), (5.6, -1.2), (6.0, -0.55), (7.3, -0.15), (9.9, 0.45),
       (10.4, 0.75), (11.2, 1.4), (11.8, 3.6), (12.3, 6.0), (12.6, 7.2), (12.85, 8.6), (13.12, 14.05), (13.4, 13.55),
       (13.7, 13.7), (15.0, 13.62)]
YE = pchip([a for a, b in _YE], [b for a, b in _YE])


def W(t):
    return YE(t) * ST


def on_water(x, ys, t):
    """ship-frame point on the water surface above ship floor position y = ys"""
    zs = (W(t) - ys * ST) / CT; return Vector((x, ys, zs))


# ------------------------------------------------------------------ materials
def wpos(N, L):
    g = N.new("ShaderNodeNewGeometry"); return g.outputs["Position"]


def carpet_runner():
    m = pbr("runner", (0.2, 0.27, 0.34), 0.92); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    ck = N.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 10.0
    ck.inputs["Color1"].default_value = (0.2, 0.28, 0.35, 1); ck.inputs["Color2"].default_value = (0.17, 0.24, 0.31, 1)
    L.new(mp.outputs["Vector"], ck.inputs["Vector"])
    br = N.new("ShaderNodeTexWave"); br.inputs["Scale"].default_value = 5.0; br.bands_direction = "X"; br.wave_profile = "SAW"
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    br2 = N.new("ShaderNodeTexWave"); br2.inputs["Scale"].default_value = 5.0; br2.bands_direction = "Y"; br2.wave_profile = "SAW"
    L.new(mp.outputs["Vector"], br2.inputs["Vector"])
    mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"; L.new(br.outputs["Fac"], mn.inputs[0]); L.new(br2.outputs["Fac"], mn.inputs[1])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.0; cr.inputs["From Max"].default_value = 0.05
    L.new(mn.outputs["Value"], cr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(cr.outputs["Result"], mx.inputs[0])
    mx.inputs[6].default_value = (0.5, 0.36, 0.14, 1); L.new(ck.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 160; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; L.new(nz.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wallpaper():
    m = pbr("wallpaper", (0.8, 0.72, 0.58), 0.6); N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 2.2; wv.inputs["Distortion"].default_value = 0.3; wv.inputs["Detail"].default_value = 1.0
    L.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(wv.outputs["Fac"], mx.inputs[0])
    mx.inputs[6].default_value = (0.8, 0.72, 0.58, 1); mx.inputs[7].default_value = (0.72, 0.62, 0.48, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    # a damp line: the paper darkens near the floor (water wicking up)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    return m


M_RUN = carpet_runner(); M_PAPERW = wallpaper()
M_PAPERW = pbr_tex("plaster", "plaster_wall", 0.9, (0.62, 0.56, 0.46))                       # real textures (CC0)
M_PANEL = pbr_tex("panelwood", "wood_floor", 0.55, (0.5, 0.33, 0.22), rough=0.6, coat=0.35)
M_FLOORWOOD = pbr_tex("floorwood", "wood_floor", 0.8, (0.55, 0.4, 0.3), rough=0.6, coat=0.4)
M_CEIL = pbr_tex("ceilpaint", "metal_painted", 0.6, (0.42, 0.42, 0.42))
M_GOLD = pbr("gold", (0.75, 0.55, 0.22), 0.3, metal=1.0)
M_WATER = water_mat("puddle", (0.6, 0.66, 0.66), ripple=35.0, strength=0.1)
M_WATER.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.38     # a wet sheen on the carpet, not chrome
M_WATER.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.12
M_WATER.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.85
M_FLOOD = water_mat("flood", (0.3, 0.52, 0.5), ripple=4.0, strength=0.35)     # murky sea water: you see the floor go under
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.07
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.35
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.5      # murky: the floor fades under it
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.1, 0.1, 1)
M_FOAM = pbr("foam", (0.85, 0.92, 0.95), 0.45, trans=0.35, emit=(0.5, 0.6, 0.65), estr=0.15)
M_DROP = pbr("drop", (0.95, 0.98, 1.0), 0.02, trans=1.0, ior=1.33)
M_RING = pbr("ring", (0.9, 0.96, 1.0), 0.3, trans=0.5, ior=1.33)
M_SPARK = pbr("spark", (1.0, 0.6, 0.2), 0.5, emit=(1.0, 0.55, 0.15), estr=40.0)
M_ALARM = pbr("alarm", (0.4, 0.02, 0.02), 0.3, emit=(1.0, 0.05, 0.03), estr=0.0)
M_PIPE = pbr("pipe", (0.45, 0.46, 0.45), 0.35, metal=0.9)
M_STRIP = pbr("floorstrip", (0.1, 0.4, 0.15), 0.4, emit=(0.2, 1.0, 0.35), estr=6.0)
M_EXIT = pbr("exit", (0.1, 0.9, 0.3), 0.3, emit=(0.15, 1.0, 0.35), estr=12)
M_STAIR = pbr_tex("stair", "metal_painted", 1.3, (1.15, 1.35, 1.5), rough=0.8, bump=1.0)
M_RISER = pbr_tex("riser", "plaster_wall", 1.2, (0.66, 0.64, 0.58))
M_NOSE = pbr("nosing", (0.75, 0.5, 0.05), 0.45, emit=(1.0, 0.65, 0.08), estr=0.12)
M_CABW = pbr_tex("cabwall", "plaster_wall", 0.9, (0.42, 0.5, 0.56))
M_ORANGE = pbr("lifering", (0.95, 0.3, 0.05), 0.45, coat=0.3)
M_WHITE = pbr("white", (0.9, 0.9, 0.88), 0.5)
WATER_MATS = (M_WATER, M_FLOOD); foam(M_FLOOD)

# ------------------------------------------------------------------ the corridor (ship frame, parented to ROOT)
Wd, Hh, Y0, YC, YT = 2.2, 2.35, -9.8, 9.0, 12.0          # YC: the corridor ends at the stairs; YT: the stairwell's back wall
L_ = YC - Y0; YM = (Y0 + YC) / 2
SHIP = []


def S(o):
    SHIP.append(o); return o


S(box("floor", (Wd, L_, 0.04), (0, YM, -0.02), M_FLOORWOOD))
S(box("runner", (1.5, L_, 0.006), (0, YM, 0.003), M_RUN))
for sx in (-1, 1):
    S(box("runner_edge", (0.03, L_, 0.007), (sx * 0.74, YM, 0.0035), M_GOLD))
S(box("ceil", (Wd, L_, 0.04), (0, YM, Hh + 0.02), M_CEIL))
for k in range(int(L_ / 1.3)):
    S(box("beam", (Wd, 0.09, 0.12), (0, Y0 + 0.6 + k * 1.3, Hh - 0.05), pbr("beam", (0.6, 0.56, 0.5), 0.6)))


def wall_run(side, a_, b_, h=Hh):
    x = side * 1.14
    S(box("wall", (0.08, b_ - a_, h), (x, (a_ + b_) / 2, h / 2), M_PAPERW))
    S(box("wains", (0.02, b_ - a_, 0.95), (x - side * 0.05, (a_ + b_) / 2, 0.475), M_PANEL))
    S(box("skirt", (0.03, b_ - a_, 0.1), (x - side * 0.065, (a_ + b_) / 2, 0.05), M_WOOD))
    S(cyl("rail", 0.025, b_ - a_, (x - side * 0.1, (a_ + b_) / 2, 0.95), M_BRASS, rot=(math.pi / 2, 0, 0)))
    for y_ in [a_ + 0.3 + 0.65 * k for k in range(int((b_ - a_ - 0.3) / 0.65) + 1)]:
        S(box("bracket", (0.08, 0.025, 0.025), (x - side * 0.07, y_, 0.95), M_BRASS))
        S(box("strip", (0.012, 0.18, 0.02), (x - side * 0.08, y_ + 0.3, 0.13), M_STRIP))   # emergency path lights


wall_run(1, Y0, YC)
wall_run(-1, Y0, -0.05); wall_run(-1, 0.87, YC)
S(box("lintel", (0.08, 0.92, Hh - 2.07), (-1.14, 0.41, 2.07 + (Hh - 2.07) / 2), M_PAPERW))
for y_ in (-0.05, 0.87):
    S(box("jamb", (0.12, 0.06, 2.07), (-1.12, y_, 1.035), pbr("jamb", (0.55, 0.42, 0.28), 0.4, coat=0.3)))
S(box("sill", (0.14, 0.92, 0.02), (-1.13, 0.41, 0.01), M_BRASS))
HG = Vector((-1.08, 0.0, 0.0)); LEAF = 0.82
DOOR = S(empty("DOOR", tuple(HG)))
M_DOOR = pbr("door", (0.84, 0.8, 0.72), 0.45, coat=0.3)
box("leaf", (0.045, LEAF, 2.02), (0, LEAF / 2, 1.02), M_DOOR, DOOR)
box("kick", (0.05, LEAF, 0.16), (0, LEAF / 2, 0.1), M_STEEL, DOOR)
for sx in (1, -1):
    box("handle", (0.03, 0.15, 0.025), (sx * 0.065, 0.69, 1.0), M_BRASS, DOOR)
    box("rose", (0.02, 0.05, 0.05), (sx * 0.035, 0.74, 1.0), M_BRASS, DOOR)
box("numplate", (0.01, 0.16, 0.07), (0.03, 0.41, 1.62), M_BRASS, DOOR)
text("114", (0.04, 0.41, 1.62), 0.05, M_INK, DOOR, rot=(math.pi / 2, 0, math.pi / 2))
for k, y_ in enumerate((-7.2, -4.4, 3.4, 6.2)):
    h_, d_ = cabin_door(None, (-1.08 if k % 2 else 1.08, y_, 0), (math.pi / 2) if k % 2 else (-math.pi / 2), with_map=False, number=str(108 + k * 2))
    S(h_)
S(box("endwall", (Wd, 0.08, Hh), (0, Y0, Hh / 2), M_PAPERW))
S(cyl("pipe", 0.05, L_, (0.86, YM, Hh - 0.16), M_PIPE, rot=(math.pi / 2, 0, 0), verts=16))

# the stairs up to the next deck (the way out)
NST, RISE, RUN = 9, 0.18, 0.3
for k in range(NST):
    S(box("step", (Wd, RUN, RISE * (k + 1)), (0, YC + RUN * (k + 0.5), RISE * (k + 1) / 2), M_STAIR))
    S(box("riser", (Wd - 0.02, 0.008, RISE - 0.012), (0, YC + RUN * k - 0.003, RISE * (k + 0.5)), M_RISER))   # light risers: black legs read
    S(box("nose", (Wd - 0.1, 0.04, 0.012), (0, YC + RUN * k + 0.02, RISE * (k + 1) + 0.006), M_NOSE))
STEP_TOP = lambda y: RISE * (int((y - YC) / RUN) + 1) if y >= YC else 0.0
HS_TOP = 4.4
for sx in (-1, 1):
    S(box("st_wall", (0.08, YT - YC, HS_TOP), (sx * 1.14, (YC + YT) / 2, HS_TOP / 2), M_PAPERW))
    S(cyl("st_rail", 0.025, math.hypot(YT - YC, NST * RISE), (sx * 1.04, (YC + YT) / 2, 0.95 + NST * RISE / 2), M_BRASS,
          rot=(math.pi / 2 - math.atan2(NST * RISE, YT - YC), 0, 0)))
S(box("st_back", (Wd, 0.08, HS_TOP), (0, YT, HS_TOP / 2), M_PAPERW))
S(box("st_ceil", (Wd, YT - YC, 0.04), (0, (YC + YT) / 2, HS_TOP), M_CEIL))
S(box("header", (Wd, 0.1, HS_TOP - Hh), (0, YC, Hh + (HS_TOP - Hh) / 2), M_PAPERW))
S(box("landing", (Wd, YT - YC - NST * RUN, NST * RISE), (0, (YC + NST * RUN + YT) / 2, NST * RISE / 2), M_STAIR))
S(box("deckdoor", (0.9, 0.05, 2.0), (0, YT - 0.05, NST * RISE + 1.0), pbr("ddoor", (0.6, 0.62, 0.64), 0.4, metal=0.5)))
S(box("exit_box", (0.8, 0.06, 0.26), (0, YC - 0.07, 2.62), pbr("exitbox", (0.05, 0.05, 0.05), 0.4)))
S(text("EXIT", (0, YC - 0.11, 2.62), 0.17, M_EXIT, rot=(math.pi / 2, 0, 0)))
S(box("deck_sign", (0.9, 0.04, 0.28), (0, YT - 0.1, NST * RISE + 2.25), pbr("dsign", (0.05, 0.1, 0.35), 0.4)))
S(text("DECK 6", (0, YT - 0.13, NST * RISE + 2.25), 0.15, pbr("dtext", (0.95, 0.95, 0.9), 0.4, emit=(1, 1, 0.95), estr=2), rot=(math.pi / 2, 0, 0)))
S(light("POINT", (0, YC - 0.4, 2.45), 25, (0.25, 1.0, 0.4), size=0.15))
S(light("AREA", (0, YC + 1.6, HS_TOP - 0.1), 85, (1.0, 0.85, 0.7), size=1.0))     # the stairwell is still lit: hope


def puddle(name, cx, cy, rx, ry, seed, mat=M_WATER, z=0.008):
    rr = random.Random(seed); ph = [rr.uniform(0, 6.28) for _ in range(4)]
    def fn(u, v):
        th = u * 2 * math.pi; w = 1 + 0.14 * math.sin(3 * th + ph[0]) + 0.08 * math.sin(5 * th + ph[1]) + 0.05 * math.sin(9 * th + ph[2])
        return (cx + math.cos(th) * rx * w * v, cy + math.sin(th) * ry * w * v, z)
    return S(grid(name, 64, 5, fn, mat))


P_SLIP = Vector((-0.1, 1.75, 0))
puddle("slick", P_SLIP.x, P_SLIP.y, 0.6, 0.9, 3, mat=pbr("wetcarpet", (0.035, 0.055, 0.075), 0.16, coat=0.6), z=0.007)   # soaked carpet

# ------------------------------------------------------------------ the cabin (114)
S(box("c_floor", (2.9, 3.4, 0.04), (-2.62, 0.4, -0.02), M_FLOORWOOD))
S(box("c_ceil", (2.9, 3.4, 0.04), (-2.62, 0.4, 2.3), M_CEIL))
S(box("c_back", (0.08, 3.4, 2.35), (-4.1, 0.4, 1.17), M_CABW))
for y_ in (-1.3, 2.1):
    S(box("c_side", (2.9, 0.08, 2.35), (-2.62, y_, 1.17), M_CABW))
BED = (-3.0, 1.35, 1.9, 0.95)
S(box("bed", (1.9, 0.95, 0.45), (BED[0], BED[1], 0.22), M_WOOD)); S(box("mattress", (1.85, 0.9, 0.16), (BED[0], BED[1], 0.53), M_LINEN))
S(bevel(box("pillow", (0.38, 0.62, 0.17), (-3.75, 1.35, 0.67), M_PILLOW), 0.075, 5)); S(box("throw", (0.7, 0.92, 0.04), (-3.3, 1.35, 0.62), M_THROW))
S(box("headboard", (0.08, 1.0, 0.9), (-3.98, 1.35, 0.75), M_WOOD))
S(cyl("porthole", 0.24, 0.05, (-4.05, 0.0, 1.45), pbr("storm", (0.02, 0.03, 0.06), 0.2, emit=(0.15, 0.25, 0.45), estr=1.5), rot=(0, math.pi / 2, 0)))
S(cyl("port_ring", 0.28, 0.04, (-4.03, 0.0, 1.45), M_BRASS, rot=(0, math.pi / 2, 0)))
LIGHTNING = S(light("POINT", (-4.4, 0.0, 1.5), 0.0, (0.75, 0.85, 1.0), size=0.3))
S(box("nightstand", (0.4, 0.4, 0.55), (-3.75, 1.75, 0.27), M_WOOD))
S(cyl("lamp", 0.12, 0.22, (-3.75, 1.75, 0.68), M_SHADE))
LAMP = S(light("POINT", (-3.75, 1.75, 0.8), 35, (1.0, 0.62, 0.32), size=0.1))
CAB = S(light("AREA", (-2.6, 0.2, 2.2), 13, (0.45, 0.62, 1.0), size=1.2))
S(light("POINT", (-3.85, 0.0, 1.45), 18, (0.45, 0.6, 1.0), size=0.25))             # cold storm light through the porthole


# ------------------------------------------------------------------ dressing: things that tell the story
def put(rel, h, loc, yaw=0.0, tilt=(0, 0)):
    e = S(model(rel, h)); e.location = loc; e.rotation_euler = (tilt[0], tilt[1], math.radians(yaw)); return e


SIGN = put("WetFloorSign_01", 0.63, (0.76, 1.7, 0), 160)                       # nobody reads it: he slips right beside it

put("ArmChair_01", 1.0, (-3.6, -0.75, 0), 60, (0.0, 0.12))
put("alarm_clock_01", 0.17, (-3.62, 1.92, 0.55), 40)
put("Lantern_01", 0.3, (-3.88, 1.92, 0.55), 0)
M_FRAME = pbr("frame", (0.5, 0.34, 0.12), 0.3, metal=0.8)
M_ART = [pbr(f"art{i}", c, 0.6) for i, c in enumerate(((0.1, 0.22, 0.34), (0.42, 0.24, 0.1), (0.12, 0.28, 0.2)))]
for k, (sd_, y_) in enumerate(((1, -1.2), (1, 1.4), (-1, 2.3), (1, 4.5), (-1, 5.0), (1, 7.4), (-1, 7.7))):   # pictures hang plumb: the walls tilt, they don't
    f_ = S(empty("frame", (sd_ * 1.085, y_, 1.55), (-THETA * 1.6 + 0.05 * (k % 3 - 1), 0, 0)))
    bevel(box("fr", (0.03, 0.62, 0.46), (0, 0, 0), M_FRAME, parent=f_), 0.01, 2); box("art", (0.034, 0.52, 0.36), (0, 0, 0), M_WHITE, parent=f_)
    box("art_sea", (0.036, 0.46, 0.13), (0, 0, -0.08), M_ART[k % 3], parent=f_); box("art_sky", (0.036, 0.46, 0.17), (0, 0, 0.07), M_ART[(k + 1) % 3], parent=f_)

for y_ in (0.62,):                                                                   # fire point opposite the door
    S(box("fp_back", (0.02, 0.42, 0.62), (1.09, y_, 1.42), M_WHITE)); S(cyl("ext", 0.075, 0.4, (1.0, y_, 1.36), pbr("extred", (0.55, 0.02, 0.02), 0.25, coat=0.5), verts=24))
    S(cyl("ext_neck", 0.025, 0.08, (1.0, y_, 1.6), M_STEEL, verts=12)); S(box("ext_lever", (0.02, 0.12, 0.02), (1.0, y_, 1.65), M_INK))
# a second porthole behind the kid: the sea is already over it, green light, water streaming in
S(cyl("port2", 0.27, 0.05, (-3.05, 2.05, 1.62), pbr("deep", (0.01, 0.08, 0.08), 0.1, emit=(0.03, 0.42, 0.36), estr=1.6), rot=(math.pi / 2, 0, 0)))
S(cyl("port2_ring", 0.34, 0.045, (-3.05, 2.06, 1.62), M_BRASS, rot=(math.pi / 2, 0, 0)))
S(light("POINT", (-3.05, 1.85, 1.62), 9, (0.1, 0.9, 0.75), size=0.2))
M_CURT = stripes("curtain", (0.36, 0.03, 0.05), (0.2, 0.015, 0.03), 26.0, 0.85, "X", 0.6)
for sx in (-1, 1): S(box("curt", (0.3, 0.05, 1.15), (-3.05 + sx * 0.56, 2.02, 1.55), M_CURT))
S(cyl("curt_rod", 0.018, 1.7, (-3.05, 1.98, 2.14), M_BRASS, rot=(0, math.pi / 2, 0)))

# ------------------------------------------------------------------ light: dying ceiling panels, sconces, emergency red
PANEL_Y = [-8.6, -6.0, -3.4, -0.8, 1.8, 4.4, 7.0]
T_DIE = [1.0, 1.6, 2.5, 2.8, 3.05, 3.3, 3.55]           # they die from the flooded end toward the camera (S1)
ZOMBIE = {3: [(5.95, 6.4), (9.9, 10.6)], 4: [(4.7, 5.3), (11.0, 11.6)], 6: [(12.3, 13.1)]}   # some buzz back on
PANELS = []
for k, y_ in enumerate(PANEL_Y):
    m = pbr(f"panel{k}", (1, 1, 1), 0.4, emit=(1.0, 0.86, 0.68), estr=4.0)
    S(box("panel", (0.5, 0.8, 0.02), (0, y_, Hh - 0.005), m))
    PANELS.append((m, S(light("AREA", (0, y_, Hh - 0.06), 26, (1.0, 0.84, 0.66), size=0.7)), k))
SCONCES = []
for k, y_ in enumerate((-7.5, -4.9, -2.3, 2.9, 5.5, 8.1)):
    m = pbr(f"sconce{k}", (0.95, 0.85, 0.65), 0.6, emit=(1.0, 0.7, 0.4), estr=7.0)
    S(cyl("sconce", 0.06, 0.14, (1.06, y_, 1.62), m, verts=16))
    SCONCES.append((m, S(light("POINT", (0.95, y_, 1.62), 10, (1.0, 0.65, 0.35), size=0.05)), y_))
ALARMS = []
for k, y_ in enumerate((-7.3, -2.1, 3.1, 8.3)):
    S(cyl("alarm", 0.07, 0.08, (0.0, y_, Hh - 0.05), M_ALARM, verts=20))
    ALARMS.append(S(light("POINT", (0.0, y_, Hh - 0.2), 0.0, (1.0, 0.08, 0.04), size=0.08)))
    S(light("AREA", (0.0, y_ + 1.3, Hh - 0.08), 15.0, (1.0, 0.16, 0.08), size=0.9))   # emergency red wash, steady


HOLD = 6 if ARGS.get("warp") else 1


def lit(k, t):
    """panel k brightness 0..1: alive, a dying stutter, dead (a few buzz back on in bursts)"""
    r = random.Random(k * 131 + int(t * 24) // (6 if ARGS.get("warp") else 1) * 7).random()         # full episode: slow flicker, under 3 flashes a second
    td = T_DIE[k]
    if t < td - 0.45: return 0.85 + 0.15 * r
    if t < td: return 1.0 if r > 0.5 else 0.05
    for a, b in ZOMBIE.get(k, []):
        if a <= t <= b: return (1.0 if r > 0.45 else 0.0) * 0.8
    return 0.0


# ------------------------------------------------------------------ the door of 114 (opens OUT into the corridor)
T_YANK = 8.62


def door_a(t):
    if t < T_YANK: return 0.0
    if t < 8.72: return 2.0 * math.sin(math.pi * (t - T_YANK) / 0.1)
    u = t - 8.72
    if u < 0.22: return 102.0 * (u / 0.22) ** 1.6
    return 102.0 - 14.0 * math.exp(-(u - 0.22) * 6.0) * math.sin((u - 0.22) * 14.0)


def e_dir(a):
    a = math.radians(a); return Vector((math.sin(a), math.cos(a), 0))


def n_dir(a):
    a = math.radians(a); return Vector((math.cos(a), -math.sin(a), 0))


def handle(t, k=0.0, a=None):
    a = door_a(t) if a is None else a; return HG + e_dir(a) * (0.72 + k) + n_dir(a) * 0.075 + Vector((0, 0, 1.0))


def deb_pos(t, x, d, ph):
    ys = min(YE(t) - d, YC - 0.35 - 0.1 * d) if YE(t) - d < YC else YC - 0.35
    ys += 0.05 * math.sin(t * 1.3 + ph)
    p = on_water(x + 0.06 * math.sin(t * 0.8 + ph), ys, t); return p


def duck_pos(t):                  # the duck rides the surge and ends at their feet, bobbing at the step edge
    if t < 12.9: return deb_pos(t, 0.0, 0.25, 6.0)
    a = deb_pos(12.9, 0.0, 0.25, 6.0); b = Vector((0.05, YC + 2 * RUN - 0.12, 0))
    u = ease((t - 12.9) / 1.2); p = a.lerp(b, u); z = (W(t) - p.y * ST) / CT
    return Vector((p.x, p.y, z + 0.01 * math.sin(t * 5)))


# ------------------------------------------------------------------ the actors
hero = Char("HERO", CAST, FACES, head_scale=HS); kid = Char("KID", CAST, FACES, head_scale=HS)
H_C = Vector((-1.9, 0.15, 0)); KB = Vector((-3.05, 1.0, 0.61))
T_J0, T_J1 = 9.95, 10.32
LAND = Vector((0.12, 9.98, 4 * RISE))                     # he lands on the 4th step
T_TO, T_LD = 12.45, 12.85                                # take-off, landing


def yaw_to(d):
    return math.degrees(math.atan2(-d[0], d[1]) + math.pi)


def hero_story():
    k = [(0.0, 0.05, -5.2), (3.42, 0.05, -5.2), (3.6, 0.03, -4.75), (3.85, 0.0, -3.7), (4.92, -0.1, 1.55),
         (5.05, -0.18, 1.95), (5.18, -0.25, 2.05),                               # the slip: momentum carries him up
         (5.32, -0.32, 1.9), (5.55, -0.44, 1.35), (5.8, -0.55, 0.7), (5.97, -0.64, 0.5), (6.08, -0.69, 0.42),
         (6.2, -0.7, 0.42), (7.55, -0.7, 0.42), (7.75, -0.66, 0.2), (7.95, -0.62, 0.55), (8.25, -0.58, 1.2), (8.62, -0.58, 1.26),
         (8.78, -0.5, 1.36), (8.95, -0.62, 1.05), (9.1, -0.85, 0.55), (9.25, -1.15, 0.42), (9.45, -1.55, 0.3), (9.6, H_C.x, H_C.y),
         (T_J1, H_C.x, H_C.y), (10.42, -1.85, 0.26), (10.6, -1.45, 0.38), (10.8, -0.85, 0.39), (10.98, -0.3, 0.5),
         (11.2, 0.0, 1.35), (11.6, 0.1, 3.1), (12.3, 0.12, 7.9)]
    k.append((T_TO, 0.12, 8.5))
    for i in range(1, 11):                                                    # the leap onto the stairs
        u = i / 10; t = T_TO + u * (T_LD - T_TO)
        k.append((t, 0.12, 8.5 + (LAND.y - 8.5) * u, LAND.z * u + 0.42 * math.sin(math.pi * u)))
    k += [(13.0, LAND.x, LAND.y, LAND.z), (T_END, LAND.x, LAND.y, LAND.z)]
    hero.path(k)


hero_story()
YAW_KID = yaw_to(KB - H_C)
hero.face_lock = [(4.95, 7.6), (10.34, 10.95)]
hero.face_dir([(0, 180), (4.9, 180), (7.6, 180), (8.2, 250), (8.95, 255), (9.55, YAW_KID), (T_J1, YAW_KID), (10.48, 180),
               (12.9, 180), (13.2, 180), (13.62, 360), (T_END, 360)])
hero.hips([(0, 0.02, 0), (2.4, 0.02, 0), (3.25, 0.03, 2), (3.38, 0.13, 14), (3.5, 0.02, 10), (3.75, 0.0, 0),     # anticipation
           (4.9, 0.0, 0), (4.97, 0.06, -20), (5.08, 0.3, -42), (5.18, 0.64, -30), (5.3, 0.62, -18),            # feet out, slam
           (5.6, 0.62, -26), (5.95, 0.48, -20), (6.05, 0.4, 6), (6.2, 0.43, -4), (7.55, 0.43, -4),               # caught: jolt
           (7.8, 0.3, 18), (8.05, 0.0, 6), (8.35, 0.02, 0), (8.6, 0.08, -18), (8.72, 0.1, -26), (8.85, 0.04, -6),  # yank
           (9.0, 0.0, 0), (9.6, 0.04, 0), (9.85, 0.1, 6), (10.3, 0.1, 6), (10.36, 0.2, 4), (10.5, 0.02, 4),       # catch dip
           (11.2, 0.0, 6), (12.25, 0.0, 6), (12.38, 0.18, 16), (12.48, 0.0, 8), (12.82, 0.0, 4), (12.88, 0.2, 12),
           (13.05, 0.08, 4), (13.3, 0.2, 14), (13.45, 0.04, 2), (13.65, 0.04, 0), (13.9, 0.08, -4), (T_END, 0.06, -3)])
hero.squash([(0, 0), (3.36, 0.08), (3.5, -0.06), (3.62, 0), (5.16, 0), (5.2, 0.22), (5.36, 0), (5.96, 0), (6.02, -0.12),
             (6.14, 0), (10.31, 0), (10.36, 0.12), (10.5, 0), (12.84, 0), (12.9, 0.18), (13.05, 0)])
hero.shake(8.4, 8.7, 0.014)
hero.pop(5.19, 0.12); hero.pop(6.0, 0.08); hero.pop(7.0, 0.07); hero.pop(12.9, 0.08)
hero.expr([(0, "worried"), (2.9, "scared"), (3.3, "terrified"), (3.98, "surprised"), (4.2, "effort"), (4.55, "determined"), (4.93, "surprised"), (5.06, "terrified"),
           (6.02, "effort"), (6.35, "relief"), (7.0, "surprised"), (7.4, "worried"), (8.25, "determined"), (8.5, "effort"),
           (8.8, "surprised"), (9.1, "determined"), (10.33, "effort"), (10.55, "determined"), (11.45, "surprised"),
           (11.75, "determined"), (12.36, "effort"), (12.95, "scared"), (13.2, "terrified"), (13.55, "relief"),
           (14.25, "happy"), (14.5, "joy")])
hero.solve(FPS, NFR - 1, TT)
SNAP = (list(hero.times), [dict(J) for J in hero.frames])


def H(t, key):
    T, F = SNAP
    i = max(0, min(len(T) - 2, bisect.bisect_right(T, t) - 1))
    u = 0.0 if T[i + 1] == T[i] else max(0.0, min(1.0, (t - T[i]) / (T[i + 1] - T[i])))
    a, b = F[i][key], F[i + 1][key]
    return a.lerp(b, u) if isinstance(a, Vector) else a + (b - a) * u


LIFT, CARRY_D, CARRY_LEAN = [float(x) for x in ARGS.get("carry", "0.14,0.32,-46").split(",")]           # hips against his side, leaning out so the heads clear each other
T_DOWN0, T_DOWN1 = 13.1, 13.42                       # he puts the child down on the step beside him
STAND = Vector((LAND.x - 0.52, LAND.y + 0.02, LAND.z))


def hold_hip(t):
    return H(t, "hip") + Vector((-CARRY_D, 0, LIFT))


def hold_root(t):
    p = hold_hip(min(t, T_DOWN1)); p = Vector((p.x, p.y, max(0.0, p.z - kid.hip0)))
    return p.lerp(STAND, ease((t - T_DOWN0) / (T_DOWN1 - T_DOWN0))) if t > T_DOWN0 else p


fw = lambda t: H(t, "fwd"); sd = lambda t: H(t, "side")
# the sprint start: a look back at the water, then go
hero.look(2.04, 2.9, lambda t: (0.3 * math.sin(t * 2.0), PANEL_Y[2] + (t - 2.04) * 2.5, Hh))      # the lights die overhead
hero.look(2.9, 3.4, lambda t: (0.6, -7.0, 0.2))                                                     # ... the water behind
# the slip: feet fly up the slope, arms thrown out, then the slide (hands scrabbling), the catch
hero.foot("L", 4.93, 5.2, lambda t: tuple(hero.root(t) + fw(t) * (0.3 + 0.25 * ease((t - 4.93) / 0.2)) + sd(t) * 0.1 + Vector((0, 0, hero.ank + 0.45 * math.sin(math.pi * min(1, (t - 4.93) / 0.27))))), blend=0.05)
hero.foot("R", 4.95, 5.2, lambda t: tuple(hero.root(t) + fw(t) * (0.25 + 0.3 * ease((t - 4.95) / 0.2)) - sd(t) * 0.1 + Vector((0, 0, hero.ank + 0.3 * math.sin(math.pi * min(1, (t - 4.95) / 0.25))))), blend=0.05)
SIT = lambda s: (lambda t: tuple(hero.root(t) + fw(t) * 0.5 + sd(t) * (s * 0.14) + Vector((0, 0, hero.ank))))
hero.foot("L", 5.2, 7.6, SIT(1), blend=0.06); hero.foot("R", 5.2, 7.6, SIT(-1), blend=0.06)
for s, nm, ph in ((1, "L", 0.0), (-1, "R", 1.7)):                    # arms flung up as the feet go
    hero.hand(nm, 4.94, 5.2, (lambda s, ph: lambda t: tuple(H(t, "neck") + sd(t) * (s * 0.36) + fw(t) * (-0.05) + Vector((0, 0, 0.3 + 0.05 * math.sin(t * 30 + ph)))))(s, ph), blend=0.05)
hero.hand("R", 5.22, 6.0, lambda t: tuple(hero.root(t) - fw(t) * 0.22 - sd(t) * 0.26 + Vector((0, 0, 0.02 + 0.06 * max(0.0, math.sin(t * 26))))), blend=0.06, normal=(0, 0, 1))
hero.hand("L", 5.22, 5.62, lambda t: tuple(hero.root(t) - fw(t) * 0.2 + sd(t) * 0.26 + Vector((0, 0, 0.02 + 0.06 * max(0.0, math.sin(t * 26 + 2))))), blend=0.06, normal=(0, 0, 1))
H_HAND = handle(0.0, 0.0)
hero.hand("L", 5.7, 5.9, lambda t: tuple(H(t, "neck") + sd(t) * 0.3 + Vector((0, 0, 0.25))), blend=0.06)      # the reach
hero.hand("L", 5.93, 8.3, lambda t: tuple(H_HAND), blend=0.03, normal=(1, 0, 0), pole=(0.3, -0.5, -1.0))       # CAUGHT
# the door: both hands on the handle, a heave, it bursts open
hero.hand("R", 8.3, 8.78, lambda t: tuple(handle(t, 0.03)), blend=0.08, normal=lambda t: tuple(n_dir(door_a(t))), pole=(0.3, 0.6, -1.0))
hero.hand("L", 8.3, 8.78, lambda t: tuple(handle(t, -0.08)), blend=0.08, normal=lambda t: tuple(n_dir(door_a(t))), pole=(0.3, -0.6, -1.0))
for s, nm in ((1, "L"), (-1, "R")):  # "jump, I've got you"
    hero.hand(nm, 9.4, 9.98, (lambda s: lambda t: tuple(H(t, "neck") + fw(t) * 0.3 + sd(t) * (s * 0.3) + Vector((0, 0, 0.05))))(s), blend=0.12)
hero.hand("L", 10.22, 13.4, lambda t: tuple(kid.root(t) + Vector((-0.1, 0, kid.hip0 + 0.05))), blend=0.08, pole=(0, 0, -1))
hero.hand("R", 13.62, T_END, lambda t: tuple(Vector((STAND.x + 0.1, STAND.y - 0.03, STAND.z + kid.hip0 + kid.T * 0.9))), blend=0.12)
hero.hand("L", 14.35, T_END, lambda t: tuple(H(t, "neck") + Vector((0.42, -0.1, 0.42 + 0.04 * math.sin(t * 16)))), blend=0.12)
for s, nm in ((1, "L"), (-1, "R")):   # the leap: tuck
    hero.foot(nm, T_TO - 0.02, T_LD - 0.02, (lambda s: lambda t: tuple(hero.root(t) + sd(t) * (s * hero.hx) + fw(t) * (s * 0.1 * math.sin(math.pi * (t - T_TO) / 0.4))
                                                                     + Vector((0, 0, hero.ank + 0.24 * math.sin(math.pi * max(0.0, t - T_TO) / 0.4)))))(s), blend=0.05)
hero.look(3.98, 4.2, lambda t: tuple(hero.root(t) + Vector((1.6, 0.9, 0.9))))              # over his shoulder
hero.look(4.93, 5.2, lambda t: tuple(H(t, "head") + fw(t) * 0.5 + Vector((0, 0, 0.8))))
hero.look(5.2, 5.8, lambda t: (0.72, 3.75, 1.3))                                        # sliding away, looking up the slope at us
hero.look(5.84, 6.3, lambda t: (0.1, 1.9, 1.15))
CAM4 = Vector((0.95, 0.75, 1.2))
hero.look(6.3, 6.95, lambda t: tuple(CAM4.lerp(H(t, "head"), 0.0) + Vector((0, 0, -0.2))))
hero.look(7.0, 7.6, lambda t: (-0.95, 1.7, 1.35))                                       # he hears it: the door
hero.look(8.2, 8.8, lambda t: tuple(handle(t)))
hero.look(8.9, 10.3, lambda t: tuple(kid.root(t) + Vector((0, 0, 1.0))))
hero.look(11.35, 11.75, lambda t: tuple(SUIT(t)))
CAM7 = lambda t: Vector((0.3, 7.7, 1.0))
hero.look(13.25, 14.4, lambda t: tuple(duck_pos(t)))                                     # the water at the step ... the duck
hero.look(14.5, T_END, lambda t: (-0.2, 7.2, 1.3))                                        # and at us


# the suitcase rocketing down the slope (it passes them on the far side from the child)
def SUIT(t, x=0.66):
    u = max(0.0, t - 10.6); y = 8.8 - 4.4 * u - 0.6 * u * u
    return Vector((x, y, 0.13))


# the child
kid_keys = [(0.0, KB.x, KB.y, KB.z), (T_J0, KB.x, KB.y, KB.z)]


def kid_path():
    keys = list(kid_keys)
    end = hold_root(T_J1)
    for i in range(1, 12):
        u = i / 12; t = T_J0 + u * (T_J1 - T_J0); p = KB.lerp(end, u) - H(t, "side") * (0.16 * math.sin(math.pi * u))
        keys.append((t, p.x, p.y, p.z + 0.5 * math.sin(math.pi * u)))
    t = T_J1
    while t <= T_END + 1e-6:
        p = hold_root(t); keys.append((t, p.x, p.y, p.z)); t += 1 / 24
    kid.path(keys)


kid_path()
kid.face_lock = [(T_J0, T_END)]
kid.calm = [(T_J0 - 0.05, T_END)]
YAW_SCREAM = yaw_to(Vector((-2.25, 0.05)) - KB.xy)
kid.face_dir([(0, YAW_SCREAM), (8.74, YAW_SCREAM), (8.9, yaw_to(H_C.xy - KB.xy)), (T_J0, yaw_to(H_C.xy - KB.xy)),
              (10.12, yaw_to(H_C.xy - KB.xy)), (10.5, 90), (13.1, 90), (13.45, 0), (T_END, 0)])
kid.hips([(0, 0.06, 6), (8.74, 0.06, 6), (8.85, 0.0, -10), (9.2, 0.0, 0), (9.65, 0.14, 18), (9.92, 0.17, 20),
          (T_J0, -0.04, -4), (10.1, 0.0, -4), (10.12, 0.0, -24), (T_J1, 0.0, CARRY_LEAN), (10.5, 0.0, CARRY_LEAN), (13.1, 0.0, CARRY_LEAN), (13.38, 0.0, 0), (13.46, 0.06, 4), (13.6, 0.0, 0),
          (14.4, 0.0, 0), (14.5, 0.08, 6), (T_END, 0.0, -6)])
kid.squash([(0, 0), (9.85, 0.08), (9.97, -0.14), (10.1, 0), (10.3, 0), (10.34, 0.12), (10.5, 0), (12.84, 0), (12.9, 0.12), (13.05, 0)])
kid.shake(0.0, 8.7, 0.006)
kid.pop(7.32, 0.1)
kid.expr([(0, "terrified"), (7.74, "scared"), (7.88, "terrified"), (8.3, "scared"), (8.4, "terrified"), (8.76, "surprised"), (9.0, "surprised"), (9.55, "determined"), (T_J0, "terrified"), (10.36, "relief"), (10.72, "scared"),
          (10.85, "terrified"), (12.85, "surprised"), (13.2, "terrified"), (13.6, "relief"), (14.2, "happy"), (14.45, "joy")])
scr = lambda t: 0.015 * math.sin(t * 11.0)
for nm, s in (("L", 1), ("R", -1)):                       # screaming: hands on his cheeks
    kid.hand(nm, 0.0, 8.76, (lambda s: lambda t: tuple(kid.root(t) + Vector((0, 0, kid.hip0 + kid.T + 0.02 * kid.H + kid.r * 0.6 + scr(t)))
                                                         + kid_side(t) * (s * kid.r * 1.05) + kid_fwd(t) * (kid.r * 0.35)))(s), blend=0.1)
for nm, dy in (("L", 0.2), ("R", -0.2)):                 # "HERE!": arms up, waving
    kid.hand(nm, 8.9, 9.55, (lambda dy: lambda t: (KB.x + 0.1, KB.y + dy, KB.z + 1.18 + 0.05 * math.sin(t * 22)))(dy), blend=0.1)
for nm, dy in (("L", 0.18), ("R", -0.18)):               # anticipation swing, then reaching in the leap
    kid.hand(nm, 9.62, 9.9, (lambda dy: lambda t: tuple(kid.root(t) - kid_fwd(t) * 0.25 + Vector((0, dy, kid.hip0 + 0.05))))(dy), blend=0.1)
    kid.hand(nm, 9.98, 10.28, (lambda dy: lambda t: tuple(kid.root(t) + (H(t, "head") - kid.root(t)).normalized() * 0.5 + Vector((0, dy * 0.6, 0.85))))(dy), blend=0.06)
kid.hand("L", 10.3, 13.35, lambda t: tuple(H(t, "neck") + Vector((-0.02, -0.09, 0.0))), blend=0.08)   # holding on
kid.hand("R", 10.3, 13.35, lambda t: tuple(H(t, "neck") + Vector((-0.02, 0.09, 0.0))), blend=0.08)
for nm, dx in (("L", 0.36), ("R", -0.33)):                # made it: arms in the air
    kid.hand(nm, 14.4, T_END, (lambda dx: lambda t: tuple(STAND + Vector((dx, -0.05, kid.hip0 + kid.T + 0.2 + 0.05 * math.sin(t * 20 + dx * 9)))))(dx), blend=0.12)           # arm round his neck


def kid_fwd(t):
    y = kid._face(t); return Vector((math.sin(y), -math.cos(y), 0))


def kid_side(t):
    y = kid._face(t); return Vector((math.cos(y), math.sin(y), 0))


for s, nm in ((1, "L"), (-1, "R")):                       # legs dangling while held, lagging behind the motion
    def dang(t, s=s):
        u = (t - T_J0) / (T_J1 - T_J0)
        tuck = 0.22 * math.sin(math.pi * min(1.0, max(0.0, u))) if t < T_J1 + 0.05 else 0.0
        v = (kid.root(t) - kid.root(t - 0.05)) / 0.05; v.z = 0
        lag = -v * 0.03; lag = lag if lag.length < 0.12 else lag.normalized() * 0.12
        free = kid.root(t) + kid_side(t) * (s * kid.hx) + lag + Vector((0, 0, kid.ank + tuck + 0.02 * math.sin(t * 7 + s)))
        wrap = H(t, "hip") + Vector((0.05, s * -0.17, -0.06 + 0.02 * math.sin(t * 13 + s)))      # legs round his waist
        return tuple(free.lerp(wrap, ease((t - T_J1) / 0.18)) if t > T_J1 else free)
    kid.foot(nm, T_J0 + 0.02, 13.2, dang, blend=0.08)
kid.look(0, 7.3, lambda t: (-1.1, 0.4, 1.2))                                     # the door: is anyone there?
kid.look(7.3, 8.74, lambda t: (-2.25 + 0.22 * math.sin(t * 15), 0.05, 1.3 + 0.1 * math.sin(t * 9)))       # screaming at us
kid.look(8.74, 10.3, lambda t: tuple(H(t, "head")))
kid.look(10.4, 10.72, lambda t: (-1.9, 1.9, 1.4))
kid.look(12.28, 13.0, lambda t: (0.3, 12.0, 2.4))                               # the way out
kid.look(10.8, 12.2, lambda t: (0.1, YE(t) - 0.4, 0.2))                           # back at the water chasing them
kid.look(13.06, 14.4, lambda t: tuple(duck_pos(t)))
kid.look(14.5, T_END, lambda t: (-0.2, 7.2, 1.3))

hero.solve(FPS, NFR - 1, TT)
kid.solve(FPS, NFR - 1, TT)

# ------------------------------------------------------------------ floating debris (rides the rising water)
DEB = []   # (object, x, distance behind the water line, phase, spin)


def deb(o, x, d, ph, sp=0.3):
    o.rotation_mode = "XYZ"; DEB.append((o, x, d, ph, sp)); return o


deb(suitcase("d_case", M_CASE, M_STEEL, M_INK, box, cyl), 0.62, 1.4, 0.0, 0.2)
_rg = bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.07, major_segments=32, minor_segments=10)
_rg = bpy.context.object; _rg.data.materials.append(M_ORANGE); deb(_rg, -0.55, 2.3, 1.0, 0.5)
deb(bevel(box("d_jacket", (0.42, 0.34, 0.13), (0, 0, 0), M_ORANGE), 0.05), 0.4, 3.4, 2.0, 0.4)


def afloat(rel, h, tilt, sink):                    # a model floating on its side, partly under
    e = empty("d_" + rel, (0, 0, 0)); m_ = model(rel, h); m_.parent = e; m_.rotation_euler = tilt; m_.location = (0, 0, sink); return e


deb(afloat("GreenChair_01", 1.0, (math.radians(105), 0.2, 0), 0.05), -0.45, 3.4, 3.0, 0.1)
deb(afloat("Ottoman_01", 0.5, (0.25, 0.3, 0), -0.3), 0.45, 5.0, 2.2, 0.1)
deb(afloat("WoodenTable_01", 0.5, (math.radians(172), 0.1, 0), 0.2), 0.1, 6.8, 0.5, 0.05)
deb(bevel(box("d_pillow", (0.52, 0.34, 0.15), (0, 0, 0), M_PILLOW), 0.07, 5), 0.7, 2.6, 4.0, 0.3)
deb(box("d_book", (0.22, 0.16, 0.03), (0, 0, 0), pbr("book", (0.15, 0.25, 0.55), 0.5)), -0.75, 0.9, 5.0, 0.6)
DUCK = cyl("duck", 0.07, 0.08, (0, 0, 0), M_YELLOW, verts=20)
cyl("duckhead", 0.045, 0.06, (0.04, 0, 0.08), M_YELLOW, parent=DUCK, verts=16)
box("duckbeak", (0.04, 0.03, 0.015), (0.09, 0, 0.08), pbr("beak", (0.95, 0.45, 0.05), 0.4), parent=DUCK)
deb(DUCK, 0.0, 0.25, 6.0, 0.25)
# cabin floats (in the cabin's own corner of the same water)
CABF = [(box("c_shoe", (0.12, 0.26, 0.08), (0, 0, 0), pbr("shoe", (0.6, 0.15, 0.1), 0.5)), -3.4, -0.75),
        (box("c_book", (0.22, 0.16, 0.03), (0, 0, 0), pbr("book2", (0.55, 0.2, 0.15), 0.5)), -2.1, -0.9)]


# ------------------------------------------------------------------ checks
CUTS_NOTE = "10.27 = the cut inside S5c"
CUTS = [2.04, 3.7, 4.75, 5.95, 7.3, 8.68, 9.42, 10.86, 12.3, 13.02]
SUBJ = {0: [], 1: ["hero"], 2: ["hero"], 3: ["hero"], 4: ["hero"], 5: ["kid:head"], 6: ["hero:head"], 7: ["hero", "kid"],
        8: ["hero", "kid"], 9: ["hero", "kid"], 10: ["hero", "kid"]}


def seg_of(t):
    return sum(1 for c in CUTS if t >= c)


def clearance():
    worst = []
    for f in range(F0 - 1, NFR, 2):
        t = TT[f]; a = door_a(t)
        leaf = [(HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 0.1)), HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 1.95))) for k in range(5)]
        jambs = [(Vector((-1.1, -0.05, 0.1)), Vector((-1.1, -0.05, 2.0))), (Vector((-1.1, 0.87, 0.1)), Vector((-1.1, 0.87, 2.0)))]
        sp = SUIT(t); suit = [(sp - Vector((0, 0.1, 0.0)), sp + Vector((0, 0.1, 0.0)), 0.25)] if 10.6 <= t <= 12.3 else []
        for c1, n1 in ((hero, "hero"), (kid, "kid")):
            for (p, q, r) in c1.capsules(f):
                hands_on = c1 is hero and (8.25 <= t <= 8.85 or 5.9 <= t <= 8.35) and r < 0.05
                for (u, v) in leaf:
                    if not hands_on: worst.append((seg_dist(p, q, u, v) - r - 0.025, t, n1 + "-door" + ("(head)" if p == q else "")))
                for (u, v) in jambs:
                    worst.append((seg_dist(p, q, u, v) - r - 0.03, t, n1 + "-doorframe"))
                for (u, v, rr) in suit:
                    worst.append((seg_dist(p, q, u, v) - r - rr, t, n1 + "-suitcase"))
                for pt in (p, q):
                    if pt.x > -1.1:
                        worst.append((1.1 - pt.x - r, t, n1 + "-wallR"))
                        if not (-0.05 < pt.y < 0.87) and not (hands_on and abs(pt.y - 0.72) < 0.2):
                            worst.append((pt.x + 1.1 - r, t, n1 + "-wallL"))
                    else:
                        worst.append((min(pt.x + 4.06, 2.06 - pt.y, pt.y + 1.26) - r, t, n1 + "-cabin"))
                    if -3.95 < pt.x < -2.05 and 0.875 < pt.y < 1.825 and pt.z < 0.61 - r:
                        worst.append((-0.05, t, n1 + "-bed"))
                    if pt.y > YC - r and pt.z - r < STEP_TOP(pt.y + r) - 0.02:
                        worst.append((pt.z - r - STEP_TOP(pt.y + r), t, n1 + "-stairs"))
            for (o, x, d, ph, spn) in DEB:
                pw = deb_pos(t, x, d, ph) if o is not DUCK else duck_pos(t)
                for (p, q, r) in c1.capsules(f)[:2]:
                    worst.append((seg_dist(p, q, pw, pw) - r - 0.25, t, n1 + "-debris " + o.name))
        hk = hero.capsules(f); kk = kid.capsules(f)
        contact = t >= T_J1 - 0.05
        for i, (p, q, r) in enumerate(hk):
            for j, (u, v, r2) in enumerate(kk):
                if contact and (i >= 2 or j >= 2): continue
                worst.append((seg_dist(p, q, u, v) - r - r2, t, "hero-kid" + ("(heads)" if i == 1 and j == 1 else "")))
    worst.sort()
    return ["clearance (m, negative = overlap): worst 16"] + [f"{d:+.3f} at {t:5.2f}s {w}" for d, t, w in worst[:16]]


# ------------------------------------------------------------------ build + key (the set and the actors ride the ROOT tilt)
if ARGS.get("check") == "2":                               # quick: overlaps only, no scene keys, no render
    print("\n".join(clearance())); sys.exit(0)
hero.build(); kid.build()
hero.key(1); kid.key(1)
for o in list(sc.objects):
    if o.parent is None and (o.name.startswith("HERO_") or o.name.startswith("KID_")):
        o.parent = ROOT
for o in SHIP:
    if o.parent is None:
        o.parent = ROOT
for o, x, y in CABF:
    o.parent = ROOT
for o, *_ in DEB:
    o.parent = ROOT

# the water: ONE level surface in the world (it cuts the sloping floor at the water line) + a foam line along it
bpy.ops.mesh.primitive_plane_add(size=1); FLOOD = bpy.context.object; FLOOD.name = "flood"
FLOOD.scale = (5.15, (YT - Y0) * CT + 1.0, 1); FLOOD.data.materials.append(M_FLOOD)


def foam_row(name, width, n, rad, flat, depth, seed):
    """a broken, tumbling line of foam: many overlapping blobs (one mesh each, sizes boil over time)"""
    e = empty(name, (0, 0, 0)); rr = random.Random(seed); e["blobs"] = 1; out = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=7, radius=1); b0 = bpy.context.object; me = b0.data
    me.materials.append(M_FOAM); bpy.ops.object.shade_smooth()
    for i in range(n):
        o = b0 if i == 0 else bpy.data.objects.new(name + "_b", me)
        if i: sc.collection.objects.link(o)
        q = rad * (0.35 + 0.65 * rr.random() ** 1.5); o.parent = e
        o.location = ((i + rr.random()) / n * width - width / 2, rr.uniform(-1, 0.6) * depth, 0)
        out.append((o, q, rr.uniform(0, 6.28), rr.uniform(5, 11), flat, o.location.copy()))
    return e, out


FOAM, FOAM_B = foam_row("foamline", 2.12, 60, 0.045, 0.22, 0.06, 1)
FOAMC, FOAMC_B = foam_row("foamline_c", 2.8, 70, 0.045, 0.22, 0.06, 2)
LIP, LIP_B = foam_row("surge_lip", 2.1, 85, 0.13, 0.8, 0.22, 3)


def boil(blobs, t, fr, vis, f_=1.0):
    for (o, q, ph, w_, fl, l0) in blobs:
        k = f_ * q * (1 + 0.45 * math.sin(t * w_ + ph)); o.scale = (k * 1.25, k, k * fl); o.location = l0 + Vector((0, 0.5 * q * math.sin(t * w_ * 0.7 + ph), 0.35 * k * fl))
        o.hide_render = not vis; o.keyframe_insert("scale", frame=fr); o.keyframe_insert("location", frame=fr); o.keyframe_insert("hide_render", frame=fr)


for o in (FOAM, FOAMC, LIP):
    o.parent = ROOT


# only the frames this job renders (+ neighbours for motion blur) need keys: a preview builds in seconds, not a minute
_want = [int(x) for x in ARGS["list"].split(",")] if ARGS.get("list") else range(int(ARGS.get("a", F0)), int(ARGS.get("b", NFR)) + 1)
KF = range(F0 - 1, NFR) if ARGS.get("check") else sorted({g for f in _want for g in (f - 2, f - 1, f) if F0 - 1 <= g < NFR})


def key_all(o, f, *paths):
    for p in paths: o.keyframe_insert(p, frame=f)


for f in KF:
    t = TT[f]; fr = f + 1
    DOOR.rotation_euler = (0, 0, -math.radians(door_a(t))); key_all(DOOR, fr, "rotation_euler")
    for m, L, k in PANELS:
        v = lit(k, t)
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.0 * v
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=fr)
        L.data.energy = 26.0 * v; L.data.keyframe_insert("energy", frame=fr)
    for i, (m, L, y_) in enumerate(SCONCES):
        v = 0.0 if t > 2.3 + 0.25 * i else (1.0 if random.Random(i * 17 + fr // HOLD).random() > 0.2 else 0.1)
        if i == 4 and 10.6 <= t <= 12.3: v = 1.0 if random.Random(fr // HOLD * 3).random() > 0.5 else 0.0
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 7.0 * v
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=fr)
        L.data.energy = 10.0 * v; L.data.keyframe_insert("energy", frame=fr)
    for k, L in enumerate(ALARMS):
        L.data.energy = 60.0 * max(0.0, math.sin(t * 2 * math.pi * 1.2 + k * 0.9)) ** 2; L.data.keyframe_insert("energy", frame=fr)
    M_ALARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 + 12.0 * max(0.0, math.sin(t * 2 * math.pi * 1.2)) ** 2
    M_ALARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=fr)
    LIGHTNING.data.energy = 1100.0 if any(0 <= t - lt < 0.07 or 0.12 <= t - lt < 0.17 for lt in (7.42, 8.73, 10.05)) else 0.0
    LIGHTNING.data.keyframe_insert("energy", frame=fr)
    LAMP.data.energy = 0.0 if (7.9 < t < 8.05 or 9.4 < t < 9.5 or t > 10.3) else 35.0; LAMP.data.keyframe_insert("energy", frame=fr)
    for m in (M_FLOOD,):
        m.node_tree.nodes["foam"].inputs["W"].default_value = t * 0.35; m.node_tree.nodes["foam"].inputs["W"].keyframe_insert("default_value", frame=fr)
    for m in WATER_MATS:
        set_time(m, t * 0.7); m.node_tree.nodes["ripple"].inputs["W"].keyframe_insert("default_value", frame=fr)
    wl = W(t); FLOOD.location = (-1.45, (Y0 + YT) / 2 * CT, wl); key_all(FLOOD, fr, "location")
    ye = YE(t)
    FOAM.location = on_water(0, min(ye, YC - 0.03), t) + Vector((0, -0.02, 0.0))
    boil(FOAM_B, t, fr, not (ye > YC - 0.03 or (10.4 < t < 13.0)))
    FOAMC.location = on_water(-2.62, ye, t) + Vector((0, -0.02, 0)); boil(FOAMC_B, t, fr, -1.25 < ye < 2.05)
    LIP.location = on_water(0, min(ye, YC + 0.2) + 0.05, t) + Vector((0, 0, 0.03)); boil(LIP_B, t, fr, 10.4 < t < 14.0, 1.0 if t < 13.12 else max(0.02, 1 - (t - 13.12) / 0.85) ** 1.5)
    key_all(FOAM, fr, "location"); key_all(FOAMC, fr, "location"); key_all(LIP, fr, "location")
    for (o, x, d, ph, spn) in DEB:
        p = duck_pos(t) if o is DUCK else deb_pos(t, x, d, ph)
        o.location = p + Vector((0, 0, 0.02 if t < 13.02 or o is DUCK else -30))
        o.rotation_euler = ((math.pi / 2 if o.name == "d_case" else 0) - THETA + 0.08 * math.sin(t * 2.1 + ph),
                            0.08 * math.sin(t * 1.7 + ph), spn * t + ph)
        key_all(o, fr, "location", "rotation_euler")
    for o, x, y in CABF:
        o.location = on_water(x + 0.05 * math.sin(t * 0.7 + x), y, t) + Vector((0, 0, 0.02))
        o.rotation_euler = (-THETA, 0, 0.4 * x + 0.1 * math.sin(t * 0.9 + x)); key_all(o, fr, "location", "rotation_euler")

# the suitcase on the floor (dry part of the slope): it slides, tumbling, toward them, then into the water
SC_ = suitcase("slider", M_CASE, M_STEEL, M_INK, box, cyl); SC_.parent = ROOT; SC_.rotation_mode = "XYZ"
for f in KF:
    t = TT[f]; p = SUIT(t)
    vis = 10.55 <= t <= 12.4 and p.y > YE(t) - 0.6
    SC_.location = p + Vector((0, 0, 0.17)); SC_.rotation_euler = (math.pi / 2 - 0.25 * math.sin(t * 9), 0, 0.3 * math.sin(t * 5))
    key_all(SC_, f + 1, "location", "rotation_euler")
    for c_ in SC_.children: c_.hide_render = not vis; c_.keyframe_insert("hide_render", frame=f + 1)

# ------------------------------------------------------------------ splashes (world space: they fall with real gravity)
SPLASH = []


def splash(t0, at_s, n, vel_w, spread, up, mat=M_DROP, rmax=0.012, life=0.8):
    at = S2W(at_s)
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.004 + RND.random() ** 2 * rmax)
        d = bpy.context.object; d.data.materials.append(mat); d.rotation_mode = "QUATERNION"
        v0 = Vector(vel_w) + Vector((RND.uniform(-spread, spread), RND.uniform(-spread, spread), RND.uniform(0.3, 1.0) * up))
        SPLASH.append((d, t0 + RND.uniform(0, 0.1), at + Vector((RND.uniform(-0.1, 0.1), RND.uniform(-0.1, 0.1), 0.01)), v0, life))


def ring(t0, at_s, rmax=0.35, life=0.9):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=40, minor_segments=6)
    o = bpy.context.object; o.data.materials.append(M_RING); SPLASH.append((o, t0, S2W(at_s), ("ring", rmax, life), 0))


def in_water(p_s, t):
    return S2W(p_s).z < W(t) - 0.01


for s_ in (1, -1):                                          # every foot that lands in the water: a ring + drops
    for (tl, p, y, v) in hero.plants[s_] + kid.plants[s_]:
        if TT[F0 - 1] < tl < T_END and in_water(p, tl):
            ring(tl, p, 0.25 + 0.08 * min(v, 3), 0.7)
            if v > 1.0: splash(tl, p, 8, (0, 0, 0), 0.6, 1.8)
splash(5.18, hero.root(5.18) + Vector((0, 0, 0.02)), 20, (0, 0, 0), 1.0, 1.6)          # the slam on the wet floor
splash(5.97, hero.root(5.97) - fw(5.97) * 0.45, 30, S2W((0, -1.2, 0)) - S2W((0, 0, 0)), 0.8, 2.0)   # feet hit the water
for k in range(3): ring(5.98 + 0.12 * k, hero.root(5.98) - fw(5.98) * 0.5, 0.5, 1.0)
splash(T_J1 - 0.02, hero.root(T_J1), 10, (0, 0, 0), 0.6, 1.2)                         # the catch: his feet stamp
for k in range(14):                                                                      # the surge front spits spray
    tk = 10.6 + 0.17 * k; splash(tk, on_water(RND.uniform(-0.8, 0.8), YE(tk), tk), 6, S2W((0, 2.5, 0)) - S2W((0, 0, 0)), 0.5, 1.6)
splash(13.1, Vector((0.1, YC + 2 * RUN - 0.05, 2 * RISE + 0.05)), 46, (0, -0.3, 0), 0.9, 3.4, rmax=0.016, life=1.0)   # the slam: one step below
for k in range(2): ring(13.15 + 0.2 * k, Vector((0.1, YC + 2 * RUN - 0.2, 0)), 0.6, 1.2)
ring(14.05, Vector((0.05, YC + 2 * RUN - 0.12, 0)), 0.2, 0.8)                            # the duck bumps the step
for k, (pt, t0) in enumerate(((PANEL_Y[5], 3.3), (PANEL_Y[6], 3.55), (PANEL_Y[4], 3.05))):   # sparks as the panels blow
    splash(t0, Vector((0.0, pt, Hh - 0.05)), 12, (0, 0, -0.5), 0.9, 0.4, mat=M_SPARK, rmax=0.006, life=0.6)


# ------------------------------------------------------------------ cameras (authored in the ship frame; the lens stays level
# with the world, so the slope + the level water read in every shot)
def cam_at(t):
    s = seg_of(t)
    if s <= 1:      # S1: from up the corridor, a slow creep: the lights die toward us, he stands in the water below
        u = ease((t - 2.04) / 1.66)
        return (0.5, 5.2 - 0.5 * u, 1.95 - 0.05 * u), (0.0, -5.0, 0.9 + 0.1 * u), 24 - 2 * u, 0.0
    if s == 2:      # S2: low lead dolly up the slope, he gains on us out of the water
        hp = hero.root(t); u = (t - 3.7) / 1.05
        hh = 0.03 * math.sin(t * 23) + 0.02 * math.sin(t * 37)
        return (0.4 - 0.2 * u + hh, hp.y + 4.3 - 2.35 * ease(u), 0.36 + 0.7 * hh), (hp.x - 0.05, hp.y, 0.98 + 0.5 * hh), 17, math.radians(-7 + 9 * u)
    if s == 3:      # S3: high 3/4 from up the slope: the feet fly at us, he slides away toward the water
        hp = hero.root(t); u = ease((t - 4.75) / 1.2)
        return (0.72, 3.75 + 0.1 * u, 1.55 - 0.2 * u), (hp.x * 0.6, hp.y - 0.25, 0.55), 15 - 1.0 * u, math.radians(4)
    if s == 4:      # S4: across the corridor at the door: the hand slams the handle, his feet in the water
        u = ease((t - 5.95) / 1.35); sh = 0.02 * math.exp(-12 * max(0.0, t - 5.95)) * math.sin(t * 90)
        return (0.75, 1.95 - 0.2 * u + sh, 1.05 - 0.12 * u + sh), (-0.72, 0.38, 0.72), 14 + 3 * u, math.radians(-4)
    if s == 5:      # S5a: inside 114: the kid on the bed, screaming; a slow push-in
        u = ease((t - 7.3) / 1.38)
        hh = 0.012 * math.sin(t * 31) + 0.01 * math.sin(t * 47)
        return (-2.2 - 0.12 * u + hh, 0.0 + 0.1 * u, 1.22 - hh), (-3.05, 1.0, 1.42 - 0.03 * u), 17.5 + 5 * u, math.radians(-5 + 8 * u)
    if s == 6:      # S5b: HIS point of view: the door bursts open, red light, the hero is there
        kh = KB + Vector((0, 0, 0.95)); d = (Vector((-1.1, 0.42, 1.2)) - kh).normalized()
        u = ease((t - 8.68) / 0.87); p = kh + d * (0.45 + 0.25 * u)
        return tuple(p), tuple(Vector((-1.15, 0.42, 1.15 - 0.1 * u))), 16 + 4 * u, math.radians(-2)
    if s == 7:      # S5c: across the cabin: the leap, the catch, he turns to go
        w = ease((t - 9.9) / 0.6)
        if t < 10.27:                                       # his face, flying at us over the hero's shoulder
            v = ease((t - 9.55) / 0.72); return (-2.45 + 0.12 * v, -1.14, 1.3), (-2.32 + 0.14 * v, 0.55, 1.12), 11.8, math.radians(-3)
        return (-1.9, 1.9, 1.3), (hero.root(t).x - 0.2 + 0.1 * w, 0.25, 1.05), 15, math.radians(3)        # impact: the hero's face
    if s == 8:      # S6: just above the water behind them (we are the water): the kid's face over his shoulder, the suitcase
        m = (hero.root(t) + kid.root(t)) / 2; y = m.y - 2.9
        z = max(0.62, (W(t) + 0.2 - y * ST) / CT)
        return (0.3, y, z), (0.25 * m.x, m.y + 1.0, 1.05), 15, math.radians(2)
    if s == 9:      # S7a: top of the stairs looking down: they run at us and leap onto the steps
        u = ease((t - 12.3) / 0.72)
        return (0.5, YT - 0.55, NST * RISE + 0.85), (-0.14, 8.2 + 1.2 * u, 0.7 + 0.4 * u), 14, 0.0
    # S7b: from the water, riding it: the wave stops one step below them; the duck
    u = ease((t - 13.02) / (T_END - 13.02)); y = 7.0 + 0.35 * u
    z = (W(t) + 0.2 - y * ST) / CT + 0.025 * math.sin(t * 2.2)
    return (-0.2, y, z), (-0.12, LAND.y - 0.2, LAND.z + 0.45 + 0.15 * u), 15 + 3 * u, math.radians(2 * math.sin(t * 1.4))


cam = camera((0, -3, 1), (0, 0, 1), 18)
for f in KF:
    pos, look, lens, roll = cam_at(TT[f])
    aim(cam, tuple(S2W(pos)), tuple(S2W(look)), lens, roll=roll)
    cam.keyframe_insert("location", frame=f + 1); cam.keyframe_insert("rotation_euler", frame=f + 1)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f + 1)
for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"

for f in KF:
    t = TT[f]; cpos = S2W(cam_at(t)[0])
    for item in SPLASH:
        o, t0, at, v0, life = item
        if isinstance(v0, tuple):
            u = (t - t0) / v0[2]; vis = 0 <= u <= 1
            o.location = Vector((at.x, at.y, W(t) + 0.006)); s = 0.02 + v0[1] * (1 - (1 - max(0.0, min(1.0, u))) ** 2)
            o.scale = (s, s, 1.0 - 0.6 * max(0.0, u)); vis = vis and at.z < W(t) + 0.05
        else:
            dt = t - t0; vis = 0 <= dt <= life
            p = at + v0 * dt + Vector((0, 0, -4.9 * dt * dt)); vis = vis and p.z > min(W(t), at.z) - 0.02
            v = v0 + Vector((0, 0, -9.8 * dt)); o.location = p
            o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized() if v.length > 1e-3 else Vector((0, 0, 1)))
            o.scale = (1, 1, 1 + min(2.5, v.length * 0.35))
        if vis and (o.location - cpos).length < 0.6: vis = False
        o.hide_render = not vis
        o.keyframe_insert("location", frame=f + 1); o.keyframe_insert("scale", frame=f + 1); o.keyframe_insert("hide_render", frame=f + 1)
        if not isinstance(v0, tuple): o.keyframe_insert("rotation_quaternion", frame=f + 1)


HAZE = lens_fx(sc)


def crop_report():
    bad = []
    for f in range(F0 - 1, NFR, 3):
        sc.frame_set(f + 1); t = TT[f]
        for who in SUBJ[seg_of(t)]:
            only = who.split(":")[1] if ":" in who else None; who = who.split(":")[0]
            c = hero if who == "hero" else kid; J = c.frames[f]
            pts = {"head": J["head"] + J["up"] * c.r, "feet": (J["ankL"] + J["ankR"]) / 2, "headside": J["head"]}
            if only: pts = {"head": pts["head"], "headside": pts["headside"]}
            for k, p in pts.items():
                v = world_to_camera_view(sc, cam, S2W(p))
                if not (0.015 <= v.x <= 0.985 and 0.015 <= v.y <= 0.985) or v.z <= 0:
                    bad.append(f"{t:5.2f}s f{f + 1} {who} {k} ({v.x:.2f},{v.y:.2f})")
    return ["crop (subject points outside the frame): %d" % len(bad)] + bad[:40]


def cam_water():
    bad = []
    for f in range(F0 - 1, NFR, 2):
        t = TT[f]; c = S2W(cam_at(t)[0])
        if c.z < W(t) + 0.12: bad.append(f"{t:5.2f}s camera {c.z - W(t):+.2f} m from the water")
    return ["camera vs water (must stay above): %d" % len(bad)] + bad[:10]


if ARGS.get("check"):
    rep = clearance() + crop_report() + cam_water()
    print("\n".join(rep)); open(os.path.join(A["out"], "checks.txt"), "w").write("\n".join(rep) + "\n")
if ARGS.get("dbg"):
    for t in [float(x) for x in ARGS["dbg"].split(",")]:
        f = min(range(NFR), key=lambda i: abs(TT[i] - t)); a, b = hero.frames[f], kid.frames[f]
        print("DBG", t, "hero root", tuple(round(x, 2) for x in hero.root(t)), "head", tuple(round(x, 2) for x in a["head"]),
              "hcL", tuple(round(x, 2) for x in a["hcL"]), "kid root", tuple(round(x, 2) for x in kid.root(t)), "W", round(W(t), 2), "YE", round(YE(t), 2),
              "yaw h/k", round(math.degrees(a["yaw"]) % 360), round(math.degrees(a["hyaw"])), round(math.degrees(b["yaw"]) % 360), round(math.degrees(b["hyaw"])))
if ARGS.get("warp"): exec(open(os.path.join(HERE, "ep", "mid.py")).read())
FA, FB = int(ARGS.get("a", F0)), int(ARGS.get("b", NFR))
for f in ([int(x) for x in ARGS["list"].split(",")] if ARGS.get("list") else range(FA, FB + 1)):
    sc.frame_set(f)
    HAZE.inputs[2].default_value = (0.02, 0.045, 0.06, 1) if 7.3 <= TT[f - 1] < 8.68 or 9.42 <= TT[f - 1] < 10.86 else (0.075, 0.022, 0.02, 1)
    sc.render.filepath = os.path.join(A["out"], f"b_{f:04d}.png")
    if ARGS.get("warp"): mid(f); sc.render.filepath = os.path.join(A["out"], f"e_{E0 + f - 1:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
