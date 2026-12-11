# Kostenlose Open-Source-Werkzeuge · Prüfung 2026-12-11

Budget: 0 Euro. Keine kostenpflichtigen APIs, keine Abos, keine bezahlten
Cloud-Dienste. Lizenzen wurden am 2026-12-11 über die GitHub-API bzw. die
LICENSE-Dateien geprüft.

## Kurzentscheidung

Für den aktuellen 17-s-Film wird **kein neues KI-Modell** benötigt:
vorhandene Originalclips, der bereits abgenommene LTX-2.3-Schreck,
FFmpeg und Pillow reichen. Das ist die einzige Variante, die ohne GPU,
ohne Konto und ohne laufende Kosten sofort reproduzierbar ist.

Für die nächste Ausbaustufe:

1. **2D-Animation / Cleanup:** OpenToonz + Krita.
2. **2D-Rig:** Rigby2D (Apache-2.0), passt zur bestehenden Pipeline.
3. **Lippensynchronisation:** Rhubarb Lip Sync (MIT) für 2D-Mundformen;
   Piper (MIT) für deutsche Teststimmen.
4. **Realistische Charakterkonsistenz:** ComfyUI + IP-Adapter +
   ControlNet + AnimateDiff nur auf freiem ZeroGPU, nicht lokal.
5. **Realistisches Lipsync:** LatentSync oder MuseTalk, aber nur mit
   vorhandener GPU und geprüften Modellgewichten.

## Geprüfte Werkzeuge

| Werkzeug | Lizenz | Aufgabe | Kosten / Hardware | Bewertung |
|---|---|---|---|---|
| [OpenToonz](https://github.com/opentoonz/opentoonz) | BSD-3-Clause (GitHub: NOASSERTION; LICENSE.txt) | 2D-Animation, Cleanup, Kamera | Desktop, CPU | **Empfohlen** für handgezeichnete Szenen |
| [Krita](https://github.com/KDE/krita) | GPL-3.0 | Zeichnen, Framebyframe, Compositing | Desktop, CPU | **Empfohlen** für Posen und Mundformen |
| [Blender](https://github.com/blender/blender) | GPL-2.0-or-later (GitHub: NOASSERTION; COPYING) | Grease Pencil, 2D/3D-Compositing | Desktop, CPU/GPU | Optional, mächtig aber schwer |
| [Synfig](https://github.com/synfig/synfig) | GPL-3.0 | Vektor-2D-Animation | Desktop, CPU | Optional |
| [Inochi2D](https://github.com/Inochi2D/inochi2d) | BSD-2-Clause | Echtzeit-2D-Rig | Desktop, GPU | Optional für Live-Rig |
| [Rigby2D](https://github.com/jaisurya-dev-art/rigby2d) | Apache-2.0 | 2D-Cutout-Rig | Python/Web | **Empfohlen**, bereits im Projekt |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | GPL-3.0 | Node-Workflows | GPU, ca. 8–24 GB VRAM | Nur mit freiem GPU-Kontingent |
| [IP-Adapter](https://github.com/tencent-ailab/IP-Adapter) | Apache-2.0 | Charakterkonsistenz | GPU | Für Referenzbilder geeignet |
| [ControlNet](https://github.com/lllyasviel/ControlNet) | Apache-2.0 | Pose/Linien/Tiefe | GPU | Für Pose-Treue geeignet |
| [AnimateDiff](https://github.com/guoyww/AnimateDiff) | Apache-2.0 | Bewegung aus Einzelbild | GPU | Experimentell, nicht für fertige Serie |
| [ToonCrafter](https://github.com/ToonCrafter/ToonCrafter) | Apache-2.0 | 2D-Interpolation | GPU | Für Cartoon-Übergänge interessant |
| [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | MIT (GitHub: NOASSERTION; LICENSE.md) | Mundformen aus Audio | CPU | **Empfohlen** für 2D |
| [Piper](https://github.com/rhasspy/piper) | MIT, Repository archiviert | lokale TTS-Stimmen | CPU | **Empfohlen** für deutsche Teststimmen |
| [MuseTalk](https://github.com/TMElyralab/MuseTalk) | MIT | Echtzeit-Lipsync | GPU | Optional, Modellgewichte prüfen |
| [LatentSync](https://github.com/bytedance/LatentSync) | Apache-2.0 | hochwertiges Lipsync | GPU, viel VRAM | Optional, Modellgewichte prüfen |
| [SadTalker](https://github.com/OpenTalker/SadTalker) | Apache-2.0 mit Tencent-Drittbedingungen (GitHub: NOASSERTION) | Kopf/Face-Animation | GPU | Optional |
| [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) | keine klare freie Lizenz / kommerzielle Variante | Lipsync | GPU | **Nicht für Veröffentlichung empfohlen** |
| FFmpeg | LGPL/GPL je nach Build | Schnitt, Export, Ton | CPU | Im Einsatz, nur CLI |

## Warum nicht alles sofort einsetzen?

- **Kein lokales GPU:** `nvidia-smi` fehlt; ComfyUI, MuseTalk, LatentSync
  und SadTalker sind hier nicht sinnvoll lauffähig.
- **ZeroGPU:** freies Kontingent ist knapp und nicht für Serienproduktion
  geeignet; keine automatischen Wiederholungen.
- **Rhubarb und Deutsch:** die eingebaute PocketSphinx-Erkennung ist
  englisch; für Deutsch den phonetischen Erkenner und den Dialogtext
  verwenden und das Ergebnis prüfen. Keine ungeprüfte Lippenanimation
  veröffentlichen.
- **Wav2Lip:** Repository und Modell haben keine eindeutige freie
  kommerzielle Lizenz; für eine Veröffentlichung ungeeignet.
- **Modellgewichte:** selbst bei Apache/MIT-Code können Gewichte eigene
  Bedingungen haben. Vor Veröffentlichung immer die LICENSE des konkreten
  Checkpoints prüfen.

## Empfohlene nächste Kombination

- Handzeichnung: **Krita → OpenToonz**.
- 2D-Rig: **Rigby2D** mit vorhandenen, freigegebenen Posen.
- Stimme: **Piper** mit einer freien deutschen Stimme; keine menschliche
  Ersatzfigur, keine bezahlte API.
- Mund: **Rhubarb** mit sechs Grundformen; Timing gegen die Aufnahme prüfen.
- Realistische Referenz: **ComfyUI + IP-Adapter/ControlNet** nur auf freiem
  ZeroGPU; keine neuen Charakterdesigns.
