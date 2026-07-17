"""Multi-tier decomposition data loader with last-wins resolution."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chinese_decompose.errors import InvalidPositionCodeError
from chinese_decompose.structures import VALID_POSITIONS

_TIER_FILES: dict[str, Path | None] = {}


def _resolve_default_paths() -> tuple[Path, Path, Path, Path]:
    data = Path(__file__).parent / "data"
    return (
        data / "decomp_l1.json",
        data / "decomp_l2.json",
        data / "decomp_l3.json",
        data / "decomp_patches.json",
    )


def _validate_entry(char: str, entries: Any) -> list[tuple[str, int]]:
    if not isinstance(entries, list):
        raise InvalidPositionCodeError(
            f"Entry for {char!r} must be a list of [char, code] pairs"
        )
    result = []
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 2:
            raise InvalidPositionCodeError(
                f"Entry for {char!r} malformed: {entry!r}"
            )
        sub_char, code = entry
        if not isinstance(sub_char, str) or len(sub_char) != 1:
            raise InvalidPositionCodeError(
                f"Sub-component for {char!r} must be a single char, got {sub_char!r}"
            )
        if not isinstance(code, int) or code not in VALID_POSITIONS:
            raise InvalidPositionCodeError(
                f"Position code for {char!r}: {code!r} not in valid set"
            )
        result.append((sub_char, code))
    return result


def _load_json(path: Path) -> dict[str, list[tuple[str, int]]]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    # Strip metadata
    raw.pop("_meta", None)
    out: dict[str, list[tuple[str, int]]] = {}
    for char, entries in raw.items():
        out[char] = _validate_entry(char, entries)
    return out


def _load_dsl_txt(path: Path) -> dict[str, list[tuple[str, int]]]:
    """Parse a DSL-format TXT decomposition file.

    Format: one non-blank, non-comment line per entry.
        <char>\\t<DSL>

    The DSL string is parsed via ``parse_dsl`` to recover the one-level
    decomposition; the resulting tree's ``children`` becomes the entry value.

    Blank lines, lines whose first non-whitespace is ``#``, and lines whose
    char field is empty are skipped silently (forward-compat: future proof of
    human-edited files).

    For a primitive char that happens to appear in a decomp file, the line
    may consist of just ``<char>`` (no DSL); that yields an empty children
    list, which the loader handles as "no decomposition needed".
    """
    if not path.exists():
        return {}
    # Local import to avoid pulling dsl.py during module init.
    from chinese_decompose.dsl import parse_dsl

    out: dict[str, list[tuple[str, int]]] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "\t" in raw_line:
            char_str, dsl_str = raw_line.split("\t", 1)
        else:
            # No tab — whole line is the char (primitive with no children).
            char_str, dsl_str = raw_line.strip(), ""
        char = char_str.strip()
        if len(char) != 1:
            continue
        dsl_str = dsl_str.strip()
        if not dsl_str:
            out[char] = []
            continue
        tree = parse_dsl(dsl_str)
        out[char] = [
            (c.char, c.position)
            for c in tree.children
            if c.position is not None
        ]
    return out


class Loader:
    """Multi-tier decomposition loader.

    Resolution order: patches > l3 > l2 > l1 (last-wins).
    Caches results in-process; call clear_cache() to reset.
    """

    _instance: "Loader | None" = None

    def __init__(
        self,
        l1_path: Path,
        l2_path: Path,
        l3_path: Path,
        patches_path: Path,
    ):
        self._paths = (l1_path, l2_path, l3_path, patches_path)
        self._cache: dict[str, list[tuple[str, int]] | None] = {}
        # Pre-load all data. Prefer DSL-format TXT (human-editable); fall
        # back to JSON if .txt is missing so the loader can also handle
        # older installments during a migration window. Whichever loads
        # something wins; an empty file (just _meta) contributes nothing.
        def _load(path: Path) -> dict[str, list[tuple[str, int]]]:
            txt = path.with_suffix(".txt")
            if txt.exists() and txt.stat().st_size > 0:
                return _load_dsl_txt(txt)
            if path.exists() and path.stat().st_size > 0:
                return _load_json(path)
            return {}

        l1 = _load(l1_path)
        l2 = _load(l2_path)
        l3 = _load(l3_path)
        patches = _load(patches_path)
        self._merged = {}
        for char in l1:
            self._merged[char] = l1[char]
        for char in l2:
            self._merged[char] = l2[char]
        for char in l3:
            self._merged[char] = l3[char]
        for char in patches:
            self._merged[char] = patches[char]

    def get(self, char: str) -> list[tuple[str, int]] | None:
        """Return one-level decomposition for `char`, or None if unknown."""
        if char in self._cache:
            return self._cache[char]
        result = self._merged.get(char)
        self._cache[char] = result
        return result

    def __len__(self) -> int:
        return len(self._merged)


def make_loader(
    l1_path: Path | None = None,
    l2_path: Path | None = None,
    l3_path: Path | None = None,
    patches_path: Path | None = None,
) -> Loader:
    """Construct (or return cached singleton) Loader instance."""
    if (
        l1_path is None
        and l2_path is None
        and l3_path is None
        and patches_path is None
    ):
        p1, p2, p3, pp = _resolve_default_paths()
    else:
        d1, d2, d3, dp = _resolve_default_paths()
        p1 = l1_path or d1
        p2 = l2_path or d2
        p3 = l3_path or d3
        pp = patches_path or dp
    Loader._instance = Loader(p1, p2, p3, pp)
    return Loader._instance


def clear_cache() -> None:
    """Reset loader cache; next get() rebuilds from JSON."""
    if Loader._instance is not None:
        Loader._instance._cache.clear()
