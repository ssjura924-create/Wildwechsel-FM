# Wildwechsel FM

Produktionssoftware für die deutschsprachige Zeichentrickserie **Wildwechsel FM** mit Ralle, dem Waschbären. Ziel: Figuren, Mimik, Gestik, deutsche Stimmen, Szenen und MP4-Export lokal verbinden.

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


## Lokales Ralle Studio

Die eigenständige Produktionspipeline liegt in `ralle_anim/`. Sie importiert
Originalzeichnungen und transparente PNG-Ebenen, animiert sie organisch,
mischt eigene Stimme und Musik und exportiert MP4 für TikTok und YouTube.
Alles läuft lokal; es gibt keine kostenpflichtigen APIs.

```bash
python3 -m pip install -r requirements.txt
python3 -m ralle_anim.web --host 0.0.0.0 --port 12000

# 15-Sekunden-Layer-Import-Test direkt erzeugen
python3 - <<'PY'
from ralle_anim.project import default_layer_project
from ralle_anim.studio import produce
print(produce(default_layer_project("layer-import-test", duration=15)))
PY

# Tests
python3 -m unittest discover -s tests -v
```

Ergebnis: `productions/layer-import-test/final.mp4` (1080 × 1920, 24 fps,
H.264/AAC, 15 s) und `final-branded.mp4` mit Intro und Abspann. Der Test
verwendet die gesperrte Ralle-Referenz, kein Couch-Set und keinen Dialog.
Keine eingebrannten Untertitel. Details: `docs/layer-rig.md`, Fortschritt:
`docs/studio-progress.md`.

## Lippensynchronisation und deutsche Stimmen

Der aktuelle Techniktest verbindet die freigegebene Zeichenversion mit neun
Mundformen und einer lokal erzeugten deutschen Piper-Stimme:

- Video: `output/ralle-lipsync-test.mp4` (15,000 s)
- Mit Intro/Abspann: `output/ralle-lipsync-test-branded.mp4` (20,312 s)
- Kontaktabzug: `output/ralle-lipsync-test-contact.jpg`
- Drei Stimmproben: `productions/voice-samples/sample-{1,2,3}-*.mp3`
- Doku: `docs/lipsync.md`, `docs/voice-samples.md`

In der mobilen Oberfläche: **Techniktest → Lipsync-Test starten** sowie die
drei Hörproben. Offene Vokale werden als Mundebene überlagert; geschlossene
Formen bleiben beim gezeichneten Kopfausdruck. Das ist eine dokumentierte
Grenze, keine vollständige 3D-Animation. Die realistische Ralle-Version ist
weiterhin nicht freigegeben.

Die Oberfläche veröffentlicht nichts. Bilder, Stimmen und Musik nur mit
geprüften Rechten hochladen.

## 2D-Rig und Animation

- `ralle_anim/layers.py` – Raster-Layer-Rig für eigene Zeichnungen und
  transparente PNG-Ebenen; organische Bewegung und filmische Kamera.
- `tools/ralle_rig.py` – älteres Vektor-Rig; bleibt als technisches Archiv.
- `tools/lipsync_de.py` – deutsches Visem-Werkzeug für eigene Aufnahmen.
- `tools/scene_couch.py` – ältere Couch-Szene; künstlerisch abgelehnt und
  nicht mehr weiterentwickelt. Ergebnis bleibt als Archiv erhalten.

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

Das Repository ist öffentlich. Keine privaten Daten, Zugangsdaten oder Aufnahmen ohne Veröffentlichungsrechte hochladen. Der Workflow veröffentlicht nichts auf TikTok. Die Lippensynchronisation ist als lokaler 2D-Test vorhanden; eine echte 3D-Integration ist weiterhin nicht enthalten.
