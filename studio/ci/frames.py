"""Frame bookkeeping for the production pipeline (stdlib + Pillow for the readability check).

python3 studio/ci/frames.py count BOARD                      -> total frames of a board (as render_board.py: round(duration*30))
python3 studio/ci/frames.py expand SPEC                      -> one frame number per line ("1-10,15")
python3 studio/ci/frames.py part SPEC PART PARTS             -> the frames render_board.py gives that part (same chunking)
python3 studio/ci/frames.py check DIR SPEC [--json OUT]      -> verifies every expected frame exists and decodes; prints the
                                                                missing/bad ones as a compact SPEC ("" = complete), exit 0
python3 studio/ci/frames.py chunks SPEC MAX                  -> JSON list of at most MAX specs splitting SPEC (job matrix)
python3 studio/ci/frames.py minus SPEC_ALL DIR               -> SPEC of frames in SPEC_ALL that DIR does not hold readable
python3 studio/ci/frames.py prune DIR                        -> deletes unreadable f_*.png, prints how many
"""
import sys, json, math
from pathlib import Path


def parse(spec):
    out = []
    for part in (spec or "").split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def compact(frames):
    frames = sorted(set(frames))
    out, i = [], 0
    while i < len(frames):
        j = i
        while j + 1 < len(frames) and frames[j + 1] == frames[j] + 1:
            j += 1
        out.append(str(frames[i]) if i == j else f"{frames[i]}-{frames[j]}")
        i = j + 1
    return ",".join(out)


def part_frames(spec, part, parts):          # identical to render_board.py's chunking
    todo = parse(spec)
    chunk = math.ceil(len(todo) / parts) if todo else 0
    return todo[part * chunk:(part + 1) * chunk]


def readable(p):
    try:
        from PIL import Image
        if p.stat().st_size < 100:
            return False
        with Image.open(p) as im:
            im.load()                          # full decode: truncated/corrupt files fail here
        return True
    except Exception:
        return False


def scan(d, frames):
    d = Path(d)
    bad, missing = [], []
    index = {}
    for p in d.rglob("f_*.png"):              # frames may sit in sub-folders (one per artifact)
        try:
            index.setdefault(int(p.stem[2:]), p)
        except ValueError:
            pass
    for f in frames:
        p = index.get(f)
        if p is None:
            missing.append(f)
        elif not readable(p):
            bad.append(f)
    return missing, bad, index


cmd = sys.argv[1]
if cmd == "count":
    b = json.load(open(sys.argv[2]))
    print(int(round(b["duration"] * 30)))
elif cmd == "expand":
    print("\n".join(map(str, parse(sys.argv[2]))))
elif cmd == "part":
    print(compact(part_frames(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))))
elif cmd == "check":
    frames = parse(sys.argv[3])
    missing, bad, _ = scan(sys.argv[2], frames)
    res = {"expected": len(frames), "missing": compact(missing), "bad": compact(bad), "n_missing": len(missing),
           "n_bad": len(bad), "complete": not missing and not bad}
    if "--json" in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    print(compact(missing + bad))
elif cmd == "chunks":
    fr = parse(sys.argv[2])
    k = max(1, min(int(sys.argv[3]), len(fr)))
    size = math.ceil(len(fr) / k) if fr else 0
    print(json.dumps([compact(fr[i:i + size]) for i in range(0, len(fr), size)] if fr else []))
elif cmd == "prune":                         # delete unreadable frames (and empty leftovers) so they never shadow good ones
    gone = [p for p in Path(sys.argv[2]).rglob("f_*.png") if not readable(p)]
    for p in gone:
        p.unlink()
    print(len(gone))
elif cmd == "drop":                          # (2026-12-04) delete DIR's frames in SPEC so they are rendered again
    want = set(parse(sys.argv[3]))
    gone = [p for p in Path(sys.argv[2]).rglob("f_*.png") if int(p.stem[2:]) in want]
    for p in gone:
        p.unlink()
    print(len(gone))
elif cmd == "minus":
    missing, bad, _ = scan(sys.argv[3], parse(sys.argv[2]))
    print(compact(missing + bad))
else:
    sys.exit(f"unknown command {cmd}")
