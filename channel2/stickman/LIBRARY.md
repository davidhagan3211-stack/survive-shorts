# STICKSCRIPT: write a wordless stickman short as choreography, not code

A story is ONE JSON file. `channel2/history/engine/stickscript.js` compiles it onto the reusable library: you never
write JavaScript. Validate with `node channel2/stickman/check.mjs STORY.json` (prints errors, warnings, and every time
label with its second). Fix until `"ok": true`.

## World (pixels)
Frame 1080x1920, 30 fps. Floor y = **1600**. Hero height 480 (legs ~230; a standing jump reaches ~250 px up).
`"world": {"kind": "room"|"city", "w": 1080-2400}`; `"palette": "dusk"|"candy"`. Room = warm interior; city = sky,
skyline, use `roof` props as the ground.

## Props (`"props": [...]`)
- `{"type":"box","x":cx,"w":,"h":}`: crate on the floor, top at 1600-h. `"wall"` is the same as a brick block.
- `{"type":"platform"|"shelf","x":cx,"y":topY,"w":}`: slab; an actor stands on it at y = topY.
- `{"type":"roof","x0":,"x1":,"y":topY}`, `{"type":"trampoline","x":,"w":}` (bounces on landings).
- `{"type":"balloon","who":id}` follows a hand. `{"type":"balloon","x":,"y":}` is fixed.
- KEY OBJECT `{"type":"item","kind":"cookie"|"jar"|"trophy"|"star"|"ball"|"donut","x":,"y":,"size":1,"glow":true,"do":[...]}`
  - `do` steps: `["hold",who,fromT,toT]` (in the hand), `["toss",T,x,y,dur,arcH]`, `["drop",T,y,dur]`.
- Grounded actors above the floor MUST stand on a prop top: check.mjs refuses "standing in mid-air".

## Cast (`"cast": [...]`, at most 14)
`{"id":"pip","look":"hero","x":200,"face":"r"}`.
- The hero = orange scarf. Use one.
- `"look":"clone"` = blue-grey side characters.
- Optional: `"h"`, `"y"`, `"t0"` (first move time), `"born":T` (pops in with a burst), `"gone":T`.

## Moves (`"moves": {"pip": [[name, ...args], ...]}`, run in order; durations d in seconds)
| move | args | notes |
|---|---|---|
| walk / run / sprint / sneak / shuffle | toX, d, {stop:"skid", toY, facing} | planted-foot gaits |
| idle | d, {expr, gaze:[x,y], base:pose} | breathing hold |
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
| mark | "label" | names the current time |
| until | "label" or "label+0.3" | idle until that time (sync with others) |

Time values anywhere: a number, a label, or `"label+0.4"` / `"label-0.2"`. Automatic labels:
- `ID.end`;
- `ID.<event>N`: the Nth event of that kind. Events are takeoff, land, plant, grab, bonk, trip, skid, thud, teleport. A ledge has takeoff + grab but no land.
- `end`.

Prefer `mark` for your own beats. `until` may only use labels of actors listed earlier in `cast` (or the same actor).

## Shots (`"shots": [...]`, contiguous from 0; each ends at `to`; the last should be `"end"`)
- `{"to":T,"cam":["follow",id,zoom,{dx,dy,ay,lag,lead}]}`: tracks with lag, shakes on landings.
- `["fix",x,y,zoom]`: still; (x,y) = world point at the frame centre. ay=0.45 puts it 45% down.
- `["move",[x,y,z],[x,y,z],"in"|"out"|"io"]`: eased push or pan over the shot.
- Shot options:
  - `"in":"whip"|"flash"|"iris"|"ink"`: transition in;
  - `"kick":T`: camera shake;
  - `"impact":T`: one-frame flash, at most 3 per film;
  - `"slowmo":[T,rate,dur]`;
  - `"handheld":6`;
  - `"focus":true`: speed lines.
- Zoom guide: 0.8 = wide room, 1.2 = medium, 2+ = close-up on a face.
- The hero's head must stay on screen in every shot (checked). Vary the shots: 0.8-4 s each.

## FX and sound
- `"fx": [["emote",T,who,"!"|"?"|"idea"|"sweat"|"hearts"|"anger"|"zzz",dur], ["rings",T,who], ["dust",T,who]]`.
- `"sound": {"music":[[T,"playful"|"tense"|"mystery"|"hit"|"stop"]], "sfx":[[T,name,gain]]}`.
  - SFX names: thump whoosh boing ding clonk pop tick drum skid oink creak splash bang birds chain horn thunder clink rip cheer stamp harp rewind.
  - Landings, takeoffs, bonks, trips and pop-ins already get sound automatically: add only story sounds.

## Story rules (Stickman Division)
1. Wordless, 25-35 s, no on-screen text. Frame 0 must already be striking: the hero mid-action, or the key object glowing.
2. ONE key object drives the plot. Each beat escalates, with a turn at ~60 % and a visual punchline in the last 3 s.
3. Physical comedy: anticipation, then the action, then the reaction. Let reactions breathe for 0.6-1.2 s, so it is not one move per second.
4. Momentum: leaps, vaults, wall kicks and ledges chain into each other. Land, then react, then move.
5. Keep the hero readable: side characters stand apart, at most 6 at once; the hero is never hidden.
