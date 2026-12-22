---
name: documentation-manday-evaluation
description: >-
  Turn a timesheet or work log (an Excel or PDF timesheet, pasted rows, raw notes) into a Man-days
  Evaluation in the documentation house style: a header with ผู้จัดทำ / ประจำเดือน / ขอบเขต /
  เกณฑ์การประเมิน, then a seven-column table (date, task, project, activity, owner, Man-days, status) with
  the date merged per day, a subtotal per project and a grand total computed by the script, built to a
  PDF (DOCX on request, versioned only when asked) through doc-style's builder. Use WHENEVER the user says "man-day
  evaluation", "manday", "ทำ man-day", "timesheet", "สรุป timesheet", "บันทึกและประเมินงาน",
  "ประเมินเวลา", hands over a filled-in timesheet to format, or asks to fill in missing man-days and total
  them. Not for minutes of meeting (mom-report).
---

# Man-days evaluation

A Man-days Evaluation shows what one person worked on each day, on which project, and how many man-days
it took, with totals per project. It is a doc-style document, so read
[`../doc-style/SKILL.md`](../doc-style/SKILL.md) once: the same theme, optional versions and PDF default apply. It has no cover page: the script writes
`cover: false`.
The table has merged cells that a pipe table cannot draw, so `scripts/manday.py` writes it from JSON and
`build_doc.py` renders the result.

## Work like this

1. **Read the source in full**: an Excel or PDF export, pasted rows or notes. Read xlsx with whatever the
   agent has, for example `uv run --with openpyxl ...`.
2. **Collect the header**: `maker` (ผู้จัดทำ), `month_label` (ประจำเดือน), `scope` (ขอบเขต, optional)
   and `criteria` (เกณฑ์การประเมิน, default `1 Man-day = 1 ชั่วโมง`). Take each from the source or ask.
   Never guess the person or the month.
3. **Write the JSON** to [`references/timesheet-schema.md`](references/timesheet-schema.md), with one
   `days[]` entry per date and every task of that date under it.
   - Use short project codes in the column and the full name only in `subtotal_label`.
   - When `activity` is blank, infer it from the task using the schema's list.
   - When a man-day value is missing, estimate it from the work, set `"estimated": true`, and list every
     estimate in the hand-over so the user can confirm it.
   - Never sum anything by hand. The script computes the subtotals and the grand total.
4. **Render and build**, PDF by default:

   ```bash
   D=<path to documentation>
   uv run --no-project python $D/manday-evaluation/scripts/manday.py work/manday/timesheet.json -o work/manday/manday-<yyyy-mm>.md
   uv run $D/doc-style/scripts/build_doc.py work/manday/manday-<yyyy-mm>.md --out work/manday \
     --css $D/manday-evaluation/assets/manday.css                 # add --formats pdf,docx only when asked
   ```

5. **Hand over** the PDF, with one line naming the estimated rows and any header field still unconfirmed.

## House rules

- Plain black and grey from the doc-style theme. No per-project colors, no colored bands.
- Estimated rows say `ประเมินเวลา` in the note column. Do not put `*` on the number and do not add a legend
  line under the table.
- The total rows are bold, right-aligned and unshaded, with the value in the Man-days column and nothing
  in the note column.
- No `**` bold in the JSON text. The layout supplies the weight.
- Every part is the user's to change: column labels, the title, the header fields, the activity names.
  Their edits go into the JSON (or the generated Markdown, for wording) and survive the next build.
- Mock names in examples follow [thai-mock-naming in tubsub](https://github.com/th3r-dev/tubsub).

## Revisions

Correct the JSON and rebuild. Never edit the PDF. When the user asked for versions, also bump `version`
(`v1.0` → `v1.1`) and add a `revisions` row with `"mark": "[~]"` and what changed.

## Check before handing over

```bash
uv run --no-project python $D/manday-evaluation/scripts/manday.py --selftest
```

A finished build to compare against is in [`examples/august-2569/`](examples/august-2569/README.md).
Open the PDF and check the following:

- Each date cell spans exactly its day's rows.
- The subtotals match the source's own totals, if it has any. A mismatch means a row was missed or
  doubled.
- Every estimated row shows `ประเมินเวลา`.
- When versioned, the version in the file name matches the last revision row.
