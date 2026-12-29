"""Tests for scripts/load_county_licenses.py on synthetic rows (no real records)."""
import csv, datetime, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import load_county_licenses as lc


def lic_row(**kw):
    r = {c: "" for c in lc.COLUMNS}
    r.update({"Internal ID": "1", "Date": "3/2/2021", "Name": "123456 ACME WIDGETS LLC", "Address 1": "100 Main Street",
              "City": "CHARLESTON", "State": "South Carolina", "Postal Code": "29401", "Type": "License",
              "License Type": "Business License", "Transaction Number": "LIC000001", "License Status": "Active/Open",
              "Business Type/NAICS": "Mobile Food Services - 722330",
              "Jurisdiction": "Charleston County (Parent) : Charleston County", "Company Type": "LLC"})
    r.update(kw)
    return r


def loan(n, name, addr, zip_="29401", naics="722330", date="03/15/2021", btype="Sole Proprietorship", county="CHARLESTON"):
    return lc.prep_loan({"LoanNumber": n, "BorrowerName": name, "BorrowerAddress": addr, "BorrowerZip": zip_,
                         "NAICSCode": naics, "DateApproved": date, "BusinessType": btype,
                         "ProjectState": "SC", "ProjectCountyName": county})


def write_csv(rows, extra=None):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(lc.COLUMNS)
    for r in rows:
        w.writerow([r[c] for c in lc.COLUMNS])
    if extra:
        f.write(extra)
    f.close()
    return f.name


class Cleaning(unittest.TestCase):
    def test_clean_name(self):
        self.assertEqual(lc.clean_name("123456 ACME WIDGETS LLC"), "ACME WIDGETS LLC")
        self.assertEqual(lc.clean_name("654321 1200 HARBOR VILLA"), "1200 HARBOR VILLA")
        self.assertEqual(lc.clean_name("3 BROTHERS GRILL"), "3 BROTHERS GRILL")

    def test_naics(self):
        self.assertEqual(lc.parse_naics("Mobile Food Services - 722330"), "722330")
        self.assertEqual(lc.parse_naics("Lessors Of Residential Buildings And Dwellings - 531110 Rate Class 7"), "531110")
        self.assertEqual(lc.parse_naics("Cosmetics, Beauty Supplies, and Perfume Retailers  - 456120"), "456120")
        self.assertEqual(lc.parse_naics("no code"), "")

    def test_date_zip(self):
        self.assertEqual(lc.parse_date("1/1/2019"), datetime.date(2019, 1, 1))
        self.assertEqual(lc.parse_date("03/02/2021 00:00"), datetime.date(2021, 3, 2))
        self.assertIsNone(lc.parse_date(""))
        self.assertEqual(lc.zip5("29406-1234"), "29406")
        self.assertEqual(lc.zip5("294061234"), "29406")
        self.assertEqual(lc.zip5("294"), "")

    def test_street(self):
        self.assertEqual(lc.norm_street("4100 Example Ave Suite 2"), ("4100 EXAMPLE AVE", "2"))
        self.assertEqual(lc.norm_street("4100 EXAMPLE AVENUE STE 2"), ("4100 EXAMPLE AVE", "2"))
        self.assertEqual(lc.norm_street("10 North Main Street, Apt. #04"), ("10 N MAIN ST", "4"))
        self.assertEqual(lc.norm_street("10001 US Highway 99"), ("10001 HWY 99", ""))
        self.assertEqual(lc.norm_street("12 Oak Dr # B"), ("12 OAK DR", "B"))
        self.assertEqual(lc.norm_street("PO Box 8"), ("", ""))
        self.assertEqual(lc.norm_street("P.O. BOX 12"), ("", ""))
        self.assertEqual(lc.norm_street("N/A"), ("", ""))

    def test_name_sim(self):
        self.assertEqual(lc.name_sim("ACME WIDGETS LLC", "Acme Widgets, Inc."), 1.0)
        self.assertEqual(lc.name_sim("ACME WIDGETS", "ZENITH CATERING"), 0.0)
        self.assertEqual(lc.name_sim("", "ACME"), 0.0)


class Loading(unittest.TestCase):
    def test_load_quoted_and_malformed(self):
        p = write_csv([lic_row(**{"Business Type/NAICS": "Hair, Nail, And Skin Care Services - 812110",
                                  "Mailing Address (Source from Customer)": "ACME 100 MAIN ST CHARLES..."})],
                      extra="2,1/1/2019,too,short\n\n")
        rows, bad = lc.load_licenses(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(bad, 1)
        r = rows[0]
        self.assertEqual(r["name"], "ACME WIDGETS LLC")
        self.assertEqual(r["naics"], "812110")
        self.assertEqual((r["street"], r["unit"], r["zip"]), ("100 MAIN ST", "", "29401"))
        self.assertEqual(r["jurisdiction"], "Charleston County")
        self.assertEqual(r["date"], datetime.date(2021, 3, 2))

    def test_bad_header(self):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        f.write("a,b,c\n1,2,3\n")
        f.close()
        with self.assertRaises(ValueError):
            lc.load_licenses(f.name)


class Matching(unittest.TestCase):
    def setUp(self):
        p = write_csv([
            lic_row(),
            lic_row(**{"Internal ID": "2", "Name": "223344 ZENITH CATERING", "Address 1": "200 King St Suite 5"}),
            lic_row(**{"Internal ID": "3", "Name": "223345 ORBIT DESIGN", "Address 1": "200 King St Suite 5"}),
            lic_row(**{"Internal ID": "4", "Name": "223346 HARBOR NAILS", "Address 1": "300 Sample St Unit 1"}),
            lic_row(**{"Internal ID": "5", "Name": "223347 ACME WIDGETS LLC", "Address 1": "999 Elsewhere Rd"}),
        ])
        self.lics, _ = lc.load_licenses(p)

    def test_tiers_and_no_name_only(self):
        loans = [loan("1", "ACME WIDGETS", "100 MAIN ST"),          # address + name
                 loan("2", "PERSON PLACEHOLDER", "200 KING STREET"),  # address only, two licensees
                 loan("3", "HARBOR NAILS", "300 SAMPLE ST UNIT 2"),       # different unit
                 loan("4", "ACME WIDGETS", "1 NOWHERE LN"),            # name only: must not match
                 loan("5", "ACME WIDGETS", "100 MAIN ST", zip_="29492")]  # wrong ZIP
        pairs = lc.match(self.lics, loans)
        best = lc.best_pairs(pairs)
        self.assertEqual(lc.tier(best["1"]), "address_name")
        self.assertEqual(lc.tier(best["2"]), "address_only")
        self.assertEqual(lc.tier(best["3"]), "different_unit")
        self.assertNotIn("4", best)
        self.assertNotIn("5", best)
        shapes = lc.address_shapes(pairs)
        self.assertEqual(shapes["200 KING ST", "29401"][0], "1 borrower : many licensees")
        self.assertEqual(shapes["100 MAIN ST", "29401"][0], "1:1")
        self.assertNotIn(("300 SAMPLE ST", "29401"), shapes)

    def test_many_to_many(self):
        loans = [loan("1", "SUNRISE TRUCK", "200 King St"), loan("2", "MOONLIGHT TRUCK", "200 King St")]
        shapes = lc.address_shapes(lc.match(self.lics, loans))
        self.assertEqual(shapes["200 KING ST", "29401"][0], "many : many")

    def test_report_runs(self):
        loans = [loan("1", "ACME WIDGETS", "100 MAIN ST"), loan("2", "OTHER CO", "1 NOWHERE LN", btype="Corporation")]
        pairs = lc.match(self.lics, loans)
        lines = lc.report(self.lics, 0, loans, pairs, {"1": {"template", "max_loan"}}, False)
        text = "\n".join(lines)
        self.assertIn("Screening only", text)
        self.assertIn("burst group skipped", text)
        row = next(l for l in lines if l.strip().startswith("template") and "all" in l.split()[1])
        self.assertIn("100.0%", row)


class Helpers(unittest.TestCase):
    def test_naics_agreement(self):
        self.assertEqual(lc.naics_agreement("722330", "722330"), "same 6-digit")
        self.assertEqual(lc.naics_agreement("722330", "722320"), "same 4-digit")
        self.assertEqual(lc.naics_agreement("722330", "721199"), "same sector (2-digit)")
        self.assertEqual(lc.naics_agreement("722330", "812112"), "different")
        self.assertEqual(lc.naics_agreement("", "812112"), "missing")

    def test_timing(self):
        d = datetime.date(2021, 3, 15)
        self.assertEqual(lc.timing(datetime.date(2019, 1, 1), d), "licence >1y before loan")
        self.assertEqual(lc.timing(datetime.date(2021, 3, 1), d), "licence 0-365d before loan")
        self.assertEqual(lc.timing(datetime.date(2021, 4, 1), d), "licence 1-90d after loan")
        self.assertEqual(lc.timing(datetime.date(2021, 12, 1), d), "licence >90d after loan")
        self.assertEqual(lc.timing(None, d), "date missing")


if __name__ == "__main__":
    unittest.main()
