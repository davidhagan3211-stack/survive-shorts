#!/usr/bin/env bash
# One finished Minute Mayhem history video from an episode file and a timed voice take (no Claude, no spending):
#   bash channel2/history/make_video.sh SLUG VOICE_DIR OUT_DIR
# events -> audio.py mix (-14 LUFS) -> full render (3 workers) -> mux -> like + subscribe overlay at the episode's
# overlayAt() -> H.264 under 48 MB -> OUT/video.mp4, OUT/sheet.png (one frame per 0.5 s), OUT/build.json,
# OUT/audit.json (composition audit: text clipping/overlap, darkness, empty frames; read by gate.py).
set -euo pipefail
SLUG=$1; VOICE=$(realpath "$2"); OUT=$(realpath -m "$3")
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../.." && pwd); W=$(mktemp -d)
mkdir -p "$OUT"; cd "$H"
node render_video.mjs "$SLUG" "$VOICE/words.json" x --events "$W/events.json"
read -r DUR OV < <(python3 -c "import json,sys;e=json.load(open(sys.argv[1]));print(round(e['duration'],3),e.get('overlay_at') or '')" "$W/events.json")
[ -n "$OV" ] || { echo "the episode has no overlayAt()"; exit 1; }
python3 audio.py "$W/events.json" "$VOICE/vo.mp3" "$DUR" "$W/mix.wav"
node render_video.mjs "$SLUG" "$VOICE/words.json" "$W/silent.mp4"
ffmpeg -y -loglevel error -i "$W/silent.mp4" -i "$W/mix.wav" -c:v copy -af apad -c:a aac -b:a 192k -t "$DUR" "$W/muxed.mp4"
if [ "${OVERLAY:-1}" = 0 ]; then cp "$W/muxed.mp4" "$W/ov.mp4"; else python3 "$ROOT/channel2/overlay/subscribe.py" "$W/muxed.mp4" "$W/ov.mp4" --start "$OV"; fi   # OVERLAY=0: no subscribe overlay (private demos)
for CRF in 22 25 28; do
  ffmpeg -y -loglevel error -i "$W/ov.mp4" -c:v libx264 -crf $CRF -preset medium -pix_fmt yuv420p -c:a copy -movflags +faststart "$OUT/video.mp4"
  [ "$(stat -c %s "$OUT/video.mp4")" -lt $((47 * 1024 * 1024)) ] && break
done
node render_video.mjs "$SLUG" "$VOICE/words.json" x --audit "$OUT/audit.json" || echo "composition audit failed (not blocking)"
ffmpeg -y -loglevel error -i "$OUT/video.mp4" -vf "fps=2,scale=180:-1,tile=12x11:padding=2" -frames:v 1 "$OUT/sheet.png"
LUFS=$(ffmpeg -hide_banner -i "$OUT/video.mp4" -af ebur128 -f null - 2>&1 | grep -A1 Integrated | tail -1 | grep -oE -- '-?[0-9.]+' | head -1)
python3 -c "import json,sys;json.dump({'slug':sys.argv[1],'duration':float(sys.argv[2]),'overlay_at':float(sys.argv[3]),'crf':int(sys.argv[4]),'lufs':float(sys.argv[5] or 0),'engine':'history'},open(sys.argv[6],'w'))" "$SLUG" "$DUR" "$OV" "$CRF" "$LUFS" "$OUT/build.json"
rm -rf "$W"; echo "built $OUT/video.mp4 ($(du -h "$OUT/video.mp4" | cut -f1), overlay at $OV s, $LUFS LUFS)"
