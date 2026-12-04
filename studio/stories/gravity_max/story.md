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
3. **But** his kick hits the table, and the push sends him straight up into the ceiling (the table drifts the other
   way, chairs tumble). **Therefore** the joy turns to panic; he's pinned against the ceiling light.
4. Through the window: the street has the same problem. A car, wheelie bins, a bike and the neighbour (still holding
   their coffee) drift past.
5. The clock reads 08:14:04. Max remembers what goes up... **Therefore** he grabs the cushion floating past from the
   chair and wedges it under himself, bracing.
6. 08:14:05. Gravity returns. Everything drops at once: chairs, table, cereal box, the car outside, the bins.
   Max lands squarely on the cushion. Unhurt.
7. A proud grin. He even brushes his shoulder off.
8. **Twist:** the cereal bowl, last thing still in the air, lands upside down on his head. Milk runs down his face.
   A pause. One last cornflake drops onto the floor. His face: total disbelief.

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
- **Characters:** Max, indoor outfit `max_home` (t-shirt, joggers, socks; identity unchanged). The neighbour
  (Nina's rig, secondary character), in a dressing gown and holding a mug.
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
- The bowl stays on his head to the end.
- His outfit is the same in every shot.
- Daylight never changes; the kitchen lights are on.
