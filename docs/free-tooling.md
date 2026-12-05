# Kostenlose Open-Source-Werkzeuge (Stand 2026-12-05)

Die aktive Pipeline läuft vollständig lokal auf CPU. Es werden keine
kostenpflichtigen APIs, Cloud-Dienste oder Abonnements verwendet.

| Zweck | Werkzeug | Lizenz | Einsatz |
|---|---|---|---|
| Bildverarbeitung / Compositing | Pillow | MIT-CMU | aktiv |
| Numerik / Masken / Farbe | NumPy | BSD-3-Clause | aktiv |
| Video/Audio-Schnitt | FFmpeg | LGPL/GPL je nach Build | aktiv |
| Deutsche Stimme | Piper + `de_DE-thorsten` | MIT (Tool/Modellkarte prüfen) | lokal, Modell separat |
| Schrift | DejaVu Sans | Bitstream Vera / freie Lizenz | aktiv |
| Oberfläche | Python-Standardbibliothek | PSF | aktiv |
| Zeichnungen | handgezeichnete Originale des Auftraggebers | Auftraggeberfreigabe | aktiv |

## Bewusst nicht integriert

- Cloud-TTS, Cloud-Video-Generatoren und kostenpflichtige APIs.
- Generische KI-Figurengeneratoren: Sie würden die freigegebenen Zeichnungen
  verändern und sind für die Charakterkonsistenz ungeeignet.
- Werkzeuge mit unklarer Lizenz oder Zwang zu kostenpflichtigen Kontingenten.

## Nächste sinnvolle Open-Source-Optionen

Diese sind **nicht** integriert und müssen vor einer Nutzung auf Lizenz,
Modellrechte und lokale Lauffähigkeit geprüft werden:

- Piper für weitere deutsche Stimmen (lokal, MIT).
- FFmpeg-Filter für Untertitel, Loudness und Social-Media-Profile.
- Freie Musik-/SFX-Sammlungen mit dokumentierter Lizenz (z. B. CC0), aber nur
  nach Rechteprüfung und mit Quellenangabe.

Die aktuelle Entscheidung lautet: **keine Figur neu generieren, keine
kostenpflichtigen Dienste, keine Cloud.** Die Zeichnungen bleiben unverändert.
