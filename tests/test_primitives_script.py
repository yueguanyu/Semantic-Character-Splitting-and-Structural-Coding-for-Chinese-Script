"""Tests for per-script primitive-set override (Task 3)."""
import pytest
from chinese_decompose.primitives import (
    set_primitives, reset_primitives, get_primitives, is_primitive,
)


def test_set_primitives_per_script_isolation():
    set_primitives(["木", "人"], script="zh-Hans")
    set_primitives(["金", "口"], script="zh-Hant")
    try:
        assert is_primitive("木", script="zh-Hans")
        assert not is_primitive("木", script="zh-Hant")
        assert is_primitive("金", script="zh-Hant")
        assert not is_primitive("金", script="zh-Hans")
        # Other script untouched.
        assert not is_primitive("口", script="zh-Hans")
        assert is_primitive("口", script="zh-Hant")
    finally:
        reset_primitives(script="zh-Hans")
        reset_primitives(script="zh-Hant")


def test_reset_one_script_keeps_other():
    set_primitives(["A"], script="zh-Hans")
    set_primitives(["B"], script="zh-Hant")
    try:
        reset_primitives(script="zh-Hans")
        assert is_primitive("B", script="zh-Hant")
    finally:
        reset_primitives(script="zh-Hant")


def test_get_primitives_default_is_hans():
    assert get_primitives() == get_primitives(script="zh-Hans")


def test_is_primitive_bad_script_raises_value_error():
    with pytest.raises(ValueError, match="script"):
        is_primitive("木", script="zh-foo")
