"""Compare documents made from the same form and pull out what was filled in, each value with its labels."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from fritillaria.alignment import printed_cells
from fritillaria.filled import Field, FilledSheet, Section
from fritillaria.labels import LabelFinder
from fritillaria.model import Cell, Document, Sheet
from fritillaria.words import is_heading, key, with_unit

FEWEST_BOXES = 5
LONGEST_TITLE = 40
ADDRESSEES = ("殿", "長", "知事", "大臣")


def _digits_in_boxes(cells: list[Cell], values: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Take back single letters and digits that look printed only because every document has the same one there."""
    single = {(c.row, c.col): c for c in cells if len(c.text) == 1 and c.text.isascii() and c.text.isalnum()}
    found = {place for place in values if place in single}
    waiting = list(found)

    while waiting:
        row, col = waiting.pop()
        spot = single[(row, col)]
        beside = [
            (r, c) for (r, c), o in single.items() if r == row and (c == col + spot.col_span or c + o.col_span == col)
        ]
        new = [place for place in beside if place not in found]
        found.update(new)
        waiting += new

    return found


def _is_one_value(run: list[tuple[Cell, Field]]) -> bool:
    """Tell a value split into boxes from a table row of single digits, where every digit has its own header."""
    headers = {field.labels for _, field in run}

    return len(run) >= FEWEST_BOXES and 2 * len(headers) <= len(run)


def _join_boxes(fields: list[tuple[Cell, Field]]) -> list[Field]:
    """Join values written one character per box."""
    joined: list[Field] = []
    run: list[tuple[Cell, Field]] = []

    def flush() -> None:
        if _is_one_value(run):
            joined.append(replace(run[0][1], value="".join(c.text for c, _ in run)))
        else:
            joined.extend(field for _, field in run)

        run.clear()

    for cell, field in fields:
        if run and (cell.col != run[-1][0].col + run[-1][0].col_span or len(cell.text) != 1):
            flush()

        if len(cell.text) == 1:
            run.append((cell, field))
        else:
            joined.append(field)

    flush()

    return joined


def _headings(values: list[Cell], printed: list[Cell]) -> dict[int, str]:
    """Rows that hold one printed heading and nothing else."""
    filled = {cell.row for cell in values}
    rows: dict[int, list[Cell]] = {}

    for cell in printed:
        if cell.row not in filled:
            rows.setdefault(cell.row, []).append(cell)

    return {row: " ".join(here[0].text.split()) for row, here in rows.items() if len(here) == 1 and is_heading(here[0])}


def _title(name: str, printed: list[Cell]) -> str:
    """Join the first words on the sheet, leaving out what the sheet name already says."""
    told = key(name)
    words = [
        " ".join(cell.text.split())
        for cell in printed
        if is_heading(cell) and key(cell.text) not in told and not key(cell.text).endswith(ADDRESSEES)
    ]

    return " ".join(words)[:LONGEST_TITLE]


def _sections(rows: dict[int, list[Field]], headings: dict[int, str]) -> list[Section]:
    sections: list[Section] = []

    for row, fields in rows.items():
        above = [text for at, text in headings.items() if at < row]
        heading = above[-1] if above else ""

        if sections and sections[-1].heading == heading:
            sections[-1].rows.append(fields)
        else:
            sections.append(Section(heading, [fields]))

    return sections


def _filled_sheet(sheet: Sheet, printed_places: set[tuple[int, int]]) -> FilledSheet:
    places = {(c.row, c.col) for c in sheet.cells} - printed_places
    places |= _digits_in_boxes(sheet.cells, places)
    values = [c for c in sheet.cells if (c.row, c.col) in places]
    printed = [c for c in sheet.cells if (c.row, c.col) not in places]
    headings = _headings(values, printed)
    finder = LabelFinder(values, printed, headings)
    units = {(c.row, c.col): c for c in printed}
    rows: dict[int, list[tuple[Cell, Field]]] = {}

    for cell in values:
        labels = dict.fromkeys(" ".join(c.text.split()) for c in finder.labels(cell))
        text = with_unit(" ".join(cell.text.split()), units.get((cell.row, cell.col + cell.col_span)))
        rows.setdefault(cell.row, []).append((cell, Field(cell.ref, tuple(labels), text)))

    first = min(rows, default=0)
    used = {label for row in rows.values() for _, field in row for label in field.labels}
    headings = {row: text for row, text in headings.items() if row > first and text not in used}
    title = _title(sheet.name, [c for c in printed if c.row <= first])

    return FilledSheet(sheet.name, title, _sections({row: _join_boxes(cells) for row, cells in rows.items()}, headings))


def filled_values(documents: Sequence[Document]) -> list[list[FilledSheet]]:
    """Find what was filled in, for documents made from the same form.

    Text that is the same in most of the documents is taken as printed on the form, and the rest as filled in. Sheets
    without any filled-in value are left out. A value that is the same in every document cannot be told from printed
    text, so index the plain output of one document as well.

    Args:
        documents: Two or more results of ``fritillaria.read``. Five or more give steadier results.

    Raises:
        ValueError: Fewer than two documents, or a document that shares no text with the others.
    """
    if len(documents) < 2:
        raise ValueError("comparing needs at least two documents made from the same form")

    results = []

    for number, (document, places) in enumerate(zip(documents, printed_cells(documents), strict=True), start=1):
        if not places:
            raise ValueError(f"document {number} shares no text with the others; is it the same form?")

        here = [_filled_sheet(s, {(row, col) for name, row, col in places if name == s.name}) for s in document.sheets]
        results.append([sheet for sheet in here if sheet.sections])

    return results
