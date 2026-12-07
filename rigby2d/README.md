# Rigby2D – 5-Sekunden-Vergleichstest für „Wildwechsel FM“

Stand: 2026-12-07  
Branch: `feature/rigby2d-integration`  
Status: **Rigby2D wurde tatsächlich installiert, geriggt, animiert und gerendert.**  
Die übrigen Kandidaten wurden geprüft, konnten in dieser Umgebung aber nicht produktiv eingesetzt werden.

## Ergebnis auf einen Blick

| Werkzeug | Lizenz | Test in dieser Umgebung | Ergebnis |
|---|---|---|---|
| **Rigby2D 0.6.2** | MIT **oder** Apache-2.0 | CLI + MCP-Server + AutoRig + Chromium-Render | **funktioniert** |
| Wan2.2 / Wan2.2-Animate-14B | Apache-2.0 | Repository geklont, Anforderungen geprüft | **nicht lauffähig** (keine GPU, zu wenig RAM/VRAM) |
| Blender + Grease Pencil | GPL | nicht installiert, kein Display/GPU | **nicht getestet** |
| OpenToonz | BSD-ähnlich / OpenToonz-Lizenz | nicht installiert, kein Paket/Display | **nicht getestet** |

## Hardware- und Systemprüfung

```text
CPU:       4 vCPU, AMD EPYC 9B14
RAM:       15 GiB, kein Swap
GPU:       keine NVIDIA-GPU, nvidia-smi nicht vorhanden
Storage:   6.4 GB frei unter /workspace, 46 GB frei im Container-Overlay
OS:        Debian GNU/Linux 13 (trixie)
Node:      v24.22.3
npm:       12.2.2
```

## Rigby2D – was tatsächlich gemacht wurde

1. Offizielles Repository geklont:
   `https://github.com/jaisurya-dev-art/rigby2d`
2. Abhängigkeiten installiert:
   ```bash
   npm install --omit=dev --ignore-scripts --no-audit --no-fund
   npm install --no-save playwright
   npx playwright install chromium
   ```
3. Aus den freigegebenen Ralle-Einzelteilen ein **mehrlagiges PSD** erzeugt
   (`ralle-feather.psd`). Der Kopf wurde an der Unterkante weich ausgeblendet,
   damit die Halsnaht nicht als harte Kante erscheint.
4. PSD mit dem Rigby2D-CLI importiert:
   ```bash
   node bin/rigby.js import-psd ralle-feather.psd --out ralle.rigby
   ```
5. **AutoRig** ausgeführt:
   ```bash
   node bin/rigby.js autorig ralle.rigby --out ralle-rigged.rigby
   ```
   Ergebnis: 19 Bones, 7 Slots, 4 IK-Constraints, gewichtete Meshes.
6. Filmausgabe auf 720×1280, 24 fps, dunkler Hintergrund gesetzt.
7. Eine 5-Sekunden-Animation `ralle-5s` mit Kopf-, Brust-, Körper- und
   Schwanzbewegung erzeugt (42 Bone-Keys).
8. 121 PNG-Frames mit dem Rigby2D-Renderer gerendert:
   ```bash
   node bin/rigby.js render ralle-5s.rigby \
     --animation ralle-5s --format png --out frames/ \
     --engine chromium --allow-software \
     --width 720 --height 1280 --fps 24
   ```
   Renderzeit: ca. **9 Sekunden** auf SwiftShader/CPU.
9. MP4 mit ffmpeg/libx264 kodiert und mit lokalem Musikbett + vorhandener
   deutscher Ralle-Stimme gemuxt.

## Dateien

| Datei | Inhalt |
|---|---|
| `ralle-5s.rigby` | Fertiges Rigby2D-Projekt mit Rig, Animation und Ausgabeeinstellungen |
| `ralle-feather.psd` | Layerndes Quell-PSD (Kopf, Arme, Körper, Beine, Schwanz) |
| `../output/rigby2d-ralle-5s.mp4` | **Spielbares 5-Sekunden-MP4**, 720×1280, 24 fps, H.264/AAC |
| `../output/rigby2d-ralle-5s-contact.jpg` | Kontaktbogen mit sechs Frames |
| `../output/rigby2d-vergleich-5s.mp4` | Side-by-Side-Vergleich: bisheriger Python-Rig vs. Rigby2D |
| `test_mcp.py` | Startet den Rigby2D-MCP-Server über stdio und ruft `inspect_project` auf |
| `mcp-config.example.json` | Beispielkonfiguration für einen MCP-Client |

## MCP-Integration

Der Rigby2D-MCP-Server läuft über stdio und wurde erfolgreich getestet:

```text
Server: rigby2d 0.6.2
Tools:  61
Test:   inspect_project auf ralle-5s.rigby -> 19 Bones, 7 Slots, 1 Animation
```

Start:

```bash
node /pfad/zu/rigby2d/src/mcp/server.js --root /workspace/project/Wildwechsel-FM/rigby2d
```

Beispielkonfiguration: `mcp-config.example.json`.  
Wichtig: Der MCP-Server ist getestet, aber in dieser OpenHands-Instanz nicht
automatisch als Tool registriert. Die CLI (`node bin/rigby.js ...`) ist der
produktive Integrationsweg; der MCP-Server kann von jedem MCP-Client genutzt
werden, der stdio-Server starten kann.

## Visuelle Bewertung (ehrlich)

**Was gut funktioniert**

- Das freigegebene Ralle-Design bleibt erhalten; keine Neuerfindung der Figur.
- Rigby2D erzeugt echte Skelettanimation mit gewichteten Meshes, nicht nur
  verschobene Einzelbilder.
- Körper, Kopf und Schwanz bewegen sich flüssig; der Test ist als MP4 abspielbar.
- Der Renderer läuft auch ohne GPU im Softwaremodus (SwiftShader).

**Was noch nicht gut ist**

- **Halsnaht:** Der Kopf ist ein separater Slot; an der Halskante ist eine
  Übergangslinie sichtbar. Das ist der größte visuelle Mangel des Tests.
- **Arm-IK:** Eine große Handbewegung führt zu sichtbarem Mesh-Smearing, weil
  die Armlayer aus kleinen Fragmenten bestehen und die automatischen Gewichte
  nicht sauber sind. Für den finalen Test wurden die Arme deshalb ruhig gehalten.
- **Mimik/Lippensynchronität:** Rigby2D kann Viseme und Face Controls, aber dafür
  braucht das Rig einen separaten Mund-Slot bzw. Mund-Formen. Das ist noch nicht
  umgesetzt.
- **Kamera:** Der Test nutzt eine feste Framing-Einstellung; eine animierte Kamera
  ist noch nicht eingebaut.

**Bewertung:** Körperanimation ca. **6/10**, Gesicht/Mund ca. **3/10**,
technische Integration **8/10**. Der Test beweist, dass Rigby2D in der Pipeline
funktioniert, ist aber noch kein sendefertiger Look.

## Warum Wan2.2 hier nicht läuft

Wan2.2-Animate-14B ist ein 14-Milliarden-Parameter-Modell. Die offizielle
Anleitung nennt **mindestens 80 GB VRAM** für Einzel-GPU-Inferenz; selbst das
TI2V-5B-Modell nennt **24 GB VRAM**. Diese Maschine hat **keine GPU** und
15 GiB RAM. Ein CPU-Betrieb wäre nicht nur extrem langsam, sondern würde auch
den verfügbaren Speicher und die Laufzeit sprengen. Deshalb wurde kein
Modell-Download gestartet und keine Erfolgsmeldung erzeugt.

## Blender und OpenToonz

Beide Werkzeuge sind auf dieser Maschine nicht installiert. Blender und
OpenToonz sind GUI-lastige Programme; Grease Pencil bzw. Toonz benötigen für
einen sinnvollen Test eine grafische Oberfläche und einen Grafikstack. Ein
Blind-Install ohne Display/GPU wäre kein belastbarer Integrationstest. Sie
bleiben als nächste Evaluationskandidaten offen, sobald eine GPU-/Desktop-
Umgebung verfügbar ist.

## Offene Aufgaben

1. **Halsnaht beseitigen:** Entweder Kopf und Körper als einen Slot führen oder
   einen Hals-/Kragen-Slot ergänzen, der die Naht verdeckt.
2. **Armgewichte reparieren:** Armlayer sauber trennen, Gewichte malen
   (`set_weights` / `smooth_weights`) und erst dann große Gesten animieren.
3. **Mund/Lippensync:** Mund-Slot mit Visemen anlegen und Rigby2D `lip_sync`
   mit der lokalen Piper-Stimme nutzen.
4. **Gesichtsausdrücke:** Freigegebene Kopf-Varianten als Skins/Attachments
   einbinden und per `set_attachment_key` schneiden.
5. **Kamera und Licht:** Rigby2D-Kamera-Bone und Film-Effekte für einen
   cinematischeren Look testen.
6. **MCP in OpenHands registrieren:** Der Server läuft; die Tool-Registrierung
   muss in der jeweiligen OpenHands-/MCP-Konfiguration erfolgen.
7. **Vergleich mit Blender/OpenToonz:** Nur auf einer GPU-/Desktop-Umgebung
   sinnvoll; dann gleiche 5-Sekunden-Szene bauen und blind bewerten.
8. **Wan2.2:** Auf einem GPU-Host mit ≥24 GB VRAM (5B) bzw. ≥80 GB (Animate-14B)
   erneut prüfen; Referenzbild und Motion-Transfer getrennt testen.

## Reproduktion

```bash
# 1. Rigby2D holen
git clone https://github.com/jaisurya-dev-art/rigby2d.git
cd rigby2d
npm install --omit=dev --ignore-scripts --no-audit --no-fund
npm install --no-save playwright
npx playwright install chromium

# 2. Projekt öffnen / rendern
node bin/rigby.js inspect /workspace/project/Wildwechsel-FM/rigby2d/ralle-5s.rigby
node bin/rigby.js render /workspace/project/Wildwechsel-FM/rigby2d/ralle-5s.rigby \
  --animation ralle-5s --format png --out /tmp/ralle-frames/ \
  --engine chromium --allow-software --width 720 --height 1280 --fps 24

# 3. MP4 kodieren
ffmpeg -framerate 24 -i /tmp/ralle-frames/ralle-feather_ralle-5s_%04d.png \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  /workspace/project/Wildwechsel-FM/output/rigby2d-ralle-5s.mp4
```

## Lizenzen

- Rigby2D: **MIT OR Apache-2.0** (siehe `LICENSE-MIT`, `LICENSE-APACHE` im
  offiziellen Repository).
- Wan2.2: **Apache-2.0**.
- Blender: **GPL**.
- OpenToonz: OpenToonz-Lizenz (BSD-ähnlich); im offiziellen Repository prüfen.
- Ralle-Zeichnungen: ausschließlich die freigegebenen Dateien unter
  `assets/ralle/`; keine Neuerstellung der Figur.
