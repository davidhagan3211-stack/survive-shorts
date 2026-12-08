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

**Channel 2 / Minute Mayhem** (`channel2/`, the Telegram content studio) is developed and run from the branch
`claude/keen-knuth-amfuv4`, not from this `main`: read that branch's CLAUDE.md and `channel2/studio/README.md`.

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

## Project memory (read only what the task needs)

| file | holds |
|---|---|
| `memory/channels.md` | every channel: repo, YouTube id, schedule, narrator, bot, Telegram bot |
| `memory/decisions.md` | the user's decisions, newest first, one dated line each |
| `memory/problems.md` | known problems and the fixes that worked (symptom -> cause -> fix -> where) |
| `memory/progress.md` | current state and outstanding tasks: update it before ending a session |
| `memory/README.md` | how the memory works and how to keep it small |

Search instead of reading whole files: `python3 memory/recall.py WORD [WORD ...]` prints only the matching entries
(`--all` = every .md in the repo; `--check` = secret scan, run before committing memory). When the user decides
something, a problem is fixed, or a task changes, add or edit ONE line in the matching file.
