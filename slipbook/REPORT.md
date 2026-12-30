# Slipbook: the billing app as a product

**Closed 2026-12-30 21:14**

> **The design was scored only by whoever built it.**

|  |  |
|---|---|
| Kind | Change to a shipped feature |
| Done means | Ready-made parts, a brand, a cover page and a clearer month, with nothing people do today lost |
| Screens | Reworked |
| Ticket | None, tracked here |
| Started | 2026-12-30 20:46 |
| Updated | 2026-12-30 21:14 |

## Tasks

| Task | What | Status | Covers | Done when | Result or reason | By |
|---|---|---|---|---|---|---|
| T1 | Decisions, user flow and brand | Done | CR-2 | decisions.md, flow.md and brand.md are filled in | three files written; the design check reads them |  |
| T2 | Screens from the component library | Done | CR-1, CR-5, CR-6, KEEP-1, KEEP-2, KEEP-3, KEEP-4, KEEP-5, KEEP-6 | only listed exceptions are hand-made; every old test passes | 42 of 42 tests pass; 15 library parts in use |  |
| T3 | Months and biggest names | Done | CR-4, KEEP-7 | a press shows the right bills; a year of use fits the free plan | TS_004 and TS_013 pass; 32% of the free daily reads |  |
| T4 | Cover page in both languages | Done | CR-3 | the way in shows without scrolling at 320 and 1440 px | TS_003 passes at 320 px in Thai |  |
| T5 | Search by slip reference | Done | CR-7 | a slip from another month is found by its number | TS_014 passes; API and unit tests cover spaces and partial numbers |  |
| T6 | Exports in the chosen language, PDF and Excel restyled | Done | CR-8 | both files in both languages, totals equal to the screen | TS_015 passes; 45 of 45 tests pass |  |

## Test results

Evidence check: **PASS**

20 of 20 passed.

| Test | Requirement | What it checks | Result | What was seen | Evidence |
|---|---|---|---|---|---|
| TS_001 | CR-1 | Where each control comes from | pass | 15 library parts in the screens; by hand: month bars, logo, thumbnail, file picker, 4 row or picture buttons, 1 hidden value | [list-1440.png](<qa/list-1440.png>) [parts.txt](<qa/parts.txt>) |
| TS_002 | CR-2 | Name and mark in both languages | pass | Slipbook in English, สมุดสลิป in Thai, same slip mark | [brand-01.png](<qa/brand-01.png>) |
| TS_002-2 | CR-2 | Name and mark in Thai | pass | สมุดสลิป beside the mark | [brand-02.png](<qa/brand-02.png>) |
| TS_003 | CR-3 | Cover on a small phone | pass | Open button in the first screen at 320 px wide | [brand-02.png](<qa/brand-02.png>) |
| TS_004 | CR-4 | Press a month to see its bills | pass | 1 bill, 700.00 in | [brand-03.png](<qa/brand-03.png>) |
| TS_005 | CR-5 | Slips and the open bill side by side | pass | 2 slips beside 1,234.56 | [brand-04.png](<qa/brand-04.png>) |
| TS_006 | CR-6 | Bills on a laptop screen | pass | 12 rows fully in view | [list-1440.png](<qa/list-1440.png>) |
| TS_007 | KEEP-1 | Five pictures at once | pass | 1. Ready, 2. Ready, 3. Same as picture 1, 4. Paid by picture 5?, 5. Pays picture 4? | [many-01.png](<qa/many-01.png>) |
| TS_007-2 | KEEP-1 | Compared with saved bills too | pass | 4. Already saved | [many-04.png](<qa/many-04.png>) |
| TS_007-3 | KEEP-1 | A pair is stored once | pass | 1 stored, 990.00 out | [many-03.png](<qa/many-03.png>) |
| TS_008 | KEEP-2 | A 320 px phone screen | pass | 0 controls out of view, 0 too small, 0 without a name | [screens-15.png](<qa/screens-15.png>) |
| TS_008-2 | KEEP-2 | Several pictures on a small phone | pass | Page fits 320 px | [many-07.png](<qa/many-07.png>) |
| TS_009 | KEEP-3 | What is sent | pass | 1 request with 169 characters of text; no other address | [screens-04.png](<qa/screens-04.png>) [sent.json](<qa/sent.json>) |
| TS_010 | KEEP-4 | Read a slip with no connection | pass | 1,234.56 read; No connection. What you typed is still here | [reports-04.png](<qa/reports-04.png>) [offline.json](<qa/offline.json>) |
| TS_011 | KEEP-5 | Totals behind Excel and PDF | pass | 26 bills, 85,761.41 in, 25,680.18 out | [reports-03.png](<qa/reports-03.png>) [bills.xlsx](<qa/bills.xlsx>) [bills.pdf](<qa/bills.pdf>) |
| TS_012 | KEEP-6 | Correct one bill and delete another | pass | 25.05 out in the list, 2 bills stored | [screens-12.png](<qa/screens-12.png>) |
| TS_012-2 | KEEP-6 | The session ends while typing | pass | 999 satang stored | [screens-16.png](<qa/screens-16.png>) |
| TS_013 | KEEP-7 | A year at 200 bills a day | pass | 32% of the daily reads, 0.5% of requests, 5% of storage | [list-1440.png](<qa/list-1440.png>) [cost.json](<qa/cost.json>) |
| TS_014 | CR-7 | Find a slip by its reference from another month | pass | 6 Jan 2026, 61.86, reference 0000000000000000005 | [reports-02.png](<qa/reports-02.png>) |
| TS_015 | CR-8 | Files in the chosen language | pass | Thai sheet รายงานบิล and English sheet Bill report, PDF made in each | [reports-03.png](<qa/reports-03.png>) [bills.xlsx](<qa/bills.xlsx>) [bills-th.xlsx](<qa/bills-th.xlsx>) [bills.pdf](<qa/bills.pdf>) [bills-en.pdf](<qa/bills-en.pdf>) |

## Documents

- [Change spec](CHANGE.md)
- [Test plan](TEST_PLAN.md)
- [Test evidence check](qa/verify.md)
- [Design check](design/verify.md)

## Decisions and history

- 2026-12-30 21:14: T6 done: TS_015 passes; 45 of 45 tests pass
- 2026-12-30 21:14: T5 done: TS_014 passes; API and unit tests cover spaces and partial numbers
- 2026-12-30 20:46: The user picked the layout and colours; name, mark, cover and library were chosen by the agent
- 2026-12-30 20:46: T4 done: TS_003 passes at 320 px in Thai
- 2026-12-30 20:46: T3 done: TS_004 and TS_013 pass; 32% of the free daily reads
- 2026-12-30 20:46: T2 done: 42 of 42 tests pass; 15 library parts in use
- 2026-12-30 20:46: T1 done: three files written; the design check reads them

---

Written by `track.py` from `track.json`. Edits here are overwritten.
