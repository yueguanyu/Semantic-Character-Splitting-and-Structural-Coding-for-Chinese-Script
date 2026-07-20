"""Multi-tier decomposition data loader with last-wins resolution per script."""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

from chinese_decompose.errors import InvalidPositionCodeError
from chinese_decompose.script import normalize_script
from chinese_decompose.structures import VALID_POSITIONS

_TIER_FILES: dict[str, Path | None] = {}

_LEGACY_FILES: tuple[str, ...] = (
    "decomp_l1.txt", "decomp_l2.txt", "decomp_l3.txt", "decomp_patches.txt",
)

# Per-script partition file map (relative to data dir, last-wins order).
# v0.3.0: rare tier dropped (GF 0013-2013 only). See spec §2.
_SCRIPT_FILES: dict[str, tuple[str, ...]] = {
    "zh-Hans": (
        "decomp_zh-Hans-general.txt",
        "decomp_patches.txt",
    ),
    "zh-Hant": (
        "decomp_zh-Hant-general.txt",
        "decomp_patches.txt",
    ),
    "cjk-ext": (
        "decomp_cjk-ext.txt",
        "decomp_patches.txt",
    ),
}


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


def _load_dsl_txt(path: Path) -> dict[str, list[tuple[str, int]]]:
    """Parse a DSL-format TXT decomposition file (see base spec §4.2).

    Format: one non-blank, non-comment line per entry.
        <char>\\t<DSL>

    Blank lines, lines whose first non-whitespace is ``#``, and lines whose
    char field is empty are skipped silently (forward-compat: future proof of
    human-edited files).

    For a primitive char that happens to appear in a decomp file, the line
    may consist of just ``<char>`` (no DSL); that yields an empty children
    list, which the loader handles as "no decomposition needed".

    Raises:
        InvalidPositionCodeError: on a position code outside the valid 2-digit
            set (e.g. `好 [999]:女` in the input).
    """
    if not path.exists():
        return {}
    # Local import to avoid pulling dsl.py during module init.
    from chinese_decompose.dsl import parse_dsl
    from chinese_decompose.errors import InvalidPositionCodeError, MalformedDSLParseError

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
        try:
            tree = parse_dsl(dsl_str)
        except MalformedDSLParseError as e:
            # Translate "out-of-set" errors to InvalidPositionCodeError so the
            # loader API still surfaces a single data-validation error class.
            if "not in valid set" in str(e):
                raise InvalidPositionCodeError(str(e)) from e
            raise
        out[char] = [
            (c.char, c.position)
            for c in tree.children
            if c.position is not None
        ]
    return out


def _resolve_paths_for_script(
    data_dir: Path, script: str, *, patches_path: Path | None
) -> tuple[Path, ...]:
    """Resolve per-script file paths in last-wins order."""
    names = _SCRIPT_FILES[script]
    paths = [data_dir / name for name in names]
    if patches_path is not None:
        # Replace any bundled patches.txt with the user-supplied one.
        paths = [
            patches_path if p.name == "decomp_patches.txt" else p for p in paths
        ]
    return tuple(paths)


def _legacy_paths(data_dir: Path, *, patches_path: Path | None) -> tuple[Path, ...]:
    if patches_path is not None:
        base = patches_path.parent
    else:
        base = data_dir
    paths = [base / name for name in _LEGACY_FILES]
    if patches_path is not None:
        paths = [
            patches_path if p.name == "decomp_patches.txt" else p for p in paths
        ]
    return tuple(paths)


def _has_partition_data(paths: tuple[Path, ...]) -> bool:
    """True if at least one non-patches partition file is non-empty.

    ``decomp_patches.txt`` is an override layer, not a partition; presence
    of only patches does not indicate the user has migrated to per-script
    partition files.
    """
    for p in paths:
        if p.name == "decomp_patches.txt":
            continue
        if p.exists() and p.stat().st_size > 0:
            return True
    return False


_LEGACY_WARNED: bool = False


class Loader:
    """Multi-tier decomposition loader for a single script region.

    Resolution order within a script: patches > rare > general
    (for cjk-ext: patches > cjk-ext). Per-script singleton via
    ``make_loader``. Caches results in-process; call ``clear_cache()``
    to reset.
    """

    _instance: dict[str, "Loader | None"] = {}

    def __init__(
        self,
        script: str = "zh-Hans",
        *,
        patches_path: Path | None = None,
        legacy_paths: tuple[Path, ...] | None = None,
    ):
        global _LEGACY_WARNED
        self.script = normalize_script(script)
        data = Path(__file__).parent / "data"
        # If explicit legacy paths were supplied (legacy callers using
        # l1_path/l2_path/l3_path kwargs), bypass the per-script partition
        # detection entirely and use the supplied paths directly.
        if legacy_paths is not None:
            self._paths = legacy_paths
        else:
            partition_files = _resolve_paths_for_script(
                data, self.script, patches_path=patches_path
            )
            # If patches_path was supplied (tests / explicit override), the
            # per-script files live in its parent directory, not in the bundled
            # data dir. Re-resolve relative to that sibling directory so the
            # presence check matches user-supplied fixtures.
            if patches_path is not None:
                sibling_files = _resolve_paths_for_script(
                    patches_path.parent, self.script, patches_path=patches_path
                )
                any_partition_present = _has_partition_data(sibling_files)
            else:
                any_partition_present = _has_partition_data(partition_files)
            if any_partition_present:
                if patches_path is not None:
                    self._paths = sibling_files
                else:
                    self._paths = partition_files
            else:
                if not _LEGACY_WARNED:
                    warnings.warn(
                        "Single-tier legacy data files (decomp_l1.txt etc.) are "
                        "deprecated and will be removed in v0.4. Run "
                        "`python scripts/classify.py` to migrate to per-script "
                        "files.",
                        DeprecationWarning,
                        stacklevel=3,
                    )
                    _LEGACY_WARNED = True
                self._paths = _legacy_paths(data, patches_path=patches_path)
        self._cache: dict[str, list[tuple[str, int]] | None] = {}
        self._merged: dict[str, list[tuple[str, int]]] = {}
        for path in self._paths:
            if not path.exists() or path.stat().st_size == 0:
                continue
            partial = _load_dsl_txt(path)
            for char, decomp in partial.items():
                self._merged[char] = decomp

    @staticmethod
    def _resolve(
        script: str, patches_path: Path | None
    ) -> tuple[Path, ...]:
        # When a patches_path is supplied (typically by tests or explicit
        # user override), resolve sibling per-script files from its parent
        # directory; otherwise fall back to the bundled data dir.
        if patches_path is not None:
            data = patches_path.parent
        else:
            data = Path(__file__).parent / "data"
        return _resolve_paths_for_script(data, script, patches_path=patches_path)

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
    *,
    script: str | None = None,
    patches_path: Path | None = None,
    # Legacy kwargs (deprecated; slated for removal in v0.4).
    l1_path: Path | None = None,
    l2_path: Path | None = None,
    l3_path: Path | None = None,
) -> Loader:
    """Construct (or return cached singleton) Loader instance for `script`.

    `script=None` resolves to `"zh-Hans"`.

    The ``l1_path``/``l2_path``/``l3_path`` kwargs are legacy and deprecated
    (slated for removal in v0.4). When supplied they emit a
    :class:`DeprecationWarning` and force the loader to use the legacy
    single-tier file layout directly from the supplied paths (with bundled
    defaults for any that are None).
    """
    legacy_kwargs_provided = any(p is not None for p in (l1_path, l2_path, l3_path))
    if legacy_kwargs_provided:
        warnings.warn(
            "Passing l1_path/l2_path/l3_path to make_loader is deprecated "
            "and will be removed in v0.4. Use script=... and/or patches_path "
            "with the per-script partition files instead.",
            DeprecationWarning,
            stacklevel=2,
        )

    normalized = normalize_script(script)
    if legacy_kwargs_provided:
        data = Path(__file__).parent / "data"
        legacy_default_dir = data
        resolved_l1 = l1_path if l1_path is not None else (legacy_default_dir / "decomp_l1.txt")
        resolved_l2 = l2_path if l2_path is not None else (legacy_default_dir / "decomp_l2.txt")
        resolved_l3 = l3_path if l3_path is not None else (legacy_default_dir / "decomp_l3.txt")
        legacy_paths_list: list[Path] = [resolved_l1, resolved_l2, resolved_l3]
        if patches_path is not None:
            legacy_paths_list.append(patches_path)
        else:
            legacy_paths_list.append(legacy_default_dir / "decomp_patches.txt")
        legacy_paths = tuple(legacy_paths_list)
        # Bypass the singleton cache: legacy callers always want a fresh
        # loader instance bound to their explicit files.
        loader = Loader(
            script=normalized,
            patches_path=patches_path,
            legacy_paths=legacy_paths,
        )
        return loader

    cached = Loader._instance.get(normalized)
    if cached is not None and cached._paths == Loader._resolve(
        normalized, patches_path
    ):
        return cached
    loader = Loader(script=normalized, patches_path=patches_path)
    Loader._instance[normalized] = loader
    return loader


def clear_cache() -> None:
    """Reset all per-script loader singletons; next get() rebuilds from disk.

    Also resets the ``_LEGACY_WARNED`` process-global so tests exercising the
    legacy fallback path can reliably observe the ``DeprecationWarning``.
    """
    global _LEGACY_WARNED
    Loader._instance.clear()
    _LEGACY_WARNED = False
