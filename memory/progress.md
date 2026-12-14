# Progress and outstanding tasks (keep short; update before ending a session)

Updated 2026-12-14 00:10 UTC (stickman pivot handover). START HERE: empire/HANDOVER_STICKMAN.md.

## In progress
- [MM] 2026-12-14 CREATIVE CORRECTION (owner): stickman pipeline FROZEN; the Stage 2 cast/look is rejected. FINAL art direction from the owner's references (memory/decisions.md): waiting for approval of the character sheet v2 + 4 grayscale environment compositions (channel2/stickman/simple/). Do not resume production work, e2e runs or engine work until it is approved.
- [MM] 2026-12-14 STICKMAN PIVOT (owner): plan + status in empire/ROADMAP_STICKMAN.md (read first). Stage 0 done and verified LIVE 2026-12-14 (studio-state c2.paused=true, queue empty, no migration can unpause; ep49+ep55 archived unpublished, assets in channel2/history/ARCHIVE.md; no subscribe overlay on stickman videos). Stage 1 done (STICKSCRIPT test 0.17 eq/18 turns/40 s; engine/stickscript.js, episodes/stickscript.js, channel2/stickman/{LIBRARY.md,check.mjs,test_run/}). Stage 2 DONE 2026-12-14 (cast Pip/Vex/Bo/Hush, new moves, set kits, auto-director, lint, gold example; proof channel2/stickman/stage2/). Stage 3 DONE 2026-12-14 (c2-stick-produce.yml, stickman prompts, engine stickman on the branch only). Stage 4 e2e pipeline WORKS (push e2e_request.json; write, check, render, gate, 1 auto correction, private Telegram), but the gate scored 62 and 56->58 (< 75): see ROADMAP stage 4 RESULT. Merge + /resume only with the owner's approval. History production must NOT resume.
- [all] 2026-12-13 Animation Empire: status, measurements and next steps live in empire/TRACKER.md (the checkpoint; read it first). Stage 1 on main; stage 2 (episode scaffold + direction kit, engine/CAPABILITIES.md) on branch.
- [MM] History pivot (since 12-10 automatic, history engine). Engine in channel2/history (style/character/cast/map/kit/sets.js, player.html, render_video.mjs, audio_emu.py). Emu War demo v1 (6.8/10 user review) -> v2 rendered 2026-12-09 (facts in FACTS_emu_war.md), sent in the app + Telegram (demos/emu_war_demo_v2.mp4 committed with the user OK). v2 scored 7.5/10; second episode Pig War (1859) private demo 2026-12-09 to test other periods (pnw.js set, episodes/pig_war.js, generic audio.py from render_video --events, FACTS_pig_war.md; voice atempo 1.1 to reach 135-150 wpm; subscribe overlay at ~15.5 s). Pig War scored ~7.8/10 (user); direction rules in STYLE_GUIDE.md section 9; person() gained turn (three-quarter/profile). Third demo Defenestration of Prague (1618) made to those rules 2026-12-09 (engine/prague.js, episodes/prague_window.js, FACTS_prague_window.md; 17th-c costumes; overlay 7.3 s), sent in the app. Next: user review. 2026-12-10: historical pipeline integrated (prompts, produce.yml engine=history + verify mode, make_video.sh, voice_prep.py, ci_setup.sh, gate history checks, listen.py migration history-pivot-1); studio runs from main. Verify run 48436093269 (Prague, CI build 3m40s, tech checks pass, gate facts ok / creative 74 < 75) -> production resumed via migration history-resume-1. Never upload demos to YouTube.
- [ATW] Analytics + retention loop on main 2026-12-09; MM retention curve added; details (draft-optimisation merge pending): town-story-engine `memory/progress.md`.
  It reuses this repo's `docs/oauth/` callback page + MM's Web client: don't change their protocol.
- [all] Three.js PoC 2 (paused; analytics now done): ~60 s silent comedy "Special Delivery" (courier Ozzie,
  bike + 3-tier cake down a seaside village; gull steals the cherry, laundry sheet, melon stall, fountain bullet
  time, orange avalanche surf, pier, gull customer, falls in the sea). Isolated in `lab/threejs` (no workflow).
  Done: `engine/core.js` (textures, toon materials, stage, lights), `engine/rig.js` (character styles, 17 face
  expressions, painted mouths, gull). To do: moves.js, props.js (village set on a path), fx.js, camera.js,
  player.js + `episodes/delivery.json` + html; generalise render.mjs (now hard-wired to tornado.html); low-res
  contact sheets, full 1080x1920 render, audio, 2-pass encode < 50 MB; Telegram via channel2/notify json; measure
  session tokens since 2026-12-08T21:34:36Z; README comparison (quality, entertainment, cost, speed, reliability,
  daily automation) vs PoC 1 (0.55 s/frame), ATW EEVEE, NS Cycles, MM 2D. No spending, no public upload.
- [all] Memory system: on main in both repos (2026-12-08). Channel 2 (Minute Mayhem) runs from main since 2026-12-10 (studio merged with the user OK).

## Outstanding
- [MM] ep86 v3 (history) PUBLISHED 2026-12-13 22:09 UTC (YouTube 4JSNZCqNuLw): the last history upload.
- [MM] ep49/ep55 artifacts expire 2027-03-10/13: the owner saves them to Google Drive by hand (links in channel2/history/ARCHIVE.md); ask once whether it's done.
- [ALL] Usage priority 2026-12-13: empire/usage.py (ledger/guard), ai.py logs every listener/gate pass, film+gate SLUG for usage.jsonl (workflow, needs merge to main). Open: ATW limit resume (town-story-engine, needs owner OK).
- [ALL] Stickman V3 capabilities tested on stills (episodes/stick_lab.js); PoC 2 ~72; efficiency measured 2026-12-13 (STICKSCRIPT test, see ROADMAP_STICKMAN.md).
- [ALL] Stickman Division: PoC 1 "Button" scored ~64 (owner); V2 = library engine/stickmove.js + engine/stickset.js and PoC 2 "Every Time He Jumps, He Creates a Clone" (episodes/every_jump_clone.js, 32.1 s) sent privately 2026-12-13 for review. No channel/bot/upload yet; waiting for the owner's verdict. Report empire/STICKMAN_DIVISION.md (V2).
- [MM] (superseded by the stickman pivot; history archived) Animation Empire stage 7 (perspective/depth, environments, interiors, lighting, camera choreography, acting, explanatory sequences): see TRACKER NEXT.
