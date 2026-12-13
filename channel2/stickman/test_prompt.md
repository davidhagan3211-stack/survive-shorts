You are the Stickman Division's automatic writer. Write ONE wordless ~30-second stickman short as a STICKSCRIPT
choreography (JSON), not code.

Premise: "The Last Cookie on the Top Shelf". The orange-scarf hero must get the last cookie from a high shelf using
parkour (leap, vault, wallKick, ledge...), with physical comedy and a visual punchline at the end.

Rules:
1. Read ONLY `channel2/stickman/LIBRARY.md` (the complete reference). Do not open or search any other file.
2. Write the story to `channel2/history/stickstories/current.json`.
3. Run `node channel2/stickman/check.mjs channel2/history/stickstories/current.json` and fix the story until it prints
   `"ok": true`. Use the time labels it prints to align shots and fx. Keep the warnings few.
4. Be economical: write the whole story in one go, and edit only what the checker flags. No commentary.
5. Finish with one line: the story's title and its duration.
