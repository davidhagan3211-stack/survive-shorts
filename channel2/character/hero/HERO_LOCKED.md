# Channel 2 main protagonist: LOCKED (user approval, 2026-12-07)

The user's sheet `master_sheet.png` is the **authoritative design**. It permanently replaces Kit in active production
(Kit: `../KIT_LOCKED.md`, retired, assets kept as history). Name: not chosen yet (the user's decision); files call
him "the hero".

Do not reinterpret, redesign or "improve" him. Every image of him must match the sheet:
- **Face:** round face, warm tan skin, huge round white eyes with small dark pupils, thick dark brows, small
  rounded nose, big expressive mouth (wide open grin), simple ears.
- **Hair:** big messy curly dark-brown hair with warm lighter highlights, tufts sticking out.
- **Clothes:** teal hoodie with mustard-yellow sleeve stripes and a front pocket; brass compass on an orange cord;
  brown backpack with a rolled bedroll on top and shoulder straps; baggy dark navy cargo trousers with side pockets;
  chunky tan-brown hiking boots.
- **Proportions:** a teenager with a big head (about a quarter of his height), slim limbs, big hands and boots.
- **Style:** bold black outlines, flat cel colour with soft painted texture, warm palette; exaggerated, simplified
  cartoon expressions (joy, surprise, thinking, laughing, sad, determined on the sheet). His exaggerated faces are a
  core part of the character: every story uses them.

Files (never overwrite; add new ones next to them):
- `master_sheet.png`: the user's sheet, unaltered.
- `master_ref.png` (512x768) / `master_ref_448.png` (448x672): the front full-body view cropped from the sheet and
  padded with the sheet's own background. This is the identity input for reference-conditioned generation.
- `closeup.png`, `turnaround.png`, `x_*.png`: crops of the sheet (close-up, 4 views, 6 expressions).

Generation: FLUX.2 klein 4B edits with `refs: ["<location plate>", "channel2/character/hero/master_ref_448.png"]`
and the identity text `HERO_TEXT` in `channel2/character/hero_id.py`.
