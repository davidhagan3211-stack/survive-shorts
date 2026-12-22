"""FREE ElevenLabs lookup (GET only: no characters used): python3 studio/ci/voice_lookup.py QUERY.json OUT_DIR
QUERY = {"ids": [voice ids], "search": [{shared-voices query}, ...]}. Saves voices.json + each voice's public preview mp3."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
q = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True); rows = {}
def get(path, **a):
    r = urllib.request.Request("https://api.elevenlabs.io" + path + ("?" + urllib.parse.urlencode(a) if a else ""), headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: print("refused", path, e.code, e.read().decode()[:200]); return {}
def add(v, src):
    i = v.get("voice_id"); lb = v.get("labels") or {}
    if i and i not in rows: rows[i] = {"src": src, **{k: v.get(k) or lb.get(k) for k in ("voice_id", "name", "category", "gender", "age", "accent", "descriptive", "use_case", "description", "preview_url", "cloned_by_count", "usage_character_count_1y", "rate", "notice_period", "free_users_allowed", "high_quality_base_model_ids")}}
for i in q.get("ids", []): add(get("/v1/voices/" + i), "id")
for s in q.get("search", []):
    for v in get("/v1/shared-voices", **s).get("voices", []): add(v, json.dumps(s))
for i, r in rows.items():
    try: open(f"{out}/{i}.mp3", "wb").write(urllib.request.urlopen(r["preview_url"], timeout=60).read())
    except Exception as e: print("no preview", i, type(e).__name__)
    print(i, "|", r["name"], "|", r["gender"], r["age"], r["accent"], r["descriptive"], r["use_case"], "| users", r["cloned_by_count"], "| rate", r["rate"], "|", (r["description"] or "")[:160].replace("\n", " "))
if q.get("models"):                                  # which models this account can use (free)
    for m in get("/v1/models") or []: print("MODEL", json.dumps({k: m.get(k) for k in m if k not in ("languages", "description")}))
    for i in q.get("ids", []): v = get("/v1/voices/" + i); print("VOICE", i, json.dumps({k: v.get(k) for k in ("name", "category", "settings", "sharing", "high_quality_base_model_ids", "verified_languages", "permission_on_resource", "fine_tuning")})[:2500])
json.dump(list(rows.values()), open(out + "/voices.json", "w"), indent=1)
