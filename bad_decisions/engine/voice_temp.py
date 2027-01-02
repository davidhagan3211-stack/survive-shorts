"""TEMPORARY voices, free and local (Kokoro, Apache 2.0): python voice_temp.py MODEL_DIR OUTDIR. Writes one wav per line + exact phoneme
times. Needs kokoro-onnx, and a model that reports durations (see voice_patch.py). Any later voice only has to deliver the same json."""
import json, sys, os
import soundfile as sf
from kokoro_onnx import Kokoro
from script_demo1 import LINES
d, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); k = Kokoro(d + "/timed.onnx", d + "/voices.bin"); assert k.has_timings; J = {}
for key, (who, text, voice, speed, at) in LINES.items():
    a, sr, tm = k.create_timed(text, voice, speed=speed, lang="en-gb"); sf.write(f"{out}/{key}.wav", a, sr); J[key] = dict(who=who, at=at, dur=len(a) / sr, text=text, ph=[(t.phoneme, round(t.start, 3), round(t.end, 3)) for t in tm]); print(key, at, round(len(a) / sr, 2))
json.dump(J, open(out + "/lines.json", "w"), ensure_ascii=False)
