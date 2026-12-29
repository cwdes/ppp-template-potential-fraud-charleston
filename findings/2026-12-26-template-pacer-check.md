# Are $96,700-template borrowers defendants in federal criminal cases? (PACER check: plan)

Written 2026-12-26, before any PACER search was run. Follows `findings/2026-12-22-template-court-check.md`. That check was inconclusive: the free CourtListener index found too few known defendants, and its party lists can omit co-defendants (the Trendsetter case lists only its lead defendant).

## Why PACER

The PACER Case Locator (PCL) is the courts' own national index. It lists every party on every case except sealed ones, co-defendants included, and is updated daily. It has no charge data: a hit shows a name, a case number, the dates and the case title.

## Source and query

- **PCL advanced party search.** Court: District of South Carolina. Court type: criminal. Date filed: 2020-04-01 (PPP launch) to the run date. Party role: defendant, if the form offers it.
- **One list, matched offline.** If the form allows a search without a name, download the full result list (CSV) once and match every group against it locally. That costs the same whichever groups are matched.
- **Cost:** $0.10 per 54-line page, and a search with no matches still bills one page. The first page shows the total count.
  - **Budget: up to $10, approved 2026-12-26.**
  - If the full list would cost more than $9.50, stop before downloading. First narrow it in ways that can't drop a relevant case, such as excluding petty-offense (`po`) cases if the form allows. If it still costs too much, ask for approval.
- **Fallback if a name is required:** search one name at a time. Recall controls go first, then template, then negative. That exceeds $10 for the template group alone (134 names), so it needs approval first. PACER waives quarterly bills of $30 or less, rising to $40 from 2027-01-01, so the bill would likely still be $0.

## Groups (unchanged from the CourtListener check; identities, not loans)

From `scripts/template_court_check.py` (`groups()` and the V2 builder), so the samples are identical:

- **Template:** 134 local $96,700 borrowers, excluding the Trendsetter loans.
- **Negative control:** 290 queryable of 300 (seed 20261222). One-person 2020 non-food borrowers in the template ZIPs, not flagged by any screen.
- **Food:** 207 other one-person 2021 food borrowers (descriptive).
- **Positive control:** 51 D.S.C. PPP criminal defendants, DOJ-format names.
- **V2:** 17 PPP-format borrower names of known D.S.C. defendants, including the 8 Trendsetter borrowers.

## Matching

- Same rule as before: every query name token (first and last; single letters and suffixes dropped) must appear in the PCL party name, with at most one extra token, such as a middle name.
- A recall hit counts only if the defendant appears on **their own known case** (case number from the answer key), where one is known.

## Outcomes and how they will be read (decided now)

- **P1:** the identity name-matches a defendant on a D.S.C. criminal case (`cr`) filed in the date range. Hits on `mj` (complaint) and `po` cases are reported separately and are not P1.
- **Recall first.**
  - V2 recall: PPP-format names found on their own case.
  - Positive-control recall: DOJ-format names found on their own case, among those with a known case number.
  - If either is under 50%, the template count is uninformative, as before.
  - Expected: high, since PCL lists every party. Low recall would itself be a finding about name formats.
- **Primary test:** template vs negative control at P1, one-sided Fisher exact, template higher, α = 0.05.
  - A significantly higher template rate fits the template marking a prosecuted population beyond Trendsetter.
  - A similar rate means D.S.C. criminal court shows nothing beyond Trendsetter, for now. Sealed cases don't show, and PPP fraud can be charged for 10 years after the loan (2022 law), so "not charged" is not "cleared".
- **Secondary (descriptive):** classify template and control P1 hits as pandemic-relief fraud or other, in this order:
  1. free sources first: CourtListener dockets, Justice Department press releases;
  2. a paid PACER docket report ($0.10/page, $3 cap per document) only within the remaining budget.
  - Name collisions are expected at the negative control's rate. Any template hit is verified against case documents (address, loan details) before it is counted as a pandemic-fraud defendant.
- **Out of scope:** courts other than D.S.C. A national search per name costs one page per name. Possible later, if wanted.

## Privacy

Names, case numbers and documents stay in `outputs/` and `data/raw/` (gitignored). Findings report counts only. "Appears as a defendant in", never "committed". A plea or conviction is reported only as what a court said.

## Status and amendments

- **2026-12-26:** plan committed (above) before the account could search.
- **2026-12-29 14:09, before any search** (a104bdc):
  - The date-filed range was fixed to end 2026-12-29, whenever the search runs.
  - The offline matcher, `scripts/template_pacer_check.py`, was committed, smoke-tested on synthetic rows only. Groups are identical to the CourtListener check: V2 17 queryable (12 with a known case number), positive control 51 (28 with a known case number), template 134, food 207, negative 290.
- **Format probe (passed):** a case search for the Trendsetter case shows one row per defendant, all 8, plus a case row. Unlike CourtListener, PCL lists co-defendants.

**Amendments 1-5, all made before any match output was read:**
1. **Case search instead of party search.** On PCL, the party search, and any search combining court type "Criminal" with a region, returns the user to the home page (reproduced in a manual test). So the list was pulled as an Advanced Case Search: court type All, case type `cr`, region South Carolina, filed 2020-04-01 to 2026-12-29.
2. **Names read from case titles.** Case-search rows carry no party column. Each defendant row is titled "USA v. X - Full Name", and the matcher takes the name after the last " - " (461c14a). Case rows without a defendant are skipped.
3. **`mj` and `po` cases not pulled.** They can't be reported separately as planned. P1 is defined on `cr` cases and is unaffected.
4. **Pulled one calendar year at a time.** The full list exceeds PCL's 5,400-row display cap, and the batch-job route failed on PCL's side. Same criteria, same window, seven files.
5. **One format fix after the first file (2020) arrived** (437b289): the party-column detector matched a judge-name column by substring, so it was switched to exact header names. The fix touches parsing only, and no match output had been read.

**Changes after the run** (the summary output is identical before and after):

6. A recall-miss diagnostic was added (counts only).
7. The published matcher was tidied for release: the known case's number is read from a gitignored file instead of being written in the code, and a docstring and date format were edited.

**Reproducing:** the list is 13,297 rows. PACER bills $0.10 per page of 54 rows ($0.12 from 2027), so it costs about $25-27. It isn't published because it names defendants.

## Results

Run once, on all seven files together, after the whole list was downloaded. Output: `outputs/pacer_check_summary.txt`; matches with names stay offline.

**Data.** 13,297 PCL rows covering 5,502 D.S.C. `cr` cases filed 2020-04-01 to 2026-12-29: one case row per case plus one row per defendant. That gives 7,795 defendant rows to match against.

**Recall gate: passed.** Unlike the CourtListener check, this one is informative.

| Check | PACER | CourtListener (12-24) |
|---|---|---|
| Known PPP borrowers (V2) found on their own case | 9/12 (75%) | 4/17 any hit |
| Known D.S.C. PPP defendants (positive control) found on their own case | 24/28 (86%) | 18/51 any hit |
| Positive control, any `cr` hit | 46/51 (90%) | |

Why the misses happened (diagnostic):
- **V2's 3 misses** are all civil False Claims Act suits (`cv`), which a criminal-case list leaves out by design. On criminal cases, V2 recall is 9 of 9.
- **The positive control's 4 misses** are on cases that are in the list, but the court lists the defendant under another name. On one case, two defendants appear only by nickname. One is listed under an alias surname. In one, the press-release name carries a nickname that the court record doesn't.

**Primary test: not significant.**

| Group | Identities | Name match on a D.S.C. `cr` case (P1) |
|---|---|---|
| Template ($96,700, Trendsetter excluded) | 134 | 3 (2.2%, CI 1-6%) |
| Negative control | 290 | 5 (1.7%, CI 1-4%) |
| Food, descriptive | 207 | 7 (3.4%, CI 2-7%) |

One-sided Fisher exact (template higher): **p = 0.49**.

**Reading, as decided in the plan:** D.S.C. federal criminal court shows nothing beyond the Trendsetter case, for now. The template group's name-match rate is no higher than the control's.

**How big a difference this could have caught.** Post-hoc, not in the plan: simulated with the same test, n = 134 vs 290, control rate 5/290. These are **name-match** rates, not charge rates.

| True template name-match rate | Chance this test detects it |
|---|---|
| 4% | 29% |
| 6% | 62% |
| 8% | 86% |
| 10% | 96% |

Rough translation into people:
- The one-sided 95% upper bound on the template name-match rate is 5.7%, about 7.6 of 134.
- Chance collisions at the control's rate account for about 2.3 of those.
- Allowing for recall (between 0.75 and 1) leaves **about 5 to 7 charged template borrowers still compatible with these numbers.**

A broad wave of prosecutions is not compatible with them.

**The template matches (counts only; unverified).**
- 2 of the 3 template matches are in the Charleston division; so is 1 of the control's 6 match rows. That split wasn't planned, so it isn't tested.
- 2 of the 3 rest on a middle name or on part of a hyphenated surname.
- Name collisions demonstrably occur here: a template borrower and a food borrower with the same name, in different ZIP codes, both match the same defendant.

**Secondary classification (free source: CourtListener charge data).**
- **Template:** 2 of the 3 cases carry firearms and drug charges, not pandemic-relief charges. Nobody checked whether those defendants are the same people as the borrowers. The third case has no charge data; it needs the docket sheet (paid PACER).
- **Control:** 2 matches have charge data, both non-pandemic (a drug conspiracy; assault and civil-disorder counts). The rest have none.
- **Summary:** no template match is a confirmed pandemic-relief case. A name match alone is not the same person without address or loan details.

**Limits.**
- Fully sealed cases don't appear at all, and that gap can't be measured. Cases with a sealed caption do appear: 86 of the 5,502 are titled "USA v. SEALED", and their defendant rows still carry names.
- PPP fraud can be charged until about 2031 (10-year limit).
- Only the District of South Carolina, only federal court. State court and other districts were not checked.
- `mj`/`po` cases were not pulled (amendment 3).
- Matching is by name only; PCL has no addresses.

**What it changes.** The template's common origin is unchanged; that comes from the statistics. What's new is that federal court records in South Carolina show no sign of charges against the template's borrowers beyond the Trendsetter case, as of 2026-12-29. That fits two readings, and this check can't tell them apart:
- the applications came from a preparer or promoter whose clients weren't prosecuted;
- cases haven't been charged yet, or are sealed.
