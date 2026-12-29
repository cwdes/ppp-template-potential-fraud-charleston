# Were the $96,700-template "food trucks" licensed or inspected? A matched check

**Status: done 2026-12-22. Both pre-registered tests are uninformative, and the exploratory checks explain why.** The plan section was committed before any outcome was computed (commit 24d004a) and is unchanged. Results follow it.

## Why this check, and what it corrects

The October licence write-ups (`2026-10-09-county-licenses-crosscheck.md`, `2026-10-15-north-charleston-licenses.md`) reported a "template" group. In both loader scripts that group is **every locally significant template** ($96,700 plus $87,225, $98,775, $98,950 and others), not the $96,700 template alone. The Oct 15 text calls the 111 one-person loans in North Charleston ZIPs "$96,700-template loans", but only 80 $96,700 loans of any kind sit in those ZIPs. Those rows have to be recomputed for the $96,700 subset before anything is published.

Those write-ups also compared template loans with *all* unflagged one-person loans. Most of those are not food businesses at all. The fair comparison is **other one-person borrowers who claimed the same industry, in the same place and year**. If template borrowers ran food trucks as often as other one-person "food truck" borrowers did, they should leave the same traces: a food licence at their address, or an inspected mobile food unit.

## Groups (sizes known before writing; no outcomes seen)

PPP loans in the local extract with BorrowerState SC, BusinessType one-person (sole proprietor, independent contractor or self-employed), approved in 2021, NAICS 722330 (mobile food services) or 722310 (food service contractors).

- **Template:** the loan is in the $96,700 template (`ppp_templates.templates()`, income bin 96,700).
- **Comparison:** every other loan meeting the same filters.

| Scope | Definition | Template | Comparison |
|---|---|---|---|
| A: North Charleston ZIPs | BorrowerZip 29405, 29406, 29418, 29420 | 59 | 62 |
| B: Tri-county | Project county Charleston, Berkeley or Dorchester, or a ZIP in A | ~140 | ~234 |

## Data

- Licences: Charleston County list (FOIA-2026-01693) and City of North Charleston new-licence list (2026-FOIA-886), as already matched by `load_county_licenses.py` / `load_nchas_licenses.py` (`outputs/*_license_matches.csv`). Both cover Charleston County licensing jurisdictions only, so licence outcomes use Scope A only.
- Food Grades (public, `scripts/pull_foodgrades.py`): every inspection of a mobile food unit in Berkeley, Charleston and Dorchester counties, 2021-08-23 to 2026-12-18. That is 2,870 inspections of 1,119 establishment+address pairs. The site has no records before 2021-08-23. Before writing this plan I looked only at the address profile: 488 addresses have one establishment, and 42% of establishments sit at addresses shared by 3 or more (commissaries, lots).

## Outcomes

1. **L-food (Scope A, primary):** the loan has a unit-compatible street match (tier `address_name` or `address_only`) in either licence list to a licence with NAICS 722330 or 722310. A food-service licence at the borrower's address sidesteps the October problem that a sole proprietor's PPP name is a person while the licence is a trade name.
2. **FG (Scope B, primary):** the loan matches a Food Grades mobile food unit by either
   - (a) **address:** same normalised street + city, with compatible units (if both carry a unit, the units must agree), or
   - (b) **name + city:** borrower name and establishment name share at least half their tokens (Jaccard ≥ 0.5, after dropping legal suffixes and generic words such as FOOD, TRUCK, KITCHEN, GRILL, CATERING, MOBILE), in the same city.

   (a), (b) and the union are reported separately. No match on name alone (project rule).
3. **Secondary (reported, not tested):**
   - L-any (any licence NAICS, Scope A);
   - name-supported licence matches;
   - FG address matches split into commissary-like (≥3 establishments) vs not;
   - the October "template" rows recomputed for $96,700 only;
   - how many of the 10 Trendsetter template loans match anything.

## Test and how it will be read (decided now)

- One-sided Fisher exact test that the template rate is **lower** than the comparison rate, α = 0.025 for each of the two primary outcomes (Bonferroni over 2).
- **Power rule:** if, given the comparison group's count, even zero template matches could not reach p < 0.025, that outcome is **uninformative** and will be reported as such, whatever the template count.
- **Template significantly lower:** among one-person food-service borrowers in the same area and year, those carrying the template less often show a food licence or an inspected food truck. That fits the template applications describing food businesses that did not operate as permitted ones. It is aggregate evidence about the group, not about any loan. A real food truck can miss both checks: unlicensed, inspected only before Aug 2021, closed by Aug 2021, listed at a commissary, or trading under a name we can't link.
- **Not significantly lower (informative test):** a negative result. These records don't separate template borrowers from other one-person food borrowers. It will be reported as plainly as a positive.
- Counts and rates only in this file. Matched pairs, which name people, go to `outputs/` (gitignored).

## Results

From `scripts/template_food_checks.py`, run 2026-12-22 (exit 0). Summary in `outputs/template_food_checks_summary.txt`; 242 pairs in `outputs/template_food_matches.csv` (gitignored). The groups came out as planned: Scope A has 59 template and 62 comparison loans, Scope B has 140 and 234. Food Grades yielded 1,118 establishment+address pairs after address normalisation.

### Pre-registered result: both primary tests are uninformative

| Outcome | Template | Comparison | One-sided p | Power rule |
|---|---|---|---|---|
| **L-food**, Scope A: food-service licence at the address | 0 / 59 | 0 / 62 | 1 | uninformative |
| **FG**, Scope B: matches an inspected mobile food unit | 0 / 140 | 2 / 234 (0.9%) | 0.39 | uninformative |
| L-any, Scope A: any licence at the address (secondary) | 18 / 59 (30.5%) | 17 / 62 (27.4%) | 0.72 | informative, negative |
| L-name, Scope A: name-supported licence match (secondary) | 0 / 59 | 0 / 62 | 1 | uninformative |
| FG by address only, Scope B (secondary) | 0 / 140 | 1 / 234 | 0.63 | uninformative |
| FG by name + city only, Scope B (secondary) | 0 / 140 | 1 / 234 | 0.63 | uninformative |

By the rule set in advance, neither primary test can say anything. The comparison group, other one-person 2021 food-service borrowers in the same places, almost never leaves a trace either. Not one of the 121 Scope A loans, template or not, has a food-service licence at its address. Of 374 Scope B loans, 2 match an inspected food truck. When the comparison rate is near zero, a zero for the template group cannot stand out. The one informative comparison, any licence at the address, is negative: template borrowers live at licensed addresses as often as other food borrowers (30.5% vs 27.4%). Those addresses hold someone else's licence (co-location, mostly apartment complexes).

None of the 12 prosecuted Trendsetter loans (10 carry the template) has any licence or Food Grades match. That fits a fake business, but the comparison group shows the same, so it is not evidence the method works.

**The licence zero is not a code fault, but the licence check is weak for food trucks.** The food-licence match fires for 228 loans across the extract, mostly caterers, restaurants and salons sharing an address with a food licence. Yet even business-form food-truck borrowers in Charleston County (722330/722310, LLC or corporation) match a food licence at their address only 2 of 36 times (5.6%), and one-person ones 1 of 214 times (0.5%). Trucks are licensed at commissaries or under trade names, so the licence lists had little power to begin with.

### Correction to the October licence write-ups

The October "template" rows counted all local templates. For the $96,700 template alone, with the same definitions:

| | October row (all templates) | $96,700 only |
|---|---|---|
| Charleston County, county list: one-person loans / address-matched / name-supported | 175 / 28 (16.0%) / 0 | 106 / 16 (15.1%) / 0 |
| North Charleston ZIPs, city list: one-person loans / address-matched / name-supported | 111 / 27 (24.3%) / 0 | 79 / 19 (24.1%) / 0 |

Every conclusion stands: match rates sit at the unflagged one-person baselines (10.6% and 24.0%), and there are no name-supported matches. Only the counts were mislabelled. A correction note has been added to both October files.

### Exploratory (not pre-registered): is the method blind, or are the borrowers?

These checks were chosen **after** seeing the results above. They describe; they do not test.

**Positive controls.** Food-truck borrowers who were probably real trucks, matched to Food Grades the same way (tri-county, any year). The rows overlap.


| Group | Loans | Match an inspected food truck |
|---|---|---|
| 722330 loans to businesses (LLC, corporation, etc.) | 32 | 5 (15.6%) |
| 722330 loans reporting 2+ jobs | 16 | 4 (25%) |
| 722310 loans to businesses | 29 | 6 (21%) |
| **One-person 722330 loans, 2021** | **281** | **2 (0.7%)** |
| Restaurants (7225xx), businesses: co-location noise | 1,469 | 135 (9.2%) |

The evidence that the method finds food trucks is **suggestive, not strong**. Each control row is small: against the 9.2% restaurant rate, 5/32 gives one-sided p = 0.17, 4/16 p = 0.055, 6/29 p = 0.048. Pooled, the business-form food borrowers reach 11/61 (18%), p = 0.026. The restaurant rate is also an impure floor, because some restaurants run trucks. Still, one-person 2021 "food truck" borrowers, template or not, almost never match (0.7%).

**The confound that stops a conclusion.** A business-form borrower carries a trade name and often a commercial address, and both link to a truck's inspection record. A one-person borrower's PPP name is a person and the address is a home, so a real one-person truck links only if it was inspected at the owner's home address. So 0.7% may mean these borrowers weren't operating permitted food trucks, or only that one-person trucks can't be linked this way. This data cannot tell those apart. Permit records that list the **permit holder's** name (SCDA, pre-Aug-2021) or licences with **owner** names (North Charleston) would. They are what the follow-up records requests ask for.

**Context: one-person "mobile food services" borrowers surged in 2021.** Distinct one-person borrowers (normalised name + ZIP) with a loan approved in each year:

| | 2020 | 2021 | Growth |
|---|---|---|---|
| Tri-county, NAICS 722330 | 10 | 226 | 23x |
| … excluding the $96,700 template | 10 | 161 | 16x |
| Tri-county, other NAICS 72 codes | 70 | 348 | 5.0x |
| Tri-county, all other industries | 2,449 | 7,633 | 3.1x |
| Mecklenburg, NAICS 722330 | 13 | 94 | 7.2x |

(Counted by loan instead, the tri-county 722330 figures are 10 → 281, or 28x. A borrower with a first and second draw in 2021 counts twice that way.)

One-person loans grew everywhere in 2021, when the SBA let sole proprietors use gross income. In the tri-county, though, "mobile food services" grew five to seven times faster than other industries, and about twice as fast as the same code in Mecklenburg, even without the template. The 2020 base is tiny (10 loans), so the ratio is noisy. NAICS 72 also unlocked the 3.5x second-draw multiplier, which gave any applicant, honest or not, a reason to pick a food code. This is context for the template, not a finding about any group of borrowers.

**Name matching against licences doesn't help either (exploratory, added the same day).** Borrower name vs food-licence name (722330/722310 in the county list, 232 licences), Jaccard ≥ 0.5 after dropping generic words, same city:

| Group (Charleston County or North Charleston ZIPs) | Loans | Name + city match to a food licence |
|---|---|---|
| Template, one-person 2021 | 91 | 0 |
| Comparison, one-person 2021 | 130 | 0 |
| Control: business-form food borrowers, any year | 41 | 1 (2.4%) |

Even business-form borrowers almost never match on name. The licence lists cannot answer the question by address or by name. Only owner or permit-holder names can, which is what the follow-up records requests asked for (sent 2026-12-22).

### What it shows

- **The pre-registered test cannot judge the template**, because other one-person food borrowers also leave no trace. Reported as planned.
- **The $96,700 template is not unusual among local one-person "food truck" loans in having no licence or inspection trace. Almost none of them has one.** Whether that reflects the borrowers or the linking method is open, for the reason above.
- **The comparison group may itself be contaminated.** It grew 16-fold in a year, almost never leaves a trace, and includes loans in other income templates. If many of its borrowers also weren't running food trucks, a matched comparison against it is biased toward "no difference". That is a reason the null here cannot clear the template, and a reason future checks need a cleaner baseline.
- The positive controls suggest (pooled n = 61, p = 0.026) that the inspection data can find business-form trucks, so the next step is records with personal permit-holder or owner names, not more address matching.
- For the write-up: this is an honest negative with a clear reason, and it points to the one record that would settle it.
