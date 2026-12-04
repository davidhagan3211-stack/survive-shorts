# Production 002: What If Max Woke Up One Inch Tall?

Genre: suspense, adventure, physical comedy. Target 40-44 s. Set: `tiny` (a kitchen at 60x scale, `sk/tiny.py`).
Narrator: the locked channel narrator (CLAUDE.md "PERMANENT NARRATOR LOCK"); only pauses and emphasis are tuned.

## 1. Title
What If Max Woke Up One Inch Tall?

## 2. Hook
Frame 1: a tiny figure sits up beside a cereal box the size of a tower block. The narrator says only:
"Max woke up one inch tall."

## 3. Plot (but / therefore)
- Max wakes up one inch tall on the kitchen table. His phone, his only way to get help, lies on the floor far below.
- **Therefore** he drags a paper napkin to the edge, grips two corners and jumps. The parachute works beautifully;
  he lands gently on the floorboards.
- **But** the landing wakes the robot vacuum. It rolls off its dock, as big as a lorry to him, and heads straight
  for him. **Therefore** he runs.
- **But** he cannot outrun it. It runs him over: the bumper flips him into the air and he lands on its lid.
- **Therefore** he rides it. He tries to steer by leaning and pushing; the machine ignores him, bumps a chair leg
  and spins away on its own route.
- **But** by pure luck the route passes the phone. **Therefore** he jumps and lands on the screen, which lights up.
- He has done it. He stands in front of the camera lens to unlock it.
- **Twist 1:** the phone shows a red padlock that shakes: it no longer recognises his face.
- **Twist 2:** behind him, the vacuum turns round, its light fixes on him, and it comes back. It recognised him
  immediately. Cut on his face.

## 4. Final narration (92 words, 15 sentences; `narration.txt`)
Max woke up one inch tall. / His phone was on the floor, a very long way down. / So he made a parachute out of a
napkin. / It worked beautifully. / Then the robot vacuum started its morning shift. / Max could not outrun it. /
It ran him over. / Luckily, he ended up on top. / Steering, it turned out, was not an option. / But it drove right
past the phone. / He jumped. / He landed on the screen. / He had done it. / Unfortunately, his phone no longer
recognised his face. / (pause) The vacuum, however, recognised him immediately.

Voice: `plan.json` voice_text (v3 tags steer pauses only). Brand-free: no product names on screen or in the script.

## 5. Motivations
Get help (the phone) -> get down safely (parachute) -> survive (run) -> make use of the ride (steer) -> seize the
chance (jump) -> finish the job (unlock) -> survive again (the vacuum returns).

## 6. Emotional arc
Groggy -> shock (scale) -> determined -> proud (parachute) -> alarm -> panic -> dizzy -> smug -> frustrated ->
hopeful -> triumphant -> disbelief -> dread.

## 7. Storyboard
`spec.json` (compiled to `studio/boards/tiny_max.json`); sheet = animatic `sheet.png` + the preview `storyboard.png`.

## 8. Shot-by-shot animation instructions
`make_spec.py` -> `spec.json`: every beat records narration, visible event, motivation, action, object response,
environment, emotion, camera, sound and continuity (`story_standard`).

## 9. Environments
One giant kitchen at 60x scale: honey floorboards (8 m planks to Max), the table (45 m top), chair and table legs
like pillars, skirting and cabinet kickboards far off, warm morning sun from the window, soft haze.

## 10. Characters
Max (locked look, `max_home` outfit: hoodie). No other characters: the vacuum is the antagonist.

## 11. Props (all new, `sk/tiny.py`, reusable)
Cereal box (18 m), mug (6 m), bowl + spoon, paper napkin (flat -> canopy), phone (9 x 4.3 m; screen off / wake /
red padlock), robot vacuum (20 m disc, 5.4 m tall, bumper, LED ring, spinning side brush, front light) + dock.

## 12. Physical interactions
Napkin dragged and held (hands on its corners), canopy carries him down, landing squash; the vacuum's bumper hits
him and throws him; he rides its lid (moves with it), pushes and leans; it bumps a chair leg and turns; he leaps
onto the phone; the screen wakes under him; the padlock shakes.

## 13. Camera moves
Reveal wide (scale), high POV over the table edge, low tracking descent, ground-level low angles for the vacuum
(danger), tracking chase, OTS riding shots, insert on the screen, a final close with the vacuum looming behind.
Shallow depth of field everywhere to sell the miniature scale.

## 14. SFX (`director/sound.py` events + new: vacuum hum, beep, bump, whoosh, screen chime, lock buzz)

## 15. Caption timing
From the narration take's word timings (`words.json`, never committed); captions burn in at assembly.

## 16. Continuity notes
The napkin stays where it lands; the vacuum's route is one continuous path (`movers`); the phone never moves;
Max's hood stays up from the start; screen state: off -> on at landing -> padlock at the face scan.

## 17-19. Preview, QC assessment, final
Preview + QC go in `PROJECT_STATE.md` section 6 and to Telegram. Final render only after the user approves.

## Quality gate (CREATIVE_DIRECTION section 9): 86 / 100
- Hook 14/15: the premise is in the first five words and the first image.
- Originality 8/10: the shrinking premise is familiar; the robot vacuum and the face-unlock twist are ours.
- Plot 13/15: every step causes the next (but/therefore); one lucky break (the route), set up by the ride.
- Visual storytelling 19/20: scale gags in every shot; the whole film reads with the sound off.
- Emotional engagement 8/10: we fear for him under the vacuum.
- Entertainment 12/15: physical comedy (parachute, run-over, ride, leap) with dry narration.
- Ending 12/15: a relatable modern twist, then the threat returns: unresolved, shareable.
