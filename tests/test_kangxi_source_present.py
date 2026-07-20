# tests/test_kangxi_source_present.py
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources"
SOURCE = DATA / "kangxi-radicals.tsv"


def test_source_exists():
    assert SOURCE.exists()


def test_source_has_exactly_214_chars():
    text = SOURCE.read_text(encoding="utf-8")
    chars = [c for c in text if not c.isspace()]
    assert len(chars) == 214, f"expected 214 Kangxi radicals, got {len(chars)}"


def test_source_is_modern_forms():
    """Source contains modern-form chars (CJK Unified), not U+2F00–U+2FDF."""
    text = SOURCE.read_text(encoding="utf-8")
    for c in text:
        if c.isspace():
            continue
        cp = ord(c)
        # Reject Unicode Kangxi Radicals block (U+2F00–U+2FDF).
        assert not (0x2F00 <= cp <= 0x2FDF), f"Kangxi block char found: U+{cp:04X}"
        # Accept CJK Unified / Extensions.
        assert (
            0x3400 <= cp <= 0x4DBF
            or 0x4E00 <= cp <= 0x9FFF
            or 0x20000 <= cp <= 0x2FFFF
        ), f"non-CJK char: U+{cp:04X}"


def test_source_known_radicals_present():
    text = SOURCE.read_text(encoding="utf-8")
    for rad in ("一", "人", "口", "心", "手", "水", "火", "木", "言"):
        assert rad in text, f"missing radical: {rad!r}"
