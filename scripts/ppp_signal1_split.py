"""Signal 1 robustness: one-person max-loan share by lender, split by period and draw.

The innocent explanation to test: on 2021-03-03 SBA let Schedule C filers compute the loan from
gross income instead of net profit, so the ~$20,833 max became much easier to reach legitimately.
If the fintech-channel excess shows up only after that date, Signal 1 is mostly a rule artifact.

Usage: python3 scripts/ppp_signal1_split.py [path/to/extract.csv]
"""
import collections, datetime, sys
from ppp_common import SOLO, load, at_cap

RULE_CHANGE = datetime.date(2021, 3, 3)
BIG = ["Bank of America, National Association", "Truist Bank", "Wells Fargo Bank, National Association",
       "First Citizens Bank & Trust Company", "JPMorgan Chase Bank, National Association"]
FIN = ["Prestamos CDFI, LLC", "Harvest Small Business Finance, LLC", "Cross River Bank", "Itria Ventures LLC",
       "BSD Capital, LLC dba Lendistry", "Capital Plus Financial, LLC", "Fountainhead SBF LLC", "Customers Bank"]


def period(r):
    d = datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date()
    if d.year == 2020:
        return "2020"
    return "2021 pre-rule" if d < RULE_CHANGE else "2021 post-rule"


PERIODS = ["2020", "2021 pre-rule", "2021 post-rule"]
rows = load(sys.argv[1] if len(sys.argv) > 1 else None)
solo = [r for r in rows if r["BusinessType"] in SOLO]


def group(r):
    l = r["OriginatingLender"]
    return "big banks" if l in BIG else "fintech-channel" if l in FIN else "other"


def table(key, keys, title):
    n, c = collections.Counter(), collections.Counter()
    for r in solo:
        k = (key(r), period(r))
        n[k] += 1
        c[k] += at_cap(r)
    print(f"\n{title}")
    print(f"   {'':40s}" + "".join(f"{p:>22s}" for p in PERIODS))
    for g in keys:
        cells = [f"{c[g, p] / n[g, p]:.0%} of {n[g, p]:,}" if n[g, p] else "-" for p in PERIODS]
        print(f"   {g[:40]:40s}" + "".join(f"{x:>22s}" for x in cells))


print(f"One-person loans: {len(solo):,}")
print("By period:", dict(collections.Counter(period(r) for r in solo)))
table(group, ["big banks", "fintech-channel", "other"], "Cap share by lender group x period")
table(lambda r: r["OriginatingLender"], BIG + FIN, "Cap share by lender x period")

# Second draws (PPS) required a 25% revenue drop, so they are a separate population; check both draws.
for draw in ("PPP", "PPS"):
    sub = [r for r in solo if r["ProcessingMethod"] == draw]
    n, c = collections.Counter(), collections.Counter()
    for r in sub:
        n[group(r), period(r)] += 1
        c[group(r), period(r)] += at_cap(r)
    print(f"\nDraw = {draw} ({'first' if draw == 'PPP' else 'second'} draw), lender group x period")
    for g in ["big banks", "fintech-channel", "other"]:
        cells = [f"{c[g, p] / n[g, p]:.0%} of {n[g, p]:,}" if n[g, p] else "-" for p in PERIODS]
        print(f"   {g:40s}" + "".join(f"{x:>22s}" for x in cells))
