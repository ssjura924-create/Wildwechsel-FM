# „Durch die Mattscheibe“ – Filmproduktion 2026-12-06

## Ergebnis

| Fassung | Datei | Länge | Format | Größe |
|---|---|---|---|---|
| Master/Delivery | `output/wildwechsel-ralle-durch-die-mattscheibe-24s-delivery.mp4` | 24,00 s | 1080 × 1920, 24 fps, H.264/AAC, 48 kHz Stereo | 30,8 MB |
| 15-s-Techniktest | `output/wildwechsel-ralle-techniktest-15s.mp4` | 15,00 s | wie oben | 15,6 MB |
| Mit Intro und Abspann | `output/wildwechsel-ralle-durch-die-mattscheibe-branded-29s.mp4` | 29,30 s | wie oben | 30,4 MB |
| Roh-Master | `output/wildwechsel-ralle-durch-die-mattscheibe-24s.mp4` | 24,00 s | wie oben, hohe Bitrate | 194 MB |

Die fertigen Fassungen liegen zusätzlich unter
`productions/ralle-tv-portal-film/` und sind in der mobilen Oberfläche unter
**Downloads** verlinkt. Die Dateien bleiben lokal; es wird nichts
veröffentlicht.

## Aufbau (24 s)

| Zeit | Bild | Ton |
|---|---|---|
| 0,0–6,4 | Realistische Platte `07`, Ralle auf dem Sofa, TV-Licht, Sog nach rechts | Raumton, TV-Flimmern, Sog-Pegel |
| 6,4–7,55 | Portal öffnet sich, Kreisel, Cartoon-Welt | Rausch-Peak, Portal-Sweep |
| 7,55–8,25 | Aufprall auf der Cartoon-Couch, Staub, Kamera-Shake | Aufprall, Feder, Staub |
| 8,25–9,35 | Nahaufnahme, Sternchen, benommener Blick | kleines Comedic-Sting |
| 9,35–10,05 | Zurück zur Halbtotalen | Übergang |
| 10,05–13,9 | Ralle steht auf, wackelt, schaut sich um | Schritte, Stoff, Raum |
| 13,9–17,15 | Deutscher Dialog „Na super. Jetzt bin ich auch noch gezeichnet.“ | lokale Piper-Stimme, Lippen-Timeline |
| 17,15–19,4 | Halbtotale, Reaktion | Musikbett, Raum |
| 19,4–21,35 | Freigegebene Winken-Pose, Kamera-Push | „Bis gleich.“, Ausklang |
| 21,35–24,0 | Abspannkarte | Musik-Ausklang |

## Figurenkonstanz

- Keine neu gezeichnete Figur. Verwendet werden ausschließlich freigegebene
  Raster-Dateien:
  - realistische Platte: `assets/ralle/realistic/07-real-couch.jpg`
  - Cartoon-Posen: `pose-3q`, `pose-couch`, `pose-idle`, `pose-wave`
  - Raum: `assets/ralle/backgrounds/living-room.jpg`
- Der stehende Ralle ist ein **Mesh** aus dem freigegebenen 3/4-Bild
  (`ralle_anim/mesh_character.py`, `mesh_rig.py`). Gesicht, Augen, Nase, Mund,
  Kapuze und Jacke bleiben Originalpixel; die Mimik entsteht durch lokale
  Warps, nicht durch ein neues Gesicht.
- Der Sog im Realbild ist ein lokaler `remap`-Warp auf der Platte. Der Aufprall
  nutzt die freigegebene Couch-Pose. Die Winken-Pose ist ein freigegebenes
  Pose-to-Pose-Sprite.
- Die alte Vektorfigur wird nicht importiert.

## Mimik und Lippen

- Der Mund ist Teil der Gesichtsfläche. `_jaw()` verschiebt die Muzzle-Region
  mit einer weichen Gauß-Gewichtung; negative Werte schließen den gezeichneten
  Smile, positive öffnen ihn. Kein aufgeklebter Mund.
- Die neun Viseme aus `assets/ralle/mouth-shapes/` werden für die Zeitliste
  verwendet (`VIS_MOUTH`), aber nicht als harte Sprechblasen über das Gesicht
  gelegt.
- Die Piper-Zeitliste liegt unter
  `productions/ralle-tv-portal-film/voice/lipsync.json`.
- Grenze: Ein vollständig geschlossener Mund ist im freigegebenen Smile nicht
  enthalten. Die aktuelle Lösung ist eine weiche Kieferbewegung; ein
  lippensynchroner, komplett geschlossener „M“-Mund bleibt offen (siehe
  offene Aufgaben).

## Ton

- Stimme: lokales Piper-Modell `models/voice.onnx` (deutsch), keine Cloud.
- Musik: prozedurales Synth-Bett; SFX: lokal erzeugte Rausch-, Klick-,
  Aufprall- und Feder-Geräusche.
- Messung der Delivery: **−18,6 LUFS integrated**, **−0,4 dBTP True Peak**.
- Kein externer Dienst, kein Abo, keine API.

## Rendern und Exportieren

```bash
# Einzelbild zur Kontrolle
python3 -m ralle_anim.film_short --still 14.8

# Kontaktbogen
python3 -m ralle_anim.film_short --contact

# Kompletten Film rendern (576 Frames, CPU)
python3 -m ralle_anim.film_short --render
# oder:
python3 - <<'PY'
from ralle_anim.film_short import render
print(render(force=True))
PY
```

Der Renderer schreibt zuerst die Frames und den Roh-Master, danach werden die
Delivery-Fassungen mit ffmpeg erzeugt. Der 15-s-Test ist ein Re-Encode der
ersten 15 s; die 29,3-s-Fassung kombiniert die vorhandenen Intro-/Outro-MP4s
aus `assets/intro/`.

## Qualitätssicherung

- `python3 -m unittest discover -s tests -v` → **42 Tests, 1 Skip, OK**.
- Neue Tests: `tests/test_film_short.py` prüft zehn Schlüsselbilder,
  Bildgröße, Farbtiefe, Winken-Alpha, Dialogzeit und Audio-Mix.
- `ffprobe` bestätigt 1080 × 1920, 24 fps, H.264 High, AAC 48 kHz Stereo,
  `+faststart`.
- Mobile Oberfläche: `/`, `/download/ralle-tv-portal-film/final.mp4`,
  `/download/ralle-tv-portal-film/techniktest-15s.mp4` und
  `/download/ralle-tv-portal-film/final-branded.mp4` antworten mit HTTP 200.
- Sichtprüfung: Kontaktbögen unter
  `output/wildwechsel-ralle-durch-die-mattscheibe-contact.jpg` und
  `productions/ralle-tv-portal-film/stills/`.

## Offene Aufgaben

1. **Echter geschlossener Mund**: Ein „M“-Visem braucht eine freigegebene
   geschlossene Muzzle-Zeichnung oder eine bessere, unsichtbare Retusche. Die
   aktuelle Kieferbewegung ist bewusst konservativ.
2. **Realbild-Acting**: Die realistische Platte hat keine offenen Augen und
   keine echten Körperposen. Der Sog ist ein Bildwarp; für eine längere Szene
   braucht es mehr freigegebene Real-Platten oder eine echte 3D-/Videoaufnahme.
3. **Aufstehen**: Der Übergang Couch → Stand ist ein Match-Cut mit Staub und
   Lichtblitz, keine vollständige Aufsteh-Animation.
4. **Gestik**: Der finale Wink ist ein freigegebenes Pose-Sprite. Für mehrere
   Gesten fehlen vollständige Ganzkörperposen mit Händen innerhalb des Panels.
5. **Stimme**: Eine dauerhafte Ralle-Stimme ist noch nicht vom Auftraggeber
   freigegeben; aktuell wird ein lokales Piper-Modell verwendet.
6. **Episodenarchiv**: `ralle_anim/series.py` und `productions/` speichern
   Projekte; ein durchsuchbares Figurengedächtnis mit Handlungssträngen ist
   noch auszubauen.
7. **Mobiles Rendern**: Die Oberfläche kann die fertigen Fassungen laden; ein
   eigener Button für genau diesen Film kann analog zum TV-Portal-Job ergänzt
   werden.
8. **Untertitel**: Keine eingebrannten Untertitel; eine SRT-/TikTok-Fassung ist
   für die nächste Iteration vorgesehen.

## Lizenzen und Kosten

- Eigenes Projekt: Ralle-Zeichnungen und Produktionscode.
- Piper: lokal, Open Source; das verwendete Stimmmodell ist nicht im
  Repository (siehe `models/README` bzw. `docs/free-tooling.md`).
- FFmpeg, Pillow, NumPy, OpenCV: lokal, Open Source.
- Keine kostenpflichtigen APIs, keine Cloud, keine Abonnements.
