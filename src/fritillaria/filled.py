"""Filled-in values with their labels, and their form as text."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    """A filled-in value. ``labels`` runs from the outermost label to the nearest."""

    ref: str
    labels: tuple[str, ...]
    value: str


@dataclass(frozen=True)
class Section:
    """Rows of values under one heading, which is empty where the form has none."""

    heading: str
    rows: list[list[Field]]


@dataclass(frozen=True)
class FilledSheet:
    """The values of one sheet. ``title`` is the printed text that comes first on the sheet."""

    name: str
    title: str
    sections: list[Section]


def _line(row: list[Field]) -> str:
    """Join the values of a row. Leading labels are not repeated while they stay the same."""
    parts = []
    before: tuple[str, ...] = ()

    for field in row:
        same = 0

        while same < min(len(before), len(field.labels)) - 1 and before[same] == field.labels[same]:
            same += 1

        parts.append(f"{' / '.join(field.labels[same:])}: {field.value}" if field.labels else field.value)
        before = field.labels

    return "; ".join(parts)


def fields_to_text(sheets: list[FilledSheet]) -> str:
    """Write one line per row: ``label / label: value; label: value``."""
    blocks = []

    for sheet in sheets:
        blocks.append(f"## {sheet.name}\n{sheet.title}")

        for section in sheet.sections:
            heading = [f"### {section.heading}"] if section.heading else []
            blocks.append("\n".join([*heading, *map(_line, section.rows)]))

    return "\n\n".join(blocks) + "\n"
