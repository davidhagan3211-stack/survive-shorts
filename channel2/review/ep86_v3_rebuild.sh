#!/usr/bin/env bash
# Rebuild the PRIVATE ep86 v3 review video exactly (owner review 2026-12-13; not published). Free: no Claude, no
# ElevenLabs. Voice = the v2 take (Actions artifact 16687322717 "studio-voice", run 49140651063, kept until
# 2027-03-13) with the unsupported sentence "So the captain talked." (35.35-37.55 s) cut out; picture = commit 0528212.
# Usage: bash channel2/review/ep86_v3_rebuild.sh VOICE_V2_DIR OUT_DIR   (VOICE_V2_DIR holds the artifact's vo.mp3 + words.json)
set -euo pipefail
V2=$1; OUT=$2; V3=$(mktemp -d)
ffmpeg -y -loglevel error -i "$V2/vo.mp3" -filter_complex "[0:a]atrim=0:35.35,asetpts=PTS-STARTPTS[a];[0:a]atrim=start=37.55,asetpts=PTS-STARTPTS[b];[a][b]acrossfade=d=0.03[o]" -map "[o]" -c:a libmp3lame -q:a 2 "$V3/vo.mp3"
python3 - "$V2/words.json" "$V3/words.json" <<'PY'
import json, sys
W = json.load(open(sys.argv[1])); D = 37.55 - 35.35 - 0.03
out = [x for x in W if x['s'] < 35.35] + [{**x, 's': round(x['s'] - D, 3), 'e': round(x['e'] - D, 3)} for x in W if x['s'] > 37.55]
json.dump(out, open(sys.argv[2], 'w'))
PY
bash "$(dirname "$0")/../history/make_video.sh" fleet_captured_by_ep86 "$V3" "$OUT"
