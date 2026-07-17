"""Script taxonomy for partitioned decomposition data."""
from __future__ import annotations


VALID_SCRIPTS: frozenset[str] = frozenset({"zh-Hans", "zh-Hant", "cjk-ext"})
DEFAULT_SCRIPT: str = "zh-Hans"


def normalize_script(value: str | None) -> str:
    """Resolve `value` to a known script tag.

    Args:
        value: `None`, a known script tag, or any other string.

    Returns:
        `DEFAULT_SCRIPT` if `value is None`; the value itself if it is in
        `VALID_SCRIPTS`.

    Raises:
        ValueError: if `value` is a non-None string not in `VALID_SCRIPTS`.
    """
    if value is None:
        return DEFAULT_SCRIPT
    if value not in VALID_SCRIPTS:
        raise ValueError(
            f"script={value!r} not in valid set {sorted(VALID_SCRIPTS)}"
        )
    return value
