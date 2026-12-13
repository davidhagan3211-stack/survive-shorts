# Decisions (newest first; one line each; the user's words in quotes where it matters)

- 2026-12-13 [MM] Operation Mincemeat ~7.3 (owner, subjective, not retention): interiors, facing camera, light, suspense, meter -> STYLE_GUIDE rule 20 + engine light.js/interiors.js/duo(). Baseline for the master brief.
- 2026-12-13 [all] Animation Empire master brief v1.1 = canonical studio reference (empire/MASTER_PROMPT.md, unchanged); read via empire/INDEX.md; status in empire/TRACKER.md. Competitor/tutorial frames not committed (public repo).
- 2026-12-10 [MM] After Pastry War 7.6 vs Prague 8.2: STYLE_GUIDE section 9 rules 13-17 (Mayhem Meter only on 2-4 beats, new extraordinary opening unlike the last 3, motion in 1st s, detailed sets with background life, gag every ~8 s, subscribe overlay 15-25 s); wired into script/film/gate prompts + gate.py; meter was mandated by produce_film.md.
- 2026-12-10 [all] Ponytail skill (official SKILL.md, full mode default, no hooks/scripts) installed at .claude/skills/ponytail/ and merged to main (user approved).
- 2026-12-10 [MM] Studio credit cap raised 10,000 -> 60,000 ElevenLabs credits/month (user approved; account plan 120,000, ~95,000 left); $0 cash unchanged.
- 2026-12-10 [MM] ElevenLabs balance reading not needed (user): the 401 from credits.py is accepted; productions rely on the studio's own monthly cap (10,000 credits).
- 2026-12-10 [MM] Historical integration approved: ideas/scripts/production/gate use the history engine (channel2/history); old what-if videos retired unpublished; studio merged to main and runs from main; slots 09:00/14:00 ideas, 12:00/19:00 public; limits unchanged; never remake Prague (user uploaded it).
- 2026-12-09 [MM] Pig War demo ~7.8/10: keep the history engine; no Pig War revision. Future episodes follow the direction rules in channel2/history/STYLE_GUIDE.md section 9 (turned poses, interaction, full-body acting, immersive views, story jokes, fewer labels, frame-0 hook, motivated transitions, subscribe overlay in a quiet gap after the hook).
- 2026-12-09 [MM] Historical pivot explored (reference @heyhistorically, own identity, same channel name/login): MM automatic production PAUSED via studio state; nothing deleted; ATW unaffected; plan + tech evaluation in channel2/history/PLAN.md; private demo first, no public upload or spending without approval.
- 2026-12-09 [MM] From ep38: "entertainment, not a presentation" (CREATIVE_GUIDE section 0): extraordinary event in the first 2 s, hero objective, facts through obstacles, no static diagrams/geography, surprising payoff, no repeated closing scenes; subscribe overlay at 8 s (was 1 s; gate.py flags < 6 s). Ep37's 6/10 was a PREDICTION: tested by real analytics (BASELINE.md hypotheses). No re-render of ep37.
- 2026-12-08 [all] Project memory system: slim root CLAUDE.md + folder CLAUDE.md + `memory/` + `recall.py`; Obsidian not adopted (see README.md).
- 2026-12-07 [MM] Fully automatic, two videos a day, quality gate >= 75, PUBLIC upload; never mock videos or test cards.
- 2026-12-07 [MM] Narrator Joey mUfWEBhcigm8YlCDbmGP at 0.90x; like + subscribe overlay on every video, never a spoken CTA.
- 2026-12-07 [MM] YouTube login connected from the iPhone only (GitHub Pages callback); never via Telegram codes.
- 2026-12-07 [MM] The cruise video is published by the user personally: never re-upload it.
- 2026-12-04 [NS] Studio narrator rU18Fk3uSDhmg5Xh41o4 is final; studio rules in `studio/CLAUDE.md`.
- 2026-12-03 [NS] Studio look v1 and Max are locked (tags `look-v1-approved`, `character-max-v1`).
- 2026-12-08 [all] Three.js tested as an engine (lab/threejs, isolated): 0.55 s/frame vs 13-19 s in Blender; not adopted; would need a library + JSON plans first.
