# Wildwechsel FM – „Körperkontakt“ (Technischer Meilenstein)

Stand: 2026-12-09

## Ergebnis

Ein neuer, durchgehend animierter 22-Sekunden-Film wurde aus dem vorhandenen
Bildskript gebaut. Der erste Meilenstein ist zusätzlich als **5-Sekunden-Test**
exportiert.

- **5-Sekunden-Test:** `output/wildwechsel-ralle-koerperkontakt-test-5s.mp4`
- **Vollfilm, 22 s:** `output/wildwechsel-ralle-koerperkontakt-22s-delivery.mp4`
- **Vollfilm mit deutschen Soft-Untertiteln:** `output/wildwechsel-ralle-koerperkontakt-22s-softsub.mp4`
- **Untertitel:** `output/wildwechsel-ralle-koerperkontakt-22s.srt`
- **Kontaktbogen:** `output/wildwechsel-ralle-koerperkontakt-contact.jpg`

Der Test ist kein Standbild und keine Diashow. Er enthält:

1. den restaurierten realistischen Ralle im Original-Wohnzimmer,
2. einen Zeichentrickfilm im Fernseher,
3. eine bildweite Sog-Verzerrung mit Partikeln und Licht,
4. den Übergang in die Zeichentrickwelt,
5. einen mesh-deformierten Zeichentrick-Ralle, der aus dem Portal fliegt,
6. den Aufprall auf der Couch.

Der Vollfilm ergänzt das benommene Aufstehen und die deutsche Linie
„Was ist das hier? Unterhaltung mit Körperkontakt?“.

## Technische Basis

- Auflösung: 1080 × 1920 (9:16, iPhone/TikTok)
- Bildrate: 24 fps
- Video: H.264 High, yuv420p
- Audio: AAC 48 kHz stereo
- Realistischer Teil: ausschließlich der restaurierte Originalclip
  `01_Original_Master/Original_Ralle_Wohnzimmer.mp4`
- Zeichentrick: ausschließlich die freigegebenen Rasterzeichnungen unter
  `assets/ralle/`
- Zeichentrick-Ralle: ein durchgehendes Mesh mit gewichteter
  Knochenverformung; keine starren Einzelteile
- Realistischer Sog: kontinuierliche Bildverzerrung des Originalframes, keine
  ausgeschnittene Figur
- Stimme: lokales Piper-Modell `models/voice.onnx`
- Musik/SFX: lokal mit NumPy synthetisiert
- Schnitt/Export: FFmpeg
- Keine kostenpflichtige API, kein Cloud-Render, kein Abonnement

## Werkzeugprüfung

GitHub-Metadaten vom 2026-12-09:

| Projekt | Stars | Lizenz | Hier nutzbar? |
|---|---:|---|---|
| Comfy-Org/ComfyUI | 150.593 | GPL-3.0 | Nur CPU-Start möglich; Videomodelle brauchen CUDA |
| Wan-Video/Wan2.2 | 19.447 | Apache-2.0 | Nein: kein NVIDIA-GPU, 15 GB RAM |
| kijai/ComfyUI-WanVideoWrapper | 6.856 | Apache-2.0 | Nein: setzt ComfyUI + CUDA + großes VRAM voraus |
| Lightricks/LTX-2 | 10.572 | Apache-2.0 | Nein: großer Diffusionsmodell-Stack, CUDA |
| Doubiiu/ToonCrafter | 6.087 | Apache-2.0 | Nein: GPU/VRAM-Anforderung, kein CPU-Betrieb |
| lllyasviel/FramePack | 17.433 | Apache-2.0 | Nein: GPU-Workflow, kein CPU-Betrieb |

Host:

- 4 vCPU (AMD EPYC 9B14)
- 15 GB RAM
- keine NVIDIA-GPU, kein `nvidia-smi`
- ca. 6 GB freier Speicher

Damit sind Wan2.2, LTX-2, ToonCrafter und FramePack für diesen Host **nicht
praktisch testbar**. Ein Download ohne lauffähige GPU würde nur Speicher
verbrauchen und keinen Film erzeugen. ComfyUI selbst ist GPL-3.0 und könnte
auf CPU starten, aber die genannten Videomodelle sind ohne CUDA nicht
produktiv. Es wurden daher keine unnützen Modell-Downloads installiert.

Die tatsächlich genutzten, lokal installierten Open-Source-Werkzeuge:

- FFmpeg (Video/Schnitt/Export)
- Pillow (Rasterbild)
- OpenCV (Remap/Mesh-Verarbeitung)
- NumPy (Audio/SFX/Matrizen)
- Piper TTS (lokale deutsche Stimme, GPL-3.0)
- faster-whisper (lokale Prüftranskription, MIT)

## Prüfungen

- 5-Sekunden-Test: 1080 × 1920, 24 fps, 5,00 s, H.264/AAC
- Vollfilm: 1080 × 1920, 24 fps, 22,00 s, H.264/AAC
- Beide Dateien vollständig mit FFmpeg dekodiert: keine Dekodierfehler
- Kontaktbögen visuell geprüft: kein schwarzes Bild, keine leere Diashow
- Stimme lokal geprüft; Whisper-Transkript:
  „Was ist das hier? Unterhaltung mit Körperkontakt?“

SHA-256:

```text
a759b6b1a7b0dd250fdecf60ce89912ce3ff1cb5cfbaba9f64afb74d3c0e877a  test-5s.mp4
8f3ec80b557f001b77b52f7ba63cdc72a7a60a5ff495b905b7d8960224006ae2  22s-delivery.mp4
379b074d79336ddae222b1c4daa19c8c6bc7b46c3d34722a3052fa43440be913  22s-softsub.mp4
c38dc4764dd0daa9052f810bc6237760895ef2f178ee729f00aa3470aa1f22b4  22s.srt
```

## Offene Punkte

1. **Neue ZIPs:** Im Projekt lagen weiterhin nur die beiden bereits
   verarbeiteten Originalvideo-Teile. Ein neues ZIP oder ein separates
   Bildskript-ZIP war nicht vorhanden. Das Bildskript aus der Aufgabe wurde
   verwendet. Falls ein neues ZIP existiert, muss es erneut in den
   Projektordner gelegt werden.
2. **GPU-Modelle:** Wan2.2, LTX-2, ToonCrafter und FramePack benötigen eine
   CUDA-GPU. Auf diesem Host nicht lauffähig. Eine kostenlose GPU-Quota wurde
   bewusst nicht verwendet, um keine Cloud-Abhängigkeit einzuführen.
3. **Vollfilm:** Der 22-s-Film ist ein technischer Cut. Für eine Serienfolge
   fehlen noch freigegebene weitere Originalplates und eine menschliche
   Abnahme der Stimme.
4. **Intro/Abspann:** Das vorhandene Intro nutzt die alte Vektorfigur und
   wurde deshalb nicht in diesen Original-Ralle-Film übernommen.
5. **Veröffentlichung:** Es wurde nichts auf TikTok, YouTube oder einer
   anderen Plattform veröffentlicht.
