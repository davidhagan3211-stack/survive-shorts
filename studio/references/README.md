# Creative reference library (user request 2026-12-04)

Videos the user likes, studied so their *techniques* (never their scripts, scenes, characters or voices) feed our
own productions with Max. One folder per reference; one consolidated guide that every production follows.

## Layout
- `INDEX.md`: one line per reference (id, link or file, date added, 1-line takeaway).
- `<id>/analysis.md`: the evidence-based breakdown: timestamped shot list, narration, delivery, sound, music,
  pacing numbers (words/s, cuts, average shot length), hook, structure, comedy, suspense, payoff. Every claim
  says where it came from (Gemini watching + listening, frames, captions, measured audio). Nothing guessed.
- `<id>/techniques.md`: what we take from it, rewritten as rules for our own pipeline.
- `STYLE_GUIDE.md`: the consolidated, deduplicated rules from all references + the user's direct feedback.
  CLAUDE.md points here; story/script/board/animation/camera/edit/sound work must follow it.

## Adding a reference (any future production)
1. The user sends a link (YouTube, Shorts, TikTok) or a local video file / screen recording.
2. Analyse with the `/watch` skill (Gemini engine: watches and listens). If it can't be reached, ask the user
   before switching to the local engine (frames + captions only; no listening). Never invent an analysis.
3. Write `<id>/analysis.md` + `<id>/techniques.md`, add the line to `INDEX.md`.
4. Merge new techniques into `STYLE_GUIDE.md` (mark the source reference id on each rule; resolve conflicts in
   favour of the user's latest explicit instruction).
5. Never copy: no reuse of a reference's script lines, scene sequence, characters, music or voice; no voice cloning.
