"""Data returned by the readers: what a person can see in the file, with its position."""

from __future__ import annotations

from dataclasses import dataclass, field


def column_letters(index: int) -> str:
    """Convert a 0-based column index to spreadsheet letters (0 -> A, 27 -> AB)."""
    letters = ""
    index += 1

    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters

    return letters


@dataclass(frozen=True)
class Cell:
    """A visible, non-empty cell. ``row`` and ``col`` are 0-based positions in the original sheet."""

    row: int
    col: int
    text: str
    row_span: int = 1
    col_span: int = 1
    struck: bool = False
    from_shape: bool = False

    @property
    def ref(self) -> str:
        """Address in the original sheet, such as ``B3``."""
        return f"{column_letters(self.col)}{self.row + 1}"


@dataclass(frozen=True)
class Note:
    """Text attached to a position but not part of the grid (a shape or a comment)."""

    row: int
    col: int
    text: str


@dataclass(frozen=True)
class Sheet:
    """A visible worksheet."""

    name: str
    cells: list[Cell]
    shapes: list[Note] = field(default_factory=list)
    comments: list[Note] = field(default_factory=list)


@dataclass(frozen=True)
class Document:
    """The result of reading one file.

    ``sheets`` is filled for spreadsheets and ``pages`` for text documents. ``notices`` lists what was left out,
    so that a caller can tell an empty result from a filtered one.
    """

    sheets: list[Sheet] = field(default_factory=list)
    pages: list[str] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
