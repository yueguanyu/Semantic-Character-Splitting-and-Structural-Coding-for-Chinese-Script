# Script-Aware Data Partition — Design

**Status**: ⚠️ Superseded (2026-07-20) — see [`2026-07-20-v040-cjk-removal.md`](2026-07-20-v040-cjk-removal.md).
The cjk-ext partition (Japan/Korea special-use) was never populated with real
data; v0.4.0 removed the cjk-ext script region entirely. This document is
retained as the design-history record for the cjk-ext proposal and the
script-aware partitioning approach. For current behavior, read the v0.4 spec.

**Original Date**: 2026-07-17
**Base spec**: [`2026-07-16-cjk-semantic-split-design.md`](2026-07-16-cjk-semantic-split-design.md)
**Target version (historical)**: 0.3.0
**License**: MIT
**Python**: ≥ 3.9

This spec defines how decomposition data is partitioned across **script regions**
(simplified Chinese / traditional Chinese / CJK-extended) and how the public APIs
navigate them. It does **not** redefine position codes, the DSL format, the
`DecompositionTree` model, or the composition operator — those live in the base
spec (linked above) and remain unchanged.

---

## 1. Goals & Non-Goals

### 1.1 Goals

1. **Per-script data isolation**: a query against `script="zh-Hant"` must never
   return an entry sourced from a Hans-only table, and vice versa.
2. **General vs rare split within a script**: each script splits its data into a
   "general" (通用规范汉字表 GF 0013-2013, ~8,105 chars) and a "rare" (table
   exterior) partition.
3. **CJK-extended bucket for Japan/Korea special-use characters**: characters
   that have an Unihan `kJapanese` or `kKorean` usage marker and lack a
   simplified/traditional simplification relationship are placed in a separate
   `cjk-ext` partition.
4. **Single-character ``?`` fallback + unknown-character exception unchanged**:
   non-strict mode still emits `?[?]:?` markers; strict mode still raises
   `UnknownCharacterError`.
5. **Backwards compatibility**: omitting `script=` continues to work; default
   is `zh-Hans`.

### 1.2 Non-Goals (v0.3)

- OpenCC / runtime traditional ↔ simplified conversion (we use static Unihan
  variant fields, not runtime transliteration).
- Hangul (谚文) and Japanese Kana (仮名) — these are not CJK ideographs and
  have no decomposition in this project's data model.
- "All scripts" mode (`script="all"`) — interface reserved but not implemented
  in this version.
- Variant selector (`U+FE00…U+FE0F`) support.

---

## 2. Script Taxonomy

| `script` value | Meaning | Coverage source |
|----------------|---------|-----------------|
| `"zh-Hans"` (default) | Simplified Chinese | GF 0013-2013 ∩ simplified-form chars, plus table-exterior simplified-form chars |
| `"zh-Hant"` | Traditional Chinese | GF 0013-2013 ∩ traditional-form chars, plus table-exterior traditional-form chars |
| `"cjk-ext"` | Japanese & Korean special-use | Unihan `kJapanese` ∪ `kKorean` ∩ (no `kSimplifiedVariant` ∪ `kTraditionalVariant`) |
| `None` | Same as `"zh-Hans"` | — |

A character may legitimately belong to more than one partition when its form is
shared across regions (e.g. `一`, `人`, `日`). Shared characters are recorded in
**every relevant partition file** — see §5 for the classification algorithm.

---

## 3. Data File Layout

Directory: `src/chinese_decompose/data/`. All files are DSL-format TXT (per
base spec §4.2; that section's JSON format has been superseded).

### 3.1 Decomposition files (9 files)

| File | Region | Tier role |
|------|--------|-----------|
| `decomp_zh-Hans-general.txt` | Simplified, GF-table chars | Tier 1/2 general data for Hans |
| `decomp_zh-Hant-general.txt` | Traditional, GF-table chars | Tier 1/2 general data for Hant |
| `decomp_zh-Hans-rare.txt` | Simplified, GF-table-exterior chars | Tier 1/2 rare data for Hans |
| `decomp_zh-Hant-rare.txt` | Traditional, GF-table-exterior chars | Tier 1/2 rare data for Hant |
| `decomp_cjk-ext.txt` | CJK-extended (JP/KR special) | Tier 1/2 data for cjk-ext |
| `decomp_patches.txt` | Manual curation | **Tier 4 — overrides all** (kept from base spec) |

### 3.2 Primitive files (3 files)

| File | Coverage |
|------|----------|
| `primitives_zh-Hans.txt` | primitive chars valid in simplified-Chinese usage |
| `primitives_zh-Hant.txt` | primitive chars valid in traditional-Chinese usage |
| `primitives_cjk-ext.txt` | primitive chars valid in Japanese/Korean CJK-ext usage |

In v0.3 the file is renamed to `primitives.txt.legacy` and remains readable
when no `primitives_<script>.txt` exists for the requested script. v0.4
removes the legacy file entirely (see §11).

### 3.3 Single-character lists

Files are still one character per line (no DSL for primitives; comments `#`
allowed); decomposition files are still `<char>\t<DSL>` (per base spec §4.2
modern format). Each loader merge operation reads its script-set of files.

---

## 4. Loader Resolution

```python
# Per-script merge order, last-wins:
merged[c] = decomp_patches[c]      # Tier 4 (always wins, all scripts)
        or rare[c]                  # Tier 2 rare within script
        or general[c]               # Tier 1 general within script
```

### 4.1 Resolution per script

| `script=` | Files merged | Order |
|-----------|--------------|-------|
| `zh-Hans` | `patches`, `zh-Hans-rare`, `zh-Hans-general` | patches > rare > general |
| `zh-Hant` | `patches`, `zh-Hant-rare`, `zh-Hant-general` | patches > rare > general |
| `cjk-ext` | `patches`, `cjk-ext` | patches > cjk-ext |
| `None` | treated as `zh-Hans` | as above |

`script="all"` is reserved as `ValueError` until a future revision.

### 4.2 Multi-loader instances

The base spec's singleton loader (`Loader._instance`) becomes per-script:

```python
loader_hans = Loader(script="zh-Hans")
loader_hant = Loader(script="zh-Hant")
loader_ext  = Loader(script="cjk-ext")
```

`make_loader(script=...)` returns (or constructs and caches) the per-script
singleton. `clear_cache()` resets all instances.

---

## 5. Character Classification Algorithm

Implemented in `scripts/classify.py`. Inputs are the existing harvested data
(currently `decomp_l1.txt` from yi-bai/ids) and the 通用规范汉字表 (GF
0013-2013) downloaded once into `data/_sources/gf0013-2013.tsv`.

### 5.1 Algorithm

For every character `c` in the harvest with a non-trivial decomposition:

1. **General-vs-rare**: `c ∈ GF table` → general; else → rare.
2. **Hans-vs-Hant form attribution**:
   - If `c` has a Unihan `kSimplifiedVariant` record → its variant target is
     the traditional form; `c` is **Hans**; the target is **Hant** (both files
     are written).
   - If `c` has a Unihan `kTraditionalVariant` record → `c` is **Hant**; the
     target is **Hans** (both files are written).
   - If neither exists, the character is form-ambiguous (no canonical Han
     script distinction, e.g. `一`, `人`, `日`, `木`, `中`): assigned to
     **both Hans and Hant general tables** (Q1 = scenario C: both A — same
     form may appear in two script files — and B — Hans/Hant can carry
     different forms of the same conceptual char — are allowed).
   - Re-running classification is idempotent.

### 5.2 cjk-ext assignment

A character is placed in `cjk-ext` (and removed from Hans/Hant) when:

- `c ∈ Unihan.kJapanese ∪ Unihan.kKorean`, AND
- `c` has neither `kSimplifiedVariant` nor `kTraditionalVariant` entries.

Examples: kanji that are Jōyō / JIS-only with no Han equivalent, or Hanja
used only in Korean personal-name contexts. The harvest records overlap with
this rule are placed in `cjk-ext` only.

### 5.3 Exclusion rules (preserved from base spec)

- IDC operators (`⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻`) appearing as component-of-character
  in the harvest are skipped — they are parsing artifacts, not real atoms.
- 3-cell horizontal (`⿲`), 3-cell vertical (`⿳`), and overlaid (`⿻/⿼/⿽`)
  forms remain out of scope for v0.3.
- Entries whose decomposition contains a char not in Unicode CJK-IDS atom
  set (per `_is_atom_char` whitelisting) are skipped.

### 5.4 Output

The classifier writes **idempotently**: re-running yields byte-identical files.
Existing `decomp_patches.txt` entries are read but not rewritten by the
classifier (patches are operator-owned).

---

## 6. Primitive Set Per Script

```python
def get_primitives(script="zh-Hans") -> frozenset[str]:
    """Return the primitives valid in the given script region."""
```

Process-local override helpers (existing `set_primitives` / `reset_primitives`)
are retained but become script-aware:

```python
set_primitives({"木", ...})            # applies to "zh-Hans" only
set_primitives({"木", ...}, script="zh-Hant")
reset_primitives()                    # resets all overrides
reset_primitives(script="zh-Hans")    # resets one
```

A primitive that exists in only one script file is **not** automatically a
primitive in the other; the same character may be a primitive in Hans and a
composite in Hant (or vice versa), reflecting real Han script differences.

---

## 7. API

```python
from chinese_decompose import (
    decompose, read_structure, DecompositionTree,
    parse_dsl, serialize_tree,
    set_primitives, get_primitives,
)

# Existing API surface (unchanged signatures; default script=zh-Hans)
decompose("踩")                              # Hans by default
decompose("踩", script="zh-Hant")            # Hant data
decompose("漢", script="zh-Hant")            # traditional Han
decompose("國", script="zh-Hant")
decompose("国", script="zh-Hans")            # simplified form

# As-tree still returns list[DecompositionTree]
decompose("踩", as_tree=True, script="zh-Hans")

# read_structure also accepts script
read_structure("國", script="zh-Hant")
```

### 7.1 Signature change

```python
# Base spec had:
def decompose(text: str, *, as_tree: bool = False,
              strict: bool = True, loader: Loader | None = None) -> str | list[DecompositionTree]:

# This spec adds:
def decompose(text: str, *, as_tree: bool = False,
              strict: bool = True, script: str | None = None,
              loader: Loader | None = None) -> str | list[DecompositionTree]:
```

`script` is keyword-only, immediately follows `strict`. When both `loader` and
`script` are passed, `loader` wins (caller-built loaders are authoritative on
script).

```python
def read_structure(text: str, *, strict: bool = True,
                   script: str | None = None,
                   loader: Loader | None = None) -> list[DecompositionTree]:
```

### 7.2 Loader API

```python
# New constructor signature
class Loader:
    def __init__(self, *,
                 script: str | None = None,           # NEW: required for partitioned mode
                 l1_path: Path = ...,                # DEPRECATED in 0.3: removed
                 l2_path: Path = ...,
                 l3_path: Path = ...,
                 patches_path: Path = ...):
        ...

def make_loader(*, script: str | None = None,
                patches_path: Path | None = None) -> Loader:
    """Build (or return cached singleton) per-script Loader instance."""
```

`l1_path/l2_path/l3_path` keyword args are removed. Paths are resolved from
the bundled `data/` directory + `script` value.

### 7.3 CLI

`python -m chinese_decompose [--script zh-Hans|zh-Hant|cjk-ext] "汉字"`

```text
usage: chinese-decompose [-h] [--script {zh-Hans,zh-Hant,cjk-ext}]
                         [--format {dsl,json,tree}] [--no-strict] [TEXT ...]
```

Default `--script` is `zh-Hans`.

---

## 8. Error Handling

| Scenario | Behavior |
|----------|----------|
| `script` not in `{None, "zh-Hans", "zh-Hant", "cjk-ext"}` | `ValueError` at API entry, message lists valid values |
| Character `c` is in `is_primitive(script)` | returns bare `c` |
| Character `c` is not in any table for `script` and `strict=True` | `UnknownCharacterError` |
| Character `c` is not in any table for `script` and `strict=False` | emits `?[?]:?` marker (per base spec §5.3) |
| Bundled data file missing at `Loader.__init__` | `FileNotFoundError` (only `decomp_patches.txt` is optional; rest are required) |
| `decompose("漢", script="zh-Hans")` (char not in Hans) | Same as above — character is `UnknownCharacterError`, not silently swizzled |
| `Loader(script="zh-Hant")` constructed twice | second call returns cached singleton for that script (different from Hans singleton) |

---

## 9. Testing

| Test file | Purpose |
|-----------|---------|
| `tests/test_loader_script.py` | Per-script loader isolation; `patches` wins across all scripts; `Loader` singleton cache is per-script |
| `tests/test_loader_default.py` | `script=None` resolves to `zh-Hans` at every public API |
| `tests/test_api_script.py` | `decompose()` and `read_structure()` accept `script=`; `ValueError` on bad script; missing char raises `UnknownCharacterError` |
| `tests/test_classify_script.py` | `scripts/classify.py` algorithm with fixture inputs (subset of Unihan data + a 10-char GF table sample) |
| `tests/test_primitives_script.py` | `get_primitives(script=...)`, `set_primitives()` override per script |

Test fixtures must use **DSL-format TXT** inputs (per base spec §4.2 modern
format), not the deprecated JSON format.

---

## 10. Data Pipeline (Offline)

`scripts/classify.py` becomes a sibling to `scripts/harvest.py`:

1. Fetch harvested `decomp_l1.txt` (current source: yi-bai/ids via jsDelivr).
2. Fetch `data/_sources/gf0013-2013.tsv` (download once; commit the file).
3. Fetch Unihan `Unihan_Variants.txt` (via Unicode.org) for
   `kSimplifiedVariant` / `kTraditionalVariant` mappings.
4. Fetch Unihan `Unihan_Korean.txt` / `Unihan_Japanese.txt` for script flags.
5. For each char, run §5.1 algorithm; emit the six decomposition TXT files.
6. For each primitive, write `primitives_<script>.txt` files (partition by
   §6).
7. Idempotent write: re-running yields identical bytes.

Manual edits to `decomp_patches.txt` are preserved across runs.

---

## 11. Migration Path

1. **v0.2.x** (current): ship as-is. The current `decomp_l1.txt` /
   `primitives.txt` / `decomp_patches.txt` continue working through the
   legacy single-tier singleton path.
2. **v0.3.0** (this spec): introduce script partitioning **alongside** the
   legacy path. When the per-script files exist, they are used; when absent,
   the loader transparently falls back to the legacy single-tier file. The
   `script=` keyword defaults to `None` (= "use legacy path"). `script="zh-Hans"`
   opt-in activates the new partition-aware loader. A `DeprecationWarning` is
   emitted once per process when the legacy path is used.
3. **v0.4.0**: drop the legacy single-tier fallback; `script=None` becomes
   an error requiring an explicit choice; `l1_path/l2_path/l3_path`
   constructor kwargs are removed.

---

## 12. Out of Scope (YAGNI)

- OpenCC runtime transliteration.
- CJK Compatibility Ideographs (U+F900–U+FAFF) form normalization — handled
  at classification time only (a Compatibility char maps to its Unified
  equivalent using Unihan `kCompatibilityVariant`, then partitioned per
  script).
- OpenType / font data.
- Stroke count or radical data.

---

## 13. Open Questions

- **Q1**: Should the `cjk-ext` partition include simplified/traditional
  characters used *only* by Japanese/Korean (e.g. 円 is Jōyō but also
  standard 繁体 for 圓)? Resolution: classify by the `kSimplifiedVariant`
  / `kTraditionalVariant` rule first; if either exists, the character goes
  to `zh-Hans` or `zh-Hant` (not `cjk-ext`).
- **Q2**: When a character has both `kJapanese` usage AND a Hans form (e.g.
  `国`), which wins? Resolution: Hans form wins (`kSimplifiedVariant` takes
  precedence over `kJapanese`); `cjk-ext` excludes form-bearing chars.
- **Q3**: Should `decompose("国", script="cjk-ext")` succeed if `国` is
  used both ways? Resolution: yes, but only if `cjk-ext.txt` contains an
  entry for `国`. This is a data-coverage call, not an API call.
