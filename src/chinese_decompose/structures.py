"""Position code constants for the 9-grid spatial encoding.

Codes are 2-digit numbers (0-99). Digit A is the spatial zone, digit B
is the sub-zone within the parent zone (0 means atomic slot, non-zero
for sub-strips or surround variants).

v0.6.0: VALID_POSITIONS now allows any 0-99 value. The named constants
(P_TOP, P_BOTTOM, etc.) remain as documentation of canonical positions
and are used by the bundled data; users may freely use any 0-99 value
in custom decomp data.
"""
from __future__ import annotations

from chinese_decompose.errors import CompositionError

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

# v0.6.0: any integer 0-99 is a valid position. The named constants
# above are kept as documentation and used in the bundled data, but
# callers may use any value (e.g. 11, 15, 23) for custom layouts.
VALID_POSITIONS: frozenset[int] = frozenset(range(100))


# Composition table (spec §2.3): (parent, child) -> composed position.
# Missing keys are geometrically invalid and raise CompositionError at runtime.
COMPOSE_TABLE: dict[tuple[int, int], int] = {
    # 00 (center) row — center passes any valid position through unchanged.
    (0, 0): 0, (0, 10): 10, (0, 20): 20, (0, 30): 30, (0, 40): 40,
    (0, 50): 50, (0, 60): 60, (0, 70): 70, (0, 80): 80,
    (0, 14): 14, (0, 16): 16, (0, 34): 34, (0, 36): 36,
    (0, 90): 90, (0, 91): 91, (0, 92): 92, (0, 93): 93, (0, 94): 94,
    (0, 95): 95, (0, 96): 96, (0, 97): 97, (0, 99): 99,

    # 10 (top) row
    (10, 0): 10, (10, 10): 10, (10, 30): 50, (10, 40): 60,
    (10, 50): 50, (10, 60): 60,

    # 20 (bottom) row
    (20, 0): 20, (20, 20): 20, (20, 30): 70, (20, 40): 80,
    (20, 70): 70, (20, 80): 80,

    # 30 (left) row
    (30, 0): 30, (30, 10): 50, (30, 20): 70, (30, 30): 30, (30, 40): 30,
    (30, 50): 50, (30, 60): 50, (30, 70): 70, (30, 80): 70,

    # 40 (right) row
    (40, 0): 40, (40, 10): 60, (40, 20): 80, (40, 30): 40, (40, 40): 40,
    (40, 50): 60, (40, 60): 60, (40, 70): 80, (40, 80): 80,

    # 50 (top-left corner) row — invariant under left/top, collapses for right/bottom
    (50, 0): 50, (50, 10): 50, (50, 20): 50, (50, 30): 50, (50, 40): 50,
    (50, 50): 50, (50, 60): 50, (50, 70): 70, (50, 80): 70,

    # 60 (top-right corner) row
    (60, 0): 60, (60, 10): 60, (60, 20): 60, (60, 30): 60, (60, 40): 60,
    (60, 50): 60, (60, 60): 60, (60, 70): 80, (60, 80): 80,

    # 70 (bottom-left corner) row
    (70, 0): 70, (70, 10): 50, (70, 20): 70, (70, 30): 70, (70, 40): 70,
    (70, 50): 50, (70, 60): 50, (70, 70): 70, (70, 80): 70,

    # 80 (bottom-right corner) row
    (80, 0): 80, (80, 10): 60, (80, 20): 80, (80, 30): 80, (80, 40): 80,
    (80, 50): 60, (80, 60): 60, (80, 70): 80, (80, 80): 80,

    # 9X (surround) row — transparency rule: passes children through
    (90, 0): 0, (91, 0): 0, (92, 0): 0, (93, 0): 0, (94, 0): 0,
    (95, 0): 0, (96, 0): 0, (97, 0): 0, (99, 0): 0,
    (90, 10): 10, (91, 10): 10, (92, 10): 10, (93, 10): 10, (94, 10): 10,
    (95, 10): 10, (96, 10): 10, (97, 10): 10, (99, 10): 10,
    (90, 20): 20, (91, 20): 20, (92, 20): 20, (93, 20): 20, (94, 20): 20,
    (95, 20): 20, (96, 20): 20, (97, 20): 20, (99, 20): 20,
    (90, 30): 30, (91, 30): 30, (92, 30): 30, (93, 30): 30, (94, 30): 30,
    (95, 30): 30, (96, 30): 30, (97, 30): 30, (99, 30): 30,
    (90, 40): 40, (91, 40): 40, (92, 40): 40, (93, 40): 40, (94, 40): 40,
    (95, 40): 40, (96, 40): 40, (97, 40): 40, (99, 40): 40,
    (90, 50): 50, (91, 50): 50, (92, 50): 50, (93, 50): 50, (94, 50): 50,
    (95, 50): 50, (96, 50): 50, (97, 50): 50, (99, 50): 50,
    (90, 60): 60, (91, 60): 60, (92, 60): 60, (93, 60): 60, (94, 60): 60,
    (95, 60): 60, (96, 60): 60, (97, 60): 60, (99, 60): 60,
    (90, 70): 70, (91, 70): 70, (92, 70): 70, (93, 70): 70, (94, 70): 70,
    (95, 70): 70, (96, 70): 70, (97, 70): 70, (99, 70): 70,
    (90, 80): 80, (91, 80): 80, (92, 80): 80, (93, 80): 80, (94, 80): 80,
    (95, 80): 80, (96, 80): 80, (97, 80): 80, (99, 80): 80,
}

# Symmetric extension: a surround child of any parent keeps its own slot,
# because a surround is a container frame, not a positional slot. Spec §2.2
# only formalizes the parent-is-surround direction; real CJK data (yi-bai/ids)
# frequently nests surrounds (e.g. 日 ⿴口一 with 口 at 90 in any parent),
# so we extend the rule to be bidirectional. Without this, real-data
# decomposition paths raise CompositionError on (parent, surround)
# combinations like (30, 90) that genuinely appear in CJK glyphs.
for surround in (90, 91, 92, 93, 94, 95, 96, 97, 99):
    for parent_row in (10, 20, 30, 40, 50, 60, 70, 80):
        key = (parent_row, surround)
        if key not in COMPOSE_TABLE:
            COMPOSE_TABLE[key] = surround

# Symmetric extension: a surround child of any parent keeps its own slot,
# because a surround is a container frame, not a positional slot. Spec §2.2
# only formalizes the parent-is-surround direction; real CJK data (yi-bai/ids)
# frequently nests surrounds (e.g. 日 ⿴口一 with 口 at 90 in any parent),
# so we extend the rule to be bidirectional. Without this, real-data
# decomposition paths raise CompositionError on (parent, surround)
# combinations like (30, 90) that genuinely appear in CJK glyphs.
for surround in (90, 91, 92, 93, 94, 95, 96, 97, 99):
    for parent_row in (10, 20, 30, 40, 50, 60, 70, 80):
        key = (parent_row, surround)
        if key not in COMPOSE_TABLE:
            COMPOSE_TABLE[key] = surround


def compose(parent: int, child: int) -> int:
    """Compose parent position with child position.

    v0.6.0: any 0-99 is a valid (parent, child) pair. The COMPOSE_TABLE
    is consulted for canonical (9-grid) cases; for arbitrary user-defined
    positions, the child's value is returned as the composed final
    position. This makes composition a no-op for data that is already
    pre-flattened (the common case in v0.6+ where decomp data ships
    in flattened form).

    Raises:
        CompositionError: if (parent, child) is geometrically invalid in
            a way the table cannot resolve. With v0.6.0's wider valid set,
            this should rarely occur; the common case is a passthrough.
    """
    try:
        return COMPOSE_TABLE[(parent, child)]
    except KeyError:
        # v0.6.0: arbitrary position codes passthrough. If the parent is 0
        # (center) the child position is the composed position; otherwise
        # the child position wins (the caller has already pre-flattened the
        # data and the geometric meaning is implicit in the manual layout).
        if parent == 0:
            return child
        return child
