# Changelog

Before 1.0.0, any version may change any interface.

## Unreleased

### Added

- `read` turns an Excel or Word file into a `Document`: the values as shown on screen, with the address of each cell, without hidden sheets, rows and columns.
- `to_markdown` writes a document as Markdown, with a sheet split into tables where the columns change.
- `filled_values` compares documents made from one form, and tells what was filled in from what is printed on the form. `fields_to_text` writes the values with their labels.
- The `fritillaria` command.
