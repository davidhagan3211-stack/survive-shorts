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
- the subscribe overlay (history only: NOT used on stickman videos, owner 2026-12-14).

The stickman stack builds on that core:
- `engine/stick.js`, `stickmove.js`, `stickset.js`, `stickscript.js`;
- `episodes/stickscript.js`;
- `channel2/stickman/`.

## Unpublished episodes ep49 + ep55 (archived 2026-12-14, owner: leave unpublished)
Live state (`studio-state`, commit 17ab9b2): status `cancelled`, field `archived`; scripts, sources, gate notes and history stay in `state.json`. Never published; the old Telegram "post" button no longer applies.
Assets = GitHub Actions artifacts (private to the repo's Actions; NOT copied to a release because the repo is public):

| ep | artifact | id | run | expires | sha256 (zip) |
|---|---|---|---|---|---|
| ep49 Pastry War | studio-video-ep49-v1 | 16391690720 | 48516030272 | 2027-03-10 | 97c55d5d0ba90ed8878c4d1cffb51e88da5e9036a8092eae9b9d430582f8dcda |
| ep49 | studio-video-ep49-v2 (final) | 16393636007 | 48520707427 | 2027-03-10 | 099310ff408795cf56f3cb7e7d648a1103adcc153ac4cb6575cfd3da6301cba8 |
| ep49 | studio-voice | 16391570158 | 48516030272 | 2027-03-10 | 8c8075e46968a0930515ba41a6ca9ed79c68fdddeea4f02bf3203eb34809ba08 |
| ep55 Operation Mincemeat | studio-video-ep55-v1 | 16684069599 | 49131818200 | 2027-03-13 | 5e646947e6bb22ae37dd6c4e82a098eb2c05c4eee61d7faa2b83ac746ae49c8f |
| ep55 | studio-video-ep55-v2 (final) | 16684408462 | 49133838139 | 2027-03-13 | da7857a8384d986a9965a6302e18ce920b46bd93814cb2ca6e3a7df312bae71e |
| ep55 | studio-voice | 16683858747 | 49131818200 | 2027-03-13 | 013f280a291fd144dc00998a66207c29123d7217dd54bd4984442270c006dcc6 |

Each video zip = video.mp4 + sheet.png + meta.json (title, description, sources). Download: `gh api repos/davidhagan3211-stack/survive-shorts/actions/artifacts/<id>/zip > x.zip`.
Permanent storage = the owner's GOOGLE DRIVE (owner 2026-12-14). There is no Drive connector or Drive credential, so the owner saves the 6 zips by hand (iPhone: open https://github.com/davidhagan3211-stack/survive-shorts/actions/runs/<run>/artifacts/<id> -> Share -> Drive) before 2027-03-10. Open until the owner confirms. Never upload them to YouTube without the owner.
