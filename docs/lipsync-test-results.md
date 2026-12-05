# Technischer Test: Lippensynchronisation, 15 Sekunden

Stand: 5. Dezember 2025, Branch `feature/ralle-character-library`.
Alles lokal mit Pillow, NumPy, FFmpeg und Piper. Keine kostenpflichtige API.

## Artefakte

| Zweck | Datei |
|---|---|
| Hauptfilm, 15 s | `output/ralle-lipsync-test.mp4` |
| Mit Intro und Abspann | `output/ralle-lipsync-test-branded.mp4` |
| Vorschaubild | `output/ralle-lipsync-test.jpg` |
| Kontaktabzug, neun Frames | `output/ralle-lipsync-test-contact.jpg` |
| Lokales Projekt | `productions/ralle-lipsync-test/` (nicht versioniert) |

## Messwerte

```text
Hauptfilm
  Auflösung   1080 × 1920
  Bildrate    24 fps
  Video       H.264, yuv420p
  Audio       AAC, 48 kHz, Stereo
  Dauer       15,000 s
  Größe       24.705.884 Bytes
  Max-Pegel   -3,0 dB

Branded
  Dauer       20,312 s
  Größe       23.908.654 Bytes
  Max-Pegel   -3,0 dB

Decode       ffmpeg -f null - ohne Fehler
Untertitel   keine eingebrannten Untertitel
```

## Sichtprüfung

Der Kontaktabzug zeigt neun Frames aus dem fertigen Film:

- ganzer Körper und Schuhe sichtbar,
- Wave- und Point-Geste vorhanden,
- Close-up mit Oberkörper, nicht schwebendem Kopf,
- offene Mundformen auf dem freigegebenen Gesicht,
- Kopfwechsel ohne doppelte Köpfe; Ausdrücke sind über das WF-Abzeichen
  ausgerichtet,
- Hintergrund ohne die frühere helle Papierkante.

Der frühere Ghosting-Fehler bei der Kopfüberblendung ist behoben. Ursache
waren unterschiedliche Zuschnitte der Kopf-Panels; die Ausrichtung erfolgt
jetzt über das gedruckte WF-Abzeichen.

## Automatische Prüfungen

```text
python3 -m unittest discover -s tests -q
Ran 16 tests
OK (skipped=1)
```

Geprüft werden unter anderem:

- neun transparente Mundformen,
- gemeinsame Leinwand und gemeinsamer WF-Anker aller Kopfausdrücke,
- nur offene Vokale werden als Mundebene überlagert,
- alle Dateien in `assets/ralle/approval.json` stimmen mit ihren Hashes
  überein.

## Bekannte Grenzen

1. Nur offene Vokale (`a`, `e`, `i`, `o`, `u`) werden überlagert.
   Geschlossene Formen (`m`, `f`, `l`, `rest`) bleiben beim gezeichneten
   Kopfausdruck.
2. Der Mundanker ist für den Ralle-Test fest eingestellt; eigene Köpfe
   brauchen eine Feinjustierung in `rig.json`.
3. Keine Kiefer-Ebene, keine Wangenbewegung, keine phonemgenaue
   Koartikulation.
4. Die drei Piper-Proben sind Klangrichtungen derselben Grundstimme, keine
   endgültige Besetzung.
5. Das Intro/Outro ist das vorhandene freigegebene Material; es wurde nicht
   neu gezeichnet.

## Nächste Schritte

1. Geschlossene Viseme mit einer sauberen, freigegebenen Mundabdeckung
   ergänzen.
2. Pro-Kopf-Mundanker automatisch aus dem Gesicht ableiten und in
   `rig.json` speichern.
3. Kiefer- und Wangenebene aus zusätzlichen freigegebenen Zeichnungen
   ergänzen.
4. Echte deutsche Besetzung aufnehmen oder eine freigegebene Piper-Stimme
   festlegen.
5. Mehrere Figuren und eine Kontinuitätsdatenbank für fortlaufende Folgen
   ergänzen.
