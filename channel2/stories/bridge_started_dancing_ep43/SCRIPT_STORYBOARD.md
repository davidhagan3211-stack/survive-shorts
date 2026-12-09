# What if a bridge started dancing while you drove across? Script + storyboard (ep43)

Channel 2, auto-approved within the monthly limits (about 750 credits, $0 cash). Same method as the baseline: the
cut-out hero on painted plates, with car, cables, water, crowd and in-scene effects drawn in code, timed to Joey's take.

## Script (134 words, about 57 s)

> The road under you is rippling like a ribbon. You're still on the bridge. It's 1940, Tacoma Narrows, and the wind is only about forty-two miles an hour. Your car slams into the kerb, so you climb out and crawl. The tower is about a hundred and fifty yards away. One side of the road lifts, then the other, up to twenty-eight feet. They call it Galloping Gertie. The deck is long, shallow, and weak against twisting. Once it twists, that motion changes how the wind pushes it, and each swing feeds the next. A swing that pushes itself. At 11:02, a six-hundred-foot chunk of road tears free and falls into the Narrows. Your car goes with it. Engineers now test bridges in wind tunnels. Gertie's lesson? The wind doesn't have to be strong.

(Exact words in `plan.json` with the audio tags.)

## Fact table

| claim | what the sources say |
|---|---|
| 1940, Tacoma Narrows, wind about 42 mph | WSDOT: wind 38 mph at 7:30 a.m., about 42 mph near the east end about two hours later (collapse day, 7 Nov 1940). |
| Roadway "rippling"; one side lifts then the other, up to 28 ft | WSDOT: the roadway tilted up to 28 ft on each side, at angles up to 45 degrees; the bridge had bounced since the first week of May 1940. |
| Car slams into the kerb, you crawl, tower about 150 yards | WSDOT: Leonard Coatsworth's car was thrown against the kerb; he crawled about 150 yards to the tower. (The "you" is him.) |
| "Galloping Gertie" | The bridge's nickname, WSDOT and APS. |
| Long, shallow deck, weak against twisting | APS: a long, shallow, flexible deck is weak in torsion. |
| Twisting changes how the wind pushes; each swing feeds the next ("a swing that pushes itself") | APS: the cause was torsional flutter, a self-excited aerodynamic instability, not simple resonance. |
| 11:02, a 600-foot section breaks free and falls | WSDOT: a 600 ft section of the main span fell at 11:02 a.m. |
| Your car goes with it | Coatsworth's car was left on the bridge and fell with the span (WSDOT). |
| Engineers now test bridges in wind tunnels | WSDOT: aerodynamic effects were underestimated; model wind-tunnel testing became standard and is required for federally funded bridge designs. |
| "The wind doesn't have to be strong" | The deck had survived 50 mph winds in October; collapse came at about 42 mph (APS, WSDOT). |

Sources:
- [WSDOT, Tacoma Narrows collapse](https://wsdot.wa.gov/TNBHistory/Collapse.htm)
- [APS News, collapse of the Tacoma Narrows bridge](https://www.aps.org/apsnews/2016/11/collapse-of-tacoma-narrows-bridge)
- [WSDOT, lessons of the failure](https://wsdot.wa.gov/TNBhistory/bridges-failure.htm)

Care points: no dialogue invented; the dog (Tubby) and the "photographer" are not claimed in the narration; a bystander crowd is only atmosphere. The 11:02 shop clock and the plaque are fully in frame.

## Storyboard (REVISION v2: pictures re-timed to Joey's v1 take; narration unchanged)

Quality-gate notes applied: from 37 s the v1 pictures ran 3-5 s late, so every shot below is cut to the spoken line.
Times are from the v1 take (about 53 s; the silent tail is dropped). `film.py` re-times from the real take.

| # | time (s) | words it lands on | what we SEE | camera |
|---|---|---|---|---|
| 1 | 0-3 | "The road under you is rippling like a ribbon." | **Frame 0:** low road-level, the deck rolls in a wave toward camera, hero bouncing in his car, lamp whipping over. | Low, wave under lens |
| 2 | 3-5 | "You're still on the bridge." | Eyes through the windscreen, cut to side view of the rippling deck. | Push in, cut wide |
| 3 | 5-8 | "It's 1940, Tacoma Narrows... forty-two miles an hour." | Only ~3 s: grey Tacoma-style tower (dull grey plate, no red), flag snaps straight, rail anemometer reaches 42 exactly on "forty-two". Subscribe overlay (small, top strip) starts at 8 s. | Quick tilt up |
| 4 | 9-12 | "Your car slams into the kerb, so you climb out and crawl." | Deck tilts, car slides into the kerb, he tumbles out. | Handheld |
| 5 | 12-15.5 | "The tower is about a hundred and fifty yards away." | Crawl along the kerb, painted distance ticks, "150 YARDS" in the road. | Low tracking |
| 6 | 15.5-22 | "One side of the road lifts, then the other, up to twenty-eight feet." | Side-on wide: deck twists, edge heaves up, he clings; lamp swings. | Wide, shake |
| 7 | 22.4-24.6 | "They call it Galloping Gertie." | Plaque with GERTIE fully in frame ON these words (moved earlier), stalled driver gapes, hero waves politely. | Medium cut-in |
| 8 | 24.6-28.5 | "The deck is long, shallow, and weak against twisting." | Cable thrum, then underside; thin deck beside a deep ghost truss, hero in the shot, feathered edges, about 2 s only. | Cable to underside |
| 9 | 28.5-33 | "Once it twists... each swing feeds the next." | Hero at the rail, wind arrows bend and push harder, swing arcs bigger; camera slow push then cut to a new angle (not one locked 6 s). | Push, cut |
| 10 | 33-37.5 | "A swing that pushes itself." | Cartoon child hauls the swing by its own seat; cut to deadpan hero at the kerb. Whole gag ends by 37.5 s. | Cut, close-up |
| 11 | 37.5-43.5 | "At 11:02, a six-hundred-foot chunk of road tears free and falls into the Narrows." | Collapse STARTS at 37.5 s: shop clock 11:02 in frame, section breaks, sharp cable whips, fast spray (hard-edged droplets, not a soft cloud), the road falls. | Wide from the shore, one big hit |
| 12 | 43.5-45.7 | "Your car goes with it." | Underwater looking up, car sinks, bubbles; hero deadpan cutaway at the end. | Underwater |
| 13 | 45.7-48.9 | "Engineers now test bridges in wind tunnels." | Workshop: model bridge in a wind tunnel, fan, mini deck twisting, engineer wags a pencil. | Medium, push in |
| 14 | 49-52.7 | "Gertie's lesson? The wind doesn't have to be strong." | Shore: hero in a blanket, GERTIE sign fully in frame; the toy bridge wobbles / paper flag lifts on "doesn't have to be strong"; deadpan to camera on the last word. Video ends at about 53-54 s, no silent hold. | Wide to close-up |

Plates (10, no people/text; P_tower_wide re-prompted as a dull grey Tacoma-like tower, not red): `channel2/artgen/bridge_started_dancing_ep43_plates.json`. The 14-shot variety is deliberate: no two similar scenes in a row, and the ending moves from shore to workshop to shore with different action, not two matching indoor scenes.

## What improves over the baseline (the 12-point list)

1. No seams: every inserted layer (ghost truss, swing, spray) feathered/masked.
2. Integration: contact shadows on the road, storm grade, rim light from the streetlights, deck edge in front of him.
3. Expressiveness: wide eyes, panicked crawl, the deadpan to camera (shots 10, 13, 15).
4. Varied camera: low, side-on, underwater, from the shore; never the same composition twice.
5. Consistent quality: car, bridge and props drawn to the plates' level.
6. Environmental activity: swaying lamps, whitecaps, blowing paper, a stalled driver.
7. The science shown in the scene: the swing drawn over the deck, the ghost truss; no slides.
8. Strong hook (the wave under the lens) and a comic payoff.
9. Joey 0.90x, 135-150 wpm, pauses kept; no footsteps.
10. Like + subscribe overlay at about 8 s (small, top strip, after the hook; confirmed in the assembly check), no spoken CTA.
11. Every claim sourced above.
12. About 57-60 s.
