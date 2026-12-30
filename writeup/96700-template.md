# One income figure, 194 loans: tracing a PPP application template in the Charleston area

By Cooper DesMarteau

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/hero-dark.svg">
  <img alt="194 loans, $4.3 million in suspect loans to 140 borrowers, odds under 1 in a million that any income figure gets this busy by coincidence. Chart of every non-round $25 income figure implied by PPP loans in four counties, from $0 to $100,000: all but one sit under a ceiling of 31 loans; one orange bar, $96,700, rises to 194." src="../figures/hero-light.svg" width="760">
</picture>

**Summary**

- In spring 2021, **194 Paycheck Protection Program loans** worth **$4.3 million**, 95% of them in the Charleston, SC area, were approved for borrowers whose loan amounts all imply the same annual income: **$96,700**. Neighbouring income figures get about 8 loans each, and of the 9,024 non-round income bins in the area's loans, the next busiest holds 31. If $96,700 behaved like the other figures, the chance of any figure drawing this many loans would be under 1 in a million.
- The loans are nearly all one-person businesses: 73% claim mobile food service or food-service contracting, 95% are in Charleston, Berkeley and Dorchester counties, and all were approved between February 19 and May 29, 2021. They total **$4.3 million** across **140 borrowers**.
- The figure is **not a software default**. 183 of the 194 came through four online lenders, and within each lender the figure is **41 to 156 times more common in the Charleston area** than anywhere else they lent in the Carolinas. The source is local.
- **It links to a federal fraud case.** 10 of the 12 loans in a 2023 federal case from North Charleston carry the same figure. The other **184 loans (134 borrowers, about $4.05 million)** are not part of any public prosecution I could find. A search of the federal criminal cases filed in South Carolina since April 2020 found no confirmed charges against those borrowers. They match defendants' names no more often than a comparison group does (section 6).
- **Most of it was forgiven or written off.** Of those 184 loans, 124 were forgiven and 52 were charged off as unpaid (SBA data as of 30 September 2024).
- None of this shows what any individual borrower knew or intended. It shows that the applications had a **common origin**.

## 1. How a loan amount reveals an implied income

A PPP loan for a one-person business was set by formula: **annual income ÷ 12 × 2.5**. In 2021, second-draw loans to food and accommodation businesses (industry codes starting 72) used **3.5** instead of 2.5. So every loan amount in the SBA's public data can be run backwards to the income figure the applicant used. From 4 March 2021, sole proprietors and other Schedule C filers could use either gross income or net profit (SBA interim final rule, 86 FR 13149), so it may be either; the tax forms themselves aren't public. I call it the **implied income**. What matters here is that 194 applications used the same one.

Real incomes are messy. When people estimate, they round: to a monthly, weekly or hourly figure, or to a round annual number. So across thousands of loans, implied incomes spread out smoothly, with bumps at round numbers. A figure that isn't round, and that shows up far more often than its neighbours, is a fingerprint. It suggests many applications were filled in from the same source.

I built a detector on that idea and ran it over every PPP loan in South Carolina and North Carolina (409,241 loans):

1. Convert each loan amount to an implied income.
2. Drop human-round incomes and incomes at the $100,000 cap.
3. Compare each $25 income bin with the 76 bins within $1,000 of it (skipping the two nearest on each side).
4. Correct for testing every bin (Bonferroni).

Two cautions about the detector. Real neighbouring bins vary more than its Poisson model assumes, and its baseline doesn't account for the round-number filter removing different shares of each bin. Both make modest flags look stronger than they are. A version that scales the baseline by each bin's eligible share is biased the other way, so I use it only as a sensitivity check. 3 of the 7 flags in the four-county area pass under both, $96,700 among them. Nothing in this write-up rests on the other flags.

## 2. The $96,700 template

I first noticed the figure in the loans of a federal fraud case (section 5), then searched the whole dataset for it. The detector flags it on its own as well, and much more strongly than any other figure in the Charleston area.

| | Four-county area (Charleston, Berkeley, Dorchester SC; Mecklenburg NC; 72,859 loans) |
|---|---|
| Loans with implied income $96,700 | 194 (neighbouring bins average about 8) |
| Borrowers (distinct names) | 140 |
| Dollars | about $4.28 million |
| Where | 185 of 194 (95%) in the Charleston tri-county, which holds about 40% of the area's loans. Mostly North Charleston, Summerville and Ladson |
| Industry | 142 of 194 (73%) claim mobile food services or food service contractors. Those codes unlock the larger 3.5x second-draw formula |
| Loan amounts | exactly $20,146 (first draw) or $28,204 (second draw, food) |
| Business profile | 98% one-person. Every loan reports 1 job and "existing 2+ years" |
| When | all approved between 19 February and 29 May 2021, 67 of them in one week |
| Forgiven | 133 of 194 (forgiveness totalling $2.97 million, including interest) |
| Never repaid or forgiven (charged off) | 52 of 194 (27%), against 13.5% for 2021 one-person loans locally |

**How unusual is 194?** The plainest comparison needs no model: of the 9,024 non-round income bins in the four-county data, the next busiest holds 31 loans. This one holds 194. Putting odds on it is harder. A Poisson model, which assumes neighbouring bins vary only by chance, puts them near 10⁻¹⁹⁰. That overstates it: the neighbours vary about six times more than that model allows. A model fitted to that variation (negative binomial) gives about 10⁻¹⁴ for the $96,700 bin alone. But I didn't pick $96,700 in advance, so the fair question is how likely it is that *any* income figure gets this busy. Fitting the same kind of model to the neighbours of every $25 step in the data's range (about 28,800 of them, with $96,700 left out of the neighbourhoods) and adding up the chances gives about 1 in 90 million. That number rests on how fat the model's tail is, and the data can only check the tail up to about 30 loans. The fitted model already predicts slightly more busy bins than exist (4 bins of 31+ loans against 2 seen). Fattening its tail until it predicts about 7 such bins still leaves the odds under 1 in a million; fattening it further (to 14 predicted bins of 31+, against 2 seen) gives about 1 in 13,000. So: under 1 in a million for any model the data supports, and the computation is in `scripts/template_detector_recheck.py`. What the odds measure is that this is not coincidence. They say nothing about whether any particular loan was improper.

Statewide in SC and NC, 254 loans carry the figure. Outside the Charleston area it is rare and scattered.

## 3. Is it a lender's software? No

The first objection a fraud analyst would raise: online lenders took 2021 applications through intake platforms, and a default value or rounding rule could stamp one figure on many unrelated applications.

183 of the 194 loans came through four lenders: Fountainhead SBF (75), Harvest Small Business Finance (50), Benworth Capital (36) and Lendistry (22). A software default would travel with the lender, so the figure should appear at a similar rate wherever each lender made loans. It doesn't:

| Lender | Charleston tri-county: template loans per 1,000 one-person 2021 loans | Rest of SC and NC: per 1,000 | Ratio |
|---|---|---|---|
| Benworth Capital | 36.5 (34 of 931) | 0.89 (9 of 10,157) | 41x |
| Fountainhead SBF | 80.0 (75 of 938) | 0.51 (4 of 7,820) | 156x |
| Harvest SBF | 50.5 (50 of 991) | 0.82 (9 of 10,959) | 61x |
| Lendistry | 38.5 (22 of 572) | 0.59 (4 of 6,745) | 65x |
| All other lenders | 0.33 (2 of 6,052) | 0.28 (24 of 86,638) | 1x |

The Charleston area might simply have more of the loan types the template favours: food codes, second draws, the spring 2021 weeks. So I compared like with like: same lender, same approval week, same industry group, same draw. The ratios shrink but stay large: Benworth 33x, Fountainhead 14x, Harvest 46x, Lendistry 24x, all other lenders 1x (Mantel-Haenszel rate ratios; added after an outside review). These are imprecise: outside the area, each lender made only 4 to 7 template loans.

Within every one of the four lenders, the figure is concentrated in the Charleston area. Outside it, those same lenders almost never produced it: 26 loans out of about 35,700. That pattern fits a **local** source, such as a preparer, a referral agent or a shared filled-in form, feeding applications into four online channels. It does not fit a quirk of one lender's software. A local intake channel, such as a preparer, a referral service or a shared form, isn't an alternative to this finding; it is the kind of common origin the finding describes.

**Context on the channel.** Across 15 county-concentrated templates in SC and NC, these four lenders funded templated applications at 2 to 4 times the rate of other online lenders over the same weeks. That still holds on the 8 of those templates that pass under both versions of the detector's baseline: 11.7 to 16.5 per 1,000 against 4.2 to 5.5. A December 2022 House Select Subcommittee staff report on fintechs and PPP fraud lists three of them (Harvest, Benworth, Fountainhead) as partners of the same application platform, Womply's "Fast Lane". This is lender-level association only. The public SBA data has no field for who prepared or referred an application.

## 4. Could these be real food trucks with similar incomes?

140 unrelated people reporting exactly the same income isn't plausible as coincidence, so the income figure on these applications came from a common source, not from each applicant's records. Whether the **businesses** themselves were real is a separate question, and I tried to answer it with public data:

- **County and city business licences** (2019 to 2021, obtained by public records request) and **state mobile-food-unit inspections** (public, from August 2021): almost no template borrower leaves a trace. But almost no *other* one-person food borrower from 2021 does either (0 of 62 and 2 of 234 in the comparison groups). Even food businesses set up as companies rarely match by name. **The test has no power, so I count it as uninformative, not as evidence either way.**
- **Growth:** distinct one-person mobile-food borrowers in the tri-county rose from 10 in 2020 to 226 in 2021, about 23-fold (16-fold without the template loans). Other industries grew about 3-fold. Exploratory, but it suggests the template is part of a wider surge in one-person "food truck" applications.

Owner and permit-holder names would settle it. One licensing office's list has come back, and it is **uninformative**. It covers North Charleston, unincorporated Charleston County and a few small towns, but almost no one-person PPP food borrower, template or not, holds a licence there in their own name (0 of 38 template borrowers vs 1 of 55 comparison borrowers). Other agencies' lists are pending.

## 5. The link to a prosecuted case

In 2023, federal prosecutors in South Carolina indicted eight people from North Charleston in a pandemic-relief fraud case (Operation Trendsetter). Five have since been sentenced. Searching the SBA data for the defendants finds 12 PPP loans. Those 12, plus 3 EIDL advances, add up exactly to the $295,841 the Justice Department said the scheme obtained. 11 of the 12 sit at one apartment building.

**10 of those 12 loans carry the $96,700 figure**: 7 first draws at $20,146 and 3 second draws at $28,204, claiming mobile food service. This is where the investigation started. I saw the figure in the case's loans and then asked how many other loans share it. So the 10 of 12 isn't independent confirmation of the detector. What it does show is that the figure is tied to applications a court has already examined.

**That leaves 184 template loans outside the case**, held by 134 borrowers and worth about $4.05 million. Possible explanations include:

- a larger network than the one charged;
- a preparer who served both the prosecuted group and others;
- cases that are sealed or not yet charged;
- prosecutors charging a representative subset.

Public data can't tell these apart. Section 6 checks the court record: so far, it shows no confirmed federal charges in South Carolina beyond the known case.

**What happened to the money.** Of the 184 loans outside the case (SBA status as of 30 September 2024):
- 124 were forgiven, with forgiveness totalling $2.76 million, including interest;
- 52 were charged off as unpaid ($1.12 million);
- 3 are marked paid in full with no forgiveness recorded;
- the SBA withholds the status of 5.

All 52 charged-off loans are outside the case. Counts come from `scripts/template_outcomes.py`.

## 6. Do the other borrowers appear in federal court records?

**Short answer: no charges have been confirmed against them, and they match defendants' names no more often than a comparison group of similar borrowers.**

I ran this twice. The first attempt, on a free index, failed its own quality bar. The second, on the courts' own index, passed it.

**The PACER search.** PACER's case locator is the federal courts' index of every case, with every defendant listed. I downloaded every criminal case (indictments and informations, case type `cr`) filed in the District of South Carolina from 1 April 2020 (the PPP launch) to 29 December 2026: 5,502 cases and 7,795 defendant entries. I matched three groups against it by name:
- the 134 template borrowers outside the known case;
- 290 one-person borrowers drawn at random from the same ZIP codes;
- 207 other one-person food borrowers, for description only.

The rules, the matching code and the end date were committed before any search. The site's party search failed, so the list came from its case search, one year at a time, and one parsing fix followed the first file. The findings file lists every change.

- **First, does the search find people we know were charged?** Yes.
  - It found 24 of 28 known South Carolina PPP defendants on their own cases. In all 4 misses the court lists the defendant under another name: two only by a nickname, one by an alias surname, and one without the nickname the press release used.
  - Starting from the names on known defendants' PPP loans, it found 9 of 12. The 3 misses are civil False Claims Act suits, which a criminal search leaves out.
  - The rule set beforehand was that anything under 50% would make the result meaningless. This search cleared it easily.
- **The result.**

  | Group | Matches a defendant's name |
  |---|---|
  | Template borrowers | 3 of 134 (2.2%) |
  | Comparison borrowers | 5 of 290 (1.7%) |

  The difference is not significant (one-sided Fisher exact test, p = 0.49). Common names alone collide at about this rate. In one case, two different borrowers with the same name, in different ZIP codes, both match the same defendant.
- **The 3 template matches.** Two are on firearms and drug cases. One has no public charge data yet. None is a confirmed pandemic-relief case, and a shared name alone doesn't show it's the same person.

**How much this rules out.** A broad wave of prosecutions among these borrowers would have shown up. A handful could still hide among the chance matches: roughly 5 to 7 charged borrowers would still fit the numbers. And the search can't see some things:
- fully sealed cases;
- magistrate-stage complaints (`mj`) and petty offences (`po`), which weren't pulled;
- state courts;
- other federal districts;
- charges not yet filed. PPP fraud can be charged until about 2031.

**The first attempt (CourtListener), kept for the record.** The free CourtListener index found only 18 of 51 known South Carolina PPP defendants. Its party lists are incomplete: every entry for the Trendsetter case lists only the lead defendant, so 7 of its 8 borrowers can't be found by name. By the rule set beforehand, that result was inconclusive. It's the reason the PACER search was worth paying for.

**What it means.** The template points to a common source. Apart from the Trendsetter case, the court record shows no confirmed federal charges in South Carolina against anyone else that source touched, as of the end of 2026. That fits a preparer or promoter whose clients weren't prosecuted. It also fits cases that are sealed or not yet charged. Court records can't separate the two.

## 7. What this does and doesn't show

**Shows (high confidence):**
- The applications share a common origin.
- That origin is local to the Charleston area.
- It reached borrowers through four online lenders.
- It is tied to applications in a prosecuted case.

**Shows (high confidence, with a caveat):** the income figure on most of these applications was not the applicants' own. Even an honest preparer reusing one number would mean the applications misstated income.

**Shows (as of 29 December 2026):** no confirmed federal criminal charges in South Carolina against the borrowers outside the known case (section 6).

**Does not show:**
- that any borrower is cleared. Not being charged isn't being cleared, and sealed or future cases wouldn't show;
- that any particular borrower knew about, intended or benefited from fraud. Some may have been recruited with false promises, or had their identities used;
- whether the businesses existed (section 4);
- who prepared the applications. The SBA and the lenders hold that information; the public data doesn't.

**Blind spots.** This method only catches preparers who reuse an income figure. A ring that asks for the maximum loan, the most common amount, leaves no template. One large South Carolina prosecution covering over 400 applications is invisible to every screen I built. So the absence of a template says nothing about the absence of fraud.

## 8. What I tried that didn't work

Kept on purpose, because negative results show how much weight the positive ones can bear:

- **One-person loans per resident by ZIP:** ranks known fraud areas high, but it mostly tracks where online lenders reached Black-owned and very small businesses that banks didn't serve. That measures access to credit, not fraud, so I rejected it as a flag.
- **"Online lenders give out maximum loans more often":** shrinks from 3–4x to about 1.4x once you compare like with like (same period, same industry).
- **Property records (land use, unrelated people at one address):** no usable signal.
- **Licence and inspection matching:** no power (section 4).
- **One licensing office's owner-name list:** no power (section 4).
- **Free federal court index search:** inconclusive. It finds well under half of known PPP defendants by name, and can miss co-defendants in multi-defendant cases. Superseded by the PACER search (section 6).

## 9. Method and data

- **PPP loan-level data:** SBA public FOIA release, as of 30 September 2024. All loans in SC and NC, with a four-county focus area.
- **Validation:**
  - Justice Department press releases and court filings for pandemic-fraud cases in the District of South Carolina and the Western District of North Carolina (137 defendants).
  - The House Select Subcommittee staff report (December 2022) for lender platforms.
- **Other sources:**
  - PACER Case Locator: every federal criminal (`cr`) case in the District of South Carolina, filed April 2020 to December 2026.
  - Charleston County and North Charleston business licences, by public records request, including owner names for 2019 to 2021.
  - SC mobile food unit inspection reports, from the state's public Food Grades search.
- **Code:** template detector, platform check and the other tests are in this repository's `scripts/`. Each finding is in `findings/`, dated, with its plan written before its results where it was a pre-registered test.
- **Privacy:** no individual borrower is named anywhere. Row-level matches stay offline.

**Language:** "flagged as statistically unusual" describes a pattern in data. Only a court decides fraud.
