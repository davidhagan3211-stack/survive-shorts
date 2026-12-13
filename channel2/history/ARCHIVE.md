# Minute Mayhem historical production: ARCHIVED (2026-12-14)

The owner made an executive decision: Minute Mayhem becomes the **original stickman animation** division (same YouTube channel, same Telegram studio bot, same infrastructure).

The historical format is archived here, **not deleted**:
- every engine file, episode, research file and story folder stays in the repo;
- already published history videos stay on YouTube. Nothing is unlisted or deleted without the owner's explicit approval.

## The recoverable state
- **Last production commit of the history pipeline:** `main` @ `faf0b9e4736be7b77c25bad96eaaedfd1651aec3` (2026-12-13, "Stage 6 from the ep86 review"). That commit is exactly what produced ep49, ep55 and ep86.
- **Engine:** `channel2/history/`
  - rules: `STYLE_GUIDE.md` (section 9 and rules 1-21);
  - reference episode: `episodes/prague_window.js`;
  - build: `make_video.sh`;
  - capability index: `engine/CAPABILITIES.md`.
- **Studio settings that select the format:**
  - `channel2/studio/channels.json` → `channels.c2.engine = "history"`, `history_extra` (topics already made);
  - prompts `channel2/studio/prompts/{ideas,script,produce_write,produce_film,gate}.md`;
  - fact files `channel2/history/FACTS_*.md`;
  - story folders `channel2/stories/*`.
- **Production state at the pivot** (studio-state branch, 2026-12-13 23:53 UTC):
  - `paused = true` (set by `c2-pause.yml` through the studio's own /pause);
  - nothing active, queued or scheduled;
  - ep49 and ep55 wait in `review`: published only if the owner taps post.

## To restore the history format later
Do this only on the owner's request:
1. Put back the five prompts and `engine: "history"` from the commit above:
   `git checkout faf0b9e -- channel2/studio/prompts channel2/studio/channels.json`
2. Re-run the studio tests: `python3 channel2/studio/test_bot.py`, `test_gate.py`.
3. Merge to `main` (needs the owner's permission), then /resume.

## What carries over to the stickman division
The engine core is shared and stays maintained:
- `episode.js` (shots, transitions, time remap);
- `direction.js` (camera, kicks, slow motion, emotes, debris);
- `motion.js` (impact frames, speed lines);
- `render_video.mjs` (render, stills, sheets, events);
- `audio.py` (music and SFX mix);
- the subscribe overlay.

The stickman stack builds on that core:
- `engine/stick.js`, `stickmove.js`, `stickset.js`, `stickscript.js`;
- `episodes/stickscript.js`;
- `channel2/stickman/`.
