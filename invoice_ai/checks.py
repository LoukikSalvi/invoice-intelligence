"""Checks that need no training data: they use rules every correct invoice obeys."""
import re
from datetime import datetime

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_check_character(first14):
    total = 0
    for i, c in enumerate(first14):
        product = CHARS.index(c) * (2 if i % 2 else 1)
        total += product // 36 + product % 36
    return CHARS[(36 - total % 36) % 36]


def problems(fields):
    """Return the reasons an invoice needs a person. An empty list means it passed."""
    found = [f"missing {k}" for k, v in fields.items() if v is None]
    gstin = fields.get("gstin")
    if gstin and (not GSTIN.match(gstin) or gstin_check_character(gstin[:14]) != gstin[14]):
        found.append("GSTIN check failed")
    if fields.get("date"):
        try:
            datetime.strptime(fields["date"], "%Y-%m-%d")
        except ValueError:
            found.append("impossible date")
    amounts = [fields.get(k) for k in ("subtotal", "tax", "total")]
    if None not in amounts and abs(amounts[0] + amounts[1] - amounts[2]) > 0.01:
        found.append("subtotal + tax does not equal total")
    return found
