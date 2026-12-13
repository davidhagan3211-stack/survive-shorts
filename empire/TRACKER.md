# Animation Empire: implementation tracker (the checkpoint: update after every stage)

Status words: PASS (evidence shown), FAIL, PARTIAL, UNVERIFIED, PENDING (fix made, awaiting evidence), N/A.
Never mark PASS without evidence. Live = `main` (the bots run from main). Branch work is not live.

## Phase A baseline: 2026-12-13 (read-only; main 5eb753e)

| # | requirement (brief §) | evidence | status | next / smallest fix |
|---|---|---|---|---|
| A1 | MM runs the history engine from main (§1, 18A) | runs on main 5eb753e; ep49/ep55 are history topics; studio-state `engine` history | PASS | - |
| A2 | MM two quality uploads a day (§1, 2) | since 12-10: 2 productions in 3 days; ep49 Pastry War gate failed twice -> `review` (waits for owner); ep55 Operation Mincemeat waited 12-10 20:05 -> 12-13 16:05 on the **weekly Claude limit**; 0 history videos published by the bot | FAIL | B1, B2 |
| A3 | ATW twice daily (§1) | town-story-engine: 13 success / 6 failure of the last 19 runs; every failure = `pick`: "You've hit your weekly limit" (HTTP 429). 3 videos since 12-09 | FAIL | B1 |
| A4 | Never Solved dormant (§1) | `survive` runs end in 6-13 s (SCHEDULE_ON off), no uploads | PASS | - |
| A5 | No permanent Mayhem meter, no early CTA (§5, 12) | rules 13-17 + gate.py overlay 14-26 s on main a988936 (12-10); Pastry War was made BEFORE them (meter on every frame, overlay 11 s) | PENDING | first video built after a988936 = ep55 (film stage running 12-13 16:05) |
| A6 | Close-ups, dramatic light, angles (§7 camera, references) | Pastry sheet: mostly medium-wide, flat walls/skies | PENDING | rule 18 (branch, this stage) |
| A7 | Budget $0 cash, MM 60,000 credits (§14) | channels.json 60000; ledger usd 0.0 for every item; `c2-credits` runs succeed since 12-12 | PASS (cap) / UNVERIFIED (real ElevenLabs balance, owner said not needed) | - |
| A8 | Claude usage measured per stage (§14) | production `claude_run.py` used `--output-format text`: no token/turn numbers anywhere | FAIL | B2 (done on branch) |
| A9 | MM retention analytics (§13) | analytics only for 3 old what-if videos (24 h/72 h, watch time not yet in API); no history video public via the bot | UNVERIFIED | after first public history uploads |
| A10 | ATW retention pipeline (§13) | town commit 7805a98 "retention: lessons from YouTube" | PARTIAL (not re-audited) | audit in its own repo session |
| A11 | Scene manifest / data contract (§9) | MM episodes are JS code anchored to word timings (`T(word)`), not a JSON manifest | PARTIAL | later; no parallel system |
| A12 | State machine, idempotent uploads, wrong-channel refusal (§10) | studio: stages + checkpoints + limit resume + channel id check (tests: `test_bot.py` ALL OK) | PARTIAL | map states to §10 when touched |
| A13 | External repos (§21) | none inspected or installed | REFERENCE_ONLY | Phase D: Lemo Opuscar, Video ShotCraft first |
| A14 | Ponytail / memory (§14) | `.claude/skills/ponytail` on main, listed in sessions; Markdown memory + recall.py; Obsidian not needed | PASS | - |

## Backlog (priority order)
- **B1 Claude weekly limit is the studio's bottleneck** (A2, A3). Both bots and the owner's own sessions share one
  plan. Options for the owner: (a) keep as is (slots skip/wait when the week runs out); (b) give each channel a
  weekly share (e.g. ATW slots first, MM film stage capped); (c) cut tokens per video (B3). Needs B2 numbers first.
- **B2 Measure Claude usage per stage** (A8): DONE on branch, see stage log. Live after merge.
- **B3 Reduce film-stage tokens without losing quality**: the film stage writes a ~470-line episode from scratch
  each time. Candidates: reusable shot helpers (hook, map dive, ejection, crowd reaction) in the engine so episodes
  call them; fewer still-check rounds. Decide after B2 data from 2-3 productions.
- **B4 ep49 Pastry War** waits in `review` for the owner (post / redo / reject).
- **C1** Check ep55 against rules 13-18 when it finishes (sheet.png, gate notes): evidence for A5.
- **D1** Section-21 study: Lemo Opuscar + Video ShotCraft, reference only, notes into REFERENCES.md.
- **E1** First history retention report once >= 2 public history videos are 48 h old.

## Stage log
- 2026-12-13 stage 1 (branch `claude/keen-knuth-amfuv4`): brief stored (`empire/`), index, references summary,
  tracker; STYLE_GUIDE rule 18 + one line each in script/film/gate prompts; `claude_run.py` now runs
  `--output-format json` and prints `CLAUDE_USAGE {stage, ep, tokens, turns, seconds, api_usd_equiv}` to the log and
  the job summary (limit detection unchanged: test `test_claude_run_usage`). Tests: `test_bot.py` ALL OK.
  Not live until merged to main. Rollback: revert the commit.
