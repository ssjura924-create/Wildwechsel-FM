# Ralle – Alter-Ego-Studio

**Stand:** 2026-12-06 · lokaler Techniktest, keine Veröffentlichung

## Ziel

Ralle bleibt eine feste Figur, kann aber als Schauspieler verschiedene
Persönlichkeiten spielen. Die sechs freigegebenen Panels aus
`assets/ralle/source/05_Cartoon_Alter_Egos.jpg` liefern die visuellen
Casting-Karten. Der Körper bleibt das 2D-Cutout-Rig aus den freigegebenen
Zeichnungen; es wird keine neue Figur gezeichnet.

## Die sechs Alter Egos

| ID | Name | Stimme (lokal, Piper + DSP) | Tempo | Haltung |
|---|---|---|---|---|
| `klassisch` | Ralle | frech, hell | 1,00 | locker, direkt |
| `forscher` | Professor Ralle | warm, leicht langsam | 0,86 | Denkerpose, Hand am Kinn |
| `mechaniker` | Schrauber-Ralle | trocken, tief | 0,94 | verschränkte Arme |
| `detektiv` | Inspektor Ralle | warm, sehr tief | 0,88 | Vorbeuge, skeptischer Blick |
| `disco` | Disco-Ralle | frech, hell | 1,12 | Arm hoch, Tanzgewicht |
| `stunt` | Stunt-Ralle | frech, schnell | 1,20 | offene Arme, Überraschung |

Die Stimmen sind **keine endgültige Besetzung**. Es gibt nur ein lokales
Piper-Modell (`de_DE-thorsten-high`, CC0); die Unterschiede entstehen durch
FFmpeg-DSP (Pitch, Formanten, Kompression). Für eine echte Besetzung müssen
weitere freie Piper-Modelle oder eigene Aufnahmen geprüft werden.

## Aufbau

- Charakterdaten: `ralle_anim/egos.py`
- Szene: `ralle_anim/ego_studio.py`
- Rig: `ralle_anim/rig2d.py`
- Lipsync/Timing: `tools/lipsync_de.py` (neu: `voice_filters` pro Zeile)
- Produktion: `productions/ralle-alter-ego-studio/`

## Bewegung und Mimik

Jede Zeile bekommt:

- eine eigene Stimme und ein eigenes Sprechtempo,
- eine Kopfhaltung (`thinking`, `smug`, `sly`, `laugh`, ...),
- eine Armhaltung und ein Körpergewicht,
- Blinzeln (erkannte Augenflächen im freigegebenen Kopf, keine Neuziechnung),
- Lippenbewegung aus der deutschen Visem-Zeitliste,
- eine Namenseinblendung und eine Casting-Karte aus dem freigegebenen Panel.

Die Casting-Karte erscheint beim Ego-Wechsel für etwa 0,8 s. Danach spielt
das Rig weiter. Das ist bewusst eine Grafik-Einblendung, kein bewegtes
Standbild als Ersatz für Animation.

## Rendern

```bash
python3 -m ralle_anim.ego_studio --force
python3 -m ralle_anim.ego_studio --profiles
python3 -m ralle_anim.ego_studio --contact
python3 -m ralle_anim.ego_studio --still 12.0
```

Ergebnis:

- `output/wildwechsel-ralle-alter-ego-studio.mp4` – 18,03 s, 1080 × 1920,
  24 fps, H.264/AAC
- `...-tiktok.mp4` (6 Mbit/s) und `...-youtube.mp4` (12 Mbit/s)
- `...-contact.jpg`
- `productions/ralle-alter-ego-studio/final.mp4`, `thumbnail.jpg`,
  `project.json`

## Grenzen / offene Aufgaben

- Die Kostüme der Alter Egos sind noch **Casting-Karten**, keine vollständig
  segmentierten Kostüm-Rigs. Für echte Folgen müssen die Panels in Kopf,
  Arme, Beine und Requisiten zerlegt und freigegeben werden.
- Nur ein Piper-Sprecher; die DSP-Farben sind eine Übergangslösung.
- Keine automatische Veröffentlichung; Export bleibt lokal.
- Die Casting-Karte verdeckt kurz einen Teil des Rigs. Für die nächste
  Iteration: kleinere Karte rechts oder animierter Wisch.
