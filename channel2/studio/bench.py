"""Text-only story benchmark (owner, 2026-12-16): no voice, no render, no publishing, nothing written to the studio
state. 10 new concepts from the writer -> the independent reviewer judges each (problems, premise salvageable, score)
-> scripts for every concept that passed (at least the top 3 by reviewer score, at most 5) -> the full story gate
(3 reviews, median, bar 75) on each script, one correction only when the reviewers call the premise salvageable.

    STUDIO_STATE_FILE=state.json python3 channel2/studio/bench.py OUT_DIR
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from ai import ClaudeAI  # noqa: E402
from cli import studio  # noqa: E402
from story import reasons, script_story  # noqa: E402


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    st = studio()
    c = st.ch(st.store.load())
    ai = ClaudeAI(max_turns=20, timeout=900)
    concepts = ai.concepts(c, st.cfg, rounds=1)
    res = {"concepts": concepts, "scripts": []}
    picks = [x for x in concepts if x["review"]["pass"]][:5]
    picks += [x for x in concepts if x not in picks][:max(0, 3 - len(picks))]
    for x in picks:
        s = ai.script(x, {"id": "bench", "scripts": []})
        v = ai.story_gate(script_story(s))
        row = {"concept": x["title"], "concept_pass": x["review"]["pass"], "script": s, "verdict": v}
        if not v["pass"] and v.get("salvageable", True):
            s2 = ai.script(x, {"id": "bench", "scripts": [s]}, notes=reasons(v))
            row.update(corrected=s2, corrected_verdict=ai.story_gate(script_story(s2)))
        res["scripts"].append(row)
        (out / "bench.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    lines = ["# Story benchmark", "", "## 10 concepts (independent review)", ""]
    for i, x in enumerate(concepts, 1):
        r = x["review"]
        lines += [f"{i}. **{x['title']}**: reviewer {x['score']} (writer {x.get('writer_score')}): "
                  f"{'PASS' if r['pass'] else 'REJECTED (' + ', '.join(r['hard_fails']) + ')'}"
                  f"{'' if r.get('salvageable', True) else ', premise unsalvageable'}",
                  f"   - Q: {x.get('question')}", f"   - {x['concept']}"]
        lines += [f"   - problem: {p}" for p in r.get("problems", [])[:4]]
    lines += ["", "## Scripts + story gate (3 reviews, median, bar 75)", ""]
    for row in res["scripts"]:
        for tag, s, v in (("v1", row["script"], row["verdict"]),
                          ("corrected", row.get("corrected"), row.get("corrected_verdict"))):
            if not s:
                continue
            lines += [f"### {s['title']} ({tag}): {v['score']} {v.get('scores')} "
                      f"{'PASS' if v['pass'] else 'FAIL ' + ', '.join(v['hard_fails'])}", "", s["narration"], ""]
            lines += [f"- problem: {p}" for p in v.get("problems", [])[:6]] + [""]
    (out / "bench.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
