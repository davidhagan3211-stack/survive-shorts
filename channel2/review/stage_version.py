"""Add an owner-reviewed video as the next version of an episode that is waiting in review, exactly like a production
run would (artifact ref, meta, duration), WITHOUT publishing: it stays in review until the owner replies "post" /
"schedule" in Telegram (youtube.py refuses any upload without that recorded approval, and refuses automatic uploads
without a passed gate). Runs in c2-review-send.yml only.
    python3 channel2/review/stage_version.py EP VIDEO META.json RUN_ID ARTIFACT"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "studio"))
from cli import studio, duration  # noqa: E402

eid, video, meta_p, run_id, artifact = sys.argv[1:6]
s = studio()
meta = json.loads(Path(meta_p).read_text())
meta["duration"] = meta.get("duration") or duration(video)
meta["ref"] = {"run_id": run_id, "artifact": artifact}


def f(st, c, out):
    e = c["episodes"].get(eid)
    if not e or e["status"] not in ("review", "draft") or c.get("active"):
        out.append(("send", f"Staging {eid} skipped: it isn't waiting in review (or a production is running).", None))
        return
    meta["created"] = int(s.clock())
    meta["cost_text"] = "0 ElevenLabs credits, $0.00 (existing take reused)"
    e["videos"].append(meta)
    e["status"] = "review"
    v = len(e["videos"])
    s.event(e, f"video v{v} staged after the owner's manual review (one-off; not published)")
    txt, rows = s.video_msg(e)
    txt = ("👀 Owner-reviewed version, waiting for you (nothing is uploaded until you reply). The automatic 75/100 "
           "gate is unchanged for every other production.\n\n" + txt)
    out.append(("file", "video", video, f"{e['title']} v{v}", None))
    out.append(("send", txt, rows))


s.txn(f, f"studio: {eid} owner-reviewed version staged")
print("staged")
