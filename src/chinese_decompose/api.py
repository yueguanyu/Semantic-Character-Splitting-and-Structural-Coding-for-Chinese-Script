"""Decomposition tree and DSL serialization helpers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Union

from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader as _make_loader
from chinese_decompose.split import split_one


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
    as_tree: bool = False,
    strict: bool = True,
    loader=None,
) -> Union[str, list[DecompositionTree]]:
    """Decompose each character in `text` and return DSL string or list of trees.

    Args:
        text: String of one or more CJK characters.
        as_tree: If True, return list of DecompositionTree (one per char).
                 If False (default), return the flat DSL string.
        strict: If True (default), raise UnknownCharacterError on missing data.
                If False, emit `?[?]:?` markers.
        loader: Optional Loader instance. Defaults to singleton via make_loader().

    Returns:
        If as_tree=False: a DSL string. Multi-char input joined by `|`.
        If as_tree=True: a list of DecompositionTree (one per char, in input order).
    """
    if loader is None:
        loader = _make_loader()

    trees: list[DecompositionTree] = []
    for char in text:
        flat = split_one(char, loader)
        if flat is None:
            if strict:
                raise UnknownCharacterError(char)
            trees.append(_marker_tree())
            continue

        if not flat:
            # Primitive leaf
            trees.append(DecompositionTree(char=char, children=()))
        else:
            children = tuple(
                DecompositionTree(char=atom, children=(), position=pos)
                for atom, pos in flat
            )
            trees.append(DecompositionTree(char=char, children=children))

    if as_tree:
        return trees
    return "|".join(t.to_dsl() for t in trees)


def _marker_tree() -> DecompositionTree:
    """Marker tree for unknown characters in non-strict mode."""
    return DecompositionTree(
        char="?",
        children=(DecompositionTree(char="?", children=(), position=0),),
    )


__all__ = ["DecompositionTree", "decompose"]
