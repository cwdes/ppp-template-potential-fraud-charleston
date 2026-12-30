# Beyond the max-loan screen: application templates, bursts, double-dips (2026-10-08)

**Scope:** focus counties (Charleston, Berkeley, Dorchester SC; Mecklenburg NC), 72,859 loans.
**Status:** screening, partly validated. Nothing here names or accuses an individual. A shared template or a burst shows that applications had a **common origin**: one preparer or tool. It does not show what any single borrower knew. Some borrowers in these groups may be recruits or identity-theft victims.
**Scripts:** `ppp_templates.py`, `ppp_bursts.py`, `ppp_flags.py` (dup_draw tiers, naics_to_72), `answer_key_match.py`.

## Why look past the max-loan screen

Validating against D.S.C. prosecutions (`answer_key_match.py`, 6 Charleston-area cases with matched loans) showed that the first-pass screens catch exactly one fraud type: fake one-person businesses at the max, in a ring. They miss real businesses that inflated payroll or broke size rules: 2 civil False Claims Act settlements, 1 contractor, 1 small business. Those need other data (employment benchmarks, affiliation, SoS records). Meanwhile, the obvious max-loan pattern is what investigators already chased. So the question became: **what do organized schemes leave behind that the obvious screen misses?**

## 1. Application templates: many unrelated borrowers reporting one non-round income

A PPP loan is income ÷ 12 × 2.5 (× 3.5 for second-draw food/accommodation, NAICS 72), so every loan amount implies the income the applicant reported. People round when they estimate (annual, monthly, weekly, hourly), so the detector drops "human-round" incomes, round amounts, and incomes right at the $100k cap. It scores what's left against the 76 neighbouring $25 income bins (within $1,000, skipping the two nearest on each side) (Poisson, Bonferroni over every bin).

**The $96,700 template.**

| | |
|---|---|
| Loans / distinct names | 194 / 140 |
| Dollars | ~$4.3M |
| Expected at that income, from neighbours | ~8 |
| p-value | ~10⁻¹⁹⁰ |
| Focus-county share | 95% in the Charleston tri-county (tri-county is ~40% of focus-county loans) |
| Industry | 73% claim mobile food services (722330) or food service contractors (722310), the NAICS 72 codes that unlock the 3.5x second-draw multiplier. Loan amounts are exactly $20,146 (2.5x) and $28,204 (3.5x) |
| Profile | 98% one-person; every loan reports 1 job and "existing 2+ years"; all approved 2021-02-19 to 2021-05-29, 67 in one week |
| Lenders | 183 of 194 via four online-channel lenders: Fountainhead SBF 75, Harvest SBF 50, Benworth Capital 36, Lendistry 22 (corrected 2026-12-23; originally "185 of 197") |
| Charged off | 27%, vs 13.5% for 2021 one-person loans locally |

**Link to a prosecuted case:** the D.S.C. *Operation Trendsetter* case (2023 indictment, North Charleston) reconciles exactly. Searching the 8 defendants' names finds 12 PPP loans; those plus 3 EIDL advances equal DOJ's stated $295,841 to the dollar. 11 of the 12 sit at one apartment building, and **10 of the 12 carry the $96,700 template** (7 first draws at $20,146, 3 second draws at $28,204 claiming mobile food service). That leaves **184 local template loans outside the case**, held by 134 distinct borrowers (name + ZIP) and worth about $4.05M. So most loans carrying the case's fingerprint are **not in any public prosecution we found**. Possible explanations: a larger network, a preparer who served both prosecuted and unprosecuted clients, sealed or uncharged cases, or prosecutors charging a representative subset. Any of these would be worth a reporter's question to the USAO.

**Caveat on validation:** the template was found by looking at Trendsetter's loan amounts, so "the template flag catches Trendsetter" is in-sample and proves nothing. The out-of-sample test is whether the detector, run statewide, picks out *other* prosecuted rings it never saw. (See statewide section.)

**Other candidates (weaker):**
- **$87,225:** 20 loans, 80% Charleston, 65% barbershops, April 2021, 25% charged off.
- **$98,775:** 31 loans, 26 at one lender, 28 in May 2021, food-supplement stores and mobile food.
- **$98,950:** 30 loans, 21 at one lender, half beauty salons.
- Several diffuse ones look natural.

## 2. Bursts: look-alike batches through one channel in one week

`ppp_bursts.py`: one-person loans per (county, NAICS, lender, week) cell vs. that lender's weekly volume × the county's industry mix (Poisson, Bonferroni over 18,546 cells). 67 significant bursts locally. Most are innocent (April 2020 processing waves, lenders' default NAICS codes, gig-driver waves); those have many distinct incomes. So each burst gets an income-diversity score (distinct $25 income bins ÷ loans).

**Proxy check** (charge-off as a noisy stand-in for fraud):

| 2021 bursts | Loans | Charged off |
|---|---|---|
| Low income diversity (<0.5) | 104 | **31.7%** |
| High income diversity | 1,017 | 13.0% |
| Baseline, 2021 one-person | | 13.5% |

**Confound check:** at-cap 2021 one-person loans through the *same lenders* charge off at 20.7% outside bursts vs **43.1%** inside low-diversity bursts (51 loans). So the burst effect isn't just "cap loans" or "these lenders." Low-diversity bursts include a July 2020 batch of one-person security-guard businesses at one lender in Charleston (8 of 10 charged off), spring 2021 one-person "traveler accommodation" and "outpatient care" batches in Mecklenburg, and specialized-freight batches in Charleston.

## 3. Double-dips: one business, two same-draw loans, two lenders, nothing repaid

Each business was allowed one first-draw and one second-draw loan. The match is on normalized name + address + ZIP + draw type, across different lenders, where no loan was repaid. That screens out duplicates the borrower returned.

| Tier | What | Identities | $ | Forgiven |
|---|---|---|---|---|
| 1 | same business type, amounts within 5% | 37 | $1.1M | $0.86M |
| 2 | same business type, different amounts | 42 | $1.3M | $1.1M |
| 3 | different business types | 56 | $2.3M | $2.0M |

- Tier 1 is the strongest: the same payroll figure at two lenders a few weeks apart (median ~24 days) looks like one application submitted twice. When both were forgiven, the public paid twice.
- Tier 3 could be legitimately separate legal entities (an LLC plus a personal sole proprietorship), so it is the weakest tier. It is also the shape of the known SSN/EIN trick for dodging the SBA's tax-ID duplicate check.
- None of the 6 matched D.S.C. cases trips these flags, so they're unvalidated so far.

## 4. Industry switching into NAICS 72 (weak)

239 businesses switched into a 72 code on the second draw vs 57 switching out. The asymmetry suggests reclassifying to get the 3.5x multiplier, but many "switches" start from a blank or unclassified code (data cleanup), and some are plausible (brewery → bar). Low priority.

## Statewide run: the out-of-sample test (409,241 SC+NC loans)

> **Note added 2026-12-29: the detector overstates modest templates.** A synthetic test showed that its baseline (the plain average of neighbouring bins) ignores the round-number filter removing a different share of each bin; neighbour counts are also overdispersed. A version that scales the baseline by each bin's eligible share (`templates(rows, adjust=True)`) is biased the other way: most of the flags it adds sit next to round figures. So it is a sensitivity check, not a fix. Of the 103 statewide flags, 20 pass under both. Of the 15 county-concentrated templates below, 8 pass under both: $96,700, the four Sumter-centred templates ($98,325, $96,900, $96,425, $96,325), $85,600 (Florence), $87,550 (Greenwood) and $65,800 (Pitt). The 7 that don't all have 40 to 58 loans: $92,425 (Bamberg), $68,450 (Colleton), $66,650 (Aiken), $94,875 (Sumter), $89,125, $81,425 and $78,200. Their county concentration is still unusual, but the bin test no longer backs them. The lender comparison below still holds on the 8: four lenders at 11.7 to 16.5 per 1,000 against 4.2 to 5.5. Numbers from `scripts/template_detector_recheck.py`. The text below is unchanged.

**Templates.** 103 incomes pass Bonferroni statewide. Many sit in the crowded $96k–$99.9k band and are spread across dozens of counties and lenders; those look like heaping just under the $100k cap, not preparers. **Geographic concentration** separates the ring-like ones: top-county share ÷ that county's share of all eligible loans.

| Template income | Loans | Top county (share) | Concentration | Notes |
|---|---|---|---|---|
| $92,425 | 48 | Bamberg SC (10, mostly Denmark) | 281x | landscaping; spring 2021 |
| $68,450 | 49 | Colleton SC (13, Walterboro) | 89x | |
| $98,325 | 150 | Sumter SC (73) | 43x | 4 separate Sumter-centred templates ($98,325, $96,900, $96,325, $96,425); $96,900 charges off at 36% |
| $85,600 | 101 | Florence SC (49, mostly Florence city) | 39x | 70% "marketing consulting" (541613) |
| $66,650 | 49 | Aiken SC (15, North Augusta) | 31x | |
| $96,700 | 254 | Charleston SC (108) | 9x | the Trendsetter-linked template; statewide it remains a North Charleston / Summerville / Ladson pattern |

**Does the detector find other prosecuted cases? Partly, and not provably.**
- **A military-recruitment case (D.S.C., 2022 indictment):** recruited service members (Shaw AFB in Sumter County; Fayetteville NC). Its scheme chart lists 88 applications by initials, state and amount: 45 funded, 70 of the 88 in Texas. The 4 funded SC/NC loans match the SBA data at high confidence. They identify the chart's "Financial Institution 1/2" as Capital Plus Financial and Prestamos CDFI. **They do not use the Sumter templates**: 43 of 45 funded loans are $20,832, the cap. **The four Sumter-centred templates are not explained by this case.** Schemes shaped like this one (cap amount, fintech lenders, applications tracked by burner phone numbers) are another blind spot for single-income template screens. $20,832 alone matches 14,417 SC+NC loans.
- **A large prosecuted cap-amount case (D.S.C., 400+ applications, Kingstree/Hemingway/Johnsonville):** **invisible to every screen we have.** Its 804 one-person loans look like the rest of the state: 35% at the cap (state 34%), charge-off 9% (state 12.6%), loans forgiven. A ring that asks for the cap (the most common amount) and then gets forgiveness leaves no template and no default signal. This is a real blind spot, not a tuning problem.
- The $85,600 Florence template is centred on Florence city, not that case's towns. No link claimed.
- Note on names: one D.S.C. case in the answer key carries a ringleader's surname that matches a county name; it operated in **Greer** and is unrelated to that county.

**Name-matched validation, statewide:** 15 defendants / 9 cases now match loans (2 civil FCA companies added, plus 1 individual). The screens catch 1–2 of 9 cases. Most prosecuted cases can't be name-matched, because releases name organizers, not borrowers.

**Per-resident density, tested and rejected as a flag.** One-person loans per 1,000 residents by ZIP (ACS population) ranks known-fraud geographies high: Kingstree #4 and Hemingway #25 of 1,024 ZIPs, Sumter #11/#13, North Charleston #26/#27. But the top 25 is dominated by majority-Black urban and rural ZIPs (Columbia, northwest Charlotte, rural Pee Dee/Midlands). Fintech-channel lenders demonstrably reached Black-owned and very small businesses that banks didn't, so density partly measures **access to credit, not fraud**. A screen that ranks communities this way can't distinguish a ring from successful outreach, and using it would put suspicion on whole neighbourhoods. Use only as context, or within demographically matched comparisons. The template evidence is about **identical application content**, which this confound does not touch.

## Charlotte lead: one-person "traveler accommodation" loans through one lender

Mecklenburg has no strong income template; its signal shows up as a burst. **One-person first-draw loans coded NAICS 721199 ("other traveler accommodation"), 2021:**
- Statewide, nearly all of them went through Cross River Bank. That suggests its intake mapped some applicant type (plausibly short-term-rental hosts) to this code, so the lender alone is not the signal.
- **The Charlotte excess is:** 63 in Mecklenburg vs 26 in Wake (similar population); **charged off 48% vs 15%** (Wake), against 13% for all Mecklenburg one-person loans in spring 2021 and 21% for Cross River's.
- Profile: 63 distinct names at 62 addresses across 25 ZIPs (no address cluster). Mostly exactly $20,833 (the max). All "existing 2+ years". Peak in April 2021. 34 forgiven.
- This is the same shape as the military-recruitment case (max amount through one online channel, no shared income), which template screens can't see. What surfaces it is an odd industry code concentrated in one city plus a very high default rate. **A lead, not a finding.** There's no obvious records route: NC has no short-term-rental registry and Airbnb remits occupancy tax for hosts. Cross River one-person "physicians' offices" (621111, 50 loans, 32% charged off) and "misc. retailers" (453998, 43 loans, 35%) in Mecklenburg are similar, smaller oddities.

## Which lenders funded templated applications (aggregate)

The 15 county-concentrated templates (concentration ≥9x, ≥10 loans in the top county, incl. $96,700), SC+NC, one-person loans approved 2021-03-03 onward (same window for every lender, since fewer lenders were open late in the program):

| Lender | One-person loans | In templates | Per 1,000 |
|---|---|---|---|
| Fountainhead SBF | 8,733 | 180 | **20.6** |
| BSD Capital dba Lendistry | 7,317 | 132 | **18.0** |
| Benworth Capital | 11,028 | 197 | **17.9** |
| Harvest Small Business Finance | 11,949 | 171 | **14.3** |
| Capital Plus Financial | 13,747 | 97 | 7.1 |
| Cross River Bank | 4,242 | 25 | 5.9 |
| Prestamos CDFI | 21,808 | 117 | 5.4 |
| Truist / Wells Fargo | 2,137 | 4 | ~2 |
| All lenders | 115,673 | — | 8.7 |

Four lenders funded templated applications at 2–4x the rate of other online-channel lenders over the same weeks, and they are the same four behind 183 of the 194 local $96,700 loans (corrected 2026-12-23; originally "185 of the 197"). Absolute rates are low (~2%). This describes lender channels, not borrowers. Caveat: a template routed mostly through one lender raises that lender's count by construction. The pattern holding across 15 independent templates is what makes it meaningful.

**Intake platforms (researched 2026-10-08; memo with sources in `outputs/lender_platform_research.md`):**
- **Harvest, Benworth and Fountainhead were all partners of Womply's "PPP Fast Lane"** application platform in 2021. Source: Womply's written responses to the House Select Subcommittee on the Coronavirus Crisis (exhibit batch), and the subcommittee's staff report "How Fintechs Facilitated Fraud in the Paycheck Protection Program" (2022-12-01). Harvest was Womply's largest partner, Benworth its second-largest.
- **Lendistry:** no third-party 2021 intake platform found. Its elevated template rate is unexplained.
- **Lower-rate comparison lenders:** Capital Plus and Prestamos took applications mainly through Blueacorn; Itria is Biz2Credit's affiliate; Cross River's Womply tie was referral-only and small.
- So the template screen separates **Womply-channel lenders** from Blueacorn / Biz2Credit lenders more than it separates fintechs from banks. The comparison lenders are not "clean": academic estimates of misreporting (Griffin et al.) put Capital Plus, Prestamos and Itria as high as or higher than the Womply lenders. Misreporting through them likely took a different form, e.g. max-amount loans with no shared income, which this screen can't see.
- **Timing test (inconclusive):** Benworth, Fountainhead and Harvest made 99–100% of their 2021 one-person loans inside their Womply windows, so window timing can't separate anything. Capital Plus's templated loans did *not* bunch after its Womply connection began (22% vs 24% of all its 2021 one-person loans), which suggests they came via Blueacorn.
- **Limit:** the public SBA file has no loan-agent column, so no individual loan can be attributed to a platform. This is lender-level association only.
- **Public actions so far (none adjudicates these lenders' conduct):**
  - SBA suspended Womply and Blueacorn and announced reviews of several lenders including Benworth, Fountainhead and Harvest (2022-12-08).
  - Womply and Biz2Credit paid FTC settlements over deceptive advertising, without admission (2024-03-18).
  - Blueacorn's co-founders were convicted of PPP wire-fraud conspiracy (N.D. Tex., 2025).
  - The SF Fed sued Benworth over unpaid PPP-facility advances; it settled with no admission (2024–25).
  - No DOJ False Claims Act action or SBA OIG report naming any of the four lenders was found.

## Parcel join: mostly negative, and useful anyway

`scripts/parcel_join.py` matches borrower addresses to county parcels (exact address + ZIP, then house number + street + ZIP, then + city): 69–80% of local loans match, by county. Land-use quality varies: Mecklenburg and Charleston have real assessor codes; Berkeley's are derived from building counts; Dorchester's are partly inferred (see `docs/sources.md`).

- **$96,700 template vs other 2021 one-person loans in the same ZIPs** (ZIP-weighted; match rates 78% vs 76%): single-family 67% vs 65%, apartments 23% vs 17%, commercial 1% vs 6%. The template borrowers applied from ordinary homes like their neighbours. That fits recruited real people applying from where they live, not shell or mail-drop addresses. It adds no evidence either way on fraud.
- **"Unrelated people at one house"** (≥3 different surnames, each with a one-person max loan, at a parcel classed single-family): 21 addresses / 86 loans, charged off 22.1% vs 18.8% for all one-person max loans. Barely elevated; roommates and extended families are common. At ≥2 people it is *below* baseline. Mobile-home clusters run higher (≥2 people: 38% of 29 loans), too few to mean much. **Screen B is not useful even with parcel data.**

## What would make these findings, not flags

1. **Statewide out-of-sample test** of the template and burst detectors against the other D.S.C. and W.D.N.C. cases.
2. For the $96,700 template: public court records (indictment, plea agreements, any forfeiture filings) of the Trendsetter case, to learn whether the government described a preparer and a client count. Business-registration and parcel checks on a sample of template addresses.
3. For tier-1 double-dips: SBA's own data cannot tell us the tax IDs used. A records request or an inquiry to the SBA OIG is the route; this is the kind of referral the OIG takes.
