"""CLI entry point: python -m chinese_decompose."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from chinese_decompose import __version__
from chinese_decompose.api import decompose
from chinese_decompose.errors import ChineseDecomposeError, UnknownCharacterError
from chinese_decompose.loader import make_loader


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chinese_decompose",
        description="Decompose 汉字 (Chinese characters) into atomic primitives with spatial positions.",
    )
    parser.add_argument(
        "chars",
        nargs="*",
        help="One or more 汉字 (Chinese characters) to decompose. If empty, read from stdin.",
    )
    parser.add_argument(
        "--format",
        choices=["dsl", "json", "tree"],
        default="json",
        help="Output format (default: json).",
    )
    parser.add_argument(
        "--no-strict",
        action="store_true",
        help="Emit ? markers for unknown characters instead of raising.",
    )
    parser.add_argument(
        "--script",
        choices=["zh-Hans", "zh-Hant"],
        default="zh-Hans",
        help="Script region for the data partition (default: zh-Hans).",
    )
    parser.add_argument(
        "--primitives",
        type=Path,
        help="Path to a JSON file overriding the primitive set.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run a self-test reporting tier coverage.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"chinese_decompose {__version__}",
    )
    return parser


def _read_stdin() -> str:
    return sys.stdin.read().strip()


def _format_dsl(text: str, strict: bool, script: str) -> str:
    return decompose(text, strict=strict, script=script)


def _format_json(text: str, strict: bool, script: str) -> str:
    trees = decompose(text, as_tree=True, strict=strict, script=script)
    out = []
    for tree in trees:
        out.append({
            "char": tree.char,
            "atoms": list(tree.atoms),
            "positions": list(tree.positions),
            "dsl": tree.to_dsl(),
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


def _format_tree(text: str, strict: bool, script: str) -> str:
    trees = decompose(text, as_tree=True, strict=strict, script=script)
    return "\n".join(repr(t) for t in trees)


def _self_test(script: str) -> str:
    loader = make_loader(script=script)
    total = len(loader)
    return (
        f"chinese_decompose self-test\n"
        f"  version: {__version__}\n"
        f"  script: {script}\n"
        f"  characters indexed: {total}\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.primitives is not None:
        data = json.loads(args.primitives.read_text(encoding="utf-8"))
        from chinese_decompose.primitives import set_primitives
        if isinstance(data, list):
            set_primitives(data)
        elif isinstance(data, dict) and "primitives" in data:
            set_primitives(data["primitives"])

    if args.self_test:
        sys.stdout.write(_self_test(args.script))
        return 0

    text = "".join(args.chars) if args.chars else _read_stdin()
    if not text:
        parser.print_help()
        return 1

    strict = not args.no_strict
    try:
        if args.format == "dsl":
            output = _format_dsl(text, strict, args.script)
        elif args.format == "json":
            output = _format_json(text, strict, args.script)
        elif args.format == "tree":
            output = _format_tree(text, strict, args.script)
        else:
            output = ""
    except UnknownCharacterError as e:
        sys.stderr.write(f"Error: UnknownCharacterError: {e}\n")
        return 2
    except ChineseDecomposeError as e:
        sys.stderr.write(f"Error: {type(e).__name__}: {e}\n")
        return 1

    sys.stdout.write(output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
