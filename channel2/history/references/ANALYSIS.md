# Reference study: Historically (@HeyHistorically), 2 Shorts (user screen recordings, 2026-12-09)

Sources: the user's iPhone screen recordings (not committed). hist_ref01 = "The year 69 AD was... rough" (22.3 s
recorded, a part of the Short). hist_ref02 = the channel's Shorts page, then "Why the French hate potatoes" (the
Short itself runs from 6.7 s; the first 6.6 s are silent page scrolling, so its first 7 measured "cuts" are the
scroll, not the edit). Measured with `studio/references/analyse.py` (measured.md in each folder); the rest is
what the frames show. Not available here: a transcript (the speech model's host is blocked), voice character and
music (need listening). Nothing here is copied into our work: techniques only.

## Channel facts (visible on the page)
1.69M subscribers, 86 videos, Shorts at roughly 1M-22M views each. Description: "[No AI] Condensed Dramatized
History Videos About Bizarre Events... in a Dutch pronunciation". Banner: a line-up of the recurring cast.

## Measured
| | ref01 (69 AD) | ref02 (potatoes, from 6.7 s) |
|---|---|---|
| shots | 3 in 22 s (cuts at 8.6, 16.0 s): long shots, the motion is inside them | cuts at 8.7, 10.3, 13.6, 17.6 s: shots ~1.6-4 s |
| on-screen motion (mean luma change/s) | 6.4; near-static seconds 2 of 22 | 5-10 once the Short starts |
| pauses >= 0.25 s in the voice | 1 (at 0.0 s) | none after the start |
| loudness | -13.0 LUFS, range 2.0 LU | -12.6 LUFS, range 2.8 LU |
| narrator pitch (mixed track) | median 160 Hz, 16.6 semitones p10-p90 | median 151 Hz, 16.4 semitones |
| speech rate (ESTIMATE from the burned-in captions, ~45 words in 14 s) | - | ~190 wpm |

## Seen in the frames
- **Look:** hand-drawn, "[No AI]". Characters: plain white round heads, no nose, dot or heavy-lidded eyes, very
  expressive eyelids and brows (smug half-lids, angry slants, crying), big open mouths when shouting, moustaches and
  hair as shapes; simple bodies in period costume. Thick dark outlines. Backgrounds muted, brown/grey, textured and
  painterly; characters bright on top of them. Same cast style across all videos = a recognisable brand.
- **Maps:** flat coloured regions with thick black coastlines; tiny characters standing ON the map, sliding in from
  the edges; zooms from Europe to Italy; the map is a stage, not a diagram.
- **Hooks:** a bold claim in the first frame with a reaction close-up ("French people hate potatoes", a disgusted
  face and a steaming potato); or a huge date title card over the map ("69 AD (ROMAN EMPIRE)") with characters
  crowding in.
- **Comedy:** expressions do most of the work (the smug emperor, the deadpan man standing next to a burning one);
  game-UI gags (health hearts emptying for starvation, a pixel-art potato rising like an item pick-up); a red
  full-screen tint for an emotional beat; characters peeking in from the frame edge.
- **Captions:** 1-4 words, bold white capitals with a black outline, centred low; the key words in red.
- **Sound/voice:** continuous narration with almost no pauses (measured), loud and compressed mix (-13 LUFS).
- **Editing:** few hard cuts; the camera pushes, pans and zooms inside long shots while characters enter, react and
  leave. Fire and smoke animate constantly.

## What this means for us (see techniques in PLAN.md)
The style is simple to draw and works through expression, timing and gags, not rendering detail. That supports the
plan's code-drawn 2D engine. Our own identity must differ: our own character design (not white blob heads), our own
palette, captions and cast.
