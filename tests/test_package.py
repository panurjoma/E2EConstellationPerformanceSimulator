"""Smoke test keeping the test pipeline meaningful until real modules land."""

import e2eps


def test_package_is_importable_and_versioned() -> None:
    assert e2eps.__version__
