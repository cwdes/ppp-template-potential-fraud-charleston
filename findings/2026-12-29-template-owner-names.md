# Did $96,700-template "food truck" borrowers hold a food licence in their own name? (owner-name check)

**Status: done 2026-12-29. The pre-registered test is uninformative**: almost no one-person food borrower, template or not, appears on the list in their own name. The plan below was committed (0dbbf4b, 14:06) before the list was joined to any PPP loan and is unchanged. Results follow it. It follows `findings/2026-12-22-template-food-checks.md`. That check was uninformative: address and trade-name matching can't link a one-person borrower, whose PPP name is a person, to a licence. Owner names were the missing piece, and Charleston County has now sent them.

## The data (profiled before writing; no matching done)

Charleston County's reply to a follow-up request (received 2026-12-29, no fee). One sheet, 808 rows, kept gitignored under `data/raw/requests/charleston-county-foia-2026-01693-followup/`.
- **Columns:** License, Year, Location, NAICS Number, Jurisdiction, Name, DBA, Owner, License Status.
- **Licences:** 478 distinct licence numbers. NAICS 722330 (mobile food services) on 777 rows, 722310 (food service contractors) on 31.
- **Year:** one row per licence per year: 2019 (278), 2020 (245), 2021 (285). 259 licences have a 2019 row.
- **Jurisdictions:** City of North Charleston 531 rows, unincorporated Charleston County 175, Folly Beach 78, James Island 21, Awendaw 2, Lincolnville 1. The City of Charleston, Mount Pleasant and Summerville license separately, so they are not covered.
- **Owner** is filled on 314 rows, almost all person names ("FIRST LAST" or "LAST, FIRST"). **Name** carries a leading account number plus either a business or a person name; 373 rows have a legal suffix such as LLC. **Location** is a street address, with a 5-digit ZIP on 766 rows.
- **No original issue date came back.** The county says status shows today's status, not the status at the time, and that every licence on the list was open at some point in 2019–2021. So status is not used, and "licensed before 2020" can only be approximated by "on the 2019 list".

## Groups (identities: normalised name + ZIP; sizes known before matching)

The base is the same as the food check: PPP loans in the local extract with BorrowerState SC, a one-person business type (sole proprietor, independent contractor or self-employed), approved in 2021, NAICS 722330 or 722310.
- **Template:** the loan carries $96,700 and is not one of the Trendsetter case loans.
- **Comparison:** every other loan in the base.
- **Known case:** template loans in the Trendsetter case. Reported separately, not tested.

| Scope | Definition | Template | Comparison |
|---|---|---|---|
| A (primary) | BorrowerZip in North Charleston (29405, 29406, 29418, 29420), the list's largest jurisdiction | 38 | 55 |
| C (secondary) | A, or project county Charleston | 56 | 116 |

Scope C includes borrowers in jurisdictions the list doesn't cover. Most template borrowers are in North Charleston and the comparison group is more spread out, so C dilutes the comparison more. That biases C *against* finding the template lower.

## Matching (decided now)

A borrower **matches** a licence when both of these hold:
1. **Name.** Either:
   - (a) **person path:** the borrower name's first and last tokens all appear in one owner segment, with at most one extra token, such as a middle name. Single letters and the suffixes JR, SR, II, III and IV are dropped, and token order is ignored so "LAST, FIRST" works. Segments come from splitting the Owner field, and separately the Name field with its account number removed, on "&", "AND", "/" and ";". A borrower name with a legal or business word is not tried on this path.
   - (b) **business path:** borrower name and licence Name or DBA share at least half their tokens (Jaccard ≥ 0.5, after dropping generic words, as in the food check).
2. **Place:** the licence Location ZIP equals the borrower's ZIP. If the licence has no ZIP, its house number and first street word must equal the borrower's.

There is never a match on name alone. A name match with no place match is reported only as a secondary count, beside the false-hit control below.

## Outcomes

- **O1 (primary):** the identity matches any licence on the list, in any year.
- **O2 (secondary):** the identity matches a licence with a 2019 row, i.e. on record before the PPP operating date of Feb 15, 2020.
- **Descriptive:** person vs business path; name-only matches (no place); the known-case identities; licences dated (by Year) only after the borrower's loan year.

## Controls

- **False-hit control:** the court check's negative group (290 one-person 2020 non-food borrowers in the template ZIPs, seed 20261222). Their name-only and name + place match rates to this *food* licence list estimate coincidental name collisions. A high rate makes name matches unreliable.
- **Positive control:** business-form (LLC, corporation and so on) 2021 food borrowers in the same scope, matched on the business path + place: 8 in A, 25 in C. It shows whether the list covers food businesses that took PPP loans at all. If almost none match, the list can't confirm anything, and a low template rate means little.

## Test and how it will be read (decided now)

- One-sided Fisher exact test that the template O1 rate is **lower** than the comparison rate, Scope A, α = 0.05. O2 and Scope C are reported with the same test, as secondary.
- **Power rule:** if, given the comparison count, even zero template matches couldn't reach p < 0.05, the test is **uninformative** and reported that way. With 38 vs 55, the comparison needs about 6 matches.
- **Template significantly lower:** among one-person food borrowers in the same area and year, those carrying the template less often held a county food licence in their own name, in their ZIP, at any point in 2019–2021. That fits template applications describing food businesses that did not operate as licensed ones. It is evidence about the group, not about any loan. A real truck can be missed: unlicensed, licensed in a partner's or relative's name, licensed in an uncovered jurisdiction, or listed at a commissary ZIP.
- **Not significantly lower, with the test informative:** a negative result. Template borrowers held their own food licences about as often as comparable borrowers. That points away from invented businesses and toward a preparer standardising income for borrowers who did operate. It will be reported as plainly as a positive.
- **Caveat on the comparison group:** the earlier check found one-person 722330 borrowers grew 16× from 2020 to 2021 even without the template. So the comparison group may hold its own misreported applications, which would shrink any gap.

## Privacy

Matched pairs, which name people, go only to `outputs/` (gitignored). This file reports counts and rates.

## Results

From `scripts/template_owner_names.py`, run 2026-12-29 after the plan commit. Summary in `outputs/template_owner_names_summary.txt`; 59 name pairs in `outputs/template_owner_names_matches.csv` (gitignored). The groups came out at the planned sizes.

| Scope | Group | n | O1: name + place | O2: also on the 2019 list | Name match, other ZIP |
|---|---|---|---|---|---|
| A | Template | 38 | 0 | 0 | 0 |
| A | Comparison | 55 | 1 | 1 | 1 |
| A | Known case | 4 | 0 | 0 | 0 |
| A | Positive control (business-form, business path) | 8 | 0 | 0 | 3 |
| C | Template | 56 | 0 | 0 | 0 |
| C | Comparison | 116 | 2 | 2 | 2 |
| C | Known case | 5 | 0 | 0 | 0 |
| C | Positive control (business-form, business path) | 25 | 1 | 1 | 5 |

### Pre-registered result: uninformative

- **Primary (Scope A, O1):** template 0 of 38 vs comparison 1 of 55, one-sided Fisher p = 0.59. The comparison group matched too rarely: even zero template matches could not reach p < 0.05. By the power rule the test is uninformative. O2 and Scope C fail the same way (C: 0 of 56 vs 2 of 116, p = 0.45).
- **False-hit control:** 0 of 300 negative-control borrowers match on name + place, and 1 on name alone. Name collisions are not the problem. Coverage is.
- **Positive control is weak:** 1 of 25 business-form food borrowers in Scope C match on name + place, and 5 more match by name in a different ZIP (a commissary or business address). The list covers few PPP food borrowers of any kind.
- The person path was open to nearly everyone: 38 of 38 template and 54 of 55 comparison names in Scope A are plain person names.

### Exploratory (not pre-registered): does the list link to PPP at all?

- Of the 467 licences with a ZIP, only 36 match any SC PPP loan in the same ZIP by the same rule, in any industry, year or business type. 32 of those 36 loans are business-form, and most are restaurants (NAICS 722511). Only 3 are 722330.
- 197 of the 478 licences have an Owner value. 11 of those link to any PPP loan.

## What it shows

- **The pre-registered test cannot judge the template.** Reported as planned.
- **No template borrower held a county food licence in their own name**: 0 of 56, in their ZIP or anywhere on the list. The same is true of the known-case borrowers (0 of 5). But comparable one-person food borrowers almost never did either (2 of 116), so this doesn't single out the template.
- **Two readings, and these records can't separate them.**
  - One-person PPP "food" borrowers, template or not, mostly weren't licensed food businesses in these jurisdictions. That would fit the earlier finding that one-person 722330 borrowers grew 16× from 2020 to 2021 even without the template.
  - Real one-person trucks often operate without a county licence, in jurisdictions this list doesn't cover (the City of Charleston, Mount Pleasant), or under a relative's or business name that can't be linked.
- Combined with the 12-22 check, local licence records (address, trade name and now owner name) cannot answer whether the template businesses existed. The state mobile-food permit files (SC Department of Agriculture, statewide, permit holder names) remain the most direct records test. Other local licence lists will likely run into the same limits.
