"""Story spec + narration word timings -> storyboard (board JSON). Reusable for every narrated story.

python3 studio/director/compose.py SPEC.json WORDS.json OUT_BOARD.json [--rename Nina=Max,Her=His,She=He,her=his]

In the spec any time may be written relative to a narration sentence: "S3" = when sentence 3 (0-based) starts to
be spoken, "S3+0.4" / "S3-0.2" offsets, "S3e" = when it ends. So a new voice take (different pacing) only needs a
recompile, never a re-board. Beats without "t" span from their sentence's start to the next beat. The board gets
the words (captions) and "duration" = last word end + spec "tail" (default 1.6 s).
--rename fixes caption text when a placeholder take with another name is used for timing (text only).
"""
import json, re, sys

spec = json.load(open(sys.argv[1]))
words = json.load(open(sys.argv[2]))
out = sys.argv[3]
ren = {}
if "--rename" in sys.argv:
    for kv in sys.argv[sys.argv.index("--rename") + 1].split(","):
        a, b = kv.split("=")
        ren[a] = b

# sentences: split after words flagged "end"
sent, cur = [], []
for w in words:
    cur.append(w)
    if w.get("end"):
        sent.append(cur)
        cur = []
if cur:
    sent.append(cur)
S0 = [s[0]["s"] for s in sent]
S1 = [s[-1]["e"] for s in sent]
LEAD = spec.get("lead", 0.12)          # actions may start a hair before the word lands
pat = re.compile(r"^S(\d+)(e?)([+-]\d*\.?\d+)?$")


def T(v):
    if isinstance(v, str):
        m = pat.match(v)
        if m:
            i, e, off = int(m.group(1)), m.group(2), float(m.group(3) or 0)
            base = S1[i] if e else max(0.0, S0[i] - LEAD)
            return round(base + off, 3)
    return v


def walk(x, key=None):
    if isinstance(x, dict):
        return {k: walk(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [walk(v) for v in x]
    return T(x)


board = {k: walk(v) for k, v in spec.items() if k not in ("beats", "tail", "lead", "sentences_check")}
board["duration"] = round(S1[-1] + spec.get("tail", 1.6), 2)
beats = [walk(b) for b in spec["beats"]]
for i, b in enumerate(beats):
    if "t" not in b:
        nxt = beats[i + 1]["t"][0] if i + 1 < len(beats) and "t" in beats[i + 1] else None
        b["t"] = [b["t0"], None]
    b.pop("t0", None)
for i, b in enumerate(beats):          # close the open ends: each beat runs to the next one
    if b["t"][1] is None:
        b["t"][1] = beats[i + 1]["t"][0] if i + 1 < len(beats) else board["duration"]
    if "shot" in b and "t" not in b["shot"]:
        b["shot"]["t"] = list(b["t"])
board["beats"] = beats
board["words"] = [dict(w, w=ren.get(w["w"], w["w"])) for w in words]
if "sentences_check" in spec:          # guard: the take must have the sentences the spec was written for
    assert len(sent) == spec["sentences_check"], f"take has {len(sent)} sentences, spec expects {spec['sentences_check']}"
json.dump(board, open(out, "w"), indent=1)
print(f"board {out}: {board['duration']} s, {len(beats)} beats, {len(sent)} sentences")
