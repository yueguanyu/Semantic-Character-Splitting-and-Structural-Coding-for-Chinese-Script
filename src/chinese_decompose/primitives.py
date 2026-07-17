"""Primitive set: lookup and process-local override."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

_DATA_JSON = Path(__file__).parent / "data" / "primitives.json"
_DATA_TXT = Path(__file__).parent / "data" / "primitives.txt"


def _load_primitives_default() -> frozenset[str]:
    """Load the bundled primitive set.

    Prefers the human-editable TXT format (one char per line, `#` comments).
    Falls back to the legacy JSON for migration. Returns a frozenset.
    """
    if _DATA_TXT.exists() and _DATA_TXT.stat().st_size > 0:
        chars: list[str] = []
        for raw in _DATA_TXT.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if len(line) == 1:
                chars.append(line)
        return frozenset(chars)
    if _DATA_JSON.exists() and _DATA_JSON.stat().st_size > 0:
        return frozenset(json.loads(_DATA_JSON.read_text(encoding="utf-8"))["primitives"])
    return frozenset()


_DEFAULT: frozenset[str] = _load_primitives_default()
_OVERRIDE: frozenset[str] | None = None


def get_primitives() -> frozenset[str]:
    """Return the currently-active primitive set (override or default)."""
    return _OVERRIDE if _OVERRIDE is not None else _DEFAULT


def set_primitives(iterable: Iterable[str]) -> None:
    """Replace the primitive set for the current process.

    Pass-through: useful for testing with custom primitive subsets.
    Reset by passing None or by re-importing the module. Does NOT persist.
    """
    global _OVERRIDE
    items = list(iterable)
    if not all(isinstance(s, str) and len(s) == 1 for s in items):
        raise ValueError("primitives must be single-character strings")
    _OVERRIDE = frozenset(items)


def is_primitive(char: str) -> bool:
    """Return True if `char` is in the active primitive set."""
    return char in get_primitives()


def reset_primitives() -> None:
    """Clear any process-local override, restoring bundled defaults."""
    global _OVERRIDE
    _OVERRIDE = None
