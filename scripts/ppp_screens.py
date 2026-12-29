"""First-pass anomaly screens on local PPP loans (Charleston tri-county + Mecklenburg).

These are statistical red flags, not findings: each one is a reason to look closer.
Usage: python3 scripts/ppp_screens.py [path/to/extract.csv]
"""
import collections, statistics, sys
from ppp_common import REDACTED, load, amt, jobs, norm_addr, norm_name

rows = load(sys.argv[1] if len(sys.argv) > 1 else None)

out = []
def section(t): out.append(f"\n## {t}\n")

section("Overview")
by_county = collections.Counter((r["ProjectState"], r["ProjectCountyName"]) for r in rows)
out.append(f"- Loans: {len(rows):,}  |  total ${sum(map(amt, rows))/1e9:.2f}B")
for k, v in by_county.most_common():
    out.append(f"- {k[1].title()} County, {k[0]}: {v:,} loans")
named = [r for r in rows if r["BorrowerName"] not in REDACTED]
out.append(f"- Named borrowers: {len(named):,} ({len(named)/len(rows):.0%}); redacted/unavailable: {len(rows)-len(named):,}")
btypes = collections.Counter(r["BusinessType"] for r in rows)
out.append("- Top business types: " + ", ".join(f"{k or '?'} {v:,}" for k, v in btypes.most_common(6)))

# 1. Many distinct borrowers at one address
section("Screen 1: addresses with many distinct borrowers")
addr = collections.defaultdict(set)
for r in named:
    if r["BorrowerAddress"] not in ("", "N/A"):
        addr[(norm_addr(r["BorrowerAddress"]), r["BorrowerZip"][:5])].add(norm_name(r["BorrowerName"]))
clusters = sorted(((len(v), k) for k, v in addr.items() if len(v) >= 5), reverse=True)
out.append(f"Addresses with >=5 distinct borrower names: {len(clusters)} (suite/apt stripped; many will be office buildings or registered agents)")
for n, (a, z) in clusters[:15]:
    out.append(f"- {n} borrowers at {a} {z}")

# 2. Sole props / ICs at the 1-job cap, by lender
section("Screen 2: one-person loans at the $20,833 cap, by lender")
solo = [r for r in rows if r["BusinessType"] in ("Sole Proprietorship", "Independent Contractors", "Self-Employed Individuals") ]
cap = [r for r in solo if jobs(r) <= 1 and 20000 <= amt(r) <= 20834]
out.append(f"One-person-type loans: {len(solo):,}. At or near the cap (>= $20k, <=1 job): {len(cap):,} ({len(cap)/max(len(solo),1):.0%})")
lend_all = collections.Counter(r["OriginatingLender"] for r in solo)
lend_cap = collections.Counter(r["OriginatingLender"] for r in cap)
out.append("Lenders with the highest share of one-person loans at the cap (min 50 one-person loans):")
ranked = sorted(((lend_cap[l]/n, n, l) for l, n in lend_all.items() if n >= 50), reverse=True)
for share, n, l in ranked[:12]:
    out.append(f"- {l}: {share:.0%} of {n:,}")

# 3. Amount per reported job above program math
section("Screen 3: dollars per reported job above the program formula")
# First-draw max is 2.5 x monthly payroll, payroll capped at $100k/yr/employee -> ~$20,833/employee.
over = [r for r in rows if jobs(r) >= 1 and amt(r) / jobs(r) > 20834 * 1.05]
out.append(f"Loans where amount/jobs exceeds ~$20,833 per job by >5%: {len(over):,} of {len(rows):,}")
out.append("(Often benign: jobs field is self-reported and 2nd-draw/seasonal rules differ. A screen, not a finding.)")
for r in sorted(over, key=lambda r: amt(r) / jobs(r), reverse=True)[:10]:
    nm = r["BorrowerName"] if r["BorrowerName"] not in REDACTED else "(redacted)"
    out.append(f"- {nm} | ${amt(r):,.0f} for {jobs(r)} job(s) | {r['BusinessType']} | NAICS {r['NAICSCode']}")

# 4. Industry spikes by ZIP vs. the local baseline
section("Screen 4: industry codes over-represented in a ZIP")
naics_all = collections.Counter(r["NAICSCode"] for r in rows)
total = len(rows)
z = collections.defaultdict(collections.Counter)
for r in rows:
    z[r["BorrowerZip"][:5] or r["ProjectZip"][:5]][r["NAICSCode"]] += 1
spikes = []
for zp, c in z.items():
    n = sum(c.values())
    if n < 200: continue
    for code, k in c.items():
        if k < 40 or not code: continue
        base = naics_all[code] / total
        lift = (k / n) / base
        if lift >= 3: spikes.append((lift, zp, code, k, n))
for lift, zp, code, k, n in sorted(spikes, reverse=True)[:15]:
    out.append(f"- ZIP {zp}: NAICS {code} is {k}/{n} loans, {lift:.1f}x the local rate")

# 5. Same normalized name, more than two loans
section("Screen 5: same borrower name with more than two loans")
nm = collections.defaultdict(list)
for r in named: nm[norm_name(r["BorrowerName"])].append(r)
multi = sorted(((len(v), k) for k, v in nm.items() if len(v) > 2 and k), reverse=True)
out.append(f"Names with >2 loans (first + second draw allows 2): {len(multi)}")
for n, k in multi[:12]:
    out.append(f"- {k}: {n} loans")

# 6. New businesses
section("Screen 6: 'new business' share by business type")
newb = collections.Counter(r["BusinessType"] for r in rows if "New Business" in r["BusinessAgeDescription"] or "Startup" in r["BusinessAgeDescription"])
for k, v in newb.most_common(6):
    out.append(f"- {k or '?'}: {v:,} of {btypes[k]:,} ({v/max(btypes[k],1):.0%})")

print("\n".join(out))
