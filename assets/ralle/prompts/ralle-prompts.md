# Ralle – Prompt-Paket

Dieses Paket hält KI-Generierungen konsistent. Es ersetzt nicht die
Referenzbilder. **Immer** `assets/ralle/reference/ralle-front.png` als
Image-Reference mitgeben, wenn das Werkzeug das unterstützt.

## Master-Prompt (positiv)

```
Ralle, the official Wildwechsel FM mascot: an adult male anthropomorphic raccoon
in a 1980s/1990s Saturday-morning cartoon style, thick clean black outlines,
flat cel shading. Medium cool-grey fur, cream muzzle and brow patches, black
bandit eye mask with cream border, large expressive brown eyes, rounded
triangular ears with cream inner fur, black nose, wide expressive mouth, bushy
tail with five to six dark and light rings. Stocky 4.5-head-tall body, broad
shoulders, short legs, big paws. Signature outfit: teal track jacket with purple
and yellow stripes, purple collar, silver zipper, teal track pants, white
sneakers, slightly tilted purple baseball cap with yellow WF badge. Consistent
character model, front view, neutral background.
```

## Master-Prompt (negativ)

```
generic raccoon, different fur color, red panda, cat ears, dog snout,
photorealistic, 3D render, anime, manga, realistic fur, extra fingers, missing
tail rings, wrong jacket colors, blue jacket, no cap, text, watermark, logo,
deformed hands, inconsistent face, different eye mask
```

## Consistency-Tokens

Diese Tokens gehören in jeden Prompt:

```
Ralle, Wildwechsel FM, teal purple yellow tracksuit, purple baseball cap,
black bandit mask with cream border, ringed bushy tail, 4.5 heads tall stocky
raccoon, 90s Saturday-morning cartoon, thick black outlines, flat cel shading
```

## Ausdrucks-Zusätze

| Ausdruck | Zusatz |
|---|---|
| neutral | `calm friendly neutral expression, relaxed brows, small smile` |
| happy | `big happy grin, raised brows, open eyes` |
| laugh | `laughing hard, closed happy eyes, wide open mouth` |
| surprised | `surprised wide eyes, raised brows, small round open mouth` |
| angry | `angry frown, lowered brows, gritted teeth` |
| skeptical | `skeptical side-eye, one raised brow, lopsided smirk` |
| sad | `sad eyes, worried brows, small frown` |
| scared | `scared wide eyes, open screaming mouth` |
| thinking | `thinking side-eye, wavy mouth, one raised brow` |

## Posen-Zusätze

| Pose | Zusatz |
|---|---|
| idle | `standing relaxed, arms at sides` |
| wave | `waving with one paw, friendly` |
| thumbs-up | `giving a thumbs up` |
| point | `pointing to the side, explaining` |
| shrug | `shrugging with both palms up` |
| walk | `walking, mid stride` |
| run | `running, wide stride, leaning forward` |
| cheer | `both arms raised in celebration` |

## Outfit-Zusätze

| Outfit | Zusatz |
|---|---|
| signature | `teal track jacket with purple and yellow stripes, teal track pants, white sneakers, purple WF cap` |
| casual | `white shirt, blue jeans, red sneakers, purple cap` |
| raincoat | `yellow raincoat with hood, teal boots` |
| pajamas | `light blue striped pajamas, blue nightcap` |
| winter | `orange puffer jacket, red beanie, cream scarf, dark trousers` |
| labcoat | `white lab coat, round glasses, wild grey hair, purple bow tie` |

## Hintergrund-Zusätze

| Hintergrund | Zusatz |
|---|---|
| radio-studio | `retro radio studio, acoustic wall panels, microphone, ON AIR sign, warm desk lamp` |
| city-street | `sunny 90s city street, brick buildings, radio station billboard, parked van` |
| retro-couch-room | `retro 1980s living room, orange velvet couch, vinyl records, lava lamp, warm afternoon light` |
| night-skyline | `night city skyline, lit windows, full moon, deep blue sky` |
| forest | `stylized forest clearing, pine trees, soft green light` |

## Alter-Ego-Zusätze

| Rolle | Zusatz |
|---|---|
| Dr. Waschinsti | `white lab coat, round glasses, wild grey hair, purple bow tie, mad scientist` |
| Ralf Dieter | `blue overalls, red backwards cap, tool belt, work gloves, handyman` |
| Rallinho | `cream suit, pink tropical shirt, black sunglasses, gold chain, smooth talker` |
| Der Kommissar | `tan trench coat, brown fedora, moustache, cigar, noir detective` |
| Hannibal | `white wrap straps, wide eyes, messy fur, wild card` |

## Workflow mit kostenlosen Werkzeugen

1. **Kanonische Quelle:** `assets/ralle/reference/ralle-front.png` und die
   SVG-Blätter. Diese sind lokal und kostenlos.
2. **Wenn ein Bildgenerator verfügbar ist** (lokal, z. B. ComfyUI/Stable
   Diffusion, oder ein kostenloser Dienst): Referenzbild als Image-Reference
   oder ControlNet/IP-Adapter nutzen, Master-Prompt + Zusatz + Tokens einfügen,
   Negativ-Prompt unverändert lassen.
3. **Ergebnis prüfen:** Maske, Ohren, Cap, Schwanzringe, Jackenfarben und
   Proportionen gegen `reference/ralle-model-sheet.png` vergleichen.
4. **Bei Abweichung verwerfen**, nicht „nachbessern“. Ein neuer Seed ist
   billiger als ein inkonsistenter Charakter.
5. **Keine kostenpflichtigen APIs** verwenden. Die Bibliothek funktioniert
   vollständig offline über die SVG/PNG-Assets.

## Szenen-Template

```
[Master-Prompt] + [Pose] + [Ausdruck] + [Outfit] + [Hintergrund]
Negativ: [Master-Negativ]
Reference: assets/ralle/reference/ralle-front.png
```
