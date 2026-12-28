"""Write a document as Markdown for search and for language models."""

from __future__ import annotations

from collections.abc import Iterator

from fritillaria.model import Cell, Document, Sheet
from fritillaria.tables import split_tables

BLANK_ROWS_BETWEEN_TABLES = 2


def _regions(cells: list[Cell]) -> Iterator[list[Cell]]:
    """Split a sheet where at least two rows in a row are empty."""
    region: list[Cell] = []
    bottom = -1

    for cell in cells:
        if region and cell.row - bottom > BLANK_ROWS_BETWEEN_TABLES:
            yield region
            region, bottom = [], -1

        region.append(cell)
        bottom = max(bottom, cell.row + cell.row_span - 1)

    if region:
        yield region


def _inline(cell: Cell) -> str:
    text = " ".join(cell.text.split()).replace("|", "\\|")

    return f"~~{text}~~" if cell.struck else text


def _table(rows: list[list[Cell]]) -> str:
    """Write one table, or plain lines where the rows do not form one."""
    columns = {col: i for i, col in enumerate(sorted({c.col for row in rows for c in row}))}

    if len(rows) == 1 or all(len(row) == 1 for row in rows):
        return "\n\n".join(" | ".join(_inline(c) for c in row) for row in rows)

    lines = []

    for row in rows:
        texts = [""] * len(columns)

        for cell in row:
            texts[columns[cell.col]] = _inline(cell)

        lines.append(f"|{'|'.join(texts)}|")

    lines.insert(1, "|" + "-|" * len(columns))

    return "\n".join(lines)


def _sheet(sheet: Sheet, comments: bool) -> str:
    blocks = [
        f"## {sheet.name}",
        *(_table(table) for region in _regions(sheet.cells) for table in split_tables(region)),
    ]
    blocks += [" ".join(note.text.split()) for note in sheet.shapes]

    if comments:
        blocks += [f"> {' '.join(note.text.split())}" for note in sheet.comments]

    return "\n\n".join(blocks)


def to_markdown(document: Document, *, comments: bool = False) -> str:
    """Render a document.

    Args:
        document: Result of ``fritillaria.read``.
        comments: Also write cell comments. They are off by default because they are often internal remarks.
    """
    if document.pages:
        return "\n\n".join(document.pages) + "\n"

    return "\n\n".join(_sheet(sheet, comments) for sheet in document.sheets) + "\n"
