#!/usr/bin/env python3
"""Pull public parcel / land-use data for the four project counties.

Usage (from repo root):
    python3 scripts/pull_parcels.py              # all four counties
    python3 scripts/pull_parcels.py charleston   # one county
    python3 scripts/pull_parcels.py berkeley dorchester

Writes data/raw/parcels_<county>.csv (gitignored). Standard library only.

Why this exists: screen B ("several unrelated one-person max loans at one
address") only means something if we know what kind of place the address is.
Five businesses at a 300-unit apartment complex or an office tower is normal;
five at a single-family house is unusual. This file is the lookup table.

Output columns (same for every county):
    county, state, parcel_id, situs_address, situs_city, situs_zip,
    land_use_code, land_use_desc, units, category,
    units_parcel        total residential units on the whole parcel (blank if unknown)
    n_addr_points       county address points that sit on this parcel
    n_unit_addr_points  ...of which carry a unit/apt/suite/lot designator
    extra               county-specific context (building type, zoning, ...)

category is one of: single_family, multifamily, condo_townhome, mobile_home,
commercial_office, industrial, vacant, other.

Owner names are deliberately NOT requested from any service (they name
private individuals and aren't needed to classify a building).

How good the land-use signal is varies a lot by county:
  mecklenburg  assessor land-use code + description, residential units per building. Best.
  charleston   assessor property class code (SFR / townhouse / condo / apartments / ...). No units.
  berkeley     NO land-use code is published. Category is derived from the assessor's
               building counts (single-family / multifamily / mobile home / commercial).
  dorchester   NO land-use code and no building counts are published. Category is derived
               from building-footprint improvement class (RES/COM) plus address points
               (place type, apartment/suite unit designators). Weakest of the four.
"""

import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

USER_AGENT = "lowcountry-ledger/0.1 (public-records research; stdlib urllib)"
DELAY = 0.35          # seconds between requests: be polite to county servers
PAGE = 1000           # modest page size even where servers allow more
OUT_DIR = os.path.join("data", "raw")

COLUMNS = [
    "county", "state", "parcel_id", "situs_address", "situs_city", "situs_zip",
    "land_use_code", "land_use_desc", "units", "category",
    "units_parcel", "n_addr_points", "n_unit_addr_points", "extra",
]

CATEGORIES = {"single_family", "multifamily", "condo_townhome", "mobile_home",
              "commercial_office", "industrial", "vacant", "other"}

# --------------------------------------------------------------------------
# Sources
# --------------------------------------------------------------------------

MECK = "https://meckgis.mecklenburgcountync.gov/server/rest/services"
MECK_PARCELS = MECK + "/TaxParcel_camadata/FeatureServer/0"        # CAMA, 1 row per building
MECK_ADDR = MECK + "/MasterAddressPoints/FeatureServer/0"          # master address points

CHS = "https://gisccapps.charlestoncounty.org/arcgis/rest/services"
CHS_PARCELS = CHS + "/ProVal/ParcelMap/MapServer/0"                # parcel polygons joined to CAMA

BERK = "https://gis.berkeleycountysc.gov/arcgis/rest/services"
BERK_PARCELS = BERK + "/API/CAD_API/MapServer/0"                   # PARCELS_PATRIOT (CAMA summary)
BERK_ADDR = BERK + "/internet/MapServer/0"                         # address points

DOR = "https://gisportal.dorchestercounty.net/hosting/rest/services"
DOR_PARCELS = DOR + "/General_Data/Parcels_Public/FeatureServer/0"  # parcels + basic CAMA
DOR_ADDR = DOR + "/County_Basemap/MapServer/0"                      # site address points
DOR_BLDG = DOR + "/County_Basemap/MapServer/2"                      # building footprints (impclass)


# --------------------------------------------------------------------------
# HTTP / ArcGIS paging
# --------------------------------------------------------------------------

def get_json(url, params=None, tries=5):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            if isinstance(data, dict) and "error" in data:
                raise RuntimeError(f"ArcGIS error: {data['error']}")
            time.sleep(DELAY)
            return data
        except (urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as e:
            if attempt == tries - 1:
                raise
            wait = 3 * (attempt + 1)
            print(f"    retry {attempt + 1} in {wait}s: {e}", file=sys.stderr)
            time.sleep(wait)


def arcgis_rows(layer_url, fields, where="1=1", page=PAGE, label=""):
    """Yield attribute dicts from an ArcGIS layer using resultOffset paging."""
    meta = get_json(layer_url, {"f": "json"})
    oid = meta.get("objectIdField") or next(
        (f["name"] for f in meta.get("fields", []) if f["type"] == "esriFieldTypeOID"), None)
    page = min(page, meta.get("maxRecordCount") or page)
    total = get_json(layer_url + "/query", {"where": where, "returnCountOnly": "true", "f": "json"})["count"]
    print(f"  {label or layer_url}: {total:,} rows, {page}/page", file=sys.stderr)
    offset = 0
    got = 0
    while True:
        params = {
            "where": where, "outFields": ",".join(fields), "returnGeometry": "false",
            "resultOffset": offset, "resultRecordCount": page, "f": "json",
        }
        if oid:
            params["orderByFields"] = oid
        data = get_json(layer_url + "/query", params)
        feats = data.get("features", [])
        for f in feats:
            yield f["attributes"]
        got += len(feats)
        offset += len(feats)
        if offset and (offset // page) % 25 == 0:
            print(f"    {got:,}/{total:,}", file=sys.stderr)
        if not feats or (len(feats) < page and not data.get("exceededTransferLimit")):
            break
    if got != total:
        print(f"  WARNING {label}: expected {total:,}, got {got:,}", file=sys.stderr)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def clean(s):
    if s is None:
        return ""
    return re.sub(r"\s+", " ", str(s)).strip()


def zip5(z):
    m = re.match(r"\s*(\d{5})", str(z or ""))
    return m.group(1) if m else ""


def addr_key(s):
    """Loose key for matching an address string to address points: number + street, no unit."""
    s = clean(s).upper()
    s = re.split(r",| (?:APT|APARTMENT|UNIT|STE|SUITE|LOT|BLDG|#)\b", s)[0]
    return re.sub(r"[^A-Z0-9 ]", "", s).strip()


def mode(counter):
    return counter.most_common(1)[0][0] if counter else ""


def write_csv(county, rows):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"parcels_{county}.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            assert r["category"] in CATEGORIES, r["category"]
            w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in COLUMNS})
    cats = Counter(r["category"] for r in rows)
    print(f"wrote {path}: {len(rows):,} rows", file=sys.stderr)
    for c, n in cats.most_common():
        print(f"    {c:18s} {n:>8,}", file=sys.stderr)
    return path


# --------------------------------------------------------------------------
# Crosswalks: county code -> common category
# --------------------------------------------------------------------------

# Charleston County ProVal CLASS_CODE ("101 - RESID-SFR"): keyed on the 3-digit code.
CHARLESTON_CLASS = {
    "101": "single_family",      # RESID-SFR
    "110": "mobile_home",        # RESID-MBH (mobile home on its own lot)
    "120": "condo_townhome",     # RESID-TWH (townhouse)
    "121": "other",              # GROUP-LIV (group living / assisted living / dorms)
    "130": "multifamily",        # RESID-DUP/TRI (duplex / triplex)
    "140": "mobile_home",        # MH-PARKS (mobile home park)
    "160": "condo_townhome",     # RESID-CNU (residential condo unit)
    "165": "other",              # CONDO COMMON
    "167": "other",              # CONDO COMMON COMM
    "170": "condo_townhome",     # RESID-ROW (downtown rowhouses: attached single-family)
    "195": "other",              # COMM-APP-RES (residence appraised by commercial dept; ambiguous)
    "200": "multifamily",        # SPCLTY-APT (apartment complexes)
    "210": "multifamily",        # SPCLTY-SMA (specialty: small apartments / small multifamily; inferred)
    "220": "single_family",      # SPCLTY-TAMSBERG (specialty-appraised small-lot residential; inferred, verify)
    "225": "condo_townhome",     # SPCLTY-CNU-TMSBRG (condo units in same program)
    "250": "commercial_office",  # SPCLTY-COMMCONDO (commercial / office condo)
    "300": "other",              # BUILDNG-ONLY (building on leased land)
    "304": "industrial",         # MFG/INDUST
    "411": "other",              # RAILRD/TRAIN
    "451": "other",              # ROAD-ROW
    "460": "commercial_office",  # AUTO-PARKING
    "471": "other",              # TELEPH-COMM
    "481": "other",              # PUBLIC-UTIL
    "500": "commercial_office",  # General Commercial (NB: may include some apartment buildings)
    "530": "commercial_office",  # SPCLTY-RTL (retail)
    "580": "commercial_office",  # SPCLTY-RST (restaurant)
    "624": "other",              # CEMETERIES
    "630": "industrial",         # SPCLTY-WHS (warehouse)
    "650": "commercial_office",  # SPCLTY-OFC (office)
    "671": "other",              # GOVT-BLDG
    "681": "other",              # SCHOOLS
    "691": "other",              # RELIGIOUS
    "700": "commercial_office",  # SPCLTY-HTL (hotel)
    "711": "other",              # MUSEUM-CULT
    "730": "other",              # Golf Course
    "742": "other",              # HOA-PROP
    "750": "other",              # SPCLTY-REC
    "800": "other",              # AGRICULTURAL
    "900": "vacant",             # RES-DEV-ACRS (residential development acreage)
    "905": "vacant",             # VAC-RES-LOT
    "910": "vacant",             # COM-DEV-ACRS
    "952": "vacant",             # VAC-COMM-LOT
    "990": "vacant",             # UNDEVELOPABLE
    "999": "other",              # Not Currently Classified
}

# Mecklenburg: the numeric lusecode is not 1:1 with the description (one code
# carries several descriptions), so we map on the DESCRIPTION. Ordered rules,
# first match wins. Descriptions seen 2026-10 are all covered; anything new
# falls through to "other" and is reported at the end of the run.
MECK_RULES = [
    (r"COMMON AREA|- COMMON$|^COS NO AV", "other"),
    (r"WAREHOUSE CONDO", "industrial"),
    (r"(OFFICE|COMMERCIAL|MEDICAL) CONDO", "commercial_office"),
    (r"MOBILE HOME", "mobile_home"),
    (r"MULTI FAMIL|MUNICIPAL HOUSING AUTHORITY|APARTMENT", "multifamily"),
    (r"CONDO|TOWN ?HOUSE|PATIO HOME", "condo_townhome"),
    (r"SINGLE FAMILY|HOMESITE|RESIDENTIAL AFFORDABLE|HABITAT FOR HUMANITY|^R101$", "single_family"),
    (r"INDUSTRIAL|WAREHOUS|MANUFACTUR|TRUCK TERMINAL|LABORATORY|PETROLEUM|MINING|BREWERY|"
     r"PACKING|RECYCLING|DISPOSAL|LANDFIL|LUMBER YARD", "industrial"),
    (r"OFFICE|COMMERCIAL|RESTAURANT|FAST FOOD|BANK|HOTEL|MOTEL|SHOPPING|STORE|SUPERMARKET|"
     r"AUTO SALES|CAR WASH|SERVICE GARAGE|SERVICE STATION|CONVEN|CONVIEN|DAY CARE|LOUNGE|"
     r"BOWLING|MINI WAREHOUSE|FUNERAL|PARKING", "commercial_office"),
    (r"WASTELAND|FLOOD|WETLAND|UNSUITABLE|BUFFER STRIP|SUBMERGED|WELL LOT|WATER RETENTION", "vacant"),
]
MECK_RULES = [(re.compile(p), c) for p, c in MECK_RULES]


def meck_category(desc):
    d = clean(desc).upper()
    if not d:
        return None
    for rx, cat in MECK_RULES:
        if rx.search(d):
            return cat
    return "other"


# --------------------------------------------------------------------------
# Mecklenburg
# --------------------------------------------------------------------------

def pull_mecklenburg():
    # 1. Address points -> situs ZIP (the CAMA layer's zipcode/city are the OWNER's
    #    mailing address, not the property's), and address counts per parcel.
    zip_by_addr = {}
    zips_by_parcel = defaultdict(Counter)
    n_addr = Counter()
    n_unit = Counter()
    for a in arcgis_rows(MECK_ADDR, ["num_parent_parcel", "address", "txt_addr_unit", "cde_zip1", "nme_po_city"],
                         where="cde_status='A'", label="mecklenburg address points"):
        p = clean(a.get("num_parent_parcel"))
        z = zip5(a.get("cde_zip1"))
        if not p:
            continue
        n_addr[p] += 1
        if clean(a.get("txt_addr_unit")):
            n_unit[p] += 1
        if z:
            zips_by_parcel[p][z] += 1
            unit = clean(a.get("txt_addr_unit"))
            street = clean(a.get("address"))
            if unit and street.endswith(" " + unit):
                street = street[: -len(unit) - 1]
            zip_by_addr.setdefault((p, addr_key(street)), z)

    # 2. CAMA parcels (one row per building; multi-building parcels repeat).
    fields = ["parcelid", "pid", "address", "streetnumber", "streetname", "loccity",
              "lusecode", "landuse_description", "resunits", "comunits", "bldgtype",
              "vacorimprov", "condo_town_flag"]
    raw = list(arcgis_rows(MECK_PARCELS, fields, label="mecklenburg CAMA parcels"))

    units_by_parcel = Counter()
    for r in raw:
        units_by_parcel[clean(r["parcelid"])] += int(r.get("resunits") or 0)

    rows, unmapped = [], Counter()
    for r in raw:
        pid = clean(r["parcelid"])
        parent = clean(r.get("pid"))
        city = clean(r.get("loccity"))
        # address looks like "228 WESTINGHOUSE BV, 104 CHARLOTTE NC" -> drop trailing city/state
        addr = clean(r.get("address"))
        addr = re.sub(r"\s+NC$", "", addr)
        if city and addr.endswith(" " + city):
            addr = addr[: -len(city) - 1]
        if not addr:   # ~15% of rows (many condos/townhomes) have no combined address string
            addr = " ".join(x for x in [clean(r.get("streetnumber")), clean(r.get("streetname"))] if x)
        key = addr_key(addr)
        z = (zip_by_addr.get((pid, key)) or zip_by_addr.get((parent, key))
             or mode(zips_by_parcel.get(pid, Counter())) or mode(zips_by_parcel.get(parent, Counter())))

        desc = clean(r.get("landuse_description"))
        bldg = clean(r.get("bldgtype"))
        cat = meck_category(desc) or meck_category(bldg) or "other"
        if cat == "other" and desc:
            unmapped[desc] += 1
        resu = r.get("resunits")
        comu = r.get("comunits")
        # A parcel the assessor marks vacant with no units is vacant, whatever it's zoned/used for.
        if (clean(r.get("vacorimprov")) == "VAC" and not resu and not comu
                and cat in ("single_family", "multifamily", "condo_townhome", "mobile_home",
                            "commercial_office", "industrial")):
            cat = "vacant"
        rows.append({
            "county": "Mecklenburg", "state": "NC", "parcel_id": pid,
            "situs_address": addr, "situs_city": city, "situs_zip": z,
            "land_use_code": clean(r.get("lusecode")), "land_use_desc": desc,
            "units": "" if resu is None else int(resu), "category": cat,
            "units_parcel": units_by_parcel[pid],
            "n_addr_points": n_addr.get(pid, 0) or n_addr.get(parent, 0),
            "n_unit_addr_points": n_unit.get(pid, 0) or n_unit.get(parent, 0),
            "extra": "; ".join(x for x in [
                f"bldgtype={bldg}" if bldg else "",
                f"comunits={int(comu)}" if comu else "",
                f"parent_pid={parent}" if parent and parent != pid else "",
            ] if x),
        })
    if unmapped:
        print("  mecklenburg descriptions mapped to 'other' (check):", file=sys.stderr)
        for d, n in unmapped.most_common(15):
            print(f"    {n:>6,}  {d}", file=sys.stderr)
    return write_csv("mecklenburg", rows)


# --------------------------------------------------------------------------
# Charleston
# --------------------------------------------------------------------------

CHS_CITY_ALIAS = {"MT PLEASANT": "MOUNT PLEASANT", "N CHARLESTON": "NORTH CHARLESTON",
                  "CITY OF CHARLESTON": "CHARLESTON", "RAVENAL": "RAVENEL"}


def pull_charleston():
    P, C = "SDE.P_POLY_PARCEL.", "SDE.CAMA."
    fields = [P + "PID", C + "CLASS_CODE", C + "PROP_ST_NO", C + "PROP_ST_NAME", C + "PROP_TYPE",
              C + "PROP_CITY", C + "PROP_ZIP", C + "LEGAL_RESIDENCE"]
    rows = []
    seen = set()
    for r in arcgis_rows(CHS_PARCELS, fields, label="charleston parcels+CAMA"):
        pid = clean(r.get(P + "PID"))
        cc = clean(r.get(C + "CLASS_CODE"))
        m = re.match(r"(\d+)\s*-\s*(.*)", cc)
        code, desc = (m.group(1), clean(m.group(2))) if m else ("", cc)
        no = clean(r.get(C + "PROP_ST_NO"))
        street = " ".join(x for x in [clean(r.get(C + "PROP_ST_NAME")), clean(r.get(C + "PROP_TYPE"))] if x)
        addr = f"{no} {street}".strip() if no not in ("", "0") else street
        city = clean(r.get(C + "PROP_CITY")).strip(" ,.")
        if (pid, addr) in seen:       # a handful of multi-polygon parcels repeat
            continue
        seen.add((pid, addr))
        rows.append({
            "county": "Charleston", "state": "SC", "parcel_id": pid,
            "situs_address": addr, "situs_city": CHS_CITY_ALIAS.get(city, city),
            "situs_zip": zip5(r.get(C + "PROP_ZIP")),
            "land_use_code": code, "land_use_desc": desc,
            "units": "", "category": CHARLESTON_CLASS.get(code, "other"),
            "units_parcel": "", "n_addr_points": "", "n_unit_addr_points": "",
            "extra": f"legal_residence={clean(r.get(C + 'LEGAL_RESIDENCE'))}",
        })
    return write_csv("charleston", rows)


# --------------------------------------------------------------------------
# Berkeley
# --------------------------------------------------------------------------

RES_UNIT_RX = re.compile(r"\b(APT|APARTMENT|UNIT)\b|#")
COM_UNIT_RX = re.compile(r"\b(STE|SUITE|OFC|OFFICE)\b")
LOT_UNIT_RX = re.compile(r"\b(LOT|MH|MOBILEHOME|TRLR|TRAILER)\b")


def berkeley_category(sf, mf, mh, com, n_apt_addr):
    res = sf + mf
    if mf > 0 and (com == 0 or mf >= 4):
        return "multifamily"         # apartment complexes often also carry a clubhouse/office bldg
    if com > 0 and res + mh == 0:
        # Large apartment complexes are usually appraised as commercial property in SC.
        # 10+ APT/UNIT address points on the parcel is the tell.
        if n_apt_addr >= 10:
            return "multifamily"
        return "commercial_office"   # NB: includes industrial and smaller commercially appraised apartments
    if com > 0:
        return "other"               # mixed residential + commercial buildings
    if sf > 0:
        return "single_family"       # NB: condos / townhomes also land here
    if mh > 0:
        return "mobile_home"
    return "vacant"                  # no buildings on the assessor record


def pull_berkeley():
    zip_by_addr, city_by_addr = {}, {}
    zips_by_parcel = defaultdict(Counter)
    cities_by_parcel = defaultdict(Counter)
    n_addr, n_unit, n_apt = Counter(), Counter(), Counter()
    for a in arcgis_rows(BERK_ADDR, ["TMS_GIS", "ADDRESS", "CITY", "ZIP"], label="berkeley address points"):
        p = clean(a.get("TMS_GIS")).replace("-", "")
        if not p:
            continue
        addr = clean(a.get("ADDRESS")).upper()
        n_addr[p] += 1
        if RES_UNIT_RX.search(addr) or COM_UNIT_RX.search(addr) or LOT_UNIT_RX.search(addr):
            n_unit[p] += 1
        if RES_UNIT_RX.search(addr):
            n_apt[p] += 1
        z, c = zip5(a.get("ZIP")), clean(a.get("CITY"))
        if z:
            zips_by_parcel[p][z] += 1
            zip_by_addr.setdefault((p, addr_key(addr)), z)
        if c:
            cities_by_parcel[p][c] += 1
            city_by_addr.setdefault((p, addr_key(addr)), c)

    fields = ["O_TMS", "GIS_Address", "UseType", "SingleFamilyResCount", "MultiFamilyResCount",
              "MHCount", "MLDCount", "CommBuildingCount", "ResBuildingSQFT", "CommBuildingSQFT",
              "NeighborhoodFullDescription"]
    rows = []
    for r in arcgis_rows(BERK_PARCELS, fields, label="berkeley parcels (PARCELS_PATRIOT)"):
        pid = clean(r.get("O_TMS")).replace("-", "")
        addr = clean(r.get("GIS_Address"))
        key = addr_key(addr)
        sf = int(r.get("SingleFamilyResCount") or 0)
        mf = int(r.get("MultiFamilyResCount") or 0)
        mh = int(r.get("MHCount") or 0)
        mld = int(r.get("MLDCount") or 0)
        com = int(r.get("CommBuildingCount") or 0)
        use = clean(r.get("UseType"))
        cat = berkeley_category(sf, mf, mh, com, n_apt.get(pid, 0))
        units = sf + mf + mh
        rows.append({
            "county": "Berkeley", "state": "SC", "parcel_id": pid,
            "situs_address": addr,
            "situs_city": city_by_addr.get((pid, key)) or mode(cities_by_parcel.get(pid, Counter())),
            "situs_zip": zip_by_addr.get((pid, key)) or mode(zips_by_parcel.get(pid, Counter())),
            # No published land-use code: land_use_code is a synthetic code built from the
            # assessor's building counts; land_use_desc spells it out.
            "land_use_code": f"SF{sf}-MF{mf}-MH{mh}-C{com}",
            "land_use_desc": f"single-family={sf} multifamily={mf} mobile-home={mh} commercial-bldgs={com}"
                             + (f" MLD={mld}" if mld else ""),
            "units": units if (sf or mf or mh) else "",
            "category": cat,
            "units_parcel": units if (sf or mf or mh) else "",
            "n_addr_points": n_addr.get(pid, 0),
            "n_unit_addr_points": n_unit.get(pid, 0),
            "extra": "; ".join(x for x in [
                f"apt_unit_addrs={n_apt[pid]}" if n_apt.get(pid) else "",
                f"tax_class={use}" if use else "",   # QR = 4% owner-occupied legal residence, OT = 6% other, AQ/AC = ag
                f"res_sqft={int(r['ResBuildingSQFT'])}" if r.get("ResBuildingSQFT") else "",
                f"comm_sqft={int(r['CommBuildingSQFT'])}" if r.get("CommBuildingSQFT") else "",
            ] if x),
        })
    return write_csv("berkeley", rows)


# --------------------------------------------------------------------------
# Dorchester
# --------------------------------------------------------------------------

DOR_PLACE_CATEGORY = {
    "MULTI FAMILY RESIDENTIAL": "multifamily",
    "SINGLE FAMILY MANUFACTURED RES": "mobile_home",
    "INDUSTRIAL": "industrial", "WAREHOUSE": "industrial",
    "BUSINESS": "commercial_office", "OFFICE": "commercial_office", "HOTEL": "commercial_office",
    "RESTAURANT": "commercial_office", "STORE": "commercial_office", "BANK": "commercial_office",
}


DOR_RES_ZONING = re.compile(r"^(R-|GR-|SFR|AR|RR|SR|N-R|PUD|PDD|PD|TN)")


def dorchester_category(imp, places, n_addr, n_res_unit, n_com_unit, n_lot_unit, zoning):
    """Return (category, basis). imp: Counter of footprint impclass; places: Counter of PLACE_TYPE.

    basis records which evidence decided the category, so weak inferences can be filtered out.
    """
    top_place = mode(places)
    # Non-default address place types are deliberate edits by the addressing office -> trust first.
    if top_place in DOR_PLACE_CATEGORY:
        return DOR_PLACE_CATEGORY[top_place], "place_type"
    if n_res_unit >= 3:
        return "multifamily", "apt_unit_addresses"     # 3+ APT/UNIT addresses on one parcel
    if n_lot_unit >= 3:
        return "mobile_home", "lot_unit_addresses"     # mobile home park lots
    res, com = imp.get("RES", 0), imp.get("COM", 0)
    if com and not res:
        return "commercial_office", "footprint"        # NB: SC often appraises apartment complexes as commercial
    if res and not com:
        return ("single_family" if n_res_unit < 2 else "multifamily"), "footprint"
    if res and com:
        return "other", "footprint_mixed"
    if imp.get("AG") or imp.get("EX") or imp.get("OTHER"):
        return "other", "footprint"
    if n_addr == 0:
        return ("vacant", "no_building_no_address") if not imp else ("other", "unclassified_footprint")
    # Addressed parcel with no classified footprint (footprints lag new subdivisions; mobile
    # homes are often unclassified). PLACE_TYPE defaults to SINGLE FAMILY RESIDENTIAL, so it
    # carries little information on its own: only call it a house when zoning agrees.
    zbase = zoning.split("_")[0] if zoning else ""
    if top_place == "SINGLE FAMILY RESIDENTIAL" and n_addr <= 2 and n_res_unit == 0 and DOR_RES_ZONING.match(zbase):
        return "single_family", "address+zoning (weak)"
    return "other", "address_only"


def pull_dorchester():
    # 1. Address points: situs ZIP/city, place type, unit designators, and an
    #    address -> parcel map used to attach footprints (see 2).
    places = defaultdict(Counter)
    zips, cities = defaultdict(Counter), defaultdict(Counter)
    zip_by_addr, city_by_addr, parcel_by_full_addr = {}, {}, {}
    n_addr, n_res, n_com, n_lot = Counter(), Counter(), Counter(), Counter()
    for a in arcgis_rows(DOR_ADDR, ["PARCELID", "COMPLETE_ADD", "UNIT_TYPE", "FULL_UNIT", "POST_COMM",
                                    "ZIP_CODE", "PLACE_TYPE", "STATUS"],
                         where="STATUS='Active'", label="dorchester address points"):
        p = clean(a.get("PARCELID"))
        if not p:
            continue
        n_addr[p] += 1
        ut = clean(a.get("UNIT_TYPE")).upper()
        unit = clean(a.get("FULL_UNIT")).upper()
        if ut in ("APT", "APARTMENT", "UNIT") or (not ut and RES_UNIT_RX.search(unit)):
            n_res[p] += 1
        elif ut in ("STE", "SUITE", "OFC", "OFFICE", "COM", "BLDG", "BUILDING"):
            n_com[p] += 1
        elif ut in ("LOT", "MH", "MOBILEHOME"):
            n_lot[p] += 1
        pt = clean(a.get("PLACE_TYPE")).upper()
        if pt:
            places[p][pt] += 1
        full = clean(a.get("COMPLETE_ADD")).upper()
        if full:
            parcel_by_full_addr.setdefault(full, p)
        key = addr_key(full)
        z, c = zip5(a.get("ZIP_CODE")), clean(a.get("POST_COMM"))
        if z:
            zips[p][z] += 1
            zip_by_addr.setdefault((p, key), z)
        if c:
            cities[p][c] += 1
            city_by_addr.setdefault((p, key), c)

    # 2. Building footprints -> impclass (RES/COM/AG/EX/OTHER) per parcel. A footprint's own
    #    full_tms is often the stale PARENT tract of a newer subdivision (one tract carries 300+
    #    houses), so we prefer the parcel of the footprint's joined address point and fall back
    #    to full_tms. Footprints repeat once per address, so count distinct outlines.
    imp_by_parcel = defaultdict(Counter)
    seen_fp = set()
    for b in arcgis_rows(DOR_BLDG, ["full_tms", "impclass", "outline_id", "OBJECTID", "COMPLETE_ADD"],
                         label="dorchester footprints"):
        p = parcel_by_full_addr.get(clean(b.get("COMPLETE_ADD")).upper()) or clean(b.get("full_tms"))
        if not p:
            continue
        fp = b.get("outline_id") or b.get("OBJECTID")
        if (p, fp) in seen_fp:
            continue
        seen_fp.add((p, fp))
        imp_by_parcel[p][clean(b.get("impclass")) or "NULL"] += 1

    rows, seen = [], set()
    for r in arcgis_rows(DOR_PARCELS, ["FULL_TMS", "PROPERTY_LOCATION", "ZONINGCODE"], label="dorchester parcels"):
        p = clean(r.get("FULL_TMS"))
        addr = clean(r.get("PROPERTY_LOCATION"))
        if (p, addr) in seen:            # e.g. 216 placeholder polygons all numbered 999-00-00-001
            continue
        seen.add((p, addr))
        key = addr_key(addr)
        zoning = clean(r.get("ZONINGCODE"))
        imp = imp_by_parcel.get(p, Counter())
        pl = places.get(p, Counter())
        cat, basis = dorchester_category(imp, pl, n_addr[p], n_res[p], n_com[p], n_lot[p], zoning)
        rows.append({
            "county": "Dorchester", "state": "SC", "parcel_id": p,
            "situs_address": addr,
            "situs_city": city_by_addr.get((p, key)) or mode(cities.get(p, Counter())),
            "situs_zip": zip_by_addr.get((p, key)) or mode(zips.get(p, Counter())),
            # No published land-use code: land_use_code = building-footprint improvement
            # classes on the parcel with counts (e.g. RES1, COM2+NULL1);
            # land_use_desc = most common address-point place type.
            "land_use_code": "+".join(f"{k}{v}" for k, v in sorted(imp.items())),
            "land_use_desc": mode(pl),
            "units": "", "category": cat, "units_parcel": "",
            "n_addr_points": n_addr[p], "n_unit_addr_points": n_res[p] + n_com[p] + n_lot[p],
            "extra": "; ".join(x for x in [
                f"basis={basis}",
                f"zoning={zoning}" if zoning else "",
                f"apt_units={n_res[p]}" if n_res[p] else "",
                f"suites={n_com[p]}" if n_com[p] else "",
                f"lots={n_lot[p]}" if n_lot[p] else "",
            ] if x),
        })
    return write_csv("dorchester", rows)


# --------------------------------------------------------------------------

PULLERS = {
    "mecklenburg": pull_mecklenburg,
    "charleston": pull_charleston,
    "berkeley": pull_berkeley,
    "dorchester": pull_dorchester,
}


def main(argv):
    names = [a.lower() for a in argv[1:]] or list(PULLERS)
    bad = [n for n in names if n not in PULLERS]
    if bad:
        sys.exit(f"unknown county {bad}; choose from {list(PULLERS)}")
    for n in names:
        print(f"== {n}", file=sys.stderr)
        t0 = time.time()
        PULLERS[n]()
        print(f"   {n} done in {time.time() - t0:,.0f}s", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
