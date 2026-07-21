"""Decomposition tree and DSL serialization helpers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Union

from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader as _make_loader
from chinese_decompose.primitives import is_primitive
from chinese_decompose.script import normalize_script
from chinese_decompose.split import split_one
from chinese_decompose.structures import compose


@dataclass(frozen=True)
class DecompositionTree:
    """Immutable decomposition result for a single character.

    Attributes:
        char: The original character (str of length 1).
        children: Tuple of sub-trees at the next level.
        position: The character's own 2-digit position code (set by parent).

    Derived properties:
        atoms: Flat list of leaf characters (primitives) in DFS order.
        positions: Flat list of leaf positions corresponding to atoms.
    """

    char: str
    children: tuple["DecompositionTree", ...] = ()
    position: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.char, str) or len(self.char) != 1:
            raise ValueError(
                f"char must be a single-character string, got {self.char!r}"
            )

    @property
    def atoms(self) -> tuple[str, ...]:
        """Leaf (primitive) characters in DFS decomposition order."""
        if not self.children:
            return (self.char,)
        out: list[str] = []
        for child in self.children:
            out.extend(child.atoms)
        return tuple(out)

    @property
    def positions(self) -> tuple[int, ...]:
        """Leaf positions corresponding to atoms, in DFS order."""
        if not self.children:
            return (self.position,) if self.position is not None else ()
        out: list[int] = []
        for child in self.children:
            out.extend(child.positions)
        return tuple(out)

    def to_dsl(self) -> str:
        """Serialize to DSL format per spec §5.1.

        Staggered format: each segment's bracket carries the NEXT leaf's
        position; the final leaf is bare. A single space is inserted between
        every character (root or leaf) and its following bracketed position,
        e.g. `踩 [30]:足 [60]:爪 [80]:木`. Primitives emit just the char.
        """
        if not self.children:
            return self.char

        leaves = self.atoms
        leaf_positions = self.positions

        if not leaf_positions:
            return self.char + ":" + ":".join(leaves)

        parts: list[str] = [f"{self.char} [{leaf_positions[0]}]"]
        for i in range(len(leaves) - 1):
            parts.append(f"{leaves[i]} [{leaf_positions[i + 1]}]")
        parts.append(leaves[-1])
        return ":".join(parts)


def decompose(
    text: str,
    *,
    as_tree: bool = False,
    strict: bool = True,
    script: str | None = None,
    loader=None,
) -> Union[str, list[DecompositionTree]]:
    """Decompose each character in `text` and return DSL string or list of trees.

    Args:
        text: String of one or more 汉字 (Chinese characters).
        as_tree: If True, return list of DecompositionTree (one per char).
                 If False (default), return the flat DSL string.
        strict: If True (default), raise UnknownCharacterError on missing data.
                If False, emit `?[?]:?` markers.
        script: One of ``"zh-Hans"`` (default) or ``"zh-Hant"``.
            Ignored when ``loader`` is provided.
        loader: Optional Loader instance. Defaults to singleton via make_loader().

    Returns:
        If as_tree=False: a DSL string. Multi-char input joined by `|`.
        If as_tree=True: a list of DecompositionTree (one per char, in input order).
    """
    if loader is None:
        loader = _make_loader(script=normalize_script(script))

    trees: list[DecompositionTree] = []
    for char in text:
        flat = split_one(char, loader)
        if flat is None:
            if strict:
                raise UnknownCharacterError(char)
            trees.append(_marker_tree())
            continue

        if not flat:
            # True primitive leaf: bare char in DSL output.
            trees.append(DecompositionTree(char=char, children=()))
        elif len(flat) == 1 and flat[0][0] == char and not is_primitive(char):
            # Implicit atom: char has no data and is not a primitive.
            # Emit as `<char> [0]:<char>` (self-loop at position 0).
            leaf = DecompositionTree(char=char, children=(), position=0)
            trees.append(DecompositionTree(char=char, children=(leaf,)))
        else:
            # Composite with multiple atoms (or single implicit atom inside
            # a composite context — handled by split_recursive).
            children = tuple(
                DecompositionTree(char=atom, children=(), position=pos)
                for atom, pos in flat
            )
            trees.append(DecompositionTree(char=char, children=children))

    if as_tree:
        return trees
    return "|".join(t.to_dsl() for t in trees)


def read_structure(
    text: str,
    *,
    strict: bool = True,
    script: str | None = None,
    loader=None,
) -> list[DecompositionTree]:
    """Read the structural decomposition of each character in `text`.

    Purpose-built structural-read API. Returns one :class:`DecompositionTree`
    per character in input order. Each tree node carries a ``position: int``
    field — the 2-digit code from the 9-grid spatial encoding that locates
    the node within the character's frame. Children of a node sit at
    positions relative to their parent's slot.

    Unlike :func:`decompose` which collapses intermediate (non-leaf) nodes
    into a flat DSL string, ``read_structure`` preserves the **full nested
    hierarchy**. Every intermediate component becomes a tree node; only
    primitives and characters with no further decomposition are leaves.

    Each node's ``position`` is the **composed** final position (parent ⊙ child
    local position), not the bare local position. See
    ``docs/component-position-encoding.md`` for the composition table.

    Args:
        text: String of one or more 汉字 (Chinese characters).
        strict: If True (default), raise :class:`UnknownCharacterError` on
            missing data. If False, emit ``?[?]:?`` marker trees in place
            of unknown chars.
        script: Same as ``decompose``. Ignored when ``loader`` is provided.
        loader: Optional :class:`Loader` instance. Defaults to the singleton
            resolved by :func:`make_loader`.

    Returns:
        list[DecompositionTree]: one tree per character in ``text``.

        Each tree exposes:
        - ``char``: the original character
        - ``children``: tuple of sub-trees (empty for primitives and unknown
          markers)
        - ``position``: this node's 2-digit position code (or ``None`` if
          not assigned)
        - ``atoms`` (property): flat tuple of leaf characters in DFS order
        - ``positions`` (property): flat tuple of leaf positions in DFS order
        - ``to_dsl()``: serialize to the human-readable DSL format

    Raises:
        UnknownCharacterError: when ``strict=True`` and any char lacks data.

    Example:
        >>> from chinese_decompose import read_structure
        >>> trees = read_structure("踩")
        >>> trees[0].char
        '踩'
        >>> trees[0].atoms
        ('足', '爪', '木')
        >>> trees[0].positions
        (30, 60, 80)
        >>> # 采 is preserved as an intermediate node:
        >>> 采_node = trees[0].children[1]
        >>> 采_node.char, 采_node.position
        ('采', 40)
    """
    if loader is None:
        loader = _make_loader(script=normalize_script(script))

    trees: list[DecompositionTree] = []
    for char in text:
        if is_primitive(char):
            trees.append(DecompositionTree(char=char, children=()))
            continue
        decomp = loader.get(char)
        if decomp is None:
            if strict:
                raise UnknownCharacterError(char)
            # Implicit atom: char has no data, render as self-loop at position 0.
            leaf = DecompositionTree(char=char, children=(), position=0)
            trees.append(DecompositionTree(char=char, children=(leaf,)))
            continue
        trees.append(_build_node(char, composed_position=None, loader=loader))
    return trees


def _build_node(
    char: str,
    composed_position: int | None,
    loader,
) -> DecompositionTree | None:
    """Build a nested DecompositionTree for ``char``.

    ``composed_position`` is the composed final position of this node within
    its parent's frame. ``None`` means it's the root (no parent slot to
    compose with).

    Unlike ``split_one`` which flattens intermediate nodes into leaf atoms,
    this walker preserves the full hierarchy. Every non-primitive component
    becomes its own node with children. Each node's ``position`` field is the
    composed final position. Returns ``None`` if ``char`` is primitive or
    has no entry in the loader (caller decides fallback).
    """
    if is_primitive(char):
        return None
    decomp = loader.get(char)
    if decomp is None:
        return None

    children: list[DecompositionTree] = []
    for sub_char, local_pos in decomp:
        # Final position of this child = parent_slot ⊙ child_local.
        # For the root (composed_position=None), use 0 (center) — child passthrough.
        parent_slot = composed_position if composed_position is not None else 0
        sub_composed = compose(parent_slot, local_pos)
        sub_tree = _build_node(
            sub_char, composed_position=sub_composed, loader=loader
        )
        if sub_tree is None:
            # Non-primitive with no further data, OR primitive:
            # emit as leaf with composed position.
            children.append(
                DecompositionTree(
                    char=sub_char, children=(), position=sub_composed
                )
            )
        else:
            children.append(sub_tree)
    return DecompositionTree(
        char=char, children=tuple(children), position=composed_position
    )


def _marker_tree() -> DecompositionTree:
    """Marker tree for unknown characters in non-strict mode."""
    return DecompositionTree(
        char="?",
        children=(DecompositionTree(char="?", children=(), position=0),),
    )


__all__ = ["DecompositionTree", "decompose", "read_structure"]
