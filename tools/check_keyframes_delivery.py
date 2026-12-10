#!/usr/bin/env python3
"""Offline, read-only Keyframes-V3 delivery check. No render, network or spend."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

EXPECTED = (
    "00_Original/Original_Ralle_Anschlussbild.png",
    "00_Original/Cartoon_Originalreferenzen_GitHub.txt",
    "01_Neue_Posenentwuerfe/01_Schreck.jpg",
    "01_Neue_Posenentwuerfe/02_Festklammern.jpg",
    "01_Neue_Posenentwuerfe/03_Vor_TV.jpg",
    "01_Neue_Posenentwuerfe/04_Durch_Mattscheibe.jpg",
    "02_Alte_Cartoon_Posenskizzen/05_Cartoon_Aufprall_ALT.jpg",
    "02_Alte_Cartoon_Posenskizzen/06_Cartoon_Pointe_ALT.jpg",
    "03_Produktion/shotlist.json",
    "README_ZUERST.txt",
    "03_Produktion/OpenHands_Auftrag.txt",
)
NAMES = ("Keyframes-V3.zip", "Wildwechsel_FM_Keyframes_V3_3MB.zip")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    roots = [args.root, Path("/mnt/data"), Path("/workspace"), Path.home() / "Downloads"]
    candidates = [args.archive] if args.archive else [
        p for root in roots if root.is_dir()
        for name in NAMES for p in root.rglob(name) if p.is_file()
    ]
    candidates = list(dict.fromkeys(p.resolve() for p in candidates if p.is_file()))
    if len(candidates) != 1:
        print(json.dumps({"status": "missing" if not candidates else "ambiguous",
                          "candidates": [str(p) for p in candidates],
                          "action": "Supply the exact archive path. No generation."}, indent=2))
        return 2
    path = candidates[0]
    try:
        if path.stat().st_size > 3_000_000:
            raise ValueError("archive exceeds 3 MB")
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if sum(i.file_size for i in infos) > 15_000_000:
                raise ValueError("unexpected expanded size")
            names = [i.filename for i in infos if not i.is_dir()]
            if len(names) != len(set(names)):
                raise ValueError("duplicate entries")
            for name in names:
                if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or "\\" in name:
                    raise ValueError("unsafe archive entry")
            missing = sorted(set(EXPECTED) - set(names))
            if missing:
                raise ValueError("missing entries: " + ", ".join(missing))
            bad = z.testzip()
            if bad:
                raise ValueError("CRC failure: " + bad)
            files = [{"path": name, "bytes": z.getinfo(name).file_size,
                      "sha256": hashlib.sha256(z.read(name)).hexdigest(),
                      "approval": "draft_unapproved" if name.endswith(".jpg") else "reference_or_metadata"}
                     for name in EXPECTED]
        print(json.dumps({"status": "received_and_verified", "archive": str(path),
                          "bytes": path.stat().st_size,
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "files": files, "generation_authorized": False,
                          "next": "Visual review of draft poses against original before any render."}, indent=2))
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        print(json.dumps({"status": "invalid", "error": str(exc), "generation_authorized": False}))
        return 3

if __name__ == "__main__":
    raise SystemExit(main())
