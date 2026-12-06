# Ralle – wiederverwendbares 2D-Cutout-Rig

Stand: 2026-12-06. Lokal, CPU-only, ohne neue Zeichnung und ohne
kostenpflichtige Dienste.

## Zweck

Das Rig zerlegt die freigegebenen Ralle-Zeichnungen in bewegliche Ebenen.
Es zeichnet Ralle nicht neu. Es schneidet nur die vorhandenen Pixel aus und
bewegt sie über Pivots. Dadurch bleiben Gesicht, Kappe, Trainingsanzug und
Linienführung identisch mit den abgenommenen Vorlagen.

Quellen:

- `assets/ralle/poses/ralle-poses.jpg` – Körper, Arme, Beine, Schwanz
- `assets/ralle/expressions/ralle-expressions.jpg` – neun Köpfe
- `assets/ralle/mouth-shapes/ralle-visemes.jpg` – neun Mundformen
- `assets/ralle/approval.json` – Freigabe-Hashes

## Bauen

```bash
python3 tools/build_rig2d.py
```

Ausgabe: `assets/ralle/rig2d/`

| Datei | Inhalt |
|---|---|
| `body.png` | Körper ohne Kopf, Arme, Beine, Schwanz |
| `head-*.png` | neun Köpfe, gleiche Leinwand |
| `arm-left.png`, `arm-right.png` | Arme mit Schulter-Pivot |
| `leg-left.png`, `leg-right.png` | Beine mit Hüft-Pivot |
| `tail.png` | Schwanz mit Ansatz-Pivot |
| `mouth-*.png` | neun Viseme als transparente Ebenen |
| `rig.json` | Canvas, Pivots, Mundanker |
| `preview-rig.png` | Kontrollbild |

Wichtig: `body.png` enthält keine Arme/Beine mehr. Die Originalteile werden
als eigene Ebenen darübergelegt. Dadurch können sie unabhängig rotieren.

## Render-API

```python
from ralle_anim.rig2d import RigPose, load_rig

rig = load_rig()
pose = RigPose(
    head="smug",
    head_angle=3,
    arm_left=-18,
    arm_right=12,
    leg_left=8,
    leg_right=-8,
    tail=10,
    body_angle=1.5,
    mouth="a",
)
image = rig.render(pose)          # 720 × 1000 RGBA
```

`RigPose` unterstützt:

- `head`: `neutral`, `smug`, `sad`, `surprised`, `angry`, `laugh`, `sly`,
  `thinking` (der `skeptical`-Kopf enthält eine Zigarette und wird in
  Produktionen nicht verwendet)
- `head_angle`, `head_x`, `head_y`
- `arm_left`, `arm_right`
- `leg_left`, `leg_right`
- `tail`
- `body_angle`, `body_x`, `body_y`
- `mouth` (Visem) und `squash`

Zusätzlich:

- `walk_pose(phase, speed)` – Laufzyklus
- `talking_pose(phase, viseme, gesture)` – Dialoghaltung mit Gestik

## Mund und Lippensynchronisation

Der Mund wird als gezeichnetes Visem auf den freigegebenen Kopf gesetzt.
Dafür wird ein weicher Patch aus dem Muzzle genommen und mit einer
A/E/I/O/U-Form überzeichnet. Der Originalmund bleibt erhalten; es gibt
keinen zweiten Mund.

Die Zeitachse kommt aus `tools/lipsync_de.py`:

```bash
python3 - <<'PY'
from pathlib import Path
from tools.lipsync_de import build_timeline
build_timeline(
    ["Endlich wieder Wildwechsel FM!"],
    Path("productions/meine-folge/voice"),
    model=Path("models/voice.onnx"),
    intro=1.3, total=15.0,
)
PY
```

`lipsync.json` enthält `lines` und `visemes`. Der Renderer liest daraus
`_viseme_at(t)` und übergibt das Visem an `RigPose.mouth`.

## Tests

```bash
python3 -m unittest tests.test_rig2d -v
```

Geprüft werden:

- neun Köpfe und neun Viseme werden geladen
- alle sechs Körperteile sind vorhanden
- der Laufzyklus verändert das Bild
- ein offenes Visem verändert den Mund
- ein Szenenframe ist 1080 × 1920 RGB

## Bekannte Grenzen

- Die Arme sind als starre Schulter-Hebel geschnitten. Bei extremen Winkeln
  können Schulterlücken sichtbar werden; für Gestik sind Winkel bis etwa
  35° belastbar.
- Hände haben keine eigenen Finger-Pivots.
- Der Kopf wird als Ganzes gedreht; keine Kiefer- oder Augenlid-Ebene.
- Der `skeptical`-Kopf aus dem Ausdrucksbogen enthält eine Zigarette. Er
  bleibt als Asset erhalten, wird aber nicht in Folgen eingesetzt.
- Die Mundformen sind stilisiert; für perfekte Innenräume fehlen
  Lippen-/Zungen-Teilzeichnungen.
- Das Rig ist ein 2D-Cutout, kein 3D-Modell. Drehungen über die
  Frontalansicht hinaus sind nicht möglich.
