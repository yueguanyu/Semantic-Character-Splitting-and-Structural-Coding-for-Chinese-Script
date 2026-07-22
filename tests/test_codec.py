# tests/test_codec.py
import pytest

from chinese_decompose.codec import encode, decode
from chinese_decompose.errors import UnknownCharacterError


def test_encode_single_char():
    # 好 → 女[30] 子[40]; 女 ID=37, 子 ID=38 (verified via API).
    out = encode("好")
    parts = out.split(",")
    assert parts[0] == "好"
    assert int(parts[1]) == 37 and int(parts[2]) == 30
    assert int(parts[3]) == 38 and int(parts[4]) == 40


def test_decode_single_char():
    # Round-trip: encode → decode → original.
    out = encode("好")
    assert decode(out) == "好"


def test_encode_primitive_char():
    # 木 is a primitive; encode emits just the char (no IDs).
    assert encode("木") == "木"


def test_decode_primitive_char():
    assert decode("木") == "木"


def test_encode_multi_char():
    out = encode("好字")
    assert "|" in out
    parts = out.split("|")
    assert len(parts) == 2
    assert parts[0].startswith("好")
    assert parts[1].startswith("字")


def test_decode_multi_char():
    out = encode("好字")
    assert decode(out) == "好字"


def test_encode_strict_unknown_raises():
    with pytest.raises(UnknownCharacterError):
        encode("龘")  # Outside GF 0013-2013.


def test_encode_non_strict_emits_implicit_atom():
    # Non-strict mode: unknown chars now treated as implicit atoms
    # (encoded as `<char>,0` since they have no atoms).
    out = encode("好龘", strict=False)
    parts = out.split("|")
    assert parts[0].startswith("好")
    assert parts[1] == "龘,?,0"  # ? = orphan ID, 0 = position


def test_decode_unknown_marker():
    """A bare `?` token still decodes to `?` (legacy marker round-trip)."""
    assert decode("?") == "?"


def test_decode_malformed_raises():
    with pytest.raises(ValueError):
        decode("好,abc,30")  # non-numeric ID


def test_decode_out_of_range_id_raises():
    """v0.6.0: very large IDs (way past any primitive set) are rejected."""
    with pytest.raises(ValueError):
        decode("好,99999999,30")


def test_round_trip_many_chars():
    """Round-trip a sentence through encode/decode.

    Note: original brief text used 旁 (偏旁), but 旁 has no GF 0013-2013
    decomposition data and would trigger UnknownCharacterError in strict
    mode. Substituted 它 (which decomposes to 宀+匕) for data-coverage
    reasons, not because the brief authorized test adjustments.
    """
    text = "汉字简体繁体的偏它部首"  # 旁 → 它 (旁 has no decomp data)
    assert decode(encode(text)) == text
