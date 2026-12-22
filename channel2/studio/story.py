"""Story first (owner, 2026-12-15): "fix the underlying storytelling problem, not the quality gate".

The hybrid script is judged by the SAME pre-production story gate (3 independent reviews, median, bar 60 since 2026-12-16, owner)
BEFORE the expensive storyboard is built, so Claude Code only spends its long write pass on a story that deserves it.
Bounded, never a loop:
  1. the script -> gate
  2. fail: ONE correction by the script writer, given every rejection reason, required to resolve each -> gate
  3. fail: the story is rejected; ONE alternative concept (5 new ideas ranked by the idea gate; the best one) is scripted
     -> gate -> fail: ONE correction -> gate
  4. fail: the episode is parked in /drafts (cli.py storyfail): nothing voiced, rendered or published.
A Claude usage limit at any step stops the run (exit 75) and the production resumes after the reset, as everywhere.

    python3 channel2/studio/story.py EP              the real run (studio state updated); exit 0 pass, 1 fail, 75 limit
    python3 channel2/studio/story.py EP --dry OUT    test on an existing episode: nothing written but OUT/story_loop.json
"""
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from ai import ClaudeAI, ClaudeLimit  # noqa: E402

AUDIO = ("narrator TX3LPaxmHKxFdv7VOQHJ (ElevenLabs v3) at natural speed, expressive; NO music (owner's choice); realistic licensed sound effects "
         "as named in the shot plan")


def script_story(s):
    """A script (narration + shot plan) as the story gate's material: the same fields pipeline.py storygate sends
    for a finished storyboard, with the plan lines (which carry camera, caption and sound) as the shots."""
    return {"title": s["title"], "logline": s.get("logline", ""), "on_screen_label": "A fictional story",
            "narration": re.split(r"(?<=[.!?])\s+", s["narration"].strip()), "shots": list(s.get("plan", [])),
            "audio": AUDIO}


def reasons(v):
    """The gate's rejection as the writer's to-do list."""
    out = [f"THE PRE-PRODUCTION STORY GATE REJECTED THIS STORY: {v.get('score')}/100 (bar 60; reviews "
           f"{v.get('scores')}). Failed checks: {', '.join(v.get('hard_fails', [])) or 'none, but the score is too low'}"
           f"{'; weaknesses: ' + ', '.join(v['weaknesses']) if v.get('weaknesses') else ''}.",
           "You MUST resolve every point below in the STORY itself (the rule, the motive, a fact planted early, an "
           "escalation step, the ending), not by rewording or by arguing with the reviewers. If the reviewers find holes "
           "in the MECHANISM (why X causes Y), do not patch it with more facts: rebuild the mechanism around the same "
           "hook so it needs FEWER links, each one obvious (\"why doesn't someone just...?\" must have no answer). "
           "Make the stakes concrete by ~6 s: what can go wrong, for whom. The ending must cost or reward the "
           "protagonist because of their own decision. Then retell it to yourself in five 'because' sentences: if one "
           "is missing or a viewer could ask \"why not just...?\", it is not fixed yet."]
    for k, r in (v.get("reasons") or {}).items():
        out.append(f"- {k}: {r[:700]}")
    out.append("What the three reviewers would change:\n" + str(v.get("notes", ""))[:3000])
    for i, d in enumerate(v.get("diagnosis") or [], 1):       # where attention drops, what to cut, what is predictable
        if d:
            out.append(f"Reviewer {i}: attention drops at {str(d.get('attention_drop', '-'))[:300]}; cut: "
                       f"{'; '.join(d.get('cut_lines') or []) [:300] or '-'}; predictable: "
                       f"{'; '.join(d.get('predictable') or [])[:300] or '-'}")
    return "\n".join(out)


def best_idea(ai, c, cfg, note, log=print):
    """The alternative concept: 10 new concepts judged by the independent reviewer (ai.concepts, up to 2 batches);
    the best one that PASSED. None if none passed: a weak concept is never scripted (owner 2026-12-16)."""
    ranked = ai.concepts(c, cfg, note=note)
    for x in ranked:
        log(f"concept review: \"{x['title']}\": {x['score']} "
            f"{'PASS' if x['review']['pass'] else 'FAIL ' + ', '.join(x['review']['hard_fails'])}")
    return ranked[0] if ranked and ranked[0]["review"]["pass"] else None


def loop(ai, c, cfg, e, idea, log=print, prior=None):
    """Run the bounded story loop for episode e (its latest script). Returns {ok, script, idea (a NEW idea when the
    alternative concept was used, else None), verdict, attempts}. prior = the story gate's verdict on this script's
    STORYBOARD (it failed there): the story editor corrects the script with those reasons, no new first review."""
    attempts = []

    def gate(s, label):
        v = ai.story_gate(script_story(s))
        attempts.append({"label": label, "title": s["title"], "score": v["score"], "scores": v.get("scores"),
                         "hard_fails": v["hard_fails"], "pass": v["pass"], "at": int(time.time())})
        log(f"story gate [{label}] \"{s['title']}\": {v['score']}/100 {v.get('scores')} "
            f"{'PASS' if v['pass'] else 'FAIL ' + ', '.join(v['hard_fails'])}")
        return v

    def correct(idea, base, v, label):
        s = ai.script(idea, {"id": e["id"], "scripts": [base]}, notes=reasons(v))
        return s, gate(s, label)

    s = e["scripts"][-1]
    v = prior or gate(s, "script")
    if not v["pass"] and v.get("salvageable", True):      # a fundamentally weak premise is abandoned, never rewritten
        s, v = correct(idea, s, v, "correction")
    elif not v["pass"]:
        log("the reviewers judged the premise itself unsalvageable: abandoned without a rewrite")
    if v["pass"]:
        return {"ok": True, "script": s, "idea": None, "verdict": v, "attempts": attempts}
    why = "; ".join(f"{k}: {r[:200]}" for k, r in (v.get("reasons") or {}).items()) or f"score {v['score']}"
    note = (f"ALTERNATIVE CONCEPT for this production slot. The story \"{s['title']}\" was REJECTED by the story gate "
            f"after a correction ({why}). Pitch completely different premises: another setting, protagonist, rule and "
            f"kind of ending, each with an airtight cause-and-effect chain.")
    new = best_idea(ai, c, cfg, note, log)
    if not new:
        log("alternative concept: no new concept passed the independent concept review")
        return {"ok": False, "script": s, "idea": None, "verdict": v, "attempts": attempts}
    s = ai.script(new, {"id": e["id"], "scripts": []})
    v = gate(s, "alternative")
    if not v["pass"] and v.get("salvageable", True):
        s, v = correct(new, s, v, "alternative correction")
    return {"ok": v["pass"], "script": s, "idea": new if v["pass"] else None, "verdict": v, "attempts": attempts}


def why_text(res):
    v = res["verdict"]
    lines = [f"Story gate: {v.get('score')}/100 (bar 60; reviews {v.get('scores')}) after one correction and one "
             f"alternative concept. Failed: {', '.join(v.get('hard_fails', [])) or 'score too low'}."]
    lines += [f"- {a['label']}: \"{a['title']}\" {a['score']}" for a in res["attempts"]]
    lines += [f"- {k}: {r[:300]}" for k, r in (v.get("reasons") or {}).items()]
    return "\n".join(lines)


def main(argv):
    from produce import slug_for
    eid, dry = argv[0], (argv[2] if len(argv) > 2 and argv[1] == "--dry" else None)
    from cli import studio
    st = studio()
    c = st.ch(st.store.load())
    e = c["episodes"][eid]
    last = e["scripts"][-1]
    if not dry and ((last.get("story_gate") or {}).get("pass") or e.get("story_gate_at")):
        print("story already passed (or the owner approved it by hand): no new review")
        return 0
    idea = c["ideas"].get(e.get("idea"), {"title": e["title"]})
    try:
        res = loop(ClaudeAI(max_turns=20, timeout=900), c, st.cfg, e, idea,
                   prior=(last.get("story_gate") or {}).get("board_verdict"))
    except ClaudeLimit as ex:
        if not dry:
            from claude_run import report_limit
            report_limit("storyscript", ex.reset, str(ex), False)
        return 75
    if dry:
        Path(dry).mkdir(parents=True, exist_ok=True)
        (Path(dry) / f"story_loop_{eid}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
        print(json.dumps({k: res[k] for k in ("ok", "attempts")}, indent=1, ensure_ascii=False))
        print(json.dumps(res["script"], indent=1, ensure_ascii=False))
        return 0 if res["ok"] else 1
    if not res["ok"]:
        Path(os.environ.get("RUNNER_TEMP", "/tmp"), "why.txt").write_text(why_text(res))

    def f(state, ch, out):
        ep = ch["episodes"][eid]
        ep.setdefault("story_attempts", []).extend(res["attempts"])
        if not res["ok"]:
            return
        s = res["script"]
        mark = {"pass": True, "score": res["verdict"]["score"], "scores": res["verdict"].get("scores")}
        if s is last or s == ep["scripts"][-1]:
            ep["scripts"][-1]["story_gate"] = mark
            return
        s.update(cost=st.estimate(s), created=int(time.time()), story_gate=mark)
        ep["scripts"].append(s)
        old = ep["title"]
        ep["title"] = s["title"]
        if res["idea"]:                                # the alternative concept replaces the rejected one
            nid = f"i{len(ch['ideas']) + 1}"
            while nid in ch["ideas"]:
                nid = f"i{int(nid[1:]) + 1}"
            ch["ideas"][nid] = dict(res["idea"], id=nid, status="produced", created=int(time.time()))
            ep["idea"] = nid
            ep["slug"] = slug_for(s["title"], eid)
            st.event(ep, f"story gate: \"{old}\" rejected after a correction; alternative \"{s['title']}\" passed "
                         f"({mark['score']})")
            out.append(("send", f"📝 Story gate: \"{old}\" was rejected (weak cause and effect, even after one "
                                f"correction), so the studio wrote one alternative concept instead: \"{s['title']}\" "
                                f"passed ({mark['score']}/100, bar 60). Production continues.", None))
        else:
            st.event(ep, f"story gate: corrected script passed ({mark['score']})")
    st.txn(f, f"studio: {eid} story loop")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
