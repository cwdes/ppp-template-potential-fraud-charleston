# Primer: public-data fraud investigation

The field goes by a few names: forensic data analysis, open-source investigation (OSINT), data journalism, fraud analytics. Written 2026-10-08 as a starting reference; expand as we learn.

## 1. The workflow

1. **Question.** "Did one-person PPP loans in Charleston go disproportionately to fake businesses?"
2. **Get the data.** Public downloads, APIs, public records requests.
3. **Clean it and resolve entities.** Which records are the same person / business / address. Most of the real work.
4. **Screen.** Flag statistical anomalies.
5. **Validate.** Check screens against known fraud.
6. **Investigate individual cases.** Business registrations, property records, court filings, social media.
7. **Corroborate.** Several independent sources pointing the same way.
8. **Publish or refer.** Journalist, inspector general, lawyer, or post it yourself.

The classic beginner mistake is stopping at step 4 and posting red flags.

## 2. A red flag isn't a finding (base rates)

Illustration with our 72,859 local loans. **Assume** 10% are fraudulent and a good screen catches 80% of fraud while wrongly flagging 10% of honest loans:

| | Count |
|---|---|
| Fraudulent loans | ~7,300 |
| Fraud correctly flagged (80%) | ~5,830 |
| Honest loans wrongly flagged (10% of ~65,500) | **~6,560** |
| **Share of flags that are actually fraud** | **~47%** |

Even a good screen produces flags that are mostly innocent. Hence validation (step 5) and individual investigation (step 6). Aggregate patterns (lender-level rates) survive noise far better than individual flags.

## 3. Answer keys

You need cases already known to be fraud:
- **DOJ press releases + court records.** Convictions name the defendant, often the lender, amount, and scheme.
- **Inspector general reports.** SBA OIG; Pandemic Response Accountability Committee (PRAC).
- **Prior research.** E.g. Griffin et al. on fintech lenders and PPP fraud.

If screens flag the convicted, they work. If not, you learn what real fraud looks like vs. what you assumed.

## 4. Entity resolution in public records

- **Common names collide.** Never match on name alone. Use name + address, name + ZIP + industry, shared phone / registered agent.
- **Addresses are dirty.** "Suite 200" vs "#200"; apartment complexes vs. single-family homes. Parcel data tells you what an address *is*.
- **The value is in linking datasets.** One dataset → anomalies. Several (PPP + registrations + property + courts + H-2B) → *networks*. Few journalists can do this; it's the edge here.
- **Tools:** DuckDB / pandas; **Splink** (open source, UK Ministry of Justice) for probabilistic matching at scale.

## 5. Getting data that isn't online

- **NC Public Records Act** (G.S. Chapter 132), **SC FOIA** (S.C. Code §30-4), federal FOIA. Agencies have deadlines and may charge reasonable fees.
- **Ask for the export, not printouts:** "All records in [system] from [date] to [date] in CSV or native format."
- **MuckRock:** file and track requests; browse what others already obtained.
- **Courts:** PACER (federal, $0.10/page); CourtListener / RECAP (free mirror of much of PACER).

## 6. Legal guardrails (practical)

- **Defamation:** truth is a defense, but "flagged as statistically unusual" ≠ "committed fraud." Write what you can prove.
- **Public data only.** Never access systems you aren't authorized to use (Computer Fraud and Abuse Act). Downloads and records requests are fine.
- **Scrape politely:** rate-limit; respect terms of service where you can.
- **Specially protected data** exists (e.g. DMV records under the Driver's Privacy Protection Act). Check before collecting.


## 7. Community

- **IRE / NICAR** (Investigative Reporters and Editors): tip sheets, training, annual data journalism conference.
- **ProPublica methodology write-ups.**
- **Bellingcat:** OSINT guides and tools.
- **ACFE** (Certified Fraud Examiners): fraud theory, e.g. the fraud triangle (pressure, opportunity, rationalization).
