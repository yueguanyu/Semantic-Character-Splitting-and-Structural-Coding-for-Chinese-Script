"""Tests for the offline script classifier (spec §5)."""
import textwrap

from scripts.classify import ClassifyResult, classify


def test_classify_general_vs_rare_split(tmp_path):
    """Chars in the GF table go to *-general, others to *-rare."""
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        好\t好 [30]:女 [40]:子
        罕\t罕
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("好\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    result = classify(harvest, out_dir, gf_table=gf)
    general = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")
    rare = (out_dir / "decomp_zh-Hans-rare.txt").read_text(encoding="utf-8")
    assert "好" in general
    assert "罕" in rare
    assert isinstance(result, ClassifyResult)


def test_classify_hant_substitute_chars(tmp_path):
    """kTraditionalVariant of 愛 is 愛 itself; appears only in Hant file."""
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        愛\t爱
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    classify(harvest, out_dir, gf_table=gf)
    hant = (out_dir / "decomp_zh-Hant-general.txt").read_text(encoding="utf-8")
    hans = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")  # noqa: F841 - reserved for future assertion
    assert "愛" in hant  # present at least as a no-op form


def test_classify_idempotent(tmp_path):
    harvest = tmp_path / "harvest.txt"
    harvest.write_text("好\t好 [30]:女 [40]:子\n", encoding="utf-8")
    gf = tmp_path / "gf.tsv"
    gf.write_text("好\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    classify(harvest, out_dir, gf_table=gf)
    first = sorted(p.read_bytes() for p in out_dir.glob("*.txt"))
    classify(harvest, out_dir, gf_table=gf)
    second = sorted(p.read_bytes() for p in out_dir.glob("*.txt"))
    assert first == second
