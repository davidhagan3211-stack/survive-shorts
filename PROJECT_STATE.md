# PROJECT_STATE: where the studio work stands (last updated 2026-12-04)

Read this together with `CLAUDE.md`, which holds the permanent rules. This file records **state**: what exists,
what was decided, what was tried and failed, and what comes next. A fresh session should continue from
"NEXT STEPS" and **not** rebuild, redesign or re-tune anything listed here as done or approved.

---------------------------------------------------------------------------------------------------------------
## 1. Where we are right now (2026-12-04)

**LATEST (2026-12-04 afternoon), read first:**
- The user retired the old narrator (CLAUDE.md "NARRATOR") and asked for an audition. Five premade ElevenLabs voices
  were sent to Telegram (`studio/voice_audition/candidates.json`: 1 Liam, 2 Brian, 3 Roger, 4 Charlie, 5 Callum;
  `studio-audition.yml`, artifact run 47304287882 + 47304579053). **Blocked on the user's pick. No full animation
  render until then.** After the pick: record voice ID/settings/delivery in CLAUDE.md + memory and lock it.
- Production 001 REWORK = `studio/stories/gravity_rework/` (board `gravity_rework.json`, 31.5 s, 22 beats, 0 FAIL,
  checked in real low-res stills; storyboard sent to Telegram). Next: voice take with the new narrator
  (plan.json voice_text still to write, fast and energetic), pace, recompile with real words, cloud preview, QC, Telegram.
  The original v5 is archived: tag `production-001-v5-original`, `~/never-solved-archive/`.
- Production 002 `tiny_max`: preview run 47303083558 rendered with the OLD voice. QC fixes applied afterwards (edge
  shot, chase camera, exposure). It needs a new voice take, re-timing and a new preview once the narrator is picked.
- Gravity v5 was reviewed by the user: approved look, but "too slow, predictable, visually empty". That led to the
  permanent ENTERTAINMENT AND RETENTION STANDARDS in CLAUDE.md.


Two productions are in flight. Neither has gone to the user yet: each preview is QC'd first (section 2a), then
sent to Telegram for approval. **No full render and no new ElevenLabs voice take before the user approves.**

### 1a. Blizzard v6 (Max): visual-storytelling upgrade, commit b1c0644
- Spec `studio/stories/blizzard_max/spec.json` (23 beats, `story_standard`, 34.62 s) -> `boards/blizzard_max.json`.
  `spec_v5.json` keeps the previous version. Edit `spec.json` directly (its old generator script is gone).
- What changed (user's "FULL VIDEO REVIEW" request): tent shakes and collapses (poles bend), Max wakes, glove on the
  red torch switch (extreme close-up), POV whiteout of his hands, digging + planting + securing the torch, three
  synced flashes, a detailed right-hand-drive snowplow (cab, turning wheels, springs, blade, spray, opening driver's
  window) revealed from a low angle, a believable sunrise (sun disc + dawn sky, exposure keyed down), and the
  driver (Nina) stops, opens the window and asks for directions; Max's unimpressed reaction with a comic pause.
- Animatic: **0 FAIL** (was 479), 271 WARN.
- v6 low-res preview (run 47238159268) rendered fine but failed QC (section 6). v7 fixes are in commit 30111c2
  (animatic 0 FAIL); v7 preview = run 47245807556 (failed my QC: drift occlusion, section 6); v8 = run **47253981883**
  (`resume_run=47245807556@240-1039`).
- Voice: the only take is the OLD Nina take (`free/stories/a_blizzard_with/`, git-ignored, this Chromebook only),
  used for timing/captions with `--rename "Nina=Max,Her=His,She=He,her=his"`. Not usable for the final.

### 1b. Gravity (Max): "What If Gravity Disappeared for 5 Seconds?", commits 8c47fcf + 2eb50f4
- First production under `studio/CREATIVE_DIRECTION.md` (the permanent creative standard). Idea bank with 30 ranked
  ideas and the top 5 developed: `studio/stories/IDEAS.md`.
- Story folder `studio/stories/gravity_max/`: `story.md` (title, hook, plot, motivations, arc, gate score 88/100,
  assets, continuity), `narration.txt` (82 words, 14 sentences), `spec.json` (22 beats, `story_standard`, every
  beat with all 10 story fields), `words_est.json` (ESTIMATED timing from `director/est_words.py`: no voice, no
  credits; 4.0 syllables/s, calibrated on the blizzard take's 4.3).
- Source of truth: `studio/stories/gravity_max/make_spec.py` (edit it, run it -> spec.json, then compose).
- Board `boards/gravity_max.json`: 43.87 s, `check_board.py` OK, animatic **0 FAIL** (44 continuity, 72 joint and
  24 framing WARN).
- Low-res cloud preview: run **47241141100** (preview, 20 parts, telegram=false), started 01:12 UTC. First test of
  the kitchen render-mode code: kitchen meshes, clock keys, flakes + milk meshes, the floating neighbour rig.
- Choreography (story time is stretched: the oven clock shows 08:14:00 -> 08:14:05 over ~30 s of slow motion):
  breakfast -> gravity off at 1.9 s -> spoon floats out of his hand -> he floats up (superhero pose) -> swims over
  the table -> his kick sends the table down and him into the ceiling (face down, 2.3 m) -> exterior: street floats
  -> clock 08:14:04, he realises -> POV down -> grabs the floating cushion (glide_to his hand) -> flips upright, cushion
  under him -> 08:14:05: the room crashes down while he hangs in the air and waves (cartoon hang) -> street crashes
  (street gravity returns 2.4 s later: a cut-away overlap) -> he lands on the cushion, brushes his shoulder -> the
  bowl, stuck to the ceiling, drops onto his head -> silence, one last cornflake lands on the bowl.

### 1c. Autonomous production pipeline (GitHub Actions; guide `studio/ci/PIPELINE.md`)
- `studio-produce.yml`: plan -> parallel render (in-job retry) -> frame verification -> refill of missing frames only
  -> animatic pass + assemble (SFX, captions, storyboard) -> QC report -> Telegram (secrets only) -> metrics ledger
  (branch `production-log`). `studio-restart.yml` restarts any stage from an earlier run.
- **Tested:** T1 and T3 passed. T2 found a real bug (render jobs did not get `--board`; fixed in 89e6609) and
  delivered the failure notice to Telegram. T2b, the fault-injection rerun (run 47226980687,
  `test_sim="retry:5,6;lost:25"`): in-job retry re-rendered frames 5-6, refill rendered frame 25, assemble, qc and
  notify all succeeded. The run shows "failure" only because the part that lost frame 25 exits 1 by design.
- T2b's metrics ledger entry (branch `production-log`, `productions.jsonl`) confirms `parts_retried_in_job: 1`,
  `refilled_frames: 1`, `delivered: true` (Telegram accepted the message), QC WARN (8 PASS / 9 WARN / 0 FAIL scenes),
  `cost_usd_actual: 0.0`, `elevenlabs_credits: 0`. **Every pipeline stage has now passed a real test.**

## 2. NEXT STEPS (in order)

1. **Blizzard v6 preview (run 47238159268):** when it finishes, download `production` + `qc` (+ `frames-*` if
   needed) and do the full QC in 2a, including the muted test (watch it with no sound). Fix what it finds,
   re-render only the affected frames (`resume_run` / `frames`), repeat until clean.
2. **Gravity preview (run 47241141100):** the same. Check especially: the kitchen reads (window + street visible,
   clock legible in the inserts), floating props never intersect Max, the cushion is in his hand from the grab
   and under him from S9, the bowl lands upside down on his head, the neighbour rig looks right, and no camera
   sits inside a wall.
3. Send each clean preview to Telegram with the storyboard and QC summary ("🧭 NEVER SOLVED" first; credentials
   from keys.env without printing them, or `studio-restart.yml` stage=notify with telegram=true). Ask the user:
   (a) approve the storyboard + preview; (b) approve a new Max voice take for each story (ElevenLabs credits).
4. **Wait for approval.** After it: voice in Actions from secrets (never commit audio or words.json) -> recompile
   with the real words.json (no `--rename`; `sentences_check` guards the count) -> check_board + animatic 0 FAIL
   -> full render (`studio-produce.yml` quality=final) -> `finish.py` voice mix -> cover (thumbnail rule) ->
   Telegram.
5. Next stories from the idea bank: the time machine and gold-touch ideas reuse the kitchen and the zero-g/prop
   systems.

### 2a. QC review of a rendered preview (user requirement, 2026-12-03: never rely on one frame per scene)
1. `~/town-shorts/.venv/bin/python studio/director/qc.py FRAMES_DIR FRAMES_DIR/board.json QC_DIR` (about 30 s).
   It writes `scene_XX.png` (every scene, a frame every 5 frames, labelled with the beat's intent), `graph.png`
   (motion and brightness per frame, cuts marked) and `report.txt`. The flags are POP, STATIC, LIGHT, SAME_COMP,
   WASHED, OPENING and MISSING.
2. Read **every** scene sheet. Check:
   - body mechanics (balance, weight, no snaps);
   - camera clipping, awkward angles and sudden transitions;
   - floating or colliding objects;
   - Max looking the same in every shot (colours not washed out);
   - consistent lighting and environment;
   - does each scene tell its beat with the sound off;
   - static or repeated poses;
   - the first 3 s grab attention;
   - every scene earns its place.
3. Watch the assembled video at real speed (ffmpeg contact strips / frame steps around the cuts).
4. Write every issue found and its permanent fix into section 6 below.

Known open items (not blocking):
- **Multiple characters in one board are not supported yet:** two `Nina()` rigs would collide on object names.
  Needed before any two-character story.
- **Some WARNs remain** in blizzard_max:
  - foot snaps of 23° during the multi-step turn (f229-255);
  - wrist bends of 92° for 2-3 frames at the brace release (f82-84, f404-406);
  - hand.L misses its target during hugs (f34-74, f324-396).
  All are acceptable for the preview; polish only if they show in real frames.
- **There is no voice-generation step for studio boards in `studio.yml` yet:** the bot's `free/voice.py`
  (eleven_v3, voice-ID secret) is the tool to reuse.

---------------------------------------------------------------------------------------------------------------
## 3. Architecture and file locations

### Machines and dependencies
- **Chromebook (2.7 GB RAM):** NEVER renders full videos. Allowed here: scene builds, `--animatic`, the
  validator, tiny stills, Pillow sheets, and ffmpeg assembly.
  - Local Blender: `~/.cache/blender/blender-4.5.17-linux-x64/blender`.
  - Python with Pillow: `~/town-shorts/.venv/bin/python`.
  - `gh` is at `~/.local/bin/gh`.
- **GitHub Actions `.github/workflows/studio.yml`:**
  - Blender 4.5.17 LTS, Cycles on CPU, ubuntu-24.04;
  - inputs: `script`, `frames`, `parts` (1-20 runners), `args`, `recover`;
  - each part uploads `frames-N`; the `assemble` job runs `studio/director/assemble.py` -> `studio-result`.
- **Git:** the repo has no committer identity set. Commit with env vars
  `GIT_AUTHOR_NAME/EMAIL` + `GIT_COMMITTER_NAME/EMAIL`, set to
  `davidhagan3211-stack` / `davidhagan3211-stack@users.noreply.github.com`.

### Studio files (`studio/`)

| path | role |
|---|---|
| `sk/nina.py` | the character rig + materials (`class Nina(coll, style=None, outfit=None)`); `STYLES` (identities: `nina`, `max`), `OUTFITS` (`max_winter`), `resolve_style()`. Additions only. |
| `sk/world.py` | blizzard set: snow ground, tent (`TENT=(1.55,1.75)`, yaw -24°), plow (`PLOW_DIR=(-0.55,0.835)`), fog, sky. Additions only. |
| `sk/util.py`, `sk/pose.py` | material recipes (`principled`), `base_pose(yaw)`. Additions only. |
| `demo.py` | v1 reference scene: never change. |
| `render_board.py` | board JSON -> Blender scene -> frames. Args: `--board --frames --part --parts --out --res(1) --samples(40) --fast --animatic --nosnow --exposure`. Also writes events.json / board.json for assembly. Holds the snow FX bursts, glare/bloom, `plow_fill` light, the env timeline (`fog`, `dawn`, `bury_tent`), props and macros. |
| `preview.sh` | `./studio/preview.sh BOARD OUTDIR`: local animatic + validator (prints `VALIDATION: n fail frames`), then `animatic.mp4` + `sheet.png`. Writes `OUTDIR/validation.json`. |
| `turnaround.py` | model-sheet stills: frames 1-16 (nina/max front, 3/4, side, back, faces). The character turns, the camera stays put. |
| `test_model.py` | quick character stills (`--style --views --samples`). |
| `sfx.py` | sound effects. |
| `BOARD_GUIDE.md` | how to write a board (shots, actions, targets, anchors). |
| `catalogue.json` | generated by `director/catalogue.py`: every action, face and macro with parameters and validation status. The checker and the renderer enforce it. |
| `boards/` | `flashlight_v2.json` (approved 5-s demo), `library_reel_1.json`, `max_motion_test.json`, `blizzard_max.json`. |
| `sk/kitchen.py` | kitchen + street set (2026-12-04): room 5.2 x 4.8 x 2.55 m (floor z 0, window in the back wall y=+2.4 looking at the street), counter + oven with a seven-segment `SevenSeg` clock, fridge, table, 2 chairs, cushion, bowl/spoon/box/carton/mug, street (road, houses, car, bins, bike). `build(coll, sc)` -> props, sizes, marks, bounds. |
| `stories/gravity_max/` | gravity production (story.md, narration.txt, spec.json, words_est.json). |
| `CREATIVE_DIRECTION.md`, `stories/IDEAS.md` | permanent creative standards; ranked idea bank. |
| `stories/blizzard_max/spec.json` | the story source (beats timed to sentences + "acting" block + plow keys + env). Edit THIS, then recompile the board. |

### Director (`studio/director/`)

| file | role |
|---|---|
| `motion.py` | the Performer: action library (BODY_ACTS, leg actions in `Legs`), FACES, blending, hand springs, wrist clamp, blinks, saccades. |
| `camera.py` | shot presets: wide, full, medium, close, xclose, insert, low, high, ots, pov, track, fixed. Params: `on, az, dist, height, lens, aim_dz, look, move(push/pull/crane_up), amount, rack, rack_at, follow, handheld, shake_on`. |
| `compose.py` | spec + words.json -> board. Times like `"S3"`, `"S3+0.4"`, `"S3e"`; `--rename`. |
| `check_board.py` | story rules: roles; no static stretch; mute test; shots ≤3.0 s; an action starts in the last second. |
| `qc.py` | QC on rendered frames: dense per-scene sheets, motion/brightness graph, flags (see 2a). |
| `zerog.py` | rigid-body zero/changing gravity: gravity per region over time, float velocities/spins, impulses, attach, glide_to, drop_to (ballistic arc onto an anchor), pushers, sphere contacts, room-box walls, animated settling. |
| `est_words.py` | estimated narration timing (no voice): text -> words.json. |
| `validate.py` | per-frame numeric QC: joints, ground, continuity (snaps), framing, contacts. FAIL blocks rendering. |
| `catalogue.py` | -> `studio/catalogue.json` (46 actions, 27 faces, macros). |
| `macros.py`, `props.py`, `sound.py` | story macros (pick_up, look_around, celebrate, push, pull, trip_fall), props with physics, event SFX. |
| `animatic.py`, `storyboard.py`, `assemble.py`, `finish.py`, `model_sheets.py` | animatic video/sheet; storyboard sheet; frames -> MP4 with SFX and captions; voice mix (ducking); model sheets. |

### Set landmarks and conventions
- **Facing:** 0 = toward -Y; positive = counter-clockwise (toward the character's left, +X).
  `yaw_to(d) = atan2(d.x, -d.y)`.
- **Places:**
  - tent door ≈ (1.08, 0.70); `MARKS`: origin, tent, tent_door, road;
  - the plow sits at `PLOW_DIR * distance`.
- **Targets:** `plow`, `plow_lights`, `tent`, `prop:<id>`. Anchors: `nina.head`, `nina.chest`, `nina.torch`,
  `head_torch_mid`.
- **Cast name:** the board cast key is still `"nina"` even when the style is `max` (one rig name).

---------------------------------------------------------------------------------------------------------------
## 4. Approved, locked decisions (do not change)

- **v1 look** (tag `look-v1-approved`, `test-videos/studio_demo_v1.mp4`):
  - Blender Cycles, AgX + Punchy look, exposure 1.25, bloom;
  - soft-toy 3D characters, night blizzard palette.
- **Max** (tag `character-max-v1`): the PRIMARY character. Personality: confident, expressive, a bit sarcastic.
  Same skeleton as Nina, so the whole library fits. His identity is set in `STYLES["max"]`:
  - build: torso 1.07/1.06, shoulder +0.030, arm 1.16, leg 1.13, hand 1.17, boot 1.13;
  - face: jaw 0.8, chin 0.012, eye (0.94,0.97,0.80), heavy brows (len 1.15, thick 1.6), mouth_w 1.12, lid 5.0;
  - hair and skin: short dark hair (#2e1b10), blush 0.35.
  Outfit `max_winter`: orange jacket #f0761c, navy pants, brown boots, slate mitts, navy watch cap + neck
  gaiter, cream fur.
- **Nina:** secondary character, the v1 default (`STYLES["nina"] = {}`), identical to the approved look.
- **Wardrobe** = `OUTFITS`, kept separate from identity. Add outfits only when a story needs them, and each new
  outfit must pass `boards/max_motion_test.json`.
- **Faces (27):**
  - neutral set plus: scared, surprised, shock, relief, joy, determined, annoyed, dazed, …;
  - the 12 new ones: confused, suspicious, embarrassed, disgust, panic, exhausted, pain, sarcastic,
    concentrating, mischievous, disappointed, nervous_laugh.
  - Fear vs surprise: fear = inner brows up, stretched mouth, tiny pupils, tremble; surprise = flat high brows,
    round "o", big pupils.
  - Determined vs annoyed: determined = level low brows, open focused eyes; annoyed = steep brows, narrow eyes.
  - Faces blend over 7 frames; shock, surprise, joy and panic pop. Faces also drive the head (pitch, roll,
    yaw), with tremble, pant, micro-saccades and auto-blinks.
- **FX tuning the user asked for (done):**
  - impact snow is smaller (26 particles, size 0.007-0.032);
  - less glare: glare threshold 1.6, size 7, mix -0.72; bloom strength 0.28, size 0.5; torch `lens_glow` 14;
  - the plow is readable: a `plow_fill` area light on its body, lamp emission lowered from 60 to 28.

## 5. What has been built and improved (chronological)

1. **v1 look, approved.** The `exp/toon-hybrid` branch was rejected and archived: NEVER merge it.
2. **Director pipeline:**
   - boards, camera presets, event sound;
   - the assembler: captions in the house style (Montserrat Black, 2-4 word phrases);
   - storyboard sheet, board checker, voice finisher.
3. **Performance system:**
   - numeric validator; IK pole fix; wrist limits; slerp hand blending; hand springs and turn-speed limits;
   - contact blending in order; reachable arm targets;
   - machine-readable catalogue, enforced by the checker and renderer.
4. **The 5-s flashlight demo** (`boards/flashlight_v2.json`), delivered:
   `test-videos/studio_flashlight_v2.mp4` + animatic + storyboard.
5. **Library expansion:**
   - props: grab, drop, throw, push, with physics and a thud;
   - moves: stumble, fall_forward, kneel, catch_fall, fists_up, clutch, cower, scratch_head, jolt;
   - relative looks; macros. Reel: `boards/library_reel_1.json`.
6. **Max designed** (comparison, turnaround, expressions, motion test), all delivered and approved by the user.
   Files: `test-videos/studio_max_*`.
7. **This phase (commit 95ee787):**
   - Max lock; wardrobe split; 12 faces; clearer fear/surprise and determined/annoyed; head-coordinated faces;
   - `compose.py`; the env timeline; the FX reductions;
   - multi-step turns: turns over 75° become several re-planting steps, so there is no pivot and no backwards
     knee;
   - hand channels fade out longer than the body (`BLEND_OUT`: brace 16, wave 14, hold_up 12, default 10);
     faded actions still count while their hand weight is above 0;
   - wrist clamp: direction hysteresis plus a 14°/frame correction limit; the clamped hand orientation feeds back
     into the spring state;
   - `STUDIO_DEBUG_HAND="L:70-85"` env var prints the final hand targets per frame (debug only);
   - hug blend-in 11 frames;
   - the blizzard_max board went from 304 FAIL to 0.

## 6. Mistakes made before: approaches to AVOID

**QC round on the real preview v1 frames (2026-12-03).** Each item: what was found, then the permanent fix.
- **Camera inside the buried tent** (f577-626, f820-865): Max was hidden.
  -> Line-of-sight validator, described below. Fix such shots by mirroring `az`.
- **Torch-click white-out** (f139-149): the aim sweep pointed the lit beam into the lens through the fog.
  -> Validator: FAIL if the beam is within 22° of the lens, WARN within 38°. Fixed by sweeping away from the
  camera (`phi -22`).
- **Face lost in the scanning close-up** (scene 2): an 18° camera azimuth plus a 60° head scan showed only the
  side of the head.
  -> Scanning or looking-around shots go front-on (`az 0`) and a little wider (`dist 1.4`).
- **Frozen 2.2-s hold** (scene 7, mitt in front of the face): handheld shake and snow fooled the image-motion
  check.
  -> Validator "frozen": FAIL if no tracked joint moves 3 cm in 1.5 s. Fixed by acting the beat out: brace,
  wave, panicked looks left and right.
- **The rescue was never visible:**
  - In scene 12 the lights were out of frame.
  - Scene 13 was 100% white (headlights straight into an over-the-shoulder camera, plus fog x1.5).
  -> The fog thins to 0.55 as the plow arrives (story: the storm breaks). The plow stops at 6.5 m, not 10.
  The reveal is a 3/4 over-the-shoulder shot (`az 140`). Board `"headlight": 0.45`. In scene 12 the camera is
  behind him (`az 160`), so the lights swell beyond him.
  -> `qc.py` WASHED flag catches white-outs automatically.
- **Tent peak and guy ropes poked out of the "buried" drift** (scenes 8-14): they read as a floating flag, and a
  rope passed through Max's legs.
  -> `bury_tent` takes an optional size `[sx, sy, sz]` (blizzard_max uses `[1, 1.2, 1.25]`). Ropes and stakes
  hide once the drift is 70% grown.
- **Back of the head in the honk shot** (scene 16): the suspicion and the plow were both unreadable.
  -> Over his shoulder onto the (now visible) plow; his face carries the next close-up.
- **Washed-out face and hat in the final close-up** (scene 17): plow headlights from behind the camera.
  -> `headlight 0.45`; check again in preview v4. The point gesture was out of frame and too late.
  -> It now comes earlier with a wider close-up, followed by a mischievous grin and a head scratch.
- **Pipeline failures:**
  - Low-res frames were 367 px wide (odd), so the assembler crashed. -> It now scales to even sizes.
  - Render jobs reported success even when Blender crashed (`| tail` hid the exit code). -> `pipefail` in
    `studio.yml`.
  - The line-of-sight code crashed in render mode on zero-scale helpers. -> Those objects are skipped.
  - Inserting keyframes while iterating `C_SET.all_objects` segfaulted Blender. -> Iterate over a list copy.
- **Not fixed, watch in v4:**
  - Scene 1 holds the brace pose for about 1 s (1.3-2.4 s).
  - Scene 5's drift growth is hard to read from the high camera.
  - Scene 14's dawn is very foggy and pale.

- **Hand and arm snaps:**
  - Don't drop an action from blending as soon as its *body* weight hits 0: the hands are still fading and
    would snap.
  - Don't let the wrist clamp pick its correction direction fresh each frame: it flipped 150°.
  - Don't apply a big clamp correction in one frame.
- **Turns:** don't do a big turn (around 180°) in one or two walk steps. That bends the knee backwards and snaps
  the foot. Split it into steps of ≤75°.
- **Reach:** don't place a hand target out of reach, e.g. the plant point. The validator reports "misses its
  target by N cm". Move the target or the character, or add lean.
- **Camera inside the set:** the first low-res preview (run 47157841518) put the camera inside the buried
  tent drift in two shots (f577-626 and f820-865), hiding Max completely. The projected-framing check could not
  see that. `render_board.py` now ray-tests camera -> head/chest (torch for insert/pov) against the set meshes,
  with animated drift/plow, and checks the camera stays above the snow. Fix such shots by mirroring `az` away
  from the tent.
- **Odd-sized preview frames:** `--res 0.34` gives 367 px wide frames. The assembler now rounds to even
  dimensions (libx264 needs it). That is why the assembly of run 47157841518 failed.
- **OTS shots:** an over-the-shoulder camera aimed at a distant object puts the head off frame or shows only the
  back of the head. Use a low shot from behind with a `rack` to the object, or pick an `az` that sees the face.
  The insert/pov shot types are exempt from the head check, but their key object must stay in frame.
- **Turnaround:** don't move the camera behind the backdrop. Rotate the character instead (`base_pose(yaw)`).
- **Rise from sitting:** don't lift the hips before the feet pull in, or the knees jam. The feet and hip phases
  overlap.
- **Max's face:** don't let the square jaw bury the mouth and nose. They are projected through `_square_jaw`
  and pushed out ×1.014.
- **Process mistakes:**
  - Don't render (even a preview) before 0 FAIL and a look at the animatic.
  - Don't change engine defaults (Nina v1 must stay identical).
  - Don't build standalone tech demos: every piece of work now serves a publishable story.
  - Don't use the old Nina voice take for a Max final.
  - Don't spend money (assets, subscriptions, compute, ElevenLabs credits) without asking.

**Blizzard v6 preview QC (run 47238159268, 2026-12-04): the animatic said 0 FAIL, the pixels said otherwise.**
- POV black (f323-358): the camera sat 0.14 m in front of the head centre, inside Max's big head. Fix: shot param
  `ahead` (0.42 for Max).
- Plow reveal washed out (f631-655): camera on the headlight axis in thick fog. Fix: camera 6 m off-axis,
  `env.headlights` dip and a fog dip for the shot.
- The three flashes were invisible: the high camera looked over Max's back at a torch hidden behind his body, and
  the flash glow was weak. The validator's line of sight only tests set objects, not the character. Fix: side-on
  camera with `subject: nina.torch`, `planted.flash_glow` 60.
- No sunrise: keyframes on colour-ramp elements never reached the render, so the sky stayed black and the rising
  sun disc looked like a lamp beside his hand. Fix: dawn ramp + keyed Mix node (verified in Blender).
- Driver unreadable: the cab was a solid box; only her leaning head showed, behind Max's cap. Fix: opt-in hollow
  cab (`plow_open_cab`), glass is not an occluder, the shot validates `subject: driver`.
- Ending pastel/washed: strong dawn sun through haze. Fix: `sun_energy` 1.5, end fog 0.12, exposure -0.7.
- Re-rendering changed shots was not possible with resume (it only filled missing frames): `resume_run=ID@FRAMES`.
- **v7 preview (run 47245807556): automatic QC 0 FAIL, but the flashes and the panic close-up were still hidden.**
  Cause: the validator built the drift's per-frame transform from `bury_tent` with 2 values; the 3rd (size) made it
  raise, so the drift was silently never an occluder. With it fixed: the dig spot, the planted torch and the POV
  hands were all INSIDE the drift. v8: drift depth 0.8 (still covers the tent), POV `ahead` 0.36, close az 70, plus a
  new check that fails a non-Max subject hidden by Max's own body. Proven by re-running the old v7 cameras: 157
  FAIL frames, all matching what the render shows. v8 preview = run 47253981883 (re-renders 240-1039).
- **v8 preview (run 47253981883):** drift fix worked (flashes and panic close-up now read), but `dawn_glow` (emissive
  fog) turned the whole ending white: removed. The "POV" looked down at his own chest: Max's arms are shorter than
  his head is deep, so a camera in front of his face is level with his mittens. **A true POV of his hands is
  impossible with this rig**; the beat is now a side close at hand height (az -63). v9 = run 47261711097.
- **CI hang (gravity run 47241141100):** one runner sat 2.5 h in `apt-get update` before rendering anything. The
  Blender setup now time-limits and retries apt, and the setup step is capped at 40 min; the refill stage re-renders
  a lost part's frames.
- **Rule:** a validator check is only trusted after it FAILs a case known to be broken. Test new checks on a bad
  board first.
- **Rule:** shots whose subject is not Max must set `subject`; after a preview, read the full-size frames of every
  story-critical moment, not only the sheets.

**Gravity v1 preview QC (run 47241141100): failed; v2 = run 47265602327.**
- The twist was invisible: the real-size bowl (17 cm) landed 0.13 m above the head bone, i.e. INSIDE Max's 0.5 m
  head; only its rim showed, as white bars across his eyes. Fix: bowl 1.8x (`BS` in kitchen.py), drop offset 0.30
  (rim on the cap), the drop shot validates `subject: zg:bowl` so the bowl on the ceiling is in frame.
- Flying props hid Max (cereal box over his face in the superhero pose, the table in the ceiling shot): zero-g
  props were excluded from line of sight. Now big props are occluders, posed per frame from the sim (`ZG_OB`).
- The ceiling POV was black (camera inside his head): new FAIL "camera inside Max's head" for every shot type.
- Clock inserts cut digits off (lens too long); the street shot showed only the neighbour (bins/bike beside the
  camera; drag had stopped everything by S5): camera across the road, scripted `glide_to` rise during the shot.
- Open (check in v2): ceiling shots wash out a little (bright ceiling); the spoon-slip shot is partly behind the
  table edge.
- **Rule:** after a twist/punchline, check the punchline object's size against Max's head and hands (chibi scale).
- **v2 preview (run 47265602327):** street, clocks and occlusions fixed; but the white bowl vanished on the white
  ceiling and read as a bobble on his cap, the kitchen washed out, the twist camera sat behind the fallen table,
  the bigger bowl floated through the scene-3 close, and FACES "unimpressed" (lidU 8) rendered as two white
  slits (pupils hidden). v3 (run 47271620444): red-orange bowl, exposure -0.4, cameras moved, lidU -10.
- **Rule:** the punchline object must contrast with what is behind it (colour check against walls/ceiling/hat).
- **Gravity v3 first launch (run 47271620444) crashed on every part:** `env` on the kitchen board entered the blizzard
  sky block (`wn["fog"]`). Render-mode-only code is never exercised by the local animatic: any new board key that
  render mode reads must be guarded per set. Relaunched as run 47279857750.
- **Blizzard v10 (run 47272244840):** sunrise glow 0.8 too pink; the frontal last shot sat INSIDE the plow next to a
  wheel (dark blobs). Validator: driver head/arm block = FAIL, camera inside the open cab = FAIL (a generic
  "inside a bounding box" test was tried and dropped: false alarms on the dome-shaped drift/tent). v11: Max turns
  away from the plow to give the camera his look; glow 0.35 (run 47276125242).
- **Blizzard v11-v13 QC (2026-12-04):** v11 sunrise and new ending clean. Torch-planting insert: v11 showed his hat,
  v12 (aimed at the torch) was all cheek - the torch sits 0.18 m under his chin, so any tight insert is mostly face.
  v13 frames face + mittens + torch side-on from 1.4 m: readable. All 23 scene sheets read; muted test: hook, tent
  collapse, whiteout panic, torch signal, plow reveal, sunrise and the "directions" twist all read without sound.
  **CLEAN -> sent to Telegram for approval** (run 47287605178).
- **Gravity v3 QC (run 47279857750):** final close head swing + smeared face (stale floor look), lampshade over his
  head in the superhero shot, flailing arm blob in the look-down. Fixed in v4 (run 47286899197).

**Gravity production lessons (2026-12-04).** Each item: the trap, then the rule.
- A new leg act named `drop` collided with the existing body act `drop` (let go of a prop): the Performer called
  the wrong function, and the catalogue entry silently overwrote the old one. **Check `BODY_ACTS`, `LEG_ACTS` and
  `catalogue.py` for a name before adding an action.**
- Arm targets in body acts are rest-pose points relative to the spine. Max's shoulders rest at z 1.13 and the
  arm reaches about 0.47 m; targets written for shoulders at ~1.38 overreached (hands missed by 7-10 cm).
- `look` assumes an upright body: on a face-down floating Max, "look at the floor" bent the neck 130-170°. Don't
  use look acts while pitched past ~60°; the head already faces where the body points.
- Camera `height` is above the floor, not relative to the subject: shots of Max at the ceiling need explicit
  heights, and `dist`/`az` must keep the camera inside the room (the validator's line-of-sight check catches
  walls).
- A hand pose that starts with a very different orientation from the previous act flips the hand in one frame:
  blend the orientation in with the act's own ramp (see `act_brush_shoulder`).
- Zero-g: spin never decayed, so after 30 s a car had turned 53°, landed on a corner and snapped upright in 3
  frames. Spin now has air drag, and settling is an animated tip-over that keeps the body on the floor.
- Crash events must be handled by `sound.py` directly: CI builds the sound from the animatic pass's events, so
  converting events only in render mode leaves the film silent.
- A blizzard default leaked indoors: `sound.py` plays the wind bed unless the board sets `"storm": 0`.

**QC record: gravity v5 preview (run 47298414276, 2026-12-04).** Low-res preview timed to the real locked-narrator
take (paced with `pace_voice.py`, mixed `finish.py --voice-at 0.35`). The QC report shows 6 PASS, 16 WARN, 0 FAIL, all 1316 frames present.
I read all 22 scene sheets. The muted test passes: every sentence has its visible event (clock flick, spoon floats, kitchen floats,
superhero pose, swim, kick into the ceiling, street floats, clock 08:14:04/05, everything drops, cushion landing,
bowl on his head). The flags are harmless: POP@118 is the spoon leaving frame, POP@1231 is the cut-in motion blur, and
the STATIC flags at 574 and 859 are slow drifts with the subject moving. Minor issue: in scene 13 (f745-779) the brim of his cap
fills the left third of the frame for about 1 s. It is readable, and it is fixable in the final render if the user asks.
Clean: sent to Telegram for approval.

**QC record: gravity reference demo (run 47334120199, frames 1-460 = 0-15.3 s, 2026-12-04).** Brian take
(reference-style script, tightened with tighten_voice.py --max 0.16), pop captions, music.py bed, finish.py --music.
Scene sheets 1-7 read: 0 FAIL in the demo window (whole-board FAILs are all in scenes 11-21, after 17 s; they need
the full re-time). WARNs: arm snaps of 23-24 degrees f3-5/f188, chest partly hidden by the table. Seen in the
pixels: the rising bowl covers Max's face from about 1.0-1.8 s; the jogger in the exterior is small at phone size
(the "refused to stop jogging" gag reads weakly). Muted test: the captions carry the story; each shot shows a new
object or event. Measured (analyse.py, same 15 s of v5): wpm 118 -> 173, loudness range 6.2 -> 1.2 LU, narration
gaps 4 -> 2, **on-screen motion 5.1 -> 5.2 (target >= 7, reference 10.2): missed**, because the demo reuses the
same animation. Next: more simultaneous motion per shot. Second-half word timings of this take are misaligned
by v3 (bunched words after audio tags): re-align before the full re-time.

**Animation-density round (gravity v3, 2026-12-04): new reusable systems.**
- Kitchen: 12 more plates (18 in all, every cupboard section), drawers kd0/kd1 with cutlery bodies (fork0, knife0,
  spatula0, ladle0). Board `"slides": {obj: [[t, metres]]}` slides drawers out (+ "drawer" sound).
- zerog `glide_to` `"ease": linear|in|out|inout`: linear keeps speed through waypoints (a thrown pan never hovers).
- Extras: `"legs": {"rate", "amp", "lift"}` (running in mid-air) + act `pump` (running arms). Cameras can follow any
  floating body with `"look": "zg:<id>"` (medium tracking pan on a background gag).
- Act `snatch`: body-relative grabbing at floating things. World-space `reach` targets FAIL while Max flies
  (his body moves faster than the IK can track a fixed point); use body-relative acts in flight.
- Sounds: "clang" (pan on cupboard), "drawer".
- Lessons: a floating body near a fixed camera fills the frame (the cushion): give every body a drift direction
  away from camera lines. Mid-sentence v3 audio tags bunch the word timings: put tags only at sentence starts.
  Fixed cameras within 3 m count as the same composition: plan camera positions across the room.

**Gravity rework lessons (2026-12-04).**
- Hiding an empty does not hide its children: `hide_render` must be keyed on every child mesh (floor crack).
- A body that arrives by `drop_to` lands with a `land_on` event, not `crash`: anything keyed off the landing
  (crack, boom, camera shake) must listen for both.
- A startle `jolt` throws the head back about 30 cm: never place a hard object right behind him at that moment. Use
  `cower` (flinch forward).
- Floating set dressing drifts into later shots: give every body a drift direction away from the planned cameras
  and re-run the validator after any float change.
- Cornflakes at real size (1 cm) are invisible at phone resolution: `flake_scale` 2.2, `flakes_v` 1.8.

**Tiny_max lessons (2026-12-04).**
- A cast starting on a raised surface (45 m table) had its root at z 0: the first rise lerped the root from the floor
  and the knees flipped 120° for 11 frames. `Legs` now starts the root on the ground under the start point when
  that ground is above 1 m (low starts unchanged).
- A character thrown by a mover must never pass through it: give the float path a key just ahead of the bumper
  and one over the front edge before the apex (the validator catches it as "hidden behind vac_body").

## 7. User preferences and requirements (all binding)

- **Money:** don't spend money or buy anything without approval. Ask before new voice takes (credits).
- **Voice files:** never commit them (`*.mp3`, `*.wav`, `words.json`). Generate them in GitHub Actions from
  secrets.
- **Secrets:** never print `keys.env` or any secret. Never expose Telegram or other credentials in logs or
  source control.
- **Telegram:** every message starts "🧭 NEVER SOLVED".
- **Thumbnails:** every video needs a bold-text, bright cover that reads on a phone, with the main characters
  visible.
- **Chromebook:** no full renders on it.
- **Workflow:** storyboard -> low-res preview -> user approval -> full render. Previews are fast, but the final
  quality never drops.
- **Character lock:** don't redesign Max, Nina, the materials or the art style. No cosmetic passes unless
  something is unreadable on a phone.
- **Animation:** physical acting, anticipation -> action -> reaction, weight transfer, follow-through, accurate
  object contact. Smooth face transitions, natural blinks, eye tracking with the head.
- **Story:** every sentence shown visually (mute test), a hook in the first second, something new every ~2 s,
  escalation, a surprise, a payoff. The camera is chosen by purpose; never the same composition twice in a row.
- **Reusability:** stories are data (spec/board), never one-off code. A missing movement goes into the library,
  gets validated and is catalogued.
- **Output:** final videos are 1080x1920, 30 fps, with narration, synced SFX and dynamic captions.
- **Assets:** preserve all reusable assets. Don't delete boards, stories or test videos.
