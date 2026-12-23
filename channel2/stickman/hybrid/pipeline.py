"""Hybrid episode pipeline steps (Stick Happens, 2026-12-14) used by .github/workflows/c2-hybrid-demo.yml.

    python3 pipeline.py storygate <episode dir> <out>   pre-production story gate (text only, BEFORE any voice credit
                                                        or render); exit 0 pass, 1 fail, 75 Claude usage limit
    python3 pipeline.py voiceplan <episode dir>         plan.json for free/voice.py (the narration text)
    python3 pipeline.py finish <episode dir> <out> [EP] build.json, meta.json, episode.json (for gate.py), credits;
                                                        with a studio episode id EP the meta is the PUBLIC one (the
                                                        script's YouTube title/description/hashtags + every CC BY
                                                        asset and SFX credit, automatically)
    python3 pipeline.py send <out>                      the MP4 + gate verdicts PRIVATELY to the owner on Telegram
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "channel2/studio"))


def plan(ep):
    return json.loads((Path(ep) / "shots.json").read_text())


def narration(p):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", p["voice_text"])).strip()


def storygate(ep, out):
    from ai import ClaudeAI, ClaudeLimit
    p, o = plan(ep), Path(out); o.mkdir(parents=True, exist_ok=True)
    caps = {c["at"]: " ".join(x for x in c["cap"] if x) for c in p["caps"]}
    story = {"title": p["title"], "logline": p["logline"], "on_screen_label": p["fiction"],
             "narration": re.split(r"(?<=[.!?])\s+", narration(p)),
             "shots": [f'[from "{s["at"]}"] {s["desc"]}' for s in p["shots"]],
             "captions": [f'[from "{k}"] {v}' for k, v in caps.items()],
             "audio": "narrator uju3wxzG5OhpWcoi3SMy (ElevenLabs v4) at natural speed, expressive; NO music (owner's choice); realistic licensed sound "
                      "effects: " + ", ".join(sorted({x["id"] for x in p.get("sfx", [])}))}
    try:
        v = ClaudeAI(max_turns=20, timeout=900).story_gate(story)
    except ClaudeLimit as e:
        print("Claude usage limit:", e)
        if re.fullmatch(r"ep\d+", os.environ.get("EP", "")):     # a studio production: wait for the reset, then resume
            from claude_run import report_limit
            report_limit("storygate", e.reset, str(e), False)
        sys.exit(75)
    (o / "story_gate.json").write_text(json.dumps(v, indent=1, ensure_ascii=False))
    print(json.dumps(v, indent=1, ensure_ascii=False))
    sys.exit(0 if v["pass"] else 1)


def voiceplan(ep):
    p = plan(ep)
    d, vt = Path(ep) / "direction.json", p["voice_text"]        # the voice director's tags (studio/direct.py), same words only
    if d.exists():
        t = json.loads(d.read_text())["voice_text"]; w = lambda x: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\[[^\]]*\]", " ", x.lower())).split()
        vt = t if w(t) == w(vt) else vt
    (Path(ep) / "plan.json").write_text(json.dumps({"title": p["title"], "voice_text": vt}, indent=1))


def credit_block(out):
    """Attribution for the YouTube description (owner 2026-12-15): every CC BY 3D asset the render touched
    (out/assets_used.json, fetch.py credit_lines) and every licensed sound effect (out/sfx.json). CC0 needs none."""
    sys.path.insert(0, str(ROOT / "channel2/stickman/assets"))
    from fetch import credit_lines
    o = Path(out)
    used = json.loads((o / "assets_used.json").read_text()) if (o / "assets_used.json").exists() else []
    sfx = json.loads((o / "sfx.json").read_text()) if (o / "sfx.json").exists() else {"sfx": {}}
    lines = [f"3D model: {x}" for x in credit_lines(used)]
    lines += [f"Sound: {v['credit']}" for v in sfx["sfx"].values() if v.get("credit")]
    return "\n".join(lines)


def finish(ep, out, eid=None):
    p, o = plan(ep), Path(out)
    sfx = json.loads((o / "sfx.json").read_text()) if (o / "sfx.json").exists() else {"sfx": {}}
    credits = credit_block(out)
    (o / "build.json").write_text(json.dumps({"engine": "hybrid", "episode": Path(ep).name, "overlay_at": None,
                                              "music": None, "sfx": list(sfx["sfx"])}, indent=1))
    (o / "narration.txt").write_text(narration(p))
    if eid:                                        # a studio production: the public metadata
        from produce import episode
        sc = episode(eid)["scripts"][-1]
        desc = (sc.get("youtube_description") or p["logline"]).strip()
        if "fictional" not in desc.lower():
            desc += f" {p.get('fiction', 'A fictional story')}."
        desc += "\n\nNarration: AI voice. Animation: Stick Happens." + (f"\n\nCredits (licensed CC BY / CC0):\n{credits}" if credits else "")
        tags = [h for h in (sc.get("hashtags") or ["#shorts", "#animation", "#story"]) if h.startswith("#")][:8]
        if "#shorts" not in tags:
            tags.insert(0, "#shorts")
        meta = {"title": (sc.get("youtube_title") or p["title"])[:100], "description": desc[:4800], "hashtags": tags}
    else:
        meta = {"title": p["title"][:100],
                "description": f"{p['fiction']}. {p['logline']}\n\nNarration: AI voice. Animation: Stick Happens.\n{credits}",
                "hashtags": ["#shorts", "#animation", "#story"], "private_demo": True}
    (o / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    (o / "episode.json").write_text(json.dumps({"title": p["title"], "notes": [],
                                                "scripts": [{"narration": narration(p), "plan": [s["desc"] for s in p["shots"]]}]}, indent=1))


def send(out):
    from tg import Telegram
    o, t = Path(out), Telegram()
    chat = os.environ.get("STUDIO_ADMIN_ID") or os.environ["TELEGRAM_CHAT_ID"]
    sg = json.loads((o / "story_gate.json").read_text()) if (o / "story_gate.json").exists() else {}
    g = json.loads((o / "gate.json").read_text()) if (o / "gate.json").exists() else {}
    sfx = json.loads((o / "sfx.json").read_text()) if (o / "sfx.json").exists() else {"sfx": {}, "missing": []}
    rep = json.loads((o / "report.json").read_text()) if (o / "report.json").exists() else {}
    cap = (f"🗝️ MINUTE MAYHEM · PRIVATE demo (nothing published)\nThe Snowplough Driver · hybrid, narrated, no music\n"
           f"Story gate: {'PASS' if sg.get('pass') else 'FAIL, overridden by the owner for this demo'} ({sg.get('score', '?')}/100)\n"
           f"Final gate: {'PASS' if g.get('pass') else 'FAIL'} ({g.get('creative_score', '?')}/100, bar {g.get('min_score', 60)})")
    v = o / "video.mp4"
    if v.stat().st_size > 48_000_000:          # Telegram bots can send at most 50 MB: a lighter copy for review only
        import subprocess
        small = o / "video_tg.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-c:v", "libx264", "-preset", "medium", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(small)], check=True)
        v = small
    t.send_file(chat, "video", str(v), cap[:1000])
    probs = g.get("technical_problems", []) + g.get("creative_problems", []) + g.get("fact_problems", [])
    lines = [f"🗝️ Demo details", f"Final gate summary: {g.get('summary') or g.get('error', '?')}"]
    if probs:
        lines.append("Problems the reviewer named:\n- " + "\n- ".join(probs[:8]))
    lines.append("Sound effects (licence checked per file): " + "; ".join(f"{k}: {v['licence']}" for k, v in sfx["sfx"].items())
                 + (f" · not found: {', '.join(sfx['missing'])}" if sfx.get("missing") else ""))
    if rep:
        lines.append(f"Cost: $0 cash · ElevenLabs {rep.get('elevenlabs_credits', '?')} credits · render {rep.get('render_min', '?')} min")
    lines.append("Reply to Claude in your session with what you think. Nothing is uploaded or merged without your approval.")
    t.send(chat, "\n".join(lines)[:3900])


if __name__ == "__main__":
    a = sys.argv[1:]
    {"storygate": lambda: storygate(a[1], a[2]), "voiceplan": lambda: voiceplan(a[1]),
     "finish": lambda: finish(a[1], a[2], a[3] if len(a) > 3 else None), "send": lambda: send(a[1])}[a[0]]()
