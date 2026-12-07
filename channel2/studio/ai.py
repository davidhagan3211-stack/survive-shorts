"""Ideas and scripts, written by Claude Code (the CLAUDE_CODE_OAUTH_TOKEN the daily bot already uses: your existing
plan, no extra charge) with web research. Each call runs `claude -p` on a prompt from prompts/ and reads back one
JSON file it writes. MockAI returns canned results for tests and dry runs."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]


def history(c, cfg):
    """Topics already produced, offered, rejected or saved, plus what performed: never repeat, learn from data."""
    made = list(cfg.get("history_extra", []))
    sd = ROOT / cfg["stories_dir"]
    if sd.exists():
        made += [p.name for p in sd.iterdir() if p.is_dir()]
    lines = ["ALREADY MADE (never repeat):"] + [f"- {m}" for m in made]
    lines += [f"- {e['title']}" for e in c["episodes"].values() if e["status"] not in ("rejected", "cancelled")]
    lines.append("REJECTED BY THE USER (avoid these topics and close variants):")
    lines += [f"- {i['title']}" for i in c["ideas"].values() if i["status"] == "rejected"]
    lines += [f"- {e['title']}" for e in c["episodes"].values() if e["status"] == "rejected"]
    lines.append("OFFERED RECENTLY (do not offer again):")
    lines += [f"- {i['title']}" for i in list(c["ideas"].values())[-60:] if i["status"] in ("offered", "skipped")]
    lines.append("SAVED FOR LATER (do not duplicate):")
    lines += [f"- {i['title']}" for i in c["ideas"].values() if i["status"] == "saved"]
    perf = [(e["title"], max(e["analytics"].values(), key=lambda a: a.get("at", 0)))
            for e in c["episodes"].values() if e.get("analytics")]
    if perf:
        lines.append("REAL PERFORMANCE OF OUR PUBLISHED VIDEOS (YouTube API; use it to steer, one video is not a trend):")
        for t, a in perf:
            lines.append(f"- {t}: views {a.get('views', '?')}, avg % viewed {a.get('averageViewPercentage', '?')}, "
                         f"subs gained {a.get('subscribersGained', '?')}")
    return "\n".join(lines)


class ClaudeAI:
    def __init__(self, max_turns=60, timeout=1500):
        self.max_turns, self.timeout = max_turns, timeout

    def _claude(self, prompt, tools):
        return subprocess.run(["claude", "-p", prompt, "--max-turns", str(self.max_turns), "--allowedTools", tools,
                               "--output-format", "text"], cwd=ROOT, capture_output=True, text=True,
                              timeout=self.timeout, env=dict(os.environ))

    def _run(self, prompt, tools="WebSearch,WebFetch,Read,Write,Bash(python3 -m json.tool:*)"):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "result.json"
            full = (prompt + f"\n\nWrite the result as strict JSON (escape every double quote inside strings as \\\" "
                    f"and newlines as \\n) to this exact file: {out}\nThen check it with: python3 -m json.tool {out} "
                    f"> /dev/null and fix it until that prints no error. Then reply DONE.")
            r = self._claude(full, tools)
            if not out.exists():
                raise RuntimeError(f"Claude wrote no result (exit {r.returncode}): {r.stdout[-300:]}")
            try:
                return json.loads(out.read_text())
            except json.JSONDecodeError as e:          # one repair pass, same content
                self._claude(f"The file {out} should be strict JSON but fails to parse ({e}). Rewrite it as valid "
                             f"JSON with exactly the same content (escape quotes and newlines inside strings). "
                             f"Check with python3 -m json.tool {out}. Reply DONE.",
                             "Read,Write,Bash(python3 -m json.tool:*)")
                return json.loads(out.read_text())

    def ideas(self, c, cfg, note=""):
        p = (HERE / "prompts/ideas.md").read_text().replace("{HISTORY}", history(c, cfg)).replace("{NOTE}", note or "-")
        res = self._run(p)
        ideas = res["ideas"] if isinstance(res, dict) else res
        need = ("title", "hook", "concept", "why", "visuals", "cost")
        ideas = [i for i in ideas if all(i.get(k) for k in need)]
        if len(ideas) < 5:
            raise RuntimeError(f"only {len(ideas)} complete ideas")
        return ideas[:5]

    def script(self, idea, episode, notes=""):
        prev = episode["scripts"][-1] if episode["scripts"] else None
        p = (HERE / "prompts/script.md").read_text()
        p = p.replace("{IDEA}", json.dumps(idea, ensure_ascii=False, indent=1))
        p = p.replace("{PREVIOUS}", json.dumps(prev, ensure_ascii=False, indent=1) if prev else "none")
        p = p.replace("{NOTES}", notes or "none")
        s = self._run(p)
        for k in ("title", "narration", "voice_text", "plan", "sources"):
            if not s.get(k):
                raise RuntimeError(f"script misses {k}")
        s["words"] = len(s["narration"].split())
        s["seconds"] = round(s["words"] / 140 * 60)
        return s


class MockAI:
    """Deterministic stand-in (tests, dry runs): no network, no Claude."""
    n = 0

    def ideas(self, c, cfg, note=""):
        MockAI.n += 1
        return [{"title": f"Test idea {MockAI.n}.{k}: What if the Moon vanished?", "hook": "Tonight the Moon is gone.",
                 "concept": "Tides, nights and animals change.", "why": "Every 10 s a new consequence.",
                 "visuals": "Empty sky, beached boats, confused owls.", "cost": "~800 credits, $0"}
                for k in range(1, 6)]

    def script(self, idea, episode, notes=""):
        v = len(episode["scripts"]) + 1
        nar = (f"(test script v{v}) Imagine looking up and the Moon is simply gone. " + "Word " * 120).strip()
        return {"title": idea["title"], "narration": nar, "voice_text": nar,
                "plan": ["Hook: the empty sky", "Tides stop", "Payoff"],
                "sources": [{"claim": "Tides", "url": "https://oceanservice.noaa.gov/facts/moon-tide.html"}],
                "words": len(nar.split()), "seconds": 60, "notes_used": notes}
