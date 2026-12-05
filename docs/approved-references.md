# Freigegebene Referenzen für Wildwechsel FM

Stand: 2026-12-05 · Status: **verbindlich**

Die Zeichentrickversion von Ralle ist optisch freigegeben. Die folgenden
Dateien sind die einzigen Referenzen für alle Szenen. Gesicht, Körperbau,
Kleidung, Farben und Zeichenstil werden nicht verändert und nicht mit älteren
Entwürfen gemischt.

## Verbindliche Dateien

| Zweck | Datei |
|---|---|
| Frontansicht / Pipeline-Referenz | `assets/ralle/reference/ralle-front.png` |
| Modellblatt | `assets/ralle/reference/ralle-model-sheet.png` |
| Turnaround | `assets/ralle/reference/ralle-turnaround.png` |
| Mimik | `assets/ralle/expressions/ralle-expressions.png` |
| Gestik / Posen | `assets/ralle/poses/ralle-poses.png` |
| Mundformen / Viseme | `assets/ralle/mouth-shapes/ralle-visemes.png` |
| Intro 9:16 | `assets/intro/intro-9x16-v7.mp4` |
| Abspann 9:16 | `assets/intro/outro-9x16-v7.mp4` |
| Intro 16:9 | `assets/intro/intro-16x9-v7.mp4` |
| Abspann 16:9 | `assets/intro/outro-16x9-v7.mp4` |

Die SHA-256-Hashes stehen in `assets/ralle/approval.json`. Ändert sich eine
Referenz, muss die Freigabe erneut geprüft werden.

## Regeln

1. Nur diese Zeichentrickvorlagen verwenden.
2. Kein neues Gesicht, kein neuer Körper, keine neue Kleidung, kein neuer Stil.
3. Keine älteren Entwürfe oder den fotorealistischen Look einmischen.
4. Die realistische Version ist **nicht** freigegeben und wird separat
   überarbeitet.
5. Keine erfundenen Dialoge. Stimme und Musik kommen aus freigegebenen oder
   vom Nutzer gelieferten Dateien.
6. Keine eingebrannten Untertitel. Untertiteldateien bleiben separat.
7. Fehlt eine Referenz, wird nachgefragt. Es wird keine Ersatzfigur erstellt.

## Verwendung in der Pipeline

`ralle_anim/project.py` verwendet für die gesperrte Bibliothek ausschließlich
`assets/ralle/reference/ralle-front.png` und die daraus abgeleiteten
Original-Posen und -Köpfe. Der Lipsync-Test nutzt zusätzlich die Mundformen
aus `assets/ralle/mouth-shapes/ralle-visemes.png`. Die Videovorlagen werden
unverändert über `assets/intro/*-v7.mp4` eingebunden.
