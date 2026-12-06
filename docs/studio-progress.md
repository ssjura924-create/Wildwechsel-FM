# Wildwechsel FM – Studio-Fortschritt

> Die älteren Abschnitte sind Projektgeschichte. Der aktuelle Stand ist der
> Abschnitt „2026-12-05 – Meilenstein v3“ am Ende dieser Datei.

Stand: Lippensynchronisation und lokale Stimmproben im Branch
`feature/ralle-character-library`.

## Update: Lipsync und deutsche Stimmproben

- 15-Sekunden-Lipsync-Test mit der freigegebenen Zeichenversion, neun
  Mundformen und einer lokalen Piper-Stimme gerendert.
- Ergebnis: `output/ralle-lipsync-test.mp4` (15,000 s) und
  `output/ralle-lipsync-test-branded.mp4` (20,312 s mit Intro/Abspann).
- Drei lokale Stimmrichtungen als MP3: warm, schnoddrig, frech.
- Mobile Oberfläche: eigener Lipsync-Test-Button und drei Hörproben.
- Tests für Mundformen, Kopf-Anker, Vokal-Overlay und den
  Zeichnungs-Freigabeschlüssel.
- Offen: geschlossene Viseme, Koartikulation, Kiefer-Ebene und eine echte
  Besetzung. Details: `docs/lipsync.md`, `docs/voice-samples.md`.

## Aktueller Stand: Layer-Rig statt Couch-Set

Das künstlerisch abgelehnte Couchvideo wird nicht weiter ausgebaut. Die
technische Basis bleibt erhalten. Neu ist ein Raster-Layer-Rig in
`ralle_anim/layers.py`:

- Import einer vollständigen Originalzeichnung (`base.png`) plus
  Pose-Keyframes oder getrennter transparenter Ebenen (`body.png`,
  `head.png`, `arm-left.png`, `arm-right.png`, `tail.png`, `eyes-*.png`,
  `mouth-*.png`).
- Organische Bewegung über Mesh-Warp, Atmen, Kopfneigung, Arm- und
  Schwanzdrehung, Blinzeln und weiche Keyframe-Überblendung.
- Filmische Kamera: `wide`, `medium`, `close`, `low`, `high`, `dutch`,
  `push-in`, `truck-left`, `truck-right`.
- Mimik über vorhandene Kopf-Keyframes; im Close-up wird der originale
  Oberkörper aus der Zeichnung mit dem offiziellen Kopf-Ausdruck kombiniert.
- Kein Ersatzcharakter: fehlt die Originalreferenz oder `base.png`, bricht
  der Import ab.
- Kein automatisch erfundener Dialog. Stimme und Musik kommen als Datei.
- Keine eingebrannten Untertitel. Das MP4 enthält nur Bild und Ton.
- Importdetails und `rig.json`: `docs/layer-rig.md`.

Kleiner Test: `productions/layer-import-test/` mit 15 Sekunden, originaler
Ralle-Referenz, Radio-Studio-Hintergrund, vier Kameraeinstellungen und
synthetischem Testton. Ergebnis: `final.mp4` (1080 × 1920, 24 fps, H.264/AAC,
15,000 s) und `final-branded.mp4` (20,333 s mit Intro/Abspann). Beide wurden
mit `ffmpeg -f null -` fehlerfrei dekodiert. Der Test ist dialogfrei und
enthält keine eingebrannten Untertitel.



## Ziel und Grenzen

Wildwechsel FM soll auf einem normalen Rechner ohne kostenpflichtige APIs,
ohne Cloud-Abo und ohne zusätzliche Dienste produzieren. Die aktuelle
Pipeline läuft lokal mit Python, Pillow, NumPy und FFmpeg. Das iPhone dient
nur als Browser-Oberfläche; die eigentliche Arbeit bleibt auf dem Rechner.

Nicht enthalten: automatische Veröffentlichung, kostenpflichtige
Sprachsynthese, kostenpflichtige Musik und fremde Charaktere. Jede Produktion
muss vor einer Veröffentlichung inhaltlich und rechtlich geprüft werden.

## Was jetzt funktioniert

### 1. Figuren aus Referenzzeichnungen

`ralle_anim/sheets.py` zerlegt die vorhandenen Zeichenbögen in einzelne
Posen und Kopf-Ausdrücke. Der Papierhintergrund wird von den Rändern aus
entfernt; Gesicht und weiße Schuhe bleiben erhalten. Die abgeleiteten
Dateien liegen unter `productions/<id>/derived/`.

Wichtig: Es wird keine generische Figur erzeugt. Die gesperrte
Ralle-Referenz `assets/ralle/reference/ralle-front.png` bleibt die
verbindliche Quelle. Eigene Figuren werden nur aus hochgeladenen
Zeichnungen verwendet.

### 2. Bewegung, Mimik und Gestik

`ralle_anim/renderer.py` animiert die extrahierten Ebenen:

- Mesh-Warp für ruhiges Atmen, Gewichtsverlagerung und Kamera-Perspektive.
- Harte Schnitte zwischen Posen (`wave`, `point`, `idle`, `cheer`).
- Weiche Überblendung zwischen Kopf-Ausdrücken.
- Kamerafahrt mit Zoom, Neigung, leichter Handkamera und Filmkorn.
- Close-up mit Referenz-Oberkörper, damit der Kopf nicht schwebt.
- Kontaktschatten aus der Alpha-Maske der Zeichnung.

Die Lippenbewegung ist inzwischen im Renderer: Offene Vokale (`a`, `e`,
`i`, `o`, `u`) werden als freigegebene Mundebene auf den Kopf gelegt.
Geschlossene Formen (`rest`, `m`, `f`, `l`) bleiben beim gezeichneten
Kopfausdruck, weil eine kleine Overlay-Linie den Originalmund nicht sauber
abdecken würde. Die Köpfe werden über das gedruckte WF-Abzeichen auf einen
gemeinsamen Anker ausgerichtet. Details und Grenzen: `docs/lipsync.md`.

### 3. Szenen aus dem Drehbuch

`ralle_anim/web.py` liest ein einfaches Regieformat:

```text
SHOT 0-4 wide
SHOT 4-8 medium
SHOT 8-12 close
GESTURE 4 wave
EXPRESSION 9 surprised
SHOT 12-15 wide
```

Ohne Regieanweisung werden vier Standardshots aus der Länge berechnet.
Posen und Ausdrücke, die nicht als Bild vorliegen, werden nicht erfunden;
sie fallen auf `idle` beziehungsweise die Referenz zurück.

### 4. Ton

`ralle_anim/studio.py` mischt Stimme und Musik mit FFmpeg:

- Hochpass, Tiefpass und Kompressor für die Stimme.
- Musik leiser unter der Stimme.
- Fade-in der Musik und Loudness-Normalisierung.
- 48 kHz, Stereo, AAC im fertigen MP4.

Für den Techniktest erzeugt `ralle_anim/testassets.py` ein synthetisches
Sprachsignal und eine einfache Musikspur. Das ist ausdrücklich kein Dialog
und keine echte deutsche Stimme.

### 5. Intro und Abspann

Die vorhandenen Clips unter `assets/intro/` werden automatisch an den
Anfang und das Ende gehängt. Das Ergebnis heißt `final-branded.mp4`. Die
Clips werden auf das Zielformat skaliert und auf 24 fps gebracht. Ohne
vorhandene Intro-/Outro-Dateien wird nur `final.mp4` erzeugt.

### 6. Export und Bibliothek

`produce()` erzeugt:

- `productions/<id>/final.mp4` – Hauptfilm, H.264/AAC, `+faststart`.
- `productions/<id>/final-branded.mp4` – mit Intro und Abspann.
- `productions/<id>/thumbnail.jpg` – Vorschaubild.
- `productions/<id>/production.json` – technische Metadaten.

Jede Folge bleibt als Projektordner mit `project.json`, Ebenen und Audio
erhalten. Die Oberfläche listet alte Folgen und verlinkt MP4 und Vorschau.
Eine echte fortlaufende Handlungsdatenbank ist noch offen; aktuell werden
Folgennummer und Notizen im Projekt gespeichert.

### 7. Mobile Oberfläche

`python3 -m ralle_anim.web --host 0.0.0.0 --port 12000`

Die Oberfläche ist für das iPhone gebaut:

- Neue Folge anlegen, Länge und Format wählen.
- Hintergrund, Charakterzeichnung, Posen, Mimik, Stimme und Musik hochladen.
- Drehbuch/Regie als Text eingeben.
- Vorschaubild rendern.
- Produktion starten und Fortschritt verfolgen.
- Fertige MP4s ansehen oder herunterladen.

Die Oberfläche veröffentlicht nichts. Sie speichert nur lokal.

## Technischer Test

Getestet wurde ein 15-Sekunden-Test mit:

- gesperrter Ralle-Referenz,
- extrahierten Posen und Kopf-Ausdrücken,
- Hintergrund `assets/ralle/backgrounds/night-skyline.png`,
- synthetischem Testton und Testmusik,
- vier Kameraeinstellungen.

Ergebnis nach erfolgreichem Lauf (gemessen mit `ffprobe` und `ffmpeg`):

```text
Datei:      productions/technik-test-15s/final.mp4
Auflösung:  1080 × 1920
Bildrate:   24 fps
Video:      H.264, yuv420p
Audio:      AAC, 48 kHz, Stereo
Dauer:      15,000 s
Größe:      25,9 MB (13,8 Mbit/s)
Loudness:   -16,6 LUFS, 6,1 LU
Decode:     ffmpeg -f null - ohne Fehler
Branded:    20,333 s mit Intro und Abspann
```

Die Parallelverarbeitung mit vier Kernen hat 360 Bilder in rund 206 s
gerendert und kodiert. Zusätzlich entsteht `final-branded.mp4` mit dem
vorhandenen 9:16-Intro und Abspann. Der Test ist dialogfrei. Er belegt
Extraktion, Mesh-Animation, Kamera, Tonmischung, Schnitt und MP4-Export,
nicht die Qualität einer fertigen Folge.

Die Sichtprüfung des Kontaktabzugs zeigt: ganzer Körper sichtbar, Schuhe
nicht abgeschnitten, Wave- und Point-Geste funktionieren, Close-up mit
Oberkörper und wechselnden Kopf-Ausdrücken. Verbleibende Schönheitsfehler:
eine helle Papierkante am linken Kopf-/Schulterrand und eine horizontale
Stadtlinie im Close-up-Hintergrund. Beides ist dokumentiert, nicht
versteckt.

Wiederholen:

```bash
python3 -m ralle_anim.web --host 0.0.0.0 --port 12000
# im Browser: Techniktest -> Techniktest starten
```

Oder direkt:

```bash
python3 - <<'PY'
from ralle_anim.project import default_test_project
from ralle_anim.studio import produce
p = default_test_project("technik-test-15s", duration=15)
print(produce(p))
PY
```

Prüfung:

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of json \
  productions/technik-test-15s/final.mp4
ffmpeg -v error -i productions/technik-test-15s/final.mp4 -f null -
```

## Freie und offene Werkzeuge

| Zweck | Werkzeug | Lizenz/Hinweis |
| --- | --- | --- |
| Bildverarbeitung | Pillow | MIT-CMU, lokal |
| Numerik | NumPy | BSD, lokal |
| Schnitt/Export | FFmpeg | LGPL/GPL je nach Build, lokal |
| Schrift | DejaVu Sans | freie Lizenz |
| Oberfläche | Python-Standardbibliothek | PSF |
| Stimme (geplant) | Piper + de_DE-thorsten | MIT, lokal, Modell separat laden |
| Lipsync (vorhanden) | `tools/lipsync_de.py` | eigenes Werkzeug im Repo |

Es werden keine kostenpflichtigen APIs aufgerufen. Die vorhandenen
Ralle-Zeichnungen und Intro-/Outro-Clips stammen aus diesem Repository.
Vor einer Veröffentlichung sind Rechte an Stimme, Musik und weiteren
Uploads zu prüfen.

Der frühere Workflow `Ralle Animation Test` rief einen kostenpflichtigen
Video-Dienst auf. Er wurde durch einen rein lokalen GitHub-Actions-Test
ersetzt: Pillow, NumPy und FFmpeg werden installiert, die Unit-Tests
laufen, anschließend wird der 15-Sekunden-Layer-Test gerendert und als
Artefakt hochgeladen. Es werden dabei keine API-Schlüssel benötigt.

## Offene Aufgaben

1. **Lipsync verfeinern**: Offene Vokale funktionieren; geschlossene Viseme
   (`m`, `f`, `l`) brauchen noch eine saubere Abdeckung des Originalmunds.
   Für eigene Köpfe können Mundanker in `rig.json` überschrieben werden.
2. **Deutsche Stimme lokal**: Piper-Modell `de_DE-thorsten` ist eingebunden,
   die Modelldatei bleibt außerhalb des Repositorys. Die drei Proben sind
   Klangrichtungen, noch keine endgültige Besetzung.
3. **Untertitel**: bewusst keine eingebrannten Untertitel im MP4. Falls
   später barrierefreie Fassungen nötig sind, werden SRT-Dateien separat
   angeboten und nicht ins Bild gerendert.
4. **Soundeffekte**: Katalog mit freien Sounds, Lautstärke pro Cue und
   zeitliche Steuerung.
5. **Fortlaufende Handlung**: Figuren-, Folgen- und Kontinuitätsdatenbank
   statt nur Notizen im Projekt.
6. **Mehrere Charaktere und Szenen**: aktuell eine Figur pro Projekt.
7. **Sicherheit der mobilen Oberfläche**: Zugangsschutz, Upload-Limits und
   Aufräumen alter Uploads. Die aktuelle Oberfläche ist für ein privates
   lokales Netz gedacht.
8. **Performance**: Der Renderer nutzt jetzt mehrere Kerne. Weitere
   Optimierung: zwischengespeicherte Skalierungen und vorberechnete
   Hintergründe pro Kamera.
9. **Horizontale Fassung**: 16:9 ist vorgesehen, aber der Bildaufbau ist
   noch auf 9:16 optimiert.
10. **Rechteprüfung**: Vor Veröffentlichung muss ein Mensch Bilder, Stimme,
    Musik und Inhalte freigeben.

## Git

Die Änderungen liegen bewusst nicht auf `main`. Der Arbeitsbranch ist
`feature/ralle-character-library`, lokaler Commit auf dem Branch. Vor dem
Zusammenführen sind Tests, Rechteprüfung und eine Sichtprüfung des
Layer-Import-Tests nötig. Der alte Couch-Test bleibt als technisches Archiv
erhalten, wird aber nicht mehr weiterentwickelt.

**Push-Status:** Der Branch ist lokal committed, aber noch nicht auf GitHub.
Der Push scheiterte am abgelaufenen Credential-JWT (`aud:
openhands:secret-lookup`, 401). Nach Erneuerung der Sitzung kann mit
`git push origin feature/ralle-character-library` fortgesetzt werden.

## 2026-12-05 – Umstellung auf freigegebene Originalzeichnungen (v2)

Der Auftraggeber hat die neuen handgezeichneten Vorlagen freigegeben. Die
frühere Vektorbibliothek und der daraus abgeleitete Cartoon-Entwurf sind
abgelehnt und aus der aktiven Pipeline entfernt. Sie liegen nur noch unter
`archive/rejected-vector-ralle/`.

### Erledigt

- `Wildwechsel_FM_Ralle_Vorlagen.zip` geprüft und entpackt.
- `01_Cartoon_Original.jpg` als verbindliche Hauptvorlage übernommen;
  `02–06` und `10` als Hilfsreferenzen; `07–09` separat als realistische Welt.
- Neue Rasterbibliothek `assets/ralle/{source,realistic,reference,poses,
  expressions,mouth-shapes,backgrounds}` angelegt.
- Frontpose und neun Posen transparent aus `02` geschnitten, ohne die
  Zeichnungen neu zu zeichnen.
- Mimiktafel `03` und Mundtafel `03` unverändert eingebunden.
- `ralle_anim/sheets.py` auf die neuen JPEG-Tafeln umgestellt.
- `ralle_anim/project.py` auf neutrale Hintergründe und neue Pose-Namen
  umgestellt.
- Alte Vektoren und Generatoren archiviert.
- `approval.json`, `character.json` und `manifest.json` mit SHA-256 angelegt.
- `tools/validate_ralle.py` prüft Freigabe, Hashes und aktive Dateien.
- Drei Kontrollstandbilder gerendert:
  `output/kontrolle/ralle-idle.jpg`, `ralle-3q.jpg`, `ralle-side.jpg`.
- 15-Sekunden-Techniktest neu gerendert:
  `productions/ralle-techniktest-v2/final.mp4`.
  Geprüft: H.264, 1080 × 1920, 24 fps, 15,000 s; AAC, 48 kHz, Stereo.
  Zusätzlich `final-branded.mp4` mit Intro/Abspann (20,333 s).

### Offen

- Sichtfreigabe der drei Kontrollstandbilder durch den Auftraggeber.
- Ganzkörper-Gesten aus `04` vollständig extrahieren; bei `02` sind bei
  `wave`/`point` die Hände am Panelrand beschnitten.
- Mimik-Köpfe der unteren `03`-Reihe größer zuschneiden.
- Endgültige deutsche Ralle-Stimme festlegen und versionieren.
- Fortlaufende Handlung / Episodenarchiv ausbauen.
- TikTok-/YouTube-Profile und Untertitelprüfung ergänzen.
- Realistischen Ralle (`07–09`) erst nach separater Freigabe einsetzen.

**Push-Status (2026-12-05, v2):** Der Branch
`feature/ralle-character-library` ist lokal committed. Ein Push zu GitHub war
in dieser Sitzung nicht möglich: `GITHUB_TOKEN` ist nicht gesetzt; die
vorhandenen `OH_GIT_CREDENTIAL_*`-Werte sind Secret-Lookup-JWTs
(`aud: openhands:secret-lookup`), kein GitHub-PAT. Es wurden keine
Zugangsdaten ausgegeben. Nach Erneuerung der GitHub-Berechtigung:
`git push -u origin feature/ralle-character-library`.

## 2026-12-05 – Meilenstein v3: spielbare Couch-Szene

### Freigabe und Gestaltung

- Weiterhin verbindlich: die handgezeichnete Vorlage
  `assets/ralle/source/01_Cartoon_Original.jpg` und die Hilfsreferenzen
  `02–06`/`10`.
- Keine neue Figur, keine Vektoren, kein erfundenes Aussehen. Die Couch-Szene
  setzt die freigegebene Couch aus `06` sowie die Mimiktafel aus `03` ein.
- Die realistischen Bilder `07–09` sind **weiterhin nicht** als Cartoon-Ralle
  freigegeben. Der Real→Cartoon-Test ist nur ein technischer Übergang und
  kein finales Charakterdesign.

### Neu implementiert

- `ralle_anim/couch_scene.py`: eigenständige 15-Sekunden-Couch-Szene mit
  Kamera-Keyframes, Fernbedienungs-Großaufnahme, TV-Insert, neun
  Mimik-Ausdrücken, Zwinkern, TV-Licht und lokalem Sounddesign.
- Die Couch-Szene nutzt ausschließlich die freigegebenen Pixel. Der Kopf wird
  aus der Mimiktafel ausgeschnitten, weich in den Raum geblendet und über
  einen vorhandenen Oberkörper gelegt; es wird kein Gesicht neu gezeichnet.
- `ralle_anim/motion.py`: Bewegungsgrundlage für Hinsetzen, Aufstehen und
  einen Zwei-Takt-Gehen/Rennen-Zyklus aus der freigegebenen `run`-Pose.
  Ein vollständiger Laufzyklus mit eigenen Kontakt-Keyframes bleibt offen.
- `ralle_anim/world_transition.py`: technischer CRT-Statik-Übergang zwischen
  realer und gezeichneter Welt.
- `tools/prepare_alter_egos.py`: schneidet die sechs **vorhandenen** Panels
  aus `05_Cartoon_Alter_Egos.jpg` aus, inventarisiert sie und erzeugt einen
  technischen Kontaktbogen. Es entstehen keine neuen Alter-Ego-Designs.
- `tools/make_voice_samples_v2.py`: drei lokale deutsche Stimmproben mit
  Piper, CC0-Modell `de_DE-thorsten-high`, ohne kostenpflichtige API.
  Der Text ist eine neutrale technische Stimmprobe, **kein Dialog**.

### Ergebnis: 15-Sekunden-Techniktest

Datei: `output/wildwechsel-ralle-couch-episode-01-15s.mp4`

Mit `ffprobe` geprüft:

- Video: H.264, 1080 × 1920, 24 fps, 15,000 s
- Audio: AAC, 48 kHz, Stereo
- Container: MP4 mit `+faststart`
- Decode-Test: `ffmpeg -f null -` ohne Fehler

Ablauf der Szene:

1. Ralle sitzt mit Chipstüte auf der Couch.
2. Die Kamera fährt zur Fernbedienung; eine freigegebene Hand drückt die
   Taste.
3. Der Fernseher startet, das TV-Bild wird als Insert gezeigt.
4. Ralle reagiert: neutral, verschmitzt, überrascht, lachend, stirnrunzelnd.
5. Kurzer TV-Static-Moment, dann zurück zur Couch.
6. Abspannfähiger Ausklang auf der Couch (Intro/Abspann separat vorhanden).

Kontrollbild: `output/ralle-couch-episode-01-contact.jpg`.
Die Vorschauen liegen unter `output/couch-preview-*.jpg`.
Die Einzelframes bleiben lokal unter
`productions/ralle-couch-episode-01/frames/` und werden nicht ins Repository
committet.

### Stimmproben (drei Richtungen)

- `productions/voice-samples-v2/ralle-stimme-warm-rau.mp3`
- `productions/voice-samples-v2/ralle-stimme-trocken-schnoddrig.mp3`
- `productions/voice-samples-v2/ralle-stimme-frech-hell.mp3`

Alle drei sind ca. 11,3 s lang, lokal erzeugt, ohne Dialog und ohne
kostenpflichtige Dienste. Metadaten:
`productions/voice-samples-v2/samples.json`.

### Alter Egos: technische Vorbereitung

`productions/alter-egos/manifest.json` enthält sechs Einträge mit
Quellkoordinaten und Vorschaudateien. Der Kontaktbogen
`output/kontrolle/alter-egos-technisch.jpg` zeigt nur die vorhandenen Panels.
Die finalen Alter-Ego-Designs und ihre Freigabe stehen noch aus.

### Real→Cartoon-Übergang

`output/ralle-welt-zeichentrick-uebergang-3s.mp4` ist ein 3-Sekunden-Test
(1080 × 1920, 24 fps, H.264/AAC). Er zeigt einen CRT-Statik-Wipe zwischen
`08_Realistisch_Portrait.jpg` und der gezeichneten Couch. **Nicht final**, weil
die realistische Figur nicht für die Serie freigegeben ist.

### Tests

`python3 -m unittest discover -s tests -v` – 25 Tests, 1 langsamer MP4-Test
standardmäßig übersprungen, keine Fehler. Neu geprüft werden unter anderem:

- lückenlose 15-Sekunden-Timeline,
- 1080 × 1920-Frames und zeitliche Veränderung,
- Fernbedienungs- und TV-Insert,
- exakt 15,000 s Stereo-Audio mit 48 kHz,
- drei dokumentierte Stimmproben,
- sechs Alter-Ego-Panels,
- Sitz-/Steh-Keyframes und Übergangsbild,
- Freigabe-Hashes der Originalzeichnungen.

### Bekannte Grenzen

- Die Mimik-Großaufnahmen sind bewusst weiche 2D-Cutouts; ein vollständig
  gemalter Oberkörper für jede Mimik fehlt noch.
- Die Hand in der Fernbedienungsaufnahme stammt aus der freigegebenen
  Point-Pose; sie ist kein neues Handdesign.
- Der Geh-/Laufzyklus ist eine technische Grundlage aus einer Pose, kein
  vollständiger animierter Lauf.
- Es gibt noch keine feste, abgenommene Ralle-Stimme; die drei Proben sind
  Auswahlmaterial.
- Die mobile Oberfläche rendert lokal, veröffentlicht aber nichts automatisch.
- Intro/Abspann sind vorhanden, aber noch nicht in diese Couch-Szene
  eingebunden.

### Nächste offene Aufgaben

1. Auftraggeber wählt eine der drei Stimmproben oder liefert eine Aufnahme.
2. Freigabe der Mimik-Cutouts und der Couch-Szene als Stilrichtung.
3. Eigene Lauf-/Geh-Keyframes aus der freigegebenen Figurensprache ergänzen.
4. Intro/Abspann automatisch an die Couch-Szene hängen.
5. Alter-Ego-Panels für kurze Auftritte animierbar machen, ohne sie
   umzuzeichnen.
6. Episodenarchiv und fortlaufende Handlung ausbauen.
7. TikTok-/YouTube-Profile (Bitrate, Untertitel, Thumbnail) ergänzen.
8. Vor Veröffentlichung: menschliche Rechte- und Qualitätsprüfung.

### Kosten und Lizenzen

Verwendet werden ausschließlich lokale Open-Source-Werkzeuge: Python,
Pillow, NumPy, FFmpeg und Piper. Das Piper-Modell ist CC0. Es gibt keine
kostenpflichtige API, kein Abonnement und keinen Cloud-Zwang. Musik und
Soundeffekte der Couch-Szene werden lokal synthetisiert.

### Nachtrag Git-Stand (2026-12-05)

Der Branch `feature/ralle-character-library` ist mit Commit `def02da`
(`Add Couch-Szene v3, Stimmen, Bewegungsgrundlage und Serienarchiv`) zu
GitHub gepusht. `main` wurde nicht verändert, es wurde kein Pull Request
angelegt und nichts veröffentlicht. Die MP4-Dateien bleiben wegen ihrer Größe
außerhalb von Git und werden separat geliefert.

### Nachtrag 2026-12-06 – „Durch die Mattscheibe“

Die 24-Sekunden-Szene `productions/ralle-tv-portal/` ist implementiert:
realistische Couch-Platte, Schreck-Insert, Sog/Portal, Cartoon-Aufprall,
Aufstehen, deutscher Piper-Dialog, gezeichnete Viseme, eigener Score und
prozedurale SFX. Der Master liegt als
`output/wildwechsel-ralle-tv-portal-24s.mp4` (1080 × 1920, 24 fps) vor.

Fertig geprüft sind außerdem die Lieferfassungen
`wildwechsel-ralle-tv-portal-tiktok.mp4` (18 MB, 6,0 Mbit/s) und
`wildwechsel-ralle-tv-portal-youtube.mp4` (35 MB, 12,0 Mbit/s), der
Kontaktbogen, die SRT-Untertitel und die Einbindung in die mobile
Oberfläche. Alle drei MP4s wurden mit FFmpeg vollständig dekodiert; der
komplette Testlauf meldet 28 Tests OK, 1 Skip. Details, Zeitleiste,
Lizenzprüfung und offene Aufgaben stehen in `docs/ralle-tv-portal.md`.

Wichtig: Die realistische Platte 07 und der Kopf aus 09 sind nur für diese
Übergangsszene verwendet; die Cartoon-Welt bleibt bei der freigegebenen
Couch-Zeichnung 06. Es wurde keine alte Vektorfigur und kein neues
Charakterdesign erzeugt.

### Nachtrag 2026-12-06 – Alter Egos, Director's Cut, iPhone-Drehbuch

Neu fertig:

- **Alter-Ego-Studio:** `output/wildwechsel-ralle-alter-ego-studio.mp4`
  (18,03 s, 1080 × 1920, 24 fps, H.264/AAC), TikTok-/YouTube-Fassung,
  Kontaktbogen. Sechs freigegebene Panels als Casting-Karten; Körper bleibt
  das Rig. Doku: `docs/alter-ego-studio.md`.
- **Director's Cut:** `output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4`
  (29,30 s), Intro + TV-Portal + Abspann; Produktion mit TikTok-/YouTube-
  Fassung, Thumbnail und Kontaktbogen. Doku: `docs/delivery-directors-cut.md`.
- **Drehbuchgesteuerte Folge:** `output/wildwechsel-rig-drehbuch-test.mp4`
  (14,55 s) aus fünf Zeilen und drei Alter Egos. Mobile Karte **Rig-Folge aus
  Drehbuch**, API `POST /api/rig-episode`. Doku:
  `docs/mobile-rig-episode.md`.
- **Blinzeln** im Rig: erkannte Augenflächen im freigegebenen Kopf, keine
  Neuziechnung; in 15-s-Test und Alter-Ego-Folge aktiv.
- **FFmpeg-Fallback:** `imageio-ffmpeg` wird genutzt, wenn kein System-FFmpeg
  vorhanden ist; Statusanzeige und alle neuen Renderer funktionieren damit.
- **15-s-Test überarbeitet:** neues Rig-Talking, Blinzeln, Statik-Karte
  „SIGNAL … / KANAL 02“ statt grauem Fehlerbild, weichere Fallpose; Profile
  und Branded-Fassung neu exportiert.

Prüfung: `python3 -m unittest discover -s tests -v` – 38 Tests OK, 1 Skip.
Alle drei neuen MP4s wurden mit FFmpeg vollständig dekodiert (H.264,
1080 × 1920, 24 fps; AAC 48 kHz Stereo).

### Nächste offene Aufgaben (Stand 2026-12-06)

1. Endgültige deutsche Besetzung festlegen; die Piper-Stimme ist Testmaterial.
2. Alter-Ego-Kostüme als echte Teil-Rigs freigeben (Kopf, Arme, Beine,
   Requisiten), nicht nur als Casting-Karten.
3. Weitere freigegebene Ansichten für Kamerawinkel und Perspektive.
4. Storyboard-Format mit Szenen, Requisiten und Schnitt (über Zeilen hinaus).
5. Episodenarchiv um automatische Kontinuitätsprüfung erweitern.
6. Mobile Oberfläche: Job-Abbruch, Resume, Vorschau vor dem Vollrender.
7. Untertitel und Thumbnail automatisch pro Folge erzeugen.
8. Vor Veröffentlichung: menschliche Rechte-, Qualitäts- und Tonprüfung.
