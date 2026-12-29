"""Matched check: did $96,700-template "food" borrowers leave the traces other one-person food borrowers do?

Plan (committed before running): findings/2026-12-22-template-food-checks.md.

Groups: SC, one-person, approved 2021, NAICS 722330/722310. Template = $96,700 income bin; comparison =
every other loan meeting the same filters.
  Scope A: borrower ZIP in North Charleston (29405/06/18/20)    -> licence outcomes (county + city lists)
  Scope B: project county Charleston/Berkeley/Dorchester or A   -> Food Grades mobile food unit outcome
Primary outcomes: L-food (A) and FG (B). One-sided Fisher exact (template lower), alpha 0.025 each.
Power rule: if even 0 template matches could not reach p < 0.025, the outcome is uninformative.

Pairs (names) -> outputs/template_food_matches.csv (gitignored). Aggregates -> terminal and
outputs/template_food_checks_summary.txt.

Usage: python3 scripts/template_food_checks.py
Needs: data/raw/ppp_local_240930.csv, outputs/{county,nchas}_license_matches.csv (from the two licence
loaders), outputs/case_docs_loans.csv, data/raw/foodgrades/mfu_inspections.csv (pull_foodgrades.py).
"""
import collections, csv, math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ppp_common import SOLO, load, norm_name
from ppp_templates import templates
from load_county_licenses import norm_street, unit_rel

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
FG = ROOT / "data" / "raw" / "foodgrades" / "mfu_inspections.csv"
TEMPLATE = 96700
FOOD = {"722330", "722310"}
NCHAS_ZIPS = {"29405", "29406", "29418", "29420"}
TRI = {"CHARLESTON", "BERKELEY", "DORCHESTER"}
MATCH_TIERS = {"address_name", "address_only"}
ALPHA = 0.025
NAME_SIM = 0.5
GENERIC = {"FOOD", "FOODS", "TRUCK", "TRUCKS", "MOBILE", "KITCHEN", "GRILL", "CATERING", "CATERS", "CAFE",
           "BBQ", "EATS", "EATERY", "SERVICE", "SERVICES", "VENDING", "CONCESSIONS", "CONCESSION", "TRAILER",
           "CART", "AND", "OF", "LLC", "INC", "CO", "DBA", "THE", "COMPANY", "ENTERPRISE", "ENTERPRISES", "SC"}


def norm_city(c):
    c = " ".join(re.sub(r"[^A-Z ]+", " ", (c or "").upper()).split())
    return re.sub(r"^(?:N|NO|NORTH) (?:CHARLESTON|CHAS|CHS)$", "NORTH CHARLESTON", c)


def tokens(n):
    return {t for t in norm_name(n).split() if len(t) > 1 and t not in GENERIC}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def fisher_lower(a, n1, b, n2):
    """P(X <= a), X ~ hypergeometric: template hits when a+b hits are spread over n1+n2 loans."""
    k, n = a + b, n1 + n2
    tot = math.comb(n, k)
    return sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(0, a + 1) if k - i <= n2) / tot


def wilson(x, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def lic_pairs():
    """{loan: [pair dicts]} for unit-compatible matches in both licence lists."""
    out = collections.defaultdict(list)
    for src, fn in (("county", "county_license_matches.csv"), ("city", "nchas_license_matches.csv")):
        for p in csv.DictReader(open(OUT / fn)):
            if p["tier"] in MATCH_TIERS:
                p["source"] = src
                out[p["loan_number"]].append(p)
    return out


def fg_establishments():
    est = {}
    for r in csv.DictReader(open(FG)):
        street, unit = norm_street(r["street"])
        k = (r["establishment"], street, unit, norm_city(r["city"]))
        e = est.setdefault(k, {"name": r["establishment"], "street": street, "unit": unit, "city": k[3],
                               "address": r["street"], "dates": [], "types": set(), "county": r["county"]})
        e["dates"].append(r["date"])
        e["types"].add(r["type"])
    per_addr = collections.Counter((e["street"], e["city"]) for e in est.values())
    for e in est.values():
        e["at_addr"] = per_addr[(e["street"], e["city"])]
        e["tok"] = tokens(e["name"])
    return list(est.values())


def fg_matches(loan, est, by_addr, by_city):
    street, unit = norm_street(loan["BorrowerAddress"])
    city = norm_city(loan["BorrowerCity"])
    hits = []
    if street:
        for e in by_addr.get((street, city), ()):
            if unit_rel(unit, e["unit"]) != "differs":
                hits.append(("address", e, None))
    lt = tokens(loan["BorrowerName"])
    for e in by_city.get(city, ()):
        s = jaccard(lt, e["tok"])
        if s >= NAME_SIM:
            hits.append(("name_city", e, s))
    return hits


def main():
    rows = load()
    ts, _ = templates(rows)
    t967 = {l for t in ts if t["income"] == TEMPLATE for l in t["loans"]}
    trend = {r["cand_loan_number"] for r in csv.DictReader(open(OUT / "case_docs_loans.csv"))
             if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_loan_number"]}
    base = [r for r in rows if r["BorrowerState"] == "SC" and r["BusinessType"] in SOLO
            and r["DateApproved"].endswith("2021") and r["NAICSCode"].strip() in FOOD]
    in_a = lambda r: r["BorrowerZip"][:5] in NCHAS_ZIPS
    in_b = lambda r: in_a(r) or (r["ProjectState"] == "SC" and r["ProjectCountyName"].strip().upper() in TRI)
    scope = {"A": [r for r in base if in_a(r)], "B": [r for r in base if in_b(r)]}

    lp = lic_pairs()
    est = fg_establishments()
    by_addr, by_city = collections.defaultdict(list), collections.defaultdict(list)
    for e in est:
        if e["street"]:
            by_addr[(e["street"], e["city"])].append(e)
        by_city[e["city"]].append(e)

    lines, pairs_out = [], []
    say = lambda s="": (print(s), lines.append(s))
    say(f"$96,700 template loans in extract: {len(t967)}; Trendsetter loans (high confidence): {len(trend)}, "
        f"of which template: {len(trend & t967)}")
    say(f"Food Grades mobile units: {len(est)} establishment+address pairs, "
        f"{min(d for e in est for d in e['dates'])} .. {max(d for e in est for d in e['dates'])}")
    say(f"Base: SC one-person 2021 loans in NAICS 722330/722310: {len(base)}")

    cache = {}

    def outcome(r):
        ln = str(r["LoanNumber"])
        if ln in cache:  # a loan can sit in both scopes and in the Trendsetter list; record its pairs once
            return cache[ln]
        lic = lp.get(ln, [])
        fgh = fg_matches(r, est, by_addr, by_city)
        for p in lic:
            pairs_out.append({"check": f"licence_{p['source']}", "loan_number": ln, "template": ln in t967,
                              "borrower_name": r["BorrowerName"], "borrower_address": r["BorrowerAddress"],
                              "borrower_city": r["BorrowerCity"], "match_name": p["licence_name"],
                              "match_address": p["licence_address"], "match_naics": p["licence_naics"],
                              "match_date": p["licence_date"], "detail": p["tier"]})
        for kind, e, s in fgh:
            pairs_out.append({"check": f"foodgrades_{kind}", "loan_number": ln, "template": ln in t967,
                              "borrower_name": r["BorrowerName"], "borrower_address": r["BorrowerAddress"],
                              "borrower_city": r["BorrowerCity"], "match_name": e["name"],
                              "match_address": e["address"], "match_naics": "mobile food unit",
                              "match_date": min(e["dates"]),
                              "detail": f"sim={s:.2f}" if s is not None else f"at_addr={e['at_addr']}"})
        cache[ln] = {
            "L_food": any(p["licence_naics"] in FOOD for p in lic),
            "L_any": bool(lic),
            "L_name": any(p["tier"] == "address_name" for p in lic),
            "FG": bool(fgh),
            "FG_addr": any(k == "address" for k, _, _ in fgh),
            "FG_addr_noncommissary": any(k == "address" and e["at_addr"] < 3 for k, e, _ in fgh),
            "FG_name": any(k == "name_city" for k, _, _ in fgh),
        }
        return cache[ln]

    res = {}
    for sc, rs in scope.items():
        for r in rs:
            res[str(r["LoanNumber"])] = outcome(r)

    def table(sc, keys, primary):
        rs = scope[sc]
        g = {"template": [r for r in rs if str(r["LoanNumber"]) in t967],
             "comparison": [r for r in rs if str(r["LoanNumber"]) not in t967]}
        say(f"\nScope {sc}: template {len(g['template'])}, comparison {len(g['comparison'])}")
        say(f"  {'outcome':<24}{'template':>16}{'comparison':>18}   one-sided p   power")
        for k in keys:
            a = sum(res[str(r['LoanNumber'])][k] for r in g["template"])
            b = sum(res[str(r['LoanNumber'])][k] for r in g["comparison"])
            n1, n2 = len(g["template"]), len(g["comparison"])
            p = fisher_lower(a, n1, b, n2)
            pmin = fisher_lower(0, n1, b, n2)
            pw = "ok" if pmin < ALPHA else "UNINFORMATIVE"
            tag = " (primary)" if k == primary else ""
            say(f"  {k + tag:<24}{a:>4}/{n1:<4}{a / n1:>6.1%}  {b:>4}/{n2:<4}{b / n2:>6.1%}   {p:>9.3g}   {pw}"
                f"  [p if template had 0: {pmin:.3g}]")
            lo1, hi1 = wilson(a, n1)
            lo2, hi2 = wilson(b, n2)
            say(f"  {'':<24}  95% CI {lo1:.0%}-{hi1:.0%}       95% CI {lo2:.0%}-{hi2:.0%}")
        return g

    table("A", ["L_food", "L_any", "L_name", "FG", "FG_addr", "FG_name"], "L_food")
    table("B", ["FG", "FG_addr", "FG_addr_noncommissary", "FG_name"], "FG")

    # Trendsetter loans: anything at all?
    tl = [r for r in rows if str(r["LoanNumber"]) in trend]
    tr = [outcome(r) for r in tl]
    say(f"\nTrendsetter loans ({len(tl)}): any licence match {sum(o['L_any'] for o in tr)}, "
        f"food licence {sum(o['L_food'] for o in tr)}, Food Grades {sum(o['FG'] for o in tr)}")

    # Correction of the October 'template' rows, $96,700 only, same definitions as those write-ups.
    say("\nCorrection: October licence tables recomputed for the $96,700 template only")
    one = [r for r in rows if r["BusinessType"] in SOLO and str(r["LoanNumber"]) in t967]
    cc = [r for r in one if r["ProjectState"] == "SC" and r["ProjectCountyName"].strip().upper() == "CHARLESTON"]
    nz = [r for r in one if r["BorrowerZip"][:5] in NCHAS_ZIPS]
    for label, rs, src, old in (("Charleston County, county list", cc, "county", "175 / 28 / 16.0% / 0 name"),
                                ("North Charleston ZIPs, city list", nz, "city", "111 / 27 / 24.3% / 0 name")):
        m = [p for r in rs for p in lp.get(str(r["LoanNumber"]), []) if p["source"] == src]
        ml = {p["loan_number"] for p in m}
        nm = {p["loan_number"] for p in m if p["tier"] == "address_name"}
        say(f"  {label}: one-person $96,700 loans {len(rs)}, matched {len(ml)} ({len(ml) / max(len(rs), 1):.1%}), "
            f"name-supported {len(nm)}   [October 'template' row, all templates: {old}]")

    OUT.mkdir(exist_ok=True)
    (OUT / "template_food_checks_summary.txt").write_text("\n".join(lines) + "\n")
    with open(OUT / "template_food_matches.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pairs_out[0]) if pairs_out else ["check"])
        w.writeheader()
        w.writerows(pairs_out)
    print(f"\nPairs: {len(pairs_out)} -> outputs/template_food_matches.csv (names; gitignored)")


if __name__ == "__main__":
    main()
