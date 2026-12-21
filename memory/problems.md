# Known problems and fixes (symptom -> cause -> fix -> where)

- 2026-12-21 [SH audio] Openverse anonymous search throttles after ~10-20 searches/day (curl exit 22 on every query, backoff does not help) -> music + 12 SFX silently missing -> channel2/stickman/hybrid/audio.py falls back to Wikimedia Commons audio (no key; CC0/PD/CC BY filter) after the first Openverse failure.
- [all] Bot production fails with usage_limit_reached -> the shared Claude 5-hour limit (user sessions, tests, three
  channels) -> run heavy tests away from 08:00/09:00/14:00/16:00; MM pauses and resumes (`claude_run.py`); ATW fails the slot.
- [all] Workflow file unparseable ("No jobs were run") -> unquoted `: ` in a one-line `run:` -> use `run: |`; run actionlint.
- [all] workflow_dispatch on a branch fails -> the workflow file must also exist on main.
- [MM] Script JSON from Claude sometimes malformed -> structured output + repair + retry (`channel2/studio`).
- [NS] Local Blender on the Chromebook gets killed (2.7 GB RAM) -> everything heavy runs on GitHub Actions.
- [all] Production interrupted by the 5-hour limit -> development sessions use ~33 eq/day (20-40 videos' worth), long contexts (~216k cached tokens per call); 13 Dec 16:05 limit came from usage outside this container -> `empire/usage.py guard` + CLAUDE.md rule, fresh short sessions -> empire/USAGE_PRIORITY.md
- 2026-12-20 Stick Happens silent 12-18 20:02 -> 12-20: c2-studio-bot listener's checkout hit a GitHub connection reset (3 retries) and the self-chain died; no cron fallback. Fix: re-dispatch c2-studio-bot.yml on main (done 16:34); durable fix (watchdog cron that starts it only if none running) proposed, not built.
- 2026-12-20 ATW no scheduled shorts 12-17 -> 12-20: atw-slots.yml cron "0 7,8,11,... * * *" is one line, bot/slots.py did int(sched.split()[1]) -> ValueError every run. Fix deployed to town-story-engine main 81d14cb (owner OK 2026-12-20 18:00; only bot/slots.py + test); slot 2026-12-20 16 recorded as started (manual run 50651854546) so a re-run cannot duplicate it.
- 2026-12-21 [ATW] daily-short 08:20 run failed: runner apt update hit packages.microsoft.com 403 in .github/actions/setup, fail-fast cancelled all renders (transient GitHub runner source). Not fixed (Roblox untouched per owner); fix would be `apt-get update || true` in the setup action. Same guard added to c2-sinking-episode.yml.
