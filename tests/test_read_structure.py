"""Tests for read_structure structural-read API."""
import pytest

from chinese_decompose import decompose, read_structure
from chinese_decompose.api import DecompositionTree
from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives


@pytest.fixture
def fixture_loader(tmp_path):
    """Loader populated with hand-curated test entries (same fixture as decompose)."""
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


def test_read_structure_returns_list_per_char(fixture_loader):
    """One DecompositionTree per input character."""
    trees = read_structure("踩好", loader=fixture_loader)
    assert isinstance(trees, list)
    assert len(trees) == 2
    assert all(isinstance(t, DecompositionTree) for t in trees)


def test_read_structure_node_positions_attached(fixture_loader):
    """Each node carries its 2-digit position code (the structural identifier)."""
    trees = read_structure("踩", loader=fixture_loader)
    tree = trees[0]
    # Root 踩 has no assigned position (None).
    assert tree.position is None
    # 足 at 30, 采 at 40 — children of root.
    assert tree.children[0].char == "足"
    assert tree.children[0].position == 30
    assert tree.children[1].char == "采"
    assert tree.children[1].position == 40
    # Grandchildren of 采 — 爪 at 60, 木 at 80 (composed).
    grandchildren = tree.children[1].children
    assert grandchildren[0].char == "爪"
    assert grandchildren[0].position == 60
    assert grandchildren[1].char == "木"
    assert grandchildren[1].position == 80


def test_read_structure_atoms_and_positions(fixture_loader):
    """atoms and positions properties return flat DFS leaf lists."""
    trees = read_structure("踩", loader=fixture_loader)
    assert trees[0].atoms == ("足", "爪", "木")
    assert trees[0].positions == (30, 60, 80)


def test_read_structure_primitive_returns_leaf(fixture_loader):
    """Primitive char returns a single-node tree (no children, leaf atom = self)."""
    trees = read_structure("木", loader=fixture_loader)
    assert len(trees) == 1
    tree = trees[0]
    assert tree.char == "木"
    assert tree.children == ()
    assert tree.atoms == ("木",)


def test_read_structure_surround(fixture_loader):
    """Surround envelope renders with 9X code and center 0."""
    trees = read_structure("囚", loader=fixture_loader)
    assert trees[0].char == "囚"
    assert trees[0].atoms == ("囗", "人")
    assert trees[0].positions == (90, 0)


def test_read_structure_strict_raises(fixture_loader):
    """Strict mode raises UnknownCharacterError on missing data."""
    with pytest.raises(UnknownCharacterError):
        read_structure("不存在的字", loader=fixture_loader)


def test_read_structure_non_strict_implicit_atom(fixture_loader):
    """Non-strict mode emits an implicit-atom tree `<char> [0]:<char>` for unknown chars."""
    trees = read_structure("好不踩", strict=False, loader=fixture_loader)
    assert len(trees) == 3
    # Middle tree is the implicit atom for 不
    assert trees[1].char == "不"
    assert trees[1].atoms == ("不",)
    assert trees[1].positions == (0,)


def test_read_structure_equivalent_to_decompose_as_tree(fixture_loader):
    """read_structure returns same result as decompose(text, as_tree=True)."""
    a = read_structure("踩好", loader=fixture_loader)
    b = decompose("踩好", as_tree=True, loader=fixture_loader)
    assert len(a) == len(b)
    for ta, tb in zip(a, b):
        assert ta.char == tb.char
        assert ta.positions == tb.positions
