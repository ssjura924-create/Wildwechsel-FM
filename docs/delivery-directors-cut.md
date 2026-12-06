# Director's Cut und Wiederverwendung von Intro/Abspann

**Stand:** 2026-12-06

## Ergebnis

`output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4`

- 29,30 s, 1080 × 1920, 24 fps, H.264 High/AAC stereo, `+faststart`
- Aufbau: freigegebenes Intro (`intro-9x16-v8-safe.mp4`, 2,6 s)
  + vorhandene TV-Portal-Szene (24,0 s)
  + freigegebener Abspann (`outro-9x16-v8-safe.mp4`, 2,7 s)
- Produktion: `productions/ralle-tv-portal-directors-cut/`
  mit `final.mp4`, `final-tiktok.mp4`, `final-youtube.mp4`,
  `thumbnail.jpg`, `contact.jpg`, `project.json`

## Warum

Die vorhandene 24-Sekunden-Szene ist die qualitativ stärkste
Real→Cartoon-Animation (realistische Platte, Sog, Aufprall, gezeichnetes Rig,
deutscher Dialog). Der Director's Cut setzt sie in die Serie ein, ohne die
Szene neu zu erfinden, und nutzt die bereits freigegebenen Bumper.

## Reproduzieren

```bash
python3 -m ralle_anim.delivery \
  productions/ralle-tv-portal/final-youtube.mp4 \
  output/wildwechsel-ralle-tv-portal-directors-cut-29s.mp4
```

`ralle_anim/delivery.py` prüft, dass Master, Intro und Abspann existieren,
und concateniert Bild und Ton. Alle drei Inputs müssen 1080 × 1920, 24 fps,
48 kHz Stereo sein.

## Offene Aufgaben

- Der Director's Cut ist noch nicht mit dem neuen Rig-Test gemischt; die
  TV-Portal-Szene nutzt die älteren Pose-Sprites.
- Für eine endgültige Folge braucht es eine freigegebene Besetzung und eine
  Freigabe der realistischen Platte als Übergang.
- TikTok/YouTube-Fassungen sind lokal erzeugt, aber nicht veröffentlicht.
