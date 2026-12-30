"""Robustness of the template detector (added 2026-12-29 after an outside review; aggregates only, no names).

1. How unusual is the $96,700 spike in the focus counties? Poisson tail (as published), a negative binomial
   fitted to the same neighbouring bins (allows for overdispersion), the model-free comparison with
   every other non-round income bin, and a search-adjusted chance that any bin at all would reach 194
   (each bin with its own fitted negative binomial; also with the fitted size halved and quartered).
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
    print(f"  Search-adjusted: chance that any $25 bin reaches {n} if each varied like its own neighbours")
    for scale in (1.0, 0.75, 0.5):
        p, worst = search_adjusted(counts, n, income, scale)
        print(f"    fitted size x{scale:<4}: {p:.1e} (about 1 in {1 / p:,.0f}); largest contributions "
              + ", ".join(f"${b:,} 10^{t:.1f}" for t, b in worst))
    p, _ = search_adjusted(counts, n, income, 1.0, drop_cap=True)
    print(f"    fitted size, capped zone left out of neighbourhoods (not counted as empty): {p:.1e}")
    calibration(counts, income)
    print("  Reading: the fitted model already predicts more busy bins than exist, so its tail is if anything too\n"
          "  fat. Fattening it to x0.75 still gives under 1 in a million; at x0.5 the chance is far larger, but that\n"
          "  model predicts about 14 bins of 31+ loans where the data has 2.")


def nb_log10_tail(n, m, v, size_scale=1.0):
    """log10 P(X >= n) for a negative binomial with mean m, variance v (method of moments; Poisson if v <= m).
    size_scale < 1 fattens the tail (a robustness check on the fitted size)."""
    if m == 0:
        return -math.inf
    if v <= m:
        lp = lambda k: -m + k * math.log(m) - math.lgamma(k + 1)
    else:
        r = size_scale * m * m / (v - m)
        lp = lambda k: (math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(r / (r + m))
                        + k * math.log(m / (r + m)))
    first, s, k = lp(n), 0.0, n
    while True:  # sum terms until they are negligible next to the first
        t = lp(k) - first
        s += math.exp(t)
        if t < -40:
            return (first + math.log(s)) / math.log(10)
        k += 1


def neighbour_fits(counts, income=TEMPLATE, drop_cap=False):
    """(bin, mean, variance) of each $25 bin's 76 neighbours, with the $income bin dropped from them."""
    out = []
    for b in range(min(counts), max(counts) + 1, pt.BIN):
        if 99800 <= b <= 100200:
            continue
        nbr = [counts.get(x, 0) for x in (b + k * pt.BIN for k in range(-40, 41) if abs(k) > 2)
               if x != income and not (drop_cap and 99800 <= x <= 100200)]
        out.append((b, statistics.mean(nbr), statistics.variance(nbr)))
    return out


def search_adjusted(counts, n, income=TEMPLATE, size_scale=1.0, drop_cap=False):
    """Chance that ANY $25 bin in the data's range reaches n loans, if each bin varied like its own neighbours
    (negative binomial fitted to the 76 bins within +-$1,000, skipping +-$50). Summing over every bin answers
    the look-elsewhere objection: the $96,700 bin was not chosen in advance. The $96,700 bin is DROPPED from
    other bins' neighbourhoods: left in, its 194 loans would make every nearby bin's fitted variance huge and
    the sum about 0.1. That is the anomaly inflating its own yardstick, not natural variation.
    Bins in the capped zone ($99,800-$100,200) are excluded by eligible() and not counted; as neighbours they
    count as empty, which fattens the tails of the bins just below the cap (the largest terms in the sum), so
    it errs against the claim (drop_cap=True leaves them out instead, for comparison).
    The sum runs over every $25 step in the data's range (about 28,800), not only the 9,024 non-empty bins."""
    total, worst = 0.0, []
    for b, m, v in neighbour_fits(counts, income, drop_cap):  # the $income bin is never its own neighbour
        t = nb_log10_tail(n, m, v, size_scale)
        total += 10 ** t
        worst.append((t, b))
    return total, sorted(worst, reverse=True)[:3]


def calibration(counts, income=TEMPLATE, ks=(15, 20, 25, 31, 40), scales=(1.0, 0.75, 0.5)):
    """Does the fitted tail match the busiest bins we can see? Observed vs predicted number of bins (other than
    $income) with at least k loans, for the fitted size and fattened ones. A size whose prediction far
    exceeds what is observed is contradicted by the data. (Nearby bins share neighbours, so these counts are
    not independent; read them as a check, not a test.)"""
    obs = {k: sum(1 for b, c in counts.items() if b != income and c >= k) for k in ks}
    fits = [(m, v) for b, m, v in neighbour_fits(counts, income) if b != income]
    print(f"  Calibration, bins with at least k loans:  k = " + "  ".join(f"{k:>5}" for k in ks))
    print(f"    observed{'':<33}" + "  ".join(f"{obs[k]:>5}" for k in ks))
    for sc in scales:
        exp = [sum(10 ** nb_log10_tail(k, m, v, sc) for m, v in fits) for k in ks]
        print(f"    predicted, fitted size x{sc:<4}{'':<13}" + "  ".join(f"{e:>5.1f}" for e in exp))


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
