# $4.3 million in suspect PPP loans, one income figure

**194 loans in Charleston, SC imply the same annual income, $96,700. Tracing where it came from, using public data.**


<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/hero-dark.svg">
  <img alt="194 loans, $4.3 million in suspect loans to 140 borrowers, odds under 1 in a million that any income figure gets this busy by coincidence. Chart of every non-round $25 income figure implied by PPP loans in four counties, from $0 to $100,000: all but one sit under a ceiling of 31 loans; one orange bar, $96,700, rises to 194." src="figures/hero-light.svg" width="760">
</picture>

In spring 2021, 194 Paycheck Protection Program loans worth **$4.3 million**, 95% of them in the Charleston, SC area, went to 140 borrowers whose loan amounts all imply the same annual income: **$96,700**. Neighbouring income figures get about 8 loans each. If $96,700 behaved like the other income figures, the chance of any figure drawing this many loans would be **under 1 in a million**. About $3 million of the money was later forgiven. The same figure appears on 10 of the 12 loans in a 2023 federal fraud case from North Charleston. A search of the federal criminal cases filed in South Carolina since April 2020 found no confirmed charges against the other 134 borrowers. This repo holds the analysis, the code, every test (including the ones that failed), and what is still being checked.

> **Status:** active, last updated 2026-12-29. These are statistical findings about a group of applications. "Suspect" means flagged by the statistics, not shown to be improper. **No individual is accused of anything**, and no borrower is named anywhere in this repo. → [What this does and doesn't show](#what-this-does-and-doesnt-show)

**Start here:** [the full write-up](writeup/96700-template.md) (10-minute read), or [explore the charts](https://cwdes.com/ppp).

---

## The finding in three charts

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/spike-dark.svg">
  <img alt="Close-up bar chart of loans by implied annual income in $25 steps, $95,700 to $97,700. One bar, $96,700, holds 194 loans; the neighbouring bars average about 8." src="figures/spike-light.svg" width="760">
</picture>

**1. One number stands out.** Every PPP loan amount implies the income figure the applicant used: the loan is 2.5 months of income (3.5 for some second-draw restaurant loans). Because people estimate, round figures recur innocently. $96,700 isn't round, yet the amounts of 194 loans (to 140 borrowers) imply exactly it. Neighbouring $25 income bins hold about 8 loans each. Of all 9,024 non-round income bins in the area's loans, the next busiest holds 31.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/lenders-dark.svg">
  <img alt="Horizontal bar chart by lender. For four online lenders, $96,700 loans per 1,000 are 36.5 to 80.0 in the Charleston area against 0.5 to 0.9 elsewhere in the Carolinas, a ratio of 41 to 156 times. All other lenders: 0.3 in both." src="figures/lenders-light.svg" width="760">
</picture>

**2. It isn't a lender's software.** 183 of the 194 came through four online lenders. If their software had produced the figure, it would appear wherever they lent. Instead, within each lender it is **41 to 156 times more common in the Charleston area** than anywhere else in the Carolinas, and still 14 to 46 times after matching on approval week, industry and first or second draw. (Those matched ratios are imprecise: outside the area, each lender made only 4 to 7 such loans.) So the source is local: something like a preparer, a referral service or a shared form, feeding applications into those lenders.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/weekly-dark.svg">
  <img alt="Column chart of $96,700 loans by week approved, February 19 to May 29, 2021, peaking at 67 in the week of April 26." src="figures/weekly-light.svg" width="760">
</picture>

**3. They arrived in a burst.** All 194 were approved between February 19 and May 29, 2021, with 67 in a single week. That week was busy for all PPP loans in the four counties (3,542), but $96,700 was 18.9 of every 1,000 of them, against 1.2 or fewer in every week before March 22.

<details>
<summary>Numbers behind the charts</summary>

| Lender | Charleston-area one-person 2021 loans | of which $96,700 | per 1,000 | Rest of SC + NC | of which $96,700 | per 1,000 | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fountainhead | 938 | 75 | 80.0 | 7,820 | 4 | 0.51 | 156× |
| Harvest | 991 | 50 | 50.5 | 10,959 | 9 | 0.82 | 61× |
| Lendistry | 572 | 22 | 38.5 | 6,745 | 4 | 0.59 | 65× |
| Benworth | 931 | 34 | 36.5 | 10,157 | 9 | 0.89 | 41× |
| All other lenders | 6,052 | 2 | 0.3 | 86,638 | 24 | 0.28 | 1× |

Top chart: all 9,024 non-round $25 bins in the four counties' loans; the 3,259 at or below $100,000 are drawn, and the 5,765 above hold at most 7 loans each. Close-up: the $96,700 bin holds 194 loans; the 76 neighbouring $25 bins (±$1,000, excluding ±$50) average 7.97. Neighbour counts vary far more than a Poisson model assumes (variance 49.8, mean 8.0), so the Poisson tail (p ≈ 2.3 × 10⁻¹⁹⁰) overstates the odds; a negative binomial fitted to the same neighbours gives p ≈ 10⁻¹⁴ for that bin alone. Of the 9,024 non-round bins, the next busiest holds 31. Odds across every income figure: the chance that any $25 step in the data's range (about 28,800 of them) reaches 194 loans, if each varied like its own neighbours (negative binomial fitted per step, with $96,700 left out of the neighbourhoods), is about 1 in 90 million; it stays under 1 in a million for any tail the other bins allow (fitted size × 0.75 gives 1 in 1.2 million). A much fatter tail gives far higher odds (size × 0.5: 1 in 13,000), but that model predicts about 14 bins of 31+ loans where the data has 2. Stratified per-lender ratios (Mantel-Haenszel; approval week × industry × draw): Benworth 33×, Fountainhead 14×, Harvest 46×, Lendistry 24×, all others 1×; each rests on 4 to 7 template loans outside the area. Weekly counts (weeks starting Feb 15 through May 24): 1, 2, 0, 0, 0, 8, 5, 38, 15, 18, 67, 2, 10, 18, 10.

Charts are generated by [`scripts/make_figures.py`](scripts/make_figures.py) from the same code as the findings.
</details>

## Key numbers

| | |
|---|---|
| Loans implying $96,700 | **194** (neighbouring figures: about 8 each) |
| Chance any income figure gets this busy by coincidence | **Under 1 in a million** (if $96,700 behaved like the rest; see the details under the charts) |
| Borrowers, dollars | 140 borrowers, $4.3 million |
| In Charleston, Berkeley and Dorchester counties | 95% |
| Claim mobile food service or food-service contracting | 73% |
| Through four online lenders | 183 of 194 |
| In the federal case (Operation Trendsetter, 2023) | 10 of its 12 loans |
| **Outside any known case** | **184 loans, 134 borrowers, about $4.05 million** |
| Of those, forgiven | 124 loans ($2.76 million forgiven, including interest) |
| Of those, charged off as unpaid | 52 loans ($1.12 million) |
| Federal criminal charges found against them (S.C., April 2020 to Dec. 2026) | None confirmed; name matches at a comparison group's rate |

Loan status is from the SBA's data as of Sept 30, 2024 (3 more are marked paid in full with no forgiveness recorded; the SBA withholds the status of 5).

## How the case connects

In 2023, federal prosecutors in South Carolina charged eight people from North Charleston in a pandemic-relief fraud case. Five have since been sentenced. Their 12 PPP loans plus 3 EIDL advances (pandemic disaster grants) add up exactly to the $295,841 the Justice Department said the scheme obtained, and 10 of the 12 loans carry $96,700.

That's where the investigation started: I noticed the figure in the case's loans, then asked how many other loans share it. So the link isn't independent proof of the method. What it shows is that the figure is tied to applications at the centre of a federal fraud prosecution.

## Have the other borrowers been charged?

Not that the public court record shows. I pulled every federal criminal case (indictments and informations, case type `cr`) filed in the District of South Carolina from April 2020 to December 29, 2026, from PACER's case locator: 5,502 cases, with every defendant listed. I matched all 134 borrowers outside the known case by name, along with a comparison group of 290 similar one-person borrowers from the same ZIP codes.

- **The search works.** It found 24 of 28 known South Carolina PPP defendants on their own cases; the 4 misses are listed under an alias or nickname. Starting from the names on known defendants' PPP loans, it found 9 of 12; the 3 misses are civil suits, which a criminal search leaves out.
- **Template borrowers match no more often than the comparison group.** 3 of 134 (2.2%) match a defendant's name, against 5 of 290 (1.7%). Common names alone produce matches at about that rate, and the difference is not significant (p = 0.49).
- **None of the 3 matches is a confirmed pandemic-relief case.** Two are firearms and drug cases. One has no public charge data yet.

Limits: sealed cases don't appear; magistrate-stage complaints (`mj`) and petty offences weren't pulled; state courts and other federal districts weren't searched; and PPP fraud can be charged until about 2031. The numbers could still hide a handful of charged borrowers (about 5 to 7) among chance matches, but not a broad wave of prosecutions. Not being charged isn't being cleared. ([findings](findings/2026-12-26-template-pacer-check.md))

## Where it stands

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/status-dark.svg">
  <img alt="Diagram. Established: 194 loans imply $96,700 where neighbouring figures get about 8; not lender software, 41 to 156 times more common locally; on 10 of 12 loans in a federal fraud case. Open question: 184 loans, 134 borrowers, about $4.05 million outside any known case. Checked: federal court records, no confirmed charges beyond the known case. Waiting on: local business records. Next: update the findings as records arrive." src="figures/status-light.svg" width="760">
</picture>

## What's next

Court records have been checked (above). The remaining question is waiting on business records requested from public agencies, which usually take one to two months. One owner-name list has come back, but it barely links to one-person PPP food borrowers of any kind, so it can't answer the question alone. This page will be updated either way.

| Waiting on | If it shows… | …it means |
|---|---|---|
| **Local business records** | Template "food trucks" **rarely** on record before 2020, while comparable food borrowers in the same ZIPs are | Evidence many of the businesses didn't exist. PPP required a business operating by Feb 15, 2020. |
| | **Similar** rates | The businesses may be real; the template would point to a preparer standardising income rather than invented businesses. |

## What this does and doesn't show

**Shows (high confidence):** the applications share a common, local origin, reached borrowers through four online lenders, and tie to a prosecuted case. The income on most of them wasn't the applicants' own figure, which means the applications misstated income even if a preparer reused the number in good faith.

**Shows (as of Dec. 29, 2026):** no confirmed federal criminal charges in South Carolina against the borrowers outside the known case.

**Doesn't show:** that any particular borrower knew about or intended fraud (some may have been recruited with false promises, or had their identities used); that any borrower is cleared; whether the businesses existed; or who prepared the applications. The SBA and the lenders hold that.

**Blind spot:** this only catches preparers who reuse an income figure. Rings that simply ask for the maximum loan leave no template.

## What didn't work (kept on purpose)

- **Licence and inspection lists without owner names:** no power. Other one-person food borrowers leave no trace either. ([findings](findings/2026-12-22-template-food-checks.md))
- **Free federal court index (CourtListener):** inconclusive, then superseded by the PACER search. It found only 18 of 51 known PPP defendants by name, and it lists only the lead defendant on some multi-defendant cases. ([findings](findings/2026-12-22-template-court-check.md))
- **One licensing office's owner-name list:** uninformative. Almost no one-person PPP food borrower, template or not, holds a licence there in their own name (0 of 38 template vs 1 of 55 comparison), so the test has no power. ([findings](findings/2026-12-29-template-owner-names.md))
- **One-person loans per resident by ZIP:** tracks access to credit, not fraud; rejected as a flag. ([findings](findings/2026-10-08-ppp-first-pass.md))
- **"Online lenders give out maximum loans more often":** shrinks from 3–4× to about 1.4× once period and industry are controlled. ([findings](findings/2026-10-08-ppp-first-pass.md))

## Method and rigor

- **Plans before results.** Each follow-up test's plan and reading rules were committed before the test was run; results are written up whichever way they go. This public repo is a clean copy for privacy, so it doesn't carry that history. The original timestamped history is private and available on request:

  | Test | Plan committed | Results |
  |---|---|---|
  | Food licence and inspection check | 2026-12-22 21:06 (`24d004a`) | 2026-12-22 21:10 (`c3707ae`), uninformative |
  | Federal court index check | 2026-12-22 21:10 (`c3707ae`); amended 12-23 (`e7118e8`, `d98ef5b`)\* | 2026-12-24 (`a1049bb`), inconclusive |
  | Owner-name licence check | 2026-12-29 14:06 (`0dbbf4b`) | 2026-12-29 14:08 (`aeedfe7`), uninformative |
  | PACER court check | 2026-12-26 14:14 (`3bad57b`); matcher and end date 2026-12-29 14:09 (`a104bdc`)† | 2026-12-29 15:54 (`1447ca6`), recall passed, not significant |

  \*One amendment was committed minutes after a run started, before any result was read. The findings file discloses it.

  †PACER's party search failed on the site, so the list came from its case search (criminal `cr` cases; `mj` and `po` not pulled), one year at a time, with names read from case titles. One parsing fix followed the first file. All of this happened before any match output was read. After the run, a recall-miss diagnostic was added and the script was tidied, with identical results. The findings file lists each change.
- **Controls:** every check has a comparison group, plus known defendants as a recall test. The free court index failed its own recall bar and is reported as inconclusive; the PACER search passed it.
- **Corrections are kept**, with banners, in the dated findings files.
- The original $96,700 detection and the per-lender check were exploratory, not pre-registered. The per-lender check was run to answer the most obvious objection; the stratified version was added after an outside review.
- **Known detector bias.** The round-number filter removes a different share of each income bin, and the detector's neighbour average doesn't account for that, so modest bins (about 20 to 60 loans) can look more significant than they are. A synthetic test found it. A version that scales the baseline by each bin's eligible share (`adjust=True`) is biased the other way: it inflates bins next to round figures. So it serves only as a sensitivity check, and a flag that passes under both is sturdier. Neither version corrects for overdispersion. Statewide, 20 of the 103 published flags pass under both; in the focus counties, 3 of 7. $96,700 passes under both, as do 8 of the 15 county-concentrated templates, and the lender comparison holds on those 8 (`scripts/template_detector_recheck.py`). The default is left as published, because the court checks' comparison groups were built from it.
- **Tests:** `python3 -m unittest discover tests` (synthetic data only) covers the detector, the exact tests and the licence matchers.

## Repository map

| Path | What's there |
|---|---|
| [`writeup/96700-template.md`](writeup/96700-template.md) | The full write-up. Start here. |
| [`findings/`](findings/) | Dated lab notes for every test, including failures and corrections |
| [`scripts/`](scripts/) | Analysis code (Python 3, with DuckDB and PyArrow). `ppp_templates.py` is the detector. |
| [`web/`](web/) | The interactive charts (React, TypeScript), fed by `scripts/export_web.py` |
| [`figures/`](figures/) | README charts (light and dark), from `scripts/make_figures.py` |
| [`docs/primer.md`](docs/primer.md), [`docs/sources.md`](docs/sources.md) | Field primer, and every data source evaluated |

## Reproduce

From public SBA data alone:

```sh
pip install -r requirements.txt
scripts/pull_ppp.sh                          # ~30 min: stream SBA PPP files (SC + NC, and the focus counties); stops on any failed download
python3 scripts/ppp_templates.py             # the template detector ($96,700 and others)
python3 scripts/build_db.py                  # statewide SC + NC database (some tables need the inputs below)
python3 scripts/template_platform_check.py   # per-lender check (raw and stratified)
python3 scripts/template_detector_recheck.py # spike odds (search-adjusted, with a tail check); detector sensitivity check
python3 scripts/make_figures.py              # the charts above
python3 -m unittest discover tests           # tests on synthetic data
```

Some steps need inputs that aren't published because they name private individuals: the answer key of prosecuted defendants (built from Justice Department press releases), the records-request licence lists, the PACER case list (about $26 in PACER fees to rebuild), and the court-search outputs. Scripts that need them say so at the top.

## Data and privacy

- **Data:** SBA PPP loan-level FOIA release (as of Sept 30, 2024), Justice Department press releases and court filings, the PACER Case Locator (the federal courts' case index), county and city business licence lists obtained by public records request, and SC Food Grades inspection reports.
- **Privacy:** no borrower, licensee or defendant is named in this repo. Borrower-level outputs stay off the public record. Language follows "flagged as statistically unusual", never "committed fraud", unless a court has said so.
