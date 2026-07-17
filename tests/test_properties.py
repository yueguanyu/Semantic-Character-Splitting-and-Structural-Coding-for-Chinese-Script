"""Property-based tests using Hypothesis."""
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import pytest

from chinese_decompose.api import decompose, DecompositionTree
from chinese_decompose.dsl import parse_dsl, serialize_tree
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives
from chinese_decompose.structures import VALID_POSITIONS


# Strategy: small primitives for fixtures
primitive_chars = st.sampled_from(list("木火水人女子足爪囗日月"))
tier_chars = st.sampled_from(list("好踩囚采木女子足爪囗人"))


@pytest.fixture
def fixture_loader(tmp_path):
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
        "踩\t踩 [30]:足 [40]:采\n",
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


@given(text=st.text(min_size=1, max_size=5, alphabet="好踩囚木"))
@settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow])
def test_decompose_never_crashes_on_short_input(text, fixture_loader):
    """decompose() of fixture characters always returns a string."""
    result = decompose(text, strict=False)
    assert isinstance(result, str)


@given(char=tier_chars)
@settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow])
def test_positions_always_in_valid_set(char, fixture_loader):
    """All emitted positions belong to the valid 2-digit code set."""
    trees = decompose(char, as_tree=True, strict=False)
    if not isinstance(trees, list):
        trees = [trees]
    for t in trees:
        for pos in t.positions:
            assert pos in VALID_POSITIONS


@given(char=tier_chars)
@settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow])
def test_round_trip_preserves_atoms(char, fixture_loader):
    """Tree → DSL → Tree → atoms list is identical."""
    original_trees = decompose(char, as_tree=True, strict=False)
    if not isinstance(original_trees, list):
        original_trees = [original_trees]
    dsl = "|".join(t.to_dsl() for t in original_trees)
    parts = dsl.split("|")
    for original_tree, dsl_str in zip(original_trees, parts):
        parsed = parse_dsl(dsl_str)
        assert sorted(parsed.atoms) == sorted(original_tree.atoms)
