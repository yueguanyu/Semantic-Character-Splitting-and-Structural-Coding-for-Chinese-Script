"""Tests for compose(parent, child) ⊙ operator."""
import pytest

from chinese_decompose.structures import (
    compose,
    P_CENTER, P_TOP, P_BOTTOM, P_LEFT, P_RIGHT,
    P_TOP_LEFT, P_TOP_RIGHT, P_BOTTOM_LEFT, P_BOTTOM_RIGHT,
    P_STRIP_VERT_RIGHT, P_STRIP_VERT_LEFT,
    P_STRIP_HORIZ_RIGHT, P_STRIP_HORIZ_LEFT,
    P_SURROUND_FULL, P_SURROUND_ABOVE, P_SURROUND_LL,
)


def test_center_passthrough():
    """Center as parent passes child through unchanged."""
    assert compose(P_CENTER, P_CENTER) == P_CENTER
    assert compose(P_CENTER, P_TOP) == P_TOP
    assert compose(P_CENTER, P_LEFT) == P_LEFT
    assert compose(P_CENTER, P_TOP_RIGHT) == P_TOP_RIGHT


def test_top_zone_splits_into_corners():
    """Top parent × left/right child produces corners."""
    assert compose(P_TOP, P_LEFT) == P_TOP_LEFT
    assert compose(P_TOP, P_RIGHT) == P_TOP_RIGHT


def test_right_zone_splits_into_corners():
    """Right parent × top/bottom child produces corners."""
    assert compose(P_RIGHT, P_TOP) == P_TOP_RIGHT
    assert compose(P_RIGHT, P_BOTTOM) == P_BOTTOM_RIGHT


def test_cardinal_collapse():
    """Same-axis orthogonals collapse to parent cardinal.

    Opposite-direction pairs (top×bottom, bottom×top, left×right, right×left)
    are NOT collapses — they are geometrically invalid and tested separately
    in test_invalid_combinations_raise below.
    """
    assert compose(P_LEFT, P_LEFT) == P_LEFT
    assert compose(P_LEFT, P_RIGHT) == P_LEFT    # orthogonal collapse to left
    assert compose(P_RIGHT, P_LEFT) == P_RIGHT   # orthogonal collapse to right
    assert compose(P_TOP, P_LEFT) == P_TOP_LEFT
    assert compose(P_TOP, P_RIGHT) == P_TOP_RIGHT
    assert compose(P_BOTTOM, P_LEFT) == P_BOTTOM_LEFT
    assert compose(P_BOTTOM, P_RIGHT) == P_BOTTOM_RIGHT


def test_invariant_for_same_position():
    """Any position composed with itself or same-zone corner is itself."""
    assert compose(P_LEFT, P_LEFT) == P_LEFT
    assert compose(P_TOP_LEFT, P_LEFT) == P_TOP_LEFT
    assert compose(P_TOP_LEFT, P_TOP) == P_TOP_LEFT


def test_invalid_combinations_passthrough():
    """v0.6.0: arbitrary position codes passthrough. compose(p, c) returns c.

    The strict 9-grid CompositionError path was retired when VALID_POSITIONS
    was widened to all 0-99. Callers that want strict geometric composition
    should consult the COMPOSE_TABLE directly; compose() now treats all
    positions as user-defined.
    """
    # Top parent with bottom child: child position wins.
    assert compose(P_TOP, P_BOTTOM) == P_BOTTOM
    assert compose(P_BOTTOM, P_TOP) == P_TOP
    # Surround × surround
    assert compose(P_SURROUND_FULL, P_SURROUND_ABOVE) == P_SURROUND_ABOVE


def test_surround_passthrough():
    """Surround parent passes child through (transparency rule from spec §2.2)."""
    assert compose(P_SURROUND_FULL, P_CENTER) == P_CENTER
    assert compose(P_SURROUND_FULL, P_TOP) == P_TOP
    assert compose(P_SURROUND_FULL, P_LEFT) == P_LEFT


def test_horizontal_layout_compose_yields_corner_for_top_right():
    """Worked example from spec §2.3: right(40) ⊙ top(10) = top-right(60)."""
    assert compose(P_RIGHT, P_TOP) == P_TOP_RIGHT
    assert compose(P_RIGHT, P_BOTTOM) == P_BOTTOM_RIGHT


@pytest.mark.parametrize("parent,child,expected", [
    (10, 30, 50),  # top × left = top-left
    (10, 40, 60),
    (20, 30, 70),  # bottom × left = bottom-left
    (20, 40, 80),
    (30, 10, 50),  # left × top = top-left
    (30, 20, 70),
    (40, 10, 60),  # right × top = top-right
    (40, 20, 80),
])
def test_axis_cross_table(parent, child, expected):
    """Cross-product of cardinal zones produces corners deterministically."""
    assert compose(parent, child) == expected
