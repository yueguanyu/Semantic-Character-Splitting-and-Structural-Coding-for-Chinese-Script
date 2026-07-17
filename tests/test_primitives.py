"""Tests for primitive-set lookup and override API."""
from pathlib import Path

import pytest

from chinese_decompose import primitives as prim_mod
from chinese_decompose.primitives import (
    get_primitives,
    is_primitive,
    set_primitives,
)


@pytest.fixture(autouse=True)
def _restore_default_primitives():
    """Each test resets primitive override to None after running."""
    prim_mod._OVERRIDE = None  # type: ignore[attr-defined]
    yield
    prim_mod._OVERRIDE = None  # type: ignore[attr-defined]


def test_default_primitives_loaded_from_txt():
    """The bundled primitives.txt contains at least the documented examples."""
    p = get_primitives()
    assert "木" in p
    assert "火" in p
    assert "人" in p
    assert "爪" in p
    # Spot check cardinality (spec says ~250)
    assert len(p) >= 100


def test_is_primitive_true_for_known():
    assert is_primitive("木") is True
    assert is_primitive("人") is True


def test_is_primitive_false_for_composite():
    assert is_primitive("好") is False
    assert is_primitive("踩") is False


def test_set_primitives_replaces():
    set_primitives(["X", "Y", "Z"])
    p = get_primitives()
    assert p == frozenset({"X", "Y", "Z"})


def test_set_primitives_does_not_persist_across_reset():
    """set_primitives() is process-local; resetting reveals bundled default."""
    set_primitives(["X"])
    assert is_primitive("X") is True
    prim_mod._OVERRIDE = None  # type: ignore[attr-defined]
    # After clearing override, default returns
    assert is_primitive("X") is False
    assert is_primitive("木") is True


def test_default_primitives_file_is_valid_txt():
    """Sanity check: the bundled primitives.txt parses as one char per line."""
    data_path = Path(__file__).parent.parent / "src" / "chinese_decompose" / "data" / "primitives.txt"
    assert data_path.exists()
    chars: list[str] = []
    for raw in data_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        assert len(line) == 1, f"expected single-char line, got: {line!r}"
        chars.append(line)
    assert len(chars) >= 100
