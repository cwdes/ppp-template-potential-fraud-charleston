#!/usr/bin/env python3
"""Look up business-entity formation dates (and status / registered agent) for PPP borrowers.

Why: PPP required the business to be in operation on 2020-02-15. An LLC or corporation
whose formation date is after that is a hard eligibility red flag (still a flag, not a
finding: a foreign registration date, a re-formed entity, or a conversion from a sole
proprietorship can all explain it).

Neither state SOS allows scripted lookups (NC: "automated or scripted searches ... are not
permitted" + Cloudflare; SC: reCAPTCHA on every scripted search), so this script talks only
to sources whose terms allow API use:

  gleif          GLEIF LEI API. Free, no key, CC0. Gives legal name, jurisdiction, SOS id
                 ("registeredAs"), entity status, and sometimes creationDate. No registered
                 agent. Coverage is tiny for small businesses (~4.6k NC, ~2k SC entities
                 have LEIs), so expect few hits except among large borrowers.
  opencorporates OpenCorporates API v0.4. Needs a key in OPENCORPORATES_API_TOKEN (free
                 "share-alike" keys for public-benefit users: journalists, NGOs, academics;
                 apply via opencorporates.com). Gives incorporation_date, status, company
                 number, registered address and, where the registry publishes it, agent
                 name/address. Data is ODbL: attribute "from OpenCorporates", and any
                 published derived database must be shared under ODbL.

The real at-scale answer is the state bulk files (NC master file subscription, SC corporations
bulk data, or a public-records extract); see docs/records-request-sos-formation-dates.md.
Once those exist, match locally instead of calling an API 25,000 times.

Usage (from repo root):
  python3 scripts/pull_formation_dates.py --make-sample 20 --seed 7          # random sample
  python3 scripts/pull_formation_dates.py --make-sample 20 --largest         # top-20 by loan
  python3 scripts/pull_formation_dates.py outputs/formation_sample.csv --backend gleif
  OPENCORPORATES_API_TOKEN=... python3 scripts/pull_formation_dates.py IN.csv --backend opencorporates

Input CSV needs columns `name` and `state` (NC/SC); `zip` and `address` are optional and
used only to break ties between same-named entities. Output goes to outputs/ (gitignored)
because it contains business names tied to individual loans. Cache: data/raw/sos_cache/.

Matching rule: an entity counts as matched only when its normalized name equals the
borrower's normalized name. "exact" = same base name and same suffix class (LLC vs INC);
"base" = same base name, different/missing suffix (weaker; check by hand); "prefix" =
SBA-truncated name (40/60 chars) that is a prefix of the registry name (weakest). Several
same-named candidates are broken by ZIP; otherwise the row is marked "ambiguous".
"""
import argparse, csv, hashlib, json, os, random, re, sys, time
import urllib.error, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PPP = ROOT / "data" / "raw" / "ppp_local_240930.csv"
CACHE = ROOT / "data" / "raw" / "sos_cache"
OUT = ROOT / "outputs"
UA = "lowcountry-ledger/0.1 (public-interest PPP research; python-urllib)"
CUTOFF = "2020-02-15"
ENTITY_TYPES = {"Limited  Liability Company(LLC)", "Corporation",
                "Subchapter S Corporation", "Limited Liability Partnership"}

# ---------------------------------------------------------------- name normalization
SUFFIXES = [  # (regex, class) longest first
    (r"LIMITED LIABILITY COMPANY", "LLC"), (r"L L C", "LLC"), (r"LLC", "LLC"),
    (r"PROFESSIONAL LIMITED LIABILITY COMPANY", "PLLC"), (r"P L L C", "PLLC"), (r"PLLC", "PLLC"),
    (r"LIMITED LIABILITY PARTNERSHIP", "LLP"), (r"L L P", "LLP"), (r"LLP", "LLP"),
    (r"LIMITED PARTNERSHIP", "LP"), (r"L P", "LP"), (r"LP", "LP"),
    (r"INCORPORATED", "INC"), (r"INC", "INC"), (r"CORPORATION", "INC"), (r"CORP", "INC"),
    (r"PROFESSIONAL ASSOCIATION", "PA"), (r"P A", "PA"), (r"PA", "PA"), (r"P C", "PC"), (r"PC", "PC"),
    (r"COMPANY", "CO"), (r"CO", "CO"), (r"LIMITED", "LTD"), (r"LTD", "LTD"),
]
SUFFIX_RE = [(re.compile(rf"(?:\s|^)({s})$"), c) for s, c in
             sorted(SUFFIXES, key=lambda x: -len(x[0]))]


def norm(name):
    """Return (base, suffix_class). 'Acme Roofing, L.L.C.' -> ('ACME ROOFING', 'LLC')."""
    n = name.upper().replace("&", " AND ")
    n = re.sub(r"[.']", "", n)                 # L.L.C. -> LLC, O'NEIL -> ONEIL
    n = re.sub(r"[^A-Z0-9 ]", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    n = re.sub(r"^THE ", "", n)
    suffix = ""
    for _ in range(2):                        # handle "... CO INC", "... COMPANY LLC"
        for rx, cls in SUFFIX_RE:
            m = rx.search(n)
            if m:
                suffix = suffix or cls
                n = n[:m.start()].strip()
                break
    return n, suffix


def zip5(z):
    return re.sub(r"\D", "", z or "")[:5]


# ---------------------------------------------------------------- polite cached HTTP
class Fetcher:
    def __init__(self, backend, min_interval, max_calls):
        self.dir = CACHE / backend
        self.dir.mkdir(parents=True, exist_ok=True)
        self.min_interval, self.max_calls = min_interval, max_calls
        self.calls, self.last = 0, 0.0

    def get_json(self, url, secret_params=None):
        """GET url (+secret params that are not part of the cache key). Cached forever."""
        key = hashlib.sha1(url.encode()).hexdigest()
        path = self.dir / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text())["body"]
        if self.max_calls is not None and self.calls >= self.max_calls:
            raise SystemExit(f"stopping: hit --max-calls {self.max_calls}")
        full = url
        if secret_params:
            full += ("&" if "?" in url else "?") + urllib.parse.urlencode(secret_params)
        for attempt in range(4):
            wait = self.min_interval - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            self.calls += 1
            req = urllib.request.Request(full, headers={"User-Agent": UA, "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    body = None
                    break
                if e.code in (401, 403):
                    raise SystemExit(f"HTTP {e.code} from {url.split('?')[0]}: not authorized. "
                                     "Not retrying (check API key / terms).")
                if e.code == 429 or e.code >= 500:
                    delay = int(e.headers.get("Retry-After") or 0) or 30 * (attempt + 1)
                    print(f"  HTTP {e.code}; backing off {delay}s", file=sys.stderr)
                    time.sleep(delay)
                    continue
                raise
            except urllib.error.URLError as e:
                print(f"  network error {e}; retrying", file=sys.stderr)
                time.sleep(10 * (attempt + 1))
        else:
            raise SystemExit(f"giving up on {url}")
        path.write_text(json.dumps({"url": url, "fetched": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                    "body": body}))
        return body


# ---------------------------------------------------------------- backends
# Each backend: candidates(name, state) -> list of dicts with the OUTPUT_FIELDS below.
OUTPUT_FIELDS = ["matched_name", "entity_id", "jurisdiction", "entity_type", "formation_date",
                 "status", "agent_name", "agent_address", "registered_address", "zip", "source_url"]


class Gleif:
    BASE = "https://api.gleif.org/api/v1/lei-records"
    interval = 1.2  # GLEIF documents a 60 req/min limit; stay under it

    def __init__(self, fetch):
        self.f = fetch

    def candidates(self, name, state):
        # Query on the base name: GLEIF full-text ORs tokens, so "INC"/"LLC" swamp the results.
        q = urllib.parse.urlencode({"filter[fulltext]": norm(name)[0] or name,
                                    "filter[entity.legalAddress.country]": "US",
                                    "page[size]": 50}, safe="[]")
        body = self.f.get_json(f"{self.BASE}?{q}") or {"data": []}
        out = []
        for r in body.get("data", []):
            a = r["attributes"]; e = a["entity"]
            la, hq = e["legalAddress"], e["headquartersAddress"]
            in_state = f"US-{state}" in (e.get("jurisdiction"), la.get("region"), hq.get("region"))
            if not in_state:
                continue
            addr = ", ".join(x for x in [*la.get("addressLines", []), la.get("city"),
                                         la.get("region"), la.get("postalCode")] if x)
            out.append({
                "matched_name": e["legalName"]["name"], "entity_id": e.get("registeredAs") or "",
                "jurisdiction": e.get("jurisdiction") or "", "entity_type": (e.get("legalForm") or {}).get("id") or "",
                "formation_date": (e.get("creationDate") or "")[:10], "status": e.get("status") or "",
                "agent_name": "", "agent_address": "", "registered_address": addr,
                "zip": zip5(la.get("postalCode")), "source_url": f"https://search.gleif.org/#/record/{a['lei']}",
            })
        return out


class OpenCorporates:
    BASE = "https://api.opencorporates.com/v0.4"
    interval = 2.0

    def __init__(self, fetch):
        self.f = fetch
        tok = os.environ.get("OPENCORPORATES_API_TOKEN")
        if not tok:
            raise SystemExit("OPENCORPORATES_API_TOKEN is not set. OpenCorporates' API requires a key; "
                             "apply for free public-benefit access at opencorporates.com (Contact -> "
                             "public benefit / journalism). Not falling back to scraping the website.")
        self.secret = {"api_token": tok}

    def candidates(self, name, state):
        q = urllib.parse.urlencode({"q": name, "jurisdiction_code": f"us_{state.lower()}", "per_page": 30})
        body = self.f.get_json(f"{self.BASE}/companies/search?{q}", self.secret) or {}
        out = []
        for c in (body.get("results") or {}).get("companies", []):
            c = c["company"]
            ra = c.get("registered_address") or {}
            out.append({
                "matched_name": c.get("name") or "", "entity_id": c.get("company_number") or "",
                "jurisdiction": c.get("jurisdiction_code") or "", "entity_type": c.get("company_type") or "",
                "formation_date": c.get("incorporation_date") or "", "status": c.get("current_status") or "",
                "agent_name": "", "agent_address": "",
                "registered_address": c.get("registered_address_in_full") or "",
                "zip": zip5(ra.get("postal_code")), "source_url": c.get("opencorporates_url") or "",
            })
        return out

    def enrich(self, cand):
        """Company detail call: adds registered agent where the registry publishes it."""
        jur, num = cand["jurisdiction"], cand["entity_id"]
        if not (jur and num):
            return cand
        body = self.f.get_json(f"{self.BASE}/companies/{jur}/{urllib.parse.quote(num)}", self.secret) or {}
        c = (body.get("results") or {}).get("company") or {}
        cand["agent_name"] = c.get("agent_name") or ""
        cand["agent_address"] = c.get("agent_address") or ""
        return cand


BACKENDS = {"gleif": Gleif, "opencorporates": OpenCorporates}


# ---------------------------------------------------------------- matching
def pick(name, zip_, cands):
    base, suf = norm(name)
    # SBA truncated some BorrowerNames at 40 or 60 characters (visible as spikes in the
    # length distribution); for those, accept a registry name that starts with ours.
    truncated = len(name.strip()) in (40, 60)
    hits = []
    for c in cands:
        cb, cs = norm(c["matched_name"])
        if not base:
            continue
        if cb == base:
            hits.append(("exact" if cs == suf else "base", c))
        elif truncated and len(base) >= 20 and cb.startswith(base):
            hits.append(("prefix", c))
    if not hits:
        return "none", None, 0
    exact = [h for h in hits if h[0] == "exact"] or hits
    if len(exact) > 1 and zip_:
        by_zip = [h for h in exact if h[1]["zip"] == zip_]
        if len(by_zip) == 1:
            return by_zip[0][0] + "+zip", by_zip[0][1], len(hits)
    if len(exact) > 1:
        return "ambiguous", exact[0][1], len(hits)
    q, c = exact[0]
    if zip_ and c["zip"] == zip_:
        q += "+zip"
    return q, c, len(hits)


# ---------------------------------------------------------------- sample builder
def make_sample(n, seed, largest):
    rows = [r for r in csv.DictReader(open(PPP, newline="")) if r["BusinessType"] in ENTITY_TYPES]
    seen, uniq = set(), []
    for r in rows:
        k = norm(r["BorrowerName"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    if largest:
        uniq.sort(key=lambda r: -float(r["CurrentApprovalAmount"] or 0))
        pick_ = uniq[:n]
    else:
        pick_ = random.Random(seed).sample(uniq, n)
    OUT.mkdir(exist_ok=True)
    path = OUT / ("formation_sample_largest.csv" if largest else "formation_sample.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "state", "zip", "address", "business_type", "loan_number", "date_approved"])
        for r in pick_:
            w.writerow([r["BorrowerName"], r["ProjectState"], zip5(r["BorrowerZip"]), r["BorrowerAddress"],
                        r["BusinessType"], r["LoanNumber"], r["DateApproved"]])
    print(f"wrote {len(pick_)} names ({len(uniq)} unique entity borrowers) -> {path.relative_to(ROOT)}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="CSV with name,state[,zip,address]")
    ap.add_argument("--backend", choices=BACKENDS, default="gleif")
    ap.add_argument("--out", help="output CSV (default outputs/formation_dates_<backend>_<input>.csv)")
    ap.add_argument("--max-calls", type=int, default=500, help="hard cap on network calls this run")
    ap.add_argument("--interval", type=float, help="seconds between calls (default per backend)")
    ap.add_argument("--no-details", action="store_true", help="opencorporates: skip agent detail call")
    ap.add_argument("--make-sample", type=int, metavar="N", help="write N borrower names from the PPP extract")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--largest", action="store_true", help="with --make-sample: top N by loan amount")
    a = ap.parse_args()

    if a.make_sample:
        return make_sample(a.make_sample, a.seed, a.largest)
    if not a.input:
        ap.error("input CSV required (or use --make-sample)")

    cls = BACKENDS[a.backend]
    fetch = Fetcher(a.backend, a.interval or cls.interval, a.max_calls)
    be = cls(fetch)
    rows = list(csv.DictReader(open(a.input, newline="")))
    out = Path(a.out) if a.out else OUT / f"formation_dates_{a.backend}_{Path(a.input).stem}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    tally = {}
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "state", "input_zip", "match", "n_name_hits", *OUTPUT_FIELDS,
                                           "formed_after_cutoff", "backend", "looked_up"])
        w.writeheader()
        for i, r in enumerate(rows, 1):
            state = (r.get("state") or "").strip().upper()
            z = zip5(r.get("zip"))
            cands = be.candidates(r["name"], state) if state in ("NC", "SC") else []
            q, c, nh = pick(r["name"], z, cands)
            if c is not None and q != "ambiguous" and hasattr(be, "enrich") and not a.no_details:
                c = be.enrich(c)
            c = c or {k: "" for k in OUTPUT_FIELDS}
            fd = c["formation_date"]
            after = "" if not fd or q in ("none", "ambiguous") else ("Y" if fd > CUTOFF else "N")
            w.writerow({"name": r["name"], "state": state, "input_zip": z, "match": q, "n_name_hits": nh,
                        **c, "formed_after_cutoff": after, "backend": a.backend,
                        "looked_up": date.today().isoformat()})
            tally[q] = tally.get(q, 0) + 1
            print(f"[{i}/{len(rows)}] {q:10s} {r['name'][:45]:45s} {fd or '-'}", file=sys.stderr)

    n = len(rows)
    matched = sum(v for k, v in tally.items() if k not in ("none", "ambiguous"))
    print(f"\n{a.backend}: {matched}/{n} matched ({matched / max(n, 1):.0%}); breakdown {tally}; "
          f"{fetch.calls} network calls; -> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()
