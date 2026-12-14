# STICKSCRIPT: write a wordless stickman short as choreography, not code

A story is ONE JSON file. `channel2/history/engine/stickscript.js` compiles it onto the reusable library: you never
write JavaScript. Validate with `node channel2/stickman/check.mjs STORY.json` (prints errors, warnings, and every time
label with its second). Fix until `"ok": true`.

## World (pixels)
Frame 1080x1920, 30 fps. Floor y = **1600**. Hero height ~530 with the big head (legs ~230; a standing jump reaches ~250 px up).
THE LOOK (owner-approved, fixed): simple stickmen in illustrated GRAYSCALE worlds; colour only on the cast's tees, the
key object and lights. `"world": {"kind": K, "w": 1080-2400}`. K = one of the approved worlds:
`forest` (trail, trees, mountains; `"night": true` = moonlit) `river` (riverbank, snowy mountains, mist; `"night": true`)
`house` (calm daytime interior: window, pictures, door) `nightroom` (night interior, moonlit window; one warm light at
`"light": [x, y]`, put a table + `candle` there) `street` (city at night: warm windows, street lamps every ~1100 px).
Furniture props are drawn in grayscale automatically. Never repeat the previous episode's world. No impact frames, no
speed/focus lines (refused by check.mjs).

## Props (`"props": [...]`)
- SOLIDS (stand on top at y = 1600-h): `{"type":T,"x":cx,"w":,"h":}`, T = `crate` `counter` `fridge` `table` `desk` `bench`
  `pillar` `machine` `hurdle` `stack` `wall` (`box` = crate). Add `"breakAt":T` and it bursts apart at T (chunks, dust,
  bang, camera kick; standing on it after T is refused).
- `{"type":"platform"|"shelf","x":cx,"y":topY,"w":}`: slab; an actor stands on it at y = topY.
- `{"type":"ceiling","y":Y}`: needed by `gravity` (actors walk on it upside down at y = Y).
- `{"type":"portal","x":,"y":,"col":"#7df9ff"|"#ff5ac8","from":T,"to":T}`: a standing portal (the `portal` move draws its own).
- `{"type":"roof","x0":,"x1":,"y":topY}`, `{"type":"trampoline","x":,"w":}` (bounces on landings).
- `{"type":"balloon","who":id}` follows a hand. `{"type":"balloon","x":,"y":}` is fixed.
- KEY OBJECT `{"type":"item","kind":K,"x":,"y":,"size":1,"glow":true,"carry":"front"|"overhead","do":[...]}`;
  K = cookie jar trophy star ball donut gem potion key crown remote candle map letter gift.
  - `do` steps: `["hold",who,fromT,toT]` (in the hand: the holder's arm carries it automatically), `["toss",T,x,y,dur,arcH]`, `["drop",T,y,dur]`, `["hide",T]` (vanishes).
  - Item times MUST be labels (e.g. `"sam.pick1"`, `"gus.throw1"`, a `mark`), never numbers.
- Grounded actors above the floor MUST stand on a prop top: check.mjs refuses "standing in mid-air".

## Cast (`"cast": [...]`, at most 14): the RECURRING CHARACTERS (original; owner-approved, same every episode)
`{"id":"sam","look":"sam","x":200,"face":"r"}`; optional `"y"`, `"t0"`, `"born":T` (pops in), `"gone":T`.
| look | who | silhouette | personality | reactions (auto emotes) |
|---|---|---|---|---|
| `sam` | **Sam**, the hero (always the hero) | orange tee, two hair strands | curious, brave, a bit unlucky | sweat on falls, hearts on wins |
| `lou` | **Lou** | tall, plain white body, navy tie | proud, bossy, easily annoyed | anger on falls |
| `mia` | **Mia** | small, green tee, ponytail | quick, clever, mischievous | laughs |
| `gus` | **Gus** | round glasses, blue tee | anxious, kind, reacts a beat late | ? on surprises |
| `clone` | extras | | | |
Each look has its own height and gait automatically. Give the side characters wants of their own. Acting comes from
`"expr"` on poses/idles: happy sad angry confused scared surprised (plus neutral); every beat shows one.

## Moves (`"moves": {"sam": [[name, ...args], ...]}`, run in order; durations d in seconds)
| move | args | notes |
|---|---|---|
| walk / run / sprint / sneak / shuffle | toX, d, {stop:"skid", toY, facing} | planted-foot gaits |
| idle | d, {expr, gaze:[x,y] (a world point to look at), base:pose} | breathing hold |
| pose | d, poseName, {expr} | stand crouch squat wide star cheer point shrug handsHips tiptoe salute sit brace |
| face | "l"/"r" | instant turn |
| react | name, d | shock doubleTake laugh cheer panic facepalm think idea gulp freeze sneeze proud wave sigh windmill |
| leap | toX, toY, {apex, shape:"stride"/"tuck"/"dive"/"star", flip:1, land:"stick"/"roll"/"faceplant", expr, landExpr} | real gravity; best jump |
| jump / hop | toX,toY,{d,h,flip} / d,{h,dx} | simple jump / small hop in place |
| vault | ox, oy, toX, {d} | hand-plant over an obstacle (top oy) to the same floor level |
| wallKick | wallX, toX, toY, {plantY, apex} | run at a wall, kick off it, land on toX,toY |
| ledge | edgeX, edgeY, {d, hold, mantle} | jump, catch an edge, mantle up: ends standing at (edgeX, edgeY) |
| climb | toY, d, {wallX} | hand-over-hand |
| bonk / trip / getUp | d / toX / d | head bump; trip and fall flat (toX = where he lands); stand up |
| slip / slide / tumble / fall | d / toX,d / vx,vy,d / toY,d,{toX} | comedy falls |
| swing / hang / zip | px,py,len,a0,a1,d / px,py,d / x1,y1,x2,y2,d | rope, bar, zipline |
| squeeze / crawl / teleport / skydive | d / toX,d / x,y,d / d,{drift} | |
| wait | d | = idle |
| pickUp / throw / push / highFive | d (each ~0.7-0.8) | events pick, throw, push (moves 70 px), clap: use their labels for items and victims |
| lift | d, {heavy:true} | arms overhead (carry a big item: `"carry":"overhead"`) |
| ride | carrierId, d | carried overhead by an actor listed EARLIER in cast (who should `lift`/walk meanwhile) |
| gravity | toY, d | falls UP onto a ceiling at toY and stands upside down; again = back down to the floor. Faces the other way after |
| portal | toX, toY, d | dives into a portal, pops out at (toX, toY); events portalIn, portalOut (rings drawn automatically) |
| grow | factor, d | grow (2) or shrink (0.5) and stay that size; grow 1 = back to normal |
| stretch / signature | d / d | rubber-band wobble / the character's own reaction (Sam idea, Lou proud, Mia laugh, Gus think) |
| mark | "label" | names the current time |
| until | "label" or "label+0.3" | idle until that time (sync with others) |

Time values anywhere: a number, a label, or `"label+0.4"` / `"label-0.2"`. Automatic labels:
- `ID.end`;
- `ID.<event>N`: the Nth event of that kind. Events are takeoff, land, plant, grab, bonk, trip, skid, thud, faceplant, teleport, pick, throw, push, clap, lift, portalIn, portalOut, grow, boing. A ledge has takeoff + grab but no land.
- `end`.

Prefer `mark` for your own beats. `until` may only use labels of actors listed earlier in `cast` (or the same actor).

## Shots (`"shots": [...]`, contiguous from 0; each ends at `to`; the last should be `"end"`)
- `{"to":T,"cam":["follow",id,zoom,{dx,dy,ay,lag,lead}]}`: tracks with lag, shakes on landings.
- `["fix",x,y,zoom]`: still; (x,y) = world point at the frame centre. ay=0.45 puts it 45% down.
- `["move",[x,y,z],[x,y,z],"in"|"out"|"io"]`: eased push or pan over the shot.
- Shot options:
  - `"in":"whip"|"flash"|"iris"|"ink"`: transition in;
  - `"kick":T`: camera shake;
  - `"slowmo":[T,rate,dur]`;
  - `"handheld":6`;
- Zoom guide: 0.8 = wide room, 1.2 = medium, 2+ = close-up on a face.
- The hero's head must stay on screen in every shot (checked). Vary the shots: 0.8-4 s each.

## FX and sound
- `"fx"`: `["emote",T,who,"!"|"?"|"idea"|"sweat"|"hearts"|"anger"|"zzz",dur]`, `["rings",T,who]`, `["dust",T,who]`,
  `["stars",T,who]` (dizzy), `["confetti"|"sparks"|"smoke"|"splash",T,who or [x,y]]`.
- `"sound": {"music":[[T,"playful"|"tense"|"mystery"|"hit"|"stop"]], "sfx":[[T,name,gain]]}`. A `hit` is a stinger and
  silences the bed: put the next mood right after it.
  - SFX names: thump whoosh boing ding clonk pop tick drum skid oink creak splash bang birds chain horn thunder clink rip cheer stamp harp rewind.
  - Moves already make their sounds: add only story sounds.
- AUTO-DIRECTOR (free; your own fx win): each character's emote after falls and bonks, dust, camera kicks on hard landings
  and breaks, a music hit on big falls, carry poses, portal rings.

## Story rules (owner-approved direction: simplify the characters, not the storytelling)
1. Wordless, 24-34 s, no on-screen text. Frame 0 must already be striking: a face reacting close, or the key object.
2. ONE key object (in colour) drives the plot. Setup, want, obstacle, escalation, a turn at ~60 %, a visual punchline or
   a warm emotional payoff in the last 3 s. Any genre: everyday comedy, adventure, mystery, emotional, extraordinary.
3. Acting: every beat shows an expression (`expr`) and body language. Anticipation, then the action, then the reaction;
   reactions breathe for 0.6-1.2 s, so it is never one move per second.
4. Movement chains: land, then react, then move. Physical comedy lands with a setup and a reaction.
5. Keep the hero readable: side characters stand apart, at most 6 at once; the hero is never hidden.
6. QUALITY LINT (check.mjs refuses until fixed): >= 2 camera kinds, >= 3 music cues, a react/signature within 2.5 s of
   every fall or bonk, item times as labels, >= 1 side character, an opening shot that is not a plain wide, Sam as the
   hero, the approved cast and worlds only, no impact frames or focus lines, no overlay / CTA / text, Sam >= 320 px
   tall in most shots. Never a like/subscribe overlay.
8. Build only what the library draws: the key object is one of the items above; no weather, vehicles or objects it lacks.
   Cuts are hard cuts in the approved worlds (`in` transitions are ignored).
9. Spacing: characters stand >= 150 px apart unless they touch on purpose (a hand-off, a lift, a hug), never in a pile.
7. Calm, readable direction: open close (zoom >= 1.2) on a face or the key object; mid shots for acting; a wide only to
   establish (< 2 s); push in (`move`) on reactions; at most one slowmo; whip cuts sparingly.
