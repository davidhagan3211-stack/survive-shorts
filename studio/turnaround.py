"""Character model sheet: turnaround + expression stills for any rig style, in the approved v1 grade (AgX Punchy).
Each frame number is one still, so the studio workflow can split them over runners:
  1-4  nina  front, 3/4, side, back        5-8  max  front, 3/4, side, back
  9-10 nina / max face 3/4                 11-16 max faces: scared, surprised, relief, joy, determined, annoyed
blender -b -P studio/turnaround.py -- --frames 1-16 --out DIR [--res 0.6] [--samples 64]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from sk.util import principled
from sk.nina import Nina
from sk.pose import base_pose
from director.motion import face_of

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
OUT = arg("--out", "/tmp")
RES = float(arg("--res", "0.6"))
SAMPLES = int(arg("--samples", "64"))
PART, PARTS = int(arg("--part", "0")), int(arg("--parts", "1"))
frames = []
for p in arg("--frames", "1-16").split(","):
    a, _, b = p.partition("-")
    frames += range(int(a), int(b or a) + 1)
frames = [f for i, f in enumerate(frames) if i % PARTS == PART]

VIEWS = {"front": (0, 4.4, 1.0, 0.95), "3q": (-35, 4.4, 1.05, 0.95), "side": (-90, 4.4, 1.0, 0.95), "back": (180, 4.4, 1.05, 0.95),
         "face": (-25, 1.65, 1.48, 1.45)}
JOBS = {1: ("nina", "front", "neutral"), 2: ("nina", "3q", "neutral"), 3: ("nina", "side", "neutral"), 4: ("nina", "back", "neutral"),
        5: ("max", "front", "neutral"), 6: ("max", "3q", "neutral"), 7: ("max", "side", "neutral"), 8: ("max", "back", "neutral"),
        9: ("nina", "face", "neutral"), 10: ("max", "face", "neutral"),
        11: ("max", "face", "scared"), 12: ("max", "face", "surprised"), 13: ("max", "face", "relief"), 14: ("max", "face", "joy"),
        15: ("max", "face", "determined"), 16: ("max", "face", "annoyed")}


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    floor = bpy.data.meshes.new("floor")
    # cyclorama: floor curving up into a backdrop (no horizon line)
    vs, fs = [], []
    for i in range(41):
        t = i / 40
        y = -6 + 14 * t
        z = 0 if y < 2.5 else (y - 2.5) ** 2 * 0.6
        vs += [(-12, y, z), (12, y, z)]
    for i in range(40):
        fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    floor.from_pydata(vs, [], fs)
    for p in floor.polygons:
        p.use_smooth = True
    fo = bpy.data.objects.new("cyc", floor)
    sc.collection.objects.link(fo)
    floor.materials.append(principled("cyc", (0.33, 0.40, 0.52), 0.85))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.16, 0.26, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    for name, loc, e, size, col in (("key", (-2.6, -3.2, 3.4), 650, 2.2, (1.0, 0.93, 0.85)), ("rim", (2.6, 2.6, 2.8), 520, 1.6, (0.7, 0.82, 1.0)),
                                    ("fill", (3.0, -2.5, 1.2), 160, 3.0, (0.75, 0.85, 1.0))):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = e; ld.size = size; ld.color = col
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * RES), int(1920 * RES)
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "Punchy"):
        try:
            sc.view_settings.look = look
            break
        except Exception:
            pass
    return sc, cam


for f in frames:
    style, view, face = JOBS[f]
    sc, cam = scene()
    coll = bpy.data.collections.new("chr"); sc.collection.children.link(coll)
    n = Nina(coll, style)
    ang, dist, h, look = VIEWS[view]
    P = base_pose(yaw=math.radians(-ang))   # the character turns, the camera stays in front of the backdrop
    if view == "face":
        P["head"] = (0.0, 0.0, -0.12)
    out = n.solve(P)
    n.key(out, 1)
    n.key_face(face_of(face, 1), 1)
    n.key_torch(0.0, 1)
    sc.frame_set(1)
    a = 0.0
    cam.data.lens = 50 if view != "face" else 60
    cam.location = (math.sin(a) * dist, -math.cos(a) * dist, h)
    cam.rotation_euler = (Vector((0, 0, look)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    with open(os.path.join(OUT, f"f_{f:04d}.txt"), "w") as fh:
        fh.write(f"{style} {view} {face}\n")
print("DONE")
