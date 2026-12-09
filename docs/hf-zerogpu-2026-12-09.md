# Hugging Face ZeroGPU – Issue #3, Meilenstein 09.12.2026

## Auftrag

Freie Hugging-Face-ZeroGPU-Spaces statt lokaler CUDA-Installation testen:

1. Priorität 1: `linoyts/LTX-2-3-First-Last-Frame`
2. Priorität 2: `zerogpu-aoti/wan2-2-fp8da-aoti-faster`

Zuerst ein 3–5-s-Test mit natürlicher Bewegung: Ralle erschrickt, klammert sich
an die Couch und wird zum TV gezogen. Figur, Outfit und Raum dürfen sich nicht
ändern. Keine kostenpflichtigen Dienste, keine Credentials in GitHub, keine
Veröffentlichung.

## Ergebnis

**Kein abgenommener Test.** Der einzige erzeugte MP4-Roh-Test ist abspielbar,
zeigt aber eine sichtbar driftende Figur und keine glaubwürdige TV-Sog-Sequenz.
Er wird deshalb ausdrücklich nur als **verworfener technischer Roh-Test**
dokumentiert, nicht als fertige Animation.

- Roh-Test (456 KB, 3,56 s, 832×480, 16 fps):
  https://work-1-sbnuieufhxdvcyhg.prod-runtime.all-hands.dev/hf-wan-startle.mp4
- Kontaktbogen:
  https://work-1-sbnuieufhxdvcyhg.prod-runtime.all-hands.dev/hf-wan-startle-contact.jpg
- SHA-256:
  `f00a2c70f154c00aa6b750a9d83e3efce897aa9ff298a933a65ecc1f32c02f3e`

Der Test ist unter 3 MB und per HTTPS mit Byte-Range abrufbar.

## Genaue HF-Läufe

### 1. LTX-2.3 First-Last-Frame (Priorität 1)

- Space: `linoyts/LTX-2-3-First-Last-Frame`
- API: `/generate_video`
- Space-Status: `RUNNING`, Hardware `zero-a10g`
- Client: `gradio_client 2.7.2`, isoliert in `/tmp/hf-venv`
- Erster Aufruf: 4,0 s, 768×512, Seed 42, `enhance_prompt=False`,
  Startbild `orig_0.0.png`, Endbild `orig_7.5.png`, 4-s-Stille als Audio.
  Ergebnis: `(None, 42)` – kein Video. Der Space lieferte keinen verwertbaren
  Fehlertext; der Aufruf verbrauchte GPU-Zeit.
- Zweiter Aufruf: 3,0 s, 768×512, Seed 42, 5-s-Stille.
  Ergebnis:
  `AppError: You have exceeded your ZeroGPU quota (150s requested vs. 61s left).
  Try again in 23:57:21. Authenticate with a Hugging Face token for more quota`.
- Es wurde **kein HF-Token** verwendet und kein Konto angelegt.

### 2. LTX-2.3 Studio (kostenloser Ausweichkandidat)

- Space: `techfreakworm/LTX2.3-Studio`
- API: `/handler_4` (Keyframe-Modus), Preset `Fast`, 3 s, 768×512, 24 fps
- Ergebnis:
  `More GPU time than your account allows` /
  `signed-out visitors get too little GPU time to run this app`.
- Kein Video.

### 3. Wan2.2 I2V (Priorität 2)

- Space: `zerogpu-aoti/wan2-2-fp8da-aoti-faster`
- API: `/generate_video`
- Space-Status: `RUNNING`, Hardware `zero-a10g`
- Eingabe: **unveränderter** Originalframe `orig_0.0.png` aus
  `01_Original_Master/Original_Ralle_Wohnzimmer.mp4`
- Prompt:
  „Same realistic raccoon Ralle, same orange couch, same blue tracksuit, same
  living room. Locked camera. The television flickers; Ralle flinches, grips the
  couch cushion with both hands, braces his feet, then is pulled sideways toward
  the television. Natural weight shift, fur and fabric deform, continuous motion.
  No style change, no new character, no flying furniture, no tornado, no lightning.“
- Parameter: 6 Steps, 3,5 s, Guidance 1,0/1,0, Seed 42, `randomize_seed=False`
- Ergebnis: 832×480, 16 fps, 3,56 s, H.264
- Modell-Lizenz: Wan2.2 Apache-2.0 (Modellkarte
  `Wan-AI/Wan2.2-I2V-A14B`).

## Sichtprüfung des Wan-Roh-Tests

- 0,0 s: Originalframe, unverändert.
- 0,5–1,5 s: Ralle bewegt Arme und Oberkörper, kippt nach hinten, Beine heben
  sich. Das ist echte Bewegung, aber **kein** Klammem an der Couch und **kein**
  Zug zum TV.
- 2,0–3,0 s: Ralle liegt mit erhobenen Beinen auf der Couch; Gesicht und
  Gliedmaßen verändern sich.
- 3,5 s: Gesicht und Körper deformieren deutlich; Identität und Kleidung sind
  nicht mehr konsistent.
- Raum und Couch bleiben weitgehend stabil, aber die Figur ist nicht
  identisch. Damit ist die Abnahme **nicht** erfüllt.

## Fehlende Assets / konkreter Blocker

1. **Kein neues Bildskript-ZIP** im Workspace. Es liegen weiterhin nur
   `Wildwechsel_Originalvideo_Teil_1.zip` und `..._Teil_2.zip` sowie das
   bereits extrahierte Originalvideo vor.
2. Das Originalvideo ist 7,93 s lang und zeigt Ralle überwiegend sitzend. Es
   enthält **keine** Start-/Endbilder für „erschrickt“, „klammert sich fest“
   oder „wird zum TV gezogen“. Diese Zwischenbilder wurden nicht erfunden.
3. Für den LTX-First-Last-Test wurden deshalb nur die unveränderten Frames
   0,0 s und 7,5 s verwendet. Das reicht nicht als Bewegungsvorgabe für die
   geforderte Sog-Sequenz.
4. Ohne freigegebene Start-/End-Keyframes oder ein neues Bildskript-ZIP kann
   kein Modell die fehlende realistische Körperbewegung zuverlässig erfinden,
   ohne Identität oder Raum zu verändern.

## Lizenzen

- LTX-2.3: **LTX-2 Community License Agreement** (`license: other`,
  https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2). Kommerzielle
  Nutzung ist für Entities unter 10 Mio. USD Jahresumsatz lizenzfrei;
  darüber ist eine kostenpflichtige Commercial-Use-Lizenz nötig. Vor einer
  kommerziellen Veröffentlichung rechtlich prüfen.
- Wan2.2: **Apache-2.0**.
- Die Space-READMEs enthalten keine eigene Lizenzangabe; die Nutzung erfolgt
  über die öffentliche Gradio-API. Es wurde kein Space-Code heruntergeladen
  oder weiterverteilt.

## Reproduzierbarer Adapter

`tools/hf_zerogpu.py` kapselt beide Spaces. Er prüft `Client.view_api()`, ruft
nur die dokumentierten Endpunkte auf, erzeugt bei LTX bei Bedarf eine
Stille-WAV und schreibt ein Manifest mit allen Eingaben.

Beispiele:

```bash
/tmp/hf-venv/bin/python tools/hf_zerogpu.py \
  --space ltx-first-last --dry-run \
  --first productions/hf-ltx-test/input/orig_0.0.png \
  --prompt test --output /tmp/ltx.mp4

/tmp/hf-venv/bin/python tools/hf_zerogpu.py \
  --space wan-i2v \
  --first productions/hf-ltx-test/input/orig_0.0.png \
  --prompt "..." --duration 3.5 \
  --output output/wildwechsel-hf-wan-startle-preview.mp4
```

Der `--dry-run` wurde für beide Spaces erfolgreich gegen die laufenden Spaces
ausgeführt. Der Wan-Lauf wurde mit identischen Argumenten über
`gradio_client` ausgeführt; der LTX-Lauf scheiterte an der freien Quote.

## Nächster kostenloser Schritt

1. Neues Bildskript-ZIP bzw. freigegebene Start-/End-Keyframes für
   „erschrickt / klammert / wird gezogen“ in den Workspace legen.
2. Nach Ablauf der ZeroGPU-Quote (Fehlermeldung: 23:57:21) erneut
   `linoyts/LTX-2-3-First-Last-Frame` mit diesen Keyframes testen.
3. Alternativ `Lightricks/LTX-2-3` (I2V) oder ein anderes kostenloses
   ZeroGPU-Space mit Keyframe-Unterstützung nutzen; ohne HF-Token ist die
   anonyme Quote derzeit ausgeschöpft.
4. Erst nach Sichtprüfung von Identität, Raum und TV-Passage den Übergang und
   die Couchlandung mit separaten Start-/Endbildern testen.

Keine Veröffentlichung, kein Merge nach `main`, keine kostenpflichtigen
Dienste.
