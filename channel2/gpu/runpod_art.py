"""Channel-2 GPU artwork benchmark on RunPod (2026-12-05). PREPARED, NOT ACTIVE: runs only with the user's approval
of the exact amount (--approved-usd), the repo variable RUNPOD_ENABLED=true and the secret RUNPOD_API_KEY.

  python3 channel2/gpu/runpod_art.py --preflight --gpus "NVIDIA GeForce RTX 4090,NVIDIA GeForce RTX 3090,NVIDIA RTX A5000"
  python3 channel2/gpu/runpod_art.py --approved-usd 1.00 --max-hourly 0.45 --max-minutes 30 --sha SHA \
      --gpus "..." --jobs channel2/artgen/master_stage2.json --out gpu_art
  python3 studio/ci/runpod_bench.py --reap        # the shared reaper (same ns-bench- pod prefix)

What it does: for each GPU type in --gpus, ONE AT A TIME, start one pod from the official stable-diffusion.cpp CUDA
image (pinned digest), generate the same jobs as the CPU sheet (same model, seeds, prompts, references), download
the images + timings, terminate the pod. A GPU type that is unavailable or above the price cap is skipped.

Spending controls: all of studio/ci/runpod_bench.py's (prepaid only, balance ceiling, catalogue price <= cap and the
created pod's own price re-checked, one pod at a time, deadline per pod, terminate in finally + verified, --reap job
if: always(), in-pod watchdog at max-minutes + 5, container disk only, no volumes), plus:
  - total worst case = number of GPU types x max-hourly x max-minutes must be <= approved-usd;
  - stop before the next GPU if the real spend so far (balance before - now) + the next pod's worst case > approved.
Our API key never enters the pod.
"""
import argparse, json, os, secrets, sys, tarfile, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "studio", "ci"))
import runpod_bench as rb  # noqa: E402  (shared controls: call, balance, preflight, terminate, reap, PREFIX)

IMAGE = "ghcr.io/leejet/stable-diffusion.cpp@sha256:2bc7935d0e171a1f068dd2d8ab9a2528eec590b3e171f7d88584371b9b65ae1e"  # master-cuda, linux/amd64, 2026-12-05
DEFAULT_GPUS = "NVIDIA GeForce RTX 4090,NVIDIA GeForce RTX 3090,NVIDIA RTX A5000"


def run_one(a, gpu, out, bal0):
    """One pod on one GPU type. Returns a report dict; never leaves a pod running."""
    token = secrets.token_hex(16)
    url = f"https://raw.githubusercontent.com/{a.repo}/{a.sha}/channel2/gpu/art_pod.sh"     # generic pod runner
    body = {"name": f"{rb.PREFIX}c2art-{os.environ.get('GITHUB_RUN_ID', 'local')}", "image": IMAGE,
            "gpu": {"id": gpu, "count": 1}, "cloud": a.cloud, "disk": a.disk, "ports": ["8000/http"],
            "env": {"NS_SHA": a.sha, "NS_REPO": a.repo, "NS_JOBS": a.jobs, "NS_IDS": a.ids, "NS_TOKEN": token,
                    "NS_MAXMIN": str(a.max_minutes + 5), "NVIDIA_DRIVER_CAPABILITIES": "all",
                    "NS_RUNNER": a.runner, "NS_KEY": a.key},
            "entrypoint": ["bash", "-c"],
            "cmd": ["export DEBIAN_FRONTEND=noninteractive; apt-get update -qq && apt-get install -y -qq curl git python3 "
                    f">/dev/null && curl -fsSL --retry 3 {url} -o /art_pod.sh && bash /art_pod.sh"]}
    if a.min_ram:
        body["gpu"]["minRamPerGpu"] = a.min_ram          # system RAM (GB): Wan's offloaded experts live in host memory
    rep = {"gpu": gpu, "pod": None, "cost_per_hour": None, "result": "unknown"}
    t_create = time.time(); pid = None; t_running = None
    try:
        try:
            _, pod = rb.call("POST", "/pods", body)
        except rb.ApiError as e:
            rep["result"] = f"not created: {str(e)[:200]}"      # e.g. no instances available: skip this GPU
            print(f"::warning::{gpu}: {rep['result']}")
            return rep
        pid = rep["pod"] = pod.get("id")
        if not pid:
            raise SystemExit(f"::error::no pod id in the create response (keys: {sorted(pod)[:12]})")
        cost = pod.get("cost")
        if cost is None:
            _, p2 = rb.call("GET", f"/pods/{pid}"); cost = p2.get("cost")
        print(f"pod {pid} created on {gpu}: {cost} $/h")
        if cost is None or float(cost) <= 0 or float(cost) > a.max_hourly:
            rep["result"] = f"price {cost} $/h unknown or above the cap: terminated"
            print(f"::error::{rep['result']}")
            return rep
        rep["cost_per_hour"] = float(cost)
        base = f"https://{pid}-8000.proxy.runpod.net/{token}"
        deadline = t_create + a.max_minutes * 60; last = ""; seen = False
        while time.time() < deadline:
            if not seen and time.time() - t_create > a.startup_minutes * 60:           # never pay for a pod that cannot start
                rep["result"] = f"startup timeout: no progress from the pod after {a.startup_minutes} min"
                print(f"::error::{gpu}: {rep['result']}"); return rep
            time.sleep(15)
            _, st = rb.call("GET", f"/pods/{pid}")
            if st.get("status") == "RUNNING" and t_running is None:
                t_running = time.time(); print(f"RUNNING after {t_running - t_create:.0f} s")
            if st.get("status") in ("EXITED", "ERROR", "TERMINATED"):
                rep["result"] = f"pod status {st.get('status')}"; return rep
            prog = rb.fetch(f"{base}/status.txt", timeout=20)
            if prog:
                seen = True
                txt = prog.decode(errors="replace")
                for ln in (txt[len(last):] if txt.startswith(last) else txt).strip().splitlines():
                    print("pod:", ln[:220])
                last = txt
                if "FAILED" in txt:
                    rep["result"] = "pod reported FAILED"; return rep
            if rb.fetch(f"{base}/done.json", os.path.join(out, "done.json"), timeout=20):
                tgz = os.path.join(out, "result.tar.gz")
                if not rb.fetch(f"{base}/result.tar.gz", tgz, timeout=120):
                    rep["result"] = "finished but the result could not be downloaded"; return rep
                with tarfile.open(tgz) as tf:
                    tf.extractall(out, filter="data")
                os.remove(tgz)
                rep["result"] = "ok"; return rep
        rep["result"] = "deadline"
        print(f"::error::{gpu}: deadline of {a.max_minutes} min reached: terminating")
        return rep
    finally:
        if pid and rep["result"] != "ok" and t_running:                     # keep the paid work done so far
            tgz = os.path.join(out, "partial.tar.gz")
            if rb.fetch(f"https://{pid}-8000.proxy.runpod.net/{token}/partial.tar.gz", tgz, timeout=120):
                with tarfile.open(tgz) as tf:
                    tf.extractall(out, filter="data")
                os.remove(tgz); rep["partial_saved"] = True; print("partial results saved")
        t_end = time.time()
        if pid:
            rb.terminate(pid)
        rep["startup_to_running_s"] = round(t_running - t_create) if t_running else None
        rep["pod_lifetime_min"] = round((t_end - t_create) / 60, 2)
        rep["usd_est"] = round((rep["cost_per_hour"] or a.max_hourly) * (t_end - t_create) / 3600, 3) if pid else 0.0
        json.dump(rep, open(os.path.join(out, "runpod.json"), "w"), indent=1)
        print(json.dumps(rep))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--approved-usd", type=float, default=0.0)
    ap.add_argument("--max-hourly", type=float, default=0.45)
    ap.add_argument("--max-minutes", type=int, default=30, help="hard lifetime of EACH pod")
    ap.add_argument("--startup-minutes", type=int, default=15, help="terminate if the pod shows no progress by then")
    ap.add_argument("--max-balance", type=float, default=30.0)
    ap.add_argument("--gpus", default=DEFAULT_GPUS, help="comma list, run in this order, one pod at a time")
    ap.add_argument("--cloud", default="COMMUNITY", choices=["COMMUNITY", "SECURE"])
    ap.add_argument("--jobs", default="channel2/artgen/master_stage2.json")
    ap.add_argument("--ids", default="", help="comma list of job ids (blank = all)")
    ap.add_argument("--runner", default="channel2/artgen/gen_job.py", help="per-job script run in the pod")
    ap.add_argument("--key", default="jobs", help="list in the job file ('clips' for Phase B)")
    ap.add_argument("--min-ram", type=int, default=0, help="minimum system RAM per GPU in GB (0 = RunPod default)")
    ap.add_argument("--disk", type=int, default=40, help="container disk GB (deleted with the pod)")
    ap.add_argument("--first-ok", action="store_true", help="stop after the first GPU type on which a pod actually ran; only 'no instances' moves to the next type")
    ap.add_argument("--sha"); ap.add_argument("--repo", default="davidhagan3211-stack/survive-shorts")
    ap.add_argument("--out", default="gpu_art")
    a = ap.parse_args()
    if not rb.KEY:
        raise SystemExit("::error::RUNPOD_API_KEY is not set: the GPU benchmark is not activated")
    gpus = [g.strip() for g in a.gpus.split(",") if g.strip()]
    worst = round(len(gpus) * a.max_hourly * a.max_minutes / 60, 4)
    print(f"total worst case: {len(gpus)} GPU types x {a.max_hourly} $/h x {a.max_minutes} min = ${worst:.2f} "
          f"(approved ${a.approved_usd:.2f})")
    usable, fatal = [], []
    for g in gpus:                                           # shared preflight, per GPU type (creates nothing)
        fails = []
        rb.preflight(types.SimpleNamespace(gpu=g, cloud=a.cloud, max_hourly=a.max_hourly, max_minutes=a.max_minutes,
                                           approved_usd=a.approved_usd, max_balance=a.max_balance), fails.append)
        gpu_only = [f for f in fails if f.startswith(("GPU '", "price "))]
        fatal += [f for f in fails if f not in gpu_only]
        if gpu_only:
            print(f"::warning::skipping {g}: {'; '.join(gpu_only)}")
        else:
            usable.append(g)
    if a.approved_usd > 0 and worst > a.approved_usd:
        fatal.append(f"total worst case ${worst:.2f} exceeds the approved ${a.approved_usd:.2f}")
    for f in sorted(set(fatal)):
        print(f"::error::preflight: {f}")
    if fatal or not usable:
        raise SystemExit("preflight FAILED: nothing was created")
    print(f"preflight PASSED for: {usable}")
    if a.preflight:
        return
    if a.approved_usd <= 0:
        raise SystemExit("::error::no approved amount: the user must approve the exact cost first")
    bal0 = float(rb.balance().get("balanceAmount", 0))
    reports = []
    for g in usable:
        spent = bal0 - float(rb.balance().get("balanceAmount", bal0))
        nxt = round(a.max_hourly * a.max_minutes / 60, 4)
        if spent + nxt > a.approved_usd:
            print(f"::warning::stopping: spent ${spent:.3f} + next worst case ${nxt:.2f} > approved ${a.approved_usd:.2f}")
            break
        out = os.path.join(a.out, g.replace(" ", "_"))
        os.makedirs(out, exist_ok=True)
        b_before = float(rb.balance().get("balanceAmount", 0))
        rep = run_one(a, g, out, bal0)
        rb.reap()                                             # verified: no pod of ours remains before the next one
        time.sleep(20)
        try:                                                  # real billed cost of this GPU: everything, start-up included
            rep["usd_by_balance"] = round(b_before - float(rb.balance().get("balanceAmount", 0)), 4)
        except Exception:
            rep["usd_by_balance"] = None
        json.dump(rep, open(os.path.join(out, "runpod.json"), "w"), indent=1)
        reports.append(rep)
        if a.first_ok and rep.get("pod"):          # a pod ran (done, deadline or failure): never retry on another card
            break
    time.sleep(20)
    try:
        bal1 = float(rb.balance().get("balanceAmount", 0))
    except Exception:
        bal1 = None
    summary = {"approved_usd": a.approved_usd, "balance_before": bal0, "balance_after": bal1,
               "usd_by_balance": round(bal0 - bal1, 3) if bal1 is not None else None, "pods": reports}
    os.makedirs(a.out, exist_ok=True)
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))
    if not any(r["result"] == "ok" for r in reports):
        sys.exit(1)


if __name__ == "__main__":
    main()
