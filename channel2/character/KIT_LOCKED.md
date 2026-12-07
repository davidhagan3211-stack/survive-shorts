> **RETIRED from active production (user, 2026-12-07).** Replaced by the new protagonist
> (`hero/HERO_LOCKED.md`). Kit's assets stay here unchanged, for history.

# KIT IS LOCKED (user approval, 2026-12-05)

Kit's identity is approved and frozen at commit `ae975cd` on branch `claude/keen-knuth-amfuv4` (tag `character-kit-v1` to be created when the branch is merged; this session may only push its branch). Do not redesign or "improve" him.

Canonical references (never overwrite; add new files next to them instead):
- `master_ref.png`: the master reference image (identity input for all reference-conditioned generation).
- `sheet/*.png` + `*.json`: the 16 approved images (views, full body, portrait, 6 expressions, 4 poses), with prompt,
  seed, model and references of each.
- `kit_master_sheet.jpg`: the approved board.

Identity block (`channel2/artgen/master_stage1.json` chars "K") and style block, FLUX.2 klein 4B (Apache-2.0), 4 steps,
cfg 1.0, euler, reference image = `master_ref.png`. Known, accepted minor variances (user: not significant): the
portrait's jacket is slightly warmer/yellower; the surprise expression shows an extra zip collar. New images of Kit must
match the sheet: hair (spiky navy-blue with the tall curled cowlick), face, eyes and brows, olive field jacket with
rolled sleeves and patches, burnt-orange hoodie, brass compass, leather satchel strap, dark grey cargo trousers, brown
boots, young-adult proportions.
