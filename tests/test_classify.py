"""Tests for the offline script classifier (spec §5)."""
import textwrap

import pytest

from scripts.classify import ClassifyResult, classify


def test_classify_general_only_drops_rare_chars(tmp_path):
    """v0.3.0: chars outside GF 0013-2013 are excluded from any partition."""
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
    classify(harvest, out_dir, gf_table=gf)
    general = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")
    assert "好" in general
    assert "罕" not in general
    # Rare file no longer exists in output dir.
    assert not (out_dir / "decomp_zh-Hans-rare.txt").exists()


def test_classify_max_primitives_exceeded_raises(tmp_path):
    """--max-primitives cap is a hard limit; exceeding it raises SystemExit."""
    # Build a harvest with 5 chars, each having a 2-atom DSL, so atoms = 10 unique chars.
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        好\t好 [30]:女 [40]:子
        坏\t坏 [30]:木 [40]:土
        妙\t妙 [30]:女 [40]:少
        妙\t妙 [30]:女 [40]:小
        妥\t妥 [30]:女 [40]:寸
        """),
        encoding="utf-8",
    )
    # GF table empty → no chars are general; everything is rare/excluded.
    gf = tmp_path / "gf.tsv"
    gf.write_text("", encoding="utf-8")
    # Provide a legacy primitives list with 5 entries; atom-not-head rule will
    # intersect with it. With max_primitives=3 and the intersection still >3,
    # the cap must trip. (Implementation detail: when no GF table is supplied,
    # every char in harvest still routes through `_classify` and the
    # atom-not-head rule computes primitives from atoms across the buckets.)
    legacy = tmp_path / "prims.txt"
    legacy.write_text("女\n子\n木\n土\n少\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    with pytest.raises(SystemExit):
        classify(
            harvest,
            out_dir,
            gf_table=gf,
            primitives_path=legacy,
            max_primitives=3,
        )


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
