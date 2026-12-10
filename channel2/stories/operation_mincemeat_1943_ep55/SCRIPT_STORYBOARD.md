# Operation Mincemeat (1943): script and storyboard

## Script (approved, ~61 s)
In 1943, Britain sent a dead man to fool Hitler. Two intelligence officers, Ewen Montagu and Charles Cholmondeley, invented a Royal Marines officer: Major William Martin. They gave him a fiancée called Pam. Her photo was really an MI5 clerk. They added love letters, theatre ticket stubs, and an overdue bank letter. Then they chained a briefcase to him, full of fake plans for invading Greece. On the thirtieth of April, a submarine slipped him into the sea off Spain. A fisherman found him. The papers reached the Germans. Hitler believed them. He sent troops to Greece. In July, the Allies landed in Sicily. The first week cost far fewer lives than feared. A message told Churchill it was swallowed, rod, line and sinker. And the dead man's real name? Glyndwr Michael. Secret for over fifty years. So in 1943, a dead man fooled Hitler.

(Exact voice_text with audio tags: plan.json. Times follow the voice timings; adjust to words.json.)

## Cast (distinct silhouettes)
- **Montagu**: tall, thin, bowler hat, umbrella, long coat.
- **Cholmondeley**: short, round, flat cap, big moustache, waistcoat.
- **Major Martin**: a stiff, blanket-wrapped / uniformed figure, eyes closed, Royal Marines cap, always comic-gentle, never gory.
- **Pam / clerk**: bun hairstyle, glasses, MI5 badge.
- **Fisherman**: beret, big boots, fish basket; **donkey** and crabs.
- **Sailors** (2): sou'westers; **German officer** (monocle, spiked helmet shape avoided: peaked cap); **Hitler** silhouette only; **Churchill-style** stand-in: bowler/top hat, cigar, armchair; **clerks** (tea trolley, typewriter).
- **Key object**: the briefcase (own timing: slides, gets chained, hot potato, shown upside-down papers).

## Shots
1. 0-2 s | Frame 0 mid-action: basement dock, two officers in PROFILE heave the blanket-wrapped Major on a stretcher into a tin canister; one trips on the lid, both wobble; hanging bulb swings, steam, rats scatter; label "1943" | "In 1943, Britain sent a dead man to fool Hitler." | whip pan left into the war-room.
2. 2-5 s | London war-room, INSIDE the room (foreground typewriters and tea trolley, clerks rushing across): the two officers at a blackboard, THREE-QUARTER, chalk the figure "MAJOR WILLIAM MARTIN" with a Royal Marines cap, drawing the moustache with ceremony; names badge one at a time | "Two intelligence officers... Major William Martin." | push into the chalk figure.
3. 5-8 s | Close on the board, officer pins "PAM" photo; MI5 clerk waves sheepishly from the typing pool behind; badge FACT: photo = MI5 clerk Jean Leslie | "a fiancée called Pam. Her photo was really an MI5 clerk." | clerk's sneeze sends paper flying into shot 4.
4. 8-12 s | Over-the-shoulder (BACK view of Montagu): Cholmondeley ages love letters in a teacup; Montagu stamps a ticket stub, holds the bank letter to the light; sneezing clerk sends stubs flying | "love letters, theatre ticket stubs, and an overdue bank letter." | zoom into the bank letter.
5. 12-16 s | Gag: the letter gets a huge OVERDUE stamp, Montagu tilts head "more overdue", a clerk stamps it twice more, ink blot lands on Montagu's nose, full-body recoil | (bank letter beat) | wipe through the desk lamp.
6. 16-20 s | QUIET MOMENT: room empties, both officers slump either side of a cold teacup, briefcase in a spotlight, clock ticking; slow push-in, they slide the chain onto the handle | "Then they chained a briefcase to him, full of fake plans for invading Greece." | **subscribe overlay here (~17-20 s)**, no badge, no reveal | match cut on the briefcase shape to a map.
7. 20-23 s | Mediterranean map, high angle: big red arrow at GREECE, a tiny real arrow hides behind Sicily with "shh"; planners tiptoe across the map; label FAKE PLAN: GREECE | "fake plans for invading Greece." | map dissolves to night sea (zoom into the water).
8. 23-27 s | Night sea, low camera at waterline: black submarine surfaces, hatch pops; two sailors in PROFILE ease the stiff Major in, one salutes, the other tips his own cap awkwardly; moon, gull startled; label 30 APRIL 1943, HUELVA, SPAIN | "On the thirtieth of April, a submarine slipped him into the sea off Spain." | gull flies out, camera follows it.
9. 27-30 s | Dawn beach, fisherman in THREE-QUARTER rows in, spots the floating Major with the case, drops his fish; fish flop over sand; donkey and crabs react | "A fisherman found him." | the case is lifted, whip pan to office.
10. 30-34 s | Spanish office INSIDE: officials toss the briefcase like a hot potato; a man in a long coat slides it under a door marked GERMANY; clerk with a giant camera | "The papers reached the Germans." | door slides, cut through it to Berlin.
11. 34-38 s | Berlin room: German officer reads the papers upside down with a huge magnifying glass; Hitler silhouette jabs Greece on the wall map; toy tanks slide toward it; Mayhem Meter 1 pops (2 s); label GERMAN TROOPS SENT TO GREECE | "Hitler believed them. He sent troops to Greece." | tanks slide off the map edge into Sicily beach.
12. 38-43 s | Sicilian beach, July, wide, horizon low: ramp drops, soldiers stride up an empty beach, lone sentry sips coffee, drops cup; "CLOSED" sign flaps; label JULY 1943: SICILY | "In July, the Allies landed in Sicily. The first week cost far fewer lives than feared." | fish-shaped cloud cut to telegraph.
13. 43-50 s | Telegraph office: clerk taps; paper strip curls reading "SWALLOWED, ROD, LINE AND SINKER"; Churchill-style stand-in grins in armchair, cartoon fish leaps with a hook; Mayhem Meter 2; label PARAPHRASED: cable wording (Brigadier Hollis) | "A message told Churchill it was swallowed, rod, line and sinker." | strip drifts down into the cemetery.
14. 50-55 s | Spanish cemetery at dusk, camera pushes toward a white gravestone "MAJOR WILLIAM MARTIN", a question mark floats, a ghostly stickman peeks from behind, a hand chisels a second line; label ACCOUNTS VARY (identity long secret) | "And the dead man's real name?" | chisel dust to final stone.
15. 55-60 s | Gravestone close, chisel finishes "GLYNDWR MICHAEL" line; the planners tip hats; camera pulls back to the opening basement frame (loop wink); label NAME ADDED 1997 | "Glyndwr Michael. Secret for over fifty years. So in 1943, a dead man fooled Hitler." | loops to shot 1.

Pose count: profile/three-quarter/back in 1-5, 8, 9; front only in 7, 11 (map, reveal), 12, 13 (wide) = under half. Meter shown twice (rule 13). Only one badge at a time (rule 7).

## New sets and props (reuse channel2/history/engine first)
Reuse: office/room kit, map kit (`map.js`), beach/sea and cast kit from earlier episodes (pig war, Pastry War). New, built from existing kit primitives: dock basement + canister, war-room blackboard and typing pool, submarine hatch, Spanish beach with donkey, telegraph strip, cemetery gravestone with chisel text, tank toys. Keep all new assets small; check with a `--frames` strip, no full render locally.

## Subscribe overlay
At about 17-20 s (shot 6, the quiet briefcase beat): after the hook and first act, in the 15-25 s window; it is clear of name badges, the Greece reveal (shot 7) and the punchline. Confirm against word timings, and move to the pause just before "On the thirtieth of April" if the voice runs long.
