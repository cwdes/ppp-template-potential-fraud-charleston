"""Tests for scripts/load_nchas_licenses.py on a synthetic workbook (no real records)."""
import datetime, sys, tempfile, unittest, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import load_nchas_licenses as nc

HEADERS = ["Date", "Name", "Address 1", "City", "State", "License Status", "Business Type/NAICS"]
ROWS = [["44256", "ACME WIDGETS LLC", "100 Main Street", "N. Charleston", "South Carolina", "Active/Open", "Mobile Food Services - 722330"],
        ["43466", "ZENITH CATERING", "11001 Sample Rd", "Summerville", "South Carolina", "Closed", "Caterers - 722320"]]


def write_xlsx(headers, rows):
    strings = []
    def cell(ref, v):
        if v.isdigit():
            return f'<c r="{ref}"><v>{v}</v></c>'
        strings.append(v)
        return f'<c r="{ref}" t="s"><v>{len(strings) - 1}</v></c>'
    xml_rows = []
    for i, r in enumerate([headers] + rows):
        cells = "".join(cell(f"{chr(65 + j)}{i + 1}", v) for j, v in enumerate(r))
        xml_rows.append(f'<row r="{i + 1}">{cells}</row>')
    m = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    r = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    sst = "".join(f"<si><t>{s}</t></si>" for s in strings)
    f = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    f.close()
    with zipfile.ZipFile(f.name, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {m} {r}><sheets><sheet name="S1" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f"<sst {m}>{sst}</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {m}><sheetData>{''.join(xml_rows)}</sheetData></worksheet>")
    return f.name


class Reading(unittest.TestCase):
    def test_read_and_detect(self):
        sheets = nc.read_xlsx(write_xlsx(HEADERS, ROWS))
        self.assertEqual(len(sheets), 1)
        name, rows = sheets[0]
        self.assertEqual(rows[0], HEADERS)
        self.assertEqual(rows[1][2], "100 Main Street")
        cols = nc.detect(rows[0])
        self.assertEqual((cols["address"], cols["city"], cols["name"], cols["date"], cols["zip"]), (2, 3, 1, 0, None))
        lics = nc.records(rows[0], rows[1:], cols)
        self.assertEqual(lics[0]["date"], datetime.date(2021, 3, 1))
        self.assertEqual((lics[0]["street"], lics[0]["city"], lics[0]["naics"]), ("100 MAIN ST", "NORTH CHARLESTON", "722330"))
        self.assertEqual(lics[1]["zip"], "")  # a 5-digit house number is not a ZIP

    def test_helpers(self):
        self.assertEqual(nc.col_index("A1"), 0)
        self.assertEqual(nc.col_index("AB7"), 27)
        self.assertIsNone(nc.excel_date("12"))
        self.assertEqual(nc.zip_from_text("1 Oak Dr, North Charleston, SC 29405"), "29405")
        self.assertEqual(nc.zip_from_text("11001 Sample Rd"), "")
        self.assertEqual(nc.split_full_address("1 Oak Dr, North Charleston, SC 29405"), "1 OAK DR")
        self.assertEqual(nc.norm_city("No. Chas"), "NORTH CHARLESTON")


class Matching(unittest.TestCase):
    def test_street_city_key_no_name_only(self):
        sheets = nc.read_xlsx(write_xlsx(HEADERS, ROWS))
        rows = sheets[0][1]
        lics = nc.records(rows[0], rows[1:], nc.detect(rows[0]))
        mk = lambda n, name, addr: nc.lc.prep_loan({"LoanNumber": n, "BorrowerName": name, "BorrowerAddress": addr,
                                                    "BorrowerZip": "29405", "NAICSCode": "722330", "DateApproved": "03/15/2021",
                                                    "BusinessType": "Sole Proprietorship", "ProjectState": "SC",
                                                    "ProjectCountyName": "CHARLESTON"})
        loans = [mk("1", "ACME WIDGETS", "100 MAIN ST"), mk("2", "ACME WIDGETS", "9 ELSEWHERE RD"), mk("3", "X", "100 MAIN ST")]
        lics, loans, key = nc.keyed(lics, loans, ["NORTH CHARLESTON", "NORTH CHARLESTON", "CHARLESTON"])
        self.assertEqual(key, "street + city")
        best = nc.lc.best_pairs(nc.lc.match(lics, loans))
        self.assertEqual(nc.lc.tier(best["1"]), "address_name")
        self.assertNotIn("2", best)  # same name, other address
        self.assertNotIn("3", best)  # same street, other city
        self.assertEqual(loans[0]["zip5"], "29405")


if __name__ == "__main__":
    unittest.main()
