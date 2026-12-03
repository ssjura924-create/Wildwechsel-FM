# Wildwechsel FM

Produktionssoftware für deutschsprachige GTA-Kurzvideos mit Ralle, dem Waschbären. Ziel: Gameplay, Moderation, Untertitel und MP4-Export verbinden.

Status: Entwicklung. Keine automatische Veröffentlichung ohne geprüfte Inhalte und Nutzungsrechte.

## Ralle ist fixiert

Ralle ist ab Version 1.0.0 ein **gesperrter Charakter**. Es wird kein generischer
Waschbär mehr verwendet. Die verbindliche Bibliothek liegt in
`assets/ralle/` und wird aus `assets/ralle/character.json` plus
`tools/ralle_library.py` erzeugt.

- Charakter-Bibel: `docs/ralle-character-bible.md`
- Pipeline-Einbindung: `docs/pipeline-integration.md`
- Prompt-Paket: `assets/ralle/prompts/ralle-prompts.md`
- Prüfung: `python3 tools/validate_ralle.py`
- Regeneration: `python3 tools/ralle_library.py` (kostenlos, lokal, ohne API)

Im Episode-Modus nutzt `produce.py` automatisch
`assets/ralle/reference/ralle-front.png`, wenn kein eigenes Ralle-Asset
übergeben wird. Ein eigenes `inputs/ralle.webm` oder `inputs/ralle.png` hat
Vorrang. Der Workflow **Ralle Character Check** prüft Spec, Pflichtdateien und
Manifest-Hashes bei Änderungen.


## 2D-Rig und Animation

- `tools/ralle_rig.py` – wiederverwendbares 2D-Rig mit Kopf, Armen (IK),
  Beinen, Schwanz, Augen, Blinzeln und kontinuierlichem Mund.
- `tools/lipsync_de.py` – automatische deutsche Lippensynchronisation aus
  Piper-Audio und einer Graphem-zu-Visem-Zuordnung.
- `tools/scene_couch.py` – 15-Sekunden-Szene: Ralle auf der Couch, TV,
  Gesten, Gesichtsausdrücke und Untertitel.
- Ergebnis: `output/wildwechsel-ralle-couch-15s.mp4` (1920x1080, 24 fps).

```
python3 tools/scene_couch.py --frame 4.5   # Vorschau
python3 tools/scene_couch.py               # komplettes Video
```

## Testvideo

`output/wildwechsel-ralle-test-15s.mp4` – 15 Sekunden, 1080x1920, H.264/AAC.
Enthält den kanonischen Ralle als Overlay, die Piper-Stimme
(`de_DE-thorsten-medium`) und deutsche Untertitel. Das Video wird aus
`inputs/test-background-9x16.mp4`, `output/voice.wav` und
`output/captions.srt` über `render.py` erzeugt.

## Folge produzieren

In GitHub unter Actions den Workflow **Wildwechsel FM - Folge produzieren** öffnen.
- **preview**: synthetisierte deutsche Stimme, exakt auf die Sprachabschnitte abgestimmte Untertitel, neutrale Testfläche.
- **episode**: eigene bzw. lizenzierte Aufnahme als `inputs/gameplay.mp4` und transparenter Ralle als `inputs/ralle.png` (Standbild mit leichter Bewegung) oder `inputs/ralle.webm` (fertige Alpha-Animation).
- Moderation in kurzen Sätzen eingeben, getrennt durch |. Maximal 60 Sekunden.
- Unter Artefakte steht `wildwechsel-folge` mit MP4, WAV und SRT zum Download.

Die Stimme wird mit Piper und dem deutschen Modell Thorsten High ohne kostenpflichtige Sprach-API erzeugt. [Modellkarte](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/thorsten/high/MODEL_CARD).

Das Repository ist öffentlich. Keine privaten Daten, Zugangsdaten oder Aufnahmen ohne Veröffentlichungsrechte hochladen. Der Workflow veröffentlicht nichts auf TikTok. Ein transparentes Overlay ersetzt keine echte 3D-Integration oder Lippensynchronisation.
