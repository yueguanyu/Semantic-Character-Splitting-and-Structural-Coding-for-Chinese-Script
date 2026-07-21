"""chinese_decompose: recursive atomic decomposition of 汉字 (Chinese characters)."""
__version__ = "0.5.1"

from chinese_decompose.api import (
    DecompositionTree,
    decompose,
    read_structure,
)
from chinese_decompose.codec import decode as decode_codec, encode as encode_codec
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
    get_primitive_by_id,
    get_primitive_id,
    get_primitives,
    is_primitive,
    list_primitives,
    list_primitives_with_ids,
    reset_primitives,
    set_primitives,
)
from chinese_decompose.split import split_one
from chinese_decompose.structures import VALID_POSITIONS, compose

__all__ = [
    "__version__",
    "decode_codec",
    "decompose",
    "encode_codec",
    "get_primitive_by_id",
    "get_primitive_id",
    "list_primitives",
    "list_primitives_with_ids",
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
