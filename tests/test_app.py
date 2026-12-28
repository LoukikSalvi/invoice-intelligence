from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from invoice_ai.app import create_app

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
WRONG_TOTAL = (SAMPLES / "01-wrong-total.txt").read_text()
CLEAN = (SAMPLES / "04-clean.txt").read_text()


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "test.db", demo=True))


def send(client, text):
    return client.post("/api/invoices", json={"text": text}).json()


def decide(client, invoice_id, **body):
    return client.post(f"/api/invoices/{invoice_id}/decision", json={"reviewer": "Test", **body})


def test_clean_invoice_is_accepted(client):
    assert send(client, CLEAN)["status"] == "accepted"


def test_wrong_total_is_corrected_then_approved(client):
    invoice = send(client, WRONG_TOTAL)
    assert invoice["status"] == "review"
    assert decide(client, invoice["id"], action="approve").status_code == 409
    done = decide(client, invoice["id"], action="approve", fields={"total": "63,961.89"}).json()
    assert done["status"] == "approved" and done["issues"] == []
    assert "68961.89 -> 63961.89" in done["events"][-1]["detail"]
    assert client.get("/api/metrics").json()["corrected"] == 1


def test_duplicate_goes_to_review(client):
    send(client, CLEAN)
    assert "duplicate" in send(client, CLEAN)["issues"][0]


def test_decision_is_final_and_reject_needs_a_reason(client):
    invoice = send(client, WRONG_TOTAL)
    assert decide(client, invoice["id"], action="reject").status_code == 409
    assert decide(client, invoice["id"], action="reject", note="Wrong supplier").status_code == 200
    assert decide(client, invoice["id"], action="approve", note="x").status_code == 409


@pytest.mark.parametrize("fields", [{"total": "nan"}, {"total": "abc"}, {"date": "2026-02-30"}, {"other": "1"}])
def test_bad_corrections_are_refused(client, fields):
    invoice = send(client, WRONG_TOTAL)
    assert decide(client, invoice["id"], action="approve", note="x", fields=fields).status_code == 422


def test_export_has_only_cleared_invoices_and_no_formulas(client):
    client.post("/api/demo/reset")
    rows = client.get("/api/export.csv").text.strip().splitlines()
    assert len(rows) == 1 + client.get("/api/metrics").json()["accepted"]
    invoice = send(client, WRONG_TOTAL.replace("AC-31043", "=1+1"))
    decide(client, invoice["id"], action="approve", note="test")
    assert "'=1+1" in client.get("/api/export.csv").text


def test_uploads(client):
    up = lambda name, data: client.post("/api/invoices/upload", files={"file": (name, data)})
    assert up("a.txt", CLEAN.encode()).status_code == 201
    assert up("a.exe", b"x").status_code == 415
    assert up("a.pdf", b"not a pdf").status_code == 422
    assert up("a.txt", b"x" * 1_000_001).status_code == 413


def test_reset_exists_only_in_demo_mode(tmp_path):
    client = TestClient(create_app(tmp_path / "real.db", demo=False))
    assert client.post("/api/demo/reset").status_code in (404, 405)
    assert client.get("/health").json() == {"status": "ok"}
