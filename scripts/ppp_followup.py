"""Tighter follow-up screens: name+address repeats, non-office clusters, lender baselines.

Usage: python3 scripts/ppp_followup.py [path/to/extract.csv]
"""
import collections, re, sys
from ppp_common import SOLO, load, amt, at_cap, norm_addr, norm_name

rows = load(sys.argv[1] if len(sys.argv) > 1 else None)
solo = [r for r in rows if r["BusinessType"] in SOLO]

# A: same name AND same street address with >2 loans (program allowed a first + second draw)
k = collections.defaultdict(list)
for r in rows:
    k[(norm_name(r["BorrowerName"]), norm_addr(r["BorrowerAddress"]))].append(r)
a = sorted(((len(v), key) for key, v in k.items() if len(v) > 2), reverse=True)
print(f"A) same name AND same address with >2 loans: {len(a)}")
for n, (nm, ad) in a[:8]:
    print(f"   {n} | {nm} | {ad}")

# B: non-office addresses where >=3 different people each got a max one-person loan.
# Unit numbers are stripped, so apartment complexes show up here; parcel data is needed to separate them.
res = collections.defaultdict(set)
for r in solo:
    ad = r["BorrowerAddress"].upper()
    if at_cap(r) and not re.search(r"\b(STE|SUITE|FL|FLOOR|BLDG|#)\b", ad):
        res[(norm_addr(ad), r["BorrowerZip"][:5])].add(norm_name(r["BorrowerName"]))
b = sorted(((len(v), key) for key, v in res.items() if len(v) >= 3), reverse=True)
print(f"\nB) non-office addresses with >=3 different people each getting a max one-person loan: {len(b)}")
for n, (ad, z) in b[:12]:
    print(f"   {n} people | {ad} {z}")

# C: share of one-person loans at the cap, big banks vs. online/fintech-channel lenders
lend = collections.Counter(r["OriginatingLender"] for r in solo)
lc = collections.Counter(r["OriginatingLender"] for r in solo if at_cap(r))
big = ["Bank of America, National Association", "Truist Bank", "Wells Fargo Bank, National Association",
       "First Citizens Bank & Trust Company", "JPMorgan Chase Bank, National Association"]
fin = ["Prestamos CDFI, LLC", "Harvest Small Business Finance, LLC", "Cross River Bank", "Itria Ventures LLC",
       "BSD Capital, LLC dba Lendistry", "Capital Plus Financial, LLC", "Fountainhead SBF LLC", "Customers Bank"]
print("\nC) cap share at big traditional banks (one-person loans):")
for l in big:
    if lend[l]:
        print(f"   {l}: {lc[l]/lend[l]:.0%} of {lend[l]:,}")
tot = sum(lend[l] for l in fin)
print(f"   one-person loans via the online/fintech-channel lenders below: {tot:,} of {len(solo):,} = {tot/len(solo):.0%}")
for l in fin:
    if lend[l]:
        print(f"   {l}: {lc[l]/lend[l]:.0%} of {lend[l]:,}")
