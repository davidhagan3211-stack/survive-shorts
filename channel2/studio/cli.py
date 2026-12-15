"""Workflow steps report to the studio through this (state transaction + Telegram message).

    python3 channel2/studio/cli.py progress EP STAGE
    python3 channel2/studio/cli.py video-ready EP --video PATH --meta META.json --credits N
    python3 channel2/studio/cli.py failed EP "why"
    python3 channel2/studio/cli.py limited EP STAGE --reset TS [--resumable]   Claude plan limit: wait, then resume
    python3 channel2/studio/cli.py storyfail EP WHY|FILE   hybrid story gate rejected the story: drafts, nothing spent
    python3 channel2/studio/cli.py nocredits EP "why"    the real ElevenLabs balance is too low: skip, tell the user
    python3 channel2/studio/cli.py balance - BALANCE.json record the ElevenLabs balance (credits.py)
    python3 channel2/studio/cli.py show EP          print the episode record (JSON)
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import tg as tgmod  # noqa: E402
from bot import Studio  # noqa: E402
from store import FileStore, GitStore  # noqa: E402


def studio():
    admin = os.environ.get("STUDIO_ADMIN_ID") or os.environ.get("TELEGRAM_CHAT_ID", "0")
    if os.environ.get("STUDIO_STATE_FILE"):
        store = FileStore(os.environ["STUDIO_STATE_FILE"])
    else:
        store = GitStore(Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "studio-state-cli")
    dispatch = None
    if os.environ.get("GITHUB_TOKEN"):           # workflow steps can start the retry / resume themselves
        import gh
        dispatch = gh.dispatch
    return Studio(store, tgmod.Telegram(), admin, dispatch=dispatch)


def run_url():
    if os.environ.get("GITHUB_RUN_ID"):
        return (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ['GITHUB_REPOSITORY']}"
                f"/actions/runs/{os.environ['GITHUB_RUN_ID']}")
    return None


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("ep")
    ap.add_argument("arg", nargs="?", default="")
    ap.add_argument("--video")
    ap.add_argument("--meta")
    ap.add_argument("--gate")
    ap.add_argument("--reset", type=int, default=0)
    ap.add_argument("--resumable", action="store_true")
    ap.add_argument("--credits", type=int, default=0)
    ap.add_argument("--usd", type=float, default=0.0)
    a = ap.parse_args()
    s = studio()
    if a.cmd == "progress":
        s.progress(a.ep, a.arg, run_url(), os.environ.get("GITHUB_RUN_ID"))
    elif a.cmd == "video-ready":
        meta = json.loads(Path(a.meta).read_text()) if a.meta else {}
        meta.setdefault("duration", duration(a.video))
        meta["telegram_path"] = a.video
        if a.gate:
            meta["gate"] = json.loads(Path(a.gate).read_text()) if Path(a.gate).exists() else {
                "pass": False, "error": "the quality gate wrote no report"}
        s.video_ready(a.ep, meta, a.credits, a.usd)
    elif a.cmd == "failed":
        s.production_failed(a.ep, a.arg, run_url() or "", os.environ.get("GITHUB_RUN_ID", ""))
    elif a.cmd == "storyfail":          # hybrid pre-production story gate: rejected after its bounded rewrites
        why = Path(a.arg).read_text() if a.arg and Path(a.arg).is_file() else a.arg
        s.story_failed(a.ep, why, run_url() or "")
    elif a.cmd == "limited":
        s.claude_limited(a.ep, a.arg, a.reset, os.environ.get("GITHUB_RUN_ID", ""), a.resumable)
    elif a.cmd == "nocredits":
        s.no_credits(a.ep, a.arg)
    elif a.cmd == "balance":
        s.balance(json.loads(Path(a.arg).read_text()))
    elif a.cmd == "notify-fail":
        def clear(st):
            c = s.ch(st)
            c.pop("test_job", None)
            c.pop("pubcheck_job", None)
        s.store.transact(clear, "studio: youtube step failed")
        s.flush([("send", "⚠ " + a.arg, None)])
    elif a.cmd == "upload-failed":
        s.publish_failed(a.ep, a.arg)
    elif a.cmd == "revoice":
        s.revision_blocked(a.ep, a.arg)
    elif a.cmd == "show":
        print(json.dumps(s.ch(s.store.load())["episodes"].get(a.ep), indent=1, ensure_ascii=False))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
