"""Robustness of the template detector (added 2026-12-29 after an outside review; aggregates only, no names).

1. How unusual is the $96,700 spike in the focus counties? Poisson tail (as published), a negative binomial
   fitted to the same neighbouring bins (allows for overdispersion), and the model-free comparison with
   every other non-round income bin.
2. Default vs eligible-share baseline (ppp_templates.templates(adjust=True)): flags kept, dropped and added,
   in the focus counties and statewide (SC + NC).
3. Statewide county-concentrated templates (top county >= 10 loans and >= 9x its share of all loans) under
   each baseline, and the lender comparison from findings/2026-10-08 (one-person loans approved
   2021-03-03 onward, loans in those templates per 1,000), for the published set and for the templates
   that pass under both baselines.

Neither baseline is right. The default inflates bins the round-income filter leaves whole; the adjusted one
inflates bins next to round figures, where rounding spills just past the filter's +-$10 tolerance (most of
the flags it adds sit there). Both are Poisson tests, so neither corrects for overdispersion. A flag that
passes under both is sturdier; flags of 20-60 loans are candidates, not confirmed templates.
Run from the repo root: python3 scripts/template_detector_recheck.py   (statewide part takes a few minutes)
"""
import collections, datetime, math, statistics
from pathlib import Path

import ppp_templates as pt
from ppp_common import SOLO, load

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = 96700
LENDERS = (("fountainhead", "Fountainhead SBF"), ("lendistry", "Lendistry"), ("bsd capital", "Lendistry"),
           ("benworth", "Benworth Capital"), ("harvest small", "Harvest SBF"), ("capital plus", "Capital Plus"),
           ("cross river", "Cross River"), ("prestamos", "Prestamos CDFI"))


def log10_tail(logpmf, start, stop):
    terms = [logpmf(k) for k in range(start, stop)]
    m = max(terms)
    return (m + math.log(sum(math.exp(t - m) for t in terms))) / math.log(10)


def spike(rows, income=TEMPLATE):
    counts = collections.Counter(round(pt.implied_income(r) / pt.BIN) * pt.BIN for r in rows if pt.eligible(r))
    nbr = [counts.get(income + k * pt.BIN, 0) for k in range(-40, 41) if abs(k) > 2]
    n, m, v = counts[income], statistics.mean(nbr), statistics.variance(nbr)
    r = m * m / (v - m)  # negative binomial size, method of moments
    nb = lambda k: (math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(r / (r + m))
                    + k * math.log(m / (r + m)))
    po = lambda k: -m + k * math.log(m) - math.lgamma(k + 1)
    others = sorted((c for b, c in counts.items() if b != income), reverse=True)
    print(f"${income:,} bin: {n} loans. Neighbours ({len(nbr)} bins): mean {m:.2f}, variance {v:.2f} "
          f"({v / m:.1f}x the mean), largest {max(nbr)}")
    print(f"  Poisson tail: 10^{log10_tail(po, n, n + 2000):.1f}   negative binomial (size {r:.2f}): "
          f"10^{log10_tail(nb, n, n + 20000):.1f}")
    print(f"  Non-round $25 bins in this data: {len(counts):,}; next busiest after ${income:,}: {others[0]}")


def compare(label, rows):
    d, _ = pt.templates(rows)
    a, _ = pt.templates(rows, adjust=True)
    di, ai = {t["income"]: t for t in d}, {t["income"]: t for t in a}
    print(f"\n{label}: default {len(d)} flags, adjusted {len(a)}; kept {len(di.keys() & ai.keys())}, "
          f"dropped {len(di.keys() - ai.keys())}, added {len(ai.keys() - di.keys())}")
    for inc in sorted(ai.keys() - di.keys()):
        print(f"  added: ${inc:,.0f} n={ai[inc]['n']} adjusted expected {ai[inc]['expected']}")
    return d, a


def concentrated(rows, ts):
    county = {r["LoanNumber"]: r["ProjectState"] + " " + r["ProjectCountyName"] for r in rows}
    share = collections.Counter(county.values())
    tot = sum(share.values())
    out = []
    for t in ts:
        cty, k = collections.Counter(county[l] for l in t["loans"]).most_common(1)[0]
        conc = (k / t["n"]) / (share[cty] / tot)
        if k >= 10 and conc >= 9:
            out.append((t, cty, k, conc))
    return out


def lender(r):
    low = r["OriginatingLender"].lower()
    return next((name for key, name in LENDERS if key in low), "other")


def main():
    print("== 1. Focus counties: the $96,700 spike")
    local = load()
    spike(local)
    compare("Focus counties", local)

    print("\n== 2-3. Statewide (SC + NC)")
    rows = load(str(ROOT / "data" / "raw" / "ppp_scnc_240930.csv"))
    d, a = compare("Statewide", rows)
    cd, ca = concentrated(rows, d), concentrated(rows, a)
    ai = {t["income"] for t in a}
    print(f"\nCounty-concentrated: default {len(cd)}, adjusted {len(ca)}")
    for t, cty, k, conc in cd:
        print(f"  ${t['income']:>8,.0f} n={t['n']:<4} {cty:<18} {conc:>5.0f}x  {'kept' if t['income'] in ai else 'drops'}")
    for t, cty, k, conc in ca:
        if t["income"] not in {x[0]['income'] for x in cd}:
            print(f"  ${t['income']:>8,.0f} n={t['n']:<4} {cty:<18} {conc:>5.0f}x  added by the adjusted baseline")

    cut = datetime.date(2021, 3, 3)
    base = [r for r in rows if r["BusinessType"] in SOLO and r["DateApproved"].endswith("2021")
            and datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date() >= cut]
    n = collections.Counter(lender(r) for r in base)
    print(f"\nLoans in county-concentrated templates per 1,000 one-person loans approved {cut} onward")
    both = [x for x in cd if x[0]["income"] in ai]
    print(f"(published set: {len(cd)} templates; passing both baselines: {len(both)})")
    print(f"{'Lender':<18}{'loans':>8}{'published':>11}{'both':>8}")
    rates = []
    for conc in (cd, both):
        inl = {l for t, *_ in conc for l in t["loans"]}
        k = collections.Counter(lender(r) for r in base if r["LoanNumber"] in inl)
        rates.append({name: 1000 * k[name] / n[name] for name in n} | {"all": 1000 * sum(k.values()) / len(base)})
    for name in ("Fountainhead SBF", "Lendistry", "Benworth Capital", "Harvest SBF", "Capital Plus", "Cross River",
                 "Prestamos CDFI"):
        print(f"{name:<18}{n[name]:>8,}{rates[0][name]:>11.1f}{rates[1][name]:>8.1f}")
    print(f"{'All lenders':<18}{len(base):>8,}{rates[0]['all']:>11.1f}{rates[1]['all']:>8.1f}")


if __name__ == "__main__":
    main()
