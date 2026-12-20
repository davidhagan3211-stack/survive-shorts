"""Breathing room for a narrator take, without touching the voice (no speed or pitch change): silence is added at
sentence ends, cut at the quietest 10 ms in the real audio near ElevenLabs' boundary (no clipped word tails).
    python3 pace.py vo.mp3 words.json OUT_DIR       -> OUT_DIR/vo_paced.wav + OUT_DIR/words_paced.json
Gap rule: every sentence end gets at least BASE s of pause; sentence ends before a story beat get BEAT s.
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

BASE, BEAT, SR = 0.27, 0.5, 44100
BEATS = {"your door", "go red", "someone crying", "for backup", "the ship", "rescue boat", "that kid",   # v1 take
         "you wait", "it shut", "swings open", "hold on", "the rain", "the map", "every door"}           # v2 take   # sentence ends before a beat change
mp3, wj, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
a = np.frombuffer(pcm, np.int16).astype(np.float32)
words = json.loads(wj.read_text())


def quietest(t0, t1):
    """time of the quietest 10 ms window between t0 and t1"""
    i0, i1, w = int(t0 * SR), int(t1 * SR), int(0.01 * SR)
    if i1 - i0 <= w:
        return (t0 + t1) / 2
    seg = a[i0:i1] ** 2
    e = np.convolve(seg, np.ones(w), "valid")
    return (i0 + int(np.argmin(e)) + w // 2) / SR


cuts = []                                   # (time in the take, silence to add)
for i, x in enumerate(words[:-1]):
    if not x.get("end"):
        continue
    nxt = words[i + 1]["s"]
    have = nxt - x["e"]
    two = " ".join(w["w"].strip(".,!?").lower() for w in words[max(0, i - 1):i + 1])
    want = BEAT if two in BEATS else BASE
    if have < want:
        cuts.append((min(quietest(x["e"] - 0.06, nxt), nxt - 0.005), want - have))
parts, last, shift, new_words, k = [], 0, 0.0, [], 0
for t, add in cuts:
    i = int(t * SR)
    parts += [a[last:i], np.zeros(int(add * SR), np.float32)]; last = i
parts.append(a[last:])
y = np.concatenate(parts)
for x in words:
    while k < len(cuts) and cuts[k][0] <= x["s"]:
        shift += cuts[k][1]; k += 1
    new_words.append({**x, "s": round(x["s"] + shift, 3), "e": round(x["e"] + shift, 3)})
with wave.open(str(out / "vo_paced.wav"), "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
(out / "words_paced.json").write_text(json.dumps(new_words, indent=0))
dur = len(y) / SR
print(f"{len(cuts)} pauses added, {len(a) / SR:.1f} s -> {dur:.1f} s, "
      f"{len(words) / (new_words[-1]['e'] - new_words[0]['s']) * 60:.0f} wpm")
