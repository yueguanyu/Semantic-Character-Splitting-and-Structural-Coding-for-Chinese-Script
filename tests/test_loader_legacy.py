import warnings
import pytest
from chinese_decompose.loader import make_loader, clear_cache


@pytest.fixture
def legacy_only(tmp_path):
    """No per-script files; only bundled-style legacy files."""
    base = tmp_path
    files = {
        "decomp_l1.txt": "# legacy\n好\t好 [30]:女 [40]:子\n",
        "decomp_l2.txt": "# empty\n",
        "decomp_l3.txt": "# empty\n",
        "decomp_patches.txt": "# empty\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")
    clear_cache()
    yield base
    clear_cache()


def test_loader_falls_back_to_legacy_with_warning(legacy_only):
    """When no per-script files exist, loader reads legacy and warns once."""
    base = legacy_only
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        loader = make_loader(
            script="zh-Hans",
            patches_path=base / "decomp_patches.txt",
        )
    deprecation = [
        w for w in caught if issubclass(w.category, DeprecationWarning)
    ]
    assert deprecation, "expected a DeprecationWarning"
    assert loader.get("好") == [("女", 30), ("子", 40)]
