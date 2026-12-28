# Invoice Intelligence

![Python](https://img.shields.io/badge/Python-3.11--3.13-blue) ![Review](https://img.shields.io/badge/Review-human%20in%20the%20loop-orange) ![Licence](https://img.shields.io/badge/Licence-MIT-green)

Reads invoices with varied layouts, **checks the numbers**, and sends doubtful ones to a person.

> Reference implementation. Every invoice, supplier and tax number is randomly generated and fictional.

![The review screen showing an invoice whose total does not add up](docs/app.png)

**At a glance**

- A working web app: upload, check, correct, approve or reject, export
- Handles three layouts, several date formats and common scan errors
- Checks arithmetic, dates and the GSTIN check character
- Cuts invoices accepted with an error from **91 to 29** out of 500
- Any extractor can be plugged in, including one that calls an LLM

## Run the app

Use Python 3.11 to 3.13.

```bash
pip install -r requirements.txt
uvicorn --factory invoice_ai.app:create_app --port 8000
```

Open http://localhost:8000. API documentation is at http://localhost:8000/docs. To start with ten fictional invoices, set `DEMO_MODE=1` first.

With Docker:

```bash
docker build -t invoice-intelligence .
docker run -p 8000:8000 -e DEMO_MODE=1 invoice-intelligence
```

| Setting | Meaning | Default |
| --- | --- | --- |
| `DATABASE` | Path of the SQLite file | `invoices.db` |
| `DEMO_MODE` | `1` loads samples and shows a reset button | off |
| `MAX_INVOICES` | Most invoices the app will store | 2000 |

## How it works

```mermaid
flowchart LR
    I[Invoice text] --> E[Extract six fields]
    E --> C{Checks pass?}
    C -- yes --> A[Accept]
    C -- no --> H[Person corrects, approves or rejects]
    H --> L[Audit trail]
    A --> X[CSV for payment]
    H -- approved --> X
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

## Reproduce the results

```bash
python -m invoice_ai          # compare the approaches
python -m invoice_ai --demo   # see one accepted and one reviewed invoice
pip install -r requirements-dev.txt && python -m pytest
```

## Project structure

```text
invoice_ai/
  extract.py     fixed and flexible extractors
  checks.py      arithmetic, date and GSTIN checks
  pipeline.py    accept or send to review
  synthetic.py   fictional invoices with scan errors
  app.py         web app and API (FastAPI)
  store.py       SQLite storage, decisions and audit trail
  static/        the review screen
samples/         ten fictional invoices
tests/           automated tests
```

## Limits

- **There is no login. Do not use it with real invoices as it is.** [docs/ROLLOUT.md](docs/ROLLOUT.md) lists what to add first.
- It reads PDFs that contain text. Scanned images need OCR.
- The reader uses pattern rules, not an LLM. You can plug one in and keep the same checks.
- Synthetic invoices are simpler than real ones, so expect lower accuracy on your own documents.
- It assumes one 18% tax line and does not read item tables.

## Documentation

Method, design decisions and extension points: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md)

## Author

**Dr. Loukik Salvi**, AI engineer, researcher and trainer · [LinkedIn](https://www.linkedin.com/in/dr-loukik-salvi-589510164)

MIT License
