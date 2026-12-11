# Kurzfilm · Durch die Mattscheibe · V1

Stand: 2026-12-11  
Status: **plattformfähige Fassung, Abnahme durch den Auftraggeber offen**

## Ergebnis

- Datei: `productions/film-v1/wildwechsel-ralle-durch-die-mattscheibe-17s.mp4`
- 1080 × 1920, 9:16, 24 fps, H.264/AAC, 17,21 s, `+faststart`
- SHA-256: `28065da98d6d7c01980321d090439c5d405206b8e5b0ce53f7cb14955998f7e1`
- Thumbnail: `productions/film-v1/thumbnail.jpg`
- Kontaktbogen: `productions/film-v1/analysis/film-contact-1fps.jpg`
- Übergangskontrolle:
  `productions/film-v1/analysis/film-transition-contact-2fps.jpg`
- Quelle: ausschließlich vorhandenes Material plus der bereits akzeptierte
  kostenlose LTX-2.3-Schreck
- Kosten: 0 Euro, keine bezahlte API, kein Abonnement

## Technischer 15-s-Test

Zusätzlich zur 17,2-s-Fassung gibt es den verlangten kurzen Exporttest:

- Datei: `productions/film-v1/wildwechsel-ralle-mattscheibe-test-15s.mp4`
- exakt 15,00 s, 1080 × 1920, 24 fps, H.264/AAC, `+faststart`
- SHA-256: `3e335486dc1c9b810a77af95d3e772f78515bd22b74b27b19595063aebdb6e00`
- Kontaktbogen:
  `productions/film-v1/analysis/test-15s-contact-1fps.jpg`
- identische Schnittfolge, aber 5,5 s statt 7,5 s realer Ralle; der
  Abspann wird am Ende auf 15,00 s beschnitten.

Der 15-s-Test ist die Export- und Ablaufprüfung. Die 17,2-s-Fassung ist
der bevorzugte Schnitt, weil sie Ralles Reaktion vollständiger zeigt.

## Inhalt

Ralle sitzt in seinem Wohnzimmer. Der Fernseher steht der orange Couch
gegenüber. Eine kalte Bildstörung flackert; Ralle schreckt zurück. Im
Moment der Störung springt der Film über einen harten Match-Cut in die
gezeichnete 90er-Welt: gleicher TV-Static, gezeichnete Reaktion, kurzer
Lacher, vorhandener Abspann.

## Schnittliste

| Zeit | Teil | Quelle |
|---|---|---|
| 0,00–2,60 | Intro | `assets/intro/intro-9x16-v8-safe.mp4` |
| 2,60–10,10 | realer Ralle | `01_Original_Master/Original_Ralle_Wohnzimmer.mp4`, 0–7,5 s |
| 10,10–12,23 | Schreck | `productions/flow-free-ralle-startle/ralle-startle-2.1s.mp4` |
| 12,23–12,53 | TV-Insert | Crop aus dem Schreck, 1,8–2,1 s |
| 12,53–12,83 | gezeichneter Static | `output/wildwechsel-ralle-couch-episode-01-15s.mp4`, 11,30–11,60 s |
| 12,83–13,48 | gezeichneter Schreck | gleiche Quelle, 9,35–10,00 s |
| 13,48–14,28 | gezeichneter Lacher | gleiche Quelle, 10,00–10,80 s |
| 14,28–16,99 | Outro | `assets/intro/outro-9x16-v8-safe.mp4` |

## Qualitätskontrolle

**Bestanden**

- Ralle bleibt im realistischen Teil der Original-Ralle: Fellmaske,
  Schnauze, Bernsteinaugen, blauer Anzug mit Gelbstreifen, keine neue
  Kleidung.
- Cartoon-Teil verwendet ausschließlich die freigegebene 90er-Referenz.
- Couch und TV stehen sich gegenüber; Grundriss im Visual Bible.
- Übergang ist ein harter Schnitt über TV-Static, keine Blitze, kein
  Morphing, kein TV-Sog.
- Keine menschlichen Ersatzfiguren, keine neuen Charaktere.
- 9:16, 1080 × 1920, 24 fps, AAC 48 kHz stereo, `+faststart`.
- Audio: diegetischer Originalton, auf ca. −18 LUFS integriert; kein
  Clipping (True Peak ca. −1,5 dBTP).

**Grenzen**

- Der realistische Teil ist ein 9:16-Crop; links/rechts fehlt ein Teil des
  16:9-Masters. Die Originaldatei bleibt unverändert.
- Die freigegebene Cartoon-Ralle trägt den etablierten Blau/Pink/Türkis-
  Anzug; das ist die bestehende 90er-Designsprache, keine neue Erfindung.
- Kein Dialog, kein neues Lipsync. Der Film ist ein visueller Übergang.
- Tonspur wurde nicht semantisch transkribiert.
- Keine Veröffentlichung ohne Freigabe; keine Uploads, keine bezahlten
  Generierungen.

## Offene Aufgaben

- [ ] Auftraggeber-Abnahme von Visual Bible V1 und Storyboard V1.
- [ ] Entscheidung, ob die 17,2-s- oder die 15,0-s-Fassung veröffentlicht
  wird.
- [ ] Deutsche Dialogfassung mit freier Stimme (Piper) und geprüfter
  Lippenanimation (Rhubarb); noch nicht in diesem Film.
- [ ] Musik/SFX-Feinschnitt, sobald eine Dialogszene freigegeben ist.
- [ ] Optionaler 16:9-Master für YouTube; aktuell ist die Fassung 9:16.
- [ ] Film in der mobilen Oberfläche als eigenen Download verlinken.

## Reproduktion

```bash
python3 -m venv /tmp/wwfm-venv
/tmp/wwfm-venv/bin/pip install imageio-ffmpeg pillow

/tmp/wwfm-venv/bin/python tools/build_visual_bible.py
/tmp/wwfm-venv/bin/python tools/build_film_v1.py
```

Das Skript nutzt nur lokale Dateien. Es ruft keine API und kein bezahltes
Modell auf.
