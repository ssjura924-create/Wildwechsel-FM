# Ralle – freigegebene Originalzeichnungen (v2)

Diese Bibliothek enthält **ausschließlich die vom Auftraggeber freigegebenen
Zeichnungen**. Die aktive Pipeline schneidet die vorhandenen Panels aus und
animiert diese Pixel; sie zeichnet Ralle nicht neu.

## Quellen

| Datei | Rolle |
|---|---|
| `source/01_Cartoon_Original.jpg` | verbindliche Hauptvorlage |
| `source/02_Cartoon_Ansichten_Posen.jpg` | Ansichten und Posen |
| `source/03_Cartoon_Mimik_Mundformen.jpg` | Mimik und Mundformen |
| `source/04_Cartoon_Animation.jpg` | Animations- und Gelenkvorlage |
| `source/05_Cartoon_Alter_Egos.jpg` | Alter Egos |
| `source/06_Cartoon_Couchszene.jpg` | Couch-/Umgebungsreferenz |
| `source/10_Referenztafel.jpg` | Orientierung |
| `source/00_Original_Upload.zip` | unveränderte Originaldatei des Auftraggebers |
| `realistic/07–09` | realistische Welt, **nicht** für Cartoon-Ralle freigegeben |

## Aktive, abgeleitete Dateien

- `reference/ralle-front.png` – transparente Frontpose, direkt aus `02` geschnitten
- `poses/pose-*.png` – transparente Posen aus `02`
- `expressions/ralle-expressions.jpg` – unveränderte Mimiktafel
- `mouth-shapes/ralle-visemes.jpg` – unveränderte Mundtafel
- `backgrounds/neutral-paper.png` – neutraler Kontrollhintergrund
- `backgrounds/couch-scene.jpg` – unveränderte Szenenreferenz

Die SHA-256-Werte der freigegebenen Quelldateien stehen in `approval.json`;
die aktiven Dateien sind in `manifest.json` gelistet.

## Alte Vektoren

Die frühere, abgelehnte Vektorbibliothek und ihre Generatoren liegen nur noch
unter `archive/rejected-vector-ralle/`. Sie werden von der aktiven Pipeline
nicht mehr verwendet.
