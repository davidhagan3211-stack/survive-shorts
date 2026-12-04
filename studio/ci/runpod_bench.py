"""RunPod GPU render benchmark controller (2026-12-04). PREPARED, NOT ACTIVE: needs the user's explicit approval of
the exact cost, the repo variable RUNPOD_ENABLED=true and the secret RUNPOD_API_KEY (none of these exist yet).

python3 studio/ci/runpod_bench.py --approved-usd 2.00 --max-hourly 0.60 --max-minutes 45 --sha SHA --board B \
    --frames 600-659 --args "--res 0.34 --samples 10 --fast" --out gpu_out [--gpu "NVIDIA GeForce RTX 4090"]
python3 studio/ci/runpod_bench.py --reap      # terminate every pod this pipeline started (name prefix ns-bench-)

Spending controls, in order (any failure = no pod is started, or the pod is terminated):
  1. hard cap by design: RunPod is prepaid; the account must hold only the approved amount (no auto top-up), and
     the run refuses if the balance exceeds --max-balance (so a mistaken big top-up cannot be spent through this
     tool) or if billing is not PREPAID. The prepaid balance is the only true hard limit.
  2. worst case = max-hourly x max-minutes must be <= approved; refused otherwise.
  3. the pod's real hourly cost (returned at creation) must be <= max-hourly, else it is terminated at once.
  4. one pod only; refused if any ns-bench- pod already exists (no duplicates).
  5. a deadline: max-minutes from creation, then terminate whatever state it is in.
  6. termination in a finally block, then verified by listing pods; the workflow also runs --reap if: always().
  7. inside the pod a watchdog terminates the pod itself at max-minutes + 5 (its injected pod key, best effort).
The API key never enters the pod: the pod only gets the repo sha, frames, args and a random result token.
"""
import argparse, json, os, secrets, sys, tarfile, time, urllib.error, urllib.request

API = "https://api.runpod.io/v2"
PREFIX = "ns-bench-"
KEY = os.environ.get("RUNPOD_API_KEY", "")


def call(method, path, body=None, ok=(200, 201, 202, 204)):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        txt = e.read()[:300].decode(errors="replace")
        if e.code in ok:
            return e.code, {}
        raise SystemExit(f"RunPod API {method} {path}: HTTP {e.code} {txt}")


def ours():
    _, j = call("GET", "/pods")
    return [p for p in j.get("pods", []) if str(p.get("name", "")).startswith(PREFIX)]


def terminate(pid):
    call("DELETE", f"/pods/{pid}", ok=(204, 404))
    print(f"terminated pod {pid}")


def reap():
    left = ours()
    for p in left:
        terminate(p["id"])
    time.sleep(5)
    still = [p for p in ours() if p.get("status") != "TERMINATED"]
    if still:
        raise SystemExit(f"::error::pods still present after termination: {[p['id'] for p in still]} - terminate them in the RunPod console")
    print(f"reaper: {len(left)} pod(s) terminated, none left")


def fetch(url, path=None, timeout=60):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            data = r.read()
    except Exception:
        return None
    if path:
        open(path, "wb").write(data)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reap", action="store_true")
    ap.add_argument("--approved-usd", type=float, default=0.0)
    ap.add_argument("--max-hourly", type=float, default=0.60)
    ap.add_argument("--max-minutes", type=int, default=45)
    ap.add_argument("--max-balance", type=float, default=11.0, help="refuse if the prepaid balance is above this")
    ap.add_argument("--gpu", default="NVIDIA GeForce RTX 4090")
    ap.add_argument("--cloud", default="COMMUNITY", choices=["COMMUNITY", "SECURE"])
    ap.add_argument("--sha"); ap.add_argument("--board"); ap.add_argument("--frames"); ap.add_argument("--args", default="")
    ap.add_argument("--repo", default="davidhagan3211-stack/survive-shorts")
    ap.add_argument("--out", default="gpu_out")
    ap.add_argument("--dry-run", action="store_true", help="check the controls and print the pod request; start nothing")
    a = ap.parse_args()
    if not KEY:
        raise SystemExit("::error::RUNPOD_API_KEY is not set: the GPU benchmark is not activated")
    if a.reap:
        return reap()
    # ---- controls 1-4 (before any pod exists)
    worst = a.max_hourly * a.max_minutes / 60
    if a.approved_usd <= 0:
        raise SystemExit("::error::no approved amount: the user must approve the exact cost first")
    if worst > a.approved_usd:
        raise SystemExit(f"::error::worst case ${worst:.2f} (${a.max_hourly}/h x {a.max_minutes} min) exceeds the approved ${a.approved_usd:.2f}")
    _, bal = call("GET", "/billing/balance")
    print(f"balance ${bal.get('balanceAmount')} ({bal.get('billingMode')})")
    if bal.get("billingMode") != "PREPAID":
        raise SystemExit("::error::account is not prepaid: refusing (no hard spending cap)")
    if float(bal.get("balanceAmount", 0)) > a.max_balance:
        raise SystemExit(f"::error::balance ${bal.get('balanceAmount')} is above ${a.max_balance:.2f}: load only the minimum credit")
    if ours():
        raise SystemExit("::error::a benchmark pod already exists: run the reaper first")
    token = secrets.token_hex(16)
    url_job = f"https://raw.githubusercontent.com/{a.repo}/{a.sha}/studio/ci/pod_job.sh"
    body = {"name": f"{PREFIX}{os.environ.get('GITHUB_RUN_ID', 'local')}", "image": "nvidia/cuda:12.4.1-runtime-ubuntu22.04",
            "gpu": {"id": a.gpu, "count": 1}, "cloud": a.cloud, "disk": 30, "ports": ["8000/http"],
            "env": {"NS_SHA": a.sha, "NS_REPO": a.repo, "NS_BOARD": a.board, "NS_FRAMES": a.frames, "NS_ARGS": a.args,
                    "NS_TOKEN": token, "NS_MAXMIN": str(a.max_minutes + 5)},
            "entrypoint": ["bash", "-c"], "cmd": [f"curl -fsSL {url_job} -o /pod_job.sh && bash /pod_job.sh"]}
    if a.dry_run:
        print("DRY RUN: all pre-start controls passed; would create:")
        print(json.dumps({**body, "env": {**body["env"], "NS_TOKEN": "<random>"}}, indent=1))
        return
    os.makedirs(a.out, exist_ok=True)
    t_create = time.time(); pid = None; cost_hr = None; result = "unknown"
    try:
        _, pod = call("POST", "/pods", body)
        pid = pod.get("id")
        cost_hr = float(pod.get("cost") or 0)
        print(f"pod {pid} created, ${cost_hr}/h")
        if not pid:
            raise SystemExit(f"::error::no pod id in the create response: {str(pod)[:200]}")
        if cost_hr > a.max_hourly:                                                    # control 3
            raise SystemExit(f"::error::pod costs ${cost_hr}/h, above the ${a.max_hourly}/h limit")
        base = f"https://{pid}-8000.proxy.runpod.net/{token}"
        deadline = t_create + a.max_minutes * 60                                      # control 5
        t_running = None
        while time.time() < deadline:
            time.sleep(20)
            _, st = call("GET", f"/pods/{pid}")
            if st.get("status") == "RUNNING" and t_running is None:
                t_running = time.time(); print(f"running after {t_running - t_create:.0f} s")
            if st.get("status") in ("EXITED", "ERROR", "TERMINATED"):
                raise SystemExit(f"::error::pod status {st.get('status')}")
            prog = fetch(f"{base}/status.txt", timeout=20)
            if prog:
                print("pod:", prog.decode(errors="replace").strip()[-160:])
            if fetch(f"{base}/done.json", os.path.join(a.out, "done.json"), timeout=20):
                if not fetch(f"{base}/result.tar.gz", os.path.join(a.out, "result.tar.gz"), timeout=90):
                    raise SystemExit("::error::pod finished but the result could not be downloaded")
                with tarfile.open(os.path.join(a.out, "result.tar.gz")) as tf:
                    tf.extractall(a.out, filter="data")
                result = "ok"; break
        else:
            result = "deadline"
            print(f"::error::deadline of {a.max_minutes} min reached: terminating")
    finally:
        if pid:
            terminate(pid)                                                            # control 6
        mins = (time.time() - t_create) / 60
        spent = (cost_hr or a.max_hourly) * mins / 60
        json.dump({"pod": pid, "cost_per_hour": cost_hr, "minutes_billed_est": round(mins, 1), "usd_est": round(spent, 3),
                   "result": result, "gpu": a.gpu, "cloud": a.cloud}, open(os.path.join(a.out, "runpod.json"), "w"), indent=1)
        print(f"pod lifetime {mins:.1f} min, estimated charge ${spent:.2f}")
    reap()
    if result != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
