# Change: billing app screens, easier to use and designed

Status: approved direction, building

## 1. Why
The first version was built without a design step. Ten fields show for every bill, the page asks people to check the amount "against the picture" but never shows the picture, every row carries two buttons, and looking at last month means typing two dates.

## 2. Today
| Behaviour | Where it is seen | Source |
|---|---|---|
| Ten fields in one block for every bill | bill form | design/before/4-390.png |
| "Check this amount against the picture", with no picture on the page | bill form after a scan | design/before/5-390.png |
| Edit and Delete on every row, 12 to 24 boxed buttons on one screen | bill list | design/before/2-1440.png |
| The period is two typed dates | bill list | design/before/2-1440.png |
| 12 bills take 3,643 px on a phone | bill list with the form open | design/before/4-390.png |
| The look was assumed by the agent | design/system.toon | 13 findings from system.py |

Original spec: ../scan-billing/SRS.md

## 3. After the change
- CR-1: The form shall show amount, in or out, name and date first; bank, references and note open under "More details". Replaces: ten fields.
- CR-2: After a scan the form shall show the picture beside the fields, and a press makes it larger. Replaces: the check without a picture.
- CR-3: Pressing a bill shall open it; Delete is in the form and asks once more. Replaces: Edit and Delete on every row.
- CR-4: One press shall choose this month, last month or all; "Dates" opens the two date fields. Replaces: typed dates.
- CR-5: On a computer a picture can be dropped on the page or pasted. New.
- CR-6: On a phone, Scan stays in reach at the bottom, and an open bill takes the whole screen. New.
- CR-7: Names already in the list shall be offered while typing. New.
- CR-8: A bill with unsaved typing shall not be replaced by opening another one; the page asks to save or cancel first. New.
- CR-9: The look is layout B with colours A, as the user picked, with every value in design/system.toon.
- CR-10: Several pictures can be scanned, dropped or pasted at once. Each one is read in turn and checked against the others and the bills in the list: the same slip twice, a slip already saved, a bill that one slip pays, a changed QR code, anything missing or unsure. New, asked for by the user during the build.
- CR-11: A bill and the one slip with the same amount are offered as one bill, and "Keep apart" splits them. Nothing is joined without a press. New.
- CR-12: One press saves every picture that needs no look; a slip that is already stored is never stored again. New.

### Where values come from
| Value | Source at run time | Default |
|---|---|---|
| Colours, corners, sizes | public/tokens.css | none |
| Words | public/locales/*.json | English |
| Last month | today's date on the device | this month |
| Offered names | bills in the current list | none |

## 4. What must not change
- KEEP-1: Reading, saving, filtering, totals, Excel, PDF, offline and sign-in behave as in the closed plan.
- KEEP-2: People can still scan or choose a picture, type a bill in, correct every one of the ten fields, delete after a second press, filter by dates and name, switch language with a form open, and do all of it with the keyboard.
- KEEP-3: The picture is never sent.
- KEEP-4: No sideways scroll at 320 px, controls at least 44 px high.

## 5. Who and what it touches
| Touched | Effect | What has to happen |
|---|---|---|
| Existing data | none | none |
| Other callers, APIs, exports | none | none |
| Roles and permissions | none | none |
| Screens and translations | rework | design check; new words in English and Thai |
| Docs and training | element map, design system | update both |
| Running cost, with a year of data stored | none, no new requests | none |

## 6. Release and undo
- **Release:** all at once, with the static files.
- **Undo:** put the old static files back; the data has the same shape.

## 7. Done means
Every case in TEST_PLAN.md passes, the old tests still pass on the new screens, and design/verify.md says PASS.

## 8. Left out
Dark mode, charts and categories: nobody asked, and none of them makes adding or finding a bill quicker.

## 9. Assumptions
- "Useful and easy to use" is read as fewer fields, fewer presses and the picture in view, from the faults in section 2.
- "Cross check each file" is read as: compare the chosen files with each other and with saved bills. It does not look payments up at a bank.
- Slate grey is the page ground because layout B needs cards to stand off the page and colours A had only white.
