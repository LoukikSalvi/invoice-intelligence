import random

from invoice_ai.checks import problems
from invoice_ai.extract import flexible_extractor, parse_amount
from invoice_ai.pipeline import process
from invoice_ai.synthetic import make_invoice


def clean(seed=0):
    return make_invoice(random.Random(seed), error_rate=0)


def test_clean_invoices_in_every_layout_are_read_correctly():
    for seed in range(60):
        text, truth = clean(seed)
        assert flexible_extractor(text) == truth
        assert process(text)["route"] == "accept"


def test_wrong_total_goes_to_review():
    _, truth = clean()
    assert problems({**truth, "total": truth["total"] + 10}) == ["subtotal + tax does not equal total"]


def test_changed_gstin_goes_to_review():
    _, truth = clean()
    digit = "1" if truth["gstin"][8] != "1" else "2"
    bad = truth["gstin"][:8] + digit + truth["gstin"][9:]
    assert "GSTIN check failed" in problems({**truth, "gstin": bad})


def test_missing_field_goes_to_review():
    assert process("Invoice No: AC-1")["route"] == "review"


def test_common_scan_swaps_in_amounts_are_repaired():
    assert parse_amount("Rs. 1,O5l.S0") == 1051.50


def test_custom_extractor_is_still_checked():
    bad = lambda text: {"invoice_no": "X", "date": "2026-01-01", "gstin": None,
                        "subtotal": 1.0, "tax": 1.0, "total": 5.0}
    assert process("anything", bad)["route"] == "review"
