# Known problems and fixes (symptom -> cause -> fix -> where)

- [all] Bot production fails with usage_limit_reached -> the shared Claude 5-hour limit (user sessions, tests, three
  channels) -> run heavy tests away from 08:00/09:00/14:00/16:00; MM pauses and resumes (`claude_run.py`); ATW fails the slot.
- [all] Workflow file unparseable ("No jobs were run") -> unquoted `: ` in a one-line `run:` -> use `run: |`; run actionlint.
- [all] workflow_dispatch on a branch fails -> the workflow file must also exist on main.
- [MM] Script JSON from Claude sometimes malformed -> structured output + repair + retry (`channel2/studio`).
- [NS] Local Blender on the Chromebook gets killed (2.7 GB RAM) -> everything heavy runs on GitHub Actions.
- [all] Production interrupted by the 5-hour limit -> development sessions use ~33 eq/day (20-40 videos' worth), long contexts (~216k cached tokens per call); 13 Dec 16:05 limit came from usage outside this container -> `empire/usage.py guard` + CLAUDE.md rule, fresh short sessions -> empire/USAGE_PRIORITY.md
