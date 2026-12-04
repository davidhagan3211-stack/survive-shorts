"""Estimated narration timing (no voice, no credits): narration text -> words.json in the same format as a real take.

python3 studio/director/est_words.py NARRATION.txt OUT_words.json [--sps 4.0] [--start 0.35]

One sentence per line. Pacing for a calm, dry narrator: syllable-weighted word lengths, a breath after commas, a
longer pause after full stops, a held beat after "..." (comic pause). A blank line adds a 0.6 s silent beat.
When the real ElevenLabs take exists, its words.json replaces this file and the spec recompiles unchanged
(beats are timed relative to sentences: "S3+0.4").
"""
import json
import re
import sys


def syllables(w):
    w = w.lower()
    if re.search(r"\d", w):                       # 8:14 -> "eight fourteen"
        return 1 + sum(2 if len(g) > 1 else 1 for g in re.findall(r"\d+", w))
    w = re.sub(r"[^a-z]", "", w)
    if not w:
        return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def main():
    src, out = sys.argv[1], sys.argv[2]
    sps = float(sys.argv[sys.argv.index("--sps") + 1]) if "--sps" in sys.argv else 4.0   # blizzard take measured 4.3
    t = float(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else 0.35
    syl_t = 1.0 / sps                               # seconds per spoken syllable
    words = []
    for line in open(src).read().splitlines():
        line = line.strip()
        if not line:
            t += 0.6
            continue
        toks = line.split()
        for i, tok in enumerate(toks):
            d = syllables(tok) * syl_t
            last = i == len(toks) - 1
            words.append({"w": tok, "s": round(t, 3), "e": round(t + d, 3), "end": last, "comma": tok.endswith(",")})
            t += d
            if tok.endswith("..."):
                t += 0.95
            elif last:
                t += 0.42
            elif tok.endswith(","):
                t += 0.22
            else:
                t += 0.01
    json.dump(words, open(out, "w"), indent=0)
    n_s = sum(w["end"] for w in words)
    print(f"{len(words)} words, {n_s} sentences, speech ends at {words[-1]['e']:.2f} s")


if __name__ == "__main__":
    main()
