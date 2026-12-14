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
- `meter()`: retired (draws nothing). A story-specific counter only when it carries real information, drawn into the
  world (chalk tally, ledger), never a corner badge (rule 13).
- Composition audit: `node render_video.mjs SLUG WORDS x --audit out.json` lists text cut off/overlapping, several
  labels, any meter, too-dark or empty stretches with times; make_video.sh runs it and the gate fails what it finds.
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

## Character rig (NEW, stage 5): `engine/rig.js`
Spec patches to spread into `person()`; nothing in character.js changes.
- `view(yaw)`: 0 front, 0.5 three-quarter, 1 profile, 1.5 three-quarter back, 2 back (negative = facing left);
  `turnTo(t, at, dur, from, to)` animated turn; `TURNAROUND` (8 angles); `lookAt(p, target)` gaze.
  When: two people facing each other (0.6-1), a walk-away (2), a reveal turn (2 -> 0). Not: everyone at 0.
- `cycle(kind, t, speed, k, seed)`: walk, run, tiptoe, march, stagger, pace, breathe (full body, legs + arms + bob).
- `BODY`: sit, kneel, crouch, bow, lunge, lie, sprawl (poses with ground contact).
- `perform(t, at, perf)` plays an acting beat = keys `[[secs, pose, expr], ...]` with holds and eased blends;
  `GESTURES`: take, doubleTake, slowBurn, eureka, faint, triumph, sneakPeek, stomp, bowDeep, shrugOff, pratfall.
  When: one per key reaction; change durations and mix your own keys; the face changes with the body.
- `speak(expr, t, words, a, b)`: mouth flaps on the word times for a character "saying" a quoted line.

## Physics and physical comedy (NEW, stage 5): `engine/physics.js`
Closed-form (any frame renders alone). Returned impact times are SFX points and shake times.
- `ballistic(t, {t0, x0, y0, vx, vy, floor, e, mu, spin})` -> {x, y, rot, hits}: thrown hats, cakes, cannonballs, bouncing.
- `topple(t, at, {dur, to})`, `chain(t, at, n, {gap})` dominoes; `swing()` pendulum/signs; `wobble()` jelly settle;
  `impactShake(t, hits, amp)`; `slip(t, at, {h, dir})` banana-peel pratfall.
- `shatter(c, t, at, x, y, {kind: glass|wood|stone|paper|china, n, floor, power})`; `collapse(c, t, at, [x, y, w, h], {rows, cols, draw})`
  walls, towers, cake stacks; `rope(c, a, b, t)`.
  When: the story's turning point or a gag (max ~2 destruction moments per episode). Not: deaths or real violence
  as slapstick (serious moments get a darker grade, no comedy).

## Weather, water, fire (NEW, stage 5): `engine/weather.js`
- Storm: `flashAt(t, strikes)` + `lightning(c, t, strikes, x, y0, y1)`, `storm(c, t, {slant, ground})` slanted rain with
  splashes, `gust()` blown leaves/papers, `sway(t, x, strength)` for trees/flags/coats.
- Water: `waves(c, t, {y, amp, chop 0..1, cols, from, to})` layered sea (draw back layers, the ship, then front
  layers), `wavesY(t, x, o)` to float things, `bigWave(c, x, y, k)`, `splash(c, t, at, x, y)`, `ripples()`.
- Fire: `flame()`, `embers()`, `glow()`, `torch()`, `candle()`, `blaze(c, t, roofPoints)`; use with light.js darkness().
- Ground and sky life: `dustKick()` at running feet/hooves, `birds(c, t, {scatterAt})` (scatter on a bang).
  Rule: the weather matches the story (a storm is a dark sky, never sunny).

## Living environments (NEW, stage 5): `engine/life.js`
- `bgLife(c, t, {y, n, h, seed, kinds: walk|chat|sweep|carry|kid|dog|sit|idle, hats, spec, react: {at, look}})`:
  procedural background activity; `react` makes the street turn and gasp at a moment.
- `stall(c, t, x, y, {goods: fruit|fish|cloth|pots|bread|spice, col})`, `bunting()`, `dog()`.
  When: every outdoor wide shot that would otherwise be empty. Keep it small and behind the action (layers() haze).

## Audio-first choreography (NEW, stage 5): `engine/sync.js`
- `hit(api, word, sfx)`: the time of a spoken word with its SFX registered there; put the picture's contact on it.
- `lead(at, 0.2)` wind-up before the word; `accent(t, times)` pulses; `beats(bpm, a, b)`; `wordAt()`;
  `stresses(words)` natural hit points; `pauses(words, 0.35)` = where a held breath fits; `stagger()`; `cutsOn()`.
- `hitStop(lt, hits, 0.12)` as a shot's `time` option: the picture freezes on contact (sound runs on), then
  `rockBack(t, at)` for the one who was hit. Wind-up -> contact + hit-stop -> rock back -> recover.

Worked example of stage 5: `episodes/_stage5_test.js` (turnaround, double-take/triumph/pratfall, collapse +
glass + bouncing hat + dominoes, storm at sea, night fire, market with background life).

## Ships, frozen seas, horses (NEW, from the owner's ep86 board): `engine/naval.js`, `engine/animals.js`
- `manOfWar(c, t, x, y, L, {winter, frozen, flag: dutch|france|spain|plain, sails: 'set'|furled, list, seed, crew})`:
  a three-masted ship of the line with shrouds, ratlines, stays, yards, two gun decks, stern windows; winter = snow
  on yards and rails + icicles; frozen = ice collar. Show it HUGE from a low camera so it towers over people.
- `iceField(c, t, {y0, seed, cracks: [{x, y, at, len}], drifts, shore})` perspective sea ice; `crack()` grows from
  an impact with flying shards. `shipFlag()`.
- `railCrew(c, t, x0, x1, y, {n, s, snow, react: i -> {expr, pose: point|scratch|scope|shout|lean, look, turn}})`:
  sailors leaning over a rail reacting (the board's "character reactions").
- `steed(c, t, x, y, s, {gait: gallop|trot|walk|tiptoe|stand, expr: calm|determined|panic|smug|happy|confused|sneaky,
  socks, breath, sweat, rear, gaze, shabraque, rider(c, sx, sy)})`: an acting horse with a real gallop cycle;
  `hoofSpray()` snow/ice kicked up behind it.
Worked example: `episodes/_ice_board_test.js` (opening gallop over cracking ice under towering frozen ships; frozen
ship close-up; crew at the rail as cavalry trots up; horses tiptoeing in cloth socks, one slips).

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

## Stickman Division (2026-12-13, V2) - status: Tested (private PoC, not in production)
- `stickmove.js`: `actor()` choreography timelines.
  - Moves: walk / run / sprint / sneak / shuffle (planted feet, depth travel, backwards, skid stop), jump (anticipation, arc, flips, squash), hop, fall, tumble, skydive, slide, slip, climb, swing, hang, zip, crawl, squeeze, teleport, act.
  - `REACT` (17 full-body reactions), `POSES` (13).
  - Events (takeoff / land / skid / thud) for SFX and FX.
  - `drawActors` (depth sort, perspective, pop-in), `popBurst`, `cloneCascade` ("every time X, a Y appears").
- `stickset.js`: palettes (dusk, candy), skyGrad, sun, clouds, skyline (parallax, lit windows), room (one-point perspective, window view, lamp pool, rug, bulge), lightShaft, lightPool, facade, roof, washLine, trampoline, balloon, bunting, haze, rimGlow, contactShadow.
- Reference: `episodes/every_jump_clone.js`. Report: `empire/STICKMAN_DIVISION.md` (V2).
- V3 (2026-12-13, Tested on stills): stick.js `solid` + `knockout`; stickmove.js `leap` (physics-timed; stride/tuck/dive/star, flips, stick/roll/faceplant), `vault`, `wallKick`, `ledge`, `bonk`, `trip`, `getUp`, `follow` (camera operator), `spots` (crowd layout), `LOOK.hero/clone`. Review sheet: `episodes/stick_lab.js` (stills only).

## Stickman STICKSCRIPT (2026-12-13): choreography instead of code
- `engine/stickscript.js`: compiles a JSON story onto the library, so an episode needs no JavaScript:
  - cast, `[move, ...args]` lists, time labels (`mark`, `until`, automatic `id.land2`, `"label+0.3"`);
  - props (box/wall/platform/shelf/roof/trampoline/balloon, plus key items that can be held, tossed or dropped);
  - shots (follow/fix/move + whip, kick, impact, slowmo, focus), fx (emote/rings/dust), music and SFX (event sounds are automatic).
- `episodes/stickscript.js`: the generic player. Render with `node render_video.mjs stickscript WORDS OUT --story stickstories/X.json`.
- `channel2/stickman/check.mjs`: validates without rendering:
  - moves and arg counts, labels, NaN, duration;
  - support (no standing in mid-air), shot coverage and length;
  - hero on screen (sampled every 0.1 s);
  - also prints the time-label table and a render-time estimate.
- `channel2/stickman/LIBRARY.md`: the ~1.4k-token reference that a fresh writer context reads instead of the engine code.

## Stickman Stage 2 (2026-12-14) - status: Tested (stills: channel2/stickman/stage2/)
- `stickplus.js`: CAST (pip, vex, bo, hush, clone: style, height, gait offsets, reaction set, signature), `extend(A)` moves
  pickUp lift throw push highFive signature gravity (upside down on a ceiling) portal grow stretch, `ride()` (carried overhead),
  `joints()` (scale/upside-down aware), `camProxy()`, `drawCast()`.
- `stickkit.js`: set kits kitchen rooftops park lab course dimension; SOLIDS counter fridge table desk crate pillar machine
  bench hurdle stack wall (+ `breakAt` destruction); particles confetti sparks smoke splash; portalRing.
- `stick.js`: hats (headband, beanie), spiky hair, long coat, glowing eyes, bulk; gaze accepts a world point.
- `stickscript.js`: auto-director (emotes from reaction sets, dust, kicks, impact frames, music hits, carry pose, rings).
