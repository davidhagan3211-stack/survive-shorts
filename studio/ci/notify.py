"""Telegram delivery for the production pipeline (stdlib only). Credentials come from the environment
(TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID = encrypted GitHub secrets); the token is never printed.

python3 studio/ci/notify.py text "message"
python3 studio/ci/notify.py file video|photo|document|audio PATH "caption"
python3 studio/ci/notify.py delivery PRODUCTION_DIR          video + storyboard + QC report + summary
Every message starts with the channel's prefix. Exit 0 even when Telegram is not configured (prints a note).
"""
import json, os, sys, uuid, subprocess, urllib.request, urllib.error
from pathlib import Path

# Channel prefix: Never Solved by default; another channel sets CHANNEL_PREFIX (e.g. the second channel).
PREFIX = os.environ.get("CHANNEL_PREFIX", "🧭 NEVER SOLVED") + "\n"
TOKEN, CHAT = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")


def _post(method, fields, files=None):
    if not TOKEN or not CHAT:
        print(f"(Telegram not configured: {method} skipped)")
        return False
    b = uuid.uuid4().hex
    body = bytearray()
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, p in (files or {}).items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{Path(p).name}"\r\n' \
                f'Content-Type: application/octet-stream\r\n\r\n'.encode() + Path(p).read_bytes() + b"\r\n"
    body += f"--{b}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=bytes(body),
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                ok = json.load(r).get("ok", False)
                print(f"telegram {method}: {'ok' if ok else 'not ok'}")
                return ok
        except urllib.error.HTTPError as e:          # print Telegram's reason, never the URL (it holds the token)
            try:
                desc = json.load(e).get("description", "")
            except Exception:
                desc = ""
            print(f"telegram {method}: HTTP {e.code} {desc}")
            if e.code < 500:
                return False
        except Exception as e:
            print(f"telegram {method}: {type(e).__name__}")
    return False


def text(msg):
    msg = PREFIX + msg
    ok = True
    for i in range(0, len(msg), 4000):
        ok &= _post("sendMessage", {"chat_id": CHAT, "text": msg[i:i + 4000]})
    return ok


def send_file(kind, path, caption=""):
    p = Path(path)
    if kind == "video" and p.stat().st_size > 48 * 2 ** 20:        # bot upload limit is 50 MB
        small = p.with_name(p.stem + "_tg.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-vf", "scale=720:-2", "-c:v", "libx264", "-crf", "27",
                        "-preset", "medium", "-c:a", "aac", "-b:a", "128k", str(small)], check=True)
        p, caption = small, caption + "\n(compressed copy for Telegram; full quality in the GitHub artifact)"
    if kind == "photo" and p.stat().st_size > 9 * 2 ** 20:
        kind = "document"
    method = {"video": "sendVideo", "photo": "sendPhoto", "document": "sendDocument", "audio": "sendAudio"}[kind]
    fields = {"chat_id": CHAT, "caption": (PREFIX + caption)[:1024]}
    if kind == "video":
        fields["supports_streaming"] = "true"
    return _post(method, fields, {kind: str(p)})


def delivery(d):
    d = Path(d)
    meta = json.loads((d / "production.json").read_text()) if (d / "production.json").exists() else {}
    qs = json.loads((d / "qc_summary.json").read_text())["summary"] if (d / "qc_summary.json").exists() else {}
    m = json.loads((d / "metrics.json").read_text()) if (d / "metrics.json").exists() else {}
    v = qs.get("verdicts", {})
    head = (f"🎬 {meta.get('label', 'production')} - {meta.get('quality', '')} render ready\n"
            f"QC: {qs.get('overall', '?')} (scenes PASS {v.get('PASS', '?')} / WARN {v.get('WARN', '?')} / FAIL {v.get('FAIL', '?')})\n"
            f"Render: {m.get('render_wall_min', '?')} min wall, {m.get('runner_minutes', '?')} runner-min, "
            f"failed parts {m.get('failed_parts', '?')}/{m.get('parts', '?')}, refilled frames {m.get('refilled_frames', 0)}\n"
            f"Run: {meta.get('run_url', '')}")
    ok = True
    if (d / "video.mp4").exists():
        ok &= send_file("video", d / "video.mp4", head)
    else:
        ok &= text(head + "\n(no video file)")
    if (d / "storyboard.png").exists():
        ok &= send_file("document", d / "storyboard.png", "Storyboard (real rendered frames)")
    if (d / "QC_REPORT.md").exists():
        ok &= send_file("document", d / "QC_REPORT.md", "Quality-control report (all scenes)")
    if (d / "animatic.mp4").exists():
        ok &= send_file("video", d / "animatic.mp4", "Animatic (skeleton + camera check)")
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "text":
        r = text(sys.argv[2])
    elif cmd == "file":
        r = send_file(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    elif cmd == "delivery":
        r = delivery(sys.argv[2])
    else:
        sys.exit("unknown command")
    sys.exit(0 if r or not TOKEN else 1)
