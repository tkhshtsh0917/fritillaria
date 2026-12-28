# Evaluation

Measured on 27 December 2026 (BM25) and 28 December 2026 (embedding model), before the first release. The code, the questions and the criteria were fixed before the measurement, which was run once.

## Data

- **Forms.** 22 Excel forms published by Japanese ministries: customs (6), worker dispatching (5), radio stations (2), transport (6) and agriculture (3). None of them was used to develop fritillaria.
- **Values.** Each form was filled in five times with made-up values, which gives 110 files and 2,702 scored values.
- **Questions.** 770 questions, six to eight for each form, asked of all five copies. They avoid the words of the labels, as in 「〇〇貿易が国内で直せなかったのはなぜですか」 for a field labelled 「本邦において加工することが困難な理由」. They were written by the developers, not by users of such documents.

The data is not published yet.

## Method

Every tool's text was cut into passages of 400 visible characters, each preceded by the first 120 characters of its document. The search ran over the passages of all 110 files. BM25 used pairs of characters; the embedding model was [ruri-v3-30m](https://huggingface.co/cl-nagoya/ruri-v3-30m), on macOS. PDFs were made with LibreOffice.

The figures are means over forms. The intervals are 95% bootstrap intervals that resample forms.

## Search

How often the passage that holds the answer came first, and among the first five:

| Text given to the search | BM25: first | BM25: first five | ruri-v3-30m: first | ruri-v3-30m: first five |
| --- | --- | --- | --- | --- |
| fritillaria, copies compared | 0.547 | 0.848 | 0.537 | 0.761 |
| ExStruct | 0.458 | 0.712 | 0.467 | 0.751 |
| fritillaria, Markdown | 0.402 | 0.668 | 0.391 | 0.658 |
| PDF fitted to one page wide, PyMuPDF | 0.394 | 0.670 | 0.402 | 0.709 |
| PDF, PyMuPDF | 0.367 | 0.653 | 0.362 | 0.671 |
| PDF, PyMuPDF4LLM | 0.329 | 0.532 | not run | not run |
| MarkItDown | 0.190 | 0.311 | not run | not run |
| Docling | 0.135 | 0.247 | not run | not run |

Difference between "copies compared" and two of the others, for the first place:

| Compared with | BM25 | ruri-v3-30m |
| --- | --- | --- |
| PDF, PyMuPDF | +0.180 [0.103, 0.270] | +0.174 [0.094, 0.258] |
| ExStruct | +0.089 [0.031, 0.158] | +0.069 [−0.035, 0.163] |

Finding the right document, rather than the passage in it, was not better: 0.735 against 0.778 for PDF with BM25, a difference of −0.043 [−0.118, 0.026].

ExStruct reads one file at a time. Comparing copies needs at least two files of the same form, and these figures come from five.

## Criteria set beforehand

| Criterion | Result | Met |
| --- | --- | --- |
| "Copies compared" beats PDF with PyMuPDF in BM25 search: the lower end of the interval is above zero | +0.180 [0.103, 0.270] | Yes |
| The Markdown is at most 1.5 times as long as its visible characters | 1.31 | Yes |
| At least 99.5% of the values survive, in both outputs | all 2,702 in both | Yes |
| In the Markdown, the share of values that still have their label drops by at most 0.02 from the version before | 0.927 to 0.850, a drop of 0.078 | **No** |

The last one failed because a row that holds only units, such as 円 or ℃, cut a table between its header and its values. This was corrected after the measurement. On the same forms the share is now 0.924, but that figure is no independent test, because the correction was made with these forms in view. The search figures above are from before the correction.

## Limits

- No document from a company was used. Government forms with made-up values may be tidier than real ones.
- Only one embedding model was tried, and it is a small one.
- Excel itself was not used, neither to make the PDFs nor to check the values.
