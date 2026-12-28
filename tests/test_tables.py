"""Printed forms come out as small tables, and headers stay with their values."""

from __future__ import annotations

from fritillaria import Cell, Document, Sheet, to_markdown


def _markdown(cells: list[Cell]) -> str:
    return to_markdown(Document(sheets=[Sheet("表", sorted(cells, key=lambda c: (c.row, c.col)))]))


def test_rows_on_other_columns_do_not_widen_a_table() -> None:
    table = [Cell(row, col, f"値{row}{col}") for row in range(10, 16) for col in range(0, 30, 5)]
    heading = [Cell(9, col, f"語{col}") for col in (2, 7, 13, 18, 23, 28)]

    text = _markdown(heading + table)

    assert "||" not in text
    assert "|値100|値105|" in text


def test_header_merged_over_two_rows_stays_with_its_column() -> None:
    header = [
        Cell(0, 0, "地域", 2),
        Cell(0, 1, "台数", 2),
        Cell(0, 2, "輸送量", 1, 2),
        Cell(1, 2, "実"),
        Cell(1, 3, "利用"),
    ]
    rows = [Cell(row, col, f"{row}{col}") for row in (2, 3, 4) for col in range(4)]

    lines = _markdown(header + rows).splitlines()

    assert lines[2:] == [
        "|地域|台数|輸送量||",
        "|-|-|-|-|",
        "|||実|利用|",
        "|20|21|22|23|",
        "|30|31|32|33|",
        "|40|41|42|43|",
    ]


def test_single_row_becomes_a_line() -> None:
    assert _markdown([Cell(0, 0, "名称"), Cell(0, 9, "見本")]).splitlines()[2] == "名称 | 見本"


def test_pipe_in_a_cell_is_escaped() -> None:
    assert "a\\|b" in _markdown([Cell(0, 0, "a|b"), Cell(0, 1, "c")])


def test_header_stays_with_values_below_units_and_a_group_name() -> None:
    header = [Cell(0, col, f"項目{col}", 1, 5) for col in range(0, 25, 5)]
    units = [Cell(1, 9, "円"), Cell(1, 14, "円"), Cell(1, 19, "円")]
    group = [Cell(2, 0, "技術の確立", 1, 5)]
    rows = [Cell(row, col, f"値{row}{col}", 1, 5) for row in range(3, 7) for col in range(0, 25, 5)]

    text = _markdown(header + units + group + rows)

    assert text.count("\n|-|") == 1


def test_heading_and_the_line_below_it_are_plain_lines() -> None:
    cells = [Cell(0, 0, "１．理由"), Cell(1, 1, "移転のため"), Cell(3, 0, "２．時期"), Cell(4, 1, "令和9年")]

    assert _markdown(cells).splitlines()[2:] == ["１．理由", "", "移転のため", "", "２．時期", "", "令和9年"]
