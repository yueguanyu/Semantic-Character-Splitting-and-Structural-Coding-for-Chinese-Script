import re
import pathlib

import chinese_decompose


def test_version_is_0_3_0():
    assert chinese_decompose.__version__ == "0.3.0"


def test_pyproject_version_matches():
    pyproject = pathlib.Path(__file__).resolve().parent.parent / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    m = re.search(r'version\s*=\s*"([^"]+)"', text)
    assert m and m.group(1) == "0.3.0"
