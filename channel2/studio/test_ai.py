"""Tests of the AI layer's parsing, validation and repair (no network): python3 channel2/studio/test_ai.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ai as AI  # noqa: E402
from ai import (GATE_CHECKS, AIError, ClaudeAI, MockAI, Truncated, check_ideas, check_script, envelope,  # noqa: E402
                parse_json_text, check_stick_script, check_hybrid_script)

_ENG = AI.engine
AI.engine = lambda cfg=None: "history"          # GOOD = the legacy narrated what-if script (channels.json says hybrid now)
GOOD = MockAI().script({"title": "What if a meteorite crashed through your roof?"}, {"scripts": []})
AI.engine = _ENG
for k in ("words", "seconds", "notes_used"):
    GOOD.pop(k)
TXT = json.dumps(GOOD, indent=1)


def raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    raise AssertionError(f"{fn} did not raise {exc}")


def test_parse():
    assert parse_json_text(TXT) == GOOD
    assert parse_json_text("```json\n" + TXT + "\n```") == GOOD                       # markdown wrapper
    assert parse_json_text("Here is the script:\n" + TXT + "\nHope this helps!") == GOOD  # prose around it
    assert parse_json_text("﻿" + TXT) == GOOD                                     # BOM
    raw_nl = TXT.replace("Imagine looking", "Imagine\nlooking")                        # raw newline in a string
    assert "Imagine" in parse_json_text(raw_nl.replace('\\n', '\n'))["narration"]
    assert parse_json_text('{"a": [1, 2,], "b": "x",}') == {"a": [1, 2], "b": "x"}     # trailing commas
    assert parse_json_text('{"q": "He said \\"duck\\" twice"}')["q"] == 'He said "duck" twice'  # escaped quotes
    assert parse_json_text('{"q": "smart “quotes” are fine"}')["q"] == "smart “quotes” are fine"
    raises(lambda: parse_json_text(TXT[:len(TXT) // 2]), Truncated)                    # cut off
    raises(lambda: parse_json_text('{"narration": "It just stops'), Truncated)         # cut off in a string
    # the production failure: an unescaped quote pair inside a value -> "Expecting ':' delimiter"
    bad = '{"sources": [{"claim": "Ann Hodges said ", "ouch" twice", "url": "https://x.org"}]}'
    try:
        json.loads(bad)
    except json.JSONDecodeError as e:
        assert "Expecting ':' delimiter" in str(e)
    raises(lambda: parse_json_text(bad), ValueError)
    raises(lambda: parse_json_text("no json at all"), ValueError)
    print("parse ok")


def test_validate():
    assert check_script(GOOD) == []
    s = dict(GOOD, sources=[{"claim": "x", "url": "not a url"}])
    assert any("sources" in e for e in check_script(s))
    s = dict(GOOD, voice_text="[tense] Something completely different " * 20)
    assert any("voice_text" in e for e in check_script(s))
    s = dict(GOOD, narration="Too short.", voice_text="Too short.")
    assert check_script(s)
    s = dict(GOOD)
    del s["plan"]
    assert any("plan is missing" in e for e in check_script(s))
    assert check_script({"title": 5}) and check_script([])
    ideas = {"ideas": MockAI().ideas(None, None)}
    assert check_ideas(ideas) == []
    assert check_ideas({"ideas": ideas["ideas"][:3]})
    print("validate ok")


def test_envelope():
    ok = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "", "structured_output": GOOD})
    assert envelope(ok) == (GOOD, None)
    txt = json.dumps({"type": "result", "subtype": "success", "result": TXT})
    assert envelope(txt)[0] == TXT
    cut = json.dumps({"type": "result", "subtype": "error_max_turns", "is_error": True, "result": TXT[:300]})
    ans, problem = envelope(cut)
    assert problem and "error_max_turns" in problem
    assert envelope("garbage")[1]
    print("envelope ok")


class Fake:
    """Scripted CLI answers; records prompts so we can see what each stage asked."""

    def __init__(self, answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, prompt, schema, tools, turns):
        self.calls.append((prompt, tools))
        a = self.answers.pop(0)
        return a if isinstance(a, str) else json.dumps({"type": "result", "subtype": "success", "result": "",
                                                        "structured_output": a})


def wrap_text(t, sub="success"):
    return json.dumps({"type": "result", "subtype": sub, "is_error": sub != "success", "result": t})


def test_repair():
    idea, ep = {"title": "What if a meteorite crashed through your roof?"}, {"id": "ep6", "scripts": []}
    dbg = []
    # 1. structured output valid first time: one call, research tools
    f = Fake([GOOD])
    ai = ClaudeAI(runner=f, debug=lambda n, t: dbg.append(n))
    assert ai.script(idea, ep)["title"] == GOOD["title"] and len(f.calls) == 1 and "WebSearch" in f.calls[0][1]
    # 2. malformed text (the production failure) -> one repair pass WITHOUT research tools, content kept
    bad = TXT.replace('"claim": "Fact 1"', '"claim": "He said ", "ouch" twice"')
    f = Fake([wrap_text(bad), GOOD])
    ai = ClaudeAI(runner=f, debug=lambda n, t: dbg.append(n))
    assert ai.script(idea, ep)["narration"] == GOOD["narration"]
    assert len(f.calls) == 2 and "WebSearch" not in f.calls[1][1] and "THE DRAFT" in f.calls[1][0]
    assert "malformed JSON" in f.calls[1][0]
    # 3. truncated (max turns) -> repair completes it
    f = Fake([wrap_text(TXT[:900], "error_max_turns"), GOOD])
    assert ClaudeAI(runner=f).script(idea, ep)["title"] and "cut off" in f.calls[1][0]
    # 4. schema-valid but wrong content (voice_text differs, too short) -> repair told exactly what's wrong
    wrong = dict(GOOD, voice_text="[x] different words " * 40)
    f = Fake([wrong, GOOD])
    assert ClaudeAI(runner=f).script(idea, ep) and "voice_text must be" in f.calls[1][0]
    # 5. keeps failing -> AIError with the best draft, max 1 generation + 2 repairs (no endless retries)
    f = Fake([wrap_text("nope"), wrap_text("still nope"), wrap_text(bad)])
    try:
        ClaudeAI(runner=f).script(idea, ep)
        raise AssertionError("should fail")
    except AIError as e:
        assert e.draft and len(f.calls) == 3
    # 6. a retry with a draft goes straight to repair: no new research
    f = Fake([GOOD])
    assert ClaudeAI(runner=f).script(idea, ep, draft=bad) and "WebSearch" not in f.calls[0][1]
    # 7. raw answers are kept for inspection
    assert any(n.endswith("-gen") for n in dbg) and any("repair" in n for n in dbg)
    print("repair ok")


def test_stickman():
    good = {"title": "Sam and the Last Donut", "plan": [f"{k * 3} s: Sam does beat {k}" for k in range(9)], "kit": "house",
            "cast": ["sam", "mia"], "key_object": "donut", "youtube_title": "Sam and the Last Donut",
            "youtube_description": "Pip finds a button. Original stickman animation.", "hashtags": ["#shorts"]}
    assert check_stick_script(good) == []
    assert check_stick_script({**good, "cast": ["vex", "bo"]})                       # Pip must be in it
    assert check_stick_script({**good, "youtube_description": "Like and subscribe!"})  # no CTA
    old = AI.engine
    AI.engine = lambda cfg=None: "stickman"
    try:
        s = ClaudeAI(runner=lambda p, sch, t, n: json.dumps({"structured_output": good, "num_turns": 2, "usage": {}})).script(
            {"title": good["title"]}, {"id": "ep1", "scripts": []})
        assert s["engine"] == "stickman" and s["narration"] == "" and s["voice_text"] == "" and s["kit"] == "house"
    finally:
        AI.engine = old
    print("stickman ok")


def test_hybrid():
    """Narrated hybrid stickman script (owner 2026-12-15): 30-40 s (70-105 words), voice_text = narration + [tags], no
    sources, no call to action; the listener tags it engine=hybrid and the hybrid ideas/script prompts are used."""
    assert AI.engine() == "hybrid", "channels.json c2.engine must be hybrid"
    nar = ("At three in the morning, an ambulance was stuck behind a robot. That autumn, the town had replaced its "
           "snowplough driver with it. Then the blizzard hit, and the robot froze sideways at the crossroads. By "
           "midnight the buses were stuck. By three, the ambulance. The mayor called the old driver. His price: the "
           "robot. He towed it clear and the ambulance got through. The robot that replaced him? It works for him now.")
    good = {"title": "The Robot That Replaced Him", "logline": "A town replaces its plough driver with a robot that freezes in the first blizzard.",
            "narration": nar, "voice_text": "[deadpan] " + nar, "plan": [f"shot {k}: the driver does beat {k}" for k in range(10)],
            "youtube_title": "The Robot That Replaced Him", "youtube_description": "A fictional story about a robot snowplough.",
            "hashtags": ["#shorts", "#story"]}
    assert check_hybrid_script(good) == [], check_hybrid_script(good)
    assert any("words" in e for e in check_hybrid_script({**good, "narration": nar * 2, "voice_text": nar * 2}))   # too long
    assert any("voice_text" in e for e in check_hybrid_script({**good, "voice_text": "[deadpan] " + nar.replace("robot", "droid")}))
    assert any("call to action" in e for e in check_hybrid_script({**good, "youtube_description": "Like and subscribe for more!"}))
    seen = []
    def run(p, sch, t, n):
        seen.append(p)
        return json.dumps({"structured_output": good, "num_turns": 2, "usage": {}})
    s = ClaudeAI(runner=run).script({"title": good["title"]}, {"id": "ep1", "scripts": []})
    assert s["engine"] == "hybrid" and s["sources"] == [] and 30 <= s["seconds"] <= 40 and "1.0x" in seen[0]
    assert "NO music" in seen[0] and "stickman" in seen[0]
    ideas = [{"title": f"The impossible bridge {k}", "hook": "A boy built a bridge out of ice.", "question": "Will it hold?",
              "concept": "A boy builds an ice bridge to beat a race.", "why": "Reversal ending.", "visuals": "Frozen river.",
              "cost": "~600 credits, $0", "score": 90} for k in range(10)]
    ok = {"ok": True, "note": "n"}
    def verdict(i):                     # concepts 5, 6 and 8 pass; the rest fail on logic (incoherent)
        good_ = i in (5, 6, 8)
        return {"index": i, "checks": {k: ok if good_ or k != "logic" else {"ok": False, "note": "incoherent"} for k in GATE_CHECKS},
                "would_watch": ok if good_ else {"ok": False, "note": "no"}, "score": 70 + i, "notes": "n",
                "problems": [] if good_ else ["premise: a pay dispute nobody cares about"], "premise_salvageable": good_}
    seen.clear()
    def run2(p, sch, t, n):
        seen.append(p)
        if p.startswith("You are the independent PRE-PRODUCTION STORY GATE"):
            return json.dumps({"structured_output": {"verdicts": [verdict(i) for i in range(1, 11)]}})
        return json.dumps({"structured_output": {"ideas": ideas}})
    got = ClaudeAI(runner=run2).ideas({"ideas": {}, "episodes": {}}, {"stories_dir": "channel2/stories", "engine": "hybrid"})
    assert "3D" in seen[0] and "acquire" in seen[0] and "10" in seen[0]   # 10 concepts, not limited by the asset library
    assert len(got) == 5 and [g["score"] for g in got[:3]] == [78, 76, 75] and all(g["review"]["pass"] for g in got[:3])
    assert not got[3]["review"]["pass"] and got[3]["review"]["problems"] and got[0]["writer_score"] == 90
    m = MockAI().script({"title": "Mock hybrid"}, {"scripts": []})
    assert check_hybrid_script({k: v for k, v in m.items() if k not in ("words", "seconds", "notes_used", "sources", "engine")}) == []
    print("hybrid ok")


if __name__ == "__main__":
    test_hybrid()
    AI.engine = lambda cfg=None: "history"      # the legacy narrated-script tests below; test_stickman sets its own
    test_parse()
    test_validate()
    test_envelope()
    test_repair()
    test_stickman()
    print("ALL OK")


def test_story_gate_verdict():
    """Hard fails beat any score; the model's own opinion of passing is ignored; the bounded idea retry gives up."""
    import ai as A
    good = {"checks": {k: {"ok": True, "note": ""} for k in A.GATE_CHECKS}, "would_watch": {"ok": True, "note": ""}, "score": 82, "notes": ""}
    assert A.gate_verdict(good)["pass"]
    bad = json.loads(json.dumps(good)); bad["checks"]["logic"] = {"ok": False, "note": "incoherent"}; bad["score"] = 97
    v = A.gate_verdict(bad); assert not v["pass"] and v["hard_fails"] == ["logic"]
    low = json.loads(json.dumps(good)); low["score"] = 59; assert not A.gate_verdict(low)["pass"]
    # owner 2026-12-16: minor creative weaknesses (payoff, would_watch, ...) never block on their own; bar 60
    nw = json.loads(json.dumps(good)); nw["would_watch"]["ok"] = False; nw["checks"]["payoff"]["ok"] = False
    nw["score"] = 61; v = A.gate_verdict(nw)
    assert v["pass"] and v["hard_fails"] == [] and set(v["weaknesses"]) == {"payoff", "would_watch"}

    class Fake:
        calls = 0
        def ideas(self, c, cfg, note=""):
            Fake.calls += 1; return [{"title": f"idea {Fake.calls}.{i}"} for i in range(5)]
        def idea_gate(self, ideas):
            return [{"index": i + 1, **bad} for i in range(5)]
    idea, verdict, tried = A.choose_idea(Fake(), {}, {}, rounds=3)
    assert idea is None and Fake.calls == 3 and len(tried) == 15

    class Fake2(Fake):
        def idea_gate(self, ideas):
            return [{"index": 1, **low}, {"index": 2, **good}] + [{"index": i, **bad} for i in (3, 4, 5)]
    idea, verdict, tried = A.choose_idea(Fake2(), {}, {}, rounds=3)
    assert idea["title"].endswith(".1") and verdict["pass"]


test_story_gate_verdict()
print("story gate OK")


def test_combine_verdicts():
    import ai as A
    ok = {"checks": {k: {"ok": True, "note": ""} for k in A.GATE_CHECKS}, "would_watch": {"ok": True, "note": ""}, "score": 80, "notes": "n"}
    def v(score, fail=None):
        x = json.loads(json.dumps(ok)); x["score"] = score
        if fail: x["checks"][fail] = {"ok": False, "note": "bad " + fail}
        return x
    c = A.combine_verdicts([v(64, "logic"), v(78), v(81)])          # one outlier review cannot fail it
    assert c["pass"] and c["score"] == 78 and c["hard_fails"] == [] and c["scores"] == [64, 78, 81]
    c = A.combine_verdicts([v(90, "clarity"), v(88, "clarity"), v(95)])  # a majority blocking fail always fails
    assert not c["pass"] and c["hard_fails"] == ["clarity"] and "bad clarity" in c["reasons"]["clarity"]
    c = A.combine_verdicts([v(70, "payoff"), v(66, "payoff"), v(95)])  # a weakness is reported, not blocking
    assert c["pass"] and c["weaknesses"] == ["payoff"] and "bad payoff" in c["reasons"]["payoff"]
    c = A.combine_verdicts([v(59), v(55), v(99)])                    # one generous review cannot pass it
    assert not c["pass"] and c["score"] == 59


test_combine_verdicts()
print("combine OK")


def test_voice_direction():
    """The permanent voice-direction stage (owner 2026-12-22): exact words, selective tags, tags never in captions."""
    import direct as D
    nar = ("The door was locked. He tried the handle, very slowly. Then something breathed behind him. He had to get out, now! "
           "Unfortunately, he had forgotten the key.")
    B = lambda beat, tag, text, pause="": {"beat": beat, "tag": tag, "text": text, "pause_after": pause, "why": "x"}
    good = {"beats": [B("opening", "curious", "The door was locked."), B("suspense", "", "He tried the handle, very slowly."),
                      B("twist", "whispers", "Then something breathed behind him.", "short pause"),
                      B("danger", "urgent", "He had to get out, NOW!"), B("comedy", "deadpan", "Unfortunately, he had forgotten the key.")]}
    assert D.check(good, nar) == []
    vt = D.voice_text(good)
    assert vt.startswith("[curious] The door") and "[short pause] [urgent]" in vt and AI.same_words(nar, vt) == ""
    sys.path.insert(0, str(Path(__file__).parents[2] / "free")); import voice
    al = {"characters": list(vt), "character_start_times_seconds": [i * .05 for i in range(len(vt))], "character_end_times_seconds": [i * .05 + .05 for i in range(len(vt))]}
    w = [x["w"] for x in voice.words_from_alignment(al)]
    assert len(w) == len(nar.split()) and not {"curious", "urgent", "deadpan", "pause"} & {x.lower() for x in w}      # captions stay clean
    def bad(i, **k): return D.check({"beats": [dict(b, **k) if j == i else b for j, b in enumerate(good["beats"])]}, nar)
    assert any("words changed" in e for e in bad(1, text="He tried the handle quickly."))
    assert any("repeat" in e for e in bad(4, tag="urgent")) and any("cue" in e for e in bad(0, tag="explosion sound"))
    assert D.check({"beats": [{"text": "x"}]}, nar) and D.check({}, nar)          # a broken answer is refused, not a crash
    assert any("half" in e for e in bad(0, tag="shouting"))
    class Down:
        def run(self, *a, **k): raise AIError("no answer")
    try: D.direct(nar, Down()); assert False
    except AIError: pass


test_voice_direction()
print("voice direction OK")
