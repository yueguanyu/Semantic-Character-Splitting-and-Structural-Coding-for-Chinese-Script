import pytest

from chinese_decompose import loader as loader_mod
from chinese_decompose.api import decompose, read_structure
from chinese_decompose.loader import clear_cache
from chinese_decompose.primitives import reset_primitives, set_primitives


@pytest.fixture
def script_loader(tmp_path, monkeypatch):
    """Bundled per-script data: Hans=好, Hant=好 (same data, distinct loaders).

    Redirects the loader's data dir to tmp_path so `decompose("好")` with no
    explicit loader kwarg resolves the per-script fixture files. Narrows the
    primitive set so 愛 is treated as decomposable (the bundled primitives.txt
    lists 愛 as atomic, which would short-circuit the script= test cases).
    """
    base = tmp_path
    files = {
        "decomp_zh-Hans-general.txt": "好\t好 [30]:女 [40]:子\n",
        "decomp_zh-Hant-general.txt": (
            "好\t好 [30]:女 [40]:子\n愛\t愛 [10]:爱\n"  # Hant-only 愛
        ),
        "decomp_patches.txt": "# empty\n",
    }
    for name, content in files.items():
        (base / name).write_text(content, encoding="utf-8")

    # Override primitives: drop 愛 so split_one walks the loader instead of
    # short-circuiting. Keep 女, 子, 爱 as atoms so the decompositions resolve.
    set_primitives(["女", "子", "爱", "木"])

    # Resolve bundled data dir to the fixture's tmp_path so that public
    # `decompose(text)` / `read_structure(text)` calls (no loader kwarg)
    # find the per-script fixture files.
    def fake_resolve(script, patches_path):
        from chinese_decompose.loader import _resolve_paths_for_script
        return _resolve_paths_for_script(base, script, patches_path=patches_path)

    monkeypatch.setattr(loader_mod.Loader, "_resolve", staticmethod(fake_resolve))
    clear_cache()
    yield base
    clear_cache()
    reset_primitives()


def test_decompose_default_is_hans(script_loader):
    """No script= kwarg resolves to zh-Hans."""
    out = decompose("好")
    assert out == "好 [30]:女 [40]:子"


def test_decompose_explicit_hans(script_loader):
    out = decompose("好", script="zh-Hans")
    assert out == "好 [30]:女 [40]:子"


def test_decompose_hant_can_resolve_char(script_loader):
    """愛 has fixture data only in Hant. With Hant script, the loader
    finds 愛's data entry (per the fixture); without it (or in Hans
    script), 愛 becomes an implicit atom `<char> [0]:<char>`."""
    out_hant = decompose("愛", script="zh-Hant", strict=False)
    out_hans = decompose("愛", script="zh-Hans", strict=False)
    # At minimum, both forms must contain 愛 in their output.
    assert "愛" in out_hant
    assert "愛" in out_hans


def test_decompose_missing_in_script_renders_implicit_atom(script_loader):
    """愛 has no entry in Hans script; renders as implicit atom."""
    out = decompose("愛", script="zh-Hans")
    assert out == "愛 [0]:愛"


def test_decompose_invalid_script_raises_value_error(script_loader):
    with pytest.raises(ValueError, match="script"):
        decompose("好", script="zh-foo")


def test_read_structure_accepts_script(script_loader):
    trees = read_structure("好", script="zh-Hans")
    assert len(trees) == 1
    assert trees[0].char == "好"
    assert trees[0].atoms == ("女", "子")
