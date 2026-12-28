"""Find out whether text of a Word file did not reach the pages of its PDF."""

from __future__ import annotations

import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from fritillaria.package import local

# Headers and footers are left out: a file can hold some that no page shows.
BODY = ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml")
OFF = {"0", "false", "off"}


def _is_hidden(run: ElementTree.Element) -> bool:
    """Whether a run has the "hidden" font setting."""
    marks = (e for p in run if local(p) == "rPr" for e in p if local(e) == "vanish")

    return any(OFF.isdisjoint(e.attrib.values()) for e in marks)


def _text(element: ElementTree.Element) -> str:
    """Join the text below ``element`` that is meant to be seen."""
    tag = local(element) if "wordprocessingml" in element.tag else ""

    # "Fallback" repeats a drawing for older programs.
    if local(element) == "Fallback" or (tag == "r" and _is_hidden(element)):
        return ""

    return element.text or "" if tag == "t" else "".join(_text(child) for child in element)


def _letters(text: str) -> Counter[str]:
    return Counter(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c)[0] in "LN")


def count_lost_letters(source: Path, pages: list[str]) -> int:
    """Count the letters and digits in the body of a .docx file that are not on ``pages``."""
    with zipfile.ZipFile(source) as package:
        parts = [name for name in BODY if name in package.namelist()]
        body = "\n".join(_text(ElementTree.fromstring(package.read(name))) for name in parts)

    return (_letters(body) - _letters("\n".join(pages))).total()
