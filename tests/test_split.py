"""Tests for recursive split walker."""
import pytest

from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives
from chinese_decompose.split import split_one


# Test fixtures: small decomposition dictionaries
@pytest.fixture
def loader(tmp_path):
    """Loader with hand-curated entries exercising common patterns."""
    l1 = tmp_path / "l1.txt"
    l3 = tmp_path / "l3.txt"
    l2 = tmp_path / "l2.txt"
    patches = tmp_path / "patches.txt"

    l1.write_text(
        "# Test fixture (DSL format)\n# Format: <char>\\t<DSL>\n"
        "囚\t囚 [90]:囗 [0]:人\n",
        encoding="utf-8",
    )
    l2.write_text("# empty\n", encoding="utf-8")
    l3.write_text(
        "# Test fixture (DSL format)\n# Format: <char>\\t<DSL>\n"
        "好\t好 [30]:女 [40]:子\n"
        "采\t采 [10]:爪 [20]:木\n"
        "踩\t踩 [30]:足 [40]:采\n"
        "森\t森 [10]:木 [20]:木 [40]:木\n",
        encoding="utf-8",
    )
    patches.write_text("# empty\n", encoding="utf-8")
    yield make_loader(
        l1_path=l1, l2_path=l2, l3_path=l3, patches_path=patches
    )
    clear_cache()


@pytest.fixture(autouse=True)
def _restore_primitives():
    set_primitives(["木", "火", "水", "人", "女", "子", "足", "爪", "囗"])
    yield
    reset_primitives()


def test_split_primitive_returns_self(loader):
    """A primitive returns just itself with no position (special terminator)."""
    result = split_one("木", loader)
    assert result == []  # empty means primitive, no further decomposition


def test_split_simple_two_cell(loader):
    """好 → 女 at 30, 子 at 40."""
    result = split_one("好", loader)
    assert result == [("女", 30), ("子", 40)]


def test_split_with_composition(loader):
    """踩 → 足 at 30, 采 recursed → (40⊙10=60, 40⊙20=80) for its children."""
    result = split_one("踩", loader)
    assert result == [("足", 30), ("爪", 60), ("木", 80)]


def test_split_three_vertical(loader):
    """森 → 3 木 cells: top, bottom, right (each primitive)."""
    result = split_one("森", loader)
    # 木 at 10, 20, 40 — three cells with primitive children
    # Children's position is the parent's position (composed with 0 = child's local position)
    # Actually each 木 IS a primitive, so its local position is just its declared position
    assert result == [("木", 10), ("木", 20), ("木", 40)]


def test_split_surround_transparency(loader):
    """囚 → 囗 at 90, 人 at 0 (surround transparency rule)."""
    result = split_one("囚", loader)
    assert result == [("囗", 90), ("人", 0)]


def test_split_unknown_returns_implicit_atom(loader):
    """Unknown character returns implicit-atom signal `[(char, 0)]` (v0.5.1)."""
    result = split_one("不存在的字", loader)
    assert result == [("不存在的字", 0)]
