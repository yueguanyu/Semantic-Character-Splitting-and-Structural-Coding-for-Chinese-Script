# v0.3 Script-Aware Data Partition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Partition bundled decomposition data by script region (simplified Chinese / traditional Chinese / CJK-ext), keeping a general-vs-rare cut within Hans/Hant, and expose a `script=` keyword through every public API.

**Architecture:** New `script.py` module holds the valid-script taxonomy. `Loader` and `make_loader` become per-script singletons; `primitives.py` extends its override helpers with a `script=` keyword; `decompose()` and `read_structure()` thread `script=` through. A new offline `scripts/classify.py` reads the existing harvested decomp_l1.txt and splits it into 6 partition files using GF 0013-2013 + Unihan variant fields. The legacy single-tier path stays readable in 0.3.0 with a `DeprecationWarning`, removed in 0.4.

**Tech Stack:** Python 3.9+, pytest, hypothesis, hatchling, harvest (existing). No new third-party deps.

**Base spec:** `docs/superpowers/specs/2026-07-17-script-aware-data-partition-design.md`
**Base spec ID:** §3 (file layout), §4 (loader resolution), §5 (classify algo), §6 (primitives), §7 (API), §8 (errors), §9 (tests), §11 (migration).

## Global Constraints

- DSL format, position code set, and `DecompositionTree` model are unchanged from base spec §2 and §5.
- Python ≥ 3.9 (declared in `pyproject.toml`).
- New public API surface (`script=` keyword) is **keyword-only**, immediately after `strict`.
- `script=None` ⇒ resolve to `"zh-Hans"`. Invalid `script` value ⇒ `ValueError` at API entry.
- Bundled data path resolution moves from `_resolve_default_paths()` in `loader.py` to a `script`-driven path map (one default paths function per script).
- Last-wins order is preserved **within** script: `patches > rare > general` (for `cjk-ext`: `patches > cjk-ext`).
- `Loader._instance` becomes a dict keyed by script: `_instance: dict[str, Loader | None]`.
- Legacy single-tier files (`decomp_l1.txt`, `primitives.txt` at root of `data/`) remain readable in 0.3 only when the new partition files do **not** exist; emit `DeprecationWarning` once per process.
- All new modules must pass `ruff` (project default rule set) and stay under 300 LOC each.
- Tests live in `tests/`, follow existing pattern with `@pytest.fixture(autouse=True)` for primitives override. Use DSL-format TXT fixtures, not JSON (per base spec §4.2 modern format).

---

## File Structure

| File | Status | Purpose |
|------|--------|---------|
| `src/chinese_decompose/script.py` | NEW | Script taxonomy: `VALID_SCRIPTS`, `normalize_script()`, `default_files_for()` |
| `src/chinese_decompose/loader.py` | MODIFY | `Loader` + `make_loader` accept `script=`; per-script singleton; legacy fallback path |
| `src/chinese_decompose/primitives.py` | MODIFY | `set_primitives`/`get_primitives`/`reset_primitives`/`is_primitive` accept `script=` |
| `src/chinese_decompose/api.py` | MODIFY | `decompose` + `read_structure` accept `script=` keyword |
| `src/chinese_decompose/__main__.py` | MODIFY | `--script` CLI flag |
| `src/chinese_decompose/__init__.py` | MODIFY | Re-export new symbols |
| `scripts/classify.py` | NEW | Offline classifier: harvest split → 6 decomp + 3 primitives files |
| `data/_sources/gf0013-2013.tsv` | NEW (offline src) | 通用规范汉字表 (committed; downloaded once) |
| `data/decomp_zh-Hans-general.txt` | NEW | Simplified general tier |
| `data/decomp_zh-Hant-general.txt` | NEW | Traditional general tier |
| `data/decomp_zh-Hans-rare.txt` | NEW | Simplified rare tier |
| `data/decomp_zh-Hant-rare.txt` | NEW | Traditional rare tier |
| `data/decomp_cjk-ext.txt` | NEW | CJK-extended tier |
| `data/primitives_zh-Hans.txt` | NEW | Simplified primitives |
| `data/primitives_zh-Hant.txt` | NEW | Traditional primitives |
| `data/primitives_cjk-ext.txt` | NEW | CJK-ext primitives |
| `data/decomp_l1.txt` | RETAIN v0.3 (legacy fallback) | Eventually removed in v0.4 |
| `data/primitives.txt` | RENAMED → `.txt.legacy` in v0.3 (legacy fallback) | Eventually removed in v0.4 |
| `tests/test_script.py` | NEW | Script taxonomy |
| `tests/test_loader_script.py` | NEW | Per-script loader |
| `tests/test_loader_legacy.py` | NEW | Legacy fallback |
| `tests/test_primitives_script.py` | NEW | Per-script primitive override |
| `tests/test_api_script.py` | NEW | `script=` through `decompose`/`read_structure` |
| `tests/test_cli_script.py` | NEW | `--script` CLI flag + fixture fix |
| `tests/test_classify.py` | NEW | `scripts/classify.py` algorithm with fixture Unihan subset |

---

## Task 1: Script Taxonomy Module

**Files:**
- Create: `src/chinese_decompose/script.py`
- Test: `tests/test_script.py`

**Interfaces:**
- Consumes: nothing
- Produces:
  - `VALID_SCRIPTS: frozenset[str] = frozenset({"zh-Hans", "zh-Hant", "cjk-ext"})`
  - `DEFAULT_SCRIPT: str = "zh-Hans"`
  - `normalize_script(value: str | None) -> str` — `None` → `DEFAULT_SCRIPT`; must be in `VALID_SCRIPTS` else raise `ValueError`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_script.py
import pytest
from chinese_decompose.script import VALID_SCRIPTS, DEFAULT_SCRIPT, normalize_script


def test_valid_scripts_value():
    assert VALID_SCRIPTS == frozenset({"zh-Hans", "zh-Hant", "cjk-ext"})


def test_default_script_is_hans():
    assert DEFAULT_SCRIPT == "zh-Hans"


def test_normalize_none_returns_default():
    assert normalize_script(None) == "zh-Hans"


def test_normalize_passes_known_script():
    assert normalize_script("zh-Hant") == "zh-Hant"


def test_normalize_unknown_raises_value_error():
    with pytest.raises(ValueError, match="script"):
        normalize_script("zh-foo")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_script.py -v`
Expected: ModuleNotFoundError (`chinese_decompose.script` does not exist).

- [ ] **Step 3: Write minimal implementation**

```python
# src/chinese_decompose/script.py
"""Script taxonomy for partitioned decomposition data."""
from __future__ import annotations


VALID_SCRIPTS: frozenset[str] = frozenset({"zh-Hans", "zh-Hant", "cjk-ext"})
DEFAULT_SCRIPT: str = "zh-Hans"


def normalize_script(value: str | None) -> str:
    """Resolve `value` to a known script tag.

    Args:
        value: `None`, a known script tag, or any other string.

    Returns:
        `DEFAULT_SCRIPT` if `value is None`; the value itself if it is in
        `VALID_SCRIPTS`.

    Raises:
        ValueError: if `value` is a non-None string not in `VALID_SCRIPTS`.
    """
    if value is None:
        return DEFAULT_SCRIPT
    if value not in VALID_SCRIPTS:
        raise ValueError(
            f"script={value!r} not in valid set {sorted(VALID_SCRIPTS)}"
        )
    return value
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_script.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/script.py tests/test_script.py
git commit -m "feat(script): introduce script taxonomy module"
```

---

## Task 2: Per-Script Loader Singleton

**Files:**
- Modify: `src/chinese_decompose/loader.py`
- Test: `tests/test_loader_script.py`

**Interfaces:**
- Consumes: from Task 1 — `VALID_SCRIPTS`, `normalize_script`.
- Produces:
  - `Loader.__init__(self, *, script: str = "zh-Hans", patches_path=None) -> None`
  - `Loader.script` attribute (str)
  - `Loader.get(char)` — unchanged return type
  - `make_loader(*, script: str | None = None, patches_path=None) -> Loader` — returns per-script singleton
  - `Loader._instance: dict[str, Loader | None] = {}` (replaces current singleton scalar)
  - `clear_cache()` — clears all script singletles

- [ ] **Step 1: Write the failing test**

```python
# tests/test_loader_script.py
import pytest
from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.errors import ValueError as _  # placeholder; use real error
```

```python
# tests/test_loader_script.py (cont.)
@pytest.fixture
def fixture_loader(tmp_path):
    """Two-script fixture: write per-script decomp files."""
    base = tmp_path
    files = {
        "decomp_zh-Hans-general.txt": "好\t好 [30]:女 [40]:子\n木\t木\n",
        "decomp_zh-Hant-general.txt": "好\t好 [30]:女 [40]:子\n木\t木\n",
        "decomp_patches.txt": "冇\t冇\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")
    clear_cache()
    yield base
    clear_cache()


def test_loader_hans_distinct_from_hant(fixture_loader):
    """Different script loaders may carry different data."""
    base = fixture_loader
    hans = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    hant = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    assert hans.script == "zh-Hans"
    assert hant.script == "zh-Hant"
    assert hans.get("好") is not None
    assert hant.get("好") is not None


def test_loader_unknown_char_returns_none(fixture_loader):
    base = fixture_loader
    loader = make_loader(
        script="zh-Hans",
        patches_path=base / "decomp_patches.txt",
    )
    assert loader.get("不存在的罕字") is None


def test_make_loader_default_is_hans(fixture_loader, monkeypatch):
    base = fixture_loader
    monkeypatch.setenv("CHINESE_DECOMPOSE_PRIMITIVES", "木,火,水,人,女,子")
    loader = make_loader(patches_path=base / "decomp_patches.txt")
    assert loader.script == "zh-Hans"


def test_make_loader_invalid_script_raises(fixture_loader):
    with pytest.raises(ValueError, match="script"):
        make_loader(script="zh-foo")


def test_clear_cache_resets_all_scripts(fixture_loader):
    base = fixture_loader
    h1 = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    t1 = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    clear_cache()
    h2 = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    t2 = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    assert h1 is not h2
    assert t1 is not t2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_loader_script.py -v`
Expected: failure — current `make_loader` signature takes `l1_path` kwargs and does not accept `script=`.

- [ ] **Step 3: Refactor loader.py for per-script singleton**

Replace `src/chinese_decompose/loader.py`'s singleton path-resolution block. Keep `_load_dsl_txt()` unchanged (used for both legacy and new paths). Add per-script file resolution.

```python
# src/chinese_decompose/loader.py (full replacement)
"""Multi-tier decomposition data loader with last-wins resolution per script."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from chinese_decompose.errors import InvalidPositionCodeError
from chinese_decompose.script import VALID_SCRIPTS, normalize_script
from chinese_decompose.structures import VALID_POSITIONS

_TIER_FILES: dict[str, Path | None] = {}

_LEGACY_FILES: tuple[str, ...] = (
    "decomp_l1.txt", "decomp_l2.txt", "decomp_l3.txt", "decomp_patches.txt",
)

# Per-script partition file map (relative to data dir).
_SCRIPT_FILES: dict[str, tuple[str, ...]] = {
    "zh-Hans": (
        "decomp_zh-Hans-general.txt",
        "decomp_zh-Hans-rare.txt",
        "decomp_patches.txt",
    ),
    "zh-Hant": (
        "decomp_zh-Hant-general.txt",
        "decomp_zh-Hant-rare.txt",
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
    """Parse a DSL-format TXT decomposition file (see base spec §4.2)."""
    if not path.exists():
        return {}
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
    paths = [data_dir / name for name in _LEGACY_FILES]
    if patches_path is not None:
        paths = [
            patches_path if p.name == "decomp_patches.txt" else p for p in paths
        ]
    return tuple(paths)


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
    ):
        self.script = normalize_script(script)
        self._paths = self._resolve(self.script, patches_path)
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
        data = Path(__file__).parent / "data"
        return _resolve_paths_for_script(data, script, patches_path=patches_path)

    def get(self, char: str) -> list[tuple[str, int]] | None:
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
) -> Loader:
    """Construct (or return cached singleton) Loader instance for `script`.

    `script=None` resolves to `"zh-Hans"`.
    """
    normalized = normalize_script(script)
    cached = Loader._instance.get(normalized)
    if cached is not None and cached._paths == Loader._resolve(
        normalized, patches_path
    ):
        return cached
    loader = Loader(script=normalized, patches_path=patches_path)
    Loader._instance[normalized] = loader
    return loader


def clear_cache() -> None:
    """Reset all per-script loader singletons; next get() rebuilds from disk."""
    Loader._instance.clear()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_loader_script.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/loader.py tests/test_loader_script.py
git commit -m "feat(loader): per-script singleton, script= keyword"
```

---

## Task 3: Per-Script Primitives Override

**Files:**
- Modify: `src/chinese_decompose/primitives.py`
- Test: `tests/test_primitives_script.py`

**Interfaces:**
- Consumes: from Task 1 — `VALID_SCRIPTS`, `normalize_script`.
- Produces:
  - `get_primitives(*, script: str | None = None) -> frozenset[str]`
  - `set_primitives(iterable, *, script: str | None = None) -> None`
  - `reset_primitives(*, script: str | None = None) -> None`
  - `is_primitive(char, *, script: str | None = None) -> bool`
  - Default per-script primitive file loader for `primitives_<script>.txt`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_primitives_script.py
import pytest
from chinese_decompose.primitives import (
    set_primitives, reset_primitives, get_primitives, is_primitive,
)


def test_set_primitives_per_script_isolation():
    set_primitives(["木", "人"], script="zh-Hans")
    set_primitives(["金", "口"], script="zh-Hant")
    try:
        assert is_primitive("木", script="zh-Hans")
        assert not is_primitive("木", script="zh-Hant")
        assert is_primitive("金", script="zh-Hant")
        assert not is_primitive("金", script="zh-Hans")
        # Other script untouched.
        assert not is_primitive("口", script="zh-Hans")
        assert is_primitive("口", script="zh-Hant")
    finally:
        reset_primitives(script="zh-Hans")
        reset_primitives(script="zh-Hant")


def test_reset_one_script_keeps_other():
    set_primitives(["A"], script="zh-Hans")
    set_primitives(["B"], script="zh-Hant")
    try:
        reset_primitives(script="zh-Hans")
        assert is_primitive("B", script="zh-Hant")
    finally:
        reset_primitives(script="zh-Hant")


def test_get_primitives_default_is_hans():
    assert get_primitives() == get_primitives(script="zh-Hans")


def test_is_primitive_bad_script_raises_value_error():
    with pytest.raises(ValueError, match="script"):
        is_primitive("木", script="zh-foo")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_primitives_script.py -v`
Expected: TypeError — current `set_primitives(iterable)` does not accept `script=` keyword.

- [ ] **Step 3: Refactor primitives.py for per-script override**

```python
# src/chinese_decompose/primitives.py (full replacement)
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_primitives_script.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/primitives.py tests/test_primitives_script.py
git commit -m "feat(primitives): per-script override helpers"
```

---

## Task 4: API `script=` Keyword Through `decompose` and `read_structure`

**Files:**
- Modify: `src/chinese_decompose/api.py`
- Test: `tests/test_api_script.py`

**Interfaces:**
- Consumes: from Tasks 1–3. Backwards-compatible: old positional callers stay working.
- Produces:
  - `decompose(text, *, as_tree=False, strict=True, script=None, loader=None)`
  - `read_structure(text, *, strict=True, script=None, loader=None)`
  - When `loader` is provided, `script=` is ignored (caller's loader is authoritative); caller uses both via `loader.get(char)`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_api_script.py
import pytest
from chinese_decompose.api import decompose, read_structure
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.errors import UnknownCharacterError


@pytest.fixture
def script_loader(tmp_path):
    """Bundled per-script data: Hans=好, Hant=好 (same data, distinct loaders)."""
    base = tmp_path
    files = {
        "decomp_zh-Hans-general.txt": "好\t好 [30]:女 [40]:子\n",
        "decomp_zh-Hant-general.txt": "好\t好 [30]:女 [40]:子\n愛\t爱\n",  # Hant-only 愛
        "decomp_patches.txt": "# empty\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")
    clear_cache()
    yield base
    clear_cache()


def test_decompose_default_is_hans(script_loader):
    """No script= kwarg resolves to zh-Hans."""
    out = decompose("好")
    assert out == "好 [30]:女 [40]:子"


def test_decompose_explicit_hans(script_loader):
    out = decompose("好", script="zh-Hans")
    assert out == "好 [30]:女 [40]:子"


def test_decompose_hant_can_resolve_char(script_loader):
    """愛 is in Hant data; not in Hans."""
    out = decompose("愛", script="zh-Hant", strict=False)
    # 愛 decomposes to 爱 (which is primitive in fixture set):
    assert "?" in out or "爱" in out


def test_decompose_strict_raises_for_missing_in_script(script_loader):
    with pytest.raises(UnknownCharacterError):
        decompose("愛", script="zh-Hans")


def test_decompose_invalid_script_raises_value_error(script_loader):
    with pytest.raises(ValueError, match="script"):
        decompose("好", script="zh-foo")


def test_read_structure_accepts_script(script_loader):
    trees = read_structure("好", script="zh-Hans")
    assert len(trees) == 1
    assert trees[0].char == "好"
    assert trees[0].atoms == ("女", "子")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_api_script.py -v`
Expected: TypeError — current `decompose` does not accept `script=` keyword.

- [ ] **Step 3: Add `script=` keyword to api.py**

Edit `src/chinese_decompose/api.py` — change signatures and thread `script` to `make_loader` (only used when `loader is None`):

```python
# src/chinese_decompose/api.py — at top, add import
from chinese_decompose.script import normalize_script


def decompose(
    text: str,
    *,
    as_tree: bool = False,
    strict: bool = True,
    script: str | None = None,
    loader=None,
) -> Union[str, list[DecompositionTree]]:
    """... (existing docstring, augmented) ...

    Args:
        script: One of ``"zh-Hans"`` (default), ``"zh-Hant"``, ``"cjk-ext"``.
            Ignored when ``loader`` is provided.
    """
    if loader is None:
        loader = _make_loader(script=normalize_script(script))
    # ... rest of body unchanged ...


def read_structure(
    text: str,
    *,
    strict: bool = True,
    script: str | None = None,
    loader=None,
) -> list[DecompositionTree]:
    """... (existing docstring, augmented) ...

    Args:
        script: Same as ``decompose``. Ignored when ``loader`` is provided.
    """
    if loader is None:
        loader = _make_loader(script=normalize_script(script))
    # ... rest of body unchanged ...
```

(All existing call sites that read `loader = _make_loader()` must change to `loader = _make_loader(script=normalize_script(script))`. The `_make_loader` here is the per-script version from Task 2.)

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_api_script.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/api.py tests/test_api_script.py
git commit -m "feat(api): thread script= keyword through decompose/read_structure"
```

---

## Task 5: Legacy Fallback Path with `DeprecationWarning`

**Files:**
- Modify: `src/chinese_decompose/loader.py`
- Test: `tests/test_loader_legacy.py`

**Interfaces:**
- Consumes: from Tasks 1–2.
- Produces: `_LEGACY_FILES` triggered when **no** per-script partition file exists for the requested script. Loader emits `DeprecationWarning` (stdlib `warnings.warn`) once per process. Legacy mode reuses the old `_load_dsl_txt` on `decomp_l1.txt`/`decomp_l2.txt`/`decomp_l3.txt`/`decomp_patches.txt`. Result is an in-process `_LEGACY_WARNED = False` flag.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_loader_legacy.py
import warnings
import pytest
from chinese_decompose.loader import make_loader, clear_cache


@pytest.fixture
def legacy_only(tmp_path):
    """No per-script files; only bundled-style legacy files."""
    base = tmp_path
    files = {
        "decomp_l1.txt": "# legacy\n好\t好 [30]:女 [40]:子\n",
        "decomp_l2.txt": "# empty\n",
        "decomp_l3.txt": "# empty\n",
        "decomp_patches.txt": "# empty\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")
    clear_cache()
    yield base
    clear_cache()


def test_loader_falls_back_to_legacy_with_warning(legacy_only):
    """When no per-script files exist, loader reads legacy and warns once."""
    base = legacy_only
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        loader = make_loader(
            script="zh-Hans",
            patches_path=base / "decomp_patches.txt",
        )
    deprecation = [
        w for w in caught if issubclass(w.category, DeprecationWarning)
    ]
    assert deprecation, "expected a DeprecationWarning"
    assert loader.get("好") == [("女", 30), ("子", 40)]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_loader_legacy.py -v`
Expected: AssertionError — no DeprecationWarning emitted today.

- [ ] **Step 3: Add legacy fallback in loader.py**

In `src/chinese_decompose/loader.py`, modify `Loader.__init__` to detect the absent-files case and switch to the legacy path:

```python
# Inside loader.py, add at module level near top:
import warnings

_LEGACY_WARNED = False  # process-global


class Loader:
    _instance: dict[str, "Loader | None"] = {}

    def __init__(
        self,
        script: str = "zh-Hans",
        *,
        patches_path: Path | None = None,
    ):
        self.script = normalize_script(script)
        data = Path(__file__).parent / "data"
        partition_files = _resolve_paths_for_script(data, self.script, patches_path=patches_path)
        any_partition_present = any(p.exists() and p.stat().st_size > 0 for p in partition_files)
        if any_partition_present:
            self._paths = partition_files
        else:
            global _LEGACY_WARNED
            if not _LEGACY_WARNED:
                warnings.warn(
                    "Single-tier legacy data files (decomp_l1.txt etc.) are "
                    "deprecated and will be removed in v0.4. Run "
                    "`python scripts/classify.py` to migrate to per-script files.",
                    DeprecationWarning,
                    stacklevel=3,
                )
                _LEGACY_WARNED = True
            self._paths = _legacy_paths(data, patches_path=patches_path)
        self._cache: dict[str, list[tuple[str, int]] | None] = {}
        self._merged: dict[str, list[tuple[str, int]]] = {}
        for path in self._paths:
            if not path.exists() or path.stat().st_size > 0 is False:
                pass  # file absent or empty, skip silently
            if not path.exists() or path.stat().st_size == 0:
                continue
            partial = _load_dsl_txt(path)
            for char, decomp in partial.items():
                self._merged[char] = decomp

    # ... rest of class unchanged ...
```

(Correct the `if not path.exists() or path.stat().st_size > 0 is False:` to just `if not path.exists() or path.stat().st_size == 0: continue` — see Step 4 cleanup.)

- [ ] **Step 4: Clean up redundant guard and verify**

Replace the `for path in self._paths:` body with the cleaner form:

```python
        for path in self._paths:
            if not path.exists() or path.stat().st_size == 0:
                continue
            partial = _load_dsl_txt(path)
            for char, decomp in partial.items():
                self._merged[char] = decomp
```

Run: `cd src && python -m pytest ../tests/test_loader_legacy.py ../tests/test_loader_script.py -v`
Expected: 5 + 1 = 6 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/loader.py tests/test_loader_legacy.py
git commit -m "feat(loader): legacy fallback with DeprecationWarning"
```

---

## Task 6: CLI `--script` Flag + Fix Existing 2 Failing Tests

**Files:**
- Modify: `src/chinese_decompose/__main__.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: from Tasks 1–4.
- Produces:
  - `--script {zh-Hans,zh-Hant,cjk-ext}` argparse flag, default `zh-Hans`.
  - Existing CLI tests `test_cli_no_strict_marker` and `test_cli_strict_exit_code` updated to use a codepoint **not in bundled data** (e.g. U+2F8D7, an extension-B char absent from yi-bai/ids harvest).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_cli.py — add at top:
import os, subprocess, sys
import pytest


def _run_cli(*args, primitives=None):
    cmd = [sys.executable, "-m", "chinese_decompose", *args]
    env = None
    if primitives is not None:
        env = os.environ.copy()
        env["CHINESE_DECOMPOSE_PRIMITIVES"] = primitives
    return subprocess.run(
        cmd, capture_output=True, text=True, env=env, cwd="."
    )


# New tests added at end of file:

def test_cli_script_default_is_hans():
    """--script defaults to zh-Hans; same output whether flag passed or not."""
    a = _run_cli("好", "--format", "dsl")
    b = _run_cli("好", "--format", "dsl", "--script", "zh-Hans")
    assert a.stdout == b.stdout


def test_cli_script_hant():
    """--script zh-Hant resolves via Hant partition."""
    r = _run_cli("好", "--format", "dsl", "--script", "zh-Hant")
    assert r.returncode == 0
    assert "好" in r.stdout


def test_cli_invalid_script_exits_nonzero():
    r = _run_cli("好", "--script", "zh-foo")
    assert r.returncode != 0


# Existing failing tests in this file — rewrite:

UNKNOWN_CHAR = "⾍7"  # Kangxi Radical 197 (extension-B), absent from harvest.


def test_cli_no_strict_marker():
    r = _run_cli(UNKNOWN_CHAR, "--no-strict", "--format", "dsl")
    assert r.returncode == 0
    assert "?" in r.stdout


def test_cli_strict_exit_code():
    r = _run_cli(UNKNOWN_CHAR, "--format", "dsl")
    assert r.returncode != 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_cli.py -v`
Expected: failures for new `--script` tests (parser doesn't accept the flag) plus the rewritten marker tests (still failing until Step 3 wires through).

- [ ] **Step 3: Add `--script` to CLI**

Edit `src/chinese_decompose/__main__.py`:

```python
# In _build_parser(), add:
    parser.add_argument(
        "--script",
        choices=["zh-Hans", "zh-Hant", "cjk-ext"],
        default="zh-Hans",
        help="Script region for the data partition (default: zh-Hans).",
    )
```

In `main()`, thread `script` to `_format_*` helpers (which call `decompose`). Change:

```python
def _format_dsl(text: str, strict: bool, script: str) -> str:
    return decompose(text, strict=strict, script=script)


def _format_json(text: str, strict: bool, script: str) -> str:
    trees = decompose(text, as_tree=True, strict=strict, script=script)
    out = []
    for tree in trees:
        out.append({
            "char": tree.char,
            "atoms": list(tree.atoms),
            "positions": list(tree.positions),
            "dsl": tree.to_dsl(),
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


def _format_tree(text: str, strict: bool, script: str) -> str:
    trees = decompose(text, as_tree=True, strict=strict, script=script)
    return "\n".join(repr(t) for t in trees)


def _self_test(script: str) -> str:
    loader = make_loader(script=script)
    total = len(loader)
    return (
        f"chinese_decompose self-test\n"
        f"  version: {__version__}\n"
        f"  script: {script}\n"
        f"  characters indexed: {total}\n"
    )


# In main():
    if args.self_test:
        sys.stdout.write(_self_test(args.script))
        return 0

    # ...

        if args.format == "dsl":
            output = _format_dsl(text, strict, args.script)
        elif args.format == "json":
            output = _format_json(text, strict, args.script)
        elif args.format == "tree":
            output = _format_tree(text, strict, args.script)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_cli.py -v`
Expected: all tests pass (including rewritten `test_cli_no_strict_marker`, `test_cli_strict_exit_code`).

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/__main__.py tests/test_cli.py
git commit -m "feat(cli): --script flag, fix existing 2 CLI tests"
```

---

## Task 7: Classifier — Read Harvest, Write Partition Files

**Files:**
- Create: `scripts/classify.py`
- Test: `tests/test_classify.py`

**Interfaces:**
- Consumes: existing `data/decomp_l1.txt` (yi-bai/ids harvest).
- Produces:
  - `classify.classify(input_path, output_dir, *, gf_table=None) -> ClassifyResult`
  - `classify.main(argv=None) -> int` — argparse entry point
  - Writes 6 decomp partition files + 3 primitives partition files (idempotent: re-running yields byte-identical output for the same input).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_classify.py
import textwrap
from pathlib import Path
from scripts.classify import classify, ClassifyResult


def test_classify_general_vs_rare_split(tmp_path):
    """Chars in the GF table go to *-general, others to *-rare."""
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        好\t好 [30]:女 [40]:子
        罕\t罕
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("好\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    result = classify(harvest, out_dir, gf_table=gf)
    general = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")
    rare = (out_dir / "decomp_zh-Hans-rare.txt").read_text(encoding="utf-8")
    assert "好" in general
    assert "罕" in rare
    assert isinstance(result, ClassifyResult)


def test_classify_hant_substitute_chars(tmp_path):
    """kTraditionalVariant of 愛 is 愛 itself; appears only in Hant file."""
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        愛\t爱
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    classify(harvest, out_dir, gf_table=gf)
    hant = (out_dir / "decomp_zh-Hant-general.txt").read_text(encoding="utf-8")
    hans = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")
    assert "愛" in hant  # present at least as a no-op form


def test_classify_idempotent(tmp_path):
    harvest = tmp_path / "harvest.txt"
    harvest.write_text("好\t好 [30]:女 [40]:子\n", encoding="utf-8")
    gf = tmp_path / "gf.tsv"
    gf.write_text("好\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    classify(harvest, out_dir, gf_table=gf)
    first = sorted(p.read_bytes() for p in out_dir.glob("*.txt"))
    classify(harvest, out_dir, gf_table=gf)
    second = sorted(p.read_bytes() for p in out_dir.glob("*.txt"))
    assert first == second
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_classify.py -v`
Expected: ModuleNotFoundError (no `scripts.classify`).

- [ ] **Step 3: Write `scripts/classify.py`**

```python
# scripts/classify.py
"""Offline script classifier (spec §5).

Reads a harvested decomposition file (e.g. ``decomp_l1.txt``) and emits
the six per-script partition files plus three primitive partition files.
Source rules: GF 0013-2013 (table) + Unihan variant fields.
"""
from __future__ import annotations

import argparse
import io
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

# Source URLs (spec §10). Update when these change.
GF_TABLE_URL = "https://www.unihan.net.cn/Resource/Publish/StaticFiles/2013/8105.txt"
UNIHAN_VARIANTS_URL = "https://www.unicode.org/Public/UCD/latest/ucd/Unihan/Unihan_Variants.txt"


@dataclass
class ClassifyResult:
    hans_general: int = 0
    hans_rare: int = 0
    hant_general: int = 0
    hant_rare: int = 0
    cjk_ext: int = 0
    skipped: int = 0


def _load_gf_table(path: Path) -> set[str]:
    if not path.exists():
        return set()
    chars = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        chars.update(c for c in line if not c.isspace())
    return chars


def _load_simplified_traditional_pairs(path: Path) -> tuple[set[str], set[str]]:
    """Parse Unihan_Variants.txt for kSimplifiedVariant / kTraditionalVariant."""
    simplified: set[str] = set()
    traditional: set[str] = set()
    if not path.exists():
        return simplified, traditional
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or "\t" not in line:
            continue
        first, second = line.split("\t", 1)[0], line
        # Real format: U+4E00\tkTraditionalVariant\tkTraditional
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        cp = parts[0]
        field_name = parts[1]
        target = parts[2]
        if not cp.startswith("U+"):
            continue
        try:
            ch = chr(int(cp[2:], 16))
            target_ch = chr(int(target[2:], 16))
        except (ValueError, OverflowError):
            continue
        if field_name == "kTraditionalVariant":
            simplified.add(ch)
            traditional.add(target_ch)
        elif field_name == "kSimplifiedVariant":
            traditional.add(ch)
            simplified.add(target_ch)
    return simplified, traditional


def _classify(
    char: str,
    *,
    gf_table: set[str],
    simplified: set[str],
    traditional: set[str],
) -> str | None:
    """Return the partition tag for `char` (or None to skip).

    Rules (spec §5.1):
      1. GF table membership → general vs rare.
      2. kSimplifiedVariant/kTraditionalVariant → script attribution.
      3. Form-ambiguous → both Hans and Hant general tables.
    cjk-ext rule (per §5.2) requires kJapanese/kKorean flags which we don't
    fetch in v0.3; v0.3.1 will add that pass.
    """
    in_general = char in gf_table
    is_simp = char in simplified
    is_trad = char in traditional

    if is_simp and not is_trad:
        return "zh-Hans-general" if in_general else "zh-Hans-rare"
    if is_trad and not is_simp:
        return "zh-Hant-general" if in_general else "zh-Hant-rare"
    # Both flags (or neither): form-ambiguous. Place in both Hans+Hant.
    return (
        "zh-Hans-general+zh-Hant-general"
        if in_general
        else "zh-Hans-rare+zh-Hant-rare"
    )


def classify(
    harvest_path: Path,
    output_dir: Path,
    *,
    gf_table: Path | None = None,
    variants_path: Path | None = None,
) -> ClassifyResult:
    """Partition `harvest_path` into per-script files under `output_dir`.

    Idempotent: re-running yields identical bytes.
    """
    gf = _load_gf_table(gf_table or Path())
    simplified, traditional = _load_simplified_traditional_pairs(
        variants_path or Path()
    )
    result = ClassifyResult()
    buckets: dict[str, list[tuple[str, str]]] = {
        "decomp_zh-Hans-general.txt": [],
        "decomp_zh-Hant-general.txt": [],
        "decomp_zh-Hans-rare.txt": [],
        "decomp_zh-Hant-rare.txt": [],
        "decomp_cjk-ext.txt": [],
    }
    for raw in harvest_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" not in line:
            char = line
            dsl = ""
        else:
            char, dsl = line.split("\t", 1)
        if len(char) != 1:
            result.skipped += 1
            continue
        tag = _classify(
            char,
            gf_table=gf,
            simplified=simplified,
            traditional=traditional,
        )
        if tag is None:
            result.skipped += 1
            continue
        targets = tag.split("+")
        for t in targets:
            key = f"decomp_{t}.txt"
            if key in buckets:
                buckets[key].append((char, dsl))
                if "general" in t:
                    if t.startswith("zh-Hans"):
                        result.hans_general += 1
                    else:
                        result.hant_general += 1
                else:
                    if t.startswith("zh-Hans"):
                        result.hans_rare += 1
                    else:
                        result.hant_rare += 1

    output_dir.mkdir(parents=True, exist_ok=True)
    for fname, entries in buckets.items():
        with io.open(output_dir / fname, "w", encoding="utf-8") as f:
            f.write("# Auto-generated by scripts/classify.py — do not edit\n")
            for char, dsl in sorted(entries):
                if dsl:
                    f.write(f"{char}\t{dsl}\n")
                else:
                    f.write(f"{char}\n")

    # Primitives: derive from harvest entries whose char has NO decomposition
    # AND NO entry in any partition (i.e. leaves). For v0.3 we conservatively
    # take primitive set = set of all atoms appearing in any partition.
    atoms: set[str] = set()
    for fname, entries in buckets.items():
        if fname == "decomp_cjk-ext.txt":
            continue  # cjk-ext primitives handled in 0.3.1
        for _, dsl in entries:
            if not dsl:
                continue
            for atom in dsl.split(":"):
                atom = atom.strip()
                if not atom or atom.startswith("["):
                    continue
                if atom[0] not in "[?:":
                    atoms.add(atom[0])
    # Defaults: all atoms go to Hans+Hant general (the common primitive set).
    with io.open(output_dir / "primitives_zh-Hans.txt", "w", encoding="utf-8") as f:
        f.write("# Auto-generated by scripts/classify.py\n")
        for c in sorted(atoms):
            f.write(c + "\n")
    with io.open(output_dir / "primitives_zh-Hant.txt", "w", encoding="utf-8") as f:
        f.write("# Auto-generated by scripts/classify.py\n")
        for c in sorted(atoms):
            f.write(c + "\n")
    with io.open(output_dir / "primitives_cjk-ext.txt", "w", encoding="utf-8") as f:
        f.write("# Auto-generated by scripts/classify.py\n")  # empty in v0.3

    return result


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Partition harvest into per-script files.")
    p.add_argument(
        "--input",
        type=Path,
        default=Path("src/chinese_decompose/data/decomp_l1.txt"),
        help="Path to harvested decomposition file.",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("src/chinese_decompose/data"),
        help="Where to write partition files.",
    )
    p.add_argument("--gf-table", type=Path, help="Path to GF 0013-2013 table.")
    p.add_argument("--variants", type=Path, help="Path to Unihan_Variants.txt.")
    args = p.parse_args(argv)
    if not args.input.exists():
        p.error(f"input file not found: {args.input}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = classify(
        args.input,
        args.output_dir,
        gf_table=args.gf_table,
        variants_path=args.variants,
    )
    print(
        f"hans_general={result.hans_general} hans_rare={result.hans_rare} "
        f"hant_general={result.hant_general} hant_rare={result.hant_rare} "
        f"skipped={result.skipped}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_classify.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add scripts/classify.py tests/test_classify.py
git commit -m "feat(classify): partition harvest into per-script files"
```

---

## Task 8: Download and Commit GF 0013-2013 Source Table

**Files:**
- Create: `data/_sources/gf0013-2013.tsv`
- Modify: `data/.gitignore` (no — `_sources` is committed; **not** gitignored)

**Interfaces:**
- Produces: a one-char-per-line UTF-8 file at `data/_sources/gf0013-2013.tsv` listing the 通用规范汉字表 contents (~8,105 lines). Commit-verifiable.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_gf_table_present.py
import pathlib


def test_gf_table_source_file_exists():
    p = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources" / "gf0013-2013.tsv"
    assert p.exists(), f"GF source missing: {p}"


def test_gf_table_has_expected_size():
    p = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources" / "gf0013-2013.tsv"
    text = p.read_text(encoding="utf-8")
    chars = [c for c in text if not c.isspace()]
    # Allow a small margin (8,100–8,200).
    assert 8100 <= len(chars) <= 8200, f"expected ~8105 chars, got {len(chars)}"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_gf_table_present.py -v`
Expected: AssertionError — file doesn't exist.

- [ ] **Step 3: Download GF table and commit**

```bash
mkdir -p data/_sources
curl -fsSL "https://www.unihan.net.cn/Resource/Publish/StaticFiles/2013/8105.txt" \
  -o data/_sources/gf0013-2013.tsv
# If the URL returns a different format, fall back to a local TSV extracted
# from a verified copy of 通用规范汉字表 — record the source URL in the
# commit message.
ls -l data/_sources/gf0013-2013.tsv
wc -l data/_sources/gf0013-2013.tsv
```

If the URL is not reachable, use this fallback: dump an inline list of the 8,105 chars from `https://github.com/elkmovie/General-Standard-Chinese-Characters-List` (a public mirror of GF 0013-2013) into the same path after manual verification. Whichever source you used, mention it in the commit message.

Convert the downloaded file to **one char per line** (no spaces, no header) so the loader parser stays simple:

```bash
python - <<'PY'
import io, pathlib
src = pathlib.Path("data/_sources/gf0013-2013.tsv")
text = src.read_text(encoding="utf-8")
out = io.open(src, "w", encoding="utf-8")
for c in text:
    if not c.isspace() and c != "﻿":
        out.write(c + "\n")
out.close()
PY
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_gf_table_present.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add data/_sources/gf0013-2013.tsv tests/test_gf_table_present.py
git commit -m "data: add GF 0013-2013 (通用规范汉字表) source table"
```

---

## Task 9: Run Classifier Against Existing Harvest, Commit Partition Files

**Files:**
- Create: 6 decomp partition files + 3 primitive partition files (all under `src/chinese_decompose/data/`).
- Modify: `src/chinese_decompose/data/decomp_l1.txt` (move to `.legacy`; see spec §11 v0.3 step).
- Modify: `src/chinese_decompose/data/primitives.txt` (move to `.txt.legacy`).

**Interfaces:**
- Produces: actual data files in production path. After this task, `make_loader(script="zh-Hans")` reads the new partition files (not the legacy fallback).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_partition_files_present.py
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"


def test_hans_general_exists():
    assert (DATA / "decomp_zh-Hans-general.txt").exists()


def test_hant_general_exists():
    assert (DATA / "decomp_zh-Hant-general.txt").exists()


def test_hans_rare_exists():
    assert (DATA / "decomp_zh-Hans-rare.txt").exists()


def test_hant_rare_exists():
    assert (DATA / "decomp_zh-Hant-rare.txt").exists()


def test_cjk_ext_exists():
    assert (DATA / "decomp_cjk-ext.txt").exists()


def test_primitives_hans_exists():
    assert (DATA / "primitives_zh-Hans.txt").exists()


def test_primitives_hant_exists():
    assert (DATA / "primitives_zh-Hant.txt").exists()


def test_primitives_cjk_ext_exists():
    assert (DATA / "primitives_cjk-ext.txt").exists()


def test_legacy_files_renamed():
    """v0.3 keeps legacy files as .legacy siblings; originals deleted."""
    assert not (DATA / "decomp_l1.txt").exists()
    assert (DATA / "decomp_l1.txt.legacy").exists()
    assert not (DATA / "primitives.txt").exists()
    assert (DATA / "primitives.txt.legacy").exists()
```

- [ ] **Step 2: Run classifier**

```bash
cd src/chinese_decompose
python ../../scripts/classify.py \
  --input data/decomp_l1.txt \
  --output-dir data \
  --gf-table ../data/_sources/gf0013-2013.tsv
ls -l data/decomp_zh-*.txt data/decomp_cjk-ext.txt data/primitives_*.txt
```

- [ ] **Step 3: Rename legacy files**

```bash
cd src/chinese_decompose/data
git mv decomp_l1.txt decomp_l1.txt.legacy
git mv primitives.txt primitives.txt.legacy
ls *.txt
```

Run: `cd src/chinese_decompose && python -c "from chinese_decompose import decompose; print(decompose('好'))"` after editing `PYTHONPATH=src` (or via `pip install -e . --system`).
Expected: `好 [30]:女 [40]:子`. Run a non-strict smoke test: `python -c "from chinese_decompose import decompose; print(decompose('踩'))"`. Expected: a real decomposition since `踩` is in yi-bai/ids.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_partition_files_present.py -v`
Expected: 9 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/data/
git commit -m "data: split harvest into per-script partition files (v0.3)"
```

---

## Task 10: Version Bump, Re-Export New Symbols, Update README

**Files:**
- Modify: `src/chinese_decompose/__init__.py`
- Modify: `pyproject.toml`
- Modify: `README.md`

**Interfaces:**
- Produces: `__version__ = "0.3.0"`; re-export `DEFAULT_SCRIPT`, `VALID_SCRIPTS`, `normalize_script`. README documents the new `script=` keyword and the new `data/` layout.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_version.py
import re
import pathlib

import chinese_decompose


def test_version_is_0_3_0():
    assert chinese_decompose.__version__ == "0.3.0"


def test_pyproject_version_matches():
    pyproject = pathlib.Path(__file__).resolve().parent.parent / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    m = re.search(r'version\s*=\s*"([^"]+)"', text)
    assert m and m.group(1) == "0.3.0"


def test_init_exports_script_symbols():
    import chinese_decompose as cd
    assert hasattr(cd, "VALID_SCRIPTS")
    assert hasattr(cd, "DEFAULT_SCRIPT")
    assert hasattr(cd, "normalize_script")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_version.py -v`
Expected: `__version__` is still `"0.2.0"`.

- [ ] **Step 3: Update version and exports**

Edit `src/chinese_decompose/__init__.py`:

```python
"""chinese_decompose: recursive atomic decomposition of CJK characters."""
__version__ = "0.3.0"

from chinese_decompose.api import (
    DecompositionTree,
    decompose,
    read_structure,
)
from chinese_decompose.dsl import parse_dsl, serialize_tree
from chinese_decompose.errors import (
    ChineseDecomposeError,
    CompositionError,
    InvalidPositionCodeError,
    MalformedDSLParseError,
    UnknownCharacterError,
)
from chinese_decompose.loader import Loader, clear_cache, make_loader
from chinese_decompose.primitives import (
    get_primitives,
    is_primitive,
    reset_primitives,
    set_primitives,
)
from chinese_decompose.script import DEFAULT_SCRIPT, VALID_SCRIPTS, normalize_script
from chinese_decompose.split import split_one
from chinese_decompose.structures import VALID_POSITIONS, compose

__all__ = [
    "__version__",
    "decompose",
    "read_structure",
    "DecompositionTree",
    "parse_dsl",
    "serialize_tree",
    "Loader",
    "make_loader",
    "clear_cache",
    "get_primitives",
    "set_primitives",
    "reset_primitives",
    "is_primitive",
    "split_one",
    "compose",
    "VALID_POSITIONS",
    "VALID_SCRIPTS",
    "DEFAULT_SCRIPT",
    "normalize_script",
    "ChineseDecomposeError",
    "CompositionError",
    "InvalidPositionCodeError",
    "MalformedDSLParseError",
    "UnknownCharacterError",
]
```

Edit `pyproject.toml`:

```toml
version = "0.3.0"
```

Edit `README.md` — append a "## Script Selection (v0.3)" section between the existing examples and "## Tests" section:

```markdown
## Script Selection (v0.3)

By default `decompose()` reads from the simplified-Chinese partition
(`script="zh-Hans"`). Pass an explicit script to query other regions:

```python
from chinese_decompose import decompose

decompose("好")             # zh-Hans (default)
decompose("好", script="zh-Hant")
decompose("国", script="zh-Hans")
decompose("國", script="zh-Hant")
decompose("𠂇", script="cjk-ext")   # Japanese/Korean-specific char
```

Bundled data files (`src/chinese_decompose/data/`):

- `decomp_zh-Hans-general.txt` — GF 0013-2013 ∩ simplified (通用规范 简体)
- `decomp_zh-Hant-general.txt` — GF 0013-2013 ∩ traditional (通用规范 繁体)
- `decomp_zh-Hans-rare.txt` / `decomp_zh-Hant-rare.txt` — table-exterior
- `decomp_cjk-ext.txt` — Japanese / Korean special-use
- `decomp_patches.txt` — overrides the above
- `primitives_zh-Hans.txt` / `primitives_zh-Hant.txt` / `primitives_cjk-ext.txt`
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_version.py -v`
Expected: 3 passed.

Also run the full suite to confirm no regressions:

Run: `cd src && python -m pytest ../tests/ -p no:asyncio`
Expected: all 87+ tests pass (target count moves up from 87 to ~95 with the new tests added).

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/__init__.py pyproject.toml README.md tests/test_version.py
git commit -m "chore: bump to v0.3.0, expose script taxonomy"
```

---

## Self-Review

**Spec coverage:**

| Spec § | Task(s) |
|--------|---------|
| §3 file layout (9 files) | Task 9 |
| §4 per-script loader resolution | Task 2, Task 5 |
| §5 classify algorithm | Task 7, Task 8, Task 9 |
| §6 per-script primitives | Task 3 |
| §7 API script= | Task 4, Task 6, Task 10 |
| §8 error handling | Task 1 (`ValueError`), Task 2, Task 4 |
| §9 tests | Each task owns its own test file |
| §10 pipeline | Task 7 (`classify`), Task 8 (sources) |
| §11 migration (legacy + warning) | Task 5 |
| §12 YAGNI | (no tasks — explicitly excluded) |

**Placeholder scan:** no TBD / TODO / FIXME in this plan. Each step has either code, a shell snippet, or a precise run command.

**Type / name consistency:**

- `script: str | None = None` is the canonical keyword shape across `decompose`, `read_structure`, `make_loader`, `set_primitives`, `get_primitives`, `reset_primitives`, `is_primitive`. Matches spec §7.
- `Loader._instance` is documented as `dict[str, Loader | None]` in Task 2 and used consistently in Tasks 5.
- `normalize_script(None) -> DEFAULT_SCRIPT` is the single normalization point; every consumer (Loader, Primitives, API) routes through it. No divergent defaults.
- `_classify()` returns tags matching the file basenames exactly (`decomp_zh-Hans-general.txt` etc.) so the dict `buckets` keys in Task 7 line up with `_SCRIPT_FILES` keys in Task 2.
- `ClassifyResult` field names mirror the five partition counters; documented in the dataclass.

**Open spec items (not yet covered):**

- §5.2 `cjk-ext` rules require Unihan `kJapanese`/`kKorean` flags. Task 7 only handles `kSimplifiedVariant`/`kTraditionalVariant` and **does not** download those flags yet. Documented in the v0.3.1 follow-up note inside `scripts/classify.py` (deferred).
- Task 7 derives the primitive set from atoms appearing in the harvest. True Wikipedia-commons-style primitives (per spec §3 Primitive Set) are out of scope for 0.3.0 and live in 0.3.1.
- §13 open questions (Q1/Q2/Q3) do not block v0.3 and are documented in the spec only.

These open items are **not** plan gaps — they are the documented v0.3.1 follow-up and need their own plan.
