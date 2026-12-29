"""Application-template detector: many unrelated borrowers reporting the same non-round income.

PPP loan = income/12 x 2.5 (x 3.5 for second-draw food/accommodation, NAICS 72), so each loan amount
implies the annual payroll/income the applicant reported. People round when they estimate (annual,
monthly, weekly, hourly), so round incomes recur innocently. A NON-round income shared by many
different borrowers, concentrated in one place, window and lender channel, suggests one preparer or
tool filled in the applications. Example: the prosecuted Operation Trendsetter loans (D.S.C.) carry
one such figure. A shared template is evidence of common origin, not of any one borrower's intent.

Scoring: count loans per $25 income bin vs the average bin within +-$1,000 (excluding +-$50),
Poisson upper tail, Bonferroni over all bins tested.

Usage: python3 scripts/ppp_templates.py [path/to/extract.csv]   (stdlib only; importable)
"""
import collections, datetime, math, sys
from ppp_common import SOLO, load, amt, norm_name

BIN = 25
# Pay-period granularities people round to: annual $250; monthly/semi-monthly/biweekly/weekly to $10;
# whole-dollar hourly x 2080.
ROUND_BASES = (250, 120, 240, 260, 520, 2080)
CAPS = (20833, 29166, 41666, 2000000)


def implied_income(r):
    mult = 3.5 if r["ProcessingMethod"] == "PPS" and r["NAICSCode"].startswith("72") else 2.5
    return amt(r) * 12 / mult


def human_round(inc, tol=10):
    return any(abs(inc - round(inc / b) * b) <= tol for b in ROUND_BASES)


def eligible(r):
    a = amt(r)
    return (0 < a < 150000 and abs(a - round(a / 500) * 500) > 2
            and all(abs(a - c) > 2 for c in CAPS) and not human_round(implied_income(r))
            and not 99800 <= implied_income(r) <= 100200)  # lenders' rounding right at the $100k cap


def poisson_sf(n, lam):
    """P(X >= n) for X ~ Poisson(lam)."""
    if n <= 0:
        return 1.0
    term = math.exp(-lam)
    cdf = term
    for k in range(1, n):
        term *= lam / k
        cdf += term
    return max(0.0, 1.0 - cdf) if cdf < 1 - 1e-12 else _tail(n, lam)


def _tail(n, lam):
    # direct tail sum (numerically stable when the tail is tiny)
    logt = -lam + n * math.log(lam) - math.lgamma(n + 1)
    s, t, k = 0.0, math.exp(logt), n
    while t > 1e-300 and k < n + 1000:
        s += t
        k += 1
        t *= lam / k
    return s


def templates(rows, min_n=8, alpha=0.01):
    """-> (list of template dicts sorted by p, {LoanNumber: income_bin} for loans in templates)."""
    elig = [r for r in rows if eligible(r)]
    bins = collections.defaultdict(list)
    for r in elig:
        bins[round(implied_income(r) / BIN) * BIN].append(r)
    counts = {b: len(v) for b, v in bins.items()}
    tested = [b for b, v in bins.items() if len(v) >= min_n]
    thresh = alpha / max(len(bins), 1)  # Bonferroni over every bin that could have been tested
    out = []
    for b in tested:
        nbr = [counts.get(b + k * BIN, 0) for k in range(-40, 41) if abs(k) > 2]
        lam = max(sum(nbr) / len(nbr), 0.2)
        n = counts[b]
        p = poisson_sf(n, lam)
        if p < thresh:
            v = bins[b]
            c = lambda f: collections.Counter(f(r) for r in v).most_common(1)[0]
            d = sorted(datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date() for r in v)
            out.append({
                "income": b, "n": n, "expected": round(lam, 2), "p": p,
                "people": len({norm_name(r["BorrowerName"]) for r in v}),
                "lenders": len({r["OriginatingLender"] for r in v}),
                "top_lender": c(lambda r: r["OriginatingLender"]),
                "top_county": c(lambda r: (r["ProjectState"], r["ProjectCountyName"])),
                "top_naics": c(lambda r: r["NAICSCode"]),
                "solo_share": sum(r["BusinessType"] in SOLO for r in v) / n,
                "charged_off": sum(r["LoanStatus"] == "Charged Off" for r in v) / n,
                "d0": d[0], "d1": d[-1], "loans": [r["LoanNumber"] for r in v],
            })
    out.sort(key=lambda t: t["p"])
    return out, {l: t["income"] for t in out for l in t["loans"]}


if __name__ == "__main__":
    rows = load(sys.argv[1] if len(sys.argv) > 1 else None)
    ts, _ = templates(rows)
    elig = sum(map(eligible, rows))
    co = collections.Counter((r["DateApproved"][-4:], r["BusinessType"] in SOLO) for r in rows)
    cob = collections.Counter((r["DateApproved"][-4:], r["BusinessType"] in SOLO) for r in rows if r["LoanStatus"] == "Charged Off")
    print(f"Loans: {len(rows):,}; eligible for template scoring (non-round, non-cap, <$150k): {elig:,}")
    print("Charge-off baselines: " + ", ".join(f"{y} {'solo' if s else 'non-solo'} {cob[y, s] / co[y, s]:.1%}"
                                              for y, s in sorted(co) if co[y, s]))
    print(f"Templates passing Bonferroni (alpha 0.01): {len(ts)}\n")
    for t in ts[:40]:
        print(f"  ${t['income']:>9,.0f}  n={t['n']:<4} exp={t['expected']:<6} p={t['p']:.1e}  people={t['people']:<4} "
              f"lenders={t['lenders']:<3} solo={t['solo_share']:.0%} chg-off={t['charged_off']:.0%}  "
              f"{t['d0']}..{t['d1']}  top: {t['top_county'][0][1].title()} {t['top_county'][1]}/{t['n']}, "
              f"NAICS {t['top_naics'][0]} {t['top_naics'][1]}/{t['n']}, {t['top_lender'][0][:24]} {t['top_lender'][1]}/{t['n']}")
