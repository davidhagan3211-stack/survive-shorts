"""Turnaround stills of Nina on a grey floor (model check). blender -b -P studio/test_model.py -- --out DIR"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix
from sk.util import principled
from sk.nina import Nina
from sk.pose import base_pose, base_face

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[argv.index("--out") + 1] if "--out" in argv else "/tmp"
res = float(argv[argv.index("--res") + 1]) if "--res" in argv else 0.5
pose = argv[argv.index("--pose") + 1] if "--pose" in argv else "rest"
style = argv[argv.index("--style") + 1] if "--style" in argv else None
views = [int(x) for x in argv[argv.index("--views") + 1].split(",")] if "--views" in argv else None
samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 24

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
coll = bpy.data.collections.new("nina"); sc.collection.children.link(coll)
n = Nina(coll, style)
P, F = base_pose(), base_face()
if pose == "act":
    P["spine"] = (0.15, 0.1, 0.2)
    P["head"] = (-0.15, 0.1, -0.3)
    P["hand.R"] = {"wrist": (-0.25, -0.40, 1.05), "fwd": (-0.3, -1, 0.1), "pole": (-0.8, 0.3, -0.4)}
    P["hand.L"] = {"wrist": (0.12, -0.20, 1.02), "fwd": (0, -1, 0.3), "pole": (0.8, 0.3, -0.4)}
    P["pelvis_off"] = Vector((0, 0, -0.05))
    P["foot.R"] = {"pos": Vector((-0.16, -0.12, 0))}
    F["mouth"] = {"grin": 1.0}; F["teeth"] = 0.3
    F["brow"] = {"R": (0.02, -10), "L": (0.02, -10)}
    F["gaze"] = (0.3, 0.1)
out_m = n.solve(P)
n.key(out_m, 1)
n.key_face(F, 1)
n.key_torch(1.0, 1)
sc.frame_set(1)

floor = bpy.data.meshes.new("floor"); floor.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
fo = bpy.data.objects.new("floor", floor); sc.collection.objects.link(fo); floor.materials.append(principled("fl", (0.5, 0.52, 0.56), 0.8))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
for name, typ, loc, e, size in (("key", "AREA", (-2.5, -3, 3.2), 500, 2.0), ("rim", "AREA", (2.5, 2.5, 2.5), 350, 1.5)):
    ld = bpy.data.lights.new(name, typ); ld.energy = e; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = int(1080 * res), int(1920 * res)
sc.view_settings.view_transform = "AgX"
for i, (ang, dist, h, look) in enumerate(((0, 4.2, 1.0, 1.0), (-35, 4.2, 1.1, 1.0), (90, 4.2, 1.0, 1.0), (180, 4.2, 1.1, 1.0), (-20, 1.5, 1.5, 1.48), (0, 1.3, 1.5, 1.48))):
    if views is not None and i not in views:
        continue
    a = math.radians(ang)
    cam.location = (math.sin(a) * dist, -math.cos(a) * dist, h)
    cam.rotation_euler = (Vector((0, 0, look)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, f"model_{style or 'nina'}_{pose}_{i}.png")
    bpy.ops.render.render(write_still=True)
print("DONE")
