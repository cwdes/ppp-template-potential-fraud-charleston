"""Aggregate JSON for the interactive version of the $96,700 write-up (web/). No names, no loan numbers.

  web/public/data/income.json    loans per $25 implied-income step, $0 to $100,000, with each step's neighbour average
  web/public/data/lenders.json   $96,700 loans and all one-person 2021 loans, by lender and area
  web/public/data/weeks.json     $96,700 loans and all PPP loans in the four counties, by week approved
  web/src/lib/fixtures.json      formula and round-figure examples; the TypeScript copies are tested against these

Every number comes from the functions behind the published findings. The output depends only on the input
data, so running it twice writes the same bytes, and a change in the files is a change in the findings.

Small counts: the SBA's file is public and names borrowers, so a $25 step holding 1 to 4 loans is written as
null ("1 to 4") and not as its count. Neighbour averages are rounded to 0.1: unrounded, the difference
between two adjoining averages would give the hidden counts away.

Usage: .venv/bin/python scripts/export_web.py [--check]    (--check writes nothing; exits 1 if files differ)
"""
import collections, datetime, json, sys
from pathlib import Path

import duckdb

import ppp_templates as pt
import template_detector_recheck as tr
import template_platform_check as pc
from make_figures import TEMPLATE, bin_counts, hero_stats, spike_data, weekly_data
from ppp_common import load

ROOT = Path(__file__).resolve().parent.parent
DATA, LIB = ROOT / "web" / "public" / "data", ROOT / "web" / "src" / "lib"
SCHEMA = 1            # raise it when the shape changes; the page refuses data it doesn't know
AS_OF = "2024-09-30"  # the SBA release these loans come from
TOP = 100000          # the last income shown: one person's pay counted up to $100,000
HIDE_UNDER = 5
FOUR = "All PPP loans in Charleston, Berkeley and Dorchester counties, SC, and Mecklenburg County, NC"


def hide(n):
    return None if 0 < n < HIDE_UNDER else n


def income(counts, stats):
    means = {b: m for b, m, _ in tr.neighbour_fits(counts)}  # $96,700 left out of other steps' neighbours
    steps = range(0, TOP + 1, pt.BIN)
    return dict(
        population=FOUR + "; amounts that imply a round income left out",
        step=pt.BIN, first=0, template=TEMPLATE, hiddenBelow=HIDE_UNDER,
        counts=[hide(counts.get(b, 0)) for b in steps],
        neighbours=[round(means[b], 1) if b in means else None for b in steps],
        # steps the round-figure filter mostly empties: a low count there says nothing
        mostlyFiltered=[b for b in steps if pt.eligible_share(b) < 0.5],
        summary=dict(loans=stats["n"], borrowers=stats["people"], dollars=round(stats["dollars"]),
                     stepsWithLoans=stats["bins"], nextBusiest=stats["runner_up"]))


def lenders(con):
    matched = pc.matched_ratios(con)
    rows = [dict(name=name, area=dict(loans=tl, template=tt), rest=dict(loans=rl, template=rt),
                 matchedRatio=round(matched[name][0], 1))
            for name, tl, tt, rl, rt in con.execute(pc.Q).fetchall()]
    rows.sort(key=lambda r: (r["name"] == "all other lenders", -r["area"]["template"] / r["area"]["loans"]))
    return dict(population="One-person PPP loans approved in 2021, South and North Carolina", rows=rows)


def weeks(rows, loans):
    """Both counts cover the same loans (all PPP loans in the four counties), so one divides into the other."""
    _, _, d0, d1 = weekly_data(rows, loans)
    in2021 = {r["LoanNumber"] for r in rows if r["DateApproved"].endswith("2021")}
    monday = lambda r: (lambda d: d - datetime.timedelta(days=d.weekday()))(
        datetime.datetime.strptime(r["DateApproved"], "%m/%d/%Y").date())
    every = collections.Counter(monday(r) for r in rows if r["LoanNumber"] in in2021)
    ours = collections.Counter(monday(r) for r in rows if r["LoanNumber"] in loans)
    # the program reopened in January 2021 and closed on May 31
    out, w = [], min(every)
    while w <= max(ours):
        out.append(dict(week=w.isoformat(), loans=every[w], template=ours[w]))
        w += datetime.timedelta(weeks=1)
    return dict(population=FOUR, firstApproved=d0.isoformat(), lastApproved=d1.isoformat(), rows=out)


def fixtures():
    draws = {"first": ("PPP", "812112"), "second": ("PPS", "812112"), "secondFood": ("PPS", "722330")}
    formula = []
    for name, (method, naics) in draws.items():
        for amount in (5000, 20145.83, 20146, 20833, 28204, 28204.17):
            r = dict(CurrentApprovalAmount=str(amount), ProcessingMethod=method, NAICSCode=naics)
            formula.append(dict(draw=name, amount=amount, income=round(pt.implied_income(r), 6)))
    incomes = (31200, 45760, 52000, 60000, 60011, 60009, 72800, 81234, 88400, 96690, 96700, 96710, 96725, 98775)
    return dict(formula=formula, round=[dict(income=i, round=pt.human_round(i)) for i in incomes])


def build():
    rows = load()
    found, _ = pt.templates(rows)
    t = next(x for x in found if x["income"] == TEMPLATE)
    counts = bin_counts(rows)
    con = duckdb.connect(str(pc.DB), read_only=True)
    head = dict(schema=SCHEMA, asOf=AS_OF)
    return {DATA / "income.json": head | income(counts, hero_stats(counts, t, rows)),
            DATA / "lenders.json": head | lenders(con),
            DATA / "weeks.json": head | weeks(rows, set(t["loans"])),
            LIB / "fixtures.json": fixtures()}


def check_published(files):
    """The figures in the write-up and on the page. A mismatch stops the export for a person to look at."""
    inc, len_, wk = (files[DATA / f"{n}.json"] for n in ("income", "lenders", "weeks"))
    at = TEMPLATE // pt.BIN
    s = inc["summary"]
    assert (s["loans"], s["borrowers"], s["stepsWithLoans"], s["nextBusiest"]) == (194, 140, 9024, 31), s
    assert round(s["dollars"] / 1e6, 1) == 4.3 and inc["counts"][at] == 194 and inc["neighbours"][at] == 8.0
    rate = lambda a: 1000 * a["template"] / a["loans"]
    got = [(r["name"], round(rate(r["area"]), 1), round(rate(r["area"]) / rate(r["rest"])), round(r["matchedRatio"]))
           for r in len_["rows"]]
    assert got == [("Fountainhead SBF", 80.0, 156, 14), ("Harvest SBF", 50.5, 61, 46), ("Lendistry", 38.5, 65, 24),
                   ("Benworth Capital", 36.5, 41, 33), ("all other lenders", 0.3, 1, 1)], got
    assert sum(r["template"] for r in wk["rows"]) == 194 and max(r["template"] for r in wk["rows"]) == 67
    assert (wk["firstApproved"], wk["lastApproved"]) == ("2021-02-19", "2021-05-29")


def check_private(files):
    text = json.dumps({p.name: d for p, d in files.items()})
    for field in ("Borrower", "Address", "LoanNumber", "Zip", "City"):
        assert field not in text, field
    assert not [n for n in files[DATA / "income.json"]["counts"] if n and n < HIDE_UNDER]


def main():
    files = build()
    check_published(files)
    check_private(files)
    stale = []
    for path, data in files.items():
        text = json.dumps(data, separators=(",", ":")) + "\n"
        if "--check" in sys.argv:
            if not path.exists() or path.read_text() != text:
                stale.append(path.name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"{path.relative_to(ROOT)}  {len(text):,} bytes")
    if stale:
        sys.exit("Out of date: " + ", ".join(stale))
    print("Matches the published figures; no small counts or borrower fields.")


if __name__ == "__main__":
    main()
