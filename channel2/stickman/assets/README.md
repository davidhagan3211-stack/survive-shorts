# Minute Mayhem asset library (permanent capability, owner 2026-12-15)

Professionally made 3D assets for every hybrid stickman production. **Stories are never limited by what is already here:**
when a story needs a vehicle, building, prop or material that the library lacks, acquire it (below) before building it
from primitives.

- `catalog.json`: every asset with id, category, tags, kind (glb / gltf / pbr_material / hdri), source, source URL,
  author, licence, commercial flag, attribution flag, credit line, files, size and polycount. Search it by category/tag.
- `lib/`: the files (data only: GLB/glTF, JPG/PNG textures, HDR; never scripts or .blend).
- `fetch.py`: `survey` | `polyhaven` | `ambientcg` | `sketchfab` (search list) | `get <id> <category> <sketchfab uid>`
  (one chosen model; the licence is re-read on the model page) | `credits <ids>` (attribution lines for the description).
- Loader: `channel2/stickman/hybrid/pro.js` (`model(id)`, `pbr(id)`, `hdri(...)`, set pieces). Pack vehicles: `align: true`.

Rules: CC0 or CC BY only (commercial, monetised YouTube OK); never NC / ND / SA / editorial; no real brands, logos,
organisations or protected emblems on screen (e.g. the Red Cross); check every new model rendered in our engine before
use (`stills.mjs --page still.html --only model:<id>`); keep each file under 25 MB; credit every CC BY asset in the video
description (automatic via `credits`). Sources: Poly Haven + ambientCG (CC0 materials, HDRIs, props); Sketchfab (CC BY
vehicles/machinery; free account token). Quaternius / Kenney are CC0 but low-poly toy style: not for hero assets.

Sketchfab token: stored as a network secret for api.sketchfab.com on the owner's cloud environment (proxy-injected;
never in the repo, chat or Telegram). GitHub Actions runs need the GitHub secret `SKETCHFAB_API_TOKEN` (not set yet).
