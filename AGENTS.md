# AGENTS.md

Repository memory for *Wildwechsel FM*.

## Current production gate (2026-12-10; scoped override)

This branch is for the next realistic Ralle test, not a new studio rewrite.
The historical pixel-only/no-cloud rules below remain binding for the local
legacy renderer; for the new experimental video workflow only, the owner
authorizes free ZeroGPU use within normal provider quotas. No paid calls,
purchases, rentals, credentials in Git, automatic publication or merge to main.

- **Input check:** Run `python3 tools/check_keyframes_delivery.py` (or pass the
  actual ZIP path). If missing, report the exact missing file and stop. A
  successful check is not visual approval.
- **Character QA:** Original real anchor is
  `productions/hf-ltx-test/input/orig_7.5.png` (from the actual original clip).
  Cartoon identity is `assets/ralle/source/01_Cartoon_Original.jpg`; couch
  reference is `assets/ralle/source/06_Cartoon_Couchszene.jpg`.
  New pose drafts are experimental and unapproved; do not silently substitute
  them for either character. Compare head, markings, outfit, hands, room and camera.
- **Animation:** after explicit visual approval, one 2–3 second startle-only
  clip, fixed camera, no TV suction yet. Use a supported free image-to-video
  model and the existing adapter. Prefer end-frame control when available.
  If quota is unavailable, stop and report. Do not retry blindly.
- **Review:** independent visual review of actual frames AND playback if
  accessible; reject identity changes, bad anatomy, incorrect motion.
  Deliver actual MP4, contact sheet and manifest. Technical success alone
  never means creative approval.
- **Coordinator:** perform these workstreams separately, use real independent
  agents only when supported by the host. Do not claim agents were spawned
  unless they actually ran. No additional feature work or pipeline rewrite.
- GitHub contains the existing original video and cartoon references, not
  the new ZIP. Do not claim the ZIP was transferred to this repository.
  It is public; do not commit additional private assets or tokens without approval.

## Project

German-language animated shorts with Ralle the raccoon. Python + Pillow +
NumPy + ffmpeg + Piper. Public repository. No paid APIs and no cloud services.

## Ralle rules (v2, binding)

- Ralle is a **locked** character. The only binding source is
  `assets/ralle/source/01_Cartoon_Original.jpg`; `02–06` and `10` are approved
  auxiliary references. `07–09` are the realistic world and are **not**
  approved for cartoon Ralle.
- Never draw, redraw, restyle or substitute Ralle. The pipeline only crops and
  moves the approved pixels.
- Never reintroduce the old vector library. It is archived under
  `archive/rejected-vector-ralle/` and must not be imported by active code.
- Approval hashes: `assets/ralle/approval.json`; active hashes:
  `assets/ralle/manifest.json`; spec: `assets/ralle/character.json`.
- Details: `assets/ralle/README.md`, `README.md`.

## Local studio (`ralle_anim`)

- Layer rig: `ralle_anim/layers.py`; sheet cutting: `ralle_anim/sheets.py`.
- Approved front pose: `assets/ralle/reference/ralle-front.png`.
- Poses: `assets/ralle/poses/pose-*.png`.
- UI: `python3 -m ralle_anim.web --host 0.0.0.0 --port 12000`
- Control stills: `python3 tools/render_reference_stills.py`
  -> `output/kontrolle/ralle-{idle,3q,side}.jpg`
- 15 s technical test:
  `productions/ralle-techniktest-v2/final.mp4`,
  `final-branded.mp4`, `thumbnail.jpg`, `production.json`
- Never use a replacement character. A layer project without `base.png` or
  `body.png` must fail validation.
- No burned subtitles and no generated dialogue in the layer test.

## Commands

```bash
# Validate approval hashes and active raster files
python3 tools/validate_ralle.py

# Render three control stills from approved poses
python3 tools/render_reference_stills.py

# Build and export the v2 15 s technical test
python3 - <<'PY'
from ralle_anim.project import default_layer_project
from ralle_anim.studio import produce
print(produce(default_layer_project("ralle-techniktest-v2", duration=15)))
PY

# Tests
python3 -m unittest tests.test_lipsync tests.test_layers -v

# Legacy episode pipeline (still available, uses Piper/ffmpeg)
python3 produce.py --script inputs/ralle-test-narration.txt \
  --model models/voice.onnx --ralle assets/ralle/reference/ralle-front.png \
  --preview --output output/wildwechsel.mp4
```

Dependencies: `ffmpeg`, `fonts-dejavu-core`, `piper-tts`, Python `Pillow` and
`NumPy`. The voice model is downloaded into `models/` and is gitignored.
`rsvg-convert` is only needed by archived vector tools, not by v2.

## Pipeline

`produce.py` -> Piper voice + SRT -> `render.py` -> ffmpeg.
`ralle_anim/` -> approved raster layers -> camera/layer animation -> local mix
-> MP4.
`tools/lipsync_de.py` -> German viseme timeline.
`Ralle Character Check` runs `tools/validate_ralle.py`, the control stills and
the layer tests on library changes.

## Open work

See `README.md` section "Offene Aufgaben". Biggest gaps: client approval of the
three control stills, a fixed German character voice, more complete full-body
gesture poses from `04`, episodic continuity storage, full costume rigs for the
alter egos, and a storyboard format beyond line-by-line scripts.

## Couch scene v3 (2026-12-05)

- Active scene: `ralle_anim/couch_scene.py`.
  - `python3 -m ralle_anim.couch_scene --still 8.0`
  - `python3 -m ralle_anim.couch_scene --contact`
  - `python3 -m ralle_anim.couch_scene --render --workers 4`
  - Output: `output/wildwechsel-ralle-couch-episode-01-15s.mp4`
- Motion prep: `ralle_anim/motion.py`; no new walk keyframes yet.
- Real→cartoon technical test: `ralle_anim/world_transition.py`
  (realistic plates 07–09 are still not approved for the series).
- Voice samples: `productions/voice-samples-v2/`; local Piper CC0, no dialogue.
- Alter-ego inventory: `tools/prepare_alter_egos.py`; only crops existing
  panels, no new designs.
- Tests: `python3 -m unittest discover -s tests -v` (25 tests, one slow MP4
  export skipped by default).
- Do not commit `productions/*/frames/` or `models/`.


## 2D-Cutout-Rig + 15s TV-Test (2026-12-06)

- Rig builder: `tools/build_rig2d.py` -> `assets/ralle/rig2d/`
  (body, head-*, arm-*, leg-*, tail, mouth-*, `rig.json`).
- Reusable module: `ralle_anim/rig2d.py` with `load_rig()`, `RigPose`,
  `render()`, `walk_pose()`, `talking_pose()`.
- Scene: `ralle_anim/tv_transition.py`; production:
  `productions/ralle-tv-transition-rig/`; docs: `docs/rig2d.md`,
  `docs/tv-transition-rig.md`.
- Master: `output/wildwechsel-ralle-tv-transition-15s.mp4`
  (15,00 s, 1080x1920, 24 fps). Profiles: `...-tiktok.mp4` (8.6 MB),
  `...-youtube.mp4` (17 MB), `...-branded.mp4` (20.30 s). Contact:
  `...-contact.jpg`.
- Commands:
  `python3 -m ralle_anim.tv_transition --force`
  `python3 -m ralle_anim.tv_transition --profiles`
  `python3 -m ralle_anim.tv_transition --branded`
  `python3 -m ralle_anim.tv_transition --contact`
  `python3 -m ralle_anim.tv_transition --still 8.2`
- Voice: local Piper `de_DE-thorsten-high`; lines via
  `tools/lipsync_de.py`; no cloud.
- Important: do not use `head-skeptical` in episodes; that approved sheet
  contains a cigarette. Use `smug` or `sad` instead.
- Do not use realistic plates with a visible realistic Ralle for cartoon
  scenes; the TV-test uses only the empty living-room crop.
- Tests: `python3 -m unittest tests.test_rig2d -v` and the full suite.

## Alter Ego Studio + Drehbuch-Folge (2026-12-06)

- Ego-Bibel: `ralle_anim/egos.py` (sechs freigegebene Panels, eigene
  Stimmen/Tempo/Haltung).
- Szene: `ralle_anim/ego_studio.py`; Master
  `output/wildwechsel-ralle-alter-ego-studio.mp4` (18,03 s).
- Drehbuch-Renderer: `ralle_anim/rig_episode.py`; API
  `POST /api/rig-episode`; UI-Karte unter „Neue Folge“.
- Beispiel: `output/wildwechsel-rig-drehbuch-test.mp4` (13,86 s).
- Director's Cut: `ralle_anim/delivery.py` + `docs/delivery-directors-cut.md`;
  Master `output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4`.
- Docs: `docs/alter-ego-studio.md`, `docs/mobile-rig-episode.md`.
- `tools/lipsync_de.py` supports `voice_filters` per line.
- `imageio-ffmpeg` is a local fallback when the system has no ffmpeg.
- Blinzeln in `rig2d.py` erkennt Augenflächen im freigegebenen Kopf; keine
  Neuziechnung. `head-skeptical` bleibt wegen Zigarette gesperrt.
- Tests: `python3 -m unittest discover -s tests -v` (38 Tests, 1 Skip).

## Git state

Current work is committed and pushed on `feature/ralle-rig2d-15s-test`
(commits `b22ea87`, `5bf459f`). `feature/ralle-character-library` is also on
origin. Do not merge into `main` without client approval. The final MP4
deliverables are kept out of Git because of size; small metadata, thumbnails,
contact sheets and SRT files are tracked. See `docs/studio-progress.md` and
`docs/fortschritt-2026-12-06.md`.

## TV-Portal scene (2026-12-06)

- Scene module: `ralle_anim/tv_portal.py`; project:
  `productions/ralle-tv-portal/`; docs: `docs/ralle-tv-portal.md`.
- Build: `python3 -m ralle_anim.tv_portal` (master), then
  `python3 -m ralle_anim.tv_portal --profiles` (TikTok 6 Mbit/s, YouTube
  12 Mbit/s), then `--contact`.
- Local Piper voice `de_DE-thorsten-high` (CC0), 4 German lines, SRT.
- Viseme mouths are drawn only on the smug/neutral head; angry/sad keep the
  approved original mouth to avoid a double mouth. Portal overlays must use
  `alpha_composite`; drawing transparent RGBA directly turns white after
  conversion to RGB.
- Web: `TV_ID="ralle-tv-portal"`, button under Techniktest, project links for
  MP4/TikTok/YouTube/SRT. `_start_tv_portal_job(force=True)` also regenerates
  delivery profiles.
- Tests: `python3 -m unittest discover -s tests -q` (28 tests, 1 skip).

## Rasterfilm „Durch die Mattscheibe“ (2026-12-06)

- Neues Modul: `ralle_anim/film_short.py`; Produktion:
  `productions/ralle-tv-portal-film/`; Doku:
  `docs/film-durch-die-mattscheibe.md`.
- Verwendet **keine neu gezeichnete Figur**: realistische Platte `07`,
  freigegebene Posen `pose-couch`, `pose-idle`, `pose-wave`, 3/4-Mesh aus
  `mesh_character.py` / `mesh_rig.py`, Raum `living-room.jpg`.
- Kein Vektor-Import, keine Pasted-Mouth-Sprites. Der Mund ist eine
  Kieferdeformation des freigegebenen Smile; ein vollständig geschlossenes
  „M“ bleibt eine offene Aufgabe.
- Master: `output/wildwechsel-ralle-durch-die-mattscheibe-24s-delivery.mp4`
  (24,0 s, 1080 × 1920, 24 fps, 30,8 MB); Test:
  `output/wildwechsel-ralle-techniktest-15s.mp4`; branded:
  `output/wildwechsel-ralle-durch-die-mattscheibe-branded-29s.mp4`.
- Mobile UI: Downloads unter `/download/ralle-tv-portal-film/{final,techniktest-15s,final-branded}.mp4`;
  Thumbnail unter `/media/ralle-tv-portal-film/thumbnail.jpg`.
- Tests: `python3 -m unittest tests.test_film_short -v`; gesamt 42 Tests,
  1 Skip, OK (2026-12-06).
- Render: `python3 -m ralle_anim.film_short --render` (576 Frames, CPU);
  Still/Kontakt: `--still 14.8`, `--contact`.
- Ton: lokales Piper `models/voice.onnx`; Dialog bei 14,2–16,9 s; Mix
  −18,6 LUFS, −0,4 dBTP.
- Offen: echtes geschlossenes M, Realbild-Acting, vollständige
  Aufsteh-Animation, weitere Gesten, mobiler Render-Button, SRT.
