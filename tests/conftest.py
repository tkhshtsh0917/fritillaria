"""Shared fixtures. Tests that need LibreOffice are skipped where it is missing."""

from __future__ import annotations

from pathlib import Path

import pytest
import xlsxwriter

from fritillaria.libreoffice import ConversionError, find_binary


@pytest.fixture(scope="session")
def soffice() -> str:
    try:
        return find_binary()
    except ConversionError:
        pytest.skip("LibreOffice is not installed")


@pytest.fixture(scope="session")
def form(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A workbook with visible values and with content that must not come out."""
    path = tmp_path_factory.mktemp("form") / "form.xlsx"
    book = xlsxwriter.Workbook(path)
    sheet = book.add_worksheet("発注書")
    box = book.add_format({"border": 1})
    sheet.write("C5", "見出し")
    sheet.write("C6", "隠し行の値")
    sheet.set_row(5, None, None, {"hidden": True})
    sheet.write("D7", "隠し列の値")
    sheet.set_column("D:D", None, None, {"hidden": True})
    sheet.merge_range("C9:F10", "結合", box)
    sheet.write("H10", "結合の右")
    sheet.merge_range("B12:B15", "縦の結合", box)
    sheet.set_row(11, None, None, {"hidden": True})
    sheet.write_number("C16", 3777000, book.add_format({"num_format": '#,##0,"千円"'}))
    sheet.write_number("C17", 46354, book.add_format({"num_format": '[$-411]ggge"年"m"月"d"日"'}))
    sheet.write_number("C18", 12345, book.add_format({"num_format": ";;;"}))
    sheet.write("C19", "取り消し", book.add_format({"font_strikeout": True}))
    sheet.write_number("G20", 1234567890, book.add_format({"num_format": "#,##0"}))
    sheet.set_column("G:G", 3)
    sheet.write("C21", "改行\nあり | 縦棒")
    sheet.write_comment("C5", "内部のコメント")
    sheet.merge_range("C23:F23", "", box)
    sheet.insert_textbox("C23", "箱の文字", {"width": 80, "height": 18})
    sheet.print_area("A1:F20")
    secret = book.add_worksheet("隠しシート")
    secret.write("A1", "隠しシートの値")
    secret.print_area("A1:B2")
    secret.hide()
    book.add_worksheet("空のシート")
    book.set_properties({"author": "作成者の名前"})
    book.close()

    return path
