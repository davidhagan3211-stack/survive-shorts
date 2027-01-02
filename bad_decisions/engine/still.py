"""python still.py -- SCENE OUT.png [samples] [width]: one private 9:16 style frame"""
import sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); import sets, gaz3, finn, trio
t = time.time(); sets.SCENES[a[0]](); b = time.time() - t; s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; s.cycles.samples = int(a[2]) if len(a) > 2 else 8; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; w = int(a[3]) if len(a) > 3 else 432
r.resolution_x, r.resolution_y = w, int(w * getattr(sets, "ASPECT", 16 / 9)); s.view_settings.view_transform = "Khronos PBR Neutral"; r.filepath = a[1]; t = time.time(); bpy.ops.render.render(write_still=True); print(f"DONE {a[0]} build {b:.1f}s render {time.time() - t:.1f}s {w}px {s.cycles.samples}spp")
