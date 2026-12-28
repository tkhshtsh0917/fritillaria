"""LibreOffice is told where the fonts are on macOS only, and never against the caller's own setting."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree

import pytest

from fritillaria.fonts import font_settings


def test_macos_gets_a_font_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.delenv("FONTCONFIG_FILE", raising=False)
    path = font_settings(tmp_path)["FONTCONFIG_FILE"]

    assert "/System/Library/Fonts" in [e.text for e in ElementTree.parse(path).getroot().iter("dir")]


def test_own_setting_of_the_caller_is_kept(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.setenv("FONTCONFIG_FILE", "/own/fonts.conf")

    assert font_settings(tmp_path) == {}


def test_other_systems_are_left_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.delenv("FONTCONFIG_FILE", raising=False)

    assert font_settings(tmp_path) == {}
    assert list(tmp_path.iterdir()) == []
