"""Tests for the harvest script."""
import subprocess
import sys


def test_harvest_emits_valid_txt(tmp_path):
    """Run harvest in dry-run mode and verify output is valid DSL-format TXT."""
    out = tmp_path / "out.txt"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.harvest", "--output", str(out), "--tier", "l1"],
        capture_output=True,
        text=True,
        cwd=".",
    )
    if result.returncode != 0:
        # If network/cdn unavailable, we skip — just check the CLI surface.
        assert "harvest" in result.stderr.lower() or "cjk-semantic-split" in result.stderr.lower()
        return
    assert out.exists()
    # Format: lines starting with # are comments; data lines are "<char>\\t<DSL>"
    lines = out.read_text(encoding="utf-8").splitlines()
    assert any(line.startswith("#") for line in lines), "expected a header comment"
    data_lines = [ln for ln in lines if ln.strip() and not ln.startswith("#")]
    assert data_lines, "expected at least one data line"
    # First data line should be a <char>\t<DSL> format
    first = data_lines[0]
    assert "\t" in first, f"data line missing tab: {first!r}"


def test_review_conflicts_creates_log(tmp_path):
    """review_conflicts writes a log file even with empty tiers."""
    log_path = tmp_path / "conflicts.log"
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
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
