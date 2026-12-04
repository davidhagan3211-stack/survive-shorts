#!/bin/bash
# Render benchmark (2026-12-04): render FRAMES of BOARD with ARGS and record every frame's time.
# studio/ci/bench.sh BOARD FRAMES OUTDIR VARIANT "RENDER ARGS"
# Same script on a GitHub runner (CPU) and on a RunPod GPU pod, so both are measured identically.
# Writes OUTDIR/bench.json: variant, machine, scene build seconds, per-frame seconds, wall seconds.
set -u
BOARD=$1; FRAMES=$2; OUT=$3; VARIANT=$4; ARGS=$5
BL=${BLENDER_BIN:-$HOME/blender/blender}
XV="xvfb-run -a -s"; command -v xvfb-run >/dev/null || XV=""
mkdir -p "$OUT"
LOG="$OUT/render.log"
T0=$(date +%s.%N)
${XV:+$XV "-screen 0 1920x1080x24 +extension GLX"} "$BL" -b --factory-startup --python-exit-code 1 \
  -P studio/render_board.py -- --board "$BOARD" --frames "$FRAMES" --part 0 --parts 1 --out "$OUT" $ARGS > "$LOG" 2>&1
RC=$?
T1=$(date +%s.%N)
CPU=$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')
GPU=$(command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name --format=csv,noheader | head -1 || echo none)
python3 - "$OUT" "$VARIANT" "$RC" "$T0" "$T1" "$CPU" "$GPU" "$(nproc)" "$ARGS" <<'EOF'
import json, re, sys
out, variant, rc, t0, t1, cpu, gpu, ncpu, args = sys.argv[1:]
log = open(f"{out}/render.log", errors="replace").read()
frames = {int(m.group(1)): float(m.group(2)) for m in re.finditer(r"^FRAME (\d+) ([\d.]+)s", log, re.M)}
build = re.search(r"SCENE BUILT in ([\d.]+)s", log)
perf = re.findall(r"^(PERF .*|WARN .*)$", log, re.M)
j = {"variant": variant, "rc": int(rc), "args": args, "cpu": cpu, "cores": int(ncpu), "gpu": gpu,
     "build_s": float(build.group(1)) if build else None, "wall_s": round(float(t1) - float(t0), 1),
     "frames": frames, "n": len(frames), "mean_s": round(sum(frames.values()) / max(1, len(frames)), 2), "notes": perf[:10]}
json.dump(j, open(f"{out}/bench.json", "w"), indent=1)
print(json.dumps({k: v for k, v in j.items() if k != "frames"}, indent=1))
EOF
grep -E "Error|Traceback" "$LOG" | head -5
exit $RC
