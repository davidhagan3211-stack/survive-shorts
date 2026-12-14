#!/usr/bin/env bash
# One finished Minute Mayhem STICKMAN video from a STICKSCRIPT story (no Claude, no ElevenLabs, $0):
#   bash channel2/stickman/make_stick.sh STORY.json OUT_DIR
# check.mjs (must be ok) -> events (auto-director sfx + music) -> audio.py mix, wordless (-14 LUFS) -> full render ->
# mux -> H.264 under 48 MB -> OUT/video.mp4, OUT/sheet.png (one frame per 0.5 s), OUT/check.json, OUT/audit.json,
# OUT/build.json. NO like + subscribe overlay, ever (owner 2026-12-14): channel2/overlay/subscribe.py is never called.
set -euo pipefail
STORY=$(realpath "$1"); OUT=$(realpath -m "$2")
S=$(cd "$(dirname "$0")" && pwd); H="$S/../history"; W=$(mktemp -d)
mkdir -p "$OUT"
node "$S/check.mjs" "$STORY" > "$OUT/check.json" || { cat "$OUT/check.json"; echo "the story does not pass check.mjs"; exit 1; }
REL=stickstories/_render_$$.json; cp "$STORY" "$H/$REL"; trap 'rm -f "$H/$REL"; rm -rf "$W"' EXIT
cd "$H"; echo '[]' > "$W/w.json"
node render_video.mjs stickscript "$W/w.json" x --story "$REL" --events "$W/events.json"
DUR=$(python3 -c "import json,sys;print(round(json.load(open(sys.argv[1]))['duration'],3))" "$W/events.json")
ffmpeg -y -loglevel error -f lavfi -i anullsrc=r=48000:cl=mono -t "$DUR" -c:a libmp3lame "$W/silence.mp3"
BED_GAIN=0.42 FX_GAIN=0.5 python3 audio.py "$W/events.json" "$W/silence.mp3" "$DUR" "$W/mix.wav"
node render_video.mjs stickscript "$W/w.json" "$W/silent.mp4" --story "$REL" --workers "${WORKERS:-3}"
for CRF in 20 23 26; do
  ffmpeg -y -loglevel error -i "$W/silent.mp4" -i "$W/mix.wav" -c:v libx264 -crf $CRF -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -af apad -t "$DUR" -movflags +faststart "$OUT/video.mp4"
  [ "$(stat -c %s "$OUT/video.mp4")" -lt $((47 * 1024 * 1024)) ] && break
done
node render_video.mjs stickscript "$W/w.json" x --story "$REL" --audit "$OUT/audit.json" || echo "composition audit failed (not blocking)"
ffmpeg -y -loglevel error -i "$OUT/video.mp4" -vf "fps=2,scale=180:-1,tile=10x8:padding=2" -frames:v 1 "$OUT/sheet.png"
ffmpeg -y -loglevel error -ss 0 -i "$OUT/video.mp4" -frames:v 1 -q:v 3 "$OUT/cover.jpg"
LUFS=$(ffmpeg -hide_banner -i "$OUT/video.mp4" -af ebur128 -f null - 2>&1 | grep -A1 Integrated | tail -1 | grep -oE -- '-?[0-9.]+' | head -1)
python3 -c "import json,sys;json.dump({'story':sys.argv[1],'duration':float(sys.argv[2]),'overlay_at':None,'crf':int(sys.argv[3]),'lufs':float(sys.argv[4] or 0),'engine':'stickman'},open(sys.argv[5],'w'))" "$STORY" "$DUR" "$CRF" "$LUFS" "$OUT/build.json"
echo "built $OUT/video.mp4 ($(du -h "$OUT/video.mp4" | cut -f1), $DUR s, $LUFS LUFS, no overlay)"
