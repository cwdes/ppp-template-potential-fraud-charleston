# Are $96,700-template borrowers defendants in federal criminal cases? (PACER check: plan)

Written 2026-12-26, before any PACER search was run. Follows `findings/2026-12-22-template-court-check.md`. That check was inconclusive: the free CourtListener index found too few known defendants, and its party lists can omit co-defendants (the Trendsetter case lists only its lead defendant).

## Why PACER

The PACER Case Locator (PCL) is the courts' own national index. It lists every party on every case except sealed ones, co-defendants included, and is updated daily. It has no charge data: a hit shows a name, a case number, the dates and the case title.

## Source and query

- **PCL advanced party search.** Court: District of South Carolina. Court type: criminal. Date filed: 2020-04-01 (PPP launch) to the run date. Party role: defendant, if the form offers it.
- **One list, matched offline.** If the form allows a search without a name, download the full result list (CSV) once and match every group against it locally. That costs the same whichever groups are matched.
- **Cost:** $0.10 per 54-line page, and a search with no matches still bills one page. The first page shows the total count.
  - **Budget:** up to $10.
  - If the full list would cost more than $9.50, stop before downloading. First narrow it in ways that can't drop a relevant case, such as excluding petty-offense (`po`) cases if the form allows. If it still costs too much, stop and reassess.
- **Fallback if a name is required:** search one name at a time. Recall controls go first, then template, then negative. That exceeds $10 for the template group alone (134 names), so it needs the author's approval first. PACER waives quarterly bills of $30 or less, rising to $40 from 2027-01-01, so the bill would likely still be $0.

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
- **Out of scope:** courts other than D.S.C. A national search per name costs one page per name. Possible later.

## Privacy

Names, case numbers and documents stay in `outputs/` and `data/raw/` (gitignored). Findings report counts only. "Appears as a defendant in", never "committed". A plea or conviction is reported only as what a court said.

## Status

2026-12-26: PACER account pending approval. No search has been run.

## Results

(Pending.)
