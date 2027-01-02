# The Bad Decisions Club (private development)

An original adult 3D sitcom, proposed to replace Stick Happens. Isolated: nothing here is used by, or changes, any live channel.
Files: `CHARACTER_BIBLE.md`, `manifest.json`, `PROVENANCE.md`, `engine/`. Preview pictures and the two briefs are not committed:
this repository is public. Gates: owner approval of the designs -> voices -> demo -> pilots -> only then automation.

## Audit (2027-01-01)
**Verified**
- Stick Happens is paused; no job or queue is active. The pause is the only brake: the saved setting that allows public posts is still on.
- The new branch has no workflow, so it cannot publish or spend.
- The free GitHub runners and this container have no graphics card. The ship episode took 131 runner-hours (226 s per frame at 1080x1920), 9.8 h on 14 machines, $0.

- New style, measured: one finished 1080x1920 still at 48 samples takes 293-352 s alone on 4 CPU cores; building a scene 16-28 s. **Estimate** at 24
  samples: about 200 s per frame, so a 10 s demo at 30 fps = about 17 runner-hours (1-2 h on 14 free runners) and a 65 s episode = about 108 runner-hours (about 8 h). $0.

**Known picture faults (r2):** faint scratch pattern in the dark flat window (noise), Ruth's crossed hands lie flat instead of tucking in, beard and
hairline edges slightly jagged close up.

**Unknown**
- The ElevenLabs balance: our key may not read it.
- Whether a voice-driven mouth looks natural on these faces. Nothing here has moved yet.

**Kept from Stick Happens:** segment rendering on free runners, checkpoints, licensed sound sourcing, the voice-first mix, captions, Telegram
studio, quality gate, publisher, cost records. **Replaced:** characters, sets, narrator, story format. **Missing and new:** lip movement,
fingers, conversation staging, two-way reactions.

## Revision 3 (2027-01-02)
Revision 2 was rejected. `engine/toy.py` builds the new actors on the **same** skeleton, poses and face controls (`body.py`, `face.py`), so nothing of the rig was
thrown away. `engine/gaz3.py` holds the three versions of Gaz and the living room. Beards and moustaches are solid pieces that follow the mouth.
`python still.py -- gaz_a out.png 48 1080` (also `gaz_b`, `gaz_c`, and `_close`). Still unproven: any of it in motion.

## Animation (2027-01-02)
`perform.py` is the acting system for any voice and actor: keyed moves with easing and overlap, lip shapes from exact sound times (closed lips on m/b/p, lower lip
on f/v, tongue on th/l), blinks per character, eye darts, breathing, nods on stressed words, props glued to hands. `demo1.py` is the scene, `script_demo1.py` the
words and cuts, `shoot.py` the resumable frame renderer, `mix_demo1.py` the sound, `voice_temp.py` the free temporary voices. A paid voice later only has to
deliver the same `lines.json` (sounds + times). Steps: voice_patch.py -> voice_temp.py -> mix_demo1.py -> shoot.py (4 parts in parallel) -> ffmpeg.

## Pilot 1 and the automatic sound chain (2027-01-02)
`pilot1.py` holds only words, pauses, effects and picture notes. `sound.py` measures the real takes, places every line and effect, makes the sounds itself (no samples),
mixes, and writes word-timed captions in the speaker's colour. `lines.json` feeds the lip-sync. Changing a voice or a line re-times everything.

## Engine: what exists and what is planned
| Part | State |
|---|---|
| `geo.py` sculpting and materials, `face.py` face, `body.py` body, clothes, hair, `cast.py` all numbers | works for stills |
| `acting.py` 12 shared expressions; `sets.py` flat, pub, cafe, reception; `sheets.py`, `still.py` | works |
| Skeleton: spine, two-bone arms and legs, wrists, five three-joint fingers, planted feet | works in motion in demo 1; walking is not built yet |
| Lip movement: mouth shapes from exact sound times (`perform.py`) | works |
| Performance layer: blinks, eye darts, listening, overlap, each character's timing | works |
| Cloth and hair that swing | not planned for the demo; clothes follow the body |

Commands (Blender as a Python module): `python still.py -- flat out.png 48 1080`, `python sheets.py -- expr gaz OUTDIR 14 420`.

## Demo benchmark plan (phase 4, after approval)
8-12 s, Finn and Gaz in the flat: a two-shot, two close-ups, one prop passed by hand, someone sitting or standing up, an interruption, and a
late Gaz reaction. Pass = lips match the words, feet and hands do not slide or pass through things, each character is recognisable
with the sound off, and the owner laughs. Low-resolution motion test first; the full render only if that passes.
