# Invoice Intelligence: technical documentation

## Problem

Extraction tools read most fields correctly, but a small share of wrong amounts causes wrong payments. The aim is to know **which** invoices to doubt.

## Method

1. Find each field using label synonyms.
2. Convert dates to one format and repair common scan swaps in amounts, such as O for 0.
3. Check that nothing is missing, subtotal plus tax equals total, the date exists, and the GSTIN check character is right.
4. Accept the invoice, or send it to a person with the reasons.

## Design decisions

| Decision | Reason | Trade-off |
| --- | --- | --- |
| Rules for checking | They need no training data and are easy to explain | They only cover what the page can prove |
| Repair letters in amounts only | A letter in an amount is always wrong | Invoice numbers are left as read |
| Any failed check means review | Safer for payments | More manual work |
| Extractor is a plain function | Swap in an LLM without changing the checks | You handle the LLM call |

## The web app

| Decision | Reason | Trade-off |
| --- | --- | --- |
| Corrections are checked again | A reviewer can also make a typing mistake | An override needs a written note |
| Decisions are final | Keeps the audit trail simple | A wrong decision needs a new entry |
| Duplicate check on number and GSTIN | Paying twice is a costly error | Misses duplicates with a misread number |
| SQLite, one short transaction per request | No separate database to run | Suits one server and low volume |
| Export has cleared invoices only | Unreviewed amounts cannot reach payment | None |

The duplicate check runs only in the app. It is not part of the measured results.

## Evaluation

An invoice counts as correct only if all six fields match the true values. "Accepted with an error" counts invoices that passed but had at least one wrong field. Without checks, an invoice is accepted when every field could be read.

## How to extend it

- **LLM extractor:** write a function that returns the six fields and call `process(text, my_extractor)`.
- **New layout:** add label words to `LABELS` in `extract.py`.
- **New check:** add a rule to `problems` in `checks.py`. Matching purchase orders would catch wrong invoice numbers.

## Reproduce the results

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest
python -m invoice_ai --chart
```

Random seeds are fixed. Small differences are possible with other library versions.
