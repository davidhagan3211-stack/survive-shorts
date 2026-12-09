You are producing a Channel 2 episode with our APPROVED method, unattended, inside GitHub Actions (4 CPU cores, no
GPU, ~4 hours left). Read first: channel2/CREATIVE_GUIDE.md (section 0 is binding), channel2/BASELINE.md,
channel2/stories/{SLUG}/SCRIPT_STORYBOARD.md (this episode's plan), and study the approved reference code
channel2/stories/cruise_overboard/film.py plus the libraries it uses (channel2/puppet/*.py incl. sea_props.py,
studio/director/sound.py, music.py, finish.py, pop_captions, channel2/overlay/subscribe.py).

Inputs ready for you:
- voice take: {VOICE}/vo.mp3 + words.json (Joey; never commit them). Measure its wpm; if above 150, slow it with
  ffmpeg atempo (>= 0.85) and divide every word time by the same factor (as the cruise episode did, 0.94).
- painted plates: {PLATES} (one PNG per plate id; pick the best variant, copy to channel2/stories/{SLUG}/plates/).
- revision notes (empty for a first version): {NOTES}

If channel2/stories/{SLUG}/film.py (and plates/) already exist, an earlier attempt was interrupted (for example by the Claude usage limit): continue from that work, check it, and finish it rather than starting over.

Build channel2/stories/{SLUG}/film.py in the same structure as the cruise film (the shot list timed to the words,
puppet hero locked: never redesign him; props in the shared libraries; selective SFX, no footsteps; beds + music;
pop captions; overlay last at 8.0 s: `--start 8.0`, never over the opening hook). Follow CREATIVE_GUIDE.md section 0
"Entertainment, not a presentation": the most extraordinary event in the first 2 s, constant visual development, the
hero reacting physically, no static diagrams, no repeated closing scenes. Reuse existing props and add new ones to the shared libraries only by
additions. Apply the 12 permanent improvements a little further than the cruise episode.

Work loop (keep within the time):
1. Find plate landmarks with a grid sheet; render stills (--still) of every shot; look at them; fix.
2. When a stage starts, report it: `python3 channel2/studio/cli.py progress {EP} assembly` before the full render.
3. Full render: python3 channel2/stories/{SLUG}/film.py VOICE_DIR OUT_DIR  (about 15-20 min here).
4. Review sheet (one frame per 0.5 s) - read it; fix the weakest shots; re-render only their frames (--frames,
   then --keep). Maximum two fix rounds.
5. Compress: ffmpeg -crf 26 -preset slow -c:a copy -movflags +faststart -> {OUT}/video.mp4 (must be < 48 MB),
   and copy the sheet to {OUT}/sheet.png.
6. Write {OUT}/meta.json: {"title": "<YouTube title, <= 70 chars, no clickbait lies>", "description": "<2-4
   sentences + the sources as plain URLs>", "hashtags": ["#shorts", ...4-6], "sources": [{"claim":"","url":""}],
   "issues": "<honest known issues, or empty>"}.
Never upload anything, never publish, never spend money, never change the approved narration. Reply DONE at the end.
