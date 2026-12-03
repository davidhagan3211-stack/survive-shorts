"""Run bookkeeping from the GitHub API (needs GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID; uses the gh CLI).

python3 studio/ci/runinfo.py metrics OUT.json [PARTS_DIR] [--refilled N] [--production DIR]
    render wall time, runner minutes, per-part timings and retries, failure rate, cost, QC result
python3 studio/ci/runinfo.py failure OUT.txt
    which jobs failed and the exact error lines from their logs (GitHub already masks secrets in logs)
"""
import json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path

REPO, RUN = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"]
# Public repository: standard GitHub-hosted runners cost nothing. The notional figure is what the same minutes would
# cost in a private repo at this assumed per-minute price for a 2-core Linux runner (check GitHub's current pricing).
PRICE = float(os.environ.get("RUNNER_USD_PER_MIN", "0.008"))


def gh(*a):
    return subprocess.run(["gh", "api", *a], capture_output=True, text=True).stdout


def jobs():
    out = []
    page = 1
    while True:
        d = json.loads(gh(f"repos/{REPO}/actions/runs/{RUN}/jobs?per_page=100&page={page}") or "{}")
        out += d.get("jobs", [])
        if len(d.get("jobs", [])) < 100:
            return out
        page += 1


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def metrics(out, parts_dir=None, refilled=0, prod=None):
    J = [dict(j, name=j["name"].split(" / ")[-1]) for j in jobs() if j.get("started_at")]   # "go / render (3)" when called
    mins = 0.0
    rows = []
    for j in J:
        a, b = t(j["started_at"]), t(j.get("completed_at")) or datetime.now(t(j["started_at"]).tzinfo)
        d = max(0.0, (b - a).total_seconds() / 60)
        mins += -(-d // 1) if d > 0 else 0              # GitHub bills each job rounded up to the minute
        rows.append(dict(name=j["name"], conclusion=j.get("conclusion"), minutes=round(d, 1)))
    R = [j for j in J if j["name"].startswith(("render", "refill"))]
    wall = 0.0
    done = [t(j["completed_at"]) for j in R if j.get("completed_at")]
    if R and done:
        a = min(t(j["started_at"]) for j in R)
        wall = (max(done) - a).total_seconds() / 60
    rend = [j for j in J if j["name"].startswith("render") and j.get("conclusion") != "skipped"]
    failed = [j["name"] for j in rend if j.get("conclusion") not in ("success", "skipped", None)]
    per = []
    if parts_dir:
        for p in sorted(Path(parts_dir).rglob("_part_*.json")):
            try:
                per.append(json.loads(p.read_text()))
            except Exception:
                pass
    fr = sum(p.get("frames", 0) for p in per)
    secs = sum(p.get("seconds", 0) for p in per)
    m = dict(run_id=RUN, repo=REPO, jobs=rows, parts=len(rend), failed_parts=len(failed), failed_part_names=failed,
             failure_rate=round(len(failed) / len(rend), 3) if rend else 0.0,
             parts_retried_in_job=sum(1 for p in per if p.get("attempts", 1) > 1), refilled_frames=refilled,
             frames_rendered=fr, render_seconds_per_frame=round(secs / fr, 1) if fr else None,
             render_wall_min=round(wall, 1), runner_minutes=int(mins),
             cost_usd_actual=0.0, cost_note="public repo: GitHub-hosted runners are free",
             cost_usd_notional_private=round(mins * PRICE, 2), price_per_min_assumed=PRICE, elevenlabs_credits=0)
    if prod and Path(prod, "qc_summary.json").exists():
        q = json.loads(Path(prod, "qc_summary.json").read_text())["summary"]
        m["qc"] = dict(overall=q["overall"], verdicts=q["verdicts"], categories=q["categories"])
    if prod and Path(prod, "production.json").exists():
        m.update({k: v for k, v in json.loads(Path(prod, "production.json").read_text()).items() if k not in m})
    for k, e in (("label", "LABEL"), ("board", "BOARD")):    # failed before the plan was written: use the inputs
        if not m.get(k) and os.environ.get(e):
            m[k] = os.environ[e]
    json.dump(m, open(out, "w"), indent=1)
    print(json.dumps({k: m[k] for k in ("parts", "failed_parts", "render_wall_min", "runner_minutes", "refilled_frames")}))


PAT = re.compile(r"::error::|Error|Traceback|exited|missing|Killed|No space|timed out|cancel|File \"", re.I)


def failure(out):
    J = jobs()
    bad = [j for j in J if j.get("conclusion") in ("failure", "timed_out", "cancelled")]
    lines = []
    for j in bad:
        lines.append(f"✗ {j['name']}: {j['conclusion']}")
        step = next((s["name"] for s in j.get("steps", []) if s.get("conclusion") in ("failure", "timed_out", "cancelled")), None)
        if step:
            lines.append(f"  step: {step}")
        log = gh("--allow-escape-sequences", f"repos/{REPO}/actions/jobs/{j['id']}/logs")
        hits, ctx = [], []
        for raw in log.splitlines():
            if "\x1b[36;1m" in raw or "\x1b[36m" in raw:      # the step's own script echoed back: not a reason
                continue
            ln = re.sub(r"^\S+Z ", "", raw)                    # drop the timestamp
            ln = re.sub(r"\x1b\[[0-9;]*m", "", ln).strip()
            if not ln or "DeprecationWarning" in ln or "punycode" in ln or ln.startswith(("##[group]", "##[endgroup]", "shell:", "env:")):
                continue
            if ln.startswith("##[error]") and not hits:
                hits += ctx[-6:]                                # the lines just before the first error = the reason
            if PAT.search(ln):
                hits.append(ln[:220])
            ctx.append(ln[:220])
        hits = list(dict.fromkeys(hits))
        lines += ["  " + h for h in hits[-12:]] or ["  (no error lines found in the log)"]
    if not bad:
        lines.append("no failed jobs recorded")
    Path(out).write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    if sys.argv[1] == "metrics":
        a = sys.argv
        metrics(a[2], a[3] if len(a) > 3 and not a[3].startswith("--") else None,
                int(a[a.index("--refilled") + 1]) if "--refilled" in a else 0,
                a[a.index("--production") + 1] if "--production" in a else None)
    elif sys.argv[1] == "failure":
        failure(sys.argv[2])
