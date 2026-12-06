# „Durch die Mattscheibe“ – 15-Sekunden-Rig-Test

Stand: 2026-12-06. Erster technischer Film, der das neue 2D-Cutout-Rig
vollständig durch eine Szene bewegt. Lokal, CPU-only, ohne bezahlte APIs.

## Ergebnis

| Datei | Zweck | Größe |
|---|---|---|
| `output/wildwechsel-ralle-tv-transition-15s.mp4` | Master, 1080 × 1920, 24 fps | 22 MB |
| `output/wildwechsel-ralle-tv-transition-15s-tiktok.mp4` | TikTok/Reels, ca. 6 Mbit/s | 8,6 MB |
| `output/wildwechsel-ralle-tv-transition-15s-youtube.mp4` | YouTube, ca. 12 Mbit/s | 17 MB |
| `output/wildwechsel-ralle-tv-transition-15s-branded.mp4` | mit Intro/Abspann, 20,30 s | 25 MB |
| `output/wildwechsel-ralle-tv-transition-15s-contact.jpg` | Kontaktbogen | 639 KB |

Alle drei MP4s wurden mit `ffmpeg -v error -i <datei> -f null -` fehlerfrei
dekodiert. Der Master hat exakt 15,00 s, H.264 High/yuv420p, AAC LC 48 kHz
Stereo.

Produktionsordner: `productions/ralle-tv-transition-rig/`
Szenenmodul: `ralle_anim/tv_transition.py`
Rig: `assets/ralle/rig2d/` (siehe `docs/rig2d.md`)

## Szene

Ralle steht in einem alten TV-Studio. Er geht hinein, begrüßt das Publikum,
wird vom Portal angesogen, verschwindet im Static und landet im
Zeichentrick-Wohnzimmer. Dort steht er auf, rappelt sich auf und verabschiedet
sich.

| Zeit | Bild | Technik |
|---|---|---|
| 0,0–1,5 s | Titel „Wildwechsel FM – Folge 02“ | Typo, Papierkorn |
| 1,5–4,9 s | Ralle läuft ins Studio, spricht | Rig-Laufzyklus, Kopf/Gesten, Viseme |
| 4,9–5,35 s | Schreck, Blick zum Portal | `surprised`, Arme öffnen |
| 5,35–6,25 s | Sog, Portalring, Schrumpfen | Skalierung, Ringe, Glow |
| 6,25–6,75 s | Static und Weißblitz | Rauschen, Blitz |
| 6,75–7,65 s | Fall ins Wohnzimmer | Fallkurve, Squash, Staub |
| 7,65–8,6 s | Aufprall, „Autsch“ | `sad`, Viseme, Staub |
| 8,6–11,9 s | Aufstehen, Jacke richten | `smug`, Arme, Squash-Aufbau |
| 11,9–14,0 s | „Bis zur nächsten Folge!“ | Dialoghaltung, Viseme |
| 14,05–15,0 s | Abspannkarte | Vollkarte, Typo, Fade |

## Ton

- Stimme: lokales Piper-Modell `de_DE-thorsten-high` (CC0), keine Cloud.
- Drei Zeilen, über `tools/lipsync_de.py` synthetisiert und zeitlich gelegt.
- Musik: prozedurale Synth-Fläche (vier Akkorde), keine Fremdmusik.
- SFX: Schritte, Portal-Whoosh, Static, Aufprall, Raumbrummen.
- Mischung: Stimme vorne, Musik unter Sprache abgesenkt, Loudness auf
  etwa −1,5 dBFS Spitze.

## Reproduzieren

```bash
export PATH="$HOME/.local/bin:$PATH"

# Stimme und Viseme (einmalig)
python3 - <<'PY'
from pathlib import Path
from tools.lipsync_de import build_timeline
build_timeline(
    ["Endlich wieder Wildwechsel FM!",
     "Autsch. Das war die Mattscheibe.",
     "Bis zur nächsten Folge!"],
    Path("productions/ralle-tv-transition-rig/voice"),
    model=Path("models/voice.onnx"),
    line_gap=4.0, intro=1.3, total=15.0,
)
PY

# Frames + MP4
python3 -m ralle_anim.tv_transition --force

# TikTok- und YouTube-Fassung
python3 -m ralle_anim.tv_transition --profiles

# Mit wiederverwendbarem Intro und Abspann
python3 -m ralle_anim.tv_transition --branded

# Kontaktbogen
python3 -m ralle_anim.tv_transition --contact
```

Ein einzelnes Kontrollbild:

```bash
python3 -m ralle_anim.tv_transition --still 8.2
```

## Behobene Fehler in dieser Runde

- **Kopf und Körper getrennt:** Der Kopf wurde mit einem zu niedrigen
  Alpha-Schnitt aus dem Körper geschnitten. Der Schnitt liegt jetzt bei
  `H * .36`; der Kopf schwebt nicht mehr.
- **Mund fehlte:** Der erste Mund-Patch lag zu hoch und überdeckte den
  Originalmund nicht. Anker und Patch sitzen jetzt auf dem Muzzle.
- **Zigarette im Bild:** Der `skeptical`-Kopf aus dem Ausdrucksbogen enthält
  eine Zigarette. Die Szene verwendet ihn nicht; für den trockenen Blick
  wird `smug` benutzt.
- **Realistische Platte mit zweitem Ralle:** Die erste Fassung blendete
  `07_Realistisch_Couch_Original.jpg` ein. Dort ist ein realistischer Ralle
  zu sehen. Die Platte ist jetzt aus der Szene entfernt; der Übergang nutzt
  nur Wohnzimmer, Static und Blitz.
- **Titel abgeschnitten:** Die Studio-Typo war zu groß. Sie ist auf 62 px
  reduziert und passt in den CRT-Rahmen.
- **Zeitachse veraltet:** Ein alter Frame-Lauf hatte noch die frühere
  Dialogzeit. Die zweite Hälfte wurde nach der finalen `lipsync.json` neu
  gerendert.
- **Abspann lag quer über dem Gesicht:** Die erste Karte war nur ein
  halbtransparentes Rechteck. Jetzt blendet eine vollflächige Karte das Bild
  ab; Titel und Text liegen mittig auf einer Papierkarte.

## Offene Aufgaben

- [ ] Freigabe der drei Kontrollbilder durch den Auftraggeber.
- [ ] Echte Intro-/Outro-Karte in die 15-s-Szene integrieren, ohne die
      technische Länge zu verändern (separate `final-branded.mp4`).
- [ ] Schulterlücken bei Armwinkeln über 35° schließen (Schulterkappe).
- [ ] Kiefer-/Augenlid-Ebenen für ausdrucksstärkere Mimik.
- [ ] Fortlaufende Handlungsdatenbank (Folgen, Running Gags, Continuity).
- [ ] Mobile Oberfläche um den Rig-Test-Knopf und die neuen Exporte erweitern.
- [ ] Weitere Alter-Egos als getrennte Rig-Varianten prüfen.
