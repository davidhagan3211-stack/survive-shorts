"""Measures what the memory system really saves (user, 2026-12-08: "Measure actual token savings").

    python3 memory/bench.py DIR REPO LABEL   -> one JSON line per question in memory/bench_results.jsonl

Runs each question as a fresh headless Claude Code session in DIR (haiku: cheapest; context tokens do not depend on
the model) and records the tokens it really used: input + cache write + cache read + output, turns, answer."""
import json, os, subprocess, sys, time, pathlib
d, repo, label = sys.argv[1:4]
Q = {"survive-shorts": [
  "Reply with the single word OK.",
  "Which narrator voice and speed does Minute Mayhem (Channel 2) use? Answer in one line.",
  "In the studio 3D engine, how should shot height be set for a floating or raised Max? One line.",
  "Which YouTube channel must Channel 2 never upload to, and which video must never be re-uploaded? One line.",
  "List the project's current outstanding tasks in at most three short lines."],
 "town-story-engine": [
  "Reply with the single word OK.",
  "When does the daily bot run, and what happens if nobody replies to the idea message? One line.",
  "Why does the publish job not install FFmpeg before the YouTube upload? One line.",
  "What caption style do the videos use (words per caption, highlight)? One line.",
  "List the project's current outstanding tasks in at most three short lines."]}[repo]
out = pathlib.Path(os.environ.get("BENCH_OUT", "bench_results.jsonl"))
for i, q in enumerate(Q):
    t = time.time()
    r = subprocess.run(["claude", "-p", q, "--output-format", "json", "--max-turns", "10", "--model", "haiku",
                        "--allowedTools", "Read,Grep,Glob"], cwd=d, capture_output=True, text=True)
    try: j = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: j = {}
    u = j.get("usage") or {}
    rec = dict(repo=repo, label=label, q=i, turns=j.get("num_turns"), secs=round(time.time()-t),
               input=u.get("input_tokens",0), cache_write=u.get("cache_creation_input_tokens",0),
               cache_read=u.get("cache_read_input_tokens",0), output=u.get("output_tokens",0),
               cost=round(float(j.get("total_cost_usd") or 0),5), answer=(j.get("result") or r.stderr[-300:])[:400])
    rec["total"] = rec["input"] + rec["cache_write"] + rec["cache_read"] + rec["output"]
    with out.open("a") as f: f.write(json.dumps(rec) + "\n")
    print(rec["label"], repo, i, rec["total"], rec["turns"], flush=True)
