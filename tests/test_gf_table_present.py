import pathlib


def test_gf_table_source_file_exists():
    p = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources" / "gf0013-2013.tsv"
    assert p.exists(), f"GF source missing: {p}"


def test_gf_table_has_expected_size():
    p = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources" / "gf0013-2013.tsv"
    text = p.read_text(encoding="utf-8")
    chars = [c for c in text if not c.isspace()]
    # Allow a small margin (8,100–8,200).
    assert 8100 <= len(chars) <= 8200, f"expected ~8105 chars, got {len(chars)}"
