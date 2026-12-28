"""Find the printed labels that a filled-in value belongs to."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection

from fritillaria.model import Cell
from fritillaria.words import is_label, is_unit, key

LONGEST_OUTER_LABEL = 24
FARTHEST = 400
NEAR = 3


class LabelFinder:
    """Look to the left and above, as a reader of a form does.

    A label may itself have a wider label: the merged cell to its left ("Applicant" beside "Name"), or the merged cell
    above a column header ("New" above "Trucks"). These are kept because short labels often repeat within a form.
    """

    def __init__(self, values: list[Cell], printed: list[Cell], headings: Collection[int] = ()) -> None:
        """Take the filled-in cells, the printed cells, and the rows that hold a heading and nothing else."""
        self._headings = sorted(headings)
        self._grid = {
            (row, col): cell
            for cell in [*values, *printed]
            for row in range(cell.row, cell.row + min(cell.row_span, FARTHEST))
            for col in range(cell.col, cell.col + min(cell.col_span, FARTHEST))
        }
        self._labels = {id(c) for c in printed if is_label(c)}
        self._passed = {id(c) for c in values} | {id(c) for c in printed if is_unit(c)}
        self._beside = Counter(id(label) for label in map(self._left, values) if label)
        self._headers = {id(top) for v in values for top, joined in [self._above(v)] if top and joined}
        self._headers |= self._shared_headers(values)

    def _shared_headers(self, values: list[Cell]) -> set[int]:
        """Labels of one row that stand exactly above values of one row, even with empty rows between."""
        above: dict[tuple[int, int], list[Cell]] = {}

        for value in values:
            top, _ = self._above(value)

            if top and (top.col, top.col_span) == (value.col, value.col_span):
                above.setdefault((value.row, top.row), []).append(top)

        return {id(top) for tops in above.values() if len(tops) > 1 for top in tops}

    def _left(self, cell: Cell) -> Cell | None:
        """Nearest label to the left, passing over values and empty cells."""
        for col in range(cell.col - 1, max(-1, cell.col - FARTHEST), -1):
            found = self._grid.get((cell.row, col))

            if found and id(found) in self._labels:
                return found

        return None

    def _above(self, cell: Cell) -> tuple[Cell | None, bool]:
        """Nearest label above, and whether only filled cells lie between."""
        joined = True

        for row in range(cell.row - 1, max(-1, cell.row - FARTHEST), -1):
            found = self._grid.get((row, cell.col))

            if found and id(found) in self._labels:
                return found, joined

            joined = joined and found is not None and id(found) in self._passed

        return None, False

    def _over(self, cell: Cell) -> tuple[Cell | None, bool]:
        """Label above a value that has none to its left: it may start further right, but not above a heading."""
        for row in range(cell.row - 1, max(-1, cell.row - NEAR), -1):
            here = [self._grid.get((row, col)) for col in range(cell.col, cell.col + min(cell.col_span, FARTHEST))]
            found = next((c for c in here if c and id(c) in self._labels), None)

            if found or row in self._headings:
                return found, False

        top, joined = self._above(cell)
        blocked = top is not None and any(top.row < row < cell.row for row in self._headings)

        return (None, False) if blocked else (top, joined)

    def _outer_side(self, label: Cell) -> Cell | None:
        outer = self._left(label)
        beside = outer is not None and outer.col + outer.col_span == label.col
        taller = outer is not None and outer.row_span > label.row_span

        return outer if beside and taller and self._short(outer) else None

    def _outer_top(self, label: Cell) -> Cell | None:
        outer, _ = self._above(label)
        touching = outer is not None and outer.row + outer.row_span == label.row
        wider = outer is not None and outer.col_span > label.col_span

        fits = touching and wider and self._short(outer)

        return outer if fits and id(outer) not in self._beside else None

    def labels(self, cell: Cell) -> list[Cell]:
        """Labels of a value, outermost first: those to the left, then those above.

        A value with its own label to the left gets the one above only when that one touches it. Where one label to
        the left serves several values, as in a table, each also gets its column header.
        """
        side = self._left(cell)
        top, joined = self._above(cell) if side else self._over(cell)
        touching = top is not None and top.row + top.row_span == cell.row
        in_table = side is not None and self._beside[id(side)] > 1
        joined = touching or (in_table and (joined or id(top) in self._headers))
        found = [self._outer_side(side), side] if side else []

        if top and (not side or (joined and self._heads(top, cell))):
            found += [self._outer_top(top), top]

        return [c for c in found if c]

    @staticmethod
    def _short(cell: Cell | None) -> bool:
        return cell is not None and len(key(cell.text)) <= LONGEST_OUTER_LABEL

    @staticmethod
    def _heads(top: Cell, cell: Cell) -> bool:
        similar = top.col_span <= 2 * cell.col_span and cell.col_span <= 2 * top.col_span

        return similar or top.col == cell.col
