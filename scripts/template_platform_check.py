"""Is the $96,700 template an intake-platform default? Rate inside vs outside the Charleston tri-county, per lender.

If the figure came from a lender's or platform's software (a default, a rounding rule, a prefilled
value), it would appear at a similar rate wherever that lender made one-person loans. If it came from a
local source (a preparer or referral agent feeding applications into those channels), it would
concentrate geographically within every lender. Universe: SC+NC one-person loans approved in 2021
(statewide extract in data/ledger.duckdb, built by build_db.py).

Usage: python3 scripts/template_platform_check.py      (aggregates only; no names)
"""
from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parent.parent / "data" / "ledger.duckdb"
Q = """
with base as (
  select case when p.OriginatingLender ilike '%fountainhead%' then 'Fountainhead SBF'
              when p.OriginatingLender ilike '%lendistry%' or p.OriginatingLender ilike '%BSD Capital%' then 'Lendistry'
              when p.OriginatingLender ilike '%benworth%' then 'Benworth Capital'
              when p.OriginatingLender ilike '%harvest small%' then 'Harvest SBF'
              else 'all other lenders' end lender,
         (p.ProjectState = 'SC' and upper(trim(p.ProjectCountyName)) in ('CHARLESTON', 'BERKELEY', 'DORCHESTER')) tri,
         t.LoanNumber is not null t967
  from ppp p left join (select LoanNumber from template_loans where income = 96700) t using (LoanNumber)
  where p.BusinessType in ('Sole Proprietorship', 'Independent Contractors', 'Self-Employed Individuals')
    and right(p.DateApproved, 4) = '2021')
select lender, count(*) filter (where tri), count(*) filter (where tri and t967),
       count(*) filter (where not tri), count(*) filter (where not tri and t967)
from base group by lender order by lender = 'all other lenders', lender
"""


def main():
    con = duckdb.connect(str(DB), read_only=True)
    print("SC+NC one-person loans approved 2021: $96,700-template loans per 1,000, by lender\n")
    print(f"{'Lender':<20}{'Tri-county':>12}{'$96,700':>9}{'per 1k':>8}{'Rest SC+NC':>13}{'$96,700':>9}{'per 1k':>8}{'Ratio':>8}")
    for lender, tl, tt, rl, rt in con.execute(Q).fetchall():
        a, b = 1000 * tt / tl if tl else 0, 1000 * rt / rl if rl else 0
        print(f"{lender:<20}{tl:>12,}{tt:>9}{a:>8.2f}{rl:>13,}{rt:>9}{b:>8.2f}{(a / b if b else float('inf')):>7.0f}x")


# Robustness (added 2026-12-29 after an outside review asked for it; not part of the original plan):
# could the within-lender gap come from the tri-county simply having more of the loan types the template
# favours? Stratify by approval week, industry group and draw, then pool with a Mantel-Haenszel rate ratio.
Q_STRATA = """
with base as (
  select case when p.OriginatingLender ilike '%fountainhead%' then 'Fountainhead SBF'
              when p.OriginatingLender ilike '%lendistry%' or p.OriginatingLender ilike '%BSD Capital%' then 'Lendistry'
              when p.OriginatingLender ilike '%benworth%' then 'Benworth Capital'
              when p.OriginatingLender ilike '%harvest small%' then 'Harvest SBF'
              else 'all other lenders' end lender,
         (p.ProjectState = 'SC' and upper(trim(p.ProjectCountyName)) in ('CHARLESTON', 'BERKELEY', 'DORCHESTER')) tri,
         t.LoanNumber is not null t967,
         strftime(strptime(p.DateApproved, '%m/%d/%Y'), '%G-%V') wk,
         case when trim(p.NAICSCode) in ('722330', '722310') then trim(p.NAICSCode)
              when trim(p.NAICSCode) like '72%' then 'other 72' else 'other' end ind,
         p.ProcessingMethod draw
  from ppp p left join (select LoanNumber from template_loans where income = 96700) t using (LoanNumber)
  where p.BusinessType in ('Sole Proprietorship', 'Independent Contractors', 'Self-Employed Individuals')
    and right(p.DateApproved, 4) = '2021')
select lender, wk, ind, draw, count(*) filter (where tri), count(*) filter (where tri and t967),
       count(*) filter (where not tri), count(*) filter (where not tri and t967)
from base group by all
"""


def matched_ratios(con):
    """{lender: (Mantel-Haenszel ratio, $96,700 loans kept in the tri-county, kept in the rest)}"""
    acc = {}
    for lender, wk, ind, draw, n1, a, n0, b in con.execute(Q_STRATA).fetchall():
        if not n1 or not n0:
            continue  # a stratum only counts if both areas have loans in it
        num, den, t1, t0 = acc.get(lender, (0.0, 0.0, 0, 0))
        acc[lender] = (num + a * n0 / (n1 + n0), den + b * n1 / (n1 + n0), t1 + a, t0 + b)
    return {k: (num / den if den else float("inf"), t1, t0) for k, (num, den, t1, t0) in acc.items()}


def stratified(con):
    acc = matched_ratios(con)
    print("\nRobustness: Mantel-Haenszel rate ratio (tri-county vs rest), strata = ISO week x industry "
          "(722330, 722310, other 72, other) x draw (PPP/PPS); strata with loans in both areas only\n")
    print(f"{'Lender':<20}{'MH ratio':>10}{'$96,700 in tri (kept)':>24}{'rest (kept)':>13}")
    for lender in sorted(acc, key=lambda l: (l == "all other lenders", l)):
        ratio, t1, t0 = acc[lender]
        print(f"{lender:<20}{ratio:>9.0f}x{t1:>24}{t0:>13}")


if __name__ == "__main__":
    main()
    stratified(duckdb.connect(str(DB), read_only=True))
