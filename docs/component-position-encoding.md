# Component Position Encoding



---

## 中文摘要

本文档规定 **9 宫格 2 位数字位置编码**，用于标记 CJK 汉字任意组件在所属字符框内的位置。`DecompositionTree` 的每个节点的 `position` 字段就是这些编码之一。

**结构**：每位数字 `AB`：
- `A` = 所在空间区域（基本方位 / 角象限 / 包围框）
- `B` = 在该区域内的子分区；`0` 表示"整个原子槽位"

**核心规则（口诀）**：

| 位置 | 含义 |
|------|------|
| `00/10/20/30/40` | 中 / 上 / 下 / 左 / 右 |
| `50/60/70/80` | 左上 / 右上 / 左下 / 右下 |
| `14/16` | 上下三分拆（中间壁条）— 例：`目` |
| `34/36` | 左右三分拆 — 例：`罒` |
| `90–99` | 包围框壁（回/凵/匚/冂/.../匕） |

**`⊙` 组合算子**：父子位置按空间几何合成。例如 `right(40) ⊙ top(10) = top-right(60)`。

更多细节（含完整 10×10 组合表）见下方正文。

---

This document specifies the 9-grid 2-digit position encoding that locates every component of a CJK character within its enclosing frame. Every node in a `DecompositionTree` carries one of these codes as its `position: int` field.

## 1. Overview

Each position is a 2-digit integer `AB` where:

- **Digit `A`** = spatial zone (cardinal axis, corner quadrant, or surround envelope).
- **Digit `B`** = sub-zone within the parent zone. `0` means "the whole zone" — an atomic slot.

The rule "every digit followed by 0" applies to atomic single-slot positions: 1→10, 2→20, 3→30, 4→40. Surround variants 9X drop the 0 because they encode the *direction the wall faces*, not a slot size.

## 2. Position Code Reference

### 2.1 Atomic Single-Slot Cardinal Directions

| Code | Spatial role | Chinese |
|------|-------------|---------|
| `00` | Center | 中央 |
| `10` | Top | 上 |
| `20` | Bottom | 下 |
| `30` | Left | 左 |
| `40` | Right | 右 |

### 2.2 Atomic Single-Slot Corner Diagonals

| Code | Spatial role | Chinese |
|------|-------------|---------|
| `50` | Top-Left corner | 左上 |
| `60` | Top-Right corner | 右上 |
| `70` | Bottom-Left corner | 左下 |
| `80` | Bottom-Right corner | 右下 |

### 2.3 4-Cell Layout Strips

When a character has three logical zones and a divider splits the middle zone into two wall-strips (e.g. `罒` with a vertical wall, `目` with a horizontal wall), the middle is encoded as TWO adjacent positions:

| Code | Role | Example |
|------|------|---------|
| `14` | Vertical-split upper-strip (right half of middle row, on the top side) | `目` → `10, 14, 16, 20` |
| `16` | Vertical-split lower-strip (left half of middle row, on the bottom side) | `目` → `10, 14, 16, 20` |
| `34` | Horizontal-split right-strip (right half of middle column, on the left side) | `罒` → `30, 34, 36, 40` |
| `36` | Horizontal-split left-strip (left half of middle column, on the right side) | `罒` → `30, 34, 36, 40` |

Convention: **`4` = inner-right-edge of the parent zone**, **`6` = inner-left-edge of the parent zone**.

### 2.4 Surround Envelopes (Outer Wall Position)

When a component is an outer envelope, the code marks which direction the wall faces. The wall is the only thing at that position; anything inside is handled separately (children placed at their own 9-grid coordinates relative to the character's frame, per §3).

| Code | Wall direction | Sample character |
|------|----------------|------------------|
| `90` | Full surround (all walls present) | `回` |
| `91` | From below | `凵` |
| `92` | From left | `匚` |
| `93` | From above | `冂` |
| `94` | From right (extension) | — |
| `95` | From upper-left corner | `厂` |
| `96` | From lower-right corner (extension) | — |
| `97` | From upper-right corner | `勹` |
| `99` | From lower-left corner | `匕` |

Note: `98` is reserved but currently unused (semantics TBD).

## 3. Composition Operator `⊙`

When a component sits inside a parent zone, the parent's position and the child's local position combine via `compose(parent, child) → final`. The combination is **non-commutative** (parent first).

### 3.1 Rules

- **Non-commutative**: `compose(p, c) != compose(c, p)` in general.
- **Cardinal collapse**: a child on the parent's orthogonal axis collapses to the parent's cardinal direction. Example: `compose(left=30, right=40) = 30` (left's right-edge collapses back to left).
- **Corners from cross combinations**: corners `50/60/70/80` only arise when parent cardinal × orthogonal child axis cross. Example: `compose(top=10, right=40) = 60` (top-right).
- **Surround transparency**: a surround parent passes children through unchanged relative to the character's frame. Example: `compose(surround=90, top=10) = 10` (child top stays top).
- **Center passthrough**: parent at center (`00`) is the composition identity — any child passes through. Example: `compose(00, 30) = 30`.
- **Geometrically invalid pairs raise `CompositionError`**: opposite-direction pairs like `compose(top=10, bottom=20)` are invalid.

### 3.2 Full Composition Table

Notation: `-` indicates a geometrically invalid combination.

| parent ⊙ child | 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 9X |
|---------------|----|----|----|----|----|----|----|----|----|----|
| **00**         | 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 9X |
| **10**         | 10 | 10 | -  | 50 | 60 | 50 | 60 | -  | -  | -  |
| **20**         | 20 | -  | 20 | 70 | 80 | -  | -  | 70 | 80 | -  |
| **30**         | 30 | 50 | 70 | 30 | 30 | 50 | 50 | 70 | 70 | -  |
| **40**         | 40 | 60 | 80 | 40 | 40 | 60 | 60 | 80 | 80 | -  |
| **50**         | 50 | 50 | 50 | 50 | 50 | 50 | 50 | 70 | 70 | -  |
| **60**         | 60 | 60 | 60 | 60 | 60 | 60 | 60 | 80 | 80 | -  |
| **70**         | 70 | 50 | 70 | 70 | 70 | 50 | 50 | 70 | 70 | -  |
| **80**         | 80 | 60 | 80 | 80 | 80 | 60 | 60 | 80 | 80 | -  |
| **9X**         | 00 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | -  |

The full programmatic source lives in `src/chinese_decompose/structures.py::COMPOSE_TABLE`.

### 3.3 Worked Composition Example

Decomposing `踩` → `足` (left=30) + `采` (right=40):

For the second-level `采` → `爪` (top=10) + `木` (bottom=20), `采` is the right child of `踩`. The composition works through:

```
爪 final = compose(parent_slot_of_采, local_pos_of_爪)
        = compose(right=40, top=10)
        = 60  (top-right)

木 final = compose(parent_slot_of_采, local_pos_of_木)
        = compose(right=40, bottom=20)
        = 80  (bottom-right)
```

Resulting positions: `足=30`, `爪=60`, `木=80`. The DSL encoding is `踩 [30]:足 [60]:爪 [80]:木`.

## 4. Where the Position Code Lives

| Carrier | Field | Notes |
|---------|-------|-------|
| `DecompositionTree.position: int \| None` | every node | composed final position |
| `DecompositionTree.positions: tuple[int, ...]` | leaves only | flat list via DFS |
| DSL string `[XX]` brackets | leaves only | carries NEXT leaf's position in the staggered format |
| `json` output's `"positions"` field | leaves only | parallel array to `"atoms"` |

The **intermediate (non-leaf) nodes** also carry a `position` (their slot in their parent's frame). Only leaves are listed in the flat `.atoms` / `.positions` / DSL / JSON forms.

## 5. Quick Reference Card

```
00  中央        10  ↑ 上        20  ↓ 下
30  ← 左        40  → 右
50  ↖ 左上      60  ↗ 右上      70  ↙ 左下      80  ↘ 右下
14/16  vertical 4-cell strips (目)
34/36  horizontal 4-cell strips (罒)
90-99  surround envelopes (回 凵 匚 冂 ... 匕)
```

Every `read_structure(text)` walk tracks these codes as the recursive parent-child decomposition unfolds. See `docs/decomposition-logic.md` for how they are computed end-to-end.
