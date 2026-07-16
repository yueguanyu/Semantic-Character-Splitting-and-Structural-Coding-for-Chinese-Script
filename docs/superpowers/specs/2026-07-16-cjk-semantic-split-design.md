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

### 2.1 Position Codes

| Code | Spatial role               | Chinese label |
|------|----------------------------|---------------|
| `0`  | Center                     | 中央          |
| `1`  | Top                        | 上            |
| `2`  | Bottom                     | 下            |
| `3`  | Left                       | 左            |
| `4`  | Right                      | 右            |
| `5`  | Top-Left corner            | 左上          |
| `6`  | Top-Right corner           | 右上          |
| `7`  | Bottom-Left corner         | 左下          |
| `8`  | Bottom-Right corner        | 右下          |
| `9`  | Surround envelope (full/partial outer frame) | 全/半包围外部结构 |

### 2.2 Composition Operator `⊙`

`parent_position ⊙ child_local_position = grandchild_final_position`

Semantics:

- **Non-commutative**: the parent slot is always the left operand.
- **Collapse-to-cardinal**: when a child inside a directional parent occupies a slot on the orthogonal axis, the result collapses to the parent's cardinal direction (e.g. `3 ⊙ 4 → 3`, never a phantom `5`). Corners `5–8` only arise from mixed combinations.
- **Surround collapse**: contents of a frame at position `9` collapse to position `0` (center), unless the data marks them as a directional sub-component.
- **Primitive termination**: once a component is a primitive, no further composition is computed; its declared position is final.

### 2.3 Composition Table

Full table (`P ⊙ Q → R`). `-` indicates invalid combinations (e.g. center-as-parent collapsing into nothing).

|  P＼Q | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|-------|---|---|---|---|---|---|---|---|---|---|
| **0** | - | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| **1** | 1 | 1 | 1 | 5 | 6 | 5 | 6 | -  | -  | - |
| **2** | 2 | 2 | 2 | 7 | 8 | -  | -  | 7  | 8  | - |
| **3** | 3 | 5 | 7 | 3 | 3 | 5 | 5 | 7  | 7  | - |
| **4** | 4 | 6 | 8 | 4 | 4 | 6 | 6 | 8  | 8  | - |
| **5** | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 7  | 7  | - |
| **6** | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 8  | 8  | - |
| **7** | 7 | 5 | 7 | 7 | 7 | 5 | 5 | 7  | 7  | - |
| **8** | 8 | 6 | 8 | 8 | 8 | 6 | 6 | 8  | 8  | - |
| **9** | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7  | 8  | - |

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

A list of `[component_char, position_code]` pairs, where `position_code ∈ {0..9}`. Definitions are one-level; recursion is computed at runtime.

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
pos        = "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9"
```

Primitives terminate expansion. Non-primitives expand their one-level definition recursively, with each descendant's position computed by chaining `⊙`.

### 5.2 Examples

| Input | Output DSL                                              |
|-------|---------------------------------------------------------|
| 好    | `好[3]:女[4]:子`                                         |
| 踩    | `踩[3]:足[6]:爪[8]:木`                                   |
| 森    | `森[1]:木[2]:木[4]:木`                                   |
| 回    | `回[9]:囗[0]:口`                                         |
| 囚    | `囚[9]:囗[0]:人`                                         |
| 一    | `一` (primitive, no brackets)                           |
| ？    | `?[?]:?` (unknown char marker — see §7)                 |

### 5.3 Multi-Character Input

For an input string of length > 1, per-character DSL segments are joined by `|`:

```
decompose("踩好")   →  踩[3]:足[6]:爪[8]:木|好[3]:女[4]:子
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
tree.positions      # [3, 6, 8]
tree.atoms          # ['足', '爪', '木']
tree.children       # list[DecompositionTree] for subtrees
tree.to_dsl()       # round-trip DSL

# Round-trip
parsed = DSLParser.parse("踩[3]:足[6]:爪[8]:木")
parsed.to_dict()    # {'踩': [{'char': '足', 'pos': 3}, {'char': '爪', 'pos': 6}, ...]}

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
| `InvalidPositionCodeError`   | Data file contains a code outside {0..9}. |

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
  - `positions` contain only values in {0..9}.
- **Coverage gate**: ≥ 80% (per global rules).
- **Test runner**: `pytest` + `pytest-cov` + `hypothesis`.

---

## 9. CLI & Tooling

### 9.1 `python -m chinese_decompose`

```bash
$ python -m chinese_decompose 踩
踩[3]:足[6]:爪[8]:木

$ python -m chinese_decompose 囚 --format json
{"char": "囚", "atoms": ["囗", "人"], "positions": [9, 0], "dsl": "囚[9]:囗[0]:人"}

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
