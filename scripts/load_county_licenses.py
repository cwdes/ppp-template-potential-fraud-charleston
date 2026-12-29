"""Charleston County business licences (FOIA-2026-01693) cross-checked against focus-county PPP loans.

The county's public records response (received 2026-10-09) is its business licence list for 2019-2021:
7,126 rows, 18 columns. This loads it, cleans it, and matches licences to PPP loans on normalised street
address + 5-digit ZIP. Name similarity is recorded as a supporting check only:
  - address_name    same street + ZIP, units compatible, names similar (token Jaccard >= NAME_SIM)
  - address_only    same street + ZIP, units compatible, names dissimilar (co-location, not identity:
                    a sole proprietor's PPP name is a person, the licence name is often a trade name)
  - different_unit  same street + ZIP but both records carry different units (not counted as a match)
There is no name-only matching. Addresses holding several borrowers and/or licensees are labelled with
their shape (1:1, 1:many, many:1, many:many) instead of being forced into one-to-one pairs.

A match or non-match is context, not a finding. The list covers 2019-2021 only and the county's
licensing jurisdictions only, and many legitimate sole proprietors never hold a county licence, so a
non-match is a weak signal. Flags are reasons to look, not findings.

Row-level pairs (names, addresses) go to outputs/county_license_matches.csv (gitignored). Aggregates go
to the terminal and outputs/county_licenses_summary.txt.

Usage: .venv/bin/python scripts/load_county_licenses.py [licences.csv]
Burst flags come from data/ledger.duckdb (build_db.py); without it the burst group is skipped.
"""
import collections, csv, datetime, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ppp_common import SOLO, load, norm_name

ROOT = Path(__file__).resolve().parent.parent
LICENSES = ROOT / "data" / "raw" / "requests" / "charleston-county-foia-2026-01693" / "Business list 2019 to 2021.csv"
OUT = ROOT / "outputs"
COLUMNS = ["Internal ID", "Date", "Name", "Address 1", "City", "State", "Postal Code", "Type", "License Type",
           "Transaction Number", "License Status", "Business Type/NAICS", "Jurisdiction",
           "In/Out of Jurisdiction Classification", "Mailing Address (Source from Customer)", "Company Type",
           "Email", "Phone"]
NAME_SIM = 0.5
FLAG_GROUPS = ("max_loan", "template", "burst", "double_dip")

ABBR = {
    "STREET": "ST", "STR": "ST", "ROAD": "RD", "AVENUE": "AVE", "AV": "AVE", "DRIVE": "DR", "LANE": "LN",
    "COURT": "CT", "BOULEVARD": "BLVD", "PLACE": "PL", "CIRCLE": "CIR", "HIGHWAY": "HWY", "PARKWAY": "PKWY",
    "TERRACE": "TER", "TRAIL": "TRL", "SQUARE": "SQ", "PLAZA": "PLZ", "EXTENSION": "EXT", "POINT": "PT",
    "CROSSING": "XING", "COVE": "CV", "RIDGE": "RDG", "ALLEY": "ALY", "EXPRESSWAY": "EXPY", "FREEWAY": "FWY",
    "HEIGHTS": "HTS", "LANDING": "LNDG", "MOUNT": "MT", "CENTER": "CTR", "ISLAND": "IS",
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
    "NORTHEAST": "NE", "NORTHWEST": "NW", "SOUTHEAST": "SE", "SOUTHWEST": "SW",
}
UNIT_RE = re.compile(r"(?:\b(?:APT|APARTMENT|UNIT|STE|SUITE|BLDG|BUILDING|LOT|RM|ROOM|FL|FLOOR|SPC|SPACE|TRLR)\b\s*#?|#)"
                     r"\s*([A-Z0-9-]+)")
NON_SITUS = re.compile(r"^(?:P ?O ?BOX|POST OFFICE BOX)\b|^(?:N/?A|NONE|UNKNOWN)?$")


def clean_name(n):
    """Drop the county's leading numeric account token: '123456 ACME WIDGETS LLC' -> 'ACME WIDGETS LLC'."""
    return re.sub(r"^\s*\d{5,}\s+", "", n or "").strip()


def parse_naics(s):
    """'Mobile Food Services - 722330' or '... - 531110 Rate Class 7' -> the last 6-digit code, else ''."""
    m = re.findall(r"(?<!\d)(\d{6})(?!\d)", s or "")
    return m[-1] if m else ""


def parse_date(s):
    s = (s or "").strip().split(" ")[0]
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def zip5(z):
    d = re.sub(r"\D", "", z or "")
    return d[:5] if len(d) >= 5 else ""


def norm_street(a):
    """-> (street key without unit, unit). Both '' for blanks and PO boxes, which are not premises."""
    a = re.sub(r"[.,]", " ", (a or "").upper())
    units = [m.group(1).lstrip("0") or "0" for m in UNIT_RE.finditer(a)]
    a = UNIT_RE.sub(" ", a)
    street = " ".join(ABBR.get(t, t) for t in re.split(r"[^A-Z0-9/-]+", a) if t)
    street = re.sub(r"\b(?:US|SC|STATE) HWY\b", "HWY", street)
    if NON_SITUS.match(street):
        return "", ""
    return street, "-".join(units)


def name_sim(a, b):
    """Token Jaccard of normalised names (legal suffixes dropped). Supporting evidence only."""
    x, y = set(norm_name(a).split()), set(norm_name(b).split())
    return len(x & y) / len(x | y) if x and y else 0.0


def load_licenses(path=None):
    """-> (licence dicts, count of malformed rows skipped). Raises if the header is not the expected 18 columns."""
    with open(path or LICENSES, newline="", encoding="utf-8-sig", errors="replace") as f:
        rd = csv.reader(f, delimiter=",", quotechar='"', doublequote=True, quoting=csv.QUOTE_MINIMAL)
        header = [h.strip() for h in next(rd)]
        if header != COLUMNS:
            raise ValueError(f"unexpected header: {header}")
        out, bad = [], 0
        for row in rd:
            if len(row) != len(COLUMNS):
                bad += bool(any(c.strip() for c in row))
                continue
            r = dict(zip(COLUMNS, (c.strip() for c in row)))
            street, unit = norm_street(r["Address 1"])
            out.append({
                "internal_id": r["Internal ID"], "date": parse_date(r["Date"]), "raw_name": r["Name"],
                "name": clean_name(r["Name"]), "address": r["Address 1"], "city": r["City"].upper(),
                "state": r["State"], "street": street, "unit": unit, "zip": zip5(r["Postal Code"]),
                "type": r["Type"], "license_type": r["License Type"], "txn": r["Transaction Number"],
                "status": r["License Status"], "naics": parse_naics(r["Business Type/NAICS"]),
                "jurisdiction": r["Jurisdiction"].split(":")[-1].strip(),
                "in_out": r["In/Out of Jurisdiction Classification"], "company_type": r["Company Type"],
            })
    return out, bad


def prep_loan(r):
    street, unit = norm_street(r["BorrowerAddress"])
    return {"loan": str(r["LoanNumber"]), "name": r["BorrowerName"], "address": r["BorrowerAddress"],
            "street": street, "unit": unit, "zip": zip5(r["BorrowerZip"]), "naics": r["NAICSCode"].strip(),
            "date": parse_date(r["DateApproved"]), "solo": r["BusinessType"] in SOLO, "btype": r["BusinessType"],
            "county": (r["ProjectState"].strip(), r["ProjectCountyName"].strip().upper())}


def unit_rel(a, b):
    return "same" if a == b else "one_blank" if not a or not b else "differs"


def tier(p):
    if p["unit"] == "differs":
        return "different_unit"
    return "address_name" if p["sim"] >= NAME_SIM else "address_only"


def match(licenses, loans):
    """Every (loan, licence) pair sharing street key + ZIP, with unit relation and name similarity."""
    by_addr = collections.defaultdict(list)
    for l in licenses:
        if l["street"] and l["zip"]:
            by_addr[l["street"], l["zip"]].append(l)
    pairs = []
    for ln in loans:
        if not (ln["street"] and ln["zip"]):
            continue
        for l in by_addr.get((ln["street"], ln["zip"]), ()):
            pairs.append({"loan": ln, "lic": l, "unit": unit_rel(ln["unit"], l["unit"]), "sim": name_sim(ln["name"], l["name"])})
    return pairs


RANK = {"address_name": 0, "address_only": 1, "different_unit": 2}


def best_pairs(pairs):
    """{loan number: strongest pair}: name-supported first, then same unit, then highest name similarity."""
    best = {}
    for p in pairs:
        k = (RANK[tier(p)], p["unit"] != "same", -p["sim"])
        if p["loan"]["loan"] not in best or k < best[p["loan"]["loan"]][0]:
            best[p["loan"]["loan"]] = (k, p)
    return {ln: v[1] for ln, v in best.items()}


def address_shapes(pairs):
    """{(street, zip): (shape, borrowers, licensees)} over unit-compatible pairs. Entities are counted by
    normalised name so a first + second draw, or a licence renewal, is one entity, not two."""
    bor, lic = collections.defaultdict(set), collections.defaultdict(set)
    for p in pairs:
        if tier(p) == "different_unit":
            continue
        k = p["lic"]["street"], p["lic"]["zip"]
        bor[k].add(norm_name(p["loan"]["name"]) or p["loan"]["loan"])
        lic[k].add(norm_name(p["lic"]["name"]) or p["lic"]["internal_id"])
    out = {}
    for k in bor:
        b, c = len(bor[k]), len(lic[k])
        out[k] = ("1:1" if b == c == 1 else "1 borrower : many licensees" if b == 1
                  else "many borrowers : 1 licensee" if c == 1 else "many : many", b, c)
    return out


def naics_agreement(a, b):
    if not a or not b or a == "999990":
        return "missing"
    return "same 6-digit" if a == b else "same 4-digit" if a[:4] == b[:4] else "same sector (2-digit)" if a[:2] == b[:2] else "different"


def timing(lic_date, loan_date):
    if not lic_date or not loan_date:
        return "date missing"
    d = (lic_date - loan_date).days
    return ("licence >1y before loan" if d < -365 else "licence 0-365d before loan" if d <= 0
            else "licence 1-90d after loan" if d <= 90 else "licence >90d after loan")


def flag_groups(rows):
    """{LoanNumber: set of FLAG_GROUPS} from ppp_flags (max-loan, template, double-dip) and ppp_bursts."""
    from ppp_flags import flags
    g = collections.defaultdict(set)
    for ln, s in flags(rows).items():
        if "solo_at_cap" in s: g[str(ln)].add("max_loan")
        if "template" in s: g[str(ln)].add("template")
        if s & {"dup_draw_t1", "dup_draw_t2", "dup_draw_t3"}: g[str(ln)].add("double_dip")
    db = ROOT / "data" / "ledger.duckdb"
    have_bursts = db.exists()
    if have_bursts:
        import duckdb
        from ppp_bursts import bursts
        bs, _ = bursts(duckdb.connect(str(db), read_only=True), True)
        for b in bs:
            for ln in b["loans"]:
                g[str(ln)].add("burst")
    return g, have_bursts


def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def report(lics, bad, loans, pairs, groups, have_bursts):
    out = []
    say = out.append
    say("Charleston County business licences (FOIA-2026-01693) x focus-county PPP loans")
    say("Screening only. Matches and flags are reasons to look, not findings.\n")

    say(f"Licence rows loaded: {len(lics):,} (malformed rows skipped: {bad})")
    say("  by year: " + ", ".join(f"{y}: {n:,}" for y, n in sorted(collections.Counter(l['date'].year if l['date'] else 'no date' for l in lics).items(), key=str)))
    say("  status: " + ", ".join(f"{s or '(blank)'}: {n:,}" for s, n in collections.Counter(l["status"] for l in lics).most_common()))
    say("  licence type: " + ", ".join(f"{s or '(blank)'}: {n:,}" for s, n in collections.Counter(l["license_type"] for l in lics).most_common(6)))
    say("  jurisdiction: " + ", ".join(f"{s or '(blank)'}: {n:,}" for s, n in collections.Counter(l["jurisdiction"] for l in lics).most_common(8)))
    say("  company type: " + ", ".join(f"{s or '(blank)'}: {n:,}" for s, n in collections.Counter(l["company_type"] for l in lics).most_common(6)))
    say(f"  NAICS parsed: {sum(bool(l['naics']) for l in lics):,}; leading ID stripped from name: {sum(l['name'] != l['raw_name'] for l in lics):,}")
    say(f"  usable street address + ZIP: {sum(bool(l['street'] and l['zip']) for l in lics):,}; with a unit: {sum(bool(l['unit']) for l in lics):,}")
    say(f"  distinct licensees (normalised name): {len({norm_name(l['name']) for l in lics}):,}")

    per_addr = collections.defaultdict(set)
    for l in lics:
        if l["street"] and l["zip"]:
            per_addr[l["street"], l["zip"]].add(norm_name(l["name"]))
    buckets = collections.Counter("1" if len(v) == 1 else "2" if len(v) == 2 else "3-4" if len(v) <= 4 else "5-9" if len(v) <= 9 else "10+"
                                  for v in per_addr.values())
    say(f"\nLicensees per address ({len(per_addr):,} distinct street+ZIP): " + ", ".join(f"{k}: {buckets[k]:,}" for k in ("1", "2", "3-4", "5-9", "10+")))

    best = best_pairs(pairs)
    shapes = address_shapes(pairs)
    tiers = collections.Counter(tier(p) for p in pairs)
    say(f"\nLoan-licence pairs on street + ZIP: {len(pairs):,} (" + ", ".join(f"{t}: {tiers[t]:,}" for t in RANK) + ")")
    bt = collections.Counter(tier(p) for p in best.values())
    say(f"Loans with any pair: {len(best):,}; strongest pair per loan: " + ", ".join(f"{t}: {bt[t]:,}" for t in RANK))
    sh = collections.Counter(shapes[p["lic"]["street"], p["lic"]["zip"]][0] for p in best.values() if tier(p) != "different_unit")
    say("Address shape of matched loans (ambiguity, not forced to 1:1): " + ", ".join(f"{k}: {n:,}" for k, n in sh.most_common()))

    def matched(ln, strict):
        p = best.get(ln["loan"])
        return bool(p) and (tier(p) == "address_name" if strict else tier(p) != "different_unit")

    names = ["all loans", "any flag", "unflagged"] + [g for g in FLAG_GROUPS if g != "burst" or have_bursts]
    sel = {"all loans": lambda ln: True, "any flag": lambda ln: bool(groups.get(ln["loan"])),
           "unflagged": lambda ln: not groups.get(ln["loan"])}
    sel.update({g: (lambda g: lambda ln: g in groups.get(ln["loan"], ()))(g) for g in FLAG_GROUPS})
    scopes = [("Charleston County, SC loans", [ln for ln in loans if ln["county"] == ("SC", "CHARLESTON")]),
              ("Charleston tri-county, SC loans (Berkeley/Dorchester ZIPs overlap county licensing areas)",
               [ln for ln in loans if ln["county"][0] == "SC"])]
    say("\nMatch rate = loans with a unit-compatible street+ZIP licence match; 'name-supported' also needs similar names."
        + ("" if have_bursts else "\n(burst group skipped: data/ledger.duckdb not found)"))
    for label, scope in scopes:
        say(f"\n{label}: {len(scope):,}")
        say(f"  {'group':<14}{'subset':<11}{'loans':>8}{'matched':>9}{'rate':>8}{'name-supp':>11}{'rate':>8}")
        for g in names:
            for sub, keep in (("all", lambda ln: True), ("one-person", lambda ln: ln["solo"]), ("other", lambda ln: not ln["solo"])):
                v = [ln for ln in scope if sel[g](ln) and keep(ln)]
                m = sum(matched(ln, False) for ln in v)
                s = sum(matched(ln, True) for ln in v)
                say(f"  {g:<14}{sub:<11}{len(v):>8,}{m:>9,}{pct(m, len(v)):>8}{s:>11,}{pct(s, len(v)):>8}")

    for label, keep in (("all matched loans", lambda p: True), ("flagged matched loans", lambda p: bool(groups.get(p["loan"]["loan"])))):
        v = [p for p in best.values() if tier(p) != "different_unit" and keep(p)]
        say(f"\n{label} ({len(v):,}), by strength:")
        for t in ("address_name", "address_only"):
            w = [p for p in v if tier(p) == t]
            if not w:
                continue
            say(f"  {t} ({len(w):,})")
            for title, f in (("NAICS loan vs licence", lambda p: naics_agreement(p["loan"]["naics"], p["lic"]["naics"])),
                             ("licence status", lambda p: p["lic"]["status"] or "(blank)"),
                             ("licence date vs loan approval", lambda p: timing(p["lic"]["date"], p["loan"]["date"]))):
                say(f"    {title}: " + ", ".join(f"{k}: {n:,}" for k, n in collections.Counter(map(f, w)).most_common()))
    say("\nCaveats: licences cover 2019-2021 and the county's licensing jurisdictions only; many legitimate sole proprietors"
        "\nhold no county licence; 'Date' is the licence transaction date, not necessarily first issue; address matching"
        "\nmisses spelling variants and missing street suffixes. Non-match is a weak signal.")
    return out


def write_pairs(pairs, groups, shapes, path):
    cols = ["loan_number", "borrower_name", "borrower_address", "borrower_zip", "business_type", "loan_naics",
            "date_approved", "flags", "licence_internal_id", "licence_name", "licence_address", "licence_zip",
            "licence_naics", "licence_date", "licence_status", "licence_type", "company_type", "jurisdiction",
            "unit_relation", "name_similarity", "tier", "address_shape", "borrowers_at_address", "licensees_at_address"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for p in sorted(pairs, key=lambda p: (RANK[tier(p)], p["loan"]["loan"])):
            ln, l = p["loan"], p["lic"]
            shape, b, c = shapes.get((l["street"], l["zip"]), ("", "", ""))
            w.writerow([ln["loan"], ln["name"], ln["address"], ln["zip"], ln["btype"], ln["naics"], ln["date"],
                        ";".join(sorted(groups.get(ln["loan"], ()))), l["internal_id"], l["name"], l["address"], l["zip"],
                        l["naics"], l["date"], l["status"], l["license_type"], l["company_type"], l["jurisdiction"],
                        p["unit"], round(p["sim"], 2), tier(p), shape, b, c])


if __name__ == "__main__":
    lics, bad = load_licenses(sys.argv[1] if len(sys.argv) > 1 else None)
    rows = load()
    loans = [prep_loan(r) for r in rows]
    groups, have_bursts = flag_groups(rows)
    pairs = match(lics, loans)
    lines = report(lics, bad, loans, pairs, groups, have_bursts)
    print("\n".join(lines))
    OUT.mkdir(exist_ok=True)
    (OUT / "county_licenses_summary.txt").write_text("\n".join(lines) + "\n")
    write_pairs(pairs, groups, address_shapes(pairs), OUT / "county_license_matches.csv")
    print(f"\nWrote outputs/county_licenses_summary.txt and outputs/county_license_matches.csv ({len(pairs):,} pairs; names, gitignored)")
