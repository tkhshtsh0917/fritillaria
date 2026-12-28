"""Tracked changes are accepted; drawings that share a tag name are left alone."""

from __future__ import annotations

import zipfile
from pathlib import Path

import docx
import pytest
from docx.oxml import parse_xml

import fritillaria
from fritillaria.revisions import accept_revisions

WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _change(kind: str, text: str) -> object:
    tag = "delText" if kind in ("del", "moveFrom") else "t"

    return parse_xml(
        f'<w:{kind} xmlns:w="{WORD}" w:id="1" w:author="x"><w:r><w:{tag}>{text}</w:{tag}></w:r></w:{kind}>'
    )


def _save(path: Path, *changes: object) -> Path:
    document = docx.Document()
    paragraph = document.add_paragraph("納期 ")

    for change in changes:
        paragraph._p.append(change)

    document.save(str(path))

    return path


def test_new_wording_replaces_old(soffice: str, tmp_path: Path) -> None:
    path = _save(tmp_path / "a.docx", _change("del", "2026/12/27"), _change("ins", "2027/1/1"))
    document = fritillaria.read(path)

    assert "納期 2027/1/1" in document.pages[0]
    assert "2026/12/27" not in document.pages[0]
    assert document.notices == ["2 tracked change(s) accepted"]


def test_outline_of_a_drawing_is_not_a_tracked_change(tmp_path: Path) -> None:
    outline = parse_xml(f'<a:path xmlns:a="{DRAWING}"><a:moveTo><a:pt x="0" y="0"/></a:moveTo></a:path>')
    source, target = _save(tmp_path / "a.docx", outline), tmp_path / "b.docx"

    assert accept_revisions(source, target) == 0
    assert b"moveTo" in _story(target)


def _story(path: Path) -> bytes:
    with zipfile.ZipFile(path) as package:
        return package.read("word/document.xml")


def test_unsupported_type_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unsupported file type: .pdf"):
        fritillaria.read(tmp_path / "a.pdf")


def test_damaged_file_is_reported(soffice: str, tmp_path: Path) -> None:
    path = tmp_path / "broken.docx"
    path.write_bytes(b"PK\x03\x04 not a real archive")

    with pytest.raises(fritillaria.ConversionError, match="broken.docx is damaged"):
        fritillaria.read(path)
