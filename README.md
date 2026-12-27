# Invoice Intelligence

![Python](https://img.shields.io/badge/Python-3.11%2B-blue) ![Review](https://img.shields.io/badge/Review-human%20in%20the%20loop-orange) ![Licence](https://img.shields.io/badge/Licence-MIT-green)

Reads invoices with varied layouts, **checks the numbers**, and sends doubtful ones to a person.

> Reference implementation. Every invoice, supplier and tax number is randomly generated and fictional.

**At a glance**

- Handles three layouts, several date formats and common scan errors
- Checks arithmetic, dates and the GSTIN check character
- Cuts invoices accepted with an error from **91 to 29** out of 500
- Any extractor can be plugged in, including one that calls an LLM

## How it works

```mermaid
flowchart LR
    I[Invoice text] --> E[Extract six fields]
    E --> C{Checks pass?}
    C -- yes --> A[Accept]
    C -- no --> H[Person reviews, with reasons]
```

## Comparison of results

500 synthetic invoices, each field with a 6% chance of one scan error.

![Automation and hidden errors for three approaches](docs/comparison.png)

| Approach | Field accuracy | Processed automatically | Accepted with an error |
| --- | --- | --- | --- |
| Fixed template | 31.4% | 29.2% | 36 of 500 |
| Flexible extraction | 96.1% | **97.0%** | 91 of 500 |
| Flexible extraction + checks | 96.1% | 84.6% | **29 of 500** |

**What this shows:** the checks do not make reading more accurate. They find errors, at the cost of sending about 15% of invoices to a person. Most errors that still slip through are in invoice numbers (22 of 29), because nothing on the page can confirm them.

## Run it

```bash
python -m invoice_ai          # compare the approaches
python -m invoice_ai --demo   # see one accepted and one reviewed invoice
pip install -r requirements.txt && python -m pytest
```

## Project structure

```text
invoice_ai/
  extract.py     fixed and flexible extractors
  checks.py      arithmetic, date and GSTIN checks
  pipeline.py    accept or send to review
  synthetic.py   fictional invoices with scan errors
tests/           automated tests
```

## Limits

- Input is text. Add an OCR tool to read images or PDFs.
- Synthetic invoices are simpler than real ones, so expect lower accuracy on your own documents.
- It assumes one 18% tax line and does not read item tables.

## Documentation

Method, design decisions and extension points: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md)

## Author

**Dr. Loukik Salvi**, AI engineer, researcher and trainer · [LinkedIn](https://www.linkedin.com/in/dr-loukik-salvi-589510164)

MIT License
