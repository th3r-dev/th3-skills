## Test plan

| Case | Requirement | Scenario | Type | Example data | Expected |
|---|---|---|---|---|---|
| TS_001 | CR-1 | A saved bill opened from its row | browser | TEST SHOP | amount, in or out, name and date show; the bank shows beside More details |
| TS_002 | CR-2 | The picture after a scan | browser | one pasted slip | shown above the amount, larger after a press |
| TS_003 | CR-3 | Delete from the form | browser | one bill of three | first press asks, second deletes |
| TS_004 | CR-4 | Last month, all, own dates | browser | four bills over six months | 2, 4 and 1 bills |
| TS_005 | CR-5 | A picture dropped on the page | browser | one slip | the form fills with 1,234.56 |
| TS_006 | CR-6 | A 390 px phone | browser | eight bills | Scan at the bottom covers no bill; an open bill hides the list and Save is in view |
| TS_007 | CR-7 | Names offered while typing | browser | four names | the four names in the list |
| TS_008 | CR-8 | Another bill pressed while typing | browser | a typed note | the note stays, the page asks to save or cancel |
| TS_009 | CR-9 | The look | design check | design/system.toon | no raw colour, every value in the system |
| TS_010 | KEEP-1 | Scan, save, correct, filter, sign in, Excel, PDF, offline | browser | the closed plan's tests | the same results as before the rework |
| TS_011 | KEEP-2 | The other six fields, and Thai with a form open | browser | a note, then Thai | one press away; typed text stays |
| TS_012 | KEEP-3 | What leaves the browser | browser | one slip | one request with text only |
| TS_013 | KEEP-4 | 320 px | browser | Thai | no sideways scroll, controls 44 px or more |
| TS_014 | CR-10 | Five pictures at once, one repeated, one bill and its slip | browser | 5 slips | each row names its state and the other picture |
| TS_015 | CR-10 | The rules that compare pictures | unit | equal amounts, repeats, two possible matches | a pair only when one bill fits one slip |
| TS_016 | CR-11 | A bill and its slip | browser | 990.00 twice | one bill stored, or two after "Keep apart" |
| TS_017 | CR-12 | Save together, with repeats in the choice | browser | 4 pictures, 2 new | only the new ones are stored |
