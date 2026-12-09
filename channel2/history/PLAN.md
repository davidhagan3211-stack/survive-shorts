# Minute Mayhem: historical pivot, development plan (user, 2026-12-09)

Status: **research and development only.** Automatic Minute Mayhem production is PAUSED (studio state
`paused: true`, set 2026-12-09). The YouTube login, Telegram bot, schedule code, gate and credit caps are untouched.
Nothing is deleted. And Then What and Never Solved are unaffected. Nothing from this folder is published.

## The brief (user)

Extraordinary true events, bizarre traditions, disasters, forgotten stories, ancient civilisations, historical
comedy. Entertainment-led and historically accurate. A comparable standard to @heyhistorically with our own
identity: never copy its scripts, art, characters or branding. No AI slideshows or static pictures with camera
moves. Quality over frequency.

Reference study: the channel pages did not load here (YouTube serves an empty shell to automated fetches), and Claude
cannot watch video. The user's four style frames (Crusade map, Roman forum splash, National Assembly, wig vs
samurai) are the working visual target: flat bright colours, thick dark outlines, big heads with very expressive
faces, period costume, crowded readable sets, comic speech bubbles and impact marks, an illustrated map with an
animated route. To study pacing, hooks, sound and endings properly, the user can send 2-3 screen recordings of
reference Shorts (as with `Storytelling_Reference.mov`).

## Techniques taken from the reference (references/ANALYSIS.md; our own designs, never theirs)

1. Hook = a bold, surprising claim or a big date card in frame 0, on a reaction close-up or a map full of
   characters.
2. Faces carry the comedy: eyelids, brows and mouths with strong, readable states (smug, deadpan, panic, disgust).
3. The map is a stage: flat colours, thick coastlines, tiny characters walking, sliding in and arguing on it; zooms
   from region to place.
4. Long shots with constant internal motion (push-ins, pans, characters entering), cuts only when the place changes.
5. Visual gags as shorthand: game-style UI (hearts, item pick-ups, health bars), a colour flash for emotion,
   characters peeking in from the frame edge, deadpan reactions to disasters.
6. Captions 1-4 words, bold, key words in an accent colour.
7. Continuous, energetic narration with few pauses and a loud, clean mix. This differs from Joey's current
   pause-rich 135-150 wpm brief: to test in the demo (a faster read, still Joey), not changed without the user.
8. A recurring cast in one consistent style, so the channel itself is recognisable.

Our identity (to differ clearly): our own character design (not plain white round heads), our own palette and caption
style, our own recurring narrator character.

## Technology: evaluation

| option | look vs target | motion | cost per video | verdict |
|---|---|---|---|---|
| current MM cut-out puppet (Python/PIL, `channel2/puppet`) + FLUX plates | painted, semi-real; one locked modern hero | limited; reviews say "educational presentation" | $0 + voice | keep the pipeline parts, not the look |
| Three.js 3D toon (`lab/threejs`, 0.55 s/frame) | 3D toy look, not the 2D cartoon target | very good | $0 | not for characters; ideas reused |
| Blender (ATW / Never Solved) | 3D | good | $0, slow (13-19 s/frame) | no |
| AI video generation | inconsistent characters, no control | - | paid | no (spending, quality) |
| **2D vector cartoon engine in the browser (recommended)** | matches the target: flat colour, thick outlines, big expressive heads | full: rigged limbs, faces, lip sync, squash and stretch | $0 | **build** |

Recommended engine: characters, faces, costumes, props, maps and effects drawn as vector shapes in code (Canvas 2D)
and rendered frame by frame in headless Chromium, reusing the proven Three.js PoC renderer (`lab/threejs/render.mjs`,
deterministic frames, no GPU, splits across runners) and its procedural sound. Painted backgrounds come from our
free CPU FLUX pipeline (`channel2/artgen`, $0) in the same flat comic style, split into parallax layers. Code-drawn
characters stay identical in every shot and can act; generated pictures can't. Reused unchanged: Joey narrator
(`narrator.json`), words.json timing, pop captions, the like + subscribe overlay at 8 s, the gate, Telegram delivery.

Reusable libraries (built once, extended by additions):
- characters: one parametric body rig (head, torso, two-bone arms and legs, hands with poses), sizes and builds,
  skin and hair sets; a face system (12+ expressions, brows, pupils, blinks, mouth shapes synced to the voice).
- costume packs by era: Roman, medieval/crusader, Japanese samurai, 18th-century court (wigs, coats), 1900-1940s
  (soldiers, farmers, officials), sailors and pirates; hats, helmets, armour, weapons and tools as separate parts.
- moves: walk, run, panic-run, point, shout, shrug, facepalm, fall, slip, laugh, salute, cower, chase, pratfall.
- sets: parallax backgrounds (generated) + code props (buildings, tents, carts, ships, trucks, fences, crowds).
- maps: real coastlines and borders from Natural Earth (public domain) in the cartoon style: animated routes,
  zooms, pins, period labels, title scrolls.
- effects: speech bubbles, impact stars, sweat drops, dust, splashes, feathers, smoke, motion lines, transitions.

## First proof of concept: recommended story

**The Great Emu War (Western Australia, November-December 1932).** Farmers ask for help against roughly 20,000 emus
eating their wheat; the government sends soldiers with machine guns; the emus scatter, the gun jams, a gun mounted on
a truck can't keep up over rough ground; the operation is withdrawn and restarted, and the birds are still there.
Immediate curiosity ("Australia sent the army to fight birds, and lost"), constant visual comedy (an emu army, a
truck chase, a jammed gun, a soldier saluting a bird), escalation, a natural map opening and a strong ending.
Every claim is checked against reliable sources before the script is final; disputed figures stay out.

Alternatives: **The Pig War (San Juan Islands, 1859)**: one shot pig, hundreds of soldiers and warships in a
standoff, the pig the only casualty (map-led, great ending). **The Dancing Plague (Strasbourg, 1518)**: the
council's cure was to hire musicians (strong comedy; the death toll is disputed, so it stays out).

## Demo: what will be built and delivered

About 45-60 s, 1080x1920, Joey narration, captions, sound, the overlay at 8 s; one animated map, two or three sets,
a cast of 3-5 characters with full facial acting. Delivered privately (Telegram file / artifact), never uploaded.
Built in `channel2/history/` (isolated; no workflow runs it). Order: rig + faces + one costume -> walk/run/point
test clip (shown to the user) -> map -> sets -> voice take -> full demo -> user review -> only then a plan to wire it
into the studio pipeline.

Costs: $0 in tools and runners. One Joey take uses existing ElevenLabs credits (about 1,000 characters, inside the
monthly cap); no new spending. Claude tokens: the libraries are a one-off build; later videos use a small JSON shot
plan, like today's plan.json, so per-video tokens stay near the current level.
