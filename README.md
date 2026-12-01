# survive-shorts

"Would you survive?" stickman Shorts bot (work in progress). Tests so far:

- `test/model_test.py`: paid Seedance 2.0 Fast clips on fal.ai (needs `FAL_KEY` in the git-ignored `keys.env`).
- `free/engine/` + `free/render.py`: the free stickman engine (rig, camera, effects, 7 backgrounds, props);
  stories in `free/stories/<name>/plan.json`, rendered by the `free-test` workflow. Voice: `free/voice.py`
  (ElevenLabs v3) runs in GitHub Actions from the secrets. Voice files are never committed.
- `tools/voice_samples.py`: ElevenLabs v3 narrator samples.
