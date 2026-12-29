"""City of North Charleston business licences (2026-FOIA-886) profiled and cross-checked against PPP loans.

The city's reply is a spreadsheet ("FOIA 886.xlsx"). This reads it with the standard library only (an xlsx is
a zip of XML), profiles every sheet (header, rows, how full each column is), detects the location address,
ZIP, name, NAICS/classification, date and status columns from the header text, and matches licences to PPP
loans on normalised street address + 5-digit ZIP with the same tiers as load_county_licenses.py:
  address_name / address_only / different_unit. There is no name-only matching.

A match or non-match is context, not a finding. Many legitimate sole proprietors never hold a city licence,
so a non-match is a weak signal. Flags are reasons to look, not findings.

Row-level pairs (names, addresses) go to outputs/nchas_license_matches.csv (gitignored). The profile and
aggregates go to the terminal and outputs/nchas_licenses_summary.txt. Name-column values are never printed.

Usage: .venv/bin/python scripts/load_nchas_licenses.py [workbook.xlsx]
"""
import collections, csv, datetime, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import load_county_licenses as lc
from ppp_common import load, norm_name

ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "data" / "raw" / "requests" / "city-of-north-charleston-sc-2026-foia-886" / "FOIA 886.xlsx"
COUNTY = lc.LICENSES
OUT = ROOT / "outputs"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
NCHAS_ZIPS = ("29405", "29406", "29418", "29420")  # North Charleston ZIPs named in request #5
CITY_TAIL = re.compile(r"[\s,]+(?:NORTH CHARLESTON|N CHARLESTON|NO CHARLESTON|CHARLESTON|LADSON|SUMMERVILLE|HANAHAN|"
                       r"GOOSE CREEK|LINCOLNVILLE)\b.*$")


# ---------- xlsx reading ----------

def col_index(ref):
    """'B12' -> 1 (0-based column)."""
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def excel_date(v):
    """Excel serial day number (1900 system) -> date, else None."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if not 20000 < f < 80000:  # 1954..2119: outside that it is not a plausible licence date
        return None
    return (datetime.datetime(1899, 12, 30) + datetime.timedelta(days=f)).date()


def read_xlsx(path):
    """-> [(sheet name, [row lists of strings])]. Numbers stay as their text; dates are converted later."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
                t = r.get("Target").lstrip("/")
                rels[r.get("Id")] = t if t.startswith("xl/") else "xl/" + t
        sheets = []
        for i, s in enumerate(ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS)):
            target = rels.get(s.get(REL), f"xl/worksheets/sheet{i + 1}.xml")
            rows = []
            for row in ET.fromstring(z.read(target)).iter(f"{{{NS['m']}}}row"):
                cells = {}
                for j, c in enumerate(row.findall("m:c", NS)):
                    k = col_index(c.get("r")) if c.get("r") else j
                    t, v = c.get("t"), c.find("m:v", NS)
                    if t == "s" and v is not None:
                        val = shared[int(v.text)]
                    elif t == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
                    else:
                        val = v.text if v is not None and v.text else ""
                    cells[k] = val.strip()
                rows.append([cells.get(k, "") for k in range(max(cells) + 1)] if cells else [])
            sheets.append((s.get("name"), rows))
    return sheets


def header_row(rows):
    """Index of the first row (of the first 20) with >= 3 non-empty cells, else None."""
    for i, r in enumerate(rows[:20]):
        if sum(bool(c) for c in r) >= 3:
            return i
    return None


# ---------- column detection ----------

def pick(headers, want, avoid=(), prefer=()):
    """Index of the best header containing any of `want`, none of `avoid`; `prefer` words break ties."""
    best = None
    for i, h in enumerate(headers):
        u = h.upper()
        if any(w in u for w in want) and not any(a in u for a in avoid):
            score = (sum(p in u for p in prefer), -i)
            if best is None or score > best[0]:
                best = (score, i)
    return best[1] if best else None


def detect(headers):
    """{role: column index or None} for the roles the matcher needs."""
    loc = ("LOCATION", "SITE", "PHYSICAL", "BUSINESS", "SERVICE", "PREMISE")
    mail = ("MAIL", "BILL", "OWNER", "EMAIL", "E-MAIL")
    return {
        "street_no": pick(headers, ("STREET NO", "STREET NUMBER", "ST NO", "HOUSE", "ADDR NO", "ADDRESS NUMBER", "NUMBER"),
                          avoid=mail + ("ACCOUNT", "LICENSE", "LICENCE", "PHONE", "ID", "SUITE", "UNIT", "TRANS")),
        "street_name": pick(headers, ("STREET NAME", "STREET"), avoid=mail + ("NO", "NUMBER", "ADDRESS")),
        "address": pick(headers, ("ADDRESS", "ADDR", "LOCATION"), avoid=mail + ("NO", "NUMBER", "CITY", "ZIP", "2"), prefer=loc),
        "unit": pick(headers, ("SUITE", "UNIT", "APT", "ADDRESS 2", "ADDRESS2"), avoid=mail),
        "zip": pick(headers, ("ZIP", "POSTAL"), avoid=mail, prefer=loc),
        "city": pick(headers, ("CITY",), avoid=mail),
        "name": pick(headers, ("NAME", "DBA"), avoid=("STREET", "CONTACT", "OWNER", "FIRST", "LAST"),
                     prefer=("BUSINESS", "DBA", "TRADE", "COMPANY")),
        "naics": pick(headers, ("NAICS", "CLASS", "BUSINESS TYPE", "CATEGORY", "SIC", "DESCRIPTION")),
        "date": pick(headers, ("ISSUE", "OPEN", "START", "EFFECTIVE", "ORIGINAL", "DATE"),
                     avoid=("EXPIR", "CLOS", "END", "BIRTH"), prefer=("ISSUE", "ORIGINAL", "OPEN")),
        "end_date": pick(headers, ("EXPIR", "CLOS", "END DATE", "INACTIVE")),
        "status": pick(headers, ("STATUS",)),
    }


def zip_from_text(s):
    """ZIP only where it follows a state code or comma ('..., SC 29405'), never a bare 5-digit house number."""
    m = re.search(r"(?:\b[A-Z]{2}|,)\s+(\d{5})(?:-\d{4})?\s*$", (s or "").upper())
    return m.group(1) if m else ""


def norm_city(c):
    c = re.sub(r"[^A-Z ]+", " ", (c or "").upper())
    c = " ".join(c.split())
    return re.sub(r"^(?:N|NO|NORTH) (?:CHARLESTON|CHAS|CHS)$", "NORTH CHARLESTON", c)


def split_full_address(a):
    """'123 Main St, North Charleston, SC 29405' -> '123 Main St'. Street-only values pass through."""
    a = (a or "").upper()
    if "," in a:
        a = a.split(",")[0]
    a = re.sub(r"\s+SC\s+\d{5}(?:-\d{4})?\s*$", "", a)
    return CITY_TAIL.sub("", a).strip()


def to_date(v):
    return excel_date(v) or lc.parse_date(v)


def records(headers, rows, cols):
    """Licence dicts in the shape lc.match expects."""
    out = []
    for n, r in enumerate(rows):
        g = lambda role: (r[cols[role]] if cols[role] is not None and cols[role] < len(r) else "")
        if cols["street_no"] is not None and cols["street_name"] is not None:
            raw = f"{g('street_no')} {g('street_name')}".strip()
        else:
            raw = g("address")
        if g("unit"):
            raw = f"{raw} UNIT {g('unit')}"
        street, unit = lc.norm_street(split_full_address(raw))
        z = lc.zip5(g("zip")) or zip_from_text(g("address"))
        out.append({"internal_id": str(n + 1), "name": g("name"), "address": raw, "street": street, "unit": unit,
                    "zip": z, "city": norm_city(g("city")), "naics": lc.parse_naics(g("naics")), "class": g("naics"), "date": to_date(g("date")),
                    "end": to_date(g("end_date")), "status": g("status")})
    return out


# ---------- report ----------

def profile(sheets):
    say = []
    say.append(f"Workbook: {len(sheets)} sheet(s)")
    for name, rows in sheets:
        h = header_row(rows)
        if h is None:
            say.append(f"\nSheet '{name}': {len(rows)} rows, no header row found")
            continue
        headers = rows[h]
        body = [r for r in rows[h + 1:] if any(c for c in r)]
        say.append(f"\nSheet '{name}': header on row {h + 1}, {len(body):,} non-empty data rows, {len(headers)} columns")
        cols = detect(headers)
        for i, col in enumerate(headers):
            vals = [r[i] for r in body if i < len(r) and r[i]]
            roles = [k for k, v in cols.items() if v == i]
            say.append(f"  [{i}] {col or '(blank)'!r}: filled {len(vals):,}, distinct {len(set(vals)):,}"
                       + (f"  <- {', '.join(roles)}" if roles else ""))
            if len(set(vals)) <= 60 and i not in (cols["name"], cols["address"]):
                say.append("      " + "; ".join(f"{v}: {n:,}" for v, n in collections.Counter(vals).most_common(8)))
    return say


def best_sheet(sheets):
    """(name, headers, body) of the sheet with the most data rows that has an address."""
    best = None
    for name, rows in sheets:
        h = header_row(rows)
        if h is None:
            continue
        headers, body = rows[h], [r for r in rows[h + 1:] if any(c for c in r)]
        cols = detect(headers)
        if cols["address"] is None and cols["street_name"] is None:
            continue
        if best is None or len(body) > len(best[2]):
            best = (name, headers, body, cols)
    return best


def keyed(lics, loans, cities):
    """Place key for matching. With ZIPs in the licence file: street + ZIP. Without (this delivery has no ZIP
    column): street + normalised city, the loan side using BorrowerCity. Still address-based, never name.
    Loans keep their real ZIP as zip5 for scoping. -> (lics, loans, key label)."""
    if sum(bool(l["zip"]) for l in lics) >= len(lics) / 2:
        return lics, [dict(ln, zip5=ln["zip"]) for ln in loans], "street + ZIP"
    lk = [dict(l, zip=f"CITY {l['city']}" if l["city"] else "") for l in lics]
    nk = [dict(ln, zip5=ln["zip"], zip=f"CITY {norm_city(c)}" if norm_city(c) else "") for ln, c in zip(loans, cities)]
    return lk, nk, "street + city"


def county_nchas_overlap(lics):
    """How many city licence addresses (street + city) also appear in the county list's North Charleston rows."""
    try:
        county, _ = lc.load_licenses(COUNTY)
    except (OSError, ValueError):
        return None
    ck = {(l["street"], norm_city(l["city"])) for l in county if l["street"] and "North Charleston" in l["jurisdiction"]}
    nk = {(l["street"], l["city"]) for l in lics if l["street"] and l["city"]}
    return len(nk), len(ck), len(nk & ck)


def match_table(loans, best, groups, have_bursts):
    def matched(ln, strict):
        p = best.get(ln["loan"])
        return bool(p) and (lc.tier(p) == "address_name" if strict else lc.tier(p) != "different_unit")
    names = ["all loans", "any flag", "unflagged"] + [g for g in lc.FLAG_GROUPS if g != "burst" or have_bursts]
    sel = {"all loans": lambda ln: True, "any flag": lambda ln: bool(groups.get(ln["loan"])),
           "unflagged": lambda ln: not groups.get(ln["loan"])}
    sel.update({g: (lambda g: lambda ln: g in groups.get(ln["loan"], ()))(g) for g in lc.FLAG_GROUPS})
    out = [f"  {'group':<14}{'subset':<11}{'loans':>8}{'matched':>9}{'rate':>8}{'name-supp':>11}{'rate':>8}"]
    for g in names:
        for sub, keep in (("all", lambda ln: True), ("one-person", lambda ln: ln["solo"]), ("other", lambda ln: not ln["solo"])):
            v = [ln for ln in loans if sel[g](ln) and keep(ln)]
            m, s = sum(matched(ln, False) for ln in v), sum(matched(ln, True) for ln in v)
            out.append(f"  {g:<14}{sub:<11}{len(v):>8,}{m:>9,}{lc.pct(m, len(v)):>8}{s:>11,}{lc.pct(s, len(v)):>8}")
    return out


def report(sheet, lics, loans, pairs, groups, have_bursts, overlap, key):
    name, headers, body, cols = sheet
    say = []
    c = collections.Counter
    say.append(f"\nMatching sheet '{name}': {len(lics):,} licence rows; match key: {key}")
    say.append("  columns used: " + ", ".join(f"{k}={headers[v]!r}" for k, v in cols.items() if v is not None))
    say.append(f"  usable {key}: {sum(bool(l['street'] and l['zip']) for l in lics):,}; with a unit: {sum(bool(l['unit']) for l in lics):,}")
    say.append(f"  distinct licensees (normalised name): {len({norm_name(l['name']) for l in lics if l['name']}):,}")
    say.append(f"  distinct {key}: {len({(l['street'], l['zip']) for l in lics if l['street'] and l['zip']}):,}")
    say.append("  key place: " + ", ".join(f"{k or '(blank)'}: {n:,}" for k, n in c(l["zip"] for l in lics).most_common(10)))
    lp = c(ln["zip"] for ln in loans if ln["zip"])
    say.append("  loan places (top): " + ", ".join(f"{k}: {n:,}" for k, n in lp.most_common(6)))
    say.append("  by year (date column): " + ", ".join(f"{y}: {n:,}" for y, n in sorted(c(l['date'].year if l['date'] else 'no date' for l in lics).items(), key=str)))
    if cols["end_date"] is not None:
        say.append("  by year (end/expiry column): " + ", ".join(f"{y}: {n:,}" for y, n in sorted(c(l['end'].year if l['end'] else 'no date' for l in lics).items(), key=str)))
    if cols["status"] is not None:
        say.append("  status: " + ", ".join(f"{s or '(blank)'}: {n:,}" for s, n in c(l["status"] for l in lics).most_common(8)))
    if cols["naics"] is not None:
        say.append(f"  NAICS parsed: {sum(bool(l['naics']) for l in lics):,}; 722330 (mobile food): {sum(l['naics'] == '722330' for l in lics):,}")
        say.append("  top classes: " + "; ".join(f"{s or '(blank)'}: {n:,}" for s, n in c(l["class"] for l in lics).most_common(10)))
        say.append(f"  classes mentioning food truck / mobile food / vendor: {sum(bool(re.search(r'MOBILE|TRUCK|VENDOR|PEDDL', l['class'].upper())) for l in lics):,}")
    if overlap:
        say.append(f"\nOverlap (street + city) with county list (FOIA-2026-01693) City of North Charleston rows: {overlap[0]:,} city addresses, "
                   f"{overlap[1]:,} county addresses, {overlap[2]:,} shared ({lc.pct(overlap[2], overlap[0])} of city)")

    best = lc.best_pairs(pairs)
    tiers = c(lc.tier(p) for p in pairs)
    say.append(f"\nLoan-licence pairs on {key}: {len(pairs):,} (" + ", ".join(f"{t}: {tiers[t]:,}" for t in lc.RANK) + ")")
    bt = c(lc.tier(p) for p in best.values())
    say.append(f"Loans with any pair: {len(best):,}; strongest pair per loan: " + ", ".join(f"{t}: {bt[t]:,}" for t in lc.RANK))
    shapes = lc.address_shapes(pairs)
    sh = c(shapes[p["lic"]["street"], p["lic"]["zip"]][0] for p in best.values() if lc.tier(p) != "different_unit")
    say.append("Address shape of matched loans: " + ", ".join(f"{k}: {n:,}" for k, n in sh.most_common()))

    say.append(f"\nMatch rate = loans with a unit-compatible {key} licence match; 'name-supported' also needs similar names."
               + ("" if have_bursts else "\n(burst group skipped: data/ledger.duckdb not found)"))
    for label, scope in ((f"North Charleston ZIPs {'/'.join(NCHAS_ZIPS)} loans", [ln for ln in loans if ln["zip5"] in NCHAS_ZIPS]),
                         ("loans with BorrowerCity North Charleston", [ln for ln in loans if ln["zip"] == "CITY NORTH CHARLESTON"]),
                         ("Charleston County, SC loans", [ln for ln in loans if ln["county"] == ("SC", "CHARLESTON")])):
        say.append(f"\n{label}: {len(scope):,}")
        say += match_table(scope, best, groups, have_bursts)

    for label, keep in (("all matched loans", lambda p: True), ("flagged matched loans", lambda p: bool(groups.get(p["loan"]["loan"]))),
                        ("template matched loans", lambda p: "template" in groups.get(p["loan"]["loan"], ()))):
        v = [p for p in best.values() if lc.tier(p) != "different_unit" and keep(p)]
        say.append(f"\n{label} ({len(v):,}), by strength:")
        for t in ("address_name", "address_only"):
            w = [p for p in v if lc.tier(p) == t]
            if not w:
                continue
            say.append(f"  {t} ({len(w):,})")
            for title, f in (("NAICS loan vs licence", lambda p: lc.naics_agreement(p["loan"]["naics"], p["lic"]["naics"])),
                             ("licence status", lambda p: p["lic"]["status"] or "(blank)"),
                             ("licence date vs loan approval", lambda p: lc.timing(p["lic"]["date"], p["loan"]["date"]))):
                say.append(f"    {title}: " + ", ".join(f"{k}: {n:,}" for k, n in c(map(f, w)).most_common()))
    say.append("\nCaveats: city limits only; many legitimate sole proprietors hold no city licence; address matching misses"
               "\nspelling variants and missing suffixes. Non-match is a weak signal; a match is context, not a finding.")
    return say


def write_pairs(pairs, groups, path):
    shapes = lc.address_shapes(pairs)
    cols = ["loan_number", "borrower_name", "borrower_address", "borrower_zip", "business_type", "loan_naics", "date_approved",
            "flags", "licence_row", "licence_name", "licence_address", "licence_zip", "licence_class", "licence_naics",
            "licence_date", "licence_end", "licence_status", "unit_relation", "name_similarity", "tier", "address_shape"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for p in sorted(pairs, key=lambda p: (lc.RANK[lc.tier(p)], p["loan"]["loan"])):
            ln, l = p["loan"], p["lic"]
            w.writerow([ln["loan"], ln["name"], ln["address"], ln.get("zip5", ln["zip"]), ln["btype"], ln["naics"], ln["date"],
                        ";".join(sorted(groups.get(ln["loan"], ()))), l["internal_id"], l["name"], l["address"], l["zip"],
                        l["class"], l["naics"], l["date"], l["end"], l["status"], p["unit"], round(p["sim"], 2), lc.tier(p),
                        shapes.get((l["street"], l["zip"]), ("",))[0]])


if __name__ == "__main__":
    sheets = read_xlsx(sys.argv[1] if len(sys.argv) > 1 else WORKBOOK)
    lines = ["City of North Charleston business licences (2026-FOIA-886)",
             "Screening only. Matches and flags are reasons to look, not findings.\n"] + profile(sheets)
    sheet = best_sheet(sheets)
    if sheet is None:
        lines.append("\nNo sheet with an address column: nothing to match.")
    else:
        lics = records(sheet[1], sheet[2], sheet[3])
        overlap = county_nchas_overlap(lics)
        rows = load()
        loans = [lc.prep_loan(r) for r in rows]
        lics, loans, key = keyed(lics, loans, [r["BorrowerCity"] for r in rows])
        groups, have_bursts = lc.flag_groups(rows)
        pairs = lc.match(lics, loans)
        lines += report(sheet, lics, loans, pairs, groups, have_bursts, overlap, key)
        OUT.mkdir(exist_ok=True)
        write_pairs(pairs, groups, OUT / "nchas_license_matches.csv")
        lines.append(f"\nWrote outputs/nchas_license_matches.csv ({len(pairs):,} pairs; names, gitignored)")
    print("\n".join(lines))
    OUT.mkdir(exist_ok=True)
    (OUT / "nchas_licenses_summary.txt").write_text("\n".join(lines) + "\n")
