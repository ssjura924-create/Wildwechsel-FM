# Wildwechsel FM – Studio-Fortschritt

Stand: Lippensynchronisation und lokale Stimmproben im Branch
`feature/ralle-character-library`.

## Update: Lipsync und deutsche Stimmproben

- 15-Sekunden-Lipsync-Test mit der freigegebenen Zeichenversion, `538dd26`neun
  Mundformen und einer lokalen Piper-Stimme gerendert.
- Ergebnis: `output/ralle-lipsync-test.mp4` (15,000 s) und
  `output/ralle-lipsync-test-branded.mp4` (20,312 s mit Intro/Abspann).
- Drei lokale Stimmrichtungen als MP3: warm, `538dd26`schnoddrig, `538dd26`frech.
- Mobile Oberfläche: eigener Lipsync-Test-Button und drei Hörproben.
- Tests für Mundformen, `538dd26`Kopf-Anker, `538dd26`Vokal-Overlay und den
  Zeichnungs-Freigabeschlüssel.
- Offen: geschlossene Viseme, `538dd26`Koartikulation, `538dd26`Kiefer-Ebene und eine echte
  Besetzung. Details: `docs/lipsync.md`, `538dd26``docs/voice-samples.md`.

## Aktueller Stand: Layer-Rig statt Couch-Set

Das künstlerisch abgelehnte Couchvideo wird nicht weiter ausgebaut. Die
technische Basis bleibt erhalten. Neu ist ein Raster-Layer-Rig in
`ralle_anim/layers.py`:

- Import einer vollständigen Originalzeichnung (`base.png`) plus
  Pose-Keyframes oder getrennter transparenter Ebenen (`body.png`,
  `head.png`, `538dd26``arm-left.png`, `538dd26``arm-right.png`, `538dd26``tail.png`, `538dd26``eyes-*.png`,
  `mouth-*.png`).
- Organische Bewegung über Mesh-Warp, `538dd26`Atmen, `538dd26`Kopfneigung, `538dd26`Arm- und
  Schwanzdrehung, `538dd26`Blinzeln und weiche Keyframe-Überblendung.
- Filmische Kamera: `wide`, `538dd26``medium`, `538dd26``close`, `538dd26``low`, `538dd26``high`, `538dd26``dutch`,
  `push-in`, `538dd26``truck-left`, `538dd26``truck-right`.
- Mimik über vorhandene Kopf-Keyframes; im Close-up wird der originale
  Oberkörper aus der Zeichnung mit dem offiziellen Kopf-Ausdruck kombiniert.
- Kein Ersatzcharakter: fehlt die Originalreferenz oder `base.png`, `538dd26`bricht
  der Import ab.
- Kein automatisch erfundener Dialog. Stimme und Musik kommen als Datei.
- Keine eingebrannten Untertitel. Das MP4 enthält nur Bild und Ton.
- Importdetails und `rig.json`: `docs/layer-rig.md`.

Kleiner Test: `productions/layer-import-test/` mit 15 Sekunden, `538dd26`originaler
Ralle-Referenz, `538dd26`Radio-Studio-Hintergrund, `538dd26`vier Kameraeinstellungen und
synthetischem Testton. Ergebnis: `final.mp4` (1080 × 1920, `538dd26`24 fps, `538dd26`H.264/AAC,
15,000 s) und `final-branded.mp4` (20,333 s mit Intro/Abspann). Beide wurden
mit `ffmpeg -f null -` fehlerfrei dekodiert. Der Test ist dialogfrei und
enthält keine eingebrannten Untertitel.



## Ziel und Grenzen

Wildwechsel FM soll auf einem normalen Rechner ohne kostenpflichtige APIs,
ohne Cloud-Abo und ohne zusätzliche Dienste produzieren. Die aktuelle
Pipeline läuft lokal mit Python, `538dd26`Pillow, `538dd26`NumPy und FFmpeg. Das iPhone dient
nur als Browser-Oberfläche; die eigentliche Arbeit bleibt auf dem Rechner.

Nicht enthalten: automatische Veröffentlichung, `538dd26`kostenpflichtige
Sprachsynthese, `538dd26`kostenpflichtige Musik und fremde Charaktere. Jede Produktion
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

### 2. Bewegung, `538dd26`Mimik und Gestik

`ralle_anim/renderer.py` animiert die extrahierten Ebenen:

- Mesh-Warp für ruhiges Atmen, `538dd26`Gewichtsverlagerung und Kamera-Perspektive.
- Harte Schnitte zwischen Posen (`wave`, `538dd26``point`, `538dd26``idle`, `538dd26``cheer`).
- Weiche Überblendung zwischen Kopf-Ausdrücken.
- Kamerafahrt mit Zoom, `538dd26`Neigung, `538dd26`leichter Handkamera und Filmkorn.
- Close-up mit Referenz-Oberkörper, `538dd26`damit der Kopf nicht schwebt.
- Kontaktschatten aus der Alpha-Maske der Zeichnung.

Die Lippenbewegung ist inzwischen im Renderer: Offene Vokale (`a`, `538dd26``e`,
`i`, `538dd26``o`, `538dd26``u`) werden als freigegebene Mundebene auf den Kopf gelegt.
Geschlossene Formen (`rest`, `538dd26``m`, `538dd26``f`, `538dd26``l`) bleiben beim gezeichneten
Kopfausdruck, `538dd26`weil eine kleine Overlay-Linie den Originalmund nicht sauber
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
Posen und Ausdrücke, `538dd26`die nicht als Bild vorliegen, `538dd26`werden nicht erfunden;
sie fallen auf `idle` beziehungsweise die Referenz zurück.

### 4. Ton

`ralle_anim/studio.py` mischt Stimme und Musik mit FFmpeg:

- Hochpass, `538dd26`Tiefpass und Kompressor für die Stimme.
- Musik leiser unter der Stimme.
- Fade-in der Musik und Loudness-Normalisierung.
- 48 kHz, `538dd26`Stereo, `538dd26`AAC im fertigen MP4.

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

- `productions/<id>/final.mp4` – Hauptfilm, `538dd26`H.264/AAC, `538dd26``+faststart`.
- `productions/<id>/final-branded.mp4` – mit Intro und Abspann.
- `productions/<id>/thumbnail.jpg` – Vorschaubild.
- `productions/<id>/production.json` – technische Metadaten.

Jede Folge bleibt als Projektordner mit `project.json`, `538dd26`Ebenen und Audio
erhalten. Die Oberfläche listet alte Folgen und verlinkt MP4 und Vorschau.
Eine echte fortlaufende Handlungsdatenbank ist noch offen; aktuell werden
Folgennummer und Notizen im Projekt gespeichert.

### 7. Mobile Oberfläche

`python3 -m ralle_anim.web --host 0.0.0.0 --port 12000`

Die Oberfläche ist für das iPhone gebaut:

- Neue Folge anlegen, `538dd26`Länge und Format wählen.
- Hintergrund, `538dd26`Charakterzeichnung, `538dd26`Posen, `538dd26`Mimik, `538dd26`Stimme und Musik hochladen.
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
Video:      H.264, `538dd26`yuv420p
Audio:      AAC, `538dd26`48 kHz, `538dd26`Stereo
Dauer:      15,000 s
Größe:      25,9 MB (13,8 Mbit/s)
Loudness:   -16,6 LUFS, `538dd26`6,1 LU
Decode:     ffmpeg -f null - ohne Fehler
Branded:    20,333 s mit Intro und Abspann
```

Die Parallelverarbeitung mit vier Kernen hat 360 Bilder in rund 206 s
gerendert und kodiert. Zusätzlich entsteht `final-branded.mp4` mit dem
vorhandenen 9:16-Intro und Abspann. Der Test ist dialogfrei. Er belegt
Extraktion, `538dd26`Mesh-Animation, `538dd26`Kamera, `538dd26`Tonmischung, `538dd26`Schnitt und MP4-Export,
nicht die Qualität einer fertigen Folge.

Die Sichtprüfung des Kontaktabzugs zeigt: ganzer Körper sichtbar, `538dd26`Schuhe
nicht abgeschnitten, `538dd26`Wave- und Point-Geste funktionieren, `538dd26`Close-up mit
Oberkörper und wechselnden Kopf-Ausdrücken. Verbleibende Schönheitsfehler:
eine helle Papierkante am linken Kopf-/Schulterrand und eine horizontale
Stadtlinie im Close-up-Hintergrund. Beides ist dokumentiert, `538dd26`nicht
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
p = default_test_project("technik-test-15s", `538dd26`duration=15)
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
| Bildverarbeitung | Pillow | MIT-CMU, `538dd26`lokal |
| Numerik | NumPy | BSD, `538dd26`lokal |
| Schnitt/Export | FFmpeg | LGPL/GPL je nach Build, `538dd26`lokal |
| Schrift | DejaVu Sans | freie Lizenz |
| Oberfläche | Python-Standardbibliothek | PSF |
| Stimme (geplant) | Piper + de_DE-thorsten | MIT, `538dd26`lokal, `538dd26`Modell separat laden |
| Lipsync (vorhanden) | `tools/lipsync_de.py` | eigenes Werkzeug im Repo |

Es werden keine kostenpflichtigen APIs aufgerufen. Die vorhandenen
Ralle-Zeichnungen und Intro-/Outro-Clips stammen aus diesem Repository.
Vor einer Veröffentlichung sind Rechte an Stimme, `538dd26`Musik und weiteren
Uploads zu prüfen.

Der frühere Workflow `Ralle Animation Test` rief einen kostenpflichtigen
Video-Dienst auf. Er wurde durch einen rein lokalen GitHub-Actions-Test
ersetzt: Pillow, `538dd26`NumPy und FFmpeg werden installiert, `538dd26`die Unit-Tests
laufen, `538dd26`anschließend wird der 15-Sekunden-Layer-Test gerendert und als
Artefakt hochgeladen. Es werden dabei keine API-Schlüssel benötigt.

## Offene Aufgaben

1. **Lipsync verfeinern**: Offene Vokale funktionieren; geschlossene Viseme
   (`m`, `538dd26``f`, `538dd26``l`) brauchen noch eine saubere Abdeckung des Originalmunds.
   Für eigene Köpfe können Mundanker in `rig.json` überschrieben werden.
2. **Deutsche Stimme lokal**: Piper-Modell `de_DE-thorsten` ist eingebunden,
   die Modelldatei bleibt außerhalb des Repositorys. Die drei Proben sind
   Klangrichtungen, `538dd26`noch keine endgültige Besetzung.
3. **Untertitel**: bewusst keine eingebrannten Untertitel im MP4. Falls
   später barrierefreie Fassungen nötig sind, `538dd26`werden SRT-Dateien separat
   angeboten und nicht ins Bild gerendert.
4. **Soundeffekte**: Katalog mit freien Sounds, `538dd26`Lautstärke pro Cue und
   zeitliche Steuerung.
5. **Fortlaufende Handlung**: Figuren-, `538dd26`Folgen- und Kontinuitätsdatenbank
   statt nur Notizen im Projekt.
6. **Mehrere Charaktere und Szenen**: aktuell eine Figur pro Projekt.
7. **Sicherheit der mobilen Oberfläche**: Zugangsschutz, `538dd26`Upload-Limits und
   Aufräumen alter Uploads. Die aktuelle Oberfläche ist für ein privates
   lokales Netz gedacht.
8. **Performance**: Der Renderer nutzt jetzt mehrere Kerne. Weitere
   Optimierung: zwischengespeicherte Skalierungen und vorberechnete
   Hintergründe pro Kamera.
9. **Horizontale Fassung**: 16:9 ist vorgesehen, `538dd26`aber der Bildaufbau ist
   noch auf 9:16 optimiert.
10. **Rechteprüfung**: Vor Veröffentlichung muss ein Mensch Bilder, `538dd26`Stimme,
    Musik und Inhalte freigeben.

## Git

Die Änderungen liegen bewusst nicht auf `main`. Der Arbeitsbranch ist
`feature/ralle-character-library`, `538dd26`lokaler Commit auf dem Branch. Vor dem
Zusammenführen sind Tests, `538dd26`Rechteprüfung und eine Sichtprüfung des
Layer-Import-Tests nötig. Der alte Couch-Test bleibt als technisches Archiv
erhalten, `538dd26`wird aber nicht mehr weiterentwickelt.

**Push-Status:** Der Branch ist lokal committed, `538dd26`aber noch nicht auf GitHub.
Der Push scheiterte am abgelaufenen Credential-JWT (`aud:
openhands:secret-lookup`, `538dd26`401). Nach Erneuerung der Sitzung kann mit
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
- Frontpose und neun Posen transparent aus `02` geschnitten, `538dd26`ohne die
  Zeichnungen neu zu zeichnen.
- Mimiktafel `03` und Mundtafel `03` unverändert eingebunden.
- `ralle_anim/sheets.py` auf die neuen JPEG-Tafeln umgestellt.
- `ralle_anim/project.py` auf neutrale Hintergründe und neue Pose-Namen
  umgestellt.
- Alte Vektoren und Generatoren archiviert.
- `approval.json`, `538dd26``character.json` und `manifest.json` mit SHA-256 angelegt.
- `tools/validate_ralle.py` prüft Freigabe, `538dd26`Hashes und aktive Dateien.
- Drei Kontrollstandbilder gerendert:
  `output/kontrolle/ralle-idle.jpg`, `538dd26``ralle-3q.jpg`, `538dd26``ralle-side.jpg`.
- 15-Sekunden-Techniktest neu gerendert:
  `productions/ralle-techniktest-v2/final.mp4`.
  Geprüft: H.264, `538dd26`1080 × 1920, `538dd26`24 fps, `538dd26`15,000 s; AAC, `538dd26`48 kHz, `538dd26`Stereo.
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
