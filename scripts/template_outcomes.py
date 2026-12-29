"""What happened to the $96,700-template loans: SBA loan status and forgiveness, in aggregate.

Counts and dollar totals only; prints no borrower. Split into the loans tied to the prosecuted case
(Operation Trendsetter, high-confidence matches) and the rest.
Needs outputs/case_docs_loans.csv (built from court filings and press releases; not published because it
names defendants). Status is as of the SBA's PPP data release (Sept 30, 2024).
ForgivenessAmount in the SBA file can include forgiven interest, so it is reported as its own total.
Run from the repo root: .venv/bin/python scripts/template_outcomes.py
"""
import csv
from collections import defaultdict
from pathlib import Path

from ppp_common import load
from ppp_templates import templates

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = 96700

rows = load()
ts, _ = templates(rows)
t967 = {l for t in ts if t["income"] == TEMPLATE for l in t["loans"]}
trend = {r["cand_loan_number"] for r in csv.DictReader(open(ROOT / "outputs" / "case_docs_loans.csv"))
         if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_loan_number"]}
sel = [r for r in rows if r["LoanNumber"] in t967]
money = lambda x: float(x or 0)

for label, grp in (("all template loans", sel),
                   ("in the known case", [r for r in sel if r["LoanNumber"] in trend]),
                   ("outside the known case", [r for r in sel if r["LoanNumber"] not in trend])):
    by = defaultdict(lambda: [0, 0.0, 0.0])
    for r in grp:
        b = by[r["LoanStatus"] or "(blank)"]
        b[0] += 1
        b[1] += money(r["CurrentApprovalAmount"])
        b[2] += money(r["ForgivenessAmount"])
    appr = sum(money(r["CurrentApprovalAmount"]) for r in grp)
    forg = sum(money(r["ForgivenessAmount"]) for r in grp)
    nforg = sum(money(r["ForgivenessAmount"]) > 0 for r in grp)
    over = sum(money(r["ForgivenessAmount"]) > money(r["CurrentApprovalAmount"]) for r in grp)
    print(f"\n{label}: {len(grp)} loans, approved ${appr:,.0f}; {nforg} loans with forgiveness, "
          f"forgiveness total ${forg:,.0f} ({over} loans where forgiveness exceeds principal, i.e. includes interest)")
    for s, (n, a, f) in sorted(by.items(), key=lambda kv: -kv[1][0]):
        print(f"  {s:<16} {n:>4} loans  approved ${a:>11,.0f}  forgiven ${f:>11,.0f}")
