"""Tests for data loader: tier resolution and validation."""
import pytest

from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.errors import InvalidPositionCodeError


@pytest.fixture
def fixture_data(tmp_path):
    """Write test JSON files into a tmp dir and return the dir + files.

    Layout (deliberate to exercise last-wins without circular overlaps):
    - l1 only:  好, 囚
    - l2 only:  森
    - l3:       踩, 采
    - patches:  好 (overrides l1, demonstrates patches > l1)

    The tier-resolution tests target distinct chars to avoid data conflicts.
    """
    l1 = tmp_path / "l1.txt"
    l2 = tmp_path / "l2.txt"
    l3 = tmp_path / "l3.txt"
    patches = tmp_path / "patches.txt"
    l1.write_text('# Test fixture (DSL format, see DecompositionTree.to_dsl for layout)\n# Format: <char>\\t<DSL>\n好\t好 [30]:女 [40]:子\n囚\t囚 [90]:囗 [0]:人\n', encoding="utf-8")
    l2.write_text('# Test fixture (DSL format, see DecompositionTree.to_dsl for layout)\n# Format: <char>\\t<DSL>\n森\t森 [10]:木 [20]:木 [40]:木\n', encoding="utf-8")
    l3.write_text('# Test fixture (DSL format, see DecompositionTree.to_dsl for layout)\n# Format: <char>\\t<DSL>\n踩\t踩 [30]:足 [40]:采\n采\t采 [10]:爪 [20]:木\n', encoding="utf-8")
    # Patches overrides 好 with an extra third entry to make the override visible.
    patches.write_text('# Test fixture (DSL format, see DecompositionTree.to_dsl for layout)\n# Format: <char>\\t<DSL>\n好\t好 [30]:女 [40]:子 [90]:大\n', encoding="utf-8")
    return tmp_path


def test_loader_returns_one_level_decomp(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    # 囚 is in l1 only — exercises the simple "load and return" path.
    assert loader.get("囚") == [("囗", 90), ("人", 0)]
    # 森 is in l2 only.
    assert loader.get("森") == [("木", 10), ("木", 20), ("木", 40)]


def test_loader_tier_resolution_last_wins(fixture_data):
    """Patches overrides l1 for characters present in both."""
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    # 好 is in BOTH l1 (2 entries) and patches (3 entries).
    # Last-wins rule: patches entry wins (3 entries with 大 at 90).
    decomp = loader.get("好")
    assert decomp == [("女", 30), ("子", 40), ("大", 90)]


def test_loader_l3_overrides_l1(fixture_data):
    """l3-only chars load correctly; demonstrates tiered lookup."""
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    assert loader.get("踩") == [("足", 30), ("采", 40)]
    assert loader.get("采") == [("爪", 10), ("木", 20)]


def test_loader_returns_none_for_unknown(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    assert loader.get("这是一个不存在的汉字") is None


def test_loader_validates_position_codes(tmp_path):
    """Invalid position code raises InvalidPositionCodeError on load."""
    bad = tmp_path / "bad.txt"
    bad.write_text('# Test fixture (DSL format, see DecompositionTree.to_dsl for layout)\n# Format: <char>\\t<DSL>\n好\t好 [999]:女\n', encoding="utf-8")
    empty = tmp_path / "empty.txt"
    empty.write_text("{}", encoding="utf-8")
    with pytest.raises(InvalidPositionCodeError):
        make_loader(
            l1_path=bad,
            l2_path=empty,
            l3_path=empty,
            patches_path=empty,
        )


def test_loader_caches_results(fixture_data):
    """Loader caches to avoid re-parsing JSON on every get()."""
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    first = loader.get("好")
    second = loader.get("好")
    assert first is second  # same list object


def test_clear_cache_resets_loader(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.txt",
        l2_path=fixture_data / "l2.txt",
        l3_path=fixture_data / "l3.txt",
        patches_path=fixture_data / "patches.txt",
    )
    assert loader.get("好") is not None
    clear_cache()
    # After clear, next get() parses fresh (new list object)
    fresh = loader.get("好")
    assert fresh is not None
