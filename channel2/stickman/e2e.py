"""Stage 4 private end-to-end stickman run (no studio state, no YouTube):  python3 channel2/stickman/e2e.py STEP OUT_DIR
  plan  -> 5 ideas (prompts/ideas_stickman.md) -> the top score (the bot's no-reply rule) -> beat sheet -> OUT/episode.json
  send  -> the finished MP4 + a summary (gate score, timings, Claude usage) PRIVATELY to the owner's studio chat.
The same prompts, validators and Claude runner as the studio's real productions."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "channel2/studio"))
import ai  # noqa: E402

step, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((ROOT / "channel2/studio/channels.json").read_text())["channels"]["c2"]
if step == "plan":
    assert ai.engine(cfg) == "stickman", "channels.json c2.engine must be stickman"
    t0 = time.time()
    claude = ai.ClaudeAI(max_turns=12, timeout=1200)
    claude.RESEARCH_TOOLS = "Read"                        # LIBRARY.md only: no web research for fiction
    ideas = claude.ideas({"episodes": {}, "ideas": {}}, cfg, note="the first episode of the new series in the approved simple style: introduce Sam and "
                         "one or two of Lou, Mia, Gus in a relatable situation with a strong visual punchline")
    top = max(ideas, key=lambda i: i["score"])
    ep = {"id": "e2e", "title": top["title"], "idea": top, "scripts": [], "notes": []}
    s = claude.script(top, ep)
    ep["scripts"].append(s)
    ep["slug"] = "e2e_" + "_".join(w for w in "".join(ch if ch.isalnum() else " " for ch in top["title"].lower()).split()[:4])
    (out / "ideas.json").write_text(json.dumps(ideas, indent=1, ensure_ascii=False))
    (out / "episode.json").write_text(json.dumps(ep, indent=1, ensure_ascii=False))
    (out / "plan_seconds.txt").write_text(str(round(time.time() - t0)))
    print(ep["slug"])
elif step == "fixnotes":                      # gate failed: the studio's one shot-level correction (same as production)
    g = json.loads((out / "gate.json").read_text())
    ep = json.loads(Path(os.environ["VERIFY_EPISODE"]).read_text())
    ep["revision"] = {"notes": (g.get("fix_notes") or "") + " Problems found: " + "; ".join(g.get("creative_problems") or []) +
                      "; ".join(g.get("technical_problems") or [])}
    Path(os.environ["VERIFY_EPISODE"]).write_text(json.dumps(ep, indent=1, ensure_ascii=False))
    print("fix")
elif step == "send":
    from tg import Telegram
    g = json.loads((out / "gate.json").read_text())
    rep = json.loads((out / "report.json").read_text())
    ep = json.loads((out / "episode.json").read_text())
    cap = (f"🗝️ CHANNEL 2 · PRIVATE stickman demo for your review (nothing uploaded)\n\"{ep['title']}\"\n"
           + ("(after the automatic shot-level correction)\n" if ep.get("revision") else "") +
           f"Gate: {'PASS' if g.get('pass') else 'FAIL'} · creative {g.get('creative_score', '?')}/100 (threshold "
           f"{g.get('min_score', 75)})\nClaude {rep['claude_eq']} eq · render {rep['render_s']} s · total "
           f"{rep['total_min']} min · $0 · 0 ElevenLabs credits")
    chat = os.environ.get("STUDIO_ADMIN_ID") or os.environ["TELEGRAM_CHAT_ID"]
    tg = Telegram()
    tg.send_file(chat, "video", str(out / "video.mp4"), cap)
    notes = (g.get("summary") or "") + "\nProblems: " + "; ".join((g.get("creative_problems") or [])[:6])
    tg.send(chat, "🗝️ CHANNEL 2 · Gate review: " + notes[:3500])
    print("sent")
