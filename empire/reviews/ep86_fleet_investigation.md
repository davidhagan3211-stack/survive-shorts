# ep86 "A Fleet Was Captured by Cavalry": what the production actually used (2026-12-13)

Owner score ~68/100; gate creative 66 (v1) and 70 (v2); v2 facts_ok false (unsupported "the captain talked");
status `review`, not published. Evidence: GitHub runs 49138843652 (v1) and 49140651063 (v2), their film-job logs,
the committed `episodes/fleet_captured_by_ep86.js` (447 lines) + `engine/fleet.js` (176 lines, made by this
production), the v2 artifact (sheet.png, gate.json) and a composition audit of the committed code with its real
words.json (render_video.mjs --audit, no full render).

## When it ran, on what
| | v1 | v2 (picture-only correction) |
|---|---|---|
| run / commit | 49138843652 on main `b651379` (17:11 UTC) | 49140651063 on main `a6f357c` (17:28 UTC) |
| engine | stages 1-4 (stage 2 deployed 16:27, stages 3-4 before 17:11) | same |
| NOT available | stage 5 (rig, physics, weather, life, sync), naval.js, animals.js, the composition audit, rules 21 and the retired meter: all made after or not yet on main | same |
| film stage usage | $1.90 API-equivalent, 13.5 min (token fields under-counted: a late background-task turn) | 26 turns, 7 min, $0.65 |
| gate | creative 66 | creative 70, facts_ok false |

So ep86 did NOT start before stages 1-4; it started before stage 5 and the ship/horse kit.

## Each available capability: selected? rendered? helped? overridden?
| capability (stage) | selected (calls in the episode) | rendered (where) | effect | overridden by an old habit? |
|---|---|---|---|---|
| episode scaffold, meter only via meter() (2) | yes; meter() x2 | meter at 29.6-30.3 s and 46.8-48.8 s (audit) | owner still saw a "persistent meter" | the rule allowed 2-4 beats -> now retired completely |
| camera: camOn/camMove/camAt, kick, handheld (2) | 3 / 22 / 44 / 2 / 2 | every shot | moves exist, but framing repeats (ice + distant ships ~10 shots) | yes: same wide layout reused |
| backdrop() (2) | 18 calls: dawn x13, sunburst x2, night x2, sunset x1 | most exteriors | generic gradient/radial skies, "repetitive radial backgrounds" | yes: variety cap (2 per kind) was only a prompt rule, not checked -> now a gate check |
| interiors room() + foreground() (3) | 3 / 5 | tavern + council room 31-36 s | better than flat walls, still "basic" | partly |
| light: darkness/pool/grade/silhouette (3) | 2 / 5 / 4 / 1 | night cavalry 14-18 s | made the scene unreadable (audit: too dark 14.6-16.3 s) | rule 20 told it "suspense = darkness + silhouettes" -> rewritten: subject stays lit |
| duo() (3) | 2 (handshake, argue) | ~38-44 s | readable two-shots; acting standard | no |
| act()/place(), crowd() (2) | 2 / 3, crowd 1 | few shots | "limited character acting" | yes: stage-2 arm poses only (full-body perform() not yet available) |
| motion.js (4) | spring 2, knockOff 1, focusLines 1; layers 0, impactFrame 0, steps 0 | small | no multiplane depth used | not selected |
| mapfx.js (4) | 0 | - | v1 used a map + icons (gate: replace by action) | - |
| horses | pastry.js horse() x6 (stiff 2-segment legs) + improvised fleet.js horseLeg/horseHead | 19-24 s legs-only frames | "awkward anatomy", "legs-only compositions" | no horse rig existed; the film invented limbs |
| ships | fleet.js iceShip x11 (small, distant) | most exteriors | "repetitive ship compositions" | no ship-of-the-line asset existed |
| labels: badge()/stampText | 6 / 5 | 33-36 s two labels at once; 50-53 s text cut off (audit) | "overlapping labels" | no automatic check existed |

## Root causes and the permanent fixes (branch, stage 6)
1. Rules without checks: variety, one label, meter -> automatic composition audit in every build + gate checks
   (`composition_problems`, failure kind "composition"), so they can no longer be broken silently.
2. A rule that pushed darkness -> rule 20 rewritten (lit subject, ambient <= 0.45); the audit fails dark stretches.
3. Missing rigs -> `animals.js steed()` (real gaits, faces) and `naval.js manOfWar()` (towering ships); rule 21: no
   improvised limbs, no legs-only frames.
4. Meter -> retired (draws nothing); story counters only when informative, drawn into the world.
5. Unsupported narration -> the script must speak legends as legends; the gate treats an unsupported claim as a FACT
   failure, not a minor note.
6. Whole-film regeneration for small faults -> corrections change only the shots in the failed time ranges.
None of these is "Verified in production" until a real episode uses them and is judged better.
