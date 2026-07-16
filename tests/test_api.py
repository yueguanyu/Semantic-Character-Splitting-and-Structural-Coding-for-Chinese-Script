"""Tests for DecompositionTree value object."""
import pytest

from chinese_decompose.api import DecompositionTree


def test_tree_primitive_construction():
    """A primitive tree has empty positions/atoms-of-its-children."""
    tree = DecompositionTree(char="木", children=())
    assert tree.char == "木"
    # No position assigned, so positions is empty.
    assert tree.positions == ()
    # Primitive contributes itself to atoms.
    assert tree.atoms == ("木",)
    assert tree.children == ()


def test_tree_two_cell_construction():
    """A two-cell tree (e.g. 好) has 2 atoms and corresponding positions."""
    left = DecompositionTree(char="女", children=())
    right = DecompositionTree(char="子", children=())
    tree = DecompositionTree(char="好", children=(left, right))
    assert tree.atoms == ("女", "子")


def test_tree_nested_construction():
    """踩 nested: 足 + 采 where 采 has internal 爪+木."""
    足 = DecompositionTree(char="足", children=())
    爪 = DecompositionTree(char="爪", children=())
    木 = DecompositionTree(char="木", children=())
    采 = DecompositionTree(char="采", children=(爪, 木))
    tree = DecompositionTree(char="踩", children=(足, 采))
    # All leaves
    assert sorted(tree.atoms) == sorted(["足", "爪", "木"])


def test_tree_is_frozen():
    """DecompositionTree is immutable."""
    tree = DecompositionTree(char="木", children=())
    with pytest.raises((AttributeError, Exception)):
        tree.char = "X"  # type: ignore[misc]


def test_tree_to_dsl_primitive():
    """Primitive serializes to just the char (no brackets)."""
    tree = DecompositionTree(char="木", children=())
    assert tree.to_dsl() == "木"


def test_tree_to_dsl_simple_two_cell():
    """好 → 好[30]:女[40]:子."""
    left = DecompositionTree(char="女", children=(), position=30)
    right = DecompositionTree(char="子", children=(), position=40)
    tree = DecompositionTree(char="好", children=(left, right))
    assert tree.to_dsl() == "好 [30]:女 [40]:子"


def test_tree_to_dsl_with_composed_positions():
    """Tree receives children with pre-computed final positions."""
    足 = DecompositionTree(char="足", children=(), position=30)
    爪 = DecompositionTree(char="爪", children=(), position=60)
    木 = DecompositionTree(char="木", children=(), position=80)
    tree = DecompositionTree(
        char="踩",
        children=(足, DecompositionTree(char="采", children=(爪, 木), position=40)),
    )
    assert tree.to_dsl() == "踩 [30]:足 [60]:爪 [80]:木"
