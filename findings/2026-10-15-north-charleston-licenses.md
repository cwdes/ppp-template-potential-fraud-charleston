# City of North Charleston new business licences x flagged PPP loans

> **Correction (2026-12-22):** the "template" group in this file is every locally significant income template, not the $96,700 template alone. Where the text says "111 one-person $96,700-template loans", read "111 one-person template loans". For $96,700 only, North Charleston ZIPs hold 79 one-person loans, with 19 address matches (24.1%) and 0 name-supported. The conclusions are unchanged. See `findings/2026-12-22-template-food-checks.md`.

**Status: screening only; run 2026-10-15. Result: mostly negative, with one weak signal.** The city's reply to 2026-FOIA-886 is a list of 4,113 *new* business licences issued 2019-2021. About two-thirds of its addresses were already in the Charleston County list (FOIA-2026-01693). In North Charleston ZIPs, the 111 one-person $96,700-template loans match a licensed address at the same rate as unflagged one-person loans (24.3% vs 24.0%). None of them has a name-supported match, and with only about 0.5 expected by chance, that zero says nothing. Flagged one-person loans as a whole match a little less often than unflagged ones (20.3% vs 24.0%). That difference is weak, and it comes mostly from the max-loan screen. Nothing here is a finding about any business or person. Loans are at most *flagged as statistically unusual* by earlier screens, and a licence match or non-match is context, not proof.

Source: City of North Charleston public records response to request 2026-FOIA-886 (request #5, sent 2026-10-08; file "FOIA 886.xlsx", kept gitignored under `data/raw/requests/city-of-north-charleston-sc-2026-foia-886/`). PPP loans: SBA PPP FOIA, local extract (`data/raw/ppp_local_240930.csv`). Script: `scripts/load_nchas_licenses.py`. Row-level pairs, which name businesses and people, are only in `outputs/nchas_license_matches.csv` (gitignored). The full summary is in `outputs/nchas_licenses_summary.txt`.

## Question

Do loans flagged by our screens hold a North Charleston city business licence at their address more or less often than unflagged loans? Most of the $96,700 template loans are in North Charleston ZIPs, and a business operating inside city limits needs a city licence. That made this the request most likely to test the template.

## What the city sent (counted from the delivered file)

One sheet, one header row, 4,113 data rows, 12 columns: Date, Name, Address 1, City, State, Type, License Type, Transaction Number, License Status, Business Type/NAICS, Jurisdiction, In/Out of Jurisdiction Classification. It is the same licensing-system export as the county list, with fewer columns. It has **no ZIP, mailing address, owner name, account number or expiry/closure date**, so items 1, 3, 4 (mailing) and 6 (renewal/expiry) of the request were not answered. The sheet's title says the list holds *new* business licences. A business licensed before 2019 and only renewed afterwards is probably not in it, which makes a non-match weaker still.

| | Rows |
|---|---|
| Total | 4,113 |
| Dated 2019 / 2020 / 2021 | 1,434 / 1,156 / 1,523 |
| Status Closed | 2,527 |
| Status Active/Open | 938 |
| Hold / Pending Renewal / Delinquent / Business License Audit / Accom VC | 410 / 110 / 81 / 45 / 2 |
| Licence type Business License | 3,428 |
| Hospitality / Contractor / Accommodations / Car Rental / Special Event | 327 / 268 / 70 / 15 / 5 |
| NAICS 722330 (mobile food services) | 253 |
| Address city North Charleston (any spelling) | 3,480 |
| Address city outside North Charleston (Charleston, Ladson, Summerville, out of state, ...) | 629 |

Every row is "In Jurisdiction" for the City of North Charleston (4,112 for the Charleston County part, 1 for the Dorchester County part). 4,076 rows have a parseable 6-digit NAICS code. The most common classes are miscellaneous retailers (459999, 354), independent artists and performers (711510, 283), mobile food services (722330, 253), general merchandise (455219, 205) and janitorial services (561720, 196). 3,857 distinct licensee names sit at 2,406 distinct street + city addresses.

**Overlap with the county list.** 1,648 of the 2,406 city addresses (68.5%) also appear among the county list's City of North Charleston rows (matched on street + city). Most of this delivery repeats what the county already sent.

## Method

- The script reads the xlsx with the standard library, profiles every sheet and finds the columns from the header text. Name-column values are never printed.
- **Match key: normalised street + city, not ZIP.** The file has no ZIP column, so the plan's "address plus ZIP" could not be applied as written. The loan side uses BorrowerCity. City spellings are normalised ("N. Charleston", "No Chas" → NORTH CHARLESTON). Street normalisation, unit handling and the tiers are the same tested rules as `load_county_licenses.py`: **address_name** (similar names, Jaccard ≥ 0.5), **address_only** (co-location, not identity), **different_unit** (not counted). There is **no name-only matching**.
- A city name covers a bigger area than a ZIP, but the key also needs the same house number and street. That keeps collisions rare. It does miss addresses whose postal city is written differently on the two sides (for example "Charleston" for a North Charleston street).
- Flag groups are the same as in the county write-up (`ppp_flags.py`, `ppp_templates.py`, `ppp_bursts.py`).
- The fair scope is loans in North Charleston ZIPs (29405, 29406, 29418, 29420), comparing flagged one-person loans with unflagged one-person loans. County-wide rates are confounded by geography, because flagged loans cluster in North Charleston and this list only covers North Charleston.

## Results

From `scripts/load_nchas_licenses.py`, run 2026-10-15 (exit 0). There are 7,126 loan-licence pairs on street + city: 161 address_name, 6,776 address_only and 189 different_unit. 1,636 loans have at least one pair. Taking each loan's strongest pair, 142 are address_name, 1,479 address_only and 15 different_unit.

**Loans in North Charleston ZIPs (5,011)**, unit-compatible street + city match:

| Group | Subset | Loans | Matched | Rate | Name-supported | Rate |
|---|---|---|---|---|---|---|
| all loans | all | 5,011 | 1,286 | 25.7% | 121 | 2.4% |
| unflagged | one-person | 1,338 | 321 | 24.0% | 6 | 0.4% |
| unflagged | other | 2,480 | 720 | 29.0% | 111 | 4.5% |
| any flag | one-person | 1,187 | 241 | 20.3% | 4 | 0.3% |
| max_loan | one-person | 1,131 | 226 | 20.0% | 3 | 0.3% |
| template | one-person | 111 | 27 | 24.3% | 0 | 0.0% |
| template | all | 116 | 31 | 26.7% | 0 | 0.0% |
| burst | one-person | 62 | 15 | 24.2% | 1 | 1.6% |
| double_dip | all | 18 | 4 | 22.2% | 0 | 0.0% |

**Loans with BorrowerCity North Charleston (4,470)** give the same picture:

| Group | Subset | Loans | Matched | Rate | Name-supported | Rate |
|---|---|---|---|---|---|---|
| unflagged | one-person | 1,198 | 323 | 27.0% | 6 | 0.5% |
| any flag | one-person | 1,050 | 239 | 22.8% | 4 | 0.4% |
| max_loan | one-person | 1,001 | 224 | 22.4% | 3 | 0.3% |
| template | one-person | 100 | 27 | 27.0% | 0 | 0.0% |
| burst | one-person | 51 | 15 | 29.4% | 1 | 2.0% |

Charleston County as a whole (18,986 loans) matches at only 6.9%, because the list covers one city. Flagged one-person loans there match at 9.1% against 7.5% for unflagged. That reversal is geography (flagged loans are concentrated in North Charleston), not a signal.

### Ambiguity

The 1,621 unit-compatible matched loans sit at addresses shaped like this:

| Shape | Loans |
|---|---|
| many : many | 783 |
| many borrowers : 1 licensee | 439 |
| 1:1 | 310 |
| 1 borrower : many licensees | 89 |

Only about a fifth (310) are a clean 1:1 address. Most matches are co-location at shared addresses (apartment complexes, strip centres).

### NAICS, status and timing (strongest pair per matched loan)

| | address_name, all (142) | address_only, all (1,479) | address_name, flagged (5) | address_only, flagged (312) | address_only, template (39) |
|---|---|---|---|---|---|
| NAICS same 6-digit | 45 | 84 | 2 | 13 | 3 |
| same 4-digit | 20 | 82 | 1 | 14 | 1 |
| same 2-digit sector | 28 | 138 | 0 | 17 | 2 |
| different | 44 | 1,142 | 1 | 263 | 31 |
| missing | 5 | 33 | 1 | 5 | 2 |
| Licence Closed | 68 | 920 | 5 | 233 | 35 |
| Active/Open | 56 | 394 | 0 | 47 | 1 |
| Other (Hold, Pending Renewal, Delinquent, Audit) | 18 | 165 | 0 | 32 | 3 |
| Licence >1y before loan | 61 | 738 | 3 | 162 | 17 |
| 0-365d before loan | 62 | 400 | 2 | 97 | 9 |
| 1-90d after loan | 8 | 105 | 0 | 29 | 5 |
| >90d after loan | 11 | 236 | 0 | 24 | 8 |

(The template column counts template loans anywhere in the extract with a match: 39.)

### What it shows

- **The template test is negative again.** Template one-person loans in North Charleston ZIPs sit at a licensed address as often as unflagged one-person loans do (27 of 111, 24.3%, vs 24.0%). Every one of the 39 template matches is address_only: a licence held by someone else at the same street address. 31 of those 39 are in a different NAICS from the loan, and 35 are Closed. That describes the address (often a multi-unit complex), not the borrower.
- **No template borrower's own licence can be identified.** There are 0 name-supported matches among 111 (NC ZIPs) and among 184 (Charleston County). This fits "no city licence of their own", but it does not show it. At the unflagged one-person name-supported rate (0.4%), only about 0.5 would be expected anyway. A sole proprietor's PPP name is a person while a licence is often a trade name, and the list holds only *new* licences.
- **Weak signal: flagged one-person loans match a little less often** (20.3% vs 24.0%; 241 of 1,187 vs 321 of 1,338; about 2.2 standard errors, p ≈ 0.03 on a simple two-proportion test). The gap comes from the max-loan screen (20.0%), the largest flagged group, which overlaps heavily with "any flag". This was one of several comparisons, and the match is mostly co-location, so it is a reason to look at max-loan one-person loans, not a result about any of them. By the rule set before the run (county write-up), a lower rate "fits no locally licensed operation at that address" and is still a weak signal.
- **Name-supported matches are rare for one-person loans whatever their flags** (10 of 2,525 in NC ZIPs, 0.4%), against 4.5% for other business types. Name-based checks on one-person loans therefore have almost no power with this kind of list.
- **Does it help check the flagged loans?** Only a little. It mostly repeats the county list (68.5% of addresses shared), has no ZIP or owner fields, and covers only new licences. The 5 flagged name-supported pairs and the 310 1:1 addresses in `outputs/nchas_license_matches.csv` can be read individually, as context only.

## Caveats

- New licences only, 2019-2021 (per the sheet title). Licences that already existed and were only renewed are probably missing.
- City limits only. The 629 licences with an address outside North Charleston are presumably out-of-town businesses licensed to work in the city; they rarely match local loans.
- The key is street + city because the file has no ZIP. Postal-city mismatches ("Charleston" vs "North Charleston" for the same street) are missed.
- "Date" is taken to be the licence transaction date. There is no expiry or closure date, so "Closed" cannot be placed in time relative to the loan.
- Many legitimate sole proprietors (gig workers, home-based services) never hold a city licence, so **non-match is a weak signal**.
- address_only matches at large complexes are co-location, not links.

## Next

- The city did not send owner names, account numbers, mailing addresses or renewal/expiry dates. A short follow-up to the city could ask for the full active-licence list 2019-2021 (including renewals) with location ZIP. That would be needed before any template borrower could be tied to their own licence.
- The SCDA food-truck permit request (#4) remains the more direct test of the "food truck" template.
