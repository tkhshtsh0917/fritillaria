"""Small helpers for reading the XML parts inside .xlsx and .docx files."""

from __future__ import annotations

import posixpath
import zipfile
from pathlib import Path
from xml.etree import ElementTree

MAX_PART_BYTES = 300 * 1024 * 1024
"""Largest XML part that is read. It guards against archives that expand without bound."""


class Package:
    """Read-only access to an Office Open XML file."""

    def __init__(self, path: Path) -> None:
        self._zip = zipfile.ZipFile(path)
        self._names = set(self._zip.namelist())

    def __enter__(self) -> Package:
        return self

    def __exit__(self, *_: object) -> None:
        self._zip.close()

    def xml(self, name: str) -> ElementTree.Element | None:
        """Return the root of a part, or None when the part does not exist.

        Raises:
            ValueError: The part is larger than ``MAX_PART_BYTES``.
        """
        if name not in self._names:
            return None

        if self._zip.getinfo(name).file_size > MAX_PART_BYTES:
            raise ValueError(f"{name} is too large to read")

        return ElementTree.fromstring(self._zip.read(name))

    def links(self, part: str) -> dict[str, tuple[str, str]]:
        """Map relationship ids of ``part`` to (short type, target part)."""
        folder, name = posixpath.split(part)
        root = self.xml(f"{folder}/_rels/{name}.rels")
        found = {}

        for item in root if root is not None else ():
            if item.get("TargetMode") == "External":
                continue

            target = item.get("Target", "")
            path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(f"{folder}/{target}")
            found[item.get("Id", "")] = (item.get("Type", "").rsplit("/", 1)[-1], path)

        return found


def local(element: ElementTree.Element) -> str:
    """Tag name without its namespace; transitional and strict files use different ones."""
    return element.tag.rsplit("}", 1)[-1]


def attribute(element: ElementTree.Element, name: str) -> str | None:
    """Attribute value by local name, whatever its namespace."""
    return next((v for k, v in element.attrib.items() if k.rsplit("}", 1)[-1] == name), None)


def is_on(value: str | None) -> bool:
    """Interpret an XML boolean attribute."""
    return value in ("1", "true", "on")
