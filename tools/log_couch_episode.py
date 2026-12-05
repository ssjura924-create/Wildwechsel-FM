#!/usr/bin/env python3
"""Append the current technical couch short to the local series ledger."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ralle_anim.series import Episode, SeriesLedger

LEDGER = ROOT / "productions" / "series.json"


def main() -> int:
    ledger = SeriesLedger(LEDGER)
    if any(e.id == "couch-01" for e in ledger.load()):
        print(f"already logged: {LEDGER}")
        return 0
    ledger.add(Episode(
        id="couch-01",
        title="Ralle und die Fernbedienung",
        summary=("Technischer 15-Sekunden-Test: Ralle sitzt mit Chips auf der Couch, "
                 "greift zur Fernbedienung, startet den Fernseher und reagiert."),
        continuity=[
            "Ralle trägt die freigegebene lila Kappe und den blauen Trainingsanzug.",
            "Die Couch steht vor dem Fernseher; Chips und Fernbedienung liegen bereit.",
            "Das TV-Programm zeigt eine synthetische Retro-Sonnenuntergangs-Szene.",
        ],
        output="output/wildwechsel-ralle-couch-episode-01-15s.mp4",
    ))
    print(LEDGER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
