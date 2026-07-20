"""v0.3.0: chars outside GF 0013-2013 must raise UnknownCharacterError."""
import pytest

from chinese_decompose import decompose, read_structure
from chinese_decompose.errors import UnknownCharacterError


def test_strict_raises_for_char_outside_gf():
    """龘 is not in GF 0013-2013; strict mode raises."""
    with pytest.raises(UnknownCharacterError):
        decompose("龘")


def test_non_strict_emits_marker_for_char_outside_gf():
    """龘 is outside GF 0013-2013; non-strict mode emits ?[?]:?."""
    out = decompose("龘", strict=False)
    assert "?" in out


def test_read_structure_raises_for_char_outside_gf():
    with pytest.raises(UnknownCharacterError):
        read_structure("龘")


def test_gf_char_still_resolves():
    """好 IS in GF 0013-2013; resolves normally."""
    out = decompose("好")
    assert out == "好 [30]:女 [40]:子"
