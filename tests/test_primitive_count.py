"""v0.6.0: primitives_*.txt files are now 214 Kangxi + data-driven atoms."""
import pathlib

from chinese_decompose import list_primitives

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"


def test_primitives_hans_count():
    n = len(list_primitives(script="zh-Hans"))
    assert n >= 214, f"Hans primitives should include all 214 Kangxi; got {n}"
    assert n == 939, f"Hans primitives should be 939 (214 Kangxi + 725 data atoms); got {n}"


def test_primitives_hant_count():
    n = len(list_primitives(script="zh-Hant"))
    assert n == 939, f"Hant primitives should be 939; got {n}"


def test_primitives_cjk_ext_file_absent():
    """v0.3.x: cjk-ext partition files removed."""
    assert not (DATA / "primitives_cjk-ext.txt").exists()
