"""Fit a new narration take onto an existing board's sentence timing (2026-12-04), so a re-voiced story reuses its
rendered footage: each sentence of the new take starts exactly where the board's sentence starts (where the
animation acts it out). Inside a sentence the delivery is untouched apart from a gentle tempo change (at most
MAX_STRETCH, default 8 %, pitch kept) when the new sentence is longer or shorter than the board's slot.

python3 studio/director/fit_voice.py IN_DIR BOARD.json OUT_DIR [--max-stretch 0.08] [--max-late 0.15] [--min-tempo 0.97] [--write-board]
    --max-late: when a line runs long, the next one may start this much later than the board (default 0.15 s).
    IN_DIR holds vo.mp3 + words.json (a take, usually after tighten_voice.py); OUT_DIR gets the fitted pair.
    --write-board puts the fitted word timings into BOARD's "words" (captions); beats and animation are unchanged.
Voice files stay outside git. Exit 1 if the texts differ or a sentence would run into the next one.
"""
import json, os, subprocess, sys

src, board_p, dst = sys.argv[1], sys.argv[2], sys.argv[3]
MAXS = float(sys.argv[sys.argv.index("--max-stretch") + 1]) if "--max-stretch" in sys.argv else 0.08
os.makedirs(dst, exist_ok=True)
new = json.load(open(os.path.join(src, "words.json")))
board = json.load(open(board_p))
old = board["words"]
norm = lambda w: "".join(c for c in w.lower() if c.isalnum())
if [norm(w["w"]) for w in new] != [norm(w["w"]) for w in old]:
    sys.exit("fit_voice: the take's words differ from the board's (different script?)")


def sentences(ws):
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(i)
        if w.get("end") or i == len(ws) - 1:
            out.append(cur); cur = []
    return out


S_old, S_new = sentences(old), sentences(new)
if [len(s) for s in S_old] != [len(s) for s in S_new]:
    sys.exit("fit_voice: sentence split differs from the board's")
PRE, POST = 0.04, 0.12                      # keep the breath before and the decay after each sentence
MINT = float(sys.argv[sys.argv.index("--min-tempo") + 1]) if "--min-tempo" in sys.argv else 0.97
LATE = float(sys.argv[sys.argv.index("--max-late") + 1]) if "--max-late" in sys.argv else 0.15
parts, fitted, report, ok = [], [dict(w) for w in new], [], True
prev_end = -1.0
for k, (so, sn) in enumerate(zip(S_old, S_new)):
    o0, o1 = old[so[0]]["s"], old[so[-1]]["e"]
    late = min(LATE, max(0.0, prev_end + 0.06 - o0))  # the previous line ran long: start up to LATE s later
    o0 += late
    n0, n1 = new[sn[0]]["s"], new[sn[-1]]["e"]
    want = (n1 - n0) / max(0.05, o1 - o0)              # >1: the new sentence is longer -> speed up
    tempo = min(1 + MAXS, max(MINT, want))             # never drag a short line out much: keep its energy
    a0 = max(0.0, n0 - PRE)
    a1 = n1 + POST
    start = o0 - (n0 - a0) / tempo
    for i in sn:
        for key in ("s", "e"):
            fitted[i][key] = round(o0 + (new[i][key] - n0) / tempo, 3)
    end = prev_end = fitted[sn[-1]]["e"]
    nxt = old[S_old[k + 1][0]]["s"] if k + 1 < len(S_old) else board.get("duration", 1e9)
    over = end + 0.06 - (nxt + LATE)                    # beyond what the next line's allowed late start absorbs
    flag = ""
    if over > 0:
        flag = f"  RUNS {over:.2f}s INTO THE NEXT SENTENCE"; ok = False
    report.append(f"{k:2d} slot {o1 - o0:5.2f}s take {n1 - n0:5.2f}s tempo x{tempo:.3f}"
                  + (f" starts {late:.2f}s late" if late > 0 else "") + flag)
    parts.append((a0, a1, max(0.0, start), tempo))
print("\n".join(report))
# one ffmpeg graph: cut each sentence, adjust tempo, place it, mix
inp = os.path.join(src, "vo.mp3")
fl, labels = [], []
for j, (a0, a1, st, tp) in enumerate(parts):
    fl.append(f"[0:a]atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,atempo={tp:.4f},"
              f"aresample=44100,adelay={int(round(st * 1000))}:all=1,asetpts=N/SR/TB[s{j}]")
    labels.append(f"[s{j}]")
fl.append("".join(labels) + f"amix=inputs={len(parts)}:normalize=0:dropout_transition=0,aresample=44100,asetpts=N/SR/TB[out]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-filter_complex", ";".join(fl), "-map", "[out]",
                "-ar", "44100", "-b:a", "192k", os.path.join(dst, "vo.mp3")], check=True)
json.dump(fitted, open(os.path.join(dst, "words.json"), "w"), indent=0)
if "--write-board" in sys.argv:
    board["words"] = fitted
    json.dump(board, open(board_p, "w"), indent=1)
    print(f"board words updated: {board_p}")
if not ok:
    sys.exit(1)
