"""End-to-end tests for the public decompose() function."""
import pytest

from chinese_decompose.api import (
    decompose,
    DecompositionTree,
)
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives


@pytest.fixture
def fixture_loader(tmp_path):
    """Loader populated with hand-curated test entries."""
    l1 = tmp_path / "l1.txt"
    l2 = tmp_path / "l2.txt"
    l3 = tmp_path / "l3.txt"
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
    yield make_loader(l1_path=l1, l2_path=l2, l3_path=l3, patches_path=patches)
    clear_cache()


@pytest.fixture(autouse=True)
def _primitives():
    set_primitives(["木", "火", "水", "人", "女", "子", "足", "爪", "囗"])
    yield
    reset_primitives()


def test_decompose_returns_dsl_string(fixture_loader):
    """Primary API: decompose('踩') returns the DSL string."""
    result = decompose("踩", loader=fixture_loader)
    assert result == "踩 [30]:足 [60]:爪 [80]:木"


def test_decompose_primitive(fixture_loader):
    """Primitive returns just the char (no brackets)."""
    result = decompose("木", loader=fixture_loader)
    assert result == "木"


def test_decompose_multi_char(fixture_loader):
    """Multiple chars are joined by |."""
    result = decompose("好踩", loader=fixture_loader)
    assert "|" in result
    parts = result.split("|")
    assert len(parts) == 2


def test_decompose_as_tree_returns_list(fixture_loader):
    """as_tree=True returns a list (one tree per char)."""
    trees = decompose("踩", as_tree=True, loader=fixture_loader)
    assert isinstance(trees, list)
    assert isinstance(trees[0], DecompositionTree)
    assert trees[0].char == "踩"


def test_decompose_implicit_atom(fixture_loader):
    """Unknown chars render as implicit atoms `<char> [0]:<char>` (v0.5.1)."""
    assert decompose("龘", loader=fixture_loader) == "龘 [0]:龘"


def test_decompose_implicit_atom_in_stream(fixture_loader):
    """Mixed known + unknown chars: known decompose, unknown is implicit atom."""
    result = decompose("好龘字", strict=False, loader=fixture_loader)
    assert "好 [30]:女 [40]:子" in result
    assert "龘 [0]:龘" in result


def test_decompose_surround_preserved(fixture_loader):
    """Surround characters decompose with 9X code."""
    result = decompose("囚", loader=fixture_loader)
    assert result == "囚 [90]:囗 [0]:人"
