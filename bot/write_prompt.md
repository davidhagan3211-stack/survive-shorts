# Survive bot: write and stage one video (hands-free)

You are running **unattended on a GitHub Actions runner** for the "Never Solved" survive bot. Nobody is watching:
never ask a question, never wait for an answer. Decide sensibly and carry on. Use `python` (packages installed).
Don't run git (the workflow commits for you) and don't render the full video (the next step does).

## The idea (chosen on Telegram)

```json
{idea}
```

Folder: **`free/stories/{name}/`** (use exactly this name).

## Do this, in order

1. Read `free/PLAN_GUIDE.md` (all of it) and `free/stories/volcano_dave/plan.json` (the approved example: copy
   its density of camera moves, faces, actions, pop words and effects). Then read
   `free/engine/props.py` docstrings only if you need a prop's fields.
2. Write `free/stories/{name}/plan.json`: `title_text` (the idea's, or better), `voice_text` (the tagged script:
   75-90 words, 12-16 sentences of 12 words or fewer, the hero named in sentence 1, 2+ time jumps, a clever trick,
   a reversal, a punchline last line), `hero_name`, `biome`, actors, props, camera (first key = the cover shot),
   sky, env, weather, badges, fx. Every beat should change something on screen (camera, action, face, prop or fx).
   If the idea's hero name is already in `used_ideas.txt`, pick a new one.
3. `python free/check.py free/stories/{name}`: fix every problem (it checks the script and plan first).
4. `python free/voice.py free/stories/{name}`: makes the voice (ElevenLabs, costs credits). Make it ONCE. Only
   if you must change `voice_text` afterwards, run it again with `--redo`.
5. `python free/check.py free/stories/{name}` again: now it also checks the framing of every beat. Fix the plan
   (not the voice) until it prints `0 problem(s)`.
6. `python free/render.py free/stories/{name} --sheet`, then **look at** `free/out/{name}_beats.png` (Read it: it
   is an image: frame 0 and one frame per sentence, labelled). Check like a viewer would:
   - frame 0 = the thumbnail: the title big at the top, the hero big, scared/shocked, bright, nothing covering them
   - every frame shows what its sentence says (the action, the prop, the place, the time of day)
   - nothing important is tiny, off screen, hidden behind a pop word or under the captions strip at the bottom
   - no rope near a head or neck; nothing that looks violent or sad in a bad way
   Fix the plan and re-check (steps 5-6) until it looks right. Two or three rounds is normal.
7. Write `free/stories/{name}/meta.json` (format in PLAN_GUIDE.md). Title: "Would You Survive ...? <emoji>".

When `check` says `0 problem(s)` and the sheet looks right, end your answer with the line `DONE {name}`.
If you truly could not finish, end with `FAILED: <one-line reason>`.
