"""Comparing copies of one form separates printed text from filled-in values and names each value."""

from __future__ import annotations

import pytest

from fritillaria import Cell, Document, Field, FilledSheet, Section, Sheet, fields_to_text, filled_values


def _document(cells: list[Cell]) -> Document:
    return Document(sheets=[Sheet("届出書", sorted(cells, key=lambda c: (c.row, c.col)))])


def _form(name: str, items: list[tuple[str, str]], number: str) -> Document:
    cells = [
        Cell(0, 0, "変更届"),
        Cell(2, 0, "申請者", 2),
        Cell(2, 1, "名称"),
        Cell(2, 2, name),
        Cell(3, 1, "番号"),
        *[Cell(3, 2 + i, digit) for i, digit in enumerate(number)],
        Cell(5, 1, "品名", 1, 2),
        Cell(5, 3, "重さ"),
    ]
    table = [cell for i, (item, weight) in enumerate(items, start=6) for cell in _line(i, item, weight)]
    end = 6 + len(items)

    return _document([*cells, *table, Cell(end, 1, "合計", 1, 2), Cell(end, 3, f"計{number}"), Cell(end, 4, "kg")])


def _line(row: int, item: str, weight: str) -> list[Cell]:
    return [Cell(row, 1, item, 1, 2), Cell(row, 3, weight), Cell(row, 4, "kg")]


@pytest.fixture
def forms() -> list[Document]:
    return [
        _form("甲社", [("砂利", "12"), ("土砂", "30")], "0123456"),
        _form("乙社", [("砂利", "45"), ("石炭灰", "8")], "0987654"),
        _form("丙社", [("合材", "77"), ("土砂", "61")], "0555111"),
    ]


def _fields(document: Document, others: list[Document]) -> list[Field]:
    result = filled_values([document, *others])[0]

    return [field for sheet in result for section in sheet.sections for row in section.rows for field in row]


def test_value_gets_its_label_and_the_wider_label(forms: list[Document]) -> None:
    assert Field("C3", ("申請者", "名称"), "甲社") in _fields(forms[0], forms[1:])


def test_table_value_gets_header_and_unit(forms: list[Document]) -> None:
    assert Field("D7", ("重さ",), "12kg") in _fields(forms[0], forms[1:])


def test_number_in_boxes_is_joined_with_a_digit_all_copies_share(forms: list[Document]) -> None:
    values = [field.value for field in _fields(forms[0], forms[1:])]

    assert "0123456" in values


def test_entry_that_most_copies_share_by_chance_is_still_a_value() -> None:
    copies = [_form(f"{i}社", [("砂利" if i < 4 else "合材", str(i * 7 + 10))], f"{i}234567") for i in range(5)]

    assert Field("B7", ("品名",), "砂利") in _fields(copies[0], copies[1:])


def test_inserted_row_does_not_turn_printed_text_into_values(forms: list[Document]) -> None:
    longer = _form("丁社", [("砂利", "1"), ("土砂", "2"), ("合材", "3")], "0777222")
    values = [field.value for field in _fields(longer, forms)]

    assert "合計" not in values
    assert {"3kg", "丁社"} <= set(values)


def test_text_has_one_line_per_row(forms: list[Document]) -> None:
    text = fields_to_text(filled_values(forms)[0])

    assert "申請者 / 名称: 甲社" in text
    assert "品名: 砂利; 重さ: 12kg" in text


def test_heading_goes_before_the_rows_below_it() -> None:
    def part(weight: str) -> Document:
        cells = [Cell(0, 0, "名称"), Cell(0, 1, f"{weight}社"), Cell(2, 0, "搬入に関する事項"), Cell(3, 0, "重さ")]

        return _document(
            [*cells, Cell(3, 1, weight), Cell(5, 0, "搬出に関する事項"), Cell(6, 0, "重さ"), Cell(6, 1, weight)]
        )

    sections = filled_values([part("12"), part("34")])[0][0].sections

    assert [section.heading for section in sections] == ["", "搬入に関する事項", "搬出に関する事項"]


def test_leading_label_is_written_once_in_a_row() -> None:
    row = [Field("B2", ("北", "台数"), "3"), Field("C2", ("北", "重さ"), "9t"), Field("D2", ("南", "重さ"), "4t")]
    text = fields_to_text([FilledSheet("表", "", [Section("", [row])])])

    assert text.splitlines()[-1] == "北 / 台数: 3; 重さ: 9t; 南 / 重さ: 4t"


def test_table_of_single_digits_is_not_joined() -> None:
    def grid(shift: int) -> Document:
        header = [Cell(0, col, f"第{col}週") for col in range(8)]
        digits = [Cell(row, col, str((row * 3 + col * 5 + shift) % 10)) for row in (1, 2) for col in range(8)]

        return _document(header + digits)

    fields = _fields(grid(0), [grid(1), grid(3)])

    assert len(fields) == 16
    assert all(len(field.value) == 1 and len(field.labels) == 1 for field in fields)


def test_needs_two_documents(forms: list[Document]) -> None:
    with pytest.raises(ValueError, match="at least two"):
        filled_values(forms[:1])


def test_refuses_an_unrelated_document(forms: list[Document]) -> None:
    with pytest.raises(ValueError, match="same form"):
        filled_values([*forms, _document([Cell(0, 0, "別の書類")])])


def _labels(value: str, forms: list[list[Cell]]) -> tuple[str, ...]:
    documents = [_document(cells) for cells in forms]

    return next(field.labels for field in _fields(documents[0], documents[1:]) if field.value == value)


def test_code_beside_a_box_is_not_a_label() -> None:
    forms = [[Cell(0, 0, "住所"), Cell(0, 1, "F06"), Cell(0, 2, place)] for place in ("甲市", "乙市", "丙市")]

    assert _labels("甲市", forms) == ("住所",)


def test_heading_between_a_label_and_a_value_blocks_the_label() -> None:
    forms = [
        [Cell(0, 1, "代表者氏名"), Cell(0, 2, name), Cell(3, 0, "２．休止した事業の内容"), Cell(4, 1, work)]
        for name, work in (("甲野", "集配"), ("乙野", "保管"), ("丙野", "輸送"))
    ]

    assert _labels("集配", forms) == ()


def test_label_above_a_wide_box_may_start_further_right() -> None:
    forms = [
        [Cell(0, 0, "雇用の種類"), Cell(0, 5, kind), Cell(3, 0, "4"), Cell(3, 1, "連絡の順序"), Cell(4, 0, order, 1, 9)]
        for kind, order in (("常用", "班長から部長へ"), ("日雇", "部長から社長へ"), ("登録", "本人から班長へ"))
    ]

    assert _labels("班長から部長へ", forms) == ("連絡の順序",)


def test_header_reaches_values_past_units_and_group_names() -> None:
    printed = [
        Cell(0, 0, "事業名", 1, 9),
        Cell(0, 9, "事業費", 1, 5),
        Cell(0, 14, "助成金", 1, 5),
        Cell(1, 13, "円"),
        Cell(1, 18, "円"),
        Cell(2, 0, "技術の確立", 1, 9),
        Cell(4, 1, "栽培試験", 1, 8),
    ]
    forms = [
        [*printed, Cell(4, 9, cost, 1, 5), Cell(4, 14, aid, 1, 5)]
        for cost, aid in (("910", "70"), ("820", "61"), ("730", "52"))
    ]

    assert _labels("70", forms) == ("栽培試験", "助成金")
