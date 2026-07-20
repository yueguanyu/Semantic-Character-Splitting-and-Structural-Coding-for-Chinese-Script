# tests/test_primitive_ids.py
import pytest

from chinese_decompose.primitives import (
    get_primitive_id,
    get_primitive_by_id,
    list_primitives,
    list_primitives_with_ids,
)


def test_get_primitive_id_first_radical():
    assert get_primitive_id("一") == 0


def test_get_primitive_id_stroke():
    # 丨 is the 2nd Kangxi radical (1-indexed: #2), so 0-indexed: 1.
    assert get_primitive_id("丨") == 1


def test_get_primitive_id_last_radical():
    # 龠 is Kangxi #214 (1-indexed), so 0-indexed: 213.
    assert get_primitive_id("龠") == 213


def test_get_primitive_id_unknown_char_raises():
    with pytest.raises(ValueError, match="not in primitive set"):
        get_primitive_id("X")  # Latin letter, not a Kangxi radical


def test_get_primitive_id_respects_script():
    """Hans and Hant carry identical Kangxi-214 lists in v0.5; ID is the same."""
    assert get_primitive_id("木", script="zh-Hans") == get_primitive_id("木", script="zh-Hant")


def test_get_primitive_by_id_first():
    assert get_primitive_by_id(0) == "一"


def test_get_primitive_by_id_last():
    assert get_primitive_by_id(213) == "龠"


def test_get_primitive_by_id_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(214)
    with pytest.raises(ValueError, match="out of range"):
        get_primitive_by_id(-1)


def test_list_primitives_count():
    prims = list_primitives()
    assert len(prims) == 214


def test_list_primitives_first_and_last():
    prims = list_primitives()
    assert prims[0] == "一"
    assert prims[-1] == "龠"


def test_list_primitives_with_ids_count():
    pairs = list_primitives_with_ids()
    assert len(pairs) == 214
    assert pairs[0] == (0, "一")
    assert pairs[-1] == (213, "龠")


def test_id_round_trip():
    """Every primitive's ID maps back to itself."""
    pairs = list_primitives_with_ids()
    for i, char in pairs:
        assert get_primitive_by_id(i) == char
        assert get_primitive_id(char) == i
