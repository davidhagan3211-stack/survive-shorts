# Minute Mayhem history: visual style guide v1 (2026-12-09)

Visual reference: `STYLE_SHEET_v1.jpg`, drawn entirely by our own code (`engine/`, `sheet.html`,
`node render_sheet.mjs OUT.png`). Reference study: `references/ANALYSIS.md` (Historically: 2 Shorts + 37 frames
supplied by the user). We take techniques, never assets: no white blank heads, no countryballs, no copied
characters, palettes, captions or branding.

## 1. Identity in one line
Warm parchment-and-coral cartoon history: big-headed "Mayhem folk" with real skin tones, noses and very readable
faces, navy ink lines, maps you could play a board game on, and a Mayhem Meter that climbs as history goes wrong.

## 2. What the reference does well, and our answer
| reference technique (seen in the 37 frames) | our version |
|---|---|
| big heads, faces carry the comedy (eyelids, brows, huge mouths) | egg heads ~42 % of height; 10-expression face system (lids, tilts, brows, pupils, 9 mouths, sweat, veins, tears, blush) |
| plain white heads + countryball flag heads | skin tones (5), noses, ears, hair, beards, moustaches; nations shown by costume, flags on props and maps, never flag-heads |
| period costume as instant context | costume packs on one rig: Roman, crusader, 18th-c. noble, 1932 soldier, farmer (more by addition) |
| maps as a stage: flat colours, thick coasts, flags on pins, arrows, dice, binoculars | real Natural Earth coastlines, parchment land with halftone, highlighted regions, dashed coral routes, pins, stamp labels, character and animal tokens walking on the map |
| board-game / game-UI gags (dice, health hearts, item pick-ups, approval stamps, bar charts of icons) | our own: the **Mayhem Meter**, stamps ("APPROVED", "DENIED"), tally boards, telegram slips, newspaper headlines, period-appropriate props as jokes |
| extreme close-ups, frame-edge cropping, low angles, hands in the foreground | composition rules (section 5) |
| painterly, textured, muted backgrounds with bright characters | layered sets: graded sky, 2-3 silhouette layers, a textured mid-ground, framing foreground; paper grain over everything; characters keep the most saturated colours |
| colour flash for emotion, sunburst for pride | coral wash for anger/alarm, teal wash for cold/sad, mustard sunburst for triumph |
| captions: white caps, black outline, key word red | cream caps, thick navy outline, key word coral, slight tilt and pop-in, 1-4 words |

## 3. Characters
- Proportions: head 0.42 of total height, torso 0.30, legs 0.22; stubby limbs, two-bone arms and legs, mitten hands
  with a thumb. Silhouette must read at phone size.
- Ink: navy `#1f2340`, 7 px outline at 1080 width (inner details 3.5 px). Never pure black.
- Shading: one soft shadow tone on the side away from the light, no gradients on characters.
- Faces: every line of narration gets an expression change on someone on screen; reactions are held 0.5-1 s.
- Recurring cast: build a small set of named regulars (a pompous official, a long-suffering soldier, a narrator-ish
  everyman) re-costumed per era, so viewers recognise them across videos.
- Animals and objects with faces use the same eye/brow system (the emu).

## 4. Colour
Ink `#1f2340`, paper `#f4e9d2`, coral `#ef5b4c` (key accent), mustard `#f2b33d`, teal `#2a9d8f`, sky `#8ecae6`,
navy `#26357a`, plum `#7b3f78`, moss `#6a8f3b`, rust `#b5562e`, sand `#e9c98b`, stone `#a9a39a`; skins
`#f6d2b8 #eab48f #c98b62 #9a6340 #6b4128`. Backgrounds one step less saturated than characters. Coral is reserved
for danger, key words and routes.

## 5. Composition and camera
- Vertical 1080x1920; captions sit at 62-70 % height; keep faces out of the caption band and the right-hand UI column.
- Fill the frame: close-ups crop the head at the frame edge; mid shots have a foreground object; never more than
  a third of the frame empty sky or ground.
- Long shots with motion inside (push-in, pan, characters entering), cuts on place changes or punchlines;
  a hard cut to an extreme close-up for each reaction beat.
- Maps zoom from region to place; tokens walk the route; stamps slam in with a small shake.

## 6. Motion library (to build next, all parametric on the rig)
walk, run, panic-run, sneak, point, shout (lean + head shake), shrug, facepalm, salute, cower, fall/pratfall,
laugh (bounce), cry (shudder), double-take, slide-in from frame edge, peek from edge, squash-and-stretch on landings,
blink every 2-4 s, mouth shapes synced to the voice (words.json), secondary motion on hats, plumes, feathers.

## 7. Engine (how this is made, $0)
Canvas 2D in headless Chromium (pre-installed Playwright), the same deterministic frame-by-frame renderer approach as
the Three.js test (0.55 s/frame there). Modules: `engine/style.js` (palette, ink, grain, captions, Mayhem Meter),
`engine/character.js` (rig, faces, costumes, emu), `engine/map.js` (Natural Earth maps, routes, pins, stamps).
Next: `motion.js` (the library above, keyframes + easing), `sets.js` (layered environments), `fx.js` (dust,
smoke, feathers, impact stars, speech bubbles, colour washes), `player.js` (a JSON shot plan timed to the voice).
Backgrounds can optionally be painted by our free CPU FLUX pipeline in this palette and layered behind the rig.
Fonts: Inter (OFL) to be vendored into the repo so GitHub runners render identically.

## 8. Honest gap to the reference (v1)
Our v1 is cleaner and flatter. Still to reach their level: richer painted, textured environments (light, haze,
depth blur); more head shapes and body types; dynamic close-up compositions and perspective; animated fire, smoke
and crowds; a polished motion library. These are the next build steps before the demo, judged on rendered frames.

## 9. Direction rules for every new episode (user, 2026-12-09, after Pig War ~7.8/10; permanent)

The engine is kept as it is (consistent across periods). From now on, improvement comes from direction, not infrastructure.
Before the full render, check every shot against this list in a `--frames` strip.

1. **Poses:** at most half of the shots have characters square to the camera. Use `person({turn})`: 0 front, 0.5
   three-quarter, 1 profile (`flip` turns them the other way), plus `back` for over-the-shoulder shots. Two characters
   in a shot face each other (profile or three-quarter), not the viewer.
2. **Interaction:** every scene with two or more people has physical contact or a reaction between them: a shove,
   a handshake, a grab, a pass of the key object, one reacting to what the other just did. No lone narrator poses.
3. **Full-body acting:** every expression change comes with the body: lean, arms, squash, jump, slump. A face change
   with a still body does not count.
4. **Inside the world:** at least two shots per episode place the camera inside the historical setting (on a deck,
   in a trench, inside the room, in the ranks), with foreground objects framing the view.
5. **Story-specific jokes:** at least three visual jokes that only work in this story. The story's key animal or
   object is a character with its own reactions and timing, not a prop.
6. **Composition:** no more than two centred, symmetric shots in a row. Vary the set (a new place or angle per beat),
   the horizon height and the subject's side of the frame.
7. **Labels:** at most one name/fact badge on screen at a time, only when the viewer needs it (first appearance of
   a person, a number they must remember, a FACT/PARAPHRASED marker required for accuracy). No decorative labels.
8. **Frame 0:** the most extraordinary image of the episode, mid-action, readable with the sound off.
9. **Transitions:** each cut is motivated: match cut on shape or motion, a whip pan, a zoom into an object or map, a
   push through a door or window. Avoid plain hard cuts between unrelated wide shots.
10. **Subscribe overlay:** in a quiet gap between beats, after the hook (about 8-16 s), never over a reveal, a joke's
    payoff, a key number or a name badge. Chosen per episode from the word timings.
11. **Accuracy is unchanged:** every narrated claim and on-screen number sourced in `FACTS_<episode>.md`; comedy only
    in the pictures; disputed details left out.
12. **Efficiency:** reuse the cast, sets and props; new assets only when the story needs them; check stills, not full
    renders, until the last pass.
13. **No Mayhem Meter (owner, 2026-12-13, after The Fleet Captured by Cavalry ~68; replaces "2-4 beats" of
    2026-12-10):** the meter is retired. A story-specific counter (ships captured, shots fired, days frozen) only when
    it carries real information from FACTS, drawn into the world (a chalk tally on a hull, a ledger), never a UI badge
    in a corner. `meter()` draws nothing now; the composition audit fails any meter on screen.
14. **Openings:** frame 0 is extraordinary and new: never the same layout as the last three episodes (no repeated
    fleet / map / date-stamp-over-a-wide-shot hook). A character is in motion within the first second.
15. **Environments:** every set has foreground, midground and background, period props, and background life
    (people, animals, smoke, flags) that reacts to the action. No flat or empty backdrops.
16. **Comedy and acting:** a visual gag at least every ~8 s; reactions are big and physical (rule 3), with
    anticipation and follow-through; background characters react too.
17. **Subscribe overlay timing (user, 2026-12-10):** 15-25 s, after the first act, in a quiet gap (replaces the
    8-16 s window in rule 10).
18. **Shot scale, light, angles (owner's master brief + reference study, 2026-12-13; empire/REFERENCES.md):** at
    least a third of the shots are close-ups or extreme close-ups where a face, hand or key object fills about half
    the frame; wide shots are short. Use dramatic colour and light for mood (sunset gradient, night, sunburst, a
    flag-coloured field) instead of plain walls and skies. Use low angles for power, high or top-down angles over
    maps, over-the-shoulder and peeking shots. Put characters on or over maps. Our own look stays: never copy
    another channel's character design.
19. **Directing checks (2026-12-13, from the study of Lemo Opuscar's DIRECTOR.md and Video ShotCraft;
    empire/EXTERNAL_STUDY.md):** one signature shot at the emotional peak that only animation can do; at least four
    different camera moves (push, pull, pan, track, crash zoom, top-down); vary the pace with at least one held breath
    (a pause or freeze-frame) and give every gag time to read; at most about 3 whole-frame impacts; one quiet moment
    before the turn. Compared with the last three episodes, at least 4 of these 6 must differ: structure, opening,
    signature shot, camera path, music shape, ending.
20. **Light, depth, choreography (owner review of Operation Mincemeat ~7.3, 2026-12-13: basic repetitive interiors,
    characters facing the audience, little lighting or suspense):** every interior is a perspective set (engine
    `room()` or equivalent, a new angle per shot) with foreground framing; every scene has a motivated light (lamp,
    window shaft, fire, moonlight) and characters cast shadows; suspense beats use shadow, a slow push-in and a held
    silence, but the subject stays LIT and readable (a key light pool on the face or the action; ambient darkness
    at most ~0.45; silhouettes only against a bright sky or window, never black on dark blue); two-person beats are staged face to face with physical interaction (`duo()`), not
    side by side to camera. Explanation is shown through what characters do in the world, not diagrams.
21. **Anatomy, framing and layout (owner review of The Fleet Captured by Cavalry ~68, 2026-12-13):** characters and
    animals are whole, believable bodies in our cartoon style: horses only with `animals.js steed()` (or another rig
    in the engine), never improvised loose legs or heads; a close-up frames a FACE, a hand or a key object doing
    something, never a frame of legs only; each backdrop kind at most twice (a sunburst at most once), real sets
    with depth instead; one label at a time, fully in frame, never on a subject; comedy is drawn as comedy (legend
    or joke clearly marked) and never changes a fact. The automatic composition audit (`render_video.mjs --audit`,
    gate.py) fails text cut off or overlapping, more than one label, any meter, stretches too dark or empty.
