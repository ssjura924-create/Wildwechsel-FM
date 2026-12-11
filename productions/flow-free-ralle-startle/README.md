# Ralle Startle · freier LTX-2.3-Test

Kurzer, kostenlos generierter 2,13-s-Test: Ralle sitzt auf der Original-Couch,
der Fernseher flackert, er erschrickt sichtbar. Kein Sog, keine Verwandlung,
kein Schnitt, keine Diashow.

## Ansehen

- Final: [`ralle-startle-2.1s.mp4`](ralle-startle-2.1s.mp4)
- Kontaktbogen: [`analysis/contact-startle.jpg`](analysis/contact-startle.jpg)
- Original vs. Schreck-Peak:
  [`analysis/comparison-original-peak.jpg`](analysis/comparison-original-peak.jpg)

## Ergebnis

- 896 × 512, 24 fps, H.264/AAC, 2,13 s, `+faststart`
- Startframe: `input/start-7.5.png` aus
  `01_Original_Master/Original_Ralle_Wohnzimmer.mp4`
- Modell: `Lightricks/LTX-2-3` (LTX-2.3 Distilled 22B) über kostenloses
  Hugging-Face-ZeroGPU-Kontingent
- Kosten: 0 EUR; keine bezahlte API, kein Token, kein Abonnement
- Status: **vorläufig akzeptiert, Abnahme durch Auftraggeber offen**

## Verworfen

`attempts/ltx23-3s.mp4` wurde verworfen: Das Modell erzeugte ein Gähnen statt
eines Schrecks. Der Fehlversuch bleibt zur Nachvollziehbarkeit erhalten.

## Reproduktion

```bash
python3 -m venv /tmp/wwfm-venv
/tmp/wwfm-venv/bin/pip install gradio_client imageio-ffmpeg pillow numpy

/tmp/wwfm-venv/bin/python tools/generate_ltx23_i2v.py \
  --image productions/flow-free-ralle-startle/input/start-7.5.png \
  --prompt-file productions/flow-free-ralle-startle/prompt-startle.txt \
  --duration 2.5 --height 512 --width 896 --seed 31415 \
  --output productions/flow-free-ralle-startle/attempts/ltx23-startle-2.5s.mp4
```

Details und kritische Prüfung:
[`docs/flow-free-startle-2026-12-11.md`](../../docs/flow-free-startle-2026-12-11.md).
