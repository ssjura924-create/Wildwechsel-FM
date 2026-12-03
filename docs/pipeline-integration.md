# Ralle in der Produktionspipeline

## Ist-Zustand

```
narration.txt
    │
    ▼
produce.py ──► Piper (de_DE-thorsten) ──► voice.wav + captions.srt
    │
    ▼
render.py ──► ffmpeg ──► output/wildwechsel.mp4
    ▲
    │
gameplay.mp4 + ralle.png/webm (Overlay)
```

Die Pipeline ist kostenlos und offline lauffähig: Piper, ffmpeg und Python.
Es gibt keine kostenpflichtige Sprach- oder Video-API.

## Einbindung der Ralle-Bibliothek

### 1. Standard-Overlay

`produce.py` verwendet automatisch
`assets/ralle/reference/ralle-front.png`, wenn im Episode-Modus kein eigenes
`--ralle`-Asset angegeben wird. Damit ist Ralle in jeder Folge derselbe.

### 2. Eigenes Asset hat Vorrang

`--ralle inputs/ralle.webm` (Alpha-Video) oder `--ralle inputs/ralle.png`
überschreibt den Standard. Das ist für bereits geriggte Szenen gedacht.

### 3. Workflows

- `produce.yml`: nutzt `inputs/ralle.webm` → `inputs/ralle.png` → kanonisches
  Asset, in dieser Reihenfolge.
- `render.yml`: nutzt `inputs/ralle.png` oder fällt auf das kanonische Asset
  zurück.
- `ralle-character-check.yml`: prüft Spec, Pflichtdateien und Manifest-Hashes
  bei Änderungen an der Bibliothek.

### 4. Neue Szene anlegen

1. Pose aus `poses/ralle-poses.svg` wählen.
2. Ausdruck aus `expressions/ralle-expressions.svg` wählen.
3. Outfit aus `outfits/ralle-outfits.svg` wählen (oder Signature).
4. Hintergrund aus `backgrounds/` wählen.
5. Bei KI-Generierung: `reference/ralle-front.png` + Prompt-Paket nutzen.
6. Ergebnis gegen `reference/ralle-model-sheet.png` prüfen.

### 5. Lip-Sync

Die Visemes in `mouth-shapes/ralle-visemes.svg` sind die verbindliche
Mundformen-Referenz. Für eine echte Animation:

1. Narration mit Piper erzeugen.
2. Phonem-/Wortzeiten bestimmen (z. B. Montreal Forced Aligner, kostenlos).
3. Wörter auf Visemes abbilden (Tabelle in der Charakter-Bibel).
4. Unterkiefer-Ebene im Rigger animieren; Kopf und Maske fix lassen.
5. Bei 24 fps zwei Frames Cross-Fade.

Bis ein Rigger angebunden ist, bleibt das PNG-Overlay ein Standbild mit leichter
Bewegung. Das ist im README als Grenze dokumentiert.

## Kosten

| Werkzeug | Kosten |
|---|---|
| Python, ffmpeg, librsvg | 0 € |
| Piper + de_DE-thorsten | 0 € |
| SVG-Assets (lokal erzeugt) | 0 € |
| GitHub Actions (Public Repo) | 0 € im Rahmen des Freikontingents |

Es werden keine kostenpflichtigen APIs aufgerufen. Der frühere Agnes-Test ist
optional und nur mit ausdrücklicher Bestätigung freigegeben.

## Offene Punkte

- Kein automatisches 2D-Rig.
- Kein phonemgenaues Alignment in der Pipeline.
- Hintergründe sind Platzhalter.
- Fotorealistischer Stil ist dokumentiert, aber nicht als Asset-Set ausgebaut.
