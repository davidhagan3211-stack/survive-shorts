# Minute Mayhem = original stickman animation: the staged pivot (owner's executive decision, 2026-12-14)

**Active divisions.**
- **MINUTE MAYHEM:** original stickman animation. Same YouTube channel `UCIvYzCDl30jmX1rMyHDcEpw` and login, same studio Telegram bot.
- **AND THEN WHAT:** Roblox storytelling, completely unaffected.
- **Never Solved:** preserved (dormant).

The history format is archived and recoverable: `channel2/history/ARCHIVE.md`.

**Hard rules.**
- $0 and no new limits.
- No new channel, account or bot.
- Nothing deleted or unlisted without the owner's approval.
- The quality gate is not lowered.
- No public upload until the owner approves the first integrated production.
- NO like + subscribe overlay on stickman videos (owner 2026-12-14): never call `channel2/overlay/subscribe.py`; uninterrupted storytelling.
- Each stage is tested before the next. Run cheap capability tests (stills, sheets), not repeated full demos.

## Stages
| # | stage | status |
|---|---|---|
| 0 | Pause new historical productions (studio /pause via `c2-pause.yml`). Verified LIVE 2026-12-14 00:05 UTC: `studio-state` `c2.paused = true`, queue empty, no open jobs, both pivot migrations already applied (nothing on main can unpause), listener on main honours `paused` (no ideas, no queue, no auto-publish). ep49 + ep55 archived unpublished (owner). | DONE |
| 1 | Efficiency test: STICKSCRIPT (Claude writes JSON choreography, a deterministic compiler animates it). Result: 0.17 eq, 18 turns, 40 s, 41 JSON lines; 4.6x cheaper than MM, 9x cheaper than ATW. See `STICKMAN_DIVISION.md`. | DONE |
| 2 | Library upgrade, zero tokens per video. DONE 2026-12-14: cast Pip/Vex/Bo/Hush (`engine/stickplus.js` CAST), moves pickUp lift throw push highFive ride gravity portal grow stretch signature, set kits kitchen rooftops park lab course dimension + solids/breakAt/particles (`engine/stickkit.js`), auto-director + carry pose (`engine/stickscript.js`), quality lint (`check.mjs`), gold example `channel2/stickman/examples/donut_fridge.json` (24.6 s, lint clean). Proof stills: `channel2/stickman/stage2/`. | DONE |
| 3 | Studio integration. DONE 2026-12-14 on the branch: `channels.json` engine `stickman`; prompts `ideas_stickman.md`, `script_stickman.md` (beat sheet, 0 credits), `stick_write.md` (writer + shot-level corrections), `gate_stickman.md` (12 criteria, 75/100); bot routes real stickman productions to `c2-stick-produce.yml` (watchdog watches both workflows); wordless `make_stick.sh` (no overlay; gate fails any overlay/CTA); retries reuse a passing story. Tests ALL OK (test_bot incl. stickman routing, test_ai, test_gate). | DONE |
| 4 | Private end-to-end run. Details below. Triggered by `channel2/stickman/e2e_request.json` (c2-stick-produce.yml e2e mode); record in `channel2/stickman/e2e_run/`. | PIPELINE DONE, QUALITY < 75 |
| 5 | Deploy. Details below. | todo |

**Stage 2: library upgrade.**
- Auto-director in `stickscript.js`:
  - reactions, emotes and impacts on falls;
  - music hits;
  - a carry pose for held items.
- Quality lint in `check.mjs`.
- Recurring-cast presets: look, silhouette, gait, reaction set per character (cast bible below).
- Proper set kits: kitchen, rooftops, park, lab, obstacle course, portal and dimension fx.
- New capabilities:
  - grab/lift/throw objects;
  - two-character interactions (push, high-five, chase, carry);
  - gravity flip and portals;
  - transformations (grow, shrink, stretch);
  - environmental destruction and particles.

**Stage 3: studio integration.**
- `channels.json` `engine: "stickman"`, plus four prompts:
  - ideas: 5 per slot, from the catalogue, never repeating a premise;
  - stickscript writer;
  - gate: the owner's 12 criteria;
  - correction.
- Wordless path: no ElevenLabs call and no credits check (0 credits).
- `make_video.sh` path: stickscript render, `audio.py` events, music. No subscribe overlay; the gate should fail any overlay/CTA.
- Shot-level corrections: edit one shot or beat in the JSON and rebuild; no full regeneration.

**Stage 4: private end-to-end run.**
- One full automated run in verify mode: ideas → pick → write → check → render → gate.
- The MP4 is sent privately via Telegram for the owner's approval.
- 2026-12-14 RESULT (pipeline works; quality bar not yet met, threshold 75 unchanged):
  - run 49278109199 "Pip vs. the Gravity...": gate 62 FAIL, sent.
  - run 49280175579 "Pip vs. the Golden Key Race": gate 56, then 58 after the one automatic shot-level correction, FAIL; sent.
    It took 8.1 min in total, 145 s of render and 1.47 eq of Claude (Sonnet, 6 passes), with $0 cash and 0 ElevenLabs credits.
    Record: channel2/stickman/e2e_run/.
  - The gate's recurring findings: wide shots where the figures render small, mid-air shots with no set, the auto impact frame (an inverted white figure) reading as an off-cast glitch, and flat punchlines.
  - Fix so far: the check.mjs framing lint now measures Pip's drawn height from his joints (>= 320 px).
  - NEXT (owner's call): the impact-frame look and the ending/punchline rule in script_stickman.md, then one more e2e run.

**Stage 5: deploy.**
- Merge to main (owner permission), then /resume.
- Automatic public uploads at 12:00 and 19:00 UK, subject to the measured usage capacity.

## FINAL ART DIRECTION 2026-12-14 (owner): FROZEN until approved
Simple stickmen in illustrated grayscale worlds with selective colour and emotional lighting (memory/decisions.md; refs in channel2/stickman/simple/refs/).
Sent for approval: channel2/stickman/simple/cast_sheet_v2.jpg and env_sheet_v1.jpg (forest, night room, street, river).
APPROVED 2026-12-14 and INTEGRATED the same day (reskin on the unchanged motion system: engine/simpleskin.js, engine/stickgray.js; cast sam/lou/mia/gus; worlds forest river house nightroom street; gold example stickman/examples/house_donut.json). Private e2e demos: run 49356114423 (gate 62, 1.79 eq, 9.3 min) and run 49358552521 (gate 58->62, 1.77 eq, render 273 s, 11.3 min); $0; both < 75. Open issues: wide/clumped group shots, edge-cropped characters, few close-ups, cover frame. Stage 5 (merge + /resume) only after the owner approves the demo.

## CREATIVE CORRECTION 2026-12-14 (owner, earlier the same day; superseded)
The cast bible below is REJECTED: no scarf, no cartoon designs. The new direction is simple traditional stickmen on off-white simple settings (memory/decisions.md).
The next deliverable is the reference sheet in channel2/stickman/simple/, for approval. The pipeline (stages 3 and 4) is kept as-is but frozen.

## Cast bible (SUPERSEDED; was fixed 2026-12-14, stage 2; presets in `engine/stickplus.js` CAST)
| role | working name | silhouette / look | movement | personality |
|---|---|---|---|---|
| protagonist | **Pip** (`pip`) | black ink, orange scarf + tuft (existing) | quick, springy, momentum | curious, mischievous |
| rival | **Vex** (`vex`) | taller, angular, red headband, spiky hair | precise, chin up, show-off | competitive, vain |
| best friend | **Bo** (`bo`) | round head, short, green beanie | bouncy clumsy shuffle, late reactions | lovable, loyal |
| mysterious one | **Hush** (`hush`) | thin, long coat, glowing eyes | glides, portals | silent; bends the world (gravity, portals) |

Every character is original. Never copy Alan Becker's or any other creator's characters or designs.

## Content catalogue (rotate; never repeat a premise, room, transformation or ending)
- impossible challenges;
- transformations;
- gravity manipulation;
- portals and dimensions;
- parkour courses;
- competitions;
- unexpected superpowers;
- rivalries;
- physical comedy;
- mysterious objects;
- cloning;
- strange inventions;
- escalating chaos;
- adventure and suspense;
- emotional and satisfying stories.

## Owner answers (2026-12-14)
- Like + subscribe overlay on stickman videos: NO (removed for all new MM stickman videos).
- ep49 + ep55: leave unpublished; archived, assets preserved (`channel2/history/ARCHIVE.md`).

## 2026-12-14 EXECUTIVE INTERVENTION (owner) — supersedes the grayscale/wordless plan
The owner's four reference videos take priority (analysis `channel2/stickman/REFERENCE_ANALYSIS.md`). Narrated stories, simple 2D stickmen in detailed colourful 3D environments, story first, pre-production gate. Proposal for approval: `channel2/stickman/hybrid/PROPOSAL.md`. Next after approval: set/vehicle kit + SHOTSCRIPT + story gate + licensed music previews, then ONE private demo.
