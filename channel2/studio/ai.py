"""Ideas and scripts, written by Claude Code (the CLAUDE_CODE_OAUTH_TOKEN the daily bot already uses: your existing
plan, no extra charge) with web research.

Structured output, never hand-written JSON files (fix of 2026-12-07: scripts failed with "JSONDecodeError:
Expecting ':' delimiter" because Claude wrote the JSON file itself and a quote inside the narration/sources broke
it). Now:
1. `claude -p --output-format json --json-schema SCHEMA`: the CLI returns the answer as `structured_output`,
   validated against the schema by the CLI itself; no escaping is left to the model.
2. Whatever comes back is parsed defensively (`parse_json_text`: markdown fences, prose around the object, raw
   control characters, trailing commas, truncation detection) and validated again here (`validate`) before it
   reaches the bot. Nothing unvalidated goes to the next stage.
3. Controlled repair: an invalid/malformed/truncated answer gets at most two REPAIR passes that keep the content
   (research, sources, wording) and fix only the format or the listed problems. No new research.
4. If it still fails, AIError carries the best draft; the job keeps it, and the next attempt starts from that draft
   (repair first), so research is not thrown away.
5. Every raw answer is saved through `debug(name, text)` (the listener stores them on the studio-state branch under
   debug/) so failures can be inspected.
MockAI returns canned results for tests and dry runs."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]

IDEA = {"type": "object", "required": ["title", "hook", "concept", "why", "visuals", "cost", "score"],
        "properties": {"title": {"type": "string", "minLength": 8, "maxLength": 100},
                       "hook": {"type": "string", "minLength": 8}, "concept": {"type": "string", "minLength": 20},
                       "why": {"type": "string", "minLength": 10}, "visuals": {"type": "string", "minLength": 10},
                       "cost": {"type": "string", "minLength": 3},
                       "score": {"type": "integer", "minimum": 0, "maximum": 100}}}
IDEAS_SCHEMA = {"type": "object", "required": ["ideas"],
                "properties": {"ideas": {"type": "array", "minItems": 5, "maxItems": 5, "items": IDEA}}}
CONCEPT = {**IDEA, "required": IDEA["required"] + ["question"],
           "properties": {**IDEA["properties"], "question": {"type": "string", "minLength": 10}}}
CONCEPTS_SCHEMA = {"type": "object", "required": ["ideas"],      # hybrid (owner 2026-12-16): 10 different concepts
                   "properties": {"ideas": {"type": "array", "minItems": 10, "maxItems": 10, "items": CONCEPT}}}
SCRIPT_SCHEMA = {
    "type": "object",
    "required": ["title", "narration", "voice_text", "plan", "sources", "youtube_title", "youtube_description",
                 "hashtags"],
    "properties": {
        "title": {"type": "string", "minLength": 8, "maxLength": 100},
        "narration": {"type": "string", "minLength": 400},
        "voice_text": {"type": "string", "minLength": 400},
        "plan": {"type": "array", "minItems": 8, "maxItems": 24, "items": {"type": "string", "minLength": 10}},
        "sources": {"type": "array", "minItems": 3, "items": {
            "type": "object", "required": ["claim", "url"],
            "properties": {"claim": {"type": "string", "minLength": 3},
                           "url": {"type": "string", "pattern": "^https?://"}}}},
        "youtube_title": {"type": "string", "minLength": 8, "maxLength": 100},
        "youtube_description": {"type": "string", "minLength": 20},
        "hashtags": {"type": "array", "minItems": 1, "items": {"type": "string", "pattern": "^#"}},
    }}
STICK_SCRIPT_SCHEMA = {
    "type": "object",
    "required": ["title", "plan", "kit", "cast", "key_object", "youtube_title", "youtube_description", "hashtags"],
    "properties": {
        "title": {"type": "string", "minLength": 8, "maxLength": 100},
        "plan": {"type": "array", "minItems": 8, "maxItems": 14, "items": {"type": "string", "minLength": 10}},
        "kit": {"type": "string", "enum": ["forest", "river", "house", "nightroom", "street"]},
        "cast": {"type": "array", "minItems": 2, "items": {"type": "string", "enum": ["sam", "lou", "mia", "gus", "clone"]}},
        "key_object": {"type": "string", "enum": ["cookie", "jar", "trophy", "star", "ball", "donut", "gem", "potion", "key", "crown", "remote", "candle", "map", "letter", "gift"]},
        "youtube_title": {"type": "string", "minLength": 8, "maxLength": 100},
        "youtube_description": {"type": "string", "minLength": 20},
        "hashtags": {"type": "array", "minItems": 1, "items": {"type": "string", "pattern": "^#"}},
    }}


HYBRID_SCRIPT_SCHEMA = {
    "type": "object",
    "required": ["title", "logline", "narration", "voice_text", "plan", "youtube_title", "youtube_description", "hashtags"],
    "properties": {
        "title": {"type": "string", "minLength": 8, "maxLength": 100},
        "logline": {"type": "string", "minLength": 40},
        "narration": {"type": "string", "minLength": 250},
        "voice_text": {"type": "string", "minLength": 250},
        "plan": {"type": "array", "minItems": 8, "maxItems": 20, "items": {"type": "string", "minLength": 10}},
        "assets_needed": {"type": "array", "items": {"type": "string"}},
        "youtube_title": {"type": "string", "minLength": 8, "maxLength": 100},
        "youtube_description": {"type": "string", "minLength": 20},
        "hashtags": {"type": "array", "minItems": 1, "items": {"type": "string", "pattern": "^#"}},
    }}
HYBRID_WORDS = (70, 95)         # hybrid narration: 30-40 s at Joey 1.0x (~150 wpm; demo 2: 95 words = 39.9 s incl. the 1.8 s end hold)
CTA = re.compile(r"subscribe|like and|follow for|link in bio|comment below")


def engine(cfg=None):
    """The channel's production engine (channels.json c2.engine): 'hybrid' (narrated 2D stickmen in 3D sets, owner
    2026-12-15), 'stickman' (wordless, retired), 'history' (archived), ..."""
    cfg = cfg or json.loads((HERE / "channels.json").read_text())["channels"]["c2"]
    return cfg.get("engine", "puppet")


def check_stick_script(s):
    errs = validate(s, STICK_SCRIPT_SCHEMA)
    if not errs and "sam" not in s["cast"]:
        errs.append("$.cast must include sam (the hero)")
    if not errs and re.search(r"subscribe|like and|follow for|link in bio", json.dumps(s).lower()):
        errs.append("no call to action anywhere (stickman videos are wordless, no overlay, no CTA)")
    return errs


def same_words(narration, voice_text):
    """'' if voice_text is the narration's exact words plus [tags], else the first difference."""
    plain = lambda x: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\[[^\]]*\]", " ", x.lower())).split()
    a, b = plain(narration), plain(voice_text)
    if a == b:
        return ""
    diff = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return (f"$.voice_text must be the narration's exact words plus [tags] (first difference at word "
            f"{diff}: {' '.join(a[diff:diff + 4])!r} vs {' '.join(b[diff:diff + 4])!r})")


def check_hybrid_script(s):
    """Narrated hybrid stickman story (owner 2026-12-15): 30-40 s, no sources (fiction), no call to action."""
    errs = validate(s, HYBRID_SCRIPT_SCHEMA)
    if errs:
        return errs
    n = len(s["narration"].split())
    if not HYBRID_WORDS[0] <= n <= HYBRID_WORDS[1]:
        errs.append(f"$.narration has {n} words, needs {HYBRID_WORDS[0]}-{HYBRID_WORDS[1]} (30-40 s at 1.0x)")
    d = same_words(s["narration"], s["voice_text"])
    if d:
        errs.append(d)
    if CTA.search((s["narration"] + " " + s["youtube_description"]).lower()):
        errs.append("no call to action anywhere (no like/subscribe overlay or spoken CTA on stickman videos)")
    return errs


WORDS = (110, 160)              # narration words: ~60 s at Joey's 135-150 wpm (creative guide: 120-140)


class AIError(Exception):
    def __init__(self, msg, draft=None):
        super().__init__(msg)
        self.draft = draft


class ClaudeLimit(Exception):
    """The Claude plan's usage limit (the 5-hour or weekly limit of the subscription behind CLAUDE_CODE_OAUTH_TOKEN,
    shared with the user's own Claude Code sessions). Not a failure: wait until `reset` (epoch s) and resume."""
    def __init__(self, text, reset):
        super().__init__(text)
        self.reset = reset


LIMIT_RE = re.compile(r"(hit your [^\n]{0,40}limit|usage limit reached|rate_limit_error|Claude AI usage limit)", re.I)


def limit_reset(text, now=None):
    """None if `text` is not a usage-limit message; else the reset time (epoch s, +5 min margin). Understands
    "You've hit your 5-hour limit · resets 1:20am (UTC)", "resets Dec 10, 5pm (Europe/London)" and the old
    "Claude AI usage limit reached|1765400000". Unparseable = in 60 minutes."""
    import time as _t
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    if not text or not LIMIT_RE.search(text):
        return None
    now = _t.time() if now is None else now
    m = re.search(r"limit reached\|(\d{10})", text)
    if m:
        return int(m[1]) + 300
    m = re.search(r"resets\s+(?:([A-Z][a-z]{2})\s+(\d{1,2}),?\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\s*(?:\(([^)]+)\))?",
                  text, re.I)
    if not m:
        return int(now) + 3600
    try:
        tz = ZoneInfo(m[6] or "UTC")
    except Exception:
        tz = ZoneInfo("UTC")
    h = int(m[3]) % 12 + (12 if m[5].lower() == "pm" else 0)
    base = datetime.fromtimestamp(now, tz)
    if m[1]:
        d = datetime.strptime(f"{m[1]} {m[2]} {base.year}", "%b %d %Y").replace(tzinfo=tz)
        t = d.replace(hour=h, minute=int(m[4] or 0))
        if t.timestamp() < now - 86400:
            t = t.replace(year=base.year + 1)
    else:
        t = base.replace(hour=h, minute=int(m[4] or 0), second=0, microsecond=0)
        if t.timestamp() <= now:
            t += timedelta(days=1)
    return int(t.timestamp()) + 300


class Truncated(ValueError):
    pass


# ------------------------------------------------------------------ parsing and validation (pure, tested)
def _balance(s):
    """Depth of unclosed {[ and whether a string is left open (ignoring brackets inside strings)."""
    depth, in_str, esc = 0, False, False
    for ch in s:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
    return depth, in_str


def parse_json_text(text):
    """Text that should hold one JSON value -> the value. Handles markdown fences, prose before/after, a BOM, raw
    newlines/tabs inside strings and trailing commas. Raises Truncated for a cut-off answer, ValueError otherwise."""
    if not isinstance(text, str):
        return text
    t = text.strip().lstrip("﻿")
    m = re.search(r"```(?:json)?\s*(.*?)(?:```|$)", t, re.S)
    if m and "{" in m.group(1):
        t = m.group(1).strip()
    starts = [i for i in (t.find("{"), t.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON object in the answer")
    t = t[min(starts):]
    candidates = [t]
    end = max(t.rfind("}"), t.rfind("]"))
    if 0 < end < len(t) - 1:
        candidates.append(t[:end + 1])                 # prose after the object
    last = None
    for c in candidates:
        for strict in (True, False):                   # strict=False accepts raw control characters in strings
            try:
                return json.loads(c, strict=strict)
            except json.JSONDecodeError as e:
                last = e
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", c), strict=False)   # trailing commas
        except json.JSONDecodeError:
            pass
    # cut off = the parser ran out of text (error at the very end) while brackets are still open
    depth, open_str = _balance(t)
    try:
        json.loads(t, strict=False)
        full = None
    except json.JSONDecodeError as e:
        full = e
    at_end = full is not None and (full.pos >= len(t.rstrip()) - 1 or full.msg.startswith("Unterminated string"))
    if at_end and (depth > 0 or open_str):
        raise Truncated(f"the answer is cut off ({depth} unclosed brackets{', open string' if open_str else ''})")
    err = full or last
    raise ValueError(f"malformed JSON: {err.msg} at line {err.lineno} column {err.colno}" if err else
                     "malformed JSON")


def validate(obj, schema, path="$"):
    """Small JSON-Schema subset (type, required, properties, items, min/maxItems, min/maxLength, pattern).
    Returns a list of problems; empty = valid."""
    errs = []
    typ = schema.get("type")
    py = {"object": dict, "array": list, "string": str}.get(typ)
    if py and not isinstance(obj, py):
        return [f"{path} should be {typ}, got {type(obj).__name__}"]
    if typ == "object":
        for k in schema.get("required", []):
            if k not in obj or obj[k] in (None, "", []):
                errs.append(f"{path}.{k} is missing")
        for k, sub in schema.get("properties", {}).items():
            if k in obj and obj[k] not in (None, "", []):
                errs += validate(obj[k], sub, f"{path}.{k}")
    elif typ == "array":
        if len(obj) < schema.get("minItems", 0):
            errs.append(f"{path} has {len(obj)} items, needs at least {schema['minItems']}")
        if len(obj) > schema.get("maxItems", 10 ** 9):
            errs.append(f"{path} has {len(obj)} items, at most {schema['maxItems']}")
        for i, it in enumerate(obj):
            errs += validate(it, schema.get("items", {}), f"{path}[{i}]")
    elif typ == "string":
        if len(obj.strip()) < schema.get("minLength", 0):
            errs.append(f"{path} is too short")
        if len(obj) > schema.get("maxLength", 10 ** 9):
            errs.append(f"{path} is longer than {schema['maxLength']} characters")
        if schema.get("pattern") and not re.search(schema["pattern"], obj):
            errs.append(f"{path} does not match {schema['pattern']}")
    return errs


def check_script(s):
    errs = validate(s, SCRIPT_SCHEMA)
    if errs:
        return errs
    n = len(s["narration"].split())
    if not WORDS[0] <= n <= WORDS[1]:
        errs.append(f"$.narration has {n} words, needs {WORDS[0]}-{WORDS[1]} (about 60 s)")
    d = same_words(s["narration"], s["voice_text"])
    if d:
        errs.append(d)
    return errs


def check_concepts(res):
    errs = validate(res, CONCEPTS_SCHEMA)
    if not errs:
        titles = [i["title"].strip().lower() for i in res["ideas"]]
        if len(set(titles)) < len(titles):
            errs.append("$.ideas has duplicate titles")
    return errs


def check_ideas(res):
    errs = validate(res, IDEAS_SCHEMA)
    if not errs:
        titles = [i["title"].strip().lower() for i in res["ideas"]]
        if len(set(titles)) < len(titles):
            errs.append("$.ideas has duplicate titles")
    return errs


def envelope(stdout):
    """`claude -p --output-format json` prints one JSON object; the answer is `structured_output` (schema mode)
    or `result` (text). Returns (answer, problem)."""
    try:
        env = json.loads(stdout.strip().splitlines()[-1]) if stdout.strip() else None
    except (json.JSONDecodeError, IndexError):
        try:
            env = json.loads(stdout)
        except json.JSONDecodeError:
            return stdout, "the CLI printed no JSON envelope"
    if not isinstance(env, dict):
        return stdout, "unexpected CLI output"
    if env.get("structured_output") is not None:
        return env["structured_output"], None
    sub = env.get("subtype", "")
    if env.get("is_error") or sub.startswith("error"):
        return env.get("result") or "", f"Claude stopped early ({sub or 'error'})"
    return env.get("result") or "", None


def log_usage(name, raw):
    """Usage of one listener/gate pass (ideas, script, repairs, gate review): printed as CLAUDE_USAGE like
    claude_run.py, and appended to stories/SLUG/usage.jsonl when SLUG is set (the gate). Never raises."""
    try:
        env = json.loads(raw.strip().splitlines()[-1]) if isinstance(raw, str) and raw.strip() else None
        if not isinstance(env, dict) or "usage" not in env:
            return None
        u = env.get("usage") or {}
        rec = {"stage": name, "ep": os.environ.get("EP", ""),
               **{k: u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")},
               "turns": env.get("num_turns"), "seconds": round((env.get("duration_ms") or 0) / 1000),
               "api_usd_equiv": env.get("total_cost_usd"), "models": sorted((env.get("modelUsage") or {}).keys()),
               "error": bool(env.get("is_error"))}
        print("CLAUDE_USAGE " + json.dumps(rec), file=sys.stderr)
        if os.environ.get("SLUG"):
            f = ROOT / "channel2/stories" / os.environ["SLUG"] / "usage.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
        return rec
    except Exception:          # measurement must never break a production
        return None


# ------------------------------------------------------------------ history for the idea prompt
def history(c, cfg):
    """Topics already produced, offered, rejected or saved, plus what performed: never repeat, learn from data."""
    made = list(cfg.get("history_extra", []))
    sd = ROOT / cfg["stories_dir"]
    if sd.exists():
        made += [p.name for p in sd.iterdir() if p.is_dir()]
    lines = ["ALREADY MADE (never repeat):"] + [f"- {m}" for m in made]
    lines += [f"- {e['title']}" for e in c["episodes"].values() if e["status"] not in ("rejected", "cancelled")]
    lines.append("REJECTED BY THE USER (avoid these topics and close variants):")
    lines += [f"- {i['title']}" for i in c["ideas"].values() if i["status"] == "rejected"]
    lines += [f"- {e['title']}" for e in c["episodes"].values() if e["status"] == "rejected"]
    lines.append("REJECTED BY THE STORY GATE (weak cause and effect; never pitch them or close variants again):")
    lines += [f"- {a['title']}" for e in c["episodes"].values() for a in e.get("story_attempts", []) if not a.get("pass")]
    lines.append("OFFERED RECENTLY (do not offer again):")
    lines += [f"- {i['title']}" for i in list(c["ideas"].values())[-60:] if i["status"] in ("offered", "skipped")]
    lines.append("SAVED FOR LATER (do not duplicate):")
    lines += [f"- {i['title']}" for i in c["ideas"].values() if i["status"] == "saved"]
    perf = [(e["title"], max(e["analytics"].values(), key=lambda a: a.get("at", 0)),
             ((e.get("scripts") or [{}])[-1].get("tags") or {}))
            for e in c["episodes"].values() if e.get("analytics")]
    if perf:
        lines.append("REAL PERFORMANCE OF OUR PUBLISHED VIDEOS (YouTube API; use it to steer, one video is not a trend;"
                     " patterns need 5+ videos, see channel2/storyroom/AUDIENCE.md):")
        for t, a, tg in perf:
            tag = " [" + ", ".join(f"{k} {v}" for k, v in tg.items() if v) + "]" if tg else ""
            lines.append(f"- {t}{tag}: views {a.get('views', '?')}, avg % viewed {a.get('averageViewPercentage', '?')}, "
                         f"completion {a.get('completion', '?')}, biggest drop at {a.get('biggestDropS', '?')} s, "
                         f"subs gained {a.get('subscribersGained', '?')}")
    return "\n".join(lines)


# ------------------------------------------------------------------ the runner

# ---------- pre-production story gate (owner 2026-12-14): text only, before any voice credit or render ----------
GATE_CHECKS = ["premise", "hook", "stakes", "logic", "every_line_new", "escalation", "payoff", "clarity", "visuals", "audio"]
_CHECK = {"type": "object", "properties": {"ok": {"type": "boolean"}, "note": {"type": "string"}}, "required": ["ok", "note"]}
_VERDICT = {"type": "object", "properties": {
    "checks": {"type": "object", "properties": {k: _CHECK for k in GATE_CHECKS}, "required": GATE_CHECKS},
    "would_watch": _CHECK, "score": {"type": "integer", "minimum": 0, "maximum": 100}, "notes": {"type": "string"},
    # owner 2026-12-16: the reviewer names specific problems, not just a number; and says whether the premise itself
    # can carry a good story (no = abandon it, never rewrite it again)
    "problems": {"type": "array", "items": {"type": "string", "minLength": 10}},
    "premise_salvageable": {"type": "boolean"},
    # owner 2026-12-16 (storytelling overhaul): the reviewer's diagnosis, not just a number
    "attention_drop": {"type": "string"}, "cut_lines": {"type": "array", "items": {"type": "string"}},
    "predictable": {"type": "array", "items": {"type": "string"}}, "ending_rewards": _CHECK,
    "why_produce": {"type": "string"}},
    "required": ["checks", "would_watch", "score", "notes", "problems", "premise_salvageable", "attention_drop",
                 "cut_lines", "predictable", "ending_rewards", "why_produce"]}
STORY_GATE_SCHEMA = {"type": "object", "properties": {"verdict": _VERDICT}, "required": ["verdict"]}
IDEA_GATE_SCHEMA = {"type": "object", "properties": {"verdicts": {"type": "array", "items": {"type": "object", "properties": {
    "index": {"type": "integer"}, **_VERDICT["properties"]}, "required": ["index"] + _VERDICT["required"]}}}, "required": ["verdicts"]}
GATE_MIN = 60          # owner 2026-12-16: 60 for Stick Happens (was 75); minor creative weaknesses don't block
# Only these checks block (a genuinely incoherent story: the events don't follow, or a viewer can't tell what
# happened). The others are WEAKNESSES: reported and fixed in the one correction, never blocking on their own.
# Broken renders, missing audio, copyright (licensed assets only) and technical defects block in the final gate.
BLOCKING_CHECKS = ["logic", "clarity"]
DIAGNOSIS = ["attention_drop", "cut_lines", "predictable", "ending_rewards", "why_produce"]


def gate_verdict(v, min_score=GATE_MIN):
    """The pass decision is made HERE, never by the model's own 'pass': no blocking check failed (hard fails) and
    the score reaches the bar. A high score never overrides a hard fail; a weakness alone never blocks."""
    failed = [k for k in GATE_CHECKS if not (v.get("checks", {}).get(k) or {}).get("ok")]
    if not (v.get("would_watch") or {}).get("ok"):
        failed.append("would_watch")
    fails = [k for k in failed if k in BLOCKING_CHECKS]
    score = int(v.get("score") or 0)
    return {"pass": not fails and score >= min_score, "hard_fails": fails, "score": score,
            "weaknesses": [k for k in failed if k not in BLOCKING_CHECKS],
            "problems": list(v.get("problems") or []), "salvageable": v.get("premise_salvageable", True),
            "notes": v.get("notes", ""), "diagnosis": {k: v.get(k) for k in DIAGNOSIS if k in v}, "reasons": {k: (v.get("checks", {}).get(k) or v.get(k) or {}).get("note", "") for k in failed}}



def combine_verdicts(vs, min_score=GATE_MIN):
    """Several independent reviews -> one verdict, computed here: the MEDIAN score; a check (or would_watch) fails only
    if a majority of reviews fail it; pass = no majority fail and median >= the bar. Every review is kept."""
    one = [gate_verdict(v, min_score) for v in vs]
    scores = sorted(x["score"] for x in one)
    med = scores[len(scores) // 2] if len(scores) % 2 else (scores[len(scores) // 2 - 1] + scores[len(scores) // 2]) / 2
    keys = GATE_CHECKS + ["would_watch"]
    fails = [k for k in keys if sum(k in x["hard_fails"] for x in one) * 2 > len(one)]
    weak = [k for k in keys if sum(k in x["weaknesses"] for x in one) * 2 > len(one)]
    reasons = {k: " | ".join(x["reasons"][k] for x in one if k in x["reasons"]) for k in fails + weak}
    salv = sum(1 for x in one if x["salvageable"]) * 2 > len(one)        # most reviewers think the premise can work
    return {"pass": not fails and med >= min_score, "hard_fails": fails, "weaknesses": weak, "score": med,
            "scores": [x["score"] for x in one],
            "salvageable": salv, "problems": [p for x in one for p in x["problems"]],
            "notes": "\n".join(f"Review {i + 1} ({x['score']}): {x['notes']}" for i, x in enumerate(one)),
            "diagnosis": [x.get("diagnosis", {}) for x in one],
            "reasons": reasons, "reviews": one}

def spine():
    """The story spine every hybrid writer follows (owner 2026-12-15): hook, who, cause, why, escalation, payoff."""
    return (HERE / "prompts/story_spine.md").read_text().strip()


def _gate_prompt(mode, material):
    return (HERE / "prompts/story_gate.md").read_text().replace("{MODE}", mode).replace("{MATERIAL}", material)


def choose_idea(claude, c, cfg, note="", rounds=3):
    """Ideas -> independent idea gate -> the best PASSING idea. If none passes, new ideas with the rejection reasons,
    at most `rounds` batches in all; then give up (return None + the history) instead of producing a weak story."""
    tried = []
    for n in range(rounds):
        extra = note if not tried else (note + "\nPREVIOUS IDEAS WERE ALL REJECTED by the story gate. Do not reuse them. "
                                        "Reasons: " + "; ".join(f'"{t["title"]}": {", ".join(t["hard_fails"]) or "score " + str(t["score"])}' for t in tried[-5:]))
        ideas = claude.ideas(c, cfg, note=extra)
        res = claude.idea_gate(ideas)
        ok = []
        for i, idea in enumerate(ideas):
            v = gate_verdict(next((r for r in res if r.get("index") == i + 1), {}))
            tried.append({"title": idea.get("title"), **v})
            if v["pass"]:
                ok.append((v["score"], idea, v))
        if ok:
            ok.sort(key=lambda x: -x[0])
            return ok[0][1], ok[0][2], tried
    return None, None, tried

class ClaudeAI:
    RESEARCH_TOOLS = "WebSearch,WebFetch,Read,Glob,Grep"

    def __init__(self, max_turns=80, timeout=1500, debug=None, runner=None):
        self.max_turns, self.timeout = max_turns, timeout
        self.debug = debug or (lambda name, text: None)
        self.runner = runner or self._claude            # injectable for tests

    def _claude(self, prompt, schema, tools, max_turns):
        model = getattr(self, "_model", None)
        r = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--json-schema", json.dumps(schema),
                            "--max-turns", str(max_turns), "--allowedTools", tools] + (["--model", model] if model else []),
                           cwd=ROOT, capture_output=True, text=True, timeout=self.timeout, env=dict(os.environ))
        return r.stdout or r.stderr[-2000:]

    def _attempt(self, name, prompt, schema, check, tools, turns):
        raw = self.runner(prompt, schema, tools, turns)
        self.debug(name, raw if isinstance(raw, str) else json.dumps(raw))
        log_usage(name, raw)
        if isinstance(raw, str) and len(raw) < 4000:
            reset = limit_reset(raw)
            if reset:                                    # never "repair" a usage-limit answer: wait and resume
                raise ClaudeLimit(raw[-300:], reset)
        ans, problem = envelope(raw) if isinstance(raw, str) else (raw, None)
        text = ans if isinstance(ans, str) else json.dumps(ans, ensure_ascii=False)
        try:
            obj = parse_json_text(ans)
        except Truncated as e:
            return None, text, [f"{e}" + (f"; {problem}" if problem else "")]
        except ValueError as e:
            return None, text, [f"{e}" + (f"; {problem}" if problem else "")]
        errs = check(obj)
        return (obj, text, errs) if errs else (obj, text, [])

    def run(self, tag, prompt, schema, check, draft=None, repairs=2):
        """Generate (unless a draft is given), then up to `repairs` content-keeping repair passes. The WRITER passes
        write scripts with C2_SCRIPT_MODEL (production: opus, 2026-12-16: the scripts are where stories pass or fail)
        and concepts with C2_CONCEPT_MODEL (unset = the default model); reviewers always use the default model."""
        env = "C2_SCRIPT_MODEL" if tag.startswith("script") else "C2_CONCEPT_MODEL" if tag.startswith(("concepts", "ideas")) else None
        self._model = (os.environ.get(env) or None) if env else None
        if draft:
            obj, text, errs = None, draft, ["continuing from the saved draft of the previous attempt"]
        else:
            obj, text, errs = self._attempt(f"{tag}-gen", prompt, schema, check, self.RESEARCH_TOOLS, self.max_turns)
            if not errs:
                return obj
        for n in range(1, repairs + 1):
            fix = ("Below is a draft answer for this task. It was rejected for these problems:\n- "
                   + "\n- ".join(errs) +
                   "\n\nReturn the corrected, COMPLETE answer in the required structured format. Keep the draft's "
                   "content, facts, sources and wording wherever they are fine: fix only the problems listed (format, "
                   "missing or cut-off parts, length, fields). If the draft is cut off, complete it consistently. Do "
                   "not start the research again.\n\nTHE TASK:\n" + prompt[:6000] + "\n\nTHE DRAFT:\n" + text[:30000])
            obj, text2, errs = self._attempt(f"{tag}-repair{n}", fix, schema, check, "Read", 12)
            text = text2 or text
            if not errs:
                return obj
        raise AIError("; ".join(errs)[:400], draft=text[:60000])

    def idea_gate(self, ideas):
        mat = f"THE {len(ideas)} IDEAS:\n" + json.dumps([{"index": i + 1, **{k: x.get(k) for k in ("title", "hook", "question", "concept", "why", "visuals")}} for i, x in enumerate(ideas)], ensure_ascii=False, indent=1)
        n = len(ideas)
        return self.run("idea-gate", _gate_prompt(f"idea (judge each of the {n} ideas as a pitch)", mat), IDEA_GATE_SCHEMA,
                        lambda o: [] if sorted(v.get("index") for v in o["verdicts"]) == list(range(1, n + 1))
                        else [f"give exactly one verdict for each index 1-{n}"], repairs=1)["verdicts"]

    def story_gate(self, story, n=3):
        """story = {logline, narration (list of lines), shots (list), audio}. Owner 2026-12-14: one review is too noisy
        (the same script scored 64-74), so n independent reviews are combined by combine_verdicts (median score,
        a check fails only if most reviews fail it)."""
        mat = "THE STORY (narration script + shot list + audio plan):\n" + json.dumps(story, ensure_ascii=False, indent=1)
        vs = [self.run(f"story-gate-{i + 1}", _gate_prompt("story (the full script and storyboard)", mat), STORY_GATE_SCHEMA,
                       lambda o: [], repairs=1)["verdict"] for i in range(n)]
        return combine_verdicts(vs)

    def concepts(self, c, cfg, note="", rounds=2):
        """Hybrid (owner 2026-12-16): the WRITER pitches 10 different concepts; a separate REVIEWER (its own Claude
        call, the story gate in idea mode, bar 60) judges each one and names its problems. Weak concepts are rejected
        here, before any script. A second batch of 10 only if none passed, told what was wrong. Returns every
        reviewed concept, passing ones first, best reviewer score first."""
        out = []
        for n in range(rounds):
            extra = note or "-"
            if out:
                extra += ("\nTHE PREVIOUS 10 CONCEPTS WERE ALL REJECTED by the independent reviewer. Never reuse their "
                          "premises; the reviewer's problems were: " + " | ".join(
                              f'"{x["title"]}": ' + "; ".join(x["review"]["problems"][:2] or x["review"]["hard_fails"])
                              for x in out[-10:]))
            p = ((HERE / "prompts/ideas_hybrid.md").read_text().replace("{HISTORY}", history(c, cfg))
                 .replace("{NOTE}", extra).replace("{SPINE}", spine()))
            batch = self.run(f"concepts{n + 1}", p, CONCEPTS_SCHEMA, check_concepts)["ideas"]
            raw = self.idea_gate(batch)
            for i, idea in enumerate(batch):
                v = gate_verdict(next((r for r in raw if r.get("index") == i + 1), {}))
                out.append(dict(idea, writer_score=idea.get("score"), score=v["score"], review=v))
            if any(x["review"]["pass"] for x in out):
                break
        out.sort(key=lambda x: (not x["review"]["pass"], -x["score"]))
        return out

    def ideas(self, c, cfg, note="", draft=None):
        if engine(cfg) == "hybrid":          # 10 concepts -> independent review -> the best 5 for the Telegram list
            return self.concepts(c, cfg, note)[:5]
        p = (HERE / {"stickman": "prompts/ideas_stickman.md", "hybrid": "prompts/ideas_hybrid.md"}.get(engine(cfg), "prompts/ideas.md")).read_text().replace("{HISTORY}", history(c, cfg)).replace("{NOTE}", note or "-").replace("{SPINE}", spine())
        return self.run("ideas", p, IDEAS_SCHEMA, check_ideas, draft)["ideas"]

    def script(self, idea, episode, notes="", draft=None):
        prev = episode["scripts"][-1] if episode["scripts"] else None
        if engine() == "stickman":          # wordless: a beat sheet, no narration, no sources, 0 credits
            p = (HERE / "prompts/script_stickman.md").read_text()
            p = p.replace("{IDEA}", json.dumps(idea, ensure_ascii=False, indent=1))
            p = p.replace("{PREVIOUS}", json.dumps(prev, ensure_ascii=False, indent=1) if prev else "none")
            p = p.replace("{NOTES}", notes or "none")
            s = self.run(f"script-{episode['id']}", p, STICK_SCRIPT_SCHEMA, check_stick_script, draft)
            s.update(narration="", voice_text="", sources=[], words=0, seconds=30, engine="stickman")
            return s
        if engine() == "hybrid":            # narrated fiction, 30-40 s: no research sources; Joey at 1.0x
            p = (HERE / "prompts/script_hybrid.md").read_text().replace("{SPINE}", spine())
            p = p.replace("{IDEA}", json.dumps(idea, ensure_ascii=False, indent=1))
            p = p.replace("{PREVIOUS}", json.dumps(prev, ensure_ascii=False, indent=1) if prev else "none")
            p = p.replace("{NOTES}", notes or "none")
            s = self.run(f"script-{episode['id']}", p, HYBRID_SCRIPT_SCHEMA, check_hybrid_script, draft)
            s.update(sources=[], engine="hybrid", words=len(s["narration"].split()))
            s["seconds"] = round(s["words"] / 155 * 60 + 1.8)
            return s
        p = (HERE / "prompts/script.md").read_text()
        p = p.replace("{IDEA}", json.dumps(idea, ensure_ascii=False, indent=1))
        p = p.replace("{PREVIOUS}", json.dumps(prev, ensure_ascii=False, indent=1) if prev else "none")
        p = p.replace("{NOTES}", notes or "none")
        s = self.run(f"script-{episode['id']}", p, SCRIPT_SCHEMA, check_script, draft)
        s["words"] = len(s["narration"].split())
        s["seconds"] = round(s["words"] / 142 * 60)
        return s


class MockAI:
    """Deterministic stand-in (tests, dry runs): no network, no Claude. Its output passes the same validation."""
    n = 0

    def ideas(self, c, cfg, note="", draft=None):
        MockAI.n += 1
        return [{"title": f"Test idea {MockAI.n}.{k}: What if the Moon vanished?", "hook": "Tonight the Moon is gone.",
                 "concept": "Tides, nights and animals change in surprising ways.", "why": "A new consequence every "
                 "few seconds.", "visuals": "Empty sky, beached boats, confused owls.", "cost": "~800 credits, $0",
                 "score": 60 + 5 * k} for k in range(1, 6)]

    def script(self, idea, episode, notes="", draft=None):
        v = len(episode["scripts"]) + 1
        if engine() == "hybrid":
            nar = (f"Test script version {v}. The town bought a robot to replace its last snowplough driver. " +
                   "Then the storm came and the robot froze in the middle of the road. " * 4).strip()
            return {"title": idea["title"], "logline": "A test logline: the robot fails, the old driver saves the night.",
                    "narration": nar, "voice_text": "[deadpan] " + nar,
                    "plan": [f"Shot {k}: the driver reacts to change number {k}" for k in range(1, 11)],
                    "youtube_title": idea["title"][:90], "youtube_description": "A test description for the studio.",
                    "hashtags": ["#shorts", "#animation"], "sources": [], "engine": "hybrid",
                    "words": len(nar.split()), "seconds": 36, "notes_used": notes}
        nar = (f"Test script version {v}. Imagine looking up and the Moon is simply gone. " +
               "Then the tides fall quiet and the night grows darker than ever before. " * 10).strip()
        return {"title": idea["title"], "narration": nar, "voice_text": "[curious] " + nar,
                "plan": [f"Shot {k}: the hero reacts to change number {k}" for k in range(1, 11)],
                "sources": [{"claim": f"Fact {k}", "url": "https://oceanservice.noaa.gov/facts/moon-tide.html"}
                            for k in range(3)],
                "youtube_title": idea["title"][:90], "youtube_description": "A test description for the studio.",
                "hashtags": ["#shorts", "#whatif"],
                "words": len(nar.split()), "seconds": 60, "notes_used": notes}
