"""Job 3 of the survive bot: YouTube (PUBLIC, Never Solved) + the cover as the custom thumbnail, log, Telegram.

    python bot/publish.py --video bot_out/video.mp4 --cover bot_out/cover.jpg --idea bot_out/idea.json \
                          --meta free/stories/<name>/meta.json [--no-upload]

Secrets (env): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (survive-shorts' OWN login = Never Solved, not the
Roblox bot's), TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID. It refuses to upload if the login isn't the Never Solved channel.
--no-upload (test runs): logs the idea as a test and sends the run link instead.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tg  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHANNEL = "UCHFDT1uFqnRunOdmbb1Mm6Q"     # Never Solved (bot/youtube_auth.py, 2026-12-01)
YT_PRIVACY = "public"                   # the user's choice: every video goes up public
YT_CATEGORY = "24"                      # Entertainment
YT_MADE_FOR_KIDS = False


def http(url, data=None, headers=None, method=None, timeout=60):
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, dict(r.headers), (json.loads(body) if body.strip()[:1] in (b"{", b"[") else body)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method or ('POST' if data else 'GET')} {url.split('?')[0]} -> HTTP {e.code}: "
                           f"{e.read()[:300]!r}") from None


def youtube(video, cover, meta, idea):
    _, _, tok = http("https://oauth2.googleapis.com/token", {
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    auth = {"Authorization": f"Bearer {tok['access_token']}"}
    _, _, me = http("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers=auth)
    ch = (me.get("items") or [{}])[0]
    if ch.get("id") != CHANNEL:
        raise RuntimeError(f"the YouTube login is {ch.get('snippet', {}).get('title')!r}, not Never Solved: "
                           "run bot/youtube_auth.py again and pick Never Solved")
    title = (meta.get("youtube_title") or idea["title_text"].title()).strip()[:100]
    body = {"snippet": {"title": title,
                        "description": meta.get("youtube_description") or f"{idea['title_text']}\n\n#wouldyousurvive #shorts",
                        "tags": meta.get("youtube_tags", [])[:15], "categoryId": YT_CATEGORY},
            "status": {"privacyStatus": YT_PRIVACY, "selfDeclaredMadeForKids": YT_MADE_FOR_KIDS}}
    size = video.stat().st_size
    _, h, _ = http("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                   json.dumps(body).encode(), {**auth, "Content-Type": "application/json; charset=UTF-8",
                                               "X-Upload-Content-Type": "video/mp4",
                                               "X-Upload-Content-Length": str(size)})
    upload_url = h.get("Location") or h.get("location")
    _, _, res = http(upload_url, video.read_bytes(), {**auth, "Content-Type": "video/mp4"}, "PUT", timeout=900)
    thumb = "no cover.jpg, so YouTube picks the thumbnail"
    if cover.exists():
        try:
            http(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={res['id']}&uploadType=media",
                 cover.read_bytes(), {**auth, "Content-Type": "image/jpeg"}, "POST", timeout=120)
            thumb = "custom thumbnail set (the cover)"
        except RuntimeError as e:
            thumb = ("thumbnail NOT set: the channel needs phone verification (youtube.com/verify)" if "403" in str(e)
                     else "thumbnail NOT set: " + str(e)[:150])
    return f"https://youtube.com/shorts/{res['id']}", thumb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--cover", required=True)
    ap.add_argument("--idea", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--no-upload", action="store_true")
    a = ap.parse_args()
    video, cover = Path(a.video), Path(a.cover)
    idea = json.loads(Path(a.idea).read_text())
    meta = json.loads(Path(a.meta).read_text()) if Path(a.meta).exists() else {}
    plan_p = ROOT / "free" / "stories" / idea["name"] / "plan.json"
    plan = json.loads(plan_p.read_text()) if plan_p.exists() else {}
    hero = plan.get("hero_name") or idea.get("hero", "")
    first = plan.get("voice_text", "")
    run = f"{os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/" \
          f"{os.environ.get('GITHUB_RUN_ID', '')}"
    title = plan.get("title_text") or idea["title_text"]
    ok = True
    if a.no_upload:
        links, msg = "test run, not uploaded", f"🧪 Test video \"{title}\" is done (NOT uploaded).\nDownload it: {run}"
    else:
        try:
            url, thumb = youtube(video, cover, meta, idea)
            links = url
            msg = f"🎉 \"{title}\" is up on Never Solved (public)!\n▶️ {url}\n🖼️ {thumb}\n\nThe file is in the run for 3 days: {run}"
        except Exception as e:  # noqa: BLE001
            ok, links = False, "upload failed"
            msg = f"❌ YouTube upload failed: {str(e)[:300]}\nThe video is in the run for 3 days: {run}"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    plain = re.sub(r"\[[^\]]*\]\s*", "", first)
    with (ROOT / "used_ideas.txt").open("a") as f:
        f.write(f"{stamp} | {idea['name']} | {title} | hero={hero} | biome={plan.get('biome', idea.get('biome'))} | "
                f"{plain[:110]} ... {plain[-70:]} | trick: {str(idea.get('trick', '-'))[:90]} | {links}\n")
    tg.send(msg)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
