import pytest
from chinese_decompose.script import VALID_SCRIPTS, DEFAULT_SCRIPT, normalize_script


def test_valid_scripts_value():
    assert VALID_SCRIPTS == frozenset({"zh-Hans", "zh-Hant", "cjk-ext"})


def test_default_script_is_hans():
    assert DEFAULT_SCRIPT == "zh-Hans"


def test_normalize_none_returns_default():
    assert normalize_script(None) == "zh-Hans"


def test_normalize_passes_known_script():
    assert normalize_script("zh-Hant") == "zh-Hant"


def test_normalize_unknown_raises_value_error():
    with pytest.raises(ValueError, match="script"):
        normalize_script("zh-foo")
