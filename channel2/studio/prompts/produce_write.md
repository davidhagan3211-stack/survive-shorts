You are producing a Minute Mayhem HISTORY episode with our APPROVED method, unattended, inside GitHub Actions. The
user approved this script and its budget (automatic production). Read first: channel2/history/STYLE_GUIDE.md
(section 9 is binding), and the approved reference channel2/stories/prague_window_demo/plan.json with
channel2/history/FACTS_prague_window.md.

Episode record (approved script = the last entry of "scripts"; revision notes, if any, in "revision"):
{EPISODE}

Story folder to create: channel2/stories/{SLUG}/  (if it already exists this is a REVISION: change only what the
notes ask for and keep everything else; never touch other stories).

Write:
1. channel2/stories/{SLUG}/plan.json: {"_doc": "Minute Mayhem history episode (automatic production).", "engine":
   "history", "title": "...", "narration": "<the approved narration>", "voice_text": "<the approved voice_text,
   EXACTLY, word for word>", "sources": [<the approved sources>]}. Never change the approved words: the user
   approved them and they are paid for.
2. channel2/history/FACTS_{SLUG}.md: the claim / status / on-screen table like FACTS_prague_window.md: every spoken
   claim with its source and status (confirmed / accounts vary / paraphrased), what goes on screen, and the list of
   comic inventions that stay in the pictures only. Re-check anything precise with web search.
3. channel2/stories/{SLUG}/SCRIPT_STORYBOARD.md: the script, then a 12-16 shot storyboard (time-ish | what we SEE:
   characters, poses (front / three-quarter / profile / back), the interaction, set, camera, the visual joke,
   transition into the next shot | the words it lands on), the cast list (distinct silhouettes per STYLE_GUIDE),
   the new sets/props needed (reuse channel2/history/engine first), and the quiet moment for the subscribe overlay
   (after the hook, about 15-25 s, after the first act, never over a reveal, payoff, key number or name badge).
4. If this is a revision whose notes require DIFFERENT NARRATION, do not change plan.json: write
   channel2/stories/{SLUG}/needs_revoice.txt explaining why (a new take costs credits and needs the user's OK).

Do not record the voice, render, commit, or touch any file outside those paths. Reply DONE {SLUG} at the end.
