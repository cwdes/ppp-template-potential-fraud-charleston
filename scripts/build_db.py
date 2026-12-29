"""Build data/ledger.duckdb: every dataset in one place, normalized and joinable by SQL.

Tables
  ppp          every loan (statewide SC+NC extract if present, else the local one), plus normalized
               name/address/zip, amount, date, implied income, is_solo, is_local (focus county)
  flags        (LoanNumber, flag) long format: every screen in ppp_flags.py, run over the local loans
  templates    application templates found by ppp_templates.py (statewide scope) + loan membership
  answer_key   DOJ defendants from outputs/answer_key_*.csv (gitignored; names individuals)
  ak_matches   outputs/answer_key_matches.csv
  parcels      data/raw/parcels_*.csv if present (land use by normalized situs address)

The DB is gitignored (contains names). Rebuild any time:  .venv/bin/python scripts/build_db.py
"""
import csv, datetime, glob, sys
from pathlib import Path
import duckdb, pyarrow as pa

sys.path.insert(0, str(Path(__file__).parent))
from ppp_common import SOLO, load, amt, norm_addr, norm_name
from ppp_flags import flags
from ppp_templates import templates, implied_income

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT, DB = ROOT / "data" / "raw", ROOT / "outputs", ROOT / "data" / "ledger.duckdb"
LOCAL = {("SC", "CHARLESTON"), ("SC", "BERKELEY"), ("SC", "DORCHESTER"), ("NC", "MECKLENBURG")}


def arrow(rows, extra):
    cols = list(rows[0].keys()) + list(extra)
    return pa.table({c: [r.get(c) for r in rows] for c in cols})


def main():
    src = RAW / "ppp_scnc_240930.csv"
    src = src if src.exists() else RAW / "ppp_local_240930.csv"
    print(f"loading {src.name}")
    rows = load(src)
    for r in rows:
        r["nname"] = norm_name(r["BorrowerName"])
        r["naddr"] = norm_addr(r["BorrowerAddress"])
        r["zip5"] = r["BorrowerZip"][:5]
        r["amt"] = amt(r)
        r["dt"] = datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date()
        r["inc"] = round(implied_income(r), 2)
        r["is_solo"] = r["BusinessType"] in SOLO
        r["is_local"] = (r["ProjectState"].strip(), r["ProjectCountyName"].strip().upper()) in LOCAL
    tmp = DB.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    con = duckdb.connect(str(tmp))
    con.register("t", arrow(rows, []))
    con.execute("create table ppp as select * from t")
    con.unregister("t")
    print(f"ppp: {len(rows):,} loans ({sum(r['is_local'] for r in rows):,} local)")

    local = [r for r in rows if r["is_local"]]
    fl = flags(local)
    con.execute("create table flags (LoanNumber varchar, flag varchar)")
    con.executemany("insert into flags values (?, ?)", [(l, f) for l, s in fl.items() for f in s])

    ts, member = templates(rows)
    con.execute("""create table templates (income double, n int, expected double, p double, people int, lenders int,
        top_lender varchar, top_county varchar, top_naics varchar, solo_share double, charged_off double, d0 date, d1 date)""")
    con.executemany("insert into templates values (?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        (t["income"], t["n"], t["expected"], t["p"], t["people"], t["lenders"], t["top_lender"][0],
         " ".join(t["top_county"][0]), t["top_naics"][0], t["solo_share"], t["charged_off"], t["d0"], t["d1"]) for t in ts])
    con.execute("create table template_loans (LoanNumber varchar, income double)")
    con.executemany("insert into template_loans values (?, ?)", list(member.items()))
    print(f"templates: {len(ts)} ({len(member):,} loans)")

    for name, pattern in [("answer_key", "answer_key_[!m]*.csv"), ("ak_matches", "answer_key_matches.csv"),
                          ("parcels", None)]:
        files = sorted(glob.glob(str(OUT / pattern))) if pattern else sorted(glob.glob(str(RAW / "parcels_*.csv")))
        if files:
            con.execute(f"create table {name} as select * from read_csv([{','.join(repr(f) for f in files)}], "
                        "all_varchar=true, union_by_name=true, filename=true, quote='\"', escape='\"')")
            print(f"{name}: {con.execute(f'select count(*) from {name}').fetchone()[0]:,} rows from {len(files)} file(s)")
    con.close()
    tmp.replace(DB)
    print(f"wrote {DB.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
