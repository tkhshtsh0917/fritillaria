"""Line up documents made from the same form, and tell printed text from filled-in values."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from difflib import SequenceMatcher

from fritillaria.model import Document, Sheet
from fritillaria.words import key

SAME_IN_MOST = 0.8

Place = tuple[str, int, int]


Rows = dict[int, frozenset[tuple[int, str]]]


def _rows(sheet: Sheet, only: frozenset[tuple[int, str]] | None = None) -> Rows:
    """Column and text of the cells in each row, limited to ``only`` if given."""
    rows: dict[int, set[tuple[int, str]]] = {}

    for cell in sheet.cells:
        entry = (cell.col, key(cell.text))
        rows.setdefault(cell.row, set()).update({entry} if only is None or entry in only else set())

    return {row: frozenset(entries) for row, entries in sorted(rows.items())}


def _common(sheets: Sequence[Sheet]) -> frozenset[tuple[int, str]]:
    """Text that every sheet has in the same column, in whatever row."""
    found = [frozenset().union(*_rows(sheet).values()) for sheet in sheets]

    return frozenset.intersection(*found)


def _row_map(ours: Rows, theirs: Rows) -> dict[int, int]:
    """Map rows to those of a reference sheet, so that an inserted row does not shift everything below it.

    Rows stay where they are if that matches as well as lining them up by their common text. Rows without a partner
    get negative numbers, which match nothing.
    """
    our_rows, their_rows = list(ours), list(theirs)
    matcher = SequenceMatcher(None, list(ours.values()), list(theirs.values()), autojunk=False)
    lined_up = {row: -row - 1 for row in ours}

    for _, start, end, other, other_end in matcher.get_opcodes():
        lined_up.update(zip(our_rows[start:end], their_rows[other:other_end], strict=False))

    def agreement(rows: dict[int, int]) -> int:
        return sum(len(entries & theirs.get(rows[row], frozenset())) for row, entries in ours.items())

    return max({row: row for row in ours}, lined_up, key=agreement)


def _placed(documents: Sequence[Document]) -> list[dict[Place, tuple[Place, str]]]:
    """Give each cell of each document its place on the first document that has the sheet, and its text."""
    by_name: dict[str, list[Sheet]] = {}

    for document in documents:
        for sheet in document.sheets:
            by_name.setdefault(sheet.name, []).append(sheet)

    common = {name: _common(sheets) for name, sheets in by_name.items()}
    reference = {name: _rows(sheets[0], common[name]) for name, sheets in by_name.items()}
    placed = []

    for document in documents:
        places: dict[Place, tuple[Place, str]] = {}

        for sheet in document.sheets:
            rows = _row_map(_rows(sheet, common[sheet.name]), reference[sheet.name])

            for cell in sheet.cells:
                home = (sheet.name, rows[cell.row], cell.col)
                places[(sheet.name, cell.row, cell.col)] = (home, key(cell.text))

        placed.append(places)

    return placed


def printed_cells(documents: Sequence[Document]) -> list[set[Place]]:
    """For each document, find the places of cells that hold text printed on the form.

    Printed text is the same in most of the documents, and no document has other text in its place. An entry that
    several documents share by chance fails the second condition as soon as one document differs.
    """
    placed = _placed(documents)
    counts = Counter(entry for places in placed for entry in places.values())
    variants = Counter(home for home, _ in counts)
    needed = max(2, SAME_IN_MOST * len(documents))

    fixed = {entry for entry, count in counts.items() if count >= needed and variants[entry[0]] == 1}
    by_column = {(name, col, text) for (name, _, col), text in fixed}

    def is_printed(home: Place, text: str) -> bool:
        """Also take in rows that few documents have: they repeat the printed text around them, such as units."""
        name, _, col = home

        return (home, text) in fixed or (variants[home] == 1 and (name, col, text) in by_column)

    return [{place for place, entry in places.items() if is_printed(*entry)} for places in placed]
