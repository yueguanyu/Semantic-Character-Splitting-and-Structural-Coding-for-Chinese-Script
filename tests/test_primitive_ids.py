"""Tests for primitive ID lookups (v0.6.0: file-order IDs, 214+ extras)."""
import pytest

from chinese_decompose.primitives import (
    get_primitive_id,
    get_primitive_by_id,
    list_primitives,
    list_primitives_with_ids,
)


def test_get_primitive_id_first_radical():
    """一 is the first primitive in file order → ID 0."""
    assert get_primitive_id("一") == 0


def test_get_primitive_id_stroke():
    """丨 is the 2nd primitive (1-indexed: #2) → ID 1."""
    assert get_primitive_id("丨") == 1


def test_get_primitive_id_last_radical():
    """龠 is the last Kangxi radical in file order → ID 213."""
    assert get_primitive_id("龠") == 213


def test_get_primitive_id_unknown_char_raises():
    with pytest.raises(ValueError, match="not in primitive set"):
        get_primitive_id("X")  # Latin letter, not a Kangxi radical


def test_get_primitive_id_respects_script():
    """Hans and Hant carry identical primitive sets; ID is the same."""
    assert get_primitive_id("木", script="zh-Hans") == get_primitive_id("木", script="zh-Hant")


def test_get_primitive_by_id_first():
    assert get_primitive_by_id(0) == "一"


def test_get_primitive_by_id_last():
    assert get_primitive_by_id(213) == "龠"


def test_get_primitive_by_id_out_of_range():
    """v0.6.0: cap is len(primitives) - 1 = 938 (out of [0,938])."""
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(939)  # one past the cap
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(-1)
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(1000)  # way past the cap


def test_list_primitives_count():
    prims = list_primitives()
    assert len(prims) == 939


def test_list_primitives_first_and_last():
    prims = list_primitives()
    assert prims[0] == "一"
    assert prims[213] == "龠"


def test_list_primitives_with_ids_count():
    pairs = list_primitives_with_ids()
    assert len(pairs) == 939
    assert pairs[0] == (0, "一")
    assert pairs[213] == (213, "龠")


def test_id_round_trip():
    """Every primitive's ID maps back to itself."""
    pairs = list_primitives_with_ids()
    for i, char in pairs:
        assert get_primitive_by_id(i) == char
        assert get_primitive_id(char) == i
