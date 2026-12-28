"""Accept tracked changes in a .docx file, so that old and new wording do not run together."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from fritillaria.package import local

STORY = re.compile(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml")
REMOVED = {"del", "moveFrom"}
KEPT = {"ins", "moveTo"}


def _word_tag(element: ElementTree.Element) -> str:
    """Local tag name for WordprocessingML elements, or "" for others.

    Drawings have their own ``moveTo`` (the start of an outline), which is not a tracked change.
    """
    return local(element) if "wordprocessingml" in element.tag else ""


def _is_deleted_row(element: ElementTree.Element) -> bool:
    properties = (e for e in element if local(e) == "trPr")

    return local(element) == "tr" and any(local(e) == "del" for p in properties for e in p)


def _accept(element: ElementTree.Element) -> int:
    """Drop deleted content and unwrap inserted content below ``element``. Return the number of changes."""
    changes, children = 0, []

    for child in element:
        if _word_tag(child) in REMOVED or _is_deleted_row(child):
            changes += 1
            continue

        changes += _accept(child)

        if _word_tag(child) in KEPT:
            changes += 1
            children += list(child)
        else:
            children.append(child)

    if changes:
        element[:] = children

    return changes


def accept_revisions(source: Path, target: Path) -> int:
    """Copy ``source`` to ``target`` with all tracked changes accepted.

    Returns:
        The number of tracked changes. ``target`` is written either way.
    """
    changes = 0

    with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            data = old.read(name)

            if STORY.fullmatch(name):
                for _, (prefix, uri) in ElementTree.iterparse(old.open(name), events=("start-ns",)):
                    ElementTree.register_namespace(prefix, uri)

                root = ElementTree.fromstring(data)

                # Rewriting drops unused namespace declarations, so leave parts without changes alone.
                if found := _accept(root):
                    changes += found
                    data = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)

            new.writestr(name, data)

    return changes
