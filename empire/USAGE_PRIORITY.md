# Claude usage: production first (2026-12-13)

Owner brief: subscription usage is the bottleneck. Reserve enough for both channels' scheduled productions, measure
the sustainable number of videos, cut waste without lowering quality, and say what is enforced and what is estimated.
Tool: `python3 empire/usage.py ledger` (the numbers) and `python3 empire/usage.py guard` (may development run now?).

**Unit "eq"** = the API-price equivalent in dollars. It is used only as a common weight for models and token types. The plan is not billed this way, and Anthropic publishes no token figures for its limits.

## Measured

| what | eq | source |
|---|---|---|
| MM video, write stage | 0.16-0.17 | usage.jsonl + CLAUDE_USAGE (ep55, ep86) |
| MM video, film stage | 0.62-0.65 | CLAUDE_USAGE in the produce logs (ep55, ep86) |
| MM ideas + script + gate review (listener `ai.py`) | **not measured until now** | logging added today (`ai.log_usage`) |
| ATW video, all 4 passes | 1.36 / 1.61 / 1.64 (mean 1.54) | town-story-engine videos/*/usage.jsonl |
| development, this container, per day | 21.9 / 25.8 / 74.9 / 39.8 / 28.7 / 3.3 / 35.8 (mean ~33) | Claude Code transcripts, Opus-weighted |
| development, worst 5-hour window | 26.5 | same |
| development in the 5 h before recorded limits | 17.0 (8 Dec 19:05), 19.8 (9 Dec 00:05), **0.0 (13 Dec 16:05)** | studio state + transcripts |

**What the numbers say:**
- **Development costs much more than production.** One development day here averages about the same as 20-40 videos.
  - Per call, development reads about 216k cached tokens (one long session with a huge context). A production film turn reads about 50k.
- **Production on its own does not hit the limit.** A MM + ATW pair is about 2.3 eq plus the unmeasured MM listener passes. That is a small part of a 5-hour window.
  - Productions are interrupted when something else has already filled the window.
- **The 13 Dec 16:05 interruption was not caused by development in this container.** There was zero usage here in that window. It came from usage this tool cannot see: the owner's other sessions or apps, or other cloud sessions.

## Sustainable videos per day

| | eq |
|---|---|
| 5-hour cap, as estimated | ≥ ~17-20 per 5 h. This is the lowest development total seen before a limit. It is a lower bound, because other usage was invisible. |
| Weekly cap | Unknown. No weekly-limit message has been recorded. The week of 7-13 Dec used ≥ ~210 eq of development plus production without one, so the weekly cap is ≥ ~245 eq/week. That is also only a lower bound. |
| Today's plan, 4 videos/day (2 MM + 2 ATW) | ~4.7 eq/day + the unmeasured MM passes, estimated ≤ ~2. Total ~5-7 eq/day. |

- **On the weekly lower bound alone:** with no development, Claude would allow at least ~35 eq/day, which is about 25 videos/day. With development at today's average of ~33 eq/day, only **~1-2 videos/day** are guaranteed by that bound.
- **The real ceiling is higher.** The caps are lower bounds, so the true numbers are not known. The 4 videos/day plan is sustainable if development stays within the guard's budget near production slots.
  - Other limits will bind before Claude does at higher volumes: ElevenLabs 60,000 credits/month, render minutes, and the quality gate.

## What is ENFORCED (code)

- `claude_run.py` (MM write and film) and the gate: on a usage-limit answer the production stops with exit 75.
  - It keeps the story folder, the paid voice take and the finished film, and resumes after the reset. No repair pass is spent on a limit answer (`ai.py` raises `ClaudeLimit`).
- `ai.py` repairs: at most 2 per pass. Repairs are short (Read only, 12 turns) and never restart research. A production failure gets exactly one retry.
- Usage measurement:
  - MM write and film write `usage.jsonl` per episode. The film step now passes SLUG, so its usage is saved too.
  - New: every listener and gate pass (ideas, script, repairs, gate review) prints `CLAUDE_USAGE`. With SLUG set (the gate step), it also writes to the episode's `usage.jsonl`.
  - The two workflow edits take effect on `main` only after the owner merges them.
- The quality gate is unchanged: a score of 75 or more, the fact check, and no publishing of unchecked videos.

## What is only POLICY / ESTIMATE (cannot be enforced from here)

- **Reserving allowance.** The subscription has no API to reserve or read the remaining allowance. Development sessions (this one, the owner's apps) cannot be throttled by the repo.
  - `usage.py guard` + the CLAUDE.md rule make Claude Code sessions check it and defer (STOP / SLOW).
  - The guard sees only this container's sessions and in-progress production runs. Other devices are invisible.
- **The cap figures** (17 eq / 5 h, ≥ 245 eq / week) are calibrated lower bounds, not published limits.
- **API-equivalent weighting** assumes the plan's limits scale like API prices. This is not documented.

## Development rules from now on (the cheap levers)

1. Run `usage.py guard` before heavy work. Near a slot, keep development within its budget (17 - 8 reserve = 9 eq per 5 h).
2. Use fresh, short sessions per task. A long session re-reads its whole context on every call, and that is the largest single waste measured.
3. Retrieve context selectively: use `memory/recall.py` and `CAPABILITIES.md` / `INDEX.md` sections instead of reading whole files or transcripts.
4. Use deterministic tools first. Stills (`--frames`), the composition audit and the check scripts cost no Claude usage. Do full renders once, at the end.
5. Reuse: the 2D engine, the stickman library and the set kit move work out of Claude turns and into code.

## Not done yet (needs the owner)

- **ATW limit resume.** ATW's `claude_pass.py` logs usage but has no wait-and-resume on a usage limit: the slot fails. The fix belongs in town-story-engine and changes a live workflow, so I am waiting for the owner's go-ahead.
- **Gate fact-check reuse after a picture-only correction.** It is not safe to skip it: on-screen labels can change in a correction. It would need a hash of the narration + sources + every on-screen text. This is a proposal only.
