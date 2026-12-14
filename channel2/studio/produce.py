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
    if e.get("slug"):
        return e["slug"]
    words = re.sub(r"[^a-z0-9 ]", "", e["scripts"][0]["title"].lower()).split()
    stop = {"what", "would", "happen", "if", "you", "a", "an", "the", "of", "at", "in", "on", "to", "could", "survive"}
    core = [w for w in words if w not in stop][:3] or ["episode"]
    return "_".join(core) + "_" + e["id"]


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
