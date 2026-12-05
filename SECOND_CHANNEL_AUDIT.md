# Second channel: project audit (2026-12-05)

Scope: audit only. Nothing was changed in Never Solved, no workflow was started, nothing was bought.
Branch: the session branch `claude/keen-knuth-amfuv4` (created from `main` at `389052c`; `main` is untouched).

## 1. Access check

| what | status |
|---|---|
| repo `davidhagan3211-stack/survive-shorts` | read + push (admin) through `gh api` |
| Actions runs, jobs, logs | readable |
| repo secrets / variables lists | **not readable from this cloud session** (proxy blocks the path); their use is confirmed by successful runs below |
| ElevenLabs (`ELEVENLABS_API_KEY`) | last good `studio-voice` run 47371738256 (2026-12-04) |
| Telegram (`TELEGRAM_BOT_TOKEN`/`CHAT_ID`) | last good `studio-produce` delivery 47457083031 (2026-12-05 00:48 UTC) |
| Blender render fan-out | last good `studio.yml` 47340399334, `studio-produce` above |
| Daily bot (Never Solved) | last good `daily-survive` 47379919987 |
| RunPod (`RUNPOD_API_KEY`, `RUNPOD_ENABLED`) | active: preflight passes (PREPAID, balance $25.00, approved cap $1.00, worst case $0.45). Latest GPU attempt (run 47457145569, started by the user 00:49 UTC) got "no instances available": **no pod created, $0 spent, reaper: 0 pods remain**. Its CPU jobs (free) were still running at audit time. |
| this container | python3 + ffmpeg; no Blender (rendering stays on Actions anyway) |

## 2. Reusable infrastructure

| area | files | reuse for the 2D channel |
|---|---|---|
| GitHub Actions production | `studio-produce.yml` (plan -> 20-part render -> verify -> refill -> assemble -> QC -> notify -> ledger), `studio-restart.yml`, `studio-validate.yml`, `studio.yml`, `workflow-lint.yml`, `studio/ci/{render_part.sh,frames.py,runinfo.py,report.py}`, guide `studio/ci/PIPELINE.md` | **High.** Stage design, resume/refill, checkpoints, concurrency and lint gate are renderer-agnostic; the render step calls `render_board.py` and would call a 2D renderer instead. |
| RunPod GPU | `studio/ci/runpod_bench.py`, `pod_job.sh`, gpu job in `render-bench.yml` | **High** for heavy 2D work (upscaling, compositing, any GPU model). Controls to keep: prepaid only, approved-$ cap, worst-case check, one pod, deadline, terminate in `finally` + `--reap`, in-pod watchdog. Currently benchmark-only, not wired into production. |
| ElevenLabs | `free/voice.py` (eleven_v3, audio tags, word timings), `studio-voice.yml` (refuses paying twice within 14 days), `studio-audition.yml` + `studio/ci/audition.py`, `studio/narrator.json` | **High.** The new channel needs its **own** narrator file (narrator.json is locked to Never Solved's voice `rU18Fk3uSDhmg5Xh41o4`). |
| Voice timing | `director/{tighten_voice.py,fit_voice.py,pace_voice.py,est_words.py}` | **High** (pure timing, no visuals). |
| Telegram | `studio/ci/notify.py`, `bot/tg.py` | **High**, but the "🧭 NEVER SOLVED" prefix is hard-coded: needs a channel parameter (default unchanged). Decide: same bot with a new prefix, or a new bot. |
| Storyboarding | `director/{compose.py,storyboard.py,check_board.py,animatic.py}`, spec/beat format (`studio/BOARD_GUIDE.md`, `"story_standard"` beat fields) | **Medium-high.** spec -> beats timed to sentences ("S3+0.4") -> checks -> animatic carries over; the 3D-specific board keys (cast/rig/set/zerog) do not. |
| Sound design | `studio/sfx.py`, `director/sound.py`, `director/music.py`, `finish.py --music` | **High** (events -> SFX, original music bed, voice mix). |
| Captions | `director/pop_captions.py` (word-by-word), assemble captions | **High**; style would be re-themed for the new look. |
| Quality control | `director/qc.py` (scene sheets, POP/STATIC/LIGHT/SAME_COMP/WASHED/OPENING/MISSING flags), `studio/references/analyse.py`, `director/validate.py` | `qc.py` + `analyse.py`: **high** (work on frames). `validate.py`: 3D rig joints/feet only, **low**. |
| Cost controls | `studio/costs/rates.json` (has a `channels` key), `studio/ci/cost_dashboard.py`, metrics ledger branch `production-log`, render-bench | **High**; add the new channel as its own ledger channel. |
| Creative method | `studio/references/` (reference analysis + STYLE_GUIDE), `CREATIVE_DIRECTION.md`, 100-point story gate, `stories/IDEAS.md` | **Method reusable**, content is Max/comedy-specific: the new channel needs its own style guide and creative direction. |
| YouTube publish | `bot/publish.py`, `bot/youtube_auth.py` | **Pattern reusable**; locked to Never Solved's channel ID by design. The new channel needs its own OAuth login + secrets (never copy Never Solved's token). |
| 3D animation | `studio/sk/*` (Max/Nina rig, sets), `director/{motion.py,macros.py,movers.py,props.py,camera.py,zerog.py}`, `catalogue.json` (31 validated entries) | **Low for illustrated 2D.** Concepts carry over (anticipation -> action -> reaction, motion catalogue, camera-by-purpose, per-frame framing checks); the code is Blender-3D-rig specific. |
| Stickman engine | `free/engine/*`, `free/render.py` | Pillow 2D drawing + parallax ideas; too simple for a cinematic illustrated look. |

## 3. What must stay separate to protect Never Solved

- Its workflows, `narrator.json`, `bot/`, `free/`, `studio/sk/*` (locked), YouTube token, Telegram prefix, `used_ideas.txt`.
- `daily-survive.yml` runs only when `SCHEDULE_ON=true`; any new channel gets its own workflow/variables.
- Proposed layout (to confirm after the spec): a new top-level folder (e.g. `channel2/`) for the 2D renderer, style
  guide, stories and narrator; shared pipeline code gets **added** channel parameters whose defaults keep Never
  Solved identical.

## 4. Open decisions for the user (after the spec arrives)

1. 2D render approach: Blender (image planes / Grease Pencil, reuses the whole Actions pipeline) vs a Python 2D
   compositor; plus where illustrations come from (hand-made art, licensed, or generated: any paid tool needs
   your approval).
2. Narrator voice for the new channel (audition with `studio-audition.yml`; costs credits).
3. Telegram: same bot with a new prefix, or a separate bot.
4. YouTube: new channel ID + its own OAuth login.
5. RunPod budget for this channel (currently $1.00 approved per benchmark run, benchmark-only).
