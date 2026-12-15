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


def test_hybrid():
    """Hybrid stickman production (owner 2026-12-15): the deterministic shots.json checks (anchors, scenes incl. the
    episode's own sets.js, no long holds, captions in frame, SFX ids, brands, CTA, a correction keeps the narration),
    the estimated timing for the preflight, the PUBLIC metadata with automatic CC BY + SFX credits, the gate reading the
    narration actually voiced, the 30-42 s window, and Sketchfab skipping cleanly without its optional secret."""
    import os
    import shutil
    import produce
    root = HERE.parents[1]
    src = root / "channel2/stickman/hybrid/snowplough/shots.json"
    base = json.loads(src.read_text())

    def ep(mut=None, sets=None):
        d = Path(tempfile.mkdtemp())
        x = json.loads(json.dumps(base))
        if mut:
            mut(x)
        (d / "shots.json").write_text(json.dumps(x))
        if sets:
            (d / "sets.js").write_text(sets)
        return d
    probs, warn = produce.check_hybrid(ep())
    assert len(probs) == 1 and "holds" in probs[0] and "that autumn the" in probs[0], probs   # the reference's one long hold
    def split(x):                                       # split the long shot: the reference then passes
        i = next(k for k, s in enumerate(x["shots"]) if s["at"] == "that autumn the")
        x["shots"].insert(i + 1, dict(x["shots"][i], at="replaced its snowplough", desc="close on the robot's shiny badge"))
    assert produce.check_hybrid(ep(split)) == ([], []), produce.check_hybrid(ep(split))
    def bad(x):
        split(x)
        x["shots"][1]["scene"] = "harbour"
        x["shots"][2]["at"] = "words nobody says"
        x["caps"][0]["cap"] = ["STUCK BEHIND A", "GIANT ROBOT NOW", ""]
        x["sfx"].append({"id": "trumpet", "at": "an ambulance was"})
        x["shots"][4]["desc"] = "a Coca-Cola truck passes the Tesla showroom"
        x["voice_text"] += " Like and subscribe."
    probs = " | ".join(produce.check_hybrid(ep(bad))[0])
    for want in ("unknown scene 'harbour'", "anchor 'words nobody says'", "over 14 characters", "'trumpet'",
                 "'coca-cola'", "'tesla'", "call to action"):
        assert want in probs, (want, probs)
    sets = "export function scenes(ctx) {\n  return {\n    async harbour(o = {}) {\n      return;\n    },\n  };\n}\n"
    def harbour(x):
        split(x)
        x["shots"][1]["scene"] = "harbour"
    assert produce.check_hybrid(ep(harbour, sets))[0] == []                   # the episode's own sets.js scene
    many = lambda x: (split(x), [s.update(scene="overhead") for s in x["shots"][5:10]])
    assert any("in a row on scene 'overhead'" in p for p in produce.check_hybrid(ep(many))[0])   # long run on one vehicle
    keep = Path(tempfile.mkdtemp()) / "voiced.txt"
    keep.write_text(base["voice_text"])
    def reworded(x):
        split(x)
        x["voice_text"] = x["voice_text"].replace("froze sideways", "stopped sideways")
    assert any("word for word" in p for p in produce.check_hybrid(ep(reworded), keep.read_text())[0])
    assert produce.check_hybrid(ep(split), keep.read_text())[0] == []
    # estimated timing for the preflight sheet (before the paid take): 30-45 s for the reference's ~95 words
    w = Path(tempfile.mkdtemp()) / "w.json"
    produce.estimate_words(ep(), w)
    ww = json.loads(w.read_text())
    assert 28 < ww[-1]["e"] < 45 and ww[-1].get("end") and all(a["s"] < b["s"] for a, b in zip(ww, ww[1:]))
    # PUBLIC metadata: the script's YouTube title/description/hashtags + automatic credits (CC BY assets + SFX)
    sys.path.insert(0, str(root / "channel2/stickman/hybrid"))
    import pipeline
    d, o = ep(), Path(tempfile.mkdtemp())
    (o / "assets_used.json").write_text(json.dumps(["veh_citybus", "veh_ambulance", "hdri_overcast", "road_asphalt"]))
    (o / "sfx.json").write_text(json.dumps({"sfx": {"siren": {"credit": '"Siren" by someone (https://freesound.org/x), CC BY 4.0',
                                                             "licence": "CC BY 4.0", "title": "Siren"}}, "missing": []}))
    old = produce.episode
    produce.episode = lambda eid: {"title": "T", "scripts": [{"youtube_title": "The Robot That Replaced Him",
                                   "youtube_description": "A town swaps its plough driver for a robot.",
                                   "hashtags": ["#story", "#animation"]}]}
    try:
        pipeline.finish(d, o, "ep7")
    finally:
        produce.episode = old
    m = json.loads((o / "meta.json").read_text())
    assert m["title"] == "The Robot That Replaced Him" and "private_demo" not in m and m["hashtags"][0] == "#shorts"
    assert "A fictional story" in m["description"] and m["description"].count("Comrade1280") == 1   # one pack, one line
    assert "3D model:" in m["description"] and "Sound:" in m["description"] and "CC BY 4.0" in m["description"]
    assert "hdri_overcast" not in m["description"]                                                    # CC0: no credit needed
    assert json.loads((o / "build.json").read_text())["engine"] == "hybrid" and (o / "narration.txt").read_text().startswith("An ambulance")
    # the final gate reads the narration that was voiced (narration.txt), not the script's first draft
    (o / "timeline.json").write_text(json.dumps({"shots": [{"t0": 0, "t1": 2, "desc": "hook"}]}))
    pr = gate.hybrid_prompt({"title": "T", "scripts": [{"narration": "an older draft"}]}, o, o)
    assert "An ambulance was stuck" in pr and "an older draft" not in pr
    assert gate.CFG["hybrid_duration_s"] == [30, 42]
    (o / "video.mp4").write_bytes(b"x")
    (o / "sheet.png").write_bytes(b"x"); (o / "cover.jpg").write_bytes(b"x")
    info = json.loads(json.dumps(GOOD)); info["format"]["duration"] = "36.4"
    assert gate.technical(o, "x", info, filt_ok) == []
    info["format"]["duration"] = "47.0"
    assert any("needs 30-42 s" in p for p in gate.technical(o, "x", info, filt_ok))
    # Sketchfab: the token is an optional GitHub secret; without it the step skips cleanly (no request, no crash)
    sys.path.insert(0, str(root / "channel2/stickman/assets"))
    import fetch
    env = {k: os.environ.pop(k, None) for k in ("SKETCHFAB_API_TOKEN", "GITHUB_ACTIONS")}
    try:
        os.environ["GITHUB_ACTIONS"] = "true"
        assert fetch.sk_token() is None and fetch.sk_get("x", "y", "z") is False
        os.environ["SKETCHFAB_API_TOKEN"] = "dummy"
        assert fetch.sk_token() == "dummy"
    finally:
        for k, v in env.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    shutil.rmtree(o, ignore_errors=True)
    print("hybrid ok")


if __name__ == "__main__":
    test_hybrid()
    test_technical()
    test_decide()
    test_credits()
    print("ALL OK")
