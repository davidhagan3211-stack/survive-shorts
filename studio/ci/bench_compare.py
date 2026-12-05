"""Compare render benchmark variants (2026-12-04).
python3 studio/ci/bench_compare.py BOARD OUT.md DIR [DIR ...] [--price VARIANT=USD_PER_HOUR ...] [--parts N] [--startup-min M]
Each DIR holds a bench.json (studio/ci/bench.sh) and its frames. The first DIR is the baseline.
Reports: seconds per frame, speed-up, projected time for the whole video (all its frames, preview and final are
the same frame count), projected cost (variants with a price), and visual consistency against the baseline on the
frames both rendered (mean absolute difference 0-255, PSNR dB, worst frame). Measured numbers only: nothing is guessed.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

args = sys.argv[1:]
board, out = args[0], args[1]
dirs, prices, parts, startup = [], {}, 20, 5.0
i = 2
while i < len(args):
    a = args[i]
    if a == "--price":
        k, v = args[i + 1].split("="); prices[k] = float(v); i += 2
    elif a == "--parts":
        parts = int(args[i + 1]); i += 2
    elif a == "--startup-min":
        startup = float(args[i + 1]); i += 2
    else:
        dirs.append(a); i += 1
N = int(subprocess.run([sys.executable, "studio/ci/frames.py", "count", board], capture_output=True, text=True).stdout.strip())
B = [json.load(open(os.path.join(d, "bench.json"))) | {"dir": d} for d in dirs if os.path.exists(os.path.join(d, "bench.json"))]
if not B:
    sys.exit("no bench.json found")
base = B[0]


def img(d, f):
    p = os.path.join(d, f"f_{int(f):04d}.png")
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) if os.path.exists(p) else None


L = [f"# Render benchmark: {os.path.basename(board)} ({N} frames in the video)", "",
     "| variant | machine | scene build | s/frame | speed-up | whole video, 1 machine | whole video, parallel | cost per video |",
     "|---|---|---|---|---|---|---|---|"]
for b in B:
    sp = base["mean_s"] / b["mean_s"] if b["mean_s"] else 0
    one = N * b["mean_s"] / 60 + (b["build_s"] or 0) / 60
    gpu = b["gpu"] != "none"
    k = 1 if gpu else parts
    par = N * b["mean_s"] / 60 / k + (b["build_s"] or 0) / 60 + (startup if gpu else 2)
    price = prices.get(b["variant"])
    cost = f"${(one + startup) / 60 * price:.2f} (at ${price}/h)" if price else ("free (GitHub, public repo)" if not gpu else "n/a")
    mach = (b["gpu"] if gpu else f"{b['cores']}-core {b['cpu'][:28]}")
    L.append(f"| {b['variant']} | {mach} | {b['build_s'] or 0:.0f} s | {b['mean_s']:.2f} | x{sp:.2f} | {one:.0f} min | "
             f"{par:.0f} min ({k} {'pod' if gpu else 'jobs'}) | {cost} |")
L += ["", "Paired speed (same machine, same frames, production settings vs variant): the reliable speed-up figure", "",
      "| variant | machine | frames | production s/frame | variant s/frame | paired speed-up |", "|---|---|---|---|---|---|"]
for b in B[1:]:
    rp = os.path.join(b["dir"], "ref", "bench.json")
    if not os.path.exists(rp):
        continue
    ref = json.load(open(rp))
    common = sorted(set(ref["frames"]) & set(b["frames"]), key=int)
    if common:
        r_ = sum(ref["frames"][f] for f in common) / len(common); v_ = sum(b["frames"][f] for f in common) / len(common)
        L.append(f"| {b['variant']} | {ref['cpu'][:30]} | {len(common)} | {r_:.2f} | {v_:.2f} | x{r_ / v_:.2f} |")
L += ["", "Visual consistency against the baseline (same frames):", "",
      "| variant | frames compared | mean abs diff (0-255) | PSNR | worst frame |", "|---|---|---|---|---|"]
for b in B[1:]:
    common = sorted(set(b["frames"]) & set(base["frames"]), key=int)
    diffs = []
    for f in common:
        x, y = img(base["dir"], f), img(b["dir"], f)
        if x is None or y is None or x.shape != y.shape:
            continue
        d = np.abs(x - y)
        mse = float((d ** 2).mean())
        diffs.append((float(d.mean()), 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse), f))
    if diffs:
        worst = max(diffs)
        L.append(f"| {b['variant']} | {len(diffs)} | {np.mean([d[0] for d in diffs]):.2f} | "
                 f"{np.mean([d[1] for d in diffs]):.1f} dB | f{worst[2]} ({worst[0]:.2f}, {worst[1]:.1f} dB) |")
    else:
        L.append(f"| {b['variant']} | 0 | - | - | - |")
L += ["", "Guide: identical renders give 0 / 99 dB. Re-rendering the same frame on CPU with a different noise pattern gives",
      "about 1-2 / 35-40 dB; above ~45 dB is visually identical, below ~30 dB something looks different (check the frames).",
      "", "Notes from the renders: " + "; ".join(sorted({n for b in B for n in b.get("notes", [])})[:8])]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
