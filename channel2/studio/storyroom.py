"""The Stick Happens storytelling department (owner, 2026-12-16: "a permanent storytelling engine").

    python3 channel2/studio/storyroom.py test [--n 20] [--k 5]      20 concepts -> review -> the best 5 developed into
                                                                    scripts -> reviewed -> sent on Telegram for approval
    python3 channel2/studio/storyroom.py replenish                  top up the bank within limits (only after the
                                                                    owner approved the first batch)
    python3 channel2/studio/storyroom.py status                     the bank in numbers
    python3 channel2/studio/storyroom.py dry OUT [--n 20] [--k 5]   the test run without the state or Telegram

The writers' room: seven lenses (comedy, mystery, adventure, suspense, emotional, invention, extraordinary) pitch in
ONE structured call (`prompts/room_concepts.md`, reading `channel2/storyroom/KNOWLEDGE.md`); the independent story
gate judges every pitch (idea mode); the best are written by the script writer (Opus via C2_SCRIPT_MODEL) and judged
by three independent reviews with the diagnosis (attention drop, lines to cut, predictable beats, does the ending
reward, why produce it); one correction when the premise is salvageable. Nothing is rendered here.

THE STORY BANK lives in the studio state (`channels.c2.storybank`, git branch studio-state): every concept (with its
lens, shape, tone, hook and ending type), the reserve of scripts, what was used, rejected and published, with
duplicate detection. Status: concept -> (developed) review -> approved -> used; or rejected. Daily production offers
approved reserve scripts first (listen.py) and uses the reserve script as-is (it already passed the gate). Until the
owner approves the first batch nothing enters production automatically; after that, scripts that pass the gate are
approved automatically (`auto_approve`). Targets: 100 unused concepts, 30 approved scripts; replenishment is capped
per session (20 concepts, 3 scripts) to stay inside the shared Claude limits.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from ai import CONCEPT, ClaudeAI, ClaudeLimit, gate_verdict, history, validate  # noqa: E402

LENSES = ["comedy", "mystery", "adventure", "suspense", "emotional", "invention", "extraordinary"]
SHAPES = ["challenge", "invention", "con", "mystery", "rescue", "suspense", "emotional", "extraordinary"]
TARGET_CONCEPTS, TARGET_SCRIPTS = 100, 30
SESSION_CONCEPTS, SESSION_SCRIPTS = 20, 3
BANNED = re.compile(r"\b(mayors?|boss(es)?|landlords?|rent|wages?|salar(y|ies)|fired|revenge|council|bonus(es)?|"
                    r"paychecks?|fines?|fined)\b", re.I)
JOB_TITLE = re.compile(r"^the [a-z ]{3,30} who ", re.I)          # "The [Job] Who [Did One Odd Thing]"
STOP = set("a an the of to in on at by for and or but with from his her their its it is was were be he she they "
           "we you i who what that this one into out up down over after before as so than then just".split())

ROOM_CONCEPT = {**CONCEPT, "required": CONCEPT["required"] + ["lens", "shape", "tone", "hook_type", "ending_type"],
                "properties": {**CONCEPT["properties"], "lens": {"type": "string", "enum": LENSES},
                               "shape": {"type": "string", "enum": SHAPES}, "tone": {"type": "string"},
                               "hook_type": {"type": "string"}, "ending_type": {"type": "string"}}}


def room_schema(n):
    return {"type": "object", "required": ["ideas"],
            "properties": {"ideas": {"type": "array", "minItems": n, "maxItems": n, "items": ROOM_CONCEPT}}}


def words(x):
    t = " ".join(str(x.get(k, "")) for k in ("title", "hook", "question", "concept"))
    return {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2}


def similarity(a, b):
    wa, wb = words(a), words(b)
    return len(wa & wb) / max(1, len(wa | wb))


def banned(x):
    t = f"{x.get('title', '')} {x.get('hook', '')} {x.get('concept', '')}"
    return bool(BANNED.search(t) or JOB_TITLE.match(x.get("title", "")))


def check_room(n):
    def chk(res):
        errs = validate(res, room_schema(n))
        if errs:
            return errs
        ideas = res["ideas"]
        if len({i["title"].strip().lower() for i in ideas}) < n:
            errs.append("$.ideas has duplicate titles")
        if len({i["lens"] for i in ideas}) < min(7, n):
            errs.append("use every one of the seven lenses")
        bad = [i["title"] for i in ideas if banned(i)]
        if bad:
            errs.append(f"banned pattern (mayor/boss/money/revenge/fired, or a 'The [Job] Who...' title): {bad}")
        return errs
    return chk


# ------------------------------------------------------------------ the bank (inside the studio state)
def bank_of(c):
    b = c.setdefault("storybank", {})
    b.setdefault("items", {})
    b.setdefault("counter", 0)
    b.setdefault("auto_approve", False)
    b.setdefault("batches", [])
    return b


def counts(b):
    from collections import Counter
    return Counter(x["status"] for x in b["items"].values())


def known(c):
    """Everything a new concept must not duplicate: the bank, episodes, ideas."""
    out = [x for x in bank_of(c)["items"].values()]
    out += [{"title": e.get("title", "")} for e in c.get("episodes", {}).values()]
    out += [{"title": i.get("title", ""), "hook": i.get("hook", ""), "concept": i.get("concept", "")}
            for i in c.get("ideas", {}).values()]
    return out


def dedupe(cands, c, th=0.45):
    """Drop candidates that are near-duplicates of the bank/history or of each other. Returns (kept, dropped)."""
    seen, kept, dropped = known(c), [], []
    for x in cands:
        twin = next((y for y in seen + kept if y.get("title", "").strip().lower() == x["title"].strip().lower()
                     or similarity(x, y) >= th), None)
        (dropped if twin else kept).append(x if not twin else dict(x, duplicate_of=twin.get("title", "")))
    return kept, dropped


def add(b, item, status):
    b["counter"] += 1
    sid = f"s{b['counter']}"
    b["items"][sid] = dict(item, id=sid, status=status, created=int(time.time()))
    return sid


ROOM_OFF = ("Story room suspended by the owner (2026-12-20): the first stories come in by hand (/script); "
            "nothing is generated until the owner turns it back on (/bank room on).")


def manual_script(b, title, text, by):
    """An owner-submitted script (/script, owner 2026-12-20). Status 'manual': never picked by automatic production;
    Claude turns it into storyboard + animation by hand and explains any change it makes."""
    words = len(re.sub(r"\[[^\]]*\]", " ", text).split())
    return add(b, {"title": title, "source": "owner", "by_owner": by, "words": words,
                   "script": {"title": title, "narration": text}}, "manual"), words


def reserve_ideas(c, n=5):
    """Approved reserve scripts, best first, shaped as studio ideas (listen.py offers these before generating)."""
    b = bank_of(c)
    ok = sorted((x for x in b["items"].values() if x["status"] == "approved" and x.get("script")),
                key=lambda x: -(x.get("script_gate") or {}).get("score", 0))[:n]
    return [{k: x.get(k) for k in ("title", "hook", "question", "concept", "why", "visuals", "cost")}
            | {"score": (x.get("script_gate") or {}).get("score", 0), "bank_id": x["id"], "lens": x.get("lens")}
            for x in ok]


def bank_script(c, idea):
    """The reserve script for an idea that came from the bank (or None)."""
    x = bank_of(c)["items"].get((idea or {}).get("bank_id") or "")
    if not x or x["status"] not in ("approved", "used") or not x.get("script"):
        return None
    g = x.get("script_gate") or {}
    return dict(x["script"], story_gate={"pass": True, "score": g.get("score"), "scores": g.get("scores"),
                                         "from_bank": x["id"]},
                tags={k: x.get(k) for k in ("lens", "shape", "tone", "hook_type", "ending_type")})


def mark_used(c, idea, eid):
    x = bank_of(c)["items"].get((idea or {}).get("bank_id") or "")
    if x and x["status"] == "approved":
        x.update(status="used", used_by=eid, used_at=int(time.time()))


# ------------------------------------------------------------------ the room
def pitch(ai, c, cfg, n, note=""):
    titles = "; ".join(x["title"] for x in bank_of(c)["items"].values())[:4000] or "(empty)"
    p = ((HERE / "prompts/room_concepts.md").read_text().replace("{N}", str(n)).replace("{HISTORY}", history(c, cfg))
         .replace("{BANK}", titles).replace("{NOTE}", note or "-"))
    return ai.run("concepts-room", p, room_schema(n), check_room(n))["ideas"]


def review_concepts(ai, ideas):
    out = []
    for s in range(0, len(ideas), 10):                 # the reviewer judges at most 10 pitches per call
        part = ideas[s:s + 10]
        raw = ai.idea_gate(part)
        for i, idea in enumerate(part):
            v = gate_verdict(next((r for r in raw if r.get("index") == i + 1), {}))
            out.append(dict(idea, writer_score=idea.get("score"), score=v["score"], review=v))
    out.sort(key=lambda x: (not x["review"]["pass"], -x["score"]))
    return out


def develop(ai, concept, log=print):
    """Script + three reviews + one correction if the premise is salvageable. Returns (script, verdict, attempts)."""
    from story import reasons, script_story
    ep = {"id": f"bank-{re.sub(r'[^a-z0-9]+', '-', concept['title'].lower())[:30]}", "scripts": []}
    idea = {k: concept.get(k) for k in ("title", "hook", "question", "concept", "why", "visuals", "lens", "shape",
                                         "tone", "ending_type")}
    s = ai.script(idea, ep)
    v = ai.story_gate(script_story(s))
    tries = [v["score"]]
    log(f"  script \"{s['title']}\": {v['score']} {v.get('scores')} pass={v['pass']}")
    if not v["pass"] and v.get("salvageable", True):
        ep["scripts"] = [s]
        s2 = ai.script(idea, ep, reasons(v))
        v2 = ai.story_gate(script_story(s2))
        tries.append(v2["score"])
        log(f"  corrected \"{s2['title']}\": {v2['score']} {v2.get('scores')} pass={v2['pass']}")
        if v2["pass"] or v2["score"] >= v["score"]:
            s, v = s2, v2
    return s, v, tries


def gate_summary(v):
    d = [x for x in (v.get("diagnosis") or []) if x]
    return {"pass": v["pass"], "score": v["score"], "scores": v.get("scores"), "hard_fails": v.get("hard_fails"),
            "weaknesses": v.get("weaknesses"), "problems": (v.get("problems") or [])[:8],
            "attention_drop": [x.get("attention_drop") for x in d], "cut_lines": [l for x in d for l in x.get("cut_lines") or []][:6],
            "predictable": [l for x in d for l in x.get("predictable") or []][:4],
            "ending_rewards": [x.get("ending_rewards") for x in d], "why_produce": [x.get("why_produce") for x in d]}


def session(ai, c, cfg, n, k, note="", log=print):
    """One writers' room session, pure (no state, no Telegram): returns everything to store and report."""
    raw = pitch(ai, c, cfg, n, note)
    kept, dropped = dedupe(raw, c)
    log(f"{len(raw)} pitched, {len(dropped)} near-duplicates dropped")
    ranked = review_concepts(ai, kept)
    for x in ranked:
        log(f"concept [{x['lens']}] \"{x['title']}\": {x['score']} pass={x['review']['pass']}")
    devs = []
    for x in ranked[:k]:
        try:
            s, v, tries = develop(ai, x, log)
        except ClaudeLimit:
            raise
        except Exception as e:  # noqa: BLE001 - one broken script must not lose the session
            log(f"  development failed: {type(e).__name__}: {e}")
            continue
        devs.append({"concept": x, "script": s, "gate": gate_summary(v), "tries": tries})
    return {"ranked": ranked, "dropped": dropped, "developed": devs}


def store_session(c, res, status_dev, batch):
    b = bank_of(c)
    dev_titles = {d["concept"]["title"] for d in res["developed"]}
    for x in res["ranked"]:
        if x["title"] in dev_titles:
            continue
        add(b, {**_meta(x), "batch": batch}, "concept" if x["review"]["pass"] else "rejected")
    for x in res["dropped"]:
        add(b, {**_meta(x), "batch": batch, "why_rejected": f"near-duplicate of {x.get('duplicate_of')}"}, "rejected")
    ids = []
    for d in res["developed"]:
        st = status_dev if d["gate"]["pass"] else "rejected"
        ids.append(add(b, {**_meta(d["concept"]), "batch": batch, "script": d["script"], "script_gate": d["gate"],
                           "tries": d["tries"]}, st))
    b["batches"].append({"id": batch, "at": int(time.time()), "developed": ids})
    return ids


def _meta(x):
    keep = ("title", "hook", "question", "concept", "why", "visuals", "cost", "lens", "shape", "tone", "hook_type",
            "ending_type", "writer_score", "score", "duplicate_of")
    out = {k: x.get(k) for k in keep if x.get(k) is not None}
    rv = x.get("review") or {}
    out["concept_review"] = {"pass": rv.get("pass"), "score": rv.get("score"), "problems": (rv.get("problems") or [])[:4],
                             "salvageable": rv.get("salvageable")}
    return out


def story_card(n, x):
    g, s = x.get("script_gate") or {}, x.get("script") or {}
    drop = next((a for a in g.get("attention_drop") or [] if a), "none named")
    why = next((a for a in g.get("why_produce") or [] if a), "")
    end = next((e for e in g.get("ending_rewards") or [] if e), {})
    return (f"📖 STORY {n} ({x['id']}) · {x.get('lens')} · {x.get('shape')} · {x.get('tone')}\n"
            f"\"{s.get('title') or x['title']}\"  ·  reviewers {g.get('score')}/100 {g.get('scores')}\n"
            f"Question: {x.get('question', '')}\n\n{s.get('narration', '')}\n\n"
            f"Why produce it: {why}\n"
            f"Ending rewards the viewer: {'yes' if end.get('ok') else 'not fully'}: {end.get('note', '')}\n"
            f"Where attention could drop: {drop}\n"
            + (f"Weaknesses: {', '.join(g.get('weaknesses') or [])}\n" if g.get("weaknesses") else ""))


# ------------------------------------------------------------------ commands
def _studio():
    from cli import studio
    return studio()


def cmd_test(n, k):
    st = _studio()
    c = st.ch(st.store.load())
    if bank_of(c).get("room_off"):
        print(ROOM_OFF)
        return 0
    res = session(ClaudeAI(max_turns=20, timeout=900), c, st.cfg, n, k)
    batch = f"b{time.strftime('%Y%m%d-%H%M', time.gmtime())}"

    def f(state, ch, out):
        out.clear()                                  # a retried transaction must not send twice
        ids = store_session(ch, res, "review", batch)
        b = bank_of(ch)
        items = [b["items"][i] for i in ids if b["items"][i]["status"] == "review"]
        items.sort(key=lambda x: -(x.get("script_gate") or {}).get("score", 0))
        cnt = counts(b)
        head = (f"🗂 STORY ROOM: first test batch. {len(res['ranked']) + len(res['dropped'])} concepts pitched by 7 "
                f"writer lenses, {sum(1 for x in res['ranked'] if x['review']['pass'])} passed the independent "
                f"review, the best {len(res['developed'])} were written and reviewed again (3 reviews each). "
                f"{len(items)} are ready for you below. Nothing is rendered until you approve.\n"
                f"Approve: /bank approve {' '.join(x['id'] for x in items) or '-'} (or some of them)\n"
                f"Reject: /bank reject <id>.  Bank: {dict(cnt)}")
        out.append(("send", head, None))
        for i, x in enumerate(items, 1):
            out.append(("send", story_card(i, x), None))
        if not items:
            out.append(("send", "None of the developed scripts passed the story gate; their reviews are in the bank "
                                 "(/bank). I'll report what failed.", None))
    st.txn(f, f"studio: story room batch {batch}")
    return 0


def cmd_replenish():
    st = _studio()
    c = st.ch(st.store.load())
    b = bank_of(c)
    cnt = counts(b)
    if b.get("room_off"):
        print(ROOM_OFF)
        return 0
    if not b.get("auto_approve"):
        print("waiting for the owner to approve the first batch: no automatic replenishment yet")
        return 0
    need_c = cnt.get("concept", 0) < TARGET_CONCEPTS
    need_s = cnt.get("approved", 0) < TARGET_SCRIPTS
    if not (need_c or need_s):
        print("bank full")
        return 0
    k = SESSION_SCRIPTS if need_s else 0
    res = session(ClaudeAI(max_turns=20, timeout=900), c, st.cfg, SESSION_CONCEPTS if need_c else 7, k)
    batch = f"r{time.strftime('%Y%m%d-%H%M', time.gmtime())}"
    st.txn(lambda state, ch, out: store_session(ch, res, "approved", batch), f"studio: story room {batch}")
    print(json.dumps(dict(counts(bank_of(st.ch(st.store.load())))), indent=1))
    return 0


def cmd_dry(out, n, k):
    st = _studio()
    c = st.ch(st.store.load())
    res = session(ClaudeAI(max_turns=20, timeout=900), c, st.cfg, n, k)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "room.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["test", "replenish", "status", "dry"])
    ap.add_argument("out", nargs="?")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "test":
            return cmd_test(a.n, a.k)
        if a.cmd == "replenish":
            return cmd_replenish()
        if a.cmd == "dry":
            return cmd_dry(a.out, a.n, a.k)
        st = _studio()
        print(json.dumps(dict(counts(bank_of(st.ch(st.store.load())))), indent=1))
        return 0
    except ClaudeLimit as e:
        print(f"Claude usage limit (resets {e.reset}): stopped; nothing half-written was stored")
        return 75


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
