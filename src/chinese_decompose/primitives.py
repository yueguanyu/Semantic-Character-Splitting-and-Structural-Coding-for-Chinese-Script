"""Primitive set: lookup and process-local override (per script region)."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from chinese_decompose.script import normalize_script

_DATA_DIR = Path(__file__).parent / "data"


def _script_primitive_path(script: str) -> Path:
    return _DATA_DIR / f"primitives_{script}.txt"


def _load_primitives_file(path: Path) -> list[str]:
    """Return primitives in the order they appear in the file.

    v0.6.0: the primitive set now includes all atoms in the decomp
    data (not just the 214 Kangxi radicals), and the file order
    determines primitive IDs. So we return an ordered list rather
    than a frozenset.
    """
    if not path.exists() or path.stat().st_size == 0:
        return []
    chars: list[str] = []
    seen: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) == 1 and line not in seen:
            chars.append(line)
            seen.add(line)
    return chars


# default[script] computed once at import; override[script] mutable per process.
# Stored as an ordered list (preserving file order) wrapped in a frozenset
# for fast membership checks; the list is the source of truth for ID
# assignment.
_DEFAULT_LIST: dict[str, list[str]] = {
    script: _load_primitives_file(_script_primitive_path(script))
    for script in ("zh-Hans", "zh-Hant")
}
_DEFAULT: dict[str, frozenset[str]] = {
    script: frozenset(chars) for script, chars in _DEFAULT_LIST.items()
}
_OVERRIDE: dict[str, frozenset[str] | None] = {
    script: None for script in ("zh-Hans", "zh-Hant")
}


def get_primitives(*, script: str | None = None) -> frozenset[str]:
    """Return the active primitive set for `script`.

    `script=None` resolves to `"zh-Hans"`.
    """
    s = normalize_script(script)
    override = _OVERRIDE[s]
    return override if override is not None else _DEFAULT[s]


def set_primitives(
    iterable: Iterable[str], *, script: str | None = None
) -> None:
    """Replace the primitive set for `script` in this process.

    Pass-through for testing with custom primitive subsets. Reset by calling
    `reset_primitives(script=...)` or `reset_primitives()` for all scripts.
    """
    s = normalize_script(script)
    items = list(iterable)
    if not all(isinstance(x, str) and len(x) == 1 for x in items):
        raise ValueError("primitives must be single-character strings")
    _OVERRIDE[s] = frozenset(items)


def is_primitive(char: str, *, script: str | None = None) -> bool:
    """Return True if `char` is in the active primitive set for `script`."""
    return char in get_primitives(script=script)


def reset_primitives(*, script: str | None = None) -> None:
    """Clear override(s). `script=None` resets all known scripts."""
    if script is None:
        for s in _OVERRIDE:
            _OVERRIDE[s] = None
        return
    s = normalize_script(script)
    _OVERRIDE[s] = None


# --- Primitive ID lookups (v0.6.0: file-order IDs) ---

# IDs are assigned in the order primitives appear in the primitives file
# (typically: first the 214 Kangxi radicals in 康熙原序, then any extras
# in codepoint order). The lookup dict is built once at module import
# time using _DEFAULT_LIST (the file order).
_ID_LOOKUP: dict[str, dict[str, int]] = {
    script: {char: i for i, char in enumerate(_DEFAULT_LIST[script])}
    for script in _DEFAULT_LIST
}


def get_primitive_id(char: str, *, script: str | None = None) -> int:
    """Return the 0-indexed ID of `char` in the script's primitive set.

    IDs are assigned by file order: the first primitive in
    `primitives_<script>.txt` is ID 0, the next is ID 1, etc.

    Raises:
        ValueError: if `char` is not in the script's primitive set.
    """
    s = normalize_script(script)
    lookup = _ID_LOOKUP.get(s)
    if lookup is None or char not in lookup:
        raise ValueError(
            f"char {char!r} not in primitive set for script={s!r}"
        )
    return lookup[char]


def get_primitive_by_id(id: int, *, script: str | None = None) -> str:
    """Return the primitive char at the given 0-indexed ID.

    v0.6.0: ID range is `[0, len(primitives) - 1]`.
    """
    s = normalize_script(script)
    if not isinstance(id, int) or id < 0 or id >= len(_DEFAULT_LIST[s]):
        raise ValueError(
            f"primitive id {id!r} out of range [0, {len(_DEFAULT_LIST[s]) - 1}]"
        )
    return _DEFAULT_LIST[s][id]


def list_primitives(*, script: str | None = None) -> tuple[str, ...]:
    """Return the script's primitive set in file order."""
    return tuple(_DEFAULT_LIST[normalize_script(script)])


def list_primitives_with_ids(*, script: str | None = None) -> tuple[tuple[int, str], ...]:
    """Return the script's primitive set as (id, char) pairs in file order."""
    return tuple(
        (i, char)
        for i, char in enumerate(_DEFAULT_LIST[normalize_script(script)])
    )
