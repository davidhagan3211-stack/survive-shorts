"""Phase B: one image-to-video clip with Wan 2.2 I2V A14B (stable-diffusion.cpp, CUDA) + lightx2v 4-step LoRAs.
python3 anim_job.py SHOTS.json CLIP_ID SD_BIN MODELDIR OUTDIR        (run inside the GPU pod)
python3 anim_job.py --resolve                                        (list + licence-check the model files; free)
Clip keys (shots.json "clips"): id, start (image), end (optional image: first/last-frame conditioning), prompt,
seed, frames (49 = 3 s at 16 fps), w, h. Defaults: "defaults" block. Output: OUTDIR/<id>.avi + <id>.json."""
import json, os, pathlib, subprocess, sys, time, urllib.request

HF = "https://huggingface.co"
REPOS = {   # all Apache-2.0 (checked on the cards by --resolve; the run refuses any other licence)
    "wan": "QuantStack/Wan2.2-I2V-A14B-GGUF",          # GGUF of Wan-AI/Wan2.2-I2V-A14B (Apache-2.0)
    "te": "city96/umt5-xxl-encoder-gguf",               # GGUF of google/umt5-xxl (Apache-2.0)
    "vae": "Comfy-Org/Wan_2.1_ComfyUI_repackaged",      # wan_2.1_vae (Apache-2.0)
    "lora": "lightx2v/Wan2.2-Distill-Loras",            # 4-step distillation LoRAs (Apache-2.0)
}
OK_LIC = {"apache-2.0"}
BASE_LIC = {"wan": "Wan-AI/Wan2.2-I2V-A14B", "te": "google/umt5-xxl"}


def info(repo):
    with urllib.request.urlopen(f"{HF}/api/models/{repo}", timeout=60) as r:
        return json.load(r)


def licence(repo):
    return str((info(repo).get("cardData") or {}).get("license", "")).lower()


def resolve():
    files = {k: [s["rfilename"] for s in info(r).get("siblings", [])] for k, r in REPOS.items()}
    one = lambda k, *must: sorted(f for f in files[k] if all(m.lower() in f.lower() for m in must))
    pick = {
        "high": one("wan", "highnoise", "q8_0", ".gguf"),
        "low": one("wan", "lownoise", "q8_0", ".gguf"),
        "te": one("te", "q8_0", ".gguf"),
        "vae": one("vae", "wan_2.1_vae", ".safetensors"),
        "lora_high": one("lora", "i2v", "high", "4step", ".safetensors"),
        "lora_low": one("lora", "i2v", "low", "4step", ".safetensors"),
    }
    repo_of = {"high": "wan", "low": "wan", "te": "te", "vae": "vae", "lora_high": "lora", "lora_low": "lora"}
    out = {}
    for k, v in pick.items():
        if not v:
            raise SystemExit(f"no file for {k} in {REPOS[repo_of[k]]}: {files[repo_of[k]][:40]}")
        out[k] = (REPOS[repo_of[k]], v[0])
        if len(v) > 1:
            print(f"note: {k}: {len(v)} candidates, using {v[0]} (others: {v[1:4]})")
    for k, r in list(REPOS.items()) + [(f"{k} base", b) for k, b in BASE_LIC.items()]:
        lic = licence(r)
        print(f"{r}: licence={lic or '?'}")
        if lic and lic not in OK_LIC:
            raise SystemExit(f"licence of {r} is {lic}: not cleared for commercial use")
    for k, (r, f) in out.items():
        print(f"{k}: {r}/{f}")
    return out


def fetch(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    for _ in range(5):
        if subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-delay", "10", "-o", str(dest), url]).returncode == 0:
            return
        time.sleep(15)
    raise SystemExit(f"download failed: {url}")


def main():
    if sys.argv[1:] == ["--resolve"]:
        resolve(); return
    shots, cid, sd, md, out = sys.argv[1:6]
    md, out = pathlib.Path(md), pathlib.Path(out); md.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    cache = md / "resolved.json"
    if cache.exists():
        res = json.loads(cache.read_text())
    else:
        res = {k: list(v) for k, v in resolve().items()}
        t = time.time()
        (md / "loras").mkdir(exist_ok=True)
        for k, (r, f) in res.items():
            fetch(f"{HF}/{r}/resolve/main/{f}", (md / "loras" if k.startswith("lora") else md) / pathlib.Path(f).name)
        print(f"models downloaded in {time.time() - t:.0f} s")
        cache.write_text(json.dumps(res))
    n = lambda k: str(md / pathlib.Path(res[k][1]).name)
    stem = lambda k: pathlib.Path(res[k][1]).stem
    d = json.load(open(shots)); c = dict(d.get("defaults", {}), **next(x for x in d["clips"] if x["id"] == cid))
    prompt = c["prompt"] + f"<lora:{stem('lora_low')}:1><lora:|high_noise|{stem('lora_high')}:1>"
    cmd = [sd, "-M", "vid_gen", "--diffusion-model", n("low"), "--high-noise-diffusion-model", n("high"),
           "--vae", n("vae"), "--t5xxl", n("te"), "--lora-model-dir", str(md / "loras"),
           "-p", prompt, "-i", c["start"], "--cfg-scale", "1.0", "--sampling-method", "euler",
           "--steps", str(c.get("low_steps", 2)), "--high-noise-steps", str(c.get("high_steps", 2)),
           "--flow-shift", str(c.get("flow_shift", 5.0)), "-W", str(c["w"]), "-H", str(c["h"]),
           "--video-frames", str(c["frames"]), "--fps", "16", "-s", str(c["seed"]),
           "--flash-attn", "on", "-o", str(out / f"{cid}.avi"), "-v"]
    if c.get("end"):
        cmd += ["--end-img", c["end"]]
    if c.get("offload", True):
        cmd += ["--offload-to-cpu", "--mmap"]   # weights stream from the mapped files: no 45 GB of RAM needed
    t = time.time(); r = subprocess.run(cmd)
    meta = {k: c.get(k) for k in ("id", "start", "end", "prompt", "seed", "frames", "w", "h")}
    meta.update(seconds=round(time.time() - t), exit=r.returncode, models={k: v[1] for k, v in res.items()})
    (out / f"{cid}.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta)); sys.exit(r.returncode)


if __name__ == "__main__":
    main()
