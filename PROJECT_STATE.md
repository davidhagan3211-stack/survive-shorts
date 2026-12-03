# PROJECT_STATE: where the studio work stands (last updated 2026-12-03)

Read this together with `CLAUDE.md`, which holds the permanent rules. This file records **state**: what exists,
what was decided, what was tried and failed, and what comes next. A fresh session should continue from
"NEXT STEPS" and **not** rebuild, redesign or re-tune anything listed here as done or approved.

---------------------------------------------------------------------------------------------------------------
## 1. Where we are right now

- **Current job:** the 33-s blizzard story starring **Max** (`studio/stories/blizzard_max/spec.json` ->
  `studio/boards/blizzard_max.json`, 32.82 s, 985 frames, 17 beats, 12 narration sentences).
- **Status:**
  - The board passes `check_board.py` and the validator with **0 FAIL**.
  - The validator now also checks line of sight, the flashlight beam pointing into the lens, and frozen poses.
- **Low-res cloud preview v4:** GitHub Actions run **47182820397**:
  - `studio.yml`, frames 1-985, 20 parts, `--res 0.34 --samples 10 --fast`.
  - Earlier runs, which you can ignore:
    - v1 = 47157841518: real frames, reviewed;
    - v2 = 47170588730: crashed;
    - v3 = 47178973467 and patch run 47180515080: cancelled.
  - When it finishes, download the artifact `studio-result`. If the assemble job fails, download `frames-*` and
    run `studio/director/assemble.py` locally (about 10 min).
  - If some parts failed, rerun with `-f recover=47182820397`.
  - **Then run the full QC review in section 2a before sending anything.**
- **Narration:** the timing currently comes from the OLD take `free/stories/a_blizzard_with/` (vo.mp3 +
  words.json, 31.24 s, 12 sentences).
  - Those files are git-ignored and exist **only on this Chromebook**.
  - That take says "Nina / she / her", so the captions are renamed at compile time with
    `--rename "Nina=Max,Her=His,She=He,her=his"`. The audio itself still says Nina, so it is NOT usable for
    the final video.

## 2. NEXT STEPS (in order)

1. When run 47182820397 completes, do the QC review (2a). Fix anything it finds, re-render the affected frames
   (`-f frames=a-b` + splice locally), and repeat until it is clean. Then copy into `test-videos/` (git-ignored):
   `studio_blizzard_max_preview.mp4`, `_storyboard.png`, `_animatic.mp4`.
2. Send them to Telegram:
   - every message starts with "🧭 NEVER SOLVED";
   - the credentials come from keys.env without printing them, the same way as the earlier deliveries.
   Ask the user two things:
   - (a) approve the storyboard and preview;
   - (b) approve generating a **new Max voice take** with ElevenLabs in GitHub Actions. It uses ElevenLabs
     credits, so ask before doing it. The script is the same 12 sentences with Nina->Max and she->he.
3. **Wait for approval.** Do not start the full render or the voice before then.
4. After approval:
   - generate the voice in Actions from secrets (never commit the mp3 or words.json);
   - recompile: `python3 studio/director/compose.py studio/stories/blizzard_max/spec.json <new words.json> studio/boards/blizzard_max.json`
     with no `--rename`. `sentences_check` guards the sentence count;
   - run `check_board.py` and `preview.sh` again (must still be 0 FAIL);
   - full render: `gh workflow run studio.yml -f script=studio/render_board.py -f frames="1-985" -f parts=20 -f args="--board studio/boards/blizzard_max.json"`.
     That is 1080x1920 and 30 fps by default (`--res 1`, `--samples 40`). The runner job limit is 350 min, so
     if parts time out, recover with `-f recover=<run id>`;
   - mix: `python3 studio/director/finish.py video.mp4 vo.mp3 final.mp4`;
   - make the cover per the thumbnail rule (bold text, bright, phone-readable, Max visible);
   - deliver on Telegram.
5. Later, as the user ordered: a **completely different story** (different set, different actions) to prove the
   engine is reusable. Build the set, props and outfits only for what that story needs.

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
| `stories/blizzard_max/spec.json` | the story source (beats timed to sentences + "acting" block + plow keys + env). Edit THIS, then recompile the board. |

### Director (`studio/director/`)

| file | role |
|---|---|
| `motion.py` | the Performer: action library (BODY_ACTS, leg actions in `Legs`), FACES, blending, hand springs, wrist clamp, blinks, saccades. |
| `camera.py` | shot presets: wide, full, medium, close, xclose, insert, low, high, ots, pov, track, fixed. Params: `on, az, dist, height, lens, aim_dz, look, move(push/pull/crane_up), amount, rack, rack_at, follow, handheld, shake_on`. |
| `compose.py` | spec + words.json -> board. Times like `"S3"`, `"S3+0.4"`, `"S3e"`; `--rename`. |
| `check_board.py` | story rules: roles; no static stretch; mute test; shots ≤3.0 s; an action starts in the last second. |
| `qc.py` | QC on rendered frames: dense per-scene sheets, motion/brightness graph, flags (see 2a). |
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
