"""Web app and API: uvicorn --factory invoice_ai.app:create_app --port 8000"""
import csv
import io
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader

from .extract import FIELDS, flexible_extractor
from .store import DecisionError, Store

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 1_000_000
MAX_INVOICES = int(os.environ.get("MAX_INVOICES", "2000"))
AMOUNTS = ("subtotal", "tax", "total")


class NewInvoice(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
    source: str = Field(default="pasted text", max_length=200)


class Decision(BaseModel):
    action: Literal["approve", "reject"]
    reviewer: str = Field(min_length=1, max_length=80)
    note: str = Field(default="", max_length=500)
    fields: dict[str, str | float | None] = {}


def clean_changes(raw):
    """Turn reviewer input into the types the checks expect."""
    changes = {}
    for key, value in raw.items():
        if key not in FIELDS:
            raise HTTPException(422, f"Unknown field: {key}")
        if value is None or str(value).strip() == "":
            changes[key] = None
        elif key in AMOUNTS:
            try:
                amount = round(float(str(value).replace(",", "")), 2)
            except ValueError:
                raise HTTPException(422, f"{key} must be a number")
            if not 0 <= amount < 1e12:      # also refuses nan and infinity
                raise HTTPException(422, f"{key} is out of range")
            changes[key] = amount
        elif key == "date":
            try:
                changes[key] = datetime.strptime(str(value).strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                raise HTTPException(422, "date must look like 2026-04-15")
        else:
            changes[key] = str(value).strip().upper()[:40]
    return changes


def read_file(name, data):
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 1 MB")
    if name.lower().endswith(".pdf"):
        try:
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages[:5])
        except Exception:
            raise HTTPException(422, "This PDF could not be read")
        if not text.strip():
            raise HTTPException(422, "This PDF has no text. It is probably a scan and needs OCR first.")
    elif name.lower().endswith(".txt"):
        text = data.decode("utf-8", errors="replace")
    else:
        raise HTTPException(415, "Upload a .pdf or .txt file")
    if not text.strip():
        raise HTTPException(422, "The file is empty")
    return text[:20_000]


def create_app(db_path=None, demo=None):
    store = Store(db_path or os.environ.get("DATABASE", "invoices.db"))
    demo = os.environ.get("DEMO_MODE") == "1" if demo is None else demo
    app = FastAPI(title="Invoice Intelligence", version="1.0")

    def add(text, source):
        if store.metrics()["total"] >= MAX_INVOICES:
            raise HTTPException(409, "The invoice limit has been reached")
        return store.get(store.add(text, flexible_extractor(text), source))

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(ROOT / "static" / "index.html")

    @app.get("/health")
    def health():
        store.metrics()
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        return {"demo": demo}

    @app.get("/api/invoices")
    def list_invoices(status: Literal["accepted", "review", "approved", "rejected"] | None = None):
        return store.list(status)

    @app.post("/api/invoices", status_code=201)
    def add_invoice(new: NewInvoice):
        return add(new.text, new.source)

    @app.post("/api/invoices/upload", status_code=201)
    def upload(file: UploadFile):
        name = file.filename or "upload"
        return add(read_file(name, file.file.read(MAX_BYTES + 1)), name[:200])

    @app.get("/api/invoices/{invoice_id}")
    def get_invoice(invoice_id: int):
        invoice = store.get(invoice_id)
        if invoice is None:
            raise HTTPException(404, "Invoice not found")
        return invoice

    @app.post("/api/invoices/{invoice_id}/decision")
    def decide(invoice_id: int, decision: Decision):
        try:
            store.decide(invoice_id, decision.action, decision.reviewer.strip() or "unknown",
                         clean_changes(decision.fields), decision.note.strip())
        except KeyError:
            raise HTTPException(404, "Invoice not found")
        except DecisionError as error:
            raise HTTPException(409, str(error))
        return store.get(invoice_id)

    @app.get("/api/metrics")
    def metrics():
        return store.metrics()

    @app.get("/api/export.csv")
    def export():
        """Only invoices cleared for payment: accepted or approved."""
        def safe(value):   # stop a spreadsheet from running text as a formula
            text = "" if value is None else str(value)
            return "'" + text if text[:1] in ("=", "+", "-", "@", "\t") else text
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["id", "status", *FIELDS])
        for i in reversed(store.list()):
            if i["status"] in ("accepted", "approved"):
                writer.writerow([i["id"], i["status"], *(safe(i["fields"][f]) for f in FIELDS)])
        return Response(out.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=cleared-invoices.csv"})

    if demo:
        @app.post("/api/demo/reset")
        def reset():
            """Replace everything with the fictional samples."""
            store.clear()
            for path in sorted((ROOT.parent / "samples").glob("*.txt")):
                add(path.read_text(encoding="utf-8"), path.name)
            return store.metrics()

    return app

