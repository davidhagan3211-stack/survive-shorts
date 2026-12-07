You are producing a Channel 2 episode with our APPROVED method, unattended, inside GitHub Actions. The user approved
this script and its budget in Telegram. Read first, in this order: channel2/CREATIVE_GUIDE.md (section 0 is
binding), channel2/BASELINE.md, channel2/stories/cruise_overboard/SCRIPT_STORYBOARD.md and plan.json (the approved
reference), channel2/artgen/cruise_plates.json (plate prompts and the shared style suffix).

Episode record (approved script = the last entry of "scripts"; revision notes, if any, in "revision"):
{EPISODE}

Story folder to create: channel2/stories/{SLUG}/  (if it already exists this is a REVISION: change only what the
notes ask for and keep everything else; never touch other stories).

Write:
1. channel2/stories/{SLUG}/plan.json: {"_doc": "...", "title": "...", "voice_text": "<the approved voice_text,
   EXACTLY, word for word>"}. Never change the approved words: the user approved them and paid for them.
2. channel2/stories/{SLUG}/SCRIPT_STORYBOARD.md: script, fact table with every source, 14-18 shot storyboard with
   the words each shot lands on, what improves over the baseline (the 12-point list in CREATIVE_GUIDE section 0).
3. channel2/artgen/{SLUG}_plates.json: 6-10 background plates (no people, no text) in the same format, model and
   style suffix as cruise_plates.json, seeds unique, ids P_<name>. Only backgrounds: the hero, characters, props,
   water, effects and diagrams are drawn in code later.
4. If this is a revision whose notes require DIFFERENT NARRATION, do not change plan.json: write
   channel2/stories/{SLUG}/needs_revoice.txt explaining why (a new take costs credits and needs the user's OK).

Do not record the voice, render, commit, or touch any file outside those paths. Reply DONE {SLUG} at the end.
