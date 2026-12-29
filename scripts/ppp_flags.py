"""Per-loan red-flag columns, so screens can be scored against an answer key.

Each flag mirrors a screen in ppp_screens.py / ppp_followup.py / ppp_signal1_split.py.
flags(rows) -> {LoanNumber: set of flag names}. A flag is a reason to look, not a finding.
"""
import collections, re
from ppp_common import SOLO, REDACTED, amt, jobs, at_cap, norm_addr, norm_name
from ppp_templates import templates

FINTECH = {"Prestamos CDFI, LLC", "Harvest Small Business Finance, LLC", "Cross River Bank", "Itria Ventures LLC",
           "BSD Capital, LLC dba Lendistry", "Capital Plus Financial, LLC", "Fountainhead SBF LLC", "Customers Bank"}

FLAG_DESC = {
    "solo_at_cap": "one-person loan at the ~$20,833 max",
    "fintech_lender": "originated by one of the 8 fintech-channel lenders",
    "solo_cap_fintech": "both of the above",
    "addr_5plus": "address shared by >=5 distinct borrower names (screen 1)",
    "over_per_job": "amount/jobs > $20,833 x 1.05 (screen 3)",
    "name_3plus": "same normalized name has >2 loans anywhere (screen 5)",
    "name_addr_3plus": "same name AND address has >2 loans (screen A)",
    "nonoffice_cap_cluster": "non-office address with >=3 people each at the cap (screen B)",
    "new_business": "self-described new business / startup (screen 6)",
    "template": "reported income shared with many unrelated borrowers (ppp_templates.py, Bonferroni)",
    "dup_draw_t1": "same name+address+ZIP+business type got 2+ same-draw loans from different lenders, amounts within 5%, none repaid",
    "dup_draw_t2": "as t1 but amounts differ by >5%",
    "dup_draw_t3": "as t1/t2 but business types differ (could be separate legal entities)",
    "naics_to_72": "first draw NAICS not 72 (and not blank/999990), second draw NAICS 72 (3.5x multiplier)",
}


def _forgiven(r):
    return bool(r["ForgivenessAmount"].strip())


def _repaid(r):
    return r["LoanStatus"] == "Paid in Full" and not _forgiven(r)


def dup_draw_tiers(rows):
    """{LoanNumber: tier} for same-draw loans of one name+address+ZIP across different lenders, none repaid."""
    g = collections.defaultdict(list)
    for r in rows:
        nm = norm_name(r["BorrowerName"])
        if nm and r["BorrowerName"] not in REDACTED:
            g[nm, norm_addr(r["BorrowerAddress"]), r["BorrowerZip"][:5], r["ProcessingMethod"]].append(r)
    out = {}
    for v in g.values():
        if len({r["OriginatingLender"] for r in v}) < 2 or any(map(_repaid, v)):
            continue
        a = [amt(r) for r in v]
        tier = ("dup_draw_t3" if len({r["BusinessType"] for r in v}) > 1
                else "dup_draw_t1" if (max(a) - min(a)) / max(a) <= 0.05 else "dup_draw_t2")
        out.update({r["LoanNumber"]: tier for r in v})
    return out


def naics_to_72(rows):
    first = collections.defaultdict(set)
    for r in rows:
        if r["ProcessingMethod"] == "PPP":
            first[norm_name(r["BorrowerName"]), r["BorrowerZip"][:5]].add(r["NAICSCode"])
    out = set()
    for r in rows:
        f = first.get((norm_name(r["BorrowerName"]), r["BorrowerZip"][:5]), set()) - {"", "999990"}
        if r["ProcessingMethod"] == "PPS" and r["NAICSCode"].startswith("72") and f and not any(x.startswith("72") for x in f):
            out.add(r["LoanNumber"])
    return out


def flags(rows):
    f = collections.defaultdict(set)
    addr = collections.defaultdict(set)
    name = collections.Counter()
    name_addr = collections.Counter()
    cap_res = collections.defaultdict(set)
    for r in rows:
        nm, ad, z = norm_name(r["BorrowerName"]), norm_addr(r["BorrowerAddress"]), r["BorrowerZip"][:5]
        if r["BorrowerName"] not in REDACTED and r["BorrowerAddress"] not in ("", "N/A"):
            addr[ad, z].add(nm)
        if nm:
            name[nm] += 1
            name_addr[nm, ad] += 1
        if r["BusinessType"] in SOLO and at_cap(r) and not re.search(r"\b(STE|SUITE|FL|FLOOR|BLDG|#)\b", r["BorrowerAddress"].upper()):
            cap_res[ad, z].add(nm)
    _, tmpl = templates(rows)
    dup = dup_draw_tiers(rows)
    to72 = naics_to_72(rows)
    for r in rows:
        s = f[r["LoanNumber"]]
        if r["LoanNumber"] in tmpl: s.add("template")
        if r["LoanNumber"] in dup: s.add(dup[r["LoanNumber"]])
        if r["LoanNumber"] in to72: s.add("naics_to_72")
        nm, ad, z = norm_name(r["BorrowerName"]), norm_addr(r["BorrowerAddress"]), r["BorrowerZip"][:5]
        cap = r["BusinessType"] in SOLO and at_cap(r)
        fin = r["OriginatingLender"] in FINTECH
        if cap: s.add("solo_at_cap")
        if fin: s.add("fintech_lender")
        if cap and fin: s.add("solo_cap_fintech")
        if len(addr[ad, z]) >= 5: s.add("addr_5plus")
        if jobs(r) >= 1 and amt(r) / jobs(r) > 20834 * 1.05: s.add("over_per_job")
        if nm and name[nm] > 2: s.add("name_3plus")
        if nm and name_addr[nm, ad] > 2: s.add("name_addr_3plus")
        if len(cap_res[ad, z]) >= 3 and nm in cap_res[ad, z]: s.add("nonoffice_cap_cluster")
        if "New Business" in r["BusinessAgeDescription"] or "Startup" in r["BusinessAgeDescription"]: s.add("new_business")
    return f
