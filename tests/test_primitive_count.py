"""v0.3.0: primitives_*.txt files must each have ≤ 214 entries."""
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"

MAX_PRIMITIVES = 214


def _count_non_comment_lines(path: pathlib.Path) -> int:
    n = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            n += 1
    return n


def test_primitives_hans_count_under_cap():
    n = _count_non_comment_lines(DATA / "primitives_zh-Hans.txt")
    assert n <= MAX_PRIMITIVES, f"primitives_zh-Hans.txt has {n} entries (cap {MAX_PRIMITIVES})"


def test_primitives_hant_count_under_cap():
    n = _count_non_comment_lines(DATA / "primitives_zh-Hant.txt")
    assert n <= MAX_PRIMITIVES, f"primitives_zh-Hant.txt has {n} entries (cap {MAX_PRIMITIVES})"


def test_primitives_cjk_ext_count_under_cap():
    """cjk-ext is header-only in v0.3.0; ≤ cap trivially."""
    n = _count_non_comment_lines(DATA / "primitives_cjk-ext.txt")
    assert n <= MAX_PRIMITIVES
