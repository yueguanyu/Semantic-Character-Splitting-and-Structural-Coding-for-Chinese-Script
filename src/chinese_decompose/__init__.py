"""chinese_decompose: recursive atomic decomposition of 汉字 (Chinese characters)."""
__version__ = "0.4.0"

from chinese_decompose.api import (
    DecompositionTree,
    decompose,
    read_structure,
)
from chinese_decompose.dsl import parse_dsl, serialize_tree
from chinese_decompose.errors import (
    ChineseDecomposeError,
    CompositionError,
    InvalidPositionCodeError,
    MalformedDSLParseError,
    UnknownCharacterError,
)
from chinese_decompose.loader import Loader, clear_cache, make_loader
from chinese_decompose.primitives import (
    get_primitives,
    is_primitive,
    reset_primitives,
    set_primitives,
)
from chinese_decompose.split import split_one
from chinese_decompose.structures import VALID_POSITIONS, compose

__all__ = [
    "__version__",
    "decompose",
    "read_structure",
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
