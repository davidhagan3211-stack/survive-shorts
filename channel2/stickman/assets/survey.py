"""Read-only survey of FREE, legally usable 3D asset sources for the hybrid look (owner 2026-12-15: "Investigate
existing legally usable free 3D assets ... Verify licensing, security, compatibility and rendering performance").
Nothing is downloaded into the repo; only metadata (licence, format, polygon count, size). Writes survey.json."""
import json, subprocess, urllib.parse

def get(url):
    r = subprocess.run(["curl", "-sL", "--max-time", "40", "-A", "minute-mayhem-survey/1.0", url], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"_error": r.stdout[:200] or r.stderr[:200]}

out = {}
# 1. Poly Haven (CC0, curated, photoreal): models, HDRIs (night skies), textures (asphalt, snow, brick)
ph = get("https://api.polyhaven.com/assets?type=models")
cats = {}
for k, v in (ph.items() if isinstance(ph, dict) else []):
    for c in v.get("categories", []):
        cats[c] = cats.get(c, 0) + 1
want = ("vehicle", "car", "truck", "street", "lamp", "bench", "sign", "fence", "tree", "house", "building", "bin", "mailbox", "hydrant", "phone", "bed")
hits = {k: {"name": v.get("name"), "cats": v.get("categories"), "polycount": v.get("polycount")} for k, v in ph.items()
        if isinstance(v, dict) and any(w in " ".join(v.get("categories", []) + v.get("tags", [])).lower() for w in want)} if isinstance(ph, dict) and "_error" not in ph else {}
hd = get("https://api.polyhaven.com/assets?type=hdris")
tx = get("https://api.polyhaven.com/assets?type=textures")
out["polyhaven"] = {"licence": "CC0 (polyhaven.com/license)", "models": len(ph) if isinstance(ph, dict) else ph, "model_categories": cats,
                    "relevant_models": hits, "hdris": len(hd) if isinstance(hd, dict) else hd,
                    "night_hdris": [k for k, v in (hd.items() if isinstance(hd, dict) else []) if "night" in " ".join(v.get("categories", []) + v.get("tags", [])).lower()][:30],
                    "textures": len(tx) if isinstance(tx, dict) else tx,
                    "relevant_textures": [k for k, v in (tx.items() if isinstance(tx, dict) else []) if any(w in " ".join(v.get("categories", []) + v.get("tags", [])).lower() for w in ("asphalt", "road", "snow", "brick", "siding", "roof", "plaster", "wood"))][:60]}
if hits:   # one file listing, to confirm the glTF format and sizes
    k = next(iter(hits)); f = get(f"https://api.polyhaven.com/files/{k}")
    out["polyhaven"]["example_files"] = {k: {fmt: list(v.keys()) for fmt, v in f.items()} if isinstance(f, dict) else f}

# 2. Sketchfab (per-model licences; search is public; DOWNLOAD needs a free account token)
sk = {}
for q in ("snow plow truck", "snowplow", "city bus", "ambulance", "pickup truck", "suburban house", "street lamp", "truck interior dashboard", "robot vacuum", "office desk"):
    d = get("https://api.sketchfab.com/v3/search?type=models&downloadable=true&count=24&sort_by=-likeCount&q=" + urllib.parse.quote(q))
    rows = d.get("results", []) if isinstance(d, dict) else []
    sk[q] = [{"name": r.get("name"), "license": (r.get("license") or {}).get("label") if isinstance(r.get("license"), dict) else r.get("license"),
              "faces": r.get("faceCount"), "vertices": r.get("vertexCount"), "animated": r.get("isAgeRestricted") is False and r.get("animationCount"),
              "likes": r.get("likeCount"), "url": r.get("viewerUrl"), "user": (r.get("user") or {}).get("username")} for r in rows]
out["sketchfab"] = {"note": "licence per model; CC BY / CC0 usable with credit, NC/ND/SA not; download API needs a (free) account token",
                    "results": sk, "licence_counts": {q: {} for q in sk}}
for q, rows in sk.items():
    for r in rows:
        out["sketchfab"]["licence_counts"][q][str(r["license"])] = out["sketchfab"]["licence_counts"][q].get(str(r["license"]), 0) + 1

# 3. ambientCG (CC0 PBR materials)
ac = get("https://ambientcg.com/api/v2/full_json?type=Material&limit=200&q=" + urllib.parse.quote("asphalt snow brick roof"))
out["ambientcg"] = {"licence": "CC0", "found": len(ac.get("foundAssets", [])) if isinstance(ac, dict) else ac,
                    "examples": [a.get("assetId") for a in (ac.get("foundAssets", []) if isinstance(ac, dict) else [])][:40]}
json.dump(out, open("survey.json", "w"), indent=1)
print(json.dumps({k: {kk: (vv if not isinstance(vv, (dict, list)) else len(vv)) for kk, vv in v.items()} for k, v in out.items()}, indent=1))
