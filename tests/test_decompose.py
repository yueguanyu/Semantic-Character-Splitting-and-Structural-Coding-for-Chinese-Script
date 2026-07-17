"""End-to-end tests for the public decompose() function."""
import json
import pytest

from chinese_decompose.api import (
    decompose,
    DecompositionTree,
)
from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives


@pytest.fixture
def fixture_loader(tmp_path):
    """Loader populated with hand-curated test entries."""
    l1 = tmp_path / "l1.json"
    l2 = tmp_path / "l2.json"
    l3 = tmp_path / "l3.json"
    patches = tmp_path / "patches.json"
    l1.write_text('{"_meta":{},"囚":[["囗",90],["人",0]]}', encoding="utf-8")
    l2.write_text("{}", encoding="utf-8")
    l3.write_text(
        '{"_meta":{},"好":[["女",30],["子",40]],'
        '"采":[["爪",10],["木",20]],'
        '"踩":[["足",30],["采",40]],'
        '"森":[["木",10],["木",20],["木",40]]}',
        encoding="utf-8",
    )
    patches.write_text("{}", encoding="utf-8")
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


def test_decompose_strict_raises_on_unknown(fixture_loader):
    """Strict mode raises UnknownCharacterError."""
    with pytest.raises(UnknownCharacterError):
        decompose("不存在的字", loader=fixture_loader)


def test_decompose_non_strict_marker(fixture_loader):
    """Non-strict mode returns ? marker for unknown chars."""
    result = decompose("好不存的字踩", strict=False, loader=fixture_loader)
    # The marker emits `?[?]:?` for unknown chars
    assert "?" in result


def test_decompose_surround_preserved(fixture_loader):
    """Surround characters decompose with 9X code."""
    result = decompose("囚", loader=fixture_loader)
    assert result == "囚 [90]:囗 [0]:人"
