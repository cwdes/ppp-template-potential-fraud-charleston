# Do $96,700-template borrowers appear in federal court records? (CourtListener check)

> **Superseded (2026-12-29):** this check was inconclusive. The follow-up on PACER's own case list passed its recall bar and found template borrowers matching South Carolina federal criminal defendants no more often than a comparison group (3 of 134 vs 5 of 290). See [`2026-12-26-template-pacer-check.md`](2026-12-26-template-pacer-check.md).

**Status: PLAN, written 2026-12-22 before any query was run. Blocked on a CourtListener API token** (the API returns 401 without one; the website's bot check stopped the October attempt, and we don't work around bot checks). Results will go in a later section; the plan stays as written.

## Question

The $96,700 template sits on 194 local loans. 10 belong to the prosecuted Operation Trendsetter case. That leaves **184 loans, held by 134 distinct borrower identities** (normalised name + ZIP), with no public prosecution found so far. Are any of those 134 parties to federal cases in the District of South Carolina, and is that more often than for comparable borrowers who don't carry the template?

## Why a court check needs controls

- **A docket hit is a name match, and names collide** (six different people in this data share one common first and last name). A hit alone is a lead, not a link.
- **RECAP, CourtListener's archive, has only the dockets someone has bought from PACER or uploaded.** It's incomplete. A null result means nothing until we know how often RECAP finds people we *know* were prosecuted.
- So the check carries a **positive control** (recall) and a **negative control** (the false-hit rate from name collisions).

## Groups (units are people, not loans)

| Group | Definition | Identities |
|---|---|---|
| Template | Distinct name + ZIP among local $96,700 loans outside the Trendsetter case | 134 |
| Negative control | Distinct name + ZIP among non-template one-person 2021 NAICS 722330/722310 loans in the tri-county (the Scope B comparison group in `2026-12-22-template-food-checks.md`) | ~230 |
| Positive control | D.S.C. answer-key defendants in PPP-related criminal cases (`outputs/answer_key_dsc.csv`, program contains PPP, case type criminal) | ~50 |

## Procedure

- Source: CourtListener REST API v4, RECAP search, court `scd` (D.S.C., district court), filed on or after 2020-04-01. Authenticated. At most 1 request per second, generic User-Agent.
- Query: the borrower's name as a quoted phrase in the party field, as given in the PPP record (person names first + last; drop middle initials in a second pass, only if the first pass finds nothing).
- **Hit tiers:**
  - **T1:** the name appears as a party on a D.S.C. docket filed 2020-04-01 or later. Name only, so a candidate, never a finding.
  - **T2:** T1, and the docket is criminal (`-cr-` docket number) or a civil case with the United States or SBA as a party, and its cause, nature of suit or docket text points to pandemic-relief fraud (18 U.S.C. 1343, 1349, 1014, 641, 1028A, 1956; "Paycheck Protection", "PPP", "SBA", "EIDL").
  - **T3:** T2, plus a case document ties the party to the PPP record itself: loan amount, lender, address or business name. Manual document review, candidates only.
- The positive and negative controls run through exactly the same code.

## How it will be read (decided now)

- **Recall first.** If the positive control's T2 recall is under 50%, a low template count is uninformative about prosecutions and will be reported as "RECAP coverage too thin to say".
- **Template vs negative control at T2:** one-sided Fisher exact, template higher, α = 0.05. A significantly higher template rate fits the template marking a fraud-linked population beyond Trendsetter. A similar rate means the court record adds nothing beyond Trendsetter.
- **T3 candidates are the only thing that could ever be said about a specific case**, and even then the write-up stays aggregate ("N of 134 template identities appear as defendants in D.S.C. pandemic-fraud cases, verified against case documents"). Names, docket numbers and documents stay in `outputs/` (gitignored).
- Language: "appears as a defendant in", never "committed". A plea or conviction is what a court said, and only that is reported.


## Amendment 2026-12-22 (same day, still before any query)

The negative control above is replaced. The food-check results (`2026-12-22-template-food-checks.md`) show that the non-template one-person food borrowers are **not a clean baseline**. They grew 16-fold in a year, almost never leave a licence or inspection trace, and include other income templates. Their court-hit rate would mix name collisions with real fraud, which would bias the comparison toward no difference.

- **Negative control (new):** a seeded random sample of about 300 distinct one-person borrowers in the same ZIPs as the template loans, approved in **2020**, outside NAICS 72, and carrying no flag from any screen (`ppp_flags.py`, bursts). Its T1/T2 rate is the name-collision baseline.
- **Food arm (kept, reported separately, not used as the baseline):** the non-template one-person 2021 food borrowers.
- **Recall caveat:** answer-key defendants come from DOJ press releases, and publicised cases are more likely to have been pulled into RECAP. Positive-control recall is therefore an **upper bound** on recall for unpublicised cases.

## Amendment 2026-12-23 (token in hand; before any template or control-group query)

Probing the API with five positive-control names, the only queries run before this amendment, showed two problems with the query as written:

- **The `party_name` filter is fuzzy without quotes.** It matched a docket where a known defendant's first name and surname belonged to two different plaintiffs.
- **An exact quoted phrase misses middle names and initials.** "First Last" won't find "First M. Last".

Changes, applied identically to every group:

- **Query:** the borrower's name tokens, dropping single letters and suffixes (JR, SR, II-IV), as a phrase with slop 2: `party_name="FIRST LAST"~2`. Slop 2 allows one middle name and a reversed order. This replaces the two-pass rule (full name, then without middle initials).
- **Verification:** a docket counts toward T1 only if one entry in its own `party` list contains all the query tokens and at most one extra token. Search hits that fail this check are counted but are not T1.
- **Pagination:** up to 5 pages (100 dockets) per name. If a name has more, a second query restricted to case names containing "USA" or "United States" makes sure criminal and government cases aren't cut off.
- **Context for reading T1:** D.S.C. hosts the national AFFF (firefighting foam) multidistrict litigation, with thousands of individual plaintiff dockets filed since 2023. T1 name collisions will be common in every group, so T2 is the tier that matters.
- **Rate:** about 3 seconds between requests, with backoff on HTTP 429. A burst of ~8 requests at 1 per second triggered a 429.
- **Comparison-group exclusions:** "no flag from any screen" means no row in the `flags` table, not in `template_loans` (any income), and not in a significant local burst (`ppp_bursts.bursts`).

**Commit timing, for the record:** the amendment above was committed (e7118e8) a few minutes after the first run launched. No result had been read at that point.

## Amendment 3, 2026-12-23 (rate limits; no group result had been read)

The first run stopped after 50 requests, all spent on positive-control names. Its output was never inspected. CourtListener's free tier is **5 requests a minute, 50 an hour and 125 a day**, confirmed on the account's usage page; the limits were cut in May 2026. One request per name (about 850) would take a week. Changes:

- **Batched queries:** about 25 names per request, as an OR of slop-2 phrases. Each name is still verified against each returned docket's own party list, exactly as before.
- **Restricted to the dockets T2 needs:** D.S.C. dockets filed on or after 2020-04-01 whose case name includes "USA", "United States" or "Small Business Administration", i.e. criminal and government-civil cases.
  - T1 over *all* dockets is dropped. It would be dominated by AFFF mass-tort collisions and was descriptive only.
  - It is replaced by **T1g**: a verified party on a criminal or government docket.
  - **T2 and the pre-registered test (template vs negative control at T2, one-sided Fisher, α 0.05) are unchanged.**
- **Pandemic-relief document mentions:** one up-front search lists the government and criminal D.S.C. dockets whose text mentions PPP, SBA or EIDL, so no per-docket search is needed. Criminal counts (the parties endpoint) are fetched only for verified criminal dockets not already in that set. "T2pan" (pandemic-specific) is **exploratory**. Note that T2's statute list (1343, 1349, 1014, 641, 1028A, 1956) includes general fraud, theft and money-laundering statutes, so name collisions with unrelated criminal cases can land in T2.
- **Recall checks, added after review:**
  - **V1:** defendants on the pandemic-relief criminal dockets RECAP holds, queried by their docket names. They are in RECAP by construction, so this tests the query form.
  - **V2:** PPP borrower names of loans matched (strong tier) to D.S.C. answer-key defendants, plus the Trendsetter loans. This tests the template group's actual name format end to end.
- **Gate:** the run aborts if V1 finds fewer than half its defendants on their own dockets.

## Results

Run 2026-12-23/24 (`scripts/template_court_check.py`, batched mode; summary in `outputs/court_check_summary.txt`, hits in `outputs/court_check_hits.csv`, both gitignored).

**Run history.** The first batched run finished V1, V2, the template and food groups by about 20:00 on 12-23, then stalled for about 15 hours in a network-error backoff that logged nothing. No summary had been written, and none was read. Commit b002755 added logging to that retry path and capped it at 5 minutes; queries and analysis are unchanged. The restart replayed the finished groups from the response cache, waited out the daily cap (the server asked for 7 hours), then ran the negative and positive groups. The final run made 127 lookups: 99 from cache, 28 live.

| Group | n | T1g | T2 | T2 % (95% CI) | T2pan |
|---|---|---|---|---|---|
| V1: known defendants, docket-format names | 17 | 17 | 17 | 100% (82–100) | 17 |
| V2: known defendants, PPP-format names | 17 | 5 | 4 | 24% (10–47) | 3 |
| Positive: D.S.C. PPP criminal defendants, DOJ-format names | 51 | 23 | 18 | 35% (24–49) | 5 |
| Template ($96,700, excl. Trendsetter) | 134 | 3 | 0 | 0% (0–2.8) | 0 |
| Food (other one-person 2021 food borrowers) | 207 | 5 | 1 | 0.5% (0.1–2.7) | 0 |
| Negative control | 290 | 4 | 0 | 0% (0–1.3) | 0 |

(Negative: 300 drawn, 10 with fewer than two usable name tokens could not be queried.)

**Reading, by the rules set in advance:**

1. **The query form works.** V1 found 17 of 17 known defendants on their own dockets, so the gate passed. Batching and the slop-2 phrase do not lose names RECAP holds.
2. **Recall fails the bar.** Positive-control T2 recall is 18/51 (35%) and PPP-format recall (V2) is 4/17 (24%). Both are under the pre-set 50%. **By the rule, the template count is uninformative: "RECAP coverage too thin to say."**
3. **Pre-registered test:** template 0/134 vs negative 0/290 at T2, one-sided Fisher p = 1. No difference. Given point 2, this says nothing about whether template borrowers were prosecuted.

**Why recall is low (diagnosed after the result; explains, doesn't change, the reading):**

- **Not findable by party name.** 28 of 51 positive-control defendants (55%) were not found on any D.S.C. criminal or government docket. Possible causes, not separated here: the docket was never bought from PACER or uploaded to RECAP; it is there without party data; or the defendant isn't among the parties listed.
- **Co-defendants can be missing from the party list.** The Trendsetter case (8 defendants) has 9 entries in the index; what the ninth is wasn't checked. Every entry lists the same single party besides the United States, the lead defendant. So 1 of the 8 Trendsetter borrower names can be found by name and 7 can't, even though their case is in the index. This isn't universal: among the 8 criminal cases with three or more entries in the response cache, 2 show this pattern and 6 list several defendants. Party data in the index is incomplete and inconsistent. Multi-defendant rings are the case type a template points to, so the gap matters most for this group.
- **Charge data is often missing.** The parties lookup returned nothing for 20 of the 73 dockets checked, every Trendsetter entry among them. So "T2?" (on a docket, no fraud indicator found) means "no fraud charge listed *or* no charge data", and it includes at least one known PPP fraud defendant.
- **Name format.** PPP borrower names and charging-document names differ (middle names, suffixes, business names). Recall dropped from 35% for DOJ-format names to 24% for PPP-format names.

**The few hits (descriptive):**

- **Template, 3 at T1g:** one civil immigration suit in which the person is the plaintiff, and two criminal cases whose listed counts are drug and firearm charges (checked in the cached charge data), with no fraud count and no pandemic-relief mention. Both carry very common surnames, so name collisions are likely. That can't be checked without documents, and it isn't worth checking: the rate (2.2%) is close to the negative control's (4 of 290, 1.4%, none with a fraud indicator) and the food arm's (5 of 207, 2.4%).
- **Food, 1 at T2:** one criminal case with a fraud statute and no pandemic-relief mention in the docket text. One hit in 207 is about the collision rate the statute list allows; nothing to follow.
- No template, food or negative-control identity is on a docket whose text mentions PPP, SBA or EIDL (T2pan 0 in all three), so there are no T3 candidates to verify. Names and docket numbers stay in `outputs/`.

**What this means for the write-up.** The court index can't add or rule out prosecutions among the 134. "Outside any public prosecution I could find" still rests on Justice Department releases and court filings (the answer key), not on this check. The check adds one useful fact: free docket search by name finds well under half of known PPP defendants, and can miss co-defendants in multi-defendant cases, so the absence of a name there means little.

**If a stronger court test is ever wanted.** PACER's Case Locator lists every party, co-defendants included. It needs a PACER account (registration and terms). Searches are billed per page, and PACER waives bills under $30 a quarter. It would need its own pre-registered plan. Not planned for this push.
