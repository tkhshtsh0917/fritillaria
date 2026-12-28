# fritillaria

[![checks](https://github.com/tkhshtsh0917/fritillaria/actions/workflows/ci.yml/badge.svg)](https://github.com/tkhshtsh0917/fritillaria/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Turn Excel and Word forms into searchable text, with the values a person sees on screen, and without the parts that were hidden.

Many Japanese business forms are drawn in Excel on a fine grid of merged cells. Converting them to PDF first is common, but it can cut off long text, turn numbers into `###`, spread one row over several pages, drop cells outside the print area, and print hidden sheets. fritillaria does not use PDF for spreadsheets:

- **Values** come from LibreOffice's "as shown" CSV export, so dates, currency and percentages look like the screen.
- **Layout** comes from the `.xlsx` file itself: cell addresses, merged ranges, hidden rows, columns and sheets, struck-through cells, comments, and text in shapes.

Given several copies of one form, it can also tell the printed form from what was filled in, and write each value with its labels. Word files go through PDF, after tracked changes have been accepted.

The name is a flower with chequered petals.

## Install

```bash
pip install "fritillaria @ git+https://github.com/tkhshtsh0917/fritillaria.git"
```

You need Python 3.11 or later, and LibreOffice 7.2 or later (`soffice` on the path, or the macOS app). fritillaria is not on PyPI.

## Usage

### Read one file

```python
import fritillaria

document = fritillaria.read("form.xlsx")

print(fritillaria.to_markdown(document))
print(document.notices)  # what was left out
print(document.sheets[0].cells[0].ref)  # address in the original sheet
```

```bash
fritillaria form.xlsx
fritillaria form.xlsx --json -o form.json
```

### Compare copies of one form

Give two or more files made from the same form. Text that most of the copies share is taken as printed, and the rest as filled in. Five or more copies give steadier results.

```python
documents = [fritillaria.read(path) for path in ("a.xlsx", "b.xlsx", "c.xlsx")]

for sheets in fritillaria.filled_values(documents):
    print(fritillaria.fields_to_text(sheets))
```

The first copy comes out as:

```text
## Notice
Change in the number of trucks Company

Company: Kirinuma Transport
Reason: More early deliveries
Depot: North depot; Trucks: 4; Largest load: 9.5 t
Depot: Harbour depot; Trucks: 2; Largest load: 3.0 t
```

```bash
fritillaria --compare a.xlsx b.xlsx c.xlsx -o texts
```

Index this next to the Markdown of the file, not instead of it: a value that is the same in every copy looks printed, and is left out here.

## How well it works

On 22 Japanese government forms, filled in with made-up values and asked about in 770 questions, the passage with the answer came first this often:

| Text given to the search | BM25 | ruri-v3-30m |
| --- | --- | --- |
| fritillaria, copies compared | 0.547 | 0.537 |
| ExStruct | 0.458 | 0.467 |
| fritillaria, Markdown | 0.402 | 0.391 |
| PDF, read with PyMuPDF | 0.367 | 0.362 |

The lead over PDF holds with both searches. The lead over ExStruct holds with BM25 only: with the embedding model, the 95% interval of the difference includes zero. [The evaluation](docs/evaluation.md) has the intervals, the other tools, how the forms were made, and one criterion that was not met.

## What is left out

| Content | Result |
| --- | --- |
| Hidden sheets, rows and columns | Left out, and announced in `notices` |
| Values hidden by a `;;;` number format | Left out |
| Text of a Word file that its PDF lacks: cut off by a cell or a shape, or without a font | Missing, and the letters are counted in `notices` |
| Document properties such as the author | Left out |
| Comments | In `Sheet.comments`; in Markdown only with `comments=True` |

This is not a redaction tool. White text, text covered by a shape, and cells outside the print area do come out.

## Limits

- Circles drawn around a choice are announced in `notices`, but the chosen option is not worked out.
- Strikethrough is detected for whole cells, not for part of a cell.
- In `.xls` files, text in shapes may come after the table instead of in the cell below the shape.
- Charts, images, and headers and footers of spreadsheets are not read.
- `join_boxes=True` joins values written one character per box. It can also join single digits in narrow tables.
- Labels are worked out from positions. On forms with an unusual layout, a value can get a wrong label or none.
- Each file starts LibreOffice, in a temporary profile with macros and link updates turned off. Treat untrusted files with the same care as when opening them by hand.
- The values are LibreOffice's. They have not been compared with what Excel shows.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the setup and the checks.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
