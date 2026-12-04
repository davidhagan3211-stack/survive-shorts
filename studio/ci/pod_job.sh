#!/bin/bash
# Runs INSIDE a RunPod GPU pod for the render benchmark (2026-12-04). Started by studio/ci/runpod_bench.py.
# Env: NS_REPO NS_SHA NS_BOARD NS_FRAMES NS_ARGS NS_TOKEN NS_MAXMIN (+ RunPod's own RUNPOD_POD_ID / RUNPOD_API_KEY).
# Serves progress and the result on port 8000 under a random token path; holds no secrets of ours.
set -u
SRV=/srv/$NS_TOKEN; mkdir -p "$SRV"
st() { echo "$(date -u +%T) $*" >> "$SRV/status.txt"; }
cd /srv && (python3 -m http.server 8000 >/dev/null 2>&1 || true) &
# watchdog: whatever happens, the pod removes itself after NS_MAXMIN minutes (best effort: pod-scoped key)
( sleep $(( NS_MAXMIN * 60 )); curl -s -X DELETE -H "Authorization: Bearer ${RUNPOD_API_KEY:-}" \
    "https://api.runpod.io/v2/pods/${RUNPOD_POD_ID:-none}" ) &
st "installing packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq python3 python3-pip curl xz-utils git libgl1 libegl1 libxi6 libxxf86vm1 \
  libxfixes3 libxrender1 libxkbcommon0 libsm6 xvfb >/dev/null || { st "FAILED apt"; exit 1; }
cd /srv && (python3 -m http.server 8000 >/dev/null 2>&1 &)     # (again, now that python3 surely exists)
pip3 install -q pillow numpy scipy || { st "FAILED pip"; exit 1; }
st "downloading Blender 4.5.17"
curl -fsSL --retry 3 -o /tmp/b.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz \
  && tar -xJf /tmp/b.tar.xz -C /opt && export BLENDER_BIN=/opt/blender-4.5.17-linux-x64/blender || { st "FAILED blender"; exit 1; }
st "fetching repo $NS_SHA"
git clone -q "https://github.com/$NS_REPO.git" /work && cd /work && git checkout -q "$NS_SHA" || { st "FAILED git"; exit 1; }
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader >> "$SRV/status.txt"
st "rendering $NS_FRAMES"
bash studio/ci/bench.sh "$NS_BOARD" "$NS_FRAMES" /work/gpu_out gpu "$NS_ARGS --device OPTIX"
RC=$?
st "render exit $RC"
tar -czf "$SRV/result.tar.gz" -C /work/gpu_out . && echo "{\"rc\": $RC}" > "$SRV/done.json"
st "done"
sleep infinity      # the controller downloads the result, then terminates the pod
