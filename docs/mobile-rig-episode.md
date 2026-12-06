# iPhone-Drehbuch → Rig-Folge

**Stand:** 2026-12-06 · lokaler Techniktest

## Was es macht

Die mobile Oberfläche kann aus einem kurzen deutschen Drehbuch eine
komplette Rig-Folge rendern:

1. Zeilen werden lokal mit Piper gesprochen.
2. `tools/lipsync_de.py` misst die echte Dauer und baut Viseme.
3. Das freigegebene 2D-Rig spielt die Zeilen mit Mimik, Gestik, Blinzeln
   und Lippenbewegung.
4. Musik, Namenseinblendung, Intro und Abspann werden lokal ergänzt.
5. Der Export ist ein MP4 im 9:16-Format (1080 × 1920, 24 fps, H.264/AAC).

## Drehbuchformat

```text
TITLE: Kaffee und Kontaktprobleme
EGO klassisch
LINE Ich bin Ralle. Und ich kann jeder sein.
EGO forscher
LINE Bitte die Mattscheibe polieren!
GESTURE point
EGO mechaniker
LINE Dat Ding hat wieder Kontaktprobleme.
EGO detektiv
LINE Der Chipdieb war der Fernseher. Fall gelöst.
EGO klassisch
LINE Wildwechsel FM. Bleibt dran.
```

- `TITLE:` – Titel der Folge.
- `EGO <id>` – `klassisch`, `forscher`, `mechaniker`, `detektiv`, `disco`,
  `stunt`.
- `LINE <text>` – gesprochene Zeile; maximal 12 Zeilen.
- `GESTURE wave|point|shrug|talk` – optionale Geste für die letzte Zeile.
- `EXPRESSION <kopf>` – optionaler Kopf (`smug`, `thinking`, `sly`, `laugh`,
  `surprised`, `sad`, ...).
- `PAUSE` wird geparst, aber derzeit nicht als eigene Pause gerendert.

## Oberfläche

```bash
python3 -m ralle_anim.web --host 0.0.0.0 --port 12000
```

Auf dem iPhone die Work-URL öffnen, Tab **Neue Folge**, Karte
**Rig-Folge aus Drehbuch** ausfüllen und **Rig-Folge rendern** drücken.
Der Job läuft lokal; der Fortschritt erscheint unten. Unter **Folgen** stehen
MP4 und Download bereit.

## API

```bash
curl -X POST http://127.0.0.1:12000/api/rig-episode \
  -H 'Content-Type: application/json' \
  --data '{"title":"API-Test","script":"TITLE: API-Test\nEGO klassisch\nLINE Hallo aus dem Studio."}'
```

Antwort: `{"job": "<id>"}`. Status unter `/api/jobs/<id>`; Ergebnis unter
`/media/<projekt-id>/final.mp4`.

## Beispiel

`python3 -m ralle_anim.rig_episode --id rig-drehbuch-test --force`

Ergebnis: `output/wildwechsel-rig-drehbuch-test.mp4` – 14,55 s,
1080 × 1920, 24 fps, H.264/AAC. Produktion:
`productions/rig-drehbuch-test/`.

## Grenzen / offene Aufgaben

- Das Rig ist eine feste Frontfigur; Kamerawinkel und Perspektive sind
  begrenzt. Für mehr Filmsprache fehlen weitere freigegebene Ansichten.
- Die Regie ist zeilenbasiert; ein freies Storyboard-Format (Szenen,
  Requisiten, Schnitt) ist noch offen.
- Die Piper-Stimme ist eine Teststimme, keine endgültige Besetzung.
- Kein automatischer Upload zu TikTok/YouTube; der Export bleibt lokal.
- Der Render läuft auf CPU; lange Folgen brauchen Zeit. Fortschritt und
  Abbruch sind im Job-System vorhanden, ein Resume nach Absturz noch nicht.
