# Studio production pipeline (GitHub Actions, no local machine needed)

Once a production is started, it runs entirely on GitHub. The Chromebook can be off, and no Claude Code session is
needed. Results and failures arrive on Telegram, from the `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` encrypted
secrets. Every message starts "🧭 NEVER SOLVED".

## Start a production
```
gh workflow run studio-produce.yml -f board=studio/boards/blizzard_max.json -f quality=preview
gh workflow run studio-produce.yml -f board=studio/boards/blizzard_max.json -f quality=final    # 1080x1920, 40 samples
```
Inputs:

| input | meaning |
|---|---|
| `quality` | `preview` (0.34 res, 10 samples, `--fast`) or `final` (the approved quality, unchanged) |
| `frames` | a subset to render; blank = all |
| `parts` | parallel render jobs, 1-20 |
| `label` | production name |
| `telegram` | send messages or not |
| `args` | extra render args |

## Stages (`studio-produce.yml`)

| job | what it does |
|---|---|
| **plan** | Validates the inputs, counts the frames from the board, and carries frames and artifacts over from `resume_run`. It uploads `plan` (board, quality, args, commit). |
| **render** (matrix of up to 20) | `studio/ci/render_part.sh`: renders its chunk, then decodes every frame it should have made. Missing or corrupt frames are re-rendered in the same job (attempt 2, within the time left). Frames are uploaded even if the job fails or times out (`frames-N`, kept 30 days), so finished work is never lost. |
| **verify** | Downloads all frame artifacts and checks that every expected frame exists and decodes (`studio/ci/frames.py check`). It outputs the missing list. |
| **refill** (matrix of up to 10) | Renders **only** the missing frames (`frames-refill-N`). Successful parts are never repeated. |
| **assemble** | Final completeness check; refuses to assemble an incomplete set. Then an animatic pass (board/events for sound and captions, plus the full validator report), `animatic.py`, and `assemble.py` (video.mp4 with SFX and captions, clean.mp4, storyboard.png). Uploads `production` (90 days). |
| **qc** | `director/qc.py` on the rendered pixels: dense per-scene sheets, motion/brightness graph, and the flags POP, STATIC, LIGHT, SAME_COMP, WASHED, BLACK, OPENING, MISSING. `ci/report.py` merges this with the validator into `QC_REPORT.md` and `qc_summary.json`, with per-scene PASS/WARN/FAIL verdicts. The checks cover frozen characters, unnatural movement, clipping, missing or off-frame objects, camera problems, black frames and visual inconsistency. Uploads `qc`. |
| **notify** | Always runs. Computes `metrics.json` (`ci/runinfo.py`): render wall time, runner minutes, per-part timings and retries, failure rate, refilled frames, cost (actual $0 on this public repo, plus a notional private-repo figure), and the QC verdicts. On success it sends the video, storyboard, QC report and animatic to Telegram. On failure it sends which stages failed, with the exact error lines from the failed jobs' logs and the restart command. It appends one row per production to the ledger on branch **`production-log`** (`productions.jsonl`, `PRODUCTIONS.md`). |

## Restart a failed stage (`studio-restart.yml`)
```
gh workflow run studio-restart.yml -f run_id=<run> -f stage=render     # only the frames that run is missing
gh workflow run studio-restart.yml -f run_id=<run> -f stage=assemble   # frames done: assemble + QC + notify
gh workflow run studio-restart.yml -f run_id=<run> -f stage=qc         # QC + notify on its production artifact
gh workflow run studio-restart.yml -f run_id=<run> -f stage=notify     # re-send its results
```
- A restart reuses the original run's commit for boards, the character, the renderer and the director. Only the
  pipeline tools (`studio/ci`, `director/qc.py`) come from the current commit, so the output matches the frames
  already rendered.
- For runs made by the old `studio.yml`, give `-f board=...` (and `-f quality=...`).
- Restarts can be chained: each run re-uploads the frames it carried (`frames-carried`).

## Notes
- Secrets are only ever read from the environment. `notify.py` never prints the bot URL (it contains the token),
  and GitHub masks secrets in logs.
- Telegram's bot upload limit is 50 MB. A bigger video gets a compressed copy for Telegram; the full-quality file
  stays in the `production` artifact.
- Test hook: `test_sim="retry:5,6;lost:25"` drops frames after the first render pass or at the end of a part, to
  exercise the in-job retry and the refill stage. Never use it for real productions.
- The old `studio.yml` remains for stills and one-off scripts (model sheets, turnarounds).

## Re-rendering only changed shots (2026-12-04)
`resume_run=RUN_ID@FRAMES` keeps every frame of RUN_ID except FRAMES (e.g. `47238159268@126-160,318-360,440-1039`),
which are rendered again with the current board; the rest are carried over, then assemble/QC/notify run on the
whole film. Plain `resume_run=RUN_ID` still means "render only what is missing". (GitHub allows 10 dispatch inputs,
so this rides on `resume_run` instead of a new input.) `frames.py drop DIR SPEC` does the dropping.
