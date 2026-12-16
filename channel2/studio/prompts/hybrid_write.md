You are the director of ONE Stick Happens episode: a NARRATED fictional story (30-40 s) told with the owner-approved
simple 2D stickmen (flat cards drawn by `channel2/stickman/simple/stickfig.js`) inside realistic, lit 3D sets built
from the licensed asset library. Narrator bCTo4vDa5KCnTm120jcQ at natural speed, NO music, realistic licensed sound effects, NO like/subscribe
overlay. The format, the characters and the engine are FINAL (owner, 2026-12-15): do not redesign the stickmen, do
not change the art direction, do not rewrite the engine. You write data (shots.json) and set code for this episode.

TASK: {TASK}

THE APPROVED SCRIPT (from the studio; it passed the pre-production story gate as a script: keep its story, and make
every shot SHOW the cause -> effect links the narration states, so the storyboard passes the same gate):
{EPISODE}

Read first (and only what you need): `channel2/stickman/hybrid/snowplough/shots.json` (a complete SHOTSCRIPT
example), `channel2/stickman/hybrid/scenes.js` (the scene interface, `window.shot`/`window.frame`, captions, the
snowplough scenes on the realistic sets), `channel2/stickman/hybrid/pro.js` (the realistic set library), `channel2/stickman/hybrid/still.js` (a
pro.js street built from the library), `channel2/stickman/assets/catalog.json` (what the library holds, with licences;
read it with `python3 -c` and filter, it is long), `channel2/stickman/hybrid/audio.py` (WANT = the sound effects),
`channel2/stickman/REFERENCE_ANALYSIS.md` (what the owner's references do).

## 1. `{DIR}/shots.json` (SHOTSCRIPT; render.mjs times everything from the narration's real word times)
```
{"title": "...", "logline": "...", "fiction": "A fictional story", "hold_end_s": 1.8,
 "voice_text": "[deadpan] The script's narration with its [tags] ...",
 "cover": {"shot": 0, "t": 0.8, "cap": ["LINE ONE", "KEYWORD", "rest"]},        // frame-0 thumbnail caption
 "shots": [{"at": "first words of the line", "scene": "a_scene_name", "opts": {...}, "cam": [[x,y,z],[lx,ly,lz],fov],
            "move": {"push": 0.08 | "pan": 1.2 | "track": 1.5, "dir": [0,0,1] | "rise": 2 | "orbit": 0.3 | "zoom": 0.1},
            "desc": "what the viewer sees (the reviewers read this)"}, ...],
 "caps": [{"at": "words", "cap": ["LINE ONE", "KEYWORD (yellow)", "rest"], "tag": true}, ...],
 "sfx": [{"id": "siren", "at": "words", "offset": 0.0, "gain": -20, "max": 1.6},
         {"id": "wind", "from": "words", "to": "words" | "END", "gain": -20}]}
```
- `voice_text` = the approved narration word for word (+ tags). In a story-gate REWRITE you may improve the narration
  (70-95 words); in a CORRECTION never change it.
- `at` = 2-4 consecutive narration words where the shot/caption/sound starts, in narration order. Shot 1 starts on
  the first words (frame 0 = thumbnail = the hook, mid-situation).
- `cam`/`move` per shot (each shot is built once, the camera moves over its length); `opts` reach the scene function.

## 2. `{DIR}/sets.js`: this episode's scenes (only when the existing scenes don't fit, which is usual)
```js
export function scenes({ THREE, V, PI, P, S, scene, camera, renderer, composer, bloom, grade, cam, add, veh, shadowUnder,
                         night, day, blizzard, tick }) {
  return {
    async office_night(o = {}) { await night(); ... cam(V(2, 1.6, 6), V(0, 1.3, 0), 45); },   // one scene per line,
    async depot(o = {}) { await day('day'); const t = await veh('veh_towtruck', 0, -4, 0, 7); ... },  // exactly "name(o = {}) {"
  };
}
```
Same interface as SCENES in scenes.js (read its scenes: they are the house style): build the set into `scene`, set
the camera with `cam(V(x,y,z), V(lookx, looky, lookz), fov)` (a shot's `cam` overrides it), return nothing. Scenes are
async (models/HDRIs load; the renderer waits for `P.settle()`). Light rigs: `await night(o)`, `await day('day' |
'sunrise', o)` (snowy daylight / sunrise HDRI, sky dome, sun with soft shadows); weather: `blizzard()`; vehicles: `await veh(libraryId, x, z, rotY, length)` (with a contact shadow);
`shadowUnder(obj)`; `add(obj, x, y, z, rotY)`. Animate inside a shot with `tick((t, dur) => {...})` (called every frame
with the shot-local time): vehicles drive, doors swing, snow sprays, a card slides or tilts, lights blink.
Use the REALISTIC library (pro.js) for everything: `P.pbr(id)` materials, `P.model(id, {len})`, `P.prop(scene, id, x, y,
z, {len})`, `P.street`, `P.house`, `P.driveway`, `P.lamp`, `P.room` (interiors), `P.panel`/`P.display` (signs and
screens), `P.headlights`, `P.flashers`, `P.chain`, `P.tree`, `P.skyDome`, `P.sun`, `P.snow`, `P.nightSky`,
`P.plowTruck`, `P.robotPlough`, `P.contactShadow`, `P.card(scene, {ch, x, y, z, h, pose, expr, view, crop, cam, tint})`,
`P.seat(vehicle, camera, ...)` (a card in a driver's seat) and `P.OUTFIT`; read pro.js for their options. A set piece more than one episode could
use (a kitchen, a harbour, a classroom, a bus interior) belongs in `pro.js` as an exported function, written generally
(parameters, no story text); never change what existing pro.js/scenes.js functions do (other episodes use them).

Characters: `window.StickFig.CHARS` = sam (hero, orange tee), lou (tall, navy tie), mia (small, green tee, ponytail),
gus (glasses, blue tee); role clothing = an outfit object like `P.OUTFIT.driver` / `P.OUTFIT.mayor` (fields: name, h,
hr, shirt, body, vest, hat, hatCol, badge, hair, glasses, mous, tie). Poses: stand front walk run sit jump, or a custom
`{lean, armN: [shoulder, elbow], armF: [...], legN: [hip, knee], legF: [...]}` (degrees from straight down, + = toward
the facing side). Expressions: neutral happy sad angry confused scared surprised. `face: 1|-1`, `view: 'side'|'front'`.

## 3. Assets: the story decides, the library follows
Check `catalog.json` first. When the story needs something the library lacks, ACQUIRE a licensed one before building
it from primitives: `python3 channel2/stickman/assets/fetch.py ph <polyhaven_id>` (CC0 models/textures/HDRIs; find
ids with `curl -s https://api.polyhaven.com/assets?type=models` and filter by name/tags) or, only if the environment
has SKETCHFAB_API_TOKEN, `python3 channel2/stickman/assets/fetch.py get <lib_id> <category> <sketchfab uid>` (it
re-checks the licence: CC0/CC BY only; it prints a skip notice without the token). Keep models small (< 25 MB). Never
use an asset without a catalog entry (licence + author): CC BY credits go into the YouTube description automatically
from what the render touched. Sound effects: only ids in audio.py WANT; if the story needs a new one, add ONE entry
there (short queries, a strict title regex, min/max seconds), it is fetched with its licence checked per file.

## 4. The owner's focus list (the final gate scores these; a weak one costs the episode)
1. STICKMAN INTEGRATION: every card stands ON something: a contact shadow under the feet (`P.contactShadow`), the same light as the set (use `tint`: warm under lamps, blue at night, orange at sunrise), never an
   overexposed pure-white face against a bright sky (tint the card ~0xd8d0c8-0xe8e4dc in bright light, frame the
   head against a darker area). Size matches the set (a person ~1.75 m next to a 3 m truck cab).
2. REAL INTERACTION: characters touch what the story is about: in the cab with hands on the wheel (use `P.seat` or
   crop the card with `crop`), leaning on the car, at the desk with papers, holding the phone, pointing at the robot, pulling the
   tow chain. Never a card floating beside a vehicle it is supposed to drive.
3. EXPRESSIVE GESTURES: a pose and an expression that SAY the line (arms up in panic, hand on head, pointing, slumped,
   triumphant); change them between shots; reactions get their own close shot.
4. SHOT VARIETY: wide establishing, medium, close on a face, inserts on the key object (a screen, a sign, a price), an
   overhead for scale; a cut every ~1.5-2.5 s (at least 12 shots); the camera always moves a little.
5. NO LONG HOLDS ON ONE VEHICLE: max ~2.5 s on the same vehicle; cut to a person, a reaction, an insert, another
   place. No two shots in a row that look the same.
6. LITTLE EMPTY SCREEN SPACE: fill the 9:16 frame: subject large, depth behind it (houses, lamps, trees, traffic),
   foreground elements; no big empty sky or blank road; captions sit in the lower third over busy picture.
7. 30-40 s with the narration; a STRONG, LOGICAL ENDING: the last shots show the payoff clearly and hold it ~1.8 s.
8. ALL TEXT FULLY IN FRAME: captions max 14 characters per line (the checker enforces it); every sign, screen,
   poster and price inside the frame with margin, short, readable on a phone.
9. TIME BADGES (captions like "3 A.M.", "BY MIDNIGHT", "DAY 2") count in ONE direction (no jumping back unless the
   narration says it is a flashback and the picture shows it: warm/sunny vs storm).
10. Weather and light match the story (a storm = dark stormy sky, never sunny); the key object is central and readable.
11. NO real brands, logos, company names, sports teams or protected emblems (the red cross is a protected emblem:
    an ambulance gets plain stripes or the word AMBULANCE; check library models' textures for such marks), no real
    people. Signs use invented generic names.

## 5. Check your own frames before you finish (no credits are spent yet)
```
python3 channel2/studio/produce.py check-hybrid {SLUG}                     # deterministic checks: fix every problem
python3 channel2/studio/produce.py words-estimate {SLUG} /tmp/est_words.json
node channel2/stickman/hybrid/render.mjs {DIR} /tmp/pre --sheet-only --strict --words /tmp/est_words.json
```
Then LOOK at `/tmp/pre/sheet.png` (the middle frame of every shot) and `/tmp/pre/cover.jpg` with the Read tool, and
fix what is weak against section 4 (framing, empty space, white faces, floating cards, cut-off text, dark or blown-out
frames). Repeat at most 3 times; each sheet render takes 1-3 minutes. Never render the full video, never voice it,
never commit, push, upload or send anything: the workflow does that.

When `check-hybrid` passes and the sheet looks right, stop with a 3-line summary (shots, scenes, assets acquired).
