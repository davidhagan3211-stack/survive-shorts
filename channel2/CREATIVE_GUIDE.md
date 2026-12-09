# Channel 2 master creative guide: entertainment-first storytelling (user directive, 2026-12-06, permanent)

This guide governs every Channel 2 production from now on. It merges the user's Master Creative Directive with what
we learned from both creative references (`references/REFERENCE_ANALYSIS.md`) and from Episode 001's failure
(`stories/door/FAILURE_ANALYSIS.md`).

Earlier specifications are kept as history and are not deleted: `ART_DIRECTION.md`, `CREATIVE_REVIEW.md`,
`PHASE_A.md`, `PHASE_B_PLAN.md`, `PRODUCTION_PIPELINE.md`. Where they conflict with this guide, this guide wins.

**Priority order: story first, entertainment second, visual execution third, technical complexity last.**
We do not sell animation quality. We sell an experience worth finishing. The story is the product; animation is
one tool for delivering it.

## 0. Permanent production requirements (user, 2026-12-07; these override anything below)

- **Format:** complete, narrated, entertaining what-if stories in the style of the references (Oddball Films / R2 + R1). Never silent technical demos.
- **Method:** the controllable 2D cut-out hero (`channel2/puppet/`) acting inside illustrated sets with interactive props drawn in code. Never the slideshow of separate AI pictures with zooms.
- **Order:** premise -> narration script -> one narrator take -> visuals built around the natural narration. The pictures follow the voice, never the reverse.
- **Narrator:** ElevenLabs voice `mUfWEBhcigm8YlCDbmGP` "Joey" (`channel2/narrator.json`, user pick 2026-12-07; Brian and Alex retired) at **0.90x** speed, **135-150 wpm** over the whole take, pauses included. Natural emphasis, emotional variation and pauses; a confident person telling a fascinating story. Never rushed. Never tighten away natural pauses, never speed the voice up to fit pictures.
- **Length:** about 60 s, about 120-140 words. Shorten the script rather than cram it. Give discoveries, jokes and reactions time to register.
- **Story:** the premise lands in the first seconds, through narration and picture together. Every action has a clear purpose and consequence, in a logical cause-and-effect chain. Curiosity, humour, excitement and real progression. The viewer always knows what is happening, why, and wants to know what happens next.
- **Not substitutes for content:** random accidents, exaggerated expressions and sound words.
- **Picture and words:** each sentence's visual lands on the words that describe it.
- **Environments:** physically interactive and logically consistent. The hero belongs in the set: shared light and grade, contact shadows, objects in front of and behind him.
- **Sound:** subtle music under the voice; a few selective, satisfying sound effects on moments that matter. **No repetitive footsteps**, no constant effects.
- **Money:** no paid expenditure without the user's approval.
- **Baseline and incremental improvement (user, 2026-12-07):** the plane-window v2 video is the production baseline (user score about 7/10). Every next video is a little better than the last, not a rebuild: read `channel2/BASELINE.md` (the review, the 12-point focus list, the score log) before writing any episode, and check the list before delivery.
- **Like + subscribe overlay (user, 2026-12-07, every video):** the last assembly step runs `channel2/overlay/subscribe.py IN OUT --start 8.0` (moved from 1.0 s, user 2026-12-09: never over the opening hook). A small animated overlay near the top, inside the Shorts safe area (strip y 210-510 of 1920, centred): it pops in after the hook (about 8-16 s), in a quiet gap between beats, never over a reveal, a payoff, a key number or a name badge (user 2026-12-09), a cursor clicks the like button (turns blue), then SUBSCRIBE (turns into a dark SUBSCRIBED with a tick), and it slides away about 3 s later. Two quiet clicks only. **Never a spoken call to action**, never full screen, never pause the story; the narration, animation and captions run normally underneath. Pure code, no generation cost. Look modelled on the user's reference (`Storytelling_Reference.mov`, 0-1.6 s). If the opening has something vital in that strip, move it with `--y` rather than dropping the overlay.
- **Entertainment, not a presentation (user, 2026-12-09, every future episode; from the -89 °C ep37 review).** That
  review was a PREDICTED retention score (6/10 from sampled frames), not measured viewer behaviour: treat each point as
  a hypothesis that real YouTube analytics must confirm (BASELINE.md, "Hypotheses under test").
  1. Open on the most extraordinary visual event of the story in the first 2 s (e.g. boiling water thrown into the air
     turning to an ice cloud), then explain why. Never open on the hero standing beside an object or a reading.
  2. The like + subscribe overlay never covers the opening hook: it starts at about 8 s (below).
  3. The hero has a clear objective from the first seconds (e.g. reach the warm shelter) and a reason to care.
  4. Facts arrive through the hero's experience: each new fact creates the next obstacle. No documentary-style
     geography, no static maps or diagrams held on screen, no prolonged explanations.
  5. A meaningful visual development every few seconds; physical comedy, facial expressions, interaction with the
     environment and escalating consequences.
  6. End on a genuinely surprising fact or comedic payoff. No repetitive closing scenes (never two similar indoor
     scenes in a row at the end).
  Facts stay verified; the hero, narrator, visual style, method, infrastructure and two public uploads a day don't change.
- **Approved production baseline (user, 2026-12-07, later): the plane-window v2 AND cruise-overboard videos.** The user publishes the cruise video personally: never regenerate, modify or re-upload it. We are now in regular production.
- **Permanent incremental improvements (user, 2026-12-07, every future episode, a little more each time; never a rebuild of the system):**
  1. No visible rectangular background seams or compositing edges (feather or mask every inserted layer, no hard-edged boxes).
  2. Character integration: contact shadows, shared light direction and grade, rim light from practicals, interaction with the set (water lines, occlusion, objects in front of him).
  3. More facial expressiveness and entertaining body language.
  4. Varied, purposeful camera angles; never the same composition twice in a row; no unnecessary static shots.
  5. Consistent artistic quality across characters, vehicles, objects and environments (props drawn to the plates' level of detail).
  6. Environmental activity where it fits (background characters, moving water/lights/weather).
  7. Scientific explanations shown inside the scene, never as presentation slides.
  8. A stronger opening hook and final payoff each time; meaningful story progression across the whole minute.
  9. Natural narration with pauses (Joey, 135-150 wpm); no rushed speech; no repetitive footsteps.
  10. The like + subscribe overlay at ~8 s (after the hook, user 2026-12-09), no spoken CTA.
  11. Every factual claim verified against reliable sources, listed in the episode's SCRIPT_STORYBOARD.md and in the delivery message.
  12. About 60 s.
  Preserve the approved hero, narrator (Joey), visual identity, production method (`channel2/stories/<ep>/film.py` per episode on the shared puppet/sea/plane prop libraries + free plates) and storytelling approach. Never return to slideshows, expensive full-animation generation or generic fully automated creative production.
- **Telegram content studio, fully automatic (user, 2026-12-07, later; replaces the earlier approval rule):** Minute Mayhem runs by itself, two videos a day (ideas 09:00 and 14:00 UK, public 12:00 and 19:00; a late video goes up when ready). The user replies 1-5 / new / skip / own idea, or the top-rated idea is made after 60 minutes. Research, script, production (this exact method, unchanged) and a public upload follow automatically within the monthly limits (10,000 ElevenLabs credits, $0 cash; never raised by the bot). The user explicitly authorised automatic public publishing of routine videos, but only after the quality gate (`channel2/studio/gate.py`: technical checks + an independent fact and creative review, score >= 75) passes; a failing video gets one picture-only correction, then waits for the user. Never mock videos, test cards or unfinished work. Quality before quantity: a slot without enough credits or a passing video is skipped, never filled with a weaker video. README in `channel2/studio/`.

## 1. What every video must do

- One-minute stories (section 3).
- Make the viewer feel several of these:
  - curiosity, excitement, suspense or surprise;
  - amusement, anticipation or wonder;
  - concern for the hero;
  - satisfaction at the end.
- Keep a live question in the viewer's head at every moment, such as:
  - What happens next?
  - How is that possible?
  - How will he get out?
- When nobody wants the next sentence, we have lost them.
- Every second earns its place.

## 2. Story selection gate (before anything is generated)

Pitch at least 5 to 10 concepts, compare them critically, and develop only the strongest. Every concept answers
all of these in writing:
1. What makes it immediately interesting?
2. Why would someone stop scrolling?
3. What question does the viewer want answered?
4. What is unusual?
5. What actually happens, beat by beat?
6. How does it develop?
7. What surprises?
8. What is the payoff?
9. Is it still entertaining with simple illustrations?
10. Would someone really watch to the end?

Rules:
- Reject weak concepts before spending money.
- No cosmetic remakes of earlier stories.
- Vary the category from episode to episode (list in section 10) and the tone (funny, adventurous, wondrous,
  unsettling, moving).
- Not every episode is dark.
- Fiction is clearly fiction. Factual or historical content must be accurate and labelled as fact.

## 3. Runtime and story architecture (60-second standard, user 2026-12-07, permanent)

**Every Channel 2 video:**
- ideal runtime **60 s**; acceptable **55–70 s** (user, 2026-12-07: anything below 70 s is fine);
- **140–175 words** of narration, leaving room for SFX, reactions and dramatic pauses;
- **30–45 meaningful visual beats**;
- continuous progression for the whole minute; a complete, satisfying story with a strong ending.

**More story, not slower storytelling.**
- Never stretch a shorter story. A minute needs more events:
  - extra situations and unexpected consequences;
  - clever problem-solving, visual humour and new developments.
- Every few seconds the viewer gets a new reason to keep watching. Curiosity runs the whole minute, not just the
  hook and the twist.
- Use as many illustrations as the story needs. Limited animation is fine; limited storytelling is not.
- Never reduce artistic detail, environmental variety or expressiveness to save time.

**The ideal 60-second shape** (a guide, not a rigid template):

| time | part | job |
|---|---|---|
| 0–3 s | irresistible hook | the extraordinary situation, at once |
| 3–12 s | discovery | establish the situation through entertaining actions |
| 12–30 s | adventure and progression | new places, discoveries, humour, consequences |
| 30–45 s | escalation | rising danger, complications, suspense |
| 45–55 s | climax and resolution | a satisfying outcome that answers the central question |
| 55–60 s | final surprise | a memorable reveal, joke or twist |

Timing: estimate at the approved narrator's real pace (Episode 001: 98 words in 35.7 s tightened, ~0.36 s a word)
with `studio/director/est_words.py` or the same arithmetic. Re-time from the actual take.

### Story architecture (flexible)

- **Hook.** An unusual situation in the very first frame and words.
- **Development.** The hero decides and acts.
- **Escalation.** Complications, discoveries, consequences, each bigger than the last.
- **Payoff.** The central question is answered, or a satisfying, surprising truth arrives.
- **Button.** Optional: a last small joke or sting after the payoff (a "rule of three" gag, a callback).

Rules:
- Structures may vary: progression (survival / building), escalating experiments, a rule discovered and then
  exploited, a mystery solved.
- **Endings must reward.** No unresolved cliffhanger just to seem deep (Episode 001's ending is the example not to
  repeat). A twist is fine only after the main question is answered.
- The hero wins through a **clever, visible trick** whenever the story allows. The trick is set up earlier: plant it
  and pay it off.

## 4. Opening (the first 2 seconds)

- Frame 0 shows the unusual thing already happening. The first spoken sentence states the premise in plain words,
  e.g. "Every time you sneeze, you teleport."
- Never open with:
  - logos or channel intros;
  - establishing scenery;
  - walking;
  - a character waiting for the narration.
- Start as late as possible in the event.
- Starting in the middle of the action, then jumping back, is allowed: reference 1 opens on its payoff image.

## 5. Retention: meaningful progression

- Something meaningful changes **about every 1–3 s**:
  - new information, a new action or a consequence;
  - an obstacle, an environment change or a reaction;
  - progress, or an answer that opens a new question.
- Fast cutting is not progress. A long shot is right when it builds suspense or helps understanding.
- **Answer questions as you go** (each answer opens the next question). Don't hoard everything for the last second.
- Use **patterns**: a repeated mechanic (sneeze → poof → new place; doors open → new world) teaches the viewer the
  rule in 3 s. Then each repeat only needs one new detail, and breaking the pattern becomes the surprise.

## 6. Visual storytelling

- **Mute test before every approval.** Without sound the viewer can tell:
  - who the hero is and what is happening;
  - what he wants and what he does;
  - what changes and how it ends.
- The picture shows the action. The narration adds meaning, humour and the information pictures can't carry.
  - Never: "the hero builds a shelter" over a shot of him standing by trees.
  - Instead: gather → tie → cover → shelter as the rain starts (four poses are enough).
- Density: every shot has a purpose (task, interaction, discovery, reaction, cause → effect, before/after).
- Delete any shot that only re-shows known information.
- Signs, counters and diagrams carry information instantly. They are composited text, never AI lettering. Examples:
  - a "DAY 3" badge;
  - a thought bubble showing where he is thinking of going;
  - a map with a dotted path.
- **Comic sound words** ("POOF!", "DING!", "SPLAT!") and **impact frames** are allowed. Keep them to 1 or 2 per beat.

## 7. Limited animation: pick the cheapest technique that fully tells the moment

| technique | use it for | cost |
|---|---|---|
| still illustration (one pose) | reveals, scale, a situation that reads at once | 1 keyframe (~$0.001) |
| pose-to-pose swap (2–4 stills, same set) | actions in stages: dig → find → lift | 1 keyframe each |
| push-in / pull-back / pan / parallax (free, composited) | reveal what is outside the frame, build tension, scale | free |
| expression change (same framing, new face) | reactions and comic timing | 1 keyframe |
| reaction cut | the consequence of every reveal | 1 keyframe |
| impact frame (flash, speed lines, shake ≤ 4 frames) | sneezes, hits, landings | free |
| particles / overlays (smoke, snow, sparkles, sound words) | life, weather, comedy | free |
| counters, maps, thought bubbles, signs | time jumps, rules, plans | free |
| montage or time-lapse (3–6 quick stills) | progress, repetition | 1 keyframe per still |
| image-to-video (Wan) | only where real motion changes the experience: falling, escaping, breaking, transforming, a physical reveal | ~$0.02/clip and 5 min of GPU |

- Shot length follows its purpose: 0.5 s, 1 s, 3 s or longer.
- Video clips are the exception, not the default. Plan ≤ 25 % of screen time as AI video unless the story needs more.

## 8. The hero (identity locked 2026-12-07, performance free)

- **Identity:** the user's sheet, `character/hero/HERO_LOCKED.md` (it replaces Kit, now retired). Never redesign him.
- **His exaggerated cartoon faces are the point.** Big eyes and mouth, readable at phone size; name the emotion and
  its physical cues in prompts, never "subtle". Deadpan looks to camera for comedy.
- He **decides and acts**: his actions cause consequences. He is never a tourist walking between pictures.
- Secondary characters, animals and creatures are welcome when they improve the story. Keep them simple and
  readable.

## 9. Look, camera, captions, sound

- **Visual direction (user, 2026-12-07): the expressive cartoon hero inside the rich, atmospheric environments of
  the original reference (R1), told with the second reference's (R2) visual storytelling.**
  - Environments like R1: painted, layered (dark foreground framing, detailed middle, hazy distance), one strong
    light source, muted natural palette, lived-in details; the weather and time of day tell the story.
  - **The hero belongs in the place:** lit by its light, casting shadows, touching things, often small in a wide
    shot. Never a centred portrait in front of a backdrop.
  - **Continuity:** each location is painted once as a plate; every shot there is an edit of that plate
    (`artgen` refs: plate + hero), so the place stays the same and changes only when the story changes it.
  - Varied shot sizes from R1 (wide with a small figure, medium with hands on objects, extreme close-up face),
    R2-style moves along one set, cause -> effect -> reaction, consequences spreading to other people.
  - A fast image change is not storytelling: every new shot shows a new event.

- **Look.** Illustrated cartoon with:
  - rich colour and expressive faces;
  - detailed but readable environments;
  - clear silhouettes and distinct locations;
  - warm/cool variety across the episode.
- Never:
  - darkness that hides the subject;
  - photorealism or generic AI fantasy;
  - repeated poses or empty faces.
- **Camera by purpose:**
  - wide = situation and scale; medium = action; close = information; reaction = consequence;
  - POV = immersion; overhead = geography and progress; extreme close = the extraordinary detail.
  - Never the same medium "the hero standing and looking" twice in a row.
  - A repeated composition is allowed only as a deliberate pattern (the elevator doors).
- **Captions.** Readable pop captions in the safe area, one emphasis colour. The art stays the star.
- **Narration:**
  - a person telling an amazing story, conversational;
  - mixed sentence lengths, no stock dramatic phrases, no repeating what the picture shows;
  - second person when it puts the viewer inside, otherwise whatever fits.
  - Voice: the approved Channel 2 narrator (`narrator.json`), no new voice services.
- **Sound:**
  - a soundscape per story (not one suspense bed for everything);
  - object sounds on visible events, comedic timing, deliberate silence.
  - Original or licensed only (`studio/director/sound.py`, `music.py`).

## 10. Categories (rotate them)

survival, impossible situations, strange discoveries, journeys, hidden places, historical adventures (factual and
labelled), unexplained phenomena, experiments, transformations, extreme environments, what-ifs, clever
problem-solving, time travel, lost civilisations, creatures, humorous adventures, extraordinary human experiences.

## 11. Production order (each step a gate; paid steps need the user's approval)

1. **Concepts.** 5–10 concepts answering section 2, each with enough events for a full minute. Score them, pick and justify. Free.
2. **Script.** 140–175 words for 55–70 s (section 3), read aloud at the narrator's pace. Every line makes you want the next one. Free.
3. **Storyboard.** 30–45 beats. Every shot lists:
   - time and narration;
   - visible action and the **new information** it adds;
   - emotional purpose, the hero's expression, environment, camera, SFX;
   - assets and **technique** (section 7);
   - why the shot is necessary and what it adds to viewer interest.
   - Remove every shot that adds nothing. Free.
4. **Animatic (free).** Placeholder frames (CPU artgen, sketches or existing keyframes), estimated narration
   timing (`studio/director/est_words.py`), sound words, basic moves and the full cut.
   - If the animatic is boring, confusing or flat: fix the story, shots and script. **No paid generation from a
     failing animatic.**
5. **Creative score + viewer-interest audit** (section 12) on the animatic, with a target of 85/100. Then send the
   animatic to the user for approval.
6. **Paid assets** (approved budget only): hero keyframes (FLUX.2 klein edits), then the narration take
   (ElevenLabs), then the few video clips the storyboard reserves.
7. **Assembly.** Free: stills + moves + clips, captions, SFX and music.
8. **Second audit on the real cut** (score + second-by-second audit + mute test).
   - Technical QC (`qc/qc_clips.py`) checks defects only. It never decides whether something is good.
9. Deliver to Telegram with the actual cost, time and an honest assessment. Automatic publishing only through the studio's quality gate (section 0, Telegram content studio).

## 12. Creative quality control (internal judgement, not a prediction)

| criterion | points |
|---|---|
| story concept | 15 |
| opening hook | 15 |
| continuous viewer interest | 20 |
| visual storytelling and clarity | 15 |
| entertainment and emotional engagement | 15 |
| ending and payoff | 10 |
| artwork and brand identity | 5 |
| narration and sound design | 5 |

- The target is 85. A weak concept, hook or interest score can't be bought back with artwork.
- Name the exact seconds where interest may drop.
- Never present an internal score as an audience metric or a viral prediction.
- **Second-by-second viewer-interest audit.** For every second, ask:
  - What is happening, and why should the viewer care?
  - What do they want to know next?
  - Has this shot already delivered its information? Could it be shorter?
  - Could it show a more interesting action?
  - Is it repetitive? Is the hero passive?
  - Is the narration doing work the picture should do?
  - Does the ending reward the viewer?
- Cut, shorten or replace whatever fails. The runtime target is **60 s (55–70 s)**, section 3. Fill it with more
  story, never padding. A beat that fails the audit is replaced by a better event, not by a longer shot.

## 13. Efficiency and safety (unchanged)

- Reuse what works: the hero's assets, FLUX.2 klein keyframes, the RunPod workflows and their spending controls, voice,
  captions, sound/music, assembly, Telegram, cost tracking, technical QC, channel isolation.
- Spend on video only where motion improves the experience. Never cut a genuinely entertaining sequence just to
  save cents.
- Never:
  - purchases, subscriptions or budget increases;
  - persistent GPU instances;
  - unapproved paid runs;
  - automatic publishing, or merges outside the development branch.
- Report estimated and actual cost honestly.

## 14. Learning from real viewers (after publication)

- Read the data:
  - viewed vs swiped away, retention curve, average view duration and percentage viewed;
  - completion, rewatches, engagement, subscriber conversion, comments;
  - performance per category.
- Treat internal scores as hypotheses. No big decision from one video.
- Record findings in `LEARNINGS.md` (created with the first published episode).
