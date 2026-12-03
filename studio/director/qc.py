"""Quality control on RENDERED frames (after the numeric validator, before anything is sent to the user).

python studio/director/qc.py FRAMES_DIR BOARD.json OUT_DIR [--every 5]     (Pillow + numpy, low memory)

Writes to OUT_DIR:
  scene_XX.png   every scene densely sampled (a frame every --every frames, at least 8 per scene), labelled with
                 frame / time / role / what the beat should show: look at ALL of them, not one frame per scene
  graph.png      per-frame image motion + brightness, cuts marked: pops, static stretches and light jumps visible
  report.txt/.json  automatic flags:
    POP          a big whole-image jump inside a shot (not a cut): snapping limb, camera jerk, object teleport
    STATIC       >= 1.2 s inside a shot with almost no image change (nothing moving)
    LIGHT        brightness jumps inside a shot (flicker, light popping on/off unintentionally)
    SAME_COMP    two consecutive shots open on nearly the same composition (a cut that adds nothing)
    BLACK        >= 2 frames (almost) black (failed render, light off by mistake, camera inside an object)
    WASHED       >= 6 frames bright and flat (glare or fog white-out hides the subject)
    OPENING      the first 3 s are low on motion (weak hook)
The flags point the eyes; the scene sheets + playback of the assembled video are the actual review.
"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, board_p, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
EVERY = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 5
out.mkdir(parents=True, exist_ok=True)
board = json.load(open(board_p))
FPS = 30
files = sorted(src.glob("f_*.png"))
fr = {int(p.stem[2:]): p for p in files}
N = max(fr)
FONT = Path(__file__).resolve().parents[2] / "assets/fonts/Montserrat-900.ttf"


def font(sz):
    try:
        return ImageFont.truetype(str(FONT), sz)
    except Exception:
        return ImageFont.load_default()


beats = board["beats"]
starts = [round(b["t"][0] * FPS) + 1 for b in beats]
cuts = set()
for b in beats:                         # a cut = where a beat's shot starts (± 1 frame tolerance)
    t0 = b.get("shot", {}).get("t", b["t"])[0]
    f0 = round(t0 * FPS) + 1
    cuts.update({f0 - 1, f0, f0 + 1})


def beat_of(f):
    i = 0
    for k, s in enumerate(starts):
        if f >= s:
            i = k
    return i


# ---- per-frame signals on small greyscale thumbnails (one frame in memory at a time)
SM = (72, 128)
lum, diff, thumbs, con = {}, {}, {}, {}
prev = None
for f in range(1, N + 1):
    if f not in fr:
        continue
    g = np.asarray(Image.open(fr[f]).convert("L").resize(SM), dtype=np.float32) / 255
    lum[f] = float(g.mean())
    con[f] = float(g.std())
    if prev is not None:
        diff[f] = float(np.abs(g - prev).mean())
    prev = g
    if f in starts or f - 1 in starts:
        thumbs[f] = g
missing = [f for f in range(1, N + 1) if f not in fr]

flags = []
fs = sorted(diff)
d = np.array([diff[f] for f in fs])
med = float(np.median(d)) if len(d) else 0.0
for i, f in enumerate(fs):
    if f in cuts:
        continue
    lo, hi = max(0, i - 8), min(len(d), i + 9)
    local = float(np.median(np.r_[d[lo:i], d[i + 1:hi]])) if hi - lo > 1 else med
    if d[i] > max(0.035, 4.5 * local):
        flags.append(dict(kind="POP", f=f, msg=f"image jumps {d[i]:.3f} (local {local:.3f}) inside a shot"))
    if f - 1 in lum and abs(lum[f] - lum[f - 1]) > 0.06:
        flags.append(dict(kind="LIGHT", f=f, msg=f"brightness {lum[f - 1]:.2f} -> {lum[f]:.2f} inside a shot"))
run = []
for f in fs + [10 ** 9]:
    quiet = f in diff and diff[f] < 0.0025 and f not in cuts
    if quiet and (not run or f == run[-1] + 1) and beat_of(f) == beat_of(run[0] if run else f):
        run.append(f)
        continue
    if len(run) >= int(1.2 * FPS):
        flags.append(dict(kind="STATIC", f=run[0], f1=run[-1], msg=f"{len(run) / FPS:.1f} s with almost no movement"))
    run = [f] if quiet else []
for i in range(1, len(starts)):
    a, b = thumbs.get(starts[i - 1] + 1), thumbs.get(starts[i] + 1)
    if a is not None and b is not None:
        c = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
        if c > 0.93:
            flags.append(dict(kind="SAME_COMP", f=starts[i], msg=f"shot {i + 1} opens like shot {i} (corr {c:.2f})"))
run = []                                 # washed out: bright and flat (glare / fog white-out hides the subject)
for f in sorted(lum) + [10 ** 9]:
    if f in lum and (lum[f] > 0.78 or (lum[f] > 0.66 and con[f] < 0.09)):
        run.append(f)
        continue
    if len(run) >= 6:
        flags.append(dict(kind="WASHED", f=run[0], f1=run[-1], msg=f"{len(run)} frames washed out (bright, low contrast)"))
    run = []
run = []
for f in sorted(lum) + [10 ** 9]:
    if f in lum and lum[f] < 0.035:
        run.append(f)
        continue
    if len(run) >= 2:
        flags.append(dict(kind="BLACK", f=run[0], f1=run[-1], msg=f"{len(run)} frames black"))
    run = []
op = [diff[f] for f in range(2, min(N, 3 * FPS) + 1) if f in diff]
if op and float(np.mean(op)) < max(0.004, med * 0.8):
    flags.append(dict(kind="OPENING", f=1, msg=f"first 3 s motion {np.mean(op):.4f} vs median {med:.4f}: weak hook"))
if missing:
    flags.append(dict(kind="MISSING", f=missing[0], msg=f"{len(missing)} frames missing"))
flags.sort(key=lambda x: x["f"])

# ---- scene sheets
W = 200
for i, b in enumerate(beats):
    f0 = starts[i]
    f1 = (starts[i + 1] - 1) if i + 1 < len(starts) else N
    step = max(1, min(EVERY, (f1 - f0) // 8))
    picks = [f for f in range(f0, f1 + 1, step) if f in fr]
    if not picks:
        continue
    if f1 in fr and picks[-1] != f1:
        picks.append(f1)
    w0, h0 = Image.open(fr[picks[0]]).size
    h = int(h0 * W / w0)
    cols = min(8, len(picks))
    rows = (len(picks) + cols - 1) // cols
    S = Image.new("RGB", (cols * (W + 6) + 6, 96 + rows * (h + 26)), (16, 20, 32))
    dr = ImageDraw.Draw(S)
    dr.text((8, 6), f"SCENE {i + 1}/{len(beats)}  [{b.get('role', '')}]  {b['t'][0]:.2f}-{b['t'][1]:.2f}s  shot: "
                    f"{b.get('shot', {}).get('type', '')}", fill=(255, 214, 60), font=font(20))
    dr.text((8, 36), (b.get("shows", "") or "")[:150], fill=(230, 230, 235), font=font(15))
    fl = [x for x in flags if f0 <= x["f"] <= f1]
    dr.text((8, 62), ("FLAGS: " + "; ".join(f"{x['kind']}@{x['f']}" for x in fl))[:160] if fl else "flags: none",
            fill=(255, 110, 90) if fl else (120, 220, 140), font=font(15))
    for k, f in enumerate(picks):
        x, y = 6 + (k % cols) * (W + 6), 96 + (k // cols) * (h + 26)
        S.paste(Image.open(fr[f]).convert("RGB").resize((W, h)), (x, y))
        dr.text((x + 2, y + h + 3), f"f{f}  {(f - 1) / FPS:.2f}s", fill=(200, 200, 210), font=font(14))
    S.save(out / f"scene_{i + 1:02d}.png")

# ---- graph
GW, GH = 1400, 360
G = Image.new("RGB", (GW, GH), (16, 20, 32))
dr = ImageDraw.Draw(G)
X = lambda f: int((f - 1) / max(1, N - 1) * (GW - 20)) + 10
for s in starts:
    dr.line([(X(s), 0), (X(s), GH)], fill=(70, 70, 90))
dmax = max(0.05, float(d.max()) if len(d) else 0.05)
for f in fs[1:]:
    dr.line([(X(f - 1), GH - 20 - int(diff.get(f - 1, 0) / dmax * 150)), (X(f), GH - 20 - int(diff[f] / dmax * 150))], fill=(110, 200, 255))
lf = sorted(lum)
for a_, b_ in zip(lf, lf[1:]):
    dr.line([(X(a_), 180 - int(lum[a_] * 160)), (X(b_), 180 - int(lum[b_] * 160))], fill=(255, 214, 60))
for x in flags:
    dr.ellipse([X(x["f"]) - 4, 4, X(x["f"]) + 4, 12], fill=(255, 90, 80))
dr.text((10, GH - 18), "blue = image motion   yellow = brightness   grey = cuts   red = flags", fill=(200, 200, 210), font=font(13))
G.save(out / "graph.png")

json.dump({"frames": N, "missing": len(missing), "median_motion": med, "flags": flags}, open(out / "report.json", "w"), indent=1)
with open(out / "report.txt", "w") as fh:
    fh.write(f"{N} frames, {len(missing)} missing, median motion {med:.4f}\n")
    for x in flags:
        fh.write(f"{x['kind']:9s} f{x['f']:4d} ({(x['f'] - 1) / FPS:5.2f}s) scene {beat_of(x['f']) + 1}: {x['msg']}\n")
print(open(out / "report.txt").read())
