"""Offline tests of youtube.py against a simulated YouTube API (no network, no upload):
python3 channel2/studio/test_youtube.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
os.environ.update(C2_YT_CLIENT_ID="x", C2_YT_CLIENT_SECRET="y", C2_YT_REFRESH_TOKEN="z")
import youtube as Y  # noqa: E402


class FakeYT:
    def __init__(self, chan=("UCmm", "Minute Mayhem"), locked=False):
        self.chan, self.locked, self.videos, self.uploads = chan, locked, {}, 0

    def http(self, url, data=None, headers=None, method=None, timeout=120):
        if "oauth2" in url:
            return 200, {}, {"access_token": "t"}
        if "channels?part=snippet" in url:
            return 200, {}, {"items": [{"id": self.chan[0], "snippet": {"title": self.chan[1]}}]}
        if "channels?part=contentDetails" in url:
            return 200, {}, {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]}
        if "playlistItems" in url:
            return 200, {}, {"items": [{"contentDetails": {"videoId": v}} for v in self.videos]}
        if "videos?part=snippet&id=" in url:
            return 200, {}, {"items": [{"id": v, "snippet": {"tags": d["tags"]}} for v, d in self.videos.items()]}
        if "videos?part=status,processingDetails" in url:
            v = self.videos[url.split("id=")[1]]
            return 200, {}, {"items": [{"status": {"uploadStatus": "processed", "privacyStatus": v["privacy"]},
                                        "processingDetails": {"processingStatus": "succeeded"}}]}
        if "videos?part=status" in url and method == "PUT":
            b = json.loads(data)
            if not self.locked:
                self.videos[b["id"]]["privacy"] = b["status"]["privacyStatus"]
            return 200, {}, {}
        if "youtubeanalytics" in url:
            return 200, {}, {"columnHeaders": [], "rows": []}
        raise AssertionError(url)

    def upload(self, path, title, description, tags, privacy, publish_at=None, progress=print):
        self.uploads += 1
        vid = f"v{self.uploads}"
        self.videos[vid] = {"tags": tags, "privacy": "private" if self.locked else privacy}
        return vid


def run(fake, argv, state):
    Y.http = fake.http
    Y.YouTube.upload = lambda self, *a, **k: fake.upload(*a, **k)
    os.environ["STUDIO_STATE_FILE"] = state
    sent = []
    import cli
    orig = cli.studio

    def st():
        s = orig()
        s.flush = lambda out: sent.extend(o for o in out if o[0] == "send")
        return s
    import types
    sys.modules["cli"] = types.SimpleNamespace(studio=st)
    sys.argv = ["youtube.py"] + argv
    try:
        Y.main()
    finally:
        sys.modules["cli"] = cli
    return sent


def main():
    d = tempfile.mkdtemp()
    state = str(Path(d) / "state.json")
    os.environ["TELEGRAM_CHAT_ID"] = "1"
    # whoami -> confirm prompt with the exact name + id; Never Solved refused
    f = FakeYT()
    sent = run(f, ["whoami"], state)
    assert "Minute Mayhem" in sent[-1][1] and "UCmm" in sent[-1][1] and "Analytics API: ok" in sent[-1][1]
    f2 = FakeYT(chan=("UCHFDT1uFqnRunOdmbb1Mm6Q", "Never Solved"))
    sent = run(f2, ["whoami"], state)
    assert "never use" in sent[-1][1]
    # uploads refused until the user confirms the channel
    try:
        run(f, ["test-private", "x.mp4"], state)
        raise AssertionError("should refuse")
    except Y.YTError as e:
        assert "not confirmed" in str(e)
    st = json.loads(Path(state).read_text())
    st["channels"]["c2"]["youtube_channel"] = {"id": "UCmm", "title": "Minute Mayhem"}
    Path(state).write_text(json.dumps(st))
    # a different login than the confirmed one is refused
    try:
        run(FakeYT(chan=("UCx", "Other")), ["test-private", "x.mp4"], state)
        raise AssertionError("should refuse")
    except Y.YTError as e:
        assert "expected UCmm" in str(e)
    # private test: once
    sent = run(f, ["test-private", "x.mp4"], state)
    assert "PASSED" in sent[-1][1] and f.uploads == 1 and f.videos["v1"]["privacy"] == "private"
    run(f, ["test-private", "x.mp4"], state)
    assert f.uploads == 1
    # visibility test = a NEW upload with privacy set in the upload (the Roblox bot's method); card ends private
    del f.videos["v1"]                                   # the private test card was deleted in YouTube Studio
    sent = run(f, ["check-public", "x.mp4"], state)
    assert "PASSED" in sent[-1][1] and f.uploads == 2 and f.videos["v2"]["tags"] == ["studio-unlisted-test"]
    assert "privacy unlisted" in sent[-1][1] and f.videos["v2"]["privacy"] == "private"
    st = json.loads(Path(state).read_text())["channels"]["c2"]
    assert st["public_check"] == "ok" and st["unlisted_test_video_id"] == "v2"
    sent = run(f, ["check-public", "x.mp4"], state)     # pressed again: reuses the card, no second upload
    assert f.uploads == 2 and "reusing" in sent[-1][1]
    # a channel where YouTube doesn't keep the requested privacy -> not passed, YouTube's answer shown
    fl = FakeYT(locked=True)
    sent = run(fl, ["check-public", "x.mp4"], state)
    assert "did not pass" in sent[-1][1] and "privacy private" in sent[-1][1] and "audit" not in sent[-1][1]
    # duplicate detection by hidden tag
    fd = FakeYT()
    fd.videos["v9"] = {"tags": ["shorts", "studio-ep6-v1-abc"], "privacy": "private"}
    Y.http = fd.http
    assert Y.YouTube().find_by_tag("studio-ep6-v1-abc") == "v9" and Y.YouTube().find_by_tag("nope") is None
    # approved private upload of an episode: once, even if pressed/retried twice; refused without an approval
    vid_file = Path(d) / "video.mp4"
    vid_file.write_bytes(b"fake video bytes")
    os.environ["VIDEO_FILE"] = str(vid_file)
    st = json.loads(Path(state).read_text())
    c = st["channels"]["c2"]
    c["episodes"] = {"ep7": {"id": "ep7", "idea": "i1", "title": "Meteorite", "status": "uploading", "scripts": [],
                             "videos": [{"title": "What if a meteorite hit your roof?", "description": "D",
                                         "hashtags": ["#shorts"], "ref": {"run_id": "1", "artifact": "a"}}],
                             "approvals": [], "youtube": {}, "analytics": {}, "history": []}}
    Path(state).write_text(json.dumps(st))
    fu = FakeYT()
    try:
        run(fu, ["publish", "ep7", "1", "private"], state)
        raise AssertionError("should refuse without approval")
    except Y.YTError as e:
        assert "no approval" in str(e) and fu.uploads == 0
    st = json.loads(Path(state).read_text())
    e = st["channels"]["c2"]["episodes"]["ep7"]
    e["approvals"] = [{"kind": "publish", "version": 1, "privacy": "private"}]
    e["status"] = "uploading"
    Path(state).write_text(json.dumps(st))
    sent = run(fu, ["publish", "ep7", "1", "private"], state)
    assert fu.uploads == 1 and "PRIVATE" in sent[-1][1]
    st = json.loads(Path(state).read_text())
    st["channels"]["c2"]["episodes"]["ep7"]["status"] = "uploading"
    st["channels"]["c2"]["episodes"]["ep7"]["youtube"].pop("sha", None)     # even without our own record
    Path(state).write_text(json.dumps(st))
    run(fu, ["publish", "ep7", "1", "private"], state)
    assert fu.uploads == 1, "uploaded twice"
    # public publish refused while public publishing is off
    try:
        run(fu, ["publish", "ep7", "1", "publish"], state)
        raise AssertionError("should refuse public")
    except Y.YTError as e:
        assert "switched off" in str(e)
    print("ALL OK")


if __name__ == "__main__":
    main()
