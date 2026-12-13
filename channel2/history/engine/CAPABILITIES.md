# History engine: capability index (read this first; open a source file only for the functions you use)

Canvas 2D, 1080x1920, 30 fps. Units: px; time in s; `u` = 1. Every draw function takes the context `c` first.
Status: APPROVED = used in a published/approved video; NEW = added 2026-12-13, tested in stills only
(`episodes/_direction_test.js`), not yet in a published video.

## Episode scaffold (NEW): `engine/episode.js`
`episode({ key, overlayAt, build, setup?, captionY? })` returns `{ T, setup, duration, events, draw, overlayAt }`:
`export const { T, setup, duration, events, draw, overlayAt } = episode({...})`. Replaces the ~100 lines each
episode used to copy (word timing, 3-word captions with key words in colour, shot list, draw loop, grain).
`build({ T, shot, sfx, music, meter, words })` returns the end time.
- `shot(a, b, f(c, t, lt, k), opts)`. In `opts`:
  - `bg(c,t,lt,k)`: a screen-space backdrop.
  - `cam(lt,t,k)`: returns a camera.
  - `in: [kind, dur]`: the opening transition (whip, iris, flash, ink, drop or cut); `dir` sets the whip direction.
  - `over(c,t,lt,k)`: screen-space effects.
  - `push`: the 0.04 push-in on every cut.
  - `vignette`, and `noCaption`.
- `meter(a, b, level)`: the Mayhem Meter only between a and b (2-4 beats, about 2 s each, never frame 0; rule 13).
- `sfx(t, kind, gain)` uses the kinds in audio.py. `music(t, mood)`: playful, tense, mystery, hit or stop.

## Direction kit (NEW): `engine/direction.js`
- **Camera:**
  - `camOn(person, 'face'|'bust'|'body', fill, {dx,dy,ay,rot})` frames a close-up: with 'face' the head fills `fill` of the frame width.
  - `camAt(x,y,z)` places the camera; `camMove(a,b,k)` interpolates between two cameras (geometric zoom).
  - `handheld(cam,t,amp)`, `dutch(cam,a)`, `kick(cam,t,at,amp)` (impact shake).
  - `headOf(p)` gives the head position; `applyCam` is used by the scaffold.
- **Backdrops (rule 18):** `backdrop(c, kind, t, o)`.
  - Kinds: sunset, night, dawn, storm (with `{flash: t}` lightning), sunburst (`{cols, x, y, rays, spin}`), flag (`{cols, vertical}`), spotlight, war.
  - Use for close-ups and emotional beats, NOT instead of real sets: the story's places still need detailed sets (rule 15).
- **Acting:** `act(name, t, seed)` + `place(a, x, y)`, spread into `person(...)`.
  - Names (`POSES`): idle, cheer, shrug, facepalm, point, pointUp, salute, think, recoil, cower, shout, plead, present, carry, armsUp, tremble, flail, jump, sneak, slump.
  - Angle convention: 0 = down, + = outward, PI = up; the second value is the elbow/knee bend.
  - `anticip(t, at, d)`: wind-up and overshoot for any action.
  - `cast.js` also exports `act` (the emu): import one of them with `as`.
- **Crowds (background life):** `crowd(c, t, { x0, x1, y, n, rows, h, react, seed, spec, back, fleeDir })`.
  - `react`: cheer, gasp, boo, flee, laugh, shout, cower or idle, or a function `(i,row)` returning one of them.
  - Costumes, hats, skins and sizes vary by seed; pass `spec(i)` for period costumes.
- **Timing tricks** (shot option `time: lt -> local time`; `bg`/`over` keep real time):
  - `freeze(at)`: a comic freeze-frame; add a record-scratch or stamp.
  - `slowmo(at, rate, dur)`: slow motion for a beat.
  - `crashZoom(camA, camB, lt, at, d)`: a punch-in.
  - Use whole-frame impacts (crash zoom, kick, flash) at most about 3 times per film.
- **Comic effects:**
  - `emote(c,x,y,'!'|'?'|'anger'|'hearts'|'zzz'|'sweat'|'idea',k,s)`, `dizzy`.
  - `confetti(c,t,{seed,cols,n})`, `debris(c,x,y,k,{n,seed,cols,spread})`, `smoke(c,x,y,t,{rise,drift,rgb})`, `rain`, `snow`, `impactRings`.
  - `compareBars` (honest scale only).

## Cinematic light (NEW, stage 3): `engine/light.js`
- `darkness(c, [{x,y,r,soft}], amb, col)`: darkness with light holes. Lights use the drawing's own coordinates, so it works under a camera.
- `pool(c,x,y,r,'r,g,b',a)`: lamp, candle or fire glow. `shaft(c, quad, dx, dy, {t})`: a window beam with dust.
- `flicker(t)`: varies the radius of fire light.
- `grade(c, mood, a)`: a full-screen colour grade. Moods: noir, candle, dusk, night, tense, golden, cold, sepia.
- `castShadow(c, draw, footX, footY, {dir, len, a})`: a floor shadow. With `{wall: true, scale, dx, dy}`: a noir shadow thrown up the wall.
- `silhouette(c, draw, col)`: a figure in a doorway or against a fire, for suspense.
- `rimLit(c, draw, dx, col)`: rim light; it draws the figure itself.
- `contact(c,x,y,w)`: a soft contact shadow under feet.
- `depthHaze`, `fogBand`.
- Order inside a shot: set, then characters (and their shadows), then `darkness`/`pool`/`shaft`, then `grade`, then `foreground`.

## Perspective interiors (NEW, stage 3): `engine/interiors.js`
- `room(c, {...ROOMS.preset, vp:[x,y], rect:[x0,y0,x1,y1], seed, t, night, doorOpen, shafts})` draws a one-point room with depth.
  - Presets: office1940, palace, tavern, study, cell, hall. Override `wall`, `floorCol`, `items`, `left`, `right` per story.
  - Items: window, portrait, map, clock, filing, shelf, curtain, door, fireplace, banner, barrels, chains.
  - Returns `{ floorY(d), scaleAt(d), P }` for staging people at depth d (0 = back wall, 1 = camera).
- Move `vp`/`rect` between shots for new angles in the same room (wide, then reverse angle, then low angle): variety from the camera, not new code.
- `foreground(c, kind, side, {x,y,s,col,t})`: a dark framing object for depth. Kinds: chairBack, lampShade, curtainEdge, doorFrame, bottle, typewriter, plant, banister, crowdHeads.

## Choreography (NEW, stage 3, in direction.js)
- `duo(c, t, {a, b, kind, k, x, y, gap, h, prop})`: two people facing each other, never the viewer.
  - Kinds: argue, whisper, handover (with `prop(c,x,y,k)` passed hand to hand), shove, handshake, conspire, accuse, plead.
- `blend(actA, actB, k)`: eased transitions between poses (no popping).

## Motion and composition kit 2 (NEW, stage 4): `engine/motion.js`
- **Timing:**
  - `steps(t, 12)`: characters on twos while the camera stays smooth.
  - `sakuga(t, at, 10)`: on threes, then smooth from the climax.
  - `spring(t, at, freq, damp)`: overshoot keyframes for hops, lunges, pops and landings.
  - `windup(t, at)`: a trembling hold before a strike. `squash(t, at)` returns `[sx, sy]` for landings.
- **Impact grammar:**
  - `impactFrame(c, t, at, x, y)`: a 2-frame ink-invert with focus lines. A climax marker: at most 2 per film.
  - `focusLines(c, x, y, k, seed)` (manga speed lines), `motionArcs(c, x, y, r, a0, a1, k)`.
  - `knockOff(t, at)` returns `{x, y, rot}` for a hat or object flying off and back.
- **Depth:** `layers(c, cam, [{d, draw, blur, haze, sat}])`: multi-plane parallax. Far layers d about 0.3 with blur and haze, the action plane d = 1 sharp, near foreground d about 1.6 with blur.
- **Comic panels:** `panels(c, LAYOUT.two|three|bigTop|side, [fn...], {k})` for parallel scenes, before/after and reaction splits.
- Bullet-time = `time: freeze(at)` plus a camera move (the camera keeps real time). Pull-back isolation = `camMove` out while `darkness()` shrinks to one light.

## Board-game maps (NEW, stage 4): `engine/mapfx.js`
Territory changes by a physical action, never a plain recolour.
- `ringOf(geom, P)` and `centerOf(ring)` locate a region.
- `patch(c, path, ring, 'flat'|'lift'|'slap'|'peel', k, {col, dashed})`: lift and slap move the region as a piece of paper; its shadow shows the height.
- `slapFX(c, x, y, k)`: scraps and an ink burst on landing.
- `cutLine(c, ring, k, {t})` cuts along a border with `scissors(...)`.
- `token(c, pts, k, {hops, col})`: a game piece hopping along a route.
- `plantFlag(c, x, y, k, cols, {t, s, horizontal})`.
- Colour rule: a new patch is one step lighter or darker than its owner's colour. Serious or violent moments get no comedy: use a darker grade.

## Variety rules (so reusable parts don't make every episode look the same)
- Vary the seed, colours, position and timing every time. Never copy a whole shot from another episode.
- At most 2 uses of the same backdrop kind and the same transition kind per episode. Rotate the crowd reactions.
- Read the first shot of the last three episodes and choose a different opening (rule 14).
- New story-specific sets, props and costumes still belong in a period module (like `prague.js`, `pastry.js`).
  Add useful general ones to `direction.js` and to this index.

## Existing modules (APPROVED)
- `character.js`:
  - `person(c,u,{costume, tint, hat, skin, turn, flip, back, expr, gaze, pose, x, y, h, bw, hr, belly, beard, moustache, sideburns, hairStyle, hairCol})`;
    `head(c,u,r,skin,expr,gaze,opts)`; `hat(c,u,r,kind,col)`.
  - `EXPR`: neutral, smug, shocked, furious, panic, deadpan, laughing, crying, disgusted, scheming, gasp, rage, proud, sheepish, calm.
  - Costumes and hats: see `COSTUME` / `hat()` in the file.
- `kit.js`: clamp, lerp, ease (io/out/in/back), seg, pop, walk, run, shake, blink, lewisGun, truck, crate, wheat, sky, hills, fence, dust, speedLines, burst, bubble, wash, vignette, stampText
- `style.js`: INK, PAL, LINE, rng, stroke, fillStroke, grain, halftone, caption, mayhemMeter
- `map.js` (world-atlas TopoJSON): projector, pathOf, sea, land, coast, route, pin, stamp
- `sets.js`: mix, cached, blit, plane, gumTree, homestead, windmill, tank, shed, stook, rock, tuft, saltbush, cloud, ridge, bellTent, postsAndWire, wheatbelt, drawWheatbelt, wheatBand, haze, motes
- `cast.js` (Emu War): emu2, emuHeadCU, emuTop, act
- `pnw.js` (1859 San Juan): pig, flag, warship, cannon, conifer, snowPeak, logCabin, railFence, potatoPatch, potato, wedgeTent, pnw, drawPnw, shipCabin, office
- `prague.js` (1618): windowFrame, councilRoom, regentsTable, castleWall, skyline, dungHeap, angel, scroll, coatOfArms, flame
- `pastry.js` (1838 Mexico): toque, eyeshade, P, oneLeg, tricolour, eclair, cakeItem, eclairTray, crumbs, bakery, shelfCakes, basket, cakeStand, flour, pesoSack, miniBakery, claimForm, seesaw, horse, carriage, palace, throne, gate, sunsetSky, smokePuffs, dune, fortress, fieldTent, street, leg, coffin, spade, drum, candle, umbrella, bottleShip, calendar

Worked examples: `episodes/_direction_test.js` (the new kit, short) and `episodes/prague_window.js` (the quality bar
for direction).
