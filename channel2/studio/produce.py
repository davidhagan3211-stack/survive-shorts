"""Helpers for c2-studio-produce.yml (real productions): prompts from the episode record, output checks."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from cli import studio  # noqa: E402


def episode(eid):
    if eid == "verify":                    # end-to-end test without a studio record (VERIFY_EPISODE = a JSON file)
        import os
        return json.loads(Path(os.environ["VERIFY_EPISODE"]).read_text())
    s = studio()
    return s.ch(s.store.load())["episodes"][eid]


def slug_of(e):
    return e.get("slug") or slug_for(e["scripts"][0]["title"], e["id"])


def slug_for(title, eid):
    words = re.sub(r"[^a-z0-9 ]", "", title.lower()).split()
    stop = {"what", "would", "happen", "if", "you", "a", "an", "the", "of", "at", "in", "on", "to", "could", "survive"}
    core = [w for w in words if w not in stop][:3] or ["episode"]
    return "_".join(core) + "_" + eid


HYB = ROOT / "channel2/stickman/hybrid"
MOVES = {"push", "pan", "rise", "orbit", "track", "zoom", "dir"}   # dir: the track direction [x, y, z]
# real brands / protected names a fictional Stick Happens story must never show or say (owner 2026-12-15); generic only
BRANDS = re.compile(r"\b(coca[- ]?cola|pepsi|mcdonald'?s|burger king|kfc|starbucks|nike|adidas|apple|iphone|google|"
                    r"amazon|tesla|ford|toyota|honda|bmw|mercedes|volkswagen|ferrari|disney|marvel|pixar|nintendo|"
                    r"playstation|xbox|lego|ikea|walmart|uber|fedex|dhl|netflix|youtube|tiktok|instagram|facebook|"
                    r"red cross|nasa|fbi|nhs|olympic|fifa|nfl|nba)\b", re.I)
WPM = 155                                  # Joey at 1.0x (measured on the snowplough takes: ~150-165)


def hybrid_dir(slug):
    return HYB / "episodes" / slug


def plain_words(t):
    """Words as render.mjs anchors them: whitespace tokens with everything but a-z0-9 removed ("forty-thousand-dollar"
    stays one word), [tags] dropped."""
    return [x for x in (re.sub(r"[^a-z0-9]", "", w) for w in re.sub(r"\[[^\]]*\]", " ", t.lower()).split()) if x]


def scene_names(d=None):
    """Scene names the renderer knows: scenes.js SCENES plus the episode's own sets.js (same interface)."""
    src = (HYB / "scenes.js").read_text()
    block = src[src.index("const SCENES = {"):src.index("\n};", src.index("const SCENES = {"))]
    names = set(re.findall(r"^  (?:async )?([a-zA-Z_]\w*)\((?:o(?: = \{\})?)?\) \{", block, re.M))
    if d and (Path(d) / "sets.js").exists():
        names |= set(re.findall(r"^\s+(?:async\s+)?([a-zA-Z_]\w*)\s*\(o(?:\s*=\s*\{\})?\)\s*\{", (Path(d) / "sets.js").read_text(), re.M))
    return names


def sfx_ids():
    sys.path.insert(0, str(HYB))
    from audio import WANT
    return set(WANT)


def check_hybrid(d, approved=None):
    """Deterministic checks of an episode's shots.json (SHOTSCRIPT) before any credit or render minute is spent.
    Returns (problems, warnings). approved = the narration a correction must keep word for word."""
    d = Path(d)
    try:
        p = json.loads((d / "shots.json").read_text())
    except (OSError, ValueError) as ex:
        return [f"shots.json missing or not JSON: {ex}"], []
    probs, warn = [], []
    for k in ("title", "logline", "fiction", "voice_text", "shots", "caps"):
        if not p.get(k):
            probs.append(f"shots.json misses {k}")
    if probs:
        return probs, warn
    words = plain_words(p["voice_text"])
    if not 70 <= len(words) <= 95:
        probs.append(f"narration has {len(words)} words, needs 70-95 (30-40 s at 1.0x; demo 2: 95 words = 39.9 s)")
    if approved is not None and words != plain_words(approved):
        probs.append("a correction must keep the voiced narration word for word (voice_text changed)")
    est = len(words) / WPM * 60 + float(p.get("hold_end_s", 1.5))
    if not 29 <= est <= 41:
        warn.append(f"estimated length {est:.1f} s (needs 30-40 s)")

    def find(phrase, start):
        q = plain_words(phrase)
        for i in range(start, len(words) - len(q) + 1):
            if q and words[i:i + len(q)] == q:
                return i
        return None

    names, at, pos = scene_names(d), [], 0
    for n, s in enumerate(p["shots"]):
        i = find(s.get("at", ""), pos)
        if i is None:
            probs.append(f"shot {n + 1}: anchor {s.get('at')!r} not found in the narration (in order)")
            continue
        if n == 0 and i != 0:
            probs.append("shot 1 must start on the narration's first words (frame 0 = the hook)")
        pos = i
        at.append(i)
        if s.get("scene") not in names:
            probs.append(f"shot {n + 1}: unknown scene {s.get('scene')!r} (add it to the episode's sets.js or scenes.js)")
        if len(s.get("desc", "")) < 10:
            probs.append(f"shot {n + 1}: desc must say what the shot shows")
        if set(s.get("move") or {}) - MOVES:
            probs.append(f"shot {n + 1}: unknown camera move {sorted(set(s['move']) - MOVES)}")
        cam = s.get("cam")
        if cam is not None and not (isinstance(cam, list) and len(cam) in (2, 3) and all(isinstance(x, list) and len(x) == 3 for x in cam[:2])):
            probs.append(f"shot {n + 1}: cam must be [[x,y,z], [lookx,looky,lookz], fov]")
    if len(p["shots"]) < 12:
        probs.append(f"{len(p['shots'])} shots: needs at least 12 (a cut every ~1.5-2.5 s)")
    sec = 60 / WPM
    bounds = at + [len(words)]
    for n in range(len(at)):
        dur = (bounds[n + 1] - bounds[n]) * sec                 # the end hold (~1.8 s) after the last line is not counted
        if dur > 3.6:
            probs.append(f"shot {n + 1} ({p['shots'][n]['at']!r}) holds ~{dur:.1f} s: split it (no long holds, max ~3 s)")
    run, start = 1, 0
    for n in range(1, len(at) + 1):            # several shots in a row on one scene/vehicle
        if n < len(at) and p["shots"][n]["scene"] == p["shots"][n - 1]["scene"]:
            run += 1
            continue
        span = (bounds[n] - bounds[start]) * sec
        if run >= 3 and span > 6.5:
            probs.append(f"shots {start + 1}-{n}: {run} shots ({span:.1f} s) in a row on scene {p['shots'][start]['scene']!r}: "
                         f"cut to another place, character or insert")
        run, start = 1, n
    if len({s.get("scene") for s in p["shots"]}) < 4:
        probs.append("fewer than 4 different scenes: vary the places and shot sizes")
    pos = 0
    for n, c in enumerate(p["caps"]):
        i = find(c.get("at", ""), pos)
        if i is None:
            probs.append(f"caption {n + 1}: anchor {c.get('at')!r} not found in the narration (in order)")
            continue
        pos = i
        cap = c.get("cap") or []
        if len(cap) != 3:
            probs.append(f"caption {n + 1}: cap must be [line 1, yellow keyword, rest] (3 strings, '' allowed)")
            continue
        l1, l2 = cap[0], " ".join(x for x in cap[1:] if x)
        if len(l1) > 14 or len(l2) > 14:
            probs.append(f"caption {n + 1} {cap}: a line is over 14 characters (it would not fit fully in frame)")
    known = sfx_ids()
    for x in p.get("sfx", []):
        if x.get("id") not in known:
            probs.append(f"sound {x.get('id')!r} is not in audio.py WANT (add a licensed query there first)")
        for k in ("at", "from", "to"):
            if x.get(k) and x[k] != "END" and find(x[k], 0) is None:
                probs.append(f"sound {x.get('id')}: anchor {x[k]!r} not in the narration")
    text = " ".join([p["title"], p["voice_text"], p.get("logline", "")] + [s.get("desc", "") for s in p["shots"]] +
                    [" ".join(c.get("cap") or []) for c in p["caps"]] + [" ".join((p.get("cover") or {}).get("cap") or [])])
    if (d / "sets.js").exists():
        text += " " + " ".join(re.findall(r"'([^'\n]{2,60})'", (d / "sets.js").read_text()))
    for m in sorted({m.group(0).lower() for m in BRANDS.finditer(text)}):
        probs.append(f"real brand/protected name {m!r}: use a generic one")
    if re.search(r"subscribe|like and|follow for|link in bio", text, re.I):
        probs.append("no call to action (no like/subscribe, no spoken CTA)")
    return probs, warn


def estimate_words(d, dst):
    """A words.json from the narration at ~155 wpm: the preflight sheet render runs BEFORE the paid voice take."""
    p = json.loads((Path(d) / "shots.json").read_text())
    toks = re.sub(r"\[[^\]]*\]", " ", p["voice_text"]).split()
    t, out = 0.0, []
    for w in toks:
        dur = max(0.18, 60 / WPM * (0.45 + 0.08 * len(w)))
        out.append({"w": w, "s": round(t, 3), "e": round(t + dur, 3), **({"end": True} if w[-1] in ".!?" else {})})
        t += dur + (0.25 if w[-1] in ".!?" else 0.05)
    Path(dst).write_text(json.dumps(out))


def hybrid_prompt(eid, gate_file=""):
    """The writer prompt (prompts/hybrid_write.md) for a studio episode: first write, a story-gate rewrite (the gate's
    verdict), or a picture-only correction after the final gate (revision notes; the narration stays)."""
    e = episode(eid)
    slug = slug_of(e)
    d = hybrid_dir(slug).relative_to(ROOT)
    s = e["scripts"][-1]
    rev = (e.get("revision") or {}).get("notes", "")
    if gate_file and Path(gate_file).exists():
        v = json.loads(Path(gate_file).read_text())
        task = (f"REWRITE `{d}/shots.json` (and sets.js if needed): the pre-production story gate rejected it "
                f"({v.get('score')}/100, bar 75; failed checks: {', '.join(v.get('hard_fails', [])) or 'none, score too low'}). "
                f"Fix exactly what the reviewers name; you may change the narration (70-95 words) and shots. The "
                f"reviewers said:\n{json.dumps(v.get('reasons', {}), ensure_ascii=False)}\n{str(v.get('notes', ''))[:3000]}")
    elif rev and (ROOT / d / "shots.json").exists():
        task = (f"CORRECT the existing `{d}/shots.json` / `{d}/sets.js`: pictures, timing, captions and sound ONLY. The "
                f"narration is already voiced: keep voice_text EXACTLY as it is (word for word). Change only what these "
                f"notes name, keep everything else. Notes: {rev}")
    else:
        task = f"Write the episode into `{d}/` (create the folder): shots.json, and sets.js for any scene it needs."
    brief = {"title": e["title"], "idea": e.get("idea"), "logline": s.get("logline"), "narration": s.get("narration"),
             "voice_text": s.get("voice_text"), "plan": s.get("plan"), "assets_needed": s.get("assets_needed", [])}
    p = (HERE / "prompts/hybrid_write.md").read_text()
    for k, v in {"{TASK}": task, "{DIR}": str(d), "{SLUG}": slug,
                 "{EPISODE}": json.dumps(brief, indent=1, ensure_ascii=False)}.items():
        p = p.replace(k, v)
    return p


def engine():
    return json.loads((HERE / "channels.json").read_text())["channels"]["c2"].get("engine", "puppet")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "slug":
        print(slug_of(episode(args[0])))
    elif cmd == "write-prompt":
        e = episode(args[0])
        p = (HERE / "prompts/produce_write.md").read_text()
        print(p.replace("{EPISODE}", json.dumps(e, indent=1, ensure_ascii=False)).replace("{SLUG}", slug_of(e)))
    elif cmd == "stick-prompt":                   # stickman writer / correction prompt (Claude Code, fresh context)
        e = episode(args[0])
        slug = slug_of(e)
        d = f"channel2/stickman/stories/{slug}"
        story = f"{d}/story.json"
        rev = (e.get("revision") or {}).get("notes", "")
        if rev and (ROOT / story).exists():          # shot-level correction: edit the existing JSON, no rewrite
            task = (f"CORRECT the existing story `{story}`: change ONLY the shots, beats, moves, fx or music these notes "
                    f"name, keep everything else exactly as it is. Notes: {rev}")
        else:
            task = f"Write the story to `{story}` (create the folder)."
        s = e["scripts"][-1]
        brief = {"title": e["title"], "idea": e.get("idea"), "beats": s.get("plan"), "kit": s.get("kit"),
                 "cast": s.get("cast"), "key_object": s.get("key_object"), "youtube_title": s.get("youtube_title"),
                 "youtube_description": s.get("youtube_description"), "hashtags": s.get("hashtags")}
        p = (HERE / "prompts/stick_write.md").read_text()
        for k, v in {"{TASK}": task, "{STORY}": story, "{DIR}": d,
                     "{EPISODE}": json.dumps(brief, indent=1, ensure_ascii=False)}.items():
            p = p.replace(k, v)
        print(p)
    elif cmd == "check-stick":                    # the written story must pass check.mjs (errors + lint) + meta
        d = ROOT / "channel2/stickman/stories" / args[0]
        import subprocess
        r = subprocess.run(["node", str(ROOT / "channel2/stickman/check.mjs"), str(d / "story.json")], capture_output=True, text=True)
        assert r.returncode == 0, "story fails check.mjs: " + r.stdout[-800:]
        m = json.loads((d / "meta.json").read_text())
        for k in ("title", "description", "hashtags"):
            assert m.get(k), f"meta.json misses {k}"
        print("stick write ok")
    elif cmd == "engine":
        print(engine())
    elif cmd == "hybrid-dir":                     # the episode folder of a hybrid production (repo-relative)
        print(hybrid_dir(args[0]).relative_to(ROOT))
    elif cmd == "hybrid-prompt":                  # writer / rewrite / correction prompt (Claude Code, fresh context)
        print(hybrid_prompt(args[0], args[1] if len(args) > 1 else ""))
    elif cmd == "check-hybrid":                   # SLUG [--keep FILE (the voiced narration a correction keeps)]: exit 1 = problems
        approved = Path(args[args.index("--keep") + 1]).read_text() if "--keep" in args else None
        probs, warn = check_hybrid(hybrid_dir(args[0]), approved)
        for w in warn:
            print("warning:", w)
        if probs:
            print("shots.json does not pass:\n- " + "\n- ".join(probs))
            sys.exit(1)
        print("hybrid write ok")
    elif cmd == "words-estimate":
        estimate_words(hybrid_dir(args[0]), args[1])
    elif cmd == "hybrid-credits":                 # ElevenLabs credits of the take: voice_text without [tags]
        p = json.loads((hybrid_dir(args[0]) / "shots.json").read_text())
        print(len(re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", p["voice_text"])).strip()))
    elif cmd == "is-revision":                    # true when the owner/gate asked for a correction of an existing version
        e = episode(args[0])
        r = e.get("revision") or {}
        print("true" if r.get("notes") and e.get("videos") and not r.get("revoice") else "false")
    elif cmd == "gate-override":                  # exit 0: the owner approved this episode by hand after its story gate failed
        e = episode(args[0])
        t = e.get("story_gate_at")
        manual = [a for a in e.get("approvals", []) if not a.get("auto") and a.get("at", 0) > (t or 9e18)]
        sys.exit(0 if t and manual else 1)
    elif cmd == "check-write":
        d = ROOT / "channel2/stories" / args[0]
        plan = json.loads((d / "plan.json").read_text())
        assert plan.get("voice_text"), "plan.json has no voice_text"
        assert (d / "SCRIPT_STORYBOARD.md").exists(), "no storyboard"
        hist = engine() == "history"
        if hist:
            assert (ROOT / f"channel2/history/FACTS_{args[0]}.md").exists(), "no FACTS file"
        elif not (d / "needs_revoice.txt").exists() and not (d / "film.py").exists():
            jobs = json.loads((ROOT / f"channel2/artgen/{args[0]}_plates.json").read_text())["jobs"]
            assert 3 <= len(jobs) <= 14, f"{len(jobs)} plates"
        e = episode(re.search(r"(ep\d+)$", args[0])[1])
        approved = re.sub(r"\s+", " ", e["scripts"][-1]["voice_text"]).strip()
        if not (d / "film.py").exists() and not (ROOT / f"channel2/history/episodes/{args[0]}.js").exists():
            assert re.sub(r"\s+", " ", plan["voice_text"]).strip() == approved, "voice_text differs from the approved"
        print("write ok")
    elif cmd == "voice-run":
        e = episode(args[0])
        print(next(v["ref"]["run_id"] for v in reversed(e["videos"]) if v.get("ref", {}).get("run_id")))
    elif cmd == "film-prompt":
        eid, slug, voice, plates, out = args
        e = episode(eid)
        notes = (e.get("revision") or {}).get("notes", "")
        p = (HERE / "prompts/produce_film.md").read_text()
        for k, v in {"{EP}": eid, "{SLUG}": slug, "{VOICE}": voice, "{PLATES}": plates, "{OUT}": out,
                     "{NOTES}": notes or "none (first version)"}.items():
            p = p.replace(k, v)
        print(p)
    elif cmd == "check-film":
        out = Path(args[0])
        v = out / "video.mp4"
        assert v.exists() and v.stat().st_size < 48 * 2 ** 20, "video missing or over 48 MB"
        m = json.loads((out / "meta.json").read_text())
        for k in ("title", "description", "hashtags"):
            assert m.get(k), f"meta.json misses {k}"
        print("film ok")
    elif cmd == "credits":
        plan = json.loads((ROOT / "channel2/stories" / args[0] / "plan.json").read_text())
        print(len(re.sub(r"\[[^\]]*\]", "", plan["voice_text"])))
    elif cmd == "finish-meta":
        path, run_id, artifact = args
        m = json.loads(Path(path).read_text())
        m["ref"] = {"run_id": run_id, "artifact": artifact}
        Path(path).write_text(json.dumps(m, indent=1, ensure_ascii=False))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
