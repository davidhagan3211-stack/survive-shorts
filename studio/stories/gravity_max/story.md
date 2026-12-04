# What If Gravity Disappeared for 5 Seconds?

Fictional hypothetical comedy. Exaggerated entertainment, **not** a scientific prediction (stated in the video
description). The five seconds are stretched with cinematic slow motion; an on-screen kitchen clock shows the seconds
ticking (08:14:00 -> 08:14:05), so the audience always knows how long is left.

## Hook (frame 1)
Max lifts a spoonful of cereal. The flakes don't land in his mouth: they keep rising.

## Plot (but / therefore)
1. 08:14:00, Tuesday breakfast. Gravity switches off. The cornflakes lift out of the bowl, then the milk rises as a
   wobbling blob, then the spoon slips out of his hand.
2. **But** Max isn't scared, he's thrilled: he thinks he has a superpower. **Therefore** he lets go of the table and
   tries to swim through the air.
3. **But** his kick hits the table, and the push sends him straight up into the ceiling (the table shoots the other
   way, chairs tumble). **Therefore** the joy turns to panic; he's pinned face down against the ceiling.
4. Through the window: the street has the same problem. A car, wheelie bins, a bike and the neighbour (flailing
   their arms) drift past.
5. The clock reads 08:14:04. Max remembers what goes up... **Therefore** he grabs the cushion floating past from the
   chair and wedges it under himself, bracing.
6. 08:14:05. Gravity returns. Everything drops at once: chairs, table, cereal box, the car outside, the bins.
   Max lands squarely on the cushion. Unhurt.
7. A proud grin. He even brushes his shoulder off.
8. **Twist:** the cereal bowl, glued to the ceiling by its milk since it floated up, lets go and lands upside down
   on his head. A pause. One last cornflake drops onto the upturned bowl. His face: total disbelief.

## Final narration (82 words; the voice is ElevenLabs, generated in Actions after the user approves)
```
At 8:14 on a Tuesday morning, gravity switched off.
Max noticed when his breakfast left without him.
Naturally, he assumed it was a superpower.
He tried swimming.
It went well, for about a second.
Outside, the whole street had the same problem.
Then Max remembered the one rule of physics he'd learned at school.
What goes up...
He needed something soft. Fast.
At 8:14 and five seconds, gravity came back.
So did everything else.
The cushion worked perfectly.
The cereal did not.
```

## Motivation and arc
- **Wants:** breakfast, then to enjoy his "superpower", then to survive the landing.
- **Emotion:** sleepy routine -> puzzled -> delighted -> cocky -> panic -> focus -> brace -> smug pride -> disbelief.
- **Personality on show:** overconfident (superpower), impulsive (swims at once), resourceful (the cushion),
  unlucky (the bowl).

## Quality gate: 88/100
- Hook: 14/15. A familiar moment breaks in frame 1.
- Originality: 7/10. Zero-g is a known premise; our angle is a superpower delusion plus a cushion plan.
- Plot: 13/15. A clear but/therefore chain, with a ticking clock.
- Visual storytelling: 20/20. Every line is a physical event.
- Emotion: 8/10.
- Entertainment: 13/15.
- Ending: 13/15. Visual punchline, then a pause.

## Required assets (new, saved to the library)
- **Environment `kitchen`:** floor, walls, ceiling and ceiling light; window with a street view; cupboards; fridge;
  oven with a digital clock (seven-segment, keyable); table; 2 chairs (one with a seat cushion).
- **Environment `street`** (exterior shot): road, pavement, house fronts, a car, 2 wheelie bins, a bicycle.
- **Props:** cereal bowl, cornflakes (instanced), milk blob, spoon, cereal box, milk carton, mug, cushion.
- **Characters:** Max, indoor outfit `max_home` (teal hoodie, grey trousers, dark shoes, bare hands; he keeps his
  navy watch cap on indoors because the hair under it was never designed; identity unchanged). The neighbour:
  Nina's rig in her default look, floating outside and flailing (built as a board "extra" riding a zero-g body).
- **Systems:**
  - zero-gravity simulator: per-object velocity and independent spin, collisions with the room and between objects,
    a gravity timeline (1 -> 0 -> 1), landing on surfaces with persistent rest positions;
  - floating character motion (Max leaves the ground, swims, pushes off, tumbles, gets pinned on the ceiling);
  - seven-segment clock;
  - objects attachable to Max's head (the bowl).

## Continuity
- The clock always shows the correct second.
- The table drifts away when he kicks it, and lands where it drifted.
- The spoon, flakes and milk stay airborne until the drop.
- The bowl is stuck to the ceiling from S2 until S13, then stays on his head to the end.
- The cushion: on the far chair, floats from 08:14:00, in his right hand from S8, under him from S9 to the end.
- His outfit is the same in every shot.
- Daylight never changes; the kitchen lights are on.

## Production sheet (deliverables per CREATIVE_DIRECTION.md section 8)
- **Storyboard / shot-by-shot instructions:** `spec.json` (22 beats; each with shot, actions, and the 10 story
  fields) -> compiled `studio/boards/gravity_max.json`. Animatic + validator: 0 FAIL.
- **Environments:** `kitchen` + street (`studio/sk/kitchen.py`). **Props:** bowl, spoon, 36 cornflakes, milk blob,
  cereal box, milk carton, mug, cushion, table, 2 chairs; outside a car, 2 bins, a bike.
- **Physical interactions:** spoon slips from his hand (impulse); his kick drives the table into the floor
  (impulse); his body shoves floating flakes aside (pushers); the cushion drifts into his hand (glide_to), then is
  wedged under him (attach to the pelvis); the room and the street crash when gravity returns (bounces, settling);
  the bowl drops from the ceiling onto his head on a ballistic arc (drop_to); the last flake lands on the bowl.
- **Caption timing:** from `words_est.json` (estimated; replaced by the real take's words.json after approval,
  then the spec recompiles unchanged because beats are timed to sentences).
- **SFX** (synthesised, `director/sound.py`): room tone, power-down whoosh at gravity off, clock ticks, swim
  whooshes, wooden bang and ceiling thump, crash by material (wood/metal/plastic/ceramic/card/soft), car alarm,
  hollow bowl clonk + splash, the tiny tick of the last cornflake, silence for the pause.
- **Low-res preview:** Actions run 47241141100 (pending QC). **QC assessment:** pending (PROJECT_STATE 2a,
  including the muted test). **Final MP4:** only after the user approves the preview and the voice take.

| # | time (s) | role | camera | what we see | sound |
|---|---|---|---|---|---|
| 0 | 0.00-1.48 | hook | medium az -40, push | medium: Max, half asleep in his hoodie, shovels cereal into his mouth at the kitchen table | crunching, spoon on china, a fridge hum |
| 1 | 1.48-2.38 | setup | fixed | insert: the oven clock flicks from 08:13:59 to 08:14:00 | a digital tick, a low hum that cuts out |
| 2 | 2.38-4.99 | discovery | close az 15, push | close: the spoon stops halfway; the cornflakes keep rising past his face | a soft whoosh, tinkling flakes |
| 3 | 4.99-7.19 | reaction | low az 35 | low over the table: the spoon slips out of his fingers; he grabs at it and misses | a swish, a clink of spoon on bowl |
| 4 | 7.19-8.68 | problem | wide az 165, orbit | wide from behind: the whole kitchen floats: box, carton, mug and the far chair drift up | soft bumps, a cupboard door creaks |
| 5 | 8.68-11.23 | turn | full az 70, crane_up | full: Max lets go and floats up out of his chair, staring at his hands in wonder | a rising shimmer, chair legs scraping |
| 6 | 11.23-13.12 | reaction | medium az -25, push | medium: a superhero pose in mid-air, very pleased with himself | a heroic swell, cut short |
| 7 | 13.12-14.71 | setup | track az 90 | tracking side-on: he breaststrokes through the air over the table | whooshing arm strokes |
| 8 | 14.71-17.50 | problem | high az 150, pull | wide from up high: his kick hits the table; the table shoots to the floor and Max rockets into the ceiling | a wooden bang, then a thump on the ceiling |
| 9 | 17.50-20.20 | discovery | fixed, zoom | exterior, low: the street floats: a red car, wheelie bins and a bike drift up; the neighbour tumbles past, flailing | a car alarm, distant shouting |
| 10 | 20.20-22.95 | clue | low az 20 | low from the floor: Max spread against the ceiling turns his head towards the clock | a ticking that gets louder |
| 11 | 22.95-23.95 | clue | fixed, zoom | insert: the clock reads 08:14:03 and ticks to 08:14:04 | a loud tick |
| 12 | 23.95-25.98 | reaction | medium az 35 | medium at ceiling height: the penny drops; he looks down | a gulp |
| 13 | 25.98-27.70 | suspense | pov, zoom | POV: straight down from the ceiling to the hard floor, chairs hanging in between | silence, heartbeat |
| 14 | 27.70-29.90 | turn | full az 60 | full at his level: he spots the floating cushion, stretches out and grabs it | a soft fabric thump |
| 15 | 29.90-31.10 | turn | medium az 120, push | medium: he flips upright and stuffs the cushion under his backside | a fabric whump |
| 16 | 31.10-32.27 | suspense | fixed | insert: 08:14:05 | the final tick, then silence |
| 17 | 32.27-34.77 | payoff | wide az 205, push | wide: everything in the kitchen drops at once; Max stays up there for one awful moment | a huge crash, rattling cutlery |
| 18 | 34.77-36.97 | payoff | fixed, zoom | exterior: the car slams down on its springs, bins bounce, the bike clatters, the neighbour drops onto the road | a car crunch, the alarm, a bin clatter |
| 19 | 36.97-39.17 | payoff | low az 25, push | low: Max drops onto the cushion with a soft whump and grins; he brushes off his shoulder | a soft whump, then smug silence |
| 20 | 39.17-40.92 | twist | medium az -30 | medium: the bowl, still stuck to the ceiling, lets go and lands upside down on his head | a hollow clonk, a splash |
| 21 | 40.92-43.87 | twist | close az 10, push | close: a long silent pause; one last cornflake drops onto the bowl | silence, one tiny tick |
