# Change: billing app, from a working poc to a product

Status: agreed

## 1. Why
The app works, but its parts were written by hand, one screen at a time. The right half of the screen was empty, a day heading was spent on every bill, nothing showed how the month went, and it had no name, no mark and no page that says what it is.

## 2. Today
| Behaviour | Where it is seen | Source |
|---|---|---|
| About 8 bills fit on a laptop screen | the list | `design/before/2-1440.png` |
| Nothing beside the list until a bill is open | the list, 1440 px | `design/before/2-1440.png` |
| Opening a slip hides the list of slips | several pictures | `design/before/6-1440.png` |
| Every control is hand-written CSS | all screens | `public/app.css`, 123 lines |

## 3. After the change
- CR-1: Every button, field, table, menu, panel and choice comes from the component library. Replaces: row 4
- CR-2: The app has a name, a mark, colours and a typeface, the same on the cover, the app, its icon and its files, in English and Thai. Replaces: new
- CR-3: A cover page says what the product is, shows it, and opens the app. Replaces: new
- CR-4: The screen shows what is left over, six months of money in and out, and the biggest names; one press on a month or a name shows its bills. Replaces: row 2
- CR-5: On a wide screen the list of slips stays beside the open bill. Replaces: row 3
- CR-6: One line per bill, at least 12 on a laptop screen. Replaces: row 1

- CR-7: The search field finds a bill by its slip reference, Ref. 1 or Ref. 2 as well as by name, and one press widens it to all dates. Replaces: new
- CR-8: Excel and PDF follow the language chosen in the app, carry its name, and label their totals; the PDF is laid out like a bank statement. Replaces: a plain table

## 4. What must not change
- KEEP-1: reading slips and codes, comparing them, pairing, refusing repeats, saving the ready ones together
- KEEP-2: works at 320 px, by keyboard, with 44 px controls on phones, in both languages
- KEEP-3: pictures never leave the device, and the page's security rules stay as strict
- KEEP-4: opens and reads slips with no connection
- KEEP-5: Excel and PDF hold the same bills and totals as the screen
- KEEP-6: every field can still be filled in, corrected and deleted, and typing is never lost
- KEEP-7: fits the free hosting plan with a year of bills

## 5. Who and what it touches
| Touched | Effect | What has to happen |
|---|---|---|
| Existing data | none | none |
| APIs | one new read: totals by month | same sign-in as the rest |
| Address of the app | moves from `/` to `/app/` | installed copies open the cover once |
| Screens and translations | rework | design steps, both languages |
| Running cost | more rows read per opening | KEEP-7 |

## 6. Release and undo
- **Release:** all at once. **Undo:** deploy the earlier folder; the database is the same.

## 8. Left out
Accounts for several people, dark mode, a share picture for the cover (needs the final address).

## 9. Assumptions
- The name is a working name.
- "Existing components" is read as a component library, not a design kit bought or drawn elsewhere.
