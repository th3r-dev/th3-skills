## Test plan

| Case | Requirement | Scenario | Type | Example data | Expected |
|---|---|---|---|---|---|
| TS_001 | FR-1 | Amounts from 30 degraded slips | browser | 5 layouts, tilt, blur, noise, JPEG | at least 27 right, 0 wrong ones shown as sure |
| TS_002 | FR-2 | Bank and reference from the same slips | browser | banks 002, 004, 006, 014, 025 | every decoded QR gives the bank and reference that were printed |
| TS_003 | FR-3 | Each payment pattern, with and without amount | unit | PromptPay phone, tax ID; bill payment; `\|` code | payee, references and satang as generated |
| TS_004 | FR-3 | Broken codes | unit | one digit changed, cut short, a web link | rejected, with the reason named |
| TS_005 | FR-4 | What leaves the browser | browser | scan and save one slip | one request, under 2 KB, no picture in it |
| TS_006 | FR-5 | No sign-in, wrong passcode, too many tries | API | 11 tries | 401, 401, then 429; no bill is shown |
| TS_007 | FR-5 | Save, correct, delete, second and Nth bill | API | 3 bills | the list matches the database after each step |
| TS_008 | FR-6 | The same slip twice | API | one reference, two saves | second refused, naming the first; one row stored |
| TS_009 | FR-7 | Correct a reading, then save; type one in | browser | 20.05 changed to 25.05 | the list shows 25.05 |
| TS_010 | FR-7 | A picture with nothing in it | browser | blank image | says nothing was read, form is open for typing |
| TS_011 | FR-8 | Period and name filter | browser | 620 bills over a year, and one name | the total equals the shown rows |
| TS_012 | FR-9 | Excel | browser | Thai payee, 1,234.56 | opened again: number cell 1234.56, date cell, Thai text |
| TS_013 | FR-9 | PDF | browser | Thai payee with tone marks | rendered page shows the text and total |
| TS_014 | FR-10 | Switch language midway through the form | browser | en to th | words change, typed values stay |
| TS_015 | FR-11 | Offline | browser | reload with no network | the app opens |
| TS_016 | FR-12 | One more bank and one more pattern | unit | a made-up bank 999 | read with no code change |
| TS_017 | NFR-1 | Use of the free plan | measurement | a year of bills, 200 a day | under 5% of each daily limit |
| TS_018 | NFR-2 | Time to read one slip | browser | 120 slips | under 15 seconds |
| TS_019 | NFR-3 | Money is whole satang | unit | 1,234.56 and 1.234 | 123456 kept, 1.234 refused |
