"""Read a spreadsheet: displayed values from LibreOffice, layout from the .xlsx file itself."""

from __future__ import annotations

import csv
import sys
import tempfile
import unicodedata
from pathlib import Path

from fritillaria.boxes import join_character_boxes
from fritillaria.libreoffice import AS_SHOWN_CSV, ConversionError, convert
from fritillaria.model import Cell, Document, Note, Sheet
from fritillaria.notes import count_circles, read_notes
from fritillaria.package import Package
from fritillaria.structure import Range, SheetStructure, read_structure


def _read_values(path: Path, sheet: SheetStructure) -> list[Cell]:
    """Turn one CSV into visible, non-empty cells."""
    cells = []

    with path.open(encoding="utf-8", newline="") as stream:
        for row, values in enumerate(csv.reader(stream)):
            for col, value in enumerate(values):
                if not value.strip() or not sheet.visible(row, col):
                    continue

                area = sheet.merges.get((row, col), Range(row, col, row, col))
                spans = (area.bottom - row + 1, area.right - col + 1)
                cells.append(Cell(row, col, value.strip(), *spans, struck=(row, col) in sheet.struck))

    return cells


def _place_shapes(cells: list[Cell], shapes: list[Note], sheet: SheetStructure) -> tuple[list[Cell], list[Note]]:
    """Move a shape's text into the cell under it when that cell is empty; keep the rest as notes.

    Forms often use a text box as the value of a field, on top of an empty (merged) cell.
    """
    taken = {(c.row + r, c.col + k) for c in cells for r in range(c.row_span) for k in range(c.col_span)}
    placed, rest = list(cells), []

    for note in shapes:
        areas = (a for a in sheet.merges.values() if a.top <= note.row <= a.bottom and a.left <= note.col <= a.right)
        area = next(areas, None)

        if area is None or (area.top, area.left) in taken:
            rest.append(note)
            continue

        taken.add((area.top, area.left))
        spans = (area.bottom - area.top + 1, area.right - area.left + 1)
        placed.append(Cell(area.top, area.left, note.text, *spans, from_shape=True))

    return sorted(placed, key=lambda c: (c.row, c.col)), rest


def _notices(package: Package, sheets: list[SheetStructure]) -> list[str]:
    """Say what a reader of the result would otherwise not know is missing."""
    found = []

    if hidden := [s.name for s in sheets if s.hidden]:
        found.append(f"{len(hidden)} hidden sheet(s) left out")

    for sheet in (s for s in sheets if not s.hidden):
        if sheet.hidden_rows or sheet.hidden_cols:
            found.append(f"{sheet.name}: hidden rows or columns left out")

        if circles := count_circles(package, sheet):
            found.append(f"{sheet.name}: {circles} circle(s) without text; they may mark a choice")

    return found


def _normal(name: str) -> str:
    return unicodedata.normalize("NFC", name)


def read_spreadsheet(source: Path, timeout: float = 180, *, join_boxes: bool = False) -> Document:
    """Read a spreadsheet that LibreOffice can open. See ``fritillaria.read`` for the arguments.

    Raises:
        ConversionError: LibreOffice failed, or its output does not match the workbook.
    """
    csv.field_size_limit(sys.maxsize)

    with tempfile.TemporaryDirectory(prefix="fritillaria-") as folder:
        work = Path(folder)
        book = work / f"book{source.suffix.lower()}"
        book.write_bytes(source.read_bytes())
        tables = {_normal(p.stem): p for p in convert(book, AS_SHOWN_CSV, work / "csv", timeout)}

        if source.suffix.lower() not in (".xlsx", ".xlsm"):
            book = convert(book, "xlsx", work / "xlsx", timeout)[0]

        with Package(book) as package:
            structure = read_structure(package)
            sheets = []

            for sheet in (s for s in structure if not s.hidden):
                table = tables.get(_normal(f"book-{sheet.name}"))

                if table is None:
                    raise ConversionError(f"LibreOffice did not export the sheet {sheet.name!r}")

                shapes, comments = read_notes(package, sheet)
                cells, rest = _place_shapes(_read_values(table, sheet), shapes, sheet)
                cells = join_character_boxes(cells, sheet) if join_boxes else cells
                sheets.append(Sheet(sheet.name, cells, rest, comments))

            notices = _notices(package, structure)

    return Document(sheets=sheets, notices=notices)
