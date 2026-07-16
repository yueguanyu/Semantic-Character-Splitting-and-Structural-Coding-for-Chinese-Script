# CJK Semantic Character Splitting & Structural Coding — Design

**Status**: Draft (awaiting user approval)
**Date**: 2026-07-16
**Target package name**: `cjk-semantic-split` (PyPI)
**License**: MIT
**Python**: ≥ 3.9

---

## 1. Goals & Non-Goals

### 1.1 Goals

A Python library that, given any CJK Unified Ideograph, returns a flat DSL string describing its **recursive atomic decomposition** under a 9-grid spatial position scheme. Decomposition goes as deep as the underlying data supports, terminating at a curated set of primitives (~250 components such as 木 火 人 手).

### 1.2 Non-Goals (v0.1)

- Stroke-level decomposition (primitives are the floor)
- Rendering, fonts, stroke-order visualization
- Phonetics (pinyin), definitions, semantic-radical lookup
- Reverse construction of characters from a decomposition
- Algorithm for characters outside the bundled data set
- Modification of the bundled data at runtime (read-only)

### 1.3 Reference Standards & Sources

- ISO/IEC 10646 IDC (Ideographic Description Characters): `吅 吕 罒 目 回 冂 凵 匚 厂 勹 匕 .` — repurposed as initial structure inspiration
- Wikimedia Commons:Chinese_characters_decomposition — primary data source for 2nd & 3rd layer harvesting
- Unihan Database (`kIDS` field) — primary source for the 1st layer and base coverage
- CHISE project — reference for canonical primitive set

---

## 2. Position Encoding — The 9-Grid

### 2.1 Position Codes (2-digit)

Every position code is a 2-digit number `AB`:
- **Digit `A`** = spatial zone (cardinal axis / surround).
- **Digit `B`** = sub-zone within the parent zone (with `0` meaning "the whole zone / atomic slot").

The rule "every digit followed by 0" applies to atomic single-slot positions: 1→10, 2→20, 3→30, 4→40, 9→9X (X = surround variant).

| Code  | Spatial role                                      | Chinese label |
|-------|---------------------------------------------------|---------------|
| `00`  | Center (atomic)                                   | 中央          |
| `10`  | Top (atomic slot)                                 | 上            |
| `20`  | Bottom (atomic slot)                              | 下            |
| `30`  | Left (atomic slot)                                | 左            |
| `40`  | Right (atomic slot)                               | 右            |
| `50`  | Top-Left corner (atomic slot)                     | 左上          |
| `60`  | Top-Right corner (atomic slot)                    | 右上          |
| `70`  | Bottom-Left corner (atomic slot)                  | 左下          |
| `80`  | Bottom-Right corner (atomic slot)                 | 右下          |
| `14`, `16` | 4-cell vertical split (3 rows: outer-top, inner-right-strip, inner-left-strip, outer-bottom) — example: 目 = `10,14,16,20` | — |
| `34`, `36` | 4-cell horizontal split (3 cols: outer-left, inner-right-wall, inner-left-wall, outer-right) — example: 罒 = `30,34,36,40` | — |
| `90`  | Full surround envelope (回)                       | 包围          |
| `91`  | Surround from below (凵)                          | 下包          |
| `92`  | Surround from left (匚)                           | 左包          |
| `93`  | Surround from above (冂)                          | 上包          |
| `94`  | Surround from right (extension)                   | 右包          |
| `95`  | Surround from upper-left (厂)                     | 左上包        |
| `96`  | Surround from lower-right (extension)             | 右下包        |
| `97`  | Surround from upper-right (勹)                    | 右上包        |
| `98`  | Surround from lower (extension; semantics TBD)    | 下包(扩展)   |
| `99`  | Surround from lower-left (匕)                     | 左下包        |

**4-cell layout convention** (`14/16`, `34/36`): when a character has 3 logical zones with the middle zone containing a divider (vertical line in 罒, horizontal line in 目), the middle is encoded as TWO wall-strips:
- `4` (= inner-right-edge of the left/upper zone) = the wall-strip adjacent to the left/upper zone.
- `6` (= inner-left-edge of the right/lower zone) = the wall-strip adjacent to the right/lower zone.

In a 罒-style horizontal layout: `30` = outer-left, `34` = middle's right half (adjacent to left), `36` = middle's left half (adjacent to right), `40` = outer-right.
In a 目-style vertical layout: `10` = outer-top, `14` = middle's right half (adjacent to top), `16` = middle's left half (adjacent to bottom), `20` = outer-bottom.

### 2.2 Composition Operator `⊙`

`parent_position ⊙ child_local_position = grandchild_final_position`

Semantics:

- **Non-commutative**: the parent slot is the left operand.
- **Cardinal collapse**: a child on the orthogonal axis inside a directional parent collapses to the parent's cardinal direction (e.g. `30 ⊙ 40 → 30`, never a phantom `50`). Corners `50/60/70/80` only arise from mixed combinations (parent cardinal × orthogonal child cardinal).
- **Surround transparency**: a surround envelope (9X) does NOT collapse its children — children inside a frame keep their own 9-grid positions relative to the character's frame. The surround code marks the wall, not the contents' location.
- **Primitive termination**: once a component is a primitive, no further composition is computed; its declared position is final.

### 2.3 Composition Table

Full table (`P ⊙ Q → R`). `-` indicates a geometrically invalid combination (e.g. a child that falls outside the parent zone).

|  P＼Q  | 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 9X |
|-------|----|----|----|----|----|----|----|----|----|----|
| **00**| 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 9X |
| **10**| 10 | 10 | -  | 50 | 60 | 50 | 60 | -  | -  | -  |
| **20**| 20 | -  | 20 | 70 | 80 | -  | -  | 70 | 80 | -  |
| **30**| 30 | 50 | 70 | 30 | 30 | 50 | 50 | 70 | 70 | -  |
| **40**| 40 | 60 | 80 | 40 | 40 | 60 | 60 | 80 | 80 | -  |
| **50**| 50 | 50 | 50 | 50 | 50 | 50 | 50 | 70 | 70 | -  |
| **60**| 60 | 60 | 60 | 60 | 60 | 60 | 60 | 80 | 80 | -  |
| **70**| 70 | 50 | 70 | 70 | 70 | 50 | 50 | 70 | 70 | -  |
| **80**| 80 | 60 | 80 | 80 | 80 | 60 | 60 | 80 | 80 | -  |
| **9X**| 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | -  |

**Worked example** (踩):
```
踩 → 足 at 30 + 采 at 40
采 → 爪 at 10 + 木 at 20
Recurse:
  足_final = 30 (already primitive-leaf)
  爪_final = 40 ⊙ 10 = 60 (top-right)
  木_final = 40 ⊙ 20 = 80 (bottom-right)
DSL: 踩[30]:足[60]:爪[80]:木
```

---

## 3. Primitive Set

### 3.1 Definition

A primitive is a non-decomposable semantic component. Examples:

```
木 火 土 金 水 人 口 手 心 日 月 目 耳 鼻 舌 身 爪 戈 矢 石
一 乙 二 三 四 五 六 七 八 九 十 丁 卜 厂 寸 干 弓 牛 犬 玉 王
```

### 3.2 Storage & Override

- Default set bundled as `chinese_decompose/data/primitives.json` (~250 entries).
- Users may install an alternative set via:
  ```python
  from chinese_decompose import set_primitives
  set_primitives(my_set)  # Iterable[str]
  ```
  The override applies for the current Python process only (not persisted).

### 3.3 Discovery Algorithm

On first import, the loader checks (in order):
1. User override (set_primitives cache).
2. Bundled `primitives.json`.

A character is primitive if and only if it appears in the resolved primitive set.

---

## 4. Decomposition Data Sources & Tiers

| Tier | File                         | Source                        | Coverage target | Description |
|------|------------------------------|-------------------------------|-----------------|-------------|
| 1    | `data/decomp_l1.json`        | Unihan `kIDS`                 | ≥ 21,000 chars  | Normalized to 9-grid; covers CJK Unified base block |
| 2    | `data/decomp_l2.json`        | wikimedia Commons + cleanup   | ≥ 22,000 chars  | Cross-checked against Tier 1; fills gaps |
| 3    | `data/decomp_l3.json`        | wikimedia "next-layer" harvest | ≥ 80,000 chars  | Recursive harvest; supports 踩 → 足 爪 木 |
| 4    | `data/decomp_patches.json`   | Manual curation               | dispute cases   | Last-wins overrides for ambiguous/dubious entries |

### 4.1 Loader Resolution

```python
merged[c] = decomp_patches[c] or decomp_l3[c] or decomp_l2[c] or decomp_l1[c]
```

Tier 4 → Tier 3 → Tier 2 → Tier 1 (last-wins). A character may appear in multiple tiers with different decomposition candidates; tier order fixes the choice at runtime.

### 4.2 Data File Format

Each entry in `decomp_*.json` has the shape:

```json
{
  "踩": [
    ["足", 3],
    ["采", 4]
  ],
  "采": [
    ["爪", 1],
    ["木", 2]
  ]
}
```

A list of `[component_char, position_code]` pairs, where `position_code` is a 2-digit code (see §2.1). Definitions are one-level; recursion is computed at runtime.

### 4.3 Data Pipeline (Offline)

The data pipeline is **not** part of the Python package; it is a separate offline tool (`scripts/harvest.py`, see §9.2). It produces the JSON files committed to the repo:

1. Fetch Unihan.
2. Normalize `kIDS` syntax → 9-grid positions.
3. Fetch wikimedia decomposition pages.
4. Apply recursive harvest ("next-layer" mechanism): for every wikimedia decomposition, recurse into any non-primitive component, recording deeper entries when available.
5. Cross-check Tier 1 vs Tier 2 outputs; surface conflicts to a review log.
6. Emit Tier 1/2/3 JSON.

---

## 5. DSL Format

### 5.1 Grammar (informal EBNF)

```
dsl        = char "[" pos "]" ":" component (":" component)*
component  = char "[" pos "]"
             | char "[" pos "]" ":" component (":" component)*   (* primitive expansion optional *)
pos        = "00" | "10" | "20" | "30" | "40"
           | "50" | "60" | "70" | "80"
           | "14" | "16" | "34" | "36"
           | "90" | "91" | "92" | "93" | "94" | "95" | "96" | "97" | "98" | "99"
```

Primitives terminate expansion. Non-primitives expand their one-level definition recursively, with each descendant's position computed by chaining `⊙`.

### 5.2 Examples

| Input | Output DSL                                                |
|-------|-----------------------------------------------------------|
| 好    | `好[30]:女[40]:子`                                          |
| 踩    | `踩[30]:足[60]:爪[80]:木`                                    |
| 森    | `森[10]:木[20]:木[40]:木`                                    |
| 回    | `回[90]:囗[00]:口`                                           |
| 囚    | `囚[90]:囗[00]:人`                                           |
| 目    | `目[10]: [sub-cells 14, 16] [20]` — a 4-cell vertical layout. Concrete example TBD by data fixtures. |
| 一    | `一` (primitive, no brackets)                              |
| ？    | `?[?]:?` (unknown char marker — see §6.2)                  |

### 5.3 Multi-Character Input

For an input string of length > 1, per-character DSL segments are joined by `|`:

```
decompose("踩好")   →  踩[30]:足[60]:爪[80]:木|好[30]:女[40]:子
```

---

## 6. API Surface

```python
from chinese_decompose import (
    decompose,
    DecompositionTree,
    DSLParser,
    set_primitives,
    PrimitiveSet,
    get_primitives,
)

# Primary API
decompose("踩")                              # → str DSL
decompose("踩好")                            # → str DSL (multi-char)
decompose("踩", as_tree=True)                # → DecompositionTree

# Programmatic access
tree = decompose("踩", as_tree=True)
tree.char           # '踩'
tree.positions      # [30, 60, 80]
tree.atoms          # ['足', '爪', '木']
tree.children       # list[DecompositionTree] for subtrees
tree.to_dsl()       # round-trip DSL

# Round-trip
parsed = DSLParser.parse("踩[30]:足[60]:爪[80]:木")
parsed.to_dict()    # {'踩': [{'char': '足', 'pos': 30}, {'char': '爪', 'pos': 60}, ...]}

# Primitive control
set_primitives({"木", "火", "水", ...})
get_primitives()    # → frozenset[str]
```

### 6.1 Return Types

- `decompose(text: str, as_tree: bool = False) -> str | DecompositionTree`
- `DecompositionTree` is an immutable value object (no setters).

### 6.2 Exceptions

| Exception                    | Raised when |
|------------------------------|-------------|
| `UnknownCharacterError`      | A character in `text` has no entry across all tiers. |
| `MalformedDSLParseError`     | Parser fails on input string. |
| `InvalidPositionCodeError`   | Data file contains a code outside the valid 2-digit set (see §2.1). |

Unknown character handling for non-strict mode: return `?[?]:?` token instead of raising. Strict mode (default for the library; non-strict for CLI) controlled by `decompose(text, strict=True)`.

---

## 7. Package Structure

```
Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script/
├── pyproject.toml              # PEP 621, hatchling backend
├── README.md                   # user-facing docs
├── LICENSE                     # MIT
├── src/
│   └── chinese_decompose/
│       ├── __init__.py         # public re-exports
│       ├── api.py              # decompose() + DecompositionTree
│       ├── split.py            # recursive walker, position composition
│       ├── structures.py       # position codes + COMPOSE table
│       ├── primitives.py       # PrimitiveSet wrapper, defaults, override
│       ├── dsl.py              # DSL grammar, parser, serializer
│       ├── loader.py           # tier resolution, JSON loading
│       ├── errors.py           # exception hierarchy
│       ├── data/
│       │   ├── primitives.json
│       │   ├── decomp_l1.json
│       │   ├── decomp_l2.json
│       │   ├── decomp_l3.json
│       │   └── decomp_patches.json
│       └── __main__.py         # CLI entry: python -m chinese_decompose
├── tests/
│   ├── test_compose.py         # full 10x10 composition table
│   ├── test_primitives.py
│   ├── test_loader.py          # tier resolution, override semantics
│   ├── test_dsl.py             # round-trip, parser errors
│   ├── test_decompose.py       # known fixtures (好/踩/囚/森/国/回 + 100 sample)
│   ├── test_properties.py      # invariants (atom set, parse-roundtrip)
│   └── test_cli.py
├── scripts/
│   ├── harvest.py              # offline data pipeline
│   └── review_conflicts.py     # tier conflict review tool
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-07-16-cjk-semantic-split-design.md
└── .github/
    └── workflows/
        └── ci.yml
```

---

## 8. Testing Strategy

- **Unit**: full composition table (100 cells), primitive lookup, tier resolution, DSL parser/serializer, error mapping.
- **Integration**: hand-curated fixtures for 好, 踩, 囚, 森, 国, 回, plus 100 random chars drawn from the data set.
- **Property-based (Hypothesis)**: 
  - `set(atoms(tree))` is permutation-invariant across runs;
  - `DSLParser.parse(tree.to_dsl()).to_dict() == tree.to_dict()` for any tree;
  - `positions` contain only values in the valid 2-digit code set (§2.1).
- **Coverage gate**: ≥ 80% (per global rules).
- **Test runner**: `pytest` + `pytest-cov` + `hypothesis`.

---

## 9. CLI & Tooling

### 9.1 `python -m chinese_decompose`

```bash
$ python -m chinese_decompose 踩
踩[30]:足[60]:爪[80]:木

$ python -m chinese_decompose 囚 --format json
{"char": "囚", "atoms": ["囗", "人"], "positions": [90, 00], "dsl": "囚[90]:囗[00]:人"}

$ python -m chinese_decompose --self-test
Coverage: 32784 chars indexed across 4 tiers
```

Flags: `--format {dsl,json,tree}`, `--no-strict`, `--primitives <file>`.

### 9.2 Offline Harvest Script (`scripts/harvest.py`)

- Reads Unihan `Unihan_IRGSources.txt` (or its `kIDS` extract).
- Reads wikimedia Commons decomposition XML.
- Normalizes to data format.
- Emits `decomp_l{1,2,3}.json` next to sources.
- Logs tier conflicts to `scripts/conflicts.log`.

This script is **not** part of the installable package; it lives in `scripts/` and is invoked manually when refreshing data.

---

## 10. Build, Publish, CI

- **Build backend**: `hatchling` (PEP 621).
- **Runtime deps**: none.
- **Dev deps**: `pytest`, `pytest-cov`, `hypothesis`, `hatch`, `ruff`.
- **Wheel size target**: ≤ 20 MB (within PyPI norms — comparable to `jieba`, `pypinyin`).
- **Versioning**: SemVer; major bumps reserved for DSL grammar changes.
- **CI** (GitHub Actions): matrix Python 3.9 / 3.10 / 3.11 / 3.12; lint (ruff), test, coverage check.
- **Publish**: manual `python -m hatch publish` on tagged release.

---

## 11. Open Questions & Future Work

- **Position grammar extensions**: future versions may add codes for repeated patterns (e.g. repetitive 吕 罒 structures) as sub-positions.
- **Bidirectional mapping**: `compose(characters_from_atoms(...))` for the inverse direction — not in v0.1.
- **Heuristic decomposer**: for characters with no data entry, attempt primitive grouping — out of scope for v0.1.
- **CJK Extensions B–G**: properly indexing beyond CJK Unified base block — relies on Tier 3 harvest quality.
- **Performance**: prototype assumed sub-millisecond per character; v0.1 ships without benchmarks, defer to v0.2 if needed.
