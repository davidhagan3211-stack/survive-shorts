"""YouTube Data API v3 + YouTube Analytics API for the studio (stdlib only; official APIs and OAuth only).

Credentials (GitHub secrets, never printed): <PREFIX>_CLIENT_ID, <PREFIX>_CLIENT_SECRET, <PREFIX>_REFRESH_TOKEN with
PREFIX from channels.json (Channel 2: C2_YT). Every call first checks that the login's channel is exactly the
channel_id confirmed in channels.json; it refuses otherwise (and while channel_id is not set).

    python3 channel2/studio/youtube.py whoami                  which channel the login belongs to
    python3 channel2/studio/youtube.py publish EP V ACTION [T]  ACTION: private | publish | schedule | unschedule
    python3 channel2/studio/youtube.py test-private FILE       private test upload (asks nothing public)
    python3 channel2/studio/youtube.py analytics EP LABEL       (EP '-' = every studio upload, label 'now')
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
CFG = json.loads((HERE / "channels.json").read_text())


class YTError(Exception):
    pass


def http(url, data=None, headers=None, method=None, timeout=120):
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, dict(r.headers), (json.loads(body) if body.strip()[:1] in (b"{", b"[") else body)
    except urllib.error.HTTPError as e:
        raise YTError(f"{url.split('?')[0].split('/')[-1]}: HTTP {e.code} {e.read()[:400]!r}") from None


class YouTube:
    def __init__(self, channel="c2"):
        self.cfg = CFG["channels"][channel]["youtube"]
        pre = self.cfg["secret_prefix"]
        self.cid, self.csec, self.rt = (os.environ.get(f"{pre}_{k}", "") for k in
                                        ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"))
        if not (self.cid and self.csec and self.rt):
            raise YTError(f"YouTube is not connected yet ({pre}_* secrets missing)")
        _, _, tok = http("https://oauth2.googleapis.com/token", {"client_id": self.cid, "client_secret": self.csec,
                                                                 "refresh_token": self.rt,
                                                                 "grant_type": "refresh_token"})
        self.auth = {"Authorization": f"Bearer {tok['access_token']}"}

    def whoami(self):
        _, _, me = http("https://www.googleapis.com/youtube/v3/channels?part=snippet,status&mine=true",
                        headers=self.auth)
        it = (me.get("items") or [None])[0]
        if not it:
            raise YTError("this login has no YouTube channel")
        return {"id": it["id"], "title": it["snippet"]["title"],
                "long_uploads": it.get("status", {}).get("longUploadsStatus")}

    def guard(self):
        want = self.cfg.get("channel_id")
        me = self.whoami()
        if not want:
            raise YTError(f"channel_id is not confirmed in channels.json yet (the login is '{me['title']}' {me['id']})")
        if me["id"] != want:
            raise YTError(f"login is channel {me['id']}, expected {want}: refusing to upload")
        return me

    def find_by_tag(self, tag):
        """Duplicate prevention: our uploads carry a private tag 'studio:<sha>' in the description footer key."""
        _, _, ch = http("https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
                        headers=self.auth)
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        _, _, pl = http(f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50"
                        f"&playlistId={uploads}", headers=self.auth)
        for it in pl.get("items", []):
            if tag in it["snippet"].get("description", ""):
                return it["snippet"]["resourceId"]["videoId"]
        return None

    def upload(self, path, title, description, tags, privacy, publish_at=None, progress=print):
        body = {"snippet": {"title": title[:100], "description": description[:5000], "tags": tags[:30],
                            "categoryId": self.cfg["category_id"]},
                "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": self.cfg["made_for_kids"],
                           "containsSyntheticMedia": self.cfg["contains_synthetic_media"]}}
        if publish_at:
            body["status"]["privacyStatus"] = "private"          # YouTube makes it public at publishAt
            body["status"]["publishAt"] = datetime.fromtimestamp(publish_at, timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ")
        size = os.path.getsize(path)
        _, hdr, _ = http("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable"
                         "&part=snippet,status", data=json.dumps(body).encode(), method="POST",
                         headers=dict(self.auth, **{"Content-Type": "application/json; charset=UTF-8",
                                                    "X-Upload-Content-Length": str(size),
                                                    "X-Upload-Content-Type": "video/mp4"}))
        loc = hdr.get("Location") or hdr.get("location")
        data = Path(path).read_bytes()
        sent, chunk = 0, 8 * 2 ** 20
        for attempt in range(40):
            end = min(sent + chunk, size)
            req = urllib.request.Request(loc, data=data[sent:end], method="PUT",
                                         headers=dict(self.auth, **{"Content-Range": f"bytes {sent}-{end - 1}/{size}"}))
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return json.load(r)["id"]                     # 200/201 = done
            except urllib.error.HTTPError as e:
                if e.code == 308:                                 # resume incomplete: continue after the range
                    rng = e.headers.get("Range")
                    sent = int(rng.split("-")[1]) + 1 if rng else 0
                    progress(f"uploaded {sent * 100 // size}%")
                    continue
                if e.code >= 500:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise YTError(f"upload: HTTP {e.code} {e.read()[:300]!r}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(5 * (attempt + 1))                     # ask where to resume
                st = urllib.request.Request(loc, method="PUT", data=b"",
                                            headers=dict(self.auth, **{"Content-Range": f"bytes */{size}"}))
                try:
                    urllib.request.urlopen(st, timeout=60)
                except urllib.error.HTTPError as e:
                    rng = e.headers.get("Range")
                    sent = int(rng.split("-")[1]) + 1 if rng else 0
        raise YTError("upload did not finish after retries")

    def status(self, vid):
        _, _, r = http(f"https://www.googleapis.com/youtube/v3/videos?part=status,processingDetails&id={vid}",
                       headers=self.auth)
        it = (r.get("items") or [{}])[0]
        return {"upload": it.get("status", {}).get("uploadStatus"), "privacy": it.get("status", {}).get(
            "privacyStatus"), "rejection": it.get("status", {}).get("rejectionReason"),
            "processing": it.get("processingDetails", {}).get("processingStatus")}

    def set_status(self, vid, privacy, publish_at=None):
        st = {"privacyStatus": privacy, "selfDeclaredMadeForKids": self.cfg["made_for_kids"],
              "containsSyntheticMedia": self.cfg["contains_synthetic_media"]}
        if publish_at:
            st["publishAt"] = datetime.fromtimestamp(publish_at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        http("https://www.googleapis.com/youtube/v3/videos?part=status", method="PUT",
             data=json.dumps({"id": vid, "status": st}).encode(),
             headers=dict(self.auth, **{"Content-Type": "application/json"}))

    def stats(self, vid, published_at):
        """Only numbers the APIs return; anything missing is listed as unavailable, never guessed."""
        out, missing = {}, []
        _, _, r = http(f"https://www.googleapis.com/youtube/v3/videos?part=statistics&id={vid}", headers=self.auth)
        s = (r.get("items") or [{}])[0].get("statistics", {})
        for k in ("viewCount", "likeCount", "commentCount"):
            if k in s:
                out[{"viewCount": "views", "likeCount": "likes", "commentCount": "comments"}[k]] = int(s[k])
        start = datetime.fromtimestamp(published_at, timezone.utc).strftime("%Y-%m-%d")
        end = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
        try:
            _, _, a = http("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode({
                "ids": "channel==MINE", "startDate": start, "endDate": end, "filters": f"video=={vid}",
                "metrics": "subscribersGained,estimatedMinutesWatched,averageViewDuration,averageViewPercentage"}),
                headers=self.auth)
            if a.get("rows"):
                for h, v in zip(a["columnHeaders"], a["rows"][0]):
                    out[h["name"]] = round(v, 1) if isinstance(v, float) else v
            else:
                missing.append("watch-time metrics (YouTube Analytics has no rows yet; it lags 1-3 days)")
        except YTError as e:
            missing.append(f"watch-time metrics ({str(e)[:80]})")
        missing.append("audience retention curve (Analytics API: audienceWatchRatio needs a per-video report; "
                       "see YouTube Studio)") if "averageViewPercentage" not in out else None
        if missing:
            out["unavailable"] = missing
        return out


def main():
    from cli import studio
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "whoami":
        me = YouTube().whoami()
        print(f"login channel: {me['title']} ({me['id']})")
        return
    s = studio()
    if cmd == "test-private":
        yt = YouTube()
        me = yt.guard()
        vid = yt.upload(args[0], "Studio test upload (private, safe to delete)",
                        "Private test of the Telegram studio's upload path.", ["test"], "private")
        st = yt.status(vid)
        s.flush([("send", f"🔒 Private TEST upload OK on {me['title']} ({me['id']}): https://youtu.be/{vid}\n"
                          f"YouTube status: {st}. Delete it in YouTube Studio whenever you like.", None)])

        def ok(stt):
            s.ch(stt)["private_test_ok"] = True
        s.store.transact(ok, "studio: private test ok")
        return
    if cmd == "publish":
        eid, v, action = args[0], int(args[1]), args[2]
        publish_at = int(args[3]) if len(args) > 3 and args[3] else None
        e = s.ch(s.store.load())["episodes"][eid]
        vid_meta = e["videos"][v - 1]
        try:
            if vid_meta.get("mock") or "cruise_overboard" in vid_meta.get("ref", {}).get("repo_path", ""):
                raise YTError("this is a TEST-MODE video (the cruise video you publish yourself): upload blocked")
            yt = YouTube()
            yt.guard()
            if action == "unschedule":
                if e["youtube"].get("video_id"):
                    yt.set_status(e["youtube"]["video_id"], "private")
                return
            approvals = [a for a in e["approvals"] if a["version"] == v and a["kind"] in ("publish", "schedule")]
            if not approvals:
                raise YTError(f"no approval recorded for v{v}: refusing")
            if action in ("publish", "schedule") and not s.setting(s.ch(s.store.load()), "public_allowed"):
                raise YTError("public publishing through the API is switched off (/settings)")
            path = Path(os.environ.get("VIDEO_FILE", ""))
            sha = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
            tag = f"studio:{eid}:v{v}:{sha}"
            existing = e["youtube"].get("video_id") if e["youtube"].get("sha") == sha else None
            yt_ = yt
            existing = existing or yt_.find_by_tag(tag)
            desc = (vid_meta.get("description", "") + "\n\n" + " ".join(vid_meta.get("hashtags", [])) +
                    f"\n\n[{tag}]").strip()
            privacy = "public" if action == "publish" else "private"
            if existing:                                  # duplicate press / retry: never upload twice
                vid = existing
                yt.set_status(vid, privacy if action != "schedule" else "private",
                              publish_at if action == "schedule" else None)
            else:
                vid = yt.upload(str(path), vid_meta.get("title", e["title"]), desc, vid_meta.get("hashtags", []),
                                privacy, publish_at if action == "schedule" else None)

            def rec(stt):
                s.ch(stt)["episodes"][eid]["youtube"]["sha"] = sha
            s.store.transact(rec, "studio: upload sha")
            for _ in range(30):                           # processing status (up to ~5 min)
                st = yt.status(vid)
                if st["upload"] in ("processed", "rejected", "failed"):
                    break
                time.sleep(10)
            note = f"YouTube: upload {st['upload']}, processing {st['processing']}, privacy {st['privacy']}"
            if st["upload"] in ("rejected", "failed"):
                raise YTError(f"YouTube {st['upload']} the video: {st['rejection']}")
            real_priv = st["privacy"] or privacy
            if action == "publish" and real_priv != "public":
                note += ("\n⚠ YouTube kept it PRIVATE: the Google API project is probably unaudited (API uploads "
                         "are locked to private until Google's audit). Publish it in YouTube Studio.")
            s.published(eid, vid, real_priv, publish_at if action == "schedule" else None, note)
        except Exception as ex:
            s.publish_failed(eid, f"{type(ex).__name__}: {ex}")
            raise
        return
    if cmd == "analytics":
        eid, label = args[0], args[1]
        yt = YouTube()
        yt.guard()
        c = s.ch(s.store.load())
        eps = [c["episodes"][eid]] if eid != "-" else [e for e in c["episodes"].values()
                                                        if e.get("youtube", {}).get("video_id")]
        if not eps:
            s.flush([("send", "No studio uploads to report on yet.", None)])
        for e in eps:
            pub = e["youtube"].get("published_at") or e["youtube"].get("uploaded_at")
            stats = yt.stats(e["youtube"]["video_id"], pub)
            if label == "now":
                from bot import fmt_stats
                s.flush([("send", f"📊 {e['title']}: {fmt_stats(stats)}", None)])
            else:
                s.analytics_report(e["id"], label, stats)
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
