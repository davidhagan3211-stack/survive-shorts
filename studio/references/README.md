# Creative reference library (user request 2026-12-04)

Videos the user likes, studied so their *techniques* (never their scripts, scenes, characters or voices) feed our
own productions with Max. One folder per reference; one consolidated guide that every production follows.

## Layout
- `INDEX.md`: one line per reference (id, link or file, date added, 1-line takeaway).
- `<id>/measured.md` + `measurements.json`: machine measurements (analyse.py).
- `<id>/gemini.md`: optional listening notes (subjective).
- `ours_<name>/`: the same measurements for our own videos, for comparison.
- `<id>/analysis.md`: the evidence-based breakdown: timestamped shot list, narration, delivery, sound, music,
  pacing numbers (words/s, cuts, average shot length), hook, structure, comedy, suspense, payoff. Every claim
  says where it came from (Gemini watching + listening, frames, captions, measured audio). Nothing guessed.
- `<id>/techniques.md`: what we take from it, rewritten as rules for our own pipeline.
- `STYLE_GUIDE.md`: the consolidated, deduplicated rules from all references + the user's direct feedback.
  CLAUDE.md points here; story/script/board/animation/camera/edit/sound work must follow it.

## Adding a reference (any future production)
1. The user sends a link (YouTube, Shorts, TikTok) or a local video file / screen recording.
2. Measure it locally (no AI service needed):
   `~/town-shorts/.venv/bin/python studio/references/analyse.py URL_OR_FILE --id refNN_<id>` →
   `measured.md` (shot list, cuts, motion per second, loudness curve, pauses, pitch, words per minute, caption
   timings, sentences), `measurements.json`, `sheet_*.png` (a frame every 2 s), `transcript.txt`.
   Compare with our own videos: `analyse.py OUR.mp4 --id ours_<name> --ours --words BOARD.json`, then
   `analyse.py --compare refNN_<id> ours_<name>`.
   Optional listening layer: add `--gemini` (Gemini via /watch, 4 tries with backoff, writes `gemini.md`,
   clearly subjective). If Gemini is down, carry on: production never waits for it; retry later with
   `--gemini-only`. Never invent what nobody listened to.
3. Write `<id>/analysis.md` + `<id>/techniques.md`, add the line to `INDEX.md`.
4. Merge new techniques into `STYLE_GUIDE.md` (mark the source reference id on each rule; resolve conflicts in
   favour of the user's latest explicit instruction).
5. Contact sheets (`sheet_*.png`) are kept local (git-ignored): other creators' frames never go in this public repo.
6. Never copy: no reuse of a reference's script lines, scene sequence, characters, music or voice; no voice cloning.
