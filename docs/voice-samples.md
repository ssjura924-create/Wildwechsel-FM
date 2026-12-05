# Drei kostenlose deutsche Stimmproben

Stand: drei lokale Testvarianten derselben freigegebenen Zeilen.

## Warum Piper?

Piper ist eine freie, lokal laufende Sprachsynthese. Das hier verwendete
Modell `de_DE-thorsten-high` ist auf der offiziellen Voice-Karte als CC0
gekennzeichnet. Es werden keine kostenpflichtigen APIs und keine
Cloud-Dienste aufgerufen. Das Modell wird nicht ins Repository gelegt.

- Modellkarte: <https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/thorsten/high/MODEL_CARD>
- Piper: <https://github.com/rhasspy/piper>

## Vorhandene Proben

Die Aufnahmen liegen unter `productions/voice-samples/`:

| Datei | Richtung |
|---|---|
| `sample-1-warm.mp3` | warm, leicht rau, ruhig |
| `sample-2-schnoddrig.mp3` | trocken, tiefer, schnoddrig |
| `sample-3-frech.mp3` | heller, lebhafter, frech |

Die MP3s sind für das Anhören im iPhone-Browser gedacht. Die WAVs werden
lokal zum Weiterverarbeiten erzeugt, aber nicht versioniert. Der Text
stammt unverändert aus `inputs/ralle-test-narration.txt`; es werden keine
neuen Dialoge erfunden.

## Einmalig einrichten

```bash
python3 -m pip install -r requirements-voice.txt
python3 -m piper.download_voices --data-dir models/piper de_DE-thorsten-high
# Das Werkzeug erwartet die Modelldatei unter models/voice.onnx.
# Je nach Piper-Version entweder kopieren oder den Pfad in
# tools/make_voice_samples.py anpassen.
```

## Proben neu erzeugen

```bash
python3 tools/make_voice_samples.py
```

Das Werkzeug

1. liest die freigegebenen Zeilen,
2. erzeugt eine Basisspur mit Piper,
3. erzeugt drei Klangvarianten mit FFmpeg (ohne neue Texte),
4. schreibt `samples.json`, `README.md` und
   `timeline/lipsync.json` für den Renderer.

## Grenzen

- Alle drei Varianten nutzen dieselbe Piper-Grundstimme. Es sind
  Klangrichtungen, keine drei unabhängigen Schauspieler.
- Vor einer Veröffentlichung muss die Stimme inhaltlich und rechtlich
  freigegeben werden.
- Die MP3s werden versioniert, die großen WAVs und das Modell nicht.
