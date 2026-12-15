# Example: Man-days Evaluation, August 2569

[`timesheet.json`](timesheet.json) is the example from
[`references/timesheet-schema.md`](../../references/timesheet-schema.md).
`scripts/manday.py` turned it into [`timesheet.md`](timesheet.md), and doc-style built that with the man-days
stylesheet.

```bash
uv run --no-project python ../../scripts/manday.py timesheet.json -o timesheet.md
uv run ../../../doc-style/scripts/build_doc.py timesheet.md --out . --no-date --formats pdf,docx --css ../../assets/manday.css
```

<img src="page-1.png" width="60%" alt="Man-days Evaluation: header table, revision row v1.0, timesheet with dates merged per day, two project subtotals and the grand total">

What was checked on this build:

- The script computed the totals: `รวม ระบบตัวอย่าง A (PA)` 6.25, `รวม ระบบตัวอย่าง B (PB)` 1.5 and
  `รวมทั้งสิ้น` 7.75 (6 + 0.25 and 1.5).
- `7 ส.ค. 2569 (ศ.)` spans both of its rows. In the DOCX that is two `vMerge` cells; in the PDF the
  `<td>` has rowspan 2.
- Each total label spans the first five columns and is bold and right-aligned, with the value in Man-days.
- The estimated row shows `ประเมินเวลา` and its number has no `*`.
- The timesheet table ends at the right margin (x = 539.2 pt), level with the header tables. Before the
  fix in `build_doc.py`, pandoc had sized it to 96%.

Files: [`timesheet v1.0.pdf`](timesheet%20v1.0.pdf), [`timesheet v1.0.docx`](timesheet%20v1.0.docx).
