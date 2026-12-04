"""Pacing only (narrator lock): lengthen the silence after chosen sentences of a narration take; the voice itself is
untouched (same samples, no processing). Word timings shift to match.

python3 studio/director/pace_voice.py IN_DIR OUT_DIR 7:+0.8 13:+0.9 ...   (sentence index, 0-based: silence added AFTER it,
                                                                          or "b13:+0.9" = before sentence 13)
IN_DIR/OUT_DIR hold vo.mp3 + words.json. Keep both outside git (voice files are never committed).
"""
import json, os, subprocess, sys

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
words = json.load(open(os.path.join(src, "words.json")))
sent = []                                  # (first word index, last word index)
i0 = 0
for i, w in enumerate(words):
    if w["end"]:
        sent.append((i0, i)); i0 = i + 1
cuts = []                                  # (time, seconds of silence)
for a in sys.argv[3:]:
    k, d = a.split(":")
    before = k.startswith("b")
    k = int(k.lstrip("b")) - (1 if before else 0)
    t = (words[sent[k][1]]["e"] + words[sent[k + 1][0]]["s"]) / 2 if k + 1 < len(sent) else words[sent[k][1]]["e"]
    cuts.append((t, float(d)))
cuts.sort()
parts, labels, prev = [], [], 0.0
flt = []
for n, (t, d) in enumerate(cuts):
    flt.append(f"[0:a]atrim={prev}:{t},asetpts=PTS-STARTPTS[s{n}];")
    flt.append(f"aevalsrc=0:d={d}:s=44100:c=mono[z{n}];")
    labels += [f"[s{n}]", f"[z{n}]"]
    prev = t
flt.append(f"[0:a]atrim=start={prev},asetpts=PTS-STARTPTS[s{len(cuts)}];")
labels.append(f"[s{len(cuts)}]")
flt.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1[a]")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(src, "vo.mp3"), "-filter_complex", "".join(flt),
                "-map", "[a]", "-ac", "1", "-ar", "44100", "-b:a", "128k", os.path.join(dst, "vo.mp3")], check=True)
for w in words:
    sh = sum(d for t, d in cuts if t <= w["s"])
    w["s"] = round(w["s"] + sh, 3); w["e"] = round(w["e"] + sh, 3)
json.dump(words, open(os.path.join(dst, "words.json"), "w"), indent=0)
print(f"{len(cuts)} pauses, +{sum(d for _, d in cuts):.2f} s; speech ends at {words[-1]['e']:.2f} s")
