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

**Channel 2** (separate channel, `channel2/`): since 2026-12-14 **ORIGINAL STICKMAN ANIMATION** (owner's executive pivot; same YouTube channel, login and studio bot): staged plan + status in `empire/ROADMAP_STICKMAN.md`; Claude writes STICKSCRIPT choreography JSON (`channel2/stickman/LIBRARY.md`, validator `check.mjs`), never per-episode animation code; wordless, 0 ElevenLabs, $0. Studio PAUSED (verified live 2026-12-14) until the owner approves the first private stickman production; historical production must not resume. **No like + subscribe overlay on stickman videos** (owner 2026-12-14). ep49 + ep55 archived unpublished. **REFERENCE OVERRIDE (owner, 2026-12-14, latest; wins over everything below where it conflicts):** the owner's four reference videos (analysis: `channel2/stickman/REFERENCE_ANALYSIS.md`) take priority. Minute Mayhem is now NARRATED stories (wordless retired) with simple 2D stickmen (the approved style + role clothing) inside DETAILED, COLOURFUL, lit 3D environments with vehicles (the grayscale look is retired). Storytelling is the product; a text-only pre-production story gate runs before any voice or render. **Quality bars (owner, 2026-12-16, Stick Happens only): story gate 60 and final gate 60; only an incoherent story (logic/clarity) blocks the story gate, other creative checks are weaknesses fed to the correction; broken renders, missing audio, unlicensed assets and technical defects still block; gate-passing videos go public automatically at the scheduled slots.** Direction APPROVED by the owner 2026-12-14 (proposal `channel2/stickman/hybrid/PROPOSAL.md`; characters final, do not redesign; narrator Joey at 1.0x for MM stickman, overriding the 0.90x rule (**superseded 2026-12-23, owner, PERMANENT: Stick Happens narrator = Michael C. Vincent uju3wxzG5OhpWcoi3SMy on eleven_v4 (stability 0.35, similarity 0.75, clone strength 0; replaces Liam and pgrhW9hvofgPx5pRzLWM; bCTo4vDa5KCnTm120jcQ stays ATW-only), always voice-directed first (`channel2/studio/direct.py`: audio tags in the TTS input only, exact approved words), ~145-160 wpm, no speed-up or pitch change, pictures + captions timed to the real take; config `channel2/narrator.json` only, ATW settings untouched**); procedural music permanently rejected, licensed CC BY/CC0/PD only, verified per file). Reusable 3D set + vehicle kit: `channel2/stickman/hybrid/kit.js`. Next: the owner approves `hybrid/SNOWPLOUGH.md`, then ONE private e2e demo. **ART DIRECTION (owner, final, 2026-12-14; overrides all earlier stickman looks):** simple traditional stickmen with big round white heads, thin black limbs, simple outlined torsos (plain or a coloured tee), black mitten hands, oval shoes, oval dot eyes, and expressive brows and mouths. They sit in illustrated GRAYSCALE environments (landscapes, interiors, streets, night) with selective colour, emotional lighting and simple shadows; any story genre is allowed. "Simplify the characters, not the storytelling." The reference thumbnails are in `channel2/stickman/simple/refs/` (inspiration only). The renderer is `channel2/stickman/simple/` (`stickfig.js` characters, `scenery.js` environments). APPROVED by the owner 2026-12-14 (cast_sheet_v2 + env_sheet_v1); integration into production is next (see memory/progress.md). The Pip/Vex/Bo/Hush cast and the orange scarf are rejected. The HISTORY format (2026-12-10 to 12-13, 2D engine `channel2/history/`) is archived, recoverable: `channel2/history/ARCHIVE.md`; the what-if rules below are retired too. Older production rules in `channel2/CREATIVE_GUIDE.md` section 0 (narrated what-if stories, the cut-out hero, narrator voice mUfWEBhcigm8YlCDbmGP "Joey" (user pick 2026-12-07, replaces Brian and Alex) at 0.90x / 135-150 wpm, visuals timed to the voice, selective sound, no footsteps, and on every video the like + subscribe overlay `channel2/overlay/subscribe.py` at 15-25 s, after the first act (user 2026-12-10; was ~8 s, ~1 s), never a spoken CTA; "entertainment, not a presentation" rules, section 0). Baseline = plane_window v2 (user score ~7/10); improve incrementally per `channel2/BASELINE.md`.

**Storytelling engine** (owner, 2026-12-16, Stick Happens first; engine-neutral so Roblox can adopt it later on its
own): `channel2/storyroom/` (AUDIT.md = why stories failed, KNOWLEDGE.md = the permanent knowledge base, AUDIENCE.md =
retention by story tag, generated) + `channel2/studio/storyroom.py` (7 writer lenses in one call -> independent review
-> scripts -> 3 reviews with diagnosis) + the STORY BANK in the studio state (`channels.c2.storybank`; targets 100
concepts / 30 approved scripts; duplicate + banned-pattern detection). `c2-storyroom.yml`: `test` batch, nightly
`replenish`. Daily production takes approved reserve scripts first (listen.py); nothing from the bank is produced until
the owner approves the first batch on Telegram (`/bank approve ...`).

**Telegram content studio** (user, 2026-12-07): `channel2/studio/` (README there). The listener runs in
`c2-studio-bot.yml` (self-chaining, state on the `studio-state` branch), production in `c2-studio-produce.yml`, and
YouTube in `c2-studio-publish.yml`. Channel 2's YouTube channel is **Stick Happens** (owner, 2026-12-15; the previous destination MinuteMayhemTV UCIvYzCDl30jmX1rMyHDcEpw is retired: its login is archived in the studio state and uploads to it are blocked; was Minute Mayhem, user 2026-12-07): its own
login, connected **from the iPhone only** (user, 2026-12-07): Telegram 📱 Connect YouTube -> Google in Safari ->
GitHub Pages callback `docs/oauth/` -> encrypted hand-over via ntfy.sh -> `webauth.py` (Web client secrets
`C2_YT_WEB_CLIENT_ID/_SECRET` in the Never Solved Google project; refresh token sealed in the studio state; codes and
tokens never in Telegram). Guide: `channel2/studio/YOUTUBE_SETUP.md`. The
channel id is confirmed by the user in Telegram and stored in the studio state; Never Solved is refused.
**Fully automatic, two videos a day (user, 2026-12-07, later; replaces the reply-to-post flow):** ideas at 09:00 and 14:00 UK (1-5 / new / skip / own idea; no reply in 60 min = top-rated idea), research + script + production with no approvals inside the monthly caps (60,000 ElevenLabs credits since 2026-12-10, user; $0; the real ElevenLabs balance is checked by `credits.py` before the paid take; too few = the slot is skipped and the user told; the bot never raises a cap), then the quality gate `gate.py` (technical checks + an independent Claude fact/creative review, score >= 75), then a PUBLIC upload at 12:00 / 19:00 (late = when ready) and the video + link in Telegram. Gate fail = one picture-only correction, then it waits for the user (post / schedule / redo / reject / changes). Never mock videos or test cards. The creative steps use the user's Claude subscription (`CLAUDE_CODE_OAUTH_TOKEN`, shared 5-hour/weekly limits with their own sessions; no paid API): a usage limit pauses the production and it resumes from the stopped run's checkpoints after the reset (`claude_run.py`, `ClaudeLimit`, listener watchdog). Commands: /status /pause /resume /analytics /costs /settings. Production method unchanged. Test mode is OFF (real productions). Plane v2 + cruise = the approved baseline; the user publishes the cruise video personally (never re-upload it). Tests: `python3 channel2/studio/test_bot.py`.

**Studio (3D) engine** (`studio/`, Blender, Never Solved): its rules (locked look, Max, narrator lock, standards,
cloud-first production, reliability, spending controls) are in **`studio/CLAUDE.md`**, which Claude Code loads by
itself as soon as a session reads anything under `studio/`. Read it before any studio work. State: `PROJECT_STATE.md`.

## Rules for every session (all channels, permanent)

- Never print, commit or store in memory files any password, API key, OAuth token or auth code; never send them
  through Telegram. Secrets live in git-ignored `keys.env` and GitHub secrets only.
- No purchases, subscriptions, paid APIs, GPUs or other spending without the user's explicit approval of the cost.
- Each channel keeps its own login: never copy a YouTube token between channels; Never Solved is refused for Channel 2.
- Branches: work on the branch the session names; merge into `main` only with the user's explicit permission.
- Never publish mock videos, test cards or unfinished productions. Never re-upload the cruise video.
- **Production has priority over development (user, 2026-12-13).** All channels share one Claude subscription. Before
  any heavy development (renders, long builds, multi-hour sessions) run `python3 empire/usage.py guard`: STOP = defer;
  SLOW = small essential work only. Near a production slot keep development under the guard's budget, start fresh
  sessions instead of growing one huge context, and read only what the task needs (`memory/recall.py`). Measured
  numbers and what is/isn't enforceable: `empire/USAGE_PRIORITY.md`.

## Project memory (read only what the task needs)

| file | holds |
|---|---|
| `memory/channels.md` | every channel: repo, YouTube id, schedule, narrator, bot, Telegram bot |
| `memory/decisions.md` | the user's decisions, newest first, one dated line each |
| `memory/problems.md` | known problems and the fixes that worked (symptom -> cause -> fix -> where) |
| `memory/progress.md` | current state and outstanding tasks: update it before ending a session |
| `memory/README.md` | how the memory works and how to keep it small |
| `empire/INDEX.md` | Animation Empire master brief (canonical, `empire/MASTER_PROMPT.md`): which section for which task; `empire/TRACKER.md` = status + backlog |

Search instead of reading whole files: `python3 memory/recall.py WORD [WORD ...]` prints only the matching entries
(`--all` = every .md in the repo; `--check` = secret scan, run before committing memory). When the user decides
something, a problem is fixed, or a task changes, add or edit ONE line in the matching file.
