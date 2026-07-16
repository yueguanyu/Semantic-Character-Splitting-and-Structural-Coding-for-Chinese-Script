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
