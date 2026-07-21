"""v0.5.1: chars outside GF 0013-2013 are treated as implicit atoms.

The DSL output for an implicit atom is `<char> [0]:<char>` (a self-loop
at position 0). This distinguishes implicit atoms from true primitives,
which output bare `<char>` (no brackets).

The previous strict-raise and `?`-marker behaviors were retired in v0.5.1
when the user clarified that "no decomp data" should mean "treat as atom",
not "raise".
"""
from chinese_decompose import decompose, read_structure


def test_implicit_atom_for_char_outside_gf():
    """龘 is outside GF 0013-2013; renders as implicit atom `<char> [0]:<char>`."""
    assert decompose("龘") == "龘 [0]:龘"


def test_implicit_atom_strict_false():
    """Non-strict mode now also treats unknown chars as implicit atoms."""
    assert decompose("龘", strict=False) == "龘 [0]:龘"


def test_read_structure_implicit_atom():
    """read_structure preserves the implicit-atom node for unknown chars
    (uses strict=False so the unknown char renders as a self-loop instead
    of raising)."""
    trees = read_structure("龘", strict=False)
    assert len(trees) == 1
    tree = trees[0]
    assert tree.char == "龘"
    assert tree.atoms == ("龘",)
    assert tree.positions == (0,)


def test_gf_char_still_resolves():
    """好 IS in GF 0013-2013; resolves normally via decomp data."""
    out = decompose("好")
    assert out == "好 [30]:女 [40]:子"