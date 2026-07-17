"""Tests for per-script Loader singleton (Task 2)."""
import pytest

from chinese_decompose.loader import Loader, make_loader, clear_cache


@pytest.fixture
def fixture_loader(tmp_path):
    """Two-script fixture: write per-script decomp files."""
    base = tmp_path
    files = {
        "decomp_zh-Hans-general.txt": "好\t好 [30]:女 [40]:子\n木\t木\n",
        "decomp_zh-Hant-general.txt": "好\t好 [30]:女 [40]:子\n木\t木\n",
        "decomp_patches.txt": "冇\t冇\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")
    clear_cache()
    yield base
    clear_cache()


def test_loader_hans_distinct_from_hant(fixture_loader):
    """Different script loaders may carry different data."""
    base = fixture_loader
    hans = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    hant = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    assert hans.script == "zh-Hans"
    assert hant.script == "zh-Hant"
    assert hans.get("好") is not None
    assert hant.get("好") is not None


def test_loader_unknown_char_returns_none(fixture_loader):
    base = fixture_loader
    loader = make_loader(
        script="zh-Hans",
        patches_path=base / "decomp_patches.txt",
    )
    assert loader.get("不存在的罕字") is None


def test_make_loader_default_is_hans(fixture_loader, monkeypatch):
    base = fixture_loader
    monkeypatch.setenv("CHINESE_DECOMPOSE_PRIMITIVES", "木,火,水,人,女,子")
    loader = make_loader(patches_path=base / "decomp_patches.txt")
    assert loader.script == "zh-Hans"


def test_make_loader_invalid_script_raises(fixture_loader):
    with pytest.raises(ValueError, match="script"):
        make_loader(script="zh-foo")


def test_clear_cache_resets_all_scripts(fixture_loader):
    base = fixture_loader
    h1 = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    t1 = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    clear_cache()
    h2 = make_loader(script="zh-Hans", patches_path=base / "decomp_patches.txt")
    t2 = make_loader(script="zh-Hant", patches_path=base / "decomp_patches.txt")
    assert h1 is not h2
    assert t1 is not t2
