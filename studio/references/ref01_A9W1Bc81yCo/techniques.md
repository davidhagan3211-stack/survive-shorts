# ref01 → our rules (techniques, not content)

We take *how* it tells a story, never *what*: no airport, luggage, rubber duck, carousel, its lines or its look.
Everything below is applied to Max in our 3D world (STYLE_GUIDE.md holds the merged rules).

## Why our gravity v5 feels less entertaining (measured by analyse.py, same tool on both)
`python3 studio/references/analyse.py --compare ref01_A9W1Bc81yCo ours_gravity_v5`

| measure | ref01 | our gravity v5 | meaning |
|---|---|---|---|
| on-screen motion (mean luma change/s) | **10.2** | **4.4** | 2.3x more moves on the reference's screen every second |
| average shot | 3.62 s | 2.09 s | we cut **more** often; cutting is not the gap |
| words per minute | **163** | **119** | the reference talks 37% faster |
| narrator gaps > 0.3 s | 5 (in 72 s) | **12 (11.1 s in 44 s)** | a quarter of v5 has no narration |
| words per sentence | 14.5 | 5.9 | ours stop-start; theirs flows as a chain |
| loudness range | 3.1 LU | 6.7 LU | theirs is steady (a constant bed); ours dips and spikes |
| first word | 0.0 s | 0.35 s | both quick |
| pitch range | 14.1 st | 16.3 st | both expressive (mixed-track measurement) |

Caveat: motion is measured on 64x114 greyscale; flat 2D colour changes score a little higher than soft 3D
shading, so part of the 2.3x is style. The gap is still large and matches the user's "visually empty".

**Most significant differences (in order):**
1. **Less happens on screen.** Half the movement per second. More cuts can't fix that; more animated events per
   shot can (whole-room chaos, reactions, secondary motion).
2. **Dead air.** 11 s of the 44 s has no narration, and the loudness swings: the viewer has gaps in which to
   scroll away. The reference never stops talking and never drops in level.
3. **The words list things instead of telling a chain.** v5: "He tried swimming. It went well for about a
   second." Mostly good jokes, but each separated by a pause, so the energy resets every sentence.
4. **Captions**: 2-4 white words vs the reference's 1-3 words with the spoken word in yellow (less to pull the eye).
5. **No reaction characters and no music**: the pipeline had no music at all.

## Techniques adopted
- Hook = the event is already happening at 0 s, plus a question to the viewer ("What happens when…?").
- Each sentence moves the story: cause → effect, or setup → gag. Never a list of objects.
- One specific, visual, absurd detail per sentence, shown big when it is said.
- A side character reacts to the main gag (a confused/deadpan face is the laugh).
- Understatement in the narration; let the picture exaggerate.
- Callbacks: a prop or detail from the start pays off at the end.
- Signs and labels in the world to explain the situation without words (clock 8:14, labels, notes).
- Continuous narration (pauses ≤ 0.2 s except one or two chosen comic beats of about 0.4-0.7 s).
- A continuous music bed, mood-switched at story turns, with a stop just before the punchline.
- Word-by-word captions, 1-3 words, the spoken word in yellow, always on.
- Anticlimax ending and, where it fits, an ending that implies it keeps going.

## Not adopted
- Its 2D flat look (ours is Max in 3D: approved, unchanged).
- 70 s length: our target stays 28-32 s, so ~80-90 words at its 2.7 words/s.
- 14.6-word sentences: the user asked for short, punchy lines. We keep sentences short (5-9 words) but
  chain them with "so", "then", "until" so they flow like the reference.
