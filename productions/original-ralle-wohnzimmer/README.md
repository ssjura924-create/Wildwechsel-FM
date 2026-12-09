# Original Ralle · Wohnzimmer

Stand: 2026-12-09  
Branch: `feature/original-ralle-restore`

## Quellenlage

Im Projektordner lagen **zwei** Originalvideo-ZIPs:

- `Wildwechsel_Originalvideo_Teil_1.zip`
- `Wildwechsel_Originalvideo_Teil_2.zip`

Beide wurden in denselben Projektordner entpackt. Die Anleitung
`ORIGINAL_WIEDERHERSTELLEN.txt` nennt ausdrücklich genau diese beiden Teile.
Ein drittes ZIP war zum Zeitpunkt der Produktion nicht vorhanden.

## Lossless-Wiederherstellung

Die beiden Teile wurden **byteweise** konkateniert, nicht als MP4s
zusammengeschnitten und nicht neu gerendert:

```bash
python3 -c "from pathlib import Path; import hashlib; p=Path('01_Original_Master'); b=(p/'Original_Ralle_Wohnzimmer.mp4.part01').read_bytes()+(p/'Original_Ralle_Wohnzimmer.mp4.part02').read_bytes(); assert hashlib.sha256(b).hexdigest()=='fd6999edcdcdb9eb204a376549cddb65efbbfa8413fb23c8a852e204b5f32bf8'; (p/'Original_Ralle_Wohnzimmer.mp4').write_bytes(b); print('Original verified')"
```

Verifiziert:

```text
Original verified
SHA-256: fd6999edcdcdb9eb204a376549cddb65efbbfa8413fb23c8a852e204b5f32bf8
```

Der Master ist **byte-identisch** mit der wiederhergestellten Datei und wurde
nur kopiert, nicht verändert.

## Originalmaster

| Eigenschaft | Wert |
|---|---|
| Datei | `01_Original_Master/Original_Ralle_Wohnzimmer.mp4` |
| Dauer | 7,93 s |
| Video | H.264 High, 910 × 512, 30 fps, yuv420p, bt709 |
| Audio | AAC LC, 48 kHz, Stereo, 139 kbit/s |
| SHA-256 | `fd6999edcdcdb9eb204a376549cddb65efbbfa8413fb23c8a852e204b5f32bf8` |

## Produktion

Es wurde **keine Figur ersetzt, neu gezeichnet oder neu generiert**. Alle
Video-Pixel stammen aus dem Originalmaster. Für 9:16 wird das vollständige
Originalbild unverändert mittig eingesetzt; der Raum darüber und darunter ist
nur ein weichgezeichneter Ausschnitt desselben Originalbildes. Dadurch bleiben
Ralle und das Wohnzimmer vollständig sichtbar.

Bewusst **nicht** verwendet:

- die Zeichentrick-Ralle-Bibliothek,
- die alte Vektorfigur,
- das vorhandene Intro/Abspann mit Vektor-Ralle,
- KI-Video- oder Bildgenerierung.

## Deutsche Untertitel

Die Originaltonspur wurde lokal mit `faster-whisper` (small, CPU, int8)
transkribiert und manuell in zwei lesbare Zeilen geteilt:

```text
Na wunderbar.
Wieder den gleichen Kontostand wie gestern.
```

Die Untertitel liegen als separate SRT bei und sind **nicht eingebrannt**.

## Ausgaben

| Datei | Format | Zweck |
|---|---|---|
| `output/original-ralle-wohnzimmer-master.mp4` | 910 × 512, 30 fps | byte-identischer Originalmaster |
| `output/original-ralle-wohnzimmer-16x9.mp4` | 1920 × 1080, 30 fps | YouTube, vollständiges Bild |
| `output/original-ralle-wohnzimmer-9x16.mp4` | 1080 × 1920, 30 fps | TikTok/Reels, vollständiges Bild mit Blur-Rahmen |
| `output/original-ralle-wohnzimmer.srt` | SRT | deutsche Untertitel |
| `output/original-ralle-wohnzimmer-contact.jpg` | JPEG | Kontaktbogen |
| `output/original-ralle-wohnzimmer-thumbnail.jpg` | JPEG | Vorschaubild |

## Qualitätskontrolle

- Master-Hash stimmt mit der Anleitung überein.
- Alle drei MP4s wurden mit `ffmpeg -v error -i ... -f null -` vollständig
  dekodiert: **keine Fehler**.
- 9:16 und 16:9 sind 7,93 s lang, 30 fps, H.264/AAC.
- Kein Bild wurde gespiegelt, beschnitten oder durch eine andere Figur ersetzt.
- Der 9:16-Rahmen zeigt das komplette Originalbild; Ralle und das Wohnzimmer
  sind nicht angeschnitten.

## Offene Punkte

1. Ein drittes ZIP mit eventuellen Produktionsanweisungen fehlt weiterhin.
2. Ein Intro/Abspann aus dem vorhandenen Material wäre nur mit dem alten
   Vektor-Ralle möglich und wurde deshalb bewusst weggelassen.
3. Für eine längere Folge müsste weiteres Originalmaterial freigegeben werden;
   aus 7,93 s lässt sich keine neue Handlung erfinden, ohne Ralle zu ersetzen.
4. Eine manuelle Sichtprüfung der Untertitel durch den Auftraggeber ist sinnvoll.
