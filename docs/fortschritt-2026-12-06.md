# Fortschritt 2026-12-06

## Erledigt

- **Bestehende Pipeline geprüft und Fehler behoben**
  - FFmpeg-Aufrufe hängen nicht mehr an stdin (`-nostdin`).
  - Lokaler FFmpeg-Fallback über `imageio-ffmpeg`, wenn kein System-FFmpeg
    installiert ist; Statusanzeige korrigiert.
  - Statik-Übergang im 15-s-Test ist jetzt eine sichtbare Retro-Karte
    („SIGNAL … / KANAL 02“) statt eines grauen Fehlerbilds.
  - Fallpose im 15-s-Test entschärft, damit Arme nicht vom Körper rutschen.

- **15-Sekunden-Techniktest**
  - `output/wildwechsel-ralle-tv-transition-15s.mp4`
  - 15,00 s, 1080 × 1920, 24 fps, H.264/AAC, 48 kHz Stereo
  - TikTok-/YouTube-Fassung und 20,30-s-Branded-Fassung neu exportiert.
  - Kontaktbogen: `output/wildwechsel-ralle-tv-transition-15s-contact.jpg`

- **Alter-Ego-Studio**
  - Sechs freigegebene Panels als Casting-Karten.
  - Eigene Stimme, Tempo, Haltung, Gestik, Mimik und Lippen pro Ego.
  - `output/wildwechsel-ralle-alter-ego-studio.mp4` (18,03 s) plus Profile.

- **Blinzeln**
  - `RigPose.blink`; Augenflächen werden im freigegebenen Kopf erkannt,
    mit einem Hautfeld abgedeckt und mit einer Lidlinie geschlossen.
  - Keine neue Figur, keine Neuziechnung.

- **iPhone-Drehbuch → Folge**
  - Neue Karte **Rig-Folge aus Drehbuch** in der mobilen Oberfläche.
  - API `POST /api/rig-episode`.
  - Beispiel `output/wildwechsel-rig-drehbuch-test.mp4` (14,55 s) plus
    TikTok-/YouTube-Fassung, Untertitel und Kontaktbogen.
  - Drehbuchsteuerung: `EGO`, `LINE`, `GESTURE`, `EXPRESSION`.

- **Director's Cut**
  - `output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4`
  - Intro + vorhandene TV-Portal-Szene + Abspann (29,30 s).
  - Produktion mit TikTok-/YouTube-Fassung, Thumbnail und Kontaktbogen.

- **Speicherung / Kontinuität**
  - `productions/series.json` um drei Folgen ergänzt.
  - Projekt-Metadaten, Thumbnails und Kontaktbögen der neuen Folgen werden
    versioniert; große MP4s bleiben lokal.

- **Dokumentation und Tests**
  - `docs/alter-ego-studio.md`
  - `docs/mobile-rig-episode.md`
  - `docs/delivery-directors-cut.md`
  - `python3 -m unittest discover -s tests -v` → 38 Tests OK, 1 Skip.
  - Alle neuen MP4s vollständig mit FFmpeg dekodiert.

## Offene Aufgaben

1. Endgültige deutsche Besetzung festlegen; Piper ist Teststimme.
2. Alter-Ego-Kostüme als echte Teil-Rigs freigeben.
3. Weitere freigegebene Ansichten für Kamerawinkel.
4. Storyboard-Format mit Szenen, Requisiten und Schnitt.
5. Episodenarchiv mit automatischer Kontinuitätsprüfung.
6. Mobile Oberfläche: Abbruch, Resume, Vorschau vor Vollrender.
7. Untertitel/Thumbnail automatisch pro Folge.
8. Menschliche Rechte-, Qualitäts- und Tonprüfung vor Veröffentlichung.

## Nicht verwendet

Keine kostenpflichtigen APIs, keine Cloud-Dienste, keine Abonnements.
Alle Stimmen, Musik, Effekte und Videos entstehen lokal auf der CPU.
