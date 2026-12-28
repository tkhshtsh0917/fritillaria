"""Command line.

``fritillaria FILE [-o OUT]`` writes one file as Markdown. ``fritillaria --compare FILE FILE ... -o FOLDER`` compares files
made from the same form and writes the filled-in values of each, with their labels.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from fritillaria.compare import filled_values
from fritillaria.filled import fields_to_text
from fritillaria.libreoffice import ConversionError
from fritillaria.model import Document
from fritillaria.reader import read
from fritillaria.render import to_markdown


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Turn an Excel or Word file into searchable text.")
    parser.add_argument("files", type=Path, nargs="+", metavar="FILE")
    parser.add_argument("-o", "--output", type=Path, help="write here (a folder with --compare)")
    parser.add_argument("--compare", action="store_true", help="files share one form: write only the filled-in values")
    parser.add_argument("--json", action="store_true", help="write JSON with cell addresses")
    parser.add_argument("--comments", action="store_true", help="include cell comments in Markdown")
    parser.add_argument("--join-boxes", action="store_true", help="join values written one character per box")
    parser.add_argument("--force", action="store_true", help="overwrite existing output files")
    args = parser.parse_args()

    if len(args.files) > 1 and not args.compare:
        parser.error("give one file, or add --compare for files made from the same form")

    if args.compare and not args.output:
        parser.error("--compare needs -o FOLDER")

    return args


def _read(path: Path, join_boxes: bool) -> Document:
    document = read(path, join_boxes=join_boxes)

    for notice in document.notices:
        print(f"note: {path.name}: {notice}", file=sys.stderr)

    return document


def _write(path: Path, text: str, force: bool) -> None:
    if path.exists() and not force:
        raise FileExistsError(f"{path} already exists (use --force to overwrite)")

    path.write_text(text, encoding="utf-8")


def _one(args: argparse.Namespace) -> None:
    document = _read(args.files[0], args.join_boxes)

    if args.json:
        text = json.dumps(asdict(document), ensure_ascii=False, indent=2) + "\n"
    else:
        text = to_markdown(document, comments=args.comments)

    if args.output:
        _write(args.output, text, args.force)
    else:
        sys.stdout.write(text)


def _compare(args: argparse.Namespace) -> None:
    results = filled_values([_read(path, args.join_boxes) for path in args.files])
    names = [path.name + (".json" if args.json else ".txt") for path in args.files]

    if len(set(names)) < len(names):
        raise ValueError("two files have the same name")

    args.output.mkdir(parents=True, exist_ok=True)

    for name, sheets in zip(names, results, strict=True):
        rows = json.dumps([asdict(sheet) for sheet in sheets], ensure_ascii=False, indent=2) + "\n"
        _write(args.output / name, rows if args.json else fields_to_text(sheets), args.force)


def main() -> None:
    args = _arguments()

    try:
        if args.compare:
            _compare(args)
        else:
            _one(args)
    except (ConversionError, ValueError, OSError) as error:
        sys.exit(f"fritillaria: {error}")


if __name__ == "__main__":
    main()
