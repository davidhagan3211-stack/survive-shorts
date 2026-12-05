"""RunPod GPU render benchmark controller (2026-12-04, controls tightened 2026-12-05).
REST v2 only (https://api.runpod.io/v2): no GraphQL, no serverless. Key scopes used: pods read/write, billing read,
account read, catalog read. The key comes from the env var RUNPOD_API_KEY (GitHub secret) and is never printed.

  python3 studio/ci/runpod_bench.py --preflight                 # checks only; never creates anything
  python3 studio/ci/runpod_bench.py --approved-usd 1.00 --max-hourly 0.60 --max-minutes 45 --sha SHA --board B \
      --frames 600-659 --final-frames 600-605 --args "--res 0.34 --samples 10 --fast" --out bench_gpu
  python3 studio/ci/runpod_bench.py --reap                      # terminate every pod this pipeline started

Reusable for any channel: nothing here is specific to one board; the pod renders whatever board/frames it is given.

Spending controls (any failure = no pod is started, or the pod is terminated at once):
  1. billing must be PREPAID; balance must be <= --max-balance (stops spending through an unexpected big top-up).
     Note: the prepaid balance caps total loss, but it is NOT the approved budget: controls 2-6 enforce the budget.
  2. worst case = max-hourly x max-minutes must be <= approved-usd.
  3. the catalogue price of the GPU must be <= max-hourly before creating; the created pod's own price is
     re-checked and the pod is terminated if it is higher or unknown.
  4. one pod only: refused if any ns-bench- pod exists; account spend rate must allow only this pod.
  5. deadline: max-minutes from creation, then terminate whatever state it is in. The pod also aborts early (and
     is terminated) if Blender cannot see the GPU (a CPU fallback would waste money and measure nothing).
  6. termination in a finally block, verified by listing pods afterwards; the workflow also runs --reap
     with if: always(); an in-pod watchdog deletes the pod at max-minutes + 5 (RunPod's pod-scoped key, best effort).
  7. no volumes or network storage are requested (container disk only, deleted with the pod).
Our API key never enters the pod: the pod only gets the repo sha, frames, args and a random result token.
"""
import argparse, json, os, secrets, sys, tarfile, time, urllib.error, urllib.parse, urllib.request

API = "https://api.runpod.io/v2"
PREFIX = "ns-bench-"
KEY = os.environ.get("RUNPOD_API_KEY", "")


class ApiError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg); self.code = code


def call(method, path, body=None, ok=(200, 201, 202, 204)):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                                          "User-Agent": "ns-studio-bench/1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        txt = e.read()[:300].decode(errors="replace").replace(KEY, "***") if KEY else ""
        if e.code in ok:
            return e.code, {}
        raise ApiError(e.code, f"RunPod API {method} {path}: HTTP {e.code} {txt}")


def ours():
    _, j = call("GET", "/pods")
    pods = j.get("pods", j if isinstance(j, list) else [])
    return [p for p in pods if str(p.get("name", "")).startswith(PREFIX)]


def terminate(pid):
    call("DELETE", f"/pods/{pid}", ok=(204, 404))
    print(f"terminated pod {pid}")


def reap():
    left = [p for p in ours() if p.get("status") != "TERMINATED"]
    for p in left:
        terminate(p["id"])
    for _ in range(6):
        time.sleep(5)
        still = [p for p in ours() if p.get("status") != "TERMINATED"]
        if not still:
            print(f"reaper: {len(left)} pod(s) terminated; no ns-bench pods remain")
            return True
    raise SystemExit(f"::error::pods still present after termination: {[p['id'] for p in still]} - terminate them in the RunPod console")


def balance():
    _, b = call("GET", "/billing/balance")
    return b


def gpu_price(gpu_id, cloud):
    """Return (price_usd_per_hour or None, the catalogue entry) for the GPU in this cloud."""
    _, j = call("GET", "/catalog/gpus")
    items = j.get("gpus", j.get("items", j if isinstance(j, list) else []))
    ent = next((g for g in items if g.get("id") == gpu_id or g.get("name") == gpu_id), None)
    if not ent:
        return None, None
    cands = []

    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}")
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            cands.append((path.lower(), float(o)))
    walk(ent)
    want = "community" if cloud == "COMMUNITY" else "secure"
    pr = [v for p, v in cands if ("price" in p or "cost" in p) and want in p and "spot" not in p and "interrupt" not in p and v > 0]
    if not pr:
        pr = [v for p, v in cands if ("price" in p or "cost" in p) and "spot" not in p and "interrupt" not in p and v > 0]
    return (min(pr) if pr else None), ent


def fetch(url, path=None, timeout=60):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ns-studio-bench/1"}), timeout=timeout) as r:
            data = r.read()
    except Exception:
        return None
    if path:
        open(path, "wb").write(data)
    return data


def preflight(a, fail):
    """Every check that can be made without creating anything. fail(msg) records a failure."""
    print("== preflight (no resources are created) ==")
    try:
        b = balance()
        print(f"billing: mode {b.get('billingMode')}, balance ${float(b.get('balanceAmount', 0)):.2f}  [billing:read OK]")
        if b.get("billingMode") != "PREPAID":
            fail("account is not PREPAID: no hard cap on total loss")
        if float(b.get("balanceAmount", 0)) > a.max_balance:
            fail(f"balance ${b.get('balanceAmount')} above the expected maximum ${a.max_balance:.2f}")
    except ApiError as e:
        fail(f"balance: {e}")
    try:
        _, lim = call("GET", "/account/limits")
        sr = lim.get("spendRate", {})
        print(f"account spend-rate limit: {sr.get('limit')} $/h, current {sr.get('current')} $/h  [account:read OK]")
        if sr.get("current") and float(sr["current"]) > 0.05:
            fail(f"something is already billing on this account ({sr['current']} $/h): resolve it first")
        if sr.get("limit") is not None and float(sr["limit"]) < a.max_hourly:
            print(f"note: account spend-rate limit {sr['limit']} $/h is below our cap; RunPod may refuse the pod")
    except ApiError as e:
        fail(f"account limits: {e}")
    try:
        price, ent = gpu_price(a.gpu, a.cloud)
        if ent is None:
            fail(f"GPU '{a.gpu}' not in the catalogue")
        else:
            safe = {k: v for k, v in ent.items() if not isinstance(v, (dict, list))}
            print(f"catalogue entry: {json.dumps(safe)[:400]}  [catalog:read OK]")
            print(f"catalogue {a.cloud} price: {price} $/h (cap {a.max_hourly})")
            if price is None:
                print("note: no price in the catalogue entry; the created pod's own price will be checked instead")
            elif price > a.max_hourly:
                fail(f"price {price} $/h above the {a.max_hourly} $/h cap")
    except ApiError as e:
        fail(f"catalogue: {e}")
    try:
        mine = ours()
        print(f"pods: {len(mine)} ns-bench pod(s) exist  [pods:read OK]")
        if [p for p in mine if p.get("status") != "TERMINATED"]:
            fail("a benchmark pod already exists")
    except ApiError as e:
        fail(f"list pods: {e}")
    try:                                              # pods:write without creating anything: delete a pod that does not exist
        code, _ = call("DELETE", "/pods/ns-bench-nonexistent-0000", ok=(204, 404, 400))
        print(f"terminate endpoint reachable (HTTP {code} for a non-existent pod)  [pods:write OK]")
    except ApiError as e:
        fail(f"terminate endpoint: {e} (pods:write missing? termination could not be guaranteed)")
    worst = a.max_hourly * a.max_minutes / 60
    print(f"worst case: {a.max_hourly} $/h x {a.max_minutes} min = ${worst:.2f} (approved ${a.approved_usd:.2f})")
    if a.approved_usd > 0 and worst > a.approved_usd:
        fail(f"worst case ${worst:.2f} exceeds the approved ${a.approved_usd:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reap", action="store_true")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--approved-usd", type=float, default=0.0)
    ap.add_argument("--max-hourly", type=float, default=0.60)
    ap.add_argument("--max-minutes", type=int, default=45)
    ap.add_argument("--max-balance", type=float, default=30.0, help="refuse if the prepaid balance is above this")
    ap.add_argument("--gpu", default="NVIDIA GeForce RTX 4090")
    ap.add_argument("--cloud", default="COMMUNITY", choices=["COMMUNITY", "SECURE"])
    ap.add_argument("--sha"); ap.add_argument("--board"); ap.add_argument("--frames"); ap.add_argument("--args", default="")
    ap.add_argument("--final-frames", default="", help="also render these frames at final quality (1080x1920, 40 samples)")
    ap.add_argument("--repo", default="davidhagan3211-stack/survive-shorts")
    ap.add_argument("--out", default="gpu_out")
    a = ap.parse_args()
    if not KEY:
        raise SystemExit("::error::RUNPOD_API_KEY is not set: the GPU benchmark is not activated")
    if a.reap:
        reap(); return
    fails = []
    preflight(a, fails.append)
    for f in fails:
        print(f"::error::preflight: {f}")
    if fails:
        raise SystemExit("preflight FAILED: nothing was created")
    print("preflight PASSED")
    if a.preflight:
        return
    if a.approved_usd <= 0:
        raise SystemExit("::error::no approved amount: the user must approve the exact cost first")
    os.makedirs(a.out, exist_ok=True)
    bal0 = float(balance().get("balanceAmount", 0))
    token = secrets.token_hex(16)
    url_job = f"https://raw.githubusercontent.com/{a.repo}/{a.sha}/studio/ci/pod_job.sh"
    body = {"name": f"{PREFIX}{os.environ.get('GITHUB_RUN_ID', 'local')}", "image": "nvidia/cuda:12.4.1-runtime-ubuntu22.04",
            "gpu": {"id": a.gpu, "count": 1}, "cloud": a.cloud, "disk": 30, "ports": ["8000/http"],
            "env": {"NS_SHA": a.sha, "NS_REPO": a.repo, "NS_BOARD": a.board, "NS_FRAMES": a.frames, "NS_ARGS": a.args,
                    "NS_FINAL_FRAMES": a.final_frames, "NS_TOKEN": token, "NS_MAXMIN": str(a.max_minutes + 5),
                    "NVIDIA_DRIVER_CAPABILITIES": "all"},
            "entrypoint": ["bash", "-c"], "cmd": [f"curl -fsSL --retry 3 {url_job} -o /pod_job.sh && bash /pod_job.sh"]}
    t_create = time.time(); pid = None; cost_hr = None; result = "unknown"; t_running = t_render = None
    try:
        _, pod = call("POST", "/pods", body)
        pid = pod.get("id")
        if not pid:
            raise SystemExit(f"::error::no pod id in the create response (keys: {sorted(pod)[:12]})")
        cost_hr = pod.get("cost")
        if cost_hr is None:
            _, p2 = call("GET", f"/pods/{pid}"); cost_hr = p2.get("cost")
        print(f"pod {pid} created, {cost_hr} $/h, gpu {a.gpu}, {a.cloud}")
        if cost_hr is None or float(cost_hr) <= 0 or float(cost_hr) > a.max_hourly:                     # control 3
            raise SystemExit(f"::error::pod price {cost_hr} $/h unknown or above the {a.max_hourly} $/h cap: terminating")
        cost_hr = float(cost_hr)
        base = f"https://{pid}-8000.proxy.runpod.net/{token}"
        deadline = t_create + a.max_minutes * 60                                                        # control 5
        last = ""
        while time.time() < deadline:
            time.sleep(15)
            _, st = call("GET", f"/pods/{pid}")
            if st.get("status") == "RUNNING" and t_running is None:
                t_running = time.time(); print(f"RUNNING after {t_running - t_create:.0f} s")
            if st.get("status") in ("EXITED", "ERROR", "TERMINATED"):
                raise SystemExit(f"::error::pod status {st.get('status')}")
            prog = fetch(f"{base}/status.txt", timeout=20)
            if prog:
                txt = prog.decode(errors="replace")
                new = txt[len(last):] if txt.startswith(last) else txt
                for ln in new.strip().splitlines():
                    print("pod:", ln[:200])
                last = txt
                if t_render is None and "rendering" in txt:
                    t_render = time.time()
                if "FAILED" in txt:
                    raise SystemExit("::error::the pod reported a failure (see pod: lines): terminating")
            if fetch(f"{base}/done.json", os.path.join(a.out, "done.json"), timeout=20):
                if not fetch(f"{base}/result.tar.gz", os.path.join(a.out, "result.tar.gz"), timeout=90):
                    raise SystemExit("::error::pod finished but the result could not be downloaded")
                with tarfile.open(os.path.join(a.out, "result.tar.gz")) as tf:
                    tf.extractall(a.out, filter="data")
                os.remove(os.path.join(a.out, "result.tar.gz"))
                result = "ok"; break
        else:
            result = "deadline"
            print(f"::error::deadline of {a.max_minutes} min reached: terminating")
    finally:
        t_end = time.time()
        if pid:
            terminate(pid)                                                                              # control 6
        mins = (t_end - t_create) / 60
        est = (cost_hr or a.max_hourly) * mins / 60
        time.sleep(20)
        try:
            bal1 = float(balance().get("balanceAmount", 0))
        except Exception:
            bal1 = None
        rep = {"pod": pid, "gpu": a.gpu, "cloud": a.cloud, "cost_per_hour": cost_hr, "result": result,
               "startup_to_running_s": round(t_running - t_create) if t_running else None,
               "startup_to_render_s": round(t_render - t_create) if t_render else None,
               "pod_lifetime_min": round(mins, 2), "usd_est": round(est, 3),
               "balance_before": bal0, "balance_after": bal1,
               "usd_by_balance": round(bal0 - bal1, 3) if bal1 is not None else None}
        json.dump(rep, open(os.path.join(a.out, "runpod.json"), "w"), indent=1)
        print(json.dumps(rep, indent=1))
    reap()
    if result != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
