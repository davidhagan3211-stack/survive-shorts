# Creative direction: "Max" (permanent; user, 2026-12-04)

We are building an entertainment brand around **Max**, not a technical animation demo. Every video is a complete
miniature animated film: the pictures tell the story, the narration makes it funnier. Read this before writing any
story, storyboard or spec. CLAUDE.md holds the engine and pipeline rules; this file holds the creative rules.

## 1. Channel identity
Extraordinary situations happening to an ordinary man. The mix: hypotheticals, impossible situations, survival
adventures, thought experiments, historical adventures, unexpected disasters, physical comedy, suspense and mystery,
unpredictable endings.
- Audience: teenagers and young adults. Never a children's cartoon, a classroom presentation or a generic "animated
  facts" channel.
- Inspiration for pacing and visual storytelling: Rick's Clips. **Our own identity, never a copy**: no borrowed
  characters, premises, scripts, catchphrases or visual signatures.

## 2. Max
- Appearance: **locked** (`STYLES["max"]`, tag `character-max-v1`). Only clothing and equipment change per story
  (`OUTFITS` in `sk/nina.py`, each one validated on `boards/max_motion_test.json`).
- Personality: curious, overconfident, resourceful, impulsive, stubborn, sarcastic, extremely unlucky.
- His engine: **he thinks he has solved the problem, and his solution creates a bigger one.**
- Personality comes through decisions, movement, expressions and reactions. He rarely speaks; when he does, a word or two.
- He must be recognisable and fun to watch whatever the subject.

## 3. Narration
- A confident, serious third-person narrator with subtle, dry humour. It describes ridiculous events as if they were
  completely normal. The gap between the calm voice and the chaos on screen is the joke.
  - Model line: "Max had just discovered he could fly. Unfortunately, he hadn't worked out how to land."
- Never: childish voices, hype, "Did you know", "In this video", generic AI phrasing, introductions.
- Short sentences. Leave room for silent comic beats; the pictures do the work.
- Voice: **the locked channel narrator** (CLAUDE.md "PERMANENT NARRATOR LOCK", user 2026-12-04): same voice, provider,
  model, settings and mix in every film; only pacing, emphasis and pauses change. Made in GitHub Actions only
  (`studio-voice.yml`); one take per approved script (credits); voice files are never committed.

## 4. Structure (a toolkit, not a template)
HOOK -> DISCOVERY -> OBJECTIVE -> ATTEMPT -> CONSEQUENCE -> ESCALATION -> BREAKTHROUGH -> TWIST -> PAYOFF.
- Use what the story needs. Don't force every film into one predictable shape.
- Vary the endings: Max does not always succeed, survive, celebrate or look at the camera.
- Endings should make people want to share, argue or rewatch. No artificial engagement bait ("comment below", "part 2?").

## 5. Writing standards
- An immediately interesting premise in the first line. A clear objective.
- **"But" / "therefore", never "and then":** every action causes the next event.
- Meaningful decisions by Max, physical interactions, emotional reactions, unexpected developments, a satisfying conclusion.
- No predictable plots, no exposition dumps, no repeated narration, no generic endings.
- Fiction is clearly fiction. Any factual claim is researched and verified (sources noted in the story folder).

## 6. Visual storytelling (hard rules; enforced by `check_board.py` with `"story_standard": true`)
- The film must be understandable **with the sound off**. If the narration says something happens, we **see** it
  happen: the event itself, never a face close-up in its place, never a caption doing the work.
- Never Max standing still while the narrator explains.
- Animate the consequences: objects moving, structures collapsing, vehicles operating, characters interacting,
  environmental change, damage that persists.
- Every shot adds new information or develops an event. Mix wide, close, extreme insert, POV, OTS, tracking,
  reaction and reveal shots. Never the same angle twice in a row.
- Lighting: bright lights light the scene, never hide the subject. Contrast, readable silhouettes and consistent
  character colours throughout.
- Every beat records: narration, visible event, motivation, physical action, object response, environmental
  consequence, emotion, camera, sound, continuity. A beat whose narration has no visible event is rejected.
- **Mandatory muted test** on every preview: watch the preview with no voice or captions. Could a stranger follow the
  situation, the problem, Max's actions, the consequences, the twist and the ending? If not, fix the shots.

## 7. Format
- 30-45 s; narration about 75-110 words, paced for natural delivery and comic pauses.
- 1080x1920, at least 30 fps. Dynamic synced captions, real sound design. The story starts in frame 1: no intro, no logo.

## 8. Every production delivers
In `studio/stories/<name>/`:
1. Title.
2. Hook.
3. Plot.
4. Final narration.
5. Motivations.
6. Emotional arc.
7. Storyboard.
8. Shot-by-shot animation instructions (`spec.json` beats).
9. Environments.
10. Characters.
11. Props.
12. Physical interactions.
13. Camera moves.
14. SFX.
15. Caption timing.
16. Continuity notes.
17. Low-res preview.
18. QC assessment.
19. Final MP4 (only after the user approves the preview).

Write it as one film, never disconnected scenes hung on narration sentences.

## 9. Story quality gate (before any render; internal craft score, not a view prediction)

| criterion | points |
|---|---|
| Opening hook | 15 |
| Originality | 10 |
| Plot development | 15 |
| Visual storytelling opportunities | 20 |
| Emotional engagement | 10 |
| Entertainment value | 15 |
| Ending and payoff | 15 |

Below **75**: rewrite before spending render time. The score and the reasons go in `story.md`.

## 10. Production order
Idea -> plot -> script -> quality gate -> storyboard (`spec.json`, `story_standard`) -> assets (reuse first; build
only what the story needs, then save it to the library) -> animatic (0 FAIL) -> low-res cloud preview -> QC + muted
test -> user approval (preview + voice take) -> final 1080x1920 render -> Telegram.

Never purchase anything without approval. The idea bank lives in `studio/stories/IDEAS.md`.
