"""Two extractors: a fixed template, and one that handles varied labels and formats."""
import re
from datetime import datetime

FIELDS = ("invoice_no", "date", "gstin", "subtotal", "tax", "total")
LABELS = {
    "invoice_no": r"(?:invoice\s*(?:no|number|#)|inv\s*ref|bill\s*no)",
    "date": r"(?:invoice\s*date|dated|date)",
    "gstin": r"(?:gstin|gst\s*(?:no|reg))",
    "subtotal": r"(?:sub\s*-?total|taxable\s*value|amount\s*before\s*tax)",
    "tax": r"(?:gst\s*18%|total\s*tax|tax\s*amount)",
    "total": r"(?:grand\s*total|amount\s*payable|total\s*due)",
}
DATE_FORMATS = ("%d/%m/%Y", "%d-%b-%Y", "%Y-%m-%d", "%d.%m.%Y")
LOOKS_LIKE_DIGIT = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"})


def parse_amount(text):
    cleaned = re.sub(r"(?i)rs\.?|inr|₹|[,\s]", "", text).translate(LOOKS_LIKE_DIGIT)
    return float(cleaned) if re.fullmatch(r"\d+(?:\.\d{1,2})?", cleaned) else None


def parse_date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def template_extractor(text):
    """Baseline: expects one exact layout."""
    def find(label):
        m = re.search(rf"^{label}: (.+)$", text, re.M)
        return m.group(1).strip() if m else None
    amounts = {}
    for key, label in (("subtotal", "Subtotal"), ("tax", "GST 18%"), ("total", "Grand Total")):
        raw = (find(label) or "").replace("Rs. ", "").replace(",", "")
        amounts[key] = float(raw) if re.fullmatch(r"\d+\.\d{2}", raw) else None
    date = find("Invoice Date")
    return {"invoice_no": find("Invoice No"), "date": parse_date(date) if date else None,
            "gstin": find("GSTIN"), **amounts}


def flexible_extractor(text):
    """Accepts label synonyms, several date formats and common OCR letter/digit swaps."""
    fields = {}
    for key in FIELDS:
        m = re.search(rf"^\s*{LABELS[key]}\s*[:.\-]*\s+(.+?)\s*$", text, re.M | re.I)
        value = m.group(1) if m else None
        if value and key == "date":
            value = parse_date(value)
        elif value and key in ("subtotal", "tax", "total"):
            value = parse_amount(value)
        elif value:
            value = value.replace(" ", "").upper()
        fields[key] = value
    return fields
