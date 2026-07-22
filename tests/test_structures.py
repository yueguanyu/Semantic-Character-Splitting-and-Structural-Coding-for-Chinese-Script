"""Tests for structures.py — position codes and constants."""
from chinese_decompose.structures import (
    VALID_POSITIONS,
    P_CENTER,
    P_TOP,
    P_BOTTOM,
    P_LEFT,
    P_RIGHT,
    P_TOP_LEFT,
    P_TOP_RIGHT,
    P_BOTTOM_LEFT,
    P_BOTTOM_RIGHT,
    P_STRIP_VERT_RIGHT,
    P_STRIP_VERT_LEFT,
    P_STRIP_HORIZ_RIGHT,
    P_STRIP_HORIZ_LEFT,
    P_SURROUND_FULL,
    P_SURROUND_BELOW,
    P_SURROUND_LEFT,
    P_SURROUND_ABOVE,
    P_SURROUND_RIGHT,
    P_SURROUND_UL,
    P_SURROUND_LR,
    P_SURROUND_UR,
    P_SURROUND_LL_LO,
    P_SURROUND_LL,
)


def test_valid_positions_count():
    """v0.6.0: VALID_POSITIONS includes all 0-99 (100 values)."""
    assert len(VALID_POSITIONS) == 100


def test_valid_positions_contents():
    """v0.6.0: all integers 0-99 are valid position codes."""
    assert VALID_POSITIONS == set(range(100))


def test_atomic_positions_are_in_set():
    """Atomic single-slot positions."""
    assert P_CENTER == 0
    assert P_TOP == 10
    assert P_BOTTOM == 20
    assert P_LEFT == 30
    assert P_RIGHT == 40
    assert P_TOP_LEFT == 50
    assert P_TOP_RIGHT == 60
    assert P_BOTTOM_LEFT == 70
    assert P_BOTTOM_RIGHT == 80


def test_strip_positions():
    """4-cell layout strip positions."""
    assert P_STRIP_VERT_RIGHT == 14
    assert P_STRIP_VERT_LEFT == 16
    assert P_STRIP_HORIZ_RIGHT == 34
    assert P_STRIP_HORIZ_LEFT == 36


def test_surround_positions():
    """Full surround code set 90-99 (excluding 98)."""
    assert P_SURROUND_FULL == 90
    assert P_SURROUND_BELOW == 91
    assert P_SURROUND_LEFT == 92
    assert P_SURROUND_ABOVE == 93
    assert P_SURROUND_RIGHT == 94
    assert P_SURROUND_UL == 95
    assert P_SURROUND_LR == 96
    assert P_SURROUND_UR == 97
    assert P_SURROUND_LL_LO == 98
    assert P_SURROUND_LL == 99
