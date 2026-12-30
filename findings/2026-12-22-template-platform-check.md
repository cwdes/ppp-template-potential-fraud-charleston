# Is the $96,700 template a lender-platform default? No: it is local within every lender

**Status: done 2026-12-22. Aggregate, lender-level and county-level only.** Script: `scripts/template_platform_check.py` (statewide SC+NC extract in `data/ledger.duckdb`).

## The objection

A fraud analyst's first question about a repeated application value: *is it a software artefact?* Online lenders took 2021 applications through intake platforms (three of the four lenders behind this template were Womply "Fast Lane" partners; see `2026-10-08-templates-bursts-doubledips.md`). A default, a rounding rule or a prefilled field would stamp the same figure on many unrelated applications. If that is what $96,700 is, it says nothing about who prepared the applications.

## The test

A platform default travels with the lender. It should appear at a similar rate wherever that lender made one-person loans. A local source, such as a preparer, a referral agent or a group sharing a filled-in form, concentrates geographically **within** every lender it used. So compare, for each lender, the template's rate among its 2021 one-person loans in the Charleston tri-county with its rate in the rest of SC and NC.

## Result

$96,700-template loans per 1,000 one-person loans approved in 2021, SC+NC:

| Lender | Tri-county loans | Template | Per 1,000 | Rest of SC+NC loans | Template | Per 1,000 | Ratio |
|---|---|---|---|---|---|---|---|
| Benworth Capital | 931 | 34 | 36.5 | 10,157 | 9 | 0.89 | 41x |
| Fountainhead SBF | 938 | 75 | 80.0 | 7,820 | 4 | 0.51 | 156x |
| Harvest SBF | 991 | 50 | 50.5 | 10,959 | 9 | 0.82 | 61x |
| Lendistry | 572 | 22 | 38.5 | 6,745 | 4 | 0.59 | 65x |
| All other lenders | 6,052 | 2 | 0.33 | 86,638 | 24 | 0.28 | 1x |

## Robustness: like-for-like strata (added 2026-12-29 after an outside review; not pre-registered)

Could the gap come from the tri-county having more of the loan types the template favours? Same universe, stratified by ISO approval week × industry group (722330, 722310, other 72, other) × draw (PPP/PPS), pooled with a Mantel-Haenszel rate ratio. Only strata with loans in both areas count. From `scripts/template_platform_check.py`.

| Lender | Raw ratio | Stratified ratio | $96,700 loans kept (tri / rest) |
|---|---|---|---|
| Benworth Capital | 41x | 33x | 34 / 7 |
| Fountainhead SBF | 156x | 14x | 74 / 4 |
| Harvest SBF | 61x | 46x | 49 / 7 |
| Lendistry | 65x | 24x | 22 / 4 |
| All other lenders | 1x | 1x | 2 / 24 |

The ratios shrink, most for Fountainhead (why wasn't checked). All four stay far above 1. The conclusion is unchanged. Counts outside the tri-county are small (4 to 7 per lender), so the stratified ratios are imprecise.

## What it shows

- **Not a platform default.** Inside each of four separate lenders, the figure is 41 to 156 times more common in the Charleston tri-county than in the rest of SC and NC. Outside the Charleston area, those same lenders almost never produced it (26 loans across about 35,700).
- **The template barely exists outside those four channels:** 2 tri-county loans via all other lenders combined.
- Together: a **local** source fed applications carrying one income figure into **four** online lenders, mostly three Womply partners and Lendistry. That fits one preparer, agent or network working through those channels. It does not fit a quirk of one lender's or one platform's software.
- **What it does not rule out:** a local agent using a platform, which is the same "common origin" explanation. Nor does it say anything about any single borrower's knowledge or intent. Some applicants may have been recruited, or had their identities used.
- The public SBA data has no loan-agent field, so the agent cannot be identified from it. Agent fee records sit with the lenders and SBA. That is a question for the SBA OIG or a reporter, not something public data answers.
