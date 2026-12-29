# Charleston County business licences x flagged PPP loans

> **Correction (2026-12-22):** the "template" group in this file is every locally significant income template, not the $96,700 template alone. For $96,700 only, Charleston County one-person loans are 106, with 16 address matches (15.1%) and 0 name-supported, against the 175 / 28 (16.0%) / 0 shown below. The conclusions are unchanged. See `findings/2026-12-22-template-food-checks.md`.

**Status: screening only; run 2026-10-09. Result is mostly negative.** Flagged one-person loans match a county licence address about as often as unflagged one-person loans do (11.6% vs 10.6% in Charleston County). Name-supported matches among one-person loans are too rare (≤0.4%) to test anything. None of the 175 one-person template loans has a name-supported match. Nothing here is a finding about any business or person. Loans are at most *flagged as statistically unusual* by earlier screens, and a licence match or non-match adds context, not proof.

Source: Charleston County business licence list, 2019-2021, public records response FOIA-2026-01693 (received 2026-10-09; file "Business list 2019 to 2021.csv", kept gitignored under `data/raw/requests/charleston-county-foia-2026-01693/`). PPP loans: SBA PPP FOIA, local extract (`data/raw/ppp_local_240930.csv`). Script: `scripts/load_county_licenses.py`. Row-level pairs, which name businesses and people, are only in `outputs/county_license_matches.csv` (gitignored).

## Question

Do loans flagged by our screens (one-person max loan, the income templates, bursts, double-dips) hold a Charleston County business licence at their address more or less often than unflagged loans? If they do, does the licence's NAICS code agree with the loan's, and was the licence active around the time the loan was approved? A licence is one sign that a business really operated at the address. The test matters most for the $96,700 "food truck" template.

## The licence file (counted from the delivered file)

| | Rows |
|---|---|
| Total | 7,126 (18 columns) |
| Dated 2019 / 2020 / 2021 | 1,885 / 2,569 / 2,672 |
| Status Active/Open | 2,422 |
| Status Closed | 2,181 |
| Other statuses (Pending Renewal, Delinquent, Hold, Business License Audit, ...) | 2,523 |
| NAICS 722330 (mobile food services) | 228 |

Names carry a leading county account number, which the script strips. The NAICS code is the 6-digit number at the end of the "Business Type/NAICS" text. The mailing-address column is truncated in places, so it is not used. Email and phone are not loaded.

## Method

- Addresses on both sides are uppercased, with standard suffix and direction abbreviations (STREET→ST, NORTH→N, US HIGHWAY→HWY). Suite and unit are split off into a second key, and ZIPs are cut to 5 digits. PO boxes and blank addresses are never matched.
- A pair is any loan and licence sharing street + ZIP. Pairs are graded:
  - **address_name**: units compatible, and the names share at least half their tokens (Jaccard ≥ 0.5, after dropping LLC/INC etc.).
  - **address_only**: units compatible, names dissimilar. This is co-location, not identity. A sole proprietor's PPP name is a person while the licence is often a trade name, so this tier is expected to be large and is weak.
  - **different_unit**: both records carry a unit and the units differ. This does not count as a match.
- There is no name-only matching (project rule: never match on name alone).
- Ambiguity is reported, not resolved: each matched address is labelled 1:1, 1 borrower : many licensees, many borrowers : 1 licensee, or many : many. Entities are counted by normalised name, so a renewal or a second draw does not inflate the count.
- Flag groups come from the existing screens: `max_loan` = `solo_at_cap`; `template` = `ppp_templates.py`; `double_dip` = `dup_draw_t1-t3` (all in `ppp_flags.py`); `burst` = significant cells from `ppp_bursts.py`.
- Rates are shown for one-person and other loans separately. Flagged loans are mostly one-person, and one-person businesses hold licences less often whatever their intent, so the fair comparison is flagged one-person vs unflagged one-person.

## Results

From `scripts/load_county_licenses.py`, run 2026-10-09 (exit 0). Summary in `outputs/county_licenses_summary.txt`; pairs in `outputs/county_license_matches.csv` (gitignored). All 7,126 licence rows loaded with no malformed rows. 7,089 have a usable street + ZIP (274 with a unit). They cover 5,465 distinct licensees at 5,188 distinct addresses. By jurisdiction, the largest are City of North Charleston (2,381), unincorporated Charleston County (1,466) and Folly Beach (1,066). By licence type, 2,252 rows are Accommodations licences, mostly short-term rentals.

Overall there are 5,733 loan-licence pairs on street + ZIP: 292 address_name, 5,250 address_only and 191 different_unit. 2,499 loans have at least one pair. Taking each loan's strongest pair, 265 are address_name, 2,206 address_only and 28 different_unit.

**Charleston County, SC loans (18,986)**, unit-compatible street + ZIP match:

| Group | Subset | Loans | Matched | Rate | Name-supported | Rate |
|---|---|---|---|---|---|---|
| all loans | all | 18,986 | 2,193 | 11.6% | 246 | 1.3% |
| unflagged | one-person | 4,165 | 441 | 10.6% | 17 | 0.4% |
| unflagged | other | 12,148 | 1,441 | 11.9% | 223 | 1.8% |
| any flag | one-person | 2,658 | 307 | 11.6% | 6 | 0.2% |
| max_loan | one-person | 2,446 | 286 | 11.7% | 5 | 0.2% |
| template | one-person | 175 | 28 | 16.0% | 0 | 0.0% |
| template | all | 184 | 32 | 17.4% | 0 | 0.0% |
| burst | one-person | 262 | 26 | 9.9% | 1 | 0.4% |
| double_dip | all | 40 | 7 | 17.5% | 0 | 0.0% |

**Charleston tri-county, SC loans (28,894)**. These rates are diluted because most of Berkeley and Dorchester is outside the list:

| Group | Subset | Loans | Matched | Rate | Name-supported | Rate |
|---|---|---|---|---|---|---|
| unflagged | one-person | 7,371 | 532 | 7.2% | 17 | 0.2% |
| any flag | one-person | 4,650 | 363 | 7.8% | 6 | 0.1% |
| max_loan | one-person | 4,382 | 341 | 7.8% | 5 | 0.1% |
| template | one-person | 281 | 31 | 11.0% | 0 | 0.0% |
| burst | one-person | 270 | 26 | 9.6% | 1 | 0.4% |
| double_dip | all | 78 | 7 | 9.0% | 0 | 0.0% |

Small groups (template, burst, double_dip) have wide uncertainty. For example, 28 of 175 and 26 of 262 are not reliably different from 441 of 4,165.

### Ambiguity

- **Licensees per address** (5,188 addresses): 4,694 have 1 licensee, 334 have 2, 97 have 3-4, 44 have 5-9 and 19 have 10 or more.
- **Shape of the 2,471 matched tri-county loans' addresses**:

| Shape | Loans |
|---|---|
| many borrowers : 1 licensee | 947 |
| many : many | 925 |
| 1:1 | 525 |
| 1 borrower : many licensees | 74 |

Only about a fifth of matched loans sit at a clean 1:1 address. Most matches are co-location at shared addresses.

### NAICS, status and timing (strongest pair per matched tri-county loan)

| | address_name, all (265) | address_only, all (2,206) | address_name, flagged (6) | address_only, flagged (361) |
|---|---|---|---|---|
| NAICS same 6-digit | 96 | 105 | 3 | 12 |
| same 4-digit | 32 | 88 | 1 | 14 |
| same 2-digit sector | 46 | 230 | 1 | 25 |
| different | 83 | 1,726 | 1 | 302 |
| missing | 8 | 57 | 0 | 8 |
| Licence Active/Open | 139 | 890 | 1 | 74 |
| Closed | 55 | 798 | 4 | 216 |
| Other (Hold, Delinquent, Pending Renewal, Audit, ...) | 71 | 518 | 1 | 71 |
| Licence >1y before loan | 101 | 861 | 4 | 152 |
| 0-365d before loan | 116 | 739 | 1 | 150 |
| 1-90d after loan | 19 | 175 | 1 | 37 |
| >90d after loan | 29 | 431 | 0 | 22 |

The template question about the 722330 licence code cannot be answered from this list. No template loan has a name-supported match, so there is no licence that can be said to belong to a template borrower. Their address_only matches are licences held by someone else at the same address.

### What it shows

- **The main test is negative.** Flagged one-person loans in Charleston County match a licensed address at 11.6%, against 10.6% for unflagged one-person loans. Template one-person loans match at 16.0% (28 of 175). Under the rule set before the run, this weakens the idea that flagged borrowers sit at addresses with no licensed operation. Most of these matches are address_only, though, so the match rate mostly measures *where* borrowers live or work, not whether their own business was licensed.
- **Name-supported matches are where flagged and unflagged differ, but the counts are tiny.** In Charleston County, 6 of 2,658 flagged one-person loans (0.2%) have one, against 17 of 4,165 unflagged one-person loans (0.4%). For template loans the figure is 0 of 175 (0 of 281 tri-county). For one-person loans, name matching is weak by design: the PPP name is usually a person and the licence a trade name. So 0 of 175 fits "no own licence", but it does not show it. The 0.4% baseline means only about 0.7 name-supported matches would be expected among 175 loans anyway.
- **Flagged address_only matches lean toward Closed licences:** 216 of 361 (60%), against 798 of 2,206 (36%) for all address_only matches. 302 of 361 (84%) are in a different NAICS from the loan, against 1,726 of 2,206 (78%). Because these are other entities at the same address, this describes the neighbourhood (for example closed short-term rentals and home businesses), not the borrower.
- **Timing.** Among the 265 name-supported matches, 48 (18%) have a licence transaction dated after loan approval. Under the rule set before the run that is ambiguous, not suspicious in itself. The flagged count (1) is too small to say anything.

### How to read it (decided before seeing the numbers)

- A lower match rate for flagged one-person loans than for unflagged one-person loans in the same county fits "no locally licensed operation at that address". It is still a weak signal. It is not evidence about any single loan.
- A similar or higher rate weakens the idea that flagged borrowers were not operating businesses. That result is worth reporting as a negative.
- A NAICS mismatch on a name-supported match is a reason to look at that loan in the documents, not a conclusion.
- Licences dated after the loan approval are ambiguous: a business licensing late, or paperwork made to fit the application.

## Caveats

- The list covers 2019-2021 only. A business licensed in 2018 and never re-transacted may be missing.
- It covers Charleston County licensing jurisdictions only. Most of Berkeley and Dorchester, and cities that license separately, are not in it, so tri-county rates are diluted.
- "Date" is taken to be the transaction date, not necessarily the first issue date.
- Many legitimate sole proprietors (gig workers, home-based services) never hold a county licence, so **non-match is a weak signal**.
- Address matching misses spelling variants and missing street suffixes ("12 OAK" vs "12 OAK DR"). It is conservative by design.
- address_only matches at large commercial addresses (malls, office parks) are coincidence, not links.

## Next

- Done 2026-10-09: script run, tables filled.
- No template loan has a name-supported match, so there is nothing to compare against the application from this list. The 6 flagged name-supported pairs (in `outputs/county_license_matches.csv`) can be read individually, as context only.
- The North Charleston city licence request (#5) covers the jurisdiction most of the template loans fall in. This county list does not replace it.
