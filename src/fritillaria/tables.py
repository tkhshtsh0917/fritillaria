"""Split a sheet region into tables with few empty cells.

A printed form is drawn on a fine grid, and every line of it uses other columns. One table for the whole form is mostly
empty cells. Here, neighbouring rows share a table only when that costs less than starting a new one.
"""

from __future__ import annotations

from dataclasses import dataclass

from fritillaria.model import Cell

NEW_TABLE_COST = 4
BROKEN_LINK_COST = 3
LOOKBACK = 60
HEADER_REACH = 4


@dataclass(frozen=True)
class _Band:
    """Consecutive rows whose cells start in the same columns."""

    rows: list[list[Cell]]
    columns: frozenset[int]


def _bands(cells: list[Cell]) -> list[_Band]:
    rows: dict[int, list[Cell]] = {}

    for cell in cells:
        rows.setdefault(cell.row, []).append(cell)

    bands: list[_Band] = []

    for row in rows.values():
        columns = frozenset(c.col for c in row)

        if bands and bands[-1].columns == columns:
            bands[-1].rows.append(row)
        else:
            bands.append(_Band([row], columns))

    return bands


def _links(cells: list[Cell], bands: list[_Band]) -> list[int]:
    """Count, for the top border of each band, the columns whose cells just below it belong to a cell above it."""
    links = []

    for band in bands:
        top = band.rows[0][0].row
        above = [c for c in cells if c.row < top <= c.row + c.row_span + HEADER_REACH]
        below = [c for c in cells if top <= c.row <= top + HEADER_REACH]
        cut = sum(c.row + c.row_span > top for c in above)
        links.append(cut + len({c.col for c in below if any(_belongs(c, other) for other in above)}))

    return links


def _belongs(cell: Cell, above: Cell) -> bool:
    """Touching cells belong together, and so do cells of one width in one column with a row of units between them."""
    gap = cell.row - above.row - above.row_span
    aligned = (cell.col, cell.col_span) == (above.col, above.col_span)

    return (gap <= 0 and _overlap(cell, above)) or (gap <= HEADER_REACH and aligned)


def _overlap(one: Cell, other: Cell) -> bool:
    return one.col < other.col + other.col_span and other.col < one.col + one.col_span


def _best_starts(bands: list[_Band], links: list[int]) -> list[int]:
    """For each band, find where the table that ends there should start.

    The total to minimise is the number of empty cells, plus a price for each new table. The price grows with the
    links across the border, because a split there would part headers from their values.
    """
    best = [0] * (len(bands) + 1)
    starts = [0] * len(bands)

    for end in range(len(bands)):
        options = []
        columns: frozenset[int] = frozenset()
        filled = height = 0

        for start in range(end, max(-1, end - LOOKBACK), -1):
            band = bands[start]
            columns |= band.columns
            height += len(band.rows)
            filled += len(band.rows) * len(band.columns)
            price = NEW_TABLE_COST + BROKEN_LINK_COST * links[start] * height if start else 0
            options.append((best[start] + height * len(columns) - filled + price, start))

        best[end + 1], starts[end] = min(options)

    return starts


def split_tables(cells: list[Cell]) -> list[list[list[Cell]]]:
    """Return tables as lists of rows. ``cells`` must be in reading order."""
    bands = _bands(cells)
    starts = _best_starts(bands, _links(cells, bands))
    tables = []
    end = len(bands)

    while end:
        start = starts[end - 1]
        tables.append([row for band in bands[start:end] for row in band.rows])
        end = start

    return tables[::-1]
