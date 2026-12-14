# HANDOVER: Minute Mayhem stickman pivot (written 2026-12-14 00:10 UTC; resume at STAGE 2)

A new session reads THIS file, then `empire/ROADMAP_STICKMAN.md`. Don't reread old conversations or the full
`MASTER_PROMPT.md`. Read only the section a task needs (`empire/INDEX.md`). Run `python3 empire/usage.py guard` before
heavy work: on STOP, defer the work; on SLOW, do small essential work only.

## 1. Executive pivot (owner, 2026-12-14)
- **Minute Mayhem (MM)** is now, permanently, **original wordless stickman animation**, 20-40 s.
  - Same YouTube channel `UCIvYzCDl30jmX1rMyHDcEpw`, login and Telegram studio bot.
  - 0 ElevenLabs, $0.
  - Claude writes STICKSCRIPT choreography JSON, never per-episode animation code.
- **History format:** archived, not deleted (`channel2/history/ARCHIVE.md`). Historical production must NOT resume.
- **And Then What (ATW, Roblox, repo `town-story-engine` / `~/town-shorts`):** untouched. Its automatic production
  keeps running. Change nothing there.
- **Never Solved:** preserved. `daily-survive.yml` is unchanged.
- **Hard rules:**
  - no new channel, account, bot or spending;
  - the 75/100 quality gate is never lowered;
  - nothing goes public until the owner approves the first private integrated production;
  - each stage is tested (on stills or sheets) before the next.
- **No like + subscribe overlay** on any new stickman video (owner 2026-12-14: uninterrupted storytelling, immersion,
  retention).
  - Never call `channel2/overlay/subscribe.py` from the stickman path.
  - The gate fails any overlay or spoken/text CTA.
- **ep49** (Pastry War) and **ep55** (Operation Mincemeat) stay unpublished. They are archived in the live state, and
  their assets are listed in `channel2/history/ARCHIVE.md`. The artifacts expire 2027-03-10/13: the owner picks
  permanent private storage. The repo is public, so never put them in a release.

## 2. Live-system state (verified 2026-12-14 ~00:05 UTC, on the real system, not the branch)
- The state lives on branch `studio-state` (`state.json`).
  - `channels.c2.paused = true` (commit dd29142, 2026-12-13 23:53 UTC, written by `c2-pause.yml`).
  - The queue is empty and every job is `done`.
  - ep49 and ep55 are `cancelled` + `archived` (commit 17ab9b2).
- The listener `c2-studio-bot.yml` runs from **main** (run in progress since 2026-12-13 21:26 UTC).
  - It reloads the state from the remote on every transaction (`store.py` `GitStore.transact`).
  - Main's `bot.py` skips ideas (line ~1679), the queue (~1689) and auto-publish (~1396/1438) while paused.
  - Migrations `history-pivot-1` and `history-resume-1` are already applied, so nothing on main can unpause.
  - Only the owner's /resume unpauses.
- No production slot (09:00 / 14:00 UK) had fired since the pause at the time of the check. To confirm later, look for
  no new "ideas" job in `state.json` after 2026-12-14 09:00 UK.
- Branch `claude/keen-knuth-amfuv4` holds all pivot work and is NOT merged. Merge into main only with the owner's
  permission (stage 5).

## 3. Completed work
- **Stage 0:** studio paused (`c2-pause.yml`, `channel2/studio/pause_request.json`).
- **Stage 1:** STICKSCRIPT efficiency test (`stick-test.yml`, run 49181269930).
  - Cost: 0.17 eq, 18 turns, 40 s, 41 JSON lines.
  - That is 4.6x cheaper than the history format and 9x cheaper than ATW.
  - Write-up: `empire/STICKMAN_DIVISION.md` "Automatic production test 1".
- **Library:** all files under `channel2/history/engine/`.
  - `stick.js`: rig, knockout outlines, faces, looks.
  - `stickmove.js`: parkour, comedy and physics-timed moves.
  - `stickset.js`: sets.
  - `stickscript.js`: compiler, JSON to timeline.
- **Episodes:** `channel2/history/episodes/stickscript.js` (player entry) and `stick_lab.js` (capability stills).
- **Writer kit** (`channel2/stickman/`):
  - `LIBRARY.md`: the 1.4k-token index the writer reads.
  - `check.mjs`: validator; exit 1 = fix the story.
  - `test_prompt.md`, `test_request.json`.
  - `test_run/`: story, stills, check, usage.
- **Demo history:** PoC 1 "Button" scored ~64 and PoC 2 "Clone" ~72 (owner). The target is professional animation.

## 4. Animation Empire master specification (where it lives)
- `empire/MASTER_PROMPT.md` (v1.1) is the canonical constitution. Only the owner revises it.
- `empire/INDEX.md` maps each task to the sections to read. Its stickman row overrides the old MM history rows.
- `empire/TRACKER.md` holds status and backlog, with six statuses; "deployed" is not "proven".
- `empire/USAGE_PRIORITY.md` + `empire/usage.py`: production has priority over development.

## 5. STAGE 2: exact next steps (library upgrade, zero tokens per video; prove each item on stills or contact sheets, never full renders)
1. **Auto-director pass** in `stickscript.js` (deterministic):
   - emotes and impact frames on faceplant, bonk and trip;
   - a music hit on big falls;
   - a camera kick on hard landings;
   - a carry pose (arm raised) whenever an item is held, with the item at hand height. This fixes the hip-height cookie
     in `test_run`.
2. **Quality lint** in `check.mjs` (warnings the writer must clear):
   - at least 2 camera kinds and at least 3 music cues;
   - a reaction after every fall;
   - item times given as labels, not numbers;
   - at least 1 side character;
   - an opening shot that is not a plain wide;
   - no overlay or CTA.
3. **Recurring-cast presets** (look, silhouette, gait, reaction set). Fix the names in the ROADMAP cast bible:
   - Pip (orange scarf + tuft, existing);
   - the rival (tall, angular, red headband);
   - the best friend (round, short, green beanie);
   - the mysterious one (thin, long coat, glowing eyes).
   All original: never copy Alan Becker or any other creator.
4. **Set kits:** kitchen (counter, fridge, shelf), rooftops/city, park, lab, obstacle course, portal/dimension fx.
   Colourful and lit, never grey. Replace the cheap wide-room and floating-platform look.
5. **New capabilities:**
   - grab/lift/throw objects;
   - two-character push, high-five, chase and carry;
   - gravity flip + portals;
   - grow, shrink and stretch;
   - destruction + particles.
6. After each item: update `LIBRARY.md` (keep it about 1.5k tokens), run `node channel2/stickman/check.mjs
   channel2/stickman/test_run/story.json`, and make a stills sheet (`render_video.mjs` stills mode, see
   `stick_lab.js`). Mark the item in the ROADMAP / `TRACKER.md`.
7. When stage 2 is done, start stage 3 (studio integration) as written in `ROADMAP_STICKMAN.md`.
   - `python3 channel2/studio/test_bot.py` must stay ALL OK.
   - Stage 4 is a private end-to-end run, sent via Telegram for the owner's approval.
   - Stage 5 is merge + /resume (owner permission).

## 6. Outstanding owner items
- ep49/ep55 artifacts: the owner saves them to Google Drive by hand before 2027-03-10 (links in `channel2/history/ARCHIVE.md`). Ask once whether it's done.
- ep86 v3 (history) is already PUBLIC (YouTube 4JSNZCqNuLw, published 2026-12-13 22:09 UTC). It is the last history
  upload. Nothing to do.
- Approve the first private stickman production (stage 4), then the merge to main (stage 5).
