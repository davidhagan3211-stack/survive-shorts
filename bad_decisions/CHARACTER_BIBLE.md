# The Bad Decisions Club: character bible (revision 3, 2027-01-02)

Replaces the character pages of the first Visual Prompt Bible where they differ. Numbers live in `engine/cast.py`; if
this page and that file disagree, fix one of them. Status: **visual direction APPROVED and LOCKED by the owner 2027-01-02: no more cosmetic changes or redesigns.** Gaz = the one with messy
curls, full beard and bloodshot eyes (version A below; approved again in demo revision 2). Finn is built and LOCKED as in demo revision 2
in the same style (`engine/finn.py`). Nia, Mo and Ruth use the same construction, colours, proportions and light.

## Visual direction (owner + creative director, 2027-01-02: replaces every earlier look)
| Rule | How we measure it |
|---|---|
| Oversized head | 33-40 % of the height without hair; the engine prints the number for every render |
| Short, chunky body, arms and legs | legs under 25 % of the height; no thin limbs anywhere |
| Big shoes, big expressive hands | each shoe about as long as the head is deep; five working fingers |
| Rounded, sculpted face | no brow ridge, cheekbones, wrinkles or realistic skull |
| Small simple nose | one button or one bean, never long or protruding |
| Eyelids do the acting | thick separate upper and lower lids, each eye on its own |
| Hair is sculpture | one big volume with its own silhouette; solid, never painted on |
| Real clothes | modelled folds, ribbed cuffs and hems, sewn seams with stitches, woven or knitted surface |
| Rich colour, premium materials | soft vinyl skin, textile, polished metal and glass next to each other |
| Cinematic light | one warm key, blue fill, pink and amber edges, dark corners, strong contact shadows |
| Adults | moustaches, tired eyes, attitude: toy proportions, never children |

The reference pictures give the general appeal only. Not used: a hoodie with a smiley badge, a cap, the three-hair head, any named shoe or
character. Our own marks: the bitten smiling toast, purple trousers, the gold tooth or beads, the slept-on hair.

### Gaz: version A is the locked design; B and C are archived (`engine/gaz3.py`)
| | A "Lump" | B "Slab" | C "Melt" |
|---|---|---|---|
| Idea | a soft pear you want to hug | a hard collectible toy with attitude | a film-style slob, everything droops |
| Head | wide, round cheeks | squared block, wide jaw | narrow top, heavy jowls |
| Hair | a cloud of curls, full beard | flopped locs with gold beads, curled moustache, chin beard | huge slept-on afro with a crisp stuck in it, walrus moustache |
| Clothes | duvet-sized sweatshirt, joggers, orange-toed trainers | two-green zip top, big teal and yellow trainers | knitted jumper, check pyjama trousers, sleepy slippers |
| Acting strength | warm, easiest to love | biggest mouth, best for dialogue and laughing | strongest deadpan |
| Risk | the least unusual shape | can look smug instead of stoned | the moustache hides part of the lip movement |

## Gaz: permanently stoned (the show's anchor)
**Design (in every direction).** Permanently bloodshot pink-red whites with veins; lids that always cover about half the eye; slightly dark circles; messy
hair; facial hair; an oversized green sweatshirt whose cuffs swallow part of the hands; slouched spine, sunken shoulders,
hanging arms. Signature: a smiling slice of toast with a bite out of it (he is always hungry). Our own design; no chain,
hood, pendant, tank top or anything else from the reference pictures.

**Behaviour that never changes**
- Nothing alarms him. In chaos he gets calmer, or asks about food.
- Always hungry. If there is food in a scene, he ends up with it.
- Every few episodes he says one thing that is surprisingly intelligent, flatly, and nobody thanks him.
- He is kind, and never the victim of the joke. The comedy is his logic and his timing, **not only** that he is stoned.
- Random laughing fits about something said much earlier.

**Animation rules (engine settings, same in every episode)**
| | Gaz | everyone else |
|---|---|---|
| Blink | slow: 10-14 frames, sometimes one eye first | 5-6 frames |
| Reaction | 0.6-1.2 s after the event; eyes first, then head, body perhaps | 0.1-0.25 s |
| Expression strength | 55 % (`damp`), lids never fully open | 100 % |
| Gestures | one hand, small, from the elbow, often abandoned half-way | full arm |
| Laugh | silent shoulders 1 s, wheeze, then uncontrollable; eyes shut | normal |
| Posture | slouched standing and sitting; he leans on things | per character |

**Voice (later, needs approval first).** Deep, relaxed, naturally funny, slightly sluggish, every word clear. Slowness comes from
pauses *before* lines, not from slurring.

**Limits.** We show the state, never how: no buying, preparing, using or recommending drugs, no brands, no minors. Adult
comedy about recreational drugs can lower advertising income on YouTube; check their current rules before launch.

## The other four, in one line each (Nia, Mo, Ruth built 2027-01-02 in `engine/trio.py`, heads 38-39 % of height)
- **Finn** lies to avoid embarrassment, then has to live inside the lie. Fast, big, always sweating.
- **Nia** sees it coming and lets it happen. Economy of movement; the eyebrow does the work.
- **Mo** is sincere and literal; his help is the second disaster. Long limbs, tidy hands, huge eyes.
- **Ruth** is the adult in the room. Almost still; a small mouth movement is a shout.

## What Gaz's change does to Pilot 1
The first storyboard has Gaz dry, disbelieving and covering his face. That no longer fits. Proposed: he is at the next table only
because of the chips, answers Finn's whispered questions two beats late, and never understands there is a problem. The
facepalm moves to Ruth. To be written by the creative director; no script has been changed.
