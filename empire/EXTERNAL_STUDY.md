# Section-21 study: Lemo Opuscar and Video ShotCraft (2026-12-13, reference only; nothing installed or run)

Both repos were shallow-cloned into a scratch folder and only their Markdown was read: no scripts, packages,
hooks or skills ran. Registry status: both are **REFERENCE_ONLY**.

| | Lemo Opuscar | Video ShotCraft |
|---|---|---|
| upstream / commit | lemomo-ai/lemo-opuscar @ 439b98a (2026-11-26) | Vincentwei1021/video-shotcraft @ a05b9b1 (2026-12-13) |
| licence | code MIT; docs CC BY-NC 4.0 plus an explicit extra permission to follow and adapt the docs for your own films, commercial ones included; films you make are yours | Apache-2.0 (shot cards keep their own ATTRIBUTION.md) |
| what it is | 100+ code-driven film styles (Python/JS) plus a directing method (DIRECTOR.md, TECHNIQUE.md); `comic-history` and `map-explainer` styles are the closest to us | Remotion product-promo kit: 124 shot "recipe cards", a template, a 6-stage workflow; aimed at web/app product videos |
| dependencies if adopted | Python + Node toolchains, optional TTS/music packages | Remotion (check its company licence before any commercial use), React, Freesound |
| decision | adopt the **principles** (below) in our own words; no code needed: our engine already covers the drawing | adopt a few **timing principles**; no Remotion: our Canvas engine does the same job |

## Principles adopted (now STYLE_GUIDE rule 19 + the direction kit)
- Judge in this order: sound, rhythm, camera, directing; nice frames come last. (Lemo)
- Pick a benchmark per episode: what to learn, what not to take. Write 3 candidate structures; the first idea is usually
  a cliché. (Lemo)
- One signature shot that only the medium can do, at the emotional peak. (Lemo)
- At least four different camera moves; at key moments the subject fills >= 1/3 of the frame height. (Lemo)
- Vary the pace: one acceleration, one held breath; give gags time to read; hold text long enough. (Lemo; ShotCraft:
  every key beat must "breathe", >= 1 s holds; feedback always asked for slower, never faster)
- Anticipation, action, follow-through; blend poses with easing, never switch a pose inside an `if`, except a
  deliberate one-frame comic pop. (Lemo) -> use `anticip()` and interpolate between `act()` poses.
- "Not the demo again": compare against the previous work on 6 axes (structure, opening, signature shot, camera path,
  score shape, ending) and change at least 4. (Lemo) -> our anti-repetition rule against the last 3 episodes.
- Sound: every visible action has a sound; two near-silences before the turn; J/L-cuts. (Lemo) -> backlog for audio.py.
- One motion idea per shot; a technique is the hero only once per film; whole-frame impacts at most ~3. (ShotCraft)
- Deterministic rendering: seeded randomness only. (both; we already do this with `rng(seed)`)
- An independent final review with fresh context, with frame-numbered evidence. (ShotCraft; our gate.py already does it)
- Common failures to check: subject too small or at the edge; colour on the same colour; captions over the subject;
  gags too fast; blank frames in transitions; effects that don't follow the camera. (Lemo)

## Added to the engine from this study
- `freeze(at)`, `slowmo(at, rate, dur)` (shot option `time`) and `crashZoom(...)` in `engine/direction.js` (ShotCraft
  "speed-ramp-freeze" and "crash-zoom-punch" ideas, written from scratch for Canvas).

## Not adopted
- Remotion, Freesound tooling, Lemo's Python render stack, TTS paths (we keep Joey on ElevenLabs).
- Their styles' look: our visual identity stays.
- Next candidates per the brief: librosa (music beats; we have no licensed beat-driven music yet, so low value now)
  and React Three Rapier (3D physics; town-story-engine only, needs its own session).
