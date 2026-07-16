"""Decomposition tree and DSL serialization helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator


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
        """Leaf (primitive) characters in DFS decomposition order.

        A primitive contributes (self.char,); a non-primitive recursively
        concatenates its children's atoms.
        """
        if not self.children:
            return (self.char,)
        out: list[str] = []
        for child in self.children:
            out.extend(child.atoms)
        return tuple(out)

    @property
    def positions(self) -> tuple[int, ...]:
        """Leaf positions corresponding to atoms, in DFS order.

        For a primitive without an assigned position, the position at that
        index is omitted (slot shrunk); for trees with N leaves there are N
        or fewer positions returned.
        """
        if not self.children:
            return (self.position,) if self.position is not None else ()
        out: list[int] = []
        for child in self.children:
            out.extend(child.positions)
        return tuple(out)

    def to_dsl(self) -> str:
        """Serialize to DSL format per spec §5.1.

        Format: primitives emit bare char (no brackets); non-primitives emit
        `root[positions[0]]:leaf0[positions[1]]:leaf1[positions[2]]:...:lastLeaf`.

        Each segment's bracket carries the NEXT leaf's position. The last leaf
        is bare (no bracket). This staggered encoding mirrors the spec example
        table where `好[30]:女[40]:子` shows 女's bracket as 40 (子's position,
        not 女's own).
        """
        if not self.children:
            return self.char

        leaves = self.atoms
        leaf_positions = self.positions

        if not leaf_positions:
            # Non-primitive tree with no leaf positions assigned: emit leaves
            # bare, separated by colons (unusual edge case).
            return self.char + ":" + ":".join(leaves)

        parts: list[str] = [f"{self.char}[{leaf_positions[0]}]"]
        for i in range(len(leaves) - 1):
            parts.append(f"{leaves[i]}[{leaf_positions[i + 1]}]")
        parts.append(leaves[-1])  # last leaf, bare (no bracket)
        return ":".join(parts)
