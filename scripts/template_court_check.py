"""Court check: do $96,700-template borrowers appear as parties in D.S.C. federal dockets (CourtListener RECAP)?

Pre-registered plan, with amendments made before any template query:
findings/2026-12-22-template-court-check.md. Groups are distinct identities (normalised name + ZIP):
  template  - local $96,700 loans outside the Trendsetter case
  negative  - seeded sample of 300 unflagged one-person 2020 non-NAICS-72 borrowers in the template ZIPs
  food      - non-template one-person 2021 NAICS 722330/722310 borrowers, tri-county (separate arm)
  positive  - D.S.C. answer-key defendants in PPP-related criminal cases (recall)

Tiers: T1 = verified party on a D.S.C. docket filed >= 2020-04-01. T2 = T1 on a criminal docket, or a
civil docket with the United States/SBA as a party, whose cause, counts or documents point to
pandemic-relief fraud. T3 (document review tying the party to the PPP record) is manual, not here.

Usage: .venv/bin/python scripts/template_court_check.py
Needs ~/.config/courtlistener/token (never printed). Caches every API response in
data/raw/courtlistener/ (gitignored), so a rerun costs no requests. Writes outputs/court_check_hits.csv
(names and dockets, gitignored) and outputs/court_check_summary.txt (aggregates).
"""
import csv, hashlib, json, math, os, random, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ppp_common import load, norm_name, SOLO
from ppp_templates import templates
from ppp_bursts import bursts
from template_food_checks import FOOD, NCHAS_ZIPS, TRI, TEMPLATE, wilson

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
CACHE = ROOT / "data" / "raw" / "courtlistener"
API = "https://www.courtlistener.com/api/rest/v4/"
UA = "python-urllib research script"
DELAY = 3.0
SEED = 20261222
N_NEG = 300
MAX_PAGES = 5
SUFFIX = {"JR", "SR", "II", "III", "IV"}
STATUTE = re.compile(r"\b18\s*[:§.]?\s*(1343|1349|1014|641|1028A|1956)\b", re.I)          # plan's list
KEYWORD = re.compile(r"paycheck protection|\bPPP\b|small business admin|\bSBA\b|\bEIDL\b|economic injury", re.I)
GOV = re.compile(r"\b(USA|U\.S\.A\.|United States|Small Business Administration|SBA)\b", re.I)

_token = None
_last = [0.0]
stats = {"live": 0, "cached": 0, "429": 0}


def token():
    global _token
    if _token is None:
        _token = (Path.home() / ".config" / "courtlistener" / "token").read_text().strip()
    return _token


def get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    if f.exists():
        stats["cached"] += 1
        return json.loads(f.read_text())
    for attempt in range(40):
        wait = DELAY - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        req = urllib.request.Request(url, headers={"Authorization": "Token " + token(), "User-Agent": UA})
        try:
            data = json.load(urllib.request.urlopen(req, timeout=90))
            stats["live"] += 1
            f.write_text(json.dumps(data))
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stats["429"] += 1
                ra = e.headers.get("Retry-After")
                secs = int(ra) if ra and ra.isdigit() else 30 * (attempt + 1)
                if secs > 60:
                    print(f"  rate limit: server says wait {secs}s (live requests so far {stats['live']})", flush=True)
                time.sleep(secs + 1)
                continue
            if e.code >= 500:
                secs = min(20 * (attempt + 1), 300)
                print(f"  server error {e.code}; retry in {secs}s (attempt {attempt + 1})", flush=True)
                time.sleep(secs)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            secs = min(20 * (attempt + 1), 300)
            print(f"  network error ({type(e).__name__}); retry in {secs}s (attempt {attempt + 1})", flush=True)
            time.sleep(secs)
    raise RuntimeError("giving up after repeated errors (rate limit or server)")


def qtokens(name):
    t = re.sub(r"[^A-Z ]", " ", re.sub(r"\(.*?\)", " ", name.upper())).split()
    return [w for w in t if len(w) > 1 and w not in SUFFIX]


def party_match(qt, party):
    pt = set(qtokens(party))
    q = set(qt)
    return q <= pt and len(pt - q) <= 1


def search(qt, extra=None):
    params = {"type": "d", "court": "scd", "party_name": f'"{" ".join(qt)}"~2', "filed_after": "2020-04-01"}
    if extra:
        params.update(extra)
    d = get("search/", params)
    count, res, pages = d.get("count", 0), list(d.get("results", [])), 1
    while d.get("next") and pages < MAX_PAGES:
        cur = urllib.parse.parse_qs(urllib.parse.urlparse(d["next"]).query).get("cursor", [None])[0]
        if not cur:
            break
        d = get("search/", {**params, "cursor": cur})
        res += d.get("results", [])
        pages += 1
    return count, res


def offense_text(docket_id, qt):
    """Criminal counts and complaints for the matching party on a docket, as text."""
    d = get("parties/", {"docket": docket_id})
    txt = []
    for p in d.get("results", []):
        if not party_match(qt, p.get("name", "")):
            continue
        for pt in p.get("party_types", []) or []:
            for c in (pt.get("criminal_counts") or []) + (pt.get("criminal_complaints") or []):
                txt.append(json.dumps(c))
            txt.append(str(pt.get("name", "")) + " " + str(pt.get("highest_offense_level_opening", "")))
    return " ".join(txt)


def docs_mention(docket_id):
    """Does any RECAP document on the docket mention pandemic relief? (one search request)"""
    d = get("search/", {"type": "r", "q": f'docket_id:{docket_id} AND ("paycheck protection" OR PPP OR '
                                          f'"small business administration" OR EIDL OR "economic injury")'})
    return d.get("count", 0) > 0


def check(qt):
    count, res = search(qt)
    if count > len(res):
        _, gov = search(qt, {"case_name": "USA OR \"United States\""})
        seen = {r["docket_id"] for r in res}
        res += [r for r in gov if r["docket_id"] not in seen]
    verified = [r for r in res if any(party_match(qt, p) for p in (r.get("party") or []))]
    out = {"search_count": count, "verified": [], "t2": [], "t2_unknown": [], "t2_pandemic": []}
    for r in verified:
        dn, cn = r.get("docketNumber") or "", r.get("caseName") or ""
        crim = "-cr-" in dn
        govciv = "-cv-" in dn and GOV.search(cn) is not None
        out["verified"].append(f"{dn} | {cn[:60]} | {r.get('dateFiled')}")
        if not (crim or govciv):
            continue
        text = " ".join(str(r.get(k) or "") for k in ("cause", "suitNature", "caseName"))
        if crim:
            text += " " + offense_text(r["docket_id"], qt)
        pandemic = bool(KEYWORD.search(text)) or docs_mention(r["docket_id"])
        fraud = pandemic or bool(STATUTE.search(text))
        (out["t2"] if fraud else out["t2_unknown"]).append(f"{dn} | {cn[:60]}")
        if pandemic:
            out["t2_pandemic"].append(f"{dn} | {cn[:60]}")
    return out


def groups():
    rows = load()
    ts, _ = templates(rows)
    t967 = {l for t in ts if t["income"] == TEMPLATE for l in t["loans"]}
    trend = {r["cand_loan_number"] for r in csv.DictReader(open(OUT / "case_docs_loans.csv"))
             if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_loan_number"]}
    ident = lambda r: (norm_name(r["BorrowerName"]), r["BorrowerZip"][:5])

    g = {"template": {}}
    for r in rows:
        if r["LoanNumber"] in t967 and r["LoanNumber"] not in trend:
            g["template"].setdefault(ident(r), r["BorrowerName"])
    tzips = {z for _, z in g["template"]}

    tri = lambda r: (r["ProjectState"] == "SC" and r["ProjectCountyName"].strip().upper() in TRI) \
        or r["BorrowerZip"][:5] in NCHAS_ZIPS
    g["food"] = {}
    for r in rows:
        if (r["BorrowerState"] == "SC" and r["BusinessType"] in SOLO and r["DateApproved"].endswith("2021")
                and r["NAICSCode"].strip() in FOOD and tri(r) and r["LoanNumber"] not in t967):
            k = ident(r)
            if k not in g["template"]:
                g["food"].setdefault(k, r["BorrowerName"])

    con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
    flagged = {x for (x,) in con.execute("select distinct LoanNumber from flags").fetchall()}
    flagged |= {x for (x,) in con.execute("select LoanNumber from template_loans").fetchall()}
    bs, _ = bursts(con, True)
    flagged |= {l for b in bs for l in b["loans"]}
    pool = {}
    for r in rows:
        if (r["BusinessType"] in SOLO and r["DateApproved"].endswith("2020") and r["BorrowerZip"][:5] in tzips
                and not r["NAICSCode"].strip().startswith("72") and r["LoanNumber"] not in flagged):
            k = ident(r)
            if k not in g["template"] and k not in g["food"]:
                pool.setdefault(k, r["BorrowerName"])
    keys = sorted(pool)
    random.Random(SEED).shuffle(keys)
    g["negative"] = {k: pool[k] for k in keys[:N_NEG]}

    g["positive"] = {}
    for r in csv.DictReader(open(OUT / "answer_key_dsc.csv")):
        if "PPP" in r["program"] and r["case_type"] == "criminal" and "(company)" not in r["defendant_name"]:
            g["positive"].setdefault((r["defendant_name"], r["case_number"][:20]), r["defendant_name"])
    meta = {"t967": len(t967), "trend": len(trend), "trend_t967": len(trend & t967), "neg_pool": len(pool)}
    return g, meta


def fisher_upper(a, n1, b, n2):
    """P(X >= a), X ~ hypergeometric: template hits when a+b hits are spread over n1+n2 identities."""
    k, n = a + b, n1 + n2
    return sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(a, min(k, n1) + 1) if k - i <= n2) / math.comb(n, k)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    g, meta = groups()
    lines = []
    say = lambda s="": (print(s, flush=True), lines.append(s))
    say(f"$96,700 loans in local extract: {meta['t967']}; Trendsetter (high confidence): {meta['trend']}, "
        f"of which template: {meta['trend_t967']}")
    say("Identities: " + ", ".join(f"{k} {len(v)}" for k, v in g.items()) + f" (negative pool {meta['neg_pool']})")
    order = ["positive", "template", "negative", "food"]
    res, hits = {}, []
    for grp in order:
        res[grp] = []
        for i, (k, name) in enumerate(sorted(g[grp].items())):
            qt = qtokens(name)
            if len(qt) < 2:
                res[grp].append(None)
                continue
            o = check(qt)
            res[grp].append(o)
            if o["verified"]:
                hits.append({"group": grp, "name": name, "key": "|".join(k), "search_count": o["search_count"],
                             "t1": len(o["verified"]), "t2": " ;; ".join(o["t2"]), "t2_pandemic": " ;; ".join(o["t2_pandemic"]),
                             "t2_unknown": " ;; ".join(o["t2_unknown"]),
                             "verified_dockets": " ;; ".join(o["verified"][:15])})
            if (i + 1) % 25 == 0:
                print(f"  {grp}: {i + 1}/{len(g[grp])}  requests live={stats['live']} cached={stats['cached']} "
                      f"429s={stats['429']}", flush=True)

    say(f"\nAPI requests: live {stats['live']}, cached {stats['cached']}, 429 backoffs {stats['429']}")
    say(f"\n{'Group':<10}{'n':>5}{'unqueryable':>12}{'T1':>8}{'T1 %':>8}{'T2':>6}{'T2 %':>8}  T2 95% CI     {'T2pan':>6}{'T2?':>5}")
    tab = {}
    for grp in order:
        rs = [o for o in res[grp] if o is not None]
        n = len(rs)
        t1 = sum(bool(o["verified"]) for o in rs)
        t2 = sum(bool(o["t2"]) for o in rs)
        t2u = sum(bool(o["t2_unknown"]) and not o["t2"] for o in rs)
        t2p = sum(bool(o["t2_pandemic"]) for o in rs)
        lo, hi = wilson(t2, n)
        tab[grp] = (t1, t2, n)
        say(f"{grp:<10}{n:>5}{len(res[grp]) - n:>12}{t1:>8}{t1 / max(n, 1):>8.1%}{t2:>6}{t2 / max(n, 1):>8.1%}"
            f"  {lo:.1%}-{hi:.1%}{t2p:>7}{t2u:>5}")
    say("T2pan = T2 where the docket's charges, cause or documents mention PPP/SBA/EIDL (pandemic relief specifically).")
    say("T2? = verified criminal or US-civil docket where no fraud indicator was found (not counted as T2).")
    t1p, t2p, np_ = tab["positive"]
    say(f"\nRecall (positive control): T2 {t2p}/{np_} = {t2p / max(np_, 1):.0%}; T1 {t1p}/{np_}. "
        f"Rule: T2 recall < 50% -> a low template count is uninformative about prosecutions.")
    for tier, idx in (("T2", 1), ("T1", 0)):
        a, n1 = tab["template"][idx], tab["template"][2]
        b, n2 = tab["negative"][idx], tab["negative"][2]
        if n1 and n2:
            say(f"Template vs negative control, {tier}: {a}/{n1} vs {b}/{n2}, one-sided Fisher p = {fisher_upper(a, n1, b, n2):.3g}"
                + (" (pre-registered test, alpha 0.05)" if tier == "T2" else " (descriptive)"))
        a2, n3 = tab["food"][idx], tab["food"][2]
        if n1 and n3:
            say(f"Template vs food arm, {tier}: {a}/{n1} vs {a2}/{n3}, one-sided Fisher p = {fisher_upper(a, n1, a2, n3):.3g} (descriptive)")

    (OUT / "court_check_summary.txt").write_text("\n".join(lines) + "\n")
    with open(OUT / "court_check_hits.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["group", "name", "key", "search_count", "t1", "t2", "t2_pandemic", "t2_unknown", "verified_dockets"])
        w.writeheader()
        w.writerows(hits)
    print(f"\nWrote {OUT / 'court_check_summary.txt'} and {OUT / 'court_check_hits.csv'} ({len(hits)} identities with T1 dockets)")


BIZ = re.compile(r"\b(LLC|L L C|INC|CORP|CO|COMPANY|SERVICES?|TRUCKS?|FOODS?|CATERING|ENTERPRISES?|GROUP|LOGISTICS|"
                 r"TRANSPORT\w*|DBA|HOLDINGS|SOLUTIONS|CONSULTING|KITCHEN|GRILL|EATS)\b")


def validate():
    """Two recall checks the summary can't give on its own (added 2026-12-23 after review, post-launch):
    V1 - does the query form find people who ARE in RECAP? Defendants on D.S.C. criminal dockets that
         RECAP holds and that mention the Paycheck Protection Program, queried by their docket names.
    V2 - end to end in the template group's name format: PPP borrower names of loans matched (strong
         tier) to D.S.C. answer-key defendants, plus the Trendsetter loans.
    Also the name shape of each group (3+ query tokens, business words), which limits matchability."""
    CACHE.mkdir(parents=True, exist_ok=True)
    lines = []
    say = lambda s="": (print(s, flush=True), lines.append(s))

    params = {"type": "d", "court": "scd", "q": '"paycheck protection"', "filed_after": "2020-04-01"}
    d = get("search/", params)
    res = list(d.get("results", []))
    while d.get("next"):
        cur = urllib.parse.parse_qs(urllib.parse.urlparse(d["next"]).query).get("cursor", [None])[0]
        if not cur:
            break
        d = get("search/", {**params, "cursor": cur})
        res += d.get("results", [])
    v1 = {}
    for r in res:
        if "-cr-" not in (r.get("docketNumber") or ""):
            continue
        for p in r.get("party") or []:
            if not GOV.search(p) and len(qtokens(p)) >= 2:
                v1.setdefault(p, r["docketNumber"])
    t1 = t2 = same = 0
    for p, dn in sorted(v1.items()):
        o = check(qtokens(p))
        t1 += bool(o["verified"])
        t2 += bool(o["t2"])
        same += any(v.startswith(dn + " ") for v in o["verified"])
    n = len(v1)
    say(f"V1 query form: {n} defendants on {sum('-cr-' in (r.get('docketNumber') or '') for r in res)} RECAP criminal "
        f"dockets mentioning PPP. Found own docket {same}/{n}; T1 {t1}/{n}; T2 {t2}/{n}.")

    akn = {r["defendant_name"] for r in csv.DictReader(open(OUT / "answer_key_dsc.csv"))}
    con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
    v2 = {}
    for dfd, b in con.execute("select distinct defendant, borrower from ak_matches where tier = 'strong'").fetchall():
        if dfd in akn and b:
            v2.setdefault(norm_name(b), b)
    for r in csv.DictReader(open(OUT / "case_docs_loans.csv")):
        if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_borrower_name"]:
            v2.setdefault(norm_name(r["cand_borrower_name"]), r["cand_borrower_name"])
    t1 = t2 = n = 0
    for k, b in sorted(v2.items()):
        qt = qtokens(b)
        if len(qt) < 2:
            continue
        n += 1
        o = check(qt)
        t1 += bool(o["verified"])
        t2 += bool(o["t2"])
    say(f"V2 end to end (PPP borrower names of loans matched to D.S.C. defendants, incl. Trendsetter): "
        f"{n} identities; T1 {t1}/{n}; T2 {t2}/{n}.")

    g, _ = groups()
    g["V2 (PPP names)"] = v2
    say("\nName shape (share of names): 3+ query tokens | business words | fewer than 2 tokens")
    for grp, names in g.items():
        ns = list(names.values())
        k = len(ns) or 1
        say(f"  {grp:<16} n={len(ns):<4} {sum(len(qtokens(x)) >= 3 for x in ns) / k:>6.0%} "
            f"{sum(bool(BIZ.search(x.upper())) for x in ns) / k:>8.0%} {sum(len(qtokens(x)) < 2 for x in ns) / k:>8.0%}")
    say(f"\nAPI requests: live {stats['live']}, cached {stats['cached']}, 429 backoffs {stats['429']}")
    (OUT / "court_check_validation.txt").write_text("\n".join(lines) + "\n")



# --------------------------------------------------------------------------------------------------
# Batched mode (amendment 3, 2026-12-23). CourtListener's free tier is 5 requests/min, 50/hour,
# 125/day, so one request per name (~850 requests) would take a week. Instead: ~25 names per query
# (OR of slop-2 phrases), restricted to D.S.C. dockets whose case name involves the United States or
# SBA, i.e. the criminal and government-civil dockets that T2 needs. Each name is still verified
# against each returned docket's own party list. T1 over ALL dockets (mostly AFFF mass-tort
# collisions) is dropped; T1g = verified party on a criminal or government docket.
# --------------------------------------------------------------------------------------------------
BATCH = 25
GOV_CASE = 'USA OR "United States" OR "Small Business Administration"'
PAN_Q = '"paycheck protection" OR PPP OR SBA OR EIDL OR "small business administration" OR "economic injury"'


def paged(params, max_pages=15):
    d = get("search/", params)
    res, pages = list(d.get("results", [])), 1
    while d.get("next") and pages < max_pages:
        cur = urllib.parse.parse_qs(urllib.parse.urlparse(d["next"]).query).get("cursor", [None])[0]
        if not cur:
            break
        d = get("search/", {**params, "cursor": cur})
        res += d.get("results", [])
        pages += 1
    return d.get("count", 0) if pages == 1 else None, res


def pandemic_dockets():
    """Government/criminal D.S.C. dockets (filed >= 2020-04-01) whose text mentions pandemic relief."""
    _, res = paged({"type": "d", "court": "scd", "q": PAN_Q, "case_name": GOV_CASE, "filed_after": "2020-04-01"})
    return {r["docket_id"]: r for r in res}


def check_batch(qts, pan):
    """qts: {key: tokens}. Returns {key: result} with the same fields as check(), plus t1g."""
    out = {k: {"verified": [], "t2": [], "t2_unknown": [], "t2_pandemic": []} for k in qts}
    keys = list(qts)
    for i in range(0, len(keys), BATCH):
        chunk = keys[i:i + BATCH]
        q = " OR ".join(f'"{" ".join(qts[k])}"~2' for k in chunk)
        _, res = paged({"type": "d", "court": "scd", "party_name": q, "case_name": GOV_CASE,
                        "filed_after": "2020-04-01"})
        for r in res:
            parties = r.get("party") or []
            dn, cn = r.get("docketNumber") or "", r.get("caseName") or ""
            for k in chunk:
                if not any(party_match(qts[k], p) for p in parties):
                    continue
                o = out[k]
                o["verified"].append(f"{dn} | {cn[:60]} | {r.get('dateFiled')}")
                crim = "-cr-" in dn
                govciv = "-cv-" in dn and GOV.search(cn) is not None
                if not (crim or govciv):
                    continue
                text = " ".join(str(r.get(x) or "") for x in ("cause", "suitNature", "caseName"))
                pandemic = r["docket_id"] in pan or bool(KEYWORD.search(text))
                fraud = pandemic or bool(STATUTE.search(text))
                if not fraud and crim:
                    fraud = bool(STATUTE.search(offense_text(r["docket_id"], qts[k])))
                (o["t2"] if fraud else o["t2_unknown"]).append(f"{dn} | {cn[:60]}")
                if pandemic:
                    o["t2_pandemic"].append(f"{dn} | {cn[:60]}")
    return out


def main_batched():
    CACHE.mkdir(parents=True, exist_ok=True)
    lines = []
    say = lambda s="": (print(s, flush=True), lines.append(s))
    pan = pandemic_dockets()
    crim_pan = [r for r in pan.values() if "-cr-" in (r.get("docketNumber") or "")]
    say(f"Pandemic-relief government/criminal dockets in RECAP (D.S.C., filed >= 2020-04-01): {len(pan)}, criminal {len(crim_pan)}")

    # V1: defendants on those criminal dockets, by their docket names. They are in RECAP by construction.
    v1 = {}
    for r in crim_pan:
        for p in r.get("party") or []:
            if not GOV.search(p) and len(qtokens(p)) >= 2:
                v1.setdefault(p, r["docketNumber"])
    # V2: PPP borrower names of loans matched to D.S.C. answer-key defendants (strong) + Trendsetter.
    akn = {r["defendant_name"] for r in csv.DictReader(open(OUT / "answer_key_dsc.csv"))}
    con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
    v2 = {}
    for dfd, b in con.execute("select distinct defendant, borrower from ak_matches where tier = 'strong'").fetchall():
        if dfd in akn and b:
            v2.setdefault(norm_name(b), b)
    for r in csv.DictReader(open(OUT / "case_docs_loans.csv")):
        if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_borrower_name"]:
            v2.setdefault(norm_name(r["cand_borrower_name"]), r["cand_borrower_name"])

    g, meta = groups()
    allg = {"V1 (RECAP names)": {k: k for k in v1}, "V2 (PPP names)": v2, **g}
    say(f"$96,700 loans: {meta['t967']}; Trendsetter (high confidence) {meta['trend']}, of which template {meta['trend_t967']}")
    say("Identities: " + ", ".join(f"{k} {len(v)}" for k, v in allg.items()))

    res, hits = {}, []
    for grp, names in allg.items():
        qts = {k: qtokens(n) for k, n in names.items()}
        qts = {k: t for k, t in qts.items() if len(t) >= 2}
        r = check_batch(qts, pan)
        res[grp] = (r, len(names) - len(qts))
        for k, o in r.items():
            if o["verified"]:
                hits.append({"group": grp, "name": names[k], "key": "|".join(k) if isinstance(k, tuple) else k,
                             "t1g": len(o["verified"]), "t2": " ;; ".join(o["t2"]),
                             "t2_pandemic": " ;; ".join(o["t2_pandemic"]), "t2_unknown": " ;; ".join(o["t2_unknown"]),
                             "verified_dockets": " ;; ".join(o["verified"][:15])})
        print(f"  done {grp}: requests live={stats['live']} cached={stats['cached']} 429s={stats['429']}", flush=True)
        if grp == "V1 (RECAP names)" and r:
            own = sum(any(v.startswith(v1[k] + " ") for v in o["verified"]) for k, o in r.items())
            print(f"  V1 gate: found own docket {own}/{len(r)}", flush=True)
            if own < 0.5 * len(r):
                say(f"ABORT: batched query found only {own}/{len(r)} known RECAP defendants on their own dockets.")
                (OUT / "court_check_summary.txt").write_text("\n".join(lines) + "\n")
                sys.exit(2)

    if v1:
        same = sum(any(v.startswith(v1[k] + " ") for v in res["V1 (RECAP names)"][0][k]["verified"])
                   for k in res["V1 (RECAP names)"][0])
        say(f"V1 found its own docket: {same}/{len(res['V1 (RECAP names)'][0])}")
    say(f"\n{'Group':<18}{'n':>5}{'unq':>5}{'T1g':>6}{'T2':>5}{'T2 %':>7}  T2 95% CI    {'T2pan':>6}{'T2?':>5}")
    tab = {}
    for grp, (r, unq) in res.items():
        n = len(r)
        t1 = sum(bool(o["verified"]) for o in r.values())
        t2 = sum(bool(o["t2"]) for o in r.values())
        t2p = sum(bool(o["t2_pandemic"]) for o in r.values())
        t2u = sum(bool(o["t2_unknown"]) and not o["t2"] for o in r.values())
        lo, hi = wilson(t2, n)
        tab[grp] = (t1, t2, n)
        say(f"{grp:<18}{n:>5}{unq:>5}{t1:>6}{t2:>5}{t2 / max(n, 1):>7.1%}  {lo:.1%}-{hi:.1%}{t2p:>8}{t2u:>5}")
    say("T1g = verified party on a D.S.C. criminal or US/SBA docket filed >= 2020-04-01. T2 = T1g with a fraud indicator.")
    say("T2pan = T2 where the docket text mentions PPP/SBA/EIDL (exploratory). T2? = T1g, no fraud indicator found.")
    a, n1 = tab["template"][1], tab["template"][2]
    b, n2 = tab["negative"][1], tab["negative"][2]
    say(f"\nRecall: positive (DOJ names) T2 {tab['positive'][1]}/{tab['positive'][2]}; "
        f"V2 (PPP names) T2 {tab['V2 (PPP names)'][1]}/{tab['V2 (PPP names)'][2]}. Rule: < 50% -> template count uninformative.")
    say(f"Template vs negative control, T2: {a}/{n1} vs {b}/{n2}, one-sided Fisher p = {fisher_upper(a, n1, b, n2):.3g} (pre-registered, alpha 0.05)")
    a2, n3 = tab["food"][1], tab["food"][2]
    say(f"Template vs food arm, T2: {a}/{n1} vs {a2}/{n3}, one-sided Fisher p = {fisher_upper(a, n1, a2, n3):.3g} (descriptive)")
    say(f"\nAPI requests: live {stats['live']}, cached {stats['cached']}, 429 backoffs {stats['429']}")
    (OUT / "court_check_summary.txt").write_text("\n".join(lines) + "\n")
    with open(OUT / "court_check_hits.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["group", "name", "key", "t1g", "t2", "t2_pandemic", "t2_unknown", "verified_dockets"])
        w.writeheader()
        w.writerows(hits)
    print(f"\nWrote outputs/court_check_summary.txt and outputs/court_check_hits.csv ({len(hits)} identities with T1g dockets)")


if __name__ == "__main__":
    if "--groups" in sys.argv:
        g, meta = groups()
        print(meta, {k: len(v) for k, v in g.items()})
    elif "--validate" in sys.argv:
        validate()
    elif "--one-by-one" in sys.argv:
        main()
    else:
        main_batched()
