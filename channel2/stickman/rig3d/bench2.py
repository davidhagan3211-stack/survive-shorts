"""Stick Happens ANIMATION BENCHMARK v2 (owner, 2026-12-21: v1 scored 65/100; "a noticeably entertaining animated
sequence, not simply a technical demonstration"). 15 s, native 1080 x 1920, 24 fps, private. Rig v2 (rig.py).

The story (story seconds; the slip plays in slow motion, so the screen runs 15.0 s):
   0.0  cutaway: the cabin is flooding; a child stands on the bed, terrified
   0.8  the hero SPRINTS down the ship corridor (alarm lights) ...
   2.4  ... hits the water from a burst pipe: slips (slow motion), legs fly, arms windmill, grabs the rail, scrambles
   3.5  wipes his brow, sprints on, skids to a stop at cabin 114
   4.9  the door is jammed: two yanks, a foot braced on the wall, a heave ... the door gives, flies open and SLAMS
        against the wall; he lands on his backside, dizzy, shakes it off, springs up
   7.5  into the cabin; the child sees him; he opens his arms; she JUMPS from the bed; he catches her (weight dip)
  10.0  he sets her down, takes her hand: they run out, LEAP the next puddle together, stop at the end: relief + joy
  blender -b -P bench2.py -- --a 1 --b 360 --out DIR --faces DIR [--res 1.0 --samples 24] [--hs 1.0] [--check 1]
  --hs = head scale (owner: test the head 10-15 % smaller: 1.0 = approved size, 0.87 = 13 % smaller)
"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__))
EP = os.path.join(HERE, "..", "hybrid", "episodes", "sinking_ship_ep001", "blender")
av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARGS = {av[i].lstrip("-"): av[i + 1] for i in range(0, len(av) - 1, 2)}
sys.argv = [sys.argv[0], "--", "--shot", "0", "--a", ARGS.get("a", "1"), "--b", ARGS.get("b", "1"), "--cards", "none",
            "--out", ARGS.get("out", "out"), "--res", ARGS.get("res", "1.0"), "--samples", ARGS.get("samples", "24")]
exec(open(os.path.join(EP, "opening.py")).read().split("# ================================================================ SHOT 1")[0])
_ep = open(os.path.join(EP, "episode.py")).read()
exec(_ep[_ep.index("def mat_noise_col"):_ep.index("\nSTEP = int(")])
sys.path.insert(0, HERE)
import json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from rig import Char, ease, seg_dist, window

FPS, NFR = 24, 360
HS = float(ARGS.get("hs", "1.0"))
FACES = ARGS.get("faces", "faces")
CAST = json.load(open(os.path.join(HERE, "cast.json")))
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NFR
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.2          # owner: less blur (v1: 0.45)
sc.render.motion_blur_position = "START"     # the shutter opens AT the frame: a cut never blends in the previous shot (v1 ghosted)
sc.view_settings.exposure = 0.1
sc.render.use_persistent_data = True
world((0.01, 0.012, 0.016), 1.0)
RND = random.Random(7)

# ------------------------------------------------------------------ time: story seconds per screen frame (slow-mo slip)
SLOW = (2.42, 3.22, 0.42)


def speed(t):
    a, b, k = SLOW
    if t < a - 0.08 or t > b + 0.08: return 1.0
    if t < a: return 1.0 + (k - 1.0) * ease((t - (a - 0.08)) / 0.08)
    if t > b: return k + (1.0 - k) * ease((t - b) / 0.08)
    return k


TT, t_ = [], 0.0
for f in range(NFR):
    TT.append(t_); t_ += speed(t_) / FPS
T_END = TT[-1]

# ------------------------------------------------------------------ the door of cabin 114: hinged at y=0, opens OUT into the corridor
HG = Vector((-1.08, 0.0, 0.0)); LEAF = 0.82
T_POP = 6.25


def door_a(t):                              # degrees open (into the corridor)
    if t < 5.05: return 0.0
    if t < 5.4: return 1.6 * math.sin(math.pi * (t - 5.05) / 0.175) ** 2        # two yanks: jammed
    if t < 5.6: return 0.0
    if t < T_POP: return 3.0 * ease((t - 5.6) / 0.65)                            # the heave: it creaks
    u = t - T_POP
    if u < 0.3: return 3.0 + 175.0 * (u / 0.3) ** 1.7                           # gives way, flies open
    return 178.0 - 24.0 * math.exp(-(u - 0.3) * 7.0) * abs(math.sin((u - 0.3) * 15.0))   # SLAMS the wall, bounces


def e_dir(a):
    a = math.radians(a); return Vector((math.sin(a), math.cos(a), 0))


def n_dir(a):                                # the corridor-side face
    a = math.radians(a); return Vector((math.cos(a), -math.sin(a), 0))


def handle(t, k=0.0):
    a = door_a(t); return HG + e_dir(a) * (0.72 + k) + n_dir(a) * 0.075 + Vector((0, 0, 1.0))


# ------------------------------------------------------------------ materials
def wpos(N, L, scale=1.0):
    """world position (metres) as texture coordinates, so patterns keep their size on scaled boxes"""
    g = N.new("ShaderNodeNewGeometry"); return g.outputs["Position"]


def carpet_runner():
    """red ship runner with a gold diamond pattern + fibre bump"""
    m = pbr("runner", (0.3, 0.035, 0.04), 0.92); N, L, b = nodes(m)
    wp = wpos(N, L); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    L.new(wp, mp.inputs["Vector"])
    ck = N.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 10.0
    ck.inputs["Color1"].default_value = (0.3, 0.035, 0.04, 1); ck.inputs["Color2"].default_value = (0.22, 0.025, 0.03, 1)
    L.new(mp.outputs["Vector"], ck.inputs["Vector"])
    br = N.new("ShaderNodeTexWave"); br.inputs["Scale"].default_value = 5.0; br.bands_direction = "X"; br.wave_profile = "SAW"
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    br2 = N.new("ShaderNodeTexWave"); br2.inputs["Scale"].default_value = 5.0; br2.bands_direction = "Y"; br2.wave_profile = "SAW"
    L.new(mp.outputs["Vector"], br2.inputs["Vector"])
    mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"; L.new(br.outputs["Fac"], mn.inputs[0]); L.new(br2.outputs["Fac"], mn.inputs[1])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.0; cr.inputs["From Max"].default_value = 0.05
    L.new(mn.outputs["Value"], cr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(cr.outputs["Result"], mx.inputs[0])
    mx.inputs[6].default_value = (0.42, 0.28, 0.08, 1); L.new(ck.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 160; L.new(wp, nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; L.new(nz.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wallpaper():
    """cream wallpaper with fine vertical damask-ish stripes"""
    m = pbr("wallpaper", (0.8, 0.72, 0.58), 0.6); N, L, b = nodes(m)
    wp = wpos(N, L); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0.0)   # vertical stripes
    L.new(wp, mp.inputs["Vector"]); wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 2.2; wv.inputs["Distortion"].default_value = 0.3; wv.inputs["Detail"].default_value = 1.0
    L.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(wv.outputs["Fac"], mx.inputs[0])
    mx.inputs[6].default_value = (0.8, 0.72, 0.58, 1); mx.inputs[7].default_value = (0.72, 0.62, 0.48, 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    return m


M_RUN = carpet_runner(); M_PAPERW = wallpaper()
M_FLOORWOOD = stripes("floorwood", (0.2, 0.11, 0.06), (0.13, 0.07, 0.04), 7.0, 0.35, "Y", 0.2, coat=0.5)
M_GOLD = pbr("gold", (0.75, 0.55, 0.22), 0.3, metal=1.0)
M_WATER = water_mat("puddle", (0.6, 0.66, 0.66), ripple=35.0, strength=0.1)      # tint darkens what is under it: wet carpet
M_WATER.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.16
M_WATER.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.28  # a sheen, not a chrome mirror
M_FLOOD = water_mat("flood", (0.62, 0.86, 0.84), ripple=5.0, strength=0.45)
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.03
M_FLOOD.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.4
M_DROP = pbr("drop", (0.95, 0.98, 1.0), 0.02, trans=1.0, ior=1.33)
M_RING = pbr("ring", (0.95, 0.98, 1.0), 0.02, trans=1.0, ior=1.33)
M_STREAM = pbr("stream", (0.9, 0.95, 1.0), 0.08, trans=0.85, ior=1.33, emit=(0.6, 0.7, 0.8), estr=0.25)
M_ALARM = pbr("alarm", (0.4, 0.02, 0.02), 0.3, emit=(1.0, 0.05, 0.03), estr=0.0)
M_SCONCE = pbr("sconce", (0.95, 0.85, 0.65), 0.6, emit=(1.0, 0.7, 0.4), estr=7.0)
M_PIPE = pbr("pipe", (0.45, 0.46, 0.45), 0.35, metal=0.9)
WATER_MATS = (M_WATER, M_FLOOD)

# ------------------------------------------------------------------ the corridor
Wd, Hh, Y0, Y1 = 2.2, 2.35, -9.8, 20.0
L_ = Y1 - Y0; YM = (Y0 + Y1) / 2
box("floor", (Wd, L_, 0.04), (0, YM, -0.02), M_FLOORWOOD)
box("runner", (1.5, L_, 0.006), (0, YM, 0.003), M_RUN)
for sx in (-1, 1):
    box("runner_edge", (0.03, L_, 0.007), (sx * 0.74, YM, 0.0035), M_GOLD)
box("ceil", (Wd, L_, 0.04), (0, YM, Hh + 0.02), pbr("ceil", (0.7, 0.68, 0.64), 0.7))
for k in range(int(L_ / 1.3)):                                  # ceiling beams: depth rhythm
    box("beam", (Wd, 0.09, 0.12), (0, Y0 + 0.6 + k * 1.3, Hh - 0.05), pbr("beam", (0.6, 0.56, 0.5), 0.6))


def wall_run(side, a_, b_):
    x = side * 1.14
    box("wall", (0.08, b_ - a_, Hh), (x, (a_ + b_) / 2, Hh / 2), M_PAPERW)
    box("wains", (0.02, b_ - a_, 0.95), (x - side * 0.05, (a_ + b_) / 2, 0.475), M_PANEL)
    box("skirt", (0.03, b_ - a_, 0.1), (x - side * 0.065, (a_ + b_) / 2, 0.05), M_WOOD)
    cyl("rail", 0.025, b_ - a_, (x - side * 0.1, (a_ + b_) / 2, 0.95), M_BRASS, rot=(math.pi / 2, 0, 0))
    for y_ in [a_ + 0.3 + 0.65 * k for k in range(int((b_ - a_ - 0.3) / 0.65) + 1)]:
        box("bracket", (0.08, 0.025, 0.025), (x - side * 0.07, y_, 0.95), M_BRASS)


wall_run(1, Y0, Y1)
wall_run(-1, Y0, -0.05); wall_run(-1, 0.87, Y1)
box("lintel", (0.08, 0.92, Hh - 2.07), (-1.14, 0.41, 2.07 + (Hh - 2.07) / 2), M_PAPERW)
for y_ in (-0.05, 0.87):
    box("jamb", (0.12, 0.06, 2.07), (-1.12, y_, 1.035), pbr("jamb", (0.55, 0.42, 0.28), 0.4, coat=0.3))
box("sill", (0.14, 0.92, 0.02), (-1.13, 0.41, 0.01), M_BRASS)
DOOR = empty("DOOR", tuple(HG))
M_DOOR = pbr("door", (0.84, 0.8, 0.72), 0.45, coat=0.3)
box("leaf", (0.045, LEAF, 2.02), (0, LEAF / 2, 1.02), M_DOOR, DOOR)
box("kick", (0.05, LEAF, 0.16), (0, LEAF / 2, 0.1), M_STEEL, DOOR)
for sx in (1, -1):
    box("handle", (0.03, 0.15, 0.025), (sx * 0.065, 0.69, 1.0), M_BRASS, DOOR)
    box("rose", (0.02, 0.05, 0.05), (sx * 0.035, 0.74, 1.0), M_BRASS, DOOR)
box("numplate", (0.01, 0.16, 0.07), (0.03, 0.41, 1.62), M_BRASS, DOOR)
text("114", (0.04, 0.41, 1.62), 0.05, M_INK, DOOR, rot=(math.pi / 2, 0, math.pi / 2))
for k, y_ in enumerate((-7.2, -4.4, 3.4, 6.2, 9.0, 11.8, 14.6, 17.4)):
    cabin_door(None, (-1.08 if k % 2 else 1.08, y_, 0), (math.pi / 2) if k % 2 else (-math.pi / 2), with_map=False, number=str(106 + k * 2))
# light: warm pools from ceiling panels + wall sconces; pulsing red alarm beacons
ALARMS = []
for k in range(11):
    y_ = Y0 + 1.2 + k * 2.6
    box("panel", (0.5, 0.8, 0.02), (0, y_, Hh - 0.005), pbr("panel_on", (1, 1, 1), 0.4, emit=(1.0, 0.86, 0.68), estr=4.0))
    light("AREA", (0, y_, Hh - 0.06), 45, (1.0, 0.84, 0.66), size=0.7)
    for sx in (-1, 1):
        if not (sx < 0 and -0.6 < y_ + 1.3 < 1.5):
            cyl("sconce", 0.06, 0.14, (sx * 1.06, y_ + 1.3, 1.62), M_SCONCE, rot=(0, 0, 0), verts=16)
    if k % 2 == 1:
        light("POINT", (0.95, y_ + 1.3, 1.62), 12, (1.0, 0.65, 0.35), size=0.05)
    if k % 2 == 0:
        cyl("alarm", 0.07, 0.08, (0.0, y_ + 1.3, Hh - 0.05), M_ALARM, verts=20)
        ALARMS.append(light("POINT", (0.0, y_ + 1.3, Hh - 0.18), 0.0, (1.0, 0.08, 0.04), size=0.08))
box("exit_box", (0.08, 0.7, 0.24), (1.07, -8.6, 2.0), pbr("exitbox", (0.05, 0.05, 0.05), 0.4))
text("EXIT", (1.02, -8.6, 2.0), 0.17, pbr("exit", (0.1, 0.9, 0.3), 0.3, emit=(0.15, 1.0, 0.35), estr=10), rot=(math.pi / 2, 0, -math.pi / 2))
box("endwall", (Wd, 0.08, Hh), (0, Y0, Hh / 2), M_PAPERW)
box("endwall2", (Wd, 0.08, Hh), (0, Y1, Hh / 2), M_PAPERW)
cabin_door(None, (-0.41, Y1 - 0.05, 0), math.pi, with_map=False, number="FWD")
box("endwall_w", (Wd, 0.02, 0.95), (0, Y0 + 0.05, 0.475), M_PANEL)
# the burst pipe over puddle 1 + puddle 2 under a dripping seam
cyl("pipe", 0.05, L_, (0.86, YM, Hh - 0.16), M_PIPE, rot=(math.pi / 2, 0, 0), verts=16)


def puddle(name, cx, cy, rx, ry, seed, mat=M_WATER, z=0.008, scale=None):
    rr = random.Random(seed); ph = [rr.uniform(0, 6.28) for _ in range(4)]
    def fn(u, v):
        th = u * 2 * math.pi; w = 1 + 0.14 * math.sin(3 * th + ph[0]) + 0.08 * math.sin(5 * th + ph[1]) + 0.05 * math.sin(9 * th + ph[2])
        return (cx + math.cos(th) * rx * w * v, cy + math.sin(th) * ry * w * v, z)
    return grid(name, 64, 5, fn, mat)


P1 = Vector((0.4, 6.45, 0)); P2 = Vector((0.1, -5.75, 0))
puddle("puddle1", P1.x, P1.y, 0.75, 1.25, 3)
puddle("puddle2", P2.x, P2.y, 0.7, 0.62, 5)
STREAMS = []
for k in range(3):                                   # the jet from the split pipe, a few wobbling strands
    s = cyl("stream", 0.012 - 0.003 * k, 1.0, (0, 0, 0), M_STREAM, verts=10); STREAMS.append(s)
cyl("split", 0.056, 0.12, (0.86, 6.75, Hh - 0.16), pbr("rust", (0.25, 0.1, 0.05), 0.7), rot=(math.pi / 2, 0, 0), verts=16)

# ------------------------------------------------------------------ the cabin (flooded)
box("c_floor", (2.9, 3.4, 0.04), (-2.62, 0.4, -0.02), stripes("cabinfloor", (0.62, 0.48, 0.32), (0.5, 0.37, 0.24), 8.0, 0.4, "X", 0.2, coat=0.3))
box("c_ceil", (2.9, 3.4, 0.04), (-2.62, 0.4, 2.3), pbr("cceil", (0.8, 0.78, 0.74), 0.7))
box("c_back", (0.08, 3.4, 2.35), (-4.1, 0.4, 1.17), M_WALL)
for y_ in (-1.3, 2.1):
    box("c_side", (2.9, 0.08, 2.35), (-2.62, y_, 1.17), M_WALL)
BED = (-3.0, 1.35, 1.9, 0.95)
box("bed", (1.9, 0.95, 0.45), (BED[0], BED[1], 0.22), M_WOOD); box("mattress", (1.85, 0.9, 0.16), (BED[0], BED[1], 0.53), M_LINEN)
box("pillow", (0.35, 0.6, 0.12), (-3.75, 1.35, 0.66), M_PILLOW); box("throw", (0.7, 0.92, 0.04), (-3.3, 1.35, 0.62), M_THROW)
box("headboard", (0.08, 1.0, 0.9), (-3.98, 1.35, 0.75), M_WOOD)
cyl("porthole", 0.24, 0.05, (-4.05, 0.0, 1.45), pbr("storm", (0.02, 0.03, 0.06), 0.2, emit=(0.15, 0.25, 0.45), estr=1.5), rot=(0, math.pi / 2, 0))
cyl("port_ring", 0.28, 0.04, (-4.03, 0.0, 1.45), M_BRASS, rot=(0, math.pi / 2, 0))
LIGHTNING = light("POINT", (-4.4, 0.0, 1.5), 0.0, (0.75, 0.85, 1.0), size=0.3)
box("nightstand", (0.4, 0.4, 0.55), (-3.75, 2.0 - 0.25, 0.27), M_WOOD)
cyl("lamp", 0.12, 0.22, (-3.75, 1.75, 0.68), M_SHADE)
light("POINT", (-3.75, 1.75, 0.8), 35, (1.0, 0.62, 0.32), size=0.1)
light("AREA", (-2.6, 0.4, 2.2), 55, (0.9, 0.85, 0.8), size=1.2)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-2.64, 0.4, 0.07)); _fl = bpy.context.object; _fl.name = "flood"
_fl.scale = (2.86, 3.36, 1); _fl.data.materials.append(M_FLOOD)          # one surface (a closed box of water rendered black)
FLOATS = []                                          # things floating in the flood: a shoe, a book, a toy duck
FLOATS.append(box("float_book", (0.22, 0.16, 0.03), (-2.0, -0.85, 0.075), pbr("book", (0.15, 0.25, 0.55), 0.5)))
FLOATS.append(box("float_shoe", (0.12, 0.26, 0.08), (-3.4, -0.55, 0.08), pbr("shoe", (0.6, 0.15, 0.1), 0.5)))
duck = cyl("duck", 0.07, 0.08, (-3.3, 0.35, 0.08), M_YELLOW, verts=20)
cyl("duckhead", 0.045, 0.06, (0.04, 0, 0.08), M_YELLOW, parent=duck, verts=16); FLOATS.append(duck)
box("case", (0.5, 0.25, 0.7), (-3.5, -1.0, 0.35), M_CASE, rot=(0, 0, 0.3))

# ------------------------------------------------------------------ the actors
hero = Char("HERO", CAST, FACES, head_scale=HS); kid = Char("KID", CAST, FACES, head_scale=HS)
H_C = Vector((-2.05, 0.25, 0)); KB = Vector((-3.05, 1.0, 0.61))      # catch mark; the child on the bed's front edge
T_J0, T_J1, T_SET0, T_SET1 = 8.6, 8.95, 9.72, 10.02             # jump, catch, set down


def hero_story():
    hero.path([(0.0, 0.18, 18.6), (2.4, 0.2, 7.3), (2.56, 0.3, 6.75), (2.75, 0.55, 6.1), (2.95, 0.64, 5.85),
               (3.3, 0.64, 5.78), (3.5, 0.6, 5.6), (4.4, -0.1, 1.65), (4.72, -0.44, 0.95), (4.88, -0.5, 0.82),
               (5.45, -0.5, 0.82), (6.25, -0.46, 0.82), (6.32, -0.42, 0.81), (6.45, 0.05, 0.75), (6.57, 0.35, 0.72),
               (7.25, 0.35, 0.72), (7.42, 0.2, 0.7), (7.62, -0.15, 0.6), (7.85, -0.75, 0.45), (8.05, -1.45, 0.33),
               (8.28, -2.05, 0.25), (8.95, -2.05, 0.25), (9.25, -2.12, 0.1), (9.95, -2.12, 0.1), (10.35, -1.55, 0.38),
               (10.6, -0.9, 0.45), (10.85, -0.25, 0.12), (11.05, 0.12, -0.55), (12.0, 0.15, -4.75),
               (12.2, 0.14, -5.55, 0.36), (12.4, 0.12, -6.35), (12.75, 0.1, -7.5), (13.05, 0.08, -7.95), (T_END, 0.08, -7.95)])


hero_story()
hero.face_lock = [(2.42, 3.4), (6.28, 7.2), (8.28, 9.95)]
hero.face_dir([(0, 0), (2.42, 0), (3.4, 0), (4.8, 270), (8.0, 270), (8.25, 380), (9.95, 380), (13.0, 360), (T_END, 360)])
hero.hips([(0, 0, 0), (2.42, 0.0, -6), (2.55, 0.14, -34), (2.75, 0.3, -30), (3.05, 0.3, -12), (3.3, 0.06, 4), (3.5, 0.0, 0),
           (4.95, 0.0, 0), (5.1, 0.05, -12), (5.2, 0.02, -3), (5.3, 0.06, -14), (5.4, 0.02, -3), (5.5, 0.08, -6),
           (5.75, 0.17, -26), (6.25, 0.18, -30), (6.4, 0.32, -36), (6.55, 0.62, -22), (6.7, 0.6, -14), (7.1, 0.6, -12),
           (7.25, 0.64, 12), (7.45, 0.04, 14), (7.65, 0.0, 0),
           (8.15, 0.06, -4), (8.9, 0.06, -4), (9.0, 0.17, 4), (9.2, 0.06, 0), (9.72, 0.04, 0), (9.88, 0.2, 10), (10.05, 0.0, 0),
           (11.9, 0.0, 0), (12.0, 0.14, 10), (12.08, -0.02, 2), (12.38, 0.0, 4), (12.44, 0.16, 8), (12.6, 0.0, 0),
           (13.05, 0.05, -4), (T_END, 0.04, -3)])
hero.squash([(0, 0), (6.5, 0), (6.56, 0.2), (6.75, 0), (8.92, 0), (8.97, 0.12), (9.15, 0), (11.97, 0.06), (12.05, -0.08),
             (12.2, 0), (12.4, 0.16), (12.6, 0)])
hero.shake(5.6, 6.25, 0.012)
hero.pop(6.56, 0.1); hero.pop(8.96, 0.06)
hero.expr([(0, "determined"), (2.43, "surprised"), (2.52, "terrified"), (2.82, "effort"), (3.3, "relief"), (3.68, "determined"),
           (5.15, "effort"), (6.26, "surprised"), (6.6, "dizzy"), (7.18, "determined"), (7.9, "worried"), (8.3, "determined"),
           (8.96, "joy"), (9.75, "happy"), (10.2, "determined"), (11.85, "surprised"), (12.42, "joy"), (13.05, "relief"), (13.45, "joy")])
hero.solve(FPS, NFR - 1, TT)          # pass 1: torso + facing (the hand and foot pins below lean on it)
SNAP = (list(hero.times), [dict(J) for J in hero.frames])


def H(t, key):                        # hero joint at story time t, from pass 1
    T, F = SNAP; import bisect
    i = max(0, min(len(T) - 2, bisect.bisect_right(T, t) - 1))
    u = 0.0 if T[i + 1] == T[i] else max(0.0, min(1.0, (t - T[i]) / (T[i + 1] - T[i])))
    a, b = F[i][key], F[i + 1][key]
    return a.lerp(b, u) if isinstance(a, Vector) else a + (b - a) * u


def hold_hip(t):                      # where the child's hips are while he holds her (cheek to cheek at his right side)
    rh, rk = hero.r, kid.r
    dz = (kid.T + 0.02 * kid.H + rk) - (hero.T + 0.02 * hero.H + rh)   # her head vs his, hips level
    d = math.sqrt(max(0.0, (rh + rk + 0.012) ** 2 - dz * dz))
    return H(t, "hip") - H(t, "side") * (d + 0.06)


def hold_root(t):
    p = hold_hip(t); return Vector((p.x, p.y, max(0.0, p.z - kid.hip0)))


# hero: hands and feet pins
fw = lambda t: H(t, "fwd"); sd = lambda t: H(t, "side")


def windmill(s, ph):
    def f(t):
        c = H(t, "neck") + sd(t) * (s * 0.32 * hero.H / 1.75) + Vector((0, 0, 0.1))
        a = (t - 2.42) * 16 + ph
        return tuple(c + fw(t) * (0.22 * math.cos(a)) + Vector((0, 0, 0.24 * math.sin(a))))
    return f


hero.hand("L", 2.45, 2.74, windmill(1, 0.0), blend=0.08)
hero.hand("R", 2.45, 3.3, windmill(-1, 2.2), blend=0.08)
RAIL_Y = 5.86
hero.hand("L", 2.8, 3.45, lambda t: (1.0, RAIL_Y, 0.975), blend=0.07, normal=(0, 0, 1), pole=(0.3, 0.6, -0.8))   # grabs the rail
hero.hand("R", 3.5, 3.72, lambda t: tuple(H(t, "head") + fw(t) * (hero.r * 0.95) + Vector((0, 0, hero.r * 0.45)) + sd(t) * 0.06), blend=0.1)  # wipes his brow
hero.foot("L", 2.44, 2.86, lambda t: tuple(hero.root(t) + fw(t) * (0.34 + 0.1 * ease((t - 2.44) / 0.3)) + sd(t) * 0.1 + Vector((0, 0, hero.ank + 0.3 * ease((t - 2.44) / 0.25)))), blend=0.06)
hero.foot("R", 2.46, 2.86, lambda t: tuple(hero.root(t) + fw(t) * (0.25 + 0.15 * ease((t - 2.46) / 0.25)) - sd(t) * 0.1 + Vector((0, 0, hero.ank + 0.06))), blend=0.06)


def scramble(s, ph):                 # feet paddling on the wet floor, cartoon fast, then they grip
    def f(t):
        a = (t - 2.86) * 30 + ph; damp = 1 - ease((t - 2.86) / 0.45)
        base = hero.root(t) + fw(t) * 0.12 + sd(t) * (s * 0.1)
        return tuple(base + fw(t) * (0.2 * math.cos(a) * damp) + Vector((0, 0, hero.ank + 0.09 * max(0.0, math.sin(a)) * damp)))
    return f


hero.foot("L", 2.86, 3.32, scramble(1, 0), blend=0.06)
hero.foot("R", 2.86, 3.32, scramble(-1, math.pi), blend=0.06)
hero.hand("R", 4.95, 6.29, lambda t: tuple(handle(t, 0.03)), blend=0.12, normal=lambda t: tuple(n_dir(door_a(t))), pole=(0.3, 0.6, -1.0))
hero.hand("L", 5.02, 6.29, lambda t: tuple(handle(t, -0.07)), blend=0.12, normal=lambda t: tuple(n_dir(door_a(t))), pole=(0.3, -0.6, -1.0))
hero.foot("R", 5.48, 6.3, lambda t: (-1.04, 1.02, 0.45), blend=0.12)                       # a foot braced on the wall
SIT = lambda s: (lambda t: tuple(hero.root(t) + fw(t) * 0.52 + sd(t) * (s * 0.13) + Vector((0, 0, hero.ank))))
hero.foot("L", 6.36, 7.25, SIT(1), blend=0.1); hero.foot("R", 6.36, 7.25, SIT(-1), blend=0.1)
hero.hand("L", 6.5, 7.15, lambda t: tuple(hero.root(t) - fw(t) * 0.22 + sd(t) * 0.24 + Vector((0, 0, 0.02))), blend=0.1, normal=(0, 0, 1))
hero.hand("R", 6.5, 7.15, lambda t: tuple(hero.root(t) - fw(t) * 0.22 - sd(t) * 0.24 + Vector((0, 0, 0.02))), blend=0.1, normal=(0, 0, 1))
for s, nm in ((1, "L"), (-1, "R")):   # "jump, I've got you": arms open
    hero.hand(nm, 8.18, 8.82, (lambda s: lambda t: tuple(H(t, "neck") + fw(t) * 0.28 + sd(t) * (s * 0.3) + Vector((0, 0, 0.05))))(s), blend=0.15)
hero.hand("R", 8.92, 9.85, lambda t: tuple(hold_hip(t) + Vector((0, 0, 0.12)) + fw(t) * 0.11), blend=0.08, pole=(0, 0, -1))
hero.hand("L", 9.22, 9.6, lambda t: tuple(H(t, "neck") + sd(t) * 0.2 + Vector((0, 0, 0.42 + 0.03 * math.sin(t * 30)))), blend=0.1)   # fist up
for s, nm in ((1, "L"), (-1, "R")):   # the jump: tuck
    hero.foot(nm, 12.03, 12.4, (lambda s: lambda t: tuple(hero.root(t) + sd(t) * (s * hero.hx) + fw(t) * (s * 0.12 * math.sin(math.pi * (t - 12.03) / 0.37))
                                                          + Vector((0, 0, hero.ank + 0.2 * math.sin(math.pi * (t - 12.03) / 0.37)))))(s), blend=0.05)
hero.hand("L", 13.15, 13.55, lambda t: tuple(H(t, "head") + fw(t) * (hero.r * 0.7) + Vector((0, 0, hero.r * 0.55)) + sd(t) * (hero.r * 0.75)), blend=0.12)
hero.look(2.42, 2.8, lambda t: tuple(H(t, "head") - fw(t) * 0.5 + Vector((0, 0, 0.8))))       # eyes to the ceiling as he goes
hero.look(2.8, 3.3, lambda t: (1.0, RAIL_Y, 0.95))
hero.look(4.6, 6.26, lambda t: tuple(handle(t)))
hero.look(6.6, 7.12, lambda t: tuple(H(t, "head") + fw(t) * 1.0 + Vector((0.35 * math.cos(t * 9), 0.35 * math.sin(t * 9), 0.1))))   # dizzy
hero.look(7.55, 9.05, lambda t: tuple(kid.root(t) + Vector((0, 0, 1.0))))
CAM6 = Vector((-1.85, -1.1, 1.1)); CAM8 = lambda t: Vector((0.1, Y0 + 0.4, 0.6))
hero.look(9.05, 9.9, lambda t: tuple(CAM6.lerp(kid.root(t) + Vector((0, 0, 1.1)), 0.3)))
hero.look(11.6, 12.0, lambda t: tuple(P2 + Vector((0, 0, 0.0))))
hero.look(13.1, T_END, lambda t: tuple(CAM8(t)))

# the child
KYAW0 = 50


def kid_path():
    keys = [(0.0, KB.x, KB.y, KB.z), (T_J0, KB.x, KB.y, KB.z)]
    end = hold_root(T_J1)
    for i in range(1, 12):
        u = i / 12; t = T_J0 + u * (T_J1 - T_J0); p = KB.lerp(end, u) - H(t, "side") * (0.16 * math.sin(math.pi * u))
        keys.append((t, p.x, p.y, p.z + 0.42 * math.sin(math.pi * u)))
    t = T_J1
    while t < T_SET0:
        p = hold_root(t); keys.append((t, p.x, p.y, p.z)); t += 1 / 24
    a = hold_root(T_SET0); b = a - H(T_SET0, "side") * 0.12; b.z = 0.0
    for i in range(1, 7):
        u = ease(i / 6); p = a.lerp(b, u); keys.append((T_SET0 + i / 6 * (T_SET1 - T_SET0), p.x, p.y, p.z))
    via = [(10.45, Vector((-2.0, 0.1, 0))), (10.75, Vector((-1.25, 0.4, 0))), (10.95, Vector((-0.6, 0.33, 0)))]
    for tv, pv in via: keys.append((tv, pv.x, pv.y, 0.0))
    t = 11.0
    while t <= T_END + 1e-6:                                   # then she runs beside him, hand in hand
        w = ease((t - 10.95) / 0.4)
        p = via[-1][1].lerp(hero.root(t) - H(t, "side") * (hero.r + kid.r + 0.06), w)
        z = 0.3 * math.sin(math.pi * (t - 12.03) / 0.37) if 12.03 <= t <= 12.4 else 0.0
        keys.append((t, p.x, p.y, z)); t += 1 / 24
    kid.path(keys)


kid_path()
kid.face_lock = [(T_J0, T_SET1 + 0.05)]
kid.calm = [(T_J0 - 0.05, T_SET1 + 0.3)]
kid.face_dir([(0, KYAW0), (T_J0, 53), (T_J1, 110), (T_SET1, 110), (13.05, 0), (T_END, 0)])
kid.hips([(0, 0.04, 8), (7.55, 0.04, 8), (7.7, 0.0, -6), (8.2, 0.0, 0), (8.28, 0.14, 18), (8.55, 0.17, 20), (T_J0, -0.04, -4),
          (8.8, 0.0, -4), (T_J1, 0.0, -5), (9.72, 0.0, -5), (9.9, 0.08, 6), (10.05, 0.0, 0), (11.95, 0.0, 0), (12.0, 0.1, 8),
          (12.07, -0.02, 0), (12.4, 0.12, 6), (12.55, 0.0, 0), (T_END, 0.0, 0)])
kid.squash([(0, 0), (8.5, 0.08), (8.62, -0.12), (8.75, 0), (8.93, 0), (8.97, 0.12), (9.12, 0), (12.4, 0.14), (12.55, 0)])
kid.shake(0.0, 7.5, 0.005)
kid.expr([(0, "terrified"), (7.6, "surprised"), (7.85, "joy"), (8.25, "determined"), (8.58, "joy"), (9.75, "happy"),
          (10.2, "determined"), (11.85, "surprised"), (12.42, "joy")])
sob = lambda t: 0.012 * math.sin(t * 9.0)
kid.hand("R", 0.0, 7.55, lambda t: (KB.x + 0.15, KB.y - 0.15, KB.z + 0.7 + sob(t)), pole=(0, -1, -0.4))   # hugging herself
kid.hand("L", 0.0, 7.55, lambda t: (KB.x + 0.17, KB.y + 0.02, KB.z + 0.68 - sob(t)), pole=(0, 1, -0.4))
for nm, dy in (("L", 0.2), ("R", -0.2)):                 # "HERE!": both arms up, waving
    kid.hand(nm, 7.7, 8.15, (lambda dy: lambda t: (KB.x + 0.1, KB.y + dy, KB.z + 1.22 + 0.05 * math.sin(t * 22)))(dy), blend=0.1)
for nm, dy in (("L", 0.18), ("R", -0.18)):               # anticipation: arms swing back, then forward in the jump
    kid.hand(nm, 8.3, 8.55, (lambda dy: lambda t: (KB.x - 0.25, KB.y + dy + 0.15, KB.z + 0.45))(dy), blend=0.1)
    kid.hand(nm, 8.66, 8.92, (lambda dy: lambda t: tuple(kid.root(t) + (H(t, "head") - kid.root(t)).normalized() * 0.5 + Vector((0, dy * 0.6, 0.85))))(dy), blend=0.06)
kid.hand("L", 8.96, 9.75, lambda t: tuple(H(t, "hip") - H(t, "side") * 0.18 + Vector((0, 0, 0.46))), blend=0.08)   # on his shoulder
kid.hand("R", 9.18, 9.7, lambda t: tuple(kid.root(t) + Vector((0, 0, kid.hip0 + kid.T + 0.4))), blend=0.1)   # joy: arm up
for s, nm in ((1, "L"), (-1, "R")):                       # dangling legs while held, lagging behind her motion
    def dang(t, s=s):
        u = (t - T_J0) / (T_J1 - T_J0)
        tuck = 0.22 * math.sin(math.pi * min(1.0, max(0.0, u))) if t < T_J1 + 0.05 else 0.0
        v = (kid.root(t) - kid.root(t - 0.05)) / 0.05; v.z = 0
        lag = -v * 0.03; lag = lag if lag.length < 0.12 else lag.normalized() * 0.12
        yawv = math.radians(110) if t > T_J1 else math.radians(53)
        side = Vector((math.cos(yawv), math.sin(yawv), 0))
        return tuple(kid.root(t) + side * (s * kid.hx) + lag + Vector((0, 0, kid.ank + tuck + 0.02 * math.sin(t * 7 + s))))
    kid.foot(nm, T_J0 + 0.02, T_SET1 - 0.04, dang, blend=0.06)
for s, nm in ((1, "L"), (-1, "R")):                       # the puddle jump: tuck
    kid.foot(nm, 12.03, 12.4, (lambda s: lambda t: tuple(kid.root(t) + Vector((s * kid.hx, 0, kid.ank + 0.16 * math.sin(math.pi * (t - 12.03) / 0.37)))))(s), blend=0.05)
kid.look(0, 7.55, lambda t: (-2.4 + 0.4 * math.sin(t * 0.9), 0.2, 0.1) if (t % 3.0) < 2.0 else (-1.6, -0.6, 1.2))   # the water ... the door
kid.look(7.55, 9.05, lambda t: tuple(H(t, "head")))
kid.look(9.05, 9.9, lambda t: tuple(CAM6.lerp(H(t, "head"), 0.4)))
kid.look(13.1, 13.5, lambda t: tuple(H(t, "head")))
kid.look(13.5, T_END, lambda t: tuple(CAM8(t)))


def link(t):
    m = (hero.root(t) + kid.root(t)) / 2; return (m.x, m.y, 0.7 + 0.5 * (hero.root(t).z + kid.root(t).z))


hero.hand("R", 10.12, 13.02, link, pole=(0.0, -0.3, -1.0))
kid.hand("L", 10.12, 13.02, link, pole=(0.0, -0.3, -1.0))
kid.hand("R", 13.3, T_END, lambda t: tuple(kid.root(t) + Vector((0.12, 0, kid.hip0 + kid.T + 0.42 + 0.04 * math.sin(t * 20)))), blend=0.15)   # fist pump

hero.solve(FPS, NFR - 1, TT)
kid.solve(FPS, NFR - 1, TT)

# ------------------------------------------------------------------ checks: clearance (no clipping) + camera crop
CUTS = [0.8, 2.4, 3.95, 4.85, 7.55, 7.55, 10.15, 13.1]
SUBJ = {0: ["kid"], 1: ["hero"], 2: ["hero"], 3: ["hero"], 4: ["hero"], 5: ["hero", "kid"], 6: ["hero", "kid"], 7: ["hero", "kid"], 8: ["hero", "kid"]}


def seg_of(t):
    return sum(1 for c in CUTS if t >= c)


def clearance():
    worst = []
    for f in range(0, NFR, 2):
        t = TT[f]; a = door_a(t)
        leaf = [(HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 0.1)), HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 1.95))) for k in range(5)]
        jambs = [(Vector((-1.1, -0.05, 0.1)), Vector((-1.1, -0.05, 2.0))), (Vector((-1.1, 0.87, 0.1)), Vector((-1.1, 0.87, 2.0)))]
        for c1, n1 in ((hero, "hero"), (kid, "kid")):
            for (p, q, r) in c1.capsules(f):
                hands_on = c1 is hero and 4.9 <= t <= 6.35 and r < 0.05
                for (u, v) in leaf:
                    if not hands_on: worst.append((seg_dist(p, q, u, v) - r - 0.025, t, n1 + "-door" + ("(head)" if p == q else "")))
                for (u, v) in jambs:
                    worst.append((seg_dist(p, q, u, v) - r - 0.03, t, n1 + "-doorframe"))
                for pt in (p, q):
                    if pt.x > -1.1:
                        worst.append((1.1 - pt.x - r + (0.08 if c1 is hero and 2.7 <= t <= 3.5 and r < 0.05 else 0), t, n1 + "-wallR"))
                        if not (-0.05 < pt.y < 0.87) and not (c1 is hero and 5.4 <= t <= 6.35 and r < 0.05):
                            worst.append((pt.x + 1.1 - r, t, n1 + "-wallL"))
                    else:
                        worst.append((min(pt.x + 4.06, 2.06 - pt.y, pt.y + 1.26) - r, t, n1 + "-cabin"))
                    if -3.95 < pt.x < -2.05 and 0.875 < pt.y < 1.825 and pt.z < 0.61 - r:
                        worst.append((-0.05, t, n1 + "-bed"))
        hk = hero.capsules(f); kk = kid.capsules(f)
        contact = T_J1 - 0.05 <= t <= T_SET1 + 0.1 or 10.1 <= t <= 13.05
        for i, (p, q, r) in enumerate(hk):
            for j, (u, v, r2) in enumerate(kk):
                if contact and (i >= 2 or j >= 2): continue          # (hands and arms touch on purpose while held / hand in hand)
                worst.append((seg_dist(p, q, u, v) - r - r2, t, "hero-kid" + ("(heads)" if i == 1 and j == 1 else "")))
    worst.sort()
    return ["clearance (m, negative = overlap): worst 14"] + [f"{d:+.3f} at {t:5.2f}s {w}" for d, t, w in worst[:14]]


# ------------------------------------------------------------------ build + key
hero.build(); kid.build()
hero.key(1); kid.key(1)
for f in range(NFR):
    t = TT[f]
    DOOR.rotation_euler = (0, 0, -math.radians(door_a(t))); DOOR.keyframe_insert("rotation_euler", frame=f + 1)
    for k, L in enumerate(ALARMS):                                   # alarm beacons pulse (2 Hz), staggered
        L.data.energy = 30.0 * max(0.0, math.sin(t * 2 * math.pi * 1.0 + k * 0.9)) ** 2; L.data.keyframe_insert("energy", frame=f + 1)
    M_ALARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 + 9.0 * max(0.0, math.sin(t * 2 * math.pi)) ** 2
    M_ALARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f + 1)
    LIGHTNING.data.energy = 900.0 if any(0 <= t - lt < 0.08 or 0.13 <= t - lt < 0.18 for lt in (0.25, 7.7, 9.4)) else 0.0
    LIGHTNING.data.keyframe_insert("energy", frame=f + 1)
    for m in WATER_MATS:
        set_time(m, t * 0.6); m.node_tree.nodes["ripple"].inputs["W"].keyframe_insert("default_value", frame=f + 1)
    for k, s in enumerate(STREAMS):                                  # the jet: a wobbling arc from the split
        top = Vector((0.85 + 0.01 * k, 6.75 + 0.01 * k, Hh - 0.2)); bot = Vector((0.78 + 0.05 * math.sin(t * 9 + k), 6.55 + 0.05 * math.sin(t * 6.3 + k * 2), 0.0))
        d = bot - top; s.location = (top + bot) / 2; s.rotation_mode = "QUATERNION"
        s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); s.scale = (1 + 0.15 * math.sin(t * 23 + k), 1, d.length)
        s.keyframe_insert("location", frame=f + 1); s.keyframe_insert("rotation_quaternion", frame=f + 1); s.keyframe_insert("scale", frame=f + 1)
    for k, o in enumerate(FLOATS):
        o.location.z = 0.075 + 0.008 * math.sin(t * 2.3 + k); o.rotation_euler.z = 0.3 * k + 0.05 * math.sin(t * 0.9 + k)
        o.keyframe_insert("location", frame=f + 1); o.keyframe_insert("rotation_euler", frame=f + 1)

# water you can believe: clear refracting droplets (not white specks), stretched along their flight; ripple rings
SPLASH = []


def splash(t0, at, n, vel, spread, up):
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.004 + RND.random() ** 2 * 0.012)
        d = bpy.context.object; d.data.materials.append(M_DROP); d.rotation_mode = "QUATERNION"
        v0 = Vector(vel) + Vector((RND.uniform(-0.15, 1.0) * spread, RND.uniform(-spread, spread), RND.uniform(0.3, 1.0) * up))
        SPLASH.append((d, t0 + RND.uniform(0, 0.1), Vector(at) + Vector((RND.uniform(-0.1, 0.1), RND.uniform(-0.1, 0.1), 0.01)), v0))


def ring(t0, at, rmax=0.35, life=0.9):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=40, minor_segments=6)
    o = bpy.context.object; o.data.materials.append(M_RING); SPLASH.append((o, t0, Vector(at), ("ring", rmax, life)))


def water_at(p):
    return ((p.x - P1.x) / 0.8) ** 2 + ((p.y - P1.y) / 1.3) ** 2 < 1 or ((p.x - P2.x) / 0.75) ** 2 + ((p.y - P2.y) / 0.65) ** 2 < 1 or \
        (p.x < -1.2 and -1.25 < p.y < 2.05)


splash(2.44, hero.root(2.44) + fw(2.44) * 0.3, 26, fw(2.44) * 2.2, 0.8, 2.0)          # the slip
splash(2.62, hero.root(2.62) + fw(2.62) * 0.5, 16, fw(2.62) * 1.4, 0.7, 1.6)
for t0, at in ((2.42, hero.root(2.42)), (2.6, hero.root(2.6)), (2.85, hero.root(2.85)), (3.0, hero.root(3.0)), (3.15, hero.root(3.15))):
    ring(t0, at, 0.45, 1.0)
for s_ in (1, -1):                                         # every foot that lands in water makes a ring (+ a few drops)
    for (tl, p, y, v) in hero.plants[s_] + kid.plants[s_]:
        if 0 < tl < T_END and p.z < 0.1 and water_at(p):
            ring(tl, p + Vector((0, 0, 0.062 if p.x < -1.2 else 0.0)), 0.22 + 0.08 * min(v, 3), 0.7)
            if v > 1.5: splash(tl, p, 5, Vector((0, 0, 0)), 0.6, 1.4)
for k in range(10):                                        # the jet hitting puddle 1
    ring(0.3 * k + RND.uniform(0, 0.1), Vector((0.78, 6.55, 0)), 0.3, 0.8)
# ------------------------------------------------------------------ camera: purposeful moves, all keyed (cuts never smear)
def cam_at(t):
    s = seg_of(t)
    if s == 0:        # cutaway: the child on the bed, the cabin flooding; slow push-in
        u = ease(t / 0.8); return (-1.4 - 0.12 * u, -0.95 + 0.25 * u, 0.85 + 0.1 * u), (-2.7, 1.0, 1.0), 14 + 2 * u, math.radians(3)
    if s == 1:        # low dolly ahead of the sprint, he gains on the lens
        u = (t - 0.8) / 1.6; hp = hero.root(t)
        return (-0.3, hp.y - 2.9 + 0.6 * u, 0.45), (0.1, hp.y, 1.05), 16, math.radians(-4)
    if s == 2:        # side-on from the left wall, slow motion: the slip, the rail, the scramble
        hp = hero.root(t); hq = hero.root(min(t, 3.4)); u = ease((t - 3.4) / 0.55)
        return (-0.9, hq.y - 2.0 - 0.9 * u, 0.8 + 0.25 * u), (hp.x + 0.1, hp.y - 0.1, 0.85), 15, 0.0
    if s == 3:        # chase from behind: the door ahead on the left, the skid
        hp = hero.root(t); u = ease((t - 3.95) / 0.9)
        return (0.25 + 0.5 * hp.x, hp.y + 2.6 - 0.6 * u, 1.45), (hp.x - 0.45, hp.y - 1.4 + 0.6 * u, 0.95), 16, 0.0
    if s == 4:        # the door struggle, 3/4 from up the corridor; the slam shakes the camera
        u = ease((t - 4.85) / 2.7); sh = 0.03 * math.exp(-10 * max(0.0, t - T_POP - 0.3)) * (t > T_POP + 0.3) * math.sin(t * 95)
        return (-0.62 + 0.08 * u, 2.75 - 0.2 * u + sh, 1.3 + sh), (-0.2, 0.25, 0.85), 13, 0.0
    if s in (5, 6):   # one take in the cabin: her face, he bursts in, the jump, the catch, the joy
        u = ease((t - 7.55) / 0.8); w = ease((t - 9.0) / 1.0)
        look = Vector((-3.0, 0.95, 1.2)).lerp(Vector((-2.42, 0.32, 1.0)), u).lerp(Vector((-2.56, 0.18, 1.0)), w)
        return (-1.9 + 0.05 * w, -1.18 - 0.05 * w, 1.3 - 0.15 * u), tuple(look), 13 - 0.8 * u - 0.6 * w, 0.0
    if s == 7:        # leading the escape down the corridor: out of the door, the puddle leap
        m = (hero.root(t) + kid.root(t)) / 2; cy = max(m.y - 2.9, Y0 + 0.35)
        return (0.35, min(cy, -2.0), 0.75), (0.35 * m.x - 0.05, m.y, 0.95), 14, 0.0
    m = (hero.root(t) + kid.root(t)) / 2               # the end: low hero shot, both safe
    u = ease((t - 13.1) / (T_END - 13.1))
    return (m.x + 0.12, Y0 + 0.4, 0.55 + 0.05 * u), (m.x, m.y, 0.9), 12 + 1.5 * u, math.radians(-3)


cam = camera((0, -3, 1), (0, 0, 1), 18)
for f in range(NFR):
    pos, look, lens, roll = cam_at(TT[f])
    aim(cam, pos, look, lens, roll=roll)
    cam.keyframe_insert("location", frame=f + 1); cam.keyframe_insert("rotation_euler", frame=f + 1)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f + 1)
for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"


for f in range(NFR):
    t = TT[f]; cpos = Vector(cam_at(t)[0])
    for item in SPLASH:
        o, t0, at, v0 = item
        if isinstance(v0, tuple):                          # a ripple ring: grows, thins, sinks away
            u = (t - t0) / v0[2]; vis = 0 <= u <= 1
            o.location = at + Vector((0, 0, 0.012 - 0.03 * u)); s = 0.02 + v0[1] * (1 - (1 - max(0.0, min(1.0, u))) ** 2)
            o.scale = (s, s, 1.0 - 0.6 * max(0.0, u))
        else:
            dt = t - t0; vis = 0 <= dt <= 0.8
            p = at + v0 * dt + Vector((0, 0, -4.9 * dt * dt)); vis = vis and p.z > 0.0
            v = v0 + Vector((0, 0, -9.8 * dt)); o.location = p
            o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized() if v.length > 1e-3 else Vector((0, 0, 1)))
            o.scale = (1, 1, 1 + min(2.5, v.length * 0.35))
        if vis and (o.location - cpos).length < 0.6: vis = False      # never a drop on the lens
        o.hide_render = not vis
        o.keyframe_insert("location", frame=f + 1); o.keyframe_insert("scale", frame=f + 1); o.keyframe_insert("hide_render", frame=f + 1)
        if not isinstance(v0, tuple): o.keyframe_insert("rotation_quaternion", frame=f + 1)


def crop_report():
    bad = []
    for f in range(0, NFR, 3):
        sc.frame_set(f + 1); t = TT[f]
        for who in SUBJ[seg_of(t)]:
            c = hero if who == "hero" else kid; J = c.frames[f]
            pts = {"head": J["head"] + J["up"] * c.r, "feet": (J["ankL"] + J["ankR"]) / 2, "headside": J["head"]}
            for k, p in pts.items():
                v = world_to_camera_view(sc, cam, p)
                if not (0.015 <= v.x <= 0.985 and 0.015 <= v.y <= 0.985) or v.z <= 0:
                    bad.append(f"{t:5.2f}s f{f + 1} {who} {k} ({v.x:.2f},{v.y:.2f})")
    return ["crop (subject points outside the frame): %d" % len(bad)] + bad[:40]


if ARGS.get("check"):
    rep = clearance() + crop_report()
    print("\n".join(rep)); open(os.path.join(A["out"], "checks.txt"), "w").write("\n".join(rep) + "\n")

if ARGS.get("near"):
    fr = int(ARGS["near"]); sc.frame_set(fr); cp = cam.matrix_world.translation
    for o in sc.objects:
        if o.type == "MESH" and not o.hide_render:
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
            d = Vector([max(mn[i] - cp[i], 0, cp[i] - mx[i]) for i in range(3)]).length
            if d < 0.35: print("NEAR", o.name, round(d, 3))
    print("CAM", tuple(round(x, 2) for x in cp))
if ARGS.get("dbg"):
    for t in (8.7, 8.81, 8.9, 8.98, 9.2, 11.6):
        f = min(range(NFR), key=lambda i: abs(TT[i] - t)); a, b = hero.frames[f], kid.frames[f]
        print("DBG", t, "hero head", tuple(round(x, 2) for x in a["head"]), "kid head", tuple(round(x, 2) for x in b["head"]),
              "d", round((a["head"] - b["head"]).length, 3), "need", round(hero.r + kid.r, 3), "kid root", tuple(round(x, 2) for x in kid.root(TT[f])), "hero root", tuple(round(x, 2) for x in hero.root(TT[f])))
FA, FB = int(ARGS.get("a", 1)), int(ARGS.get("b", NFR))
for f in ([int(x) for x in ARGS["list"].split(",")] if ARGS.get("list") else range(FA, FB + 1)):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(A["out"], f"b_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
