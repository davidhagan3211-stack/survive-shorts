"""The quality gate between a finished production and an automatic public upload (user, 2026-12-07: "Once a video
passes factual, creative and technical checks, automatically upload and publish it. If a video fails quality or
factual checks, do not publish it").

    python3 channel2/studio/gate.py EP SLUG OUT_DIR VOICE_DIR      -> OUT_DIR/gate.json

1. Technical checks (ffprobe/ffmpeg, no judgement): 1080x1920, ~30 fps, duration 45-80 s, an audio track that is
   not silent, no black stretch over 1.5 s, the like + subscribe overlay in film.py, title/description/hashtags,
   no mock or test video.
2. An independent review by Claude Code (a fresh session that did not make the film): reads the approved script and
   its sources, the narration's words, the film code and the review sheet of real frames; checks every factual
   claim (web where needed) and scores the film against the creative guide. Structured output only.
pass = every technical check passes AND no factual problem AND creative score >= min_creative_score.
If the review can't run (Claude unavailable), the gate FAILS: an unchecked video is never published.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
CFG = json.loads((HERE / "channels.json").read_text())["channels"]["c2"]["quality_gate"]

REVIEW_SCHEMA = {
    "type": "object",
    "required": ["facts_ok", "fact_problems", "creative_score", "creative_problems", "fix_notes", "summary"],
    "properties": {
        "facts_ok": {"type": "boolean"},
        "fact_problems": {"type": "array", "items": {"type": "string"}},
        "creative_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "creative_problems": {"type": "array", "items": {"type": "string"}},
        "fix_notes": {"type": "string"},
        "summary": {"type": "string", "maxLength": 400},
    }}


def probe(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True)
    return json.loads(r.stdout or "{}")


def ffmpeg_filter(video, args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video)] + args + ["-f", "null", "-"],
                       capture_output=True, text=True)
    return r.stderr


def stick_build(out):
    """build.json of a stickman production (channel2/stickman/make_stick.sh), else None."""
    try:
        b = json.loads((Path(out) / "build.json").read_text())
    except (OSError, ValueError):
        return None
    return b if b.get("engine") == "stickman" else None


def hybrid_build(out):
    """build.json of a narrated hybrid production (channel2/stickman/hybrid), else None."""
    try:
        b = json.loads((Path(out) / "build.json").read_text())
    except (OSError, ValueError):
        return None
    return b if b.get("engine") == "hybrid" else None


def technical(out, slug, info=None, filt=None):
    """Defects only; never a judgement of quality. `info`/`filt` are injectable for tests."""
    video = Path(out) / "video.mp4"
    stick = stick_build(out)
    hyb = hybrid_build(out)
    probs = []
    if not video.exists():
        return ["video.mp4 is missing"]
    d = info if info is not None else probe(video)
    vs = [s for s in d.get("streams", []) if s.get("codec_type") == "video"]
    aus = [s for s in d.get("streams", []) if s.get("codec_type") == "audio"]
    if not vs:
        return ["no video stream"]
    v = vs[0]
    if (v.get("width"), v.get("height")) != (CFG["width"], CFG["height"]):
        probs.append(f"resolution {v.get('width')}x{v.get('height')}, needs {CFG['width']}x{CFG['height']}")
    try:
        n, dd = map(float, v.get("avg_frame_rate", "0/1").split("/"))
        fps = n / dd if dd else 0
    except ValueError:
        fps = 0
    if abs(fps - CFG["fps"]) > 0.6:
        probs.append(f"{fps:.2f} fps, needs {CFG['fps']}")
    dur = float(d.get("format", {}).get("duration", 0) or 0)
    lo, hi = CFG["hybrid_duration_s"] if hyb else CFG["stickman_duration_s"] if stick else CFG["duration_s"]
    if not lo <= dur <= hi:
        probs.append(f"duration {dur:.1f} s, needs {lo}-{hi} s" + ("" if stick else " (about 60)"))
    filt = filt or (lambda args: ffmpeg_filter(video, args))
    if not aus:
        probs.append("no audio track")
    else:
        m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", filt(["-af", "volumedetect", "-vn"]))
        if not m or float(m[1]) < -35:
            probs.append(f"the sound is near-silent (mean volume {m[1] if m else '?'} dB)")
    blacks = [float(x) for x in re.findall(r"black_duration:([\d.]+)", filt(["-vf", "blackdetect=d=0.5:pix_th=0.06",
                                                                              "-an"]))]
    if blacks and max(blacks) > 1.5:
        probs.append(f"a black stretch of {max(blacks):.1f} s")
    film = ROOT / "channel2/stories" / slug / "film.py"
    if hyb:                        # narrated hybrid (owner 2026-12-14): NO overlay, the sheet + cover
        if hyb.get("overlay_at") is not None:
            probs.append("a like + subscribe overlay was added: stickman videos never have one")
        for f in ("sheet.png", "cover.jpg", "timeline.json"):
            if not (Path(out) / f).exists():
                probs.append(f"{f} is missing")
    elif stick:                    # wordless stickman (owner 2026-12-14): NO overlay, a clean validator, the sheet
        if stick.get("overlay_at") is not None:
            probs.append("a like + subscribe overlay was added: stickman videos never have one")
        try:
            ck = json.loads((Path(out) / "check.json").read_text())
            if not ck.get("ok"):
                probs.append("the story does not pass check.mjs: " + "; ".join(ck.get("errors", [])[:4]))
        except (OSError, ValueError):
            probs.append("check.json (the story validator) is missing")
        for f in ("sheet.png", "cover.jpg"):
            if not (Path(out) / f).exists():
                probs.append(f"{f} is missing")
    elif (ROOT / "channel2/history/episodes" / f"{slug}.js").exists():        # history engine (user, 2026-12-10)
        try:
            b = json.loads((Path(out) / "build.json").read_text())
        except (OSError, ValueError):
            b = {}
        ov = b.get("overlay_at")
        if ov is None:
            probs.append("no like + subscribe overlay record (build.json from make_video.sh is missing)")
        elif not 14 <= float(ov) <= 26:             # 15-25 s, after the first act (user, 2026-12-10)
            probs.append(f"the subscribe overlay starts at {ov} s; it must come after the first act, at about 15-25 s")
        if not (Path(out) / "sheet.png").exists():
            probs.append("the review sheet (sheet.png) is missing")
    elif not film.exists() or "subscribe" not in film.read_text():
        probs.append("the like + subscribe overlay (channel2/overlay/subscribe.py) is not in film.py")
    else:                                         # user 2026-12-09: never over the opening hook
        m = re.search(r'"--start",\s*"?([\d.]+)', film.read_text())
        if m and float(m[1]) < 6:
            probs.append(f"the subscribe overlay starts at {m[1]} s, over the opening hook (use --start 8.0)")
    try:
        meta = json.loads((Path(out) / "meta.json").read_text())
    except (OSError, ValueError):
        meta = {}
    for k in ("title", "description", "hashtags"):
        if not meta.get(k):
            probs.append(f"meta.json has no {k}")
    if meta.get("mock") or "cruise_overboard" in json.dumps(meta.get("ref", {})):
        probs.append("this is a test-mode video")
    if len(meta.get("title", "")) > 100:
        probs.append("the title is over 100 characters")
    return probs


def stick_prompt(e, out):
    s = e["scripts"][-1]
    p = (HERE / "prompts/gate_stickman.md").read_text()
    story = (json.loads((Path(out) / "build.json").read_text()) or {}).get("story", "")
    for k, v in {"{TITLE}": e["title"], "{OUT}": str(out), "{STORY}": story,
                 "{BEATS}": "\n".join(f"- {b}" for b in s.get("plan", [])) or "(none)",
                 "{NOTES}": json.dumps(e.get("notes", [])[-3:], ensure_ascii=False),
                 "{MIN}": str(CFG["min_creative_score"])}.items():
        p = p.replace(k, v)
    return p


def hybrid_prompt(e, out, voice):
    s, tl = e["scripts"][-1], json.loads((Path(out) / "timeline.json").read_text())
    try:
        wl = json.loads((Path(voice) / "words.json").read_text())
        spoken = " ".join(w["w"] + (f" [{w['e']:.1f}s]" if w.get("end") else "") for w in wl)
    except (OSError, ValueError, KeyError):
        spoken = "(not available)"
    shots = "\n".join(f"- {x['t0']:.1f}-{x['t1']:.1f} s: {x['desc']}" for x in tl["shots"])
    try:
        sfx = json.loads((Path(out) / "sfx.json").read_text())
        sound = "no music (owner's choice); sound effects: " + ", ".join(f"{k} ({v['title']})" for k, v in sfx["sfx"].items()) + (
            "; missing: " + ", ".join(sfx["missing"]) if sfx.get("missing") else "")
    except (OSError, ValueError, KeyError):
        sound = "(not available)"
    p = (HERE / "prompts/gate_hybrid.md").read_text()
    nt = Path(out) / "narration.txt"          # the narration actually voiced (the story gate may have revised the script's)
    nar = nt.read_text().strip() if nt.exists() else s.get("narration", "")
    for k, v in {"{TITLE}": e["title"], "{NARRATION}": nar, "{SPOKEN}": spoken, "{SHOTS}": shots,
                 "{SOUND}": sound, "{OUT}": str(out), "{MIN}": str(CFG["min_creative_score"])}.items():
        p = p.replace(k, v)
    return p


def review_prompt(e, slug, out, voice):
    if hybrid_build(out):
        return hybrid_prompt(e, out, voice)
    if stick_build(out):
        return stick_prompt(e, out)
    s = e["scripts"][-1]
    p = (HERE / "prompts/gate.md").read_text()
    words = ""
    try:
        wl = json.loads((Path(voice) / "words.json").read_text())
        wl = wl.get("words", []) if isinstance(wl, dict) else wl
        words = " ".join(f"{w.get('w', '')}" + (f" [{w['s']:.1f}s]" if w.get("end") else "") for w in wl)
    except (OSError, ValueError, AttributeError):
        pass
    for k, v in {"{TITLE}": e["title"], "{SLUG}": slug, "{OUT}": str(out),
                 "{NARRATION}": s.get("narration", ""), "{SPOKEN}": words or "(not available)",
                 "{SOURCES}": json.dumps(s.get("sources", []), ensure_ascii=False, indent=1),
                 "{NOTES}": json.dumps(e.get("notes", [])[-3:], ensure_ascii=False),
                 "{MIN}": str(CFG["min_creative_score"])}.items():
        p = p.replace(k, v)
    return p


def check_review(r):
    errs = []
    if not isinstance(r, dict):
        return ["not an object"]
    for k in REVIEW_SCHEMA["required"]:
        if k not in r:
            errs.append(f"missing {k}")
    if not errs and not isinstance(r["creative_score"], int):
        errs.append("creative_score must be an integer")
    if not errs and not r["facts_ok"] and not r["fact_problems"]:
        errs.append("facts_ok is false but no fact_problems are listed")
    return errs


def composition(out, slug):
    """Deterministic picture-layout defects (history engine): the render audit (render_video.mjs --audit: text cut off,
    overlapping text, several labels at once, the retired Mayhem Meter, too-dark or empty stretches) plus source checks
    of the episode file (variety: a backdrop kind used more than twice, more than one sunburst)."""
    probs = []
    try:
        probs += json.loads((Path(out) / "audit.json").read_text()).get("problems", [])
    except (OSError, ValueError):
        pass
    src = ROOT / "channel2/history/episodes" / f"{slug}.js"
    if src.exists():
        code = src.read_text()
        kinds = re.findall(r"backdrop\(\s*\w+\s*,\s*'(\w+)'", code)
        for k in sorted(set(kinds)):
            n, cap = kinds.count(k), (1 if k == "sunburst" else 2)
            if n > cap:
                probs.append(f"backdrop '{k}' used {n} times (max {cap}): vary the backgrounds (real sets, light, depth)")
    return probs


def decide(tech, review, min_score=None, comp=None):
    min_score = CFG["min_creative_score"] if min_score is None else min_score
    comp = comp or []
    g = {"technical_problems": tech, "composition_problems": comp, "min_score": min_score}
    if review.get("error"):
        g.update(error=review["error"], **{"pass": False})
        return g
    g.update({k: review[k] for k in REVIEW_SCHEMA["required"]})
    if g["facts_ok"] and g["fact_problems"]:
        g["facts_ok"] = False
    if review["creative_score"] < min_score and not review["creative_problems"]:
        g["creative_problems"] = [f"scored below {min_score}"]
    g["pass"] = bool(not tech and not comp and g["facts_ok"] and review["creative_score"] >= min_score)
    g["failures"] = [k for k, bad in (("technical", tech), ("factual", not g["facts_ok"]), ("composition", comp),
                                      ("creative", review["creative_score"] < min_score)) if bad]
    if comp:
        g["fix_notes"] = "Fix these composition problems (automatic audit, with times): " + "; ".join(comp) + ". " + (g["fix_notes"] or "")
    if tech and not g["fix_notes"]:
        g["fix_notes"] = "Fix these technical problems: " + "; ".join(tech)
    elif tech:
        g["fix_notes"] = "Fix these technical problems: " + "; ".join(tech) + ". " + g["fix_notes"]
    return g


def main():
    eid, slug, out, voice = sys.argv[1:5]
    from produce import episode
    from ai import AIError, ClaudeAI, ClaudeLimit
    if eid == "verify" and os.environ.get("VERIFY_EPISODE"):     # stickman end-to-end test: the record is a file
        e = json.loads(Path(os.environ["VERIFY_EPISODE"]).read_text())
    elif eid == "verify":           # pipeline test on an existing story (VERIFY_STORY=channel2/stories/<x>): no studio record
        plan = json.loads((ROOT / os.environ["VERIFY_STORY"] / "plan.json").read_text())
        e = {"title": plan["title"], "notes": [], "scripts": [{"narration": plan.get("narration", ""),
                                                             "sources": plan.get("sources", [])}]}
    else:
        e = episode(eid)
    tech = technical(out, slug)
    comp = composition(out, slug)
    try:
        ai = ClaudeAI(max_turns=60, timeout=2400)
        ai.RESEARCH_TOOLS = "Read,Glob,Grep,WebFetch,WebSearch"
        review = ai.run(f"gate-{eid}", review_prompt(e, slug, out, voice) + ("\n\nThe automatic composition audit found (count them as creative problems too): " + "; ".join(comp) if comp else ""), REVIEW_SCHEMA, check_review)
    except ClaudeLimit as ex:                   # the finished video waits; only the checks run after the reset
        from claude_run import LIMITED, report_limit
        report_limit("gate", ex.reset, str(ex), True)
        sys.exit(LIMITED)
    except AIError as ex:
        review = {"error": f"the independent review failed: {ex}"[:400]}
    except Exception as ex:
        review = {"error": f"the independent review could not run: {type(ex).__name__}: {ex}"[:400]}
    g = decide(tech, review, comp=comp)
    (Path(out) / "gate.json").write_text(json.dumps(g, indent=1, ensure_ascii=False))
    print(json.dumps(g, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
