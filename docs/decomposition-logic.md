# Decomposition Logic



---

## 中文摘要

`cjk-semantic-split` 把一个 CJK 字符变成结构化 `DecompositionTree` 的过程分四步：

1. **数据查找** — `Loader` 按补丁 > l3 > l2 > l1 顺序匹配四级 JSON 数据，找出该字符的一层拆解（不递归）。
2. **递归展开** — 拆解中每个非基本字符继续向下找；同时**沿父位置组合子位置**（用 `⊙` 表）。
3. **节点保留** —`read_structure` 把所有非基本字符作为中间节点保留（`采` 在 `踩` 内部作为独立节点）。`decompose` 的 DSL 路径把中间节点压扁，只保留原子 + 合成后的位置。
4. **数据流**：`JSON → Loader → 递归 walker → DecompositionTree → DSL/JSON/Tree`。

详细算法、worked 例子 `踩 → 足 + 采 → 爪 + 木`、错误处理表见下方正文。

---

This document describes how `cjk-semantic-split` turns any input character into a structured `DecompositionTree`. It walks through the data pipeline, the recursive algorithm, and the worked example `踩 → 足 + 采 → 爪 + 木`.

## 1. End-to-End Data Flow

```
┌──────────────────┐        ┌─────────────────────────┐
│ src/chinese_     │        │ src/chinese_decompose/  │
│ decompose/       │        │ data/                    │
│  primitives.json │        │  decomp_l1.json          │
└──────────────────┘        │  decomp_l2.json          │
                            │  decomp_l3.json          │
                            │  decomp_patches.json     │
                            └─────────────────────────┘
                                       │
                                       ▼
                            ┌─────────────────────────┐
                            │ Loader                   │
                            │ (multi-tier,             │
                            │  last-wins resolution)   │
                            └─────────────────────────┘
                                       │  loader.get(char)
                                       ▼
                            ┌─────────────────────────┐
                            │ split.split_one()       │
                            │ OR                       │
                            │ api._build_node()       │
                            │ (recursive walker)      │
                            └─────────────────────────┘
                                       │
                                       ▼
                            ┌─────────────────────────┐
                            │ DecompositionTree       │
                            │ (nested hierarchy)      │
                            └─────────────────────────┘
                                       │
                          ┌────────────┼─────────────┐
                          ▼            ▼             ▼
                  tree.to_dsl()  tree.atoms /  JSON via
                                 tree.positions  __main__.py
```

## 2. Data Files (Bundled Tiers)

All decomposition data lives in `src/chinese_decompose/data/` as JSON. Each entry:

```json
{
  "踩": [["足", 30], ["采", 40]],
  "采": [["爪", 10], ["木", 20]]
}
```

Each entry is a list of `[component_char, position_code]` pairs (one-level; recursion happens at runtime). Tier file roles:

| Tier | File | Role |
|------|------|------|
| 1 | `decomp_l1.json` | Unihan kIDS base (≥21k chars planned) |
| 2 | `decomp_l2.json` | wikimedia Commons cross-check (≥22k chars planned) |
| 3 | `decomp_l3.json` | next-layer recursive harvest (≥80k chars planned) |
| 4 | `decomp_patches.json` | manual overrides (last-wins) |

**Current v0.1.1 bundled data**: ~10 hand-curated characters covering common fixtures (`好`, `森`, `囚`, `回`, `男`, `休`, `明`, `晶`, `品`, `踩`, `采`). Real coverage requires running `scripts/harvest.py` against Unihan / wikimedia and committing the resulting JSON files.

## 3. Loader Resolution

`Loader.__init__` loads all four JSON files once. Lookup uses **last-wins resolution**: `patches` > `l3` > `l2` > `l1`. A character present in multiple tiers uses the highest-tier entry.

```python
merged[c] = patches.get(c) or l3.get(c) or l2.get(c) or l1.get(c)
```

Cached lazily — repeated `loader.get(char)` is O(1) after the first call.

## 4. Primitive Set

`primitives.py` loads the bundled `primitives.json` (~250 entries). A character is a primitive if and only if it appears in the resolved primitive set. Primitives terminate recursion — they are leaves with no further decomposition.

Use `set_primitives(...)` for process-local override (no global state). Use `reset_primitives()` to restore defaults.

## 5. Recursion Algorithm

### 5.1 Primitive terminator

```python
if is_primitive(char):
    return []  # empty list — leaf terminator
```

`split_one` returns an empty list for primitives; `_build_node` returns `None`. Callers handle both.

### 5.2 `split_one` (flat atoms with composed positions)

```python
def split_one(char, loader):
    return _split_recursive(char, parent_position=0, loader=loader)

def _split_recursive(char, parent_position, loader):
    if is_primitive(char):
        return []
    decomp = loader.get(char)
    if decomp is None:
        return None  # unknown
    out = []
    for sub_char, local_pos in decomp:
        final_pos = compose(parent_position, local_pos)
        sub_result = _split_recursive(sub_char, parent_position=final_pos, loader=loader)
        if sub_result is None:
            return None  # propagate unknown
        if sub_result:
            out.extend(sub_result)
        else:
            out.append((sub_char, final_pos))  # primitive leaf
    return out
```

Output is a **flat** list of `(atom_char, final_composed_position)` pairs. Intermediate non-leaf nodes are absorbed into the leaf positions.

`decompose(text, as_tree=False)` builds a flat `DecompositionTree` from this output (each leaf becomes a tree child). Its `to_dsl()` output is the staggered-format string.

### 5.3 `_build_node` (nested tree with intermediate nodes)

```python
def _build_node(char, composed_position, loader):
    if is_primitive(char):
        return None
    decomp = loader.get(char)
    if decomp is None:
        return None
    children = []
    for sub_char, local_pos in decomp:
        parent_slot = composed_position if composed_position is not None else 0
        sub_composed = compose(parent_slot, local_pos)
        sub_tree = _build_node(sub_char, sub_composed, loader)
        if sub_tree is None:
            children.append(DecompositionTree(char=sub_char, children=(), position=sub_composed))
        else:
            children.append(sub_tree)
    return DecompositionTree(char=char, children=tuple(children), position=composed_position)
```

Output is a **nested** `DecompositionTree`. Every non-primitive component is preserved as its own node; only primitives and unknown non-primitives are leaves.

`read_structure(text)` uses this walker. The returned trees have full hierarchy, with positions composed at every level.

### 5.4 Composition as parent ⊙ child

Both walkers chain positions through `compose(parent, child)` (see `docs/component-position-encoding.md` §3 for the full table). Geometrically invalid pairs raise `CompositionError` rather than returning a value.

## 6. Worked Example: `踩`

```
Decomposition data:
  踩 → [(足, 30), (采, 40)]
  采 → [(爪, 10), (木, 20)]
  足, 爪, 木 are primitives (in primitives.json).

read_structure("踩") walks:
  _build_node(踩, composed_position=None, loader)
    parent slot = 0 (root)
    sub 足, local_pos=30:
      composed = compose(0, 30) = 30
      _build_node(足, composed_position=30, loader)
        足 is primitive → returns None
      child = DecompositionTree(char='足', children=(), position=30)
    sub 采, local_pos=40:
      composed = compose(0, 40) = 40
      _build_node(采, composed_position=40, loader)
        sub 爪, local_pos=10:
          composed = compose(40, 10) = 60
          _build_node(爪, composed_position=60, loader)
            爪 is primitive → returns None
          child = DecompositionTree(char='爪', children=(), position=60)
        sub 木, local_pos=20:
          composed = compose(40, 20) = 80
          _build_node(木, composed_position=80, loader)
            木 is primitive → returns None
          child = DecompositionTree(char='木', children=(), position=80)
        return DecompositionTree(char='采', children=(爪, 木), position=40)
      child = DecompositionTree(char='采', children=(爪, 木), position=40)
    return DecompositionTree(char='踩', children=(足, 采), position=None)
```

Returned tree:

```
DecompositionTree(char='踩', position=None, children=(
    DecompositionTree(char='足', position=30, children=()),                # primitive leaf
    DecompositionTree(char='采', position=40, children=(                   # intermediate
        DecompositionTree(char='爪', position=60, children=()),            # primitive leaf
        DecompositionTree(char='木', position=80, children=()),            # primitive leaf
    )),
))
```

`.atoms = ('足', '爪', '木')`, `.positions = (30, 60, 80)`. `.to_dsl() = '踩 [30]:足 [60]:爪 [80]:木'`.

## 7. Compare With `decompose` (flat)

`decompose("踩", as_tree=True)` uses the flat walker (`split_one`). Its result also has `.atoms = ('足', '爪', '木')` and `.positions = (30, 60, 80)`, but the tree structure is collapsed:

```
DecompositionTree(char='踩', position=None, children=(
    DecompositionTree(char='足', position=30, children=()),                # leaf (was already leaf)
    DecompositionTree(char='爪', position=60, children=()),                # leaf (was grandchild!)
    DecompositionTree(char='木', position=80, children=()),                # leaf (was grandchild!)
))
```

`采` as an intermediate node is **lost** in the flat form. Use `read_structure(...)` when you need the full hierarchy; use `decompose(...)` (DSL string form) when you only need atoms and positions.

## 8. Error Handling

| Condition | Behavior (strict=True) | Behavior (strict=False) |
|-----------|----------------------|-------------------------|
| Char has no entry across all tiers | Raise `UnknownCharacterError` | Emit `?[?]:?` marker tree |
| Loader JSON contains invalid position code | Raise `InvalidPositionCodeError` at loader init | (same) |
| Char → sub-char breaks composition chain | None propagates; raises if strict | Marker tree |
| DSL parsing finds malformed structure | (DSL parser only — not raised by decomposition) | n/a |

## 9. CLI Surface

```bash
python -m chinese_decompose 踩                  # JSON (default since v0.1.1)
python -m chinese_decompose 踩 --format dsl    # DSL string
python -m chinese_decompose 踩 --format tree   # repr() of nested trees
python -m chinese_decompose --self-test        # coverage report
python -m chinese_decompose 走 --primitives p.json  # override primitive set
```

## 10. Related Docs

- **Position code reference**: [`docs/component-position-encoding.md`](component-position-encoding.md) — full table, composition operator rules, surround transparency, 4-cell strips.
- **Spec**: [`docs/superpowers/specs/2026-07-16-cjk-semantic-split-design.md`](superpowers/specs/2026-07-16-cjk-semantic-split-design.md) — design rationale, source standards, full data tier layout.
- **Implementation plan**: [`docs/superpowers/plans/2026-07-16-cjk-semantic-split-implementation.md`](superpowers/plans/2026-07-16-cjk-semantic-split-implementation.md).
