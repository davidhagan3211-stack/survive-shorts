"""Job 1 of the survive bot: 5 scored "Would you survive...?" ideas -> Telegram -> your pick.

    python bot/pick.py --out bot_out/idea.json [--wait-minutes 60] [--idea "Would you survive ..."] [--slot "..."]

1. Mixes random scenario x time limit x twist sparks (bot/seeds/), skipping scenarios already used.
2. Claude Code (headless, read-only tools) turns them into 5 ideas scored 0-20, never repeating anything in
   used_ideas.txt or free/stories/.
3. Sends them to Telegram (its own bot; every message starts "🧭 NEVER SOLVED") and waits for "1".."5", "new" or
   "skip". No reply before the deadline = the top score.
Writes the chosen idea as JSON to --out and "name=" / "skip=" lines to $GITHUB_OUTPUT.
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tg  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "bot" / "seeds"
USED = ROOT / "used_ideas.txt"
STORIES = ROOT / "free" / "stories"
MAX_NEW = 3
BIOMES = ["volcano", "desert", "ocean", "space", "jungle", "arctic", "city"]


def lines(name):
    return [l.strip() for l in (SEEDS / name).read_text().splitlines() if l.strip() and not l.startswith("#")]


def used_lines():
    return [l.strip() for l in USED.read_text().splitlines() if l.strip() and not l.startswith("#")] if USED.exists() else []


def taken_names():
    names = {p.name for p in STORIES.iterdir() if p.is_dir()} if STORIES.exists() else set()
    return names | {l.split("|")[1].strip() for l in used_lines() if l.count("|") >= 2}


def sparks(n, rng, used):
    scen = [l for l in lines("scenarios.txt") if not any(l.split("|")[1].strip()[:30] in u for u in used)]
    rng.shuffle(scen)
    out = []
    for s in scen[:n]:
        biome, what = [x.strip() for x in s.split("|", 1)]
        out.append(f"{biome} / {what} / {rng.choice(lines('limits.txt'))} / {rng.choice(lines('twists.txt'))}")
    return out


PROMPT = """You are pitching ideas for "Never Solved", a YouTube Shorts channel of 30-second stickman animations:
"Would you survive ...?" Each video follows ONE named stickman hero through a survival scenario: short past-tense
narration, time jumps, a clever survival trick, a reversal and a dry punchline. Read free/PLAN_GUIDE.md (format and
what the engine can draw, and the "Story rules") and free/stories/sandstorm_omar/plan.json (the reference) first.

Sparks (biome / scenario / time limit / twist). Most are weak on purpose: merge, twist or improve them:
{sparks}

Already made (never repeat the scenario, the survival trick or the punchline of any of these, and don't reuse a
hero name):
{used}

Make exactly 5 strong, different ideas, using at least 3 different biomes. Each one:
- biome: one of {biomes}. Everything the story needs must be drawable with the engine's props and moves
  (PLAN_GUIDE.md): no crowds, no animals except a shark fin or a fox, nothing gory.
- key_object: the ONE everyday object the whole story turns on (a ball of string, a frying pan, a flashlight): it is
  in the title, it causes the problem AND the solution. Every object in the idea must be a prop the engine already
  has (PLAN_GUIDE.md props list): no stand-ins, so never pitch a phone, boat, truck, dog, map, knife...
- The story must work with the sound off (every step visible) and every event must matter. If it has a storm,
  the storm must be seen (dark sky, storm weather), not just said.
- title_text: the cover, "WOULD YOU SURVIVE <SCENARIO>?" in 5-8 words, ALL CAPS, instantly visual.
- hero: a short, friendly first name (not Dave).
- first_line: sentence 1 of the script: names the hero and drops them in the danger, under 10 words.
- trick: the clever (but harmless, not copyable-dangerous) survival move.
- last_line: a dry, funny punchline.
- score 0-20 honestly: hook is instantly visual (0-4), stakes (0-4), cleverness of the trick + key object (0-4),
  visual variety the engine can show (0-4), punchline (0-4). Spread the scores.

Answer with ONLY a JSON array, no other text:
[{{"name": "short_snake_case_folder_name", "title_text": "WOULD YOU SURVIVE ...?", "biome": "ocean",
   "hero": "Mia", "first_line": "...", "story": "2 sentences: how it escalates", "key_object": "...", "trick": "...",
   "last_line": "...", "sparks": "the spark it came from", "score": 15, "why": "strongest and weakest point"}}, ...]
"""


def claude_ideas(sp, used):
    prompt = PROMPT.format(sparks="\n".join(f"- {s}" for s in sp), used="\n".join(f"- {u}" for u in used[-60:])
                           or "- (nothing yet)", biomes=", ".join(BIOMES))
    for attempt in range(3):
        r = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--max-turns", "25",
                            "--allowedTools", "Read,Glob,Grep"], cwd=ROOT, capture_output=True, text=True, timeout=900)
        try:
            text = json.loads(r.stdout)["result"]
            ideas = json.loads(text[text.index("["): text.rindex("]") + 1])
            ideas = [i for i in ideas if isinstance(i, dict) and i.get("title_text") and i.get("name")
                     and i.get("biome") in BIOMES and i.get("hero")]
            if len(ideas) >= 5:
                return ideas
        except (ValueError, KeyError, TypeError):
            pass
        print(f"Claude's answer couldn't be read (try {attempt + 1}): {r.stdout[-500:]} {r.stderr[-500:]}")
    raise SystemExit("Claude didn't return 5 ideas")


def clean(ideas):
    taken = taken_names()
    used_heroes = {m.group(1).lower() for l in used_lines() for m in [re.search(r"hero=(\w+)", l)] if m}
    out = []
    for i in ideas:
        base = re.sub(r"[^a-z0-9_]+", "_", str(i["name"]).lower()).strip("_")[:30] or "story"
        name, k = base, 2
        while name in taken:
            name, k = f"{base}_{k}", k + 1
        taken.add(name)
        i["name"] = name
        try:
            i["score"] = int(i.get("score", 0))
        except (TypeError, ValueError):
            i["score"] = 0
        if str(i.get("hero", "")).lower() in used_heroes:
            i["score"] -= 3                       # a used hero name sinks it (the writer renames them anyway)
        out.append(i)
    return sorted(out, key=lambda i: -i["score"])[:5]


def message(ideas, wait_min, slot):
    out = [f"{slot}: 5 ideas for the next video\n"]
    for n, i in enumerate(ideas, 1):
        out.append(f"{n}. [{i['score']}/20] {i['title_text']}  ({i['biome']})\n"
                   f"   {i.get('first_line', '')}\n   {i.get('story', '')}\n   Trick: {i.get('trick', '')}\n"
                   f"   Ends: {i.get('last_line', '')}\n")
    out.append(f"Reply 1-5 to pick, \"new\" for 5 fresh ideas, or \"skip\" for no video.\n"
               f"No reply in {wait_min} min = #1.\n(Reply here, in this NEVER SOLVED chat.)")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--wait-minutes", type=float, default=60)
    ap.add_argument("--idea", default="", help="skip the list: use this premise")
    ap.add_argument("--name", default="")
    ap.add_argument("--slot", default="Today")
    a = ap.parse_args()
    gh_out = open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a")
    rng = random.Random()

    if a.idea.strip():
        words = re.sub(r"(?i)^would you survive\s*", "", a.idea.strip()).split()
        choice = clean([{"name": a.name.strip() or "_".join(words[:3]), "title_text": a.idea.strip().upper(),
                         "first_line": "", "biome": "", "hero": "", "sparks": "your own idea", "score": 0}])[0]
        how = "your own idea"
    else:
        choice = None
        for round_ in range(MAX_NEW + 1):
            ideas = clean(claude_ideas(sparks(30, rng, used_lines()), used_lines()))
            offset = tg.skip_old_updates()
            tg.send(message(ideas, int(a.wait_minutes), a.slot))
            deadline, reply = time.time() + a.wait_minutes * 60, None
            for text, offset in tg.wait_for_reply(offset, deadline):
                t = text.lower().strip(" .!#")
                if t in {"1", "2", "3", "4", "5"} and int(t) <= len(ideas):
                    reply = int(t)
                    break
                if t in {"skip", "new"}:
                    reply = t
                    break
                tg.send('Reply with a number 1-5, "new" or "skip".')
            tg._call("getUpdates", offset=offset, timeout=0)       # mark the reply as read
            if reply == "skip":
                tg.send("OK, no video this time. 👍")
                print("skip=true", file=gh_out)
                return
            if reply == "new":
                if round_ == MAX_NEW:
                    tg.send(f"That's the most fresh lists for one run, so I'll make #1: {ideas[0]['title_text']}")
                    choice, how = ideas[0], "auto (list limit)"
                    break
                tg.send("Making 5 fresh ideas... 🔄")
                continue
            choice, how = (ideas[reply - 1], f"you picked #{reply}") if reply else (ideas[0], "no reply: top score")
            break

    choice["picked"] = how
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(choice, indent=2))
    tg.send(f"✅ Making \"{choice['title_text']}\" ({how}).\n{choice.get('first_line', '')}\n\n"
            f"Script, voice and drawing now. I'll send the link when it's up (~20 min).")
    print(f"name={choice['name']}", file=gh_out)
    print("skip=false", file=gh_out)
    print(json.dumps(choice, indent=2))


if __name__ == "__main__":
    main()
