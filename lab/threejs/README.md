# Three.js proof of concept: tornado (isolated lab, 2026-12-08)

The user asked (2026-12-08) to investigate Three.js as an animation engine for the studio, with an isolated 15-second
test: a character in a powerful tornado, delivered on Telegram, at no cost, with nothing public.
**No channel production uses this folder.** Nothing here is wired into any workflow. Pushing it triggers nothing.

| file | what |
|---|---|
| `tornado.js` + `tornado.html` | the scene: toon shading + outlines, a procedural character rig with a face system, an instanced funnel (1,500 cloud puffs + 520 base dust + 420 wall-cloud), 70 orbiting debris pieces + 8 scripted fly-bys (barn roof, lawn chair, tyre, gnome, a cow), rain, leaves, 26k wind-driven grass blades, a farm (house with lit windows + flapping shutters, barn, silo, windmill, poles with swinging wires, trees bending), lightning, bloom, vignette/grain, six camera set-ups with shake. Every frame is a pure function of time. |
| `render.mjs` | headless Chromium (the pre-installed Playwright, software WebGL via SwiftShader, no GPU) renders frame by frame and pipes into ffmpeg |
| `audio.py` | procedural sound (numpy/scipy, no samples): wind + howl, rain, thunder on every flash, whooshes per fly-by, humming, slide whistle, can clank, moo, creak + snap, landing thump + boing, birds |
| `tornado_poc.mp4` | the result: 15 s, 1080x1920, 30 fps, H.264 High 4.1 + AAC, 17 MB (iPhone-safe) |

Run: `npm i` here, then `node render.mjs --out out/tornado_silent.mp4`, `python3 audio.py out/tornado.wav`, mux with ffmpeg.
Quick look: `node render.mjs --w 360 --h 640 --every 15 --stills out/stills`.

Story (15 s): Gus waters one flower while a tornado fills the sky behind him -> notices, the hat goes -> runs, the
storm pulls him back -> clings to a fence post, flapping like a flag, a cow drifts past and stares -> the post rips out
and he is flung into the funnel -> calm: he lands head-first in a hay bale, the hat floats down onto his boot, and the
flower and watering can stand there untouched.

## Reference video (user upload)

A creator compares their flat 2D tornado with a Three.js test: toon-shaded low-poly desert, a funnel built from layered
dark cloud puffs, a simple round character, light shafts, a camera that moves through the scene. This PoC uses the
same techniques (stacked instanced puffs, toon gradient shading, moving camera) and goes further: lightning, rain,
debris, a full set, facial acting and a story.

## Measured results

| | Three.js PoC | And Then What (Blender EEVEE) | Never Solved studio (Blender Cycles) | Minute Mayhem (2D cut-out) |
|---|---|---|---|---|
| render speed | **0.55 s/frame at 1080x1920**, one 4-core machine (450 frames in 4 min 8 s, measured twice) | ~19 s/frame per runner at 720x1280 then upscaled; 60 s video = 40.6 min on 20 runners | ~13 s/frame per runner at *preview* quality | full productions 30-100 min end to end today (script, voice, gate, render together; render alone not separately measured) |
| 60 s video (estimate from the measured rate) | ~17 min on 1 runner, or ~1 min spread over 20 | 40.6 min, 20 runners | ~28 min for 34 s preview, 10 parts | (see above) |
| smoothness | 30 fps, every frame exact; no motion blur (could be added) | 30 fps | 30 fps | 30 fps, less motion per frame |
| visual quality | clean toon look, readable at phone size, rich atmosphere. Below Cycles: no global illumination or soft materials; the primitive-built character looks toy-like next to a sculpted, rigged one | Roblox look (on brand) | highest (GI, materials, locked look) | painted plates, simplest motion |
| cost | $0: Three.js (MIT), Chromium, ffmpeg, numpy/scipy, free runner or this container | $0 + ElevenLabs credits | $0 + credits | $0 + credits |

**Claude tokens (measured from this session's transcript):** building the PoC from nothing, with five rounds of
review, used 39 calls: 78k output tokens and 8.8M tokens in total, almost all of them cache reads of this long
session's context. That is a one-off build. A single And Then What video's writing passes use ~1.2M tokens (measured
today in creative-dryrun). Writing new JavaScript per video would be expensive. The efficient way to automate this:
a reusable Three.js library (characters, sets, motions, effects) driven by a small JSON shot plan that Claude writes,
the way `plan.json` drives the Blender engine. Per-video tokens would then be about the same as today.

## Assessment for automated daily production

- **Strong:** 25-35x faster per frame than our Blender renders, deterministic (frames can be split across runners and
  re-rendered individually), no GPU, no install beyond `npm i three`, and complex weather, debris and particles are
  cheap.
- **Missing before it could produce daily:** a character library (better: free CC0 glTF characters with real
  skeletal animation instead of primitives), set and prop libraries, voice-synced timing, captions, the like/subscribe
  overlay and a QC gate. In practice that is a new engine, built step by step.
- **Recommendation:** keep every channel on its current engine. Three.js is worth considering as an effects layer
  (storms, debris, crowds, particles) or a faster preview/animatic engine, and as a candidate look for a new format,
  only if the user approves building the library. Nothing is changed until then.
