"""Tests for story.py (the bounded story-first loop): no network, no Claude. python3 channel2/studio/test_story.py"""
import story


def v(score, fails=()):
    return {"pass": score >= 75 and not fails, "score": score, "scores": [score] * 3, "hard_fails": list(fails),
            "reasons": {k: f"{k} is unclear" for k in fails}, "notes": "plant the cause early"}


class Fake:
    def __init__(self, verdicts, alt=True):     # alt False: no idea passes the idea gate (the best one is used)
        self.verdicts, self.calls, self.alt = list(verdicts), [], alt

    def ideas(self, c, cfg, note=""):
        assert "ALTERNATIVE CONCEPT" in note
        return [{"title": "Weak"}, {"title": "Alt"}, {"title": "Mid"}]

    def idea_gate(self, ideas):
        ok = {"premise", "hook", "stakes", "logic", "every_line_new", "escalation", "payoff", "clarity", "visuals", "audio"}
        chk = lambda good: {k: {"ok": good, "note": "n"} for k in ok}
        return [{"index": 1, "score": 50, "checks": chk(False), "would_watch": {"ok": False}},
                {"index": 2, "score": 72 if not self.alt else 80, "checks": chk(True), "would_watch": {"ok": True}},
                {"index": 3, "score": 60, "checks": chk(False), "would_watch": {"ok": False}}]

    def story_gate(self, story_):
        self.calls.append(("gate", story_["title"]))
        return self.verdicts.pop(0)

    def script(self, idea, ep, notes=""):
        self.calls.append(("script", idea["title"], bool(notes), len(ep["scripts"])))
        assert not notes or "MUST resolve" in notes
        n = sum(1 for c in self.calls if c[0] == "script")
        return {"title": f"{idea['title']} v{n}", "logline": "x" * 40, "narration": "One. Two.", "plan": ["a"]}


def run(verdicts, alt=True):
    ai = Fake(verdicts, alt)
    e = {"id": "ep1", "scripts": [{"title": "Orig", "logline": "l" * 40, "narration": "A. B.", "plan": ["p"]}]}
    return ai, story.loop(ai, {}, {}, e, {"title": "Orig"}, log=lambda *_: None)


ai, r = run([v(80)])
assert r["ok"] and r["script"]["title"] == "Orig" and r["idea"] is None and len(ai.calls) == 1
ai, r = run([v(62, ["logic"]), v(78)])
assert r["ok"] and r["script"]["title"] == "Orig v1" and r["idea"] is None
assert ai.calls[1] == ("script", "Orig", True, 1)               # the correction sees the rejected script + reasons
ai, r = run([v(62, ["logic"]), v(70, ["logic"]), v(81)])
assert r["ok"] and r["idea"] == {"title": "Alt"} and r["script"]["title"] == "Alt v2" and len(r["attempts"]) == 3
ai, r = run([v(62, ["logic"]), v(70, ["logic"]), v(60, ["logic"]), v(77)])
assert r["ok"] and r["script"]["title"] == "Alt v3" and [a["label"] for a in r["attempts"]] == \
    ["script", "correction", "alternative", "alternative correction"]
ai, r = run([v(62, ["logic"]), v(70, ["logic"]), v(60, ["logic"]), v(74)])
assert not r["ok"] and r["idea"] is None and len(r["attempts"]) == 4 and "after one correction" in story.why_text(r)
ai, r = run([v(62, ["logic"]), v(70, ["logic"]), v(76)], alt=False)    # no idea passed: the top-ranked one, still gated
assert r["ok"] and r["script"]["title"] == "Alt v2"
# a high score never overrides a failed check; 75 stays the bar (computed by ai.combine_verdicts, unchanged)
ai, r = run([v(90, ["payoff"]), v(70), v(74), v(80, ["logic"])])
assert not r["ok"] and len(r["attempts"]) == 4
ai = Fake([v(78)])                                   # a storyboard rejection: straight to the story editor
r = story.loop(ai, {}, {}, {"id": "ep1", "scripts": [{"title": "Orig", "logline": "l" * 40, "narration": "A.", "plan": ["p"]}]},
               {"title": "Orig"}, log=lambda *_: None, prior=v(72, ["logic"]))
assert r["ok"] and ai.calls[0][0] == "script" and r["script"]["title"] == "Orig v1"
print("story loop ALL OK")
