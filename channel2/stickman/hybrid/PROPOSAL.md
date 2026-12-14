# Minute Mayhem: hybrid format proposal (for the owner's approval, 2026-12-14)

The owner's brief (14 Dec): simple 2D stickmen inside immersive, detailed, colourful environments, with narrated
stories that a viewer would watch to the end. The reference analysis is in `../REFERENCE_ANALYSIS.md`.
**Nothing here is in production.** No full video will be rendered until the owner approves this direction.

## 0. Why a weak concept reached full production (investigation)

1. **No story gate before the render.** The e2e flow ran idea → script → choreography → render → gate. The only
   quality judgement came after the render, and it scored the finished video. A dull premise (a birthday gift
   nobody wanted to hold) went all the way through.
2. **The idea step was boxed in by the library, not driven by interest.** The idea and script prompts had to use
   one of 15 library props, the 4-person cast and the 5 grayscale worlds, and stay wordless. Concepts were chosen
   to fit what the engine could draw.
3. **Self-scored ideas with no reject threshold.** The pipeline took the top idea from Claude's own ranking. Nothing
   could say "none of these are good enough".
4. **The gate scored craft, not appeal.** The rubric weighted framing, readability and look, so 62 meant "readable
   but dull". It had no hard fail for "boring" or "confusing".
5. **Wordless removed the main storytelling tool.** All four references tell the story with a fast narrator; ours
   had to carry it with mime alone.
6. **The music was a procedural synth bed** (`channel2/history/audio.py` moods). It is cheap but not good enough,
   and the owner rejected it.

**Fix:** a mandatory text-only **pre-production gate** (section 6) before any voice credit or render minute is spent,
with hard fails that no total score can override. Ideas now come from the subject areas in the brief, not from the
prop library, and the renderer is extended to fit the story.

## B. Characters

The **approved simple stickmen**, plus role clothing, in the references' proportions:
- a big round white head, thin black limbs, black mitten hands, oval shoes;
- dot eyes, expressive brows and mouth, 7 expressions;
- a **bean-shaped coloured torso that is the costume**;
- optional hats (cap, hard hat), a hi-vis vest, a moustache, glasses, a badge.

The design sheet is `cast_hybrid.jpg`. It is drawn by the existing `simple/stickfig.js`, which gained an `outfit`
option: `body:'bean'`, `vest`, `hat`, `mous`, `badge`. Characters are re-dressed per story (a plough driver, a
mayor, a kid, a reporter), not a fixed mascot cast. No 3D character models.

## C. Six still frames (`stills/1_buried … 6_payoff.jpg`, sheet `stills/storyboard_sheet.jpg`)

The stills are real renders of the proposed episode's storyboard, at 1080x1920 and 0.7-2 s per frame. Each one
comes from a scene file (`scenes.js`): flat stickman cards inside toon-lit 3D sets, built with the existing Three.js
lab engine.

| # | shows | capability |
|---|---|---|
| 1 | the hook: a buried street at night, the mayor waist-deep in snow | atmospheric night, falling snow, buried cars, lit windows |
| 2 | city hall: the mayor and Ray, a budget chart | interior, warm light, readable signs |
| 3 | overhead of the town as the blizzard hits, the robot plough stuck | overhead view, town layout, vehicles |
| 4 | the plough cab POV at 4 a.m., the "MAYOR calling…" phone | vehicle interior, first-person view, headlights in snow |
| 5 | the orange snowplough at night, Ray at the wheel | detailed vehicle, low angle, beacon light |
| 6 | sunrise payoff: Ray hands the mayor a $120,000 invoice | sunset lighting, two-shot, key prop |

**Honest assessment:** the approach works, and characters, sets, lighting and captions all composite cleanly. But
these sets are first-pass, and the references are richer: denser detail, softer lighting, real-looking vehicles. The
cab POV (#4) is the weakest. Closing that gap means a reusable set and vehicle kit, built once (section G), not
per-episode code.

## D. Five original story concepts

All five are original fiction and will be presented as stories, not as true events.

1. **THE SNOWPLOUGH DRIVER** (workplace, consequence)
   - Hook: *"The town fired its only snowplough driver to save forty thousand dollars."*
   - Story: a robot plough replaces him; it works in October; the blizzard comes; the robot parks sideways at the
     first crossroads and blocks the buses, the ambulances and the mayor; at 4 a.m. the phone rings.
   - Payoff: he clears the town by sunrise for **triple** the price, and he buys the robot at auction for $50. It
     holds his mailbox now.
2. **THE PIZZA TO THE TOP OF THE MOUNTAIN** (job, endurance, twist)
   - Hook: *"Someone ordered a pizza to the top of a mountain. The new delivery guy took it seriously."*
   - Story: the scooter, then the cable car (closed), then a storm, then a three-hour climb.
   - Payoff: the customer wasn't joking. He was a stranded hiker, and the pizza app was the only thing his phone
     could still reach.
3. **THE FAKE POTHOLE** (clever solution, escalation)
   - Hook: *"He painted a hole in the road outside his house, and every car stopped speeding overnight."*
   - Story: the council fines him; he paints a fake speed camera; then a cardboard police car; the police chief
     brakes the hardest.
   - Payoff: the council hires him to paint them all over town, and someone paints one across his own driveway.
4. **THE 2:14 BELL** (mystery)
   - Hook: *"Every night at 2:14, someone pressed STOP on an empty night bus."*
   - Story: the cameras show nothing, mechanics rewire the bell, and it always rings for the same dark stop by the
     fish market.
   - Payoff: a stray cat had learned to ride the night bus to breakfast. Now it has its own bus pass.
5. **TWO ICE-CREAM VANS, ONE STREET** (competition)
   - Hook: *"Two ice-cream vans. One street. Only one would survive the summer."*
   - Story: louder jingles, bigger speakers, free toppings, a van with a slide.
   - Payoff: the council bans jingles, both vans go silent, and a kid with a lemonade stand and a bell makes more than
     both.

**The strongest is #1.** The stakes are clear in the first line, the weather is visual, the vehicles are big and
readable, the escalation affects everyone in town, and the payoff is satisfying twice (the price, then the robot).
#4 is the runner-up (the best mystery hook).

## E. Script + storyboard: "The Snowplough Driver" (~36 s, ~100 words, ~165 wpm)

Shots are cut on the words. Each line is one or two shots of 1.5-2.5 s.

| t (s) | narration | shot (camera, set, action) | caption keyword | sound |
|---|---|---|---|---|
| 0.0-3.4 | The town fired its only snowplough driver to save forty thousand dollars. | **Still 1:** low angle, a buried street at night, snow falling, the mayor waist-deep, arms up (scared) → cut to a close-up of a "-$40,000" stamp on a file | FIRED | wind, a muffled thud |
| 3.4-6.0 | Ray had cleared those roads for twenty-two years. | daytime montage: the orange plough pushes snow past houses, tracking shot; Ray waves from the cab (happy) | 22 YEARS | engine rumble |
| 6.0-9.8 | The mayor bought a robot plough instead. No salary. No sick days. | **Still 2:** city hall, the chart, Ray holding his cap (sad) → a reveal: a shiny robot plough rolls out of a depot, ribbon cut | ROBOT | a door, a cork pop |
| 9.8-12.4 | It worked perfectly. In October. | the robot sweeps three autumn leaves off a clean road, the mayor proud | OCTOBER | a light beep |
| 12.4-14.0 | Then the blizzard hit. | dark sky, a whiteout rushes the camera; the time badge "DEC 3, 23:00" | BLIZZARD | a wind gust, the music drops |
| 14.0-18.0 | The robot reached the first crossroads, got confused, and parked sideways. | **Still 3:** overhead of the crossroads, the robot spins and stops sideways, a red error screen, "?" | SIDEWAYS | stalled whine, error beeps |
| 18.0-22.4 | Nothing could get past it. Not the buses. Not the ambulances. Not the mayor. | three fast shots: a bus stuck; an ambulance with lights flashing; the mayor in his car, then out, waist-deep (the hook shot pays off) | NOT THE MAYOR | horns, a siren |
| 22.4-24.4 | At 4 a.m., Ray's phone rang. | **Still 4:** cab POV / Ray's kitchen, the phone lights up "MAYOR calling…" | 4 A.M. | the phone buzzes |
| 24.4-27.0 | He cleared the whole town by sunrise. | **Still 5:** low angle, the plough bursts through a drift, beacon spinning → a time-lapse overhead as the lanes appear | WHOLE TOWN | a diesel roar, snow spray, the music lifts |
| 27.0-31.0 | Then he handed the mayor his new price. Triple. | **Still 6:** sunrise two-shot, the invoice "$120,000" pushed into a close-up, the mayor surprised | TRIPLE | paper rustle, a beat of silence |
| 31.0-34.4 | And the robot? Ray bought it at auction. For fifty dollars. | an auction hall, the gavel, "SOLD $50", Ray grinning | $50 | the gavel |
| 34.4-36.4 | It holds his mailbox now. | the final shot: the robot plough at Ray's gate with a mailbox bolted on top, the letter flag pops up | MAILBOX | a soft ding, the music button |

**Frame 0** is the thumbnail: the mayor buried in the snowy street, big, and the hook caption.

## F. Narration, music and sound

- **Narrator.** Joey, the approved Channel 2 voice (`channel2/narrator.json`, eleven_v3). The references run at about
  165 wpm; our permanent rule is 135-150 wpm at 0.90x. **Owner decision needed:** keep 0.90x, or allow 1.0x (about
  155-165 wpm, closer to the references). One take of ~100 words costs about 600-700 ElevenLabs characters, well
  inside the 60,000 monthly cap. No new voice subscription.
- **Delivery.** Deadpan and conversational: curiosity on the hook, a dry beat before "In October." and "Triple.". No
  dramatic pauses longer than 0.4 s.
- **Music.** Licensed tracks, not the synth beds the owner rejected. Proposed source: Kevin MacLeod / incompetech
  (CC BY 4.0, free, needs a credit line in the description). Pixabay Music is the alternative (free licence, no
  credit). Candidates to audition, **not yet heard by me**:
  - "Investigations" (curiosity, set-up)
  - "Hidden Agenda" (suspense)
  - "Volatile Reaction" (escalation)
  - "Local Forecast – Elevator" (deadpan comedy)
  - "Inspired" (satisfying payoff)
  - "Long Note Four" (emotional)

  The bed sits about 18-22 dB under the voice and is ducked on speech (the existing mixer in `channel2/history/audio.py`).
- **Sound effects.** Real environmental recordings (engines, a diesel plough, wind, doors, sirens, a phone buzz, a
  gavel) from Pixabay or Freesound CC0. Not the cartoon boing/slide-whistle set.
- **Audio previews.** This container cannot reach those sites. GitHub Actions runners can, so the approved way to
  get previews is a small workflow that downloads 6 candidate tracks and a few sound effects, cuts 15 s previews and
  sends them to Telegram for the owner to choose. It costs $0. **This needs the owner's go-ahead.**

## G. Reuse of existing infrastructure

| need | reused | new (small) |
|---|---|---|
| 3D sets, lighting, post, toon shading | `lab/threejs/engine/core.js` (materials, outlines, bloom, colour grade, lights), tested 2026-12-08 at 0.55 s/frame at 1080x1920 on a 4-core runner, $0 | a reusable **set and vehicle kit**: town street, highway, office, cab interior, overhead town, depot, park; cars, trucks, plough, bus, built once and placed by JSON. This is the main build. |
| characters | the approved `simple/stickfig.js` (+ outfits) | stickman cards: a canvas texture per character, redrawn each frame from the existing 2D pose/motion library (`history/engine/stickmove.js` poses) |
| frame rendering | `lab/threejs/render.mjs` (headless Chromium → ffmpeg pipe), the same pattern as `stills.mjs` | none |
| narration + captions | the studio voice pipeline (eleven_v3, words.json timing) and the existing `pop` word-by-word caption style | caption renderer matching the references (1-3 words, one yellow keyword) |
| choreography | STICKSCRIPT JSON idea: Claude writes JSON, never per-episode code | a **SHOTSCRIPT** JSON: per shot, the set, camera preset, characters (outfit, pose, expression, action), vehicles, caption keyword, sound |
| production flow | `c2-stick-produce.yml` (plan → write → check → render → gate → Telegram), `claude_run.py` (limits, checkpoints), `gate.py`, `usage.py guard`, credit checks | the **pre-production gate** stage (text only) before voice and render; new prompts |
| audio mix | `channel2/history/audio.py` ducking + -14 LUFS normalisation | a licensed music + SFX library (section F) |

**Estimated costs.**
- Render: 36 s × 30 fps × ~0.6-0.8 s/frame ≈ 11-15 min on one free runner (from the measured PoC rate; the hybrid
  cards are untested in motion).
- Per episode: about 1.5-2 eq of Claude usage (idea, story gate, script, SHOTSCRIPT, final gate) and ~700 voice
  characters.
- The kit build: a few focused development sessions, run under the usage guard, outside the production slots.

## 6. Pre-production gate (mandatory, before any credit or render)

A text-only Claude pass reads the logline, the narration script and the shot list. It **hard-fails** (whatever the
total) if any of these is "no":
- an interesting premise;
- a hook on frame 0 that raises a question;
- clear stakes by 6 s;
- every line adds new information;
- a real escalation;
- an ending that pays off;
- understandable without sound;
- environments that match the reference standard.

Only a pass goes to voice and render. The final gate stays at 75/100 and keeps its hard fails.
