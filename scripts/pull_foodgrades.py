"""Pull mobile food unit (food truck) inspections for the Charleston tri-county from SC Food Grades.

Source: the public Food Grades search (apps.dhec.sc.gov/Environment/FoodGrades), run by SC DPH for
the SC Department of Agriculture. Its Advanced search returns every inspection matching a facility
type, county and date range. Mobile food units are facility type 204. The site's records start on
2021-08-24, so this cannot show whether a unit was permitted before then.

Each row is one inspection: establishment name, street, city, grade, date, type (Permit = the
pre-permit inspection, Routine, Follow-Up, ...) and a link to the inspection PDF. Names are business
names as permitted. Some are personal names, so the output stays in data/raw/ (gitignored).

Polite by design: one request per county-year, 3 s apart, generic User-Agent. Raw HTML is cached;
re-running only fetches what's missing.

Usage: python3 scripts/pull_foodgrades.py      -> data/raw/foodgrades/mfu_inspections.csv
"""
import csv, datetime, html, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "foodgrades"
URL = "https://apps.dhec.sc.gov/Environment/FoodGrades/rate.aspx"
COUNTIES = {"08": "BERKELEY", "10": "CHARLESTON", "18": "DORCHESTER"}
MOBILE = "204"
FIRST = datetime.date(2021, 8, 1)  # site data starts 2021-08-24
UA = "Mozilla/5.0 (compatible; public-records research script)"


def fetch(cy, year):
    path = OUT / f"html/mfu_{cy}_{year}.html"
    if path.exists() and path.stat().st_size > 0:
        return path.read_text(encoding="utf-8", errors="replace"), False
    sd = max(FIRST, datetime.date(year, 1, 1))
    ed = min(datetime.date.today(), datetime.date(year, 12, 31))
    q = dict(fn="", pg="", ft=MOBILE, aa="", ci="", cy=cy,
             sd=sd.strftime("%m/%d/%Y"), ed=ed.strftime("%m/%d/%Y"))
    req = urllib.request.Request(f"{URL}?{urllib.parse.urlencode(q)}", headers={
        "User-Agent": UA, "Referer": "https://apps.dhec.sc.gov/Environment/FoodGrades/"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read().decode("utf-8", errors="replace")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return body, True


def parse(body):
    tb = body.find("<tbody>")
    if tb < 0:
        return []
    rows = re.findall(r"<tr valign='top'>(.*?)(?=<tr valign='top'>|</tbody>)", body[tb:], re.S)
    out = []
    for r in rows:
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<td\b[^>]*>(.*?)</td>", r, re.S)]
        if len(cells) < 6:
            continue
        pdf = re.findall(r"href=['\"]([^'\"]+\.pdf)['\"]", r, re.I)
        out.append(dict(establishment=cells[0], street=cells[1], city=cells[2], grade=cells[3],
                        date=cells[4], type=cells[5], pdf=pdf[0] if pdf else ""))
    return out


def main():
    rows = []
    for cy, county in COUNTIES.items():
        for year in range(FIRST.year, datetime.date.today().year + 1):
            body, fetched = fetch(cy, year)
            recs = parse(body)
            for x in recs:
                x["county"] = county
            rows += recs
            print(f"{county:<11} {year}: {len(recs):>5} inspections{'' if fetched else ' (cached)'}")
            if fetched:
                time.sleep(3)
    seen, uniq = set(), []
    for x in rows:  # county-year windows don't overlap, but guard against repeats anyway
        k = (x["establishment"], x["street"], x["date"], x["type"], x["pdf"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    path = OUT / "mfu_inspections.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["county", "establishment", "street", "city", "grade", "date", "type", "pdf"])
        w.writeheader()
        w.writerows(uniq)
    est = {(x["establishment"], x["street"], x["city"]) for x in uniq}
    dates = sorted(x["date"] for x in uniq)
    print(f"\n{len(uniq):,} inspections of {len(est):,} distinct establishment+address, "
          f"{dates[0] if dates else '-'} .. {dates[-1] if dates else '-'} -> {path}")


if __name__ == "__main__":
    sys.exit(main())
