"""Offline tests of the quality gate and the ElevenLabs balance check.   python3 channel2/studio/test_gate.py"""
import io
import json
import sys
import tempfile
import urllib.error
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import credits  # noqa: E402
import gate  # noqa: E402

GOOD = {"streams": [{"codec_type": "video", "width": 1080, "height": 1920, "avg_frame_rate": "30/1"},
                    {"codec_type": "audio"}], "format": {"duration": "61.2"}}


def filt_ok(args):
    return "mean_volume: -18.2 dB" if "volumedetect" in args else "black_start:0 black_end:0.4 black_duration:0.4"


def out_dir(meta=None):
    d = Path(tempfile.mkdtemp())
    (d / "video.mp4").write_bytes(b"x")
    (d / "meta.json").write_text(json.dumps(meta or {"title": "What if?", "description": "D", "hashtags": ["#a"]}))
    return d


def test_technical():
    slug = "plane_window"                                     # an approved film.py with the overlay
    assert (gate.ROOT / "channel2/stories" / slug / "film.py").exists()
    probs = gate.technical(out_dir(), slug, GOOD, filt_ok)  # approved before 2026-12-09: overlay at 1.0 s
    assert probs == ["the subscribe overlay starts at 1.0 s, over the opening hook (use --start 8.0)"], probs
    bad = json.loads(json.dumps(GOOD))
    bad["streams"][0].update(width=720, avg_frame_rate="24/1")
    bad["format"]["duration"] = "31"
    bad["streams"].pop()
    probs = gate.technical(out_dir({"title": "t", "mock": True}), "no_such_story", bad,
                           lambda a: "black_duration:2.5")
    txt = " | ".join(probs)
    for want in ("resolution 720x", "24.00 fps", "duration 31.0", "no audio", "black stretch of 2.5",
                 "subscribe", "no description", "test-mode"):
        assert want in txt, (want, txt)
    quiet = gate.technical(out_dir(), slug, GOOD, lambda a: "mean_volume: -60.0 dB" if "volumedetect" in a else "")
    assert any("near-silent" in p for p in quiet)
    print("technical ok")


def test_decide():
    rev = {"facts_ok": True, "fact_problems": [], "creative_score": 80, "creative_problems": [], "fix_notes": "",
           "summary": "ok"}
    assert gate.decide([], rev, 75)["pass"] is True
    assert gate.decide([], dict(rev, creative_score=70), 75)["pass"] is False
    g = gate.decide([], dict(rev, fact_problems=["depth is 3,800 m, not 38 km"]), 75)
    assert g["pass"] is False and g["facts_ok"] is False
    g = gate.decide(["duration 31.0 s"], rev, 75)
    assert g["pass"] is False and "duration" in g["fix_notes"]
    g = gate.decide([], {"error": "the independent review could not run: usage limit"}, 75)
    assert g["pass"] is False and "usage limit" in g["error"]        # unchecked = never published
    assert gate.check_review(dict(rev, facts_ok=False)) == ["facts_ok is false but no fact_problems are listed"]
    print("decide ok")


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_credits(monkey=None):
    import os
    os.environ["ELEVENLABS_API_KEY"] = "k"
    seen = []

    def ok(req, timeout):
        seen.append(req.get_header("Xi-api-key"))
        return Resp(json.dumps({"character_count": 9000, "character_limit": 30000, "tier": "creator",
                                "next_character_count_reset_unix": 1798000000}).encode())
    info = credits.fetch(ok)
    assert info == {"remaining": 21000, "limit": 30000, "used": 9000, "reset": 1798000000, "tier": "creator"}
    assert seen == ["k"]

    def denied(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "x", {}, io.BytesIO(b'{"detail":{"status":"missing_permissions"}}'))
    info = credits.fetch(denied)
    assert "user_read" in info["error"] and "remaining" not in info
    print("credits ok")


if __name__ == "__main__":
    test_technical()
    test_decide()
    test_credits()
    print("ALL OK")
