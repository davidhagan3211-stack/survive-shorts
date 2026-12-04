"""Tighten a narration take (reference ref01, 2026-12-04: continuous delivery, no dead air). Every silence in the
audio (silencedetect, -40 dB) longer than MAX is cut down to MAX by removing its middle; the voice itself is untouched (no time-stretch,
no pitch change). Word timings shift to match. Chosen comic pauses can be kept longer.

python3 studio/director/tighten_voice.py IN_DIR OUT_DIR [--max 0.18] [WORD_INDEX:SECS ...]
    WORD_INDEX:SECS  keep the silence AFTER word WORD_INDEX (0-based) at SECS (a deliberate beat before a punchline)
IN_DIR/OUT_DIR hold vo.mp3 + words.json. Keep both outside git (voice files are never committed).
"""
import json, os, subprocess, sys

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
MAX = float(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 0.18
keep = {}
for a in sys.argv[3:]:
    if ":" in a:
        k, v = a.split(":"); keep[int(k)] = float(v)
words = json.load(open(os.path.join(src, "words.json")))
# Silences are measured in the audio (word timings often fold a pause into the word before it).
det = subprocess.run(["ffmpeg", "-v", "info", "-i", os.path.join(src, "vo.mp3"), "-af",
                      f"silencedetect=n=-40dB:d={MAX + 0.02}", "-f", "null", "-"], capture_output=True, text=True).stderr
import re
st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", det)]
en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", det)]
cuts = []                                    # (start, end) of audio to remove
for a, b in zip(st, en):
    if a < 0.05:
        continue                             # leading silence: keep (voice-at offsets assume it)
    mid = (a + b) / 2                        # which word boundary is this pause? the nearest word end before it
    k = max([i for i, w in enumerate(words) if w["e"] <= mid + 0.25] or [0])
    want = keep.get(k, MAX)
    if b - a > want + 0.02:
        cuts.append((round(mid - (b - a - want) / 2, 4), round(mid + (b - a - want) / 2, 4)))
keepseg, prev = [], 0.0
for a, b in cuts:
    keepseg.append((prev, a)); prev = b
keepseg.append((prev, None))
flt = []
for n, (a, b) in enumerate(keepseg):
    tr = f"atrim=start={a}" + (f":end={b}" if b is not None else "")
    fi = ",afade=t=in:d=0.008" if n else ""
    flt.append(f"[0:a]{tr},asetpts=PTS-STARTPTS{fi}[s{n}];")
flt.append("".join(f"[s{n}]" for n in range(len(keepseg))) + f"concat=n={len(keepseg)}:v=0:a=1[o]")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(src, "vo.mp3"), "-filter_complex", "".join(flt),
                "-map", "[o]", "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(dst, "vo.mp3")], check=True)


def shift(t):
    return t - sum(min(b, t) - a for a, b in cuts if a < t)


out = [dict(w, s=round(shift(w["s"]), 3), e=round(shift(w["e"]), 3)) for w in words]
json.dump(out, open(os.path.join(dst, "words.json"), "w"), indent=0)
print(f"tightened: {len(cuts)} pauses cut, {words[-1]['e']:.2f}s -> {out[-1]['e']:.2f}s")
