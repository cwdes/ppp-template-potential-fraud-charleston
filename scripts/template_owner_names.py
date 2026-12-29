"""Owner-name check: did $96,700-template one-person food borrowers hold a Charleston County food licence
in their own name, in their own ZIP? Implements findings/2026-12-29-template-owner-names.md (plan committed
0dbbf4b before any join).

Input: data/raw/requests/charleston-county-foia-2026-01693-followup/foia20201693.xlsx (gitignored; names).
Output: outputs/template_owner_names_summary.txt (counts only) and outputs/template_owner_names_matches.csv
(names; gitignored, never publish). Run from the repo root:
    PYTHONPATH=scripts .venv/bin/python scripts/template_owner_names.py
"""
import collections, csv, re
from pathlib import Path

from ppp_common import SOLO, load, norm_name
from ppp_templates import templates
from load_nchas_licenses import read_xlsx
from template_food_checks import FOOD, NCHAS_ZIPS, TEMPLATE, GENERIC, tokens, jaccard, fisher_lower, wilson
from template_court_check import groups as court_groups

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
LIST = ROOT / "data" / "raw" / "requests" / "charleston-county-foia-2026-01693-followup" / "foia20201693.xlsx"
ALPHA = 0.05
SUFFIX = {"JR", "SR", "II", "III", "IV"}
# "Legal or business word" (plan): the food check's generic food/legal words plus common entity words.
BUSINESS = GENERIC | {"LLC", "INC", "CORP", "CORPORATION", "LTD", "LP", "PLLC", "GROUP", "HOLDINGS", "ENTERPRISE",
                      "ENTERPRISES"}
SPLIT = re.compile(r"\s*(?:&|\bAND\b|/|;)\s*")


def words(s):
    return [w for w in re.sub(r"[^A-Z ]", " ", (s or "").upper()).split() if len(w) > 1 and w not in SUFFIX]


def person_query(name):
    """First and last name tokens of a borrower name, or None if it isn't a plain person name."""
    w = words(name)
    if len(w) < 2 or any(t in BUSINESS for t in w):
        return None
    return {w[0], w[-1]}


def person_match(q, segment):
    st = set(words(segment))
    return q <= st and len(st - q) <= 1


def lic_zip(loc):
    z = re.findall(r"\b(\d{5})\b", loc or "")
    return z[-1] if z else ""


def house_street(addr):
    w = re.sub(r"[^A-Z0-9 ]", " ", (addr or "").upper()).split()
    return (w[0], w[1]) if len(w) >= 2 and w[0].isdigit() else None


def load_licences():
    rows = read_xlsx(LIST)[0][1]
    hdr = rows[0]
    col = {h: i for i, h in enumerate(hdr)}
    years = collections.defaultdict(set)
    recs = []
    for r in rows[1:]:
        if not any(r):
            continue
        r = r + [""] * (len(hdr) - len(r))
        g = lambda k: r[col[k]].strip()
        name = re.sub(r"^\d+\s+", "", g("Name"))
        rec = {"licence": g("License"), "year": g("Year"), "location": g("Location"), "naics": g("NAICS Number"),
               "jurisdiction": g("Jurisdiction (no hierarchy)"), "name": name, "dba": g("DBA"), "owner": g("Owner")}
        rec["zip"] = lic_zip(rec["location"])
        rec["hs"] = house_street(rec["location"])
        rec["segments"] = [s for f in (rec["owner"], name) for s in SPLIT.split(f.upper()) if s.strip()]
        rec["btok"] = [tokens(name), tokens(rec["dba"])]
        years[rec["licence"]].add(rec["year"])
        recs.append(rec)
    return recs, years


def place_ok(lic, zip5, addrs):
    if lic["zip"]:
        return lic["zip"] == zip5
    return lic["hs"] is not None and any(house_street(a) == lic["hs"] for a in addrs)


def match_identity(name, zip5, addrs, lics, paths=("person", "business")):
    """-> list of (licence record, path, place_ok)."""
    q = person_query(name) if "person" in paths else None
    bt = tokens(name)
    hits = []
    for lic in lics:
        path = None
        if q and any(person_match(q, s) for s in lic["segments"]):
            path = "person"
        elif "business" in paths and bt and any(jaccard(bt, t) >= 0.5 for t in lic["btok"]):
            path = "business"
        if path:
            hits.append((lic, path, place_ok(lic, zip5, addrs)))
    return hits


def main():
    lics, years = load_licences()
    rows = load()
    ts, _ = templates(rows)
    t967 = {l for t in ts if t["income"] == TEMPLATE for l in t["loans"]}
    trend = {r["cand_loan_number"] for r in csv.DictReader(open(OUT / "case_docs_loans.csv"))
             if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_loan_number"]}
    food = [r for r in rows if r["BorrowerState"] == "SC" and r["DateApproved"].endswith("2021")
            and r["NAICSCode"].strip() in FOOD]
    in_a = lambda r: r["BorrowerZip"][:5] in NCHAS_ZIPS
    in_c = lambda r: in_a(r) or (r["ProjectState"] == "SC" and r["ProjectCountyName"].strip().upper() == "CHARLESTON")
    ident = lambda r: (norm_name(r["BorrowerName"]), r["BorrowerZip"][:5])

    def build(sel):
        g = {}
        for r in sel:
            d = g.setdefault(ident(r), {"name": r["BorrowerName"], "addrs": set(), "loans": set()})
            d["addrs"].add(r["BorrowerAddress"]); d["loans"].add(r["LoanNumber"])
        return g

    scopes = {}
    for sc, f in (("A", in_a), ("C", in_c)):
        solo = [r for r in food if r["BusinessType"] in SOLO and f(r)]
        T = build(r for r in solo if r["LoanNumber"] in t967 and r["LoanNumber"] not in trend)
        K = build(r for r in solo if r["LoanNumber"] in trend)
        Cm = {k: v for k, v in build(r for r in solo if r["LoanNumber"] not in t967).items() if k not in T}
        P = build(r for r in food if r["BusinessType"] not in SOLO and f(r) and r["LoanNumber"] not in t967)
        scopes[sc] = {"template": T, "comparison": Cm, "known_case": K, "positive_business": P}

    lines, pairs = [], []
    say = lambda s="": (print(s), lines.append(s))
    say(f"Licence list: {len(lics)} rows, {len(years)} licences; owner filled on {sum(bool(l['owner']) for l in lics)}; "
        f"ZIP on {sum(bool(l['zip']) for l in lics)}")

    cache = {}

    def outcome(grp, key, d, paths):
        ck = (key, paths)
        if ck not in cache:
            hits = match_identity(d["name"], key[1], d["addrs"], lics, paths)
            placed = [(l, p) for l, p, ok in hits if ok]
            cache[ck] = {
                "O1": bool(placed),
                "O2": any("2019" in years[l["licence"]] for l, _ in placed),
                "person": any(p == "person" for _, p in placed),
                "business": any(p == "business" for _, p in placed),
                "name_only": bool(hits) and not placed,
                "name_any": bool(hits),
                "first_2021": bool(placed) and all(min(years[l["licence"]]) == "2021" for l, _ in placed),
            }
            for l, p, ok in hits:
                pairs.append({"group": grp, "borrower_name": d["name"], "borrower_zip": key[1],
                              "loan_numbers": " ".join(sorted(d["loans"])), "path": p, "place_ok": ok,
                              "licence": l["licence"], "licence_years": " ".join(sorted(years[l["licence"]])),
                              "licence_name": l["name"], "licence_dba": l["dba"], "licence_owner": l["owner"],
                              "licence_location": l["location"], "jurisdiction": l["jurisdiction"],
                              "naics": l["naics"]})
        return cache[ck]

    res = {}
    for sc, G in scopes.items():
        say(f"\n=== Scope {sc} ===")
        say(f"{'group':<18}{'n':>5}{'O1':>5}{'rate':>8}{'95% CI':>15}{'O2':>5}{'person':>8}{'biz':>5}{'name-only':>11}{'first=2021':>12}")
        for grp, members in G.items():
            paths = ("business",) if grp == "positive_business" else ("person", "business")
            o = [outcome(grp, k, d, paths) for k, d in members.items()]
            n = len(o)
            c = {f: sum(x[f] for x in o) for f in ("O1", "O2", "person", "business", "name_only", "first_2021")}
            res[(sc, grp)] = (n, c)
            lo, hi = wilson(c["O1"], n)
            say(f"{grp:<18}{n:>5}{c['O1']:>5}{(c['O1'] / n if n else 0):>8.1%}{f'{lo:.0%}-{hi:.0%}':>15}{c['O2']:>5}"
                f"{c['person']:>8}{c['business']:>5}{c['name_only']:>11}{c['first_2021']:>12}")
        for f in ("O1", "O2"):
            (n1, c1), (n2, c2) = res[(sc, "template")], res[(sc, "comparison")]
            p = fisher_lower(c1[f], n1, c2[f], n2)
            pmin = fisher_lower(0, n1, c2[f], n2)
            verdict = "UNINFORMATIVE (even 0 template matches could not reach p < 0.05)" if pmin >= ALPHA else \
                ("template significantly LOWER" if p < ALPHA else "not significantly lower")
            tag = "PRIMARY" if (sc, f) == ("A", "O1") else "secondary"
            say(f"  {tag} {f}: template {c1[f]}/{n1} vs comparison {c2[f]}/{n2}; one-sided Fisher p = {p:.3f} "
                f"(p if template had 0 = {pmin:.3f}) -> {verdict}")

    # False-hit control: court check's negative group vs this food licence list (person + business paths).
    g, _ = court_groups()
    neg = g["negative"]
    addr_by = collections.defaultdict(set)
    for r in rows:
        k = ident(r)
        if k in neg:
            addr_by[k].add(r["BorrowerAddress"])
    o = [outcome("negative_control", k, {"name": nm, "addrs": addr_by[k], "loans": set()}, ("person", "business"))
         for k, nm in neg.items()]
    say(f"\nFalse-hit control (court-check negative group, one-person 2020 non-food, template ZIPs): n={len(o)}; "
        f"name + place {sum(x['O1'] for x in o)}; name-only {sum(x['name_only'] for x in o)}; "
        f"any name match {sum(x['name_any'] for x in o)}")
    pq = sum(person_query(nm) is not None for nm in neg.values())
    say(f"Person-path eligible names: negative {pq}/{len(neg)}; "
        + "; ".join(f"{sc} {grp} {sum(person_query(d['name']) is not None for d in G[grp].values())}/{len(G[grp])}"
                    for sc, G in scopes.items() for grp in ("template", "comparison")))

    (OUT / "template_owner_names_summary.txt").write_text("\n".join(lines) + "\n")
    with open(OUT / "template_owner_names_matches.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pairs[0]) if pairs else ["group"])
        w.writeheader(); w.writerows(pairs)
    print(f"\nWrote outputs/template_owner_names_summary.txt and {len(pairs)} pairs to outputs/template_owner_names_matches.csv")


if __name__ == "__main__":
    main()
