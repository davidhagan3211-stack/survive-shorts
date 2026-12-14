# Animation Empire: implementation tracker (the checkpoint: update after every stage)

Status words: PASS (evidence shown), FAIL, PARTIAL, UNVERIFIED, PENDING (fix made, awaiting evidence), N/A.
Never mark PASS without evidence. Live = `main` (the bots run from main). Branch work is not live.

## Requirement matrix (owner's six statuses, 2026-12-13; update after every stage)

Statuses: **Not started** · **Under investigation** · **In development** (code on a branch) · **Tested** (stills/tests
pass, evidence named) · **Deployed** (on `main`, where the bots run) · **Verified in production** (used by a real
published/gated episode AND judged better by gate score or owner review). Deployed is NOT proven: only the last
status is.

| § | requirement | MM (history, 2D Canvas) | ATW (Roblox, Blender) | evidence / next |
|---|---|---|---|---|
| 7 | Rig: multiple viewing angles, consistent identity | Tested (rig.js view/TURNAROUND, stage 5) | Deployed (3D models turn by nature) | `_stage5_test` 8-angle turnaround |
| 7 | Full-body acting, gestures, anticipation/follow-through | Tested (20 poses Deployed; perform/GESTURES/BODY/cycles stage 5) | Deployed (actions in plan.json) | first real episode |
| 7 | Eye-lines, gaze, blink, lip-sync | Tested (lookAt, speak) | Deployed (face actions) | - |
| 7 | Multi-character interaction | Deployed (duo(), 8 kinds, stage 3) | Deployed (relationship staging) | not yet in a real MM episode |
| 7 | Object interaction, physical comedy | Tested (physics.js: ballistic, topple/chain, slip, shatter, collapse, rope; hitStop) | Deployed (props + falls rules in STORY_PIPELINE) | - |
| 7 | Procedural crowds + background activity | Deployed (crowd(), stage 2); Tested (life.js bgLife, stage 5) | Deployed (extras) | - |
| 7 | Weather and atmosphere | Deployed (rain/snow/fog/haze, stages 2-3); Tested (lightning, slanted storm, gusts, stage 5) | Deployed (storm + golden looks, ATW main e6cc93f) | ATW runs 49136705100/49136706959 |
| 7 | Water, fire, smoke, dust, environmental movement | Tested (naval.js frozen sea + cracking ice; weather.js waves/bigWave/splash/ripples, flame/embers/torch/blaze, dustKick, birds, sway) | Not started (no water/fire FX in the Roblox sets) | ATW: investigate EEVEE particles |
| 7 | Physics, collisions, destruction | Tested (closed-form, deterministic) | Under investigation (Blender rigid body; Rapier rejected) | - |
| 7 | Camera moves and transitions | Deployed (camOn/camMove/handheld/kick/crash zoom/whip/iris/ink/drop) | Deployed (shot types/angles) | - |
| 7 | Layered historical environments | Deployed (interiors.js 6 rooms, layers(), foreground) ; Tested (market: stalls, bunting, life) | n/a | - |
| 7 | Maps and information design | Deployed (mapfx.js physical map actions) | n/a | - |
| 7 | Lighting and colour | Deployed (light.js: darkness, pools, shafts, silhouettes, rim, grades) | Deployed (storm/golden on ATW main e6cc93f) | first ATW video that uses one |
| 8 | Audio-first choreography, sound sync | Tested (sync.js hit/lead/pauses/stresses/hitStop) ; Not started: J/L cuts in audio.py | Deployed (sfx per action) | audio.py backlog |
| 12 | Professional composition checks | Deployed (rules 18-20); Tested (automatic audit + gate composition checks, stage 6) | Deployed (critic.md) | first real build with audit.json |
| 17 | Reusable story-specific components | Deployed (period modules: pastry.js, mincemeat.js, prague.js ...) | Deployed (sets_*.py) | - |
| 7 | Capabilities known to the automatic director | Deployed (CAPABILITIES.md index incl. "when / not when"; produce_film.md); stage 5 lines on branch | Deployed (STORY_PIPELINE.md incl. when to use storm/golden) | - |
| 9 | Scene manifest / data contract | Under investigation (episodes are JS, word-anchored) | Deployed (plan.json) | - |
| 10 | State machine, checkpoints, idempotent uploads | Deployed (studio) | Deployed | - |
| 14 | Claude usage measured | Deployed (write + film); listener ai.py passes Not started | Deployed (usage.jsonl) | - |
| 13 | Retention analytics loop | Not started for history (no public history video yet) | Deployed | E1 |
| 21 | External repos | see EXTERNAL_STUDY.md: Lemo, ShotCraft, PixelFX principles adopted; librosa, Manim under investigation; Rapier, Blender MCP rejected for live bots | | - |
| - | Any of the above **Verified in production** | none yet | none yet | first episode on the new kit: compare gate score/usage with ep49 (7.6) / ep55 (7.3) |

## Recurring problems (owner reviews + gate; cause -> permanent fix; status)
| problem | seen in | root cause | permanent fix | status |
|---|---|---|---|---|
| Mayhem Meter too often | ep49, ep55, ep86 | rule allowed 2-4 beats, not checked | meter retired (draws nothing) + audit fails any meter | In development (branch) |
| repeated backgrounds / layouts | ep49, ep55, ep86 (dawn x13) | variety cap only in the prompt | gate source check: a backdrop kind > 2 (sunburst > 1) fails | In development |
| overlapping / cut-off labels | ep86 (33-36, 50-53 s) | no check | audit: text cut off, overlap, > 1 label -> gate fail | Tested (audit reproduces ep86's faults) |
| dark, unreadable scenes | ep86 (14-18 s) | rule 20 asked for darkness + silhouettes | rule 20 rewritten (lit subject); audit fails dark stretches | Tested |
| awkward horse anatomy, legs-only frames | ep86 | no horse rig; improvised limbs | animals.js steed(); rule 21 | Tested (stills) |
| small repeated ships | ep86 | no ship asset | naval.js manOfWar() | Tested (stills) |
| characters facing camera, few poses | ep55, ep86 | stage-2 arm poses only | duo(), rig.js perform/GESTURES/cycles, view() | Tested |
| unsupported narration claim | ep86 v2 | gate treated it as "minor" | script: legends spoken as legends; gate: unsupported claim = fact failure | In development |
| whole film rewritten for a small fault | ep55 v2, ep86 v2 | correction prompt had no scope | corrections change only the failed time ranges | In development |
| film usage under-counted | ep86 v1 | a late background-task turn replaces the usage fields | note; cost (cumulative) is right | Under investigation |
Evidence for ep86: empire/reviews/ep86_fleet_investigation.md.

## Phase A baseline: 2026-12-13 (read-only; main 5eb753e)

| # | requirement (brief §) | evidence | status | next / smallest fix |
|---|---|---|---|---|
| A1 | MM runs the history engine from main (§1, 18A) | runs on main 5eb753e; ep49/ep55 are history topics; studio-state `engine` history | PASS | - |
| A2 | MM two quality uploads a day (§1, 2) | since 12-10: 2 productions in 3 days; ep49 Pastry War gate failed twice -> `review` (waits for owner); ep55 Operation Mincemeat waited 12-10 20:05 -> 12-13 16:05 on the **weekly Claude limit**; 0 history videos published by the bot | FAIL | B1, B2 |
| A3 | ATW twice daily (§1) | town-story-engine: 13 success / 6 failure of the last 19 runs; every failure = `pick`: "You've hit your weekly limit" (HTTP 429). 3 videos since 12-09 | FAIL | B1 |
| A4 | Never Solved dormant (§1) | `survive` runs end in 6-13 s (SCHEDULE_ON off), no uploads | PASS | - |
| A5 | No permanent Mayhem meter, no early CTA (§5, 12) | rules 13-17 + gate.py overlay 14-26 s on main a988936. ep55 v1 (12-13, built after them): overlay ~22.5 s (PASS); meter still on 36-60 s, CAUGHT by the gate (v1 failed, fix notes list it) -> v2 correction running | PARTIAL | the new scaffold makes the meter beat-only by construction (C2); check ep55 v2 |
| A6 | Close-ups, dramatic light, angles (§7 camera, references) | Pastry sheet: mostly medium-wide, flat walls/skies | PENDING | rule 18 (branch, this stage) |
| A7 | Budget $0 cash, MM 60,000 credits (§14) | channels.json 60000; ledger usd 0.0 for every item; `c2-credits` runs succeed since 12-12 | PASS (cap) / UNVERIFIED (real ElevenLabs balance, owner said not needed) | - |
| A8 | Claude usage measured per stage (§14) | MM: `claude_run.py` JSON usage live on main f3d0c60 (12-13 16:17): log line `CLAUDE_USAGE`, job summary, and (branch e864557) `stories/SLUG/usage.jsonl`. ATW: already measured per pass in `videos/*/usage.jsonl` since 12-08 | PARTIAL | first real MM numbers = ep55 v2 run; listener ideas/script/gate passes (ai.py) not yet counted |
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
- **B2 Measure Claude usage per stage** (A8): live for the MM production film/write stages; ATW already measured.
- **B3 Reduce film-stage tokens without losing quality**: the film stage writes a ~470-line episode from scratch
  each time. Candidates: reusable shot helpers (hook, map dive, ejection, crowd reaction) in the engine so episodes
  call them; fewer still-check rounds. Decide after B2 data from 2-3 productions.
- **B4 ep49 Pastry War** waits in `review` for the owner (post / redo / reject).
- **C1** Check ep55 against rules 13-18 when it finishes (sheet.png, gate notes): evidence for A5.
- **D1** Section-21 study: Lemo Opuscar + Video ShotCraft, reference only, notes into REFERENCES.md.
- **E1** First history retention report once >= 2 public history videos are 48 h old.

## Measurements (real, from committed logs; API-price equivalents, the plan is not billed per token)
- ATW per video (3 videos, 12-10..12-13, Sonnet): draft 23-26 turns, 1.6-2.0 M cache-read, 29-41 k output, $0.83-1.05;
  critic $0.10-0.12; final 6-8 turns, 0.7-1.1 M cache-read, $0.32-0.42; score $0.10-0.11 -> **$1.36-1.64 per video**,
  draft = ~60 % (matches the brief's earlier report). Plus the pick pass (not logged).
- MM ep55 Operation Mincemeat v2 (picture-only correction, run 49133838139, 12-13): write 4 turns, 29 s, 142 k
  cache-read, 4.3 k out, $0.16; film 27 turns, 488 s, 1.06 M cache-read, 16.8 k out, $0.62 -> $0.79 for the
  correction (v1's full film pass was not measured: it started before the logging went live). Gate: creative 66.

## Subjective creative reviews (owner's visual review; NOT audience retention data)
| episode | score | main notes |
|---|---|---|
| Pastry War ep49 (12-10) | ~7.6 | early repeated compositions, meter + early overlay, later events + loop stronger |
| Operation Mincemeat ep55 (12-13, baseline for the master brief) | ~7.3 | excellent topic; basic repetitive interiors, characters facing the audience, few poses, little cinematic light/shadow, explanation instead of immersion, weak opening, little depth, repetitive compositions, little suspense, meter still in several scenes |

## Stage log
- 2026-12-13 stage 1 (branch `claude/keen-knuth-amfuv4`): brief stored (`empire/`), index, references summary,
  tracker; STYLE_GUIDE rule 18 + one line each in script/film/gate prompts; `claude_run.py` now runs
  `--output-format json` and prints `CLAUDE_USAGE {stage, ep, tokens, turns, seconds, api_usd_equiv}` to the log and
  the job summary (limit detection unchanged: test `test_claude_run_usage`). Tests: `test_bot.py` ALL OK.
  Merged to main f3d0c60 (owner approved). Rollback: revert the commit.
- 2026-12-13 stage 2 (branch): MM usage also saved per episode (`usage.jsonl`, committed with the film);
  engine `episode.js` (shared scaffold: meter only via `meter(a,b,level)` beats) + `direction.js` (camera close-ups
  `camOn`, `camMove`, handheld, kick, crash zoom; backdrops sunset/night/dawn/storm/sunburst/flag/spotlight/war;
  transitions whip/iris/flash/ink/drop; 20 poses via `act()`; reacting `crowd()`; emotes, confetti, debris, smoke,
  rain, snow, impact rings, compare bars; freeze/slow-motion); `engine/CAPABILITIES.md` index; film prompt now reads
  the index instead of the whole engine (~2,900 lines) and builds on the scaffold. Evidence: stills of
  `episodes/_direction_test.js` (6 shots: close-up push, night crowd gasp, sunburst cheer + beat meter, flag backdrop
  + point/cower, storm crash zoom + freeze, 20-pose grid) all render; `--events` gives duration/overlay/sfx;
  `test_bot.py` ALL OK. Not yet used by a real episode. Study of Lemo Opuscar + Video ShotCraft ->
  `empire/EXTERNAL_STUDY.md`, STYLE_GUIDE rule 19, prompts.
- 2026-12-13 stage 3 (branch): engine `light.js` (darkness with light holes, lamp pools, window shafts with dust,
  flicker, colour grades, floor + noir wall shadows, silhouettes, rim light, contact shadows, haze, fog) and
  `interiors.js` (one-point perspective rooms: 6 period presets, 12 wall items on back and side walls, beams, tiles,
  boards, carpet, window light shafts, movable vanishing point; foreground framing objects x9); `duo()` two-person
  choreography (8 kinds) and `blend()` pose easing; STYLE_GUIDE rule 20 (from the Mincemeat review); prompts.
  Evidence: stills of `episodes/_stage3_test.js` (noir 1940s office hand-over with lamp + wall shadow + typewriter
  foreground; palace argument with crowd reacting and curtain foreground; tavern firelight with rim light; cell
  with a silhouette in the doorway, darkness and fog); two bugs found and fixed in stills (darkness/grade zoomed by
  the camera; room edges visible on zoom). Not yet used by a real episode.
- 2026-12-13 stage 4 (branch): engine `motion.js` (stepped "on twos" timing, sakuga holds, springs, wind-up,
  squash; impact frame (inverted flash + focus lines), motion arcs, knock-off; multi-plane depth `layers()` with blur,
  haze and saturation per plane; comic `panels()` + 4 layouts) and `mapfx.js` (paper-map actions: flat/lift/slap/peel
  a country with a height shadow, cut along a border with scissors, hopping tokens, planted flags). Evidence: stills of
  `episodes/_stage4_test.js` (map cut + lift + slap + flag + token on the 50m world; multiplane street; impact frame +
  knock-off; three panels) all render; `test_bot.py` ALL OK. Not yet used by a real episode.
- 2026-12-13 deeper study notes (Lemo / ShotCraft, principles only, nothing installed): one world-to-screen function
  for camera and props; characters stepped on twos while the camera moves smoothly (now `steps()`); a read-check
  for captions (each caption on screen >= its reading time); voice about 10 dB over music; grain added once in
  ffmpeg instead of per frame (possible size win: not adopted, identity risk, test first); tension moves (slow push,
  held breath, sudden cut), sakuga peaks only at story beats, depth layers.
- 2026-12-13 ATW (Roblox, town-story-engine) audit: it already has an EEVEE look system (8 looks, per-beat
  `"look"`), depth of field, bloom and grading; gaps: no storm or golden-hour look, no dramatic rim/spot light rig.
  Added `LOOKS["storm"]` and `LOOKS["golden"]` (data only, used only when a set or beat names them) on the ATW
  branch `claude/keen-knuth-amfuv4`; evidence: private `scene-test.yml` runs 49136705100 (storm) + 49136706959
  (golden), park set, 3 angles each: storm = slate overcast sky, cool flat light, faces still readable; golden =
  warm sunset sky, long warm shadows, readable. Both pass.
  Merged to ATW main e6cc93f (owner approved 12-13) with a STORY_PIPELINE line on when to use them.
- 2026-12-13 stage 5 (branch): `rig.js` (8 viewing angles, gaze, walk/run/tiptoe/march/stagger/pace cycles, ground
  poses, acting performances with blended keys + 11 ready gestures, lip-sync), `physics.js` (closed-form bouncing,
  toppling, domino chains, pendulums, slips, shatter of 5 materials, block collapse, ropes, impact shake),
  `weather.js` (lightning + flash, slanted storm rain with splashes, gusts, sway, layered sea + floating, big wave,
  splash, ripples, flames, embers, glow, torch, candle, burning roofs, dust kicks, birds that scatter), `life.js`
  (procedural background people: walkers, chatting pairs, sweepers, carriers, kids, dogs, sitters, street that
  reacts; market stalls, bunting), `sync.js` (hits on spoken words with their SFX, wind-up lead, pauses, stresses,
  beat grid, cuts on words, hit-stop + rock-back). Evidence: `episodes/_stage5_test.js` stills at 1.5-16.9 s all
  render (one bug found + fixed: ship hidden behind the sea -> waves `from/to` layers); node checks of sync/physics
  maths. CAPABILITIES.md has "when / not when" per module; produce_film.md names the stage 5 kit. Not used by a
  real episode yet.
- 2026-12-13 §21 registry finished (reference only, README + LICENCE read, nothing installed): PixelFX (MIT) ->
  hit-stop/rock-back adopted; librosa (ISC) and Manim (MIT) under investigation; React Three Rapier (MIT) and
  Blender MCP (GPL-3 since 2.4.0, code execution) rejected for live bots. Details: EXTERNAL_STUDY.md.
- 2026-12-13 ep86 board (owner's reference: dramatic opening over cracking ice under towering warships, immersive
  frozen fleet, crew reactions at the rail, expressive horses): ep86 v1/v2 gate creative 70 (meter overused, murky
  14-24 s, labels, repeated ice-and-distant-ships layouts) -> `review`. New reusable `naval.js` (man-of-war with
  rigging, winter snow/icicles, ice collar, flags; perspective ice with growing cracks; sailors reacting at a rail)
  and `animals.js` (acting horse: gallop/trot/walk/tiptoe gaits, 7 expressions, cloth socks, breath, rider point;
  hoof spray). Evidence: `_ice_board_test` stills (4 shots from the board); fixes from the stills: furled sails read
  as plates -> bundles; ice horizon -> far shore band; thin legs; overlapping horses. Boards saved (downscaled) in
  references/original_concepts/. Redo of ep86 waits for: stage 5 + this on main, then the owner's "changes" reply.
- 2026-12-13 stage 6 (branch), owner review of ep86 (~68/100, agrees with the gate's 70; not published, threshold
  unchanged): investigation report (empire/reviews/ep86_fleet_investigation.md: commit, engine, per-capability
  selected/rendered/effect from the code, logs, sheet and an audit). Automatic composition audit
  (`render_video.mjs --audit`: text boxes recorded by caption/stampText/bubble/meter, brightness and detail per
  0.25 s) in make_video.sh; gate.py `composition_problems` + source check of backdrop repetition; gate.json
  `failures` = technical / factual / composition / creative. Evidence: on ep86's real code + words the audit finds
  the meter at 29.6 and 46.8 s, too dark at 14.6-16.3 s, text cut off at 33.8 and 50.5 s, two labels at 34.3 s (the
  same faults the reviewer and the owner named); on the approved test scenes it raises nothing false
  (_ice_board, _stage3/4 clean; _stage5's sparse night scene flagged as empty, fair). Meter retired; rule 20 darkness
  rewritten; rule 21 (anatomy, legs-only frames, backdrop cap, labels, legends); per-shot corrections; test_bot ALL OK.
- 2026-12-13 DEPLOYED to main faf0b9e (owner approved): stages 5 + 6, naval.js, animals.js, composition audit, retired
  meter, rules 20-21. Next real production is the first test; nothing is Verified in production yet.
- Next (old list): (1) read ep55 v2 result + its usage.jsonl/CLAUDE_USAGE; (2) first episode on the scaffold: compare its film
  usage and gate score with ep49/ep55; (3) audio.py: J/L-cuts and silences before the turn (rule 19 sound);
  (4) count the listener's ai.py passes (ideas/script/gate) in usage.
- 2026-12-13 ep86 v3 PRIVATE redo (branch, owner review pending; nothing uploaded, studio state untouched): first real
  episode using steed() (every horse), manOfWar/iceField/railCrew (opening ice cracks under the hooves, rail reactions,
  14-ship pan), readable moonlit night (no silhouettes), varied winter skies (each kind <= 2, no sunburst), no meter,
  Dutch flag kept (FACTS), wax seal instead of a 2nd label, one label at a time. Narration: the unsupported "So the
  captain talked." cut from the existing take (no new credits). Evidence: composition audit "no problems", gate
  technical [] (with v2 meta), source check clean; paid Claude review not run. Status of naval/animals/audit:
  Tested in a real episode; "Verified in production" only after the owner approves and it is published.
- 2026-12-13 EVIDENCE (owner visual review): ep86 v3 ~80/100 vs v2 ~68/100: "meaningful improvement in horse anatomy,
  ship detail, character perspectives, environmental activity, nighttime readability and overall visual composition".
  First real-episode proof for: animals.js steed (+hoofSpray), naval.js manOfWar/iceField/crack/railCrew, rig BODY
  poses, readable-night rule 20, backdrop cap, label rule 21, the composition audit. Visuals approved for publication
  (one-off manual review; automatic gate stays at 75). Fact check vs FACTS (updated for v3) and technical checks pass;
  staged as studio ep86 v3 (artifact run 49170206689, kept to 2027-03-13), waiting for the owner's "post"/"schedule".
  Status: these capabilities -> "Verified in production" once v3 is live on YouTube. The master package is NOT complete.
- NEXT (owner priorities 2026-12-13, target far above the gate): stage 7 = perspective + depth (3/4 and low/high angle
  sets, layered parallax, foreground framing, fewer flat side views); immersive historical environments + richer
  interiors (props, practical light, atmosphere); dramatic lighting/volumetrics; camera choreography (orbit/track/crane
  moves, motivated cuts); advanced acting (multi-character beats, reactions, holds); entertaining explanatory
  sequences (diagram-in-world, maps with characters). External repos: continue (librosa, Manim under investigation).
- 2026-12-13 STICKMAN DIVISION PoC (owner brief): engine/stick.js (stickman rig on the shared pose format, two-bone IK,
  planted feet, squash/stretch, smears, 15 faces) = Tested; "The Button That Should Never Be Pressed" 26.5 s wordless
  loop, 55 s render, 0 credits, audit clean; sent privately (c2-review-send). Report: empire/STICKMAN_DIVISION.md.
- 2026-12-13 STICKMAN V2 (owner brief, PoC 1 scored ~64): choreography library engine/stickmove.js + set kit engine/stickset.js =
  Tested; PoC 2 "Every Time He Jumps, He Creates a Clone" 32.1 s wordless loop, 89 s build, audit clean, 0 credits;
  sent privately for review. Next library items: skyFall, carry(prop), spill(); gate idea: hero-visibility check.
- 2026-12-13 USAGE PRIORITY (owner brief): empire/usage.py ledger+guard, CLAUDE.md rule "production has priority",
  ai.py usage logging (listener/gate passes, closes the A8 gap) = Tested on branch; workflow SLUG edits need merge.
  Findings: dev ~33 eq/day vs MM ~0.8 + ATW ~1.5 per video; 5 h cap >= ~17-20 eq (calibrated lower bound); 13 Dec
  limit came from outside this container. Open: ATW limit resume. Report: empire/USAGE_PRIORITY.md.
- 2026-12-13 STICKMAN V3 (PoC 2 scored ~72): solid rig + knockout outlines, physics-timed leap, parkour (vault, wall
  kick, ledge), comedy (bonk, trip), camera follow, crowd spots, hero/clone looks = Tested (stills, stick_lab.js);
  no new demo. Measured: PoC1 3.8 eq, PoC2 3.4 eq (interactive), vs MM 0.8 / ATW 1.5 per automated video.
  Next: one automated dry-run pass to MEASURE eq/video (owner go-ahead needed).
- 2026-12-13 STICKSCRIPT efficiency test (owner-approved, ONE run, stick-test.yml run 49181269930):
  - What it is: a choreography language (engine/stickscript.js compiler, check.mjs validator, LIBRARY.md 1.4k-token index) = Tested.
  - Measured: fresh context 1 call / 18 turns / 0.17 eq / 40 s / 41 JSON lines / 0 credits / $0. That is 4.6x cheaper than MM (0.79) and 9x cheaper than ATW (1.54).
  - Story quality is thin; fixes are deterministic (auto-director, lint, cast presets, sets).
  - Report: empire/STICKMAN_DIVISION.md.
- 2026-12-14 EXECUTIVE PIVOT (owner): Minute Mayhem = original stickman animation; ATW unchanged; history archived (channel2/history/ARCHIVE.md).
  - Studio paused (stage 0 done).
  - Staged roadmap and cast bible: empire/ROADMAP_STICKMAN.md. NEXT = stage 2 library upgrade (stills-tested), then stage 3 studio integration, stage 4 private end-to-end run for the owner's approval, stage 5 deploy (merge needs the owner's permission).
  - All V1.1 capabilities stay in the shared engine core.
- 2026-12-14 STICKMAN STAGE 2 = Tested (stills/sheets only, 0 credits): recurring cast Pip/Vex/Bo/Hush (look, silhouette, gait, reaction set),
  new moves (pickUp lift throw push highFive ride gravity portal grow stretch signature), six set kits + breakable solids + particles,
  auto-director (emotes, dust, kicks, <=3 impact frames, music hits, carry pose, portal rings), check.mjs quality lint, gold example
  channel2/stickman/examples/donut_fridge.json. Proof: channel2/stickman/stage2/*.jpg. NEXT = stage 3 studio integration.
