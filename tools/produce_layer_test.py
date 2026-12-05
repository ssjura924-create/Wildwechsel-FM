#!/usr/bin/env python3
"""Build and render the small layer-import test without a paid service."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ralle_anim.project import default_layer_project  # noqa: E402
from ralle_anim.studio import produce  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=15.0)
    parser.add_argument("--id", default="layer-import-test")
    args = parser.parse_args()
    project = default_layer_project(args.id, duration=args.seconds)
    print(produce(project))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
