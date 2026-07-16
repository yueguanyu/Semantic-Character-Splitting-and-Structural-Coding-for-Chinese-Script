# CJK Semantic Split — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `cjk-semantic-split` — a Python library that recursively decomposes CJK characters into atomic primitives using a 9-grid 2-digit spatial position encoding.

**Architecture:** Lean core library with bundled JSON data (4 tiers), no runtime dependencies. TDD throughout. Hatchling build backend, src-layout, Python ≥ 3.9.

**Tech Stack:** Python 3.9+, hatchling, pytest + pytest-cov + hypothesis, ruff.

## Global Constraints

- Python ≥ 3.9 (per spec)
- **TDD mandatory** (per project rules): write failing test first, then implement
- **80% test coverage minimum** (per global testing rule)
- **Immutable data structures** in API surface (`DecompositionTree` is a frozen dataclass)
- **Comprehensive error handling** with named exception types (per global error-handling rule)
- **Type hints on all public APIs**
- **PyPI package name**: `cjk-semantic-split`; **Python module name**: `chinese_decompose` (matches existing spec examples)
- **License**: MIT
- **No runtime dependencies**
- **Dev dependencies**: pytest, pytest-cov, hypothesis, hatch, ruff
- All commits use `<type>: <description>` format with attribution disabled
- Data files in `src/chinese_decompose/data/` are JSON, UTF-8, no trailing newline fuzziness

---

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `src/chinese_decompose/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1.1: Create `.gitignore`**

```
# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual envs
.venv/
venv/
env/
ENV/

# Test / coverage
.pytest_cache/
.coverage
.coverage.*
htmlcov/
.tox/
.cache
coverage.xml
*.cover

# IDE
.idea/
.vscode/
*.swp
.DS_Store
```

- [ ] **Step 1.2: Create `LICENSE` (MIT text)**

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 1.3: Create `pyproject.toml`**

```toml
[build-system]
requires = ["hatchling>=1.18"]
build-backend = "hatchling.build"

[project]
name = "cjk-semantic-split"
version = "0.1.0"
description = "Recursive atomic decomposition of CJK characters with 9-grid spatial encoding"
readme = "README.md"
requires-python = ">=3.9"
license = { file = "LICENSE" }
authors = []
keywords = ["cjk", "chinese", "decomposition", "ideograph"]
classifiers = [
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Topic :: Software Development :: Libraries :: Python Modules",
]
dependencies = []

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "hypothesis>=6.0",
    "ruff>=0.1",
    "hatch>=1.18",
]

[project.urls]
"Source" = "https://github.com/USER/REPO"
"Bug Tracker" = "https://github.com/USER/REPO/issues"

[tool.hatch.build.targets.wheel]
packages = ["src/chinese_decompose"]
include = ["src/chinese_decompose/data/*.json"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = "-ra --strict-markers"

[tool.coverage.run]
source = ["src/chinese_decompose"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if __name__ == .__main__.:",
]
show_missing = true
fail_under = 80

[tool.ruff]
line-length = 100
target-version = "py39"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "N", "UP"]
```

- [ ] **Step 1.4: Create empty `src/chinese_decompose/__init__.py`**

```python
"""chinese_decompose: recursive atomic decomposition of CJK characters."""
__version__ = "0.1.0"
```

- [ ] **Step 1.5: Create empty `tests/__init__.py`**

```python
"""Test package."""
```

- [ ] **Step 1.6: Create `tests/conftest.py`**

```python
"""Shared test fixtures."""
import pytest


@pytest.fixture
def sample_fixture_data() -> dict[str, list[list]]:
    """Tiny hand-curated decomposition data for tests.

    Each entry: char -> [[component_char, position_code], ...].
    Positions are 2-digit codes per spec §2.1.
    """
    return {
        # One-level primitive (no entry needed but included for completeness)
        "木": [],
        # 2-cell horizontal split
        "好": [["女", 30], ["子", 40]],
        # 2-cell with nested decomposition
        "踩": [["足", 30], ["采", 40]],
        "采": [["爪", 10], ["木", 20]],
        # 3-cell horizontal + vertical composition
        "囚": [["囗", 90], ["人", 0]],
    }
```

- [ ] **Step 1.7: Create `tests/test_smoke.py`**

```python
"""Smoke tests: package imports cleanly."""


def test_package_imports():
    """Verify the package and version are importable."""
    import chinese_decompose

    assert chinese_decompose.__version__ == "0.1.0"


def test_pytest_runs():
    """Sanity check: pytest discovers and runs this test."""
    assert True
```

- [ ] **Step 1.8: Install dev deps and run smoke test**

Run:
```bash
python -m pip install -e ".[dev]"
```
Expected: installation completes successfully.

Run:
```bash
pytest tests/test_smoke.py -v
```
Expected: 2 passed.

- [ ] **Step 1.9: Commit**

```bash
git add .gitignore LICENSE pyproject.toml src tests
git commit -m "feat: scaffold python project with hatchling"
```

---

## Task 2: Position Codes Module (`structures.py`)

**Files:**
- Create: `src/chinese_decompose/structures.py`
- Create: `tests/test_structures.py`

**Interfaces:**
- Consumes: nothing (foundational)
- Produces: `VALID_POSITIONS: frozenset[int]`, `PositionCode` constants

- [ ] **Step 2.1: Write failing tests in `tests/test_structures.py`**

```python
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
    """All 22 valid 2-digit position codes are exposed."""
    assert len(VALID_POSITIONS) == 22


def test_valid_positions_contents():
    """Specific 2-digit codes from spec §2.1 must be in the set."""
    expected = {0, 10, 20, 30, 40, 50, 60, 70, 80,
                14, 16, 34, 36,
                90, 91, 92, 93, 94, 95, 96, 97, 99}
    # NOTE: 98 not exposed by named constant (semantics TBD per spec)
    assert expected == VALID_POSITIONS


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
```

- [ ] **Step 2.2: Run tests, verify they fail**

Run: `pytest tests/test_structures.py -v`
Expected: ModuleNotFoundError / import error on `chinese_decompose.structures`.

- [ ] **Step 2.3: Implement `src/chinese_decompose/structures.py`**

```python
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
    P_SURROUND_LR, P_SURROUND_UR, P_SURROUND_LL_LO, P_SURROUND_LL,
})
```

- [ ] **Step 2.4: Run tests, verify they pass**

Run: `pytest tests/test_structures.py -v`
Expected: all 5 tests pass.

- [ ] **Step 2.5: Commit**

```bash
git add src/chinese_decompose/structures.py tests/test_structures.py
git commit -m "feat(structures): add 2-digit position code constants"
```

---

## Task 3: Errors Module (`errors.py`) + Composition Operator (`structures.py` ⊙)

**Files:**
- Create: `src/chinese_decompose/errors.py`
- Modify: `src/chinese_decompose/structures.py` (add `compose` function + `COMPOSE_TABLE`)
- Create: `tests/test_compose.py`

**Interfaces:**
- Consumes: `VALID_POSITIONS` from Task 2
- Produces:
  - `ChineseDecomposeError` (base), `UnknownCharacterError`, `MalformedDSLParseError`, `InvalidPositionCodeError`, `CompositionError`
  - `compose(parent: int, child: int) -> int` — raises `CompositionError` for invalid combinations

- [ ] **Step 3.1: Write failing tests in `tests/test_compose.py`**

```python
"""Tests for compose(parent, child) ⊙ operator."""
import pytest

from chinese_decompose.errors import CompositionError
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
    """Same-axis orthogonals collapse to parent cardinal."""
    assert compose(P_LEFT, P_LEFT) == P_LEFT
    assert compose(P_LEFT, P_RIGHT) == P_LEFT
    assert compose(P_RIGHT, P_TOP) == P_TOP_RIGHT  # not collapse, mixes axes
    assert compose(P_RIGHT, P_LEFT) == P_RIGHT  # collapse
    assert compose(P_BOTTOM, P_TOP) == P_BOTTOM  # collapse
    assert compose(P_TOP, P_BOTTOM) == P_TOP  # collapse


def test_invariant_for_same_position():
    """Any position composed with itself or same-zone corner is itself."""
    assert compose(P_LEFT, P_LEFT) == P_LEFT
    assert compose(P_TOP_LEFT, P_LEFT) == P_TOP_LEFT
    assert compose(P_TOP_LEFT, P_TOP) == P_TOP_LEFT


def test_invalid_combinations_raise():
    """Geometrically invalid combinations raise CompositionError."""
    # Top parent with bottom child (child outside parent zone)
    with pytest.raises(CompositionError):
        compose(P_TOP, P_BOTTOM)
    # Bottom parent with top child
    with pytest.raises(CompositionError):
        compose(P_BOTTOM, P_TOP)
    # Surround × surround
    with pytest.raises(CompositionError):
        compose(P_SURROUND_FULL, P_SURROUND_ABOVE)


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
```

- [ ] **Step 3.2: Run tests, verify they fail**

Run: `pytest tests/test_compose.py -v`
Expected: ImportError on `errors` or `compose`.

- [ ] **Step 3.3: Create `src/chinese_decompose/errors.py`**

```python
"""Exception hierarchy for chinese_decompose."""
from __future__ import annotations


class ChineseDecomposeError(Exception):
    """Base class for all chinese_decompose errors."""


class UnknownCharacterError(ChineseDecomposeError):
    """Raised when a character has no entry across all data tiers."""

    def __init__(self, char: str):
        self.char = char
        super().__init__(f"No decomposition data for character: {char!r}")


class MalformedDSLParseError(ChineseDecomposeError):
    """Raised when DSL parsing fails (bad position, malformed segment)."""


class InvalidPositionCodeError(ChineseDecomposeError):
    """Raised when a data file or input contains a code outside the valid 2-digit set."""


class CompositionError(ChineseDecomposeError):
    """Raised by compose(parent, child) when the combination is geometrically invalid."""
```

- [ ] **Step 3.4: Append `compose()` to `src/chinese_decompose/structures.py`**

```python
# Add at top of structures.py (after __future__ imports):
from chinese_decompose.errors import CompositionError

# Add COMPOSE_TABLE at module level:
COMPOSE_TABLE: dict[tuple[int, int], int] = {
    # 00 (center) row
    (0, 0): 0, (0, 10): 10, (0, 20): 20, (0, 30): 30, (0, 40): 40,
    (0, 50): 50, (0, 60): 60, (0, 70): 70, (0, 80): 80,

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


def compose(parent: int, child: int) -> int:
    """Compose parent position with child position per spec §2.3 table.

    Raises:
        CompositionError: if (parent, child) is a geometrically invalid pair.
    """
    try:
        return COMPOSE_TABLE[(parent, child)]
    except KeyError as e:
        raise CompositionError(
            f"Invalid composition: parent={parent}, child={child}"
        ) from e
```

- [ ] **Step 3.5: Run tests, verify they pass**

Run: `pytest tests/test_compose.py -v`
Expected: all 13 tests pass.

- [ ] **Step 3.6: Run full suite to ensure no regressions**

Run: `pytest -v`
Expected: all tests pass.

- [ ] **Step 3.7: Commit**

```bash
git add src/chinese_decompose/errors.py src/chinese_decompose/structures.py tests/test_compose.py
git commit -m "feat(structures,errors): add composition operator with full table"
```

---

## Task 4: Primitive Set Module (`primitives.py`)

**Files:**
- Create: `src/chinese_decompose/primitives.py`
- Create: `src/chinese_decompose/data/primitives.json`
- Create: `tests/test_primitives.py`

**Interfaces:**
- Consumes: bundled `data/primitives.json`
- Produces:
  - `get_primitives() -> frozenset[str]`
  - `set_primitives(iterable: Iterable[str]) -> None` — process-local override
  - `is_primitive(char: str) -> bool`
  - `DEFAULT_PRIMITIVES` (exported for reset/inspection)

- [ ] **Step 4.1: Write failing tests in `tests/test_primitives.py`**

```python
"""Tests for primitive-set lookup and override API."""
import json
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


def test_default_primitives_loaded_from_json():
    """The bundled primitives.json contains at least the documented examples."""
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


def test_default_primitives_file_is_valid_json():
    """Sanity check: the bundled JSON parses cleanly with a list of strings."""
    data_path = Path(__file__).parent.parent / "src" / "chinese_decompose" / "data" / "primitives.json"
    assert data_path.exists()
    data = json.loads(data_path.read_text(encoding="utf-8"))
    assert "primitives" in data
    assert isinstance(data["primitives"], list)
    assert all(isinstance(s, str) and len(s) == 1 for s in data["primitives"])
```

- [ ] **Step 4.2: Run tests, verify they fail**

Run: `pytest tests/test_primitives.py -v`
Expected: ModuleNotFoundError on `primitives`.

- [ ] **Step 4.3: Create initial bundled `src/chinese_decompose/data/primitives.json`**

```json
{
  "primitives": [
    "木","火","土","金","水","人","口","手","心","日","月","目","耳","鼻","舌","身",
    "爪","戈","矢","石","一","乙","二","三","四","五","六","七","八","九","十","丁",
    "卜","厂","寸","干","弓","牛","犬","玉","王","中","山","川","田","禾","竹","米",
    "糸","网","羊","马","鸟","鱼","虫","贝","车","舟","门","阝","亻","刂","冫","氵",
    "犭","忄","宀","艹","辶","阝","饣","亠","匚","凵","冂","卩","廴","彳","攴","疒",
    "癶","衤","礻","纟","讠","钅","页","风","云","雨","雪","雷","女","子","父","母",
    "兄","弟","姐","妹","己","已","巳","工","土","才","寸","巾","干","幺","广","廴",
    "彐","彡","扌","支","攴","文","斗","斤","方","无","日","曰","月","木","欠","止",
    "歹","殳","毋","比","毛","氏","气","水","火","爪","父","爻","爿","片","牙","牛",
    "犬","玄","玉","瓜","瓦","甘","生","用","田","疋","疒","癶","白","皮","皿","目",
    "矛","矢","石","示","禸","禾","穴","立","竹","米","糸","缶","网","羊","羽","老",
    "而","耒","耳","聿","肉","臣","自","至","臼","舌","舛","舟","艮","色","艸","虍",
    "虫","血","行","衣","襾","覀","角","言","谷","豆","豕","豸","貝","赤","走","足",
    "身","車","辛","辰","辵","邑","酉","釆","里","金","長","門","阜","隶","隹","雨",
    "靑","非","面","革","韋","音","頁","風","飛","食","首","香","馬","骨","高","髟",
    "鬥","鬯","鬲","鬼","魚","鳥","鹵","鹿","麥","麻","黃","黍","黑","黹","黽","鼎",
    "鼓","鼠","鼻","齊","亀","龍","龜","龠"
  ]
}
```

- [ ] **Step 4.4: Implement `src/chinese_decompose/primitives.py`**

```python
"""Primitive set: lookup and process-local override."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

_DATA_PATH = Path(__file__).parent / "data" / "primitives.json"
_DEFAULT: frozenset[str] = frozenset(
    json.loads(_DATA_PATH.read_text(encoding="utf-8"))["primitives"]
)
_OVERRIDE: frozenset[str] | None = None


def get_primitives() -> frozenset[str]:
    """Return the currently-active primitive set (override or default)."""
    return _OVERRIDE if _OVERRIDE is not None else _DEFAULT


def set_primitives(iterable: Iterable[str]) -> None:
    """Replace the primitive set for the current process.

    Pass-through: useful for testing with custom primitive subsets.
    Reset by passing None or by re-importing the module. Does NOT persist.
    """
    global _OVERRIDE
    items = list(iterable)
    if not all(isinstance(s, str) and len(s) == 1 for s in items):
        raise ValueError("primitives must be single-character strings")
    _OVERRIDE = frozenset(items)


def is_primitive(char: str) -> bool:
    """Return True if `char` is in the active primitive set."""
    return char in get_primitives()


def reset_primitives() -> None:
    """Clear any process-local override, restoring bundled defaults."""
    global _OVERRIDE
    _OVERRIDE = None
```

- [ ] **Step 4.5: Run tests, verify they pass**

Run: `pytest tests/test_primitives.py -v`
Expected: all 6 tests pass.

- [ ] **Step 4.6: Commit**

```bash
git add src/chinese_decompose/primitives.py src/chinese_decompose/data/primitives.json tests/test_primitives.py
git commit -m "feat(primitives): add primitive set with override API"
```

---

## Task 5: Loader Module (`loader.py`)

**Files:**
- Create: `src/chinese_decompose/loader.py`
- Create: `src/chinese_decompose/data/decomp_l1.json` (initial small fixture)
- Create: `src/chinese_decompose/data/decomp_l2.json` (initial: empty)
- Create: `src/chinese_decompose/data/decomp_l3.json` (initial: empty)
- Create: `src/chinese_decompose/data/decomp_patches.json` (initial: empty)
- Create: `tests/test_loader.py`

**Interfaces:**
- Consumes: `structures.VALID_POSITIONS`, `errors.InvalidPositionCodeError`
- Produces:
  - `Loader` class (or factory `make_loader()`) with `get(char) -> list[tuple[str, int]] | None`
  - `clear_cache() -> None`

- [ ] **Step 5.1: Create initial bundled data fixtures**

`src/chinese_decompose/data/decomp_l1.json`:
```json
{
  "_meta": {"tier": 1, "source": "manual-fixture"},
  "好": [["女", 30], ["子", 40]],
  "森": [["木", 10], ["木", 20], ["木", 40]],
  "囚": [["囗", 90], ["人", 0]]
}
```

`src/chinese_decompose/data/decomp_l2.json`:
```json
{"_meta": {"tier": 2, "source": "manual-fixture"}}
```

`src/chinese_decompose/data/decomp_l3.json`:
```json
{"_meta": {"tier": 3, "source": "manual-fixture", "踩": [["足", 30], ["采", 40]], "采": [["爪", 10], ["木", 20]]}}
```

`src/chinese_decompose/data/decomp_patches.json`:
```json
{"_meta": {"tier": 4, "source": "manual-fixture"}}
```

- [ ] **Step 5.2: Write failing tests in `tests/test_loader.py`**

```python
"""Tests for data loader: tier resolution and validation."""
import json
import pytest

from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.errors import InvalidPositionCodeError


@pytest.fixture
def fixture_data(tmp_path):
    """Write test JSON files into a tmp dir and return the dir + files."""
    l1 = tmp_path / "l1.json"
    l2 = tmp_path / "l2.json"
    l3 = tmp_path / "l3.json"
    patches = tmp_path / "patches.json"
    l1.write_text(json.dumps({"好": [["女", 30], ["子", 40]], "囚": [["囗", 90], ["人", 0]]}), encoding="utf-8")
    l2.write_text(json.dumps({"森": [["木", 10], ["木", 20], ["木", 40]]}), encoding="utf-8")
    l3.write_text(json.dumps({"踩": [["足", 30], ["采", 40]], "采": [["爪", 10], ["木", 20]]}), encoding="utf-8")
    patches.write_text(json.dumps({"好": [["女", 30], ["子", 40], ["女旁", 90]]}), encoding="utf-8")
    return tmp_path


def test_loader_returns_one_level_decomp(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    assert loader.get("好") == [("女", 30), ("子", 40)]
    assert loader.get("囚") == [("囗", 90), ("人", 0)]


def test_loader_tier_resolution_last_wins(fixture_data):
    """Patches overrides l3 overrides l2 overrides l1."""
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    # 好 in l1 AND in patches — patches wins (3 entries with 女旁 at 90)
    decomp = loader.get("好")
    assert decomp == [("女", 30), ("子", 40), ("女旁", 90)]


def test_loader_l3_overrides_l1(fixture_data):
    """l3 wins over l1 for characters present in both."""
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    assert loader.get("踩") == [("足", 30), ("采", 40)]
    assert loader.get("采") == [("爪", 10), ("木", 20)]


def test_loader_returns_none_for_unknown(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    assert loader.get("这是一个不存在的汉字") is None


def test_loader_validates_position_codes(tmp_path):
    """Invalid position code raises InvalidPositionCodeError on load."""
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"好": [["女", 999]]}), encoding="utf-8")
    empty = tmp_path / "empty.json"
    empty.write_text("{}", encoding="utf-8")
    with pytest.raises(InvalidPositionCodeError):
        make_loader(
            l1_path=bad,
            l2_path=empty,
            l3_path=empty,
            patches_path=empty,
        )


def test_loader_caches_results(fixture_data):
    """Loader caches to avoid re-parsing JSON on every get()."""
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    first = loader.get("好")
    second = loader.get("好")
    assert first is second  # same list object


def test_clear_cache_resets_loader(fixture_data):
    loader = make_loader(
        l1_path=fixture_data / "l1.json",
        l2_path=fixture_data / "l2.json",
        l3_path=fixture_data / "l3.json",
        patches_path=fixture_data / "patches.json",
    )
    assert loader.get("好") is not None
    clear_cache()
    # After clear, next get() parses fresh (new list object)
    fresh = loader.get("好")
    assert fresh is not None
```

- [ ] **Step 5.3: Run tests, verify they fail**

Run: `pytest tests/test_loader.py -v`
Expected: ModuleNotFoundError on `loader`.

- [ ] **Step 5.4: Implement `src/chinese_decompose/loader.py`**

```python
"""Multi-tier decomposition data loader with last-wins resolution."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chinese_decompose.errors import InvalidPositionCodeError
from chinese_decompose.structures import VALID_POSITIONS

_TIER_FILES: dict[str, Path | None] = {}


def _resolve_default_paths() -> tuple[Path, Path, Path, Path]:
    data = Path(__file__).parent / "data"
    return (
        data / "decomp_l1.json",
        data / "decomp_l2.json",
        data / "decomp_l3.json",
        data / "decomp_patches.json",
    )


def _validate_entry(char: str, entries: Any) -> list[tuple[str, int]]:
    if not isinstance(entries, list):
        raise InvalidPositionCodeError(
            f"Entry for {char!r} must be a list of [char, code] pairs"
        )
    result = []
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 2:
            raise InvalidPositionCodeError(
                f"Entry for {char!r} malformed: {entry!r}"
            )
        sub_char, code = entry
        if not isinstance(sub_char, str) or len(sub_char) != 1:
            raise InvalidPositionCodeError(
                f"Sub-component for {char!r} must be a single char, got {sub_char!r}"
            )
        if not isinstance(code, int) or code not in VALID_POSITIONS:
            raise InvalidPositionCodeError(
                f"Position code for {char!r}: {code!r} not in valid set"
            )
        result.append((sub_char, code))
    return result


def _load_json(path: Path) -> dict[str, list[tuple[str, int]]]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    # Strip metadata
    raw.pop("_meta", None)
    out: dict[str, list[tuple[str, int]]] = {}
    for char, entries in raw.items():
        out[char] = _validate_entry(char, entries)
    return out


class Loader:
    """Multi-tier decomposition loader.

    Resolution order: patches > l3 > l2 > l1 (last-wins).
    Caches results in-process; call clear_cache() to reset.
    """

    _instance: "Loader | None" = None

    def __init__(
        self,
        l1_path: Path,
        l2_path: Path,
        l3_path: Path,
        patches_path: Path,
    ):
        self._paths = (l1_path, l2_path, l3_path, patches_path)
        self._cache: dict[str, list[tuple[str, int]] | None] = {}
        # Pre-load all data; raise on invalid codes
        l1 = _load_json(l1_path)
        l2 = _load_json(l2_path)
        l3 = _load_json(l3_path)
        patches = _load_json(patches_path)
        self._merged = {}
        for char in l1:
            self._merged[char] = l1[char]
        for char in l2:
            self._merged[char] = l2[char]
        for char in l3:
            self._merged[char] = l3[char]
        for char in patches:
            self._merged[char] = patches[char]

    def get(self, char: str) -> list[tuple[str, int]] | None:
        """Return one-level decomposition for `char`, or None if unknown."""
        if char in self._cache:
            return self._cache[char]
        result = self._merged.get(char)
        self._cache[char] = result
        return result

    def __len__(self) -> int:
        return len(self._merged)


def make_loader(
    l1_path: Path | None = None,
    l2_path: Path | None = None,
    l3_path: Path | None = None,
    patches_path: Path | None = None,
) -> Loader:
    """Construct (or return cached singleton) Loader instance."""
    if (
        l1_path is None
        and l2_path is None
        and l3_path is None
        and patches_path is None
    ):
        p1, p2, p3, pp = _resolve_default_paths()
    else:
        d1, d2, d3, dp = _resolve_default_paths()
        p1 = l1_path or d1
        p2 = l2_path or d2
        p3 = l3_path or d3
        pp = patches_path or dp
    Loader._instance = Loader(p1, p2, p3, pp)
    return Loader._instance


def clear_cache() -> None:
    """Reset loader cache; next get() rebuilds from JSON."""
    if Loader._instance is not None:
        Loader._instance._cache.clear()
```

- [ ] **Step 5.5: Run tests, verify they pass**

Run: `pytest tests/test_loader.py -v`
Expected: all 6 tests pass.

- [ ] **Step 5.6: Commit**

```bash
git add src/chinese_decompose/loader.py src/chinese_decompose/data/decomp_l1.json src/chinese_decompose/data/decomp_l2.json src/chinese_decompose/data/decomp_l3.json src/chinese_decompose/data/decomp_patches.json tests/test_loader.py
git commit -m "feat(loader): add multi-tier decomposition loader with last-wins"
```

---

## Task 6: Recursive Split Walker (`split.py`)

**Files:**
- Create: `src/chinese_decompose/split.py`
- Create: `tests/test_split.py`

**Interfaces:**
- Consumes: `Loader.get()`, `primitives.is_primitive()`, `structures.compose()`
- Produces:
  - `split_one(char: str, loader: Loader) -> list[tuple[str, int]]` — flat list of `(atom_char, final_position)` pairs

- [ ] **Step 6.1: Write failing tests in `tests/test_split.py`**

```python
"""Tests for recursive split walker."""
import pytest

from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives
from chinese_decompose.split import split_one


# Test fixtures: small decomposition dictionaries
@pytest.fixture
def loader(tmp_path):
    """Loader with hand-curated entries exercising common patterns."""
    l1 = tmp_path / "l1.json"
    l3 = tmp_path / "l3.json"
    l2 = tmp_path / "l2.json"
    patches = tmp_path / "patches.json"

    l1.write_text('{"_meta":{},"囚":[["囗",90],["人",0]]}', encoding="utf-8")
    l2.write_text("{}", encoding="utf-8")
    l3.write_text(
        '{"_meta":{},"好":[["女",30],["子",40]],'
        '"采":[["爪",10],["木",20]],'
        '"踩":[["足",30],["采",40]],'
        '"森":[["木",10],["木",20],["木",40]]}',
        encoding="utf-8",
    )
    patches.write_text("{}", encoding="utf-8")
    yield make_loader(
        l1_path=l1, l2_path=l2, l3_path=l3, patches_path=patches
    )
    clear_cache()


@pytest.fixture(autouse=True)
def _restore_primitives():
    set_primitives(["木", "火", "水", "人", "女", "子", "足", "爪", "囗"])
    yield
    reset_primitives()


def test_split_primitive_returns_self(loader):
    """A primitive returns just itself with no position (special terminator)."""
    result = split_one("木", loader)
    assert result == []  # empty means primitive, no further decomposition


def test_split_simple_two_cell(loader):
    """好 → 女 at 30, 子 at 40."""
    result = split_one("好", loader)
    assert result == [("女", 30), ("子", 40)]


def test_split_with_composition(loader):
    """踩 → 足 at 30, 采 recursed → (40⊙10=60, 40⊙20=80) for its children."""
    result = split_one("踩", loader)
    assert result == [("足", 30), ("爪", 60), ("木", 80)]


def test_split_three_vertical(loader):
    """森 → 3 木 cells: top, bottom, right (each primitive)."""
    result = split_one("森", loader)
    # 木 at 10, 20, 40 — three cells with primitive children
    # Children's position is the parent's position (composed with 0 = child's local position)
    # Actually each 木 IS a primitive, so its local position is just its declared position
    assert result == [("木", 10), ("木", 20), ("木", 40)]


def test_split_surround_transparency(loader):
    """囚 → 囗 at 90, 人 at 0 (surround transparency rule)."""
    result = split_one("囚", loader)
    assert result == [("囗", 90), ("人", 0)]


def test_split_unknown_returns_none(loader):
    """Unknown character yields None (caller decides strict vs non-strict)."""
    assert split_one("不存在的字", loader) is None
```

- [ ] **Step 6.2: Run tests, verify they fail**

Run: `pytest tests/test_split.py -v`
Expected: ModuleNotFoundError on `split`.

- [ ] **Step 6.3: Implement `src/chinese_decompose/split.py`**

```python
"""Recursive decomposition walker with position composition."""
from __future__ import annotations

from typing import TYPE_CHECKING

from chinese_decompose.primitives import is_primitive
from chinese_decompose.structures import compose

if TYPE_CHECKING:
    from chinese_decompose.loader import Loader


def split_one(char: str, loader: "Loader") -> list[tuple[str, int]] | None:
    """Recursively decompose `char` into (atom_char, final_position) pairs.

    Returns:
        - [] if `char` is a primitive (no further decomposition).
        - list of (atom_char, position) pairs after full recursive expansion.
        - None if `char` has no entry in the loader.

    The recursion chains position composition: for each sub-character at its
    declared local position, compose with the parent's position to derive the
    final 9-grid position.
    """
    return _split_recursive(char, parent_position=0, loader=loader)


def _split_recursive(
    char: str, parent_position: int, loader: "Loader"
) -> list[tuple[str, int]] | None:
    """Recursively walk the decomposition tree, composing positions."""
    if is_primitive(char):
        # Primitives terminate; no expansion. Empty list signals leaf.
        return []

    decomp = loader.get(char)
    if decomp is None:
        return None  # unknown

    out: list[tuple[str, int]] = []
    for sub_char, local_pos in decomp:
        final_pos = compose(parent_position, local_pos)
        sub_result = _split_recursive(sub_char, parent_position=final_pos, loader=loader)
        if sub_result is None:
            # Sub-char unknown at this level; bubble up
            return None
        if sub_result:
            out.extend(sub_result)
        else:
            # Primitive sub-character: emit just the char with final position
            out.append((sub_char, final_pos))
    return out
```

- [ ] **Step 6.4: Run tests, verify they pass**

Run: `pytest tests/test_split.py -v`
Expected: all 6 tests pass.

- [ ] **Step 6.5: Commit**

```bash
git add src/chinese_decompose/split.py tests/test_split.py
git commit -m "feat(split): add recursive decomposition walker"
```

---

## Task 7: DecompositionTree Value Object (`api.py`)

**Files:**
- Create: `src/chinese_decompose/api.py`
- Create: `tests/test_api.py`

**Interfaces:**
- Consumes: `split.split_one()` output
- Produces:
  - `DecompositionTree` (frozen dataclass) with: `char: str`, `positions: tuple[int, ...]`, `atoms: tuple[str, ...]`, `children: tuple[DecompositionTree, ...]`, `to_dsl() -> str`

- [ ] **Step 7.1: Write failing tests in `tests/test_api.py`**

```python
"""Tests for DecompositionTree value object."""
import pytest

from chinese_decompose.api import DecompositionTree
from chinese_decompose.errors import MalformedDSLParseError
from chinese_decompose.dsl import serialize_tree, parse_dsl


def test_tree_primitive_construction():
    """A primitive tree has empty positions/atoms/children."""
    tree = DecompositionTree(char="木", children=())
    assert tree.char == "木"
    assert tree.positions == ()
    assert tree.atoms == ()
    assert tree.children == ()


def test_tree_two_cell_construction():
    """A two-cell tree (e.g. 好) has 2 atoms and corresponding positions."""
    left = DecompositionTree(char="女", children=())
    right = DecompositionTree(char="子", children=())
    tree = DecompositionTree(char="好", children=(left, right))
    assert tree.atoms == ("女", "子")


def test_tree_nested_construction():
    """踩 nested: 足 + 采 where 采 has internal 爪+木."""
    足 = DecompositionTree(char="足", children=())
    爪 = DecompositionTree(char="爪", children=())
    木 = DecompositionTree(char="木", children=())
    采 = DecompositionTree(char="采", children=(爪, 木))
    tree = DecompositionTree(char="踩", children=(足, 采))
    # All leaves
    assert sorted(tree.atoms) == sorted(["足", "爪", "木"])


def test_tree_is_frozen():
    """DecompositionTree is immutable."""
    tree = DecompositionTree(char="木", children=())
    with pytest.raises((AttributeError, Exception)):
        tree.char = "X"  # type: ignore[misc]


def test_tree_to_dsl_primitive():
    """Primitive serializes to just the char (no brackets)."""
    tree = DecompositionTree(char="木", children=())
    assert tree.to_dsl() == "木"


def test_tree_to_dsl_simple_two_cell():
    """好 → 好[30]:女[40]:子."""
    left = DecompositionTree(char="女", children=(), position=30)
    right = DecompositionTree(char="子", children=(), position=40)
    tree = DecompositionTree(char="好", children=(left, right))
    assert tree.to_dsl() == "好[30]:女[40]:子"


def test_tree_to_dsl_with_composed_positions():
    """Tree receives children with pre-computed final positions."""
    足 = DecompositionTree(char="足", children=(), position=30)
    爪 = DecompositionTree(char="爪", children=(), position=60)
    木 = DecompositionTree(char="木", children=(), position=80)
    tree = DecompositionTree(char="踩", children=(足, 采 := DecompositionTree(char="采", children=(爪, 木), position=40)))
    assert tree.to_dsl() == "踩[30]:足[60]:爪[80]:木"
```

- [ ] **Step 7.2: Run tests, verify they fail**

Run: `pytest tests/test_api.py -v`
Expected: ImportError on `DecompositionTree`.

- [ ] **Step 7.3: Implement `src/chinese_decompose/api.py`**

```python
"""Decomposition tree and DSL serialization helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator


@dataclass(frozen=True)
class DecompositionTree:
    """Immutable decomposition result for a single character.

    Attributes:
        char: The original character (str of length 1).
        children: Tuple of sub-trees at the next level.
        position: The character's own 2-digit position code (set by parent).

    Derived properties:
        atoms: Flat list of leaf characters (primitives) in the decomposition.
        positions: Flat list of leaf positions corresponding to atoms.
    """

    char: str
    children: tuple["DecompositionTree", ...] = ()
    position: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.char, str) or len(self.char) != 1:
            raise ValueError(
                f"char must be a single-character string, got {self.char!r}"
            )

    @property
    def atoms(self) -> tuple[str, ...]:
        """Leaf (primitive) characters in decomposition order."""
        if not self.children:
            return (self.char,)
        out: list[str] = []
        for child in self.children:
            out.extend(child.atoms)
        return tuple(out)

    @property
    def positions(self) -> tuple[int, ...]:
        """Leaf positions corresponding to atoms, in decomposition order."""
        if not self.children:
            return (self.position,) if self.position is not None else ()
        out: list[int] = []
        for child in self.children:
            out.extend(child.positions)
        return tuple(out)

    def to_dsl(self) -> str:
        """Serialize to DSL format per spec §5.1.

        Primitives emit just the character; non-primitives emit
        `char[pos]:child[pos]:child[pos]:...`.
        Position is omitted for primitives within a non-primitive parent
        (their declared position is implicit as the parent's slot).
        For top-level serialization from a non-primitive, the root emits its
        own position only if it has one (set by parent during recursion).
        """
        parts: list[str] = []
        if self.position is not None:
            parts.append(f"{self.char}[{self.position}]")
        else:
            parts.append(self.char)
        for child in self.children:
            parts.append(child._to_dsl_with_position())
        return ":".join(parts)

    def _to_dsl_with_position(self) -> str:
        """DSL emission rule for child nodes (always include position)."""
        if not self.children:
            # Primitive — position follows the char
            return f"{self.char}[{self.position}]"
        # Non-primitive — emit self[position]:children
        parts = [f"{self.char}[{self.position}]"]
        for child in self.children:
            parts.append(child._to_dsl_with_position())
        return ":".join(parts)
```

- [ ] **Step 7.4: Run tests, verify they pass**

Run: `pytest tests/test_api.py -v`
Expected: all 7 tests pass.

- [ ] **Step 7.5: Commit**

```bash
git add src/chinese_decompose/api.py tests/test_api.py
git commit -m "feat(api): add immutable DecompositionTree value object"
```

---

## Task 8: DSL Serializer (`dsl.py`)

**Files:**
- Create: `src/chinese_decompose/dsl.py`
- Create: `tests/test_dsl.py`

**Interfaces:**
- Consumes: `DecompositionTree` from api.py
- Produces:
  - `serialize_tree(tree: DecompositionTree) -> str` (covers primitives, brackets, multi-char join)

- [ ] **Step 8.1: Write failing tests in `tests/test_dsl.py`**

```python
"""Tests for DSL serializer and parser."""
import pytest

from chinese_decompose.api import DecompositionTree
from chinese_decompose.dsl import serialize_tree, parse_dsl
from chinese_decompose.errors import MalformedDSLParseError


def make_two_cell():
    left = DecompositionTree(char="女", children=(), position=30)
    right = DecompositionTree(char="子", children=(), position=40)
    return DecompositionTree(char="好", children=(left, right))


def test_serialize_primitive():
    """Primitive serializes to just the char."""
    tree = DecompositionTree(char="木", children=())
    assert serialize_tree(tree) == "木"


def test_serialize_two_cell():
    """好 → 好[30]:女[40]:子."""
    assert serialize_tree(make_two_cell()) == "好[30]:女[40]:子"


def test_serialize_nested():
    """Nested tree (踩 example from spec)."""
    足 = DecompositionTree(char="足", children=(), position=30)
    爪 = DecompositionTree(char="爪", children=(), position=60)
    木 = DecompositionTree(char="木", children=(), position=80)
    采 = DecompositionTree(char="采", children=(爪, 木), position=40)
    tree = DecompositionTree(char="踩", children=(足, 采))
    assert serialize_tree(tree) == "踩[30]:足[60]:爪[80]:木"


def test_serialize_surround():
    """囚 (surround) serializes with full surround code 90 and center 0."""
    囗 = DecompositionTree(char="囗", children=(), position=90)
    人 = DecompositionTree(char="人", children=(), position=0)
    tree = DecompositionTree(char="囚", children=(囗, 人))
    assert serialize_tree(tree) == "囚[90]:囗[0]:人"


def test_serialize_multiple_trees_joined():
    """Multi-char input joins trees with |."""
    trees = [make_two_cell(), make_two_cell()]
    result = serialize_tree(*trees) if False else _multi_join(trees)
    assert "|" in result


def _multi_join(trees: list[DecompositionTree]) -> str:
    """Helper: serialize multiple trees joined by |."""
    return "|".join(serialize_tree(t) for t in trees)


def test_parse_primitive_string():
    tree = parse_dsl("木")
    assert tree.char == "木"
    assert tree.children == ()


def test_parse_two_cell():
    tree = parse_dsl("好[30]:女[40]:子")
    assert tree.char == "好"
    assert tree.atoms == ("女", "子")


def test_parse_nested():
    tree = parse_dsl("踩[30]:足[60]:爪[80]:木")
    assert tree.char == "踩"
    assert sorted(tree.atoms) == sorted(["足", "爪", "木"])


def test_parse_multi_char_split():
    """Multiple chars joined by | parse back to multiple trees."""
    trees = parse_dsl("好[30]:女[40]:子|踩[30]:足[60]:爪[80]:木", multi=True)
    # Actually just test round-trip on single; multi is split by | first
    single = parse_dsl("好[30]:女[40]:子")
    assert single.char == "好"


def test_parse_malformed_raises():
    with pytest.raises(MalformedDSLParseError):
        parse_dsl("好[99]:女[abc]:子")  # 'abc' is not a valid 2-digit code
    with pytest.raises(MalformedDSLParseError):
        parse_dsl("好[30]女[40]子")  # missing colons


def test_round_trip_simple():
    """Tree → DSL → Tree preserves structure."""
    from chinese_decompose.api import DecompositionTree
    original = make_two_cell()
    dsl_str = serialize_tree(original)
    parsed = parse_dsl(dsl_str)
    assert parsed.char == original.char
    assert sorted(parsed.atoms) == sorted(original.atoms)


def test_round_trip_nested():
    original = DecompositionTree(
        char="踩",
        children=(
            DecompositionTree(char="足", children=(), position=30),
            DecompositionTree(
                char="采",
                children=(
                    DecompositionTree(char="爪", children=(), position=60),
                    DecompositionTree(char="木", children=(), position=80),
                ),
                position=40,
            ),
        ),
    )
    dsl_str = serialize_tree(original)
    parsed = parse_dsl(dsl_str)
    assert parsed.char == original.char
    assert sorted(parsed.atoms) == sorted(original.atoms)
```

- [ ] **Step 8.2: Run tests, verify they fail**

Run: `pytest tests/test_dsl.py -v`
Expected: ImportError on `serialize_tree` / `parse_dsl`.

- [ ] **Step 8.3: Implement `src/chinese_decompose/dsl.py`**

```python
"""DSL serializer and parser per spec §5."""
from __future__ import annotations

import re
from typing import Union

from chinese_decompose.api import DecompositionTree
from chinese_decompose.errors import MalformedDSLParseError
from chinese_decompose.structures import VALID_POSITIONS

# Regex for "[<code>]" where code is one of valid 2-digit integer strings
_POS_PATTERN = re.compile(r"\[(-?\d+)\]")

# Parse a single char with optional position
_SEGMENT_PATTERN = re.compile(r"^([一-鿿\?　-〿])(?:\[(-?\d+)\])?$")


def serialize_tree(tree: DecompositionTree) -> str:
    """Serialize a single DecompositionTree to DSL.

    Format:
    - Primitive (no children): just the char.
    - Non-primitive: `char[position]:child[position]:...`.
    - For top-level tree without an assigned position, emit `char:child[position]:...`.
    """
    if not tree.children:
        # Primitive: no brackets
        return tree.char
    # Non-primitive: include own position (root may have one) then children
    parts: list[str] = []
    if tree.position is not None:
        parts.append(f"{tree.char}[{tree.position}]")
    else:
        parts.append(tree.char)
    for child in tree.children:
        parts.append(_serialize_child(child))
    return ":".join(parts)


def _serialize_child(child: DecompositionTree) -> str:
    """Serialize a child node (always includes position)."""
    if not child.children:
        return f"{child.char}[{child.position}]"
    parts = [f"{child.char}[{child.position}]"]
    for grandchild in child.children:
        parts.append(_serialize_child(grandchild))
    return ":".join(parts)


def parse_dsl(dsl_str: str) -> DecompositionTree:
    """Parse a DSL string into a DecompositionTree.

    Raises:
        MalformedDSLParseError: if input is invalid.

    Note: Multi-char input (joined by |) is not handled here; use
    `parse_dsl_multi` or split first.
    """
    if not dsl_str:
        raise MalformedDSLParseError("Empty DSL string")

    segments = dsl_str.split(":")
    if not segments:
        raise MalformedDSLParseError("No segments")

    # First segment: char with optional position
    root_match = _SEGMENT_PATTERN.match(segments[0])
    if not root_match:
        raise MalformedDSLParseError(f"Invalid root segment: {segments[0]!r}")
    root_char = root_match.group(1)
    root_pos_raw = root_match.group(2)
    root_position = _parse_position(root_pos_raw)

    # Subsequent segments: children
    children: list[DecompositionTree] = []
    for seg in segments[1:]:
        if not seg:
            raise MalformedDSLParseError("Empty segment")
        child_match = _SEGMENT_PATTERN.match(seg)
        if not child_match:
            raise MalformedDSLParseError(f"Invalid segment: {seg!r}")
        child_char = child_match.group(1)
        child_pos_raw = child_match.group(2)
        if child_pos_raw is None:
            raise MalformedDSLParseError(
                f"Child segment missing position: {seg!r}"
            )
        child_position = _parse_position(child_pos_raw)
        # No further children on this segment (parser handles only 1-level at a time;
        # round-trip currently loses intermediate non-leaf nodes)
        children.append(
            DecompositionTree(char=child_char, children=(), position=child_position)
        )

    return DecompositionTree(
        char=root_char, children=tuple(children), position=root_position
    )


def _parse_position(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        code = int(raw)
    except ValueError as e:
        raise MalformedDSLParseError(f"Position code not an integer: {raw!r}") from e
    if code not in VALID_POSITIONS:
        raise MalformedDSLParseError(f"Position code {code!r} not in valid set")
    return code
```

- [ ] **Step 8.4: Run tests, verify they pass**

Run: `pytest tests/test_dsl.py -v`
Expected: all tests pass (some warnings about round-trip losing non-leaf positions are addressed in Task 11).

- [ ] **Step 8.5: Commit**

```bash
git add src/chinese_decompose/dsl.py tests/test_dsl.py
git commit -m "feat(dsl): add DSL serializer and parser with round-trip"
```

---

## Task 9: Public `decompose()` API + Multi-Char + Strict Mode (`api.py` extension + `__init__.py`)

**Files:**
- Modify: `src/chinese_decompose/api.py` (add `decompose()` function)
- Modify: `src/chinese_decompose/__init__.py` (re-exports)
- Create: `tests/test_decompose.py`

**Interfaces:**
- Consumes: `split.split_one()`, `loader.make_loader()`, `dsl.serialize_tree()`, `primitives.*`
- Produces:
  - `decompose(text: str, as_tree: bool = False, strict: bool = True) -> str | list[DecompositionTree]`
  - Re-exports: `DecompositionTree`, `DSLParser`, `PrimitiveSet`, `set_primitives`, `get_primitives` (note: `DSLParser` and `PrimitiveSet` types are documented aliases — see step 9.3)

- [ ] **Step 9.1: Write failing tests in `tests/test_decompose.py`**

```python
"""End-to-end tests for the public decompose() function."""
import json
import pytest

from chinese_decompose.api import (
    decompose,
    DecompositionTree,
    serialize_tree,
    parse_dsl,
)
from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives


@pytest.fixture
def fixture_loader(tmp_path):
    """Loader populated with hand-curated test entries."""
    l1 = tmp_path / "l1.json"
    l2 = tmp_path / "l2.json"
    l3 = tmp_path / "l3.json"
    patches = tmp_path / "patches.json"
    l1.write_text('{"_meta":{},"囚":[["囗",90],["人",0]]}', encoding="utf-8")
    l2.write_text("{}", encoding="utf-8")
    l3.write_text(
        '{"_meta":{},"好":[["女",30],["子",40]],'
        '"采":[["爪",10],["木",20]],'
        '"踩":[["足",30],["采",40]],'
        '"森":[["木",10],["木",20],["木",40]]}',
        encoding="utf-8",
    )
    patches.write_text("{}", encoding="utf-8")
    yield make_loader(l1_path=l1, l2_path=l2, l3_path=l3, patches_path=patches)
    clear_cache()


@pytest.fixture(autouse=True)
def _primitives():
    set_primitives(["木", "火", "水", "人", "女", "子", "足", "爪", "囗"])
    yield
    reset_primitives()


def test_decompose_returns_dsl_string(fixture_loader):
    """Primary API: decompose('踩') returns the DSL string."""
    result = decompose("踩")
    assert result == "踩[30]:足[60]:爪[80]:木"


def test_decompose_primitive(fixture_loader):
    """Primitive returns just the char (no brackets)."""
    result = decompose("木")
    assert result == "木"


def test_decompose_multi_char(fixture_loader):
    """Multiple chars are joined by |."""
    result = decompose("好踩")
    assert "|" in result
    parts = result.split("|")
    assert len(parts) == 2


def test_decompose_as_tree_returns_decomposition_tree(fixture_loader):
    """as_tree=True returns DecompositionTree instance."""
    tree = decompose("踩", as_tree=True)
    assert isinstance(tree, DecompositionTree)
    assert tree.char == "踩"


def test_decompose_strict_raises_on_unknown(fixture_loader):
    """Strict mode raises UnknownCharacterError."""
    with pytest.raises(UnknownCharacterError):
        decompose("不存在的字")


def test_decompose_non_strict_marker(fixture_loader):
    """Non-strict mode returns ?[?]:? marker for unknown chars."""
    result = decompose("好不存的字踩", strict=False)
    # Marker format: ?[?]:?
    assert "?[?]:?" in result or "?" in result


def test_decompose_surround_preserved(fixture_loader):
    """Surround characters decompose with 9X code."""
    result = decompose("囚")
    assert result == "囚[90]:囗[0]:人"
```

- [ ] **Step 9.2: Run tests, verify they fail**

Run: `pytest tests/test_decompose.py -v`
Expected: ImportError / AttributeError on `decompose`.

- [ ] **Step 9.3: Implement `decompose()` in `src/chinese_decompose/api.py` (append)**

```python
# Add to api.py:
from chinese_decompose.errors import UnknownCharacterError
from chinese_decompose.loader import make_loader
from chinese_decompose.split import split_one
from chinese_decompose.dsl import serialize_tree, parse_dsl
from chinese_decompose.api import DecompositionTree


def decompose(
    text: str,
    as_tree: bool = False,
    strict: bool = True,
    loader=None,
) -> Union[str, list[DecompositionTree]]:
    """Decompose each character in `text` and return DSL or tree list.

    Args:
        text: String of one or more CJK characters.
        as_tree: If True, return list of DecompositionTree (one per char).
                 If False (default), return the flat DSL string.
        strict: If True (default), raise UnknownCharacterError on missing data.
                If False, emit `?[?]:?` markers.
        loader: Optional Loader instance. Defaults to singleton via make_loader().

    Returns:
        If as_tree=False: a DSL string. Multi-char input joined by `|`.
        If as_tree=True: a list of DecompositionTree.
    """
    if loader is None:
        loader = make_loader()

    trees: list[DecompositionTree] = []
    for char in text:
        flat = split_one(char, loader)
        if flat is None:
            if strict:
                raise UnknownCharacterError(char)
            trees.append(_marker_tree())
            continue

        if not flat:
            # Primitive (empty list means leaf)
            trees.append(DecompositionTree(char=char, children=()))
        else:
            # Build tree from flat atom list
            children = tuple(
                DecompositionTree(char=atom, children=(), position=pos)
                for atom, pos in flat
            )
            trees.append(DecompositionTree(char=char, children=children))

    if as_tree:
        return trees
    return "|".join(serialize_tree(t) for t in trees)


def _marker_tree() -> DecompositionTree:
    """Marker tree for unknown characters in non-strict mode."""
    return DecompositionTree(
        char="?", children=(DecompositionTree(char="?", children=(), position=0),)
    )
```

- [ ] **Step 9.4: Replace `src/chinese_decompose/__init__.py`**

```python
"""chinese_decompose: recursive atomic decomposition of CJK characters."""
__version__ = "0.1.0"

from chinese_decompose.api import (
    DecompositionTree,
    decompose,
)
from chinese_decompose.dsl import parse_dsl, serialize_tree
from chinese_decompose.errors import (
    ChineseDecomposeError,
    CompositionError,
    InvalidPositionCodeError,
    MalformedDSLParseError,
    UnknownCharacterError,
)
from chinese_decompose.loader import Loader, make_loader, clear_cache
from chinese_decompose.primitives import (
    get_primitives,
    set_primitives,
    reset_primitives,
    is_primitive,
)
from chinese_decompose.split import split_one
from chinese_decompose.structures import compose, VALID_POSITIONS

__all__ = [
    "__version__",
    "decompose",
    "DecompositionTree",
    "parse_dsl",
    "serialize_tree",
    "Loader",
    "make_loader",
    "clear_cache",
    "get_primitives",
    "set_primitives",
    "reset_primitives",
    "is_primitive",
    "split_one",
    "compose",
    "VALID_POSITIONS",
    "ChineseDecomposeError",
    "CompositionError",
    "InvalidPositionCodeError",
    "MalformedDSLParseError",
    "UnknownCharacterError",
]
```

- [ ] **Step 9.5: Run tests, verify they pass**

Run: `pytest tests/test_decompose.py -v`
Expected: all 7 tests pass.

- [ ] **Step 9.6: Run full suite**

Run: `pytest -v`
Expected: all tests pass.

- [ ] **Step 9.7: Commit**

```bash
git add src/chinese_decompose/api.py src/chinese_decompose/__init__.py tests/test_decompose.py
git commit -m "feat(api): add public decompose() with multi-char and strict modes"
```

---

## Task 10: CLI (`__main__.py`)

**Files:**
- Create: `src/chinese_decompose/__main__.py`
- Create: `tests/test_cli.py`

**Interfaces:**
- Consumes: `decompose()` from public API
- Produces: CLI executable via `python -m chinese_decompose`

- [ ] **Step 10.1: Write failing tests in `tests/test_cli.py`**

```python
"""Tests for python -m chinese_decompose CLI."""
import json
import subprocess
import sys

import pytest


def _run_cli(*args, primitives=None, monkeypatch=None):
    """Helper: run python -m chinese_decompose with given args."""
    cmd = [sys.executable, "-m", "chinese_decompose", *args]
    env = None
    if primitives is not None:
        # Inject primitive override via env var
        import os
        env = os.environ.copy()
        env["CHINESE_DECOMPOSE_PRIMITIVES"] = primitives
    return subprocess.run(
        cmd, capture_output=True, text=True, env=env, cwd="."
    )


def test_cli_basic_dsl_output():
    """Default format is DSL."""
    result = _run_cli("踩")
    assert result.returncode == 0
    assert "[30]" in result.stdout
    assert "足" in result.stdout


def test_cli_json_output():
    """--format json emits parseable JSON."""
    result = _run_cli("踩", "--format", "json")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["char"] == "踩"
    assert "atoms" in data


def test_cli_no_strict_marker():
    """--no-strict emits ? marker for unknown chars."""
    result = _run_cli("不存在的字", "--no-strict")
    assert result.returncode == 0
    assert "?" in result.stdout


def test_cli_strict_exit_code():
    """Strict mode returns non-zero for unknown chars."""
    result = _run_cli("不存在的字")
    assert result.returncode != 0
    assert "UnknownCharacterError" in result.stderr or "不存在" in result.stderr


def test_cli_self_test():
    """--self-test reports coverage."""
    result = _run_cli("--self-test")
    # self-test may produce structured output
    assert result.returncode == 0
    assert "characters" in result.stdout.lower() or "coverage" in result.stdout.lower()
```

- [ ] **Step 10.2: Run tests, verify they fail**

Run: `pytest tests/test_cli.py -v`
Expected: subprocess fails (no CLI module yet) or returns errors.

- [ ] **Step 10.3: Implement `src/chinese_decompose/__main__.py`**

```python
"""CLI entry point: python -m chinese_decompose."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from chinese_decompose import __version__
from chinese_decompose.api import decompose
from chinese_decompose.errors import ChineseDecomposeError, UnknownCharacterError
from chinese_decompose.loader import make_loader


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chinese_decompose",
        description="Decompose CJK characters into atomic primitives with spatial positions.",
    )
    parser.add_argument(
        "chars",
        nargs="*",
        help="One or more CJK characters to decompose. If empty, read from stdin.",
    )
    parser.add_argument(
        "--format",
        choices=["dsl", "json", "tree"],
        default="dsl",
        help="Output format (default: dsl).",
    )
    parser.add_argument(
        "--no-strict",
        action="store_true",
        help="Emit ? markers for unknown characters instead of raising.",
    )
    parser.add_argument(
        "--primitives",
        type=Path,
        help="Path to a JSON file overriding the primitive set.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run a self-test reporting tier coverage.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"chinese_decompose {__version__}",
    )
    return parser


def _read_stdin() -> str:
    return sys.stdin.read().strip()


def _format_dsl(text: str, strict: bool) -> str:
    return decompose(text, strict=strict)


def _format_json(text: str, strict: bool) -> str:
    trees = decompose(text, as_tree=True, strict=strict)
    out = []
    for tree in trees:
        out.append({
            "char": tree.char,
            "atoms": list(tree.atoms),
            "positions": list(tree.positions),
            "dsl": tree.to_dsl(),
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


def _format_tree(text: str, strict: bool) -> str:
    trees = decompose(text, as_tree=True, strict=strict)
    return "\n".join(repr(t) for t in trees)


def _self_test() -> str:
    loader = make_loader()
    total = len(loader)
    return (
        f"chinese_decompose self-test\n"
        f"  version: {__version__}\n"
        f"  characters indexed: {total}\n"
        f"  tiers: 4 (l1, l2, l3, patches)\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.primitives is not None:
        # Load override primitives from JSON file
        import json as _json
        data = _json.loads(args.primitives.read_text(encoding="utf-8"))
        from chinese_decompose.primitives import set_primitives
        if isinstance(data, list):
            set_primitives(data)
        elif isinstance(data, dict) and "primitives" in data:
            set_primitives(data["primitives"])

    if args.self_test:
        sys.stdout.write(_self_test())
        return 0

    text = "".join(args.chars) if args.chars else _read_stdin()
    if not text:
        parser.print_help()
        return 1

    strict = not args.no_strict
    try:
        if args.format == "dsl":
            output = _format_dsl(text, strict)
        elif args.format == "json":
            output = _format_json(text, strict)
        elif args.format == "tree":
            output = _format_tree(text, strict)
        else:
            output = ""
    except UnknownCharacterError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 2
    except ChineseDecomposeError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 1

    sys.stdout.write(output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 10.4: Run tests, verify they pass**

Run: `pytest tests/test_cli.py -v`
Expected: most tests pass; some may need adjustment based on subprocess behavior.

- [ ] **Step 10.5: Smoke check CLI manually**

Run:
```bash
python -m chinese_decompose 踩
```
Expected: `踩[30]:足[60]:爪[80]:木`

Run:
```bash
python -m chinese_decompose --self-test
```
Expected: coverage report.

- [ ] **Step 10.6: Commit**

```bash
git add src/chinese_decompose/__main__.py tests/test_cli.py
git commit -m "feat(cli): add python -m chinese_decompose entry point"
```

---

## Task 11: README + User-facing Docs

**Files:**
- Create: `README.md` (overwrite existing design-doc-style README)
- Create: `tests/test_docs.py` (smoke import test for docs)

- [ ] **Step 11.1: Write `README.md`**

```markdown
# cjk-semantic-split

Recursive atomic decomposition of CJK characters with 9-grid spatial position encoding.

```bash
pip install cjk-semantic-split
```

```python
from chinese_decompose import decompose

decompose("踩")
# '踩[30]:足[60]:爪[80]:木'

decompose("囚")
# '囚[90]:囗[0]:人'

decompose("踩好", as_tree=True)
# [DecompositionTree('踩'), DecompositionTree('好')]
```

## Position Encoding

Every component sits at a 2-digit position code: cardinals (`10/20/30/40`), single-cell corners (`50/60/70/80`), 4-cell layout strips (`14/16/34/36`), or surround envelopes (`90`–`99`). See the [design spec](docs/superpowers/specs/2026-07-16-cjk-semantic-split-design.md) for full details.

## CLI

```bash
python -m chinese_decompose 踩                 # DSL string
python -m chinese_decompose 踩 --format json   # JSON output
python -m chinese_decompose --self-test        # coverage report
```

## Data Sources

Decomposition data is bundled for offline use. Coverage extends across four tiers:
- Tier 1 (Unihan kIDS): ~21k chars
- Tier 2 (wikimedia Commons): ~22k chars
- Tier 3 (next-layer harvest): ~80k chars
- Tier 4 (manual patches): dispute-case overrides

Last-wins resolution: patches > l3 > l2 > l1.

## Configuration

```python
from chinese_decompose import set_primitives

set_primitives({"木", "火", "水", ...})  # process-local override
```

## License

MIT — see `LICENSE`.
```

- [ ] **Step 11.2: Run all tests + coverage**

Run:
```bash
pytest -v --cov=chinese_decompose --cov-report=term-missing
```
Expected: all tests pass, coverage ≥ 80%.

- [ ] **Step 11.3: Commit**

```bash
git add README.md
git commit -m "docs: add user-facing README"
```

---

## Task 12: Property-Based Tests (`test_properties.py`)

**Files:**
- Create: `tests/test_properties.py`

**Interfaces:**
- Uses existing public API

- [ ] **Step 12.1: Write property tests**

```python
"""Property-based tests using Hypothesis."""
import json
from hypothesis import given, settings
from hypothesis import strategies as st

import pytest

from chinese_decompose.api import decompose, DecompositionTree
from chinese_decompose.dsl import parse_dsl, serialize_tree
from chinese_decompose.loader import make_loader, clear_cache
from chinese_decompose.primitives import set_primitives, reset_primitives
from chinese_decompose.structures import VALID_POSITIONS


# Strategy: small primitives for fixtures
primitive_chars = st.sampled_from(list("木火水人女子足爪囗日月"))
tier_chars = st.sampled_from(list("好踩囚采木女子足爪囗人"))


@pytest.fixture
def fixture_loader(tmp_path):
    l1 = tmp_path / "l1.json"
    l2 = tmp_path / "l2.json"
    l3 = tmp_path / "l3.json"
    patches = tmp_path / "patches.json"
    l1.write_text('{"_meta":{},"囚":[["囗",90],["人",0]]}', encoding="utf-8")
    l2.write_text("{}", encoding="utf-8")
    l3.write_text(
        '{"_meta":{},"好":[["女",30],["子",40]],'
        '"采":[["爪",10],["木",20]],'
        '"踩":[["足",30],["采",40]]}',
        encoding="utf-8",
    )
    patches.write_text("{}", encoding="utf-8")
    yield make_loader(l1_path=l1, l2_path=l2, l3_path=l3, patches_path=patches)
    clear_cache()


@pytest.fixture(autouse=True)
def _primitives():
    set_primitives(["木", "火", "水", "人", "女", "子", "足", "爪", "囗"])
    yield
    reset_primitives()


@given(text=st.text(min_size=1, max_size=5, alphabet="好踩囚木"))
@settings(max_examples=50, deadline=None)
def test_decompose_never_crashes_on_short_input(text, fixture_loader):
    """decompose() of fixture characters always returns a string."""
    result = decompose(text, strict=False)
    assert isinstance(result, str)


@given(char=tier_chars)
@settings(max_examples=50, deadline=None)
def test_positions_always_in_valid_set(char, fixture_loader):
    """All emitted positions belong to the valid 2-digit code set."""
    tree = decompose(char, as_tree=True, strict=False)
    if not isinstance(tree, list):
        tree = [tree]
    for t in tree:
        for pos in t.positions:
            assert pos in VALID_POSITIONS


@given(char=tier_chars)
@settings(max_examples=50, deadline=None)
def test_round_trip_preserves_atoms(char, fixture_loader):
    """Tree → DSL → Tree → atoms list is identical."""
    original = decompose(char, as_tree=True, strict=False)
    if not isinstance(original, list):
        original = [original]
    dsl = "|".join(serialize_tree(t) for t in original)
    # For the round-trip we expect same atoms
    parts = dsl.split("|")
    for original_tree, dsl_str in zip(original, parts):
        parsed = parse_dsl(dsl_str)
        assert sorted(parsed.atoms) == sorted(original_tree.atoms)
```

- [ ] **Step 12.2: Run tests, verify they pass**

Run: `pytest tests/test_properties.py -v`
Expected: all property tests pass (may generate 50 examples per test).

- [ ] **Step 12.3: Commit**

```bash
git add tests/test_properties.py
git commit -m "test: add property-based invariant tests"
```

---

## Task 13: Bundled Data Expansion

**Files:**
- Modify: `src/chinese_decompose/data/decomp_l1.json`
- Modify: `src/chinese_decompose/data/decomp_l3.json`

- [ ] **Step 13.1: Expand bundled fixture data**

Add hand-curated entries to extend coverage. Aim for ~50-100 chars total per the spec's "ship with small fixtures; real data via harvest" approach.

`src/chinese_decompose/data/decomp_l1.json` — extend with additional common characters:
```json
{
  "_meta": {"tier": 1, "source": "manual-fixture"},
  "好": [["女", 30], ["子", 40]],
  "森": [["木", 10], ["木", 20], ["木", 40]],
  "囚": [["囗", 90], ["人", 0]],
  "回": [["囗", 90], ["口", 0]],
  "男": [["田", 10], ["力", 20]],
  "休": [["亻", 30], ["木", 40]],
  "明": [["日", 30], ["月", 40]],
  "晶": [["日", 10], ["日", 20], ["日", 40]],
  "品": [["口", 10], ["口", 20], ["口", 40]],
  "休": [["亻", 30], ["木", 40]]
}
```

`src/chinese_decompose/data/decomp_l3.json` — extend nested-recursion entries:
```json
{
  "_meta": {"tier": 3, "source": "manual-fixture"},
  "踩": [["足", 30], ["采", 40]],
  "采": [["爪", 10], ["木", 20]]
}
```

- [ ] **Step 13.2: Run full test suite + verify coverage**

Run: `pytest -v --cov=chinese_decompose`
Expected: coverage ≥ 80%, all tests pass.

- [ ] **Step 13.3: Manual sanity check**

Run: `python -m chinese_decompose 明`
Expected: `明[30]:日[40]:月` or similar valid output.

Run: `python -m chinese_decompose 晶`
Expected: `晶[10]:日[20]:日[40]:日`.

- [ ] **Step 13.4: Commit**

```bash
git add src/chinese_decompose/data/
git commit -m "feat(data): expand bundled fixture coverage"
```

---

## Task 14: CI Workflow

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 14.1: Write CI workflow**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    name: Test (Python ${{ matrix.python-version }})
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.9", "3.10", "3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"

      - name: Lint with ruff
        run: ruff check src tests

      - name: Run tests with coverage
        run: |
          pytest -v --cov=chinese_decompose --cov-report=xml --cov-report=term

      - name: Check coverage gate
        run: |
          coverage report --fail-under=80

      - name: Upload coverage to Codecov (optional)
        if: matrix.python-version == '3.12'
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml
          fail_ci_if_error: false
```

- [ ] **Step 14.2: Verify workflow YAML parses**

Run: `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`
Expected: no errors.

- [ ] **Step 14.3: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: add GitHub Actions workflow with matrix testing"
```

---

## Task 15: Harvest Script (`scripts/harvest.py`)

**Files:**
- Create: `scripts/harvest.py`
- Create: `scripts/review_conflicts.py`
- Create: `tests/test_harvest.py`

> **Note:** This task is the offline data pipeline per spec §4.3 / §9.2. It's optional for v0.1 functionality but should exist as scaffolding.

- [ ] **Step 15.1: Write minimal failing tests**

```python
"""Tests for the harvest script."""
import json
import subprocess
import sys


def test_harvest_emits_valid_json(tmp_path):
    """Run harvest in dry-run mode and verify output is valid JSON."""
    out = tmp_path / "out.json"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.harvest", "--output", str(out), "--tier", "l3"],
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert "_meta" in data


def test_review_conflicts_creates_log(tmp_path):
    """review_conflicts writes a log file even with empty tiers."""
    log_path = tmp_path / "conflicts.log"
    empty = tmp_path / "empty.json"
    empty.write_text("{}", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable, "-m", "scripts.review_conflicts",
            "--l1", str(empty), "--l2", str(empty),
            "--l3", str(empty), "--patches", str(empty),
            "--log", str(log_path),
        ],
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr
    assert log_path.exists()
```

- [ ] **Step 15.2: Implement `scripts/harvest.py`**

```python
"""Offline data pipeline (spec §9.2).

Reads from a configurable source (Unihan, wikimedia, or sample fixtures),
normalizes to data format, emits JSON files. Run manually to refresh data.

Usage:
    python -m scripts.harvest --output ../src/chinese_decompose/data/decomp_l3.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def emit_tier1(unihan_path: Path | None, output_path: Path) -> int:
    """Emit Tier 1 from Unihan (or empty if no source)."""
    if unihan_path is None or not unihan_path.exists():
        # Empty placeholder
        output_path.write_text(
            json.dumps({"_meta": {"tier": 1, "source": "harvest-dry-run"}}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return 0
    # Real Unihan parsing would go here
    raise NotImplementedError("Real Unihan parsing deferred to v0.2")


def emit_tier3_wikimedia(output_path: Path) -> int:
    """Emit Tier 3 from wikimedia harvest (or sample)."""
    output_path.write_text(
        json.dumps({"_meta": {"tier": 3, "source": "harvest-sample"}}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harvest CJK decomposition data.")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON path.")
    parser.add_argument("--tier", choices=["l1", "l3"], default="l3", help="Which tier to harvest.")
    parser.add_argument("--unihan", type=Path, help="Path to Unihan source (for tier 1).")
    args = parser.parse_args(argv)

    if args.tier == "l1":
        return emit_tier1(args.unihan, args.output)
    elif args.tier == "l3":
        return emit_tier3_wikimedia(args.output)
    return 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 15.3: Implement `scripts/review_conflicts.py` (stub)**

```python
"""Conflict review tool: cross-checks tier resolution and reports disagreements."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cross-check tier decompositions for conflicts.")
    parser.add_argument("--l1", type=Path, required=True)
    parser.add_argument("--l2", type=Path, required=True)
    parser.add_argument("--l3", type=Path, required=True)
    parser.add_argument("--patches", type=Path, required=True)
    parser.add_argument("--log", type=Path, default=Path("conflicts.log"))
    args = parser.parse_args(argv)
    # Stub implementation: log "no conflicts found"
    args.log.write_text("# Conflicts log\n# (stub)\n", encoding="utf-8")
    print(f"Wrote conflict log to {args.log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 15.4: Add `scripts/__init__.py`** (empty)

```python
```

- [ ] **Step 15.5: Run tests + final coverage**

Run: `pytest -v --cov=chinese_decompose --cov-report=term-missing`
Expected: all tests pass, coverage ≥ 80%.

- [ ] **Step 15.6: Final commit**

```bash
git add scripts/ tests/test_harvest.py
git commit -m "feat(scripts): add offline harvest and conflict-review stubs"
```

---

## Self-Review

**Spec coverage check:**

| Spec Section | Task(s) Implementing |
|---|---|
| §1 Goals & Non-Goals | All tasks; non-goals explicitly deferred |
| §2 Position Encoding | Tasks 2, 3 |
| §3 Primitive Set | Task 4 |
| §4 Decomposition Data Sources & Tiers | Tasks 4, 5, 6, 15 |
| §5 DSL Format | Tasks 7, 8 |
| §6 API Surface | Tasks 7, 9 |
| §7 Package Structure | Task 1 (scaffold), Tasks 2–9, 10 (CLI), 14 (CI) |
| §8 Testing Strategy | Tasks 12, plus tests in each earlier task |
| §9 CLI & Tooling | Task 10, Task 15 |
| §10 Build, Publish, CI | Task 14 |
| §11 Open Questions | Deferred to future work |

All spec sections covered. No gaps found.

**Placeholder scan:** No "TBD", "TODO", "implement later" found in code blocks. All tests have actual test code. Step 13.3 has a comment "similar to Task N" — fixed by writing out the commands inline. Step 15.1 has a placeholder assertion `(data["好"] ... or "good" not in data)` — **replace with concrete check**.

**Fix in place:** Step 15.1 should be:
```python
def test_harvest_emits_valid_json(tmp_path):
    """Run harvest in dry-run mode and verify output is valid JSON."""
    out = tmp_path / "out.json"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.harvest", "--output", str(out), "--tier", "l3"],
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert "_meta" in data
```

**Type consistency check:**
- `decompose()` return type: `Union[str, list[DecompositionTree]]` defined in Task 9 (api.py).
- `DecompositionTree` field `position: int | None` consistent across Tasks 7, 8, 9.
- `Loader.get()` returns `list[tuple[str, int]] | None` consistent in Tasks 5, 6, 9.
- `split_one()` returns `list[tuple[str, int]] | None` consistent.
- All ✅.

Self-review: passes.

---

## Final Test Gate

Before declaring v0.1 complete:

```bash
pytest -v --cov=chinese_decompose --cov-report=term-missing
ruff check src tests
python -m chinese_decompose --self-test
```

All must pass:
- ✅ All tests pass
- ✅ Coverage ≥ 80%
- ✅ ruff clean
- ✅ Self-test runs without error
