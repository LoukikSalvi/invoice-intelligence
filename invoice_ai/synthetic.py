"""Fictional invoices with scan errors. The true values are kept for scoring."""
import random
from datetime import date, timedelta

from .checks import gstin_check_character

LAYOUTS = [
    {"invoice_no": "Invoice No:", "date": "Invoice Date:", "gstin": "GSTIN:", "subtotal": "Subtotal:",
     "tax": "GST 18%:", "total": "Grand Total:", "fmt": "%d/%m/%Y", "money": "Rs. {:,.2f}"},
    {"invoice_no": "Bill No.", "date": "Dated", "gstin": "GST Reg", "subtotal": "Taxable Value",
     "tax": "Total Tax", "total": "Amount Payable", "fmt": "%d-%b-%Y", "money": "INR {:,.2f}"},
    {"invoice_no": "INV REF -", "date": "Date -", "gstin": "GST No -", "subtotal": "Amount before tax -",
     "tax": "Tax Amount -", "total": "TOTAL DUE -", "fmt": "%d.%m.%Y", "money": "{:.2f}"},
]
SWAPS = {"0": "O", "1": "l", "5": "S", "8": "B", "3": "8", "6": "5", "7": "1"}


def make_gstin(rng):
    letters = "".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=5))
    first14 = f"27{letters}{rng.randint(1000, 9999)}{rng.choice('ABCDEFGHJK')}1Z"
    return first14 + gstin_check_character(first14)


def scan_error(rng, text):
    spots = [i for i, c in enumerate(text) if c in SWAPS]
    if not spots:
        return text
    i = rng.choice(spots)
    return text[:i] + SWAPS[text[i]] + text[i + 1:]


def make_invoice(rng, error_rate=0.06):
    subtotal = round(rng.uniform(500, 200000), 2)
    tax = round(subtotal * 0.18, 2)
    day = date(2026, 1, 1) + timedelta(days=rng.randrange(330))
    truth = {"invoice_no": f"{rng.choice(['AC', 'TX', 'NW'])}-{rng.randint(10000, 99999)}",
             "date": day.isoformat(), "gstin": make_gstin(rng),
             "subtotal": subtotal, "tax": tax, "total": round(subtotal + tax, 2)}
    layout = rng.choice(LAYOUTS)
    shown = {**truth, "date": day.strftime(layout["fmt"]),
             **{k: layout["money"].format(truth[k]) for k in ("subtotal", "tax", "total")}}
    lines = ["FICTIONAL SUPPLIER PVT LTD"]
    for key in truth:
        value = scan_error(rng, shown[key]) if rng.random() < error_rate else shown[key]
        lines.append(f"{layout[key]} {value}")
    return "\n".join(lines), truth


def make_dataset(n=500, seed=1):
    rng = random.Random(seed)
    return [make_invoice(rng) for _ in range(n)]
