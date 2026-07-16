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
