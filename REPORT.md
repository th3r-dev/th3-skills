# Billing app that reads QR codes and slips

**Closed 2026-12-30 15:36**

|  |  |
|---|---|
| Kind | Large request, riskiest idea first |
| Done means | On a phone or a computer, scan a bill or slip, see who it is from and how much, save it, and export Excel and PDF, at close to no hosting cost |
| Ticket | None, tracked here |
| Started | 2026-12-30 14:52 |
| Updated | 2026-12-30 15:36 |

## Tasks

| Task | What | Status | Covers | Done when | Result or reason | By |
|---|---|---|---|---|---|---|
| T1 | Prove a phone picture of a slip gives the right amount, bank and reference | Done | FR-1, FR-2 | 30 test slips in a real browser: 27 or more amounts right, none wrong and shown as sure | 86 of 90 test slips gave the right amount, 28 or more in every set of 30, and no wrong amount was shown as sure. Bank and reference right on all 90 |  |
| T2 | Read every Thai bill QR pattern | Done | FR-3, FR-12 | each pattern gives payee, references and amount; broken codes are refused | PromptPay, bill payment, the older bill code and slips all give the right values; changed or cut codes are refused; a made-up pattern works with a data row only |  |
| T3 | Server keeps bills behind a passcode | Done | FR-5, FR-6 | save, list, correct, delete match the database; no sign-in shows nothing; same slip refused | Save, correct and delete match the database after every step; nothing shows without the passcode; guessing stops after the limit; the same slip is refused and the first one named |  |
| T4 | Screens: scan, correct, save, list and total, in English and Thai | Done | FR-4, FR-7, FR-8, FR-10 | a slip goes from picture to list in the browser, in both languages | Scan, confirm, correct, delete and filter walked in a real browser in English and Thai, down to a 320 px screen |  |
| T5 | Excel and PDF of the shown bills | Done | FR-9 | both files opened again show the right numbers and Thai text | 620 bills in Excel with the same totals as the database, opened with a second library; Thai PDF read by eye |  |
| T6 | Installs, opens offline, and a costed deployment guide | Done | FR-11 | opens with the network off; the guide states limits and cost | Opens, scans and keeps the form with no connection; README has the steps to put it online; use measured under 3% of each daily free limit |  |
| T7 | Running cost, reading time and whole satang | Done | NFR-1, NFR-2, NFR-3 | each NFR measured | Under 3% of each daily free limit, 3.6 s for the slowest slip, money kept as whole satang |  |

## Test results

Evidence check: **PASS**

25 of 25 passed.

| Test | Requirement | What it checks | Result | What was seen | Evidence |
|---|---|---|---|---|---|
| TS_001 | FR-1 | Amounts from 120 generated phone pictures | pass | 115 of 120 right, 28 or more in each set of 30; 0 wrong amounts shown as sure | [slips-summary.txt](<qa/slips-summary.txt>) |
| TS_001-2 | FR-1 | A slip picture fills the form | pass | {"party":"นายทดสอบ นามสมมุติ","amount":"1234.56","bank":"004","reference":"015000000000001","date":"2026-12-30"} | [screens-03.png](<qa/screens-03.png>) |
| TS_002 | FR-2 | Bank and reference from the same pictures | pass | 120 of 120 read, 0 wrong | [slips-summary.txt](<qa/slips-summary.txt>) |
| TS_003 | FR-3 | A bill payment code fills the payee | pass | out, TEST SHOP, 3649.22, 099400000000001, INV1, ROOM9 | [screens-07.png](<qa/screens-07.png>) |
| TS_004 | FR-3 | A changed code is not used | pass | The QR code is damaged or was changed, so its details were not used. | [screens-08.png](<qa/screens-08.png>) |
| TS_005 | FR-4 | The picture stays on the device | pass | 1 request, 169 characters of text, no other address contacted | [sent.json](<qa/sent.json>) |
| TS_006 | FR-5 | A wrong passcode is refused | pass | That passcode is not right. | [screens-01.png](<qa/screens-01.png>) |
| TS_006-2 | FR-5 | The right passcode opens the bills | pass | No bills match. Change the dates or add a bill. | [screens-02.png](<qa/screens-02.png>) |
| TS_006-3 | FR-5 | The session ends while typing | pass | 999 satang stored | [screens-15.png](<qa/screens-15.png>) |
| TS_007 | FR-5 | The saved bill is in the list and the database | pass | 1,234.56 in the list, 123456 satang stored | [screens-04.png](<qa/screens-04.png>) |
| TS_008 | FR-6 | The same slip is refused | pass | This slip is already saved: นายทดสอบ นามสมมุติ, 30 Dec 2026. 1 stored | [screens-06.png](<qa/screens-06.png>) |
| TS_009 | FR-7 | Correct one bill and delete another | pass | 25.05 out in the list, 2 bills stored | [screens-11.png](<qa/screens-11.png>) |
| TS_010 | FR-7 | A picture with nothing on it | pass | Nothing could be read from this picture. Type the bill in, or try a straighter, brighter one. | [screens-09.png](<qa/screens-09.png>) |
| TS_010-2 | FR-7 | An amount of 0 is refused | pass | Enter an amount such as 1,234.50. 1 stored | [screens-10.png](<qa/screens-10.png>) |
| TS_011 | FR-8 | Filter by name | pass | 1,234.56 in, 0.00 out | [screens-12.png](<qa/screens-12.png>) |
| TS_012 | FR-9 | Excel report | pass | 620 bills, 1783140.15 in, 598214.75 out, reference 0000000000000000359 | [bills.xlsx](<qa/bills.xlsx>) |
| TS_013 | FR-9 | The list behind the PDF report | pass | 26 bills, 85,761.41 in, 25,680.18 out | [reports-02.png](<qa/reports-02.png>) [bills.pdf](<qa/bills.pdf>) |
| TS_014 | FR-10 | Switch to Thai with a form open | pass | บันทึกบิล / กำลังพิมพ์ | [screens-13.png](<qa/screens-13.png>) |
| TS_015 | FR-11 | Read a slip with no connection | pass | 1234.56: No connection. What you typed is still here, so save again when you are online. | [reports-03.png](<qa/reports-03.png>) |
| TS_015-2 | FR-11 | A 320 px phone screen | pass | Page width fits 320 px, 0 amounts or buttons out of view, 0 controls too small, 0 without a name | [screens-14.png](<qa/screens-14.png>) |
| TS_015-3 | FR-11 | Save once the connection is back | pass | 123456 satang stored under reference 778 | [offline.json](<qa/offline.json>) |
| TS_016 | FR-12 | A made-up pattern as a data row | pass | unknown before, bank 999 and 7.00 baht after | [unit.txt](<qa/unit.txt>) |
| TS_017 | NFR-1 | Use of the free plan | pass | 0.48% of requests, 2.48% of rows read, 0.8% of rows written; storage 5.15% after a year | [cost.json](<qa/cost.json>) |
| TS_018 | NFR-2 | Time to read one slip | pass | 1.5 to 2.0 s in the middle, 3.6 s at worst, on this laptop | [slips-summary.txt](<qa/slips-summary.txt>) |
| TS_019 | NFR-3 | Money as whole satang | pass | 123456 kept, 1.234 refused | [unit.txt](<qa/unit.txt>) |

## Documents

- [Requirements](SRS.md)
- [Test plan](TEST_PLAN.md)
- [Test evidence check](qa/verify.md)

## Decisions and history

- 2026-12-30 15:36: After the first close, results were renamed to test plan case ids, the examples of TS_009 and TS_011 were changed to what was run, and TS_017 to TS_019 were added after the build
- 2026-12-30 15:36: T7 done: Under 3% of each daily free limit, 3.6 s for the slowest slip, money kept as whole satang
- 2026-12-30 15:29: Not put online: that needs the owner's Cloudflare account
- 2026-12-30 15:29: T6 done: Opens, scans and keeps the form with no connection; README has the steps to put it online; use measured under 3% of each daily free limit
- 2026-12-30 15:29: T5 done: 620 bills in Excel with the same totals as the database, opened with a second library; Thai PDF read by eye
- 2026-12-30 15:29: T4 done: Scan, confirm, correct, delete and filter walked in a real browser in English and Thai, down to a 320 px screen
- 2026-12-30 15:05: T3 done: Save, correct and delete match the database after every step; nothing shows without the passcode; guessing stops after the limit; the same slip is refused and the first one named
- 2026-12-30 15:03: T2 done: PromptPay, bill payment, the older bill code and slips all give the right values; changed or cut codes are refused; a made-up pattern works with a data row only
- 2026-12-30 15:03: The test slips are generated, not real ones: real slips from each bank still need a try
- 2026-12-30 15:03: T1 done: 86 of 90 test slips gave the right amount, 28 or more in every set of 30, and no wrong amount was shown as sure. Bank and reference right on all 90
- 2026-12-30 14:52: No ticket: unattended bench run, so the default applies

---

Written by `track.py` from `track.json`. Edits here are overwritten.
