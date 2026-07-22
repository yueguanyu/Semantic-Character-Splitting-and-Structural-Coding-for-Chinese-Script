"""Smoke tests: package imports cleanly."""


def test_package_imports():
    """Verify the package and version are importable."""
    import chinese_decompose

    assert chinese_decompose.__version__ == "0.6.0"


def test_pytest_runs():
    """Sanity check: pytest discovers and runs this test."""
    assert True
