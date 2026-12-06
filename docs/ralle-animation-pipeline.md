> **Archivhinweis (2026-12-05):** Dieses Dokument beschreibt die alte,
> abgelehnte Vektorpipeline. Aktiv sind ausschließlich die freigegebenen
> Originalzeichnungen und die Rasterpipeline. Maßgeblich ist `README.md`
> sowie `assets/ralle/README.md`.

# Ralle Animation Pipeline

## Overview

```
character.json
   -> tools/ralle_library.py      (locked SVG parts, palette, manifest)
   -> tools/ralle_rig.py          (hierarchical 2D rig, RigState)
   -> tools/scene_couch.py        (set, TV, animation timeline)
   -> ffmpeg                      (MP4)

German text
   -> Piper                       (line audio, measured duration)
   -> tools/lipsync_de.py         (graphemes -> visemes, timeline JSON)
   -> RigState.mouth              (continuous mouth parameters)
```

Everything runs locally and for free: Python, ffmpeg, librsvg, Piper and
GitHub Actions. No paid API is used.

## 2D rig

`tools/ralle_rig.py` exposes `RigState` and `rig_svg(state)`. The draw order is

```
tail -> legs -> hips -> torso -> arms -> head
```

`RigState` controls:

- `x`, `y`, `scale`, `body_rot`, `breath`
- `head_rot`, `head_tilt`, `head_x`, `head_y`
- `look_x`, `look_y`, `blink`, `wink`
- `brow_raise`, `brow_angle`, `eye_open`, `smile`
- `mouth` (a viseme parameter dict: width, open, round, smile, teeth, tongue)
- `left_target` / `right_target` and `left_kind` / `right_kind`
- `thigh_l/r`, `knee_l/r`, `foot_l/r`
- `tail_phase`, `tail_amp`
- `remote`, `left_hold` (`chip`)

Arms use two-bone IK (`solve_ik`) from the shoulder to a target paw position.
Legs use explicit hip/knee/foot angles. The tail is three nested segments with
phase-shifted sine motion. Eyes are scaled vertically for blinks; the mouth is
a continuous path driven by the viseme parameters.

Example:

```python
from ralle_rig import RigState, rig_svg, svg_document

state = RigState(x=640, y=650, scale=0.92, head_rot=8, look_x=8)
doc = svg_document(1920, 1080, rig_svg(state), bg="#F3EAD6")
```

`python3 tools/ralle_rig.py` renders a state sheet to `output/rig-test/`.

## German lip-sync

`tools/lipsync_de.py`:

1. Synthesizes each line with Piper and measures the real WAV duration.
2. Splits the line into words, weights them by German syllable count and
   reserves pauses for commas and sentence ends.
3. Maps German graphemes/digraphs to nine visemes:
   `REST, A, E, I, O, U, M, F, L`.
4. Writes `lipsync.json`, `voice.wav` and `subs.srt`.

`viseme_at(timeline, t)` returns `(current, next, blend)`, so the mouth
cross-fades instead of popping. The timeline includes explicit `REST` segments
for the intro, line gaps and outro.

```bash
python3 tools/lipsync_de.py --out output/couch --intro 1.1 --total 15.0 \
  "Ah, perfekt. Wieder eine Kochshow." \
  "Der Mann hat gerade Nudelwasser angebrannt."
```

## Couch scene

`tools/scene_couch.py` builds a 1920x1080, 24 fps, 15-second scene:

- vector living room with window, posters, vinyl shelf, lava lamp, plant
- orange couch; Ralle sits in front of the back and behind the front lip
- animated TV with cooking show, soap, quiz and end card
- Ralle gestures: remote point, shrug, chip/self-point, camera point, wink
- blinking, breathing, head turns, foot tap, tail wag
- baked-in German subtitles
- voice + procedural music + TV noise, mixed with ffmpeg

```bash
python3 tools/scene_couch.py --frame 4.5   # one preview PNG
python3 tools/scene_couch.py               # full MP4
```

Output: `output/wildwechsel-ralle-couch-15s.mp4`.

## Limitations

- This is a 2D vector rig, not a mesh/deformation rig.
- Lip-sync timing is syllable/grapheme based, not forced phoneme alignment.
- The mouth is a continuous shape, not a separate jaw bone.
- The set is a reusable vector set piece, not final production background art.
- The scene is 16:9; a 9:16 short would need a separate layout/crop.
- The written spec says "4.5 heads"; the vector rig inherits the library's
  head geometry, so the head reads larger. A future pass can reconcile the
  text and the drawing without changing the locked colours or clothing.
