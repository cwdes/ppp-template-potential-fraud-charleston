# One income figure, 194 loans: tracing a PPP application template in the Charleston area

By Cooper DesMarteau

**Summary**

- In spring 2021, **194 Paycheck Protection Program loans**, 95% of them in the Charleston, SC area, were approved for borrowers who all reported the same annual income: **$96,700**. Chance predicts about 8. The probability of seeing 194 by chance is around 10⁻¹⁹⁰.
- The loans are nearly all one-person businesses: 73% claim mobile food service or food-service contracting, 95% are in Charleston, Berkeley and Dorchester counties, and all were approved between February 19 and May 29, 2021. They total **$4.3 million** across **140 borrowers**.
- The figure is **not a software default**. 183 of the 194 came through four online lenders, and within each lender the figure is **41 to 156 times more common in the Charleston area** than anywhere else they lent in the Carolinas. The source is local.
- **It links to a federal fraud case.** 10 of the 12 loans in a 2023 federal case from North Charleston carry the same figure. The other **184 loans (134 borrowers, about $4.05 million)** are not part of any public prosecution I could find. A search of federal court records was inconclusive (section 6).
- None of this shows what any individual borrower knew or intended. It shows that the applications had a **common origin**.

## 1. How a loan amount reveals a claimed income

A PPP loan for a one-person business was set by formula: **annual income ÷ 12 × 2.5**. In 2021, second-draw loans to food and accommodation businesses (industry codes starting 72) used **3.5** instead of 2.5. So every loan amount in the SBA's public data can be run backwards to the income the applicant reported.

Real incomes are messy. When people estimate, they round: to a monthly, weekly or hourly figure, or to a round annual number. So across thousands of loans, implied incomes spread out smoothly, with bumps at round numbers. A figure that isn't round, and that shows up far more often than its neighbours, is a fingerprint. It suggests many applications were filled in from the same source.

I built a detector on that idea and ran it over every PPP loan in South Carolina and North Carolina (409,241 loans):

1. Convert each loan amount to an implied income.
2. Drop human-round incomes and incomes at the $100,000 cap.
3. Compare each $25 income bin with the 76 bins within $1,000 of it (skipping the two nearest on each side).
4. Correct for testing every bin (Bonferroni).

## 2. The $96,700 template

I first noticed the figure in the loans of a federal fraud case (section 5), then searched the whole dataset for it. The detector flags it on its own as well, and much more strongly than any other figure in the Charleston area.

| | Four-county area (Charleston, Berkeley, Dorchester SC; Mecklenburg NC; 72,859 loans) |
|---|---|
| Loans with implied income $96,700 | 194 (expected from neighbouring bins: about 8) |
| Borrowers (distinct names) | 140 |
| Dollars | about $4.28 million |
| Where | 185 of 194 (95%) in the Charleston tri-county, which holds about 40% of the area's loans. Mostly North Charleston, Summerville and Ladson |
| Industry | 142 of 194 (73%) claim mobile food services or food service contractors. Those codes unlock the larger 3.5x second-draw formula |
| Loan amounts | exactly $20,146 (first draw) or $28,204 (second draw, food) |
| Business profile | 98% one-person. Every loan reports 1 job and "existing 2+ years" |
| When | all approved between 19 February and 29 May 2021, 67 of them in one week |
| Never repaid or forgiven (charged off) | 27%, against 13.5% for 2021 one-person loans locally |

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

Within every one of the four lenders, the figure is concentrated in the Charleston area. Outside it, those same lenders almost never produced it: 26 loans out of about 35,700. That pattern fits a **local** source, such as a preparer, a referral agent or a shared filled-in form, feeding applications into four online channels. It does not fit a quirk of one lender's software.

**Context on the channel.** Across 15 county-concentrated templates in SC and NC, these four lenders funded templated applications at 2 to 4 times the rate of other online lenders over the same weeks. A December 2022 House Select Subcommittee staff report on fintechs and PPP fraud lists three of them (Harvest, Benworth, Fountainhead) as partners of the same application platform, Womply's "Fast Lane". This is lender-level association only. The public SBA data has no field for who prepared or referred an application.

## 4. Could these be real food trucks with similar incomes?

140 unrelated people reporting exactly the same income isn't plausible as coincidence, so the income figure on these applications came from a common source, not from each applicant's records. Whether the **businesses** themselves were real is a separate question, and I tried to answer it with public data:

- **County and city business licences** (2019 to 2021, obtained by public records request) and **state mobile-food-unit inspections** (public, from August 2021): almost no template borrower leaves a trace. But almost no *other* one-person food borrower from 2021 does either (0 of 62 and 2 of 234 in the comparison groups). Even food businesses set up as companies rarely match by name. **The test has no power, so I count it as uninformative, not as evidence either way.**
- **Growth:** distinct one-person mobile-food borrowers in the tri-county rose from 10 in 2020 to 226 in 2021, about 23-fold (16-fold without the template loans). Other industries grew about 3-fold. Exploratory, but it suggests the template is part of a wider surge in one-person "food truck" applications.

Owner and permit-holder names would settle it, and they have been requested from the agencies that hold them.

## 5. The link to a prosecuted case

In 2023, federal prosecutors in South Carolina indicted eight people from North Charleston in a pandemic-relief fraud case (Operation Trendsetter). Five have since been sentenced. Searching the SBA data for the defendants finds 12 PPP loans. Those 12, plus 3 EIDL advances, add up exactly to the $295,841 the Justice Department said the scheme obtained. 11 of the 12 sit at one apartment building.

**10 of those 12 loans carry the $96,700 figure**: 7 first draws at $20,146 and 3 second draws at $28,204, claiming mobile food service. This is where the investigation started. I saw the figure in the case's loans and then asked how many other loans share it. So the 10 of 12 isn't independent confirmation of the detector. What it does show is that the figure is tied to applications a court has already examined.

**That leaves 184 template loans outside the case**, held by 134 borrowers and worth about $4.05 million. Possible explanations include:

- a larger network than the one charged;
- a preparer who served both the prosecuted group and others;
- cases that are sealed or not yet charged;
- prosecutors charging a representative subset.

Public data can't tell these apart.

## 6. Do the other borrowers appear in federal court records?

I searched CourtListener's federal docket index for all 134 borrowers, looking for South Carolina criminal or government cases filed since April 2020 with a fraud charge. I also searched for two comparison groups: 290 randomly drawn one-person borrowers from the same ZIP codes, and 207 other one-person food borrowers. Before running it, I set a rule: if the search couldn't find at least half of the PPP defendants we already know about, a low count for the template group would mean nothing.

**It couldn't, so the check is inconclusive.**

- **The search itself works.** Given defendants exactly as the index records them, it found 17 of 17.
- **The index doesn't.** It found only 18 of 51 known South Carolina PPP defendants (35%). Starting from the names on their PPP loans, it found 4 of 17 (24%).
- **Results:** none of the 134 template borrowers, and none of the 290 comparison borrowers, could be tied to a federal fraud case. Three template names matched other federal cases (an immigration suit and two drug and firearm cases), at about the comparison group's rate, which is what common names colliding looks like. Given the recall, none of this says anything either way.

The diagnosis was the most useful part. The free index only has cases someone has bought from the court system or uploaded, and its party lists are incomplete. The Trendsetter case is in the index, but every one of its entries lists only the lead defendant, so 7 of its 8 borrowers can't be found by name. Not every multi-defendant case looks like that, but enough do that a missing name means little. Rings are what a template points to, so this gap matters most here. A real test would need PACER's own case locator, which lists every party.

So the claim stays where it was: these 184 loans aren't in any Justice Department release or court filing I found, and the free court index can neither add cases nor rule them out.

## 7. What this does and doesn't show

**Shows (high confidence):**
- The applications share a common origin.
- That origin is local to the Charleston area.
- It reached borrowers through four online lenders.
- It is tied to applications in a prosecuted case.

**Shows (high confidence, with a caveat):** the income figure on most of these applications was not the applicants' own. Even an honest preparer reusing one number would mean the applications misstated income.

**Does not show:**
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
- **Federal court index search:** inconclusive. It finds well under half of known PPP defendants by name, and can miss co-defendants in multi-defendant cases (section 6).

## 9. Method and data

- **PPP loan-level data:** SBA public FOIA release, as of 30 September 2024. All loans in SC and NC, with a four-county focus area.
- **Validation:**
  - Justice Department press releases and court filings for pandemic-fraud cases in the District of South Carolina and the Western District of North Carolina (137 defendants).
  - The House Select Subcommittee staff report (December 2022) for lender platforms.
- **Other sources:**
  - Charleston County and North Charleston business licences, by public records request.
  - SC mobile food unit inspection reports, from the state's public Food Grades search.
- **Code:** template detector, platform check and the other tests are in this repository's `scripts/`. Each finding is in `findings/`, dated, with its plan written before its results where it was a pre-registered test.
- **Privacy:** no individual borrower is named anywhere. Row-level matches stay offline.

**Language:** "flagged as statistically unusual" describes a pattern in data. Only a court decides fraud.
