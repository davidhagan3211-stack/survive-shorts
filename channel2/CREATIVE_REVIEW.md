# Creative direction review (2026-12-06): where Channel 2 drifted from the reference, and the correction

> **Historical (2026-12-06):** the master creative guide is now `CREATIVE_GUIDE.md` (entertainment-first). This file is kept as a record; where it conflicts, the guide wins.


Asked by the user before Episode 001's final assembly. Sources compared:
- the user's reference video, read at 1 frame/s and 2 frames/s;
- the 18 reference stills;
- the original spec ("simple expressive character + beautiful detailed scenery", `ART_DIRECTION.md`);
- every take of Episode 001 run 1.

The reference media stays out of this public repo. It is described here in words only: we learn its techniques and
copy none of its character, artwork or stories.

## 1. What the reference actually does (measured, not remembered)

| | reference | Episode 001 (run 1) |
|---|---|---|
| new image | every **~1.5 s**; often a new pose or expression inside the same shot every 0.5–1 s | a new shot every ~2.2 s; inside a shot, one slow action |
| locations | ~12 different places in 27 s (beach, jungle, stream, fruit bushes, cliff top, night forest, shelter, campfire) | 3 (forest door, bedroom, landing) |
| character | small body, huge round head and eyes, simple face. The **expression is the joke**: smug, shocked, disgusted, proud, terrified, close up | realistic teen proportions, small eyes in the frame. Expressions are correct but **mild**: concerned, frowning, staring |
| face size | about half of all shots are big face close-ups filling a third or more of the frame | few close-ups; mostly medium-wide, the face ~5 % of the frame |
| activity | always **doing** something with his hands: catching fish, picking fruit, drinking, blowing on a fire, carrying branches, building, fishing | mostly standing, walking, looking; good hand work in inserts (door, dust, calendar, photo, compass) |
| colour | saturated, varied: golden firelight, emerald jungle, turquoise water, sunset orange, moonlit blue; every shot has a warm/cool contrast | a strong golden forest, then a long run of **grey-blue dusty bedroom** (11–30 s): story-motivated, but it is 20 s of one muted palette |
| environment life | water flowing, smoke, sparks, sun shafts, birds, plants in the foreground | good: dust puffs, light through the door, the door vanishing. Rarely ambient life in the background |
| tone | playful survival story: small wins, small failures, a joke in the face every few seconds | serious suspense the whole way; no lighter beat |
| narration and captions | "you" second person, chatty, progress-driven; captions show a few words with one highlighted word | the same second-person "you" and pop captions (the yellow word), so this part matches |
| structure | a **progression**: each beat is a visible new achievement or problem | a **mystery**: each beat is a new clue; strong twist ending |

What matters most: the reference is not more *animated* than us. Its frames are mostly near-still illustrations.
It feels alive because it changes something every second (pose, expression, place, activity) and because its
character's face is big, simple and exaggerated. We spent our effort on smooth, physically correct motion inside
fewer, longer shots, so the result reads as "beautiful and serious".

## 2. Where we drifted, criterion by criterion

1. **Character proportions and cartoon personality: drifted (locked, not changeable now).** The reference look is a
   deliberately simple big-head cartoon. Kit was approved as a more realistic painted teen (`ART_DIRECTION.md`
   2026-12-05: "natural shapes, organic outlines, detailed shading"). That was a conscious choice and Kit stays
   locked. But it means personality must now come from **acting and framing**, not from the design.
2. **Facial expressiveness: drifted.** Our prompts asked for "subtle", "natural" and "suspicious" faces, and the
   model obliges. Kit's face is often small in frame. d5's discovery reaction was the one push for a big emotion,
   and it came out as an odd spin rather than a funny or strong face.
3. **Body language and exaggerated reactions: partly drifted.**
   - Good: d7's "what?" hands, d13 slapping the wall, d12's flinch.
   - Missing: big silhouettes such as a jump back, a double take, hands on the head, or a slow terrified backing away.
4. **Colour saturation and variety: drifted in the middle third.** The forest is rich. The bedroom is dusty
   blue-grey for 20 s. Motivated by the story, but it needs warm accents: a lamp, a sunbeam through the window, the
   orange hoodie.
5. **Meaningful movement within scenes: close to target.** Every shot has a physical action (the house rule we set
   in Phase B). This is our strength; keep it.
6. **Environmental animation: OK, could be richer.** Dust, light and the door work. Missing: something alive in
   the background, such as birds and leaves in the forest, a curtain moving or a moth by the window in the bedroom.
7. **Storytelling style: different on purpose, but heavier.** The reference is a cosy progression. We are a mystery
   with a twist, which is fine for this channel, but we never let the viewer smile.
8. **Entertainment value: hook and twist strong; middle slow.** 0–9 s pulls you in. 11–26 s is a sequence of
   "look at an object" beats in one grey room. 26–39 s escalates well.
9. **Interaction with surroundings: good in inserts, weak in wides.** In the wide shots Kit stands *in* the room
   rather than *using* it.
10. **Overall charm: the weakest point.** Kit is handsome and consistent but not yet *funny* or *memorable*. Viewers
    remember characters through repeatable mannerisms and faces. Kit has none yet.

## 3. Episode 001: improvements made from existing footage (no new generation)

- **Reaction cut on the time twist.**
  - Before: the calendar shot simply ended.
  - Now: wipe → "JUNE 2046" (composited) → a cut back to Kit's bewildered "what?" hands (the tail of d7), landing on
    "twenty years from now".
  - The year now gets a visible reaction (mute test) and the middle gains a character beat.
  - The year is on screen 16.3–17.5 s.
- **Mild colour lift**: +12 % saturation, +3 % contrast on every shot (`final_cut.json` "grade"). It warms the
  hoodie and the lamp light in the grey bedroom without changing the approved look.
- **Discovery reaction (d5)**: run 2 has two alternative takes (t2, t3). The less exaggerated one replaces t1's spin,
  if either is better.
- **Assembly can now speed up a slow take** ("speed" per shot), so a slow head turn does not hold the pace down.
- d8 and d12 use only their usable first ~1.7 s and ~1.2 s.
- What cannot be fixed without new generation:
  - a big expressive close-up of Kit's face at the bedroom reveal and at "It's gone.";
  - a warm light source in the bedroom;
  - background life.
  - These are listed for the next episode, not bought now.

## 4. Correction for future episodes (proposed; Kit's design unchanged)

1. **Face first.** At least one big face close-up per ~5 s, and every reveal gets a **reaction close-up** (face fills
   ≥ 30 % of the frame).
   - Prompt big, readable emotions by name, with physical cues: "eyes wide open, eyebrows high, mouth open in an O,
     hands on cheeks".
   - Never "subtle". Fear, surprise, disgust, pride and smugness are all allowed to be cartoonish.
   - Generate faces as start-only clips. They are what Wan does best (GENERATION_NOTES).
2. **Faster rhythm, more images.** Target a new shot or a new pose every 1.2–1.8 s.
   - Use more, shorter clips (2 s takes are cheaper than 3 s) and cut on the action peak.
   - Use **pose-change cuts** within one setting: the same framing, a new expression.
   - This is cheaper than motion: one 16-second FLUX keyframe per pose.
3. **More places per story.** 5–8 locations in 30–40 s. Stories should travel (forest → river → cave → village).
   Even a single-room mystery should show 3–4 distinct corners of the room, each with its own light colour.
4. **Hands always busy.** Each beat names the object Kit uses: opens, drops, throws, catches, eats, lights, climbs.
   Wide shots need an action too.
5. **Colour script per episode.** Plan each beat's dominant colour in the storyboard (warm/cool alternation, at least
   one saturated accent in every frame). Dark or grey sets get a motivated warm light (lamp, fire, sunbeam).
6. **One light beat per episode.** A small joke, an awkward moment or a smug face, even in a scary story. It
   resets attention and builds Kit's personality.
7. **Kit's signature mannerisms** (acting, not redesign), repeated across episodes:
   - the hair tuft that reacts (droops when sad, springs up when shocked);
   - the compass he checks when nervous;
   - a sceptical one-eyebrow look at the camera before he does something stupid.
8. **Background life in every shot** (birds, leaves, insects, smoke, water, flickering light) in the keyframe prompt.
   Wan animates it for free.
9. **Story choice.** Prefer ideas from `stories/IDEAS.md` that move through many places and give Kit things to *do*
   (escape, explore, survive, build), with the mystery as the engine.
10. **Review gate (added to our QC).** Before assembly, ask:
    - Is Kit's face readable at phone size at least every 5 s?
    - Is there a new image every ~1.5 s?
    - Is there a smile beat?
    - Does the colour vary?
    - Technical QC passing is necessary, not sufficient.

None of this needs new infrastructure. It changes how we write storyboards and keyframe prompts. Episode 002
pre-production would apply it, for the user's approval first.
