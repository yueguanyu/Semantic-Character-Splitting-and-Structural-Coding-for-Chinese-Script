"""Tests for the harvest script."""
import json
import subprocess
import sys


def test_harvest_emits_valid_json(tmp_path):
    """Run harvest in dry-run mode and verify output is valid JSON."""
    out = tmp_path / "out.json"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.harvest", "--output", str(out), "--tier", "l3"],
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert "_meta" in data


def test_review_conflicts_creates_log(tmp_path):
    """review_conflicts writes a log file even with empty tiers."""
    log_path = tmp_path / "conflicts.log"
    empty = tmp_path / "empty.json"
    empty.write_text("{}", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable, "-m", "scripts.review_conflicts",
            "--l1", str(empty), "--l2", str(empty),
            "--l3", str(empty), "--patches", str(empty),
            "--log", str(log_path),
        ],
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr
    assert log_path.exists()
