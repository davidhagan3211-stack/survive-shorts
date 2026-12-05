"""Run one art job with stable-diffusion.cpp on a CPU runner.
python3 gen_job.py JOBS.json JOB_ID SD_BIN MODELDIR OUTDIR
Job keys: id, p (prompt with {style}/{char keys}), w, h, seed, model ("flux1" default | "klein4b"),
refs (list of repo paths: reference images for identity/pose conditioning, klein4b only), steps.
Env C2_DEVICE=gpu (RunPod pod with a CUDA build of sd.cpp): keep every model in VRAM (no --offload-to-cpu) and
decode the VAE in one piece (no --vae-tiling). Unset = the CPU runner behaviour, unchanged."""
import json, subprocess, sys, time, pathlib, urllib.request, os

HF = "https://huggingface.co"

def fetch(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    for i in range(5):
        r = subprocess.run(["curl", "-fL", "--retry", "5", "--retry-delay", "10", "-o", str(dest), url])
        if r.returncode == 0:
            return
        time.sleep(15)
    raise SystemExit(f"download failed: {url}")

def hf_files(repo):
    with urllib.request.urlopen(f"{HF}/api/models/{repo}") as r:
        d = json.load(r)
    print(f"{repo}: licence={d.get('cardData', {}).get('license')}  gated={d.get('gated')}")
    return [s["rfilename"] for s in d.get("siblings", [])]

def models(kind, md):
    md = pathlib.Path(md); md.mkdir(parents=True, exist_ok=True)
    if kind == "flux1":
        fetch(f"{HF}/leejet/FLUX.1-schnell-gguf/resolve/main/flux1-schnell-q8_0.gguf", md / "flux1-schnell-q8_0.gguf")
        fetch(f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors", md / "clip_l.safetensors")
        fetch(f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp16.safetensors", md / "t5xxl_fp16.safetensors")
        fetch(f"{HF}/Comfy-Org/Lumina_Image_2.0_Repackaged/resolve/main/split_files/vae/ae.safetensors", md / "ae.safetensors")
        return ["--diffusion-model", f"{md}/flux1-schnell-q8_0.gguf", "--vae", f"{md}/ae.safetensors",
                "--clip_l", f"{md}/clip_l.safetensors", "--t5xxl", f"{md}/t5xxl_fp16.safetensors"]
    if kind == "klein4b":
        hf_files("black-forest-labs/FLUX.2-klein-4B")          # prints the official licence into the log
        repo = "Comfy-Org/flux2-klein-4B"
        files = hf_files(repo)
        pick = lambda part, ext: next(f for f in files if f"/{part}/" in f and f.endswith(ext))
        dm, te, vae = pick("diffusion_models", ".safetensors"), pick("text_encoders", ".safetensors"), pick("vae", ".safetensors")
        print("klein files:", dm, te, vae)
        for f in (dm, te, vae):
            fetch(f"{HF}/{repo}/resolve/main/{f}", md / pathlib.Path(f).name)
        n = lambda f: f"{md}/{pathlib.Path(f).name}"
        return ["--diffusion-model", n(dm), "--vae", n(vae), "--llm", n(te), "--offload-to-cpu"]
    raise SystemExit(f"unknown model {kind}")

GPU = os.environ.get("C2_DEVICE", "") == "gpu"
jobs_file, job_id, sd, md, out = sys.argv[1:6]
d = json.load(open(jobs_file))
job = next(j for j in d["jobs"] if j["id"] == job_id)
kind = job.get("model", d.get("model", "flux1"))
fill = dict(d["chars"], style=d["style"])
prompt = job["p"].format(**fill)
outp = pathlib.Path(out); outp.mkdir(parents=True, exist_ok=True)
cmd = [sd] + models(kind, md) + ["-p", prompt, "--cfg-scale", "1.0", "--sampling-method", "euler",
       "--steps", str(job.get("steps", 4)), "-W", str(job["w"]), "-H", str(job["h"]), "-s", str(job["seed"]),
       "-t", str(os.cpu_count() or 4), "-o", str(outp / f"{job_id}.png"), "-v"]
if GPU:
    cmd = [c for c in cmd if c != "--offload-to-cpu"]
else:
    cmd += ["--vae-tiling"]
for r in job.get("refs", []):
    cmd += ["-r", r]
t = time.time()
r = subprocess.run(cmd)
meta = {"id": job_id, "prompt": prompt, "seed": job["seed"], "w": job["w"], "h": job["h"], "model": kind,
        "refs": job.get("refs", []), "steps": job.get("steps", 4), "seconds": round(time.time() - t), "exit": r.returncode}
(outp / f"{job_id}.json").write_text(json.dumps(meta, indent=1))
print(json.dumps(meta)); sys.exit(r.returncode)
