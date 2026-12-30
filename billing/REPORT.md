# Billing app screens, designed

**Closed 2026-12-30 20:07**

> **The design was scored only by whoever built it.**

|  |  |
|---|---|
| Kind | Change to a shipped feature |
| Done means | The same app with a look the user picked, and nothing people could do is lost |
| Screens | Reworked |
| Ticket | None, tracked here |
| Started | 2026-12-30 19:25 |
| Updated | 2026-12-30 20:07 |

## Tasks

| Task | What | Status | Covers | Done when | Result or reason | By |
|---|---|---|---|---|---|---|
| T1 | Rebuild the screens in the picked look | Done | CR-1, CR-2, CR-3, CR-4, CR-5, CR-6, CR-7, CR-8, CR-9, KEEP-1, KEEP-2, KEEP-3, KEEP-4 | every old test passes on the new screens | Old tests pass on the new screens; four fields first, the picture beside the amount, one press per period |  |
| T2 | Scan several pictures and check them against each other | Done | CR-10, CR-11, CR-12 | repeats, saved slips and a paid bill are named; nothing is stored twice | Five pictures at once: the repeat, the saved slip and the paid bill are named, and only new bills are stored |  |

## Test results

Evidence check: **PASS**

33 of 33 passed.

| Test | Requirement | What it checks | Result | What was seen | Evidence |
|---|---|---|---|---|---|
| TS_001 | CR-1 | The form starts with four fields | pass | 3 boxes and one choice, More details: Siam Commercial Bank | [ease-03.png](<qa/ease-03.png>) |
| TS_002 | CR-2 | The picture is beside the amount and grows on a press | pass | 168 px to 410 px high | [ease-07.png](<qa/ease-07.png>) |
| TS_003 | CR-3 | Delete asks once more | pass | Delete for good? 3 stored | [screens-11.png](<qa/screens-11.png>) |
| TS_003-2 | CR-3 | Correct one bill and delete another | pass | 25.05 out in the list, 2 bills stored | [screens-12.png](<qa/screens-12.png>) |
| TS_004 | CR-4 | Last month in one press | pass | 2 bills, 2026-11-01 to 2026-11-30 | [ease-01.png](<qa/ease-01.png>) |
| TS_004-2 | CR-4 | Own dates | pass | 1 bill | [ease-02.png](<qa/ease-02.png>) |
| TS_005 | CR-5 | A dropped picture is read | pass | 1,234.56 | [ease-06.png](<qa/ease-06.png>) |
| TS_006 | CR-6 | Scan stays in reach on a phone | pass | Button 12 px from the bottom, last bill in view | [ease-08.png](<qa/ease-08.png>) |
| TS_006-2 | CR-6 | An open bill has the whole phone screen | pass | Save ends at 587 of 844 px | [ease-09.png](<qa/ease-09.png>) |
| TS_007 | CR-7 | Names already used are offered | pass | TEST SHOP, SAMPLE WATER CO and the two ทดสอบ names are offered | [ease.txt](<qa/ease.txt>) |
| TS_008 | CR-8 | Another bill does not replace unsaved typing | pass | Save or cancel this bill first. | [ease-05.png](<qa/ease-05.png>) |
| TS_009 | CR-9 | The look comes from the design record | pass | 12 colours and 11 parts, each with a reference, 0 differences | [system.txt](<qa/system.txt>) |
| TS_010 | KEEP-1 | The saved bill is in the list and the database | pass | 1,234.56 in the list, 123456 satang stored | [screens-04.png](<qa/screens-04.png>) |
| TS_010-2 | KEEP-1 | The same slip is refused | pass | This slip is already saved: นายทดสอบ นามสมมุติ, 30 Dec 2026. 1 stored | [screens-06.png](<qa/screens-06.png>) |
| TS_010-3 | KEEP-1 | A changed code is not used | pass | The QR code is damaged or was changed, so its details were not used. | [screens-08.png](<qa/screens-08.png>) |
| TS_010-4 | KEEP-1 | Filter by name | pass | 1,234.56 in, 0.00 out | [screens-13.png](<qa/screens-13.png>) |
| TS_010-5 | KEEP-1 | A wrong passcode is refused | pass | That passcode is not right. | [screens-01.png](<qa/screens-01.png>) |
| TS_010-6 | KEEP-1 | Read a slip with no connection | pass | 1,234.56: No connection. What you typed is still here, so save again when you are online. | [reports-03.png](<qa/reports-03.png>) |
| TS_010-7 | KEEP-1 | Excel report | pass | 620 bills, 1783140.15 in, 598214.75 out, reference 0000000000000000359 | [bills.xlsx](<qa/bills.xlsx>) |
| TS_010-8 | KEEP-1 | The list behind the PDF report | pass | 26 bills, 85,761.41 in, 25,680.18 out | [reports-02.png](<qa/reports-02.png>) |
| TS_010-9 | KEEP-1 | The session ends while typing | pass | 999 satang stored | [screens-16.png](<qa/screens-16.png>) |
| TS_011 | KEEP-2 | Every other field is one press away | pass | 6 more fields, note typed | [ease-04.png](<qa/ease-04.png>) |
| TS_011-2 | KEEP-2 | Switch to Thai with a form open | pass | บันทึก / กำลังพิมพ์ | [screens-14.png](<qa/screens-14.png>) |
| TS_012 | KEEP-3 | The picture stays on the device | pass | 1 request, 169 characters of text, no other address contacted | [sent.json](<qa/sent.json>) |
| TS_013 | KEEP-4 | A 320 px phone screen | pass | Page width fits 320 px, 0 amounts or buttons out of view, 0 controls too small, 0 without a name | [screens-15.png](<qa/screens-15.png>) |
| TS_013-2 | KEEP-4 | Several pictures on a small phone | pass | No sideways scroll | [many-07.png](<qa/many-07.png>) |
| TS_014 | CR-10 | Five pictures at once | pass | 1. Ready, 2. Ready, 3. Same as picture 1, 4. Paid by picture 5?, 5. Pays picture 4? | [many-01.png](<qa/many-01.png>) |
| TS_014-2 | CR-10 | Compared with saved bills too | pass | 1. Ready, 2. Same as picture 1, 3. Ready, 4. Already saved | [many-04.png](<qa/many-04.png>) |
| TS_015 | CR-10 | The rules that compare pictures | pass | Five groups of comparisons give the expected answer, with repeats, saved slips and two possible matches | [unit.txt](<qa/unit.txt>) |
| TS_016 | CR-11 | A bill and its slip open as one | pass | Same amount as picture 5. Saved as one bill. | [many-02.png](<qa/many-02.png>) |
| TS_016-2 | CR-11 | The pair is stored once | pass | 1 stored, 990.00 out | [many-03.png](<qa/many-03.png>) |
| TS_017 | CR-12 | Only new bills are stored | pass | 3 stored, left: 2. Already saved, 4. Already saved | [many-05.png](<qa/many-05.png>) |
| TS_017-2 | CR-12 | Repeats are refused even when the list hides them | pass | 3 stored, before: 1. Ready, 2. Ready | [many-06.png](<qa/many-06.png>) |

## Documents

- [Change spec](CHANGE.md)
- [Test plan](TEST_PLAN.md)
- [Test evidence check](qa/verify.md)
- [Design check](design/verify.md)

## Decisions and history

- 2026-12-30 20:04: The user picked layout B with colours A and asked for it to be easier to use; the way it became easier is the agent's reading of that
- 2026-12-30 20:04: T2 done: Five pictures at once: the repeat, the saved slip and the paid bill are named, and only new bills are stored
- 2026-12-30 20:04: T1 done: Old tests pass on the new screens; four fields first, the picture beside the amount, one press per period

---

Written by `track.py` from `track.json`. Edits here are overwritten.
