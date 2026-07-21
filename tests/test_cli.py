"""Tests for python -m chinese_decompose CLI."""
import json
import os
import subprocess
import sys

import pytest


def _run_cli(*args, primitives=None):
    """Helper: run python -m chinese_decompose with given args."""
    cmd = [sys.executable, "-m", "chinese_decompose", *args]
    env = None
    if primitives is not None:
        env = os.environ.copy()
        env["CHINESE_DECOMPOSE_PRIMITIVES"] = primitives
    return subprocess.run(
        cmd, capture_output=True, text=True, env=env, cwd="."
    )


def test_cli_basic_dsl_output():
    """--format dsl emits human-readable DSL with spaces."""
    result = _run_cli("字", "--format", "dsl")
    assert result.returncode == 0
    assert "字 [10]" in result.stdout
    assert "宀 [20]" in result.stdout


def test_cli_default_is_json():
    """Default format is JSON."""
    result = _run_cli("字")
    assert result.returncode == 0
    # JSON output is parseable
    import json as _json
    data = _json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["char"] == "字"


def test_cli_json_output():
    """--format json emits parseable JSON."""
    result = _run_cli("字", "--format", "json")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    # JSON output is a list of trees; first entry has the char
    assert isinstance(data, list)
    assert data[0]["char"] == "字"
    assert "atoms" in data[0]


def test_cli_unknown_renders_implicit_atom():
    """Unknown char now renders as implicit atom (v0.5.1), not ? marker."""
    result = _run_cli(UNKNOWN_CHAR, "--no-strict", "--format", "dsl")
    assert result.returncode == 0
    assert f"{UNKNOWN_CHAR} [0]:{UNKNOWN_CHAR}" in result.stdout


def test_cli_implicit_atom_default():
    """Default strict=False-friendly behavior: unknown char as implicit atom."""
    result = _run_cli(UNKNOWN_CHAR, "--format", "dsl")
    assert result.returncode == 0
    assert f"{UNKNOWN_CHAR} [0]:{UNKNOWN_CHAR}" in result.stdout


def test_cli_self_test():
    """--self-test reports coverage."""
    result = _run_cli("--self-test")
    assert result.returncode == 0
    assert "characters" in result.stdout.lower() or "coverage" in result.stdout.lower()


# --- Task 6: --script flag tests ---

UNKNOWN_CHAR = "⾍"  # Kangxi Radical (U+2F8D), absent from bundled harvest.


def test_cli_script_default_is_hans():
    """--script defaults to zh-Hans; same output whether flag passed or not."""
    a = _run_cli("好", "--format", "dsl")
    b = _run_cli("好", "--format", "dsl", "--script", "zh-Hans")
    assert a.stdout == b.stdout


def test_cli_script_hant():
    """--script zh-Hant resolves via Hant partition."""
    r = _run_cli("好", "--format", "dsl", "--script", "zh-Hant")
    assert r.returncode == 0
    assert "好" in r.stdout


def test_cli_invalid_script_exits_nonzero():
    """Invalid --script value is rejected by argparse."""
    r = _run_cli("好", "--script", "zh-foo")
    assert r.returncode != 0
