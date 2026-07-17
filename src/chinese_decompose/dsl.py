"""DSL serializer and parser per spec §5."""
from __future__ import annotations

import re
from typing import Iterable, Union

from chinese_decompose.api import DecompositionTree
from chinese_decompose.errors import MalformedDSLParseError
from chinese_decompose.structures import VALID_POSITIONS

# Match a single char (any Unicode code point) followed by optional
# whitespace and an optional bracketed integer position. The character
# classification is deferred to ``_is_atom_char`` so the regex stays simple.
_SEGMENT_PATTERN = re.compile(
    r"^(.)\s*(?:\[(-?\d+)\])?\s*$",
    re.UNICODE,
)


def _is_atom_char(c: str) -> bool:
    """Return True if ``c`` is an acceptable atom in a DSL segment.

    Accepts the standard CJK blocks encountered in real-data:
      - CJK Unified Ideographs (U+4E00–U+9FFF)
      - CJK Unified Ideographs Extension A (U+3400–U+4DBF)
      - CJK Compatibility Ideographs (U+F900–U+FAFF)
      - CJK Unified Ideographs Extensions B–G (U+20000–U+2FFFF)
    Plus the ASCII "?" sentinel used for ``?[?]:?`` markers.
    """
    if c == "?":
        return True
    if not c:
        return False
    cp = ord(c[0])
    return (
        0x3400 <= cp <= 0x4DBF   # Extension A
        or 0x4E00 <= cp <= 0x9FFF  # Unified
        or 0xF900 <= cp <= 0xFAFF  # Compatibility
        or 0x20000 <= cp <= 0x2FFFF  # Extensions B–G + supplementary
    )


def serialize_tree(tree: DecompositionTree) -> str:
    """Serialize a single DecompositionTree to DSL.

    Delegates to DecompositionTree.to_dsl() — same staggered format
    (each segment's bracket is the NEXT leaf's position; last leaf is bare)
    with spaces between chars and brackets.
    """
    return tree.to_dsl()


def serialize_many(trees: Iterable[DecompositionTree]) -> str:
    """Serialize multiple trees joined by `|` (per spec §5.3)."""
    return "|".join(serialize_tree(t) for t in trees)


def _parse_position(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        code = int(raw)
    except ValueError as e:
        raise MalformedDSLParseError(f"Position code not an integer: {raw!r}") from e
    if code not in VALID_POSITIONS:
        raise MalformedDSLParseError(f"Position code {code!r} not in valid set")
    return code


def parse_dsl(dsl_str: str) -> DecompositionTree:
    """Parse a DSL string into a DecompositionTree.

    Format: `<root>[<pos>]:<segment>:<segment>:...:<lastLeaf>`.

    The last leaf is bare (no brackets). Earlier segments may also lack
    brackets (treated as position=None). Parser is 1-level — produces a flat
    tree where children are leaves (intermediate non-leaf nodes are not
    reconstructed; full round-trip would need richer nesting logic, deferred
    to a future task).

    Raises:
        MalformedDSLParseError: on empty input, missing/invalid chars,
        non-numeric or out-of-set position codes, or empty segments.
    """
    if not dsl_str:
        raise MalformedDSLParseError("Empty DSL string")

    raw_segments = dsl_str.split(":")
    if not raw_segments or not raw_segments[0]:
        raise MalformedDSLParseError("Missing root segment")

    root_match = _SEGMENT_PATTERN.match(raw_segments[0])
    if not root_match:
        raise MalformedDSLParseError(f"Invalid root segment: {raw_segments[0]!r}")
    root_char = root_match.group(1)
    if not _is_atom_char(root_char):
        raise MalformedDSLParseError(f"Invalid root char: {root_char!r}")
    root_position = _parse_position(root_match.group(2))

    # Detect malformed (missing/extra colons). Bare segments are allowed only
    # for the very last one.
    children: list[DecompositionTree] = []
    for idx, seg in enumerate(raw_segments[1:], start=1):
        last = idx == len(raw_segments) - 1
        if not seg:
            if last and idx == 1:
                # Just `好[30]:` — trailing colon, treat as 1-leaf tree
                break
            raise MalformedDSLParseError(f"Empty segment at index {idx}")
        m = _SEGMENT_PATTERN.match(seg)
        if not m:
            raise MalformedDSLParseError(f"Invalid segment: {seg!r}")
        child_char = m.group(1)
        if not _is_atom_char(child_char):
            raise MalformedDSLParseError(f"Invalid segment char: {child_char!r}")
        child_pos_raw = m.group(2)
        if child_pos_raw is None and not last:
            raise MalformedDSLParseError(f"Non-final segment missing position: {seg!r}")
        child_position = _parse_position(child_pos_raw)
        children.append(
            DecompositionTree(char=child_char, children=(), position=child_position)
        )

    return DecompositionTree(
        char=root_char,
        children=tuple(children),
        position=root_position,
    )


def parse_dsl_multi(dsl_str: str) -> list[DecompositionTree]:
    """Parse a multi-character DSL (joined by `|`)."""
    return [parse_dsl(part) for part in dsl_str.split("|") if part]
