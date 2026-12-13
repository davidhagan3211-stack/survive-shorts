"""Claude subscription usage: what production really costs, what development costs, and whether development may run now.

    python3 empire/usage.py ledger     # measured costs per video and per day, limit calibration, sustainable estimate
    python3 empire/usage.py guard      # GO / SLOW / STOP for development work now (production has priority)

Unit: "eq" = API-price equivalent in USD, used ONLY as a common weight for different models and token types (the plan
is not billed per token; Anthropic does not publish the plan's limits in tokens). Production records carry the
equivalent the Claude CLI reports; development sessions are weighted with the published Opus 5.5 prices.
Sources (all real measurements; nothing is invented):
  - Minute Mayhem: channel2/stories/*/usage.jsonl (claude_run.py write/film; ai.py ideas/script/gate since 2026-12-13)
  - And Then What: ~/town-story-engine videos/*/usage.jsonl (bot/claude_pass.py, every pass, since 2026-12-08)
  - development: this container's Claude Code transcripts (~/.claude/projects). The user's other sessions (phone,
    desktop, other cloud sessions) are NOT visible here.
  - limit events: the studio state (origin/studio-state) "Claude usage limit ... waits until" lines.
"""
import datetime as D
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATW = Path(os.environ.get("ATW_REPO", ROOT.parent / "town-story-engine"))
OPUS = {"in": 4, "cw": 5, "cr": 0.2, "out": 20}           # $/MTok, Claude Opus 5.5 (cache write = 1.25x input)
UTC = D.timezone.utc
# production slots (UTC = UK time in winter): when each channel's Claude passes run. MM: ideas 09:00/14:00, production
# after the 60-min pick, publish 12:00/19:00. ATW: crons 07/08/15/16 UTC, render after the passes.
SLOTS = [(8, 12, "ATW morning"), (9, 13, "MM morning"), (14, 19, "MM afternoon"), (16, 19, "ATW afternoon")]
CAP_5H = 17.0          # eq per 5-hour window: LOWEST development total seen before a recorded limit (see ledger)
RESERVE = 8.0          # eq kept free in any 5-hour window that touches a slot: ~2x the measured cost of one MM + one ATW video


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout


def dev_events():
    out = []
    for f in glob.glob(str(Path.home() / ".claude/projects/*/*.jsonl")):
        seen = set()
        for line in open(f):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("type") != "assistant":
                continue
            msg = m.get("message") or {}
            if msg.get("id") in seen:
                continue
            seen.add(msg.get("id"))
            u = msg.get("usage") or {}
            c = (u.get("input_tokens", 0) * OPUS["in"] + u.get("cache_creation_input_tokens", 0) * OPUS["cw"] +
                 u.get("cache_read_input_tokens", 0) * OPUS["cr"] + u.get("output_tokens", 0) * OPUS["out"]) / 1e6
            out.append((D.datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")), c))
    return sorted(out)


def per_video():
    mm, atw = {}, {}
    for f in glob.glob(str(ROOT / "channel2/stories/*/usage.jsonl")):
        recs = [json.loads(l) for l in open(f) if l.strip()]
        mm[Path(f).parent.name] = recs
    if ATW.exists():
        for f in sh("git", "-C", str(ATW), "ls-tree", "-r", "--name-only", "origin/main").split():
            if f.endswith("usage.jsonl"):
                atw[f.split("/")[1]] = [json.loads(l) for l in sh("git", "-C", str(ATW), "show", "origin/main:" + f).splitlines() if l.strip()]
    return mm, atw


def limit_events():
    txt = ""
    for f in sh("git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", "origin/studio-state").split():
        if f.endswith(".json"):
            txt += sh("git", "-C", str(ROOT), "show", "origin/studio-state:" + f)
    resets = set()
    for m in re.finditer(r"usage limit at \w+: waits until \w+ (\d+) (\w+) (\d+):(\d+)", txt):
        d, mon, h, mi = m.groups()
        try:
            resets.add(D.datetime.strptime(f"2026 {d} {mon} {h}:{mi}", "%Y %d %b %H:%M").replace(tzinfo=UTC))
        except ValueError:
            pass
    return sorted(resets)


def window(ev, end, hours=5):
    st = end - D.timedelta(hours=hours)
    return sum(c for t, c in ev if st <= t < end)


def ledger():
    mm, atw = per_video()
    print("PRODUCTION (measured, CLI-reported equivalent)")
    for name, recs in sorted(mm.items()):
        stages = {}
        for r in recs:
            stages.setdefault(r["stage"], []).append(r.get("api_usd_equiv") or 0)
        print(f"  MM  {name}: " + ", ".join(f"{k} {sum(v):.2f} ({len(v)} run)" for k, v in stages.items()))
    for name, recs in sorted(atw.items()):
        print(f"  ATW {name}: " + ", ".join(f"{r['pass']} {r.get('cost_equiv_usd', 0):.2f}" for r in recs) +
              f" = {sum(r.get('cost_equiv_usd', 0) for r in recs):.2f}")
    ev = dev_events()
    days = {}
    for t, c in ev:
        days[t.date()] = days.get(t.date(), 0) + c
    print("\nDEVELOPMENT in this container (Opus-weighted eq per day)")
    for d in sorted(days):
        print(f"  {d}  {days[d]:6.1f}")
    print("\nLIMIT CALIBRATION (development eq in the 5 h before each recorded reset; other sessions not visible)")
    for r in limit_events():
        print(f"  reset {r:%a %d %b %H:%M}  dev {window(ev, r):5.1f}")
    print(f"\nguard settings: CAP_5H {CAP_5H} eq, RESERVE {RESERVE} eq -> development budget near a slot {CAP_5H - RESERVE:.1f} eq / 5 h")


def guard(now=None):
    now = now or D.datetime.now(UTC)
    ev = dev_events()
    used = window(ev, now)
    near = [n for a, b, n in SLOTS if a - 5 <= now.hour < b]            # a 5-hour window starting now would touch it
    running = []
    for repo, wf in (("davidhagan3211-stack/survive-shorts", "c2-studio-produce.yml"), ("davidhagan3211-stack/town-story-engine", "daily-short.yml")):
        out = sh("gh", "api", f"repos/{repo}/actions/workflows/{wf}/runs?status=in_progress&per_page=1", "--jq", ".total_count")
        if out.strip().isdigit() and int(out) > 0:
            running.append(repo.split("/")[1])
    budget = CAP_5H - (RESERVE if (near or running) else 0)
    left = budget - used
    if not (near or running):
        state = "GO"           # no production within 5 h: even a limit hit now resets before the next slot
    else:
        state = "STOP" if left <= 0 or (running and left < 2) else "SLOW"
    print(f"{state}: development used {used:.1f} eq in the last 5 h; budget {budget:.1f}; left {left:.1f}"
          + (f"; production running: {', '.join(running)}" if running else "") + (f"; slots within 5 h: {', '.join(near)}" if near else ""))
    print({"GO": "Development may proceed.",
           "SLOW": "Production slot ahead/running: only small, essential work; no full renders, no long sessions; prefer a fresh session.",
           "STOP": "Production has priority: defer development until the slot is finished or the 5-hour window has passed."}[state])
    return state


if __name__ == "__main__":
    {"ledger": ledger, "guard": guard}[sys.argv[1] if len(sys.argv) > 1 else "guard"]()
