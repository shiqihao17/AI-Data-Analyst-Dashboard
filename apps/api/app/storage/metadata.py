from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional


class MetadataStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read_all(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"datasets": {}}
        with self.path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _write_all(self, payload: dict[str, Any]) -> None:
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    def save_dataset(self, dataset_id: str, metadata: dict[str, Any]) -> None:
        payload = self._read_all()
        payload.setdefault("datasets", {})[dataset_id] = metadata
        self._write_all(payload)

    def get_dataset(self, dataset_id: str) -> Optional[dict[str, Any]]:
        return self._read_all().get("datasets", {}).get(dataset_id)
