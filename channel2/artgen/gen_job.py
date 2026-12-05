"""Run one Phase A job with stable-diffusion.cpp: python3 gen_job.py JOBS.json JOB_ID SD_BIN MODELDIR OUTDIR"""
import json, subprocess, sys, time, pathlib
jobs_file, job_id, sd, md, out = sys.argv[1:6]
d = json.load(open(jobs_file))
job = next(j for j in d["jobs"] if j["id"] == job_id)
fill = dict(d["chars"], style=d["style"])
prompt = job["p"].format(**fill)
outp = pathlib.Path(out); outp.mkdir(parents=True, exist_ok=True)
cmd = [sd, "--diffusion-model", f"{md}/flux1-schnell-q8_0.gguf", "--vae", f"{md}/ae.safetensors",
       "--clip_l", f"{md}/clip_l.safetensors", "--t5xxl", f"{md}/t5xxl_fp16.safetensors",
       "-p", prompt, "--cfg-scale", "1.0", "--sampling-method", "euler", "--steps", "4",
       "-W", str(job["w"]), "-H", str(job["h"]), "-s", str(job["seed"]), "--vae-tiling",
       "-t", "4", "-o", str(outp / f"{job_id}.png")]
t = time.time()
r = subprocess.run(cmd)
meta = {"id": job_id, "prompt": prompt, "seed": job["seed"], "w": job["w"], "h": job["h"],
        "model": "FLUX.1-schnell q8_0 (stable-diffusion.cpp, CPU)", "steps": 4,
        "seconds": round(time.time() - t), "exit": r.returncode}
(outp / f"{job_id}.json").write_text(json.dumps(meta, indent=1))
print(json.dumps(meta)); sys.exit(r.returncode)
