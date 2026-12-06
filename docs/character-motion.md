# Ralle – Bewegungsbibliothek (technische Stufe)

Die Datei `ralle_anim/motion.py` liefert die Bewegungs-Grundlage für die
freigegebenen Zeichnungen. Sie erzeugt keine neue Figur und verändert kein
Gesicht. Sie ordnet vorhandene Posen zeitlich und räumlich an.

## Vorhanden

- `sample_keys()` blendet Posen mit einer weichen Smoothstep-Kurve.
- `sit_down()`: `idle → 3q → couch` (Hinsetzen).
- `stand_up()`: `couch → 3q → idle` (Aufstehen).
- `locomotion()`: Zwei-Takt-Zyklus aus `run`, gespiegelt, mit Hüpfen und
  Vorlage für Gehen/Rennen.
- `MotionState` enthält Pose, nächste Pose, Blend, Position, Scale, Flip und
  Lean.

## Grenzen

Für einen vollständigen, anatomisch sauberen Laufzyklus fehlen eigene
Lauf-Keyframes (Kontakt, Passing, Aufschwung). Die aktuelle Lösung ist eine
technische Grundlage, kein fertiger Laufzyklus. Der nächste Schritt ist eine
freigegebene Keyframe-Reihe aus der vorhandenen Figurensprache; sie darf nicht
frei neu erfunden werden.

## Nächste Ausbaustufe

1. Drei bis vier freigegebene Lauf-Keyframes ergänzen.
2. Fußkontakt und Hüftverschiebung aus den Keys ableiten.
3. Kamerabewegung und Bodenschatten an den Zyklus koppeln.
4. Erst danach eine Szene mit Gehen/Rennen rendern.
