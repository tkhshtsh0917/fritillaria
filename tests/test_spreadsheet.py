"""What a person sees comes out at its address, and nothing that is hidden does."""

from __future__ import annotations

import json
import shutil
import zipfile
from dataclasses import asdict
from pathlib import Path

import pytest
import xlsxwriter

import fritillaria
from fritillaria.libreoffice import convert

pytestmark = pytest.mark.usefixtures("soffice")


@pytest.fixture(scope="module")
def document(form: Path) -> fritillaria.Document:
    return fritillaria.read(form)


@pytest.mark.parametrize(
    ("ref", "text"),
    [
        ("C5", "見出し"),
        ("C9", "結合"),
        ("H10", "結合の右"),
        ("B12", "縦の結合"),
        ("C16", "3,777千円"),
        ("C17", "令和8年11月28日"),
        ("G20", "1,234,567,890"),
        ("C23", "箱の文字"),
    ],
)
def test_displayed_value_keeps_its_address(document: fritillaria.Document, ref: str, text: str) -> None:
    cells = {cell.ref: cell.text for cell in document.sheets[0].cells}

    assert cells[ref] == text


@pytest.mark.parametrize(
    "secret", ["隠し行の値", "隠し列の値", "隠しシートの値", "隠しシート", "12345,", "作成者の名前"]
)
def test_hidden_content_does_not_come_out(document: fritillaria.Document, secret: str) -> None:
    everything = json.dumps(asdict(document), ensure_ascii=False).replace("1,234,567,890", "")

    assert secret not in everything
    assert "12345" not in everything


def test_left_out_parts_are_announced(document: fritillaria.Document) -> None:
    assert document.notices == ["1 hidden sheet(s) left out", "発注書: hidden rows or columns left out"]


def test_empty_sheet_is_kept(document: fritillaria.Document) -> None:
    assert [(s.name, bool(s.cells)) for s in document.sheets] == [("発注書", True), ("空のシート", False)]


def test_markdown_marks_struck_text_and_escapes_bars(document: fritillaria.Document) -> None:
    text = fritillaria.to_markdown(document)

    assert "~~取り消し~~" in text
    assert "改行 あり \\| 縦棒" in text
    assert "内部のコメント" not in text
    assert "> 内部のコメント" in fritillaria.to_markdown(document, comments=True)


def test_old_format_gives_the_same_cells(form: Path, document: fritillaria.Document, tmp_path: Path) -> None:
    old = fritillaria.read(convert(form, "xls", tmp_path / "xls")[0])

    def grid(result: fritillaria.Document) -> list[tuple[str, str]]:
        return [(c.ref, c.text) for c in result.sheets[0].cells if not c.from_shape]

    assert grid(old) == grid(document)
    # Shapes lose their cell anchor in this format, so the text may end up after the table instead of in it.
    assert "箱の文字" in fritillaria.to_markdown(old)


def test_input_is_not_changed(form: Path, tmp_path: Path) -> None:
    copy = tmp_path / "名前に 空白.xlsx"
    shutil.copy(form, copy)
    before = copy.read_bytes()
    fritillaria.read(copy)

    assert copy.read_bytes() == before
    assert list(tmp_path.iterdir()) == [copy]


def test_boxes_are_joined_only_on_request(tmp_path: Path) -> None:
    path = tmp_path / "boxes.xlsx"
    book = xlsxwriter.Workbook(path)
    sheet = book.add_worksheet()
    sheet.set_column(0, 20, 2.2)

    for col, letter in enumerate("PO-2697"):
        sheet.write_string(0, col, letter)
        sheet.write_number(1, col, col + 1)

    book.close()

    assert len(fritillaria.read(path).sheets[0].cells) == 14
    assert [c.text for c in fritillaria.read(path, join_boxes=True).sheets[0].cells] == ["PO-2697", *"1234567"]


def test_circles_are_announced(tmp_path: Path) -> None:
    path = tmp_path / "circle.xlsx"
    book = xlsxwriter.Workbook(path)
    sheet = book.add_worksheet("様式")
    sheet.write("A1", "請負 ・ 派遣")
    sheet.insert_textbox("A1", "", {"width": 30, "height": 18})
    book.close()
    _turn_box_into_circle(path)

    assert fritillaria.read(path).notices == ["様式: 1 circle(s) without text; they may mark a choice"]


def _turn_box_into_circle(path: Path) -> None:
    with zipfile.ZipFile(path) as old:
        parts = {name: old.read(name) for name in old.namelist()}

    with zipfile.ZipFile(path, "w") as new:
        for name, data in parts.items():
            new.writestr(name, data.replace(b'prst="rect"', b'prst="ellipse"') if "drawings/" in name else data)
