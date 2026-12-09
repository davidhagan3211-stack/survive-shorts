# Channel 2 production baseline and incremental improvement (user, 2026-12-07, permanent)

**Baseline:** the plane-window v2 video (`channel2/stories/plane_window/plane_window_v2.mp4`, 62.7 s, built by
`film.py` in that folder). The user rates it about 7/10 visually (70/100). The goal is 9/10, reached **gradually**: each
new video is slightly more interesting, entertaining, immersive and professional than the one before.

**Keep:** the production method (narrator take first, then the cut-out hero on painted plates from the free CPU generator,
all drawn in code), about 60 s, the approved hero and the visual identity. Never rebuild the pipeline, never redesign
the hero, never go back to the failed fully automated animation methods, and don't chase perfect animation. No new costs
without approval.

## The user's review of the baseline (2026-12-07)

| area | score | area | score |
|---|---|---|---|
| Topic selection | 9 | Pacing | 7 |
| Opening hook | 7.5 | Entertainment value | 6.5 |
| Character design | 7.5 | Educational value | 8.5 |
| Character consistency | 8.5 | Captions and graphics | 6 |
| Background quality | 8 | Originality | 6.5 |
| Animation and movement | 6 | Ending and payoff | 7 |
| Visual storytelling | 7.5 | Professional appearance | 6.5 |
| Editing and transitions | 6.5 | **Rewatch potential** | **4.5** |

By section: 0-6 s 7.5 (the window breaking could be more dramatic); 6-16 s 6 (the pressure explanation feels like a
classroom); 16-24 s 6.5 (window construction informative but less exciting); 24-36 s 8 (strongest: flying objects,
danger, passenger reactions); 36-46 s 7.5 (masks keep interest); 46-54 s 7 (descent gives variety); 54-63 s 6.5 (the
walk at the end is underwhelming).

What holds it back from 9/10: the hero sometimes looks pasted on; his reactions don't show enough personality; too
few secondary reactions and background details; too many rectangular information boxes ("PowerPoint"); the ending
lacks a memorable final moment; every factual claim must be verified before publication.

## Focus for every next video (check each one before delivery)

1. A stronger opening picture: the main event, dramatic, in the first 2 s.
2. More expressive, entertaining reactions from the hero, with personality.
3. Integration: contact shadows, matching light and grade, objects in front of and behind him.
4. More secondary characters reacting and more background activity, readable at phone size.
5. More creative camera angles, each with a purpose.
6. Diagrams that live inside the scene, drawn over or into the real set rather than on a separate slide.
7. Fewer rectangular information boxes and less clutter: show it with the picture or say it in the narration.
8. A satisfying, memorable ending: a final visual gag or twist, not just a closing walk.
9. Natural narration at 135-150 wpm (Joey, 0.90x), never sped up.
10. Selective sound effects, no repetitive footsteps.
11. Accurate, researched facts: a fact table with sources in the story's SCRIPT_STORYBOARD.md, with every claim checked.
12. The like/subscribe overlay (`channel2/overlay/subscribe.py`) at about 8 s, after the hook (user 2026-12-09; was 1 s), with no spoken call to action.
13. Entertainment, not a presentation (user 2026-12-09): CREATIVE_GUIDE.md section 0, the six points.

Change a few things per video, keep what works, and record the user's score for each video in the table below.

| video | date | user score | main changes |
|---|---|---|---|
| plane_window v1 | 2026-12-07 | - | first cut-out episode with painted plates |
| plane_window v2 | 2026-12-07 | 7/10 (70/100) | fact correction, expressiveness, shadows, fewer boxes, subscribe overlay |
| stepped_outside_89c_ep37 v2 | 2026-12-09 | predicted 6/10 (frame review, NOT measured) | "feels like an animated educational presentation": static opening, geography/diagram stretches, weak repetitive ending |

## Baseline update (user, 2026-12-07)

The plane-window v2 and cruise-overboard videos together are the approved production baseline. The user publishes the cruise video personally (do not regenerate, modify or re-upload it). Permanent improvement list: `CREATIVE_GUIDE.md` section 0.

## Hypotheses under test (user, 2026-12-09: real analytics decide, predictions don't)

Predicted problems from the ep37 frame review, applied to every episode from ep38 on. They count as confirmed only when
real YouTube numbers support them (`/analytics`, the 24 h / 72 h / 7 day reports in the studio state): episodes made
under these rules vs ep37 and the episodes before it, on average % viewed, average view duration, completion and where the biggest drop is (retention curve,
added 2026-12-09; swiped-away vs stayed is Studio-only) at 7 days,
with at least 3 new episodes and their views stated. One video is not a trend; never cite a prediction as a result.

| hypothesis (from the predicted review) | the change | measured by |
|---|---|---|
| a static 0-5 s opening loses viewers | extraordinary event in the first 2 s; overlay moved to ~8 s | avg % viewed, avg view duration |
| geography / diagram stretches lose viewers | facts through the hero's obstacles, no static diagrams | avg % viewed |
| a weak, repetitive ending loses viewers and loops | surprising or comedic payoff, no repeated closing scenes | avg % viewed (>100 % = replays) |
