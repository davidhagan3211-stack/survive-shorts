# Storytelling audit: why Stick Happens stories fail (2026-12-16)

Owner brief: "ANIMATION EMPIRE — STORYTELLING ENGINE OVERHAUL", phase 1. Evidence: every story the pre-production
story gate judged (studio state, `story_attempts`), the two text benchmarks (`channel2/studio/bench/`), the prompts
in `channel2/studio/prompts/`, and the five published episodes.

## The numbers

17 scripts reached the story gate. Scores: 52-76 (median 64). Only 2 passed the old 75 bar.
How often a check was failed by a majority of the three reviews:

| check | fails | what it means |
|---|---|---|
| logic | 15 / 17 | "why didn't they just...?": the cause-and-effect chain had a hole |
| would_watch | 12 / 17 | the reviewer would not finish it |
| clarity | 11 / 17 | a viewer could not follow it on one watch |
| stakes, escalation | 7 / 17 each | nothing important at risk; the problem did not grow |
| every_line_new | 5 / 17 | filler lines |
| payoff | 4 / 17 | the ending did not reward |
| hook | 3 / 17 | the opening was rarely the problem |

The openings were fine. The middles were broken: the mechanism, the reason to care, and the build-up.

## Root causes (in order of damage)

1. **Repetitive concepts from one template.** Every recent title is "The [Job] Who [Did One Odd Thing]" (crane
   driver, lifeguard, elevator operator, baker, guard, tow truck, lighthouse keeper). A profession plus a quirky rule
   is not a story: the rule has to be explained, justified and then made to cause consequences, and that chain is
   exactly where `logic` fails. It also produces the money/workplace stories the owner banned.
2. **The prompts taught that template.** The story spine's example hook was "A bus driver drove his whole route in
   reverse"; earlier script examples were about pay and replacement. Writers copy the example they are given.
3. **The reviewer pulled towards money.** The gate's logic check asked "who pays what, why". It rewarded
   transactional mechanisms and punished physical, visual ones.
4. **One formula for everything.** The spine prescribed one structure (hook, rule by 6 s, 2-3 escalations, reversal).
   Mysteries, rescues, races and emotional stories need different shapes; forcing them into a "rule + escalation"
   shape made them contrived.
5. **One writer voice.** A single prompt wrote every story, so every batch sounded alike. The 10-engine list in the
   concept prompt helped variety on paper, but the same voice wrote them all.
6. **Asset bias.** The visuals check asked for "detailed environments, objects or vehicles", and earlier rules
   listed the kit's sets. Writers chose what is easy to render (vehicles, workplaces), not what is entertaining.
7. **Noisy scoring.** One script scored 64-74 across single reviews. Three reviews with the median now smooth this,
   but the reviewer still gave a number more than a diagnosis: it did not say where attention drops.
8. **No audience signal.** One hybrid story is published (ep93) and no retention data is recorded for it. There is
   nothing yet to learn from; rules must not be made from it.

Not the main problem: the hooks (rarely failed), the narrator, the animation. Fast editing cannot fix a story whose
middle does not follow.

## What changes (the storytelling engine, `channel2/storyroom/`)

- `KNOWLEDGE.md`: the permanent knowledge base (principles from the approved references, several story shapes, the
  seven writer lenses, the reviewer's rubric, banned patterns, calibration examples).
- Seven writer lenses (comedy, mystery, adventure, suspense, emotional, invention, extraordinary situation) as
  structured passes in one generation call, each with its own shape and ending type; concepts are judged on
  entertainment, never on what the asset library has.
- The reviewer now names the exact moment attention drops, the lines to cut, what is predictable, whether the
  ending rewards the viewer, and why the story deserves production. Logic is judged as cause and effect, not money.
- A persistent story bank (concepts, reserve scripts, published and rejected history, duplicate detection).
  Daily production takes an approved script from the reserve instead of writing one in a hurry.
- Audience intelligence: each produced story is tagged (lens, shape, hook type, ending type, runtime); retention is
  joined to the tags, and patterns are reported only once a group has enough videos.
