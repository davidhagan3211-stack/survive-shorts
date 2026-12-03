"""Quality-control report: validator (pose/animation data) + qc.py (rendered pixels) -> per-scene verdicts.

python3 studio/ci/report.py BOARD.json VALIDATION.json QC_REPORT.json FRAMECHECK.json OUT.md OUT_SUMMARY.json
Categories follow the user's QC list. Verdict per scene: FAIL (must fix), WARN (look at it), PASS.
"""
import sys, json

board, val, qc, fc = (json.load(open(p)) for p in sys.argv[1:5])
out_md, out_js = sys.argv[5], sys.argv[6]
FPS = 30
beats = board["beats"]
starts = [round(b["t"][0] * FPS) + 1 for b in beats]
N = int(round(board["duration"] * FPS))


def scene_of(f):
    i = 0
    for k, s in enumerate(starts):
        if f >= s:
            i = k
    return i


def category(text, kind):
    t = text.lower()
    if "frozen" in t or kind == "STATIC":
        return "frozen character"
    if "hidden behind" in t or "under the snow" in t or "below" in t or "ground" in t or "inside" in t:
        return "clipping / collision"
    if "off frame" in t or "out of" in t or "misses" in t or kind == "MISSING":
        return "missing / off-frame object"
    if "beam" in t or "framing" in t or "near the frame" in t or kind == "SAME_COMP":
        return "camera"
    if kind == "BLACK":
        return "black frames"
    if kind in ("LIGHT", "WASHED"):
        return "visual inconsistency"
    if "snap" in t or "bent" in t or "slide" in t or "balance" in t or kind == "POP":
        return "unnatural movement"
    if kind == "OPENING":
        return "weak opening"
    return "other"


items = []
for r in val.get("runs", []):
    a, b = r["frames"]
    items.append(dict(src="validator", sev=r["sev"], f0=a, f1=b, kind=r["kind"], msg=r["first"],
                      cat=category(r["first"], r["kind"])))
HARD = {"BLACK", "MISSING", "WASHED"}
for x in qc.get("flags", []):
    items.append(dict(src="pixels", sev="FAIL" if x["kind"] in HARD else "WARN", f0=x["f"], f1=x.get("f1", x["f"]),
                      kind=x["kind"], msg=x["msg"], cat=category(x["msg"], x["kind"])))
if not fc.get("complete", True):
    items.append(dict(src="frames", sev="FAIL", f0=1, f1=N, kind="MISSING",
                      msg=f"{fc.get('n_missing', 0)} missing, {fc.get('n_bad', 0)} unreadable: {fc.get('missing')} {fc.get('bad')}",
                      cat="missing / off-frame object"))

scenes = []
for i, b in enumerate(beats):
    f0 = starts[i]
    f1 = (starts[i + 1] - 1) if i + 1 < len(starts) else N
    mine = [x for x in items if x["f0"] <= f1 and x["f1"] >= f0]
    fails = [x for x in mine if x["sev"] == "FAIL"]
    warns = [x for x in mine if x["sev"] == "WARN"]
    verdict = "FAIL" if fails else ("WARN" if warns else "PASS")
    cats = {}
    for x in mine:
        cats.setdefault(x["cat"], {"FAIL": 0, "WARN": 0})[x["sev"]] += x["f1"] - x["f0"] + 1
    scenes.append(dict(scene=i + 1, role=b.get("role", ""), t=[round(b["t"][0], 2), round(b["t"][1], 2)],
                       shot=b.get("shot", {}).get("type", ""), shows=b.get("shows", ""), verdict=verdict,
                       fails=[f"f{x['f0']}-{x['f1']} {x['msg']}" for x in fails][:6],
                       warns=[f"f{x['f0']}-{x['f1']} {x['msg']}" for x in warns][:6], categories=cats))

tot = {"PASS": 0, "WARN": 0, "FAIL": 0}
for s in scenes:
    tot[s["verdict"]] += 1
glob = {}
for x in items:
    glob.setdefault(x["cat"], {"FAIL": 0, "WARN": 0})[x["sev"]] += 1
summary = dict(scenes=len(scenes), verdicts=tot, categories=glob, frames=fc, overall="FAIL" if tot["FAIL"] else
               ("WARN" if tot["WARN"] else "PASS"), median_motion=qc.get("median_motion"))
json.dump(dict(summary=summary, scenes=scenes), open(out_js, "w"), indent=1)

L = [f"# QC report: {len(scenes)} scenes - {summary['overall']}",
     f"PASS {tot['PASS']} / WARN {tot['WARN']} / FAIL {tot['FAIL']}.  Frames: "
     f"{'all present and readable' if fc.get('complete', True) else 'INCOMPLETE'} ({fc.get('expected', '?')} expected)", "",
     "Checks: frozen characters, unnatural movement (joint limits, snaps, pops), clipping (line of sight, camera in"
     " objects/under snow), missing or off-frame subjects/objects, camera (framing, glare into lens, repeated"
     " composition), black frames, visual inconsistency (light jumps, wash-outs).", "",
     "| category | FAIL items | WARN items |", "|---|---|---|"]
for k in sorted(glob):
    L.append(f"| {k} | {glob[k]['FAIL']} | {glob[k]['WARN']} |")
L.append("")
for s in scenes:
    L.append(f"## Scene {s['scene']} [{s['role']}] {s['t'][0]}-{s['t'][1]}s {s['shot']}: **{s['verdict']}**")
    L.append(f"_{s['shows']}_")
    for x in s["fails"]:
        L.append(f"- FAIL {x}")
    for x in s["warns"]:
        L.append(f"- warn {x}")
    L.append("")
L.append("Automatic checks point the eyes; they do not replace watching the video and the scene sheets.")
open(out_md, "w").write("\n".join(L))
print(f"QC {summary['overall']}: PASS {tot['PASS']} WARN {tot['WARN']} FAIL {tot['FAIL']}")
