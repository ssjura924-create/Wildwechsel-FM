# AGENTS.md

Repository memory for *Wildwechsel FM*.

## Project

German-language GTA short videos with Ralle the raccoon. Python + ffmpeg +
Piper. Public repository. No paid APIs.

## Local studio (ralle_anim)

- Layer import: `ralle_anim/layers.py`; canonical PNG names and `rig.json`
  are documented in `docs/layer-rig.md`.
- Import test: `python3 tools/produce_layer_test.py --seconds 6`
  -> `productions/layer-import-test/final.mp4`.
- Never use a replacement character. A layer project without `base.png` or
  `body.png` must fail validation.
- No burned subtitles and no generated dialogue in this pipeline.

- UI: `python3 -m ralle_anim.web --host 0.0.0.0 --port 12000`
- Layer test: `productions/layer-import-test/` (`final.mp4`, `final-branded.mp4`)
- Legacy technical test: `productions/technik-test-15s/` (archive)
- Progress/open tasks: `docs/studio-progress.md`
- Tests: `python3 -m unittest discover -s tests -v`
- Rendering is CPU-only; `studio.render_video` uses up to 4 processes.
- Never add a generic raccoon. Imported characters use the user's own drawings.

## Commands

```bash
# Regenerate the locked Ralle library (SVG + PNG + manifest)
python3 tools/ralle_library.py

# Validate spec, required files, alpha PNG and manifest hashes
python3 tools/validate_ralle.py

# Produce a narrated preview (needs models/voice.onnx)
python3 produce.py --script inputs/ralle-test-narration.txt \
  --model models/voice.onnx --ralle assets/ralle/reference/ralle-front.png \
  --preview --output output/wildwechsel.mp4

# Legacy: render the 15-second couch scene (archive, not the current style)
python3 tools/scene_couch.py

# Preview one scene frame at T seconds
python3 tools/scene_couch.py --frame 4.5

# Rig state sheet (no audio needed)
python3 tools/ralle_rig.py

# Render a finished vertical short
python3 render.py --gameplay inputs/test-background-9x16.mp4 \
  --voice output/voice.wav --subtitles output/captions.srt \
  --ralle assets/ralle/reference/ralle-front.png --seconds 15 \
  --output output/wildwechsel-ralle-test-15s.mp4
```

Dependencies: `ffmpeg`, `rsvg-convert` (`librsvg2-bin`), `fonts-dejavu-core`,
`piper-tts`. The voice model is downloaded by the workflows into `models/`
and is gitignored.

## Ralle rules

- Ralle is a **locked** character. Source of truth:
  `assets/ralle/character.json` plus `tools/ralle_library.py`.
- Never use a generic raccoon. Use `reference/ralle-front.png` as image
  reference and the prompt pack in `assets/ralle/prompts/`.
- Signature look: teal track jacket with purple/yellow stripes, purple WF cap,
  white sneakers, black bandit mask, 5–6 tail rings, 4.5 heads tall.
- Changes require a PR, a version bump in `character.json`, regenerated assets
  and an updated `manifest.json`.
- Details: `docs/ralle-character-bible.md`.

## Pipeline

`produce.py` -> Piper voice + SRT -> `render.py` -> ffmpeg.
`tools/ralle_rig.py` -> reusable 2D rig; `tools/lipsync_de.py` -> German
viseme timeline; `tools/scene_couch.py` -> 15 s couch/TV scene.
`produce.py` falls back to the canonical Ralle PNG in episode mode.
`render.yml` / `produce.yml` do the same in CI.
`Ralle Character Check` runs `tools/validate_ralle.py` on library changes.
