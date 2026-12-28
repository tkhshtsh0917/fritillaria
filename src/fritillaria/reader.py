"""Entry point: choose a reader from the file name."""

from __future__ import annotations

from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fritillaria.libreoffice import ConversionError
from fritillaria.model import Document
from fritillaria.spreadsheet import read_spreadsheet
from fritillaria.text_document import read_text_document

SPREADSHEETS = {".xlsx", ".xlsm", ".xls"}
TEXT_DOCUMENTS = {".docx", ".doc"}


def read(path: str | Path, *, timeout: float = 180, join_boxes: bool = False) -> Document:
    """Read an Excel or Word file.

    Args:
        path: File to read. It is copied first and never changed.
        timeout: Limit in seconds for each LibreOffice run.
        join_boxes: Join values written one character per box, as in some printed forms. It is off by default
            because it can also join neighbouring digits in a statistical table with narrow columns.

    Raises:
        ValueError: The file type is not supported.
        ConversionError: The file is damaged, or LibreOffice is missing, failed, or took too long.
    """
    source = Path(path)
    suffix = source.suffix.lower()

    try:
        if suffix in SPREADSHEETS:
            return read_spreadsheet(source, timeout, join_boxes=join_boxes)

        if suffix in TEXT_DOCUMENTS:
            return read_text_document(source, timeout)
    except (BadZipFile, ParseError) as error:
        raise ConversionError(f"{source.name} is damaged: {error}") from error

    raise ValueError(f"unsupported file type: {suffix or source.name}")
