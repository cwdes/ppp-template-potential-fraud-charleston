# PPP first pass: Charleston tri-county + Mecklenburg (2026-10-08)

**Data:** SBA PPP FOIA loan-level files (release dated 2024-09-30), filtered to project county = Charleston, Berkeley, Dorchester (SC) and Mecklenburg (NC). Rebuild with `scripts/pull_ppp.sh`.
**Status:** screening only. Nothing here has been validated against known fraud yet. Every item is a red flag, not a finding.

## The dataset

| | |
|---|---|
| Loans | 72,859 |
| Total approved | $4.93B |
| Mecklenburg, NC | 43,965 |
| Charleston, SC | 18,986 |
| Berkeley, SC | 5,693 |
| Dorchester, SC | 4,215 |
| Borrower names present | 100% (small-loan files include names and addresses; some national rows are "Exemption 6") |

Top business types: LLC 20,452 · sole proprietorship 19,169 · corporation 13,498 · independent contractor 6,362 · self-employed 5,866 · S-corp 4,315.

## Signal 1 (strongest): one-person loans at the max, by lender

One-person loans = sole proprietorships, independent contractors, self-employed (31,397 loans). "At the max" = ≤1 job reported and $20,000–$20,834 (the ~$20,833 cap, which required claiming ≥$100k income).

Overall, **34%** of local one-person loans were at the max.

| Lender | At max | One-person loans |
|---|---|---|
| Bank of America | 11% | 555 |
| Wells Fargo | 12% | 640 |
| Truist | 15% | 264 |
| JPMorgan Chase | 19% | 16 |
| BSD Capital (Lendistry) | **56%** | 1,443 |
| Itria Ventures | **50%** | 1,025 |
| Harvest Small Business Finance | **48%** | 2,597 |
| Prestamos CDFI | **43%** | 4,013 |
| Cross River Bank | **41%** | 2,282 |
| Capital Plus Financial | **39%** | 2,762 |
| Fountainhead SBF | 30% | 1,937 |
| Customers Bank | 24% | 2,014 |

The eight online/fintech-channel lenders above carried **18,073 of 31,397 (58%)** local one-person loans.

**Innocent explanations to rule out before claiming anything:**
- March 2021 rule change let Schedule C filers compute the loan from **gross income** instead of net profit, making the max easier to reach legitimately; online lenders processed many of those later loans. → Split by approval date before/after the change.
- Online lenders served borrowers big banks turned away (different population, not necessarily more fraud). → Compare within industry (NAICS) and ZIP.

**Consistent with:** national academic and congressional work finding fraud indicators concentrated in fintech-channel PPP lending. The local measurement is new; the pattern is not.

### Robustness check (same day): period split + industry control — the signal shrinks but survives

`scripts/ppp_signal1_split.py`. The 3–4x figure above **overstates** the effect, because of a composition problem: 82% of fintech-channel one-person loans came after the 2021-03-03 gross-income rule, when cap shares rose for *every* lender type.

| Cap share (one-person loans) | 2020 | 2021 before 3/3 | 2021 after 3/3 |
|---|---|---|---|
| Big banks | 8% of 858 | 13% of 181 | 19% of 436 |
| Fintech-channel (8 above) | 28% of 1,642 | 41% of 1,538 | 42% of 14,893 |
| All other lenders | 19% of 3,788 | 16% of 1,427 | 31% of 6,634 |

- The rule change is real: big-bank cap share more than doubled (8% → 19%).
- The fintech gap still holds **in every period**, including 2020 under the stricter net-profit rule (28% vs 8%). Within periods it is 2.2–3.5x vs big banks, not a pooled 3–4x.
- Cross River is the one fintech-channel lender with volume in all three periods: 35% → 39% → 46%. It was already high in 2020.
- **Industry + timing control** (indirect standardization: each fintech loan gets the non-fintech cap rate of its own period × 6-digit NAICS cell): observed 6,144 max loans vs 4,472 expected = **1.37x** (15,062 loans covered). Adding ZIP gives 1.49x, but only 2,304 loans fall in cells large enough.
- "All other lenders" probably includes some online-channel lenders not on the list, which would pull the comparison rate up and make 1.37x conservative. Unverified.
- Fintech max loans are concentrated in beauty salons (812112), other personal services (812990), trucking (484110), barbers (812111), remodelers (236118), and misc. retail (453998). Those categories also show up in national PPP-fraud research.

**Revised read:** about 1.4x more max loans through fintech-channel lenders than industry and timing explain, roughly 1,700 excess loans locally. That is a real aggregate pattern, but a modest one, and it describes lenders, not any individual borrower. The next control is borrower population (income, ZIP demographics). Then the answer key shows whether this screen actually catches convicted cases.

## Signal 2: same name + same address, more than two loans

**71** name+address combinations with 3–4 loans. The program allowed two (first + second draw). Some may be duplicate records or modifications; check `LoanStatus` and dates before reading anything into it. (Names printed by `scripts/ppp_followup.py`, not recorded here.)

## Signal 3: several people at one non-office address, each at the max

**181** addresses (no suite/floor marker) where ≥3 different people each got a max one-person loan; top ones have 10–12 people. Unit numbers are stripped, so most of the top hits are probably **apartment complexes**. Needs parcel data to mean anything (5 unrelated max-loan "businesses" at one single-family house would).

## Weak or noise

- **Dollars per reported job above formula** (1,570 loans): jobs field was self-reported and often wrong. Low value alone.
- **Industry spikes by ZIP**: lawyers downtown (29401, 28204), dentists in Myers Park (28207). Real geography, not fraud.
- **Office-building clusters** (e.g. 50 borrowers at one Ballantyne office address): accountants, registered agents, coworking.
- **Same name, any address, >2 loans** (321): mostly common-name collisions. Superseded by Signal 2.

## Next

1. Answer key: DOJ PPP prosecutions in D.S.C. and W.D.N.C. → which screens catch convicted borrowers?
2. Split Signal 1 by approval date (pre/post March 2021) and within NAICS/ZIP.
3. Parcel join for Signal 3; Secretary of State formation dates for eligibility.
