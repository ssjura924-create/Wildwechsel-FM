# Film V1 · Durch die Mattscheibe

Publishable 17,2-s-Fassung aus vorhandenem Ralle-Material. Keine neuen
Figuren, keine menschlichen Ersatzfiguren, keine Blitze, kein Morphing.

## Ansehen

- Film (bevorzugt):
  [`wildwechsel-ralle-durch-die-mattscheibe-17s.mp4`](wildwechsel-ralle-durch-die-mattscheibe-17s.mp4)
- 15-s-Exporttest:
  [`wildwechsel-ralle-mattscheibe-test-15s.mp4`](wildwechsel-ralle-mattscheibe-test-15s.mp4)
- Thumbnail: [`thumbnail.jpg`](thumbnail.jpg)
- Kontaktbogen: [`analysis/film-contact-1fps.jpg`](analysis/film-contact-1fps.jpg)
- Übergang: [`analysis/film-transition-contact-2fps.jpg`](analysis/film-transition-contact-2fps.jpg)
- 15-s-Kontakt: [`analysis/test-15s-contact-1fps.jpg`](analysis/test-15s-contact-1fps.jpg)

## Technik

- 1080 × 1920, 9:16, 24 fps, H.264/AAC, 17,21 s, `+faststart`
- Intro/Outro: vorhandene Karten
- Real: Originalmaster, 0–7,5 s, 9:16-Crop
- Schreck: bereits akzeptierter LTX-2.3-Clip
- Cartoon: freigegebene Couchszene, keine Neugenerierung
- Kosten: 0 Euro

## Dokumente

- [`manifest.json`](manifest.json) · Hashes, Segmente, QC
- [Visual Bible](../../docs/ralle-visual-bible-v1.md)
- [Storyboard](../../docs/storyboard-real-to-cartoon-v1.md)
- [Film-Doku](../../docs/film-durch-die-mattscheibe-v1.md)

## Reproduktion

```bash
/tmp/wwfm-venv/bin/python tools/build_visual_bible.py
/tmp/wwfm-venv/bin/python tools/build_film_v1.py
```
