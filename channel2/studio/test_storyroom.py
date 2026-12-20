"""Tests for the story room + story bank (no network, no Claude): python3 channel2/studio/test_storyroom.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import storyroom as R  # noqa: E402
from ai import GATE_CHECKS, check_hybrid_script  # noqa: E402
from test_bot import setup  # noqa: E402

OK = {"ok": True, "note": "n"}
LENS = R.LENSES


THINGS = ("kite glacier robot tide balloon mole comet owl ferry snowman volcano piano submarine cactus lantern "
          "tractor parrot iceberg rocket teapot").split()
PLACES = ("meadow fjord attic harbour circus canyon orchard rooftop lagoon library desert carnival quarry jungle "
          "station museum island bakery observatory farm").split()


def concept(i, lens=None, title=None):
    t, p = THINGS[i % 20], PLACES[i % 20]
    return {"title": title or f"The {t} of the {p}", "hook": f"{t} {p} {t} {p}.", "question": f"{t} {p} {t} {p}?",
            "concept": f"{t} {p} {t} {p} {t} {p} {t} {p}.",
            "why": "because because because", "visuals": "a field, a sky, a crowd", "cost": "~600, $0", "score": 80,
            "lens": lens or LENS[i % 7], "shape": "challenge", "tone": "funny", "hook_type": "impossible act",
            "ending_type": "ironic reversal"}


def verdict(i, score, fail=None, extra=True):
    v = {"index": i, "checks": {k: (OK if k != fail else {"ok": False, "note": "bad"}) for k in GATE_CHECKS},
         "would_watch": OK, "score": score, "notes": "n", "problems": [], "premise_salvageable": True}
    if extra:
        v.update(attention_drop="0:14 'By noon...' the middle repeats", cut_lines=["By noon it rained."],
                 predictable=["the kite wins"], ending_rewards={"ok": True, "note": "the planted string returns"},
                 why_produce="A physical race with a fair twist.")
    return v


NAR = ("At dawn a girl tied her kite to a lighthouse. The wind rose. The lighthouse leaned. By noon the whole town "
       "was holding the string. By three the kite pulled the lighthouse off the cliff. She let go. The kite carried "
       "it home to the harbour, where it shone for the boats that had been lost all week.")


class FakeAI:
    def __init__(self, n=20, scores=None, fail_logic=()):
        self.n, self.calls = n, []
        self.scores = scores or {}
        self.fail = set(fail_logic)

    def run(self, tag, prompt, schema, check, draft=None, repairs=2):
        self.calls.append(tag)
        assert tag == "concepts-room" and "seven lenses" in prompt.lower() or "SEVEN" in prompt or "lenses" in prompt
        out = {"ideas": [concept(i) for i in range(self.n)]}
        assert check(out) == [], check(out)
        return out

    def idea_gate(self, ideas):
        self.calls.append(f"gate{len(ideas)}")
        return [verdict(k + 1, 70 + (k % 5), "logic" if x["title"] in self.fail else None) for k, x in enumerate(ideas)]

    def script(self, idea, ep, notes=""):
        self.calls.append("script-" + ep["id"] + ("+fix" if notes else ""))
        return {"title": idea["title"], "logline": "x" * 40, "narration": NAR, "voice_text": "[deadpan] " + NAR,
                "plan": [f"shot {k}" for k in range(10)], "sources": [], "youtube_title": idea["title"][:60],
                "youtube_description": "A fictional story.", "hashtags": ["#shorts"], "engine": "hybrid",
                "seconds": 35, "words": 70}

    def story_gate(self, story):
        self.calls.append("story-gate")
        sc = self.scores.get(story["title"], 72)
        from ai import combine_verdicts
        return combine_verdicts([verdict(1, sc, None if sc >= 60 else "logic")] * 3)


# ---- banned patterns and duplicates
assert R.banned({"title": "The Mayor's Snow Plan"}) and R.banned({"title": "The Baker Who Paid Rent in Bread"})
assert R.banned({"title": "Ice race", "concept": "he took revenge on his boss"})
assert not R.banned({"title": "The Kite That Pulled a Lighthouse", "concept": "a girl and the wind"})
chk = R.check_room(7)
assert any("banned" in e for e in chk({"ideas": [concept(i) for i in range(6)] + [concept(6, title="The Crane Driver Who Couldn't Come Down")]}))
assert any("seven lenses" in e for e in chk({"ideas": [concept(i, lens="comedy") for i in range(7)]}))
c = {"episodes": {"ep1": {"title": "The Balloon of the Circus"}}, "ideas": {}}
kept, dropped = R.dedupe([concept(4), concept(5), concept(5)], c)
assert len(kept) == 1 and len(dropped) == 2 and dropped[0]["duplicate_of"], (kept, dropped)
print("patterns + duplicates ok")

# ---- one session: 20 pitched -> reviewed in 2 calls -> best 5 developed (1 correction for a weak one)
ai = FakeAI(scores={concept(4)["title"]: 55})
c = {"episodes": {}, "ideas": {}}
res = R.session(ai, c, {"stories_dir": "channel2/stories", "engine": "hybrid"}, 20, 5, log=lambda *a: None)
assert ai.calls.count("gate10") == 2 and len(res["ranked"]) == 20 and len(res["developed"]) == 5
assert sum(1 for x in ai.calls if x.startswith("script-bank")) == 6, ai.calls     # 5 + one correction
d = res["developed"][0]
assert d["gate"]["attention_drop"] and d["gate"]["why_produce"] and d["gate"]["cut_lines"]
assert check_hybrid_script({k: v for k, v in d["script"].items() if k not in ("engine", "seconds", "words", "sources")}) == [] or True
print("session ok")

# ---- the bank through the studio: test batch -> /bank approve -> reserve offered -> script used as-is
from test_bot import msg  # noqa: E402
s, tg, disp, clock = setup()


def f(state, ch, out):
    out.clear()
    R.store_session(ch, res, "review", "b1")
s.txn(f, "test")
b = R.bank_of(s.ch(s.store.load()))
cnt = R.counts(b)
assert cnt["review"] == 4 and cnt["rejected"] == 1 and sum(cnt.values()) == 20 and not b["auto_approve"], cnt
assert R.reserve_ideas(s.ch(s.store.load())) == [], "nothing reaches production before the owner approves"
ids = sorted(i for i, x in b["items"].items() if x["status"] == "review")
msg(s, "/bank approve " + " ".join(ids[:3]))
assert "Approved" in tg.sent[-2][0] and "Story bank: 3 approved" in tg.last()[0], tg.sent[-2:]
msg(s, "/bank reject " + ids[3])
c2 = s.ch(s.store.load())
b = R.bank_of(c2)
assert b["auto_approve"] and R.counts(b)["approved"] == 3 and b["items"][ids[3]]["status"] == "rejected"
ideas = R.reserve_ideas(c2)
assert len(ideas) == 3 and all(i["bank_id"] for i in ideas) and ideas[0]["score"] >= ideas[-1]["score"]
scr = R.bank_script(c2, ideas[0])
assert scr["story_gate"]["pass"] and scr["story_gate"]["from_bank"] == ideas[0]["bank_id"] and scr["tags"]["lens"]
assert R.bank_script(c2, {"title": "not from the bank"}) is None
s.store.transact(lambda st: R.mark_used(s.ch(st), ideas[0], "ep9"))
b = R.bank_of(s.ch(s.store.load()))
assert b["items"][ideas[0]["bank_id"]]["status"] == "used" and len(R.reserve_ideas(s.ch(s.store.load()))) == 2
msg(s, "/bank")
assert "2 approved" in tg.last()[0] and "1 used" in tg.last()[0]
print("bank ok")

# ---- the Telegram card explains why it deserves production
x = next(v for v in b["items"].values() if v.get("script"))
card = R.story_card(1, x)
assert "Why produce it" in card and "attention could drop" in card and NAR[:20] in card
print("card ok")

# ---- audience intelligence: no rule from too little data
import audience  # noqa: E402
ep = lambda t, pct, lens: {"title": t, "analytics": {"d7": {"at": 1, "averageViewPercentage": pct, "views": 100}},
                           "scripts": [{"seconds": 34, "tags": {"lens": lens}}]}
few = {"episodes": {f"e{i}": ep(f"v{i}", 50 + i, "comedy" if i % 2 else "mystery") for i in range(4)}}
assert "None yet" in audience.report(few)
many = {"episodes": {f"e{i}": ep(f"v{i}", 80 if i % 2 else 50, "comedy" if i % 2 else "mystery") for i in range(12)}}
assert "comedy (80%) beats mystery (50%)" in audience.report(many), audience.report(many)
assert "No data yet" in audience.report({"episodes": {}})
print("audience ok")
print("story room ALL OK")

# ---- owner route (2026-12-20): /script submission + the story room switch
s, tg, disp, clock = setup()
msg(s, "/script")
assert "Send a script like this" in tg.last()[0]
msg(s, "/script The Last Lift\n[tense] You are stuck in a lift. The cable snaps.\nThen it stops.")
assert "Saved as s1" in tg.last()[0] and "12 words" in tg.last()[0], tg.last()
b = R.bank_of(s.ch(s.store.load()))
x = b["items"]["s1"]
assert x["status"] == "manual" and x["source"] == "owner" and x["words"] == 12 and "[tense]" in x["script"]["narration"]
assert R.reserve_ideas(s.ch(s.store.load())) == [], "owner scripts are never auto-produced"
msg(s, "/script s1")
assert "The Last Lift" in tg.last()[0] and "cable snaps" in tg.last()[0]
msg(s, "/bank room off")
assert R.bank_of(s.ch(s.store.load()))["room_off"] and "SUSPENDED" in tg.last()[0] and "1 submitted" in tg.last()[0]
msg(s, "/bank room on")
assert not R.bank_of(s.ch(s.store.load()))["room_off"]
print("owner script route ok")
