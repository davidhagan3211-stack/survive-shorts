#!/bin/bash
# Render one part of a production on a runner, verify its frames, re-render only the missing/corrupt ones.
# studio/ci/render_part.sh SPEC PART PARTS OUTDIR "RENDER ARGS"
# TEST ONLY env: SIM_RETRY=frames dropped after attempt 1 (exercises the in-job retry),
#                SIM_LOST=frames dropped at the end (exercises the verify -> refill jobs)
#   SPEC  = all frames of this render pass ("1-985"); this job renders render_board.py's chunk PART of PARTS
# Writes OUTDIR/_part_<PART>.json (frames, attempts, seconds, missing) for the metrics. Exit 1 if frames still missing.
set -u
SPEC=$1; PART=$2; PARTS=$3; OUT=$4; ARGS=$5; SIM_RETRY=${SIM_RETRY:-}; SIM_LOST=${SIM_LOST:-}
BL=${BLENDER_BIN:-$HOME/blender/blender}
XV="xvfb-run -a -s"; command -v xvfb-run >/dev/null || XV=""   # local smoke tests run without Xvfb
mkdir -p "$OUT"
MINE=$(python3 studio/ci/frames.py part "$SPEC" "$PART" "$PARTS")
if [ -z "$MINE" ]; then echo "part $PART: nothing to render"; echo '{"frames":0}' > "$OUT/_part_$PART.json"; exit 0; fi
T0=$(date +%s)
run() {   # $1 = frame spec, $2 = minutes allowed
  set -o pipefail
  timeout "${2}m" ${XV:+$XV "-screen 0 1920x1080x24 +extension GLX"} "$BL" -b --factory-startup --python-exit-code 1 \
    -P studio/render_board.py -- --frames "$1" --part 0 --parts 1 --out "$OUT" $ARGS 2>&1 \
    | grep -E "FRAME|ALL DONE|Error|Traceback|File \"|line [0-9]|VALIDATION|Killed" | tail -40
  return ${PIPESTATUS[0]}
}
echo "part $PART/$PARTS: frames $MINE"
run "$MINE" 300; RC1=$?
[ "$RC1" = 0 ] || echo "::warning::part $PART attempt 1 exited $RC1"
drop() { for f in $(python3 studio/ci/frames.py expand "$1"); do rm -f "$OUT/$(printf 'f_%04d.png' "$f")"; done; }
if [ -n "$SIM_RETRY" ]; then drop "$SIM_RETRY"; echo "TEST: dropped frames $SIM_RETRY after attempt 1"; fi
MISS=$(python3 studio/ci/frames.py check "$OUT" "$MINE")
ATT=1
if [ -n "$MISS" ]; then
  LEFT=$(( 335 - ($(date +%s) - T0) / 60 ))
  if [ "$LEFT" -gt 10 ]; then
    echo "part $PART: retrying missing/corrupt frames $MISS (${LEFT} min left)"
    for f in $(python3 studio/ci/frames.py expand "$MISS"); do rm -f "$OUT/$(printf 'f_%04d.png' "$f")"; done
    run "$MISS" "$LEFT"; ATT=2
    MISS=$(python3 studio/ci/frames.py check "$OUT" "$MINE")
  fi
fi
if [ -n "$SIM_LOST" ]; then drop "$SIM_LOST"; echo "TEST: lost frames $SIM_LOST after the part finished"
  MISS=$(python3 studio/ci/frames.py check "$OUT" "$MINE"); fi
SECS=$(( $(date +%s) - T0 ))
N=$(python3 studio/ci/frames.py expand "$MINE" | wc -l)
printf '{"part": %s, "frames": %s, "attempts": %s, "seconds": %s, "missing": "%s", "rc_first": %s}\n' \
  "$PART" "$N" "$ATT" "$SECS" "$MISS" "$RC1" > "$OUT/_part_$PART.json"
cat "$OUT/_part_$PART.json"
if [ -n "$MISS" ]; then echo "::error::part $PART still missing frames $MISS after $ATT attempts"; exit 1; fi
exit 0
