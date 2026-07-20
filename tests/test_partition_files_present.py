import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"


def test_hans_general_exists():
    assert (DATA / "decomp_zh-Hans-general.txt").exists()


def test_hant_general_exists():
    assert (DATA / "decomp_zh-Hant-general.txt").exists()


def test_hans_rare_exists():
    assert (DATA / "decomp_zh-Hans-rare.txt").exists()


def test_hant_rare_exists():
    assert (DATA / "decomp_zh-Hant-rare.txt").exists()


def test_cjk_ext_exists():
    assert (DATA / "decomp_cjk-ext.txt").exists()


def test_primitives_hans_exists():
    assert (DATA / "primitives_zh-Hans.txt").exists()


def test_primitives_hant_exists():
    assert (DATA / "primitives_zh-Hant.txt").exists()


def test_primitives_cjk_ext_exists():
    assert (DATA / "primitives_cjk-ext.txt").exists()


def test_legacy_files_renamed():
    """v0.3 keeps legacy files as .legacy siblings; originals deleted."""
    assert not (DATA / "decomp_l1.txt").exists()
    assert (DATA / "decomp_l1.txt.legacy").exists()
    assert not (DATA / "primitives.txt").exists()
    assert (DATA / "primitives.txt.legacy").exists()
