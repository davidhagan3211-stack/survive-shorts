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
        body = e.read().decode("utf-8", "replace")
        raise YTError(f"{method or ('POST' if data else 'GET')} {url.split('?')[0]}: HTTP {e.code} {body}") from None


class YouTube:
    def __init__(self, channel="c2", vault=None, access_token=None):
        """Login, newest first: an access token (just after an iPhone sign-in), the sealed iPhone login from the
        studio state (`vault`, Web client <PREFIX>_WEB_*), or the Chromebook login (<PREFIX>_* secrets)."""
        self.cfg = CFG["channels"][channel]["youtube"]
        pre = self.cfg["secret_prefix"]
        if access_token:
            self.auth = {"Authorization": f"Bearer {access_token}"}
            return
        if vault:
            import webauth
            self.cid, self.csec = (os.environ.get(f"{pre}_WEB_{k}", "") for k in ("CLIENT_ID", "CLIENT_SECRET"))
            if not (self.cid and self.csec):
                raise YTError(f"the iPhone login needs the {pre}_WEB_CLIENT_ID / _SECRET secrets in this workflow")
            if vault.get("client_id") != self.cid:
                raise YTError("the stored login belongs to a different Google client: /settings -> Connect YouTube")
            try:
                self.rt = webauth.unseal(vault)
            except webauth.AuthError as e:
                raise YTError(str(e)) from None
        else:
            self.cid, self.csec, self.rt = (os.environ.get(f"{pre}_{k}", "") for k in
                                            ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"))
        if not (self.cid and self.csec and self.rt):
            raise YTError("YouTube is not connected yet: /settings -> 📱 Connect YouTube")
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

    def guard(self, confirmed=None):
        """The login must be exactly the channel the user confirmed in Telegram, never a forbidden one."""
        want = (confirmed or {}).get("id") or self.cfg.get("channel_id")
        me = self.whoami()
        if me["id"] in self.cfg.get("forbidden_channel_ids", []):
            raise YTError(f"the login is {me['title']} ({me['id']}), which this studio must never use")
        if not want:
            raise YTError(f"the channel is not confirmed yet (the login is '{me['title']}' {me['id']}); "
                          f"/settings -> Check YouTube connection")
        if me["id"] != want:
            raise YTError(f"login is channel {me['id']}, expected {want}: refusing to upload")
        return me

    def analytics_ok(self):
        try:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            http("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(
                {"ids": "channel==MINE", "startDate": today, "endDate": today, "metrics": "views"}), headers=self.auth)
            return "ok"
        except YTError as e:
            msg = str(e)
            if "accessNotConfigured" in msg or "has not been used" in msg or "disabled" in msg:
                return "NOT ENABLED: enable 'YouTube Analytics API' in the Google Cloud project"
            if "insufficient" in msg.lower() or "403" in msg:
                return "no permission (connect again and tick the Analytics box)"
            return f"error ({msg[:80]})"

    def find_by_tag(self, tag):
        """Duplicate prevention: every studio upload carries a hidden video tag (viewers don't see tags) naming the
        episode, version and file hash; before uploading we look for it among the channel's last 50 uploads."""
        _, _, ch = http("https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
                        headers=self.auth)
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        _, _, pl = http(f"https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50"
                        f"&playlistId={uploads}", headers=self.auth)
        ids = [it["contentDetails"]["videoId"] for it in pl.get("items", [])]
        if not ids:
            return None
        _, _, vs = http("https://www.googleapis.com/youtube/v3/videos?part=snippet&id=" + ",".join(ids),
                        headers=self.auth)
        for v in vs.get("items", []):
            if tag in v["snippet"].get("tags", []):
                return v["id"]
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
        if "averageViewPercentage" in out:            # the retention curve (user, 2026-12-09), pure code
            try:
                _, _, c = http("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode({
                    "ids": "channel==MINE", "startDate": start, "endDate": end, "filters": f"video=={vid}",
                    "dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio"}), headers=self.auth)
                out.update(curve_summary([(r[0], r[1]) for r in c.get("rows") or []], out))
            except YTError as e:
                missing.append(f"retention curve ({str(e)[:80]})")
        missing.append("swiped away vs stayed to watch (YouTube Studio only; not in the API)")
        if missing:
            out["unavailable"] = missing
        return out


def curve_summary(cur, out):
    """Deterministic numbers from the retention curve. audienceWatchRatio counts every play of each moment, replays
    included, so on Shorts it starts above 1: watchRatio3s is NOT the swipe-away rate, completion is the mean over
    the last 10 % (about the share reaching the end), rewatchEst is an ESTIMATE (opening plays above 1 per view plus
    any average view over 100 %); biggestDropS = where the most viewers left beyond the steady drain."""
    cur = sorted((float(x), float(y)) for x, y in cur)
    if len(cur) < 10:
        return {}
    pct, dur_s = out.get("averageViewPercentage"), out.get("averageViewDuration")
    dur = dur_s / (pct / 100) if pct and dur_s else 60.0
    at = lambda x: min(cur, key=lambda p: abs(p[0] - x))[1]
    tail = [y for x, y in cur if x >= 0.9]
    drops = [((cur[k - 1][1] - cur[k][1]) / cur[k - 1][1], cur[k][0]) for k in range(1, len(cur))
             if cur[k - 1][1] > 0 and 0.02 < cur[k][0] <= 0.97]
    med = sorted(d for d, _ in drops)[len(drops) // 2] if drops else 0
    big = max(drops, default=(0, 0))
    return {"watchRatio3s": round(at(3 / dur), 2), "completion": round(sum(tail) / len(tail), 3),
            "rewatchEst": round(max(0.0, cur[0][1] - 1) + max(0.0, (pct or 0) / 100 - 1), 2),
            **({"biggestDropS": round(big[1] * dur, 1)} if big[0] - med > 0.005 else {})}


def main():
    from cli import studio
    cmd, args = sys.argv[1], sys.argv[2:]
    s = studio()
    if cmd == "whoami":
        try:
            yt = YouTube(vault=s.ch(s.store.load()).get("youtube_vault"))
            me = yt.whoami()
        except YTError as e:
            s.flush([("send", f"⚠ YouTube login check failed: {e}\n/settings -> 📱 Connect YouTube to sign in "
                              f"(again).", None)])
            raise
        me["analytics"] = yt.analytics_ok()
        print(f"login channel: {me['title']} ({me['id']}), analytics: {me['analytics']}")
        s.youtube_checked(me)
        return
    if cmd == "diagnose":                                # read-only (+ a no-op that keeps the video private)
        c = s.ch(s.store.load())
        yt = YouTube(vault=c.get("youtube_vault"))
        me = yt.guard(c.get("youtube_channel"))
        tok = yt.auth["Authorization"].split()[1]
        _, _, info = http("https://oauth2.googleapis.com/tokeninfo?access_token=" + tok)
        proj = lambda cid: (cid or "?").split("-")[0]
        print(f"login: {me['title']} {me['id']}; scopes: {info.get('scope')}")
        print(f"Google project number of the Minute Mayhem client: {proj(info.get('aud'))}")
        print(f"Google project number of the Never Solved client:   {proj(os.environ.get('YT_CLIENT_ID'))}")
        vid = args[0] if args else c.get("test_video_id")
        _, _, v = http(f"https://www.googleapis.com/youtube/v3/videos?part=id,snippet,status,processingDetails,"
                       f"contentDetails&id={vid}", headers=yt.auth)
        print("videos.list:", json.dumps(v, indent=1))
        items = v.get("items") or []
        if items:
            print(f"belongs to MinuteMayhemTV: {items[0]['snippet']['channelId'] == me['id']}")
        _, _, ch = http("https://www.googleapis.com/youtube/v3/channels?part=contentDetails,status&mine=true",
                        headers=yt.auth)
        print("channel status:", json.dumps(ch["items"][0].get("status"), indent=1))
        up = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        _, _, pl = http(f"https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails,status"
                        f"&maxResults=50&playlistId={up}", headers=yt.auth)
        print("uploads playlist:", json.dumps(pl.get("items"), indent=1))
        for name, st in (("no-op update (private, all status fields)", {
                              "privacyStatus": "private", "selfDeclaredMadeForKids": yt.cfg["made_for_kids"],
                              "containsSyntheticMedia": yt.cfg["contains_synthetic_media"]}),
                         ("no-op update (private, privacyStatus only)", {"privacyStatus": "private"})):
            try:
                _, _, r = http("https://www.googleapis.com/youtube/v3/videos?part=status", method="PUT",
                               data=json.dumps({"id": vid, "status": st}).encode(),
                               headers=dict(yt.auth, **{"Content-Type": "application/json"}))
                print(f"{name}: OK -> {json.dumps(r.get('status'))}")
            except YTError as e:
                print(f"{name}: FAILED -> {e}")
        return
    if cmd == "verify":                                  # silent pre-flight: no upload, no Telegram message
        c = s.ch(s.store.load())
        vault = c.get("youtube_vault")
        print(f"stored login: {'iPhone (sealed)' if vault else 'C2_YT_* secrets'}")
        yt = YouTube(vault=vault)
        print("refresh token -> access token: ok")
        me = yt.guard(c.get("youtube_channel"))
        print(f"channel guard: ok ({me['title']} {me['id']}, long uploads: {me['long_uploads']})")
        _, _, info = http("https://oauth2.googleapis.com/tokeninfo?access_token=" +
                          yt.auth["Authorization"].split()[1])
        scopes = sorted(x.rsplit("/", 1)[1] for x in info.get("scope", "").split())
        print(f"granted scopes: {', '.join(scopes)}")
        if "youtube.upload" not in scopes and "youtube" not in scopes:
            raise YTError("the login has no upload permission")
        print(f"analytics: {yt.analytics_ok()}")
        print(f"test card: {os.path.getsize('test.mp4')} bytes" if os.path.exists("test.mp4") else "test card: missing")
        print("VERIFY OK")
        return
    if cmd == "test-private":
        c = s.ch(s.store.load())
        if c.get("private_test_ok"):
            print("private test already passed: no second upload")
            return
        yt = YouTube(vault=s.ch(s.store.load()).get("youtube_vault"))
        me = yt.guard(c.get("youtube_channel"))
        vid = c.get("test_video_id") or yt.find_by_tag("studio-private-test")
        if not vid:
            vid = yt.upload(args[0], "Studio test upload (private, safe to delete)",
                            "Private test of the Minute Mayhem Telegram studio's upload path.",
                            ["studio-private-test"], "private")
        for _ in range(30):
            st = yt.status(vid)
            if st["upload"] in ("processed", "rejected", "failed"):
                break
            time.sleep(10)
        ok = st["upload"] == "processed" and st["privacy"] == "private"

        def rec(stt):
            cc = s.ch(stt)
            cc["test_video_id"] = vid
            cc["private_test_ok"] = ok
            cc.pop("test_job", None)
        s.store.transact(rec, "studio: private test")
        s.flush([("send", (f"🔒 Private test upload {'PASSED' if ok else 'did not pass'} on {me['title']} "
                           f"({me['id']}): https://youtu.be/{vid}\nYouTube: upload {st['upload']}, processing "
                           f"{st['processing']}, privacy {st['privacy']}." +
                           ("\nNext (optional): /settings -> Check public permission." if ok else "")), None)])
        return
    if cmd == "check-public":
        # Visibility test, the way the working Roblox / Never Solved bots publish: the privacy is set IN the upload
        # (videos.insert), never by changing an older video. Uploads a NEW 4-second card as UNLISTED (link-only,
        # never listed or searchable), reads back what YouTube recorded, then sets the card to private.
        c = s.ch(s.store.load())
        yt = YouTube(vault=c.get("youtube_vault"))
        me = yt.guard(c.get("youtube_channel"))
        tag = "studio-unlisted-test"
        lines, result, vid = [], "failed", None
        try:
            vid = yt.find_by_tag(tag)                       # a repeated press reuses the card, never a 2nd upload
            if vid:
                lines.append(f"reusing the earlier unlisted test card {vid}")
            else:
                vid = yt.upload(args[0], "Studio visibility test (unlisted, safe to delete)",
                                "Unlisted test of the Minute Mayhem Telegram studio's publishing path.", [tag],
                                "unlisted")
            for _ in range(30):
                st = yt.status(vid)
                if st["upload"] in ("processed", "rejected", "failed"):
                    break
                time.sleep(10)
            lines.append(f"YouTube recorded: upload {st['upload']}, processing {st['processing']}, privacy "
                         f"{st['privacy']}" + (f", rejection {st['rejection']}" if st["rejection"] else ""))
            if st["privacy"] == "unlisted" and st["upload"] == "processed":
                result = "ok"
        except YTError as e:
            print(f"visibility test failed: {e}")
            lines.append(f"YouTube answered: {str(e)[:900]}")
        if vid:
            try:                                            # tidy up: the card goes private afterwards
                yt.set_status(vid, "private")
                lines.append(f"then set back to private: {yt.status(vid)['privacy']}")
            except YTError as e:
                print(f"set private failed: {e}")
                lines.append(f"setting it back to private failed: {str(e)[:400]}")
        print("\n".join(lines))

        def rec(stt):
            cc = s.ch(stt)
            cc["public_check"] = result
            cc["unlisted_test_video_id"] = vid
            cc.pop("pubcheck_job", None)
        s.store.transact(rec, "studio: public check")
        head = (f"✅ Visibility test PASSED on {me['title']}: an unlisted upload was accepted and kept unlisted by "
                f"YouTube (https://youtu.be/{vid}). Public publishing can now be switched on in /settings; it stays "
                f"OFF until you press it." if result == "ok" else
                f"⚠ Visibility test did not pass on {me['title']}. Nothing was published.")
        s.flush([("send", head + "\n" + "\n".join(lines), None)])
        return
    if cmd == "publish":
        eid, v, action = args[0], int(args[1]), args[2]
        publish_at = int(args[3]) if len(args) > 3 and args[3] else None
        e = s.ch(s.store.load())["episodes"][eid]
        vid_meta = e["videos"][v - 1]
        try:
            if vid_meta.get("mock") or "cruise_overboard" in vid_meta.get("ref", {}).get("repo_path", ""):
                raise YTError("this is a TEST-MODE video (the cruise video you publish yourself): upload blocked")
            yt = YouTube(vault=s.ch(s.store.load()).get("youtube_vault"))
            yt.guard(s.ch(s.store.load()).get("youtube_channel"))
            if action == "unschedule":
                if e["youtube"].get("video_id"):
                    yt.set_status(e["youtube"]["video_id"], "private")
                return
            approvals = [a for a in e["approvals"] if a["version"] == v and a["kind"] in ("publish", "schedule")]
            if not approvals:
                raise YTError(f"no approval recorded for v{v}: refusing")
            if approvals[-1].get("auto") and not (vid_meta.get("gate") or {}).get("pass"):
                raise YTError(f"automatic upload refused: v{v} has no passed quality gate")
            if action in ("publish", "schedule") and not s.setting(s.ch(s.store.load()), "public_allowed"):
                raise YTError("public publishing through the API is switched off (/settings)")
            path = Path(os.environ.get("VIDEO_FILE", ""))
            sha = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
            tag = f"studio-{eid}-v{v}-{sha}"
            existing = e["youtube"].get("video_id") if e["youtube"].get("sha") == sha else None
            existing = existing or yt.find_by_tag(tag)
            desc = (vid_meta.get("description", "") + "\n\n" + " ".join(vid_meta.get("hashtags", []))).strip()
            privacy = "public" if action == "publish" else "private"
            if existing:                                  # duplicate press / retry: never upload twice
                vid = existing
                yt.set_status(vid, privacy if action != "schedule" else "private",
                              publish_at if action == "schedule" else None)
            else:
                tags = [h.lstrip("#") for h in vid_meta.get("hashtags", [])] + [tag]
                vid = yt.upload(str(path), vid_meta.get("title", e["title"]), desc, tags,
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
                note += (f"\n⚠ We asked for public, but YouTube reports '{real_priv}'"
                         f"{' (rejection: ' + st['rejection'] + ')' if st.get('rejection') else ''}. "
                         f"Check it in YouTube Studio.")
            s.published(eid, vid, real_priv, publish_at if action == "schedule" else None, note,
                        video_path=str(path) if path.is_file() and path.stat().st_size < 49 * 2 ** 20 else None)
        except Exception as ex:
            s.publish_failed(eid, f"{type(ex).__name__}: {ex}")
            raise
        return
    if cmd == "analytics":
        eid, label = args[0], args[1]
        yt = YouTube(vault=s.ch(s.store.load()).get("youtube_vault"))
        c = s.ch(s.store.load())
        yt.guard(c.get("youtube_channel"))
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
