"""Run one Claude Code step of a production, aware of the Claude plan's usage limits.

    python3 channel2/studio/claude_run.py STAGE PROMPT_FILE MAX_TURNS [--resumable]

The production uses the user's Claude subscription (CLAUDE_CODE_OAUTH_TOKEN), the same 5-hour / weekly limits as
their own Claude Code sessions. If Claude answers with a usage-limit message, this is NOT a failure: the studio
is told (cli.py limited), the episode waits with everything already finished (story folder, paid voice take,
plates, finished film) and resumes automatically after the reset, from this run. Exit 75 = limited, so the job
stops without the failure path counting it.
"""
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


def main():
    stage, prompt_file, turns = sys.argv[1], sys.argv[2], sys.argv[3]
    resumable = "--resumable" in sys.argv
    prompt = Path(prompt_file).read_text()
    r = subprocess.run(["claude", "-p", prompt, "--dangerously-skip-permissions", "--max-turns", turns,
                        "--output-format", "text"], capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    print("\n".join(out.strip().splitlines()[-5:]))
    reset = limit_reset(out[-2000:])
    if reset and (r.returncode != 0 or len(out) < 2000):
        report_limit(stage, reset, out[-300:], resumable)
        sys.exit(LIMITED)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
