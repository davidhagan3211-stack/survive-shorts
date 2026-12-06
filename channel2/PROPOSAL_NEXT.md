# Next proof of concept: recommendation, method and budget (2026-12-06, for the user's approval)

Nothing paid starts until the user approves. Paid steps are listed separately below.

## Recommendation: "Every Time You Sneeze, You Teleport" (`stories/sneeze/STORY.md`)

- **The strongest scroll-stopper.** One sentence and one picture: sneeze → POOF → gone. It needs no set-up.
- **A self-teaching pattern with escalation.** Seven places in 40 s: classroom → ice → desert → wedding cake →
  volcano → kitchen → under the table. Every repeat adds one new place, one joke and higher stakes (up to deadly
  danger).
- **Kit is active and clever.** He tries to hold it in, then works out the rule from planted thought bubbles and
  uses it to get home.
- **A rewarding ending + a button.** Home, Mum's deadpan "You're late", then the dog vanishes.
- **The opposite of Episode 001.** Bright, funny, full of personality. It proves the channel isn't "dark doors".
- **The cheapest to make well.** Almost all of it is stills, pose swaps, thought bubbles, sound words and impact
  frames. Only 2 moments might deserve video (the cake splat, the volcano wobble).
- Internal score on paper: about 90/100 (rubric in CREATIVE_GUIDE.md). It will be re-scored on the animatic.
  This is our judgement, not a prediction.

The runners-up, if the user prefers:
- "The Button That Wasn't There Yesterday" (~87, the cheapest of all, a parrot sidekick, a scare);
- "The Island That Sinks Every Night" (~86, the most wonder, the longest at ~46 s).

## How it gets made with simple illustrated techniques

| step | what | cost |
|---|---|---|
| 1 | **Free animatic.** Placeholder frames, either the CPU artgen (FLUX.1-schnell on free GitHub runners) or composited sketches, and/or existing Kit keyframes as stand-ins. Timing from `est_words.py` (no voice credits). POOF/SPLAT/thought-bubble overlays, simple moves, the full cut, sent to Telegram | free |
| 2 | **Creative score + viewer-interest audit** on the animatic (target ≥ 85). Fix the story and shots until it passes. **The user approves the animatic** | free |
| 3 | **Kit keyframes.** About 36 shots' worth of FLUX.2 klein edits from `character/master_ref.png` + set references, 2 options each (~72 images), named expressions | **GPU, paid** |
| 4 | **Narration.** One ElevenLabs take with the approved Channel 2 narrator (Brian); Mum's two words in the same take | ElevenLabs credits (~600 characters) |
| 5 | **Optional motion.** Wan I2V for at most 2 shots (cake splat, volcano wobble), only if the stills version feels flat | **GPU, paid** |
| 6 | **Assembly.** A still-based extension of `assemble_ep.py` (per-shot still / pose swap / move / overlay / clip), pop captions, a comedy soundscape (new `sound.py` events: poof, splat, sneeze build-up, camel, penguin), a lighter `music.py` mood | free |
| 7 | **Second audit** on the real cut (score, second-by-second, mute test), then **Telegram delivery** with actual cost and time. No publishing | free |

## Budget (estimate; RunPod prepaid balance only, all existing safeguards active)

| item | estimate | proposed ceiling |
|---|---|---|
| keyframes (~72 FLUX.2 klein images, ~16 s each + model load, RTX 3090/A4500 at ~$0.22–0.30/h) | ~$0.12–0.18 | $0.35 |
| optional clips (≤ 2 Wan clips + one model download) | ~$0.06 | $0.20 |
| **GPU total** | **~$0.20–0.25** | **$0.55** |
| narration | one take, ~600 ElevenLabs characters from the existing plan | no purchases |
| everything else (animatic, compositing, captions, sound, music, assembly, Telegram) | free | – |

- Time: animatic half a day; keyframes ~1 h of GPU + review; voice minutes; assembly and audit a few hours.
- Episode 001 actual spend for comparison: $0.826 GPU (not the creative standard; see
  `stories/door/FAILURE_ANALYSIS.md`).

## Asked of the user

1. Approve the new direction (`CREATIVE_GUIDE.md`).
2. Choose the proof-of-concept story (recommended: Sneeze).
3. Approve starting the **free animatic** for it.
4. Paid steps 3–5 wait for a separate approval after the animatic. The proposed GPU ceiling is $0.55.
