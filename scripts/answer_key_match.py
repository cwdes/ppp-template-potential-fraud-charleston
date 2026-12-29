"""Match DOJ COVID-fraud defendants (answer key) to local PPP loans, then score each screen.

Inputs: outputs/answer_key_*.csv (gitignored; names individuals). Built from DOJ press releases.
Outputs: outputs/answer_key_matches.csv (gitignored) + aggregate screen scores printed to the terminal.

Matching rule (never name alone): a candidate name (each business name, plus the defendant's own name,
since sole props file under a person's name) must equal the normalized borrower name AND
  - strong: borrower city or county agrees with the defendant's city/county, or
  - weak:   state agrees only (printed for manual review, NOT scored), unless
  - codef:  the weak match's loan sits at the same address as a strong match for a co-defendant in the same case.
Person names are compared order-insensitively ("SMITH JOHN" == "JOHN SMITH").

Scoring is per CASE, not per loan: one ring can contribute many loans at one address, and counting
each loan would multiply a single example. Defendants are grouped into cases by shared docket number,
shared first press release, or matched loans at a shared address.

Usage: python3 scripts/answer_key_match.py [extract.csv]   (default: statewide SC+NC extract if present, else local)
"""
import collections, csv, glob, re, sys
from pathlib import Path
from ppp_common import load, amt, norm_name, norm_addr
from ppp_flags import flags, FLAG_DESC

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
STATE = {"SC": "SC", "SOUTH CAROLINA": "SC", "NC": "NC", "NORTH CAROLINA": "NC"}


def tokset(n):
    return " ".join(sorted(norm_name(n).split()))


def norm_city(c):
    c = re.sub(r"[^A-Z ]", " ", (c or "").upper())
    c = re.sub(r"\bNORTH\b", "N", c)
    c = re.sub(r"\bMOUNT\b", "MT", c)
    return re.sub(r"\s+", " ", c).strip()


def norm_county(c):
    return re.sub(r"\s+COUNTY$", "", (c or "").upper().strip())


RAW = ROOT / "data" / "raw"
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else (RAW / "ppp_scnc_240930.csv" if (RAW / "ppp_scnc_240930.csv").exists() else RAW / "ppp_local_240930.csv")
rows = load(SRC)
print(f"Loans: {SRC.name} ({len(rows):,})")
fl = flags(rows)
by_name = collections.defaultdict(list)
for r in rows:
    by_name[norm_name(r["BorrowerName"])].append(r)
    by_name[tokset(r["BorrowerName"])].append(r)

defs = []
for p in sorted(glob.glob(str(OUT / "answer_key_*.csv"))):
    if p.endswith("answer_key_matches.csv"):
        continue
    for d in csv.DictReader(open(p, newline="")):
        d["_file"] = Path(p).name
        defs.append(d)
print(f"Answer key: {len(defs)} defendants from {sorted({d['_file'] for d in defs})}")

def case_of(d):
    m = re.search(r"\d:\d{2}-(cr|cv)-\d+", d.get("case_number") or "")
    if m:
        return m.group(0)
    url = (d.get("source_urls") or "").split(";")[0].strip()
    return url or d["defendant_name"]


matches, seen = [], set()
for d in defs:
    st = STATE.get((d.get("defendant_state") or "").upper().strip(), "")
    city, county = norm_city(d.get("defendant_city")), norm_county(d.get("defendant_county"))
    cands = [b for b in (d.get("business_names") or "").split(";") if b.strip()]
    cands.append(d.get("defendant_name") or "")
    for c in cands:
        for key in {norm_name(c), tokset(c)}:
            if len(key) < 5:
                continue
            for r in by_name.get(key, []):
                if (d["defendant_name"], r["LoanNumber"]) in seen:
                    continue
                if city and norm_city(r["BorrowerCity"]) == city or county and norm_county(r["ProjectCountyName"]) == county:
                    tier = "strong"
                elif st and r["BorrowerState"] == st:
                    tier = "weak"
                else:
                    continue
                seen.add((d["defendant_name"], r["LoanNumber"]))
                matches.append({"tier": tier, "case": case_of(d), "addr": (norm_addr(r["BorrowerAddress"]), r["BorrowerZip"][:5]), "defendant": d["defendant_name"], "matched_on": c.strip(),
                                "program": d.get("program", ""), "disposition": d.get("disposition", ""),
                                "loan": r["LoanNumber"], "borrower": r["BorrowerName"], "city": r["BorrowerCity"],
                                "county": r["ProjectCountyName"], "amount": amt(r), "date": r["DateApproved"],
                                "lender": r["OriginatingLender"], "btype": r["BusinessType"],
                                "flags": ";".join(sorted(fl[r["LoanNumber"]])), "source": d.get("source_urls", "")})

# Promote weak matches that share an address with a strong co-defendant match in the same case.
strong_addr = {(m["case"], m["addr"]) for m in matches if m["tier"] == "strong"}
for m in matches:
    if m["tier"] == "weak" and (m["case"], m["addr"]) in strong_addr:
        m["tier"] = "codef"

# Union cases that share a matched-loan address (rings often span several press releases).
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        x = parent[x]
    return x
by_addr = {}
for m in matches:
    if m["tier"] == "weak":
        continue
    find(m["case"])
    if m["addr"] in by_addr:
        parent[find(m["case"])] = find(by_addr[m["addr"]])
    by_addr.setdefault(m["addr"], m["case"])
for m in matches:
    m["case"] = find(m["case"])
    m["addr"] = " ".join(m["addr"])

OUT.mkdir(exist_ok=True)
with open(OUT / "answer_key_matches.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(matches[0]) if matches else ["tier"])
    w.writeheader()
    w.writerows(matches)

strong = [m for m in matches if m["tier"] != "weak"]
print(f"Matched loans: {len(strong)} strong/codef ({len({m['defendant'] for m in strong})} defendants, "
      f"{len({m['case'] for m in strong})} cases), {len(matches) - len(strong)} weak (review only). "
      f"Detail: outputs/answer_key_matches.csv\n")
for m in matches:
    print(f"  [{m['tier']}] {m['defendant']} -> {m['borrower']} | {m['city']} | ${m['amount']:,.0f} | {m['date']} | {m['lender']} | {m['flags'] or '-'}")

if strong:
    cases = collections.defaultdict(set)
    for m in strong:
        cases[m["case"]].add(m["loan"])
    print(f"\nCases ({len(cases)}): defendants and flags per case")
    for c, ls in cases.items():
        who = sorted({m["defendant"] for m in strong if m["case"] == c})
        print(f"  {len(ls)} loans | {', '.join(who)[:70]} | {';'.join(sorted(set().union(*(fl[l] for l in ls)))) or '-'}")
    print(f"\nScreen scores BY CASE ({len(cases)} cases; a case counts as caught if any of its loans is flagged)")
    print(f"  {'flag':24s}{'cases':>8s}{'loan base rate':>16s}")
    for k in FLAG_DESC:
        hit = sum(any(k in fl[l] for l in ls) for ls in cases.values())
        print(f"  {k:24s}{f'{hit}/{len(cases)}':>8s}{sum(k in s for s in fl.values()) / len(rows):>16.1%}")

    known = {m["loan"] for m in strong}
    print(f"\n(Per-loan view, inflated by rings) Screen scores on {len(known)} strong-matched loans vs all {len(rows):,} loans")
    print("(recall = share of known-fraud loans the flag catches; lift = recall / base rate. Tiny n: read as direction only.)")
    print(f"  {'flag':24s}{'recall':>12s}{'base rate':>12s}{'lift':>8s}")
    for k in FLAG_DESC:
        hit = sum(k in fl[l] for l in known)
        base = sum(k in s for s in fl.values()) / len(rows)
        print(f"  {k:24s}{f'{hit}/{len(known)}':>12s}{base:>12.1%}{(hit / len(known)) / base if base else 0:>8.1f}")
    anyf = sum(bool(fl[l]) for l in known)
    print(f"  any flag: {anyf}/{len(known)}  |  base rate {sum(bool(s) for s in fl.values()) / len(rows):.1%}")
