# Wildwechsel FM

Produktionssoftware für die deutschsprachige Zeichentrickserie **Wildwechsel FM**
mit Ralle, dem Waschbären. Ziel: freigegebene Zeichnungen, Mimik, Gestik,
deutsche Stimmen, Szenen und MP4-Export lokal verbinden.

**Status:** technischer Stand 2026-12-06, Meilenstein v4. Die vom Auftraggeber
freigegebenen Originalzeichnungen sind die einzige aktive Ralle-Referenz.
Keine kostenpflichtigen APIs, keine Cloud-Dienste, keine Abonnements.

## Aktuelle Ralle-Bibliothek (v2, freigegeben)

Verbindlich ist `assets/ralle/source/01_Cartoon_Original.jpg`. Die Pipeline
schneidet die vorhandenen Panels aus und bewegt diese Pixel; sie zeichnet Ralle
nicht neu und verändert die Zeichnungen nicht.

| Datei | Rolle |
|---|---|
| `source/01_Cartoon_Original.jpg` | verbindliche Hauptvorlage |
| `source/02–06`, `source/10` | Ansichten, Mimik, Animation, Alter Egos, Couch, Orientierung |
| `realistic/07–09` | realistische Welt, **separat** und nicht für Cartoon-Ralle freigegeben |
| `reference/ralle-front.png` | transparente Frontpose aus `02` |
| `poses/pose-*.png` | transparente Posen aus `02` |
| `expressions/`, `mouth-shapes/` | unveränderte Mimik- und Mundtafeln |

- Freigabe/Hashes: `assets/ralle/approval.json`
- Aktive Dateien/Hashes: `assets/ralle/manifest.json`
- Charakter-Spec: `assets/ralle/character.json`
- Doku: `assets/ralle/README.md`, `docs/free-tooling.md`

Die alte, abgelehnte Vektorfigur liegt ausschließlich unter
`archive/rejected-vector-ralle/` und wird von der aktiven Pipeline nicht mehr
geladen.

## Prüfen und Kontrollbilder

```bash
python3 -m pip install -r requirements.txt
python3 tools/validate_ralle.py
python3 tools/render_reference_stills.py
```

`render_reference_stills.py` erzeugt drei Kontrollstandbilder aus den
freigegebenen Posen:

- `output/kontrolle/ralle-idle.jpg` (Front / Idle)
- `output/kontrolle/ralle-3q.jpg` (Dreiviertelansicht)
- `output/kontrolle/ralle-side.jpg` (Seitenansicht)

Die Standbilder sind reine Kompositionen der Originalzeichnungen. Sie dienen
der Abnahme, nicht als neues Charakterdesign.

## 15-Sekunden-Techniktest (v2)

Der Test verwendet die neuen Originalzeichnungen, lokale Testtöne, die
Raster-Layer-Animation und den MP4-Export:

```bash
python3 - <<'PY'
from ralle_anim.project import default_layer_project
from ralle_anim.studio import produce
print(produce(default_layer_project("ralle-techniktest-v2", duration=15)))
PY
```

Ergebnis:

- `productions/ralle-techniktest-v2/final.mp4` – 1080 × 1920, 24 fps,
  H.264/AAC, 15,000 s
- `productions/ralle-techniktest-v2/final-branded.mp4` – mit vorhandenem
  Intro/Abspann, 20,333 s
- `productions/ralle-techniktest-v2/thumbnail.jpg`
- `productions/ralle-techniktest-v2/production.json`

Der Test enthält keinen Dialog und keine eingebrannten Untertitel. Geprüft mit
`ffprobe`: Video H.264, 1080 × 1920, 24 fps; Audio AAC, 48 kHz, Stereo.

## Couch-Szene v3 (15 Sekunden)

Die eigenständige Couch-Szene liegt in `ralle_anim/couch_scene.py` und nutzt
nur die freigegebenen Zeichnungen:

```bash
# Vorschau-Standbild
python3 -m ralle_anim.couch_scene --still 8.0
# Kontaktbogen
python3 -m ralle_anim.couch_scene --contact
# Kompletter MP4-Export
python3 -m ralle_anim.couch_scene --render --workers 4
```

Ergebnis: `output/wildwechsel-ralle-couch-episode-01-15s.mp4`
(1080 × 1920, 24 fps, H.264/AAC, 15,000 s, `+faststart`).
Kontrollbild: `output/ralle-couch-episode-01-contact.jpg`.
Details und offene Punkte: `docs/studio-progress.md`.

Drei lokale Stimmproben ohne Dialog:

- `productions/voice-samples-v2/ralle-stimme-warm-rau.mp3`
- `productions/voice-samples-v2/ralle-stimme-trocken-schnoddrig.mp3`
- `productions/voice-samples-v2/ralle-stimme-frech-hell.mp3`

Technischer Real→Cartoon-Übergang (nicht final, realistische Figur nicht
freigegeben): `output/ralle-welt-zeichentrick-uebergang-3s.mp4`.

## TV-Portal · „Durch die Mattscheibe“ (24 Sekunden)

Die aktuelle Szene liegt in `ralle_anim/tv_portal.py` und
`productions/ralle-tv-portal/`. Ralle sitzt zunächst in der realistischen
Couch-Platte, wird vom Fernseher angesogen, landet im Cartoon-Wohnzimmer und
kommentiert den Vorfall auf Deutsch. Enthalten sind Schreck-Insert,
Sog-/Portal-Übergang, Aufprall, Aufstehen, gezeichnete Viseme, lokale
Piper-Stimme, eigener Score, prozedurale SFX und ein 9:16-Master.

```bash
export PATH="$HOME/.local/bin:$PATH"
python3 -m ralle_anim.tv_portal
python3 -m ralle_anim.tv_portal --profiles   # TikTok + YouTube
python3 -m ralle_anim.tv_portal --contact
python3 -m unittest tests.test_tv_portal -v
```

Ergebnis: `output/wildwechsel-ralle-tv-portal-24s.mp4` (Master),
`...-tiktok.mp4` (18 MB, 6,0 Mbit/s), `...-youtube.mp4` (35 MB,
12,0 Mbit/s), Kontaktbogen und SRT. In der mobilen Oberfläche gibt es dafür
den Knopf **TV-Portal starten** unter „Techniktest“; unter **Folgen** stehen
Video, MP4-Download, TikTok-/YouTube-Fassung und Untertitel bereit.

Wichtig: Die realistische Platte `07` und der Kopf aus `09` werden hier nur für
die Übergangs-/Schrecksekunde verwendet, nicht als Cartoon-Referenz. Die
Cartoon-Welt bleibt vollständig bei der freigegebenen Couch-Zeichnung `06`.
Details und Lizenzprüfung: `docs/ralle-tv-portal.md`.

## „Durch die Mattscheibe“ · Rasterfilm (24 Sekunden)

Der aktuelle Film liegt in `ralle_anim/film_short.py` und
`productions/ralle-tv-portal-film/`. Er verwendet **keine neu gezeichnete
Figur**: realistische Platte `07`, die freigegebenen Posen `pose-couch`,
`pose-idle` und `pose-wave`, das 3/4-Mesh für den stehenden Ralle sowie den
freigegebenen Raum. Der Sog ist ein lokaler Bildwarp, der Aufprall ein
Pose-Sprite, die Mimik eine Kieferdeformation der Originalzeichnung.

```bash
python3 -m ralle_anim.film_short --still 14.8
python3 -m ralle_anim.film_short --contact
python3 -m ralle_anim.film_short --render
python3 -m unittest tests.test_film_short -v
```

Ergebnis:

- `output/wildwechsel-ralle-durch-die-mattscheibe-24s-delivery.mp4`
  (24,00 s, 1080 × 1920, 24 fps, H.264/AAC, 30,8 MB)
- `output/wildwechsel-ralle-techniktest-15s.mp4` (15,00 s, 15,6 MB)
- `output/wildwechsel-ralle-durch-die-mattscheibe-branded-29s.mp4`
  (29,30 s mit vorhandenem Intro/Abspann, 30,4 MB)

Die Dateien sind in der mobilen Oberfläche unter **Downloads** verlinkt.
Details, Zeitplan, Tonmessung und offene Punkte:
`docs/film-durch-die-mattscheibe.md`.

## Originalmaterial-Kurzfilm V1 · „Durch die Mattscheibe“

Unabhängiger 17,2-s-Schnitt aus dem realistischen Originalmaster, dem bereits
abgenommenen kostenlosen LTX-2.3-Schreck und der freigegebenen Couch-Szene.
Der 15,00-s-Exporttest liegt daneben. Keine neuen Figuren, keine Blitze, kein
Morphing, TV gegenüber der Couch.

- Film:
  `productions/film-v1/wildwechsel-ralle-durch-die-mattscheibe-17s.mp4`
- 15-s-Test:
  `productions/film-v1/wildwechsel-ralle-mattscheibe-test-15s.mp4`
- Thumbnail und Kontaktbögen: `productions/film-v1/`
- Verbindliche Referenz: `docs/ralle-visual-bible-v1.md`
- Übergangs-Storyboard: `docs/storyboard-real-to-cartoon-v1.md`
- Fertigungsdoku: `docs/film-durch-die-mattscheibe-v1.md`
- Kostenlose OSS-Prüfung: `docs/oss-tools-free-2026-12-11.md`

## Alter-Ego-Studio (18 Sekunden)

Sechs freigegebene Alter-Ego-Panels werden als Casting-Karten eingesetzt; der
Körper bleibt das 2D-Rig. Jede Persönlichkeit hat eigene Stimme, Tempo,
Haltung, Gestik, Mimik und Lippenbewegung:

```bash
python3 -m ralle_anim.ego_studio --force
python3 -m ralle_anim.ego_studio --profiles
python3 -m ralle_anim.ego_studio --contact
```

Ergebnis: `output/wildwechsel-ralle-alter-ego-studio.mp4` (18,03 s,
1080 × 1920, 24 fps, H.264/AAC), dazu TikTok-/YouTube-Fassung und
Kontaktbogen. Doku: `docs/alter-ego-studio.md`.

## Director's Cut (29 Sekunden)

Freigegebenes Intro + vorhandene TV-Portal-Szene + freigegebener Abspann:

```bash
python3 -m ralle_anim.delivery \
  productions/ralle-tv-portal/final-youtube.mp4 \
  output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4
```

Ergebnis: `output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4`
(29,30 s, 1080 × 1920, 24 fps). Doku: `docs/delivery-directors-cut.md`.

## Drehbuch-Folge aus dem iPhone

Unter **Neue Folge → Rig-Folge aus Drehbuch** kann ein kurzes deutsches
Drehbuch eingegeben werden. `EGO` wechselt das Alter Ego, `LINE` erzeugt eine
lokale Stimme, `GESTURE` setzt eine Geste. Der Job läuft lokal und erscheint
unter **Folgen**:

```bash
python3 -m ralle_anim.rig_episode --id rig-drehbuch-test --force
```

Ergebnis: `output/wildwechsel-rig-drehbuch-test.mp4` (14,55 s).
API: `POST /api/rig-episode` mit `{"title": "...", "script": "..."}`.
Doku: `docs/mobile-rig-episode.md`.

## Mobile Oberfläche und lokales Studio

```bash
python3 -m ralle_anim.web --host 0.0.0.0 --port 12000
```

Die Oberfläche ist für das iPhone nutzbar. Sie startet Produktionen lokal und
veröffentlicht nichts automatisch. Eigene Bilder, Stimmen und Musik nur mit
geprüften Rechten hochladen.

## Lippensynchronisation

`tools/lipsync_de.py` erzeugt aus einer vorhandenen deutschen Aufnahme eine
Visem-Zeitliste; `ralle_anim/layers.py` überlagert die neun freigegebenen
Mundformen. Die alte Lipsync-Demo mit der abgelehnten Figur und dem alten Text
wurde aus `output/` entfernt und liegt nur unter `/tmp/wildwechsel-old-output/`.
Eine endgültige Ralle-Stimme ist noch nicht festgelegt; deshalb gibt es
bewusst keine neue Demo mit erfundenem Dialog. Details: `docs/lipsync.md`.

## Was bereits funktioniert

- gleichbleibende Figur über freigegebene Referenz und Posen
- Raster-Layer-Rig (`ralle_anim/layers.py`) mit Atmung, Schwanken, Kamera und
  Pose-Crossfades
- Mimik-Köpfe und neun Mundformen (offene Vokale werden überlagert)
- deutsche Piper-Stimme und Lipsync-Werkzeug (`tools/lipsync_de.py`)
- Szenen aus Regieanweisungen (`SHOT`, `GESTURE`, `EXPRESSION`, `VISEME`)
- Intro/Abspann über vorhandene MP4-Dateien
- lokaler Schnitt, Musikbett, Sounddesign und MP4-Export
- sechs Alter Egos mit eigener Stimme, Tempo, Mimik und Gestik
- Blinzeln im freigegebenen Kopf ohne Neuziechnung
- Drehbuchzeilen aus dem iPhone steuern eine komplette Rig-Folge
- Director's Cut aus Intro + Szene + Abspann
- Produktionsspeicherung unter `productions/`

## Offene Aufgaben

1. Freigabe der drei Kontrollstandbilder durch den Auftraggeber abwarten.
2. Mimik-Köpfe der unteren Reihe aus `03` bei Bedarf größer zuschneiden
   (aktuell nur für Ausdrucks-Cues vorbereitet).
3. Echte Piper-Stimme für Ralle aufnehmen/festlegen und dauerhaft als
   Charakterstimme versionieren.
4. Mehr Posen aus `04` als vollständige Ganzkörperposen extrahieren; bei
   `wave`/`point` sind die Hände am Panelrand beschnitten.
5. Fortlaufende Handlung und Figurengedächtnis als Episodenarchiv ausbauen.
6. TikTok-/YouTube-Exportprofile und Untertitelprüfung ergänzen.
7. Realistischen Ralle (`07–09`) nur für die ausdrücklich beauftragte
   Real→Cartoon-Übergangsszene verwenden; nicht als Cartoon-Referenz.

## Ältere Tests und Archive

Ältere Tests mit der abgelehnten Vektorfigur bleiben als technische Historie
erhalten, sind aber **nicht** die aktuelle Ralle-Referenz. Die alten Generatoren
`tools/ralle_library.py`, `tools/ralle_rig.py` und `tools/scene_couch.py`
liegen unter `archive/rejected-vector-ralle/`.

## Repository-Regeln

Das Repository ist öffentlich. Keine privaten Daten, Zugangsdaten oder
Aufnahmen ohne Veröffentlichungsrechte hochladen. Der Workflow veröffentlicht
nichts auf TikTok oder YouTube. Die Lippensynchronisation ist ein lokaler
2D-Test; eine echte 3D-Integration ist nicht enthalten.
