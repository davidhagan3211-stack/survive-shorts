"""GitHub REST calls the studio needs (stdlib only), authorised by the workflow's own GITHUB_TOKEN."""
import json
import os
import urllib.error
import urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "davidhagan3211-stack/survive-shorts")
REF = os.environ.get("STUDIO_REF", "claude/keen-knuth-amfuv4")


def api(path, data=None, method=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}",
                                 data=json.dumps(data).encode() if data is not None else None, method=method,
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        return json.loads(body) if body else {}


def dispatch(workflow, inputs):
    if workflow == "cancel_run":
        try:
            api(f"actions/runs/{inputs['run_id']}/cancel", {}, "POST")
        except urllib.error.HTTPError as e:
            print(f"cancel run: HTTP {e.code}")
        return
    api(f"actions/workflows/{workflow}/dispatches", {"ref": REF, "inputs": inputs}, "POST")
    print(f"dispatched {workflow} {inputs}")


def stickman_pick_running():
    """True while the Never Solved stickman bot's 'pick' job may be waiting for a Telegram reply."""
    try:
        for status in ("in_progress", "queued"):
            runs = api(f"actions/workflows/daily-survive.yml/runs?status={status}&per_page=5")["workflow_runs"]
            for r in runs:
                jobs = api(f"actions/runs/{r['id']}/jobs")["jobs"]
                if any(j["name"] == "pick" and j["status"] != "completed" for j in jobs):
                    return True
    except Exception as e:
        print(f"stickman check failed ({type(e).__name__}); assuming it is running")
        return True
    return False
