# Episode 001 "You Found a Door That Shouldn't Exist": failure analysis (2026-12-06)

Episode 001 is preserved as a development experiment, with every asset kept:
- the script and storyboard;
- keyframes (`keyframes/`);
- the cut list (`final_cut.json`) and assembler (`assemble_ep.py`);
- clips in the c2-anim-bench artifacts (runs 47695823348 and 47704518511, kept 30 days).

It is **not** our creative standard and will not be regenerated.

GPU spend: keyframes $0.140 + clip run 1 $0.304 + clip run 2 $0.382 = **$0.826** (approved maximum $2.00), plus
ElevenLabs credits for the auditions and the narration. Assembly was stopped by the user before delivery.

## Internal score (by the new rubric, CREATIVE_GUIDE.md section 12): ~60/100

| criterion | score | why |
|---|---|---|
| concept | 10/15 | "a door to your own future bedroom" is intriguing. The middle is a list of clues, not events |
| hook | 8/15 | frame 0 = Kit **walking** towards a door that already sits inside a tree arch (it doesn't look impossible) |
| continuous interest | 10/20 | 11–28 s is one grey room and five "look at an object" beats |
| visual clarity | 10/15 | the forest and the door vanishing read well. "No walls, no house" and "the wood is warm" are narration-only |
| entertainment | 8/15 | suspense only. Kit never smiles, jokes or wins |
| ending | 5/10 | a cliffhanger that answers nothing. Strong sting, but the viewer is not rewarded |
| art | 5/5 | consistent, rich, attractive |
| narration and sound | 4/5 | good voice and sound design; the narration carried information the pictures lacked |

## Where it became boring (second by second)

| time | what the viewer sees | problem |
|---|---|---|
| 0–2.4 s | Kit walks up to a door | a walking opening (now banned). The impossibility isn't visible: the door sits in a tree arch, so it looks like a fairy-tale entrance, not "a door with no house" |
| 2.4–5.3 s | Kit stands at the door, barely moving (2.9 s) | **passive**; "No walls. No house." is never shown (he never walks around it) |
| 5.3–7.8 s | a hand on wood (2.5 s) | "warm" is invisible; low value for 2.5 s |
| 7.8–11.4 s | the door opens with light; Kit in the doorway | good: the strongest reveal |
| 11.4–25.9 s | boot in dust → finger in dust → calendar → photo → compass | 14.5 s of **inspection** in one grey-blue room. Each beat is "Kit looks at an old thing". No action, no danger, no humour. The narration does the work |
| 25.9–28.5 s | Kit stands, head turns | "footsteps" is invisible; Kit is passive |
| 28.5–31.3 s | runs → the door is gone, he hits the wall | good: action and consequence |
| 31.3–39.4 s | hands on wall, back to camera, terrified close-up, Older Kit in a dark doorway | a strong mood, but dark. Older Kit is small and murky. The cut to black leaves the question open |

## Where the visuals failed to communicate

- "No walls. No house." (never shown: needs a walk-around or a top view).
- "The wood is warm." (invisible).
- "Twenty years of dust" (implied, not dramatised).
- "Footsteps. Downstairs." (no visual).
- "Someone calls your name" (no visual).
- Why the door exists, and what Older Kit fears (never shown or answered).

## Where the shots lasted too long

d2 (2.9 s), d3 (2.5 s), d9 (2.6 s), d10/d10b (4.7 s on the photo and compass), d11 (2.6 s), d16 (3.5 s). These
lengths were set by the narration and by Wan's fixed ~3 s clip length, not by what each moment needed.

## Where Kit was passive

He opens one door and runs to one wall. Everything else is walking, standing, looking and holding. He makes no
decision that changes the outcome, and nothing he does causes a consequence.

## Where technical priorities overrode entertainment

- Weeks went into rigs, generation settings, start/end-frame conditioning, QC thresholds, GPU benchmarks and pod
  spending controls before a single story was tested on a viewer.
- Every shot became a 3-second AI clip by default, so pacing followed the tool.
- Success was measured by "no QC defects" and "identity consistent", not by "would I keep watching".
- The storyboard was judged complete when each shot had keyframes, not when it was entertaining.
- No animatic was reviewed for entertainment before money was spent.

## Where we diverged from the references (see `../../references/REFERENCE_ANALYSIS.md`)

- Tone: serious and dark versus playful.
- Kit's realistic proportions and mild faces versus big cartoon faces.
- 3 locations versus about 12.
- One slow action per shot versus a new picture every ~1.5 s.
- No sound words, signs or counters versus graphic storytelling.
- No humour; no progression or wins.

## Keep (useful systems and assets)

- **Kit:** `character/master_ref.png` plus the keyframes as identity references.
- **Image tools:** the FLUX.2 klein edit pipeline (~16 s per image, cents per batch).
- **Paid-run workflows:** `c2-gpu-bench.yml`, `c2-anim-bench.yml` (one-time approval files, ceilings, reaper,
  watchdog).
- **Clip generation:** Wan 2.2 I2V for the rare shots that need real motion (GENERATION_NOTES.md).
- **Voice:** Brian (`narrator.json`), studio-voice/studio-audition with the c2 options.
- **Captions and audio:** pop captions, `sound.py` (new door/room SFX), `music.py` (new "mystery" mood).
- **Assembly:** composited lettering (ASS), `assemble_ep.py` (per-shot speed/grade, reaction re-use, captions clipped
  at the cut).
- **Delivery and QC:** c2-notify Telegram delivery, cost tracking, `qc/qc_clips.py` as a defect detector.

## Change (production decisions)

1. A concept competition and a written answer to the 10 questions before any script.
2. Storyboards list a **technique** per shot (still, pose swap, move, overlay, clip). Clips are the exception.
3. A **free animatic** and a creative score ≥ 85 before any paid generation.
4. The hook shows the premise at frame 0. Endings answer the central question.
5. Kit acts, decides and wins with a visible trick. Big expressions; humour in most episodes.
6. Bright, varied palettes. At least 4–5 distinct places or set-ups per episode.
7. Signs, counters, thought bubbles and sound words as composited graphics.
8. Technical QC reports defects; the second-by-second viewer audit decides.
