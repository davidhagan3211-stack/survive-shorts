"""python shoot.py -- SCENE LINES.json OUTDIR WIDTH SPP FPS PART PARTS [t0 t1 | at t t t]: renders every PARTS-th frame; finished frames are skipped (resume)"""
import importlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
a = sys.argv[sys.argv.index("--") + 1:]; name, lines, out = a[:3]; w, spp, fps, part, parts = map(int, a[3:8]); bpy.ops.wm.read_factory_settings(use_empty=True)
mod = importlib.import_module(name); at = [round(float(x) * fps) for x in a[9:]] if a[8:9] == ["at"] else None; t0, t1 = map(float, a[8:10]) if len(a) > 9 and not at else (0, mod.END); os.makedirs(out, exist_ok=True); q = time.time(); S = mod.Scene(json.load(open(lines))); print(f"BUILD {time.time() - q:.1f}s", flush=True)
s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; c = s.cycles; c.samples = spp; c.use_denoising = True; c.max_bounces = 5; c.use_adaptive_sampling = True; r.use_persistent_data = True; r.resolution_x, r.resolution_y = w, w * 16 // 9; s.view_settings.view_transform = "Khronos PBR Neutral"; r.threads_mode = "FIXED"; r.threads = max(1, os.cpu_count() // parts)
for i in (at or range(round(t0 * fps), round(t1 * fps)))[part::parts]:
    p = f"{out}/{i:05d}.png"
    if os.path.exists(p): continue
    q = time.time(); S.frame(i / fps); m = time.time() - q; r.filepath = out + f"/_tmp{part}.png"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, p); print(f"FRAME {i} pose {m:.1f}s all {time.time() - q:.1f}s", flush=True)
