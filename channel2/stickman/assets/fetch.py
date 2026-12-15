"""Permanent reusable 3D asset library (Minute Mayhem, owner 2026-12-15). Runs in GitHub Actions (the dev container
cannot reach the asset sites). Every asset is recorded in catalog.json with category, tags, source URL, author,
licence (read from the source), commercial use, attribution, file list and size. Only CC0 / CC BY (commercial use
allowed) are accepted; NC / ND / SA / "editorial" are refused. Formats: glTF/GLB models, JPG/PNG PBR textures,
HDR environment maps (data files only: no scripts, no .blend).

    python3 fetch.py survey              probe every source (licence pages, counts, styles) -> sources.json
    python3 fetch.py polyhaven           fetch the curated Poly Haven set (HDRIs, PBR textures, props)
    python3 fetch.py ambientcg           fetch the curated ambientCG materials
    python3 fetch.py sketchfab           fetch the curated Sketchfab models (needs SKETCHFAB_API_TOKEN)
    python3 fetch.py ph POLYHAVEN_ID [LIB_ID]   fetch ONE Poly Haven asset (model, texture or HDRI; CC0, no key needed)
    python3 fetch.py get LIB_ID CATEGORY SKETCHFAB_UID   fetch ONE Sketchfab model (CC0/CC BY; needs SKETCHFAB_API_TOKEN)
    python3 fetch.py credits ID [ID ...] the attribution lines for a video description

Without SKETCHFAB_API_TOKEN (the GitHub secret is optional) the Sketchfab steps skip cleanly and productions use the
library plus Poly Haven / ambientCG (no key) or build the object from primitives.
"""
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
LIB = HERE / "lib"
CAT = HERE / "catalog.json"
UA = "minute-mayhem-assets/1.0 (GitHub Actions)"
MAX_FILE = 25_000_000


def curl(url, dst=None, headers=(), text=True):
    cmd = ["curl", "-sL", "--fail", "--max-time", "180", "-A", UA] + [x for h in headers for x in ("-H", h)]
    if dst:
        cmd += ["-o", str(dst)]
    r = subprocess.run(cmd + [url], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"curl {r.returncode}: {url[:100]}")
    return r.stdout.decode(errors="ignore") if text else r.stdout


def jget(url, headers=()):
    return json.loads(curl(url, headers=headers))


def catalog():
    return json.loads(CAT.read_text()) if CAT.exists() else {"assets": {}, "sources": {}}


def save(c):
    CAT.write_text(json.dumps(c, indent=1, ensure_ascii=False, sort_keys=True))


def record(c, aid, **kw):
    files = kw.get("files", [])
    kw["bytes"] = sum((LIB / f).stat().st_size for f in files if (LIB / f).exists())
    c["assets"][aid] = kw
    print(f"  + {aid} ({kw['category']}, {kw['licence']}, {kw['bytes'] // 1000} kB)")


# ---------------- survey ----------------
def survey():
    out = {}
    for name, url, pat in [("polyhaven", "https://polyhaven.com/license", r"CC0"),
                           ("ambientcg", "https://docs.ambientcg.com/license/", r"CC0|Creative Commons CC0"),
                           ("quaternius", "https://quaternius.com/", r"CC0|public domain|Public Domain"),
                           ("kenney", "https://kenney.nl/assets", r"CC0|Creative Commons Zero|public domain")]:
        try:
            page = curl(url)
            out[name] = {"url": url, "licence_text_found": bool(re.search(pat, page)), "bytes": len(page)}
        except Exception as e:
            out[name] = {"url": url, "error": str(e)}
    try:   # Kenney pack names (vehicle / city packs) to judge the style
        page = curl("https://kenney.nl/assets/tag:3d")
        out["kenney"]["3d_packs"] = sorted(set(re.findall(r'href="https://kenney\.nl/assets/([a-z0-9-]+)"', page)))[:120]
    except Exception as e:
        out["kenney"]["3d_packs_error"] = str(e)
    try:
        page = curl("https://quaternius.com/")
        out["quaternius"]["packs"] = sorted(set(re.findall(r'packs/([a-z0-9]+)\.html', page)))[:120]
    except Exception as e:
        out["quaternius"]["packs_error"] = str(e)
    try:
        d = jget("https://ambientcg.com/api/v2/full_json?type=Material&limit=50&q=asphalt")
        out["ambientcg"]["asphalt_materials"] = [a["assetId"] for a in d.get("foundAssets", [])]
    except Exception as e:
        out["ambientcg"]["api_error"] = str(e)
    (HERE / "sources.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:6000])


# ---------------- Poly Haven (CC0) ----------------
PH_TEX = {   # library id -> preferred Poly Haven ids (first that exists), category, tags
    "road_asphalt": (["asphalt_02", "asphalt_01", "asphalt_04"], "material/road", ["asphalt", "road", "street"]),
    "road_asphalt_snow": (["asphalt_snow", "snow_02"], "material/road", ["asphalt", "snow", "winter", "road"]),
    "snow_ground": (["snow_02", "snow_03", "snow_field_aerial", "snow_01"], "material/ground", ["snow", "winter", "ground"]),
    "sidewalk_concrete": (["concrete_pavement", "concrete_floor_02", "concrete_tiles"], "material/ground", ["concrete", "pavement", "sidewalk"]),
    "brick_red": (["red_brick_03", "red_brick", "brick_wall_001", "red_bricks_04"], "material/wall", ["brick", "wall", "building"]),
    "wood_siding": (["wood_planks_grey", "weathered_planks", "wood_plank_wall", "wooden_planks"], "material/wall", ["wood", "siding", "house"]),
    "plaster_wall": (["beige_wall_001", "painted_plaster_wall", "plastered_wall"], "material/wall", ["plaster", "wall", "interior"]),
    "roof_shingles": (["roof_tiles_14", "clay_roof_tiles", "roof_tiles", "grey_roof_tiles"], "material/roof", ["roof", "tiles", "house"]),
    "metal_painted": (["metal_plate", "painted_metal_02", "rusty_metal_02"], "material/metal", ["metal", "vehicle", "industrial"]),
    "wood_floor": (["wood_floor", "laminate_floor_02", "wood_floor_deck"], "material/floor", ["wood", "floor", "interior"]),
}
PH_HDRI = {"night_street": ["cobblestone_street_night", "blaubeuren_night", "dikhololo_night"],
           "snow_day": ["snowy_park_01", "snowy_forest_path_01", "winter_evening", "snowy_field"],
           "sunrise": ["kloppenheim_06", "spruit_sunrise", "sunflowers_puresky"],
           "overcast": ["kloofendal_overcast", "overcast_soil_puresky"]}
PH_MODEL_WORDS = ["street_lamp", "lamp_post", "streetlight", "bench", "trash", "bin", "fence", "hydrant", "mailbox",
                  "traffic", "cone", "sign", "pine", "fir", "spruce", "shrub", "bush", "barrier", "bollard", "pallet",
                  "phone", "chair", "desk", "office", "bed", "lantern", "barrel", "crate"]


def ph_files(aid):
    return jget(f"https://api.polyhaven.com/files/{aid}")


def polyhaven():
    c = catalog()
    lic = curl("https://polyhaven.com/license")
    assert "CC0" in lic, "Poly Haven licence page no longer says CC0"
    c["sources"]["polyhaven"] = {"url": "https://polyhaven.com", "licence": "CC0 1.0", "licence_url": "https://polyhaven.com/license",
                                 "commercial": True, "attribution": False, "checked": time.strftime("%Y-%m-%d")}
    allt = jget("https://api.polyhaven.com/assets?type=textures")
    for lid, (cands, cat, tags) in PH_TEX.items():
        pid = next((x for x in cands if x in allt), None)
        if not pid:   # fall back to a tag search
            pid = next((k for k, v in allt.items() if all(t in " ".join(v.get("tags", []) + v.get("categories", [])) for t in tags[:2])), None)
        if not pid:
            print("  - no texture for", lid); continue
        f = ph_files(pid); d = LIB / "materials" / lid; d.mkdir(parents=True, exist_ok=True); files = []
        for key, name in (("Diffuse", "color"), ("nor_gl", "normal"), ("Rough", "rough"), ("AO", "ao")):
            try:
                u = f[key]["1k"]["jpg"]["url"]
            except KeyError:
                continue
            curl(u, d / f"{name}.jpg", text=False); files.append(f"materials/{lid}/{name}.jpg")
        record(c, lid, category=cat, tags=tags, kind="pbr_material", source="polyhaven", source_id=pid,
               url=f"https://polyhaven.com/a/{pid}", author=", ".join(allt[pid].get("authors", {}).keys()),
               licence="CC0 1.0", commercial=True, attribution=False, files=files, resolution="1k")
    allh = jget("https://api.polyhaven.com/assets?type=hdris")
    for lid, cands in PH_HDRI.items():
        pid = next((x for x in cands if x in allh), None)
        if not pid:
            want = {"night_street": "night", "snow_day": "snow", "sunrise": "sunrise", "overcast": "overcast"}[lid]
            pid = next((k for k, v in allh.items() if want in " ".join(v.get("tags", []) + v.get("categories", [])).lower()), None)
        if not pid:
            print("  - no hdri for", lid); continue
        u = ph_files(pid)["hdri"]["1k"]["hdr"]["url"]; d = LIB / "hdri"; d.mkdir(parents=True, exist_ok=True)
        curl(u, d / f"{lid}.hdr", text=False)
        record(c, "hdri_" + lid, category="hdri", tags=[lid] + allh[pid].get("tags", [])[:6], kind="hdri", source="polyhaven",
               source_id=pid, url=f"https://polyhaven.com/a/{pid}", author=", ".join(allh[pid].get("authors", {}).keys()),
               licence="CC0 1.0", commercial=True, attribution=False, files=[f"hdri/{lid}.hdr"], resolution="1k")
    allm = jget("https://api.polyhaven.com/assets?type=models")
    picked = [(k, v) for k, v in allm.items() if any(w in k.lower() or w in " ".join(v.get("tags", [])).lower() for w in PH_MODEL_WORDS)
              and (v.get("polycount") or 10**9) <= 80_000]
    print("poly haven candidate props:", [k for k, _ in picked][:80])
    for pid, v in picked[:40]:
        try:
            g = ph_files(pid)["gltf"]["1k"]["gltf"]
        except KeyError:
            continue
        d = LIB / "models" / "polyhaven" / pid; d.mkdir(parents=True, exist_ok=True); files = []
        curl(g["url"], d / f"{pid}.gltf", text=False); files.append(f"models/polyhaven/{pid}/{pid}.gltf")
        for rel, inc in g.get("include", {}).items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True); curl(inc["url"], d / rel, text=False); files.append(f"models/polyhaven/{pid}/{rel}")
        if sum((LIB / x).stat().st_size for x in files) > MAX_FILE:
            print("  - too big, dropped", pid); subprocess.run(["rm", "-rf", str(d)]); continue
        record(c, "ph_" + pid.lower(), category="prop/" + (v.get("categories") or ["misc"])[0], tags=v.get("tags", [])[:10],
               kind="gltf", source="polyhaven", source_id=pid, url=f"https://polyhaven.com/a/{pid}",
               author=", ".join(v.get("authors", {}).keys()), licence="CC0 1.0", commercial=True, attribution=False,
               files=files, polycount=v.get("polycount"), resolution="1k")
    save(c)


# ---------------- ambientCG (CC0) ----------------
AC = {"ac_asphalt": ("Asphalt", "material/road"), "ac_snow": ("Snow", "material/ground"), "ac_bricks": ("Bricks", "material/wall"),
      "ac_roofing": ("RoofingTiles", "material/roof"), "ac_planks": ("WoodSiding", "material/wall"), "ac_paving": ("PavingStones", "material/ground")}


def ambientcg():
    c = catalog()
    c["sources"]["ambientcg"] = {"url": "https://ambientcg.com", "licence": "CC0 1.0", "licence_url": "https://docs.ambientcg.com/license/",
                                 "commercial": True, "attribution": False, "checked": time.strftime("%Y-%m-%d")}
    for lid, (q, cat) in AC.items():
        try:
            d = jget(f"https://ambientcg.com/api/v2/full_json?type=Material&limit=5&sort=Popular&include=downloadData&q={q}")
            a = d["foundAssets"][0]
            dl = next(x for x in a["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"] if x["attribute"] == "1K-JPG")
        except Exception as e:
            print("  - ambientcg", q, e); continue
        z = zipfile.ZipFile(io.BytesIO(curl(dl["downloadLink"], text=False)))
        out = LIB / "materials" / lid; out.mkdir(parents=True, exist_ok=True); files = []
        for n in z.namelist():
            m = re.search(r"_(Color|NormalGL|Roughness|AmbientOcclusion)\.jpg$", n)
            if m:
                name = {"Color": "color", "NormalGL": "normal", "Roughness": "rough", "AmbientOcclusion": "ao"}[m[1]]
                (out / f"{name}.jpg").write_bytes(z.read(n)); files.append(f"materials/{lid}/{name}.jpg")
        record(c, lid, category=cat, tags=[q.lower()], kind="pbr_material", source="ambientcg", source_id=a["assetId"],
               url=f"https://ambientcg.com/view?id={a['assetId']}", author="ambientCG (Lennart Demes)", licence="CC0 1.0",
               commercial=True, attribution=False, files=files, resolution="1k")
    save(c)


# ---------------- Sketchfab (per-model licence; free account token) ----------------
SK_OK = {"cc0": "CC0 1.0", "by": "CC BY 4.0"}          # Sketchfab licence slugs accepted (commercial use, no NC/ND/SA)
SK_WANT = [   # library id, category, search query, title must match
    ("snowplough_truck", "vehicle/municipal", "snow plow truck", r"plow|plough"),
    ("city_bus", "vehicle/bus", "city bus", r"bus"),
    ("ambulance", "vehicle/emergency", "ambulance", r"ambulance"),
    ("sedan_car", "vehicle/car", "sedan car", r"sedan|car"),
    ("pickup_truck", "vehicle/car", "pickup truck", r"pickup|truck"),
    ("suburban_house", "building/house", "suburban house", r"house"),
    ("street_lamp", "street/lamp", "street lamp", r"lamp|light"),
    ("truck_cab_interior", "vehicle/interior", "truck interior", r"interior|cab|cockpit"),
]


def sketchfab():
    tok = os.environ.get("SKETCHFAB_API_TOKEN")   # in a cloud session: any placeholder; the network proxy injects the real token
    if not tok:
        print("SKETCHFAB_API_TOKEN is not set (optional secret): nothing fetched from Sketchfab"); return
    c = catalog(); H = (f"Authorization: Token {tok}",)
    c["sources"]["sketchfab"] = {"url": "https://sketchfab.com", "licence": "per model (CC0 / CC BY only)", "commercial": True,
                                 "attribution": "CC BY: credit in the video description", "checked": time.strftime("%Y-%m-%d")}
    for lid, cat, q, rx in SK_WANT:
        if lid in c["assets"]:
            continue
        res = jget("https://api.sketchfab.com/v3/search?type=models&downloadable=true&count=24&sort_by=-likeCount&q=" + urllib.parse.quote(q))
        for m in res.get("results", []):
            label = ((m.get("license") or {}).get("label") or "") if isinstance(m.get("license"), dict) else ""
            faces = m.get("faceCount") or 10**9   # search results carry only the licence label; the slug is re-read below
            if label not in ("CC Attribution", "CC0 Public Domain") or not re.search(rx, m.get("name", ""), re.I) or not (3_000 <= faces <= 150_000):
                continue
            full = jget(f"https://api.sketchfab.com/v3/models/{m['uid']}", H)    # re-read the licence on the model itself
            slug2 = ((full.get("license") or {}).get("slug") or "")
            if slug2 not in SK_OK:
                continue
            try:
                dl = jget(f"https://api.sketchfab.com/v3/models/{m['uid']}/download", H)
                g = dl.get("glb") or {}
                if not g.get("url") or (g.get("size") or 0) > MAX_FILE:
                    continue
            except Exception as e:
                print("  - download refused", m["name"], e); continue
            d = LIB / "models" / "sketchfab"; d.mkdir(parents=True, exist_ok=True)
            curl(g["url"], d / f"{lid}.glb", text=False)
            if (d / f"{lid}.glb").read_bytes()[:4] != b"glTF":
                (d / f"{lid}.glb").unlink(); continue
            author = (full.get("user") or {}).get("displayName") or (full.get("user") or {}).get("username")
            record(c, lid, category=cat, tags=[t.get("name") for t in full.get("tags", [])][:10], kind="glb", source="sketchfab",
                   source_id=m["uid"], url=full.get("viewerUrl"), author=author, licence=SK_OK[slug2], commercial=True,
                   attribution=slug2 == "by", files=[f"models/sketchfab/{lid}.glb"], polycount=faces,
                   credit=f'"{full.get("name")}" by {author} ({full.get("viewerUrl")}), licensed {SK_OK[slug2]}')
            break
        else:
            print("  - nothing suitable for", lid)
        save(c)


def sk_token():
    """The Sketchfab token: the SKETCHFAB_API_TOKEN secret in GitHub Actions (optional: None = skip Sketchfab); in a
    cloud dev session any placeholder works because the network proxy injects the real token. Never printed."""
    tok = os.environ.get("SKETCHFAB_API_TOKEN")
    if tok:
        return tok
    return None if os.environ.get("GITHUB_ACTIONS") == "true" else "proxy-injected"


def sk_get(lid, cat, uid, keep_big=False):
    """Fetch one chosen Sketchfab model by uid into the library (licence re-read on the model page; CC0 / CC BY only)."""
    tok = sk_token()
    if not tok:
        print("SKETCHFAB_API_TOKEN is not set (optional secret): Sketchfab skipped; use the library, Poly Haven or primitives")
        return False
    H = (f"Authorization: Token {tok}",)
    c = catalog(); full = jget(f"https://api.sketchfab.com/v3/models/{uid}", H)
    slug = ((full.get("license") or {}).get("slug") or "")
    if slug not in SK_OK:
        print("  - refused (licence)", uid, slug); return
    g = jget(f"https://api.sketchfab.com/v3/models/{uid}/download", H).get("glb") or {}
    if not g.get("url") or ((g.get("size") or 0) > MAX_FILE and not keep_big):
        print("  - no GLB under the size cap", uid, g.get("size")); return
    d = LIB / "models" / "sketchfab"; d.mkdir(parents=True, exist_ok=True); f = d / f"{lid}.glb"
    curl(g["url"], f, text=False)
    if f.read_bytes()[:4] != b"glTF":
        f.unlink(); print("  - not a GLB", uid); return
    author = (full.get("user") or {}).get("displayName") or (full.get("user") or {}).get("username")
    c["sources"].setdefault("sketchfab", {"url": "https://sketchfab.com", "licence": "per model (CC0 / CC BY only)", "commercial": True,
                                          "attribution": "CC BY: credit in the video description", "checked": time.strftime("%Y-%m-%d")})
    record(c, lid, category=cat, tags=[t.get("name") for t in full.get("tags", [])][:10], kind="glb", source="sketchfab",
           source_id=uid, url=full.get("viewerUrl"), author=author, licence=SK_OK[slug], commercial=True,
           attribution=slug == "by", files=[f"models/sketchfab/{lid}.glb"], polycount=full.get("faceCount"), title=full.get("name"),
           credit=f'"{full.get("name")}" by {author} ({full.get("viewerUrl")}), licensed {SK_OK[slug]}')
    save(c)


def ph_one(pid, lid=None):
    """Fetch ONE Poly Haven asset by its id (https://polyhaven.com/a/<id>): a model (glTF 1k), a texture (1k PBR) or an
    HDRI (1k). Poly Haven is CC0 (licence page re-checked). Returns the library id, or None."""
    c = catalog()
    assert "CC0" in curl("https://polyhaven.com/license"), "Poly Haven licence page no longer says CC0"
    info = jget(f"https://api.polyhaven.com/info/{pid}")
    kind = {0: "hdri", 1: "texture", 2: "model"}.get(info.get("type"))
    author = ", ".join((info.get("authors") or {}).keys())
    common = dict(source="polyhaven", source_id=pid, url=f"https://polyhaven.com/a/{pid}", author=author, licence="CC0 1.0",
                  commercial=True, attribution=False, resolution="1k", tags=(info.get("tags") or [])[:10])
    f = ph_files(pid)
    if kind == "model":
        lid = lid or "ph_" + pid.lower()
        g = f["gltf"]["1k"]["gltf"]; d = LIB / "models" / "polyhaven" / pid; d.mkdir(parents=True, exist_ok=True)
        files = [f"models/polyhaven/{pid}/{pid}.gltf"]; curl(g["url"], d / f"{pid}.gltf", text=False)
        for rel, inc in g.get("include", {}).items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True); curl(inc["url"], d / rel, text=False); files.append(f"models/polyhaven/{pid}/{rel}")
        if sum((LIB / x).stat().st_size for x in files) > MAX_FILE:
            subprocess.run(["rm", "-rf", str(d)]); print("  - too big", pid); return None
        record(c, lid, category="prop/" + (info.get("categories") or ["misc"])[0], kind="gltf", files=files,
               polycount=info.get("polycount"), **common)
    elif kind == "texture":
        lid = lid or pid.lower(); d = LIB / "materials" / lid; d.mkdir(parents=True, exist_ok=True); files = []
        for key, name in (("Diffuse", "color"), ("nor_gl", "normal"), ("Rough", "rough"), ("AO", "ao")):
            try:
                u = f[key]["1k"]["jpg"]["url"]
            except KeyError:
                continue
            curl(u, d / f"{name}.jpg", text=False); files.append(f"materials/{lid}/{name}.jpg")
        record(c, lid, category="material/" + (info.get("categories") or ["misc"])[0], kind="pbr_material", files=files, **common)
    elif kind == "hdri":
        lid = lid or "hdri_" + pid.lower(); d = LIB / "hdri"; d.mkdir(parents=True, exist_ok=True)
        curl(f["hdri"]["1k"]["hdr"]["url"], d / f"{lid}.hdr", text=False)
        record(c, lid, category="hdri", kind="hdri", files=[f"hdri/{lid}.hdr"], **common)
    else:
        print("  - unknown Poly Haven asset", pid); return None
    save(c)
    return lid


def credit_lines(ids):
    """The attribution lines (CC BY assets only; CC0 needs none) for a video description, one per asset, no repeats."""
    c, out = catalog()["assets"], []
    for i in ids:
        a = c.get(i)
        if a and a.get("attribution"):
            line = a.get("credit") or f'"{a.get("title") or a["source_id"]}" by {a["author"]} ({a["url"]}), {a["licence"]}'
            if line not in out:
                out.append(line)
    return out


def credits(ids):
    for line in credit_lines(ids):
        print(line)


if __name__ == "__main__":
    {"survey": survey, "polyhaven": polyhaven, "ambientcg": ambientcg, "sketchfab": sketchfab,
     "credits": lambda: credits(sys.argv[2:]), "get": lambda: sk_get(*sys.argv[2:5]),
     "ph": lambda: ph_one(*sys.argv[2:4])}[sys.argv[1]]()
