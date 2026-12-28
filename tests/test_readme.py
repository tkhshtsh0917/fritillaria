"""The README's example of comparing copies of a form, run on forms like the one it describes."""

from __future__ import annotations

from pathlib import Path

import xlsxwriter

import fritillaria

README = Path(__file__).parents[1] / "README.md"

COPIES = {
    "a.xlsx": (
        "Kirinuma Transport",
        "More early deliveries",
        [("North depot", 4, "9.5 t"), ("Harbour depot", 2, "3.0 t")],
    ),
    "b.xlsx": ("Aomine Freight", "Two old trucks sold", [("Aomine depot", 7, "4.0 t"), ("Hill depot", 5, "2.5 t")]),
    "c.xlsx": ("Hotateura Lines", "New cold store", [("Quay depot", 3, "11.0 t"), ("Station depot", 6, "8.0 t")]),
}


def _write_form(path: Path, company: str, reason: str, depots: list[tuple[str, int, str]]) -> None:
    """Draw a form on a grid of narrow columns, the way many printed forms are kept in Excel."""
    with xlsxwriter.Workbook(path) as book:
        box = book.add_format({"border": 1, "text_wrap": True})
        sheet = book.add_worksheet("Notice")
        sheet.set_column("A:X", 2.5)
        sheet.merge_range("A1:X1", "Change in the number of trucks", box)
        sheet.merge_range("A3:F3", "Company", box)
        sheet.merge_range("G3:X3", company, box)
        sheet.merge_range("A4:F4", "Reason", box)
        sheet.merge_range("G4:X4", reason, box)

        for left, right, header in (("A", "J", "Depot"), ("K", "P", "Trucks"), ("Q", "X", "Largest load")):
            sheet.merge_range(f"{left}6:{right}6", header, box)

        for row, (depot, trucks, load) in enumerate(depots, start=7):
            sheet.merge_range(f"A{row}:J{row}", depot, box)
            sheet.merge_range(f"K{row}:P{row}", trucks, box)
            sheet.merge_range(f"Q{row}:X{row}", load, box)


def test_readme_shows_what_comparing_copies_gives(soffice: str, tmp_path: Path) -> None:
    for name, values in COPIES.items():
        _write_form(tmp_path / name, *values)

    documents = [fritillaria.read(tmp_path / name) for name in COPIES]
    text = fritillaria.fields_to_text(fritillaria.filled_values(documents)[0])

    assert f"```text\n{text}```" in README.read_text(encoding="utf-8")
