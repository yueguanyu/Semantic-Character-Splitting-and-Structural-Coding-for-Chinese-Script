"""Tests for DSL serializer and parser."""
import pytest

from chinese_decompose.api import DecompositionTree
from chinese_decompose.dsl import parse_dsl, serialize_many, serialize_tree
from chinese_decompose.errors import MalformedDSLParseError


def make_two_cell():
    left = DecompositionTree(char="女", children=(), position=30)
    right = DecompositionTree(char="子", children=(), position=40)
    return DecompositionTree(char="好", children=(left, right))


def test_serialize_primitive():
    """Primitive serializes to just the char."""
    tree = DecompositionTree(char="木", children=())
    assert serialize_tree(tree) == "木"


def test_serialize_two_cell():
    """好 → 好 [30]:女 [40]:子."""
    assert serialize_tree(make_two_cell()) == "好 [30]:女 [40]:子"


def test_serialize_nested():
    """Nested tree (踩 example from spec)."""
    足 = DecompositionTree(char="足", children=(), position=30)
    爪 = DecompositionTree(char="爪", children=(), position=60)
    木 = DecompositionTree(char="木", children=(), position=80)
    采 = DecompositionTree(char="采", children=(爪, 木), position=40)
    tree = DecompositionTree(char="踩", children=(足, 采))
    assert serialize_tree(tree) == "踩 [30]:足 [60]:爪 [80]:木"


def test_serialize_surround():
    """囚 (surround) serializes with full surround code 90 and center 0."""
    囗 = DecompositionTree(char="囗", children=(), position=90)
    人 = DecompositionTree(char="人", children=(), position=0)
    tree = DecompositionTree(char="囚", children=(囗, 人))
    assert serialize_tree(tree) == "囚 [90]:囗 [0]:人"


def test_serialize_multiple_trees_joined():
    """Multi-char input joins trees with |."""
    trees = [make_two_cell(), make_two_cell()]
    result = serialize_many(trees)
    assert "|" in result
    parts = result.split("|")
    assert len(parts) == 2


def test_parse_primitive_string():
    tree = parse_dsl("木")
    assert tree.char == "木"
    assert tree.children == ()


def test_parse_two_cell():
    tree = parse_dsl("好 [30]:女 [40]:子")
    assert tree.char == "好"
    assert tree.atoms == ("女", "子")


def test_parse_nested():
    tree = parse_dsl("踩 [30]:足 [60]:爪 [80]:木")
    assert tree.char == "踩"
    assert sorted(tree.atoms) == sorted(["足", "爪", "木"])


def test_parse_multi_char():
    """Multi-char input via parse_dsl_multi."""
    from chinese_decompose.dsl import parse_dsl_multi
    trees = parse_dsl_multi("好 [30]:女 [40]:子|踩 [30]:足 [60]:爪 [80]:木")
    assert len(trees) == 2
    assert trees[0].char == "好"
    assert trees[1].char == "踩"


def test_parse_malformed_raises():
    with pytest.raises(MalformedDSLParseError):
        parse_dsl("好 [99]:女 [abc]:子")  # 'abc' not a valid integer
    with pytest.raises(MalformedDSLParseError):
        parse_dsl("好 [30]女 [40]子")  # missing colons
    with pytest.raises(MalformedDSLParseError):
        parse_dsl("")  # empty input


def test_round_trip_simple():
    """Tree → DSL → Tree preserves atoms and chars."""
    original = make_two_cell()
    dsl_str = serialize_tree(original)
    parsed = parse_dsl(dsl_str)
    assert parsed.char == original.char
    assert sorted(parsed.atoms) == sorted(original.atoms)


def test_round_trip_nested():
    original = DecompositionTree(
        char="踩",
        children=(
            DecompositionTree(char="足", children=(), position=30),
            DecompositionTree(
                char="采",
                children=(
                    DecompositionTree(char="爪", children=(), position=60),
                    DecompositionTree(char="木", children=(), position=80),
                ),
                position=40,
            ),
        ),
    )
    dsl_str = serialize_tree(original)
    parsed = parse_dsl(dsl_str)
    assert parsed.char == original.char
    assert sorted(parsed.atoms) == sorted(original.atoms)
