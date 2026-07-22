"""Flatten decomp data: recursively expand all entries to leaf atoms only.

v0.6.0 (per spec): every line in decomp_zh-Hans-general.txt and
decomp_zh-Hant-general.txt ships as the final flat decomposition. Each
entry's atoms are all primitives (no intermediate composite components).

This script takes the current (potentially nested) decomp files and
emits flattened versions. It loads the bundled decomp data plus the
patch file as a lookup table, then recursively expands each entry.

Run:
    python scripts/flatten.py --in-place   # rewrites both data files in place
"""
from __future__ import annotations

import argparse
from pathlib import Path

from chinese_decompose.dsl import parse_dsl
from chinese_decompose.primitives import get_primitives
from chinese_decompose.structures import compose


def _flatten_entry(
    char: str, dsl_str: str, decomp_table: dict[str, str], primitives: set[str], _seen: set | None = None,
) -> str:
    """Recursively expand a single DSL entry to all-leaf form.

    Args:
        char: The character whose decomp we're flattening.
        dsl_str: The original DSL string (e.g. ``"踩 [30]:足 [40]:采"``).
        decomp_table: Mapping from char to its raw DSL string. Used to
            recursively look up child components.
        primitives: Set of primitive chars (e.g. all Kangxi 214).

    Returns:
        A flattened DSL string with all leaves being primitives, e.g.
        ``"踩 [30]:足 [60]:爪 [80]:木"``.
    """
    if _seen is None:
        _seen = set()
    _seen.add(char)

    tree = parse_dsl(dsl_str)
    leaves = _walk(tree.char, tree.children, parent_position=0,
                   decomp_table=decomp_table, primitives=primitives, _seen=_seen)
    return _to_dsl(tree.char, leaves)


def _walk(
    char: str,
    children: tuple,
    parent_position: int,
    decomp_table: dict[str, str],
    primitives: set[str],
    _seen: set,
) -> list[tuple[str, int]]:
    """Recursively walk the tree, expanding composite components.

    Returns a flat list of (leaf_char, composed_position) tuples.
    Stops at primitives (treated as leaves) or implicit atoms.
    """
    if not children:
        # Bare primitive at the top (e.g. decomp entry like "木\t" with no
        # atoms on the right of the tab).
        if char in primitives:
            return []
        # Implicit atom (a char that was treated as leaf because no data).
        return [(char, parent_position)]

    out: list[tuple[str, int]] = []
    for child in children:
        composed = compose(parent_position, child.position)
        if child.char in primitives:
            # Primitive leaf.
            out.append((child.char, composed))
            continue
        # Non-primitive child: look up its decomp and recurse.
        sub_dsl = decomp_table.get(child.char)
        if sub_dsl is None or sub_dsl.strip() == "":
            # Implicit atom: sub_char is not a primitive and has no data.
            out.append((child.char, composed))
            continue
        if child.char in _seen:
            # Cycle (shouldn't happen with proper data, but guard).
            out.append((child.char, composed))
            continue
        sub_tree = parse_dsl(sub_dsl)
        out.extend(
            _walk(
                child.char, sub_tree.children, composed,
                decomp_table=decomp_table, primitives=primitives, _seen=_seen | {child.char},
            )
        )
    return out


def _to_dsl(root_char: str, leaves: list[tuple[str, int]]) -> str:
    """Serialize a flat list of leaves back to DSL form.

    Uses the staggered encoding: each segment's bracket carries the
    position of the NEXT leaf. The last leaf is bare.
    """
    if not leaves:
        # Primitive with no children: emit just the char.
        return root_char

    parts = [f"{root_char} [{leaves[0][1]}]"]
    for i in range(len(leaves) - 1):
        parts.append(f"{leaves[i][0]} [{leaves[i + 1][1]}]")
    parts.append(leaves[-1][0])
    return ":".join(parts)


def _load_decomp_table(path: Path) -> dict[str, str]:
    """Load a decomp file as a char -> DSL string dict."""
    out: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" not in line:
            continue
        char_field, dsl_str = line.split("\t", 1)
        char = char_field.strip()
        if len(char) != 1:
            continue
        dsl_str = dsl_str.strip()
        if not dsl_str:
            continue
        out[char] = dsl_str
    return out


def flatten_file(input_path: Path, output_path: Path) -> int:
    """Flatten a single decomp file. Returns the number of entries processed."""
    primitives = get_primitives()
    # Read all lines first (avoids simultaneous read+write on same file).
    raw_lines = input_path.read_text(encoding="utf-8").splitlines()
    decomp_table = _load_decomp_table(input_path)
    n = 0
    out_lines: list[str] = []
    for raw in raw_lines:
        line = raw
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            out_lines.append(line)
            continue
        if "\t" not in line:
            # No DSL: a primitive entry (char → primitive leaf).
            out_lines.append(line)
            continue
        char_field, dsl_str = line.split("\t", 1)
        char = char_field.strip()
        if len(char) != 1:
            out_lines.append(line)
            continue
        dsl_str = dsl_str.strip()
        if not dsl_str:
            out_lines.append(line)
            continue
        try:
            flattened = _flatten_entry(char, dsl_str, decomp_table, primitives)
        except Exception as e:
            # Surface error context but continue processing.
            print(f"  [warn] {char!r}: {e!r}; keeping original")
            out_lines.append(line)
            continue
        out_lines.append(f"{char}\t{flattened}")
        n += 1
    output_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return n


def main() -> int:
    p = argparse.ArgumentParser(description="Flatten decomp data files.")
    p.add_argument(
        "--in-place",
        action="store_true",
        help="Rewrite the bundled decomp_zh-Hans-general.txt and "
        "decomp_zh-Hant-general.txt in place",
    )
    args = p.parse_args()

    if not args.in_place:
        p.error("Use --in-place")

    data_dir = Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"
    targets = [
        ("Hans", data_dir / "decomp_zh-Hans-general.txt"),
        ("Hant", data_dir / "decomp_zh-Hant-general.txt"),
    ]
    for label, path in targets:
        n = flatten_file(path, path)
        print(f"  [{label}] {path.name}: {n} entries flattened")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
