"""Export the aggregate datasets behind the PPP screens dashboard to outputs/dashboard/*.csv.

Aggregates only: counts, rates, lender groups, counties. No borrower names or addresses.
Usage: .venv/bin/python scripts/export_dashboard.py   (needs data/ledger.duckdb from build_db.py)
"""
import csv, sys
from pathlib import Path
import duckdb

sys.path.insert(0, str(Path(__file__).parent))
from ppp_bursts import bursts
from ppp_flags import FINTECH, FLAG_DESC

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "dashboard"
TEMPLATE = 96700
BIG = ("Bank of America, National Association", "Truist Bank", "Wells Fargo Bank, National Association",
       "First Citizens Bank & Trust Company", "JPMorgan Chase Bank, National Association")
NAICS = {"722330": "Mobile food services", "541613": "Marketing consulting", "812112": "Beauty salons",
         "561730": "Landscaping", "541611": "Management consulting", "445291": "Baked goods stores",
         "448120": "Women's clothing stores", "621610": "Home health care", "812111": "Barber shops",
         "512110": "Motion picture production", "611710": "Educational support"}


def write(name, cols, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
q = lambda s, *a: con.execute(s, list(a)).fetchall()
con.execute("""create temp view loc as select *, LoanStatus='Charged Off' co from ppp where is_local""")

# 1. Implied-income histogram, focus counties, $90k-$99.8k, $50 bins, non-round incomes only
#    (same eligibility rule as ppp_templates.py: round amounts, caps, human-round incomes excluded).
sys.path.insert(0, str(Path(__file__).parent))
from ppp_templates import human_round
rows = q("select inc, amt from loc where amt < 150000 and inc between 90000 and 99799.99")
bins = {}
for inc, amt in rows:
    if abs(amt - round(amt / 500) * 500) <= 2 or human_round(inc):
        continue
    b = int(inc // 50 * 50)
    bins[b] = bins.get(b, 0) + 1
write("income_hist", ["income_bin", "loans", "series"],
      [(b, bins.get(b, 0), "Template $96,700" if b <= TEMPLATE < b + 50 else "Other incomes")
       for b in range(90000, 99800, 50)])

# 2. The $96,700 template: headline figures (focus counties + statewide)
# Trendsetter loans reconciled to DOJ's total from the case documents (outputs/case_docs_loans.csv, high confidence).
TS = [r["cand_loan_number"] for r in csv.DictReader(open(ROOT / "outputs" / "case_docs_loans.csv"))
      if r["case"].startswith("Trendsetter") and r["match_confidence"] == "high" and r["cand_loan_number"]]
con.execute(f"create temp view t as select p.* , p.LoanStatus='Charged Off' co from ppp p join template_loans using (LoanNumber) where template_loans.income={TEMPLATE}")
loc_n, loc_people, loc_dollars, loc_co, tri, naics72, solo = q("""select count(*), count(distinct nname), sum(amt), avg(co::int),
    avg((ProjectState='SC')::int), avg((NAICSCode like '72%')::int), avg(is_solo::int) from t where is_local""")[0]
state_n = q("select count(*) from t")[0][0]
base_co = q("select avg(co::int) from loc where is_solo and year(dt)=2021")[0][0]
exp = q(f"select expected from templates where income={TEMPLATE}")[0][0]
write("template_96700", ["metric", "value"], [
    ("Loans in focus counties", loc_n), ("Distinct borrower names", loc_people), ("Dollars", round(loc_dollars)),
    ("Loans statewide (SC+NC)", state_n), ("Loans expected statewide at this income by chance", round(exp)),
    ("Share in Charleston tri-county", round(tri, 3)), ("Share claiming NAICS 72", round(naics72, 3)),
    ("Share one-person businesses", round(solo, 3)), ("Charged off", round(loc_co, 3)),
    ("Charged off, all 2021 one-person loans", round(base_co, 3)),
    ("PPP loans DOJ attributes to Operation Trendsetter", 12),
    ("Trendsetter PPP loans reconciled from case records", len(TS)),
    ("of which carry this template", q("select count(*) from template_loans where income=? and LoanNumber in (select unnest(?))", TEMPLATE, TS)[0][0]),
    ("Local template loans outside the Trendsetter case", loc_n - q("select count(*) from template_loans where income=? and LoanNumber in (select unnest(?))", TEMPLATE, TS)[0][0])])
write("template_weekly", ["week", "loans"],
      [(str(w)[:10], n) for w, n in q("select date_trunc('week', dt) w, count(*) from t where is_local group by 1 order by 1")])

# 3. Lender group x period cap share (one-person loans, focus counties)
grp = f"""case when OriginatingLender in {BIG} then 'Big banks' when OriginatingLender in {tuple(sorted(FINTECH))}
          then 'Fintech-channel lenders' else 'All other lenders' end"""
per = "case when year(dt)=2020 then '2020' when dt < date '2021-03-03' then '2021, before rule change' else '2021, after rule change' end"
write("lender_period", ["lender_group", "period", "one_person_loans", "at_max", "max_share"],
      [r[:4] + (round(r[3] / r[2], 3),) for r in q(f"""select {grp} g, {per} p, count(*) n,
          count(*) filter (where amt between 20000 and 20834 and try_cast(JobsReported as double) <= 1) k
          from loc where is_solo group by all order by g, p""")])

# 4. Geographically concentrated templates statewide
el = dict(q("""select ProjectState||' '||ProjectCountyName, count(*) from ppp group by 1"""))
tot = sum(el.values())
trows = []
for inc, n, co, naics in q("select income, n, charged_off, top_naics from templates order by p"):
    (cty, k), = q("""select p.ProjectState||' '||p.ProjectCountyName c, count(*) k from ppp p join template_loans tl using (LoanNumber)
                     where tl.income=? group by 1 order by 2 desc limit 1""", inc)
    conc = (k / n) / (el[cty] / tot)
    if k >= 10 and conc >= 9:
        st, county = cty.split(" ", 1)
        trows.append((round(inc), n, f"{county.title()}, {st}", k, round(conc, 1), round(co, 3), NAICS.get(naics, naics)))
trows.sort(key=lambda r: -r[4])
write("templates_statewide", ["income", "loans", "top_county", "top_county_loans", "concentration", "charged_off", "top_industry"], trows)

# 5. Burst proxy check (focus counties)
bs, _ = bursts(con)
def rate(loans):
    if not loans:
        return 0, 0
    r = q("select count(*), avg((LoanStatus='Charged Off')::int) from ppp where LoanNumber in (select unnest(?))", loans)[0]
    return r[0], round(r[1], 3)
low21 = [l for b in bs if b["div"] < 0.5 and b["wk"].year == 2021 for l in b["loans"]]
high21 = [l for b in bs if b["div"] >= 0.5 and b["wk"].year == 2021 for l in b["loans"]]
lowall = [l for b in bs if b["div"] < 0.5 for l in b["loans"]]
cap_lenders = ('Harvest Small Business Finance, LLC', 'BSD Capital, LLC dba Lendistry', 'Fountainhead SBF LLC',
               'Cross River Bank', 'Kabbage, Inc.', 'Prestamos CDFI, LLC')
cap_out = q(f"""select count(*), avg((LoanStatus='Charged Off')::int) from loc where is_solo and year(dt)=2021 and inc between 99900 and 100100
               and OriginatingLender in {cap_lenders} and LoanNumber not in (select unnest(?))""", lowall)[0]
cap_in = q(f"""select count(*), avg((LoanStatus='Charged Off')::int) from loc where is_solo and year(dt)=2021 and inc between 99900 and 100100
              and LoanNumber in (select unnest(?))""", lowall)[0]
base = q("select count(*), avg(co::int) from loc where is_solo and year(dt)=2021")[0]
write("burst_check", ["comparison", "group", "loans", "charged_off"], [
    ("All 2021 bursts", "Low income diversity", *rate(low21)),
    ("All 2021 bursts", "High income diversity", *rate(high21)),
    ("All 2021 bursts", "All 2021 one-person loans", base[0], round(base[1], 3)),
    ("At-cap loans, same lenders", "Inside low-diversity bursts", cap_in[0], round(cap_in[1], 3)),
    ("At-cap loans, same lenders", "Outside bursts", cap_out[0], round(cap_out[1], 3))])

# 6. Double-dip tiers (focus counties)
write("double_dips", ["tier", "what", "identities", "dollars", "forgiven"], [
    (t, d, *r) for t, d in [("dup_draw_t1", "Same business type, amounts within 5%"),
                            ("dup_draw_t2", "Same business type, different amounts"),
                            ("dup_draw_t3", "Different business types (may be separate entities)")]
    for r in q("""select count(distinct (nname, naddr, zip5, ProcessingMethod)), round(sum(amt)),
                  round(sum(coalesce(try_cast(nullif(ForgivenessAmount,'') as double),0)))
                  from loc join flags using (LoanNumber) where flag=?""", t)])

# 7. Screen validation against Charleston-area D.S.C. cases (strong + co-defendant matches on focus-county loans)
cases = q("""select m."case", list(distinct m.loan) from ak_matches m join ppp p on p.LoanNumber=m.loan
             where m.tier<>'weak' and p.is_local group by 1""")
n_loans = q("select count(*) from loc")[0][0]
srows = []
for flag, desc in FLAG_DESC.items():
    caught = sum(1 for _, loans in cases if q("select count(*) from flags where flag=? and LoanNumber in (select unnest(?))", flag, loans)[0][0])
    base_rate = q("select count(*) from flags where flag=?", flag)[0][0] / n_loans
    srows.append((flag, desc, caught, len(cases), round(base_rate, 4)))
write("screen_validation", ["screen", "what_it_flags", "cases_caught", "cases", "loan_base_rate"], srows)

# 8. A prosecuted cap-amount ring's towns vs rest of SC (the blind spot)
write("blind_spot", ["area", "one_person_loans", "at_max_share", "charged_off", "forgiven"], [
    r[:2] + tuple(round(x, 3) for x in r[2:]) for r in q("""select case when upper(BorrowerCity) in ('KINGSTREE','HEMINGWAY','JOHNSONVILLE')
        then 'Kingstree, Hemingway, Johnsonville' else 'Rest of South Carolina' end a, count(*),
        avg((amt between 20000 and 20834)::int), avg((LoanStatus='Charged Off')::int), avg((ForgivenessAmount<>'')::int)
        from ppp where is_solo and BorrowerState='SC' group by 1 order by 1""")])
