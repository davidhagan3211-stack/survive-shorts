"""Summarise a channel-2 GPU artwork benchmark (output of runpod_art.py) into report.md + compare.jpg.
python3 channel2/gpu/art_report.py gpu_art
Per GPU: pod start-up, first image (includes the ~16 GB model download), steady per-image time (sampling, VAE decode,
model load), $/image, and the cost of a batch of 20 / 50 / 100 images including start-up and model loading.
compare.jpg puts the approved CPU sheet image next to each GPU's image of the same job (same seed/prompt/references)."""
import json, pathlib, re, statistics, sys

root = pathlib.Path(sys.argv[1])
sheet = pathlib.Path("channel2/character/sheet")
rows, md = [], ["# Channel-2 GPU artwork benchmark (FLUX.2 klein 4B, stable-diffusion.cpp CUDA)", ""]
summ = json.loads((root / "summary.json").read_text()) if (root / "summary.json").exists() else {}
if summ:
    md += [f"Approved ${summ.get('approved_usd')}; spent by balance: ${summ.get('usd_by_balance')} "
           f"(before ${summ.get('balance_before')}, after ${summ.get('balance_after')}).", ""]
md += ["| GPU | $/h | result | start-up to running | first image (sd-cli only) | per image (median) | sampling | VAE decode | model load | usable / made (consistency vs CPU sheet) | real cost of this GPU run | real $ per usable image | 20 images | 50 images | 100 images |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
ranking = []


def psnr(a, b):
    """Visual consistency with the approved CPU image of the same job: PSNR at 256 px (same seed/prompt/refs)."""
    try:
        from PIL import Image
        import math
        A = Image.open(a).convert("RGB").resize((256, 384)); B = Image.open(b).convert("RGB").resize((256, 384))
        pa, pb = A.tobytes(), B.tobytes()
        mse = sum((x - y) ** 2 for x, y in zip(pa, pb)) / len(pa)
        return 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)
    except Exception:
        return None


USABLE_DB = 15.0   # gross drift only; GPU vs CPU numerics move details (expressions score 16-19 dB and look identical).
                   # The final usable verdict is the visual review recorded in the results README.


def num(pat, txt):
    v = [float(x) for x in re.findall(pat, txt)]
    return sum(v) if v else None


for d in sorted(p for p in root.iterdir() if p.is_dir()):
    rp = d / "runpod.json"
    if not rp.exists():
        continue
    r = json.loads(rp.read_text()); gpu = r["gpu"]; price = r.get("cost_per_hour") or 0
    jobs = []
    status = (d / "status.txt").read_text() if (d / "status.txt").exists() else ""
    order = re.findall(r"\+\d+s (\S+) rc=", status)                         # execution order (first = model download)
    for jid in order:
        j = d / f"{jid}.json"
        if not j.exists():
            continue
        m = json.loads(j.read_text()); log = (d / "logs" / f"{m['id']}.log")
        txt = log.read_text(errors="replace") if log.exists() else ""
        jobs.append({"id": m["id"], "s": m["seconds"], "exit": m["exit"],
                     "smp": num(r"sampling completed, taking ([0-9.]+)s", txt),
                     "vae": num(r"computing vae decode graph completed, taking ([0-9.]+)s", txt),
                     "load": num(r"loading tensors completed, taking ([0-9.]+)s", txt),
                     "db": psnr(sheet / f"{m['id']}.png", d / f"{m['id']}.png") if m["exit"] == 0 else None})
    ok = [j for j in jobs if j["exit"] == 0]
    if not ok:
        md.append(f"| {gpu} | {price} | {r['result']} | {r.get('startup_to_running_s')} | - | - | - | - | - | 0 / 0 | ${r.get('usd_by_balance') or r.get('usd_est') or 0} | - | - | - | - |")
        continue
    first, rest = ok[0], ok[1:] or ok[:1]
    med_all = statistics.mean(j["s"] for j in ok)
    med = statistics.median(j["s"] for j in rest)
    f = lambda k: statistics.median(j[k] for j in rest if j[k] is not None) if any(j[k] is not None for j in rest) else None
    # fixed overhead of a batch = the whole billed pod lifetime minus the image work (start-up, packages, the model
    # download, controller polling and termination); the first image's own seconds exclude its model download
    boot = max(0.0, (r.get("pod_lifetime_min") or 0) * 60 - sum(j["s"] for j in ok))
    cost = lambda n: price * (boot + n * med_all) / 3600
    mins = lambda n: (boot + n * med_all) / 60
    # production batches (no approved CPU image of the same job): every finished image goes to the visual review
    usable = [j for j in ok if (j["db"] is None and not (sheet / f"{j['id']}.png").exists()) or (j["db"] is not None and j["db"] >= USABLE_DB)]
    dbs = sorted(j["db"] for j in ok if j["db"] is not None)
    real = r.get("usd_by_balance") if r.get("usd_by_balance") not in (None, 0) else r.get("usd_est") or 0
    per_usable = real / len(usable) if usable else None
    if per_usable is not None:
        ranking.append((per_usable, gpu))
    md.append(f"| {gpu} | {price:.2f} | {r['result']} | {r.get('startup_to_running_s')} s | {first['s']} s | {med:.1f} s | "
              f"{f('smp') or 0:.1f} s | {f('vae') or 0:.1f} s | {f('load') or 0:.1f} s | "
              f"{len(usable)} / {len(ok)} (PSNR median {statistics.median(dbs) if dbs else 0:.1f} dB) | ${real:.3f} | "
              f"{'$%.4f' % per_usable if per_usable is not None else '-'} | "
              f"${cost(20):.3f} ({mins(20):.0f} min) | ${cost(50):.3f} ({mins(50):.0f} min) | ${cost(100):.3f} ({mins(100):.0f} min) |")
    rows.append((gpu, d, [j["id"] for j in ok]))
if ranking:
    ranking.sort()
    md += ["", f"**Best GPU by real cost per usable image: {ranking[0][1]} (${ranking[0][0]:.4f} per usable image, "
           f"start-up included).** Ranking: " + ", ".join(f"{g} ${c:.4f}" for c, g in ranking)]
md += ["", "Batch cost = $/h x (fixed overhead + N x mean per-image time); fixed overhead = billed pod lifetime minus image work (start-up, packages, model download, polling, termination). Per-image time includes reloading "
       "the models for every image (sd-cli); a resident server (sd-server) would remove most of 'model load'.",
       "Reference: the free CPU runners took 3,521-9,130 s per image (run 47505266628)."]
(root / "report.md").write_text("\n".join(md) + "\n")
print("\n".join(md))

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit(0)
if rows:
    ids = [i for i in ("v_front", "v_side", "portrait", "x_fear", "x_happiness", "p_run", "p_crouch") if all(i in r[2] for r in rows)]
    W, H = 300, 450
    cols = 1 + len(rows)
    S = Image.new("RGB", (W * cols, H * max(1, len(ids)) + 24), "white")
    dr = ImageDraw.Draw(S)
    for c, name in enumerate(["CPU (approved sheet)"] + [r[0] for r in rows]):
        dr.text((c * W + 6, 6), name, fill="black")
    for y, i in enumerate(ids):
        srcs = [sheet / f"{i}.png"] + [r[1] / f"{i}.png" for r in rows]
        for c, p in enumerate(srcs):
            if p.exists():
                im = Image.open(p).convert("RGB"); im.thumbnail((W, H)); S.paste(im, (c * W, 24 + y * H))
    S.save(root / "compare.jpg", quality=88)
    # production batches: a contact sheet of every new image (labelled), for the visual review
    imgs = [(i, r[1] / f"{i}.png") for r in rows for i in r[2] if not (sheet / f"{i}.png").exists()]
    if imgs:
        G = Image.new("RGB", (W * min(4, len(imgs)), (H + 20) * ((len(imgs) + 3) // 4)), "white")
        g = ImageDraw.Draw(G)
        for k, (i, pth) in enumerate(imgs):
            x, y = (k % 4) * W, (k // 4) * (H + 20)
            if pth.exists():
                im = Image.open(pth).convert("RGB"); im.thumbnail((W, H)); G.paste(im, (x, y + 20))
            g.text((x + 6, y + 4), i, fill="black")
        G.save(root / "gallery.jpg", quality=88)
