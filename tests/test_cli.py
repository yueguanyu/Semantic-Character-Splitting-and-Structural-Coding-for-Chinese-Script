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
    result = _run_cli("踩", "--format", "dsl")
    assert result.returncode == 0
    assert "踩 [30]" in result.stdout
    assert "足 [60]" in result.stdout


def test_cli_default_is_json():
    """Default format is JSON."""
    result = _run_cli("踩")
    assert result.returncode == 0
    # JSON output is parseable
    import json as _json
    data = _json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["char"] == "踩"


def test_cli_json_output():
    """--format json emits parseable JSON."""
    result = _run_cli("踩", "--format", "json")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    # JSON output is a list of trees; first entry has the char
    assert isinstance(data, list)
    assert data[0]["char"] == "踩"
    assert "atoms" in data[0]


def test_cli_no_strict_marker():
    """--no-strict emits ? marker for unknown chars."""
    result = _run_cli("不存在的字", "--no-strict")
    assert result.returncode == 0
    assert "?" in result.stdout


def test_cli_strict_exit_code():
    """Strict mode returns non-zero for unknown chars."""
    result = _run_cli("不存在的字")
    assert result.returncode != 0
    assert "UnknownCharacterError" in result.stderr or "不存在" in result.stderr


def test_cli_self_test():
    """--self-test reports coverage."""
    result = _run_cli("--self-test")
    assert result.returncode == 0
    assert "characters" in result.stdout.lower() or "coverage" in result.stdout.lower()
