#!/bin/bash
# Runs INSIDE a RunPod GPU pod for the render benchmark (2026-12-04, 2026-12-05). Started by studio/ci/runpod_bench.py.
# Env: NS_REPO NS_SHA NS_BOARD NS_FRAMES NS_ARGS NS_FINAL_FRAMES NS_TOKEN NS_MAXMIN (+ RunPod's RUNPOD_POD_ID / RUNPOD_API_KEY).
# Serves progress and results on port 8000 ONLY under /<random token>/ (no listing); holds no secrets of ours.
# Aborts (status FAILED -> the controller terminates the pod) if Blender does not render on the GPU.
set -u
SRV=/srv/$NS_TOKEN; mkdir -p "$SRV"
st() { echo "$(date -u +%T) $*" >> "$SRV/status.txt"; }
# watchdog: whatever happens, the pod removes itself after NS_MAXMIN minutes (best effort: RunPod's pod-scoped key)
( sleep $(( NS_MAXMIN * 60 )); curl -s -X DELETE -H "Authorization: Bearer ${RUNPOD_API_KEY:-}" \
    "https://api.runpod.io/v2/pods/${RUNPOD_POD_ID:-none}" >/dev/null ) &
st "pod up; installing packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq python3 python3-pip curl xz-utils git libgl1 libegl1 libxi6 libxxf86vm1 \
  libxfixes3 libxrender1 libxkbcommon0 libsm6 >/dev/null || { st "FAILED apt"; exit 1; }
cat > /srv/serve.py <<'PY'
import http.server, os, sys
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
pip3 install -q pillow numpy scipy 2>/dev/null || pip3 install -q --break-system-packages pillow numpy scipy || { st "FAILED pip"; exit 1; }
st "downloading Blender 4.5.17"
curl -fsSL --retry 3 -o /tmp/b.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz \
  && tar -xJf /tmp/b.tar.xz -C /opt && export BLENDER_BIN=/opt/blender-4.5.17-linux-x64/blender || { st "FAILED blender"; exit 1; }
rm -f /tmp/b.tar.xz
st "fetching repo $NS_SHA"
git clone -q "https://github.com/$NS_REPO.git" /work && cd /work && git checkout -q "$NS_SHA" || { st "FAILED git"; exit 1; }
st "gpu: $(nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader | head -1)"
# GPU utilisation sampled every 2 s while rendering: proof the GPU (not the CPU) is doing the work
( while true; do nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | head -1; sleep 2; done ) > /work/gpu_util.csv &
UTIL=$!
check_gpu() {   # $1 = render log: must show Blender selecting the GPU, else abort (a CPU fallback measures nothing)
  if grep -q "^PERF device" "$1"; then st "$(grep -m1 '^PERF device' "$1")"; else st "FAILED Blender did not use the GPU: $(grep -m1 -E '^WARN' "$1")"; exit 1; fi
}
st "rendering preview $NS_FRAMES"
bash studio/ci/bench.sh "$NS_BOARD" "$NS_FRAMES" /work/out gpu "$NS_ARGS --device OPTIX"; RC=$?
check_gpu /work/out/render.log
st "preview done rc=$RC: $(python3 -c "import json;j=json.load(open('/work/out/bench.json'));print(j['n'],'frames',j['mean_s'],'s/frame')")"
if [ -n "${NS_FINAL_FRAMES:-}" ] && [ $RC = 0 ]; then
  st "rendering final quality $NS_FINAL_FRAMES"
  bash studio/ci/bench.sh "$NS_BOARD" "$NS_FINAL_FRAMES" /work/out/final gpu "--device OPTIX"; RC2=$?
  check_gpu /work/out/final/render.log
  st "final done rc=$RC2: $(python3 -c "import json;j=json.load(open('/work/out/final/bench.json'));print(j['n'],'frames',j['mean_s'],'s/frame')")"
  RC=$(( RC || RC2 ))
fi
kill $UTIL 2>/dev/null; cp /work/gpu_util.csv /work/out/
python3 - <<'PY' >> "$SRV/status.txt"
v = [int(l.split(",")[0]) for l in open("/work/gpu_util.csv") if l.strip() and l.split(",")[0].strip().isdigit()]
print(f"gpu utilisation while rendering: mean {sum(v)/max(1,len(v)):.0f}%, peak {max(v or [0])}% over {len(v)} samples")
PY
tar -czf "$SRV/result.tar.gz" -C /work/out . && echo "{\"rc\": $RC}" > "$SRV/done.json"
st "done"
sleep infinity      # the controller downloads the result, then terminates the pod
