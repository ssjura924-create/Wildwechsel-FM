"""Access to the locked Ralle drawing library.

The raster studio never redraws Ralle. It only reads the locked PNG files and
checks them against the hashes in the character manifest. If the original is
missing or changed, rendering stops instead of falling back to a substitute.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .config import ASSETS
from .errors import InvalidAssetError, MissingReferenceError


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class CharacterLibrary:
    character_id: str
    name: str
    spec_path: Path
    spec: dict
    reference: Path
    manifest: dict

    @property
    def reference_sha256(self) -> str:
        return sha256(self.reference)

    def verify(self) -> None:
        if self.spec.get("status") != "locked":
            raise InvalidAssetError(
                f"{self.character_id} is not locked in character.json; refusing to render."
            )
        if not self.reference.is_file():
            raise MissingReferenceError(
                f"Original drawing missing: {self.reference}. "
                "No substitute character will be used."
            )
        expected = None
        for row in self.manifest.get("files", []):
            if row.get("path") == "reference/ralle-front.png":
                expected = row.get("sha256")
                break
        if expected and sha256(self.reference) != expected:
            raise InvalidAssetError(
                f"Original drawing hash mismatch: {self.reference}. "
                "The locked reference must not be modified."
            )


def load_character(character_id: str = "ralle") -> CharacterLibrary:
    spec_path = ASSETS / "character.json"
    if not spec_path.is_file():
        raise MissingReferenceError(
            f"Character specification missing: {spec_path}. "
            "No substitute character will be used."
        )
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    reference = ASSETS / "reference" / "ralle-front.png"
    manifest_path = ASSETS / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    library = CharacterLibrary(
        character_id=character_id,
        name=spec.get("character", {}).get("name", "Ralle"),
        spec_path=spec_path,
        spec=spec,
        reference=reference,
        manifest=manifest,
    )
    library.verify()
    return library
