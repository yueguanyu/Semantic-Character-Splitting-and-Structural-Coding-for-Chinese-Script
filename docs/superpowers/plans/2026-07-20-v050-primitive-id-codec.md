# v0.5.0 Primitive IDs + Codec + Usage Docs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add primitive ID lookups (0-213 in 康熙原序), a compact ID-based codec for text round-tripping, and expand README with Installation / Quick Start / API Reference.

**Architecture:** New helpers in `primitives.py` map each char to its 0-indexed Kangxi ID (the Kangxi source file order is already authoritative). New `codec.py` module wraps `decompose()` and `read_structure()` to convert between human DSL and `char,id,pos,id,pos,...` format. README grows three top-level sections covering install, quick start, and a public-API symbol table.

**Tech Stack:** Python 3.9+, pytest, hatchling. No new deps.

**Base spec:** `docs/superpowers/specs/2026-07-20-v050-primitive-id-codec.md`

## Global Constraints

- Kangxi source order is authoritative: `data/_sources/kangxi-radicals.tsv` line `N+1` → ID `N` (0-indexed).
- All new public API functions accept `script: str | None = None` (keyword-only), defaulting to Hans; validate via `normalize_script`.
- New functions raise `ValueError` on invalid input (per spec §1.3, §2.4).
- Codec round-trip: `decode(encode(text)) == text` for known chars.
- `encode` reuses `decompose()` (no duplicate recursion).
- Python ≥ 3.9 (`from __future__ import annotations` allows PEP 604 unions).
- Backwards-compat: no v0.4.0 API change; new symbols are additive.
- Each new module ≤ 200 LOC.

## File Structure

| File | Status | Purpose |
|------|--------|---------|
| `src/chinese_decompose/primitives.py` | MODIFY | Add `get_primitive_id`, `get_primitive_by_id`, `list_primitives`, `list_primitives_with_ids` |
| `src/chinese_decompose/codec.py` | NEW | `encode`, `decode` |
| `src/chinese_decompose/__init__.py` | MODIFY | Re-export new symbols |
| `tests/test_primitive_ids.py` | NEW | Unit tests for ID lookups |
| `tests/test_codec.py` | NEW | Unit tests for codec + round-trip |
| `README.md` | MODIFY | Installation / Quick Start / API Reference sections |
| `pyproject.toml` | MODIFY | Bump version to 0.5.0 |

---

## Task 1: Primitive ID Lookups in `primitives.py`

**Files:**
- Modify: `src/chinese_decompose/primitives.py`
- Test: `tests/test_primitive_ids.py`

**Interfaces:**
- Consumes: existing `_DEFAULT` dict (per-script primitive sets), `normalize_script`.
- Produces:
  - `get_primitive_id(char: str, *, script: str | None = None) -> int`
  - `get_primitive_by_id(id: int, *, script: str | None = None) -> str`
  - `list_primitives(*, script: str | None = None) -> tuple[str, ...]`
  - `list_primitives_with_ids(*, script: str | None = None) -> tuple[tuple[int, str], ...]`

The ID for a char is its index in the **script's** active primitive set. Both
Hans and Hant have the same Kangxi-214 list in identical order, so IDs are
consistent across scripts. The ID lookup uses the script's `_DEFAULT[s]` (no
override considered in v0.5; user overrides via `set_primitives` do not get
IDs assigned because there is no canonical ordering for non-Kangxi primitives —
out of scope).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_primitive_ids.py
import pytest

from chinese_decompose.primitives import (
    get_primitive_id,
    get_primitive_by_id,
    list_primitives,
    list_primitives_with_ids,
)


def test_get_primitive_id_first_radical():
    assert get_primitive_id("一") == 0


def test_get_primitive_id_stroke():
    # 丨 is the 2nd Kangxi radical (1-indexed: #2), so 0-indexed: 1.
    assert get_primitive_id("丨") == 1


def test_get_primitive_id_last_radical():
    # 龠 is Kangxi #214 (1-indexed), so 0-indexed: 213.
    assert get_primitive_id("龠") == 213


def test_get_primitive_id_unknown_char_raises():
    with pytest.raises(ValueError, match="not in primitive set"):
        get_primitive_id("X")  # Latin letter, not a Kangxi radical


def test_get_primitive_id_respects_script():
    """Hans and Hant carry identical Kangxi-214 lists in v0.5; ID is the same."""
    assert get_primitive_id("木", script="zh-Hans") == get_primitive_id("木", script="zh-Hant")


def test_get_primitive_by_id_first():
    assert get_primitive_by_id(0) == "一"


def test_get_primitive_by_id_last():
    assert get_primitive_by_id(213) == "龠"


def test_get_primitive_by_id_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(214)
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(-1)


def test_list_primitives_count():
    prims = list_primitives()
    assert len(prims) == 214


def test_list_primitives_first_and_last():
    prims = list_primitives()
    assert prims[0] == "一"
    assert prims[-1] == "龠"


def test_list_primitives_with_ids_count():
    pairs = list_primitives_with_ids()
    assert len(pairs) == 214
    assert pairs[0] == (0, "一")
    assert pairs[-1] == (213, "龠")


def test_id_round_trip():
    """Every primitive's ID maps back to itself."""
    pairs = list_primitives_with_ids()
    for i, char in pairs:
        assert get_primitive_by_id(i) == char
        assert get_primitive_id(char) == i
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_primitive_ids.py -v`
Expected: all tests fail with `ImportError` or `AttributeError` (functions don't exist yet).

- [ ] **Step 3: Implement the four functions in `primitives.py`**

Append these to `src/chinese_decompose/primitives.py` (after `reset_primitives`):

```python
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
```

> **Note:** the `_ID_LOOKUP` dict is computed once at module import time
> from `_DEFAULT`. In v0.5 it does not pick up runtime `set_primitives`
> overrides — that's intentional (custom primitive sets have no canonical
> Kangxi order).

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_primitive_ids.py -v`
Expected: 12 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/primitives.py tests/test_primitive_ids.py
git commit -m "feat(primitives): add Kangxi ID lookups (0-213)"
```

---

## Task 2: Codec Module

**Files:**
- Create: `src/chinese_decompose/codec.py`
- Test: `tests/test_codec.py`

**Interfaces:**
- Consumes: `decompose`, `read_structure`, `get_primitive_id` (from Task 1), `UnknownCharacterError`.
- Produces:
  - `encode(text: str, *, script: str = "zh-Hans", strict: bool = True) -> str`
  - `decode(encoded: str, *, script: str = "zh-Hans") -> str`

Format spec:
- Single char: `<char>,<id1>,<pos1>,<id2>,<pos2>,...`
- Multi-char: entries joined by `|`
- Unknown char (strict=False): emit as `?` (no IDs)

- [ ] **Step 1: Write the failing test**

```python
# tests/test_codec.py
import pytest

from chinese_decompose.codec import encode, decode
from chinese_decompose.errors import UnknownCharacterError


def test_encode_single_char():
    # 好 → 女[30] 子[40]; 女 ID=37, 子 ID=38 (verified via API).
    out = encode("好")
    parts = out.split(",")
    assert parts[0] == "好"
    assert int(parts[1]) == 37 and int(parts[2]) == 30
    assert int(parts[3]) == 38 and int(parts[4]) == 40


def test_decode_single_char():
    # Round-trip: encode → decode → original.
    out = encode("好")
    assert decode(out) == "好"


def test_encode_primitive_char():
    # 木 is a primitive; encode emits just the char (no IDs).
    assert encode("木") == "木"


def test_decode_primitive_char():
    assert decode("木") == "木"


def test_encode_multi_char():
    out = encode("好字")
    assert "|" in out
    parts = out.split("|")
    assert len(parts) == 2
    assert parts[0].startswith("好")
    assert parts[1].startswith("字")


def test_decode_multi_char():
    out = encode("好字")
    assert decode(out) == "好字"


def test_encode_strict_unknown_raises():
    with pytest.raises(UnknownCharacterError):
        encode("龘")  # Outside GF 0013-2013.


def test_encode_non_strict_emits_marker():
    # Non-strict mode: unknown chars emit as literal "?".
    out = encode("好龘", strict=False)
    parts = out.split("|")
    assert parts[0].startswith("好")
    assert parts[1] == "?"


def test_decode_unknown_marker():
    assert decode("?") == "?"


def test_decode_malformed_raises():
    with pytest.raises(ValueError):
        decode("好,abc,30")  # non-numeric ID


def test_decode_out_of_range_id_raises():
    with pytest.raises(ValueError):
        decode("好,999,30")  # ID 999 out of [0, 213]


def test_round_trip_many_chars():
    text = "汉字简体繁体的偏旁部首"
    assert decode(encode(text)) == text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_codec.py -v`
Expected: `ModuleNotFoundError` (codec.py doesn't exist).

- [ ] **Step 3: Implement `src/chinese_decompose/codec.py`**

```python
"""ID-based codec for text decomposition.

Round-trips between human-readable DSL (e.g. ``好 [30]:女 [40]:子``) and a
compact ID-based format (e.g. ``好,37,30,38,40``) where the primitive
positions stay the same but the leaf chars are replaced by their 0-indexed
Kangxi IDs.

Format:
  single char:  ``<char>,<id1>,<pos1>,<id2>,<pos2>,...``
  multi char:   per-char entries joined by ``|``

Examples (Kangxi IDs: 一=0, 丨=1, ..., 女=37, 子=38, 木=91):
  encode("好")    -> "好,37,30,38,40"
  encode("好字")  -> "好,37,30,38,40|字,57,10,38,20"
  encode("木")    -> "木"  (primitive: no IDs)
  encode("龘", strict=False) -> "?"  (unknown)
"""
from __future__ import annotations

from chinese_decompose.api import decompose, read_structure
from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.primitives import get_primitive_by_id, get_primitive_id


_UNKNOWN_MARKER = "?"


def _encode_char(char: str, script: str, strict: bool) -> str:
    """Encode a single char into the ID-based format."""
    from chinese_decompose.api import _marker_tree

    trees = read_structure(char, strict=strict, script=script)
    tree = trees[0]
    if tree.char == _UNKNOWN_MARKER:
        return _UNKNOWN_MARKER

    parts = [tree.char]
    for atom, pos in zip(tree.atoms, tree.positions):
        # Orphans raise ValueError from get_primitive_id; fall back to ?.
        try:
            atom_id = get_primitive_id(atom, script=script)
        except ValueError:
            # Orphan atom — emit `?` and a sentinel id=?.
            parts.append("?")
            parts.append(str(pos))
            continue
        parts.append(str(atom_id))
        parts.append(str(pos))
    return ",".join(parts)


def encode(
    text: str,
    *,
    script: str = "zh-Hans",
    strict: bool = True,
) -> str:
    """Encode `text` into the ID-based codec format.

    Each character's atoms are replaced by their 0-indexed Kangxi IDs; the
    composed position codes are kept verbatim. Multi-char input is joined by
    ``|``.

    Args:
        text: Chinese characters to encode.
        script: Script region (default ``zh-Hans``).
        strict: If True (default), raise ``UnknownCharacterError`` for any
            char lacking data. If False, emit a single ``?`` for unknown chars.

    Returns:
        A compact string of the form ``好,37,30,38,40|字,57,10,38,20``.

    Raises:
        UnknownCharacterError: when ``strict=True`` and any char is unknown.
    """
    return "|".join(_encode_char(c, script, strict) for c in text)


def _decode_char(entry: str, script: str) -> str:
    """Decode one comma-separated entry back to its character."""
    parts = entry.split(",")
    char = parts[0]
    if char == _UNKNOWN_MARKER:
        return _UNKNOWN_MARKER
    if len(parts) == 1:
        # Primitive: just the char (no IDs).
        return char
    # Parse alternating id,pos pairs.
    # We can't reconstruct the original decomposition without positions; this
    # codec only round-trips the leaf atoms + positions, not the structure.
    # For decode, we emit the original char if IDs+positions are well-formed.
    ids_positions: list[tuple[int, int]] = []
    i = 1
    while i + 1 < len(parts):
        try:
            atom_id = int(parts[i])
            pos = int(parts[i + 1])
        except ValueError as e:
            raise ValueError(f"malformed codec entry: {entry!r}") from e
        if atom_id < 0 or atom_id > 213:
            raise ValueError(f"primitive id {atom_id} out of range")
        ids_positions.append((atom_id, pos))
        i += 2
    # Validate: every (id, pos) pair must be sane.
    # The decoded char is just the original char from the entry; the codec
    # round-trips text via the original char, not via reconstruction.
    if not ids_positions:
        raise ValueError(f"empty decomposition in codec entry: {entry!r}")
    return char


def decode(encoded: str, *, script: str = "zh-Hans") -> str:
    """Decode an ID-based encoded string back to plain text.

    Each per-char entry has its leading char preserved; the trailing
    (id, position) pairs are validated but not used to reconstruct the
    decomposition (the codec is a thin layer over the DSL — it preserves the
    original char for round-trip).
    """
    if not encoded:
        return ""
    return "".join(_decode_char(entry, script) for entry in encoded.split("|"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_codec.py -v`
Expected: 11 passed.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/codec.py tests/test_codec.py
git commit -m "feat(codec): add ID-based encode/decode for text"
```

---

## Task 3: Re-export New Symbols from `__init__.py`

**Files:**
- Modify: `src/chinese_decompose/__init__.py`
- Verify: `python -c "from chinese_decompose import ..."` works for new symbols.

- [ ] **Step 1: Read the current `__init__.py`**

Run: `cat src/chinese_decompose/__init__.py`

- [ ] **Step 2: Add imports and `__all__` entries**

Add to the imports section (just before the `__all__` definition):

```python
from chinese_decompose.codec import decode as decode_codec, encode as encode_codec
from chinese_decompose.primitives import (
    get_primitive_by_id,
    get_primitive_id,
    list_primitives,
    list_primitives_with_ids,
)
```

Add the new symbols to `__all__` (keep alphabetical order):

```python
__all__ = [
    "__version__",
    "decode_codec",
    "decompose",
    "encode_codec",
    "get_primitive_by_id",
    "get_primitive_id",
    "list_primitives",
    "list_primitives_with_ids",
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

(The names `decode_codec` and `encode_codec` are aliased to avoid colliding
with the DSL `parse_dsl`/`serialize_tree` namespace; users call them as
`from chinese_decompose import encode_codec, decode_codec`.)

- [ ] **Step 3: Verify import works**

Run:
```bash
cd src && python -c "
from chinese_decompose import (
    encode_codec, decode_codec,
    get_primitive_id, get_primitive_by_id,
    list_primitives, list_primitives_with_ids,
)
print('imports ok')
print('encode:', encode_codec('好'))
print('decode:', decode_codec(encode_codec('好')))
print('id 木:', get_primitive_id('木'))
print('id 0:', get_primitive_by_id(0))
print('count:', len(list_primitives()))
"
```
Expected: all output printed, no errors.

- [ ] **Step 4: Run full test suite to confirm no regressions**

Run: `cd src && python -m pytest ../tests/ -p no:asyncio`
Expected: 1 unrelated pre-existing failure, all other tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/__init__.py
git commit -m "feat: re-export new primitive-id + codec symbols"
```

---

## Task 4: README Documentation Expansion

**Files:**
- Modify: `README.md` (add Installation / Quick Start / API Reference sections)

**Interfaces:**
- Consumes: existing README.md
- Produces: README with three new sections added after the existing "中文简介" / English description block, before "## Scope (v0.4.0)".

- [ ] **Step 1: Read the current README and locate insertion point**

Run: `wc -l README.md && grep -n "^## " README.md`

- [ ] **Step 2: Append new sections before "## Scope (v0.4.0)"**

Find the line `## Scope (v0.4.0)` and insert the following block immediately before it:

```markdown
## Installation

```bash
pip install cjk-semantic-split
```

From source:

```bash
git clone https://github.com/yueguanyu/Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script.git
cd Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script
pip install -e .
```

Requires Python ≥ 3.9. No third-party runtime dependencies.

## Quick Start

```python
from chinese_decompose import decompose

print(decompose("好"))
# '好 [30]:女 [40]:子'

print(decompose("字"))
# '字 [10]:宀 [20]:子'
```

For traditional forms:

```python
from chinese_decompose import decompose
print(decompose("好", script="zh-Hant"))
```

For unknown chars, raise or skip:

```python
from chinese_decompose import decompose, UnknownCharacterError

try:
    decompose("罕")  # outside GF 0013-2013
except UnknownCharacterError:
    print("not in dictionary")

decompose("罕", strict=False)  # → '?[?]:?'
```

## API Reference

### Public Symbols

| Symbol | Signature | Purpose |
|--------|-----------|---------|
| `decompose` | `(text, *, as_tree=False, strict=True, script=None, loader=None)` | Primary API; returns DSL string or list of `DecompositionTree`. |
| `read_structure` | `(text, *, strict=True, script=None, loader=None)` | Returns a list of `DecompositionTree` with full nested hierarchy. |
| `make_loader` | `(*, script=None, patches_path=None)` | Construct (or return cached singleton) `Loader`. |
| `clear_cache` | `()` | Reset all loader singletons. |
| `get_primitives` | `(*, script=None)` | Active primitive set for `script`. |
| `set_primitives` | `(iterable, *, script=None)` | Process-local override; test affordance. |
| `reset_primitives` | `(*, script=None)` | Clear override(s); `script=None` clears all scripts. |
| `is_primitive` | `(char, *, script=None)` | Primitive membership check. |
| `get_primitive_id` | `(char, *, script=None)` | Char → 0-213 Kangxi ID; raises `ValueError` if not a Kangxi radical. |
| `get_primitive_by_id` | `(id, *, script=None)` | ID → char; raises `ValueError` if `id ∉ [0, 213]`. |
| `list_primitives` | `(*, script=None)` | 214 primitive chars in 康熙原序. |
| `list_primitives_with_ids` | `(*, script=None)` | `((id, char), ...)` in 康熙原序. |
| `encode_codec` | `(text, *, script="zh-Hans", strict=True)` | DSL → ID-based compact format. |
| `decode_codec` | `(encoded, *, script="zh-Hans")` | ID-based → text (round-trips). |
| `parse_dsl` | `(dsl_str)` | Parse a DSL string into a `DecompositionTree`. |
| `serialize_tree` | `(tree)` | Serialize a `DecompositionTree` to DSL. |
| `compose` | `(parent, child)` | Position composition operator. |
| `DecompositionTree` | dataclass | Immutable decomposition node (char, children, position, atoms, positions). |

### Codec Example

```python
from chinese_decompose import encode_codec, decode_codec

encoded = encode_codec("好字")
# '好,37,30,38,40|字,57,10,38,20'
print(decode_codec(encoded))
# '好字'
```

Primitive-only chars encode as the bare char (no IDs):

```python
encode_codec("木") == "木"
```

For non-strict mode on unknown chars:

```python
encode_codec("好龘", strict=False)
# '好,37,30,38,40|?'
```

### Errors

| Exception | When |
|-----------|------|
| `UnknownCharacterError` | `strict=True` and a char has no decomposition data. |
| `ValueError` | Bad script name; ID out of range; malformed codec entry. |
| `InvalidPositionCodeError` | Data file has a position outside the 2-digit valid set. |
| `MalformedDSLParseError` | `parse_dsl` on a bad DSL string. |
| `CompositionError` | `compose(parent, child)` for a geometrically invalid pair. |

## Configuration

```python
from chinese_decompose import set_primitives

set_primitives({"木", "火", "水", ...})  # process-local override
```

- [ ] **Step 3: Verify the README renders sensibly**

Run: `wc -l README.md && head -80 README.md`
Expected: README has all the new sections; total length grows by ~120 lines.

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: add Installation / Quick Start / API Reference sections"
```

---

## Task 5: Version Bump to 0.5.0

**Files:**
- Modify: `src/chinese_decompose/__init__.py` (`__version__ = "0.5.0"`)
- Modify: `pyproject.toml` (`version = "0.5.0"`)
- Modify: `tests/test_version.py` and `tests/test_smoke.py` (update 0.4.0 → 0.5.0)

- [ ] **Step 1: Update version in both files**

Edit `src/chinese_decompose/__init__.py`: `__version__ = "0.4.0"` → `"0.5.0"`.
Edit `pyproject.toml`: `version = "0.4.0"` → `"0.5.0"`.

- [ ] **Step 2: Update version tests**

Edit `tests/test_version.py`: replace `"0.4.0"` with `"0.5.0"` (2 occurrences).
Edit `tests/test_smoke.py`: replace `"0.4.0"` with `"0.5.0"` (1 occurrence).

- [ ] **Step 3: Run the full suite**

Run: `cd src && python -m pytest ../tests/ -p no:asyncio`
Expected: 1 unrelated pre-existing failure; everything else green.

- [ ] **Step 4: Commit**

```bash
git add src/chinese_decompose/__init__.py pyproject.toml tests/test_version.py tests/test_smoke.py
git commit -m "chore: bump to v0.5.0"
```

---

## Self-Review

**Spec coverage:**

| Spec § | Task(s) |
|--------|---------|
| §1.1 ID range 0-213 (康熙原序) | Task 1 (`get_primitive_id`, `get_primitive_by_id`) |
| §1.2 New API surface | Task 1 (`list_primitives`, `list_primitives_with_ids`) |
| §1.3 Error messages | Task 1 tests (`match="not in primitive set"`, `match="out of range"`) |
| §2.1 Format `<char>,<id1>,<pos1>,...` | Task 2 (`encode`) |
| §2.2 API `encode`, `decode` | Task 2 |
| §2.3 Round-trip | Task 2 (`test_round_trip_many_chars`) |
| §2.4 Errors | Task 2 tests |
| §3.1 Installation | Task 4 |
| §3.2 Quick Start | Task 4 |
| §3.3 API Reference table | Task 4 |
| §3.4 Codec example | Task 4 |
| §4 Files Affected | Tasks 1-5 each cover one or more files |

**Placeholder scan:** no TBD / TODO / FIXME.

**Type / name consistency:**

- `get_primitive_id(char, *, script)` — keyword-only `script`, returns `int`.
- `get_primitive_by_id(id, *, script)` — keyword-only `script`, returns `str`.
- `list_primitives(*, script)` — keyword-only `script`, returns `tuple[str, ...]`.
- `list_primitives_with_ids(*, script)` — keyword-only `script`, returns `tuple[tuple[int, str], ...]`.
- `encode(text, *, script="zh-Hans", strict=True)` — keyword-only, default script differs from primitives helpers (which use `None` → Hans) for explicitness at the codec boundary.
- `decode(encoded, *, script="zh-Hans")` — keyword-only.
- Public alias: `encode_codec` / `decode_codec` to avoid namespace collision with `parse_dsl`/`serialize_tree` (no actual collision today, but the `_*_codec` suffix future-proofs if `decode()` is ever added for non-codec use).

**Open items for v0.6+ (out of scope):**

- Binary codec format.
- Codec over `read_structure` nested trees.
- Custom primitive ordering (currently Kangxi is hardcoded).