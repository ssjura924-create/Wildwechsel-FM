# Ralle – Charakterbibliothek

Feste, versionierte Bibliothek für Ralle, den Waschbären aus *Wildwechsel FM*.
**Status: locked.** Kein generischer Waschbär, keine Neuerfindung pro Szene.

## Schnellstart

```bash
# Assets neu erzeugen (SVG + PNG + manifest.json)
python3 tools/ralle_library.py

# Bibliothek prüfen
python3 tools/validate_ralle.py

# Testvideo mit kanonischem Ralle rendern
python3 produce.py --script inputs/narration.txt --model models/voice.onnx \
  --ralle assets/ralle/reference/ralle-front.png --preview \
  --output output/wildwechsel-ralle-test.mp4
```

## Ordner

| Ordner | Inhalt |
|---|---|
| `reference/` | Modellblatt, transparentes Front-PNG, Turnaround, Palette |
| `expressions/` | 9 Gesichtsausdrücke |
| `mouth-shapes/` | 9 Visemes für Lip-Sync |
| `poses/` | 8 Posen |
| `outfits/` | Signature-Outfit und freigegebene Varianten |
| `backgrounds/` | 5 Hintergrund-Sets |
| `alter-egos/` | 6 freigegebene Rollen/Costumes |
| `prompts/` | Prompt-Paket für konsistente Generierung |

## Dateien

- `character.json` – verbindliche Spezifikation, Palette, Prompt-Tokens, Visemes.
- `manifest.json` – SHA-256-Hashes aller Bibliotheksdateien.
- `reference/ralle-front.png` – Standard-Overlay für die Pipeline.

## Regeln

1. Ralle nur mit diesen Assets darstellen.
2. Änderungen über Branch + Pull Request, Versionsbump und Regeneration.
3. Für KI-Szenen immer `reference/ralle-front.png` als Referenz mitgeben und
   das Prompt-Paket verwenden.
4. Details: `docs/ralle-character-bible.md`.
