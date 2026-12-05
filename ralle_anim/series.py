"""Small, local episode ledger for continuity across Wildwechsel FM shorts."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Episode:
    id: str
    title: str
    summary: str
    continuity: list[str] = field(default_factory=list)
    output: str = ""
    created: str = ""

    def __post_init__(self) -> None:
        if not self.created:
            self.created = datetime.now(timezone.utc).isoformat(timespec="seconds")


class SeriesLedger:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> list[Episode]:
        if not self.path.is_file():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [Episode(**row) for row in raw.get("episodes", [])]

    def add(self, episode: Episode) -> None:
        if not episode.id or not episode.title:
            raise ValueError("Episode needs id and title")
        episodes = self.load()
        if any(item.id == episode.id for item in episodes):
            raise ValueError(f"Episode already exists: {episode.id}")
        episodes.append(episode)
        payload = {"series": "Wildwechsel FM", "episodes": [asdict(e) for e in episodes]}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    def continuity(self) -> list[str]:
        notes: list[str] = []
        for episode in self.load():
            notes.extend(episode.continuity)
        return notes
