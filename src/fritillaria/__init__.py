"""Turn Excel and Word files into searchable text without losing or leaking content."""

from fritillaria.compare import filled_values
from fritillaria.filled import Field, FilledSheet, Section, fields_to_text
from fritillaria.libreoffice import ConversionError
from fritillaria.model import Cell, Document, Note, Sheet
from fritillaria.reader import read
from fritillaria.render import to_markdown

__all__ = [
    "Cell",
    "ConversionError",
    "Document",
    "Field",
    "FilledSheet",
    "Note",
    "Section",
    "Sheet",
    "fields_to_text",
    "filled_values",
    "read",
    "to_markdown",
]

__version__ = "0.1.0.dev0"
