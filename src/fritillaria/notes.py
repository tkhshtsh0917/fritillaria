"""Read text that floats over a worksheet: shapes, text boxes and comments."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from xml.etree import ElementTree

from fritillaria.model import Note
from fritillaria.package import Package, is_on, local
from fritillaria.structure import SheetStructure, position


def _children(element: Iterable[ElementTree.Element]) -> Iterator[ElementTree.Element]:
    """Yield children, taking only the first branch of ``AlternateContent``; the others repeat it."""
    for child in element:
        if local(child) == "AlternateContent":
            choice = next((c for c in child if local(c) == "Choice"), None)
            yield from choice if choice is not None else ()
        else:
            yield child


def _paragraphs(body: ElementTree.Element) -> str:
    lines = []

    for paragraph in (p for p in body if local(p) == "p"):
        parts = ["\n" if local(e) == "br" else e.text or "" for e in paragraph.iter() if local(e) in ("t", "br")]
        lines.append("".join(parts))

    return "\n".join(lines).strip()


def _is_hidden(shape: ElementTree.Element) -> bool:
    return any(local(e) == "cNvPr" and is_on(e.get("hidden")) for group in shape for e in group)


def _shape_texts(element: Iterable[ElementTree.Element]) -> Iterator[str]:
    """Yield the text of each visible shape, going into groups."""
    for child in _children(element):
        kind = local(child)

        if kind in ("sp", "cxnSp", "grpSp") and _is_hidden(child):
            continue

        if kind == "grpSp":
            yield from _shape_texts(child)
        elif kind == "sp":
            yield from (_paragraphs(body) for body in child if local(body) == "txBody")


def _is_bare_circle(shape: ElementTree.Element) -> bool:
    """An ellipse without text, which forms use to mark the chosen option."""
    round_shape = any(local(e) == "prstGeom" and e.get("prst") == "ellipse" for e in shape.iter())

    return local(shape) == "sp" and round_shape and not any(_shape_texts([shape]))


def _anchor(element: ElementTree.Element) -> tuple[int, int]:
    """Cell under the top-left corner of a drawing. Drawings without a cell anchor are put at A1."""
    start = next((e for e in element if local(e) == "from"), None)
    found = {local(e): int(e.text or 0) for e in (start if start is not None else ()) if local(e) in ("row", "col")}

    return found.get("row", 0), found.get("col", 0)


def _read_shapes(root: ElementTree.Element, sheet: SheetStructure) -> list[Note]:
    notes = []

    for anchor in _children(root):
        row, col = _anchor(anchor)

        if not (sheet.row_visible(row) and sheet.col_visible(col)):
            continue

        notes += [Note(row, col, text) for text in _shape_texts(anchor) if text]

    return notes


def _read_comments(root: ElementTree.Element, sheet: SheetStructure) -> list[Note]:
    notes = []

    for item in (e for e in root.iter() if local(e) == "comment"):
        row, col = position(item.get("ref", "A1"))
        text = "".join(e.text or "" for e in item.iter() if local(e) == "t").strip()

        if text and sheet.visible(row, col):
            notes.append(Note(row, col, text))

    return notes


def count_circles(package: Package, sheet: SheetStructure) -> int:
    """Count circles that may mark a choice. Which option they enclose is not worked out."""
    drawings = (package.xml(part) for kind, part in package.links(sheet.part).values() if kind == "drawing")

    return sum(_is_bare_circle(shape) for root in drawings if root is not None for shape in root.iter())


def read_notes(package: Package, sheet: SheetStructure) -> tuple[list[Note], list[Note]]:
    """Return (shapes, comments) of a worksheet in reading order, without those on hidden rows or columns."""
    shapes: list[Note] = []
    comments: list[Note] = []

    for kind, part in package.links(sheet.part).values():
        root = package.xml(part) if kind in ("drawing", "comments") else None

        if root is not None and kind == "drawing":
            shapes += _read_shapes(root, sheet)
        elif root is not None:
            comments += _read_comments(root, sheet)

    def reading_order(note: Note) -> tuple[int, int]:
        return note.row, note.col

    return sorted(shapes, key=reading_order), sorted(comments, key=reading_order)
