"""Burst detector: many one-person loans in one (county, NAICS, lender, week) cell, beyond what that
lender's weekly volume and the county's industry mix predict.

Catches preparers who vary the dollar figures (which the template detector misses) but still push a
batch of look-alike applications through one channel at once. Innocent bursts exist (first-round
processing waves, a lender's default NAICS code, gig-driver application waves) and tend to have many
distinct incomes. So each burst also gets an income-diversity score (distinct $25 income bins / loans).

Proxy check: charge-off (neither repaid nor forgiven) is a noisy stand-in for fraud. If low-diversity
bursts charge off more than high-diversity bursts and the baseline, the signal tracks something real.

Usage: .venv/bin/python scripts/ppp_bursts.py [--all]   (default: focus counties only; reads data/ledger.duckdb)
"""
import math, sys
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
LOCAL_ONLY = "--all" not in sys.argv
LOW_DIV = 0.5


def poisson_sf(n, lam):
    lt = -lam + n * math.log(lam) - math.lgamma(n + 1)
    s, t, k = 0.0, math.exp(lt), n
    while t > 1e-300 and k < n + 5000:
        s += t
        k += 1
        t *= lam / k
    return s


def bursts(con, local_only=True, min_n=8, alpha=0.01):
    scope = "and is_local" if local_only else ""
    con.execute(f"create or replace temp table solo as select *, date_trunc('week', dt) wk from ppp where is_solo {scope}")
    con.execute("""create or replace temp table cell as select ProjectState st, ProjectCountyName c, NAICSCode naics,
        OriginatingLender lender, wk, count(*) n, count(distinct nname) people,
        count(*) filter (where LoanStatus='Charged Off') co, count(distinct round(inc/25)) dist_inc,
        median(inc) med_inc, list(LoanNumber) loans from solo group by all""")
    con.execute("create or replace temp table clw as select ProjectState st, ProjectCountyName c, OriginatingLender lender, wk, count(*) clw from solo group by all")
    con.execute("create or replace temp table cn0 as select ProjectState st, ProjectCountyName c, NAICSCode naics, count(*) k from solo group by all")
    con.execute("create or replace temp table cn as select st, c, naics, k*1.0/sum(k) over (partition by st, c) nshare from cn0")
    total_cells = con.execute("select count(*) from cell").fetchone()[0]
    res = con.execute(f"""select cell.*, clw.clw*cn.nshare expected from cell join clw using (st,c,lender,wk)
        join cn using (st,c,naics) where n >= {min_n}""")
    cols = [d[0] for d in res.description]
    out = []
    for r in res.fetchall():
        d = dict(zip(cols, r))
        d["p"] = poisson_sf(d["n"], max(d["expected"], 0.1))
        d["div"] = d["dist_inc"] / d["n"]
        if d["p"] < alpha / total_cells:
            out.append(d)
    out.sort(key=lambda d: d["p"])
    return out, total_cells


if __name__ == "__main__":
    con = duckdb.connect(str(ROOT / "data" / "ledger.duckdb"), read_only=True)
    bs, total = bursts(con, LOCAL_ONLY)
    base = dict(con.execute(f"""select year(dt), avg(case when LoanStatus='Charged Off' then 1.0 else 0 end)
        from ppp where is_solo {'and is_local' if LOCAL_ONLY else ''} group by 1""").fetchall())
    print(f"Scope: {'focus counties' if LOCAL_ONLY else 'all SC+NC'}. Cells: {total:,}; significant bursts (Bonferroni 0.01): {len(bs)}")
    print("Baseline one-person charge-off: " + ", ".join(f"{y} {v:.1%}" for y, v in sorted(base.items())))
    print("\nProxy check: charge-off rate of loans in bursts, by income diversity and year")
    for y in (2020, 2021):
        for lo, hi, lab in ((0, LOW_DIV, f"low diversity (<{LOW_DIV})"), (LOW_DIV, 1.01, "high diversity")):
            g = [b for b in bs if b["wk"].year == y and lo <= b["div"] < hi]
            n, co = sum(b["n"] for b in g), sum(b["co"] for b in g)
            if n:
                print(f"  {y} {lab:22s} bursts={len(g):<4} loans={n:<6} charged off {co / n:.1%}  (baseline {base[y]:.1%}, ratio {co / n / base[y]:.1f}x)")
    print("\nLow-diversity bursts (the preparer-like ones):")
    for b in [b for b in bs if b["div"] < LOW_DIV][:30]:
        print(f"  p={b['p']:.0e} {b['st']} {b['c'][:11]:11s} NAICS {b['naics'] or '(blank)':6s} {b['lender'][:26]:26s} wk {str(b['wk'])[:10]} "
              f"n={b['n']:<3} exp={b['expected']:<5.1f} div={b['div']:.2f} med_inc={b['med_inc']:>8,.0f} chg_off={b['co']}/{b['n']}")
