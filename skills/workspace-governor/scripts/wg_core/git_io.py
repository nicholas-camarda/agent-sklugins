from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def refuse_overwrite(path: Path) -> None:
    """Stop before replacing a file that has content. An empty file, such as one from mktemp, is fine."""
    if path.exists() and (not path.is_file() or path.stat().st_size > 0):
        raise ValueError(f"Output already exists; choose a new file: {path}")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
