"""SQLite storage: invoices, reviewer decisions and an audit trail."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .checks import problems

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL, text TEXT NOT NULL, fields TEXT NOT NULL,
    issues TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id),
    at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL);
"""


class DecisionError(ValueError):
    """The decision is not allowed. The message says why."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def unpack(row):
    return {**dict(row), "fields": json.loads(row["fields"]), "issues": json.loads(row["issues"])}


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        """One short transaction per call. BEGIN IMMEDIATE stops two requests racing."""
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            if db.in_transaction:
                db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def _issues(self, db, fields, ignore_id=0):
        """The page checks, plus one that needs history: has this invoice been seen before?"""
        found = problems(fields)
        if fields.get("invoice_no") and fields.get("gstin"):
            for row in db.execute("SELECT id, fields FROM invoices WHERE status != 'rejected' AND id != ?",
                                  (ignore_id,)):
                other = json.loads(row["fields"])
                if (other["invoice_no"], other["gstin"]) == (fields["invoice_no"], fields["gstin"]):
                    found.append(f"possible duplicate of #{row['id']}")
                    break
        return found

    @staticmethod
    def _log(db, invoice_id, actor, action, detail=""):
        db.execute("INSERT INTO events (invoice_id, at, actor, action, detail) VALUES (?,?,?,?,?)",
                   (invoice_id, now(), actor, action, detail))

    def add(self, text, fields, source):
        with self.connect() as db:
            issues = self._issues(db, fields)
            status = "review" if issues else "accepted"
            cursor = db.execute(
                "INSERT INTO invoices (source, text, fields, issues, status, created) VALUES (?,?,?,?,?,?)",
                (source, text, json.dumps(fields), json.dumps(issues), status, now()))
            self._log(db, cursor.lastrowid, "system", status, "; ".join(issues))
            return cursor.lastrowid

    def get(self, invoice_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
            if row is None:
                return None
            events = db.execute("SELECT at, actor, action, detail FROM events WHERE invoice_id = ? ORDER BY id",
                                (invoice_id,)).fetchall()
            return {**unpack(row), "events": [dict(e) for e in events]}

    def list(self, status=None):
        with self.connect() as db:
            query = "SELECT * FROM invoices" + (" WHERE status = ?" if status else "") + " ORDER BY id DESC"
            return [unpack(r) for r in db.execute(query, (status,) if status else ())]

    def decide(self, invoice_id, action, reviewer, changes, note):
        """Approve or reject. Corrected values are checked again before approval."""
        with self.connect() as db:
            row = db.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
            if row is None:
                raise KeyError(invoice_id)
            invoice = unpack(row)
            if invoice["status"] != "review":
                raise DecisionError(f"This invoice is already {invoice['status']}.")
            fields = {**invoice["fields"], **changes}
            issues = self._issues(db, fields, invoice_id)
            if action == "approve" and issues and not note:
                raise DecisionError("Still failing: " + "; ".join(issues) + ". Correct it or add a note.")
            if action == "reject" and not note:
                raise DecisionError("Add a note saying why you rejected it.")
            changed = [f"{k}: {invoice['fields'][k]} -> {fields[k]}" for k in fields
                       if fields[k] != invoice["fields"][k]]
            status = "approved" if action == "approve" else "rejected"
            db.execute("UPDATE invoices SET fields = ?, issues = ?, status = ? WHERE id = ?",
                       (json.dumps(fields), json.dumps(issues), status, invoice_id))
            self._log(db, invoice_id, reviewer, status, "; ".join(changed + ([f"note: {note}"] if note else [])))

    def metrics(self):
        with self.connect() as db:
            counts = dict(db.execute("SELECT status, COUNT(*) FROM invoices GROUP BY status").fetchall())
            corrected = db.execute(
                "SELECT COUNT(DISTINCT invoice_id) FROM events WHERE action = 'approved' AND detail LIKE '%->%'"
            ).fetchone()[0]
        total = sum(counts.values())
        return {"total": total, **{s: counts.get(s, 0) for s in ("accepted", "review", "approved", "rejected")},
                "corrected": corrected,
                "automatic_rate": counts.get("accepted", 0) / total if total else None}

    def clear(self):
        with self.connect() as db:
            db.execute("DELETE FROM events")
            db.execute("DELETE FROM invoices")
