"""What the installed package says about itself."""

from __future__ import annotations

from importlib.metadata import version

import fritillaria


def test_version_agrees_with_the_package_metadata() -> None:
    assert fritillaria.__version__ == version("fritillaria")


def test_every_public_name_exists() -> None:
    assert all(hasattr(fritillaria, name) for name in fritillaria.__all__)
