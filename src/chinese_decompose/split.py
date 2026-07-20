"""Recursive decomposition walker with position composition."""
from __future__ import annotations

from typing import TYPE_CHECKING

from chinese_decompose.primitives import is_primitive
from chinese_decompose.structures import compose

if TYPE_CHECKING:
    from chinese_decompose.loader import Loader


def split_one(char: str, loader: "Loader") -> list[tuple[str, int]] | None:
    """Recursively decompose `char` into (atom_char, final_position) pairs.

    Returns:
        - [] if `char` is a primitive (no further decomposition).
        - list of (atom_char, position) pairs after full recursive expansion.
        - None if `char` has no entry in the loader.

    The recursion chains position composition: for each sub-character at its
    declared local position, compose with the parent's position to derive the
    final 9-grid position.

    Sub-characters that appear in the data as atoms but lack their own entry
    (orphan atoms, e.g. ``㓁`` in ``罕 → 㓁 + 干``) are treated as implicit
    primitives: the recursion terminates at them and emits them as leaves.
    This prevents an upstream data gap (yi-bai/ids has ~728 such atoms) from
    cascading up and breaking otherwise-valid parent decompositions.
    """
    return _split_recursive(char, parent_position=0, loader=loader)


def _split_recursive(
    char: str, parent_position: int, loader: "Loader"
) -> list[tuple[str, int]] | None:
    """Recursively walk the decomposition tree, composing positions."""
    if is_primitive(char):
        # Primitives terminate; no expansion. Empty list signals leaf.
        return []

    decomp = loader.get(char)
    if decomp is None:
        return None  # unknown

    out: list[tuple[str, int]] = []
    for sub_char, local_pos in decomp:
        final_pos = compose(parent_position, local_pos)
        sub_result = _split_recursive(sub_char, parent_position=final_pos, loader=loader)
        if sub_result is None:
            # Orphan atom: sub_char appears as a component in some other
            # decomposition but has no entry of its own. Treat as an implicit
            # leaf primitive so the parent decomposition still succeeds.
            out.append((sub_char, final_pos))
            continue
        if sub_result:
            out.extend(sub_result)
        else:
            # Primitive sub-character: emit just the char with final position
            out.append((sub_char, final_pos))
    return out
