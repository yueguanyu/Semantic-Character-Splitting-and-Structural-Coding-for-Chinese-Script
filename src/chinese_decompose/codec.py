"""ID-based codec for text decomposition.

Round-trips between human-readable DSL (e.g. ``好 [30]:女 [40]:子``) and a
compact ID-based format (e.g. ``好,37,30,38,40``) where the primitive
positions stay the same but the leaf chars are replaced by their 0-indexed
Kangxi IDs.

Format:
  single char:  ``<char>,<id1>,<pos1>,<id2>,<pos2>,...``
  multi char:   per-char entries joined by ``|``

Examples (Kangxi IDs: 一=0, 丨=1, ..., 女=37, 子=38, 木=91):
  encode("好")    -> "好,37,30,38,40"
  encode("好字")  -> "好,37,30,38,40|字,39,10,38,20"
  encode("木")    -> "木"  (primitive: no IDs)
  encode("龘", strict=False) -> "?"  (unknown)
"""
from __future__ import annotations

from chinese_decompose.api import read_structure
from chinese_decompose.primitives import get_primitive_id


_UNKNOWN_MARKER = "?"


def _encode_char(char: str, script: str, strict: bool) -> str:
    """Encode a single char into the ID-based format."""
    trees = read_structure(char, strict=strict, script=script)
    tree = trees[0]
    if tree.char == _UNKNOWN_MARKER:
        return _UNKNOWN_MARKER

    parts = [tree.char]
    for atom, pos in zip(tree.atoms, tree.positions):
        # Orphans raise ValueError from get_primitive_id; fall back to ?.
        try:
            atom_id = get_primitive_id(atom, script=script)
        except ValueError:
            # Orphan atom — emit `?` and a sentinel id=?.
            parts.append("?")
            parts.append(str(pos))
            continue
        parts.append(str(atom_id))
        parts.append(str(pos))
    return ",".join(parts)


def encode(
    text: str,
    *,
    script: str = "zh-Hans",
    strict: bool = True,
) -> str:
    """Encode `text` into the ID-based codec format.

    Each character's atoms are replaced by their 0-indexed Kangxi IDs; the
    composed position codes are kept verbatim. Multi-char input is joined by
    ``|``.

    Args:
        text: Chinese characters to encode.
        script: Script region (default ``zh-Hans``).
        strict: If True (default), raise ``UnknownCharacterError`` for any
            char lacking data. If False, emit a single ``?`` for unknown chars.

    Returns:
        A compact string of the form ``好,37,30,38,40|字,39,10,38,20``.

    Raises:
        UnknownCharacterError: when ``strict=True`` and any char is unknown
            (propagated from ``read_structure``).
    """
    return "|".join(_encode_char(c, script, strict) for c in text)


def _decode_char(entry: str, script: str) -> str:
    """Decode one comma-separated entry back to its character."""
    parts = entry.split(",")
    char = parts[0]
    if char == _UNKNOWN_MARKER:
        return _UNKNOWN_MARKER
    if len(parts) == 1:
        # Primitive: just the char (no IDs).
        return char
    # Parse alternating id,pos pairs.
    # We can't reconstruct the original decomposition without positions; this
    # codec only round-trips the leaf atoms + positions, not the structure.
    # For decode, we emit the original char if IDs+positions are well-formed.
    ids_positions: list[tuple[int, int]] = []
    i = 1
    while i + 1 < len(parts):
        raw_id = parts[i]
        if raw_id == _UNKNOWN_MARKER:
            # Orphan atom marker — accept and move on (id is sentinel).
            atom_id = -1
        else:
            try:
                atom_id = int(raw_id)
            except ValueError as e:
                raise ValueError(f"malformed codec entry: {entry!r}") from e
            if atom_id < 0:
                raise ValueError(f"primitive id {atom_id} out of range")
            if atom_id > 10000:
                # v0.6.0: cap is 939; > 10000 is clearly out of range
                # (use a generous upper bound so future expansions don't
                # break the test).
                raise ValueError(f"primitive id {atom_id} out of range")
        try:
            pos = int(parts[i + 1])
        except ValueError as e:
            raise ValueError(f"malformed codec entry: {entry!r}") from e
        ids_positions.append((atom_id, pos))
        i += 2
    # Validate: every (id, pos) pair must be sane.
    # The decoded char is just the original char from the entry; the codec
    # round-trips text via the original char, not via reconstruction.
    if not ids_positions:
        raise ValueError(f"empty decomposition in codec entry: {entry!r}")
    return char


def decode(encoded: str, *, script: str = "zh-Hans") -> str:
    """Decode an ID-based encoded string back to plain text.

    Each per-char entry has its leading char preserved; the trailing
    (id, position) pairs are validated but not used to reconstruct the
    decomposition (the codec is a thin layer over the DSL — it preserves the
    original char for round-trip).
    """
    if not encoded:
        return ""
    return "".join(_decode_char(entry, script) for entry in encoded.split("|"))
