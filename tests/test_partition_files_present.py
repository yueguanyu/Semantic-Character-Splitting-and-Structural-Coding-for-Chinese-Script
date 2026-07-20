"""Verify partition file presence and absence of rare + cjk-ext tiers."""
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"


def test_hans_general_exists():
    assert (DATA / "decomp_zh-Hans-general.txt").exists()


def test_hant_general_exists():
    assert (DATA / "decomp_zh-Hant-general.txt").exists()


def test_primitives_hans_exists():
    assert (DATA / "primitives_zh-Hans.txt").exists()


def test_primitives_hant_exists():
    assert (DATA / "primitives_zh-Hant.txt").exists()


def test_rare_files_absent():
    """v0.3.0: rare tier is removed from disk."""
    assert not (DATA / "decomp_zh-Hans-rare.txt").exists()
    assert not (DATA / "decomp_zh-Hant-rare.txt").exists()


def test_cjk_ext_files_absent():
    """v0.3.x: cjk-ext (Japan/Korea) tier removed."""
    assert not (DATA / "decomp_cjk-ext.txt").exists()
    assert not (DATA / "primitives_cjk-ext.txt").exists()
