"""PACER check, offline matcher. Implements findings/2026-12-26-template-pacer-check.md.

Input: a PACER Case Locator (PCL) download as CSV, saved under data/raw/pacer/ (gitignored). The plan's party
search failed on the site, so the list used is a case search (court type All, case type cr, region South Carolina),
pulled one year at a time and concatenated; names are read from the defendant rows' titles. Date filed 2020-04-01
to 2026-12-29 (the run date fixed when this matcher was committed, before any search).
The known case's number is read from outputs/case_docs_loans.csv (gitignored), not hard-coded.

Output: outputs/pacer_check_summary.txt (counts) and outputs/pacer_check_hits.csv (names, case numbers;
gitignored, never publish). Run from the repo root:
    PYTHONPATH=scripts .venv/bin/python scripts/template_pacer_check.py data/raw/pacer/<file>.csv
"""
import csv, re, sys
from pathlib import Path

import duckdb

from ppp_common import norm_name
from template_court_check import groups, qtokens, party_match, fisher_upper, OUT, ROOT
from template_food_checks import wilson

FILED_FROM, FILED_TO = "2020-04-01", "2026-12-29"
ALPHA = 0.05
CASE_RE = re.compile(r"(\d):(\d{2}|\d{4})-?([a-z]{2})-?(\d+)", re.I)


def case_key(s):
    """Office:YY-type-number or office:YYYYtypenumber (both PCL forms) -> (yy, type, number); None if unparseable."""
    m = CASE_RE.search(s or "")
    if not m:
        return None
    return (m.group(2)[-2:], m.group(3).lower(), int(m.group(4)))


def known_case_key(name="Trendsetter"):
    """(yy, type, number) of a known case, from the case label in outputs/case_docs_loans.csv."""
    for r in csv.DictReader(open(OUT / "case_docs_loans.csv")):
        if r["case"].startswith(name):
            return case_key(r["case"])
    raise SystemExit(f"{name} not found in outputs/case_docs_loans.csv")


def pick(headers, *want):
    for w in want:
        for h in headers:
            if w in h.lower():
                return h
    return None


def pick_exact(headers, *want):
    # Exact header match (case/space-insensitive): substring matching took mdlJudgeLastName for a party name.
    norm = {h.lower().replace(" ", "").replace("_", ""): h for h in headers}
    for w in want:
        if w in norm:
            return norm[w]
    return None


def to_iso(d):
    d = (d or "").strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", d)
    if m:
        return f"{m.group(3)}-{m.group(1).zfill(2)}-{m.group(2).zfill(2)}"
    return d[:10]


def load_pcl(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8-sig")))
    h = list(rows[0]) if rows else []
    # Party-search downloads carry a party-name column. Case-search downloads (the workaround, see plan) carry only
    # a title: "USA v. X et al - Full Name" for each defendant row, "USA v. X et al" for the case row.
    cols = {"party": pick_exact(h, "partyname", "party"),
            "case": pick(h, "case number full", "casenumberfull", "case number", "case_number", "casenumber"),
            "title": pick(h, "case title", "title"), "filed": pick(h, "date filed", "filed"),
            "court": pick(h, "court id", "court"), "role": pick_exact(h, "partyrole", "role")}
    print("PCL columns:", cols)
    out = []
    for r in rows:
        k = case_key(r.get(cols["case"], ""))
        if not k:
            continue
        filed = to_iso(r.get(cols["filed"], "")) if cols["filed"] else ""
        title = r.get(cols["title"], "") if cols["title"] else ""
        if cols["party"]:
            party = r.get(cols["party"], "")
        elif " - " in title:
            party = title.rsplit(" - ", 1)[1]
        else:
            continue  # case row; its defendants have their own rows
        out.append({"party": party, "case": r.get(cols["case"], ""), "key": k,
                    "title": r.get(cols["title"], "") if cols["title"] else "", "filed": filed,
                    "court": r.get(cols["court"], "") if cols["court"] else "",
                    "role": r.get(cols["role"], "") if cols["role"] else ""})
    return out, cols


def main(path):
    parties, cols = load_pcl(path)
    lines = []
    say = lambda s="": (print(s), lines.append(s))
    in_range = [p for p in parties if not p["filed"] or FILED_FROM <= p["filed"] <= FILED_TO]
    say(f"PCL rows: {len(parties)} parseable; in date range {FILED_FROM}..{FILED_TO}: {len(in_range)}; "
        f"case types: " + ", ".join(f"{t} {sum(p['key'][1] == t for p in in_range)}"
                                    for t in sorted({p['key'][1] for p in in_range})))
    TRENDSETTER = known_case_key()
    trend = [p for p in in_range if p["key"] == TRENDSETTER]
    say(f"Format probe: Trendsetter case rows {len(trend)} (8 defendants expected if every party is listed)")

    # Groups: identical to the CourtListener check (template, food, negative, positive) plus V2.
    g, meta = groups()
    akcase, akn = {}, set()
    for r in csv.DictReader(open(OUT / "answer_key_dsc.csv")):
        akn.add(r["defendant_name"])
        k = case_key(r["case_number"])
        if k:
            akcase.setdefault(r["defendant_name"], k)
    con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
    v2, v2case = {}, {}
    for dfd, b in con.execute("select distinct defendant, borrower from ak_matches where tier = 'strong'").fetchall():
        if dfd in akn and b:
            v2.setdefault(norm_name(b), b)
            if dfd in akcase:
                v2case.setdefault(norm_name(b), akcase[dfd])
    for r in csv.DictReader(open(OUT / "case_docs_loans.csv")):
        if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_borrower_name"]:
            v2.setdefault(norm_name(r["cand_borrower_name"]), r["cand_borrower_name"])
            v2case[norm_name(r["cand_borrower_name"])] = TRENDSETTER
    pos_case = {k: akcase.get(k[0]) for k in g["positive"]}

    allg = {"V2 (PPP names)": v2, "positive": g["positive"], "template": g["template"], "food": g["food"],
            "negative": g["negative"]}
    res, hits, misses = {}, [], {}
    case_keys = {p["key"] for p in in_range}
    for grp, names in allg.items():
        n_q = p1 = mj = po = own = own_n = 0
        miss = {"case not in list": 0, "case in list, name not matched": 0}
        for k, nm in names.items():
            qt = qtokens(nm)
            if len(qt) < 2:
                continue
            n_q += 1
            m = [p for p in in_range if party_match(qt, p["party"])]
            types = {p["key"][1] for p in m}
            p1 += "cr" in types; mj += "mj" in types; po += "po" in types
            known = v2case.get(k) if grp.startswith("V2") else pos_case.get(k) if grp == "positive" else None
            if known:
                own_n += 1
                found = any(p["key"] == known for p in m)
                own += found
                if not found:  # diagnostic added after the results run; counts only
                    miss["case not in list" if known not in case_keys else "case in list, name not matched"] += 1
            for p in m:
                hits.append({"group": grp, "name": nm, "party": p["party"], "case": p["case"], "title": p["title"],
                             "filed": p["filed"], "own_case": bool(known and p["key"] == known)})
        res[grp] = (n_q, p1)
        lo, hi = wilson(p1, n_q)
        say(f"{grp:<16} queryable {n_q:>4}  P1 (cr) {p1:>3} ({(p1 / n_q if n_q else 0):.1%}, CI {lo:.0%}-{hi:.0%})  "
            f"mj {mj}  po {po}" + (f"  own-case recall {own}/{own_n} ({own / own_n:.0%})" if own_n else ""))
        if own_n:
            misses[grp] = miss

    (n1, a), (n2, b) = res["template"], res["negative"]
    p = fisher_upper(a, n1, b, n2)
    say(f"\nPRIMARY: template {a}/{n1} vs negative {b}/{n2} at P1; one-sided Fisher (template higher) p = {p:.3f}"
        f" -> {'significant' if p < ALPHA else 'not significant'} at alpha {ALPHA}")
    say("Read only if both recall checks are >= 50% (plan).")
    say("\nOwn-case recall misses (diagnostic, added after the run): " +
        "; ".join(f"{g}: " + ", ".join(f"{k} {v}" for k, v in m.items()) for g, m in misses.items()))

    (OUT / "pacer_check_summary.txt").write_text("\n".join(lines) + "\n")
    with open(OUT / "pacer_check_hits.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "party", "case", "title", "filed", "own_case"])
        w.writeheader(); w.writerows(hits)
    print(f"Wrote outputs/pacer_check_summary.txt and {len(hits)} hits to outputs/pacer_check_hits.csv")


if __name__ == "__main__":
    main(sys.argv[1])
