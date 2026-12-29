"""Join PPP borrower addresses to county parcels to learn what kind of property each borrower used.

Match keys, tried in order:
  exact   normalized full street address + ZIP5
  numstr  house number + street name with suffix/directional dropped + ZIP5 (catches RD vs ROAD, N vs NORTH)
  city    house number + street name + city, when the ZIP disagrees (borrower ZIP vs the county's situs ZIP)
A borrower address that maps to parcels of more than one category takes the most common one.

Usage: python3 scripts/parcel_join.py [extract.csv]   (prints match rates and land-use mix; importable)
"""
import collections, csv, glob, re, sys
from pathlib import Path
from ppp_common import load, SOLO

ROOT = Path(__file__).resolve().parent.parent
SUFFIX = {"STREET": "ST", "ROAD": "RD", "AVENUE": "AVE", "AV": "AVE", "DRIVE": "DR", "LANE": "LN", "COURT": "CT",
          "CIRCLE": "CIR", "BOULEVARD": "BLVD", "PLACE": "PL", "PARKWAY": "PKWY", "HIGHWAY": "HWY", "TRAIL": "TRL",
          "TERRACE": "TER", "WAY": "WAY", "ALLEY": "ALY", "SQUARE": "SQ", "PIKE": "PIKE", "LOOP": "LOOP",
          "COVE": "CV", "CROSSING": "XING", "POINT": "PT", "RUN": "RUN", "PATH": "PATH", "BEND": "BND",
          "EXTENSION": "EXT", "EXPRESSWAY": "EXPY", "FREEWAY": "FWY", "RIDGE": "RDG", "HOLLOW": "HOLW"}
DIRS = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "NORTHEAST": "NE", "NORTHWEST": "NW",
        "SOUTHEAST": "SE", "SOUTHWEST": "SW"}
SUFFIX_ABBR = set(SUFFIX.values())
UNIT = r"\b(APT|APARTMENT|UNIT|STE|SUITE|BLDG|BUILDING|LOT|RM|ROOM|FL|FLOOR|SPC|SPACE|TRLR|#)\b\.?\s*[A-Z0-9-]*"


def norm_city(c):
    c = re.sub(r"[^A-Z ]", " ", (c or "").upper())
    c = re.sub(r"\bMOUNT\b", "MT", c)
    c = re.sub(r"\bNORTH\b", "N", c)
    return re.sub(r"\s+", " ", c).strip()


def strip_tail(a, city=""):
    """Drop a city/state/ZIP someone typed into the street field."""
    a = (a or "").upper()
    a = re.sub(r"[, ]+(NC|SC|NORTH CAROLINA|SOUTH CAROLINA)?[, ]*\d{5}(-\d{4})?\s*$", "", a)
    a = re.sub(r"[, ]+(NC|SC)\s*$", "", a)
    c = (city or "").upper().strip()
    if c and a.endswith(" " + c):
        a = a[: -len(c)].rstrip(" ,")
    return a


def norm_street(a):
    a = (a or "").upper()
    a = re.sub(r"#\s*\S+", " ", a)
    a = re.sub(r"[.,]", " ", a)
    a = re.sub(UNIT, " ", a)
    toks = [SUFFIX.get(t, DIRS.get(t, t)) for t in a.split()]
    return " ".join(toks)


def num_street_key(a):
    toks = norm_street(a).split()
    if not toks or not re.match(r"^\d+[A-Z]?$", toks[0]):
        return None
    rest = [t for t in toks[1:] if t not in SUFFIX_ABBR and t not in DIRS.values()]
    return (toks[0], " ".join(rest)) if rest else None


def load_parcels():
    exact, numstr, bycity = (collections.defaultdict(collections.Counter) for _ in range(3))
    for f in sorted(glob.glob(str(ROOT / "data" / "raw" / "parcels_*.csv"))):
        for r in csv.DictReader(open(f, newline="")):
            z = (r["situs_zip"] or "")[:5]
            if not r["situs_address"] or not z:
                continue
            cat = r["category"] or "other"
            exact[norm_street(r["situs_address"]), z][cat] += 1
            k = num_street_key(r["situs_address"])
            if k:
                numstr[k + (z,)][cat] += 1
                bycity[k + (norm_city(r["situs_city"]),)][cat] += 1
    return exact, numstr, bycity


def join(rows, parcels=None):
    """{LoanNumber: (category, match_type)} for loans whose borrower address matched a parcel."""
    exact, numstr, bycity = parcels or load_parcels()
    out = {}
    for r in rows:
        z = r["BorrowerZip"][:5]
        addr = strip_tail(r["BorrowerAddress"], r["BorrowerCity"])
        c = exact.get((norm_street(addr), z))
        how = "exact"
        k = num_street_key(addr)
        if not c and k:
            c, how = numstr.get(k + (z,)), "numstr"
        if not c and k:
            c, how = bycity.get(k + (norm_city(r["BorrowerCity"]),)), "city"
        if c:
            out[r["LoanNumber"]] = (c.most_common(1)[0][0], how)
    return out


if __name__ == "__main__":
    rows = [r for r in load(sys.argv[1] if len(sys.argv) > 1 else None)]
    j = join(rows)
    by_c = collections.Counter(r["ProjectCountyName"] for r in rows)
    hit = collections.Counter(r["ProjectCountyName"] for r in rows if r["LoanNumber"] in j)
    print("Match rate by county:", {c: f"{hit[c] / n:.0%} of {n:,}" for c, n in by_c.items()})
    print("Match types:", collections.Counter(h for _, h in j.values()))
