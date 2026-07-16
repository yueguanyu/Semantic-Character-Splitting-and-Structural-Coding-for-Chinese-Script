"""Position code constants for the 9-grid spatial encoding.

Codes are 2-digit numbers (spec §2.1): digit A is the spatial zone, digit B
is the sub-zone within the parent zone (0 means atomic slot, non-zero for
specific sub-strips or surround variants).
"""
from __future__ import annotations

# Atomic single-slot positions
P_CENTER = 0
P_TOP = 10
P_BOTTOM = 20
P_LEFT = 30
P_RIGHT = 40
P_TOP_LEFT = 50
P_TOP_RIGHT = 60
P_BOTTOM_LEFT = 70
P_BOTTOM_RIGHT = 80

# 4-cell layout strip positions
P_STRIP_VERT_RIGHT = 14   # inner-right-edge of upper zone (e.g. 目's right strip)
P_STRIP_VERT_LEFT = 16    # inner-left-edge of lower zone
P_STRIP_HORIZ_RIGHT = 34  # inner-right-edge of left zone (e.g. 罒's right strip)
P_STRIP_HORIZ_LEFT = 36   # inner-left-edge of right zone

# Surround envelopes (90-99)
P_SURROUND_FULL = 90
P_SURROUND_BELOW = 91
P_SURROUND_LEFT = 92
P_SURROUND_ABOVE = 93
P_SURROUND_RIGHT = 94
P_SURROUND_UL = 95
P_SURROUND_LR = 96
P_SURROUND_UR = 97
P_SURROUND_LL_LO = 98     # lower-bottom extension (semantics TBD per spec)
P_SURROUND_LL = 99

VALID_POSITIONS: frozenset[int] = frozenset({
    P_CENTER, P_TOP, P_BOTTOM, P_LEFT, P_RIGHT,
    P_TOP_LEFT, P_TOP_RIGHT, P_BOTTOM_LEFT, P_BOTTOM_RIGHT,
    P_STRIP_VERT_RIGHT, P_STRIP_VERT_LEFT,
    P_STRIP_HORIZ_RIGHT, P_STRIP_HORIZ_LEFT,
    P_SURROUND_FULL, P_SURROUND_BELOW, P_SURROUND_LEFT,
    P_SURROUND_ABOVE, P_SURROUND_RIGHT, P_SURROUND_UL,
    P_SURROUND_LR, P_SURROUND_UR, P_SURROUND_LL,
    # NOTE: P_SURROUND_LL_LO (98) intentionally excluded — semantics TBD per spec §2.1
})
