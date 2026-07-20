# v0.5.0 — Primitive IDs, Codec, Usage Docs

**Status**: Draft (awaiting user approval)
**Date**: 2026-07-20
**Amends**: [`2026-07-20-v040-cjk-removal.md`](2026-07-20-v040-cjk-removal.md)
**Target version**: 0.5.0
**License**: MIT
**Python**: ≥ 3.9

This spec adds three capabilities on top of v0.4.0:

1. **Primitive ID system**: assign each Kangxi 214 radical a numeric ID (0-213)
   in **康熙字典** original radical order. The order is meaningful: radicals with
   similar pictographic origin are adjacent (e.g. 一丨丶丿乙 are the 5 basic strokes,
   IDs 0-4).
2. **Codec module**: round-trip a text between the human-readable DSL format
   and a compact ID-based encoding. Useful for low-bandwidth transmission,
   database storage, and embedding pipelines.
3. **Documentation expansion**: extend `README.md` with proper Installation,
   Quick Start, and API Reference sections.

It does **not** redefine position codes, the DSL format, the `DecompositionTree`
model, the composition operator, the loader resolution, the `script=` keyword,
or the Kangxi 214 primitives — all unchanged from v0.4.0.

---

## 1. Primitive ID System

### 1.1 IDs

Each Kangxi radical gets an integer ID:

| Range | Source |
|-------|--------|
| `0` to `213` | 康熙字典部首 original order |

`data/_sources/kangxi-radicals.tsv` is already in 康熙原序 (line 1 is radical #1 = 一).
IDs are 0-indexed: `kangxi-radicals.tsv` line `N+1` → ID `N`.

The `primitives_zh-Hans.txt` and `primitives_zh-Hant.txt` files are auto-generated
from the Kangxi source in the same order, so file line `N+1` (skipping the
auto-generated header) corresponds to ID `N-1`:
- `primitives_zh-Hans.txt:2` → 一 → ID 0
- `primitives_zh-Hans.txt:215` → 龠 → ID 213

### 1.2 New API

```python
from chinese_decompose.primitives import (
    get_primitive_id, get_primitive_by_id, list_primitives, list_primitives_with_ids,
)

# Lookup
get_primitive_id("木", script="zh-Hans") -> int   # returns 0-213 or raises ValueError
get_primitive_id("X") -> ValueError              # not a Kangxi radical
get_primitive_by_id(75, script="zh-Hans") -> str  # returns the char
get_primitive_by_id(214) -> ValueError           # out of range

# Listing
list_primitives(script="zh-Hans") -> tuple[str, ...]                # 214 chars in 康熙原序
list_primitives_with_ids(script="zh-Hans") -> tuple[tuple[int, str], ...]
```

Both `list_primitives` and `list_primitives_with_ids` honor `script=` (Hans/Hant).
The returned order matches the Kangxi source order; for Hans/Hant the lists are
identical (same content per v0.4 spec).

### 1.3 Errors

| Input | Behavior |
|-------|----------|
| char not in script's primitive set | `get_primitive_id` raises `ValueError` with message containing `not in primitive set` |
| id out of range `[0, 213]` | `get_primitive_by_id` raises `ValueError` with message containing `out of range` |

---

## 2. Codec Module

### 2.1 Format

A single character's encoded form is:

```
<char>,<id1>,<pos1>,<id2>,<pos2>,...
```

Where:
- `<char>` is the original 汉字 (1 char)
- `<idN>` is the 0-indexed primitive ID of the N-th leaf atom
- `<posN>` is the composed final 2-digit position code of that atom

Multi-character input joins per-char encodings with `|`.

Examples (assuming Kangxi IDs 一=0, 丨=1, ..., 女=37, 子=38, 木=91):

```
encode("好")    -> "好,37,30,38,40"        # 好 → 女[30] 子[40]
encode("字")    -> "字,57,10,38,20"        # 字 → 宀[10] 子[20]
encode("好字")  -> "好,37,30,38,40|字,57,10,38,20"
encode("好", strict=False) for unknown char: "好,...|X,?,?"  -- never; unknown is `?`
```

For unknown characters:
- `strict=True` (default): `encode` raises `UnknownCharacterError`.
- `strict=False`: unknown chars emit as `?<char>,?,?` placeholder (a single
  literal `?` followed by 0 atoms).

### 2.2 API

```python
from chinese_decompose.codec import encode, decode

encode("好", script="zh-Hans", strict=True) -> str
decode("好,37,30,38,40", script="zh-Hans")    -> "好"
```

### 2.3 Round-trip

```
decode(encode(text)) == text
```

For primitive chars (e.g. encode("木")): output is `<char>` (no IDs/positions, since primitive leaves).

For unknown chars with `strict=False`: encoded as `?`; decoded back to `?` (lossy).

### 2.4 Errors

| Input | Behavior |
|-------|----------|
| `decode` malformed string (non-numeric ID/pos) | `ValueError` |
| `decode` ID out of `[0, 213]` | `ValueError` |
| `decode` unknown char in strict mode (none here — decode is purely format-driven) | n/a |

---

## 3. Documentation Expansion

`README.md` gains three new sections in this order:

### 3.1 Installation

```bash
pip install cjk-semantic-split
# or from source
git clone https://github.com/yueguanyu/Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script.git
cd Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script
pip install -e .
```

### 3.2 Quick Start

```python
from chinese_decompose import decompose
print(decompose("好"))
# '好 [30]:女 [40]:子'
```

### 3.3 API Reference

A table of public symbols grouped by module:

| Symbol | Signature | Purpose |
|--------|-----------|---------|
| `decompose` | `(text, *, as_tree=False, strict=True, script=None, loader=None)` | Primary API; returns DSL string or tree list |
| `read_structure` | `(text, *, strict=True, script=None, loader=None)` | Nested tree view |
| `make_loader` | `(*, script=None, patches_path=None, l1_path=None, l2_path=None, l3_path=None)` | Loader factory; legacy kwargs emit DeprecationWarning |
| `get_primitives` | `(*, script=None)` | Active primitive set |
| `set_primitives` | `(iterable, *, script=None)` | Override primitives for tests |
| `is_primitive` | `(char, *, script=None)` | Primitive membership |
| `get_primitive_id` | `(char, *, script=None)` | Char → 0-213 ID |
| `get_primitive_by_id` | `(id, *, script=None)` | ID → char |
| `list_primitives` | `(*, script=None)` | 214 chars in 康熙原序 |
| `list_primitives_with_ids` | `(*, script=None)` | (id, char) pairs in 康熙原序 |
| `encode` | `(text, *, script="zh-Hans", strict=True)` | DSL → ID format |
| `decode` | `(encoded, *, script="zh-Hans")` | ID format → text |
| `compose` | `(parent, child)` | Position composition operator |
| `parse_dsl` | `(dsl_str)` | Parse a DSL string |
| `serialize_tree` | `(tree)` | Serialize a DecompositionTree |

### 3.4 Codec example

Added at the end of API Reference:

```python
from chinese_decompose.codec import encode, decode
encoded = encode("好字")
# '好,37,30,38,40|字,57,10,38,20'
decode(encoded)
# '好字'
```

---

## 4. Files Affected

| File | Status | Purpose |
|------|--------|---------|
| `src/chinese_decompose/primitives.py` | MODIFY | Add `get_primitive_id`, `get_primitive_by_id`, `list_primitives`, `list_primitives_with_ids` |
| `src/chinese_decompose/codec.py` | NEW | `encode` and `decode` functions |
| `src/chinese_decompose/__init__.py` | MODIFY | Re-export new symbols |
| `tests/test_primitive_ids.py` | NEW | Unit tests for ID lookups and listing |
| `tests/test_codec.py` | NEW | Unit tests for encode/decode + round-trip |
| `README.md` | MODIFY | Add Installation / Quick Start / API Reference sections |
| `pyproject.toml` | MODIFY | Bump version to 0.5.0 |

No new third-party dependencies.

---

## 5. Migration

No breaking changes. All v0.4.0 APIs continue to work. New symbols are added
additively.

The codec is an opt-in feature; users who only want DSL output continue to use
`decompose()`. The ID system is also opt-in; users who don't query primitive
IDs see no behavior change.

---

## 6. Out of Scope

- Compression / Huffman encoding of ID streams.
- Multi-byte / binary codec format.
- Custom primitive ordering (the spec mandates 康熙原序).
- Codec for `read_structure` nested trees (codec operates on flat DSL only).
- New primitives beyond the 214 Kangxi radicals.

---

## 7. Self-Review

- Placeholder scan: no TBD/TODO/FIXME.
- Internal consistency: §1 (IDs) and §2 (codec) reference the same ID range
  `[0, 213]`; both use `script="zh-Hans"` default.
- Type/name consistency: all new functions are keyword-only for `script=`,
  matching the established pattern from v0.3.
- Ambiguity: §2.3 round-trip explicitly notes lossy behavior for unknown chars.