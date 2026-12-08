# survive-shorts: the "Never Solved" bot

"Would you survive ...?" 30-second stickman Shorts, drawn by a free Python engine and posted **public** to the user's
**Never Solved** YouTube channel twice a day. Sister project of `~/town-shorts` (And Then What, Roblox stories).

| what | value |
|---|---|
| this computer | Chromebook, 2.7 GB RAM: never render full videos here (single frames / sheets are fine). |
| repo | **davidhagan3211-stack/survive-shorts** (public). `gh` is at `~/.local/bin/gh`. Local Python with Pillow: `~/town-shorts/.venv/bin/python`. |
| engine | `free/engine/` (core, rig, props, biomes, fx, director) + `free/render.py`. Stories: `free/stories/<name>/plan.json` (format: `free/PLAN_GUIDE.md`; example: `volcano_dave`). Checker: `free/check.py`. |
| voice | `free/voice.py`: ElevenLabs **eleven_v3** with audio tags, voice ID in the `ELEVENLABS_VOICE_ID` secret (8GmsjNWRZ3Rk8VmRpvBZ, the user's pick 2026-12-01), stability 0.5. Made **in GitHub Actions only**; voice files are **never committed** (`*.mp3`, `words.json` are git-ignored). |
| bot | `.github/workflows/daily-survive.yml`: 09:00 + 16:00 UK, **only if the repo variable `SCHEDULE_ON` is `true`**. pick (`bot/pick.py`, 5 ideas on Telegram, 60 min, no reply = top score) -> make (Claude Code follows `bot/write_prompt.md`: plan, voice, check, beat sheet; then render ~2 min on one runner, cover.jpg = frame 0) -> publish (`bot/publish.py`: YouTube public on Never Solved + cover as the custom thumbnail, `used_ideas.txt`, Telegram link). |
| Telegram | its **own** bot (not @Roblox3211bot: Telegram allows one listener per bot and both bots wait for replies at 16:00). Every message starts "🧭 NEVER SOLVED"; the Roblox bot's start "🎬 AND THEN WHAT". |
| YouTube | its **own** login (`bot/youtube_auth.py` -> keys.env + `YT_*` secrets), channel **Never Solved** `UCHFDT1uFqnRunOdmbb1Mm6Q`; publish.py refuses any other channel. Never copy town-shorts' YT token here. |
| ideas | never repeat: `used_ideas.txt` (scenario, hero, trick, punchline) + `bot/seeds/`. |
| test | `gh workflow run daily-survive.yml -f upload=false [-f idea="Would you survive ..."]`; engine only: `free-test.yml`. |
| secrets | keys.env (git-ignored, never print) -> repo secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, CLAUDE_CODE_OAUTH_TOKEN, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. |

Format (the user's, from Mark Ai Guy's stickman Shorts): 30 s, the hero named in line 1, short past-tense sentences,
time jumps, a clever trick, a punchline ending. Frame 0 = the thumbnail: huge "WOULD YOU SURVIVE ...?" text, the hero
big, bright colours. Ropes go to the belt or a hand, never near the head.

House rules (the user's, 2026-12-02, from `sandstorm_brief.txt`; in PLAN_GUIDE.md "Story rules", enforced by
check.py, taught in bot/write_prompt.md): mute test, every event matters, constant movement, varied shots, one key
object central to the plot, weather matches the story (storm = dark stormy sky, never sunny), all signs/text fully
in frame, time badges count one clear direction. Reference plan: `free/stories/sandstorm_omar` ("long", 45-60 s).
Engine changes: never change a plan's meaning silently; old published stories (sandstorm_string, ice_floe_phone)
don't pass the new rules and don't need to.

**Channel 2** (separate channel, `channel2/`): permanent production rules in `channel2/CREATIVE_GUIDE.md` section 0 (narrated what-if stories, the cut-out hero, narrator voice mUfWEBhcigm8YlCDbmGP "Joey" (user pick 2026-12-07, replaces Brian and Alex) at 0.90x / 135-150 wpm, visuals timed to the voice, selective sound, no footsteps, and on every video the like + subscribe overlay `channel2/overlay/subscribe.py` at ~1 s, never a spoken CTA). Baseline = plane_window v2 (user score ~7/10); improve incrementally per `channel2/BASELINE.md`.

**Telegram content studio** (user, 2026-12-07): `channel2/studio/` (README there). The listener runs in
`c2-studio-bot.yml` (self-chaining, state on the `studio-state` branch), production in `c2-studio-produce.yml`, and
YouTube in `c2-studio-publish.yml`. Channel 2's YouTube channel is **Minute Mayhem** (user, 2026-12-07): its own
login, connected **from the iPhone only** (user, 2026-12-07): Telegram 📱 Connect YouTube -> Google in Safari ->
GitHub Pages callback `docs/oauth/` -> encrypted hand-over via ntfy.sh -> `webauth.py` (Web client secrets
`C2_YT_WEB_CLIENT_ID/_SECRET` in the Never Solved Google project; refresh token sealed in the studio state; codes and
tokens never in Telegram). Guide: `channel2/studio/YOUTUBE_SETUP.md`. The
channel id is confirmed by the user in Telegram and stored in the studio state; Never Solved is refused.
**Fully automatic, two videos a day (user, 2026-12-07, later; replaces the reply-to-post flow):** ideas at 09:00 and 14:00 UK (1-5 / new / skip / own idea; no reply in 60 min = top-rated idea), research + script + production with no approvals inside the monthly caps (10,000 ElevenLabs credits, $0; the real ElevenLabs balance is checked by `credits.py` before the paid take; too few = the slot is skipped and the user told; the bot never raises a cap), then the quality gate `gate.py` (technical checks + an independent Claude fact/creative review, score >= 75), then a PUBLIC upload at 12:00 / 19:00 (late = when ready) and the video + link in Telegram. Gate fail = one picture-only correction, then it waits for the user (post / schedule / redo / reject / changes). Never mock videos or test cards. The creative steps use the user's Claude subscription (`CLAUDE_CODE_OAUTH_TOKEN`, shared 5-hour/weekly limits with their own sessions; no paid API): a usage limit pauses the production and it resumes from the stopped run's checkpoints after the reset (`claude_run.py`, `ClaudeLimit`, listener watchdog). Commands: /status /pause /resume /analytics /costs /settings. Production method unchanged. Test mode is OFF (real productions). Plane v2 + cruise = the approved baseline; the user publishes the cruise video personally (never re-upload it). Tests: `python3 channel2/studio/test_bot.py`.

## Studio (3D) engine: the approved look is LOCKED (user decision, 2026-12-03)

`studio/` = Blender 4.5 + Cycles, rendered on GitHub Actions (`.github/workflows/studio.yml`, up to 20 runners;
this Chromebook only builds scenes, never renders). **Current state, next steps, file map, past mistakes:
`PROJECT_STATE.md` (read it first; update it when the state changes).** The user approved the **v1 visual style** (git tag
`look-v1-approved`, render `test-videos/studio_demo_v1.mp4`): Nina's rig and design (`studio/sk/nina.py`), her
materials and colours, the blizzard set (`studio/sk/world.py`), lighting, AgX Punchy grade, bloom.

- **MAX IS LOCKED (user, 2026-12-03): the primary recurring character.** Identity = `STYLES["max"]` in
  `sk/nina.py` (git tag `character-max-v1`): face structure, eyes, brows, hair, body proportions, skin, personality
  (confident, expressive, a little sarcastic), animation style. Never redesign or "improve" these values. Nina =
  secondary character, also locked (`look-v1-approved`).
  - Wardrobe: outfits live in `OUTFITS` (sk/nina.py), separate from identity; board cast `"outfit": "<name>"`.
    Only add an outfit when a story needs it; every outfit must pass the motion test board
    (`boards/max_motion_test.json`) with no clipping. Current: `max_winter` (default), `max_home` (hoodie, bare
    hands, watch cap kept indoors because the hair under it was never designed; gravity story).
  - Facial acting: presets in `director/motion.py` FACES (27, incl. confused, suspicious, embarrassed, disgust,
    panic, exhausted, pain, sarcastic, concentrating, mischievous, disappointed, nervous_laugh). Faces blend
    (7 frames default, pops for shock/surprise/joy/panic), drive the head (tilt/duck/pull back), tremble when
    afraid, with micro-saccades + automatic blinks. Fear = inner brows up, stretched mouth, tiny pupils, trembling;
    surprise = flat high brows, round "o", big pupils. Determined = level low brows, open focused eyes; annoyed =
    steep brows, narrow eyes.
- **Production (user, 2026-12-03): make publishable videos, not tech demos.** Per story: write
  `studio/stories/<name>/spec.json` (beats timed to narration sentences, "S3+0.4"; plus an "acting" block: what
  he wants, the problem, physical response, what changes, emotional arc, the surprise, the ending), compile with
  `director/compose.py spec words.json boards/<name>.json`, `check_board.py`, `preview.sh` (0 FAIL + look at the
  animatic), then a **low-res cloud preview** (`--res 0.34 --samples 10 --fast`) for the user's approval, then
  the full render (1080x1920, 30 fps). Environment changes via board `"env"` (fog, dawn, bury_tent). No purchases
  without approval.
- **Character styles** (`STYLES` in `sk/nina.py`, board `"cast": {"nina": {"style": "max"}}`): every character
  shares the one v1 rig/skeleton, so all library motions fit; a style changes only volumes, face shapes, hair,
  hat, clothes and colours. `nina` = approved v1 (default, unchanged), `max` = male version (user request
  2026-12-03). Model sheets: `studio/turnaround.py` + `director/model_sheets.py`.
- **Do not redesign** characters, materials, the general art style or the engine. No cosmetic passes unless a
  thing is unreadable on a phone. The experimental `exp/toon-hybrid` branch is archived: never merge it.
- New characters, props and sets must match v1 (same material recipes in `sk/util.py`, same palette rules).
- Engine files (`sk/nina.py`, `sk/world.py`, `sk/util.py`, `sk/pose.py`) change only by **additions** (new
  parameters with defaults that keep v1 identical). `studio/demo.py` stays as the v1 reference.
- **All effort goes into animation, storytelling, cinematography, pacing and retention.** The rules:
  1. Characters act physically: they touch, carry, drop, plant, hit, fall on, push off things. No static
     standing while something is described, no aimless idle loops, no repeated pose, no broken limb angles.
  2. Every narration sentence has a visible action that tells it; the video works with the sound off.
     Cause -> effect -> reaction; discoveries, suspense, comic timing.
  3. Every cut or camera move reveals new information or punches an action (wide, close, insert, OTS, POV,
     tracking, low hero, reveal, rack focus). Never the same composition twice in a row.
  4. Retention: an action in the first second, something new at least every ~2 s, escalation, a surprise,
     expressive reactions, a satisfying payoff.
- Production goes through the **director** (`studio/director/`, guide: `studio/BOARD_GUIDE.md`): idea/script ->
  storyboard `studio/boards/<name>.json` -> `check_board.py` -> cloud render -> captions + sound -> 1080x1920 MP4,
  30 fps. New stories are new boards, never new engine code; a missing action/prop/set is added to the library.
- **Character performance standards (user, 2026-12-03, permanent):**
  1. Every movement comes from the reusable library (`studio/director/motion.py`), listed with parameters, acting
     stages and validation status in the catalogue (`studio/director/catalogue.py` -> `studio/catalogue.json`).
     Stories sequence and tune library movements; they never contain one-off animation code. A missing movement is
     added to the library, validated, then marked `validated` in the catalogue.
  2. Every important action has **anticipation -> action -> reaction** (e.g. a fall: loses balance, tries to recover,
     falls, contact, reacts to the impact). No skipped in-between movement.
  3. Transitions blend (positions linear, hand orientation by slerp with continuity), with anticipation,
     follow-through (hand springs), weight transfer, planted feet, wrist/knee limits and turn-speed limits.
  4. Hands, feet and eyes hit their targets; contacts are frame exact; objects react (props, snow, light, sound).
  5. Each story event is a coordinated performance: body + face + eyes + object + camera + sound on the same frame.
  6. **Validate before any expensive render:** `./studio/preview.sh <board> <dir>` = animatic + numerical
     validator (`director/validate.py`: joints, ground contact, foot sliding, balance, contacts, pose pops,
     framing). Must show **0 FAIL**; every WARN is looked at in the animatic. Numbers complement eyes, never replace
     them. Then low-res stills, then the full render. Deliver the animatic with every render.
  7. Grow the library incrementally, story by story: implement what the current story needs first.
  8. **QC of rendered previews (user, 2026-12-03): never one frame per scene.** Run `director/qc.py` on the
     frames, read EVERY scene sheet (a frame every 5) + watch the assembled video. Check body mechanics, camera
     clipping/angles/transitions, floating objects and collisions, Max's appearance, lighting consistency, mute
     storytelling, static or repeated poses, the first 3 s, and that every scene earns its place. Record findings
     and permanent fixes in `PROJECT_STATE.md` section 6. Only a clean preview is sent to the user.
- **Scalable production standards (user, 2026-12-03, permanent; work starts after the 5-s demo is approved):**
  1. Story direction: every story gets the beats that suit it (hook, motivation, conflict, escalation, physical
     action, surprise, reactions, suspense, comedy where it fits, payoff). No single fixed formula: pacing and
     structure follow the story.
  2. Movements: a story is never limited to the current library. For each needed movement, first try a
     combination of existing ones (macro); only if that cannot read correctly, build a new movement. Every
     successful new movement/macro is validated and saved to the library + catalogue: each production must
     leave the studio more capable.
  3. Multiple characters (appearance, clothing, proportions as parameters of the v1 rig and materials):
     interactions, conversations, eye contact, passing objects, group reactions, background characters,
     chasing/following, coordinated actions. Keep the approved look.
  4. Environments and props are built **only when an actual story needs them**, in the v1 style, saved to
     reusable libraries; every prop supports its physical interactions and is listed in a prop catalogue.
  5. Every shot adds information; no character stands still under narration; readable with the sound off;
     clarity beats fast cutting.
  6. Camera chosen by narrative purpose (close = emotion, wide = scale, track = movement, low = danger, reveal =
     discovery). Key characters/objects must stay visible for **every frame** of a shot (validated per frame).
  7. Previews must be fast (low-res/low-sample/Eevee/incremental/cached frames), but the approved final
     quality never drops. Failed or partial renders resume without restarting the whole production.
  8. QC before final render: continuity, balance, ground contact, object attachment, framing, expressions,
     story coherence, physical interactions, lighting consistency, shot timing, audio sync, plus a visual
     review of real rendered frames and playback.
  9. Goal: one command from a story idea -> concept, narration, storyboard, characters/sets, actions, animatic,
     low-res preview, SFX, captions, full MP4, contact sheet, Telegram delivery. Built incrementally.
  10. Never expose Telegram or other secrets in logs or source control. Never purchase anything without asking.
  11. Order: 5-s demo approved -> 33-s blizzard story -> a completely different story (different set, different
      actions) to prove the engine is reusable.
- **NARRATOR = ElevenLabs voice `rU18Fk3uSDhmg5Xh41o4` (user, 2026-12-04, FINAL and permanent; overrides Brian and every
  earlier pick below).** Every Never Solved studio production uses it (`studio/narrator.json`: voice_id, eleven_v3,
  stability 0.5 + similarity 0.8, delivery notes). Pace 165-180 wpm after `tighten_voice.py`, natural variation for
  suspense and comic beats, never monotone or artificially fast. **Never substitute another voice without the user's
  approval.** The API key can't read voice metadata (no voices_read permission), so licensing is the user's call.
- (history) **NARRATOR (user, 2026-12-04, later the same day): the previous lock is OVERRIDDEN.** The old narrator
  (ElevenLabs voice 8GmsjNWRZ3Rk8VmRpvBZ) is too flat for short-form entertainment and is retired. Wanted: an
  energetic, youthful-but-mature, confident, charismatic, slightly mischievous male storyteller who performs the
  story (hook = excitement, discovery = disbelief, danger = urgency, escalation = faster, suspense = controlled
  pauses, comedy = sarcastic/deadpan, ending = punchline emphasis). Never robotic, documentary-monotone, childish,
  shouting or exaggerated-influencer. Audition: `studio/voice_audition/candidates.json` + `studio-audition.yml`.
  **Picked (user, 2026-12-04): candidate 2 "Brian"**, ElevenLabs premade voice `nPczCjzI2devNBz1zQrb`, eleven_v3,
  stability 0.5; recorded in `studio/narrator.json` (provider, ID, model, settings, delivery notes), which
  `studio-voice.yml` reads. The `ELEVENLABS_VOICE_ID` secret (old voice) now only serves the daily stickman bot.
  The user also asked for reference-matched auditions (`studio/references/`); a later pick replaces narrator.json.
  No purchases/subscriptions/credits without approval.
- **CREATIVE STYLE GUIDE (user, 2026-12-04, permanent): every production follows `studio/references/STYLE_GUIDE.md`**
  (story, script, narration, storyboard, animation, camera, editing, sound, engagement). It merges the user's
  standards below with techniques from the user's reference videos (`studio/references/`, README there: how to add
  a reference). Read it before writing any story, script or board. New reference from the user -> analyse with
  /watch, add `refNN_<id>/analysis.md + techniques.md`, update INDEX.md and STYLE_GUIDE.md. Copy techniques only,
  never a reference's script, scenes, characters, music or voice; never clone a voice. Tools it relies on:
  `tighten_voice.py` (no dead air), `music.py` + `finish.py --music` (continuous original bed),
  board `"caption_style": "pop"` (word-by-word captions).
- **ANIMATION DENSITY AND ENGAGEMENT (user, 2026-12-04, permanent, every production):** the goal is a video that is
  difficult to stop watching, not a video with lots of movement. Every video needs: a compelling visual hook within
  2 s; a clear objective for Max; continuous meaningful visual progression; several coordinated layers of action in
  each shot (Max's main action, facial expression, secondary body movement, objects moving, objects hitting each
  other, the environment reacting, background activity, physical consequences, visual comedy); physical cause and
  effect (chain reactions: every action causes the next; no isolated animations); escalating tension or comedy;
  unexpected developments; a satisfying payoff. Max physically participates: grabs, dodges, loses balance, reaches
  for furniture, tries to control his movement, reacts to consequences; exaggerated expressions on comedy beats.
  Background gags must be readable (medium/close shots, never tiny figures). Important words land on the actions
  they describe. Objects stay where earlier actions left them. NEVER pad the motion metric with particles,
  gratuitous camera moves or random object motion: analyse.py motion numbers are diagnostics, not targets.
  Keep natural vocal dynamics (steady loudness alone is not excitement).
- **ENTERTAINMENT AND RETENTION STANDARDS (user, 2026-12-04, permanent, every production):**
  1. The main event happens immediately (in the first ~2 s): no seconds of face before it.
  2. A clear problem; Max gets a concrete objective; obstacles; escalation; an uncertain outcome (real danger the
     audience wants resolved); meaningful physical consequences; a satisfying, visually clear ending/punchline.
  3. Meaningful new visual information every ~1-2 s without losing clarity. A camera change is not story
     progress; moving objects are not a plot. Cut anything that doesn't entertain.
  4. Short: 28-32 s is the target for this format. No dead pauses, repeated shots, repeated inserts or slow
     explanations.
  5. Big events affect the whole environment (many objects, characters reacting differently, background gags);
     never an empty set with one moving thing. Consequences persist (damage stays).
  6. Narration sounds like an entertaining person telling an unbelievable story: short punchy sentences, no
     predictable wording, every sentence makes you want the next one.
  7. Fictional comedy, not scientific simulation.
- **CREATIVE DIRECTION (user, 2026-12-04, permanent): read `studio/CREATIVE_DIRECTION.md` before writing any
  story, storyboard or spec.** Max is an entertainment brand for teens/young adults (our own identity, never a copy
  of Rick's Clips); his engine: his clever fix causes a bigger problem. Narrator: see NARRATOR above (energetic
  performer; deadpan only for comedy beats); but/therefore plots; varied endings; 28-32 s (ENTERTAINMENT
  standards above override the older 30-45 s / 75-110 words), 1080x1920 >= 30 fps; 19 deliverables per production in
  `studio/stories/<name>/`; a 100-point story quality gate (rewrite below 75). Idea bank: `studio/stories/IDEAS.md`.
- **Visual storytelling standard (user, 2026-12-04, permanent; enforced by `check_board.py` when the spec has
  `"story_standard": true`, which every new spec must set):** every narrated event is SHOWN happening (never a face
  close-up in its place, never a caption doing the work); the film must be understandable with the sound off
  (mandatory muted test on every preview); every beat records narration, visible event, motivation, action, object
  response, environment, emotion, camera, sound, continuity; a beat whose narration has no visible event is
  rejected; bright lights never hide the subject; low-res preview first, re-render only changed shots.
- **Sets** (board `"set"`): `blizzard` (approved v1, `sk/world.py`) and `kitchen` (kitchen + street outside,
  `sk/kitchen.py`, 2026-12-04). Kitchen systems: seven-segment oven clock (`"clock"`), zero-gravity rigid bodies
  (`"zerog"`, `director/zerog.py`: gravity timeline per region, float/impulse/attach/glide_to/drop_to, settling),
  floating extras (`"extras"`). Leg acts `sit_chair`, `float`, `land`; body acts `eat`, `swim`, `hold_under`,
  `brush_shoulder`. Estimated narration timing without spending credits: `director/est_words.py`.
- **Colour + light direction** (opt-in board keys, 2026-12-04, `render_board.py`; boards without them are unchanged):
  `"palette"` {material: hex} recolours set materials; `"light_keys"` {light: [[t, energy x, "#hex"?]]} keys existing
  lights; `"add_lights"` adds keyed mood/practical lights (`"parent"` rides a moving prop, e.g. the fridge glow);
  `"grade"` [[t, saturation, contrast, vignette, "#tint"?, tint amount?]] is a keyed compositor grade;
  `"env": {"exposure"}` keys still do flashes (gravity's return). `"kitchen": {"mayhem": true}` adds fruit, four
  more cups and two sauce bottles as rigid bodies. Rule: more colour/chaos must stay readable (Max's face and the
  key action first); danger beats go darker/cooler with a red rim, payoffs warm and lit on Max.
- Done: the 5-s demo was approved, then Max was designed and approved. Current: the 33-s blizzard story starring Max
  (`studio/stories/blizzard_max/spec.json`), awaiting the user's approval of its storyboard + low-res preview and of
  a new Max voice take (the old take in `free/stories/a_blizzard_with` says "Nina": timing/captions only).
- **CLOUD-FIRST PRODUCTION (user, 2026-12-04, permanent): the Chromebook is a control interface, not a workstation.**
  Local Blender runs (even animatic validation) get killed by memory pressure on 2.7 GB. Locally only: edit
  spec/make_spec, `compose.py` + `check_board.py` (pure Python, seconds), git, `gh`, reading QC images. Everything
  heavy runs on GitHub Actions (public repo: free minutes; never a paid runner or service without approval):
  1. Validate: `gh workflow run studio-validate.yml -f board=studio/boards/X.json [-f telegram=true]` (animatic +
     validator; FAILs grouped by beat in the run summary + artifact "validation").
  2. Voice (credits! one take per approved script): `gh workflow run studio-voice.yml -f story=studio/stories/X`
     -> artifact "voice" (kept 14 days, never committed). Compose the board from that take's words.json (download
     it to the scratchpad; tighten there with tighten_voice.py, which is light) or `director/est_words.py`.
  3. Produce: `gh workflow run studio-produce.yml -f board=... -f quality=preview -f voice_run=<studio-voice run id>
     -f tighten="--max 0.16 N:0.6" [-f telegram=true]` = render (parallel) -> verify/refill frames -> animatic +
     validator -> assemble (SFX, pop captions) -> narration + music bed mix (fails if the take's words/timing
     drift > 80 ms from the board) -> analyse.py measurements (prod/measured.md) -> QC of every scene -> Telegram
     delivery (video, storyboard, QC report, animatic) -> metrics ledger. Runs to the end even if the Chromebook
     is off. Changed shots only: `-f resume_run=RUN_ID@FRAMES`; re-deliver without rendering:
     `-f resume_run=RUN_ID -f start_stage=notify -f telegram=true`.
  3b. Re-voicing a rendered story (new narrator or take) reuses ALL footage: `fit_voice.py TAKE_DIR BOARD OUT
     --max-late 0.2 --write-board` puts each new sentence where the board's sentence starts (tempo within -3/+8 %,
     a long line may push the next one up to 0.2 s late), updating only the board's caption words; beats stay
     identical. Then `studio-produce ... -f resume_run=RUN -f start_stage=assemble -f voice_run=NEW -f tighten=...
     -f fit="--max-late 0.2"`.
  4. Never keep a local waiting loop (it is killed under memory pressure): check with one
     `gh run view RUN --json status,conclusion`, or let Telegram report. Download only the artifacts to read
     (`gh run download RUN -n qc`), into the scratchpad.
  5. Before delivering to the user: read every QC scene sheet (qc artifact). Camera rule learned 2026-12-04:
     shot `height` is above the FLOOR; for a floating/raised Max use `"rel": true` (height above his feet) and
     az 0 (= in front of his face), or the close-ups look up his chin or through furniture.
- **PIPELINE RELIABILITY (user, 2026-12-04, permanent):** a submitted cloud job must finish without the Chromebook.
  - Before pushing any workflow change: `~/.local/bin/actionlint .github/workflows/*.yml` (0 errors). The
    `workflow-lint.yml` gate re-checks every workflow change on GitHub and reports failures to Telegram. Lesson
    (2026-12-04): an unquoted `: ` in a one-line `run:` made studio-validate.yml unparseable ("No jobs were
    run"): write `run: |` blocks for anything with colons.
  - Duplicates: studio-produce queues a second run of the same board + quality (`concurrency`); studio-validate
    keeps the newest; studio-voice refuses to pay twice for the same plan.json + narrator within 14 days (it
    names the earlier run to reuse as `voice_run`; `force=true` only with the user's OK).
  - Retries: frames are re-tried inside each render job, then a refill job renders what is still missing;
    Blender/apt downloads and Telegram sends retry. Checkpoints: every run keeps its frames 30 days, so
    `resume_run=RUN[@FRAMES]` or `studio-restart.yml` (render | assemble | qc | notify) continues from them.
  - Notifications: studio-produce's notify job always runs (success: video + storyboard + QC report + animatic;
    failure: the failing stage + log excerpt); studio-validate and workflow-lint report failures to Telegram.
  - Secrets only in GitHub secrets (never echoed). Artifacts of this public repo are visible to signed-in GitHub
    users: they may hold our own frames, videos and narration, never keys.env, reference videos/frames or
    transcripts of other creators. Free Actions minutes only (public repo, standard runners).
- **RENDER PERFORMANCE + SPENDING CONTROLS (user, 2026-12-04):** step 1 (free optimisations) approved; nothing paid.
  - Previews use `parts=20` (the free plan's 20 concurrent jobs; studio-produce's default). Measured baseline
    (gravity, 1,022 frames): ~13 s/frame on a 4-core runner at preview quality; 10 parts = 28.5 min render stage.
  - `render-bench.yml` times the same frames per variant and compares pixels with the baseline (PSNR):
    `gh workflow run render-bench.yml -f frames=600-659 -f quality=preview`. Flags: `--persistent` (Cycles
    persistent data), `--device OPTIX|CUDA` (GPU). Adopt a flag in production only if it is faster AND visually
    identical (>= ~45 dB, or the baseline's own re-render noise).
  - RunPod GPU benchmark (step 2) is PREPARED, NOT ACTIVE: `studio/ci/runpod_bench.py` + `pod_job.sh`, the gpu job
    in render-bench.yml. It runs only with the user's approval of the exact cost (`gpu_approved_usd`), the repo
    variable `RUNPOD_ENABLED=true` and the secret `RUNPOD_API_KEY`. Never set those without the user's explicit OK.
    Controls: prepaid balance only (the real hard cap; refuses POSTPAID or a balance above `--max-balance`),
    worst case (max $/h x max minutes) <= approved, real pod price <= max, one pod, deadline, terminate in
    `finally` + `--reap` job `if: always()`, in-pod self-terminate watchdog. A budget alert is not a limit.
  - No subscriptions or purchases (Epidemic Sound, Gemini paid, BlenderKit, ActorCore, VPS) without the user's
    explicit approval of the exact cost.
- Rendering: no local Blender any more (`preview.sh` / local animatic = superseded by studio-validate.yml, see
  CLOUD-FIRST above); single-script renders on Actions:
  `gh workflow run studio.yml -f script=studio/render_board.py -f frames="1-N" -f parts=20 -f args="--board studio/boards/X.json [--res 0.34 --samples 10 --fast]"`
  (defaults = final quality 1080x1920 / 40 samples; 30 fps); `-f recover=<run id>` re-renders only missing frames;
  the `studio-result` artifact has video.mp4 / storyboard.png; `director/finish.py` mixes the voice.
