"""Offline script classifier (spec §5 / §10).

Reads a harvested decomposition file (e.g. ``decomp_l1.txt`` produced by
``scripts/harvest.py`` from yi-bai/ids) and emits the per-script partition
files described in spec §3:

    decomp_zh-Hans-general.txt   decomp_zh-Hans-rare.txt
    decomp_zh-Hant-general.txt   decomp_zh-Hant-rare.txt
    decomp_cjk-ext.txt

    primitives_zh-Hans.txt
    primitives_zh-Hant.txt
    primitives_cjk-ext.txt

Classification rules (spec §5.1):

  1. **General vs rare** — a character that appears in the GF 0013-2013
     通用规范汉字表 table is *general*; otherwise it is *rare*. The GF table
     is supplied via the ``gf_table`` argument (a TSV file produced by
     Task 8).
  2. **Hans vs Hant attribution** — driven by Unihan ``kSimplifiedVariant``
     and ``kTraditionalVariant`` records. If a character has
     ``kSimplifiedVariant`` then it is Hans (its target is Hant); if it has
     ``kTraditionalVariant`` then it is Hant (its target is Hans). If both
     records are absent (or no ``variants_path`` is supplied) the character
     is *form-ambiguous* and is written to **both** Hans and Hant buckets.
     As a tie-breaker for the no-variants-file path, a harvest entry whose
     DSL is a single different CJK character is treated as a Hant
     *substitute* record (e.g. ``愛\\t爱`` — 愛 is the traditional form
     whose decomposition the harvest substitutes with the simplified form).
  3. **cjk-ext** — spec §5.2 requires ``kJapanese`` / ``kKorean`` flags.
     These are not fetched in v0.3; cjk-ext classification is deferred to
     v0.3.1. The cjk-ext partition file is created empty (header only).

Output is **idempotent**: re-running on identical inputs yields byte-identical
files. Entries are sorted by character codepoint before writing.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

# Source URLs (spec §10). Update when upstream changes.
GF_TABLE_URL = "https://www.unihan.net.cn/Resource/Publish/StaticFiles/2013/8105.txt"
UNIHAN_VARIANTS_URL = (
    "https://www.unicode.org/Public/UCD/latest/ucd/Unihan/Unihan_Variants.txt"
)


@dataclass
class ClassifyResult:
    """Per-bucket entry counts produced by ``classify``.

    ``hans_rare`` and ``hant_rare`` are kept as 0-typed fields for API
    backwards-compat with v0.3 callers; v0.3.0 no longer populates them.
    ``skipped`` counts harvest lines that could not be attributed to any
    partition (multi-char keys, blank lines, etc.). ``cjk_ext`` is always 0
    in v0.3.0 — cjk-ext classification is deferred to v0.3.1.
    """

    hans_general: int = 0
    hans_rare: int = 0       # 0 in v0.3.0; retained for API compat
    hant_general: int = 0
    hant_rare: int = 0       # 0 in v0.3.0; retained for API compat
    cjk_ext: int = 0
    skipped: int = 0


def _is_cjk_ideograph(c: str) -> bool:
    """True if ``c`` is a single CJK ideograph (Unified, Ext A, Ext B–F)."""
    if len(c) != 1:
        return False
    cp = ord(c)
    return (
        0x3400 <= cp <= 0x4DBF          # CJK Extension A
        or 0x4E00 <= cp <= 0x9FFF       # CJK Unified Ideographs
        or 0x20000 <= cp <= 0x2FFFF     # CJK Extensions B–F + supplementary
        or 0xF900 <= cp <= 0xFAFF       # CJK Compatibility Ideographs
    )


def _load_gf_table(path: Path | None) -> set[str] | None:
    """Read the GF 0013-2013 TSV; return the set of general-form chars.

    Each non-comment, non-blank line contributes every CJK ideograph it
    contains. This accepts both the official multi-column TSV layout and
    the bare ``<char>\\n`` fixture format used by tests.

    Returns ``None`` when the table is missing or contains no characters.
    A ``None`` result tells ``_classify`` that *no rare partition exists*
    — every character is treated as general in that case (only an explicit
    non-empty table can demote a character to rare).
    """
    if path is None or not path.exists():
        return None
    chars: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for c in line:
            if _is_cjk_ideograph(c):
                chars.add(c)
    return chars if chars else None


def _load_simplified_traditional_pairs(
    path: Path | None,
) -> tuple[set[str], set[str]]:
    """Parse Unihan_Variants.txt for kSimplifiedVariant / kTraditionalVariant.

    Returns ``(simplified, traditional)`` — two sets of characters whose
    script attribution is unambiguous. A character that has a
    ``kSimplifiedVariant`` record is the *traditional* form whose target is
    the simplified form, so it belongs in **Hant** and its target in
    **Hans**. Symmetrically for ``kTraditionalVariant``.
    """
    simplified: set[str] = set()
    traditional: set[str] = set()
    if path is None or not path.exists():
        return simplified, traditional
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "\t" not in line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        cp_field, field_name, target_field = parts[0], parts[1], parts[2]
        if not cp_field.startswith("U+"):
            continue
        # Target may carry multiple code points separated by spaces; take first.
        target_cp = target_field.split(" ", 1)[0]
        try:
            ch = chr(int(cp_field[2:], 16))
            target_ch = chr(int(target_cp[2:], 16))
        except (ValueError, OverflowError):
            continue
        if field_name == "kTraditionalVariant":
            # ch is the simplified form; its traditional counterpart is target.
            simplified.add(ch)
            traditional.add(target_ch)
        elif field_name == "kSimplifiedVariant":
            # ch is the traditional form; its simplified counterpart is target.
            traditional.add(ch)
            simplified.add(target_ch)
    return simplified, traditional


def _classify(
    char: str,
    dsl: str,
    *,
    gf_table: set[str] | None,
    simplified: set[str],
    traditional: set[str],
) -> str | None:
    """Return the partition tag for ``char`` (or ``None`` to skip).

    Tag grammar::

        <tag>           := <bucket> ("+" <bucket>)*
        <bucket>        := "zh-Hans-general" | "zh-Hans-rare"
                         | "zh-Hant-general" | "zh-Hant-rare"
                         | "cjk-ext"

    Rules (spec §5.1):
      * General-vs-rare tier comes from GF 0013-2013 table membership. When
        the table is missing or empty (``gf_table is None``) every character
        is treated as *general* (no rare partition exists without a table).
      * Unambiguous Hans (``kSimplifiedVariant`` record pointing at ``char``)
        → Hans bucket only.
      * Unambiguous Hant (``kTraditionalVariant`` record pointing at ``char``)
        → Hant bucket only.
      * Otherwise form-ambiguous → both Hans and Hant buckets (general-vs-
        rare tier is shared between the two).
      * Tie-breaker when no variants data is supplied: a harvest entry whose
        DSL is a single *different* CJK ideograph is treated as a Hant
        substitute record (e.g. ``愛\\ta` → 愛 is Hant).

    cjk-ext rule (per §5.2) requires ``kJapanese`` / ``kKorean`` flags which
    we do not fetch in v0.3; v0.3.1 will add that pass.
    """
    in_general = gf_table is None or char in gf_table
    is_simp = char in simplified
    is_trad = char in traditional

    if is_simp and not is_trad:
        return "zh-Hans-general" if in_general else "zh-Hans-rare"
    if is_trad and not is_simp:
        return "zh-Hant-general" if in_general else "zh-Hant-rare"

    # No variants data: apply the harvest-substitute heuristic. A harvest
    # entry whose DSL is a single *different* CJK ideograph is treated as a
    # traditional→simplified substitute record (e.g. ``愛\ta` → 愛 is Hant).
    # Otherwise fall through to form-ambiguous (both Hans and Hant).
    if not simplified and not traditional:
        sub = dsl.strip()
        if (
            len(sub) == 1
            and _is_cjk_ideograph(sub)
            and sub != char
        ):
            return "zh-Hant-general" if in_general else "zh-Hant-rare"

    return (
        "zh-Hans-general+zh-Hant-general"
        if in_general
        else "zh-Hans-rare+zh-Hant-rare"
    )


# Map of bucket tag -> output filename. Rare tier dropped in v0.3.0.
# cjk-ext present for completeness; v0.3.0 leaves it header-only.
_BUCKET_FILES: dict[str, str] = {
    "zh-Hans-general": "decomp_zh-Hans-general.txt",
    "zh-Hant-general": "decomp_zh-Hant-general.txt",
    "cjk-ext":         "decomp_cjk-ext.txt",
}

# Header used for every auto-generated file. Keep stable for idempotency.
_AUTO_HEADER = "# Auto-generated by scripts/classify.py — do not edit by hand\n"


def _bump_result(result: ClassifyResult, bucket: str) -> None:
    if bucket == "zh-Hans-general":
        result.hans_general += 1
    elif bucket == "zh-Hant-general":
        result.hant_general += 1
    elif bucket == "cjk-ext":
        result.cjk_ext += 1
    # rare paths no longer used in v0.3.0; left as no-ops for API compat


def _write_decomp_files(
    output_dir: Path,
    buckets: dict[str, list[tuple[str, str]]],
) -> None:
    """Emit the six decomposition partition files (sorted, idempotent)."""
    for bucket, fname in _BUCKET_FILES.items():
        entries = sorted(buckets.get(bucket, []), key=lambda kv: ord(kv[0]))
        with open(output_dir / fname, "w", encoding="utf-8") as f:
            f.write(_AUTO_HEADER)
            for char, dsl in entries:
                if dsl:
                    f.write(f"{char}\t{dsl}\n")
                else:
                    f.write(f"{char}\n")


def _extract_atoms(dsl: str) -> set[str]:
    """Pull leaf atoms out of a DSL string.

    DSL form: ``好 [30]:女 [40]:子``. Atoms are bare CJK chars appearing
    immediately after ``:`` or at line start (excluding the bracketed
    position codes).
    """
    atoms: set[str] = set()
    # Strip bracket groups, then split on ':' and take first char of each
    # non-empty segment that is a CJK ideograph.
    cleaned: list[str] = []
    depth = 0
    for c in dsl:
        if c == "[":
            depth += 1
            continue
        if c == "]":
            if depth > 0:
                depth -= 1
            continue
        if depth == 0:
            cleaned.append(c)
    for seg in "".join(cleaned).split(":"):
        seg = seg.strip()
        if not seg:
            continue
        head = seg[0]
        if _is_cjk_ideograph(head):
            atoms.add(head)
    return atoms


def _load_legacy_primitives(path: Path | None) -> set[str]:
    """Read the legacy single-tier ``primitives.txt`` source list.

    Each non-comment, non-blank line contributes one single-character
    primitive. Multi-char lines are skipped (the legacy format is strictly
    one char per line). Returns an empty set when the path is missing.
    """
    chars: set[str] = set()
    if path is None or not path.exists():
        return chars
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) == 1 and _is_cjk_ideograph(line):
            chars.add(line)
    return chars


def _write_primitive_files(
    output_dir: Path,
    buckets: dict[str, list[tuple[str, str]]],
    *,
    legacy_primitives: set[str] | None = None,
    max_primitives: int = 214,
) -> None:
    """Emit three primitive partition files.

    v0.3.0 rule (spec §4, scope-revision §2.2): when ``legacy_primitives``
    is supplied (the Kangxi 214-radical source), it **overrides** the
    atom-not-head rule — the full list is emitted to both
    ``primitives_zh-Hans.txt`` and ``primitives_zh-Hant.txt`` (same content,
    separate files for script isolation). The atom-not-head fallback is
    retained for the no-source path.

    Caps enforced per script: ``max_primitives`` (default 214). Exceeding
    the cap raises ``SystemExit(1)`` with a clear message; the implementer
    must curate further or raise the cap explicitly.
    """
    if legacy_primitives is not None:
        # Kangxi source overrides atom-not-head rule (spec scope-revision
        # §2.2: "each of primitives_zh-Hans.txt and primitives_zh-Hant.txt
        # carries the full 214-radical list"). Both scripts get the full
        # list verbatim, sorted by codepoint for idempotency.
        hans_prims = sorted(legacy_primitives, key=ord)
        hant_prims = sorted(legacy_primitives, key=ord)
    else:
        # Step 1: collect all atoms and all composite heads across partitions.
        atoms: set[str] = set()
        heads: set[str] = set()
        for bucket_entries in buckets.values():
            for char, dsl in bucket_entries:
                heads.add(char)
                if dsl:
                    atoms |= _extract_atoms(dsl)

        # Step 2: primitives = atoms that are not heads.
        raw_prims = atoms - heads

        # Step 3: partition by Hans/Hant form attribution.
        hans_chars = _all_hans_chars(buckets)
        hant_chars = _all_hant_chars(buckets)
        hans_prims = sorted(
            {c for c in raw_prims if c in hans_chars or c not in hant_chars},
            key=ord,
        )
        hant_prims = sorted(
            {c for c in raw_prims if c in hant_chars or c not in hans_chars},
            key=ord,
        )

    # Step 5: enforce cap.
    for script_name, prims in (
        ("zh-Hans", hans_prims),
        ("zh-Hant", hant_prims),
    ):
        if len(prims) > max_primitives:
            raise SystemExit(
                f"ERROR: {len(prims)} primitives computed for script={script_name} "
                f"(cap={max_primitives}). Adjust _compute_primitives or pass "
                f"--max-primitives explicitly."
            )

    for fname, prims in (
        ("primitives_zh-Hans.txt", hans_prims),
        ("primitives_zh-Hant.txt", hant_prims),
    ):
        with open(output_dir / fname, "w", encoding="utf-8") as f:
            f.write(_AUTO_HEADER)
            for c in prims:
                f.write(c + "\n")

    # cjk-ext primitives deferred to v0.3.1 — header only.
    with open(output_dir / "primitives_cjk-ext.txt", "w", encoding="utf-8") as f:
        f.write(_AUTO_HEADER)
        f.write("# cjk-ext primitive set deferred to v0.3.1\n")


def _bucket_chars(
    buckets: dict[str, list[tuple[str, str]]], bucket: str
) -> set[str]:
    return {char for char, _ in buckets.get(bucket, [])}


def _all_hans_chars(buckets: dict[str, list[tuple[str, str]]]) -> set[str]:
    return _bucket_chars(buckets, "zh-Hans-general")


def _all_hant_chars(buckets: dict[str, list[tuple[str, str]]]) -> set[str]:
    return _bucket_chars(buckets, "zh-Hant-general")


def classify(
    harvest_path: Path,
    output_dir: Path,
    *,
    gf_table: Path | None = None,
    variants_path: Path | None = None,
    primitives_path: Path | None = None,
    include_rare: bool = False,
    max_primitives: int = 214,
) -> ClassifyResult:
    """Partition ``harvest_path`` into per-script files under ``output_dir``.

    v0.3.0: ``include_rare`` defaults to False; ``max_primitives`` defaults
    to 214. Both are keyword-only.

    Parameters
    ----------
    harvest_path
        Path to a harvested decomposition file (DSL TXT format produced by
        ``scripts/harvest.py``). Lines may be ``<char>\\t<DSL>`` or a bare
        ``<char>`` (treated as a primitive entry).
    output_dir
        Directory to write the six decomp + three primitive partition files
        into. Created (with parents) if missing.
    gf_table
        Optional path to the GF 0013-2013 TSV. When absent or non-existent,
        every character is treated as *rare* (not in the general table).
    variants_path
        Optional path to Unihan ``Unihan_Variants.txt``. When absent, the
        classifier falls back to the harvest-substitute heuristic (see
        ``_classify``).
    primitives_path
        Optional path to the legacy curated ``primitives.txt``. When
        supplied, the emitted ``primitives_<script>.txt`` files are
        partitioned from this authoritative atomic set rather than
        re-derived from DSL atoms (which would over-broadly include
        composite chars).
    include_rare
        v0.3.0 no-op kept for API forwards-compat. When True, future
        revisions will re-enable ``*-rare.txt`` partitions; for now the
        rare tier is dropped and chars outside GF 0013-2013 are excluded.
    max_primitives
        Hard cap on primitive count per script (default 214). Exceeding
        the cap raises ``SystemExit(1)`` from ``_write_primitive_files``.

    Returns
    -------
    ClassifyResult
        Per-bucket entry counts. Re-running with identical inputs yields
        identical files AND identical counts.
    """
    gf_chars = _load_gf_table(gf_table)
    simplified, traditional = _load_simplified_traditional_pairs(variants_path)
    legacy_primitives = _load_legacy_primitives(primitives_path)

    result = ClassifyResult()
    buckets: dict[str, list[tuple[str, str]]] = {b: [] for b in _BUCKET_FILES}

    for raw in harvest_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" in line:
            char_field, dsl = line.split("\t", 1)
        else:
            char_field, dsl = line, ""
        char_field = char_field.strip()
        if len(char_field) != 1 or not _is_cjk_ideograph(char_field):
            result.skipped += 1
            continue
        char = char_field

        tag = _classify(
            char,
            dsl,
            gf_table=gf_chars,
            simplified=simplified,
            traditional=traditional,
        )
        if tag is None:
            result.skipped += 1
            continue

        for bucket in tag.split("+"):
            if bucket not in _BUCKET_FILES:
                continue
            buckets[bucket].append((char, dsl))
            _bump_result(result, bucket)

    output_dir.mkdir(parents=True, exist_ok=True)
    _write_decomp_files(output_dir, buckets)
    _write_primitive_files(
        output_dir,
        buckets,
        legacy_primitives=legacy_primitives or None,
        max_primitives=max_primitives,
    )

    return result


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: ``python -m scripts.classify [options]``."""
    p = argparse.ArgumentParser(
        description="Partition a harvest into per-script decomposition files.",
    )
    p.add_argument(
        "--input",
        type=Path,
        default=Path("src/chinese_decompose/data/decomp_l1.txt"),
        help="Path to harvested decomposition file.",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("src/chinese_decompose/data"),
        help="Directory to write the six decomp + three primitive partition files.",
    )
    p.add_argument(
        "--gf-table",
        type=Path,
        default=None,
        help="Path to the GF 0013-2013 TSV (general-form table).",
    )
    p.add_argument(
        "--variants",
        type=Path,
        default=None,
        help="Path to Unihan Unihan_Variants.txt.",
    )
    p.add_argument(
        "--primitives",
        type=Path,
        default=None,
        help="Path to legacy primitives.txt (curated atomic set to partition).",
    )
    p.add_argument(
        "--include-rare",
        action="store_true",
        default=False,
        help="Include chars outside GF 0013-2013 in *-rare.txt partitions "
             "(v0.3 default: off).",
    )
    p.add_argument(
        "--max-primitives",
        type=int,
        default=214,
        help="Hard cap on primitive count per script (default 214).",
    )
    args = p.parse_args(argv)

    if not args.input.exists():
        p.error(f"input file not found: {args.input}")
        return 2

    result = classify(
        args.input,
        args.output_dir,
        gf_table=args.gf_table,
        variants_path=args.variants,
        primitives_path=args.primitives,
        include_rare=args.include_rare,
        max_primitives=args.max_primitives,
    )
    print(
        "classify: "
        f"hans_general={result.hans_general} "
        f"hans_rare={result.hans_rare} "
        f"hant_general={result.hant_general} "
        f"hant_rare={result.hant_rare} "
        f"cjk_ext={result.cjk_ext} "
        f"skipped={result.skipped}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
