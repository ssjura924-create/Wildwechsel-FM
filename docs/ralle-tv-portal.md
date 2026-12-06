# Ralle – „Durch die Mattscheibe“ (24-Sekunden-Pilot)

Stand: 2026-12-06. Lokale Produktion, CPU-only, ohne kostenpflichtige APIs,
ohne Cloud-Render und ohne zusätzliche Abos.

## Ergebnis

- Master: `output/wildwechsel-ralle-tv-portal-24s.mp4` (169 MB, 58,9 Mbit/s)
- TikTok/Reels: `output/wildwechsel-ralle-tv-portal-tiktok.mp4` (18 MB, 6,0 Mbit/s)
- YouTube: `output/wildwechsel-ralle-tv-portal-youtube.mp4` (35 MB, 12,0 Mbit/s)
- Format: 1080 × 1920 (9:16), 24 fps, H.264 High/AAC, exakt 24,00 s
- Untertitel: `productions/ralle-tv-portal/voice/captions.srt` (4 Blöcke)
- Kontaktbogen: `output/wildwechsel-ralle-tv-portal-contact.jpg`
- Produktionsordner: `productions/ralle-tv-portal/`
- Szenenmodul: `ralle_anim/tv_portal.py`
- Test: `tests/test_tv_portal.py` (3 Tests; kompletter Lauf: 28 Tests, 1 Skip)
- Mobile Oberfläche: Techniktest-Knopf **TV-Portal starten**, Galerie unter
  **Folgen** mit Video, MP4-Download, TikTok-/YouTube-Fassung und SRT.

## Export und Prüfung

```bash
python3 -m ralle_anim.tv_portal --profiles   # TikTok + YouTube aus dem Master
python3 -m ralle_anim.tv_portal --contact    # Kontaktbogen
```

Geprüft mit `ffmpeg -v error -i <datei> -f null -`: alle drei MP4s
dekodieren fehlerfrei. Streams: H.264 High, yuv420p, 1080 × 1920, 24 fps;
AAC LC, 48 kHz, Stereo. Der Schnelltest `--profiles` dauerte auf dieser
CPU etwa 73 s.

## Behobene Fehler in dieser Runde

- **Portal war weiß:** Ein transparentes Rechteck wurde direkt auf das
  RGBA-Bild gezeichnet; Alpha 0 wurde beim Konvertieren nach RGB zu Weiß.
  Ring und Blitz liegen jetzt auf einer eigenen Ebene und werden mit
  `alpha_composite` gemischt. Das Portal zeigt wieder Raum, Ring und Static.
- **Doppelter Mund bei Zorn/Trauer:** Der gezeichnete Viseme-Mund sitzt nur
  auf dem neutralen/smug-Kopf. Zorn- und Trauer-Kopf behalten ihren
  freigegebenen Originalmund; dadurch kein zweiter Mund.
- **Mund zu groß / Aufkleber-Optik:** kleinerer, weicherer Muzzle-Patch aus
  einer unscharfen Kopie statt flacher Hautfarbe; kleinere A/E/I/O/U-Formen
  mit Oberlippe, Zunge und Mundwinkelstrichen.
- **Lippensynchronisation:** `_viseme_at` ist jetzt gecacht; die Timeline
  wird nicht mehr pro Frame neu aus JSON gelesen.

## Szene

Ralle sitzt in seinem bestehenden Wohnzimmer vor dem Fernseher. Das Bild
kippt: Der Fernseher zieht ihn durch die Mattscheibe. Er landet im
Zeichentrick-Wohnzimmer, steht auf, richtet seine Trainingsjacke und
kommentiert trocken:

1. „Na super.“
2. „Kaum sitzt man einmal in Ruhe auf der Couch, zieht einen der Fernseher
   durch die Mattscheibe.“
3. „Und die Chips sind natürlich auch weg.“
4. „Danke auch, Fernseher.“

Der Witz ist die Kollision zweier Realitätsebenen: realistische Platte →
Cartoon-Welt. Der Schnitt ist bewusst hart; der Ton trägt die Pointe.

## Bildaufbau

| Zeit | Bild | Technik |
|---|---|---|
| 0,0–2,3 s | realistische Couch-Platte, TV-Licht, Staub | 2.5D-Mesh, Lichtflackern, Partikel |
| 2,3–2,7 s | Schreck-Nahaufnahme | vorhandene realistische Mimikplatte 09, kurzer Insert |
| 2,7–3,6 s | Sog, Verzerrung, CRT-Rahmen | remap-Pinch, RGB-Split, Speedlines |
| 3,6–4,2 s | Portal / Weißblitz | Ring, Static, Übergang |
| 4,2–5,3 s | Ralle fliegt durch den Raum | Pose-`run`-Sprite, Rotation, Bewegungsunschärfe |
| 5,3–7,8 s | Aufprall, Staub, benommene Nahaufnahme | approved Couch-Zeichnung 06 + Mimik |
| 7,8–10,4 s | Aufstehen, Jacke richten | Pose-idle/wave, Mesh, Aufsteh-Bewegung |
| 10,4–19,8 s | Dialog, trockene Mimik | approved Kopf-Expressions + gezeichnete Viseme |
| 19,8–21,8 s | Abschluss-Geste | Pose-idle/wave |
| 21,8–24,0 s | Abspannkarte | Typo, kein neuer Charakter |

## Charaktertreue

- **Cartoon-Ralle:** ausschließlich `assets/ralle/source/06_Cartoon_Couchszene.jpg`
  sowie die freigegebenen Pose-, Kopf- und Mundvorlagen.
- **Realistische Platte:** `07_Realistisch_Couch_Original.jpg` nur für die
  Übergangsszene; nicht als Cartoon-Referenz verwendet.
- **Schreck-Insert:** Kopf aus `09_Realistisch_Ansichten_Mimik.jpg`, nur
  Kopf/Hals, kein neues Design. Die abweichende Kleidung liegt außerhalb des
  Ausschnitts.
- **Keine** alte SVG-/Vektorfigur, kein neu gezeichneter Ralle, keine
  Lila-Kappe/kein Türkis-Trainingsanzug als Neudesign.
- Die approved Couch-Zeichnung enthält Ralles Arm am linken Rand. Für die
  stehende Pose wird ein rechter Bildausschnitt verwendet, in dem kein zweiter
  Ralle mehr sichtbar ist.

## Animation

- 24 fps, jede Frame neu komponiert; keine Standbild-Schwenks.
- Körper: Mesh-Warp (Atmung, Gewichtsverlagerung, Aufstehen), Pose-Crossfades.
- Gesicht: freigegebene Kopfformen, weiche Expressions-Crossfades.
- Lippen: Viseme aus der lokalen Piper-Zeitachse; auf dem neutralen/smug-
  Kopf wird der geschlossene Originalmund mit einem weichen Muzzle-Patch
  überdeckt und mit gezeichneten A/E/I/O/U-Formen neu getuscht. Zorn und
  Trauer behalten ihren approved Originalmund. So bleibt die Zeichnung
  erhalten, ohne doppelte Münder oder Aufkleber-Optik.
- Kamera: Handkamera-Drift, Aufprall-Shake, kein künstlicher Dauer-Zoom.
- Übergang: Pinch-Remap, RGB-Split, Scanlines, Portalring, Weißblitz.

## Ton

- Stimme: lokales Piper-Modell `de_DE-thorsten-high` (CC0), `models/voice.onnx`.
- Filter: Highpass/Lowpass, Präsenz-EQ, Kompressor, Loudnorm.
- Musik: kleine eigene Synth-Fläche, 4 Akkorde, keine Fremdmusik.
- SFX: Raumbrummen, TV-Static, Sog-Whoosh, Portal-Knistern, Aufprall,
  Couch-Knarren, Stoff-Rascheln, trockener Schlusstick.
- Alles prozedural mit NumPy; keine bezahlten Soundbibliotheken.

## Reproduzieren

```bash
export PATH="$HOME/.local/bin:$PATH"
python3 -m ralle_anim.tv_portal            # Audio + alle Frames + MP4
python3 -m ralle_anim.tv_portal --contact  # nur Kontaktbogen
python3 -m unittest tests.test_tv_portal -v
```

`ffmpeg` muss lokal vorhanden sein. Das Skript sucht es in `PATH` und unter
`~/.local/bin/ffmpeg`.

## Open-Source-Recherche (Auszug)

Geprüft am 2026-12-06; Lizenzen immer im jeweiligen Repository prüfen.

| Werkzeug | Rolle | Lizenz / Eignung |
|---|---|---|
| OpenToonz | 2D-Cutout/Traditional | frei, kommerzielle Nutzung laut Projektseite erlaubt; für spätere Rig-Verfeinerung |
| Synfig Studio | Vektor/Cutout | GPL-2.0-or-later; für Rig-Experimente geeignet |
| Pencil2D | Handzeichnung | GPL-2.0; für Zwischenzeichnungen |
| Krita | Malen/Animationsbögen | GPL-3.0; für neue approved Keyframes |
| Blender Grease Pencil | 2D/3D-Kamera | GPL; nur bei Bedarf, GPU nicht vorhanden |
| FFmpeg | Schnitt/Encoding | LGPL/GPL je Build; lokal bereits genutzt |
| Piper | lokale TTS | MIT; CPU-tauglich, deutsche Stimme vorhanden |
| Pillow / NumPy / OpenCV | Compositing/Warp | BSD/HPND, BSD, Apache-2.0 |
| ToonCrafter | KI-Interpolation | Code Apache-2.0, Gewichte laut Projekt CC BY-NC; **nicht** für kommerzielle Serie, zudem GPU |
| AnimateDiff | KI-Video | Code Apache-2.0, aber akademischer Rahmen/Checkpoint-Lizenzen; GPU; **nicht** eingesetzt |
| Wan 2.2 | Open-Weights-Video | Apache-2.0, aber großer GPU-Bedarf; **nicht** in dieser CPU-Produktion |

**Entscheidung:** Der belastbare CPU-Pfad ist ein 2D-Cutout-/Mesh-Rig mit
freigegebenen Rastervorlagen, lokalem TTS und FFmpeg. KI-Video wird nicht
eingesetzt, solange keine GPU und keine eindeutig kommerziell freigegebenen
Gewichte vorhanden sind.

## Bekannte Grenzen

- Die realistische Szene hat nur eine Platte; die Performance ist daher
  Sog/Insert/Shake, keine vollständige Körperanimation.
- Der Schreck-Insert nutzt eine andere realistische Mimikplatte (09). Nur
  Kopf/Hals sind sichtbar; die Kleidung ist nicht Teil des Bildes.
- Die approved Couch-Zeichnung ist perspektivisch fest; Aufstehen und
  Herumlaufen bleiben limitiert.
- Die Lippen sind stilisiert; für perfekte Mundinnenräume fehlen
  Lippen-/Zungen-Teilzeichnungen. Zorn und Trauer bewegen den Mund noch
  nicht frame-genau, weil dort der approved Originalmund erhalten bleibt.
- Musik ist ein Platzhalter-Bett, kein fertiger Serien-Song.

## Nächste Aufgaben

1. Charakterbogen mit 8–12 freigegebenen Posen und 6 Mundformen pro Alter-Ego.
2. Echtes 2D-Rig (OpenToonz/Synfig) für Arme, Beine, Jacke und Kinn.
3. Deutsche Stimmen je Alter-Ego (Piper-Modelle) und Voice-Bible.
4. Szenenparser: Drehbuch → Shot-Liste → Asset-Auswahl.
5. Wiederverwendbares Intro/Outro aus der approved Couch-Welt.
6. Mobile Oberfläche: vorhanden; als Nächstes echte iPhone-Home-Screen-
   Verknüpfung und Upload-Queue.
7. Folgenarchiv/Serienbibel für fortlaufende Handlungen.
8. Untertitel/Untertitelstil und Thumbnail-Generator (SRT vorhanden,
   Thumbnail wird aus dem fertigen Master gezogen).
