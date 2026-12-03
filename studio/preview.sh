#!/bin/bash
# Local animatic of a board (cheap: no render). ./studio/preview.sh studio/boards/x.json OUTDIR
set -e
B=$1; O=${2:-/tmp/animatic}; mkdir -p "$O"
cd "$(dirname "$0")/.."
nice ~/.cache/blender/blender-4.5.17-linux-x64/blender -b --factory-startup -P studio/render_board.py -- --board "$B" --out "$O" --animatic 2>&1 | grep -E "Error|Trace|line [0-9]|BAKED|ANIMATIC|VALIDATION|  (FAIL|WARN)" || true
~/town-shorts/.venv/bin/python studio/director/animatic.py "$O/animatic.json" "$O/animatic.mp4" --sheet "$O/sheet.png"
