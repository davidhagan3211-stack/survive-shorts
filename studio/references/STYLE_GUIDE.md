# Never Solved: consolidated creative style guide

Every production follows this guide (CLAUDE.md points here). It merges the user's direct feedback with the
techniques from the reference library (`studio/references/`, one folder per reference). Each rule names its source:
`[user]` = the user's own instruction, `[ref01]` = A9W1Bc81yCo. When the user's latest instruction conflicts with a
reference, the user wins. We copy techniques, never content: no reference's script, scenes, characters, music or
voice. Max, the 3D look, the engine and the narrator (studio/narrator.json) stay as approved.

## 1. Story generation
- A relatable "what happens if…" premise from everyday life, pushed to the absurd. [ref01][user]
- The main event happens in the first 2 s. [user] It is already on screen at 0 s while the hook line plays. [ref01]
- Max wants something, something stops him, it escalates, the outcome is uncertain, it has physical
  consequences, and it ends on a clear, visual punchline. [user]
- The story is a chain: every beat is caused by the one before and leaves Max worse off (or briefly better,
  before it gets worse). [ref01]
- At least one side character reacts to the main gag; their reaction is a laugh in itself. [ref01]
- Plant a prop or detail early and pay it off at the end (callback). [ref01]
- Endings: an anticlimax or an ironic twist; where it fits, imply it keeps going (a loop). [ref01]
- Length 28-32 s. [user]

## 2. Scriptwriting
- Open with a direct question to the viewer or a bold statement, said over the event. [ref01]
- Every sentence adds a cause, a consequence or a joke. Never a list of things the picture already shows.
  ("The chairs." ✗ / "His chair left, so Max went too." ✓) [ref01]
- One specific, concrete, absurd detail per sentence (a number, a name, an object), shown when said. [ref01]
- Understatement: the narrator stays cool while the picture goes wild. [ref01]
- Short, punchy sentences (5-9 words) chained with "so", "then", "until", "but". [user][ref01]
- Budget: about 2.7 words per second → 80-90 words for 30 s. [ref01]
- Rewrite each line out loud test: if removing it loses nothing, cut it.

## 3. Narration
- Narrator: studio/narrator.json (Brian, ElevenLabs, eleven_v3). [user]
- Perform, don't read: curious on the hook, amused on gags, tense on danger, deadpan on punchlines. [user]
- Continuous delivery: tighten every take with `studio/director/tighten_voice.py --max 0.16`; keep only one
  or two deliberate comic beats (0.4-0.7 s), set by word index. [ref01]
- Never shout; no exaggerated influencer voice; no childish voice. [user]

## 4. Storyboarding
- One sentence = one new place, problem or gag; new visual information every 1-2 s. [user][ref01]
- Show the absurd detail big (insert or punch-in) when the narration names it. [ref01]
- Signs, labels, clocks and notes in the set explain the situation without words. [ref01]
- Plan the side-character reaction shot as its own beat. [ref01]
- A camera change is not story progress; a moving object is not a plot. [user]

## 5. Character animation
- Max always acts: no 1.5 s without visible body movement (the validator enforces it). Longer lines need more
  acting, not held poses. [ref01][validator]
- Big, readable reactions: double takes, recoils, freezes, deadpan looks to camera. [ref01][user]
- Side characters: one clear reaction each (shock, confusion, indifference), timed to the gag. [ref01]

## 5b. Animation density and chain reactions [user, 2026-12-04]
- Each shot layers: Max's main action + face + secondary body motion + objects moving + objects hitting objects
  + environment reacting + background activity + consequences + a visual joke (where it fits).
- Max tries to solve the problem physically: grabs, reaches, dodges, slips, loses balance, steers himself.
- Chain reactions: every action causes the next (Max grabs the table → it turns → his grip slips → he drifts
  back → the pan comes → he ducks → the pan hits a cupboard → plates escape). No isolated animations.
- Background gags must be readable: medium or close shots, never tiny figures.
- Continuity: objects stay where earlier actions left them.

## 6. Cinematography
- Follow the action with moving cameras (pans, tracks, cranes) within a location; cut when the place or the
  gag changes. Average shot 2-3.5 s. [ref01]
- Scale shots: Max small against a huge problem (the fridge, the room). [ref01]
- Punch in for the detail and the reaction; go wide for the chaos. [ref01]

## 7. Editing
- No dead air: the picture, the voice or the music always carries the moment. [ref01]
- Hold a beat of stillness only before a punchline, never anywhere else. [ref01][user]
- Time cuts to the narration: the cut lands on the word that names the new thing. [ref01]

## 8. Sound design
- Continuous music bed (`studio/director/music.py`, original and synthesised, nothing licensed):
  playful under comedy, tense under danger, a hit on the crash, a stop right before the punchline. [ref01]
- Every visible impact or motion gets a sound effect (sound.py events). [user]
- Mix: the voice on top; sound effects and music ducked under it (finish.py --music). [ref01]

## 9. Audience engagement
- Word-by-word captions, always on: 1-3 words, upper case, white with a black outline, the spoken word in
  yellow (board `"caption_style": "pop"`). [ref01]
- The hook asks the viewer a question they want answered. [ref01]
- The ending pays off the hook's question and lands a final laugh. [ref01][user]
- Thumbnail rule unchanged: bold text, bright, phone-readable, main character visible. [user]

## 10. Measurable diagnostics (check every preview with analyse.py; source: ref01 vs gravity v5)
The user (2026-12-04): these numbers are diagnostics, not targets. Never raise motion with particles, camera
moves or random objects; raise it with meaningful, coordinated action (section 5b).
Run `analyse.py PREVIEW.mp4 --id ours_<name> --ours --words BOARD.json` and `--compare` it with a reference.
| measure | target | ref01 | gravity v5 |
|---|---|---|---|
| words per minute | 150-175 | 163 | 119 |
| narrator gaps > 0.3 s | ≤ 1 per 10 s, each a chosen comic beat | 0.7 per 10 s | 2.7 per 10 s |
| loudness range | ≤ 4.5 LU (steady: bed + voice) | 3.1 | 6.7 |
| on-screen motion (mean) | ≥ 7 (3D scores lower than flat 2D) | 10.2 | 4.4 |
| near-static seconds (motion < 0.5) | 0 | 0 | 0 |
| average shot | 2-3.5 s | 3.6 | 2.1 |
| first word | ≤ 0.3 s, event on screen by 1 s | 0.0 | 0.35 |
A miss is reported in the PROJECT_STATE QC record with the reason; it is not silently accepted.
