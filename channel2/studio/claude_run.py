"""Run one Claude Code step of a production, aware of the Claude plan's usage limits.

    python3 channel2/studio/claude_run.py STAGE PROMPT_FILE MAX_TURNS [--resumable]

The production uses the user's Claude subscription (CLAUDE_CODE_OAUTH_TOKEN), the same 5-hour / weekly limits as
their own Claude Code sessions. If Claude answers with a usage-limit message, this is NOT a failure: the studio
is told (cli.py limited), the episode waits with everything already finished (story folder, paid voice take,
plates, finished film) and resumes automatically after the reset, from this run. Exit 75 = limited, so the job
stops without the failure path counting it.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from ai import limit_reset  # noqa: E402

LIMITED = 75


def report_limit(stage, reset, text, resumable):
    ep = os.environ.get("EP", "")
    print(f"Claude usage limit at stage {stage}: {text.strip()[-200:]}")
    if ep:
        subprocess.run([sys.executable, str(HERE / "cli.py"), "limited", ep, stage, "--reset", str(reset)] +
                       (["--resumable"] if resumable else []), check=False)


def parse_run(stdout, stderr):
    """`claude -p --output-format json` prints one JSON object: return (answer text + stderr, usage summary).
    Not JSON (old CLI, crash) = the raw output and no usage, so limit detection works exactly as before."""
    try:
        d = json.loads(stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return stdout + stderr, None
    u = d.get("usage") or {}
    usage = {k: u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                      "output_tokens")}
    usage.update(turns=d.get("num_turns"), seconds=round((d.get("duration_ms") or 0) / 1000),
                 api_usd_equiv=d.get("total_cost_usd"), models=sorted((d.get("modelUsage") or {}).keys()),
                 error=bool(d.get("is_error")))     # api_usd_equiv: an API-price estimate only; the plan is not billed per token
    return str(d.get("result") or "") + "\n" + stderr, usage


def main():
    stage, prompt_file, turns = sys.argv[1], sys.argv[2], sys.argv[3]
    resumable = "--resumable" in sys.argv
    prompt = Path(prompt_file).read_text()
    r = subprocess.run(["claude", "-p", prompt, "--dangerously-skip-permissions", "--max-turns", turns,
                        "--output-format", "json"], capture_output=True, text=True)
    out, usage = parse_run((r.stdout or ""), (r.stderr or ""))
    print("\n".join(out.strip().splitlines()[-5:]))
    if usage:
        line = json.dumps({"stage": stage, "ep": os.environ.get("EP", ""), **usage})
        print("CLAUDE_USAGE " + line)
        if os.environ.get("SLUG"):                   # kept with the episode, like town-story-engine's videos/*/usage.jsonl
            f = Path("channel2/stories") / os.environ["SLUG"] / "usage.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, "a") as fh:
                fh.write(line + "\n")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
                f.write(f"Claude usage ({stage}): `{line}`\n")
    reset = limit_reset(out[-2000:])
    if reset and (r.returncode != 0 or len(out) < 2000):
        report_limit(stage, reset, out[-300:], resumable)
        sys.exit(LIMITED)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
