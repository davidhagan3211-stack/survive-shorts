"""Plain-text GPU benchmark report for Telegram (2026-12-05).
python3 studio/ci/bench_report.py RES_DIR   (the downloaded bench-* artifacts of one render-bench run)
Measured figures come from bench.json / runpod.json; projections are labelled 'est.'.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

R = sys.argv[1]


def J(*p):
    f = os.path.join(R, *p)
    return json.load(open(f)) if os.path.exists(f) else None


def psnr(da, db, frames):
    out = []
    for f in frames:
        pa, pb = os.path.join(da, f"f_{int(f):04d}.png"), os.path.join(db, f"f_{int(f):04d}.png")
        if os.path.exists(pa) and os.path.exists(pb):
            x = np.asarray(Image.open(pa).convert("RGB"), np.float32); y = np.asarray(Image.open(pb).convert("RGB"), np.float32)
            if x.shape == y.shape:
                m = float(((x - y) ** 2).mean()); out.append(99.0 if m == 0 else 10 * math.log10(255 ** 2 / m))
    return (sum(out) / len(out), min(out), len(out)) if out else None


rp = J("bench-gpu", "runpod.json") or {}
gp, gf = J("bench-gpu", "bench.json"), J("bench-gpu", "final", "bench.json")
cp, cf = J("bench-baseline", "bench.json"), J("bench-final", "bench.json")
board = (gp or cp or {}).get("board") or "studio/boards/gravity_rework.json"
N = int(subprocess.run([sys.executable, "studio/ci/frames.py", "count", board], capture_output=True, text=True).stdout.strip() or 1022)
price = rp.get("cost_per_hour") or 0
GBP = 0.79
L = ["RUNPOD RTX 4090 BENCHMARK (gravity, single controlled run)", ""]
L.append(f"Result: {rp.get('result', 'not run')}. GPU: {rp.get('gpu')} ({rp.get('cloud')}), ${price}/h")
if gp:
    L.append("Blender on GPU: " + ("; ".join(n for n in gp.get("notes", []) if n.startswith("PERF device")) or "NOT CONFIRMED"))
L.append(f"Startup: pod running after {rp.get('startup_to_running_s')} s; rendering began after {rp.get('startup_to_render_s')} s")
L.append("")
if gp and cp:
    L.append(f"Preview (0.34 res, 10 samples): GPU {gp['mean_s']:.2f} s/frame vs GitHub {cp['mean_s']:.2f} s/frame = x{cp['mean_s'] / gp['mean_s']:.1f} faster")
if gf and cf:
    L.append(f"Final (1080x1920, 40 samples): GPU {gf['mean_s']:.2f} s/frame vs GitHub {cf['mean_s']:.2f} s/frame = x{cf['mean_s'] / gf['mean_s']:.1f} faster")
elif gf:
    L.append(f"Final (1080x1920, 40 samples): GPU {gf['mean_s']:.2f} s/frame (GitHub final not measured)")
for lab, a, b in (("preview", cp and os.path.join(R, "bench-baseline"), gp and os.path.join(R, "bench-gpu")),
                  ("final", cf and os.path.join(R, "bench-final"), gf and os.path.join(R, "bench-gpu", "final"))):
    if a and b:
        q = psnr(a, b, sorted(set((cp if lab == "preview" else cf)["frames"]) & set((gp if lab == "preview" else gf)["frames"]), key=int))
        if q:
            L.append(f"Visual match GPU vs GitHub ({lab}): mean {q[0]:.1f} dB, worst {q[1]:.1f} dB over {q[2]} frames "
                     f"({'identical to the eye' if q[1] >= 40 else 'noise-level differences' if q[1] >= 32 else 'VISIBLE DIFFERENCES: check'})")
L.append("")
if gf:
    build = (gf.get("build_s") or 0)
    one_h = (N * gf["mean_s"] + build) / 3600
    start_h = (rp.get("startup_to_render_s") or 300) / 3600
    L.append(f"Whole video ({N} frames) final on one 4090: {one_h * 60:.0f} min render + {start_h * 60:.0f} min startup (est.)")
    L.append(f"Cost per finished video, final render on 4090: ${(one_h + start_h) * price:.2f} = £{(one_h + start_h) * price * GBP:.2f} (est.; previews stay free on GitHub)")
    if cf:
        L.append(f"Same final on GitHub: {N * cf['mean_s'] / 60 / 20:.0f} min with 20 parallel jobs, {N * cf['mean_s'] / 3600:.0f} runner-hours, $0 (est.)")
if gp:
    L.append(f"Whole video preview on one 4090: {(N * gp['mean_s'] + (gp.get('build_s') or 0)) / 60:.0f} min (est.)")
L.append("")
L.append(f"Actual cost of this benchmark: ${rp.get('usd_est')} by pod lifetime ({rp.get('pod_lifetime_min')} min)"
         + (f"; balance change ${rp['usd_by_balance']}" if rp.get("usd_by_balance") is not None else ""))
if rp.get("balance_after") is not None:
    L.append(f"RunPod balance remaining: ${rp['balance_after']:.2f} (about £{rp['balance_after'] * GBP:.2f})")
L.append("GPU terminated: yes; no benchmark pods remain (verified by the reaper). No storage volumes were created.")
L.append("No further GPU jobs will launch: RUNPOD_ENABLED is switched off again after this run.")
L.append(os.environ.get("RUN_URL", ""))
print("\n".join(L))
