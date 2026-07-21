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
        - ``[(char, parent_position)]`` if `char` is an **implicit atom** —
          not in primitives, not in decomp data. Caller distinguishes this
          from a true primitive by ``len(result) == 1 and result[0][0] == char``
          and emits DSL form ``<char> [0]:<char>``.
        - list of (atom_char, position) pairs after full recursive expansion.
        - None if `char` is a primitive OR an implicit atom depending on call
          path. Callers should treat empty list as primitive and the implicit
          atom signal via the len-1 self-reference heuristic in ``api.decompose``.

    Sub-characters that appear as atoms but lack their own decomp entry
    (orphan atoms, e.g. ``㓁`` in ``罕 → 㓁 + 干``) are treated as implicit
    primitives so the parent decomposition still succeeds.

    Note: as of v0.5.1, top-level chars without data are also treated as
    implicit atoms (``[(char, 0)]``). Strict-mode `UnknownCharacterError` is
    raised by ``api.decompose`` when no fallback is desired.
    """
    return _split_recursive(char, parent_position=0, loader=loader)


def _split_recursive(
    char: str, parent_position: int, loader: "Loader"
) -> list[tuple[str, int]] | None:
    """Recursively walk the decomposition tree, composing positions.

    Return contract:
        - [] if `char` is a primitive.
        - [(char, parent_position)] if `char` is an implicit atom (no data,
          not primitive). The single entry signals "implicit atom" to callers.
        - list of (atom, pos) pairs after recursive expansion.
        - None only for sub-char failures inside a composite — handled by
          orphan-atom fallback below.
    """
    if is_primitive(char):
        # True primitive: empty list, caller emits bare `<char>`.
        return []

    decomp = loader.get(char)
    if decomp is None:
        # Implicit atom: char is not in the data and not a primitive.
        # Return a single self-reference so the caller can distinguish from
        # primitive (empty list) and emit `<char> [0]:<char>`.
        return [(char, parent_position)]

    out: list[tuple[str, int]] = []
    for sub_char, local_pos in decomp:
        final_pos = compose(parent_position, local_pos)
        sub_result = _split_recursive(sub_char, parent_position=final_pos, loader=loader)
        if not sub_result:
            # Primitive sub-character OR implicit atom sub-character:
            # emit just the char with final position.
            out.append((sub_char, final_pos))
        elif len(sub_result) == 1 and sub_result[0][0] == sub_char:
            # Implicit atom sub-character (already in implicit-atom form).
            # Pass through.
            out.append(sub_result[0])
        else:
            out.extend(sub_result)
    return out
