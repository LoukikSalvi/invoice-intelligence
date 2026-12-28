# Taking this to a customer

This is a plan, not a record of a real deployment. It shows how I would move from this demo to a working system in a finance team.

## 1. Understand the work first

- How many invoices arrive each month, and in what formats?
- What does one manual review cost, in minutes and rupees?
- Which errors have led to wrong payments, and what did they cost?
- Who may approve an invoice, and up to what amount?
- Which system holds purchase orders and payments?

## 2. Agree what success means

| Measure | Why it matters |
| --- | --- |
| Accepted automatically | Time saved |
| Hidden errors, from a weekly sample check | Money at risk |
| Minutes per review | Cost of the human step |
| Reviews that found no error | Shows whether the checks waste people's time |

At the demo's rates, the checks pay for themselves when a hidden error costs more than about 1.25 times a review (1,540 reviews against 1,240 fewer hidden errors per 10,000 invoices). Replace these with the customer's own numbers.

## 3. Roll out in steps

1. **Offline test:** run about 200 past invoices, with permission, and measure errors.
2. **Shadow mode:** the app checks invoices while the team works as usual. Compare the results.
3. **Limited use:** low-value invoices from a few suppliers, with every payment still approved by a person.
4. **Wider use:** add suppliers only while hidden errors stay below the agreed limit.

## 4. Needed before real data

| Gap in this demo | What I would add |
| --- | --- |
| No login | Company sign-in and roles, so the reviewer's name is verified |
| SQLite on one server | PostgreSQL with backups |
| No OCR | An OCR service for scanned invoices, measured on the customer's files |
| No purchase order check | A link to the ERP, which would also catch wrong invoice numbers |
| Invoice text stored as it is | Encryption, a retention period and access logs |

## 5. If something goes wrong

Return to manual processing. Invoices stay in the queue and the audit trail shows every decision, so nothing is lost.
