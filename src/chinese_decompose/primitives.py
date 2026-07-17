"""Primitive set: lookup and process-local override (per script region)."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from chinese_decompose.script import DEFAULT_SCRIPT, normalize_script

_DATA_DIR = Path(__file__).parent / "data"
_LEGACY_PRIMITIVES = _DATA_DIR / "primitives.txt"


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


def _load_default_for_script(script: str) -> frozenset[str]:
    path = _script_primitive_path(script)
    if path.exists():
        return _load_primitives_file(path)
    # Legacy fallback: bundled primitives.txt is shared.
    if script == DEFAULT_SCRIPT and _LEGACY_PRIMITIVES.exists():
        return _load_primitives_file(_LEGACY_PRIMITIVES)
    return frozenset()


# default[script] computed once at import; override[script] mutable per process.
_DEFAULT: dict[str, frozenset[str]] = {
    script: _load_default_for_script(script)
    for script in ("zh-Hans", "zh-Hant", "cjk-ext")
}
_OVERRIDE: dict[str, frozenset[str] | None] = {
    script: None for script in ("zh-Hans", "zh-Hant", "cjk-ext")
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
    """Clear override(s). `script=None` resets all three scripts."""
    if script is None:
        for s in _OVERRIDE:
            _OVERRIDE[s] = None
        return
    s = normalize_script(script)
    _OVERRIDE[s] = None
