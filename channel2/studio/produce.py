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
