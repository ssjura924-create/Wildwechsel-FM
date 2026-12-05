# Ralle – lokale Lippensynchronisation

Stand: funktionierender 15-Sekunden-Techniktest, Branch
`feature/ralle-character-library`.

## Ergebnis

Getestet mit der gesperrten Zeichenversion von Ralle, den offiziellen
Mundformen aus `assets/ralle/mouth-shapes/ralle-visemes.png` und einer lokal
erzeugten deutschen Piper-Stimme.

- Hauptfilm: `output/ralle-lipsync-test.mp4`
- Fassung mit Intro und Abspann: `output/ralle-lipsync-test-branded.mp4`
- Kontaktabzug: `output/ralle-lipsync-test-contact.jpg`
- Vorschaubild: `output/ralle-lipsync-test.jpg`
- Projekt (lokal, nicht im Git): `productions/ralle-lipsync-test/`

Gemessen:

```text
Hauptfilm     1080 × 1920, 24 fps, H.264 + AAC, 15,000 s
Branded       20,312 s
Audio         48 kHz, Stereo, max. -3,0 dB
Untertitel    keine eingebrannten Untertitel
```

## Was tatsächlich passiert

1. `tools/lipsync_de.py` liest die freigegebenen Zeilen aus
   `inputs/ralle-test-narration.txt` und erzeugt eine zeitliche Visem-Folge.
2. `tools/make_voice_samples.py` erzeugt mit Piper drei lokale Stimmproben
   und schreibt `productions/voice-samples/timeline/lipsync.json`.
3. `ralle_anim/project.py` baut daraus das Projekt
   `ralle-lipsync-test` mit `mouth_cues`.
4. `ralle_anim/sheets.py` schneidet die neun Mundformen aus dem
   freigegebenen Visem-Bogen. Es werden keine neuen Gesichter gezeichnet.
5. `ralle_anim/layers.py` legt im Close-up die passende Mundform auf den
   ausgeschnittenen Kopf. Die Kopf-Ausdrücke werden vorher über das
   gedruckte WF-Abzeichen auf denselben Anker ausgerichtet.
6. `ralle_anim/studio.py` mischt Stimme und exportiert H.264/AAC als MP4.
   Das vorhandene Intro und der Abspann werden optional angehängt.

## Warum nur offene Vokale überlagert werden

Die Köpfe aus dem Mimik-Bogen haben bereits einen gezeichneten Mund. Bei
geschlossenen Formen (`rest`, `m`, `f`, `l`) würde eine kleine Overlay-Linie
den Originalmund nicht vollständig verdecken. Deshalb werden nur die offenen
Vokale `a`, `e`, `i`, `o`, `u` als eigene Mundebene eingesetzt. Bei
Konsonanten und Pausen bleibt der freigegebene Kopfausdruck sichtbar.

Das ist eine bewusste, dokumentierte Einschränkung, keine behauptete
vollständige Visem-Animation.

## Reproduzieren

Voraussetzungen: Python 3.11+, Pillow, NumPy, FFmpeg und das Piper-Modell
(siehe `docs/voice-samples.md`).

```bash
python3 -m pip install -r requirements.txt
python3 tools/make_voice_samples.py
python3 - <<'PY'
from pathlib import Path
from ralle_anim.project import default_lipsync_project
from ralle_anim.studio import produce
p = default_lipsync_project(
    "ralle-lipsync-test",
    voice_path=Path("productions/voice-samples/sample-1-warm.mp3"),
    timeline_path=Path("productions/voice-samples/timeline/lipsync.json"),
)
print(produce(p))
PY
```

Über die mobile Oberfläche: **Techniktest → Lipsync-Test starten**.

## Prüfungen

```bash
python3 -m unittest discover -s tests -v
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,sample_rate,channels \
  -of default=nw=1 output/ralle-lipsync-test.mp4
ffmpeg -v error -i output/ralle-lipsync-test.mp4 -f null -
```

Die Tests prüfen unter anderem:

- alle neun Mundformen sind transparente PNG-Ebenen,
- alle Kopf-Ausdrücke haben dieselbe Leinwand und denselben WF-Anker,
- nur offene Vokale werden überlagert,
- die freigegebenen Dateien stimmen mit `assets/ralle/approval.json` überein.

## Offene Aufgaben

1. **Mundanker pro Kopf feinjustieren.** Der Anker ist aktuell fest
   (`MOUTH_ANCHOR`); bei stark abweichenden Kopfgrößen kann er in
   `rig.json` pro Projekt überschrieben werden.
2. **Geschlossene Viseme verbessern.** Für `m`, `f`, `l` fehlt noch eine
   saubere Mundabdeckung ohne den Originalmund zu beschädigen.
3. **Koartikulation.** Die aktuelle Zuordnung ist zeitlich, nicht
   phonemgenau; weiche Übergänge zwischen offenen Vokalen sind vorhanden.
4. **Kiefer und Wangen.** Es gibt noch keine eigene Unterkiefer-Ebene.
5. **Weitere Figuren.** Das Rig ist auf Ralle ausgelegt; mehrere Figuren
   pro Szene sind nicht modelliert.
6. **Echte Besetzung.** Die Piper-Stimmen sind Testrichtungen, keine
   endgültige Charakterbesetzung.
