"""Time a narrator take for the history engine: Joey should land at 135-150 wpm. A slow take (< 133 wpm) is sped up,
a fast one (> 152 wpm) slowed, with ffmpeg atempo (0.90-1.12), and every word time is divided by the same factor
(as the Pig War demo did, 1.10). In place: VOICE_DIR/vo.mp3 + words.json (the originals kept as *_raw).
    python3 channel2/history/voice_prep.py VOICE_DIR      -> prints the wpm before/after and the factor
"""
import json, subprocess, sys
from pathlib import Path

d = Path(sys.argv[1]); vo, wj = d / "vo.mp3", d / "words.json"
data = json.loads(wj.read_text()); words = data.get("words", data) if isinstance(data, dict) else data
wpm = len(words) / max(1e-6, words[-1]["e"] - words[0]["s"]) * 60
f = 1.0
if wpm < 133: f = min(1.12, 140 / wpm)
elif wpm > 152: f = max(0.90, 145 / wpm)
if (d / "vo_raw.mp3").exists():
    f = 1.0                                               # already timed (a resumed run): never twice
elif abs(f - 1) > 1e-3:
    vo.rename(d / "vo_raw.mp3"); wj.rename(d / "words_raw.json")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / "vo_raw.mp3"), "-filter:a", f"atempo={f:.4f}",
                    "-b:a", "192k", str(vo)], check=True)
    for w in words:
        for k in ("s", "e"):
            w[k] = round(w[k] / f, 3)
    wj.write_text(json.dumps(data if isinstance(data, dict) else words))
print(json.dumps({"wpm_before": round(wpm, 1), "factor": round(f, 4), "wpm_after": round(wpm * f, 1)}))
