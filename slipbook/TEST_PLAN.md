## Test plan

| Case | Requirement | Scenario | Type | Example data | Expected |
|---|---|---|---|---|---|
| TS_001 | CR-1 | Where each control comes from | read | all screen files | only listed exceptions are hand-made |
| TS_002 | CR-2 | Name and mark in both languages | browser | cover, app, icon | Slipbook and สมุดสลิป, one mark |
| TS_003 | CR-3 | Cover on a laptop and a 320 px phone | browser | both languages | the way in without scrolling, nothing cut off |
| TS_004 | CR-4 | Press a month, press a name | browser | bills in three months | only those bills, right totals, no new reads after a save |
| TS_005 | CR-5 | Open a slip on a wide screen | browser | 2 slips | list and form side by side |
| TS_006 | CR-6 | The list at 1440 by 900 | browser | 12 bills | all 12 in view |
| TS_007 | KEEP-1 | Slips, codes, repeats, pairs, saving together | browser | 5 pictures and more | as before |
| TS_008 | KEEP-2 | 320 px, keyboard, both languages | browser | form open | nothing cut off, 44 px, focus returns |
| TS_009 | KEEP-3 | What is sent | browser | one slip | text only, no error from the security rules |
| TS_010 | KEEP-4 | No connection | browser | one slip | read, kept, saved later |
| TS_011 | KEEP-5 | Excel and PDF | browser | 620 bills | same totals |
| TS_012 | KEEP-6 | Type, correct, delete, leave, sign in again | browser | several bills | nothing lost |
| TS_013 | KEEP-7 | A year at 200 bills a day | measured | 73,000 bills | inside the free plan |
| TS_014 | CR-7 | Find a slip by its reference from another month | browser | 620 bills | one bill, its reference shown |
| TS_015 | CR-8 | Download both files in each language | browser | English, Thai | headings, bank names, dates, sheet and file name in that language |
