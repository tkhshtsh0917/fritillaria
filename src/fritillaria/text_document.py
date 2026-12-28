"""Read a text document page by page, through PDF."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pypdfium2

from fritillaria.libreoffice import convert
from fritillaria.lost_text import count_lost_letters
from fritillaria.model import Document
from fritillaria.revisions import accept_revisions


def _page_texts(path: Path) -> list[str]:
    with pypdfium2.PdfDocument(path) as pdf:
        return [page.get_textpage().get_text_range().replace("\r\n", "\n").strip() for page in pdf]


def read_text_document(source: Path, timeout: float = 180) -> Document:
    """Read a Word document. Tracked changes are accepted before the text is taken.

    Letters that did not reach the pages are announced in the notices: LibreOffice leaves out of a PDF what a
    table cell or a shape cuts off, and what it finds no font for.

    Raises:
        ConversionError: LibreOffice failed.
    """
    with tempfile.TemporaryDirectory(prefix="fritillaria-") as folder:
        work = Path(folder)
        copy = work / f"book{source.suffix.lower()}"
        copy.write_bytes(source.read_bytes())

        if source.suffix.lower() != ".docx":
            copy = convert(copy, "docx", work / "docx", timeout)[0]

        accepted = work / "accepted.docx"
        changes = accept_revisions(copy, accepted)
        pages = _page_texts(convert(accepted, "pdf", work / "pdf", timeout)[0])
        lost = count_lost_letters(accepted, pages)

    notices = [f"{changes} tracked change(s) accepted"] if changes else []

    if lost:
        notices.append(f"{lost} letter(s) missing from the pages: cut off by the layout, or without a font")

    return Document(pages=pages, notices=notices)
