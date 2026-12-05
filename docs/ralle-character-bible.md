> **Archivhinweis (2026-12-05):** Dieses Dokument beschreibt die alte,
> abgelehnte Vektorpipeline. Aktiv sind ausschließlich die freigegebenen
> Originalzeichnungen und die Rasterpipeline. Maßgeblich ist `README.md`
> sowie `assets/ralle/README.md`.

# Ralle – verbindliche Charakter-Bibel

**Status:** `locked` · **Version:** 1.0.0 · **Quelle der Wahrheit:** `assets/ralle/character.json`

Ralle ist der feste Hauptcharakter von *Wildwechsel FM*. Ab dieser Version wird
**kein generischer Waschbär** mehr verwendet. Jede Szene, jedes Thumbnail und
jede Figur, die Ralle zeigt, muss gegen diese Bibliothek geprüft werden.

## 1. Verbindliche Merkmale

| Merkmal | Verbindliche Definition |
|---|---|
| **Gesicht** | Breites, freundliches Waschbärgesicht mit runden Wangen. Schwarze Banditenmaske über beiden Augen mit dünner cremefarbener Umrandung. Darüber zwei cremefarbene Brauenflecken. Untergesicht cremefarben. |
| **Fellfarben** | Kühles Mittelgrau `#8B9099` als Basis, dunkleres Grau `#5D636D` an Ohrenaußenseite, Rücken und Schwanzbasis, Creme `#EFE6D4` an Schnauze, Brauen, Innenohr und Brust. Maske `#22232A`. |
| **Körperbau** | Stämmig, birnenförmig, breite Schultern, kurze kräftige Beine, große plantigrade Füße, menschenähnliche Hände mit fünf Fingern und kleinen dunklen Krallen. Buschiger, geringelter Schwanz. |
| **Proportionen** | Etwa 4,5 Köpfe groß. Kopfbreite ungefähr ein Drittel der Gesamthöhe. Schultern breiter als die Hüften. Arme reichen bis zur Mitte der Oberschenkel. Hände und Füße bewusst übergroß. |
| **Ohren** | Rundlich-dreieckige Waschbärohren, hoch und weit seitlich. Grau außen, creme innen, dünne schwarze Kontur. Keine Katzenohren, keine Spitzohren. |
| **Augen** | Große Cartoon-Augen: weiße Lederhaut, warmbraune Iris `#3A2A1E`, schwarze Pupille, zwei weiße Glanzpunkte. Dicke schwarze Brauen über der Maske. Die Maske bleibt in jeder Mimik identisch. |
| **Schnauze** | Kurze, runde Creme-Schnauze mit schwarzer Nase und breitem, ausdrucksstarkem Mund. Kein Hundemaul. Ober- und Unterkiefer sind für Lip-Sync getrennt. |
| **Kleidung** | Signature-Outfit: teal/türkise Trainingsjacke `#18B7B0` mit purple `#6D3FA4` und gelben `#F6C945` Streifen, purple Kragen, silberner Reißverschluss. Teal Trainingshose, weiße Sneaker mit purple/gelben Akzenten. Purple Baseballcap `#6D3FA4` mit hellerem Schirm `#8F5CC4` und gelbem „WF“-Badge. Cap leicht schief. |
| **Grundstil** | 80er/90er-Jahre-Samstagmorgen-Cartoon. Dicke, saubere schwarze Outlines, flaches Cel-Shading mit zwei bis drei Tönen, satte Retro-Palette, übertriebene Comic-Mimik. **Kein Photorealismus im Animationskanon.** Der fotorealistische Render aus der zweiten Referenz ist ein separater „Real-World“-Stil, nicht das Animationsmodell. |

## 2. Palette

| Rolle | Hex |
|---|---|
| Ink / Outlines | `#1B1B1F` |
| Fell Basis | `#8B9099` |
| Fell dunkel | `#5D636D` |
| Fell hell | `#C7CCD3` |
| Creme | `#EFE6D4` |
| Maske | `#22232A` |
| Nase | `#16161A` |
| Teal | `#18B7B0` |
| Teal dunkel | `#0E8F8A` |
| Purple | `#6D3FA4` |
| Purple dunkel | `#4E2A78` |
| Purple hell | `#8F5CC4` |
| Gelb | `#F6C945` |
| Denim | `#3D5F9E` |
| Mund | `#7A2230` |
| Zunge | `#D95C6A` |
| Iris | `#3A2A1E` |

Die Palette steht maschinenlesbar in `assets/ralle/character.json` unter `palette`.

## 3. Asset-Struktur

```
assets/ralle/
├── character.json              # verbindliche Spezifikation, Prompt-Tokens, Visemes
├── manifest.json               # Hashes aller Bibliotheksdateien
├── README.md                   # Kurzanleitung
├── reference/                  # Modellblatt, Front-PNG (Pipeline-Overlay), Turnaround, Palette
├── expressions/                # 9 Gesichtsausdrücke als Blatt
├── mouth-shapes/               # 9 Visemes für Lip-Sync
├── poses/                      # 8 wiederverwendbare Posen
├── outfits/                    # Signature + freigegebene Varianten
├── backgrounds/                # 5 Hintergrund-Sets
├── alter-egos/                 # 6 freigegebene Rollen/Costumes
└── prompts/                    # Prompt-Paket für konsistente Generierung
```

Jedes Blatt existiert als `.svg` (Quelle, editierbar) und `.png` (Nutzung).
`reference/ralle-front.png` ist das transparente Hero-Asset für die Pipeline.

## 4. Lip-Sync / Mundformen

Die neun Visemes liegen in `mouth-shapes/ralle-visemes.svg`. Sie steuern nur
Unterkiefer und Mund. Kopf-Silhouette, Maske und Augen bleiben unverändert.

| Viseme | Deutsche Laute (Beispiele) | Mundform |
|---|---|---|
| `REST` | Pause, Satzende | geschlossene Linie |
| `A` | a, ah (Vater, Ralle) | weit offen, Zunge sichtbar |
| `E` | e, eh (Tee, Szene) | breit offen, obere Zähne |
| `I` | i, ie (Liebe, Wiese) | breites Zahnband |
| `O` | o, oh (Moin, Ton) | runder offener Mund |
| `U` | u, uh (du, Studio) | kleiner runder Mund |
| `M` | m, b, p (Moin, bitte) | geschlossene Lippen |
| `F` | f, v, w (Wetter, Video) | Zähne auf Unterlippe |
| `L` | l, n, d, t (Ralle, heute) | halb offen, Zunge |

**Empfehlung:** bei 24 fps die Visemes mit 2 Frames Cross-Fade mischen.
Deutsche Konsonantencluster (z. B. „schtr“) auf das nächstliegende Viseme
abbilden und die Dauer auf die Silben verteilen.

## 5. Einbindung in die Produktionspipeline

```
 narration.txt ──► produce.py ──► Piper (de_DE-thorsten) ──► voice.wav
                         │
                         ├──► render.py ──► ffmpeg ──► output/*.mp4
                         │        ▲
 gameplay.mp4 ───────────┘        │
 assets/ralle/reference/ralle-front.png (Default-Overlay)
```

- `produce.py` nutzt automatisch `assets/ralle/reference/ralle-front.png`, wenn
  kein eigenes `--ralle`-Asset übergeben wird.
- `render.py` overlayt Ralle als PNG oder Alpha-Video (`.webm`).
- `render.yml` und `produce.yml` fallen auf das kanonische Asset zurück.
- `tools/validate_ralle.py` prüft Spec, Pflichtdateien und Manifest-Hashes.
- `.github/workflows/ralle-character-check.yml` führt die Prüfung bei Änderungen aus.

Details: `docs/pipeline-integration.md`.

## 6. Konsistenz-Regeln für zukünftige Szenen

1. **Immer** das Referenzbild `reference/ralle-front.png` als Image-Reference
   mitgeben, wenn ein Generierungswerkzeug Bilder erzeugt.
2. **Immer** den Master-Prompt und die Consistency-Tokens aus
   `assets/ralle/character.json` bzw. `prompts/ralle-prompts.md` verwenden.
3. **Nie** nur „raccoon“ prompten. Immer „Ralle, the official Wildwechsel FM
   mascot …“ plus die Merkmale.
4. Outfit, Cap und Schwanzringe sind Pflicht. Abweichungen nur über ein
   freigegebenes Outfit aus `outfits/` oder einen Alter-Ego aus `alter-egos/`.
5. Der fotorealistische Stil ist ein separater Look. Innerhalb einer Szene
   niemals Cartoon und Photoreal mischen.
6. Neue Assets werden über `tools/ralle_library.py` erzeugt, damit Geometrie
   und Palette identisch bleiben.

## 7. Änderungskontrolle

Ralle ist `locked`. Änderungen brauchen:

1. einen eigenen Branch und Pull Request,
2. eine Versionserhöhung in `character.json` (`schema_version`),
3. regenerierte Assets über `tools/ralle_library.py`,
4. ein aktualisiertes `manifest.json`,
5. eine kurze Notiz in diesem Dokument.

## 8. Bekannte Lücken

- Es gibt noch kein automatisches 2D-Rig; Posen und Visemes sind statische
  Blätter. Für echte Lippensynchronisation muss ein Rigger (z. B. frei:
  OpenToonz, Synfig, Blender) die Ebenen aus den SVGs übernehmen.
- Die Hintergründe sind Platzhalter im Markenstil, keine finalen Szenen.
- Der fotorealistische Look ist dokumentiert, aber nicht als eigenes Asset-Set
  ausgebaut.
- Piper liefert die Stimme, aber noch keine phonemgenauen Zeitstempel. Für
  perfektes Lip-Sync braucht es ein Alignment (z. B. Montreal Forced Aligner,
  kostenlos) oder manuelle Marker.
