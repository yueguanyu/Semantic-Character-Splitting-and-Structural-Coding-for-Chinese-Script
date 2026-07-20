"""Primitive set: lookup and process-local override (per script region)."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from chinese_decompose.script import normalize_script

_DATA_DIR = Path(__file__).parent / "data"


def _script_primitive_path(script: str) -> Path:
    return _DATA_DIR / f"primitives_{script}.txt"


def _load_primitives_file(path: Path) -> frozenset[str]:
    if not path.exists() or path.stat().st_size == 0:
        return frozenset()
    chars: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) == 1:
            chars.append(line)
    return frozenset(chars)


# default[script] computed once at import; override[script] mutable per process.
_DEFAULT: dict[str, frozenset[str]] = {
    script: _load_primitives_file(_script_primitive_path(script))
    for script in ("zh-Hans", "zh-Hant")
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


# --- Primitive ID lookups (Kangxi 214, 0-indexed) ---

_ID_LOOKUP: dict[str, frozenset[str]] = {
    script: {char: i for i, char in enumerate(sorted(_DEFAULT[script], key=ord))}
    for script in _DEFAULT
}


def get_primitive_id(char: str, *, script: str | None = None) -> int:
    """Return the 0-indexed Kangxi ID of `char` in the script's primitive set.

    The ID is the index of `char` in the script's primitive set sorted by
    codepoint (matches the order in `data/_sources/kangxi-radicals.tsv`).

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

    Raises:
        ValueError: if `id` is not in `[0, 213]`.
    """
    if not isinstance(id, int) or id < 0 or id > 213:
        raise ValueError(f"primitive id {id!r} out of range [0, 213]")
    s = normalize_script(script)
    lookup = _ID_LOOKUP[s]
    # Find the char whose ID == id (the lookup is keyed by char; reverse iterate).
    for char, cid in lookup.items():
        if cid == id:
            return char
    # Should never happen if the lookup was built from a 214-entry set.
    raise ValueError(f"primitive id {id!r} not found for script={s!r}")


def list_primitives(*, script: str | None = None) -> tuple[str, ...]:
    """Return the script's primitive set in Kangxi 康熙字典 original order.

    The order matches the lines in `data/_sources/kangxi-radicals.tsv`
    (line N+1 → ID N, 0-indexed).
    """
    s = normalize_script(script)
    pairs = sorted(_ID_LOOKUP[s].items(), key=lambda kv: kv[1])
    return tuple(char for char, _ in pairs)


def list_primitives_with_ids(*, script: str | None = None) -> tuple[tuple[int, str], ...]:
    """Return the script's primitive set as (id, char) pairs in Kangxi order."""
    s = normalize_script(script)
    pairs = sorted(_ID_LOOKUP[s].items(), key=lambda kv: kv[1])
    return tuple((cid, char) for char, cid in pairs)
