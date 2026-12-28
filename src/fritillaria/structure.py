"""Read what CSV cannot carry from an .xlsx file: hidden parts, merged ranges and struck-through cells."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from xml.etree import ElementTree

from fritillaria.package import Package, attribute, is_on, local

NARROW_WIDTH = 4.5
"""Column width, in characters, up to which a column counts as a one-character box."""

REFERENCE = re.compile(r"([A-Z]+)(\d+)")


@dataclass
class Range:
    """Inclusive 0-based cell range."""

    top: int
    left: int
    bottom: int
    right: int


@dataclass
class SheetStructure:
    """Layout facts of one worksheet, keyed by 0-based positions."""

    name: str
    part: str
    hidden: bool
    hidden_rows: set[int] = field(default_factory=set)
    hidden_cols: list[tuple[int, int]] = field(default_factory=list)
    narrow_cols: list[tuple[int, int]] = field(default_factory=list)
    merges: dict[tuple[int, int], Range] = field(default_factory=dict)
    struck: set[tuple[int, int]] = field(default_factory=set)

    def row_visible(self, row: int) -> bool:
        return row not in self.hidden_rows

    def col_visible(self, col: int) -> bool:
        return not any(first <= col <= last for first, last in self.hidden_cols)

    def is_narrow(self, col: int) -> bool:
        return any(first <= col <= last for first, last in self.narrow_cols)

    def visible(self, row: int, col: int) -> bool:
        """Whether a cell can be seen. A merged cell stays visible while any part of it is."""
        area = self.merges.get((row, col), Range(row, col, row, col))
        rows = any(self.row_visible(r) for r in range(area.top, area.bottom + 1))

        return rows and any(self.col_visible(c) for c in range(area.left, area.right + 1))


def position(reference: str) -> tuple[int, int]:
    """Convert ``B3`` to (2, 1).

    Raises:
        ValueError: The text is not a cell address.
    """
    match = REFERENCE.fullmatch(reference.replace("$", ""))

    if match is None:
        raise ValueError(f"not a cell address: {reference}")

    col = 0

    for letter in match[1]:
        col = col * 26 + ord(letter) - 64

    return int(match[2]) - 1, col - 1


def _struck_styles(package: Package) -> set[int]:
    """Indexes of cell formats whose font is struck through."""
    root = package.xml("xl/styles.xml")

    if root is None:
        return set()

    groups = {local(group): list(group) for group in root}
    fonts = {
        i
        for i, font in enumerate(groups.get("fonts", []))
        if any(local(p) == "strike" and p.get("val", "1") not in ("0", "false") for p in font)
    }

    return {i for i, style in enumerate(groups.get("cellXfs", [])) if int(style.get("fontId", "0")) in fonts}


def _read_columns(element: ElementTree.Element, sheet: SheetStructure) -> None:
    for col in element:
        span = (int(col.get("min", "1")) - 1, int(col.get("max", "1")) - 1)
        width = float(col.get("width", "8.43"))

        if is_on(col.get("hidden")) or width == 0:
            sheet.hidden_cols.append(span)
        elif width <= NARROW_WIDTH:
            sheet.narrow_cols.append(span)


def _read_rows(element: ElementTree.Element, sheet: SheetStructure, struck: set[int]) -> None:
    number = -1

    for row in element:
        # The row number is optional; a missing one means "the next row".
        number = int(row.get("r", number + 2)) - 1

        if is_on(row.get("hidden")) or row.get("ht") == "0":
            sheet.hidden_rows.add(number)

        for cell in row if struck else ():
            if int(cell.get("s", "0")) in struck and cell.get("r"):
                sheet.struck.add(position(cell.get("r", "")))


def _read_sheet(package: Package, sheet: SheetStructure, struck: set[int]) -> None:
    root = package.xml(sheet.part)

    for element in root if root is not None else ():
        kind = local(element)

        if kind == "cols":
            _read_columns(element, sheet)
        elif kind == "sheetData":
            _read_rows(element, sheet, struck)
        elif kind == "mergeCells":
            for item in element:
                first, _, last = item.get("ref", "").partition(":")
                (top, left), (bottom, right) = position(first), position(last or first)
                sheet.merges[top, left] = Range(top, left, bottom, right)


def read_structure(package: Package) -> list[SheetStructure]:
    """Read every worksheet of a workbook in order. Chart sheets are skipped because they hold no cells."""
    root = package.xml("xl/workbook.xml")
    links, struck, sheets = package.links("xl/workbook.xml"), _struck_styles(package), []

    for item in root.iter() if root is not None else ():
        if local(item) != "sheet":
            continue

        kind, part = links.get(attribute(item, "id") or "", ("", ""))

        if kind != "worksheet":
            continue

        sheet = SheetStructure(item.get("name", ""), part, item.get("state", "visible") != "visible")
        sheets.append(sheet)

        if not sheet.hidden:
            _read_sheet(package, sheet, struck)

    return sheets
