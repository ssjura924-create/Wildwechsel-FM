# Free-Flow-Test: Ralle erschrickt auf der Couch

Stand: 2026-12-11  
Branch: `feature/free-flow-ralle-startle`  
Budget: 0 Euro, keine bezahlten APIs, kein Abonnement

## 1. Analyse der erfolgreichen Referenz

Im Repository liegt kein separates Google-Flow-Projektarchiv. Die belastbare
visuelle Referenz ist der erfolgreiche Master:

- `01_Original_Master/Original_Ralle_Wohnzimmer.mp4`
- 910 × 512, 30 fps, 7,93 s, H.264 + AAC stereo
- ruhige, feste Kamera auf Augenhöhe; Ralle links-mittig, Fernseher rechts im
  Vordergrund
- warmes goldenes Fensterlicht, Staub in der Luft, praktische Lampe,
  Velours-Couch, Plattenregal, Poster und Requisiten
- realistische Fell-, Stoff- und Holzmaterialien; flache Tiefenschärfe
- eine durchgehende Einstellung ohne Schnitt; natürliche Mikrobewegungen,
  Atmen, Blinzeln, kleine Handgesten und Kopfdrehungen
- zurückhaltendes Spiel statt schneller Slapstick-Bewegung

Die Intro-/Outro-Dateien unter `assets/intro/` sind grafische 2-s-Karten und
keine Figurenreferenz. Der Master ist der Maßstab für Licht, Kamera,
Materialien und Bewegung.

Erfolgsfaktoren für die Fortsetzung:

1. ein unveränderter Originalframe als Anker,
2. genau eine klar lesbare Aktion pro Einstellung,
3. feste Kamera und gleiche Brennweite,
4. ruhige, natürliche Mikro-Performance,
5. identische Kleidung, Fellzeichnung, Raum und Lichtrichtung,
6. kein Schnitt, keine Diashow, kein Bildwarp.

## 2. Verwendetes kostenloses Werkzeug

- Space: `Lightricks/LTX-2-3`
- Modell: LTX-2.3 Distilled (22B), Image-to-Video mit Audio
- API: `/generate_video`
- Hardware: Hugging Face ZeroGPU, anonymes freies Kontingent
- Lizenz: LTX-2.x Community License; kommerzielle Nutzung ohne Kosten
  unter den Bedingungen der Lizenz. Keine bezahlte API, kein Token.
- Lizenzhinweis: <https://github.com/Lightricks/LTX-2>

Der Space liefert 896 × 512 bei 24 fps und eine AAC-Tonspur. Die Generierung
dauerte etwa 34 s. Es wurden keine kostenpflichtigen Dienste aufgerufen.

## 3. Anker und Prompt

Anker: `productions/flow-free-ralle-startle/input/start-7.5.png`  
SHA-256: `8fab014879326970d82b8b410c4aa4f478b03bbf3a857a1e76f4b953d61a3011`

Der erste Versuch mit `Original_Ralle_Anschlussbild.png` wurde verworfen: Das
Modell interpretierte den gesenkten Blick als Müdigkeit und erzeugte ein
Gähnen. Das ist keine Schreckreaktion.

Verwendeter Prompt: `productions/flow-free-ralle-startle/prompt-startle.txt`

Kern des Prompts:

> exact same adult raccoon Ralle, identical face, black bandit mask, cream
> muzzle, blue tracksuit with yellow chest band, same orange tufted couch,
> same television at screen right, locked-off camera. The TV flickers with a
> cold blue-white disturbance. Ralle reacts with a sharp involuntary startle:
> eyes snap wide open, ears flatten, head jerks back, shoulders snap upward,
> paws grip the cushion, mouth opens in a short startled gasp. Hold the
> startled expression. No yawn, no singing, no head roll, no closed eyes, no
> camera move, no cut.

## 4. Versuche und kritische Auswahl

| Versuch | Datei | Ergebnis | Entscheidung |
|---|---|---|---|
| 1 | `attempts/ltx23-3s.mp4` | schläft ein, gähnt, keine Störung am TV | **verworfen** |
| 2 | `attempts/ltx23-startle-2.5s.mp4` | wacht auf, TV-Flackern, weiter Blick, offener Mund, zurückweichen | **Ausgangsfassung** |
| Final | `ralle-startle-2.1s.mp4` | Schnitt vor der Entspannung; endet auf dem Schreck | **vorläufig akzeptiert** |

Der erste Versuch ist bewusst im Ordner `attempts/` erhalten, damit die
Ablehnung nachvollziehbar bleibt.

## 5. Qualitätskontrolle

Geprüft gegen den Originalframe und den Master:

- **Identität:** Gesichtsmaske, Augen, Schnauze, Ohren, Fellfarbe und
  Körperbau bleiben erhalten. Kein neuer Charakter.
- **Kleidung:** blauer Anzug, gelber Bruststreifen, rot-blaue Ärmelstreifen,
  gelbe Hosenstreifen und weißer Reißverschluss bleiben durchgehend.
- **Raum:** Couch, Fenster, Poster, Regal, Lampe, Tisch und TV-Rückseite
  bleiben an derselben Stelle.
- **Kamera:** feste Einstellung, kein Zoom, kein Schnitt, kein Schwenk.
- **Bewegung:** natürliches Aufwachen, Blinzeln, Zurückweichen und kurzer
  Schreck; keine Diashow, kein Papierpuppen-Effekt, kein Bildwarp.
- **Störung:** kaltes blau-weißes TV-Flackern rechts im Bild; kein Sog und
  keine Verwandlung.
- **Länge:** 2,13 s; innerhalb des Auftrags von 2–3 s.
- **Auflösung:** 896 × 512, 24 fps, H.264/AAC, `+faststart`.
- **Kontrollbilder:** `analysis/contact-startle.jpg`,
  `analysis/comparison-original-peak.jpg`

Restrisiken:

- Der Schreck-Peak ist gegenüber dem Original leicht breiter im Gesicht.
- Die Tonspur wurde nicht semantisch geprüft; sie ist die Modell-Tonspur und
  kann TV-Rauschen oder Atem enthalten.
- 896 × 512 statt 910 × 512; kein Beschnitt, nur die vom Space erzwungene
  Modellauflösung.
- Die Szene ist **noch nicht vom Auftraggeber abgenommen**. Deshalb wird die
  Handlung nicht erweitert.

## 6. Reproduktion

```bash
python3 -m venv /tmp/wwfm-venv
/tmp/wwfm-venv/bin/pip install gradio_client imageio-ffmpeg pillow numpy

/tmp/wwfm-venv/bin/python tools/generate_ltx23_i2v.py \
  --image productions/flow-free-ralle-startle/input/start-7.5.png \
  --prompt-file productions/flow-free-ralle-startle/prompt-startle.txt \
  --duration 2.5 --height 512 --width 896 --seed 31415 \
  --output productions/flow-free-ralle-startle/attempts/ltx23-startle-2.5s.mp4
```

Der Space ist ein freies ZeroGPU-Angebot. Bei ausgeschöpftem Tageskontingent
bricht der Aufruf ab; es wird nicht automatisch wiederholt und es entstehen
keine Kosten.

## 7. Offene Aufgaben

- Abnahme oder konkrete Korrektur des 2,1-s-Clips durch den Auftraggeber.
- Optional: Tonspur prüfen und bei Bedarf durch Original-Raumton ersetzen.
- Erst nach Abnahme: nächste Einstellung (Reaktion / Blick zum TV) anschließen.
- Keine Veröffentlichung, kein Merge nach `main`, keine neuen Kosten.
