"""Offline data pipeline (spec §9.2).

Reads from a configurable source (Unihan, wikimedia, or sample fixtures),
normalizes to data format, emits JSON files. Run manually to refresh data.

Usage:
    python -m scripts.harvest --output ../src/chinese_decompose/data/decomp_l3.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def emit_tier1(unihan_path: Path | None, output_path: Path) -> int:
    """Emit Tier 1 from Unihan (or empty if no source)."""
    if unihan_path is None or not unihan_path.exists():
        output_path.write_text(
            json.dumps({"_meta": {"tier": 1, "source": "harvest-dry-run"}}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return 0
    raise NotImplementedError("Real Unihan parsing deferred to v0.2")


def emit_tier3_wikimedia(output_path: Path) -> int:
    """Emit Tier 3 from wikimedia harvest (or sample)."""
    output_path.write_text(
        json.dumps({"_meta": {"tier": 3, "source": "harvest-sample"}}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harvest CJK decomposition data.")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON path.")
    parser.add_argument("--tier", choices=["l1", "l3"], default="l3", help="Which tier to harvest.")
    parser.add_argument("--unihan", type=Path, help="Path to Unihan source (for tier 1).")
    args = parser.parse_args(argv)

    if args.tier == "l1":
        return emit_tier1(args.unihan, args.output)
    elif args.tier == "l3":
        return emit_tier3_wikimedia(args.output)
    return 1


if __name__ == "__main__":
    sys.exit(main())
