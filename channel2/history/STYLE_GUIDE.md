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
