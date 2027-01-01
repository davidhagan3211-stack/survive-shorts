"""python sheets.py -- KIND WHO OUTDIR [samples] [height]: KIND = turn (front, 3/4, left profile, back) | expr (12 faces) | lineup (WHO = all)"""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; kind, who, out = a[:3]; spp = int(a[3]) if len(a) > 3 else 16; H = int(a[4]) if len(a) > 4 else 900
bpy.ops.wm.read_factory_settings(use_empty=True)
from geo import *; from sets import area, world, mt, quad; from body import Actor; from cast import CAST; from acting import EXPR, express
s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; r.use_persistent_data = True; s.view_settings.view_transform = "Khronos PBR Neutral"; t0 = time.time()
names = list(CAST) if who == "all" else [who]; A = []
for i, n in enumerate(names): x = Actor(n, CAST[n]); x.stance(); x.root.location = ((i - (len(names) - 1) / 2) * .80, 0, 0); A.append(x)
bg = mt("#DCE3EA", .95); n = 24; prof = [(-9, 0)] + [(2.2 + 1.2 * math.sin(k * math.pi / 16), 1.2 - 1.2 * math.cos(k * math.pi / 16)) for k in range(9)] + [(3.4, 9)]; v = [(x, y, z) for y, z in prof for x in (-12, 12)]; obj("cyc", v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(prof) - 1)], bg)
world("#EEF2F8", .55); area((-2.2, -3.4, 3.0), (0, 0, 1.0), 190 if who == "all" else 125, 1.8, (1, .94, .87)); area((3., -2.4, 1.6), (0, 0, 1), 60, 1.8, (.82, .9, 1)); area((0, 1.9, 2.9), (0, 0, 1.3), 110, 1.6)
c = bpy.data.cameras.new("c"); c.sensor_fit = "VERTICAL"; o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o
def look(x, z, h, w, d=9.): c.angle = 2 * math.atan(h / 2 / d); o.location = (x, -d, z); o.rotation_euler = (math.pi / 2, 0, 0); r.resolution_y = H; r.resolution_x = int(H * w / h) // 2 * 2
def shoot(f): r.filepath = os.path.join(out, f + ".png"); bpy.ops.render.render(write_still=True)
if kind == "lineup": look(0, 1.06, 2.30, 4.15); shoot("lineup")
if kind == "turn":
    look(0, 1.06, 2.30, 1.02)
    for k, z in (("1_front", 0), ("2_three_quarter", 40), ("3_left_profile", -90), ("4_back", 180)): A[0].root.rotation_euler = (0, 0, math.radians(z)); shoot(f"turn_{who}_{k}")
if kind == "expr":
    x = A[0]; x.root.rotation_euler = (0, 0, math.radians(14)); z = x.headpiv.matrix_basis.translation.z; up = .10 if who == "nia" else .03; look(.0, z + up, .86 if who == "nia" else .74, .74)
    for i, e in enumerate(EXPR): express(x.face, e); shoot(f"expr_{who}_{i:02d}_{e}")
print(f"DONE {kind} {who} {time.time() - t0:.0f}s")
