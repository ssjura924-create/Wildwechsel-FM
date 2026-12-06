# Layer-Rig für eigene Zeichentrickzeichnungen

Stand: Branch `feature/ralle-character-library`.

Das Studio bewegt ausschließlich importierte Originalzeichnungen. Es zeichnet
keine Ersatzfigur, keine geometrische Puppe und keinen automatisch erfundenen
Dialog. Fehlt die Originalreferenz, bricht der Import mit einer Fehlermeldung
ab.

## Zwei Importwege

### A. Ein vollständiges Bild plus Pose-Keyframes

Das ist der kleinste Einstieg und der aktuelle Testaufbau.

```
rig/
├── base.png          # vollständige Originalzeichnung, transparent
├── pose-idle.png     # optionale Original-Posen
├── pose-wave.png
├── pose-point.png
└── rig.json
```

`base.png` bleibt die verbindliche Figur. Die Pose-Dateien sind weitere
Originalzeichnungen, keine Neuerfindungen. Der Renderer blendet sie weich
über und legt eine leichte organische Bewegung darüber.

### B. Getrennte transparente Ebenen

Alle Ebenen müssen dieselbe Leinwand und denselben Ursprung haben. Das ist
wichtig, damit Kopf, Arme und Schwanz nicht verrutschen.

```
rig/
├── body.png          # Körper ohne Kopf
├── head.png          # Kopf
├── arm-left.png
├── arm-right.png
├── tail.png
├── eyes-open.png
├── eyes-closed.png
├── mouth-rest.png
├── mouth-a.png
├── mouth-e.png
├── mouth-i.png
├── mouth-o.png
├── mouth-u.png
├── mouth-m.png
├── mouth-f.png
├── mouth-l.png
└── rig.json
```

Erlaubte Namen werden auch mit Unterstrichen erkannt
(`arm_left.png` → `arm-left`). `reference.png` und `character.png` gelten
als `base.png`. `torso.png` gilt als `body.png`.

## rig.json

`rig.json` ist optional. Ohne Datei gelten Standard-Pivots und Z-Reihenfolge.
Mit Datei lassen sich Pivots, Offsets und Reihenfolge exakt an die eigene
Zeichnung anpassen:

```json
{
  "canvas": [1080, 1920],
  "layers": {
    "body":      {"file": "body.png",      "z": 0},
    "tail":      {"file": "tail.png",      "z": -5, "pivot": [0.82, 0.55]},
    "arm-left":  {"file": "arm-left.png",  "z": 5,  "pivot": [0.18, 0.38]},
    "arm-right": {"file": "arm-right.png", "z": 5,  "pivot": [0.82, 0.38]},
    "head":      {"file": "head.png",      "z": 10, "pivot": [0.50, 0.90]},
    "eyes-open": {"file": "eyes-open.png", "z": 11},
    "mouth-rest":{"file": "mouth-rest.png","z": 12}
  }
}
```

Pivots sind relativ zur jeweiligen Ebene angegeben (`0…1`). `offset` ist in
Pixeln. Die Datei wird in der mobilen Oberfläche als `rig.json` hochgeladen.

## Regieformat

```text
SHOT 0-2 wide
SHOT 2-4 low
GESTURE 2 wave
SHOT 4-6 close
EXPRESSION 4 surprised
VISEME 4.2 A
VISEME 4.5 M
```

- `SHOT`: `wide`, `medium`, `close`, `low`, `high`, `dutch`, `push-in`,
  `truck-left`, `truck-right`.
- `GESTURE`: nur ein vorhandener Pose-Keyframe wird verwendet; sonst `idle`.
- `EXPRESSION`: nur ein vorhandener Kopf-Keyframe wird verwendet.
- `VISEME`: schaltet eine vorhandene Mundebene (`mouth-a` usw.) zu einem
  Zeitpunkt ein. Im Ralle-Test werden nur offene Vokale (`a`, `e`, `i`,
  `o`, `u`) als Overlay verwendet; geschlossene Formen bleiben beim
  gezeichneten Kopfausdruck. Details: `docs/lipsync.md`.

Es gibt keine automatische Dialoggenerierung. Stimme und Musik werden als
Datei hochgeladen. Untertitel werden nicht ins Bild gebrannt; das fertige
MP4 enthält nur Bild und Ton.

## Test starten

```bash
python3 -m pip install -r requirements.txt
python3 -m ralle_anim.web --host 0.0.0.0 --port 12000
```

Im iPhone-Browser: **Techniktest → Layer-Test starten**. Der Test verwendet
die gesperrte Ralle-Referenz und vorhandene Radio-Studio-Kulisse, kein
Couch-Set und keinen Dialog.

Direkt:

```bash
python3 - <<'PY'
from ralle_anim.project import default_layer_project
from ralle_anim.studio import produce
print(produce(default_layer_project("layer-import-test", duration=15)))
PY
```

Erwartet: `productions/layer-import-test/final.mp4`, 1080 × 1920, 24 fps,
H.264 + AAC, 15 s, ohne eingebrannte Untertitel.

## Offene Punkte

- Mundanker sind für den Ralle-Test gesetzt; bei eigenen Köpfen müssen sie
  über `rig.json` feinjustiert werden.
- Geschlossene Viseme (`m`, `f`, `l`) sind noch nicht sauber abgedeckt.
- Mehrere Figuren pro Szene sind noch nicht modelliert.
- Musik- und SFX-Katalog sowie eine Kontinuitätsdatenbank fehlen weiterhin.
