"""Join values written one character per box, a common layout in Japanese forms."""

from __future__ import annotations

from dataclasses import replace
from itertools import pairwise

from fritillaria.model import Cell
from fritillaria.structure import SheetStructure

MIN_BOXES = 5
MARKS = frozenset("○◯〇●◎△▲×✕✓✔レ-－ー―・□■☑")


def _is_box(cell: Cell, sheet: SheetStructure) -> bool:
    return len(cell.text) == 1 and cell.col_span == cell.row_span == 1 and sheet.is_narrow(cell.col)


def _is_one_value(cells: list[Cell]) -> bool:
    """Tell a value split into boxes from a row of separate entries, such as day numbers or check marks."""
    texts = [c.text for c in cells]

    if len(texts) < MIN_BOXES or all(t in MARKS for t in texts):
        return False

    counting = all(a.isdecimal() and b.isdecimal() and int(b) == int(a) + 1 for a, b in pairwise(texts))

    return not counting


def _merge(run: list[Cell]) -> list[Cell]:
    if not _is_one_value(run):
        return run

    return [replace(run[0], text="".join(c.text for c in run), col_span=len(run))]


def join_character_boxes(cells: list[Cell], sheet: SheetStructure) -> list[Cell]:
    """Replace runs of adjacent one-character boxes by one cell. ``cells`` must be in reading order.

    This is a guess from the layout. It applies to runs of ``MIN_BOXES`` or more in narrow columns, which a table of
    single digits can also contain.
    """
    joined: list[Cell] = []
    run: list[Cell] = []

    for cell in cells:
        follows = bool(run) and cell.row == run[-1].row and cell.col == run[-1].col + 1

        if run and not (follows and _is_box(cell, sheet)):
            joined += _merge(run)
            run = []

        if _is_box(cell, sheet):
            run.append(cell)
        else:
            joined.append(cell)

    return joined + _merge(run)
