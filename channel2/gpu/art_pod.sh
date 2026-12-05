#!/bin/bash
# Runs INSIDE a RunPod GPU pod for the channel-2 artwork benchmark (2026-12-05). Started by channel2/gpu/runpod_art.py.
# Image: the official stable-diffusion.cpp CUDA build, pinned by digest (same engine as our CPU sheet, now on CUDA).
# Env: NS_REPO NS_SHA NS_JOBS (job file) NS_IDS (comma list, blank = all) NS_TOKEN NS_MAXMIN (+ RunPod's pod vars).
# Optional: NS_RUNNER (default channel2/artgen/gen_job.py; Phase B: channel2/phaseB/anim_job.py) and NS_KEY (the
# list in the job file: "jobs" by default, "clips" for Phase B).
# Serves progress/results on port 8000 ONLY under /<random token>/ (no listing). Holds no secrets of ours.
# Aborts (status FAILED -> the controller terminates the pod) if sd.cpp does not run on the GPU.
set -u
T0=$(date +%s)
SRV=/srv/$NS_TOKEN; mkdir -p "$SRV" /work/out/logs
st() { echo "$(date -u +%T) +$(( $(date +%s) - T0 ))s $*" >> "$SRV/status.txt"; }
# watchdog: whatever happens, the pod deletes itself after NS_MAXMIN minutes (RunPod's pod-scoped key, best effort)
( sleep $(( NS_MAXMIN * 60 )); curl -s -X DELETE -H "Authorization: Bearer ${RUNPOD_API_KEY:-}" \
    "https://api.runpod.io/v2/pods/${RUNPOD_POD_ID:-none}" >/dev/null ) &
cat > /srv/serve.py <<'PY'
import http.server, os
TOK = "/" + os.environ["NS_TOKEN"] + "/"
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory="/srv", **k)
    def log_message(s, *a): pass
    def list_directory(s, p): s.send_error(404); return None
    def do_GET(s):
        if not s.path.startswith(TOK) or ".." in s.path: return s.send_error(404)
        return super().do_GET()
http.server.ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
PY
python3 /srv/serve.py &
st "pod up (packages installed)"
git clone -q "https://github.com/$NS_REPO.git" /work/repo && cd /work/repo && git checkout -q "$NS_SHA" || { st "FAILED git"; exit 1; }
SD=/sd.cpp/bin/sd-cli; [ -x "$SD" ] || SD=/sd-cli
st "gpu: $(nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader | head -1)"
st "sd.cpp: $($SD --version 2>&1 | head -1)"
st "host: $(nproc) vCPU, RAM $(free -g | awk '/^Mem:/{print $2" GB total, "$7" GB available"}'), disk $(df -h /work | awk 'NR==2{print $4" free"}')"
( while true; do nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | head -1; sleep 2; done ) > /work/out/gpu_util.csv &
UTIL=$!
IDS=$(python3 -c "
import json,os; d=json.load(open(os.environ['NS_JOBS'])); want=[x for x in os.environ.get('NS_IDS','').split(',') if x]
print(' '.join(j['id'] for j in d[os.environ.get('NS_KEY') or 'jobs'] if not want or j['id'] in want))")
st "jobs: $IDS"
FIRST=1
for id in $IDS; do
  t=$(date +%s)
  C2_DEVICE=gpu python3 "${NS_RUNNER:-channel2/artgen/gen_job.py}" "$NS_JOBS" "$id" "$SD" /models /work/out > "/work/out/logs/$id.log" 2>&1; rc=$?
  if [ $FIRST = 1 ]; then
    FIRST=0
    # the first job also downloads the models; a CPU fallback would waste money and measure nothing
    grep -qE "CUDA0|found [1-9] CUDA device" "/work/out/logs/$id.log" || { st "FAILED sd.cpp did not use the GPU: $(grep -m1 -iE 'backend|device' /work/out/logs/$id.log)"; exit 1; }
  fi
  smp=$(grep -oE "sampling completed, taking [0-9.]+" "/work/out/logs/$id.log" | grep -oE "[0-9.]+$" | tail -1)
  st "$id rc=$rc total=$(( $(date +%s) - t ))s sampling=${smp:-?}s"
  [ $rc = 0 ] || { tail -5 "/work/out/logs/$id.log" >> "$SRV/status.txt"; st "FAILED job $id"; exit 1; }
  # checkpoint: everything finished so far, so a deadline never throws away paid work
  cp "$SRV/status.txt" /work/out/status.txt; tar -czf "$SRV/partial.tmp" -C /work/out . && mv "$SRV/partial.tmp" "$SRV/partial.tar.gz"
done
kill $UTIL 2>/dev/null
python3 - <<'PY' >> "$SRV/status.txt"
v = [int(l.split(",")[0]) for l in open("/work/out/gpu_util.csv") if l.strip() and l.split(",")[0].strip().isdigit()]
print(f"gpu utilisation: mean {sum(v)/max(1,len(v)):.0f}%, peak {max(v or [0])}% over {len(v)} samples")
PY
cp "$SRV/status.txt" /work/out/status.txt
tar -czf "$SRV/result.tar.gz" -C /work/out . && echo '{"rc": 0}' > "$SRV/done.json"
st "done"
sleep infinity      # the controller downloads the result, then terminates the pod
