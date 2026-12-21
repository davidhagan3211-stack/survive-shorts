"""Stick Happens ANIMATION BENCHMARK (owner, 2026-12-21): 13 s, native 1080 x 1920, private.
Thin-3D stickmen (rig.py) in the ship corridor set (same kit as the sinking-ship episode):
  0.0-3.0  the hero RUNS toward the camera (planted feet, arm swing, lean, bob), slows and stops at a cabin door
  3.0-6.3  grabs the handle with both hands; the door is jammed (first pull: strain, effort face); second pull: the
           door swings open and he steps back WITH it, hands staying on the handle
  6.3-8.2  inside: the crying kid looks up (sad -> surprised -> relief); the hero walks round the door edge
  8.2-10.4 the kid runs out; the hero crouches; they hug (his arm round her back, her hand on his shoulder)
  10.4-13  he takes her hand and they run toward the camera together, hand in hand
  blender -b -P bench.py -- --a 1 --b 312 --out DIR --faces DIR [--res 1.0 --samples 32] [--check 1]
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else __file__))
EP = os.path.join(HERE, "..", "hybrid", "episodes", "sinking_ship_ep001", "blender")
av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARGS = {av[i].lstrip("-"): av[i + 1] for i in range(0, len(av) - 1, 2)}
# the episode's render settings + set kit (pbr, box, cyl, light, camera, aim, materials, mat_noise_col, text, ...)
sys.argv = [sys.argv[0], "--", "--shot", "0", "--a", ARGS.get("a", "1"), "--b", ARGS.get("b", "1"), "--cards", "none",
            "--out", ARGS.get("out", "out"), "--res", ARGS.get("res", "1.0"), "--samples", ARGS.get("samples", "32")]
exec(open(os.path.join(EP, "opening.py")).read().split("# ================================================================ SHOT 1")[0])
_ep = open(os.path.join(EP, "episode.py")).read()
exec(_ep[_ep.index("def mat_noise_col"):_ep.index("\nSTEP = int(")])
sys.path.insert(0, HERE)
import json
from mathutils import Vector
from rig import Char, ease, seg_dist

FPS, SEC = 24, 13.0
NFR = int(FPS * SEC)
FACES = ARGS.get("faces", "faces")
CAST = json.load(open(os.path.join(HERE, "cast.json")))
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NFR
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.exposure = 0.15
sc.render.use_persistent_data = True
world((0.01, 0.012, 0.016), 1.0)

# ------------------------------------------------------------------ the door (pushed open INTO the cabin)
HG = Vector((-1.08, 0.0, 0.0)); LEAF = 0.82
T_HIT = 5.55                                # the shoulder-barge lands


def door_a(t):                              # degrees open (inward)
    if t < 4.0: return 0.0
    if t < 5.0: return 3.0 * math.sin(math.pi * (t - 4.0) / 0.5) ** 2          # two shoves: jammed
    if t < T_HIT: return 0.0
    u = min(1.0, (t - T_HIT) / 0.5); return 128.0 * (1 - (1 - u) ** 3) - 5.0 * math.sin(math.pi * u) * (u > 0.7)   # flung wide


def e_dir(a):
    a = math.radians(a); return Vector((-math.sin(a), math.cos(a), 0))


def n_dir(a):                                # the corridor-side face
    a = math.radians(a); return Vector((math.cos(a), math.sin(a), 0))


def handle(t, k=0.0):
    a = door_a(t); return HG + e_dir(a) * (0.72 + k) + n_dir(a) * 0.065 + Vector((0, 0, 1.0))


def on_door(t, along, z):                    # a point on the corridor face of the leaf
    a = door_a(t); return HG + e_dir(a) * along + n_dir(a) * 0.04 + Vector((0, 0, z))


# ------------------------------------------------------------------ the set: ship corridor + the kid's cabin
Wd, Hh, Y0, Y1 = 2.2, 2.35, -8.0, 13.0
L = Y1 - Y0
box("floor", (Wd, L, 0.04), (0, (Y0 + Y1) / 2, -0.02), M_CORR_CARPET)
box("ceil", (Wd, L, 0.04), (0, (Y0 + Y1) / 2, Hh + 0.02), pbr("ceil", (0.72, 0.7, 0.66), 0.7))
box("wallR", (0.08, L, Hh), (1.14, (Y0 + Y1) / 2, Hh / 2), M_WALL)
box("wainsR", (0.02, L, 0.95), (1.09, (Y0 + Y1) / 2, 0.475), M_PANEL)
cyl("railR", 0.025, L, (1.04, (Y0 + Y1) / 2, 0.95), M_BRASS, rot=(math.pi / 2, 0, 0))
for a_, b_ in ((Y0, -0.05), (0.87, Y1)):                 # left wall with the doorway gap (y 0 .. 0.82)
    box("wallL", (0.08, b_ - a_, Hh), (-1.14, (a_ + b_) / 2, Hh / 2), M_WALL)
    box("wainsL", (0.02, b_ - a_, 0.95), (-1.09, (a_ + b_) / 2, 0.475), M_PANEL)
    cyl("railL", 0.025, b_ - a_, (-1.04, (a_ + b_) / 2, 0.95), M_BRASS, rot=(math.pi / 2, 0, 0))
box("lintel", (0.08, 0.92, Hh - 2.07), (-1.14, 0.41, 2.07 + (Hh - 2.07) / 2), M_WALL)
for y_ in (-0.05, 0.87):
    box("jamb", (0.12, 0.06, 2.07), (-1.12, y_, 1.035), pbr("jamb", (0.55, 0.42, 0.28), 0.4, coat=0.3))
DOOR = empty("DOOR", tuple(HG))
box("leaf", (0.045, LEAF, 2.02), (0, LEAF / 2, 1.02), pbr("door", (0.84, 0.8, 0.72), 0.45, coat=0.3), DOOR)
box("kick", (0.05, LEAF, 0.16), (0, LEAF / 2, 0.1), M_STEEL, DOOR)
for sx in (1, -1):
    box("handle", (0.03, 0.14, 0.025), (sx * 0.06, 0.72, 1.0), M_BRASS, DOOR)
    box("rose", (0.02, 0.05, 0.05), (sx * 0.03, 0.75, 1.0), M_BRASS, DOOR)
box("numplate", (0.01, 0.16, 0.07), (0.03, 0.41, 1.62), M_BRASS, DOOR)
text("114", (0.04, 0.41, 1.62), 0.05, M_INK, DOOR, rot=(math.pi / 2, 0, math.pi / 2))
for k, y_ in enumerate((-6.0, -3.2, 3.0, 5.8, 8.6)):     # other cabin doors (closed)
    cabin_door(None, (-1.08 if k % 2 else 1.08, y_, 0), (math.pi / 2) if k % 2 else (-math.pi / 2), with_map=False, number=str(108 + k * 2))
lights = []
for k in range(8):
    y_ = Y0 + 1.5 + k * 2.6
    box("panel", (0.5, 0.9, 0.02), (0, y_, Hh - 0.005), pbr("panel_on", (1, 1, 1), 0.4, emit=(1.0, 0.86, 0.68), estr=5.0))
    lights.append(light("AREA", (0, y_, Hh - 0.05), 70, (1.0, 0.84, 0.66), size=0.8, rot=(0, 0, 0)))
    if k % 2 == 0:
        for sx in (-1, 1):
            box("strip", (0.03, 0.5, 0.05), (sx * 1.08, y_ + 1.3, Hh - 0.12), M_RED)
box("exit_box", (0.7, 0.08, 0.24), (0, Y0 + 0.06, Hh - 0.3), pbr("exitbox", (0.05, 0.05, 0.05), 0.4))
text("EXIT", (0, Y0 + 0.11, Hh - 0.3), 0.17, pbr("exit", (0.1, 0.9, 0.3), 0.3, emit=(0.15, 1.0, 0.35), estr=10), rot=(math.pi / 2, 0, math.pi))
# the cabin behind the door (x < -1.18)
box("c_floor", (2.9, 3.4, 0.04), (-2.62, 0.4, -0.02), M_CORR_CARPET)
box("c_ceil", (2.9, 3.4, 0.04), (-2.62, 0.4, 2.3), pbr("cceil", (0.8, 0.78, 0.74), 0.7))
box("c_back", (0.08, 3.4, 2.35), (-4.1, 0.4, 1.17), M_WALL)
for y_ in (-1.3, 2.1):
    box("c_side", (2.9, 0.08, 2.35), (-2.62, y_, 1.17), M_WALL)
box("bed", (1.9, 0.95, 0.45), (-3.0, 1.6, 0.22), M_WOOD); box("mattress", (1.85, 0.9, 0.16), (-3.0, 1.6, 0.53), M_LINEN)
box("pillow", (0.35, 0.6, 0.12), (-3.75, 1.6, 0.66), M_PILLOW); box("throw", (0.7, 0.92, 0.04), (-2.5, 1.6, 0.62), M_THROW)
box("case", (0.5, 0.25, 0.7), (-2.4, -1.0, 0.35), M_CASE, rot=(0, 0, 0.3))
cyl("porthole", 0.24, 0.05, (-4.05, 0.2, 1.45), pbr("storm", (0.02, 0.03, 0.06), 0.2, emit=(0.15, 0.25, 0.45), estr=1.5), rot=(0, math.pi / 2, 0))
cyl("port_ring", 0.28, 0.04, (-4.03, 0.2, 1.45), M_BRASS, rot=(0, math.pi / 2, 0))
box("nightstand", (0.4, 0.4, 0.55), (-3.75, -0.3, 0.27), M_WOOD)
cyl("lamp", 0.12, 0.22, (-3.75, -0.3, 0.68), M_SHADE)
light("POINT", (-3.75, -0.3, 0.8), 40, (1.0, 0.62, 0.32), size=0.1)
light("AREA", (-2.6, 0.4, 2.2), 60, (0.9, 0.85, 0.8), size=1.2)

# ------------------------------------------------------------------ the actors
hero = Char("HERO", CAST, FACES); kid = Char("KID", CAST, FACES)
HR = Vector((-1.5, 0.27, 0)); KR = Vector((-1.84, 0.89, 0))       # the hug marks (heads cheek to cheek, ~0.6 m apart)
hero.path([(0.0, 0.35, 9.8), (1.0, 0.3, 6.6), (2.2, 0.05, 2.9), (2.85, -0.4, 0.75), (3.25, -0.52, 0.45), (5.0, -0.52, 0.45),
           (5.38, -0.22, 0.45), (5.47, -0.22, 0.45), (5.62, -0.6, 0.44), (5.78, -0.78, 0.43), (6.05, -1.02, 0.42), (6.35, -1.25, 0.42), (7.5, -1.25, 0.42),
           (8.0, HR.x, HR.y), (10.4, HR.x, HR.y), (10.9, -1.15, 0.42), (11.3, -0.45, 0.36), (11.8, 0.3, -0.5), (13.0, 0.38, -6.2)])
hero.face_lock = [(5.3, 5.5)]                              # the run-up step goes BACKWARD, still facing the door
hero.face_dir([(0, 0), (3.25, 270), (8.0, 270), (10.35, 270)])
hero.hips([(0, 0, 0), (2.9, 0.03, -6), (3.3, 0.0, 0), (4.05, 0.05, 16), (4.3, 0.02, 5), (4.6, 0.06, 18), (4.95, 0.02, 4),
           (5.4, 0.1, -4), (5.6, 0.04, 9), (5.9, 0.06, 12), (6.3, 0.0, 0), (7.6, 0.04, 6), (8.15, 0.3, 16), (10.0, 0.3, 16), (10.35, 0.0, 0)])
POLE_PUSH = (0.4, 0.0, -1.0)
hero.hand("R", 3.45, 4.98, lambda t: tuple(handle(t, 0.04)), pole=POLE_PUSH)
hero.hand("L", 3.6, 4.98, lambda t: tuple(on_door(t, 0.32, 1.28)), pole=POLE_PUSH)
hero.hand("R", 5.55, 5.8, lambda t: tuple(on_door(t, 0.62, 1.15)), pole=POLE_PUSH, blend=0.1)      # the barge: both hands
hero.hand("L", 5.55, 5.8, lambda t: tuple(on_door(t, 0.3, 1.15)), pole=POLE_PUSH, blend=0.1)
hero.hand("R", 8.35, 10.0, lambda t: (KR.x - 0.1, KR.y - 0.08, 0.68), pole=(0.0, 1.0, 0.3))      # round her back
hero.hand("L", 8.5, 10.0, lambda t: (KR.x + 0.06, KR.y - 0.2, 0.6), pole=(0.3, -1.0, -0.4))       # holding her arm


def link(t):
    m = (hero.root(t) + kid.root(t)) / 2; return (m.x, m.y, 0.72)


hero.hand("R", 10.45, 13.0, link, pole=(0.0, 1.0, -0.6))
hero.look(2.6, 5.9, lambda t: tuple(handle(t)))
hero.look(6.0, 8.1, lambda t: tuple(kid.root(t) + Vector((0, 0, 1.0))))
hero.look(8.1, 10.3, lambda t: tuple(kid.root(t) + Vector((0, 0, 1.15))))
hero.look(11.9, 12.5, lambda t: tuple(kid.root(t) + Vector((0, 0, 0.9))))
hero.expr([(0, "worried"), (3.9, "angry"), (6.05, "surprised"), (6.9, "relief"), (8.3, "happy"), (10.35, "worried")])

KS = Vector((-2.9, 0.6, 0))
kid.path([(0.0, KS.x, KS.y), (7.0, KS.x, KS.y), (7.5, -2.35, 0.82), (8.05, KR.x, KR.y), (10.4, KR.x, KR.y), (10.95, -1.65, 0.5),
          (11.45, -0.95, 0.42), (11.95, -0.2, -0.2), (13.0, -0.1, -5.8)])
kid.face_dir([(0, 60), (8.05, 90), (10.3, 90)])
kid.hips([(0, 0.03, 10), (5.55, 0.03, 10), (5.7, -0.05, -8), (5.95, 0.0, -2), (6.8, 0.0, 0), (8.2, 0.0, 6), (10.0, 0.0, 6), (10.3, 0.0, 0)])
sob = lambda t: 0.012 * math.sin(t * 8.5)
kid.hand("R", 0.0, 5.55, lambda t: (KS.x + 0.16, KS.y - 0.12, 0.72 + sob(t)), pole=(0, -1, -0.4))             # hugging herself, sobbing
kid.hand("L", 0.0, 5.55, lambda t: (KS.x + 0.16, KS.y + 0.04, 0.7 - sob(t)), pole=(0, 1, -0.4))
kid.hand("L", 6.5, 7.0, lambda t: (KS.x + 0.22, KS.y + 0.16, 1.02), pole=(0, 1, -0.5))                        # hand up: "here!"
kid.hand("R", 8.3, 10.0, lambda t: tuple(hero.root(t) + Vector((-0.12, 0.2, 0.76))), pole=(0.0, -1.0, 0.4))   # on his arm
kid.hand("L", 10.45, 13.0, link, pole=(0.0, -1.0, -0.6))
kid.look(0, 5.6, lambda t: (KS.x + 0.5, KS.y - 0.15, 0.2))                          # head down, crying
kid.look(5.6, 10.3, lambda t: tuple(hero.root(t) + Vector((0, 0, 1.2))))
kid.expr([(0, "sad"), (5.63, "scared"), (6.1, "surprised"), (6.8, "relief"), (8.4, "happy"), (10.35, "worried")])

for ch in (hero, kid):
    ch.solve(FPS, NFR - 1)

# ------------------------------------------------------------------ clearance report (no clipping)
if ARGS.get("check"):
    worst = []
    for f in range(0, NFR, 2):
        t = f / FPS; a = door_a(t)
        leaf = [(HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 0.1)), HG + e_dir(a) * (LEAF * k / 4) + Vector((0, 0, 1.95))) for k in range(5)]
        jambs = [(Vector((-1.1, -0.05, 0.1)), Vector((-1.1, -0.05, 2.0))), (Vector((-1.1, 0.87, 0.1)), Vector((-1.1, 0.87, 2.0)))]
        for c1, n1 in ((hero, "hero"), (kid, "kid")):
            for (p, q, r) in c1.capsules(f):
                for (u, v) in leaf:
                    if c1 is hero and 3.3 <= t <= 6.0 and r < 0.05: continue       # his hands ARE on the door
                    worst.append((seg_dist(p, q, u, v) - r - 0.025, t, n1 + "-door" + ("(head)" if p == q else "")))
                for (u, v) in jambs:
                    worst.append((seg_dist(p, q, u, v) - r - 0.03, t, n1 + "-doorframe"))
                for pt in (p, q):
                    if pt.x > -1.1:                                                   # corridor walls
                        worst.append((1.1 - pt.x - r, t, n1 + "-wallR"))
                        if not (-0.05 < pt.y < 0.87): worst.append((pt.x + 1.1 - r, t, n1 + "-wallL"))
                    else:                                                             # cabin walls
                        worst.append((min(pt.x + 4.06, 2.06 - pt.y, pt.y + 1.26) - r, t, n1 + "-cabin"))
        if not (8.4 <= t <= 10.0 or t >= 10.45):          # (hug + hand-hold: hands meet on purpose)
            for (p, q, r) in hero.capsules(f):
                for (u, v, r2) in kid.capsules(f):
                    worst.append((seg_dist(p, q, u, v) - r - r2, t, "hero-kid"))
        else:
            for (p, q, r) in hero.capsules(f)[:2]:
                for (u, v, r2) in kid.capsules(f)[:2]:
                    worst.append((seg_dist(p, q, u, v) - r - r2, t, "hero-kid body/head"))
    worst.sort()
    rep = ["clearance (m, negative = overlap): worst 12"] + [f"{d:+.3f} at {t:5.2f}s {w}" for d, t, w in worst[:12]]
    print("\n".join(rep)); open(os.path.join(A["out"], "clearance.txt"), "w").write("\n".join(rep) + "\n")

hero.build(); kid.build()
hero.key(1); kid.key(1)
for f in range(NFR):                                       # the door, keyed per frame
    DOOR.rotation_euler = (0, 0, math.radians(door_a(f / FPS))); DOOR.keyframe_insert("rotation_euler", frame=f + 1)


# ------------------------------------------------------------------ camera: cuts + moves, all keyed
def cam_at(t):
    if t < 3.0:                                                 # low, ahead of the runner, backing off
        hp = hero.root(t); cy = max(hp.y - 3.1, -2.3)
        return (0.55 + 0.03 * math.sin(t * 5), cy, 0.55 + 0.015 * math.sin(t * 7)), (hp.x * 0.7, hp.y, 1.0), 24, 0.0
    if t < 6.25:                                                # 3/4 front: the strain on his face, the shove
        u = ease((t - 3.0) / 3.25); sh = 0.025 * math.exp(-12 * max(0, t - T_HIT)) * (t > T_HIT) * math.sin(t * 90)
        return (0.85 - 0.2 * u, -1.6 + 0.35 * u + sh, 1.4), (-0.85, 0.45, 1.05), 24, 0.0
    if t < 7.3:                                                 # inside the cabin: HER reaction
        u = ease((t - 6.25) / 1.05)
        k = kid.root(t) + Vector((0, 0, 0.85)); m = (kid.root(t) + hero.root(t)) / 2 + Vector((0, 0, 0.95))
        w = ease((t - 6.95) / 0.6)                              # her reaction, then she looks at him
        return (-1.42, 1.62 - 0.1 * u, 1.2), tuple(k.lerp(m, w)), 20, 0.0
    if t < 9.25:                                                # from the corridor: she runs to him, the hug, HER face
        u = ease((t - 7.3) / 1.95)
        return (0.3 - 0.15 * u, 0.6, 1.2), (-1.85 + 0.1 * u, 0.72, 1.0 + 0.05 * u), 22, 0.0
    if t < 10.4:                                                # then inside: HIS face, slow orbit
        u = ease((t - 9.25) / 1.15); th = math.radians(160 + 35 * u); c = Vector((-1.66, 0.62, 0.95))
        return (c.x + 1.85 * math.cos(th), c.y + 1.3 * math.sin(th), 1.05 - 0.08 * u), tuple(c), 20, 0.0
    if t < 11.4:                                                # out of the door, hand in hand
        return (0.72, -1.3, 1.05), (-0.9, 0.35, 0.95), 22, 0.0
    m = (hero.root(t) + kid.root(t)) / 2; cy = max(m.y - 2.9, -7.5)
    return (0.18 + 0.02 * math.sin(t * 6), cy, 0.62), (0.15, m.y, 0.88), 22, math.radians(-3)


cam = camera((0, -3, 1), (0, 0, 1), 24)
for f in range(NFR):
    pos, look, lens, roll = cam_at(f / FPS)
    aim(cam, pos, look, lens, roll=roll)
    cam.keyframe_insert("location", frame=f + 1); cam.keyframe_insert("rotation_euler", frame=f + 1)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f + 1)

for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):   # cuts never smear in motion blur
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"
FA, FB = int(ARGS.get("a", 1)), int(ARGS.get("b", NFR))
for f in range(FA, FB + 1):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(A["out"], f"b_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
