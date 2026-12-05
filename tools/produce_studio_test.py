#!/usr/bin/env python3
"""Create and export the local 15-second technical test."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ralle_anim.project import default_test_project
from ralle_anim.studio import produce


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=15.0)
    parser.add_argument("--id", default="technik-test-15s")
    args = parser.parse_args()
    project = default_test_project(args.id, duration=args.seconds)
    info = produce(project, progress=lambda p, m: print(f"{p * 100:5.1f}% {m}", flush=True))
    print(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
